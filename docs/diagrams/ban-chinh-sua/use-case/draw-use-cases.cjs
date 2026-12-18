// Rebuild the three thesis use-case diagrams as editable SVG and print PNG.
// Run with: node docs/diagrams/ban-chinh-sua/use-case/draw-use-cases.js
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const out = __dirname;
const ink = '#343434';
const font = 'Times New Roman, Times, serif';
const escapeXml = value => value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

function drawing(width, height, title, caption) {
  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`,
    `<rect width="${width}" height="${height}" fill="white"/>`,
    `<rect x="170" y="25" width="950" height="${height - 100}" fill="none" stroke="${ink}" stroke-width="1.6"/>`
  ];
  function label(x, y, value, size = 24, bold = false) {
    const lines = value.split('|');
    lines.forEach((line, index) => {
      const yy = y + (index - (lines.length - 1) / 2) * size * 1.12 + size * .35;
      parts.push(`<text x="${x}" y="${yy}" fill="#222" font-family="${font}" font-size="${size}" font-weight="${bold ? 700 : 400}" text-anchor="middle">${escapeXml(line)}</text>`);
    });
  }
  function route(d, dashed = false) {
    parts.push(`<path d="${d}" fill="none" stroke="${ink}" stroke-width="1.45"${dashed ? ' stroke-dasharray="7 6"' : ''}/>`);
  }
  function actor(x, y, name) {
    parts.push(`<circle cx="${x}" cy="${y - 42}" r="12" fill="white" stroke="${ink}" stroke-width="1.5"/>`);
    route(`M${x} ${y - 30}V${y + 20}M${x} ${y - 10}L${x - 23} ${y + 9}M${x} ${y - 10}L${x + 23} ${y + 9}M${x} ${y + 20}L${x - 23} ${y + 51}M${x} ${y + 20}L${x + 23} ${y + 51}`);
    label(x, y + 83, name, 19, true);
  }
  function uc(x, y, name, rx = 185) {
    parts.push(`<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="36" fill="white" stroke="${ink}" stroke-width="1.45"/>`);
    label(x, y, name, 23);
  }
  function edge(x1, y1, x2, y2) { route(`M${x1} ${y1}L${x2} ${y2}`); }
  function include(x1, y1, x2, y2, labelX, labelY) {
    route(`M${x1} ${y1}L${x2} ${y2}`, true);
    const a = Math.atan2(y2 - y1, x2 - x1);
    const bx = x2 - 14 * Math.cos(a), by = y2 - 14 * Math.sin(a);
    const px = 7 * Math.sin(a), py = -7 * Math.cos(a);
    route(`M${bx + px} ${by + py}L${x2} ${y2}L${bx - px} ${by - py}`);
    label(labelX, labelY, '«include»', 18);
  }
  label(645, 60, title, 24, true);
  return { parts, label, actor, uc, edge, include, finish() {
    label(width / 2, height - 32, caption, 22);
    return parts.join('') + '</svg>';
  }};
}

function overview() {
  const g = drawing(1300, 1530, 'Hệ thống thương mại điện tử ứng dụng ZKP', 'Hình 2.1. Biểu đồ Use Case tổng quát của hệ thống');
  const left = [
    [170, 'Mua sắm'], [255, 'Tiếp nhận và quản lý|xác nhận khách hàng'], [340, 'Chứng minh điều kiện|nhận ưu đãi'],
    [505, 'Tiếp nhận và quản lý|hai xác nhận'], [590, 'Chứng minh|điều kiện vận hành'], [675, 'Gửi và theo dõi|hồ sơ hợp tác'],
    [865, 'Kiểm tra và chốt|danh sách bàn giao'], [955, 'Phát hành|xác nhận đơn hàng'],
    [1230, 'Xem kết quả xác minh'], [1320, 'Xử lý ưu đãi']
  ];
  const right = [
    [170, 'Quản lý đơn hàng'], [255, 'Phát hành xác nhận|dữ liệu khách hàng'],
    [505, 'Xem hồ sơ hợp tác'], [590, 'Yêu cầu chứng minh|điều kiện vận hành'], [675, 'Ghi nhận quyết định|hợp tác'],
    [865, 'Kiểm tra dữ liệu|giao nhận'], [955, 'Phát hành|xác nhận logistics'],
    [1230, 'Quản lý tài khoản|và phân quyền'], [1320, 'Quản lý cấu hình|hệ thống']
  ];
  left.forEach(([y, t]) => g.uc(420, y, t));
  right.forEach(([y, t]) => g.uc(870, y, t));
  [[80, 250, 'Khách hàng', [170,255,340]],
   [80, 590, 'Đại diện|ABC Shop|(Holder)', [505,590,675]],
   [80, 905, 'Nhân viên|Order Data Issuer', [865,955]],
   [80, 1280, 'Nhân viên|Lumi Home', [1230,1320]]]
    .forEach(([x, y, t, ys]) => { g.actor(x,y,t); ys.forEach(v => g.edge(x,y-10,235,v)); });
  [[1220, 220, 'Nhân viên|ABC Shop', [170,255]],
   [1220, 590, 'Đại diện|Business Partner', [505,590,675]],
   [1220, 905, 'Nhân viên|Logistics Issuer', [865,955]],
   [1220, 1280, 'Quản trị viên|hệ thống', [1230,1320]]]
    .forEach(([x, y, t, ys]) => { g.actor(x,y,t); ys.forEach(v => g.edge(x,y-10,1055,v)); });
  return g.finish();
}

function customer() {
  const g = drawing(1300, 1120, 'Xác minh điều kiện nhận ưu đãi của khách hàng', 'Hình 2.2. Biểu đồ Use Case kịch bản khách hàng');
  [[145,'Đề nghị cấp|xác nhận dữ liệu'],[280,'Tiếp nhận và quản lý|xác nhận trong ví'],
   [415,'Lựa chọn ưu đãi và|yêu cầu xác minh'],[550,'Xem và phản hồi|yêu cầu chứng minh'],
   [685,'Tạo và gửi|bằng chứng ZKP']].forEach(([y,t]) => {g.uc(420,y,t);g.edge(80,485,235,y);});
  g.uc(420,930,'Theo dõi kết quả|xác minh');
  g.actor(80,495,'Khách hàng|(Holder)');
  g.edge(103,504,235,930);
  g.uc(870,190,'Kiểm tra dữ liệu|mua hàng');
  g.uc(870,315,'Phát hành xác nhận|dữ liệu khách hàng');
  g.actor(1220,250,'Nhân viên|ABC Shop|(Issuer)');
  g.edge(1220,240,1055,315);
  g.include(870,279,870,226,962,252);
  g.uc(870,735,'Xử lý ưu đãi');
  g.actor(1220,800,'Nhân viên|Lumi Home|(Verifier)');
  g.edge(1220,790,1055,735);
  g.edge(1220,790,605,930);
  return g.finish();
}

function business() {
  const g = drawing(1300, 1370, 'Chứng minh điều kiện vận hành của doanh nghiệp', 'Hình 2.3. Biểu đồ Use Case kịch bản doanh nghiệp');
  [[150,'Đề nghị cấp|hai xác nhận dữ liệu'],[250,'Tiếp nhận và quản lý|hai xác nhận'],
   [350,'Gửi và theo dõi|hồ sơ hợp tác'],[450,'Xem và phản hồi|yêu cầu chứng minh'],
   [550,'Tạo và gửi|bằng chứng ZKP']].forEach(([y,t])=>{g.uc(420,y,t);g.edge(80,340,235,y);});
  g.actor(80,350,'Đại diện|ABC Shop|(Holder)');
  [[790,'Xem hồ sơ|đề nghị hợp tác'],[890,'Yêu cầu chứng minh|điều kiện vận hành'],
   [990,'Xem kết quả xác minh'],[1090,'Ghi nhận|quyết định hợp tác']]
    .forEach(([y,t])=>{g.uc(420,y,t);g.edge(80,940,235,y);});
  g.actor(80,950,'Đại diện|Business Partner|(Verifier)');
  [[150,'Chốt danh sách|đơn bàn giao'],[250,'Kiểm tra dữ liệu|đơn hàng'],[350,'Phát hành|xác nhận đơn hàng']]
    .forEach(([y,t])=>g.uc(870,y,t));
  g.actor(1220,250,'Nhân viên|Order Data|Issuer');
  g.edge(1220,240,1055,150);
  g.edge(1220,240,1055,350);
  g.uc(870,655,'Đối soát danh sách|đơn bàn giao');
  g.uc(870,985,'Phát hành|xác nhận logistics');
  g.uc(870,1090,'Kiểm tra dữ liệu|giao nhận');
  g.actor(1220,1030,'Nhân viên|Logistics|Issuer');
  g.edge(1220,1020,1055,985);
  g.include(870,314,870,286,963,300);
  g.include(870,386,870,619,963,506);
  g.include(870,949,870,691,963,822);
  g.include(870,1021,870,1054,963,1036);
  return g.finish();
}

async function main() {
  const figures = [['hinh-2-1-use-case-moi', overview()], ['hinh-2-2-use-case-moi', customer()], ['hinh-2-3-use-case-moi', business()]];
  const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true });
  try {
    for (const [name, svg] of figures) {
      fs.writeFileSync(path.join(out, name + '.svg'), svg, 'utf8');
      const width = Number(svg.match(/width="(\d+)"/)[1]);
      const height = Number(svg.match(/height="(\d+)"/)[1]);
      for (const [suffix, scale] of [['', 2], ['-preview', .75]]) {
        const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
        await page.setContent('<style>body{margin:0}</style>' + svg);
        await page.screenshot({ path: path.join(out, name + suffix + '.png') });
        await page.close();
      }
    }
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
