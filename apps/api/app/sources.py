"""Source edits are issuer-scoped; corrections revoke affected immutable snapshots."""
from fastapi import APIRouter,Depends,HTTPException
from pydantic import Field
from sqlalchemy import select,update
from .schemas import Strict
from .auth import principal,require,uid,now,log
from .db import engine,orders,imports,users,issuances,attestations
from .protocol import digest
from .data_rules import last_closed_period,cohort
import csv,io,json,re

router=APIRouter(prefix='/api')
class CSVIn(Strict):csv:str=Field(max_length=100000)
def source_payload(issuer,p):
    common={'test','handover_at','cancelled_at'}
    if issuer=='eshop':
        if set(p)!={'test','goods_vnd','shipping_vnd','status','refunds'}:raise ValueError()
        if type(p['test']) is not bool or p['status'] not in ('completed','cancelled','pending'):raise ValueError()
        for k in ['goods_vnd','shipping_vnd']:
            if type(p[k]) is not int or not 0<=p[k]<=100000000000000:raise ValueError()
        if not isinstance(p['refunds'],list) or len(p['refunds'])>100:raise ValueError()
        for r in p['refunds']:
            if set(r)!={'at','amount'} or any(type(r[k]) is not int or not 0<=r[k]<2**53 for k in r):raise ValueError()
        if sum(r['amount'] for r in p['refunds'])>p['goods_vnd']:raise ValueError()
    else:
        if set(p)!=(common|({'delivered_at'} if issuer=='logistics' else set())) or type(p['test']) is not bool:raise ValueError()
        for k in set(p)-{'test'}:
            if p[k] is not None and (type(p[k]) is not int or not 0<p[k]<2**53):raise ValueError()
        if p.get('delivered_at') and (not p['handover_at'] or p['delivered_at']<p['handover_at']):raise ValueError()
    return p
@router.post('/sources/import-csv')
def import_csv(body:CSVIn,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER','LOGISTICS_ISSUER')
    try:
        reader=csv.DictReader(io.StringIO(body.csv))
        if reader.fieldnames!=['source_order_id','owner_id','created_at','payload_json']:raise ValueError()
        rows=list(reader)
        if not 1<=len(rows)<=1100:raise ValueError()
        parsed=[];seen=set()
        for r in rows:
            if not re.fullmatch('[0-9a-f]{32}',r['source_order_id']) or r['source_order_id'] in seen:raise ValueError()
            seen.add(r['source_order_id']);created=int(r['created_at'])
            if not 0<=created<=now():raise ValueError()
            parsed.append({**r,'created_at':created,'payload':source_payload(p['org'],json.loads(r['payload_json']))})
    except (ValueError,TypeError,KeyError,csv.Error):raise HTTPException(422,'INVALID_SOURCE_CSV')
    batch=uid()
    with engine.begin() as conn:
        # Stable holder then status locks match binding replacement and issuance.
        holders=list(conn.execute(select(users).where(users.c.id.in_([r['owner_id'] for r in parsed]) if p['org']=='eshop' else users.c.business_id.in_([r['owner_id'] for r in parsed])).order_by(users.c.id).with_for_update()).mappings())
        permitted={u['id'] if p['org']=='eshop' else u['business_id'] for u in holders if u['role']==('CUSTOMER' if p['org']=='eshop' else 'BUSINESS')}
        if any(r['owner_id'] not in permitted for r in parsed):raise HTTPException(404,'OWNER_NOT_FOUND')
        existing=list(conn.execute(select(orders).where(orders.c.issuer_id==p['org'],orders.c.source_order_id.in_([r['source_order_id'] for r in parsed]))).mappings())
        by_id={r['source_order_id']:r for r in existing}
        if any(r['source_order_id'] in by_id and by_id[r['source_order_id']]['owner_id']!=r['owner_id'] for r in parsed):raise HTTPException(409,'SOURCE_OWNER_IMMUTABLE')
        aids=list(conn.execute(select(issuances.c.attestation_id).where(issuances.c.issuer_id==p['org'],issuances.c.holder_id.in_([u['id'] for u in holders]),issuances.c.attestation_id!=None)).scalars())
        for a in sorted(aids):
            conn.execute(select(attestations.c.id).where(attestations.c.id==a).with_for_update())
            conn.execute(update(attestations).where(attestations.c.id==a,attestations.c.state=='ACTIVE').values(state='REVOKED'))
        conn.execute(imports.insert().values(id=batch,issuer_id=p['org'],actor_id=p['id'],file_digest=digest(body.csv),state='VALIDATED',created_at=now()))
        for r in parsed:
            values={'issuer_id':p['org'],'source_order_id':r['source_order_id'],'owner_id':r['owner_id'],'created_at':r['created_at'],'payload':r['payload'],'batch_id':batch}
            if r['source_order_id'] in by_id:conn.execute(update(orders).where(orders.c.id==by_id[r['source_order_id']]['id']).values(**values))
            else:conn.execute(orders.insert().values(id=uid(),**values))
        if p['org'] in ('marketplace','logistics'):
            from .commerce_db import cohorts
            owners={r['owner_id'] for r in parsed}
            conn.execute(update(cohorts).where(cohorts.c.business_id.in_(owners)).values(**({'state':'STALE','logistics_state':'PENDING'} if p['org']=='marketplace' else {'logistics_state':'PENDING'})))
        log(conn,p,'IMPORT_SOURCE',batch)
    return {'batch_id':batch,'validated_rows':len(parsed),'revoked_snapshots':len(aids)}
@router.post('/reconciliation/propose')
def propose(body:CSVIn,p=Depends(principal)):
    require(p,'BUSINESS')
    try:
        reader=csv.DictReader(io.StringIO(body.csv));ids=[r['source_order_id'] for r in reader]
        if reader.fieldnames!=['source_order_id'] or not 1<=len(ids)<=1100 or len(set(ids))!=len(ids) or any(not re.fullmatch('[0-9a-f]{32}',i) for i in ids):raise ValueError()
    except (KeyError,ValueError,csv.Error):raise HTTPException(422,'INVALID_PROPOSAL_CSV')
    with engine.begin() as conn:
        rows=[dict(r) for r in conn.execute(select(orders).where(orders.c.issuer_id=='marketplace',orders.c.owner_id==p['business_id'])).mappings()]
        start,end,cutoff=last_closed_period(now());manifest,_,_,cd=cohort(rows,p['business_id'],start,end,cutoff)
        equal=sorted(ids)==manifest['order_ids_sorted'];log(conn,p,'PROPOSE_RECONCILIATION_MATCH' if equal else 'PROPOSE_RECONCILIATION_MISMATCH',digest(body.csv))
    return {'matched':equal,'cohort_digest':cd,'message':'Đề nghị không thay đổi dữ liệu nguồn và không tự động cấp chữ ký.'}
