# Thực hiện hai kịch bản trên dữ liệu thực nghiệm riêng

Chạy từ `E:\zkp-ecommerce`:

```powershell
.venv\Scripts\python.exe experiments/v2/run.py --serve
```

Runner chuẩn bị nguồn, DB và khóa ký riêng rồi giữ server cho thao tác UI. Nó tạm dùng các origin/cổng hiện hành để giữ nguyên audience/session checks, sau đó khôi phục server cũ khi Ctrl+C. Không thực hiện hướng dẫn dưới đây trên database đang sử dụng. Dataset và đường dẫn file mật khẩu riêng được in, **mật khẩu không được in**. Không đưa file mật khẩu vào phụ lục/ảnh/log. Xem [phương pháp và lệnh tái lập](../experiments/v2/README.md).

Khi mở lại môi trường mới, tạo ví mới trong browser profile/context riêng; không tái dùng ciphertext/binding của một DB thực nghiệm đã bị dọn. Giữ mật khẩu ví và bản sao lưu riêng. Các tổ chức, sản phẩm, thu tiền và giao hàng đều hư cấu; không chuyển tiền thật.

## A. Khách hàng đủ điều kiện

1. ABC Shop `http://abc-shop.localhost:5311`: đăng nhập `l-pass@experiment.local`. Mở **Thành viên**. Bộ nguồn có 10 đơn hoàn tất đã thu tiền, S=6.000.000 VND, C=0, T=10; nguồn gồm dòng hàng, sự kiện thu tiền và chuyển trạng thái thật trong DB riêng.
2. Chọn **Mở Customer Wallet ↗** tại phần nhận xác nhận; hoặc mở Wallet `http://customer-wallet.localhost:5314`, đăng nhập cùng tài khoản. Nhập **Mật khẩu ví**, chọn **Tạo ví trên thiết bị**. Không tạo lại ví/binding sau khi đã nhận credential chỉ để thử lại thao tác.
3. Chọn **Yêu cầu xác nhận thành viên**, chờ “Đã gửi yêu cầu xác nhận thành viên.”
4. Ở browser profile khác, ABC Business `http://abc-business.localhost:5312`: đăng nhập `eshop@demo.local` bằng mật khẩu của môi trường riêng. Vào **Cấp thành viên** → **Cập nhật đề nghị**. Chọn đúng tài khoản/đề nghị, **Xem số liệu xác nhận** để đối chiếu snapshot; sau đó **Duyệt & cấp xác nhận**.
5. Wallet: **Cập nhật xác nhận** → **Nhận vào ví** tại dòng ABC Shop. Chờ “Đã nhận và kiểm tra xác nhận.” Đây là kiểm tra metadata/trust/Ed25519 thật. Gói nhận có hạn 10 phút, credential có thời hạn hiển thị riêng.
6. Lumi Home `http://partner-store.localhost:5313`: đăng nhập cùng khách hàng; mở **Bộ tách Gốm Mộc**, **Thêm vào giỏ hàng →**, tới checkout. Chọn địa chỉ đã chuẩn bị, COD và **Đặc quyền Gold · giảm 10%**. Chọn **Xác minh để nhận ưu đãi →**, rồi **Mở Customer Wallet ↗**.
7. Mở ví, **Xem yêu cầu & dữ liệu chia sẻ →**. Kiểm bên yêu cầu Lumi Home, ba điều kiện chi tiêu/số đơn/tỷ lệ hủy, dữ liệu sẽ chia sẻ và hạn yêu cầu. Chọn **Đồng ý & xác minh**.
8. Quay lại Lumi Home và kiểm thông báo “Đã xác minh điều kiện. Ưu đãi đã được áp vào đúng giao dịch này.” Tổng tiền phải do backend quote xác nhận; nút quay lại hoặc postMessage tự nó không phải xác nhận. Có thể **Đặt hàng · … ₫** trong môi trường riêng nếu cần ghi ảnh đơn; benchmark lặp không đặt đơn để tránh thay đổi nguồn đo.

Các ca `l-s-below`, `l-n-below`, `l-c-above` đi cùng các bước này, nhưng nguồn đã ký không đáp ứng riêng một điều kiện. Không gửi presentation chỉ để ép một kết quả đạt. `l-refund-full` còn 9 đơn đủ điều kiện; hoàn phí không làm giảm S/N. `l-empty` kiểm dữ liệu rỗng/mẫu số 0, không được mô tả là chỉ thiếu riêng một điều kiện.

## B. Hai nguồn doanh nghiệp

1. ABC Business đăng nhập `b-pass@experiment.local`, mở **Xác nhận & ví**. Tạo ví mới, chọn **Kỳ thống kê đã đóng** đúng trong `dataset.json`. Kỳ được tính theo lịch và mốc 14 ngày; không tự sửa ngày hệ thống.
2. Chọn **Yêu cầu xác nhận từ Order Data Issuer** và **Yêu cầu xác nhận từ Logistics Issuer**; chờ từng thông báo thành công.
3. Order Data `http://order-data-issuer.localhost:5315`, đăng nhập `marketplace@demo.local`. Vào **Kỳ & đối soát**, chọn doanh nghiệp `b-pass@experiment.local` và đúng kỳ, **Cập nhật báo cáo**, kiểm nguồn T/C/Hₒ rồi **Chốt danh sách đơn**.
4. Logistics `http://logistics-issuer.localhost:5316`, đăng nhập `logistics@demo.local`. Chọn cùng doanh nghiệp/kỳ → **Cập nhật báo cáo** → **Đối soát danh sách đơn**. Chờ “Đã đối soát toàn bộ mã đơn với nguồn Logistics.” Dùng nút cập nhật sau đổi chủ thể khi báo cáo cũ còn tải.
5. Tại mỗi Issuer, vào **Cấp xác nhận** → **Cập nhật đề nghị**. Xem snapshot đúng chủ thể, **Duyệt & cấp xác nhận** sau khi đối soát thành công. Hai gói phải đúng schema v2 và cùng reconciliation digest.
6. Holder: **Cập nhật xác nhận**, **Nhận vào ví** lần lượt tại dòng **Order Data Issuer** và **Logistics Issuer**; kiểm đã có đủ hai thẻ. Không chọn theo vị trí dòng vì danh sách có thể đổi thứ tự sau cập nhật.
7. Vào **Hồ sơ hợp tác** → **+ Gửi hồ sơ đề nghị hợp tác**. Chọn **Đối tác nhận hồ sơ**, nhập **Mục đích đề nghị hợp tác**, **Gửi hồ sơ theo kỳ đã chọn**. Không nhập T/C/H/D hoặc mã đơn vào phần mô tả tự do.
8. Business Partner `http://business-partner.localhost:5317`, đăng nhập `partner@demo.local`, mở đúng hồ sơ và chọn **Yêu cầu xác minh điều kiện**.
9. Holder **Cập nhật hồ sơ**, mở ví trong hồ sơ, **Xem yêu cầu & dữ liệu chia sẻ →**, kiểm người nhận/kỳ/điều kiện/các nguồn và **Đồng ý & xác minh**. Chỉ chấp thuận khi đủ hai gói phù hợp; proof thật được tạo cục bộ.
10. Business Partner **Cập nhật hồ sơ**, xem thời điểm đã xác minh. Chọn **Quyết định nghiệp vụ**, nhập **Lý do quyết định**, **Xác nhận quyết định nghiệp vụ**. Xác minh không tự đồng ý hợp tác.

Nguồn b-pass: T=200, C=2, Hₒ=Hₗ=100, D=96. `b-set-mismatch` có cùng H=100 ở hai nguồn nhưng đổi một mã bàn giao, phải lỗi ở đối soát, chưa được cấp cặp hợp lệ. `b-d-below` và `b-c-above` có nguồn/chữ ký hợp lệ nhưng quan hệ chính sách không đạt. `b-t-below`/`b-h-below` có thể bị circuit chặn với thông báo tạo proof chung ở UI; báo cáo phải phân biệt điều kiện kỳ vọng với thông báo quan sát, không đổi lỗi thành success hoặc “không đủ điều kiện” một cách suy đoán.

## Thu bằng chứng

Không chụp trường mật khẩu đang hiện rõ, backup/vault, opening/r hoặc phần số liệu riêng đã mở. Bộ tự động chụp consent, acceptance checkout, quyết định riêng và đối soát sai tập từ UI thật; đưa scroll về đầu trước ảnh toàn trang. Địa chỉ và counters nguồn trong các ảnh là dữ liệu hư cấu đã chuẩn bị/công bố cùng input, không phải dữ liệu cá nhân hoặc số liệu của database đang sử dụng. Chỉ công bố ảnh từ lượt có quan sát đạt và dữ liệu tổng hợp đã chỉ rõ là hư cấu. Các lỗi harness/smoke vẫn giữ ở thư mục riêng, không trộn vào mẫu benchmark chính.
