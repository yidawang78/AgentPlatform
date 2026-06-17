# 启动脚本说明 - 2.3.0-beta1

本文件归档 `2.3.0-beta1` 版本的启动和部署入口。

## Docker 一键启动

- Linux/macOS：`docker/up.sh`
- Windows PowerShell：`docker/up.ps1`
- Compose 文件：`docker/docker-compose.yml`

常用命令：

```bash
cd docker
./up.sh
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml logs -f
docker compose -f docker-compose.yml down -v
```

Windows PowerShell：

```powershell
cd docker
.\up.ps1
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml logs -f
docker compose -f docker-compose.yml down -v
```

## 后端入口

- Docker 构建文件：`src/backend/Dockerfile`
- 容器入口脚本：`src/backend/entrypoint.sh`
- 开发启动命令：

```bash
cd src/backend
uvicorn bisheng.main:app --host 0.0.0.0 --port 7860 --reload
```

## 前端入口

- Docker 构建文件：`src/frontend/Dockerfile`
- 管理平台：`src/frontend/platform`
- 客户端：`src/frontend/client`

开发启动命令：

```bash
cd src/frontend/platform
npm start
```

```bash
cd src/frontend/client
npm start
```

## 其它部署场景

- `docker/docker-compose-office.yml`
- `docker/docker-compose-ft.yml`
- `docker/docker-compose-uns.yml`

不同场景的外部依赖、端口和环境变量应以对应 compose 文件为准。
