from fastapi import APIRouter,Depends
from sqlalchemy import select,func
from .auth import principal,require,uid,now
from .db import engine
from .ecosystem_db import inventory_movements
router=APIRouter(prefix='/api/commerce/manage/inventory')
def movement(conn,p,product_id,store_id,delta,reason,order_id=None):
    if not delta:return
    conn.execute(inventory_movements.insert().values(id=uid(),product_id=product_id,store_id=store_id,delta=delta,reason=reason,order_id=order_id,actor_id=p['id'],at=now()))
@router.get('')
def history(p=Depends(principal)):
    require(p,'ESHOP_ISSUER','PARTNER_STORE')
    with engine.connect() as c:return [dict(r) for r in c.execute(select(inventory_movements).where(inventory_movements.c.store_id==p['org']).order_by(inventory_movements.c.at.desc(),inventory_movements.c.id).limit(200)).mappings()]
