# Sơ đồ Use Case Chương 2

Ba hình mới được tạo bởi [draw-use-cases.cjs](draw-use-cases.cjs). Chạy lại bằng lệnh:

```powershell
node docs/diagrams/ban-chinh-sua/use-case/draw-use-cases.cjs
```

Script tạo SVG để chèn vào Word và PNG độ phân giải gấp đôi. Các tệp có hậu tố `-preview.png` dùng để kiểm tra nhanh. Các sơ đồ cũ ở `docs/diagrams` được giữ nguyên.

- Hình 2.1 trình bày chức năng chính của tám tác nhân. Bước đối soát nội bộ được trình bày ở Hình 2.3.
- Hình 2.2 phân biệt khách hàng giữ và chứng minh xác nhận, nhân viên ABC Shop phát hành xác nhận, nhân viên Lumi Home xử lý ưu đãi.
- Hình 2.3 đặt đối soát là Use Case nội bộ được bao gồm khi phát hành hai xác nhận. Nhân viên Logistics Issuer không có đường liên kết trực tiếp tới Use Case đối soát.
