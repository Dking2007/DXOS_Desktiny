# Bản quyền và công nghệ sử dụng

**Desktiny**: văn phòng số mã nguồn mở trên một Core dùng chung.<br>
Bản quyền 2026 Desktiny contributors. Mã nguồn: <https://github.com/Dking2007/DXOS_Desktiny>

Desktiny là phần mềm tự do nguồn mở theo **Giấy phép Apache, phiên bản 2.0**: bạn được dùng, nghiên cứu, sửa đổi và
phân phối lại. Phần mềm được cung cấp với mong muốn hữu ích nhưng **không kèm bảo đảm nào**, kể cả bảo đảm ngầm định về
khả năng thương mại hay sự phù hợp với một mục đích cụ thể.

- Toàn văn giấy phép: [LICENSE](LICENSE); bản gốc <https://www.apache.org/licenses/LICENSE-2.0>.
- Mục đích của dự án và thông báo bản quyền: [NOTICE](NOTICE).
- Mọi gói kể cả gói kéo theo: [THIRD_PARTY.md](THIRD_PARTY.md) (sinh từ tệp khóa) và SBOM kèm mỗi bản phát hành.
- Lý do chọn từng công nghệ: [docs/adr/](docs/adr/README.md).

Desktiny dùng phần mềm, thư viện và phông chữ của bên thứ ba. Mỗi thành phần giữ bản quyền và giấy phép riêng. Desktiny
nạp chúng ở dạng nguyên bản: image chính thức ghim theo mã băm, gói npm và pip ghim trong `package-lock.json` và
`requirements.lock`. Không có mã của bên thứ ba nào được chép vào kho này.

## Đọc tệp này thế nào

Các bảng đi theo đúng sơ đồ kiến trúc trong [README](README.md#kiến-trúc): Tầng 1 (Core), Tầng 2 (ứng dụng), Tầng 3
(gói và plugin), rồi đến bốn nguyên lý kỹ thuật, trí tuệ nhân tạo và công cụ. Mỗi dòng trả lời bốn câu hỏi: **dùng bản
nào, giấy phép gì, chạy ở đâu, để làm gì**. Thành phần ghi *tùy chọn* mặc định tắt và chỉ chạy khi bật profile tương ứng.

| Phần | Thành phần chính | Đi vào bản chạy? |
|---|---|---|
| [1. Tầng 1: dịch vụ nền của Core](#1-tầng-1-dịch-vụ-nền-của-core) | PostgreSQL, Keycloak, Nginx, RustFS | Có |
| [2. Khung API của Core và Workspace](#2-khung-api-của-core-và-workspace) | FastAPI, SQLAlchemy, PyJWT | Có |
| [3. Tầng 2: ứng dụng web](#3-tầng-2-ứng-dụng-web) | Vue, Vue Flow, ONLYOFFICE | Có |
| [4. Tầng 3: gói và plugin](#4-tầng-3-gói-và-plugin) | Gói `.zip`, chữ ký Ed25519 | Có |
| [5. Bốn nguyên lý kỹ thuật](#5-bốn-nguyên-lý-kỹ-thuật) | DuckDB, Mosquitto, ClamAV | Có, một phần tùy chọn |
| [6. Trí tuệ nhân tạo](#6-trí-tuệ-nhân-tạo) | Dịch vụ AI do quản trị chọn | Mặc định tắt |
| [7. Mã do nhóm tự viết](#7-mã-do-nhóm-tự-viết) | Core, Workspace, flowkit, piivn | Có |
| [8. Công cụ dựng và kiểm thử](#8-công-cụ-dựng-và-kiểm-thử) | Vite, Vitest, Playwright, pytest | Không |
| [9. Chuỗi cung ứng trong CI](#9-chuỗi-cung-ứng-trong-ci) | Gitleaks, Trivy, Sigstore | Không |

## 1. Tầng 1: dịch vụ nền của Core

Core chạy ngầm, chỉ mở API `/core/v1/`. Các dịch vụ dưới đây chạy container riêng trong
[`compose.yaml`](infra/compose/compose.yaml) và dùng chung cho mọi ứng dụng.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [PostgreSQL](https://www.postgresql.org) | 17.12 | PostgreSQL | `postgres` | Ba CSDL tách riêng: `dx_core`, `dx_workspace`, `dx_identity` |
| [Keycloak](https://www.keycloak.org) | 26.8.2 | Apache-2.0 | `identity` | Đăng nhập một lần (OIDC, PKCE), xác thực hai lớp TOTP |
| [Nginx](https://nginx.org) | 1.30.8 | BSD-2-Clause | `gateway` | Cổng vào duy nhất: kiểm token và phiên, giới hạn tần suất, CSP |
| [RustFS](https://github.com/rustfs/rustfs) | 1.0.7 | Apache-2.0 | `object-storage` | Kho tệp chuẩn S3; hồ dữ liệu khóa ghi một lần (Object Lock) |
| [Valkey](https://valkey.io) | 8.1.12 | BSD-3-Clause | `broker` | Cấp sẵn cho hàng đợi và cache; mã hiện chưa dùng |
| [Alpine Linux](https://alpinelinux.org) | 3.21.10 | Theo từng gói | `identity-config` | Chạy một lần: chép cấu hình realm, đặt quyền tệp |
| [Python](https://www.python.org) | 3.13.18 | PSF-2.0 | Image nền của mọi API | Chạy `core-api`, `workspace-api`, các worker và `ot-bridge` |

## 2. Khung API của Core và Workspace

Hai API dùng chung một khung qua gói `dx-platform-kit` (mục 7): cấu hình, xác thực, CSDL và lỗi viết một lần.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [FastAPI](https://fastapi.tiangolo.com) | 0.165.0 | MIT | `core-api`, `workspace-api` | Khai báo API, sinh hợp đồng OpenAPI trong `contracts/` |
| [Starlette](https://www.starlette.io) | 1.10.0 | BSD-3-Clause | Bên dưới FastAPI | Lõi ASGI: định tuyến, middleware |
| [Uvicorn](https://www.uvicorn.org) | 0.37.0 | BSD-3-Clause | Tiến trình của mỗi API | Máy chủ ASGI |
| [Pydantic](https://docs.pydantic.dev) | 2.14.1 | MIT | Mọi API | Kiểm dữ liệu vào và ra |
| [pydantic-settings](https://github.com/pydantic/pydantic-settings) | 2.11.0 | MIT | `dx-platform-kit` | Đọc cấu hình từ biến môi trường và `.env` |
| [SQLAlchemy](https://www.sqlalchemy.org) | 2.0.43 | MIT | Mọi API | Truy vấn CSDL, khóa hàng đợi `FOR UPDATE SKIP LOCKED` |
| [Alembic](https://alembic.sqlalchemy.org) | 1.16.5 | MIT | `core-migrate`, `workspace-migrate` | Migration chỉ thêm, nâng và lùi bản an toàn |
| [psycopg](https://www.psycopg.org) | 3.2.10 | LGPL-3.0-only | Mọi API | Driver PostgreSQL; liên kết động, không sửa |
| [PyJWT](https://github.com/jpadilla/pyjwt) | 2.15.1 | MIT | `dx-platform-kit` | Kiểm token Keycloak ở mọi lời gọi |
| [cryptography](https://cryptography.io) | 50.0.2 | Apache-2.0 OR BSD-3-Clause | Core, Workspace, CLI plugin | Mã hóa khóa lưu trữ (Fernet); ký và kiểm chữ ký Ed25519 |
| [jsonschema](https://github.com/python-jsonschema/jsonschema) | 4.25.1 | MIT | `/core/v1/schemas`, biểu mẫu | Kiểm bản ghi theo JSON Schema 2020-12 |
| [HTTPX](https://www.python-httpx.org) | 0.28.1 | BSD-3-Clause | `workspace-api` | Gọi Core, máy chủ plugin và dịch vụ AI |
| [python-multipart](https://github.com/Kludex/python-multipart) | 0.0.34 | Apache-2.0 | Mọi API | Nhận tệp tải lên |
| [boto3](https://github.com/boto/boto3) | 1.40.44 | Apache-2.0 | `core-api` | Gọi kho tệp qua giao thức S3 |

## 3. Tầng 2: ứng dụng web

Workspace (không gian H-P-D-I) và Console quản trị Core là hai ứng dụng Vue. Cả hai chỉ gọi API qua cổng, không đọc CSDL.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [Vue](https://vuejs.org) | 3.5.47 | MIT | `workspace-web`, `core-admin` | Khung giao diện |
| [Vue Router](https://router.vuejs.org) | 4.5.1 | MIT | Cả hai ứng dụng | Điều hướng giữa các trang |
| [Pinia](https://pinia.vuejs.org) | 2.3.1 | MIT | Cả hai ứng dụng | Trạng thái dùng chung: phiên, cài đặt |
| [TanStack Vue Query](https://tanstack.com/query) | 5.66.11 | MIT | Cả hai ứng dụng | Gọi API có bộ đệm, tự tải lại khi dữ liệu đổi |
| [Vue Flow](https://vueflow.dev) | 1.48.2 | MIT | Màn *Quy trình nghiệp vụ* | Canvas vẽ quy trình, kèm lưới, nút điều khiển, bản đồ thu nhỏ |
| [PDF.js](https://mozilla.github.io/pdf.js/) | 4.10.38 | Apache-2.0 | Kho tài liệu, hồ sơ | Xem PDF ngay trong trình duyệt |
| [Lucide](https://lucide.dev) | 0.468.0 | ISC | Cả hai ứng dụng | Bộ biểu tượng |
| [LobeHub Icons](https://github.com/lobehub/lobe-icons) | 1.95.1 | MIT | Màn chọn dịch vụ AI | Logo chính thức của các dịch vụ AI |
| [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro) | 5.1.1 | OFL-1.1 | `apps/shared` | Phông tiêu đề; tự phục vụ, không gọi CDN |
| [Source Sans 3](https://github.com/adobe-fonts/source-sans) | 5.1.1 | OFL-1.1 | `apps/shared` | Phông nội dung |
| [ONLYOFFICE Docs](https://github.com/ONLYOFFICE/DocumentServer) | 10.0.0.1 | AGPL-3.0-only | `onlyoffice`, *tùy chọn* | Mở và sửa tệp Word, Excel, PowerPoint trong Workspace |
| [pypdf](https://github.com/py-pdf/pypdf) | 6.21.4 | BSD-3-Clause | `workspace-api` | Đọc chữ trong PDF để tìm kiếm và để AI đọc |

## 4. Tầng 3: gói và plugin

Nghiệp vụ được cài bằng tệp `.zip`, không sửa mã. Tầng này chủ yếu là mã của nhóm theo chuẩn mở:

- **Gói giao diện** khai báo biểu mẫu, quy trình, từ ngữ, màu và luồng tự động bằng JSON. Mẫu có ở `packs/`.
- **Plugin** chạy trong iframe cô lập hoặc trên máy chủ riêng. Sự kiện gửi plugin được ký HMAC-SHA256, còn quyền của
  plugin do quản trị duyệt. Mẫu có ở `examples/plugins/`.
- **Chữ ký nhà phát hành** dùng Ed25519 qua `cryptography` (mục 2). Công cụ ký và đóng gói là `desktiny-plugin` (mục 7).
- **Plugin ONLYOFFICE `vn-document-format`** (`plugins/`) kiểm thể thức văn bản theo Nghị định 30/2020/NĐ-CP.

Năm bản mở rộng đầy đủ nằm ở kho riêng [Desktiny_expansion_pack](https://github.com/Dking2007/Desktiny_expansion_pack).

## 5. Bốn nguyên lý kỹ thuật

Mỗi nguyên lý có một lệnh demo chạy trên hệ thống thật (xem [README](README.md#bốn-nguyên-lý-kỹ-thuật)).

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [DuckDB](https://duckdb.org) | 1.4.5 | MIT | `core-worker`, `core-api` | (i) Ghi lịch sử ra Parquet; truy vấn phân tích trên hồ dữ liệu |
| [Eclipse Mosquitto](https://mosquitto.org) | 2.0.23 | EPL-2.0 OR BSD-3-Clause | `mqtt`, *tùy chọn* | (ii) Broker MQTT nhận số đo của thiết bị |
| [paho-mqtt](https://github.com/eclipse-paho/paho.mqtt.python) | 2.1.0 | EPL-2.0 OR BSD-3-Clause | `ot-bridge` | (ii) Nối MQTT với bản sao số của thiết bị trong Core |
| [ClamAV](https://www.clamav.net) | 1.4.7 | GPL-2.0-only | `clamav`, *tùy chọn* | (iv) Quét mã độc mọi tệp trước khi lưu |
| [systemd](https://systemd.io) | Theo hệ điều hành | LGPL-2.1-or-later | `infra/systemd/` | (iv) Hẹn giờ chạy `scripts/reconcile.py`: theo bản phát hành, tự phục hồi |

Nguyên lý (iii) không cần thư viện ngoài. Core tự ghi sự kiện phả hệ theo chuẩn OpenLineage và đo chất lượng dữ liệu,
còn tệp lịch sử theo định dạng mở Apache Parquet.

## 6. Trí tuệ nhân tạo

20 tính năng AI đều mặc định tắt. Desktiny không kèm mô hình nào: quản trị chọn dịch vụ ở *Quản trị › AI*. AI chỉ đề
xuất, người dùng xác nhận.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [anthropic](https://github.com/anthropics/anthropic-sdk-python) | 2.3.0 | Apache-2.0 | `workspace-api` | Gọi Claude khi quản trị chọn Anthropic |
| [Ollama](https://ollama.com) | Không kèm | MIT | Máy chủ của đơn vị | Chạy mô hình tại chỗ, dữ liệu không ra ngoài |
| [vLLM](https://github.com/vllm-project/vllm) | Không kèm | Apache-2.0 | Máy chủ của đơn vị | Chạy mô hình tại chỗ theo chuẩn OpenAI |

OpenAI, Google Gemini và mọi dịch vụ theo chuẩn OpenAI được gọi qua HTTP bằng HTTPX (mục 2), không cài thêm SDK.

## 7. Mã do nhóm tự viết

Toàn bộ theo Apache-2.0, phiên bản khớp số phát hành.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| dx-core | 1.2.1 | Apache-2.0 | `services/core-api` | Core headless: định danh, dữ liệu, tệp, quy trình, kiểm toán |
| dx-workspace | 1.2.1 | Apache-2.0 | `services/workspace-api` | API của Workspace: hồ sơ, duyệt, gói, plugin, AI |
| @dx/workspace-web | 1.2.1 | Apache-2.0 | `apps/workspace-web` | Giao diện Workspace |
| @dx/core-admin | 1.2.1 | Apache-2.0 | `apps/core-admin` | Console quản trị Core |
| @dx/web-shared | 1.2.1 | Apache-2.0 | `apps/shared` | Phông, màu và thành phần giao diện dùng chung |
| dx-platform-kit | 1.2.1 | Apache-2.0 | `packages/platform-kit` | Khung chung của hai API: cấu hình, xác thực, CSDL, lỗi |
| dx-flowkit | 0.2.0 | Apache-2.0 | `packages/flowkit` | Kiểm và chạy thử đồ thị quy trình; không phụ thuộc thư viện ngoài |
| dx-piivn | 0.1.0 | Apache-2.0 | `packages/pii-vn` | Phát hiện CCCD, số điện thoại, tài khoản, mã số thuế, e-mail |
| desktiny-plugin | 0.4.0 | Apache-2.0 | `packages/desktiny-plugin` | Kiểm, đóng gói, ký gói và plugin; SDK cho máy chủ plugin |

## 8. Công cụ dựng và kiểm thử

Chỉ dùng khi dựng và kiểm, không đi vào bản chạy.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [Docker Engine, Compose v2](https://docs.docker.com) | ≥ 24 | Apache-2.0 | Máy dựng | Dựng và chạy cả nền tảng bằng `make up` |
| [GNU Make](https://www.gnu.org/software/make/) | ≥ 4 | GPL-3.0-or-later | [`Makefile`](Makefile) | Gom lệnh dựng, kiểm thử, demo |
| [Node.js](https://nodejs.org) | 22.17.1 | MIT | Image dựng giao diện | Dựng giao diện thành trang tĩnh |
| [Vite](https://vite.dev) | 6.4.6 | MIT | `apps/*` | Đóng gói giao diện |
| [TypeScript](https://www.typescriptlang.org) | 5.7.3 | Apache-2.0 | `apps/*` | Kiểu tĩnh cho mã giao diện |
| [vue-tsc](https://github.com/vuejs/language-tools) | 3.3.14 | MIT | `npm run typecheck` | Kiểm kiểu trong tệp `.vue` |
| [openapi-typescript](https://openapi-ts.dev) | 7.13.0 | MIT | `npm run generate:api` | Sinh kiểu TypeScript từ hợp đồng API |
| [ESLint](https://eslint.org) | 9.39.5 | MIT | `npm run lint` | Bắt lỗi mã giao diện, kèm luật cho Vue và TypeScript |
| [Prettier](https://prettier.io) | 3.9.10 | MIT | `apps/*` | Định dạng mã giao diện |
| [Vitest](https://vitest.dev) | 4.1.12 | MIT | `apps/*` | Kiểm thử đơn vị giao diện |
| [Playwright](https://playwright.dev) | 1.64.1 | Apache-2.0 | `tests/acceptance/` | Trình duyệt thật: nghiệm thu, thử 15 cách tấn công |
| [axe-core](https://github.com/dequelabs/axe-core) | 4.14.0 | MPL-2.0 | `tests/acceptance/`, tải riêng | Đo khả năng tiếp cận WCAG 2.1 mức A và AA |
| [pytest](https://pytest.org) | 9.2.0 | MIT | `services/`, `packages/`, `tests/` | Kiểm thử Python |
| [pytest-cov](https://github.com/pytest-dev/pytest-cov) | 7.1.0 | MIT | Như trên | Đo độ phủ kiểm thử |
| [Ruff](https://docs.astral.sh/ruff/) | 0.13.3 | MIT | Mọi mã Python | Kiểm lỗi và định dạng mã Python |

## 9. Chuỗi cung ứng trong CI

Chạy trên GitHub Actions ở mỗi lần đẩy mã hoặc phát hành, không đi vào bản chạy. Mọi action ghim theo mã băm commit.

| Thành phần | Phiên bản | Giấy phép | Chạy ở đâu | Để làm gì |
|---|---|---|---|---|
| [Gitleaks](https://github.com/gitleaks/gitleaks) | 8.21.2 | MIT | `ci.yml` | Chặn khóa, mật khẩu lộ trong mã |
| [Trivy](https://trivy.dev) | 0.58.2 | Apache-2.0 | `ci.yml` | Quét lỗ hổng trong image vừa dựng |
| [pip-audit](https://github.com/pypa/pip-audit) | 2.10.1 | Apache-2.0 | `ci.yml` | Chặn thư viện Python có lỗ hổng đã biết |
| [pip-licenses](https://github.com/raimon49/pip-licenses) | 5.5.5 | MIT | `ci.yml` | Đối chiếu giấy phép thư viện Python với THIRD_PARTY.md |
| [REUSE](https://reuse.software) | 6.3.0 | GPL-3.0-or-later | `ci.yml`, `reuse.yml` | Mọi tệp đều có bản quyền và giấy phép SPDX |
| [CodeQL](https://codeql.github.com) | Action 4.39.5 | Action MIT; CLI theo điều khoản của GitHub | `codeql.yml` | Phân tích tĩnh tìm lỗ hổng |
| [OpenSSF Scorecard](https://scorecard.dev) | 2.6.0 | Apache-2.0 | `scorecard.yml` | Chấm thực hành an ninh của kho |
| [CycloneDX Python](https://github.com/CycloneDX/cyclonedx-python) | 9.0.0 | Apache-2.0 | `release.yml` | SBOM của thư viện Python |
| [npm sbom](https://docs.npmjs.com/cli/commands/npm-sbom) | Theo npm 10 | Artistic-2.0 | `release.yml` | SBOM của thư viện npm |
| [Syft](https://github.com/anchore/syft) | sbom-action 0.24.4 | Apache-2.0 | `release.yml` | SBOM SPDX của toàn bộ mã nguồn |
| [Sigstore cosign](https://github.com/sigstore/cosign) | cosign-installer 4.1.4 | Apache-2.0 | `release.yml` | Ký `SHA256SUMS` không cần giữ khóa bí mật |
| [attest-build-provenance](https://github.com/actions/attest-build-provenance) | 4.2.2 | MIT | `release.yml` | Chứng nhận nguồn gốc (SLSA) của tệp phát hành |

## Thành phần copyleft được cô lập thế nào

- **ONLYOFFICE Docs (AGPL-3.0)** và **ClamAV (GPL-2.0)** chạy container riêng, mặc định tắt. Desktiny chỉ nói chuyện
  với chúng qua HTTP kèm JWT và qua socket TCP, không liên kết mã.
- **psycopg (LGPL-3.0)** là thư viện liên kết động, dùng nguyên bản, không sửa.
- **GNU Make, REUSE (GPL)** và **axe-core (MPL-2.0)** chỉ là công cụ dựng và kiểm, không đi vào bản chạy.

Mọi thành phần đi vào bản chạy đều dùng giấy phép được OSI phê duyệt (<https://opensource.org/licenses>). Riêng CodeQL
CLI chỉ chạy trên GitHub để quét mã, không phân phối kèm Desktiny.

## Giữ tệp này đúng

`tests/test_copyright.py` đối chiếu từng phiên bản trong các bảng với `compose.yaml`, Dockerfile, `package-lock.json`,
`requirements.lock` và tệp khai báo của từng gói. Nâng một thành phần mà quên sửa tệp này thì CI báo đỏ.
