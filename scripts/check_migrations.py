"""Replay migrations in a newly-created disposable database on this project's server only."""
import sys,os,subprocess,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy.engine import make_url
import psycopg
from psycopg import sql
from apps.api.app.config import DATABASE_URL,ROOT
url=make_url(DATABASE_URL)
if url.host!='127.0.0.1' or url.port!=15440 or url.database!='zkp_ecommerce_new':raise RuntimeError('Only this project DB server is allowed.')
name='zkp_new_check_'+secrets.token_hex(6)
with psycopg.connect(host=url.host,port=url.port,user=url.username,password=url.password,dbname=url.database,autocommit=True) as conn:
    conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    try:
        child=os.environ.copy();child['DATABASE_URL']=url.set(database=name).render_as_string(hide_password=False)
        result=subprocess.run([sys.executable,'-m','alembic','upgrade','head'],cwd=ROOT,env=child,capture_output=True,text=True)
        if result.returncode:raise RuntimeError('Fresh migration failed: '+result.stderr[-4000:])
        with psycopg.connect(host=url.host,port=url.port,user=url.username,password=url.password,dbname=name) as check:
            assert check.execute('SELECT version_num FROM alembic_version').fetchone()[0]=='0005'
            assert check.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema='commerce'").fetchone()[0]==14
        print('Fresh migration replay: PASS (0001 -> 0005, all commerce tables).')
    finally:
        if not name.startswith('zkp_new_check_'):raise RuntimeError('Unexpected cleanup target')
        conn.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(name)))
