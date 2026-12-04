# Bản ghi quyết định kiến trúc (ADR)

Mỗi bản ghi trả lời một câu "vì sao chọn cách này mà không chọn cách kia": bối cảnh, quyết định, cái được, cái mất và
bằng chứng chạy được trong kho. Các quyết định đã có từ trước, nay mới được chép lại thành văn bản vào ngày 04/12/2026.
Bản ghi không bị sửa ý; khi đổi quyết định thì viết bản mới và ghi "Thay thế bởi ADR-xxxx" ở bản cũ.

| Số | Quyết định | Trạng thái |
|---|---|---|
| [0001](0001-core-headless-tach-workspace.md) | Core headless tách khỏi Workspace: hai CSDL, chỉ nói chuyện qua `/core/v1/` | Đang áp dụng |
| [0002](0002-nghiep-vu-la-goi-cai-dat.md) | Nghiệp vụ là gói `.zip` khai báo và plugin cô lập, không sửa mã Core | Đang áp dụng |
| [0003](0003-dong-co-quy-trinh-flowkit.md) | Động cơ quy trình tự viết (`dx-flowkit`), xuất BPMN 2.0; không dùng Flowable hay Camunda | Đang áp dụng |
| [0004](0004-cong-nginx.md) | Cổng API là Nginx; không dùng APISIX hay Kong | Đang áp dụng |
| [0005](0005-kho-doi-tuong-rustfs.md) | Kho đối tượng là RustFS qua giao thức S3; không dùng MinIO | Đang áp dụng |
| [0006](0006-ho-du-lieu-parquet-duckdb.md) | Hồ dữ liệu là Parquet và DuckDB trong kho đối tượng; chưa dùng Iceberg hay Trino | Đang áp dụng |

Mẫu cho bản mới: Bối cảnh · Quyết định · Lý do · Cái giá phải trả · Bằng chứng · Khi nào xem lại.
