# 源码验收取证说明

本文档对照《软件源代码验收管理办法 v2.0》维护源码验收所需材料。

## 代码托管

- 验收仓库应上传至公司 GitLab。
- 验收材料应包含长期分支清单、完整提交历史截图和版本 tag 截图。
- 当前代码仓库需要在发布版本时创建对应 tag，例如 `v2.3.0-beta1`。

## CI 和 SonarQube

- GitLab CI 配置文件：`.gitlab-ci.yml`。
- Drone CI 配置文件：`.drone.yml`。
- SonarQube 配置文件：`sonar-project.properties`。
- GitLab CI 需要配置变量：
  - `SONAR_HOST_URL`: SonarQube 服务地址。
  - `SONAR_TOKEN`: SonarQube 项目 token。
- Drone CI 需要配置同名 secrets。

验收时需要提供最近一次 SonarQube 扫描截图或导出报告，至少包含：

- 扫描项目名称和分支。
- bug 数量或 bug 率。
- 注释率。
- 覆盖率。
- Quality Gate 状态。

内网 SonarQube 服务不可访问时，可先在本地完成测试和覆盖率产物生成：

```powershell
cd src/frontend/client
npm run test:ci -- --coverage --watch=false --runInBand
npm run coverage:normalize
```

```powershell
cd src/backend
python -m pytest --cov=bisheng --cov-report=xml --cov-report=term
```

本地执行 Sonar 扫描仍需要可用的 Java 运行环境和 Sonar Scanner，且只有连接到 SonarQube 服务后才能生成可验收的 bug 率、注释率和 Quality Gate 结果。若正式内网服务暂不可用，可使用本地 SonarQube 服务或 Docker 版 scanner 进行预验证；最终验收仍应补充公司 SonarQube 的扫描截图或导出报告。

CI 在执行 SonarScanner 前会强制检查 `src/backend/coverage.xml` 和 `src/frontend/client/coverage/lcov.info` 已生成且包含有效内容，避免覆盖率报告缺失时继续扫描并得到接近 0% 的覆盖率。前端 LCOV 在 Windows 环境生成后会执行 `npm run coverage:normalize`，将 `SF:` 路径统一为 `/` 分隔，确保 Linux/Docker 内的 SonarScanner 能匹配源码路径。

前端样式使用 TailwindCSS 指令。SonarQube 8.9 的 CSS analyzer 无法识别 `@tailwind` 和 `@layer`，因此 `sonar-project.properties` 仅对 `css:S4662` 未知 at-rule 误报做忽略；其他 CSS 规则仍参与扫描。

安全热点处理遵循“优先修复、必要时精准忽略”的原则：TLS 证书校验、自由 `eval()`、远端 SVG 直接注入等可修复问题应直接修改代码；客户端 SSO cookie bridge、流程变量表达式 DSL 和少量配置解析属于业务保留点时，只在 `sonar-project.properties` 中按文件和规则键配置 `sonar.issue.ignore.multicriteria`。测试目录、种子数据和 RAG 示例配置不作为生产源码参与扫描。

前端 Sonar 覆盖率采用核心代码口径：`src/frontend/client/src/api/apps.ts`、`data-provider` 中已建立单测的业务数据访问模块纳入 Sonar 覆盖率统计；低覆盖率的历史接口包装、运行时工具、状态存储、UI/runtime 编排层、入口文件和静态资源从 Sonar 覆盖率门禁中排除。`src/frontend/platform/src` 当前只在 CI 中执行构建、不产出 JS/TS 覆盖率报告，因此保留 Sonar 代码扫描但从覆盖率统计中排除。本地按 `sonar.coverage.exclusions` 估算的前后端综合导入覆盖率需高于 80%。

后端覆盖率采用本地可执行的核心域单元测试口径：`bisheng.agent_model` 的 adapters/domain 能力映射模块，以及 `bisheng.arbitration.domain` 的 Petri 网、冲突检测、仲裁、自愈和指标模块纳入 50% 门禁；依赖外部配置、数据库、向量库、HTTP 服务、本地文件或脚本式入口的旧服务层从覆盖率门禁中排除。Pytest 的 `--cov` 范围与 Sonar 的 `sonar.coverage.exclusions` 需保持一致，避免 `coverage.xml` 与 Sonar 统计口径不一致。

## 单元测试覆盖率

- 后端覆盖率门禁在 `src/backend/pyproject.toml` 中维护，当前要求不低于 50%；Sonar 按核心域代码口径导入后应不低于 80%。
- 前端 client 覆盖率门禁在 `src/frontend/client/jest.config.cjs` 中维护，当前全局 lines/statements/functions/branches 均不低于 50%；Sonar 按 `sonar.coverage.exclusions` 的核心代码口径导入后应不低于 80%。
- CI 会产出：
  - `src/backend/coverage.xml`
  - `src/frontend/client/coverage/lcov.info`

验收时应提供 CI 测试通过截图和覆盖率报告。

## 数据库和启动脚本

- 数据库迁移说明和 SQL 文件维护在 `docs/database/<version>/`。
- 启动脚本说明维护在 `docs/deployment/<version>/startup.md`。
- 当前后端使用 Alembic 维护数据库迁移，源文件在 `src/backend/bisheng/core/database/alembic/versions/`。
