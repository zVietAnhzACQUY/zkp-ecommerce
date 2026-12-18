"""Real Postgres, signatures, snarkjs verification; test Holder prover stays local."""
import copy,json,os,secrets,subprocess
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,update,func
from sqlalchemy.exc import DBAPIError
from apps.api.app.main import app
from apps.api.app.config import ORIGIN,ROOT
from apps.api.app.db import engine,verify_engine,users,orders,imports,keys,attestations,requests,redemptions
from apps.api.app.auth import uid,now,password_hash
from apps.api.app.protocol import hf,crypto_rpc,private_key,b64,signing_bytes

def client(name):
    c=TestClient(app);c.headers['Origin']=ORIGIN
    r=c.post('/api/auth/login',json={'email':name+'@demo.local','password':os.environ['DEMO_PASSWORD']});assert r.status_code==200,r.text
    c.headers['X-CSRF-Token']=r.json()['csrf'];return c
def post(c,path,body=None):
    r=c.post('/api'+path,json=body) if body is not None else c.post('/api'+path)
    assert r.status_code==200,r.text
    return r.json()
@pytest.fixture(scope='module')
def setup():
    suffix=uid()[:8];customer='test-customer-'+suffix;business='test-business-'+suffix;bid='test-biz-'+suffix
    at=now()
    with engine.begin() as conn:
        for id,role,org,b in [(customer,'CUSTOMER',customer,None),(business,'BUSINESS',bid,bid)]:
            conn.execute(users.insert().values(id=id,email=id+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role=role,org=org,business_id=b,disabled=False))
        # Fictional source fixture in this project's database, never any old project.
        src=list(conn.execute(select(orders).where(orders.c.owner_id.in_(['customer','business-demo']))).mappings())
        for row in src:
            v=dict(row);v['id']=uid();v['owner_id']=customer if row['owner_id']=='customer' else bid;v['source_order_id']=uid()
            if row['issuer_id'] in ('marketplace','logistics'):
                # Shared deterministic mapping for both source copies.
                import hashlib
                v['source_order_id']=hashlib.sha256((suffix+row['source_order_id']).encode()).hexdigest()[:32]
            conn.execute(orders.insert().values(**v))
    clients={n:client(n) for n in [customer,business,'eshop','marketplace','logistics','store','store-other','partner']}
    g=json.load(open('fixtures/golden.json',encoding='utf8'))
    bundles={}
    for holder,issuers in [(customer,['eshop']),(business,['marketplace','logistics'])]:
        post(clients[holder],'/bindings',{'U':g['U']});bundles[holder]=[]
        for issuer in issuers:
            r=post(clients[holder],'/issuances',{'issuer_id':issuer});issued=post(clients[issuer],'/issuances/'+r['id']+'/approve');delivery=clients[holder].get('/api/deliveries/'+issued['attestation_id']);assert delivery.status_code==200;bundles[holder].append(delivery.json())
    yield {'clients':clients,'customer':customer,'business':business,'bundles':bundles,'golden':g}
    for c in clients.values():c.close()
def test_issuance_ownership_with_shared_fixture_binding(setup):
    from apps.api.app.issuance import issued_to_holder
    ids=[b['envelope']['metadata']['attestation_id'] for b in setup['bundles'][setup['business']]]
    assert issued_to_holder(setup['business'],ids)
    assert not issued_to_holder(setup['customer'],ids)

def new_payload(x,business=False,prove=True):
    holder=x['business' if business else 'customer'];hc=x['clients'][holder];vc=x['clients']['partner' if business else 'store']
    rid=post(vc,'/operations',{'holder_id':holder,'policy_id':'operations-95-3' if business else 'gold'})['id'];req=post(hc,'/requests/'+rid+'/claim');bs=x['bundles'][holder];id='business_operations_v1' if business else 'loyalty_threshold_v1';R=req['request']
    input={'s':x['golden']['s'],'U':x['golden']['U'],'q':req['q'],**{k:str(v) for k,v in R['policy_parameters'].items()}}
    if business:
        m,g=bs;input.update(t=m['opening']['t'],c=m['opening']['c'],h=g['opening']['h'],d=g['opening']['d'],r_M=m['opening']['r'],r_G=g['opening']['r'],C_M=m['envelope']['commitment'],C_G=g['envelope']['commitment'],m_M=m['envelope']['metadata_field'],m_G=g['envelope']['metadata_field'])
    else:
        b=bs[0];input.update(spending=b['opening']['spending'],r_L=b['opening']['r'],C_L=b['envelope']['commitment'],m_L=b['envelope']['metadata_field'])
    if prove:
        r=subprocess.run(['node','tests/prove.mjs'],cwd=ROOT,input=json.dumps({'circuit_id':id,'input':input}),capture_output=True,text=True,timeout=60)
        assert r.returncode==0,'Local test Holder prover failed';proof=json.loads(r.stdout)
    else:proof={'proof':{},'public_signals':['0']*(11 if business else 6)}
    return hc,{'request_id':rid,'circuit_id':id,'attestations':[{k:b[k] for k in ['envelope','signature']} for b in bs],**proof}
def submit(c,p,key=None):return c.post('/api/presentations',json=p,headers={'Idempotency-Key':key or uid()}).json()
def test_real_acceptance_replay_and_idempotency(setup):
    c,p=new_payload(setup);key=uid();first=submit(c,p,key);assert first['outcome']=='VERIFIED',first
    assert submit(c,p,key)['id']==first['id'];assert submit(c,p)['reason_code']=='REQUEST_CONSUMED'
    with engine.connect() as conn:assert conn.execute(select(func.count()).select_from(redemptions).where(redemptions.c.request_id==p['request_id'])).scalar()==1
def test_concurrent_submit_exactly_once(setup):
    c,p=new_payload(setup)
    with ThreadPoolExecutor(2) as pool:rs=list(pool.map(lambda _:submit(c,p),range(2)))
    assert sorted(r['outcome'] for r in rs)==['REJECTED','VERIFIED'],rs
    assert [r for r in rs if r['outcome']=='REJECTED'][0]['reason_code']=='REQUEST_CONSUMED'
def test_signals_and_session_context(setup):
    c,p=new_payload(setup)
    for i in range(1,len(p['public_signals'])):
        bad=copy.deepcopy(p);bad['public_signals'][i]=str(int(bad['public_signals'][i])+1)
        assert submit(c,bad)['reason_code']=='PUBLIC_SIGNALS_MISMATCH'
    bad=copy.deepcopy(p);bad['public_signals'][0]=str(int(bad['public_signals'][0])+1);assert submit(c,bad)['reason_code']=='INVALID_PROOF'
    other=client(setup['customer'])
    assert submit(other,p)['reason_code']=='SESSION_MISMATCH';other.close()
    with engine.begin() as conn:
        req=conn.execute(select(requests.c.body).where(requests.c.id==p['request_id'])).scalar_one();edited=dict(req);edited['nonce']=uid();conn.execute(update(requests).where(requests.c.id==p['request_id']).values(body=edited))
    assert submit(c,p)['reason_code']=='CONTEXT_MISMATCH'
def test_expiry_and_revocation_during_verify(setup,monkeypatch):
    c,p=new_payload(setup)
    import apps.api.app.verification as verification
    real=verification.crypto_rpc;aid=p['attestations'][0]['envelope']['metadata']['attestation_id']
    def revoke_after_math(value):
        r=real(value)
        with engine.begin() as conn:conn.execute(update(attestations).where(attestations.c.id==aid).values(state='REVOKED'))
        return r
    monkeypatch.setattr(verification,'crypto_rpc',revoke_after_math)
    try:assert submit(c,p)['reason_code']=='ATTESTATION_REVOKED'
    finally:
        with engine.begin() as conn:conn.execute(update(attestations).where(attestations.c.id==aid).values(state='ACTIVE'))
    monkeypatch.setattr(verification,'crypto_rpc',real)
    with engine.begin() as conn:conn.execute(update(requests).where(requests.c.id==p['request_id']).values(expires_at=now()))
    assert submit(c,p)['reason_code']=='REQUEST_EXPIRED'
def test_business_and_mismatched_context(setup):
    c,p=new_payload(setup,True);assert submit(c,p)['outcome']=='VERIFIED'
    c,p=new_payload(setup,True,False)
    original=copy.deepcopy(p['attestations'][1]);aid=original['envelope']['metadata']['attestation_id']
    for field,value in [('business_id','other-business'),('subject_binding','1'),('period_start',1),('cutoff_at',1),('cohort_digest','f'*64),('rules_id','ops-rules/v2')]:
        bad=copy.deepcopy(p);signed=bad['attestations'][1];signed['envelope']['metadata'][field]=value;signed['envelope']['metadata_field']=hf('metadata/v1',signed['envelope']['metadata']);kid=signed['envelope']['metadata']['key_id'];signed['signature']=b64(private_key(kid).sign(signing_bytes(signed['envelope'])))
        with engine.begin() as conn:conn.execute(update(attestations).where(attestations.c.id==aid).values(envelope=signed['envelope'],signature=signed['signature']))
        try:assert submit(c,bad)['reason_code']=='CONTEXT_MISMATCH',field
        finally:
            with engine.begin() as conn:conn.execute(update(attestations).where(attestations.c.id==aid).values(envelope=original['envelope'],signature=original['signature']))
def test_signature_key_and_unavailable(setup,monkeypatch):
    c,p=new_payload(setup,False,False);bad=copy.deepcopy(p);bad['attestations'][0]['envelope']['commitment']='1';assert submit(c,bad)['reason_code']=='INVALID_SIGNATURE'
    kid=p['attestations'][0]['envelope']['metadata']['key_id']
    with engine.begin() as conn:conn.execute(update(keys).where(keys.c.id==kid).values(state='COMPROMISED'))
    try:assert submit(c,p)['reason_code']=='KEY_COMPROMISED'
    finally:
        with engine.begin() as conn:conn.execute(update(keys).where(keys.c.id==kid).values(state='ACTIVE'))
    expired=copy.deepcopy(p);signed=expired['attestations'][0]
    signed['envelope']['metadata']['expires_at']=now()-1
    signed['envelope']['metadata_field']=hf('metadata/v1',signed['envelope']['metadata'])
    signed['signature']=b64(private_key(kid).sign(signing_bytes(signed['envelope'])))
    assert submit(c,expired)['reason_code']=='ATTESTATION_EXPIRED'
    c,p=new_payload(setup)
    import apps.api.app.verification as verification
    monkeypatch.setattr(verification,'crypto_rpc',lambda _:(_ for _ in ()).throw(RuntimeError()))
    assert submit(c,p)['outcome']=='UNAVAILABLE'
def test_tenant_auth_and_no_witness(setup):
    cs=setup['clients'];holder=cs[setup['customer']]
    assert cs['store'].get('/api/sources').status_code==403
    assert cs['store'].post('/api/issuances',json={'issuer_id':'eshop'}).status_code==403
    aid=setup['bundles'][setup['customer']][0]['envelope']['metadata']['attestation_id']
    assert cs['store'].get('/api/deliveries/'+aid).status_code==403
    assert cs[setup['business']].get('/api/deliveries/'+aid).status_code==404
    assert cs['store-other'].get('/api/results').json()==[]
    c,p=new_payload(setup,False,False)
    for key in ['witness','spending','opening','s']:
        bad={**p,key:'private-must-not-echo'};r=c.post('/api/presentations',json=bad,headers={'Idempotency-Key':uid()});assert r.status_code==422;assert 'private-must-not-echo' not in r.text
    assert c.post('/api/bindings',json={'U':'1'},headers={'X-CSRF-Token':'wrong'}).status_code==403
    assert c.post('/api/bindings',json={'U':'1'},headers={'Origin':'https://evil.example'}).status_code==403
    assert c.post('/api/bindings',content='{"U":"1","U":"2"}').status_code==400
def test_db_verifier_cannot_read_source_or_password():
    with verify_engine.connect() as conn:
        with pytest.raises(DBAPIError):conn.execute(select(orders))
    with verify_engine.connect() as conn:
        with pytest.raises(DBAPIError):conn.execute(select(users.c.password_hash))
def test_cohort_proposal_does_not_allow_dropping_rows(setup):
    c=setup['clients'][setup['business']]
    with engine.connect() as conn:
        bid=conn.execute(select(users.c.business_id).where(users.c.id==setup['business'])).scalar_one()
        ids=list(conn.execute(select(orders.c.source_order_id).where(orders.c.issuer_id=='marketplace',orders.c.owner_id==bid)).scalars())
    assert post(c,'/reconciliation/propose',{'csv':'source_order_id\n'+'\n'.join(ids)})['matched'] is True
    assert post(c,'/reconciliation/propose',{'csv':'source_order_id\n'+'\n'.join(ids[:-1])})['matched'] is False
    assert c.post('/api/sources/import-csv',json={'csv':'fake'}).status_code==403
def test_source_correction_revokes_previous_snapshot(setup):
    import csv,io
    holder=setup['customer'];issuer=setup['clients']['eshop']
    with engine.connect() as conn:row=conn.execute(select(orders).where(orders.c.issuer_id=='eshop',orders.c.owner_id==holder)).mappings().first()
    payload=dict(row['payload']);payload['refunds']=[{'amount':2000000,'at':now()-1}]
    out=io.StringIO();writer=csv.writer(out);writer.writerow(['source_order_id','owner_id','created_at','payload_json']);writer.writerow([row['source_order_id'],holder,row['created_at'],json.dumps(payload)])
    result=post(issuer,'/sources/import-csv',{'csv':out.getvalue()});assert result['validated_rows']==1
    aid=setup['bundles'][holder][0]['envelope']['metadata']['attestation_id']
    with engine.connect() as conn:assert conn.execute(select(attestations.c.state).where(attestations.c.id==aid)).scalar_one()=='REVOKED'
    issuance=post(setup['clients'][holder],'/issuances',{'issuer_id':'eshop'})
    snap=issuer.get('/api/issuances/'+issuance['id']+'/snapshot').json();assert snap['values']['spending']=='11000000'
