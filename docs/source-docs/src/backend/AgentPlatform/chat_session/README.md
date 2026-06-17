# 会话模块

## 概述

会话模块提供聊天会话历史记录的查询能力，供审计系统和 QA 标注功能使用。模块采用 DDD 分层架构：API 层负责 HTTP 请求处理，Domain 层负责业务逻辑。

## 架构

```
chat_session/
  api/router.py       -- FastAPI 路由，暴露 REST 端点
  domain/chat.py      -- ChatSessionService，核心业务逻辑
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/session/chat/history` | 分页查询聊天历史记录 |

**请求参数：**
- `chat_id` (必填) — 会话 ID
- `flow_id` (必填) — 流程 ID
- `id` (可选) — 消息游标，用于分页
- `page_size` (可选，默认 20) — 每页条数

## 核心类

### ChatSessionService

静态方法类，提供 `get_chat_history()` 方法：
1. 校验 chat_id 和 flow_id
2. 通过 MessageSessionDao 查找会话
3. 验证 flow_id 匹配
4. 通过 ChatMessageDao 分页获取消息
5. 补充 userName 和 flowName 后返回

## 依赖

- **数据库**：MessageSessionDao、ChatMessageDao、UserDao
- **Schema**：ChatMessageHistoryResponse、UnifiedResponseModel
- **认证**：通过 `get_login_user` 进行 JWT 鉴权
