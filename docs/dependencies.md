# Tương thích và dependency audit

Ngày kiểm tra: 01/11/2026. Runtime toàn máy giữ nguyên theo yêu cầu: Node22.14/npm11.1/Python3.14/Git2.49/Docker27.5.1/Compose2.32.4. Venv `E:\zkp-ecommerce\.venv`; npm local `node_modules`; browser tests `.local/browsers`; cache/TEMP `.tmp`.

Python kiểm tra bằng `pip install --dry-run --only-binary=:all: -r requirements.in`, sau đó cài vào venv. Tất cả có wheel phù hợp cp314/abi3/pure Python; không build Rust/C global. `cryptography50.0.2`, `psycopg3.3.6`/binary, `SQLAlchemy2.1.6`, `FastAPI0.162.0`, `Pydantic2.14.2` đã import và chạy tests. Exact transitive pins trong requirements.lock. Đã kiểm tra Ed25519 bằng RFC8032 vector. Không nâng pip toàn máy.

Node22.14 đáp ứng engines của Vite6.4.5 và Playwright1.64.1. Ban đầu thử Vite6.1.0; audit phát hiện advisory nên nâng dependency **cục bộ dự án** lên6.4.5. Không thay Node/npm global. Circom2 package0.2.23 chứa compiler2.2.3, snarkjs0.7.6/circomlib2.0.5/circomlibjs0.1.7 được pin. Hashes thư viện Poseidon được quản lý bằng npm lock integrity; compiler output bằng manifest.

PostgreSQL17.6-alpine digest `sha256:ef257d85f76e48da1c64832459b59fcaba1a4dac97bf5d7450c77753542eee94`. Image không dùng latest. Database/volume/cổng mới độc lập.

`npm audit` sau vá Vite và override tương thích `ws8.22.1`, `underscore1.13.8`: **0 critical, 0 high, 5 moderate, 15 low**. Các cảnh báo còn lại chủ yếu lan truyền từ elliptic trong ethers/circomlibjs (không dùng ECDSA/Ethereum) và minimatch→filelist→jake→ejs→snarkjs (Solidity templates/CLI không được expose). Browser chỉ import Poseidon WASM trực tiếp; backend không gọi endpoint sign ECDSA, template hay glob từ input người dùng. Không chạy audit --force vì gợi ý downgrade circomlibjs/snarkjs sẽ thay stack mật mã. Đây là phân tích bề mặt dùng, không phải khẳng định mọi advisory đã được loại khỏi lockfile. Cần review lại trước triển khai production; nguyên mẫu hiện chỉ loopback.

Pytest có cảnh báo Starlette TestClient đang deprecate httpx backend, không làm test thất bại. Runtime API sử dụng ASGI/uvicorn bình thường. Chưa migration sang test client mới khi không cần cho tương thích thực tế.

Nguồn xác minh tương thích: [PyCA cryptography trên PyPI](https://pypi.org/project/cryptography/), metadata package engines/wheel tải trực tiếp từ npm/PyPI trong lần chạy; [Circom installation](https://docs.circom.io/getting-started/installation/). Kết quả cài/chạy thực tế và lockfile là căn cứ của bản triển khai này.
