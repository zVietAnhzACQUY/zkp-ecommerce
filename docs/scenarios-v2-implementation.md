# Triển khai hai kịch bản v2 — trạng thái làm việc

Đặc tả ngày03/11/2026 thay thế điều kiện Gold đơn thuần bằng S/N/C/T và bổ sung Hₒ/Hₗ cùng manifest bàn giao. Repository ở master, chưa có commit nguồn; toàn bộ mã đang untracked từ các giai đoạn trước. Đã ghi inventory SHA256 tại .local/scenarios-v2/source-baseline.json. Không reset/seed DB đang dùng, không ghi đè artifact v1.

## Khảo sát và ảnh hưởng

v1 loyalty_threshold_v1 mở Poseidon(domain,U,spending,r,m), chỉ kiểm spending>=minimum_spending. Public order B,U,C_L,m_L,minimum_spending,q. Backend cũ tính chi tiêu nhưng chưa có N/C/T trong commitment/circuit. Quy tắc nguồn cũ thiếu dấu thời gian hoàn tất/thu tiền và phân bổ dòng/fee đủ rõ để suy ngược snapshot v2; không tự chuyển lịch sử này thành bằng chứng v2.

v1 business_operations_v1 mở marketplace(domain,U,t,c,r,m) và logistics(domain,U,h,d,r,m). Public order B,U,C_M,C_G,m_M,m_G,delivery_min_bps,cancel_max_bps,min_total,min_shipped,q. Đã có range/count/ratio constraints; chưa có Hₒ trong commitment marketplace. Đối soát hiện tại kiểm các ID cohort có mặt ở Logistics, chưa buộc hai tập bàn giao bằng nhau. Cohort digest hiện có chưa phải reconciliation digest.

Các điểm phụ thuộc version: issuance.py ISSUERS/layout/metadata, verification.py META/SCHEMAS/public vector, commerce.make_request, policy registry, circuit_registry.py/seed/migrations, proof.worker.ts, crypto-node RPC/protocol, build/publish/backup/benchmark scripts, WalletPanel và màn hình nguồn. Handoff và transaction acceptance phải giữ nguyên. Gói cũ tiếp tục lưu v1, chỉ được dùng với chính sách v1; không thêm thuộc tính bằng cách sửa gói đã ký.

## Thứ tự triển khai

1. Module quy tắc nguồn v2 thuần hàm, phân bổ integer/largest remainder, ledger hoàn tiền, manifest bàn giao và golden vectors. Nguồn thiếu bằng chứng phải bị từ chối cấp v2.
2. Hai circuit/version mới, domain riêng; artifact v2 trong thư mục mới; kiểm witness, proof, signal tampering và pin hashes. Không tự đăng ký ACTIVE trước khi API/Wallet hoàn tất.
3. Migration additive, adapter nguồn, issuance/versioned trust, request/public signals và verification v2; không thay nghĩa enum hay sửa bản ký v1.
4. Wallet local prover/consent, UI phân biệt thành viên và ưu đãi; tên mới Lumi Home ở cấu hình hiển thị chung.
5. Browser E2E hai luồng, network/schema/authorization review và benchmark v2 riêng.

Không coi các checkpoint chưa hoàn tất là sản phẩm đã nghiệm thu. Trạng thái thực thi được cập nhật theo bằng chứng thực tế.


## Checkpoint3–5 đã thực hiện —03/11/2026

Backend ở runtime_v2.py, migration0005, configure_v2.py và các nhánh version trong issuance/verification/commerce/business. Đã kiểm adapter từ đơn DB thực và hai tập bàn giao từ source DB, kể cả hai tổng bằng nhau nhưng tập mã khác nhau. Snapshot không còn chỉ là fixture thuần hàm. Policy v2 được pin cứng theo ID và tham số; request và acceptance giữ exact-match/audience/session/nonce/transaction/idempotency.

Wallet nhận/kiểm Ed25519 v2 và chọn đúng schema/circuit; tạo proof trong Worker; hỗ trợ gói cũ, yêu cầu cấp mới, handoff và mất phản hồi. Cấu hình tên hiển thị dùng chung hiện là Lumi Home. Không đổi origin hay ID đã ký.

Các lệnh thực thi và bằng chứng cuối: scenarios-v2-acceptance.md. Kích hoạt0005 đã có backup trước/sau, đối chiếu mọi bản ghi/cột gốc, kiểm registry và health runtime. Không chạy lại ceremony v1/v2 đã kiểm chứng, không seed lên DB hiện hữu.
