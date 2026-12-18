"""Pure source-rule checks using synthetic inputs, without DB access."""
import sys,copy,json,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apps.api.app.data_rules import loyalty_window,last_closed_period,ZONE
from apps.api.app.data_rules_v2 import customer_snapshot
cutoff=int(datetime.datetime(2026,11,10,8,0,tzinfo=ZONE).timestamp());start,end=loyalty_window(cutoff)
base={'source_order_id':'audit-order','owner_id':'audit-holder','created_at':start,'payload':{'schema':'commerce-source/v2','test':False,'lines':[{'id':'line','unit_price':600000,'quantity':1}],'discount_vnd':0,'shipping_vnd':30000,'refunds':[],'paid_at':start+1,'completed_at':cutoff,'handover_at':start+2,'cancelled_at':None}}
records=[]
def check(name,row,expected):
    actual=customer_snapshot([row],'audit-holder',start,end,cutoff)['values'];ok=actual==expected
    records.append({'case':name,'expected':expected,'actual':actual,'passed':ok});assert ok,name
def values(s='600000',n='1',c='0',t='1'):return {'spending':s,'completed':n,'cancelled':c,'total':t}
check('created-at-start-and-completed-at-cutoff-included',base,values())
r=copy.deepcopy(base);r['created_at']=start-1;check('created-before-start-excluded',r,values('0','0','0','0'))
r=copy.deepcopy(base);r['created_at']=cutoff;check('created-at-cutoff-excluded',r,values('0','0','0','0'))
r=copy.deepcopy(base);r['payload']['completed_at']=cutoff+1;check('completion-after-cutoff-not-counted',r,values('0','0'))
for delta,amount in [(0,'400000'),(1,'600000')]:
    r=copy.deepcopy(base);r['payload']['refunds']=[{'id':'audit-refund','amount_vnd':200000,'goods_by_line':{'line':200000},'shipping_vnd':0,'state':'CONFIRMED','confirmed_at':cutoff+delta}]
    check('refund-cutoff-plus-'+str(delta),r,values(amount))
leap=int(datetime.datetime(2024,2,29,12,tzinfo=ZONE).timestamp());a,b=loyalty_window(leap);expected=int(datetime.datetime(2023,2,28,12,tzinfo=ZONE).timestamp());records.append({'case':'leap-day-calendar-clamp','passed':a==expected,'expected':expected,'actual':a});assert a==expected
at=int(datetime.datetime(2026,11,15,0,tzinfo=ZONE).timestamp());before=last_closed_period(at-1);exact=last_closed_period(at)
records.append({'case':'business-14-day-boundary','passed':before[1]<exact[1] and exact[2]==at,'before':before,'at':exact});assert before[1]<exact[1] and exact[2]==at
Path('.local/recheck-20261110/time-boundaries.json').write_text(json.dumps(records,indent=2),encoding='utf-8');print(str(len(records))+' time-boundary controls PASS')
