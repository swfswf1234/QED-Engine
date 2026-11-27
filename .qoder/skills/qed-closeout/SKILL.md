---
name: qed-closeout
description: Use when a QED task is implemented and gates pass — runs the full gate, closes the plan (Retain/Delete), moves todo to completed.md, and syncs design/architecture docs. Trigger on 收尾, 关闭任务, 任务完成, 收口.
---

# QED 任务收尾（门禁 → 关闭 → 同步）

声称完成前先调用 `verification-before-completion`。判据正文只在
`docs/standards/task-lifecycle.md` 与 `docs/standards/doc-governance.md`，本技能只给步骤与指针。

## 1. 门禁全绿

按当前仓库 `AGENTS.md`「标准映射」中的开发/联调门禁指南执行命令并保留真实输出；根仓库指南为
`docs/guides/development.md`。

## 2. 逐条对照关闭

1. 打开任务行的 `成功标准` 列，逐条核对 S 条目，把达成证据写入承载壳的 `## 过程与证据` 节。
2. 关闭结果、证据要求与移交型取值按 task-lifecycle「关闭判定」执行，不在技能中重述。
3. 归档判定按 doc-governance「归档与删除」执行；用户可指定 Retain/Delete。

## 3. 台账与文档同步

- 按 task-lifecycle「收口节拍、薄登记上限与功能归属」把任务从 `todo.md` 原子移入
  `completed.md`，不把进展写回 todo。
- 检查涉及模块的 `architecture/`、`design/` 与 code-map 是否需增改删；设计三态梳理按
  doc-governance 执行。
- 跨项目支持任务按 `docs/standards/cross-project-collaboration.md` 做本地收口，只验收本项目
  交付物，不把对方排期写成本项目关闭前置。

## 4. git

未获用户明确要求不提交、不推送、不打标签。
