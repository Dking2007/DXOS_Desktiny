#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Đổi nghiệp vụ trên một stack đang chạy mà không sửa Core: gỡ gói đang dùng, cài gói khác (mặc định: Nhân sự doanh nghiệp),
# chạy trọn một hồ sơ của gói mới, rồi so container và image trước với sau. scripts/chay_that.sh gọi script này ở bước cuối; chạy riêng:
#
#   BASE_URL=http://localhost:8080 COMPOSE_PROJECT_NAME=dxchaythat PACK_DIR=<kho Pack>/dist scripts/thu_doi_goi.sh
set -Eeuo pipefail
cd "$(dirname "$0")/.."

PROJECT="${COMPOSE_PROJECT_NAME:?đặt COMPOSE_PROJECT_NAME là project đang chạy}"
: "${PACK_DIR:?đặt PACK_DIR là thư mục dist/ của Expansion Pack}"
NODE="${NODE:-node}"
PYTHON="${PYTHON:-python3}"
export BASE_URL="${BASE_URL:-http://localhost:8080}" CREDS="${CREDS:-infra/identity/generated/demo-credentials.txt}"
OUT="${OUT:-test-results/doi-goi}"
mkdir -p "$OUT"
if [ -z "${PACK_ZIP:-}" ]; then
  PACK_ZIP=$(cd "$PACK_DIR" && ls nhan-su/goi-nhan-su-*.zip)
fi
# Container, image và lúc khởi động của mọi dịch vụ: giống hệt nghĩa là không dịch vụ nào được dựng lại hay khởi động lại.
state() {
  docker ps --no-trunc --filter "label=com.docker.compose.project=$PROJECT" --format '{{.ID}}' \
    | xargs docker inspect -f '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' | sort
}

state > "$OUT/truoc.txt"
OUT="$OUT/go-goi" $NODE tests/acceptance/go-goi.mjs
PACK_DIR="$PACK_DIR" PACK_ZIP="$PACK_ZIP" OUT="$OUT/goi-moi" $NODE tests/acceptance/nghiem-thu.mjs
# Đúng gói mới, không phải gói cũ cài lại: giao diện đang dùng phải là của tệp $PACK_ZIP, hồ sơ phải theo biểu mẫu của nó.
want=$("$PYTHON" - "$PACK_DIR/$PACK_ZIP" "$OUT/goi-moi/ket-qua.json" << 'PY'
import json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as pack:
    manifest = json.loads(pack.read("desktiny-pack.json"))
    forms = [json.loads(pack.read(path))["form"]["name"] for path in manifest["processes"]]
print(manifest["id"], json.load(open(sys.argv[2], encoding="utf-8"))["case"]["id"], "|".join(forms), sep="\t")
PY
)
IFS=$'\t' read -r pack_id case_id forms <<< "$want"
now=$(curl -s --max-time 10 "$BASE_URL/workspace/v1/appearance" | "$PYTHON" -c 'import json, sys; print(json.load(sys.stdin)["pack_id"])')
if [ "$now" != "$pack_id" ]; then echo "LỖI  giao diện đang dùng là của $now, không phải $pack_id"; exit 1; fi
form=$(docker exec "$PROJECT-postgres-1" psql -U dx_bootstrap -d dx_workspace -tAc \
  "SELECT f.name FROM cases c JOIN form_templates f ON f.id = c.form_id WHERE c.id = '$case_id'")
case "|$forms|" in
  *"|$form|"*) echo "ĐẠT  đang dùng gói $pack_id; hồ sơ vừa duyệt xong theo biểu mẫu “$form” của gói đó" ;;
  *) echo "LỖI  hồ sơ theo biểu mẫu “$form”, không thuộc gói $pack_id"; exit 1 ;;
esac
state > "$OUT/sau.txt"
if ! diff "$OUT/truoc.txt" "$OUT/sau.txt"; then
  echo "LỖI  có container đổi trong lúc đổi gói"
  exit 1
fi
echo "ĐẠT  $(wc -l < "$OUT/sau.txt") container giữ nguyên ID, image và lúc khởi động: đổi gói không dựng lại hay sửa Core"
