# Kịch bản bảo vệ và tài khoản

Chạy `scripts/start.ps1`, mở http://localhost:5179. Tài khoản `@demo.local`, mật khẩu ở DEMO_PASSWORD trong `.env`; không đưa `.env` vào slide. Dùng profile/incognito **riêng** cho mỗi vai trò, không chỉ tab khác cùng profile (cookie dùng chung).

| Profile | Tài khoản | Điểm vào |
| --- | --- | --- |
| Khách mua | shopper | /eshop |
| E-Shop | eshop | /operations |
| Cửa hàng đối tác | store | /operations |
| Doanh nghiệp | business | /business |
| Marketplace | marketplace | /operations |
| Logistics | logistics | /operations |
| Business Partner | partner | /business-partner |
| Admin | admin | /workspace |

`customer` có lịch sử12 triệu; `customer-low` có3 triệu; `shopper` được seed4,8triệu lần đầu để mua thêm một đèn690nghìn sẽ đạt Gold. Test/demo trước có thể đã phát sinh thêm đơn: dùng số hiện tại trong UI, không khẳng định vẫn4,8triệu sau khi đã mua. Seed không reset lịch sử. Hạng tính từ DB; lịch sử SEED được ghi rõ, đơn UI có provenance riêng.

## 1. Mua sắm, tích lũy và dùng quyền lợi (8–10 phút)

1. Profile khách vào E-Shop, tìm “Mây”, lọc category/stock/sort. Mở đèn690nghìn, xem ảnh/giá/tồn/mô tả, thêm giỏ; đổi qty để chứng minh tổng có tác dụng.
2. Thanh toán: thêm hoặc chọn địa chỉ hợp lệ, chuẩn bị giao dịch không ưu đãi, đặt COD. Chụp mã đơn và ghi số chi tiêu hiện tại trước khi hoàn tất.
3. Profile E-Shop mở đúng đơn. Chuyển CONFIRMED→SHIPPED→DELIVERED→COMPLETED, xác nhận từng bước. Khách không có nút hoàn tất và API không cho đổi.
4. Profile khách vào Thành viên: chi tiêu tăng đúng690nghìn, không cộng shipping30nghìn; xem tier/progress/quy tắc. Tạo/mở ví bằng passphrase riêng ≥12ký tự, xin E-Shop cấp snapshot.
5. Profile E-Shop vào Cấp thành viên, xem snapshot từ nguồn rồi duyệt đúng Holder. Khách cập nhật và nhận vào ví trong10phút, xem số snapshot và trạng thái riêng mình. Lưu backup mã hóa.
6. Khách sang Lá Living, chọn bộ tách590nghìn. Checkout chọn địa chỉ và Gold10%, min500nghìn, cap200nghìn, toàn store. Tạo giao dịch rồi mở ví tại checkout.
7. Xem nguồn/mục đích/ngưỡng/fields lộ, đồng ý. Worker tạo proof thật; discount59nghìn được grant vào quote; total590+30−59=561nghìn. Đặt COD và xem đơn của Lá.
8. Profile Store mở đơn và chỉ thấy giao dịch tại Lá. Không hiện chi tiêu E-Shop/lịch sử ở nguồn khác. Giải thích request/quote/operation ràng buộc, không mở public signals trên màn mua sắm.

## 2. Doanh nghiệp và quyết định đối tác (6–8 phút)

1. Business xem profile và báo cáo nội bộ theo kỳ tháng đã qua cut-off14ngày. Fixture t1050/c21/h1000/d965; không phải bốn ô tự nhập để ký.
2. Marketplace xem nguồn của mình, chọn business/kỳ và chốt manifest. Logistics chọn đúng business/kỳ, đối soát toàn bộ mã đơn với nguồn riêng.
3. Business tạo/mở ví, xin hai xác nhận đúng kỳ. Mỗi Issuer duyệt từ nguồn; Business nhận hai attestation. Không Aggregator.
4. Business gửi hồ sơ mục đích hợp tác cho Partner, chia sẻ profile/businessID/kỳ; không gửi counters.
5. Business Partner mở đúng case và yêu cầu policy95/3, sample100. Business xem consent trong case rồi tạo một proof mở hai commitment.
6. Case chuyển VERIFIED; Partner vẫn phải điền quyết định và lý do riêng rồi xác nhận. Không tự đồng ý hợp tác vì proof. Partner không có report/nguồn/counters API.

## 3. Ca thất bại và tấn công

- customer-low nhận credential3triệu rồi thử Gold: Worker không nộp proof; chọn Từ chối chia sẻ hiển thị chưa chứng minh, không kết luận đã chứng minh không đạt.
- Sửa qty sau verify: quote stale, không đặt đơn/áp grant cũ; tạo lại đúng giao dịch.
- Đổi giá/offer khi checkout mở: server recheck version/fingerprint, yêu cầu làm lại; không tin discount frontend.
- Replay/idempotency/double order: xem test_commerce/test_api, chỉ một acceptance/redemption/order. Không cố tạo mock proof để demo.
- Issuer thu hồi rồi tạo request mới: chặn bằng trạng thái online. Key compromise ở Admin cũng fail closed.
- Chờ request5phút/quote10phút hoặc dùng API fixture test expiry: bị từ chối đúng lớp, không dùng đồng hồ browser làm nguồn tin.
- Refund đơn E-Shop hoàn tất: net spending giảm, snapshot cũ SUPERSEDED, phải xin mới. Partial không tự tăng tồn; full first return có restock đúng một lần.
- Thử xem order/delivery/report tenant khác:403/404, không raw nguồn. Test API kiểm tra record scope; không chỉ UI ẩn cột.
- Mất mạng sau verify: E2E intercept chỉ cắt response **sau backend verify thật**; reload checkout khôi phục discount, retry không tạo lần áp thứ hai.
- Case đãverify nhưng attestation bị thu hồi trướcdecision: Partner không được duyệt dựa trên evidence hết hiệu lực.

Các test nguồn/metadata tamper chỉ tạo fixture mô phỏng mới trong database dự án. Không sửa dữ liệu dự án cũ hay dùng tài khoản admin mọi vai trò trong luồng mua chính.
