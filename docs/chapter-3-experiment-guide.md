# Hướng dẫn thực nghiệm và chụp hình Chương 3

Ngày kiểm tra: 10/11/2026, Asia/Saigon. Hướng dẫn dùng nhãn giao diện đã được bộ kiểm thử trình duyệt quan sát trong đợt này. Kết quả cụ thể, số lượt, lỗi và phần chưa kiểm chứng nằm trong [scenario-retest-report.md](scenario-retest-report.md). Không xem các thông báo kỳ vọng dưới đây là kết quả của một lượt chưa chạy.

## 1. Mở đúng ứng dụng và chuẩn bị dữ liệu

| Ứng dụng | Địa chỉ | Vai trò/tài khoản trong môi trường thực nghiệm |
| --- | --- | --- |
| ABC Shop | http://abc-shop.localhost:5311 | CUSTOMER; tài khoản khách thực nghiệm riêng |
| ABC Business Portal | http://abc-business.localhost:5312 | `eshop@demo.local` để quản lý đơn/cấp thành viên; tài khoản BUSINESS riêng để giữ hai xác nhận |
| Lumi Home | http://partner-store.localhost:5313 | Cùng tài khoản CUSTOMER, phiên đăng nhập riêng |
| Customer Wallet | http://customer-wallet.localhost:5314 | Cùng tài khoản CUSTOMER, ví cục bộ |
| Order Data Issuer | http://order-data-issuer.localhost:5315 | `marketplace@demo.local` |
| Logistics Issuer | http://logistics-issuer.localhost:5316 | `logistics@demo.local` |
| Business Partner | http://business-partner.localhost:5317 | `partner@demo.local` |
| Platform Administration | http://platform-admin.localhost:5318 | `admin@demo.local`; chỉ chuẩn bị/quản trị |

API gốc: http://127.0.0.1:8019/docs. PostgreSQL dự án: 127.0.0.1:15440. Không dùng localhost:5179 để minh họa v2: đó là giao diện legacy. Không đổi các hostname thành localhost tùy ý vì origin, audience, cookie và app scope được kiểm chính xác.

**Bước 1.** Mở PowerShell tại `E:\zkp-ecommerce`. Nếu dịch vụ chưa chạy, dùng `scripts/start.ps1`; nếu đã chạy đúng, tiếp tục sử dụng. Không chạy bootstrap, upgrade, seed hay circuits build trên DB đang có dữ liệu để chuẩn bị buổi trình diễn.

**Bước 2.** Để tái lập bộ dữ liệu hư cấu riêng và thao tác chụp ảnh, chạy:

```powershell
.venv\Scripts\python.exe experiments/v2/run.py --serve
```

Runner tạo database/khóa ký thử nghiệm riêng, dùng artifact hiện có, tạm dùng các origin trên với API 8029 rồi khôi phục các server cũ khi đóng bằng Ctrl+C. Lệnh in đường dẫn `dataset.json` và `access.env` riêng; không đưa nội dung access.env vào báo cáo. Giữ process này chạy trong suốt buổi thực nghiệm. Các tài khoản/bản cấp trong DB tạm không còn sau khi runner dọn DB.

**Bước 3.** Chọn `l-pass@experiment.local` cho khách hàng và `b-pass@experiment.local` cho doanh nghiệp từ dataset của **lượt vừa tạo**. Tài khoản staff như bảng trên. Dùng mật khẩu truy cập của đúng môi trường; báo cáo này không lưu mật khẩu. Tạo mật khẩu ví riêng, phân biệt với mật khẩu đăng nhập.

**Bước 4.** Kiểm kỳ doanh nghiệp trong dataset. Ngày 10/11/2026, kỳ gần nhất đủ thêm 14 ngày là tháng 09/2026: đầu 01/09, cuối 01/10, cutoff 15/10 theo Asia/Ho_Chi_Minh. Kỳ tháng 10 chỉ đủ chốt từ 15/11. Đừng sửa đồng hồ hoặc cutoff để ép kỳ chưa đóng.

**Bước 5.** Kiểm dữ liệu nguồn trước khi xin cấp. Bộ l-pass được chuẩn bị qua giỏ/đơn/thanh toán/sự kiện hợp lệ; bộ b-pass qua CSV của từng Issuer. Các chỉ số được xuất trong dataset để kiểm tra, không nhập trực tiếp chúng vào bảng credential. Nếu dùng tài khoản cũ có lịch sử SEED thiếu chứng từ, có thể gặp SOURCE_VERSION_REQUIRED; cần chuẩn bị tài khoản/đơn mới có chứng từ đầy đủ. Không sửa bản lịch sử cũ thành dữ liệu v2 bằng suy đoán.

## 2. Kịch bản khách hàng

### Tạo nguồn mua hàng khi cần minh họa bước đầu

**Bước 1.** Đăng nhập ABC Shop bằng tài khoản CUSTOMER riêng. Mở sản phẩm, chọn **Thêm vào giỏ hàng →**, mở **Giỏ hàng** rồi trang thanh toán. Chọn địa chỉ hư cấu phù hợp danh mục địa chỉ ứng dụng và **Chọn phương thức**.

**Bước 2.** Chọn chuyển khoản, bấm **Kiểm tra & chuẩn bị đặt hàng →**, sau đó **Đặt hàng · … ₫**. Bấm **Tôi đã chuyển khoản**. Thông báo “Đã đề nghị kiểm tra; chưa xác nhận thu tiền.” chỉ là yêu cầu kiểm tra, chưa phải đã thanh toán.

**Bước 3.** Tại ABC Business, đăng nhập `eshop@demo.local`, chọn đúng đơn. Bấm **Ghi nhận kết quả thanh toán**. Sau khi ghi nhận thu tiền, lần lượt bấm **Ghi nhận: Đã xác nhận**, **Ghi nhận: Đang giao**, **Ghi nhận: Đã giao**, **Ghi nhận: Hoàn tất**; mỗi lần bấm **Xác nhận cập nhật**. Chuẩn bị ít nhất 10 đơn hoàn tất và số tiền hàng đạt 5 triệu; không cộng phí vận chuyển. Bộ E2E của đợt rà soát dùng 10 đơn đèn, mỗi đơn 690.000 VND, S=6.900.000, N=T=10, C=0; chín đơn đầu chuẩn bị bằng API, đơn thứ mười thao tác UI.

Ảnh gợi ý: “Hình 3.1. Nhân viên ghi nhận thu tiền và hoàn tất đơn làm căn cứ phát hành”. Chụp trạng thái/sự kiện, không chụp mật khẩu hoặc dữ liệu thật của khách khác.

### Phát hành và tiếp nhận

**Bước 4.** Tại ABC Shop mở **Thành viên**, chọn **Mở Customer Wallet ↗**. Trong ví, đăng nhập cùng khách hàng. Nhập mật khẩu ví rồi chọn **Tạo ví trên thiết bị** nếu là ví mới hoặc **Mở ví** nếu đã có. Chờ **Ví đang mở**. Khi tạo mới, ứng dụng đăng ký U; không lấy s hoặc opening để dán vào trang khác.

**Bước 5.** Chọn **Yêu cầu xác nhận thành viên**. Chờ thông báo “Đã gửi yêu cầu xác nhận thành viên.”

**Bước 6.** Tại ABC Business của nhân viên mở `/membership`, chọn **Cập nhật đề nghị**, tìm đúng khách thử nghiệm, xem số liệu qua **Xem số liệu xác nhận** khi cần đối chiếu, rồi **Duyệt & cấp xác nhận**. Chờ thông báo “Đã cấp xác nhận. Người giữ có 10 phút nhận vào ví.”

**Bước 7.** Tại Customer Wallet chọn **Cập nhật xác nhận**, bấm **Nhận vào ví** ở dòng ABC Shop. Chờ “Đã nhận và kiểm tra xác nhận.” Đóng phần **Xem thông tin & số liệu riêng** trước khi chụp ảnh. Chọn **Hoàn tất lượt mở ví** khi hoàn tất nhận.

Ảnh gợi ý: “Hình 3.2. Khách hàng tiếp nhận xác nhận có chữ ký của ABC Shop vào ví”. Ảnh thể hiện nguồn, loại bản và hiệu lực; không mở chi tiết bí mật.

### Yêu cầu ưu đãi và đặt hàng

**Bước 8.** Mở Lumi Home, thêm sản phẩm, đăng nhập cùng khách hàng và mở `/partner/checkout`. Chọn **Đặc quyền Gold**, rồi **Xác minh để nhận ưu đãi →**. Đây là lúc backend tạo quote/request mới.

**Bước 9.** Bấm **Mở Customer Wallet ↗**, mở ví và chọn **Xem yêu cầu & dữ liệu chia sẻ →**. Kiểm heading **Lumi Home yêu cầu xác minh**, ngưỡng chi tiêu, ít nhất 10 đơn và hủy không quá 5%, bên nhận và thời hạn.

Ảnh gợi ý: “Hình 3.3. Màn hình chấp thuận yêu cầu chứng minh ba điều kiện”. Chụp trước khi request hết 300 giây; nếu hết hạn, quay lại tạo giao dịch/yêu cầu mới.

**Bước 10.** Chọn **Đồng ý & xác minh**. Chờ kết quả. Với ca không đạt, ghi đúng thông báo tại ví và kiểm có/không POST `/api/presentations`; không viết “backend từ chối proof” khi ví chưa gửi gói nào. Chọn **Từ chối chia sẻ** nếu muốn thực nghiệm nhánh từ chối, rồi dùng một yêu cầu mới cho lượt thành công.

**Bước 11.** Quay lại Lumi Home. Chỉ ghi bước xác minh/áp ưu đãi thành công sau khi trang đọc backend và hiện “Đã xác minh điều kiện. Ưu đãi đã được áp vào đúng giao dịch này.” Kiểm dòng giảm giá và tổng tiền. Không dùng popup đóng hoặc callback làm chứng cứ.

Ảnh gợi ý: “Hình 3.4. Lumi Home đọc kết quả xác minh và cập nhật ưu đãi của báo giá”. Với bộ sản phẩm dùng trong E2E: tiền hàng 590.000, giảm 59.000, phí 30.000, tổng 561.000 VND. Chỉ ghi các số này nếu báo giá hiện tại trùng bộ dữ liệu đó.

**Bước 12.** Bấm **Đặt hàng · … ₫**. Chờ **Đặt hàng thành công.**, mở trang chi tiết đơn và ghi mã đơn, trạng thái đơn và trạng thái thanh toán. Nếu chọn COD, việc tạo đơn không có nghĩa đã thu tiền. Tải lại trang để kiểm trạng thái còn đúng.

Ảnh gợi ý: “Hình 3.5. Đơn Lumi Home được tạo sau bước xác minh và áp dụng ưu đãi”. Không dùng ảnh consent hoặc receipt thay cho ảnh đơn đã tạo.

## 3. Kịch bản doanh nghiệp

**Bước 1.** Đăng nhập ABC Business bằng tài khoản BUSINESS của dataset. Chọn **Xác nhận & ví**, tạo/mở ví. Chọn **Kỳ thống kê đã đóng** đúng dataset; cùng kỳ này phải được dùng ở hai Issuer và hồ sơ hợp tác.

**Bước 2.** Chọn **Yêu cầu xác nhận từ Order Data Issuer**, chờ thông báo thành công; chọn **Yêu cầu xác nhận từ Logistics Issuer**, chờ thông báo riêng.

**Bước 3.** Đăng nhập Order Data Issuer. Tại khu vực kỳ/đối soát, chọn **Doanh nghiệp** đúng tài khoản và đúng kỳ, chọn **Cập nhật báo cáo**. Kiểm dữ liệu thuộc nguồn này rồi chọn **Chốt danh sách đơn**. Chờ “Đã chốt danh sách đơn.”

**Bước 4.** Đăng nhập Logistics Issuer, chọn cùng doanh nghiệp/kỳ, chọn **Cập nhật báo cáo** rồi **Đối soát danh sách đơn**. Chờ “Đã đối soát toàn bộ mã đơn với nguồn Logistics.” Nếu đổi doanh nghiệp, luôn cập nhật báo cáo để không đọc dữ liệu cũ đang hiện trên màn hình.

Ảnh gợi ý: “Hình 3.6. Hai nguồn chốt và đối soát danh sách bàn giao ngoài circuit”. Với `b-set-mismatch`, ghi đúng lỗi đối soát; không tiếp tục mô tả là đã cấp hai xác nhận hợp lệ.

**Bước 5.** Tại từng Issuer mở `/issuance`, chọn **Cập nhật đề nghị**, tìm đúng Holder rồi **Duyệt & cấp xác nhận**. Hai lần duyệt độc lập và phải có thông báo thành công riêng. Không dùng một chữ ký thay cho cả hai nguồn.

**Bước 6.** Quay lại ABC Business, chọn **Cập nhật xác nhận**. Chọn **Nhận vào ví** theo dòng có tên **Order Data Issuer** và **Logistics Issuer**. Chờ thông báo nhận/kiểm tra ở mỗi lần và thấy đủ hai thẻ; không chọn dòng chỉ dựa trên vị trí vì thứ tự có thể đổi.

Ảnh gợi ý: “Hình 3.7. Ví doanh nghiệp giữ hai xác nhận cùng kỳ và ngữ cảnh đối soát”. Giữ phần số liệu riêng đóng khi chụp.

**Bước 7.** Chọn **Hồ sơ hợp tác**, **+ Gửi hồ sơ đề nghị hợp tác**. Chọn **Đối tác nhận hồ sơ**, đúng kỳ, nhập **Mục đích đề nghị hợp tác** rồi **Gửi hồ sơ theo kỳ đã chọn**. Không nhập count hay danh sách mã đơn vào ô mục đích/liên hệ; những ô này chủ động được chia sẻ.

**Bước 8.** Tại Business Partner chọn đúng hồ sơ mới rồi **Yêu cầu xác minh điều kiện**. Chờ “Đã gửi yêu cầu gắn đúng hồ sơ và kỳ.”

**Bước 9.** Tại ABC Business chọn **Cập nhật hồ sơ**, mở đúng hồ sơ, mở ví phía dưới và chọn **Xem yêu cầu & dữ liệu chia sẻ →**. Kiểm hai nguồn, cùng kỳ, tỷ lệ giao ≥95%, hủy ≤3%, T/H≥100. Chọn **Đồng ý & xác minh**. Proof được tạo trong ví tích hợp ABC Business; không mở Customer Wallet để chứng minh B2B.

Ảnh gợi ý: “Hình 3.8. Đại diện ABC chấp thuận chứng minh điều kiện vận hành từ hai xác nhận”. Khi thiếu một bản, chụp thông báo **Chưa có xác nhận từ…** và nút chứng minh bị khóa; ghi đây là chặn tại Holder.

**Bước 10.** Business Partner chọn **Cập nhật hồ sơ**, đọc thông báo **Điều kiện đã xác minh lúc…**. Chưa ghi hồ sơ APPROVED ở bước này.

**Bước 11.** Tại **Quyết định nghiệp vụ**, chọn **Đồng ý hợp tác** hoặc **Chưa chấp thuận**, nhập **Lý do quyết định**, rồi **Xác nhận quyết định nghiệp vụ**. Chờ “Đã ghi nhận quyết định hợp tác.”

**Bước 12.** Tại ABC Business chọn **Cập nhật hồ sơ**, đọc **Quyết định nghiệp vụ riêng**, trạng thái và lý do đã lưu. Chụp cả phía đối tác và phía Holder để chứng minh phần theo dõi quyết định.

Ảnh gợi ý: “Hình 3.9. Business Partner ghi quyết định riêng sau xác minh” và “Hình 3.10. ABC Shop xem trạng thái và quyết định của hồ sơ”. Không dùng receipt VERIFIED để chú thích thành đã đồng ý hợp tác.

## 4. Chọn các ca phản ví dụ cho Chương 3

| Mục tiêu | Dữ liệu/ca riêng | Điểm cần quan sát |
| --- | --- | --- |
| Chi tiêu thiếu 1 VND | l-s-below | Lỗi điều kiện ở ví; không POST presentation |
| Thiếu số đơn | l-n-below | N=9; không thể tạo proof theo yêu cầu |
| Hủy đúng/vượt 5% | l-c-exact/l-c-above | 1/20 được, 1/19 không được; ghi cả tử và mẫu |
| Hoàn hàng/phí | l-refund-part/l-refund-full/l-refund-fee | Hoàn hàng làm giảm S, hoàn toàn bộ còn làm giảm N; phí không đổi S/N |
| Giao đúng/dưới 95% | b-d-exact/b-d-below | 95/100 được, 94/100 không được |
| Hủy đúng/vượt 3% | b-c-exact/b-c-above | 6/200 được, 7/200 không được |
| Cỡ mẫu dưới ngưỡng | b-t-below/b-h-below | Có thể hiện lỗi tạo proof chung; không gọi là backend REJECTED |
| Cùng count, khác tập mã | b-set-mismatch | Dừng ở đối soát nguồn, trước cặp chữ ký hợp lệ |
| Thu hồi | Bản thực nghiệm riêng | Ví cập nhật trạng thái; backend không chấp nhận lần dùng mới |
| Giỏ đổi sau request | Giao dịch thực nghiệm mới | Kết quả cho quote cũ không đủ để đặt giỏ mới |

Chỉ thay đổi yếu tố cần thử; ca T=99 đồng thời buộc H≤99 nên không cô lập riêng T_min khỏi H_min. Mỗi phép thử thành công dùng request và quote/case mới. Đọc lại cùng receipt không phải lượt mới.

## 5. Ghi bằng chứng mạng và kết quả

**Bước 1.** Ghi mã lượt, giờ, account thử nghiệm, kỳ, request_id, quote/case ID và kết quả từng giai đoạn. Không ghi mật khẩu, s, r, opening hoặc witness vào bảng.

**Bước 2.** Phân biệt `/api/deliveries/{id}` là chuyển giao riêng cho Holder với POST `/api/presentations` là gói công khai gửi để xác minh. Gói presentation có `request_id,circuit_id,attestations,proof,public_signals`; attestations mang envelope/chữ ký, không opening. Đừng xuất HAR đầy đủ vì có thể chứa cookie, token hoặc delivery.

**Bước 3.** Với mất phản hồi sau gửi, đọc lại trạng thái backend hoặc gửi lại cùng payload/key bằng luồng retry đã hỗ trợ. Không tạo proof mới dưới cùng idempotency key. Chụp kết quả khôi phục và ghi đây là retry của lượt cũ.

**Bước 4.** Nếu ghi timing, ghi đúng phương pháp. Thời gian Worker proof không bao gồm tải artifact nếu bộ đo bắt đầu sau tải; thời gian HTTP/handler bao gồm nhiều bước, không gọi là pairing thuần. Số mẫu của đợt này và các giới hạn đã nêu trong báo cáo; không lấy viewport điện thoại làm thiết bị điện thoại thật.

**Bước 5.** Đóng môi trường `--serve` bằng Ctrl+C, chờ thông báo khôi phục dịch vụ. Kiểm lại các ứng dụng chính. Không dùng Docker prune, xóa volume hoặc reset database.

## 6. Hoàn thiện báo cáo trước trình diễn

Bản Word còn bảy vị trí chèn hình của Chương 2. Cần vẽ/chèn đủ theo giao thức đã đối chiếu; ảnh thao tác Chương 3 không thay thế Use Case, kiến trúc, ERD hoặc sequence. Với hình kết quả, ghi ngày và mã lượt thật; chỉ dùng ảnh từ bước đã quan sát thành công. Không ghi “ổn định production” từ các lượt chạy trên một máy.
