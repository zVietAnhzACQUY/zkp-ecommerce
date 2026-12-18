"""Idempotent new, fictional source fixtures. Never reset existing data."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import os
from sqlalchemy import select
from apps.api.app.db import engine,users,keys,imports,orders,policies
from apps.api.app.auth import uid,now,password_hash
from apps.api.app.protocol import generate_key,digest
from apps.api.app.data_rules import last_closed_period

ACCOUNTS=[('admin','ADMIN','platform',None),('eshop','ESHOP_ISSUER','eshop',None),('customer','CUSTOMER','customer',None),('customer-low','CUSTOMER','customer-low',None),('store','PARTNER_STORE','store',None),('store-other','PARTNER_STORE','store-other',None),('business','BUSINESS','business-demo','business-demo'),('marketplace','MARKETPLACE_ISSUER','marketplace',None),('logistics','LOGISTICS_ISSUER','logistics',None),('partner','BUSINESS_PARTNER','partner',None)]
def seed():
    at=now();start,end,cutoff=last_closed_period(at)
    with engine.begin() as conn:
        for name,role,org,business in ACCOUNTS:
            if not conn.execute(select(users.c.id).where(users.c.id==name)).first():conn.execute(users.insert().values(id=name,email=name+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role=role,org=org,business_id=business,disabled=False))
        for issuer,schema in [('eshop','loyalty-spending/v1'),('marketplace','marketplace-ops/v1'),('logistics','logistics-ops/v1')]:
            kid=issuer+'-v1'
            if not conn.execute(select(keys.c.id).where(keys.c.issuer_id==issuer)).first():conn.execute(keys.insert().values(id=kid,issuer_id=issuer,schema_id=schema,public_key=generate_key(kid),state='ACTIVE',valid_from=at-60,valid_to=at+366*86400))
        for id,scenario,params in [('gold','loyalty',{'minimum_spending':5000000}),('platinum','loyalty',{'minimum_spending':20000000}),('operations-95-3','business',{'delivery_min_bps':9500,'cancel_max_bps':300,'min_total':100,'min_shipped':100})]:
            if not conn.execute(select(policies.c.id).where(policies.c.id==id)).first():conn.execute(policies.insert().values(id=id,version=1,scenario=scenario,parameters=params,enabled=True))
        for issuer in ['eshop','marketplace','logistics']:
            if conn.execute(select(imports.c.id).where(imports.c.id=='fixture-'+issuer)).first():continue
            rows=[]
            if issuer=='eshop':
                for owner,amount,refund in [('customer',13000000,1000000),('customer-low',3000000,0)]:
                    rows.append({'id':uid(),'issuer_id':issuer,'owner_id':owner,'source_order_id':uid(),'batch_id':'fixture-'+issuer,'created_at':at-86400*30,'payload':{'goods_vnd':amount,'shipping_vnd':35000,'status':'completed','test':False,'refunds':[{'amount':refund,'at':at-86400}]}})
            else:
                # IDs fixed by fixture index but 128-bit hashed identifiers, shared independent source records.
                for i in range(1050):
                    oid=digest({'fixture':'new-zkcommerce-v1','order':i})[:32]
                    hand=start+3*86400 if i<1000 else None;cancel=start+2*86400 if 1000<=i<1021 else None;delivered=start+5*86400 if i<965 else None
                    payload={'test':False,'handover_at':hand,'cancelled_at':cancel}
                    if issuer=='logistics':payload['delivered_at']=delivered
                    rows.append({'id':uid(),'issuer_id':issuer,'owner_id':'business-demo','source_order_id':oid,'batch_id':'fixture-'+issuer,'created_at':start+86400,'payload':payload})
            conn.execute(imports.insert().values(id='fixture-'+issuer,issuer_id=issuer,actor_id=issuer,file_digest=digest(rows),state='VALIDATED',created_at=at))
            conn.execute(orders.insert(),rows)
    print('Demo users, independent issuer keys, published policies and fictional source fixtures ready. Password is in project .env (DEMO_PASSWORD).')
if __name__=='__main__':seed()
