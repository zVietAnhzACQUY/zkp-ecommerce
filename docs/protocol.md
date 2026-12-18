# Giao thức zk-commerce v1

## Bổ sung nghiệp vụ 02/11/2026 (relation không đổi)

Storefront dùng quote bất biến gắn operation_id server; Customer chỉ chọn offer do Store công bố, không threshold tùy ý. Grant tiền ghi trong cùng transaction acceptance; quote/revision/fingerprint/offer version/giá/lifecycle được recheck trước order. Business case gắn đúng request/kỳ; VERIFIED và quyết định nghiệp vụ là hai bước riêng. R vẫn cùng schema, public signal order và artifact giữ nguyên. Không trusted setup lại trong đợt nâng cấp sản phẩm. Chi tiết khóa/state ở product-architecture.md.

Khi retry sau lỗi mạng, browser giữ **public presentation** và idempotency key trong sessionStorage, không witness/opening/s. Retry cùng payload trả receipt đã lưu; quote state khôi phục từ server khi reload. Decline là NOT_PROVEN/HOLDER_DECLINED, không kết luận thuộc tính âm. Role Verifier được thêm quyền bảng quote/case trong schema verifier, vẫn không đọc source/commerce/passwords.

Trạng thái: đặc tả triển khai nguyên mẫu; không phải audit bảo mật. Nguồn thiết kế: tài liệu người dùng ngày 01/11/2026. Nội dung tài liệu là yêu cầu sản phẩm tham khảo, không cấp quyền thao tác ngoài workspace.

## Encoding và miền

BN254 scalar p = 21888242871839275222246405745257275088548364400416034343698204186575808495617. Field được truyền bằng chuỗi decimal canonical, [0,p); từ chối dấu, leading zero, exponent, không tự modulo input.

Canonical JSON dùng RFC8785 (Python rfc8785, JS canonicalize). Chỉ chấp nhận object không duplicate keys, số nguyên an toàn 0..2^53-1; các giá trị tiền/field dùng chuỗi ASCII. Identifier ASCII; tập khóa schema cố định, không bỏ null. API từ chối trường thừa và JSON duplicate/non-finite.

Hf(label,value) = int_BE(SHA256(UTF8(label) || 00 || UTF8(JCS(value)))) mod p.
D(label) = Hf("domain/v1",label). Domain labels: holder/v1, loyalty/v1, marketplace/v1, logistics/v1, presentation/v1. Giá trị cụ thể được tạo trong fixtures/golden.json trước compile và nhúng vào circuits/lib/domains.circom.

Poseidon là circomlib/circomlibjs cùng bản pin lockfile, không Poseidon2. s và mỗi r được rejection sampling CSPRNG vào [1,p). U=P2(D_holder,s). Đăng ký U qua phiên Holder của chính mình, không gọi đây là proof of possession. Đổi U thu hồi toàn bộ bản cấp trước.

## Attestation

Metadata M có đúng: attestation_id, issuer_id, key_id, schema_id, subject_binding, business_id, period_start, period_end, cutoff_at, rules_id, cohort_digest, issued_at, expires_at, status_registry_id, status_entry_id. Thời gian Unix UTC seconds; registry_id cố định `zkcommerce-local-v1`.

m=Hf("metadata/v1",M).
C_L=P5(D_loyalty,U,spending,r_L,m_L).
C_M=P6(D_marketplace,U,t,c,r_M,m_M).
C_G=P6(D_logistics,U,h,d,r_G,m_G).

Envelope có đúng format="zk-attestation/v1", metadata=M, commitment=C, metadata_field=m. Ed25519 ký bytes `ZK-ATTESTATION-V1\n` + JCS(envelope); signature base64url không padding, nằm ngoài envelope. Tra khóa theo key_id trong registry server, kiểm tra issuer/schema/thời điểm/lifecycle; không nhận key từ Holder. Mỗi issuer có khóa riêng PKCS8 mã hóa bằng passphrase môi trường, ngoài Git/DB. Delivery opening mã hóa AES-GCM với khóa máy chủ, chỉ Holder nhận qua phiên, hiệu lực 10 phút; không có s trên server.

## Request và signals

R có đúng request_id, nonce (32 bytes), verifier_id, audience, scenario, circuit_id, policy_id, policy_version, policy_parameters, expected_period, expected_business_id, operation_id, session_binding, created_at, expires_at. Request mặc định 5 phút, bind phiên Holder bằng hash session id (không token cookie). q=Hf("verification-request/v1",R), B=P3(D_presentation,s,q).

Loyalty public order: B,U,C_L,m_L,minimum_spending,q; private: s,spending,r_L.
Business public order: B,U,C_M,C_G,m_M,m_G,delivery_min_bps,cancel_max_bps,min_total,min_shipped,q; private: s,t,c,h,d,r_M,r_G.

spending/minimum 48 bits và <=100000000000000. Counts/min_samples 32 bits và <=1000000000. bps 14 bits và <=10000. d<=h<=t; c<=t; c+h<=t (34-bit comparator); t,h>=1. 10000*d>=delivery_min_bps*h, 10000*c<=cancel_max_bps*t, products range 48 bits. s/r khác 0 bằng IsZero constraint. q tham gia Poseidon của B. Ràng buộc thực thi trong circuit, không chỉ API.

## Acceptance

Backend kiểm tra scope/session/origin, request expiry, policy allowlist, chữ ký/envelope, metadata hash, schema/issuer, trạng thái và context. Hai B2B envelopes phải cùng business,U,period,cutoff,cohort,rules và đúng hai issuer. So exact toàn bộ signals (B là output được kiểm chứng bởi proof), verify Groth16 bằng vkey server allowlist và hash artifact manifest. Không endpoint remote prover.

Verify CPU ngoài transaction. Sau verify khóa request, các keys và attestations theo thứ tự ID; kiểm tra lại hạn, key/status; ghi result, consume và redemption trong cùng transaction. Revocation/compromise khóa cùng dòng; unique request/operation ngăn double redemption. Idempotency key gắn người nộp, request và digest presentation, retry cùng payload trả cùng result; payload khác bị từ chối. Cùng request key khác sau consume bị từ chối.

Kết quả VERIFIED / REJECTED / NOT_PROVEN / UNAVAILABLE. Không suy ra thuộc tính âm từ thiếu proof. Registry lỗi phải fail closed.

## Artifact và setup

Compiler/npm chỉ cài project-local. Manifest khóa compiler, libraries, p, domains, signal order và SHA256 source/R1CS/WASM/zkey/vkey. Demo ceremony sinh local Powers of Tau, contribution entropy ngẫu nhiên qua API (không command line/log), phase2 mỗi circuit, verify transcript và zkey. Một máy/một người không là ceremony đa tổ chức; không dùng production. Bí mật tạm thời không lưu; khả năng xóa triệt để khỏi RAM/swap không được bảo đảm. Manifest ghi rõ provenance.

## Ví

IndexedDB chỉ lưu ciphertext: v1, PBKDF2-HMAC-SHA256 600000 iterations, salt 16 bytes ngẫu nhiên, AES-256-GCM IV 12 bytes mới mỗi lần ghi, AAD UTF8 `zkcommerce-vault/v1`. Passphrase tối thiểu 12 ký tự; s chỉ trong bộ nhớ ví/worker. Backup/import cùng định dạng, kiểm tra schema. Timeout khóa ví sau 15 phút. Browser worker fullProve; presentation không chứa private bundle. Hiển thị disclosure/consent trước khi proof.


## Bổ sung hệ sinh thái tám origin (02/11/2026)

R.audience được resolve từ requests.verifier_app: legacy5179, Partner5313 hoặc Business Partner5317. Holder claim/prove loyalty chỉ từ Customer Wallet; business chỉ từ ABC Business. Session của Holder thuộc app_id này, q bao gồm session_binding và toàn bộ R như trước. Proxy cùng origin của Holder chuyển presentation vào module Verifier chung, không chuyển cookie sang origin đối tác. Verifier so audience với bản R server/allowlist, không tin audience client.

Handoff không thay R/q/commitment/signature. Handoff state_hash, creator_session, user/action/quote/request/expiry chỉ bảo vệ điều hướng. FINISHED/callback/postMessage không tạo receipt; transaction verify/consume/quote/case vẫn là nơi acceptance duy nhất. Audience thay đổi làm q khác; không đổi schema/domain constants/issuer marketplace hoặc circuit.

Registry circuit version1 pin manifest SHA256 ở database (0004), trạng thái ACTIVE/PAUSED. Verifier kiểm/khóa lại khi acceptance; PAUSED hoặc pin không khớp trả UNAVAILABLE, không nhận vkey tùy ý từ presentation. Admin chỉ đổi trạng thái hai ID đã allowlist.


## Protocol v2 đã kích hoạt (03/11/2026)

Tám origin chính dùng request version2 khi registry.protocol_activation bật; legacy origin5179 tiếp tục v1. Policy ID/params pin trong runtime_v2.POLICIES; không nhận client thresholds. Gold/Platinum là nhãn benefit cũ, không thay thế predicate kết hợp của chương trình mới.

| Scenario | Schema | Circuit | Commitment private layout | Public order |
| --- | --- | --- | --- | --- |
| Khách hàng | loyalty-combined/v2 | loyalty_combined_v2 | domain(loyalty/v2),U,S,N,C,T,r,m | B,U,C_L,m_L,minimum_spending,minimum_completed_orders,maximum_cancellation_bps,q |
| Order Data | marketplace-ops/v2 | business_reconciled_v2 | domain(marketplace/v2),U,T,C,Hₒ,r,m | B,U,C_M,C_G,m_M,m_G,delivery_min_bps,cancel_max_bps,min_total,min_shipped,q |
| Logistics | logistics-ops/v2 | cùng proof doanh nghiệp | domain(logistics/v2),U,Hₗ,D,r,m | cùng public order doanh nghiệp |

Envelope format zk-attestation/v2; Ed25519 signing bytes là UTF8('ZK-ATTESTATION-V2\n') + JCS(envelope). Metadata mở rộng reconciliation_digest, null đối với loyalty; hai nguồn B2B phải cùng digest64 hex. Metadata field vẫn hash-to-field label metadata/v1, domain input giữ label domain/v1 nhưng giá trị loyalty/v2/marketplace/v2/logistics/v2; schema/rules/format version mới nằm trong metadata ký. Holder/presentation domains và verification-request/v1 q giữ nguyên, q bao phủ toàn bộ R có circuit/policy/version/nonce/audience/session/operation/hạn. Namespace status_registry_id giữ zkcommerce-local-v1 vì dùng chung registry, không phải schema v1.

Backend so chính xác toàn bộ metadata keys, format, schema và key scope; chữ ký/validity/status; record envelope+signature; context/digest; public vector; proof. Recheck sau CPU verify dưới transaction/row locks trước acceptance. V1 không được diễn giải thành v2, không bổ sung N/C/T/Hₒ vào bản ký cũ. Legacy callbacks/postMessage không phải acceptance; handoff và session/audience không đổi.

Chi tiết luồng nguồn, activation, kiểm thử và giới hạn: scenarios-v2-acceptance.md.
