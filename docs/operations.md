# Vận hành, backup và phục hồi

## Lệnh thường dùng (từ thư mục gốc)

```bash
python scripts/bootstrap.py
# Bật Docker Desktop trước, dùng Linux containers.
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo
# Tùy chọn editor, cùng deployment: sửa ONLYOFFICE_ENABLED=true trong .env trước.
# Recreate workspace-api/worker để nhận cấu hình mới.
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace --profile office up -d
```

Profile `core` chạy Core/SSO/storage độc lập, không có giao diện nào; `console` thêm
công cụ quản trị kỹ thuật Core admin; `workspace` thêm Workspace, web và Core admin. Profile `office` chỉ thêm editor, không tự thêm Workspace. Không chạy chỉ
`--profile office` rồi mong toàn nền tảng xuất hiện. Không đổi project name giữa
các lệnh nếu muốn dùng cùng volume.

```bash
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace ps
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace logs --tail 100 core-api workspace-api core-worker workspace-worker
```

Migration là one-shot service `core-migrate`/`workspace-migrate`. Sau đổi migration,
chạy lại job migrate có chủ ý; không cho mỗi process API tự migrate. Nếu migration
job lỗi, API không được khởi động thành công giả.

## Tự chẩn đoán

`make doctor` (hoặc `python3 scripts/doctor.py`) kiểm máy (Docker, Compose v2, RAM, ổ đĩa), `.env` (khóa thiếu, còn giá
trị mẫu `REPLACE_WITH…` hay quá ngắn, `https` mà cookie chưa `Secure`, quyền đọc tệp) và stack đang chạy (container,
job migrate, Core và Workspace qua cổng, realm Keycloak, ClamAV). Mỗi dòng ĐẠT / CẢNH BÁO / LỖI kèm cách sửa; chỉ đọc,
không in giá trị bí mật nào. Stack chạy với project khác: `python3 scripts/doctor.py --project <tên>`.

## Giám sát

`make up-observability` thêm Prometheus và Grafana trên `127.0.0.1` (mặc định tắt), `make down-observability` để tắt; xem
[giam-sat.md](giam-sat.md).

## Readiness và lỗi phổ biến

- Docker báo `dockerDesktopLinuxEngine` không tồn tại: bật Docker Desktop, chờ engine
  ready, kiểm `docker info`. Đây không phải lỗi source code.
- Keycloak chưa ready: chờ startup/import, đọc log identity; kiểm public issuer và
  client callback. Không tắt audience/issuer validation để né lỗi.
- URL Office không tải/callback không tới: phân biệt browser public URL và URL giữa
  container; `localhost` trong container không phải host hoặc container khác.
- Login sau khi regenerate secret không chạy: realm cũ vẫn giữ secret cũ. Bootstrap
  không rotate dữ liệu đã lưu. Không xóa volume để sửa lỗi production.
- Seed không tìm subject: chỉ seed từ `demo-users.json` đi cùng realm đã import.

## Tự đồng bộ theo bản phát hành và tự phục hồi (GitOps)

`scripts/reconcile.py` giữ cho máy chạy đúng tag phát hành mới nhất. Mỗi lượt chạy làm ba việc:

- dựng lại container bị dừng hoặc bị xóa, rồi chờ đến khi mọi container khỏe;
- khi có tag mới, kiểm chữ ký, dựng bản mới, chờ khỏe;
- bản mới không khỏe thì tự quay về bản trước.

Kết quả chạy thật ghi ở [nghiem-thu.md](nghiem-thu.md#4-tự-phục-hồi). CI chạy lại kịch bản sự cố này ở mỗi lần đẩy mã,
qua `scripts/chay_that.sh`.

Cài cho chạy mỗi phút bằng systemd (máy chủ Linux, tài khoản `desktiny` thuộc nhóm `docker`, kho clone ở
`/opt/desktiny`):

```bash
# Khóa GitHub dùng để ký commit merge pull request: chỉ tag trỏ vào commit có chữ ký hợp lệ mới được triển khai.
sudo -u desktiny mkdir -m 700 /opt/desktiny-gnupg
curl -s https://github.com/web-flow.gpg | sudo -u desktiny GNUPGHOME=/opt/desktiny-gnupg gpg --import
sudo cp infra/systemd/desktiny-reconcile.service infra/systemd/desktiny-reconcile.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now desktiny-reconcile.timer
journalctl -u desktiny-reconcile -f      # "Đang chạy đúng v…, mọi container khỏe." mỗi phút
```

Mã thoát khác 0, ghi trong journal, khi: tag mới chưa ký hoặc chữ ký không khớp khóa đã tin (`unsigned`), có sửa đổi
chưa commit trong thư mục mã (`dirty`), bản mới không khỏe và đã quay về (`rolled_back`), hoặc dựng lại mà vẫn không
khỏe (`unhealthy`). Thử trước, không đổi gì: `python3 scripts/reconcile.py --once --dry-run --require-signed`.

## Nâng cấp và lùi bản

Một bản phát hành là một tag `vX.Y.Z` có `dxos-X.Y.Z.tar.gz`, `SHA256SUMS`, chữ ký Sigstore và chứng nhận nguồn gốc bản
dựng. Migration chỉ thêm (không xóa cột hay bảng trong cùng bản MAJOR), nên bản cũ vẫn chạy được trên CSDL đã nâng.

**Cài từ kho git (đề xuất, cũng là cách `reconcile.py` làm):**

```bash
make doctor                                   # máy và stack đang ổn trước khi đổi
python3 scripts/backup.py --project dx-workspace --out /duong/dan/ngoai/repo/truoc-nang-cap  # mục Sao lưu bên dưới
git fetch --tags && git verify-commit vX.Y.Z  # chỉ nâng lên bản có chữ ký
git checkout vX.Y.Z
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
make doctor                                   # migrate xong, mọi dịch vụ khỏe
```

**Cài từ tệp phát hành:** tải `dxos-X.Y.Z.tar.gz` và `SHA256SUMS`, kiểm `sha256sum -c SHA256SUMS --ignore-missing`, giải
nén cạnh bản đang chạy, chép `.env` và `infra/identity/generated/` của bản cũ sang, rồi chạy lệnh `up` như trên **cùng tên
project** (`COMPOSE_PROJECT_NAME` hoặc mặc định `dx-workspace`) để dùng lại volume.

**Lùi bản:** `git checkout <tag cũ>` (hoặc thư mục giải nén cũ) rồi cùng lệnh `up --build -d`. `reconcile.py` tự làm việc
này khi bản mới không khỏe. Chỉ khôi phục bản sao lưu khi bản mới đã sửa dữ liệu theo cách bản cũ không đọc được; CHANGELOG
ghi rõ ở mục **Changed** khi có trường hợp đó.

Bản cũ không biết migration của bản mới, nên job migrate của nó dừng với `Can't locate revision`. Nếu bản mới có thêm
migration, lùi CSDL **trước khi** đổi mã về tag cũ. Với chỉ mục tìm kiếm (`workspace_0029`, chỉ xóa chỉ mục và hàm, không
đụng dữ liệu):

```bash
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace run --rm workspace-migrate \
  python -m alembic downgrade workspace_0028
```

`reconcile.py` chưa tự làm bước này khi quay về bản trước.

**Thay đổi cần biết khi lên bản sau 0.7.0:**

- Chỉ mục tìm kiếm (`workspace_0029`): job `workspace-migrate` tự bật `pg_trgm` và dựng chỉ mục; trong lúc dựng, ghi vào
  từng bảng phải chờ. PostgreSQL ngoài Compose cần có sẵn phần mở rộng `pg_trgm` (gói contrib), không cần quyền superuser.
- IT/OT: `OT_REQUIRE_SIGNATURE=true` trong Compose. Thiết bị thật phải có khóa: `python -m dx_core.ot keygen --out
  thiet-bi.pem` trên thiết bị, rồi quản trị kỹ thuật của ứng dụng `equipment` đăng ký khóa công khai bằng
  `PUT /core/v1/ot/devices/{mã}/key` (body `{"public_key": "<base64>"}`); thu hồi bằng `DELETE`. Muốn giữ cách cũ (không ký)
  trong lúc chuyển: `OT_REQUIRE_SIGNATURE=false` trong `.env`; thiết bị đã đăng ký khóa thì vẫn bắt buộc ký.
- Hồ dữ liệu: `storage-init` bật versioning và S3 Object Lock cho bucket `dx-lake` (COMPLIANCE, 365 ngày; đổi bằng
  `LAKE_LOCK_MODE`, `LAKE_LOCK_DAYS`, `LAKE_LOCK_DAYS=0` để bỏ qua). Từ đó tệp Parquet và manifest **không xóa được**
  trước hạn, kể cả bằng khóa kho lưu trữ; chỉ `docker compose down -v` (xóa cả volume) mới xóa. Muốn thử trước, đặt
  `LAKE_LOCK_MODE=GOVERNANCE`.
- Container dựng từ mã chạy chỉ đọc (`read_only`), bỏ mọi capability, `no-new-privileges`; thư mục tạm là `/tmp` trong
  bộ nhớ (512 MB). Plugin hay tích hợp tự thêm ghi tệp ra ổ đĩa của container sẽ cần một volume riêng.

## Sao lưu và khôi phục

Hai script chuẩn (Python stdlib, chạy trên Windows/Linux, cần Docker Compose; không in secret):

```bash
# Sao lưu: 3 DB (pg_dump -Fc) + volume object storage (tar.gz) + manifest.json (kích thước, SHA-256)
python scripts/backup.py --project dxos-main --env-file .env --out /duong/dan/ngoai/repo

# Khôi phục vào project đích đã chạy sẵn postgres + object-storage (cùng mật khẩu .env)
docker compose -p dx-restore --env-file .env -f infra/compose/compose.yaml --profile core up -d --no-deps postgres object-storage
python scripts/restore.py <thu-muc-backup> --project dx-restore --env-file .env --confirm
```

`restore.py` kiểm SHA-256 trước, từ chối chạy thiếu `--confirm`, từ chối nếu DB đích đã có bảng (trừ `--force`,
dùng `pg_restore --clean`), và không dùng `--no-owner` (xem lỗi 31/10 bên dưới).

**Có phạm vi:** `dx_core`, `dx_workspace`, `dx_identity` (gồm realm/user Keycloak đã lưu trong DB) và toàn bộ object
storage (RustFS). Thêm `--include-config` thì có cả `config.tar.gz`: `.env` (secret client OIDC, khóa mã hóa) và
`infra/identity/generated/` (realm JSON, tài khoản demo). Khôi phục sang máy khác mà muốn đăng nhập được thì cần tệp
này, vì secret client lưu trong DB `dx_identity` phải khớp `.env`. Tệp chứa secret, quyền đọc chỉ chủ sở hữu (0600):
giữ tách biệt, mã hóa khi chép đi. Giải nén bằng `python scripts/restore.py <thu-muc-backup> --project … --config-to
<thu-muc-moi>` (không ghi đè tệp đã có), rồi dựng project đích bằng `.env` đó.

**Không cần sao lưu:** broker (Valkey, mã Python không dùng `BROKER_URL`, không giữ dữ liệu nghiệp vụ); dữ liệu
ONLYOFFICE (tài liệu lưu về kho tệp qua callback khi đóng hoặc lưu; volume chỉ giữ phiên đang mở và log, phiên
chưa lưu sẽ mất); image và mã nguồn (dựng lại từ tag). Tar volume khi hệ thống đang ghi không phải
snapshot nhất quán giữa DB và object; muốn RPO chặt thì dừng ghi trong lúc sao lưu.

### Diễn tập trọn vòng 28/11/2026, gồm đăng nhập trên bản khôi phục (Ubuntu, Docker Engine 29.8, 16 lõi)

Project Compose riêng `dxkiem` dựng từ `main` (`b582216`), có dữ liệu `seed_demo.py` và hai hồ sơ Một cửa đã duyệt
qua giao diện. Các bước:

1. `python scripts/backup.py --project dxkiem --out <ngoài repo> --include-config`: 2,6 giây (`dx_core` 88.931 B,
   `dx_identity` 223.171 B, `dx_workspace` 290.733 B, `objects.tar.gz` 7.012 B, `config.tar.gz` 3.188 B, quyền 0600).
2. `docker compose -p dxkiem … down -v`: xóa mọi volume của project.
3. Dựng lại `postgres`, `object-storage` trống; `restore.py … --confirm`: 4,9 giây.
4. Dựng lại cả project; đăng nhập `staff` qua Keycloak **thành công**; đủ 15 hồ sơ, hai hồ sơ đã duyệt vẫn
   `approved`; tải một tệp trong Kho tài liệu (vé Core 200, tải 200, 62 byte).
5. `restore.py … --config-to <thư mục mới>`: `.env` và `infra/identity/generated/` khớp từng byte với bản gốc; chạy
   lại vào cùng thư mục bị từ chối, không ghi đè.

Chưa thử: khôi phục sang một máy khác thật; dữ liệu ONLYOFFICE.

### Diễn tập đo 28/11/2026 (Docker Desktop 29.9 trên Windows 11, máy phát triển 20 luồng CPU, PostgreSQL 17.5)

Nguồn: stack đang chạy `dxos-main` (chỉ đọc, không dừng); đích: project tạm `dxos-restore-test` chỉ gồm
`postgres` và `object-storage`, đã `down -v` sau khi đối chiếu.

| Mục | Kết quả |
|---|---|
| Backup | 3,9 giây (dx_core 82.561 B, dx_workspace 747.531 B, dx_identity 217.920 B, objects.tar.gz 10.831 B) |
| Restore (gồm kiểm SHA-256, dừng/khởi động lại object-storage) | 6,2 giây |
| Đối chiếu số dòng | khớp: records 10, audit_logs 65, storage_files 7, human_tasks 9, resources 17 (Core); cases 10, tasks 7, users 6, audit_logs 134, drive_files 7 (Workspace); user_entity 9, client 17 (Identity) |
| Object | 23 tệp / 179.381 B ở nguồn; mọi tệp dữ liệu giống hệt về đường dẫn và kích thước ở đích (đích có thêm 1 tệp khóa 0 B do RustFS tự tạo khi chạy) |
| Từ chối an toàn | thiếu `--confirm` bị chặn; DB đích có 23 bảng bị chặn khi không có `--force` |

Giải thích số: dữ liệu demo rất nhỏ nên thời gian ngắn; RTO thực tế sẽ tăng theo kích thước dữ liệu và chưa gồm
thời gian dựng hạ tầng, nạp `.env`, khởi động API/gateway. Chưa đo: đăng nhập SSO trên môi trường đã khôi phục,
tải tệp qua API, workflow đang chờ.

### Diễn tập tự động ở mỗi lần đẩy mã

`scripts/thu_khoi_phuc.sh` (bước cuối của `scripts/chay_that.sh`, chạy trong CI): sao lưu stack vừa kiểm, khôi phục vào
một project tạm chỉ có `postgres` và `object-storage` (không mở cổng), so số dòng 13 bảng chính của ba CSDL và số tệp
trong kho đối tượng, rồi gỡ project tạm. Lượt 30/11/2026 trên máy phát triển: sao lưu 6 giây, khôi phục 6 giây, 13 bảng
và 16 tệp khớp. Bước này không thay diễn tập có đăng nhập ở trên.

**RPO khuyến nghị:** sao lưu mỗi ngày (cron/Task Scheduler gọi `backup.py`), tức mất tối đa tới 24 giờ dữ liệu;
giảm xuống theo nhu cầu vì một lần backup chỉ mất vài giây ở quy mô này. **RTO đã đo:** 6,2 giây cho bước khôi phục
dữ liệu ở quy mô demo; hãy đo lại trên dữ liệu thật của bạn trước khi cam kết.

## Backup

Chưa có cam kết RPO/RTO. Đặt lịch chỉ sau khi restore đã thử và đo. Tối thiểu backup:
1. Ba database PostgreSQL (Core/Workspace/Keycloak), cùng mốc phù hợp.
2. Toàn bộ object data của RustFS và các immutable file version liên quan.
3. `.env`/realm/config và khóa mã hóa được bảo vệ tách biệt.
4. Office durable data nếu có phiên đang xử lý; không coi Office data thay Core bytes.
5. Phiên bản source/image/migration và file inventory.

Ví dụ dump DB vào stdout (dùng công cụ backup ghi binary an toàn; không dựa vào
PowerShell bản cũ để redirect binary):

```bash
docker compose --env-file .env -f infra/compose/compose.yaml exec -T postgres pg_dump -U dx_bootstrap -d dx_core -Fc > backups/core.dump
```

Lệnh ví dụ không tự backup objects hoặc khóa; không coi một DB dump là full backup.
Nếu cần snapshot nhất quán, tạm dừng tác vụ ghi hoặc dùng quy trình snapshot/WAL
và object retention đã được kiểm chứng. Giữ quyền truy cập backup vì chứa dữ liệu
nhạy cảm. Không thực hiện xóa blob/GC khi chưa đối soát holds/references.

## Restore có kiểm soát

1. Tạo môi trường phục hồi riêng, không ghi đè deployment đang dùng.
2. Chặn worker/action tác động ra ngoài; dừng dispatcher trước khi đưa DB lên.
3. Khôi phục config/secret và Keycloak/DB/objects tương ứng; đối chiếu phiên bản.
4. Kiểm schema migration, checksum/version references, submission snapshots/holds.
5. Đối soát outbox pending, lease hết hạn, run waiting và unknown outcomes; không
   replay hàng loạt action ngoài khi chưa biết action cũ đã thành công hay chưa.
6. Rebuild cache/projection nếu có; bật Core rồi Workspace, dispatcher/worker sau.
7. Smoke SSO, metadata và download đúng hash, hồ sơ/approval history, workflow resume.
8. Ghi thời gian thực tế và mất dữ liệu nếu có trước khi đặt mục tiêu RPO/RTO.

### Kết quả diễn tập 31/10/2026 (Docker Desktop/Windows, PostgreSQL 17.5, dữ liệu demo nhỏ)

Quy trình: dừng `core-api`, `workspace-api` và hai worker; `pg_dump -Fc` ba DB; `tar` volume object-storage;
khởi động lại nguồn; dựng project Compose riêng (`-p dx-restore`, volume mới) và khôi phục vào đó.

- Backup 9 giây, restore 10 giây (DB dump 47 KB / 134 KB / 218 KB, objects 29 KB, 19 tệp). Đây là số quan sát
  trên dữ liệu rất nhỏ, **không** dùng làm RPO/RTO.
- Đối chiếu: số dòng của mọi bảng khớp (Core 23 bảng, Workspace 47, Keycloak 88); hash tổng và số tệp object khớp;
  `alembic_version` là `workspace_0013` / `core_0002`; `core-api` và `workspace-api` lên `healthy` trên dữ liệu đã
  khôi phục, job migration không đổi gì.
- **Lỗi quy trình đã gặp:** `pg_restore --no-owner` làm bảng thuộc `dx_bootstrap`, role `dx_core` mất quyền
  (`permission denied for table alembic_version`) và `core-migrate` thất bại. Khôi phục **không** dùng `--no-owner`
  (các role đã được `init-databases.sh` tạo trên môi trường mới), hoặc cấp lại quyền sau restore.
- Chưa kiểm: SSO và đăng nhập trên môi trường đã khôi phục (không dựng gateway), tải tệp đúng hash qua API,
  tiếp tục workflow đang chờ, đối soát outbox/unknown outcome, khóa mã hóa và `.env` (dùng lại đúng `.env` của nguồn),
  snapshot nhất quán khi hệ thống đang ghi (lần này dừng ghi trước khi sao lưu), Office data.

## Dừng và dữ liệu

`docker compose ... stop` dừng mà giữ dữ liệu. `down` giữ named volumes theo mặc
định; `down -v` xóa dữ liệu vĩnh viễn và **không** là lệnh reset an toàn. Chỉ xóa
volume demo sau khi kiểm đúng deployment và được người vận hành cho phép.
