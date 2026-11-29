# ADR 0041：任务台账与服务目标事实边界收敛

状态：Accepted
日期：2026-11-28
领域：工程治理
决策阶段：v1.1
取代：—
被取代：—

## 背景

`trackers/` 与 `goals/` 当前同时保存部分任务、能力方向和项目阶段事实：`roadmap.md` 复述 todo 中已有任务，`project-status.md` 保留服务明细与任务概览，goals 索引又重复四份目标稿摘要。多份维护导致同一事实更新不同步，已经出现快照仍列已关闭任务的情况。

用户确认采用“todo 管执行、goals 管能力、project-status 只管总体阶段”的收敛方案，并要求在完成内容迁移后退役 roadmap。该方案改变 tracker 事实归属与更新触发条件，属于 standards 实质规则变更，需要独立 ADR。

## 决定

1. **任务执行事实唯一正本**：任务 ID、状态、优先级、父任务、成功标准与执行槽只在 `trackers/todo.md` 维护；讨论、裁决、实施过程和测试证据只在 `plans/` 维护；关闭结果与关闭证据只在 `trackers/completed.md` 维护。
2. **服务能力事实唯一正本**：服务边界、当前能力、目标基线、长期能力方向与非目标只在 `docs/goals/` 四份服务稿维护。无大任务承载的长期方向进入目标基线；有 todo 大任务承载的当前缺口进入待开发功能。goals 不保存任务 ID、状态、成功标准、计划指针或实现顺序。
3. **project-status 只记总体阶段**：`trackers/project-status.md` 压缩为一页总体开发阶段说明和 todo／goals／completed 阅读入口，不保存任务 ID、服务明细表、执行槽或逐批进展；只在总体开发阶段变化时更新。
4. **roadmap 完成迁移后退役**：已有任务方向删除重复，能力方向并入对应 goals 目标基线；工程治理类方向留在 standards 与 todo。删除 roadmap 文件，不留空壳或兼容副本。
5. **索引只导航**：`trackers/index.md` 与 `goals/index.md` 只列当前文件与必要事实源指针，不重复目标摘要、服务关系或任务状态。
6. **同批同步规则与守护**：任务生命周期、文档治理、AGENTS、导航、code-map、DesignRef 和契约测试在同一变更内同步；新守护禁止 project-status 重新承载任务明细，并固定最终 tracker 文件集合。
7. **不改变业务边界**：本轮只调整文档事实归属与机械守护，不改业务代码、API、DDL、数据库、前端或子项目文件。

## 后果

- todo 不再承担能力方向说明，goals 不再承担执行状态，project-status 不再随普通任务开关更新。
- roadmap 的既有方向需要先完成语义迁移再删除，避免把任务列或治理方向误并入 goals。
- 长期能力可以在 goals 中先于任务存在，但具体启动、排期和验收仍须回到 todo／plans。
- tracker 目录最终只保留 index、todo、completed、project-status 四份 Markdown。
- 本决定补充 ADR 0034 的结构契约、ADR 0036／0038 的任务治理与 ADR 0040 的 standards 边界，不取代它们。

## 关联

- 前序：[ADR 0034](0034-goals-document-structure-contract.md)、[ADR 0036](0036-five-task-categories-and-local-cross-project-closeout.md)、[ADR 0038](0038-integrated-task-governance.md)、[ADR 0040](0040-standards-boundary-guides-and-subproject-git.md)
- 正本：[任务生命周期](../standards/task-lifecycle.md)、[文档治理规范](../standards/doc-governance.md)、[服务目标索引](../goals/index.md)、[追踪索引](../trackers/index.md)
- 守护：`tests/contract/test_tracker_governance.py`、`tests/contract/test_goals_document_contract.py`、`tests/contract/test_standard_governance.py`、`tests/contract/test_design_documents.py`
- 承载：[REQ-199 trackers/goals 事实源收敛计划](../history/plans/2026-11/2026-11-28-req199-tracker-goals-convergence.md)
