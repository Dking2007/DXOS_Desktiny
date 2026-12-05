<!--
SPDX-FileCopyrightText: 2026 Desktiny contributors
SPDX-License-Identifier: Apache-2.0
-->

# Chỉ mục nộp bài: Desktiny, OLP PMNM 2026, đề DX-OS Open-Core

Một trang cho ban giám khảo: hai kho, đúng bản nộp, cách kiểm tệp, cách dựng, và biên bản nghiệm thu. Mọi tính năng
trình diễn đều nằm trong hai tag dưới đây; tính năng chỉ có trên `main` sau tag thì không trình diễn.

## Bản nộp

| | Kho | Tag nộp | Tệp phát hành |
|---|---|---|---|
| Core + Workspace (Tầng 1, 2) | <https://github.com/Dking2007/DXOS_Desktiny> | **`v1.0.1`** | `dxos-1.0.1.tar.gz`, `SHA256SUMS`, `SHA256SUMS.sigstore.json`, SBOM CycloneDX và SPDX |
| Expansion Pack (Tầng 3) | <https://github.com/Dking2007/Desktiny_expansion_pack> | **`v1.3.3`** | `desktiny-expansion-pack-1.3.3.tar.gz`, `SHA256SUMS` |

| Release | Commit | SHA-256 của tệp `.tar.gz` |
|---|---|---|
| [Core v1.0.1](https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v1.0.1) | `cc129c880f00eef843fdd316532045ec11d81968` | `3032af54285da8f778baafd18095399da576095a6378cb044f7fa9e14d49ab18` |
| [Pack v1.3.3](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.3.3) | `2f8c67d8ee17c41723d7678dc75358576d180e7a` | `073ba3cec1e4b63be3340a5948062b8544c2563ee7ff6a592f475eecf2660828` |

Trang này nằm trong chính gói nguồn nên bản trong tag không tự ghi được mã băm; bản trên `main` (trang bạn đang đọc) ghi đủ cả hai kho.

Nghiệm thu ([nghiem-thu.md](nghiem-thu.md)): ngày 05/12/2026 trên **tệp phát hành của chính cặp này** và của cặp liền trước v1.0.0 + v1.3.2, ngày 04/12/2026 trên tệp phát hành của v0.8.6 + v1.3.1 và v0.8.5 + v1.3.0, tất cả đạt, gồm cả gỡ gói *Một cửa* rồi cài gói *Nhân sự* mà không đụng tới Core; ngày 30/11/2026 trên
tệp phát hành có chữ ký của cặp trước đó (v0.8.0 + v1.1.2), tất cả đạt. Core 1.0.0 giống mã 0.8.6, chỉ đổi số phiên bản và cam kết API ổn định; 1.0.1 sửa giao diện (kiểu xem mặc định, tương phản) và kho lưu trữ local trên Windows, không đổi API. Pack 1.3.2 sửa lỗi của sáu plugin và quyền tệp trong `.zip`; 1.3.3 sửa chấm lại điểm KPI. Từ 0.8.0 lên 0.8.6 chủ yếu là sửa lỗi và siết bảo mật (cổng kiểm token, Keycloak chế độ production), thêm nút xuất BPMN 2.0 và rà soát giao diện; không bỏ đường dẫn API, không có migration ([CHANGELOG](../CHANGELOG.md)).

Bản Pack nộp là **mã nguồn**; các `.zip` cài vào Desktiny (gói giao diện,
plugin) là sản phẩm của bước `make dist` từ mã nguồn đó, không phải tệp đính kèm Release. Mỗi `.zip` tự mang `LICENSE`,
`NOTICE` và, nếu có phông chữ, `THIRD_PARTY_NOTICES.md` cùng bản SIL OFL 1.1.

## Kiểm tệp tải về

```bash
gh release download v1.0.1 -R Dking2007/DXOS_Desktiny
sha256sum -c SHA256SUMS --ignore-missing                       # dxos-1.0.1.tar.gz: OK
cosign verify-blob --bundle SHA256SUMS.sigstore.json \
  --certificate-identity-regexp '^https://github.com/Dking2007/DXOS_Desktiny/.github/workflows/release.yml@refs/tags/v' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com SHA256SUMS
gh attestation verify dxos-1.0.1.tar.gz --repo Dking2007/DXOS_Desktiny   # nguồn gốc bản dựng (SLSA provenance)

gh release download v1.3.3 -R Dking2007/Desktiny_expansion_pack
sha256sum -c SHA256SUMS --ignore-missing
```

## Dựng và chạy

```bash
tar xzf dxos-1.0.1.tar.gz && cd dxos-1.0.1
make doctor                     # máy, cấu hình; chỉ đọc
make up                         # tự sinh .env, dựng Core + Workspace, nạp dữ liệu mẫu
make up-ot up-secure            # thêm MQTT (IT/OT) và ClamAV
make demo                       # bốn nguyên lý kỹ thuật, mỗi nguyên lý một lệnh
```

Gói mở rộng: giải nén `desktiny-expansion-pack-1.3.3.tar.gz`, `make dist` (tự tạo `.venv`, lần đầu cần mạng; Windows: `build.bat`), rồi cài các
`.zip` trong `dist/` ở Workspace › Gói giao diện và › Plugin (thứ tự trong `dist/HUONG-DAN-CAI.txt`). Hướng dẫn đầy đủ:
[installation.md](installation.md); máy Windows: mục A2 của cùng tài liệu.

Một lệnh chạy lại toàn bộ phần kiểm thật mà CI chạy ở mỗi lần đẩy mã (dựng stack, bốn nguyên lý, luồng hồ sơ qua trình
duyệt, ClamAV, thử vượt rào, khả năng truy cập, tự phục hồi, sao lưu → khôi phục): `scripts/chay_that.sh`.

## Bằng chứng

| Tài liệu | Nội dung |
|---|---|
| [nghiem-thu.md](nghiem-thu.md) | Biên bản nghiệm thu từng cặp phiên bản, ghi rõ chạy trên mã hay trên tệp phát hành; log và ảnh trong `docs/nghiem-thu/` |
| [doi-chieu-de-thi.md](doi-chieu-de-thi.md) | Đối chiếu từng yêu cầu của đề: dịch vụ bắt buộc, 7 cụm, H-P-D-I, 4 nguyên lý, PoF, câu hỏi hội đồng |
| [../SELF_REVIEW.md](../SELF_REVIEW.md) | Tự rà soát theo phiếu chấm PoF |
| [demo.md](demo.md) | Kịch bản trình diễn 15 phút, bản rút gọn 10 phút, checklist trước giờ diễn |
| [operations.md](operations.md) | Vận hành: doctor, nâng cấp và lùi bản, sao lưu và khôi phục có số đo, GitOps |
| [security.md](security.md) | Mô hình bảo mật: SSO, quyền theo tài nguyên, ClamAV, ký số đo thiết bị, ký gói, container khóa quyền |
| [Lượt CI](https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/ci.yml?query=branch%3Amain) | Mỗi lần đẩy mã: unit, tích hợp, Core chạy một mình từ gói nguồn, chạy thật trên stack; kết quả lưu 30 ngày |

## Giới hạn nói trước

- Thiết bị IT/OT là giả lập (MQTT thật, thiết bị là script); ký số văn bản trong plugin Ký số là mô phỏng.
- Hồ dữ liệu là Parquet + DuckDB + manifest, chưa Iceberg hay công cụ truy vấn phân tán.
- GitOps chạy trên một máy (`reconcile.py` + systemd timer), không phải Argo CD/Flux.
- Cách hiểu "đóng gói kèm thư viện" có thể khác nhau: Release Pack là mã nguồn; `.zip` sinh ra từ đó có chép SDK trang và
  phông chữ (bắt buộc vì trang plugin chạy trong iframe cô lập), kèm đủ giấy phép, xem `THIRD_PARTY.md` của kho Pack.
