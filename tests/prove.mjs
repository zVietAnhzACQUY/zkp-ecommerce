// Test-only local Holder prover. Never exposed as an HTTP/API service.
import {groth16} from 'snarkjs';
let raw='';for await(const c of process.stdin)raw+=c;
const {circuit_id:id,input}=JSON.parse(raw);
if(!['loyalty_threshold_v1','business_operations_v1'].includes(id))process.exit(2);
const d=`artifacts/${id}`;const r=await groth16.fullProve(input,`${d}/${id}_js/${id}.wasm`,`${d}/${id}.zkey`);
process.stdout.write(JSON.stringify({proof:r.proof,public_signals:r.publicSignals}));process.exit(0);
