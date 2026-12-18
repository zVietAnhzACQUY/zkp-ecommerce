# Thực nghiệm v2 phục vụ báo cáo đồ án

Đợt 04/11/2026. Mục tiêu là bằng chứng có thể chạy lại, không mở rộng nghiệp vụ. Không sửa API, database đang sử dụng, schema/policy, credential cũ, circuit hoặc artifact. Công cụ nằm tại `experiments/v2`; không thêm benchmark/test panel vào sản phẩm. Docker Desktop bị treo ở đầu lượt; đã restart sau khi người dùng cho phép, chỉ khởi động lại DB dự án, không reset/xóa volume.

## Tái sử dụng và bổ sung

| Thành phần đã có | Xử lý trong đợt này |
| --- | --- |
| `tests/conftest.py`, scripts provision-role/seed/configure_v2 | Tái sử dụng để tạo DB/keys riêng và bật v2 trong DB tạm. Có guard host/port/prefix trước generator; không gọi các script này trên DB hiện hữu. |
| `runtime_v2.py`, `data_rules_v2.py`, issuance/reconciliation/verification | Dùng nguyên các endpoint/adapter/transaction thật. Không ghi kết quả đủ điều kiện hoặc acceptance vào DB. |
| `test_protocol_v2.py`, `test_v2_runtime.py`, `test-circuits-v2.mjs` | Giữ các kiểm tra rounding/refund/cut-off/golden/manifest/real proofs đã đúng. Không rebuild/cấp trusted setup hoặc đổi kỳ vọng để cho proof sai qua. |
| `tests/e2e/v2.spec.ts` | Giữ kiểm tra UI gốc và mất phản hồi giả lập sau commit; đối chiếu với bằng chứng nghiệm thu giao diện đã có. Bộ ma trận mới dùng chính source recipe qua UI và snapshot/issuance thật. |
| `benchmarks/browser.mjs` | Là browser v1, giữ nguyên. Không dùng kết quả này thay cho browser v2. |
| `benchmarks/run-v2.mjs` | Là Node v2 độc lập, giữ nguyên. Không gọi nó là số đo browser/acceptance. |
| `benchmarks/alternatives.mjs` | Giữ phép đo cũ. Bổ sung đối chứng v2 có hai chữ ký nguồn B2B, metadata/status context đầy đủ và raw samples mỗi lần. |

## Bộ dữ liệu và quy trình

29 recipe nguồn trong `cases.py`, đầu vào/expected/observed theo từng case trong thư mục kết quả. Customer dùng API nghiệp vụ tạo sản phẩm/đơn, payment events, trạng thái hoàn tất/hủy và refunds; business dùng CSV nguồn của hai Issuer qua API import. Nguồn được tổng hợp từ DB, chốt/đối soát, preview và ký thực tế. Không chèn sẵn aggregate đủ điều kiện hoặc acceptance.

Đầu vào tài chính xuất đủ dòng hàng, discount/fee, thời điểm thu/hoàn tất/hủy và ledger hoàn tiền (dữ liệu hư cấu); nguồn B2B có hai CSV và bản đọc adapter. `replay.py` đọc các file này và gọi pure rules mà không dùng DB hoặc khóa. Việc replay file không chứng minh nguồn ngoài đời đúng; việc issuance qua UI/DB là lớp kiểm tra riêng.

Các ca có đủ điều kiện; riêng S/N/cancellation hoặc delivery không đạt; ±1 VND/đơn quanh ngưỡng; minima; T/H=0; hoàn một phần, hoàn toàn bộ hàng, hoàn riêng phí; cùng H nhưng khác mã. T<100 kéo theo H<100 vì H≤T, nên không tuyên bố cô lập riêng min_total ở ca này. Với các nguồn hợp lệ nhưng không đạt policy, Issuer vẫn có thể ký số liệu thật; việc đạt được kiểm ở chứng minh/Verifier, không được sửa nguồn để đạt.

## Phương pháp đo và phạm vi

- Chromium thực tế, circuit/artifact v2 được kiểm hash theo manifest. Machine/OS/browser/phần mềm, hash công cụ và hash bản Worker gốc/bản instrument được lưu cùng raw samples.
- Mỗi kịch bản: 5 context cold riêng; context warm có 2 warm-up và 10 lần đo, mỗi lần tạo Worker mới. Không dùng Playwright request routing. Cache được kiểm theo ResourceTiming, không chỉ dựa trên nhãn cold/warm. DB/backend không được gọi là cold trong phép đo này.
- Worker là bản sao thực nghiệm giữ input/manifest checks; tách `wtns.calculate` và `groth16.prove` theo mã `fullProve` của snarkjs đang cài. Không ghi đè Worker sản phẩm hoặc artifact. Bundle instrument không byte-identical với bundle sản phẩm; overhead startup/timing có trong tổng, không suy ra latency sản phẩm nguyên bản chính xác từ nó.
- Tách input preparation, manifest fetch/parse, tải body artifact, hash integrity, witness và proving. Witness bao gồm khởi tạo/calculation/serialization WTNS trong RAM; proving không gồm witness hoặc tải artifact.
- Backend crypto RPC đo thật ở entry ASGI riêng: gồm chờ semaphore, spawn Node, đọc/check VK và Groth16 verify. `handler_verify_ms` vốn có bao gồm context/chữ ký/DB/crypto, dừng trước acceptance writes/commit; không phải pairing hoặc toàn handler thuần.
- Claim→accepted response đo trong browser, gồm claim, startup Worker, các pha proof và HTTP POST/acceptance commit. Request-creation→acceptance còn có orchestration/IPC Playwright. Lặp benchmark gọi Worker bằng harness sau claim hợp lệ, không đo thời gian con người đọc/chấp thuận hoặc toàn render/handoff UI. Preflight trạng thái credential của Wallet UI nằm trong hành trình UI riêng, không có trong loop harness; backend luôn kiểm lại trust/status/session/audience/expiry và exact signals.
- Proof/public signals/presentation đo riêng bằng UTF-8 JSON bytes. HTTP body/header sizes do browser báo, `Content-Encoding` được ghi; không gọi JSON bytes là toàn bộ TCP/IP/TLS wire bytes. ResourceTiming encoded/decoded/transfer của artifact được giữ riêng.
- Warm-up và lỗi vẫn trong JSONL/CSV; thống kê nearest-rank median/p95 trên mẫu thành công, có số attempt/failure công khai. Với n=5 cold, p95 là max; không có ý nghĩa ước lượng tail production đáng tin cậy. Không điều khiển CPU affinity/nhiệt độ/tải nền của máy cá nhân.

## Phân loại kết quả

| Nhóm | Bằng chứng/ý nghĩa |
| --- | --- |
| Không đáp ứng nghiệp vụ | Source/credential hợp lệ, predicate không đạt; quan sát UI local refusal và không có POST presentation. |
| Từ chối tạo proof cục bộ | Có thể do constraint minima; giữ đúng thông báo quan sát và expected predicate riêng, không tự gọi mọi lỗi tạo proof là lỗi backend hoặc thiếu điều kiện. |
| Proof không hợp lệ | s/opening không khớp commitment, sửa proof/public signals, sai circuit/VK; phân biệt layer witness, crypto độc lập và endpoint. |
| Xác nhận nguồn không hợp lệ | Chữ ký/message/commitment sai, Issuer không tin cậy, key compromised, expiry/revocation hoặc metadata/context/digest sai. Các ca metadata có chữ ký thật dùng test keys và registry test để kiểm đúng tầng. |
| Request/ngữ cảnh không dùng được | Challenge hết hạn, replay hoặc đã acceptance. Nộp đồng thời có thể trả REQUEST_CONSUMED, CHECKOUT_CHANGED hoặc CASE_CHANGED tùy điểm kiểm tra; chỉ một acceptance được ghi. |
| Lỗi kỹ thuật | Crypto service unavailable, input/schema lỗi và lỗi harness được ghi riêng. Không gọi là không đủ điều kiện. |
| Retry | Client không nhận/không dùng phản hồi rồi gửi cùng idempotency key nhận cùng result; khác key sau tiêu thụ bị chặn. Bằng chứng UI gốc mô phỏng mất phản hồi phía client sau commit, không phải kiểm thử một sự cố mạng vật lý. |

Sai VK được kiểm độc lập bằng key circuit còn lại và bằng key sai **giữ nguyên nPublic/độ dài IC**, thay một điểm G1 hợp lệ trong bản sao RAM. Cả hai circuit có control proof thật hợp lệ, rồi từ chối key sai cùng số signals. Phần bổ sung này chạy Node độc lập, không phải số đo browser hoặc nguồn→UI. Không sửa file/VK đang pin. Các phép fault injection trong `attacks.py` chỉ trên DB/keys tạm; không tạo acceptance bằng cách sửa bảng.

## Quyền riêng tư và đối chứng

Xem [ma trận thông tin và phương pháp kiểm tra](experiment-v2-privacy.md). Evidence lưu schema/type/size, kiểm tra recursive allowlist, URL, s/r literal và encoding trong RAM, lỗi schema/canary và log riêng. Không lưu HAR/header auth/token/cookie/opening/vault. Ảnh là UI thật trên dữ liệu hư cấu, không sửa trạng thái xác minh. Không mở s/r/opening, backup hoặc số liệu credential riêng. Counters nguồn và địa chỉ hư cấu đã chuẩn bị trong bộ input có thể xuất hiện để đối chiếu; không gọi những vùng còn thấy trong ảnh là đã được che, và đây không phải dữ liệu của database đang sử dụng.

Đối chứng RAM: raw có chữ ký, kết quả policy cố định có chữ ký, ZKP. Cùng bộ nguồn đã phát hành, cùng metadata/context/ID/status, B2B hai khóa nguồn. Sign/verify thật; serialization và predicate nguồn chuẩn bị trước timer, chỉ đo byte serialization chứ không đo thời gian serialize. ZKP verifier gồm Ed25519 + Groth16. Tất cả loại trừ DB/auth/status/network; không so thời gian này trực tiếp với browser→acceptance.

Đây là đối chứng thành phần trên vector hợp lệ, không phải hai giao thức thay thế đã triển khai đầy đủ. Hai baseline chữ ký chưa có luồng online kiểm trạng thái, handoff, request/audience/session/challenge binding hoặc proof-of-possession của Holder trong phép đo RAM; phần ZKP RAM cũng không chạy các kiểm tra HTTP/DB đó. Hai khóa B2B nằm trong một process thực nghiệm, không phải hai tổ chức được vận hành độc lập. Signed-fixed dùng các boolean thành phần của policy, không phải encoding tối thiểu một bit; tên trường/metadata có thể làm JSON lớn hơn raw dù không tiết lộ số. Không dùng byte payload làm thước đo lượng thông tin riêng tư hoặc khẳng định mọi baseline có cùng bảo đảm triển khai.

Chữ ký cho kết quả một policy cố định có thể đáp ứng đầy đủ nhu cầu một chương trình và có triển khai đơn giản hơn. Raw cho phép đánh giá thêm policy nhưng tiết lộ số; signed-fixed cần cấp mới khi đổi policy; ZKP hiện chỉ linh hoạt trong các relation/policy được triển khai và allowlist, không phải chứng minh tùy ý. Cả ba vẫn phụ thuộc nguồn đáng tin, trạng thái/expiry và context; ZKP không tự chứng minh lịch sử giao hàng ngoài đời hoặc equality tập mã bên trong circuit.

## Đã đo, kiểm tra tự động và chưa kiểm chứng

| Phạm vi | Loại bằng chứng |
| --- | --- |
| Browser artifact/witness/proving, backend RPC và acceptance harness | Đo trực tiếp, raw từng mẫu và thống kê theo kịch bản/cache. |
| Byte proof/signals/presentation và HTTP/resource sizes | Đo trực tiếp theo serialization/browser API, không phải packet capture. |
| Source rules/adapter/replay/snapshot/issuance, UI biên, negative/atomicity | Kiểm tra tự động qua API/UI/crypto thật trên DB riêng. |
| Ảnh consent, credentials, nguồn/đối soát và acceptance | Chụp UI thật, xem đối chiếu, dùng dữ liệu hư cấu; không hiển thị secret/opening hoặc backup. |
| Mobile | Chỉ viewport responsive; không có điện thoại vật lý hoặc số đo năng lượng/thermal của điện thoại. |
| Production load/tail, TLS/network ngoài máy, OS/browser compromise, XSS/side channel, audit/ceremony độc lập | Chưa kiểm chứng. Artifacts giữ single-machine experimental setup hiện hành. |

## Kết quả gốc

Lượt chính: [20261104-232256-6d249a](../experiments/results/20261104-232256-6d249a/summary.md), hoàn thành bộ đo và kiểm tra, không đổi tool trong lúc đo. 29/29 replay nguồn và 29/29 quan sát UI khớp kỳ vọng: **16 acceptance, 8 từ chối nghiệp vụ rõ ở local, 4 từ chối tạo proof chung ở local và 1 bị chặn đối soát sai tập**. Bốn ca generic là b-t-below, b-h-below, b-empty và b-no-handover; không gọi thông báo generic đó là bằng chứng backend kết luận thiếu điều kiện. Có 68/68 quan sát adversarial/atomicity đạt, 27/27 ca pure rules/hash hiện có được chạy lại để kiểm chứng tái sử dụng, và hai ca VK sai cùng số signals đạt riêng.

Máy: Intel Core i7-10850H @2.70GHz, 12 logical CPUs, RAM theo OS 34.065.440.768 bytes, Windows 11 build 26300; Chromium headless 156.0.8078.4 / Playwright 1.64.1, Node 22.14.0, npm 11.1.0, Python 3.14.0, Docker 27.5.1 / Compose 2.32.4. Circuits 3179/4350 constraints; compiler/library/hash chi tiết ở environment/manifest. Không nâng cấp công cụ toàn máy.

34 mẫu browser = 30 mẫu đo + 4 warm-up; không có lần đo lỗi ở lượt chính. Đối chứng RAM: 180 mẫu đo + 18 warm-up. Mẫu lỗi ở các lượt thử đầu vẫn được giữ riêng ở các thư mục 20261104-225811-7ba493, 230711-6e26d4, 231520-bc3a83 và 231657-231114; không trộn vào mẫu chính. Lỗi ban đầu gồm đồng bộ automation, locator thẻ nguồn và kỳ vọng tầng từ chối, không biến chúng thành “không đủ điều kiện”.

Số liệu **median / p95 nearest rank**, ms:

| Kịch bản | Cache | n | Artifact phase | Witness | Groth16 prove | Backend crypto RPC | Claim → accepted response |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Khách hàng | cold | 5 | 56,80 / 59,80 | 85,00 / 85,10 | 846,60 / 865,00 | 1235,27 / 1381,70 | 2354,60 / 2573,10 |
| Khách hàng | warm | 10 | 40,90 / 88,20 | 97,70 / 127,00 | 882,30 / 1253,60 | 1226,93 / 1898,59 | 2452,40 / 3498,00 |
| Doanh nghiệp | cold | 5 | 78,70 / 127,90 | 133,20 / 181,10 | 1465,30 / 2078,10 | 1833,23 / 1923,13 | 3724,40 / 4555,40 |
| Doanh nghiệp | warm | 10 | 54,40 / 69,20 | 128,90 / 170,30 | 1383,70 / 1646,90 | 1467,20 / 1780,56 | 3212,70 / 3709,10 |

Cold có transferSize dương; warm có body artifact lấy từ cache, transferSize=0. Cache không loại chi phí đọc/hash body, khởi tạo witness hay proving. Trong lượt này tổng thời gian khách hàng warm không thấp hơn cold; không kết luận cache luôn tăng tốc toàn hành trình hoặc suy ra khác biệt có ý nghĩa thống kê từ số mẫu nhỏ.

Kích thước JSON UTF-8 ở nhóm warm, median / p95 bytes:

| Kịch bản | Proof JSON | Public signals JSON | Toàn presentation JSON |
| --- | ---: | ---: | ---: |
| Khách hàng | 723 / 727 | 421 / 422 | 2222 / 2225 |
| Doanh nghiệp | 723 / 726 | 580 / 581 | 3526 / 3530 |

34/34 request có HTTP requestBodySize bằng byte JSON, Content-Encoding không nén; header sizes được giữ riêng trong raw. Không gọi các số trên là proof binary nén hoặc tổng byte đường truyền.

Đối chứng RAM (median / p95 ms; JSON bytes cố định theo vector):

| Kịch bản | Phương án | Ký nguồn | Verify + policy | JSON bytes |
| --- | --- | ---: | ---: | ---: |
| Khách hàng | Raw có chữ ký | 0,19 / 0,31 | 0,33 / 0,39 | 921 |
| Khách hàng | Policy cố định có chữ ký | 0,18 / 0,23 | 0,33 / 0,38 | 952 |
| Khách hàng | ZKP + chữ ký nguồn | 0,21 / 1,11 | 28,56 / 67,29 | 2220 |
| Doanh nghiệp | Raw có hai chữ ký | 0,22 / 0,28 | 0,52 / 0,54 | 1943 |
| Doanh nghiệp | Policy cố định có hai chữ ký | 0,20 / 0,26 | 0,37 / 0,58 | 2105 |
| Doanh nghiệp | ZKP + hai chữ ký nguồn | 0,25 / 0,31 | 18,20 / 22,92 | 3530 |

Các số này chỉ hỗ trợ nhận định chi phí thành phần/serialization trên cấu hình và vector đã đo. Không chứng minh ZKP tốt hơn phương án đủ điều kiện có chữ ký, cũng không đo một baseline online thay thế đầy đủ.

Quyền riêng tư: 1597 bản ghi schema/type/HTTP-size request/response được quan sát; không có violation trong kiểm tra đã định nghĩa. Kiểm 71 giá trị s/r entropy cao trong RAM; ba file log riêng được kiểm ở bước cuối không có canary hoặc private structured-field hit. Bốn thử đọc nguồn/private delivery từ Verifier trả đúng 403/404. Positive controls phát hiện được secret dưới tên alias lồng nhau/base64 và canary trong log; public threshold control không bị gắn nhầm. Đây là kết luận giới hạn theo phạm vi đã quan sát, như [tài liệu quyền riêng tư](experiment-v2-privacy.md), không phải chứng minh không rò rỉ tuyệt đối.

## Tệp bàn giao

Tất cả đường dẫn dưới đây thuộc [thư mục lượt chính](../experiments/results/20261104-232256-6d249a/):

- `dataset.json`, `inputs/*-adapter.json`, `inputs/*.csv`: recipe/context/chứng từ nguồn tổng hợp; `source-observations.json/csv` và `independent-replay.json` cho expected/observed độc lập.
- `ui-observations.json/csv`: expected/observed và tầng từ chối từng case; `adversarial-observations.json/csv`, `verification-key-check.json`, `reused-independent-tests.json/csv`: kiểm tra nguồn/proof/request/atomicity và bộ đúng đã tái sử dụng.
- [browser-samples.csv](../experiments/results/20261104-232256-6d249a/browser-samples.csv), `browser-samples.json/jsonl`, `backend-timings.jsonl`: từng mẫu browser/backend, warm-up, byte và error fields. [comparison-samples.csv](../experiments/results/20261104-232256-6d249a/comparison-samples.csv), JSONL và `comparison-loyalty/business.json`: đối chứng RAM.
- [summary.md](../experiments/results/20261104-232256-6d249a/summary.md), `summary.json`: bảng tổng hợp; `environment.json`, `software.json`, `tool-manifest.json`: môi trường, phiên bản/hash và phương pháp.
- `privacy-observation.json`, `log-inspection.json`, `privacy-positive-controls.json`, `export-safety.json`: bằng chứng đã bỏ giá trị nhạy cảm. Không có HAR hoặc log thô trong phụ lục.
- [Ảnh nhận hai nguồn](../experiments/results/20261104-232256-6d249a/screenshots/business-wallet-two-sources.png), [consent khách hàng](../experiments/results/20261104-232256-6d249a/screenshots/l-pass-consent.png), [consent 390px](../experiments/results/20261104-232256-6d249a/screenshots/loyalty-consent-mobile.png), [áp ưu đãi](../experiments/results/20261104-232256-6d249a/screenshots/loyalty-accepted-checkout.png), [quyết định doanh nghiệp](../experiments/results/20261104-232256-6d249a/screenshots/business-accepted-independent-decision.png), [sai tập bàn giao](../experiments/results/20261104-232256-6d249a/screenshots/business-equal-count-different-set.png). Tổng 13 ảnh UI thật.

## Khôi phục và bảo toàn

Bước bàn giao phát hiện runner khôi phục process con nhưng còn truyền DATABASE_URL/API_TARGET của DB test đã dọn. Đã giữ `run-status-before-restoration-check.json`, ghi lỗi/khắc phục vào run-status và sửa runner dùng môi trường gốc. Kiểm tra vòng đời riêng [20261104-234133-7c0786](../experiments/results/20261104-234133-7c0786/run-status.json) đạt: DB/keys riêng, dọn đúng DB tạm, API health qua tám proxy gốc đạt. Không chạy lại hoặc thay số benchmark để sửa lỗi khôi phục. Các kiểm VK/collector bổ sung chạy riêng sau lượt đo, có file kết quả/phạm vi riêng.

`preservation-runtime.json`: 41 bảng hiện hữu giữ nguyên mọi dòng/cột gốc, không có dòng thêm; schema 0005/v2 vẫn bật, 95 issuance v1 và không tự phát hành v2 trên DB đang sử dụng. Bốn manifest/artifact sets v1/v2 giữ nguyên hash. PostgreSQL healthy, volume `zkp_ecommerce_new_pgdata_v1`, loopback 15440 giữ nguyên. Server gốc và Worker sản phẩm được khôi phục, không còn bản Worker instrument trong process đang phục vụ. Không commit, push hoặc deploy.
