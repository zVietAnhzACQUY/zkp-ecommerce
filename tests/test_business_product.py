import copy,json,os,subprocess
import pytest
from sqlalchemy import select,update
from apps.api.app.db import engine,users,orders,attestations
from apps.api.app.commerce_db import cases,business_profiles,cohorts
from apps.api.app.auth import uid,now,password_hash
from apps.api.app.config import ROOT
from test_commerce import login,ok

@pytest.fixture(scope='module')
def biz():
    tag=uid()[:8];id='case-business-'+tag;bid='case-org-'+tag;other='case-partner-'+tag
    with engine.begin() as db:
        db.execute(users.insert().values(id=id,email=id+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role='BUSINESS',org=bid,business_id=bid,disabled=False))
        db.execute(users.insert().values(id=other,email=other+'@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role='BUSINESS_PARTNER',org=other,business_id=None,disabled=False))
        for r in db.execute(select(orders).where(orders.c.owner_id=='business-demo',orders.c.issuer_id.in_(['marketplace','logistics']))).mappings():
            v=dict(r);v['id']=uid();v['owner_id']=bid
            # New test-order IDs, mapped identically across the two source namespaces.
            import hashlib
            v['source_order_id']=hashlib.sha256((tag+r['source_order_id']).encode()).hexdigest()[:32]
            db.execute(orders.insert().values(**v))
        db.execute(business_profiles.insert().values(business_id=bid,name='Doanh nghiệp kiểm thử',industry='Hàng gia dụng',contact=id+'@demo.local',description='Hồ sơ kiểm thử phân phối được chia sẻ có chủ đích.'))
    cs={n:login(n) for n in [id,other,'partner','marketplace','logistics','store']}
    ps=ok(cs[id],'/business/periods',method='GET')[0];period={k:ps[k] for k in ['period_start','period_end']}
    g=json.load(open('fixtures/golden.json',encoding='utf8'));ok(cs[id],'/bindings',{'U':g['U']})
    yield {'id':id,'bid':bid,'other':other,'clients':cs,'period':period,'g':g}
    with engine.begin() as db:db.execute(update(users).where(users.c.id.in_([id,other])).values(disabled=True))
    for c in cs.values():c.close()
def issue(b):
    holder=b['clients'][b['id']];bundles=[]
    for source in ['marketplace','logistics']:
        i=ok(holder,'/issuances',{'issuer_id':source,**b['period']});aid=ok(b['clients'][source],'/issuances/'+i['id']+'/approve')['attestation_id'];bundles.append(ok(holder,'/deliveries/'+aid,method='GET'))
    return bundles
def case(b):return ok(b['clients'][b['id']],'/business/cases',{'partner_id':'partner','purpose':'Đánh giá điều kiện cho hồ sơ phân phối mô phỏng.',**b['period']})['id']
def payload(b,rid,bundles):
    req=ok(b['clients'][b['id']],'/requests/'+rid+'/claim');m,g=bundles
    inputs={'s':b['g']['s'],'U':b['g']['U'],'q':req['q'],**{k:str(v) for k,v in req['request']['policy_parameters'].items()},'t':m['opening']['t'],'c':m['opening']['c'],'h':g['opening']['h'],'d':g['opening']['d'],'r_M':m['opening']['r'],'r_G':g['opening']['r'],'m_M':m['envelope']['metadata_field'],'m_G':g['envelope']['metadata_field'],'C_M':m['envelope']['commitment'],'C_G':g['envelope']['commitment']}
    r=subprocess.run(['node','tests/prove.mjs'],cwd=ROOT,input=json.dumps({'circuit_id':'business_operations_v1','input':inputs}),text=True,capture_output=True,timeout=60);assert r.returncode==0,'Local test-holder prover failed'
    return {'request_id':rid,'circuit_id':'business_operations_v1','attestations':[{k:x[k] for k in ['envelope','signature']} for x in bundles],**json.loads(r.stdout)}
def test_cohort_source_scopes_and_state(biz):
    b=biz;params={**b['period'],'business_id':b['bid']}
    assert b['clients']['logistics'].post('/api/business/cohorts/reconcile',json=params).status_code==409
    ok(b['clients']['marketplace'],'/business/cohorts/freeze',params);ok(b['clients']['logistics'],'/business/cohorts/reconcile',params)
    q='&'.join(f'{k}={v}' for k,v in params.items())
    m=ok(b['clients']['marketplace'],'/business/report?'+q,method='GET');g=ok(b['clients']['logistics'],'/business/report?'+q,method='GET')
    assert set(m['counters'])=={'total_orders','cancelled_orders'};assert set(g['counters'])=={'shipped_orders','delivered_orders'}
    assert b['clients']['partner'].get('/api/business/report?'+q).status_code==403
    own=ok(b['clients'][b['id']],'/business/report?'+q,method='GET');assert own['counters']=={'total_orders':1050,'cancelled_orders':21,'shipped_orders':1000,'delivered_orders':965}
def test_case_real_proof_and_independent_decision(biz):
    b=biz;bundles=issue(b);id=case(b);partner=b['clients']['partner'];holder=b['clients'][b['id']]
    assert partner.post('/api/business/cases/'+id+'/decision',json={'decision':'APPROVED','note':'Chưa có bằng chứng đúng kỳ.'}).status_code==409
    rid=ok(partner,'/business/cases/'+id+'/request')['request_id'];p=payload(b,rid,bundles);r=ok(holder,'/presentations',p);assert r['outcome']=='VERIFIED',r
    c=ok(partner,'/business/cases/'+id,method='GET');assert c['state']=='VERIFIED' and c['decision_note'] is None
    for private in ['"counters"','"total_orders"','"t"','"opening"','"rows"']:assert private not in json.dumps(c)
    assert b['clients'][b['other']].get('/api/business/cases/'+id).status_code==404
    assert b['clients']['store'].get('/api/business/cases/'+id).status_code==403
    decision={'decision':'APPROVED','note':'Đồng ý sau khi xem điều kiện và hồ sơ mô phỏng.'};assert ok(partner,'/business/cases/'+id+'/decision',decision)['state']=='APPROVED';assert ok(partner,'/business/cases/'+id+'/decision',decision)['state']=='APPROVED'
def test_case_decision_rechecks_revoke(biz):
    b=biz;bundles=issue(b);id=case(b);partner=b['clients']['partner'];rid=ok(partner,'/business/cases/'+id+'/request')['request_id'];p=payload(b,rid,bundles);assert ok(b['clients'][b['id']],'/presentations',p)['outcome']=='VERIFIED'
    aid=bundles[1]['envelope']['metadata']['attestation_id']
    def listed(client):return next(r for r in ok(client,'/issuances',method='GET') if r['attestation_id']==aid)
    before=listed(b['clients']['logistics'])
    assert before['credential_state']=='ACTIVE'
    assert all(before[k]==v for k,v in b['period'].items())
    assert 'envelope' not in before and 'key_state' not in before
    ok(b['clients']['logistics'],'/attestations/'+aid+'/revoke')
    assert listed(b['clients']['logistics'])['credential_state']=='REVOKED'
    assert listed(b['clients'][b['id']])['credential_state']=='REVOKED'
    r=partner.post('/api/business/cases/'+id+'/decision',json={'decision':'APPROVED','note':'Kiểm tra lại trạng thái trước quyết định.'});assert r.status_code==409 and r.json()['detail']=='EVIDENCE_NO_LONGER_VALID'
