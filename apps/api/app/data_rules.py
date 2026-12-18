from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import calendar
from .protocol import digest

ZONE=ZoneInfo('Asia/Ho_Chi_Minh')
def loyalty_window(cutoff):
    end=datetime.fromtimestamp(cutoff,ZONE)
    start=end.replace(year=end.year-1,day=min(end.day,calendar.monthrange(end.year-1,end.month)[1]))
    return int(start.timestamp()),cutoff
def last_closed_period(now):
    dt=datetime.fromtimestamp(now,ZONE)
    end=dt.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    if now < int(end.timestamp())+14*86400:
        end=(end-timedelta(days=1)).replace(day=1)
    start=(end-timedelta(days=1)).replace(day=1)
    return int(start.timestamp()),int(end.timestamp()),int(end.timestamp())+14*86400
def spending(rows,start,end,cutoff):
    total=0
    for row in rows:
        p=row['payload']
        if not start<=row['created_at']<end or p.get('test') or p.get('status')!='completed':continue
        refunds=sum(r['amount'] for r in p.get('refunds',[]) if r['at']<=cutoff)
        amount=p['goods_vnd']
        if not 0<=refunds<=amount<=100000000000000:raise ValueError('INVALID_SOURCE_AMOUNT')
        total+=amount-refunds
    if total>100000000000000:raise ValueError('SOURCE_LIMIT')
    return total
def cohort(rows,business,start,end,cutoff):
    valid=[r for r in rows if start<=r['created_at']<end and not r['payload'].get('test')]
    manifest={'schema':'cohort/v1','business_id':business,'period_start':start,'period_end':end,'cutoff_at':cutoff,'rules_id':'ops-rules/v1','order_ids_sorted':sorted(r['source_order_id'] for r in valid)}
    cancelled=0
    for row in valid:
        p=row['payload']; cancel=p.get('cancelled_at'); hand=p.get('handover_at')
        cancelled+=bool(cancel and cancel<=cutoff and (not hand or cancel<hand))
    return manifest,len(valid),cancelled,digest(manifest)
def logistics_counts(manifest,rows):
    by_id={r['source_order_id']:r['payload'] for r in rows}
    h=d=0;cutoff=manifest['cutoff_at']
    for oid in manifest['order_ids_sorted']:
        if oid not in by_id:raise ValueError('COHORT_RECONCILIATION_FAILED')
        p=by_id[oid];hand=p.get('handover_at');delivery=p.get('delivered_at');cancel=p.get('cancelled_at')
        if hand and hand<=cutoff:
            h+=1;d+=bool(delivery and hand<=delivery<=cutoff and not(cancel and hand<=cancel<=cutoff))
    return h,d
