# ADR-0005: Kho đối tượng là RustFS qua giao thức S3

Trạng thái: đang áp dụng (từ 20/10/2026) · Ghi lại: 04/12/2026

## Bối cảnh

Core cần lưu byte của tệp và hồ dữ liệu theo giao thức S3, có Object Lock để khóa ghi một lần. Lúc khởi đầu (19/10/2026)
stack dùng image `minio/minio`. Kiểm lại ngày 04/12/2026:

- Image `minio/minio` không còn trên Docker Hub.
- Kho GitHub `minio/minio` đã chuyển sang lưu trữ (archived).
- Giấy phép của MinIO là AGPL-3.0.

## Quyết định

Dùng RustFS (Apache-2.0), image chính thức, ghim phiên bản và digest (`rustfs/rustfs:1.0.7`). Core chỉ nói chuyện qua
giao thức S3 bằng `boto3`, không dùng API riêng của RustFS.

## Lý do

- Image chính thức vẫn được phát hành và cập nhật; dựng lại được từ đầu trên máy sạch.
- Cùng giấy phép Apache-2.0 với dự án, không phải giải thích ranh giới AGPL.
- Có Object Lock, đủ cho bucket hồ dữ liệu ghi một lần.

## Cái giá phải trả

- RustFS mới hơn MinIO, cộng đồng nhỏ hơn. Mới chạy thật với RustFS, chưa thử với kho S3 khác.
- Tính năng S3 dùng được giới hạn ở phần RustFS hỗ trợ.

## Bằng chứng

- `make demo-audit`: xóa manifest giữ đầu chuỗi nhật ký trong bucket khóa ghi một lần bị từ chối.
- `scripts/thu_khoi_phuc.sh`: sao lưu rồi khôi phục, 16 tệp khớp.

## Khi nào xem lại

Khi RustFS ngừng phát hành bản vá, hoặc khi triển khai lên một dịch vụ S3 có sẵn của khách hàng. Đổi chỉ là việc cấu hình
(`S3_ENDPOINT`), vì Core chỉ dùng giao thức S3.
