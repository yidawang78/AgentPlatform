# 知识库模块

## 概述

知识库管理系统，提供文档知识库和 QA 知识库的创建、管理、存储和检索能力。底层使用 Milvus（向量语义搜索）和 Elasticsearch（关键词 BM25 搜索）双向量库架构。模块正在从旧的面向过程模式向 DDD 分层架构迁移。

## 架构

```
knowledge/
  api/
    router.py         -- 导出 knowledge_router 和 qa_router
    dependencies.py   -- FastAPI Depends：DI 注入工厂
    endpoints/
      knowledge.py    -- 知识库 REST API（/knowledge）
      qa.py           -- QA 相关端点（/qa）
  domain/
    models/           -- SQLModel ORM + DAO
      knowledge.py    -- KnowledgeBase、KnowledgeDao、枚举
      knowledge_file.py -- KnowledgeFile、QAKnowledge、DAO
    services/
      knowledge_service.py       -- 元数据字段管理 + 向量库同步
      knowledge_file_service.py  -- 文件元数据 CRUD + Milvus/ES 同步
    repositories/     -- DDD Repository 模式
      interfaces/     -- 抽象接口
      implementations/ -- 实现类
    schemas/          -- Pydantic 请求/响应模型
    knowledge_rag.py  -- 向量库初始化工厂
    utils.py          -- 时间解析、类型转换
  rag/
    milvus_factory.py        -- Milvus 向量库工厂
    elasticsearch_factory.py -- ES 向量库工厂
```

## API 端点

### 知识库（`/api/v1/knowledge`）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/upload` | 上传文件到临时存储 |
| POST | `/upload/{knowledge_id}` | 上传文件到指定知识库（含去重） |
| POST | `/preview` | 文件切片预览 |
| GET | `/preview/status` | 预览状态查询 |
| POST | `/process` | 处理文件（解析→切片→向量化→入库） |
| POST | `/process/rebuild` | 重建文件处理 |
| POST | `/create` | 创建知识库 |
| POST | `/copy` | 复制知识库 |
| GET | `/` | 知识库列表 |
| GET | `/info` | 知识库详情 |
| PUT | `/` | 更新知识库 |
| DELETE | `/` | 删除知识库 |
| GET | `/file_list/{knowledge_id}` | 按知识库查文件列表 |
| GET | `/status` | 知识库状态检查（是否需要重建） |
| POST | `/update_knowledge` | 更新嵌入模型并触发重建 |
| POST | `/add_metadata_fields` | 添加自定义元数据字段 |
| PUT | `/update_metadata_fields` | 重命名元数据字段 |
| DELETE | `/delete_metadata_fields` | 删除元数据字段 |
| PUT | `/file/user_metadata` | 修改文件用户元数据 |
| GET | `/file/info/{file_id}` | 文件详情 |

### QA（`/api/v1/qa`）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/keyword` | ES 关键词检索 |
| POST | `/chunk` | 原始文件切片检索 |

## 知识库类型

- `NORMAL(0)` — 文档知识库
- `QA(1)` — QA 问答知识库
- `PRIVATE(2)` — 个人工作区

## 核心设计

- **双向量库**：每个知识库同时使用 Milvus（语义搜索）和 Elasticsearch（关键词搜索）
- **元数据管理**：支持自定义元数据字段（STRING/NUMBER/TIME），变更自动传播到两个向量库
- **权限控制**：通过 `AccessType.KNOWLEDGE` 和 `AccessType.KNOWLEDGE_WRITE` 实现基于角色的访问控制
- **异步处理**：文件解析和向量化通过 Celery worker 异步执行

## 依赖

- **向量库**：Milvus、Elasticsearch
- **存储**：MinIO（文件对象存储）
- **数据库**：MySQL（SQLModel ORM）
- **任务队列**：Celery（异步文件处理）
- **认证**：JWT 鉴权
