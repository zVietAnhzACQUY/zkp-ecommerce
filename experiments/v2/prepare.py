"""Create source evidence through existing business APIs in an isolated database."""
import os,json,time,csv,io,hashlib
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import select
from apps.api.app.main import app
from apps.api.app.app_boundaries import APPS
from apps.api.app.db import engine,users
from apps.api.app.auth import uid
from apps.api.app import runtime_v2 as runtime,data_rules_v2 as rules
from experiments.v2.cases import LOYALTY,BUSINESS,loyalty_values,qualifies

def guard():
    u=engine.url
    if u.host!='127.0.0.1' or u.port!=15440 or not u.database.startswith('zkp_test_run_'):
        raise RuntimeError('Experiments require a newly provisioned isolated test database')
    if 'test-runs' not in Path(os.environ['KEY_DIRECTORY']).parts:raise RuntimeError('Separate test keys required')

def client(application,email):
    c=TestClient(app,client=('experiment-'+uid(),40000));c.headers.update({'X-ZKP-App':application,'Origin':APPS[application]['origin']})
    r=c.post('/api/auth/login',json={'email':email,'password':os.environ['DEMO_PASSWORD']})
    if r.status_code!=200:raise RuntimeError('Experiment login failed for '+application)
    c.headers['X-CSRF-Token']=r.json()['csrf'];return c

def call(c,path,body=None,method='POST',expected=200):
    r=c.request(method,'/api'+path,json=body,headers={'Idempotency-Key':uid()})
    if r.status_code!=expected:raise RuntimeError(f'{method} {path}: HTTP {r.status_code} {r.json().get("detail", "unexpected")}')
    return r.json()

def source_rows(case,bid,start):
    market=[];logistics=[]
    for i in range(case['t']):
        sid=hashlib.sha256((case['id']+':'+str(i)).encode()).hexdigest()[:32]
        handed=case['c']<=i<case['c']+case['h'];delivered=case['c']<=i<case['c']+case['d']
        p={'test':False,'cancelled_at':start+300 if i<case['c'] else None,'handover_at':start+600 if handed else None}
        market.append(dict(source_order_id=sid,owner_id=bid,created_at=start+100,payload=p))
        logistics.append(dict(source_order_id=sid,owner_id=bid,created_at=start+100,payload={**p,'delivered_at':start+900 if delivered else None}))
    if case.get('mismatch'):
        a=case['c'];b=case['c']+case['h']
        logistics[b]['payload'].update(handover_at=start+600,delivered_at=logistics[a]['payload']['delivered_at'])
        logistics[a]['payload'].update(handover_at=None,delivered_at=None)
    return market,logistics

def csv_text(rows):
    out=io.StringIO();w=csv.writer(out);w.writerow(['source_order_id','owner_id','created_at','payload_json'])
    for r in rows:w.writerow([r['source_order_id'],r['owner_id'],r['created_at'],json.dumps(r['payload'],separators=(',',':'))])
    return out.getvalue()

def prepare(folder,case_ids=None):
    guard();folder=Path(folder);(folder/'inputs').mkdir(parents=True,exist_ok=True)
    admin=client('platform-admin','admin@demo.local');staff=client('abc-business','eshop@demo.local')
    market=client('order-data-issuer','marketplace@demo.local');logistics=client('logistics-issuer','logistics@demo.local')
    category=call(staff,'/commerce/manage/categories',{'name':'Nguồn thực nghiệm riêng'})['id']
    products = {}
    # Alternate actual products while preserving each recipe's original price and quantity.
    catalog = [
        ('Đèn bàn', 'lamp'), ('Kệ bàn', 'desk'), ('Bình nước', 'bottle'),
        ('Túi vải', 'tote'), ('Sổ tay', 'journal'), ('Ghế làm việc', 'chair'),
    ]
    def product(price, index):
        name, image = catalog[index % len(catalog)]
        key = (price, image)
        if key not in products:
            products[key] = call(staff, '/commerce/manage/products', dict(
                category_id=category, name=f'{name} – mẫu {price:,} đồng',
                description='Sản phẩm mô phỏng trong bộ dữ liệu thực nghiệm.',
                image=f'/products/{image}.svg', price=price, stock=2000))['id']
        return products[key]
    cases=[];selected=set(case_ids) if case_ids else {c['id'] for c in LOYALTY+BUSINESS}
    if selected-{c['id'] for c in LOYALTY+BUSINESS}:raise ValueError('Unknown experiment recipe')
    for spec in [c for c in LOYALTY if c['id'] in selected]:
        email=spec['id']+'@experiment.local'
        account=call(admin,'/admin/users',dict(email=email,password=os.environ['DEMO_PASSWORD'],role='CUSTOMER'))
        shop=client('abc-shop',email);dataset=call(shop,'/addresses/dataset',method='GET')
        address=call(shop,'/commerce/addresses',dict(recipient='Nguyễn An',phone='0901234567',street='123 Phố Hàng Bài',city='Thành phố Hà Nội',ward='Phường Hoàn Kiếm',province_code='01',ward_code='00070',dataset_version=dataset['version']))['id']
        order_ids=[]
        for i in range(spec['total']):
            price=spec['price']+(spec.get('first_delta',0) if i==0 else 0)
            call(shop,'/commerce/stores/eshop/cart',dict(product_id=product(price,i),quantity=1),'PUT')
            quote=call(shop,'/commerce/stores/eshop/quotes',dict(address_id=address,payment_method='BANK_SIM'))['id']
            oid=call(shop,'/commerce/orders',{'quote_id':quote})['id'];order_ids.append(oid)
            if i<spec['n']:
                attempt=call(staff,'/payments/orders/'+oid,method='GET')[0]
                call(staff,'/payments/attempts/'+attempt['id']+'/simulate',dict(event_id=uid(),amount=attempt['amount'],outcome='PAID'))
                for state in ('CONFIRMED','SHIPPED','DELIVERED','COMPLETED'):call(staff,'/commerce/orders/'+oid+'/state',{'state':state})
            elif i<spec['n']+spec['cancelled']:call(staff,'/commerce/orders/'+oid+'/state',{'state':'CANCELLED'})
        if spec.get('refund'):call(staff,'/commerce/orders/'+order_ids[0]+'/refunds',dict(amount=spec['refund'],restock=False,reason='Hoàn tiền hàng theo chứng từ'))
        if spec.get('fee_refund'):call(staff,'/commerce/orders/'+order_ids[0]+'/refund-shipping',dict(amount=spec['fee_refund'],restock=False,reason='Hoàn phí giao hàng theo chứng từ'))
        cases.append(dict(**spec,scenario='loyalty',email=email,holder_id=account['id'],address_id=address,expected_values=loyalty_values(spec),order_ids=order_ids))
        print('Prepared source',spec['id'],flush=True)
    period=call(market,'/business/periods',method='GET')[0]
    for spec in [c for c in BUSINESS if c['id'] in selected]:
        email=spec['id']+'@experiment.local';account=call(admin,'/admin/users',dict(email=email,password=os.environ['DEMO_PASSWORD'],role='BUSINESS'))
        holder=client('abc-business',email)
        call(holder,'/business/profile',dict(name='Doanh nghiệp '+spec['id'],industry='Đồ dùng gia đình',contact=email,description='Hồ sơ hư cấu cho thực nghiệm trên dữ liệu nguồn riêng.'),'PUT')
        m,g=source_rows(spec,account['org'],period['period_start'])
        batches={}
        for issuer,c,rows in [('marketplace',market,m),('logistics',logistics,g)]:
            raw=csv_text(rows);(folder/'inputs'/f'{spec["id"]}-{issuer}.csv').write_text(raw,encoding='utf-8')
            if rows:batches[issuer]=call(c,'/sources/import-csv',{'csv':raw})['batch_id']
        cases.append(dict(**spec,scenario='business',email=email,holder_id=account['id'],business_id=account['org'],period=period,batch_ids=batches,expected_values={k:str(spec[k]) for k in ('t','c','h','d')}))
        print('Prepared source',spec['id'],flush=True)
    time.sleep(1.1) # created_at==cutoff is intentionally excluded by the real half-open window.
    observations=[]
    with engine.connect() as conn:
        for case in cases:
            if case['scenario']=='loyalty':
                snap=runtime.customer_source(conn,case['holder_id'],int(time.time()));actual=snap['values']
                source_input={'synthetic':True,'scenario':'loyalty','case':case['id'],'holder_id':case['holder_id'],'period_start':snap['period_start'],'period_end':snap['period_end'],'cutoff_at':snap['cutoff_at'],'rows':runtime.commerce_rows(conn,case['holder_id'],snap['period_start'],snap['period_end'],snap['cutoff_at'])}
                assert actual==case['expected_values'],case['id']
                result=qualifies('loyalty',actual);assert result==case['expected']
            else:
                ctx=dict(business_id=case['business_id'],subject_binding='1',period_start=period['period_start'],period_end=period['period_end'],cutoff_at=period['cutoff_at'],cohort_digest='0'*64,rules_id='ops-rules/v2',source_namespace='abc-orders')
                m=runtime.business_rows(conn,'marketplace',case['business_id']);g=runtime.business_rows(conn,'logistics',case['business_id'])
                ctx['cohort_digest']=rules.business_cohort_digest(m,ctx);manifest=rules.handover_manifest(ctx,rules.actual_handover_ids(m,ctx))
                source_input={'synthetic':True,'scenario':'business','case':case['id'],'context':ctx,'manifest':manifest,'order_rows':m,'logistics_rows':g}
                try:
                    actual=rules.business_snapshot(manifest,m,g);values={**actual['order_values'],**actual['logistics_values']}
                    assert {k:values[k] for k in ('t','c','h','d')}==case['expected_values']
                    result=qualifies('business',values);assert result==case['expected']
                    actual=values
                except ValueError as e:
                    if not case.get('mismatch'):raise
                    assert str(e)=='HANDOVER_SET_MISMATCH';actual={'rejection':'HANDOVER_SET_MISMATCH'};result=False
            (folder/'inputs'/f'{case["id"]}-adapter.json').write_text(json.dumps(source_input,indent=2),encoding='utf-8')
            observations.append(dict(case=case['id'],layer='database-adapter-independent',expected=case['expected'],observed=result,values=actual,matched=True))
    (folder/'dataset.json').write_text(json.dumps({'synthetic':True,'recipes_version':1,'cases':cases},ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'source-observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')
    return cases
