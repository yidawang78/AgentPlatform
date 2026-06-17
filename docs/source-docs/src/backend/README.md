# AgentPlatform 后端代码说明

本文档是源码验收用的后端模块入口说明，基于当前仓库结构和 CodeGraph 索引整理。后端以 FastAPI 为 HTTP/WS 服务入口，围绕智能体、工作流、知识库、模型管理、会话、MCP 工具接入和异步任务构建。

## 目录定位

| 路径 | 作用 |
|---|---|
| `src/backend/AgentPlatform/` | 后端主程序包，包含 API、业务服务、数据库、工作流、知识库、模型管理、任务队列等模块。 |
| `src/backend/AgentPlatform_langchain/` | LangChain 扩展包，包含 RAG、GPT 助手、工具、检索器、向量库、文档加载器和多智能体能力。 |
| `src/backend/test/` | 后端单元测试与集成测试入口。 |
| `src/backend/Dockerfile` | 后端容器构建文件。 |
| `src/backend/entrypoint.sh` | 后端容器启动入口。 |
| `src/backend/alembic.ini` | Alembic 数据库迁移配置。 |
| `src/backend/pyproject.toml` | Python 依赖、测试、覆盖率配置。 |

## 核心模块

| 模块 | 说明 |
|---|---|
| `api/` | `/api/v1` 业务 API 路由和服务实现。 |
| `open_endpoints/` | `/api/v2` 开放 RPC / 外部调用接口。 |
| `agent_model/` | 智能体模型、能力、维度和注册服务。 |
| `chat/`、`chat_session/` | 对话、WebSocket、会话管理和消息处理。 |
| `workflow/`、`graph/` | 工作流编排、DAG 执行、节点运行与状态管理。 |
| `knowledge/` | 知识库、文件解析、RAG 检索与向量库集成。 |
| `llm/` | LLM、Embedding、ASR、TTS、Rerank 等模型包装与管理。 |
| `mcp_manage/` | MCP 服务、工具发现、工具调用和 OpenAPI 转换。 |
| `linsight/` | SOP 任务规划、执行调度和流式进度事件。 |
| `worker/` | Celery 异步任务队列。 |
| `core/`、`common/`、`database/` | 配置、认证、缓存、数据库会话、DAO、错误码和公共基础设施。 |

## 启动方式

开发环境可直接进入后端目录启动：

```bash
cd src/backend
uvicorn AgentPlatform.main:app --host 0.0.0.0 --port 7860 --reload
```

容器环境由 `src/backend/Dockerfile` 构建，入口脚本为 `src/backend/entrypoint.sh`。完整 Docker Compose 启动方式见 `docs/deployment/2.3.0-beta1/startup.md`。

## 测试和覆盖率

后端测试配置维护在 `src/backend/pyproject.toml`：

```bash
cd src/backend
pytest
```

测试会生成 `src/backend/coverage.xml`，并通过 `--cov-fail-under=50` 设置覆盖率门禁。该报告会被 `sonar-project.properties` 中的 `sonar.python.coverage.reportPaths` 引用。

## 相关文档

- `ARCHITECTURE.md`: 后端架构、分层模型、启动流程和开发指南。
- `API_DOCUMENTATION.md`: HTTP/WS API 接口说明。
- `MODULES_ANALYSIS.md`: 后端模块详细分析。
- `AgentPlatform_langchain/README.md`: LangChain 扩展包说明。
- `AgentPlatform/*/README.md`: 各业务模块说明。
