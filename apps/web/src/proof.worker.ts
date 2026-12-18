/// <reference lib="webworker" />
import {buildPoseidon} from '@zk/poseidon';
import {groth16} from 'snarkjs';
import {hf,hex,randomField,type Vault} from './crypto';
let p:any;
async function pose(xs:string[]){p??=await buildPoseidon();return p.F.toString(p(xs.map(BigInt)));}
self.onmessage=async(e:MessageEvent)=>{try{
 const {op,value}=e.data;
 if(op==='create'){
  const s=randomField();const U=await pose([await hf('domain/v1','holder/v1'),s]);self.postMessage({result:{s,U,bundles:[]}});return;
 }
 if(op!=='prove')throw Error('Thao tác không được hỗ trợ.');
 const {vault,request:R,q}=value as {vault:Vault;request:any;q:string};
 const allowed:any={gold:{minimum_spending:5000000},platinum:{minimum_spending:20000000},'operations-95-3':{delivery_min_bps:9500,cancel_max_bps:300,min_total:100,min_shipped:100},'loyalty-combined-5m-10-5-v2':{minimum_spending:5000000,minimum_completed_orders:10,maximum_cancellation_bps:500},'operations-reconciled-95-3-v2':{delivery_min_bps:9500,cancel_max_bps:300,min_total:100,min_shipped:100}};
 if(!allowed[R.policy_id]||canonicalizeParams(allowed[R.policy_id])!==canonicalizeParams(R.policy_parameters)||R.policy_version!==(R.policy_id.endsWith('-v2')?2:1))throw Error('Chính sách chưa được ví cho phép.');
 if(!['http://localhost:5179/api/presentations','http://localhost:5313/api/presentations','http://localhost:5317/api/presentations'].includes(R.audience)||R.expires_at<=Date.now()/1000||q!==await hf('verification-request/v1',R))throw Error('Yêu cầu sai ngữ cảnh hoặc hết hạn.');
 const loyalty=R.scenario==='loyalty',v2=R.policy_version===2;const id=v2?(loyalty?'loyalty_combined_v2':'business_reconciled_v2'):(loyalty?'loyalty_threshold_v1':'business_operations_v1');if(R.circuit_id!==id)throw Error('Loại xác minh này chưa được hỗ trợ.');
 const issuers=loyalty?['eshop']:['marketplace','logistics'];
 const bundles=issuers.map(issuer=>[...vault.bundles].reverse().find(b=>b.envelope.metadata.schema_id===(v2?(issuer==='eshop'?'loyalty-combined/v2':issuer+'-ops/v2'):(issuer==='eshop'?'loyalty-spending/v1':issuer+'-ops/v1'))&&b.envelope.metadata.issuer_id===issuer&&b.envelope.metadata.subject_binding===vault.U&&b.envelope.metadata.expires_at>Date.now()/1000&&(loyalty||(b.envelope.metadata.business_id===R.expected_business_id&&b.envelope.metadata.period_start===R.expected_period.period_start&&b.envelope.metadata.period_end===R.expected_period.period_end))));
 if(bundles.some(x=>!x))throw Error('Ví chưa có đủ xác nhận phù hợp. Hãy yêu cầu cấp bản mới, đúng chương trình và kỳ.');
 const bs=bundles as NonNullable<typeof bundles[number]>[];
 if(!loyalty)for(const key of ['business_id','subject_binding','period_start','period_end','cutoff_at','cohort_digest','rules_id',...(v2?['reconciliation_digest']:[])])if(bs[0].envelope.metadata[key]!==bs[1].envelope.metadata[key])throw Error('Hai nguồn chưa xác nhận cùng kỳ và danh sách đơn.');
 for(const b of bs)if(b.envelope.metadata_field!==await hf('metadata/v1',b.envelope.metadata))throw Error('Thông tin xác nhận đã bị thay đổi.');
 const input:any={s:vault.s,U:vault.U,q,...Object.fromEntries(Object.entries(R.policy_parameters).map(([k,v])=>[k,String(v)]))};
 if(loyalty){const b=bs[0];if(BigInt(b.opening.spending)<BigInt(R.policy_parameters.minimum_spending))throw Error('Chưa đủ điều kiện. Không có dữ liệu riêng nào được gửi cho đối tác.');if(v2){const {completed,cancelled,total}=b.opening;if(BigInt(completed)<BigInt(R.policy_parameters.minimum_completed_orders)||BigInt(total)===0n||BigInt(completed)+BigInt(cancelled)>BigInt(total)||10000n*BigInt(cancelled)>BigInt(R.policy_parameters.maximum_cancellation_bps)*BigInt(total))throw Error('Chưa đủ điều kiện chương trình. Không có số liệu riêng được gửi cho đối tác.');Object.assign(input,{completed,cancelled,total});}Object.assign(input,{spending:b.opening.spending,r_L:b.opening.r,C_L:b.envelope.commitment,m_L:b.envelope.metadata_field});}
 else{const [m,g]=bs;const {t,c}=m.opening;const {h,d}=g.opening;
  if(10000n*BigInt(d)<BigInt(R.policy_parameters.delivery_min_bps)*BigInt(h)||10000n*BigInt(c)>BigInt(R.policy_parameters.cancel_max_bps)*BigInt(t))throw Error('Chưa đủ điều kiện vận hành. Không gửi các bộ đếm cho đối tác.');
  if(v2){if(m.opening.h_o!==h)throw Error('Hai xác nhận chưa thống nhất số đơn bàn giao. Hãy yêu cầu đối soát lại.');Object.assign(input,{h_o:m.opening.h_o});}Object.assign(input,{t,c,h,d,r_M:m.opening.r,r_G:g.opening.r,C_M:m.envelope.commitment,C_G:g.envelope.commitment,m_M:m.envelope.metadata_field,m_G:g.envelope.metadata_field});}
 const dir=`/artifacts/${id}`;const manifest=await (await fetch(`${dir}/manifest.json`)).json();
 async function artifact(file:string){const res=await fetch(`${dir}/${file}`);if(!res.ok)throw Error('Dữ liệu xác minh chưa sẵn sàng. Vui lòng thử lại sau.');const bytes=await res.arrayBuffer();const expected=manifest.files[file]??manifest.files[`${id}_js/${file}`];if(hex(await crypto.subtle.digest('SHA-256',bytes))!==expected)throw Error('Dữ liệu xác minh không khớp phiên bản được cho phép.');return new Uint8Array(bytes);}
 const wasm=await artifact(`${id}.wasm`),zkey=await artifact(`${id}.zkey`);const begin=performance.now();
 const {proof,publicSignals}=await groth16.fullProve(input,wasm,zkey,undefined,undefined,{singleThread:true});
 self.postMessage({result:{presentation:{request_id:R.request_id,circuit_id:id,attestations:bs.map(({envelope,signature})=>({envelope,signature})),proof,public_signals:publicSignals},proof_ms:Math.round(performance.now()-begin)}});
}catch(err){self.postMessage({error:err instanceof Error&&/[^\x00-\x7F]/.test(err.message)?err.message:'Không thể tạo bằng chứng. Kiểm tra xác nhận còn hiệu lực và thử lại.'});}};
function canonicalizeParams(v:any){return JSON.stringify(Object.entries(v).sort(([a],[b])=>a.localeCompare(b)));}
