# Nội dung sản phẩm và công cụ nội bộ

Phạm vi: tám frontend tại `E:\zkp-ecommerce`. Nội dung giao diện được viết theo tác vụ; đổi nhãn không làm hệ thống trở thành dịch vụ production. Màu chủ đạo xanh dương và trắng được giữ nguyên.

## Phân loại và thay đổi

| Phạm vi đã rà | Cách xử lý |
| --- | --- |
| Header, footer, đăng nhập, menu của tám app | Bỏ thông báo môi trường, tài khoản mẫu và lời giới thiệu đồ án; giữ thương hiệu và điều hướng theo công việc. |
| Sản phẩm, giỏ hàng, địa chỉ, chính sách mua sắm | Bỏ từ nội bộ; giữ giá, tồn, phí, tổng tiền, điều kiện hủy/hoàn và phạm vi địa chỉ. Ảnh vẫn ghi “Ảnh minh họa”. |
| Thành viên và ví | Dùng “Yêu cầu xác nhận thành viên”, tên nguồn cấp, “Đã có bản mới”, “Đã thu hồi”, “Đã hết hạn”; giữ cảnh báo mất mật khẩu/bản sao lưu, hạn nhận 10 phút và chia sẻ theo từng yêu cầu. |
| Thanh toán | BANK_SIM → Chuyển khoản ngân hàng; EWALLET_SIM → Ví điện tử. Chỉ giữ thông báo ngắn “Không phát sinh giao dịch tiền thật.” trong checkout/chi tiết thanh toán. |
| Portal nhân viên | Dùng tên sự kiện, lý do điều chỉnh tồn, số liệu xác nhận, danh sách đơn và chốt số liệu; không render mã enum, payload JSON hoặc provenance thô. |
| Platform Admin | Cột và trạng thái theo nghiệp vụ; không đưa constraints, benchmark hoặc tài khoản TEST vào bảng vận hành thông thường. Vẫn giữ thao tác quản trị và thông tin toàn vẹn bộ xác minh. |
| Toast và lỗi | Nhãn lỗi có hướng xử lý cho mã API; mã chưa biết có thông báo chung thay vì hiện nguyên mã. Giữ lý do cụ thể về số tiền, tồn kho, quyền, phiên, hạn, dữ liệu nguồn và xác nhận. |
| Nội dung đã lưu | Alias hiển thị có điều kiện cho ba mô tả sản phẩm cố định, mô tả hồ sơ mẫu và các ghi chú hệ thống cũ. Không replace từ trong nội dung tự do của người dùng. |

`apps/web/src/product/content.ts` chứa ánh xạ nhãn và các alias đối chiếu đúng chuỗi cũ. `api.ts` giữ mã thanh toán/trạng thái nguyên gốc làm khóa, chỉ đổi giá trị hiển thị. Những từ còn trong phép so sánh, tên biến, endpoint, enum, ID và metadata thuộc giao thức, không phải câu chữ render trực tiếp.

Sau khi sửa, kiểm kê AST các string literal/JSX text trong apps/packages còn47 vị trí khớp nhóm từ nội bộ: 11 mã/định danh/endpoint cần giữ, 13 chuỗi gốc hoặc khóa để ánh xạ hiển thị, 3 vị trí trong công cụ ADMIN, 3 vị trí trong trang nghiên cứu legacy có quyền ADMIN, 17 vị trí ở công cụ nghiên cứu legacy ngoài tám app. Từng file/dòng/chuỗi và phân loại được lưu tại `.local/content-audit/source-inventory.json`. Đã đọc lại 11 vị trí mã/định danh để xác nhận chúng không phải nhãn render trực tiếp. Tìm kiếm toàn mã Python và seed cũng được rà theo bảng phạm vi trên; bản ghi TEST không bị sửa/xóa để xử lý nội dung.

## Nội dung chuyển khỏi luồng sử dụng

- Chi tiết AES-GCM/PBKDF2, Ed25519, Groth16, opening, public signals và ràng buộc request: `protocol.md`, `threat-model.md` và `ecosystem-architecture.md`.
- Cohort digest, ops-rules/v1, provenance, fixtures và quy tắc tổng hợp: `data-rules.md`, `ecosystem-architecture.md`, `ecosystem-demo.md`.
- Benchmark, constraints, so sánh các phương án và giới hạn phép đo: `disclosure-and-evaluation.md`, các report và `benchmarks/results/`.
- Tài khoản và kịch bản trình diễn: README, `ecosystem-demo.md`; không gợi ý sẵn tài khoản hay mật khẩu ở form đăng nhập sản phẩm.
- Hướng dẫn sao lưu ở máy vận hành: README và `scripts/backup_restore.py`. Ví vẫn có nút sao lưu/khôi phục cùng cảnh báo thiết yếu cho Holder.
- Công cụ nội bộ tại Platform Admin: `/demo` hoặc `/tools/launcher`; dữ liệu tài khoản TEST lưu trữ tại `/tools/diagnostics`. Các route đều yêu cầu phiên ADMIN trước khi render; API quản trị tiếp tục kiểm quyền ADMIN. Chúng không nằm trong menu sản phẩm. Trang nghiên cứu legacy `/research` cũng yêu cầu ADMIN và không nằm trong điều hướng mua sắm.

## Những sự thật và ngoại lệ phải giữ

Đây vẫn là hệ thống thực nghiệm trên máy cục bộ. Tổ chức và nguồn seed là hư cấu; thanh toán, giao hàng và sự kiện nguồn là mô phỏng. Chưa tích hợp ngân hàng, ví điện tử, cổng thanh toán hoặc nhà vận chuyển. Không tạo QR, số tài khoản thu tiền, logo hay tuyên bố có đối tác chính thức. Nhãn “Đã ghi nhận thu tiền” mô tả bản ghi nội bộ có quyền, không phải xác nhận của ngân hàng.

Nút “Tôi đã chuyển khoản” gọi endpoint claim hiện có, chỉ ghi CUSTOMER_CLAIM với số tiền 0 và không đổi đơn thành PAID. Nhân viên cửa hàng có quyền mới được ghi kết quả qua endpoint nội bộ hiện có. Quy tắc COD, chống thu trùng, hoàn tiền, thời hạn và tiền đến chậm không đổi.

Trang giao hàng/điều khoản vẫn ghi chưa hỗ trợ giao hàng hoặc thu tiền thực tế để tránh hứa dịch vụ chưa có. Địa chỉ chỉ hỗ trợ sáu phường Hà Nội trong bộ dữ liệu đóng băng theo Công báo 01/07/2025; giao diện không hiển thị version ID có hậu tố demo và không khẳng định là danh mục toàn quốc hiện hành. Chưa có kênh hỗ trợ trực tuyến; không bịa hotline/email hỗ trợ.

Email tài khoản hiện có (bao gồm @demo.local), DB ID, tên service, enum, circuit domain, request, commitment, chữ ký, credential metadata và cấu hình hoạt động được giữ nguyên. Mã khóa và mã tham chiếu cần đối soát vẫn được giữ tại nơi vận hành cần chúng. Không chạy migration để đổi email/ID, không sửa dữ liệu đã ký.

Đơn lịch sử chưa có thông tin nhận hàng xác thực hiển thị “Thông tin nhận hàng chưa được lưu”, không bịa một địa chỉ thật. Các bản ghi TEST đã được phân loại từ giai đoạn trước vẫn lưu nguyên và bị chặn khỏi luồng sử dụng thông thường.

Không có luồng gửi email hoặc notification đang hoạt động trong mã hiện tại; bảng notifications hiện rỗng. Không tuyên bố đã kiểm tra gửi email hay dịch vụ bên ngoài. Các giới hạn bảo mật, linkability, local ceremony và hạ tầng dùng chung tiếp tục được ghi trong threat model và report hiện có; nội dung riêng tư cần cho quyết định đồng ý vẫn hiển thị tại ví.

## Nghiệm thu

Playwright kiểm tra text render, placeholder, tooltip/title và nhãn truy cập, gồm tám app, các route sau đăng nhập, màn hình đồng ý, thanh toán, sản phẩm cũ, chính sách và thao tác nhân viên. Email tài khoản gốc là ngoại lệ có chủ đích; không dùng regex để đổi chúng. Kiểm tra công cụ nội bộ trước/sau đăng nhập ADMIN và xác nhận claim không làm PAID.

Hai luồng chính vẫn sử dụng Ed25519/Poseidon/Groth16 thật trên database/keys kiểm thử riêng: ABC → Wallet → ưu đãi tại Partner, và hai Issuer → ABC Business → quyết định Business Partner. Kết quả thực thi được ghi trong `product-content-verification.md` sau khi chạy xong; screenshot và JSON report ở `test-results/`.

## Hoàn thiện sau v2 — 03/11/2026

Nhãn lượt thanh toán dùng số thứ tự thay vì cắt ID có tiền tố seed-pay; ID và bản ghi gốc không thay đổi. Hướng dẫn chứng từ thiếu, thời hạn và xin cấp lại ở đúng màn hình thành viên/ví. Các thông tin kỹ thuật, tài khoản thực nghiệm và giới hạn vẫn ở docs. Bằng chứng mới: [product-ux-completion.md](product-ux-completion.md).
