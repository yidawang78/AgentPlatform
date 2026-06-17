# 数据库脚本说明 - 2.3.0-beta1

本目录归档 `2.3.0-beta1` 版本的数据库迁移材料。

## 迁移来源

后端使用 Alembic 管理数据库迁移：

- 配置文件：`src/backend/alembic.ini`
- 迁移目录：`src/backend/bisheng/core/database/alembic/versions/`
- 当前迁移链：
  - `9ba42685e830` (`v2_3_0_beta1_9ba42685e830.py`)
  - `b7a9d2c4e6f1` (`v2_3_0_beta2_b7a9d2c4e6f1.py`)
  - `c4d5e6f7a8b9` (`v2_3_0_beta3_c4d5e6f7a8b9.py`)
  - `d5e6f7a8b9c0` (`v2_3_0_beta4_d5e6f7a8b9c0.py`)

## SQL 文件

- `alembic_upgrade_to_head.sql`: 从 Alembic 迁移链离线导出的 SQL 文件，用于源码验收留档。

生成命令：

```bash
cd src/backend
alembic upgrade head --sql > ../../docs/database/2.3.0-beta1/alembic_upgrade_to_head.sql
```

## 线上一致性

验收时仍需由项目负责人或 DBA 确认本目录 SQL 与当前线上数据库表结构和初始化数据一致。
