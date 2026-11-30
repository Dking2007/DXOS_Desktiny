# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
# Ghim theo digest (OpenSSF Scorecard: Pinned-Dependencies); dependabot đề xuất digest mới.
FROM node:22.17.0-alpine@sha256:fc3e945f920b7e3000cd1af86c4ae406ec70c72f328b667baf0f3a8910d69eed AS build
ARG APP
WORKDIR /app
COPY package*.json ./
COPY apps ./apps
# The type check reads the core pack's templates (flow/nodes.test.ts) and the sample plugin's
# manifest (flow/pluginNodes.test.ts); only the build stage needs them.
COPY packs ./packs
COPY examples/plugins ./examples/plugins
RUN npm ci
RUN npm run build --workspace apps/${APP}
RUN cp -R apps/${APP}/dist /web-dist

FROM nginx:1.28.3-alpine@sha256:a8b39bd9cf0f83869a2162827a0caf6137ddf759d50a171451b335cecc87d236
# Bản vá bảo mật Alpine ra sau ngày dựng image nền (libcrypto3, curl, brotli…).
RUN apk upgrade --no-cache
COPY infra/compose/web.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web-dist /usr/share/nginx/html
EXPOSE 80
