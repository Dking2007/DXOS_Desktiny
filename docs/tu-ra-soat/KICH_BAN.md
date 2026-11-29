<!--
SPDX-FileCopyrightText: 2026 Desktiny contributors
SPDX-License-Identifier: Apache-2.0
-->

# Kịch bản tự rà soát PoF

Dùng để mỗi thành viên chạy lại phần mình phụ trách trong [SELF_REVIEW.md](../../SELF_REVIEW.md) và
`SELF_REVIEW.md` của [kho Bản mở rộng](https://github.com/Dking2007/Desktiny_expansion_pack), rồi ký. Ghi kết quả
theo [MAU.md](MAU.md).

## Lịch

| Lượt | Khi nào | Rà trên |
|---|---|---|
| Lần 1 | trước 01/12/2026 | `main` mới nhất |
| Lần 2 | 03/12/2026, trên tag phát hành cuối cùng trước khi nộp: Desktiny `v0.6.0` hoặc mới hơn, Bản mở rộng `v1.1.0` hoặc mới hơn | đúng tag đó, bản clone mới |
| Trước khi nộp | 05/12/2026 | chỉ mục 0 và mục 5 dưới đây |

## Nguyên tắc

1. **Chỉ ghi điều đã chạy.** Mỗi dòng có ngày, commit (7 ký tự đầu), lệnh và kết quả đếm được ("399 đạt, 1 bỏ qua").
   Không chạy được thì ghi "Chưa kiểm" và lý do.
2. **Rà trên bản sạch.** Clone mới hoặc `git archive`, không rà trên thư mục đang sửa dở.
3. **Thấy lỗi thì mở issue, không sửa trong PR rà soát.** PR rà soát chỉ sửa `SELF_REVIEW.md`; dòng rủi ro ghi số issue.
4. **Không xóa dòng cũ.** Thêm dòng "Đã kiểm <ngày>" mới; dòng cũ giữ làm lịch sử.
5. **Không đưa bí mật vào kết quả:** mật khẩu demo, `.env`, token, đường dẫn máy cá nhân.

## 0. Chuẩn bị (mọi người)

Cần: Git, Docker (Compose v2), Python 3.13, Node 22, GNU Make. Trên Windows dùng Git Bash hoặc WSL.

```bash
git clone https://github.com/Dking2007/DXOS_Desktiny.git desktiny && cd desktiny
git log -1 --format='%h %ad' --date=short          # commit được rà, ghi vào MAU
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt && npm ci
```

## 1. Giấy phép và thành phần bên ngoài (Dking2007)

```bash
node scripts/add_spdx_headers.mjs --check        # "Mọi tệp đã có header SPDX."
node scripts/audit_repo.mjs                      # "Kho sạch: N tệp ..."
pip install "reuse[charset-normalizer]"
mkdir -p /tmp/rs && git -c core.autocrlf=false archive HEAD | tar -x -C /tmp/rs && (cd /tmp/rs && reuse lint)
node scripts/gen_third_party.mjs && git diff --exit-code THIRD_PARTY.md   # không khác = khớp lockfile
make licenses                                    # pip-licenses, đối chiếu giấy phép Python
```

Ghi: số tệp `reuse lint` (x/x), có gói nào mới cần duyệt giấy phép không.

Kiểm thêm mỗi lượt:
- Lỗ hổng của image dịch vụ: tra NVD theo tên và phiên bản trong `infra/compose/compose.yaml` (ONLYOFFICE, Keycloak,
  Nginx, PostgreSQL, RustFS, Valkey, ClamAV, Mosquitto). CVE mới thì mở issue có nhãn `compliance`, như
  [#57](https://github.com/Dking2007/DXOS_Desktiny/issues/57).
- Trạng thái đóng góp ra ngoài (ONLYOFFICE, Keycloak): mở link trong [contribution-log.md](../contribution-log.md),
  có phản hồi mới thì thêm vào mục "Phản hồi của người bảo trì".

## 2. Core (Mai1174)

```bash
docker run -d --name pg-ra-soat -e POSTGRES_USER=test -e POSTGRES_PASSWORD=test-ci-only -e POSTGRES_DB=dx_test \
  -p 5433:5432 postgres:17.12-alpine
export DX_TEST_POSTGRES_URL=postgresql+psycopg://test:test-ci-only@localhost:5433/dx_test
ruff check packages services scripts tests examples infra
pytest -q                                        # ghi số đạt / bỏ qua / lỗi
pip install ./packages/flowkit && pytest -q packages/flowkit/tests
python scripts/export_contracts.py && git diff --exit-code contracts
docker rm -f pg-ra-soat
```

Bốn nguyên lý (cần stack chạy, xem mục 4):

```bash
make demo-lake demo-ot demo-lineage demo-audit   # mỗi lệnh in từng bước đã kiểm, ghi dòng kết luận
make up-secure && make demo-clamav               # tệp EICAR bị chặn
```

## 3. Workspace (Raphael-Fug)

```bash
npm run lint && npm run typecheck && npm test    # ghi số test vitest
npm run build
npm run test:e2e                                 # cần stack chạy và tài khoản demo (mục 4)
```

E2E cần `DX_BASE_URL` (mặc định `http://localhost:8080`), `DX_E2E_STAFF_USERNAME` và `DX_E2E_PASSWORD`; thiếu hai biến
sau thì 2/3 test tự bỏ qua mà lệnh vẫn thoát 0, nên "1 đạt, 2 bỏ qua" **không** tính là đạt. Lần đầu chạy:
`npx playwright install chromium`. Không ghi mật khẩu vào kết quả.

Rà tay 10 phút trên trình duyệt (máy tính và điện thoại 390 px): đăng nhập, tạo và trình hồ sơ, duyệt bằng tài khoản
`manager`, giao việc, mở báo cáo, bật một gói giao diện. Ghi lỗi giao diện thành issue có ảnh chụp.

## 4. Dựng, cài đặt, vận hành, phát hành (Dking2007)

```bash
python scripts/bootstrap.py
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace ps   # mọi dịch vụ healthy
python scripts/backup.py --help && python scripts/restore.py --help                    # diễn tập: docs/operations.md
python scripts/check_version.py                  # số phiên bản khớp mọi chỗ khai báo
```

- Cài từ mã nguồn ngoài thư mục nguồn: làm theo [BUILD.md](../../BUILD.md) cách B trong container `ubuntu:24.04`
  sạch, ghi từng lệnh và kết quả.
- Release: mở <https://github.com/Dking2007/DXOS_Desktiny/releases>, bản mới nhất có `.tar.gz`, `SHA256SUMS`; tải về
  chạy `sha256sum -c SHA256SUMS`.
- Bản trực tuyến: `curl -s -o /dev/null -w '%{http_code}' https://desktiny.cloud/identity/realms/dx/.well-known/openid-configuration`
  trả `200` (chỉ chứng minh Keycloak sống; `/health` do trang web trả nên API chết vẫn báo `200`). Đăng nhập
  `staff` rồi mở *Hồ sơ* để chắc API chạy.

## 5. Kho Bản mở rộng (Mai1174 và Raphael-Fug)

```bash
git clone https://github.com/Dking2007/Desktiny_expansion_pack.git pack && cd pack
pip install pytest ruff -r requirements.txt
make lint && make test && make test-js && make dist
reuse lint                                       # trên bản archive như mục 1
PYTHONPATH=lib python scripts/kiem_phien_ban.py --tag v1.0.0   # số phiên bản repo, gói, plugin
# Chưa phát hành thì báo "CHANGELOG.md thiếu mục ## [1.0.0]" là đúng; lượt 2 chạy với tag vừa phát hành.
```

Cài thử vào Desktiny đang chạy: Quản trị → Gói giao diện → tải `dist/*.zip`; bật plugin; chụp ảnh trước và sau.

## 6. Ghi lại và ký

1. Tạo nhánh `docs/tu-ra-soat-<tên>-<ngày>` (ví dụ `docs/tu-ra-soat-mai-0112`).
2. Chép khối trong [MAU.md](MAU.md), điền, rồi thêm các dòng "Đã kiểm <ngày>" vào đúng mục của `SELF_REVIEW.md`.
3. Có rủi ro mới: thêm dòng vào bảng mục 4 của `SELF_REVIEW.md`, ghi số issue, người và hạn.
4. Mở PR, dán khối MAU vào mô tả PR. Một thành viên khác review rồi merge.
5. Sau khi merge, ký tên và ngày vào bảng mục 7 của `SELF_REVIEW.md` (một PR nhỏ, hoặc gộp ở lượt sau).
