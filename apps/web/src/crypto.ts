import canonicalize from 'canonicalize';
export const P=21888242871839275222246405745257275088548364400416034343698204186575808495617n;
export const utf8=(s:string)=>new TextEncoder().encode(s);
export const hex=(b:ArrayBuffer)=>Array.from(new Uint8Array(b)).map(v=>v.toString(16).padStart(2,'0')).join('');
export async function hf(label:string,v:unknown){const b=await crypto.subtle.digest('SHA-256',utf8(label+'\0'+canonicalize(v)));return(BigInt('0x'+hex(b))%P).toString();}
export function randomField(){for(;;){const v=crypto.getRandomValues(new Uint8Array(32));const n=BigInt('0x'+hex(v.buffer));if(n>0n&&n<P)return n.toString();}}
export type Bundle={envelope:{format:string;metadata:Record<string,any>;commitment:string;metadata_field:string};signature:string;opening:Record<string,string>};
export type Vault={s:string;U:string;bundles:Bundle[]};
export function workerCall(op:string,value:unknown):Promise<any>{return new Promise((resolve,reject)=>{const w=new Worker(new URL('./proof.worker.ts',import.meta.url),{type:'module'});const timer=setTimeout(()=>{w.terminate();reject(Error('Tạo bằng chứng quá thời gian. Hãy thử lại.'));},180000);w.onmessage=e=>{clearTimeout(timer);w.terminate();e.data.error?reject(Error(e.data.error)):resolve(e.data.result);};w.onerror=()=>{clearTimeout(timer);w.terminate();reject(Error('Không tải được công cụ xác minh. Vui lòng tải lại ví.'));};w.postMessage({op,value});});}
