import React from 'react';
import {actionLabels, counts, dateTime, kinds, roleName, type Directory, type AuditEntry} from './directory';
import {Empty, Icon, Listing, Table, type Column} from './ui';

export function Audit({data,compact=false}:{data:Directory; compact?:boolean}) {
  const people = new Map(data.accounts.map(a=>[a.id,a.email]));
  const actor = (a:AuditEntry) => people.get(a.actor_id) ?? a.actor_id;
  const action = (a:AuditEntry) => actionLabels[a.action] ?? a.action;
  const target = (a:AuditEntry) => a.action==='LOGIN' ? 'Phiên đăng nhập' :
    ['USER_STATE','CREATE_ACCOUNT'].includes(a.action) ? people.get(a.target_id)??a.target_id : a.target_id;
  const columns:Column<AuditEntry>[] = [
    ['Hành động',a=><span className="event"><Icon name={a.action==='LOGIN'?'enter':a.action==='USER_STATE'?'users':'history'}/>{action(a)}</span>],
    ['Người thực hiện',actor], ['Đối tượng',target], ['Thời gian',a=><time dateTime={new Date(a.created_at*1000).toISOString()}>{dateTime(a.created_at)}</time>],
  ];
  if(compact) return <section className="card activity">
    <header><h2>Hoạt động quản trị gần đây</h2><a href="/audit">Xem tất cả <Icon name="arrow"/></a></header>
    {data.events.length ? <Table rows={data.events.slice(0,4)} columns={columns}/> : <Empty>Chưa có hoạt động quản trị.</Empty>}
  </section>;
  return <Listing rows={data.events} columns={columns} hint="Tìm người thực hiện hoặc đối tượng"
    search={a=>[actor(a),action(a),target(a),a.target_id,a.actor_id].join(' ')}
    filters={[{key:'action',label:'Tất cả hành động',choices:actionLabels,value:a=>a.action}]}/>;
}

const colors = ['#3664df','#1ba898','#8068d5','#ecaa40','#91a8c6'];
function OrgBreakdown({data}:{data:Directory}) {
  const total = data.orgs.length;
  const values = [...counts(data.orgs,o=>o.kind)].sort((a,b)=>b[1]-a[1]);
  let offset = 0;
  return <section className="card">
    <header><h2>Cơ cấu tổ chức</h2><a className="corner" href="/organizations" aria-label="Danh sách tổ chức"><Icon name="diagonal"/></a></header>
    {total ? <div className="breakdown">
      <div className="donut" aria-hidden="true">
        <svg viewBox="0 0 120 120">{values.map(([key,n],i)=>{
          const start = offset;
          const pct = n/total*100;
          offset += pct;
          const gap = values.length===1 ? 0 : Math.min(.65,pct/6);
          return <circle key={key} cx="60" cy="60" r="50" fill="none" strokeWidth="15"
            stroke={colors[i%colors.length]} pathLength="100" strokeDasharray={(pct-gap)+' 100'} strokeDashoffset={-start}/>;
        })}</svg>
        <span><b>{total}</b>Tổ chức</span>
      </div>
      <div className="legend">{values.map(([key,n],i)=>
        <a key={key} href={'/organizations?kind='+encodeURIComponent(key)}>
          <i style={{background:colors[i%colors.length]}}/>{kinds[key]??key}<b>{n}</b>
        </a>)}</div>
    </div>:<Empty>Chưa có tổ chức.</Empty>}
  </section>;
}
export function Overview({data}:{data:Directory}) {
  const total = data.accounts.length;
  const locked = data.accounts.filter(a=>a.disabled).length;
  const values = [...counts(data.accounts,a=>a.role)].sort((a,b)=>b[1]-a[1]);
  const metrics = [
    {label:'Tổ chức',value:data.orgs.length,icon:'building',color:'blue',path:'/organizations'},
    {label:'Tổng tài khoản',value:total,icon:'users',color:'purple',path:'/users'},
    {label:'Đang hoạt động',value:total-locked,icon:'active',color:'green',path:'/users?state=active'},
    {label:'Đã khóa',value:locked,icon:'lock',color:'orange',path:'/users?state=locked'},
  ];
  return <>
    <section aria-label="Thống kê" className="metrics">{metrics.map(m=>
      <a key={m.path} className="card metric" href={m.path}>
        <span className={'glyph '+m.color}><Icon name={m.icon}/></span>
        <div>{m.label}<b>{m.value}</b></div>
        <Icon name="diagonal"/>
      </a>)}</section>
    <div className="charts">
      <section className="card">
        <header><h2>Tài khoản theo vai trò</h2><a className="corner" href="/roles" aria-label="Danh sách vai trò"><Icon name="diagonal"/></a></header>
        {total ? <div className="bars">{values.map(([id,n])=>
          <a key={id} href={'/users?role='+encodeURIComponent(id)}>
            <span>{roleName(id)}</span>
            <span aria-hidden="true" className="track"><i style={{width:(n/values[0][1]*100)+'%'}}/></span>
            <b>{n}</b>
          </a>)}</div>:<Empty>Chưa có tài khoản.</Empty>}
      </section>
      <OrgBreakdown data={data}/>
    </div>
    <Audit data={data} compact/>
  </>;
}
