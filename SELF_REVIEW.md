# Tự rà soát PoF – Nhóm Desktiny – OLP PMNM 2026

| | |
|---|---|
| Bản được rà | Lần 1: `main` và các bản **v0.5.0**, **v0.5.1**, **v0.6.0** (29/11/2026). Lần 2: `v0.8.6` (khác `v0.8.4` ở cấu hình cổng cho trang plugin đóng gói, giao diện Workspace, một tham số lọc của `GET /cases`, test và tài liệu), rồi `v1.0.0` (cùng mã chạy với `v0.8.6`, chỉ đổi số phiên bản, tài liệu và thêm một bước CI kiểm tương thích API), rồi **bản nộp `v1.0.1`** (kiểu xem mặc định và tương phản ở Workspace, kho lưu trữ local trên Windows, CHANGELOG; không đổi API); tệp phát hành kiểm lại ở mục 3. Commit ghi ở từng dòng "Đã kiểm" |
| Lần rà | 26/10 (0.1.x), 01/11 và 31/10 (0.2.0), 15/11 (0.3.0), 28/11 (nhánh tích hợp), 29/11/2026 (lần 1, `main`), **03/12/2026** (lần 2, tag cuối), **05/12/2026** (`v1.0.0`, rồi bản nộp `v1.0.1`) |
| Người rà | Mỗi mục do thành viên phụ trách chạy lại và ký ở [mục 7](#7-phân-công-rà-lại-và-ký) |
| Cách rà lại | [docs/tu-ra-soat/KICH_BAN.md](docs/tu-ra-soat/KICH_BAN.md) (lệnh, thứ tự, hạn) và [mẫu ghi kết quả](docs/tu-ra-soat/MAU.md) |
| Kho liên quan | [Desktiny_expansion_pack](https://github.com/Dking2007/Desktiny_expansion_pack) có bản tự rà riêng (`SELF_REVIEW.md` của kho đó) |

> Bản khai trung thực, không phải xác nhận cuối. Mỗi dòng "Đã kiểm" ghi ngày, commit và lệnh đã chạy. Dòng
> "Chưa kiểm" là việc còn mở, có người chịu trách nhiệm ở mục 4. Dòng có ngày cũ giữ làm lịch sử, không xóa.

## 1. Giấy phép dự án

- Giấy phép: **Apache-2.0** ([LICENSE](LICENSE), [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt)), gồm cả
  ảnh và tài liệu; riêng Bộ quy tắc ứng xử theo CC-BY-4.0 ([LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt)). Lý do chọn: README, mục Giấy phép.
- Đã kiểm 26/10: `node scripts/add_spdx_headers.mjs --check`, mọi tệp mã và cấu hình có header SPDX (180 tệp được
  thêm ở 0.1.1).
- Đã kiểm 15/11 (0.3.0): `reuse lint` trên bản clone trong container: 434/434 tệp, đạt REUSE 3.3.
- **Đã kiểm 29/11 (`main` `05a7d74`):** `reuse lint` trên `git archive` (không qua `core.autocrlf`): **567/567** tệp có
  bản quyền và giấy phép, đạt REUSE 3.3; `add_spdx_headers --check` đạt; `audit_repo.mjs`: kho sạch, 574 tệp.
- **Đã kiểm 29/11, lần 1 (Dking2007, bản clone mới `main` `0f8a6b2`):** `add_spdx_headers --check` đạt;
  `audit_repo.mjs`: kho sạch, 578 tệp; `reuse lint` trên `git archive`: **571/571** tệp, đạt REUSE 3.3.
- Huy hiệu REUSE: kho đã đăng ký api.reuse.software và xác nhận e-mail nhưng máy chủ REUSE chưa trả kết quả
  (`uninitialised`, 30/11/2026); huy hiệu trên README nay lấy từ workflow `reuse.yml` (`fsfe/reuse-action`). `reuse lint`
  vẫn chạy cả trong job `compliance` của CI ở mọi lần push.
- **Chưa kiểm**: ScanCode.
- **Đã kiểm 29/11 ([#8](https://github.com/Dking2007/DXOS_Desktiny/issues/8), `main` `2f153c3`, Mai1174):** `pip-licenses`
  trên môi trường cài đúng `requirements.lock`: 66 gói, phiên bản khớp `THIRD_PARTY.md`, nhóm GPL chỉ có `psycopg`
  (LGPL-3.0, đã khai). ScanCode `scancode-toolkit-mini` 32.5.0 trên tệp LICENSE của bản đã cài: `certifi` 2026.7.22 →
  MPL-2.0, `psycopg` 3.2.10 → LGPL-3.0-only, khớp `THIRD_PARTY.md`. `coverage` (gói con của `pytest-cov`) chưa ghim
  trong `requirements.lock` → [#71](https://github.com/Dking2007/DXOS_Desktiny/issues/71).

- **Đã kiểm 04/12, lần 2 (tag `v0.8.3` `672e73f`, clone mới, Mai1174 chạy):** `add_spdx_headers --check` đạt; `audit_repo.mjs`: kho
  sạch, 649 tệp; `reuse lint` trên `git archive`: **642/642** tệp, đạt REUSE 3.3.
- **Đã kiểm 04/12, lần 2 (Dking2007, clone mới `main` `2e9f9c0`, mã của `v0.8.4`; Windows 11, Node 24, Python 3.13):**
  `add_spdx_headers --check` đạt; `audit_repo.mjs`: kho sạch, 656 tệp; `reuse lint` trên `git archive`: **649/649** tệp,
  đạt REUSE 3.3.

## 2. Thành phần bên ngoài

Danh sách đầy đủ trong [THIRD_PARTY.md](THIRD_PARTY.md), sinh bằng `scripts/gen_third_party.mjs` và kiểm khớp lockfile
trong CI. Điểm cần chú ý:

| Thành phần | Phiên bản | Giấy phép (SPDX) | Nguồn | Cách dùng |
|---|---|---|---|---|
| psycopg | 3.2.10 | LGPL-3.0-only | PyPI | thư viện pip thuần Python, không sửa; nạp libpq5 của hệ điều hành |
| ONLYOFFICE Docs | 10.0.0.1 | AGPL-3.0-only | image chính thức | dịch vụ chạy riêng, profile `office`, mặc định tắt (0.5.0 dùng 8.3.3 có CVE, xem mục 4) |
| ClamAV | 1.4.7 | GPL-2.0-only | image chính thức | dịch vụ chạy riêng, profile `security`, gọi qua mạng |
| Eclipse Mosquitto | 2.0.23 | EPL-2.0 OR BSD-3-Clause | image chính thức | broker MQTT, profile `ot` |
| DuckDB | 1.4.5 | MIT | PyPI | đọc Parquet trong hồ dữ liệu |
| paho-mqtt | 2.1.0 | EPL-2.0 OR BSD-3-Clause | PyPI | cầu nối MQTT trong `core-worker` |
| RustFS | 1.0.7 | Apache-2.0 | image chính thức | dịch vụ S3 chạy riêng (thay MinIO) |
| Valkey | 8.1.12 | BSD-3-Clause | image chính thức | dịch vụ chạy riêng (thay Redis) |
| @fontsource/* | 5.1.1 | OFL-1.1 | npm | font gói qua npm |

- Đã kiểm 15/11: `gen_third_party.mjs` sinh lại `THIRD_PARTY.md` không khác; `pip-licenses` trên `requirements.lock`
  trong container: trong gói của dự án chỉ `psycopg` là LGPL-3.0 (đã khai báo); `python-debian` (GPL-2.0+) chỉ có vì
  cài công cụ `reuse` để kiểm, không phải phụ thuộc của Desktiny.
- Đã kiểm 29/11: CI `compliance` trên `main` `05a7d74` xanh, gồm `THIRD_PARTY.md` khớp lockfile và giấy phép Python
  khớp khai báo.
- **Đã kiểm 29/11, lần 1 (Dking2007, `0f8a6b2`):** `npm ci` rồi `gen_third_party.mjs`: `THIRD_PARTY.md` không khác;
  `pip-licenses` trên môi trường cài từ `requirements.lock` (65 gói, gồm cả công cụ `pip-licenses`): gói copyleft duy nhất
  là `psycopg` (LGPL-3.0, đã khai báo), không gói nào thiếu giấy phép. Tra NVD (CVE công bố từ 02/08/2026) cho 8 image
  trong compose: PostgreSQL `17.5`, Valkey `8.1.1`, Mosquitto `2.0.20`, ClamAV `1.4.3`, Keycloak `26.2.5` nằm trong dải
  ảnh hưởng của CVE mới, đều đã có bản vá trên registry ([#74](https://github.com/Dking2007/DXOS_Desktiny/issues/74)); ONLYOFFICE `10.0.0.1` đã vá; Nginx, RustFS chưa
  thấy CVE ảnh hưởng.
- **Đã kiểm 04/12, lần 2 (`v0.8.3`, Mai1174 chạy):** `gen_third_party.mjs`: `THIRD_PARTY.md` không khác; `pip-licenses`: gói
  copyleft duy nhất là `psycopg` (LGPL-3.0, đã khai báo); `npm audit` 0 lỗ hổng. **Chưa kiểm** lượt này: tra NVD. Đã quét image bằng Trivy 03/12 ([#129](https://github.com/Dking2007/DXOS_Desktiny/issues/129)).
- **Đã kiểm 04/12, lần 2 (Dking2007, `2e9f9c0`):** `npm ci` rồi `gen_third_party.mjs` (npm 311 gói, Python 67, cần duyệt 0):
  `THIRD_PARTY.md` không khác; `npm audit` 0 lỗ hổng; `pip-licenses` trên môi trường cài từ `requirements.lock` (66 gói):
  copyleft chỉ có `psycopg` (LGPL-3.0) và `certifi` (MPL-2.0), đều đã khai. Tra NVD (CVE công bố 25/11–04/12) cho 9 image
  trong compose: Valkey, RustFS, Mosquitto, ClamAV 0 CVE; kết quả theo từ khóa PostgreSQL, Nginx, ONLYOFFICE, Alpine là sản
  phẩm khác (extension FDW, Nginx Unit, tích hợp ONLYOFFICE của Zimbra, `busybox-extras-openrc`), không ảnh hưởng image đang
  dùng. **Keycloak: 8 CVE mức trung bình** của lõi Keycloak (CVE-2026-135768, -136703, -137431, -137435, -137602, -140884,
  -143801, -143804), NVD chưa phân tích, chưa có bản vá: bản mới nhất vẫn là `26.8.2` (đang dùng). Theo dõi ở mục 4.
- Không có `vendor/`, `node_modules/` hay tệp nhị phân của bên khác trong Git (`audit_repo.mjs`).
- Plugin `plugins/vn-document-format` là mã của nhóm, đã được ONLYOFFICE nhận vào kho của họ (mục 6). Ngày 29/11 so
  từng tệp (hash Git) với bản đã merge: 25/26 khớp, chép về tệp còn thiếu `translations/langs.json`.

## 3. Biên dịch, phát hành, tài liệu, vận hành

- Đã chạy 26/10 trên Windows/Node 24: `npm run lint`, `typecheck`, `test` (45/45), `build`.
- Đã kiểm 27/10 (container Linux): `ruff check` sạch; `pytest` 108 đạt với PostgreSQL 17.5 thật; build image
  `api.Dockerfile`; chạy BUILD.md cách B trong `ubuntu:24.04` sạch (`make venv deps build test`, `make install PREFIX=`,
  xóa mã nguồn, `desktiny-migrate core`, `uvicorn` chạy từ bản đã cài). Lượt này tìm ra và sửa 3 lỗi của
  `make install` (CHANGELOG).
- Đã kiểm 28/10: stack Compose 11 container khỏe; Playwright E2E có đăng nhập 3/3; `pip-licenses` trên image runtime.
- Đã kiểm 15/11 (0.3.0): `typecheck` sạch; vitest 83/83; `pytest` 351 đạt (`python:3.13-slim` + `postgres:17.5-alpine`);
  migration `workspace_0022`–`0027` chạy được trên CSDL đang có dữ liệu.
- Đã kiểm 28/11 (nhánh tích hợp `610f2a3`): `pytest` 399 đạt; sao lưu, khôi phục diễn tập trọn vòng (số đo trong
  `docs/operations.md`).
- **Đã kiểm 29/11 (`main` `05a7d74`):** CI GitHub `backend`, `frontend`, `compliance` xanh (gồm 421 test với PostgreSQL
  thật theo #47, contract OpenAPI và kiểu TypeScript sinh ra khớp mã); `python scripts/check_version.py`: 0.4.0 khớp ở
  20 chỗ khai báo; `pytest tests/test_backup_restore.py` 3/3 (sau #55).
- **Bản chạy trực tuyến:** <https://desktiny.cloud/>, kiểm 29/11: `/`, `/console/`, `/health` trả 200;
  `/office/` trả 502 (ONLYOFFICE không chạy trên bản này).
- **Đã kiểm 29/11 (v0.5.0):** trước khi gắn tag, dựng Compose (profile `workspace`, `ot`, `security`) từ commit ứng viên
  `ac0bd18`: core báo `0.5.0`; `make demo-lake`, `demo-ot`, `demo-lineage`, `demo-audit`, `demo-clamav` đều đạt; gateway
  `/`, `/health`, `/console/` trả 200. Sau khi gắn tag: tải 4 tệp của Release `v0.5.0`, `SHA256SUMS` khớp cả ba tệp
  (`dxos-0.5.0.tar.gz`, hai SBOM CycloneDX). Kho Bản mở rộng: Release `v1.0.0`, CI cài thật vào Desktiny `v0.5.0` 8/8.
- Release: `v0.1.0` (chỉ tag), `v0.1.1`, `v0.1.2`, `v0.2.0`, `v0.3.0`, `v0.4.0`, `v0.5.0`, **`v0.5.1` (Latest, sửa CVE ONLYOFFICE)**; từ `v0.5.0` có SBOM, giữ ngày đăng gốc, số đánh
  lại theo SemVer ngày 28/11 (bảng đối chiếu tag cũ ở CHANGELOG). Mỗi bản kèm `.tar.gz` và `SHA256SUMS`.
- Bug tracker: 32 issue; 29/11 đóng 9 issue đã xong hoặc lỗi thời kèm lý do, gom việc còn mở vào milestone nộp bài, nhãn theo loại việc; 21 PR đã merge (29/11, API GitHub).
- **Đã kiểm 29/11 (Release `v0.5.0`):** `BUILD.md` cách B trong container `ubuntu:24.04` sạch, từ tệp phát hành
  `dxos-0.5.0.tar.gz` (`sha256sum -c SHA256SUMS` đạt): Python 3.13.18 (deadsnakes), Node 22.23.5, GNU Make 4.3;
  `make venv deps`, `make build` (`apps/core-admin/dist`, `apps/workspace-web/dist`), `make test` (pytest 419 đạt,
  3 bỏ qua; vitest 210/210), `make install PREFIX=/opt/desktiny`; xóa thư mục mã nguồn, `desktiny-migrate core` trên
  PostgreSQL tạo 24 bảng, `dx_core` và `dx_workspace` báo 0.5.0, `uvicorn dx_core.main:app` chạy từ bản đã cài,
  `/health/live` trả 200.
- **Đã kiểm 29/11:** ONLYOFFICE `10.0.0.1` chạy thật (tạo, sửa, lưu phiên bản 2, mở lại), chi tiết `docs/acceptance.md`.
- **Đã kiểm 29/11 (Workspace, tag `v0.5.1` `1d4a06a`, Raphael-Fug):** worktree sạch ở đúng tag, Windows 11, Node 22.17.0,
  npm 10.9.2, không Docker. `npm ci` (252 gói; `npm audit` báo 12 lỗ hổng mức moderate, chưa xem từng gói), `npm run lint`
  0 lỗi 0 cảnh báo, `npm run typecheck` 0 lỗi (workspace-web, core-admin), `npm test` vitest 210/210 (39 tệp, 0 bỏ qua),
  `npm run build` đạt.
- **E2E 29/11 trên <https://desktiny.cloud> (`v0.5.1`, gói Văn thư, tài khoản `staff`):** mã test của tag cho **2 đạt,
  1 hỏng** ("seeded staff creates a dossier"). Hỏng vì hai lỗi của test (hướng dẫn lần đầu che nút *Tạo hồ sơ* trong hồ
  sơ trình duyệt mới; chỉ điền `input` bắt buộc, bỏ sót `select`, `textarea`) và **một lỗi sản phẩm**: ô ngày không bắt
  buộc để trống gửi `""` nên không tạo được hồ sơ (`ngay_van_ban: '' is not a 'date'`). Với hai PR sửa
  (`fix/truong-ngay-chon-de-trong`, `test/e2e-huong-dan-va-o-bat-buoc`) chạy lại **3/3 đạt**; bản nháp test tạo ra đã xóa.
- **Đã kiểm 29/11, lần 1 (Dking2007, `0f8a6b2`):** `check_version.py`: 0.5.1 khớp 20 chỗ; `backup.py --help`,
  `restore.py --help` chạy được; CI `main` xanh; Release mới nhất `v0.5.1` có `dxos-0.5.1.tar.gz`, hai SBOM và
  `SHA256SUMS` (đã tải về kiểm khớp khi phát hành); <https://desktiny.cloud/health> trả 200. Lượt này không dựng lại
  Compose vì Docker tắt; lượt dựng gần nhất là các dòng 29/11 ở trên (v0.5.0 ứng viên, `main` sau #66 với ONLYOFFICE 10).
- **Chưa kiểm**: ScanCode.
- **Đã kiểm 29/11 (Core, `main` `0f8a6b2`, Mai1174; Ubuntu 22.04, Docker 29.8, Python 3.13.5, clone mới):**
  `ruff check packages services scripts tests examples infra` sạch; `pytest -q` với PostgreSQL 17.5
  (`DX_TEST_POSTGRES_URL`) **429 đạt**, 0 bỏ qua; `pytest -q packages/flowkit/tests` **67 đạt**;
  `python scripts/export_contracts.py && git diff --exit-code contracts`: không khác.

- **Đã kiểm 02/12 (gói nguồn `v0.8.0` và nhánh 0.8.1, `ubuntu:24.04` sạch, Python 3.13.18, Node 22):** làm đúng BUILD.md
  cách B từ gói nguồn. `v0.8.0`: `make test` 457 đạt, 5 bỏ qua (không có PostgreSQL), vitest 212 đạt; tìm ra lệnh `uvicorn`,
  `alembic` trong `$PREFIX/bin` hỏng khi xóa mã nguồn. Sửa ở 0.8.1, kiểm lại: cài ra `/opt/desktiny`, dời thư mục nguồn, hai
  lệnh chạy, không còn đường dẫn nguồn.
- **Đã kiểm 04/12, lần 2 (Core, tag `v0.8.3` `672e73f`, Mai1174; Ubuntu 22.04, Python 3.13.5 trong container, clone mới):**
  `ruff check packages services scripts tests examples infra` sạch; `pytest -q` với PostgreSQL 17.12 **471 đạt**, 0 bỏ qua;
  `pytest -q packages/flowkit/tests` **67 đạt**; `export_contracts.py`: `contracts` không khác; `check_version.py`: 0.8.3 khớp 20 chỗ.
- **Đã kiểm 04/12, lần 2 (Workspace, cùng bản clone, Node 22.23.5, Mai1174 chạy):** `npm run lint`, `typecheck`, `build` đạt; vitest
  **212/212**. Luồng hồ sơ qua trình duyệt, sao lưu và khôi phục, tự phục hồi trên tệp phát hành: [nghiem-thu.md](docs/nghiem-thu.md).
  `npm run test:e2e` **3/3** khi đã cài gói; kịch bản hồ sơ ở màn giả lập 390 px 14/14. **Chưa kiểm** lượt này: rà tay trên điện thoại thật.
- **Đã kiểm 04/12, lần 2 (Dking2007, `2e9f9c0`):** `check_version.py --tag v0.8.4 --since v0.8.3`: 0.8.4 khớp 20 chỗ, tăng
  số đủ; CI trên `2e9f9c0` xanh 10/10 lượt kiểm (gồm chạy thật trên stack, Core chạy một mình từ gói nguồn, nâng rồi lùi bản).
  Release `v0.8.3` (Latest): tải `dxos-0.8.3.tar.gz` và ba SBOM, `sha256sum -c SHA256SUMS` đạt 4/4. Bản trực tuyến: `/`,
  `/console/`, `/health`, OpenID của Keycloak trả 200; `/workspace/v1/cases` không token trả 401 (API sống); API báo **0.8.0**.
  **Chưa kiểm** lượt này: BUILD.md cách B trong `ubuntu:24.04`.
- **Đã kiểm 04/12, lần 2 (Dking2007, clone mới `2e9f9c0`; Windows 11 26300 + Docker Desktop 29.9.2, Compose 5.6.1, 16 GB RAM,
  Git Bash, Python 3.13.16, Node 24.21.0):** `scripts/chay_that.sh` (project `dxthu`, cổng 8095, `DOWN=1`, gói Pack đóng từ tag
  `v1.2.0`) **đạt toàn bộ** trong 13 phút: stack khỏe sau 241 s; `seed.py`, `seed_demo.py`; 7 lệnh `make demo-*`; luồng hồ sơ
  qua trình duyệt 14/14 bước; ClamAV 4/4 ca; vượt rào 18/18 bị chặn; WCAG 22 trang 0 lỗi nghiêm trọng/cao; tự phục hồi
  (API trở lại sau 18 s); sao lưu 15 s, khôi phục 6 s, 13 bảng và 16 tệp khớp; đổi gói, 14 container Core giữ nguyên. Đây là
  lượt đầu trên Windows + Docker Desktop, với Keycloak chạy `start` (chế độ production) của #135.
- **Đã kiểm 04/12, lần 2 (Dking2007, Release `v0.8.4`):** tag `v0.8.4` trỏ `2e9f9c0`, đúng commit đã rà ở các dòng trên. Tải
  `dxos-0.8.4.tar.gz` và ba SBOM, `sha256sum -c SHA256SUMS` đạt 4/4; giải nén tarball so với `git archive v0.8.4`: không khác tệp nào.
- **Đã kiểm 05/12, lần 2 (Dking2007, `main` mang mã 0.8.6 + Pack 1.3.1; Windows 11 + Docker Desktop):** `scripts/chay_that.sh` đạt toàn bộ: luồng
  hồ sơ 14/14, ClamAV 4/4, vượt rào 18/18, axe 32 trang (sáng và tối), tự phục hồi 18 s, sao lưu rồi khôi phục 13 bảng và 16 tệp, đổi gói giữ 14
  container, E2E 3/3 (ghi ở [#141](https://github.com/Dking2007/DXOS_Desktiny/pull/141)).
- **Đã kiểm 05/12, lần 2 (Release `v0.8.6`, Mai1174):** tag `v0.8.6` trỏ `81a5ceb`, CI `main` trên commit đó xanh 10/10. Tải `dxos-0.8.6.tar.gz` và ba
  SBOM, `sha256sum -c SHA256SUMS` đạt 4/4; giải nén so với `git archive v0.8.6`: không khác tệp nào. Nghiệm thu trên chính tệp này: [nghiem-thu.md](docs/nghiem-thu.md).
- **Đã kiểm 05/12, lần 2 (Dking2007, Release `v1.0.0` và Pack `v1.3.2`; Windows 11 + Docker Desktop):** tag `v1.0.0` trỏ `88ab820`, CI `main` trên commit đó
  xanh 12/12; `check_version.py --tag v1.0.0 --since v0.8.6`: 1.0.0 khớp 20 chỗ, tăng số đủ. Lần chạy CI do đẩy tag đỏ ở bước kiểm tương thích vừa thêm
  (`git fetch` không ghi đè tag có sẵn): đó là lỗi của bước CI, không phải của mã, và đã sửa ở [#147](https://github.com/Dking2007/DXOS_Desktiny/pull/147); không gắn lại tag. Tải
  `dxos-1.0.0.tar.gz` và ba SBOM, `sha256sum -c SHA256SUMS` đạt 4/4; giải nén so với `git archive v1.0.0`: 669 tệp, không khác tệp nào; Pack `v1.3.2`
  275 tệp, không khác. Kho Pack cài thử gói và plugin vào Desktiny `v1.0.0` trong CI (`cai-vao-desktiny`). `scripts/chay_that.sh` trên chính hai tệp
  phát hành đạt toàn bộ, E2E 3/3 ([nghiem-thu.md](docs/nghiem-thu.md), [tóm tắt](docs/nghiem-thu/v1.0.0/tom-tat.txt)).
- **Đã kiểm 05/12, lần 2 (Dking2007, Release `v1.0.1` và Pack `v1.3.3`, bản nộp; Windows 11 + Docker Desktop, Python 3.13):** tag `v1.0.1` trỏ
  `cc129c8`, CI `main` trên commit đó xanh 11/11, CI chạy trên tag và workflow phát hành xanh, CodeQL không còn cảnh báo mới; `check_version.py --tag v1.0.1 --since v1.0.0`: 1.0.1 khớp 20 chỗ, tăng số
  đủ; `--compat v1.0.0` đạt. `pytest` toàn bộ trên Windows **472 đạt**, 5 bỏ qua (cần PostgreSQL), 0 lỗi (trước 1.0.1: 4 lỗi chỉ trên Windows). Tải
  `dxos-1.0.1.tar.gz` và ba SBOM, `sha256sum -c SHA256SUMS` đạt 4/4; giải nén so với `git archive v1.0.1`: 670 tệp, không khác; Pack `v1.3.3`
  275 tệp, không khác; CI của Pack cài thử vào Desktiny `v1.0.1`. `scripts/chay_that.sh` trên chính hai tệp phát hành đạt toàn bộ, axe **36** trang
  (thêm dạng giấy và dạng tập hồ sơ), E2E 3/3 ([nghiem-thu.md](docs/nghiem-thu.md), [tóm tắt](docs/nghiem-thu/v1.0.1/tom-tat.txt)).
- **Đã kiểm 05/12, lần 2 (Core và Workspace, tag `v0.8.6` `81a5ceb`, Mai1174; Ubuntu 22.04, Python 3.13.5 trong container, Node 22, clone mới):** `ruff check`
  sạch; `pytest -q` với PostgreSQL 17.12 **476 đạt**, 0 bỏ qua; `pytest -q packages/flowkit/tests` **67 đạt**; `export_contracts.py`: `contracts` không khác;
  `check_version.py`: 0.8.6 khớp 20 chỗ; `npm ci` 0 lỗ hổng; `lint`, `typecheck`, `build` đạt; vitest **227/227**.
- **Đã kiểm 05/12, lần 2 (Core, tag `v1.0.1` `cc129c8`, bản nộp, Mai1174; Ubuntu 22.04, Python 3.13.5 trong container, clone mới):** `ruff check`
  sạch; `pytest -q` với PostgreSQL 17.12 **478 đạt**, 0 bỏ qua; `pytest -q packages/flowkit/tests` **67 đạt**; `export_contracts.py`: `contracts` không khác;
  `check_version.py`: 1.0.1 khớp 20 chỗ; gói copyleft duy nhất vẫn là `psycopg` (LGPL-3.0). Bốn nguyên lý trên chính tệp phát hành `dxos-1.0.1.tar.gz`
  + Pack `v1.3.3`: 7/7 `make demo-*` đạt, số đo qua MQTT thật, ký Ed25519, 3 số đo giả mạo bị từ chối, Object Lock chặn xóa manifest
  ([kết quả](https://github.com/Dking2007/DXOS_Desktiny/pull/150#issuecomment-7431673237)).
- **Đã kiểm 05/12, lần 2 (Workspace, tag `v0.8.6` `81a5ceb`, Raphael-Fug; Windows 11, Node 22.17.0, npm 10.9.2, clone mới, không Docker):** `npm ci`
  và `npm audit` 0 lỗ hổng; `lint`, `typecheck`, `build` đạt; vitest **227/227** (41 tệp); test của plugin `vn-document-format` **37/37**; chạy xong
  kho không đổi tệp nào.
- **Đã kiểm 05/12, lần 2 (Workspace, tag `v1.0.1` `cc129c8`, bản nộp, Raphael-Fug; Windows 11, Node 22.17.0, npm 10.9.2, clone mới, không Docker):**
  `npm ci` và `npm audit` 0 lỗ hổng; `lint`, `typecheck`, `build` đạt; vitest **227/227** (41 tệp); test của plugin `vn-document-format` **37/37**;
  chạy xong kho không đổi tệp nào.
- **E2E 05/12 (Raphael-Fug), mã test của tag, chạy vào <https://desktiny.cloud> bằng tài khoản `staff`:** **3/3 đạt**. Bản trực tuyến chạy mã `v0.8.6` cộng
  một commit riêng của bản demo (nút xem tài khoản dùng thử ở trang đăng nhập, không có trong kho) và plugin Văn thư của Pack `v1.3.1`.
- **E2E 05/12, lần 2 (Raphael-Fug), mã test của tag `v1.0.1`, chạy vào <https://desktiny.cloud> bằng tài khoản `staff`:** **3/3 đạt**; hồ sơ nháp do
  test tạo đã xóa. Bản trực tuyến chạy mã `v1.0.1` cộng commit riêng của bản demo (nút xem tài khoản dùng thử) và plugin Văn thư của Pack `v1.3.3`.
- **03/12:** đã bật *Private vulnerability reporting* ở cả hai kho (kiểm qua API GitHub). Bản trực tuyến còn chạy 0.8.0.

## 4. Rủi ro còn lại và cách xử lý

| Rủi ro | Mức | Việc cần làm | Người | Hạn |
|---|---|---|---|---|
| ONLYOFFICE 8.3.3 trong bản 0.5.0 có CVE-2026-110385, CVE-2026-110652 | Đã xử lý trên `main` | Nâng lên `10.0.0.1`, chạy thật 29/11: tạo, sửa, lưu (phiên bản 2), mở lại ([#57](https://github.com/Dking2007/DXOS_Desktiny/issues/57)); phát hành `v0.5.1` 29/11/2026 | Dking2007 | xong |
| Chưa phát hành 0.5.0 | Đã xử lý | `v0.5.0` phát hành 29/11/2026; Bản mở rộng `v1.0.0` cùng ngày, `requirements.txt` theo tag | Dking2007 | xong |
| Ba lỗi nhỏ trong Core từ review #47 | Đã xử lý | [#50](https://github.com/Dking2007/DXOS_Desktiny/issues/50), [#51](https://github.com/Dking2007/DXOS_Desktiny/issues/51), [#52](https://github.com/Dking2007/DXOS_Desktiny/issues/52) sửa ở PR #68, #70, #69, mỗi lỗi có test | Mai1174 | xong |
| Plugin ONLYOFFICE báo "0 pt" khi cỡ chữ đặt qua style (người bảo trì ONLYOFFICE chỉ ra) | Thấp | [#56](https://github.com/Dking2007/DXOS_Desktiny/issues/56), đã sửa trong kho 29/11; gửi PR mới lên ONLYOFFICE là việc tùy chọn | Raphael-Fug | xong |
| PR #49 (khung Thông báo) chưa merge | Đã xử lý | Merge #54 rồi #49, có trong 0.5.0 | Raphael-Fug | xong |
| 19 commit cũ trên `main` còn trailer đồng tác giả công cụ AI | Thấp | Không viết lại lịch sử đã công bố (sẽ đổi mã commit của tag). Từ 28/11 không thêm trailer mới | Nhóm trưởng | đã quyết |
| CVE mới (rà soát 29/11) của PostgreSQL 17.5, Valkey 8.1.1, Mosquitto 2.0.20, ClamAV 1.4.3, Keycloak 26.2.5 | Đã xử lý trên `main` | Nâng bản vá (17.12, 26.8.2, 8.1.12, 2.0.23, 1.4.7; Nginx 1.28.3, RustFS 1.0.7), chạy thật trên stack mới ([#74](https://github.com/Dking2007/DXOS_Desktiny/issues/74), `docs/acceptance.md`); phát hành `v0.6.0` 29/11/2026 | Dking2007 | xong |
| `npm audit` (02/12): 0 cảnh báo sau khi nâng `cross-spawn` lên 7.1.2 (trước đó 1 cảnh báo nghiêm trọng, chỉ ở công cụ dựng) | Đã xử lý | Kiểm lại trước khi nộp | Raphael-Fug | xong |
| Giấy phép Python đổi khi đổi `requirements.lock` | Thấp | CI `compliance` kiểm mỗi lần push | Dking2007 | thường xuyên |
| 8 CVE mức trung bình của Keycloak công bố 25/11–03/12, chưa có bản vá (mới nhất `26.8.2`, đang dùng) | Trung bình | Theo dõi bản Keycloak mới ([#136](https://github.com/Dking2007/DXOS_Desktiny/issues/136)); có bản vá thì nâng và chạy lại luồng đăng nhập. CI Trivy chỉ quét image tự dựng, không quét image Keycloak | Dking2007 | khi có bản vá |
| Bản trực tuyến còn chạy 0.8.0 (bản nộp 0.8.6) | Đã xử lý | Nâng lên mã `v0.8.6` và plugin Văn thư của Pack `v1.3.1` ngày 05/12, có sao lưu trước và sau | Raphael-Fug | xong |

## 5. Đối chiếu yêu cầu đề thi

Nguồn đối chiếu ngày 21/11/2026: [Thể lệ](https://vfossa.vn/tin-tuc/the-le-olp-phan-mem-nguon-mo-nam-2026-760.html)
(09/06/2026) và [Đề thi](https://vfossa.vn/tin-tuc/de-thi-phan-mem-nguon-mo-olp-2026-798.html) (30/09/2026).

### 5.1 Tiêu chí PoF (50 điểm) và bằng chứng

| Tiêu chí (tối đa) | Lỗi bị trừ theo thể lệ | Bằng chứng trong kho |
|---|---|---|
| 1. Quản lý mã nguồn (5) | không web viewer, không truy cập mở, không thực sự dùng | Kho công khai trên GitHub; commit không tính merge: Dking2007 113, Raphael-Fug 51, Mai1174 34 (29/11, `git shortlog -sn --no-merges`); mọi thay đổi qua pull request có CI; một số PR được thành viên khác review (README, mục Pull request trong hai kho của nhóm) |
| 2. Giấy phép OSI (10) | thiếu giấy phép trong từng tệp; không tương thích; thiếu thông báo mục đích; thiếu toàn văn | Apache-2.0; SPDX trong mọi tệp mã; `reuse lint` 567/567; [LICENSE](LICENSE), [LICENSES/](LICENSES/); README mục Giấy phép nêu lý do và tính tương thích |
| 3. Release (5) | không có; không theo phiên bản; định dạng không mở | [Releases](https://github.com/Dking2007/DXOS_Desktiny/releases) từ `v0.1.1` đến bản nộp ([nop-bai.md](docs/nop-bai.md)) theo SemVer, `.tar.gz` kèm `SHA256SUMS`, SBOM từ `v0.5.0`, chữ ký Sigstore từ `v0.8.0` |
| 4. Biên dịch từ mã nguồn (10) | thiếu hướng dẫn; sửa tay header; không cấu hình được; công cụ đóng; không chạy ngoài thư mục nguồn | [BUILD.md](BUILD.md): `make venv deps build test`, cấu hình qua `.env`, `make install PREFIX=` rồi chạy từ bản đã cài (mục 3) |
| 5. Thư viện, gói đính kèm (10) | không dùng thư viện hệ thống; đính kèm gói dự án khác; sửa mã gói đính kèm | [THIRD_PARTY.md](THIRD_PARTY.md); phụ thuộc lấy qua npm, PyPI, image chính thức; `psycopg` nạp libpq của hệ điều hành; không có `vendor/` (mục 2) |
| 6. Tài liệu, giao tiếp (10) | thiếu bug tracker; thiếu changelog; thiếu README | [Issues](https://github.com/Dking2007/DXOS_Desktiny/issues) (32 issue, 5 milestone); [CHANGELOG.md](CHANGELOG.md); [README.md](README.md), [README_EN.md](README_EN.md); [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md), [CODE_OF_CONDUCT](CODE_OF_CONDUCT.md); bản chạy trực tuyến <https://desktiny.cloud/> |

### 5.2 Yêu cầu bắt buộc của đề

| Yêu cầu | Thành phần | Trạng thái |
|---|---|---|
| Core headless ở Tầng 1, không cung cấp giao diện | `services/core-api`, `core-worker`; chỉ có API `/core/v1/` | Có. `--profile core` không phục vụ trang nào (`/`, `/console/` trả 404). Core admin (`apps/core-admin`) là client riêng ở Tầng 2, chỉ chạy với profile `console` hoặc `workspace` |
| Identity/SSO | Keycloak, OIDC code flow + PKCE | Có |
| API Gateway | Nginx (`infra/gateway/nginx.conf`): định tuyến, kiểm token và phiên (từ 0.8.4), giới hạn tần suất, CSP, chặn `/internal/` | Có |
| Dữ liệu có cấu trúc và phi cấu trúc | Schema/record có phiên bản (PostgreSQL); tệp có phiên bản (RustFS, S3) | Có |
| Workflow | Engine đồ thị (`packages/flowkit`), run, human task | Có |
| Ít nhất một ứng dụng giao diện trong H-P-D-I | Workspace: H (giao việc, trao đổi), P (hồ sơ, phê duyệt, quy trình), D (báo cáo, một phần) | Có. I (Trí tuệ) ở mức tính năng hỗ trợ, giới hạn ghi ngay dưới bảng |

Trạng thái I (Trí tuệ), đối chiếu mã trong `services/workspace-api/src/dx_workspace` và [docs/ai-features.md](docs/ai-features.md):

- Trợ lý trả lời cách dùng phần mềm và quy trình (`assistant.py`, `POST /assistant/chat`), chỉ dựa trên bài tri thức do
  quản trị viên viết hoặc sinh từ gói quy trình đã phát hành. 20 tính năng AI khai trong `ai_core.py` (`FEATURES`),
  gồm hỏi đáp về hồ sơ, đọc tài liệu điền biểu mẫu, soạn văn bản hành chính, tóm tắt, giao việc bằng câu nói, tìm theo ý nghĩa.
- Mặc định **tắt hết**; dự án **không kèm model**, quản trị viên khai một dịch vụ AI bên ngoài (Anthropic, OpenAI,
  Gemini, DeepSeek, Ollama, vLLM hoặc cổng tương thích). Tính năng chưa bật trả 409 `ai_feature_disabled`.
- Giới hạn: AI chỉ đề xuất, không tự trình, duyệt hay giao việc; 50 lượt/người/ngày; tối đa 60 trang một tệp; vector
  lưu trong cột JSON, chưa dùng cơ sở dữ liệu vector. Dùng dịch vụ đám mây nghĩa là nội dung được gửi ra dịch vụ đó.
- Mức đã kiểm: test backend với dịch vụ AI giả (`tests/test_ai.py`, `test_assistant.py`); 31/10 gọi thật Ollama
  `gpt-oss:20b` và `bge-m3`. **Chưa thử** với dịch vụ đám mây thật và tài liệu scan.
- 29/11 (Raphael-Fug): bản trực tuyến có quản trị viên khai Google Gemini và bật cả 19 tính năng, nên `POST
  /ai/cases/{id}/summary` và `/assistant/chat` trả 200 có nội dung; vì vậy **chưa kiểm** được "chưa bật thì 409" trên bản
  đó. **Chưa kiểm**: rà tay H-P-D-I 10 phút trên máy tính và điện thoại 390 px.
- **Đã kiểm 05/12, lần 2 (H-P-D-I và AI, Raphael-Fug), bằng kịch bản Playwright trên bản trực tuyến:**
  - Máy tính: `staff` tạo và trình hồ sơ, `manager` trả lại kèm lý do, `staff` trình lại, `manager` duyệt; hồ sơ "Đã phê duyệt", lý do trả lại còn ở tab
    *Lịch sử & bản đã trình*; `manager` giao việc cho `staff`; mở *Báo cáo*. Không có lỗi trang, không có phản hồi 5xx.
  - Màn giả lập 390 px (Chromium), hai tài khoản: 9 trang và một trang hồ sơ không tràn ngang, không lỗi.
  - AI đang bật trên bản trực tuyến: tóm tắt hồ sơ và trợ lý trả 200 có nội dung. "Chưa bật thì 409 `ai_feature_disabled`" kiểm bằng test của tag:
    `test_ai.py`, `test_assistant.py`, `test_assistant_data.py`, `test_form_blank_fields.py` **34/34**.
  - Hồ sơ và công việc do kịch bản tạo đã xóa, hủy hoặc lưu trữ. **Chưa kiểm**: người rà tay 10 phút trên máy tính và điện thoại thật.
- **Đã kiểm 05/12, lần 2 (H-P-D-I và AI, Raphael-Fug, bản trực tuyến chạy `v1.0.1`), kịch bản Playwright 12/12 đạt:** `staff` tạo hồ sơ kèm tệp
  và trình, `manager` trả lại kèm lý do, `staff` sửa và trình lại, `manager` duyệt; lý do trả lại còn ở tab *Lịch sử & bản đã trình*; `manager` giao việc,
  `staff` thấy ở *Công việc*; `director` mở *Báo cáo*. Màn 390 px, hai tài khoản: 10 trang mỗi người không tràn ngang, không lỗi. AI: tóm tắt hồ sơ và
  trợ lý trả 200 có nội dung; "chưa bật thì 409" kiểm bằng test của tag (`test_ai.py`, `test_assistant.py`, `test_assistant_data.py`,
  `test_form_blank_fields.py`) **34/34**. Hồ sơ đã lưu trữ, việc đã hủy. **Chưa kiểm**: người rà tay 10 phút trên máy tính và điện thoại thật.

### 5.3 Bốn nguyên lý kỹ thuật

| Nguyên lý | Đã có (bằng chứng, lệnh demo) | Còn thiếu |
|---|---|---|
| Vòng đời dữ liệu, đẩy dữ liệu lịch sử xuống hồ dữ liệu | `core-worker` xuất lịch sử ra Parquet trong bucket `dx-lake`, manifest SHA-256 nối chuỗi, đọc bằng DuckDB (`dx_core/lake.py`, `make demo-lake`, `test_lake_ot.py`) | Iceberg/Delta, truy vấn phân tán |
| Hội tụ IT/OT, dữ liệu cảm biến | MQTT (Mosquitto) hoặc HTTP → bản sao số có phiên bản → cảnh báo và quy trình sự cố (`dx_core/ot.py`, `make demo-ot`) | OPC UA, CSDL chuỗi thời gian; thiết bị giả lập |
| Phả hệ, nguồn gốc, chất lượng dữ liệu | Sự kiện OpenLineage có facet chất lượng, `GET /core/v1/lineage` (`make demo-lineage`); phiên bản tệp SHA-256; trang *Phả hệ & chất lượng* trong Console (`make demo-trace`) | Phả hệ đến từng cột của mọi báo cáo |
| Zero-Trust, GitOps, quét mã độc ở biên | OIDC và quyền theo tài nguyên cho mọi API; ClamAV từ chối tệp không quét được (`make demo-clamav`); nhật ký chuỗi băm neo ra hồ dữ liệu (`make demo-audit`); `scripts/reconcile.py` theo tag, tự quay về (`make reconcile`) | mTLS, két mật mã riêng, GitOps nhiều máy |

- **Đã kiểm 29/11 (`main` `8daa99c`, Core giống hệt `0f8a6b2`, Mai1174):** dựng Compose profile `workspace`, `ot`, `security` từ clone mới
  (`bootstrap.py`, `seed.py`), chạy `make demo-lake demo-ot demo-lineage demo-audit` rồi `make demo-clamav`:
  - `demo-ot`: 6 số đo qua MQTT, bản sao số 6 phiên bản, trạng thái `alert` ở 65 °C, mở quy trình sự cố;
  - `demo-lake`: 3 dòng nhật ký và 6 phiên bản bản ghi ra Parquet trong `dx-lake`, manifest SHA-256; DuckDB đọc
    lại không qua PostgreSQL;
  - `demo-lineage`: phả hệ PostgreSQL và MQTT → job → hồ dữ liệu, `not_null(id)`, `unique(id)` đạt;
  - `demo-audit`: UPDATE bị trigger chặn; sửa sau khi tắt trigger bị bắt (`content_modified`); tính lại cả chuỗi
    thì so với đầu chuỗi trong hồ dữ liệu báo không khớp; hoàn tác xong chuỗi lại hợp lệ;
  - `demo-clamav`: tệp EICAR bị từ chối (`malware_detected`), tệp sạch qua.

  Trên stack mới tinh, chạy `demo-lake` trước `demo-ot` thì hồ dữ liệu trống (Core chưa có lịch sử) và `demo-audit`
  bỏ qua bước so với hồ dữ liệu; khi trình diễn chạy `demo-ot` trước.

- **Đã kiểm 04/12, lần 2 (tệp phát hành `v0.8.3`, Mai1174):** `demo-ot`, `demo-lake`, `demo-lineage`, `demo-audit`, `demo-clamav`,
  `demo-trace`, `demo-bench` đạt 7/7 ([log tóm tắt](docs/nghiem-thu/v0.8.3/tom-tat.txt)).
- **Đã kiểm 05/12, lần 2 (tệp phát hành `v0.8.6`, Mai1174):** bảy lệnh trên đạt 7/7 ([log tóm tắt](docs/nghiem-thu/v0.8.6/tom-tat.txt)).

Đối chiếu đầy đủ: [docs/doi-chieu-de-thi.md](docs/doi-chieu-de-thi.md).

### 5.4 Nộp bài

Email trước **17:00 06/12/2026** tới `olpvietnam@vaip.vn` và `thuky@vfossa.vn`, tiêu đề
`BÀI THI PMNM 2026 - [Tên Đội] - [Tên Trường]`, nội dung theo mẫu của BTC (thành viên, người hướng dẫn, đường dẫn kho,
xác nhận đăng ký qua trường, cam kết bản quyền). Chấm kho mã 07–09/12; chung kết 10/12, trình bày 15 phút.

## 6. Đóng góp ra ngoài

| Việc | Nơi nhận | Trạng thái 29/11 |
|---|---|---|
| Plugin `vn-document-format` (Nghị định 30/2020/NĐ-CP) | [ONLYOFFICE PR #730](https://github.com/ONLYOFFICE/onlyoffice.github.io/pull/730) | **Đã merge 07/11/2026** |
| Ghi chú nâng cấp 26.7.5 | [Keycloak PR #54464](https://github.com/keycloak/keycloak/pull/54464) | Chờ người bảo trì xét |

Chi tiết và phản hồi của người bảo trì: [docs/contribution-log.md](docs/contribution-log.md).

- **Đã kiểm 29/11, lần 1 (Dking2007, API GitHub):** ONLYOFFICE #730 đã merge 07/11/2026; Keycloak #54464 còn mở,
  chưa có review hay bình luận của người bảo trì, cập nhật cuối 29/10/2026.
- **Đã kiểm 03/12, lần 2 (Mai1174, API GitHub):** ONLYOFFICE #730 đã merge; Keycloak #54464 vẫn mở, chưa có phản hồi.
- **Đã kiểm 04/12, lần 2 (Dking2007, API GitHub):** ONLYOFFICE #730 đã merge 07/11/2026; Keycloak #54464 vẫn mở, 0 bình
  luận, 0 review, cập nhật cuối 29/10/2026.

## 7. Phân công rà lại và ký

Mỗi người chạy lại phần của mình theo [KICH_BAN.md](docs/tu-ra-soat/KICH_BAN.md), ghi kết quả bằng
[MAU.md](docs/tu-ra-soat/MAU.md) vào PR sửa tệp này (thêm dòng "Đã kiểm <ngày>" vào đúng mục), rồi ký ở bảng dưới.

| Thành viên | Mục phụ trách | Lần 1 (trước 01/12) | Lần 2 (03/12, sau 0.5.1 trở lên) |
|---|---|---|---|
| Dking2007 | 1 Giấy phép · 2 Thành phần bên ngoài · 3 Release, vận hành · 4 rủi ro ONLYOFFICE · 6 Đóng góp ra ngoài | Dking2007, 29/11/2026 | Dking2007, 05/12/2026 (`v0.8.6`, `v1.0.0`, `v1.0.1`) |
| Raphael-Fug | 3 Workspace (lint, typecheck, vitest, E2E) · 5.2 H-P-D-I và AI · Bản mở rộng: plugin đóng gói | Raphael-Fug, 29/11/2026 | Raphael-Fug, 05/12/2026 (`v0.8.6`, `v1.0.1`) |
| Mai1174 | 3 Core (`pytest` với PostgreSQL) · 5.3 Bốn nguyên lý (chạy 5 lệnh `make demo-*`) · Bản mở rộng: gói giao diện, plugin kết nối | Mai1174, 29/11/2026 | Mai1174, 05/12/2026 (`v0.8.6`, `v1.0.1`) |

Chúng tôi đã tự rà soát và khai báo trung thực theo thể lệ OLP PMNM 2026.
