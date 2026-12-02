# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
#
# Điểm vào duy nhất cho cài đặt/biên dịch/kiểm thử. Xem BUILD.md.
# Cấu hình bằng biến môi trường, không cần sửa mã nguồn:
#   make install PREFIX=/opt/desktiny     # cài ra ngoài thư mục mã nguồn
#   make up BASE_URL=http://localhost:8090
PREFIX   ?= /usr/local
DESTDIR  ?=
PYTHON   ?= python3
VENV     ?= .venv
BASE_URL ?= http://localhost:8080
VERSION  ?= $(shell $(PYTHON) -c "import re,sys;print(re.search(r'version = \"(.+?)\"',open('packages/platform-kit/pyproject.toml').read()).group(1))")
COMPOSE  := docker compose --env-file .env -f infra/compose/compose.yaml

.PHONY: help venv deps build test lint check install dist up up-ot up-secure up-observability down-observability down seed reuse licenses third-party clean \
        demo demo-lake demo-ot demo-lineage demo-audit demo-clamav demo-trace demo-bench reconcile doctor

help:
	@echo "venv        tạo $(VENV) và cài phụ thuộc Python (khóa bằng requirements.lock)"
	@echo "deps        npm ci"
	@echo "build       biên dịch frontend (apps/*/dist)"
	@echo "test        pytest + vitest"
	@echo "lint        ruff + eslint + typecheck"
	@echo "install     cài vào $(DESTDIR)$(PREFIX) (gói Python + web tĩnh + migration + cấu hình mẫu); cần make venv trước"
	@echo "dist        đóng gói nguồn dist/dxos-<phiên bản>.tar.gz + SHA256SUMS"
	@echo "up/down     chạy/dừng toàn bộ nền tảng bằng Docker Compose (tự bootstrap .env)"
	@echo "up-ot       thêm broker MQTT và cầu MQTT (bản sao số thiết bị)"
	@echo "up-secure   thêm ClamAV, quét mọi tệp tải lên"
	@echo "up-observability    thêm Prometheus và Grafana trên 127.0.0.1 (docs/giam-sat.md); down-observability để tắt"
	@echo "demo-lake   (i) đẩy lịch sử ra hồ dữ liệu Parquet, đọc bằng DuckDB"
	@echo "demo-ot     (ii) số đo MQTT → bản sao số → quy trình sự cố"
	@echo "demo-lineage (iii) phả hệ và kiểm chất lượng dữ liệu"
	@echo "demo-trace  (iii) truy ngược chỉ số sự cố đã xử lý về số đo và tệp Parquet"
	@echo "demo-bench  (i) cùng truy vấn trên PostgreSQL và trên Parquet/DuckDB, đo thời gian thật"
	@echo "demo-audit  (iv) sửa nhật ký bị chặn, rồi bị phát hiện"
	@echo "demo-clamav (iv) tệp EICAR bị chặn ở cửa vào (cần up-secure)"
	@echo "doctor      tự chẩn đoán máy, .env và stack đang chạy (chỉ đọc)"
	@echo "reconcile   (iv) GitOps: chạy theo tag phát hành mới nhất, tự quay về khi lỗi"
	@echo "reuse       reuse lint (cần: pipx install reuse)"
	@echo "licenses    quét giấy phép thư viện, cập nhật THIRD_PARTY.md"

venv:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r requirements-dev.txt

# test và lint tự tạo .venv khi chưa có (máy sạch), không tạo lại khi đã có.
$(VENV)/bin/python:
	$(MAKE) venv

deps:
	npm ci

build: deps
	npm run build

test: deps $(VENV)/bin/python
	$(VENV)/bin/python -m pytest -q
	npm run test

lint: deps $(VENV)/bin/python
	$(VENV)/bin/python -m ruff check packages services scripts tests examples infra
	npm run lint
	npm run typecheck

check: lint test

install: build
	$(VENV)/bin/python -m pip install --ignore-installed --prefix "$(DESTDIR)$(PREFIX)" -c requirements.lock ./packages/platform-kit ./packages/flowkit ./packages/pii-vn ./services/core-api ./services/workspace-api
	install -d "$(DESTDIR)$(PREFIX)/share/desktiny/workspace-web" "$(DESTDIR)$(PREFIX)/share/desktiny/core-admin" "$(DESTDIR)$(PREFIX)/share/desktiny/config"
	cp -r apps/workspace-web/dist/. "$(DESTDIR)$(PREFIX)/share/desktiny/workspace-web/"
	cp -r apps/core-admin/dist/. "$(DESTDIR)$(PREFIX)/share/desktiny/core-admin/"
	install -m 0644 .env.example "$(DESTDIR)$(PREFIX)/share/desktiny/config/env.example"
	install -d "$(DESTDIR)$(PREFIX)/share/desktiny/packs"
	cp -r packs/. "$(DESTDIR)$(PREFIX)/share/desktiny/packs/"
	for svc in core-api workspace-api; do \
	  install -d "$(DESTDIR)$(PREFIX)/share/desktiny/$$svc" && \
	  cp services/$$svc/alembic.ini "$(DESTDIR)$(PREFIX)/share/desktiny/$$svc/" && \
	  cp -r services/$$svc/migrations "$(DESTDIR)$(PREFIX)/share/desktiny/$$svc/"; \
	done
	install -d "$(DESTDIR)$(PREFIX)/bin"
	install -m 0755 scripts/desktiny-migrate.sh "$(DESTDIR)$(PREFIX)/bin/desktiny-migrate"

dist:
	mkdir -p dist
	git archive --format=tar.gz --prefix=dxos-$(VERSION)/ -o dist/dxos-$(VERSION).tar.gz HEAD
	cd dist && sha256sum dxos-$(VERSION).tar.gz > SHA256SUMS

up:
	@test -f .env || $(PYTHON) scripts/bootstrap.py --base-url $(BASE_URL)
	$(COMPOSE) --profile workspace up --build -d
	$(PYTHON) scripts/seed.py --confirm-demo

up-ot: up
	$(COMPOSE) --profile workspace --profile ot up --build -d mqtt ot-bridge

up-secure: up
	CLAMAV_HOST=clamav $(COMPOSE) --profile workspace --profile security up --build -d

# .env tạo trước khi có Grafana chưa có mật khẩu quản trị: thêm một mật khẩu ngẫu nhiên, không in ra.
up-observability: up
	@grep -q '^GRAFANA_ADMIN_PASSWORD=.' .env || $(PYTHON) -c "import secrets; print('\nGRAFANA_ADMIN_PASSWORD=' + secrets.token_urlsafe(36))" >> .env
	METRICS_ENABLED=true $(COMPOSE) --profile workspace --profile observability up -d
	@echo "Grafana: http://$$($(COMPOSE) --profile observability port grafana 3000) (tài khoản admin, mật khẩu: GRAFANA_ADMIN_PASSWORD trong .env)"

down-observability:
	$(COMPOSE) --profile observability rm --stop --force prometheus grafana
	METRICS_ENABLED=false $(COMPOSE) --profile workspace up -d

down:
	$(COMPOSE) --profile workspace --profile office --profile core --profile console --profile ot --profile security --profile observability down

# Bốn nguyên lý kỹ thuật của đề, mỗi lệnh một nguyên lý, chạy trên stack đang chạy (make up / up-ot / up-secure).
demo-lake demo-ot demo-lineage demo-audit demo-clamav demo-trace demo-bench:
	$(COMPOSE) --profile workspace exec -T core-api python -m dx_core.demo $(@:demo-%=%)

demo: demo-ot demo-lake demo-lineage demo-audit

# GitOps: kéo tag phát hành mới nhất, dựng lại, quay về bản trước nếu không khỏe (thêm --interval để chạy liên tục).
reconcile:
	$(PYTHON) scripts/reconcile.py --ref "tag:v*" --once

seed:
	$(PYTHON) scripts/seed.py --confirm-demo

doctor:
	$(PYTHON) scripts/doctor.py

reuse:
	reuse lint

licenses:
	npm ci
	node scripts/gen_third_party.mjs

third-party: licenses

clean:
	rm -rf dist apps/*/dist coverage playwright-report test-results
