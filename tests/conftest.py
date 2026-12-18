"""Every integration run gets a new DB and private issuer keys; demo data is never a test fixture."""
import os,sys,secrets,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
_database=None;_admin=None
def pytest_configure(config):
    global _database,_admin
    args=[str(a) for a in config.args]
    if args and all(any(name in a for name in ('test_manifest.py','test_protocol.py','test_protocol_v2.py','test_rate_limit.py')) for a in args):return
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if line and not line.startswith('#') and '=' in line:
            k,v=line.split('=',1);os.environ.setdefault(k,v)
    from sqlalchemy.engine import make_url
    import psycopg
    from psycopg import sql
    url=make_url(os.environ['DATABASE_URL'])
    if url.host!='127.0.0.1' or url.port!=15440 or url.database!='zkp_ecommerce_new':raise RuntimeError('Tests may provision only on this project server.')
    _database='zkp_test_run_'+secrets.token_hex(6)
    _admin=psycopg.connect(host=url.host,port=url.port,user=url.username,password=url.password,dbname=url.database,autocommit=True)
    _admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(_database)))
    os.environ['DATABASE_URL']=url.set(database=_database).render_as_string(hide_password=False)
    vu=make_url(os.environ['VERIFIER_DATABASE_URL']);os.environ['VERIFIER_DATABASE_URL']=vu.set(database=_database).render_as_string(hide_password=False)
    os.environ['KEY_DIRECTORY']=str(ROOT/'.local/test-runs'/_database/'keys')
    os.environ['LOG_DIRECTORY']=str(ROOT/'.local/test-runs'/_database/'logs')
    os.environ['KEY_PASSPHRASE']=secrets.token_urlsafe(48);os.environ['DELIVERY_KEY']=secrets.token_hex(32)
    for cmd in [[sys.executable,'-m','alembic','upgrade','head'],[sys.executable,'scripts/provision-role.py'],[sys.executable,'scripts/seed.py'],[sys.executable,'scripts/seed_commerce.py'],[sys.executable,'scripts/seed_ecosystem.py']]:
        r=subprocess.run(cmd,cwd=ROOT,env=os.environ,capture_output=True,text=True)
        if r.returncode:raise RuntimeError('Isolated test initialization failed: '+r.stderr[-3500:])
def pytest_sessionfinish(session,exitstatus):
    if not _database:return
    from psycopg import sql
    db=sys.modules.get('apps.api.app.db')
    if db:
        db.engine.dispose();db.verify_engine.dispose()
    if not _database.startswith('zkp_test_run_'):raise RuntimeError('Unexpected cleanup target')
    _admin.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(_database)));_admin.close()
