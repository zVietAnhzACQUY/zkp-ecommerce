from . import runtime_v2 as v2
from typing import Literal
import secrets,unicodedata
from fastapi import APIRouter,Depends,HTTPException,Header,Query
from pydantic import Field,field_validator
from sqlalchemy import select,update,delete,func,or_
from sqlalchemy.dialects.postgresql import insert
from .db import engine,users,bindings,orders as source_orders,imports,issuances,attestations,keys,policies,operations,requests,results
from .commerce_db import stores,categories,products,carts,cart_items,addresses,shop_orders,order_lines,order_events,refunds,offers,quotes
from .auth import principal,require,uid,now,log,token_hash
from .schemas import Strict
from .protocol import digest,hf
from .app_boundaries import app_id,verifier_app,audience
from .data_rules import loyalty_window,spending
from .inventory import movement

router=APIRouter(prefix='/api/commerce')
class CartItemIn(Strict):
    product_id:str=Field(max_length=64)
    quantity:int=Field(ge=0,le=99)
class AddressIn(Strict):
    province_code:str|None=None
    ward_code:str|None=None
    dataset_version:str|None=None
    is_default:bool=False
    recipient:str=Field(min_length=2,max_length=80)
    phone:str=Field(pattern=r'^(0[0-9]{9}|\+84[0-9]{9})$')
    street:str=Field(min_length=5,max_length=200)
    ward:str=Field(min_length=2,max_length=100)
    city:str=Field(min_length=2,max_length=100)
    @field_validator('recipient','street','ward','city')
    @classmethod
    def text(cls,v):
        v=v.strip()
        if not v or any(ord(c)<32 for c in v):raise ValueError('INVALID_ADDRESS')
        return v
class QuoteIn(Strict):
    payment_method:Literal['COD','BANK_SIM','EWALLET_SIM']='COD'
    address_id:str=Field(max_length=64)
    offer_id:str|None=None
class PlaceIn(Strict):quote_id:str=Field(max_length=64)
class TransitionIn(Strict):state:Literal['CONFIRMED','SHIPPED','DELIVERED','COMPLETED','CANCELLED']
class RefundIn(Strict):
    amount:int=Field(gt=0,le=100000000000000)
    restock:bool=False
    reason:str=Field(min_length=5,max_length=200)
class CategoryIn(Strict):name:str=Field(min_length=2,max_length=80)
class ProductIn(Strict):
    expected_stock:int|None=None
    expected_version:int|None=None
    category_id:str=Field(max_length=64)
    name:str=Field(min_length=3,max_length=120)
    description:str=Field(min_length=10,max_length=3000)
    image:str=Field(pattern=r'^/products/[a-z0-9-]+\.svg$')
    price:int=Field(gt=0,le=1000000000000)
    stock:int=Field(ge=0,le=1000000)
    active:bool=True
    featured:bool=False
class OfferIn(Strict):
    title:str=Field(min_length=4,max_length=120)
    policy_id:Literal['gold','platinum']
    percent:int=Field(ge=1,le=50)
    min_order:int=Field(ge=0,le=1000000000000)
    max_discount:int=Field(gt=0,le=1000000000000)
    category_id:str|None=None
    starts_at:int=Field(ge=0)
    ends_at:int=Field(gt=0)
    active:bool=True

def store(conn,slug):
    if app_id() in ('abc-shop','abc-business') and slug!='eshop':raise HTTPException(403,'APP_FORBIDDEN')
    if app_id()=='partner-store' and slug!='partner':raise HTTPException(403,'APP_FORBIDDEN')
    row=conn.execute(select(stores).where(stores.c.slug==slug)).mappings().first()
    if not row:raise HTTPException(404,'STORE_NOT_FOUND')
    return row
def manager(p):require(p,'ESHOP_ISSUER','PARTNER_STORE')
def cart(conn,p,sid,lock=False):
    require(p,'CUSTOMER')
    conn.execute(insert(carts).values(id=uid(),user_id=p['id'],store_id=sid,revision=1).on_conflict_do_nothing(index_elements=['user_id','store_id']))
    q=select(carts).where(carts.c.user_id==p['id'],carts.c.store_id==sid)
    return conn.execute(q.with_for_update() if lock else q).mappings().one()
def cart_lines(conn,cart_id,lock=False):
    rows=list(conn.execute(select(cart_items.c.product_id,cart_items.c.quantity).where(cart_items.c.cart_id==cart_id).order_by(cart_items.c.product_id)).mappings())
    ids=[r['product_id'] for r in rows]
    q=select(products).where(products.c.id.in_(ids)).order_by(products.c.id)
    prods={p['id']:p for p in conn.execute(q.with_for_update() if lock else q).mappings()}
    return [{**dict(prods[r['product_id']]),'product_id':r['product_id'],'quantity':r['quantity'],'line_total':r['quantity']*prods[r['product_id']]['price']} for r in rows]
def cart_hash(lines):return digest([{'product_id':r['product_id'],'quantity':r['quantity'],'price':r['price'],'version':r['version']} for r in lines])
def revoke_loyalty(conn,holder_id,p,protocol_version=None):
    ids=list(conn.execute(select(issuances.c.attestation_id).where(issuances.c.holder_id==holder_id,issuances.c.issuer_id=='eshop',issuances.c.attestation_id!=None,*([issuances.c.protocol_version==protocol_version] if protocol_version else []))).scalars())
    for aid in sorted(ids):
        conn.execute(select(attestations.c.id).where(attestations.c.id==aid).with_for_update())
        conn.execute(update(attestations).where(attestations.c.id==aid,attestations.c.state=='ACTIVE').values(state='SUPERSEDED'))
    log(conn,p,'LOYALTY_SOURCE_CHANGED',holder_id)
def sync_source(conn,order,p):
    if order['store_id']!='eshop':return
    # The same holder lock is used by issuance and binding replacement.
    conn.execute(select(users.c.id).where(users.c.id==order['user_id']).with_for_update())
    oid=order['source_id'] or order['id'];batch='commerce-runtime-v1'
    conn.execute(insert(imports).values(id=batch,issuer_id='eshop',actor_id=p['id'],file_digest=digest({'source':'commerce-runtime/v1'}),state='VALIDATED',created_at=now()).on_conflict_do_nothing())
    rs=list(conn.execute(select(refunds.c.amount,refunds.c.at).where(refunds.c.order_id==order['id'])).mappings())
    payload={'test':False,'status':'completed','goods_vnd':order['subtotal']-order['discount'],'shipping_vnd':order['shipping'],'refunds':[dict(r) for r in rs],'origin':order['origin']}
    conn.execute(insert(source_orders).values(id=uid(),issuer_id='eshop',owner_id=order['user_id'],source_order_id=oid,batch_id=batch,created_at=order['created_at'],payload=payload).on_conflict_do_update(index_elements=['issuer_id','source_order_id'],set_={'payload':payload,'batch_id':batch}))
    conn.execute(update(shop_orders).where(shop_orders.c.id==order['id']).values(source_id=oid))
    revoke_loyalty(conn,order['user_id'],p)
def make_request(conn,holder,verifier_id,policy_id,period=None):
    policy_id=v2.policy_alias(conn,policy_id)
    policy=conn.execute(select(policies).where(policies.c.id==policy_id,policies.c.enabled==True)).mappings().first()
    if not policy:raise HTTPException(409,'POLICY_UNAVAILABLE')
    opid=uid();rid=uid();at=now();scenario=policy['scenario']
    R={'request_id':rid,'nonce':secrets.token_urlsafe(32),'verifier_id':verifier_id,'audience':audience(verifier_app(scenario)),'scenario':scenario,'circuit_id':v2.CIRCUITS[scenario] if policy['version']==2 else ('loyalty_threshold_v1' if scenario=='loyalty' else 'business_operations_v1'),'policy_id':policy_id,'policy_version':policy['version'],'policy_parameters':policy['parameters'],'expected_period':period,'expected_business_id':holder.get('business_id') if scenario=='business' else None,'operation_id':opid,'session_binding':None,'created_at':at,'expires_at':at+300}
    conn.execute(operations.insert().values(id=opid,verifier_id=verifier_id,holder_id=holder['id'],scenario=scenario,created_at=at))
    conn.execute(requests.insert().values(id=rid,operation_id=opid,holder_id=holder['id'],verifier_id=verifier_id,body=R,state='DRAFT',expires_at=at+300,verifier_app=verifier_app(scenario)))
    return opid,rid
def evidence_current(conn,request_id):
    result=conn.execute(select(results).where(results.c.request_id==request_id,results.c.outcome=='VERIFIED')).mappings().first()
    if not result:raise HTTPException(409,'EVIDENCE_REQUIRED')
    request=conn.execute(select(requests).where(requests.c.id==request_id)).mappings().one()
    from .circuit_registry import circuit_available
    if not circuit_available(conn,request['body']['circuit_id']):raise HTTPException(409,'CIRCUIT_UNAVAILABLE')
    policy=conn.execute(select(policies).where(policies.c.id==request['body']['policy_id']).with_for_update()).mappings().first()
    if not policy or not policy['enabled'] or policy['version']!=request['body']['policy_version'] or policy['parameters']!=request['body']['policy_parameters']:raise HTTPException(409,'POLICY_UNAVAILABLE')
    signed=result['presentation']['attestations']
    for kid in sorted({b['envelope']['metadata']['key_id'] for b in signed}):
        k=conn.execute(select(keys).where(keys.c.id==kid).with_for_update()).mappings().first()
        if not k or k['state']=='COMPROMISED':raise HTTPException(409,'EVIDENCE_NO_LONGER_VALID')
    for aid in sorted(b['envelope']['metadata']['attestation_id'] for b in signed):
        a=conn.execute(select(attestations).where(attestations.c.id==aid).with_for_update()).mappings().first()
        if not a or a['state']!='ACTIVE' or a['envelope']['metadata']['expires_at']<=now():raise HTTPException(409,'EVIDENCE_NO_LONGER_VALID')
    return result

@router.get('/stores/{slug}')
def storefront(slug:str):
    with engine.connect() as conn:
        s=store(conn,slug);cats=list(conn.execute(select(categories).where(categories.c.store_id==s['id']).order_by(categories.c.name)).mappings())
        return {**dict(s),'categories':[dict(c) for c in cats]}
@router.get('/stores/{slug}/products')
def catalog(slug:str,q:str=Query('',max_length=100),category:str|None=None,sort:Literal['featured','price_asc','price_desc','name']='name',in_stock:bool=False):
    with engine.connect() as conn:
        s=store(conn,slug);query=select(products).where(products.c.store_id==s['id'],products.c.active==True,products.c.data_origin.is_distinct_from('TEST'))
        if category:query=query.where(products.c.category_id==category)
        if in_stock:query=query.where(products.c.stock>0)
        order={'featured':[products.c.name],'price_asc':[products.c.price,products.c.name],'price_desc':[products.c.price.desc(),products.c.name],'name':[products.c.name]}[sort]
        rows=conn.execute(query.order_by(*order)).mappings()
        def fold(value):
            normalized=unicodedata.normalize('NFD',' '.join(value.lower().replace('đ','d').split()))
            return ''.join(char for char in normalized if not unicodedata.combining(char))
        keyword=fold(q)
        return [dict(row) for row in rows if keyword in fold(row['name'])][:200]
@router.get('/stores/{slug}/products/{id}')
def product(slug:str,id:str):
    with engine.connect() as conn:
        s=store(conn,slug);r=conn.execute(select(products).where(products.c.id==id,products.c.store_id==s['id'],products.c.active==True,products.c.data_origin.is_distinct_from('TEST'))).mappings().first()
        if not r:raise HTTPException(404,'PRODUCT_NOT_FOUND')
        return dict(r)
@router.get('/stores/{slug}/offers')
def offer_list(slug:str):
    with engine.connect() as conn:
        s=store(conn,slug)
        rows=[]
        for o in conn.execute(select(offers).where(offers.c.store_id==s['id'],offers.c.active==True,offers.c.starts_at<=now(),offers.c.ends_at>now())).mappings():
            policy=conn.execute(select(policies).where(policies.c.id==v2.policy_alias(conn,o['policy_id']),policies.c.enabled==True)).mappings().first()
            rows.append({**dict(o),'repeat_rule':'Mỗi đơn một lần; không cộng dồn','scope':'Toàn cửa hàng' if o['category_id'] is None else o['category_id'],'eligibility':{'version':policy['version'],'parameters':policy['parameters']} if policy else None})
        return rows
@router.get('/stores/{slug}/cart')
def get_cart(slug:str,p=Depends(principal)):
    with engine.begin() as conn:
        c=cart(conn,p,store(conn,slug)['id']);lines=cart_lines(conn,c['id'])
        subtotal=sum(r['line_total'] for r in lines)
        return {**dict(c),'lines':lines,'subtotal':subtotal,'subtotal_exact':str(subtotal),'over_limit':subtotal>100000000000000,'shipping':30000 if lines else 0}
@router.put('/stores/{slug}/cart')
def put_cart(slug:str,body:CartItemIn,p=Depends(principal)):
    with engine.begin() as conn:
        sid=store(conn,slug)['id'];c=cart(conn,p,sid,True)
        product=conn.execute(select(products).where(products.c.id==body.product_id,products.c.store_id==sid,products.c.active==True,products.c.data_origin.is_distinct_from('TEST'))).mappings().first()
        if not product:raise HTTPException(404,'PRODUCT_NOT_FOUND')
        if body.quantity>product['stock']:raise HTTPException(409,'INSUFFICIENT_STOCK')
        old=conn.execute(select(cart_items.c.quantity).where(cart_items.c.cart_id==c['id'],cart_items.c.product_id==body.product_id)).scalar_one_or_none()
        if old==body.quantity or (old is None and body.quantity==0):return {'revision':c['revision']}
        if body.quantity==0:conn.execute(delete(cart_items).where(cart_items.c.cart_id==c['id'],cart_items.c.product_id==body.product_id))
        else:conn.execute(insert(cart_items).values(cart_id=c['id'],product_id=body.product_id,quantity=body.quantity).on_conflict_do_update(index_elements=['cart_id','product_id'],set_={'quantity':body.quantity}))
        if sum(r['line_total'] for r in cart_lines(conn,c['id']))>100000000000000:raise HTTPException(422,'CART_VALUE_LIMIT')
        conn.execute(update(carts).where(carts.c.id==c['id']).values(revision=c['revision']+1))
        conn.execute(update(quotes).where(quotes.c.cart_id==c['id'],quotes.c.state.in_(['READY','OPEN','VERIFIED'])).values(state='STALE'))
    return {'revision':c['revision']+1}
@router.get('/addresses')
def address_list(p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(addresses).where(addresses.c.user_id==p['id']).order_by(addresses.c.is_default.desc(),addresses.c.id)).mappings()]
@router.post('/addresses')
def address_create(body:AddressIn,p=Depends(principal)):
    require(p,'CUSTOMER');id=uid()
    from .address_dataset import validate_address
    values=validate_address(body) if app_id()!='legacy' else body.model_dump()
    with engine.begin() as conn:
        conn.execute(select(users.c.id).where(users.c.id==p['id']).with_for_update())
        if body.is_default:conn.execute(update(addresses).where(addresses.c.user_id==p['id']).values(is_default=False))
        conn.execute(addresses.insert().values(id=id,user_id=p['id'],**values))
    return {'id':id}
@router.delete('/addresses/{id}')
def address_delete(id:str,p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.begin() as conn:
        n=conn.execute(delete(addresses).where(addresses.c.id==id,addresses.c.user_id==p['id'])).rowcount
        if not n:raise HTTPException(404,'NOT_FOUND')
    return {'deleted':True}
@router.post('/stores/{slug}/quotes')
def quote_create(slug:str,body:QuoteIn,p=Depends(principal)):
    with engine.begin() as conn:
        sid=store(conn,slug)['id'];c=cart(conn,p,sid,True);lines=cart_lines(conn,c['id'],True)
        if not lines:raise HTTPException(409,'EMPTY_CART')
        if any(not r['active'] or r.get('data_origin')=='TEST' or r['quantity']>r['stock'] for r in lines):raise HTTPException(409,'INSUFFICIENT_STOCK')
        address=conn.execute(select(addresses).where(addresses.c.id==body.address_id,addresses.c.user_id==p['id'])).mappings().first()
        if not address:raise HTTPException(404,'ADDRESS_NOT_FOUND')
        subtotal=sum(r['line_total'] for r in lines);offer=None;opid=rid=None
        if subtotal>100000000000000:raise HTTPException(422,'CART_VALUE_LIMIT')
        if body.offer_id:
            offer=conn.execute(select(offers).where(offers.c.id==body.offer_id,offers.c.store_id==sid,offers.c.active==True,offers.c.starts_at<=now(),offers.c.ends_at>now())).mappings().first()
            if not offer:raise HTTPException(409,'OFFER_UNAVAILABLE')
            if subtotal<offer['min_order']:raise HTTPException(409,'OFFER_MINIMUM_NOT_MET')
            eligible=sum(r['line_total'] for r in lines if offer['category_id'] is None or r['category_id']==offer['category_id'])
            if eligible==0:raise HTTPException(409,'OFFER_SCOPE_NOT_MET')
            offer={**dict(offer),'eligible_subtotal':eligible,'calculated_discount':min(eligible*offer['percent']//100,offer['max_discount'])}
            opid,rid=make_request(conn,p,sid,offer['policy_id'])
        id=uid();at=now()
        conn.execute(quotes.insert().values(id=id,cart_id=c['id'],holder_id=p['id'],store_id=sid,revision=c['revision'],fingerprint=cart_hash(lines),address={k:address[k] for k in ['recipient','phone','street','ward','city']},payment_method=body.payment_method,lines=[{'product_id':r['product_id'],'name':r['name'],'image':r['image'],'quantity':r['quantity'],'unit_price':r['price']} for r in lines],subtotal=subtotal,shipping=30000,discount=0,offer=offer,operation_id=opid,request_id=rid,state='OPEN' if rid else 'READY',expires_at=at+600,created_at=at))
        log(conn,p,'CREATE_CHECKOUT',id)
    return {'id':id,'request_id':rid}
@router.get('/quotes/{id}')
def quote_get(id:str,p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.connect() as conn:
        r=conn.execute(select(quotes).where(quotes.c.id==id,quotes.c.holder_id==p['id'])).mappings().first()
        if not r:raise HTTPException(404,'NOT_FOUND')
        if app_id()!='legacy' and r['store_id']!=('store' if app_id()=='partner-store' else 'eshop'):raise HTTPException(404,'NOT_FOUND')
        deadline=conn.execute(select(requests.c.expires_at).where(requests.c.id==r['request_id'])).scalar_one_or_none() if r['request_id'] else None
        placed=conn.execute(select(shop_orders.c.id).where(shop_orders.c.quote_id==id,shop_orders.c.user_id==p['id'])).scalar_one_or_none()
        return {**dict(r),'total':r['subtotal']+r['shipping']-r['discount'],'verification_expires_at':deadline,'placed_order_id':placed}
@router.post('/orders')
def place(body:PlaceIn,p=Depends(principal),idempotency_key:str=Header(min_length=8,max_length=100)):
    require(p,'CUSTOMER')
    with engine.begin() as conn:
        q=conn.execute(select(quotes).where(quotes.c.id==body.quote_id,quotes.c.holder_id==p['id'])).mappings().first()
        if not q:raise HTTPException(404,'NOT_FOUND')
        if app_id()!='legacy' and q['store_id']!=('store' if app_id()=='partner-store' else 'eshop'):raise HTTPException(404,'NOT_FOUND')
        c=conn.execute(select(carts).where(carts.c.id==q['cart_id'],carts.c.user_id==p['id']).with_for_update()).mappings().one()
        prior=conn.execute(select(shop_orders).where(shop_orders.c.user_id==p['id'],or_(shop_orders.c.quote_id==q['id'],shop_orders.c.idempotency_key==idempotency_key))).mappings().first()
        if prior:
            if prior['quote_id']!=q['id']:raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return {'id':prior['id'],'replayed':True}
        lines=cart_lines(conn,c['id'],True)
        q=conn.execute(select(quotes).where(quotes.c.id==q['id']).with_for_update()).mappings().one()
        if q['expires_at']<=now():raise HTTPException(409,'CHECKOUT_EXPIRED')
        if q['state'] not in ('READY','VERIFIED') or q['revision']!=c['revision'] or q['fingerprint']!=cart_hash(lines):raise HTTPException(409,'CHECKOUT_CHANGED')
        if any(not r['active'] or r.get('data_origin')=='TEST' or r['quantity']>r['stock'] for r in lines):raise HTTPException(409,'INSUFFICIENT_STOCK')
        if q['offer']:
            o=conn.execute(select(offers).where(offers.c.id==q['offer']['id']).with_for_update()).mappings().first()
            if not o or not o['active'] or o['version']!=q['offer']['version'] or not o['starts_at']<=now()<o['ends_at']:raise HTTPException(409,'OFFER_CHANGED')
            evidence_current(conn,q['request_id'])
        id=uid();at=now();subtotal=sum(r['line_total'] for r in lines)
        conn.execute(shop_orders.insert().values(id=id,store_id=q['store_id'],user_id=p['id'],quote_id=q['id'],idempotency_key=idempotency_key,state='PENDING',payment_method=q['payment_method'],payment_state='UNPAID',address=q['address'],subtotal=subtotal,shipping=q['shipping'],discount=q['discount'],total=subtotal+q['shipping']-q['discount'],refunded=0,restocked=False,origin='UI',created_at=at,updated_at=at))
        from .payments import attempt
        attempt(conn,{'id':id,'store_id':q['store_id'],'payment_method':q['payment_method'],'total':subtotal+q['shipping']-q['discount']})
        for r in lines:
            conn.execute(update(products).where(products.c.id==r['product_id']).values(stock=products.c.stock-r['quantity']))
            movement(conn,p,r['product_id'],q['store_id'],-r['quantity'],'ORDER_RESERVATION',id)
            conn.execute(order_lines.insert().values(id=uid(),order_id=id,product_id=r['product_id'],name=r['name'],image=r['image'],quantity=r['quantity'],unit_price=r['price']))
        conn.execute(order_events.insert().values(id=uid(),order_id=id,actor_id=p['id'],state='PENDING',note='Đặt hàng '+{'COD':'COD','BANK_SIM':'chuyển khoản','EWALLET_SIM':'ví thanh toán'}[q['payment_method']]+' mô phỏng, đã giữ tồn kho.',at=at))
        conn.execute(update(quotes).where(quotes.c.id==q['id']).values(state='ORDERED'))
        conn.execute(update(quotes).where(quotes.c.cart_id==c['id'],quotes.c.id!=q['id'],quotes.c.state.in_(['OPEN','READY','VERIFIED'])).values(state='STALE'))
        from .synchronization import enqueue
        enqueue(conn,id,'ORDER_CREATED')
        if q['store_id']=='eshop':revoke_loyalty(conn,p['id'],p,2)
        conn.execute(delete(cart_items).where(cart_items.c.cart_id==c['id']));conn.execute(update(carts).where(carts.c.id==c['id']).values(revision=c['revision']+1));log(conn,p,'PLACE_COD',id)
    return {'id':id,'replayed':False}
def order_scope(p):
    if p['role']=='CUSTOMER':
        cond=shop_orders.c.user_id==p['id']
        if app_id()!='legacy':cond=cond & (shop_orders.c.store_id==('store' if app_id()=='partner-store' else 'eshop'))
        return cond
    manager(p);return shop_orders.c.store_id==p['org']
@router.get('/orders')
def order_list(p=Depends(principal)):
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(shop_orders).where(order_scope(p),shop_orders.c.origin!='TEST').order_by(shop_orders.c.created_at.desc()).limit(200)).mappings()]
@router.get('/orders/{id}')
def order_detail(id:str,p=Depends(principal)):
    with engine.connect() as conn:
        r=conn.execute(select(shop_orders).where(shop_orders.c.id==id,order_scope(p))).mappings().first()
        if not r:raise HTTPException(404,'NOT_FOUND')
        return {**dict(r),'shipping_refunded':int(conn.execute(select(func.coalesce(func.sum(v2.fee_refunds.c.amount),0)).where(v2.fee_refunds.c.order_id==id)).scalar_one()),'lines':[dict(x) for x in conn.execute(select(order_lines).where(order_lines.c.order_id==id)).mappings()],'events':[dict(x) for x in conn.execute(select(order_events).where(order_events.c.order_id==id).order_by(order_events.c.at,order_events.c.id)).mappings()],'refunds':[dict(x) for x in conn.execute(select(refunds).where(refunds.c.order_id==id)).mappings()]}
@router.post('/orders/{id}/state')
def transition(id:str,body:TransitionIn,p=Depends(principal)):
    with engine.begin() as conn:
        o=conn.execute(select(shop_orders).where(shop_orders.c.id==id,order_scope(p)).with_for_update()).mappings().first()
        if not o:raise HTTPException(404,'NOT_FOUND')
        if p['role']=='CUSTOMER' and body.state!='CANCELLED':raise HTTPException(403,'STAFF_ONLY_TRANSITION')
        transitions={'PENDING':['CONFIRMED','CANCELLED'],'CONFIRMED':['SHIPPED','CANCELLED'],'SHIPPED':['DELIVERED'],'DELIVERED':['COMPLETED']}
        if body.state==o['state']:return {'state':o['state']}
        if body.state not in transitions.get(o['state'],[]):raise HTTPException(409,'INVALID_ORDER_TRANSITION')
        if body.state=='COMPLETED' and o['payment_state']!='PAID':
            if app_id()!='legacy':raise HTTPException(409,'PAYMENT_REQUIRED')
            # Legacy staff COD completion is an explicit combined simulated collection.
            from .payments import attempt
            from .ecosystem_db import payments,payment_events
            a=conn.execute(select(payments).where(payments.c.order_id==id)).mappings().first()
            aid=a['id'] if a else attempt(conn,o)
            conn.execute(update(payments).where(payments.c.id==aid).values(state='PAID',received=o['total']))
            conn.execute(payment_events.insert().values(id=uid(),payment_id=aid,source_event_id='legacy-cod:'+id,kind='PAID',source=p['org'],amount=o['total'],actor_id=p['id'],at=now()))
            conn.execute(update(shop_orders).where(shop_orders.c.id==id).values(payment_state='PAID'))
        if body.state=='CANCELLED':
            lines=list(conn.execute(select(order_lines).where(order_lines.c.order_id==id).order_by(order_lines.c.product_id)).mappings())
            conn.execute(select(products.c.id).where(products.c.id.in_([r['product_id'] for r in lines])).order_by(products.c.id).with_for_update())
            for r in lines:
                conn.execute(update(products).where(products.c.id==r['product_id']).values(stock=products.c.stock+r['quantity']))
                movement(conn,p,r['product_id'],o['store_id'],r['quantity'],'CANCELLATION_RETURN',id)
        at=now();conn.execute(update(shop_orders).where(shop_orders.c.id==id).values(state=body.state,updated_at=at))
        conn.execute(order_events.insert().values(id=uid(),order_id=id,actor_id=p['id'],state=body.state,note='Khách hủy trước bàn giao; hoàn tồn.' if p['role']=='CUSTOMER' else 'Nhân viên ghi nhận sự kiện mô phỏng.',at=at))
        if body.state=='COMPLETED':sync_source(conn,{**dict(o),'state':'COMPLETED'},p)
        from .synchronization import enqueue
        enqueue(conn,id,'ORDER_'+body.state)
        if o['store_id']=='eshop' and body.state!='COMPLETED':revoke_loyalty(conn,o['user_id'],p,2)
        log(conn,p,'ORDER_'+body.state,id)
    return {'state':body.state}
@router.post('/orders/{id}/refunds')
def refund(id:str,body:RefundIn,p=Depends(principal),idempotency_key:str=Header(min_length=8,max_length=100)):
    manager(p)
    with engine.begin() as conn:
        o=conn.execute(select(shop_orders).where(shop_orders.c.id==id,shop_orders.c.store_id==p['org']).with_for_update()).mappings().first()
        if not o:raise HTTPException(404,'NOT_FOUND')
        prior=conn.execute(select(refunds).where(refunds.c.order_id==id,refunds.c.idempotency_key==idempotency_key)).mappings().first()
        if prior:
            if (prior['amount'],prior['restock'],prior['reason'])!=(body.amount,body.restock,body.reason):raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return {'id':prior['id'],'replayed':True}
        if o['state']!='COMPLETED':raise HTTPException(409,'REFUND_REQUIRES_COMPLETED')
        if o['payment_state']!='PAID':raise HTTPException(409,'PAYMENT_REQUIRED')
        goods=o['subtotal']-o['discount']
        if body.amount>goods-o['refunded']:raise HTTPException(409,'REFUND_EXCEEDS_PAID_GOODS')
        if body.restock and (o['refunded']!=0 or body.amount!=goods or o['restocked'] or o['origin']=='SEED'):raise HTTPException(409,'RESTOCK_REQUIRES_FIRST_FULL_RETURN')
        if body.restock:
            ls=list(conn.execute(select(order_lines).where(order_lines.c.order_id==id).order_by(order_lines.c.product_id)).mappings())
            conn.execute(select(products.c.id).where(products.c.id.in_([r['product_id'] for r in ls])).order_by(products.c.id).with_for_update())
            for r in ls:
                conn.execute(update(products).where(products.c.id==r['product_id']).values(stock=products.c.stock+r['quantity']))
                movement(conn,p,r['product_id'],o['store_id'],r['quantity'],'FULL_RETURN',id)
        rid=uid();at=now();conn.execute(refunds.insert().values(id=rid,order_id=id,idempotency_key=idempotency_key,amount=body.amount,restock=body.restock,reason=body.reason,actor_id=p['id'],at=at))
        conn.execute(update(shop_orders).where(shop_orders.c.id==id).values(refunded=o['refunded']+body.amount,restocked=o['restocked'] or body.restock,updated_at=at))
        from .ecosystem_db import payments,payment_events
        a=conn.execute(select(payments).where(payments.c.order_id==id,payments.c.received>0).with_for_update()).mappings().first()
        if not a or body.amount>a['received']-a['refunded']:raise HTTPException(409,'REFUND_EXCEEDS_PAID_GOODS')
        conn.execute(update(payments).where(payments.c.id==a['id']).values(refunded=a['refunded']+body.amount))
        conn.execute(payment_events.insert().values(id=uid(),payment_id=a['id'],source_event_id='refund:'+rid,kind='REFUND_GOODS',source=p['org'],amount=body.amount,actor_id=p['id'],at=at))
        sync_source(conn,o,p);log(conn,p,'REFUND_GOODS',rid)
        conn.execute(order_events.insert().values(id=uid(),order_id=id,actor_id=p['id'],state='REFUND',note=body.reason,at=at))
    return {'id':rid,'replayed':False}
@router.get('/membership')
def membership(p=Depends(principal)):
    require(p,'CUSTOMER');at=now();start,end=loyalty_window(at)
    with engine.connect() as conn:
        rows=[dict(r) for r in conn.execute(select(source_orders).where(source_orders.c.issuer_id=='eshop',source_orders.c.owner_id==p['id'])).mappings()]
        total=spending(rows,start,end,at);tier='Platinum' if total>=20000000 else 'Gold' if total>=5000000 else 'Silver'
        issued=[]
        for i in conn.execute(select(issuances).where(issuances.c.holder_id==p['id'],issuances.c.issuer_id=='eshop').order_by(issuances.c.created_at.desc())).mappings():
            a=conn.execute(select(attestations).where(attestations.c.id==i['attestation_id'])).mappings().first() if i['attestation_id'] else None
            issued.append({'id':i['id'],'state':i['state'],'attestation_id':i['attestation_id'],'snapshot':i['snapshot'],'credential_state':('EXPIRED' if a['envelope']['metadata']['expires_at']<=at else a['state']) if a else None,'expires_at':a['envelope']['metadata']['expires_at'] if a else None})
    return {'current_spending':total,'tier':tier,'period_start':start,'period_end':end,'next_threshold':5000000 if total<5000000 else 20000000 if total<20000000 else None,'credentials':issued,'rules':'Chi tiêu từ đơn ABC hoàn tất trong 12 tháng lịch, trừ hoàn tiền trước mốc tính; không tính phí giao hàng. Xác nhận đã cấp không tự cập nhật.'}
@router.get('/manage/catalog')
def manage_catalog(p=Depends(principal)):
    manager(p)
    with engine.connect() as conn:return {'products':[dict(r) for r in conn.execute(select(products).where(products.c.store_id==p['org'],products.c.data_origin!='TEST').order_by(products.c.name)).mappings()],'categories':[dict(r) for r in conn.execute(select(categories).where(categories.c.store_id==p['org'])).mappings()],'offers':[dict(r) for r in conn.execute(select(offers).where(offers.c.store_id==p['org'])).mappings()]}
@router.post('/manage/categories')
def create_category(body:CategoryIn,p=Depends(principal)):
    manager(p);id=uid()
    with engine.begin() as conn:
        if not conn.execute(select(stores.c.id).where(stores.c.id==p['org'])).first():raise HTTPException(404,'STORE_NOT_FOUND')
        if conn.execute(select(categories.c.id).where(categories.c.store_id==p['org'],categories.c.name==body.name)).first():raise HTTPException(409,'CATEGORY_EXISTS')
        conn.execute(categories.insert().values(id=id,store_id=p['org'],name=body.name));log(conn,p,'CREATE_CATEGORY',id)
    return {'id':id}
def product_values(conn,p,body):
    if not conn.execute(select(categories.c.id).where(categories.c.id==body.category_id,categories.c.store_id==p['org'])).first():raise HTTPException(404,'CATEGORY_NOT_FOUND')
    from .config import ROOT
    if not (ROOT/'apps/web/public'/body.image.lstrip('/')).is_file():raise HTTPException(422,'IMAGE_NOT_AVAILABLE')
    return body.model_dump(exclude={'expected_stock','expected_version'})
@router.post('/manage/products')
def create_product(body:ProductIn,p=Depends(principal)):
    manager(p);id=uid()
    with engine.begin() as conn:conn.execute(products.insert().values(id=id,store_id=p['org'],version=1,**product_values(conn,p,body)));movement(conn,p,id,p['org'],body.stock,'INITIAL_STOCK');log(conn,p,'CREATE_PRODUCT',id)
    return {'id':id}
@router.put('/manage/products/{id}')
def edit_product(id:str,body:ProductIn,p=Depends(principal)):
    manager(p)
    with engine.begin() as conn:
        row=conn.execute(select(products).where(products.c.id==id,products.c.store_id==p['org']).with_for_update()).mappings().first()
        if not row:raise HTTPException(404,'NOT_FOUND')
        if body.expected_version!=row['version'] or body.expected_stock!=row['stock']:raise HTTPException(409,'CATALOG_CHANGED_REFRESH')
        conn.execute(update(products).where(products.c.id==id).values(**product_values(conn,p,body),version=row['version']+1));movement(conn,p,id,p['org'],body.stock-row['stock'],'STAFF_ADJUSTMENT');log(conn,p,'UPDATE_PRODUCT_STOCK',id)
    return {'id':id}
@router.put('/manage/categories/{id}')
def edit_category(id:str,body:CategoryIn,p=Depends(principal)):
    manager(p)
    with engine.begin() as conn:
        if conn.execute(select(categories.c.id).where(categories.c.store_id==p['org'],categories.c.name==body.name,categories.c.id!=id)).first():raise HTTPException(409,'CATEGORY_EXISTS')
        if not conn.execute(update(categories).where(categories.c.id==id,categories.c.store_id==p['org']).values(name=body.name)).rowcount:raise HTTPException(404,'NOT_FOUND')
        log(conn,p,'UPDATE_CATEGORY',id)
    return {'id':id}
@router.put('/manage/offers/{id}')
def edit_offer(id:str,body:OfferIn,p=Depends(principal)):
    require(p,'PARTNER_STORE')
    if body.ends_at<=body.starts_at:raise HTTPException(422,'INVALID_OFFER_DATES')
    with engine.begin() as conn:
        if body.category_id and not conn.execute(select(categories.c.id).where(categories.c.id==body.category_id,categories.c.store_id==p['org'])).first():raise HTTPException(404,'CATEGORY_NOT_FOUND')
        row=conn.execute(select(offers).where(offers.c.id==id,offers.c.store_id==p['org']).with_for_update()).mappings().first()
        if not row and id!='new':raise HTTPException(404,'NOT_FOUND')
        if row:conn.execute(update(offers).where(offers.c.id==id).values(**body.model_dump(),version=row['version']+1))
        else:conn.execute(offers.insert().values(id=uid(),store_id=p['org'],version=1,**body.model_dump()))
        log(conn,p,'PUBLISH_OFFER',id)
    return {'updated':True}

@router.get('/manage/summary')
def merchant_summary(p=Depends(principal)):
    manager(p)
    from .ecosystem_db import payments
    with engine.connect() as conn:
        scope=(shop_orders.c.store_id==p['org']) & (shop_orders.c.origin!='TEST')
        n=conn.execute(select(func.count()).select_from(shop_orders).where(scope)).scalar_one()
        customers=conn.execute(select(func.count(func.distinct(shop_orders.c.user_id))).where(scope)).scalar_one()
        amounts=conn.execute(select(func.coalesce(func.sum(payments.c.received),0),func.coalesce(func.sum(payments.c.refunded),0)).join(shop_orders,shop_orders.c.id==payments.c.order_id).where(scope)).one()
    return {'orders':n,'customers':customers,'received':int(amounts[0]),'refunded':int(amounts[1])}

@router.post('/orders/{id}/refund-shipping')
def refund_shipping(id:str,body:RefundIn,p=Depends(principal),idempotency_key:str=Header(min_length=8,max_length=100)):
    manager(p)
    from .ecosystem_db import payments,payment_events
    with engine.begin() as conn:
        o=conn.execute(select(shop_orders).where(shop_orders.c.id==id,shop_orders.c.store_id==p['org']).with_for_update()).mappings().first()
        if not o:raise HTTPException(404,'NOT_FOUND')
        prior=conn.execute(select(v2.fee_refunds).where(v2.fee_refunds.c.order_id==id,v2.fee_refunds.c.idempotency_key==idempotency_key)).mappings().first()
        if prior:
            if prior['amount']!=body.amount or prior['reason']!=body.reason:raise HTTPException(409,'IDEMPOTENCY_CONFLICT')
            return {'id':prior['id'],'replayed':True}
        if o['state']!='COMPLETED' or o['payment_state']!='PAID' or body.restock:raise HTTPException(409,'REFUND_REQUIRES_COMPLETED')
        already=conn.execute(select(func.coalesce(func.sum(v2.fee_refunds.c.amount),0)).where(v2.fee_refunds.c.order_id==id)).scalar_one()
        a=conn.execute(select(payments).where(payments.c.order_id==id,payments.c.received>0).with_for_update()).mappings().first()
        if not a or body.amount>o['shipping']-already or body.amount>a['received']-a['refunded']:raise HTTPException(409,'REFUND_EXCEEDS_PAID_GOODS')
        rid=uid();at=now();conn.execute(v2.fee_refunds.insert().values(id=rid,order_id=id,amount=body.amount,idempotency_key=idempotency_key,reason=body.reason,at=at))
        conn.execute(update(payments).where(payments.c.id==a['id']).values(refunded=a['refunded']+body.amount))
        conn.execute(payment_events.insert().values(id=uid(),payment_id=a['id'],source_event_id='fee-refund:'+rid,kind='REFUND_SHIPPING',source=p['org'],amount=body.amount,actor_id=p['id'],at=at))
        revoke_loyalty(conn,o['user_id'],p);log(conn,p,'REFUND_SHIPPING',rid)
    return {'id':rid,'replayed':False}

@router.get('/membership/conditions')
def membership_conditions(p=Depends(principal)):
    require(p,'CUSTOMER')
    with engine.connect() as conn:
        if not v2.enabled(conn):return {'version':1}
        try:return {'version':2,**v2.customer_source(conn,p['id'],now())}
        except HTTPException as e:
            if e.detail!='SOURCE_VERSION_REQUIRED':raise
            return {'version':2,'requires_source_update':True,'message':'Một số đơn lịch sử chưa có đủ dữ liệu đối soát. Liên hệ ABC để cập nhật nguồn trước khi xin xác nhận mới.'}
