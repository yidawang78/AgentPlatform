# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

端边协同智能体调度平台（AGENTPLATFORM / BiSheng），企业级多智能体协作平台。开源、私有化部署，面向智能家居与企业自动化场景。

## 常用命令

### 后端（`src/backend`）

```bash
cd src/backend
uvicorn bisheng.main:app --host 0.0.0.0 --port 7860 --reload   # 开发启动
python -m bisheng.linsight.worker --worker_num 4                  # 启动智讯 Worker
```

后端基于 Python 3.10+ / FastAPI，依赖管理用 `pyproject.toml`（无 requirements.txt）。

### 前端管理平台（`src/frontend/platform`）

```bash
cd src/frontend/platform
npm start          # Vite 开发服务器
npm run build      # 生产构建
npm run format     # Prettier 格式化
```

### 前端客户端（`src/frontend/client`）

```bash
cd src/frontend/client
npm start          # Vite 开发服务器
npm run build      # 生产构建
npm test           # Jest 测试
npm run test:ci    # CI 测试
```

### Docker 部署

```bash
cd docker
./up.sh            # Linux/macOS 一键启动
.\up.ps1           # Windows PowerShell 一键启动
docker compose -f docker-compose.yml up --build -d   # 手动启动
docker compose -f docker-compose.yml logs -f          # 查看日志
docker compose -f docker-compose.yml down -v          # 停止并清理
```

## 架构要点

### 三层结构

```
src/backend/    — Python/FastAPI 后端（API、工作流引擎、27 个业务模块）
src/frontend/   — 两个独立的 React/Vite 前端应用
  platform/     — 管理控制台（知识库、模型、工作流、审计等管理界面）
  client/       — 终端用户智能交互界面（BishengChat）
docker/         — Docker Compose 部署配置及 Nginx 配置
```

### 后端分层（DDD 风格）

```
api/v1/          — REST/WebSocket 端点（26 个路由模块）
api/services/    — 业务服务层（旧过程式模式）
bisheng/
  {module}/
    api/         — FastAPI 路由（新模块，如 knowledge, chat_session, finetune, llm）
    domain/      — 领域模型 + 服务（ORM、DAO、业务逻辑）
  open_endpoints/ — /api/v2 RPC 端点
  core/           — 基础设施（Redis 缓存、DB 会话、MinIO、向量库）
  database/       — SQLModel ORM 数据模型
  graph/          — DAG 执行引擎（工作流节点编排）
  workflow/       — 工作流编排引擎
  processing/     — 数据处理管道
  worker/         — Celery 异步任务队列
bisheng_langchain/ — LangChain 扩展库（14 种对话模型、12 类工具、RAG 管道、GPTs 系统）
```

### API 路由结构

- `/api/v1` — 主业务 API（JWT 认证），覆盖 assistant、chat、flow、knowledge、finetune、llm、workflow、audit、user、linsight 等
- `/api/v2` — 开放 RPC 接口（外部调用），覆盖 chat、knowledge、workflow、llm 等

### 关键外部依赖

- **MySQL 8.0** — 主数据库
- **Redis 7** — 缓存、会话、消息队列、速率限制
- **Milvus** — 向量数据库（语义搜索）
- **Elasticsearch 8.x** — 关键词搜索（BM25）
- **MinIO** — 对象存储（文件、日志、训练数据）
- **Celery** — 异步任务（知识库处理、工作流执行）

### 前端技术栈

- platform：Zustand（状态）、React Query（数据缓存）、TailwindCSS、Radix UI、@xyflow/react（工作流可视化）
- client：Recoil（状态）、React Query、TailwindCSS、Radix UI

## 重要约定

- 项目文档和提示词以中文为主，代码标识符使用英文
- 后端模块正在从旧的面向过程模式（`api/services/`）向 DDD 分层架构迁移（`bisheng/{module}/domain/`），新模块应遵循 DDD 模式
- 模型状态追踪通过 Redis 计数器 + 装饰器实现，每次模型调用自动更新状态
- 知识库使用双向量库架构：每个知识库同时拥有 Milvus 集合和 Elasticsearch 索引
- 微调任务的训练数据存储于 MinIO，通过预签名 URL 共享给远程 SFT-Backend
