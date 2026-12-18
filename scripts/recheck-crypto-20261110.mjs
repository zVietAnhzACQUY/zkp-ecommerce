import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {wtns,groth16} from 'snarkjs';
import {loyalty,business,orders} from '../packages/crypto-node/protocol-v2.mjs';
import {P,jcs} from '../packages/crypto-node/protocol.mjs';
const golden=JSON.parse(await readFile('fixtures/handover-v2-golden.json','utf8'));
assert.equal(jcs(golden.manifest),golden.canonical_utf8);
assert.equal(createHash('sha256').update('handover-reconciliation/v2\0'+jcs(golden.manifest)).digest('hex'),golden.digest);
let cases=0;const measurements=[];
async function check(id,build,changes,valid){
 const input=await build(changes),wasm=`artifacts/${id}/${id}_js/${id}.wasm`;
 const output={type:'mem'};
 if(valid){await wtns.calculate(input,wasm,output);assert(await wtns.check(`artifacts/${id}/${id}.r1cs`,output));}
 else await assert.rejects(wtns.calculate(input,wasm,output));
 cases++;
}
const L='loyalty_combined_v2',B='business_reconciled_v2';
for(const [v,ok] of [[{},true],[{spending:'5000000'},true],[{spending:'4999999'},false],[{completed:'10'},true],[{completed:'9'},false],[{cancelled:'2',total:'40'},true],[{cancelled:'2',total:'39'},false],[{total:'0'},false],[{completed:'20',cancelled:'1'},false],[{completed:'1000000001'},false],[{spending:'100000000000001'},false],[{U:'1'},false],[{C_L:'1'},false],[{m_L:'457',C_L:(await loyalty()).C_L},false],[{r_L:'124',C_L:(await loyalty()).C_L},false],[{s:'0'},false],[{r_L:'0'},false]])await check(L,loyalty,v,ok);
for(const [v,ok] of [[{},true],[{h_o:'9799'},false],[{d:'9309'},false],[{d:'9310'},true],[{c:'301',h:'9699',h_o:'9699'},false],[{c:'300',h:'9700',h_o:'9700',d:'9457'},true],[{t:'99',c:'0',h:'99',h_o:'99',d:'99'},false],[{h:'0',h_o:'0',d:'0'},false],[{t:'0',c:'0',h:'0',h_o:'0',d:'0'},false],[{h:'9801',h_o:'9801'},false],[{d:'9801'},false],[{C_M:'1'},false],[{C_G:'1'},false],[{t:'1000000001'},false],[{s:'0'},false]])await check(B,business,v,ok);
// Negative encodings use a fixed commitment so the witness calculator checks them.
for(const key of ['spending','completed','cancelled','total']){const original=await loyalty();await check(L,()=>({...original,[key]:'-1'}),{},false);await check(L,()=>({...original,[key]:(P-1n).toString()}),{},false);}
for(const [id,build] of [[L,loyalty],[B,business]]){
 const input=await build();const dir=`artifacts/${id}`,vk=JSON.parse(await readFile(`${dir}/verification_key.json`,'utf8'));const manifest=JSON.parse(await readFile(`${dir}/manifest.json`,'utf8'));
 assert.deepEqual(manifest.public_signal_order,orders[id]);
 for(let trial=0;trial<3;trial++){
  const started=performance.now();await wtns.calculate(input,`${dir}/${id}_js/${id}.wasm`,{type:'mem'});const witness_ms=performance.now()-started;
  const begin=performance.now();const {proof,publicSignals}=await groth16.fullProve(input,`${dir}/${id}_js/${id}.wasm`,`${dir}/${id}.zkey`,undefined,undefined,{singleThread:true});const full_prove_ms=performance.now()-begin;
  const verifyStart=performance.now();assert(await groth16.verify(vk,publicSignals,proof));const verify_ms=performance.now()-verifyStart;
  if(trial===0)for(let i=0;i<publicSignals.length;i++){const bad=[...publicSignals];bad[i]=((BigInt(bad[i])+1n)%P).toString();assert.equal(await groth16.verify(vk,bad,proof),false);}
  measurements.push({circuit_id:id,trial,constraints:manifest.constraints,witness_ms,full_prove_ms,verify_ms,proof_bytes:Buffer.byteLength(JSON.stringify(proof)),public_signals:publicSignals.length,artifact_bytes:Object.fromEntries(await Promise.all([`${id}_js/${id}.wasm`,`${id}.zkey`,'verification_key.json'].map(async f=>[f,(await readFile(`${dir}/${f}`)).byteLength])))});
 }
}
await mkdir('.local/recheck-20261110',{recursive:true});await writeFile('.local/recheck-20261110/crypto-report.json',JSON.stringify({at:new Date().toISOString(),node:process.version,witness_cases:cases,golden_cross_language:'PASS',real_groth16:'PASS',every_public_signal_tampered:'PASS',scope:'Independent circuit tests only; not browser E2E or source-to-acceptance integration.',measurements},null,2));
console.log(`V2: ${cases} witness cases, cross-language golden, real proofs and all public signal tampering PASS.`);process.exit(0);

