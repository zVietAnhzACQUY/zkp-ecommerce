# Bản đồ mã nguồn bảo vệ đồ án ZKP

**Phạm vi:** hai kịch bản v2 của `E:\zkp-ecommerce`. Đối chiếu ngày 17/12/2026 từ mã nguồn, R1CS, `.sym`, manifest và kết quả thực nghiệm đã lưu. Việc rà soát chỉ đọc tệp. Trạng thái kích hoạt v2 của DB đang chạy và kết quả của một lượt chạy mới chưa được kiểm tra.

**Tra nhanh:** [Luồng khách hàng](#khach-hang) · [Luồng doanh nghiệp](#doanh-nghiep) · [Hai mạch](#mach) · [Kiểm thử](#kiem-thu) · [Hỏi gì, mở đâu](#tra-nhanh).

## 1. Tổng quan cấu trúc source code

Đọc mục 2–3 theo thứ tự để trình bày. Khi được hỏi một chi tiết, dùng bảng cuối tài liệu. Đường dẫn hiển thị tính từ gốc dự án. Số dòng tính từ 1, hai đầu đều thuộc đoạn trích.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Chọn giao thức | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L17) | `official_v2` | 17–24 | Ánh xạ schema, circuit và policy. Nhánh chính thức yêu cầu ứng dụng khác legacy và cờ scenarios-v2 trong DB đang bật. |
| Giao diện Holder | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L47) | `prove` | 47–55 | Cùng một WalletPanel nhận chứng thực, claim yêu cầu, tạo proof và gửi presentation cho hai kịch bản. |
| Điểm nối API | [apps/api/app/main.py](../apps/api/app/main.py#L185) | `include_router` | 185–192 | FastAPI gắn các router phát hành, xác minh, commerce, business và handoff. |
| Mạch và artifact | [scripts/build-circuits-v2.mjs](../scripts/build-circuits-v2.mjs#L35) | `verifyFromR1cs` | 35–48 | Từ R1CS và bộ tham số sinh zkey/VK, kiểm tra thứ tự public signals với .sym rồi ghi manifest. |
| Ranh giới Python và Node | [apps/api/app/protocol.py](../apps/api/app/protocol.py#L49) | `crypto_rpc` | 49–56 | Python gọi tiến trình Node cục bộ qua JSON stdin/stdout. Hai thao tác thực tế là pose và verify. |

<a id="khach-hang"></a>

## 2. Bản đồ luồng khách hàng

ABC Shop (`eshop`) cấp xác nhận. Lumi Home (`partner-store`) tạo yêu cầu gắn với báo giá. Hai luồng gặp nhau ở Customer Wallet khi khách đồng ý chia sẻ.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| 1 · Mở ví, xin cấp | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L19) | `unlock` | 19–44 | Mật khẩu → loadVault hoặc workerCall('create') → ví có s, U → verifyBinding đăng ký/đối chiếu U. Nút gửi đề nghị tại dòng 92–96 gọi POST /api/issuances với eshop. |
| 2 · Mở hồ sơ cấp | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L57) | `request_issuance` | 57–77 | Holder, issuer, phiên bản → tra U → bản ghi REQUESTED hoặc trả ID yêu cầu đang chờ. |
| 3 · Nhân viên duyệt | [apps/web/src/product/Operations.tsx](../apps/web/src/product/Operations.tsx#L21) | `IssuanceDesk` | 21–25 | ID đề nghị → xem snapshot và POST /issuances/{id}/approve qua API client → approve của FastAPI. |
| 4 · Lấy nguồn theo Holder | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L101) | `preview · source_snapshot` | 101–109 | preview và approve dùng chung bộ chọn. Với eshop v2 gọi customer_source(holder_id, at). |
| 5 · Tính số liệu | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L114) | `customer_source` | 114–118 | loyalty_window → commerce_rows → customer_snapshot → spending, completed, cancelled, total cùng kỳ, cutoff, cohort_digest. |
| 6 · Cam kết, ký, giao | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L146) | `approve · crypto_rpc` | 146–163 | Snapshot + U + khóa eshop → hf(metadata), r → crypto_rpc(pose) → envelope chứa C_L → ký Ed25519 → attestation ACTIVE, delivery mã hóa, issuance ISSUED. Thiếu khóa trả NO_ACTIVE_KEY. |
| 7 · Nhận vào ví | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L47) | `receive` | 47–48 | ID attestation → delivery + trust/keys → kiểm Ed25519, thời hạn, m và U → persist(bundle có opening). Chữ ký sai dừng trước khi lưu. |
| 8 · Lumi Home tạo giao dịch | [apps/web/src/ecosystem/StoreCheckout.tsx](../apps/web/src/ecosystem/StoreCheckout.tsx#L17) | `createQuote` | 17–21 | Địa chỉ, giỏ và ưu đãi → POST tạo quote → GET quote. refreshQuote đọc lại giá và trạng thái. |
| 9 · Tạo challenge | [apps/api/app/commerce.py](../apps/api/app/commerce.py#L217) | `quote_create · make_request` | 217–228 | quote_create kiểm ưu đãi → make_request → quote OPEN kèm operation_id và request_id. Không chọn ưu đãi thì quote READY. |
| 10 · Chuyển sang Customer Wallet | [apps/web/src/ecosystem/WalletLink.tsx](../apps/web/src/ecosystem/WalletLink.tsx#L28) | `open` | 28–38 | quoteId → POST /handoffs → mở URL ví. API handoff gắn request_id với quote, Holder và phiên khởi tạo. |
| 11 · Ví nhận yêu cầu | [apps/customer-wallet/src/App.tsx](../apps/customer-wallet/src/App.tsx#L8) | `App` | 8–13 | id và state trên URL → GET handoff → truyền requestId cho WalletPanel. finish báo kết thúc lượt mở ví. |
| 12 · Xem, đồng ý hoặc từ chối | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L91) | `prepare` | 91–92 | Xem yêu cầu → prepare → claim trả R, q. “Đồng ý & xác minh” → prove. “Từ chối chia sẻ” → decline, request CANCELLED. |
| 13 · Tạo witness và proof | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L19) | `fullProve` | 19–33 | WalletPanel.prove → workerCall → self.onmessage. Vault, R, q → input loyalty → WASM tính witness → zkey tạo proof → postMessage trả presentation. Ví dừng nếu không đủ điều kiện. |
| 14 · Gửi đến verifier | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L49) | `prove` | 49–55 | Presentation + Idempotency-Key → POST /api/presentations → present. Gói gồm envelope và chữ ký, proof, signals, circuit_id, request_id. |
| 15 · Kiểm tra rồi chốt | [apps/api/app/verification.py](../apps/api/app/verification.py#L151) | `present` | 151–193 | principal → verify_context (gồm chữ ký) → issued_to_holder → crypto_rpc(verify) → Node groth16.verify → khóa và kiểm lại → lưu VERIFIED, ghi redemption, đặt CONSUMED. Xem mục 8–9 cho từng nhánh. |
| 16 · Kết quả tại Lumi Home | [apps/api/app/product_acceptance.py](../apps/api/app/product_acceptance.py#L22) | `apply_context` | 22–26 | Quote đã khóa + kết quả hợp lệ → quote VERIFIED, discount lấy từ calculated_discount. quote_get (commerce.py, 229–238) tính tổng phải trả. Đặt đơn là thao tác kế tiếp của khách. |
| Nguồn tiền và kỳ của bước 5 | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L44) | `commerce_rows` | 44–78 | Đọc shop_orders theo tài khoản, cửa hàng eshop và kỳ. Lấy dòng hàng, thanh toán, lịch sử trạng thái, hoàn tiền hàng và phí theo batch. customer_snapshot dùng remaining_goods sau chiết khấu và hoàn tiền. |
| Cửa sổ thời gian của bước 5 | [apps/api/app/data_rules.py](../apps/api/app/data_rules.py#L6) | `loyalty_window` | 6–10 | Từ cutoff lùi một năm theo lịch Asia/Ho_Chi_Minh, điều chỉnh ngày cuối tháng. cohort_rows chọn đơn tạo từ start đến trước end. |
| Handoff ở bước 10–11 | [apps/api/app/handoffs.py](../apps/api/app/handoffs.py#L19) | `create` | 19–31 | Handoff PRESENTATION chỉ xuất phát từ partner-store với quote OPEN thuộc khách. Lưu request_id, Holder, phiên tạo và hạn rồi trả URL ví. get/checked ở dòng 33–50. finish ở 55–62 chỉ cập nhật trạng thái điều hướng. |

<a id="doanh-nghiep"></a>

## 3. Bản đồ luồng doanh nghiệp

Order Data Issuer mang mã `marketplace`, Logistics Issuer mang mã `logistics`. Ví của doanh nghiệp ABC Shop nằm trong ứng dụng `abc-business`, vai trò `BUSINESS`. Business Partner nhận kết quả qua hồ sơ hợp tác.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| 1 · Chuẩn bị hai nguồn | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L120) | `business_rows` | 120–139 | issuer + business_id → các dòng orders của từng nguồn. context lấy U, kỳ, cutoff, namespace và digest toàn bộ cohort Order Data. |
| 2 · Chốt và đối soát | [apps/api/app/business.py](../apps/api/app/business.py#L117) | `freeze_route` | 117–126 | Order Data gọi freeze_route → freeze → v2.freeze. Logistics gọi reconcile_route → reconcile → v2.reconcile. Dispatcher v2 ở dòng 40–41 và 52–53. |
| 3 · Đóng băng danh sách | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L141) | `freeze` | 141–148 | Mã bàn giao thực của Order Data + context → handover_manifest → validate_manifest → lưu manifest FROZEN, ID bằng digest. |
| 4 · So hai danh sách | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L150) | `reconcile` | 150–159 | Manifest đã chốt + hai nguồn → business_snapshot → reconcile_handover → RECONCILED hoặc HANDOVER_SET_MISMATCH. Thiếu bước chốt trả MARKETPLACE_MUST_FREEZE_FIRST. |
| 5 · Chuẩn bị hai lần cấp | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L161) | `business_source` | 161–169 | Mỗi lần approve dựng lại digest và tra bản RECONCILED, đọc lại hai nguồn. Trả t,c,h_o cho marketplace hoặc h,d cho logistics, cùng reconciliation_digest. Thiếu bản phù hợp trả RECONCILIATION_REQUIRED. |
| 6 · Hai Issuer ký độc lập | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L146) | `approve · crypto_rpc` | 146–163 | Mỗi đề nghị có issuer, schema, khóa, r và metadata riêng → C_M hoặc C_G → một envelope có chữ ký → một delivery. Holder dùng receive hai lần. |
| 7 · Hồ sơ hợp tác | [apps/api/app/business.py](../apps/api/app/business.py#L127) | `case_create` | 127–138 | Doanh nghiệp/đối tác + profile + kỳ → hồ sơ SUBMITTED. Thiếu profile trả COMPLETE_BUSINESS_PROFILE_FIRST. |
| 8 · Đối tác yêu cầu | [apps/api/app/business.py](../apps/api/app/business.py#L153) | `case_request` | 153–166 | CaseActions.send → case_request → make_request cho đúng Holder, đối tác và kỳ → REQUESTED + request_id. Yêu cầu còn mở và còn hạn được dùng lại. |
| 9 · Mở ví doanh nghiệp | [apps/web/src/product/BusinessSpace.tsx](../apps/web/src/product/BusinessSpace.tsx#L14) | `WalletPanel` | 14–20 | App của abc-business → BusinessSpace → WalletPanel theo hồ sơ và kỳ → prepare/claim → Holder đồng ý → prove. |
| 10 · Nối hai chứng thực | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L17) | `fullProve` | 17–33 | Vault, R, q → chọn marketplace rồi logistics, so metadata và h_o với h → input Business → WASM/witness → Groth16 → presentation với hai attestation theo đúng thứ tự. Thiếu nguồn hoặc khác kỳ/digest thì dừng. |
| 11 · Backend và Node | [apps/api/app/verification.py](../apps/api/app/verification.py#L99) | `verify_context · reconciliation_digest` | 99–140 | present → verify_context kiểm hai issuer/chữ ký, U, kỳ, doanh nghiệp và digest chung → đối chiếu signals → crypto_rpc → groth16.verify → present khóa và chốt như mục 8. |
| 12 · Ghi kết quả | [apps/api/app/product_acceptance.py](../apps/api/app/product_acceptance.py#L17) | `lock_context · apply_context` | 17–26 | lock_context yêu cầu case REQUESTED đúng Holder/đối tác → apply_context ghi VERIFIED và result_id. Trạng thái xung đột trả CASE_CHANGED. |
| 13 · Quyết định Business Partner | [apps/api/app/business.py](../apps/api/app/business.py#L167) | `decide` | 167–179 | CaseActions gửi quyết định và ghi chú → decide kiểm quyền, trạng thái VERIFIED và evidence_current → APPROVED hoặc DECLINED. Chưa xác minh trả VERIFICATION_REQUIRED. |

<a id="mach"></a>

## 4. Vị trí các mạch Circom

Các ngưỡng là public input. Giá trị dùng trong hai chương trình v2 nằm ở `POLICIES` và được verifier đối chiếu. 10.000 điểm cơ bản (bps) tương ứng 100%. `B` là output công khai đầu tiên.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Policy chính thức | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L17) | `POLICIES` | 17–19 | Loyalty dùng 5.000.000 VND, 10 đơn, 500 bps. Business dùng 9.500 bps giao, 300 bps hủy, 100 đơn tổng, 100 đơn bàn giao. |
| Loyalty · khai báo | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L4) | `LoyaltyCombinedV2` | 4–7 | Private: s, spending, completed, cancelled, total, r_L. Public input: U, C_L, m_L, minimum_spending, minimum_completed_orders, maximum_cancellation_bps, q. Output: B. |
| Loyalty · miền và số bit | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L8) | `Bounded` | 8–14 | s và r_L khác 0. Tiền và ngưỡng tiền 48 bit, tối đa 10¹⁴. counts[4] 32 bit, tối đa 10⁹. Ngưỡng bps 14 bit, tối đa 10.000. |
| Loyalty · ba điều kiện | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L15) | `ratio` | 15–21 | spending ≥ minimum_spending, completed ≥ minimum_completed_orders, total ≥ 1, completed + cancelled ≤ total. lhs = 10.000 × cancelled và rhs = maximum_cancellation_bps × total đều 48 bit, yêu cầu lhs ≤ rhs. |
| Loyalty · danh tính và request | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L22) | `binding` | 22–26 | holder.out = U, commitment.out = C_L, B = Poseidon(D_presentation(),s,q). main công khai bảy input đã liệt kê. |
| Loyalty · thứ tự và kích thước | [artifacts/loyalty_combined_v2/manifest.json](../artifacts/loyalty_combined_v2/manifest.json#L21) | `public_signal_order` | 21–31 | 3.179 constraints. Tám signals lần lượt là B, U, C_L, m_L, minimum_spending, minimum_completed_orders, maximum_cancellation_bps, q. |
| Business · khai báo | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L4) | `Business` | 4–8 | Private: s, t, c, h, h_o, d, r_M, r_G. Public input: U, C_M, C_G, m_M, m_G, delivery_min_bps, cancel_max_bps, min_total, min_shipped, q. Output: B. |
| Business · liên kết và miền | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L9) | `bounded` | 9–18 | s, r_M, r_G khác 0. h_o = h. Bảy counts 32 bit, tối đa 10⁹. Hai ngưỡng bps 14 bit, tối đa 10.000. t,h ≥ 1, d ≤ h ≤ t, c ≤ t, c+h ≤ t, t ≥ min_total, h ≥ min_shipped. |
| Business · hai tỷ lệ | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L19) | `products` | 19–21 | Bốn tích đều 48 bit. 10.000 × d ≥ delivery_min_bps × h (mẫu số là số bàn giao). 10.000 × c ≤ cancel_max_bps × t (mẫu số là toàn bộ đơn trong cohort). |
| Business · hai nguồn và request | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L22) | `binding` | 22–27 | holder dùng chung U. market và logistics tính lại hai commitment tương ứng. binding nối s với q thành B. main công khai mười input. |
| Business · thứ tự và kích thước | [artifacts/business_reconciled_v2/manifest.json](../artifacts/business_reconciled_v2/manifest.json#L21) | `public_signal_order` | 21–34 | 4.350 constraints. Mười một signals lần lượt là B, U, C_M, C_G, m_M, m_G, delivery_min_bps, cancel_max_bps, min_total, min_shipped, q. |
| Gadget dùng chung | [circuits/lib/checks.circom](../circuits/lib/checks.circom#L2) | `Bounded` | 2–7 | NonZero dùng IsZero. Bounded buộc Num2Bits(n) và LessEqThan(n,max). LE buộc đầu ra LessEqThan bằng 1. Mạch chính dùng thêm Num2Bits(48) cho tích. |
| Nguồn của số constraints | [scripts/build-circuits-v2.mjs](../scripts/build-circuits-v2.mjs#L41) | `nConstraints` | 41–48 | Đọc thứ tự từ .sym, so với orders[id], lấy info.nConstraints từ snarkjs.r1cs.info rồi ghi manifest. Đây là số ràng buộc trong R1CS biên dịch. |

**Đối chiếu artifact.** Header R1CS của loyalty ghi 1 output, 7 public input và 6 private input. Business ghi 1 output, 10 public input và 8 private input. Đã đọc trực tiếp hai header, đối chiếu số constraints với manifest, thứ tự wire công khai trong `.sym` và SHA-256 của hai file `.circom` với `source_sha256`.

## 5. Vị trí Poseidon Commitment

Ký hiệu cm_L, cm_M, cm_G trong câu hỏi tương ứng `C_L`, `C_M`, `C_G` trong Circom. Runtime dùng chung biến `C` và trường `envelope.commitment`. Dưới đây, P(…) biểu diễn một lần gọi Poseidon với các phần tử theo thứ tự.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Bí mật Holder | [apps/web/src/crypto.ts](../apps/web/src/crypto.ts#L5) | `randomField` | 5–8 | Trình duyệt sinh 32 byte bằng getRandomValues và lấy mẫu lại đến khi 0 < s < P của trường số. |
| U | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L5) | `pose` | 5–11 | workerCall('create') → self.onmessage → s=randomField() → U=P(hf('domain/v1','holder/v1'),s). Trả s,U và danh sách bundle rỗng. |
| Nhãn miền | [circuits/lib/domains_v2.circom](../circuits/lib/domains_v2.circom#L2) | `D_loyalty_v2` | 2–4 | Ba hằng D_loyalty_v2(), D_marketplace_v2(), D_logistics_v2(). Các nhãn tạo từ loyalty/v2, marketplace/v2, logistics/v2 trong protocol-v2.mjs, dòng 1–2. |
| Miền dùng chung | [circuits/lib/domains.circom](../circuits/lib/domains.circom#L2) | `D_presentation` | 2–6 | D_holder() và D_presentation() tương ứng holder/v1 và presentation/v1. Hai mạch v2 dùng lại hai miền này qua checks.circom. |
| Băm metadata và tạo blinding | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L149) | `approve · randbelow` | 149–155 | m=hf('metadata/v1',meta). Python lấy r đều trong [1,P−1] bằng secrets.randbelow(P−1)+1 cho từng attestation. domain=hf('domain/v1',nhãn issuer). |
| C_L | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L22) | `commitment` | 22–24 | P(D_loyalty_v2(), U, spending, completed, cancelled, total, r_L, m_L) = C_L. |
| C_M | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L22) | `market` | 22–23 | P(D_marketplace_v2(), U, t, c, h_o, r_M, m_M) = C_M. |
| C_G | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L24) | `logistics` | 24–25 | P(D_logistics_v2(), U, h, d, r_G, m_G) = C_G. |
| Tính khi cấp | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L152) | `approve · crypto_rpc` | 152–159 | approve chọn values theo issuer → crypto_rpc({op:'pose',values:[domain,U,…values,r,m]}) → C vào envelope, r và số liệu vào opening. |
| Phép Poseidon thực tế | [packages/crypto-node/protocol.mjs](../packages/crypto-node/protocol.mjs#L10) | `pose` | 10–13 | rpc.mjs nhánh pose (dòng 9) gọi pose(values) → buildPoseidon của circomlibjs → chuỗi thập phân phần tử trường. |

## 6. Vị trí Ed25519 và Attestation

Một envelope v2 gồm `format`, `metadata`, `metadata_field`, `commitment`. Chữ ký được truyền kèm envelope. Hai bên xác minh dùng lại đúng chuỗi byte mà Issuer đã ký.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Số liệu đầu vào khách hàng | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L78) | `customer_snapshot` | 78–97 | Từ cohort đúng cửa sổ: hủy trước bàn giao tính vào cancelled, đơn đã trả tiền và hoàn tất có tiền hàng còn dương tính vào completed và spending. total là số mã hợp lệ khác nhau. |
| Số liệu doanh nghiệp | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L143) | `business_snapshot` | 143–156 | Sau reconcile_handover: t là số đơn Order Data, c là số hủy trước bàn giao, h_o và h cùng lấy độ dài manifest, d đếm giao đúng thời điểm và không bị hủy trong khoảng kiểm tra. |
| Metadata và khóa | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L146) | `approve · hf` | 146–156 | approve chọn khóa ACTIVE theo issuer/schema và thời điểm. Metadata gồm định danh, U, kỳ/cutoff, cohort, rules, reconciliation_digest, hạn và registry. eshop có hạn 7 ngày, hai nguồn DN có hạn 30 ngày. |
| Chuẩn hóa và hash-to-field | [apps/api/app/protocol.py](../apps/api/app/protocol.py#L15) | `hf` | 15–25 | canonical = rfc8785.dumps. hf = số nguyên big-endian của SHA-256(label UTF-8 + byte 0 + canonical(value)) mod P, trả chuỗi thập phân. digest trả SHA-256 dạng hex. |
| Tạo khóa và byte ký · Python | [apps/api/app/protocol.py](../apps/api/app/protocol.py#L30) | `signing_bytes` | 30–41 | generate_key sinh Ed25519PrivateKey. private_key nạp PEM đã mã hóa. signing_bytes ghép tiền tố ZK-ATTESTATION-V2 và ký tự xuống dòng với canonical(envelope). |
| Ký · Python | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L156) | `approve · signing_bytes` | 156–163 | approve gọi private_key(key_id).sign(signing_bytes(envelope)), mã hóa chữ ký base64url. Ghi registry ACTIVE, lưu snapshot và liên kết attestation_id trong giao dịch. |
| Chuyển đến Holder | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L159) | `approve · delivery` | 159–171 | Bundle gồm envelope, signature và opening. encrypt_delivery mã hóa AES-GCM (protocol.py 42–47). GET /deliveries/{id} kiểm holder_id và hạn 600 giây rồi decrypt_delivery. Hết hạn nhận trả 410. |
| Kiểm khi nhận · trình duyệt | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L47) | `receive` | 47–47 | Web Crypto importKey('Ed25519') và subtle.verify trên tiền tố + canonicalize(envelope). Đồng thời kiểm khóa, kỳ hiệu lực, metadata_field và U trước persist. |
| Kiểm khi xuất trình · Python | [apps/api/app/verification.py](../apps/api/app/verification.py#L102) | `verify_context · Ed25519PublicKey` | 102–123 | verify_context lấy khóa công khai theo issuer/schema, gọi verify(signature,signing_bytes(E)), đối chiếu registry và trạng thái. Sai chữ ký trả INVALID_SIGNATURE. |
| Đối chứng · Node.js | [experiments/v2/comparison.mjs](../experiments/v2/comparison.mjs#L18) | `sign` | 18–25 | comparison.mjs dùng sign/verify cho phép đo trong RAM. Trong luồng phục vụ ứng dụng, Node RPC xử lý Poseidon và Groth16, hai bước Ed25519 phía server ở Python. |

## 7. Vị trí tạo Proof

Để trình diễn, mở `WalletPanel.tsx` ở nút “Đồng ý & xác minh”, sau đó mở `proof.worker.ts` ở `fullProve`. Witness tồn tại trong quá trình tính ở thiết bị Holder.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Giải mã dữ liệu riêng | [apps/web/src/vault.ts](../apps/web/src/vault.ts#L5) | `loadVault` | 5–12 | IndexedDB → loadVault dùng PBKDF2-SHA256 và AES-GCM → Vault chứa s, U và bundles. saveVault mã hóa khi lưu. |
| Claim và consent | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L47) | `prepare` | 47–55 | prepare nhận request và q. prove kiểm trạng thái nguồn còn ACTIVE, đúng phiên bản, còn hạn rồi chuyển các bundle đủ điều kiện cho worker. Hai nút quyết định ở dòng 92. |
| Khởi chạy worker | [apps/web/src/crypto.ts](../apps/web/src/crypto.ts#L9) | `workerCall` | 9–9 | new Worker(new URL('./proof.worker.ts',import.meta.url),{type:'module'}) → postMessage({op,value}). onmessage trả result/error rồi terminate. Timeout 180 giây. |
| Chọn circuit và dữ liệu | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L7) | `self.onmessage` | 7–28 | Kiểm policy, audience, expiry, q và circuit_id. Chọn bundle theo schema, issuer, U và kỳ. Ghép input từ s, U, q, ngưỡng, mở cam kết, commitment và metadata_field. Business thêm h_o của marketplace. |
| Nạp artifact và sinh proof | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L29) | `fullProve` | 29–34 | artifact() đối chiếu SHA-256 của WASM và zkey với manifest tải về. fullProve(input,wasm,zkey) → proof, publicSignals. Nếu lỗi thì postMessage(error). |
| Tính witness bên trong thư viện | [node_modules/snarkjs/src/groth16_fullprove.js](../node_modules/snarkjs/src/groth16_fullprove.js#L25) | `groth16FullProve` | 25–33 | snarkjs tại node_modules: wtns_calculate(input,wasmFile,wtns) ghi witness trong bộ nhớ → groth16_prove(zkeyFileName,wtns,…) trả proof và public signals. |
| Đóng gói và gửi | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L51) | `workerCall` | 51–54 | Worker chỉ trích envelope và signature từ bundle. UI giữ presentation chờ gửi trong sessionStorage, tái dùng Idempotency-Key → POST /presentations. VERIFIED gọi onVerified, REJECTED xóa bản presentation chờ. |
| R1CS trong quá trình build | [scripts/build-circuits-v2.mjs](../scripts/build-circuits-v2.mjs#L17) | `--r1cs` | 17–21 | circom2 biên dịch .circom thành .r1cs, .wasm và .sym. Dòng 35–40 dùng R1CS + ptau tạo/kiểm zkey, xuất verification_key.json. Worker tải WASM và zkey khi chứng minh. |

## 8. Vị trí xác minh Groth16

Đọc theo thứ tự `present → verify_context → issued_to_holder → crypto_rpc → groth16.verify → verify_context → apply_context`. FastAPI quyết định chấp nhận giao dịch. Kết quả phép kiểm Groth16 là một đầu vào cho quyết định đó.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Schema của gói | [apps/api/app/schemas.py](../apps/api/app/schemas.py#L25) | `Signed · Presentation` | 25–36 | Signed quy định dạng chữ ký. Presentation giới hạn circuit_id, số attestation, danh sách signals và kiểm field() trên từng signal, gồm cả B. |
| Xác thực và phân quyền | [apps/api/app/auth.py](../apps/api/app/auth.py#L20) | `principal` | 20–29 | Cookie phiên → token hash, session chưa hết hạn của đúng app, tài khoản và role hợp lệ → kiểm CSRF cho POST. present yêu cầu CUSTOMER hoặc BUSINESS. |
| API tiếp nhận | [apps/api/app/verification.py](../apps/api/app/verification.py#L151) | `present` | 151–168 | POST /api/presentations + Idempotency-Key. Tra request thuộc Holder → kiểm retry → verify_context → issued_to_holder. Hàm sau so tập ID đã cấp cho chính tài khoản (issuance.py 13–20). |
| Request, chính sách và circuit | [apps/api/app/verification.py](../apps/api/app/verification.py#L84) | `verify_context` | 84–100 | Kiểm OPEN, expiry, phiên, session_binding, audience, operation/verifier, policy đã đăng ký, circuit đang hoạt động và số chứng thực cần thiết. |
| Nguồn cấp và registry | [apps/api/app/verification.py](../apps/api/app/verification.py#L102) | `verify_context · Ed25519PublicKey` | 102–135 | Kiểm chữ ký từng envelope, hạn và trạng thái khóa/attestation, metadata_field, Holder, schema và ngữ cảnh kỳ. Hai nguồn doanh nghiệp còn phải khớp business_id, U, kỳ/cutoff, cohort, rules và reconciliation_digest. |
| Đối chiếu signals | [apps/api/app/verification.py](../apps/api/app/verification.py#L136) | `verify_context · public_signals` | 136–150 | Tính lại q, dựng expected từ envelope đã xác minh và policy. So public_signals[1:] theo đúng thứ tự. Kiểm cấu trúc proof và miền tọa độ trước RPC. B ở vị trí 0 được kiểm bởi phép verify toàn bộ proof. |
| Khóa xác minh được phép | [apps/api/app/circuit_registry.py](../apps/api/app/circuit_registry.py#L19) | `active_manifest_hash` | 19–24 | Tra circuit_versions theo ID, yêu cầu ACTIVE và đúng version, đối chiếu pinned_manifest để lấy hash được phép. |
| Python → Node | [apps/api/app/protocol.py](../apps/api/app/protocol.py#L49) | `crypto_rpc` | 49–56 | subprocess.run gửi JSON cho packages/crypto-node/rpc.mjs, đọc stdout, timeout 60 giây. Nhánh verify mang circuit_id, public_signals và proof. |
| Node → snarkjs | [packages/crypto-node/rpc.mjs](../packages/crypto-node/rpc.mjs#L10) | `groth16.verify` | 10–17 | Tra circuit đã biết, đọc manifest và verification_key.json, kiểm hash VK → groth16.verify(vk,signals,proof) → trả valid và manifest_hash. |
| Trả lỗi hoặc ghi nhận | [apps/api/app/verification.py](../apps/api/app/verification.py#L169) | `present` | 169–194 | RPC lỗi → UNAVAILABLE/CRYPTO_SERVICE_UNAVAILABLE. Sai manifest → UNAVAILABLE/CIRCUIT_UNAVAILABLE. Proof sai → REJECTED/INVALID_PROOF. Đạt → khóa và kiểm lại, ghi result, hiệu lực nghiệp vụ và CONSUMED cùng giao dịch. |

## 9. Vị trí request binding và chống replay

Có ba giá trị khác nhau cần chỉ đúng khi trả lời: `nonce` do server sinh cho yêu cầu, `q` băm toàn bộ yêu cầu đã gắn phiên và `B` do mạch tính từ bí mật ví cùng `q`. Idempotency-Key dùng để nhận lại kết quả khi gửi lại.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Tạo R cho quote hoặc case | [apps/api/app/commerce.py](../apps/api/app/commerce.py#L106) | `make_request` | 106–114 | Policy + Holder + verifier + kỳ → operation_id, request_id, nonce=secrets.token_urlsafe(32), audience, tham số policy, created_at, expires_at=at+300. Lưu body và DRAFT. |
| API tạo operation riêng | [apps/api/app/verification.py](../apps/api/app/verification.py#L38) | `operation` | 38–52 | POST /api/operations cũng tạo DRAFT và nonce. Luồng sản phẩm ở mục 2–3 gọi make_request từ quote_create/case_request. |
| Claim và tạo q | [apps/api/app/verification.py](../apps/api/app/verification.py#L58) | `claim` | 58–72 | Khóa hàng request của Holder, kiểm đúng app, hạn và trạng thái. Bổ sung session_binding=token_hash(session_id), tính hf('verification-request/v1',R), lưu q, phiên, U và OPEN. Cùng phiên có thể claim lại OPEN để lấy cùng q. |
| B ở mỗi mạch | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L24) | `binding` | 24–26 | B=Poseidon(D_presentation(),s,q); mạch Business ghi cùng phép tính ở business_reconciled_v2.circom dòng 25. Vì nonce nằm trong R, verify_context tính lại q từ R đã lưu. |
| Hết hạn, từ chối, dùng lại | [apps/api/app/verification.py](../apps/api/app/verification.py#L73) | `decline` | 73–95 | Holder từ chối → CANCELLED/NOT_PROVEN. Khi present, yêu cầu phải OPEN, chưa hết hạn và đúng phiên. REQUEST_EXPIRED khác REQUEST_CONSUMED. request_list dòng 53–57 hiển thị NOT_PROVEN cho DRAFT/OPEN đã hết hạn. |
| Retry sau mất phản hồi | [apps/api/app/verification.py](../apps/api/app/verification.py#L151) | `present · idempotency_key` | 151–165 | Cùng request, khóa, phiên/app và payload_digest → trả kết quả cũ. Cùng khóa nhưng payload đổi → HTTP 409 IDEMPOTENCY_CONFLICT ở nhánh tra trước khi verify. |
| Hai lượt gửi cùng request | [apps/api/app/verification.py](../apps/api/app/verification.py#L174) | `present · with_for_update` | 174–194 | Sau phép verify tốn CPU, giao dịch khóa hàng request rồi tra lại kết quả. Khóa ngữ cảnh sản phẩm, khóa Issuer và attestation, chạy lại verify_context (cả hạn/thu hồi). Một lần ghi VERIFIED và CONSUMED. Lượt cạnh tranh có thể gặp REQUEST_CONSUMED, CHECKOUT_CHANGED hoặc CASE_CHANGED. |
| Ràng buộc lưu trữ | [apps/api/app/db.py](../apps/api/app/db.py#L18) | `UniqueConstraint` | 18–20 | results đặt unique(request_id,idempotency_key). redemptions dùng request_id làm khóa chính, operation_id unique. Việc tuần tự hóa các khóa idempotency khác nhau trên cùng request dựa vào khóa hàng và kiểm lại trạng thái. |

## 10. Vị trí đối soát dữ liệu

Trong mã v2, bản chốt có schema `handover-manifest/v2` và vòng đời lưu trữ `FROZEN → RECONCILED`. Manifest này chứa tập mã đơn cùng ngữ cảnh nghiệp vụ. Manifest trong thư mục `artifacts` chứa thông tin mạch và hash tệp.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Lấy dữ liệu hai tổ chức | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L120) | `business_rows` | 120–139 | Lọc orders theo issuer_id và owner_id=business_id. Adapter gắn source_namespace='abc-orders', dùng handover_kind hoặc mặc định ACTUAL theo hợp đồng nguồn. context lấy marketplace, reconcile lấy logistics ở dòng 156. |
| Kiểm định dạng ở cửa CSV | [apps/api/app/sources.py](../apps/api/app/sources.py#L32) | `import_csv` | 32–45 | Trường source_order_id của CSV phải là 32 chữ số hex thường và duy nhất trong batch. Lỗi trả INVALID_SOURCE_CSV. |
| Quy tắc ID trong lớp v2 | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L9) | `identifier` | 9–18 | Chấp nhận 1–128 ký tự ASCII thuộc A–Z, a–z, 0–9, dấu chấm, gạch dưới, hai chấm, gạch nối. Trả nguyên chuỗi, phân biệt hoa/thường. tagged_digest băm SHA-256(domain ASCII + byte 0 + JCS(value)). |
| Lọc và loại trùng nguồn | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L61) | `cohort_rows` | 61–76 | Lọc owner, test flag và created_at trong [start,end). Khóa là source_order_id. Cùng ID và cùng canonical payload/thời điểm chỉ giữ một bản; bản xung đột trả DUPLICATE_SOURCE_CONFLICT. |
| Tập thực bàn giao | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L116) | `actual_handover_ids` | 116–128 | Lấy mã đúng namespace, bàn giao ACTUAL trước hoặc tại cutoff, không hủy trước bàn giao. Trả sorted(ids) cho từng nguồn. |
| Hash toàn cohort | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L130) | `business_cohort_digest` | 130–134 | Băm context và toàn bộ order_ids_sorted trong cohort Order Data với nhãn business-cohort/v2. |
| Hash manifest chốt | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L99) | `validate_manifest` | 99–114 | handover_manifest kiểm context, loại đầu vào trùng bằng lỗi, sắp xếp mã bàn giao. validate_manifest dựng lại dạng chuẩn rồi băm toàn manifest dưới nhãn handover-reconciliation/v2. |
| Đối chiếu tập đã chốt | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L136) | `reconcile_handover` | 136–145 | Kiểm lại cohort_digest từ Order Data. So trực tiếp cả hai danh sách đã sắp với manifest.order_ids_sorted. Khác cohort → COHORT_DIGEST_MISMATCH nội bộ, khác mã bàn giao → HANDOVER_SET_MISMATCH. |
| Trạng thái trước phát hành | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L150) | `reconcile · business_source` | 150–169 | reconcile tra bản đã freeze theo digest, so hai nguồn rồi ghi RECONCILED. business_source tra đúng digest ở trạng thái này và chạy lại business_snapshot. Thiếu bản → RECONCILIATION_REQUIRED, lỗi snapshot được ánh xạ HTTP 409 HANDOVER_SET_MISMATCH. |
| Phần Circom chịu trách nhiệm | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L9) | `h_o===h` | 9–12 | Mạch chỉ nhận số liệu, hai commitment và hai metadata field cùng U. Nó ràng buộc số bàn giao bằng nhau. Python xác minh danh sách trước khi ký, verifier so digest trong hai metadata đã ký (verification.py 131–135). |
| Nguồn Order Data từ đồng bộ ABC | [apps/api/app/synchronization.py](../apps/api/app/synchronization.py#L28) | `process` | 28–44 | Ngoài import_csv, Order Data có thể nhận bản ghi từ outbox ABC. process ghi orders với issuer_id marketplace và source_order_id bằng order_id nguồn. |

<a id="kiem-thu"></a>

## 11. Vị trí các test case

Bộ 29 ca gồm 14 bộ dữ liệu khách hàng và 15 bộ dữ liệu doanh nghiệp. ID ca nằm trong `LOYALTY` và `BUSINESS` của `cases.py`. Bảng bên dưới nối từng ID với quan sát UI đã lưu của lượt hoàn chỉnh ngày 10/11/2026. Các ca kiểm tính toàn vẹn, chống replay và sai VK có bộ kết quả riêng.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| Phát lại quy tắc nguồn | [experiments/v2/replay.py](../experiments/v2/replay.py#L8) | `qualifies` | 8–21 | Khối cấp module đọc từng *-adapter.json, gọi customer_snapshot/business_snapshot, so expected_values và qualifies. Nhánh mismatch yêu cầu đúng HANDOVER_SET_MISMATCH. |
| Kiểm UI | [experiments/v2/browser.mjs](../experiments/v2/browser.mjs#L40) | `consent` | 40–46 | consent(page,item) chấp thuận từ UI, theo dõi HTTP và kết quả tạo proof. Vòng lặp qua data.cases ở dòng 50–69 kiểm cả bước đối soát. |
| Lượt hoàn chỉnh 10/11 | [experiments/results/20261110-081532-feac3c/summary.md](../experiments/results/20261110-081532-feac3c/summary.md#L23) | `68` | 23–23 | 29 ca nguồn, 29 ca UI và 68 quan sát từ chối/tính nguyên tử. Phân bố UI: 16 chấp nhận, 8 báo thiếu điều kiện tại ví, 4 lỗi tạo proof tại ví, 1 chặn tại nguồn. |
| Lượt kiểm rộng 13/12 | [experiments/results/20261213-115048-431237/run-status.json](../experiments/results/20261213-115048-431237/run-status.json#L1) | `last_stage` | 1–7 | Thư mục này có 29 quan sát UI, 29 quan sát nguồn và 2 ca VK. run-status ghi failed ở giai đoạn browser data matrix and benchmarks. |
| Lượt đo lại 13/12 | [experiments/results/20261213-120041-c88206/ui-observations.csv](../experiments/results/20261213-120041-c88206/ui-observations.csv#L1) | `l-pass` | 1–3 | Lượt 20261213-120041-c88206 dùng l-pass và b-pass để đo. Hai ca UI đều đạt. Không dùng mẫu số 29 để mô tả riêng lượt đo này. |
| Chữ ký sai | [experiments/v2/attacks.py](../experiments/v2/attacks.py#L47) | `invalid-signature` | 47–49 | changed-commitment, changed-signed-message và invalid-signature → INVALID_SIGNATURE, kiểm ở Python. |
| Proof bị thay đổi | [experiments/v2/attacks.py](../experiments/v2/attacks.py#L78) | `altered-proof-valid-G1-point` | 78–79 | wrong-circuit → CONTEXT_MISMATCH; altered-proof-valid-G1-point → INVALID_PROOF. |
| Từng public signal | [experiments/v2/attacks.py](../experiments/v2/attacks.py#L80) | `altered-public-signal-` | 80–81 | ID altered-public-signal-0…7 (loyalty), 0…10 (business). Sửa B ở 0 → INVALID_PROOF, sửa các vị trí còn lại → PUBLIC_SIGNALS_MISMATCH. |
| Sai verification key | [experiments/v2/verification-key-check.mjs](../experiments/v2/verification-key-check.mjs#L11) | `wrong_vk_observed` | 11–17 | Hai ca có ID loyalty_combined_v2 và business_reconciled_v2. VK đúng → true, VK sai giữ nguyên nPublic và độ dài IC → false. Đây là phép kiểm độc lập trong Node. |
| Hết hạn challenge | [experiments/v2/attacks.py](../experiments/v2/attacks.py#L74) | `expired-challenge` | 74–77 | expired-challenge kỳ vọng REQUEST_EXPIRED cho cả hai kịch bản. |
| Đối soát sai mã | [tests/test_protocol_v2.py](../tests/test_protocol_v2.py#L58) | `test_equal_totals_different_handover_sets_rejected` | 58–60 | Cùng số lượng nhưng khác tập bàn giao → HANDOVER_SET_MISMATCH. b-set-mismatch kiểm cả nhánh UI tại nguồn. |
| Hai lượt gửi đồng thời | [experiments/v2/attacks.py](../experiments/v2/attacks.py#L94) | `simultaneous-submission-one-winner` | 94–104 | simultaneous-submission-one-winner và one-acceptance-row kiểm đúng một lần chấp nhận. lost-response-same-key-retry nhận lại ID cũ; replay-new-key bị REQUEST_CONSUMED. |
| Tích hợp khách hàng | [tests/test_v2_runtime.py](../tests/test_v2_runtime.py#L52) | `test_customer_db_adapter_refunds_and_real_acceptance` | 52–95 | Qua DB adapter, hoàn tiền, cấp chứng thực, tạo proof và acceptance cho giao dịch. |
| Tích hợp doanh nghiệp | [tests/test_v2_runtime.py](../tests/test_v2_runtime.py#L97) | `test_business_db_reconciliation_and_signatures` | 97–126 | Thay tập mã, xác minh hai nguồn, kiểm digest/chữ ký và q, kiểm receipt của đối tác rồi quyết định hợp tác. |
| Bằng chứng của lượt kiểm rộng | [experiments/results/20261213-115048-431237/ui-observations.json](../experiments/results/20261213-115048-431237/ui-observations.json#L2) | `l-pass` | 2–9 | Tệp JSON lưu quan sát theo từng ID. Có thể tìm l-pass hoặc b-set-mismatch để xem tầng xử lý, kỳ vọng và kết quả. |

### Tra cứu từng ca dữ liệu

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| l-pass | [experiments/v2/cases.py](../experiments/v2/cases.py#L3) | `l-pass` | 3–3 | Ca đạt chuẩn: 10 đơn, 6 triệu đồng. Đã xác minh. |
| l-s-exact | [experiments/v2/cases.py](../experiments/v2/cases.py#L4) | `l-s-exact` | 4–4 | Chi đúng 5 triệu đồng. Đã xác minh. |
| l-s-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L5) | `l-s-below` | 5–5 | Chi thiếu 1 đồng. Ví báo thiếu điều kiện. |
| l-s-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L6) | `l-s-above` | 6–6 | Chi vượt 1 đồng. Đã xác minh. |
| l-n-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L7) | `l-n-below` | 7–7 | 9 đơn hoàn tất. Ví báo thiếu điều kiện. |
| l-n-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L8) | `l-n-above` | 8–8 | 11 đơn hoàn tất. Đã xác minh. |
| l-c-exact | [experiments/v2/cases.py](../experiments/v2/cases.py#L9) | `l-c-exact` | 9–9 | Hủy 1/20, đúng 5%. Đã xác minh. |
| l-c-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L10) | `l-c-above` | 10–10 | Hủy 1/19, vượt 5%. Ví báo thiếu điều kiện. |
| l-c-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L11) | `l-c-below` | 11–11 | Hủy 1/21, dưới 5%. Đã xác minh. |
| l-empty | [experiments/v2/cases.py](../experiments/v2/cases.py#L12) | `l-empty` | 12–12 | Cohort rỗng. Ví báo thiếu điều kiện. |
| l-refund-part | [experiments/v2/cases.py](../experiments/v2/cases.py#L13) | `l-refund-part` | 13–13 | Hoàn một phần, vẫn đủ tiền và số đơn. Đã xác minh. |
| l-refund-part-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L14) | `l-refund-part-below` | 14–14 | Hoàn 1 đồng làm số tiền xuống dưới ngưỡng. Ví báo thiếu điều kiện. |
| l-refund-full | [experiments/v2/cases.py](../experiments/v2/cases.py#L15) | `l-refund-full` | 15–15 | Hoàn toàn bộ một đơn làm số đơn đủ điều kiện còn 9. Ví báo thiếu điều kiện. |
| l-refund-fee | [experiments/v2/cases.py](../experiments/v2/cases.py#L16) | `l-refund-fee` | 16–16 | Hoàn phí vận chuyển, tiền hàng vẫn đủ. Đã xác minh. |
| b-pass | [experiments/v2/cases.py](../experiments/v2/cases.py#L19) | `b-pass` | 19–19 | 200 đơn, bàn giao 100, giao thành công 96. Đã xác minh. |
| b-d-exact | [experiments/v2/cases.py](../experiments/v2/cases.py#L20) | `b-d-exact` | 20–20 | Giao 95/100, đúng 95%. Đã xác minh. |
| b-d-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L21) | `b-d-below` | 21–21 | Giao 94/100. Ví báo thiếu điều kiện. |
| b-d-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L22) | `b-d-above` | 22–22 | Giao 96/100. Đã xác minh. |
| b-c-exact | [experiments/v2/cases.py](../experiments/v2/cases.py#L23) | `b-c-exact` | 23–23 | Hủy 6/200, đúng 3%. Đã xác minh. |
| b-c-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L24) | `b-c-above` | 24–24 | Hủy 7/200. Ví báo thiếu điều kiện. |
| b-c-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L25) | `b-c-below` | 25–25 | Hủy 5/200. Đã xác minh. |
| b-min-exact | [experiments/v2/cases.py](../experiments/v2/cases.py#L26) | `b-min-exact` | 26–26 | t = h = 100, chạm cả hai ngưỡng. Đã xác minh. |
| b-t-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L27) | `b-t-above` | 27–27 | t = 101, h = 100. Đã xác minh. |
| b-t-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L28) | `b-t-below` | 28–28 | t = h = 99, dưới cả hai ngưỡng. Ví từ chối tạo proof, thông báo chung. |
| b-h-below | [experiments/v2/cases.py](../experiments/v2/cases.py#L29) | `b-h-below` | 29–29 | h = 99, t = 200. Ví từ chối tạo proof, thông báo chung. |
| b-h-above | [experiments/v2/cases.py](../experiments/v2/cases.py#L30) | `b-h-above` | 30–30 | h = 101, t = 200. Đã xác minh. |
| b-empty | [experiments/v2/cases.py](../experiments/v2/cases.py#L31) | `b-empty` | 31–31 | t = h = 0. Ví từ chối tạo proof, thông báo chung. |
| b-no-handover | [experiments/v2/cases.py](../experiments/v2/cases.py#L32) | `b-no-handover` | 32–32 | Có đơn nhưng h = 0. Ví từ chối tạo proof, thông báo chung. |
| b-set-mismatch | [experiments/v2/cases.py](../experiments/v2/cases.py#L33) | `b-set-mismatch` | 33–33 | Số lượng bàn giao bằng nhau, tập mã khác nhau. Chặn đối soát, chưa cấp chứng thực. |

**Đọc kết quả thực nghiệm.** Bảng 29 ca dùng hai cột kỳ vọng và quan sát trong [ui-observations.csv của lượt hoàn chỉnh](../experiments/results/20261110-081532-feac3c/ui-observations.csv). Có thể kiểm riêng [kết quả phát lại nguồn](../experiments/results/20261110-081532-feac3c/independent-replay.json), [68 quan sát kiểm tra đầu vào và gửi đồng thời](../experiments/results/20261110-081532-feac3c/adversarial-observations.json) và [hai ca sai VK](../experiments/results/20261110-081532-feac3c/verification-key-check.json). Lịch sử hai lượt tháng 12 được ghi trong [bảng đối chiếu mục 3.5](../experiments/results/20261213-120041-c88206/doi-chieu-muc-3-5.md).

## 12. Danh sách file ưu tiên mở khi Hội đồng hỏi

Mở sẵn 13 file dưới đây. Bắt đầu bằng biểu thức trong mạch, sau đó chỉ nơi tính đầu vào, người chịu trách nhiệm ký và nơi quyết định giao dịch. Với câu hỏi về kiểm thử, chuyển thẳng đến mục 11.

| Nội dung cần giải thích | File chính xác | Hàm/class | Dòng bắt đầu–kết thúc | Ý nghĩa |
|---|---|---|---:|---|
| 1 · Điều kiện khách hàng | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L4) | `LoyaltyCombinedV2` | 4–26 | Chỉ số tiền, số đơn, tỷ lệ hủy, commitment và binding. |
| 2 · Điều kiện doanh nghiệp | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L4) | `Business` | 4–27 | Chỉ hai mẫu số t/h, h_o=h và hai commitment. |
| 3 · Nguồn gốc bốn/năm số liệu | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L78) | `customer_snapshot · business_snapshot` | 78–156 | customer_snapshot, reconcile_handover và business_snapshot. |
| 4 · Nguồn chính thức và bản chốt | [apps/api/app/runtime_v2.py](../apps/api/app/runtime_v2.py#L141) | `freeze · business_source` | 141–169 | freeze → reconcile → kiểm lại trước ký. Policy thực tế ở dòng 19. |
| 5 · Ai cam kết, ai ký | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L146) | `approve · crypto_rpc` | 146–163 | Một đường đi từ snapshot đến envelope, signature và bundle. |
| 6 · Byte ký và metadata | [apps/api/app/protocol.py](../apps/api/app/protocol.py#L15) | `signing_bytes` | 15–34 | Phân biệt digest hex, hash-to-field và byte được Ed25519 ký. |
| 7 · Holder chấp thuận | [apps/web/src/product/WalletPanel.tsx](../apps/web/src/product/WalletPanel.tsx#L47) | `prove` | 47–55 | receive → prepare → prove, kiểm trạng thái rồi gửi. |
| 8 · Witness và proof | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L24) | `fullProve` | 24–33 | Dữ liệu thực đi vào WASM, gói công khai ra khỏi worker. |
| 9 · Quyết định xác minh | [apps/api/app/verification.py](../apps/api/app/verification.py#L151) | `present` | 151–194 | Phần xác minh trước và sau khóa hàng. claim ở 58–72, verify_context ở 84–150. |
| 10 · Phép kiểm Groth16 | [packages/crypto-node/rpc.mjs](../packages/crypto-node/rpc.mjs#L9) | `groth16.verify` | 9–17 | Mở nhánh verify để chỉ VK, signals, proof và hash manifest. |
| 11 · Tác động nghiệp vụ | [apps/api/app/product_acceptance.py](../apps/api/app/product_acceptance.py#L7) | `lock_context · apply_context` | 7–26 | Giảm giá báo giá hoặc ghi result_id vào hồ sơ. |
| 12 · Biên dịch và setup | [scripts/build-circuits-v2.mjs](../scripts/build-circuits-v2.mjs#L35) | `newZKey` | 35–48 | Quan hệ giữa R1CS, WASM, zkey, VK, public signals và manifest. Mã ghi setup một máy dùng cho demo. |
| 13 · 29 trường hợp | [experiments/v2/cases.py](../experiments/v2/cases.py#L2) | `LOYALTY` | 2–34 | Hai danh sách có ID ổn định. Dùng để chuyển từ câu hỏi về điều kiện sang trường hợp sát biên cụ thể. |

### Những câu Hội đồng có thể hỏi sâu

- **Đủ 10 đơn được tính thế nào?** Đơn phải hoàn tất, đã thanh toán trước hoặc tại cutoff và còn tiền hàng dương sau hoàn tiền. Ca `l-refund-full` làm số đơn đủ điều kiện giảm dù đơn từng hoàn tất.
- **Hai bên cùng báo 100 đơn thì đã đủ chưa?** Backend so từng mã với danh sách đóng băng. Circom ràng buộc `h_o === h` và tính lại hai commitment. Ca `b-set-mismatch` minh họa ranh giới giữa hai tầng.
- **Tại sao Python chỉ so `public_signals[1:]`?** Phần sau `B` được dựng lại từ dữ liệu công khai. `B` phụ thuộc `s` của ví. Node kiểm cả vector tín hiệu trong `groth16.verify`.
- **Hai tab gửi cùng lúc thì sao?** Có thể cả hai cùng tính verify. Chỉ giao dịch khóa được hàng request và còn thấy ngữ cảnh hợp lệ mới ghi nhận. Khóa retry giúp trả lại receipt cũ sau khi mất phản hồi.
- **Đối tác học được gì?** Presentation chứa metadata đã ký, U, commitment, proof và public signals. Ví giữ bí mật `s`, opening và số liệu nguồn. Dùng lại U hoặc cùng attestation cho phép liên kết các lần xuất trình.
- **Chứng minh đạt có tự động phê duyệt hợp tác không?** `apply_context` ghi hồ sơ `VERIFIED`. `decide` yêu cầu Business Partner chọn `APPROVED` hoặc `DECLINED`.
- **Trusted setup ở mức nào?** `build-circuits-v2.mjs` dòng 24–47 ghi nhận ceremony phục vụ demo trên một máy. Có thể chỉ ngay nơi dùng R1CS kiểm tra zkey, xuất VK và ghim hash artifact.

<a id="tra-nhanh"></a>

### Bảng tra cứu nhanh

| Khi Hội đồng hỏi | Mở file nào | Tìm function nào |
|---|---|---|
| Poseidon là gì và tạo Commitment ở đâu? | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L152) | `approve → crypto_rpc('pose')` — Hàm băm trên phần tử trường, đầu vào của từng issuer ở dòng 154. |
| Ai ký Attestation? | [apps/api/app/issuance.py](../apps/api/app/issuance.py#L157) | `approve → private_key(...).sign` — Khóa Ed25519 của Issuer. |
| Wallet tạo Proof ở đâu? | [apps/web/src/proof.worker.ts](../apps/web/src/proof.worker.ts#L32) | `self.onmessage → groth16.fullProve` |
| R1CS được sử dụng ở đâu? | [scripts/build-circuits-v2.mjs](../scripts/build-circuits-v2.mjs#L36) | `zKey.newZKey / verifyFromR1cs` |
| Backend xác minh Proof ở đâu? | [apps/api/app/verification.py](../apps/api/app/verification.py#L163) | `present → verify_context → crypto_rpc` |
| Phép kiểm Groth16 thực sự ở đâu? | [packages/crypto-node/rpc.mjs](../packages/crypto-node/rpc.mjs#L15) | `groth16.verify` |
| Làm sao chống replay? | [apps/api/app/verification.py](../apps/api/app/verification.py#L176) | `claim / verify_context / present` |
| Làm sao đối soát hai nguồn dữ liệu? | [apps/api/app/data_rules_v2.py](../apps/api/app/data_rules_v2.py#L136) | `reconcile_handover → actual_handover_ids` |
| Điều kiện khách hàng nằm ở đâu? | [circuits/loyalty_combined_v2.circom](../circuits/loyalty_combined_v2.circom#L15) | `LoyaltyCombinedV2` |
| Điều kiện doanh nghiệp nằm ở đâu? | [circuits/business_reconciled_v2.circom](../circuits/business_reconciled_v2.circom#L18) | `Business` |
| Ai áp dụng ưu đãi hoặc quyết định hợp tác? | [apps/api/app/product_acceptance.py](../apps/api/app/product_acceptance.py#L22) | `apply_context` — Đối tác quyết định ở business.py, hàm decide. |
| Bộ 29 ca nằm ở đâu? | [experiments/v2/cases.py](../experiments/v2/cases.py#L2) | `LOYALTY / BUSINESS` |
