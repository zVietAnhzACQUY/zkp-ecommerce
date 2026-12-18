// Same issued dataset/context. RAM-only comparison; never a product verifier endpoint.
import {createPrivateKey,createPublicKey,sign,verify} from 'node:crypto';
import {readFile,appendFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {groth16} from 'snarkjs';
import {jcs} from '../../packages/crypto-node/protocol.mjs';
export async function compare(scenario,baseline,registry,out){
 const {vault,presentation}=baseline,issuers=scenario==='loyalty'?['eshop']:['marketplace','logistics'];
 const bundles=issuers.map(i=>vault.bundles.find(b=>b.envelope.metadata.issuer_id===i));
 const all=Object.assign({},...bundles.map(b=>b.opening));
 const conditions=scenario==='loyalty'?
  [{spending_ok:BigInt(all.spending)>=5000000n,completed_ok:BigInt(all.completed)>=10n,cancellation_ok:BigInt(all.total)>0n&&10000n*BigInt(all.cancelled)<=500n*BigInt(all.total),source_counts_valid:BigInt(all.completed)+BigInt(all.cancelled)<=BigInt(all.total)}]:
  [{total_min_ok:BigInt(all.t)>=100n,cancellation_ok:10000n*BigInt(all.c)<=300n*BigInt(all.t),source_counts_valid:BigInt(all.c)+BigInt(all.h_o)<=BigInt(all.t),handover_reconciled:all.h_o===all.h}, {handover_min_ok:BigInt(all.h)>=100n,delivery_ok:10000n*BigInt(all.d)>=9500n*BigInt(all.h),source_counts_valid:BigInt(all.d)<=BigInt(all.h),handover_reconciled:all.h_o===all.h}];
 const raw=scenario==='loyalty'?[Object.fromEntries(['spending','completed','cancelled','total'].map(k=>[k,all[k]]))]:[{t:all.t,c:all.c,h_o:all.h_o},{h:all.h,d:all.d}];
 const keypairs=[];
 for(const b of bundles){const kid=b.envelope.metadata.key_id,key=registry.find(k=>k.id===kid);if(!key)throw Error('Unknown source signing key');const privateKey=createPrivateKey({key:await readFile(resolve(process.env.KEY_DIRECTORY,kid+'.pem')),passphrase:process.env.KEY_PASSPHRASE});keypairs.push({privateKey,publicKey:createPublicKey(privateKey)});}
 const vk=JSON.parse(await readFile(`artifacts/${presentation.circuit_id}/verification_key.json`));
 const report={scenario,scope:'Source Ed25519 signing and verifier-side crypto/condition evaluation in Node RAM on the same actually issued v2 dataset. Canonical bytes and fixed-policy source predicates are prepared before timing; serialization size only, not serialization time. No DB/status/auth/network/issuance scheduling. All modes carry the original full signed context/ID/status metadata; two independent source keys in B2B. Separate from browser/HTTP timings.',warmups:3,runs:30,policy_id:scenario==='loyalty'?'loyalty-combined-5m-10-5-v2':'operations-reconciled-95-3-v2',modes:[]};
 for(const mode of ['signed-raw','signed-fixed-policy','zkp']){
  const bodies=bundles.map((b,i)=>mode==='zkp'?b.envelope:{format:'experiment-'+mode+'/v2',metadata:b.envelope.metadata,policy_id:report.policy_id,policy_version:2,attributes:mode==='signed-raw'?raw[i]:conditions[i]});
  const bytes=bodies.map(b=>Buffer.from(mode==='zkp'?'ZK-ATTESTATION-V2\n'+jcs(b):'EXPERIMENT-COMPARISON-V2\n'+jcs(b)));
  let size;const samples=[];
  for(let trial=-report.warmups;trial<report.runs;trial++){
   const t=performance.now(),signatures=bytes.map((b,i)=>sign(null,b,keypairs[i].privateKey));const signedAt=performance.now();
   for(let i=0;i<bytes.length;i++)if(!verify(null,bytes[i],keypairs[i].publicKey,signatures[i]))throw Error('Real Ed25519 baseline failed');
   if(mode==='zkp'){if(!await groth16.verify(vk,presentation.public_signals,presentation.proof))throw Error('Real Groth16 comparison failed');}
   else if(mode==='signed-fixed-policy'){
    if(!bodies.every(b=>Object.values(b.attributes).every(x=>x===true))||bodies.some(b=>b.policy_id!==report.policy_id||b.policy_version!==2)||bodies.some(b=>b.metadata.reconciliation_digest!==bodies[0].metadata.reconciliation_digest))throw Error('Fixed-policy verifier failed');
   }else{
    const v=Object.assign({},...bodies.map(b=>b.attributes));const ok=scenario==='loyalty'?BigInt(v.spending)>=5000000n&&BigInt(v.completed)>=10n&&BigInt(v.total)>0n&&BigInt(v.completed)+BigInt(v.cancelled)<=BigInt(v.total)&&10000n*BigInt(v.cancelled)<=500n*BigInt(v.total):v.h_o===v.h&&BigInt(v.t)>=100n&&BigInt(v.h)>=100n&&BigInt(v.c)+BigInt(v.h)<=BigInt(v.t)&&BigInt(v.d)<=BigInt(v.h)&&10000n*BigInt(v.d)>=9500n*BigInt(v.h)&&10000n*BigInt(v.c)<=300n*BigInt(v.t);if(!ok)throw Error('Raw verifier failed');
   }
   const end=performance.now();
   const payload=mode==='zkp'?presentation:{statements:bodies.map((body,i)=>({body,signature:signatures[i].toString('base64url')}))};
   size=Buffer.byteLength(JSON.stringify(payload));const row={scenario,mode,trial,warmup:trial<0,source_sign_ms:signedAt-t,verifier_crypto_and_policy_ms:end-signedAt,payload_json_bytes:size,status:'ok'};
   await appendFile(resolve(out,'comparison-samples.jsonl'),JSON.stringify(row)+'\n');samples.push(row);
  }
  report.modes.push({mode,source_signatures:bundles.length,disclosed_attributes:mode==='zkp'?[]:bodies.map(b=>Object.keys(b.attributes)),payload_json_bytes:size,raw_samples:samples.length,policy_flexibility:mode==='signed-fixed-policy'?'Only this signed policy; new policy needs reissuance':mode==='signed-raw'?'Can evaluate other policies using disclosed raw data':'Only implemented/allowlisted relations and policies; not arbitrary policies',privacy_limit:'Subject/context/credential or statement IDs and signatures remain linkable; fixed-policy decisions also disclose a predicate.'});
 }
 // Wrong VK is an independent real-crypto check, with no mutation of pinned files.
 const other=scenario==='loyalty'?'business_reconciled_v2':'loyalty_combined_v2';let wrongKey='rejected';try{if(await groth16.verify(JSON.parse(await readFile(`artifacts/${other}/verification_key.json`)),presentation.public_signals,presentation.proof))wrongKey='ACCEPTED_UNEXPECTEDLY';}catch{wrongKey='rejected-by-key-signal-schema';}
 if(wrongKey==='ACCEPTED_UNEXPECTEDLY')throw Error(wrongKey);report.wrong_verification_key_check=wrongKey;
 await writeFile(resolve(out,'comparison-'+scenario+'.json'),JSON.stringify(report,null,2));
}
