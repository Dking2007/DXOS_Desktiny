#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Chạy thật trên một stack Compose dựng từ mã đang có: bốn nguyên lý kỹ thuật và truy ngược chỉ số
# (make demo-*), luồng hồ sơ qua trình duyệt, ba ca kiểm dịch ClamAV, thử vượt rào, khả năng truy cập, tự phục hồi và
# sao lưu → khôi phục. CI chạy đúng script này ở mỗi lần đẩy mã (job "stack" trong .github/workflows/ci.yml);
# người ngoài nhóm chạy lại bằng cùng một lệnh:
#
#   scripts/chay_that.sh                       # dựng, chạy hết, giữ stack lại để xem
#   DOWN=1 scripts/chay_that.sh                # xong thì gỡ stack và volume
#   BASE_URL=http://localhost:8095 COMPOSE_PROJECT_NAME=dxthu scripts/chay_that.sh
#
# Cần: Docker Compose, Python 3.13, Node.js 22 với `npm ci` và `npx playwright install chromium` đã chạy.
# Gói giao diện của Expansion Pack: đặt PACK_DIR tới thư mục dist/ đã đóng gói; để trống thì script tải mã nguồn
# bản phát hành $PACK_TAG (bản nộp cùng Core này) bằng `gh`, kiểm SHA256SUMS, cài requirements.txt vào một venv riêng và đóng gói. Kết quả ghi vào $OUT (mặc định test-results/chay-that/).
# Mật khẩu chỉ đọc từ tệp credential do bootstrap sinh, không in ra.
set -Eeuo pipefail
cd "$(dirname "$0")/.."

BASE_URL="${BASE_URL:-http://localhost:8080}"
PYTHON="${PYTHON:-python3}"
NODE="${NODE:-node}"  # chạy hai kịch bản trình duyệt; có thể là một lệnh bọc chạy trong image Playwright
OUT="${OUT:-test-results/chay-that}"
PACK_REPO="${PACK_REPO:-Dking2007/Desktiny_expansion_pack}"
PACK_TAG="${PACK_TAG:-v1.2.0}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-dxchaythat}"
export CLAMAV_HOST=clamav
PROFILES=(--profile workspace --profile ot --profile security)
COMPOSE=(docker compose --env-file .env -f infra/compose/compose.yaml "${PROFILES[@]}")
CREDS=infra/identity/generated/demo-credentials.txt
mkdir -p "$OUT"
SUMMARY="$OUT/tom-tat.txt"
: > "$SUMMARY"

step() { printf '\n== %s (%s UTC)\n' "$1" "$(date -u +%T)" | tee -a "$SUMMARY"; }
ok() { printf '  ĐẠT  %s\n' "$1" | tee -a "$SUMMARY"; }
bad() { printf '  LỖI  %s\n' "$1" | tee -a "$SUMMARY"; dump_logs; exit 1; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$BASE_URL$1" || true; }
# 401 nghĩa là dịch vụ chạy và đòi đăng nhập; 502 là gateway không tới được dịch vụ.
alive() { [ "$(code /core/v1/schemas)" = 401 ] && [ "$(code /workspace/v1/me)" = 401 ]; }
wait_for() {  # wait_for <giây> <mô tả> <lệnh…>
  local limit=$1 what=$2; shift 2
  for _ in $(seq 1 $((limit / 5))); do "$@" && return 0; sleep 5; done
  bad "$what không sẵn sàng sau ${limit}s"
}
healthy() { [ "$(docker inspect -f '{{.State.Health.Status}}' "${COMPOSE_PROJECT_NAME}-$1-1" 2>/dev/null)" = healthy ]; }
dump_logs() {
  "${COMPOSE[@]}" logs --tail 200 core-api workspace-api workspace-worker gateway clamav ot-bridge > "$OUT/logs.txt" 2>&1 || true
  printf 'Log các dịch vụ chính → %s/logs.txt\n' "$OUT"
}
trap 'printf "\nLỗi ở dòng %s.\n" "$LINENO"; dump_logs' ERR
finish() {
  if [ "${MADE_GIT:-0}" = 1 ]; then rm -rf .git; fi
  if [ "${DOWN:-0}" = 1 ]; then "${COMPOSE[@]}" down -v --remove-orphans > /dev/null 2>&1 || true; fi
}
trap finish EXIT

step "Dựng stack $COMPOSE_PROJECT_NAME tại $BASE_URL"
if [ ! -f .env ]; then "$PYTHON" scripts/bootstrap.py --base-url "$BASE_URL" > /dev/null; fi
grep -q '^CLAMAV_HOST=' .env && sed -i 's/^CLAMAV_HOST=.*/CLAMAV_HOST=clamav/' .env || echo 'CLAMAV_HOST=clamav' >> .env
started=$(date +%s)
"${COMPOSE[@]}" up --build -d > "$OUT/dung.log" 2>&1
wait_for 600 "Core và Workspace" alive
wait_for 600 "ClamAV" healthy clamav
ok "stack chạy, API trả 401 khi chưa đăng nhập, ClamAV khỏe ($(( $(date +%s) - started )) s)"

step "Nạp dữ liệu demo"
"$PYTHON" scripts/seed.py --confirm-demo > /dev/null
"$PYTHON" scripts/seed_demo.py --confirm-demo --base-url "$BASE_URL" > /dev/null
ok "seed.py, seed_demo.py"

step "Bốn nguyên lý và truy ngược chỉ số (make demo-*)"
for name in ot lake lineage audit clamav trace bench; do
  "${COMPOSE[@]}" exec -T core-api python -m dx_core.demo "$name" > "$OUT/demo-$name.txt" 2>&1 \
    || { cat "$OUT/demo-$name.txt"; bad "demo-$name"; }
  ok "demo-$name ($(grep -c '✓' "$OUT/demo-$name.txt") bước đã kiểm)"
done
grep -q 'qua broker MQTT' "$OUT/demo-trace.txt" || bad "demo-trace: số đo không đi qua broker MQTT"
ok "số đo của demo-trace đi qua broker MQTT thật"
grep -q 'bị cầu MQTT từ chối' "$OUT/demo-ot.txt" || bad "demo-ot: số đo giả mạo không bị từ chối"
ok "số đo ký Ed25519 tại thiết bị; 3 số đo giả mạo qua broker bị từ chối"
grep -q 'bị từ chối (Object Lock)' "$OUT/demo-audit.txt" || bad "demo-audit: hồ dữ liệu không khóa ghi một lần"
ok "hồ dữ liệu ghi một lần (Object Lock): xóa manifest giữ đầu chuỗi nhật ký bị từ chối"

step "Luồng hồ sơ qua trình duyệt"
if [ -z "${PACK_DIR:-}" ]; then
  # Bản phát hành Pack là mã nguồn (định dạng mở); các .zip cài vào Desktiny đóng từ đó, như người dùng làm theo README.
  pack=$(mktemp -d)
  gh release download "$PACK_TAG" --repo "$PACK_REPO" --pattern 'desktiny-expansion-pack-[0-9]*.tar.gz' --pattern SHA256SUMS --dir "$pack"
  (cd "$pack" && sha256sum -c SHA256SUMS --ignore-missing) > /dev/null || bad "SHA-256 mã nguồn Expansion Pack không khớp"
  tar xzf "$pack"/desktiny-expansion-pack-[0-9]*.tar.gz -C "$pack"
  src=$(ls -d "$pack"/desktiny-expansion-pack-*/)
  "$PYTHON" -m venv "$pack/venv"
  "$pack/venv/bin/pip" install -q -r "$src/requirements.txt" > "$OUT/pack-build.log" 2>&1
  (cd "$src" && "$pack/venv/bin/python" scripts/dong_goi.py) >> "$OUT/pack-build.log" 2>&1 || bad "đóng gói Expansion Pack"
  PACK_DIR="$src/dist"
  ok "$(basename "$src"): SHA-256 khớp, đóng gói từ mã nguồn ($(find "$PACK_DIR" -name '*.zip' | wc -l) tệp .zip)"
fi
BASE_URL="$BASE_URL" CREDS="$CREDS" PACK_DIR="$PACK_DIR" OUT="$OUT/luong" $NODE tests/acceptance/nghiem-thu.mjs \
  | tee "$OUT/luong.txt" || bad "luồng hồ sơ"
ok "$(tail -1 "$OUT/luong.txt")"

step "Kiểm dịch ClamAV"
scan() {  # scan <ca> <HTTP mong đợi>
  local line
  line=$(BASE_URL="$BASE_URL" CREDS="$CREDS" CASE="$1" $NODE tests/acceptance/kiem-dich.mjs | tail -1)
  echo "$line" >> "$OUT/kiem-dich.txt"
  echo "$line" | grep -q "\"status\":$2," || bad "ca $1: $line"
  ok "ca $1 → HTTP $2"
}
scan sach 201
scan eicar 422
"${COMPOSE[@]}" stop clamav > /dev/null 2>&1
scan dung 503
"${COMPOSE[@]}" start clamav > /dev/null 2>&1
wait_for 300 "ClamAV sau khi bật lại" healthy clamav
scan sach 201

step "Thử vượt rào"
BASE_URL="$BASE_URL" CREDS="$CREDS" $NODE tests/acceptance/vuot-rao.mjs > "$OUT/vuot-rao.txt" 2>&1 \
  || { cat "$OUT/vuot-rao.txt"; bad "có kịch bản tấn công lọt rào"; }
ok "$(tail -1 "$OUT/vuot-rao.txt")"
open_ports=$(docker ps --filter "label=com.docker.compose.project=$COMPOSE_PROJECT_NAME" --format '{{.Names}} {{.Ports}}' \
  | grep -- '->' | grep -v -- '-gateway-1 ' || true)
[ -z "$open_ports" ] || bad "dịch vụ ngoài gateway mở cổng ra máy chủ: $open_ports"
ok "chỉ cổng gateway mở ra ngoài; CSDL, Keycloak, kho S3, broker, MQTT, ClamAV, API chỉ ở mạng nội bộ"
hardened=$(docker inspect -f '{{.Name}} {{.HostConfig.ReadonlyRootfs}} {{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}}' \
  "${COMPOSE_PROJECT_NAME}-core-api-1" "${COMPOSE_PROJECT_NAME}-workspace-api-1")
echo "$hardened" | grep -qv 'true \[ALL\] \[no-new-privileges:true\]' && bad "container chưa khóa quyền: $hardened"
ok "container API chạy chỉ đọc, bỏ mọi capability, cấm leo quyền (no-new-privileges)"

step "Khả năng truy cập (WCAG 2.1 A/AA, axe-core)"
# axe-core là công cụ đo như Trivy hay gitleaks: cài vào thư mục riêng, không vào package.json hay lockfile (#13).
AXE_DIR="${AXE_DIR:-$PWD/test-results/.axe}"
[ -f "$AXE_DIR/node_modules/axe-core/axe.min.js" ] || npm install --prefix "$AXE_DIR" --no-audit --no-fund \
  axe-core@4.14.0 > "$OUT/axe-cai.log" 2>&1 || bad "không cài được axe-core"
export AXE_SOURCE="$AXE_DIR/node_modules/axe-core/axe.min.js"
BASE_URL="$BASE_URL" CREDS="$CREDS" OUT="$OUT/tiep-can" $NODE tests/acceptance/tiep-can.mjs > "$OUT/tiep-can.txt" 2>&1 \
  || { cat "$OUT/tiep-can.txt"; bad "có lỗi tiếp cận mức nghiêm trọng hoặc cao"; }
ok "$(tail -1 "$OUT/tiep-can.txt")"

step "Tự phục hồi"
alive || bad "dịch vụ không sống trước khi gây sự cố"
docker stop "${COMPOSE_PROJECT_NAME}-core-api-1" > /dev/null
docker rm -f "${COMPOSE_PROJECT_NAME}-workspace-api-1" > /dev/null
sleep 3
alive && bad "sự cố không có tác dụng"
ok "đã dừng core-api, xóa container workspace-api: API trả $(code /core/v1/schemas)/$(code /workspace/v1/me)"
# reconcile so mã đang chạy với kho Git. Gói nguồn .tar.gz không có .git: tạo một kho tạm trỏ về chính nó, xong thì xóa.
if [ ! -e .git ]; then
  MADE_GIT=1
  git init -q . && git remote add origin "$PWD" && git add -A
  git -c user.name=chay-that -c user.email=chay-that@localhost commit -q -m "Mã giải nén từ gói nguồn"
fi
started=$(date +%s)
# --ref HEAD: đang chạy đúng mã đã checkout, nên reconcile chỉ dựng lại phần hỏng, không đổi phiên bản.
"$PYTHON" scripts/reconcile.py --ref HEAD --once "${PROFILES[@]}" | tee "$OUT/tu-phuc-hoi.txt"
wait_for 300 "dịch vụ sau reconcile" alive
ok "reconcile dựng lại và xác nhận khỏe; API trả 401 sau $(( $(date +%s) - started )) s"

step "Sao lưu rồi khôi phục vào project tạm"
result=$(PYTHON="$PYTHON" OUT="$OUT/khoi-phuc" scripts/thu_khoi_phuc.sh 2>&1) || { echo "$result"; bad "sao lưu → khôi phục"; }
ok "$(echo "$result" | tail -1)"

step "Đổi nghiệp vụ: gỡ gói đang dùng, cài gói khác, Core giữ nguyên"
PACK_DIR="$PACK_DIR" CREDS="$CREDS" BASE_URL="$BASE_URL" NODE="$NODE" PYTHON="$PYTHON" OUT="$OUT/doi-goi" scripts/thu_doi_goi.sh \
  > "$OUT/doi-goi.txt" 2>&1 || { cat "$OUT/doi-goi.txt"; bad "đổi gói"; }
ok "$(tail -2 "$OUT/doi-goi.txt" | head -1 | sed 's/^ĐẠT *//')"
ok "$(tail -1 "$OUT/doi-goi.txt" | sed 's/^ĐẠT *//')"

printf '\nTất cả đạt. Chi tiết trong %s/\n' "$OUT" | tee -a "$SUMMARY"
