# Tìm kiếm chung

`GET /workspace/v1/search?q=…&types=…&limit=…` (trang `/search` và ô tìm ở đầu trang). Mã:
`services/workspace-api/src/dx_workspace/discovery.py`, chỉ mục: `search_index.py`, migration `workspace_0029`.

## Tìm gì

| Loại | Phần chữ được tìm |
|---|---|
| Công việc | tiêu đề, mô tả |
| Hồ sơ | tên, mã hồ sơ (`HS-000041`, hoặc chỉ số `41`) |
| Tài liệu | tên tệp, nhãn |
| Bài viết | nội dung bài |
| Tin nhắn | nội dung tin |

**Không tìm trong nội dung tệp**: chữ bên trong PDF, ảnh (kể cả ảnh quét), Word, Excel, video không được đọc hay lập chỉ
mục. Dữ liệu điền trong biểu mẫu hồ sơ và bình luận cũng không nằm trong tìm kiếm này.

## Khớp thế nào

- Tìm một đoạn ký tự liền nhau, ở bất cứ đâu trong chữ: `bao c` ra “Báo cáo”. Không tách từ, không xếp hạng theo độ liên
  quan, không sửa lỗi gõ.
- Không phân biệt hoa thường, dấu thanh, dấu mũ; `đ` như `d`. Chữ dựng sẵn và chữ tổ hợp (NFC, NFD) như nhau. Gõ có dấu cũng
  ra chữ không dấu hoặc khác dấu.
- `%`, `_`, `\` là ký tự thường. Từ khóa 2–200 ký tự, ngoài khoảng đó trả 422; chỉ có khoảng trắng hoặc dấu thì kết quả rỗng.
- Mỗi loại trả tối đa `limit` mục (1–50, mặc định 8), mới nhất trước; `total` là tổng số mục người hỏi được xem.

## Quyền

Chỉ mục chỉ thu hẹp số dòng phải đọc. Sau đó mỗi dòng vẫn qua đúng quy tắc của màn hình tương ứng (người liên quan và cấp
quản lý của công việc, hồ sơ; quyền đọc của tệp; phạm vi bài viết; thành viên và mốc xem lịch sử của cuộc trò chuyện) rồi mới
đếm. Thu hồi quyền có hiệu lực ngay ở lần tìm kế tiếp. Token của ứng dụng khác bị từ chối (403).

## Chỉ mục

Năm chỉ mục GIN `gin_trgm_ops` trên chữ đã bỏ dấu (`dx_search_fold`). `pg_trgm` đi kèm PostgreSQL, có sẵn trong image đang
dùng; không thêm dịch vụ nào. PostgreSQL cập nhật chỉ mục trong cùng giao dịch ghi dòng, nên không có độ trễ hay việc lập lại
chỉ mục. Chọn trigram thay cho `tsvector` vì `tsvector` khớp theo từ, sẽ làm mất kiểu tìm theo đoạn đang có.

Giới hạn:

- Từ khóa không có ba chữ hoặc số liền nhau (ví dụ `ng`) không dùng được chỉ mục, vẫn đúng nhưng chậm như trước.
- Từ khóa khớp rất nhiều dòng vẫn chậm, vì phải kiểm quyền từng dòng để đếm đúng.
- Bỏ dấu trong PostgreSQL xử lý dấu U+0300–U+036F, đủ cho tiếng Việt; dấu của một số chữ viết khác có thể không khớp.
- Chỉ mục chiếm thêm chỗ và làm việc ghi tốn thêm một ít.
- Ô tìm riêng trong từng danh sách (Công việc, Hồ sơ, Tài liệu) không đổi và chưa dùng chỉ mục này.

## Số đo

`scripts/bench_search.py`, 02/12/2026, PostgreSQL 17.12 trong Docker trên máy phát triển, dữ liệu tổng hợp: 50.000 tin nhắn,
10.000 công việc, 10.000 hồ sơ, một người xem được tất cả (trường hợp nặng nhất). Trung vị 5 lần gọi API, không qua mạng và
gateway; cùng mã, chỉ bật hoặc tắt bước dùng chỉ mục; hai cách ra cùng số kết quả. Năm chỉ mục chiếm 20 MB.

| Từ khóa | Kết quả | Không chỉ mục | Có chỉ mục |
|---|---:|---:|---:|
| `quyết toán đợt` | 80 | 12.980 ms | 84 ms |
| `không có đâu` | 0 | 13.308 ms | 44 ms |
| `số 1999` | 14 | 13.071 ms | 50 ms |
| `báo cáo` | 17.827 | 13.114 ms | 3.848 ms |
| `ng` (2 ký tự) | 70.000 | 13.003 ms | 13.232 ms |

Đây là một lần đo trên một máy, không phải cam kết về tốc độ. Đo lại:

```bash
DX_TEST_POSTGRES_URL=postgresql+psycopg://<người>:<mật khẩu>@localhost:5432/dx_test python scripts/bench_search.py
```

`tests/test_search_postgres.py` chạy trong CI trên PostgreSQL thật: khớp có dấu, không dấu cho cả năm loại, không lộ qua
người dùng và ứng dụng khác, chỉ mục theo kịp thêm, sửa, xóa, `EXPLAIN` cho thấy chỉ mục được dùng, nâng cấp từ bản cũ và lùi.
