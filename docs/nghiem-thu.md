# Biên bản nghiệm thu trên cặp bản phát hành Core v0.6.0 + Expansion Pack v1.1.0

> **Đây là lượt nghiệm thu cũ (29/11/2026), trên cặp v0.6.0 + v1.1.0.** Cặp nộp bài là Core `v0.8.0` + Pack `v1.1.2`
> ([nop-bai.md](nop-bai.md)); lượt nghiệm thu trên cặp đó được ghi thành mục riêng ở đầu tệp này sau khi hai tag được
> gắn, không ghi đè kết quả cũ. Từ 30/11, CI chạy cùng bộ kiểm này trên mã `main` ở mỗi lần đẩy (`scripts/chay_that.sh`).

Mục đích: người ngoài nhóm làm lại được từ hai tệp phát hành và thấy cùng kết quả. Mỗi mục ghi lệnh đã chạy, kết quả thật
và tệp bằng chứng đi kèm trong [`docs/nghiem-thu/`](nghiem-thu/). Ca nào chưa chạy được thì ghi "bỏ qua" kèm lý do, không
suy ra là đạt.

| Mục | Kết quả |
|---|---|
| 1. Dựng từ tệp phát hành, kiểm SHA256SUMS, theo hướng dẫn công khai | **Đạt** trên Ubuntu 22.04. Windows: **chưa chạy** |
| 2. Luồng qua trình duyệt: đăng nhập → cài Pack → hồ sơ có tệp → trả lại → trình lại → duyệt | **Đạt 14/14 bước** |
| 3. Kiểm dịch ClamAV: tệp sạch / tệp thử / dịch vụ quét dừng | **Đạt 3/3 ca**, thêm 1 ca bật lại |
| 4. Tự phục hồi | **Đạt** |
| 5. Truy ngược một chỉ số báo cáo về dữ liệu nguồn | Tính năng mới, có sau v0.6.0: **đạt** trên mã nhánh `nghiem-thu/v0.6.0`, chưa nằm trong bản phát hành |

## 1. Dựng từ tệp phát hành

| | |
|---|---|
| Core | tag `v0.6.0`, commit `024a2ff067f9d57504744e6c537dd93bfb7426a8`, tệp `dxos-0.6.0.tar.gz` |
| SHA-256 Core | `b2f6492791ce05e200da0a5afdd6d818f93b376c97b40c4649c366c4a9536771`, khớp `SHA256SUMS` |
| Expansion Pack | tag `v1.1.0`, commit `ae8b64c5af37fdf6326bb11f971041f19451ced7` ([kho](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.1.0)) |
| SHA-256 Pack | `desktiny-expansion-pack-1.1.0.tar.gz` `67f13cd4…0ed0`, `desktiny-expansion-pack-goi-cai-1.1.0.tar.gz` `70d7de45…90c3`, cả hai khớp `SHA256SUMS` |
| Máy | Ubuntu 22.04.5 LTS, Docker Engine 29.8.0, Docker Compose 5.5.1, 16 CPU, 28 GB RAM |
| Ngày chạy | 29/11/2026, 17:02–17:21 UTC |
| Người chạy | thành viên nhóm, trên máy phát triển của nhóm (chưa phải người ngoài nhóm, chưa phải máy mới) |

Lệnh đã chạy, theo [installation.md](installation.md) mục A3, trong thư mục giải nén `dxos-0.6.0`:

```bash
sha256sum -c SHA256SUMS --ignore-missing          # dxos-0.6.0.tar.gz: OK
tar xzf dxos-0.6.0.tar.gz && cd dxos-0.6.0
python scripts/bootstrap.py --base-url http://localhost:8095
export COMPOSE_PROJECT_NAME=dxnghiemthu
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo
python scripts/seed_demo.py --confirm-demo
```

| Mốc | Giờ (UTC) | Từ lúc bắt đầu |
|---|---|---|
| Chạy `bootstrap.py` | 17:02:11 | 0:00 |
| `up --build -d` xong, 11 container chạy, gateway trả 200 | 17:06:05 | 3 phút 54 giây (build 3 phút 47 giây) |
| Nạp xong dữ liệu demo, đăng nhập được | 17:07:37 | 5 phút 26 giây |

Khác với hướng dẫn, ghi lại để người chạy sau biết:

- **Cổng 8095 thay 8080**: máy đã có một stack khác chiếm 8080; dùng `--base-url` đúng như mục "Xử lý sự cố" của hướng dẫn.
- **`COMPOSE_PROJECT_NAME=dxnghiemthu`**: `compose.yaml` đặt sẵn `name: dx-workspace`. Trên máy đã từng chạy Desktiny, lệnh
  trong hướng dẫn sẽ dùng lại volume `dx-workspace_*` cũ, tức không còn là cài sạch. Đặt tên project riêng thì mọi
  volume đều mới. Trên máy sạch thật thì không cần.
- **Bộ đệm image Docker không trống**: máy đã từng build Desktiny, nên 3 phút 47 giây build ngắn hơn trên máy mới tinh
  (phải tải image nền và gói npm, PyPI).
- **Python**: `bootstrap.py` chạy bằng Python 3.13 (trong container `python:3.13`); `seed.py` và `seed_demo.py` cần gọi
  `docker compose` nên chạy bằng Python 3.10 của máy và vẫn chạy được.

**Chưa chạy: Windows + Docker Desktop.** Nếu trình diễn trên Windows, một thành viên khác cần chạy lại mục 1 đến 4 trên
máy đó theo phần [Cách chạy lại](#cách-chạy-lại) và ghi vào bảng ở cuối trang.

## 2. Luồng nghiệp vụ qua trình duyệt

Kịch bản [`tests/acceptance/nghiem-thu.mjs`](../tests/acceptance/nghiem-thu.mjs) (Playwright, Chromium, 1440 px) bấm trên
giao diện như người dùng, rồi đối chiếu bằng API. Lượt chạy 17:13:21–17:14:01 UTC, 40 giây. Kết quả máy đọc được:
[`luong-ket-qua.json`](nghiem-thu/luong-ket-qua.json).

| # | Bước | Tài khoản | Kết quả |
|---|---|---|---|
| 1 | Đăng nhập qua Keycloak | `staff` | Đạt |
| 2 | Cài gói giao diện `mot-cua-xa/goi-mot-cua-xa-1.2.1.zip` từ tệp phát hành Pack | `director` | Đạt: giao diện "Một cửa cấp xã" đang dùng ([ảnh](nghiem-thu/02-cai-goi.png)) |
| 3 | Cài và duyệt quyền plugin đóng gói `plugin-tinh-han-1.1.1.zip` | `director` | Đạt: `enabled` |
| 4 | Tải tệp 1 lên Kho tài liệu | `staff` | Đạt |
| 5 | Tạo hồ sơ nháp theo quy trình của gói | `staff` | Đạt |
| 6 | Đính tệp 1, lưu | `staff` | Đạt: 1 tệp |
| 7 | Chuyển duyệt (lần 1) | `staff` | Đạt: `processing` |
| 8 | Trả lại kèm lý do | `manager` | Đạt: `needs_revision` ([ảnh](nghiem-thu/08-tra-lai.png)) |
| 9–10 | Tải tệp 2, sửa hồ sơ đính thêm tệp 2 | `staff` | Đạt: 2 tệp |
| 11 | Trình lại (lần 2) | `staff` | Đạt |
| 12 | Duyệt bước 1 | `manager` | Đạt: `processing` |
| 13 | Duyệt bước 2 | `director` | Đạt: `approved` ([ảnh](nghiem-thu/13-duyet-xong.png)) |
| 14 | Đối chiếu trạng thái cuối, tệp đã chốt, quyết định và lịch sử | `staff` | Đạt |

Đối chiếu ở bước 14 (từ `GET /workspace/v1/cases/{id}`):

- Trạng thái cuối `approved`; 2 lần trình.
- Lần trình 1 chốt 1 tệp, lần trình 2 chốt 2 tệp (`files_snapshot`). Tệp 1 có cùng SHA-256
  `5f981fb1…` ở cả hai lần, nghĩa là bản đã chốt không bị thay.
- Quyết định theo thời gian: `return → approve → approve`.
- Lịch sử: `case.created → case.updated → case.submitted → case.decision → case.updated → case.submitted → case.decision →
  case.decision`, khớp thứ tự thao tác ([ảnh tab Lịch sử](nghiem-thu/14-lich-su.png)).

Bỏ qua trong lượt này: các plugin **kết nối** của Pack (Ký số, Sổ văn bản, Tiếp nhận…). Chúng cần máy chủ plugin riêng, và
trên Linux đang vướng địa chỉ `host.docker.internal` (issue #18, #19 của kho Pack). Đã kiểm riêng trên stack thử nghiệm
ngày 29/11, không nằm trong lượt này.

Phát hiện khi xem ảnh, đã sửa trên nhánh này (sau v0.6.0):

- Thanh "Tiến trình xử lý" ghi "Đang chờ quyết định" cho một bước đã bị hủy (`cancelled`: người khác cùng bước đã ký).
  Nay ghi "Đã hủy, không cần duyệt" và làm mờ bước đó.

Phát hiện chưa sửa, chuyển cho kho Pack: khung "Hạn giải quyết" của plugin Tính hạn hiện chữ `null` khi hồ sơ đã kết
thúc (ảnh tab Lịch sử, cột phải).

## 3. Kiểm dịch ClamAV

Cùng stack, bật theo [installation.md](installation.md) mục A5b (`CLAMAV_HOST=clamav`, thêm `--profile security`). ClamAV
1.4.7 khỏe sau 54 giây. Kịch bản [`tests/acceptance/kiem-dich.mjs`](../tests/acceptance/kiem-dich.mjs) đăng nhập `staff` và
tải tệp lên qua đúng API mà nút "Tải lên" gọi. Log đầy đủ: [`kiem-dich.txt`](nghiem-thu/kiem-dich.txt).

| Ca | HTTP | Mã lỗi | Có trong Kho tài liệu |
|---|---|---|---|
| Tệp sạch | 201 | — | Có |
| Tệp thử EICAR | 422 | `malware_detected` | Không |
| ClamAV bị dừng (`docker compose stop clamav`) | 503 | `scan_unavailable` | Không: tệp chưa quét thì không được nhận |
| Bật lại ClamAV, tệp sạch | 201 | — | Có (khỏe lại sau 26 giây) |

`make demo-clamav` trên cùng stack: EICAR bị từ chối, tệp sạch qua.

## 4. Tự phục hồi

Bản Git `git clone --branch v0.6.0` giống hệt nội dung `dxos-0.6.0.tar.gz`: so `diff -r`, **0 tệp khác nhau**.
`scripts/reconcile.py` chạy trong bản clone này, điều khiển chính stack nghiệm thu. Sự cố gây ra là dừng `core-api` và
xóa hẳn container `workspace-api`. Log: [`tu-phuc-hoi.txt`](nghiem-thu/tu-phuc-hoi.txt).

Đo bằng lời gọi đi tới tận dịch vụ: `401` nghĩa là dịch vụ chạy, chưa đăng nhập; `502` nghĩa là gateway không tới được
dịch vụ.

| Thời điểm | `core-api` | `workspace-api` |
|---|---|---|
| Trước sự cố | 401 | 401 |
| Sau khi dừng / xóa | 502 | 502 |
| `reconcile.py --ref 'tag:v*' --once`, 17 giây sau | 401 | 401 |

Dữ liệu còn nguyên sau phục hồi: hồ sơ của mục 2 vẫn `approved`, đăng nhập và tải tệp (qua ClamAV) vẫn chạy.

Phát hiện, đã sửa trên nhánh này: khi máy đã chạy đúng tag, `reconcile.py` của v0.6.0 dựng lại container nhưng **không
chờ, không kiểm và không in gì**; nó cũng chỉ xét các container còn tồn tại, nên không thấy container đã bị xóa. Bản sửa
so danh sách dịch vụ trong cấu hình với container thật, gọi tên từng dịch vụ thiếu hoặc dừng, chờ đến khi khỏe rồi báo
kết quả (mã thoát 1 nếu không khỏe lại). Chạy lại cùng sự cố với bản sửa:

```
Đang chạy đúng v0.6.0 (024a2ff0); dựng lại: workspace-api (thiếu), core-api (exited).
Đã tự phục hồi, mọi container khỏe.
mã thoát 0 sau 23 s
```

Ghi chú cho giám sát: gateway cố ý không mở đường kiểm sức khỏe của dịch vụ ra ngoài (`infra/gateway/nginx.conf`). Gọi
`/core/health` hay `/workspace/health` qua gateway chỉ nhận trang giao diện web (200), kể cả khi dịch vụ đã dừng. Muốn biết
dịch vụ còn sống thì dùng healthcheck của container (`docker compose ps`) hoặc gọi một API như trên.

## 5. Truy ngược một chỉ số về dữ liệu nguồn

Chỉ số: **Sự cố vượt ngưỡng đã xử lý**, tức số lượt quy trình sự cố do số đo vượt ngưỡng mở ra trong kỳ và đã kết thúc
thành công.

- Trên giao diện: Core Admin (`/console/`, tài khoản `technical-admin`) › **Phả hệ & chất lượng**. Bấm vào con số, chọn
  một sự cố.
- Bằng lệnh: `make up-ot`, rồi `make demo-trace`.
- Qua API: `GET /core/v1/lineage/incidents?days=90`.

Với mỗi sự cố, trang cho thấy chuỗi ([ảnh](nghiem-thu/truy-nguoc-chi-so.png)):

1. **Thiết bị và số đo**: mã thiết bị, giá trị so với ngưỡng, giờ đo. Số đo đến bằng đường nào được suy từ người ghi
   phiên bản: qua broker MQTT (có topic), qua API HTTP của dịch vụ, hay giả lập gọi thẳng. Bản giả lập không bao giờ
   được ghi là MQTT.
2. **Bản sao số**: bản ghi và đúng phiên bản vượt ngưỡng.
3. **Quy trình sự cố**: lượt chạy, trạng thái, giờ mở và giờ đóng.
4. **Hồ dữ liệu**: tệp Parquet chứa lượt chạy và tệp chứa phiên bản bản sao số. Tệp được **đọc lại bằng DuckDB** để xác
   nhận có đúng dòng đó, và SHA-256 được so với giá trị ghi lúc xuất.
5. **Kiểm chất lượng của lượt xuất đó**: số dòng, số ô trống ở cột khóa, số id trùng, các phép kiểm `not_null(id)`,
   `unique(id)`.

Kết quả chạy `make demo-trace` với broker MQTT thật (Mosquitto 2.0.23, profile `ot`), trên stack dựng từ nhánh này:

```
✓ gửi qua MQTT mqtt:1883, topic desktiny/devices/may-bom-3629/readings
✓ vượt ngưỡng ['temperature'] → mở quy trình sự cố, lượt chạy 0e328345… trạng thái waiting
✓ kỹ thuật trực xử lý xong sự cố 0e328345… → succeeded
✓ xuất hồ dữ liệu: 3 tệp mới
✓ chỉ số “Sự cố vượt ngưỡng đã xử lý” = 2 (đang mở 2); truy được nguồn 2/2, có trong hồ dữ liệu 2/2
    ← số đo {'temperature': 62.0, 'vibration': 2.0} … qua broker MQTT, topic desktiny/devices/may-bom-3629/readings
    ← bản sao số 1d057199… phiên bản 5
    → lượt chạy trong s3://dx-lake/workflow_runs/month=2026-11/part-667979e4-….parquet
✓ đọc lại bằng DuckDB: có dòng này; SHA-256 khớp; lượt xuất 1 dòng, thiếu 0 ô khóa, trùng 0 id
    → phiên bản bản sao số trong s3://dx-lake/record_versions/month=2026-11/part-667979e4-….parquet
✓ đọc lại bằng DuckDB: có dòng này; SHA-256 khớp; lượt xuất 6 dòng, thiếu 0 ô khóa, trùng 0 id
```

Thiết bị là giả lập (`python -m dx_core.ot simulate`), nhưng số đo đi qua broker thật, rồi qua cầu MQTT vào bản sao số,
giống đường của một thiết bị thật. Bước "kỹ thuật trực xử lý xong" trong `demo-trace` được ghi thẳng, bằng đúng thay đổi mà
`POST /core/v1/human-tasks/{id}/complete` tạo ra, vì bản demo không có phiên đăng nhập của kỹ thuật viên.

Test: `test_an_incident_figure_traces_back_to_the_reading_and_the_lake_file`. Test này kiểm chuỗi từ số đo đến tệp,
trường hợp sự cố chưa được xuất thì ghi là chưa xuất chứ không đoán, tệp bị sửa sau khi xuất thì SHA-256 báo lệch, và
người không có quyền quản trị kỹ thuật bị chặn (403).

## Cách chạy lại

Một lệnh làm lại mục 2–5 trên một stack dựng từ mã đang có: `scripts/chay_that.sh` (ghi kết quả vào
`test-results/chay-that/`). CI chạy đúng lệnh này ở mỗi lần đẩy mã (job "Chạy thật trên stack Compose"; kết quả tải về ở mục
Artifacts của lượt chạy). Muốn kiểm từng bước trên stack dựng từ tệp phát hành thì làm như dưới đây.

Cần Docker (Linux) hoặc Docker Desktop với WSL 2 (Windows), Python 3.13, Node.js 22. Hai kịch bản trong `tests/acceptance`
chỉ dùng trình duyệt và API, nên lấy từ kho (`git clone`, rồi `npm ci` ở thư mục gốc) và chạy nhắm vào stack dựng từ tệp
phát hành.

```bash
# 1. Tải, kiểm SHA, dựng (Linux; Windows dùng PowerShell: $env:COMPOSE_PROJECT_NAME="dxnghiemthu", py -3.13 thay python)
gh release download v0.6.0 -R Dking2007/DXOS_Desktiny -p 'dxos-0.6.0.tar.gz' -p SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
gh release download v1.1.0 -R Dking2007/Desktiny_expansion_pack
sha256sum -c SHA256SUMS
tar xzf dxos-0.6.0.tar.gz && tar xzf desktiny-expansion-pack-goi-cai-1.1.0.tar.gz   # gói cài nằm ở dist/
cd dxos-0.6.0
python scripts/bootstrap.py --base-url http://localhost:8080
export COMPOSE_PROJECT_NAME=dxnghiemthu
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo && python scripts/seed_demo.py --confirm-demo

# 2. Luồng qua trình duyệt (từ thư mục kho đã npm ci; npx playwright install chromium nếu chưa có)
BASE_URL=http://localhost:8080 CREDS=<dxos-0.6.0>/infra/identity/generated/demo-credentials.txt \
PACK_DIR=<thư mục dist của gói cài> OUT=ket-qua node tests/acceptance/nghiem-thu.mjs

# 3. ClamAV: đặt CLAMAV_HOST=clamav trong .env, thêm --profile security, chờ clamav healthy, rồi
for CASE in sach eicar; do CASE=$CASE BASE_URL=… CREDS=… node tests/acceptance/kiem-dich.mjs; done
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace --profile security stop clamav
CASE=dung BASE_URL=… CREDS=… node tests/acceptance/kiem-dich.mjs

# 4. Tự phục hồi (cần bản git clone đúng tag, chép .env và infra/identity/generated sang)
docker stop dxnghiemthu-core-api-1; docker rm -f dxnghiemthu-workspace-api-1
python scripts/reconcile.py --ref 'tag:v*' --once --profile workspace --profile security
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/workspace/v1/me    # 401 là đã sống lại
```

`ket-qua/ket-qua.json` ghi từng bước, đạt hay lỗi, thời gian và ảnh chụp. Mật khẩu chỉ đọc từ tệp credential, không in ra.

## Các lượt đã chạy

| Ngày | Người chạy | Hệ điều hành | Mục 1 | Mục 2 | Mục 3 | Mục 4 | Ghi chú |
|---|---|---|---|---|---|---|---|
| 29/11/2026 | thành viên nhóm | Ubuntu 22.04, Docker 29.8 | Đạt | 14/14 | 3/3 | Đạt | Máy phát triển, cổng 8095, project `dxnghiemthu` |
| | | Windows + Docker Desktop | | | | | Chưa chạy |
