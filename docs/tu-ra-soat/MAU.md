<!--
SPDX-FileCopyrightText: 2026 Desktiny contributors
SPDX-License-Identifier: Apache-2.0
-->

# Mẫu ghi kết quả tự rà soát

Chép khối dưới vào mô tả PR rà soát, điền đủ, rồi chuyển từng dòng "Đã kiểm" vào đúng mục của
[SELF_REVIEW.md](../../SELF_REVIEW.md). Cách chạy từng lệnh: [KICH_BAN.md](KICH_BAN.md).

```markdown
## Tự rà soát: <mục phụ trách> · <GitHub> · <dd/mm/yyyy>

Kho: <DXOS_Desktiny | Desktiny_expansion_pack> · Commit/tag: <7 ký tự đầu hoặc vX.Y.Z> · Lượt: <1 | 2 | trước nộp>
Máy: <hệ điều hành>, Docker <phiên bản>, Python <phiên bản>, Node <phiên bản>

| # | Lệnh hoặc thao tác | Kết quả (số đếm được) | Đạt? |
|---|---|---|---|
| 1 | `<lệnh>` | <ví dụ: 421 đạt, 0 lỗi> | Đạt / Không đạt / Chưa kiểm |
| 2 | | | |

**Không đạt hoặc chưa kiểm** (mỗi dòng một issue):
- <mô tả ngắn> → #<số issue>, người: <GitHub>, hạn: <dd/mm>

**Dòng thêm vào SELF_REVIEW.md:**
- Mục <số>: "Đã kiểm <dd/mm> (`<commit>`): <lệnh>: <kết quả>."

**Ký:** <GitHub>, <dd/mm/yyyy>. Tôi đã tự chạy các lệnh trên và ghi đúng kết quả.
```

## Ví dụ đã điền

```markdown
## Tự rà soát: 1 Giấy phép · Dking2007 · 29/11/2026

Kho: DXOS_Desktiny · Commit/tag: 05a7d74 · Lượt: 1
Máy: Windows 11 + Git Bash, Docker 28, Python 3.13, Node 24

| # | Lệnh hoặc thao tác | Kết quả (số đếm được) | Đạt? |
|---|---|---|---|
| 1 | `node scripts/add_spdx_headers.mjs --check` | Mọi tệp đã có header SPDX | Đạt |
| 2 | `reuse lint` trên `git archive` | 567/567 tệp, REUSE 3.3 | Đạt |
| 3 | `node scripts/audit_repo.mjs` | Kho sạch, 574 tệp | Đạt |
| 4 | Tra NVD cho image trong compose | ONLYOFFICE 8.3.3 có CVE-2026-110385 | Không đạt |

**Không đạt hoặc chưa kiểm:**
- ONLYOFFICE 8.3.3 có CVE, cần nâng lên 10.0.0.1 → #57, người: Dking2007, hạn: trước 0.5.0
- ScanCode chưa chạy → chưa mở issue, ghi ở SELF_REVIEW mục 1

**Ký:** Dking2007, 29/11/2026.
```
