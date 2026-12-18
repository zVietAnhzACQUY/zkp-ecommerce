# Nghiệm thu nội dung sản phẩm — 02/11/2026

Phạm vi và các ngoại lệ tại [product-content-policy.md](product-content-policy.md). Thay đổi được thực hiện trực tiếp trong `E:\zkp-ecommerce`; không commit, push hoặc deploy.

## Nội dung đã sửa

- Tám app dùng header, menu, đăng nhập và footer theo tác vụ. Không gợi ý tài khoản/mật khẩu mẫu trong form sản phẩm.
- Cửa hàng: mô tả ba sản phẩm cũ, nhãn bộ lọc, phí giao hàng, chính sách và diễn tiến đơn dùng nội dung ngắn; các enum/URL vẫn giữ nguyên.
- Thành viên/ví: yêu cầu xác nhận thành viên, tên nguồn cấp, chỉ số, trạng thái thay thế/thu hồi/hết hạn, màn hình đồng ý và thông báo lỗi được viết theo nhu cầu người dùng.
- Thanh toán: nhãn chuyển khoản/ví điện tử tách khỏi BANK_SIM/EWALLET_SIM; nút claim không tự xác nhận thu tiền. Giữ câu “Không phát sinh giao dịch tiền thật.” trong phần thanh toán.
- Nhân viên/nguồn: nhãn sự kiện thu tiền, lý do điều chỉnh tồn, ảnh minh họa, số liệu xác nhận và đối soát. Không render payload JSON/provenance/chi tiết nghiên cứu trong luồng thường.
- Quản trị: bảng cột nghiệp vụ, trạng thái khóa và toàn vẹn bộ xác minh. Công cụ trình diễn và dữ liệu TEST lưu trữ tách sang route yêu cầu ADMIN.

## Tài liệu và ngoại lệ

Kiến trúc, benchmark, constraints, phương án đối chứng, cách chạy và tài khoản vẫn ở README/docs/benchmarks. Hướng dẫn trình diễn đã cập nhật theo nhãn nút mới. Threat model bổ sung rằng nhãn sản phẩm không tạo ra tích hợp thanh toán/vận chuyển thật hoặc tính độc lập của nguồn.

Giữ nguyên email/ID, enum, circuit domain, credential metadata/chữ ký và cấu hình. Chỉ áp alias khi đúng chuỗi hệ thống/fixture đã biết; không replace hàng loạt nội dung tự do của người dùng. Giữ điều kiện ưu đãi, phí/tổng, hạn, thu hồi, cảnh báo ví, thông tin chia sẻ và linkability. Chính sách vẫn ghi chưa hỗ trợ giao hàng/thu tiền thực tế, ảnh minh họa và phạm vi sáu phường để không tạo tuyên bố sai.

## Kết quả đã hoàn thành

| Kiểm tra | Kết quả |
| --- | --- |
| TypeScript + build tám frontend | PASS |
| TypeScript + build legacy | PASS |
| pytest trên DB/keys test riêng | 42 PASS; một cảnh báo deprecation Starlette/httpx có sẵn |
| Golden vectors + Groth16 thực + sửa từng public signal | 3 PASS |
| Bộ Playwright đầy đủ | 12/12 ca PASS trong 2,9 phút |
| DB demo trước/sau | Cùng cluster/DB OID; số dòng và digest của39 bảng khớp hoàn toàn |
| PostgreSQL | healthy, mapping127.0.0.1:15440:5432 |

Hai luồng chính dùng browser thật và proof thật: ABC → Customer Wallet → Partner (gồm mất phản hồi sau commit và khôi phục từ backend), và ABC Business → hai Issuer → Business Partner → quyết định riêng. Có kiểm tra claim vẫn UNPAID, popup bị chặn/cùng tab/từ chối, hạn/chia sẻ tại consent, route theo vai trò, bàn phím, hình ảnh và bố cục360/390/768/1366. Đã xem trực tiếp screenshot checkout Partner, quyết định B2B và form quản lý sản phẩm.

Bộ đầy đủ được lưu tại `.local/content-audit/full-e2e-results.json`. Snapshot dữ liệu: `.local/content-audit/database-before.txt`, `database-after.txt`, `database-preservation.json`. Kiểm kê47 string literal/JSX text còn từ khóa nội bộ có phân loại tại `.local/content-audit/source-inventory.json`.

Lượt chạy đầy đủ có12 assertion test PASS nhưng wrapper khởi động lại server gặp kiểm tra cổng5179 còn bị Windows/CIM báo bận sau khi process test đã đóng. Không coi exit của wrapper đó là PASS. Các server được khôi phục riêng bằng script của dự án; kết quả health cuối và kiểm tra bổ sung được cập nhật bên dưới. Không sửa dải cổng Windows hoặc dừng process dự án khác.

## Kiểm tra bản build cuối

Lượt cuối trên bản build cuối: **6/6 ca hệ sinh thái PASS trong1,4 phút, wrapper exit0**. Chạy bằng `.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/ecosystem.spec.ts`. Bao gồm lại cả hai luồng chính, các route của tám app và bố cục, nhãn bộ lọc/chọn ảnh, khóa truy cập công cụ nội bộ và lỗi JSON bản sao lưu ví. Báo cáo lưu tại `.local/content-audit/final-ecosystem-e2e-results.json`; bản hiện tại cũng ở `test-results/e2e-results.json`.

Đã khởi động lại server của workspace sau khi các cổng bind được. Health cuối: API `/api/health` có kết nối DB, legacy và cả tám app đều HTTP200; kết quả tại `.local/content-audit/runtime-health.json`. PostgreSQL giữ mapping15440 và volume cũ. Không còn công việc phụ thuộc vào việc người dùng tự mở lại server.

Không tuyên bố đã kiểm thử tích hợp ngân hàng/nhà vận chuyển, thiết bị di động vật lý, gửi email, pentest độc lập hoặc WCAG đầy đủ. Các phần này chưa được tích hợp/kiểm thử như đã ghi trong tài liệu kỹ thuật.
