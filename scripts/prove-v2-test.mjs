// Test CLI only. Never imported by the API; public synthetic test secrets via stdin.
import {groth16} from 'snarkjs';
import {readFile} from 'node:fs/promises';
import {pose,hf} from '../packages/crypto-node/protocol.mjs';
let raw='';for await(const chunk of process.stdin)raw+=chunk;
const {s,bundles,request:R,q}=JSON.parse(raw);
const U=await pose([hf('domain/v1','holder/v1'),s]);
const input={s,U,q,...Object.fromEntries(Object.entries(R.policy_parameters).map(([k,v])=>[k,String(v)]))};
if(R.scenario==='loyalty'){const b=bundles[0];Object.assign(input,{...Object.fromEntries(Object.entries(b.opening).filter(([k])=>k!=='r')),r_L:b.opening.r,C_L:b.envelope.commitment,m_L:b.envelope.metadata_field});}
else{const [m,g]=bundles;Object.assign(input,{t:m.opening.t,c:m.opening.c,h_o:m.opening.h_o,h:g.opening.h,d:g.opening.d,r_M:m.opening.r,r_G:g.opening.r,C_M:m.envelope.commitment,C_G:g.envelope.commitment,m_M:m.envelope.metadata_field,m_G:g.envelope.metadata_field});}
const dir=`artifacts/${R.circuit_id}`;const {proof,publicSignals}=await groth16.fullProve(input,`${dir}/${R.circuit_id}_js/${R.circuit_id}.wasm`,`${dir}/${R.circuit_id}.zkey`,undefined,undefined,{singleThread:true});
process.stdout.write(JSON.stringify({request_id:R.request_id,circuit_id:R.circuit_id,attestations:bundles.map(({envelope,signature})=>({envelope,signature})),proof,public_signals:publicSignals}));process.exit(0);
