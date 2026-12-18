# Kết quả kiểm tra lại hai kịch bản ngày 10/11/2026

## Kết luận và nguồn bằng chứng

Hai kịch bản đã hoàn thành năm lượt kiểm thử giao diện độc lập mỗi kịch bản trong môi trường thử nghiệm trên một máy. Mỗi lượt dùng một cơ sở dữ liệu thử riêng, không phải đọc lại cùng receipt. Kết quả đủ để ghi nhận khả năng lặp lại của hai luồng trong điều kiện đã thử; chưa đủ để kết luận ổn định production.

Báo cáo này được tổng hợp bằng cách đọc trực tiếp các bằng chứng đã có trong repository ngày 10/11, không phải một đợt chạy E2E mới của lượt tổng hợp. Nhật ký E2E ghi khoảng 08:25–08:30, múi giờ +07:00. Tại lần tổng hợp, GET `http://127.0.0.1:8019/api/health` gặp URLError: chưa xác nhận hệ thống hiện đang chạy. Nhật ký runner ghi đã khôi phục API sau đợt thử; kết quả lịch sử đó không thay thế kiểm tra trạng thái hiện tại.

Nguồn chính:

- [Danh sách năm lượt và cơ sở dữ liệu](../.local/recheck-20261110/e2e/runs.json).
- Mỗi thư mục `../.local/recheck-20261110/e2e/run-1` đến `run-5` có `results.json`, `test.log`, `stages.jsonl`, `timings.jsonl` và ảnh thao tác.
- [Mã phép thử đã thực thi](../.local/recheck-20261110/e2e/v2.spec.ts), [mã runner](../scripts/recheck-e2e-20261110.py).
- [Bộ thực nghiệm bổ sung](../experiments/results/20261110-081532-feac3c/summary.md), [trạng thái hoàn tất](../experiments/results/20261110-081532-feac3c/run-status.json).
- [Đối chiếu giao thức và Chương 2](chapter-2-protocol-recheck.md).

Đây là tài liệu kiểm chứng kỹ thuật. Không đưa số lượng test hoặc nhật ký công cụ nguyên dạng vào phần trình bày học thuật.

## Kịch bản khách hàng

Cả năm `results.json` ghi hai test đạt, không skipped, unexpected hay flaky. Trong cả năm `stages.jsonl`, presentation khách hàng dùng `loyalty_combined_v2`, có tám public signals, nhận `VERIFIED` và `benefit_applied=true`.

Phép thử chuẩn bị chín đơn qua API nghiệp vụ; đơn tiếp theo được đặt và xử lý trên giao diện ABC. Vì vậy không mô tả rằng toàn bộ lịch sử mua hàng được nhập thủ công qua UI. Sau đó phép thử thực hiện đề nghị xác nhận trong Customer Wallet, duyệt tại ABC, nhận xác nhận, mở yêu cầu từ thanh toán Lumi Home và tạo proof tại ví. Nhật ký ghi Worker được tạo từ origin Customer Wallet.

Phép thử kiểm tra thông điệp giả từ ví không đủ làm áp ưu đãi; mô phỏng mất phản hồi sau khi gửi presentation; quay lại trang thanh toán và tải lại trang để đọc kết quả Backend. Assertion kiểm thông báo áp ưu đãi, khoản giảm 59.000 VND và đặt đơn tổng 561.000 VND thành công. Đây là bằng chứng tạo đơn; không tự suy rằng đơn Lumi Home đã thanh toán.

Các nhánh giao diện còn kiểm yêu cầu hết hạn bằng đồng hồ trình duyệt giả lập và xác nhận bị thu hồi: thông báo xuất hiện, nút chứng minh bị khóa. Nhánh hết hạn UI này cần phân biệt với kiểm thời gian thực ở Backend.

## Kịch bản doanh nghiệp

Cả năm nhật ký ghi chốt manifest, đối soát logistics, hai lần duyệt phát hành riêng, tạo hồ sơ, tạo yêu cầu và presentation `business_reconciled_v2` với 11 public signals. Backend trả `VERIFIED`; `benefit_applied=false` là đúng vì đây không phải giao dịch ưu đãi khách hàng.

Ví được mở trong ABC Business; Worker ghi nhận origin ABC Business. Phép thử kiểm thiếu một xác nhận thì không thể đồng ý chứng minh, sau đó nhận đủ hai bản và tiếp tục. Hai envelope phải có cùng reconciliation digest.

Sau xác minh, Business Partner ghi quyết định riêng. Nhật ký ghi `/decision` trả `APPROVED`. Bản test thực thi bổ sung assertion ABC Business cập nhật hồ sơ và thấy đúng lý do quyết định đã lưu; có ảnh `business-holder-decision.png` trong từng thư mục lượt. Vì vậy kết quả vượt quá bước proof hợp lệ, đã kiểm cả quyết định nghiệp vụ và theo dõi từ Holder.

## Dữ liệu biên, sửa dữ liệu và quyền truy cập

[Kết quả bổ sung API](../.local/recheck-20261110/supplemental-api.jsonl) có 27 quan sát, đều ghi `passed=true`. Các ca gồm đảo thứ tự signals, proof hợp lệ theo ngưỡng yếu hơn nhưng Backend từ chối, đổi operation/verifier/policy/tham số, Holder từ chối, thay giỏ sau yêu cầu, thiếu một xác nhận B2B, chữ ký hợp lệ nhưng sai doanh nghiệp hoặc cutoff, và chặn quyết định mới sau khi bằng chứng bị thu hồi (`EVIDENCE_NO_LONGER_VALID`, HTTP 409). Ca quyết định mới bị chặn không chứng minh rằng quyết định cũ tự đảo.

[Biên thời gian](../.local/recheck-20261110/time-boundaries.json) ghi tám quan sát đạt: đầu kỳ được tính, trước đầu kỳ và đúng cuối kỳ bị loại, hoàn tất sau cutoff chưa đóng góp, hoàn tiền đúng cutoff được tính nhưng sau cutoff không tính, lùi năm lịch tại ngày nhuận và biên tháng doanh nghiệp với cutoff cuối kỳ cộng 14 ngày. Đây là phép thử quy tắc dữ liệu, không phải tám hành trình UI.

[Bộ thực nghiệm](../experiments/results/20261110-081532-feac3c/summary.md) phân biệt 29 ca nguồn, 29 ca UI và 68 quan sát đối kháng/atomicity. Khi dùng trong báo cáo, tra từng hàng ở `source-observations.json`, `ui-observations.json`, `adversarial-observations.json`; không gộp số đếm này thành số lượt E2E độc lập. Bộ ca bao gồm ngưỡng S/N, tỷ lệ hủy, hoàn hàng/phí, tỷ lệ giao, minima và cùng số lượng nhưng khác tập mã bàn giao.

Một số ca doanh nghiệp dưới minima hiện cho thông báo tạo proof chung. Cần mô tả là Holder không tạo được proof theo yêu cầu khi chưa có POST presentation, không ghi Backend đã nhận và từ chối proof. Việc kiểm trạng thái khi nhận xác nhận vào ví cũng không được mô tả như thay thế kiểm trước sử dụng và tại Backend.

## Công thức và artifact

[Bằng chứng biên dịch và artifact](../.local/recheck-20261110/source-artifact.json) ghi R1CS/WASM/symbol map biên dịch lại khớp bộ hiện có, zkey khớp R1CS và verification key xuất từ zkey khớp. Lần tổng hợp đã tái tính SHA-256 toàn bộ dependency được ghi trong tệp này: không thấy sai khác. Điều này chỉ xác nhận các dependency mạch được ghi nhận, không xác nhận toàn bộ mã ứng dụng không đổi từ lúc E2E chạy.

[Kiểm mật mã](../.local/recheck-20261110/crypto-report.json) ghi proof Groth16 thật, golden digest xuyên ngôn ngữ và sửa từng public signal. Công thức commitment, B và thứ tự 8/11 signals khớp tài liệu đối chiếu. O trong báo cáo tương ứng M trong code. B là phần tử trường ràng buộc Holder với yêu cầu, không phải bit đạt điều kiện. Ed25519, đối soát tập mã, thời hạn và quyền truy cập nằm ngoài circuit.

Chương 2 cần giữ các công thức hiện có và làm rõ cách mã hóa/hash/chữ ký theo [tài liệu đối chiếu](chapter-2-protocol-recheck.md). Bảy vị trí hình còn thiếu trong bản Word được tài liệu đó ghi nhận; lần tổng hợp này không sửa Word.

## Quyền riêng tư và phạm vi quan sát

[Quan sát mạng](../experiments/results/20261110-081532-feac3c/privacy-observation.json) ghi không có vi phạm trong phạm vi bộ thu. Presentation gồm `request_id,circuit_id,attestations,proof,public_signals`; chuyển giao opening riêng cho Holder phải được phân biệt với presentation cho Verifier. Các phép kiểm truy cập Verifier vào dữ liệu thành viên, đơn nguồn, delivery và báo cáo doanh nghiệp trả 403/404 như mong đợi.

[Kiểm log](../experiments/results/20261110-081532-feac3c/log-inspection.json) ghi không thấy giá trị canary riêng hoặc khóa JSON bị cấm trong ba tệp log được quét. Đây không phải kiểm toán mọi log của hệ điều hành hay hạ tầng mạng. Bộ thu có kiểm hình dạng đệ quy, giá trị bí mật entropy cao, URL/base64 và đối chứng; giá trị nhỏ trùng ngưỡng cần phân tích nguồn trường, không thể kết luận chỉ bằng tìm chuỗi.

Verifier vẫn biết metadata, chủ thể ràng buộc U, chính sách, kỳ, commitment và kết quả. Không viết “không tiết lộ bất kỳ thông tin nào”. Issuer vẫn biết dữ liệu nguồn và randomness mình phát hành.

## Hiệu năng và giới hạn sử dụng số liệu

Dùng [bảng đo thực nghiệm](../experiments/results/20261110-081532-feac3c/summary.md) cùng `environment.json`, `software.json`, `browser-samples.jsonl` và dữ liệu warm-up của chính bộ đó. Không trộn với timing E2E: E2E đo từ đồng ý đến phản hồi, còn bộ thực nghiệm có mốc claim đến acceptance và phân tách artifact/witness/prove. `handler_verify_ms` hoặc crypto RPC không phải thời gian pairing thuần.

Bộ đo browser có năm mẫu cold và một mẫu warm mỗi kịch bản; median/p95 dùng nearest rank. Với năm mẫu, p95 là mẫu lớn nhất; một mẫu warm chưa đại diện phân bố hiệu năng. Ba lần fullProve trong crypto-report là phép đo Node riêng, không phải proof trên điện thoại. Viewport 390×844 chỉ là giao diện thu nhỏ trên cùng máy.

## Việc còn lại trước bảo vệ

Khởi động đúng dịch vụ dự án và thực hiện một lượt trình diễn trên cấu hình sẽ sử dụng trước hội đồng; hiện API không truy cập được nên chưa xác nhận bước này. Không reset cơ sở dữ liệu hay đổi cổng để che lỗi. Chọn ảnh thực tế đúng từng giai đoạn cho Chương 3, phân biệt proof, ưu đãi, tạo đơn, thanh toán và quyết định hợp tác. Hoàn thiện bảy hình Chương 2 và kiểm trình bày Word riêng. Không có thay đổi circuit, policy, khóa, trusted setup hoặc logic sản phẩm trong lần tổng hợp này.
