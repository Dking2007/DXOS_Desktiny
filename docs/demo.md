<!--
SPDX-FileCopyrightText: 2026 Desktiny contributors
SPDX-License-Identifier: Apache-2.0
-->

# Kịch bản trình diễn 15 phút

Dùng cho buổi chung kết và cho người muốn tự đi một vòng sản phẩm. Trình diễn **đúng cặp tag nộp** (Core `v1.0.1`,
Pack `v1.3.3`, xem [nop-bai.md](nop-bai.md)), không dùng tính năng chỉ có trên `main`. Dữ liệu là dữ liệu mẫu giả; không
đưa `.env`, tệp mật khẩu demo hay khóa AI lên màn hình chiếu.

Bước nào dùng giả lập hay script thì nói ra khi diễn, đánh dấu *(giả lập)* hoặc *(script)* trong bảng dưới: thiết bị
IT/OT là script gửi số đo MQTT thật; bước kỹ thuật viên đóng sự cố trong `make demo-trace` do script làm (chưa có màn
hình Workspace cho tài khoản kỹ thuật trực của ứng dụng thiết bị); ký số văn bản là mô phỏng.

## Checklist trước giờ diễn

Dựng một project riêng cho buổi diễn, từ thư mục giải nén `dxos-1.0.1`, để đặt lại dữ liệu mà không đụng máy đang chứa dữ
liệu khác: gõ `export COMPOSE_PROJECT_NAME=dxdemo` **trước mọi lệnh** ở mỗi terminal. Không dùng `docker system prune -a --volumes` trên máy có dữ liệu cần giữ.

| # | Kiểm | Lệnh hay cách làm | Đạt khi |
|---|---|---|---|
| 1 | Dịch vụ khỏe, cấu hình đúng | `make doctor` | 0 lỗi; ClamAV `healthy` |
| 2 | Dữ liệu mẫu sạch | Đặt lại *chỉ project demo*: `docker compose -p dxdemo --env-file .env -f infra/compose/compose.yaml --profile workspace --profile ot --profile security --profile office down -v`, rồi dựng lại như mục Chuẩn bị | Trang chủ có đúng dữ liệu mẫu, không còn hồ sơ của lần dượt trước |
| 3 | Tài khoản | Đăng nhập lần lượt `staff`, `manager`, `director`, `technical-admin` (mật khẩu trong tệp credential, không chiếu lên màn hình) | Cả bốn vào được; đã bấm hết phần giới thiệu 6 bước của lần đăng nhập đầu |
| 4 | Gói mở rộng | Quản trị › Gói giao diện: gói *Một cửa cấp xã* đã cài; Plugin: Tính hạn, Sổ văn bản, Ký số đã duyệt quyền | Xem trước gói báo đúng nhà phát hành (hoặc "chưa ký" nếu Pack chưa ký) |
| 5 | Lệnh bốn nguyên lý chạy trước một lượt | `make demo` (ot → lake → lineage → audit), `make demo-clamav`, `make demo-trace` | Mọi dòng có ✓, không dòng ✗ |
| 6 | Phương án dự phòng | Mở sẵn GIF trong `docs/media/`, <https://desktiny.cloud/>, kết quả CI gần nhất | Mở được không cần mạng nội bộ |

## Chuẩn bị (trước giờ trình bày 30 phút)

1. Máy trình diễn: Docker Desktop đang chạy, còn ít nhất 6 GB RAM trống (ONLYOFFICE khoảng 2 GB, ClamAV khoảng 1 GB).
2. Dựng đủ dịch vụ, nạp dữ liệu mẫu:

   ```bash
   export COMPOSE_PROJECT_NAME=dxdemo
   python scripts/bootstrap.py          # sinh .env và mật khẩu demo, chỉ lần đầu
   CLAMAV_HOST=clamav ONLYOFFICE_ENABLED=true docker compose --env-file .env -f infra/compose/compose.yaml \
     --profile workspace --profile ot --profile security --profile office up -d
   python scripts/seed.py --confirm-demo && python scripts/seed_demo.py --confirm-demo
   ```

3. Cài bản mở rộng từ đúng tag nộp, [Pack v1.3.3](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.3.3) (giải nén, `make dist`):
   gói *Một cửa cấp xã* và các plugin của nó (cảnh *Một cửa* diễn trên máy trình diễn: bản trực tuyến chỉ cài gói
   *Văn thư – điều hành*, xem README mục Demo); khai **người được phân công** trong cấu hình Sổ văn bản, Ký số (để
   trống thì không ai cấp số, ký được). Trước khi cài gói, danh sách quy trình còn trống là đúng. Chỉ cài các gói sẽ diễn,
   không gỡ rồi cài lại giữa chừng.
   Sổ văn bản và Ký số là dịch vụ chạy riêng: làm theo README kho Pack, mục *Cùng một máy với Desktiny* (đóng gói với
   `--host <tên-máy>`, khai `PLUGIN_ALLOWED_HOSTS`, `PLUGIN_FRAME_SOURCES` trong `.env` của Desktiny, chép token và khóa ký
   vào `deploy/.env` của Pack), rồi mở thử từng trang plugin.
4. Mở sẵn ba cửa sổ trình duyệt riêng (hồ sơ trình duyệt khác nhau, tránh lẫn phiên đăng nhập): `director`, `manager`,
   `staff`; trình duyệt đặt tiếng Việt để trang đăng nhập và ô ngày hiện tiếng Việt; một cửa sổ terminal chữ to cho phần bốn
   nguyên lý.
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

1. `staff` tạo hồ sơ từ biểu mẫu, tải tệp lên ngay trong hộp thoại, trình. Chỉ ra số hồ sơ, hạn xử lý, người duyệt theo quy trình.
2. `manager` mở mục *Cần phê duyệt* (gói Một cửa đổi tên thành *Chờ ký duyệt*), trả lại có lý do; `staff` thấy lý do ở đầu
   hồ sơ, sửa và trình lại; `manager` duyệt (quy trình *Đăng ký khai sinh* của gói
   còn một bước của `director`). Mở lịch sử hồ sơ:
   ai làm, lúc nào, bản tệp nào được trình.
3. Kho tài liệu: tạo DOCX, mở trình soạn thảo ONLYOFFICE, gõ một câu, đóng; có phiên bản 2.
4. Trình thiết kế quy trình: mở một quy trình mẫu trên canvas, chỉ bước duyệt, bước Kết thúc.

### 6–9: Đổi nghiệp vụ bằng một tệp `.zip`

1. Đặt hai ảnh *Trước/Sau* (`docs/images/goi-truoc-sau.png`) cạnh nhau hoặc đổi gói giao diện ngay ở Quản trị → Gói
   giao diện: tên cơ quan, từ ngữ ("Hồ sơ" thành "Hồ sơ thủ tục"), menu, màu.
2. Mở một hồ sơ: nút *Cấp số văn bản*, *Ký số* do plugin thêm. Cấp số bằng người đã được phân công; thử bằng người
   ngoài danh sách để thấy bị từ chối.
3. Câu chốt: không sửa dòng mã nào của Desktiny; plugin chạy riêng, gọi API có phạm vi quyền, sự kiện có chữ ký.

### 9–13: Bốn nguyên lý (terminal)

Kể thành **một sự cố**: cảm biến báo máy quá nhiệt (`demo-ot`), số đo vào hồ dữ liệu (`demo-lake`), biết nó đi từ đâu
tới đâu (`demo-lineage`), không ai sửa được dấu vết (`demo-audit`), và chỉ số của lãnh đạo truy ngược về số đo nguồn
(`demo-trace`; lệnh này tạo một sự cố mới với thiết bị `may-bom-<giờ>` nên mã trên màn hình khác lượt `demo-ot`). Hết giờ thì bỏ `demo-clamav`, rồi `demo-lineage`.

Mỗi lệnh in từng bước đã kiểm: `demo-ot`, `demo-trace` khoảng 12 giây, các lệnh khác khoảng 3 giây (đo 02/12). Đọc dòng có dấu ✓. Chạy `demo-ot` trước: trên máy mới, số đo
nó tạo ra là dữ liệu để `demo-lake` có cái xuất ra hồ dữ liệu (`make demo` đã chạy đúng thứ tự này).

| Lệnh | Nguyên lý | Chỉ vào |
|---|---|---|
| `make demo-ot` | (ii) Hội tụ IT/OT *(thiết bị giả lập)* | Số đo MQTT ký Ed25519 vượt ngưỡng → bản sao số chuyển `alert` → mở quy trình sự cố; 3 số đo giả mạo bị từ chối |
| `make demo-lake` | (i) Vòng đời dữ liệu | Lịch sử xuất ra Parquet trong bucket `dx-lake`, DuckDB đọc mà không truy vấn PostgreSQL |
| `make demo-lineage` | (iii) Phả hệ, chất lượng | Đồ thị OpenLineage từ thiết bị tới bảng, kiểm `not_null`, `unique` |
| `make demo-audit` | (iv) Zero-Trust | Sửa nhật ký bằng SQL bị chặn; tắt trigger rồi sửa thì kiểm chuỗi phát hiện, đầu chuỗi neo ở hồ dữ liệu không khớp; thử xóa bản neo bị S3 Object Lock chặn |
| `make demo-clamav` | (iv) Quét ở biên | Tệp EICAR bị từ chối, tệp sạch qua |
| `make demo-trace` | (iii) Truy ngược chỉ số *(bước kỹ thuật viên do script)* | Chỉ số "Sự cố vượt ngưỡng đã xử lý" → số đo, bản sao số, tệp Parquet; mở thêm Console › Phả hệ & chất lượng |

GitOps: nói thêm `make reconcile` (theo tag phát hành, tự quay về khi lỗi), không chạy trên máy trình diễn.

### 13–15: Nguồn mở và giới hạn

- Giấy phép Apache-2.0, REUSE đạt cho mọi tệp, Release theo SemVer kèm SBOM, `SHA256SUMS`, chữ ký Sigstore và
  chứng nhận nguồn gốc bản dựng; CI dựng stack thật ở mỗi lần đẩy mã (bốn nguyên lý, luồng hồ sơ, ClamAV, vượt rào,
  tiếp cận WCAG, tự phục hồi, sao lưu → khôi phục).
- Đóng góp ra ngoài: ONLYOFFICE đã merge plugin `vn-document-format` (PR #730).
- Giới hạn nói thẳng: Ký số là mô phỏng, IT/OT dùng thiết bị giả lập, hồ dữ liệu chưa Iceberg, AI cần dịch vụ ngoài hoặc máy chủ AI tự cài và
  mặc định tắt (bản trực tuyến dùng Gemini vì máy chủ không có GPU; phần mềm vẫn hỗ trợ Ollama, vLLM); lỗi còn mở có issue công khai.

## Bản rút gọn 10 phút

Dùng khi ban tổ chức cho ít thời gian hơn. Cùng máy, cùng dữ liệu, cùng phần Chuẩn bị; bỏ ONLYOFFICE, trình thiết kế quy trình và
các plugin chạy riêng (Sổ văn bản, Ký số).

| Phút | Phần | Làm gì | Câu cần nói |
|---|---|---|---|
| 0–1 | Bài toán, ranh giới | Sơ đồ kiến trúc trong README | Core chỉ có API; Workspace là một client; nghiệp vụ nằm trong gói `.zip` |
| 1–5 | Một hồ sơ trọn vòng | Gói *Một cửa cấp xã*: `staff` tạo, đính tệp, trình; `manager` trả lại có lý do; `staff` bổ sung, trình lại; duyệt tới hết; mở lịch sử | Ai làm, lúc nào, bản tệp nào được chốt ở mỗi lần trình |
| 5–7 | Nghiệp vụ thứ hai, cùng Core | `director` cài `nhan-su/goi-nhan-su-1.2.1.zip` (đã đóng sẵn): màu, tên, từ ngữ đổi; `staff` thấy *Đơn nghỉ phép* trong danh sách quy trình | Không sửa mã, không khởi động lại dịch vụ nào; `scripts/thu_doi_goi.sh` kiểm đúng điều này |
| 7–9 | Bằng chứng kỹ thuật | `make demo-ot`, rồi `make demo-audit` | Số đo giả mạo bị từ chối; sửa nhật ký bị phát hiện kể cả khi tính lại cả chuỗi |
| 9–10 | Bản nộp, giới hạn | Trang Release, [nghiem-thu.md](nghiem-thu.md); đọc mục *Giới hạn nói trước* của [nop-bai.md](nop-bai.md) | Đã chạy hai nghiệp vụ cụ thể, không nói là đã triển khai cho mọi cơ quan |

Nếu trễ ở phút 5, bỏ `demo-ot`; không bỏ phần nghiệp vụ thứ hai.

## Câu hỏi hay gặp

| Câu hỏi | Trả lời ngắn, có bằng chứng |
|---|---|
| Core có thật sự headless? | `--profile core` không phục vụ trang nào; Workspace chỉ gọi API Core (`docs/architecture.md`) |
| Plugin có đọc trộm dữ liệu được không? | Mỗi plugin có token với phạm vi quyền do quản trị duyệt; sự kiện ký HMAC; trang plugin chạy trong iframe cô lập (`docs/plugins.md`) |
| Mất dữ liệu thì sao? | `scripts/backup.py`, `restore.py`, diễn tập trọn vòng có số đo (`docs/operations.md`) |
| Dùng thư viện của ai, giấy phép gì? | `THIRD_PARTY.md` sinh từ lockfile, CI kiểm khớp; dịch vụ AGPL/GPL (ONLYOFFICE, ClamAV) chạy riêng |
| Đội làm việc thế nào? | Issue, nhánh, PR có CI; quy ước thành viên khác xem trước khi merge, việc gấp thì tự merge sau khi CI xanh; bảng PR của từng thành viên trong README |

## Dượt

Dượt ít nhất hai lần với đồng hồ, ghi thời gian thật từng phần vào bảng dưới; phần nào quá giờ thì cắt bớt thao tác,
không nói nhanh hơn.

| Lần | Ngày | 0–2 | 2–6 | 6–9 | 9–13 | 13–15 | Tổng | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |
| 2 | | | | | | | | |
