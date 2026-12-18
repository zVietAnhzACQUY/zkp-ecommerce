"""Opaque cross-app navigation. A callback is never verification evidence."""
import secrets,hmac
from urllib.parse import urlencode
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select,update
from pydantic import Field
from .db import engine,sessions
from .commerce_db import quotes
from .ecosystem_db import handoffs
from .auth import principal,require,uid,now,token_hash,log
from .schemas import Strict
from .app_boundaries import app_id,origin

router=APIRouter(prefix='/api/handoffs')
class HandoffIn(Strict):
    action:str=Field(pattern='^(CREDENTIAL|PRESENTATION)$')
    quote_id:str|None=None

@router.post('')
def create(body:HandoffIn,p=Depends(principal)):
    require(p,'CUSTOMER');app=app_id();rid=None
    if (body.action=='CREDENTIAL' and app!='abc-shop') or (body.action=='PRESENTATION' and app!='partner-store'):raise HTTPException(403,'APP_FORBIDDEN')
    with engine.begin() as conn:
        if body.action=='PRESENTATION':
            q=conn.execute(select(quotes).where(quotes.c.id==body.quote_id,quotes.c.holder_id==p['id'],quotes.c.store_id=='store')).mappings().first()
            if not q or q['state']!='OPEN' or q['expires_at']<=now():raise HTTPException(409,'CHECKOUT_EXPIRED')
            rid=q['request_id']
        id=uid();state=secrets.token_urlsafe(32);callback='/eshop/membership' if app=='abc-shop' else '/partner/checkout?quote='+body.quote_id
        conn.execute(handoffs.insert().values(id=id,holder_id=p['id'],creator_session=p['session_id'],from_app=app,state_hash=token_hash(state),action=body.action,request_id=rid,quote_id=body.quote_id,callback_path=callback,state='OPEN',created_at=now(),expires_at=now()+600))
        log(conn,p,'OPEN_WALLET',id)
    return {'id':id,'state':state,'url':origin('customer-wallet')+'/handoff?'+urlencode({'id':id,'state':state})}

def checked(conn,id,state,p):
    r=conn.execute(select(handoffs).where(handoffs.c.id==id,handoffs.c.holder_id==p['id'])).mappings().first()
    if not r or not hmac.compare_digest(r['state_hash'],token_hash(state)):raise HTTPException(404,'HANDOFF_NOT_FOUND')
    if r['expires_at']<=now():raise HTTPException(410,'HANDOFF_EXPIRED')
    creator = conn.execute(select(sessions.c.id).where(
        sessions.c.id == r['creator_session'], sessions.c.user_id == p['id'],
        sessions.c.app_id == r['from_app'], sessions.c.expires_at > now(),
    )).first()
    if creator is None:raise HTTPException(410,'HANDOFF_EXPIRED')
    if app_id()!='customer-wallet' and (r['from_app']!=app_id() or r['creator_session']!=p['session_id']):raise HTTPException(403,'SESSION_MISMATCH')
    return r

@router.get('/{id}')
def get(id:str,state:str=Query(max_length=100),p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.connect() as conn:
        r=checked(conn,id,state,p);q=conn.execute(select(quotes.c.state,quotes.c.discount).where(quotes.c.id==r['quote_id'])).mappings().first() if r['quote_id'] else None
        return {'id':id,'action':r['action'],'request_id':r['request_id'],'state':r['state'],'quote':dict(q) if q else None,'from_origin':origin(r['from_app']),'callback':origin(r['from_app'])+r['callback_path']}

class FinishIn(Strict):
    state:str=Field(max_length=100)
    declined:bool=False
@router.post('/{id}/finish')
def finish(id:str,body:FinishIn,p=Depends(principal)):
    if app_id()!='customer-wallet':raise HTTPException(403,'APP_FORBIDDEN')
    with engine.begin() as conn:
        r=checked(conn,id,body.state,p)
        # FINISHED only denotes navigation. Acceptance remains in verifier transaction.
        conn.execute(update(handoffs).where(handoffs.c.id==id).values(state='DECLINED' if body.declined else 'FINISHED'))
    return {'callback':origin(r['from_app'])+r['callback_path']}
