"""Read-only runtime and served-artifact audit. Never exports credentials."""
import sys,json,hashlib,http.client,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select,text
from apps.api.app.db import engine,policies,keys
from apps.api.app.runtime_v2 import activation,CIRCUITS
from apps.api.app.ecosystem_db import circuit_versions
from apps.api.app.config import ROOT
out=ROOT/'.local/recheck-20261110'
report={'at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(),'database':{'host':engine.url.host,'port':engine.url.port,'name':engine.url.database},'http':[],'artifacts':[]}
with engine.connect() as c:
    report['postgres']=c.execute(text('select version()')).scalar_one()
    report['migration']=c.execute(text('select version_num from alembic_version')).scalar_one()
    report['activation']=[dict(r) for r in c.execute(select(activation)).mappings()]
    report['policies']=[dict(r) for r in c.execute(select(policies)).mappings()]
    report['circuits']=[dict(r) for r in c.execute(select(circuit_versions)).mappings()]
    report['signing_keys']=[dict(r) for r in c.execute(select(keys.c.id,keys.c.issuer_id,keys.c.schema_id,keys.c.state,keys.c.valid_from,keys.c.valid_to)).mappings()]
def get(port,host,path):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=20);c.request('GET',path,headers={'Host':host});r=c.getresponse();b=r.read();c.close();return r.status,b
apps=['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin']
for i,app in enumerate(apps):
    port=5311+i
    for path in ['/','/api/health']:
        status,b=get(port,f'localhost:{port}',path);report['http'].append({'app':app,'path':path,'status':status,'sha256':hashlib.sha256(b).hexdigest()})
for id in CIRCUITS.values():
    root=ROOT/'artifacts'/id;m=json.loads((root/'manifest.json').read_text())
    vk=json.loads((root/'verification_key.json').read_text())
    sym=[line.split(',') for line in (root/(id+'.sym')).read_text().splitlines()]
    actual=[v[3] for v in sorted([v for v in sym if 0<int(v[1])<=vk['nPublic']],key=lambda v:int(v[1]))]
    item={'id':id,'manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),'nPublic':vk['nPublic'],'IC_length':len(vk['IC']),'sym_public':actual,'files':{},'served':[]}
    for f,h in m['files'].items():item['files'][f]={'sha256':hashlib.sha256((root/f).read_bytes()).hexdigest(),'manifest_matches':hashlib.sha256((root/f).read_bytes()).hexdigest()==h}
    for app in ['customer-wallet','abc-business']:
        port=5311+apps.index(app)
        for f in ['manifest.json',id+'.wasm',id+'.zkey','verification_key.json']:
            status,b=get(port,f'localhost:{port}',f'/artifacts/{id}/{f}')
            local=root/(f'{id}_js/{f}' if f.endswith('.wasm') else f)
            item['served'].append({'app':app,'file':f,'status':status,'sha256':hashlib.sha256(b).hexdigest(),'matches_local':status==200 and b==local.read_bytes()})
    report['artifacts'].append(item)
(out/'runtime.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'activation':report['activation'],'migration':report['migration'],'http_statuses':[r['status'] for r in report['http']],'artifacts':[{'id':a['id'],'nPublic':a['nPublic'],'IC_length':a['IC_length'],'served_all_match':all(x['matches_local'] for x in a['served'])} for a in report['artifacts']]},ensure_ascii=False))
