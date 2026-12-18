// Render the Chapter 2 architecture diagram without changing the original.
// node docs/diagrams/ban-chinh-sua/hinh-2-4-kien-truc.cjs
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const out = __dirname;
const W = 1600, H = 1430;
const stroke = '#444';
const font = 'Arial, sans-serif';
const chunks = [`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="${W}" height="${H}" fill="white"/>`];
const esc = t => t.replaceAll('&', '&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function rect(x,y,w,h,fill='white',sw=1.5) {chunks.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`);}
function line(x1,y1,x2,y2,sw=1.5) {chunks.push(`<path d="M${x1} ${y1}L${x2} ${y2}" fill="none" stroke="${stroke}" stroke-width="${sw}"/>`);}
function text(x,y,t,size=23,bold=false,anchor='middle') {chunks.push(`<text x="${x}" y="${y}" fill="#222" font-family="${font}" font-size="${size}" font-weight="${bold?700:400}" text-anchor="${anchor}">${esc(t)}</text>`);}
function lines(x,y,arr,size=22,gap=29,bold=false) {arr.forEach((t,i)=>text(x,y+i*gap,t,size,bold));}
function arrow(x1,y1,x2,y2,double=false) {
  line(x1,y1,x2,y2,2);
  function head(x,y,dx,dy) {
    const a=Math.atan2(dy,dx),bx=x-13*Math.cos(a),by=y-13*Math.sin(a),px=6*Math.sin(a),py=-6*Math.cos(a);
    chunks.push(`<path d="M${bx+px} ${by+py}L${x} ${y}L${bx-px} ${by-py}Z" fill="${stroke}"/>`);
  }
  head(x2,y2,x2-x1,y2-y1);
  if(double)head(x1,y1,x1-x2,y1-y2);
}
function app(x,y,w,h,title,body,worker) {
  rect(x,y,w,h);
  rect(x,y,w,42,'#f1f1f1');
  text(x+w/2,y+29,title,24,true);
  lines(x+w/2,y+78,body,21,29);
  if(worker) {
    rect(x+15,y+h-125,w-30,110,'#f5f5f5');
    text(x+w/2,y+h-98,'Web Worker (trình duyệt)',20,true);
    lines(x+w/2,y+h-70,['Tạo witness và proof Groth16','Mạch kiểm tra cam kết Poseidon'],19,25);
  }
}
// Application layer.
rect(35,30,1530,630);
rect(35,30,1530,55,'#eeeeee');
text(58,67,'TẦNG ỨNG DỤNG',27,true,'start');
text(60,122,'Tám ứng dụng có địa chỉ riêng, cùng sử dụng Backend FastAPI.',21,false,'start');
const xs=[55,432,809,1186], cw=359;
app(xs[0],145,cw,180,'ABC Shop',['Mua sắm và đặt hàng']);
app(xs[1],145,cw,180,'Lumi Home',['Mua sắm tại cửa hàng đối tác','Hiển thị ưu đãi sau xác minh']);
app(xs[2],145,cw,180,'Order Data Issuer',['Kiểm tra dữ liệu đơn hàng','Chốt danh sách, duyệt cấp xác nhận']);
app(xs[3],145,cw,180,'Logistics Issuer',['Kiểm tra dữ liệu giao nhận','Yêu cầu đối soát, duyệt cấp xác nhận']);
app(xs[0],340,cw,295,'ABC Business Portal',['Quản lý nghiệp vụ ABC Shop','Ví doanh nghiệp, hồ sơ hợp tác'],true);
app(xs[1],340,cw,295,'Customer Wallet',['Quản lý xác nhận khách hàng','Xem và chấp thuận yêu cầu'],true);
app(xs[2],340,cw,295,'Business Partner',['Tiếp nhận hồ sơ doanh nghiệp','Yêu cầu và xem kết quả xác minh','Ghi quyết định hợp tác']);
app(xs[3],340,cw,295,'Platform Administration',['Quản trị tài khoản, phân quyền','Quản lý nguồn và cấu hình']);
// The two Holder applications create proofs locally. Their HTTP requests reach
// FastAPI through each application's own /api/ proxy.
line(235,635,235,670);line(612,635,612,670);line(235,670,612,670);
arrow(423,670,423,820);
text(445,704,'Xuất trình ZKP qua HTTP API',22,true,'start');
lines(620,738,['Proof, tín hiệu công khai','và xác nhận có chữ ký'],20,26);
arrow(1300,660,1300,820,true);
text(1040,707,'HTTP API dùng chung',22,true,'start');
lines(1175,738,['Yêu cầu và phản hồi','của tám ứng dụng'],20,26);
// Server layer.
rect(35,820,1530,400);
rect(35,820,1530,55,'#eeeeee');
text(58,857,'TẦNG MÁY CHỦ',27,true,'start');
rect(55,890,1020,310);
text(565,925,'Các module FastAPI',24,true);
rect(70,943,990,45,'#f4f4f4');
text(565,973,'Xác thực phiên • Kiểm soát truy cập theo vai trò và tổ chức',21);
rect(70,1000,480,83);
lines(310,1034,['Đơn hàng, thanh toán, hoàn tiền','Tổng hợp và đối soát dữ liệu'],20,27);
rect(580,1000,480,83);
lines(820,1034,['Phát hành xác nhận, ký Ed25519','Quản lý khóa và trạng thái xác nhận'],20,27);
rect(70,1095,480,83);
lines(310,1129,['Quản lý yêu cầu và xác minh ZKP','Kiểm tra chữ ký, ngữ cảnh, nonce'],20,27);
rect(580,1095,480,83);
lines(820,1129,['Ưu đãi, hồ sơ và quyết định hợp tác','Quản trị, nhật ký và kết quả'],20,27);
rect(1140,890,405,310);
text(1342,923,'Xử lý mật mã bằng Node.js',23,true);
lines(1342,972,['Poseidon: tính cam kết khi phát hành','Groth16: xác minh proof'],20,30);
line(1165,1024,1520,1024);
lines(1342,1064,['FastAPI khởi chạy tiến trình Node.js','cho từng lệnh tính cam kết','hoặc xác minh proof'],19,28);
arrow(1075,1040,1140,1040,true);
text(1107,1021,'RPC',17,true);
// Database layer.
arrow(565,1220,565,1290,true);
text(900,1263,'Đọc / ghi theo quyền đã kiểm tra',20);
chunks.push('<path d="M260 1305C260 1277 1340 1277 1340 1305V1374C1340 1402 260 1402 260 1374Z" fill="#f2f2f2" stroke="#444" stroke-width="1.5"/>');
chunks.push('<ellipse cx="800" cy="1305" rx="540" ry="23" fill="#f2f2f2" stroke="#444" stroke-width="1.5"/>');
text(800,1351,'PostgreSQL',25,true);
text(800,1380,'Dữ liệu nghiệp vụ • Xác nhận • Yêu cầu • Kết quả • Nhật ký',19);
text(800,1420,'Gói xuất trình không chứa witness hoặc dữ liệu mở cam kết.',19);
chunks.push('</svg>');
const svg=chunks.join('');
const root=path.join(out,'hinh-2-4-kien-truc-moi');
fs.writeFileSync(root+'.svg',svg,'utf8');
(async()=>{
  const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
  try {
    for(const [suffix,scale] of [['',2],['-preview',.75]]) {
      const page=await browser.newPage({viewport:{width:W,height:H},deviceScaleFactor:scale});
      await page.setContent('<style>body{margin:0}</style>'+svg);
      await page.screenshot({path:root+suffix+'.png'});
      await page.close();
    }
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
