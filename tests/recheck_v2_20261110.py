"""Additional v2 rejection controls; disposable DB is enforced by conftest."""
import copy,json,subprocess,sys,time
from pathlib import Path
import pytest
from sqlalchemy import select,update
import test_v2_runtime as h
from apps.api.app.db import engine,requests,attestations,results
from apps.api.app.protocol import crypto_rpc,hf,b64,private_key,signing_bytes
from apps.api.app.auth import uid

OUT=Path('.local/recheck-20261110/supplemental-api.jsonl')
def record(scenario,case,expected,actual):
    with OUT.open('a',encoding='utf-8') as f:f.write(json.dumps({'at':time.time(),'scenario':scenario,'case':case,'expected':expected,'actual':actual,'passed':actual==expected})+'\n')
    assert actual==expected,case

@pytest.fixture(scope='module')
def env():
    assert engine.url.database.startswith('zkp_test_run_')
    r=subprocess.run([sys.executable,'scripts/configure_v2.py','--enable'],capture_output=True,text=True);assert r.returncode==0
    staff=h.client('abc-business','eshop');market=h.client('order-data-issuer','marketplace');logistics=h.client('logistics-issuer','logistics')
    name='recheck-'+uid();shop=h.client('abc-shop',name,True);ids,address=h.paid_orders(shop,staff)
    customer=h.client('customer-wallet',name);h.bind(customer);customer_bundles=[h.receive(customer,staff,name)]
    store=h.client('partner-store',name);h.call(store,'/commerce/stores/partner/cart',{'product_id':'p-ceramics','quantity':1},'PUT')
    business=h.client('abc-business','business');h.bind(business)
    period=h.call(business,'/business/periods',method='GET')[0];period={k:period[k] for k in ['period_start','period_end']}
    context={'business_id':'business-demo',**period};h.call(market,'/business/cohorts/freeze',context);h.call(logistics,'/business/cohorts/reconcile',context)
    bundles=[h.receive(business,market,'business','marketplace'),h.receive(business,logistics,'business','logistics')]
    partner=h.client('business-partner','partner')
    return {'loyalty':{'holder':customer,'verifier':store,'bundles':customer_bundles,'address':address,'issuer':staff},'business':{'holder':business,'verifier':partner,'bundles':bundles,'period':period,'issuer':market}}

def request(e,scenario):
    if scenario=='loyalty':
        q=h.call(e['verifier'],'/commerce/stores/partner/quotes',{'address_id':e['address'],'offer_id':'gold-living','payment_method':'COD'})['id']
        return q,h.call(e['verifier'],'/commerce/quotes/'+q,method='GET')['request_id']
    case=h.call(e['holder'],'/business/cases',{'partner_id':'partner','purpose':'Recheck 20261110 additional v2 controls',**e['period']})['id']
    return case,h.call(e['verifier'],'/business/cases/'+case+'/request')['request_id']

@pytest.mark.parametrize('scenario',['loyalty','business'])
def test_additional_context_and_policy_controls(env,scenario):
    e=env[scenario];context,rid=request(e,scenario);payload=h.presentation(e['holder'],e['bundles'],rid)
    def submit(p):return h.call(e['holder'],'/presentations',p)
    bad=copy.deepcopy(payload);bad['public_signals'][1],bad['public_signals'][2]=bad['public_signals'][2],bad['public_signals'][1]
    record(scenario,'reordered-public-signals','PUBLIC_SIGNALS_MISMATCH',submit(bad)['reason_code'])
    if scenario=='business':
        bad=copy.deepcopy(payload);bad['attestations']=bad['attestations'][:1]
        record(scenario,'missing-one-credential','CONTEXT_MISMATCH',submit(bad)['reason_code'])
    claimed=h.call(e['holder'],'/requests/'+rid+'/claim');weaker=copy.deepcopy(claimed)
    key='minimum_spending' if scenario=='loyalty' else 'delivery_min_bps';weaker['request']['policy_parameters'][key]-=1
    raw=subprocess.run(['node','scripts/prove-v2-test.mjs'],input=json.dumps({'s':'123456789','bundles':e['bundles'],**weaker}),text=True,capture_output=True);assert raw.returncode==0
    weak=json.loads(raw.stdout)
    record(scenario,'weaker-threshold-proof-is-cryptographically-valid',True,crypto_rpc({'op':'verify','circuit_id':weak['circuit_id'],'proof':weak['proof'],'public_signals':weak['public_signals']})['valid'])
    record(scenario,'weaker-threshold-proof-rejected-by-policy','PUBLIC_SIGNALS_MISMATCH',submit(weak)['reason_code'])
    for field,value in [('operation_id','audit-other-operation'),('verifier_id','audit-other-verifier'),('policy_id','gold' if scenario=='loyalty' else 'operations-95-3'),('policy_parameters',weaker['request']['policy_parameters'])]:
        with engine.begin() as c:
            old=c.execute(select(requests.c.body).where(requests.c.id==rid)).scalar_one();c.execute(update(requests).where(requests.c.id==rid).values(body={**old,field:value}))
        try:record(scenario,'changed-request-'+field,'POLICY_NOT_ALLOWED' if field.startswith('policy') else 'CONTEXT_MISMATCH',submit(payload)['reason_code'])
        finally:
            with engine.begin() as c:c.execute(update(requests).where(requests.c.id==rid).values(body=old))
    if scenario=='business':
        for field,value in [('business_id','audit-other-business'),('cutoff_at',e['bundles'][0]['envelope']['metadata']['cutoff_at']+1)]:
            bad=copy.deepcopy(payload);signed=bad['attestations'][0];E=signed['envelope'];aid=E['metadata']['attestation_id'];E['metadata'][field]=value;E['metadata_field']=hf('metadata/v1',E['metadata']);signed['signature']=b64(private_key(E['metadata']['key_id']).sign(signing_bytes(E)))
            with engine.begin() as c:
                old=dict(c.execute(select(attestations).where(attestations.c.id==aid)).mappings().one());c.execute(update(attestations).where(attestations.c.id==aid).values(envelope=E,signature=signed['signature']))
            try:record(scenario,'valid-signature-wrong-'+field,'CONTEXT_MISMATCH',submit(bad)['reason_code'])
            finally:
                with engine.begin() as c:c.execute(update(attestations).where(attestations.c.id==aid).values(envelope=old['envelope'],signature=old['signature']))
    record(scenario,'unchanged-positive-control','VERIFIED',submit(payload)['outcome'])
    with engine.connect() as c:
        stored=c.execute(select(results.c.presentation).where(results.c.request_id==rid)).scalar_one()
        record(scenario,'stored-presentation-equals-public-payload',True,stored==payload)
    context2,rid2=request(e,scenario);p2=h.presentation(e['holder'],e['bundles'],rid2)
    h.call(e['holder'],'/requests/'+rid2+'/decline')
    record(scenario,'holder-declined-request','REQUEST_CONSUMED',submit(p2)['reason_code'])
    context3,rid3=request(e,scenario);p3=h.presentation(e['holder'],e['bundles'],rid3)
    if scenario=='loyalty':
        h.call(e['verifier'],'/commerce/stores/partner/cart',{'product_id':'p-ceramics','quantity':2},'PUT')
        record(scenario,'cart-changed-after-request','CHECKOUT_CHANGED',submit(p3)['reason_code'])
    else:
        record(scenario,'verified-before-revocation','VERIFIED',submit(p3)['outcome'])
        aid=e['bundles'][0]['envelope']['metadata']['attestation_id'];h.call(e['issuer'],'/attestations/'+aid+'/revoke')
        r=e['verifier'].post('/api/business/cases/'+context3+'/decision',json={'decision':'APPROVED','note':'Recheck fresh decision after credential revocation'})
        record(scenario,'new-decision-after-revocation','EVIDENCE_NO_LONGER_VALID',r.json().get('detail'))
        record(scenario,'decision-revocation-http',409,r.status_code)
