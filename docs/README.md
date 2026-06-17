# 项目文档目录

本目录集中维护源码验收、部署、数据库和版本说明相关文档。

## 目录

- `acceptance/source-code-acceptance.md`: 源码验收检查项、取证材料和维护要求。
- `database/2.3.0-beta1/`: `2.3.0-beta1` 对应的数据库迁移说明和 SQL 导出文件。
- `deployment/2.3.0-beta1/startup.md`: `2.3.0-beta1` 对应的启动脚本和部署入口说明。
- `release/2.3.0-beta1.md`: `2.3.0-beta1` 发布说明和 tag 取证说明。
- `source-docs/`: 从 `src/` 和 `docker/` 复制归档的模块文档，保留原始目录层级，便于源码验收集中查阅。

## 维护规则

发布新版本时同步更新：

1. `README_CN.md` 和 `README.md` 中的版本升级说明。
2. `docs/database/<version>/` 下的数据库迁移说明和 SQL 文件。
3. `docs/deployment/<version>/` 下的启动脚本说明。
4. `docs/source-docs/` 下的源码模块文档副本。
5. CI、SonarQube 和测试覆盖率截图或报告。
