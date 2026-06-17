# 模型管理模块

## 概述

AI 模型管理的核心抽象层，统一管理和调用各类第三方 AI 服务（LLM、Embedding、ASR、TTS、Rerank）。将 17 种服务商的模型封装为统一的 LangChain 兼容接口，提供模型注册、健康检查、速率限制、子系统默认模型配置等功能。

## 支持的模型类型

| 类型 | 枚举值 | 说明 |
|------|--------|------|
| 对话模型 | LLM | 大语言模型，支持流式输出、工具调用 |
| 嵌入模型 | EMBEDDING | 文本向量化，用于知识库 |
| 重排序 | RERANK | 检索结果重排序 |
| 语音识别 | ASR | 语音转文字 |
| 语音合成 | TTS | 文字转语音 |

## 支持的服务商（17 种）

OpenAI、Azure OpenAI、Ollama、Xinference、llama.cpp、vLLM、Qwen（通义千问）、QianFan（百度千帆）、Zhipu（智谱清言）、MiniMax、Anthropic、DeepSeek、Spark（讯飞星火）、AgentPlatform_RT、Tencent（腾讯）、Moonshot（Kimi）、Volcengine（火山引擎）、Silicon（硅基流动）、MIND_IE（华为昇腾）

## 架构

```
llm/
  const.py            -- 枚举：服务商类型、模型类型、模型状态
  schemas.py          -- Pydantic 请求/响应模型
  api/router.py       -- FastAPI REST 端点
  models/llm_server.py -- SQLModel ORM（LLMServer, LLMModel）+ LLMDao
  domain/
    llm/
      base.py         -- AgentPlatformBase：所有模型包装器的基类
      llm.py          -- AgentPlatformLLM：对话模型包装器
      embedding.py   -- AgentPlatformEmbedding：嵌入模型包装器
      asr.py          -- AgentPlatformASR：语音识别包装器
      tts.py          -- AgentPlatformTTS：语音合成包装器
      rerank.py       -- AgentPlatformRerank：重排序包装器
    services/llm.py   -- LLMService：核心业务逻辑
    utils.py          -- 装饰器：速率限制、状态追踪
```

## API 端点

| 方法 | 路径 | 鉴权 | 说明 |
|------|------|------|------|
| GET | `/api/v1/llm` | 登录 | 所有服务商及模型列表（隐藏密钥） |
| POST | `/api/v1/llm` | 管理员 | 添加服务商 |
| DELETE | `/api/v1/llm` | 管理员 | 删除服务商 |
| PUT | `/api/v1/llm` | 管理员 | 更新服务商 |
| GET | `/api/v1/llm/info` | 管理员 | 服务商详情（含密钥） |
| POST | `/api/v1/llm/online` | 管理员 | 切换模型上下线 |
| GET/POST | `/api/v1/llm/knowledge` | 登录/管理员 | 知识库默认模型配置 |
| GET/POST | `/api/v1/llm/assistant` | 登录/管理员 | 助手默认模型配置 |
| GET/POST | `/api/v1/llm/evaluation` | 登录/管理员 | 评测默认模型 |
| GET/POST | `/api/v1/llm/workflow` | 登录/管理员 | 工作流默认模型 |
| GET/POST | `/api/v1/llm/workbench` | 登录/管理员 | 工作台模型配置 |
| POST | `/api/v1/llm/workbench/asr` | 登录 | 工作台语音识别 |
| POST | `/api/v1/llm/workbench/tts` | 登录 | 工作台语音合成 |

## 核心设计

- **速率限制**：支持按服务商配置每日调用上限，通过 Redis 计数器实现
- **健康监控**：每次模型调用自动更新状态（NORMAL/ERROR），添加服务商时自动测试
- **模型工厂**：`LLMService.get_AgentPlatform_llm()` 等方法根据 `model_id` 自动实例化对应包装器
- **向量归一化**：Embedding 输出自动 L2 归一化

## 依赖

- **数据库**：MySQL（SQLModel ORM）
- **缓存**：Redis（速率限制计数）
- **AI SDK**：各服务商 Python SDK（openai, anthropic, dashscope 等）
