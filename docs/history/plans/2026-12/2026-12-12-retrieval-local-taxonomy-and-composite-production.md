# 本地分类表证据与组合词解析进生产（retrieval-local-taxonomy-and-composite-production）

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-14
关联 ADR：ADR 0036（任务身份）；本地证据边界、组合词两段检索、长度口径与证据上限为用户 2026-12-11/12 拍板的实现决策，记录于本壳「过程与证据」，不改变标准规则，不另立 ADR
关联设计：[检索需求与输入输出规范](../../../plans/2026-12-14-retrieval-requirements-and-io-spec.md)、[检索来源整理与评估库](../../../plans/2026-12-14-retrieval-sources-and-evaluation-library.md)、[检索评分优化演进轮](../../../plans/2026-12-14-retrieval-optimization-rounds.md)、[检索评估库与第三轮优化（已归档）](2026-12-11-retrieval-evaluation-library-and-round3-optimization.md)、[检索来源准入与取证预算实施（已归档）](2026-12-10-retrieval-source-admission-and-budget-implementation.md)
关联 Tracker：`docs/trackers/todo.md` REQ-213（父任务：REQ-195）
归档判定：Retain（保留本地证据边界、组合词解析与长度口径决策）

## 目标与成功标准

把用户 2026-12-11/12 裁决的 D4（本地分类表进生产）与 D5（组合词解析进生产）落进 `backend/qed_engine/services/retrieval.py`，使生产检索具备三类检索口径：领域检索给「概念 + 核心定义 + 关键方向」、课程检索只给概念、书籍检索不接受本地书目证据。成功标准的唯一权威来源是任务台账 REQ-213 行。REQ-212 是评估与优化壳（C 类，只出评估库与骨架），本轮是把已裁决项晋升为确定性契约的 B 类实施壳。

## 范围与非目标

范围：① **D4 本地分类表证据**——新增 `services/taxonomy.py` 只读 `dataset/raw/reference-taxonomies/` 的五份表（MSC 2020、GB/T 13745—2009、ACM CCS 2012、MOE 学科目录、arXiv；NSFC 停用），领域匹配 exact > 前缀 > 子串、层级过滤、结构证据渲染；② **D5 组合词解析**——`X（Y）` 拆两段，先判 Y 是否为本地区分表中 X 的下级方向，命中给「这是本地划分」证据、未命中按独立词条取范围证据，证据上限 4 条；③ **长度口径**——新增 `services/token_budget.py` 与 `services/excerpt_selector.py`，摘录先按语言字符上限（中 1000 / 英 4000，1:4）再按 token 1000 收口，整批预算由字符改 token；④ `DefinitionRequest.limit` 上限 3 → 4、`SOURCE_POLICY_VERSION` 升 w3；⑤ api-contracts.md 与 code-map.md 同步；⑥ 生产服务真机复跑同批案例供人评分。

非目标：不改 ZH_TO_EN_WIKI_TERMS 登记表（高等数学仍不登记英文映射）；不新增数据表、不改前端、不新增响应字段；不恢复 2026-12-10 停用的四源派发；不把导引原文或书籍库当证据；不代用户评分；默认测试不访问公网、模型与业务库。

## 前置条件

- 用户 2026-12-11 裁决：**只有 `dataset/raw/reference-taxonomies/` 内的证据算本地证据**；馆藏导引原文与书籍库（`qt_books`/8901/馆藏导引）内容用于书籍案例算**违规，给 0 分**。
- 用户 2026-12-11 裁决：**提交只提交证据文字**；只有领域（询问领域）才给本地证据说是或否；课程只探索概念，不需要其他。
- 用户 2026-12-11 裁决：**长度按 token 计**，中文约 1000 字、英文约 4000 字（1:4），再按 token 收口。
- 用户 2026-12-12 裁决：**组合词两段都查**——「其是否是一个方向例如研究代表研究者，学习代表学习者这个默认 OK，这是我们本地的划分；如果是高等数学就看该领域是否有这个方向，给证据」。
- 用户 2026-12-12 裁决：「数学（高等数学）需要两个证据，数学的证据和数学（高等数学）的证据，因此放宽是 4 个证据」。
- 六份本地分类表 MD 已落 `dataset/raw/reference-taxonomies/`；`tmp/tool/retrieval-round-3/` 已有 Round 3/4 优化层与评估库。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 本地分类表索引 | 新增 `services/taxonomy.py`：五表解析、领域匹配序、层级过滤、上级链与下级条目渲染、`direction_match` 方向判定；NSFC 停用保留可复活 | 已实施 2026-12-12（`tests/test_taxonomy.py` 12 passed） |
| W2 token 口径与摘录筛选 | 新增 `services/token_budget.py`、`services/excerpt_selector.py`：CJK 1.0/英文词 1.3/标点 0.25；段落分类定义>历史>方法>应用>范围，保留定义/范围/方法 | 已实施 2026-12-12（`tests/test_token_budget.py` 9 passed） |
| W3 组合词解析与证据上限 | `parse_composite_term` 拆 `X（Y）`；先判本地方向、未命中取范围证据；`limit` 上限 3→4，组合词取 4 条 | 已实施 2026-12-12（`tests/test_retrieval.py` 组合词两用例通过） |
| W4 本地证据接入检索服务 | `RetrievalService(taxonomy=...)` 注入索引；领域查询追加 `local-*` 结构证据（`#domain`/`#direction`）；索引缺席时降级为纯网络腿 | 已实施 2026-12-12 |
| W5 长度与批次预算改造 | 摘录按语言字符上限（中 1000 / 英 4000）后按 token 1000 筛段；整批预算字符 16000 → token 6000；`SOURCE_POLICY_VERSION` 升 w3 | 已实施 2026-12-12 |
| W6 契约与映射同步 | `docs/architecture/api-contracts.md` §⑤（limit 上限、本地证据边界、组合词、长度口径、策略版本）、`code-map.md` 四行（检索、taxonomy、token_budget、excerpt_selector） | 已实施 2026-12-12 |
| W7 真机复评与交人评分 | 生产服务真机跑 R0 六案例 + C 四案例，逐条列证据原文与 token 数交用户评分；书籍案例只挂外部书目证据 | 已关闭（2026-12-14 用户裁决移交其他任务：本壳关闭以 D4/D5 落地与三类检索口径为准，W7 属其他任务的收尾目标，不构成本行成功标准；真机证据见 `tmp/tool/retrieval-round-3/ROUND5-EVIDENCE.md`，第六轮基线见 `evaluation/retrieval/`） |

## 过程与证据

- **2026-12-11**：用户裁决本地证据边界（只认 `reference-taxonomies/`）、组合词两段检索、token 长度口径与「书籍用本地库算违规给 0 分」；REQ-212 评估库壳记录 11 案例评分与 O1–O8 骨架。
- **2026-12-12**：授权 D4/D5 进生产，立本 B 类壳并登记 REQ-213。探针确认关键事实：`高等数学` 在本地五表中**零命中**（`grep` 高等数学/微积分 均无条目），中文维基导言仅 74 字；英文对应词条 `Further Mathematics` 600 字、`Calculus` 1209 字；GB/T 720 哲学子树含 `72010 马克思主义哲学` → `7201010 辩证唯物主义` 等 4 条；`math-research.json` 的方向轴为 分析学/代数学与数论/几何与拓扑 + 分支 计算与统计。
- **2026-12-12**：`services/taxonomy.py` 首版父子用文件内局部下标，多表合并后父链指错条目（`search("哲学")` 返回 MSC 的 `35J88`），改为追加到全局列表并以全局下标记父子后修复；`tests/test_taxonomy.py` 12 passed。
- **2026-12-12**：`tests/test_retrieval.py` 原 43 passed 在改动后 2 failed，均为**授权内的契约变更**——`max_batch_chars` 改名 `max_batch_tokens`、`limit=4` 由 422 变 200；按新契约改写两用例后 50 passed。
- **2026-12-12**：全量默认测试 **1032 passed**（183.76s），ruff 全绿。
- **2026-12-12**：契约门禁 4 failed 均为**既有基线**（`code-map.md` 的 `StatusBadge` 过程性编号、`knowledge-point-exploration-ui.md` 失效链接、web-ui/scripts 未登记模块、两份 REQ-192 计划未镜像 todo），与本轮改动无关，按纪律不修。
- **2026-12-12**：生产服务真机复跑（代理 127.0.0.1:7897）三轮迭代：
  ① 首轮发现段落分类误判——物理学中文维基把「对人类文明的贡献」应用段留下、英文维基 Mathematics 留下「widely used to model」应用段；改为**标记计数**判定（同分按 定义>历史>应用>方法>范围）后，Mathematics 摘录 2091→1357 字、Physics 675→224 字，只留定义段。
  ② 用户指出「wikipedia-zh 算不上证据」后加 `STUB_EXTRACT_CHARS=80` 短桩剔除，马克思主义哲学中文维基 55 字被剔（reasons 记 `stub_evidence_dropped`）。
  ③ 短桩剔除一度误伤组合词范围段（高等数学 74 字被剔导致「两段都查」落空），改为**组合词不做短桩剔除**后恢复 4 条证据。最终 R0 六案例全 `ok`，`数学（高等数学）` 4 条（本地数学 166 字 + zh-wiki 数学 121 字 + en-wiki Mathematics 1357 字 + zh-wiki 高等数学 74 字），马克思主义哲学 2 条（本地 105 字 + en-wiki 1151 字）；C 四案例全 `ok` 各 2 条。证据原文见 `ROUND5-EVIDENCE.md`。
- **2026-12-12**：书籍外部书目证据由子代理落盘 `tmp/tool/retrieval-round-3/raw/book-evidence-r5.json`（OpenLibrary + Crossref 真实返回；Google Books 全线 429 已如实记录）。六本书均有可核对的题名/作者/年份/出版社或 DOI，例如 `Algebra`（Artin）Crossref DOI `10.1007/978-3-0348-9124-0`、`The red book of varieties and schemes`（Mumford）OpenLibrary `OL2717254W`。**本地书籍库证据不计入**。
- **2026-12-14 收尾用户裁决（关闭依据）**：用户原话「按照 achieved 收尾，但并不是按照 W7 收尾，这和本身的功能没有关系，要的是『D4（本地分类表进生产）与 D5（组合词解析进生产）落进 backend/qed_engine/services/retrieval.py，使生产检索具备三类检索口径：领域检索给「概念 + 核心定义 + 关键方向」、课程检索只给概念、书籍检索不接受本地书目证据』，完成这些功能才算收尾，W7 是别的任务的收尾目标」。据此本壳关闭以功能落地（S1–S4）与用户功能验收为准，W7 的评分目标归其他任务，不构成本行成功标准；S 列冻结原文一字不改，只在本节记录裁决。
- **2026-12-14 收尾门禁实数**：默认测试（排除 contract）`pytest tests -q --ignore=tests/contract` **1042 passed**（273.82s）；`ruff check backend tests --cache-dir tmp/ruff-cache` **All checks passed**；契约门禁 `pytest tests/contract -q` **138 passed / 4 failed**，四条为计划既有基线（`code-map.md` 的 `StatusBadge` 过程性编号、`knowledge-point-exploration-ui.md` 失效链接、web-ui/scripts 未登记模块、两份 REQ-192 计划未镜像 todo），与本轮改动无关、零新增；运行 `RetrievalService` 的 24 案例第六轮真机基线见 `evaluation/retrieval/runs/round6.md`（用户反馈「第六轮没有发现问题」，功能验收通过）。

## 验证与验收

- 默认测试：`tests/test_retrieval.py`（50）、`tests/test_taxonomy.py`（12）、`tests/test_token_budget.py`（9）全绿；全量 `pytest tests --ignore=tests/contract` **1032 passed**；`ruff check` 全绿。
- 契约门禁：`pytest tests/contract` 138 passed / 4 failed，四例逐条比对确认为既有基线（见「过程与证据」），本轮新增模块与测试文件已在 `code-map.md` 与测试清单登记。
- 真机验收：`RetrievalService` 生产链路第六轮真机跑通 24 案例基线（`evaluation/retrieval/runs/round6.md`），用户反馈「第六轮没有发现问题」即功能验收通过；Round 5 十案例证据原文见 `tmp/tool/retrieval-round-3/ROUND5-EVIDENCE.md`。书籍案例只挂外部书目证据（OpenLibrary/Crossref），本地书目证据不计入。
- 功能口径核账：领域检索给「概念 + 核心定义 + 关键方向」、课程检索只给概念、书籍检索不接受本地书目证据——三类口径在 `services/retrieval.py` 与 `services/taxonomy.py` 落地，由定向测试逐条锚定。
- 响应零新增字段；`api-contracts.md` §⑤ 与实现一致。

## 回滚

代码改动集中在 `services/retrieval.py` 与新增的 `taxonomy.py` / `token_budget.py` / `excerpt_selector.py`、`api/main.py` 一行接线，以及两份架构文档与测试。回滚即删除三个新增模块、还原 `retrieval.py` 的 `limit` 上限与批次预算口径，并把 `SOURCE_POLICY_VERSION` 退回 `w2-2026-12-10`（缓存键随之失效，无需迁移）。零新表、零数据库改动、零前端改动。任一决策翻案时追加至本壳「过程与证据」重新裁决，不静默改写既有记录。

## 关闭与归档

本壳归档判定为 Retain（保留本地证据边界、组合词解析与长度口径决策）。关闭条件（按 2026-12-14 用户裁决）：D4/D5 落进生产检索服务、三类检索口径具备、门禁全绿、用户功能验收通过；W7 评分目标归其他任务，不构成本行关闭前置。关闭动作：REQ-213 移入 completed.md；REQ-212 评估壳与本壳互不代为关闭。
