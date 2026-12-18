# Quy tắc dữ liệu v1

## Nguồn từ mua hàng và quy trình 02/11/2026

Đơn UI giữ created_at tại lúc đặt; chỉ sau nhân viên E-Shop chuyển COMPLETED mới upsert source order vào quy tắc chi tiêu hiện hành. Refund ghi trước cut-off trừ tiền hàng, không shipping. Cửa sổ nửa mở ở độ phân giải giây: đơn tạo đúng giây cut-off sẽ được tính từ giây tiếp theo, không tự đẩy đồng hồ issuance về tương lai. Đơn Partner không góp chi tiêu E-Shop.

Lịch sử SEED có nhãn, phản chiếu từ source_id cũ để không tính đôi, không trừ stock hiện tại. Đơn UI trừ stock khi đặt; hủy PENDING/CONFIRMED hoàn một lần; partial refund không nhập stock; full return lần đầu của đơn UI có thể hoàn tồn một lần. Giá/tổng/ưu đãi tính server, không float. Cart max10^14VND.

B2B chọn tháng đã đóng (end+14ngày≤now), Marketplace chốt manifest/version, Logistics đối soát đúng danh sách. Các API cấp cũ vẫn hoạt động: Marketplace phê duyệt đồng thời chốt cohort, Logistics phê duyệt đồng thời đối soát bằng nguồn của mình. Không tự ký t/c/h/d của Holder. Case chia sẻ profile/kỳ và receipt, không counters. Source import sửa dữ liệu làm cohort stale/pending và thu hồi xác nhận liên quan.

Mọi dữ liệu demo là hư cấu mới. Không dùng dữ liệu/khóa/artifact từ dự án cũ.

Loyalty: tổng tiền hàng đơn completed trong [start,end) 12 tháng lịch, loại test/cancel/duplicate; trừ refund đã ghi trước cutoff. Không tính phí vận chuyển. Timestamp UTC; lịch Asia/Ho_Chi_Minh; lùi tháng clamp ngày cuối tháng (test leap year). Tiền nguyên không âm <=10^14 VND; refund không vượt tiền hàng. Gold 5 triệu, Platinum 20 triệu. Snapshot bất biến, hiệu lực 7 ngày. Sửa nguồn có liên quan thu hồi snapshot cũ rồi cấp mới; không sửa envelope.

Business: cohort toàn bộ order ID ngẫu nhiên >=128-bit được tạo trong tháng lịch [start,end), hợp lệ, không test; cutoff=end+14 ngày. Marketplace chốt danh sách, Logistics đối soát từ cùng manifest. Digest=SHA256(JCS({schema,business_id,period_start,period_end,cutoff_at,rules_id,order_ids_sorted})). t tổng cohort; c hủy trước lần handover đầu; h đã handover trước cutoff; d nhóm h delivered trước cutoff, loại hủy sau handover. Mỗi order đếm một lần, nhiều kiện/giao lại không làm tăng mẫu. Chưa handover vẫn thuộc t. Marketplace chỉ ký t/c; Logistics chỉ ký h/d. Không ký số tự khai của Holder.

Policy operations-95-3: delivery_min_bps=9500, cancel_max_bps=300, min_total=min_shipped=100. Counts <=10^9. Ví dụ t=1050,c=21,h=1000,d=965; 29 đơn còn lại chưa handover/chưa hủy. Điều kiện này không khẳng định năng lực toàn diện hoặc tỷ lệ handover cao.

Nguồn có source issuer, import digest, actor, validation state; ID unique ngăn duplicate. Mỗi lần cấp snapshot tự tính từ nguồn issuer và lưu provenance; Holder chỉ đề nghị cấp. Delivery riêng có hạn, metadata registry công khai có phân quyền.


## Thanh toán/outbox trong hệ sinh thái

Luồng commerce mới chỉ đồng bộ loyalty khi staff hoàn tất đơn đã PAID, goods_vnd=subtotal-discount; hoàn tiền hàng cập nhật refunds và thay thế credential cũ. Fee giữ riêng. Dữ liệu lịch sử seed có provenance thu mô phỏng riêng; không tự coi UI order cũ là PAID. CSV nguồn do issuer có quyền cung cấp là assertion nguồn, không phải phép chứng minh tiền thật.

Outbox giữ mọi order ABC tạo trong kỳ bất kể payment/pending/cancel, gồm source/version/event key/sequence/time/processing/retry. Order Data tiếp nhận bản ghi ABC cung cấp; Logistics nhập nguồn riêng. Cohort vẫn theo mã đơn/ngày tạo, kỳ lịch và cutoff14 ngày, không lọc theo thanh toán. Nguồn thay đổi sau chốt làm stale/revoke thay vì sửa bản ký. TEST bị loại nghiệp vụ, không xóa để che kiểm thử.

Địa chỉ mới dùng fixtures/address-dataset.json, version vn-19-2025-hanoi-demo-v1: tập chọn6 phường Hà Nội với code/source/version. Backend chuẩn hóa tên theo code và không tự chuyển đổi địa chỉ cũ. Đây là vùng giao hàng mô phỏng hữu hạn, không phải cơ cấu toàn quốc hiện hành.


## Bộ đọc nguồn v2 hiện hành

Khách hàng đọc trực tiếp commerce.orders/order_lines/order_events, payments/payment_events, refunds và fee_refunds_v2; scope đúng user/store eshop, loại TEST/duplicate. Không suy diễn lịch sử SEED từ dòng aggregate giả định. Cửa sổ12 tháng lịch kết thúc ở cut-off, Asia/Ho_Chi_Minh; timestamp UTC, cohort created_at trong [start,end). Đơn chưa completed hoặc PAID tại cut-off không vào S/N.

Ưu đãi order-level phân bổ vào gross từng dòng theo tỷ trọng, integer/largest remainder; hòa remainder theo ASCII line ID. Refunds API cũ được xác nhận là tiền hàng, phân bổ xác định theo phần tiền hàng còn lại với thứ tự(at,id), không trừ lặp. Fee refund có ledger riêng, không trừ S/N. Hoàn đủ goods loại N/S dù shipping chưa hoàn; pending/future refunds không trừ tại cut-off. Refund không tự tăng C hoặc giảm T. C là hủy trước bàn giao thực tế. N+C<=T được kiểm cả nguồn và circuit. Giới hạn tổng tiền1e14/count1e9.

Doanh nghiệp dùng source.orders của từng issuer. Contract v1 handover_at vốn là actual handover; adapter không coi pickup request là handover, không tự sinh thời điểm mới. Cohort digest business-cohort/v2 bao phủ full order set/context; handover-manifest/v2 bao phủ handover set/context. IDs ASCII duy nhất, sort cố định, namespace abc-orders cùng business ID tránh trùng hệ thống; JCS UTF8, SHA256(domain ASCII + NUL + JCS). Reconciliation digest domain handover-reconciliation/v2 khác cohort domain. Cả hai nguồn phải đối chiếu đúng tập; equal cardinality không đủ. Golden vectors handover-v2-golden.json kiểm Python/Node.

Module ngoài circuit tính T/C/Hₒ/Hₗ/D và ký; circuit chỉ chứng minh relations trên aggregate commitments. Xem runtime_v2.py, data_rules_v2.py và báo cáo nghiệm thu, không suy diễn rằng circuit tự tổng hợp danh sách đơn.
