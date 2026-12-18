"""Idempotent labels and payment provenance for documented historical fixtures only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select,update,or_
from sqlalchemy.dialects.postgresql import insert
from apps.api.app.db import engine,users,orders as source_orders,issuances,attestations,audit,requests
from apps.api.app.commerce_db import products,shop_orders,stores,business_profiles
from apps.api.app.ecosystem_db import organizations,payments,payment_events,circuit_versions
from apps.api.app.auth import uid
with engine.begin() as c:
    import hashlib,time
    root=Path(__file__).resolve().parents[1]
    for id in ('loyalty_threshold_v1','business_operations_v1'):
        file=root/'artifacts'/id/'manifest.json'
        if file.exists():c.execute(insert(circuit_versions).values(id=id,version=1,state='ACTIVE',manifest_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),created_at=int(time.time())).on_conflict_do_nothing())
    for id,name,kind in [('eshop','ABC Shop','MERCHANT_HOLDER'),('store','Lá Living','MERCHANT_VERIFIER'),('marketplace','Order Data Issuer','ISSUER'),('logistics','Logistics Issuer','ISSUER'),('partner','Business Partner','VERIFIER'),('platform','Platform','ADMIN')]:c.execute(insert(organizations).values(id=id,name=name,kind=kind).on_conflict_do_nothing())
    c.execute(update(stores).where(stores.c.id=='eshop').values(name='ABC Shop'))
    c.execute(update(business_profiles).where(business_profiles.c.business_id=='business-demo',business_profiles.c.name.in_(['Công ty Mộc An','Kín Atelier','Kín Atelier · ABC Shop','Công ty TNHH Thương mại An Tâm'])).values(name='ABC Shop'))
    c.execute(update(users).where(users.c.id.in_(['customer','customer-low','shopper','eshop','store','store-other','business','marketplace','logistics','partner','partner-other','admin'])).values(data_origin='DEMO'))
    c.execute(update(products).where(products.c.id.in_(['e-lamp','e-tote','e-bottle','e-desk','e-journal','e-set','p-ceramics','p-diffuser','p-linen','p-tea','p-care','p-basket'])).values(data_origin='DEMO'))
    # Quarantine only identities positively classified TEST by migration0003.
    # Keep rows/signatures/history; revoke their use instead of deleting evidence.
    test_users=list(c.execute(select(users.c.id,users.c.business_id).where(users.c.data_origin=='TEST')).mappings())
    test_ids=[r['id'] for r in test_users];test_owners=test_ids+[r['business_id'] for r in test_users if r['business_id']]
    for row in c.execute(select(source_orders).where(source_orders.c.owner_id.in_(test_owners))).mappings():
        if not row['payload'].get('test'):
            c.execute(update(source_orders).where(source_orders.c.id==row['id']).values(payload={**row['payload'],'test':True}))
            c.execute(audit.insert().values(id=uid(),actor_id='SEED',org='platform',action='TEST_PROVENANCE_QUARANTINE',target_id=row['id'],created_at=int(time.time())))
    aids=select(issuances.c.attestation_id).where(issuances.c.holder_id.in_(test_ids))
    for aid in c.execute(select(attestations.c.id).where(attestations.c.id.in_(aids),attestations.c.state=='ACTIVE')).scalars():
        c.execute(update(attestations).where(attestations.c.id==aid).values(state='REVOKED'))
        c.execute(audit.insert().values(id=uid(),actor_id='SEED',org='platform',action='REVOKE_TEST_ATTESTATION',target_id=aid,created_at=int(time.time())))
    c.execute(update(requests).where(requests.c.holder_id.in_(test_ids),requests.c.state.in_(['DRAFT','OPEN'])).values(state='CANCELLED'))
    for o in c.execute(select(shop_orders).where(shop_orders.c.origin=='SEED',shop_orders.c.id.like('history-%'),shop_orders.c.state=='COMPLETED')).mappings():
        if c.execute(select(payments.c.id).where(payments.c.order_id==o['id'])).first():continue
        aid='seed-payment:'+o['id']
        c.execute(payments.insert().values(id=aid,order_id=o['id'],store_id=o['store_id'],method='COD',state='PAID',amount=o['total'],received=o['total'],refunded=o['refunded'],created_at=o['updated_at'],expires_at=o['updated_at']+1))
        c.execute(payment_events.insert().values(id=uid(),payment_id=aid,source_event_id=aid,kind='SEED_SIMULATED_COLLECTION',source=o['store_id'],amount=o['total'],actor_id='SEED',at=o['updated_at']))
        c.execute(update(shop_orders).where(shop_orders.c.id==o['id']).values(payment_state='PAID'))
print('Ecosystem seed applied; existing UI orders and stock preserved.')
