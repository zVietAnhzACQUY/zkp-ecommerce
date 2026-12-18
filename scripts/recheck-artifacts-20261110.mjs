// Compile to a new evidence directory; verify existing keys; never run a ceremony.
import {mkdir,readFile,writeFile,readdir} from 'node:fs/promises';
import {resolve,basename} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {zKey} from 'snarkjs';
const out=resolve('.local/recheck-20261110'),stage=resolve(out,'compile');await mkdir(stage,{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex'),report={at:new Date().toISOString(),dependencies:{},circuits:[]};
for(const dir of ['circuits','circuits/lib','node_modules/circomlib/circuits'])for(const f of await readdir(dir))if(f.endsWith('.circom')){const raw=await readFile(`${dir}/${f}`);report.dependencies[`${dir}/${f}`]=hash(raw);await writeFile(`${stage}/${f}`,raw.toString().replace(/include "([^"]+)"/g,(_,p)=>`include "${basename(p)}"`));}
for(const id of ['loyalty_combined_v2','business_reconciled_v2']){
 const r=spawnSync(process.execPath,[resolve('node_modules/circom2/cli.js'),id+'.circom','--r1cs','--wasm','--sym','--inspect','-o','.'],{cwd:stage,encoding:'utf8'});await writeFile(`${out}/${id}-compile.log`,r.stdout+r.stderr);if(r.status)throw Error('Compile failed');
 const files={};for(const f of [id+'.r1cs',id+'.sym',`${id}_js/${id}.wasm`])files[f]={compiled:hash(await readFile(`${stage}/${f}`)),existing:hash(await readFile(`artifacts/${id}/${f}`))};
 const verified=await zKey.verifyFromR1cs(`${stage}/${id}.r1cs`,'artifacts/ceremony-v2/phase2.ptau',`artifacts/${id}/${id}.zkey`);
 const exported=await zKey.exportVerificationKey(`artifacts/${id}/${id}.zkey`),existing=JSON.parse(await readFile(`artifacts/${id}/verification_key.json`));
 const item={id,files,zkey_matches_recompiled_r1cs:verified,exported_vk_matches:JSON.stringify(exported)===JSON.stringify(existing)};report.circuits.push(item);console.log(JSON.stringify(item));
}
await writeFile(`${out}/source-artifact.json`,JSON.stringify(report,null,2));process.exit(0);
