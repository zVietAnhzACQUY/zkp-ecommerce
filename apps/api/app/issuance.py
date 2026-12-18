from . import runtime_v2 as v2
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,update,and_
from .db import engine,users,bindings,orders,imports,issuances,deliveries,keys,attestations
from .auth import principal,require,uid,now,log
from .schemas import Binding,IssuanceIn
from .protocol import field,hf,crypto_rpc,private_key,b64,signing_bytes,encrypt_delivery,decrypt_delivery,digest,P
from .data_rules import loyalty_window,last_closed_period,spending,cohort,logistics_counts
import secrets

router=APIRouter(prefix='/api')
ISSUERS={'eshop':('ESHOP_ISSUER','loyalty-spending/v1','loyalty/v1'),'marketplace':('MARKETPLACE_ISSUER','marketplace-ops/v1','marketplace/v1'),'logistics':('LOGISTICS_ISSUER','logistics-ops/v1','logistics/v1')}
def issued_to_holder(holder_id, attestation_ids):
    # Authorize the submitting account without exposing its snapshots to the verifier.
    with engine.connect() as conn:
        owned = conn.execute(select(issuances.c.attestation_id).where(
            issuances.c.holder_id == holder_id,
            issuances.c.attestation_id.in_(attestation_ids),
        )).scalars()
        return set(owned) == set(attestation_ids)

def own_issuance(conn,p,id):
    row=conn.execute(select(issuances).where(issuances.c.id==id)).mappings().first()
    if not row or (row['holder_id']!=p['id'] and row['issuer_id']!=p['org']):raise HTTPException(404,'NOT_FOUND')
    return row
@router.post('/bindings/ensure')
def ensure_binding(body:Binding,p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    if body.U=='0':raise HTTPException(422,'INVALID_BINDING')
    with engine.begin() as conn:
        conn.execute(select(users.c.id).where(users.c.id==p['id']).with_for_update())
        U=conn.execute(select(bindings.c.U).where(bindings.c.user_id==p['id'])).scalar_one_or_none()
        if U and U!=body.U:raise HTTPException(409,'BINDING_CHANGED')
        if not U:
            conn.execute(bindings.insert().values(user_id=p['id'],U=body.U))
            log(conn,p,'REGISTER_BINDING',p['id'])
    return {'U':body.U}

@router.post('/bindings')
def bind(body:Binding,p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    if body.U=='0':raise HTTPException(422,'INVALID_BINDING')
    with engine.begin() as conn:
        # Lock holder account serializes binding replacement, approval and delivery.
        conn.execute(select(users.c.id).where(users.c.id==p['id']).with_for_update())
        previous=conn.execute(select(bindings).where(bindings.c.user_id==p['id'])).mappings().first()
        if previous and previous['U']==body.U:return {'U':body.U}
        old=list(conn.execute(select(issuances.c.attestation_id).where(issuances.c.holder_id==p['id'],issuances.c.attestation_id!=None)).scalars())
        for id in sorted(old):
            conn.execute(select(attestations.c.id).where(attestations.c.id==id).with_for_update())
            conn.execute(update(attestations).where(attestations.c.id==id).values(state='SUPERSEDED'))
        conn.execute(update(issuances).where(issuances.c.holder_id==p['id'],issuances.c.state=='REQUESTED').values(state='CANCELLED'))
        if previous:conn.execute(update(bindings).where(bindings.c.user_id==p['id']).values(U=body.U))
        else:conn.execute(bindings.insert().values(user_id=p['id'],U=body.U))
        log(conn,p,'REGISTER_BINDING',p['id'])
    return {'U':body.U}
@router.post('/issuances')
def request_issuance(body:IssuanceIn,p=Depends(principal)):
    require(p,'CUSTOMER' if body.issuer_id=='eshop' else 'BUSINESS')
    start=end=None
    if body.issuer_id!='eshop':
        from .business import validate_period
        default_start,default_end,_=last_closed_period(now())
        start=body.period_start if body.period_start is not None else default_start
        end=body.period_end if body.period_end is not None else default_end
        validate_period(start,end)
    with engine.begin() as conn:
        conn.execute(select(users.c.id).where(users.c.id==p['id']).with_for_update())
        version=body.protocol_version or (2 if v2.official_v2(conn) else 1)
        if version==2 and not v2.enabled(conn):raise HTTPException(409,'VERSION_UNAVAILABLE')
        U=conn.execute(select(bindings.c.U).where(bindings.c.user_id==p['id'])).scalar_one_or_none()
        if not U:raise HTTPException(409,'REGISTER_BINDING_FIRST')
        existing=conn.execute(select(issuances.c.id).where(issuances.c.holder_id==p['id'],issuances.c.issuer_id==body.issuer_id,issuances.c.state=='REQUESTED',issuances.c.protocol_version==version,issuances.c.period_start==start,issuances.c.period_end==end)).scalar_one_or_none()
        if existing:return {'id':existing}
        id=uid();conn.execute(issuances.insert().values(id=id,holder_id=p['id'],issuer_id=body.issuer_id,U=U,protocol_version=version,state='REQUESTED',created_at=now(),period_start=start,period_end=end))
        log(conn,p,'REQUEST_ISSUANCE',id)
    return {'id':id}
@router.get('/issuances')
def list_issuances(p=Depends(principal)):
    with engine.connect() as conn:
        predicate=issuances.c.holder_id==p['id'] if p['role'] in ('CUSTOMER','BUSINESS') else issuances.c.issuer_id==p['org']
        query=select(issuances.c.protocol_version,issuances.c.id,issuances.c.holder_id,issuances.c.issuer_id,issuances.c.state,issuances.c.attestation_id,issuances.c.created_at,issuances.c.period_start,issuances.c.period_end,attestations.c.state.label('attestation_state'),attestations.c.envelope,keys.c.state.label('key_state')).select_from(issuances.outerjoin(attestations,issuances.c.attestation_id==attestations.c.id).outerjoin(keys,attestations.c.key_id==keys.c.id)).where(predicate,issuances.c.holder_id.not_in(select(users.c.id).where(users.c.data_origin=='TEST'))).order_by(issuances.c.created_at.desc())
        rows=[]
        for r in conn.execute(query).mappings():
            item=dict(r);envelope=item.pop('envelope');key_state=item.pop('key_state');state=item.pop('attestation_state')
            item['credential_state']=('KEY_COMPROMISED' if key_state=='COMPROMISED' else 'EXPIRED' if envelope['metadata']['expires_at']<=now() else state) if envelope else None
            rows.append(item)
        return rows
@router.get('/credentials/status')
def credential_status(p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    with engine.connect() as conn:
        rows=conn.execute(select(attestations.c.id,attestations.c.state,attestations.c.envelope,keys.c.state.label('key_state'),deliveries.c.expires_at.label('delivery_expires_at')).join(issuances,issuances.c.attestation_id==attestations.c.id).join(keys,keys.c.id==attestations.c.key_id).outerjoin(deliveries,deliveries.c.id==attestations.c.id).where(issuances.c.holder_id==p['id'])).mappings()
        return [{'id':r['id'],'state':'KEY_COMPROMISED' if r['key_state']=='COMPROMISED' else 'EXPIRED' if r['envelope']['metadata']['expires_at']<=now() else r['state'],'schema_id':r['envelope']['metadata']['schema_id'],'protocol_version':2 if r['envelope']['format']=='zk-attestation/v2' else 1,'issuer_id':r['envelope']['metadata']['issuer_id'],'expires_at':r['envelope']['metadata']['expires_at'],'delivery_expires_at':r['delivery_expires_at']} for r in rows]
@router.get('/sources')
def source_list(p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER','LOGISTICS_ISSUER')
    with engine.connect() as conn:
        rows=[dict(x) for x in conn.execute(select(orders).where(orders.c.issuer_id==p['org'],orders.c.owner_id.not_in(select(users.c.id).where(users.c.data_origin=='TEST')),orders.c.owner_id.not_in(select(users.c.business_id).where(users.c.data_origin=='TEST',users.c.business_id!=None))).limit(1100)).mappings()]
    return {'issuer_id':p['org'],'count':len(rows),'rows':rows}
@router.get('/issuances/{id}/snapshot')
def preview(id:str,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER','LOGISTICS_ISSUER')
    with engine.connect() as conn:
        row=own_issuance(conn,p,id)
        return source_snapshot(conn,row,now())
def source_snapshot(conn,row,at):
    if row.get('protocol_version',1)==2:
        return v2.customer_source(conn,row['holder_id'],at) if row['issuer_id']=='eshop' else v2.business_source(conn,row,at)
    holder=conn.execute(select(users).where(users.c.id==row['holder_id'])).mappings().one()
    owner=holder['id'] if row['issuer_id']=='eshop' else holder['business_id']
    src=[dict(x) for x in conn.execute(select(orders).where(orders.c.issuer_id==row['issuer_id'],orders.c.owner_id==owner)).mappings()]
    if row['issuer_id']=='eshop':
        start,end=loyalty_window(at)
        return {'period_start':start,'period_end':end,'cutoff_at':at,'business_id':None,'cohort_digest':None,'rules_id':'loyalty-rules/v1','values':{'spending':str(spending(src,start,end,at))},'source_digest':digest(src)}
    start,end,cutoff=last_closed_period(at)
    if row.get('period_start') is not None:start,end=row['period_start'],row['period_end'];cutoff=end+14*86400
    # Marketplace manifest is frozen deterministically by period; the Holder cannot select rows.
    market=[dict(x) for x in conn.execute(select(orders).where(orders.c.issuer_id=='marketplace',orders.c.owner_id==owner)).mappings()]
    manifest,t,c,cohort_digest=cohort(market,owner,start,end,cutoff)
    values={'t':str(t),'c':str(c)}
    if row['issuer_id']=='logistics':
        h,d=logistics_counts(manifest,src);values={'h':str(h),'d':str(d)}
    return {'period_start':start,'period_end':end,'cutoff_at':cutoff,'business_id':owner,'cohort_digest':cohort_digest,'rules_id':'ops-rules/v1','values':values,'source_digest':digest(src),'cohort_size':t}
@router.post('/issuances/{id}/approve')
def approve(id:str,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER','LOGISTICS_ISSUER')
    with engine.begin() as conn:
        row=own_issuance(conn,p,id)
        conn.execute(select(users.c.id).where(users.c.id==row['holder_id']).with_for_update())
        row=conn.execute(select(issuances).where(issuances.c.id==id).with_for_update()).mappings().one()
        if row['state']=='ISSUED':return {'attestation_id':row['attestation_id']}
        if row['state']!='REQUESTED':raise HTTPException(409,'ISSUANCE_NOT_OPEN')
        U=conn.execute(select(bindings.c.U).where(bindings.c.user_id==row['holder_id'])).scalar_one()
        if U!=row['U']:raise HTTPException(409,'BINDING_CHANGED')
        at=now();issuer=row['issuer_id'];version=row.get('protocol_version',1);schema=v2.SCHEMAS[issuer] if version==2 else ISSUERS[issuer][1]
        if version==2 and not v2.enabled(conn):raise HTTPException(409,'VERSION_UNAVAILABLE')
        if issuer!='eshop' and version==1:
            from .business import freeze,reconcile
            holder=conn.execute(select(users).where(users.c.id==row['holder_id'])).mappings().one()
            start,end,_=last_closed_period(at)
            start=row['period_start'] if row['period_start'] is not None else start
            end=row['period_end'] if row['period_end'] is not None else end
            if issuer=='marketplace':freeze(conn,holder['business_id'],start,end,p)
            else:reconcile(conn,holder['business_id'],start,end,p)
        snap=source_snapshot(conn,row,at)
        key=conn.execute(select(keys).where(keys.c.issuer_id==issuer,keys.c.schema_id==schema,keys.c.state=='ACTIVE',keys.c.valid_from<=at,keys.c.valid_to>at).order_by(keys.c.valid_from.desc()).with_for_update()).mappings().first()
        if not key:raise HTTPException(409,'NO_ACTIVE_KEY')
        aid=uid();meta={k:snap[k] for k in ['business_id','period_start','period_end','cutoff_at','cohort_digest','rules_id']}
        if version==2:meta['reconciliation_digest']=snap['reconciliation_digest']
        meta.update(attestation_id=aid,issuer_id=issuer,key_id=key['id'],schema_id=schema,subject_binding=U,issued_at=at,expires_at=at+(7 if issuer=='eshop' else 30)*86400,status_registry_id='zkcommerce-local-v1',status_entry_id=aid)
        m=hf('metadata/v1',meta);r=str(secrets.randbelow(P-1)+1);v=snap['values'];domain=hf('domain/v1',ISSUERS[issuer][2].replace('/v1','/v2') if version==2 else ISSUERS[issuer][2])
        values=[v['spending']] if issuer=='eshop' else ([v['t'],v['c']] if issuer=='marketplace' else [v['h'],v['d']])
        if version==2:values=[v[k] for k in (['spending','completed','cancelled','total'] if issuer=='eshop' else ['t','c','h_o'] if issuer=='marketplace' else ['h','d'])]
        C=crypto_rpc({'op':'pose','values':[domain,U,*values,r,m]})['value']
        envelope={'format':'zk-attestation/v2' if version==2 else 'zk-attestation/v1','metadata':meta,'metadata_field':m,'commitment':C}
        signature=b64(private_key(key['id']).sign(signing_bytes(envelope)))
        conn.execute(attestations.insert().values(id=aid,issuer_id=issuer,key_id=key['id'],envelope=envelope,signature=signature,state='ACTIVE'))
        bundle={'envelope':envelope,'signature':signature,'opening':{**v,'r':r}}
        conn.execute(deliveries.insert().values(id=aid,holder_id=row['holder_id'],ciphertext=encrypt_delivery(bundle),expires_at=at+600))
        conn.execute(update(issuances).where(issuances.c.id==id).values(state='ISSUED',snapshot=snap,attestation_id=aid))
        log(conn,p,'ISSUE_ATTESTATION',aid)
    return {'attestation_id':aid}
@router.get('/deliveries/{id}')
def delivery(id:str,p=Depends(principal)):
    require(p,'CUSTOMER','BUSINESS')
    with engine.connect() as conn:
        row=conn.execute(select(deliveries).where(deliveries.c.id==id,deliveries.c.holder_id==p['id'])).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if row['expires_at']<=now():raise HTTPException(410,'DELIVERY_EXPIRED_REQUEST_REISSUE')
        return decrypt_delivery(row['ciphertext'])
@router.post('/attestations/{id}/revoke')
def revoke(id:str,p=Depends(principal)):
    require(p,'ESHOP_ISSUER','MARKETPLACE_ISSUER','LOGISTICS_ISSUER')
    with engine.begin() as conn:
        row=conn.execute(select(attestations).where(attestations.c.id==id,attestations.c.issuer_id==p['org']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        conn.execute(update(attestations).where(attestations.c.id==id).values(state='REVOKED'));log(conn,p,'REVOKE',id)
    return {'state':'REVOKED'}
