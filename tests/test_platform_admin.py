"""Platform portal regression tests. tests/conftest.py provisions a separate database."""
import os

from fastapi.testclient import TestClient
from apps.api.app.app_boundaries import APPS, IDS
from apps.api.app.auth import uid
from apps.api.app.main import app


def portal(name='platform-admin', account=None):
    c = TestClient(app, client=('portal-' + uid(), 41000))
    c.headers.update({'X-ZKP-App': name, 'Origin': APPS[name]['origin']})
    if account:
        response = c.post('/api/auth/login', json=credentials(account))
        assert response.status_code == 200
        c.headers['X-CSRF-Token'] = response.json()['csrf']
    return c


def credentials(name):
    return {'email': name + '@demo.local', 'password': os.environ['DEMO_PASSWORD']}


def test_only_admin_can_read_directory_and_manage_access():
    guest = portal()
    customer = portal('abc-shop', 'shopper')
    assert guest.post('/api/auth/login', json=credentials('shopper')).status_code == 403
    for path in ('admin/users', 'admin/audit', 'admin/policies', 'admin/registry',
                 'ecosystem/admin/roles', 'ecosystem/admin/organizations', 'ecosystem/admin/circuits'):
        assert guest.get('/api/' + path).status_code == 401
        assert customer.get('/api/' + path).status_code == 403
    assert customer.post('/api/admin/users/admin/state', json={'disabled': True}).status_code == 403
    admin = portal(account='admin')
    roles = admin.get('/api/ecosystem/admin/roles').json()
    assert roles['ADMIN'] == ['platform-admin']
    assert {a for apps in roles.values() for a in apps} == set(IDS)
    for application in IDS:
        assert {r for r in roles if application in roles[r]} == set(APPS[application]['roles'])
    for user in admin.get('/api/admin/users').json():
        assert set(user) == {'id', 'email', 'org', 'role', 'data_origin', 'disabled'}


def test_admin_portal_has_no_business_access_or_key_writes():
    admin = portal(account='admin')
    for path in ('commerce/orders', 'commerce/addresses', 'business/report', 'business/cases',
                 'issuances', 'issuances/example/snapshot', 'sources', 'deliveries/example',
                 'requests', 'results', 'credentials/status'):
        assert admin.get('/api/' + path).status_code == 403
    for path in ('presentations', 'business/cases/example/decision', 'issuances/example/approve',
                 'commerce/orders/example/state', 'sources/import-csv'):
        assert admin.post('/api/' + path, json={}).status_code == 403
    keys = admin.get('/api/admin/registry').json()
    assert keys
    assert admin.post('/api/admin/keys/' + keys[0]['id'] + '/state', json={'state': 'RETIRED'}).status_code == 403
    assert admin.post('/api/admin/keys/eshop/rotate').status_code == 403
    assert admin.get('/api/admin/registry').json() == keys


def test_account_lock_revokes_sessions_and_audit_excludes_business_users():
    admin = portal(account='admin')
    assert admin.post('/api/admin/users/admin/state', json={'disabled': True}).status_code == 409
    member = portal('abc-shop', 'customer-low')
    path = '/api/admin/users/customer-low/state'
    assert admin.post(path, headers={'X-CSRF-Token': ''}, json={'disabled': True}).status_code == 403
    assert admin.post(path, json={'disabled': True, 'role': 'ADMIN'}).status_code == 422
    try:
        assert admin.post(path, json={'disabled': True}).json() == {'disabled': True}
        assert member.get('/api/auth/me').status_code == 401
        assert member.post('/api/auth/login', json=credentials('customer-low')).status_code == 401
    finally:
        assert admin.post(path, json={'disabled': False}).json() == {'disabled': False}
    assert member.get('/api/auth/me').status_code == 401
    assert portal('abc-shop', 'customer-low').get('/api/auth/me').status_code == 200
    events = admin.get('/api/admin/audit').json()
    assert all(row['actor_id'] == 'admin' for row in events)
    assert any(row['action'] == 'USER_STATE' and row['target_id'] == 'customer-low' for row in events)
