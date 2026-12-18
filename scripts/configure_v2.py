"""Prepare/activate/disable v2 without replacing historical keys, policies or envelopes."""
import sys,json,hashlib,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select,update
from sqlalchemy.dialects.postgresql import insert
from apps.api.app.db import engine,keys,policies
from apps.api.app.ecosystem_db import circuit_versions
from apps.api.app.runtime_v2 import activation,SCHEMAS,CIRCUITS,POLICIES
from apps.api.app.protocol import generate_key
from apps.api.app.config import ROOT
from apps.api.app.auth import now
u=engine.url
if u.host!='127.0.0.1' or u.port!=15440 or not (u.database=='zkp_ecommerce_new' or u.database.startswith('zkp_test_run_')):raise RuntimeError('Protocol changes are scoped to this project or its isolated test databases')
p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group();g.add_argument('--enable',action='store_true');g.add_argument('--disable',action='store_true');a=p.parse_args()
if a.disable:
    with engine.begin() as c:
        c.execute(update(activation).where(activation.c.id=='scenarios-v2').values(enabled=False))
        c.execute(update(circuit_versions).where(circuit_versions.c.id.in_(list(CIRCUITS.values()))).values(state='PAUSED'))
        c.execute(update(policies).where(policies.c.id.in_(list(POLICIES))).values(enabled=False))
    print('V2 disabled without reading artifacts or changing historical records.')
    sys.exit(0)
with engine.begin() as c:
    for id in CIRCUITS.values():
        path=ROOT/'artifacts'/id/'manifest.json';raw=path.read_bytes();m=json.loads(raw)
        for file,sha in m['files'].items():
            target=(path.parent/file).resolve()
            if not target.is_relative_to(path.parent.resolve()) or hashlib.sha256(target.read_bytes()).hexdigest()!=sha:raise RuntimeError('V2 artifact integrity mismatch')
        sha=hashlib.sha256(raw).hexdigest();prior=c.execute(select(circuit_versions).where(circuit_versions.c.id==id)).mappings().first()
        if prior and (prior['version']!=2 or prior['manifest_sha256']!=sha):raise RuntimeError('Refusing to replace pinned v2 artifact')
        c.execute(insert(circuit_versions).values(id=id,version=2,state='PAUSED',manifest_sha256=sha,created_at=now()).on_conflict_do_nothing())
        if a.enable or a.disable:c.execute(update(circuit_versions).where(circuit_versions.c.id==id).values(state='ACTIVE' if a.enable else 'PAUSED'))
    for issuer,schema in SCHEMAS.items():
        id=issuer+'-v2'
        if not c.execute(select(keys.c.id).where(keys.c.id==id)).first():c.execute(keys.insert().values(id=id,issuer_id=issuer,schema_id=schema,public_key=generate_key(id),state='ACTIVE',valid_from=now()-1,valid_to=now()+366*86400))
    for id,params in POLICIES.items():
        c.execute(insert(policies).values(id=id,version=2,scenario='loyalty' if id.startswith('loyalty') else 'business',parameters=params,enabled=False).on_conflict_do_nothing())
        prior=c.execute(select(policies).where(policies.c.id==id)).mappings().one()
        if prior['version']!=2 or prior['parameters']!=params:raise RuntimeError('Refusing policy mutation')
        if a.enable or a.disable:c.execute(update(policies).where(policies.c.id==id).values(enabled=a.enable))
    if a.enable or a.disable:c.execute(update(activation).where(activation.c.id=='scenarios-v2').values(enabled=a.enable))
print('V2 enabled.' if a.enable else 'V2 disabled; v1 history and configuration retained.' if a.disable else 'V2 prepared, not activated.')
