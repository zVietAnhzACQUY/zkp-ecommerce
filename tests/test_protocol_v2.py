import copy,json
from pathlib import Path
import pytest
from apps.api.app.data_rules_v2 import allocate_discount,remaining_goods,customer_snapshot,handover_manifest,validate_manifest,reconcile_handover,business_snapshot,business_cohort_digest,tagged_digest

def payload(**kw):
    return dict(schema='commerce-source/v2',lines=[{'id':'a','unit_price':600000,'quantity':1}],discount_vnd=0,shipping_vnd=30000,refunds=[],paid_at=120,completed_at=130,**kw)
def row(id='a',p=None,owner='customer'):
    return {'source_order_id':id,'owner_id':owner,'created_at':110,'payload':p or payload()}
def snap(rows):
    from apps.api.app.data_rules import loyalty_window
    cutoff=1760000000;start,end=loyalty_window(cutoff)
    def timestamp(v):return None if v is None else cutoff+(v-300) if v>=300 else start+(v-100)
    data=copy.deepcopy(rows)
    for r in data:
        r['created_at']=timestamp(r['created_at'])
        p=r['payload']
        for k in ('paid_at','completed_at','cancelled_at','handover_at'):
            if k in p:p[k]=timestamp(p[k])
        for refund in p.get('refunds',[]):refund['confirmed_at']=timestamp(refund['confirmed_at'])
    return customer_snapshot(data,'customer',start,end,cutoff)['values']
def refund(id='r',amount=200000,goods=None,fee=0,state='CONFIRMED',at=200):return dict(id=id,amount_vnd=amount,goods_by_line={'a':amount-fee} if goods is None else goods,shipping_vnd=fee,state=state,confirmed_at=at)

def test_rounding_is_integer_deterministic():
    lines=[{'id':k,'unit_price':1,'quantity':1} for k in ('c','b','a')]
    assert allocate_discount(lines,1)=={'a':0,'b':1,'c':1}
    assert allocate_discount(list(reversed(lines)),1)=={'a':0,'b':1,'c':1}
@pytest.mark.parametrize('change,expected',[
    ({},('600000','1')),({'paid_at':None},('0','0')),({'completed_at':None},('0','0')),({'paid_at':301},('0','0')),({'refunds':[refund()]},('400000','1')),({'refunds':[refund(amount=600000)]},('0','0')),({'refunds':[refund(amount=30000,goods={},fee=30000)]},('600000','1')),({'refunds':[refund(state='PENDING')]},('600000','1')),({'refunds':[refund(at=301)]},('600000','1')),({'refunds':[refund(),refund()]},('400000','1'))])
def test_financial_cutoff(change,expected):
    p=payload();p.update(change);v=snap([row(p=p)])
    assert (v['spending'],v['completed'])==expected
    assert v['cancelled']=='0' and v['total']=='1'
@pytest.mark.parametrize('r',[refund(amount=600001),refund(amount=30001,goods={},fee=30001),refund(amount=1,goods={'unknown':1}),refund(amount=3,goods={'a':2}),refund(amount=-1)])
def test_reject_unverifiable_refunds(r):
    p=payload();p['refunds']=[r]
    with pytest.raises(ValueError):snap([row(p=p)])
def test_conflicting_duplicate_refund():
    p=payload();p['refunds']=[refund(),refund(amount=1)]
    with pytest.raises(ValueError,match='REFUND_ID_CONFLICT'):snap([row(p=p)])
def test_cohort_exclusions_and_dedupe():
    a=row();test=row('test',payload(test=True));other=row('other',owner='different')
    assert snap([a,copy.deepcopy(a),test,other])['total']=='1'
    b=copy.deepcopy(a);b['payload']['discount_vnd']=1
    with pytest.raises(ValueError,match='DUPLICATE_SOURCE_CONFLICT'):snap([a,b])
def test_customer_fixture_from_twenty_source_orders():
    rows=[row(str(i)) for i in range(20)]
    rows[17]['payload']['lines'][0]['unit_price']=1800000
    rows[18]['payload'].update(paid_at=None,completed_at=None,cancelled_at=140)
    rows[19]['payload'].update(paid_at=None,completed_at=None)
    assert snap(rows)=={'spending':'12000000','completed':'18','cancelled':'1','total':'20'}
def test_legacy_source_not_inferred():
    with pytest.raises(ValueError,match='SOURCE_VERSION_REQUIRED'):snap([row(p={'status':'completed','goods_vnd':600000})])

def context():return dict(business_id='business-demo',subject_binding='123',period_start=100,period_end=200,cutoff_at=300,cohort_digest='a'*64,rules_id='ops-rules/v2',source_namespace='abc-orders')
def business_rows(ids):
    return [row(id,payload(handover_at=150,handover_kind='ACTUAL',source_namespace='abc-orders',delivered_at=170),owner='business-demo') for id in ids]
def test_equal_totals_different_handover_sets_rejected():
    order=business_rows(['a','b']);ctx=context();ctx['cohort_digest']=business_cohort_digest(order,ctx);m=handover_manifest(ctx,['a','b']);logistics=business_rows(['a','c'])
    with pytest.raises(ValueError,match='HANDOVER_SET_MISMATCH'):reconcile_handover(m,order,logistics)
def test_manifest_adversaries():
    ctx=context();ctx['cohort_digest']=business_cohort_digest(business_rows(['a','b']),ctx);m=handover_manifest(ctx,['b','a'])
    assert validate_manifest(m)==reconcile_handover(m,business_rows(['a','b']),business_rows(['a','b']))
    for field,value in [('schema','handover-manifest/v1'),('order_ids_sorted',['b','a']),('order_ids_sorted',['a','a']),('rules_id','ops-rules/v1')]:
        bad={**m,field:value}
        with pytest.raises(ValueError):validate_manifest(bad)
    for field,value in [('business_id','other'),('subject_binding','124'),('cohort_digest','b'*64),('cutoff_at',301)]:assert validate_manifest({**m,field:value})!=validate_manifest(m)
    with pytest.raises(ValueError):handover_manifest(context(),[' a'])
    with pytest.raises(ValueError):handover_manifest(context(),['a','a'])
def test_pickup_request_is_not_handover():
    ctx=context();ctx['cohort_digest']=business_cohort_digest(business_rows(['a']),ctx);m=handover_manifest(ctx,['a']);r=business_rows(['a']);r[0]['payload']['handover_kind']='PICKUP_REQUEST'
    with pytest.raises(ValueError,match='ACTUAL_HANDOVER_REQUIRED'):reconcile_handover(m,r,business_rows(['a']))
def test_business_example_derived_from_sources():
    rows=business_rows([f'order-{i:05}' for i in range(10000)])
    for i,r in enumerate(rows):
        if i<200:r['payload'].update(handover_at=None,delivered_at=None,cancelled_at=140)
        elif i>=9657:r['payload']['delivered_at']=None
    ids=[r['source_order_id'] for r in rows[200:]];ctx=context();ctx['cohort_digest']=business_cohort_digest(rows,ctx);m=handover_manifest(ctx,ids)
    assert business_snapshot(m,rows,copy.deepcopy(rows))['order_values']=={'t':'10000','c':'200','h_o':'9800'}
    assert business_snapshot(m,rows,copy.deepcopy(rows))['logistics_values']=={'h':'9800','d':'9457'}
def test_manifest_golden():
    g=json.loads(Path('fixtures/handover-v2-golden.json').read_text(encoding='utf-8'))
    assert validate_manifest(g['manifest'])==g['digest']

@pytest.mark.parametrize('id',['loyalty_combined_v2','business_reconciled_v2'])
def test_v2_artifact_hashes(id):
    import hashlib
    path=Path('artifacts')/id
    if not (path/'manifest.json').exists():pytest.skip('Build v2 artifacts separately before crypto verification')
    m=json.loads((path/'manifest.json').read_text())
    assert m['setup']['ptau_verified'] and m['setup']['zkey_verified']
    assert hashlib.sha256(Path('circuits/lib/domains_v2.circom').read_bytes()).hexdigest()==m['domain_library_sha256']
    assert m['setup']['mode']=='SINGLE_MACHINE_DEMO_NOT_PRODUCTION'
    assert hashlib.sha256(Path(f'circuits/{id}.circom').read_bytes()).hexdigest()==m['source_sha256']
    for f,want in m['files'].items():assert hashlib.sha256((path/f).read_bytes()).hexdigest()==want
