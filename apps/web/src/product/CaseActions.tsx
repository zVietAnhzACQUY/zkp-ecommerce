import React,{useState} from 'react';
import {useClock} from '../ecosystem/useClock';
import {api,time,type Row} from './api';
import {useAction} from './CommerceApp';

export function CaseActions({detail,action:a,onChange}:{detail:Row;action:ReturnType<typeof useAction>;onChange:()=>Promise<void>}){
 const now=useClock();
 const [confirmAgain,setConfirmAgain]=useState(false);
 if(['APPROVED','DECLINED'].includes(detail.state))return null;
 const pending=detail.request&&['DRAFT','OPEN'].includes(detail.request.state)&&detail.request.expires_at>now;
 const verified=detail.state==='VERIFIED';
 const send=()=>a.run('Gửi yêu cầu chứng minh',async()=>{
  await api('/business/cases/'+detail.id+'/request','POST');
  setConfirmAgain(false);
  await onChange();
  a.setNotice('Đã gửi yêu cầu gắn đúng hồ sơ và kỳ.');
 });
 return <>
  {!verified&&(pending?<p role="status">Đang chờ doanh nghiệp gửi bằng chứng · Hết hạn {time(detail.request.expires_at)}.</p>:<button disabled={!!a.busy} onClick={send}>{detail.request?'Gửi yêu cầu xác minh mới':'Yêu cầu xác minh điều kiện'}</button>)}
  {verified&&<>
   <form className="form-grid decision-form" onSubmit={e=>{
    e.preventDefault();const f=new FormData(e.currentTarget);
    a.run('Ghi nhận quyết định hợp tác',async()=>{
     await api('/business/cases/'+detail.id+'/decision','POST',{decision:f.get('decision'),note:f.get('note')});
     await onChange();a.setNotice('Đã ghi nhận quyết định hợp tác.');
    });
   }}>
    <label>Quyết định hợp tác<select name="decision" disabled={!!a.busy}><option value="APPROVED">Đồng ý hợp tác</option><option value="DECLINED">Chưa chấp thuận</option></select></label>
    <label className="span-2">Lý do quyết định<textarea name="note" minLength={10} maxLength={500} required disabled={!!a.busy}/></label>
    <button className="span-2" disabled={!!a.busy||confirmAgain}>Xác nhận quyết định nghiệp vụ</button>
   </form>
   {confirmAgain?<div className="consent-box"><p>Gửi yêu cầu mới sẽ thay kết quả xác minh hiện tại. Doanh nghiệp cần tạo bằng chứng lại trước khi bạn quyết định hợp tác.</p><div className="button-row"><button disabled={!!a.busy} onClick={send}>Gửi yêu cầu mới</button><button className="text-button" disabled={!!a.busy} onClick={()=>setConfirmAgain(false)}>Giữ kết quả hiện tại</button></div></div>:<button className="text-button" disabled={!!a.busy} onClick={()=>setConfirmAgain(true)}>Yêu cầu xác minh lại</button>}
  </>}
 </>;
}
