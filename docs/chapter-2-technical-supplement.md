# Bổ sung kỹ thuật cho Chương 2: hai giao thức v2

Tài liệu được lập ngày 05/11/2026 từ mã nguồn tại E:\zkp-ecommerce, phục vụ hoàn thiện phần phân tích và thiết kế. Căn cứ phiên bản, hash tệp, phân loại phát biểu và giới hạn kiểm chứng được ghi trong [bảng rà soát](E:/zkp-ecommerce/docs/chapter-2-source-audit.md). Phần dưới mô tả thiết kế được hiện thực trong working tree; không khẳng định cấu hình DB hiện chạy đã được quan sát. Không đưa kết quả đo hiệu năng vào phần thiết kế.

## 1. Kiến trúc và ký hiệu

Hệ thống gồm tám frontend có origin riêng, cùng sử dụng FastAPI modular monolith và PostgreSQL. ABC Shop là nguồn phát hành trong kịch bản khách hàng; Customer Wallet là ứng dụng Holder; Lumi Home là Verifier. Trong kịch bản doanh nghiệp, Order Data Issuer và Logistics Issuer phát hành hai xác nhận; đại diện ABC sử dụng ví tích hợp trong ABC Business; Business Partner xác minh và ghi quyết định riêng. Platform Administration quản trị registry, tài khoản, tổ chức và audit. Node subprocess thực hiện Poseidon hoặc Groth16 verify cho backend; Web Worker thực hiện chứng minh trên trình duyệt.

Các origin được khai báo tại [app_boundaries.py:5](E:/zkp-ecommerce/apps/api/app/app_boundaries.py:5):

| Ứng dụng | Origin trong cấu hình nguồn |
| --- | --- |
| ABC Shop | http://abc-shop.localhost:5311 |
| ABC Business | http://abc-business.localhost:5312 |
| Lumi Home, định danh kỹ thuật partner-store | http://partner-store.localhost:5313 |
| Customer Wallet | http://customer-wallet.localhost:5314 |
| Order Data Issuer | http://order-data-issuer.localhost:5315 |
| Logistics Issuer | http://logistics-issuer.localhost:5316 |
| Business Partner | http://business-partner.localhost:5317 |
| Platform Administration | http://platform-admin.localhost:5318 |

Proxy gán X-ZKP-App theo ứng dụng và chuyển API về backend loopback; backend kiểm tra app, route, role, phiên, Origin với phương thức thay đổi dữ liệu và CSRF. Origin riêng không phải tám backend hoặc tám miền quản trị độc lập. Cookies có tên theo app, HttpOnly, SameSite=Strict, path=/api và không khai báo Domain; Secure phụ thuộc origin HTTPS. Quyền sở hữu và tổ chức vẫn phải kiểm tra tại handler. Xem [vite-app.ts:6](E:/zkp-ecommerce/apps/shared/vite-app.ts:6), [serve-ecosystem.mjs:15](E:/zkp-ecommerce/scripts/serve-ecosystem.mjs:15), [main.py:30](E:/zkp-ecommerce/apps/api/app/main.py:30), [auth.py:20](E:/zkp-ecommerce/apps/api/app/auth.py:20), [main.py:91](E:/zkp-ecommerce/apps/api/app/main.py:91).

Ký hiệu cm chỉ commitment, tránh nhầm C là số đơn hủy. U là subject binding; s là bí mật của Holder. r_L, r_M, r_G là randomness mở các commitment; m_L, m_M, m_G là phần tử trường thu được từ metadata tương ứng. q ràng buộc verification request; B là đầu ra ràng buộc s với q. Chỉ số có đơn vị tiền dùng VND nguyên; tỷ lệ dùng basis points, 10000 bps = 100%.

## 2. Mã hóa, commitment và chữ ký

### 2.1. Phần tử trường và phân biệt miền

Trường vô hướng dùng trong circuit có modulus:

P = 21888242871839275222246405745257275088548364400416034343698204186575808495617.

Với JCS là JSON Canonicalization theo RFC 8785, định nghĩa hàm trong hiện thực:

HF(label,x) = OS2IP_BE(SHA256(UTF8(label) || 0x00 || UTF8(JCS(x)))) mod P.

Kết quả được biểu diễn bằng chuỗi số thập phân chuẩn. Phía Python dùng rfc8785.dumps, Node/trình duyệt dùng canonicalize. Field validator backend yêu cầu chuỗi thập phân không dấu, không số 0 đầu thừa và giá trị nhỏ hơn P. Các số JSON trong metadata/chính sách vẫn là số nguyên JSON; không tự chuyển mọi trường của metadata thành chuỗi trước khi JCS. Các chỉ số/opening và public signals được truyền dạng chuỗi thập phân.

Domain Poseidon được tạo bởi D(label)=HF("domain/v1",label), trong đó label là chuỗi JSON được canonicalize, có dấu ngoặc kép trong dữ liệu băm. Không phải SHA-256 trực tiếp tên nhãn rồi bỏ qua JCS. Nhãn holder/v1 và presentation/v1 tiếp tục được dùng trong v2; chỉ ba miền commitment đổi sang v2.

| Miền | Giá trị D trong circuit |
| --- | --- |
| holder/v1 | 11627949466978627379843391904334152903483083605353593162873528883431645630991 |
| presentation/v1 | 15090850933540991670196576984629291088262271543680568294656846041847614363564 |
| loyalty/v2 | 10094573693609204306578739385123702739503544442767741506848819494765134727778 |
| marketplace/v2 | 1093764393297479697565373918340370942891554571409821208322305412202099745798 |
| logistics/v2 | 16043676687994664768532106020611553681513884974220417074834629514941311593030 |

Căn cứ: [protocol.py:15](E:/zkp-ecommerce/apps/api/app/protocol.py:15), [protocol.mjs:4](E:/zkp-ecommerce/packages/crypto-node/protocol.mjs:4), [crypto.ts:2](E:/zkp-ecommerce/apps/web/src/crypto.ts:2), [domains.circom:2](E:/zkp-ecommerce/circuits/lib/domains.circom:2), [domains_v2.circom:2](E:/zkp-ecommerce/circuits/lib/domains_v2.circom:2).

### 2.2. Công thức cụ thể

Gọi M_i là đối tượng metadata đã ký của nguồn i, với m_i=HF("metadata/v1",M_i). Các cấu trúc Poseidon có thứ tự chính xác:

U = Poseidon_2(D("holder/v1"), s).

cm_L = Poseidon_8(D("loyalty/v2"), U, S, N, C, T, r_L, m_L).

cm_M = Poseidon_7(D("marketplace/v2"), U, T, C, H_o, r_M, m_M).

cm_G = Poseidon_6(D("logistics/v2"), U, H_l, D, r_G, m_G).

q = HF("verification-request/v1", R).

B = Poseidon_3(D("presentation/v1"), s, q).

D trong vị trí chỉ số logistics là số đơn giao thành công; D("...") là hàm lấy domain. Đây là hai ký hiệu khác nhau. Không nối thêm business_id, period, digest, policy hoặc chữ ký trực tiếp vào các Poseidon commitment: thông tin ngữ cảnh của xác nhận được băm vào m_i; thông tin policy/giao dịch/phiên nằm trong R rồi được băm vào q. Các trường có tên C_L/C_M/C_G trong code tương ứng cm_L/cm_M/cm_G trong báo cáo.

B không phải boolean đạt điều kiện, không được kiểm tra B=1 và không thay thế các ràng buộc bất đẳng thức. Groth16 chứng minh quan hệ của circuit với cả vector public signals, bao gồm B. Backend exact-match các vị trí sau B với dữ liệu mong đợi; tính đúng của B với s và q được circuit/Groth16 ràng buộc.

Căn cứ: [loyalty_combined_v2.circom:22](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:22), [business_reconciled_v2.circom:22](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:22), [issuance.py:124](E:/zkp-ecommerce/apps/api/app/issuance.py:124), [verification.py:133](E:/zkp-ecommerce/apps/api/app/verification.py:133).

s được tạo bằng crypto.getRandomValues và rejection sampling để 0<s<P trong Worker khi tạo ví. Holder giữ s; backend chỉ đăng ký U. Randomness r do Issuer backend tạo bằng CSPRNG trong 1..P−1; backend dùng chỉ số nguồn và r để tính commitment, rồi chuyển opening riêng cho Holder. Vì vậy không viết rằng chỉ Holder từng biết r hoặc rằng backend không bao giờ xử lý chỉ số riêng. Issuer biết chỉ số và r của xác nhận mình phát hành, nhưng không cần biết s. Xem [crypto.ts:6](E:/zkp-ecommerce/apps/web/src/crypto.ts:6), [Worker:9](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:9), [issuance.py:124](E:/zkp-ecommerce/apps/api/app/issuance.py:124).

### 2.3. Thông điệp được ký và bốn lớp dữ liệu

Cả Credential khách hàng và hai Attestation doanh nghiệp dùng một envelope:

E = {format, metadata, metadata_field, commitment},

trong đó format="zk-attestation/v2", metadata=M_i, metadata_field=m_i và commitment=cm_i. Tên gọi Credential/Attestation diễn đạt vai trò nghiệp vụ; không tương ứng hai định dạng lưu riêng hoặc mặc định là W3C Verifiable Credentials.

Metadata v2 có đúng các trường: attestation_id, issuer_id, key_id, schema_id, subject_binding, business_id, period_start, period_end, cutoff_at, rules_id, cohort_digest, reconciliation_digest, issued_at, expires_at, status_registry_id, status_entry_id. Các timestamp là số nguyên giây Unix; U là chuỗi phần tử trường. Trong kịch bản khách hàng business_id và reconciliation_digest là null; cohort_digest có giá trị. Trong kịch bản doanh nghiệp các trường ngữ cảnh và hai digest được điền tương ứng. status_registry_id hiện là zkcommerce-local-v1; hậu tố này không biến envelope v2 thành v1.

Chữ ký được tạo trên:

sigma_i = Ed25519.Sign(sk_i, ASCII("ZK-ATTESTATION-V2\n") || JCS_UTF8(E_i)).

\n ở trên là một byte newline, không phải hai ký tự gạch chéo và n. Chữ ký Ed25519 được base64url không padding. Chữ ký ràng buộc cả metadata, m và cm qua E; không ký opening riêng trong presentation. Tính nhất quán opening–cm được circuit kiểm tra. Ed25519 được kiểm tra bằng WebCrypto khi nhận gói vào ví và bằng cryptography tại backend khi xác minh, **không được xác minh trong hai circuit**.

Căn cứ: [protocol.py:26](E:/zkp-ecommerce/apps/api/app/protocol.py:26), [issuance.py:121](E:/zkp-ecommerce/apps/api/app/issuance.py:121), [WalletPanel.tsx:21](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:21), [verification.py:101](E:/zkp-ecommerce/apps/api/app/verification.py:101).

Cần tách bốn lớp dữ liệu khi mô tả quyền riêng tư:

| Lớp | Nội dung | Nơi xử lý |
| --- | --- | --- |
| Circuit-private | s, r và các chỉ số theo bảng ở mục 3 | Holder/Worker; chỉ số và r cũng được nguồn phát hành biết |
| Public signals | U, cm, m, ngưỡng, q, B theo đúng thứ tự | Groth16 và backend |
| Metadata/chữ ký ngoài circuit | E và sigma; nguồn, schema, kỳ, cutoff, digest, thời hạn, status IDs | Wallet kiểm tra khi nhận; backend kiểm tra trust, chữ ký, trạng thái và ngữ cảnh |
| Toàn presentation | request_id, circuit_id, attestations=[{envelope,signature}], proof, public_signals | Holder POST tới API; backend xác minh và lưu presentation công khai khi thành công |

Header Idempotency-Key không phải public signal. Request body không có opening, s hoặc toàn witness. Strict schema từ chối trường thừa ở Presentation/Signed; envelope và proof còn có kiểm tra cấu trúc cụ thể trong verifier. Điều này không đồng nghĩa mọi dữ liệu công khai đều ẩn danh hoặc không liên kết được. Xem [schemas.py:24](E:/zkp-ecommerce/apps/api/app/schemas.py:24), [Worker:33](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:33), [verification.py:178](E:/zkp-ecommerce/apps/api/app/verification.py:178).

## 3. Circuit, signal order và ràng buộc

### 3.1. Kịch bản khách hàng

Đường dẫn: circuits/loyalty_combined_v2.circom; template LoyaltyCombinedV2(); main instantiates template này.

| Loại | Tên đúng trong circuit | Ý nghĩa |
| --- | --- | --- |
| Private | s, spending, completed, cancelled, total, r_L | Bí mật Holder; S,N,C,T; randomness |
| Public input | U, C_L, m_L | Subject binding, cm và hash metadata |
| Public input | minimum_spending, minimum_completed_orders, maximum_cancellation_bps, q | Ngưỡng và request binding |
| Public output | B | Ràng buộc s với q |

Thứ tự publicSignals thực tế:

[B, U, C_L, m_L, minimum_spending, minimum_completed_orders, maximum_cancellation_bps, q].

Circuit kiểm tra s và r_L khác 0, U đúng từ s, commitment đúng từ các giá trị private và metadata field; đồng thời:

S ≥ minimum_spending; N ≥ minimum_completed_orders;
T ≥ 1; N+C ≤ T;
10000C ≤ maximum_cancellation_bps × T.

Với policy hiện được backend allowlist: S≥5.000.000 VND, N≥10, 10000C≤500T. Bốn biểu thức người dùng yêu cầu đối chiếu đều có ràng buộc trực tiếp trong circuit; riêng việc chọn đúng đơn, tính hoàn tiền, kỳ và nguồn không được circuit tự tính từ lịch sử.

S và minimum_spending được Num2Bits(48) và giới hạn ≤10^14; N,C,T,minimum_completed_orders được Num2Bits(32), ≤10^9. maximum_cancellation_bps dùng 14 bit và ≤10000. Các tích so tỷ lệ được ràng buộc 48 bit, các phép LE liên quan dùng 48 bit. Vì các toán hạng không âm và có miền nhỏ hơn P rất nhiều, không thể dùng số âm biểu diễn modulo P hoặc tràn trường để vượt điều kiện trong các miền được ràng buộc.

Căn cứ: [circuit:4](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:4), [checks:5](E:/zkp-ecommerce/circuits/lib/checks.circom:5), [runtime_v2.py:18](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:18).

### 3.2. Kịch bản doanh nghiệp

Đường dẫn: circuits/business_reconciled_v2.circom; tên template thực tế Business(); main instantiates Business().

| Loại | Tên đúng trong circuit | Ý nghĩa |
| --- | --- | --- |
| Private | s, t, c, h, h_o, d, r_M, r_G | Bí mật Holder; T,C,H_l,H_o,D; hai randomness |
| Public input | U, C_M, C_G, m_M, m_G | Binding, hai commitment và hai metadata field |
| Public input | delivery_min_bps, cancel_max_bps, min_total, min_shipped, q | Các ngưỡng và request binding |
| Public output | B | Ràng buộc s với q |

Thứ tự publicSignals thực tế:

[B, U, C_M, C_G, m_M, m_G, delivery_min_bps, cancel_max_bps, min_total, min_shipped, q].

Circuit ràng buộc hai commitment, cùng U và s; s,r_M,r_G khác 0. Trong báo cáo có thể đặt H=H_l=h, với h_o=H_o và h_o===h:

H_o=H_l; T≥1; H≥1;
D≤H≤T; C≤T; C+H≤T;
T≥min_total; H≥min_shipped;
10000D≥delivery_min_bps×H;
10000C≤cancel_max_bps×T.

Với policy v2 hiện có: delivery_min_bps=9500, cancel_max_bps=300, min_total=min_shipped=100. Tất cả biểu thức H_o=H_l; 10000D≥9500H; 10000C≤300T; D≤H≤T; C+H≤T; T≥100; H≥100 đều có trong circuit. Tên H là ký hiệu viết gọn của báo cáo, không phải một input bổ sung.

t,c,h,d,h_o,min_total,min_shipped dùng 32 bit, ≤10^9. Hai bps dùng 14 bit, ≤10000. Các so sánh count/sum dùng LE(34); các tích tỷ lệ dùng Num2Bits(48) và LE(48). Các tích tối đa 10^13 và tổng count tối đa 2×10^9 nằm trong các miền này, thấp hơn P. Không dùng phép chia làm tròn tỷ lệ trong circuit; dùng tích chéo nguyên và yêu cầu mẫu số dương.

Căn cứ: [circuit:4](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:4), [checks:6](E:/zkp-ecommerce/circuits/lib/checks.circom:6).

### 3.3. Truy vết signals và policy

Thứ tự trên đồng thời xuất hiện trong main public list của circuit (output B đứng trước), packages/crypto-node/protocol-v2.mjs và artifact manifest. Các wire 1–8 trong [loyalty SYM:1](E:/zkp-ecommerce/artifacts/loyalty_combined_v2/loyalty_combined_v2.sym:1) và 1–11 trong [business SYM:1](E:/zkp-ecommerce/artifacts/business_reconciled_v2/business_reconciled_v2.sym:1) mô tả đúng thứ tự này; verification key ghi nPublic tương ứng 8 và 11. Worker đưa input theo tên vào snarkjs.groth16.fullProve và chuyển nguyên publicSignals trả về vào presentation. Backend dựng vector mong đợi từ request và envelope đã xác minh, so sánh public_signals[1:] chính xác theo thứ tự, rồi gọi Groth16.verify với toàn bộ vector. Không diễn giải vector bằng thứ tự do client tự khai báo.

Ngưỡng là public inputs của circuit, có khả năng biểu diễn nhiều bộ giá trị trong miền hợp lệ. Tuy nhiên backend v2 chỉ chấp nhận hai policy ID hiện được định nghĩa, policy_version=2 và bộ tham số phải đúng allowlist cũng như registry đang enabled. Không được nói Holder có thể tự giảm ngưỡng, hoặc circuit v2 chỉ biết duy nhất một hằng số ngưỡng compile-time. v1 bị loại khỏi policy v2 bởi circuit_id, format/schema, phiên bản policy, độ dài/thứ tự signals và domain commitment.

Căn cứ: [protocol-v2.mjs:3](E:/zkp-ecommerce/packages/crypto-node/protocol-v2.mjs:3), [Worker:14](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:14), [Worker:24](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:24), [verification.py:82](E:/zkp-ecommerce/apps/api/app/verification.py:82), [verification.py:134](E:/zkp-ecommerce/apps/api/app/verification.py:134), [RPC:10](E:/zkp-ecommerce/packages/crypto-node/rpc.mjs:10).

Hai manifest v2 mô tả Groth16/bn128 và bộ WASM/zkey/vkey tương ứng. Sự tồn tại artifact và hỗ trợ v2 trong code khác với activation trong DB. Nhánh chính thức chọn v2 khi protocol_activation bật và app khác legacy; registry còn phải có policy/circuit đúng phiên bản. Bảng rà soát ghi riêng hash đã kiểm tra và phần runtime chưa quan sát được; không lấy trạng thái đó làm giả định mặc định trong báo cáo.

## 4. Manifest và đối soát hai nguồn

### 4.1. Ba loại digest

Cohort là tập đơn tạo trong kỳ. Tập bàn giao là tập con có sự kiện bàn giao thực tế đáp ứng quy tắc. Hai tập không đồng nhất, kể cả khi có cùng số lượng ở một trường hợp cụ thể.

1. **Customer cohort digest**: SHA256(ASCII("customer-cohort/v2") || NUL || JCS_UTF8(customer_manifest)). Manifest gồm schema="customer-cohort/v2", subject_id, period_start, period_end, cutoff_at, rules_id="loyalty-rules/v2", order_ids_sorted của toàn tập chọn. subject_id ở đây là ID chủ thể tại nguồn, không phải U.
2. **Business cohort digest**: SHA256(ASCII("business-cohort/v2") || NUL || JCS_UTF8(business_manifest)). Business manifest gồm schema="business-cohort/v2", business_id, subject_binding, period_start, period_end, cutoff_at, rules_id, source_namespace và order_ids_sorted của toàn cohort Order Data.
3. **Handover reconciliation digest**: SHA256(ASCII("handover-reconciliation/v2") || NUL || JCS_UTF8(handover_manifest)). Handover manifest chứa cohort_digest và chỉ danh sách mã đã bàn giao, theo schema ở phần sau.

Cả ba là chuỗi hex lowercase 64 ký tự; không trực tiếp giảm modulo P và không là private input riêng của circuit. Khi nằm trong metadata đã ký, chúng được đưa gián tiếp vào m=HF("metadata/v1",M), do đó liên kết với commitment qua m.

Ngoài ra snapshot runtime có source_digest dùng hàm digest() SHA-256 của canonical JSON, không thêm domain/NUL: khách hàng băm customer manifest; doanh nghiệp băm đối tượng tổng hợp trả từ business_snapshot. Đây không phải tên khác của cohort_digest hay reconciliation_digest và không phải trường metadata được phát hành. Không tự thêm source_digest vào envelope/circuit.

Căn cứ: [data_rules_v2.py:96](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:96), [:130](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:130), [:110](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:110), [runtime_v2.py:54](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:54), [:109](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:109), [protocol.py:18](E:/zkp-ecommerce/apps/api/app/protocol.py:18).

### 4.2. Schema và chuẩn hóa thực tế

Handover manifest có **đúng** các trường sau, không cho thiếu/thừa trường trong validate_manifest:

| Trường | Kiểu và điều kiện |
| --- | --- |
| schema | Chuỗi chính xác handover-manifest/v2 |
| business_id | Chuỗi ASCII [A-Za-z0-9._:-], độ dài 1–128 |
| subject_binding | Chuỗi thập phân canonical của phần tử trường, 0≤U<P; luồng binding thực từ chối U=0 |
| period_start, period_end, cutoff_at | Số nguyên thực sự, không bool; 0..2^53−1; 0≤start<end≤cutoff |
| cohort_digest | Chuỗi lowercase hex đúng 64 ký tự |
| rules_id | Chuỗi ops-rules/v2 |
| source_namespace | Chuỗi ASCII cùng quy tắc identifier; runtime dùng abc-orders |
| order_ids_sorted | Danh sách mã ASCII cùng quy tắc identifier; không trùng, tăng dần |

Không trim khoảng trắng, không đổi hoa/thường, không Unicode normalization. Mã có khoảng trắng hoặc dấu ngoài regex bị từ chối. Sắp xếp Python theo thứ tự chuỗi; do mọi ký tự hợp lệ đều ASCII, có thể mô tả là thứ tự từ điển ASCII, không dùng locale tiếng Việt hoặc sắp theo số trong ID.

handover_manifest nhận danh sách chưa sắp xếp, xác thực từng ID, **từ chối trùng**, rồi sort. validate_manifest dựng lại giá trị chuẩn và so canonical bytes, vì vậy manifest đầu vào đã ký/băm phải có order_ids_sorted thực sự đúng thứ tự. Không âm thầm sửa manifest sai thứ tự trước khi chấp nhận digest.

Quy tắc dedupe của bản ghi nguồn khác quy tắc manifest: cohort_rows cho phép hai hàng cùng source_order_id nếu created_at và payload canonical giống hệt; khác nội dung thì DUPLICATE_SOURCE_CONFLICT. Hoàn tiền trùng refund ID và toàn nội dung giống hệt cũng chỉ tính một lần; khác nội dung bị REFUND_ID_CONFLICT. Dòng hàng có ID trùng bị từ chối.

API CSV đang sử dụng còn hẹp hơn pure rules: source_order_id phải là lowercase hex 32 ký tự, không trùng trong tệp. Vì thế golden mã order-a/order-b là ví dụ hợp lệ của hàm pure manifest, không phải một tệp CSV có thể nạp nguyên trạng qua API. Không sửa fixture hoặc source ID để làm hai phạm vi trông giống nhau.

validate_manifest và các hàm pure không phải một JSON Schema validator tổng quát: có các kiểm tra keyset, identifier, kiểu số và canonical; một số kiểu container sai có thể sinh TypeError/KeyError thay vì cùng một ValueError. Runtime chuyển nhóm lỗi nguồn phù hợp sang lỗi nghiệp vụ tại wrapper. Không khẳng định mọi malformed JSON đều được phân loại chi tiết chỉ từ hàm này.

Căn cứ: [data_rules_v2.py:9](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:9), [:61](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:61), [:99](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:99), [sources.py:31](E:/zkp-ecommerce/apps/api/app/sources.py:31).

### 4.3. Tạo, lưu, kiểm tra và ký ngữ cảnh

Order Data xác định cohort tháng, tính business cohort digest, lấy tập actual_handover_ids từ nguồn mình và tạo handover manifest. Freeze lưu manifest cùng digest, U, doanh nghiệp, kỳ vào source.reconciliations_v2 với id chính là digest và state=FROZEN; không sửa credential cũ.

Logistics reconcile đọc bản đã chốt, kiểm tra lại digest/cohort và tính tập bàn giao thực tế từ cả hai nguồn. Hai danh sách phải bằng manifest theo từng ID, không chỉ bằng độ dài. Thành công chuyển state lưu thành RECONCILED. Response còn dùng cặp trường state="FROZEN", logistics_state="RECONCILED"; khi vẽ vòng đời phải phân biệt trường response này với state RECONCILED của bảng v2.

Khi cấp từng attestation v2, business_source dựng lại ngữ cảnh, yêu cầu bản đối soát tương ứng đã RECONCILED và gọi lại business_snapshot để kiểm tra nguồn. Mỗi Issuer đưa cùng cohort_digest và reconciliation_digest vào metadata của mình; mỗi envelope được ký bằng khóa Issuer theo schema. Không có chữ ký Ed25519 riêng trực tiếp trên tệp manifest: hai chữ ký envelope ràng buộc digest gián tiếp qua metadata đã ký và m.

Backend Verifier xác minh hai chữ ký, exact-match doanh nghiệp/U/kỳ/cutoff/cohort_digest/rules/reconciliation_digest giữa hai bản và request. Verifier không nhận danh sách mã đơn để tự đối soát lại nguồn; cơ sở tin cậy là hai Issuer đã thực hiện đúng nghiệp vụ trước ký.

Căn cứ: [runtime_v2.py:69](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:69), [:81](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:81), [:90](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:90), [:101](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:101), [issuance.py:121](E:/zkp-ecommerce/apps/api/app/issuance.py:121), [verification.py:126](E:/zkp-ecommerce/apps/api/app/verification.py:126).

Ba tầng bảo đảm phải được trình bày riêng:

- **Nghiệp vụ nguồn**: business_cohort_digest(Order Data) phải khớp manifest; actual_handover_ids(Order Data) và actual_handover_ids(Logistics) đều bằng order_ids_sorted.
- **Chữ ký/ngữ cảnh**: hai nguồn ký metadata chứa cùng digest; m liên kết metadata với cm; backend kiểm tra exact-match và trạng thái.
- **Circuit**: chứng minh H_o=H_l cùng các chỉ số trong commitment và các bất đẳng thức. Circuit không đọc manifest, không sort ID và không chứng minh SHA-256/JCS của tập đơn.

Nếu Order Data bàn giao {a,b}, Logistics bàn giao {a,c}, cả hai có H=2 nhưng reconcile_handover từ chối HANDOVER_SET_MISMATCH. Chỉ kiểm tra h_o===h trong circuit sẽ không đủ ngăn trường hợp này; phải giữ tầng nghiệp vụ và chữ ký. Quy tắc hiện tại không yêu cầu toàn cohort Logistics chứa mọi đơn chưa bàn giao của Order Data; nó yêu cầu đúng tập bàn giao liên quan. Căn cứ [data_rules_v2.py:136](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:136), [test_protocol_v2.py:58](E:/zkp-ecommerce/tests/test_protocol_v2.py:58).

### 4.4. Golden vector công khai

Fixture [handover-v2-golden.json](E:/zkp-ecommerce/fixtures/handover-v2-golden.json) có business_id="business-demo", subject_binding="123", period_start=100, period_end=200, cutoff_at=300, cohort_digest là 64 ký tự a, rules_id="ops-rules/v2", source_namespace="abc-orders" và order_ids_sorted=["order-a","order-b"]. Đây là giá trị fixture công khai, không phải binding hoặc opening thực tế của người dùng.

Với đầy đủ schema/khóa theo fixture và JCS_UTF8 đã lưu trong canonical_utf8, digest kỳ vọng là:

9f8178dfa0bbbdcb83936749f464f3652f5a53cbf8b04f01d3c39fc0f59ca260.

Ví dụ này minh họa encoding và domain; timestamp rút gọn của fixture không minh họa một tháng lịch có thể chọn trên UI. Không dùng nó làm chứng cứ phát hành thực tế. Việc tái tính thuần đã thực hiện trong đợt rà soát được ghi riêng ở tài liệu audit, không thay bằng kết quả thực nghiệm trong phần thiết kế.

## 5. Quy tắc tổng hợp dữ liệu

### 5.1. Tập đơn, kỳ và thời điểm đánh giá của khách hàng

Với cutoff là giây Unix, loyalty_window lấy thời gian địa phương Asia/Ho_Chi_Minh tại cutoff, lùi một năm lịch, giữ tháng/ngày/giờ; ngày vượt số ngày của tháng năm trước được chặn về ngày cuối tháng. end=cutoff, start là mốc lùi này. Vì vậy “12 tháng” ở đây không luôn bằng 365×86400 giây.

Đơn được chọn theo thời điểm tạo: start≤created_at<end, đúng chủ thể, không có test=true và schema nguồn commerce-source/v2. Mỗi mã gốc được tính một lần theo quy tắc trùng ở mục 4. Sự kiện được đánh giá với cutoff cố định: sự kiện đúng tại cutoff được tính; sau cutoff không làm thay đổi snapshot đã tính. Các event timestamp phải không trước created_at. T là số đơn trong tập này, gồm cả đơn chưa trả tiền/chưa hoàn tất; không lấy riêng N+C hoặc số đơn thanh toán làm mẫu số.

Adapter khách hàng đọc commerce.orders của ABC Shop, order_lines, order_events, payments/payment_events, refunds và fee_refunds_v2. origin TEST bị loại; đơn SEED lịch sử thiếu chứng từ v2 bị chặn SOURCE_VERSION_REQUIRED thay vì suy diễn từ trạng thái cũ. Adapter kiểm tra subtotal bằng tổng dòng hàng và tìm sự kiện PAID đúng toàn bộ order.total. Mốc COMPLETED, SHIPPED và CANCELLED được lấy từ sự kiện tương ứng; SHIPPED được dùng làm handover trong hợp đồng nguồn hiện tại.

Căn cứ: [data_rules.py:7](E:/zkp-ecommerce/apps/api/app/data_rules.py:7), [data_rules_v2.py:61](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:61), [:78](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:78), [runtime_v2.py:33](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:33).

Định nghĩa:

- C: số đơn có cancelled_at≤cutoff và chưa bàn giao, hoặc cancelled_at<handover_at. Đơn hủy trước bàn giao nhưng đồng thời có bằng chứng hoàn tất/thanh toán đáp ứng nhánh hoàn tất bị coi là xung đột nguồn.
- N: số đơn có completed_at và paid_at không sau cutoff, không xung đột hủy trước bàn giao, và giá trị hàng hóa còn lại sau hoàn tiền tại cutoff >0.
- S: tổng giá trị hàng hóa còn lại của các đơn được tính vào N; không cộng phí vận chuyển.
- T: toàn tập đơn được chọn, không loại đơn khỏi T chỉ vì hoàn tiền toàn bộ hoặc chưa hoàn tất.

Khi T=0, dữ liệu tổng hợp có thể cho bộ chỉ số bằng 0; circuit yêu cầu T≥1 nên không thể tạo proof thỏa policy. Đây là không đáp ứng điều kiện/mẫu số, không tự động là nguồn giả hoặc lỗi mật mã.

### 5.2. Giảm giá và hoàn tiền

Gọi g_j=unit_price_j×quantity_j, G=Σg_j và A là giảm giá đơn hàng, 0≤A≤G, G>0. Phân bổ giảm giá ban đầu a_j=floor(A×g_j/G). Phần VND còn lại được phân lần lượt theo phần dư A×g_j mod G lớn nhất, nếu bằng nhau ưu tiên ASCII line ID tăng dần. Giá trị hàng đã thu của dòng j là charged_j=g_j−a_j.

Hoàn tiền xác nhận phải chỉ rõ goods_by_line và shipping_vnd; tổng phân bổ phải bằng amount_vnd, không âm, không quá số đã thu ở từng dòng và phí vận chuyển. Pure rules chỉ tính CONFIRMED với confirmed_at≤cutoff; PENDING và bản xác nhận sau cutoff không giảm số liệu. Refund ID giống hệt chỉ tính một lần; cùng ID khác nội dung bị chặn.

Adapter DB hiện nhận refund số tiền hàng theo ledger, phân bổ theo phần giá trị từng dòng còn lại, cũng dùng largest remainder với tie-break line ID. Các refund được xử lý theo (at,id). Hoàn phí vận chuyển nằm ở ledger v2 riêng. Các bản này được dựng thành CONFIRMED; không có bằng chứng cho toàn bộ quy trình pending/refund approval qua UI.

Với mỗi đơn, remaining_goods=Σ(charged_j−confirmed_goods_refund_j). Hoàn một phần hàng hóa giảm S nhưng vẫn tính N nếu remaining_goods>0. Hoàn toàn bộ hàng hóa làm remaining_goods=0, đơn không đóng góp S/N nhưng vẫn thuộc T. Hoàn riêng phí vận chuyển không đổi remaining_goods và không trực tiếp đổi S/N. Nút/handler hoàn phí vẫn có thể làm xác nhận cũ SUPERSEDED theo quy tắc vô hiệu hóa bảo thủ.

Căn cứ: [data_rules_v2.py:20](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:20), [:37](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:37), [runtime_v2.py:25](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:25), [:45](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:45), [commerce.py:321](E:/zkp-ecommerce/apps/api/app/commerce.py:321), [:426](E:/zkp-ecommerce/apps/api/app/commerce.py:426).

Phân bổ tiền, chọn đơn, chứng từ thanh toán và xử lý trạng thái đều ở tầng adapter/quy tắc dữ liệu, không nằm trong circuit. Circuit chứng minh điều kiện trên bộ S/N/C/T đã được commitment và Issuer xác nhận.

### 5.3. Cohort tháng và bộ chỉ số doanh nghiệp

Kỳ doanh nghiệp là tháng lịch theo Asia/Ho_Chi_Minh, từ 00:00 ngày 1 đến 00:00 ngày 1 tháng kế tiếp. validate_period yêu cầu hai biên liên tiếp đúng tháng và thời điểm hiện tại không trước end+14×86400; cutoff chính là end+14 ngày. Đơn được đưa vào cohort theo created_at trong [start,end), không theo tháng giao hàng. Nguồn Order Data và Logistics được truy vấn theo issuer và business_id.

T là số đơn gốc trong cohort Order Data. C là số hủy trước bàn giao, không sau cutoff. H_o là số mã thực tế bàn giao của Order Data; H_l là số mã thực tế bàn giao của Logistics và phải bằng đúng tập manifest. D là số mã trong manifest có bàn giao≤delivered_at≤cutoff và không có hủy từ lúc bàn giao đến cutoff theo quy tắc hiện tại.

actual_handover_ids yêu cầu namespace khớp, handover_kind="ACTUAL", handover không trước created_at và không sau cutoff. PICKUP_REQUEST không được tính là bàn giao. Hủy trước bàn giao bị loại khỏi tập bàn giao; handover_at bằng cancelled_at bị từ chối vì thứ tự sự kiện không xác định. Các trạng thái sau cutoff không được tự đưa vào số liệu kỳ đã chốt.

Order Data phát hành (T,C,H_o); Logistics phát hành (H_l,D). Cả hai cùng ngữ cảnh đã đối soát. Tổng hợp còn kiểm tra 0≤D≤H≤T≤10^9 và C+H≤T trước phát hành; circuit kiểm tra lại quan hệ số học khi chứng minh. Ràng buộc min_total/min_shipped làm T=0/H=0 và mẫu quá nhỏ không thể thỏa policy, dù tỷ lệ tích chéo riêng có thể không phân biệt được mẫu số 0.

Căn cứ: [business.py:32](E:/zkp-ecommerce/apps/api/app/business.py:32), [data_rules.py:11](E:/zkp-ecommerce/apps/api/app/data_rules.py:11), [runtime_v2.py:60](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:60), [data_rules_v2.py:116](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:116), [:143](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:143).

### 5.4. Thay đổi nguồn sau khi chốt

Một snapshot đã cấp không tự sửa envelope hoặc chữ ký. Đổi binding làm SUPERSEDED các attestation cũ và CANCELLED đề nghị còn mở. Thao tác nguồn liên quan khách hàng làm SUPERSEDED xác nhận còn ACTIVE; import nguồn hoặc đồng bộ doanh nghiệp có thể REVOKED các xác nhận theo phạm vi holder/issuer/period của handler. Không tự cấp lại hàng loạt.

Đối soát v2 khi cấp lại được tính từ nguồn hiện tại. Nếu cohort hoặc tập bàn giao thay đổi thì digest yêu cầu thay đổi; nếu chỉ số giao thành công thay đổi mà tập bàn giao giữ nguyên, business_snapshot vẫn tính lại và phát hành snapshot mới từ dữ liệu hiện tại. Không khẳng định mọi thay đổi nguồn đều làm digest đổi, vì digest tập mã không băm toàn bộ event/refund/aggregate.

Nguồn có sự kiện tương lai bị loại bởi cutoff khi tính; việc ghi nguồn sau khi chốt vẫn có thể làm trạng thái xác nhận cũ mất hiệu lực theo handler. Verifier kiểm tra registry chứ không tự truy nguồn để sửa con số đã ký. Xem [issuance.py:17](E:/zkp-ecommerce/apps/api/app/issuance.py:17), [commerce.py:89](E:/zkp-ecommerce/apps/api/app/commerce.py:89), [sources.py:55](E:/zkp-ecommerce/apps/api/app/sources.py:55), [synchronization.py:41](E:/zkp-ecommerce/apps/api/app/synchronization.py:41), [runtime_v2.py:101](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:101).

## 6. Lưu trữ, vòng đời, khóa và mức tiết lộ

### 6.1. Nguồn → Holder → Verifier

PostgreSQL lưu tài khoản, hash mật khẩu, phiên/token hash và CSRF, U; dữ liệu giao dịch/sự kiện/refund; nguồn nhập và batch; manifest đối soát; đề nghị và snapshot JSON; registry public key/envelope/chữ ký/state; request/R/q, receipt/presentation, redemption, quote/case và audit. Không phải toàn bộ dữ liệu trong DB đều được mã hóa trường. Các chỉ số nguồn và snapshot nằm trong phạm vi backend/DB được tin cậy.

Gói chuyển giao riêng gồm envelope, signature và opening={các chỉ số,r}. Backend mã hóa JSON gói bằng AES-GCM-256 với IV ngẫu nhiên 12 byte, AAD="private-delivery/v1"; khóa giải mã lấy từ DELIVERY_KEY của môi trường máy chủ. Ciphertext nằm trong source.deliveries; người nhận đúng holder và delivery TTL 600 giây mới lấy được. TTL là điều kiện truy cập, không phải bằng chứng ciphertext tự được xóa sau 10 phút.

Khóa bí mật Ed25519 được lưu file PKCS8 PEM mã hóa, đọc từ KEY_DIRECTORY và giải mã bằng cấu hình máy chủ khi ký. Không có căn cứ nói người vận hành máy chủ không thể tiếp cận chỉ số/opening hoặc khóa giải mã. Quyền DB Verifier dùng engine riêng; script provisioning cấp quyền có giới hạn, nhưng không biến toàn bộ backend process thành một thực thể không thể truy cập nguồn. Xem [protocol.py:32](E:/zkp-ecommerce/apps/api/app/protocol.py:32), [:42](E:/zkp-ecommerce/apps/api/app/protocol.py:42), [issuance.py:131](E:/zkp-ecommerce/apps/api/app/issuance.py:131), [:136](E:/zkp-ecommerce/apps/api/app/issuance.py:136), [db.py:22](E:/zkp-ecommerce/apps/api/app/db.py:22), [provision-role.py:15](E:/zkp-ecommerce/scripts/provision-role.py:15).

Trong trình duyệt, vault={s,U,bundles}; bundles chứa envelope, signature và opening. Vault được mã hóa AES-GCM-256, AAD="zkcommerce-vault/v1", salt 16 byte, IV 12 byte. Khóa được dẫn xuất từ mật khẩu ví ít nhất 12 ký tự bằng PBKDF2-SHA256 **600000** vòng. IndexedDB zkcommerce-vault-v1/object store vaults lưu bản sealed theo user ID, gồm tham số KDF/salt/IV/ciphertext. Backup xuất bản sealed; mật khẩu/khóa dẫn xuất không được lưu trong bản backup. Mỗi origin có storage riêng; ví khách hàng và ví trong ABC Business không tự đồng bộ.

Vault mở nằm trong bộ nhớ React; Worker nhận dữ liệu phục vụ prove. Input và witness đầy đủ được tạo khi fullProve chạy trong bộ nhớ Worker; Worker bị terminate khi trả kết quả, lỗi hoặc timeout. Không có bước lưu toàn witness vào IndexedDB hoặc gửi witness tới Verifier. Không đồng nhất terminate với bảo đảm xóa vật lý mọi bản sao khỏi bộ nhớ trình duyệt.

sessionStorage giữ pending-public-presentation:<request_id> để retry, presentation:<request_id> chứa idempotency key; cửa hàng giữ wallet-handoff:<quote_id> với id/state/url và key đặt đơn theo quote. Đây là presentation công khai/metadata điều hướng, không phải vault plaintext. Xem [vault.ts:3](E:/zkp-ecommerce/apps/web/src/vault.ts:3), [crypto.ts:7](E:/zkp-ecommerce/apps/web/src/crypto.ts:7), [WalletPanel.tsx:19](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:19), [:24](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:24), [WalletLink.tsx:5](E:/zkp-ecommerce/apps/web/src/ecosystem/WalletLink.tsx:5).

Verifier nhận proof, public signals, envelope và chữ ký theo mục 2.3. Khi VERIFIED, backend lưu toàn bộ payload này trong verifier.results.presentation cùng payload_digest, idempotency_key và receipt; không chỉ lưu một boolean. API lịch sử/kết quả trả safe_result hoặc receipt giới hạn theo phạm vi. q/U/cm/m/digest/attestation_id/chữ ký và business_id có thể liên kết các lần sử dụng; proof mới không loại bỏ những định danh công khai được tái dùng.

URL chuyển ví có id và state ngẫu nhiên, callback chứa quote ID. Không có opening/s/proof trên URL theo builder, nhưng state là dữ liệu điều hướng cần bảo vệ, không được chép giá trị thực vào báo cáo. Proxy đặt Referrer-Policy=no-referrer; event log trong middleware chỉ ghi app, method, route template, status và duration_ms, không ghi request body/query. Audit nghiệp vụ lưu actor/org/action/target/time. Cấu hình này không đủ để kết luận mọi access log, console, lỗi thư viện hay traffic thực tế đều đã sạch; cần quan sát riêng ở chương thực nghiệm.

Căn cứ: [verification.py:178](E:/zkp-ecommerce/apps/api/app/verification.py:178), [:185](E:/zkp-ecommerce/apps/api/app/verification.py:185), [handoffs.py:28](E:/zkp-ecommerce/apps/api/app/handoffs.py:28), [main.py:60](E:/zkp-ecommerce/apps/api/app/main.py:60), [:71](E:/zkp-ecommerce/apps/api/app/main.py:71), [auth.py:30](E:/zkp-ecommerce/apps/api/app/auth.py:30).

### 6.2. Vòng đời và khóa

Đề nghị cấp trong source.issuances đi qua REQUESTED → ISSUED; thay binding hủy đề nghị còn mở thành CANCELLED. Không dựng thêm trạng thái từ chối phát hành được lưu nếu chưa có handler tương ứng.

Attestation registry lưu ACTIVE, SUPERSEDED hoặc REVOKED qua các đường cập nhật hiện có. EXPIRED được suy ra từ metadata.expires_at khi đọc, không cần một job chuyển tất cả hàng thành EXPIRED. KEY_COMPROMISED là trạng thái hiệu lực suy ra từ khóa; endpoint status ưu tiên KEY_COMPROMISED rồi EXPIRED rồi state lưu. Vì vậy một bản vừa revoked vừa quá hạn có thể hiển thị EXPIRED; không suy rằng DB state bị đổi. Thời hạn phát hành hiện là 7 ngày cho khách hàng, 30 ngày cho doanh nghiệp; delivery TTL 10 phút là thời hạn khác.

Khóa Ed25519 ACTIVE được chọn để ký nếu đúng issuer/schema và valid_from≤issued_at<valid_to. Khi xác minh, ACTIVE và RETIRED được nhận cho chữ ký lịch sử nếu issued_at nằm trong khoảng của khóa; COMPROMISED luôn bị chặn. Không dùng valid_to như hạn bắt buộc của thời điểm xác minh hiện tại. Quản trị thay state registry không sửa chữ ký đã phát hành.

Groth16 proving key (zkey) và verification key là artifact của circuit. Chúng không phải khóa danh tính tổ chức hoặc opening r. Bí mật s của Holder dùng liên kết U và B; r của Issuer dùng mở cm. Các loại này phải tách trong mô hình khóa và threat model. Bộ artifact hiện có ghi setup trên một máy phục vụ thực nghiệm; không gán thuộc tính ceremony độc lập hoặc an toàn production từ tên Groth16.

Căn cứ: [issuance.py:29](E:/zkp-ecommerce/apps/api/app/issuance.py:29), [:61](E:/zkp-ecommerce/apps/api/app/issuance.py:61), [:119](E:/zkp-ecommerce/apps/api/app/issuance.py:119), [verification.py:105](E:/zkp-ecommerce/apps/api/app/verification.py:105), [main.py:114](E:/zkp-ecommerce/apps/api/app/main.py:114), [manifest L](E:/zkp-ecommerce/artifacts/loyalty_combined_v2/manifest.json), [manifest B](E:/zkp-ecommerce/artifacts/business_reconciled_v2/manifest.json).

## 7. Thực thể và quan hệ để hoàn thiện ERD

ERD nên phân biệt mô hình khái niệm với schema vật lý. “Issuer”, “Holder”, “Credential”, “Snapshot” và “Acceptance” là vai trò/khái niệm; không mặc định mỗi tên có một bảng độc lập. Có identity.organizations, nhưng users.org là String không khai báo FK tới organizations. Credential và Attestation cùng registry.attestations; snapshot là JSON trong source.issuances; acceptance thành công được phản ánh bởi results cùng cập nhật quote/case, redemption và request, không có bảng acceptance riêng.

Các quan hệ sau có FK/unique rõ trong source schema. Trạng thái migration và constraint thực tế của DB đang chạy chưa đọc được trong đợt này.

| Nhóm | Bảng và quan hệ có căn cứ |
| --- | --- |
| Danh tính | identity.sessions.user_id → users.id; token_hash unique. source.bindings.user_id → users.id và là PK, nên mỗi user có tối đa một binding hiện tại. users.email unique. |
| Nguồn/phát hành | source.orders.batch_id → source.imports.id; unique(issuer_id,source_order_id). source.issuances.holder_id → users.id; attestation_id unique nhưng không khai báo FK tới registry.attestations. |
| Registry | registry.attestations.key_id → registry.keys.id. policies.id và circuit_versions.id là PK; issuer/schema/policy ID ở nhiều chỗ là chuỗi kiểm tra ở ứng dụng. |
| Sản phẩm/giỏ | categories.store_id → stores.id; products.store_id/category_id có FK. carts.user_id/store_id có FK và unique(user_id,store_id). cart_items có PK ghép(cart_id,product_id), hai FK và quantity 1..99. |
| Đơn/tài chính | commerce.orders.store_id/user_id có FK; quote_id unique nhưng không FK; unique(user_id,idempotency_key). order_lines.order_id/product_id và order_events.order_id có FK. payments.order_id, payment_events.payment_id có FK; source_event_id của payment_events unique. refunds.order_id có FK, unique(order_id,idempotency_key). |
| Yêu cầu/kết quả | requests.operation_id → operations.id, unique. results.request_id → requests.id; unique(request_id,idempotency_key). redemptions.request_id là PK/FK; operation_id FK và unique. |
| Checkout | verifier.checkout_quotes.operation_id và request_id có FK/unique. cart_id, holder_id, store_id là String không khai báo FK trong bảng này. Dòng hàng/địa chỉ/offer là snapshot JSON. |
| Hồ sơ | verifier.business_cases.request_id → requests.id; result_id → results.id. holder_id, business_id, partner_id là liên kết logic; profile là JSON chụp lúc gửi. |
| Đối soát v2 | source.reconciliations_v2.id là PK digest; manifest JSON và state. Không khai báo FK của business_id/subject_binding, cũng không unique riêng theo kỳ; digest khác có thể tạo bản khác. |
| Phần phụ | source.deliveries.holder_id/id, identity.handoffs holder/session/request/quote, commerce.fee_refunds_v2.order_id và audit.actor_id/target_id là liên kết logic. fee_refunds_v2 không khai báo unique(order_id,idempotency_key); handler thực hiện kiểm tra dưới khóa đơn. |

Các CheckConstraint tài chính chính: total=subtotal+shipping−discount; 0≤discount≤subtotal; refunded hàng hóa không quá subtotal−discount; giá và stock trong miền; payment received/refunded không âm và refunded≤received. Model protocol_version bổ sung bởi migration 0005 có CHECK IN(1,2). Các cột state/role đa số là String; không vẽ toàn bộ tập trạng thái thành PostgreSQL enum hay CHECK nếu schema không có.

source.cohorts là bảng lưu mô hình cohort v1 có unique(business_id,period_start,period_end,version). source.reconciliations_v2 là đường đối soát của v2, không phải đổi tên bảng v1. Hai loại tồn tại song song để giữ lịch sử.

Căn cứ: [db.py:7](E:/zkp-ecommerce/apps/api/app/db.py:7), [commerce_db.py:4](E:/zkp-ecommerce/apps/api/app/commerce_db.py:4), [ecosystem_db.py:3](E:/zkp-ecommerce/apps/api/app/ecosystem_db.py:3), [runtime_v2.py:12](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:12), [migration 0005:9](E:/zkp-ecommerce/apps/api/migrations/versions/0005_scenarios_v2.py:9), [commerce.py:426](E:/zkp-ecommerce/apps/api/app/commerce.py:426).

Khi vẽ Hình 2.5, nên dùng nét/ghi chú riêng cho FK vật lý và liên kết logic; có thể gom các bảng sản phẩm/thanh toán vào nhóm để giữ hình dễ đọc. Không vẽ users↔roles nhiều-nhiều hoặc một bảng witness vì chưa có cấu trúc đó trong source.

## 8. Use Case và sequence theo thao tác thực tế

### 8.1. Ba Use Case

**Hình 2.1 – tổng thể.** Actor ngoài ranh giới phần mềm là khách hàng; nhân viên ABC; đại diện doanh nghiệp ABC; nhân viên Order Data; nhân viên Logistics; nhân viên Lumi Home; nhân viên Business Partner; quản trị nền tảng. ABC có hai actor vai trò khác nhau dù cùng tên tổ chức. Các frontend là bộ phận hệ thống, không phải người tự nhập bí mật hay tự bấm nút.

Khách hàng mua hàng, quản lý địa chỉ/đơn, xin và nhận xác nhận, sao lưu/mở ví, xem/đồng ý/từ chối yêu cầu. Nhân viên ABC xử lý đơn/thanh toán/hoàn tiền, đồng bộ nguồn, duyệt cấp và thu hồi thuộc phạm vi. Đại diện ABC quản lý hồ sơ doanh nghiệp, chọn kỳ, xin/nhận hai attestation và gửi hồ sơ hợp tác, chấp thuận chứng minh. Order Data nhập/tiếp nhận nguồn, chốt danh sách và duyệt phát hành của mình; Logistics nhập nguồn riêng, đối soát và duyệt phát hành của mình. Business Partner tạo yêu cầu và ghi quyết định sau xác minh. Nhân viên Lumi xử lý cửa hàng/đơn/ưu đãi trong phạm vi, không là người bắt buộc thực hiện từng lần tạo request ưu đãi khách hàng. Admin quản lý tổ chức, tạo/bật tắt tài khoản, registry/key/policy/circuit và audit theo endpoint hiện có.

**Hình 2.2 – khách hàng.** Các Use Case chính: mua sắm ABC; yêu cầu xác nhận thành viên; duyệt cấp bởi nhân viên ABC; nhận vào ví; chọn ưu đãi và chuẩn bị checkout Lumi; mở Customer Wallet; xem dữ liệu chia sẻ; đồng ý chứng minh hoặc từ chối; kiểm tra kết quả và đặt hàng. Chữ ký, Poseidon, witness, Groth16 verify và cập nhật discount là bước nội bộ được include/mô tả trong đặc tả, không tạo actor “người dùng tự xác minh chữ ký”. Điều kiện có xác nhận còn hiệu lực là tiền điều kiện của chứng minh; không bắt mỗi checkout phải phát hành lại.

**Hình 2.3 – doanh nghiệp.** Đại diện ABC quản lý hồ sơ/chọn kỳ, xin hai xác nhận, nhận vào ví ABC Business, gửi hồ sơ và đồng ý/từ chối chứng minh theo request. Order Data chốt danh sách; Logistics đối soát; mỗi Issuer duyệt cấp. Business Partner xem hồ sơ, yêu cầu xác minh điều kiện và ghi quyết định nghiệp vụ riêng. Luồng phụ cho phép đối tác tạo hồ sơ đánh giá, nhưng luồng mô tả chính vẫn là doanh nghiệp gửi trước. “VERIFIED” là hậu điều kiện xác minh, không là Use Case “tự động phê duyệt hợp tác”.

Căn cứ UI: [ABC Business:6](E:/zkp-ecommerce/apps/abc-business/src/App.tsx:6), [Order Data:6](E:/zkp-ecommerce/apps/order-data-issuer/src/App.tsx:6), [Logistics:6](E:/zkp-ecommerce/apps/logistics-issuer/src/App.tsx:6), [BusinessSpace:17](E:/zkp-ecommerce/apps/web/src/product/BusinessSpace.tsx:17), [WalletPanel:55](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:55), [StoreCheckout:27](E:/zkp-ecommerce/apps/web/src/ecosystem/StoreCheckout.tsx:27). Không coi danh sách này là bằng chứng các hình đã được vẽ và nghiệm thu.

### 8.2. Sequence khách hàng: nguồn → cấp → Wallet → Lumi

Lifeline nên gồm khách hàng, ABC Shop, nhân viên ABC/ABC Business, Customer Wallet/Worker, Lumi Home, Backend (các module), Node crypto RPC và PostgreSQL. Có thể tách Issuance/Verification/Commerce thành các lifeline nội bộ, nhưng phải chú thích cùng modular monolith.

1. Giao dịch ABC và chứng từ thanh toán/hoàn tiền tạo nguồn hợp lệ. Đây là nghiệp vụ trước khi cấp, không phải chèn trực tiếp con số đủ điều kiện.
2. Khách mở Customer Wallet, tạo hoặc mở ví. Khi tạo mới, Worker tạo s/U và đăng ký binding; khi mở lại thì giải mã vault cục bộ.
3. Khách bấm “Yêu cầu xác nhận thành viên”. Backend tạo đề nghị protocol v2 trong trạng thái REQUESTED.
4. Nhân viên ABC mở khu vực “Cấp thành viên”, duyệt đề nghị. Backend đọc adapter DB tại cutoff, tính S/N/C/T và cohort digest, tạo r/m/cm, ký E, lưu snapshot/registry và gói chuyển giao mã hóa.
5. Khách bấm “Nhận vào ví”. Ví lấy gói theo holder/TTL, kiểm tra chữ ký và metadata, lưu vault mã hóa. Bước nhận xác nhận là giai đoạn riêng, có thể đã hoàn thành trước khi khách sang Lumi.
6. Tại /partner/checkout, khách chọn địa chỉ, phương thức và ưu đãi ABC; bấm “Xác minh để nhận ưu đãi”. Backend chụp quote và tự tạo operation/request DRAFT, không có bước nhân viên Lumi nhập request.
7. Khách bấm “Mở Customer Wallet ↗”. Backend tạo handoff id/state gắn quote, holder và phiên cửa hàng; popup hoặc cùng tab mở /handoff?id=...&state=....
8. Ví kiểm tra handoff, người dùng mở ví và bấm “Xem yêu cầu & dữ liệu chia sẻ →”. Claim request ràng buộc phiên Wallet, U và session_binding, chuyển OPEN và tính q.
9. Consent hiển thị Lumi Home, mục đích, ba ngưỡng, kỳ/hạn, dữ liệu chia sẻ và khả năng liên kết. Nếu “Từ chối chia sẻ”, request chuyển CANCELLED, không tạo proof/acceptance; khách có thể quay lại tạo checkout không ưu đãi.
10. Nếu “Đồng ý & xác minh”, ví tải status mới, chọn credential v2 còn ACTIVE và gửi input vào Worker. Worker kiểm tra policy/ngữ cảnh, artifact hash, tính witness và Groth16 proof cục bộ.
11. Ví POST presentation công khai và Idempotency-Key qua API cùng origin Wallet. audience trong R vẫn là Lumi Home /api/presentations; endpoint vận chuyển qua proxy Holder không có nghĩa audience được đổi thành Wallet.
12. Backend kiểm tra chủ thể/phiên/request, trust/chữ ký/status/context/signals, xác minh Groth16; sau đó khóa request/quote/key/attestation, kiểm tra lại và ghi receipt, redemption, request CONSUMED, quote VERIFIED cùng discount trong một transaction.
13. Wallet finish/postMessage chỉ báo điều hướng. Lumi kiểm tra origin/source/handoff và đọc lại quote/backend. Dữ liệu địa chỉ, dòng hàng và phương thức nằm trong quote; không lấy thành công từ callback làm bằng chứng.
14. Khách bấm “Đặt hàng”. Backend kiểm tra lại quote/hạn, cart revision/fingerprint, giá, tồn, offer và evidence_current trước khi ghi đơn; kết quả verify không tự tạo đơn hoặc xác nhận đã thu tiền.

Nhánh lỗi nên vẽ: nguồn thiếu chứng từ; hết delivery TTL; credential v1/hết hạn/thu hồi; từ chối consent; policy/request/phiên/audience không khớp; proof sai; giỏ/offer thay đổi; hết hạn challenge; mất phản hồi sau commit và gửi lại cùng key. Các nhánh không đủ điều kiện cục bộ không được vẽ thành acceptance REJECTED đã ghi DB nếu backend chưa nhận proof.

Căn cứ: [issuance.py:35](E:/zkp-ecommerce/apps/api/app/issuance.py:35), [:97](E:/zkp-ecommerce/apps/api/app/issuance.py:97), [commerce.py:204](E:/zkp-ecommerce/apps/api/app/commerce.py:204), [handoffs.py:19](E:/zkp-ecommerce/apps/api/app/handoffs.py:19), [WalletPanel.tsx:22](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:22), [verification.py:149](E:/zkp-ecommerce/apps/api/app/verification.py:149), [product_acceptance.py:8](E:/zkp-ecommerce/apps/api/app/product_acceptance.py:8), [commerce.py:236](E:/zkp-ecommerce/apps/api/app/commerce.py:236).

### 8.3. Sequence doanh nghiệp: hai nguồn → hồ sơ → quyết định

Lifeline gồm đại diện ABC/ABC Business + Worker, nhân viên Order Data, nhân viên Logistics, nhân viên Business Partner, Backend/Node crypto và PostgreSQL. Không thêm popup Customer Wallet vì luồng doanh nghiệp dùng WalletPanel ngay trong ABC Business.

1. Hai Issuer có nguồn đơn/sự kiện thuộc đúng business và tháng. Dữ liệu Logistics phải có sự kiện bàn giao thực, không lấy yêu cầu pickup làm bằng chứng.
2. Đại diện ABC có binding U, chọn kỳ đã đủ 14 ngày sau cuối tháng và gửi đề nghị xác nhận tới từng nguồn.
3. Order Data bấm “Chốt danh sách đơn”; backend tạo cohort digest, handover manifest/digest và bản FROZEN.
4. Logistics bấm “Đối soát danh sách đơn”; backend đối chiếu chính xác tập mã hai nguồn với manifest. Sai tập dù cùng số lượng thì dừng; đúng chuyển RECONCILED. Việc gửi đề nghị cấp và chốt có thể được thực hiện theo thứ tự thao tác khác nhau, nhưng approve v2 đòi đối soát hoàn tất.
5. Mỗi nhân viên Issuer duyệt đề nghị của mình. Backend tính lại snapshot, tạo hai r/m/cm và hai chữ ký đúng issuer/schema; lưu bản cấp và delivery riêng.
6. Đại diện ABC nhận hai gói vào ví trong ABC Business, kiểm tra chữ ký và chọn đủ hai bản cùng U/business/kỳ/cutoff/cohort/rules/reconciliation digest.
7. Đại diện ABC mở khu vực hồ sơ, bấm “+ Gửi hồ sơ đề nghị hợp tác”, nhập mục đích/chọn đối tác/kỳ rồi “Gửi hồ sơ theo kỳ đã chọn”. Backend lưu profile snapshot và case SUBMITTED, không gửi các count cho đối tác.
8. Business Partner chọn case, bấm “Yêu cầu xác minh điều kiện”. Backend tạo request gắn case/partner/holder/expected_period/expected_business_id, case REQUESTED.
9. Đại diện ABC mở case trong ABC Business, xem consent và chấp thuận hoặc từ chối. Claim ràng buộc phiên hiện tại và q. Worker kiểm tra hai attestation phù hợp rồi tạo proof business_reconciled_v2.
10. Backend kiểm tra hai chữ ký/digest/context và proof; transaction khóa và cập nhật request CONSUMED, receipt VERIFIED, case VERIFIED/result_id. Không ghi quyết định APPROVED tại bước này.
11. Business Partner đọc trạng thái case, chọn “Đồng ý hợp tác” hoặc “Chưa chấp thuận”, nhập lý do và bấm “Xác nhận quyết định nghiệp vụ”.
12. Handler khóa case, kiểm tra bên nhận và VERIFIED; evidence_current kiểm tra receipt, circuit/policy, key compromise và trạng thái/hạn attestation. Nếu còn dùng được thì lưu APPROVED/DECLINED và note/time. Cùng một quyết định/note đã lưu được trả lại khi gửi lại; khác nội dung bị CASE_ALREADY_DECIDED.

Nhánh thay thế gồm sai kỳ/cohort/rules/digest/subject, thiếu một attestation, cùng H nhưng khác tập, bản v1, hết hạn/thu hồi trước proof hoặc trước quyết định, request hết hạn/tái dùng, case đã thay đổi hoặc quyết định đã chốt. Không vẽ proof thành bằng chứng toàn bộ năng lực doanh nghiệp; nó chỉ xác nhận các điều kiện vận hành được yêu cầu.

Căn cứ: [runtime_v2.py:81](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:81), [business.py:124](E:/zkp-ecommerce/apps/api/app/business.py:124), [:150](E:/zkp-ecommerce/apps/api/app/business.py:150), [:164](E:/zkp-ecommerce/apps/api/app/business.py:164), [BusinessSpace.tsx:18](E:/zkp-ecommerce/apps/web/src/product/BusinessSpace.tsx:18), [commerce.py:115](E:/zkp-ecommerce/apps/api/app/commerce.py:115).

### 8.4. Challenge, replay, đồng thời và retry

R có request_id, nonce, verifier_id, audience, scenario, circuit_id, policy_id/version/parameters, expected_period, expected_business_id, operation_id, session_binding, created_at và expires_at. Request TTL là 300 giây. holder_id và U nằm trong request row/binding, không phải trường trực tiếp được thêm vào R. session_binding ban đầu null, được đặt thành SHA256(session_id) khi claim; q băm toàn bộ R sau claim. Request chỉ được claim trong app Holder đúng và bằng đúng tài khoản; OPEN đã claim chỉ dùng lại được trong đúng phiên.

Khi presentation mới được nộp, backend yêu cầu app/phiên hoạt động, request OPEN/chưa hết hạn, session_id/hash khớp, audience/verifier/operation đúng; policy enabled/version/params và circuit đúng; signed subject_binding khớp row đã claim. Metadata hai nguồn phải exact-match nhau và kỳ/doanh nghiệp của request. Circuit buộc q vào B và cùng s/U.

Không chỉ kiểm tra trước công việc CPU: sau Groth16 verify, backend mở transaction, khóa request, khóa ngữ cảnh quote/case, key và attestation, kiểm tra lại trước khi ghi. Unique redemption theo request và operation ngăn áp ưu đãi hai lần; request CONSUMED chặn proof dùng lại với key mới. Một nhánh thua khi nộp đồng thời có thể nhận CHECKOUT_CHANGED/CASE_CHANGED hoặc REQUEST_CONSUMED tùy thời điểm, không hứa duy nhất một reason code.

Idempotency có phạm vi (request_id,Idempotency-Key), kèm digest của toàn payload. Cùng key/payload đã có kết quả trả receipt cũ; cùng key khác payload là IDEMPOTENCY_CONFLICT. Kiểm tra receipt cũ diễn ra trước verify_context mới, nhưng người gọi vẫn phải được principal xác thực và sở hữu request. Vì vậy retry sau khi challenge hết hạn hoặc trạng thái nguồn thay đổi có thể vẫn trả kết quả lịch sử đã commit; đó không phải acceptance mới. Ví giữ nguyên public payload và key trong sessionStorage để không tạo proof ngẫu nhiên mới dưới cùng key sau mất phản hồi.

Sửa giỏ làm quotes READY/OPEN/VERIFIED chuyển STALE; đặt đơn còn so revision/fingerprint và giá/tồn. Hồ sơ case lưu profile snapshot khi gửi; sửa profile gốc không âm thầm sửa case đã gửi. Tạo request mới gắn lại case và xóa result liên quan; acceptance chỉ áp vào case REQUESTED và request_id khớp. Callback không thay đổi những kiểm tra này.

Khi ghi quyết định mới hoặc đặt đơn sau proof, evidence_current kiểm tra bằng chứng đã VERIFIED và trạng thái đang cho phép sử dụng. Nó không xác minh Groth16 lại, không buộc request đã CONSUMED trở lại OPEN và không đòi phiên/challenge cũ còn hạn. Không có cơ chế tự đảo quyết định hợp tác đã lưu khi có revoke về sau.

Căn cứ: [verification.py:48](E:/zkp-ecommerce/apps/api/app/verification.py:48), [:58](E:/zkp-ecommerce/apps/api/app/verification.py:58), [:82](E:/zkp-ecommerce/apps/api/app/verification.py:82), [:149](E:/zkp-ecommerce/apps/api/app/verification.py:149), [product_acceptance.py:8](E:/zkp-ecommerce/apps/api/app/product_acceptance.py:8), [commerce.py:168](E:/zkp-ecommerce/apps/api/app/commerce.py:168), [:115](E:/zkp-ecommerce/apps/api/app/commerce.py:115), [business.py:150](E:/zkp-ecommerce/apps/api/app/business.py:150).

## 9. Đoạn văn đề xuất để hoàn thiện chương

Các đoạn sau có thể dùng thay hoặc mở rộng các vị trí tương ứng; cần đưa bảng/công thức và hình vào đúng bố cục báo cáo. Không cần sửa mã để phù hợp với cách diễn đạt này.

### Cho mục 2.3.1 và 2.3.4

“Hệ thống triển khai tám ứng dụng giao diện tại các origin riêng, cùng truy cập Backend FastAPI theo kiến trúc modular monolith và PostgreSQL. Việc phân chia giao diện hỗ trợ kiểm soát phiên, vai trò và trải nghiệm; không tạo ra sự độc lập về hạ tầng giữa các tổ chức. Backend gọi công cụ mật mã phía máy chủ để tính commitment và xác minh Groth16, trong khi quá trình tạo witness và proof được thực hiện tại Worker trên trình duyệt của Holder.”

“Trong kịch bản khách hàng, checkout Lumi Home tự khởi tạo yêu cầu khi khách chọn ưu đãi, rồi chuyển khách sang Customer Wallet bằng một handoff gắn với giao dịch và phiên. Trong kịch bản doanh nghiệp, chức năng ví được tích hợp trong ABC Business; đại diện doanh nghiệp xử lý yêu cầu từ hồ sơ ngay tại ứng dụng này. Callback hoặc thông điệp từ cửa sổ ví chỉ hỗ trợ điều hướng. Ứng dụng đọc lại trạng thái tại backend để xác định ưu đãi hoặc hồ sơ đã được cập nhật.”

### Cho mục 2.4.1–2.4.2

“Credential khách hàng và Attestation doanh nghiệp sử dụng cùng cấu trúc envelope có phiên bản, gồm metadata, phần tử trường biểu diễn metadata và commitment. Mỗi nguồn ký envelope bằng Ed25519. Backend kiểm tra chữ ký ngoài circuit, đồng thời đối chiếu public commitment với envelope đã ký. Circuit chứng minh rằng Holder biết các giá trị riêng và randomness mở đúng commitment, có cùng subject binding và thỏa các điều kiện được yêu cầu.”

“Với m_i=HF(metadata/v1,M_i), commitment được tính theo các công thức cm_L, cm_M và cm_G đã đặc tả. Hàm Poseidon sử dụng miền riêng cho từng loại xác nhận và thứ tự tham số cố định. Các thông tin kỳ, quy tắc, nguồn và digest được ràng buộc gián tiếp qua m_i; không được xem là các đầu vào Poseidon bổ sung ngoài công thức. Bí mật s do Holder tạo dùng để liên kết U và request binding B; randomness r do Issuer tạo và chuyển riêng trong gói mở commitment.”

### Cho mục 2.4.3–2.4.4

“Yêu cầu xác minh chứa challenge, bên nhận, chính sách và ngữ cảnh thao tác. Khi Holder nhận xử lý, backend ràng buộc yêu cầu với phiên và subject binding, sau đó tính q từ biểu diễn chuẩn của yêu cầu. Circuit xuất B=Poseidon(D_presentation,s,q) để liên kết proof với yêu cầu; B không phải một bit kết quả. Backend đối chiếu các public signals còn lại với dữ liệu mong đợi và xác minh Groth16 trên toàn bộ vector, rồi kiểm tra lại trạng thái dưới khóa trước acceptance.”

### Cho mục 2.5.1

“Bộ S,N,C,T được tính từ các đơn của cùng khách hàng có thời điểm tạo trong cửa sổ một năm lịch lùi từ cutoff theo múi giờ Asia/Ho_Chi_Minh. T bao gồm toàn tập đơn hợp lệ được chọn. S chỉ cộng giá trị hàng hóa đã thanh toán của đơn hoàn tất, sau phân bổ giảm giá và trừ hoàn tiền hàng hóa đã xác nhận tại cutoff; N chỉ đếm các đơn còn giá trị hàng hóa dương. Hoàn phí vận chuyển không làm tăng hoặc giảm S. C biểu diễn hủy trước bàn giao. Circuit yêu cầu S≥5.000.000, N≥10, T≥1, N+C≤T và 10000C≤500T; việc xác định đơn và chứng từ vẫn thuộc trách nhiệm nguồn phát hành.”

### Cho mục 2.5.2

“Hai nguồn thống nhất ngữ cảnh doanh nghiệp, subject binding, tháng thống kê, cutoff, quy tắc và digest. Handover manifest được chuẩn hóa theo schema và JCS, từ chối mã trùng và chứa danh sách mã bàn giao tăng dần. Backend đối soát danh sách thực tế của cả hai nguồn theo từng mã; cùng số lượng chưa đủ để đạt đối soát. Mỗi nguồn ký metadata chứa digest đối soát và commitment của bộ chỉ số mình xác nhận. Circuit chỉ chứng minh hai count bàn giao bằng nhau và các quan hệ số học, không trực tiếp chứng minh tính bằng nhau của hai tập mã.”

“Sau khi proof được chấp nhận, hồ sơ chuyển VERIFIED. Business Partner vẫn thực hiện quyết định hợp tác riêng. Khi ghi quyết định mới, hệ thống kiểm tra lại bằng chứng và trạng thái cho phép sử dụng; kết quả xác minh không tự trở thành phê duyệt và không có nghĩa quyết định đã lưu sẽ tự đảo khi có thay đổi trạng thái về sau.”

### Cho mục 2.3.3 và 2.6.4

“Ví lưu bí mật Holder và gói opening trong vault được mã hóa trên trình duyệt; witness đầy đủ chỉ được tạo trong bộ nhớ khi chứng minh. Issuer lưu dữ liệu nguồn/snapshot và gói chuyển giao riêng được mã hóa theo cơ chế của backend. Verifier không nhận opening hoặc chỉ số riêng trong presentation, nhưng nhận các định danh, commitment, hash metadata, chữ ký, public signals và proof. Presentation công khai được lưu cùng kết quả xác minh, nên việc chứng minh không đồng nghĩa xóa mọi dấu vết hoặc loại bỏ khả năng liên kết.”

### Cho mục 2.6.2–2.6.3 và 2.7

“Khóa RETIRED vẫn có thể xác minh chữ ký lịch sử được phát hành trong thời hạn của khóa; khóa COMPROMISED bị loại khỏi quá trình chấp nhận. Hết hạn xác nhận được suy ra từ thời gian, khác với các trạng thái ACTIVE, REVOKED hoặc SUPERSEDED lưu trong registry. Groth16 proving/verification artifacts, khóa ký Ed25519, bí mật Holder và randomness mở commitment có vai trò riêng.”

“Acceptance được ghi trong giao dịch có khóa và các ràng buộc chống sử dụng hai lần. Idempotency trả lại receipt của cùng request/key/payload đã xử lý, không tạo acceptance mới và không biểu diễn một lần đánh giá hiệu lực mới. Kết luận thiết kế của chương chỉ nằm trong mô hình tin cậy nguồn, thiết bị Holder và hạ tầng dùng chung đã xác định; mức đáp ứng thực tế và dữ liệu trao đổi cần được chứng minh riêng trong phần thực nghiệm.”

## 10. Phạm vi sử dụng tài liệu

Tài liệu này đủ căn cứ để điền các đặc tả còn khái quát và chuẩn bị bảy hình của Chương 2. Các phần cần kiểm chứng runtime, Network/UI, ceremony và giới hạn phân loại lỗi được giữ nguyên trạng thái bằng chứng trong tài liệu audit. Không chuyển các nhận định dựa trên source thành kết quả chạy thực nghiệm, không chèn mật khẩu/tài khoản thực tế hoặc opening vào báo cáo.

