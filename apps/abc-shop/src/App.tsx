import {AccountPage} from '../../web/src/ecosystem/AccountPage';
import {MembershipPage} from '../../web/src/ecosystem/MembershipPage';
import React from 'react';
import {useSession,AuthScreen,Loading} from '../../web/src/ecosystem/session';
import {StorefrontLayout,PolicyPage} from '../../web/src/ecosystem/StorefrontLayout';
import {Home,Catalog,ProductDetail,CartPage,Checkout,Orders,OffersPage} from '../../web/src/product/CommerceApp';

export default function App(){const {user,ready}=useSession();const slug='eshop',base='/'+slug,path=location.pathname,part=path.startsWith(base)?path.slice(base.length):path;if(!ready)return <Loading/>;if(path==='/login')return <AuthScreen title="ABC Shop" registerAllowed/>;
const signIn=<AuthScreen title="ABC Shop" registerAllowed/>;
let page:React.ReactNode;
if(path.startsWith('/policies/'))page=<PolicyPage name={path.split('/')[2]}/>;
else if(part==='/catalog')page=<Catalog slug={slug} user={user} requireUser={()=>true}/>;
else if(part.startsWith('/p/'))page=<ProductDetail slug={slug} id={decodeURIComponent(part.slice(3))} requireUser={()=>true}/>;
else if(part==='/cart')page=<CartPage slug={slug}/>;
else if(part==='/account')page=user?<AccountPage slug={slug} user={user}/>:signIn;
else if(part==='/checkout')page=user?<Checkout slug={slug} user={user}/>:signIn;
else if(part==='/orders'||part.startsWith('/orders/'))page=user?<Orders slug={slug} id={part.startsWith('/orders/')?part.slice(8):undefined}/>:signIn;
else if(part==='/membership'&&slug==='eshop')page=user?<MembershipPage/>:signIn;
else if(part==='/'||!part)page=<Home slug={slug} user={user} requireUser={()=>true}/>;
else page=<div className="page-container"><h1>Không tìm thấy trang</h1><a href={base}>Về cửa hàng</a></div>;
return <StorefrontLayout slug={slug} user={user}>{page}</StorefrontLayout>;}
