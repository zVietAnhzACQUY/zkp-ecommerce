"""Real database→commerce adapter→signed credential→Groth16→acceptance v2."""
import os,sys,subprocess,json,time,copy,secrets
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,update
from apps.api.app.main import app
from apps.api.app.app_boundaries import APPS
from apps.api.app.db import engine,users,attestations,requests,orders
from apps.api.app.commerce_db import shop_orders
from apps.api.app.runtime_v2 import activation,reconciliations,customer_source
from apps.api.app.protocol import crypto_rpc,hf,P,private_key,b64,signing_bytes
from apps.api.app.auth import uid

@pytest.fixture(scope='module',autouse=True)
def activate():
    r=subprocess.run([sys.executable,'scripts/configure_v2.py','--enable'],capture_output=True,text=True);assert r.returncode==0,r.stderr
    yield
    with engine.begin() as c:c.execute(update(activation).where(activation.c.id=='scenarios-v2').values(enabled=False))
def client(application,name='shopper',register=False):
    c=TestClient(app,client=('v2-'+uid(),40000));c.headers.update({'X-ZKP-App':application,'Origin':APPS[application]['origin']})
    email=name+'@demo.local';password=os.environ['DEMO_PASSWORD']
    if register:assert c.post('/api/auth/register',json={'email':email,'password':password}).status_code==200
    r=c.post('/api/auth/login',json={'email':email,'password':password});assert r.status_code==200,r.text
    c.headers['X-CSRF-Token']=r.json()['csrf'];return c

def call(c,path,data=None,method='POST',key=None):
    r=c.request(method,'/api'+path,json=data,headers={'Idempotency-Key':key or uid()});assert r.status_code==200,r.text;return r.json()
def paid_orders(shop,staff,n=10):
    dataset=call(shop,'/addresses/dataset',method='GET')
    addr=call(shop,'/commerce/addresses',{'recipient':'Nguyễn An','phone':'0901234567','street':'123 Phố Hàng Bài','city':'ignored','ward':'ignored','province_code':'01','ward_code':'00070','dataset_version':dataset['version']})['id'];ids=[]
    for _ in range(n):
        call(shop,'/commerce/stores/eshop/cart',{'product_id':'e-lamp','quantity':1},'PUT')
        q=call(shop,'/commerce/stores/eshop/quotes',{'address_id':addr,'payment_method':'BANK_SIM'})['id']
        id=call(shop,'/commerce/orders',{'quote_id':q})['id'];ids.append(id)
        a=call(staff,'/payments/orders/'+id,method='GET')[0]
        call(staff,'/payments/attempts/'+a['id']+'/simulate',{'event_id':uid(),'amount':a['amount'],'outcome':'PAID'})
        for state in ('CONFIRMED','SHIPPED','DELIVERED','COMPLETED'):call(staff,'/commerce/orders/'+id+'/state',{'state':state})
    time.sleep(1.05)
    return ids,addr

def receive(holder,issuer,who,issuerid='eshop'):
    id=call(holder,'/issuances',{'issuer_id':issuerid})['id']
    aid=call(issuer,'/issuances/'+id+'/approve')['attestation_id'];return call(holder,'/deliveries/'+aid,method='GET')
def presentation(holder,bundles,requestid,s='123456789'):
    request=call(holder,'/requests/'+requestid+'/claim')
    r=subprocess.run(['node','scripts/prove-v2-test.mjs'],input=json.dumps({'s':s,'bundles':bundles,**request}),text=True,capture_output=True)
    assert r.returncode==0,r.stderr
    return json.loads(r.stdout)
def bind(c,s='123456789'):
    U=crypto_rpc({'op':'pose','values':[hf('domain/v1','holder/v1'),s]})['value'];call(c,'/bindings',{'U':U});return U

def test_customer_db_adapter_refunds_and_real_acceptance():
    name='v2-'+uid();shop=client('abc-shop',name,True);staff=client('abc-business','eshop');ids,addr=paid_orders(shop,staff)
    wallet=client('customer-wallet',name);bind(wallet)
    with engine.connect() as c:
        holder=c.execute(select(users.c.id).where(users.c.email==name+'@demo.local')).scalar_one();v=customer_source(c,holder,int(time.time()))['values']
    assert v=={'spending':'6900000','completed':'10','cancelled':'0','total':'10'}
    call(staff,'/commerce/orders/'+ids[0]+'/refund-shipping',{'amount':30000,'restock':False,'reason':'Hoàn phí giao hàng'})
    bundle=receive(wallet,staff,name);assert bundle['envelope']['metadata']['schema_id']=='loyalty-combined/v2';assert bundle['opening']['spending']=='6900000'
    partner=client('partner-store',name);call(partner,'/commerce/stores/partner/cart',{'product_id':'p-ceramics','quantity':1},'PUT')
    listed=call(partner,'/commerce/stores/partner/offers',method='GET');assert listed and all(o['eligibility']=={'version':2,'parameters':{'minimum_spending':5000000,'minimum_completed_orders':10,'maximum_cancellation_bps':500}} for o in listed)
    q=call(partner,'/commerce/stores/partner/quotes',{'address_id':addr,'offer_id':'gold-living','payment_method':'COD'})['id'];quote=call(partner,'/commerce/quotes/'+q,method='GET');rid=quote['request_id']
    proof=presentation(wallet,[bundle],rid)
    for private in ('spending','completed','cancelled','total','opening','r_L'):assert '"'+private+'":' not in json.dumps(proof)
    old_id=call(wallet,'/issuances',{'issuer_id':'eshop','protocol_version':1})['id'];old_aid=call(staff,'/issuances/'+old_id+'/approve')['attestation_id'];old_bundle=call(wallet,'/deliveries/'+old_aid,method='GET')
    downgraded=copy.deepcopy(proof);downgraded['attestations']=[{'envelope':old_bundle['envelope'],'signature':old_bundle['signature']}];assert call(wallet,'/presentations',downgraded)['outcome']=='REJECTED'
    forged=copy.deepcopy(proof);forged['public_signals'][4]='9';assert call(wallet,'/presentations',forged)['outcome']=='REJECTED'
    foreign=client('customer-wallet',name);assert foreign.post('/api/presentations',json=proof,headers={'Idempotency-Key':uid()}).json()['reason_code']=='SESSION_MISMATCH'
    assert foreign.post('/api/requests/'+rid+'/decline').status_code==403
    expired=copy.deepcopy(proof);e=expired['attestations'][0]['envelope'];e['metadata'].update(attestation_id=uid(),expires_at=e['metadata']['issued_at']+1);e['metadata']['status_entry_id']=e['metadata']['attestation_id'];e['metadata_field']=hf('metadata/v1',e['metadata']);o=bundle['opening'];e['commitment']=crypto_rpc({'op':'pose','values':[hf('domain/v1','loyalty/v2'),e['metadata']['subject_binding'],o['spending'],o['completed'],o['cancelled'],o['total'],o['r'],e['metadata_field']]})['value'];expired['attestations'][0]['signature']=b64(private_key(e['metadata']['key_id']).sign(signing_bytes(e)))
    assert call(wallet,'/presentations',expired)['reason_code']=='ATTESTATION_EXPIRED'
    aid=bundle['envelope']['metadata']['attestation_id']
    assert shop.post('/api/attestations/'+aid+'/revoke').status_code==403
    assert client('abc-business','business').post('/api/attestations/'+aid+'/revoke').status_code==403
    assert client('order-data-issuer','marketplace').post('/api/attestations/'+aid+'/revoke').status_code==404
    call(staff,'/attestations/'+aid+'/revoke')
    assert call(wallet,'/presentations',proof)['reason_code']=='ATTESTATION_REVOKED'
    with engine.begin() as c:c.execute(update(attestations).where(attestations.c.id==bundle['envelope']['metadata']['attestation_id']).values(state='ACTIVE'))
    with engine.begin() as c:
        old_request=c.execute(select(requests).where(requests.c.id==rid)).mappings().one();c.execute(update(requests).where(requests.c.id==rid).values(expires_at=int(time.time())-1))
    assert call(wallet,'/presentations',proof)['reason_code']=='REQUEST_EXPIRED'
    with engine.begin() as c:c.execute(update(requests).where(requests.c.id==rid).values(expires_at=old_request['expires_at']))
    key=uid();r=call(wallet,'/presentations',proof,key=key);assert r['outcome']=='VERIFIED';assert call(wallet,'/presentations',proof,key=key)['id']==r['id']
    assert call(foreign,'/presentations',proof,key=key)['reason_code']=='SESSION_MISMATCH'
    assert call(wallet,'/presentations',proof)['outcome']=='REJECTED'
    assert call(partner,'/commerce/quotes/'+q,method='GET')['discount']==59000
    assert partner.get('/api/commerce/membership/conditions').status_code==403
    assert partner.get('/api/commerce/orders/'+ids[0]).status_code==404
    assert wallet.post('/api/presentations',json={**proof,'opening':bundle['opening']},headers={'Idempotency-Key':uid()}).status_code==422
    call(staff,'/commerce/orders/'+ids[0]+'/refunds',{'amount':690000,'restock':False,'reason':'Nhận hàng trả toàn bộ'})
    with engine.connect() as c:
        v=customer_source(c,holder,int(time.time()))['values']
        assert v['spending']=='6210000' and v['completed']=='9' and v['total']=='10' and v['cancelled']=='0'
        assert c.execute(select(attestations.c.state).where(attestations.c.id==bundle['envelope']['metadata']['attestation_id'])).scalar_one()=='SUPERSEDED'
    assert partner.post('/api/commerce/orders',json={'quote_id':q},headers={'Idempotency-Key':uid()}).status_code==409

def test_business_db_reconciliation_and_signatures():
    holder=client('abc-business','business');bind(holder);market=client('order-data-issuer','marketplace');logistics=client('logistics-issuer','logistics')
    period=call(holder,'/business/periods',method='GET')[0];body={k:period[k] for k in ('period_start','period_end')};body['business_id']='business-demo'
    call(market,'/business/cohorts/freeze',body)
    with engine.begin() as c:
        row=c.execute(select(orders).where(orders.c.issuer_id=='logistics',orders.c.payload['handover_at'].as_string()!=None).limit(1)).mappings().first()
        old=dict(row['payload']);bad={**old,'handover_at':None};c.execute(update(orders).where(orders.c.id==row['id']).values(payload=bad))
        other=c.execute(select(orders).where(orders.c.issuer_id=='logistics',orders.c.id!=row['id'],orders.c.payload['handover_at'].as_string()==None,orders.c.payload['cancelled_at'].as_string()==None).limit(1)).mappings().first()
        other_old=dict(other['payload']);c.execute(update(orders).where(orders.c.id==other['id']).values(payload={**other_old,'handover_at':old['handover_at']}))
    assert logistics.post('/api/business/cohorts/reconcile',json=body).status_code==409
    with engine.begin() as c:
        c.execute(update(orders).where(orders.c.id==row['id']).values(payload=old))
        c.execute(update(orders).where(orders.c.id==other['id']).values(payload=other_old))
    call(logistics,'/business/cohorts/reconcile',body)
    bundles=[receive(holder,market,'business','marketplace'),receive(holder,logistics,'business','logistics')]
    assert bundles[0]['opening']['h_o']==bundles[1]['opening']['h']=='1000'
    assert bundles[0]['envelope']['metadata']['reconciliation_digest']==bundles[1]['envelope']['metadata']['reconciliation_digest']
    case=call(holder,'/business/cases',{'partner_id':'partner','purpose':'Đánh giá hợp tác theo hai nguồn đối soát','period_start':period['period_start'],'period_end':period['period_end']})['id']
    partner=client('business-partner','partner');rid=call(partner,'/business/cases/'+case+'/request')['request_id'];proof=presentation(holder,bundles,rid)
    bad=copy.deepcopy(proof);bad['attestations'][1]['envelope']['metadata']['reconciliation_digest']='0'*64;assert call(holder,'/presentations',bad)['reason_code']=='INVALID_SIGNATURE'
    oldversion=copy.deepcopy(proof);oldversion['attestations'][0]['envelope']['metadata']['schema_id']='marketplace-ops/v1';assert call(holder,'/presentations',oldversion)['outcome']=='REJECTED'
    valid_signature_mismatch=copy.deepcopy(proof);envelope=valid_signature_mismatch['attestations'][1]['envelope'];envelope['metadata']['reconciliation_digest']='0'*64;envelope['metadata']['attestation_id']=uid();envelope['metadata']['status_entry_id']=envelope['metadata']['attestation_id'];envelope['metadata_field']=hf('metadata/v1',envelope['metadata']);g=bundles[1]['opening'];envelope['commitment']=crypto_rpc({'op':'pose','values':[hf('domain/v1','logistics/v2'),envelope['metadata']['subject_binding'],g['h'],g['d'],g['r'],envelope['metadata_field']]})['value'];valid_signature_mismatch['attestations'][1]['signature']=b64(private_key(envelope['metadata']['key_id']).sign(signing_bytes(envelope)))
    with engine.begin() as c:c.execute(attestations.insert().values(id=envelope['metadata']['attestation_id'],issuer_id='logistics',key_id=envelope['metadata']['key_id'],envelope=envelope,signature=valid_signature_mismatch['attestations'][1]['signature'],state='ACTIVE'))
    assert call(holder,'/presentations',valid_signature_mismatch)['reason_code']=='CONTEXT_MISMATCH'
    q_changed=copy.deepcopy(proof);q_changed['public_signals'][-1]=str((int(q_changed['public_signals'][-1])+1)%P);assert call(holder,'/presentations',q_changed)['reason_code']=='PUBLIC_SIGNALS_MISMATCH'
    assert call(holder,'/presentations',proof)['outcome']=='VERIFIED'
    receipt=call(partner,'/business/cases/'+case,method='GET');assert receipt['state']=='VERIFIED'
    for key in ('opening','spending','completed','cancelled','t','c','h','h_o','d'):assert '"'+key+'":' not in json.dumps(receipt)
    assert partner.get('/api/business/report',params={'period_start':period['period_start'],'period_end':period['period_end']}).status_code==403
    call(partner,'/business/cases/'+case+'/decision',{'decision':'APPROVED','note':'Đồng ý sau khi xem xét hồ sơ và xác minh'})


def test_disable_keeps_issued_history_and_v1_available():
    from apps.api.app.ecosystem_db import circuit_versions
    from apps.api.app.circuit_registry import circuit_available
    with engine.connect() as c:
        before=[(r.id,json.dumps(r.envelope,sort_keys=True),r.signature,r.state) for r in c.execute(select(attestations)).all()]
    r=subprocess.run([sys.executable,'scripts/configure_v2.py','--disable'],capture_output=True,text=True);assert r.returncode==0,r.stderr
    with engine.connect() as c:
        after=[(r.id,json.dumps(r.envelope,sort_keys=True),r.signature,r.state) for r in c.execute(select(attestations)).all()]
        assert sorted(before)==sorted(after)
        assert not c.execute(select(activation.c.enabled).where(activation.c.id=='scenarios-v2')).scalar_one()
        assert not circuit_available(c,'loyalty_combined_v2') and not circuit_available(c,'business_reconciled_v2')
        assert circuit_available(c,'loyalty_threshold_v1') and circuit_available(c,'business_operations_v1')
