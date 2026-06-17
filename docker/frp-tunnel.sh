#!/usr/bin/env bash
set -e

# ── 默认参数 ──────────────────────────────────────────────
PORT="${PORT:-3001}"
FRPS_ADDR="${FRPS_ADDR:-}"
FRPS_PORT="${FRPS_PORT:-7000}"
FRPS_HTTP_PORT="${FRPS_HTTP_PORT:-8080}"
TOKEN="${TOKEN:-}"
FRPC_IMAGE="${FRPC_IMAGE:-fatedier/frpc:latest}"
CONTAINER_NAME="agentplatform-frp-tunnel"
INCLUDE_BACKEND="${INCLUDE_BACKEND:-false}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
NC='\033[0m'

# ── 参数校验 ──────────────────────────────────────────────
if [ -z "$FRPS_ADDR" ]; then
    echo -e "${YELLOW}frp 高速内网穿透 — 需要一台有公网 IP 的服务器运行 frps（服务端）"
    echo ""
    echo "使用前准备:"
    echo "  1. 在公网服务器上部署 frps，参考 docker/frp/frps.ini"
    echo "  2. 确保服务器防火墙放行端口: $FRPS_PORT, $FRPS_HTTP_PORT, 7500"
    echo -e "  3. 配置 docker/frp/frpc.ini 中的 server_addr 和 token${NC}"
    echo ""
    read -rp "请输入 frp 服务器公网 IP: " FRPS_ADDR
    [ -z "$FRPS_ADDR" ] && { echo -e "${RED}未提供 frp 服务器地址${NC}"; exit 1; }
fi

if [ -z "$TOKEN" ]; then
    read -rp "请输入 frp token（与服务端一致）: " TOKEN
    [ -z "$TOKEN" ] && { echo -e "${RED}未提供 token${NC}"; exit 1; }
fi

# ── 检查 Docker ────────────────────────────────────────────
echo -e "${CYAN}>>> 检查 Docker 状态...${NC}"
docker version > /dev/null 2>&1 || { echo -e "${RED}Docker 不可用，请先启动 Docker${NC}"; exit 1; }

# ── 检查本地服务 ───────────────────────────────────────────
LOCAL_URL="http://127.0.0.1:$PORT"
echo -e "${CYAN}>>> 检查本地服务: $LOCAL_URL${NC}"
curl -sf --max-time 10 "$LOCAL_URL" > /dev/null || {
    echo -e "${RED}本地服务不可达 ($LOCAL_URL)，请先启动项目容器${NC}"
    exit 1
}

# ── 拉取 frpc 镜像 ─────────────────────────────────────────
echo -e "${CYAN}>>> 拉取 frpc 镜像: $FRPC_IMAGE${NC}"
docker pull "$FRPC_IMAGE" || {
    echo -e "${YELLOW}拉取失败，尝试国内镜像站...${NC}"
    FRPC_IMAGE="docker.m.daocloud.io/snowdreamtech/frpc"
    docker pull "$FRPC_IMAGE" || { echo -e "${RED}拉取 frpc 镜像失败${NC}"; exit 1; }
}

# ── 生成 frpc 配置 ─────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_DIR="$SCRIPT_DIR/frp"
mkdir -p "$CONFIG_DIR"

cat > "$CONFIG_DIR/frpc.runtime.ini" << INI_EOF
[common]
server_addr = $FRPS_ADDR
server_port = $FRPS_PORT
token = $TOKEN

[agentplatform_frontend]
type = http
local_ip = host.docker.internal
local_port = $PORT
custom_domains = localhost
INI_EOF

if [ "$INCLUDE_BACKEND" = "true" ]; then
    BACKEND_PORT=$((FRPS_HTTP_PORT + 1))
    cat >> "$CONFIG_DIR/frpc.runtime.ini" << INI_EOF

[agentplatform_backend]
type = http
local_ip = host.docker.internal
local_port = 7860
custom_domains = localhost
INI_EOF
fi

# ── 启动 frpc ──────────────────────────────────────────────
echo -e "${CYAN}>>> 停止旧容器...${NC}"
docker rm -f "$CONTAINER_NAME" 2>/dev/null || true

echo -e "${CYAN}>>> 启动 frp 隧道客户端...${NC}"
docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    -v "$CONFIG_DIR/frpc.runtime.ini:/etc/frp/frpc.ini" \
    "$FRPC_IMAGE"

sleep 3

# ── 检查状态 ────────────────────────────────────────────────
echo -e "${CYAN}>>> 检查隧道状态...${NC}"
LOGS=$(docker logs "$CONTAINER_NAME" --tail 20 2>&1 || true)

if echo "$LOGS" | grep -q "start proxy success"; then
    echo ""
    echo -e "${GREEN}=============================================${NC}"
    echo -e "${GREEN}  frp 隧道启动成功！${NC}"
    echo -e "${GREEN}=============================================${NC}"
    echo ""
    echo "  前端地址:  http://${FRPS_ADDR}:${FRPS_HTTP_PORT}"
    if [ "$INCLUDE_BACKEND" = "true" ]; then
        echo "  后端 API:  http://${FRPS_ADDR}:${BACKEND_PORT}"
    fi
    echo "  frp 仪表盘: http://${FRPS_ADDR}:7500"
    echo ""
    echo "常用命令:"
    echo "  docker logs $CONTAINER_NAME --tail 50"
    echo "  docker restart $CONTAINER_NAME"
    echo "  docker rm -f $CONTAINER_NAME"
else
    echo -e "${YELLOW}frp 连接可能有问题，日志:${NC}"
    echo "$LOGS"
    echo ""
    echo "常见问题:"
    echo "  1. 服务器防火墙是否放行端口 $FRPS_PORT, $FRPS_HTTP_PORT"
    echo "  2. frps 服务端是否已启动"
    echo "  3. token 是否与服务端配置一致"
fi
