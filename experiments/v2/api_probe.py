"""Experiment-only ASGI entry. Product endpoints/decisions stay unchanged."""
import os,json,time,contextvars
from pathlib import Path
from apps.api.app.main import app
from apps.api.app import verification
sample=contextvars.ContextVar('experiment_sample',default=None)
original=verification.crypto_rpc
def measured_rpc(value):
    begin=time.perf_counter()
    try:return original(value)
    finally:
        if value.get('op')=='verify':
            # No proof, request, credential, token or private input is recorded.
            row={'sample':sample.get(),'circuit_id':value.get('circuit_id'),'backend_crypto_rpc_ms':(time.perf_counter()-begin)*1000}
            with (Path(os.environ['EXPERIMENT_OUTPUT'])/'backend-timings.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
verification.crypto_rpc=measured_rpc
@app.middleware('http')
async def correlation(request,call_next):
    value=request.headers.get('X-Experiment-Sample','')
    token=sample.set(value if value.startswith('measure-') and len(value)<80 else None)
    try:return await call_next(request)
    finally:sample.reset(token)
