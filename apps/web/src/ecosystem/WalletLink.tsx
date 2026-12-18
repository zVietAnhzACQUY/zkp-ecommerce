import React,{useEffect,useRef,useState} from 'react';
import {api,ApiError,type Row} from '../product/api';
import {Feedback,useAction} from '../product/CommerceApp';
import {Icon} from './Icon';
export const WALLET_ORIGIN='http://localhost:5314';
function readHandoff(key:string):Row|null{try{const r=JSON.parse(sessionStorage.getItem(key)??'null');if(!r||typeof r.id!=='string'||typeof r.state!=='string')return null;const url=new URL(r.url);return url.origin===WALLET_ORIGIN&&url.pathname==='/handoff'&&url.searchParams.get('id')===r.id&&url.searchParams.get('state')===r.state?r:null;}catch{return null;}}
export function WalletLink({quoteId,onReturn}:{quoteId?:string;onReturn?:()=>Promise<void>}){
 const a=useAction();const key='wallet-handoff:'+(quoteId??'credential');
 const [handoff,setHandoff]=useState<Row|null>(()=>readHandoff(key));
 const popup=useRef<Window|null>(null);
 const [blocked,setBlocked]=useState(false);
 function clear(){setBlocked(false);sessionStorage.removeItem(key);setHandoff(null);}
 const invalid=(e:unknown)=>e instanceof ApiError&&['HANDOFF_EXPIRED','HANDOFF_NOT_FOUND','SESSION_MISMATCH'].includes(e.code);
 async function refresh(){
  // Navigation events never establish eligibility: always reread the transaction.
  await onReturn?.();if(!handoff){a.setNotice('Đã cập nhật trạng thái từ cửa hàng.');return;}
  try{const r=await api('/handoffs/'+handoff.id+'?state='+encodeURIComponent(handoff.state));
   a.setNotice(r.quote?.state==='VERIFIED'?'Đã xác minh và áp ưu đãi.':r.state==='DECLINED'?'Bạn đã từ chối. Có thể mua không dùng ưu đãi.':'Đã kiểm tra trạng thái từ cửa hàng.');
  }catch(e){if(!invalid(e))throw e;clear();a.setNotice('Lượt mở ví không còn hiệu lực. Mở ví lần nữa nếu vẫn cần xác nhận.');}
 }
 useEffect(()=>{
  const check=()=>{if(handoff&&!a.busy)a.run('Kiểm tra kết quả từ máy chủ',refresh);};
  const listener=(e:MessageEvent)=>{if(e.origin!==WALLET_ORIGIN||!popup.current||e.source!==popup.current||e.data?.type!=='ZKP_WALLET_RETURN'||e.data?.handoff!==handoff?.id)return;check();};
  const visible=()=>{if(document.visibilityState==='visible')check();};
  window.addEventListener('message',listener);window.addEventListener('focus',check);document.addEventListener('visibilitychange',visible);
  return()=>{window.removeEventListener('message',listener);window.removeEventListener('focus',check);document.removeEventListener('visibilitychange',visible);};
 },[handoff,onReturn,a.busy]);
 async function open(){
  // Open during the click, before awaiting the network, to retain browser activation.
  const target=window.open('about:blank','_blank');popup.current=target;
  try{let r=handoff;
   if(r){try{await api('/handoffs/'+r.id+'?state='+encodeURIComponent(r.state));}catch(e){if(!invalid(e))throw e;clear();r=null;}}
   if(!r)r=await api('/handoffs','POST',{action:quoteId?'PRESENTATION':'CREDENTIAL',quote_id:quoteId??null});
   if(new URL(r!.url).origin!==WALLET_ORIGIN)throw new Error('Không mở được địa chỉ ví. Hãy tải lại trang rồi mở ví lại.');
   sessionStorage.setItem(key,JSON.stringify(r));setHandoff(r);
   const canNavigate=target&&!target.closed;setBlocked(!canNavigate);
   if(canNavigate)target.location.replace(r!.url);else a.setNotice('Trình duyệt đã chặn tab mới. Chọn liên kết bên dưới để mở ví.');
  }catch(e){if(target&&!target.closed)target.close();throw e;}
 }
 return <section className="surface"><h2>{quoteId?'Xác minh bằng Customer Wallet':'Nhận xác nhận thành viên'}</h2><p>Đăng nhập ví bằng tài khoản khách hàng đang dùng.</p><Feedback action={a}/><div className="button-row"><button disabled={!!a.busy} onClick={()=>a.run('Chuẩn bị mở ví',open)}>Mở Customer Wallet ↗</button><button className="outline wallet-refresh" aria-label="Kiểm tra trạng thái" title="Kiểm tra trạng thái" disabled={!!a.busy} onClick={()=>a.run('Kiểm tra kết quả',refresh)}><Icon name="refresh"/></button>{blocked&&handoff&&<a className="button outline" href={handoff.url} target="_blank" rel="noopener noreferrer">Mở ví trong tab mới ↗</a>}</div></section>;
}
