# Phạm vi tiết lộ trong thực nghiệm v2

Tài liệu này mô tả dữ liệu và giới hạn của giao thức hiện hành. Kết quả quan sát cho từng lượt nằm trong `experiments/results/<run>/privacy-observation.json` và `log-inspection.json`. Không suy ra an toàn tuyệt đối từ một lượt Network hoặc từ việc JSON không có một tên trường.

| Bên | Dữ liệu biết/giữ | Giới hạn |
| --- | --- | --- |
| Holder khách hàng | s, U, opening/r; S/N/C/T và nguồn/đơn thuộc mình; credential và mật khẩu/backup ví | s được tạo ở Worker, vault mã hóa trong IndexedDB. Không coi đây là chống XSS, browser extension hoặc chủ máy bị xâm nhập. |
| ABC Issuer | Các đơn/dòng hàng/thu tiền/hoàn tiền ABC của Holder, S/N/C/T, U, r và commitment/metadata do mình cấp | Issuer vốn biết aggregate; có thể liên kết với Verifier nếu thông đồng. Không tuyên bố ZKP giấu nguồn trước Issuer. |
| Holder doanh nghiệp | Hai bộ nguồn, T/C/Hₒ/Hₗ/D, manifest và r của hai gói, s/U, hồ sơ tự chia sẻ | Có đủ hai gói đúng kỳ/context mới dùng được. |
| Order Data Issuer | Nguồn đơn, T/C/Hₒ, danh sách bàn giao, business/U/kỳ/cohort/rules/reconciliation digest | Vai trò API không có report D của Logistics; điều đó không làm nguồn ngoài đời trở nên đáng tin tự động. |
| Logistics Issuer | Nguồn giao hàng đã nhập, Hₗ/D, danh sách đối soát và context/digest | Bộ thực nghiệm nhập toàn cohort, nên T có thể đếm từ danh sách; không tuyên bố T bí mật trước Logistics. |
| Lumi Home / Business Partner khi xác minh | Request/challenge/policy và phiên bản; proof, public signals, một/hai envelope + chữ ký, trạng thái nguồn và receipt | Không nhận s/r/opening hoặc raw S/N/C/T/H/D qua giao thức trình. Backend vẫn cần source trust/status/context và exact-match. |
| Lumi Home khi mua hàng | Sản phẩm/giá/ưu đãi/địa chỉ/phương thức và đơn ở chính Lumi Home, thông tin đăng nhập cần thiết | Đây là dữ liệu giao dịch được chia sẻ có mục đích, không được gọi là “không tiết lộ dữ liệu”. Không tự có quyền đọc đơn/chi tiêu ABC. |
| Business Partner xét hồ sơ | Profile, tên/liên hệ/business ID, kỳ, mục đích, kết quả xác minh và quyết định riêng | Không ghi số liệu riêng vào các trường mô tả tự do. Profile được chia sẻ có chủ đích. |
| Hạ tầng/OS operator | Process/API/DB/keys và dữ liệu theo quyền vận hành máy | Các tổ chức mô phỏng cùng hạ tầng; không có bảo đảm tách biệt vật lý hay chống OS admin. |

## Ý nghĩa phần công khai

Loyalty public signals: B, U, C_L, metadata field, minimum_spending, minimum_completed_orders, maximum_cancellation_bps, q. Business: B, U, C_M/C_G, hai metadata fields, các ngưỡng/minima, q. Thứ tự chính xác được lấy từ manifest đang pin, không đoán theo tên biến.

q là hash của request gồm nonce/audience/policy/context/session binding. B phụ thuộc bí mật và q. Thay challenge không làm U, commitment, attestation ID hoặc chữ ký trở nên không liên kết. Metadata còn chứa issuer/key/schema, subject_binding, business ID (B2B), kỳ/cut-off, cohort/reconciliation digest, thời hạn và status entry. Dùng lại cùng envelope/commitment/chữ ký hoặc context/digest có thể liên kết các lần dùng; các ngưỡng và kết quả đạt cũng tiết lộ một predicate. Không tuyên bố unlinkability hoặc không suy đoán được thông tin.

## Cách kiểm tra bằng chứng

1. Quan sát request và response thật ở hai origin Verifier cùng `/api/presentations`. Chỉ xuất method, route đã thay ID, tên query và schema/type/độ dài; không xuất giá trị URL, headers, cookie/token, body thô hoặc HAR.
2. Kiểm tra đệ quy các object/array. Payload trình có allowlist ở root, signed envelope và metadata; exact public signals được backend kiểm theo request và manifest. Kiểm ý nghĩa các trường, thay vì chỉ tìm chuỗi `spending`.
3. s/r thực tế được giữ trong RAM của harness để tìm literal, URL encoding và base64 trong trao đổi được quan sát và log riêng. Không ghi tập giá trị tìm kiếm ra report. Các số nhỏ hoặc bằng ngưỡng có thể trùng giá/flags/counts công khai: không dùng so chuỗi toàn cục để chứng minh bí mật của chúng, mà kết hợp provenance/schema và kiểm quyền API.
4. Canary có entropy cao gửi trong trường lồng nhau không được schema cho phép phải nhận 422 và không được phản chiếu trong response hoặc log. Đây là kiểm tra sanitization lỗi, tách biệt với trao đổi bình thường.
5. Đọc các log thực sự sinh trong lượt thực nghiệm; chỉ xuất số lượng, kích thước/hash tên file và số hit. Code review bổ sung xác nhận audit chỉ ghi action/ID, response lỗi schema không echo input, server không bật access log chứa URL query/body.

Các ca từ chối quyền đọc nguồn/credential phía Verifier được kiểm riêng. Nếu không có hit, kết luận chỉ là **không quan sát thấy giá trị riêng/trường ngoài hợp đồng trong phạm vi đã ghi nhận của lượt đó**. Không bao gồm packet capture, proxy hệ thống, crash dump, log của OS/Docker/browser extensions, kiểm thử XSS/side channel hoặc audit độc lập. Loopback HTTP hiện có không phải một phép đo bảo mật HTTPS triển khai thực tế.

Đầu vào và aggregate hư cấu của bộ thực nghiệm được công bố để tái lập. Người có bộ dataset có thể biết trước các số đó và liên kết theo case ID; việc này không phải phép thử tính bí mật của dữ liệu đã công bố. Quan sát Network kiểm giao thức có gửi trực tiếp số liệu/opening/secret hay không trong luồng được chạy. Không dùng kết quả tìm chuỗi để thay cho một chứng minh zero-knowledge hoặc phân tích mật mã độc lập.
