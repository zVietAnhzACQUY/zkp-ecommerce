# Đổi cổng PostgreSQL trên Windows — 02/11/2026

Cổng host cũ55439 nằm trong dải excluded55376–55475. Bind thử15439 thất bại với WinError10048; socket thuộc PowerShell PID34708 nên không dừng process đó. Người dùng chọn15440; bind độc quyền `127.0.0.1:15440` thành công ngay trước khi áp dụng Compose.

## Cấu hình cuối cùng

- Host Windows: `127.0.0.1:15440` cho DATABASE_URL và VERIFIER_DATABASE_URL.
- Docker Compose: `127.0.0.1:15440:5432`; client trong mạng Compose vẫn dùng `db:5432`.
- Giữ project `zkp-ecommerce-new`, DB `zkp_ecommerce_new`, owner/verifier roles, mọi credentials, image digest và volume `zkp_ecommerce_new_pgdata_v1`.
- Đồng bộ Compose, `.env`, `.env.example`, generator `configure.py`, guard của backup/restore, migration replay và fixture test. `upgrade.ps1` gọi Compose up trước khi kết nối DB để áp dụng mapping mới.
- Áp dụng bằng `docker compose up -d --no-deps --wait db`; không dùng `compose start` để đổi mapping.

## Bằng chứng dữ liệu và kết nối

DB ban đầu đã dừng. Trước khi đổi cổng, service DB được khởi động tạm không publish cổng, dùng chính volume cũ, để lấy baseline qua psql trong container. Không chạy seed hoặc migration trên DB hiện có.

Sau khi recreate riêng service DB với mapping mới:

| Kiểm tra | Kết quả |
| --- | --- |
| PostgreSQL healthcheck | healthy |
| Volume, PostgreSQL system identifier, database OID | Giữ nguyên |
| Số dòng và digest nội dung từng bảng | Khớp cả39 bảng |
| Đơn hàng / sản phẩm / người dùng / attestation | 34 / 27 / 45 / 87, giữ nguyên |
| SQLAlchemy owner và verifier engines từ Windows | Kết nối thành công qua15440 |
| Kết nối nội bộ bằng hostname service | db:5432 thành công |
| API `/api/health` có truy vấn DB | HTTP200, status ok |
| Tám frontend và legacy sau restart | HTTP200 |
| Migration replay trên DB tạm riêng qua15440 | PASS0001→0004, đủ13 bảng commerce; đã xóa đúng DB tạm |

Baseline và kết quả máy cục bộ: `.local/db-port-migration/before.json`, `after.json`, `report.json`. Chỉ lưu danh tính DB, số dòng và digest; không lưu nội dung bản ghi hay secrets. Hai snapshot khớp trước khi mở lại các server ứng dụng.

Không xóa volume, reset DB, down -v, prune Docker, sửa dải cổng Windows hoặc tác động dự án khác. Các báo cáo kiểm thử lịch sử có nhắc55439 phản ánh cấu hình tại thời điểm đo; cấu hình chạy hiện tại dùng15440.
