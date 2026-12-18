import React, {useEffect, useRef, useState, type ReactNode} from 'react';
import {Icon as SharedIcon} from '../../web/src/ecosystem/Icon';

const lines: Record<string, string> = {
  building: 'M3 21h18M5 21V4l10-2v19M15 9h4v12M9 7h2M9 11h2M9 15h2M9 21v-2h2v2',
  users: 'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M8.5 3a4 4 0 1 1 0 8 4 4 0 1 1 0-8M16 4a4 4 0 0 1 0 7.5M18 14a5 5 0 0 1 4 5v2',
  active: 'M2 20v-1a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1M9 3a4 4 0 1 1 0 8 4 4 0 1 1 0-8M16 9l2 2 4-4',
  lock: 'M5 10h14a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1M7 10V7a5 5 0 0 1 10 0v3M12 14v3',
  history: 'M3 5v5h5M3.5 10a9 9 0 1 1 .4 6M12 7v5l3 2',
  key: 'M9 13a7 7 0 1 1 4 3l-5 5H3v-5l6-6M16 7l.5.5',
  sliders: 'M3 6h8m4 0h6M3 12h3m4 0h11M3 18h10m4 0h4M11 4h4v4h-4ZM6 10h4v4H6ZM13 16h4v4h-4Z',
  cpu: 'M5 5h14v14H5ZM9 9h6v6H9ZM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  right: 'm9 6 6 6-6 6', left: 'm15 6-6 6 6 6', close: 'm6 6 12 12M6 18 18 6',
  menu: 'M3 6h18M3 12h18M3 18h18', panel: 'M3 4h18v16H3ZM9 4v16',
  retry: 'M20 4v6h-6M4 20v-6h6M4 9a8.5 8.5 0 0 1 16 1M20 15a8.5 8.5 0 0 1-16-1',
  diagonal: 'M6 18 18 6M7 6h11v11', enter: 'M14 4h6v16h-6M3 12h12M10 7l5 5-5 5',
};
export function Icon({name}: {name: string}) {
  return lines[name] ? <svg className="ui-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={lines[name]}/></svg> : <SharedIcon name={name}/>;
}
export function Brand() {
  return <a className="brand" href="/" aria-label="SILEVRA PLATFORM ADMINISTRATION">
    <svg viewBox="0 0 42 44" width="38" height="40" aria-hidden="true">
      <path fill="#59d9cf" d="M2 12 13 1h27L29 12H14l-6 6Z"/>
      <path fill="#fff" d="M2 12h12l26 20H28Z"/>
      <path fill="#719eff" d="m40 32-11 11H2l11-11h15l6-6Z"/>
    </svg>
    <span>SILEVRA<small>PLATFORM ADMINISTRATION</small></span>
  </a>;
}
export function Badge({tone='neutral',children}: {tone?:string;children:ReactNode}) {
  return <span className={'badge '+tone}>{children}</span>;
}
export function Modal({title,children,close,busy=false}: {title:string; children:ReactNode; close:()=>void; busy?:boolean}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} aria-labelledby="modal-title" onCancel={e=>{e.preventDefault(); if(!busy) close();}}>
    <header><h2 id="modal-title">{title}</h2><button type="button" aria-label="Đóng" className="plain square" onClick={close} disabled={busy}><Icon name="close"/></button></header>
    {children}
  </dialog>;
}
export function Empty({children}: {children:ReactNode}) {
  return <div className="empty"><Icon name="file"/>{children}</div>;
}
export type Column<T> = [string,(item:T)=>ReactNode];
export function Table<T extends {id:string}>({columns,rows}: {columns:Column<T>[];rows:T[]}) {
  return <div className="table-scroll"><table>
    <thead><tr>{columns.map(([title]) => <th scope="col" key={title}>{title}</th>)}</tr></thead>
    <tbody>{rows.map(r=><tr key={r.id}>{columns.map(([title,render])=>
      <td key={title}><span className="cell-label" aria-hidden="true">{title}</span><div className="cell-value">{render(r)}</div></td>
    )}</tr>)}</tbody>
  </table></div>;
}
type Filter<T> = {key:string; label:string; choices:Record<string,string>; value:(i:T)=>string};
const fold = (s:string) => s.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/\s+/g,' ');
const size = 10;
type ListingProps<T> = {
  rows:T[]; columns:Column<T>[]; hint:string; search:(i:T)=>string; filters?:Filter<T>[];
};
export function Listing<T extends {id:string}>({rows,columns,hint,search,filters=[]}: ListingProps<T>) {
  const [query,setQuery] = useState('');
  const [selected,setSelected] = useState<Record<string,string>>(()=>{
    const params = new URLSearchParams(location.search);
    return Object.fromEntries(filters.map(f=>{
      const value = params.get(f.key) ?? '';
      return [f.key,Object.hasOwn(f.choices,value) ? value : ''];
    }));
  });
  const [page,setPage] = useState(1);
  const needle = fold(query);
  const visible = rows.filter(r=>(!needle || fold(search(r)).includes(needle)) &&
    filters.every(f=>!selected[f.key] || f.value(r)===selected[f.key]));
  const count = visible.length;
  const last = Math.max(1, Math.ceil(count/size));
  const current = Math.min(page,last);
  const offset = (current-1)*size;
  function change(next:Record<string,string>) {
    setSelected(next); setPage(1);
    const params = new URLSearchParams(Object.entries(next).filter(([,v])=>v));
    history.replaceState(null,'',location.pathname + (params.size ? '?'+params.toString() : ''));
  }
  return <section className="card listing">
    <div className="toolbar">
      <label className="search"><Icon name="search"/><input type="search" aria-label={hint} placeholder={hint} value={query} onChange={e=>{setQuery(e.target.value); setPage(1);}}/></label>
      {filters.map(f=><select key={f.key} className={selected[f.key]?'chosen':''} aria-label={f.label} value={selected[f.key]??''} onChange={e=>change({...selected,[f.key]:e.target.value})}>
        <option value="">{f.label}</option>
        {Object.entries(f.choices).map(([key,name])=><option key={key} value={key}>{name}</option>)}
      </select>)}
      {(query || Object.values(selected).some(Boolean)) && <button className="plain" onClick={()=>{setQuery('');change({});}}>Xóa lọc</button>}
    </div>
    {count ? <Table columns={columns} rows={visible.slice(offset,offset+size)}/> :
      <Empty>{rows.length ? 'Không tìm thấy bản ghi phù hợp.' : 'Chưa có bản ghi.'}</Empty>}
    <footer className="pagination">
      <span aria-live="polite">{count ? (offset+1)+'–'+Math.min(offset+size,count)+' trong '+count+' bản ghi' : '0 bản ghi'}</span>
      <div><button className="square" aria-label="Trang trước" disabled={current<=1} onClick={()=>setPage(current-1)}><Icon name="left"/></button>
        Trang {current} / {last}
        <button className="square" aria-label="Trang sau" disabled={current>=last} onClick={()=>setPage(current+1)}><Icon name="right"/></button></div>
    </footer>
  </section>;
}
