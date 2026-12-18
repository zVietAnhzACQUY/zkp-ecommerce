"""Versioned source rules only. No DB writes and no legacy source inference."""
import re
from .protocol import canonical,field
from .data_rules import loyalty_window
from hashlib import sha256

MAX_MONEY=100_000_000_000_000
MAX_COUNT=1_000_000_000
ID=re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")
def integer(v,maximum=MAX_MONEY):
    if type(v) is not int or not 0<=v<=maximum:raise ValueError('SOURCE_RANGE')
    return v

def identifier(value):
    if not isinstance(value,str) or not ID.fullmatch(value):raise ValueError('SOURCE_IDENTIFIER')
    return value

def tagged_digest(domain,value):return sha256(domain.encode('ascii')+b'\0'+canonical(value)).hexdigest()

def allocate_discount(lines,discount):
    """Largest remainder in VND; equal remainders break by ASCII line ID."""
    discount=integer(discount);gross={}
    for line in lines:
        key=identifier(line['id'])
        if key in gross:raise ValueError('DUPLICATE_LINE')
        quantity=integer(line['quantity'],99)
        if not quantity:raise ValueError('SOURCE_QUANTITY')
        gross[key]=integer(integer(line['unit_price'])*quantity)
    total=integer(sum(gross.values()))
    if not total or discount>total:raise ValueError('SOURCE_DISCOUNT')
    shares={key:discount*amount//total for key,amount in gross.items()}
    remaining=discount-sum(shares.values())
    order=sorted(gross,key=lambda k:(-(discount*gross[k]%total),k))
    for key in order[:remaining]:shares[key]+=1
    return {key:gross[key]-shares[key] for key in sorted(gross)}

def remaining_goods(payload,cutoff):
    """Explicit line/fee allocation required; pending/future refunds are not posted."""
    charged=allocate_discount(payload['lines'],payload['discount_vnd'])
    shipping=integer(payload['shipping_vnd']);returned={k:0 for k in charged};fee=0;seen={}
    for refund in payload['refunds']:
        key=identifier(refund['id']);encoded=canonical(refund)
        if key in seen:
            if seen[key]!=encoded:raise ValueError('REFUND_ID_CONFLICT')
            continue
        seen[key]=encoded
        if refund['state'] not in ('PENDING','CONFIRMED'):raise ValueError('REFUND_STATE')
        if refund['state']!='CONFIRMED':continue
        at=integer(refund['confirmed_at'],2**53-1)
        if at>cutoff:continue
        allocation=refund['goods_by_line'];shipping_part=integer(refund['shipping_vnd'])
        if not isinstance(allocation,dict) or set(allocation)-set(charged):raise ValueError('REFUND_LINE')
        if sum(integer(v) for v in allocation.values())+shipping_part!=integer(refund['amount_vnd']):raise ValueError('REFUND_ALLOCATION')
        for line,amount in allocation.items():
            returned[line]+=amount
            if returned[line]>charged[line]:raise ValueError('REFUND_EXCEEDS_GOODS')
        fee+=shipping_part
        if fee>shipping:raise ValueError('REFUND_EXCEEDS_FEE')
    return sum(charged[k]-returned[k] for k in charged)

def cohort_rows(rows,owner,start,end,cutoff):
    if not 0<=start<end<=cutoff:raise ValueError('SOURCE_PERIOD')
    selected={}
    for row in rows:
        p=row['payload']
        integer(row['created_at'],2**53-1)
        if 'test' in p and type(p['test']) is not bool:raise ValueError('SOURCE_TEST_FLAG')
        if row['owner_id']!=owner or p.get('test') is True or not start<=row['created_at']<end:continue
        if p.get('schema')!='commerce-source/v2':raise ValueError('SOURCE_VERSION_REQUIRED')
        key=identifier(row['source_order_id']);value={'created_at':row['created_at'],'payload':p}
        if key in selected:
            if canonical(selected[key])!=canonical(value):raise ValueError('DUPLICATE_SOURCE_CONFLICT')
            continue
        selected[key]=value
    if len(selected)>MAX_COUNT:raise ValueError('SOURCE_LIMIT')
    return selected

def customer_snapshot(rows,owner,start,end,cutoff):
    if (start,end)!=loyalty_window(cutoff):raise ValueError('CUSTOMER_CALENDAR_WINDOW')
    selected=cohort_rows(rows,owner,start,end,cutoff);s=n=c=0
    for row in selected.values():
        p=row['payload'];created=row['created_at']
        times={k:p.get(k) for k in ('completed_at','paid_at','cancelled_at','handover_at')}
        for value in times.values():
            if value is not None and not created<=integer(value,2**53-1):raise ValueError('SOURCE_TIME')
        cancel,hand=times['cancelled_at'],times['handover_at']
        cancelled=cancel is not None and cancel<=cutoff and (hand is None or cancel<hand)
        c+=cancelled
        complete,paid=times['completed_at'],times['paid_at']
        if complete is None or paid is None or max(complete,paid)>cutoff:continue
        if cancelled:raise ValueError('SOURCE_STATE_CONFLICT')
        amount=remaining_goods(p,cutoff)
        if amount>0:n+=1;s+=amount
    integer(s)
    if n+c>len(selected):raise ValueError('SOURCE_COUNTS')
    manifest={'schema':'customer-cohort/v2','subject_id':owner,'period_start':start,'period_end':end,'cutoff_at':cutoff,'rules_id':'loyalty-rules/v2','order_ids_sorted':sorted(selected)}
    return {'values':{'spending':str(s),'completed':str(n),'cancelled':str(c),'total':str(len(selected))},'cohort_digest':tagged_digest('customer-cohort/v2',manifest),'manifest':manifest}

MANIFEST_KEYS={'schema','business_id','subject_binding','period_start','period_end','cutoff_at','cohort_digest','rules_id','source_namespace','order_ids_sorted'}
def handover_manifest(context,ids):
    if set(context)!=MANIFEST_KEYS-{'schema','order_ids_sorted'}:raise ValueError('MANIFEST_CONTEXT')
    identifier(context['business_id']);identifier(context['source_namespace']);field(context['subject_binding'])
    for key in ('period_start','period_end','cutoff_at'):integer(context[key],2**53-1)
    if not 0<=context['period_start']<context['period_end']<=context['cutoff_at']:raise ValueError('MANIFEST_PERIOD')
    if context['rules_id']!='ops-rules/v2' or not re.fullmatch('[0-9a-f]{64}',context['cohort_digest']):raise ValueError('MANIFEST_RULES')
    ids=[identifier(v) for v in ids]
    if len(ids)!=len(set(ids)):raise ValueError('MANIFEST_DUPLICATE')
    return {'schema':'handover-manifest/v2',**context,'order_ids_sorted':sorted(ids)}

def validate_manifest(value):
    if set(value)!=MANIFEST_KEYS or value['schema']!='handover-manifest/v2':raise ValueError('MANIFEST_VERSION')
    expected=handover_manifest({k:v for k,v in value.items() if k not in ('schema','order_ids_sorted')},value['order_ids_sorted'])
    if canonical(value)!=canonical(expected):raise ValueError('MANIFEST_ORDER')
    return tagged_digest('handover-reconciliation/v2',value)

def actual_handover_ids(rows,context):
    selected=cohort_rows(rows,context['business_id'],context['period_start'],context['period_end'],context['cutoff_at']);ids=[]
    for key,row in selected.items():
        p=row['payload'];hand=p.get('handover_at');cancel=p.get('cancelled_at')
        if p.get('source_namespace')!=context['source_namespace']:raise ValueError('HANDOVER_NAMESPACE')
        for stamp in (hand,cancel,p.get('delivered_at')):
            if stamp is not None and integer(stamp,2**53-1)<row['created_at']:raise ValueError('SOURCE_TIME')
        if hand is not None and hand==cancel:raise ValueError('SOURCE_EVENT_ORDER_AMBIGUOUS')
        if hand is None or hand>context['cutoff_at']:continue
        if p.get('handover_kind')!='ACTUAL' or not row['created_at']<=integer(hand,2**53-1):raise ValueError('ACTUAL_HANDOVER_REQUIRED')
        if cancel is not None and cancel<=hand:continue
        ids.append(key)
    return sorted(ids)

def business_cohort_digest(rows,context):
    selected=cohort_rows(rows,context['business_id'],context['period_start'],context['period_end'],context['cutoff_at'])
    value={k:context[k] for k in ('business_id','subject_binding','period_start','period_end','cutoff_at','rules_id','source_namespace')}
    value.update(schema='business-cohort/v2',order_ids_sorted=sorted(selected))
    return tagged_digest('business-cohort/v2',value)

def reconcile_handover(manifest,order_rows,logistics_rows):
    digest=validate_manifest(manifest);context={k:v for k,v in manifest.items() if k not in ('schema','order_ids_sorted')}
    wanted=manifest['order_ids_sorted']
    if business_cohort_digest(order_rows,context)!=manifest['cohort_digest']:raise ValueError('COHORT_DIGEST_MISMATCH')
    if actual_handover_ids(order_rows,context)!=wanted or actual_handover_ids(logistics_rows,context)!=wanted:raise ValueError('HANDOVER_SET_MISMATCH')
    return digest

def business_snapshot(manifest,order_rows,logistics_rows):
    reconciliation_digest=reconcile_handover(manifest,order_rows,logistics_rows)
    selected=cohort_rows(order_rows,manifest['business_id'],manifest['period_start'],manifest['period_end'],manifest['cutoff_at'])
    c=0
    for row in selected.values():
        p=row['payload'];cancel=p.get('cancelled_at');hand=p.get('handover_at')
        c+=bool(cancel is not None and cancel<=manifest['cutoff_at'] and (hand is None or cancel<hand))
    logistic=cohort_rows(logistics_rows,manifest['business_id'],manifest['period_start'],manifest['period_end'],manifest['cutoff_at']);d=0
    for key in manifest['order_ids_sorted']:
        p=logistic[key]['payload'];delivered=p.get('delivered_at');cancel=p.get('cancelled_at')
        d+=bool(delivered is not None and p['handover_at']<=delivered<=manifest['cutoff_at'] and not(cancel is not None and p['handover_at']<=cancel<=manifest['cutoff_at']))
    t=len(selected);h=len(manifest['order_ids_sorted'])
    if not 0<=d<=h<=t<=MAX_COUNT or c+h>t:raise ValueError('SOURCE_COUNTS')
    return {'order_values':{'t':str(t),'c':str(c),'h_o':str(h)},'logistics_values':{'h':str(h),'d':str(d)},'reconciliation_digest':reconciliation_digest}
