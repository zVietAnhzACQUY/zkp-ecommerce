# Báo cáo kiểm thử nâng cấp sản phẩm · 02/11/2026

Workspace E:\zkp-ecommerce. Chỉ database/volume/cổng riêng của dự án mới. Không truy cập repository Bản Vị Việt. Không commit, push hoặc deploy. Báo cáo mô tả bằng chứng thực tế, không phải chứng nhận production.

## Kết quả thực tế

| Kiểm tra | Kết quả |
| --- | --- |
| TypeScript + Vite production build | PASS; storefront/workspaces và utility cũ được chia chunk |
| Pytest toàn bộ | **33 passed**, gồm21 test cũ và12 test commerce/case; 1deprecation warning TestClient |
| Groth16/Node golden và sửa từng public signal | **3 passed**, proof và verify thật |
| Circuit witness/R1CS | **39 ca** positive/negative PASS trên artifact giữ nguyên |
| Browser E2E cũ + sản phẩm | **6 passed** (lần chạy toàn bộ đầu1,3phút), từng phiên vai trò độc lập |
| Fresh migration replay | PASS0001→0002 trong DB tạm mới trên55439; kiểm đủ10bảng commerce; xóa đúng DB tạm sau kiểm tra |
| PowerShell parser | PASS bootstrap/start/stop/upgrade |
| Responsive public pages |5trang × desktop1440/mobile390, không tràn ngang sau sửa vùng bảng research |
| Baseline Ed25519 |4cấu hình ×1000lần sau5warm-up; sign/verify thật, số đo gốc đã lưu |
| Artifact integrity |SHA256 source/R1CS/WASM/zkey/vkey khớp manifest; không compile/setup mới để đổi giao diện |

Nguyên mẫu ban đầu đã có các test giao thức; lần nâng cấp giữ và chạy lại các bài đó. Route entry test cũ chuyển sang /workspace vì / mặc định là storefront; không giảm điều kiện kiểm thử hoặc thay verify bằng mock true.

## Các rủi ro nghiệp vụ đã kiểm tra

- Cart đọc giá server, qty/stock đúng miền, xóa/đổi số lượng, không thêm product thuộc store khác. Payload gửi discount/tổng tiền trái schema bị từ chối.
- Hai Customer đặt SKU cuối đồng thời: chỉ một order thành công, stock không âm. Khóa cart/product và CHECK kiểm chứng trên PostgreSQL thật.
- Retry quote/order cùng key trả cùng order; hủy cùng đơn nhiều lần chỉ hoàn tồn một lần. Không chuyển lại đơn hủy. Customer không tự COMPLETED, merchant khác không xem/đổi order.
- Hoàn tất E-Shop đồng bộ nguồn một lần; chi tiêu tăng từ đơn UI. Partial refund giảm net spending và SUPERSEDE credential đã cấp; không vượt tiền hàng còn được hoàn. Full return nhập lại tồn một lần, retry không tăng stock tiếp.
- Catalog sửa đúng quyền thực sự đổi giá trong kết quả search/filter; form stock cũ bị CATALOG_CHANGED_REFRESH, không ghi đè tồn mới.
- Partner quote với proof thật grant đúng60nghìn trên fixture600nghìn; nguồn policy/signature/signals/registry đều kiểm tra. Cart đổi chặn order và proof cũ không dùng request mới.
- Giá/offer version đổi sau quote/proof bị từ chối đúng lớp. Request/quote hết hạn không acceptance. Credential có chữ ký thật nhưng hết hạn bị ATTESTATION_EXPIRED. Key compromise/revoke và service unavailable vẫn fail closed.
- Không có source/opening/spending trong Partner order detail hoặc presentation. Partner gọi membership/source/report bị403, record tenant khác403/404.
- Marketplace/Logistics report chỉ có đúng nhóm counters mình chịu trách nhiệm. Business report gồm dữ liệu của đúng business; Partner không report/counters.
- Case chưa chứng minh không được APPROVED. Proof thật làm stateVERIFIED nhưng chưa quyết định. Partner phải ghi decision/note riêng; retry decision cùng payload idempotent. Thu hồi evidence sauverify nhưng trướcdecision chặn việc duyệt.

## Browser E2E sản phẩm

### Mua hàng và ưu đãi

Từ UI của shopper: search “Mây” thực sự lọc còn một product, thêm đèn, địa chỉ, quote và COD. Phiên E-Shop mở đúng order, xác nhận từng state tới COMPLETED. Trang membership tăng đúng690.000VND từ số trước giao dịch, không cộng30.000shipping. Tạo/mở ví, đề nghị cấp, phiên Issuer xem và ký; Holder nhận/kiểm tra chữ ký.

Khách chọn bộ tách590.000 tại Partner, Gold10%/min500.000/cap200.000, consent và Worker proof thật ngay checkout. Backend verify rồi test cắt **response mạng**; UI báo mất kết nối. Reload URL quote lấy đúng stateVERIFIED/discount59.000, total561.000; đặt COD và Store chỉ xem giao dịch của mình. Không mock chữ ký/proof/verify.

### Doanh nghiệp và hồ sơ

Business xin đúng kỳ. Marketplace chọn business và chốt cohort từ rows nguồn; Logistics đối soát source. Hai phiên Issuer ký riêng, ví nhận hai attestation. Business gửi case, Partner yêu cầu policy95/3/sample100 theo kỳ. Holder consent và một proof11signals. CaseVERIFIED; Partner vẫn phải nhập lý do quyết định riêng. Case response/UI không t/c/h/d/order list.

### Negative và ví

customer-low3triệu có credential thật; ví không gửi presentation đạt Gold và thông báo chưa đủ điều kiện. Decline trả NOT_PROVEN, không kết luận thuộc tính âm. Các E2E trước vẫn kiểm tra replay, revoke, sai passphrase, reload, encrypted backup/import, sửa ciphertext/IV.

Ảnh sản phẩm và kết quả browser ở test-results/ (ignored). Script scripts/qa_pages.mjs kiểm no horizontal overflow; đã xem trực quan desktop/mobile. Một lỗi thực tế phát hiện là form địa chỉ bị mở trước khi fetch xong rồi đóng lại; đã chặn tương tác cho đến khi tải xong cart/address/quote. Lỗi delivery cũ trong danh sách đã sửa bằng trạng thái/hạn nhận live, không cho chọn bản đã hết hiệu lực.

## Tính tái lập và số đo

Migration bổ sung không xóa bảng nguồn/credential cũ. Seed idempotent, thêm catalog/offer/history và shopper, không reset. Lịch sử source cũ phản chiếu qua source_id để không cộng đôi. Quá trình kiểm tra có lúc DB/container và server không chạy; chỉ khôi phục Compose service mới và kiểm tra lại health/test, không khởi động/dừng dự án khác.

Circuit/manifest không đổi:2216/4166constraints. Benchmark Groth16 5warm-up+30runs từ01/11 vẫn phù hợp artifact được kiểm hash. Baseline raw và signed-eligible mới đo trên Node22.14/i7-10850H; sign median khoảng0,043ms, verify0,106–0,109ms. Đây chỉ workload chữ ký/canonical payload trong RAM, không cả giao thức/API/DB. B2B baseline tổng hợp không mô phỏng ceremony hay hai tổ chức độc lập. Xem disclosure-and-evaluation.md và JSON gốc.

## Phần chưa làm / giới hạn phải công bố

- COD, sự kiện giao hàng, doanh nghiệp và tổ chức đều mô phỏng. Không thanh toán/giao vận thật, thuế, hóa đơn pháp lý, SLA hoặc kho theo lô/LOT.
- Ảnh sản phẩm là12SVG minh họa gốc; quản trị chọn ảnh có sẵn, chưa có upload/media service. Không có cổng thanh toán hoặc hoàn tiền qua ngân hàng.
- Chưa gửi email/reset mật khẩu/MFA, không triển khai quản lý đa chi nhánh hoặc nhiều membership trong một tài khoản. Role/org vẫn theo mô hình nguyên mẫu mở rộng, không full enterprise IAM.
- Counter/cohort đúng theo nguồn mô phỏng và quyền Issuer; không chứng minh dữ liệu ngoài đời trung thực. Profile/purpose tự cung cấp có thể tự lộ thông tin nếu người dùng ghi vào đó.
- Một process/hạ tầng chung, DB owner orchestration vẫn là trusted operator. Verifier DB role không đọc nguồn nhưng không tạo độc lập hạ tầng giữa tổ chức.
- Không unlinkability; U/C/ID/signature liên kết được. Không chống tự nguyện chia sẻ s/opening hoặc máy Holder/XSS bị xâm nhập. Ceremony trên một máy, chưa audit độc lập.
- Chưa stress dài hạn/pentest/accessibility audit đầy đủ, test thiết bị mobile vật lý hoặc benchmark cold/warm browser30runs; screenshot mobile là viewport Chromium, không số đo điện thoại.
- Không có bằng chứng đã kiểm chứng sản phẩm tốt hơn Bản Vị Việt vì không đọc/chạy hệ thống cũ. Chỉ đánh giá tiêu chí trong disclosure-and-evaluation.md.

Các mục trên là phạm vi còn thiếu được công bố, không được che bằng nhãn “production-ready” hoặc “bảo mật tuyệt đối”. Hai luồng sản phẩm và các điều kiện acceptance đã nêu ở trên có bằng chứng chạy thật.
