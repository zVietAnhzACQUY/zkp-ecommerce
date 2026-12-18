from pathlib import Path
import base64
import hashlib
import json
import os
import re
import subprocess
import threading
import rfc8785
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from .config import ROOT

P = 21888242871839275222246405745257275088548364400416034343698204186575808495617
def canonical(value):
    return rfc8785.dumps(value)
def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()
def hf(label, value):
    return str(int.from_bytes(hashlib.sha256(label.encode()+b'\0'+canonical(value)).digest(), 'big') % P)
def field(value):
    if not isinstance(value, str) or not re.fullmatch(r'0|[1-9][0-9]{0,77}', value) or int(value) >= P:
        raise ValueError('INVALID_FIELD')
    return value
def b64(v):
    return base64.urlsafe_b64encode(v).decode().rstrip('=')
def unb64(v):
    return base64.urlsafe_b64decode(v+'='*((-len(v))%4))
def signing_bytes(envelope):
    return (b'ZK-ATTESTATION-V2\n' if envelope.get('format')=='zk-attestation/v2' else b'ZK-ATTESTATION-V1\n')+canonical(envelope)
def private_key(key_id):
    path = Path(os.environ.get('KEY_DIRECTORY',str(ROOT / '.local/keys'))) / (key_id+'.pem')
    return serialization.load_pem_private_key(path.read_bytes(), os.environ['KEY_PASSPHRASE'].encode())
def generate_key(key_id):
    path = Path(os.environ.get('KEY_DIRECTORY',str(ROOT / '.local/keys'))) / (key_id+'.pem')
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        key = Ed25519PrivateKey.generate()
        path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.BestAvailableEncryption(os.environ['KEY_PASSPHRASE'].encode())))
    return b64(private_key(key_id).public_key().public_bytes_raw())
def encrypt_delivery(value):
    iv = os.urandom(12)
    return b64(iv+AESGCM(bytes.fromhex(os.environ['DELIVERY_KEY'])).encrypt(iv, canonical(value), b'private-delivery/v1'))
def decrypt_delivery(value):
    raw = unb64(value)
    return json.loads(AESGCM(bytes.fromhex(os.environ['DELIVERY_KEY'])).decrypt(raw[:12], raw[12:], b'private-delivery/v1'))

# One bounded worker process per RPC; no shell, no network listener, no s/witness API.
_semaphore = threading.BoundedSemaphore(2)
def crypto_rpc(value):
    with _semaphore:
        result = subprocess.run(['node', str(ROOT/'packages/crypto-node/rpc.mjs')], input=json.dumps(value), text=True, capture_output=True, timeout=60, cwd=ROOT)
    if result.returncode:
        raise RuntimeError('CRYPTO_SERVICE_UNAVAILABLE')
    return json.loads(result.stdout)
