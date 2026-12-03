<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny contributors
-->

# Lộ trình

Chỉ ghi việc có thật trong kho hoặc trong bug tracker. Thứ tự trong mỗi mục không phải cam kết ngày. Theo dõi chi tiết:
[Milestones](https://github.com/Dking2007/DXOS_Desktiny/milestones), [CHANGELOG](CHANGELOG.md).

## Đã xong

**Đến 0.4.0**
- Core headless `/core/v1/`: principal/ACL, schema/record có phiên bản, tệp có phiên bản kèm SHA-256, workflow,
  nhật ký kiểm toán nối chuỗi băm.
- Workspace: giao việc, hồ sơ và phê duyệt, quy trình vẽ trên canvas, kho tài liệu, nhắn tin, bảng tin, báo cáo,
  19 tính năng AI mặc định tắt.
- Gói giao diện `desktiny-pack/1`, plugin kết nối `desktiny-plugin/1` (0.3.0), plugin đóng gói `desktiny-plugin/2` (0.4.0).

**0.5.0 – 0.5.1**
- Quét mã độc tệp tải lên bằng ClamAV (tùy chọn, profile `security`).
- Cảnh báo và che dữ liệu cá nhân trong tệp (`dx-piivn`).
- Sao lưu, khôi phục kèm manifest SHA-256 (`scripts/backup.py`, `scripts/restore.py`).
- TOTP bắt buộc cho tài khoản demo `lanh-dao-mfa`.
- `scripts/seed_demo.py` nạp nội dung minh họa.
- Workflow phát hành kiểm số phiên bản theo SemVer và đính kèm SBOM CycloneDX.
- Nâng cấp trải nghiệm: Cài đặt cá nhân, canvas có sao chép/dán và hoàn tác, sơ đồ cơ cấu tổ chức, bộ chọn người.
- Bốn nguyên lý của đề trong Core: hồ dữ liệu Parquet, MQTT và bản sao số, phả hệ OpenLineage, `reconcile.py`.
- Hồ sơ không còn kẹt khi nhánh quy trình hết bước mà không có bước *Kết thúc*; xóa biểu mẫu trên giao diện.

**0.6.0 – 0.7.0**
- Nâng bản vá PostgreSQL, Valkey, Mosquitto, ClamAV, Keycloak; biên bản nghiệm thu từ tệp phát hành.
- Trang *Phả hệ & chất lượng* trong Console, truy ngược một chỉ số về từng số đo.

**0.8.0**
- Số đo ký Ed25519 tại thiết bị, hồ dữ liệu khóa ghi một lần (S3 Object Lock), chữ ký nhà phát hành trên gói `.zip`.
- CI dựng stack thật: bốn nguyên lý, luồng hồ sơ, thử vượt rào, khả năng truy cập, tự phục hồi, sao lưu và khôi phục.
- Release ký bằng Sigstore, có chứng nhận nguồn gốc bản dựng.

**0.8.1**
- Sửa lỗi tìm ra khi dùng thử trọn vòng: biểu mẫu của gói đã gỡ, lý do trả lại, đính kèm khi tạo hồ sơ, CSV đọc được.

**0.8.2**
- Bước duyệt của hồ sơ trình lại hiện đúng thứ tự.

## Đang làm

- Ký các gói `.zip` của kho Expansion Pack ([#95](https://github.com/Dking2007/DXOS_Desktiny/issues/95)).
- Người ngoài nhóm cài thử trên Windows ([#96](https://github.com/Dking2007/DXOS_Desktiny/issues/96)); video có lời dẫn
  ([#97](https://github.com/Dking2007/DXOS_Desktiny/issues/97)).

## Dự kiến

- OPC UA và CSDL chuỗi thời gian cho IT/OT (MQTT và bản sao số đã có ở Core).
- Bảng Iceberg cho hồ dữ liệu, xóa bản gốc khỏi PostgreSQL theo thời hạn lưu giữ.
- Phả hệ đến từng trường của mọi báo cáo.
- MFA bắt buộc theo vai trò, mTLS giữa dịch vụ, GitOps nhiều máy (Argo CD hoặc Flux).
- Quét lại tệp đã lưu khi ClamAV có chữ ký mới.
- Nhắn tin qua WebSocket; Gantt và lịch tháng cho công việc; node vòng lặp và connector OAuth2 trong luồng tự động.
- Plugin đóng gói có mã máy chủ ([thiết kế](docs/design/Plugin_dong_goi_tu_chay.md)); ô biểu mẫu do plugin vẽ.
- Nút của plugin chỉ hiện trên hồ sơ thuộc phạm vi plugin; hiện nút hiện trên mọi hồ sơ, plugin tự từ chối.

## Không nằm trong kế hoạch

- **Chữ ký số có giá trị pháp lý.** Plugin Ký số trong bản mở rộng Một cửa là mô phỏng; chữ ký thật cần dịch vụ chứng
  thư số được cấp phép và nằm ngoài phạm vi dự án.
