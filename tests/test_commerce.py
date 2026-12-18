"""Risk-based commerce tests on real isolated Postgres, real Groth16 for checkout."""
import json,os,subprocess,time,copy
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,update,func
from apps.api.app.main import app
from apps.api.app.db import engine,users,orders as source_orders,imports,attestations,requests,results
from apps.api.app.commerce_db import products,shop_orders,quotes,offers,refunds,cases,business_profiles
from apps.api.app.auth import uid,now,password_hash
from apps.api.app.config import ROOT,ORIGIN
from apps.api.app.protocol import hf

def login(id):
    c=TestClient(app,client=('test-'+id,50000));c.headers['Origin']=ORIGIN
    r=c.post('/api/auth/login',json={'email':id+'@demo.local','password':os.environ['DEMO_PASSWORD']});assert r.status_code==200,r.text;c.headers['X-CSRF-Token']=r.json()['csrf'];return c

def test_catalog_search_uses_product_name_and_normalizes_vietnamese():
    with TestClient(app) as client:
        path='/api/commerce/stores/eshop/products'
        response=client.get(path,params={'q':'k'})
        assert response.status_code==200
        rows=response.json()
        assert {row['id'] for row in rows if row['id'].startswith('e-')}=={'e-desk','e-journal'}
        assert all('k' in row['name'].lower() for row in rows)
        for keyword in ('kệ bàn','KE BAN','   KE   BAN   '):
            assert [row['id'] for row in client.get(path,params={'q':keyword}).json()]==['e-desk']
        for keyword in ('inox','khongcoketqua-zzzz','%','_'):
            assert client.get(path,params={'q':keyword}).json()==[]
        unfiltered=client.get(path).json()
        assert client.get(path,params={'q':'   '}).json()==unfiltered
        assert client.get(path,params={'sort':'featured'}).json()==client.get(path,params={'sort':'name'}).json()
        for sort,reverse in [('price_asc',False),('price_desc',True)]:
            prices=[row['price'] for row in client.get(path,params={'sort':sort}).json()]
            assert prices==sorted(prices,reverse=reverse)
        assert [row['id'] for row in client.get(path,params={'q':'k','category':'e-everyday'}).json()]==[]
        assert client.get(path,params={'q':'k'*101}).status_code==422
def ok(c,path,body=None,method='POST',key=None):
    r=c.request(method,'/api'+path,**({'json':body} if body is not None else {}),headers={'Idempotency-Key':key or uid()});assert r.status_code==200,r.text;return r.json()
@pytest.fixture(scope='module')
def env():
    tag=uid()[:8];ids=['buyer-'+tag,'other-'+tag];pids=['stock-'+tag,'single-'+tag,'partner-'+tag]
    with engine.begin() as db:
        for id in ids:db.execute(users.insert().values(id=id,email=id+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role='CUSTOMER',org=id,business_id=None,disabled=False))
        for id,sid,price,stock in [(pids[0],'eshop',600000,50),(pids[1],'eshop',700000,1),(pids[2],'store',600000,50)]:db.execute(products.insert().values(id=id,store_id=sid,category_id='e-home' if sid=='eshop' else 'p-kitchen',name='Test product '+id,description='Sản phẩm dành riêng cho kiểm thử giao dịch.',image='/products/lamp.svg',price=price,stock=stock,active=True,featured=False,version=1))
    cs={id:login(id) for id in [*ids,'eshop','store','store-other','partner']}
    addresses={id:ok(cs[id],'/commerce/addresses',{'recipient':'Người thử nghiệm','phone':'0901234567','street':'123 Đường Thử Nghiệm','ward':'Phường mô phỏng','city':'TP. Hồ Chí Minh'})['id'] for id in ids}
    yield {'users':ids,'products':pids,'clients':cs,'addresses':addresses}
    with engine.begin() as db:
        db.execute(update(products).where(products.c.id.in_(pids)).values(active=False))
        db.execute(update(shop_orders).where(shop_orders.c.user_id.in_(ids)).values(origin='TEST'))
        db.execute(update(users).where(users.c.id.in_(ids)).values(disabled=True))
    for c in cs.values():c.close()
def cart(c,slug,pid,qty):return ok(c,'/commerce/stores/'+slug+'/cart',{'product_id':pid,'quantity':qty},'PUT')
def newquote(e,slug='eshop',user=0,pid=None,quantity=1,offer=None):
    id=e['users'][user];c=e['clients'][id];cart(c,slug,pid or e['products'][0],quantity)
    return c,ok(c,'/commerce/stores/'+slug+'/quotes',{'address_id':e['addresses'][id],'offer_id':offer})['id']
def placed(e,qty=1):
    c,q=newquote(e,quantity=qty);o=ok(c,'/commerce/orders',{'quote_id':q});return c,o['id']
def complete(e,id):
    for state in ['CONFIRMED','SHIPPED','DELIVERED','COMPLETED']:ok(e['clients']['eshop'],'/commerce/orders/'+id+'/state',{'state':state})
def credential(e,c):
    g=json.load(open('fixtures/golden.json',encoding='utf8'));ok(c,'/bindings',{'U':g['U']});i=ok(c,'/issuances',{'issuer_id':'eshop'});aid=ok(e['clients']['eshop'],'/issuances/'+i['id']+'/approve')['attestation_id'];return ok(c,'/deliveries/'+aid,method='GET')
def proof_for(c,rid,bundle):
    req=ok(c,'/requests/'+rid+'/claim');g=json.load(open('fixtures/golden.json',encoding='utf8'));b=bundle
    input={'s':g['s'],'U':g['U'],'q':req['q'],'spending':b['opening']['spending'],'r_L':b['opening']['r'],'C_L':b['envelope']['commitment'],'m_L':b['envelope']['metadata_field'],'minimum_spending':str(req['request']['policy_parameters']['minimum_spending'])}
    r=subprocess.run(['node','tests/prove.mjs'],input=json.dumps({'circuit_id':'loyalty_threshold_v1','input':input}),text=True,capture_output=True,cwd=ROOT,timeout=60);assert r.returncode==0,'Test-local prover failed'
    return {'request_id':rid,'circuit_id':'loyalty_threshold_v1','attestations':[{k:b[k] for k in ['envelope','signature']}],**json.loads(r.stdout)}
def test_cart_price_stock_and_cross_store(env):
    c,q=newquote(env,quantity=2);quote=ok(c,'/commerce/quotes/'+q,method='GET');assert quote['subtotal']==1200000 and quote['total']==1230000
    assert c.put('/api/commerce/stores/eshop/cart',json={'product_id':env['products'][0],'quantity':99}).status_code==409
    assert c.put('/api/commerce/stores/eshop/cart',json={'product_id':env['products'][2],'quantity':1}).status_code==404
    assert c.post('/api/commerce/orders',json={'quote_id':q,'discount':1200000}).status_code==422
    cart(c,'eshop',env['products'][0],0);assert ok(c,'/commerce/stores/eshop/cart',method='GET')['subtotal']==0
def test_concurrent_orders_no_oversell(env):
    pairs=[newquote(env,pid=env['products'][1],user=i) for i in [0,1]]
    # Remove the other SKU from previous tests to keep each cart a single unit.
    for i,(c,q) in enumerate(pairs):cart(c,'eshop',env['products'][0],0)
    pairs=[newquote(env,pid=env['products'][1],user=i) for i in [0,1]]
    with ThreadPoolExecutor(2) as pool:rs=list(pool.map(lambda v:v[0].post('/api/commerce/orders',json={'quote_id':v[1]},headers={'Idempotency-Key':uid()}),pairs))
    assert sorted(r.status_code for r in rs)==[200,409]
    with engine.connect() as db:assert db.execute(select(products.c.stock).where(products.c.id==env['products'][1])).scalar()==0
    # Cancel the accepted order to restore stock without resetting the database.
    for (c,_),r in zip(pairs,rs):
        if r.status_code==200:ok(c,'/commerce/orders/'+r.json()['id']+'/state',{'state':'CANCELLED'})
def test_order_idempotency_cancel_and_permissions(env):
    c,q=newquote(env,quantity=2);key=uid();one=ok(c,'/commerce/orders',{'quote_id':q},key=key);two=ok(c,'/commerce/orders',{'quote_id':q},key=key);assert one['id']==two['id']
    id=one['id'];assert env['clients'][env['users'][1]].get('/api/commerce/orders/'+id).status_code==404
    assert env['clients']['store'].get('/api/commerce/orders/'+id).status_code==404
    assert c.post('/api/commerce/orders/'+id+'/state',json={'state':'COMPLETED'}).status_code==403
    with engine.connect() as db:before=db.execute(select(products.c.stock).where(products.c.id==env['products'][0])).scalar()
    ok(c,'/commerce/orders/'+id+'/state',{'state':'CANCELLED'});ok(c,'/commerce/orders/'+id+'/state',{'state':'CANCELLED'})
    with engine.connect() as db:assert db.execute(select(products.c.stock).where(products.c.id==env['products'][0])).scalar()==before+2
    assert env['clients']['eshop'].post('/api/commerce/orders/'+id+'/state',json={'state':'CONFIRMED'}).status_code==409
def test_completed_order_membership_refund_and_snapshot(env):
    c,id=placed(env,qty=2);complete(env,id)
    created=ok(c,'/commerce/orders/'+id,method='GET')['created_at']
    while now()<=created:time.sleep(.05)
    before=ok(c,'/commerce/membership',method='GET')['current_spending'];b=credential(env,c);aid=b['envelope']['metadata']['attestation_id']
    key=uid();r=ok(env['clients']['eshop'],'/commerce/orders/'+id+'/refunds',{'amount':200000,'restock':False,'reason':'Hoàn một phần do điều chỉnh'},key=key)
    assert ok(env['clients']['eshop'],'/commerce/orders/'+id+'/refunds',{'amount':200000,'restock':False,'reason':'Hoàn một phần do điều chỉnh'},key=key)['id']==r['id']
    assert ok(c,'/commerce/membership',method='GET')['current_spending']==before-200000
    with engine.connect() as db:assert db.execute(select(attestations.c.state).where(attestations.c.id==aid)).scalar()=='SUPERSEDED'
    assert env['clients']['eshop'].post('/api/commerce/orders/'+id+'/refunds',json={'amount':1200000,'reason':'Vượt số tiền đã thu','restock':False},headers={'Idempotency-Key':uid()}).status_code==409
def test_full_return_restocks_once(env):
    c,id=placed(env);complete(env,id)
    with engine.connect() as db:before=db.execute(select(products.c.stock).where(products.c.id==env['products'][0])).scalar()
    key=uid();body={'amount':600000,'restock':True,'reason':'Nhận lại toàn bộ hàng theo mô phỏng'}
    ok(env['clients']['eshop'],'/commerce/orders/'+id+'/refunds',body,key=key);ok(env['clients']['eshop'],'/commerce/orders/'+id+'/refunds',body,key=key)
    with engine.connect() as db:assert db.execute(select(products.c.stock).where(products.c.id==env['products'][0])).scalar()==before+1
def test_partner_grant_real_proof_and_checkout_scope(env):
    c=env['clients'][env['users'][0]];g=json.load(open('fixtures/golden.json',encoding='utf8'))
    # Trusted E-Shop historical source for this fresh test account, not client-supplied counters.
    with engine.begin() as db:
        batch=uid();db.execute(imports.insert().values(id=batch,issuer_id='eshop',actor_id='eshop',file_digest='a'*64,state='VALIDATED',created_at=now()))
        db.execute(source_orders.insert().values(id=uid(),issuer_id='eshop',owner_id=env['users'][0],source_order_id=uid(),batch_id=batch,created_at=now()-86400,payload={'test':False,'status':'completed','goods_vnd':12000000,'refunds':[]}))
    b=credential(env,c);env['bundle']=b;c,q=newquote(env,slug='partner',pid=env['products'][2],offer='gold-living')
    quote=ok(c,'/commerce/quotes/'+q,method='GET');payload=proof_for(c,quote['request_id'],b);key=uid();r=ok(c,'/presentations',payload,key=key);assert r['outcome']=='VERIFIED',r
    assert ok(c,'/presentations',payload,key=key)['id']==r['id']
    quote=ok(c,'/commerce/quotes/'+q,method='GET');assert quote['discount']==60000 and quote['total']==570000
    # Changing the cart invalidates the grant; copied proof cannot authorize another order.
    cart(c,'partner',env['products'][2],2);assert c.post('/api/commerce/orders',json={'quote_id':q},headers={'Idempotency-Key':uid()}).status_code==409
    c,newq=newquote(env,slug='partner',pid=env['products'][2],offer='gold-living');newquote_row=ok(c,'/commerce/quotes/'+newq,method='GET')
    wrong=copy.deepcopy(payload);wrong['request_id']=newquote_row['request_id'];ok(c,'/requests/'+wrong['request_id']+'/claim')
    assert ok(c,'/presentations',wrong)['reason_code']=='PUBLIC_SIGNALS_MISMATCH'
    newpayload=proof_for(c,newquote_row['request_id'],b);assert ok(c,'/presentations',newpayload)['outcome']=='VERIFIED'
    order=ok(c,'/commerce/orders',{'quote_id':newq});assert ok(c,'/commerce/orders/'+order['id'],method='GET')['discount']==60000
    # Store account cannot see E-Shop source/membership or any private delivery.
    store=env['clients']['store'];assert store.get('/api/commerce/membership').status_code==403;assert store.get('/api/sources').status_code==403
    response=store.get('/api/commerce/orders/'+order['id']);assert response.status_code==200
    assert all(k not in response.text for k in ['metadata_field','opening','goods_vnd','12000000'])
def test_expired_request_and_quote_no_acceptance(env):
    c,q=newquote(env,slug='partner',pid=env['products'][2],offer='gold-living');quote=ok(c,'/commerce/quotes/'+q,method='GET');p=proof_for(c,quote['request_id'],env['bundle'])
    with engine.begin() as db:db.execute(update(requests).where(requests.c.id==p['request_id']).values(expires_at=now()))
    assert ok(c,'/presentations',p)['reason_code']=='REQUEST_EXPIRED'
    with engine.begin() as db:db.execute(update(quotes).where(quotes.c.id==q).values(expires_at=now()))
    assert c.post('/api/commerce/orders',json={'quote_id':q},headers={'Idempotency-Key':uid()}).json()['detail']=='CHECKOUT_EXPIRED'
def test_offer_change_and_price_change_revalidate(env):
    c,q=newquote(env,slug='partner',pid=env['products'][2],offer='gold-living');quote=ok(c,'/commerce/quotes/'+q,method='GET');p=proof_for(c,quote['request_id'],env['bundle'])
    with engine.begin() as db:
        old=dict(db.execute(select(offers).where(offers.c.id=='gold-living')).mappings().one());db.execute(update(offers).where(offers.c.id=='gold-living').values(version=old['version']+1))
    try:assert ok(c,'/presentations',p)['reason_code']=='OFFER_CHANGED'
    finally:
        with engine.begin() as db:db.execute(update(offers).where(offers.c.id=='gold-living').values(version=old['version']))
    c,q=newquote(env,slug='partner',pid=env['products'][2],offer='gold-living');quote=ok(c,'/commerce/quotes/'+q,method='GET');p=proof_for(c,quote['request_id'],env['bundle']);assert ok(c,'/presentations',p)['outcome']=='VERIFIED'
    with engine.begin() as db:db.execute(update(products).where(products.c.id==env['products'][2]).values(price=610000,version=2))
    try:assert c.post('/api/commerce/orders',json={'quote_id':q},headers={'Idempotency-Key':uid()}).json()['detail']=='CHECKOUT_CHANGED'
    finally:
        with engine.begin() as db:db.execute(update(products).where(products.c.id==env['products'][2]).values(price=600000,version=1))
def test_catalog_update_rejects_stale_stock_form(env):
    with engine.connect() as db:p=dict(db.execute(select(products).where(products.c.id==env['products'][0])).mappings().one())
    body={k:p[k] for k in ['category_id','name','description','image','price','stock','active','featured']};body.update(expected_version=p['version'],expected_stock=p['stock']+1)
    assert env['clients']['eshop'].put('/api/commerce/manage/products/'+p['id'],json=body).json()['detail']=='CATALOG_CHANGED_REFRESH'
    body['expected_stock']=p['stock'];assert env['clients']['store'].put('/api/commerce/manage/products/'+p['id'],json=body).status_code==404
    body['price']=605000
    assert env['clients']['eshop'].put('/api/commerce/manage/products/'+p['id'],json=body).status_code==200
    listed=env['clients'][env['users'][0]].get('/api/commerce/stores/eshop/products',params={'q':p['id'],'category':'e-home','sort':'price_asc','in_stock':'true'}).json()
    assert len(listed)==1 and listed[0]['price']==605000 and listed[0]['id']==p['id']
    assert env['clients'][env['users'][0]].get('/api/commerce/stores/partner/products',params={'q':p['id']}).json()==[]
