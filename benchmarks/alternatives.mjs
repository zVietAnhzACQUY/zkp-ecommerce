import {generateKeyPairSync,sign,verify} from 'node:crypto';
import {writeFile,mkdir} from 'node:fs/promises';
import {cpus} from 'node:os';
import {jcs} from '../packages/crypto-node/protocol.mjs';
const {privateKey,publicKey}=generateKeyPairSync('ed25519');
const cases=[['loyalty','raw',{spending:'12000000',minimum_spending:'5000000'}],['loyalty','signed-eligible',{eligible:true,policy_id:'gold',policy_version:1}],['business','raw',{t:'1050',c:'21',h:'1000',d:'965'}],['business','signed-eligible',{delivery_eligible:true,cancellation_eligible:true,min_sample_eligible:true,policy_id:'operations-95-3',policy_version:1}]];
const output={measured_at:new Date().toISOString(),machine:{cpu:cpus()[0].model,node:process.version},method:{warmups:5,runs:1000,scope:'Ed25519 sign and verify of canonical public payload in memory; excludes DB/auth/source aggregation/status/network. Both baselines signed for authenticity. Not whole-flow latency.'},baselines:[]};
for(const [scenario,mode,attributes] of cases){const body={format:`comparison-${mode}/v1`,issuer_id:scenario==='loyalty'?'eshop':'independent-sources-comparison',expires_at:Math.floor(Date.now()/1000)+86400,attributes};const bytes=Buffer.from(jcs(body)),ss=[],vs=[];let sig;
 for(let i=-5;i<1000;i++){const a=performance.now();sig=sign(null,bytes,privateKey);const b=performance.now();if(!verify(null,bytes,publicKey,sig))throw Error('BASELINE_VERIFY_FAILED');const c=performance.now();if(i>=0){ss.push(b-a);vs.push(c-b);}}
 const stats=v=>{const a=[...v].sort((x,y)=>x-y);return{median:a[499],p95:a[949]};};
 output.baselines.push({scenario,mode,disclosed_fields:Object.keys(attributes),presentation_json_bytes:Buffer.byteLength(JSON.stringify({body,signature:sig.toString('base64url')})),sign_ms:stats(ss),verify_ms:stats(vs)});
}
await mkdir('benchmarks/results',{recursive:true});await writeFile('benchmarks/results/alternatives.json',JSON.stringify(output,null,2));console.log('Four signed raw/eligibility baselines measured (1000 runs each).');
