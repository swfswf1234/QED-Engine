# ADR 索引

状态：Current
最后更新：2026-12-05
确认状态：暂定
本目录登记影响长期约束的架构决策：决定、理由、后果和取代关系。编号与生命周期规则见
[ADR 治理规范](../standards/adr-governance.md)。

**当前版本：v1.1**——本索引登记当前仍有效或待裁决的架构决策；已有 ADR 的阶段字段保持决定首次形成的阶段，不随版本声明批量改判。v0.1 ADR 已归档至 `history/adr/v0.1/`（11 个 ADR，均为 Accepted 审计记录）；v1.1 巩固归档见 `history/adr/v1.1/`。

## 当前决定

| 编号 | 标题 | 领域 | 阶段 | 状态 | 取代关系 |
| --- | --- | --- | --- | --- | --- |
| [`0014`](0014-parsing-ownership-and-model-boundary.md) | 解析能力归属与模型边界 | 架构与边界 | v0.1 | Accepted | — |
| [`0023`](0023-todo-row-carries-scope-and-criteria.md) | 台账行承载任务描述与固定成功标准，过程证据落壳 | 工程治理 | v0.1 | Accepted | — |
| [`0025`](0025-database-design-master-doc-and-ddl-ownership.md) | 数据库设计总纲升为三项目总正本并承载建表语句 | 架构与边界 | v0.1 | Accepted | — |
| [`0026`](0026-v1-root-table-family-freeze.md) | v1.0 根私有表族定档为三张与编译链路退役 | 架构与边界 | v0.1 | Accepted | — |
| [`0027`](0027-kp-human-confirm-column.md) | 共享知识点主表落人工确认位与「已确认」口径落真 | 架构与边界 | v0.1 | Accepted | — |
| [`0030`](0030-kp-book-and-course-planes.md) | 共享知识点主表分书目层与课程层（plane 列与 book_ref 复兴） | 架构与边界 | v0.1 | Accepted | — |
| [`0033`](0033-management-components-model-spend-and-rag-boundary.md) | 8900 组件管理边界、模型支出策略与知识分析分工 | 架构与边界 | v1.1 | Accepted | — |
| [`0034`](0034-goals-document-structure-contract.md) | 服务目标文档五层结构与任务同步契约 | 工程治理 | v1.1 | Accepted | — |
| [`0035`](0035-unified-sixteen-table-database-design.md) | 全库十六表设计集中到根数据库总设计 | 架构与边界 | v1.1 | Accepted | — |
| [`0036`](0036-five-task-categories-and-local-cross-project-closeout.md) | 任务台账五类模型、长期单表与跨项目本地收口 | 工程治理 | v1.1 | Accepted | — |
| [`0037`](0037-adr-consolidation-global-identity-and-archive.md) | ADR 分层收敛、同版本巩固归档与全局编号 | 工程治理 | v1.1 | Accepted | 取代 0031 |
| [`0038`](0038-integrated-task-governance.md) | 任务治理整合为五类任务与薄登记闭环 | 工程治理 | v1.1 | Accepted | 取代 0016, 0020, 0021, 0022, 0029, 0032 |
| [`0039`](0039-demo-gate-and-current-schema-rebuild-tiers.md) | demo 门续行与 schema 重建档位按外部写方收窄 | 工程治理 | v1.1 | Accepted | 取代 0024 |
| [`0040`](0040-standards-boundary-guides-and-subproject-git.md) | standards 边界收敛、指南迁移与子项目 git 绝对禁止 | 工程治理 | v1.1 | Accepted | — |
| [`0041`](0041-task-ledger-and-service-goals-fact-boundary.md) | 任务台账与服务目标事实边界收敛 | 工程治理 | v1.1 | Accepted | — |
| [`0043`](0043-delegated-cross-project-execution.md) | 明确委派下的根侧跨项目执行与 git 边界 | 工程治理 | v1.1 | Accepted | — |
| [`0044`](0044-local-source-exploration-exception.md) | 探索资产池 tmp/local_source/ 固定保留例外 | 工程治理 | v1.1 | Accepted | — |

## v1.1 巩固归档

- [`0042` 架构结果文档契约与稳定关联边界](../history/adr/v1.1/0042-architecture-result-document-contract.md)：Accepted；规则已由稳定文档与根契约测试承接。

下一个可用编号：0045
