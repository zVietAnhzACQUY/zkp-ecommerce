# Hai kịch bản v2 — trạng thái hiện hành

Cập nhật03/11/2026: **checkpoint3–5 đã tích hợp và kích hoạt**, sau kiểm thử riêng và backup có kiểm chứng. Runtime API báo protocol2; tám app và legacy HTTP200. Xem [báo cáo nghiệm thu](scenarios-v2-acceptance.md) và [hướng dẫn hai luồng](ecosystem-demo.md).

- Khách hàng: DB commerce → adapter S/N/C/T → chữ ký ABC schema loyalty-combined/v2 → Customer Wallet local Groth16 → policy loyalty-combined-5m-10-5-v2 → Lumi Home áp ưu đãi.
- Doanh nghiệp: hai nguồn DB → manifest/đối soát tập bàn giao → hai chữ ký schema marketplace-ops/v2 và logistics-ops/v2 → ABC Business local Groth16 → policy operations-reconciled-95-3-v2 → Business Partner ghi quyết định riêng.
- Migration0005 bổ sung; giữ nguyên toàn bộ các cột/bản ghi gốc, credential và artifact v1. Kích hoạt không cấp credential tự động:95 đề nghị v1 giữ nguyên,0 đề nghị v2 được tạo bởi activation.
- Kiểm thử:72 pytest PASS;4 Chromium v2/UI PASS gồm hai luồng đầy đủ;6 hành trình Chromium legacy PASS. Circuit v2 không thay đổi, giữ bằng chứng40 witness và proof/tampering đã kiểm từ checkpoint2.
- Legacy tại localhost:5179 vẫn dùng v1. Hai luồng mới ở tám origin dùng v2. Bản v1 không đáp ứng request v2, dù chữ ký v1 còn hợp lệ.
- Nguồn SEED lịch sử thiếu chứng từ chi tiết bị từ chối cấp mới bằng SOURCE_VERSION_REQUIRED; không suy diễn N/C/T. Hạng thành viên cũ vẫn xem được. Hướng dẫn thực nghiệm khách hàng v2 dùng tài khoản mới và giao dịch qua quy trình thật của ứng dụng, không sửa/xóa lịch sử cũ.

Checkpoint1–2: quy tắc hoàn tiền integer/largest remainder, canonical manifest, domain separation và artifact v2 đã kiểm độc lập; kết quả trước đây được giữ trong .local/scenarios-v2 và benchmarks/results/node-v2-independent.json. Trạng thái trước khi tích hợp được lưu tại .local/v2-activation/prior-scenarios-v2-status.md.

Rollback không xóa dữ liệu: `python scripts/configure_v2.py --disable`; pause hai circuit v2 và tắt policy v2, giữ v1 và mọi lịch sử. Bật lại bằng `--enable` chỉ khi artifact hash đúng pin và các kiểm tra đạt. Chi tiết backup/rollback và giới hạn ở báo cáo nghiệm thu.

Hoàn thiện trải nghiệm sau kích hoạt (03/11/2026): tài khoản/địa chỉ hai cửa hàng, điều hướng bám/active, phục hồi đơn và ví, điều kiện ưu đãi từ policy runtime, hạn/trạng thái xác nhận và thao tác thu hồi ABC theo đúng quyền. Chi tiết và kết quả mới: [product-ux-completion.md](product-ux-completion.md). Không thay các checkpoint mật mã đã kiểm chứng.

Thực nghiệm báo cáo (04/11/2026): bổ sung runner ngoài sản phẩm, DB/keys riêng, 29 recipe nguồn dùng chung cho replay/adapter/snapshot/issuance/UI; 34 mẫu Chromium v2 (gồm warm-up), raw CSV/JSON và đối chứng RAM bằng chữ ký thật. 68 quan sát từ chối/atomicity, VK sai cùng số signals và bằng chứng privacy đã khử nhạy cảm. Không sửa nghiệp vụ/artifact hoặc tạo issuance v2 trên DB hiện hữu. Xem [báo cáo, phương pháp và giới hạn](experiment-v2-report.md); các số Node cũ vẫn giữ đúng phạm vi cũ.
