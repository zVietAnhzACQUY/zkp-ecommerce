import json
import pytest
from datetime import datetime
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from apps.api.app.protocol import canonical,hf,field,P
from apps.api.app.data_rules import loyalty_window,spending,ZONE

def test_golden():
    g=json.load(open('fixtures/golden.json',encoding='utf8'))
    assert canonical(g['canonical']['value']).decode()==g['canonical']['utf8']
    assert hf('metadata/v1',g['canonical']['value'])==g['canonical']['m']
    for label,value in g['domains'].items():assert hf('domain/v1',label)==value
@pytest.mark.parametrize('v',['-1','01','1e2',str(P),' 1',1])
def test_field_reject(v):
    with pytest.raises(ValueError):field(v)
def test_ed25519_rfc8032():
    # RFC8032 section 7.1 test 1 (empty message).
    key=Ed25519PrivateKey.from_private_bytes(bytes.fromhex('9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60'))
    assert key.public_key().public_bytes_raw().hex()=='d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a'
    assert key.sign(b'').hex()=='e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b'
def test_calendar_and_refund_rules():
    cutoff=int(datetime(2024,2,29,12,tzinfo=ZONE).timestamp());start,end=loyalty_window(cutoff)
    assert datetime.fromtimestamp(start,ZONE).isoformat()=='2023-02-28T12:00:00+07:00'
    base={'created_at':start,'payload':{'status':'completed','goods_vnd':100,'shipping_vnd':999,'refunds':[{'amount':20,'at':cutoff},{'amount':30,'at':cutoff+1}]}}
    assert spending([base],start,end,cutoff)==80
    assert spending([{**base,'created_at':end}],start,end,cutoff)==0
