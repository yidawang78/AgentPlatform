# AgentPlatform 前端架构文档

## 1. 概述

`src/frontend` 目录是项目前端代码的根目录，包含两个独立但相关的前端应用：

- `client/`：主要用户侧聊天与智能交互前端，是主应用的客户端 UI
- `platform/`：管理端 / 平台端，包含构建、管理、知识库运维、模型管理、监控等管理控制台

这两个应用都使用 Vite + React 构建，最终由 `src/frontend/Dockerfile` 构建并部署到 Nginx 静态服务。

---

## 2. 顶层目录说明

```
src/frontend/
├── client/              # 客户端主应用
├── platform/            # 管理平台应用
├── Dockerfile           # 前端镜像构建定义
├── nginx.conf           # Nginx 运行时配置
├── .gitignore
├── package-lock.json    # 依赖锁定文件，仅用于 npm 安装
└── src/frontend/        # 该目录下未直接包含其他源码
```

### 2.1 `Dockerfile`

- 使用多阶段构建
- 第一阶段基于 `node:20-alpine` 构建 `platform` 和 `client`
- 第二阶段使用 `nginx` 将两个应用构建产物分别拷贝到 `/usr/share/nginx/html/platform` 和 `/usr/share/nginx/html/client`
- 拷贝本地 `nginx.conf` 到 Nginx 默认配置

### 2.2 `nginx.conf`

- Nginx 静态服务配置
- 负责将 `/platform` 和 `/client` 两个路径映射到对应的静态构建产物
- 用于生产环境部署时的入口代理

---

## 3. `client/` 应用结构

### 3.1 根结构

```
client/
├── babel.config.cjs
├── check_updates.sh
├── index.html
├── jest.config.cjs
├── nginx.conf
├── package.json
├── package-lock.json
├── postcss.config.cjs
├── public/
├── readme.md
├── src/
│   ├── App.jsx
│   ├── main.jsx
│   ├── routes/
│   ├── components/
│   ├── pages/
│   ├── hooks/
│   ├── Providers/
│   ├── store/
│   ├── utils/
│   ├── locales/
│   ├── style.css
│   ├── mobile.css
│   ├── vditor.css
│   └── ...
├── tailwind.config.cjs
├── test/
├── tsconfig.json
└── vite.config.ts
```

### 3.2 入口与运行流程

- `src/main.jsx`：React 应用入口
- `src/App.jsx`：应用根组件
  - 初始化 `RecoilRoot`
  - 初始化 `React Query`
  - 初始化 `React DnD`
  - 路由由 `RouterProvider` 提供
  - 错误边界与 Toast 通知配置

### 3.3 路由与功能模块

`src/routes/index.tsx` 是路由定义入口，主要路由包括：

- `/register`, `/forgot-password`, `/reset-password`：身份验证页面
- `/verify`：邮箱验证页面
- `/c/:conversationId?`：聊天主页面
- `/linsight/:conversationId?`：智讯助手页面
- `/apps`：Agent 中心
- `/chat/:conversationId/:fid/:type`：App 聊天页面
- `/share/:token`：分享页面
- `/html`：WebView 页面
- `/404`：404 页面

### 3.4 关键目录说明

#### `src/pages/`

- 存放业务页面组件
- 主要页面包括：聊天、Agent 中心、分享、登录、注册、找回密码、404 等

#### `src/components/`

- 通用 UI 组件库
- 包含聊天输入、消息列表、导航、弹窗、表单、图标等

#### `src/hooks/`

- 自定义 Hook
- 例如 `useApiErrorBoundary`、`AuthContext`、`ScreenshotProvider`

#### `src/Providers/`

- 全局 Context 提供器
- 比如 `ToastProvider`

#### `src/store/`

- 状态管理，用于管理全局状态、会话、主题、用户等

#### `src/utils/`

- 通用工具函数，例如 HTTP 请求封装、格式化、权限判断、URL 处理等

#### `src/locales/`

- 国际化资源
- 由 `i18next` 支持多语言切换

### 3.5 依赖亮点

- `react-router-dom`：路由管理
- `recoil`：状态管理
- `@tanstack/react-query`：数据请求与缓存
- `react-dnd`：拖拽交互
- `i18next`：国际化
- `@radix-ui`：可访问性 UI 组件
- `tailwindcss`：样式框架
- `axios`：HTTP 请求
- `vditor`：Markdown 编辑器

### 3.6 构建命令

- `npm run start`：启动开发服务器
- `npm run build`：生成生产构建
- `npm run preview`：预览构建
- `npm test`：运行测试

### 3.7 运行时特点

- 采用浏览器路由，`RouterProvider` 提供 SPA 页面导航
- 使用 `QueryClient` 管理远程数据请求
- 使用 `Toast` 与 `RadixToast` 统一消息提示
- 使用 `DndProvider` 支持拖拽操作
- 通过 `AuthContextProvider` 实现登录保护与鉴权跳转

---

## 4. `platform/` 应用结构

### 4.1 根结构

```
platform/
├── dev.Dockerfile
├── Dockerfile
├── index.html
├── local-packages/
├── nginx.conf
├── package.json
├── package-lock.json
├── postcss.config.js
├── prettier.config.js
├── public/
├── README.md
├── set_proxy.sh
├── src/
│   ├── App.tsx
│   ├── index.tsx
│   ├── i18n.js
│   ├── routes/
│   ├── contexts/
│   ├── pages/
│   ├── components/
│   ├── controllers/
│   ├── layout/
│   ├── utils.ts
│   ├── style/
│   └── ...
├── tailwind.config.js
├── tsconfig.json
└── vite.config.mts
```

### 4.2 入口与运行流程

- `src/index.tsx`：应用入口
- `src/App.tsx`：根组件
  - 加载全局上下文
  - 管理通知与错误弹窗
  - 选择路由配置
  - 根据用户权限决定 `getAdminRouter()` 或 `getPrivateRouter()`

### 4.3 路由与功能模块

`src/routes/index.tsx` 定义平台端路由，包含：

- `/`：默认重定向到 `/workspace`
- `/filelib`：知识库页面
- `/build/apps`：应用中心
- `/build/client`：构建工作台
- `/model/management`：模型管理
- `/model/finetune`：微调管理
- `/sys`：系统设置
- `/log`：日志监控
- `/evaluation`：评估页面
- `/dataset`：数据集管理
- `/devices`：设备管理
- `/multi-agent`：多智能体仿真工作台
- `/label`：标注任务管理
- `/schedule`：调度页面
- `/chat`：独立聊天/分享页面
- `/report/:id`：报告页面
- `/diff/:id/:vid/:cid`：流程版本对比
- `/reset`：密码重置
- `/403`、`/404`：权限与错误页面

### 4.4 关键目录说明

#### `src/pages/`

- 平台端业务页面
- 包括 `BuildPage`, `ChatAppPage`, `KnowledgePage`, `LabelPage`, `TaskPage`, `ModelPage`, `SystemPage`, `Report` 等

#### `src/layout/`

- 全局布局组件
- 包括主导航、侧边栏、顶部条、权限菜单等

#### `src/contexts/`

- 全局状态上下文
- 用户、位置、通知、权限、语言等管理

#### `src/components/`

- UI 组件与复合组件
- 包括表格、弹窗、表单、图表、侧边栏、导航、面板等

#### `src/controllers/`

- 业务逻辑控制层
- 常作为页面与 API 之间的中介

#### `src/utils.ts`

- 工具函数入口
- 包括 API 数据处理、URL 拼接、权限判断、日期格式化等

### 4.5 依赖亮点

- `react-query`：请求缓存与状态管理
- `react-router-dom`：路由体系
- `lodash-es`：工具函数
- `zustand`：轻量状态存储
- `recharts`：图表展示
- `ace-builds`、`react-ace`：代码/流程编辑器
- `pdfjs-dist`：PDF 渲染
- `react-beautiful-dnd`：拖拽交互
- `i18next`：国际化
- `@radix-ui`：基础 UI 组件

### 4.6 构建命令

- `npm run start`：开发模式启动
- `npm run build`：生产构建
- `npm run serve`：预览构建结果
- `npm run format`：格式化代码

### 4.7 运行时特点

- 基于用户角色动态生成菜单与路由
- 管理控制台分为“公开页面”和“私有页面”
- 支持权限过滤，并基于用户 `web_menu` 控制页面访问
- 异步加载页面组件，优化首屏加载
- 全局错误、通知、成功提示集成

### 4.8 多智能体仿真工作台

`/multi-agent` 使用 `MultiAgentSessionProvider` 统一维护仿真会话状态，并复用现有多智能体 API 与本地 fallback 数据，不要求后端返回额外字段。

- `/multi-agent`：默认重定向到 `/multi-agent/overview`
- `/multi-agent/overview`：仿真总览驾驶舱，串联能力建模、语义 Mesh、离线存活、Petri 仲裁、故障自愈演示链路
- `/multi-agent/capability`：能力画像与匹配矩阵
- `/multi-agent/mesh`：语义 Mesh 拓扑、广播和离线同步演练
- `/multi-agent/arbitration`：Petri 仲裁、权重调整和故障自愈监控

多智能体页面根容器使用 `multi-agent-night-surface` 作为暗色模式作用域。浅色模式沿用平台品牌橙色；暗色模式遵循全局 `--primary` 主题变量，将该区域的橙色强调映射为蓝色，以保持与平台其他暗色页面一致。

---

## 5. 构建与部署流程

### 5.1 本地开发流程

```bash
cd src/frontend/client
npm install
npm run start
```

```bash
cd src/frontend/platform
npm install
npm run start
```

### 5.2 Docker 构建流程

项目根目录下 `src/frontend/Dockerfile` 会执行：

1. 进入 `platform/`，执行 `npm install` 和 `npm run build`
2. 进入 `client/`，执行 `npm install` 和 `npm run build`
3. 将构建产物复制到 Nginx 容器
4. 使用 `nginx.conf` 配置两个子应用的静态服务路径

### 5.3 生产访问路径

- `/platform`：管理平台访问路径
- `/client`：客户端应用访问路径

### 5.4 Nginx 配置要点

- 前端资源路径应正确指向 `/usr/share/nginx/html/platform` 和 `/usr/share/nginx/html/client`
- 需要支持 SPA fallback
- 如果使用后端代理，请确保 `/api` 路径能正确转发到后端 API

---

## 6. 代码结构与职责总结

### 6.1 `client/` 主要职责

- 用户聊天与智能对话
- 会话管理与聊天历史
- 分享页面与外部访问
- 用户认证与授权
- 核心交互页面：
  - 会话页
  - Agent 中心
  - 令牌分享与启动页

### 6.2 `platform/` 主要职责

- 平台资源管理
- 知识库与文档管理
- 模型与微调管理
- 任务调度与标注管理
- 系统设置、日志、流程构建、调度管理
- 报告与数据看板

### 6.3 共同设计点

- 两端均使用 React + Vite
- 都使用 `i18next` 完成国际化支持
- 都通过 `react-query` 管理远程数据请求
- 都使用 `tailwindcss` 进行样式定义
- 都通过 `vite` 构建生产包

---

## 7. 开发建议

### 7.1 一体化开发

- 如果你正在开发前端新特性，优先区分子应用：
  - 客户端功能 → `client/`
  - 管理功能 → `platform/`
- 两者共享同一 Nginx 部署镜像，但代码和路由完全分离

### 7.2 常见调试步骤

1. 启动对应子应用开发服务
2. 在浏览器打开 `http://localhost:3001` 或 `http://localhost:3000`（取决于 `vite` 配置）
3. 查看控制台网络请求是否正确转发到后端
4. 关注 `vite.config` 里的代理设置

### 7.3 版本同步

- 如果在 `platform/` 或 `client/` 中新增共享组件，请确保它们的依赖版本与主镜像兼容
- 共享 `vditor`、`tailwindcss`、`@radix-ui` 等核心库版本应保持一致

---

## 8. 关键文件索引

| 文件 | 说明 |
|------|------|
| `client/src/main.jsx` | 客户端应用入口 |
| `client/src/App.jsx` | 客户端根组件 |
| `client/src/routes/index.tsx` | 客户端路由配置 |
| `platform/src/index.tsx` | 管理端应用入口 |
| `platform/src/App.tsx` | 管理端根组件 |
| `platform/src/routes/index.tsx` | 管理端路由配置 |
| `src/frontend/Dockerfile` | 前端镜像构建 |
| `src/frontend/nginx.conf` | 静态服务器配置 |
| `platform/src/contexts/` | 管理端全局状态 |
| `client/src/hooks/` | 客户端自定义 Hook |

---

## 9. 术语说明

- **Client**：面向最终用户的聊天与智能助手界面
- **Platform**：面向管理员与平台运营人员的管理控制台
- **SPA**：单页面应用，使用浏览器路由和前端路由导航
- **Vite**：前端构建工具，快速热更新与生产构建
- **Nginx**：用于托管静态构建产物和反向代理

---

## 10. 后续可扩展点

- 将 `client` 和 `platform` 中的共享组件提取为独立包，便于复用
- 统一 `vite.config` 代理配置，减少子应用差异
- 添加更详细的 `platform` API 领域文档
- 引入单元测试与端到端测试规范

---

**文档位置**：`src/frontend/ARCHITECTURE.md`

**说明**：该文档为前端模块的详细架构说明，适合团队开发、迭代扩展和运维参考。
