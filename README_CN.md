# 端边协同智能体调度平台（Smart Home Platform）

<p align="center">
  <a href="./README_CN.md">简体中文</a> |
  <a href="./README.md">English</a> |
</p>

**端边协同智能体调度平台** 是一个面向企业级场景的开源智能系统，集成多智能体协作、对话式交互、任务编排（Workflow）、文档解析与模型管理等能力，支持私有化部署与定制化扩展，适用于智能家居与企业自动化场景。

---

## ✨ 主要特性

- **多智能体协作与对话**：支持多路会话与 Agent 模式，用于客服、助手与业务自动化。🔧
- **任务编排（Workflow）**：可视化或编程式定义流程，支持并行、循环、条件判断与人工干预（Human-in-the-loop）。🧩
- **文档与非结构化数据解析**：高精度 OCR、表格识别、版式分析与知识抽取能力。📄
- **企业级能力**：角色与权限管理（RBAC）、SSO/LDAP 支持、审计与监控、可扩展部署方案。🔒
- **扩展与集成**：可接入外部模型、向量数据库（如 Milvus）、搜索引擎（如 Elasticsearch）与第三方服务。🔗
- **绿色上网 MCP 服务**：配套开发了绿色网络管理 MCP 服务，可在工作流中进行网络状态查询、设备检查、访问策略评估与优化建议生成。🌱

---

## 架构概览 🔭

- `src/backend` — 后端服务（API、工作流引擎、模型与任务管理）
- `src/frontend` — 前端应用（客户端与管理平台）
- `docker/` — 部署与编排配置（含多种 compose 配置用于不同场景）

详细架构和流程说明：

- 后端架构与启动流程：`src/backend/ARCHITECTURE.md`
- 前端架构与运行流程：`src/frontend/ARCHITECTURE.md`
- 源码验收、数据库脚本、启动脚本归档：`docs/`

## 技术栈与版本

| 模块 | 技术栈 | 当前版本/说明 |
|---|---|---|
| 后端 | Python, FastAPI, SQLModel, Alembic, Celery | `src/backend/pyproject.toml`，Python `>=3.10` |
| 前端管理平台 | React, Vite, TypeScript, Zustand, TailwindCSS | `src/frontend/platform/package.json`，版本 `2.3.0-beta1` |
| 前端客户端 | React, Vite, TypeScript, Recoil, React Query | `src/frontend/client/package.json`，版本 `2.2.0` |
| 数据库与中间件 | MySQL, Redis, Milvus, Elasticsearch, MinIO | Docker Compose 默认编排 |
| 质量检查 | GitLab CI, Drone CI, SonarQube, Jest, Pytest | `.gitlab-ci.yml`、`.drone.yml`、`sonar-project.properties` |

---

## 绿色上网 MCP 服务 🌱

本项目配套开发了一个绿色网络管理 MCP 服务，已公开推送到 Gitee：

- 仓库地址：https://gitee.com/akawangyida/green-internet-mcp-service

该服务用于支撑绿色上网工作流，默认通过 SSE transport 暴露 MCP 能力。服务使用进程内存中的模拟数据，不会修改真实路由器、防火墙、DNS 或操作系统网络配置。当前提供网络概览、设备查询、设备检查、网络诊断、绿色访问评估、策略更新、效能优化和工作流报告等 Tools，并提供 `green-net://status`、`green-net://policy` 两个 MCP resources。

启动服务后，默认 SSE 地址为：

```text
http://127.0.0.1:8000/sse
```

如果本项目运行在 Docker 容器中，MCP 客户端通常需要使用宿主机地址进行连接：

```json
{
  "mcpServers": {
    "green-network": {
      "type": "sse",
      "name": "green-network",
      "description": "green-network MCP 服务",
      "url": "http://host.docker.internal:8000/sse",
      "headers": {}
    }
  }
}
```

服务安装、启动、环境变量和测试方式请参考绿色上网 MCP 服务仓库中的 README。

---

## 快速开始（推荐 Docker 部署）🐳

克隆仓库并进入 `docker` 目录：

```bash
git clone https://gitee.com/LHR_sid/multiagentbs.git
cd multiagentbs/docker
```

在 `docker/` 目录下提供两个一键启动脚本（推荐使用），下面是详细的运行说明：

1. 准备工作
   - 安装并启动 Docker（或 Docker Desktop），确保使用 Docker Compose v2（`docker compose` 命令可用）。
   - 建议为 Docker 分配至少 14GB 内存以保证服务稳定运行。
   - 初次运行需要连接VPN下载

2. 在 `Linux / macOS` 上运行
   - 首次执行：赋予可执行权限：`chmod +x ./up.sh`
   - 启动：
   ```bash
   ./up.sh
   ```

3. 在 `Windows（PowerShell）`上运行
   - 在 PowerShell 中进入 `docker` 目录并运行：
   ```bash
   .\up.ps1
   ```
   - 启动脚本会在构建前自动预拉取以下基础镜像（如果本地不存在）：
     - `python:3.10-slim`
     - `nginx:latest`
     - `node:20-alpine`
     - `mysql:8.0`
     - `redis:7.0.4`

4. 常用运维命令
   - 查看运行状态：`docker compose -f docker-compose.yml ps`
   - 查看实时日志：`docker compose -f docker-compose.yml logs -f`
   - 停止并移除容器/网络/卷：`docker compose -f docker-compose.yml down -v`
   - 强制重建并启动：`docker compose -f docker-compose.yml up --build -d`

5. 使用其它部署场景
   - 仓库中还有 `docker-compose-office.yml`、`docker-compose-ft.yml` 等场景文件，直接运行对应命令即可：
     - `docker compose -f docker-compose-office.yml up -d`

6. 常见问题提示
   - 如果提示 `docker compose` 未找到，请确认 Docker 版本或使用 `docker-compose`（旧方式）。
   - 如果端口冲突或资源不足，调整 Docker 资源或修改 `docker-compose.yml` 的映射端口/卷配置。

7. 默认服务端口（用于访问/开放防火墙）
   - 后端 API: 7860
   - 前端 Admin UI: 3001
   - MySQL: 3306
   - Redis: 6379
   - Elasticsearch: 9200 / 9300
   - Milvus: 19530 / 9091
   - MinIO: 9100 (minio) / 9101 (console)

8. 公网隧道访问

   平台提供两种公网隧道方案，按需选择：

   | 方案 | 速度 | 前置条件 | 适用场景 |
   |------|------|----------|----------|
   | **frp 高速穿透** | ★★★★★ | 需一台公网 IP 服务器 | 长期稳定、高速访问（推荐） |
   | Cloudflare Quick Tunnel | ★★☆ | 无需额外服务器 | 临时演示、快速测试 |

   **8a. frp 高速内网穿透（推荐）**

   基于 [frp](https://github.com/fatedier/frp) 的直连隧道，国内访问速度远超 Cloudflare。
   需要一台有公网 IP 的服务器（如阿里云/腾讯云轻量服务器）。

   **服务端部署（在公网服务器上执行）：**
   ```bash
   # 参考 docker/frp/frps.ini 修改配置（务必修改 token）
   docker run -d --name frps --restart always --network host \
     -v /path/to/frps.ini:/etc/frp/frps.ini \
     fatedier/frps
   ```
   确保服务器防火墙放行端口：`7000, 8080, 8443, 7500`

   **客户端启动（在本地项目中执行）：**
   ```powershell
   # Windows PowerShell
   cd docker
   .\frp-tunnel.ps1 -FrpsAddr 你的服务器IP

   # 或通过环境变量
   $env:FRPS_ADDR="你的服务器IP"; .\frp-tunnel.ps1
   ```

   ```bash
   # Linux/macOS
   cd docker
   FRPS_ADDR=你的服务器IP bash frp-tunnel.sh
   ```

   启动后访问 `http://你的服务器IP:8080` 即可使用平台。

   更多选项：
   ```powershell
   .\frp-tunnel.ps1 -FrpsAddr <IP> -Port 3002           # 自定义端口
   .\frp-tunnel.ps1 -FrpsAddr <IP> -IncludeBackend      # 同时暴露后端 API
   .\frp-tunnel.ps1 -FrpsAddr <IP> -DryRun              # 预览配置不执行
   ```

   **8b. Cloudflare Quick Tunnel（免服务器，速度较慢）**

   无需额外服务器，依赖 Cloudflare 全球网络，适合临时演示。国内访问可能较慢。

   ```powershell
   cd docker
   .\quick-tunnel.ps1
   ```
   - 默认转发到 `http://127.0.0.1:3001`，通过 `-Port` 指定其他端口
   - 默认使用 QUIC 协议；如遇网络兼容问题可切换：
   ```powershell
   .\quick-tunnel.ps1 -Protocol quic
   .\quick-tunnel.ps1 -Protocol http2
   ```
   - `-VerifyPublicUrl`：等待公网地址可访问后再返回
   - `-VerifyApi`：额外验证 API 端点是否正常
   - `-MaxTunnelAttempts 3`：失败时自动重试
   - 查看/管理隧道：
   ```powershell
   docker logs agentplatform-public-tunnel --tail 100
   docker stop agentplatform-public-tunnel
   docker rm -f agentplatform-public-tunnel
   ```
   > Quick Tunnel 地址格式为 `https://*.trycloudflare.com`，重建会变化，仅适合临时使用。

> 脚本仅做快捷启动，更多自定义配置（如数据卷目录、环境变量）可通过设置环境变量 `DOCKER_VOLUME_DIRECTORY` 或直接编辑 `docker-compose.yml`。


使用 Docker Compose 启动（示例）：

```bash
docker compose -f docker-compose.yml -p agentplatform up -d
```

服务启动后，请在浏览器中访问管理前端（示例）：

- 管理前端: http://<服务器IP>:3001

> 仓库包含 `docker-compose-ft.yml`、`docker-compose-office.yml` 等用于不同部署场景的配置文件，按需选择。

---

## 本地开发 🛠️

- 后端位于 `src/backend`，基于 Python / FastAPI（含 Celery 等组件），参考 `pyproject.toml` 与 `entrypoint.sh`。
- 前端位于 `src/frontend`，使用 Vite + React + TypeScript，开发时可运行前端 dev server 并代理后端 API。

---

## 版本升级说明

### 2.3.0-beta1

- 增加 GitLab CI 配置，覆盖后端单元测试、前端 client 单元测试、前端 platform 构建和 SonarQube 扫描。
- 增加 SonarQube 项目配置，统一声明源码、测试、覆盖率报告和排除规则。
- 后端 Pytest 覆盖率门禁设置为 50%，前端 client Jest 全局覆盖率门禁设置为 50%。
- 增加 `docs/` 受控文档目录，归档源码验收说明、启动脚本说明和数据库 SQL。
- 增加 Alembic 离线 SQL 导出能力，当前版本 SQL 归档在 `docs/database/2.3.0-beta1/alembic_upgrade_to_head.sql`。
- 发布 tag 和取证说明见 `docs/release/2.3.0-beta1.md`。

---

如需更多说明或部署帮助，请参阅仓库中的文档或提交 Issue。
