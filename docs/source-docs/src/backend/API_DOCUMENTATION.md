# AgentPlatform 后端 API 文档

## 1. 概述

本文件汇总了 AgentPlatform 后端的全部 HTTP/WS API 接口，包括：
- `/api/v1`：主业务 API
- `/api/v2`：开放 RPC / 外部调用接口

API 文档基于 `src/backend/AgentPlatform/api/router.py` 和 `src/backend/AgentPlatform/open_endpoints/api/router.py` 的路由定义。

## 2. API 基本信息

- 后端基础 URL：`http://<host>:7860`
- 主 API 前缀：`/api/v1`
- 开放 RPC 前缀：`/api/v2`
- 认证方式：JWT（FastAPI JWT Auth）
- 常用响应格式：`UnifiedResponseModel`
- WebSocket 支持：聊天和工作流实时流式接口

### 通用认证说明

- 普通业务接口通常需要 `Authorization: Bearer <token>` 或内部 JWT 认证。
- WebSocket 连接通过 `Authorize` JWT 认证头或查询参数验证。

## 3. `/api/v1` 模块与接口

### 3.1 Assistant

`/api/v1/assistant`

- `GET /assistant/` - 获取助手列表
- `GET /assistant/info/{assistant_id}` - 获取助手详情
- `POST /assistant/delete` - 删除助手
- `POST /assistant/` - 创建助手
- `PUT /assistant/` - 更新助手
- `POST /assistant/status` - 更新助手上线状态
- `POST /assistant/auto/task` - 创建自动优化任务
- `GET /assistant/auto` - 获取自动优化结果（流式返回）
- `POST /assistant/prompt` - 生成提示词或相关配置
- `POST /assistant/flow` - 关联流程
- `POST /assistant/tool` - 绑定工具
- `WEBSOCKET /assistant/chat/{assistant_id}` - 助手聊天实时接口
- `GET /assistant/tool_list` - 获取工具列表
- `POST /assistant/tool/config` - 获取工具配置
- `POST /assistant/tool_schema` - 读取工具 schema
- `POST /assistant/mcp/tool_schema` - MCP 工具 schema
- `POST /assistant/mcp/tool_test` - MCP 工具测试
- `POST /assistant/mcp/refresh` - 刷新 MCP 工具
- `POST /assistant/tool_list` - 新增工具列表项
- `PUT /assistant/tool_list` - 更新工具列表项
- `DELETE /assistant/tool_list` - 删除工具列表项
- `POST /assistant/tool_test` - 工具测试请求

### 3.2 Audit

`/api/v1/audit`

- `GET /audit/` - 获取审计日志
- `GET /audit/operators` - 获取操作用户列表
- `GET /audit/session` - 获取审计会话数据
- `GET /audit/session/export` - 导出会话记录
- `GET /audit/session/export/data` - 获取导出数据

### 3.3 Chat

`/api/v1`

- `POST /chat/completions` - 聊天补全接口（SSE 流式返回）
- `GET /chat/app/list` - 获取 App 聊天列表
- `GET /chat/history` - 获取聊天历史
- `GET /chat/info` - 获取会话详情
- `POST /chat/conversation/rename` - 重命名会话
- `POST /chat/conversation/copy` - 复制会话
- `DELETE /chat/{chat_id}` - 删除会话
- `POST /chat/message` - 发送聊天消息
- `PUT /chat/message/{message_id}` - 更新消息
- `DELETE /chat/message/{message_id}` - 删除消息
- `POST /liked` - 记录点赞/点踩
- `POST /chat/copied` - 记录复制操作
- `POST /chat/comment` - 提交评论
- `GET /chat/list` - 聊天列表
- `GET /chat/online` - 查询在线状态
- `WEBSOCKET /chat/{flow_id}` - 聊天实时 WebSocket 接口
- `POST /build/init/{flow_id}` - 初始化构建
- `GET /build/{flow_id}/status` - 获取构建状态
- `GET /build/stream/{flow_id}` - 构建流式输出

### 3.4 Component

`/api/v1/component`

- `GET /component/` - 查询组件列表
- `POST /component/` - 新增组件
- `PATCH /component/` - 更新组件
- `DELETE /component/` - 删除组件
- `POST /component/custom_component` - 上报自定义组件
- `POST /component/custom_component/reload` - 重新加载自定义组件
- `POST /component/custom_component/update` - 更新自定义组件

### 3.5 Dataset

`/api/v1/dataset`

- `GET /dataset/list` - 获取数据集列表
- `POST /dataset/create` - 创建数据集
- `DELETE /dataset/del` - 删除数据集

### 3.6 Base Endpoints

`/api/v1`

- `GET /all` - 获取所有可用节点/接口信息
- `GET /env` - 获取当前环境信息
- `GET /config` - 读取系统配置
- `POST /config/save` - 保存系统配置
- `GET /web/config` - 获取 web 配置
- `POST /web/config` - 保存 web 配置
- `POST /process/{flow_id}` - 按流程 ID 处理请求
- `POST /predict/{flow_id}` - 预测调用（已注释/备用）
- `POST /process` - 通用流程处理
- `POST /upload/icon` - 上传图标
- `POST /upload/workflow/{workflow_id}` - 上传工作流文件
- `POST /upload/{flow_id}` - 上传流程文件
- `GET /download` - 下载文件
- `GET /version` - 获取后端版本

### 3.7 Evaluation

`/api/v1/evaluation`

- `GET /evaluation/` - 查询评估任务列表
- `POST /evaluation/` - 创建评估任务
- `DELETE /evaluation/{evaluation_id}` - 删除评估任务
- `GET /evaluation/result/file/download` - 下载评估结果文件
- `POST /evaluation/{evaluation_id}/process` - 处理评估任务

### 3.8 Flows

`/api/v1/flows`

- `POST /flows/` - 创建流程
- `GET /flows/versions` - 获取版本列表
- `POST /flows/versions` - 创建版本
- `PUT /flows/versions/{version_id}` - 更新版本
- `DELETE /flows/versions/{version_id}` - 删除版本
- `GET /flows/versions/{version_id}` - 查询版本详情
- `POST /flows/change_version` - 切换版本
- `GET /flows/` - 查询流程列表
- `GET /flows/{flow_id}` - 获取流程详情
- `PATCH /flows/{flow_id}` - 更新流程
- `DELETE /flows/{flow_id}` - 删除流程
- `GET /flows/download/` - 下载流程
- `POST /flows/compare` - 流程对比
- `GET /flows/compare/stream` - 流程对比流式输出

### 3.9 Invite Code

`/api/v1/invite`

- `POST /invite/code` - 生成邀请码
- `POST /invite/bind` - 绑定邀请码
- `GET /invite/code` - 查询邀请码

### 3.10 Zhixun

`/api/v1/linsight`

- `POST /linsight/workbench/upload-file` - 上传文件
- `POST /linsight/workbench/file-parsing-status` - 查询文件解析状态
- `POST /linsight/workbench/submit` - 提交工单
- `POST /linsight/workbench/generate-sop` - 生成 SOP
- `POST /linsight/workbench/sop-modify` - 修改 SOP
- `POST /linsight/workbench/start-execute` - 启动执行
- `POST /linsight/workbench/user-input` - 提交用户输入
- `POST /linsight/workbench/submit-feedback` - 提交反馈
- `POST /linsight/workbench/terminate-execute` - 终止执行
- `GET /linsight/workbench/session-version-list` - 获取会话版本列表
- `GET /linsight/workbench/execute-task-detail` - 查询任务执行详情
- `WEBSOCKET /linsight/workbench/task-message-stream` - 任务消息流
- `POST /linsight/workbench/batch-download-files` - 批量下载文件
- `GET /linsight/workbench/queue-status` - 查询队列状态
- `POST /linsight/workbench/download-md-to-pdf-or-docx` - 导出文档
- `POST /linsight/sop/add` - 新增 SOP
- `POST /linsight/sop/update` - 更新 SOP
- `GET /linsight/sop/list` - 查询 SOP 列表
- `GET /linsight/sop/record` - 查询 SOP 记录
- `POST /linsight/sop/record/sync` - 同步 SOP 记录
- `POST /linsight/sop/upload` - 上传 SOP
- `DELETE /linsight/sop/remove` - 删除 SOP
- `GET /linsight/sop/showcase` - 展示列表
- `POST /linsight/sop/showcase` - 生成展示
- `GET /linsight/sop/showcase/result` - 获取展示结果
- `POST /linsight/integrated-execute` - 一体化执行

### 3.11 Mark Task

`/api/v1/mark`

- `GET /mark/list` - 标记任务列表
- `GET /mark/get_status` - 获取标记状态
- `POST /mark/create_task` - 创建标记任务
- `GET /mark/get_user` - 查询参与用户
- `POST /mark/mark` - 标记任务数据
- `GET /mark/get_record` - 查询标记记录
- `GET /mark/next` - 获取下一条任务
- `DELETE /mark/del` - 删除标记任务

### 3.12 Report

`/api/v1/report`

- `POST /report/callback` - 报告回调接口
- `GET /report/report_temp` - 获取报告模板

### 3.13 Skill Center

`/api/v1/skill`

- `POST /skill/template/create` - 创建技能模板
- `GET /skill/template` - 获取模板列表
- `POST /skill/template/{id}` - 更新技能模板
- `DELETE /skill/template/{id}` - 删除技能模板

### 3.14 Tag

`/api/v1/tag`

- `GET /tag/` - 查询标签列表
- `POST /tag/` - 创建标签
- `PUT /tag/` - 更新标签
- `DELETE /tag/` - 删除标签
- `POST /tag/link` - 关联标签
- `DELETE /tag/link` - 取消标签关联
- `GET /tag/home` - 首页标签
- `POST /tag/home` - 设置首页标签

### 3.15 Tool

`/api/v1/tool`

- `GET /tool/linsight/preset` - 获取智讯预置工具列表
- `GET /tool/manage` - 获取工具管理列表

### 3.16 User

`/api/v1`

- `POST /user/regist` - 用户注册
- `POST /user/sso` - 单点登录
- `POST /user/login` - 用户登录
- `GET /user/admin` - 获取管理员信息
- `GET /user/info` - 获取当前用户信息
- `POST /user/logout` - 用户登出
- `GET /user/list` - 列出用户
- `POST /user/update` - 更新用户
- `POST /role/add` - 新增角色
- `PATCH /role/{role_id}` - 更新角色
- `GET /role/list` - 查询角色列表
- `DELETE /role/{role_id}` - 删除角色
- `POST /user/role_add` - 添加用户角色
- `GET /user/role` - 查询用户角色
- `POST /role_access/refresh` - 刷新权限
- `GET /role_access/list` - 权限列表
- `GET /user/get_captcha` - 获取验证码
- `GET /user/public_key` - 获取公钥
- `POST /user/reset_password` - 重置密码
- `POST /user/change_password` - 修改密码（登录状态）
- `POST /user/change_password_public` - 修改密码（公开接口）
- `GET /user/mark` - 用户标记信息
- `POST /user/create` - 创建用户

### 3.17 Group

`/api/v1/group`

- `GET /group/list` - 分组列表
- `POST /group/create` - 创建分组
- `PUT /group/create` - 更新分组
- `DELETE /group/create` - 删除分组
- `POST /group/set_user_group` - 设置用户分组
- `GET /group/get_user_group` - 获取用户分组
- `GET /group/get_group_user` - 获取分组用户
- `POST /group/set_group_admin` - 设置分组管理员
- `POST /group/set_update_user` - 设置更新用户
- `GET /group/get_group_resources` - 获取分组资源
- `GET /group/roles` - 角色列表
- `GET /group/manage/resources` - 管理资源列表

### 3.18 Validate

`/api/v1/validate`

- `POST /validate/code` - 验证码校验
- `POST /validate/prompt` - 提示词校验

### 3.19 Variable

`/api/v1/variable`

- `POST /variable/` - 保存变量
- `GET /variable/list` - 查询变量列表
- `DELETE /variable/del` - 删除变量
- `POST /variable/save_all` - 批量保存变量

### 3.20 Workflow

`/api/v1/workflow`

- `GET /workflow/write/auth` - 校验写权限
- `GET /workflow/report/file` - 获取报告文件
- `POST /workflow/report/copy` - 复制报告文件
- `POST /workflow/report/callback` - 报告回调
- `POST /workflow/run_once` - 执行单节点
- `WEBSOCKET /workflow/chat/{workflow_id}` - 工作流聊天 WebSocket
- `POST /workflow/create` - 创建工作流
- `GET /workflow/versions` - 获取工作流版本列表
- `POST /workflow/versions` - 创建工作流版本
- `PUT /workflow/versions/{version_id}` - 更新版本
- `DELETE /workflow/versions/{version_id}` - 删除版本
- `GET /workflow/versions/{version_id}` - 获取版本详情
- `POST /workflow/change_version` - 切换版本
- `GET /workflow/get_one_flow/{flow_id}` - 查询单个流程
- `PATCH /workflow/update/{flow_id}` - 更新流程
- `PATCH /workflow/status` - 修改流程状态
- `GET /workflow/list` - 查询流程列表

### 3.21 Workstation

`/api/v1/workstation`

- `GET /workstation/config` - 获取工作台配置
- `POST /workstation/config` - 更新工作台配置
- `POST /workstation/knowledgeUpload` - 上传知识库文件
- `GET /workstation/queryKnowledge` - 查询知识库
- `DELETE /workstation/deleteKnowledge` - 删除知识库
- `POST /workstation/files` - 上传文件
- `POST /workstation/gen_title` - 生成标题
- `GET /workstation/messages/{conversationId}` - 获取会话消息
- `POST /workstation/chat/completions` - 工作台聊天补全
- `GET /workstation/app/frequently_used` - 获取常用应用
- `POST /workstation/app/frequently_used` - 保存常用应用
- `DELETE /workstation/app/frequently_used` - 删除常用应用
- `GET /workstation/app/uncategorized` - 查询未分类应用

## 4. `/api/v2` 开放 RPC 接口

### 4.1 Assistant RPC

`/api/v2/assistant`

- `POST /assistant/chat/completions` - 助手聊天补全
- `GET /assistant/info/{assistant_id}` - 获取助手信息
- `GET /assistant/list` - 获取助手列表
- `WEBSOCKET /assistant/chat/{assistant_id}` - 助手实时聊天

### 4.2 Chat RPC

`/api/v2/chat`

- `WEBSOCKET /chat/ws/{flow_id}` - WebSocket 聊天流
- `GET /chat/source` - 获取聊天源信息
- `POST /chat/liked` - 聊天点赞
- `POST /chat/solved` - 标记已解决
- `POST /chat/comment` - 提交评论
- `POST /chat/sync/messages` - 同步消息

### 4.3 Filelib RPC

`/api/v2/filelib`

- `POST /filelib/` - 创建知识库
- `PUT /filelib/` - 更新知识库
- `GET /filelib/` - 查询知识库列表
- `DELETE /filelib/{knowledge_id}` - 删除知识库
- `DELETE /filelib/clear/{knowledge_id}` - 清空知识库
- `POST /filelib/file/{knowledge_id}` - 上传知识文件
- `DELETE /filelib/file/{file_id}` - 删除知识文件
- `POST /filelib/delete_file` - 删除文件
- `GET /filelib/file/list` - 列出文件
- `POST /filelib/chunks` - 创建分块
- `POST /filelib/chunks_string` - 文本分块
- `POST /filelib/chunk_clear` - 清空分块
- `GET /filelib/dump_vector` - 导出向量
- `GET /filelib/download_statistic` - 下载统计
- `POST /filelib/add_qa` - 添加 QA 问答
- `POST /filelib/add_relative_qa` - 添加关联 QA
- `DELETE /filelib/qa/{qa_id}` - 删除 QA
- `POST /filelib/update_qa` - 更新 QA
- `GET /filelib/detail_qa` - 查询 QA 详情
- `POST /filelib/query_qa` - QA 查询

### 4.4 Flow RPC

`/api/v2/flows`

- `GET /flows/{flow_id}` - 获取流程
- `GET /flows/` - 查询流程列表

### 4.5 Knowledge RPC

`/api/v2/knowledge`

- `POST /knowledge/add_metadata_fields` - 添加元数据字段
- `PUT /knowledge/modify_metadata_fields` - 修改元数据字段
- `DELETE /knowledge/delete_metadata_fields` - 删除元数据字段
- `GET /knowledge/get_metadata_fields/{knowledge_id}` - 查询元数据字段
- `POST /knowledge/file/add_user_metadata` - 添加文件用户元数据
- `PUT /knowledge/file/modify_user_metadata` - 修改文件用户元数据
- `DELETE /knowledge/file/delete_user_metadata` - 删除文件用户元数据
- `POST /knowledge/file/list_user_metadata` - 列出文件用户元数据

### 4.6 LLM RPC

`/api/v2/llm`

- `POST /llm/workbench/asr` - ASR 识别
- `POST /llm/workbench/tts` - 语音合成

### 4.7 RPC Auth

`/api/v2/rpc`

- `GET /rpc/auth` - RPC 认证接口

### 4.8 Workflow RPC

`/api/v2/workflow`

- `POST /workflow/invoke` - 调用工作流
- `POST /workflow/stop` - 停止工作流
- `WEBSOCKET /workflow/chat/{workflow_id}` - 工作流聊天流

### 4.9 Workstation RPC

`/api/v2/workstation`

- `POST /workstation/knowledgeUpload` - 上传知识
- `GET /workstation/queryKnowledge` - 查询知识
- `DELETE /workstation/deleteKnowledge` - 删除知识
- `GET /workstation/knowledgeQuery` - 查询知识库
- `POST /workstation/fileContent` - 获取文件内容

## 5. 主要路由文件

### 新增：资源调度与算力调度

管理端接口：

- `GET /api/v1/schedule/summary` - 调度概览统计
- `GET /api/v1/schedule/resources` - 查询纳管资源
- `POST /api/v1/schedule/resources` - 新增端/边/云资源节点
- `PUT /api/v1/schedule/resources/{resource_id}` - 更新资源节点
- `POST /api/v1/schedule/resources/{resource_id}/heartbeat` - 上报节点心跳、负载和能力
- `DELETE /api/v1/schedule/resources/{resource_id}` - 删除资源节点
- `GET /api/v1/schedule/tasks` - 查询任务调度列表
- `POST /api/v1/schedule/tasks` - 创建调度任务
- `GET /api/v1/schedule/tasks/{task_id}` - 查询任务、调度记录和日志
- `POST /api/v1/schedule/tasks/{task_id}/dispatch` - 执行任务调度
- `POST /api/v1/schedule/tasks/{task_id}/cancel` - 取消任务
- `GET /api/v1/schedule/compute/jobs` - 查询算力任务
- `POST /api/v1/schedule/compute/jobs` - 创建算力任务
- `POST /api/v1/schedule/compute/jobs/{job_id}/allocate` - 分配算力资源
- `GET /api/v1/schedule/compute/allocations` - 查询算力分配记录

开放接口：

- `GET /api/v2/schedule/summary`
- `GET /api/v2/schedule/resources`
- `POST /api/v2/schedule/resources`
- `POST /api/v2/schedule/resources/{resource_id}/heartbeat`
- `GET /api/v2/schedule/tasks`
- `POST /api/v2/schedule/tasks`
- `POST /api/v2/schedule/tasks/{task_id}/dispatch`
- `GET /api/v2/schedule/compute/jobs`
- `POST /api/v2/schedule/compute/jobs`
- `GET /api/v2/schedule/compute/allocations`

### 新增：Skill 工具

- `GET /api/v1/tools/skill` - 查询 Skill 工具
- `GET /api/v1/tools/skill/sources` - 查询可封装为 Skill 工具的工作流/助手
- `POST /api/v1/tools/skill` - 创建 Skill 工具
- `PUT /api/v1/tools/skill/{tool_type_id}` - 更新 Skill 工具
- `POST /api/v1/tools/skill/{tool_id}/execute` - 调用 Skill 工具
- `GET /api/v2/tools/skill` - 开放查询 Skill 工具
- `POST /api/v2/tools/skill/{tool_id}/execute` - 开放调用 Skill 工具

ASR 接口沿用：

- `POST /api/v1/llm/workbench/asr` - 登录态语音识别，`multipart/form-data` 上传 `file`
- `POST /api/v2/llm/workbench/asr` - 开放语音识别，`multipart/form-data` 上传 `file`

- `src/backend/AgentPlatform/api/router.py` - `/api/v1` 主路由入口
- `src/backend/AgentPlatform/open_endpoints/api/router.py` - `/api/v2` RPC 路由入口
- `src/backend/AgentPlatform/api/v1/*.py` - 各业务模块路由定义
- `src/backend/AgentPlatform/open_endpoints/api/endpoints/*.py` - 开放 RPC 路由定义

## 6. 实用示例

### 6.1 登录

```http
POST /api/v1/user/login
Content-Type: application/json

{
  "username": "admin",
  "password": "password"
}
```

### 6.2 获取当前用户

```http
GET /api/v1/user/info
Authorization: Bearer <token>
```

### 6.3 创建流程

```http
POST /api/v1/workflow/create
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "my_flow",
  "data": {...}
}
```

### 6.4 聊天补全

```http
POST /api/v1/chat/completions
Authorization: Bearer <token>
Content-Type: application/json

{
  "messages": [{"role":"user","content":"Hello"}],
  "model": "gpt-4",
  "streaming": true
}
```

## 7. 注意事项

- `/api/v1/chat/completions` 和某些 `/api/v1` 接口会返回 SSE/流式数据。
- `/api/v1` 中存在多个 `WEBSOCKET` 入口用于实时聊天和工作流。
- `/api/v1/user/` 模块同时承担用户、角色、权限管理。
- `/api/v2` 接口多用于开放服务和第三方调用，权限与认证逻辑与 `api/v1` 不完全相同。

---

## 8. 进一步扩展

如果需要更详尽的 API 文档，可以进一步补充：
- 每个接口的请求参数定义
- 每个接口的响应示例
- 错误码说明
- 请求/响应模型对应的 Pydantic schema
- WebSocket 协议消息格式
