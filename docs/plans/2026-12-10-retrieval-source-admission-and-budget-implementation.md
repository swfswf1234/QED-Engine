# 检索来源准入与取证预算实施（retrieval-source-admission-and-budget-implementation）

状态：In Progress
任务类型：B
最后更新：2026-12-10
关联 ADR：ADR 0036（任务身份）；来源准入、预算分层与并行取证为用户 2026-12-09/10 拍板的实现决策，记录于本壳「过程与证据」，不改变标准规则，不另立 ADR
关联设计：[共享可信术语检索 W4](2026-11-17-implementation-shared-definition-retrieval.md)
关联 Tracker：`docs/trackers/todo.md` REQ-211（父任务：REQ-195）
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
| W1 英文维基交叉腿 | 新增 ZH_TO_EN_WIKI_TERMS 五枚登记表；_jobs_for 对登记中文术语派发 en-authority 腿（A4、映射标题）；数学站点仍由 ZH_TO_EN_TERMS 门控 | 未开始 |
| W2 预算分层与整批 deadline | 维基腿 8 秒、数学站点腿 14 秒，整批 deadline_seconds 上调覆盖串行最坏，接线 max_concurrency | 未开始 |
| W3 并行取证 | asyncio.gather 并行四腿，MAX_ATTEMPTS_PER_TERM 共享记账，按 LEG_ORDER 合并且中文优先 | 未开始 |
| W4 行为化置信度标记 | 证据按来源权威层级排序，reasons 标记单源与弱正文，响应零新增字段 | 未开始 |
| W5 契约与映射同步 | api-contracts.md §⑤（腿分层、预算、策略版本）、code-map.md 检索行 | 未开始 |
| W6 真机复测与评审 | 六术语真机重跑，对照 Round 1 基线出 Round 2 评审文档交用户评审 | 未开始 |

## 过程与证据

- **2026-12-09**：Round 1 基线与 Round 2 来源适配实验完成并交付；用户评审与三问拍板记录（行为化置信度、并行腿本轮、数学维持双源）；探针脚本与结果 JSON 存 tmp/retrieval-round-1/ 与 tmp/retrieval-round-2/。
- **2026-12-10**：立本 B 类壳并登记台账 REQ-211（父任务 REQ-195）；REQ-210 文档壳明确实施另立本壳承接；TDD 实施启动——先写失败测试再改 retrieval.py。

## 验证与验收

- 默认测试：tests/test_retrieval.py 全绿，含新增用例（五枚映射存在且高等数学缺席、en-wiki 腿派发、数学站点门控不变、新预算与整批 deadline 默认、并行记账、reasons 标记）；治理门禁 test_plan_governance、test_tracker_governance 全绿；ruff check 通过。
- 真机验收：六术语经本地探针复跑（代理 127.0.0.1:7897），不再整体 unavailable，五术语取得英文交叉证据；Round 2 评审文档（对照 Round 1 基线）交付并经用户评审。
- 响应零新增字段；api-contracts.md §⑤ 与实现对齐；code-map.md 检索行同步。

## 回滚

代码改动集中于 backend/qed_engine/services/retrieval.py 与两份架构文档；回滚即 retrieval.py 退回前一版本，SOURCE_POLICY_VERSION 不升版则旧缓存自然失效（无需缓存迁移）；零新表、零数据库改动。任一决策翻案时追加至本壳「过程与证据」重新裁决，不静默改写既有记录。

## 关闭与归档

本壳归档判定为 Retain（保留来源准入登记、预算分层与并行取证决策）。关闭条件：W1 至 W6 全部完成、真机复测经用户验收、门禁全绿。关闭动作：REQ-211 移入 completed.md；REQ-210 文档壳与本壳互不代为关闭。