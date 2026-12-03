#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Diễn tập sao lưu → khôi phục trên một stack đang chạy, không đụng vào stack đó: sao lưu bằng scripts/backup.py,
# khôi phục vào một project Compose tạm (chỉ postgres và object-storage, không mở cổng nào), đối chiếu số dòng từng bảng
# chính của ba CSDL và số tệp trong kho đối tượng, rồi gỡ project tạm. scripts/chay_that.sh gọi script này.
#
#   COMPOSE_PROJECT_NAME=dxchaythat scripts/thu_khoi_phuc.sh
set -Eeuo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
SOURCE="${COMPOSE_PROJECT_NAME:?đặt COMPOSE_PROJECT_NAME là project nguồn}"
TARGET="${SOURCE}-khoiphuc"
OUT="${OUT:-test-results/khoi-phuc}"
BACKUP=$(mktemp -d)
mkdir -p "$OUT"
compose() { docker compose -p "$1" --env-file .env -f infra/compose/compose.yaml --profile core "${@:2}"; }
cleanup() { compose "$TARGET" down -v --remove-orphans > /dev/null 2>&1 || true; rm -rf "$BACKUP"; }
trap cleanup EXIT

TABLES="dx_core:records dx_core:record_versions dx_core:audit_logs dx_core:storage_files dx_core:workflow_runs
dx_core:lineage_events dx_workspace:cases dx_workspace:tasks dx_workspace:users dx_workspace:drive_files
dx_workspace:audit_logs dx_identity:user_entity dx_identity:client"
counts() {  # counts <project>: "<db>.<bảng>=<số dòng>" mỗi dòng
  for item in $TABLES; do
    db=${item%%:*} table=${item#*:}
    n=$(compose "$1" exec -T postgres psql -U dx_bootstrap -d "$db" -tAc "SELECT count(*) FROM $table")
    echo "$db.$table=$n"
  done
}
objects() {  # số tệp dữ liệu trong volume kho đối tượng (bỏ tệp hệ thống .rustfs.sys và tệp khóa 0 byte)
  docker run --rm -v "$1_object-data:/data:ro" alpine:3.21.10 sh -c \
    "find /data -type f -size +0 -not -path '*/.rustfs.sys/*' | wc -l"
}

started=$(date +%s)
"$PYTHON" scripts/backup.py --project "$SOURCE" --env-file .env --out "$BACKUP/sao-luu" > "$OUT/sao-luu.log" 2>&1
counts "$SOURCE" > "$OUT/nguon.txt"
source_objects=$(objects "$SOURCE")
backed=$(( $(date +%s) - started ))

compose "$TARGET" up -d --no-deps postgres object-storage > "$OUT/dung-dich.log" 2>&1
# Khỏe theo healthcheck của compose (init-databases.sh đã tạo xong ba CSDL và các role), không chỉ là cổng mở.
for _ in $(seq 1 90); do
  [ "$(docker inspect -f '{{.State.Health.Status}}' "$TARGET-postgres-1" 2>/dev/null)" = healthy ] \
    && compose "$TARGET" exec -T postgres psql -U dx_bootstrap -d dx_identity -tAc 'SELECT 1' > /dev/null 2>&1 && break
  sleep 2
done
started=$(date +%s)
folder=$(ls -d "$BACKUP"/sao-luu/"$SOURCE"-*/)
"$PYTHON" scripts/restore.py "$folder" --project "$TARGET" --env-file .env --confirm > "$OUT/khoi-phuc.log" 2>&1
restored=$(( $(date +%s) - started ))
counts "$TARGET" > "$OUT/dich.txt"
target_objects=$(objects "$TARGET")

if ! diff -u "$OUT/nguon.txt" "$OUT/dich.txt" > "$OUT/chenh-lech.txt"; then
  cat "$OUT/chenh-lech.txt"
  echo "Số dòng sau khôi phục khác bản gốc"
  exit 1
fi
[ "$source_objects" = "$target_objects" ] || { echo "Kho đối tượng: $source_objects tệp ở nguồn, $target_objects ở đích"; exit 1; }
rows=$(awk -F= '{s += $2} END {print s}' "$OUT/nguon.txt")
echo "sao lưu ${backed} s, khôi phục ${restored} s; $(wc -l < "$OUT/nguon.txt") bảng ($rows dòng) và $source_objects tệp khớp"
