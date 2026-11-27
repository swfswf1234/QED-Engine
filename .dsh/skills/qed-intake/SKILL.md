---
name: qed-intake
description: Use when starting any task in QED-Engine / QED-Tracker / Axiom-Flow — reads required docs, classifies the change level (变更分级), sets up todo/plans before coding. Trigger on 接任务, 任务开始, 定级, 立项.
---

# QED 任务进场（读必读 → 定级 → 立项）

任务动手前的统一入口。**未定级不实施**；无法判定时询问用户。登记与收口细则的唯一正文是
`docs/standards/task-lifecycle.md`，本技能只给步骤与指针。

## 1. 读必读文档

读当前仓库 `AGENTS.md`，按其「标准映射」定位并阅读：项目状态快照、本地环境、文档治理、
任务生命周期，以及本任务涉及的 `architecture/` 文档与 `docs/architecture/code-map.md`。

## 2. 定级

按 `AGENTS.md`「变更分级与边界」判定大修改、阻止项、小修改、先立 ADR 或豁免；无法判定、
涉及改判父任务或任务归属时询问用户。

形态不清时先做 prior-art：用联网检索、网页读取与浏览器能力研究成熟项目，产出设计提案交用户
裁决，不直接落码；探索结论先入 `design/` 或 ADR，用户拍板后才成为实施范围（ADR 0039）。

## 3. 立项

1. 先按 `docs/standards/task-lifecycle.md` 确定任务类别、唯一父任务与既有承载壳；优先在既有
   核心或长期任务壳增工作项，不把轮次当计划壳。
2. 确需新任务时，按 task-lifecycle 登记唯一任务行，并用 `qed-plan` 建唯一计划壳；大任务首项
   按计划准入门建立核心场景端到端最小 demo。
3. 缺陷、设计小修与跨项目支持分别走 task-lifecycle、`docs/standards/doc-governance.md` 与
   `docs/standards/cross-project-collaboration.md` 的通道；豁免级直接实施并保留验证记录。

定级与立项完成后进入 `qed-implement`。

## 指针

- 判据正文：`docs/standards/task-lifecycle.md`。
- 机械守护：`tests/contract/test_tracker_governance.py`、`tests/contract/test_plan_governance.py`。
