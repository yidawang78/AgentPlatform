# 微调和数据集模块

## 概述

大模型微调（SFT）管理子系统，提供微调任务的完整生命周期管理：创建任务、上传训练数据、启动训练、取消/删除任务、发布模型、查看训练日志与评估报告。同时管理 RT/SFT 服务器配置和可训练模型注册。

## 架构

```
finetune/
  api/
    finetune.py       -- 微调任务 REST API
    server.py         -- 服务器管理 REST API
  domain/
    models/           -- SQLModel ORM（Finetune, Server, SftModel, PresetTrain, ModelDeploy）
    services/
      finetune.py     -- FinetuneService，核心业务逻辑
      finetune_file.py -- FinetuneFileService，训练文件管理
    sft_backend.py    -- 与远程 SFT 训练引擎的 HTTP 通信层
  schemas.py          -- Pydantic 请求/响应模型
  utils.py            -- GPU 信息解析、服务器地址解析
```

## API 端点

### 微调任务（`/api/v1/finetune`）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/finetune/job` | 创建训练任务 |
| DELETE | `/finetune/job` | 删除训练任务 |
| POST | `/finetune/job/cancel` | 取消训练任务 |
| POST | `/finetune/job/publish` | 发布训练好的模型 |
| POST | `/finetune/job/publish/cancel` | 取消发布 |
| GET | `/finetune/job` | 任务列表（分页+筛选） |
| GET | `/finetune/job/info` | 任务详情（含日志和 loss 曲线） |
| PATCH | `/finetune/job/model` | 重命名模型 |
| POST | `/finetune/job/file` | 上传个人训练数据 |
| POST | `/finetune/job/file/preset` | 上传/组装预置训练数据 |
| GET | `/finetune/job/file/preset` | 预置训练文件列表 |
| DELETE | `/finetune/job/file/preset` | 删除预置训练文件 |
| GET | `/finetune/job/file/download` | 获取训练文件下载链接 |
| GET | `/finetune/server/filters` | 获取服务名称筛选列表 |
| GET | `/finetune/model/list` | 可训练模型列表 |
| GET | `/finetune/gpu` | GPU 信息 |

### 服务器管理（`/api/v1/server`）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/server/add` | 注册 RT/FT 服务器 |
| GET | `/server/list_server` | 服务器列表 |
| DELETE | `/server/{server_id}` | 删除服务器 |
| GET | `/server/model/{deploy_id}` | 模型部署详情 |

## 任务状态机

```
TRAINING(1) → SUCCESS(4) → PUBLISHED(5)
TRAINING(1) → FAILED(2)  → TRAINING(1) （重试）
TRAINING(1) → CANCEL(3)  → TRAINING(1) （重试）
PUBLISHED(5) → SUCCESS(4) （取消发布）
```

## 训练方式

- `FULL` — 全量微调
- `FREEZE` — 冻结部分层
- `LORA` — LoRA 低秩适配

## 依赖

- **数据库**：MySQL（SQLModel ORM）
- **存储**：MinIO（训练文件、日志上传）
- **外部服务**：SFT-Backend（远程训练引擎，HTTP 通信）
- **知识库集成**：可将 QA 知识库条目转换为训练数据
- **认证**：JWT 鉴权（`get_login_user`）
