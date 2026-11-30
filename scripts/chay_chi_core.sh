#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Core chạy một mình (Tầng 1, headless): dựng `--profile core`, không Workspace, không giao diện, không gói nghiệp vụ,
# rồi chứng minh Core đủ dùng cho một ứng dụng ngoài và cho các nguyên lý của đề:
#   - Workspace và mọi trang web vắng mặt (gateway trả 502/404), Core API trả 401 khi chưa đăng nhập;
#   - ứng dụng mẫu examples/core-client (client `core-example`, namespace `equipment`) lấy token bằng client
#     credentials rồi tạo schema, bản ghi, tệp, chạy quy trình, chỉ qua /core/v1;
#   - năm lệnh demo của Core (ot, lake, lineage, audit, trace) chạy được khi không có Workspace.
# CI chạy script này ở mỗi lần đẩy mã (job "core" trong .github/workflows/ci.yml).
#
#   scripts/chay_chi_core.sh
#   DOWN=1 BASE_URL=http://localhost:8097 GATEWAY_PORT=8097 scripts/chay_chi_core.sh
set -Eeuo pipefail
cd "$(dirname "$0")/.."

BASE_URL="${BASE_URL:-http://localhost:8080}"
PYTHON="${PYTHON:-python3}"
OUT="${OUT:-test-results/chi-core}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-dxchicore}"
COMPOSE=(docker compose --env-file .env -f infra/compose/compose.yaml --profile core)
mkdir -p "$OUT"
SUMMARY="$OUT/tom-tat.txt"
: > "$SUMMARY"

step() { printf '\n== %s (%s UTC)\n' "$1" "$(date -u +%T)" | tee -a "$SUMMARY"; }
ok() { printf '  ĐẠT  %s\n' "$1" | tee -a "$SUMMARY"; }
bad() { printf '  LỖI  %s\n' "$1" | tee -a "$SUMMARY"; dump_logs; exit 1; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$BASE_URL$1" || true; }
dump_logs() { "${COMPOSE[@]}" logs --tail 200 core-api core-worker gateway identity > "$OUT/logs.txt" 2>&1 || true; }
trap 'printf "\nLỗi ở dòng %s.\n" "$LINENO"; dump_logs' ERR
finish() { if [ "${DOWN:-0}" = 1 ]; then "${COMPOSE[@]}" down -v --remove-orphans > /dev/null 2>&1 || true; fi; }
trap finish EXIT

step "Dựng Core một mình ($COMPOSE_PROJECT_NAME tại $BASE_URL)"
if [ ! -f .env ]; then "$PYTHON" scripts/bootstrap.py --base-url "$BASE_URL" > /dev/null; fi
started=$(date +%s)
"${COMPOSE[@]}" up --build -d > "$OUT/dung.log" 2>&1
for _ in $(seq 1 120); do [ "$(code /core/v1/schemas)" = 401 ] && break; sleep 5; done
[ "$(code /core/v1/schemas)" = 401 ] || bad "Core API không trả 401 sau 600 s"
ok "Core API sống, đòi đăng nhập ($(( $(date +%s) - started )) s)"

running=$("${COMPOSE[@]}" ps --services --status running | sort | tr '\n' ' ')
echo "$running" | grep -qE 'workspace|core-admin|mqtt|clamav' && bad "có dịch vụ ngoài Core đang chạy: $running"
ok "chỉ chạy: $running"
[ "$(code /workspace/v1/me)" = 502 ] || bad "/workspace/v1/me trả $(code /workspace/v1/me), mong đợi 502"
[ "$(code /)" = 404 ] || bad "/ trả $(code /), mong đợi 404 (Core không phục vụ trang nào)"
[ "$(code /console/)" = 404 ] || bad "/console/ trả $(code /console/), mong đợi 404"
ok "Workspace vắng mặt (502), không có trang web nào (/ và /console/ trả 404)"

step "Ứng dụng ngoài dùng Core qua API (examples/core-client)"
secret=$(grep '^CORE_EXAMPLE_CLIENT_SECRET=' .env | cut -d= -f2-)
token=$(curl -s --max-time 20 -d grant_type=client_credentials -d client_id=core-example \
  --data-urlencode "client_secret=$secret" "$BASE_URL/identity/realms/dx/protocol/openid-connect/token" \
  | "$PYTHON" -c 'import json,sys; print(json.load(sys.stdin).get("access_token", ""))')
[ -n "$token" ] || bad "không lấy được token client credentials của core-example"
DX_CORE_TOKEN="$token" "${COMPOSE[@]}" exec -T -e DX_CORE_TOKEN core-api \
  python - --base-url http://gateway/core/v1 < examples/core-client/main.py > "$OUT/core-client.txt" 2>&1 \
  || { cat "$OUT/core-client.txt"; bad "examples/core-client"; }
ok "core-client: $(tail -1 "$OUT/core-client.txt")"

step "Lệnh demo của Core khi không có Workspace"
for name in ot lake lineage audit trace bench; do
  "${COMPOSE[@]}" exec -T core-api python -m dx_core.demo "$name" > "$OUT/demo-$name.txt" 2>&1 \
    || { cat "$OUT/demo-$name.txt"; bad "demo-$name"; }
  ok "demo-$name ($(grep -c '✓' "$OUT/demo-$name.txt") bước đã kiểm)"
done

printf '\nCore chạy một mình: tất cả đạt. Chi tiết trong %s/\n' "$OUT" | tee -a "$SUMMARY"
