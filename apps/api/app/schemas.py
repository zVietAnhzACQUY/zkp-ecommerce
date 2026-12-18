from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator
from .protocol import field

class Strict(BaseModel):model_config=ConfigDict(extra='forbid',strict=True)
class Login(Strict):
    email:str=Field(max_length=150)
    password:str=Field(max_length=200)
class Register(Strict):
    email:str=Field(pattern=r'^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+$',max_length=150)
    password:str=Field(min_length=12,max_length=200)
class Binding(Strict):
    U:str
    @field_validator('U')
    @classmethod
    def valid(cls,v):return field(v)
class IssuanceIn(Strict):
    protocol_version:Literal[1,2]|None=None
    issuer_id:Literal['eshop','marketplace','logistics']
    period_start:int|None=None
    period_end:int|None=None
class OperationIn(Strict):
    holder_id:str=Field(max_length=64)
    policy_id:Literal['gold','platinum','operations-95-3','loyalty-combined-5m-10-5-v2','operations-reconciled-95-3-v2']
class Signed(Strict):
    envelope:dict
    signature:str=Field(pattern=r'^[A-Za-z0-9_-]{86}$')
class Presentation(Strict):
    request_id:str=Field(max_length=64)
    circuit_id:Literal['loyalty_threshold_v1','business_operations_v1','loyalty_combined_v2','business_reconciled_v2']
    attestations:list[Signed]=Field(min_length=1,max_length=2)
    proof:dict
    public_signals:list[str]=Field(min_length=6,max_length=11)
    @field_validator('public_signals')
    @classmethod
    def fields(cls,v):return [field(x) for x in v]
class KeyState(Strict):state:Literal['RETIRED','COMPROMISED']
class PolicyState(Strict):enabled:bool
class UserState(Strict):disabled:bool
class UserCreate(Strict):
    email:str=Field(pattern=r'^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+$',max_length=150)
    password:str=Field(min_length=12,max_length=200)
    role:Literal['CUSTOMER','BUSINESS','PARTNER_STORE','BUSINESS_PARTNER']
