#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# 使用 docker compose 在当前 docker 目录下构建并启动所有服务（带 --build 确保前端会被构建）
docker compose -f docker-compose.yml up --build -d

echo "Services started. Use: docker compose -f docker-compose.yml ps"