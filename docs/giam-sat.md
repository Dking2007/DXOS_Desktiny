# Giám sát bằng Prometheus và Grafana (tùy chọn)

Mặc định **tắt**: `make up`, `--profile core` và các lệnh demo không chạy, không tải image và không cần cấu hình nào của phần
này. Khi bật, hai container riêng chạy trên cùng máy: Prometheus đọc số đo của Core và Workspace, Grafana vẽ lên một bảng.

## Bật, tắt

```bash
make up-observability     # chạy make up, rồi bật số đo, Prometheus, Grafana; in địa chỉ Grafana
make down-observability   # tắt cả ba, giữ dữ liệu đã đo; Core và Workspace vẫn chạy
```

Không dùng `make`:

```bash
METRICS_ENABLED=true docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace --profile observability up -d
```

Chỉ chạy Core: thay `--profile workspace` bằng `--profile core`; ô Workspace khi đó báo “Không”.

Các lệnh `make up*` khác dựng lại API với `METRICS_ENABLED` lấy từ `.env`. Muốn luôn bật, đặt `METRICS_ENABLED=true` trong
`.env`. Tương tự, đang dùng `make up-secure` thì đặt `CLAMAV_HOST=clamav` trong `.env` **trước khi** chạy
`make up-observability` hay `make down-observability`, nếu không việc quét mã độc sẽ tắt.

| | Địa chỉ (chỉ trên máy chủ) | Đổi cổng trong `.env` |
|---|---|---|
| Grafana | `http://127.0.0.1:3000` | `GRAFANA_PORT` |
| Prometheus | `http://127.0.0.1:9090`, không có đăng nhập | `PROMETHEUS_PORT` |

Xem từ máy khác: mở đường hầm `ssh -L 3000:127.0.0.1:3000 <máy chủ>`, không mở hai cổng này ra ngoài.

## Mật khẩu Grafana

Tài khoản `admin`, mật khẩu là `GRAFANA_ADMIN_PASSWORD` trong `.env`. `scripts/bootstrap.py` sinh ngẫu nhiên; với `.env` cũ chưa
có, `make up-observability` thêm vào (không in ra). Để trống thì Grafana không khởi động, nên không bao giờ có tài khoản
`admin/admin`. Biến này chỉ dùng ở lần chạy đầu; đổi về sau:

```bash
docker compose --env-file .env -f infra/compose/compose.yaml --profile observability exec grafana grafana cli admin reset-admin-password '<mật khẩu mới>'
```

## Số đo

`GET /metrics` của Core (cổng 8001) và Workspace (cổng 8002), chỉ có khi `METRICS_ENABLED=true`, định dạng văn bản của
Prometheus. Mã: `packages/platform-kit/src/dx_platform/metrics.py`, không thêm thư viện.

| Tên | Nhãn | Nghĩa |
|---|---|---|
| `dx_http_requests_total` | `method`, `route`, `status` | Số yêu cầu đã trả lời |
| `dx_http_request_duration_seconds` | `method`, `route` | Thời gian đến khi bắt đầu trả lời (histogram, 5 ms – 10 s) |
| `dx_ready` | | 1 khi cơ sở dữ liệu trả lời; với Core thì cả kho tệp |
| `up` (Prometheus tự tạo) | `job` | 1 khi đọc được số đo của dịch vụ |

`route` là mẫu đường trong mã (`/workspace/v1/cases/{case_id}`), không phải địa chỉ được gọi; đường không có trong mã gộp vào
`unmatched`, method lạ gộp vào `OTHER`. Vì vậy không có mã người dùng, hồ sơ, tài liệu, từ khóa, token hay nội dung nào trong số
đo, và số chuỗi dữ liệu có giới hạn. `/metrics` và `/health/*` không được đếm.

## An toàn

- Cổng công khai (gateway) không có đường tới `/metrics`, Prometheus hay Grafana.
- `/metrics` không đòi đăng nhập trong mạng nội bộ của Compose: container khác trong mạng đó đọc được. Số đo không chứa dữ
  liệu cá nhân.
- Grafana nằm ở mạng riêng, chỉ tới được Prometheus, không tới được cơ sở dữ liệu. Hai container chạy chỉ đọc, bỏ mọi
  capability.
- Không gửi gì ra ngoài: Prometheus không có `remote_write`; Grafana tắt báo cáo sử dụng, kiểm bản mới, tin tức, gravatar, tự
  cài plugin.

## Lưu trữ và giới hạn

- Volume `prometheus-data` giữ 15 ngày, tối đa khoảng 1 GB; `grafana-data` giữ tài khoản Grafana. `scripts/backup.py` không sao
  lưu hai volume này. Xóa số đo: `make down-observability` rồi `docker volume rm <project>_prometheus-data`.
- Bảng `Desktiny: Core và Workspace` nạp từ `infra/observability/grafana/dashboards/desktiny.json`; sửa tệp rồi khởi động lại
  Grafana. Muốn thử nghiệm thì tạo bảng khác trong Grafana.
- Bộ đếm nằm trong bộ nhớ của tiến trình, về 0 khi khởi động lại (Prometheus tự xử lý). Chạy uvicorn nhiều worker thì mỗi lần
  đọc chỉ thấy một worker; Compose chạy một.
- `increase()` và `rate()` là ước lượng; lần gọi đầu tiên của một đường chưa được tính. Phân vị 95 suy từ các mốc của histogram.
- Chưa đo: worker, hàng đợi, PostgreSQL, Keycloak, kho tệp, CPU và RAM. Chưa có cảnh báo tự gửi.
- Image Grafana khoảng 2 GB, Prometheus khoảng 0,4 GB khi đã giải nén. Grafana mất chừng nửa phút ở lần chạy đầu.
