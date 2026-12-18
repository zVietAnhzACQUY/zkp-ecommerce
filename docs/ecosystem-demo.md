# Hướng dẫn thực nghiệm hai luồng v2 đang chạy

Để thu số liệu/ảnh phục vụ báo cáo, dùng môi trường `experiments/v2/run.py --serve` và [hướng dẫn dữ liệu riêng](experiment-v2-guide.md). Mật khẩu của môi trường này ở file private do runner chỉ ra, khác `.env` của database hiện hữu. Không chuẩn bị hoặc thử dữ liệu biên/tampering trên database đang sử dụng. Hướng dẫn dưới đây mô tả vai trò/luồng hệ thống; bộ recipe, raw samples và phương pháp mới nằm trong [báo cáo thực nghiệm v2](experiment-v2-report.md).

Lumi Home là tên hiển thị của Partner Store; origin/ID store không đổi. Đây vẫn là hệ thống cục bộ, nguồn/thanh toán/giao hàng mô phỏng, không phát sinh tiền thật. Không nhập tài khoản ngân hàng, OTP hoặc dữ liệu cá nhân thật. Mật khẩu fixture xem DEMO_PASSWORD trong .env, không đưa vào ảnh/log/URL.

## Tài khoản và ứng dụng

| Ứng dụng | Origin | Tài khoản |
| --- | --- | --- |
| ABC Shop | http://localhost:5311 | Tạo khách hàng mới cho luồng v2 |
| ABC Business | http://localhost:5312 | eshop@demo.local (nhân viên), business@demo.local (doanh nghiệp) |
| Lumi Home | http://localhost:5313 | Cùng khách hàng ABC; store@demo.local tại /staff |
| Customer Wallet | http://localhost:5314 | Cùng tài khoản khách hàng |
| Order Data Issuer | http://localhost:5315 | marketplace@demo.local |
| Logistics Issuer | http://localhost:5316 | logistics@demo.local |
| Business Partner | http://localhost:5317 | partner@demo.local |
| Platform Admin | http://localhost:5318 | admin@demo.local |

Dùng browser profile riêng cho các vai trò khác nhau trong cùng app; các app dùng tên cookie phiên riêng và Backend kiểm app_id. /demo và /tools/diagnostics của Admin yêu cầu ADMIN. Không chạy seed để chuẩn bị dữ liệu trên DB hiện hữu.

## A. Khách hàng → Lumi Home

1. Tạo tài khoản khách hàng mới tại ABC Shop. Các account shopper/customer cũ có lịch sử tổng hợp SEED thiếu thông tin dòng hàng/thu tiền có thể bị báo cần bổ sung nguồn. Không đổi lịch sử này thành số liệu v2 bằng suy đoán; dùng tài khoản mới để thực nghiệm qua đơn phát sinh có đủ chứng từ.
2. Đặt các đơn ABC riêng biệt, chọn địa chỉ trong sáu phường Hà Nội và phương thức Chuyển khoản ngân hàng/ Ví điện tử/ COD. Đặt10 món trong một đơn chỉ là1 đơn, không phải10 đơn.
3. Với mỗi đơn, nhân viên eshop mở đúng mã tại ABC Business: ghi kết quả thu tiền, sau đó lần lượt Đã xác nhận → Đang giao → Đã giao → Hoàn tất. COD chỉ ghi thu sau Đã giao. Bấm “Tôi đã chuyển khoản” ở phía khách chỉ gửi yêu cầu kiểm tra.
4. Đạt đồng thời: chi tiêu hợp lệ≥5.000.000 ₫, ít nhất10 đơn hoàn tất còn tiền hàng hợp lệ, hủy trước bàn giao≤5% của tổng cohort. Ví dụ tự thực hiện10 đơn Đèn bàn Mây giá690.000 ₫ sẽ đạt6.900.000 ₫ nếu đều hoàn tất/đã thu và không hoàn hàng. Đây là ví dụ thao tác, không phải số dư được tự tạo vào DB.
5. Mở Thành viên: xem riêng hạng theo chi tiêu và các điều kiện chương trình v2. Phí giao không tăng chi tiêu. Hoàn hàng toàn bộ loại N/S; hoàn một phần giữ N khi còn tiền hàng; hoàn riêng phí không giảm N/S; T và C không tự đổi do hoàn tiền.
6. Bấm Mở Customer Wallet, đăng nhập cùng account. Mở ví có sẵn hoặc tạo ví với mật khẩu riêng≥12 ký tự. Nếu đã có ví, ưu tiên mở/khôi phục đúng bản sao lưu để giữ binding; không tạo ví khác chỉ để làm mới version.
7. Chọn Yêu cầu xác nhận thành viên. Nhân viên ABC Business /membership xem số liệu xác nhận rồi duyệt đúng chủ thể, nhãn “Điều kiện chương trình hiện hành”. Không nhập số tổng tự khai để ký. Wallet cập nhật và Nhận vào ví trong10 phút sau cấp.
8. Tại Lumi Home chọn sản phẩm, đăng nhập cùng account, chọn ưu đãi và tạo giao dịch. Ví dụ Bộ tách Gốm Mộc590.000 ₫, phí30.000 ₫, ưu đãi10% cho tiền hàng sẽ còn561.000 ₫ khi đủ điều kiện và đúng cap/minimum.
9. Mở Customer Wallet từ checkout (popup hoặc liên kết mở tab mới khi popup bị chặn), mở ví, xem người nhận Lumi Home, cả ba điều kiện, dữ liệu được chia sẻ và thời hạn. Đồng ý để Worker tạo proof loyalty_combined_v2 cục bộ. Không nhập/chuyển opening hay private package thủ công.
10. Quay lại checkout; trang đọc lại trạng thái từ backend khi lấy focus. Có thể dùng Kiểm tra sau khi quay lại hoặc reload. Chỉ backend acceptance mới áp ưu đãi, không tin callback/postMessage. Đặt hàng không cộng giảm hai lần. Sửa giỏ/giá/chính sách có thể cần request mới.

Nếu xác nhận cũ chỉ có chi tiêu, Wallet yêu cầu cấp lại bản phù hợp; không tự thêm N/C/T vào bản đã ký. Snapshot chốt theo timestamp, các sự kiện cùng giây cuối cửa sổ có thể chỉ vào lần chốt kế tiếp; cập nhật/yêu cầu cấp mới khi nguồn đã ổn định.

## Tài khoản và phục hồi thao tác

- Mở Tài khoản ở header của mỗi cửa hàng để xem thông tin đăng nhập, thêm địa chỉ mặc định hoặc xóa địa chỉ đã lưu. Đơn đã đặt giữ nguyên địa chỉ ban đầu. Có thể mua hàng bình thường mà không tạo ví.
- Mất mạng sau khi đặt: tải lại URL checkout có quote. Nếu máy chủ đã ghi nhận, chọn Mở đơn hàng của bạn; không bấm tạo giao dịch mới để thử đặt lại.
- Yêu cầu/quote hết hạn: giỏ vẫn được giữ, chọn Thay địa chỉ / ưu đãi & tạo lại giao dịch. Xác nhận hết hạn/thu hồi/cũ: cập nhật trạng thái ở ví rồi xin cấp và nhận bản mới từ nguồn. Không đổi binding chỉ để làm mới xác nhận.
- Lịch sử thiếu chứng từ: Thành viên giải thích và liên kết Đơn hàng. Nhân viên cần kiểm tra chứng từ gốc; không có công cụ tự tái tạo dữ liệu thiếu. Mua thêm hoặc mở lại ví không sửa được lịch sử thiếu trong cửa sổ hiện hành.

## B. Hai Issuer → Business Partner

1. ABC Business đăng nhập business. Mở Xác nhận & ví, mở/khôi phục ví hoặc tạo mới nếu chưa có; chọn kỳ đã đóng qua14 ngày cut-off. Gửi yêu cầu đến cả Order Data Issuer và Logistics Issuer.
2. Order Data Issuer chọn doanh nghiệp và cùng kỳ, xem T/C/Hₒ rồi Chốt danh sách đơn. Đây là manifest bàn giao gắn business/U/kỳ/cut-off/cohort/rules/namespace; chưa được thay bằng so tổng số.
3. Logistics chọn đúng doanh nghiệp/kỳ, Đối soát danh sách đơn. Cần khớp chính xác tập mã bàn giao với nguồn logistics độc lập của mình. Tổng bằng nhau nhưng mã khác vẫn lỗi. Không coi yêu cầu lấy hàng là đã bàn giao.
4. Sau đối soát thành công, cả hai nguồn lần lượt vào Cấp xác nhận, duyệt đúng yêu cầu. Order Data ký T/C/Hₒ; Logistics ký Hₗ/D. Hai metadata ký cùng reconciliation digest. Không duyệt nguồn thứ nhất trước khi hoàn tất đối soát v2.
5. Holder cập nhật và Nhận vào ví cả hai gói, cùng business/U/kỳ/cut-off/cohort/rules/reconciliation digest. Mỗi gói nhận trong10 phút. Ví giữ ciphertext backup; giữ mật khẩu/bản sao lưu riêng.
6. Holder tạo Hồ sơ hợp tác, chọn đối tác, kỳ và mục đích. Chỉ chia sẻ profile/liên hệ đã cung cấp, kỳ và mục đích; không nhập số liệu nhạy cảm vào ô văn bản tự do.
7. Business Partner mở hồ sơ, Yêu cầu xác minh điều kiện. Holder cập nhật hồ sơ, mở ví, xem consent rồi Đồng ý & xác minh. Worker tạo business_reconciled_v2; backend kiểm hai chữ ký, trạng thái, context/public signals và proof.
8. Business Partner cập nhật hồ sơ, thấy VERIFIED rồi chọn quyết định và lý do riêng. Xác minh không tự chấp thuận hợp đồng. Đối tác không nhận T/C/H/D hoặc danh sách mã đơn.

Nguồn mẫu có sẵn của doanh nghiệp vẫn được giữ và đối soát lại qua UI; không ghi đè nó để tạo bộ số10.000/200/9.800/9.457. Bộ số đó đã có kiểm thử nguồn độc lập, không được mô tả là dữ liệu doanh nghiệp hiện có.

## Ca từ chối và tái lập kiểm thử

Chỉ thử sửa nonce/schema/digest/expiry/revoke hoặc cắt phản hồi trên DB test riêng. Lệnh kiểm thử tạo DB/keys riêng:

```powershell
.venv\Scripts\python.exe -m pytest tests -q
$env:ZKP_V2_TEST='1'
$env:ZKP_NO_RESTORE='1'
.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/v2.spec.ts
```

V2 E2E chuẩn bị9 đơn trước qua API nghiệp vụ trong DB test, đơn thứ10 qua UI; duyệt/nhận/consent/local proof/acceptance/checkout đều qua UI. Hai nguồn B2B dùng DB test và ký/prove thật. Không chạy fixture test vào database trình diễn. Sau runner đặt NO_RESTORE, mở lại server demo bằng start.ps1 nếu cần.

Chi tiết kết quả, backup/rollback và giới hạn tại scenarios-v2-acceptance.md. Các lệnh benchmark v2 đo Node độc lập, không đại diện hiệu năng điện thoại hay toàn luồng.
