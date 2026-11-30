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
| Core + Workspace (Tầng 1, 2) | <https://github.com/Dking2007/DXOS_Desktiny> | **`v0.8.0`** | `dxos-0.8.0.tar.gz`, `SHA256SUMS`, `SHA256SUMS.sigstore.json`, SBOM CycloneDX và SPDX |
| Expansion Pack (Tầng 3) | <https://github.com/Dking2007/Desktiny_expansion_pack> | **`v1.1.2`** | `desktiny-expansion-pack-1.1.2.tar.gz`, `SHA256SUMS` |

| | Commit | SHA-256 tệp chính |
|---|---|---|
| Core `v0.8.0` | `59f24cd9dcb2136a8aaa8c8e1e0c8e0a144e6c00` | `dxos-0.8.0.tar.gz` `2bdd11bb3c9de96e01cf57b2e8934ea2be9a9f44f0ab7805d4830fda9cdc1802` |
| Pack `v1.1.2` | `f0dacedeb5e23606aba81ca3029706105a5fc4bb` | `desktiny-expansion-pack-1.1.2.tar.gz` `2aeffe3b133ccb10fd4ce9d9786d5c4e1b00b5e2b01c5c8baffbacf674316841` |

Nghiệm thu trên đúng cặp này ngày 30/11/2026: tất cả đạt ([nghiem-thu.md](nghiem-thu.md)). Bản Pack nộp là **mã nguồn**; các `.zip` cài vào Desktiny (gói giao diện,
plugin) là sản phẩm của bước `make dist` từ mã nguồn đó, không phải tệp đính kèm Release. Mỗi `.zip` tự mang `LICENSE`,
`NOTICE` và, nếu có phông chữ, `THIRD_PARTY_NOTICES.md` cùng bản SIL OFL 1.1.

## Kiểm tệp tải về

```bash
gh release download v0.8.0 -R Dking2007/DXOS_Desktiny
sha256sum -c SHA256SUMS --ignore-missing                       # dxos-0.8.0.tar.gz: OK
cosign verify-blob --bundle SHA256SUMS.sigstore.json \
  --certificate-identity-regexp '^https://github.com/Dking2007/DXOS_Desktiny/.github/workflows/release.yml@refs/tags/v' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com SHA256SUMS
gh attestation verify dxos-0.8.0.tar.gz --repo Dking2007/DXOS_Desktiny   # nguồn gốc bản dựng (SLSA provenance)

gh release download v1.1.2 -R Dking2007/Desktiny_expansion_pack
sha256sum -c SHA256SUMS --ignore-missing
```

## Dựng và chạy

```bash
tar xzf dxos-0.8.0.tar.gz && cd dxos-0.8.0
make doctor                     # máy, cấu hình; chỉ đọc
make up                         # tự sinh .env, dựng Core + Workspace, nạp dữ liệu mẫu
make up-ot up-secure            # thêm MQTT (IT/OT) và ClamAV
make demo                       # bốn nguyên lý kỹ thuật, mỗi nguyên lý một lệnh
```

Gói mở rộng: giải nén `desktiny-expansion-pack-1.1.2.tar.gz`, `pip install -r requirements.txt`, `make dist`, rồi cài các
`.zip` trong `dist/` ở Workspace › Gói giao diện và › Plugin (thứ tự trong `dist/HUONG-DAN-CAI.txt`). Hướng dẫn đầy đủ:
[installation.md](installation.md); máy Windows: mục A2 của cùng tài liệu.

Một lệnh chạy lại toàn bộ phần kiểm thật mà CI chạy ở mỗi lần đẩy mã (dựng stack, bốn nguyên lý, luồng hồ sơ qua trình
duyệt, ClamAV, thử vượt rào, khả năng truy cập, tự phục hồi, sao lưu → khôi phục): `scripts/chay_that.sh`.

## Bằng chứng

| Tài liệu | Nội dung |
|---|---|
| [nghiem-thu.md](nghiem-thu.md) | Biên bản nghiệm thu trên cặp tag, từ tệp phát hành, kèm log và ảnh trong `docs/nghiem-thu/` |
| [doi-chieu-de-thi.md](doi-chieu-de-thi.md) | Đối chiếu từng yêu cầu của đề: dịch vụ bắt buộc, 7 cụm, H-P-D-I, 4 nguyên lý, PoF, câu hỏi hội đồng |
| [../SELF_REVIEW.md](../SELF_REVIEW.md) | Tự rà soát theo phiếu chấm PoF |
| [demo.md](demo.md) | Kịch bản trình diễn 15 phút, checklist trước giờ diễn |
| [operations.md](operations.md) | Vận hành: doctor, nâng cấp và lùi bản, sao lưu và khôi phục có số đo, GitOps |
| [security.md](security.md) | Mô hình bảo mật: SSO, quyền theo tài nguyên, ClamAV, ký số đo thiết bị, ký gói, container khóa quyền |
| [Lượt CI](https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/ci.yml?query=branch%3Amain) | Mỗi lần đẩy mã: unit, tích hợp, Core chạy một mình từ gói nguồn, chạy thật trên stack; kết quả lưu 30 ngày |

## Giới hạn nói trước

- Thiết bị IT/OT là giả lập (MQTT thật, thiết bị là script); ký số văn bản trong plugin Ký số là mô phỏng.
- Hồ dữ liệu là Parquet + DuckDB + manifest, chưa Iceberg hay công cụ truy vấn phân tán.
- GitOps chạy trên một máy (`reconcile.py` + systemd timer), không phải Argo CD/Flux.
- Cách hiểu "đóng gói kèm thư viện" có thể khác nhau: Release Pack là mã nguồn; `.zip` sinh ra từ đó có chép SDK trang và
  phông chữ (bắt buộc vì trang plugin chạy trong iframe cô lập), kèm đủ giấy phép, xem `THIRD_PARTY.md` của kho Pack.
