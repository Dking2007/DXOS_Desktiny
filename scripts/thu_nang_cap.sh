#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Diễn tập nâng cấp rồi lùi bản, làm đúng docs/operations.md (cài từ tệp phát hành): dựng bản phát hành TU từ tệp .tar.gz,
# nạp dữ liệu, chạy một hồ sơ; dựng mã đang có trên cùng project; rồi lùi về TU. Sau mỗi chặng so số dòng và mã băm nội dung
# của các bảng chính, và chạy trọn một hồ sơ qua trình duyệt. Stack riêng, xong thì gỡ cả volume.
#
#   scripts/thu_nang_cap.sh                    # từ bản phát hành mới nhất lên mã đang có
#   TU=v0.8.2 BASE_URL=http://localhost:8097 scripts/thu_nang_cap.sh    # TU từ v0.8.2 trở lên
#
# Cần như scripts/chay_that.sh, thêm `gh` đã đăng nhập (hoặc GH_TOKEN). Kết quả ghi vào $OUT.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
REPO="${REPO:-Dking2007/DXOS_Desktiny}"
TU="${TU:-$(gh api "repos/$REPO/releases/latest" --jq .tag_name)}"
BASE_URL="${BASE_URL:-http://localhost:8080}"
PYTHON="${PYTHON:-python3}"
NODE="${NODE:-node}"
OUT="${OUT:-test-results/nang-cap}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-dxnangcap}"
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
SUMMARY="$OUT/tom-tat.txt"
: > "$SUMMARY"
WORK=$(mktemp -d)
OLD="$WORK/cu"
NEW="$WORK/moi"
mkdir "$OLD" "$NEW"

ok() { printf '  ĐẠT  %s\n' "$1" | tee -a "$SUMMARY"; }
bad() { printf '  LỖI  %s\n' "$1" | tee -a "$SUMMARY"; exit 1; }
step() { printf '\n== %s\n' "$1" | tee -a "$SUMMARY"; }
compose() { docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace "$@"; }
finish() {
  status=$?
  if [ -f "$OLD/.env" ]; then
    cd "$OLD"
    [ "$status" = 0 ] || compose logs --tail 150 > "$OUT/logs.txt" 2>&1 || true
    compose down -v --remove-orphans > /dev/null 2>&1 || true
  fi
  rm -rf "$WORK"
}
trap finish EXIT

code() { curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$BASE_URL$1" || true; }
ready() {
  for _ in $(seq 1 120); do
    [ "$(code /core/v1/schemas)" = 401 ] && [ "$(code /workspace/v1/me)" = 401 ] \
      && [ "$(code /identity/realms/dx/.well-known/openid-configuration)" = 200 ] && return
    sleep 5
  done
  bad "stack không sẵn sàng sau 600 s"
}
start() {  # start <thư mục> <phiên bản mong đợi> <log>
  cd "$1"
  compose up --build -d > "$OUT/$3" 2>&1 || bad "docker compose up ($3)"
  # Đổi thư mục thì PostgreSQL bị tạo lại còn Keycloak thì không: nó giữ kết nối cũ và từ chối vài lần đăng nhập đầu.
  compose restart identity >> "$OUT/$3" 2>&1
  ready
  for api in core workspace; do
    version=$(curl -s "$BASE_URL/$api/v1/openapi.json" | "$PYTHON" -c 'import json, sys; print(json.load(sys.stdin)["info"]["version"])')
    [ "$version" = "$2" ] || bad "$api báo phiên bản $version, mong đợi $2"
  done
  ok "đang chạy $2"
}
dossier() {  # một hồ sơ: tạo, trình, trả lại, sửa, trình lại, duyệt
  (cd "$ROOT" && BASE_URL="$BASE_URL" CREDS="$OLD/infra/identity/generated/demo-credentials.txt" PACK_DIR='' OUT="$OUT/$1" \
    $NODE tests/acceptance/nghiem-thu.mjs) > "$OUT/$1.txt" 2>&1 || { cat "$OUT/$1.txt"; bad "luồng hồ sơ ($1)"; }
  ok "luồng hồ sơ: $(tail -1 "$OUT/$1.txt" | sed 's/ →.*//')"
}

TABLES="dx_core:records dx_core:record_versions dx_core:storage_files dx_core:workflow_runs dx_core:audit_logs
dx_workspace:cases dx_workspace:case_submissions dx_workspace:approval_tasks dx_workspace:tasks dx_workspace:users
dx_workspace:drive_files dx_workspace:audit_logs dx_identity:user_entity"
sql() { docker exec "$COMPOSE_PROJECT_NAME-postgres-1" psql -U dx_bootstrap -d "$1" -v ON_ERROR_STOP=1 -tAc "$2"; }
columns() {  # cột của từng bảng ở bản cũ: bản mới chỉ được thêm cột, nên so trên đúng các cột này
  local item cols
  for item in $TABLES; do
    cols=$(sql "${item%%:*}" "SELECT string_agg(quote_ident(column_name), ',' ORDER BY column_name)
      FROM information_schema.columns WHERE table_schema = 'public' AND table_name = '${item##*:}'")
    [ -n "$cols" ] || { echo "không có bảng $item" >&2; return 1; }
    echo "$item $cols"
  done
}
snapshot() {  # <csdl>:<bảng> <số dòng> <md5 nội dung>
  local item cols row
  while read -r item cols; do
    row=$(sql "${item%%:*}" "SELECT count(*) || ' ' || coalesce(md5(string_agg(t::text, '|' ORDER BY t::text)), '-')
      FROM (SELECT $cols FROM ${item##*:}) t") || return 1
    echo "$item $row"
  done < "$OUT/cot.txt"
}
same() {  # same <trước> <sau> <mô tả>
  [ "$(wc -l < "$OUT/$1")" = "$(wc -w <<< "$TABLES")" ] || bad "$3: thiếu bảng để đối chiếu"
  diff -u "$OUT/$1" "$OUT/$2" > "$OUT/chenh-lech.txt" || { cat "$OUT/chenh-lech.txt"; bad "$3: dữ liệu khác"; }
  ok "$3: $(wc -l < "$OUT/$1") bảng ($(awk '{s += $2} END {print s}' "$OUT/$1") dòng) giữ nguyên số dòng và nội dung"
}

step "Dựng $TU từ tệp phát hành"
(cd "$WORK" && gh release download "$TU" --repo "$REPO" --pattern 'dxos-*.tar.gz' --pattern SHA256SUMS \
  && sha256sum -c SHA256SUMS --ignore-missing > /dev/null) || bad "tải hay SHA-256 của $TU"
tar xzf "$WORK"/dxos-*.tar.gz -C "$OLD" --strip-components 1
git archive HEAD | tar x -C "$NEW"
now=$("$PYTHON" -c 'import json; print(json.load(open("package.json"))["version"])')
cd "$OLD"
"$PYTHON" scripts/bootstrap.py --base-url "$BASE_URL" > /dev/null
start "$OLD" "${TU#v}" dung-cu.log
"$PYTHON" scripts/seed.py --confirm-demo > /dev/null
"$PYTHON" scripts/seed_demo.py --confirm-demo --base-url "$BASE_URL" > /dev/null
dossier ho-so-1
columns > "$OUT/cot.txt" || bad "đọc cấu trúc bảng"
"$PYTHON" scripts/backup.py --project "$COMPOSE_PROJECT_NAME" --env-file .env --out "$WORK/sao-luu" > "$OUT/sao-luu.log" 2>&1 || bad "sao lưu"
ok "sao lưu trước khi nâng"
snapshot > "$OUT/truoc-nang.txt" || bad "đọc dữ liệu để đối chiếu"

step "Nâng lên mã đang có ($(git -C "$ROOT" rev-parse --short HEAD))"
cp "$OLD/.env" "$NEW/.env"
mkdir -p "$NEW/infra/identity/generated"
cp -R "$OLD/infra/identity/generated/." "$NEW/infra/identity/generated/"
start "$NEW" "$now" nang.log
snapshot > "$OUT/sau-nang.txt" || bad "đọc dữ liệu để đối chiếu"
same truoc-nang.txt sau-nang.txt "sau khi nâng"
dossier ho-so-2

step "Lùi về $TU"
snapshot > "$OUT/truoc-lui.txt" || bad "đọc dữ liệu để đối chiếu"
start "$OLD" "${TU#v}" lui.log
snapshot > "$OUT/sau-lui.txt" || bad "đọc dữ liệu để đối chiếu"
same truoc-lui.txt sau-lui.txt "sau khi lùi"
dossier ho-so-3

printf '\nTất cả đạt. Chi tiết trong %s/\n' "$OUT" | tee -a "$SUMMARY"
