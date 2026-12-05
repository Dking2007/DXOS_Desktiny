# Biên bản nghiệm thu

Mới nhất ở trên. Cặp nộp bài là Core v1.0.1 + Expansion Pack v1.3.3. Lượt cũ giữ nguyên để đối chiếu.

## Lượt 05/12/2026, 04:01 UTC: Core v1.0.1 + Expansion Pack v1.3.3, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v1.0.1/tom-tat.txt)). Tải tệp từ trang Release, `sha256sum -c` đạt (Core 4/4, Pack 1/1), nội dung giải nén trùng
`git archive` của tag (Core 670 tệp, Pack 275 tệp); gói mở rộng đóng từ mã nguồn trong tệp phát hành bằng Python 3.13 (24 tệp `.zip`), stack dựng từ thư mục giải nén
của `dxos-1.0.1.tar.gz`. Cơ sở dữ liệu trống, Windows 11 + Docker Desktop, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96).

| Tệp | Commit | SHA-256 |
|---|---|---|
| `dxos-1.0.1.tar.gz` | `cc129c880f00eef843fdd316532045ec11d81968` | `3032af54285da8f778baafd18095399da576095a6378cb044f7fa9e14d49ab18` |
| `desktiny-expansion-pack-1.3.3.tar.gz` | `2f8c67d8ee17c41723d7678dc75358576d180e7a` | `073ba3cec1e4b63be3340a5948062b8544c2563ee7ff6a592f475eecf2660828` |

Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước, trang của plugin đóng gói tải đủ 15 tệp; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 36 màn hình (sáng, tối,
và dạng giấy, dạng tập hồ sơ) không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau 17 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; gỡ gói *Một cửa*
(hồ sơ cũ vẫn mở được) rồi cài gói *Nhân sự*, 14 container giữ nguyên; `npm run test:e2e` 3/3.

---

## Lượt 05/12/2026, 02:22 UTC: Core v1.0.0 + Expansion Pack v1.3.2, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v1.0.0/tom-tat.txt)). Tải tệp từ trang Release, `sha256sum -c` đạt (Core 4/4, Pack 1/1), nội dung giải nén trùng
`git archive` của tag (Core 669 tệp, Pack 275 tệp); gói mở rộng đóng từ mã nguồn trong tệp phát hành bằng Python 3.13 (24 tệp `.zip`), stack dựng từ thư mục giải nén
của `dxos-1.0.0.tar.gz`. Cơ sở dữ liệu trống, Windows 11 + Docker Desktop, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96).

| Tệp | Commit | SHA-256 |
|---|---|---|
| `dxos-1.0.0.tar.gz` | `88ab82025c0c544cdba98fab8855fbee040c721d` | `0e8f09b23ed29e9c26b74e6c7226cc6439aa8749dd42034746936fbb4dcc1992` |
| `desktiny-expansion-pack-1.3.2.tar.gz` | `8174ad6f993c4a251591ef4a6c8ff438d45c79bc` | `78b782049fa4e747b7302ac741245fc1486533d6f833e20a2f33d4325d898203` |

Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước, trang của plugin đóng gói tải đủ 15 tệp; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 32 màn hình (mười màn hình ở chế độ
tối) không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau 18 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; gỡ gói *Một cửa* (hồ sơ cũ vẫn mở được) rồi cài gói *Nhân sự*, 14 container giữ nguyên;
`npm run test:e2e` 3/3.

---

## Lượt 04/12/2026, 17:48 UTC: Core v0.8.6 + Expansion Pack v1.3.1, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v0.8.6/tom-tat.txt)). Tải tệp từ trang Release, `sha256sum -c` đạt, nội dung giải nén trùng `git archive` của tag; gói mở rộng đóng
từ mã nguồn trong tệp phát hành bằng Python 3.13. Cơ sở dữ liệu trống, cùng máy với các lượt trước, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96).

| Tệp | Commit | SHA-256 |
|---|---|---|
| `dxos-0.8.6.tar.gz` | `81a5ceb293bb4987ef77c59a019579fc19d290af` | `dd0db5e9a4a16afdf1e0ba4844ecd0074691f492115d7ff63505267c113d4d5c` |
| `desktiny-expansion-pack-1.3.1.tar.gz` | `e0abc2d12b96027bb2536653b591a0b9e07551e1` | `ac45c23d5fbbf25b749b2e35a26a8648532ba8281c6e87f78a95aa3d16cd64e2` |

Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước, trang của plugin đóng gói tải đủ 15 tệp; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 32 màn hình (mười màn hình ở chế độ
tối) không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau 23 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; đổi gói cả hai chiều, container giữ nguyên;
`npm run test:e2e` 3/3.

---

## Lượt 04/12/2026, 17:05 UTC: mã Core 0.8.6 + mã Expansion Pack 1.3.1, trước khi gắn tag

**Kết quả: tất cả đạt.** Mã Core ở commit `3a931b6`, mã Pack ở `f499216`; sau lượt này Core chỉ thêm tài liệu. Cơ sở dữ liệu trống, cùng máy với các lượt trước, do thành viên
nhóm chạy (chưa phải người ngoài nhóm, #96). Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước, trang của plugin đóng gói tải đủ 15 tệp; ClamAV 201, 422, 503, 201; vượt rào 18/18
bị chặn; 32 màn hình (mười màn hình ở chế độ tối) không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau 22 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; đổi gói cả
hai chiều, container giữ nguyên; `npm run test:e2e` 3/3.

---

## Lượt 04/12/2026, 16:57 UTC: Core v0.8.5 + Expansion Pack v1.3.0, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v0.8.5/tom-tat.txt)). Tải tệp từ trang Release, `sha256sum -c` đạt, nội dung giải nén trùng `git archive` của tag; gói mở rộng đóng
từ mã nguồn trong tệp phát hành bằng Python 3.13. Cơ sở dữ liệu trống, cùng máy với các lượt trước, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96).

| Tệp | Commit | SHA-256 |
|---|---|---|
| `dxos-0.8.5.tar.gz` | `1329d8c48bbff85deed1c40122afe0e92242a71b` | `f03e4b73f0f6d75b4b106af8de5328fce1c5115981a85a660374c1097eeacb6c` |
| `desktiny-expansion-pack-1.3.0.tar.gz` | `2e1e40d37e139685e9729462a1cd7857db5b3cca` | `0e32f9961abcba337dafbf9f976f3c288e3b6b42ba4b9fc859782d646cbad96d` |

Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước, trang của plugin đóng gói tải đủ 15 tệp; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 22 màn hình không có lỗi truy cập
nghiêm trọng hoặc cao; tự phục hồi sau 23 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; đổi gói cả hai chiều, container giữ nguyên; `npm run test:e2e` 3/3.

---

## Lượt 04/12/2026, 14:56 UTC: mã Core 0.8.5 + mã Expansion Pack 1.3.0, trước khi gắn tag

**Kết quả: tất cả đạt.** Cơ sở dữ liệu trống, `scripts/chay_that.sh` và `scripts/thu_doi_goi.sh` của chính bản này, cùng máy với các lượt trước, do thành viên nhóm chạy
(chưa phải người ngoài nhóm, #96). Bước *Cài và duyệt quyền plugin đóng gói* nay mở cả trang của plugin: 15 tệp đều tải được; trên 0.8.4 các tệp này bị cổng từ chối (401).
Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 22 màn hình không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau
24 giây; sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; đổi gói cả hai chiều, container giữ nguyên; `npm run test:e2e` 3/3.

---

## Lượt 04/12/2026, 13:54 UTC: Core v0.8.4 + Expansion Pack v1.2.0, cả hai từ tệp phát hành

**Kết quả: mọi bước của kịch bản đạt** ([tóm tắt](nghiem-thu/v0.8.4/tom-tat.txt)), **nhưng kịch bản khi đó chưa mở trang của plugin đóng gói.** Vài giờ sau, khi chạy thử các
plugin của Pack 1.3.0 trên stack này, nhóm phát hiện trang của plugin đóng gói không tải được tệp của nó. Đây là lỗi do cổng kiểm phiên mới của 0.8.4; đã sửa ở 0.8.5 và thêm bước kiểm vào kịch bản.

| | |
|---|---|
| Core | tag `v0.8.4`, commit `2e9f9c0f816c5e34f3fdd5b670b1882804c0bbb8`; `dxos-0.8.4.tar.gz` có SHA-256 `82f1e8aa7d5440db3393921690c3a2e2d29c53904a25080e2e8e1ed0f72d0b8d` |
| Expansion Pack | tag `v1.2.0`, commit `16f22fa3fedc70d23fa5492563c245c4914341b9`; tệp có SHA-256 `deb61b0b2d31995de30d52ca13343e86db9ec5d7e00f3734246bcb58fbd669fe` |

Bốn nguyên lý 7/7 lệnh; luồng hồ sơ 14/14 bước; ClamAV 201, 422, 503, 201; vượt rào 18/18 bị chặn; 22 màn hình không có lỗi truy cập nghiêm trọng hoặc cao; tự phục hồi sau 22 giây;
sao lưu rồi khôi phục khớp 13 bảng và 16 tệp; đổi gói cả hai chiều, container giữ nguyên; `npm run test:e2e` 3/3.

---

## Lượt 04/12/2026 (00:30 giờ Việt Nam): Core v0.8.3 + Expansion Pack v1.1.4, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v0.8.3/tom-tat.txt)). Tệp tải từ trang Release, thư mục mới, cơ sở dữ liệu trống, `scripts/chay_that.sh` của chính bản
đó, cùng máy với các lượt trước, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96). Giờ trong tóm tắt là UTC.

| | |
|---|---|
| Core | tag `v0.8.3`, commit `672e73f595de04ee7e701446e303e59266469325`, [Release](https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v0.8.3) |
| Tệp Core | `dxos-0.8.3.tar.gz`, SHA-256 `68aaa0907775835a56050053c1f8959eb0ceb48f8fad57970659f86bd0462a9e`: khớp `SHA256SUMS`; chữ ký Sigstore hợp lệ (`cosign verify-blob`: Verified OK); GitHub có chứng nhận nguồn gốc cho đúng mã băm này; nội dung giống hệt `git archive v0.8.3` |
| Expansion Pack | tag `v1.1.4`, commit `6107d55c19abb2ed67936cc4a36d00e0ab5b5ab3`; tệp có SHA-256 `6bea935719ff9de250ceb81d47af3f2eae64419f593310edbae56827500a3710` |

| Mục | Kết quả |
|---|---|
| Bốn nguyên lý, truy ngược chỉ số, số đo | 7/7 lệnh `demo-*` |
| Luồng hồ sơ qua trình duyệt, cài gói và plugin | 14/14 bước ở màn máy tính; 14/14 ở màn 390 px, 24 trang không tràn ngang |
| ClamAV: sạch, EICAR, dịch vụ quét dừng, bật lại | 201, 422, 503, 201 |
| Thử vượt rào | 15/15 kịch bản bị chặn |
| Khả năng truy cập WCAG 2.1 A/AA | 22 màn hình, 0 lỗi nghiêm trọng hoặc cao |
| Tự phục hồi | Khỏe lại sau 23 giây |
| Sao lưu, khôi phục vào project tạm | 13 bảng (294 dòng) và 16 tệp khớp |
| Đổi gói Một cửa → Nhân sự → Một cửa, mỗi lần một hồ sơ trọn vòng | Đạt cả hai chiều, container giữ nguyên |
| `npm run test:e2e` khi đã cài gói | 3/3 |
| Trivy trên image web vừa dựng (CRITICAL/HIGH đã có bản vá) | 0 |
| `demo-bench` | 1.261 ms và 37 ms; 135 ms và 10 ms |

**Nâng cấp 0.8.0 → 0.8.3 rồi lùi về 0.8.0** ([log](nghiem-thu/v0.8.3/nang-cap.txt)), làm theo [operations.md](operations.md) từ hai tệp phát hành, cùng một project có dữ liệu: sau khi nâng và sau khi lùi,
số dòng của 11 bảng và mã băm nội dung hồ sơ, phiên bản bản ghi, tệp lưu trữ đều khớp; luồng hồ sơ đạt 14/14 ở cả ba chặng. Lượt thử đầu phát hiện vài lần đăng nhập
ngay sau khi nâng bị Keycloak báo lỗi vì PostgreSQL bị tạo lại còn Keycloak giữ kết nối cũ; tài liệu nay thêm bước khởi động lại `identity`.

---

## Lượt 03/12/2026, 15:11 UTC: Core v0.8.2 + Expansion Pack v1.1.4, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v0.8.2/tom-tat.txt)). Cách làm như lượt v0.8.1 ngay dưới: tệp tải từ trang Release, thư mục mới, cơ sở dữ liệu trống,
`scripts/chay_that.sh` và `scripts/thu_doi_goi.sh` của chính bản đó, cùng máy, do thành viên nhóm chạy (chưa phải người ngoài nhóm, #96). 0.8.2 chỉ
khác 0.8.1 ở một lỗi hiển thị thứ tự bước duyệt; kịch bản nay kiểm cả thứ tự đó.

| | |
|---|---|
| Core | tag `v0.8.2`, commit `c270bb3f05a979c3376c3d5971ec81f22a3438f1`, [Release](https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v0.8.2) |
| Tệp Core | `dxos-0.8.2.tar.gz`, SHA-256 `00911acc13dd8bd55cf39948a8dcca7796bfe14dd0241f029574fd7ebd3b8aba`: khớp `SHA256SUMS`; chữ ký Sigstore hợp lệ (`cosign verify-blob`: Verified OK); GitHub có chứng nhận nguồn gốc cho đúng mã băm này; nội dung giống hệt `git archive v0.8.2` |
| Expansion Pack | tag `v1.1.4`, commit `6107d55c19abb2ed67936cc4a36d00e0ab5b5ab3`; tệp có SHA-256 `6bea935719ff9de250ceb81d47af3f2eae64419f593310edbae56827500a3710` |

| Mục | Kết quả |
|---|---|
| Bốn nguyên lý, truy ngược chỉ số, số đo | 7/7 lệnh `demo-*` |
| Luồng hồ sơ qua trình duyệt, cài gói và plugin | 14/14 bước |
| ClamAV: sạch, EICAR, dịch vụ quét dừng, bật lại | 201, 422, 503, 201 |
| Thử vượt rào | 15/15 kịch bản bị chặn |
| Khả năng truy cập WCAG 2.1 A/AA | 22 màn hình, 0 lỗi nghiêm trọng hoặc cao |
| Tự phục hồi | Khỏe lại sau 23 giây |
| Sao lưu, khôi phục vào project tạm | 13 bảng (294 dòng) và 16 tệp khớp |
| Đổi gói Một cửa → Nhân sự → Một cửa, mỗi lần một hồ sơ trọn vòng | 14/14 bước mỗi chiều; 14 container giữ nguyên ID, image, lúc khởi động ([log](nghiem-thu/v0.8.2/doi-goi.txt), [ảnh](nghiem-thu/v0.8.2/goi-nhan-su-duyet-xong.png)) |
| `demo-bench` | Nằm trong khoảng của v0.8.1 bên dưới: 1.227 ms và 37 ms; 119 ms và 10 ms |

---

## Lượt 03/12/2026: Core v0.8.1 + Expansion Pack v1.1.4, cả hai từ tệp phát hành

**Kết quả: tất cả đạt** ([tóm tắt](nghiem-thu/v0.8.1/tom-tat.txt)). Hai tệp tải từ trang Release, kiểm rồi giải nén ra thư mục mới; dựng
trên project Compose riêng với cơ sở dữ liệu trống, chạy `scripts/chay_that.sh` của chính bản đó.

| | |
|---|---|
| Core | tag `v0.8.1`, commit `4a8848b3f25b7e938c95fee09435ab121de9760f`, [Release](https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v0.8.1) |
| Tệp Core | `dxos-0.8.1.tar.gz`, SHA-256 `5effadbc687d0841cd40723252db94cdcb8f6427b6dcdf03af31ba2a1a2e68cc`: khớp `SHA256SUMS`; `SHA256SUMS` có chữ ký Sigstore hợp lệ (`cosign verify-blob`: Verified OK); GitHub lưu chứng nhận nguồn gốc bản dựng cho đúng mã băm này, ghi `release.yml` ở `refs/tags/v0.8.1`; nội dung giải nén giống hệt `git archive v0.8.1` |
| Expansion Pack | tag `v1.1.4`, commit `6107d55c19abb2ed67936cc4a36d00e0ab5b5ab3`, [Release](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.1.4) |
| Tệp Pack | `desktiny-expansion-pack-1.1.4.tar.gz`, SHA-256 `6bea935719ff9de250ceb81d47af3f2eae64419f593310edbae56827500a3710`: khớp `SHA256SUMS` (Release của Pack không ký Sigstore); nội dung giống hệt `git archive v1.1.4`; `scripts/dong_goi.py` ra 19 tệp `.zip` |
| Máy, thời gian | Cùng máy với lượt 30/11; 11:11–11:19 UTC, image nền đã có sẵn; do thành viên nhóm chạy, chưa phải người ngoài nhóm (#96) |

| Mục | Kết quả |
|---|---|
| Bốn nguyên lý, truy ngược chỉ số | 7/7 lệnh `demo-*`; số đo giả mạo bị từ chối, hồ dữ liệu không xóa được |
| Luồng hồ sơ qua trình duyệt, cài gói và plugin từ Pack 1.1.4 | 14/14 bước |
| Kiểm dịch ClamAV: sạch, EICAR, dịch vụ quét dừng, bật lại | 201, 422, 503, 201 |
| Thử vượt rào | 15/15 kịch bản bị chặn |
| Khả năng truy cập WCAG 2.1 A/AA | 22 màn hình, 0 lỗi nghiêm trọng hoặc cao |
| Tự phục hồi | Khỏe lại sau 23 giây |
| Sao lưu, khôi phục vào project tạm | 13 bảng (294 dòng) và 16 tệp khớp |

### Đổi nghiệp vụ trên cùng Core

Ngay trên stack vừa kiểm, `scripts/thu_doi_goi.sh` gỡ gói đang dùng, cài gói khác qua trình duyệt rồi chạy trọn một hồ sơ của gói mới
(tạo, đính tệp, trình, trả lại, trình lại, duyệt hai bước). Chạy hai chiều, đều đạt ([log](nghiem-thu/v0.8.1/doi-goi.txt),
[ảnh hồ sơ của gói Nhân sự](nghiem-thu/v0.8.1/goi-nhan-su-duyet-xong.png)):

| Chiều | Sau khi gỡ | Sau khi cài gói mới |
|---|---|---|
| Một cửa cấp xã → Nhân sự doanh nghiệp | Giao diện mặc định; 0 quy trình của gói cũ; hồ sơ cũ vẫn mở được | 14/14 bước; hồ sơ theo biểu mẫu *Đề xuất gia hạn* |
| Nhân sự doanh nghiệp → Một cửa cấp xã (cài lại gói đã gỡ) | Như trên | 14/14 bước; hồ sơ theo biểu mẫu *Đề nghị chứng thực bản sao* |

Cả 14 container giữ nguyên ID, image và lúc khởi động trong mỗi lần đổi: không sửa, không dựng lại, không khởi động lại Core. Script này
viết sau tag nên nằm trên `main`, không có trong `dxos-0.8.1.tar.gz`; nó chỉ bấm giao diện và đọc API của bản đã phát hành.

### Số đo

`make demo-bench`, 1.000.000 dòng tổng hợp, sáu lượt trên Core v0.8.1, mỗi lượt lấy trung vị 3 lần truy vấn; bảng ghi nhỏ nhất–lớn nhất của
sáu lượt ([log](nghiem-thu/v0.8.1/demo-bench.txt)). Máy: Intel Xeon E5-2620 v3, 16 CPU, 28 GB RAM, có dịch vụ khác cùng chạy.

| Truy vấn | PostgreSQL | DuckDB trên Parquet |
|---|---|---|
| Đếm theo hành động và tháng | 1.227–1.368 ms | 33–41 ms |
| Đếm một hành động trong một năm | 107–142 ms | 8–11 ms |
| Dung lượng | 76,6 MB | 10,4 MB |

Số phụ thuộc máy; khi trích dẫn chỉ nên nói thứ tự độ lớn (truy vấn tổng hợp nhanh hơn khoảng 30 lần). Tự phục hồi: ba lượt trên v0.8.1 đều 23 giây,
tính từ lúc chạy `reconcile.py` tới khi API trả lời.

### Các lượt trước

Ngay trước lượt này, 10:34 UTC, cặp tệp phát hành v0.8.1 + Pack v1.1.3 cũng đạt hết, kể cả đổi gói hai chiều, nhưng ảnh cho thấy khung *Hạn giải quyết* của hồ
sơ đã kết thúc hiện thừa chữ “null”. Pack v1.1.4 sửa lỗi đó ([Pack #35](https://github.com/Dking2007/Desktiny_expansion_pack/pull/35)) nên thay v1.1.3 trong cặp nộp.

Ba lượt trước nữa cũng đạt hết: 02/12 trên `6cddf73`, 03/12 trên mã gộp PR #119 với #120 trước khi gắn tag, và 03/12 09:32 UTC trên tệp Core v0.8.1 với mã Pack `a650bf9`. Những lần dừng giữa chừng và cách xử lý, mỗi lần đều gỡ stack
rồi chạy lại từ đầu:

- 02/12: kịch bản ghi cứng tên `plugin-tinh-han-1.1.1.zip`, còn Pack 1.1.3 đóng ra bản 1.1.2. Nay tìm tệp theo tên gói.
- 03/12: màn sửa hồ sơ đổi ô chọn tệp, kịch bản còn bấm ô cũ. Đã sửa kịch bản.
- 03/12: bước tự phục hồi cần kho Git mà gói nguồn giải nén không có `.git` (lượt 02/12 tạo kho bằng tay nên không thấy). Nay
  `scripts/chay_that.sh` tự tạo kho tạm rồi xóa.

---

## Lượt 30/11/2026: cặp liền trước Core v0.8.0 + Expansion Pack v1.1.2

**Kết quả: tất cả đạt.** Dựng từ hai tệp phát hành tải về, theo hướng dẫn công khai, chạy `scripts/chay_that.sh` của chính
bản phát hành (cùng bộ kiểm CI chạy ở mỗi lần đẩy mã). Bằng chứng: [`nghiem-thu/v0.8.0/`](nghiem-thu/v0.8.0/).

| | |
|---|---|
| Core | tag `v0.8.0`, commit `59f24cd9dcb2136a8aaa8c8e1e0c8e0a144e6c00`, [Release](https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v0.8.0) |
| Tệp Core | `dxos-0.8.0.tar.gz`, SHA-256 `2bdd11bb3c9de96e01cf57b2e8934ea2be9a9f44f0ab7805d4830fda9cdc1802`: khớp `SHA256SUMS`; `SHA256SUMS` có chữ ký Sigstore hợp lệ (`cosign verify-blob`: Verified OK); tệp có chứng nhận nguồn gốc bản dựng (GitHub attestation, in-toto); nội dung giải nén giống hệt `git archive v0.8.0` |
| Expansion Pack | tag `v1.1.2`, commit `f0dacedeb5e23606aba81ca3029706105a5fc4bb`, [Release](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.1.2) |
| Tệp Pack | `desktiny-expansion-pack-1.1.2.tar.gz`, SHA-256 `2aeffe3b133ccb10fd4ce9d9786d5c4e1b00b5e2b01c5c8baffbacf674316841`: khớp `SHA256SUMS`; `pip install -r requirements.txt` rồi `scripts/dong_goi.py` ra 19 tệp `.zip`, mọi tệp kèm `LICENSE`, `NOTICE` |
| Máy | Ubuntu 22.04.5 LTS, Docker Engine 29.8.0, Docker Compose 5.5.1, 16 CPU, 28 GB RAM |
| Thời gian | 30/11/2026, 18:18–18:23 UTC (4 phút 33 giây cho cả lượt, sau khi image đã có sẵn) |
| Người chạy | thành viên nhóm, trên máy phát triển, project Compose riêng `dxnt080`, cổng 8098 (chưa phải người ngoài nhóm, chưa phải máy mới: #96) |

| # | Mục | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Dựng stack (Core, Workspace, MQTT, ClamAV) từ tệp phát hành | **Đạt**: API trả 401 khi chưa đăng nhập, ClamAV khỏe | `tom-tat.txt` |
| 2 | Bốn nguyên lý và truy ngược chỉ số: `demo-ot`, `lake`, `lineage`, `audit`, `clamav`, `trace`, `bench` | **Đạt 7/7**: số đo ký Ed25519 đi qua broker MQTT thật, 3 số đo giả mạo bị từ chối; xóa bản neo nhật ký trong hồ dữ liệu bị Object Lock chặn | `demo-*.txt` |
| 3 | Luồng hồ sơ qua trình duyệt: đăng nhập → cài gói và plugin từ Pack 1.1.2 → hồ sơ có tệp → trả lại → trình lại → duyệt hai bước | **Đạt 14/14 bước** | `luong-ket-qua.json`, ảnh `02`, `08`, `13`, `14` |
| 4 | Kiểm dịch ClamAV: tệp sạch / EICAR / dịch vụ quét dừng / bật lại | **Đạt**: 201 / 422 / 503 / 201 | `kiem-dich.txt` |
| 5 | Thử vượt rào (token giả, thiếu CSRF, tệp chạy được đội lốt PDF, vượt quyền, dồn yêu cầu…) | **Đạt 15/15** kịch bản bị chặn; chỉ cổng gateway mở ra máy chủ; container API chỉ đọc, bỏ capability | `vuot-rao.txt` |
| 6 | Khả năng truy cập WCAG 2.1 A/AA (axe-core) | **Đạt**: 22 màn hình, 0 lỗi mức nghiêm trọng hoặc cao | `tiep-can.json` |
| 7 | Tự phục hồi: dừng `core-api`, xóa container `workspace-api`, chạy `reconcile.py` | **Đạt**: dựng lại và khỏe sau 23 giây | `tu-phuc-hoi.txt` |
| 8 | Sao lưu rồi khôi phục vào project tạm | **Đạt**: sao lưu 7 s, khôi phục 7 s; 13 bảng (397 dòng) và 28 tệp khớp | `khoi-phuc-nguon.txt`, `khoi-phuc-dich.txt` |

Số đo `demo-bench` trong lượt này (1 triệu dòng tổng hợp, trung vị 3 lần): đếm theo hành động và tháng PostgreSQL
1.319 ms, DuckDB trên Parquet 33 ms; đếm một hành động trong một năm 118 ms và 8 ms; Parquet 10,4 MB so với 76,6 MB.

Lệnh đã chạy, trong thư mục mới, ngoài mọi bản clone của nhóm:

```bash
gh release download v0.8.0 -R Dking2007/DXOS_Desktiny   && sha256sum -c SHA256SUMS --ignore-missing
gh release download v1.1.2 -R Dking2007/Desktiny_expansion_pack && sha256sum -c SHA256SUMS
tar xzf dxos-0.8.0.tar.gz && tar xzf desktiny-expansion-pack-1.1.2.tar.gz
(cd desktiny-expansion-pack-1.1.2 && pip install -r requirements.txt && python scripts/dong_goi.py)   # 19 tệp .zip
cd dxos-0.8.0
python scripts/bootstrap.py --base-url http://localhost:8098
# Bước tự phục hồi chạy reconcile.py trên một kho git: khởi tạo git trên đúng nội dung giải nén, origin là kho GitHub
# (git diff HEAD v0.8.0 rỗng, tức nội dung giống hệt tag).
git init && git add -A && git commit -m "dxos-0.8.0.tar.gz" && git remote add origin https://github.com/Dking2007/DXOS_Desktiny.git
BASE_URL=http://localhost:8098 COMPOSE_PROJECT_NAME=dxnt080 PACK_DIR=../desktiny-expansion-pack-1.1.2/dist scripts/chay_that.sh
```

Lần chạy đầu dừng ở bước tự phục hồi vì thư mục giải nén chưa có remote `origin` (`git fetch origin` lỗi), không phải
lỗi của phần mềm; sau khi thêm `origin` như trên, chạy lại cả lượt từ đầu và đạt toàn bộ. Chưa làm trong lượt này: cài
trên máy sạch do người ngoài nhóm (#96), chạy trên Windows.

---

## Lượt 29/11/2026: cặp cũ Core v0.6.0 + Expansion Pack v1.1.0

Mục đích: người ngoài nhóm làm lại được từ hai tệp phát hành và thấy cùng kết quả. Mỗi mục ghi lệnh đã chạy, kết quả thật
và tệp bằng chứng đi kèm trong [`docs/nghiem-thu/`](nghiem-thu/). Ca nào chưa chạy được thì ghi "bỏ qua" kèm lý do, không
suy ra là đạt.

| Mục | Kết quả |
|---|---|
| 1. Dựng từ tệp phát hành, kiểm SHA256SUMS, theo hướng dẫn công khai | **Đạt** trên Ubuntu 22.04. Windows: **chưa chạy** |
| 2. Luồng qua trình duyệt: đăng nhập → cài Pack → hồ sơ có tệp → trả lại → trình lại → duyệt | **Đạt 14/14 bước** |
| 3. Kiểm dịch ClamAV: tệp sạch / tệp thử / dịch vụ quét dừng | **Đạt 3/3 ca**, thêm 1 ca bật lại |
| 4. Tự phục hồi | **Đạt** |
| 5. Truy ngược một chỉ số báo cáo về dữ liệu nguồn | Tính năng mới, có sau v0.6.0: **đạt** trên mã nhánh `nghiem-thu/v0.6.0`, chưa nằm trong bản phát hành |

## 1. Dựng từ tệp phát hành

| | |
|---|---|
| Core | tag `v0.6.0`, commit `024a2ff067f9d57504744e6c537dd93bfb7426a8`, tệp `dxos-0.6.0.tar.gz` |
| SHA-256 Core | `b2f6492791ce05e200da0a5afdd6d818f93b376c97b40c4649c366c4a9536771`, khớp `SHA256SUMS` |
| Expansion Pack | tag `v1.1.0`, commit `ae8b64c5af37fdf6326bb11f971041f19451ced7` ([kho](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.1.0)) |
| SHA-256 Pack | `desktiny-expansion-pack-1.1.0.tar.gz` `67f13cd4…0ed0`, `desktiny-expansion-pack-goi-cai-1.1.0.tar.gz` `70d7de45…90c3`, cả hai khớp `SHA256SUMS` |
| Máy | Ubuntu 22.04.5 LTS, Docker Engine 29.8.0, Docker Compose 5.5.1, 16 CPU, 28 GB RAM |
| Ngày chạy | 29/11/2026, 17:02–17:21 UTC |
| Người chạy | thành viên nhóm, trên máy phát triển của nhóm (chưa phải người ngoài nhóm, chưa phải máy mới) |

Lệnh đã chạy, theo [installation.md](installation.md) mục A3, trong thư mục giải nén `dxos-0.6.0`:

```bash
sha256sum -c SHA256SUMS --ignore-missing          # dxos-0.6.0.tar.gz: OK
tar xzf dxos-0.6.0.tar.gz && cd dxos-0.6.0
python scripts/bootstrap.py --base-url http://localhost:8095
export COMPOSE_PROJECT_NAME=dxnghiemthu
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo
python scripts/seed_demo.py --confirm-demo
```

| Mốc | Giờ (UTC) | Từ lúc bắt đầu |
|---|---|---|
| Chạy `bootstrap.py` | 17:02:11 | 0:00 |
| `up --build -d` xong, 11 container chạy, gateway trả 200 | 17:06:05 | 3 phút 54 giây (build 3 phút 47 giây) |
| Nạp xong dữ liệu demo, đăng nhập được | 17:07:37 | 5 phút 26 giây |

Khác với hướng dẫn, ghi lại để người chạy sau biết:

- **Cổng 8095 thay 8080**: máy đã có một stack khác chiếm 8080; dùng `--base-url` đúng như mục "Xử lý sự cố" của hướng dẫn.
- **`COMPOSE_PROJECT_NAME=dxnghiemthu`**: `compose.yaml` đặt sẵn `name: dx-workspace`. Trên máy đã từng chạy Desktiny, lệnh
  trong hướng dẫn sẽ dùng lại volume `dx-workspace_*` cũ, tức không còn là cài sạch. Đặt tên project riêng thì mọi
  volume đều mới. Trên máy sạch thật thì không cần.
- **Bộ đệm image Docker không trống**: máy đã từng build Desktiny, nên 3 phút 47 giây build ngắn hơn trên máy mới tinh
  (phải tải image nền và gói npm, PyPI).
- **Python**: `bootstrap.py` chạy bằng Python 3.13 (trong container `python:3.13`); `seed.py` và `seed_demo.py` cần gọi
  `docker compose` nên chạy bằng Python 3.10 của máy và vẫn chạy được.

**Chưa chạy: Windows + Docker Desktop.** Nếu trình diễn trên Windows, một thành viên khác cần chạy lại mục 1 đến 4 trên
máy đó theo phần [Cách chạy lại](#cách-chạy-lại) và ghi vào bảng ở cuối trang.

## 2. Luồng nghiệp vụ qua trình duyệt

Kịch bản [`tests/acceptance/nghiem-thu.mjs`](../tests/acceptance/nghiem-thu.mjs) (Playwright, Chromium, 1440 px) bấm trên
giao diện như người dùng, rồi đối chiếu bằng API. Lượt chạy 17:13:21–17:14:01 UTC, 40 giây. Kết quả máy đọc được:
[`luong-ket-qua.json`](nghiem-thu/luong-ket-qua.json).

| # | Bước | Tài khoản | Kết quả |
|---|---|---|---|
| 1 | Đăng nhập qua Keycloak | `staff` | Đạt |
| 2 | Cài gói giao diện `mot-cua-xa/goi-mot-cua-xa-1.2.1.zip` từ tệp phát hành Pack | `director` | Đạt: giao diện "Một cửa cấp xã" đang dùng ([ảnh](nghiem-thu/02-cai-goi.png)) |
| 3 | Cài và duyệt quyền plugin đóng gói `plugin-tinh-han-1.1.1.zip` | `director` | Đạt: `enabled` |
| 4 | Tải tệp 1 lên Kho tài liệu | `staff` | Đạt |
| 5 | Tạo hồ sơ nháp theo quy trình của gói | `staff` | Đạt |
| 6 | Đính tệp 1, lưu | `staff` | Đạt: 1 tệp |
| 7 | Chuyển duyệt (lần 1) | `staff` | Đạt: `processing` |
| 8 | Trả lại kèm lý do | `manager` | Đạt: `needs_revision` ([ảnh](nghiem-thu/08-tra-lai.png)) |
| 9–10 | Tải tệp 2, sửa hồ sơ đính thêm tệp 2 | `staff` | Đạt: 2 tệp |
| 11 | Trình lại (lần 2) | `staff` | Đạt |
| 12 | Duyệt bước 1 | `manager` | Đạt: `processing` |
| 13 | Duyệt bước 2 | `director` | Đạt: `approved` ([ảnh](nghiem-thu/13-duyet-xong.png)) |
| 14 | Đối chiếu trạng thái cuối, tệp đã chốt, quyết định và lịch sử | `staff` | Đạt |

Đối chiếu ở bước 14 (từ `GET /workspace/v1/cases/{id}`):

- Trạng thái cuối `approved`; 2 lần trình.
- Lần trình 1 chốt 1 tệp, lần trình 2 chốt 2 tệp (`files_snapshot`). Tệp 1 có cùng SHA-256
  `5f981fb1…` ở cả hai lần, nghĩa là bản đã chốt không bị thay.
- Quyết định theo thời gian: `return → approve → approve`.
- Lịch sử: `case.created → case.updated → case.submitted → case.decision → case.updated → case.submitted → case.decision →
  case.decision`, khớp thứ tự thao tác ([ảnh tab Lịch sử](nghiem-thu/14-lich-su.png)).

Bỏ qua trong lượt này: các plugin **kết nối** của Pack (Ký số, Sổ văn bản, Tiếp nhận…). Chúng cần máy chủ plugin riêng, và
trên Linux đang vướng địa chỉ `host.docker.internal` (issue #18, #19 của kho Pack). Đã kiểm riêng trên stack thử nghiệm
ngày 29/11, không nằm trong lượt này.

Phát hiện khi xem ảnh, đã sửa trên nhánh này (sau v0.6.0):

- Thanh "Tiến trình xử lý" ghi "Đang chờ quyết định" cho một bước đã bị hủy (`cancelled`: người khác cùng bước đã ký).
  Nay ghi "Đã hủy, không cần duyệt" và làm mờ bước đó.

Phát hiện chưa sửa, chuyển cho kho Pack: khung "Hạn giải quyết" của plugin Tính hạn hiện chữ `null` khi hồ sơ đã kết
thúc (ảnh tab Lịch sử, cột phải).

## 3. Kiểm dịch ClamAV

Cùng stack, bật theo [installation.md](installation.md) mục A5b (`CLAMAV_HOST=clamav`, thêm `--profile security`). ClamAV
1.4.7 khỏe sau 54 giây. Kịch bản [`tests/acceptance/kiem-dich.mjs`](../tests/acceptance/kiem-dich.mjs) đăng nhập `staff` và
tải tệp lên qua đúng API mà nút "Tải lên" gọi. Log đầy đủ: [`kiem-dich.txt`](nghiem-thu/kiem-dich.txt).

| Ca | HTTP | Mã lỗi | Có trong Kho tài liệu |
|---|---|---|---|
| Tệp sạch | 201 | — | Có |
| Tệp thử EICAR | 422 | `malware_detected` | Không |
| ClamAV bị dừng (`docker compose stop clamav`) | 503 | `scan_unavailable` | Không: tệp chưa quét thì không được nhận |
| Bật lại ClamAV, tệp sạch | 201 | — | Có (khỏe lại sau 26 giây) |

`make demo-clamav` trên cùng stack: EICAR bị từ chối, tệp sạch qua.

## 4. Tự phục hồi

Bản Git `git clone --branch v0.6.0` giống hệt nội dung `dxos-0.6.0.tar.gz`: so `diff -r`, **0 tệp khác nhau**.
`scripts/reconcile.py` chạy trong bản clone này, điều khiển chính stack nghiệm thu. Sự cố gây ra là dừng `core-api` và
xóa hẳn container `workspace-api`. Log: [`tu-phuc-hoi.txt`](nghiem-thu/tu-phuc-hoi.txt).

Đo bằng lời gọi đi tới tận dịch vụ: `401` nghĩa là dịch vụ chạy, chưa đăng nhập; `502` nghĩa là gateway không tới được
dịch vụ.

| Thời điểm | `core-api` | `workspace-api` |
|---|---|---|
| Trước sự cố | 401 | 401 |
| Sau khi dừng / xóa | 502 | 502 |
| `reconcile.py --ref 'tag:v*' --once`, 17 giây sau | 401 | 401 |

Dữ liệu còn nguyên sau phục hồi: hồ sơ của mục 2 vẫn `approved`, đăng nhập và tải tệp (qua ClamAV) vẫn chạy.

Phát hiện, đã sửa trên nhánh này: khi máy đã chạy đúng tag, `reconcile.py` của v0.6.0 dựng lại container nhưng **không
chờ, không kiểm và không in gì**; nó cũng chỉ xét các container còn tồn tại, nên không thấy container đã bị xóa. Bản sửa
so danh sách dịch vụ trong cấu hình với container thật, gọi tên từng dịch vụ thiếu hoặc dừng, chờ đến khi khỏe rồi báo
kết quả (mã thoát 1 nếu không khỏe lại). Chạy lại cùng sự cố với bản sửa:

```
Đang chạy đúng v0.6.0 (024a2ff0); dựng lại: workspace-api (thiếu), core-api (exited).
Đã tự phục hồi, mọi container khỏe.
mã thoát 0 sau 23 s
```

Ghi chú cho giám sát: gateway cố ý không mở đường kiểm sức khỏe của dịch vụ ra ngoài (`infra/gateway/nginx.conf`). Gọi
`/core/health` hay `/workspace/health` qua gateway chỉ nhận trang giao diện web (200), kể cả khi dịch vụ đã dừng. Muốn biết
dịch vụ còn sống thì dùng healthcheck của container (`docker compose ps`) hoặc gọi một API như trên.

## 5. Truy ngược một chỉ số về dữ liệu nguồn

Chỉ số: **Sự cố vượt ngưỡng đã xử lý**, tức số lượt quy trình sự cố do số đo vượt ngưỡng mở ra trong kỳ và đã kết thúc
thành công.

- Trên giao diện: Core Admin (`/console/`, tài khoản `technical-admin`) › **Phả hệ & chất lượng**. Bấm vào con số, chọn
  một sự cố.
- Bằng lệnh: `make up-ot`, rồi `make demo-trace`.
- Qua API: `GET /core/v1/lineage/incidents?days=90`.

Với mỗi sự cố, trang cho thấy chuỗi ([ảnh](nghiem-thu/truy-nguoc-chi-so.png)):

1. **Thiết bị và số đo**: mã thiết bị, giá trị so với ngưỡng, giờ đo. Số đo đến bằng đường nào được suy từ người ghi
   phiên bản: qua broker MQTT (có topic), qua API HTTP của dịch vụ, hay giả lập gọi thẳng. Bản giả lập không bao giờ
   được ghi là MQTT.
2. **Bản sao số**: bản ghi và đúng phiên bản vượt ngưỡng.
3. **Quy trình sự cố**: lượt chạy, trạng thái, giờ mở và giờ đóng.
4. **Hồ dữ liệu**: tệp Parquet chứa lượt chạy và tệp chứa phiên bản bản sao số. Tệp được **đọc lại bằng DuckDB** để xác
   nhận có đúng dòng đó, và SHA-256 được so với giá trị ghi lúc xuất.
5. **Kiểm chất lượng của lượt xuất đó**: số dòng, số ô trống ở cột khóa, số id trùng, các phép kiểm `not_null(id)`,
   `unique(id)`.

Kết quả chạy `make demo-trace` với broker MQTT thật (Mosquitto 2.0.23, profile `ot`), trên stack dựng từ nhánh này:

```
✓ gửi qua MQTT mqtt:1883, topic desktiny/devices/may-bom-3629/readings
✓ vượt ngưỡng ['temperature'] → mở quy trình sự cố, lượt chạy 0e328345… trạng thái waiting
✓ kỹ thuật trực xử lý xong sự cố 0e328345… → succeeded
✓ xuất hồ dữ liệu: 3 tệp mới
✓ chỉ số “Sự cố vượt ngưỡng đã xử lý” = 2 (đang mở 2); truy được nguồn 2/2, có trong hồ dữ liệu 2/2
    ← số đo {'temperature': 62.0, 'vibration': 2.0} … qua broker MQTT, topic desktiny/devices/may-bom-3629/readings
    ← bản sao số 1d057199… phiên bản 5
    → lượt chạy trong s3://dx-lake/workflow_runs/month=2026-11/part-667979e4-….parquet
✓ đọc lại bằng DuckDB: có dòng này; SHA-256 khớp; lượt xuất 1 dòng, thiếu 0 ô khóa, trùng 0 id
    → phiên bản bản sao số trong s3://dx-lake/record_versions/month=2026-11/part-667979e4-….parquet
✓ đọc lại bằng DuckDB: có dòng này; SHA-256 khớp; lượt xuất 6 dòng, thiếu 0 ô khóa, trùng 0 id
```

Thiết bị là giả lập (`python -m dx_core.ot simulate`), nhưng số đo đi qua broker thật, rồi qua cầu MQTT vào bản sao số,
giống đường của một thiết bị thật. Bước "kỹ thuật trực xử lý xong" trong `demo-trace` được ghi thẳng, bằng đúng thay đổi mà
`POST /core/v1/human-tasks/{id}/complete` tạo ra, vì bản demo không có phiên đăng nhập của kỹ thuật viên.

Test: `test_an_incident_figure_traces_back_to_the_reading_and_the_lake_file`. Test này kiểm chuỗi từ số đo đến tệp,
trường hợp sự cố chưa được xuất thì ghi là chưa xuất chứ không đoán, tệp bị sửa sau khi xuất thì SHA-256 báo lệch, và
người không có quyền quản trị kỹ thuật bị chặn (403).

## Cách chạy lại

Một lệnh làm lại mục 2–5 trên một stack dựng từ mã đang có: `scripts/chay_that.sh` (ghi kết quả vào
`test-results/chay-that/`). CI chạy đúng lệnh này ở mỗi lần đẩy mã (job "Chạy thật trên stack Compose"; kết quả tải về ở mục
Artifacts của lượt chạy). Muốn kiểm từng bước trên stack dựng từ tệp phát hành thì làm như dưới đây.

Cần Docker (Linux) hoặc Docker Desktop với WSL 2 (Windows), Python 3.13, Node.js 22. Hai kịch bản trong `tests/acceptance`
chỉ dùng trình duyệt và API, nên lấy từ kho (`git clone`, rồi `npm ci` ở thư mục gốc) và chạy nhắm vào stack dựng từ tệp
phát hành.

```bash
# 1. Tải, kiểm SHA, dựng (Linux; Windows dùng PowerShell: $env:COMPOSE_PROJECT_NAME="dxnghiemthu", py -3.13 thay python)
gh release download v0.6.0 -R Dking2007/DXOS_Desktiny -p 'dxos-0.6.0.tar.gz' -p SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
gh release download v1.1.0 -R Dking2007/Desktiny_expansion_pack
sha256sum -c SHA256SUMS
tar xzf dxos-0.6.0.tar.gz && tar xzf desktiny-expansion-pack-goi-cai-1.1.0.tar.gz   # gói cài nằm ở dist/
cd dxos-0.6.0
python scripts/bootstrap.py --base-url http://localhost:8080
export COMPOSE_PROJECT_NAME=dxnghiemthu
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d
python scripts/seed.py --confirm-demo && python scripts/seed_demo.py --confirm-demo

# 2. Luồng qua trình duyệt (từ thư mục kho đã npm ci; npx playwright install chromium nếu chưa có)
BASE_URL=http://localhost:8080 CREDS=<dxos-0.6.0>/infra/identity/generated/demo-credentials.txt \
PACK_DIR=<thư mục dist của gói cài> OUT=ket-qua node tests/acceptance/nghiem-thu.mjs

# 3. ClamAV: đặt CLAMAV_HOST=clamav trong .env, thêm --profile security, chờ clamav healthy, rồi
for CASE in sach eicar; do CASE=$CASE BASE_URL=… CREDS=… node tests/acceptance/kiem-dich.mjs; done
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace --profile security stop clamav
CASE=dung BASE_URL=… CREDS=… node tests/acceptance/kiem-dich.mjs

# 4. Tự phục hồi (cần bản git clone đúng tag, chép .env và infra/identity/generated sang)
docker stop dxnghiemthu-core-api-1; docker rm -f dxnghiemthu-workspace-api-1
python scripts/reconcile.py --ref 'tag:v*' --once --profile workspace --profile security
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/workspace/v1/me    # 401 là đã sống lại
```

`ket-qua/ket-qua.json` ghi từng bước, đạt hay lỗi, thời gian và ảnh chụp. Mật khẩu chỉ đọc từ tệp credential, không in ra.

## Các lượt đã chạy

| Ngày | Người chạy | Hệ điều hành | Mục 1 | Mục 2 | Mục 3 | Mục 4 | Ghi chú |
|---|---|---|---|---|---|---|---|
| 29/11/2026 | thành viên nhóm | Ubuntu 22.04, Docker 29.8 | Đạt | 14/14 | 3/3 | Đạt | Máy phát triển, cổng 8095, project `dxnghiemthu` |
| | | Windows + Docker Desktop | | | | | Chưa chạy |
