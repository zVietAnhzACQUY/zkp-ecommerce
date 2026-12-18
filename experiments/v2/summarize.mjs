import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
const out=process.env.EXPERIMENT_OUTPUT;if(!out)throw Error('Experiment output required');
async function jsonl(name){try{return (await readFile(resolve(out,name),'utf8')).trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);}catch(e){if(e.code==='ENOENT')return [];throw e;}}
function stats(values){const a=values.filter(Number.isFinite).sort((a,b)=>a-b);return {n:a.length,median:a.length?a[Math.ceil(.5*a.length)-1]:null,p95:a.length?a[Math.ceil(.95*a.length)-1]:null};}
const samples=await jsonl('browser-samples.jsonl'),back=await jsonl('backend-timings.jsonl'),comparison=await jsonl('comparison-samples.jsonl');
const privacy=JSON.parse(await readFile(resolve(out,'privacy-observation.json'),'utf8'));
for(const sample of samples){const rows=back.filter(r=>r.sample===sample.id);sample.backend_crypto_rpc_ms=rows.length===1?rows[0].backend_crypto_rpc_ms:null;sample.backend_timing_rows=rows.length;const size=privacy.records.find(r=>r.direction==='http-sizes'&&r.sample===sample.id);sample.http_request_body_bytes=size?.requestBodySize??null;sample.http_request_headers_bytes=size?.requestHeadersSize??null;sample.http_content_encoding=size?.content_encoding??null;}
const summary={percentile:'Nearest rank ceil(p*n), p95 for n=5 cold is the maximum; small samples are descriptive only.',browser:[],ram_comparison:[]};
for(const scenario of ['loyalty','business'])for(const cache of ['cold','warm']){
 const all=samples.filter(r=>r.scenario===scenario&&r.cache===cache),measured=all.filter(r=>!r.warmup),good=measured.filter(r=>r.status==='ok');
 const fields=['claim_to_acceptance_ms','orchestrated_request_creation_to_acceptance_ms','presentation_post_response_ms','handler_verify_ms','backend_crypto_rpc_ms','proof_json_bytes','public_signals_json_bytes','presentation_json_bytes'];
 const phase=['prepare_input_ms','manifest_fetch_parse_ms','artifact_phase_ms','witness_ms','groth16_prove_ms','worker_total_ms'];
 summary.browser.push({scenario,cache,warmups_recorded:all.filter(r=>r.warmup).length,attempts:measured.length,successes:good.length,failures:measured.filter(r=>r.status!=='ok').length,statistics:{...Object.fromEntries(fields.map(f=>[f,stats(good.map(r=>r[f]))])),...Object.fromEntries(phase.map(f=>[f,stats(good.map(r=>r.metrics?.[f]))]))},artifact_transfer_samples:good.map(r=>({sample:r.id,files:r.metrics.artifacts.map(a=>({file:a.file,transfer_size:a.transfer_size,encoded_body_size:a.encoded_body_size,decoded_body_bytes:a.decoded_body_bytes,content_encoding:a.content_encoding}))}))});
}
for(const scenario of ['loyalty','business'])for(const mode of ['signed-raw','signed-fixed-policy','zkp']){const rows=comparison.filter(r=>r.scenario===scenario&&r.mode===mode&&!r.warmup);summary.ram_comparison.push({scenario,mode,attempts:rows.length,failures:rows.filter(r=>r.status!=='ok').length,source_sign_ms:stats(rows.map(r=>r.source_sign_ms)),verifier_crypto_and_policy_ms:stats(rows.map(r=>r.verifier_crypto_and_policy_ms)),payload_json_bytes:stats(rows.map(r=>r.payload_json_bytes))});}
const q=v=>'"'+String(v??'').replaceAll('"','""')+'"';
async function csv(name,rows){const columns=[...new Set(rows.flatMap(Object.keys))];await writeFile(resolve(out,name),[columns.map(q).join(','),...rows.map(row=>columns.map(c=>q(typeof row[c]==='object'?JSON.stringify(row[c]):row[c])).join(','))].join('\n')+'\n');}
await writeFile(resolve(out,'browser-samples.json'),JSON.stringify(samples,null,2));await writeFile(resolve(out,'summary.json'),JSON.stringify(summary,null,2));
await csv('browser-samples.csv',samples.map(({metrics,...r})=>({...r,...metrics,artifacts:metrics?.artifacts})));
await csv('comparison-samples.csv',comparison);
const source=JSON.parse(await readFile(resolve(out,'source-observations.json'),'utf8')),ui=JSON.parse(await readFile(resolve(out,'ui-observations.json'),'utf8')),attacks=JSON.parse(await readFile(resolve(out,'adversarial-observations.json'),'utf8'));
await csv('source-observations.csv',source);await csv('ui-observations.csv',ui);await csv('adversarial-observations.csv',attacks);
let md='# Kết quả đo trực tiếp\n\nSố liệu ms; median / p95 nearest rank. Các bảng browser và RAM có phạm vi khác nhau, không dùng để suy ra tốc độ toàn hành trình tương đối.\n\n';
md+='| Kịch bản | Cache | N đạt / thử | Artifact | Witness | Groth16 prove | Backend crypto RPC | Claim → acceptance | Payload JSON bytes |\n| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |\n';
const fmt=s=>s.n?`${s.median.toFixed(2)} / ${s.p95.toFixed(2)}`:'chưa có';
for(const r of summary.browser){const s=r.statistics;md+=`| ${r.scenario} | ${r.cache} | ${r.successes}/${r.attempts} | ${fmt(s.artifact_phase_ms)} | ${fmt(s.witness_ms)} | ${fmt(s.groth16_prove_ms)} | ${fmt(s.backend_crypto_rpc_ms)} | ${fmt(s.claim_to_acceptance_ms)} | ${fmt(s.presentation_json_bytes)} |\n`;}
md+='\n## Đối chứng trong RAM (Node)\n\n| Kịch bản | Phương án | N | Ký nguồn ms | Verify + policy ms | JSON bytes |\n| --- | --- | ---: | ---: | ---: | ---: |\n';
for(const r of summary.ram_comparison)md+=`| ${r.scenario} | ${r.mode} | ${r.attempts} | ${fmt(r.source_sign_ms)} | ${fmt(r.verifier_crypto_and_policy_ms)} | ${fmt(r.payload_json_bytes)} |\n`;
md+=`\nNguồn: ${source.length} ca adapter; UI: ${ui.length} ca; từ chối/atomicity: ${attacks.length} quan sát. Mỗi lần lỗi và warm-up vẫn nằm trong JSONL/CSV. Không có số đo điện thoại vật lý.\n`;
await writeFile(resolve(out,'summary.md'),md);console.log('Wrote raw CSV/JSON, nearest-rank median/p95 and summary tables.');
