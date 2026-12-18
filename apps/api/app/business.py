from . import runtime_v2 as v2
from datetime import datetime
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import Field
from sqlalchemy import select,update,func
from sqlalchemy.dialects.postgresql import insert
from .db import engine,users,orders,issuances,attestations,requests,results
from .commerce_db import business_profiles,cohorts,cases
from .schemas import Strict
from .auth import principal,require,uid,now,log
from .data_rules import ZONE,last_closed_period,cohort,logistics_counts
from .commerce import make_request,evidence_current

router=APIRouter(prefix='/api/business')
class ProfileIn(Strict):
    name:str=Field(min_length=3,max_length=100)
    industry:str=Field(min_length=3,max_length=100)
    contact:str=Field(min_length=3,max_length=150)
    description:str=Field(min_length=10,max_length=1000)
class PeriodIn(Strict):
    period_start:int=Field(ge=0)
    period_end:int=Field(gt=0)
class CohortIn(PeriodIn):business_id:str=Field(max_length=64)
class CaseIn(PeriodIn):
    partner_id:str=Field(max_length=64)
    purpose:str=Field(min_length=10,max_length=500)
    holder_id:str|None=None
class DecisionIn(Strict):
    decision:Literal['APPROVED','DECLINED']
    note:str=Field(min_length=10,max_length=500)
def validate_period(start,end):
    try:
        a=datetime.fromtimestamp(start,ZONE);b=datetime.fromtimestamp(end,ZONE)
    except (OverflowError,OSError,ValueError):
        raise HTTPException(422,'PERIOD_NOT_CLOSED') from None
    if a.day!=1 or b.day!=1 or any([a.hour,a.minute,a.second,b.hour,b.minute,b.second]) or (b.year*12+b.month)-(a.year*12+a.month)!=1 or end+14*86400>now():raise HTTPException(422,'PERIOD_NOT_CLOSED')
def market_rows(conn,bid):return [dict(r) for r in conn.execute(select(orders).where(orders.c.issuer_id=='marketplace',orders.c.owner_id==bid)).mappings()]
def latest_cohort(conn,bid,start,end):return conn.execute(select(cohorts).where(cohorts.c.business_id==bid,cohorts.c.period_start==start,cohorts.c.period_end==end).order_by(cohorts.c.version.desc()).limit(1)).mappings().first()
def freeze(conn,bid,start,end,p):
    if v2.official_v2(conn):return v2.freeze(conn,bid,start,end,p)
    validate_period(start,end)
    holder=conn.execute(select(users.c.id).where(users.c.business_id==bid,users.c.role=='BUSINESS').with_for_update()).scalar_one_or_none()
    if not holder:raise HTTPException(404,'BUSINESS_NOT_FOUND')
    manifest,t,c,digest=cohort(market_rows(conn,bid),bid,start,end,end+14*86400)
    if t==0:raise HTTPException(409,'EMPTY_COHORT')
    old=latest_cohort(conn,bid,start,end)
    if old and old['state']=='FROZEN' and old['digest']==digest:return dict(old)
    if old:conn.execute(update(cohorts).where(cohorts.c.id==old['id']).values(state='STALE'))
    row={'id':uid(),'business_id':bid,'period_start':start,'period_end':end,'cutoff_at':end+14*86400,'manifest':manifest,'digest':digest,'state':'FROZEN','logistics_state':'PENDING','version':1 if not old else old['version']+1,'created_at':now()}
    conn.execute(cohorts.insert().values(**row));log(conn,p,'FREEZE_COHORT',row['id']);return row
def reconcile(conn,bid,start,end,p):
    if v2.official_v2(conn):return v2.reconcile(conn,bid,start,end,p)
    validate_period(start,end);row=latest_cohort(conn,bid,start,end)
    if not row or row['state']!='FROZEN':raise HTTPException(409,'MARKETPLACE_MUST_FREEZE_FIRST')
    _,_,_,digest=cohort(market_rows(conn,bid),bid,start,end,end+14*86400)
    if digest!=row['digest']:raise HTTPException(409,'COHORT_SOURCE_CHANGED')
    src=[dict(r) for r in conn.execute(select(orders).where(orders.c.issuer_id=='logistics',orders.c.owner_id==bid)).mappings()]
    try:h,d=logistics_counts(row['manifest'],src)
    except ValueError:raise HTTPException(409,'COHORT_RECONCILIATION_FAILED')
    conn.execute(update(cohorts).where(cohorts.c.id==row['id']).values(logistics_state='RECONCILED'));log(conn,p,'RECONCILE_COHORT',row['id'])
    return {**dict(row),'logistics_state':'RECONCILED','shipped_orders':h,'delivered_orders':d}
@router.get('/profile')
def profile(p=Depends(principal)):
    require(p,'BUSINESS')
    with engine.connect() as conn:
        row=conn.execute(select(business_profiles).where(business_profiles.c.business_id==p['business_id'])).mappings().first()
        return dict(row) if row else {'business_id':p['business_id'],'name':'','industry':'','contact':'','description':''}
@router.put('/profile')
def profile_put(body:ProfileIn,p=Depends(principal)):
    require(p,'BUSINESS')
    with engine.begin() as conn:conn.execute(insert(business_profiles).values(business_id=p['business_id'],**body.model_dump()).on_conflict_do_update(index_elements=['business_id'],set_=body.model_dump()));log(conn,p,'UPDATE_BUSINESS_PROFILE',p['business_id'])
    return {'saved':True}
@router.get('/partners')
def partners(p=Depends(principal)):
    require(p,'BUSINESS')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(users.c.org,users.c.email).where(users.c.role=='BUSINESS_PARTNER',users.c.disabled==False,users.c.data_origin!='TEST')).mappings()]
@router.get('/subjects')
def subjects(p=Depends(principal)):
    require(p,'MARKETPLACE_ISSUER','LOGISTICS_ISSUER','BUSINESS_PARTNER')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(users.c.id,users.c.email,users.c.business_id).where(users.c.role=='BUSINESS',users.c.disabled==False,users.c.data_origin!='TEST')).mappings()]
@router.get('/periods')
def periods(p=Depends(principal)):
    require(p,'BUSINESS','MARKETPLACE_ISSUER','LOGISTICS_ISSUER','BUSINESS_PARTNER')
    start,end,cutoff=last_closed_period(now());out=[{'period_start':start,'period_end':end,'cutoff_at':cutoff}]
    for _ in range(5):
        end=start;dt=datetime.fromtimestamp(start,ZONE);year=dt.year if dt.month>1 else dt.year-1;month=dt.month-1 if dt.month>1 else 12;start=int(dt.replace(year=year,month=month).timestamp());out.append({'period_start':start,'period_end':end,'cutoff_at':end+14*86400})
    return out
@router.get('/report')
def report(period_start:int,period_end:int,business_id:str|None=None,offset:int=Query(0,ge=0),p=Depends(principal)):
    require(p,'BUSINESS','MARKETPLACE_ISSUER','LOGISTICS_ISSUER');validate_period(period_start,period_end)
    bid=p['business_id'] if p['role']=='BUSINESS' else business_id
    if not bid:raise HTTPException(422,'BUSINESS_REQUIRED')
    with engine.connect() as conn:
        market=market_rows(conn,bid);manifest,t,c,digest=cohort(market,bid,period_start,period_end,period_end+14*86400)
        source=[dict(r) for r in conn.execute(select(orders).where(orders.c.issuer_id=='logistics',orders.c.owner_id==bid)).mappings()]
        try:h,d=logistics_counts(manifest,source);matched=True
        except ValueError:h=d=None;matched=False
        cohort_row=latest_cohort(conn,bid,period_start,period_end)
        if v2.official_v2(conn):
            try:
                ctx,market_v2=v2.context(conn,bid,period_start,period_end)
                from . import data_rules_v2 as rules
                handover=rules.handover_manifest(ctx,rules.actual_handover_ids(market_v2,ctx));rd=rules.validate_manifest(handover)
                recon=conn.execute(select(v2.reconciliations).where(v2.reconciliations.c.id==rd)).mappings().first()
                cohort_row={'state':'FROZEN' if recon else 'DRAFT','logistics_state':'RECONCILED' if recon and recon['state']=='RECONCILED' else 'PENDING'}
            except HTTPException:cohort_row={'state':'DRAFT','logistics_state':'PENDING'}

        # Each issuer sees only its own counters and payload. Business can inspect its own complete operational report.
        counters=({'total_orders':t,'cancelled_orders':c,**({'order_handover_orders':len(rules.actual_handover_ids(market_v2,ctx))} if v2.official_v2(conn) and 'market_v2' in locals() else {})} if p['role']=='MARKETPLACE_ISSUER' else {'shipped_orders':h,'delivered_orders':d} if p['role']=='LOGISTICS_ISSUER' else {'total_orders':t,'cancelled_orders':c,'shipped_orders':h,'delivered_orders':d})
        source_rows=source if p['role']=='LOGISTICS_ISSUER' else market
        if p['role']=='BUSINESS':
            by_id={r['source_order_id']:r for r in source}
            source_rows=[{**r,'logistics_batch_id':by_id.get(r['source_order_id'],{}).get('batch_id'),'payload':{**r['payload'],**by_id.get(r['source_order_id'],{}).get('payload',{})}} for r in market]
        ids=set(manifest['order_ids_sorted']);selected=[r for r in source_rows if r['source_order_id'] in ids]
        return {'business_id':bid,'period_start':period_start,'period_end':period_end,'cutoff_at':period_end+14*86400,'counters':counters,'cohort_digest':digest,'cohort_state':cohort_row['state'] if cohort_row else 'DRAFT','logistics_state':cohort_row['logistics_state'] if cohort_row else 'PENDING','source_matches':matched,'rows':selected[offset:offset+30],'row_count':len(selected),'offset':offset,'source_note':'SEED: fixture có batch fixture-*; UI/import: batch do người có quyền tạo.'}
@router.post('/cohorts/freeze')
def freeze_route(body:CohortIn,p=Depends(principal)):
    require(p,'MARKETPLACE_ISSUER')
    with engine.begin() as conn:row=freeze(conn,body.business_id,body.period_start,body.period_end,p)
    return {k:row[k] for k in ['id','digest','state','version','logistics_state']}
@router.post('/cohorts/reconcile')
def reconcile_route(body:CohortIn,p=Depends(principal)):
    require(p,'LOGISTICS_ISSUER')
    with engine.begin() as conn:row=reconcile(conn,body.business_id,body.period_start,body.period_end,p)
    return {k:row[k] for k in ['id','digest','state','version','logistics_state','shipped_orders','delivered_orders']}
@router.post('/cases')
def case_create(body:CaseIn,p=Depends(principal)):
    require(p,'BUSINESS','BUSINESS_PARTNER');validate_period(body.period_start,body.period_end)
    with engine.begin() as conn:
        holder=p if p['role']=='BUSINESS' else conn.execute(select(users).where(users.c.id==body.holder_id,users.c.role=='BUSINESS')).mappings().first()
        if not holder:raise HTTPException(404,'BUSINESS_NOT_FOUND')
        partner=body.partner_id if p['role']=='BUSINESS' else p['org']
        if not conn.execute(select(users.c.id).where(users.c.org==partner,users.c.role=='BUSINESS_PARTNER',users.c.disabled==False)).first():raise HTTPException(404,'PARTNER_NOT_FOUND')
        profile=conn.execute(select(business_profiles).where(business_profiles.c.business_id==holder['business_id'])).mappings().first()
        if not profile:raise HTTPException(409,'COMPLETE_BUSINESS_PROFILE_FIRST')
        id=uid();conn.execute(cases.insert().values(id=id,holder_id=holder['id'],business_id=holder['business_id'],partner_id=partner,profile=dict(profile),period_start=body.period_start,period_end=body.period_end,purpose=body.purpose,state='SUBMITTED',created_at=now()));log(conn,p,'SUBMIT_COLLABORATION_CASE',id)
    return {'id':id}
def case_scope(p):
    require(p,'BUSINESS','BUSINESS_PARTNER')
    return cases.c.holder_id==p['id'] if p['role']=='BUSINESS' else cases.c.partner_id==p['org']
@router.get('/cases')
def case_list(p=Depends(principal)):
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(cases).where(case_scope(p),cases.c.holder_id.not_in(select(users.c.id).where(users.c.data_origin=='TEST'))).order_by(cases.c.created_at.desc())).mappings()]
@router.get('/cases/{id}')
def case_detail(id:str,p=Depends(principal)):
    with engine.connect() as conn:
        row=conn.execute(select(cases).where(cases.c.id==id,case_scope(p))).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        request=conn.execute(select(requests).where(requests.c.id==row['request_id'])).mappings().first() if row['request_id'] else None
        receipt=conn.execute(select(results.c.outcome,results.c.reason_code,results.c.verify_ms,results.c.created_at).where(results.c.id==row['result_id'])).mappings().first() if row['result_id'] else None
        return {**dict(row),'request':dict(request) if request else None,'receipt':dict(receipt) if receipt else None}
@router.post('/cases/{id}/request')
def case_request(id:str,p=Depends(principal)):
    require(p,'BUSINESS_PARTNER')
    with engine.begin() as conn:
        row=conn.execute(select(cases).where(cases.c.id==id,cases.c.partner_id==p['org']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if row['state'] in ('APPROVED','DECLINED'):raise HTTPException(409,'CASE_ALREADY_DECIDED')
        if row['request_id']:
            prior=conn.execute(select(requests).where(requests.c.id==row['request_id'])).mappings().first()
            if prior and prior['state'] in ('DRAFT','OPEN') and prior['expires_at']>now():return {'request_id':prior['id']}
        holder=conn.execute(select(users).where(users.c.id==row['holder_id'])).mappings().one()
        _,rid=make_request(conn,holder,p['org'],'operations-95-3',{'period_start':row['period_start'],'period_end':row['period_end']})
        conn.execute(update(cases).where(cases.c.id==id).values(request_id=rid,result_id=None,state='REQUESTED'));log(conn,p,'REQUEST_CASE_EVIDENCE',id)
    return {'request_id':rid}
@router.post('/cases/{id}/decision')
def decide(id:str,body:DecisionIn,p=Depends(principal)):
    require(p,'BUSINESS_PARTNER')
    with engine.begin() as conn:
        row=conn.execute(select(cases).where(cases.c.id==id,cases.c.partner_id==p['org']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if row['state'] in ('APPROVED','DECLINED'):
            if row['state']==body.decision and row['decision_note']==body.note:return {'state':row['state']}
            raise HTTPException(409,'CASE_ALREADY_DECIDED')
        if row['state']!='VERIFIED':raise HTTPException(409,'VERIFICATION_REQUIRED')
        evidence_current(conn,row['request_id'])
        conn.execute(update(cases).where(cases.c.id==id).values(state=body.decision,decision_note=body.note,decided_at=now()));log(conn,p,'CASE_'+body.decision,id)
    return {'state':body.decision}
