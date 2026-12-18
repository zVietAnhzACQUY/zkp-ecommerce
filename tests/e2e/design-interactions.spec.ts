import {test,expect,type Page,type Browser} from '@playwright/test';
import {readFileSync} from 'node:fs';
const password=readFileSync('.env','utf8').split(/\r?\n/).find(l=>l.startsWith('DEMO_PASSWORD='))!.slice(14);
async function login(browser:Browser,origin:string,name:string){const context=await browser.newContext();const page=await context.newPage();await page.goto(origin+'/login');await page.getByLabel('Email',{exact:true}).fill(name+'@demo.local');await page.getByLabel('Mật khẩu',{exact:true}).fill(password);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await expect(page.getByLabel('Mật khẩu',{exact:true})).toHaveCount(0);return page;}
test('Redesigned stores: local images, meaningful categories, filter recovery and live cart quantity',async({browser})=>{
 for(const [origin,slug,id] of [['http://localhost:5313','partner','p-ceramics'],['http://localhost:5311','eshop','e-lamp']]){
  const context=await browser.newContext(),page=await context.newPage();await page.goto(origin+'/');await expect(page.locator('.category-card')).toHaveCount(3);await expect(page.locator('.hero-scene')).toBeVisible();expect(await page.locator('.hero-scene').getAttribute('src')).toMatch(/^\/media\/catalog\//);await expect(page.locator('.product-tag').filter({hasText:'Tuyển chọn'})).toHaveCount(0);
  await page.goto(origin+'/'+slug+'/catalog');
  const sort=page.getByRole('combobox',{name:'Sắp xếp',exact:true});
  await expect(sort.locator('option')).toHaveText(['Tên sản phẩm','Giá tăng dần','Giá giảm dần']);
  await page.locator('.catalog-filters').getByRole('textbox',{name:'Tìm sản phẩm',exact:true}).fill('k');
  await page.getByRole('button',{name:'Tìm & lọc',exact:true}).click();
  await expect(page.locator('.product-card')).toHaveCount(slug==='eshop'?2:1);
  await expect(page.locator('.results-bar')).toContainText((slug==='eshop'?'2':'1')+' sản phẩm phù hợp');
  await page.locator('.catalog-filters').getByRole('textbox',{name:'Tìm sản phẩm',exact:true}).fill(slug==='eshop'?'  KE   BAN  ':'KHAN');
  await page.getByRole('button',{name:'Tìm & lọc',exact:true}).click();
  await expect(page.locator('.product-card')).toHaveCount(1);
  await expect(page.locator('.product-card')).toContainText(slug==='eshop'?'Kệ bàn Gọn':'Khăn linen Nắng');
  await page.goto(origin+'/'+slug+'/catalog?q=khongcoketqua-zzzz');await expect(page.getByText('Không tìm thấy sản phẩm phù hợp.',{exact:false})).toBeVisible();await page.getByRole('link',{name:'Xóa bộ lọc',exact:true}).last().click();await expect(page.locator('.product-card')).toHaveCount(6);await expect(page.locator('.results-bar')).toContainText('6 sản phẩm phù hợp');
  await page.goto(origin+'/'+slug+'/p/'+id);await expect(page.locator('.cart-count')).toHaveText('0');await page.getByRole('button',{name:'Tăng số lượng',exact:true}).click();await page.getByRole('button',{name:'Thêm vào giỏ hàng →',exact:true}).click();await expect(page.getByText('Đã thêm sản phẩm vào giỏ hàng.')).toBeVisible();await expect(page.locator('.cart-count')).toHaveText('2');await page.goto(origin+'/'+slug+'/cart');await expect(page.getByRole('spinbutton',{name:/Số lượng/})).toHaveValue('2');await page.getByRole('button',{name:'Xóa khỏi giỏ',exact:true}).click();await expect(page.getByRole('heading',{name:'Chưa có sản phẩm trong giỏ',exact:true})).toBeVisible();await expect(page.locator('.cart-count')).toHaveText('0');await context.close();
 }
});
test('Issuer review separates reconciliation and source events; issuance filters stay within its own queue',async({browser})=>{
 const page=await login(browser,'http://localhost:5315','marketplace');await expect(page.getByRole('button',{name:'Tổng quan & đối soát',exact:true})).toHaveAttribute('aria-pressed','true');await expect(page.locator('.source-events')).toHaveCount(0);await page.getByRole('button',{name:'Đơn & sự kiện nguồn',exact:true}).click();await expect(page.locator('.source-events tbody tr')).toHaveCount(30);await page.getByLabel('Tìm mã đơn trong trang',{exact:true}).fill('khong-co-ma');await expect(page.getByText('Không có đơn phù hợp trong trang đang xem.',{exact:true})).toBeVisible();await page.getByLabel('Tìm mã đơn trong trang',{exact:true}).fill('');await page.getByRole('button',{name:'Trang sau →',exact:true}).click();await expect(page.locator('.queue-pagination')).toContainText('31–60');await page.goto('http://localhost:5315/issuance');await page.getByLabel('Tìm theo chủ thể',{exact:true}).fill('khong-co-chu-the');await expect(page.getByText('Không có đề nghị phù hợp bộ lọc.',{exact:true})).toBeVisible();await page.context().close();
});
