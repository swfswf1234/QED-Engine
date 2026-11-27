---
name: qed-plan
description: Use when a QED task needs an implementation plan in docs/plans/ — writes the plan following the task-lifecycle plan contract (metadata + sections). Trigger on 写计划, 建计划, plans, 实施计划.
---

# QED 实施计划编写

计划格式与治理规则以 `docs/standards/task-lifecycle.md` 为准，本技能只给执行步骤与指针。

## 步骤

1. 确认任务已按 `qed-intake` 定级并登记 todo。
2. 在 `docs/plans/` 建唯一计划壳，命名 `YYYY-MM-DD-<类型>-<slug>.md`。
3. 按 task-lifecycle「计划契约与状态」写元数据、必需章节与 `## 过程与证据`；大任务首项按
   「计划准入与分拆」建立 demo 门。
4. 按 task-lifecycle「任务台账结构」更新唯一任务行；壳只写目标与指向台账行的指针，不复制
   成功标准条目。执行进展、取证与裁决逐条写入壳的 `## 过程与证据` 节。
5. 待评审设计随计划承载；用户确认后按 `docs/standards/doc-governance.md` 晋升 `design/` 或
   并入 `architecture/`。关闭时按 `qed-closeout` 执行 Retain/Delete 判定。

## 指针

- 规则正文：`docs/standards/task-lifecycle.md`、`docs/standards/doc-governance.md`。
- 机械守护：`tests/contract/test_tracker_governance.py`、`tests/contract/test_plan_governance.py`。
