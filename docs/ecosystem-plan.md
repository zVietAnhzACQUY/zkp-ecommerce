# Kiến trúc hệ sinh thái — quyết định trước triển khai

02/11/2026. Giữ ngành hàng đồ dùng gia đình/nội thất nhẹ hiện có; không pha thêm ngành cần pháp lý riêng. ABC Shop dùng catalog eshop, Partner Store dùng catalog store. Nhãn ABC thay Kín trên ứng dụng mới, không đổi issuer IDs/domain constants/schema/circuit artifacts.

Baseline trước sửa:3test Node Groth16/golden và39ca witness/R1CS PASS. Đã đọc model/migrations, auth/CSRF, quote/case acceptance, ví/worker, tests và docs. Có backend thật cho mua hàng/COD/tồn/refund/credential/case; thiếu các origin/session, payment attempts, guest cart, outbox, test DB riêng và quản trị vận hành/backup.

## 8 application boundaries

| App | Origin local | Tài khoản/role |
| --- | --- | --- |
| abc-shop | http://abc-shop.localhost:5311 | CUSTOMER |
| abc-business | http://abc-business.localhost:5312 | ESHOP_ISSUER hoặc BUSINESS, quyền nhân viên riêng |
| partner-store | http://partner-store.localhost:5313 | CUSTOMER hoặc PARTNER_STORE với layout vận hành riêng |
| customer-wallet | http://customer-wallet.localhost:5314 | CUSTOMER |
| order-data-issuer | http://order-data-issuer.localhost:5315 | MARKETPLACE_ISSUER (giữ ID marketplace) |
| logistics-issuer | http://logistics-issuer.localhost:5316 | LOGISTICS_ISSUER |
| business-partner | http://business-partner.localhost:5317 | BUSINESS_PARTNER |
| platform-admin | http://platform-admin.localhost:5318 | ADMIN |

Mỗi app có package/entry/config/router/layout và dist riêng; shared UI/API/crypto dùng lại, không nhân bản nghiệp vụ. Vite local proxy cố định X-ZKP-App cho mỗi app. Cookie host-only và tên riêng mỗi app; không cho rằng cổng cách ly cookie. *.localhost được kiểm tra secure context bằng Chromium; không sửa hosts/cài cert toàn máy. Các ứng dụng không mở CORS credential wildcard. Legacy5179 giữ cho hồi quy nghiên cứu, không xem là app thứ9 của sản phẩm.

ABC Shop và Business Portal cùng miền dữ liệu qua API. business-demo là định danh doanh nghiệp mô phỏng ABC để bảo toàn metadata cũ, eshop là merchant. Hai role BUSINESS/ESHOP_ISSUER không ký hoặc hoàn tất thay nhau.

## Cross-app customer flow

Partner tạo quote/request và handoff, lưu creator session, user, request/operation và state hash. URL chỉ có handoff ID/state, không token/credential/opening/witness. Wallet đăng nhập độc lập, kiểm tra đúng tài khoản/handoff/request và claim bằng phiên Wallet. q gắn request trước fullProve. Callback do backend dựng từ allowlist theo app/path, không từ URL client tùy ý.

Popup message chỉ báo cần refresh, kiểm origin chính xác và WindowProxy gửi; không coi message/callback là chứng cứ verify. Cùng-tab là fallback, quote/state giữ server và sessionStorage tại Partner. Partner đọc handoff/quote từ backend, kiểm creator session/state trước cập nhật. Wallet không chia sẻ cookie và local vault của mình với cửa hàng.

B2B chứng minh trong ABC Business Portal sau khi Business Partner gửi request. Hai commitment, hai signature và một circuit giữ nguyên; audience resolve theo verifier app thay vì origin Holder.

## Payment / data boundaries

COD, BANK_SIM, EWALLET_SIM là method; payment/order/delivery state tách nhau. Merchant nội bộ mới xác nhận event đúng amount/source/order; lời khai Customer không là PAID. Late paid sau cancellation được ghi LATE_REVIEW, không hồi sinh đơn hoặc tăng loyalty. Refund kiểm PAID, phần tiền hàng sau discount và shipping riêng; full return không đồng nghĩa tự hoàn tồn.

Outbox source event cùng transaction order, retry/idempotency xử lý sang Order Data Issuer. Không đổi cohort theo payment. Logistics giữ nguồn sự kiện riêng. Nguồn Order Issuer do ABC cung cấp được ghi rõ không phải sự thật ngoài đời độc lập.

Test chuyển sang database tạm mới/keys riêng trước import app; demo/UI/test provenance được đánh dấu, không xóa bản ghi cũ để che test. Backup restore trên database mới riêng rồi kiểm hashes/counts, không restore đè production demo. Structured logs không body/query/secret.
