import hashlib,json
from pathlib import Path
import pytest
@pytest.mark.parametrize('id',['loyalty_threshold_v1','business_operations_v1'])
def test_artifact_manifest(id):
    d=Path('artifacts')/id;m=json.loads((d/'manifest.json').read_text())
    assert m['setup']['ptau_verified'] and m['setup']['zkey_verified']
    assert m['setup']['mode']=='SINGLE_MACHINE_DEMO_NOT_PRODUCTION'
    for f,want in m['files'].items():assert hashlib.sha256((d/f).read_bytes()).hexdigest()==want
    assert hashlib.sha256(Path(f'circuits/{id}.circom').read_bytes()).hexdigest()==m['source_sha256']
    assert hashlib.sha256(Path('circuits/lib/checks.circom').read_bytes()).hexdigest()==m['library_sha256']
