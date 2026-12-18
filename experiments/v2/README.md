# Thực nghiệm hai kịch bản v2

Công cụ ngoài sản phẩm. Không có route benchmark/test panel trong tám ứng dụng. Chỉ chạy tại `E:\zkp-ecommerce` với PostgreSQL dự án đã healthy, dependencies/Chromium hiện có và các frontend đã build. Không chạy bootstrap, setup, migration hoặc seed vào database đang sử dụng.

## Chạy lại

```powershell
# Từ E:\zkp-ecommerce, dùng Python venv hiện có.
.venv\Scripts\python.exe experiments/v2/run.py
```

Mặc định mỗi kịch bản: 5 cold contexts độc lập, 2 warm-up và 10 warm samples; mỗi lần tạo Worker mới. Dữ liệu nguồn/UI được chạy trước benchmark. Đối chứng RAM có 3 warm-up + 30 lần/mode. Tất cả mẫu, kể cả warm-up và lỗi, được giữ. `--cold 1 --warmups 0 --runs 1` chỉ kiểm tra dây chuyền công cụ, không phải benchmark chính.

Lượt chính đã thu: [20261104-232256-6d249a](../results/20261104-232256-6d249a/summary.md). Xem [báo cáo và giới hạn](../../docs/experiment-v2-report.md). `--cases l-pass,b-pass` giới hạn nguồn cho kiểm tra harness; `--isolation-check` chỉ kiểm vòng đời DB/process/khôi phục, không đo benchmark. Runner hiện gọi thêm hai control VK sai cùng số public signals và positive controls của collector sau các pha đo. Những kiểm tra này đã chạy riêng vào kết quả lượt chính, không sửa mẫu đo.

Runner tái sử dụng `tests/conftest.py`: tạo database ngẫu nhiên có prefix `zkp_test_run_`, user verifier riêng theo script hiện có, keys/delivery key/passphrase riêng; bật v2 **trong DB đó**. Mật khẩu tài khoản thực nghiệm được tạo riêng trong process, không dùng mật khẩu tài khoản đang vận hành. Dataset generator kiểm host/port/prefix DB và thư mục test keys trước mọi thao tác.

Runner tạm dừng đúng process tree được xác thực bởi `scripts/stop.ps1`, dùng tám origin/cổng cũ để giữ nguyên audience/origin checks, proxy tới API test 8029. Kết thúc: dừng đúng process đã tạo, dọn đúng DB test, khởi động lại server hiện hữu nếu trước đó đang chạy. Không tác động Compose project/volume/khóa/artifact. Không chạy đồng thời nhiều runner trên các cổng này.

Khôi phục server dùng snapshot môi trường **trước** khi cấu hình test, rồi kiểm `/api/health` qua từng proxy, tránh kế thừa DATABASE_URL/API_TARGET trỏ vào DB test đã dọn. Lỗi này được phát hiện ở kiểm tra bàn giao lượt chính và sửa; raw measurements giữ nguyên, xác nhận vòng đời sau sửa ở `../results/20261104-234133-7c0786`. Issuer/delivery/Holder secrets được tạo mới cho mỗi lượt; dùng lại public proving/verification artifacts v2 đang pin theo yêu cầu, không chạy ceremony. IDs, nonce, chữ ký/proof và timing không cần giống byte giữa các lần; cần tái lập đầu vào/rules/outcome và phương pháp.

Để thao tác thủ công trên cùng bộ nguồn:

```powershell
.venv\Scripts\python.exe experiments/v2/run.py --serve
```

Lệnh in đường dẫn dataset và file `access.env` trong thư mục **private** `.local/test-runs/...`, không in mật khẩu. Đọc mật khẩu riêng trên máy khi cần; không sao chép file đó vào báo cáo. Ctrl+C để đóng DB tạm và khôi phục server cũ. Nếu máy tắt đột ngột, chỉ dọn DB `zkp_test_run_*` mà run đó đã tạo sau khi kiểm PID/context; không dùng `down -v`, prune hoặc reset.

## Dữ liệu có nguồn

`cases.py` là danh mục recipe phiên bản 1. `prepare.py` dùng Admin API tạo chủ thể mới, staff API tạo sản phẩm hư cấu riêng, API commerce tạo giỏ/quote/đơn, sự kiện thu tiền và chuyển trạng thái theo quyền; hoàn hàng/phí qua endpoint tương ứng. Nguồn doanh nghiệp nhập bằng hai file CSV qua API Issuer. Không ghi S/N/C/T, credential hoặc acceptance trực tiếp vào bảng.

`source-observations.json/csv` đối chiếu recipe với adapter DB. `browser.mjs` dùng chính các tài khoản và nguồn đó để tạo ví, đăng ký U, yêu cầu phát hành, kiểm snapshot API, duyệt qua UI, kiểm chữ ký khi nhận vào ví, xem consent và tạo proof/acceptance qua UI. Hai Issuer chốt/đối soát qua UI. Hồ sơ B2B thử ma trận được tạo bằng API nghiệp vụ, sau đó request/proof/quyết định qua UI; không gọi đó là thao tác nhập hồ sơ bằng tay. Giữ hai luồng UI đầy đủ trong `tests/e2e/v2.spec.ts` và bằng chứng hồi quy đã có ngày 04/11; không tính chúng là mẫu benchmark mới.

`inputs/*-adapter.json` và `replay.py` cho phép kiểm lại 29 ca trên file nguồn mà không cần DB/keys. Source context binding dùng cho replay độc lập không phải credential đã ký; issuance/Worker/Verifier qua UI kiểm context/digest thực sau khi tạo ví. Tất cả input là hư cấu, công bố có chủ đích; không suy ra bí mật của bộ số đã công bố từ thử nghiệm Network.

Biên: tiền ±1 VND; N ±1 đơn; tỷ lệ hủy ở 1/20, 1/19, 1/21; giao thành công 95/100, 94/100, 96/100; tỷ lệ hủy doanh nghiệp 6/200, 7/200, 5/200; minima 100 và 99; mẫu số 0; hoàn hàng một phần/toàn bộ và hoàn riêng phí. T<100 không thể giữ H≥100 vì H≤T: ca này kiểm cả hai minima, không tuyên bố cô lập riêng điều kiện T. Ca cùng H=100 nhưng khác tập mã phải bị chặn khi đối soát, trước phát hành.

## Phạm vi đo

`build-worker.mjs` tạo bản sao Worker trong `.local`, giữ nguyên input checks/domain/manifest integrity. Dùng đúng phân rã của `snarkjs/src/groth16_fullprove.js` đang cài: `wtns.calculate` rồi `groth16.prove` với `singleThread`. `server-hook.mjs` chỉ thay bytes Worker trong process proxy thực nghiệm; không ghi đè dist, source sản phẩm hay artifact. Hash của source gốc/bản đo/bundle được lưu.

Không dùng Playwright routing: routing có thể tắt HTTP cache. Mỗi cold sample dùng browser context mới; warm dùng cùng context nhưng Worker mới như ứng dụng. ResourceTiming báo transfer/encoded/decoded size để kiểm cache thực tế. “Warm” là cache artifact HTTP, không phải giữ WitnessCalculator/JIT trong Worker. Thời gian tải có cả đọc body; integrity đo riêng. Manifest fetch+parse, input preparation, witness và proving có cột riêng. Worker startup không thuộc witness/prove; có trong claim→acceptance.

`api_probe.py` chỉ bọc `crypto_rpc` ở entry ASGI riêng. Thời gian đó có wait semaphore, spawn Node, đọc/kiểm VK và Groth16 verify; **không** gọi là pairing thuần. `verify_ms` sẵn có của backend gồm nhiều bước và dừng trước acceptance writes/commit; giữ tên `handler_verify_ms`. Claim→response thành công bao gồm acceptance transaction đã commit. Phép đo host request-creation→acceptance còn có IPC điều khiển Playwright; loại thời gian đăng nhập, nguồn/phát hành và người dùng đọc/chấp thuận. Benchmark lặp gọi Worker bằng harness sau claim hợp lệ, không gọi là độ trễ thao tác thủ công toàn UI.

JSON bytes là UTF-8 tuần tự hóa; proof/public signals/toàn presentation được tách. HTTP request hiện không nén. ResourceTiming không phải packet capture TCP/IP/TLS. Chưa có thiết bị điện thoại vật lý; viewport nhỏ chỉ kiểm responsive.

`comparison.mjs` đo ba phương án trong cùng Node RAM, trên dữ liệu đã được phát hành: raw có chữ ký, kết quả chính sách cố định có chữ ký, envelope+proof ZKP. B2B dùng hai khóa nguồn độc lập và cùng context/digest. Tất cả dùng Ed25519 verify thật; ZKP thêm Groth16 thật. Không so trực tiếp thời gian RAM với browser→network→acceptance. Kết quả chính sách cố định có chữ ký có thể đủ cho đúng một chương trình, ít công cụ và chi phí hơn; ZKP không mặc định tốt hơn và hiện chỉ hỗ trợ policy/relation được triển khai, cho phép.

## Kết quả và an toàn bằng chứng

Mỗi lượt ghi mới vào `experiments/results/<run>/`, không đè bằng chứng cũ. Có recipe + đầu vào CSV, quan sát adapter/UI/ca từ chối, raw JSONL/CSV, thống kê nearest-rank median/p95, cấu hình máy/phần mềm/browser/hash và ảnh UI thật. Số mẫu nhỏ chỉ mô tả máy/lượt đó; không suy ra tải production, điện thoại hay audit độc lập.

`attacks.py` cố ý sửa **DB test**/ký assertion sai ngữ cảnh bằng **test keys** để đi tới đúng tầng kiểm tra; các proof thành công vẫn phải qua nguồn, issuance và acceptance thật. Không dùng fault injection để tạo acceptance. Phân loại nguồn không hợp lệ, proof không hợp lệ, request không dùng được và lỗi kỹ thuật riêng với điều kiện nghiệp vụ. Kết quả UI có thể là lỗi tạo proof chung khi minima chỉ bị circuit chặn; ghi đúng quan sát, không tự đổi mọi lỗi thành không đủ điều kiện.

Không ghi HAR, token/cookie, header auth, password, s/r/opening hoặc vault vào results. Chỉ lưu schema đường dẫn/type/size và số kiểm tra. High-entropy giá trị riêng thực tế được so trong RAM với literal/URL/base64 và log riêng; các số nhỏ có thể trùng ngưỡng không thể phân loại bằng tìm chuỗi, nên kết hợp allowlist schema, ý nghĩa public signals, scope API và code review. Dataset nguồn tổng hợp là hư cấu có chủ đích công bố để tái lập, không phải dữ liệu người thật.

Ảnh giữ trạng thái UI thật trên nguồn/địa chỉ hư cấu. Counters nguồn và địa chỉ đã chuẩn bị trong input có thể hiện trong ảnh; không gọi những vùng còn hiển thị là đã được che. Không mở s/r/opening, số liệu credential riêng hoặc xuất backup trong ảnh.

Private keys, delivery ciphertext, mật khẩu tạm và log thô ở `.local/test-runs`, thuộc phạm vi runtime riêng và bị Git ignore. Không đưa chúng vào phụ lục báo cáo. Sau kiểm thử, chỉ xuất báo cáo log có số lượng/hash file và kết quả canary; không xuất log thô.
