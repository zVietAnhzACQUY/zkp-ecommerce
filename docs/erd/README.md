# Hình 2.5 — Sơ đồ thực thể liên kết các nhóm dữ liệu chính

## Tệp sử dụng

- `hinh-2-5-erd.drawio`: sơ đồ chỉnh sửa trong diagrams.net/draw.io. Các bảng, tiêu đề, thuộc tính, đường nối và chú giải là đối tượng chỉnh sửa, không phải ảnh nền.
- `hinh-2-5-erd.png`: ảnh 5400 × 3360 pixel, nền trắng, dùng chèn Word.
- `hinh-2-5-erd.svg`: ảnh vector, giữ độ nét khi phóng to.
- `hinh-2-5-erd-word-preview.png`: bản kiểm tra ở chiều rộng 1047 pixel, tương đương 27,7 cm tại 96 dpi.
- `selected-entities.json`: danh mục cấu trúc các bảng được chọn; không chứa dữ liệu bản ghi, thông tin kết nối hoặc giá trị bí mật.
- `chu-thich-duoi-hinh.md`: chú thích hình và đoạn giải thích L1–L6, FK ngoài phạm vi để chèn bằng Word dưới ảnh. Tiêu đề và các đoạn này không nằm trong ảnh.

Trong Word, sử dụng trang A4 ngang, lề trái/phải 1 cm, đặt ảnh rộng tối đa **27,7 cm**, khóa tỷ lệ. Nếu quy định báo cáo dùng lề rộng hơn, ưu tiên SVG và kiểm tra lại độ lớn chữ; không tự kéo méo ảnh. Ở chiều rộng 27,7 cm, chữ thuộc tính tương đương khoảng 10,5 pt, tên bảng khoảng 10,9 pt. Không nên thu hình về chiều rộng trang A4 dọc. PNG có hơn 490 pixel/inch ở chiều rộng 27,7 cm. Đặt chú thích hình bằng chức năng Insert Caption của Word bên dưới ảnh để thống nhất đánh số với báo cáo.

## 1. Phương pháp và trạng thái kiểm chứng

Ngày khảo sát: **12/11/2026**. Đã kết nối trực tiếp database **`zkp_ecommerce_new`**, dùng kết nối có `default_transaction_read_only=on` và SQLAlchemy Inspector để đọc danh mục bảng, cột, PK, FK, UNIQUE, CHECK. Đọc `public.alembic_version` cho revision **`0005`**, đọc cờ `scenarios-v2` cho `enabled=true`. Không đọc dữ liệu cá nhân để đưa vào tài liệu, không thực thi migration, không thay đổi dữ liệu/cấu hình.

Database có 42 bảng: commerce 14, identity 5, registry 6, source 9, verifier 7, public 1. Các định nghĩa được đối chiếu với:

- [db.py](../../apps/api/app/db.py): identity, source, registry và verifier cơ bản.
- [commerce_db.py](../../apps/api/app/commerce_db.py): thương mại, hồ sơ doanh nghiệp, cohort, quote và case.
- [ecosystem_db.py](../../apps/api/app/ecosystem_db.py): thanh toán, sự kiện, outbox.
- [runtime_v2.py](../../apps/api/app/runtime_v2.py): đối soát, hoàn phí và nguồn dữ liệu v2.
- [Migration 0001](../../apps/api/migrations/versions/0001_initial.py), [0002](../../apps/api/migrations/versions/0002_commerce.py), [0003](../../apps/api/migrations/versions/0003_ecosystem.py), [0004](../../apps/api/migrations/versions/0004_circuit_registry.py), [0005](../../apps/api/migrations/versions/0005_scenarios_v2.py).

Các “model” hiện tại dùng **SQLAlchemy Core `Table`**, không có ORM mapped class hay `relationship()` cho các quan hệ đang mô tả. Vì vậy không có loại quan hệ ORM riêng để bổ sung vào hình: căn cứ là FK PostgreSQL hoặc thao tác liên kết trong code.

Khác biệt đã xác định: PostgreSQL có `source.issuances.protocol_version INTEGER NOT NULL DEFAULT 1 CHECK (protocol_version IN (1,2))`; model bổ sung cột này với `Integer, default=1` nhưng thiếu NOT NULL và CHECK. Hình và tài liệu ưu tiên PostgreSQL. Default ở Python không được coi là server default. Các cột, kiểu, nullability còn lại và FK/UNIQUE đã đối chiếu không phát hiện khác biệt.

V2 đang bật nhưng luồng v1 vẫn tồn tại. `official_v2()` còn xét ứng dụng gọi có khác `legacy` hay không; issuance cũng có phiên bản riêng. Sơ đồ ưu tiên hai kịch bản **v2 hiện hành**, không khẳng định mọi bản ghi đều là v2.

## 2. Quy ước biểu diễn

- **Nét liền + Crow’s Foot**: quan hệ khóa ngoại. `||` = đúng một; vòng tròn + vạch = không hoặc một; vòng tròn + chân quạ = không hoặc nhiều.
- **Mũi tên nét đứt xám đậm L1–L6**: liên kết hoặc quá trình xử lý nghiệp vụ. Không phải FK; không áp đặt cardinality quan hệ SQL.
- `PK`: khóa chính. `FK`: khóa ngoại. `UQ`: UNIQUE một cột. `FK, UQ` thể hiện đồng thời hai ràng buộc trên cùng cột.
- Bản hình rút gọn không hiển thị kiểu dữ liệu và dấu `?`; việc không có dấu này **không có nghĩa cột NOT NULL**. Kiểu dữ liệu và nullability được giữ trong các bảng mô tả dưới đây và `selected-entities.json`. Cardinality trên đường nối vẫn dựa vào FK, UNIQUE và khả năng NULL thực tế.
- Bản trình bày truyền thống chỉ giữ tên bảng và thuộc tính trong hộp, lược bỏ các dòng mô tả tiếng Việt để giảm mật độ chú thích; chức năng bảng vẫn được giải thích trong tài liệu này.
- Hình chỉ hiện một phần cột. PK/FK tới bảng ngoài hình và UNIQUE ghép được liệt kê dưới đây; hình không phải bản DDL đầy đủ.
- Mã F1–F11 dùng trong tài liệu đối chiếu. Trên hình không in các mã F để tránh rối; FK có tên cột ngay trong bảng con.

## 3. Vì sao chọn 14 thực thể

Tất cả 14 bảng đều có PK `id VARCHAR NOT NULL`. Chỉ chọn cột giúp đọc hai luồng ZKP; không đưa trường tài khoản nhạy cảm lên hình.

| Nhóm | Bảng | Lý do giữ |
|---|---|---|
| Chủ thể | `identity.users` | Holder khách hàng/doanh nghiệp; quan hệ thật tới đơn hàng và issuance |
| Thương mại | `commerce.orders` | Nguồn chính cho tổng hợp khách hàng v2; khác rõ với source.orders |
| Thương mại | `commerce.order_lines` | Chứng cứ giá, số lượng và tính tổng tiền hàng |
| Thương mại | `commerce.payments` | Chứng cứ các lần thanh toán, nhận tiền và hoàn tiền |
| Thương mại | `commerce.refunds` | Hoàn tiền hàng làm thay đổi chi tiêu hợp lệ |
| Nguồn | `source.orders` | Dữ liệu Order Data Issuer và Logistics Issuer phân biệt theo issuer |
| Đối soát | `source.reconciliations_v2` | Manifest danh sách đơn thực tế bàn giao và trạng thái đối soát |
| Phát hành | `source.issuances` | Đề nghị phát hành, snapshot và ID xác nhận sau khi ký |
| Registry | `registry.attestations` | Envelope/commitment đã ký, dùng kiểm tra trạng thái xác nhận |
| Xác minh | `verifier.operations` | Ngữ cảnh nghiệp vụ; FK UNIQUE tới yêu cầu |
| Xác minh | `verifier.requests` | Yêu cầu, chính sách trong JSON và binding của holder |
| Xác minh | `verifier.results` | Presentation và biên nhận sau xác minh thành công |
| Ưu đãi | `verifier.checkout_quotes` | Điểm nối kiểm chứng ZKP với snapshot ưu đãi và số giảm giá |
| Hợp tác | `verifier.business_cases` | Snapshot hồ sơ doanh nghiệp, request/result và quyết định hợp tác |

### Cột nghiệp vụ đáng chú ý ngoài phần hiển thị

| Bảng | Cột bổ sung quan trọng và ràng buộc |
|---|---|
| users | `business_id VARCHAR NULL`, `org/role VARCHAR NOT NULL`; business_id không FK và không UNIQUE. Email có UNIQUE nhưng không đưa lên hình |
| commerce.orders | `subtotal/shipping/discount/total/refunded BIGINT NOT NULL`; `address JSON NOT NULL`; `source_id VARCHAR NULL`; `created_at/updated_at BIGINT NOT NULL`; payment_method/payment_state VARCHAR NULL |
| order_lines | `product_id VARCHAR NOT NULL` có FK; name/image là snapshot sản phẩm; không có UNIQUE (order_id,product_id) |
| payments | `amount/received/refunded BIGINT NOT NULL`; `method/state VARCHAR NOT NULL`; `created_at/expires_at BIGINT NOT NULL`; order_id không UNIQUE |
| refunds | `idempotency_key VARCHAR NOT NULL`; `restock BOOLEAN NOT NULL`; `reason/actor_id VARCHAR NOT NULL`; actor_id không FK |
| source.orders | `batch_id VARCHAR NOT NULL` có FK; `created_at BIGINT NOT NULL`; issuer_id/owner_id/source_order_id/payload đều NOT NULL |
| reconciliations_v2 | `subject_binding VARCHAR NOT NULL`; `period_start/period_end/created_at BIGINT NOT NULL`; không FK, không UNIQUE ngoài PK, không CHECK |
| issuances | `U/state VARCHAR NOT NULL`; `created_at BIGINT NOT NULL`; `period_start/period_end BIGINT NULL`; `protocol_version INTEGER NOT NULL DEFAULT 1`, CHECK IN (1,2); snapshot JSON NULL |
| attestations | `signature VARCHAR NOT NULL`; issuer_id/key_id/envelope/state đều NOT NULL; envelope chứa metadata và commitment, không chứa opening thô |
| operations | `verifier_id VARCHAR NOT NULL`; `created_at BIGINT NOT NULL`; holder_id/verifier_id không FK |
| requests | `holder_id/verifier_id VARCHAR NOT NULL`; `session_id/q/verifier_app VARCHAR NULL`; `expires_at BIGINT NOT NULL`; body JSON NULL tại DB dù code tạo yêu cầu có body |
| results | `holder_id/verifier_id/idempotency_key/payload_digest/reason_code VARCHAR NOT NULL`; `benefit_applied BOOLEAN NOT NULL`; `verify_ms INTEGER NULL`; `created_at BIGINT NOT NULL` |
| checkout_quotes | `cart_id/holder_id/store_id/fingerprint VARCHAR NOT NULL`; `revision INTEGER NOT NULL`; `address/lines JSON NOT NULL`; subtotal/shipping/discount BIGINT NOT NULL; offer JSON NULL |
| business_cases | `holder_id/business_id/partner_id/purpose VARCHAR NOT NULL`; `profile JSON NOT NULL`; period_start/period_end/created_at BIGINT NOT NULL; `decided_at BIGINT NULL` |

Các mốc thời gian BIGINT được code sử dụng theo Unix timestamp giây. State/role/outcome là VARCHAR, không phải PostgreSQL ENUM.

## 4. FK thực sự — 11 quan hệ trên hình

| Mã | Cột FK | Tham chiếu | Cardinality do DB bảo đảm |
|---|---|---|---|
| F1 | commerce.orders.user_id | identity.users.id | Mỗi đơn đúng 1 user; user có 0..N đơn |
| F2 | commerce.order_lines.order_id | commerce.orders.id | Mỗi dòng đúng 1 đơn; đơn có 0..N dòng |
| F3 | commerce.payments.order_id | commerce.orders.id | Mỗi lần thanh toán đúng 1 đơn; đơn có 0..N lần |
| F4 | commerce.refunds.order_id | commerce.orders.id | Mỗi khoản hoàn đúng 1 đơn; đơn có 0..N khoản |
| F5 | source.issuances.holder_id | identity.users.id | Mỗi issuance đúng 1 user; user có 0..N issuance |
| F6 | verifier.requests.operation_id | verifier.operations.id | FK NOT NULL + UNIQUE: request có đúng 1 operation; operation có 0..1 request |
| F7 | verifier.results.request_id | verifier.requests.id | Mỗi result đúng 1 request; request có 0..N result tại DB |
| F8 | verifier.checkout_quotes.operation_id | verifier.operations.id | FK nullable + UNIQUE: hai phía đều 0..1 |
| F9 | verifier.checkout_quotes.request_id | verifier.requests.id | FK nullable + UNIQUE: hai phía đều 0..1 |
| F10 | verifier.business_cases.request_id | verifier.requests.id | Case có 0..1 request hiện tại; request có thể được 0..N case tham chiếu tại DB |
| F11 | verifier.business_cases.result_id | verifier.results.id | Case có 0..1 result; result có thể được 0..N case tham chiếu tại DB |

Không gộp F3 thành 1–1: có cơ chế thử lại thanh toán. Không gộp F7 thành 1–1: UNIQUE là (request_id,idempotency_key), không phải request_id. F10/F11 không có UNIQUE dù luồng thông thường tạo yêu cầu riêng cho case. Không có FK ghép bảo đảm result_id của case thuộc đúng request_id của case; điều này được code xử lý.

### FK của bảng được chọn nhưng đầu tham chiếu nằm ngoài hình

| Cột | Đích | Lý do không vẽ đường trên tổng quan |
|---|---|---|
| commerce.orders.store_id | commerce.stores.id | Lược bỏ danh mục cửa hàng |
| commerce.order_lines.product_id | commerce.products.id | Lược bỏ danh mục sản phẩm |
| source.orders.batch_id | source.imports.id | Lược bỏ chi tiết lô tiếp nhận |
| registry.attestations.key_id | registry.keys.id | Lược bỏ vòng đời khóa công khai |

### UNIQUE và CHECK quan trọng

| Bảng | UNIQUE/CHECK |
|---|---|
| commerce.orders | UQ quote_id nullable; UQ (user_id,idempotency_key); CHECK subtotal >= 0, shipping >= 0, discount >= 0, discount <= subtotal, total = subtotal + shipping - discount; CHECK 0 <= refunded <= subtotal - discount |
| commerce.order_lines | CHECK quantity > 0 AND unit_price > 0 |
| commerce.payments | CHECK amount >= 0 AND received >= 0 AND refunded >= 0 AND refunded <= received |
| commerce.refunds | UQ (order_id,idempotency_key); CHECK amount > 0 |
| source.orders | UQ (issuer_id,source_order_id); từng cột không UNIQUE riêng |
| source.issuances | UQ attestation_id nullable; CHECK protocol_version IN (1,2) |
| verifier.requests | UQ operation_id NOT NULL |
| verifier.results | UQ (request_id,idempotency_key) |
| verifier.checkout_quotes | UQ operation_id và UQ request_id; cả hai nullable |
| verifier.business_cases | Không UNIQUE ngoài PK; không CHECK |

UNIQUE trên cột nullable không biến cột thành NOT NULL. Không suy ra quan hệ bắt buộc từ UNIQUE đơn lẻ.

## 5. Liên kết logic và quá trình xử lý — không có FK

| Mã trên hình | Ý nghĩa chính xác | Căn cứ code |
|---|---|---|
| L1 commerce.orders → source.issuances | Tổng hợp trên orders, order_lines, order_events, payments, payment_events, refunds và fee_refunds_v2; kết quả được lưu trong issuance.snapshot khi duyệt. Đây là mũi tên **quá trình**, không phải bảng nối đơn–issuance | runtime_v2.commerce_rows/customer_source; issuance.source_snapshot/approve |
| L2 source.orders → reconciliations_v2 | Đọc các hàng có issuer marketplace/logistics và owner_id bằng mã doanh nghiệp, xây manifest rồi đối soát tập ID thực tế bàn giao. Không có cột reconciliation_id trong source.orders | runtime_v2.context/freeze/reconcile; data_rules_v2.handover_manifest/reconcile_handover |
| L3 reconciliations_v2 → issuances | Kiểm tra trạng thái RECONCILED và ngữ cảnh doanh nghiệp/kỳ/binding, tính bộ đếm rồi ghi snapshot và metadata có reconciliation_digest. Không có FK reconciliation_id | runtime_v2.business_source; issuance.approve |
| L4 issuances → attestations | Code tạo attestation rồi cập nhật issuances.attestation_id. Cột có UNIQUE nhưng **không FK** | issuance.approve |
| L5 attestations → results | Danh sách xác nhận gửi kèm nằm trong results.presentation JSON, tham chiếu bằng envelope.metadata.attestation_id. Loyalty dùng 1 xác nhận; business dùng 2. Một xác nhận có thể dùng cho nhiều yêu cầu | verification.verify_context/present; commerce.evidence_current |
| L6 checkout_quotes → commerce.orders | Code tạo đơn với orders.quote_id bằng quote.id, kiểm tra tính hợp lệ/hiệu lực. orders.quote_id là UQ nullable nhưng **không FK** | commerce.place/quote_get |

Các mũi tên L1/L2/L3 không tuyên bố quan hệ 1–N hay N–N trong PostgreSQL. Chúng mô tả biến đổi/kiểm tra dữ liệu. L5 có đặc điểm nhiều–nhiều về nghiệp vụ qua JSON nhưng không có bảng nối SQL. Không nối bằng cách so khớp ngẫu nhiên các cột trùng tên.

### Liên kết nghiệp vụ được giải thích nhưng không vẽ thêm đường

- `source.bindings.user_id → identity.users.id` là FK thật (PK đồng thời FK), mỗi user có 0..1 binding. Bảng binding được lược khỏi hình; `U` không UNIQUE. `issuances.U` và `requests.subject_binding` là giá trị ràng buộc được sao chép/kiểm tra, không FK tới U.
- `users.business_id ↔ business_profiles.business_id`: code tìm hồ sơ theo mã doanh nghiệp; không FK và users.business_id không UNIQUE. Không gọi đây là quan hệ DB 1–1.
- `business_cases.business_id` và `holder_id`: code tìm doanh nghiệp/user rồi sao chép business_profiles thành case.profile; không FK. `partner_id` là mã org đối tác được kiểm tra qua users, không phải FK tới users.id.
- `source.orders.owner_id`: ở nguồn eshop v1 là user ID; ở nguồn marketplace/logistics là business ID. Không có FK đa hình.
- `offers.id ↔ checkout_quotes.offer["id"]`: liên kết trong JSON snapshot, code kiểm tra version. Không có cột offer_id trong checkout_quotes.
- `offers.policy_id` và `requests.body["policy_id"]`: code chọn/kiểm tra policies, có ánh xạ alias gold/platinum sang policy v2; không FK.
- `operations.holder_id`, `requests.holder_id`, `results.holder_id`, các verifier_id: không có FK tới identity. Chỉ các FK đã liệt kê mới là quan hệ vật lý.
- `source.deliveries.id` dùng cùng giá trị với attestation.id khi phát hành; không FK. deliveries là gói xác nhận mã hóa để ví nhận, **không phải vận đơn**.
- `fee_refunds_v2.order_id` liên kết đơn qua code; không FK. Không có UNIQUE (order_id,idempotency_key) hoặc CHECK amount tại DB cho bảng này.

## 6. commerce.orders và source.orders

`commerce.orders` là đơn hàng vận hành trong ứng dụng thương mại, có user/store FK và các bảng con quan hệ. `source.orders` là bản ghi nguồn do issuer cung cấp, có payload JSON, FK tới lô nhập và UQ (issuer_id,source_order_id). Hai bảng **không có FK trực tiếp**, không phải hai bản ghi bắt buộc 1–1.

- `commerce.sync_source()` dùng source_id nếu có, nếu không dùng id của đơn, ghi source.orders.source_order_id cho issuer eshop; đường này phục vụ nguồn chi tiêu v1.
- `synchronization.enqueue/process()` tạo outbox rồi khi issuer tiếp nhận sẽ upsert source.orders với issuer marketplace, source_order_id bằng ID đơn thương mại.
- Nhập CSV/fixture cũng tạo source.orders mà không cần có commerce.orders tương ứng. Với doanh nghiệp, hai hàng marketplace và logistics có thể cùng source_order_id; đây là liên kết theo ngữ cảnh nghiệp vụ, không self-FK.
- Loyalty **v2 đọc trực tiếp commerce**, không cần source.orders làm nguồn tổng hợp khách hàng. Business v2 đọc source.orders theo hai issuer.

Không vẽ đường FK hoặc quan hệ tổng quát 1–1 giữa hai bảng orders.

## 7. Hai kịch bản

### 7.1 Khách hàng nhận ưu đãi

1. Đọc commerce.orders của eshop trong cửa sổ 12 tháng lịch theo mốc chốt; loại TEST. V2 từ chối nguồn SEED tổng hợp không đủ chứng cứ dòng hàng/thanh toán.
2. Đọc order_lines để kiểm tra tổng tiền; đọc order_events lấy thời điểm COMPLETED/SHIPPED/CANCELLED; đọc sự kiện payment_events PAID nối payments; đọc refunds và fee_refunds_v2.
3. Tính spending, completed, cancelled, total theo data_rules_v2. Phí vận chuyển không cộng vào chi tiêu hàng hóa; hoàn phí tách riêng.
4. Holder đăng ký binding, tạo issuance. Khi issuer duyệt: lưu snapshot, tạo registry.attestations và gói source.deliveries. Không có bảng tổng hợp khách hàng theo kỳ riêng; snapshot không phải FK tới từng đơn.
5. Tạo checkout quote có offer snapshot; tạo operation/request theo policy. Holder claim yêu cầu để gắn session/binding, đồng ý rồi tạo Groth16 proof trong web worker.
6. Backend kiểm tra chữ ký, trạng thái xác nhận, policy, ngữ cảnh, public signals và proof; ghi result thành công, redemption, cập nhật quote.discount và quote.state=VERIFIED; request chuyển CONSUMED.
7. Khi đặt đơn, code kiểm tra lại quote, ưu đãi và hiệu lực chứng cứ. Redemption được ghi ở bước xác minh thành công, **không đợi đặt đơn** và không chứa order_id/offer_id.

Nhánh từ chối, lỗi ngữ cảnh/proof hoặc dịch vụ unavailable hiện trả API response mà không ghi thành result thất bại. Nhánh ghi results hiện tại là VERIFIED; không mô tả bảng này như nhật ký mọi lần thử.

### 7.2 Doanh nghiệp chứng minh năng lực vận hành

1. Lưu hồ sơ tại source.business_profiles; users.business_id liên kết bằng code.
2. Order Data Issuer (`marketplace`) và Logistics Issuer (`logistics`) tiếp nhận source.orders qua imports hoặc đường đồng bộ được triển khai.
3. Với kỳ tháng đã đóng, chốt manifest danh sách bàn giao thật vào reconciliations_v2. Mốc chốt là cuối kỳ cộng 14 ngày; đối soát cùng namespace, doanh nghiệp, binding và tập ID.
4. Đối soát hai nguồn, chuyển trạng thái bản ghi thành RECONCILED. Không có bảng chi tiết dòng manifest riêng: danh sách nằm trong JSON.
5. Tạo hai issuance: marketplace ký t/c/h_o, logistics ký h/d. Code yêu cầu đối soát phù hợp trước khi phát hành business v2; hai envelope thống nhất kỳ, cohort_digest và reconciliation_digest.
6. Tạo business_case có snapshot hồ sơ, mục đích và đối tác; đối tác tạo operation/request theo kỳ. Ví kết hợp hai xác nhận thành proof; số bàn giao h_o và h phải thống nhất.
7. Xác minh thành công ghi result, cập nhật case.result_id và state=VERIFIED. Quyết định APPROVED/DECLINED là hành động riêng, lưu trong case.state/decision_note/decided_at sau kiểm tra lại chứng cứ.

Case lưu request/result hiện tại, không có bảng nối lưu toàn bộ lịch sử yêu cầu của case. source.cohorts thuộc đường v1; bảng đối soát v2 là source.reconciliations_v2.

## 8. Các bảng lược bỏ và lý do

| Bảng | Lý do lược khỏi tổng quan; chức năng vẫn được triển khai |
|---|---|
| commerce.order_events | Làm nguồn thời điểm cho tổng hợp; tách xuống thuyết minh để hình không thêm một nhánh con. FK order_id → commerce.orders.id |
| commerce.payment_events | Làm chứng cứ PAID; FK payment_id → payments.id; UQ source_event_id. Đã nêu rõ trong L1 |
| commerce.fee_refunds_v2 | Hoàn phí vận chuyển; liên kết order_id bằng code, không FK/UQ bổ sung/CHECK; đã nêu trong L1 |
| commerce.stores/categories/products | Danh mục thương mại chung, không phải trung tâm chuỗi ZKP |
| commerce.carts/cart_items/addresses | Chuẩn bị checkout; quote lưu snapshot. cart_items là bảng nối N–N thật với PK (cart_id,product_id), hai FK; không cần đưa toàn bộ giỏ hàng lên hình |
| commerce.inventory_movements | Nhật ký tồn kho, không là nguồn trực tiếp của hai proof |
| source.business_profiles | Hồ sơ gốc vẫn có vai trò thực tế; hình giữ business_cases.profile là snapshot được nộp cho đối tác, liên kết mã doanh nghiệp giải thích ở phần 5 |
| source.bindings | Ràng buộc chủ thể; lược để giảm nút, U/subject_binding hiện diện trong mô tả phát hành và xác minh |
| source.imports/outbox | Lô tiếp nhận và vận chuyển sự kiện; giúp truy xuất nguồn nhưng có thể giải thích ngoài hình. imports → source.orders là FK thật qua batch_id; outbox không FK |
| source.deliveries | Chuyển gói xác nhận mã hóa có hạn nhận vào ví; không phải dữ liệu giao hàng |
| source.cohorts | Phục vụ v1, không thay thế bảng reconciliations_v2 |
| verifier.offers | Cấu hình ưu đãi, hình đã giữ snapshot offer và discount ở checkout_quotes; không có FK offer_id từ quote |
| verifier.redemptions | Ghi nhận quyền lợi sau xác minh; PK/FK request_id → requests.id; FK/UQ operation_id → operations.id. Lược để giữ 14 bảng, chức năng giải thích ở kịch bản 1 |
| registry.keys | Cột `key_id` trong `registry.attestations` là FK thật tới `registry.keys.id`. Do bảng `registry.keys` nằm ngoài phạm vi sơ đồ nên chỉ hiển thị cột FK, không vẽ đường nối |
| registry.policies/circuit_versions/protocol_activation | Chính sách, phiên bản circuit và điều khiển giao thức; cần khi vận hành nhưng không cần thêm vào ERD nghiệp vụ |
| registry.audit | Audit kỹ thuật |
| identity.sessions/handoffs/notifications/organizations | Phiên, chuyển ứng dụng, thông báo và danh mục tổ chức; không đưa lên tổng quan ZKP |
| public.alembic_version | Theo dõi migration, không phải thực thể nghiệp vụ |

## 9. Kiểm tra và giới hạn biểu diễn

- Đã đối chiếu trực tiếp tên 14 bảng và các cột hiển thị với catalog PostgreSQL, kiểm tra PK/FK/UNIQUE và nullability. Tất cả PK trên hình là id VARCHAR NOT NULL.
- Đã kiểm tra 11 đường FK: đúng bảng/cột đích, NOT NULL/nullable và UNIQUE; không thêm quan hệ từ tên bảng.
- FK tới bảng ngoài hình có bảng đối chiếu riêng. Không có quan hệ ORM relationship() bị bỏ sót trong các model SQLAlchemy Core này.
- L1–L6 được kiểm tra trong code, không được gắn Crow’s Foot hoặc đánh dấu là FK.
- Kiểm tra SVG: 14 hộp, không tràn chữ, không đường nối xuyên hộp khác. PNG được dựng từ cùng nội dung SVG; file drawio dùng cùng dữ liệu bảng và tuyến đường, chỉnh sửa được từng đối tượng.
- Đã mở và kiểm tra trực quan bản Word preview 1047 × 652 pixel: tên bảng, PK/FK và chú giải đọc được ở chiều rộng 27,7 cm. Bản truyền thống dùng nền trắng, tiêu đề bảng xám nhạt, chữ đen và viền mảnh; liên kết vật lý/logic phân biệt bằng nét liền/nét đứt, không phụ thuộc màu.
- Dữ liệu trong file chỉ là cấu trúc schema và mô tả nghiệp vụ. Không xuất bản ghi tài khoản, địa chỉ, mật khẩu, khóa riêng hoặc token.
- Hình ưu tiên luồng v2, không thể hiện toàn bộ 42 bảng và mọi cột. Cardinality vật lý phản ánh ràng buộc DB, không lấy số lượng bản ghi quan sát được để suy ra quan hệ.

## 10. Đoạn mô tả cho mục 2.3.3

Hình 2.5 trình bày các thực thể dữ liệu cốt lõi phục vụ hai kịch bản ZKP. Dữ liệu đơn hàng, chi tiết hàng hóa, thanh toán và hoàn tiền trong schema commerce được sử dụng để tổng hợp điều kiện khách hàng. Đối với doanh nghiệp, source.orders lưu dữ liệu từ nguồn đơn hàng và nguồn giao nhận, còn source.reconciliations_v2 lưu manifest đối soát danh sách đơn bàn giao. Quá trình phát hành được quản lý tại source.issuances, trong đó lưu snapshot đã sử dụng để tạo xác nhận ký số tại registry.attestations. Nhóm verifier quản lý ngữ cảnh nghiệp vụ, yêu cầu, biên nhận xác minh, báo giá ưu đãi và hồ sơ hợp tác. Sơ đồ phân biệt quan hệ khóa ngoại được PostgreSQL bảo đảm với các liên kết nghiệp vụ qua ID, JSON và digest; các bảng kỹ thuật và danh mục hỗ trợ được lược bỏ để giữ tính rõ ràng của mô hình tổng quan.

## 11. Vị trí code để đối chiếu

| Nội dung | Hàm / vị trí |
|---|---|
| Nguồn khách hàng v2 | runtime_v2.py: commerce_rows (33), customer_source (54) |
| Ngữ cảnh, manifest, đối soát v2 | runtime_v2.py: context (69), freeze (81), reconcile (90), business_source (101) |
| Quy tắc tổng hợp và đối soát | data_rules_v2.py: customer_snapshot, handover_manifest, reconcile_handover, business_snapshot |
| Đề nghị và phát hành | issuance.py: request_issuance (36), source_snapshot (79), approve (98) |
| Đồng bộ hai bảng orders | commerce.py: sync_source (95); synchronization.py: enqueue (12), process (29) |
| Báo giá và đặt đơn | commerce.py: make_request (106), quote_create (205), place (239) |
| Hồ sơ và quyết định | business.py: case_create (125), case_request (151), decide (165) |
| Kiểm tra và lưu presentation | verification.py: verify_context (82), present (149) |
| Áp dụng kết quả vào quote/case | product_acceptance.py: lock_context (7), apply_context (22) |
| Tạo proof phía holder | apps/web/src/proof.worker.ts: xử lý prove và groth16.fullProve |

Các số dòng là mốc tham chiếu lúc khảo sát; tên hàm là định danh đối chiếu chính khi source thay đổi.

## 12. Lần thiết kế lại theo ERD draw.io truyền thống

Chỉ thay đổi trình bày: bỏ màu theo schema, bỏ các dải tên nhóm, bỏ khối chú giải lớn bên phải, bỏ mô tả trong hộp; dùng bảng chữ nhật viền mảnh, tiêu đề xám nhạt căn giữa, font Arial và đường nối vuông góc. Chú giải được gọn lại ở cuối trang. Các liên kết logic dùng nét đứt xám đậm, có mũi tên và nhãn L1–L6, không dùng Crow’s Foot.

Phiên bản để chèn báo cáo bỏ tiêu đề khỏi ảnh và chỉ giữ một dòng chú giải nét liền, nét đứt, PK, FK và UQ. Giải thích L1–L6 và câu ghi chú phạm vi được chuyển sang `chu-thich-duoi-hinh.md`. Nhãn L1–L6 nhỏ trên các mũi tên vẫn giữ nguyên; tên kỹ thuật `source.reconciliations_v2` không thay đổi. Cỡ chữ thuộc tính là 24 đơn vị và tên bảng 25 đơn vị trên canvas 1800 × 1120. Bản rút gọn cuối cùng bỏ kiểu dữ liệu và dấu `?` khỏi các ô bảng.

Đã so sánh định danh, đầu nguồn/đích và ký hiệu hai đầu của cả 17 đường nối với XML bản trước: 11 FK và cardinality giữ nguyên; 6 mũi tên nghiệp vụ giữ nguyên. 14 bảng và toàn bộ danh sách cột hiển thị không đổi. `selected-entities.json` được giữ nguyên từng byte. Bản truyền thống ban đầu chỉ thay đổi hình thức; ở lần hoàn thiện để chèn báo cáo đã kết nối PostgreSQL chỉ đọc để rà lại FK/UNIQUE/nullability của `verifier.requests`, `verifier.results`, `verifier.business_cases`. Không dùng số lượng bản ghi để suy ra cardinality.

Kết quả rà lại: requests.operation_id NOT NULL và UNIQUE nên mỗi request có đúng một operation, mỗi operation có 0..1 request; results.request_id NOT NULL, chỉ UNIQUE ghép với idempotency_key nên mỗi result có đúng một request, mỗi request có 0..N result; business_cases.request_id và result_id đều nullable, không UNIQUE nên mỗi case có 0..1 request/result hiện tại, mỗi request/result có thể được 0..N case tham chiếu. Ký hiệu số lượng không đổi; kích thước ký hiệu được giảm nhẹ để tránh chạm nhau ở các đoạn nối ngắn.

File `.drawio` chứa các nhóm bảng, ô tên bảng, ô thuộc tính và 17 đối tượng đường nối độc lập; không có ảnh nhúng hoặc ảnh nền thay cho sơ đồ. Cấu trúc XML và các đầu nối đã được kiểm tra. **Chưa hoàn tất bước mở thử trong ứng dụng draw.io ở lượt này:** công cụ giao diện tự dừng do không xác định được URL trình duyệt hiện tại. Vì vậy, kiểm tra khả năng chỉnh sửa hiện dựa trên cấu trúc đối tượng XML, không được coi là xác nhận đã mở bằng draw.io.


## 13. Chốt bản cắt trắng và kiểm chứng kỹ thuật

Đã cắt 152 đơn vị chiều cao trắng thừa ở dưới, giữ nguyên vị trí bảng và đường nối. Canvas xuất còn 1800 × 1120; PNG 5400 × 3360. Đây là kích thước vùng hình, dùng chèn trong trang Word A4 ngang. Ở cùng chiều rộng 27,7 cm, cỡ chữ không thay đổi nhưng ảnh chiếm ít chiều cao trang hơn, dành chỗ cho chú thích và thuyết minh. Trong ảnh chỉ giữ chú giải ký hiệu; nội dung L1–L6 và chú thích hình theo câu chữ đã chốt nằm trong `chu-thich-duoi-hinh.md`.

Đã kết nối PostgreSQL chỉ đọc để kiểm tra trực tiếp 14 bảng, toàn bộ 64 cột hiển thị (tên, kiểu, PK, FK, UNIQUE một cột và nullability), cùng 11 FK/cardinality. Đã kiểm tra 6 đường logic vẫn là nét đứt có mũi tên, không có Crow’s Foot. Kết quả PASS lưu ở `verification.json`, database `zkp_ecommerce_new`, revision `0005`, ngày 12/11/2026. Kết luận chỉ áp dụng cho phạm vi bảng/cột/đường quan hệ hiển thị, không phải xác nhận toàn bộ mọi cột của database.

## 14. Rút gọn thuộc tính trên hình

Chú giải trên ảnh dùng mẫu đường vẽ trực tiếp (liền và đứt) trước nội dung “quan hệ khóa ngoại” và “liên kết nghiệp vụ”, thay cho chữ “Nét liền” và “Nét đứt”. Các mẫu này là đối tượng chỉnh sửa riêng trong draw.io, không phải quan hệ bổ sung.

Đã bỏ phần kiểu dữ liệu sau dấu `:` và dấu `?` khỏi toàn bộ 64 nhãn thuộc tính; giữ tên cột, PK/FK/UQ và biểu diễn cột kết hợp dưới dạng `FK, UQ`. Kiểm tra từng nhãn với bản đã khảo sát cho thấy các dấu khóa được giữ nguyên. Giữ nguyên 14 bảng, 11 FK/cardinality và 6 mũi tên nghiệp vụ; `selected-entities.json` không đổi. Đây là thay đổi trình bày, không xóa hay thay đổi ràng buộc trong PostgreSQL. Lần rút gọn này không truy cập lại database; kế thừa kết quả kiểm tra trực tiếp ở mục 13 và đối chiếu cấu trúc file trước/sau.
