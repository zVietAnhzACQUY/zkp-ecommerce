"""Internal simulation only. No real accounts, QR, card details or external provider."""
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,update
from pydantic import Field
from .schemas import Strict
from .db import engine
from .commerce_db import shop_orders
from .ecosystem_db import payments,payment_events
from .auth import principal,require,uid,now,log

router=APIRouter(prefix='/api/payments')
def attempt(conn,order):
    id=uid()
    conn.execute(payments.insert().values(id=id,order_id=order['id'],store_id=order['store_id'],method=order['payment_method'],state='PENDING',amount=order['total'],received=0,refunded=0,created_at=now(),expires_at=now()+(2592000 if order['payment_method']=='COD' else 1800)))
    return id

def payment_order(conn,id,p,lock=False):
    from .commerce import order_scope
    q=select(shop_orders).where(shop_orders.c.id==id,order_scope(p))
    o=conn.execute(q.with_for_update() if lock else q).mappings().first()
    if not o:raise HTTPException(404,'NOT_FOUND')
    return o

@router.get('/orders/{id}')
def history(id:str,p=Depends(principal)):
    with engine.connect() as conn:
        payment_order(conn,id,p)
        rows=list(conn.execute(select(payments).where(payments.c.order_id==id).order_by(payments.c.created_at,payments.c.id)).mappings())
        return [{**dict(r),'events':[dict(e) for e in conn.execute(select(payment_events).where(payment_events.c.payment_id==r['id']).order_by(payment_events.c.at)).mappings()]} for r in rows]

@router.post('/orders/{id}/retry')
def retry(id:str,p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.begin() as conn:
        o=payment_order(conn,id,p,True)
        if o['state'] not in ('PENDING','CONFIRMED') or o['payment_state']=='PAID' or o['payment_method']=='COD':raise HTTPException(409,'PAYMENT_RETRY_FORBIDDEN')
        rows=list(conn.execute(select(payments).where(payments.c.order_id==id).with_for_update()).mappings())
        if any(r['received'] for r in rows):raise HTTPException(409,'PAYMENT_ALREADY_RECEIVED')
        pending=next((r for r in rows if r['state']=='PENDING' and r['expires_at']>now()),None)
        if pending:return {'id':pending['id'],'replayed':True}
        conn.execute(update(payments).where(payments.c.order_id==id,payments.c.state=='PENDING').values(state='EXPIRED'))
        return {'id':attempt(conn,o)}

@router.post('/orders/{id}/claim')
def claim(id:str,p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.begin() as conn:
        o=payment_order(conn,id,p,True)
        if o['payment_method']=='COD':raise HTTPException(409,'NOT_BANK_PAYMENT')
        r=conn.execute(select(payments).where(payments.c.order_id==id,payments.c.state=='PENDING').order_by(payments.c.created_at.desc())).mappings().first()
        if not r:raise HTTPException(409,'PAYMENT_NOT_PENDING')
        key='claim:'+r['id']
        if not conn.execute(select(payment_events.c.id).where(payment_events.c.source_event_id==key)).first():conn.execute(payment_events.insert().values(id=uid(),payment_id=r['id'],source_event_id=key,kind='CUSTOMER_CLAIM',source='CUSTOMER',amount=0,actor_id=p['id'],at=now()))
    return {'state':'PENDING','message':'Đã đề nghị kiểm tra; chưa xác nhận thu tiền.'}

class SimulateIn(Strict):
    event_id:str=Field(min_length=8,max_length=100)
    amount:int=Field(ge=0,le=100000000000000)
    outcome:Literal['PAID','FAILED']

@router.post('/attempts/{id}/simulate')
def simulate(id:str,body:SimulateIn,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','PARTNER_STORE')
    with engine.begin() as conn:
        a=conn.execute(select(payments).where(payments.c.id==id,payments.c.store_id==p['org'])).mappings().first()
        if not a:raise HTTPException(404,'NOT_FOUND')
        # Order first everywhere: retry, cancellation, refund and simulator serialize.
        o=payment_order(conn,a['order_id'],p,True)
        a=conn.execute(select(payments).where(payments.c.id==id).with_for_update()).mappings().one()
        prior=conn.execute(select(payment_events).where(payment_events.c.source_event_id==body.event_id)).mappings().first()
        if prior:
            if (prior['payment_id'],prior['amount'],prior['kind'],prior['source'])!=(id,body.amount,body.outcome,p['org']):raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return {'state':a['state'],'replayed':True}
        if body.amount!=a['amount']:raise HTTPException(409,'PAYMENT_AMOUNT_MISMATCH')
        if a['received'] or a['state']=='FAILED':raise HTTPException(409,'PAYMENT_ALREADY_FINAL')
        if body.outcome=='PAID' and conn.execute(select(payments.c.id).where(payments.c.order_id==o['id'],payments.c.received>0)).first():raise HTTPException(409,'PAYMENT_ALREADY_RECEIVED')
        if a['method']=='COD' and (o['state']!='DELIVERED' or body.outcome!='PAID'):raise HTTPException(409,'COD_REQUIRES_DELIVERY')
        state='LATE_REVIEW' if body.outcome=='PAID' and (o['state']=='CANCELLED' or a['expires_at']<=now()) else body.outcome
        conn.execute(payment_events.insert().values(id=uid(),payment_id=id,source_event_id=body.event_id,kind=body.outcome,source=p['org'],amount=body.amount,actor_id=p['id'],at=now()))
        conn.execute(update(payments).where(payments.c.id==id).values(state=state,received=body.amount if body.outcome=='PAID' else 0))
        conn.execute(update(shop_orders).where(shop_orders.c.id==o['id']).values(payment_state=state))
        log(conn,p,'SIMULATED_PAYMENT_'+state,id)
    return {'state':state,'replayed':False}

class LateRefundIn(Strict):
    event_id:str=Field(min_length=8,max_length=100)
    reason:str=Field(min_length=5,max_length=200)
@router.post('/attempts/{id}/refund-cancelled')
def refund_cancelled(id:str,body:LateRefundIn,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','PARTNER_STORE')
    with engine.begin() as conn:
        a=conn.execute(select(payments).where(payments.c.id==id,payments.c.store_id==p['org'])).mappings().first()
        if not a:raise HTTPException(404,'NOT_FOUND')
        o=payment_order(conn,a['order_id'],p,True)
        a=conn.execute(select(payments).where(payments.c.id==id).with_for_update()).mappings().one()
        prior=conn.execute(select(payment_events).where(payment_events.c.source_event_id==body.event_id)).mappings().first()
        if prior:
            if prior['payment_id']!=id or prior['kind']!='REFUND_CANCELLED':raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return {'state':a['state'],'replayed':True}
        if o['state']!='CANCELLED' and a['state']!='LATE_REVIEW':raise HTTPException(409,'REFUND_REQUIRES_REVIEW')
        amount=a['received']-a['refunded']
        if amount<=0:raise HTTPException(409,'NO_RECEIVED_FUNDS')
        conn.execute(payment_events.insert().values(id=uid(),payment_id=id,source_event_id=body.event_id,kind='REFUND_CANCELLED',source=p['org'],amount=amount,actor_id=p['id'],at=now()))
        conn.execute(update(payments).where(payments.c.id==id).values(refunded=a['received'],state='REFUNDED'))
        conn.execute(update(shop_orders).where(shop_orders.c.id==o['id']).values(payment_state='REFUNDED'))
        # Reason belongs in access-controlled audit, never in HTTP logs.
        from .commerce_db import order_events
        conn.execute(order_events.insert().values(id=uid(),order_id=o['id'],actor_id=p['id'],state='REFUND',note='Hoàn đủ tiền đã thu (gồm phí) cho đơn hủy/thu đến chậm: '+body.reason,at=now()))
        log(conn,p,'REFUND_CANCELLED_PAYMENT',id)
    return {'state':'REFUNDED','replayed':False}
