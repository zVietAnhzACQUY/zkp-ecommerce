"""Capture hash-only original-column projections; compare after additive activation."""
import sys,json,hashlib,argparse
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url
from apps.api.app.config import DATABASE_URL,ROOT
p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','compare']);p.add_argument('file');a=p.parse_args()
u=make_url(DATABASE_URL)
if (u.host,u.port,u.database)!=('127.0.0.1',15440,'zkp_ecommerce_new'):raise RuntimeError('Scoped to project database only')
target=Path(a.file).resolve()
if not target.is_relative_to((ROOT/'.local').resolve()):raise RuntimeError('Report must stay in project .local')
with psycopg.connect(host=u.host,port=u.port,dbname=u.database,user=u.username,password=u.password) as c:
 c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
 if a.mode=='capture':
  if target.exists():raise RuntimeError('Refusing to overwrite baseline')
  specs={}
  for schema,table in c.execute("SELECT table_schema,table_name FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema IN ('identity','source','registry','verifier','commerce','public') AND table_name<>'alembic_version' ORDER BY 1,2"):
   cols=[r[0] for r in c.execute('SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position',(schema,table))];specs[schema+'.'+table]={'columns':cols}
 else:specs=json.loads(target.read_text(encoding='utf-8'))
 reports={}
 for name,spec in specs.items():
  schema,table=name.split('.')
  query=sql.SQL('SELECT row_to_json(t)::text FROM (SELECT {} FROM {}.{}) t').format(sql.SQL(',').join(map(sql.Identifier,spec['columns'])),sql.Identifier(schema),sql.Identifier(table))
  hashes=sorted(hashlib.sha256(json.dumps(json.loads(r[0]),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest() for r in c.execute(query))
  if a.mode=='capture':spec['hashes']=hashes
  else:
   missing=Counter(spec['hashes'])-Counter(hashes)
   if missing:raise RuntimeError('Original rows changed or missing: '+name)
   reports[name]={'original_rows':len(spec['hashes']),'added_rows':len(hashes)-len(spec['hashes']),'preserved':True}
 if a.mode=='capture':target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(specs,indent=2),encoding='utf-8');print('Original-column baseline captured; no record contents or secrets written.')
 else:target.with_name('preservation-result.json').write_text(json.dumps(reports,indent=2),encoding='utf-8');print('All original rows and original columns preserved across '+str(len(specs))+' tables; only additions allowed.')
