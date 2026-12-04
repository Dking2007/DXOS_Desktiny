# ADR-0006: Hồ dữ liệu là Parquet và DuckDB

Trạng thái: đang áp dụng · Ghi lại: 04/12/2026

## Bối cảnh

Đề yêu cầu đẩy dữ liệu lịch sử khỏi CSDL giao dịch xuống hồ dữ liệu. Có hai cách:

- Dùng nền tảng lakehouse đầy đủ: Iceberg hoặc Delta, cộng Trino hoặc Spark. Mạnh, nhưng mỗi thứ là một cụm dịch vụ riêng.
- Lưu tệp cột trong kho đối tượng đã có, rồi đọc bằng một thư viện nhúng.

## Quyết định

`core-worker` mỗi giờ xuất nhật ký, phiên bản bản ghi và lượt chạy đã xong ra Parquet trong bucket riêng `dx-lake`, chia
theo tháng, tăng dần. Mỗi lần xuất có manifest ghi SHA-256 từng tệp, nối chuỗi với manifest trước. Phân tích đọc bằng
DuckDB nhúng trong tiến trình, không truy vấn PostgreSQL. Bucket bật Object Lock. Mỗi lần xuất ghi một sự kiện OpenLineage.

## Lý do

- Không thêm dịch vụ nào: dùng kho S3 và tiến trình worker sẵn có.
- Parquet là định dạng mở, đọc được bằng nhiều công cụ. Sau này lên Iceberg thì không phải chuyển đổi định dạng.
- Đo cùng một truy vấn trên 1.000.000 dòng: PostgreSQL 1.278–1.327 ms, DuckDB trên Parquet 35–36 ms. Dung lượng 76,6 MB so
  với 10,4 MB.

## Cái giá phải trả

- Chưa có bảng có giao dịch, tiến hóa schema hay quay về thời điểm như Iceberg.
- Chưa có truy vấn phân tán. Một máy đọc toàn bộ tệp liên quan.
- Phả hệ mới làm trọn cho một chỉ số, chưa đến từng cột của mọi báo cáo.

## Bằng chứng

- `make demo-lake`, `make demo-lineage`, `make demo-trace`, `make demo-bench` (số đo ở trên: ba lượt, ghi trong
  [`docs/nghiem-thu/v0.8.1/demo-bench.txt`](../nghiem-thu/v0.8.1/demo-bench.txt)).
- Mã: `services/core-api/src/dx_core/lake.py`.

## Khi nào xem lại

Khi một bộ dữ liệu vượt khả năng đọc của một máy, hoặc khi cần nhiều công cụ cùng ghi vào hồ dữ liệu. Lúc đó cân nhắc
Iceberg trên cùng bucket.
