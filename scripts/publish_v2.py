"""Publish verified public prover files only; preserve v1 and existing version pins."""
import json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for id in ('loyalty_combined_v2','business_reconciled_v2'):
    src=ROOT/'artifacts'/id;dst=ROOT/'apps/web/public/artifacts'/id;m=json.loads((src/'manifest.json').read_text(encoding='utf-8'))
    if m['circuit_id']!=id:raise RuntimeError('Circuit ID mismatch')
    for file,sha in m['files'].items():
        p=(src/file).resolve()
        if not p.is_relative_to(src.resolve()) or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise RuntimeError('Artifact integrity mismatch')
    if (dst/'manifest.json').exists() and (dst/'manifest.json').read_bytes()!=(src/'manifest.json').read_bytes():raise RuntimeError('Refuse replacing an existing version manifest')
    dst.mkdir(parents=True,exist_ok=True)
    for file,target in [('manifest.json','manifest.json'),('verification_key.json','verification_key.json'),(id+'_js/'+id+'.wasm',id+'.wasm'),(id+'.zkey',id+'.zkey')]:
        if not (dst/target).exists() or (dst/target).read_bytes()!=(src/file).read_bytes():shutil.copyfile(src/file,dst/target)
print('Verified public v2 artifacts ready; no v1 files changed. Build apps before enabling on a new installation.')
