# Đối chiếu lại giao thức và Chương 2 ngày 10 tháng 11 năm 2026

## Phạm vi và cách đọc bằng chứng

Đối chiếu bản `D:\New folder\chuong-2-hoan-chinh.docx`, SHA-256 `d834210bbf09646ed20158f413787bc80a02b4848a404b488b61a22f6d937702`, với working tree tại `E:\zkp-ecommerce`. Thời gian theo Asia/Saigon. Bản Word có 272 đoạn OOXML; số P trong tài liệu này là thứ tự đoạn đã trích xuất, **không phải số trang**. Công thức Word được đọc cả các nút OMML. Tệp Word gốc không bị sửa.

Đã đọc lại `chapter-2-source-audit.md`, `chapter-2-technical-supplement.md`, README, tài liệu giao thức, quy tắc dữ liệu, hướng dẫn thực nghiệm v2 và mã trực tiếp. Các kết quả cũ chỉ là tài liệu tham khảo. Repository chưa có commit hợp lệ (`HEAD` chưa tồn tại); toàn bộ mã hiện chưa được Git theo dõi. Không tìm thấy AGENTS.md áp dụng tại E:\ hoặc trong repository. Không commit, push, seed vào DB gốc, đổi policy, khóa hay trusted setup.

Ký hiệu bằng chứng:

- **SRC**: đọc trực tiếp mã nguồn; không tự suy thành đã chạy.
- **CRYPTO/API**: phép thử đã thực thi trong lần rà soát này.
- **UI**: thao tác trên giao diện trình duyệt, có assertion và ảnh của lượt mới.
- **CHƯA**: chưa có kiểm chứng tương ứng. Phân bố và kết quả cụ thể ở [báo cáo thực nghiệm](scenario-retest-report.md).

**Kết luận đối chiếu:** các công thức (2.3)–(2.6), (2.8)–(2.9), thứ tự vector (2.11)/(2.17) và điều kiện số học trong bản Word mới khớp hai circuit v2. O trong báo cáo chính là M/marketplace trong code. Công thức chữ ký và các hàm băm trong Word là đặc tả khái quát đúng; cần bổ sung biểu diễn byte, domain và miền số dưới đây để tái hiện đầy đủ.

## 1. Phiên bản thực sự được chọn

Đọc runtime trước kiểm thử: DB `zkp_ecommerce_new`, PostgreSQL tại `127.0.0.1:15440`, migration `0005`, `registry.protocol_activation` có `scenarios-v2.enabled=true`. Các origin sản phẩm dùng v2; `legacy` có đường chọn v1 riêng, không lấy kết quả v1 để kết luận v2. Registry pin manifest của `loyalty_combined_v2` và `business_reconciled_v2`, trạng thái ACTIVE. Chi tiết cấu hình và hash: [runtime.json](../.local/recheck-20261110/runtime.json).

`official_v2()` yêu cầu app khác legacy và activation bật; `policy_alias()` đổi gold/platinum thành `loyalty-combined-5m-10-5-v2`, operations-95-3 thành `operations-reconciled-95-3-v2`. Bộ ngưỡng cố định tương ứng `(5000000,10,500)` và `(9500,300,100,100)`. Backend còn đối chiếu policy DB enabled/version/parameters; sự tồn tại của artifact không tự kích hoạt giao thức. Căn cứ: [runtime_v2.py:16](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:16), [verification.py:82](E:/zkp-ecommerce/apps/api/app/verification.py:82), [circuit_registry.py:6](E:/zkp-ecommerce/apps/api/app/circuit_registry.py:6).

Đã GET manifest, WASM, zkey và verification key qua **cả Customer Wallet và ABC Business**, 16/16 bản trả HTTP 200 và trùng byte với bộ local. Tám frontend và tám đường `/api/health` đều trả 200 lúc kiểm tra ban đầu. Điều này xác nhận cấu hình/phục vụ artifact, chưa tự chứng minh giao dịch thành công.

## 2. Công thức chính xác và ánh xạ ký hiệu

Trong mọi công thức, Poseidon nhận các phần tử của trường vô hướng BN254:

```text
P = 21888242871839275222246405745257275088548364400416034343698204186575808495617
HF(label, x) = OS2IP_BE(SHA256(UTF8(label) || 0x00 || JCS_UTF8(x))) mod P
HM(M) = HF("metadata/v1", M)
HR(R) = HF("verification-request/v1", R)
δ(name) = HF("domain/v1", name)

U    = Poseidon_2(δ("holder/v1"), s)
cm_L = Poseidon_8(δ("loyalty/v2"), U, S, N, C, T, r_L, m_L)
cm_O = Poseidon_7(δ("marketplace/v2"), U, T, C, H_o, r_O, m_O)
cm_G = Poseidon_6(δ("logistics/v2"), U, H_l, D, r_G, m_G)
m_i  = HF("metadata/v1", M_i)
q    = HF("verification-request/v1", R_after_claim)
B    = Poseidon_3(δ("presentation/v1"), s, q)
```

JCS tuần tự hóa object với thứ tự khóa chuẩn, UTF-8; Python dùng `rfc8785`, Node/browser dùng `canonicalize`. Domain name là **giá trị JSON string**, nên có dấu ngoặc kép trong phần JCS; không thay bằng chuỗi UTF-8 thô. Hash SHA-256 được đọc big-endian rồi lấy modulo P. Phần tử trường qua API được mã hóa chuỗi thập phân không dấu, không số 0 dẫn đầu (trừ chính `"0"`), nhỏ hơn P. Timestamp/threshold trong metadata/request là JSON integer; không đổi thành string tùy ý. Không chuẩn hóa Unicode, trim hoặc lowercase mã đơn; regex nguồn chỉ chấp nhận tập ASCII định nghĩa trước.

| Báo cáo | Tên code | Nghĩa và nơi xác lập |
| --- | --- | --- |
| s | `vault.s`, input `s` | Bí mật Holder, browser sinh bằng rejection sampling từ CSPRNG, 0<s<P |
| U | `vault.U`, `subject_binding`, `bindings.U` | Ràng buộc Holder với s; đăng ký với backend |
| S | `spending` | Tiền hàng hoàn tất, đã thu, sau giảm giá/hoàn hàng; VND nguyên |
| N | `completed` | Số đơn hoàn tất, đã thu, còn giá trị hàng hóa dương |
| C (khách hàng) | `cancelled` | Đơn hủy trước bàn giao trong tập được chọn |
| T (khách hàng) | `total` | Toàn tập đơn hợp lệ, kể cả chưa thanh toán/chưa hoàn tất |
| T,C (doanh nghiệp) | `t,c` | Tổng đơn và hủy trước bàn giao do Order Data xác nhận |
| H_o | `h_o` | Count bàn giao phía Order Data |
| H_l,H | `h` | Count bàn giao phía Logistics; circuit buộc h_o=h |
| D | `d` | Giao thành công trên tập bàn giao đã đối soát |
| cm_L,cm_O,cm_G | `C_L,C_M,C_G`; envelope `commitment` | Public commitments; O↔M là ánh xạ nguồn, không phải khác giao thức |
| r_L,r_O,r_G | `r_L,r_M,r_G`; opening `r` | Randomness riêng từng bản, Issuer sinh 1..P−1 |
| m_L,m_O,m_G | `m_L,m_M,m_G`; `metadata_field` | Hash vào trường của metadata từng bản |
| S_min,N_min | `minimum_spending`, `minimum_completed_orders` | 5000000 VND, 10 đơn |
| γ_max khách hàng | `maximum_cancellation_bps` | 500 bps, tức 5% |
| β_min,γ_max doanh nghiệp | `delivery_min_bps`, `cancel_max_bps` | 9500 bps và 300 bps |
| T_min,H_min | `min_total`, `min_shipped` | 100 và 100 |
| q,B | `q`, output `B` | Hash request đã claim và ràng buộc s với request |

Căn cứ công thức: [loyalty circuit:22](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:22), [business circuit:23](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:23), [protocol.mjs:4](E:/zkp-ecommerce/packages/crypto-node/protocol.mjs:4), [protocol-v2.mjs:2](E:/zkp-ecommerce/packages/crypto-node/protocol-v2.mjs:2), [protocol.py:15](E:/zkp-ecommerce/apps/api/app/protocol.py:15), [crypto.ts:3](E:/zkp-ecommerce/apps/web/src/crypto.ts:3), [issuance.py:118](E:/zkp-ecommerce/apps/api/app/issuance.py:118).

| Domain | Hằng số trường |
| --- | --- |
| holder/v1 | 11627949466978627379843391904334152903483083605353593162873528883431645630991 |
| loyalty/v2 | 10094573693609204306578739385123702739503544442767741506848819494765134727778 |
| marketplace/v2 | 1093764393297479697565373918340370942891554571409821208322305412202099745798 |
| logistics/v2 | 16043676687994664768532106020611553681513884974220417074834629514941311593030 |
| presentation/v1 | 15090850933540991670196576984629291088262271543680568294656846041847614363564 |

Hằng số trong `domains.circom`, `domains_v2.circom`, Node, Worker và manifest thống nhất. Chữ v1 trong holder/presentation/metadata/request domain vẫn có chủ đích ở giao thức v2, không tự đổi thành `/v2`.

### Ai sinh, biết và lưu

| Giá trị | Bên sinh/tính | Bên biết và lưu |
| --- | --- | --- |
| s | Worker Holder | Holder vault AES-GCM trong IndexedDB; plaintext trong RAM khi mở/tạo proof. Không thuộc API đăng ký hay presentation |
| U | Worker từ s | Holder, binding registry, Issuer metadata, Verifier presentation/record; có khả năng liên kết |
| S,N,C,T; T,C,H_o; H_l,D | Adapter nguồn của Issuer | Issuer/source/snapshot; Holder nhận opening và lưu vault. Không có trong presentation |
| r_i | Backend dưới quyền Issuer | Issuer khi phát hành; bundle chuyển giao mã hóa AES-GCM ở backend và vault Holder. Không phải bí mật chỉ riêng Holder |
| M_i,m_i,cm_i,signature | Issuer | Registry, Holder, Verifier; presentation công khai được lưu trong bảng results |
| R,q | Backend Verifier/claim | Request row, Holder và bên được phép đọc yêu cầu; nonce không phải mật khẩu |
| B,proof,public signals | Worker Holder | Gửi tới backend và lưu cùng presentation; B là phần tử trường, không phải bit |
| Chính sách/ngưỡng | Registry/allowlist | Public; ví kiểm allowlist, backend kiểm cả allowlist và DB |

Snapshot lưu chỉ số riêng trong `source.issuances.snapshot`; private delivery chứa opening được mã hóa, có TTL nhận 600 giây. Credential khách hàng có hạn 7 ngày, doanh nghiệp 30 ngày tính từ phát hành. Ví PBKDF2-SHA256 600000 vòng, AES-GCM-256, AAD `zkcommerce-vault/v1`. Không đồng nhất mã hóa vault với bảo vệ chống trình duyệt đã bị xâm nhập. Căn cứ: [issuance.py:120](E:/zkp-ecommerce/apps/api/app/issuance.py:120), [protocol.py:42](E:/zkp-ecommerce/apps/api/app/protocol.py:42), [vault.ts:3](E:/zkp-ecommerce/apps/web/src/vault.ts:3), [db.py:15](E:/zkp-ecommerce/apps/api/app/db.py:15).

## 3. Ed25519 ký byte nào

```text
E_i = {
  "format": "zk-attestation/v2",
  "metadata": M_i,
  "metadata_field": decimal_string(m_i),
  "commitment": decimal_string(cm_i)
}
message_i = UTF8("ZK-ATTESTATION-V2\n") || JCS_UTF8(E_i)
σ_i = Ed25519.Sign(sk_i, message_i)
```

Tiền tố kết thúc bằng LF `0x0a`; khác byte NUL `0x00` dùng cho các hash phân biệt miền. Signature vận chuyển base64url không padding; schema yêu cầu 86 ký tự. Ký **toàn envelope**, không chỉ ký cm hoặc digest metadata. Công thức (2.7) của Word đúng nếu Encode được định nghĩa như trên.

Metadata v2 có chính xác 16 trường: `attestation_id, issuer_id, key_id, schema_id, subject_binding, business_id, period_start, period_end, cutoff_at, rules_id, cohort_digest, issued_at, expires_at, status_registry_id, status_entry_id, reconciliation_digest`. Không có holder_id dạng tài khoản trong metadata. Backend yêu cầu đúng tập khóa, không nhận field thừa. Loyalty dùng business_id/reconciliation_digest=null; business dùng cùng business_id và reconciliation digest. Mỗi nguồn có issuer/key/schema/attestation ID và m riêng.

Ví khi nhận kiểm chữ ký, hash metadata, U, nguồn/schema/key và thời gian; trạng thái thu hồi được tải và lọc khi dùng, backend kiểm lại. Ed25519 nằm ngoài circuit. ACTIVE/RETIRED có thể xác minh chữ ký lịch sử trong khoảng hiệu lực khóa; COMPROMISED bị từ chối. Không được suy từ chữ ký đúng rằng nguồn dữ liệu đúng ngoài đời. Căn cứ: [protocol.py:29](E:/zkp-ecommerce/apps/api/app/protocol.py:29), [WalletPanel.tsx:21](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:21), [verification.py:16](E:/zkp-ecommerce/apps/api/app/verification.py:16), [verification.py:99](E:/zkp-ecommerce/apps/api/app/verification.py:99), [schemas.py:31](E:/zkp-ecommerce/apps/api/app/schemas.py:31).

## 4. Thứ tự public signals đã kiểm chứng

Đánh số vị trí từ 0 theo JSON; `.sym` dùng witness index từ 1 (index 0 là hằng 1).

| Index | Loyalty: báo cáo → code | Business: báo cáo → code |
| --- | --- | --- |
| 0 | B → B | B → B |
| 1 | U → U | U → U |
| 2 | cm_L → C_L | cm_O → C_M |
| 3 | m_L → m_L | cm_G → C_G |
| 4 | S_min → minimum_spending | m_O → m_M |
| 5 | N_min → minimum_completed_orders | m_G → m_G |
| 6 | γ_max → maximum_cancellation_bps | β_min → delivery_min_bps |
| 7 | q → q | γ_max → cancel_max_bps |
| 8 | — | T_min → min_total |
| 9 | — | H_min → min_shipped |
| 10 | — | q → q |

Các lớp đã đối chiếu đồng thời:

- Circuit khai báo B output và public input theo đúng thứ tự: [loyalty:26](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:26), [business:28](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:28).
- `.sym` thực tế: witness 1..8 và 1..11 tương ứng chính xác bảng trên.
- Verification key có `nPublic=8, IC.length=9` và `nPublic=11, IC.length=12`. VK không lưu tên tín hiệu, nên riêng nPublic không chứng minh thứ tự; phải ghép `.sym`/R1CS/source.
- Worker dùng publicSignals do `groth16.fullProve` trả về, không tự reorder: [proof.worker.ts:24](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:24), [:32](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:32).
- Backend dựng `expected` rồi so **toàn bộ slice `[1:]`** bằng exact equality, qua đó buộc cả độ dài và từng vị trí. B không được tính lại ngoài circuit vì backend không biết s. [verification.py:134](E:/zkp-ecommerce/apps/api/app/verification.py:134).
- Node RPC đưa **toàn bộ** `body.public_signals`, gồm B, vào `groth16.verify`; sửa B bị INVALID_PROOF, sửa những vị trí còn lại bị PUBLIC_SIGNALS_MISMATCH trước pairing. [verification.py:162](E:/zkp-ecommerce/apps/api/app/verification.py:162), [rpc.mjs:10](E:/zkp-ecommerce/packages/crypto-node/rpc.mjs:10).
- Kiểm thử mật mã mới tạo proof thật 3 lần/circuit, xác minh đúng và làm sai từng signal (8+11 vị trí). Không suy ra kết quả từ khai báo manifest.

## 5. Kiểm tra trong và ngoài circuit

### Khách hàng

Circuit buộc U, cm_L và B đúng; s,r_L khác 0; `S≥S_min`, `N≥N_min`, `T≥1`, `N+C≤T`, `10000C≤maximum_cancellation_bps*T`.

S và S_min thuộc [0,10^14], được bit-decompose 48 bit. N,C,T,N_min thuộc [0,10^9], bit-decompose 32 bit. Bps thuộc [0,10000], 14 bit. Hai tích tỷ lệ bị ràng buộc Num2Bits(48); theo giới hạn đầu vào chúng không vượt 10^13. Tổng N+C tối đa 2×10^9, nằm an toàn trong so sánh LE(48). Các giới hạn này nhỏ hơn P rất nhiều nên không có wrap-around được dùng để vượt các phép so sánh này.

Circuit **không** cộng các đơn hàng, không đọc chứng từ, không chứng minh S là tổng tiền thật hoặc S/N nhất quán ở cấp từng đơn. Ngoài quan hệ N+C≤T, không có công thức trong circuit buộc tiền theo từng đơn. Các liên hệ đó do nguồn tính và ký. Căn cứ: [loyalty:9](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:9), [data_rules_v2.py:78](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:78), [runtime_v2.py:33](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:33).

### Doanh nghiệp

Circuit buộc H_o=H_l; U, hai cm và B đúng; s,r_M,r_G khác 0; D≤H≤T, C≤T, C+H≤T, T≥1,H≥1, T≥T_min,H≥H_min; `10000D≥delivery_min_bps*H`; `10000C≤cancel_max_bps*T`. Dấu ≥/≤ là bao gồm biên.

T,C,H,D,H_o và hai minima nằm [0,10^9] qua Bounded(32,...). Bps nằm [0,10000] qua Bounded(14,...). Tổng C+H≤2×10^9; LE(34) đủ miền. Bốn tích có Num2Bits(48), thực tế ≤10^13. Căn cứ: [business:10](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:10).

`Bounded` kết hợp Num2Bits và LessEqThan; `LE` buộc comparator.out=1. LessThan dùng Num2Bits(n+1) trên a+2^n−b; LessEqThan chuyển sang b+1. Các toán hạng tại chỗ gọi đều có miền cần thiết, không chỉ dựa vào bit-width của comparator. Căn cứ: [checks.circom:5](E:/zkp-ecommerce/circuits/lib/checks.circom:5), [comparators.circom:89](E:/zkp-ecommerce/node_modules/circomlib/circuits/comparators.circom:89), [bitify.circom:25](E:/zkp-ecommerce/node_modules/circomlib/circuits/bitify.circom:25).

### Phần ngoài circuit

- Quyền tài khoản/phiên, nguồn đáng tin, chữ ký, registry status, thời gian, policy và nghiệp vụ đều do backend/ví kiểm. Metadata/request được băm **ngoài circuit**. Circuit nhận m,q, không parse JSON; backend buộc chúng về nội dung thực.
- Tập mã đơn, namespace và digest được đối soát tại nguồn. `cohort_digest` băm toàn tập đơn trong kỳ; `reconciliation_digest` băm manifest bàn giao có domain `handover-reconciliation/v2\0`; `source_digest` là vết snapshot nội bộ. Không tráo ba giá trị.
- Mã đơn hợp lệ, không trùng, sắp xếp tăng dần; cùng count nhưng khác một mã bị HANDOVER_SET_MISMATCH. Groth16 chỉ buộc hai count H_o=H_l, không chứng minh bằng nhau của tập mã. [data_rules_v2.py:99](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:99), [:136](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:136), [runtime_v2.py:81](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:81).

## 6. Request, chủ thể, bên nhận, giao dịch và thời hạn

R có `request_id,nonce,verifier_id,audience,scenario,circuit_id,policy_id,policy_version,policy_parameters,expected_period,expected_business_id,operation_id,session_binding,created_at,expires_at`. TTL request 300 giây. Lúc tạo là DRAFT, session_binding=null. Claim đúng app/holder chuyển OPEN, lưu session_id và U vào row, đặt session_binding=SHA256(session_id), rồi mới tính q trên R đã sửa. holder_id/U không phải hai trường trực tiếp thêm vào R; chúng được liên kết qua row, binding và signed metadata. [verification.py:48](E:/zkp-ecommerce/apps/api/app/verification.py:48), [:58](E:/zkp-ecommerce/apps/api/app/verification.py:58).

Backend kiểm audience exact theo app Verifier, operation/verifier theo row; kỳ/doanh nghiệp theo request; session còn hiệu lực và đúng hash; policy allowlist + DB; metadata subject_binding bằng row đã claim; q tính lại bằng q đã lưu; public signals bằng vector mong đợi. Mọi signal đi vào Groth16. Dù circuit có thể chứng minh một ngưỡng khác, backend không chấp nhận vector khác chính sách đã yêu cầu.

Sau pairing, transaction khóa request, quote/case, keys và attestations, kiểm lại rồi mới ghi receipt/presentation, redemption và trạng thái. Callback/postMessage của ví chỉ điều hướng; Lumi Home đọc quote/backend. `VERIFIED` không tự tạo đơn hay thu tiền. Trước đặt hàng còn kiểm cart revision/fingerprint, giá/tồn, offer và `evidence_current`; trước quyết định hợp tác mới cũng kiểm evidence_current. Không chạy lại Groth16 ở bước quyết định. [verification.py:167](E:/zkp-ecommerce/apps/api/app/verification.py:167), [product_acceptance.py:8](E:/zkp-ecommerce/apps/api/app/product_acceptance.py:8), [commerce.py:115](E:/zkp-ecommerce/apps/api/app/commerce.py:115), [:236](E:/zkp-ecommerce/apps/api/app/commerce.py:236), [business.py:164](E:/zkp-ecommerce/apps/api/app/business.py:164), [WalletLink.tsx:12](E:/zkp-ecommerce/apps/web/src/ecosystem/WalletLink.tsx:12).

Idempotency theo `(request_id,key)` và digest toàn payload. Retry cùng key/payload trả receipt lịch sử sau xác thực/sở hữu request; không phải acceptance mới và không kiểm lại toàn bộ hiệu lực hiện tại. Key mới trên request CONSUMED bị chặn. Hai nộp đồng thời chỉ một acceptance được ghi; mã từ chối có thể khác tùy thời điểm lock. Quyết định đã lưu không tự đảo khi thu hồi sau đó.

## 7. Quan hệ nguồn và artifact

Đợt này đã làm nhiều hơn kiểm hash manifest:

1. Biên dịch **nguồn hiện tại** bằng circom2 local vào `.local/recheck-20261110/compile`, cùng cách flatten include như build script; lưu hash các `.circom` phụ thuộc.
2. So byte hash R1CS, WASM, `.sym` với bộ đang dùng: cả hai circuit đều trùng.
3. `zKey.verifyFromR1cs` dùng R1CS vừa biên dịch và `artifacts/ceremony-v2/phase2.ptau` hiện có để kiểm zkey hiện có: true cả hai.
4. Xuất VK từ zkey và so JSON với VK đang dùng: true cả hai.
5. Kiểm byte artifact được proxy phục vụ và pin manifest registry; tạo/xác minh proof thật, kiểm từng signal.

| Circuit | Constraints | Public | R1CS SHA-256 |
| --- | ---: | ---: | --- |
| loyalty_combined_v2 | 3179 | 8 | 921e8e8d187c2092732917ae6aa0fde0d9b3a148a06d89642e9d7c709cb4255c |
| business_reconciled_v2 | 4350 | 11 | f8fd3cbd95fd6c2e72d1a26e2beb55042f2a2dd18602b4a53827efa13070e1fe |

Bằng chứng: [source-artifact.json](../.local/recheck-20261110/source-artifact.json), [runtime.json](../.local/recheck-20261110/runtime.json), [crypto-report.json](../.local/recheck-20261110/crypto-report.json). Script [recheck-artifacts-20261110.mjs](../scripts/recheck-artifacts-20261110.mjs) không gọi ceremony/newZKey/contribute và không ghi vào artifacts.

Kết quả cung cấp bằng chứng thực nghiệm mạnh về tương ứng nguồn hiện tại–artifact trên toolchain này. **Không** chứng minh compiler hoàn toàn đúng, entropy/toxic waste đã bị hủy, ceremony độc lập hay an toàn production. Manifest ghi `SINGLE_MACHINE_DEMO_NOT_PRODUCTION`; lần này không tổ chức lại ceremony và không kiểm toán lịch sử đóng góp độc lập.

## 8. Đối chiếu bản Word mới

| Vị trí Word | Kết quả | Nội dung cần giữ hoặc bổ sung |
| --- | --- | --- |
| P125–134, (2.3)–(2.6) | Khớp | Đúng arity/thứ tự; O=Order Data tương ứng M trong code |
| P119–123, (2.2); P143–147, (2.8)–(2.9) | Khớp ở mức khái quát | Thêm SHA-256, JCS, UTF-8, NUL, big-endian, modulo P và tên domain |
| P136–140, (2.7) | Khớp ở mức khái quát | Encode gồm `ZK-ATTESTATION-V2\n` và JCS toàn envelope |
| P154, P174–176, P220–222 | Khớp | Đúng 8/11, B ở đầu, đối chiếu `[1:]` rồi Groth16 toàn vector |
| P160–183 | Khớp | Thêm miền cụ thể 10^14, 10^9, bps≤10000; nguồn chịu trách nhiệm tổng hợp |
| P162–171 | Khớp | Một năm lịch, [start,end), event/refund≤cutoff; pending chỉ có trong pure rules, adapter runtime đọc ledger confirmed |
| P200–235 | Khớp | Đúng count equality, tỷ lệ, minima; đã phân biệt đối soát tập ngoài circuit |
| P212–213, (2.16) | Khớp nếu M_bg gồm domain như lời giải thích | Viết byte tường minh để tránh đọc thành SHA256(JCS(manifest)) không tiền tố |
| P185–190, P237–248 | Khớp với thiết kế mã | Handoff chỉ khách hàng; ví B2B ở ABC Business; quyết định riêng, không tự đảo quyết định cũ |
| P31, P81 về quản trị | Cần giới hạn cách diễn đạt | Có tập quyền/chức năng cụ thể; không suy thành CRUD tùy ý cho mọi tổ chức, role, circuit và tham số policy |
| P35, P152, P182/P234 | Cần tránh diễn giải quá rộng | Ràng buộc số học có thật; một số ca B2B dưới minima hiện cho thông báo tạo proof chung, không chỉ rõ điều kiện nào |
| P49,63,75,83,95,191,243 | Chưa hoàn thiện bản báo cáo | Còn placeholder `[Chèn Hình ...]` cho bảy hình; đây là thiếu sót tài liệu, không phải lỗi mật mã |
| P267 về lỗi/log | Yêu cầu thiết kế, cần thực nghiệm riêng | Đọc mã không thay được đo Network/log; xem báo cáo thực nghiệm và giới hạn bộ thu |

### Đoạn có thể bổ sung vào báo cáo

“Hàm băm vào trường được định nghĩa bằng SHA-256 trên tiền tố phân biệt miền, byte NUL và biểu diễn JSON chuẩn JCS mã hóa UTF-8. Kết quả được đọc như số nguyên big-endian rồi lấy modulo P của trường vô hướng BN254. Metadata dùng miền metadata/v1, yêu cầu sau ràng buộc phiên dùng verification-request/v1. Các hằng số Poseidon được suy ra bằng cùng quy tắc từ các nhãn holder/v1, loyalty/v2, marketplace/v2, logistics/v2 và presentation/v1.”

“Nội dung Ed25519 ký là tiền tố ZK-ATTESTATION-V2 kết thúc bằng một byte xuống dòng LF, nối với biểu diễn JCS UTF-8 của toàn envelope gồm format, metadata, metadata_field và commitment. Chữ ký được kiểm ngoài circuit; circuit mở commitment và ràng buộc m với các dữ liệu riêng, còn backend tính lại m từ metadata có chữ ký.”

“Trong hiện thực, ký hiệu nguồn đơn hàng O của báo cáo được đặt tên M hoặc marketplace. Vì vậy cm_O,m_O,r_O lần lượt tương ứng C_M,m_M,r_M. Hai cách đặt tên cùng chỉ Order Data Issuer. B là output phần tử trường; backend so sánh trực tiếp các vị trí còn lại với yêu cầu và xác nhận, rồi xác minh Groth16 trên toàn vector kể cả B.”

“Giá trị băm manifest bàn giao là SHA256(UTF8(handover-reconciliation/v2) || 0x00 || JCS_UTF8(manifest)), được biểu diễn bằng 64 ký tự hexadecimal thường. Quy trình đối soát mã đơn nằm ngoài circuit. Circuit chỉ chứng minh equality của hai count và các điều kiện số học trên dữ liệu đã cam kết.”

“Đối chiếu nguồn–artifact được thực hiện bằng biên dịch lại R1CS, WASM và symbol map vào thư mục riêng, so khớp với bộ đang phục vụ, kiểm zkey với R1CS và kiểm verification key xuất từ zkey. Kết quả này không thay thế kiểm toán compiler hoặc trusted setup độc lập; bộ tham số hiện tại phục vụ thực nghiệm trên một máy.”
