# Ranh giới tin cậy

## Bề mặt nghiệp vụ bổ sung 02/11/2026

Catalog công khai theo store, nhưng cart/address/order detail/refund/history scoped owner hoặc đúng nhân viên org. Khách không chuyển COMPLETED. Backend khóa product/cart/quote, unique order/idempotency và CHECK tiền/tồn chống sửa giá, oversell/double-cancel/refund. Form quản lý stock có optimistic check để không ghi đè tồn thay đổi trong lúc form mở.

Partner nhận địa chỉ/giao dịch **của store mình** như nghiệp vụ mua sắm bình thường; không đọc API membership/source E-Shop hoặc private delivery. Proof grant chỉ dùng cho quote operation đã liên kết, bị stale khi cart đổi. Giá, offer/version/hạn, policy và trạng thái key/attestation kiểm tra lại lúc đặt hoặc quyết định case. Kết quả cũ không chuyển sang giao dịch khác.

Case Partner chỉ profile/kỳ/mục đích/receipt, không counters/order list. Profile/purpose/decision là nội dung người dùng chủ động cung cấp, không được mô tả là dữ liệu bí mật tự động bảo vệ nếu họ tự đưa vào. Hạ tầng/owner connection chung vẫn có quyền rộng; DB Verifier role tách không tạo độc lập tổ chức thật. Ma trận cụ thể ở disclosure-and-evaluation.md.

Partner không được nhận s, opening, spending, counts hoặc order list. Issuer biết dữ liệu nguồn và r mình cấp. Nền tảng mô phỏng cùng máy biết tài khoản, dữ liệu nguồn và ánh xạ U; không bảo vệ khỏi quản trị hạ tầng, nguồn cố tình ký sai, máy Holder bị xâm nhập, XSS hoặc tự chia sẻ ví. Một API process quản lý nhiều module là ranh giới phần mềm, không phải độc lập tổ chức. UI ẩn nút không thay quyền backend.

U/C/envelope/signature/ID ổn định liên kết được các lần trình. B mới không tạo unlinkability. Business ID và kỳ công khai với đối tác. Registry online có thể quan sát lần kiểm tra. HTTPS bắt buộc ngoài localhost; phiên cookie HttpOnly SameSite strict, kiểm tra Origin và CSRF cho mutation. Localhost HTTP chỉ demo.

Trust registry server cố định issuer/schema; compromised từ chối, retired chỉ cho chữ ký lịch sử trong validity. Không có sign arbitrary JSON API; source workflow tự tính C. Schema cấm witness/private data ở presentation; error/audit chỉ code và ID. Backend không log request body/validation input.

Proof được kiểm toán bằng constraints, negative fixtures và verify thật, chưa được audit độc lập. Setup local demo có entropy contribution và verify, không bảo đảm production. Tách DB schemas/roles cho nguồn và verifier phải kiểm tra bằng connection khác, không dùng superuser để tuyên bố cách ly. Authz theo vai trò+tenant+ownership luôn cần dù có DB grants.

Replay dùng q/session/operation và transaction consume; unique constraints chống đồng thời. Retry idempotent cùng payload. Đọc trạng thái lại trong transaction sau proof verification. UNAVAILABLE khi dịch vụ lỗi, không accept. Thiếu proof là NOT_PROVEN, không có nghĩa đã chứng minh không đạt.


## Các origin mới và thanh toán mô phỏng

Cookie host-only và tên riêng; sessions.app_id được kiểm ngay cả khi token bị chép sang cookie khác. Reverse proxy ấn định app header, exact Host; API vẫn kiểm role/org/resource, Origin/CSRF. CORS credential wildcard không được mở. *.localhost secure context chỉ là điều kiện WebCrypto cục bộ, không bảo vệ khỏi chủ máy hay thay thế HTTPS triển khai thật.

Callback được server dựng allowlist; URL chỉ ID/state. Popup kiểm exact origin và WindowProxy; không tin message là VERIFIED. Ví đăng nhập cùng Customer riêng, không chia sẻ token. Request claim ở app Holder đúng loại và audience so với Verifier lưu server. Same-tab phục hồi bằng quote URL và sessionStorage của origin Partner. Secret/opening không đi qua callback, request, audit hoặc HTTP logs.

Customer claim chuyển khoản không thu tiền. Nội bộ xác nhận nguồn/amount/event/order/store; unique event và khóa order/attempt chống ghi nhận lặp. Thu sau hủy/hạn thành LATE_REVIEW, không hồi sinh order/loyalty. Refund không vượt thực thu; partial goods refund sau discount không tự nhập tồn. Nguồn mô phỏng vẫn phụ thuộc người có quyền nhập/duyệt, không chứng minh giao dịch ngoài đời.

Test DB/keys tách trước import API; hàng test cũ được đánh provenance và giữ lại. Backup DB nhất quán kiểm phục hồi DB mới, nhưng phục hồi đầy đủ còn cần khóa đã mã hóa/passphrase/backup ví được bảo vệ riêng. Dump chứa dữ liệu nguồn nên không đưa vào Git. Logs JSON chỉ route template/status/duration, rotation, không body/query. Chi tiết và giới hạn ở ecosystem-architecture.md.

## Nhãn sản phẩm và thông tin nội bộ

Các nhãn “Chuyển khoản ngân hàng”, “Ví điện tử” và “Đã ghi nhận thu tiền” chỉ là presentation cho enum/sự kiện hiện có; không bổ sung tích hợp tài chính hoặc làm nguồn dữ liệu độc lập. Thông báo không phát sinh tiền thật được giữ tại thanh toán; chính sách không hứa giao hàng thực tế. Claim của Customer vẫn có amount0 và không được đặt PAID. Cảnh báo mất mật khẩu/bản sao lưu, phạm vi chia sẻ, linkability, hạn và thu hồi vẫn có trong ví.

Không đổi email, ID hay signed metadata để sửa nội dung. Các alias cho nội dung lịch sử chỉ đối chiếu chuỗi cố định ở lớp hiển thị. Công cụ phát triển Platform Admin yêu cầu phiên ADMIN; endpoint dữ liệu quản trị vẫn kiểm quyền phía server. Đây không phải cơ chế ngăn quản trị hạ tầng hoặc chủ máy đọc dữ liệu. Chi tiết phạm vi và ngoại lệ tại product-content-policy.md.


## Bổ sung v2 và kiểm chứng hiện tại

V2 giữ Ed25519 ngoài circuit, Poseidon binding metadata và các bộ số, exact public vectors, role/session/nonce/audience/expiry/revocation và transactional acceptance. Policy params v2 pin server và Wallet allowlist, không client-supplied threshold search. Hai nguồn ký cùng reconciliation digest sau đối soát ngoài circuit; verifier kiểm equality/context/hash/signature chứ không nhận ID list. Digest/U/signatures ổn định vẫn liên kết được, có thể suy đoán ngữ cảnh; không đạt unlinkability.

Runtime tests từ DB đã từ chối v1 signed bundle trong v2 request; wrong session, q/public signal, expired credential/request, revoked status; equal counts nhưng khác ID set; hai digest khác nhưng chữ ký hợp lệ. Browser E2E v2 có real local proof và acceptance; schema/response/authorization review xác nhận không serialize opening/counters/ID list đến Verifier. Không khẳng định kiểm tra Network chứng minh mọi kênh ngoài phạm vi quan sát.

Ledger v1 không đủ chứng từ không được tự nâng thành v2. Source total correctness vẫn do Issuer chịu trách nhiệm; đơn thật/thu tiền thật/độc lập tổ chức không được ZKP chứng minh. Activation/rollback chỉ đổi config, không tái ký hoặc rewrite lịch sử. Mọi kiểm thử adversarial trên DB/keys riêng, không dùng DB trình diễn; backup dump/keys cần bảo vệ ngoài Git. Chưa audit độc lập/production ceremony.
