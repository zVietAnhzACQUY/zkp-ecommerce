"""Adversarial faults ONLY in the disposable experiment DB. Never alter artifact files."""
import os,sys,json,copy,time,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from sqlalchemy import select,update,func
from experiments.v2.prepare import guard,client,call
from apps.api.app import verification
from apps.api.app.db import engine,requests,attestations,results,keys
from apps.api.app.ecosystem_db import circuit_versions
from apps.api.app.protocol import crypto_rpc,hf,private_key,b64,signing_bytes,P
from apps.api.app.auth import uid
guard();out=Path(os.environ['EXPERIMENT_OUTPUT']);cases=json.loads((out/'dataset.json').read_text(encoding='utf-8'))['cases'];observations=[]
def record(scenario,name,expected,observed,category,layer='backend'):
    observations.append(dict(scenario=scenario,case=name,expected=expected,observed=observed,category=category,layer=layer,passed=expected==observed))
    (out/'adversarial-observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')
def post(c,payload,key=None):
    r=c.post('/api/presentations',json=payload,headers={'Idempotency-Key':key or uid()})
    return r,r.json().get('reason_code',r.json().get('detail','HTTP_'+str(r.status_code)))
def prove(s,bundles,claimed):
    return subprocess.run(['node','scripts/prove-v2-test.mjs'],input=json.dumps(dict(s=s,bundles=bundles,**claimed)),capture_output=True,text=True,timeout=120)
def receive(holder,staff,issuer,version=2):
    iid=call(holder,'/issuances',dict(issuer_id=issuer,protocol_version=version))['id'];aid=call(staff,'/issuances/'+iid+'/approve')['attestation_id'];return call(holder,'/deliveries/'+aid,method='GET')

for scenario,id in [('loyalty','l-pass'),('business','b-pass')]:
    case=next(c for c in cases if c['id']==id);holder=client('customer-wallet' if scenario=='loyalty' else 'abc-business',case['email'])
    staff=client('abc-business','eshop@demo.local');market=client('order-data-issuer','marketplace@demo.local');logistics=client('logistics-issuer','logistics@demo.local')
    s='123456789';U=crypto_rpc({'op':'pose','values':[hf('domain/v1','holder/v1'),s]})['value'];call(holder,'/bindings',{'U':U})
    if scenario=='business':
        body=dict(business_id=case['business_id'],period_start=case['period']['period_start'],period_end=case['period']['period_end']);call(market,'/business/cohorts/freeze',body);call(logistics,'/business/cohorts/reconcile',body)
    bundles=[receive(holder,staff,'eshop')] if scenario=='loyalty' else [receive(holder,market,'marketplace'),receive(holder,logistics,'logistics')]
    verifier=client('partner-store',case['email']) if scenario=='loyalty' else client('business-partner','partner@demo.local')
    if scenario=='loyalty':
        call(verifier,'/commerce/stores/partner/cart',{'product_id':'p-ceramics','quantity':1},'PUT')
        q=call(verifier,'/commerce/stores/partner/quotes',dict(address_id=case['address_id'],offer_id='gold-living',payment_method='COD'))['id'];rid=call(verifier,'/commerce/quotes/'+q,method='GET')['request_id']
    else:
        cid=call(holder,'/business/cases',dict(partner_id='partner',purpose='Kiểm tra từ chối và tính duy nhất của acceptance.',period_start=case['period']['period_start'],period_end=case['period']['period_end']))['id'];rid=call(verifier,'/business/cases/'+cid+'/request')['request_id']
    claimed=call(holder,'/requests/'+rid+'/claim');valid=prove(s,bundles,claimed);assert valid.returncode==0,'Valid source proof did not build';payload=json.loads(valid.stdout)
    def rejected(name,bad,expected,category='SOURCE_INVALID'):
        _,reason=post(holder,bad);record(scenario,name,expected,reason,category)
    for change in ['secret','opening']:
        bad=copy.deepcopy(bundles);secret=s
        if change=='secret':secret='123456790'
        else:
            k='spending' if scenario=='loyalty' else 't';bad[0]['opening'][k]=str(int(bad[0]['opening'][k])+1)
        r=prove(secret,bad,claimed);record(scenario,'mismatch-'+change,True,r.returncode!=0,'PROOF_RELATION_INVALID','independent-real-witness')
    bad=copy.deepcopy(payload);bad['attestations'][0]['envelope']['commitment']='1';rejected('changed-commitment',bad,'INVALID_SIGNATURE')
    bad=copy.deepcopy(payload);bad['attestations'][0]['envelope']['metadata']['issued_at']+=1;rejected('changed-signed-message',bad,'INVALID_SIGNATURE')
    bad=copy.deepcopy(payload);bad['attestations'][0]['signature']=b64(b'\x00'*64);rejected('invalid-signature',bad,'INVALID_SIGNATURE')
    bad=copy.deepcopy(payload);bad['attestations'][0]['envelope']['metadata']['issuer_id']='untrusted';rejected('untrusted-issuer',bad,'UNTRUSTED_ISSUER')
    def signed_change(index,changes):
        bad=copy.deepcopy(payload);e=bad['attestations'][index]['envelope'];m=e['metadata'];m.update(changes);m['attestation_id']=uid();m['status_entry_id']=m['attestation_id'];e['metadata_field']=hf('metadata/v1',m);o=bundles[index]['opening']
        values=[hf('domain/v1','loyalty/v2'),m['subject_binding'],o['spending'],o['completed'],o['cancelled'],o['total'],o['r'],e['metadata_field']] if scenario=='loyalty' else [hf('domain/v1','marketplace/v2'),m['subject_binding'],o['t'],o['c'],o['h_o'],o['r'],e['metadata_field']] if index==0 else [hf('domain/v1','logistics/v2'),m['subject_binding'],o['h'],o['d'],o['r'],e['metadata_field']]
        e['commitment']=crypto_rpc({'op':'pose','values':values})['value'];signature=b64(private_key(m['key_id']).sign(signing_bytes(e)));bad['attestations'][index]['signature']=signature
        with engine.begin() as c:c.execute(attestations.insert().values(id=m['attestation_id'],issuer_id=m['issuer_id'],key_id=m['key_id'],envelope=e,signature=signature,state='ACTIVE'))
        return bad
    rejected('wrong-subject-legitimate-signature',signed_change(0,{'subject_binding':'1'}),'CONTEXT_MISMATCH')
    rejected('wrong-rules-legitimate-signature',signed_change(0,{'rules_id':'unexpected-rules/v2'}),'CONTEXT_MISMATCH')
    rejected('wrong-period-legitimate-signature',signed_change(0,{'period_start':bundles[0]['envelope']['metadata']['period_start']+1}),'CONTEXT_MISMATCH')
    expires=bundles[0]['envelope']['metadata']['issued_at']+1
    if time.time()<=expires:time.sleep(expires-time.time()+.05)
    rejected('expired-source-legitimate-signature',signed_change(0,{'expires_at':expires}),'ATTESTATION_EXPIRED')
    if scenario=='business':
        rejected('wrong-cohort-legitimate-signature',signed_change(1,{'cohort_digest':'0'*64}),'CONTEXT_MISMATCH')
        rejected('wrong-reconciliation-legitimate-signature',signed_change(1,{'reconciliation_digest':'0'*64}),'CONTEXT_MISMATCH')
    aid=bundles[0]['envelope']['metadata']['attestation_id'];source=staff if scenario=='loyalty' else market
    call(source,'/attestations/'+aid+'/revoke');rejected('revoked-source',payload,'ATTESTATION_REVOKED')
    with engine.begin() as c:c.execute(update(attestations).where(attestations.c.id==aid).values(state='ACTIVE'))
    for key,value,expected in [('audience','http://unexpected.localhost/api/presentations','CONTEXT_MISMATCH'),('policy_version',1,'POLICY_NOT_ALLOWED')]:
        with engine.begin() as c:
            old=c.execute(select(requests.c.body).where(requests.c.id==rid)).scalar_one();c.execute(update(requests).where(requests.c.id==rid).values(body={**old,key:value}))
        rejected('wrong-'+key,payload,expected,'REQUEST_INVALID')
        with engine.begin() as c:c.execute(update(requests).where(requests.c.id==rid).values(body=old))
    with engine.begin() as c:
        old=c.execute(select(requests.c.expires_at).where(requests.c.id==rid)).scalar_one();c.execute(update(requests).where(requests.c.id==rid).values(expires_at=int(time.time())-1))
    rejected('expired-challenge',payload,'REQUEST_EXPIRED','REQUEST_UNAVAILABLE')
    with engine.begin() as c:c.execute(update(requests).where(requests.c.id==rid).values(expires_at=old))
    bad=copy.deepcopy(payload);bad['circuit_id']='business_reconciled_v2' if scenario=='loyalty' else 'loyalty_combined_v2';rejected('wrong-circuit',bad,'CONTEXT_MISMATCH','PROOF_INVALID')
    bad=copy.deepcopy(payload);bad['proof']['pi_c']=copy.deepcopy(bad['proof']['pi_a']);rejected('altered-proof-valid-G1-point',bad,'INVALID_PROOF','PROOF_INVALID')
    for index in range(len(payload['public_signals'])):
        bad=copy.deepcopy(payload);bad['public_signals'][index]=str((int(bad['public_signals'][index])+1)%P);rejected('altered-public-signal-'+str(index),bad,'INVALID_PROOF' if index==0 else 'PUBLIC_SIGNALS_MISMATCH','PROOF_INVALID')
    kid=bundles[0]['envelope']['metadata']['key_id']
    with engine.begin() as c:c.execute(update(keys).where(keys.c.id==kid).values(state='COMPROMISED'))
    rejected('compromised-key',payload,'KEY_COMPROMISED')
    with engine.begin() as c:c.execute(update(keys).where(keys.c.id==kid).values(state='ACTIVE'))
    if scenario=='loyalty':
        old=receive(holder,staff,'eshop',1);bad=copy.deepcopy(payload);bad['attestations']=[{k:old[k] for k in ('envelope','signature')}];rejected('v1-cannot-answer-v2',bad,'INVALID_ENVELOPE')
    canary=os.environ['EXPERIMENT_CANARY'];bad={**payload,'unexpected_nested':{'alias':canary}};r=holder.post('/api/presentations',json=bad,headers={'Idempotency-Key':uid()});record(scenario,'schema-error-does-not-echo-private-canary',True,r.status_code==422 and canary not in r.text,'TECHNICAL_INPUT_REJECTED')
    original=verification.crypto_rpc
    def unavailable(value):raise RuntimeError('experiment fault without input')
    verification.crypto_rpc=unavailable
    try:rejected('crypto-service-unavailable',payload,'CRYPTO_SERVICE_UNAVAILABLE','TECHNICAL_ERROR')
    finally:verification.crypto_rpc=original
    keys_for_posts=[uid(),uid()]
    with ThreadPoolExecutor(max_workers=2) as pool:answers=list(pool.map(lambda key:post(holder,payload,key),keys_for_posts))
    codes=sorted(code for _,code in answers)
    one_winner=codes.count('ALL_CHECKS_PASSED')==1 and sum(code in ('REQUEST_CONSUMED','CHECKOUT_CHANGED','CASE_CHANGED') for code in codes)==1
    record(scenario,'simultaneous-submission-one-winner',True,one_winner,'REQUEST_UNAVAILABLE');observations[-1]['reason_codes']=codes
    win=next((i for i,(_,code) in enumerate(answers) if code=='ALL_CHECKS_PASSED'),None)
    if win is not None:
        original_reply=answers[win][0].json();retry,_=post(holder,payload,keys_for_posts[win]);record(scenario,'lost-response-same-key-retry',True,retry.json().get('id')==original_reply.get('id'),'IDEMPOTENT_RETRY')
    _,code=post(holder,payload);record(scenario,'replay-new-key','REQUEST_CONSUMED',code,'REQUEST_UNAVAILABLE')
    with engine.connect() as c:count=c.execute(select(func.count()).select_from(results).where(results.c.request_id==rid)).scalar_one()
    record(scenario,'one-acceptance-row',1,count,'ATOMIC_ACCEPTANCE')
    print('Adversarial checks',scenario,'recorded',flush=True)
failed=[r['case'] for r in observations if not r['passed']]
if failed:raise RuntimeError('Observed outcomes differ: '+','.join(failed))
