# AGENTPLATFORM — Smart Home Platform

<p align="center">
  <a href="./README_CN.md">简体中文</a> |
  <a href="./README.md">English</a> |
</p>

**AGENTPLATFORM** is an open-source, enterprise-grade smart home platform that integrates multi-agent collaboration, conversational interfaces, workflow orchestration, document parsing, and model management. It supports private deployments and industry-specific customization.

---

## ✨ Key Features

- **Multi-agent collaboration & Conversational UI**: Supports multi-session conversation and agent modes suitable for customer support, assistants, and automation. 🔧
- **Workflow orchestration**: Visual or programmatic workflows with parallelism, loops, conditional logic, and human-in-the-loop intervention. 🧩
- **Document & unstructured data parsing**: High-precision OCR, table recognition, layout analysis and knowledge extraction. 📄
- **Enterprise capabilities**: Role-based access control (RBAC), SSO/LDAP support, auditing, monitoring, and scalable deployment options. 🔒
- **Extensibility & integrations**: Integrates with external models, vector stores (e.g., Milvus), search engines (e.g., Elasticsearch), and third-party services. 🔗
- **Green Internet MCP service**: A companion green network management MCP service supports network status queries, device inspection, access policy evaluation, and optimization suggestions in workflows. 🌱

---

## Architecture Overview 🔭

- `src/backend` — Backend services (APIs, workflow engine, model & task management)
- `src/frontend` — Frontend applications (client and admin UI)
- `docker/` — Deployment and compose files for different scenarios

Detailed architecture and flow documentation:

- Backend architecture and startup flow: `src/backend/ARCHITECTURE.md`
- Frontend architecture and runtime flow: `src/frontend/ARCHITECTURE.md`
- Source acceptance, database scripts, and startup script archive: `docs/`

## Tech Stack And Versions

| Module | Stack | Current version / notes |
|---|---|---|
| Backend | Python, FastAPI, SQLModel, Alembic, Celery | `src/backend/pyproject.toml`, Python `>=3.10` |
| Admin UI | React, Vite, TypeScript, Zustand, TailwindCSS | `src/frontend/platform/package.json`, version `2.3.0-beta1` |
| Client UI | React, Vite, TypeScript, Recoil, React Query | `src/frontend/client/package.json`, version `2.2.0` |
| Databases and middleware | MySQL, Redis, Milvus, Elasticsearch, MinIO | Managed by Docker Compose by default |
| Quality checks | GitLab CI, Drone CI, SonarQube, Jest, Pytest | `.gitlab-ci.yml`, `.drone.yml`, `sonar-project.properties` |

---

## Green Internet MCP Service 🌱

A companion green network management MCP service has been developed for this project and published on Gitee:

- Repository: https://gitee.com/akawangyida/green-internet-mcp-service

The service supports green internet workflows and exposes MCP capabilities through SSE transport by default. It uses simulated in-memory data only and does not modify real router, firewall, DNS, or operating system network settings. Available tools include network overview, device listing, device inspection, diagnostics, green access evaluation, policy updates, efficiency optimization, and workflow report generation. It also provides the `green-net://status` and `green-net://policy` MCP resources.

After the service starts, the default SSE endpoint is:

```text
http://127.0.0.1:8000/sse
```

If this project runs in Docker, the MCP client usually needs to connect through the host address:

```json
{
  "mcpServers": {
    "green-network": {
      "type": "sse",
      "name": "green-network",
      "description": "green-network MCP service",
      "url": "http://host.docker.internal:8000/sse",
      "headers": {}
    }
  }
}
```

For installation, startup commands, environment variables, and tests, see the README in the green internet MCP service repository.

---

## Quick Start (Recommended: Docker)

Clone the repository and go to the `docker` directory:

```bash
git clone https://gitee.com/LHR_sid/multiagentbs.git
cd multiagentbs/docker
```

There are two one‑click start scripts in the `docker/` directory (recommended). Detailed run instructions follow:

1. Prerequisites
   - Install and start Docker (or Docker Desktop); make sure Docker Compose v2 is available (`docker compose`).
   - Allocate sufficient resources to Docker (recommended at least 8GB RAM).

2. Run on `Linux / macOS`
   - Make the script executable (first time): `chmod +x ./up.sh`
   - Start:
   ```bash
   ./up.sh
   ```

3. Run on `Windows (PowerShell)`
   - From PowerShell, cd into `docker` and run:
   ```bash
    .\up.ps1
   ```
   - The script now pre-pulls the required base images if they are not already available locally:
     - `python:3.10-slim`
     - `nginx:latest`
     - `node:20-alpine`
     - `mysql:8.0`
     - `redis:7.0.4`

4. Common maintenance commands
   - Check status: `docker compose -f docker-compose.yml ps`
   - Follow logs: `docker compose -f docker-compose.yml logs -f`
   - Stop and remove containers/networks/volumes: `docker compose -f docker-compose.yml down -v`
   - Rebuild and start: `docker compose -f docker-compose.yml up --build -d`

5. Other deployment scenarios
   - Use other compose files directly, e.g.: `docker compose -f docker-compose-office.yml up -d`

6. Troubleshooting tips
   - If `docker compose` is not available, check Docker version or use the older `docker-compose` command.
   - For port conflicts or insufficient resources, adjust Docker resource settings or edit port mappings/volumes in `docker-compose.yml`.

7. Default service ports (for firewall / access)
   - Backend API: 7860
   - Frontend Admin UI: 3001
   - MySQL: 3306
   - Redis: 6379
   - Elasticsearch: 9200 / 9300
   - Milvus: 19530 / 9091
   - MinIO: 9100 / 9101

8. Public tunnel access

   Two tunnel methods are available:

   | Method | Speed | Prerequisites | Use case |
   |--------|-------|---------------|----------|
   | **frp high-speed tunnel** | ★★★★★ | Requires a server with public IP | Long-term stable access (recommended) |
   | Cloudflare Quick Tunnel | ★★☆ | No extra server needed | Quick demos, temporary testing |

   **8a. frp high-speed tunnel (recommended)**

   Based on [frp](https://github.com/fatedier/frp), provides direct TCP tunnel with minimal latency.
   Requires a server with a public IP (e.g., cloud VM).

   **Server setup (run on your public server):**
   ```bash
   # Edit docker/frp/frps.ini first (change the token!)
   docker run -d --name frps --restart always --network host \
     -v /path/to/frps.ini:/etc/frp/frps.ini \
     fatedier/frps
   ```
   Make sure firewall allows ports: `7000, 8080, 8443, 7500`

   **Client start (run locally):**
   ```powershell
   # Windows PowerShell
   cd docker
   .\frp-tunnel.ps1 -FrpsAddr YOUR_SERVER_IP
   ```

   ```bash
   # Linux/macOS
   cd docker
   FRPS_ADDR=YOUR_SERVER_IP bash frp-tunnel.sh
   ```

   Access the platform at `http://YOUR_SERVER_IP:8080`.

   More options:
   ```powershell
   .\frp-tunnel.ps1 -FrpsAddr <IP> -Port 3002           # Custom port
   .\frp-tunnel.ps1 -FrpsAddr <IP> -IncludeBackend      # Also expose backend API
   .\frp-tunnel.ps1 -FrpsAddr <IP> -DryRun              # Preview config only
   ```

   **8b. Cloudflare Quick Tunnel (no server, slower)**

   Uses Cloudflare's global network. No extra server required. May be slow depending on region.

   ```powershell
   cd docker
   .\quick-tunnel.ps1
   ```
   - Forwards to `http://127.0.0.1:3001` by default; use `-Port` for other ports
   - Defaults to QUIC protocol; switch if needed:
   ```powershell
   .\quick-tunnel.ps1 -Protocol quic
   .\quick-tunnel.ps1 -Protocol http2
   ```
   - `-VerifyPublicUrl`：wait for public URL to be reachable
   - `-VerifyApi`：also verify the API endpoint
   - `-MaxTunnelAttempts 3`：retry on failure
   - Manage the tunnel:
   ```powershell
   docker logs agentplatform-public-tunnel --tail 100
   docker stop agentplatform-public-tunnel
   docker rm -f agentplatform-public-tunnel
   ```
   > Quick Tunnel URLs (`https://*.trycloudflare.com`) change on recreation. For stable access, use frp or a Cloudflare Named Tunnel with your own domain.

> The scripts are a convenience wrapper. For advanced customization (volume directory, env vars), set `DOCKER_VOLUME_DIRECTORY` or edit `docker-compose.yml` directly.


Start with Docker Compose :

```bash
docker compose -f docker-compose.yml -p agentplatform up -d
```

Once services are up, open the admin frontend:

- Admin UI: http://<server-ip>:3001

> The repository includes alternative compose files such as `docker-compose-ft.yml` and `docker-compose-office.yml` for different deployment scenarios.

---

## Local Development 🛠️

- Backend is in `src/backend`, built with Python / FastAPI (includes Celery workers). Check `pyproject.toml` and `entrypoint.sh` for details.
- Frontend is in `src/frontend`, built with Vite + React + TypeScript. Run frontend dev server and configure proxy for backend APIs during development.

---

## Version Upgrade Notes

### 2.3.0-beta1

- Added GitLab CI coverage for backend tests, frontend client tests, frontend platform builds, and SonarQube scans.
- Added SonarQube project configuration for sources, tests, coverage reports, and exclusions.
- Set backend Pytest coverage gate to 50% and frontend client Jest global coverage gate to 50%.
- Added the tracked `docs/` directory for source acceptance notes, startup script notes, and database SQL archives.
- Added Alembic offline SQL generation support. The current version SQL archive is `docs/database/2.3.0-beta1/alembic_upgrade_to_head.sql`.
- Release tag and evidence instructions are documented in `docs/release/2.3.0-beta1.md`.

---

If you need additional information or deployment assistance, please refer to the repository documentation or open an Issue.
