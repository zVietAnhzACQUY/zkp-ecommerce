"""Synthetic source recipes, in integer VND / whole orders. No eligibility writes."""
LOYALTY = [
 dict(id='l-pass', n=10, price=600000, total=10, cancelled=0, expected=True),
 dict(id='l-s-exact', n=10, price=500000, total=10, cancelled=0, expected=True),
 dict(id='l-s-below', n=10, price=500000, first_delta=-1, total=10, cancelled=0, expected=False),
 dict(id='l-s-above', n=10, price=500000, first_delta=1, total=10, cancelled=0, expected=True),
 dict(id='l-n-below', n=9, price=600000, total=9, cancelled=0, expected=False),
 dict(id='l-n-above', n=11, price=500000, total=11, cancelled=0, expected=True),
 dict(id='l-c-exact', n=10, price=600000, total=20, cancelled=1, expected=True),
 dict(id='l-c-above', n=10, price=600000, total=19, cancelled=1, expected=False),
 dict(id='l-c-below', n=10, price=600000, total=21, cancelled=1, expected=True),
 dict(id='l-empty', n=0, price=600000, total=0, cancelled=0, expected=False),
 dict(id='l-refund-part', n=10, price=600000, total=10, cancelled=0, refund=1, expected=True),
 dict(id='l-refund-part-below', n=10, price=500000, total=10, cancelled=0, refund=1, expected=False),
 dict(id='l-refund-full', n=10, price=600000, total=10, cancelled=0, refund=600000, expected=False),
 dict(id='l-refund-fee', n=10, price=600000, total=10, cancelled=0, fee_refund=30000, expected=True),
]
BUSINESS = [
 dict(id='b-pass', t=200, c=2, h=100, d=96, expected=True),
 dict(id='b-d-exact', t=200, c=2, h=100, d=95, expected=True),
 dict(id='b-d-below', t=200, c=2, h=100, d=94, expected=False),
 dict(id='b-d-above', t=200, c=2, h=100, d=96, expected=True),
 dict(id='b-c-exact', t=200, c=6, h=100, d=95, expected=True),
 dict(id='b-c-above', t=200, c=7, h=100, d=95, expected=False),
 dict(id='b-c-below', t=200, c=5, h=100, d=95, expected=True),
 dict(id='b-min-exact', t=100, c=0, h=100, d=95, expected=True),
 dict(id='b-t-above', t=101, c=0, h=100, d=95, expected=True),
 dict(id='b-t-below', t=99, c=0, h=99, d=95, expected=False),
 dict(id='b-h-below', t=200, c=0, h=99, d=95, expected=False),
 dict(id='b-h-above', t=200, c=0, h=101, d=96, expected=True),
 dict(id='b-empty', t=0, c=0, h=0, d=0, expected=False),
 dict(id='b-no-handover', t=200, c=0, h=0, d=0, expected=False),
 dict(id='b-set-mismatch', t=200, c=2, h=100, d=95, mismatch=True, expected=False),
]

def loyalty_values(case):
    spending=case['n']*case['price']+case.get('first_delta',0)-case.get('refund',0)
    completed=case['n']-(1 if case.get('refund')==case['price'] else 0)
    return dict(spending=str(spending),completed=str(completed),cancelled=str(case['cancelled']),total=str(case['total']))

def qualifies(scenario,v):
    if scenario=='loyalty':
        s,n,c,t=(int(v[k]) for k in ('spending','completed','cancelled','total'))
        return s>=5000000 and n>=10 and t>0 and n+c<=t and 10000*c<=500*t
    t,c,h,d=(int(v[k]) for k in ('t','c','h','d'))
    return t>=100 and h>=100 and c+h<=t and d<=h and 10000*d>=9500*h and 10000*c<=300*t
