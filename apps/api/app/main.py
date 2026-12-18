import json
import secrets
import time
from fastapi import FastAPI,Request,Response,Depends,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select,delete,update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.dialects.postgresql import insert
from .config import ORIGIN
from .app_boundaries import APPS,current_app,app_id,cookie_name,origin,enforce_path
from .db import engine,users,sessions,keys,policies,audit
from .auth import principal,require,uid,now,token_hash,password_ok,password_hash,public_user,log
from .schemas import Login,Register,KeyState,PolicyState,UserState,UserCreate
from .protocol import generate_key
from .rate_limit import SlidingWindowLimiter
from .issuance import router as issuance_router
from .verification import router as verification_router
from .sources import router as sources_router
from .commerce import router as commerce_router
from .business import router as business_router

app=FastAPI(title='ZKP Privacy Ecosystem API',version='0.1.0')
_rates = SlidingWindowLimiter()
def reject_duplicates(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError('DUPLICATE_KEY')
        obj[k]=v
    return obj
async def guard_body(request:Request,call_next):
    selected=request.headers.get('x-zkp-app','legacy')
    if selected not in APPS:return JSONResponse({'detail':'UNKNOWN_APP'},403)
    current_app.set(selected)
    try:enforce_path(request.url.path,request.method)
    except HTTPException as e:return JSONResponse({'detail':e.detail},e.status_code)
    if request.method not in ('GET','HEAD','OPTIONS'):
        if request.headers.get('origin')!=origin():return JSONResponse({'detail':'ORIGIN_FORBIDDEN'},403)
    client = request.client.host if request.client else 'local'
    # Hash the path so unusually long URLs cannot inflate each stored key.
    key = ('route', client, selected, token_hash(request.url.path))
    ceiling=30 if request.url.path=='/api/auth/login' else 12 if request.url.path=='/api/auth/register' else 120
    if not _rates.allow(key, ceiling):
        return JSONResponse({'detail':'RATE_LIMIT'},429)
    if request.method in ('POST','PUT','PATCH'):
        raw=b''
        async for chunk in request.stream():
            raw+=chunk
            if len(raw)>131072:return JSONResponse({'detail':'BODY_TOO_LARGE'},413)
        request._body=raw
        if raw:
            try:parsed=json.loads(raw,object_pairs_hook=reject_duplicates,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
            except (ValueError,RecursionError):return JSONResponse({'detail':'INVALID_JSON'},400)
            if request.url.path=='/api/auth/login' and isinstance(parsed,dict) and isinstance(parsed.get('email'),str):
                account_key = ('account', client, selected, token_hash(parsed['email'].lower()[:150]))
                if not _rates.allow(account_key, 6):
                    return JSONResponse({'detail':'RATE_LIMIT'},429)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    return response
@app.middleware('http')
async def guard(request:Request,call_next):
    token=current_app.set('legacy');started=time.monotonic()
    try:
        response=await guard_body(request,call_next)
        from .observability import events
        route=request.scope.get('route')
        events.info(json.dumps({'event':'HTTP','app':app_id(),'method':request.method,'route':getattr(route,'path','UNMATCHED'),'status':response.status_code,'duration_ms':round((time.monotonic()-started)*1000)}))
        return response
    finally:current_app.reset(token)
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):return JSONResponse({'detail':'INVALID_SCHEMA'},422)
@app.exception_handler(SQLAlchemyError)
async def db_error(request,exc):return JSONResponse({'outcome':'UNAVAILABLE','reason_code':'DATABASE_UNAVAILABLE'},503)
@app.get('/api/health')
def health():
    with engine.connect() as conn:conn.execute(select(1))
    return {'status':'ok','prototype':True}
@app.post('/api/auth/login')
def login(body:Login,response:Response):
    with engine.begin() as conn:
        user=conn.execute(select(users).where(users.c.email==body.email,users.c.disabled==False,users.c.data_origin.is_distinct_from('TEST'))).mappings().first()
        if not user or not password_ok(body.password,user['password_hash']):raise HTTPException(401,'INVALID_LOGIN')
        if user['role'] not in APPS[app_id()]['roles']:raise HTTPException(403,'APP_ROLE_FORBIDDEN')
        token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32)
        conn.execute(sessions.insert().values(id=uid(),user_id=user['id'],token_hash=token_hash(token),csrf=csrf,expires_at=now()+8*3600,app_id=app_id()))
        log(conn,user,'LOGIN',user['id'])
    response.set_cookie(cookie_name(),token,httponly=True,secure=origin().startswith('https:'),samesite='strict',max_age=8*3600,path='/api')
    return {**public_user(user),'csrf':csrf,'app_id':app_id()}
@app.post('/api/auth/register')
def register(body:Register):
    if app_id() not in ('legacy','abc-shop','partner-store'):raise HTTPException(403,'APP_FORBIDDEN')
    email=body.email.lower();id=uid()
    with engine.begin() as conn:
        created=conn.execute(insert(users).values(id=id,email=email,password_hash=password_hash(body.password),role='CUSTOMER',org='customer-'+id,business_id=None,disabled=False).on_conflict_do_nothing(index_elements=[users.c.email]).returning(users.c.id)).scalar_one_or_none()
        if created is None:raise HTTPException(409,'EMAIL_EXISTS')
    return {'created':True}
@app.get('/api/auth/me')
def me(p=Depends(principal)):return public_user(p)
@app.post('/api/auth/logout')
def logout(response:Response,p=Depends(principal)):
    with engine.begin() as conn:conn.execute(delete(sessions).where(sessions.c.id==p['session_id']))
    response.delete_cookie(cookie_name(),path='/api');return {'ok':True}
@app.get('/api/admin/registry')
def registry(p=Depends(principal)):
    require(p,'ADMIN')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(keys)).mappings()]
@app.get('/api/trust/keys')
def trust_keys(p=Depends(principal)):
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(keys)).mappings()]
@app.post('/api/admin/keys/{id}/state')
def key_state(id:str,body:KeyState,p=Depends(principal)):
    require(p,'ADMIN')
    if app_id()=='platform-admin':raise HTTPException(403,'APP_FORBIDDEN')
    with engine.begin() as conn:
        key=conn.execute(select(keys).where(keys.c.id==id).with_for_update()).mappings().first()
        if not key:raise HTTPException(404,'NOT_FOUND')
        if key['state']=='COMPROMISED':raise HTTPException(409,'KEY_STATE_TERMINAL')
        conn.execute(update(keys).where(keys.c.id==id).values(state=body.state,valid_to=min(key['valid_to'],now()+1)))
        log(conn,p,'KEY_'+body.state,id)
    return {'state':body.state}
@app.post('/api/admin/keys/{issuer}/rotate')
def rotate(issuer:str,version:int=1,p=Depends(principal)):
    require(p,'ADMIN')
    if app_id()=='platform-admin':raise HTTPException(403,'APP_FORBIDDEN')
    from .verification import SCHEMAS
    if version not in (1,2):raise HTTPException(422,'INVALID_SCHEMA')
    if version==2:
        from .runtime_v2 import SCHEMAS
    if issuer not in SCHEMAS:raise HTTPException(404,'NOT_FOUND')
    key_id=issuer+'-'+uid();pub=generate_key(key_id);at=now()
    with engine.begin() as conn:
        conn.execute(select(keys).where(keys.c.issuer_id==issuer).order_by(keys.c.id).with_for_update())
        conn.execute(update(keys).where(keys.c.issuer_id==issuer,keys.c.schema_id==SCHEMAS[issuer],keys.c.state=='ACTIVE').values(state='RETIRED',valid_to=at+1))
        conn.execute(keys.insert().values(id=key_id,issuer_id=issuer,schema_id=SCHEMAS[issuer],public_key=pub,state='ACTIVE',valid_from=at,valid_to=at+366*86400));log(conn,p,'ROTATE_KEY',key_id)
    return {'key_id':key_id}
@app.get('/api/admin/users')
def list_users(p=Depends(principal)):
    require(p,'ADMIN')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(users.c.id,users.c.email,users.c.role,users.c.org,users.c.disabled,users.c.data_origin)).mappings()]
@app.post('/api/admin/users')
def create_user(body:UserCreate,p=Depends(principal)):
    require(p,'ADMIN');id=uid();org='org-'+uid()
    with engine.begin() as conn:
        created=conn.execute(insert(users).values(id=id,email=body.email,password_hash=password_hash(body.password),role=body.role,org=org,business_id=org if body.role=='BUSINESS' else None,disabled=False).on_conflict_do_nothing(index_elements=[users.c.email]).returning(users.c.id)).scalar_one_or_none()
        if created is None:raise HTTPException(409,'EMAIL_EXISTS')
        log(conn,p,'CREATE_ACCOUNT',id)
    return {'id':id,'org':org}
@app.post('/api/admin/users/{id}/state')
def user_state(id:str,body:UserState,p=Depends(principal)):
    require(p,'ADMIN')
    if id==p['id']:raise HTTPException(409,'CANNOT_DISABLE_SELF')
    with engine.begin() as conn:
        n=conn.execute(update(users).where(users.c.id==id).values(disabled=body.disabled)).rowcount
        if not n:raise HTTPException(404,'NOT_FOUND')
        if body.disabled:conn.execute(delete(sessions).where(sessions.c.user_id==id))
        log(conn,p,'USER_STATE',id)
    return {'disabled':body.disabled}
@app.post('/api/admin/policies/{id}/state')
def policy_state(id:str,body:PolicyState,p=Depends(principal)):
    require(p,'ADMIN')
    with engine.begin() as conn:
        n=conn.execute(update(policies).where(policies.c.id==id).values(enabled=body.enabled)).rowcount
        if not n:raise HTTPException(404,'NOT_FOUND')
        log(conn,p,'POLICY_STATE',id)
    return {'enabled':body.enabled}
@app.get('/api/admin/policies')
def admin_policy_list(p=Depends(principal)):
    require(p,'ADMIN')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(policies)).mappings()]
@app.get('/api/admin/audit')
def audit_list(p=Depends(principal)):
    require(p,'ADMIN')
    query=select(audit)
    if app_id()=='platform-admin':
        # Filter before limiting. Business events and their references stay out of this portal.
        actions=('LOGIN','USER_STATE','CREATE_ACCOUNT','POLICY_STATE','ROTATE_KEY',
                 'KEY_RETIRED','KEY_COMPROMISED','CIRCUIT_ACTIVE','CIRCUIT_PAUSED')
        query=query.where(audit.c.actor_id.in_(select(users.c.id).where(users.c.role=='ADMIN')),
                          audit.c.action.in_(actions))
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(query.order_by(audit.c.created_at.desc(),audit.c.id.desc()).limit(100)).mappings()]
app.include_router(issuance_router)
app.include_router(verification_router)
app.include_router(sources_router)
app.include_router(commerce_router)
app.include_router(business_router)

from .handoffs import router as handoff_router
app.include_router(handoff_router)

from .payments import router as payment_router
app.include_router(payment_router)

from .synchronization import router as sync_router
app.include_router(sync_router)

from .ecosystem import router as ecosystem_router
app.include_router(ecosystem_router)

from .address_dataset import router as address_router
app.include_router(address_router)

from .inventory import router as inventory_router
app.include_router(inventory_router)

@app.get('/api/apps/protocol')
def active_protocol():
    from .runtime_v2 import enabled
    with engine.connect() as conn:return {'version':2 if enabled(conn) else 1}
