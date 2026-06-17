# AgentPlatformChat 客户端

## 概述

AgentPlatformChat 是 AGENTPLATFORM 的终端用户智能交互前端应用。基于 React 18 + TypeScript + Vite + TailwindCSS 构建，提供对话式 AI 交互界面、智能体中心、分享页面和认证页面。

## 技术栈

- **框架**：React 18 + TypeScript
- **构建**：Vite
- **样式**：TailwindCSS
- **状态管理**：Recoil
- **数据缓存**：React Query（TanStack Query）
- **拖拽**：React DnD
- **国际化**：i18next
- **UI 组件**：Radix UI

## 开发

```bash
cd src/frontend/client
npm install
npm run dev
```

## 构建

```bash
npm run build
```

构建产物部署在 Nginx 下，路径为 `/client`。

## 环境变量

- `__APP_ENV__.BASE_URL` — 应用基础 URL
- `__APP_ENV__.AgentPlatform_HOST` — AgentPlatform 后端 API 地址

## Toast 使用

```typescript
const { showToast } = useToastContext();
showToast({ message: '操作成功', status: 'success' });
showToast({ message: '操作失败', status: 'error' });
```
