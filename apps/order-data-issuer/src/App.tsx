import React from 'react';
import {useSession,AuthScreen,Loading,PortalShell} from '../../web/src/ecosystem/session';
import {IssuerReport} from '../../web/src/product/BusinessSpace';
import {IssuanceDesk,SourceDesk} from '../../web/src/product/Operations';
import {SyncPanel} from '../../web/src/ecosystem/SyncPanel';
export default function App(){const {user,ready}=useSession();if(!ready)return <Loading/>;if(!user||location.pathname==='/login')return <AuthScreen title="Order Data Issuer"/>;const p=location.pathname;return <PortalShell title="Order Data Issuer" user={user} links={[["/","Kỳ & đối soát"],["/issuance","Cấp xác nhận"],["/source","Nguồn sự kiện"],["/sync","Tiếp nhận ABC"]]}><header className="issuer-page-heading"><span className="overline">NGUỒN ĐƠN HÀNG</span><h1>{p==='/issuance'?'Phát hành xác nhận':p==='/source'?'Dữ liệu nguồn':p==='/sync'?'Tiếp nhận đơn hàng ABC':'Kỳ & đối soát nguồn'}</h1><p>Kiểm tra và chốt dữ liệu đơn hàng trước khi phát hành.</p></header>{p==='/issuance'?<IssuanceDesk user={user}/>:p==='/source'?<SourceDesk/>:p==='/sync'?<SyncPanel consume/>:<IssuerReport user={user}/>}</PortalShell>;}
