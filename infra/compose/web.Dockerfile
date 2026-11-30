# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
FROM node:26.13.1-alpine AS build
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

FROM nginx:1.31.0-alpine
# Bản vá bảo mật Alpine ra sau ngày dựng image nền (libcrypto3, curl, brotli…).
RUN apk upgrade --no-cache
COPY infra/compose/web.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web-dist /usr/share/nginx/html
EXPOSE 80
