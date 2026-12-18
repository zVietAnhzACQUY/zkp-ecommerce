# Dữ liệu tiết lộ và đánh giá theo bằng chứng

> Phạm vi lịch sử: các bảng thời gian và payload cũ dưới đây thuộc bộ đối chứng v1/Node khi tài liệu được viết. Giữ chúng làm bằng chứng cũ, không gọi là benchmark browser v2. Thực nghiệm v2 dùng hai khóa nguồn độc lập cho B2B, ba phương án có cùng metadata/context và mẫu browser mới: xem [báo cáo v2](experiment-v2-report.md), [phương pháp](../experiments/v2/README.md) và [danh sách dữ liệu tiết lộ v2](experiment-v2-privacy.md).

## Thông tin mỗi bên được nhận

| Bên | Được biết | Không tự được quyền đọc |
| --- | --- | --- |
| E-Shop | Giao dịch/địa chỉ của mình, nguồn chi tiêu, snapshot và opening mình cấp | Giao dịch Partner hoặc nguồn vận hành doanh nghiệp |
| Customer | Hai cửa hàng của mình, chi tiêu E-Shop hiện tại và snapshot, ví | Đơn/địa chỉ người khác |
| Partner Store | Giao dịch/địa chỉ tại store mình, policy, envelope/signature/proof, điều kiện đạt | Chi tiêu/lịch sử E-Shop, opening, s; membership API bị403 |
| Marketplace | Cohort/t/c và sự kiện nguồn Marketplace | Counters/logistics payload riêng qua API report |
| Logistics | Manifest đối soát, h/d và sự kiện nguồn Logistics | t/c trong report nguồn; cohort size vốn có thể đếm từ manifest |
| Business | Profile, các nguồn và báo cáo thuộc business của mình, hai attestations | Nguồn doanh nghiệp khác qua Holder API |
| Business Partner | Profile tự nguyện gửi, business ID/kỳ/mục đích, receipt và metadata/proof | t/c/h/d, source rows, private deliveries |
| Admin / hạ tầng | Registry, policy, tài khoản, audit giới hạn; OS operator có quyền hạ tầng | UI admin không cung cấp s/opening; không coi đây là chống OS admin |

Verified receipt không tự cho quyền đọc nguồn. Scope được thực thi trong SQL/API/response và test, không chỉ UI. Store order detail chỉ chứa goods của store, tiền/địa chỉ giao dịch hiện tại. Case payload không chứa counters/order list. Audit ghi actor/action/ID; API không ghi body/witness, exception schema không echo input.

Các lần trình cùng envelope có thể liên kết qua U/C/ID/signature; B mới không tạo unlinkability. Business ID cần lộ để đối tác xét hồ sơ. Issuer có thể ký nguồn giả; chữ ký chứng minh khóa đã ký, không chứng minh nguồn ngoài đời đúng. ZKP không thay auth hoặc đồng hồ thực. Không nộp proof là chưa chứng minh, không phải chứng minh không đạt.

## Ba phương án đối chứng

| Tiêu chí | Chỉ số thô có chữ ký | Điều kiện đã ký | ZKP hiện tại |
| --- | --- | --- | --- |
| Thuộc tính Partner nhận | spending hoặc t/c/h/d | boolean đủ điều kiện và policy | Quan hệ đủ điều kiện, envelope và proof |
| Đổi policy | Tính lại trên số đã lộ | Thường phải cấp chữ ký mới cho điều kiện mới | Dùng snapshot cho các policy được ví/backend cho phép |
| Kết hợp hai nguồn | Partner nhận hai bộ số | Hai nguồn ký điều kiện tương ứng, hoặc thêm bên tổng hợp | Hai nguồn ký hai C; một proof kiểm tra liên kết/quan hệ |
| Status/thu hồi | Cần thiết kế status | Cần thiết kế status | Registry online, fail closed |
| Chi phí | Truyền/tính/verify Ed25519 | Truyền/verify Ed25519 | Thêm witness/prove/verify Groth16 + artifact và setup |
| Rủi ro còn lại | Tiết lộ trực tiếp số liệu | Policy cố định có thể đủ cho bài toán đơn giản | Có thể liên kết, browser/XSS/ceremony/source trust |

Đo thực tế bằng `benchmarks/alternatives.mjs`:5 warm-up+1000 lần/config, ký/verify Ed25519 thật trên payload canonical trong RAM. Nó **không** đo cả DB/auth/status/mạng và không mô phỏng hai tổ chức ký độc lập ở baseline B2B; payload B2B tổng hợp dùng để so lượng dữ liệu/cost serialization/chữ ký. Không dùng thời gian baseline chữ ký một payload để tuyên bố tốc độ toàn giao thức hai Issuer.

| Baseline | Sign median | Verify median | JSON bytes |
| --- | ---: | ---: | ---: |
| Loyalty raw |0,0432ms|0,1055ms|250|
| Loyalty eligible |0,0426ms|0,1076ms|265|
| Business raw |0,0433ms|0,1090ms|265|
| Business eligible |0,0431ms|0,1090ms|366|

Máy i7-10850H, Node22.14; dữ liệu và thời điểm đo gốc ở `benchmarks/results/alternatives.json`. Số Groth16 warm5+30 ở `benchmarks/results/node.json` giữ nguyên vì source/R1CS/WASM/zkey không thay; source/vkey/artifact hashes kiểm tra khớp manifest. Cả hai nguồn đo được hiển thị trong `/research`, không điền số dashboard giả. Chưa có benchmark cold/warm30lần trên điện thoại hoặc đối chứng cả workflow API; ghi đây là giới hạn thực nghiệm.

## Đánh giá các tiêu chí người dùng yêu cầu

| Tiêu chí | Bằng chứng trong hệ thống mới | Giới hạn kết luận |
| --- | --- | --- |
| Hoàn chỉnh nghiệp vụ | Catalog/filter/sort/detail/cart/address/COD/state/stock/refund/membership/partner order; E2E xuyên suốt | Mô phỏng, không thanh toán/giao vận thật; không LOT |
| Trải nghiệm ZKP tự nhiên | Offer tại checkout, consent/wallet tại chỗ, quote cập nhật và phục hồi mất mạng | Cần mở ví lại khi reload; nguồn vẫn cần cấp hợp lệ bởi nhân viên |
| Ranh giới trách nhiệm | Role/org/owner query, hai nguồn và key độc lập, hồ sơ/decision riêng | Process/máy/DB hạ tầng chung; không độc lập tổ chức thực |
| Bảo vệ khách hàng | Partner không đọc membership/source/delivery; network presentation không có spending/opening | Store biết giao dịch hiện tại; envelope liên kết được |
| Bảo vệ doanh nghiệp | Report issuer scope, Partner không report/counters; case receipt chỉ public context | Business ID/profile được chia sẻ; nguồn cố ý gian lận còn là trust assumption |
| UI và xử lý lỗi | Storefront/layout vận hành/business riêng; mobile QA; expiry/revoke/network/consent states; backend idempotency | Chưa kiểm thử accessibility toàn diện hoặc thiết bị vật lý |
| Giải thích/đánh giá | `/research`, số đo gốc, disclosure matrix, demo thành công/thất bại, manifest | Chưa audit độc lập, stress/production pentest |

Không truy cập mã hoặc chạy lại Bản Vị Việt. Vì vậy không kết luận đã kiểm chứng hệ thống mới tốt hơn hệ thống đó. Bảng đánh giá chỉ mô tả các tiêu chí và bằng chứng của repository này.
