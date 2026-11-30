<!--
SPDX-FileCopyrightText: 2026 Desktiny contributors
SPDX-License-Identifier: Apache-2.0
-->

# Kịch bản trình diễn 15 phút

Dùng cho buổi chung kết và cho người muốn tự đi một vòng sản phẩm. Mọi lệnh và màn hình dưới đây đã chạy được trên
bản 0.5.0 (29/11/2026). Dữ liệu là dữ liệu mẫu giả; không đưa `.env`, tệp mật khẩu demo hay khóa AI lên màn hình chiếu.

## Chuẩn bị (trước giờ trình bày 30 phút)

1. Máy trình diễn: Docker Desktop đang chạy, còn ít nhất 6 GB RAM trống (ONLYOFFICE khoảng 2 GB, ClamAV khoảng 1 GB).
2. Dựng đủ dịch vụ, nạp dữ liệu mẫu:

   ```bash
   CLAMAV_HOST=clamav ONLYOFFICE_ENABLED=true docker compose --env-file .env -f infra/compose/compose.yaml \
     --profile workspace --profile ot --profile security --profile office up -d
   python scripts/seed.py --confirm-demo && python scripts/seed_demo.py --confirm-demo
   ```

3. Cài bản mở rộng từ [Release mới nhất](https://github.com/Dking2007/Desktiny_expansion_pack/releases/latest):
   gói *Một cửa cấp xã* và các plugin của nó (cảnh *Một cửa* diễn trên máy trình diễn: bản trực tuyến chỉ cài gói
   *Văn thư – điều hành*, xem README mục Demo); khai **người được phân công** trong cấu hình Sổ văn bản, Ký số (để
   trống thì không ai cấp số, ký được).
4. Mở sẵn ba cửa sổ trình duyệt riêng (hồ sơ trình duyệt khác nhau, tránh lẫn phiên đăng nhập): `director`, `manager`,
   `staff`; một cửa sổ terminal chữ to cho phần bốn nguyên lý.
5. Phương án dự phòng khi mạng hoặc máy lỗi: GIF trong `docs/media/`, ảnh trong `docs/images/`, bản chạy trực tuyến
   <https://desktiny.cloud/>.

## Luồng 15 phút

| Phút | Phần | Người trình bày gợi ý |
|---|---|---|
| 0–2 | Bài toán, ba tầng của đề | Dking2007 |
| 2–6 | Văn phòng số H-P-D-I: hồ sơ, duyệt, tài liệu | Raphael-Fug |
| 6–9 | Đổi nghiệp vụ bằng một tệp `.zip` | Mai1174 |
| 9–13 | Bốn nguyên lý kỹ thuật, mỗi nguyên lý một lệnh | Mai1174, Dking2007 |
| 13–15 | Quy trình nguồn mở, giới hạn | Dking2007 |

### 0–2: Bài toán và ba tầng

- Mở README, sơ đồ kiến trúc động: **Tầng 1** Core headless chỉ có API `/core/v1/` (định danh, dữ liệu có cấu trúc và
  phi cấu trúc, workflow, kiểm toán); **Tầng 2** Workspace và Console là client của Core; **Tầng 3** gói giao diện và
  plugin cắm–rút.
- Câu chốt: "Cơ quan đổi sang nghiệp vụ mới bằng cách cài một gói `.zip`, không viết lại hệ thống."

### 2–6: Văn phòng số

1. `staff` tạo hồ sơ từ biểu mẫu, gắn tệp, trình. Chỉ ra số hồ sơ, hạn xử lý, người duyệt theo quy trình.
2. `manager` mở mục *Cần phê duyệt*, trả lại có lý do; `staff` sửa và trình lại; `manager` duyệt. Mở lịch sử hồ sơ:
   ai làm, lúc nào, bản tệp nào được trình.
3. Kho tài liệu: tạo DOCX, mở trình soạn thảo ONLYOFFICE, gõ một câu, đóng; có phiên bản 2.
4. Trình thiết kế quy trình: mở một quy trình mẫu trên canvas, chỉ bước duyệt, bước Kết thúc.

### 6–9: Đổi nghiệp vụ bằng một tệp `.zip`

1. Đặt hai ảnh *Trước/Sau* (`docs/images/goi-truoc-sau.png`) cạnh nhau hoặc đổi gói giao diện ngay ở Quản trị → Giao
   diện: tên cơ quan, từ ngữ ("Hồ sơ" thành "Hồ sơ thủ tục"), menu, màu.
2. Mở một hồ sơ: nút *Cấp số văn bản*, *Ký số* do plugin thêm. Cấp số bằng người đã được phân công; thử bằng người
   ngoài danh sách để thấy bị từ chối.
3. Câu chốt: không sửa dòng mã nào của Desktiny; plugin chạy riêng, gọi API có phạm vi quyền, sự kiện có chữ ký.

### 9–13: Bốn nguyên lý (terminal)

Mỗi lệnh in từng bước đã kiểm, chạy khoảng 30–60 giây. Đọc dòng có dấu ✓. Chạy `demo-ot` trước: trên máy mới, số đo
nó tạo ra là dữ liệu để `demo-lake` có cái xuất ra hồ dữ liệu (`make demo` đã chạy đúng thứ tự này).

| Lệnh | Nguyên lý | Chỉ vào |
|---|---|---|
| `make demo-ot` | (ii) Hội tụ IT/OT | Số đo MQTT vượt ngưỡng → bản sao số chuyển `alert` → mở quy trình sự cố |
| `make demo-lake` | (i) Vòng đời dữ liệu | Lịch sử xuất ra Parquet trong bucket `dx-lake`, DuckDB đọc mà không truy vấn PostgreSQL |
| `make demo-lineage` | (iii) Phả hệ, chất lượng | Đồ thị OpenLineage từ thiết bị tới bảng, kiểm `not_null`, `unique` |
| `make demo-audit` | (iv) Zero-Trust | Sửa nhật ký bằng SQL bị chặn; tắt trigger rồi sửa thì kiểm chuỗi phát hiện, đầu chuỗi neo ở hồ dữ liệu không khớp |
| `make demo-clamav` | (iv) Quét ở biên | Tệp EICAR bị từ chối, tệp sạch qua |

GitOps: nói thêm `make reconcile` (theo tag phát hành, tự quay về khi lỗi), không chạy trên máy trình diễn.

### 13–15: Nguồn mở và giới hạn

- Giấy phép Apache-2.0, REUSE đạt cho mọi tệp, Release theo SemVer kèm SBOM và `SHA256SUMS`, CI ba job.
- Đóng góp ra ngoài: ONLYOFFICE đã merge plugin `vn-document-format` (PR #730).
- Giới hạn nói thẳng: Ký số là mô phỏng, IT/OT dùng thiết bị giả lập, hồ dữ liệu chưa Iceberg, AI cần dịch vụ ngoài và
  mặc định tắt; lỗi còn mở có issue công khai.

## Câu hỏi hay gặp

| Câu hỏi | Trả lời ngắn, có bằng chứng |
|---|---|
| Core có thật sự headless? | `--profile core` không phục vụ trang nào; Workspace chỉ gọi API Core (`docs/architecture.md`) |
| Plugin có đọc trộm dữ liệu được không? | Mỗi plugin có token với phạm vi quyền do quản trị duyệt; sự kiện ký HMAC; trang plugin chạy trong iframe cô lập (`docs/plugins.md`) |
| Mất dữ liệu thì sao? | `scripts/backup.py`, `restore.py`, diễn tập trọn vòng có số đo (`docs/operations.md`) |
| Dùng thư viện của ai, giấy phép gì? | `THIRD_PARTY.md` sinh từ lockfile, CI kiểm khớp; dịch vụ AGPL/GPL (ONLYOFFICE, ClamAV) chạy riêng |
| Đội làm việc thế nào? | Issue, nhánh, PR có review chéo, CI; bảng PR của từng thành viên trong README |

## Dượt

Dượt ít nhất hai lần với đồng hồ, ghi thời gian thật từng phần vào bảng dưới; phần nào quá giờ thì cắt bớt thao tác,
không nói nhanh hơn.

| Lần | Ngày | 0–2 | 2–6 | 6–9 | 9–13 | 13–15 | Tổng | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |
| 2 | | | | | | | | |
