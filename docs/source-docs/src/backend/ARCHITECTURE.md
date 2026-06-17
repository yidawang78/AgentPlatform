# AgentPlatform 后端完整架构文档

**版本**: 2.3.0-beta1  
**更新日期**: 2026-05-26  
**作者**: AI Architecture Team

---

## CodeGraph 校准说明

本文档已按当前 CodeGraph 索引和源码验收命名要求统一为 `AgentPlatform` 口径：

- 后端主程序包：`src/backend/AgentPlatform/`
- LangChain 扩展包：`src/backend/AgentPlatform_langchain/`
- 主要能力边界：`api`、`open_endpoints`、`agent_model`、`chat`、`chat_session`、`workflow`、`knowledge`、`llm`、`mcp_manage`、`linsight`、`worker`、`core`、`common`、`database`
- 关键符号：`AgentPlatformApplication`、`AgentPlatformLLM`、`AgentPlatformAssistant`、`AgentPlatformRAGTool`、`AgentPlatformRetrievalQA`

验收文档统一使用 `AgentPlatform` 命名；如运行脚本或历史代码仍保留旧别名，应以发布分支最终包名为准同步调整。

## 📑 目录

1. [整体架构](#整体架构)
2. [分层架构设计](#分层架构设计)
3. [模块详细说明](#模块详细说明)
4. [启动流程](#启动流程)
5. [关键技术栈](#关键技术栈)
6. [最佳实践](#最佳实践)
7. [开发指南](#开发指南)

---

## 整体架构

### 系统全景图

```
┌─────────────────────────────────────────────────────────────────────┐
│                         前端 (Frontend)                               │
│                  - React/Vite 客户端                                 │
│                  - Nginx Web 服务                                    │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                    ┌────────┴────────┐
                    │                 │
        ┌───────────▼──────────┐  ┌──▼──────────────────┐
        │   HTTP/WebSocket     │  │   RPC 接口          │
        │   /api/v1            │  │   /api/v2           │
        └───────────┬──────────┘  └──┬──────────────────┘
                    │                │
        ┌───────────▼────────────────▼──────────┐
        │        API 路由层 (API Gateway)       │
        │  - JWT 认证                            │
        │  - CORS 中间件                         │
        │  - 错误处理                            │
        │  - 速率限制                            │
        └───────────┬────────────────────────────┘
                    │
        ┌───────────▼────────────────────────────┐
        │        业务服务层 (Services)            │
        ├────────────────────────────────────────┤
        │  ├─ ChatService (聊天/WebSocket)       │
        │  ├─ FlowService (流程/技能)             │
        │  ├─ WorkflowService (工作流编排)       │
        │  ├─ KnowledgeService (知识库/RAG)     │
        │  ├─ AssistantService (AI 助手)        │
        │  ├─ FinetuneService (模型微调)        │
        │  ├─ ComponentService (组件管理)        │
        │  ├─ UserService (用户权限)             │
        │  └─ 其他业务服务...                    │
        └───────────┬────────────────────────────┘
                    │
    ┌───────────────┼───────────────┬──────────────┐
    │               │               │              │
┌───▼────────┐ ┌───▼────────┐ ┌──▼─────────┐ ┌──▼──────────┐
│  Graph     │ │ Processing │ │ Interface  │ │   Worker   │
│  执行引擎  │ │ 数据处理   │ │ 组件注册   │ │ Celery队列 │
└────────────┘ └────────────┘ └────────────┘ └────────────┘
    │
    └──────────────────┬──────────────────────┐
                       │                      │
            ┌──────────▼──────────┐  ┌───────▼───────┐
            │    Database Layer   │  │   Cache & KV  │
            ├─────────────────────┤  ├────────────────┤
            │ - MySQL/PostgreSQL  │  │ - Redis        │
            │ - SQLAlchemy ORM    │  │ - InMemory     │
            │ - 迁移工具          │  │ - 分布式缓存   │
            └─────────────────────┘  └────────────────┘
                       │
            ┌──────────┴──────────┐
            │                     │
    ┌───────▼────────┐   ┌───────▼────────┐
    │ Vector Database│   │   File Storage │
    ├────────────────┤   ├────────────────┤
    │ - Milvus       │   │ - MinIO        │
    │ - Elasticsearch│   │ - S3 Compatible│
    │ - FAISS        │   │ - 文档持久化   │
    └────────────────┘   └────────────────┘
```

---

## 分层架构设计

### 六层模型

```
┌─────────────────────────────────────────────┐
│         第1层：表现层 (Presentation)         │
│  FastAPI 应用、路由、WebSocket、错误处理   │
│  [API 模块]                                  │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│         第2层：应用层 (Application)          │
│  业务服务、聊天管理、会话管理               │
│  [Chat、Chat_session、Services]             │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│         第3层：业务逻辑层 (Domain)           │
│  工作流、知识库、微调、组件处理             │
│  [Workflow、Knowledge、Finetune、Component] │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│         第4层：执行层 (Execution)            │
│  DAG 图执行、数据处理、LLM 调用             │
│  [Graph、Processing、Interface、LLM]        │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│         第5层：基础设施层 (Infrastructure)   │
│  数据库、缓存、向量存储、文件存储           │
│  [Core、Database]                           │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│         第6层：配置/通用层 (Common)          │
│  配置、常量、错误码、通用工具               │
│  [Common、Utils]                            │
└─────────────────────────────────────────────┘
```

---

## 模块详细说明

### 目录结构完整图

```
src/backend/
│
├── AgentPlatform/                    # 主程序包 (核心代码)
│   ├── __init__.py
│   ├── __main__.py            # 命令行入口
│   ├── main.py                # FastAPI 应用入口 ⭐
│   ├── server.py              # 服务器启动配置
│   ├── run_celery.py          # Celery 任务队列入口
│   │
│   ├── api/                   # 🌐 API 路由层 (HTTP 入口)
│   │   ├── router.py          # 主路由器，聚合所有端点
│   │   ├── JWT.py             # JWT 认证配置
│   │   ├── services/          # API 业务服务
│   │   ├── utils.py           # API 工具函数
│   │   └── v1/
│   │       ├── chat.py        # 聊天 API
│   │       ├── flows.py       # 流程 API
│   │       ├── assistant.py   # 助手 API
│   │       ├── component.py   # 组件 API
│   │       ├── workflow.py    # 工作流 API
│   │       ├── knowledge.py   # 知识库 API
│   │       ├── user.py        # 用户 API
│   │       ├── llm.py         # LLM 管理 API
│   │       ├── finetune/      # 微调 API
│   │       └── ... 其他路由
│   │
│   ├── chat/                  # 💬 聊天系统 (实时通信)
│   │   ├── manager.py         # WebSocket 连接管理器 ⭐
│   │   │                      # - 活跃连接池
│   │   │                      # - 消息缓存
│   │   │                      # - 历史管理
│   │   ├── client.py          # 聊天执行逻辑
│   │   ├── handlers.py        # 事件处理器
│   │   ├── config.py          # 聊天配置
│   │   ├── types.py           # 数据结构定义
│   │   ├── clients/
│   │   │   └── workflow_client.py  # 工作流执行客户端
│   │   └── utils.py           # 工具函数
│   │
│   ├── chat_session/          # 🗂️ 会话管理 (聊天历史)
│   │   ├── api/
│   │   │   └── router.py      # 会话查询 API
│   │   └── domain/
│   │       └── chat.py        # 会话服务
│   │
│   ├── common/                # 🔧 通用模块 (跨模块工具)
│   │   ├── __init__.py
│   │   ├── constants.py       # 全局常量
│   │   ├── dependencies.py    # FastAPI 依赖注入
│   │   ├── errcode/           # 错误码定义系统
│   │   │   ├── base.py        # 基础错误类
│   │   │   ├── chat.py        # 聊天错误
│   │   │   ├── flow.py        # 流程错误
│   │   │   └── http_error.py  # HTTP 错误
│   │   ├── models/            # 通用数据模型
│   │   ├── repositories/      # 数据访问对象 (DAO)
│   │   ├── schemas/
│   │   │   └── api.py         # API 响应格式
│   │   ├── services/
│   │   │   └── config_service.py    # 配置管理服务 ⭐
│   │   ├── init_data.py       # 数据库初始化脚本
│   │   └── utils/             # 工具函数
│   │
│   ├── components/            # 🧩 自定义组件 (扩展点)
│   │   ├── custom_components/ # 用户自定义节点
│   │   └── __init__.py
│   │
│   ├── core/                  # 🏗️ 基础设施层 (系统核心)
│   │   ├── __init__.py
│   │   ├── cache/             # 💾 缓存系统
│   │   │   ├── manager.py     # 缓存协调器 (Subject/Observer) ⭐
│   │   │   ├── redis_manager.py   # Redis 连接管理
│   │   │   ├── flow.py        # 流程缓存
│   │   │   ├── utils.py       # 缓存工具
│   │   │   └── __init__.py
│   │   │
│   │   ├── context/           # 🎯 上下文管理 (资源生命周期)
│   │   │   ├── base.py        # 上下文基类
│   │   │   ├── manager.py     # 应用上下文管理器 ⭐
│   │   │   ├── __init__.py    # initialize_app_context() 入口
│   │   │   └── examples.py    # 使用示例
│   │   │
│   │   ├── database/          # 🗄️ 数据库连接
│   │   │   ├── manager.py     # DatabaseManager
│   │   │   ├── session.py     # SQLModel 会话工厂 ⭐
│   │   │   └── __init__.py
│   │   │
│   │   ├── config/            # ⚙️ 配置系统
│   │   │   ├── settings.py    # Settings 模型
│   │   │   └── __init__.py
│   │   │
│   │   ├── logger.py          # 📝 日志配置
│   │   ├── middleware/        # 🔀 中间件
│   │   ├── external/          # 🔗 外部服务
│   │   ├── prompts/           # 📋 提示词管理
│   │   ├── storage/           # 📦 文件存储 (MinIO)
│   │   ├── vectorstore/       # 🔍 向量数据库
│   │   └── ai/                # 🤖 AI 工具
│   │
│   ├── custom/                # ⭐ 自定义节点注册
│   │   ├── customs.py         # 预定义节点库
│   │   └── __init__.py
│   │
│   ├── database/              # 💽 ORM 数据模型 (数据持久化)
│   │   ├── base.py            # 工具函数
│   │   ├── constants.py       # 常量定义
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py        # 👤 用户模型
│   │   │   ├── flow.py        # 🔄 流程模型
│   │   │   ├── flow_version.py        # 版本管理
│   │   │   ├── message.py     # 💬 聊天消息
│   │   │   ├── component.py   # 🧩 组件
│   │   │   ├── assistant.py   # 🤖 助手
│   │   │   ├── knowledge.py   # 📚 知识库
│   │   │   ├── llm_server.py  # 🔌 LLM 配置
│   │   │   ├── role.py        # 👑 角色权限
│   │   │   ├── tag.py         # 🏷️ 标签
│   │   │   ├── finetune_*.py  # 🎓 微调模型
│   │   │   ├── linsight_*.py  # 🧠 智讯模型
│   │   │   ├── mark_task.py   # ✔️ 标记任务
│   │   │   └── ... 其他模型
│   │   └── data/              # 初始化数据 (JSON)
│   │       ├── component.json # 预置组件
│   │       ├── template.json  # 预置模板
│   │       └── ...
│   │
│   ├── field_typing/          # 📊 字段类型系统
│   │   ├── constants.py       # 类型常量
│   │   ├── range_spec.py      # 范围规范
│   │   └── __init__.py
│   │
│   ├── finetune/              # 🎓 模型微调系统
│   │   ├── api/
│   │   │   ├── finetune.py    # 微调作业 API
│   │   │   └── server.py      # 微调服务器 API
│   │   ├── domain/
│   │   │   ├── models/
│   │   │   │   └── finetune.py        # 微调数据模型
│   │   │   └── services/
│   │   │       ├── finetune.py        # 业务逻辑
│   │   │       └── finetune_file.py   # 文件管理
│   │   ├── schemas.py         # 数据验证
│   │   └── utils.py           # 工具函数
│   │
│   ├── graph/                 # 🔀 DAG 执行引擎 (流程编排)
│   │   ├── graph/
│   │   │   ├── base.py        # Graph 基类 ⭐
│   │   │   │                  # - 有向无环图结构
│   │   │   │                  # - 拓扑排序
│   │   │   │                  # - 执行引擎
│   │   │   └── __init__.py
│   │   ├── vertex/
│   │   │   ├── base.py        # Vertex 基类
│   │   │   ├── types.py       # 顶点类型定义
│   │   │   └── __init__.py
│   │   ├── edge/
│   │   │   ├── base.py        # Edge 基类
│   │   │   └── __init__.py
│   │   ├── utils.py           # 图工具函数
│   │   └── __init__.py
│   │
│   ├── interface/             # 🔌 组件接口系统 (类型注册)
│   │   ├── base.py            # LangChainTypeCreator 基类 ⭐
│   │   ├── custom/
│   │   │   └── custom_component.py    # 自定义组件基类
│   │   ├── agents/            # 代理组件
│   │   ├── chains/            # 链组件
│   │   ├── llms/              # LLM 组件
│   │   ├── tools/             # 工具组件
│   │   ├── embeddings/        # 嵌入组件
│   │   ├── vector_store/      # 向量存储组件
│   │   ├── document_loaders/  # 文档加载器
│   │   ├── text_splitters/    # 文本分割器
│   │   ├── output_parsers/    # 输出解析器
│   │   ├── prompts/           # 提示词组件
│   │   ├── retrievers/        # 检索器组件
│   │   ├── memories/          # 记忆模块
│   │   ├── utilities/         # 工具类
│   │   ├── toolkits/          # 工具包
│   │   ├── importing/         # 动态导入机制
│   │   ├── initialize/        # 初始化
│   │   ├── utils.py           # 工具函数
│   │   └── __init__.py
│   │
│   ├── knowledge/             # 📚 知识库与 RAG 系统
│   │   ├── api/
│   │   │   ├── router.py      # 知识库 API
│   │   │   └── endpoints/
│   │   │       ├── knowledge.py       # 知识库管理
│   │   │       └── qa.py              # RAG 查询
│   │   ├── domain/
│   │   │   ├── models/
│   │   │   │   ├── knowledge.py       # 知识库模型
│   │   │   │   └── knowledge_file.py  # 文件模型
│   │   │   └── services/
│   │   │       ├── knowledge.py       # 业务逻辑
│   │   │       ├── chunk.py           # 分块服务
│   │   │       └── embed.py           # 嵌入服务
│   │   ├── rag/               # RAG 实现
│   │   └── utils.py           # 工具函数
│   │
│   ├── linsight/              # 🧠 智讯 AI 工程师助手
│   │   ├── state_message_manager.py   # 状态管理
│   │   ├── task_exec.py       # 任务执行
│   │   ├── worker.py          # 工作者进程
│   │   ├── utils.py           # 工具函数
│   │   └── __init__.py
│   │
│   ├── llm/                   # 🤖 LLM 模型管理
│   │   ├── api/
│   │   │   └── router.py      # LLM API
│   │   ├── domain/
│   │   │   ├── models/
│   │   │   │   └── llm.py     # LLM 模型
│   │   │   └── services/
│   │   │       └── llm.py     # LLM 服务
│   │   ├── const.py           # 常量
│   │   ├── schemas.py         # 验证模式
│   │   └── __init__.py
│   │
│   ├── mcp_manage/            # 🔧 MCP 工具管理
│   │   └── ... MCP 相关实现
│   │
│   ├── open_endpoints/        # 🔓 开放 RPC 接口
│   │   ├── api/
│   │   │   ├── router.py      # 开放接口路由
│   │   │   └── endpoints/
│   │   └── ...
│   │
│   ├── patches/               # 🔨 补丁库
│   │   └── langchain_openai.patch    # LangChain 兼容性补丁
│   │
│   ├── pptx2md/               # 📊 PPT 转 Markdown
│   │   └── ... 转换实现
│   │
│   ├── processing/            # ⚙️ 数据处理模块
│   │   ├── process.py         # 流程处理
│   │   ├── data.py            # 数据处理
│   │   └── adapters/          # 数据适配器
│   │
│   ├── script/                # 📜 脚本工具
│   │   └── ... 脚本集合
│   │
│   ├── services/              # 🔧 业务服务层
│   │   ├── manager.py         # 服务管理器
│   │   ├── utils.py           # 服务工具
│   │   ├── session/           # 会话服务
│   │   ├── task/              # 任务服务
│   │   └── ... 其他服务
│   │
│   ├── share_link/            # 🔗 分享链接系统
│   │   ├── api/
│   │   │   └── router.py      # 分享 API
│   │   └── ...
│   │
│   ├── template/              # 📋 组件模板系统
│   │   ├── frontend_node.py   # 前端节点定义 ⭐
│   │   └── ... 模板相关
│   │
│   ├── utils/                 # 🔧 通用工具库
│   │   ├── logger.py          # 日志工具
│   │   ├── constant.py        # 常量
│   │   ├── decorator.py       # 装饰器
│   │   ├── exception.py       # 异常定义
│   │   └── ... 其他工具
│   │
│   ├── worker/                # ⚙️ Celery 异步任务队列
│   │   ├── main.py            # Celery app 创建 ⭐
│   │   ├── config.py          # Celery 配置
│   │   ├── knowledge/         # 知识库任务
│   │   ├── workflow/          # 工作流任务
│   │   ├── chat/              # 聊天任务
│   │   └── __init__.py
│   │
│   ├── workflow/              # 🔀 工作流编排系统
│   │   ├── api/
│   │   │   └── router.py      # 工作流 API
│   │   ├── domain/
│   │   │   ├── models/
│   │   │   │   └── workflow.py        # 工作流模型
│   │   │   └── services/
│   │   │       └── workflow.py        # 工作流服务
│   │   └── ...
│   │
│   ├── config.yaml            # 📝 主配置文件
│   ├── default_node.yaml      # 📝 预置节点配置
│   ├── initdb_config.yaml     # 📝 数据库初始化配置
│   └── sql.json               # 📝 SQL 脚本
│
├── AgentPlatform_langchain/         # 集成的 LangChain 扩展
│   ├── text_splitter.py       # 文本分割
│   ├── agents/                # Agent 实现
│   ├── chains/                # Chain 实现
│   ├── chat_models/           # Chat 模型
│   ├── embeddings/            # 嵌入模型
│   ├── document_loaders/      # 文档加载
│   ├── vectorstores/          # 向量存储
│   ├── rag/                   # RAG 实现
│   ├── memory/                # 记忆模块
│   └── ...
│
├── fastapi_jwt_auth/          # JWT 认证模块
│   ├── auth_jwt.py            # JWT 实现
│   ├── auth_config.py         # 配置
│   ├── exceptions.py          # 异常
│   └── ...
│
├── test/                      # 📋 测试模块
│   ├── test_api.py            # API 测试
│   ├── test_gpts.py           # GPTS 测试
│   ├── test_llm.py            # LLM 测试
│   ├── test_node.py           # 节点测试
│   ├── test_ws.py             # WebSocket 测试
│   └── ...
│
├── pyproject.toml             # 📦 项目配置 (Python 依赖)
├── entrypoint.sh              # 🚀 启动脚本
├── Dockerfile                 # 🐳 容器镜像
├── base.Dockerfile            # 🐳 基础镜像
├── alembic.ini                # 🗄️ 数据库迁移配置
├── patch_code.sh              # 🔨 补丁应用脚本
└── README.md                  # 📖 说明文档

├── AgentPlatform_langchain/
├── fastapi_jwt_auth/
└── test/
```

---

## 启动流程

### 应用启动完整流程图

```
┌─────────────────────────┐
│   entrypoint.sh         │
│   (bash 脚本)           │
└────────────┬────────────┘
             │
    ┌────────┴────────┐
    │                 │
 ┌──▼───────┐      ┌──▼──────────┐
 │ api 模式 │      │ worker 模式 │
 └──┬───────┘      └──┬──────────┘
    │                 │
    │        ┌────────┴─────────┐
    │        │                  │
    │    ┌───▼──────┐      ┌────▼─────┐
    │    │ Knowledge│      │ Workflow │
    │    │ Celery   │      │ Celery   │
    │    │ Queue    │      │ Queue    │
    │    └──────────┘      └──────────┘
    │
┌───▼─────────────────────────────┐
│   AgentPlatform/main.py               │
│   create_app()                  │
└───┬─────────────────────────────┘
    │
    ├─► FastAPI(settings)
    │   - CORS 中间件
    │   - JWT 认证
    │   - 错误处理
    │
    ├─► lifespan 上下文管理器
    │   ├─► initialize_app_context()
    │   │   └─► 加载基础设施:
    │   │       - DatabaseManager
    │   │       - RedisManager
    │   │       - MinioManager
    │   │       - HttpClientManager
    │   │       - PromptManager
    │   │
    │   ├─► initialize_services()
    │   │   ├─► TaskServiceFactory
    │   │   └─► SessionServiceFactory
    │   │
    │   ├─► setup_llm_caching()
    │   │   └─► 配置 LangChain 缓存
    │   │
    │   └─► init_default_data()
    │       ├─► 创建数据库表
    │       ├─► 初始化默认角色和用户
    │       ├─► 加载预置组件
    │       ├─► 加载预置模板
    │       ├─► 加载预置工具
    │       └─► 初始化数据库配置
    │
    ├─► 挂载 API 路由
    │   ├─► router (/api/v1)
    │   │   ├─► chat
    │   │   ├─► flows
    │   │   ├─► workflow
    │   │   ├─► knowledge
    │   │   ├─► assistant
    │   │   ├─► llm
    │   │   └─► ... 其他路由
    │   │
    │   └─► router_rpc (/api/v2)
    │       ├─► knowledge_rpc
    │       ├─► chat_rpc
    │       ├─► workflow_rpc
    │       └─► ... 其他 RPC
    │
    └─► 设置静态文件服务
        └─► 前端资源
```

### 运行时启动命令

```bash
# API 模式 (前端用户交互)
bash entrypoint.sh api
# 等价于:
# uvicorn AgentPlatform.main:app --host 0.0.0.0 --port 7860 --workers 8

# Worker 模式 (后台任务处理)
bash entrypoint.sh worker
# 启动:
#   1. Celery worker: knowledge_celery 队列 (20 并发, threads 池)
#   2. Celery worker: workflow_celery 队列 (100 并发, threads 池)
#   3. Zhixun worker: 4 个工作进程 (最大并发 5)
```

---

## 关键技术栈

### 核心框架与库

| 组件 | 版本 | 用途 |
|------|------|------|
| **FastAPI** | >=0.120.4 | Web 框架、REST API |
| **Uvicorn** | >=0.38.0 | ASGI 服务器 |
| **Pydantic** | - | 数据验证 |
| **SQLModel** | >=0.0.27 | ORM (SQLAlchemy + Pydantic) |
| **Alembic** | >=1.17.1 | 数据库迁移 |
| **Celery** | >=5.5.3 | 异步任务队列 |
| **Redis** | >=7.0.1 | 缓存和消息队列 |
| **WebSockets** | >=15.0.1 | WebSocket 支持 |
| **Loguru** | >=0.7.3 | 日志管理 |

### AI 和数据处理

| 组件 | 版本 | 用途 |
|------|------|------|
| **LangChain** | >=0.3.23,<0.4.0 | LLM 框架 |
| **LangChain-OpenAI** | >=0.3.16,<0.4.0 | OpenAI 集成 |
| **LangChain-Community** | >=0.3.21,<0.4.0 | 社区集成 |
| **LanGraph** | >=0.3.27,<0.4.0 | 图形编排 |
| **Llama-Index** | >=0.12.52 | 数据索引 |
| **Transformers** | >=4.57.1 | 模型库 |

### 向量数据库和搜索

| 组件 | 用途 |
|------|------|
| **Milvus** | 向量数据库 (配置在 core/vectorstore) |
| **Elasticsearch** | 全文搜索和向量搜索 |
| **Chroma** | 轻量级嵌入式向量数据库 |
| **Weaviate** | 向量搜索引擎 |

### 存储和文件

| 组件 | 用途 |
|------|------|
| **MinIO** | S3 兼容对象存储 |
| **PyMupDF** | PDF 处理 |
| **Python-PPTX** | PowerPoint 处理 |
| **Openpyxl** | Excel 处理 |
| **Beautiful Soup** | HTML/XML 解析 |

### 数据库

| 组件 | 用途 |
|------|------|
| **MySQL** | 主数据库 (默认) |
| **PostgreSQL** | 可选关系数据库 |
| **SQLite** | 本地开发数据库 |
| **asyncpg** | 异步 PostgreSQL 驱动 |
| **PyMySQL** | MySQL 驱动 |

---

## 最佳实践

### 1. 模块间通信

**✅ 正确做法**
```python
# 通过依赖注入获取服务
from AgentPlatform.services.manager import service_manager

# 使用上下文管理获取数据库
from AgentPlatform.core.context import get_context
db_context = get_context('database')
session = await db_context.async_get_instance()

# 使用缓存管理器
from AgentPlatform.core.cache.manager import get_cache_manager
cache = get_cache_manager()
value = cache.get('key')
```

**❌ 避免**
```python
# 直接导入数据库连接
from AgentPlatform.core.database.session import get_db  # ❌ 不好

# 创建全局实例
global_db = get_sync_db_session()  # ❌ 不好
```

### 2. 异步编程规范

**✅ 正确做法**
```python
# API 路由使用 async
@router.get('/data')
async def get_data():
    async with get_async_db_session() as session:
        result = await session.exec(query)
        return result

# 长时间任务发送到 worker
from AgentPlatform.worker.main import AgentPlatform_celery

@AgentPlatform_celery.task
def long_running_task(data):
    # 后台处理
    pass
```

**❌ 避免**
```python
# 混合同步和异步
def get_data():  # ❌ 不是 async
    async_result = await some_async_function()  # ❌ 错误

# 阻塞 I/O 在 API 路由
@router.get('/data')
async def get_data():
    time.sleep(10)  # ❌ 阻塞事件循环
```

### 3. 错误处理

**✅ 正确做法**
```python
from AgentPlatform.common.errcode import FLOW_ERROR_CODE

try:
    # 业务逻辑
    pass
except Exception as e:
    # 使用定义的错误码
    raise FLOW_ERROR_CODE.FLOW_LOAD_FAILED(error=str(e))
```

**❌ 避免**
```python
# 通用异常
try:
    pass
except Exception:
    return {"error": "something went wrong"}  # ❌ 不清晰
```

### 4. 数据库访问

**✅ 正确做法**
```python
# 使用 DAO 模式
from AgentPlatform.database.models.flow import FlowDao

flow = await FlowDao.get_flow_by_id(flow_id)
flows = await FlowDao.get_flows_by_user(user_id)

# 或使用 SQLModel 查询
from AgentPlatform.database.models.flow import Flow
from AgentPlatform.core.database import get_async_db_session

async with get_async_db_session() as session:
    result = await session.exec(select(Flow).where(Flow.id == flow_id))
    flow = result.first()
```

**❌ 避免**
```python
# 原始 SQL
# ❌ SQL 注入风险
result = session.execute(f"SELECT * FROM flow WHERE id = {flow_id}")
```

### 5. 缓存使用

**✅ 正确做法**
```python
from AgentPlatform.core.cache.manager import get_cache_manager

cache = get_cache_manager()

# 获取或计算
value = cache.get('flow:123')
if value is None:
    value = compute_expensive_value()
    cache.set('flow:123', value, ttl=3600)

# 使用观察者模式
cache.attach(my_observer)  # 自动同步
```

**❌ 避免**
```python
# 不检查缓存失效
# 导致数据不一致
```

### 6. 日志记录

**✅ 正确做法**
```python
from loguru import logger

logger.debug("调试信息")
logger.info("普通信息")
logger.warning("警告信息")
logger.error("错误信息", exc_info=True)
```

**❌ 避免**
```python
# print 调试 ❌
print(f"data: {data}")

# 不记录异常 ❌
try:
    pass
except Exception:
    pass  # 无声失败
```

---

## 开发指南

### 添加新的 API 端点

#### 步骤 1: 定义路由处理器

```python
# api/v1/myfeature.py
from fastapi import APIRouter, Depends, HTTPException
from AgentPlatform.common.dependencies.user_deps import get_login_user
from AgentPlatform.common.schemas.api import UnifiedResponseModel

router = APIRouter(prefix='/myfeature', tags=['My Feature'])

@router.get('/{feature_id}')
async def get_feature(
    feature_id: str,
    user: UserPayload = Depends(get_login_user)
) -> UnifiedResponseModel:
    """获取功能"""
    # 业务逻辑
    return UnifiedResponseModel(data={'feature_id': feature_id})
```

#### 步骤 2: 注册路由

```python
# api/router.py
from AgentPlatform.api.v1 import myfeature_router

router.include_router(myfeature_router)
```

### 添加新的数据模型

#### 步骤 1: 定义 SQLModel

```python
# database/models/myfeature.py
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime

class MyFeature(SQLModel, table=True):
    __tablename__ = 'my_feature'
    
    id: str = Field(default_factory=uuid_hex, primary_key=True)
    name: str
    description: Optional[str] = None
    user_id: str = Field(foreign_key='user.id')
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

#### 步骤 2: 创建 DAO

```python
# database/models/myfeature.py (或单独文件)
class MyFeatureDao:
    @staticmethod
    async def create(item: MyFeature) -> MyFeature:
        async with get_async_db_session() as session:
            session.add(item)
            await session.commit()
            await session.refresh(item)
            return item
    
    @staticmethod
    async def get_by_id(feature_id: str) -> Optional[MyFeature]:
        async with get_async_db_session() as session:
            result = await session.exec(
                select(MyFeature).where(MyFeature.id == feature_id)
            )
            return result.first()
```

### 添加后台任务

#### 步骤 1: 定义 Celery 任务

```python
# worker/myfeature.py
from AgentPlatform.worker.main import AgentPlatform_celery
from loguru import logger

@AgentPlatform_celery.task
def process_myfeature(feature_id: str):
    """处理功能任务"""
    try:
        logger.info(f"处理功能: {feature_id}")
        # 业务逻辑
        logger.info("处理完成")
    except Exception as e:
        logger.error(f"处理失败: {e}")
```

#### 步骤 2: 在主模块注册

```python
# worker/__init__.py
from . import myfeature  # 自动注册
```

#### 步骤 3: 发送任务

```python
# 在 API 中调用
from AgentPlatform.worker.myfeature import process_myfeature

@router.post('/myfeature/{feature_id}/process')
async def trigger_process(feature_id: str):
    # 异步发送任务到队列
    process_myfeature.delay(feature_id)
    return {"status": "processing"}
```

### 添加新的组件节点

#### 步骤 1: 实现自定义组件

```python
# components/custom_components/mycomponent.py
from AgentPlatform.interface.custom.custom_component import CustomComponent
from typing import Any

class MyComponent(CustomComponent):
    display_name = "My Component"
    description = "功能描述"
    icon = "icon_name"
    
    def __init__(self):
        super().__init__()
        self.inputs = [
            {"name": "input1", "type": "str", "required": True}
        ]
        self.outputs = [
            {"name": "output", "type": "str"}
        ]
    
    def build(
        self,
        input1: str
    ) -> Any:
        # 组件逻辑
        return {"result": input1.upper()}
```

#### 步骤 2: 注册组件

```python
# custom/customs.py
from components.custom_components.mycomponent import MyComponent

custom_nodes = [
    MyComponent(),
    # 其他组件...
]
```

### 本地开发启动

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或
.venv\Scripts\activate  # Windows

# 2. 安装依赖
pip install -r requirements.txt
# 或
poetry install

# 3. 应用补丁 (如需)
bash patch_code.sh

# 4. 启动 API 服务
bash entrypoint.sh api
# 或直接
uvicorn AgentPlatform.main:app --reload --host 0.0.0.0 --port 7860

# 5. 在另一个终端启动 Worker (如需)
bash entrypoint.sh worker
# 或
python -m AgentPlatform.run_celery

# 6. 访问应用
# API 文档: http://localhost:7860/docs
# ReDoc: http://localhost:7860/redoc
```

---

## 常见问题

### Q1: 如何添加新的 LLM 模型？

**A:** 在 `config.yaml` 的 `llms` 部分添加或通过 API `POST /api/v1/llm` 创建。LLM 配置通过 LangChain 动态加载。

### Q2: 如何调试 WebSocket 连接？

**A:** 开启日志调试模式，查看 `AgentPlatform/core/logger.py` 配置。通过 WebSocket 客户端 (如 Postman) 连接 `ws://localhost:7860/api/v1/chat/{chat_id}`。

### Q3: 如何扩展数据库？

**A:** 
1. 在 `database/models/` 中定义新的 SQLModel
2. 创建迁移文件：`alembic revision --autogenerate -m "message"`
3. 执行迁移：`alembic upgrade head`

### Q4: 性能优化建议？

**A:**
- 启用 Redis 缓存
- 配置 Milvus 向量数据库用于知识库
- 使用 Celery 处理长时间任务
- 配置 Elasticsearch 用于全文搜索
- 增加 uvicorn workers 数量

### Q5: 如何处理生产环境部署？

**A:** 使用提供的 Docker Compose 文件或 Kubernetes 配置。推荐使用 Nginx 反向代理、SSL 证书和监控告警。

---

## 附录

### 重要配置文件

| 文件 | 用途 |
|------|------|
| `config.yaml` | 主配置文件 (YAML 格式) |
| `default_node.yaml` | 预置节点配置 |
| `initdb_config.yaml` | 数据库初始化配置 |
| `pyproject.toml` | Python 项目配置和依赖 |
| `Dockerfile` | 容器镜像构建 |
| `entrypoint.sh` | 启动脚本 |

### 常用系统端口

| 服务 | 端口 | 用途 |
|------|------|------|
| 后端 API | 7860 | HTTP 和 WebSocket |
| 前端 | 3001 | Nginx 静态文件服务 |
| MySQL | 3306 | 数据库 |
| Redis | 6379 | 缓存和消息队列 |
| Milvus | 19530 | 向量数据库 |
| Elasticsearch | 9200 | 搜索引擎 |
| MinIO | 9000 | 对象存储 API |
| MinIO Console | 9001 | 管理前端 |

### 项目统计

- **模块数**: 27 个主模块
- **API 端点**: 50+ 个
- **数据模型**: 30+ 个
- **总代码行数**: ~100,000+

---

## 更新日志

- **2026-04-09**: 初版完整架构文档发布
- 包含所有 27 个核心模块的详细说明
- 添加启动流程、技术栈、最佳实践和开发指南

---

## 参考资源

- [FastAPI 官方文档](https://fastapi.tiangolo.com)
- [LangChain 文档](https://python.langchain.com)
- [SQLModel 文档](https://sqlmodel.tiangolo.com)
- [Celery 文档](https://docs.celeryproject.io)
- [Docker 官方文档](https://docs.docker.com)

---

**文档完成时间**: 2026-04-09  
**维护人**: AI Architecture Team  
**最后更新**: 2026-04-09
