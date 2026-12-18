import {test, expect, type Page} from '@playwright/test';
import {readFileSync} from 'node:fs';

const origin = 'http://localhost:5318';
const password = readFileSync('.env','utf8').split(/\r?\n/).find(l=>l.startsWith('DEMO_PASSWORD='))!.slice(14);
test.skip(process.env.ZKP_ISOLATED_E2E!=='1','Requires isolated accounts');

async function login(page:Page, account='admin') {
  await page.getByLabel('Email',{exact:true}).fill(account+'@demo.local');
  await page.getByLabel('Mật khẩu',{exact:true}).fill(password);
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
}
async function capture(page:Page, name:string) {
  await page.screenshot({path:test.info().outputPath(name+'.png'),fullPage:true});
}
test('Platform admin: role gate, directory, account states and administrative log',async({page})=>{
  const writes:string[] = [];
  const failures:string[] = [];
  page.on('pageerror',e=>failures.push(e.message));
  page.on('request',r=>{
    const path = new URL(r.url()).pathname;
    if(r.method()!=='GET' && !path.startsWith('/api/auth/')) writes.push(path);
  });
  await page.setViewportSize({width:1366,height:820});
  await page.goto(origin+'/users');
  await expect(page.getByLabel('Email')).toBeVisible();
  await capture(page,'login');
  await login(page,'shopper');
  await expect(page.getByRole('alert')).toContainText('không có quyền');
  await expect(page.getByRole('table')).toHaveCount(0);
  await login(page);
  await expect(page.getByRole('table')).toBeVisible();
  await expect(page.getByRole('row').filter({hasText:'admin@demo.local'}).getByText('Bạn')).toBeVisible();
  const search = page.getByRole('searchbox');
  await page.getByLabel('Tất cả tổ chức').selectOption('eshop');
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await page.getByLabel('Tất cả vai trò').selectOption('CUSTOMER');
  await expect(page.getByText('Không tìm thấy bản ghi phù hợp.')).toBeVisible();
  await page.getByText('Xóa lọc').click();
  await expect(page.getByLabel('Trang sau')).toBeEnabled();
  await page.getByLabel('Trang sau').click();
  await expect(page.getByText('Trang 2 / 2')).toBeVisible();
  await page.getByLabel('Trang trước').click();
  await search.fill('customer-low@');
  await page.getByRole('button',{name:/customer-low@/}).click();
  await expect(page.getByRole('dialog')).toContainText('Customer Wallet');
  await page.keyboard.press('Escape');
  await page.getByRole('button',{name:'Khóa',exact:true}).click();
  await expect(page.getByRole('dialog')).toContainText('Mọi phiên');
  await capture(page,'confirm');
  await page.getByText('Hủy',{exact:true}).click();
  expect(writes).toEqual([]);
  const endpoint = '/api/admin/users/customer-low/state';
  try {
    await page.getByRole('button',{name:'Khóa',exact:true}).click();
    await page.getByText('Xác nhận khóa',{exact:true}).click();
    await expect(page.getByText(/Đã khóa tài khoản customer-low/)).toBeVisible();
    await page.goto(origin+'/?');
    await expect(page.locator('.metric[href*="locked"] b')).toHaveText('1');
    await page.locator('.metric[href*="locked"]').click();
    await expect(page.getByLabel('Tất cả trạng thái')).toHaveValue('locked');
    await expect(page.locator('tbody tr')).toHaveCount(1);
    await page.getByRole('button',{name:'Mở khóa',exact:true}).click();
    await page.getByText('Xác nhận mở khóa',{exact:true}).click();
    await expect(page.getByText(/Đã mở khóa tài khoản customer-low/)).toBeVisible();
    await page.getByText('Xem nhật ký').click();
    await expect(page.locator('tbody tr').filter({hasText:'customer-low@demo.local'})).toHaveCount(2);
    expect(writes).toEqual([endpoint,endpoint]);
  } finally {
    if(writes.length===1) {
      const me = await (await page.request.get(origin+'/api/auth/me')).json();
      await page.request.post(origin+endpoint,{headers:{Origin:origin,'X-CSRF-Token':me.csrf},data:{disabled:false}});
    }
  }
  await page.goto(origin+'/organizations');
  await search.fill('LUMI');
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await page.getByLabel('Xem Lumi Home').click();
  await page.getByText('Xem danh sách tài khoản').click();
  await expect(page.getByLabel('Tất cả tổ chức')).toHaveValue('store');
  await page.goto(origin+'/roles');
  await search.fill('quan tri vien');
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await expect(page.locator('tbody')).toContainText('Platform Administration');
  for(const path of ['/','/organizations','/users','/roles','/audit','/registry','/policies','/circuits']) {
    await page.goto(origin+path);
    await expect(page.getByRole('table')).toBeVisible();
    await expect(page.locator('.health.ok')).toBeVisible();
    await expect(page.getByRole('alert')).toHaveCount(0);
    if(['/registry','/policies','/circuits'].includes(path)) await expect(page.locator('tbody button')).toHaveCount(0);
    for(const width of [1366,1024,390]) {
      await page.setViewportSize({width,height:820});
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true);
      if(width===390) expect(await page.locator('.table-scroll').evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
      if(width===1366 || path==='/' || width===390 && path==='/users') await capture(page,(path.slice(1)||'overview')+width);
    }
  }
  await page.getByLabel('Mở menu').click();
  await page.getByLabel('Đăng xuất').click();
  await expect(page.getByLabel('Email')).toBeVisible();
  expect((await page.request.get(origin+'/api/admin/users')).status()).toBe(401);
  expect(failures).toEqual([]);
});

test('Failed directory or health checks do not turn into zero counts or a healthy status',async({page})=>{
  await page.goto(origin+'/login');
  await login(page);
  await expect(page.locator('.metrics')).toBeVisible();
  await page.route('**/api/health',route=>route.abort());
  await page.route('**/api/admin/users',route=>route.abort());
  await page.getByLabel('Làm mới').click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.locator('.metric')).toHaveCount(0);
  await expect(page.locator('.health.failed')).toBeVisible();
  await page.unrouteAll();
  await page.getByText('Thử lại').click();
  await expect(page.locator('.metrics')).toBeVisible();
  await expect(page.locator('.health.ok')).toBeVisible();
});
