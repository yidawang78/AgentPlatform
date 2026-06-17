# 智讯模块（Linsight）

## 概述

智讯（Linsight）是多智能体任务编排系统的执行后端，实现了一个基于 Redis 队列 + 多进程 Worker 的异步任务调度引擎。用户通过 REST/SSE API 提交问题与 SOP（标准操作流程），系统自动分解为任务树并逐步执行，支持工具调用、用户交互式输入、文件处理，实时推送事件到前端。

## 架构

```
  REST API ──→ LinsightQueue (Redis List) ──→ ScheduleCenterProcess (多进程 Worker)
                                                    │
                                                    ▼
                                           LinsightWorkflowTask
                                                    │
                                    ┌───────────────┼───────────────┐
                                    │               │               │
                           StateMessageManager  LinsightAgent   Utils（文件操作）
                                    │               │
                               Redis KV        LangChain Agent
                                    │          + 工具调用
                           WebSocket/SSE 消费者
```

## 文件结构

```
linsight/
  worker.py                  -- 多进程调度器：Redis 队列 + 进程池
  task_exec.py               -- 核心任务编排器 LinsightWorkflowTask
  state_message_manager.py   -- Redis 状态和消息队列管理
  utils.py                   -- 文件处理、启动恢复、步骤增强
```

## 核心组件

### LinsightQueue

基于 Redis List 的 FIFO 消息队列：
- `put()` — RPUSH 入队
- `get_wait()` — BLPOP 阻塞等待
- `get_nowait()` — LPOP 非阻塞
- `remove()` — LREM 移除（用于取消任务）

### ScheduleCenterProcess

多进程 Worker 管理器：
- 每个进程独立运行 asyncio 事件循环
- 通过 `Semaphore` 控制并发数（默认最大 32）
- 启动时自动清理残留的不完整任务
- 支持 `--worker_num` 和 `--max_concurrency` 参数

### LinsightWorkflowTask

单个会话版本的任务执行器：
1. 检查会话不重复执行（幂等守卫）
2. 启动终止监控（轮询 DB/Redis 检查取消信号）
3. 从 MinIO 下载用户上传的文件
4. 实例化 LLM + 加载工具，创建 LinsightAgent
5. 生成任务树（从 SOP）
6. 执行任务（支持用户交互式输入暂停/继续）
7. 上传结果文件到 MinIO，更新会话状态

### LinsightStateMessageManager

Redis 状态和事件管理：
- 会话版本信息缓存（1 小时 TTL）
- 任务状态持久化（双写 DB + Redis）
- 消息事件推送（RPUSH），供 WebSocket/SSE 消费
- 支持 9 种事件类型（TASK_START、TASK_GENERATE、EXEC_STEP 等）

## 事件类型

| 事件 | 说明 |
|------|------|
| TASK_START | 任务开始 |
| TASK_GENERATE | 任务树生成 |
| TASK_STATUS_UPDATE | 任务状态更新 |
| USER_INPUT | 需要用户输入 |
| USER_INPUT_COMPLETED | 用户输入完成 |
| TASK_EXECUTE_STEP | 执行步骤 |
| TASK_END | 任务结束 |
| ERROR_MESSAGE | 错误消息 |
| FINAL_RESULT | 最终结果 |
| TASK_TERMINATED | 任务被终止 |

## 依赖

- **缓存**：Redis（队列、状态缓存、消息推送）
- **存储**：MinIO（文件上传下载）
- **数据库**：MySQL（LinsightSessionVersion, LinsightExecuteTask）
- **AI**：AgentPlatform_langchain.linsight（LinsightAgent 智能体）
- **LLM**：AgentPlatform.llm（AgentPlatformLLM 模型包装器）
- **工具**：AgentPlatform.api.services.tool（代码解释器等工具）

## 启动方式

```bash
python -m AgentPlatform.linsight.worker --worker_num 4 --max_concurrency 32
```
