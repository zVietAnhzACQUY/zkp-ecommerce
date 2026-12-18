from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parents[1]
source=root/'benchmarks/results/node.json'
if source.exists():
    report=json.loads(source.read_text(encoding='utf8'))
    extra=root/'benchmarks/results/alternatives.json'
    if extra.exists():report['baseline_comparison']=json.loads(extra.read_text(encoding='utf8'))
    for c in report['circuits']:
        m=json.loads((root/'artifacts'/c['circuit_id']/'manifest.json').read_text())
        path=root/'artifacts'/c['circuit_id']/(c['circuit_id']+'.r1cs')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=m['files'][path.name]:raise RuntimeError('Artifact mismatch')
        c['artifact_manifest']=m['files']
    out=root/'apps/web/public/research';out.mkdir(parents=True,exist_ok=True)
    (out/'metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('Measured research data published to local static assets.')
