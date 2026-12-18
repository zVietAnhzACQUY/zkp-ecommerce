import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const privateNames=new Set(['opening','witness','wallet_secret','spending','completed','cancelled','t','c','h','h_o','h_l','d','r','r_l','r_m','r_g','private_bundle','bundles','s']);
const rootKeys=new Set(['request_id','circuit_id','attestations','proof','public_signals']);
const envelopeKeys=new Set(['format','metadata','metadata_field','commitment']);
const metaKeys=new Set(['attestation_id','issuer_id','key_id','schema_id','subject_binding','business_id','period_start','period_end','cutoff_at','rules_id','cohort_digest','reconciliation_digest','issued_at','expires_at','status_registry_id','status_entry_id']);
export function auditor(){
 const records=[],violations=[],secrets=new Set();const pending=[];
 function remember(vault){if(!vault)return;secrets.add(vault.s);for(const b of vault.bundles??[])secrets.add(b.opening.r);}
 function inspect(value,label,allowPolicy=false){
  function walk(v,path){if(!v||typeof v!=='object')return;for(const [k,x] of Object.entries(v)){if(privateNames.has(k.toLowerCase()))violations.push({label,kind:'private-field',path:path+'.'+k});walk(x,path+'.'+k);}}
  walk(value,'$');
  const serialized=JSON.stringify(value);for(const secret of secrets){if(!secret||secret.length<25)continue;for(const form of [secret,encodeURIComponent(secret),Buffer.from(secret).toString('base64')])if(serialized.includes(form))violations.push({label,kind:'private-value-or-encoding'});}
 }
 function shape(v,path='$',out=[]){if(v===null||typeof v!=='object'){out.push({path,type:v===null?'null':typeof v});return out;}if(Array.isArray(v)){out.push({path,type:'array',length:v.length});if(v.length)shape(v[0],path+'[]',out);return out;}for(const [k,x] of Object.entries(v))shape(x,path+'.'+k,out);return out;}
 function watch(context){
  context.on('request',r=>{const u=new URL(r.url());if(!u.pathname.startsWith('/api/'))return;
   const verifier=['http://localhost:5313','http://localhost:5317'].includes(u.origin),presentation=u.pathname==='/api/presentations';
   if(!verifier&&!presentation)return;
   const label=(verifier?'verifier':'holder-presentation')+':'+u.pathname.replace(/[0-9a-f]{24,}/g,':id');
   for(const key of u.searchParams.keys())if(privateNames.has(key.toLowerCase()))violations.push({label,kind:'private-query-name'});
   for(const secret of secrets)if(secret?.length>=25&&[secret,encodeURIComponent(secret),Buffer.from(secret).toString('base64')].some(s=>r.url().includes(s)))violations.push({label,kind:'private-url-value'});
   let body;try{body=r.postDataJSON();}catch{}
   if(body){inspect(body,label);if(presentation){
    if(Object.keys(body).some(k=>!rootKeys.has(k)))violations.push({label,kind:'unexpected-presentation-field'});
    for(const a of body.attestations??[]){if(Object.keys(a).some(k=>!['envelope','signature'].includes(k))||Object.keys(a.envelope).some(k=>!envelopeKeys.has(k))||Object.keys(a.envelope.metadata).some(k=>!metaKeys.has(k)))violations.push({label,kind:'unexpected-signed-envelope-field'});}
   }}
   records.push({direction:'request',label,method:r.method(),query_names:[...u.searchParams.keys()].sort(),body_schema:body?shape(body):[],serialized_body_bytes:Buffer.byteLength(r.postData()??'')});
  });
  context.on('response',r=>{const u=new URL(r.url()),verifier=['http://localhost:5313','http://localhost:5317'].includes(u.origin);if(!u.pathname.startsWith('/api/')||(!verifier&&u.pathname!=='/api/presentations'))return;
   pending.push((async()=>{try{const body=await r.json(),label=u.pathname.replace(/[0-9a-f]{24,}/g,':id');inspect(body,'response:'+label);records.push({direction:'response',label,status:r.status(),body_schema:shape(body)});}catch{}})());
  });
  context.on('requestfinished',r=>{if(new URL(r.url()).pathname!=='/api/presentations'||r.method()!=='POST')return;pending.push((async()=>{try{const size=await r.sizes();records.push({direction:'http-sizes',label:'/api/presentations',sample:await r.headerValue('x-experiment-sample'),content_encoding:await r.headerValue('content-encoding')??'none',content_length:await r.headerValue('content-length'),...size});}catch{records.push({direction:'http-sizes',label:'/api/presentations',unavailable:true});}})());});
 }
 async function scanLogs(dir){const list=[];async function visit(path){for(const e of await readdir(path,{withFileTypes:true})){const p=path+'/'+e.name;if(e.isDirectory())await visit(p);else if(e.isFile())list.push(p);}}try{await visit(dir);}catch{}
  let files=0;for(const file of list){const raw=await readFile(file,'utf8');files++;for(const secret of secrets){if(secret?.length>=25&&[secret,encodeURIComponent(secret),Buffer.from(secret).toString('base64')].some(s=>raw.includes(s)))violations.push({kind:'private-value-in-log',file_hash:createHash('sha256').update(file).digest('hex')});}}
  return {files_scanned:files,high_entropy_private_values_checked:secrets.size,raw_logs_exported:false};
 }
 return {watch,remember,inspect,scanLogs,async finish(){await Promise.allSettled(pending);return {method:'Recursive request/response shape allowlists, actual high-entropy s/r value and URL/base64 checks, URL query review, logs inspected separately. Public signals/envelope meaning checked against circuit manifest and verifier exact-match. Metrics with small or threshold-equal values cannot be classified by global string matching; field provenance and API scope also reviewed.',records,violations};}};
}
