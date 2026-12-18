import {test,expect,type Browser,type Page} from '@playwright/test';
import {readFileSync,mkdirSync,appendFileSync} from 'node:fs';
const password=readFileSync('.env','utf8').split(/\r?\n/).find(l=>l.startsWith('DEMO_PASSWORD='))!.slice(14);
const origins=['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin'].map((id,i)=>`http://localhost:${5311+i}`);
const pass='ecosystem-private-wallet-2026';
function timing(scenario:string,sample:any){appendFileSync('test-results/ecosystem-acceptance.jsonl',JSON.stringify({measured_at:new Date().toISOString(),run_id:process.env.ZKP_BROWSER_RUN_ID,scenario,...sample})+'\n');}
async function signin(page:Page,name:string){await page.getByLabel('Email',{exact:true}).fill(name+'@demo.local');await page.getByLabel('Mật khẩu',{exact:true}).fill(password);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await expect(page.getByLabel('Mật khẩu',{exact:true})).toHaveCount(0);}
async function login(browser:Browser,index:number,name:string){const c=await browser.newContext();const p=await c.newPage();await p.goto(origins[index]+'/login');await signin(p,name);return p;}
async function unlock(page:Page,create=false){await page.getByLabel('Mật khẩu ví',{exact:true}).fill(pass);await page.getByRole('button',{name:create?'Tạo ví trên thiết bị':'Mở ví',exact:true}).click();await expect(page.getByText('Ví đang mở',{exact:true})).toBeVisible({timeout:30000});}
async function approve(page:Page,holder:string){await page.getByRole('button',{name:'Cập nhật đề nghị',exact:true}).click();const row=page.locator(`.list-line[data-holder="${holder}"]`).filter({has:page.getByRole('button',{name:'Duyệt & cấp xác nhận',exact:true})}).first();await row.getByRole('button',{name:'Duyệt & cấp xác nhận',exact:true}).click();await expect(page.getByText('Đã cấp xác nhận. Người giữ có 10 phút nhận vào ví.')).toBeVisible({timeout:30000});}
async function receive(page:Page,n=1){await page.getByRole('button',{name:'Cập nhật xác nhận',exact:true}).click();for(let i=0;i<n;i++){const section=page.locator('details.wallet-issuance:not([open])');if(await section.count())await section.locator('summary').click();await page.getByRole('button',{name:'Nhận vào ví',exact:true}).first().click();await expect(page.getByText('Đã nhận và kiểm tra xác nhận.')).toBeVisible();}}
function privateFree(payload:any){const raw=JSON.stringify(payload);for(const key of ['opening','spending','s','t','c','h','d','r_L','r_M','r_G','witness'])expect(raw).not.toMatch(new RegExp(`"${key}"\\s*:`));}


async function productCopy(page:Page){
 const content=await page.evaluate(()=>[document.body.innerText,...Array.from(document.querySelectorAll('[placeholder],[title],[aria-label]')).filter(e=>e.getBoundingClientRect().width>0).flatMap(e=>['placeholder','title','aria-label'].map(a=>e.getAttribute(a)??''))].join('\n'));
 // Existing account emails are identifiers, explicitly retained without a migration.
 const copy=content.replace(/[A-Z0-9._%+-]+@demo\.local/gi,'');
 expect(copy,`Product copy at ${new URL(page.url()).pathname}`).not.toMatch(/\b(?:demo|fixture|seed|snapshot|superseded|BANK_SIM|EWALLET_SIM|benchmark|constraints|cohort|cut-off|backend|provenance)\b|Lá Living|LÁ LIVING|mô phỏng|kiểm thử|đồ án|nguyên mẫu|thực nghiệm|kịch bản trình diễn|chạy toàn bộ kịch bản|dành cho nghiên cứu/iu);
}

test('Eight origins: guest cart → paid ABC order → credential in Wallet → Partner popup proof → checkout recovery',async({browser})=>{
 test.setTimeout(300000);mkdirSync('test-results/ecosystem',{recursive:true});
 const ctx=await browser.newContext(),shop=await ctx.newPage();await shop.goto(origins[0]+'/eshop/p/e-lamp');
 await shop.getByRole('button',{name:'Thêm vào giỏ hàng →',exact:true}).click();await expect(shop.getByText('Đã thêm sản phẩm vào giỏ hàng.')).toBeVisible();await shop.goto(origins[0]+'/eshop/cart');await shop.reload();await expect(shop.locator('.cart-item')).toHaveCount(1);
 await shop.goto(origins[0]+'/login?return=%2Feshop%2Fcart');await signin(shop,'shopper');await expect(shop.locator('.cart-item')).toHaveCount(1);
 expect((await ctx.cookies(origins[3])).filter(cookie=>cookie.name==='zk_customer_wallet_session')).toHaveLength(0);
 await shop.goto(origins[0]+'/eshop/membership');const before=Number((await shop.locator('.membership-overview h2').innerText()).replace(/\D/g,''));
 await shop.goto(origins[0]+'/eshop/checkout');await shop.getByLabel('Người nhận',{exact:true}).fill('Nguyễn An');await shop.getByLabel('Số điện thoại',{exact:true}).fill('0901234567');await shop.getByRole('combobox',{name:'Tỉnh / thành phố',exact:true}).selectOption('01');await shop.getByRole('combobox',{name:'Phường / xã',exact:true}).selectOption('00070');await shop.getByLabel('Địa chỉ đường / số nhà',{exact:true}).fill('123 Phố Hàng Bài');await shop.getByRole('button',{name:'Lưu địa chỉ',exact:true}).click();await expect(shop.getByText('Nguyễn An · 0901234567').first()).toBeVisible();
 await shop.getByRole('combobox',{name:'Chọn phương thức',exact:true}).selectOption('BANK_SIM');await shop.getByRole('button',{name:'Kiểm tra & chuẩn bị đặt hàng →',exact:true}).click();await shop.getByRole('button',{name:/Đặt hàng ·/}).click();await expect(shop.getByText('Đặt hàng thành công.',{exact:false})).toBeVisible();const oid=shop.url().split('/orders/')[1].split('?')[0];
 await shop.getByRole('button',{name:'Tôi đã chuyển khoản',exact:true}).click();await expect(shop.getByText('Đã đề nghị kiểm tra; chưa xác nhận thu tiền.')).toBeVisible();expect(await shop.evaluate(async id=>(await(await fetch('/api/commerce/orders/'+id)).json()).payment_state,oid)).toBe('UNPAID');await productCopy(shop);
 const staff=await login(browser,1,'eshop');await staff.locator('.order-select').filter({hasText:oid.slice(0,10)}).click();await staff.getByRole('button',{name:'Ghi nhận kết quả thanh toán',exact:true}).click();await expect(staff.getByText('Đã ghi nhận thu tiền',{exact:true}).first()).toBeVisible();for(const state of ['Đã xác nhận','Đang giao','Đã giao','Hoàn tất']){await staff.getByRole('button',{name:'Ghi nhận: '+state,exact:true}).click();await staff.getByRole('button',{name:'Xác nhận cập nhật',exact:true}).click();await expect(staff.getByText('Đã ghi nhận sự kiện đơn hàng.')).toBeVisible();}
 await shop.goto(origins[0]+'/eshop/membership');await expect(shop.locator('.membership-overview h2')).toHaveText((before+690000).toLocaleString('vi-VN')+' ₫');
 const pop=shop.waitForEvent('popup');await shop.getByRole('button',{name:'Mở Customer Wallet ↗',exact:true}).click();const wallet=await pop;await signin(wallet,'shopper');expect(await wallet.evaluate(()=>window.isSecureContext&&!!crypto.subtle)).toBe(true);await unlock(wallet,true);await wallet.getByRole('button',{name:'Yêu cầu xác nhận thành viên',exact:true}).click();await expect(wallet.getByText('Đã gửi yêu cầu xác nhận thành viên.')).toBeVisible();await staff.goto(origins[1]+'/membership');await approve(staff,'shopper');await receive(wallet);await productCopy(wallet);await wallet.getByRole('button',{name:'Hoàn tất lượt mở ví',exact:true}).click();await wallet.close();
 const partner=await ctx.newPage();await partner.goto(origins[2]+'/partner/p/p-ceramics');await partner.getByRole('button',{name:'Thêm vào giỏ hàng →',exact:true}).click();await expect(partner.getByText('Đã thêm sản phẩm vào giỏ hàng.')).toBeVisible();await partner.goto(origins[2]+'/login?return=%2Fpartner%2Fcheckout');await signin(partner,'shopper');await partner.getByRole('radio',{name:/Đặc quyền Gold/}).check();await partner.getByRole('button',{name:'Xác minh để nhận ưu đãi →',exact:true}).click();
 // A forged postMessage has neither the expected sender window nor evidence.
 await partner.evaluate(()=>window.postMessage({type:'ZKP_WALLET_RETURN',handoff:'fake'},location.origin));await expect(partner.getByText('Đã xác minh điều kiện. Ưu đãi đã được áp vào đúng giao dịch này.')).toHaveCount(0);
 const pop2=partner.waitForEvent('popup');await partner.getByRole('button',{name:'Mở Customer Wallet ↗',exact:true}).click();const prove=await pop2;await unlock(prove);await prove.getByRole('button',{name:'Xem yêu cầu & dữ liệu chia sẻ →',exact:true}).click();
 await expect(prove.getByRole('heading',{name:'Lumi Home yêu cầu xác minh',exact:true})).toBeVisible();await productCopy(prove);const submitted=prove.waitForRequest(r=>r.url().endsWith('/api/presentations')&&r.method()==='POST',{timeout:60000});await prove.evaluate(()=>{(window as any).__approval_start=performance.now();const original=window.fetch.bind(window);window.fetch=async(...args:Parameters<typeof fetch>)=>{const response=await original(...args);if(String(args[0]).endsWith('/api/presentations')){const result=await response.clone().json();(window as any).__lost_response_outcome=result.outcome;(window as any).__acceptance={approval_to_reply_ms:performance.now()-(window as any).__approval_start,handler_verify_ms:result.verify_ms,outcome:result.outcome,presentation_bytes:new TextEncoder().encode(String(args[1]?.body??'')).byteLength};throw new TypeError('Simulated lost response after backend commit');}return response;};});await prove.getByRole('button',{name:'Đồng ý & xác minh',exact:true}).click();const request=await submitted;await expect.poll(()=>prove.evaluate(()=>(window as any).__lost_response_outcome),{timeout:60000}).toBe('VERIFIED');await expect(prove.getByRole('alert')).toContainText('Mất kết nối');privateFree(request.postDataJSON());timing('loyalty-cold-artifact-injected-lost-response',await prove.evaluate(()=>(window as any).__acceptance));await prove.close();
 await partner.reload();await expect(partner.getByText('Đã xác minh điều kiện. Ưu đãi đã được áp vào đúng giao dịch này.')).toBeVisible();await expect(partner.locator('.order-summary')).toContainText('59.000');await partner.screenshot({path:'test-results/ecosystem/partner-checkout-desktop.png',fullPage:true});await partner.getByRole('button',{name:'Đặt hàng · 561.000 ₫',exact:true}).click();await expect(partner.getByText('Đặt hàng thành công.',{exact:false})).toBeVisible();await partner.setViewportSize({width:390,height:844});await partner.screenshot({path:'test-results/ecosystem/partner-order-mobile.png',fullPage:true});
 await ctx.close();await staff.context().close();
});

test('B2B uses ABC Business, Order Data, Logistics and Business Partner origins with real proof',async({browser})=>{
 test.setTimeout(300000);const business=await login(browser,1,'business');await business.getByRole('button',{name:'Xác nhận & ví',exact:true}).click();await unlock(business,true);for(const issuer of ['marketplace','logistics']){await business.getByRole('button',{name:'Yêu cầu xác nhận từ '+(issuer==='marketplace'?'Order Data Issuer':'Logistics Issuer'),exact:true}).click();await expect(business.getByText('Đã gửi yêu cầu đến '+(issuer==='marketplace'?'Order Data Issuer':'Logistics Issuer')+'.')).toBeVisible();}
 const marketplace=await login(browser,4,'marketplace');await marketplace.getByRole('combobox',{name:'Doanh nghiệp',exact:true}).selectOption('business-demo');await marketplace.getByRole('button',{name:'Chốt danh sách đơn',exact:true}).click();await expect(marketplace.getByText('Đã chốt danh sách đơn.',{exact:false})).toBeVisible();await marketplace.goto(origins[4]+'/issuance');await approve(marketplace,'business');
 const logistics=await login(browser,5,'logistics');await logistics.getByRole('combobox',{name:'Doanh nghiệp',exact:true}).selectOption('business-demo');await logistics.getByRole('button',{name:'Đối soát danh sách đơn',exact:true}).click();await expect(logistics.getByText('Đã đối soát toàn bộ mã đơn với nguồn Logistics.')).toBeVisible();await logistics.goto(origins[5]+'/issuance');await approve(logistics,'business');await receive(business,2);
 await business.getByRole('button',{name:'Hồ sơ hợp tác',exact:true}).click();await business.getByRole('button',{name:'+ Gửi hồ sơ đề nghị hợp tác',exact:true}).click();await business.getByRole('combobox',{name:'Đối tác nhận hồ sơ',exact:true}).selectOption('partner');await business.getByLabel('Mục đích đề nghị hợp tác',{exact:true}).fill('Đánh giá phân phối qua hai nguồn đã đối soát theo kỳ.');const created=business.waitForResponse(r=>r.url().endsWith('/api/business/cases')&&r.request().method()==='POST');await business.getByRole('button',{name:'Gửi hồ sơ theo kỳ đã chọn',exact:true}).click();const cid=(await(await created).json()).id;
 const partner=await login(browser,6,'partner');await partner.locator(`[data-case="${cid}"]`).click();await partner.getByRole('button',{name:'Yêu cầu xác minh điều kiện',exact:true}).click();await expect(partner.getByText('Đã gửi yêu cầu gắn đúng hồ sơ và kỳ.')).toBeVisible();await business.getByRole('button',{name:'Cập nhật hồ sơ',exact:true}).click();await unlock(business);await business.getByRole('button',{name:'Xem yêu cầu & dữ liệu chia sẻ →',exact:true}).click();const verification=business.waitForResponse(r=>r.url().endsWith('/api/presentations')&&r.request().method()==='POST');await business.evaluate(()=>{(window as any).__approval_start=performance.now();const original=window.fetch.bind(window);window.fetch=async(...args:Parameters<typeof fetch>)=>{const response=await original(...args);if(String(args[0]).endsWith('/api/presentations')){const result=await response.clone().json();(window as any).__acceptance={approval_to_reply_ms:performance.now()-(window as any).__approval_start,handler_verify_ms:result.verify_ms,outcome:result.outcome,presentation_bytes:new TextEncoder().encode(String(args[1]?.body??'')).byteLength};}return response;};});await productCopy(business);await business.getByRole('button',{name:'Đồng ý & xác minh',exact:true}).click();const response=await verification;expect((await response.json()).outcome).toBe('VERIFIED');privateFree(response.request().postDataJSON());await expect.poll(()=>business.evaluate(()=>(window as any).__acceptance?.outcome)).toBe('VERIFIED');timing('business-cold-artifact',await business.evaluate(()=>(window as any).__acceptance));await expect(business.getByText('Điều kiện đã xác minh lúc',{exact:false})).toBeVisible();
 await partner.getByRole('button',{name:'Cập nhật hồ sơ',exact:true}).click();await partner.getByLabel('Lý do quyết định',{exact:true}).fill('Đồng ý hợp tác sau khi xem hồ sơ và chứng minh.');await partner.getByRole('button',{name:'Xác nhận quyết định nghiệp vụ',exact:true}).click();await expect(partner.getByText('Đã ghi nhận quyết định hợp tác.')).toBeVisible();await productCopy(partner);await partner.screenshot({path:'test-results/ecosystem/business-partner-decision.png',fullPage:true});for(const p of [business,marketplace,logistics,partner])await p.context().close();
});

test('Catalog URL, accent search, keyboard focus, errors and eight apps at 360/390/768/1366',async({browser})=>{
 test.setTimeout(180000);const ctx=await browser.newContext(),page=await ctx.newPage();const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(origins[0]+'/eshop/catalog?q=den&sort=price_asc');await expect(page.locator('.product-card')).toHaveCount(2);await expect(page.locator('.active-filters')).toContainText('Sắp xếp: Giá tăng dần');await page.getByRole('heading',{name:'Đèn bàn Mây',exact:true}).click();await page.getByRole('link',{name:'← Quay lại bộ sưu tập',exact:true}).click();await expect(page).toHaveURL(/q=den&sort=price_asc/);await expect(page.getByLabel('Tìm sản phẩm',{exact:true}).last()).toHaveValue('den');
 await page.goto(origins[0]+'/login');await page.getByLabel('Email',{exact:true}).fill('invalid');await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();expect(await page.getByLabel('Email',{exact:true}).evaluate((e:HTMLInputElement)=>e.validity.typeMismatch)).toBe(true);
 for(const width of [360,390,768,1366]){await page.setViewportSize({width,height:900});for(const [i,url] of origins.entries()){await page.goto(url+'/');await expect(page.locator('h1').first()).toBeVisible();await productCopy(page);expect(await page.evaluate(()=>window.isSecureContext)).toBe(true);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true);const tiny=await page.locator('p,input,button,a').evaluateAll(es=>es.filter(e=>e.getBoundingClientRect().width&&parseFloat(getComputedStyle(e).fontSize)<13).length);expect(tiny).toBe(0);await page.keyboard.press('Tab');expect(await page.evaluate(()=>document.activeElement!==document.body)).toBe(true);for(const image of await page.locator('img').all())await image.scrollIntoViewIfNeeded();await expect.poll(()=>page.locator('img').evaluateAll(es=>es.every((e:HTMLImageElement)=>e.complete&&e.naturalWidth>0))).toBe(true);await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`test-results/ecosystem/app-${i+1}-${width}.png`,fullPage:true});}}
 expect(errors).toEqual([]);await ctx.close();
});

test('Store category navigation follows the selected category and browser history',async({browser})=>{
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 for(const [origin,slug] of [[origins[0],'eshop'],[origins[2],'partner']]){
  await page.goto(origin+'/'+slug+'/catalog');
  const nav=page.getByRole('navigation',{name:'Điều hướng mua sắm'});
  const all=nav.getByRole('link',{name:'Sản phẩm',exact:true});
  await expect(all).toHaveAttribute('aria-current','page');
  const categories=nav.locator('.category-nav-link');
  await expect.poll(()=>categories.count()).toBeGreaterThan(1);
  const first=categories.nth(0),second=categories.nth(1);
  const firstName=(await first.textContent())!.trim(),secondName=(await second.textContent())!.trim();
  await first.click();await expect(nav.getByRole('link',{name:firstName,exact:true})).toHaveAttribute('aria-current','page');
  await expect(all).not.toHaveAttribute('aria-current','page');
  await nav.getByRole('link',{name:secondName,exact:true}).click();
  await expect(nav.getByRole('link',{name:secondName,exact:true})).toHaveAttribute('aria-current','page');
  await page.reload();await expect(nav.getByRole('link',{name:secondName,exact:true})).toHaveAttribute('aria-current','page');
  await page.goBack();await expect(nav.getByRole('link',{name:firstName,exact:true})).toHaveAttribute('aria-current','page');
  await all.click();await expect(all).toHaveAttribute('aria-current','page');
 }
 await page.close();
});

test('Blocked popup: open Wallet link, locked refresh, decline and preserved Partner cart',async({browser})=>{
 const partner=await login(browser,2,'customer-low');await partner.setViewportSize({width:390,height:844});
 const qid=await partner.evaluate(async()=>{
  const u=await(await fetch('/api/auth/me')).json();const headers={'Content-Type':'application/json','X-CSRF-Token':u.csrf};
  async function post(path:string,body:any,method='POST'){const r=await fetch('/api'+path,{method,headers,body:JSON.stringify(body)});if(!r.ok)throw Error('Test setup endpoint failed');return r.json();}
  const dataset=await(await fetch('/api/addresses/dataset')).json();const a=await post('/commerce/addresses',{recipient:'Nguyễn An',phone:'0901234567',street:'123 Phố Hàng Bài',city:'Thành phố Hà Nội',ward:'Phường Hoàn Kiếm',province_code:'01',ward_code:'00070',dataset_version:dataset.version});
  await post('/commerce/stores/partner/cart',{product_id:'p-ceramics',quantity:1},'PUT');return (await post('/commerce/stores/partner/quotes',{address_id:a.id,offer_id:'gold-living',payment_method:'COD'})).id;
 });
 await partner.goto(origins[2]+'/partner/checkout?quote='+qid);await partner.evaluate(()=>{window.open=()=>null;});
 await partner.getByRole('button',{name:'Mở Customer Wallet ↗',exact:true}).click();
 await expect(partner.getByText('Trình duyệt đã chặn tab mới.',{exact:false})).toBeVisible();
 const link=partner.getByRole('link',{name:'Mở ví trong tab mới ↗',exact:true});
 const [wallet]=await Promise.all([partner.context().waitForEvent('page'),link.click()]);
 await signin(wallet,'customer-low');await wallet.reload();await expect(wallet.getByText('Ví đang khóa',{exact:true})).toBeVisible();
 await unlock(wallet,true);await wallet.getByRole('button',{name:'Xem yêu cầu & dữ liệu chia sẻ →',exact:true}).click();
 await wallet.getByRole('button',{name:'Từ chối chia sẻ',exact:true}).click();await expect(wallet.getByText('Bạn chưa chia sẻ bằng chứng.',{exact:false})).toBeVisible();
 await wallet.reload();await expect(wallet.getByText('Bạn chưa chia sẻ bằng chứng.',{exact:false})).toBeVisible();
 const [back]=await Promise.all([wallet.context().waitForEvent('page'),wallet.getByRole('link',{name:'Quay về cửa hàng ↗',exact:true}).click()]);
 await expect(back).toHaveURL(new RegExp('quote='+qid));
 await partner.getByRole('button',{name:'Kiểm tra trạng thái',exact:true}).click();
 await expect(partner.getByText('Bạn đã từ chối. Có thể mua không dùng ưu đãi.')).toBeVisible();
 await expect(partner.getByText('Đã xác minh điều kiện. Ưu đãi đã được áp vào đúng giao dịch này.')).toHaveCount(0);
 await partner.goto(origins[2]+'/partner/cart');await expect(partner.locator('.cart-item')).toHaveCount(1);
 await partner.screenshot({path:'test-results/ecosystem/blocked-popup-declined-cart-390.png',fullPage:true});await partner.context().close();
});

test('Authenticated application routes load within role, with desktop/mobile layout and no API errors',async({browser})=>{
 test.setTimeout(180000);
 const cases:[number,string,string[]][]=[[0,'shopper',['/eshop/cart','/eshop/orders','/eshop/membership']],[1,'eshop',['/','/catalog','/membership','/sync']],[2,'store',['/staff','/staff/catalog','/staff/offers']],[3,'shopper',['/']],[4,'marketplace',['/','/issuance','/source','/sync']],[5,'logistics',['/','/issuance','/source']],[6,'partner',['/']],[7,'admin',['/','/users','/registry','/policies','/circuits','/audit']],[1,'business',['/?page=profile','/?page=report','/?page=credentials','/?page=cases']]];
 for(const [i,account,paths] of cases){const page=await login(browser,i,account);const failures:string[]=[];page.on('response',r=>{if(r.url().includes('/api/')&&r.status()>=400)failures.push(new URL(r.url()).pathname+':'+r.status());});for(const path of paths){await page.goto(origins[i]+path);await expect(page.locator('h1').first()).toBeVisible();await page.waitForLoadState('networkidle');await expect(page.getByRole('alert')).toHaveCount(0);await productCopy(page);for(const width of [390,1366]){await page.setViewportSize({width,height:900});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true);} }expect(failures).toEqual([]);await page.screenshot({path:`test-results/ecosystem/authenticated-${i+1}-${account}-1366.png`,fullPage:true});await page.setViewportSize({width:390,height:900});await page.screenshot({path:`test-results/ecosystem/authenticated-${i+1}-${account}-390.png`,fullPage:true});await page.context().close();}
});


test('Product copy on public details, policies, staff dialogs and access-controlled internal tools',async({browser})=>{
 test.setTimeout(180000);
 const ctx=await browser.newContext(),page=await ctx.newPage();
 for(const [i,paths] of [[0,['/eshop/p/e-set','/eshop/catalog','/eshop/cart','/policies/shipping','/policies/returns','/policies/contact','/policies/terms','/policies/privacy']],[2,['/partner/p/p-tea','/partner/p/p-care','/partner/offers','/policies/shipping','/policies/terms']]] as [number,string[]][]){
  for(const path of paths){await page.goto(origins[i]+path);await page.waitForLoadState('networkidle');await productCopy(page);if(i===2){await expect(page).toHaveTitle('Lumi Home · Partner Store');await expect(page.locator('.shop-header .brand')).toContainText('Lumi Home');}}
 }
 await page.goto(origins[7]+'/demo');await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();await expect(page.getByRole('heading',{name:'Cổng trình diễn nội bộ'})).toHaveCount(0);
 await page.goto(origins[7]+'/tools/diagnostics');await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();await expect(page.locator('pre')).toHaveCount(0);
 await signin(page,'admin');await expect(page.getByRole('heading',{name:'Công cụ phát triển nội bộ'})).toBeVisible();
 await page.goto(origins[7]+'/demo');await expect(page.getByRole('heading',{name:'Cổng trình diễn nội bộ'})).toBeVisible();
 const staff=await login(browser,1,'eshop');await staff.getByRole('button').filter({has:staff.locator('span strong')}).first().click();await staff.waitForLoadState('networkidle');await productCopy(staff);
 await staff.getByRole('button',{name:'Ghi nhận: Đã xác nhận',exact:true}).count().then(async n=>{if(n){await staff.getByRole('button',{name:'Ghi nhận: Đã xác nhận',exact:true}).click();await productCopy(staff);await staff.getByRole('button',{name:'Quay lại',exact:true}).click();}});
 await staff.goto(origins[1]+'/catalog');await staff.getByRole('button',{name:'Chỉnh sửa',exact:true}).first().click();await expect(staff.locator('select[name="image"] option[value="/products/lamp.svg"]')).toHaveText('Đèn bàn');await productCopy(staff);await staff.getByRole('button',{name:'Hủy chỉnh sửa',exact:true}).click();
 await staff.goto(origins[1]+'/membership');const snapshot=staff.getByRole('button',{name:'Xem số liệu xác nhận',exact:true});if(await snapshot.count()){await snapshot.first().click();await expect(staff.getByRole('heading',{name:/Số liệu xác nhận/})).toBeVisible();await productCopy(staff);}
 const wallet=await login(browser,3,'shopper');await wallet.getByLabel('Mật khẩu ví',{exact:true}).fill(pass);await wallet.getByLabel('Khôi phục bản sao lưu').setInputFiles({name:'invalid-wallet.json',mimeType:'application/json',buffer:Buffer.from('{invalid-json')});await expect(wallet.getByRole('alert')).toHaveText('Không đọc được nội dung tệp. Vui lòng chọn bản sao lưu ví hợp lệ.');await productCopy(wallet);await wallet.context().close();
 await staff.context().close();await ctx.close();
});
