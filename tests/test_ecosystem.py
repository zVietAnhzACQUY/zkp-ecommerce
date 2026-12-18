"""App boundaries and money transitions against a fresh, isolated Postgres DB."""
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,update
from apps.api.app.main import app
from apps.api.app.app_boundaries import APPS,cookie_name
from apps.api.app.db import engine,users,orders as source_orders
from apps.api.app.commerce_db import shop_orders,quotes
from apps.api.app.ecosystem_db import payments,outbox,payment_events,inventory_movements
from apps.api.app.auth import uid

def client(application,account='shopper'):
    c=TestClient(app,client=('ecosystem-'+uid(),40000));c.headers.update({'X-ZKP-App':application,'Origin':APPS[application]['origin']})
    r=c.post('/api/auth/login',json={'email':account+'@demo.local','password':os.environ['DEMO_PASSWORD']});assert r.status_code==200,r.text
    c.headers['X-CSRF-Token']=r.json()['csrf'];return c
def ok(c,path,body=None,method='POST'):
    r=c.request(method,'/api'+path,json=body,headers={'Idempotency-Key':uid()});assert r.status_code==200,r.text;return r.json()
def checkout(c,method='BANK_SIM',slug='eshop'):
    data=ok(c,'/addresses/dataset',method='GET')
    address=ok(c,'/commerce/addresses',{'recipient':'Khách mô phỏng','phone':'0901234567','street':'123 Đường Minh Họa','city':'ignored','ward':'ignored','province_code':'01','ward_code':'00070','dataset_version':data['version'],'is_default':True})
    ok(c,'/commerce/stores/'+slug+'/cart',{'product_id':'p-ceramics' if slug=='partner' else 'e-lamp','quantity':1},'PUT')
    return ok(c,'/commerce/stores/'+slug+'/quotes',{'address_id':address['id'],'payment_method':method})['id']

def test_sessions_are_app_bound_even_if_cookie_is_copied():
    shop=client('abc-shop');assert cookie_name('abc-shop') in shop.cookies
    wallet=TestClient(app);wallet.headers['X-ZKP-App']='customer-wallet';wallet.cookies.set(cookie_name('customer-wallet'),shop.cookies[cookie_name('abc-shop')])
    assert wallet.get('/api/auth/me').status_code==401
    assert shop.get('/api/commerce/stores/partner/products').status_code==403
    assert shop.get('/api/issuances').status_code==403
    assert client('partner-store').get('/api/commerce/membership').status_code==403
    assert client('customer-wallet').get('/api/commerce/orders').status_code==403

def test_binding_ensure_registers_missing_binding_without_replacing_existing_wallet():
    email='wallet-check-'+uid()+'@experiment.local'
    password='WalletCheck-'+uid()
    shop=client('abc-shop')
    ok(shop,'/auth/register',{'email':email,'password':password})
    wallet=TestClient(app)
    wallet.headers.update({'X-ZKP-App':'customer-wallet','Origin':APPS['customer-wallet']['origin']})
    user=ok(wallet,'/auth/login',{'email':email,'password':password})
    wallet.headers['X-CSRF-Token']=user['csrf']
    assert ok(wallet,'/bindings/ensure',{'U':'123'})=={'U':'123'}
    assert ok(wallet,'/bindings/ensure',{'U':'123'})=={'U':'123'}
    assert wallet.post('/api/bindings/ensure',json={'U':'124'}).status_code==409
    assert ok(wallet,'/bindings/ensure',{'U':'123'})=={'U':'123'}
    assert wallet.post('/api/bindings/ensure',json={'U':'0'}).status_code==422

def test_exact_origin_csrf_and_role():
    c=client('abc-shop');c.headers['Origin']=APPS['partner-store']['origin']
    assert c.post('/api/auth/logout').status_code==403
    c.headers['Origin']=APPS['abc-shop']['origin'];c.headers['X-CSRF-Token']='wrong'
    assert c.post('/api/auth/logout').status_code==403
    x=TestClient(app);x.headers.update({'X-ZKP-App':'customer-wallet','Origin':APPS['customer-wallet']['origin']})
    assert x.post('/api/auth/login',json={'email':'admin@demo.local','password':'incorrect'}).status_code==401
    assert x.post('/api/auth/login',json={'email':'admin@demo.local','password':os.environ['DEMO_PASSWORD']}).status_code==403

def test_concurrent_registration_returns_one_account_and_one_conflict():
    from concurrent.futures import ThreadPoolExecutor
    account={'email':uid()+'@example.local','password':uid()}
    def register(_):
        with TestClient(app,client=('signup-'+uid(),40000)) as c:
            return c.post('/api/auth/register',json=account,headers={
                'X-ZKP-App':'abc-shop','Origin':APPS['abc-shop']['origin'],
            }).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(register,range(2)))==[200,409]

def test_period_outside_calendar_returns_validation_error():
    holder=client('abc-business','business')
    response=holder.get('/api/business/report',params={'period_start':10**25,'period_end':10**25+1})
    assert response.status_code==422 and response.json()['detail']=='PERIOD_NOT_CLOSED'

def test_handoff_wrong_account_state_session_expiry_and_callback():
    shop=client('abc-shop');wallet=client('customer-wallet');h=ok(shop,'/handoffs',{'action':'CREDENTIAL'})
    assert set(h)=={'id','state','url'}
    assert 'credential=' not in h['url'] and 'token=' not in h['url']
    path='/handoffs/'+h['id']+'?state='+h['state']
    assert ok(wallet,path,method='GET')['callback']==APPS['abc-shop']['origin']+'/eshop/membership'
    assert wallet.get('/api/handoffs/'+h['id']+'?state=wrong').status_code==404
    assert client('customer-wallet','customer-low').get('/api'+path).status_code==404
    assert client('abc-shop').get('/api'+path).status_code==403
    assert shop.post('/api/handoffs',json={'action':'CREDENTIAL','callback':'https://evil.invalid'}).status_code==422
    ok(wallet,'/handoffs/'+h['id']+'/finish',{'state':h['state']})
    assert ok(shop,path,method='GET')['state']=='FINISHED'
    pending=ok(shop,'/handoffs',{'action':'CREDENTIAL'})
    ok(shop,'/auth/logout')
    assert wallet.get('/api/handoffs/'+pending['id'],params={'state':pending['state']}).status_code==410
    assert wallet.post('/api/handoffs/'+pending['id']+'/finish',json={'state':pending['state']}).status_code==410

@pytest.mark.parametrize('method',['BANK_SIM','EWALLET_SIM'])
def test_payment_forgery_duplicate_org_amount_and_late_refund(method):
    c=client('abc-shop');staff=client('abc-business','eshop');q=checkout(c,method)
    id=ok(c,'/commerce/orders',{'quote_id':q})['id'];a=ok(c,'/payments/orders/'+id,method='GET')[0]
    event={'event_id':uid(),'amount':a['amount'],'outcome':'PAID'}
    assert c.post('/api/payments/attempts/'+a['id']+'/simulate',json=event).status_code==403
    assert client('partner-store','store').post('/api/payments/attempts/'+a['id']+'/simulate',json=event).status_code==404
    assert staff.post('/api/payments/attempts/'+a['id']+'/simulate',json={**event,'amount':1}).status_code==409
    ok(c,'/payments/orders/'+id+'/claim');assert ok(c,'/commerce/orders/'+id,method='GET')['payment_state']=='UNPAID'
    ok(c,'/commerce/orders/'+id+'/state',{'state':'CANCELLED'})
    assert ok(staff,'/payments/attempts/'+a['id']+'/simulate',event)['state']=='LATE_REVIEW'
    assert ok(staff,'/payments/attempts/'+a['id']+'/simulate',event)['replayed']
    assert ok(c,'/commerce/orders/'+id,method='GET')['state']=='CANCELLED'
    refund={'event_id':uid(),'reason':'Thu đến sau khi khách hủy đơn'}
    assert ok(staff,'/payments/attempts/'+a['id']+'/refund-cancelled',refund)['state']=='REFUNDED'
    assert ok(staff,'/payments/attempts/'+a['id']+'/refund-cancelled',refund)['replayed']
    assert staff.post('/api/payments/attempts/'+a['id']+'/refund-cancelled',json={**refund,'event_id':uid()}).status_code==409
    assert client('partner-store').get('/api/commerce/orders/'+id).status_code==404

def test_cod_requires_authorized_collection_and_paid_completion():
    c=client('abc-shop');staff=client('abc-business','eshop');q=checkout(c,'COD');id=ok(c,'/commerce/orders',{'quote_id':q})['id'];a=ok(staff,'/payments/orders/'+id,method='GET')[0]
    body={'event_id':uid(),'amount':a['amount'],'outcome':'PAID'}
    assert staff.post('/api/payments/attempts/'+a['id']+'/simulate',json=body).status_code==409
    for state in ['CONFIRMED','SHIPPED','DELIVERED']:ok(staff,'/commerce/orders/'+id+'/state',{'state':state})
    assert staff.post('/api/commerce/orders/'+id+'/state',json={'state':'COMPLETED'}).status_code==409
    ok(staff,'/payments/attempts/'+a['id']+'/simulate',body);ok(staff,'/commerce/orders/'+id+'/state',{'state':'COMPLETED'})
    with engine.connect() as db:
        order=db.execute(select(shop_orders).where(shop_orders.c.id==id)).mappings().one()
        payload=db.execute(select(source_orders.c.payload).where(source_orders.c.source_order_id==order['source_id'],source_orders.c.issuer_id=='eshop')).scalar_one()
        assert payload['goods_vnd']==order['subtotal']-order['discount']
        assert db.execute(select(inventory_movements.c.id).where(inventory_movements.c.order_id==id)).first()

def test_failed_attempt_retry_and_outbox_idempotency():
    c=client('abc-shop');staff=client('abc-business','eshop');issuer=client('order-data-issuer','marketplace');q=checkout(c);id=ok(c,'/commerce/orders',{'quote_id':q})['id'];a=ok(c,'/payments/orders/'+id,method='GET')[0]
    ok(staff,'/payments/attempts/'+a['id']+'/simulate',{'event_id':uid(),'amount':a['amount'],'outcome':'FAILED'})
    r=ok(c,'/payments/orders/'+id+'/retry');assert r['id']!=a['id'];assert ok(c,'/payments/orders/'+id+'/retry')['id']==r['id']
    with engine.connect() as db:eid=db.execute(select(outbox.c.id).where(outbox.c.order_id==id)).scalar_one()
    assert ok(issuer,'/ecosystem/sync/'+eid+'/process')['state']=='PROCESSED';assert ok(issuer,'/ecosystem/sync/'+eid+'/process')['replayed']
    assert client('logistics-issuer','logistics').post('/api/ecosystem/sync/'+eid+'/process').status_code==403
    with engine.connect() as db:assert db.execute(select(source_orders.c.payload).where(source_orders.c.source_order_id==id,source_orders.c.issuer_id=='marketplace')).scalar_one()['handover_at'] is None


def test_circuit_pause_and_manifest_pin_are_enforced():
    from apps.api.app.circuit_registry import circuit_available
    admin=client('platform-admin','admin')
    try:
        ok(admin,'/ecosystem/admin/circuits/loyalty_threshold_v1/state',{'state':'PAUSED'})
        with engine.begin() as db:assert not circuit_available(db,'loyalty_threshold_v1')
        assert admin.post('/api/ecosystem/admin/circuits/arbitrary-vkey/state',json={'state':'ACTIVE'}).status_code==404
    finally:ok(admin,'/ecosystem/admin/circuits/loyalty_threshold_v1/state',{'state':'ACTIVE'})
    with engine.begin() as db:assert circuit_available(db,'loyalty_threshold_v1')


def test_missing_manifest_is_visible_and_can_be_paused(monkeypatch,tmp_path):
    from apps.api.app import circuit_registry
    admin=client('platform-admin','admin')
    path='/ecosystem/admin/circuits/loyalty_threshold_v1/state'
    with monkeypatch.context() as patch:
        patch.setattr(circuit_registry,'ROOT',tmp_path)
        rows=ok(admin,'/ecosystem/admin/circuits',method='GET')
        assert rows and all(r['integrity']=='MISMATCH' and r['constraints'] is None for r in rows)
        try:
            ok(admin,path,{'state':'PAUSED'})
            assert admin.post('/api'+path,json={'state':'ACTIVE'}).status_code==409
        finally:
            patch.undo()
            ok(admin,path,{'state':'ACTIVE'})

def test_retained_test_provenance_is_not_a_live_account_or_product():
    from apps.api.app.commerce_db import products
    from apps.api.app.auth import password_hash
    id='retained-test-'+uid()
    with engine.begin() as db:
        db.execute(users.insert().values(id=id,email=id+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role='CUSTOMER',org=id,disabled=False,data_origin='TEST'))
        db.execute(products.insert().values(id=id,store_id='eshop',category_id='e-home',name='Retained test record',description='Retained record for provenance audit',image='/products/lamp.svg',price=1,stock=1,active=True,featured=False,version=1,data_origin='TEST'))
    c=TestClient(app);c.headers.update({'X-ZKP-App':'abc-shop','Origin':APPS['abc-shop']['origin']})
    assert c.post('/api/auth/login',json={'email':id+'@demo.local','password':os.environ['DEMO_PASSWORD']}).status_code==401
    assert c.get('/api/commerce/stores/eshop/products/'+id).status_code==404
    real=client('abc-shop')
    assert real.put('/api/commerce/stores/eshop/cart',json={'product_id':id,'quantity':1}).status_code==404
