# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
# Ghim theo digest (OpenSSF Scorecard: Pinned-Dependencies); dependabot đề xuất digest mới.
FROM python:3.13.18-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
ARG SERVICE
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
# upgrade: bản vá bảo mật Debian ra sau ngày dựng image nền (Trivy trong CI báo phần còn lại).
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.lock /app/requirements.lock
COPY packages/platform-kit /app/packages/platform-kit
COPY packages/flowkit /app/packages/flowkit
COPY packages/pii-vn /app/packages/pii-vn
RUN pip install -c /app/requirements.lock /app/packages/platform-kit /app/packages/flowkit /app/packages/pii-vn
ARG SERVICE
COPY services/${SERVICE} /app/services/${SERVICE}
# Sector packs shipped with the release (read by the Workspace API, harmless for Core).
COPY packs /app/packs
RUN pip install -c /app/requirements.lock /app/services/${SERVICE} && useradd --create-home --uid 10001 dx
WORKDIR /app/services/${SERVICE}
USER dx
EXPOSE 8001 8002
