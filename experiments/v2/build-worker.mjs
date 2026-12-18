// Instrument a copy, never the product Worker or any proving artifact.
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {build} from 'vite';
const root=resolve('.local/experiments-v2-build');await mkdir(root,{recursive:true});
let source=await readFile('apps/web/src/proof.worker.ts','utf8');
const originalHash=createHash('sha256').update(source).digest('hex');
function change(from,to){if(source.split(from).length!==2)throw Error('Worker instrumentation anchor changed: '+from.slice(0,50));source=source.replace(from,to);}
change("import {groth16} from 'snarkjs';","import {groth16,wtns} from 'snarkjs';");
change("from './crypto';","from '../../apps/web/src/crypto';");
change('const {vault,request:R,q}=value','const entered=performance.now();const metrics:any={artifacts:[]};const {vault,request:R,q}=value');
change('const dir=`/artifacts/${id}`;const manifest=await (await fetch(`${dir}/manifest.json`)).json();',
 'metrics.prepare_input_ms=performance.now()-entered;const artifactStart=performance.now();const dir=`/artifacts/${id}`;const manifestStart=performance.now();const manifest=await (await fetch(`${dir}/manifest.json`)).json();metrics.manifest_fetch_parse_ms=performance.now()-manifestStart;');
change('const res=await fetch(`${dir}/${file}`);','const fetchStart=performance.now();const res=await fetch(`${dir}/${file}`);');
change("const bytes=await res.arrayBuffer();const expected=", "const bytes=await res.arrayBuffer();const fetchMs=performance.now()-fetchStart;const hashStart=performance.now();const expected=");
change('return new Uint8Array(bytes);','const timing=performance.getEntriesByName(res.url).at(-1) as PerformanceResourceTiming|undefined;metrics.artifacts.push({file,fetch_body_ms:fetchMs,integrity_ms:performance.now()-hashStart,decoded_body_bytes:bytes.byteLength,transfer_size:timing?.transferSize??null,encoded_body_size:timing?.encodedBodySize??null,content_encoding:res.headers.get("content-encoding")});return new Uint8Array(bytes);');
change('const {proof,publicSignals}=await groth16.fullProve(input,wasm,zkey,undefined,undefined,{singleThread:true});',
 'metrics.artifact_phase_ms=begin-artifactStart;const witness={type:"mem"};const witnessStart=performance.now();await wtns.calculate(input,wasm,witness);metrics.witness_ms=performance.now()-witnessStart;const proveStart=performance.now();const {proof,publicSignals}=await groth16.prove(zkey,witness,undefined,{singleThread:true});metrics.groth16_prove_ms=performance.now()-proveStart;metrics.worker_total_ms=performance.now()-entered;');
change('proof_ms:Math.round(performance.now()-begin)', 'proof_ms:Math.round(performance.now()-begin),experiment_metrics:metrics');
await writeFile(resolve(root,'source.ts'),source);
await build({configFile:false,resolve:{alias:{'@zk/poseidon':resolve('node_modules/circomlibjs/src/poseidon_wasm.js')}},build:{target:'es2022',outDir:resolve(root,'bundle'),emptyOutDir:true,minify:true,lib:{entry:resolve(root,'source.ts'),formats:['es'],fileName:()=> 'measured-worker.mjs'},rollupOptions:{output:{inlineDynamicImports:true}}}});
const bytes=await readFile(resolve(root,'bundle/measured-worker.mjs'));
await writeFile(resolve(root,'instrumentation.json'),JSON.stringify({product_worker_source_sha256:originalHash,instrumented_source_sha256:createHash('sha256').update(source).digest('hex'),bundle_sha256:createHash('sha256').update(bytes).digest('hex'),method:'Copy of product v2 input/manifest guards. snarkjs fullProve decomposed exactly as installed groth16_fullprove.js: wtns.calculate then groth16.prove singleThread. HTTP cache remains enabled; no Playwright request routing.'},null,2));
