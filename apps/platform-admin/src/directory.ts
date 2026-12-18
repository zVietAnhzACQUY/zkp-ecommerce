import {api, ApiError, userMessage} from '../../web/src/product/api';
import {organizationDisplayName, PARTNER_BRAND} from '../../web/src/product/brand';

export type Account = {
  id: string; email: string; org: string; role: string; disabled: boolean; data_origin: string;
};
export type Organization = {id: string; name: string; kind: string};
export type AuditEntry = {id: string; created_at: number; actor_id: string; action: string; target_id: string};
export type Access = Record<string, string[]>;
export type Key = {id: string; issuer_id: string; schema_id: string; state: string; valid_to: number};
export type Policy = {id: string; scenario: string; version: number; enabled: boolean; parameters: Record<string, number>};
export type Circuit = {id: string; version: number; state: string; integrity: string; constraints: number | null};

export const pages = {
  overview: ['Tổng quan', 'grid'],
  organizations: ['Tổ chức', 'building'],
  users: ['Tài khoản', 'users'],
  roles: ['Vai trò và quyền', 'shield'],
  audit: ['Nhật ký quản trị', 'history'],
  registry: ['Khóa phát hành', 'key'],
  policies: ['Chính sách', 'sliders'],
  circuits: ['Bộ xác minh', 'cpu'],
} as const;
export type Page = keyof typeof pages;
export const pathOf = (page: Page) => page === 'overview' ? '/' : '/' + page;
export const roleLabels: Record<string, string> = {
  CUSTOMER: 'Khách hàng', BUSINESS: 'Đại diện doanh nghiệp', ESHOP_ISSUER: 'Nhân viên ABC Shop',
  PARTNER_STORE: 'Nhân viên cửa hàng đối tác', MARKETPLACE_ISSUER: 'Nhân viên dữ liệu đơn hàng',
  LOGISTICS_ISSUER: 'Nhân viên giao nhận', BUSINESS_PARTNER: 'Đối tác kinh doanh', ADMIN: 'Quản trị viên',
};
export const roleScope: Record<string, string> = {
  CUSTOMER: 'Mua hàng và sử dụng ví cá nhân (Holder)',
  BUSINESS: 'Quản lý ví doanh nghiệp (Holder) và gửi hồ sơ hợp tác',
  ESHOP_ISSUER: 'Quản lý đơn hàng và duyệt cấp xác nhận khách hàng (Issuer)',
  PARTNER_STORE: 'Quản lý ưu đãi tại cửa hàng đối tác (Verifier)',
  MARKETPLACE_ISSUER: 'Chốt danh sách bàn giao và cấp xác nhận đơn hàng (Issuer)',
  LOGISTICS_ISSUER: 'Kiểm tra giao nhận và cấp xác nhận logistics (Issuer)',
  BUSINESS_PARTNER: 'Yêu cầu chứng minh, xem kết quả và quyết định hợp tác (Verifier)',
  ADMIN: 'Quản lý truy cập tài khoản và theo dõi cấu hình nền tảng',
};
export const appNames: Record<string, string> = {
  'abc-shop': 'ABC Shop', 'abc-business': 'ABC Business Portal', 'customer-wallet': 'Customer Wallet',
  'partner-store': PARTNER_BRAND, 'order-data-issuer': 'Order Data Issuer', 'logistics-issuer': 'Logistics Issuer',
  'business-partner': 'Business Partner', 'platform-admin': 'Platform Administration',
};
export const kinds: Record<string, string> = {
  ISSUER: 'Đơn vị phát hành', MERCHANT_HOLDER: 'Cửa hàng nguồn', MERCHANT_VERIFIER: 'Cửa hàng đối tác',
  VERIFIER: 'Đối tác xác minh', ADMIN: 'Quản trị nền tảng',
};
export const actionLabels: Record<string, string> = {
  LOGIN: 'Đăng nhập', USER_STATE: 'Thay đổi trạng thái tài khoản', CREATE_ACCOUNT: 'Tạo tài khoản',
  POLICY_STATE: 'Thay đổi trạng thái chính sách', ROTATE_KEY: 'Luân chuyển khóa',
  KEY_RETIRED: 'Ngừng sử dụng khóa', KEY_COMPROMISED: 'Đánh dấu khóa bị lộ',
  CIRCUIT_PAUSED: 'Tạm dừng bộ xác minh', CIRCUIT_ACTIVE: 'Kích hoạt bộ xác minh',
};

export const byName = (a: string, b: string) => a.localeCompare(b, 'vi', {numeric: true});
export const orgName = (org: Organization) => organizationDisplayName(org.id, org.name);
export const roleName = (role: string) => roleLabels[role] ?? role;
export const dateTime = (seconds: number) => new Date(seconds * 1000).toLocaleString('vi-VN', {
  hour: '2-digit', minute: '2-digit', second: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric',
});
export function counts<T>(rows: T[], key: (row: T) => string) {
  const result = new Map<string, number>();
  for (const row of rows) result.set(key(row), (result.get(key(row)) ?? 0) + 1);
  return result;
}
export function errorText(e: unknown) {
  if (e instanceof ApiError && e.status === 401 && e.code !== 'INVALID_LOGIN') {
    location.replace('/login');
    return 'Phiên đăng nhập đã hết hạn.';
  }
  if (e instanceof ApiError && e.status === 403 && e.code === 'APP_ROLE_FORBIDDEN')
    return 'Tài khoản này không có quyền truy cập trang quản trị.';
  return userMessage(e);
}

export type Directory = {
  accounts: Account[]; orgs: Organization[]; roles: Access; events: AuditEntry[];
  keys: Key[]; policies: Policy[]; circuits: Circuit[];
};
async function list<T>(path: string): Promise<T[]> {
  const rows = await api(path);
  if (!Array.isArray(rows)) throw new Error('Danh sách trả về không hợp lệ.');
  return rows;
}
export async function loadDirectory(page: Page): Promise<Directory> {
  const directory: Directory = {accounts: [], orgs: [], roles: {}, events: [], keys: [], policies: [], circuits: []};
  const jobs: Promise<void>[] = [];
  // Each view requests only the reference data it uses.
  if (['overview','organizations','users','roles','audit'].includes(page)) {
    jobs.push(list<Account>('/admin/users').then(rows => {
      directory.accounts = rows.filter(a => a.data_origin !== 'TEST').sort((a,b) => byName(a.email,b.email));
    }));
  }
  if (['overview','organizations','users','registry'].includes(page))
    jobs.push(list<Organization>('/ecosystem/admin/organizations').then(rows => {
      directory.orgs = rows.sort((a,b) => byName(orgName(a),orgName(b)));
    }));
  if (page === 'roles' || page === 'users')
    jobs.push(api('/ecosystem/admin/roles').then(roles => {directory.roles = roles;}));
  if (page === 'overview' || page === 'audit')
    jobs.push(list<AuditEntry>('/admin/audit').then(rows => {
      directory.events = rows.filter(e => Object.hasOwn(actionLabels, e.action));
    }));
  if (page === 'registry') directory.keys = await list<Key>('/admin/registry');
  if (page === 'policies') directory.policies = await list<Policy>('/admin/policies');
  if (page === 'circuits') directory.circuits = await list<Circuit>('/ecosystem/admin/circuits');
  await Promise.all(jobs);
  return directory;
}
