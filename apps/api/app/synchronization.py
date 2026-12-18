"""Transactional ABC outbox; Order Data Issuer explicitly consumes supplied records."""
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,update
from sqlalchemy.dialects.postgresql import insert
from .auth import principal,require,uid,now,log
from .db import engine,orders,imports,users,issuances,attestations
from .commerce_db import shop_orders,order_events,cohorts
from .ecosystem_db import outbox
from .protocol import digest

router=APIRouter(prefix='/api/ecosystem/sync')
def enqueue(conn,order_id,kind):
    o=conn.execute(select(shop_orders).where(shop_orders.c.id==order_id)).mappings().one()
    if o['store_id']!='eshop':return
    test=conn.execute(select(users.c.data_origin).where(users.c.id==o['user_id'])).scalar_one()=='TEST' or o['origin']=='TEST'
    events=list(conn.execute(select(order_events.c.state,order_events.c.at).where(order_events.c.order_id==order_id).order_by(order_events.c.at)).mappings())
    handover=next((r['at'] for r in events if r['state']=='SHIPPED'),None)
    cancel=next((r['at'] for r in events if r['state']=='CANCELLED'),None)
    id=uid()
    payload={'business_id':'business-demo','created_at':o['created_at'],'test':test,'handover_at':handover,'cancelled_at':cancel,'provenance':'ABC_SUPPLIED_SIMULATION','sequence':len(events)}
    conn.execute(outbox.insert().values(id=id,event_key='abc:'+id,source='ABC_SHOP',order_id=order_id,kind=kind,version=1,occurred_at=now(),payload=payload,state='PENDING',attempts=0))

@router.get('')
def status(p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(outbox).order_by(outbox.c.occurred_at.desc(),outbox.c.payload['sequence'].as_integer().desc()).limit(100)).mappings()]

@router.post('/{id}/process')
def process(id:str,p=Depends(principal)):
    require(p,'MARKETPLACE_ISSUER')
    with engine.begin() as conn:
        r=conn.execute(select(outbox).where(outbox.c.id==id).with_for_update()).mappings().first()
        if not r:raise HTTPException(404,'NOT_FOUND')
        if r['state']=='PROCESSED':return {'state':'PROCESSED','replayed':True}
        older=conn.execute(select(outbox.c.id).where(outbox.c.order_id==r['order_id'],outbox.c.payload['sequence'].as_integer()<r['payload']['sequence'],outbox.c.state!='PROCESSED')).first()
        if older:
            conn.execute(update(outbox).where(outbox.c.id==id).values(state='ERROR',attempts=r['attempts']+1,error_code='EARLIER_EVENT_PENDING'))
            return {'state':'ERROR','reason_code':'EARLIER_EVENT_PENDING'}
        v=r['payload'];batch=r['event_key'];payload={k:v[k] for k in ['test','handover_at','cancelled_at']}
        conn.execute(insert(imports).values(id=batch,issuer_id='marketplace',actor_id=p['id'],file_digest=digest(v),state='VALIDATED',created_at=now()).on_conflict_do_nothing())
        conn.execute(insert(orders).values(id=uid(),issuer_id='marketplace',owner_id=v['business_id'],source_order_id=r['order_id'],batch_id=batch,created_at=v['created_at'],payload=payload).on_conflict_do_update(index_elements=['issuer_id','source_order_id'],set_={'payload':payload,'batch_id':batch}))
        conn.execute(update(cohorts).where(cohorts.c.business_id==v['business_id'],cohorts.c.period_start<=v['created_at'],cohorts.c.period_end>v['created_at']).values(state='STALE',logistics_state='PENDING'))
        aids=select(issuances.c.attestation_id).join(users,users.c.id==issuances.c.holder_id).where(users.c.business_id==v['business_id'],issuances.c.issuer_id=='marketplace',issuances.c.period_start<=v['created_at'],issuances.c.period_end>v['created_at'])
        conn.execute(update(attestations).where(attestations.c.id.in_(aids),attestations.c.state=='ACTIVE').values(state='REVOKED'))
        conn.execute(update(outbox).where(outbox.c.id==id).values(state='PROCESSED',attempts=r['attempts']+1,error_code=None,processed_at=now()));log(conn,p,'CONSUME_ABC_SOURCE',id)
    return {'state':'PROCESSED','replayed':False}
