# AgentPlatform 异步任务模块

`worker/` 负责承载后端耗时任务和后台任务，主要基于 Celery 执行知识库处理、工作流回调、文件解析和数据重建等异步流程。

## 模块职责

| 路径 | 说明 |
|---|---|
| `main.py` | Celery 应用创建与 worker 入口。 |
| `config.py` | Celery 队列、broker、backend 和序列化配置。 |
| `knowledge/` | 知识库文件解析、QA 插入、知识库重建和文件删除任务。 |
| `workflow/` | 工作流异步任务、Redis 回调和执行状态同步。 |
| `test/` | worker 相关测试或验证脚本。 |

## 典型任务

- 上传文件后的异步解析、切分、向量化和状态回写。
- 知识库重建、QA 数据更新和批量删除。
- 工作流执行中的异步回调和结果通知。
- 与 Redis、数据库、MinIO、Milvus/Elasticsearch 等后端基础设施协同。

## 启动方式

开发或验证环境可在后端目录启动 Celery worker：

```bash
cd src/backend
python -m AgentPlatform.run_celery
```

生产环境通常由容器入口脚本或编排系统启动，具体命令以 `src/backend/entrypoint.sh` 和 `docker/` 下的 Compose 配置为准。

## 维护要求

- 新增异步任务时，应明确任务所在队列、入参结构、幂等性和失败重试策略。
- 涉及知识库或工作流状态变更的任务，需要同步更新数据库状态和缓存状态。
- 长耗时任务应避免阻塞 API 请求线程，通过任务 ID 或 WebSocket/回调返回执行进度。
