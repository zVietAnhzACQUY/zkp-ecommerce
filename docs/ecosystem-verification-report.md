# Nghiệm thu hệ sinh thái — 02/11/2026

Workspace E:\zkp-ecommerce. Không commit/push/deploy, không đọc hoặc sửa repository Bản Vị Việt, không nâng cấp công cụ toàn máy, không reset DB/volume. Các báo cáo product-verification-report/verification-report cũ thuộc giai đoạn trước.

## Chứng cứ đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| Trước thay đổi: Node golden/Groth16 | 3 PASS |
| Trước thay đổi: witness/R1CS | 39 ca PASS |
| Sau thay đổi: pytest DB/keys riêng | 42 PASS, 1 deprecation warning từ Starlette TestClient/httpx |
| Sau thay đổi: Node golden/Groth16, sửa từng public signal | 3 PASS |
| Sau thay đổi: witness/R1CS, âm/biên/range/zero/sai opening | 39 ca PASS |
| Fresh migration replay 0001 → 0004 | PASS, database kiểm tra mới rồi drop đúng DB vừa tạo |
| Backup snapshot + restore | PASS:39 bảng khớp hash/count,3 signing keys và12 artifact files phục hồi/đối chiếu |
| Tám app build + TypeScript | PASS, mỗi app dist/package/config/entry riêng; kiểm lại bản cuối trước bàn giao |
| Browser suite bản cuối | 11 PASS (3.7 phút), gồm 5 bài hệ sinh thái và 6 bài hồi quy cũ |

Restore evidence: .local/backups/zkp_restore_check_1922d6a39ee6/restore-report.json; database phục hồi cùng tên được giữ để kiểm tra, không ghi đè demo. Bộ backup có database.dump, secrets.aes.json và artifacts.zip. Kiểm phục hồi3 signing keys/cấu hình trong RAM và SHA25612 file artifact PASS; không ghi plaintext secret. Cần KEY_PASSPHRASE cũ lưu riêng; vault vẫn do Holder tự backup. Chưa khởi động toàn bộ API từ workspace phục hồi khác.

## Phạm vi kiểm thử

Python sử dụng Postgres thật và key riêng; các ca verify tích hợp chạy Groth16 thật. Có giá/tồn/concurrent order/idempotency, hủy/refund/restock, window/nguồn thay đổi, quote/policy/source/registry expiry/revoke/compromise, request/context/public signals, tenant/owner và DB least privilege. Nhóm mới kiểm app cookie bị chép, app role, exact Origin/CSRF, handoff account/state/creator session/callback allowlist, source synchronization, giả mạo payment, sai store/amount, event lặp, retry, COD chưa thu, tiền đến sau hủy và refund, circuit pause/manifest allowlist.

Browser mới dùng đủ origin, một context Customer xuyên ABC/Partner/Wallet nhưng cookie độc lập. Luồng A mua/thu/hoàn tất → credential → popup Wallet → proof → ưu đãi → đặt Partner; cắt phản hồi ứng dụng sau backend commit rồi refresh đọc quote. Luồng B dùng ABC Business/Order Data/Logistics/Business Partner:hai chữ ký, request trước proof, một proof và quyết định riêng. Không mock proof hoặc chữ ký thành true.

Ca UI bổ sung: popup bị chặn → cùng tab → login ví → refresh khi khóa → từ chối → quay lại giữ giỏ. Tám trang public tại360/390/768/1366 kiểm secure context, ảnh load, chữ dưới13px, tab focus, native form validity, URL/search/filter back và overflow. Nhóm authenticated duyệt route catalog/order/payment/issuance/source/sync/profile/report/registry/audit theo đúng role, kiểm API errors và layout390/1366. Ảnh ở test-results/ecosystem.

Ảnh đã xem trực quan: Partner checkout desktop, Partner order390, ABC homepage390; không chỉ dựa kiểm overflow. Đây là QA Chromium trên máy Windows, không phải nghiên cứu người dùng, audit WCAG đầy đủ hoặc điện thoại vật lý.

## Mật mã và số đo

Circuit/issuer/domain constants/golden vectors giữ nguyên. Loyalty2216 constraints; Business4166. Ed25519 ngoài circuit, Poseidon/opening + q tag trong circuit. Ceremony single-machine demo, chưa production/audit độc lập. Verifier registry pin manifest/version và kiểm trạng thái trước/sau CPU verify.

benchmarks/results/node.json giữ phép đo ngày01/11:5 warm-up +30 runs/circuit; CPU i7-10850H,12 logical cores,34.1GB RAM, Node22.14.0. alternatives.json gồm4 cấu hình raw/eligible có chữ ký,1000 lần/cấu hình. Browser benchmark/latency sẽ được ghi đúng phạm vi ở phần cập nhật; không đổi nhãn số cũ thành số mới.

## Giới hạn và công việc ngoài phạm vi

- Tất cả tổ chức/source/payment/delivery là mô phỏng cùng máy; chữ ký không chứng minh sự thật giao dịch ngoài đời.
- Tập địa chỉ chọn6 phường Hà Nội theo source/version2025; chưa phải dataset toàn quốc hiện hành.
- Một SKU/product, hình minh họa SVG; chưa triển khai biến thể giá/tồn riêng hoặc ảnh chụp sản phẩm thật.
- Fixture B2B cũ có1050 mã đơn trong nguồn đã cung cấp; không bịa bổ sung chi tiết khách/giá/payment còn thiếu vào commerce. Đơn ABC tạo mới đi từ cùng commerce domain qua outbox; báo cáo theo kỳ/cut-off sẽ thấy chúng khi được tiếp nhận.
- Source outbox có nhân viên tiếp nhận/retry, chưa chạy daemon liên tổ chức tự động. Pending order không tự hủy theo cron; nhân viên/khách xử lý theo state machine.
- Hai circuit version1 allowlist; Admin pause/resume được, thêm circuit/version cần artifact/migration review. Không upload vkey tùy ý.
- Tổ chức/account fixture có quyền cụ thể; đây chưa phải hệ thống IAM đa tổ chức tùy biến hoàn chỉnh.
- Chưa production ceremony, security audit độc lập, stress test, real gateway/carrier hoặc thử thiết bị vật lý. Metadata liên kết được; không unlinkability.
- TestClient phát deprecation warning về httpx; vẫn chạy PASS, không tự nâng dependency ngoài phạm vi để giấu warning.

Eligible đã ký có thể đủ cho ưu đãi cố định. Đối chứng ở disclosure-and-evaluation.md nêu chi phí, issuer/status dependency và linkage; không kết luận ZKP luôn tốt hơn hoặc so sánh chất lượng với hệ thống cũ chưa khảo sát.


## Số đo browser và acceptance bản cuối

Chromium156.0.8078.4, Windows, i7-10850H/12 logical cores/34.1GB RAM; mã production Worker, singleThread:true. Chạy benchmarks/browser.mjs trên server demo đang idle, một context mới/circuit và Worker mới mỗi trial như SDK hiện tại. Một cold context và5 lần warm HTTP/circuit. Không coi n=1 cold là phân phối thống kê hoặc p95.

| Circuit | Cold Worker tổng ms | Warm HTTP median tổng ms (n=5) | Presentation bytes |
| --- | ---: | ---: | ---: |
| Loyalty | 918.6 | 874.4 | 2084 |
| Business | 1272.2 | 1236.1 | 3251 |

Worker tổng gồm khởi động/tải, integrity hash và fullProve; full_prove_ms và heap snapshot ở benchmarks/results/browser.json. Node verify kiểm từng proof thật và Ed25519 fixture signatures thật. Benchmark crypto dùng key benchmark tạm, không registry/DB acceptance; heap snapshot không phải peak RAM hay chi phí từng proof. Đây không phải tốc độ điện thoại.

Hai sample browser E2E (test-results/ecosystem-acceptance.jsonl, run zkp_test_run_b729dd8b70b3):

| Scenario | Approve click → parsed Verifier reply ms | Handler verify_ms | Bytes thực gửi |
| --- | ---: | ---: | ---: |
| Loyalty, cold circuit artifact; cố ý cắt phản hồi ứng dụng sau commit | 3710.7 | 1987 | 2114 |
| Business, cold circuit artifact | 4503.6 | 1670 | 3304 |

Hai reply VERIFIED, Partner/case đọc lại trạng thái backend thành công. Sample E2E có test-driver overhead và chạy cùng pytest nên chỉ là chứng cứ đo thực của lượt nghiệm thu, không median/p95 production. Handler verify_ms do backend ghi gồm context, crypto và transaction trước trả kết quả; không thay thời gian chờ người dùng/nhân viên. Presentation khác benchmark vì metadata/request/signatures thực khác.

Nghiệm thu cuối:11/11 browser PASS (3.7 phút);42/42 Python PASS;3/3 Node crypto và39/39 witness/R1CS PASS. Tám app page + proxied DB health đang chạy sau khi test dọn database riêng. Seed chạy lại hai lần giữ nguyên counts users/orders/products và tổng stock; lần hai không thêm audit (bằng chứng .local/ecosystem-upgrade-data-check.json). Các TEST row cũ giữ lại/quarantine, không xóa.
