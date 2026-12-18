# ABC Shop × Lumi Home — ZKP Privacy Ecosystem

Hai luồng v2 đã được kích hoạt: khách hàng chứng minh đồng thời chi tiêu, số đơn hoàn tất và tỷ lệ hủy; doanh nghiệp dùng hai xác nhận đã đối soát tập bàn giao. Xem [trạng thái hiện hành](docs/scenarios-v2-status.md), [nghiệm thu và rollback](docs/scenarios-v2-acceptance.md), [hướng dẫn UI](docs/ecosystem-demo.md). Credential/artifact v1 và lịch sử được giữ nguyên; không tự cấp lại hàng loạt.

Hệ thống đồ án chạy tại `E:\zkp-ecommerce`: tám frontend độc lập, FastAPI modular monolith, PostgreSQL riêng, ví mã hóa và Ed25519/Poseidon/Circom/Groth16 thật. Thanh toán, giao hàng, Issuer và lịch sử seed đều mô phỏng. Không có dịch vụ tạo proof thay Holder.

Bản hoàn thiện trải nghiệm: tài khoản/địa chỉ hai cửa hàng, menu đang chọn và header bám, khôi phục đơn sau mất phản hồi, hạn xác nhận và thu hồi theo quyền. Xem [thay đổi và nghiệm thu giao diện](docs/product-ux-completion.md).

Thiết kế mới theo nhóm ứng dụng: hai cửa hàng được dựng lại luồng mua sắm, workspace theo vai trò và ví được tổ chức lại. Xem [phạm vi thiết kế và ảnh trước/sau](docs/design-refresh.md); bảng đối chiếu cục bộ tại `.local/design-refresh/index.html`. Ảnh sản phẩm là minh họa được tạo và lưu trong dự án.

Thực nghiệm phục vụ báo cáo v2: dùng [runner riêng](experiments/v2/README.md), [hướng dẫn thao tác UI](docs/experiment-v2-guide.md), [phạm vi quyền riêng tư](docs/experiment-v2-privacy.md) và [báo cáo thực nghiệm](docs/experiment-v2-report.md). Runner tạo DB/khóa/dữ liệu riêng; không dùng seed hoặc thử các ca phá hoại trên database đang sử dụng. Số đo Node/v1 cũ được giữ nguyên, không gán thành số đo browser v2.

## Mở ứng dụng

| App | Origin | Tài khoản demo |
| --- | --- | --- |
| ABC Shop | http://localhost:5311 | shopper / customer / customer-low |
| ABC Business | http://localhost:5312 | eshop (staff) hoặc business (Holder) |
| Lumi Home / Partner Store | http://localhost:5313 | shopper (shopping), store (/staff) |
| Customer Wallet | http://localhost:5314 | cùng Customer của cửa hàng |
| Order Data Issuer | http://localhost:5315 | marketplace |
| Logistics Issuer | http://localhost:5316 | logistics |
| Business Partner | http://localhost:5317 | partner |
| Platform Admin | http://localhost:5318 | admin |

Email thêm `@demo.local`; mật khẩu fixture trong `.env`, không ghi trong tài liệu. Cổng trình diễn: http://localhost:5318/demo. Legacy/research http://localhost:5179 chỉ giữ hồi quy, không tính thành app thứ chín. API http://127.0.0.1:8019/docs.

Cổng trình diễn và công cụ phát triển yêu cầu đăng nhập ADMIN; không nằm trong menu sản phẩm. Tài khoản TEST lưu trữ chỉ xem tại `/tools/diagnostics` trong Platform Admin. Chính sách nội dung, nhãn hiển thị và ngoại lệ giữ nguyên ID/metadata: [docs/product-content-policy.md](docs/product-content-policy.md).

## Môi trường và cách chạy

Đã kiểm tra với Git2.49.0, Node22.14.0, npm11.1.0, Python3.14.0 trong `.venv`, Docker27.5.1, Compose2.32.4. Dependencies hiện có chạy được với Python3.14; không cần pymanager/Python khác/Rust/Circom global và không nâng cấp công cụ toàn máy. Compiler project-local circom2/Circom2.2.3, snarkjs0.7.6, circomlib2.0.5, circomlibjs0.1.7. Pins ở requirements.lock và package-lock.json.

Máy mới:

```powershell
Set-Location E:\zkp-ecommerce
.\scripts\bootstrap.ps1
.\scripts\start.ps1
```

Máy hiện tại đã có dữ liệu và đã migrate0005:

```powershell
.\scripts\start.ps1
```

Máy mới: sau bootstrap, nếu chưa có artifact v2 thì tạo bộ v2 riêng bằng `npm run circuits:v2:build` (không chạy lại khi đã có manifest). Tiếp theo `python scripts/publish_v2.py`, `npm run apps:build`, rồi `python scripts/configure_v2.py --enable`. Kiểm tra và backup trước khi bật trên dữ liệu có sẵn; không dùng quy trình tạo mới này để thay bộ khóa đã phát hành.

Không chạy bootstrap/seed/upgrade để xin xác nhận v2. Xin cấp mới qua UI theo hướng dẫn; activation/rollback chỉ dùng scripts/configure_v2.py sau backup và kiểm tra. scripts/upgrade.ps1 là quy trình nâng cấp legacy có bước seed, không phải thủ tục kích hoạt v2 trên dữ liệu hiện hữu.

Upgrade migration additive, grant role, seed idempotent, kiểm manifest rồi build; không reset DB/tồn/đơn hoặc chạy ceremony lại khi artifact đã có. `scripts/stop.ps1` chỉ dừng PID/StartTime/command của process do dự án tạo; DB và volume giữ nguyên. Mỗi app có thể build riêng: `npm --prefix apps/customer-wallet run build`; `npm run apps:build` kiểm/build cả tám. Dev từng app: `npm --prefix apps/abc-shop run dev` sau khi cổng tương ứng được giải phóng bằng stop script.

Reverse proxy Node loopback phục vụ dist riêng và cố định app header cho từng listener. Tám ứng dụng dùng `http://localhost:5311` đến `http://localhost:5318`. Các cổng tạo origin riêng cho IndexedDB và localStorage. Cookie dùng tên riêng theo app, Backend kiểm tra app_id, exact Origin và CSRF vì cookie được gửi chung giữa các cổng trên cùng hostname. Các hostname cũ vẫn mở được giao diện để lấy bản sao lưu ví. Khi chuyển địa chỉ, xuất bản sao lưu ví ở origin cũ và nhập vào origin mới để giữ bí mật và xác nhận tương ứng.

Cloudflare Tunnel có thể trỏ Service URL về từng `http://localhost:<port>`. Đặt HTTP Host Header tương ứng, ví dụ `localhost:5311`, để khớp listener. Địa chỉ HTTPS public cần được cấu hình trong Backend, liên kết ví và audience của Worker trước khi build bản deploy. Script `output/deploy_zkp/prepare_demo.py` cấu hình tám subdomain trên bản sao triển khai theo hướng dẫn. [Tham số Host của Cloudflare](https://developers.cloudflare.com/tunnel/reference/origin-parameters/).

| Tài nguyên riêng | Giá trị |
| --- | --- |
| Compose project | zkp-ecommerce-new |
| PostgreSQL | 127.0.0.1:15440, image17.6-alpine pinned digest |
| DB / volume | zkp_ecommerce_new / zkp_ecommerce_new_pgdata_v1 |
| Owner / Verifier role | zkp_new_owner / zkp_new_verifier |
| API / legacy / apps | 8019 / 5179 / 5311–5318 |
| Test DB | zkp_test_run_<random>, keys riêng |
| Restore test DB | zkp_restore_check_<random>, không ghi đè |

Không truy cập hoặc thay đổi repository Bản Vị Việt, không prune Docker/xóa volume. Không commit, push hoặc deploy.

PostgreSQL publish riêng `127.0.0.1:15440:5432`. Backend, migrations, test và backup chạy trên Windows dùng `127.0.0.1:15440`; client trong cùng mạng Compose dùng `db:5432`. Cổng cũ55439 nằm trong dải Windows excluded55376–55475; cổng dự kiến15439 không bind được trên máy này nên đã chọn15440 sau khi bind thử thành công. Không thay đổi dải cổng dành riêng của Windows.

Khi cập nhật port mapping trên máy đã có dữ liệu, dùng lệnh sau để Compose áp dụng cấu hình và chỉ recreate DB khi cần; `docker compose start` không áp dụng mapping mới:

```powershell
docker compose up -d --no-deps --wait db
docker compose ps db
```

Giữ nguyên project `zkp-ecommerce-new`, DB, credentials và volume `zkp_ecommerce_new_pgdata_v1`. Không xóa/reset volume. `.env.example` chỉ mô tả cấu hình; `scripts/configure.py` sinh secrets cục bộ trên máy mới và giữ `.env` đã tồn tại. Sau khi đổi URL trong `.env`, khởi động lại backend bằng stop/start script của dự án để process nạp lại cấu hình.

Kết quả đổi cổng và kiểm tra dữ liệu: [docs/db-port-migration.md](docs/db-port-migration.md).

## Nghiệp vụ chính

Hai cửa hàng có catalog, giỏ khách chưa đăng nhập, giỏ tài khoản, địa chỉ, checkout, COD/BANK_SIM/EWALLET_SIM, order timeline, tồn, thanh toán/hoàn tiền riêng. Giỏ khách hợp nhất theo max từng sản phẩm, không cộng lặp. Chỉ đăng nhập khi lưu thông tin/đặt hàng; không cần tạo ví để mua bình thường.

ABC Shop và Business staff dùng cùng catalog/order domain eshop. business-demo là subject ABC được giữ để không đổi metadata/domain mật mã. ESHOP_ISSUER cấp loyalty; BUSINESS giữ hai attestation và chứng minh vận hành; quyền khác nhau.

Chi tiêu: tiền hàng sau ưu đãi của đơn hoàn tất + đã thu, trừ hoàn tiền đủ điều kiện trước cut-off, không phí/test/hủy, cửa sổ12 tháng lịch theo Asia/Ho_Chi_Minh. Silver<5tr, Gold5–<20tr, Platinum≥20tr. Source thay đổi thay thế/thu hồi bản ký cũ.

Chương trình v2 tại Lumi Home yêu cầu S≥5.000.000 ₫, N≥10, 10000·C≤500·T, T>0 và N+C≤T. Gold theo chi tiêu chưa đủ. Partner tạo request gắn quote/policy/operation trước proof; Customer Wallet mở bằng handoff ràng buộc tài khoản/phiên/state, tạo proof cục bộ. Callback/postMessage không phải acceptance: Partner đọc backend. Khi popup bị chặn, người dùng có thể bấm liên kết mở ví trong tab mới. Cửa hàng cho phép tải lại và thử lại sau khi mất phản hồi. Partner không nhận chi tiêu/lịch sử ABC.

B2B: Order Data Issuer giữ ID marketplace xác nhận t/c từ dữ liệu cung cấp; Logistics xác nhận h/d từ nguồn riêng, cùng cohort/kỳ/cut-off/rules/U. Order Data ký T/C/Hₒ; Logistics ký Hₗ/D. Hai Ed25519 signatures ngoài circuit ràng buộc cùng reconciliation digest; một Groth16 circuit mở hai commitment và kiểm Hₒ=Hₗ cùng các quan hệ tỷ lệ/cỡ mẫu. Đối soát tập mã đơn được thực hiện ngoài circuit bởi nguồn. Business Partner tạo request, nhận kết quả rồi quyết định riêng.

Nguồn ABC dùng transactional outbox có retry/idempotency/processing status. Địa chỉ là tập chọn6 phường Hà Nội theo Công báo19/2025, ghi rõ version/phạm vi; chưa phải danh mục toàn quốc hiện hành.

## Kiểm thử tái lập

```powershell
.venv\Scripts\python.exe -m pytest tests -q
npm run test:crypto
npm run test:witness
.venv\Scripts\python.exe scripts/check_migrations.py
npm run web:build
npm run apps:build
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location) '.local/browsers'
# Chỉ máy mới chưa có browser cục bộ:
npx playwright install chromium
npm run test:e2e
.venv\Scripts\python.exe scripts/backup_restore.py
npm run benchmark:browser
```

pytest và E2E tạo database/keys riêng trước import API; không chạy test trên DB demo. Browser runner chỉ tạm dừng process dự án mới, chạy test API8029 và khởi động lại demo nếu trước đó đang chạy. Playwright trực tiếp bị chặn khi thiếu cờ test-isolation. Browser cache `.local/browsers`, không cài toàn máy. Screenshot/report ở test-results; không commit private data, keys hoặc artifacts test.

Backup script dùng pg_dump snapshot nhất quán, restore vào DB mới, so hash mọi bảng và giữ report tại .local/backups. Backup gồm DB, cấu hình/keys bọc mã hóa và đúng artifact; script kiểm phục hồi39 bảng,3 key và12 file artifact. Giữ KEY_PASSPHRASE cũ tại nơi bảo vệ riêng ngoài bộ backup; ví do Holder tự sao lưu. Structured logs JSON có rotation chỉ route template/code/duration, không body/query/secret. Health /api/health và audit theo quyền.

## Tài liệu và bằng chứng

- docs/ecosystem-architecture.md: sitemap, data ownership, session, handoff, payment/outbox/backup.
- docs/ecosystem-demo.md: tài khoản, hai luồng thành công và ca thất bại.
- docs/protocol.md, docs/data-rules.md, docs/threat-model.md: giao thức/canonicalization/domain/range và giới hạn.
- docs/ecosystem-verification-report.md: kết quả nghiệm thu bản hiện tại.
- docs/product-content-policy.md và docs/product-content-verification.md: ngôn ngữ sản phẩm, nội dung nội bộ, ngoại lệ và kết quả kiểm tra tám app/hai luồng.
- benchmarks/results/node.json: phép đo Node thật,5 warm-up +30 runs; alternatives.json: raw signed/eligible signed thật. Giữ ngày/cấu hình gốc, không gọi là số đo mobile mới.
- docs/disclosure-and-evaluation.md: dữ liệu lộ và đối chứng; legacy-product-readme.md/product-verification-report.md thuộc giai đoạn trước.

Giới hạn: cùng hạ tầng/máy, issuer/source mô phỏng, local demo setup chưa audit độc lập, metadata/envelope vẫn liên kết được, chưa có ceremony production hay thanh toán/vận chuyển thật. Eligible đã ký có thể đủ cho ưu đãi cố định; không mặc định ZKP luôn tốt hơn. Không tuyên bố tốt hơn hệ thống cũ khi chưa khảo sát.
