# Kiến trúc và dữ liệu sản phẩm thực nghiệm

02/11/2026. Mở rộng modular monolith hiện tại; không đổi Circom relation hoặc trusted setup.

```mermaid
flowchart LR
  Customer[Khách hàng] --> EShop[E-Shop catalog / giỏ / COD]
  EShop --> Order[Đơn hàng và tồn kho]
  Operator[Nhân viên đúng cửa hàng] --> Order
  Order -->|hoàn tất / hoàn tiền| Source[Nguồn chi tiêu E-Shop]
  Source --> Issuance[Snapshot và Ed25519]
  Issuance --> Wallet[Ví AES-GCM cục bộ]
  Customer --> Partner[Partner catalog / checkout quote]
  Partner --> Consent[Chấp thuận đúng giao dịch]
  Wallet --> Consent
  Consent --> Worker[Groth16 Web Worker]
  Worker --> Verify[Verify + registry + exact signals]
  Verify --> Grant[Grant giảm tiền vào đúng quote]
  Grant --> COD[Đặt COD từ giá server]
  MP[Marketplace: cohort và t/c] --> BW[Business / ví / hồ sơ]
  LG[Logistics: đối soát và h/d] --> BW
  BW --> Verify
  Verify --> Evidence[Hồ sơ VERIFIED]
  Evidence --> Decision[Partner quyết định riêng]
```

## Ranh giới route và quyền

| Nhóm route | Công việc | Quyền dữ liệu |
| --- | --- | --- |
| `/eshop`, `/partner` | Catalog, tìm/lọc/sắp xếp, chi tiết; giỏ/địa chỉ/checkout/đơn | Catalog công khai theo store; giao dịch/địa chỉ chỉ Customer sở hữu |
| `/eshop/membership` | Chi tiêu hiện tại, tier/progress và snapshot | Chỉ Customer; Partner không đọc được API membership |
| `/wallet` và panel trong checkout/case | Nhận, mã hóa, backup, consent/prove | s và opening trong thiết bị; trạng thái server chỉ theo sở hữu |
| `/operations` | Đơn/tồn/catalog/ưu đãi hoặc nguồn/cohort/cấp | E-Shop/Store quản lý đúng org; Marketplace/Logistics đúng nguồn |
| `/business` | Profile, báo cáo/đơn nội bộ, kỳ, attestations, case | Business ID từ phiên, không tin business_id query từ Holder |
| `/business-partner` | Hồ sơ, request theo kỳ, receipt, quyết định | Chỉ case partner_id của mình, không report/counters |
| `/research`, `/workspace` | Đối chứng/số đo và công cụ nghiên cứu đã có | `/workspace` vẫn kiểm tra role backend; không thay thế storefront |

Mỗi nhóm dùng layout và nhiệm vụ riêng. Các link đổi không gian tải lại trang và khóa bộ nhớ ví; ciphertext IndexedDB vẫn giữ để mở lại. Trong cùng checkout, proof xong cập nhật giao dịch tại chỗ. Cookie HttpOnly SameSite strict, Origin/CSRF được giữ nguyên. Login giới hạn 30/IP/phút và 6/IP/tài khoản/phút, registration12/IP/phút; phù hợp trình diễn nhiều tổ chức mà vẫn giới hạn dò cùng tài khoản.

## Schema bổ sung (migration0002)

`commerce.stores/categories/products`: store/catalog/image/price/stock/version; giá và stock có CHECK. Image là asset SVG gốc local, không HTML/URL tùy ý. Product edit kiểm tra cả version và stock mong đợi, tránh form cũ ghi đè tồn sau khi một đơn mới đặt.

`commerce.carts/cart_items`: UNIQUE(user,store), revision, qty1..99. Giỏ đọc giá hiện hành từ product. Giới hạn giá trị giỏ10^14 VND để giữ miền tiền và JSON an toàn. Cart mutation khóa row và làm quote hiện hành STALE.

`commerce.addresses`: scoped user. Quote lưu snapshot địa chỉ đã được kiểm tra sở hữu; không dùng địa chỉ từ client gửi trực tiếp vào order.

`commerce.orders/order_lines/order_events/refunds`: tổng tiền và giá tại lúc đặt bất biến, tiền hoàn cộng dồn, provenance SEED/UI/TEST, actor/time/event. Unique quote và(user,idempotency) chống duplicate. Refund unique(order,key), kiểm tra payload khi retry. Không xóa lịch sử khi hủy/hoàn tiền.

`verifier.offers`: policy Gold/Platinum, phần trăm, min order, max discount, scope category hoặc toàn store, thời hạn, active/version. Rule được dùng: một offer mỗi order, không cộng dồn; không mô phỏng engine khuyến mại rộng hơn.

`verifier.checkout_quotes`: cart/revision/fingerprint, snapshot lines/địa chỉ/giá/offer, op/request, deadline, state và mức giảm đã grant. Verifier DB role được cấp quyền ở schema verifier để ghi grant cùng acceptance, nhưng không được đọc source/commerce/passwords. Module checkout dùng owner connection kiểm tra lại dữ liệu store của mình; process chung vẫn thuộc trust assumptions.

`source.business_profiles/cohorts`: profile được Business cung cấp; manifest/version/FROZEN/STALE và Logistics PENDING/RECONCILED. Sửa nguồn làm trạng thái stale/pending và thu hồi theo Issuer. Issuance thêm period_start/end, giữ tương thích với đề nghị cũ không chọn kỳ.

`verifier.business_cases`: bản profile tại lúc gửi, Holder/business/partner, kỳ/mục đích, request/result và decision riêng. Không có cột counters/order list. CaseSUBMITTED→REQUESTED→VERIFIED→APPROVED/DECLINED. Không có quyết định tự động từ proof.

## Vòng đời tồn kho và tiền

1. Đặt COD: khóa cart, các products theo ID, quote; kiểm tra fingerprint/revision/giá/active/qty/offer/evidence; trừ stock, ghi order/lines/event, đánh dấu quoteORDERED và xóa cart trong một transaction.
2. State staff: PENDING→CONFIRMED→SHIPPED→DELIVERED→COMPLETED. Customer chỉ được hủy PENDING/CONFIRMED. Hủy khóa sản phẩm và hoàn stock một lần; không thể quay lại PENDING.
3. Hoàn tất E-Shop mới upsert một source order duy nhất theo order ID. Source thay đổi thay thế credential cũ để snapshot mới phản ánh dữ liệu hiện tại. Partner order không góp vào chi tiêu E-Shop.
4. Refund sauCOMPLETED: tổng hoàn không vượt subtotal-discount, shipping không hoàn trong demo. Partial refund không tự nhập tồn. Full return đầu tiên của đơn UI có thể nhập lại toàn bộ hàng một lần; không restock lịch sử seed (seed không trừ tồn ban đầu).
5. Seed có nhãn và timestamp ngoài/trong cửa sổ; không được cộng lần hai. Đơn source đã có được phản chiếu thành lịch sử order, dùng source_id cũ. Tính 12 tháng theo tháng lịch và refund cut-off như protocol.

## Acceptance gắn nghiệp vụ

Offer request do module store tạo từ offer được nhân viên công bố, không cho Customer chọn threshold tùy ý. Request vẫn cùng cấu trúc protocol; operation_id resolve ra quote server. Holder claim khóa session_binding và q.

Verifier kiểm tra chữ ký/signals/proof ngoài transaction CPU. Transaction khóa request→quote/case→offer nếu có→keys→attestations, recheck và ghi result/redemption cùng mức giảm quote hoặc receipt case. Cart mutation khóa cart→quote; thứ tự commit quyết định grant có còn dùng được. Source/offer/policy bị đổi được kiểm tra lại trước order/decision; keys/status locked khi dùng evidence. Case đã quyết định là bản ghi lịch sử, không tự hợp thức hóa nguồn mới.

Quote deadline10 phút, request5 phút. Acceptance chỉ ghi mức giảm từ offer snapshot server, không nhận discount frontend. Giá, giỏ, scope, offer version, hạn, policy/key/attestation được recheck lúc đặt. Quote cũ không thể đi sang order khác. Nhiều quote trên cùng giỏ: đặt một đơn làm các quote khác stale và revision đổi.

Mất phản hồi sauverify: quote đã được grant vẫn lưu server; reload URL chứa quoteID khôi phục tổng tiền. Retry presentation giữ nguyên public payload và idempotency key trong sessionStorage; không lưu witness ở đó. Retry đặt COD giữ key theo quote và unique DB; không áp ưu đãi/đặt đơn hai lần.
