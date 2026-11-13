# ADR 索引

状态：Current
最后更新：2026-11-12
确认状态：暂定

本目录登记影响长期约束的架构决策：决定、理由、后果和取代关系。编号与生命周期规则见
[ADR 治理规范](../standards/adr-governance.md)。

**当前版本：v0.1**——本索引登记当前版本的架构决策。v0.1 ADR 已归档（特例清理：所有决策
均有固定文档承接），归档至 `history/adr/v0.1/`（11 个 ADR，全部 Superseded）。

## 当前决定

| 编号 | 标题 | 领域 | 阶段 | 状态 | 取代关系 |
| --- | --- | --- | --- | --- | --- |
| [`0012`](0012-ai-development-conduct.md) | AI 开发守则与变更分级边界 | 工程治理 | v0.1 | Accepted | — |
| [`0013`](0013-dev-standards-system.md) | 开发流程规范体系——新增代码规范与存储规范 | 工程治理 | v0.1 | Accepted | — |
| [`0014`](0014-parsing-ownership-and-model-boundary.md) | 解析能力归属与模型边界 | 架构与边界 | v0.1 | Accepted | — |
| [`0015`](0015-learning-category-retirement.md) | learning/ 个人学习资料类目退役 | 工程治理 | v0.1 | Accepted | — |
| [`0016`](0016-todo-registration-one-task-one-plan.md) | todo 登记方式修订（一任务一行一壳，细节由计划承载） | 工程治理 | v0.1 | Accepted | — |
| [`0017`](0017-design-doc-structure-contract.md) | 设计文档结构契约与事实源唯一铁律 | 工程治理 | v0.1 | Accepted | — |
| [`0018`](0018-data-root-whitelist-and-meta-json-ban.md) | 数据根顶层白名单与元数据 JSON 岛禁止 | 工程治理 | v0.1 | Accepted | — |
| [`0019`](0019-runtime-artifact-placement-and-no-long-term-backups.md) | 仓库根运行时产物落点与备份不留长期 | 工程治理 | v0.1 | Accepted | — |
| [`0020`](0020-task-closure-cadence-and-thin-registration.md) | 任务收口节拍与薄登记上限（达成即收，过程叙述归壳） | 工程治理 | v0.1 | Accepted | — |
| [`0021`](0021-round-proliferation-cap-and-per-row-doc-anchor.md) | 轮次不增设与 todo 行文档锚（关闭轮不留节，一行一锚） | 工程治理 | v0.1 | Accepted | — |
| [`0022`](0022-task-chain-clarifications.md) | 任务治理链路口径澄清（缺陷登记·关闭结果·成功标准冻结·归并裁决） | 工程治理 | v0.1 | Accepted | — |
| [`0023`](0023-todo-row-carries-scope-and-criteria.md) | 台账行承载任务描述与固定成功标准，过程证据落壳 | 工程治理 | v0.1 | Accepted | — |
| [`0024`](0024-preschema-rebuild-tiers-and-demo-gate.md) | 1.0 前 schema 重建档位与 demo 门（范围锁死） | 工程治理 | v0.1 | Accepted | — |
| [`0025`](0025-database-design-master-doc-and-ddl-ownership.md) | 数据库设计总纲升为三项目总正本并承载建表语句 | 架构与边界 | v0.1 | Accepted | — |
| [`0026`](0026-v1-root-table-family-freeze.md) | v1.0 根私有表族定档为三张与编译链路退役 | 架构与边界 | v0.1 | Accepted | — |
| [`0027`](0027-kp-human-confirm-column.md) | 共享知识点主表落人工确认位与「已确认」口径落真 | 架构与边界 | v0.1 | Accepted | — |
| [`0028`](0028-exercise-out-of-kp-sequence.md) | 习题不入知识点序列・两级闸 | 架构与边界 | v0.1 | Accepted | — |
| [`0029`](0029-tracker-round-hierarchy-and-row-scope-cap.md) | 台账分层与轮节瘦身（备注下移、总任务上轮、行只写范围） | 工程治理 | v0.1 | Accepted | — |
| [`0030`](0030-kp-book-and-course-planes.md) | 共享知识点主表分书目层与课程层（plane 列与 book_ref 复兴） | 架构与边界 | v0.1 | Accepted | — |

下一个可用编号：0031
