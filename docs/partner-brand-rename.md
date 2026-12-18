# Thương hiệu hiển thị Partner Store: Nếp Nhà

Tên hiển thị dùng chung: `apps/web/src/product/brand.ts`, hằng `PARTNER_BRAND`. Vite dùng cùng cấu hình để tạo tiêu đề tab Partner Store. Không dùng tên thương hiệu làm định danh giao thức.

Đã cập nhật logo chữ, header/footer, trang chủ, sản phẩm, giỏ hàng, checkout, đăng nhập, đơn hàng, portal nhân viên, quyền lợi thành viên ABC, màn đồng ý trong ví và nhãn tổ chức ở Platform Admin. README và hướng dẫn hiện hành ecosystem-demo/ecosystem-architecture dùng tên mới. API dùng tiêu đề kỹ thuật trung tính; không đổi API routes hoặc schema nghiệp vụ.

Tổ chức `store` vẫn là chính tổ chức đã có. `organizationDisplayName` chỉ áp tên mới cho đúng ID này; không gán lại tổ chức hay diễn giải chữ ký thành một danh tính khác. `issuerName('store')` sử dụng tên mới trong ví. Không sửa tên lưu trên DB, nội dung giao dịch, credential, metadata, chữ ký hay bản ghi xác minh.

## Những chỗ giữ tên cũ có chủ đích

- `scripts/seed_commerce.py`, `scripts/seed_ecosystem.py`: định nghĩa fixture gốc; không chạy lại seed/setup và không cập nhật bản ghi hiện có. Tên tổ chức/cửa hàng đã lưu được ánh xạ khi hiển thị.
- `docs/legacy-product-readme.md`, `docs/product-demo.md`: tài liệu giai đoạn legacy, giữ nguyên nội dung lịch sử. Hướng dẫn hiện hành là README và ecosystem-demo.md.
- Bằng chứng kiểm thử cũ, screenshot/report và backup trong các thư mục kết quả cục bộ: giữ nguyên; không sửa bằng chứng cũ để mang tên mới.
- `tests/e2e/ecosystem.spec.ts`: tên cũ nằm trong biểu thức phát hiện nhãn cũ bị lọt ra UI, không phải nội dung sản phẩm. Selector hiện hành dùng tên mới; các kiểm tra handoff/audience/proof vẫn giữ nguyên.
- Tài liệu này ghi tên cũ “Lá Living” để giải thích thay đổi.

Giữ nguyên ABC Shop, Partner Store (tên vai trò kỹ thuật), package/origin/port/route, tài khoản/quyền, issuer/verifier ID, audience và domain constants; không đụng khóa, circuit hoặc artifacts. Không reset dữ liệu, chạy setup, commit, push hoặc deploy.

## Kiểm tra

TypeScript và build cả tám app cùng legacy đã PASS. Sáu ca Chromium acceptance PASS trong1,6 phút trên database/keys kiểm thử riêng, gồm luồng Partner checkout → Wallet → proof thật → áp ưu đãi, cùng-tab/từ chối, tám app và portal nhân viên/quản trị. Kiểm tra rõ tiêu đề tab, logo chữ và tên “Nếp Nhà yêu cầu xác minh” trong consent. Kiểm tra bố cục360/390/768/1366; đã xem screenshot checkout mới.

Số dòng và digest của cả39 bảng DB hiện có khớp trước/sau; cùng cluster và database OID. Snapshot ở `.local/brand-rename/database-before.txt` và `database-after.txt`. Không ghi lại hoặc sửa credential, chữ ký, giao dịch hay lịch sử xác minh.

Playwright có6/6 assertion test PASS; wrapper tự mở lại server gặp cổng5313 còn bị báo bận sau cleanup nên exit1. Đã chạy lại start script của workspace thành công: API health, legacy và tám app đều HTTP200 (health.json). Không coi exit của wrapper là PASS và không sửa cổng/process của dự án khác. Báo cáo browser lưu tại `.local/brand-rename/e2e-results.json`.
