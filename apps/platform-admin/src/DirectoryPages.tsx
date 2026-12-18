import React, {useState} from 'react';
import {api} from '../../web/src/product/api';
import {
  appNames, counts, errorText, kinds, orgName, roleName, roleScope, type Account, type Directory,
  type Organization,
} from './directory';
import {Badge, Icon, Listing, Modal} from './ui';

const accountsURL = (key:string, value:string) => '/users?' + new URLSearchParams({[key]:value});
const status = (a:Account) => a.disabled ? <Badge tone="orange">Đã khóa</Badge> : <Badge tone="green">Hoạt động</Badge>;
const apps = (ids:string[]) => ids?.map(id=>appNames[id] ?? id).join(', ') || 'Chưa có quyền đăng nhập';

export function Organizations({data}: {data:Directory}) {
  const [org,setOrg] = useState<Organization>();
  const totals = counts(data.accounts,a=>a.org);
  const matched = data.orgs.reduce((sum,o)=>sum+(totals.get(o.id)??0),0);
  return <>
    <Listing rows={data.orgs} hint="Tìm tên hoặc mã tổ chức" search={o=>[orgName(o),o.id,kinds[o.kind]].join(' ')}
      filters={[{key:'kind',label:'Tất cả loại tổ chức',choices:kinds,value:o=>o.kind}]}
      columns={[
        ['Tổ chức',o=><button className="record plain" onClick={()=>setOrg(o)}><span className="glyph"><Icon name="building"/></span>{orgName(o)}</button>],
        ['Mã tổ chức',o=><code>{o.id}</code>],
        ['Loại tổ chức',o=>kinds[o.kind]??o.kind],
        ['Tài khoản',o=><a href={accountsURL('org',o.id)}>{totals.get(o.id)??0}</a>],
        ['Chi tiết',o=><button className="link" onClick={()=>setOrg(o)} aria-label={'Xem '+orgName(o)}>Xem <Icon name="right"/></button>],
      ]}/>
    <p className="footnote">Chỉ tính tài khoản có mã tổ chức khớp với danh bạ. <a href="/users?org=unlisted">{data.accounts.length-matched} tài khoản ngoài danh bạ</a></p>
    {org && <Modal title={orgName(org)} close={()=>setOrg(undefined)}>
      <dl><dt>Mã tổ chức</dt><dd>{org.id}</dd><dt>Loại tổ chức</dt><dd>{kinds[org.kind]??org.kind}</dd>
        <dt>Tổng tài khoản</dt><dd>{totals.get(org.id)??0}</dd>
        <dt>Đang hoạt động</dt><dd>{data.accounts.filter(a=>a.org===org.id && !a.disabled).length}</dd></dl>
      <footer><a className="button primary" href={accountsURL('org',org.id)}>Xem danh sách tài khoản <Icon name="arrow"/></a></footer>
    </Modal>}
  </>;
}
export function Roles({data}: {data:Directory}) {
  const totals = counts(data.accounts,a=>a.role);
  const rows = Object.entries(data.roles).map(([id,portals])=>({id,portals}));
  return <>
    <Listing rows={rows} hint="Tìm vai trò hoặc ứng dụng" search={r=>[roleName(r.id),r.id,apps(r.portals),roleScope[r.id]].join(' ')}
      filters={[{key:'scope',label:'Tất cả phạm vi',choices:{admin:'Quản trị',business:'Nghiệp vụ'},value:r=>r.id==='ADMIN'?'admin':'business'}]}
      columns={[
        ['Vai trò',r=><><strong>{roleName(r.id)}</strong><small>{r.id}</small></>],
        ['Phạm vi',r=><Badge tone={r.id==='ADMIN'?'purple':'blue'}>{r.id==='ADMIN'?'Quản trị':'Nghiệp vụ'}</Badge>],
        ['Ứng dụng được đăng nhập',r=>apps(r.portals)],
        ['Trách nhiệm chính',r=>roleScope[r.id]??'—'],
        ['Tài khoản',r=><a href={accountsURL('role',r.id)}>{totals.get(r.id)??0}</a>],
      ]}/>
    <p className="footnote">Holder là vai trò khi sử dụng ví của khách hàng hoặc doanh nghiệp. Quyền thao tác trong mỗi ứng dụng còn phụ thuộc vào tổ chức và tài khoản.</p>
  </>;
}
type UserProps = {data:Directory; self:string; update:(id:string,disabled:boolean)=>void};
export function Accounts({data,self,update}:UserProps) {
  const [selected,select] = useState<Account>();
  const [confirming,confirm] = useState(false);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  const [notice,setNotice] = useState('');
  const orgs = new Map(data.orgs.map(o=>[o.id,orgName(o)]));
  const roleOptions = Object.fromEntries(Object.keys(data.roles).map(id=>[id,roleName(id)]));
  function show(account?:Account, changes=false) {
    select(account); confirm(changes); setError(''); setNotice('');
  }
  async function submit(a:Account) {
    if (busy || self===a.id || a.data_origin==='TEST') return;
    setBusy(true); setError('');
    try {
      const result = await api('/admin/users/'+encodeURIComponent(a.id)+'/state','POST',{disabled:!a.disabled});
      if (result?.disabled!==!a.disabled) throw new Error('Chưa xác nhận được trạng thái. Vui lòng tải lại.');
      update(a.id,result.disabled);
      select(undefined);
      setNotice((result.disabled?'Đã khóa tài khoản ':'Đã mở khóa tài khoản ')+a.email+'.');
    } catch (e) { setError(errorText(e)); }
    finally {setBusy(false);}
  }
  const control = (a:Account) => a.id===self ? <span className="muted">Bạn</span> :
    <button className="small" onClick={()=>show(a,true)}>{a.disabled?'Mở khóa':'Khóa'}</button>;
  return <>
    {notice && <div role="status" className="notice">{notice} <a href="/audit?action=USER_STATE">Xem nhật ký</a></div>}
    <Listing rows={data.accounts} hint="Tìm email, mã hoặc vai trò" search={a=>[a.id,a.email,a.role,roleName(a.role),a.org,orgs.get(a.org)].join(' ')}
      filters={[
        {key:'org',label:'Tất cả tổ chức',choices:{...Object.fromEntries(orgs),unlisted:'Ngoài danh bạ'},value:a=>orgs.has(a.org)?a.org:'unlisted'},
        {key:'role',label:'Tất cả vai trò',choices:roleOptions,value:a=>a.role},
        {key:'state',label:'Tất cả trạng thái',choices:{active:'Hoạt động',locked:'Đã khóa'},value:a=>a.disabled?'locked':'active'},
      ]}
      columns={[
        ['Tài khoản',a=><button className="record plain" onClick={()=>show(a)}><span className="avatar">{a.email[0]?.toUpperCase()}</span>{a.email}</button>],
        ['Tổ chức',a=>orgs.get(a.org)??<span className="muted">Ngoài danh bạ</span>],
        ['Vai trò',a=>roleName(a.role)], ['Trạng thái',status], ['Truy cập',control],
      ]}/>
    {selected && !confirming && <Modal title="Chi tiết tài khoản" close={()=>show()}>
      <dl><dt>Email</dt><dd>{selected.email}</dd><dt>Mã tài khoản</dt><dd>{selected.id}</dd>
        <dt>Tổ chức</dt><dd>{orgs.get(selected.org)??'Ngoài danh bạ'}<small>{selected.org}</small></dd>
        <dt>Vai trò</dt><dd>{roleName(selected.role)}</dd>
        <dt>Ứng dụng</dt><dd>{apps(data.roles[selected.role])}</dd>
        <dt>Trạng thái</dt><dd>{status(selected)}</dd></dl>
      <footer>{selected.id===self ? 'Tài khoản đang sử dụng' : control(selected)}</footer>
    </Modal>}
    {selected && confirming && <Modal title={selected.disabled?'Mở khóa tài khoản?':'Khóa tài khoản?'} busy={busy} close={()=>show()}>
      <p className="identity">{selected.email}</p>
      <p>{selected.disabled?'Tài khoản có thể đăng nhập lại với vai trò hiện tại. Các phiên cũ vẫn hết hiệu lực.':'Mọi phiên đăng nhập của tài khoản này sẽ kết thúc. Người dùng sẽ không thể đăng nhập cho đến khi được mở khóa.'}</p>
      {error && <p role="alert">{error}</p>}
      <footer><button disabled={busy} onClick={()=>show()}>Hủy</button>
        <button className={selected.disabled?'primary':'danger'} disabled={busy} onClick={()=>submit(selected)}>
          {busy?'Đang lưu…':selected.disabled?'Xác nhận mở khóa':'Xác nhận khóa'}
        </button></footer>
    </Modal>}
  </>;
}
