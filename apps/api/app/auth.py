import hashlib
import hmac
import secrets
import time
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, delete
from .db import engine,users,sessions,audit
from .protocol import b64,unb64
from .app_boundaries import APPS,app_id,cookie_name

def uid():return secrets.token_hex(16)
def now():return int(time.time())
def token_hash(token):return hashlib.sha256(token.encode()).hexdigest()
def password_hash(password):
    salt=secrets.token_bytes(16)
    return b64(salt)+'.'+b64(hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1))
def password_ok(password,encoded):
    salt,want=encoded.split('.')
    return hmac.compare_digest(unb64(want),hashlib.scrypt(password.encode(),salt=unb64(salt),n=16384,r=8,p=1))
def principal(request:Request):
    token=request.cookies.get(cookie_name(),'')
    with engine.connect() as conn:
        row=conn.execute(select(users,sessions.c.id.label('session_id'),sessions.c.csrf).join(sessions,sessions.c.user_id==users.c.id).where(sessions.c.token_hash==token_hash(token),sessions.c.expires_at>now(),sessions.c.app_id==app_id(),users.c.disabled==False,users.c.data_origin.is_distinct_from('TEST'))).mappings().first()
    if row is not None and row['role'] not in APPS[app_id()]['roles']:raise HTTPException(403,'APP_ROLE_FORBIDDEN')
    if row is None:raise HTTPException(401,'AUTH_REQUIRED')
    if request.method not in ('GET','HEAD') and not hmac.compare_digest(request.headers.get('x-csrf-token',''),row['csrf']):raise HTTPException(403,'CSRF_REQUIRED')
    return {**dict(row),'app_id':app_id()}
def require(p,*roles):
    if p['role'] not in roles:raise HTTPException(403,'ROLE_FORBIDDEN')
def log(conn,p,action,target):
    conn.execute(audit.insert().values(id=uid(),actor_id=p['id'],org=p['org'],action=action,target_id=target,created_at=now()))
def public_user(p):return {k:p[k] for k in ['id','email','role','org','business_id','csrf','app_id'] if k in p}
