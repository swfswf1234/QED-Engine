# 机器隐藏位：合并梳理不再写 rejected（req200-machine-hidden-bit）
<!-- HIST-SUMMARY
任务ID：REQ-200
主题：机器隐藏位：合并梳理不再写 rejected
结论：Achieved
关闭日期：2026-12-01
承接文档：database-design.md
-->

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-01
关联 ADR：ADR 0027（机器不写 `rejected`；本任务是其实现机制闭环，非改判，不立新 ADR）
关联设计：docs/architecture/database-design.md（§五 `qed_knowledge_point` 列与 DDL、§三 R6）、docs/architecture/api-contracts.md（§⑥ 学习域读判据）、docs/design/frontend/kp-review-ui.md（§13 合并弹窗读面）
关联 Tracker：`docs/trackers/completed.md` REQ-200（父任务：REQ-050）
归档判定：Retain

## 目标与成功标准

目标：为共享知识点主表新增「机器隐藏位」真列，使合并梳理的 delete 腿只隐藏源行、不再把人工确认位 `confirm_state` 写成 `rejected`；读路径对隐藏行与人工驳回行统一排除，人工确认语义回归 ADR 0027「机器不写 rejected」。

验收判据正本见 [completed.md](../../../trackers/completed.md) 的 REQ-200 行（关闭后 S 条目随行承接）；本壳不复制 S 条目。

## 范围与非目标

- 范围：`qed_knowledge_point` 加列 `hidden TINYINT NOT NULL DEFAULT 0`（机器隐藏位，与 `confirm_state` 正交）；`merge.apply_ops` 的 delete 腿置 `hidden=1` 且保留 `meta.merge.merged_into/prev_state`、`confirm_state` 保持源值；所有读路径（`knowledge.py` 的 `list_points`／`list_outline`／`counts_by_course`／内存 store `live`、星图聚合与 API 派生）同时过滤 `hidden=0`；`PATCH` 置 `confirm_state` 时自动清 `hidden`（人工翻案恢复可见）。
- 架构正本 `database-design.md` 的列清单、逐列定义、DDL 围栏、R6 与守护数值同批更新；`api-contracts.md` 学习域读判据同步。
- 非目标：不回填历史被误写 `rejected` 的合并行（按用户 2026-11-29 裁决，仅新行为生效）；不改人工 `PATCH` 置 `rejected` 的合法路径；不改 `af_kp.gen_status`/`af_pages.confirm_state` 语义；不动子项目代码、不执行生产 DDL、不访问 `dataset/`。

## 前置条件

- 用户 2026-11-29 裁决：改实现回归 ADR 0027；隐藏位形态＝`TINYINT hidden`；人工 `PATCH confirm_state` 自动清 hidden；不回填存量、不立新 ADR。
- 连接测试库 `qed_test` 做建表/加列验证；生产库补列属人工窗口，本任务只出命令原文与判据。
- 大修改已立 todo + 本计划壳（AGENTS「变更分级与边界」）；demo 门通过后进扩展批次。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1（demo 门） | TDD 最小闭环：`apply_ops` 单条 delete 不再写 `rejected` 而置 `hidden=1`，`list_points` 不返回该行；真库/测试库加列与读路径最小可跑，人工验收后扩展 | 完成（代码与测试闭环；真库人工验收待 W4） |
| W2 | 全读路径过滤（outline/point/star-map/counts/in-memory live/validate 目标）同批落地与回归用例 | 完成 |
| W3 | 架构文档同步：database-design 列/DDL/R6/守护数值、api-contracts 读判据、code-map 备注 | 完成 |
| W4 | 全量门禁（pytest、contract、ruff）与 demo 真机复核，逐条对照 S 条目收口 | 完成（2026-12-01 门禁全绿、demo 门用户裁决默认过、生产只读核库；逐条对照 S 条目收口） |

### W1 demo 门判据

一条黄金路径：`qed_test` 中一条 `unconfirmed` 课程层 point 行经 `apply_ops` delete → 该行 `confirm_state` 仍 `unconfirmed`、`hidden=1`、`meta.merge.merged_into` 有值 → `GET /learn/courses/{id}/knowledge-points` 不再返回该行且计数相应减少 → 人工 `PATCH confirm_state=confirmed` 后该行恢复可见。先红（现实现会写 `rejected`）后绿，测试库真跑，用户验收后进入 W2。

## 过程与证据

- **2026-11-29**：冲突 1 裁决——用户确认「改实现让机器不写 `rejected`」，并决定新增机器隐藏位；四项设计决策经问答确定（TINYINT / PATCH 清位 / 不回填 / 不立 ADR）。调研确认 `apply_ops` delete 在 `services/learn/merge.py:541-542` 写 `CONFIRM_REJECTED`，读面以 `confirm_state != 'rejected'` 过滤；ADR 0027 D1 明确隐藏语义不得塞入 `meta`（R7 只读不筛），必须用真列。本壳建立。
- **2026-11-29（W1 demo 门 RED→GREEN）**：TDD 先红——新增 `test_merge_delete_uses_hidden_bit_and_human_patch_restores_visibility`，失败于 `assert 'rejected' == 'unconfirmed'`（机器仍写人工驳回位），失败原因正确。GREEN 实现：`knowledge_memory.py` 三处 outline 构造器与 add_point 补 `hidden=0`、`patch_point` 支持 `hidden` 键且 `confirm_state` 变更自动清位、`list_points`/`list_outline`/`counts_by_course`/point_count 与 `book_stats_from_rows` 同步过滤；`merge.py` delete 腿改置 `hidden=1` 不再写 `rejected`；`tests/test_learn_merge.py` 旧断言改 `hidden` 口径。定向 `tests/test_learn_merge.py 20 passed`。
- **2026-11-29（W2/W3 落地）**：`knowledge.py` MySQL 实现同步——DDL 加 `hidden TINYINT`、`_POINT_COLUMNS`／`_ADDABLE_COLUMNS` 登记、三处 INSERT 补 `hidden`、`list_points`／`counts_by_course`／`list_outline`／replace_outline FOR UPDATE／`patch_point` 过滤与清位同批；`database-design.md` 字段表／R6／DDL 围栏同步并修掉幽灵端点 `GET /learn/search`（→ `GET /learn/knowledge-points`）；`test_learn_knowledge.py` 守护数值 27→28、ensure_columns 期望加 `hidden`。`tests/test_learn_merge.py + test_learn_knowledge.py 101 passed`；学习域全量 `test_learn*/260 passed`；ruff 全绿。W3 续：`api-contracts.md` 的行形状／读判据／merge apply／PATCH 清位语义同步。全量 `pytest tests --ignore=tests/contract -q 926 passed`；契约面 `test_api_endpoint_inventory` 等 36 passed。`test_architecture_documents` 4 红经 HEAD 基线确认为既存（af_operations／7.4／stable-docs／process-refs，均非本任务面），本任务涉及的 DDL 列对齐测试通过。

- **2026-11-29（demo 门验收待办）**：W1 demo 门定义为「测试库一条 delete → hidden=1 且 confirm_state 不变 → 读面隐藏 → PATCH 恢复可见」。当前回归已由 `test_merge_delete_uses_hidden_bit_and_human_patch_restores_visibility` 全程覆盖（内存 store 同形契约）；**真库（qed_test）加列与读数的人工验收尚未执行**——按用户裁决生产/测试库 DDL 属人工窗口，agent 只出命令，待用户执行并确认后 W4 方可收口。
- **2026-12-01（门禁复核 / 壳状态推进）**：复核在载代码与文档——`apply_ops` delete 腿 `patch_point(hidden=1)`（`merge.py:542`）、两实现全读路径过滤 hidden、`PATCH confirm_state` 清位、`database-design` 列/DDL/R6/守护数值 28、`api-contracts` 读判据与合并/PATCH 语义、`code-map` 28 列备注均已就位。实跑门禁：定向 `test_learn_merge.py + test_learn_knowledge.py` 101 passed；全量 `pytest tests -q` 1068 passed；契约 `pytest tests/contract -q` 141 passed；`ruff check backend tests` All checks passed。据此壳状态 Accepted→In Progress、W1~W3 标完成、W4 标进行中；todo 行状态镜像同步 待开始→进行中。**不关任务**：W4 仅余真库（qed_test）demo 人工验收与生产补列人工窗口，生产库零写入。

- **2026-12-01（用户裁决：qed_test demo 门默认过）**：用户明示「qed_test 现在不使用，默认过，直接看生产情况」。据此 W1 demo 门的真库验收前置由用户裁决豁免（默认过），demo 门证据以内存 store 同形回归用例 + 全量门禁为准；后续验收改为直接核生产库现状。生产补列仍属人工窗口，本次仅只读查看，不写入生产。
- **2026-12-01（生产库现状只读核对）**：对 `qed` 库执行只读探查（不写库、不打印密码）——`qed_knowledge_point` 已存在 `hidden tinyint NOT NULL DEFAULT 0`（列形态与设计一致，`confirm_state`、`plane` 亦在），总行数 96，`hidden=1` 计 0、`confirm_state='rejected'` 计 0、`hidden=1 AND confirm_state<>'rejected'` 计 0。说明生产补列已完成且现网无隐藏/驳回行（历史误写 rejected 的存量不存在）。本次仅查看，未对生产做任何写入。
- **2026-12-01（收尾·逐条对照 S 条目 / Achieved）**：用户确认关闭后按「达成即收」收口，逐条核证——**S1** `merge.py:542` delete 腿 `patch_point(hidden=1)` 保留 `meta.merge` 与源 `confirm_state`、零机器写 `rejected`（`test_learn_merge.py:504-528` 用例）；**S2** `knowledge.py` 建表/补列/`_POINT_COLUMNS` 28 列含 hidden，架构 `database-design.md` 列定义/DDL/R6/守护数值 28 同批，`code-map` 28 列备注，生产列实测 `tinyint NOT NULL DEFAULT 0`；**S3** 两实现 list_points/list_outline/counts/point_count/星图/outline 替换全过滤 hidden，`patch_point` 置 `confirm_state` 自动清 hidden（用例覆盖）；**S4** 定向 101 passed／全量 `pytest tests -q` **1068 passed**／契约 `pytest tests/contract -q` **141 passed**／`ruff check backend tests` All checks passed，demo 门按用户裁决默认过、生产只读核库干净。壳转 `Completed`、关闭结果 `Achieved`、todo 行原子移入 `completed.md`、壳 Retain 归档；零 git 写操作、零生产写入。

## 验证与验收

- 定向：`tests/test_learn_merge.py`、`tests/test_learn_knowledge.py`、`tests/test_learn.py` 中新增隐藏位与「delete 不改 confirm_state」用例先红后绿。
- 全量：`pytest tests -q`、`pytest tests/contract -q`、`ruff check backend tests`；契约测试逐列数值与 DDL 围栏对齐。
- demo 门真库读数与 PATCH 恢复可见以测试证据与人工验收记录为准；生产库零写入。

## 回滚

- 加列走幂等 `information_schema` 探查，不隐式 DROP；测试库如失败可 `ALTER TABLE ... DROP COLUMN hidden`（仅测试库，且在本任务控制范围内）。
- 代码改动按文件回退，不使用覆盖并行工作的 git 恢复命令；历史 `rejected` 行不动。

## 关闭与归档

REQ-200 行 S 条目全部达成、demo 门经用户裁决默认过、全量门禁通过后按 Achieved 关闭并移出 todo；壳 Retain 归档。生产补列已在人工窗口完成且只读核对形状一致，生产动作不冒充本任务完成前置。
