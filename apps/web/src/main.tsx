import React,{Suspense,lazy} from 'react';
import {createRoot} from 'react-dom/client';
const App=location.pathname.startsWith('/workspace')?lazy(()=>import('./LegacyApp')):lazy(()=>import('./product/CommerceApp'));
createRoot(document.getElementById('root')!).render(<Suspense fallback={<div style={{padding:40,fontFamily:'Segoe UI'}}>Đang mở Kín…</div>}><App/></Suspense>);
