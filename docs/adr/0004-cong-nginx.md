# ADR-0004: Cổng API là Nginx

Trạng thái: đang áp dụng · Ghi lại: 04/12/2026

## Bối cảnh

Đề yêu cầu có API Gateway. Các lựa chọn thường gặp là Apache APISIX, Kong hoặc Nginx. APISIX và Kong có plugin
JWT, OIDC và bảng điều khiển, nhưng cần thêm kho cấu hình (APISIX cần etcd) và cấu hình nằm trong kho đó, không nằm trong Git.

## Quyết định

Cổng là Nginx với một tệp cấu hình [`infra/gateway/nginx.conf`](../../infra/gateway/nginx.conf), dựng cùng Compose:

- Định tuyến `/core/v1/`, `/workspace/v1/`, `/identity/`, các trang web.
- Từ 0.8.4: hỏi dịch vụ trước khi chuyển lời gọi API (`auth_request`). Token sai, phiên hết hạn hay không có thì bị chặn ngay ở cổng.
- Giới hạn tần suất (`limit_req`), CSP, chặn `/internal/` từ bên ngoài.
- Chỉ cổng này mở ra máy chủ; CSDL, Keycloak, kho S3, broker và API nằm trong mạng nội bộ.

## Lý do

- Cấu hình nằm trong Git, đọc được, review được. `tests/test_gateway.py` giữ danh sách đường khớp với mã.
- Không thêm dịch vụ có trạng thái (etcd). Ít thành phần phải vá CVE, khởi động nhanh.
- Kiểm token ở cổng không thay thế việc kiểm ở API. API vẫn kiểm lại token, CSRF và quyền theo tài nguyên, nên cổng hỏng
  cũng không mở được dữ liệu.

## Cái giá phải trả

- Không có bảng điều khiển hay plugin dựng sẵn. Đổi tuyến phải sửa tệp và dựng lại cổng.
- Chưa có mTLS giữa các dịch vụ.
- Mỗi lời gọi tốn thêm khoảng 3 ms vì phải hỏi dịch vụ (đo trên một máy, ghi ở CHANGELOG 0.8.4).

## Bằng chứng

- `scripts/chay_that.sh` mục "Thử vượt rào": 18/18 kịch bản bị chặn đúng. Chỉ cổng gateway mở ra ngoài.
- `tests/test_gateway.py`.

## Khi nào xem lại

Khi cần cổng cho nhiều cụm, quản lý khóa API cho đối tác, hoặc mTLS. Lúc đó cân nhắc APISIX.
