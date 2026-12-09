<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny contributors
-->

# Đối chiếu đề thi DX-OS Open-Core

Đề: [Xây dựng Hệ điều hành Chuyển đổi số bằng Công nghệ Lõi nguồn mở (DX-OS Open-Core)](https://vfossa.vn/tin-tuc/de-thi-phan-mem-nguon-mo-olp-2026-798.html),
OLP Phần mềm nguồn mở 2026, VFOSSA. Tài liệu đi theo đúng thứ tự của đề. Mỗi dòng ghi chỗ đáp ứng trong mã,
cách kiểm và một trong bốn mức:

| Mức | Nghĩa |
|---|---|
| **Hoàn thiện** | chạy thật, có test tự động, dùng được trong nghiệp vụ |
| **Dùng được** | chạy thật, có test, phạm vi còn hẹp (ghi ở cột Giới hạn) |
| **Minh họa** | bản tối thiểu chạy được để chứng minh nguyên lý, chưa đủ cho vận hành |
| **Chưa** | chưa làm |

Chuẩn bị: `make up` (tự sinh `.env`, dựng stack, nạp dữ liệu mẫu); thêm `make up-ot` (broker MQTT) và `make up-secure`
(ClamAV) khi cần. Địa chỉ: <http://localhost:8080>. Tài khoản demo nằm trong tệp credential do bootstrap sinh.

## 1. Yêu cầu bắt buộc (mục 3 của đề)

> “… một nền tảng dịch vụ lõi chạy ngầm (headless) ở Tầng 1 và ít nhất một ứng dụng minh họa giao diện nằm trong
> không gian H-P-D-I ở Tầng 2.”

| Yêu cầu | Đáp ứng | Mức | Cách kiểm |
|---|---|---|---|
| Core headless, chỉ hoạt động như PaaS | `services/core-api`: chỉ API `/core/v1/` ([contract](../contracts/core.openapi.json)), không có giao diện nghiệp vụ. Profile compose `core` chạy riêng Core | Hoàn thiện | `docker compose … --profile core up -d`; `/core/v1/docs` chỉ là tài liệu API |
| Định danh bảo mật (Identity/SSO) | Keycloak 26 (OIDC), BFF giữ phiên mã hóa phía máy chủ, mỗi ứng dụng một `application` (namespace) trong token | Hoàn thiện | Đăng nhập <http://localhost:8080>; test `services/core-api/tests/test_auth.py` |
| Cổng API (API Gateway) | Nginx: một cổng vào duy nhất, chỉ nghe `127.0.0.1`, kiểm token và phiên trước khi chuyển lời gọi API, giới hạn tần suất, CSP chặt, `/internal/` trả 404 (`infra/gateway/nginx.conf`) | Dùng được | `curl -i localhost:8080/internal/x` → 404; `curl -sI localhost:8080/` có `Content-Security-Policy` |
| Dữ liệu có cấu trúc / phi cấu trúc | `/schemas` + `/records` (JSON Schema, phiên bản theo lần sửa, ACL theo tài nguyên); `/storage` (RustFS S3, phiên bản tệp có SHA-256, giữ tệp theo `holds`) | Hoàn thiện | Console <http://localhost:8080/console/>; test `test_core.py` |
| Động cơ luồng công việc | `/workflows`, `/workflow-runs`, `/human-tasks`, vết quyết định từng nút (`workflow.py`, `dx-flowkit`) | Dùng được | Workspace › Quy trình; bộ nút cố định (start, map, if, human_task, end), không chạy BPMN; màn vẽ quy trình của Workspace xuất được sơ đồ BPMN 2.0 |
| Ít nhất một ứng dụng H-P-D-I ở Tầng 2 | Workspace (`apps/workspace-web`, `services/workspace-api`): chỉ gọi Core qua `/core/v1/` bằng token, không đọc CSDL của Core | Hoàn thiện | Mục 3 |
| Tầng 3 cắm–rút | Gói `.zip` và plugin ([packs.md](packs.md), [plugins.md](plugins.md)); 5 bản mở rộng mẫu ở [kho Pack](https://github.com/Dking2007/Desktiny_expansion_pack). Gói có thể mang chữ ký Ed25519 của nhà phát hành (`desktiny-plugin sign`); tổ chức khai nhà phát hành tin cậy, thu hồi khóa hay gói, và có thể chỉ nhận gói đã ký ([packs.md](packs.md#chữ-ký-nhà-phát-hành)) | Hoàn thiện | Workspace › Gói mở rộng: cài một `.zip`, xem trước rồi gỡ |
| Core dùng được không cần Workspace | Ứng dụng ngoài `examples/core-client` (namespace `equipment`, client `core-example`) tạo schema, record, tệp, chạy workflow chỉ qua API. CI dựng `--profile core` từ chính gói nguồn phát hành (không `.git`, không Workspace, không trang web) rồi chạy client này và 5 lệnh demo; `scripts/check_core_vocabulary.py` chặn tên và chuỗi nghiệp vụ của Workspace lọt vào mã Core | Hoàn thiện | `scripts/chay_chi_core.sh`; job `core` trong CI |

## 2. Bảy cụm dịch vụ Tầng 1 (mục 2 của đề)

Đề mô tả 7 cụm làm kiến trúc tham chiếu, không bắt buộc đủ. Bảng ghi thật từng ý.

| Cụm | Ý trong đề | Desktiny | Mức |
|---|---|---|---|
| ① Định danh, bảo mật | SSO | Keycloak OIDC, đăng nhập một lần cho Workspace, Console, ONLYOFFICE | Hoàn thiện |
| | MFA | TOTP qua Keycloak; bắt buộc cho tài khoản `lanh-dao-mfa`, các tài khoản demo khác chưa | Dùng được |
| | Két mật mã | Khóa dịch vụ AI, khóa plugin mã hóa bằng `CREDENTIAL_ENCRYPTION_KEY` (Fernet); chưa có két riêng như OpenBao | Minh họa |
| | Trạm kiểm dịch tệp | Danh sách đuôi cho phép, kiểm chữ ký nội dung và zip, ClamAV quét trước khi lưu, không quét được thì từ chối | Dùng được |
| | PKI/HSM | — | Chưa |
| ② Đa thuê ước, biên mạng | API gateway | Nginx (mục 1) | Dùng được |
| | Che dữ liệu cá nhân | `dx-piivn`: phát hiện CCCD, số điện thoại, e-mail… trong tệp, xem bản đã che | Hoàn thiện |
| | Đa thuê ước | Mỗi ứng dụng một namespace; mọi truy vấn Core lọc theo `application` của token | Dùng được |
| | Đa ngôn ngữ | Giao diện tiếng Việt; tài liệu song ngữ | Chưa |
| ③ Dữ liệu có cấu trúc | OLTP, API tự sinh có phân quyền dòng | PostgreSQL 17; một API chung cho mọi schema, quyền theo từng bản ghi (chủ sở hữu, cấp quyền, từ chối) | Hoàn thiện |
| | Phiên bản dữ liệu | Mỗi lần sửa thêm một dòng `record_versions` kèm tác giả | Hoàn thiện |
| | Đóng băng thống kê chuỗi thời gian | Lịch sử xuất ra Parquet theo tháng, bất biến (nguyên lý i) | Minh họa |
| | Lớp ngữ nghĩa | — | Chưa |
| ④ Dữ liệu phi cấu trúc | Lưu trữ đối tượng | RustFS (S3), bucket riêng tư | Hoàn thiện |
| | Hồ sơ phục vụ phê duyệt | Hồ sơ Workspace giữ ảnh chụp dữ liệu và phiên bản tệp đúng lần trình | Hoàn thiện |
| | Chỉ mục toàn văn | Tìm kiếm `/search` lọc trực tiếp trên dữ liệu; chưa có chỉ mục (Meilisearch…) | Minh họa |
| | Soạn thảo, trộn biểu mẫu | ONLYOFFICE (tùy chọn); biểu mẫu tự thiết kế | Dùng được |
| ⑤ Quy trình, tự động hóa | Động cơ quy trình | Mục 1 | Dùng được |
| | Tự động hóa | Luồng tự động của Workspace (sự kiện → điều kiện → hành động), mẫu luồng trong gói | Hoàn thiện |
| | Serverless, nạp lô | — | Chưa |
| ⑥ Vận hành, kiểm toán | Kiểm toán bất biến | Chuỗi băm SHA-256, trigger chỉ cho ghi thêm, đầu chuỗi neo ra hồ dữ liệu ghi một lần (S3 Object Lock, nguyên lý iv) | Hoàn thiện |
| | GitOps | `scripts/reconcile.py --require-signed`, `infra/systemd/desktiny-reconcile.timer` (nguyên lý iv); CI gây sự cố rồi kiểm tự phục hồi ở mỗi lần đẩy mã | Dùng được |
| | Sao lưu, khôi phục | `scripts/backup.py`, `restore.py`, có diễn tập ([acceptance.md](acceptance.md)) | Hoàn thiện |
| | Giám sát, streaming | Health check từng container; chưa Prometheus/Grafana, outbox chưa giao ra ngoài | Chưa |
| ⑦ Truyền thông | Đa kênh | Thông báo trong ứng dụng, e-mail SMTP, nhắn tin | Dùng được |
| | Websocket | Giao diện hỏi lại theo chu kỳ | Chưa |
| | Hàng đợi chống chối bỏ | Sự kiện plugin ký HMAC, hàng chờ gửi lại; outbox của Core có trong CSDL | Minh họa |

## 3. Không gian H-P-D-I (Tầng 2: Workspace)

| | Đề | Desktiny | Mức |
|---|---|---|---|
| **[H]** Con người số | Môi trường số | Trang chủ cá nhân, nhắn tin `/chat`, bảng tin `/feed`, công việc `/tasks`, ủy quyền, bản trên điện thoại | Hoàn thiện |
| **[P]** Quy trình số | Chuẩn hóa luồng nghiệp vụ | Hồ sơ `/cases` (trình, trả lại, trình lại, duyệt), duyệt `/approvals`, vẽ quy trình trên canvas `/processes`, quy trình theo gói ngành | Hoàn thiện |
| **[D]** Dữ liệu số | Quản trị dựa trên dữ liệu thực chứng | Kho tài liệu `/drive` có phiên bản, báo cáo `/reports`, hồ dữ liệu và phả hệ ở Core (mục 4) | Dùng được |
| **[I]** Trí tuệ số | Tự động hóa bằng AI | 20 tính năng AI, mặc định tắt, AI chỉ đề xuất, người dùng xác nhận; chỉ nhận dữ liệu người dùng được xem; chạy được với Ollama tại chỗ ([ai-features.md](ai-features.md)) | Dùng được |

## 4. Bốn nguyên lý kỹ thuật (mục 4 của đề)

Mỗi nguyên lý một lệnh, chạy trên stack đang chạy, in từng bước đã kiểm. Mã nằm trong Core (`services/core-api/src/dx_core/`).

| Nguyên lý | Lệnh | Desktiny làm gì | Mức | Giới hạn |
|---|---|---|---|---|
| **(i)** Phân tách theo vòng đời dữ liệu, đẩy lịch sử xuống hồ dữ liệu | `make demo-lake` | `core-worker` mỗi giờ (`LAKE_EXPORT_SECONDS`) xuất nhật ký, phiên bản bản ghi, lượt chạy đã xong ra **Parquet** trong bucket riêng `dx-lake`, chia theo tháng, tăng dần theo mốc thời gian; mỗi lần một manifest có SHA-256 từng tệp, nối chuỗi với manifest trước. Bucket ghi một lần: **S3 Object Lock** COMPLIANCE 365 ngày (`LAKE_LOCK_DAYS`), tệp và manifest không xóa, không ghi đè được kể cả khi có khóa kho lưu trữ. Phân tích đọc hồ dữ liệu bằng **DuckDB** (`GET /core/v1/lake/summary`), không truy vấn PostgreSQL (`lake.py`). `make demo-bench` đo cùng truy vấn trên 1 triệu dòng: đếm theo hành động và tháng PostgreSQL 1.360 ms, DuckDB trên Parquet 37 ms; Parquet 10,4 MB so với 76,6 MB bảng PostgreSQL; hai bên cùng kết quả (máy phát triển 16 lõi, 30/11/2026) | Dùng được | Chưa có định dạng bảng (Iceberg/Delta) và công cụ truy vấn phân tán; chưa xóa bản gốc khỏi PostgreSQL sau khi xuất |
| **(ii)** Hội tụ IT/OT, bản sao số theo thời gian thực | `make up-ot` rồi `make demo-ot` | Thiết bị gửi số đo qua **MQTT** (Eclipse Mosquitto, topic `desktiny/devices/<mã>/readings`) hoặc `POST /core/v1/ot/readings`. Cầu MQTT cập nhật **bản sao số** của từng thiết bị: một bản ghi Core có phiên bản theo từng số đo. Vượt ngưỡng (`OT_LIMITS`) thì chuyển `alert`, ghi nhật ký, phát sự kiện và mở quy trình sự cố `OT_INCIDENT_WORKFLOW`; số đo đến muộn không ghi đè trạng thái mới hơn (`ot.py`). **Ký tại thiết bị**: mỗi số đo mang chữ ký Ed25519 của thiết bị; khóa công khai đăng ký trong Core (`PUT /core/v1/ot/devices/{mã}/key`, thu hồi bằng `DELETE`), `OT_REQUIRE_SIGNATURE=true` trong Compose. Số đo thiếu chữ ký, sửa sau khi ký, ký bằng khóa khác hay mượn chữ ký của thiết bị khác đều bị từ chối và ghi `ot.reading_rejected`; `make demo-ot` gửi thử 3 số đo giả mạo qua broker | Dùng được | Thiết bị giả lập; chưa OPC UA, Modbus, chưa CSDL chuỗi thời gian; broker chưa xác thực kết nối (thiết bị được xác thực qua chữ ký từng số đo) |
| **(iii)** Phả hệ, nguồn gốc, chất lượng dữ liệu | `make demo-lineage` | Mỗi lần xuất hồ dữ liệu và mỗi thiết bị mới ghi một sự kiện theo chuẩn **OpenLineage** (job, bộ dữ liệu vào, ra) với facet chất lượng: số dòng, số ô trống và số giá trị khác nhau theo cột, kiểm `id` không trống và không trùng, độ mới. `GET /core/v1/lineage` trả đồ thị bộ dữ liệu → job → bộ dữ liệu. Thêm: phiên bản tệp có SHA-256, vết quyết định của quy trình, plugin Lưu trữ lịch sử truy ngược về hồ sơ gốc. Core Admin › **Phả hệ & chất lượng** (`make demo-trace`, `GET /core/v1/lineage/incidents`): đồ thị phả hệ, và chỉ số "Sự cố vượt ngưỡng đã xử lý" truy ngược về từng số đo (MQTT, topic), phiên bản bản sao số, lượt chạy sự cố, tệp Parquet chứa chúng (đọc lại bằng DuckDB, so SHA-256) và kết quả kiểm thiếu/trùng của lượt xuất ([biên bản](nghiem-thu.md#5-truy-ngược-một-chỉ-số-về-dữ-liệu-nguồn)) | Dùng được | Mới làm trọn cho một chỉ số; chưa phả hệ đến từng cột của mọi báo cáo |
| **(iv)** Zero-Trust, GitOps, kiểm dịch mã độc ở biên, tự phục hồi | `make demo-audit`, `make up-secure` rồi `make demo-clamav`, `make reconcile` | Cổng kiểm token trước, mọi lời gọi Core kiểm lại token OIDC và quyền theo tài nguyên, không tin mạng nội bộ; plugin cô lập trong iframe sandbox, lời gọi ký HMAC. Mọi tệp tải lên qua **ClamAV** trước khi lưu, không quét được thì từ chối (tệp thử EICAR bị chặn). Nhật ký: UPDATE bị trigger chặn; nếu tắt trigger để sửa, kiểm chuỗi chỉ ra dòng bị sửa; nếu tính lại cả chuỗi, bản đầu chuỗi đã chép ra hồ dữ liệu vẫn bắt được. **GitOps**: `scripts/reconcile.py` đi theo tag phát hành mới nhất hoặc một nhánh, dựng lại, chờ mọi container khỏe, không khỏe thì quay về bản trước; giữa các lần đổi vẫn dựng lại container bị dừng hoặc bị xóa. Container dựng từ mã chạy chỉ đọc, bỏ mọi capability, cấm leo quyền; chỉ cổng gateway mở ra máy chủ. `tests/acceptance/vuot-rao.mjs` thử 15 cách tấn công (token giả, thiếu CSRF, tệp chạy được đội lốt PDF, HTML có script, vượt quyền, dồn yêu cầu) trên stack thật ở mỗi lần đẩy mã | Dùng được | Chưa mTLS giữa các dịch vụ; ClamAV mặc định tắt vì cần tải cơ sở dữ liệu virus khoảng 300 MB; reconcile chạy trên một máy, không phải Argo CD/Flux |

## 5. Tự chấm PoF (50 điểm, chấm trên kho mã)

Theo [thể lệ](https://vfossa.vn/tin-tuc/the-le-olp-phan-mem-nguon-mo-nam-2026-760.html): mỗi tiêu chí có các lỗi bị trừ điểm.
Cột “Bằng chứng” ghi chỗ kiểm được.

| # | Tiêu chí (điểm) | Lỗi bị trừ | Bằng chứng | Tự đánh giá |
|---|---|---|---|---|
| 1 | Quản lý mã nguồn trên Internet (5) | không có web viewer; không truy cập mở; có mà không dùng | GitHub công khai; hơn 110 PR và issue, ba tài khoản có commit | đạt |
| 2 | Giấy phép OSI (10) | thiếu giấy phép trong từng tệp; không tương thích; thiếu thông báo mục đích; thiếu bản toàn văn | Apache-2.0: `LICENSE`, `LICENSES/`, `NOTICE`; header SPDX ở mọi tệp (`node scripts/add_spdx_headers.mjs --check`, `reuse lint` trong CI); [THIRD_PARTY.md](../THIRD_PARTY.md) kiểm khớp lockfile; ONLYOFFICE (AGPL) và ClamAV (GPL) chạy riêng qua mạng, không liên kết vào mã | đạt |
| 3 | Bản phát hành (5) | không có; không theo phiên bản; định dạng đóng | Tag SemVer từ `v0.1.0` đến bản nộp ([nop-bai.md](nop-bai.md)), Release `.tar.gz` + `SHA256SUMS`, SBOM, chữ ký Sigstore do workflow tạo; quy ước tăng số đầu [CHANGELOG](../CHANGELOG.md) | đạt |
| 4 | Cài đặt, dịch từ mã nguồn (10) | không hướng dẫn; cấu hình bằng sửa tệp; không cấu hình trước khi dịch; công cụ đóng; không chạy ngoài thư mục mã | [BUILD.md](../BUILD.md), [installation.md](installation.md); cấu hình bằng biến môi trường và `.env` do `scripts/bootstrap.py` sinh; pip, npm, Docker; `make install PREFIX=/opt/desktiny` | đạt |
| 5 | Thư viện, gói đính kèm (10) | không dùng thư viện sẵn có; phát hành kèm gói phụ thuộc; sửa gói đính kèm | Phụ thuộc khai và khóa trong `requirements.lock`, `package-lock.json`, không chép mã thư viện vào kho; image dịch vụ dùng bản chính thức, ghim phiên bản | đạt |
| 6 | Tài liệu, giao tiếp (10) | không bug tracker; không changelog; không readme, hướng dẫn | GitHub Issues kèm mẫu; [CHANGELOG](../CHANGELOG.md); [README](../README.md), [README_EN](../README_EN.md), `docs/` | đạt |

## 6. Chỗ còn yếu

- Hồ dữ liệu là tệp Parquet và manifest, chưa có định dạng bảng hay công cụ truy vấn phân tán.
- IT/OT dùng thiết bị giả lập và một giao thức (MQTT).
- Chưa mTLS giữa các dịch vụ, chưa két mật mã riêng, chưa PKI.
- Chưa giám sát tập trung (Prometheus, Grafana), chưa websocket.
- GitOps ở mức một máy; chưa đo tải nhiều người dùng đồng thời.
- Workflow là bộ nút cố định. Xuất được sơ đồ ra BPMN 2.0 để xem và trao đổi; chưa nhập, không chạy tệp BPMN.

## 7. Câu hỏi hội đồng dễ hỏi

| Câu hỏi | Trả lời ngắn |
|---|---|
| Core “headless” mà có `/core/v1/docs`? | Đó là tài liệu API (OpenAPI), không phải giao diện nghiệp vụ. Console `/console/` là ứng dụng riêng gọi API như mọi client khác. |
| Workspace có đi tắt vào CSDL của Core? | Không. Hai CSDL riêng (`dx_core`, `dx_workspace`) với hai tài khoản CSDL riêng; Workspace chỉ gọi `/core/v1/` bằng token. `tests/test_boundaries.py` kiểm Workspace không import mã của Core và Core không phụ thuộc nghiệp vụ Workspace. |
| Đổi nghiệp vụ có phải sửa mã? | Không: cài một gói `.zip` (biểu mẫu, quy trình, luồng tự động, plugin). Năm bản mở rộng mẫu trong kho Pack. |
| Hồ dữ liệu có phải data lake thật? | Là dạng tối thiểu: Parquet chia theo tháng trong kho đối tượng riêng, manifest có băm, đọc bằng DuckDB. Chưa Iceberg, chưa Trino; ghi rõ ở mục 4. |
| Bản sao số là gì ở đây? | Mỗi thiết bị một bản ghi Core cập nhật theo từng số đo, có phiên bản (lịch sử), quyền, nhật ký và được xuất ra hồ dữ liệu như mọi bản ghi. |
| Quản trị CSDL sửa nhật ký thì sao? | `make demo-audit`: UPDATE bị trigger chặn; tắt trigger để sửa thì kiểm chuỗi chỉ ra dòng bị sửa; tính lại cả chuỗi thì bản đầu chuỗi trong hồ dữ liệu không khớp. Xóa bản đầu chuỗi đó cũng không được: bucket hồ dữ liệu khóa ghi một lần (S3 Object Lock), demo thử xóa và bị từ chối. |
| Ai cũng gửi được số đo giả lên MQTT? | Gửi được lên broker, nhưng cầu MQTT kiểm chữ ký Ed25519 của từng số đo theo khóa thiết bị đã đăng ký; số đo không ký, sửa sau khi ký hay ký bằng khóa khác bị từ chối, không đổi bản sao số và có dòng nhật ký `ot.reading_rejected` (`make demo-ot`). |
| AI có gửi dữ liệu ra ngoài? | Mặc định tắt toàn bộ. Khi bật, chỉ gửi dữ liệu người dùng được xem tới dịch vụ quản trị khai (có thể là Ollama chạy tại chỗ); AI chỉ đề xuất, người dùng xác nhận. |
| Giấy phép ONLYOFFICE (AGPL), ClamAV (GPL) có ảnh hưởng? | Cả hai chạy là dịch vụ riêng, mặc định tắt, giao tiếp qua mạng; mã Desktiny giữ Apache-2.0. |
| Hệ thống tự phục hồi thế nào? | `make reconcile`: theo tag phát hành mới nhất, dựng lại và chờ khỏe, lỗi thì quay về bản trước; container bị xóa được dựng lại ở lần chạy sau. |
| Sao tự viết động cơ quy trình, không dùng Flowable hay Camunda? | Đề cần động cơ chạy ngầm, không giao diện, nằm trong Core. Động cơ ở đây là đồ thị JSON với 5 loại nút, kiểm hợp lệ và chạy thử được trước khi phát hành (`packages/flowkit`, không phụ thuộc thư viện ngoài), dùng chung PostgreSQL, quyền và nhật ký của Core; không thêm máy chủ Java. Đổi lại: chỉ xuất sơ đồ BPMN 2.0, chưa nhập và không chạy BPMN; chưa có bộ nút phong phú. |
| Khác gì các hệ thống cũng cài được gói? | Gói là dữ liệu khai báo (biểu mẫu, quy trình, từ ngữ, màu, luồng tự động), xem trước được thay đổi và gỡ được; mã của bên thứ ba chỉ chạy ở plugin: trang trong iframe cô lập hoặc máy chủ riêng, token có phạm vi do quản trị duyệt. Gói ký được bằng khóa nhà phát hành và thu hồi được; các gói mẫu hiện **chưa ký** ([#95](https://github.com/Dking2007/DXOS_Desktiny/issues/95)). |
| Có bị khóa vào nhà cung cấp không? | Không: dữ liệu ở PostgreSQL, tệp qua giao thức S3, đăng nhập qua OIDC, lịch sử ở Parquet, phả hệ theo OpenLineage. Đổi sang dịch vụ cùng chuẩn là việc cấu hình lại; mới chạy thật với các image trong Compose, chưa thử với dịch vụ khác. |
| Ứng dụng khác dùng Core thế nào? | Khai một client OIDC với namespace riêng rồi gọi `/core/v1/` ([contract](../contracts/core.openapi.json)). `examples/core-client` là ứng dụng quản lý thiết bị không dùng Workspace; CI chạy nó với Core đứng một mình. |
| Số người dùng tăng gấp nhiều lần thì sao? | API không giữ trạng thái trong tiến trình (phiên, hàng chờ nằm ở CSDL), worker lấy việc bằng `FOR UPDATE SKIP LOCKED` nên chạy được nhiều bản; truy vấn phân tích chạy trên hồ dữ liệu, không lấy tài nguyên của CSDL giao dịch (`make demo-bench`). Compose hiện chạy một bản mỗi dịch vụ; chạy nhiều bản và cân bằng tải **chưa thử**. |
| Sau cuộc thi ai bảo trì? | Ba người duy trì, mảng phụ trách ở [CONTRIBUTING](../CONTRIBUTING.md); việc mở ở Issues, hướng đi ở [ROADMAP](../ROADMAP.md). Người mới dựng được bằng một lệnh, CI chạy thật cả stack nên biết ngay thay đổi có làm hỏng gì. |
| Dữ liệu demo có phải dữ liệu thật? | Không, toàn bộ do `scripts/seed.py` và `seed_demo.py` sinh. |
