import {readFile,writeFile,stat,mkdir} from 'node:fs/promises';
import {cpus,totalmem,platform,release} from 'node:os';
import {generateKeyPairSync,sign} from 'node:crypto';
import {wtns,groth16} from 'snarkjs';
import {loyalty,business} from '../packages/crypto-node/protocol-v2.mjs';
const golden=await loyalty();
import {hf,jcs} from '../packages/crypto-node/protocol.mjs';
const warmups=2,runs=10;
const report={scope:'Independent Node crypto timing with ephemeral signing keys. Not API acceptance, browser E2E or production measurements.',measured_at:new Date().toISOString(),machine:{cpu:cpus()[0].model,logical_cpus:cpus().length,memory_bytes:totalmem(),platform:platform(),release:release(),node:process.version},method:{warmups,runs,cache:'warm, local filesystem; WASM/zkey read by snarkjs each iteration; no network',memory:'process maxRSS cumulative, not a per-proof peak',browser:'Browser cold/warm not measured by this Node benchmark'},circuits:[]};
const percentile=(xs,p)=>[...xs].sort((a,b)=>a-b)[Math.ceil(p*xs.length)-1];
for(const [id,make,issuers] of [['loyalty_combined_v2',loyalty,['eshop']],['business_reconciled_v2',business,['marketplace','logistics']]]){
 const dir=`artifacts/${id}`,manifest=JSON.parse(await readFile(`${dir}/manifest.json`)),vk=JSON.parse(await readFile(`${dir}/verification_key.json`));
 const at=Math.floor(Date.now()/1000);const es=issuers.map((issuer,i)=>{const metadata={attestation_id:`benchmark-attestation-${i}`,issuer_id:issuer,key_id:`benchmark-key-${i}`,schema_id:issuer==='eshop'?'loyalty-combined/v2':`${issuer}-ops/v2`,subject_binding:golden.U,business_id:issuer==='eshop'?null:'benchmark-business',period_start:at-365*86400,period_end:at,cutoff_at:at,rules_id:issuer==='eshop'?'loyalty-rules/v2':'ops-rules/v2',cohort_digest:'a'.repeat(64),reconciliation_digest:issuer==='eshop'?null:'b'.repeat(64),issued_at:at,expires_at:at+86400,status_registry_id:'benchmark-only',status_entry_id:`benchmark-status-${i}`};return {metadata,m:hf('metadata/v1',metadata)};});
 const input=await make(id.startsWith('loyalty')?{m_L:es[0].m}:{m_M:es[0].m,m_G:es[1].m});
 const envelopes=es.map((e,i)=>{const envelope={format:'zk-attestation/v2',metadata:e.metadata,metadata_field:e.m,commitment:id.startsWith('loyalty')?input.C_L:i===0?input.C_M:input.C_G};const {privateKey}=generateKeyPairSync('ed25519');return {envelope,signature:sign(null,Buffer.from('ZK-ATTESTATION-V2\n'+jcs(envelope)),privateKey).toString('base64url')};});
 const samples={witness_ms:[],proof_ms:[],verify_ms:[]};let final;
 for(let i=-warmups;i<runs;i++){
  const mem={type:'mem'};const a=performance.now();await wtns.calculate(input,`${dir}/${id}_js/${id}.wasm`,mem);const b=performance.now();const {proof,publicSignals}=await groth16.prove(`${dir}/${id}.zkey`,mem);const c=performance.now();if(!await groth16.verify(vk,publicSignals,proof))throw Error('BENCH_VERIFY_FAILED');const d=performance.now();
  if(i>=0){samples.witness_ms.push(b-a);samples.proof_ms.push(c-b);samples.verify_ms.push(d-c);}final={request_id:'benchmark-request',circuit_id:id,attestations:envelopes,proof,public_signals:publicSignals};
 }
 const files=Object.fromEntries(await Promise.all([`${id}_js/${id}.wasm`,`${id}.zkey`,'verification_key.json'].map(async f=>[f,(await stat(`${dir}/${f}`)).size])));
 report.circuits.push({circuit_id:id,constraints:manifest.constraints,statistics:Object.fromEntries(Object.entries(samples).map(([k,v])=>[k,{median:percentile(v,.5),p95:percentile(v,.95)}])),proof_json_bytes:Buffer.byteLength(JSON.stringify(final.proof)),presentation_json_bytes:Buffer.byteLength(JSON.stringify(final)),artifact_bytes:files,max_rss_kib:process.resourceUsage().maxRSS,samples});
 console.log(id,report.circuits.at(-1).statistics);
}
await mkdir('benchmarks/results',{recursive:true});await writeFile('benchmarks/results/node-v2-independent.json',JSON.stringify(report,null,2));if(globalThis.curve_bn128)await globalThis.curve_bn128.terminate();process.exit(0);
