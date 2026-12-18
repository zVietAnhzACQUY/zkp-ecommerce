import {PARTNER_BRAND} from './brand';
// Presentation aliases only. Never rewrite IDs, signed envelopes or stored history.
import type {Row} from './api';

const issuers:Record<string,string>={eshop:'ABC Shop',marketplace:'Order Data Issuer',logistics:'Logistics Issuer',store:`${PARTNER_BRAND}`,partner:'Business Partner',platform:'Nền tảng','business-demo':'ABC Shop'};
export const issuerName=(id:string)=>issuers[id]??id;
export const roleName=(role:string)=>({CUSTOMER:'Khách hàng',BUSINESS:'Doanh nghiệp',ESHOP_ISSUER:'Nhân viên ABC',PARTNER_STORE:'Nhân viên cửa hàng',MARKETPLACE_ISSUER:'Nhân viên dữ liệu đơn hàng',LOGISTICS_ISSUER:'Nhân viên vận chuyển',BUSINESS_PARTNER:'Đối tác kinh doanh',ADMIN:'Quản trị viên'} as Record<string,string>)[role]??'Thành viên';
export const metricName=(key:string)=>({spending:'Chi tiêu hợp lệ',completed:'Đơn hoàn tất đủ điều kiện',cancelled:'Hủy trước bàn giao',total:'Tổng đơn hợp lệ',h_o:'Bàn giao tại nguồn đơn hàng',t:'Tổng đơn hợp lệ',c:'Hủy trước bàn giao',h:'Đã bàn giao',d:'Giao thành công'} as Record<string,string>)[key]??'Chỉ số';
export const paymentEventName=(kind:string)=>({CUSTOMER_CLAIM:'Khách yêu cầu kiểm tra',PAID:'Đã ghi nhận thu tiền',FAILED:'Thanh toán không thành công',REFUND_CANCELLED:'Hoàn tiền đơn hủy',REFUND:'Đã ghi nhận hoàn tiền',REFUND_GOODS:'Hoàn tiền hàng',SEED_SIMULATED_COLLECTION:'Đã ghi nhận thu tiền',LEGACY_COD_COLLECTION:'Đã ghi nhận thu khi giao'} as Record<string,string>)[kind]??'Cập nhật thanh toán';
export const inventoryReason=(reason:string)=>({ORDER_PLACED:'Giữ hàng cho đơn mới',ORDER_RESERVATION:'Giữ hàng cho đơn mới',CANCELLATION_RETURN:'Hoàn tồn do hủy đơn',INITIAL_STOCK:'Nhập tồn ban đầu',STAFF_ADJUSTMENT:'Điều chỉnh tồn kho',ORDER_CANCELLED:'Hoàn tồn do hủy đơn',FULL_RETURN:'Nhận lại toàn bộ hàng',STAFF_INITIAL:'Nhập tồn ban đầu',STAFF_EDIT:'Điều chỉnh tồn kho',PLACE:'Giữ hàng cho đơn mới',CANCEL:'Hoàn tồn do hủy đơn',RETURN:'Nhận lại hàng',INITIAL:'Nhập tồn ban đầu',EDIT:'Điều chỉnh tồn kho'} as Record<string,string>)[reason]??'Điều chỉnh tồn kho';
export const syncEventName=(kind:string)=>({ORDER_CREATED:'Đơn hàng mới',ORDER_PENDING:'Đơn chờ xác nhận',ORDER_CONFIRMED:'Đơn đã xác nhận',ORDER_SHIPPED:'Đơn đang giao',ORDER_DELIVERED:'Đơn đã giao',ORDER_COMPLETED:'Đơn hoàn tất',ORDER_CANCELLED:'Đơn đã hủy',ORDER_STATE:'Trạng thái đơn hàng',ORDER_STATE_CHANGED:'Trạng thái đơn hàng',ORDER_REFUNDED:'Hoàn tiền',REFUND:'Hoàn tiền'} as Record<string,string>)[kind]??'Cập nhật đơn hàng';

const descriptions:Record<string,[string,string]>={
 'e-set':['Bộ nội thất mô phỏng gồm ghế gỗ, bàn trà và đèn đọc. Gỗ sồi, vải màu tự nhiên; thông tin kích thước được xác nhận trước giao hàng COD mô phỏng.','Bộ nội thất gồm ghế gỗ, bàn trà và đèn đọc. Gỗ sồi, vải màu tự nhiên; kiểm tra thông tin kích thước trước khi đặt hàng.'],
 'p-tea':['Hộp trà mô phỏng 100 g, vị trà đậm dịu. Bảo quản kín nơi khô ráo; bao bì và nội dung phục vụ thực nghiệm mua sắm.','Hộp trà 100 g, vị trà đậm dịu. Bảo quản kín nơi khô ráo.'],
 'p-care':['Bộ xà phòng thực vật và khăn mặt cotton phục vụ catalog mô phỏng. Hương dịu, đóng gói giấy. Không có tuyên bố điều trị.','Bộ xà phòng thực vật và khăn mặt cotton. Hương dịu, đóng gói giấy. Sản phẩm không dùng để điều trị.']
};
export function productDescription(p:Row){const alias=descriptions[p.id];return alias&&p.description===alias[0]?alias[1]:p.description;}
export function profileDescription(value:string){return value==='Doanh nghiệp mô phỏng kinh doanh đồ dùng gia đình, đề nghị hợp tác phân phối với đối tác.'?'Kinh doanh đồ dùng gia đình, tìm kiếm đối tác hợp tác phân phối.':value;}
export function orderLineName(order:Row,line:Row){return order.origin==='SEED'&&line.name==='Đơn lịch sử mô phỏng · đồ dùng gia đình'?'Đồ dùng gia đình':line.name;}
const systemNotes:Record<string,string>={
 'Đặt hàng COD mô phỏng, đã giữ tồn kho.':'Đã đặt hàng và giữ hàng. Thanh toán khi nhận hàng.',
 'Đặt hàng chuyển khoản mô phỏng, đã giữ tồn kho.':'Đã đặt hàng và giữ hàng. Chờ kiểm tra thanh toán.',
 'Đặt hàng ví thanh toán mô phỏng, đã giữ tồn kho.':'Đã đặt hàng và giữ hàng. Chờ kiểm tra thanh toán.',
 'Nhân viên ghi nhận sự kiện mô phỏng.':'Nhân viên đã cập nhật trạng thái đơn hàng.',
 'Lịch sử seed; không trừ tồn kho hiện tại.':'Đã ghi nhận đơn hàng trong lịch sử.',
 'Hoàn tiền trong lịch sử mô phỏng':'Đã ghi nhận hoàn tiền trong lịch sử.'
};
export const systemNote=(value:string)=>systemNotes[value]??value;
