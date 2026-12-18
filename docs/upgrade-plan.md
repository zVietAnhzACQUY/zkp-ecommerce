# Khảo sát và thiết kế nâng cấp sản phẩm

## Hiện trạng được đọc và kiểm tra

- Chạy thật: auth cookie/CSRF, tenant scope, source CSV, Ed25519 ba nguồn, Groth16 hai circuit, ví IndexedDB AES-GCM, request session/operation binding, transaction replay, browser E2E và benchmark. Artifact manifest giữ nguyên trong nâng cấp này.
- Demo/fixture: giao dịch nguồn được seed; dashboard tập trung thuật toán; hạng/ưu đãi chỉ là policy threshold, chưa có dòng tiền checkout. Dữ liệu không đến từ cửa hàng thật.
- Thiếu nghiệp vụ: catalog/cart/address/COD/stock/refund, tích lũy từ đơn mới, ưu đãi có giá trị tiền, hồ sơ hợp tác và quyết định riêng.
- Thiếu UI: storefront/chi tiết sản phẩm, navigation theo nhiệm vụ, ví trong checkout, màn quản lý đơn và hồ sơ.
- Rủi ro cần xử lý: giá client, overstock concurrent, double order/cancel/refund, cart đổi sau proof, lộ dữ liệu qua report, kết luận hợp tác tự động từ proof. Không thay relation chỉ để đổi UI.

## Quyết định sản phẩm

Schema commerce bổ sung stores/categories/products/carts/items/addresses/orders/lines/events/refunds. Nguồn đã có được bảo toàn. Hoàn tất đơn E-Shop bởi nhân viên đúng tổ chức mới đồng bộ vào source.orders; refund cập nhật nguồn và thu hồi snapshot có liên quan. Seed lịch sử hiển thị nhãn mô phỏng, đơn UI có provenance riêng.

Tồn kho trừ khi đặt COD, khóa product theo ID để chống đặt đồng thời. Khách hủy PENDING/CONFIRMED hoàn tồn đúng một lần. Chuyển tuần tự PENDING→CONFIRMED→SHIPPED→DELIVERED→COMPLETED chỉ nhân viên. Refund chỉ sau COMPLETED, tổng không vượt tiền hàng đã thu; hoàn tồn chỉ với hoàn toàn bộ và một lần nhận hàng trả. Mỗi lệnh có idempotency. Tiền VND integer; shipping không tính vào loyalty.

Partner có catalog riêng và offer theo policy Gold/Platinum công bố. Quote bất biến lưu fingerprint cart, revision, giá, địa chỉ, offer/version, hạn và operation. Verifier chỉ ghi grant vào quote trong cùng acceptance transaction. Đổi giỏ làm quote STALE; checkout kiểm tra lại giá/offer/status/expiry và tổng từ DB, không nhận giá/discount client. Kết quả proof không chuyển được sang quote/giỏ khác. Mỗi offer dùng một lần cho mỗi đơn, không cộng dồn.

Business có profile, báo cáo nội bộ và kỳ từ nguồn; Marketplace chốt manifest, Logistics đối soát. Case hợp tác chỉ chia sẻ profile được Business cung cấp, kỳ/policy và kết quả, không nguồn hoặc t/c/h/d. Partner yêu cầu chứng minh rồi quyết định riêng sau VERIFIED; decision kiểm tra lại evidence lifecycle. Source edits làm reconciliation stale và thu hồi theo nguồn.

Routes: /eshop (mặc định), /partner, /wallet, /operations, /business, /business-partner, /research; /workspace bảo toàn công cụ nghiên cứu hiện có. Storefront và khu vận hành có layout/navigation khác nhau. Ví là panel hỗ trợ, quay lại đúng checkout/case sau proof. Không chạy tự động vai trò khác.

Không đọc repository cũ; không thay runtime global, database/volume/cổng đã cách ly; không commit/push/deploy.
