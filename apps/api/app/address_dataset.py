import json,hashlib
from fastapi import APIRouter,HTTPException
from .config import ROOT
raw=(ROOT/'fixtures/address-dataset.json').read_bytes()
DATA={**json.loads(raw),'sha256':hashlib.sha256(raw).hexdigest()}
router=APIRouter(prefix='/api/addresses')
@router.get('/dataset')
def dataset():return DATA
def validate_address(body):
    if body.dataset_version!=DATA['version']:raise HTTPException(422,'ADDRESS_DATASET_VERSION')
    province=next((p for p in DATA['provinces'] if p['code']==body.province_code),None)
    ward=next((w for w in province['wards'] if w['code']==body.ward_code),None) if province else None
    if not ward:raise HTTPException(422,'ADDRESS_REGION_INVALID')
    return {**body.model_dump(),'city':province['name'],'ward':ward['name']}
