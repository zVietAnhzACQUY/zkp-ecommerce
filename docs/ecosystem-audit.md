# Bản đồ chức năng và phạm vi chứng cứ

Khảo sát trước tách app: modular FastAPI/Postgres thật; commerce/COD/refund/cohort/case backend và UI đã có; cùng một frontend/origin, không có payment attempts, guest cart, outbox hoặc cross-origin Wallet. Baseline mật mã trước sửa:3 golden/Groth16 tests và39 witness/R1CS cases PASS. Không đọc repository Bản Vị Việt.

| Phần | Trước | Bản hệ sinh thái | Phạm vi mô phỏng / giới hạn |
| --- | --- | --- | --- |
| Tám app | Một frontend đổi khu vực theo role | Tám entry/package/config/router/layout/dist và listener riêng, session app_id | Chung backend/máy, không độc lập hạ tầng |
| Catalog/giỏ/đơn/tồn | API/transaction/UI thật, cần đăng nhập từ giỏ | Guest cart dùng localStorage; authenticated cart ở DB, merge max; search bỏ dấu, URL/filter/page | SVG minh họa, một SKU/product, không fake rating/giảm giá |
| Địa chỉ | Nhập city/ward tự do | Backend code/version canonical, chọn địa phương trước street, default address | Tập6 phường Hà Nội, frozen2025, không toàn quốc hiện hành |
| Thanh toán | COD gộp vận hành | Attempts/events, COD/BANK_SIM/EWALLET_SIM, staff thu tiền, retry/late-review/refund | Không gateway, ngân hàng, ví tiền hoặc giao dịch thật |
| Loyalty | Nguồn và cấp thật, UI ví nhúng | PAID/COMPLETED goods sau discount,12 tháng lịch, current/history riêng, mở Wallet độc lập | Seed và nguồn cung cấp do người có quyền chịu trách nhiệm |
| Customer proof | Worker/Groth16 thật, cùng origin | Handoff, exact origins/window, own login, popup/same-tab, backend refresh | Metadata/envelope vẫn linkable; secret không sync server |
| ABC Shop/Business | Catalog và source report riêng module | Cùng merchant eshop orders/catalog; business-demo là ABC subject | Hai quyền ESHOP_ISSUER/BUSINESS giữ khác nhau |
| Order Data source | Nhập CSV và chốt/đối soát thật trên fixture | Transactional outbox từ ABC, observable retry/idempotency/sequence | Xác nhận dữ liệu cung cấp, không độc lập về sự thật ngoài đời |
| Logistics | Source nhập riêng, reconciliation/issuance thật | App riêng, source riêng, cùng cohort/cut-off | Mô phỏng, không API hãng vận chuyển thật |
| B2B | Hai chữ ký + một proof/case backend thật | Bốn origin, request trước proof, decision riêng | Hai tỷ lệ không đánh giá toàn diện doanh nghiệp |
| Registry | Key/policy thực thi; fixed circuit files | Version1 manifest pin trong DB, ACTIVE/PAUSED có audit, exact vkey ID | Thêm version/circuit cần migration/artifact review; không upload tùy ý |
| Provenance/test | Test từng ghi vào DB demo | Hàng cũ đánh TEST và giữ lại; DB/keys test riêng; Admin xem riêng TEST | LEGACY chưa rõ nguồn được giữ, không bịa provenance |
| Backup/logs | Chưa có restore evidence cho commerce | Snapshot pg_dump → DB mới → hash39 bảng; JSON route logs rotation | Cần bảo vệ dump, backup keys/env và Holder vault riêng |
| Benchmark | Node warm30 + signed baselines1000 thật | Giữ dữ liệu gốc, bổ sung browser cold/warm khi chạy benchmark/browser.mjs | Local máy đo, không điện thoại vật lý hoặc production load |

Không có backend tạo proof, sign arbitrary JSON hoặc Admin mở vault. Mọi private package phải qua đúng Holder. Giao diện research ở legacy/internal, không dùng thay luồng sản phẩm. Chi tiết quyền/luồng/giới hạn ở ecosystem-architecture.md; kết quả từng kiểm tra được ghi riêng trong ecosystem-verification-report.md.
