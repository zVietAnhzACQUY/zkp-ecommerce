import React, {lazy, Suspense, useEffect, useState} from 'react';
import {api, ApiError, setCSRF} from '../../web/src/product/api';
import {Brand, Icon} from './ui';
import {errorText, loadDirectory, pages, pathOf, type Directory, type Page} from './directory';
import {Accounts, Organizations, Roles} from './DirectoryPages';
import {Audit, Overview} from './Overview';
import {Circuits, Keys, Policies} from './Monitoring';

const DeveloperTools = lazy(()=>import('./DeveloperTools'));
type Session = {id:string; email:string; role:string; csrf:string; app_id:string};
const route = location.pathname.replace(/\/+$/,'') || '/';
const internal = route==='/demo' || route==='/tools/diagnostics';
const current = (Object.keys(pages) as Page[]).find(k=>pathOf(k)===route);
const description: Record<Page,string> = {
  overview: 'Theo dõi tổ chức, tài khoản và hoạt động quản trị trên Silevra.',
  organizations: 'Tra cứu danh bạ tổ chức và các tài khoản liên kết theo mã tổ chức.',
  users: 'Chọn email để xem hồ sơ và các ứng dụng được phép truy cập.',
  roles: 'Quyền đăng nhập của từng vai trò theo cấu hình tám ứng dụng.',
  audit: 'Tối đa 100 sự kiện quản trị gần nhất, sắp xếp theo thời gian ghi nhận.',
  registry: 'Tra cứu trạng thái và thời hạn của khóa phát hành đã đăng ký.',
  policies: 'Tra cứu điều kiện và trạng thái cấu hình của từng chính sách.',
  circuits: 'Đối chiếu tệp manifest với mã băm đã đăng ký cho từng phiên bản.',
};
const groups: [string,Page[]][] = [
  ['Quản trị',['overview','organizations','users','roles','audit']],
  ['Giám sát',['registry','policies','circuits']],
];
function Loading() {
  return <div className="loading" role="status"><i/>Đang tải dữ liệu…</div>;
}
function Failure({message,retry}: {message:string; retry:()=>void}) {
  return <div className="failure" role="alert">{message}<button onClick={retry}>Thử lại</button></div>;
}
function Login() {
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  async function login(e:React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if(busy) return;
    const fields = new FormData(e.currentTarget);
    setBusy(true); setError('');
    try {
      await api('/auth/login','POST',{email:String(fields.get('email')).trim(), password:fields.get('password')});
      location.replace(current || internal ? route+location.search : '/');
    } catch(e) {setError(errorText(e)); setBusy(false);}
  }
  return <main className="login">
    <section className="login-cover">
      <Brand/>
      <div><span> SILEVRA · ZKP PRIVACY ECOSYSTEM </span>
        <h2>Quản trị<br/>nền tảng</h2>
        <p>Centralized administration for organizations, identities and platform access.</p>
      </div>
      <svg className="ribbons" viewBox="0 0 600 400" aria-hidden="true">
        {Array.from({length:17},(_,n)=><path key={n} d="M-80 365 170 115H520L650 -15" transform={'translate(0 '+(n*12)+')'}/>)}
      </svg>
    </section>
    <section className="sign-in">
      <form onSubmit={login}>
        <span className="glyph blue"><Icon name="shield"/></span>
        <h1>Đăng nhập quản trị</h1>
        <p>Dành cho quản trị viên nền tảng Silevra.</p>
        <label>Email<input type="email" name="email" required autoComplete="username" maxLength={150}/></label>
        <label>Mật khẩu<input type="password" name="password" required autoComplete="current-password" maxLength={200}/></label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{busy?'Đang đăng nhập…':'Đăng nhập'}<Icon name="arrow"/></button>
      </form>
    </section>
  </main>;
}

function Sidebar({user,close}:{user:Session;close:()=>void}) {
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  async function logout() {
    setBusy(true);
    try {
      await api('/auth/logout','POST');
      location.replace('/login');
    } catch(e) {setError(errorText(e));setBusy(false);}
  }
  return <aside className="sidebar" id="sidebar">
    <div className="brand-row"><Brand/><button className="mobile plain square" aria-label="Đóng menu" onClick={close}><Icon name="close"/></button></div>
    <nav aria-label="Điều hướng quản trị">{groups.map(([name,keys])=>
      <div key={name}><h2>{name}</h2>{keys.map(key=>
        <a key={key} href={pathOf(key)} aria-current={current===key?'page':undefined}>
          <Icon name={pages[key][1]}/>{pages[key][0]}
        </a>)}</div>)}</nav>
    <div className="profile">
      <span className="avatar">{user.email[0].toUpperCase()}</span>
      <div><strong>Quản trị viên</strong><small title={user.email}>{user.email}</small></div>
      <button title="Đăng xuất" aria-label="Đăng xuất" className="plain square" disabled={busy} onClick={logout}><Icon name="logout"/></button>
    </div>
    {error && <p role="alert">{error}</p>}
  </aside>;
}
function Health({revision}:{revision:number}) {
  const [state,setState] = useState<'checking'|'ok'|'failed'>('checking');
  const [time,setTime] = useState('');
  useEffect(()=>{
    let mounted = true;
    const controller = new AbortController();
    const timer = window.setTimeout(()=>controller.abort(),8000);
    setState('checking');
    fetch('/api/health',{cache:'no-store', signal:controller.signal}).then(async res=>{
      if(!res.ok || (await res.json()).status!=='ok') throw new Error();
      if(mounted) setState('ok');
    }).catch(()=>{if(mounted) setState('failed');}).finally(()=>{
      clearTimeout(timer);
      if(mounted) setTime(new Date().toLocaleTimeString('vi-VN'));
    });
    return ()=>{mounted=false; controller.abort(); clearTimeout(timer);};
  },[revision]);
  return <div className={'health '+state} role="status">
    <i/>{state==='checking'?'Đang kiểm tra…':state==='ok'?'API và PostgreSQL đã kết nối':'Chưa xác nhận được kết nối'}
    {state!=='checking' && <time>{time}</time>}
  </div>;
}
function Content({page,revision,refresh,user}: {page:Page; revision:number;refresh:()=>void;user:Session}) {
  const [data,setData] = useState<Directory>();
  const [error,setError] = useState('');
  useEffect(()=>{
    let mounted = true;
    setData(undefined); setError('');
    loadDirectory(page).then(result=>{if(mounted) setData(result);})
      .catch(e=>{if(mounted) setError(errorText(e));});
    return ()=>{mounted=false;};
  },[page,revision]);
  if(error) return <Failure message={error} retry={refresh}/>;
  if(!data) return <Loading/>;
  switch(page) {
    case 'overview': return <Overview data={data}/>;
    case 'users': return <Accounts data={data} self={user.id} update={(id,disabled)=>
      setData({...data,accounts:data.accounts.map(a=>a.id===id?{...a,disabled}:a)})}/>;
    case 'organizations': return <Organizations data={data}/>;
    case 'roles': return <Roles data={data}/>;
    case 'registry': return <Keys data={data}/>;
    case 'policies': return <Policies data={data}/>;
    case 'circuits': return <Circuits data={data}/>;
    case 'audit': return <Audit data={data}/>;
  }
}
function Workspace({user}:{user:Session}) {
  const [menu,setMenu] = useState(false);
  const [revision,setRevision] = useState(0);
  const refresh = ()=>setRevision(n=>n+1);
  const title = current ? pages[current][0] : internal?'Công cụ nội bộ':'Không tìm thấy trang';
  useEffect(()=>{
    document.title = title+' · SILEVRA PLATFORM ADMINISTRATION';
    function escape(e:KeyboardEvent) {if(e.key==='Escape') setMenu(false);}
    window.addEventListener('keydown',escape);
    return ()=>window.removeEventListener('keydown',escape);
  },[title]);
  return <div className={'shell'+(menu?' menu-open':'')}>
    <a className="skip" href="#content">Đến nội dung</a>
    <Sidebar user={user} close={()=>setMenu(false)}/>
    {menu && <div className="overlay mobile" onClick={()=>setMenu(false)}/>}
    <div className="workspace">
      <header className="topbar">
        <button className="mobile plain square" onClick={()=>setMenu(!menu)} aria-expanded={menu} aria-controls="sidebar" aria-label="Mở menu"><Icon name="menu"/></button>
        <div className="breadcrumb"><Icon name="panel"/><span>Silevra</span><Icon name="right"/><strong>{title}</strong></div>
        <Health revision={revision}/>
      </header>
      <main id="content">
        {current ? <>
          <div className="heading">
            <div><h1>{current==='overview'?'Tổng quan nền tảng':title}</h1><p>{description[current]}</p></div>
            <button onClick={refresh} aria-label="Làm mới"><Icon name="retry"/><span>Làm mới</span></button>
          </div>
          <Content page={current} revision={revision} refresh={refresh} user={user}/>
        </> : internal ? <Suspense fallback={<Loading/>}><DeveloperTools/></Suspense> :
          <><h1>{title}</h1><a href="/">Về trang tổng quan</a></>}
      </main>
    </div>
  </div>;
}
export default function App() {
  const [user,setUser] = useState<Session|null>();
  const [failure,setFailure] = useState('');
  useEffect(()=>{
    api('/auth/me').then(u=>{setCSRF(u.csrf);setUser(u);}).catch(e=>{
      if(e instanceof ApiError && (e.status===401 || e.status===403)) setUser(null);
      else setFailure(errorText(e));
    });
    const restore = (e:PageTransitionEvent)=>{if(e.persisted) location.reload();};
    window.addEventListener('pageshow',restore);
    return ()=>window.removeEventListener('pageshow',restore);
  },[]);
  if(failure) return <Failure message={failure} retry={()=>location.reload()}/>;
  if(user===undefined) return <Loading/>;
  if(!user || route==='/login') return <Login/>;
  if(user.role!=='ADMIN' || user.app_id!=='platform-admin') return <main className="failure"><h1>Không có quyền truy cập</h1></main>;
  return <Workspace user={user}/>;
}
