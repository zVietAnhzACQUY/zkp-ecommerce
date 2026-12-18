import {test,after} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {groth16} from 'snarkjs';
import {loyalty,business,golden} from './inputs.mjs';
import {hf,pose,domains,field,P} from '../packages/crypto-node/protocol.mjs';
after(async()=>{if(globalThis.curve_bn128)await globalThis.curve_bn128.terminate();});
test('canonical/hash/Poseidon golden vectors',async()=>{assert.equal(hf('metadata/v1',golden.canonical.value),golden.canonical.m);assert.equal(await pose([domains['holder/v1'],golden.s]),golden.U);assert.throws(()=>field(P.toString()));assert.throws(()=>field('01'));assert.throws(()=>field('-1'));});
for(const [id,make] of [['loyalty_threshold_v1',loyalty],['business_operations_v1',business]])test(id+' real Groth16 and every public signal tampered',async()=>{
 const input=await make();const dir=`artifacts/${id}`;const vk=JSON.parse(await readFile(`${dir}/verification_key.json`));
 const {proof,publicSignals}=await groth16.fullProve(input,`${dir}/${id}_js/${id}.wasm`,`${dir}/${id}.zkey`);
 assert(await groth16.verify(vk,publicSignals,proof));assert.equal(publicSignals[0],golden.B);
 for(let i=0;i<publicSignals.length;i++){const bad=[...publicSignals];bad[i]=((BigInt(bad[i])+1n)%P).toString();assert.equal(await groth16.verify(vk,bad,proof),false,`tampered index ${i}`);}
 console.log(id,JSON.stringify(proof).length,'proof bytes');
});
