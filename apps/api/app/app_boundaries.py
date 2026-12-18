from contextvars import ContextVar
from fastapi import HTTPException
from .config import ORIGIN

IDS=['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin']
APPS={id:{'origin':f'http://localhost:{5311+i}','roles':roles} for i,(id,roles) in enumerate(zip(IDS,[['CUSTOMER'],['ESHOP_ISSUER','BUSINESS'],['CUSTOMER','PARTNER_STORE'],['CUSTOMER'],['MARKETPLACE_ISSUER'],['LOGISTICS_ISSUER'],['BUSINESS_PARTNER'],['ADMIN']]))}
APPS['legacy']={'origin':ORIGIN,'roles':['CUSTOMER','BUSINESS','ESHOP_ISSUER','PARTNER_STORE','MARKETPLACE_ISSUER','LOGISTICS_ISSUER','BUSINESS_PARTNER','ADMIN']}
current_app=ContextVar('zkp_app',default='legacy')
def app_id():return current_app.get()
def cookie_name(app=None):return 'zk_session' if (app or app_id())=='legacy' else 'zk_'+(app or app_id()).replace('-','_')+'_session'
def origin(app=None):return APPS[app or app_id()]['origin']
def verifier_app(scenario,creator=None):
    if (creator or app_id())=='legacy':return 'legacy'
    return 'partner-store' if scenario=='loyalty' else 'business-partner'
def audience(app):return origin(app)+'/api/presentations'
def enforce_path(path,method):
    app=app_id()
    if app=='legacy':return
    common=('/api/auth/','/api/health','/api/apps','/api/addresses/dataset')
    if path.startswith(common):return
    # ABC staff use the same issuer-owned revoke endpoint as the other issuer portals.
    # This permits only this operation; principal/issuer ownership remain enforced in the route.
    parts=path.split('/')
    if app=='abc-business' and method=='POST' and len(parts)==5 and parts[1:3]==['api','attestations'] and parts[3] and parts[4]=='revoke':return
    allow={
      'abc-shop':('/api/commerce/','/api/ecosystem/','/api/handoffs','/api/payments/'),
      'partner-store':('/api/commerce/','/api/ecosystem/','/api/handoffs','/api/payments/','/api/policies'),
      'customer-wallet':('/api/handoffs','/api/bindings','/api/issuances','/api/deliveries/','/api/credentials/','/api/trust/keys','/api/requests','/api/presentations','/api/results'),
      'abc-business':('/api/commerce/','/api/business/','/api/ecosystem/','/api/payments/','/api/bindings','/api/issuances','/api/deliveries/','/api/credentials/','/api/trust/keys','/api/requests','/api/presentations','/api/results','/api/sources'),
      'order-data-issuer':('/api/business/','/api/issuances','/api/attestations/','/api/sources','/api/ecosystem/'),
      'logistics-issuer':('/api/business/','/api/issuances','/api/attestations/','/api/sources','/api/ecosystem/'),
      'business-partner':('/api/business/','/api/results','/api/policies','/api/ecosystem/'),
      'platform-admin':('/api/admin/','/api/ecosystem/admin/'),
    }[app]
    if not path.startswith(allow):raise HTTPException(403,'APP_FORBIDDEN')
    if app=='partner-store' and (path.startswith('/api/commerce/membership') or '/stores/eshop/' in path):raise HTTPException(403,'APP_FORBIDDEN')
    if app=='abc-shop' and ('/stores/partner/' in path or path.startswith('/api/commerce/manage')):raise HTTPException(403,'APP_FORBIDDEN')
    if app=='abc-business' and '/stores/partner/' in path:raise HTTPException(403,'APP_FORBIDDEN')
