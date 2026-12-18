"""DB-backed protocol selection and authoritative source adapters. No private verifier API."""
from collections import defaultdict
from sqlalchemy import Column,String,Boolean,Integer,BigInteger,JSON,select,update,func
from sqlalchemy.dialects.postgresql import insert
from fastapi import HTTPException
from .db import T,users,bindings,orders,issuances,attestations
from .commerce_db import shop_orders,order_lines,order_events,refunds
from .ecosystem_db import payments,payment_events
from .protocol import digest
from .data_rules import loyalty_window
from . import data_rules_v2 as rules
from .app_boundaries import app_id
activation=T('protocol_activation','registry',Column('id',String,primary_key=True),Column('enabled',Boolean,nullable=False))
reconciliations=T('reconciliations_v2','source',Column('id',String,primary_key=True),Column('business_id',String,nullable=False),Column('subject_binding',String,nullable=False),Column('period_start',BigInteger,nullable=False),Column('period_end',BigInteger,nullable=False),Column('manifest',JSON,nullable=False),Column('digest',String,nullable=False),Column('state',String,nullable=False),Column('created_at',BigInteger,nullable=False))
fee_refunds=T('fee_refunds_v2','commerce',Column('id',String,primary_key=True),Column('order_id',String,nullable=False),Column('amount',BigInteger,nullable=False),Column('idempotency_key',String,nullable=False),Column('reason',String,nullable=False),Column('at',BigInteger,nullable=False))
if 'protocol_version' not in issuances.c:issuances.append_column(Column('protocol_version',Integer,default=1))
SCHEMAS={'eshop':'loyalty-combined/v2','marketplace':'marketplace-ops/v2','logistics':'logistics-ops/v2'}
CIRCUITS={'loyalty':'loyalty_combined_v2','business':'business_reconciled_v2'}
POLICIES={'loyalty-combined-5m-10-5-v2':{'minimum_spending':5000000,'minimum_completed_orders':10,'maximum_cancellation_bps':500},'operations-reconciled-95-3-v2':{'delivery_min_bps':9500,'cancel_max_bps':300,'min_total':100,'min_shipped':100}}
def enabled(conn):return bool(conn.execute(select(activation.c.enabled).where(activation.c.id=='scenarios-v2')).scalar_one_or_none())
def official_v2(conn):return app_id()!='legacy' and enabled(conn)
def policy_alias(conn,id):
    if official_v2(conn):return 'operations-reconciled-95-3-v2' if id=='operations-95-3' else 'loyalty-combined-5m-10-5-v2' if id in ('gold','platinum') else id
    return id

def allocate(amount,remaining):
    total=sum(remaining.values())
    if type(amount) is not int or amount<0 or amount>total:raise ValueError('REFUND_EXCEEDS_GOODS')
    if not amount:return {k:0 for k in remaining}
    parts={k:amount*v//total for k,v in remaining.items()}
    for k in sorted(remaining,key=lambda k:(-(amount*remaining[k]%total),k))[:amount-sum(parts.values())]:parts[k]+=1
    return parts

SOURCE_BATCH_SIZE = 500


def _group_by_order(conn, statement):
    grouped = defaultdict(list)
    for row in conn.execute(statement).mappings():
        grouped[row['order_id']].append(row)
    return grouped


def commerce_rows(conn, holder, start, end, cutoff):
    """Read five evidence sets per batch, rather than five queries per order.

    The rules layer still applies the event cutoff. Loading all refund events
    preserves their allocation order before that layer selects eligible events.
    """
    rows = list(conn.execute(select(shop_orders).where(
        shop_orders.c.user_id == holder,
        shop_orders.c.store_id == 'eshop',
        shop_orders.c.origin != 'TEST',
        shop_orders.c.created_at >= start,
        shop_orders.c.created_at < end,
    ).order_by(shop_orders.c.created_at, shop_orders.c.id)).mappings())
    # SEED entries have aggregate history, not line/payment evidence.
    if any(order['origin'] == 'SEED' for order in rows):
        raise HTTPException(409, 'SOURCE_VERSION_REQUIRED')

    result = []
    for offset in range(0, len(rows), SOURCE_BATCH_SIZE):
        batch = rows[offset:offset + SOURCE_BATCH_SIZE]
        ids = [order['id'] for order in batch]
        events = _group_by_order(conn, select(order_events).where(order_events.c.order_id.in_(ids)))
        lines = _group_by_order(conn, select(order_lines).where(
            order_lines.c.order_id.in_(ids)).order_by(order_lines.c.id))
        goods_refunds = _group_by_order(conn, select(refunds).where(
            refunds.c.order_id.in_(ids)).order_by(refunds.c.at, refunds.c.id))
        shipping_refunds = _group_by_order(conn, select(fee_refunds).where(
            fee_refunds.c.order_id.in_(ids)).order_by(fee_refunds.c.at, fee_refunds.c.id))
        payment_times = dict(conn.execute(select(
            payments.c.order_id, func.min(payment_events.c.at),
        ).join(payment_events, payments.c.id == payment_events.c.payment_id)
          .join(shop_orders, shop_orders.c.id == payments.c.order_id)
          .where(payments.c.order_id.in_(ids), payment_events.c.kind == 'PAID',
                 payment_events.c.amount == shop_orders.c.total)
          .group_by(payments.c.order_id)).all())

        for order in batch:
            order_id = order['id']
            goods = [{'id':line['id'], 'unit_price':line['unit_price'],
                      'quantity':line['quantity']} for line in lines[order_id]]
            if sum(line['unit_price'] * line['quantity'] for line in goods) != order['subtotal']:
                raise HTTPException(409, 'SOURCE_VERSION_REQUIRED')
            remaining = rules.allocate_discount(goods, order['discount'])
            ledger = []
            for refund in goods_refunds[order_id]:
                parts = allocate(refund['amount'], remaining)
                for line_id, amount in parts.items():
                    remaining[line_id] -= amount
                ledger.append({'id':refund['id'], 'amount_vnd':refund['amount'],
                               'goods_by_line':parts, 'shipping_vnd':0,
                               'state':'CONFIRMED', 'confirmed_at':refund['at']})
            for refund in shipping_refunds[order_id]:
                ledger.append({'id':refund['id'], 'amount_vnd':refund['amount'],
                               'goods_by_line':{}, 'shipping_vnd':refund['amount'],
                               'state':'CONFIRMED', 'confirmed_at':refund['at']})
            stamps = {}
            for event in events[order_id]:
                state = event['state']
                stamps[state] = min(stamps.get(state, event['at']), event['at'])
            payload = {
                'schema':'commerce-source/v2', 'test':False, 'lines':goods,
                'discount_vnd':order['discount'], 'shipping_vnd':order['shipping'],
                'refunds':ledger, 'paid_at':payment_times.get(order_id),
                'completed_at':stamps.get('COMPLETED'),
                'handover_at':stamps.get('SHIPPED'), 'cancelled_at':stamps.get('CANCELLED'),
            }
            result.append({'source_order_id':order_id, 'owner_id':holder,
                           'created_at':order['created_at'], 'payload':payload})
    return result

def customer_source(conn,holder,at):
    start,end=loyalty_window(at)
    try:snap=rules.customer_snapshot(commerce_rows(conn,holder,start,end,at),holder,start,end,at)
    except (ValueError,KeyError,TypeError):raise HTTPException(409,'SOURCE_VERSION_REQUIRED')
    return {'period_start':start,'period_end':end,'cutoff_at':at,'business_id':None,'cohort_digest':snap['cohort_digest'],'rules_id':'loyalty-rules/v2','reconciliation_digest':None,'values':snap['values'],'source_digest':digest(snap['manifest'])}

def business_rows(conn,issuer,bid):
    result=[]
    for r in conn.execute(select(orders).where(orders.c.issuer_id==issuer,orders.c.owner_id==bid)).mappings():
        p=dict(r['payload'])
        # v1 source contract defines handover_at as actual handover, never pickup.
        p.update(schema='commerce-source/v2',source_namespace='abc-orders',handover_kind=p.get('handover_kind','ACTUAL'))
        result.append({**dict(r),'payload':p})
    return result

def context(conn,bid,start,end):
    from .business import validate_period
    validate_period(start,end)
    holder=conn.execute(select(users.c.id).where(users.c.business_id==bid,users.c.role=='BUSINESS').with_for_update()).scalar_one_or_none()
    if not holder:raise HTTPException(404,'BUSINESS_NOT_FOUND')
    U=conn.execute(select(bindings.c.U).where(bindings.c.user_id==holder)).scalar_one_or_none()
    if not U:raise HTTPException(409,'REGISTER_BINDING_FIRST')
    market=business_rows(conn,'marketplace',bid)
    ctx={'business_id':bid,'subject_binding':U,'period_start':start,'period_end':end,'cutoff_at':end+14*86400,'cohort_digest':'0'*64,'rules_id':'ops-rules/v2','source_namespace':'abc-orders'}
    ctx['cohort_digest']=rules.business_cohort_digest(market,ctx)
    return ctx,market

def freeze(conn,bid,start,end,p):
    from .auth import uid,now,log
    ctx,market=context(conn,bid,start,end)
    manifest=rules.handover_manifest(ctx,rules.actual_handover_ids(market,ctx));dg=rules.validate_manifest(manifest)
    id=dg
    conn.execute(insert(reconciliations).values(id=id,business_id=bid,subject_binding=ctx['subject_binding'],period_start=start,period_end=end,manifest=manifest,digest=dg,state='FROZEN',created_at=now()).on_conflict_do_nothing())
    log(conn,p,'FREEZE_HANDOVER_V2',id)
    return {'id':id,'digest':dg,'state':'FROZEN','version':2,'logistics_state':'PENDING'}

def reconcile(conn,bid,start,end,p):
    from .auth import log
    ctx,market=context(conn,bid,start,end)
    expected=rules.handover_manifest(ctx,rules.actual_handover_ids(market,ctx));dg=rules.validate_manifest(expected)
    row=conn.execute(select(reconciliations).where(reconciliations.c.id==dg).with_for_update()).mappings().first()
    if not row:raise HTTPException(409,'MARKETPLACE_MUST_FREEZE_FIRST')
    try:values=rules.business_snapshot(row['manifest'],market,business_rows(conn,'logistics',bid))
    except (ValueError,KeyError,TypeError):raise HTTPException(409,'HANDOVER_SET_MISMATCH')
    conn.execute(update(reconciliations).where(reconciliations.c.id==dg).values(state='RECONCILED'));log(conn,p,'RECONCILE_HANDOVER_V2',dg)
    return {'id':dg,'digest':dg,'state':'FROZEN','version':2,'logistics_state':'RECONCILED','shipped_orders':int(values['order_values']['h_o']),'delivered_orders':int(values['logistics_values']['d'])}

def business_source(conn,row,at):
    holder=conn.execute(select(users).where(users.c.id==row['holder_id'])).mappings().one();bid=holder['business_id'];start,end=row['period_start'],row['period_end']
    ctx,market=context(conn,bid,start,end)
    manifest=rules.handover_manifest(ctx,rules.actual_handover_ids(market,ctx));dg=rules.validate_manifest(manifest)
    stored=conn.execute(select(reconciliations).where(reconciliations.c.id==dg,reconciliations.c.state=='RECONCILED')).mappings().first()
    if not stored:raise HTTPException(409,'RECONCILIATION_REQUIRED')
    try:v=rules.business_snapshot(stored['manifest'],market,business_rows(conn,'logistics',bid))
    except (ValueError,KeyError,TypeError):raise HTTPException(409,'HANDOVER_SET_MISMATCH')
    return {**{k:ctx[k] for k in ('business_id','period_start','period_end','cutoff_at','cohort_digest','rules_id')},'reconciliation_digest':v['reconciliation_digest'],'values':v['order_values'] if row['issuer_id']=='marketplace' else v['logistics_values'],'source_digest':digest(v)}
