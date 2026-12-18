# Hoàn thiện trải nghiệm sản phẩm sau kích hoạt v2

Ngày 03/11/2026. Giữ migration 0005, protocol v2, tám frontend và backend hiện hữu. Không ceremony, migration mới, seed hoặc giao dịch kiểm chứng trên DB đang phục vụ người dùng. Không sửa dữ liệu đã ký hay artifact v1.

## Vấn đề đã sửa

- Hai cửa hàng thiếu trang tài khoản: thêm `/eshop/account` và `/partner/account`, thông tin đăng nhập, địa chỉ mặc định, thêm/xóa có xác nhận, liên kết đơn hàng và quyền lợi. Xóa địa chỉ không thay snapshot nhận hàng của đơn đã đặt. Không thêm luồng ví vào mua hàng thông thường.
- Header mất khi cuộn và menu không có trang hiện tại: header mua sắm sticky, `aria-current`, màu/nền/gạch nhấn riêng, hover và focus bàn phím riêng. Giữ Segoe UI/Arial hỗ trợ tiếng Việt và xanh dương/trắng; giảm chiều cao header trên điện thoại.
- Tải địa phương thất bại khiến form không có cách tiếp tục: có trạng thái lỗi, nút tải lại và giữ nội dung đã nhập.
- Mất phản hồi sau tạo đơn: endpoint đọc quote bổ sung mã đơn đã ghi nhận theo đúng holder; reload checkout có đường dẫn tới đơn, khóa đặt lại. Giữ kiểm tra idempotency/quote của backend; khóa thao tác ngay khi bắt đầu để tránh hai event click cùng lúc.
- Ví mở sau khi chờ mạng có thể bị chặn popup: mở cửa sổ từ thao tác click rồi điều hướng tới URL do server cấp; giữ cách mở cùng tab. Kiểm tra cache URL đúng origin/path/id/state, kiểm tra backend trước khi dùng lại; handoff hết hạn/sai phiên được bỏ ở trình duyệt rồi tạo lượt mới theo yêu cầu người dùng.
- Checkout đọc lại backend khi quay về/focus/visibility hoặc thông báo hợp lệ từ đúng popup. Callback/postMessage không phải bằng chứng. Hiển thị hạn giao dịch và hạn yêu cầu riêng; không cho đặt đơn hoặc tiếp tục xác minh đã hết hạn.
- Wallet cập nhật hạn theo thời gian và trạng thái khi quay lại; phân biệt hết hạn, thu hồi, thay thế, nguồn không còn tin cậy và gói cũ. Chặn nút đồng ý khi đã biết thiếu xác nhận phù hợp; tự mở vùng xin cấp/nhận khi thiếu gói. Hai attestation B2B cần đúng doanh nghiệp/kỳ và reconciliation digest. Worker và backend vẫn tự kiểm tra đầy đủ.
- Nút thu hồi của Issuer ABC từng trả APP_FORBIDDEN do thiếu đường dẫn ở app boundary: chỉ cho phép POST `/api/attestations/{id}/revoke` từ ABC Business. Endpoint vẫn yêu cầu vai trò Issuer, khóa bản ghi và kiểm issuer sở hữu; không mở quyền cho doanh nghiệp, khách hàng hoặc nguồn khác.
- Một nhãn thanh toán lịch sử còn hiển thị tiền tố ID `seed-pay`: thay nhãn lượt bằng số thứ tự, giữ nguyên ID/backend/history. Trang thành viên giải thích chứng từ cũ có thể thiếu chi tiết hàng hóa, mốc thu tiền hoặc hoàn tiền, liên kết xem đơn và hướng liên hệ nhân viên. Không tuyên bố mua thêm/mở lại ví có thể sửa chứng từ thiếu.

- Trang ưu đãi và lựa chọn ở checkout hiển thị đủ ba điều kiện từ policy đang hoạt động qua trường eligibility chỉ đọc; bỏ mã policy khỏi nhãn giới thiệu. Không thay policy_id lưu trên ưu đãi hoặc predicate được ký trong request.

## Kiểm chứng

Hai luồng trước sửa đã được chạy lại trên DB/keys riêng: 2/2 Chromium PASS, không chỉ dựa trên báo cáo cũ. Runtime trước sửa đã được mở bằng Chromium: tám app HTTP 200, API protocol 2.

| Kiểm tra | Kết quả |
| --- | --- |
| `npm run apps:build` | TypeScript và build tám app PASS trên source cuối |
| `npm run web:build` | TypeScript và build legacy PASS trên source cuối |
| `.venv\Scripts\python.exe -m pytest tests -q --tb=short` | 72 PASS ở lượt hồi quy toàn bộ; sau thay đổi cuối chạy tiếp nhóm liên quan dưới đây |
| `pytest tests/test_v2_runtime.py tests/test_ecosystem.py tests/test_commerce.py -q --tb=short` | 21 PASS sau sửa quyền thu hồi và API điều kiện ưu đãi; gồm DB adapter/signature/proof, role/ownership, expiry/revocation, sai version/digest/context/session, replay/retry và commerce |
| Chromium v2 + legacy | 8 PASS, exit 0: hai luồng v2 và sáu ca v1; thêm hết hạn yêu cầu bằng browser clock, thu hồi thật bằng nút Issuer ABC, thiếu một attestation B2B trước khi nhận đủ, request privacy đệ quy |
| Chromium UX/role | 7 PASS, exit 0, 1,4 phút: tám app, tài khoản/địa chỉ, active/sticky/focus, 360/390/768/1366, popup/same-tab, ưu đãi, khôi phục đơn và không đủ điều kiện v2 |
| Dữ liệu/artifact | 38 bảng gốc giữ mọi bản ghi/cột cũ; 4 manifest/20 pinned files khớp hash; PostgreSQL healthy, 127.0.0.1:15440; migration 0005/protocol 2, hai circuit/policy v2 đúng pin/params, 95 issuance v1 và không có issuance v2 tạo trên DB hiện hữu |

Tổng cộng 15 ca trình duyệt khác nhau đạt trong hai lượt cuối (7 UX/role và 8 proof/legacy), không cộng lượt trước sửa vào tổng này.

Một deprecation warning Starlette/httpx có sẵn; không cài/nâng cấp công cụ để che warning. Các lỗi trong các lượt UI trung gian được sửa và chạy lại: nhãn ID thanh toán lộ tiền tố, phân tuyến thu hồi ABC; bộ chọn form/confirmation và browser clock của test harness. Không coi các lượt thất bại đó là PASS.

Lệnh Chromium (đều tạo DB/keys tạm, không ghi DB đang phục vụ):

```powershell
$env:ZKP_V2_TEST='1'
$env:ZKP_NO_RESTORE='1'
.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/v2.spec.ts tests/e2e/flows.spec.ts tests/e2e/product.spec.ts tests/e2e/eligibility.spec.ts tests/e2e/vault.spec.ts
.venv\Scripts\python.exe scripts/test_browser_isolated.py tests/e2e/product-ux.spec.ts tests/e2e/ecosystem.spec.ts --grep 'Both stores|Historical evidence|V2 insufficient|Catalog URL|Authenticated application|Blocked popup|Product copy'
```

V2 khách hàng chuẩn bị 9 đơn bằng API nghiệp vụ của DB test, đơn thứ 10 và duyệt/nhận/consent/proof/acceptance/đặt đơn đi qua UI. Kịch bản doanh nghiệp qua bốn origin, đối soát trước hai chữ ký, nhận thiếu một gói bị chặn rồi nhận đủ để xác minh và ra quyết định riêng. Không phát sinh nguồn/gói v2 trong DB hiện hữu chỉ để tạo bằng chứng.

Các ca khôi phục mất phản hồi chạy sau khi backend đã commit (cả presentation và đơn hàng). Trường hợp thiếu điều kiện không gửi presentation. Trường hợp handoff hết hạn trên UI dùng phản hồi 410 có kiểm soát trong DB test; hết hạn request trên UI dùng browser clock. Backend có ca hết hạn request/credential ký thật, thu hồi, replay và sai context độc lập.

Bằng chứng cục bộ: `.local/product-ux/{baseline-e2e-results.json,proof-and-legacy-results.json,ux-final-results.json,verification-summary.json,preservation-result.json,runtime-registry.json}`; ảnh tài khoản hai cửa hàng tại cùng thư mục. Không lưu dump/keys hoặc private request body vào báo cáo.

Network kiểm tra request xuất trình và mọi payload gửi tới hai origin Verifier, duyệt đệ quy các trường lồng nhau; không lưu opening/witness hoặc body riêng vào báo cáo. Dữ liệu riêng lấy từ `/deliveries` ở Holder là nguồn nhận hợp lệ, không phải dữ liệu gửi cho Verifier. Kiểm tra này có phạm vi các hành trình quan sát, không phải chứng nhận mọi kênh ngoài hệ thống.

## Giới hạn giữ nguyên

Lịch sử tổng hợp cũ thiếu chứng từ bị từ chối cấp v2. Chưa có chức năng khôi phục các chứng từ không tồn tại; nhân viên phải có nguồn xác thực trước khi có kế hoạch bổ sung/migration riêng. Không tự sửa lịch sử, loại bỏ đơn khỏi cửa sổ, cấp lại hàng loạt hoặc suy diễn số liệu. Mua hàng thông thường vẫn hoạt động.

Thanh toán, giao hàng và nguồn tổ chức vẫn mô phỏng; không tích hợp ngân hàng/nhà vận chuyển. Địa chỉ giới hạn sáu phường Hà Nội. Không kiểm thử điện thoại vật lý, tải lớn hoặc chứng nhận WCAG đầy đủ. Trang tài khoản dùng API địa chỉ hiện có (thêm/xóa); chưa bổ sung sửa email/mật khẩu/địa chỉ tại chỗ.

## Sử dụng

Mở ABC Shop http://abc-shop.localhost:5311 và Lumi Home http://partner-store.localhost:5313. Tài khoản ở header quản lý địa chỉ; chọn đơn hàng để theo dõi thanh toán. Mua không ưu đãi không cần ví. Có lỗi mạng sau đặt đơn: tải lại URL checkout đã lưu rồi mở đơn đã ghi nhận; không tạo lại giỏ để thử đặt lần nữa.

Hai hành trình nguồn → cấp → ví → proof → acceptance/checkout hoặc quyết định độc lập: [hướng dẫn UI v2](ecosystem-demo.md). Tài khoản/giới hạn triển khai và cách chạy kiểm thử riêng ở tài liệu đó và README; không đưa tài khoản hay hướng dẫn trình diễn vào giao diện sản phẩm.

## Runtime bàn giao

Đã chạy `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1` sau khi dọn đúng các process/DB test. API healthy, `/api/apps/protocol` trả version 2; legacy và tám frontend đều HTTP 200. Chromium mở bản thật của Lumi Home, xác nhận điều kiện 5 triệu/10 đơn/5%, tiêu đề và sticky mobile không tràn ngang. Ảnh `.local/product-ux/runtime-offers-1366.png`, `runtime-sticky-390.png`; kết quả 11 kiểm tra tại `runtime-health.json`. Giữ nguyên Compose project/database/credentials/volume/port 15440; không commit, push hoặc deploy.

Đợt thiết kế lại tiếp theo tách biệt với đợt sửa chức năng trong báo cáo này: xem [design-refresh.md](design-refresh.md), có bố cục/component mới và ảnh đối chiếu cùng viewport. Không dùng kết quả kiểm thử cũ ở đây thay cho bằng chứng chất lượng giao diện mới.
