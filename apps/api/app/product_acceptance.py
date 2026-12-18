"""Business effects attached to an immutable ZKP operation, inside its DB transaction."""
from sqlalchemy import select,update
from .commerce_db import quotes,offers,cases
from .auth import now
from .verification import Rejected

def lock_context(conn,req):
    q=conn.execute(select(quotes).where(quotes.c.operation_id==req['operation_id']).with_for_update()).mappings().first()
    if q:
        if q['holder_id']!=req['holder_id'] or q['request_id']!=req['id'] or q['state']!='OPEN':raise Rejected('CHECKOUT_CHANGED')
        if q['expires_at']<=now():raise Rejected('CHECKOUT_EXPIRED')
        o=conn.execute(select(offers).where(offers.c.id==q['offer']['id']).with_for_update()).mappings().first()
        if not o or not o['active'] or o['version']!=q['offer']['version'] or not o['starts_at']<=now()<o['ends_at']:raise Rejected('OFFER_CHANGED')
        offer_policy='loyalty-combined-5m-10-5-v2' if req['body']['policy_version']==2 and o['policy_id'] in ('gold','platinum') else o['policy_id']
        if offer_policy!=req['body']['policy_id'] or o['store_id']!=req['verifier_id']:raise Rejected('CONTEXT_MISMATCH')
        return ('quote',dict(q))
    c=conn.execute(select(cases).where(cases.c.request_id==req['id']).with_for_update()).mappings().first()
    if c:
        if c['holder_id']!=req['holder_id'] or c['partner_id']!=req['verifier_id'] or c['state']!='REQUESTED':raise Rejected('CASE_CHANGED')
        return ('case',dict(c))
    return None
def apply_context(conn,context,result_id):
    if context is None:return
    kind,row=context
    if kind=='quote':conn.execute(update(quotes).where(quotes.c.id==row['id']).values(state='VERIFIED',discount=row['offer']['calculated_discount']))
    else:conn.execute(update(cases).where(cases.c.id==row['id']).values(state='VERIFIED',result_id=result_id))
