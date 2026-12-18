import {mkdir,readFile,writeFile,readdir,cp,rm} from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {resolve,basename} from 'node:path';
import {randomBytes} from 'node:crypto';
import * as snarkjs from 'snarkjs';
import {domains,orders} from '../packages/crypto-node/protocol-v2.mjs';
import {hash,P} from '../packages/crypto-node/protocol.mjs';
const root=resolve('.'),stage=resolve(`.tmp/circuit-build-${Date.now()}`);
await mkdir(stage,{recursive:true});
// circom2 WASI Windows: flatten include paths inside an isolated staging tree.
for(const dir of ['circuits','circuits/lib','node_modules/circomlib/circuits']){
 for(const f of await readdir(dir))if(f.endsWith('.circom')){
  const src=(await readFile(`${dir}/${f}`,'utf8')).replace(/include "([^"]+)"/g,(_,p)=>`include "${basename(p)}"`);
  await writeFile(`${stage}/${f}`,src);
 }
}
for(const id of Object.keys(orders)){
 const out=resolve('artifacts',id);try{await readFile(`${out}/manifest.json`);throw Error('V2_ARTIFACT_ALREADY_EXISTS: preserve existing keys');}catch(e){if(e.code!=='ENOENT')throw e;}await mkdir(out,{recursive:true});
 const r=spawnSync(process.execPath,[resolve('node_modules/circom2/cli.js'),`${id}.circom`,'--r1cs','--wasm','--sym','--inspect','-o','.'],{cwd:stage,encoding:'utf8'});
 await writeFile(`${out}/compile.log`,r.stdout+r.stderr);console.log(r.stdout);if(r.status!==0)throw Error(r.stderr);
 for(const f of [`${id}.r1cs`,`${id}.sym`,`${id}_js`])await cp(`${stage}/${f}`,`${out}/${f}`,{recursive:true});
}
if(process.argv.includes('--compile-only'))process.exit(0);
const ceremony=resolve('artifacts/ceremony-v2');await mkdir(ceremony,{recursive:true});
const tau=`${ceremony}/phase2.ptau`;
// Quiet logger: transcript hashes/provenance persist, entropy never logged or written.
const log={info:()=>{},debug:()=>{},error:console.error,warn:console.warn};
console.log('Local demo ceremony: new bn128 power 13, CSPRNG contribution, verify, phase2.');
const curve=await snarkjs.curves.getCurveFromName('bn128');
await snarkjs.powersOfTau.newAccumulator(curve,13,`${ceremony}/initial.ptau`,log);
await snarkjs.powersOfTau.contribute(`${ceremony}/initial.ptau`,`${ceremony}/contributed.ptau`,'zkcommerce-local-demo',randomBytes(64).toString('hex'),log);
if(!await snarkjs.powersOfTau.verify(`${ceremony}/contributed.ptau`,log))throw Error('PTAU_VERIFY');
await snarkjs.powersOfTau.preparePhase2(`${ceremony}/contributed.ptau`,tau,log);
if(!await snarkjs.powersOfTau.verify(tau,log))throw Error('PHASE2_VERIFY');
for(const id of Object.keys(orders)){
 const out=resolve('artifacts',id),r1cs=`${out}/${id}.r1cs`,zkey=`${out}/${id}.zkey`;
 await snarkjs.zKey.newZKey(r1cs,tau,`${out}/initial.zkey`,log);
 await snarkjs.zKey.contribute(`${out}/initial.zkey`,zkey,`${id}-local-demo`,randomBytes(64).toString('hex'),log);
 if(!await snarkjs.zKey.verifyFromR1cs(r1cs,tau,zkey,log))throw Error('ZKEY_VERIFY');
 const vk=await snarkjs.zKey.exportVerificationKey(zkey);await writeFile(`${out}/verification_key.json`,JSON.stringify(vk));
 const sym=await readFile(`${out}/${id}.sym`,'utf8');
 const actual=sym.trim().split(/\r?\n/).map(l=>l.split(',')).filter(l=>+l[1]>0&&+l[1]<=orders[id].length).sort((a,b)=>+a[1]-+b[1]).map(l=>l[3].replace('main.',''));
 if(JSON.stringify(actual)!==JSON.stringify(orders[id]))throw Error('SIGNAL_ORDER '+JSON.stringify(actual));
 const files=[`${id}.r1cs`,`${id}.sym`,`${id}_js/${id}.wasm`,`${id}.zkey`,'verification_key.json'];
 const hashes=Object.fromEntries(await Promise.all(files.map(async f=>[f,hash(await readFile(`${out}/${f}`))])));
 const info=await snarkjs.r1cs.info(r1cs);
 const manifest={circuit_id:id,protocol:'groth16',curve:'bn128',field:P.toString(),circom_version:'2.2.3',circom2:'0.2.23',circomlib:'2.0.5',circomlibjs:'0.1.7',snarkjs:'0.7.6',domains,public_signal_order:orders[id],constraints:info.nConstraints,source_sha256:hash(await readFile(`circuits/${id}.circom`)),library_sha256:hash(await readFile('circuits/lib/checks.circom')),domain_library_sha256:hash(await readFile('circuits/lib/domains_v2.circom')),files:hashes,created_at:new Date().toISOString(),setup:{mode:'SINGLE_MACHINE_DEMO_NOT_PRODUCTION',power:13,ptau_sha256:hash(await readFile(tau)),phase1_contributions:1,phase2_contributions:1,ptau_verified:true,zkey_verified:true}};
 await writeFile(`${out}/manifest.json`,JSON.stringify(manifest,null,2));
 const web=`.local/scenarios-v2/public-artifacts/${id}`;await mkdir(web,{recursive:true});
 for(const f of [...files.filter(x=>!x.endsWith('.sym')&&!x.endsWith('.r1cs')),'manifest.json'])await cp(`${out}/${f}`,`${web}/${basename(f)}`);
 await rm(`${out}/initial.zkey`);console.log(id,manifest.constraints,'constraints; setup verified.');
}
await curve.terminate();process.exit(0);
