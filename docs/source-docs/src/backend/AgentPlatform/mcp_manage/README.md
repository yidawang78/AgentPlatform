# MCP 管理模块

## 概述

Model Context Protocol (MCP) 工具管理模块，提供 MCP 客户端的统一管理和 LangChain 工具集成。支持三种传输协议，将 MCP 服务端的工具发现和调用封装为标准 LangChain StructuredTool，供智能体和知识库系统使用。

## 架构

```
                    ClientManager（工厂）
                         │
         ┌───────────────┼───────────────┐
         │               │               │
    SseClient      StdioClient    StreamableClient
         │               │               │
         └───────────────┼───────────────┘
                         │
                  BaseMcpClient（抽象基类）
                         │
               mcp.ClientSession（MCP SDK）
                         │
               McpTool（LangChain 适配器）
```

## 文件结构

```
mcp_manage/
  constant.py              -- McpClientType 枚举
  manager.py               -- ClientManager 工厂类
  clients/
    base.py                -- BaseMcpClient 抽象基类
    sse.py                 -- SSE 传输客户端
    stdio.py               -- Stdio 传输客户端
    streamable.py          -- Streamable HTTP 传输客户端
  langchain/
    tool.py                -- McpTool：LangChain StructuredTool 包装器
```

## 传输协议

| 协议 | 枚举值 | 适用场景 |
|------|--------|----------|
| SSE | `sse` | HTTP Server-Sent Events 远程服务 |
| Stdio | `stdio` | 本地进程通信 |
| Streamable HTTP | `streamable` | Streamable HTTP 协议 |

## 核心类

### ClientManager

工厂类，根据 JSON 配置或协议类型创建 MCP 客户端：

```python
# 根据 JSON 配置连接
client = ClientManager.connect_mcp_from_json({
    "mcpServers": {
        "my_server": {
            "type": "sse",
            "url": "http://localhost:8000/sse"
        }
    }
})

# 直接指定协议类型
client = ClientManager.connect_mcp("sse", url="http://localhost:8000/sse")
```

### BaseMcpClient

所有传输客户端的抽象基类：
- `list_tools()` — 获取服务端工具列表
- `call_tool(name, arguments)` — 调用指定工具
- 使用 `AsyncExitStack` 管理资源生命周期

### McpTool

MCP 工具到 LangChain 的适配器：
- `get_mcp_tool()` — 类方法工厂，返回 `langchain_core.tools.StructuredTool`
- `arun()` — 异步执行（参数类型自动转换）
- `run()` — 同步执行（通过线程池调用 `arun`）

## 集成点

- **ToolServices**：从 JSON 配置连接 MCP 服务端，发现并注册工具
- **AssistantAgent**：将 MCP 工具作为 LangChain StructuredTool 加载给智能体
- **助手 API**：提供 `mcp_tool_run` 端点用于单工具测试

## 依赖

- **MCP SDK**：`mcp` 官方 Python SDK
- **LangChain**：`langchain_core.tools.StructuredTool`
- **类型转换**：`AgentPlatform_langchain.utils.openapi`
