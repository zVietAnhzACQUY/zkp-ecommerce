import hashlib
import json
from sqlalchemy import select
from .ecosystem_db import circuit_versions
from .config import ROOT
IDS=('loyalty_threshold_v1','business_operations_v1','loyalty_combined_v2','business_reconciled_v2')
def pinned_manifest(id, expected_hash):
    if id not in IDS:return None
    try:
        raw = (ROOT/'artifacts'/id/'manifest.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected_hash:return None
        manifest = json.loads(raw)
        if manifest['circuit_id'] == id and type(manifest['constraints']) is int:
            return manifest
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None

def active_manifest_hash(conn,id):
    if id not in IDS:return None
    row=conn.execute(select(circuit_versions).where(circuit_versions.c.id==id).with_for_update()).mappings().first()
    if not row or row['state']!='ACTIVE' or row['version']!=(2 if id.endswith('_v2') else 1):return None
    if pinned_manifest(id,row['manifest_sha256']) is not None:return row['manifest_sha256']
    return None

def circuit_available(conn,id):
    return active_manifest_hash(conn,id) is not None
