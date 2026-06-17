# docker 一键启动说明

在 `docker/` 目录下，已提供两个一键启动脚本：

- Linux / macOS: `./up.sh` （请先 `chmod +x up.sh`）
- Windows (PowerShell): `./up.ps1`

脚本会执行：

    docker compose -f docker-compose.yml up --build -d

注意：请先确保 Docker Desktop / Docker 引擎已启动。

如果你更喜欢手动执行，可直接在仓库根目录运行：

    docker compose -f docker/docker-compose.yml up --build -d

这会在 `up` 时先构建有 `build` 配置的服务（例如 frontend），然后后台启动容器。