# Nghiệm thu checkpoint3–5 và kích hoạt v2

Ngày03/11/2026. Hai luồng v2 đã chạy xuyên suốt qua UI trên DB/keys kiểm thử riêng, dùng Ed25519, Poseidon, Groth16 và verification thật. Sau đó đã backup, migrate và kích hoạt v2 trên DB dự án hiện hữu. Không chạy test/seed vào DB trình diễn; không tạo lại credential hàng loạt, commit, push hoặc deploy.

## A. Đã triển khai

- Migration0005 bổ sung registry.protocol_activation, source.reconciliations_v2, commerce.fee_refunds_v2 và source.issuances.protocol_version mặc định1. Không rewrite envelope/chữ ký/metadata cũ.
- runtime_v2.py đọc đơn, dòng hàng, timeline, thu tiền và hoàn tiền từ DB commerce. Phân bổ ưu đãi rồi hoàn tiền hàng theo largest remainder và thứ tự(at,id), integer VND. Refund row cũ có nghĩa tiền hàng theo hợp đồng API cũ; khoản phí mới lưu ledger riêng. Có API/UI hoàn riêng phí; không giảm S/N.
- Bàn giao: adapter nguồn có contract handover_at là sự kiện bàn giao thực tế; tạo manifest v2 và đối soát hai tập mã chính xác. Mỗi lần cấp đọc lại DB nguồn và digest, không tin trạng thái đối soát cũ nếu nguồn không còn khớp. Order Data ký T/C/Hₒ, Logistics ký Hₗ/D, cùng reconciliation digest trong metadata được ký và hash vào commitment.
- configure_v2.py tạo thêm3 khóa theo schema v2 và pin hai manifest, hai policy v2. Không thay issuer/verifier IDs hoặc khóa v1. Bật/tắt có phạm vi DB dự án và DB test; --disable không cần đọc artifact để vẫn dừng được v2 khi artifact hỏng.
- Issuance, request và verification phân nhánh v1/v2; metadata/format/key scope/policy version đúng; exact expected public signals; expiry/revocation/session/audience/context/replay; cùng transaction acceptance/idempotency. V1 có chữ ký hợp lệ vẫn không trả lời request v2.
- Wallet kiểm gói Ed25519 v2, chọn đúng schema và kỳ, tạo proof trong Worker. Consent khách hàng có đủ ba điều kiện; B2B có hai attestation cùng context/digest. Giữ popup/same-tab, từ chối, backup mã hóa và khôi phục sau mất phản hồi.
- UI phân biệt Gold theo chi tiêu với chương trình kết hợp, hiển thị số liệu riêng đúng chủ thể, đề nghị cấp lại gói cũ và trạng thái nguồn chưa đủ. Portal nguồn hiển thị Hₒ, số liệu xác nhận và đối soát. Brand dùng chung là Lumi Home; origin/port/route/ID không đổi.

## B. Đã kiểm thử độc lập và tích hợp

| Lệnh/kiểm tra | Kết quả thực tế |
| --- | --- |
| python -m pytest tests -q --tb=short | 72 PASS; một deprecation warning Starlette/httpx có sẵn |
| python -m pytest tests/test_v2_runtime.py -q | 3 PASS; có cả DB adapter/real proof/acceptance và disable không đổi lịch sử |
| python scripts/check_migrations.py | PASS0001→0005 trên DB tạm;14 bảng commerce |
| npm run apps:build | TypeScript + build8 frontend PASS |
| npm run web:build | TypeScript + build legacy PASS |

Không chạy lại ceremony/circuit tests đã kiểm chứng vì circuit không đổi. Giữ kết quả checkpoint2:40 witness/R1CS cases, real proof và tamper từng public signal; manifest/file integrity vẫn được kiểm tra khi cấu hình v2.

Test runtime tạo10 đơn qua API nghiệp vụ thật trong DB test, xử lý thu tiền/trạng thái, đọc adapter DB, kiểm S=6.900.000,N=10,C=0,T=10. Hoàn riêng phí giữ S/N; hoàn đủ hàng giảm S/N, giữ C/T. Có ca chữ ký v1 thật không đáp ứng v2, sai phiên, sai public input/q, hết hạn request/credential, thu hồi, replay và idempotent retry. Ca DB hoán đổi hai mã bàn giao giữ tổng bằng nhau vẫn bị từ chối. Ca hai digest khác nhưng mỗi envelope có chữ ký hợp lệ/được đăng ký vẫn bị từ chối. Các dữ liệu adversarial này chỉ tồn tại trong DB/keys test rồi được dọn.

## C. Đã chạy E2E

Lượt cuối:

```powershell
$env:ZKP_V2_TEST='1'
$env:ZKP_NO_RESTORE='1'
.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/v2.spec.ts tests/e2e/ecosystem.spec.ts --grep 'V2 source|V2 reconciled|Catalog URL|Authenticated application'
```

**4 PASS, exit0,1,5 phút**: hai luồng đầy đủ, catalog/responsive/keyboard và các route theo quyền của tám app. Luồng khách chuẩn bị9 đơn qua API commerce trong DB test; đơn thứ10, nhân viên xử lý, snapshot preview/duyệt, nhận vào ví, consent, local proving, Lumi Home acceptance/áp ưu đãi/đặt đơn qua UI. Có giả lập mất phản hồi sau backend commit rồi reload phục hồi kết quả. Luồng B2B đi qua4 origin, freeze→reconcile→hai chữ ký→hai gói→request→proof→receipt→quyết định riêng.

Lượt hồi quy legacy riêng: **6 PASS, exit0,1,6 phút**, gồm insufficient eligibility, cả hai proof journey nghiên cứu, hai product journey và encrypted vault reload/backup/tampering. Không gán kết quả legacy cho v2.

Bằng chứng: .local/v2-activation/final-v2-ui-results.json, v2-e2e-results.json, legacy-e2e-results.json và screenshot Partner checkout/B2B. Không lưu HAR hoặc private opening/witness vào báo cáo. Presentation request được kiểm thiếu các field riêng S/N/C/T/Hₒ/Hₗ/D/r/opening; role/response tests chặn Partner đọc membership/đơn ABC, Business Partner đọc report; case receipt không chứa bộ đếm. Rà đường dữ liệu: private deliveries chỉ Holder; verifier chỉ dùng envelope/signature/proof/public signals; safe_result không serialize witness; logs chỉ route/status/duration và audit code/ID. Network inspection chỉ chứng minh các trao đổi đã quan sát, không thay thế mọi bảo đảm bên ngoài phạm vi test.

## D. Backup và kích hoạt thực tế

1. Chụp hash-only baseline của toàn bộ cột/bản ghi gốc; không lưu nội dung bản ghi/secrets.
2. Backup trước migration: zkp_restore_check_aefe5f9747f2, restore39 bảng khớp, phục hồi3 khóa ký và24 artifact files kiểm hash. Giữ DB restore riêng để đối chiếu.
3. Chạy alembic upgrade head →0005, provision-role.py, configure_v2.py --enable. Không chạy bootstrap/upgrade/seed.
4. preserve_existing_data.py compare xác nhận mọi bản ghi/cột gốc ở38 bảng nghiệp vụ giữ nguyên; chỉ cho phép thêm. alembic_version là thay đổi schema dự kiến nên kiểm riêng. Các cột mới không được dùng để che việc thay nội dung cũ.
5. Backup sau kích hoạt: zkp_restore_check_06fb3f75a1f7, restore42 bảng khớp; phục hồi cả6 khóa và24 artifact files.
6. Runtime registry: hai circuit ACTIVE version2, ba schema/key scopes đúng, hai policy enabled/version2/params đúng.95 đề nghị v1 giữ nguyên;0 đề nghị v2 được tạo bởi activation. API thực tế /api/apps/protocol trả version2; /api/health, legacy và tám app HTTP200.

Bằng chứng cục bộ tại .local/v2-activation/{before.json,preservation-result.json,runtime-registry.json,runtime-health.json} và các restore-report.json trong .local/backups. Backup secrets mã hóa cần KEY_PASSPHRASE cũ giữ riêng. Không công khai dump/keys hoặc đưa vào Git.

Trong lần mở lại server đầu, automatic approval review báo hết usage nên lệnh không được thực thi. Sau khi người dùng yêu cầu tiếp tục, mở server được thực thi lại và health đã kiểm thành công. Không bypass approval check.

## E. Rollback không xóa dữ liệu

```powershell
.venv\Scripts\python.exe scripts/configure_v2.py --disable
```

Tắt activation, policy v2 và pause circuit v2; giữ v1, khóa, manifests, lịch sử, requests và credential. Các request/receipt v2 không tiếp tục được acceptance khi policy/circuit đã tắt. Khi hết sự cố, kiểm pin/hash, chạy --enable để bật lại. Không down -v, reset DB, downgrade phá schema, thay khóa hoặc restore đè DB hiện hữu. Lưu backup vào DB mới khi cần điều tra/phục hồi. Rollback đã được kiểm trong DB test với dữ liệu đã phát hành.

## F. Giới hạn và phần chưa kiểm chứng

- Luồng v2 end-to-end được kiểm trong DB test. Trên DB hiện hữu chỉ kiểm migration/config/health và tính toàn vẹn, không tạo đơn/proof/credential trình diễn để làm test.
- Lịch sử SEED khách hàng thiếu dòng hàng/payment timestamps không được suy diễn. Chúng giữ nguyên và có thể ngăn cấp v2 cho account đó. Chưa có công cụ tự phục dựng chứng từ lịch sử; dùng dữ liệu mới đủ chứng từ hoặc quy trình bổ sung nguồn được thiết kế/kiểm tra riêng. Không dùng Gold cũ thay thế điều kiện v2.
- Đối soát manifest và tổng hợp nguồn ngoài circuit. Circuit chứng minh relation trên aggregate đã ký, không tự tính tổng từ từng đơn hoặc chứng minh equality danh sách ID. Ed25519 kiểm ngoài circuit. Nguồn Order Data nhận ABC không độc lập chứng minh sự thật ngoài đời.
- Dịch vụ và tổ chức mô phỏng, dùng cùng hạ tầng; chưa tích hợp tiền/vận chuyển thật, audit độc lập, physical mobile, full WCAG hay production trusted setup. U/envelope/signature/digest có thể liên kết/suy đoán ngữ cảnh giữa các lần dùng; không tuyên bố unlinkability.
- Adapter hiện đọc nhiều truy vấn theo đơn; chưa có benchmark tải nguồn/DB ở quy mô production. Structured logs không bao gồm private data; không tuyên bố bảo vệ khỏi chủ hạ tầng hoặc máy Holder bị xâm nhập.

## G. Benchmark và hướng dẫn UI

Không thay circuit nên giữ phép đo v2 độc lập checkpoint2: Node22.14.0,2 warmups+10 runs, loyalty3179 constraints / business4350 constraints; raw samples, witness/prove/verify/proof/presentation/artifact size và máy tại benchmarks/results/node-v2-independent.json. Đây là crypto Node độc lập, không phải độ trễ UI/acceptance hoặc mobile. E2E timing smoke riêng tại v2-ecosystem-acceptance.jsonl, không gọi là median benchmark.

Hướng dẫn UI hiện hành, tài khoản,10 đơn đủ chứng từ và thứ tự hai nguồn ở [ecosystem-demo.md](ecosystem-demo.md). Không chạy seed/test vào DB trình diễn hoặc tự cấp lại credential cũ.

Cập nhật thực nghiệm 04/11/2026: đã có bộ đo browser v2 mới, dữ liệu biên từ DB và đối chứng chữ ký hai nguồn. Xem [experiment-v2-report.md](experiment-v2-report.md). Giữ nguyên các số/giới hạn lịch sử ở phần G này; không đổi nhãn Node thành browser hoặc gộp hai phạm vi đo.
