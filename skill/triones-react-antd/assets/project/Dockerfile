ARG NODE_IMAGE=node:22-alpine
ARG NGINX_IMAGE=nginx:1.27-alpine

FROM ${NODE_IMAGE} AS builder
WORKDIR /app
RUN corepack enable pnpm
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM ${NGINX_IMAGE}
ENV TZ=Asia/Shanghai
# 后端地址，运行时用 -e SERVER_PROXY_PASS=... 覆盖
ENV SERVER_PROXY_PASS=__BACKEND_URL__
# 官方镜像启动时会把 templates/*.template 替换环境变量后写入 conf.d
COPY container/nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
