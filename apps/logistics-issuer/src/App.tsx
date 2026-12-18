import React from 'react';
import {useSession,AuthScreen,Loading,PortalShell} from '../../web/src/ecosystem/session';
import {IssuerReport} from '../../web/src/product/BusinessSpace';
import {IssuanceDesk,SourceDesk} from '../../web/src/product/Operations';
import {SyncPanel} from '../../web/src/ecosystem/SyncPanel';
export default function App(){const {user,ready}=useSession();if(!ready)return <Loading/>;if(!user||location.pathname==='/login')return <AuthScreen title="Logistics Issuer"/>;const p=location.pathname;return <PortalShell title="Logistics Issuer" user={user} links={[["/","Kỳ & đối soát"],["/issuance","Cấp xác nhận"],["/source","Nguồn sự kiện"]]}><header className="issuer-page-heading"><span className="overline">NGUỒN GIAO HÀNG</span><h1>{p==='/issuance'?'Phát hành xác nhận':p==='/source'?'Dữ liệu nguồn':p==='/sync'?'Tiếp nhận đơn hàng ABC':'Kỳ & đối soát nguồn'}</h1><p>Đối chiếu bàn giao và kết quả giao hàng theo từng kỳ.</p></header>{p==='/issuance'?<IssuanceDesk user={user}/>:p==='/source'?<SourceDesk/>:<IssuerReport user={user}/>}</PortalShell>;}
