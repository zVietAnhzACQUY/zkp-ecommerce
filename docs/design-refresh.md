# Thiết kế lại giao diện theo nhóm ứng dụng

Thực hiện 03–04/11/2026, chốt kiểm tra ngày 04/11/2026. Mã frontend được chỉnh trực tiếp tại E:\zkp-ecommerce. Không thay backend/API contract, schema, policy, các kiểm tra bảo mật, khóa, credential/attestation hoặc artifact. Tám frontend/origin độc lập được giữ nguyên.

## Đối chiếu hình ảnh

Mở `.local/design-refresh/index.html` để chọn trang và chuyển Desktop/Mobile. 33 trang × 2 viewport tạo 66 cặp trước/sau (132 ảnh). Desktop 1440×1000, mobile 390×844; ảnh toàn trang được chụp từ cùng viewport, vì vậy chiều cao ảnh thay đổi theo thiết kế. Tài khoản và bản ghi cho ảnh được chuẩn bị trên DB test riêng, cùng quy trình/sản phẩm/trạng thái; mã đơn có thể khác giữa hai lượt.

Không dùng tổng số test làm bằng chứng thẩm mỹ. Ảnh trước, ảnh sau và bản kê viewport được lưu riêng ở `.local/design-refresh/before` và `after`. `scripts/design-comparison.mjs` kiểm cặp viewport, tạo bảng đối chiếu HTML chỉ dùng cục bộ, không đưa vào website sản phẩm.

## Các trang đã thiết kế lại

| Nhóm/trang | Thay đổi về cấu trúc và nội dung |
| --- | --- |
| Lumi Home: trang chủ | Hero bằng ảnh không gian, thẻ sản phẩm thật có giá từ API, danh mục bằng ảnh, dãy sản phẩm, khối bộ sưu tập theo nhu cầu; bỏ khối khẩu hiệu dài ở cuối. Header chia thương hiệu/tìm kiếm/tài khoản/giỏ và điều hướng, footer theo nhu cầu mua sắm. |
| ABC Shop: trang chủ | Cùng cơ sở chức năng, nhưng nhận diện chữ ABC, nền xanh dương rõ, ảnh góc làm việc và danh mục theo công năng. Không dùng lại hình trưng bày gia dụng của Lumi Home. |
| Hai catalog | Sidebar danh mục desktop, bộ lọc và sắp xếp rõ, số kết quả, trạng thái URL và chip bỏ lọc. Thẻ ảnh/tên/giá/hành động; bỏ nhãn Tuyển chọn lặp lại. Mobile dùng bộ lọc gọn và hai cột ảnh. |
| Chi tiết sản phẩm | Gallery ảnh lớn, vùng giá/tồn/số lượng/thêm giỏ tách rõ; thông tin sản phẩm và giao nhận theo accordion. Không tạo biến thể, đánh giá, khuyến mại hoặc cam kết bảo hành không có dữ liệu. |
| Giỏ/checkout | Danh sách sản phẩm và summary chi phí riêng; checkout có tiến trình, vùng địa chỉ, phương thức và xác nhận. Ưu đãi ABC là lựa chọn trong checkout Lumi Home; ví chỉ xuất hiện khi chọn ưu đãi và có request. Giữ phục hồi quote/order/idempotency khi mất mạng hoặc quay về ví. |
| Tài khoản/địa chỉ | Rail điều hướng tài khoản, card đăng nhập, lưới địa chỉ, vùng thêm địa chỉ mở khi cần. Đơn cũ giữ snapshot địa chỉ ban đầu. |
| Danh sách/chi tiết đơn | Bộ lọc theo trạng thái và mã đơn; card đơn có trạng thái/tổng tiền. Trang chi tiết tách trạng thái và bước tiếp theo, hàng hóa/lịch sử, thanh toán và thao tác hủy. |
| Customer Wallet | Workbench mở ví, vùng yêu cầu chia sẻ ưu tiên, card xác nhận, nguồn cấp/nhận riêng. Số liệu riêng và thông tin bảo vệ ví có thể mở xem; xác nhận hết hạn/thu hồi nằm trong lịch sử gọn. Giữ cảnh báo mất mật khẩu/backup và mọi kiểm tra trước tạo proof. |
| ABC Business / Business Partner | Workspaces theo vai trò, thống kê từ hồ sơ thật, hàng chờ có bộ lọc, master/detail. Mobile chuyển giữa danh sách và chi tiết, không dồn cả hai thành trang dài. Hồ sơ, dữ liệu nguồn và ví ở các mục riêng. Quyết định hợp tác vẫn độc lập với xác minh. |
| Hai Issuer | Tách Tổng quan & đối soát khỏi Đơn & sự kiện nguồn. Tiến trình dùng trạng thái backend, context/cut-off và hành động tiếp theo. Cấp xác nhận có hàng chờ/filter/phân trang và preview số liệu riêng. |
| Platform Admin | Shell riêng, vùng tổ chức/registry/policy/circuit/audit, thanh tìm kiếm và bảng có phân trang; các trạng thái và version giữ đúng backend. Công cụ kỹ thuật giữ ở route Admin đã có quyền. |
| Đăng nhập tám app | Bố cục hai phần, nhận diện ứng dụng và tác vụ rõ, form đăng nhập/đăng ký có phân cấp; không gợi ý tài khoản hoặc mật khẩu mẫu. |

## Những trang chỉ chỉnh nhẹ, không coi là thiết kế lại toàn bộ

- Trang điều khoản, giao nhận, liên hệ và quyền riêng tư: giữ nội dung, áp dụng typography/header/footer mới.
- Trang thành viên ABC: giữ cấu trúc hạng/điều kiện/chứng từ; nhận hệ chữ và khung cửa hàng mới.
- Form nhập CSV/sự kiện nguồn và đồng bộ: giữ cấu trúc trường và quy trình, áp dụng shell/spacing/bảng mới. Không viết lại công cụ nhập nguồn.
- Form quản lý sản phẩm/tồn/ưu đãi của nhân viên: giữ các trường và thao tác nghiệp vụ, thay shell/bảng/ảnh. Trang xử lý đơn và hàng chờ phát hành được tổ chức lại rõ hơn.
- Nội dung trong các bảng registry/circuit/audit: giữ các cột và hành động có quyền; thay khung điều hướng, tìm kiếm, phân trang và phân cấp chữ.
- Legacy/research tại localhost:5179 không nằm trong phạm vi nâng cấp thẩm mỹ tám app; chỉ giữ tương thích chức năng dùng chung.

## Hệ thiết kế và ảnh

Hệ chữ Segoe UI/Arial hỗ trợ tiếng Việt; chữ logo Lumi Home dùng Georgia, nhãn phụ dùng Segoe UI. Đặt lại phân cấp tiêu đề, giá, nội dung và metadata. Hai cửa hàng chủ đạo xanh dương/trắng, hình chất liệu trung tính; các workspace có nhận diện theo vai trò nhưng dùng cùng quy tắc biểu mẫu và hàng chờ. Menu đang chọn và focus bàn phím dùng tín hiệu riêng.

14 ảnh minh họa được tạo bằng **built-in image_gen**, gồm 12 sản phẩm và 2 banner. Đã xem ảnh đầu ra, đối chiếu mô tả hàng hóa và lưu bản JPEG chất lượng 90 tại `apps/web/public/media/catalog` (tổng khoảng 2,77 MB); không có phụ thuộc ảnh ngoài. Prompt đầy đủ, nguồn tạo và từng đường dẫn ở [design-assets.json](design-assets.json). Giữ nhãn Ảnh minh họa. Đây không phải ảnh chứng minh hàng thật đã được nhập kho.

`media.ts` chỉ ánh xạ đúng các đường dẫn SVG catalog hiện hữu sang ảnh trình bày; không sửa image ID trong DB, đơn hàng, metadata hoặc chữ ký. Ảnh custom và fallback giữ nguyên. Giá/tồn/danh mục/số đơn/trạng thái đều từ API hiện hữu, không tạo số đánh giá, điểm uy tín hoặc badge bán chạy giả.

## Kiểm chứng

Lượt chốt ngày 04/11: **12/12 ca browser đạt** trên bản build cuối, không skip/retry. Báo cáo máy đọc tại `.local/design-refresh/design-v2-results.json`. Runner dùng database, issuer keys và log riêng; không ghi giao dịch vào database đang phục vụ. Đã mở và xem ảnh của các bố cục cửa hàng, checkout, ví/consent, hàng chờ doanh nghiệp, Issuer và Admin; kết quả chức năng dưới đây không thay cho ảnh đối chiếu.

| Phạm vi | Kết quả |
| --- | --- |
| Build và kiểu | `npm run apps:build` đạt cho cả tám app; `npm run web:build` đạt cho frontend dùng chung/legacy. |
| Ảnh trước/sau | 33 trang × desktop/mobile = 66 cặp; cùng viewport 1440×1000 và 390×844. Không tràn ngang trong 66 ảnh sau. |
| Responsive và thao tác | Browser kiểm tra 360/390/768/1366, menu đang chọn, focus bàn phím, header bám, tìm kiếm có dấu/trạng thái URL, lọc và bỏ lọc khi không có kết quả. Giỏ cập nhật số lượng từ phản hồi thành công; ảnh tải từ đường dẫn cục bộ. |
| Tài khoản và mua hàng | Thêm/xóa địa chỉ, giữ snapshot đơn cũ, checkout thường, mất phản hồi sau khi backend đã tạo đơn và khôi phục đúng đơn; không tạo đơn trùng. |
| Wallet handoff | Popup và popup bị chặn/cùng tab, đăng nhập, refresh khi ví khóa, từ chối, request hết hạn và quay lại đúng checkout, giữ giỏ. |
| Luồng khách hàng v2 | Nguồn phát sinh qua đơn ABC thật trong DB test → adapter/snapshot → cấp và nhận credential v2 → proof cục bộ ba điều kiện → Lumi Home acceptance → áp ưu đãi/đặt đơn. Kiểm tra không đủ điều kiện, hết hạn, thu hồi và mất phản hồi presentation sau commit. |
| Luồng doanh nghiệp v2 | Hai nguồn → chốt/đối soát cùng tập bàn giao → hai attestation → request → proof thật → Business Partner acceptance → quyết định riêng. Thiếu một attestation bị chặn trước khi có cặp phù hợp. |
| Dữ liệu ra Verifier | Kiểm tra đệ quy payload presentation và request gửi từ origin Verifier: không có secret/opening/witness hoặc các chỉ số riêng S/N/C/T/H/D. |

Hai luồng dùng chữ ký Ed25519 và Groth16 thật, không mock kết quả xác minh. Lỗi tràn tại 768px được định vị bằng bounding boxes và sửa width, không che bằng `overflow:hidden`. Không chạy lại ceremony hoặc đổi bảo đảm mật mã để làm UI chạy qua.

Hồi quy bổ sung legacy: 4/6 ca đạt ở lượt đầu; hai ca còn lại phát hiện sidebar che thao tác do liên kết bỏ qua điều hướng chiếm ô grid khi thiếu CSS nền. Đã đưa CSS cần thiết vào module dùng chung, đặt kích thước SVG và sửa định vị liên kết; chạy lại hai ca mua hàng/doanh nghiệp đều đạt. Không dùng force-click hoặc bỏ kiểm soát quyền. Kết quả gốc và lượt sửa lưu tại `.local/design-refresh/legacy-regression-initial.json` và `legacy-regression-fixed.json`. Giao diện legacy không được tính là trang đã thiết kế lại.

Lệnh nghiệm thu chính (PowerShell, từ thư mục dự án):

```powershell
npm run apps:build
npm run web:build
$env:ZKP_V2_TEST='1'
$env:ZKP_NO_RESTORE='1'
$env:ZKP_DESIGN_PHASE='after'
.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/design-capture.spec.ts tests/e2e/design-interactions.spec.ts tests/e2e/v2.spec.ts tests/e2e/product-ux.spec.ts tests/e2e/ecosystem.spec.ts --grep 'Design comparison|Redesigned stores|Issuer review|V2 source|V2 reconciled|Both stores|Historical evidence|V2 insufficient|Catalog URL|Authenticated application|Blocked popup|Product copy'
node scripts/design-comparison.mjs
.venv\Scripts\python.exe scripts/preserve_existing_data.py compare .local/design-refresh/data-before.json
```

Ảnh consent và xác nhận thực trong luồng test: `.local/design-refresh/wallet-consent-v2.png`, `wallet-consent-v2-mobile.png` và `wallet-with-credential.png`. Ảnh kết quả ưu đãi và quyết định hợp tác lưu cùng báo cáo dưới `.local/design-refresh/e2e`. Bảng đối chiếu có thể chọn cả desktop/mobile và mở ảnh gốc; hai ảnh tóm tắt là `comparison-lumi-home-desktop.png` và `comparison-lumi-home-mobile.png`.

Lượt ảnh E2E cuối đưa trang về đầu và bỏ focus trước khi chụp toàn trang để không làm lệch vị trí sidebar/header trong ảnh. Chạy lại `tests/e2e/v2.spec.ts`: **2/2 đạt**, lưu `v2-visual-results.json`; luồng proof khách hàng lần này tiếp tục ở viewport 390×844, có kiểm tra tràn ngang trước chấp thuận. Đây là kiểm tra bổ sung cho ảnh và mobile, không thay thế lượt 12 ca ở trên.

Runner của lượt ảnh trả lỗi ở bước khôi phục server sau khi hai test đã đạt: `Get-NetTCPConnection` còn trả bản ghi Listen/PID 0, trong khi bind cổng thành công. `scripts/start.ps1` đã đổi preflight sang thử bind loopback độc quyền rồi đóng socket. Đã kiểm chứng cổng 8019 có listener thật bị từ chối trước khi khởi chạy process; sau khi đóng listener thử, script khởi động thành công. Không kill PID 0, đổi cổng hoặc thay cấu hình Windows.

## Bảo toàn dữ liệu và runtime

Đối chiếu hash tất cả cột/dòng gốc trong **41 bảng**: giữ nguyên, không có dòng mới ở database hiện hữu. Bốn manifest v1/v2 và toàn bộ file artifact được pin trong manifest giữ nguyên hash. Schema vẫn `0005`, v2 vẫn bật; database hiện hữu giữ 95 issuance v1, chưa tự phát hành thêm v2. Không reset, seed đè, sửa credential đã ký, commit, push hoặc deploy.

Docker Desktop chưa chạy ở đầu lượt kiểm tra bổ sung ngày 04/11; đã khởi động bản có sẵn và dùng `docker compose up -d --no-deps db` cho riêng DB dự án. PostgreSQL healthy với mapping `127.0.0.1:15440:5432`, Compose project/credentials/volume cũ được giữ nguyên. Các bản ghi kiểm thử được tạo và dọn trong database tạm riêng.

Sau nghiệm thu, khôi phục server qua `scripts/start.ps1`. API 8019, legacy 5179 và tám origin 5311–5318 đều HTTP 200; HTML của từng origin khớp đúng file build riêng. Kết quả chỉ đọc, không có secrets, tại `.local/design-refresh/runtime-check.json`.

## Giới hạn

Chưa có đánh giá sản phẩm/biến thể hoặc API so sánh sản phẩm nên không tạo các phần này. Ảnh là minh họa sinh bằng AI. Thanh toán, giao hàng và nguồn tổ chức vẫn là môi trường thực nghiệm cục bộ; không thêm tích hợp ngoài hay thông tin đảm bảo không có thật. Lịch sử thiếu chứng từ vẫn không được tự chuyển thành credential v2. Chưa kiểm tra trên điện thoại vật lý hoặc chứng nhận WCAG đầy đủ.
