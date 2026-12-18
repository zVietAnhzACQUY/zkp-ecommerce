import React from 'react';
import {useSession,AuthScreen,Loading,PortalShell} from '../../web/src/ecosystem/session';
import {ManageOrders,ManageCatalog,IssuanceDesk} from '../../web/src/product/Operations';
import {BusinessSpace} from '../../web/src/product/BusinessSpace';
import {SyncPanel} from '../../web/src/ecosystem/SyncPanel';
export default function App(){const {user,ready}=useSession();if(!ready)return <Loading/>;if(!user||location.pathname==='/login')return <AuthScreen title="ABC Business"/>;if(user.role==='BUSINESS')return <BusinessSpace user={user}/>;const p=location.pathname;return <PortalShell title="ABC · Vận hành" user={user} links={[["/","Đơn & thanh toán"],["/catalog","Sản phẩm & tồn"],["/membership","Cấp thành viên"],["/sync","Đồng bộ nguồn"]]}><h1>{p==='/catalog'?'Sản phẩm & tồn kho':p==='/membership'?'Cấp xác nhận thành viên':p==='/sync'?'Đồng bộ nguồn':'Đơn hàng & thanh toán'}</h1>{p==='/catalog'?<ManageCatalog/>:p==='/membership'?<IssuanceDesk user={user}/>:p==='/sync'?<SyncPanel/>:<ManageOrders/>}</PortalShell>;}
