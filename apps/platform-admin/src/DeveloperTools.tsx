import React, {useEffect, useState} from 'react';
import {DemoLaunch} from './DemoLaunch';
import {api} from '../../web/src/product/api';
import {type Account, errorText} from './directory';

export default function DeveloperTools() {
  const [total,setTotal] = useState<number>();
  const [error,setError] = useState('');
  const diagnostics = location.pathname.startsWith('/tools/diagnostics');
  useEffect(()=>{
    if(diagnostics) api('/admin/users')
      .then((rows:Account[])=>setTotal(rows.filter(u=>u.data_origin==='TEST').length))
      .catch(e=>setError(errorText(e)));
  },[diagnostics]);
  if(!diagnostics) return <DemoLaunch/>;
  return <section className="card diagnostics">
    <h1>Công cụ phát triển nội bộ</h1>
    {error ? <p role="alert">{error}</p> : total===undefined ? <p role="status">Đang tải…</p> :
      <p>Có {total} tài khoản kiểm thử được tách khỏi danh sách quản trị và bị chặn đăng nhập.</p>}
  </section>;
}
