// UI regression checks with stubbed API responses; never uses the experiment DB.
import {test,after,before} from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
process.env.PLAYWRIGHT_BROWSERS_PATH=path.resolve('.local/browsers');
const {chromium}=await import('@playwright/test');
let browser,server,port;
const now=Math.floor(Date.now()/1000);
const period={period_start:1790787600,period_end:1793466000,cutoff_at:1794675600};
const profile={name:'ABC Shop',industry:'Gia dụng',contact:'business@example.local',description:'Hồ sơ doanh nghiệp kiểm tra giao diện.'};
before(async()=>{
 server=http.createServer(async(req,res)=>{
  const app=req.headers.host.split('.')[0];
  const pathname=new URL(req.url,'http://localhost').pathname;
  const dist=path.resolve('apps',app,'dist');
  let file=path.resolve(dist,'.'+pathname);
  if(!file.startsWith(dist+path.sep)){file=path.join(dist,'index.html');}
  try{let bytes;try{bytes=await readFile(file);}catch{file=path.join(dist,'index.html');bytes=await readFile(file);}
   res.setHeader('Content-Type',({'.html':'text/html','.js':'application/javascript','.css':'text/css','.svg':'image/svg+xml'})[path.extname(file)]??'application/octet-stream');res.end(bytes);
  }catch{res.writeHead(404);res.end();}
 });
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));port=server.address().port;
 browser=await chromium.launch({headless:true});
});
after(async()=>{await browser?.close();await new Promise(resolve=>server?.close(resolve));});
async function pageFor(app,role,handler,url='/'){
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const user={id:'ui-holder',email:'ui@example.local',role,org:role==='BUSINESS_PARTNER'?'partner':role==='LOGISTICS_ISSUER'?'logistics':'marketplace',business_id:'ui-business',csrf:'ui-csrf'};
 await page.route('**/api/**',async route=>{
  const req=route.request(),u=new URL(req.url()),p=u.pathname.slice(4);
  let data=p==='/auth/me'?user:p==='/business/periods'?[period]:p==='/business/profile'?profile:p==='/business/partners'?[{org:'partner',email:'partner@example.local'}]:p==='/business/subjects'?[{...user,business_id:'ui-business'}]:p==='/apps/protocol'?{version:2}:undefined;
  if(data===undefined)data=await handler(p,req.method(),req);
  if(data===undefined)throw Error('Unexpected API call '+req.method()+' '+p);
  await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});
 });
 await page.goto(`http://${app}.localhost:${port}${url}`);
 return page;
}
const visible=async locator=>{await locator.waitFor({state:'visible'});};
const absent=async locator=>{await locator.waitFor({state:'hidden'});};
test('Case actions follow pending, expired, verified and decided states',async()=>{
 let detail={id:'case-1',profile,...period,partner_id:'partner',state:'SUBMITTED',purpose:'Đề nghị hợp tác phân phối',created_at:now,request:null};
 let sends=0,decisions=0;
 const page=await pageFor('business-partner','BUSINESS_PARTNER',(p,method)=>{
  if(p==='/business/cases')return [detail];
  if(p==='/business/cases/case-1')return detail;
  if(p.endsWith('/request')){sends++;detail={...detail,state:'REQUESTED',request_id:'req-'+sends,request:{state:'DRAFT',expires_at:now+600}};return {request_id:detail.request_id};}
  if(p.endsWith('/decision')){decisions++;detail={...detail,state:'APPROVED',decision_note:'Đồng ý hợp tác theo hồ sơ.',decided_at:now};return {state:'APPROVED'};}
 },'/?page=cases&case=case-1');
 await page.getByRole('button',{name:'Yêu cầu xác minh điều kiện',exact:true}).click();
 await visible(page.getByText('Đang chờ doanh nghiệp gửi bằng chứng',{exact:false}));
 assert.equal(sends,1);assert.equal(await page.getByRole('button',{name:'Yêu cầu xác minh điều kiện',exact:true}).count(),0);
 detail.request.expires_at=now-1;
 await page.getByRole('button',{name:'Cập nhật hồ sơ',exact:true}).click();
 await visible(page.getByRole('button',{name:'Gửi yêu cầu xác minh mới',exact:true}));
 detail={...detail,state:'VERIFIED',request:{state:'VERIFIED',expires_at:now+600},receipt:{created_at:now,outcome:'VERIFIED'}};
 await page.getByRole('button',{name:'Cập nhật hồ sơ',exact:true}).click();
 await page.getByRole('button',{name:'Yêu cầu xác minh lại',exact:true}).click();
 assert.equal(sends,1);await visible(page.getByRole('button',{name:'Giữ kết quả hiện tại',exact:true}));
 assert.equal(await page.getByRole('button',{name:'Xác nhận quyết định nghiệp vụ',exact:true}).isDisabled(),true);
 await page.getByRole('button',{name:'Giữ kết quả hiện tại',exact:true}).click();
 await page.getByLabel('Lý do quyết định',{exact:true}).fill('Đồng ý hợp tác theo hồ sơ.');
 await page.getByRole('button',{name:'Xác nhận quyết định nghiệp vụ',exact:true}).evaluate(b=>{b.click();b.click();});
 await visible(page.getByText('Đã ghi nhận quyết định hợp tác.',{exact:true}));assert.equal(decisions,1);
 await absent(page.getByRole('button',{name:'Yêu cầu xác minh lại',exact:true}));
 assert.equal(await page.getByText('Đối tác nhận mã định danh doanh nghiệp',{exact:false}).count(),0);
 await page.close();
});
test('Issuer removes revoke action after success and after reload',async()=>{
 let state='ACTIVE',revokes=0;
 const page=await pageFor('logistics-issuer','LOGISTICS_ISSUER',(p)=>{
  if(p==='/issuances')return [{id:'issue-1',holder_id:'ui-holder',issuer_id:'logistics',protocol_version:2,state:'ISSUED',attestation_id:'att-1',credential_state:state,created_at:now,...period}];
  if(p==='/attestations/att-1/revoke'){state='REVOKED';revokes++;return {};}
 },'/issuance');
 await page.getByRole('button',{name:'Thu hồi',exact:true}).click();
 await page.getByRole('button',{name:'Xác nhận thu hồi',exact:true}).click();
 await visible(page.locator('.issuance-row').getByText('Đã thu hồi',{exact:true}));assert.equal(revokes,1);
 await absent(page.getByRole('button',{name:'Thu hồi',exact:true}));
 await page.reload();await visible(page.locator('.issuance-row').getByText('Đã thu hồi',{exact:true}));
 await absent(page.getByRole('button',{name:'Thu hồi',exact:true}));await page.close();
});
test('Source freeze and reconciliation actions disappear after completion',async()=>{
 for(const logistics of [false,true]){
  let state=logistics?'FROZEN':'DRAFT',logisticsState='DRAFT',writes=0;
  const page=await pageFor(logistics?'logistics-issuer':'order-data-issuer',logistics?'LOGISTICS_ISSUER':'MARKETPLACE_ISSUER',p=>{
   if(p==='/business/report')return {...period,cohort_state:state,logistics_state:logisticsState,counters:logistics?{shipped_orders:1000,delivered_orders:965}:{total_orders:1050,cancelled_orders:21},rows:[],row_count:0};
   if(p==='/business/cohorts/freeze'){state='FROZEN';writes++;return {};}
   if(p==='/business/cohorts/reconcile'){state='RECONCILED';logisticsState='RECONCILED';writes++;return {};}
  });
  const button=page.getByRole('button',{name:logistics?'Đối soát danh sách đơn':'Chốt danh sách đơn',exact:true});
  await button.click();await absent(button);assert.equal(writes,1);await page.close();
 }
});
async function seedVault(page,bundles){
 await page.evaluate(async({bundles})=>{
  const enc=new TextEncoder(),salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
  const base=await crypto.subtle.importKey('raw',enc.encode('ui-wallet-password'),'PBKDF2',false,['deriveKey']);
  const key=await crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},base,{name:'AES-GCM',length:256},false,['encrypt']);
  const ciphertext=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:enc.encode('zkcommerce-vault/v1')},key,enc.encode(JSON.stringify({s:'1',U:'2',bundles})));
  const db=await new Promise((resolve,reject)=>{const r=indexedDB.open('zkcommerce-vault-v1',1);r.onupgradeneeded=()=>r.result.createObjectStore('vaults');r.onsuccess=()=>resolve(r.result);r.onerror=reject;});
  await new Promise((resolve,reject)=>{const tx=db.transaction('vaults','readwrite');tx.objectStore('vaults').put({version:1,kdf:'PBKDF2-SHA256',iterations:600000,salt:[...salt],iv:[...iv],ciphertext:[...new Uint8Array(ciphertext)]},'ui-holder');tx.oncomplete=resolve;tx.onerror=reject;});db.close();
 },{bundles});
 await page.reload();await page.getByLabel('Mật khẩu ví',{exact:true}).fill('ui-wallet-password');await page.getByRole('button',{name:'Mở ví',exact:true}).click();
 await visible(page.getByText('Ví đang mở',{exact:true}));
}
test('Wallet logout clears presentation and handoff data for the current tab',async()=>{
 const page=await pageFor('customer-wallet','CUSTOMER',path=>{
  if(path==='/issuances'||path==='/credentials/status')return [];
  if(path==='/auth/logout')return {ok:true};
 });
 const keys=['pending-public-presentation:request','presentation:request','wallet-handoff:credential'];
 await page.evaluate(names=>{for(const key of names)sessionStorage.setItem(key,'test');},keys);
 await page.getByRole('button',{name:'Đăng xuất',exact:true}).click();
 await page.waitForURL('**/login');
 assert.deepEqual(await page.evaluate(names=>names.map(key=>sessionStorage.getItem(key)),keys),[null,null,null]);
 await page.close();
});

test('A wallet storage failure leaves the server binding untouched',async()=>{
 let registrations=0;
 const page=await pageFor('customer-wallet','CUSTOMER',(path)=>{
  if(path==='/issuances'||path==='/credentials/status')return [];
  if(path==='/bindings/ensure'){registrations++;return {};}
 });
 await page.evaluate(()=>{
  IDBObjectStore.prototype.add=function(){throw new DOMException('Storage unavailable','QuotaExceededError');};
 });
 await page.getByLabel('Mật khẩu ví',{exact:true}).fill('ui-wallet-password');
 await page.getByRole('button',{name:'Tạo ví trên thiết bị',exact:true}).click();
 await visible(page.getByRole('alert').filter({hasText:'Thiết bị chưa lưu được ví'}));
 assert.equal(registrations,0);
 await page.close();
});

test('Wallet shows received status and cannot reopen a declined request',async()=>{
 const bundle={envelope:{format:'zk-attestation/v2',metadata:{attestation_id:'att-1',issuer_id:'eshop',issued_at:now,expires_at:now+3600}},opening:{spending:'6000000'},signature:'ui-stub'};
 let declines=0;
 const page=await pageFor('customer-wallet','CUSTOMER',(p,method)=>{
  if(p==='/issuances')return [{id:'issue-1',attestation_id:'att-1',issuer_id:'eshop',protocol_version:2,state:'ISSUED',created_at:now}];
  if(p==='/credentials/status')return [{id:'att-1',state:'ACTIVE',expires_at:now+3600,delivery_expires_at:now+600,protocol_version:2}];
  if(p==='/bindings/ensure')return {U:'2'};
  if(p==='/handoffs/hand-1')return {action:'PRESENTATION',request_id:'req-1',from_origin:'http://localhost:5313',callback:'http://localhost:5313/partner/checkout'};
  if(p==='/requests/req-1/claim')return {request:{scenario:'loyalty',verifier_id:'store',policy_version:2,policy_parameters:{minimum_spending:5000000,minimum_completed_orders:10,maximum_cancellation_bps:500},expires_at:now+600},q:'1'};
  if(p==='/requests/req-1/decline'){declines++;return {};}
  if(p==='/handoffs/hand-1/finish')return {};
 },'/handoff?id=hand-1&state=ui');
 await seedVault(page,[bundle]);
 await visible(page.getByText('Đã nhận vào ví',{exact:true}));
 assert.equal(await page.getByRole('button',{name:'Nhận vào ví',exact:true}).count(),0);
 await page.getByRole('button',{name:'Xem yêu cầu & dữ liệu chia sẻ →',exact:true}).click();
 await page.getByRole('button',{name:'Từ chối chia sẻ',exact:true}).click();
 await visible(page.getByText('Đã từ chối chia sẻ bằng chứng.',{exact:true}));assert.equal(declines,1);
 await absent(page.getByRole('button',{name:'Xem yêu cầu & dữ liệu chia sẻ →',exact:true}));await page.close();
});
