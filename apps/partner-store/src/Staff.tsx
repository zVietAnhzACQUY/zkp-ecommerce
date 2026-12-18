import {PARTNER_BRAND} from '../../web/src/product/brand';
import React from 'react';
import {PortalShell} from '../../web/src/ecosystem/session';
import {ManageOrders,ManageCatalog,ManageOffers} from '../../web/src/product/Operations';
import type {Row} from '../../web/src/product/api';
export function PartnerStaff({user}:{user:Row}){const p=location.pathname;return <PortalShell title={`${PARTNER_BRAND} · Vận hành`} user={user} links={[["/staff","Đơn & thanh toán"],["/staff/catalog","Sản phẩm & tồn"],["/staff/offers","Ưu đãi thành viên"]]}><h1>{p==='/staff/catalog'?'Sản phẩm & tồn kho':p==='/staff/offers'?'Ưu đãi thành viên':'Đơn hàng & thanh toán'}</h1>{p==='/staff/catalog'?<ManageCatalog/>:p==='/staff/offers'?<ManageOffers/>:<ManageOrders/>}</PortalShell>;}
