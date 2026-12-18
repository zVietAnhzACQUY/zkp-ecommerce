# ZKP Privacy Ecosystem — triển khai cục bộ

## Ứng dụng và sitemap

Mỗi thư mục apps/<id> có package.json, vite.config.ts, index.html, src/main.tsx, src/App.tsx và dist riêng. App.tsx là router của ứng dụng. UI nghiệp vụ dùng chung ở apps/web/src/product và ecosystem; không nhân bản logic giá/tồn/proof. Legacy apps/web chỉ phục vụ hồi quy/nghiên cứu, không được tính thành một trong tám app.

| App / origin | Trang và quyền |
| --- | --- |
| http://localhost:5311 | /eshop, /eshop/catalog, /eshop/p/:id, /eshop/cart, /eshop/checkout, /eshop/orders/:id, /eshop/membership; CUSTOMER |
| http://localhost:5312 | ESHOP_ISSUER: / đơn/thu tiền, /catalog, /membership cấp xác nhận, /sync. BUSINESS: hồ sơ, báo cáo nguồn, kỳ, hai attestation, ví và hồ sơ hợp tác |
| http://localhost:5313 | /partner catalog/giỏ/checkout/ưu đãi/đơn; CUSTOMER. /staff, /staff/catalog, /staff/offers với layout PARTNER_STORE riêng |
| http://localhost:5314 | / ví mã hóa và xác nhận; /handoff?id=...&state=... để nhận/chấp thuận request; CUSTOMER |
| http://localhost:5315 | / kỳ/chốt cohort, /source, /issuance, /sync tiếp nhận outbox; MARKETPLACE_ISSUER |
| http://localhost:5316 | / kỳ/đối soát, /source, /issuance; LOGISTICS_ISSUER |
| http://localhost:5317 | hồ sơ được chia sẻ, policy request, receipt, quyết định riêng; BUSINESS_PARTNER |
| http://localhost:5318 | tổ chức, users, trust keys, policy, circuit manifest, audit; ADMIN. /demo là cổng trình diễn tách khỏi mua sắm |

Các app có /login. /policies/{shipping,returns,contact,terms,privacy} thuộc hai cửa hàng. Không đặt research/benchmark/đổi tổ chức trên header khách hàng.

## Chạy và build

`npm run apps:build` kiểm TypeScript và build lần lượt cả tám. Có thể build độc lập: `npm --prefix apps/customer-wallet run build` (thay tên app tương ứng). `npm run web:build` dành cho legacy.

`scripts/start.ps1` chạy API 8019, legacy 5179 và reverse proxy Node loopback 5311–5318. Reverse proxy phục vụ từng dist, chỉ chấp nhận đúng Host, ghi đè X-ZKP-App theo listener và chuyển /api tới API. `scripts/stop.ps1` xác nhận PID, StartTime và command trước khi dừng đúng process tree đã tạo. Không dừng database/volume.

Tám ứng dụng dùng localhost với cổng 5311–5318. Trình duyệt coi localhost là địa chỉ cục bộ đáng tin cậy, hỗ trợ secure context và crypto.subtle. IndexedDB và localStorage tách theo origin gồm cả cổng. Cookie dùng chung hostname và có tên riêng theo app. Cấu hình origin ở app_boundaries.py, từng vite.config.ts và hằng audience trong worker phải đổi đồng bộ nếu thay mapping. Không dùng cổng làm ranh giới cookie.

## Phiên và quyền

Cookie host-only HttpOnly SameSite=Strict, path=/api; tên zk_<app>_session riêng. identity.sessions lưu app_id. Token bị chép sang tên cookie app khác vẫn không tìm được phiên. Đăng nhập kiểm role được phép của app, principal kiểm lại role, session, expiry và CSRF. Mutation yêu cầu Origin khớp tuyệt đối; không bật CORS credential wildcard.

Middleware kiểm app/path; handler tiếp tục kiểm role, org và resource. Customer ABC/Partner chỉ xem đơn thuộc cửa hàng tương ứng dù cùng tài khoản. Staff chỉ quản lý store_id=org của mình. Ví không được đọc commerce; Partner không được đọc membership/source ABC/private delivery của người khác. List/detail/history và payment events dùng cùng scope. Cổng Admin không có private delivery/secret/prover API.

Tham số X-ZKP-App là định tuyến từ reverse proxy, không phải bằng chứng xác thực. API chỉ lắng nghe loopback; quyền thật vẫn dựa session/role/resource. Người sở hữu máy/backend/DB vẫn có quyền hạ tầng, không có độc lập tổ chức vật lý trên một máy.

## Data ownership

```mermaid
flowchart LR
  S[ABC Shop] --> C[Catalog/cart/order/payment ABC]
  B[ABC Business staff] --> C
  C --> L[Loyalty paid source]
  C --> O[Transactional outbox]
  O --> M[Order Data Issuer supplied records]
  G[Logistics own event imports] --> H[Logistics cohort reconciliation]
  M --> U[ABC Business Holder: 2 attestations]
  H --> U
  L --> W[Customer Wallet: encrypted secret/opening]
  W --> P[Partner verifier: proof and condition]
  U --> V[Business Partner: proof and decision]
```

ABC Shop và Business staff dùng cùng products/orders với merchant ID eshop, không đồng bộ catalog hai chiều. business-demo là business subject ABC được giữ để bảo toàn provenance/mật mã, không phải cửa hàng thứ hai. Org/role legacy giữ tương thích: ESHOP_ISSUER org eshop ký loyalty; BUSINESS business_id business-demo giữ hai xác nhận. Hai người không ký/hoàn tất thay nhau.

Order Data Issuer giữ internal ID marketplace, schema marketplace-ops/v1, domain Poseidon cũ. Đổi nhãn UI không đổi circuit/domain/golden vector. Nguồn nhận từ ABC được đánh dấu ABC_SUPPLIED_SIMULATION trong outbox; chữ ký xác nhận tính toán trên bản ghi cung cấp, không xác nhận độc lập sự thật ngoài đời. Logistics không tự suy ra delivered từ trạng thái cửa hàng: nguồn riêng phải được nhân viên nhập và đối soát cùng mã đơn.

## Handoff và acceptance

1. ABC tạo lượt nhận credential hoặc Partner tạo quote/request rồi handoff. Server lưu user, creator_session, app, action, quote/request, state_hash và expiry.
2. URL chỉ chứa ID/state ngẫu nhiên. Callback dựng từ allowlist cố định, không nhận URL tùy ý từ client. Private credential/opening/witness/token không vào URL.
3. Ví đăng nhập riêng bằng cùng tài khoản, tải handoff. Sai account/state/creator session/hết hạn bị từ chối. Ví claim R sau khi mở vault, server gắn session ví/U và tính q.
4. Worker kiểm audience allowlist, expiry, q; tạo proof từ secret/opening trên browser. Ví gửi qua proxy cùng origin tới module Verifier chung; R vẫn mang audience Partner chính xác. Mỗi app đọc cookie phiên theo tên và app_id tương ứng. Mutation kiểm exact Origin và CSRF.
5. Server kiểm envelope/Ed25519/registry/meta/public signals/Groth16 và request. Transaction consume request và cập nhật đúng quote/case. Callback/FINISHED chỉ là điều hướng, không phải VERIFIED.
6. Popup message chỉ báo refresh, kiểm exact origin và WindowProxy đã mở. Partner đọc quote backend. Khi popup bị chặn, liên kết mở ví trong tab mới dùng noopener và người dùng có thể kiểm tra trạng thái tại cửa hàng. SessionStorage tại Partner giữ handoff và idempotency; URL quote khôi phục checkout sau refresh/mất phản hồi. Đổi giỏ/giá/policy/hạn khiến quote bị stale hoặc bị từ chối lúc đặt.

Ví khóa, từ chối, đóng popup hoặc lỗi mạng không tạo acceptance. Có nút kiểm tra trạng thái và tạo lượt mở ví mới; không polling vô hạn. Request hết hạn cần quote/request mới. Giữ cache presentation công khai để retry cùng idempotency sau mất phản hồi; không cache witness.

## Thanh toán, tồn và nguồn

Order: PENDING → CONFIRMED → SHIPPED → DELIVERED → COMPLETED. Chỉ PENDING/CONFIRMED được CANCELLED. Staff mới chuyển xử lý; customer chỉ hủy trước bàn giao. Giữ/trả tồn và inventory_movements cùng transaction; product/cart/order locks ngăn oversell và trả tồn hai lần.

Method: COD, BANK_SIM, EWALLET_SIM. Mỗi payment row là một attempt; events bất biến và source_event_id unique. Customer claim chỉ ghi CUSTOMER_CLAIM, không PAID. Bộ mô phỏng nội bộ kiểm store, order, amount, source, event, trạng thái; COD cần DELIVERED. App mới từ chối COMPLETED nếu chưa PAID. Legacy có thao tác staff gộp thu COD và hoàn tất để giữ hồi quy, được ghi event legacy-cod rõ ràng.

FAILED/expired attempt có thể retry khi chưa thu tiền, order còn mở. Attempt pending còn hạn được trả lại khi retry để không tạo trùng. Tiền đến sau hủy hoặc hạn attempt ghi LATE_REVIEW, không hồi sinh đơn/tăng loyalty. Nhân viên xử lý hủy và hoàn toàn bộ số thực thu (gồm phí) qua refund-cancelled. Không lấy success=true từ frontend.

Refund tiền hàng sau COMPLETED/PAID giới hạn subtotal-discount-refunded, không hoàn shipping. Ghi event payment và refund gốc; partial refund không nhập tồn; nhận trả toàn bộ lần đầu mới nhập tồn. Nguồn loyalty dùng tiền hàng sau ưu đãi, hoàn tất + đã thu, trừ hoàn trước cut-off, không phí. Seed lịch sử có event SEED_SIMULATED_COLLECTION, không biến đơn UI cũ chưa rõ chứng cứ thành PAID.

ABC order tạo và chuyển state enqueue outbox cùng transaction. Order Data nhân viên tiếp nhận/retry; event có key/version/sequence/source/time/payload/state/attempts/error. Không được xử lý vượt event trước của cùng đơn; upsert issuer/source_order_id chống trùng. Nguồn thay đổi làm stale cohort và revoke attestation trong kỳ, không sửa bản ký. Không lọc cohort theo payment. Không message broker vì outbox/manual consumer đủ cho demo có thể quan sát.

## Dữ liệu, vận hành và giới hạn

DEMO/UI/TEST/LEGACY được giữ provenance. Migration 0003 đánh dấu hàng test cũ có dấu hiệu xác định, không xóa; seed gắn test=true cho nguồn đã xác định TEST, thu hồi bản ký TEST đang ACTIVE và hủy request chưa tiêu thụ, có audit idempotent. Tài khoản TEST không được đăng nhập/đặt hàng; 0004 bổ sung registry version/manifest pin. Catalog/list nghiệp vụ ẩn hàng TEST; admin vẫn có dữ liệu trong DB/audit để điều tra. Seed rerun không reset tồn/đơn UI, không sinh catalog mới trùng.

pytest và browser runner tạo DB zkp_test_run_* cùng keys riêng trước import API, seed riêng rồi drop đúng DB vừa tạo. Browser runner tạm dừng process demo đã xác nhận danh tính, chạy API 8029, proxy vào DB test và khởi động lại demo sau đó. Cấm chạy Playwright trực tiếp thiếu ZKP_ISOLATED_E2E.

Structured JSON logs chỉ app/method/route template/status/duration, không body/query/cookie/presentation. Rotation 2 MB × 3. /api/health kiểm DB. Audit dùng ID/action/org, không opening.

`scripts/backup_restore.py` dùng exported REPEATABLE READ snapshot với pg_dump, phục hồi vào zkp_restore_check_* mới, so số hàng + SHA256 canonical JSON của mọi bảng; giữ DB/báo cáo để kiểm tra. Không restore đè. Dump chứa dữ liệu nghiệp vụ: giữ trong .local, bảo vệ quyền máy. Backup còn có secrets.aes.json (cấu hình và signing keys được bọc AES-GCM/PBKDF2-SHA256600.000 vòng) và artifacts.zip với đúng file manifest pin. Script thử giải mã trong RAM, ký/verify cả3 key đối chiếu registry phục hồi và kiểm SHA25612 file artifact; không ghi plaintext secret. Cần giữ KEY_PASSPHRASE cũ ở nơi bảo vệ riêng để phục hồi nếu mất workspace; không đặt cùng bộ backup. Vault backup thuộc Holder. Chưa khởi động toàn bộ API từ một workspace phục hồi khác.

Địa chỉ dùng tập chọn sáu phường Hà Nội, version vn-19-2025-hanoi-demo-v1, source Công báo 19/2025; backend kiểm code/version và tự điền tên chuẩn. Đây là phạm vi giao hàng mô phỏng hữu hạn, không danh mục toàn quốc hiện hành. Địa chỉ cũ được giữ nguyên provenance, không tự chuyển đổi.

Circuit registry pin SHA256 hai manifest/version1 trong registry.circuit_versions; Admin được PAUSED/ACTIVE với audit, kiểm integrity trước kích hoạt. Verifier khóa/kiểm lại registry trước acceptance, trả CIRCUIT_UNAVAILABLE khi tạm dừng hoặc sai manifest. Không nhận vkey do client gửi; xuất bản version/circuit mới vẫn qua migration/artifact review, không upload tùy ý qua UI. Hạ tầng cùng máy, local trusted setup, issuer/source simulation, không audit độc lập, không unlinkability, không tiền/giao hàng thật. Benchmark Node cũ giữ nguyên ngày và điều kiện đo; không gọi là cold/warm mobile mới.


## Hai luồng v2 đang hoạt động

Không thêm frontend/service/Issuer. FastAPI dùng runtime_v2.py cho nguồn DB và registry.protocol_activation chọn version; migration0005 additive. source.reconciliations_v2 lưu manifest/digest; commerce.fee_refunds_v2 tách phí; source.issuances.protocol_version giữ lịch sử version1. Policy/circuit v2 registry tách ID và pin hash, signing keys theo schema mới. Verifier DB role thêm SELECT activation nhưng vẫn không có source/private-delivery access.

Khách hàng→adapter DB→snapshot→ABC sign/Poseidon8→delivery riêng→Wallet Ed25519/local Groth16→Lumi Home request/acceptance→quote discount. Hai nguồn B2B→freeze/reconcile actual handover sets→hai metadata cùng reconciliation digest→hai commitments→ABC Business local proof→Business Partner receipt/decision. Source edits revocation và recheck transaction giữ fail-closed; không dùng callback làm kết quả.

Tên hiển thị Lumi Home ở product/brand.ts, tên Partner Store chỉ vai trò; origin/route/organization ID/circuit v1 không đổi. Credential v1 còn được giữ nhưng không đáp ứng policy2. Xin cấp mới là hành động của Holder/Issuer qua UI, không batch rewrite.

Activation có backup trước/sau, giữ mọi cột/bản ghi gốc. Rollback configure_v2.py --disable không xóa data/keys/artifacts. Runtime hiện hành, bằng chứng và hướng dẫn tại scenarios-v2-acceptance.md và ecosystem-demo.md.
