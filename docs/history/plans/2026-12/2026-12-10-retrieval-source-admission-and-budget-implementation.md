# 检索来源准入与取证预算实施（retrieval-source-admission-and-budget-implementation）

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-14
关联 ADR：ADR 0036（任务身份）；来源准入、预算分层与并行取证为用户 2026-12-09/10 拍板的实现决策，记录于本壳「过程与证据」，不改变标准规则，不另立 ADR
关联设计：[共享可信术语检索 W4](../2026-11/2026-11-17-implementation-shared-definition-retrieval.md)
关联 Tracker：`docs/trackers/todo.md` REQ-211（父任务：REQ-195，归档时台账已改挂 REQ-214）
归档判定：Retain（保留来源准入登记、预算分层与并行取证决策）

## 目标与成功标准

本行是 REQ-195「模型能力四路」下检索支线的子任务，是用户 2026-12-09/10 拍板的第二轮检索优化的 B 类实施壳。REQ-210 文档壳明确「来源接入与检索优化实施在用户拍板后另立 B 类壳推进，本壳不抢跑实现」，本壳即该另立壳。目标：解决 Round 1 六术语整体 unavailable 的根因（zh-wiki 延迟 5–12 秒超出 2.5 秒腿预算），按用户拍板设计落地英文维基交叉腿、预算分层、并行取证与行为化置信度标记。成功标准的唯一权威来源是任务台账 REQ-211 行（S1–S5）。本行不扩大 REQ-175、REQ-195 与 REQ-210 的冻结判据。

## 范围与非目标

范围：① 英文维基交叉腿——新增登记表 ZH_TO_EN_WIKI_TERMS（五枚：数学 Mathematics、物理学 Physics、天文学 Astronomy、哲学 Philosophy、马克思主义哲学 Marxist philosophy；高等数学不登记，其英文映射为语义陷阱），_jobs_for 对登记中文术语派发 en-authority 腿，数学站点仍由 ZH_TO_EN_TERMS 门控；② 预算分层与整批 deadline——维基腿 8 秒、数学站点腿 14 秒（实测 en-wiki 约 5.4–6.3 秒、mathworld 约 10.7–12.4 秒），整批 deadline_seconds 上调覆盖串行最坏，接线 max_concurrency；③ 腿间并行取证——asyncio.gather 并行四腿，尝试预算共享记账，按 LEG_ORDER 合并且中文优先；④ 行为化置信度标记——证据按来源权威层级排序，reasons 标记单源与弱正文，响应零新增字段（api-contracts.md §⑤「不合成统一定义或可信度小数」）；⑤ SOURCE_POLICY_VERSION 升版使旧缓存失效；⑥ api-contracts.md §⑤ 与 code-map.md 检索行同步；⑦ 六术语真机复测与 Round 2 评审文档。

非目标：不新增来源（Wikidata 与 arXiv taxonomy 候选归 REQ-210 文档线，本轮不实施；MIA、SEP、Britannica 排除不接入）；不改 ZH_TO_EN_TERMS（数学概念表）；不新增响应字段；不改前端；默认测试不访问公网、模型与业务库；高等数学维持中文单源且置信度封顶中。

## 前置条件

- Round 1 基线（tmp/retrieval-round-1/）：六术语整体 unavailable；根因是 zh-wiki 延迟 5–12 秒超出 2.5 秒中文腿预算触发 deadline_exceeded；六术语 en_term 为空，en/math/supplement 腿零任务。
- Round 2 来源适配实验（tmp/retrieval-round-2/）：五枚 en-wiki 映射实测引言（数学 2945 字符、物理 1349、天文 1270、哲学 2472、马哲 1153）；高等数学「Advanced mathematics」缺页、「Further Mathematics」824 字符质量差，不登记；mathworld 实测 10.7–12.4 秒。
- 用户拍板（评审文档 §四＋三问 Q&A）：置信度分层只做行为化（证据排序＋reasons 标记，不新增字段）；并行腿本轮实施；数学维持 zh-wiki＋en-wiki 双源现状，mathworld 不为数学登记。
- 现有测试设施：tests/test_retrieval.py 的 _FakeFetcher 模拟传输；治理门禁 test_plan_governance、test_tracker_governance。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 英文维基交叉腿 | 新增 ZH_TO_EN_WIKI_TERMS 五枚登记表；_jobs_for 对登记中文术语派发 en-authority 腿（A4、映射标题）；数学站点仍由 ZH_TO_EN_TERMS 门控 | 已实施 2026-12-10（`retrieval.py:231`、`test_zh_to_en_wiki_terms_registration`、`test_registered_zh_term_dispatches_en_wiki_cross_leg`） |
| W2 预算分层与整批 deadline | 维基腿 8 秒、数学站点腿 14 秒，整批 deadline_seconds 上调覆盖串行最坏，接线 max_concurrency | 已实施 2026-12-10（`LEG_BUDGETS`、`SOURCE_TIMEOUT_TIERS`、`test_budget_tiers_cover_measured_latencies`） |
| W3 并行取证 | asyncio.gather 并行四腿，MAX_ATTEMPTS_PER_TERM 共享记账，按 LEG_ORDER 合并且中文优先 | 已实施 2026-12-10（`test_legs_run_in_parallel`、`test_shared_attempt_budget_caps_parallel_legs`） |
| W4 行为化置信度标记 | 证据按来源权威层级排序，reasons 标记单源与弱正文，响应零新增字段 | 已实施 2026-12-10（`test_unregistered_zh_term_stays_single_source_and_marked`、`test_weak_body_marker_flags_thin_extracts_only`） |
| W5 契约与映射同步 | api-contracts.md §⑤（腿分层、预算、策略版本）、code-map.md 检索行 | 已实施 2026-12-10（TDD RED 6 failed → GREEN 42 passed，ruff 全绿） |
| W6 真机复测与评审 | 六术语真机重跑，对照 Round 1 基线出 Round 2 评审文档交用户评审 | 已实施 2026-12-10（`raw/evaluate-round2.json`、`2026-12-10-round2-domain-baseline.md`）；用户 2026-12-14 裁决已验收，逐条评分未填不构成关闭前置 |

## 过程与证据

- **2026-12-09**：Round 1 基线与 Round 2 来源适配实验完成并交付；用户评审与三问拍板记录（行为化置信度、并行腿本轮、数学维持双源）；探针脚本与结果 JSON 存 tmp/retrieval-round-1/ 与 tmp/retrieval-round-2/。
- **2026-12-10**：立本 B 类壳并登记台账 REQ-211（父任务 REQ-195）；REQ-210 文档壳明确实施另立本壳承接；TDD 实施启动——先写失败测试再改 retrieval.py。
- **2026-12-10**：W1–W5 落地——`ZH_TO_EN_WIKI_TERMS` 五枚（高等数学不登记）、`LEG_BUDGETS`（zh 8 / en 36 / zh 补充 8 / en 补充 28）、`SOURCE_TIMEOUT_TIERS`（wiki 8 / mathworld 等 14）、整批 deadline 与腿预算分离、`asyncio.gather` 四腿并行 + `_AttemptBudget` 共享记账、按 `LEG_ORDER` 合并且中文优先、`single_source_evidence` 与 `weak_body_evidence` 标记（阈值 150）。TDD：新增 T1–T8 后 RED 6 failed/36 passed，实施后 GREEN 42 passed；ruff 全绿；全量 4 failed/1141 passed，四条为既有基线（与本轮改动无关）。
- **2026-12-10**：W6 真机复测——`evaluate_round2.py` 进程内直调 `RetrievalService`（代理 127.0.0.1:7897），六术语全部 `ok`、整批 3250ms（Round 1 同口径全部 unavailable、单请求 5–12s 超时）；五枚登记术语取英文维基交叉证据，高等数学单源 + 双标记，马哲 zh stub 弱标记；证据原文、revision、sha256、fetched_at 落 `raw/evaluate-round2.json`，逐条对照见 `2026-12-10-round2-domain-baseline.md`。
- **2026-12-14 收尾用户裁决**：「确认完成，这是过时已完成任务，未来得及收口罢了，用户已经验收，可以直接收尾」。据此本壳按 Achieved 关闭：功能与真机复测已完成且用户验收，Round-2 逐条评分未填不构成关闭前置；任务描述与成功标准列冻结原文一字不改；台账 REQ-211 行原子移入 `completed.md`。
- **2026-12-14 收尾门禁实数**：`pytest tests -q --ignore=tests/contract` **1042 passed**（332.23s）；`ruff check backend tests` **All checks passed**；`pytest tests/contract -q` **138 passed / 4 failed**，四条均为计划已登记的既有基线（StatusBadge 过程编号、失效链接、未登记模块、两份 REQ-192 计划未镜像 todo），本轮零新增失败。
- **2026-12-14 收尾观察（不修改，用户裁决「仅记录观察不修改」）**：`RetrievalService` 默认整批 `deadline_seconds=120.0`，而现行 `api-contracts.md` §⑤ 与文档三 REQ-214 写 12s。该差异属后续文档线口径演进，不在 REQ-211 功能范围；变更归 REQ-214 文档线处理，本壳只登记事实，不改代码、不改契约、不改成功标准。

## 验证与验收

- 默认测试：tests/test_retrieval.py 全绿，含新增用例（五枚映射存在且高等数学缺席、en-wiki 腿派发、数学站点门控不变、新预算与整批 deadline 默认、并行记账、reasons 标记）；治理门禁 test_plan_governance、test_tracker_governance 全绿；ruff check 通过。
- 真机验收：六术语经本地探针复跑（代理 127.0.0.1:7897），不再整体 unavailable，五术语取得英文交叉证据；Round 2 评审文档（对照 Round 1 基线）交付并经用户评审。
- 响应零新增字段；api-contracts.md §⑤ 与实现对齐；code-map.md 检索行同步。

## 回滚

代码改动集中于 backend/qed_engine/services/retrieval.py 与两份架构文档；回滚即 retrieval.py 退回前一版本，SOURCE_POLICY_VERSION 不升版则旧缓存自然失效（无需缓存迁移）；零新表、零数据库改动。任一决策翻案时追加至本壳「过程与证据」重新裁决，不静默改写既有记录。

## 关闭与归档

本壳归档判定为 Retain（保留来源准入登记、预算分层与并行取证决策）。关闭条件（已满足）：W1 至 W5 实施完成、W6 真机复测完成且用户 2026-12-14 裁决已验收、门禁全绿。关闭动作：REQ-211 移入 completed.md；REQ-210 文档壳与本壳互不代为关闭。
