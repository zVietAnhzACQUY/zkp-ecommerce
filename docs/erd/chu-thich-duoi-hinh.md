# Nội dung chèn dưới Hình 2.5 trong Word

Đặt dòng sau bằng chức năng chú thích hình của Word, bên dưới ảnh; không đưa dòng này trở lại trong ảnh:

Thiết lập trang A4 ngang, lề trái/phải 1 cm; chèn ảnh rộng 27,7 cm và khóa tỷ lệ. Khi mở báo cáo trong Word, chọn mức thu phóng 100% để kiểm tra tên bảng và thuộc tính. Bản xem trước đã kiểm tra theo kích thước tương ứng, nhưng chưa thay thế bước kiểm tra trong file Word báo cáo thực tế.

*Hình 2.5. Sơ đồ thực thể liên kết của các nhóm dữ liệu chính.*

Các đường nét đứt biểu diễn những liên kết nghiệp vụ được xử lý tại ứng dụng. L1 thể hiện việc tổng hợp dữ liệu mua hàng phục vụ phát hành xác nhận khách hàng. L2 và L3 thể hiện việc lập danh sách đối soát từ dữ liệu nguồn và sử dụng kết quả đối soát trước khi phát hành. L4 liên kết bản ghi phát hành với xác nhận tương ứng thông qua mã xác nhận. L5 thể hiện việc sử dụng xác nhận trong gói xuất trình được lưu cùng kết quả xác minh. L6 liên kết báo giá với đơn hàng được tạo.

Sơ đồ chỉ trình bày các cột chính. Các khóa ngoại tới bảng nằm ngoài phạm vi vẫn được đánh dấu FK ở cột tương ứng nhưng không vẽ đường nối. Cụ thể, `registry.attestations.key_id` tham chiếu `registry.keys.id`; `commerce.orders.store_id` tham chiếu `commerce.stores.id`; `commerce.order_lines.product_id` tham chiếu `commerce.products.id`; và `source.orders.batch_id` tham chiếu `source.imports.id`. Trong bốn cột này, hình tổng quan chỉ hiển thị `key_id`; các cột còn lại được liệt kê trong tài liệu thiết kế để giữ sơ đồ gọn.
