# AgentPlatform LangChain 扩展包

## 概述

`AgentPlatform_langchain` 是 AgentPlatform 平台对 LangChain 生态的全面扩展库，约 23,000 行代码，130+ 源文件，覆盖 LangChain 几乎所有抽象层。为面向中文的企业级 AI 应用提供定制化的对话模型、嵌入模型、智能体、链、检索器、向量库、文档加载器、文本分割器、多智能体编排等能力。

## 子包结构

| 子包 | 说明 | 核心导出 |
|------|------|----------|
| `agents/` | 自定义 LangChain Agent | ChatglmFunctionsAgent, LLMFunctionsAgent |
| `autogen_role/` | Microsoft AutoGen 集成 | AutoGenAssistant, AutoGenUser, AutoGenGroupChatManager |
| `chains/` | 自定义链 | RetrievalChain, ConversationalRetrievalChain, AutoGenChain, TransformChain |
| `chat_models/` | 对话模型（14 种） | ProxyChatLLM, HostChatGLM, ChatMinimaxAI, ChatWenxin, ChatQWen, SenseChat 等 |
| `document_loaders/` | 文档加载器 | ElemUnstructuredLoader, PDFWithSemanticLoader |
| `embeddings/` | 嵌入模型（9 种） | HostEmbeddings, ME5Embedding, BGEZhEmbedding, GTEEmbedding 等 |
| `gpts/` | GPT Builder 助手系统 | AgentPlatformAssistant, ConfigurableAssistant, 12 类工具 |
| `input_output/` | 工作流 I/O 节点 | InputNode, InputFileNode, Report, VariableNode |
| `linsight/` | 智讯任务规划系统 | LinsightAgent, Task, ReactTask, TaskManage |
| `memory/` | 会话记忆 | ConversationRedisMemory |
| `multi_agent/` | 多智能体系统 | 经典群集算法、LLM 协作、仿真引擎（源文件待恢复） |
| `rag/` | RAG 检索增强生成 | AgentPlatformRAGTool, AgentPlatformRetrievalQA, 多种检索器 |
| `retrievers/` | 自定义检索器 | EnsembleRetriever（RRF 融合）, MixEsVectorRetriever |
| `sql/` | SQL 数据库链 | SQLDatabaseChain（异步流式） |
| `utils/` | 工具函数 | HTTP 客户端、OpenAPI 处理、函数包装 |
| `vectorstores/` | 向量库扩展 | Milvus（MMR）、ElasticKeywordsSearch |

## 对话模型支持

**自部署模型（Host）：** ChatGLM、Baichuan、Llama2、Qwen/Qwen1.5、Yuan、Yi、CustomLLMChat

**云服务模型：** 通义千问（Qwen）、文心一言（Wenxin）、讯飞星火（XunfeiAI）、MiniMax、SenseChat

**代理模式：** ProxyChatLLM — 任意 OpenAI 兼容 API 的统一代理

## GPTs 工具系统

12 类内置工具，每个工具独立实现：

| 工具类 | 说明 |
|--------|------|
| api_tools | 外部 API 集成（天眼查、Jina、Firecrawl 等） |
| bing_search | Bing 搜索 + arXiv |
| calculator | 数学表达式计算 |
| code_interpreter | 代码执行（本地 + E2B 沙箱） |
| dalle_image_generator | DALL-E 图片生成 |
| get_current_time | 当前时间 |
| local_file | 本地文件读写 |
| message | 消息推送（钉钉、邮件、飞书、微信） |
| sql_agent | SQL 数据库查询 |
| web_search | 网页搜索 |

## 智讯（Linsight）任务系统

智能任务分解和规划系统：
- 根据 SOP 自动生成任务树
- 支持函数调用模式（FUNCTION）和 ReAct 模式（REACT）
- 流式事件推送执行进度
- 任务间文件传递和依赖管理

## RAG 管道

YAML 驱动的可配置 RAG 管道：
- 多种检索策略：向量检索、关键词检索、混合检索、小切片检索
- 后处理：去重、排序、重排序
- 评测集成：RAGAS 评分
- 外部服务适配：Dify、FastGPT、OpenAI Assistant

## 依赖

- **LangChain 生态**：langchain, langchain_core, langchain_community, langchain_experimental, langgraph
- **微软 AutoGen**：多智能体对话集成
- **向量库**：pymilvus
- **缓存**：redis
- **文档处理**：PyMuPDF (fitz), shapely, numpy
- **HTTP**：httpx, aiohttp
- **配置**：pyyaml
- **重试**：tenacity
- **分词**：tiktoken
