import {readFile} from 'node:fs/promises';
import {groth16} from 'snarkjs';
import {pose,orders as v1orders,hash} from './protocol.mjs';
import {orders as v2orders} from './protocol-v2.mjs';
const orders={...v1orders,...v2orders};
let raw='';for await(const c of process.stdin){raw+=c;if(raw.length>131072)process.exit(2);}
try{
 const r=JSON.parse(raw);let result;
 if(r.op==='pose' && Array.isArray(r.values)&&r.values.length>=2&&r.values.length<=8){result={value:await pose(r.values)};}
 else if(r.op==='verify' && orders[r.circuit_id]){
  const dir=`artifacts/${r.circuit_id}`,rawManifest=await readFile(`${dir}/manifest.json`);
  const manifest=JSON.parse(rawManifest);
  const vk=await readFile(`${dir}/verification_key.json`);
  if(hash(vk)!==manifest.files['verification_key.json'])throw Error('ARTIFACT_HASH');
  result={valid:await groth16.verify(JSON.parse(vk),r.public_signals,r.proof),manifest_hash:hash(rawManifest)};
 }else throw Error('UNSUPPORTED');
 process.stdout.write(JSON.stringify(result));process.exit(0);
}catch{process.stderr.write('CRYPTO_RPC_FAILED\n');process.exit(1);}
