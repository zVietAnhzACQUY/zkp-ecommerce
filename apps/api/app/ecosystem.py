from fastapi import APIRouter,Depends
from sqlalchemy import select
from .auth import principal,require
from .app_boundaries import APPS,IDS as APP_IDS
from .db import engine
from .ecosystem_db import organizations
from .circuit_registry import IDS,pinned_manifest
router=APIRouter(prefix='/api/ecosystem')
@router.get('/admin/roles')
def role_access(p=Depends(principal)):
    """Login permissions for the eight portals, independent of account counts."""
    require(p,'ADMIN')
    access={}
    for application in APP_IDS:
        for role in APPS[application]['roles']:
            access.setdefault(role,[]).append(application)
    return access

@router.get('/admin/organizations')
def organization_list(p=Depends(principal)):
    require(p,'ADMIN')
    with engine.connect() as conn:return [dict(r) for r in conn.execute(select(organizations)).mappings()]
@router.get('/admin/circuits')
def circuit_list(p=Depends(principal)):
    require(p,'ADMIN');rows=[]
    from .ecosystem_db import circuit_versions
    with engine.connect() as conn:
        for r in conn.execute(select(circuit_versions)).mappings():
            manifest=pinned_manifest(r['id'],r['manifest_sha256'])
            rows.append({**dict(r),'integrity':'MATCH' if manifest else 'MISMATCH','constraints':manifest['constraints'] if manifest else None})
    return rows

from typing import Literal
from .schemas import Strict
from .auth import log
class CircuitState(Strict):state:Literal['ACTIVE','PAUSED']
@router.post('/admin/circuits/{id}/state')
def circuit_state(id:str,body:CircuitState,p=Depends(principal)):
    require(p,'ADMIN')
    from .ecosystem_db import circuit_versions
    from fastapi import HTTPException
    from sqlalchemy import update
    if id not in IDS:raise HTTPException(404,'NOT_FOUND')
    with engine.begin() as conn:
        row=conn.execute(select(circuit_versions).where(circuit_versions.c.id==id).with_for_update()).mappings().one()
        if body.state=='ACTIVE' and pinned_manifest(id,row['manifest_sha256']) is None:raise HTTPException(409,'ARTIFACT_INTEGRITY_MISMATCH')
        conn.execute(update(circuit_versions).where(circuit_versions.c.id==id).values(state=body.state));log(conn,p,'CIRCUIT_'+body.state,id)
    return {'state':body.state}
