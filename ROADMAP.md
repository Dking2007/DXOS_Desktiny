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
  20 tính năng AI mặc định tắt.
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

**0.8.3**
- Hộp thoại *Tạo hồ sơ* chờ đủ danh sách quy trình; nâng image Nginx và Alpine đã có bản vá bảo mật.

**0.8.4**
- Cổng từ chối token thiếu hoặc sai trước khi tới dịch vụ; CI diễn tập nâng cấp và lùi bản.

**0.8.5**
- Trang của plugin đóng gói tải lại được sau khi cổng kiểm phiên (lỗi của 0.8.4).

**0.8.6**
- Rà soát giao diện: chế độ tối, danh sách hồ sơ dài, kéo thả khi dựng gói, trang plugin giữ nguyên khi quay lại.

**1.0.0**
- API và định dạng gói ổn định trong dãy 1.x; CI báo đỏ khi hợp đồng vỡ mà chưa tăng MAJOR; chính sách ngừng hỗ trợ ở
  [CONTRIBUTING](CONTRIBUTING.md#cam-kết-tương-thích-từ-100).

**1.0.1**
- Công việc mở dạng giấy, Hồ sơ mở dạng tập hồ sơ; đủ tương phản ở hai kiểu xem; test chạy được trên Windows.

**1.0.2**
- Hồ sơ: tab trạng thái và nút *Tạo hồ sơ* trên một hàng; sửa và xem tệp Office ngay từ hồ sơ; Kho tài liệu tải nhiều tệp một lần;
  sửa lỗi *Trao đổi* trên hồ sơ.

**1.1.0**
- Phân quyền người dùng plugin theo vai trò và phòng ban; lùi bản không dừng khi CSDL đã ở migration mới hơn; sơ đồ kiến trúc
  vẽ đủ ba tầng.

**1.2.0**
- AI dựng quy trình nghiệp vụ từ mô tả (đề xuất cả biểu mẫu, sửa bằng lời); tìm quy trình nghiệp vụ; chạy thử quy trình
  bằng biểu mẫu và chọn nhánh từng bước thay cho JSON.

**1.2.1**
- `COPYRIGHT.md`: mọi thành phần theo tầng kiến trúc, ghi rõ chạy ở đâu và để làm gì.

## Đang làm

- Ký các gói `.zip` của kho Expansion Pack ([#95](https://github.com/Dking2007/DXOS_Desktiny/issues/95)).
- Người ngoài nhóm cài thử trên Windows ([#96](https://github.com/Dking2007/DXOS_Desktiny/issues/96)); video có lời dẫn
  ([#97](https://github.com/Dking2007/DXOS_Desktiny/issues/97)).

## Sau 1.0.0: tới mức vận hành thật

Trước 05/12/2026 trang này đặt điều kiện 1.0.0 gồm cả mức sẵn sàng vận hành và xác nhận từ bên ngoài. Nhóm đã thu phạm vi 1.0.0 về **API và định dạng
gói ổn định**; các ô dưới đây chưa có bằng chứng thì vẫn để trống và làm tiếp trong dãy 1.x. Khi chưa xong, Desktiny vẫn là bản thử nghiệm về vận hành.

**Vận hành được**
- [x] Keycloak chạy `start` thay `start-dev`.
- [ ] Cấu hình chạy thật tách khỏi cấu hình dùng thử: HTTPS, ClamAV bật sẵn, không có tài khoản demo.
- [x] Cổng từ chối token thiếu hoặc sai trước khi tới dịch vụ; API vẫn kiểm lại như hiện nay.
- [x] Ghim digest của image trong Compose.
- [ ] Chia mạng nội bộ của Compose theo vai trò.
- [x] Trivy (image tự dựng) và `pip-audit` chặn CI với lỗi CRITICAL/HIGH đã có bản vá; ngoại lệ ghi lý do và hạn.
- [ ] Giám sát và cảnh báo tập trung (tùy chọn khi dựng).
- [x] CI nâng cấp từ bản phát hành trước lên mã mới trên dữ liệu có sẵn, đối chiếu dữ liệu, thử lùi bản.
- [ ] Gói `.zip` của Expansion Pack có chữ ký ([#95](https://github.com/Dking2007/DXOS_Desktiny/issues/95)).

**Mở và đo được**
- [x] Xuất sơ đồ quy trình ra BPMN 2.0 để mở bằng công cụ khác.
- [ ] Nhập quy trình từ BPMN 2.0 cho tập node đang có; phần không hỗ trợ phải báo rõ.
- [ ] Bước duyệt có hạn và nhắc hạn nằm trong workflow của Core, không phụ thuộc Workspace.
- [ ] Phả hệ cho mọi báo cáo, không chỉ chỉ số sự cố.
- [ ] Bộ phát sự kiện ra ngoài cho outbox ([#27](https://github.com/Dking2007/DXOS_Desktiny/issues/27)).
- [ ] Số đo nhiều người dùng đồng thời, có kịch bản chạy lại được và cấu hình máy.

**Người khác xác nhận**
- [x] Đóng băng `/core/v1`, `desktiny-pack/1`, `desktiny-plugin/2`; CI báo đỏ khi hợp đồng đổi theo cách không tương thích; có chính sách ngừng hỗ trợ.
- [ ] Người ngoài nhóm cài từ tệp phát hành trên Windows ([#96](https://github.com/Dking2007/DXOS_Desktiny/issues/96)) và trên Linux, chỉ theo tài liệu.
- [ ] Người ngoài nhóm rà soát bảo mật; không còn lỗi mức cao chưa xử lý.
- [ ] Mọi PR có người khác đọc và ghi điều đã kiểm trước khi gộp.
- [ ] Một đơn vị dùng thử ít nhất bốn tuần; lỗi gặp phải có issue.

## Dự kiến

- OPC UA và CSDL chuỗi thời gian cho IT/OT (MQTT và bản sao số đã có ở Core).
- Bảng Iceberg cho hồ dữ liệu, xóa bản gốc khỏi PostgreSQL theo thời hạn lưu giữ.
- Phả hệ đến từng trường của mọi báo cáo.
- MFA bắt buộc theo vai trò, mTLS giữa dịch vụ, GitOps nhiều máy (Argo CD hoặc Flux).
- Quét lại tệp đã lưu khi ClamAV có chữ ký mới.
- Nhắn tin qua WebSocket; Gantt và lịch tháng cho công việc; node vòng lặp và connector OAuth2 trong luồng tự động.
- Plugin đóng gói có mã máy chủ ([thiết kế](docs/design/Plugin_dong_goi_tu_chay.md)); ô biểu mẫu do plugin vẽ.
- Nút của plugin chỉ hiện trên hồ sơ thuộc phạm vi plugin; hiện nút hiện trên mọi hồ sơ, plugin tự từ chối.
- Trang chủ theo vai trò (người duyệt, người lập, quản trị thấy các khối khác nhau); hiện mỗi gói đặt một thứ tự khối chung.

## Không nằm trong kế hoạch

- **Chữ ký số có giá trị pháp lý.** Plugin Ký số trong bản mở rộng Một cửa là mô phỏng; chữ ký thật cần dịch vụ chứng
  thư số được cấp phép và nằm ngoài phạm vi dự án.
