# ADR 0035：全库十六表设计集中到根数据库总设计

状态：Accepted
日期：2026-11-27
领域：架构与边界
决策阶段：v1.1
取代：—
被取代：—

## 背景

ADR 0025 已将根仓库 `docs/architecture/database-design.md` 定为三项目共享 MySQL 库的总设计正本，但当时只接管共享四表与根私有三表，`af_*` 四表和 `qt_*` 五表仍由子项目文档承载列级设计。用户在本阶段明确所有表的数据库设计均以该总设计文档为准，并要求同步整理五份纯架构文档。若只改声明而不接管九表列级内容，会继续保留两个相互冲突的正本。

## 决定

1. `docs/architecture/database-design.md` 是当前共享 MySQL 库全部 16 张表的唯一列级设计正本：共享 `qed_*` 四表、根私有 `qe_*` 三表、Axiom-Flow 私有 `af_*` 四表、QED-Tracker 私有 `qt_*` 五表。每张表均承载用途、涉及模块、字段明细、建表语句、索引与约束。
2. 根侧五张代码建表的 DDL 与代码渲染结果逐字一致；共享两表、`af_*` 四表和 `qt_*` 五表的展示 DDL 与各仓库 ORM 的列名、列序、类型和可空性一致。展示 DDL 不取代迁移执行面。
3. QED-Tracker 与 Axiom-Flow 的数据库文档改为实现与迁移说明，其保留的列清单只作为明确标注的实现镜像；镜像不再声明列级唯一正本，形状变更以根总设计和所属代码同批更新为准。
4. 表族实施所有权、建表面和运行时边界不变：`qed_domain`／`qed_course` 仍由 Tracker ORM 建表，`af_*` 仍由 Axiom-Flow Alembic 迁移，`qt_*` 仍由 Tracker ORM 与 `ensure_schema` 建表；8900 对 `qt_*`／`af_*` 仍只经 HTTP 访问，不直连。
5. 生产 `qed` 库 DDL 执行仍属人工窗口。本决定集中设计权威，不授权自动迁移、不停服变更，也不改变各仓库的代码与 git 所有权。
6. 五份架构文件位置不变；总架构使用七节纯架构结构，四份服务架构使用五节纯架构结构。服务架构只说明数据生产者、表族实施所有权与资源边界，不复制表结构或 DDL。

## 后果

- 全库结构可在一处审查，九表不再需要跨仓拼接设计事实。
- 根总设计与 ORM／迁移可能漂移，必须由列序、类型、可空性和 DDL 守护同步检查。
- 子项目文档保留迁移顺序、运行约束和实现镜像，避免丢失本地操作知识。
- 设计集中不改变服务独立性；任一子项目离线时，8900 仍按既有降级规则运行。

## 关联

- 部分扩展：[ADR 0025](0025-database-design-master-doc-and-ddl-ownership.md)（总设计正本与建表语句）
- 边界依据：[ADR 0014](0014-parsing-ownership-and-model-boundary.md)、
  [ADR 0033](0033-management-components-model-spend-and-rag-boundary.md)
- 文档：[数据库总设计](../architecture/database-design.md)、
  [三项目四服务总体架构](../architecture/four-service-architecture.md)
- 标准：[文档治理规范](../standards/doc-governance.md)、
  [跨项目协作规范](../standards/cross-project-collaboration.md)
- 守护：`tests/contract/test_architecture_documents.py`
- 承载：[功能任务模型重构计划](../history/plans/2026-11/2026-11-26-functional-task-model-restructure.md)（REQ-184 W9）
