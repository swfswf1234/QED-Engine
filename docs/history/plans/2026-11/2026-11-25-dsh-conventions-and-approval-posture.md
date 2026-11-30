# DSH 约定固化与审核姿态（dsh-conventions-and-approval-posture）
<!-- HIST-SUMMARY
任务ID：REQ-180
主题：DSH 约定固化与审核姿态
结论：Achieved
关闭日期：2026-11-27
承接文档：—
-->


状态：Completed
关闭结果：Achieved
任务类型：A
最后更新：2026-11-27
关联 ADR：ADR 0031（docs/history/adr/v1.1/0031-dsh-agent-tooling-and-approval-conventions.md）
关联设计：docs/standards/task-lifecycle.md、docs/standards/storage-conventions.md、docs/standards/adr-governance.md
关联 Tracker：`docs/trackers/todo.md` REQ-180（父任务：REQ-062）
归档判定：Retain（一次性治理批次；证据与裁决在壳内保留，关闭后移 history/plans/2026-11/）

> 本壳只写目标陈述与过程证据；成功标准列的正本在 todo 行的 REQ-180 行（ADR 0023，不复制判据）。

## 目标与成功标准

目标：把"本机可信工具清单 + 审核最小化 + 任务产物收尾"三类经验从单次会话记忆升级为
机器级全局约定（跨项目、压缩后仍在）与仓库治理规则，使 agent 不再重复环境摩擦与无谓提权。
验收判据正本见 [completed.md REQ-180 行](../../../trackers/completed.md) 的成功标准列（S1~S6，关闭后由 todo 原子移入）。

## 范围与非目标

- 范围内：机器级 `~/.dsh/AGENTS.md` 约定卡、`~/.dsh/skills/dsh-tooling-conventions` 全局技能；
  ADR 0031、task-lifecycle/storage-conventions 两份标准补交叉指针；`.gitignore` 的 `tmp/tool/`
  例外；REQ-062 收件箱一条待评审经验；REQ-180 任务行与本壳。
- 非目标：不改 DSH 安装目录与 profile 的批准策略配置（保持 workspace-write + ask 现状）；不写
  `tools/pre-execute` 自定义插件；不改 `docs/architecture/`、`docs/design/` 固定文档；不把机器级
  文件纳入任何 git 仓库；不扩 REQ-062 的范围。

## 前置条件

- 用户 2026-11-25 四问拍板：全局落点＝`~/.dsh/AGENTS.md` + 全局技能；审核＝workspace-write + ask +
  WHAT/SCOPE 说明；标准＝仓库标准 + ADR + 新任务；REQ-062 只捕获经验。
- 本机实测事实（DSH 0.2.2-rc.5）：技能正文压缩后不重注、AGENTS 指令链压缩后重注、
  批准只有 one-shot、沙箱三档、standard 预设 persona 遮蔽全局 personaPrefix。证据见 ADR 0031 背景。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 机器级 `~/.dsh/AGENTS.md` 约定卡（可信清单 + 提权纪律 + 抗遗忘指针） | 已落地（本轮已注入生效，待新会话复核） |
| W2 | 机器级 `~/.dsh/skills/dsh-tooling-conventions/SKILL.md` 全局技能正本 | 已落地（可读回，待新会话复核目录） |
| W3 | ADR 0031 落地并登记 index | 已完成 |
| W4 | task-lifecycle 补"详情入壳、剧变关旧开新"交叉指针 | 已完成 |
| W5 | storage-conventions 补"任务产物随任务清 + tmp/tool 例外 + 收尾判定"；`.gitignore` 例外条款 | 已完成 |
| W6 | REQ-180 任务行登记；REQ-062 收件箱一条待评审经验 | 已完成 |
| W7 | 契约门禁 + 技能发现自检 + 验收记录 | 已完成（2026-11-27 新会话复核：技能 9 个有效 / gitignore 例外确认 / 契约 117 passed + 3 failed，三红为 W37 归因的范围外存量；用户裁决 S6 按「无本任务引入的新失败」解释） |

## 过程与证据

- **2026-11-25**：用户发令启动 REQ-062 开发验证的三项约定探索；读安装版 DSH 0.2.2-rc.5 文档与
  源码、运行时 Inspect、profile patch，确认四项决策边界；四问拍板后立 ADR 0031 与本壳。
  探索报告要点：技能正文压缩后不重注、AGENTS 链重注、批准 one-shot、`docs/**` 不可按路径分级。
- **2026-11-25**：四项落点执行完毕：`~/.dsh/AGENTS.md` 写入后**当轮即被 DSH 注入本会话**（见本轮
  system-reminder），直接证明"每轮注入 + 抗压缩"载体选对；`~/.dsh/skills/dsh-tooling-conventions/SKILL.md`
  落位且可读回；两项工作区外写各用一次 `sandbox_permissions=danger-full-access` + WHAT/SCOPE
  justification（批准边界＝单个新增文件）。仓库侧 ADR 0031/索引、两份标准、`.gitignore` 例外、
  REQ-180 行与壳、REQ-062 收件箱条目齐备。全量 `pytest tests/contract -q` = **94 passed**（首轮
  93 passed + 1 failed 为历史档 `2026-11-06-exercise-book-curation-face.md` 一枚失效跨仓链接，
  按纯链接勘误修复其指向 Axiom-Flow 归档壳后全绿，非本任务引入）；`scripts/check_dsh_skills.py`
  = 9 技能 15 文件 0 无效；`git check-ignore tmp/tool/probe.txt` = NOT_IGNORED（例外生效）。
  按 rank 表（项目 100 < 用户 400），本项目沿用项目级同名技能，跨项目新会话自动加载用户级技能正本。

## 验证与验收

- `pytest tests/contract -q`：tracker/plan/storage/adr 四组守护全绿（含 G1~G8 与 ADR 0031 登记）。
- 机器级文件自检：`read ~/.dsh/AGENTS.md` 与 `read ~/.dsh/skills/dsh-tooling-conventions/SKILL.md`
  可读回；新会话技能目录出现 `dsh-tooling-conventions`（本会话目录已出现即视为发现成功）。
- 人工复核：新开一个不同工作区的会话，确认约定卡出现在上下文。
- **2026-11-27 收尾复核（新会话）**：机器级 `~/.dsh/AGENTS.md:1-5` 与
  `~/.dsh/skills/dsh-tooling-conventions/SKILL.md` 均可读回，约定卡本会话每轮注入且 `:36` 载
  WHAT/SCOPE justification 约定；`scripts/check_dsh_skills.py` = **9 技能 / 15 文件 / 0 无效**；
  `git check-ignore tmp/tool/probe.txt` = **NOT_IGNORED**；ADR 0031 经 W37 归档至
  `docs/history/adr/v1.1/index.md:27`（Superseded by 0037），其 `:72-73` 的 0019/0023 补充句
  仍在、`task-lifecycle.md:7,288` 与 `storage-conventions.md:85-89` 交叉指针在册；REQ-062 收件箱
  `ai-agent-knowledge-inbox.md:94-98` 在册。
- **S6 裁决（2026-11-27 用户裁定）**：S6 字面「契约全绿」按「REQ-180 未引入新失败且自身门禁项
  全绿」解释。实跑 `pytest tests/contract -q --tb=line` = **117 passed / 3 failed**，三红为 W37
  已归因且与本任务无关的范围外存量：① `test_architecture_documents` Axiom-Flow 骨架（REQ-184 W9
  遗留）；② `test_markdown_links` Tracker 计划移动断链；③ `test_test_suite_governance`
  `test_retrieval.py` 白名单。本任务未新增失控任务行与失效文档锚。REQ-180 成功标准列一字未改
  （ADR 0023）；三红留各自任务承接，不作为 REQ-180 关闭前置。

## 回滚

本批为文档与机器级约定新增，回滚＝撤销相应新增文件与标准条款、ADR 0031 移除、索引/todo 复原；
不改代码与数据，无数据回滚风险。机器级文件不入库，删除即可恢复原状。

## 关闭与归档

W1~W7 全部达成且验收全绿后，对照 REQ-180 行 S1~S6 逐条打勾，关闭本壳（终态 + 关闭结果）
并把任务行移入 completed.md；本壳按 Retain 移入 `history/plans/2026-11/`。
