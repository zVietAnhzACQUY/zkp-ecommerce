// Independent component check, NOT a browser/latency benchmark. No artifact writes.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {groth16} from 'snarkjs';
import {loyalty,business} from '../../packages/crypto-node/protocol-v2.mjs';
const folder=process.argv[2];if(!folder)throw Error('Provide an experiment result directory');
const report={scope:'Independent real Groth16 checks using existing synthetic input builders and pinned v2 artifacts. Node only, no timings reported; not source-to-issuance/UI acceptance. The wrong verification key is changed only in RAM, retains nPublic and IC length, and uses a valid G1 point. No ceremony or artifact modified.',tool_sha256:createHash('sha256').update(await readFile(new URL(import.meta.url))).digest('hex'),cases:[]};
try{
 for(const [id,make] of [['loyalty_combined_v2',loyalty],['business_reconciled_v2',business]]){
  const manifest=await readFile(`artifacts/${id}/manifest.json`),vkBytes=await readFile(`artifacts/${id}/verification_key.json`),vk=JSON.parse(vkBytes),input=await make();
  const {proof,publicSignals}=await groth16.fullProve(input,`artifacts/${id}/${id}_js/${id}.wasm`,`artifacts/${id}/${id}.zkey`,undefined,undefined,{singleThread:true});
  assert(await groth16.verify(vk,publicSignals,proof));
  const wrong=structuredClone(vk);wrong.vk_alpha_1=structuredClone(vk.IC[0]);assert.notDeepEqual(wrong.vk_alpha_1,vk.vk_alpha_1);assert.equal(wrong.nPublic,vk.nPublic);assert.equal(wrong.IC.length,vk.IC.length);
  const observed=await groth16.verify(wrong,publicSignals,proof);assert.equal(observed,false);
  report.cases.push({circuit_id:id,manifest_sha256:createHash('sha256').update(manifest).digest('hex'),verification_key_sha256:createHash('sha256').update(vkBytes).digest('hex'),same_public_signal_count:true,control_valid:true,wrong_vk_expected:false,wrong_vk_observed:observed,passed:true});
 }
 await writeFile(resolve(folder,'verification-key-check.json'),JSON.stringify(report,null,2));console.log('Two valid controls and two wrong-VK/same-signal-count real Groth16 checks passed; no artifacts modified.');
}finally{if(globalThis.curve_bn128)await globalThis.curve_bn128.terminate();}
