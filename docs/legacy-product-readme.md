# Lưu trữ giai đoạn một frontend — không phải hướng dẫn hệ sinh thái hiện tại

# Kín Atelier × Lá Living · Thực nghiệm TMĐT và ZKP

Sản phẩm thực nghiệm phục vụ đồ án: E-Shop có catalog/giỏ/COD/tồn/đơn/hoàn tiền/thành viên; Partner Store có catalog và giao dịch riêng, nhận ưu đãi bằng proof tại checkout; Business có báo cáo nguồn, hai attestation và hồ sơ hợp tác với quyết định riêng của đối tác. Ed25519 và Groth16 thật; không blockchain, không thanh toán hoặc vận chuyển thương mại thật.

## Điểm vào sản phẩm

| Địa chỉ | Nội dung |
| --- | --- |
| http://localhost:5179/eshop | Kín Atelier: cửa hàng và thành viên |
| http://localhost:5179/partner | Lá Living: cửa hàng đối tác và ưu đãi |
| /wallet | Ví cá nhân, backup/khôi phục và lịch sử |
| /operations | Đơn/catalog/tồn/nguồn/cấp xác nhận theo tổ chức |
| /business | Hồ sơ doanh nghiệp, báo cáo/đơn nội bộ, kỳ và xác nhận |
| /business-partner | Hồ sơ đối tác, yêu cầu bằng chứng và quyết định riêng |
| /research | Disclosure, đối chứng và số đo thực tế |
| /workspace | Công cụ nghiên cứu/quản trị đã có, không phải trang mua sắm |

Trang chủ mặc định dẫn vào E-Shop; ví không làm homepage mua sắm. API OpenAPI: http://127.0.0.1:8019/docs và docs/openapi.json.

## Môi trường và tài nguyên độc lập

Đã chạy với Git2.49.0, Node22.14.0, npm11.1.0, Python3.14.0, Docker27.5.1, Compose2.32.4. Không nâng cấp công cụ toàn máy. Python dependencies có wheel và đã chạy trong .venv; lỗi ensurepip ban đầu là quyền TEMP, khắc phục bằng .tmp trong workspace. Không cần pymanager/Python khác hoặc Rust/Circom global. Compiler WASM project-local circom2 chứa Circom2.2.3.

| Tài nguyên | Giá trị riêng |
| --- | --- |
| Workspace | E:\zkp-ecommerce |
| Compose project | zkp-ecommerce-new |
| DB / volume | zkp_ecommerce_new / zkp_ecommerce_new_pgdata_v1 |
| DB owner / verifier | zkp_new_owner / zkp_new_verifier |
| PostgreSQL | 127.0.0.1:55439 |
| API / Web | 127.0.0.1:8019 / localhost:5179 |

PostgreSQL17.6-alpine có digest pin trong compose.yaml; dependency exact pins ở requirements.lock/package-lock.json. Không đọc/sửa repo Bản Vị Việt; không sao chép DB/khóa/artifact cũ; không docker system prune hoặc tự xóa volume.

## Máy đã có nguyên mẫu: nâng cấp bảo toàn dữ liệu

```powershell
Set-Location E:\zkp-ecommerce
.\scripts\upgrade.ps1
```

Script chỉ dừng server được ghi PID/thời điểm khởi tạo của workspace này, áp migration0002, cấp quyền bảng verifier mới, seed bổ sung không ghi đè, kiểm manifest và build/start. **Không compile circuit hoặc làm lại setup để đổi UI**. Nếu không dùng PID script, dừng terminal foreground bằng Ctrl+C trước.

## Cài trên máy mới

Docker Desktop Linux engine cần đang hoạt động; cổng55439/8019/5179 chưa bị chiếm.

```powershell
Set-Location E:\zkp-ecommerce
.\scripts\bootstrap.ps1
.\scripts\start.ps1
```

Bootstrap tạo .venv, cài wheel bằng requirements.lock và npm ci project-local, tạo secrets .env, khởi động riêng DB mới, chạy migrations/DB grants/seed. Chỉ build/setup khi artifact chưa có; nếu đã có thì kiểm manifest, không tự tạo setup mới. Secrets ngẫu nhiên gồm DB passwords, passphrase PKCS8 và delivery AES-GCM key; không in hoặc commit .env.

Các bước tách để chẩn đoán:

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP = Join-Path (Get-Location) '.tmp'
$env:TMP = $env:TEMP
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
npm ci --cache .tmp/npm-cache
.\.venv\Scripts\python.exe scripts/configure.py
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts/provision-role.py
.\.venv\Scripts\python.exe scripts/seed.py
.\.venv\Scripts\python.exe scripts/generate_product_art.py
.\.venv\Scripts\python.exe scripts/seed_commerce.py
# Chỉ khi chưa có artifacts trên máy mới:
npm run vectors
npm run circuits:build
.\.venv\Scripts\python.exe scripts/publish_research.py
npm run web:build
```

Nếu venv tồn tại nhưng thiếu pip, đặt TEMP như trên rồi `.\.venv\Scripts\python.exe -m ensurepip --upgrade --default-pip`. Không nâng Python vì một lỗi quyền TEMP. Nếu máy khác không có wheel phù hợp, xác định package/tag thiếu rồi mới chọn runtime riêng; không tự thay Python global.

Chạy trực tiếp hai terminal nếu cần log:

```powershell
.\.venv\Scripts\python.exe -m uvicorn apps.api.app.main:app --host 127.0.0.1 --port 8019 --no-access-log
```
```powershell
npm run web:preview
# Dev có HMR: npm run web
```

Mở bằng localhost:5179 vì Origin/audience cấu hình theo địa chỉ này. E2E dùng production bundle để tránh HMR làm khóa ví giữa luồng. Dừng script server: `.\scripts\stop.ps1`; giữ DB/volume. Dừng riêng DB: `docker compose stop db`. Không có reset/xóa dữ liệu tự động. Ngoài loopback cần HTTPS và review hạ tầng trước khi sử dụng khác demo.

## Tài khoản, phiên và demo

Email @demo.local: shopper, customer, customer-low, eshop, store, store-other, business, marketplace, logistics, partner, admin. Mật khẩu fixture chung ở **DEMO_PASSWORD trong .env**, mật khẩu ví do Holder chọn riêng ≥12ký tự. Người dùng cũng có thể đăng ký Customer qua UI; không tự cấp quyền nhân viên.

Dùng **browser profile/incognito riêng** cho từng vai trò; nhiều tab cùng profile dùng chung cookie. Customer mua trong profile của mình; nhân viên hoàn tất/cấp trong profile tổ chức; Partner chỉ nhận transaction/case của mình. Không có nút tự chạy mọi vai trò trên luồng chính.

- shopper seed4,8triệu lần đầu; mua đèn690nghìn và được E-Shop hoàn tất sẽ tăng chi tiêu, đủ Gold. Các lần test/demo đã mua có thể làm số hiện tại cao hơn; xem số DB trong UI, seed không reset.
- customer có lịch sử12triệu (13triệu tiền hàng trừ1triệu refund), có thêm lịch sử ngoài12tháng không cộng.
- customer-low3triệu để trình diễn không đủ Gold.
- business/“Công ty Mộc An” có cohort1050/21/1000/965. Marketplace và Logistics nguồn/khóa độc lập. Kỳ seed được xác định khi seed đầu; qua tháng mới cần import nguồn kỳ mới, không sửa lịch sử đã ký.
- Lịch sử SEED được gắn nhãn và không trừ tồn kho hiện tại. Đơn qua UI trừ tồn khi đặt, hoàn tồn khi hủy hợp lệ; refund có quy tắc riêng. Dữ liệu test API tạo tenant mới và để lại lịch sử TEST, không dùng DB cũ.

Hướng dẫn từng bước và ca thất bại: **docs/product-demo.md**. Hai luồng E2E chính:

1. Mua E-Shop → COD → nhân viên hoàn tất → thành viên tính từ nguồn → nhận credential → mua Lá → consent/proof trong checkout → giảm đúng quote → đặt order tại Lá.
2. Nguồn vận hành → Marketplace chốt cohort → Logistics đối soát → hai chữ ký → Business gửi case → Partner yêu cầu đúng kỳ → một proof → VERIFIED → quyết định nghiệp vụ có lý do riêng.

## Quy tắc nghiệp vụ quan trọng

- Tiền VND integer; server đọc giá/tổng/discount/stock từ DB. Không tin frontend gửi tổng tiền.
- State staff: PENDING→CONFIRMED→SHIPPED→DELIVERED→COMPLETED. Customer chỉ hủy trước bàn giao. Trừ/hoàn tồn và event trong transaction; không cho khách tự hoàn tất.
- Loyalty: đơn E-Shop hoàn tất, trong cửa sổ12tháng lịch, tiền hàng trừ refund trước mốc, không shipping. Snapshot khác chi tiêu hiện tại; nguồn đổi sẽ thay thế/thu hồi bản cũ rồi cấp mới.
- Partner: Gold10%, min500k/cap200k/all-store; Platinum15%, min1triệu/cap500k/categorySống xanh ở seed. Nhân viên quản lý trong UI, rule/version/hạn có dữ liệu thật. Một offer mỗi order, không cộng dồn.
- Quote10phút/request5phút, gắn cart revision/fingerprint/offer/op/Holder session. Đổi giỏ làm stale; đổi giá/offer/lifecycle được kiểm tra lại trước order. Grant không chuyển sang giao dịch khác.
- Refund chỉCOMPLETED, không vượt tiền hàng đã thu; partial không tự nhập tồn. Full first return của đơn UI có thể nhập tồn một lần. Không restock seed.
- B2B giữ đúng mẫu số/cohort/cutoff14ngày và minimum sample100. Source report theo Issuer, Partner không có counters. Proof không tự duyệt hợp đồng.

## Nguồn CSV và ảnh

Issuer nhập nguồn bằng CSV trong /operations, header chính xác:

```csv
source_order_id,owner_id,created_at,payload_json
```

Mã đơn32hex, timestampUTC seconds, owner là CustomerID hoặc BusinessID đúng nguồn. payload_json quote/escape CSV chuẩn; không đổi chủ thể của mã đơn có sẵn. Giới hạn100KB/batch; nguồn lớn chia nhiều batch. Có digest/actor/state. Import sửa nguồn thu hồi snapshot liên quan và đánh dấu cohort stale/pending.

- E-Shop: test(boolean), goods_vnd, shipping_vnd, status(completed/cancelled/pending), refunds[{amount,at}].
- Marketplace: test, handover_at, cancelled_at (timestamp/null).
- Logistics: thêm delivered_at. Nhiều kiện/giao lại vẫn chỉ đếm order gốc.

Business đề nghị đối soát CSV chỉ cột source_order_id qua công cụ nghiên cứu /workspace; không thay nguồn hay tự ký bộ đếm. /business xem báo cáo và xin theo kỳ.

12ảnh SVG sản phẩm là minh họa gốc trong apps/web/public/products. Quản trị được chọn ảnh đã có; chưa có dịch vụ upload/chỉnh ảnh. Không dùng ảnh từ repo cũ hoặc CDN bên ngoài.

## Kiểm thử, số đo, tài liệu

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm run test:witness
npm run test:crypto
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location) '.local/browsers'
npx --no-install playwright install chromium
npm run test:e2e
.\.venv\Scripts\python.exe scripts/check_migrations.py
# Số đo mới khi cần, không điền số giả:
npm run benchmark
npm run benchmark:alternatives
.\.venv\Scripts\python.exe scripts/publish_research.py
```

Không import/sửa nguồn cùng tài khoản khi E2E đang chạy. Test có mock hẹp cho lỗi dịch vụ nhưng bằng chứng cuối sign/prove/verify và browser không mock true. Lỗi mạng E2E chỉ cắt response sau backend verify thật để thử khôi phục.

- docs/product-verification-report.md: kết quả nâng cấp và phần chưa làm.
- docs/product-architecture.md: route, schema, transaction, state và quote/case binding.
- docs/protocol.md / data-rules.md / threat-model.md: giao thức và ranh giới hiện tại.
- docs/disclosure-and-evaluation.md: disclosure matrix, đối chứng và tiêu chí đánh giá có bằng chứng.
- docs/product-demo.md: tài khoản/profile và kịch bản bảo vệ.
- docs/upgrade-plan.md: khảo sát trước thay đổi.
- docs/verification-report.md: báo cáo giai đoạn nguyên mẫu01/11, giữ để đối chiếu lịch sử.
- benchmarks/results/node.json / alternatives.json: số đo gốc và giới hạn phương pháp.

Không tuyên bố đã kiểm chứng tốt hơn Bản Vị Việt vì không truy cập hệ thống đó. Chưa audit độc lập/production ceremony, không unlinkability, không che dữ liệu khỏi chính hạ tầng chung. Chưa benchmark thiết bị vật lý/cold-warm browser đầy đủ hoặc stress/pentest. Không commit, push hoặc deploy.
