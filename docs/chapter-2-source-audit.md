# Rà soát Chương 2 với mã nguồn hiện hành

Ngày rà soát: 05/11/2026 (Asia/Saigon). Workspace: E:\zkp-ecommerce. Đây là đối chiếu thiết kế và mã nguồn; không phải chứng nhận an toàn, báo cáo chạy lại E2E hoặc xác nhận cấu hình production.

## 1. Phạm vi và phiên bản bằng chứng

Đã đọc toàn văn Chương 2, 597 dòng, từ tệp đính kèm của người dùng. Các số dòng “Chương” bên dưới chỉ tệp này, không phải số trang bản Word.

- Yêu cầu: C:\Users\vieta\.codex\attachments\05c8cc44-28e0-4e2b-b22f-bc7a67208b28\Pasted text.txt; SHA-256: fb64e59ef032725ca0b1e55fdc95cd96698fa50f1191c223985b0c99a83eb30f.
- Chương 2: C:\Users\vieta\.codex\attachments\5fec4717-8d8d-45b3-9db5-01a1dd9a9f12\Pasted text.txt; SHA-256: 64c722b0075c0f9d235573ffdb11064c8df4daf578ca51f9c5f2c7954d9b1260.

Đã kiểm tra E:\AGENTS.md, E:\zkp-ecommerce\AGENTS.md và tìm AGENTS.md trong repository; không tìm thấy hướng dẫn áp dụng. Không truy cập dự án bị loại trừ trong yêu cầu.

Git báo branch master, symbolic HEAD refs/heads/master, nhưng git rev-parse --verify HEAD thất bại: branch chưa có commit hợp lệ. git ls-files trả 0 tệp; kiểm kê ban đầu có 548 tệp untracked. Vì vậy không gán một commit hash giả cho lần rà soát. Căn cứ là các tệp thực tế trong working tree, gồm cả toàn bộ mã chưa commit; SHA-256 các tệp trọng yếu được lưu ở cuối tài liệu.

Chỉ tạo tài liệu này và chapter-2-technical-supplement.md. Không sửa code, tài liệu cũ, dữ liệu, khóa hoặc artifact; không chạy setup, seed, migration, build, trusted setup, kiểm thử có ghi dữ liệu, restart, commit, push hoặc deploy.

## 2. Cách đọc kết luận

- **Khớp**: nội dung được chuỗi xử lý trong mã nguồn hỗ trợ.
- **Đúng một phần/cần rõ hơn**: ý chính đúng, nhưng thiếu phạm vi, điều kiện hoặc chi tiết cần để tái hiện thiết kế.
- **Không khớp**: phát biểu ở phạm vi đang viết không mô tả đúng đường đi được triển khai.
- **Chưa đủ bằng chứng**: không quan sát được trạng thái chạy, hình còn trống hoặc chưa thực hiện loại kiểm chứng cần thiết.

“Có trong code”, “có mã kiểm thử”, “đã thực thi trong đợt này” và “đã kiểm chứng qua UI” được tách riêng. Không gọi một test là PASS vì chỉ đọc test. Các giới hạn triển khai được ghi nhận, không sửa hệ thống để làm khớp chương.

## 3. Bảng đối chiếu theo cấu trúc chương

| Mục và dòng Chương | Phân loại | Kết quả đối chiếu và điều chỉnh cần thiết | Căn cứ trực tiếp |
| --- | --- | --- | --- |
| 2.1.1–2.1.2, 9–33: giảm tiết lộ, hai kịch bản, giới hạn hạ tầng | Khớp | Phạm vi phù hợp. Không nâng thành tuyên bố các tổ chức độc lập hạ tầng hoặc dữ liệu nguồn tự động đúng sự thật. | [Worker:19](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:19), [issuance:118](E:/zkp-ecommerce/apps/api/app/issuance.py:118), [verification:99](E:/zkp-ecommerce/apps/api/app/verification.py:99) |
| 2.1.3, 35–63: tài khoản, nguồn, phát hành, yêu cầu, acceptance | Đúng một phần/cần rõ hơn | Có các chức năng chính. “Quản lý vai trò” nên viết theo thao tác thực có: gán vai trò thuộc tập cho phép khi tạo tài khoản và bật/tắt tài khoản; chưa có căn cứ cho chỉnh sửa vai trò tùy ý của tài khoản hiện hữu. | [main:138](E:/zkp-ecommerce/apps/api/app/main.py:138), [schemas:43](E:/zkp-ecommerce/apps/api/app/schemas.py:43) |
| 2.1.3, 57: Verifier tạo yêu cầu | Đúng một phần/cần rõ hơn | Là trách nhiệm hệ thống Verifier. Tại Lumi Home, khách chọn ưu đãi và bấm chuẩn bị giao dịch; backend tự tạo request, không cần nhân viên xác minh thủ công. | [StoreCheckout:21](E:/zkp-ecommerce/apps/web/src/ecosystem/StoreCheckout.tsx:21), [commerce:204](E:/zkp-ecommerce/apps/api/app/commerce.py:204) |
| 2.1.4, 65–79: bảo mật, khả dụng, thông báo đúng loại lỗi | Đúng một phần/cần rõ hơn | Đây là yêu cầu thiết kế, chưa đủ căn cứ tuyên bố tất cả được nghiệm thu. Worker còn trả lỗi chung cho một số vi phạm ngưỡng B2B khi fullProve thất bại; xem mục 7. | [Worker:25](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:25), [Worker:34](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:34) |
| 2.2.1, 83–103: tác nhân và trách nhiệm | Khớp | Phải phân biệt nhân viên ABC (ESHOP_ISSUER) và đại diện doanh nghiệp ABC (BUSINESS), dù dùng chung portal. Mỗi người dùng có một role trong bản ghi, không phải mô hình nhiều vai trò tùy ý. | [app_boundaries:5](E:/zkp-ecommerce/apps/api/app/app_boundaries.py:5), [ABC Business:6](E:/zkp-ecommerce/apps/abc-business/src/App.tsx:6), [db:7](E:/zkp-ecommerce/apps/api/app/db.py:7) |
| 2.2.2, Hình 2.1 dòng 113 | Chưa đủ bằng chứng | Bản cung cấp chỉ có vị trí chèn hình. Danh sách đúng để vẽ nằm trong tài liệu bổ sung; chưa có hình hoàn chỉnh để kiểm tra quan hệ include/extend. | Chương:105–115; các handler tham chiếu ở mục 8 tài liệu bổ sung |
| 2.2.3, 117–147: xin cấp, nhận, consent, ưu đãi | Đúng một phần/cần rõ hơn | Ví kiểm tra chữ ký, metadata, chủ thể, thời gian khi nhận; registry status được tải và lọc trước khi chứng minh. Không viết rằng mọi trạng thái thu hồi đều được kiểm tra ngay trong receive(). | [WalletPanel:21](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:21), [WalletPanel:23](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:23) |
| 2.2.4, 149–177: gửi hồ sơ, đối tác yêu cầu và quyết định | Khớp | Luồng chính là ABC gửi hồ sơ trước, Business Partner yêu cầu chứng minh sau. UI cũng cho đối tác tạo hồ sơ đánh giá; không biến lựa chọn phụ thành điều kiện bắt buộc của luồng chính. | [BusinessSpace:18](E:/zkp-ecommerce/apps/web/src/product/BusinessSpace.tsx:18), [business:124](E:/zkp-ecommerce/apps/api/app/business.py:124) |
| Hình 2.2, 2.3, dòng 145 và 175 | Chưa đủ bằng chứng | Hai hình Use Case vẫn là placeholder. Không suy ra từ đó rằng các actor đã được vẽ đúng. | Chương:145,175 |
| 2.3.1, 181–205: tám frontend, FastAPI modular monolith, PostgreSQL | Khớp | Tám origin là ranh giới UI/phiên/phân quyền trong cùng hạ tầng. FastAPI còn gọi tiến trình Node cho Poseidon và Groth16 verify; chứng minh diễn ra trong Worker trình duyệt. | [app_boundaries:5](E:/zkp-ecommerce/apps/api/app/app_boundaries.py:5), [serve:8](E:/zkp-ecommerce/scripts/serve-ecosystem.mjs:8), [protocol:49](E:/zkp-ecommerce/apps/api/app/protocol.py:49), [Worker:32](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:32) |
| 2.3.2, 207–225: module, snapshot và đối soát | Khớp | Snapshot và envelope đã ký không được tự tính lại khi xác minh. Nguồn thay đổi có thể khiến xác nhận bị SUPERSEDED/REVOKED; không được hiểu snapshot giúp bản cũ luôn tiếp tục hợp lệ. | [issuance:118](E:/zkp-ecommerce/apps/api/app/issuance.py:118), [commerce:89](E:/zkp-ecommerce/apps/api/app/commerce.py:89), [sources:55](E:/zkp-ecommerce/apps/api/app/sources.py:55) |
| 2.3.3, 227–249: nhóm dữ liệu và ERD | Đúng một phần/cần rõ hơn | Các nhóm có thật; có identity.organizations. Nhiều liên kết tổ chức, holder, attestation, quote là liên kết logic, không phải FK. Snapshot nằm trong JSON của source.issuances; v2 đối soát dùng source.reconciliations_v2. | [db:7](E:/zkp-ecommerce/apps/api/app/db.py:7), [ecosystem_db:3](E:/zkp-ecommerce/apps/api/app/ecosystem_db.py:3), [runtime_v2:13](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:13), [commerce_db:15](E:/zkp-ecommerce/apps/api/app/commerce_db.py:15) |
| Hình 2.4, 2.5, dòng 199 và 231 | Chưa đủ bằng chứng | Kiến trúc và ERD trong bản gửi chưa được chèn. Có thể dựng theo danh mục trong tài liệu bổ sung, không coi hình khái niệm là mô tả đầy đủ constraint DB. | Chương:199,231; schema/migration ở mục 7 tài liệu bổ sung |
| 2.3.4, 257: Verifier mở ứng dụng Holder qua chuyển tiếp | Không khớp nếu áp dụng chung cả hai luồng | Đúng cho khách hàng Lumi Home → Customer Wallet. Doanh nghiệp chứng minh bằng WalletPanel ngay trong ABC Business, không mở Customer Wallet qua handoff. Cần giới hạn phát biểu theo kịch bản. | [WalletLink:26](E:/zkp-ecommerce/apps/web/src/ecosystem/WalletLink.tsx:26), [BusinessSpace:18](E:/zkp-ecommerce/apps/web/src/product/BusinessSpace.tsx:18), [verification:23](E:/zkp-ecommerce/apps/api/app/verification.py:23) |
| 2.3.4, 259–261: callback và khôi phục | Khớp | postMessage không tạo acceptance. Cửa hàng đọc lại quote/handoff; presentation công khai và idempotency key được giữ tạm để gửi lại. Cần nêu phạm vi key và các điều kiện hết hạn. | [WalletLink:12](E:/zkp-ecommerce/apps/web/src/ecosystem/WalletLink.tsx:12), [WalletPanel:24](E:/zkp-ecommerce/apps/web/src/product/WalletPanel.tsx:24), [verification:154](E:/zkp-ecommerce/apps/api/app/verification.py:154) |
| 2.4.1, 265–275: Credential và Attestation | Đúng một phần/cần rõ hơn | Phân biệt được về nghĩa nghiệp vụ. Hiện thực dùng chung envelope zk-attestation/v2 và bảng registry.attestations; khác schema_id theo nguồn. Không gọi đây là hai định dạng lưu trữ độc lập hoặc mặc định là W3C VC. | [runtime_v2:16](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:16), [issuance:128](E:/zkp-ecommerce/apps/api/app/issuance.py:128), [db:15](E:/zkp-ecommerce/apps/api/app/db.py:15) |
| 2.4.2, 277–297: cm = Com_v(M;r), chữ ký | Đúng một phần/cần rõ hơn | Công thức trong chương đã nói là trừu tượng; không kết luận nó là công thức sai. Cần bổ sung Poseidon đúng thứ tự U, chỉ số, r, m và domain. M trong diễn giải dễ lẫn metadata; dùng vector chỉ số và m=HF(metadata). Ed25519 ngoài circuit là đúng. | [loyalty circuit:22](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:22), [business circuit:22](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:22), [verification:108](E:/zkp-ecommerce/apps/api/app/verification.py:108) |
| 2.4.3, 299–311: subject, session, challenge, request | Đúng một phần/cần rõ hơn | holder_id/U nằm trong bản ghi request và binding, không phải trường trực tiếp của JSON R. q băm toàn R sau claim, chứa session_binding đã băm. B là giá trị ràng buộc s với q, không phải bit “đạt”. | [verification:48](E:/zkp-ecommerce/apps/api/app/verification.py:48), [verification:58](E:/zkp-ecommerce/apps/api/app/verification.py:58), [Worker:24](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:24) |
| 2.4.4, 313–327: tạo proof và xác minh | Khớp; cần đặc tả thêm | Cần công bố đầy đủ 8/11 signals theo đúng thứ tự, exact-match phần sau B, kiểm tra Groth16 cho toàn vector, và recheck dưới lock trước acceptance. | [protocol-v2:3](E:/zkp-ecommerce/packages/crypto-node/protocol-v2.mjs:3), [verification:134](E:/zkp-ecommerce/apps/api/app/verification.py:134), [verification:167](E:/zkp-ecommerce/apps/api/app/verification.py:167) |
| 2.5.1, 331–423: S/N/C/T và ba điều kiện | Khớp; cần cụ thể hóa nguồn | Bốn bất đẳng thức được hỏi có trong circuit. T gồm tất cả đơn hợp lệ tạo trong cửa sổ, không chỉ đơn đã trả tiền/hoàn tất. S không tính phí vận chuyển; N chỉ đếm đơn hoàn tất, đã thanh toán và còn giá trị hàng hóa >0. | [data_rules_v2:78](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:78), [runtime_v2:33](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:33), [loyalty circuit:14](E:/zkp-ecommerce/circuits/loyalty_combined_v2.circom:14) |
| 2.5.1: 12 tháng, hoàn tiền, thay đổi nguồn | Đúng một phần/cần rõ hơn | Là một năm lịch lùi từ cutoff theo Asia/Ho_Chi_Minh, không phải luôn 365 ngày; biên chọn đơn [start,end). Pure rules có PENDING/CONFIRMED, adapter runtime đọc ledger đã xác nhận; không có UI hoàn tiền đang chờ trong luồng này. Nguồn lịch sử thiếu chứng từ bị chặn, không suy diễn thành v2. | [data_rules:7](E:/zkp-ecommerce/apps/api/app/data_rules.py:7), [data_rules_v2:37](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:37), [runtime_v2:38](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:38) |
| 2.5.2, 425–537: T/C/H/D, kỳ, ngưỡng | Khớp; cần rõ ký hiệu | Tất cả bất đẳng thức được hỏi được circuit hỗ trợ. H trong báo cáo là viết gọn của h=H_l; h_o=H_o và h_o===h. Ngưỡng là public inputs, nhưng backend v2 chỉ nhận hai policy ID/version/bộ tham số cố định trong allowlist. | [business circuit:5](E:/zkp-ecommerce/circuits/business_reconciled_v2.circom:5), [runtime_v2:18](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:18), [verification:84](E:/zkp-ecommerce/apps/api/app/verification.py:84) |
| 2.5.2, 457–459: chuẩn hóa, trùng, cohort/reconciliation digest | Đúng một phần/cần rõ hơn | Không trim, lowercase hay Unicode normalize mã đơn. Manifest từ chối trùng; chỉ một số bản ghi nguồn/hoàn tiền trùng giống hệt được dedupe. Cohort digest, reconciliation digest và source_digest là ba khái niệm khác nhau. Circuit không chứng minh tập mã đơn bằng nhau. | [data_rules_v2:14](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:14), [data_rules_v2:99](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:99), [data_rules_v2:136](E:/zkp-ecommerce/apps/api/app/data_rules_v2.py:136), [runtime_v2:109](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:109) |
| 2.5.2, 513: chốt cohort và cấp hai nguồn | Đúng một phần/cần rõ hơn | Trong nhánh v2, thao tác freeze lưu handover manifest vào source.reconciliations_v2. commerce_db.cohorts/source.cohorts là mô hình v1 vẫn được giữ; không đánh đồng hai bảng hoặc nói tự chốt v2 khi approve. | [runtime_v2:81](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:81), [issuance:110](E:/zkp-ecommerce/apps/api/app/issuance.py:110) |
| 2.5.2, 523: kiểm tra hiệu lực lúc quyết định | Đúng một phần/cần rõ hơn | Có evidence_current trước quyết định mới: receipt, circuit, policy, key compromise, attestation ACTIVE/expiry. Không chạy lại Groth16 hoặc buộc challenge/phiên cũ còn hạn ở giai đoạn quyết định. Gửi lại cùng quyết định đã lưu trả sớm; không có tự hủy quyết định đã chốt khi nguồn bị thu hồi sau đó. | [business:164](E:/zkp-ecommerce/apps/api/app/business.py:164), [commerce:115](E:/zkp-ecommerce/apps/api/app/commerce.py:115) |
| Hình 2.6, 2.7, dòng 411 và 527 | Chưa đủ bằng chứng | Hai sequence vẫn là placeholder. Luồng và nhánh lỗi có căn cứ được liệt kê trong tài liệu bổ sung. | Chương:411,527 |
| 2.6.1, 541–551: trust và shared infrastructure | Khớp | Người vận hành chung còn khả năng tiếp cận dữ liệu; Issuer biết chỉ số và opening do mình tạo. ZKP không chứng minh sự thật ngoài đời, không làm hai nguồn tự động độc lập. | [issuance:124](E:/zkp-ecommerce/apps/api/app/issuance.py:124), [protocol:32](E:/zkp-ecommerce/apps/api/app/protocol.py:32), [synchronization:20](E:/zkp-ecommerce/apps/api/app/synchronization.py:20) |
| 2.6.2, 553–563: khóa, phiên bản và phân quyền | Đúng một phần/cần rõ hơn | COMPROMISED bị chặn; RETIRED vẫn xác minh được chữ ký lịch sử nếu issued_at trong hạn khóa. Groth16 zkey/vkey không phải khóa Ed25519 hay bí mật mở cm. Cấu hình DB và quyền DB hiện chạy chưa quan sát được. | [verification:105](E:/zkp-ecommerce/apps/api/app/verification.py:105), [circuit_registry:6](E:/zkp-ecommerce/apps/api/app/circuit_registry.py:6), [provision-role:15](E:/zkp-ecommerce/scripts/provision-role.py:15) |
| 2.6.3, 565–575: replay, đồng thời, retry | Khớp; cần giới hạn phát biểu | Key idempotency có phạm vi (request_id,key), kèm digest payload. Retry cùng key/payload trả receipt cũ trước kiểm tra ngữ cảnh mới; đây là đọc kết quả, không tạo acceptance mới. Request lock và unique redemption ngăn áp hai lần. | [verification:154](E:/zkp-ecommerce/apps/api/app/verification.py:154), [verification:167](E:/zkp-ecommerce/apps/api/app/verification.py:167), [db:19](E:/zkp-ecommerce/apps/api/app/db.py:19) |
| 2.6.4, 577–587: thông tin tiết lộ | Khớp về phạm vi thiết kế; chưa kiểm chứng mạng trong đợt này | Presentation không chứa opening/chỉ số/witness theo builder. Verifier vẫn nhận U, cm, m, metadata, chữ ký, q, proof và ngưỡng; toàn bộ presentation công khai được lưu trong results.presentation. URL handoff có id/state, không được gọi là URL không chứa bất kỳ dữ liệu nhạy cảm nào. | [Worker:33](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:33), [verification:178](E:/zkp-ecommerce/apps/api/app/verification.py:178), [handoffs:28](E:/zkp-ecommerce/apps/api/app/handoffs.py:28), [main:71](E:/zkp-ecommerce/apps/api/app/main.py:71) |
| 2.7, 589–597: tổng kết | Khớp ở mức thiết kế; cần giới hạn | Tổng kết mô hình có cơ sở. Không suy từ đó thành đã nghiệm thu runtime hoặc an toàn tuyệt đối. Cần hoàn thiện bảy hình còn trống, đặc tả kỹ thuật và dẫn kết quả thực nghiệm sang chương thực nghiệm. | Căn cứ các hàng trên; trạng thái kiểm chứng tại mục 6 |

## 4. Artifact v2 và lựa chọn phiên bản

Hai circuit là loyalty_combined_v2, template LoyaltyCombinedV2(), và business_reconciled_v2, template Business(). Hai template không cùng quy tắc đặt tên; không tự đổi tên Business() trong báo cáo thành một tên chưa có trong source.

Mỗi circuit có bộ R1CS, SYM, WASM, zkey, verification_key.json và manifest.json tại artifacts/<circuit_id>. Frontend dùng bản public tại apps/web/public/artifacts/<circuit_id>; Worker lấy WASM/zkey theo circuit được suy từ policy version rồi kiểm tra hash với manifest. RPC backend đọc verification key trong artifacts, kiểm tra hash của vkey. circuit_available còn đối chiếu hash manifest trên đĩa với registry.circuit_versions, trạng thái ACTIVE và version. Xem [Worker:17](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:17), [Worker:29](E:/zkp-ecommerce/apps/web/src/proof.worker.ts:29), [RPC:10](E:/zkp-ecommerce/packages/crypto-node/rpc.mjs:10), [circuit_registry:6](E:/zkp-ecommerce/apps/api/app/circuit_registry.py:6).

Đã thực thi tính SHA-256 thuần trong đợt này:

| Circuit | SHA-256 manifest trên đĩa | Kết quả kiểm tra tệp |
| --- | --- | --- |
| loyalty_combined_v2 | 2d2c968db474660cdbb7bd08bbd0c258f3a7bf932aeab3c27d421801ce83fc6f | Source khớp source_sha256; cả 5 tệp trong files khớp; 3 tệp runtime public khớp; public manifest giống bản backend |
| business_reconciled_v2 | 236bea546782e85a367c1bb087924f81249215c39b879e9ead774961ad425446 | Source khớp source_sha256; cả 5 tệp trong files khớp; 3 tệp runtime public khớp; public manifest giống bản backend |

Đã kiểm tra thêm library_sha256 của checks.circom và domain_library_sha256 của domains_v2.circom: cả hai manifest đều khớp. Thứ tự 8/11 public signals trong manifest khớp các wire công khai đầu tiên của tệp SYM; nPublic của verification key tương ứng là 8/11. Tái tính D(label) từ HF cho mọi domain được ghi trong hai manifest cũng khớp.

Việc đọc hash không thay cho xác minh lại R1CS tương đương mã nguồn, kiểm tra ceremony hoặc chạy proof mới. Manifest ghi setup SINGLE_MACHINE_DEMO_NOT_PRODUCTION và các cờ kiểm tra trước đó; đợt này chỉ đọc các cờ, không thực hiện lại trusted setup hay snarkjs zkey verify.

Nhánh chọn v2 phụ thuộc registry.protocol_activation và app_id khác legacy; alias gold/platinum cùng trỏ policy ưu đãi kết hợp v2 khi bật. Nhánh legacy và artifact v1 vẫn có trong code. Migration 0005 tạo activation mặc định false, không đủ để kết luận v2 đang bật. Xem [runtime_v2:19](E:/zkp-ecommerce/apps/api/app/runtime_v2.py:19), [migration 0005:6](E:/zkp-ecommerce/apps/api/migrations/versions/0005_scenarios_v2.py:6).

**Chưa xác nhận lựa chọn runtime hiện tại:** GET tới 127.0.0.1:8019/api/health và /api/apps/protocol đều báo URLError. Kết nối PostgreSQL theo cấu hình hiện có, với default_transaction_read_only=on và connect_timeout=3, báo OperationalError trước khi đọc được hàng dữ liệu. Không in chuỗi kết nối hoặc nội dung lỗi có thể chứa credentials. Không khởi động hay restart dịch vụ. Do đó chưa quan sát được migration thực đã áp dụng, activation, policy enabled/version, circuit registry pin, quyền DB thực tế hoặc số xác nhận theo phiên bản. Không dùng kết quả runtime cũ để lấp chỗ trống này.

## 5. Các chỉnh sửa tài liệu có thể thực hiện ngay

1. Thêm bốn công thức U/cm_L/cm_M/cm_G, m/q và B, cùng bảng input/signals đúng thứ tự. Giữ công thức trừu tượng hiện có nếu giải thích rõ đây là ký hiệu tổng quát.
2. Bổ sung quy tắc JCS, domain và manifest, tách kiểm tra tập mã ở nguồn khỏi ràng buộc số học trong circuit. Không viết “circuit chứng minh hai danh sách giống nhau”.
3. Nêu chính xác T, kỳ lịch, cutoff, điều kiện thanh toán/hoàn tất, hoàn tiền hàng hóa và phí. Tách hỗ trợ PENDING ở pure rules khỏi ledger runtime.
4. Sửa mô tả chuyển ứng dụng để chỉ áp dụng cho khách hàng; Wallet doanh nghiệp ở ABC Business.
5. Tách credential/attestation theo nghĩa nghiệp vụ và theo schema, không dựng hai bảng hoặc chuẩn VC chưa được dùng.
6. Nêu đầy đủ dữ liệu công khai được nhận/lưu và khả năng liên kết. Ghi AES-GCM/PBKDF2 cùng vòng đời dữ liệu thay vì “toàn bộ witness lưu trong ví”.
7. Làm rõ RETIRED khác COMPROMISED, expiry suy ra khác state lưu, retry trả receipt khác acceptance mới, VERIFIED khác quyết định hợp tác.
8. Hoàn thiện bảy hình theo actor, handler và quan hệ thực; đặc biệt phân biệt FK thật và liên kết logic.
9. Sửa câu quản lý vai trò về đúng tập thao tác được triển khai; không thêm chức năng chỉ để hợp thức hóa câu chữ.
10. Giữ nhận định hạn chế hạ tầng chung và nguồn dữ liệu; không đổi sang tuyên bố production hoặc độc lập tổ chức.

Nội dung điền vào báo cáo, công thức và danh sách sơ đồ được cung cấp tại [chapter-2-technical-supplement.md](E:/zkp-ecommerce/docs/chapter-2-technical-supplement.md).

## 6. Kiểm tra thực sự đã thực hiện và bằng chứng chỉ đọc

| Hoạt động | Trạng thái trong đợt này | Phạm vi kết luận |
| --- | --- | --- |
| Đọc yêu cầu và 597 dòng Chương 2 | Đã thực hiện | Đối chiếu được toàn văn, không phải chỉ đề cương |
| Kiểm tra AGENTS, branch/HEAD, git status/ls-files | Đã thực hiện | Không có HEAD hợp lệ; working tree là nguồn được rà soát |
| Truy vết source → adapter → issuance → Worker → verifier → acceptance/decision | Đã đọc mã và schema | Kết luận về đường đi trong code; không phải chạy lại nghiệp vụ |
| SHA-256 source/artifact và bản public | Đã thực hiện phép tính thuần | Kết quả cụ thể ở mục 4; không compile hoặc thay artifact |
| Hash thư viện, domain HF, thứ tự wire SYM và vkey nPublic | Đã thực hiện phép tính/đọc artifact thuần | Khớp hai manifest; không phải chạy Groth16 proof mới |
| Golden JCS/digest từ fixtures/handover-v2-golden.json | Đã tái tính độc lập bằng rfc8785 + hashlib | canonical_utf8 và digest khớp giá trị công khai đã có |
| validate_manifest(golden), sắp thứ tự danh sách đảo, mã trùng, mã có khoảng trắng đầu | Đã gọi hàm pure rules với Python -B | Golden khớp; ['order-b','order-a'] được sắp đúng; trùng bị MANIFEST_DUPLICATE; khoảng trắng đầu bị SOURCE_IDENTIFIER |
| GET health/protocol | Đã thử; không kết nối được | Không xác nhận runtime |
| PostgreSQL với chế độ read-only | Đã thử; kết nối thất bại | Chưa chạy thành công các SELECT quan sát activation/registry/migration |
| pytest, Playwright E2E, Groth16 prove/verify mới | Không chạy | Không báo PASS mới cho hai luồng |
| Thao tác qua UI/Network mới | Không thực hiện | Không đăng nhập, tạo đơn, phát hành, revoke hoặc tạo acceptance |
| Mã kiểm thử hiện có và kết quả thực nghiệm cũ | Chỉ đọc | Bằng chứng lịch sử và phạm vi test được mô tả riêng bên dưới |

Lệnh chính đã sử dụng: Get-Content/Select-String và rg cho mã nguồn; git branch --show-current, git symbolic-ref HEAD, git rev-parse --verify HEAD, git ls-files và git status; .venv\Scripts\python.exe -B - cho rfc8785/hashlib, validate_manifest, urllib GET và psycopg read-only. Không import main/observability hoặc chạy test harness có thể khởi tạo dữ liệu/log. Phép thử manifest dùng trực tiếp data_rules_v2; không tạo engine hay kết nối DB.

Mã kiểm thử đã đọc:

- [tests/test_protocol_v2.py:24](E:/zkp-ecommerce/tests/test_protocol_v2.py:24): làm tròn VND, refund/cutoff, duplicate, legacy fail-closed, tập bàn giao khác nhau, golden, hash artifact.
- [tests/test_v2_runtime.py:52](E:/zkp-ecommerce/tests/test_v2_runtime.py:52): adapter DB, refund, chữ ký và acceptance thật; dòng 95 có đối soát hai nguồn và ca cùng số lượng/khác tập; dòng 127 có disable/version history. Các test có ghi DB, nên không chạy trong đợt read-only.
- [tests/e2e/v2.spec.ts:37](E:/zkp-ecommerce/tests/e2e/v2.spec.ts:37) và [:71](E:/zkp-ecommerce/tests/e2e/v2.spec.ts:71): hai hành trình qua nhiều origin, bấm tạo proof thật; có chuẩn bị một phần nguồn qua API và kiểm tra khôi phục sau mất phản hồi. Chỉ đọc test, không thực thi trong đợt này và không gọi toàn bộ chuẩn bị nguồn là thao tác UI.
- Kết quả cũ trong experiments/results/20261104-232256-6d249a: đọc summary và JSON quan sát nguồn/UI/adversarial. Tệp UI lưu 29 quan sát (16 ACCEPTED, 8 BUSINESS_INELIGIBLE_LOCAL, 4 LOCAL_GENERATION_REFUSED, 1 SOURCE_INVALID); nguồn có 29 hàng, adversarial 68 hàng. Đây là nội dung tệp cũ, không phải số test vừa chạy, và không tự chứng minh runtime ngày rà soát.

## 7. Giới hạn hoặc khoảng trống triển khai cần nêu trung thực

**Có bằng chứng hạn chế trong code, chưa sửa:**

- Một số điều kiện mẫu số/ngưỡng tối thiểu B2B chỉ do circuit bắt ở bước fullProve; Worker không có precheck riêng cho mọi điều kiện. Catch ở Worker:34 có thể chuyển thành lỗi tạo bằng chứng chung. Bằng chứng cũ có 4 LOCAL_GENERATION_REFUSED phù hợp với hạn chế này. Vì vậy yêu cầu phân loại mọi lỗi nghiệp vụ khác lỗi kỹ thuật chưa được chứng minh đáp ứng đầy đủ.
- Receive kiểm tra chữ ký và hạn, nhưng không tự đối chiếu attestation state trong registry tại thời điểm lưu bundle. UI thường chỉ hiện nút nhận khi status ACTIVE; prove còn tải status mới và backend kiểm tra lại. Không kết luận revoked bundle có thể được dùng để nhận ưu đãi; cũng không mô tả receive là kiểm tra đầy đủ trạng thái nguồn.
- Pure rules có refund PENDING, nhưng adapter hiện dựng các refund đã ghi nhận là CONFIRMED; chưa có căn cứ cho quy trình hoàn tiền chờ duyệt đầy đủ qua UI.
- Nguồn thay đổi làm thu hồi/thay thế khá rộng: một số thao tác không làm đổi S/N vẫn vô hiệu hóa bản cũ; import nguồn thu hồi theo holder/issuer. Không tuyên bố chỉ vô hiệu hóa đúng cohort bị thay đổi hoặc tự cấp lại.
- Ràng buộc role/trust là allowlist cố định và registry cục bộ trong một backend chung. Hệ thống không phải mô hình nhiều bên độc lập hoàn toàn hoặc mạng trust tùy ý.
- Quyết định mới có recheck hiệu lực, nhưng không chạy lại toàn giao thức và không tự đảo quyết định đã lưu sau một lần thu hồi về sau. Đây là phạm vi xử lý hiện có, không nên thay bằng tuyên bố “quyết định luôn tự cập nhật theo trạng thái mới nhất”.
- Các quan hệ DB quan trọng chưa phải tất cả đều có FK/unique/check ở DB; một số dựa vào handler và row lock. ERD phải thể hiện đúng loại bảo đảm.

**Chưa đủ căn cứ kết luận:**

- Activation/policy/circuit được runtime hiện tại chọn; quyền DB thực tế đã provision.
- Toàn bộ payload/response/URL/log của một lượt chạy mới không chứa bí mật; chưa thu thập traffic mới trong đợt này.
- Hai luồng tiếp tục hoạt động qua UI vào ngày rà soát; chỉ có mã và kết quả lịch sử.
- Tính đúng của hình chưa được chèn; độ an toàn production, ceremony độc lập, audit mật mã hay độ tin cậy ngoài đời của nguồn.

Không phát hiện căn cứ để gọi các công thức ngưỡng chính trong Chương 2 là sai: cả nhóm khách hàng và doanh nghiệp đều được circuit v2 hỗ trợ. Vấn đề chủ yếu là độ chính xác của đặc tả, phân tầng kiểm tra, phạm vi UI và giới hạn bằng chứng.

## 8. Dấu vân tay nguồn đối chiếu

SHA-256 của 47 tệp trọng yếu được lấy trong quá trình rà soát và tính lại sau khi viết hai tài liệu: không tệp nào thay đổi. Kiểm tra liên kết nội bộ xác nhận tệp đích tồn tại và số dòng tham chiếu hợp lệ. Kiểm kê git cuối có 550 tệp untracked, tăng đúng hai tài liệu mới so với 548 ban đầu; git diff --name-only không có kết quả vì repository chưa có tracked file. Kết quả diff rỗng riêng nó không được dùng làm bằng chứng toàn bộ source bất biến.

Đây là định danh nội dung working tree, không phải commit hay xác nhận chạy thử. Đường dẫn trong bảng tương đối với E:\zkp-ecommerce.

| Tệp | SHA-256 |
| --- | --- |
| circuits/loyalty_combined_v2.circom | a307a2a4c2d17bfd485f7e745325598bd2d238e666031ac8ae2081c13ca1334e |
| circuits/business_reconciled_v2.circom | c54ff1f8df0dff4e3fb5bad8046af6d08be674f0ee7ecf6df6afb7d5733a902f |
| circuits/lib/checks.circom | 7185d991843a72065f8278403a82922753cfcc6283aa46d6c1ff295373294bec |
| circuits/lib/domains.circom | 8728cf97533bdcb21709f0d0952f4535cb145cffaca7cf32e5a5ff666d644c94 |
| circuits/lib/domains_v2.circom | 58cbda370974aa1aad0ea510aadc33968ad7af947963f15f717b72fee3e58696 |
| packages/crypto-node/protocol.mjs | e13586fd71cfd6a8a70262a0aa7b3c38b6727da0735aaad8350b13192f6e912c |
| packages/crypto-node/protocol-v2.mjs | 8f96c6a20877f3842b56fe6dae04bf49526be7c262d44afbd5deeb4d5b5a51a4 |
| packages/crypto-node/rpc.mjs | 7d010860778ba968599a47a44951c524971d770d0d72f0f8812673346432dc32 |
| apps/api/app/data_rules.py | ee3d156a091aaa64b8bb17ab7e233ae5f0c75a36f4998bfe7f1acc27fb521142 |
| apps/api/app/data_rules_v2.py | f6555c83939caffc1aa47d18a99a0c1f904ae087d4b1f27fbdf531893d91d7bf |
| apps/api/app/runtime_v2.py | 19aa3fca8e9d4e8c63b02c9629faddab9e665852d7ccc770e92bb9e3e16601df |
| apps/api/app/protocol.py | 4c8b4b4a0d0504894652e55de80d7563191b350188f317e3e3c65b77420bb1c7 |
| apps/api/app/issuance.py | 4b0278deacdf2079b9cb7f838c305ca80899a93c42963cc57bf555bdc4275878 |
| apps/api/app/verification.py | fe118e3ba40e54660103e7b54eca524932f4ab18d06ab317a8fc6b14a478a2ee |
| apps/api/app/circuit_registry.py | 8d92023a728d4e4140164e9f2970957786795e689d9c81e0362ba380f0ab2593 |
| apps/api/app/commerce.py | 1353c246ee239d54dc18ac9d25cd858b18dd990ade262cad25d95d27451b6bac |
| apps/api/app/business.py | 34e10816b4e9e334be2fb2da5ea2ff57007585237362a27ac62577bf882d11db |
| apps/api/app/product_acceptance.py | 4c0adeec78d55fda3256feedf061ba9d0381d3d80d4a27c97648c2e7606a1d39 |
| apps/api/app/sources.py | b847e9f1784fd1e0723fd6fb3a14271231210a3e3ac0e483bd3a6af92af73669 |
| apps/api/app/synchronization.py | 8ed86d355512c36aa9baf00021f56939297baa2fa366437686cbed30d4abc4bf |
| apps/api/app/db.py | 3e5e49c69e651ce4e249187f000dc32a7fdff3e803f6770318a2330133e6f65f |
| apps/api/app/commerce_db.py | a24d9bacbe6a6755f4eebeb4fd5bb35d8fe0ac31eb99ff8dc0ed3b42d94fc3b2 |
| apps/api/app/ecosystem_db.py | 739fea7a1ccda5851890a8761aa05ea65f02fbb61e0e3bc5a3fabbc84a7d623a |
| apps/api/app/auth.py | 03082f6098188bdfa9f5b788dfb47e2772a3e5f2f6da48847d8b0573f74ccd22 |
| apps/api/app/main.py | 8bf59fb5ae47e42542d70b1abde17e93cd8ef21c10841890332be4cd3e05df49 |
| apps/api/app/app_boundaries.py | 67b79a9e813867815acd0cf7d4b5876d4fc97c5c9cbc7a3bf2de1952f7ea33ce |
| apps/api/app/handoffs.py | 8af009658887ce86d3c8b04dae1827456111a8f6c56e0fecc5eb6e12ecd749ff |
| apps/api/app/schemas.py | 1ba7dde3dedff2d09e82c78a4c081da6131f9fe776e568bce0d12a286cbe0446 |
| apps/api/app/observability.py | 0644ee90a54f3b5daef14109e0ebe96d1f5187bfc094c4bcf227fbef3617b91b |
| apps/api/migrations/versions/0005_scenarios_v2.py | 783fc272f41df9cda0c75768e184574eac649d10988cdd59a170f56e3279774d |
| apps/web/src/crypto.ts | ee639db8076cc9d2c6aab537d86a22102e0cfde648b4d75d93fde9d77e95bbd9 |
| apps/web/src/vault.ts | d1002bdbb0954424863676c16fcee747ae11124521b35805314f0ea9bfcf0ab3 |
| apps/web/src/proof.worker.ts | 96c20eeb875f2e3f8585d092fbefcacaaa23bf1bc804f1634251aa680ef26f17 |
| apps/web/src/product/WalletPanel.tsx | d717d980e5722ec05903151e0f4ca066012407cebee88ac37bb6c8b433e65fbe |
| apps/web/src/product/BusinessSpace.tsx | d2e09b8d9ec7f47a3a28e4379796d7e119669fe8bc791726bcb766da35293862 |
| apps/web/src/ecosystem/StoreCheckout.tsx | b3176c174b93e3c0c49d2b1315b869d0e26c5b662f572c9fe616784bc97393c3 |
| apps/web/src/ecosystem/WalletLink.tsx | 8cd2be49b2fcece434b3b81f717cb15437162da6fb725de6ac33c9a2f6dd78e5 |
| apps/customer-wallet/src/App.tsx | c6a3b3345fafebbea950d4f12357c2c7b0d57e79880f83acb07dcd4b4e9e8f0c |
| apps/shared/vite-app.ts | 366f78bef35a8ef0dc582947652a8f725261116f68c1a56d025bbfe82ecb00b9 |
| scripts/serve-ecosystem.mjs | a2bfc770c58f8105bf6ab7f81ba0a5c50becfe08a1c7bf258406b677a3cb06cb |
| scripts/provision-role.py | 9ee955ff37e21b6b8d0876367580d2dbb37279cffc4344cdb754c90dfeee3378 |
| fixtures/handover-v2-golden.json | 4e2467bdadb26b0a273874d73eba01e2115acd605d5a0f5b2de24537a00c4a6f |
| tests/test_protocol_v2.py | 735a348b6f23954e564c98848721fcc9c2ff59e21cd4fd85251b462d03d64c65 |
| tests/test_v2_runtime.py | 825a98d920ee22649e49f17017245ffb595f52528e12020949ee7bbe1508254c |
| tests/e2e/v2.spec.ts | db85c64f9b3b4c289e0f1b93a4eb4d641237285e04425355e6733ae7a1594c6b |
| artifacts/loyalty_combined_v2/manifest.json | 2d2c968db474660cdbb7bd08bbd0c258f3a7bf932aeab3c27d421801ce83fc6f |
| artifacts/business_reconciled_v2/manifest.json | 236bea546782e85a367c1bb087924f81249215c39b879e9ead774961ad425446 |

