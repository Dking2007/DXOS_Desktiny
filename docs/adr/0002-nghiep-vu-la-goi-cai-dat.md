# ADR-0002: Nghiệp vụ là gói cài đặt, không sửa mã Core

Trạng thái: đang áp dụng · Ghi lại: 04/12/2026

## Bối cảnh

Mỗi cơ quan, doanh nghiệp có biểu mẫu, quy trình và từ ngữ riêng. Nếu mỗi nghiệp vụ mới phải sửa mã hay sửa tệp cấu hình
trên máy chủ, thì chỉ người phát triển mới thêm được, và mỗi lần thêm lại phải phát hành bản mới.

## Quyết định

- **Gói giao diện** (`.zip`) là dữ liệu khai báo: biểu mẫu (JSON Schema 2020-12), quy trình, luồng tự động, từ ngữ, màu.
  Quản trị viên cài, xem trước thay đổi và gỡ ngay trên giao diện.
- **Mã của bên thứ ba chỉ chạy trong plugin**: trang trong iframe cô lập, hoặc máy chủ riêng gọi API bằng token có phạm vi
  do quản trị viên duyệt.
- Gói và plugin ký được bằng khóa Ed25519 của nhà phát hành, và thu hồi được.

## Lý do

- Người vận hành tự đổi nghiệp vụ, không cần người viết mã.
- Mã lạ không chạy chung tiến trình với Core.

## Cái giá phải trả

- Nghiệp vụ chỉ làm được trong phạm vi mà gói khai báo được. Việc vượt phạm vi đó phải viết plugin.
- Phải giữ tương thích định dạng gói giữa các bản Core. CI của kho Bản mở rộng cài thử vào 9 bản Core, từ `v0.4.0` đến `v0.8.3`.
- Các gói mẫu hiện chưa ký ([#95](https://github.com/Dking2007/DXOS_Desktiny/issues/95)).

## Bằng chứng

- `scripts/thu_doi_goi.sh` (chạy trong `scripts/chay_that.sh` ở mỗi lần đẩy mã): gỡ gói đang dùng, cài gói khác, chạy trọn
  một hồ sơ. 14 container Core giữ nguyên ID, image và thời điểm khởi động.
- Kho [Desktiny_expansion_pack](https://github.com/Dking2007/Desktiny_expansion_pack): các bản mở rộng mẫu và 9 plugin kết nối.
- Tài liệu: [packs.md](../packs.md), [plugins.md](../plugins.md).

## Khi nào xem lại

Khi một nghiệp vụ thật cần thứ mà cả gói lẫn plugin đều không làm được.
