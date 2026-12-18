# Báo cáo xác minh nguyên mẫu

Đây là báo cáo giai đoạn nguyên mẫu01/11/2026. Kết quả nâng cấp sản phẩm02/11 và đối chứng mới ở product-verification-report.md và disclosure-and-evaluation.md; các mục “chưa” dưới đây phản ánh thời điểm giai đoạn1.

Ngày chạy: **01/11/2026**, Asia/Ho_Chi_Minh. Workspace E:\zkp-ecommerce; tất cả số dưới đây là kết quả thực tế của lần chạy này. Không phải audit độc lập hoặc chứng nhận production.

## Các cổng đã chạy

| Lệnh / phép kiểm | Kết quả |
| --- | --- |
| pip dry-run only-binary + cài vào .venv Python3.14 | PASS; không cần runtime khác |
| Import FastAPI/SQLAlchemy/psycopg/cryptography + Ed25519 | PASS |
| `npm run vectors` | RFC8785/Hf/domains/Poseidon vectors đã tạo |
| Compile hai circuit với `--inspect` | PASS, không warning thiếu constraint |
| `node tests/witness.mjs` | **39** ca positive/negative PASS, witness hợp lệ còn chạy R1CS check |
| Local Powers of Tau + phase1/phase2 contribution, transcript verify, zkey verify | PASS cả hai circuit; power13 |
| `npm run test:crypto` | **3** test PASS; prove/verify thật cả hai circuit; sửa từng public signal thất bại |
| `python -m pytest -q` | **21** test PASS, một deprecation warning TestClient |
| `npm run web:build` | TypeScript + production build PASS |
| `npm run test:e2e` | **3** browser test PASS trong 28,3s trên production bundle |
| PowerShell Parser cho bootstrap/start/stop | PASS |
| start.ps1 → health → stop.ps1 → start.ps1 → health | PASS; đúng hai process tree, giữ DB/volume |
| `npm run benchmark` | 5 warm-up + 30 lần đo/circuit; JSON mẫu đã lưu |

Không gộp số test ở các framework thành số khẳng định về mức an toàn. 39 ca witness bao gồm Gold/Platinum đúng/sát biên, 3 triệu không đủ Gold, trần tiền, trần đếm, p-1, số âm, commitment/U sai, secret/r=0, 90% delivery, 5% cancel, biên95%/3%, mẫu0/nhỏ, d>h/h>t/c+h>t, threshold/sample overflow. Các lỗi witness in tên template/line khi negative test là kết quả mong đợi, không in giá trị witness.

## API/PostgreSQL

Kiểm thử thật trên PostgreSQL17.6 mới, không SQLite/mock verify. Có coverage:

- RFC8032 Ed25519, Python/Node golden canonical bytes/hash, field encoding, cửa sổ tháng/ngày nhuận/refund.
- Chữ ký sai, commitment thay đổi, key compromised, schema từ chối trường riêng và lỗi không echo giá trị bí mật.
- Exact-match public signals, B sai làm verify thất bại, sai phiên, nonce/context bị sửa, request hết hạn.
- Acceptance/idempotency/replay; hai submit đồng thời chính xác một VERIFIED và một REQUEST_CONSUMED, một redemption.
- Thu hồi sau khi pairing verify thật nhưng trước transaction acceptance: bị từ chối khi recheck.
- Business thực sự tạo một proof và nhận VERIFIED. Ghép sai business/U/kỳ/cutoff/cohort/rules bằng envelope được ký lại trong fixture đều CONTEXT_MISMATCH.
- Verifier không đọc source/delivery/issuance; Holder khác không đọc delivery, tenant đối tác khác không xem history.
- DB connection Verifier thực sự bị PostgreSQL từ chối SELECT source và password_hash.
- Crypto service lỗi trả UNAVAILABLE; không accept khi không kiểm tra được.
- CSV cohort đầy đủ khớp; bỏ một đơn thất bại đối soát; Business không được import nguồn.
- CSV điều chỉnh nguồn của Issuer thu hồi snapshot đã cấp và snapshot tiếp theo tính đúng từ nguồn sửa.
- SHA256 các artifact, source và checks library khớp manifest được setup verify.

## Browser E2E

Chromium được cài riêng `.local/browsers`, Playwright1.64.1, API/Web không mock.

1. Customer tạo ví, xin xác nhận; E-Shop duyệt từ nguồn; ví kiểm tra Ed25519, nhận12 triệu; Store tạo request; consent; Worker tạo Groth16; backend VERIFIED và ghi nhận ưu đãi. Presentation network không có opening/spending/s/t/c/h/d/r/witness. Replay bị chặn. Ví sai passphrase không mở. Thu hồi rồi request khác bị ATTESTATION_REVOKED.
2. Business nhận hai chữ ký từ Marketplace/Logistics, Worker tạo một proof với11 public signals, Partner VERIFIED, benefit_applied=false. Màn Partner không hiển thị965 hay số liệu nguồn.
3. Ví mã hóa tồn tại sau reload. Backup chỉ chứa ciphertext; sửa ciphertext hoặc IV bị authentication failure; import bản đúng phục hồi được ví.

Ảnh QA desktop/mobile nằm trong `test-results/` (không commit). Đã kiểm tra trực quan responsive; giao diện tiếng Việt không dùng tài nguyên font/CDN ngoài.

## Benchmark Node

Máy Intel Core i7-10850H2.70GHz,12 logical CPU, RAM34.065.440.768bytes, Windows10.0.26300, Node22.14.0. Warm local file workload; không gồm download artifact hoặc thao tác người dùng. Witness đo riêng trước prove. Không coi số này là browser cold/warm hoặc số trên điện thoại.

| Circuit | Constraints | Witness median / p95 | Proof median / p95 | Verify median / p95 | Proof JSON | Presentation JSON |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| loyalty_threshold_v1 | 2216 | 102,20 /128,03ms | 236,73 /298,60ms | 17,34 /22,71ms | 722B | 2080B |
| business_operations_v1 | 4166 | 109,81 /127,18ms | 370,73 /403,66ms | 27,05 /31,26ms | 720B | 3235B |

Loyalty WASM2.868.040B, zkey1.077.925B, vkey3.423B. Business WASM3.079.650B, zkey2.090.935B, vkey4.251B. `maxRSS` tích lũy process lần lượt574.772/595.604KiB; **không phải peakRAM riêng mỗi proof**. Proof JSON kích thước biến động vài byte do tọa độ ngẫu nhiên. Benchmark presentation dùng metadata benchmark riêng, chữ ký Ed25519 thật, không phải payload production/API fixture.

Sample gốc, phương pháp, phiên bản máy và thống kê: `benchmarks/results/node.json`. UI E2E cũng hiển thị fullProve ms trên thiết bị, nhưng chưa có30 lần cold/warm browser độc lập nên không báo median browser.

## Giới hạn còn lại

Chưa audit circuit/cryptography độc lập, không ceremony đa tổ chức, không unlinkability, không deployment production. Phân tích threat model và source trust vẫn áp dụng dù tests PASS. KDF600.000 vòng đã chạy trên máy này; chưa profiling trên thiết bị yếu/điện thoại. Chưa benchmark baseline signed boolean hoặc raw disclosure.

Npm audit còn15 low/5 moderate từ dependency chain không dùng cho Ethereum/template trên đường verify;0 high/critical sau các bản vá cục bộ. Chi tiết trong dependencies.md; không nói audit sạch hoàn toàn.

Chưa thực hiện stress test dài hạn, fault injection mạng/proxy/backup hạ tầng, kiểm toán toàn bộ APM/log sink, XSS pentest hoặc kiểm tra hạ tầng nhiều tổ chức. Chưa đo mức bảo đảm chống chia sẻ bí mật tự nguyện; thiết kế không cung cấp bảo đảm đó. Các bài test hiện tại là bằng chứng đúng cho phạm vi đã ghi, không thay cho bảo đảm ngoài phạm vi.
