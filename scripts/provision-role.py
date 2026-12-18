import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import os
from sqlalchemy.engine import make_url
from psycopg import sql
from apps.api.app.db import engine

url=make_url(os.environ['VERIFIER_DATABASE_URL'])
with engine.begin() as c:
    raw=c.connection.driver_connection
    if not raw.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(url.username,)).fetchone():
        raw.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT').format(sql.Identifier(url.username),sql.Literal(url.password)))
    role=sql.Identifier(url.username)
    raw.execute(sql.SQL('REVOKE ALL ON SCHEMA source,identity FROM {}').format(role))
    raw.execute(sql.SQL('GRANT USAGE ON SCHEMA registry,verifier,identity TO {}').format(role))
    raw.execute(sql.SQL('GRANT SELECT ON registry.keys,registry.attestations,registry.policies,registry.circuit_versions,registry.protocol_activation TO {}').format(role))
    raw.execute(sql.SQL('GRANT UPDATE(state) ON registry.keys,registry.attestations,registry.circuit_versions TO {}').format(role))
    raw.execute(sql.SQL('GRANT INSERT ON registry.audit TO {}').format(role))
    raw.execute(sql.SQL('GRANT SELECT(id,user_id,expires_at) ON identity.sessions TO {}').format(role))
    raw.execute(sql.SQL('GRANT SELECT,INSERT,UPDATE ON ALL TABLES IN SCHEMA verifier TO {}').format(role))
print('Verifier DB role provisioned; no source schema or password access.')
