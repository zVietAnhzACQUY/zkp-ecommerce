from . import runtime_v2 as v2
import secrets
import time
from fastapi import APIRouter,Depends,Header,HTTPException
from sqlalchemy import select,update,or_
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from .db import engine,verify_engine,users,sessions,bindings,keys,attestations,policies,operations,requests,results,redemptions
from .auth import principal,require,uid,now,log,token_hash
from .schemas import OperationIn,Presentation
from .protocol import hf,digest,field,signing_bytes,unb64,crypto_rpc
from .data_rules import last_closed_period,loyalty_window
from .app_boundaries import app_id,verifier_app,audience

router=APIRouter(prefix='/api')
META={'attestation_id','issuer_id','key_id','schema_id','subject_binding','business_id','period_start','period_end','cutoff_at','rules_id','cohort_digest','issued_at','expires_at','status_registry_id','status_entry_id'}
SCHEMAS={'eshop':'loyalty-spending/v1','marketplace':'marketplace-ops/v1','logistics':'logistics-ops/v1'}
class Rejected(Exception):
    def __init__(self,code):self.code=code
def reject(test,code):
    if not test:raise Rejected(code)
def safe_result(row):return {k:row[k] for k in ['id','request_id','outcome','reason_code','benefit_applied','created_at','verify_ms'] if k in row}
def scope(p):
    cond=requests.c.holder_id==p['id'] if p['role'] in ('CUSTOMER','BUSINESS') else requests.c.verifier_id==p['org']
    expected='legacy' if app_id()=='legacy' else 'partner-store' if p['role']=='CUSTOMER' or app_id()=='partner-store' else 'business-partner'
    return cond & (requests.c.verifier_app==expected)

def holder_app(req):
    return 'legacy' if req['verifier_app']=='legacy' else 'customer-wallet' if req['body']['scenario']=='loyalty' else 'abc-business'
@router.get('/policies')
def policy_list(p=Depends(principal)):
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(policies).where(policies.c.enabled==True)).mappings()]
@router.get('/applicants')
def applicants(p=Depends(principal)):
    require(p,'PARTNER_STORE','BUSINESS_PARTNER')
    role='CUSTOMER' if p['role']=='PARTNER_STORE' else 'BUSINESS'
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(users.c.id,users.c.email).where(users.c.role==role,users.c.disabled==False,users.c.data_origin!='TEST')).mappings()]
@router.post('/operations')
def operation(body:OperationIn,p=Depends(principal)):
    require(p,'PARTNER_STORE','BUSINESS_PARTNER')
    with engine.begin() as conn:
        policy=conn.execute(select(policies).where(policies.c.id==v2.policy_alias(conn,body.policy_id),policies.c.enabled==True)).mappings().first()
        if not policy:raise HTTPException(422,'POLICY_NOT_ALLOWED')
        scenario=policy['scenario'];require(p,'PARTNER_STORE' if scenario=='loyalty' else 'BUSINESS_PARTNER')
        holder=conn.execute(select(users).where(users.c.id==body.holder_id,users.c.role==('CUSTOMER' if scenario=='loyalty' else 'BUSINESS'),users.c.disabled==False,users.c.data_origin!='TEST')).mappings().first()
        if not holder:raise HTTPException(404,'NOT_FOUND')
        opid=uid();rid=uid();at=now();start,end,_=last_closed_period(at)
        R={'request_id':rid,'nonce':secrets.token_urlsafe(32),'verifier_id':p['org'],'audience':audience(verifier_app(scenario)),'scenario':scenario,'circuit_id':v2.CIRCUITS[scenario] if policy['version']==2 else ('loyalty_threshold_v1' if scenario=='loyalty' else 'business_operations_v1'),'policy_id':policy['id'],'policy_version':policy['version'],'policy_parameters':policy['parameters'],'expected_period':None if scenario=='loyalty' else {'period_start':start,'period_end':end},'expected_business_id':holder['business_id'],'operation_id':opid,'session_binding':None,'created_at':at,'expires_at':at+300}
        conn.execute(operations.insert().values(id=opid,verifier_id=p['org'],holder_id=holder['id'],scenario=scenario,created_at=at))
        conn.execute(requests.insert().values(id=rid,operation_id=opid,holder_id=holder['id'],verifier_id=p['org'],body=R,state='DRAFT',expires_at=at+300,verifier_app=verifier_app(scenario)))
        log(conn,p,'CREATE_OPERATION',opid)
    return {'id':rid,'state':'DRAFT'}
@router.get('/requests')
def request_list(p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS','PARTNER_STORE','BUSINESS_PARTNER')
    with engine.connect() as conn:
        return [{'id':r['id'],'state':('NOT_PROVEN' if r['expires_at']<=now() and r['state'] in ('DRAFT','OPEN') else r['state']),'request':r['body'],'q':r['q']} for r in conn.execute(select(requests).where(scope(p)).order_by(requests.c.expires_at.desc())).mappings()]
@router.post('/requests/{id}/claim')
def claim(id:str,p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    with engine.begin() as conn:
        row=conn.execute(select(requests).where(requests.c.id==id,requests.c.holder_id==p['id']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if app_id()!=holder_app(row):raise HTTPException(403,'APP_FORBIDDEN')
        if row['expires_at']<=now():raise HTTPException(410,'REQUEST_EXPIRED')
        if row['state']=='OPEN' and row['session_id']==p['session_id']:return {'request':row['body'],'q':row['q']}
        if row['state']!='DRAFT' or row['expires_at']<=now():raise HTTPException(409,'REQUEST_NOT_OPEN')
        U=conn.execute(select(bindings.c.U).where(bindings.c.user_id==p['id'])).scalar_one_or_none()
        if not U:raise HTTPException(409,'REGISTER_BINDING_FIRST')
        R=dict(row['body']);R['session_binding']=token_hash(p['session_id']);q=hf('verification-request/v1',R)
        conn.execute(update(requests).where(requests.c.id==id).values(body=R,q=q,session_id=p['session_id'],subject_binding=U,state='OPEN'))
    return {'request':R,'q':q}
@router.post('/requests/{id}/decline')
def decline(id:str,p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    with engine.begin() as conn:
        row=conn.execute(select(requests).where(requests.c.id==id,requests.c.holder_id==p['id']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if app_id()!=holder_app(row):raise HTTPException(403,'APP_FORBIDDEN')
        if row['state'] not in ('DRAFT','OPEN','CANCELLED'):raise HTTPException(409,'REQUEST_CONSUMED')
        if row['session_id'] and row['session_id']!=p['session_id']:raise HTTPException(403,'SESSION_MISMATCH')
        conn.execute(update(requests).where(requests.c.id==id).values(state='CANCELLED'));log(conn,p,'DECLINE_PRESENTATION',id)
    return {'outcome':'NOT_PROVEN','reason_code':'HOLDER_DECLINED'}
def verify_context(conn,p,req,body):
    R=req['body'];at=now();new=R['circuit_id'] in v2.CIRCUITS.values()
    if new:reject(R['policy_version']==2 and R['policy_id'] in v2.POLICIES and R['policy_parameters']==v2.POLICIES[R['policy_id']],'POLICY_NOT_ALLOWED')
    reject(app_id()==holder_app(req),'APP_FORBIDDEN')
    reject(conn.execute(select(sessions.c.id).where(sessions.c.id==p['session_id'],sessions.c.user_id==p['id'],sessions.c.expires_at>at)).first() is not None,'SESSION_MISMATCH')
    reject(req['state']=='OPEN','REQUEST_CONSUMED')
    reject(req['expires_at']>at,'REQUEST_EXPIRED')
    reject(req['session_id']==p['session_id'] and R['session_binding']==token_hash(p['session_id']),'SESSION_MISMATCH')
    reject(R['audience']==audience(req['verifier_app'] or 'legacy') and R['operation_id']==req['operation_id'] and R['verifier_id']==req['verifier_id'],'CONTEXT_MISMATCH')
    policy=conn.execute(select(policies).where(policies.c.id==R['policy_id'])).mappings().first()
    reject(policy and policy['enabled'] and policy['version']==R['policy_version'] and policy['parameters']==R['policy_parameters'],'POLICY_NOT_ALLOWED')
    reject(body.circuit_id==R['circuit_id'],'CONTEXT_MISMATCH')
    from .circuit_registry import active_manifest_hash
    manifest_hash=active_manifest_hash(conn,body.circuit_id)
    reject(manifest_hash,'CIRCUIT_UNAVAILABLE')
    wanted=['eshop'] if R['scenario']=='loyalty' else ['marketplace','logistics']
    reject(len(body.attestations)==len(wanted),'CONTEXT_MISMATCH')
    envelopes=[];records=[];keyrows=[]
    for signed,issuer in zip(body.attestations,wanted):
        E=signed.envelope
        reject(set(E)=={'format','metadata','metadata_field','commitment'} and E['format']==('zk-attestation/v2' if new else 'zk-attestation/v1'),'INVALID_ENVELOPE')
        M=E['metadata'];reject(isinstance(M,dict) and set(M)==(META|{'reconciliation_digest'} if new else META),'INVALID_ENVELOPE')
        reject(M['issuer_id']==issuer and M['schema_id']==(v2.SCHEMAS[issuer] if new else SCHEMAS[issuer]),'UNTRUSTED_ISSUER')
        key=conn.execute(select(keys).where(keys.c.id==M['key_id'])).mappings().first()
        reject(key and key['issuer_id']==issuer and key['schema_id']==M['schema_id'],'UNTRUSTED_ISSUER')
        reject(key['state']!='COMPROMISED','KEY_COMPROMISED')
        reject(key['state'] in ('ACTIVE','RETIRED'),'UNTRUSTED_ISSUER')
        try:Ed25519PublicKey.from_public_bytes(unb64(key['public_key'])).verify(unb64(signed.signature),signing_bytes(E))
        except (ValueError,InvalidSignature):raise Rejected('INVALID_SIGNATURE')
        reject(all(type(M[k]) is int and 0<=M[k]<2**53 for k in ['issued_at','expires_at','period_start','period_end','cutoff_at']),'INVALID_ENVELOPE')
        reject(key['valid_from']<=M['issued_at']<key['valid_to'],'KEY_OUTSIDE_VALIDITY')
        reject(M['issued_at']<=at<M['expires_at'],'ATTESTATION_EXPIRED')
        reject(M['status_registry_id']=='zkcommerce-local-v1' and M['status_entry_id']==M['attestation_id'],'CONTEXT_MISMATCH')
        reject(field(E['metadata_field'])==hf('metadata/v1',M),'METADATA_FIELD_MISMATCH')
        field(E['commitment']);field(M['subject_binding'])
        reject(M['subject_binding']==req['subject_binding'],'CONTEXT_MISMATCH')
        record=conn.execute(select(attestations).where(attestations.c.id==M['attestation_id'])).mappings().first()
        reject(record is not None,'STATUS_UNAVAILABLE')
        reject(record['envelope']==E and record['signature']==signed.signature,'INVALID_SIGNATURE')
        reject(record['state']=='ACTIVE','ATTESTATION_REVOKED')
        reject(M['period_start']<M['period_end']<=M['cutoff_at']<=M['issued_at'],'CONTEXT_MISMATCH')
        if issuer=='eshop':
            reject(M['business_id'] is None and (isinstance(M['cohort_digest'],str) and len(M['cohort_digest'])==64 and M['reconciliation_digest'] is None if new else M['cohort_digest'] is None) and M['rules_id']==('loyalty-rules/v2' if new else 'loyalty-rules/v1'),'CONTEXT_MISMATCH')
            reject((M['period_start'],M['period_end'])==loyalty_window(M['cutoff_at']),'CONTEXT_MISMATCH')
        else:
            reject(M['business_id']==R['expected_business_id'] and M['rules_id']==('ops-rules/v2' if new else 'ops-rules/v1'),'CONTEXT_MISMATCH')
            reject({k:M[k] for k in ['period_start','period_end']}==R['expected_period'] and M['cutoff_at']==M['period_end']+14*86400,'CONTEXT_MISMATCH')
        if new and issuer!='eshop':reject(isinstance(M.get('reconciliation_digest'),str) and __import__('re').fullmatch('[0-9a-f]{64}',M['reconciliation_digest']) is not None,'RECONCILIATION_DIGEST_INVALID')
        envelopes.append(E);records.append(dict(record));keyrows.append(dict(key))
    if len(envelopes)==2:
        for k in ['business_id','subject_binding','period_start','period_end','cutoff_at','cohort_digest','rules_id']+(['reconciliation_digest'] if new else []):
            reject(envelopes[0]['metadata'][k]==envelopes[1]['metadata'][k],'CONTEXT_MISMATCH')
    q=hf('verification-request/v1',R);reject(q==req['q'],'CONTEXT_MISMATCH')
    first=envelopes[0];U=first['metadata']['subject_binding'];params=R['policy_parameters']
    expected=[U,first['commitment'],first['metadata_field'],str(params['minimum_spending']),q] if len(envelopes)==1 else [U,first['commitment'],envelopes[1]['commitment'],first['metadata_field'],envelopes[1]['metadata_field'],*[str(params[k]) for k in ['delivery_min_bps','cancel_max_bps','min_total','min_shipped']],q]
    if new and len(envelopes)==1:expected=[U,first['commitment'],first['metadata_field'],*[str(params[k]) for k in ['minimum_spending','minimum_completed_orders','maximum_cancellation_bps']],q]
    reject(body.public_signals[1:]==expected,'PUBLIC_SIGNALS_MISMATCH')
    proof=body.proof
    reject(set(proof)=={'pi_a','pi_b','pi_c','protocol','curve'} and proof['protocol']=='groth16' and proof['curve']=='bn128','INVALID_PROOF')
    # Bounded canonical BN254 base-field coordinates, before invoking pairing code.
    base_p=21888242871839275222246405745257275088696311157297823662689037894645226208583
    import re
    def coord(v):return isinstance(v,str) and re.fullmatch(r'0|[1-9][0-9]{0,77}',v) and int(v)<base_p
    reject(isinstance(proof['pi_a'],list) and len(proof['pi_a'])==3 and all(coord(v) for v in proof['pi_a']),'INVALID_PROOF')
    reject(isinstance(proof['pi_c'],list) and len(proof['pi_c'])==3 and all(coord(v) for v in proof['pi_c']),'INVALID_PROOF')
    reject(isinstance(proof['pi_b'],list) and len(proof['pi_b'])==3 and all(isinstance(row,list) and len(row)==2 and all(coord(v) for v in row) for row in proof['pi_b']),'INVALID_PROOF')
    return records,keyrows,manifest_hash
@router.post('/presentations')
def present(body:Presentation,p=Depends(principal),idempotency_key:str=Header(min_length=8,max_length=100)):
    require(p,'CUSTOMER','BUSINESS');start=time.perf_counter();payload=body.model_dump();pdigest=digest(payload)
    with verify_engine.connect() as conn:
        req=conn.execute(select(requests).where(requests.c.id==body.request_id,requests.c.holder_id==p['id'])).mappings().first()
        if not req:raise HTTPException(404,'NOT_FOUND')
        previous=conn.execute(select(results).where(results.c.request_id==body.request_id,results.c.idempotency_key==idempotency_key)).mappings().first()
        if previous:
            if app_id()!=holder_app(req) or req['session_id']!=p['session_id']:
                return {'outcome':'REJECTED','reason_code':'SESSION_MISMATCH','benefit_applied':False}
            if previous['payload_digest']!=pdigest:raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return safe_result(previous)
        try:records,keyrows,manifest_hash=verify_context(conn,p,req,body)
        except Rejected as e:return {'outcome':'UNAVAILABLE' if e.code in ('STATUS_UNAVAILABLE','CIRCUIT_UNAVAILABLE') else 'REJECTED','reason_code':e.code,'benefit_applied':False}
        except (ValueError,KeyError,TypeError):return {'outcome':'REJECTED','reason_code':'INVALID_ENVELOPE','benefit_applied':False}
    from .issuance import issued_to_holder
    if not issued_to_holder(p['id'], [record['id'] for record in records]):
        return {'outcome':'REJECTED','reason_code':'CONTEXT_MISMATCH','benefit_applied':False}
    try:
        check=crypto_rpc({'op':'verify','circuit_id':body.circuit_id,'public_signals':body.public_signals,'proof':body.proof})
    except Exception:return {'outcome':'UNAVAILABLE','reason_code':'CRYPTO_SERVICE_UNAVAILABLE','benefit_applied':False}
    if check['manifest_hash']!=manifest_hash:return {'outcome':'UNAVAILABLE','reason_code':'CIRCUIT_UNAVAILABLE','benefit_applied':False}
    if not check['valid']:return {'outcome':'REJECTED','reason_code':'INVALID_PROOF','benefit_applied':False}
    try:
        with verify_engine.begin() as conn:
            req=conn.execute(select(requests).where(requests.c.id==body.request_id).with_for_update()).mappings().one()
            previous=conn.execute(select(results).where(results.c.request_id==body.request_id,results.c.idempotency_key==idempotency_key)).mappings().first()
            if previous:
                reject(previous['payload_digest']==pdigest,'IDEMPOTENCY_CONFLICT');return safe_result(previous)
            from .product_acceptance import lock_context,apply_context
            context=lock_context(conn,req)
            for k in sorted({x['id'] for x in keyrows}):conn.execute(select(keys).where(keys.c.id==k).with_for_update())
            for a in sorted(x['id'] for x in records):conn.execute(select(attestations).where(attestations.c.id==a).with_for_update())
            # Recheck full context including expiry, current key and revocation after CPU work.
            _,_,current_hash=verify_context(conn,p,req,body)
            reject(current_hash==manifest_hash,'CIRCUIT_UNAVAILABLE')
            benefit=req['body']['scenario']=='loyalty';rid=uid()
            row={'id':rid,'request_id':body.request_id,'holder_id':p['id'],'verifier_id':req['verifier_id'],'idempotency_key':idempotency_key,'payload_digest':pdigest,'outcome':'VERIFIED','reason_code':'ALL_CHECKS_PASSED','benefit_applied':benefit,'presentation':payload,'verify_ms':int((time.perf_counter()-start)*1000),'created_at':now()}
            conn.execute(results.insert().values(**row))
            apply_context(conn,context,rid)
            if benefit:conn.execute(redemptions.insert().values(request_id=req['id'],operation_id=req['operation_id'],U=req['subject_binding']))
            conn.execute(update(requests).where(requests.c.id==req['id']).values(state='CONSUMED'));log(conn,p,'ACCEPT_PRESENTATION',rid)
        return safe_result(row)
    except Rejected as e:return {'outcome':'UNAVAILABLE' if e.code=='CIRCUIT_UNAVAILABLE' else 'REJECTED','reason_code':e.code,'benefit_applied':False}
@router.get('/results')
def history(p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS','PARTNER_STORE','BUSINESS_PARTNER')
    predicate=results.c.holder_id==p['id'] if p['role'] in ('CUSTOMER','BUSINESS') else results.c.verifier_id==p['org']
    with verify_engine.connect() as conn:return [safe_result(x) for x in conn.execute(select(results).where(predicate).order_by(results.c.created_at.desc())).mappings()]
