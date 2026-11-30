# 目录腿容错回定位与「名以正文为准」・两本书梳理跑通（kp-toc-tolerant-relocate-and-body-name）
<!-- HIST-SUMMARY
任务ID：REQ-153
主题：目录腿容错回定位与「名以正文为准」・两本书梳理跑通
结论：Partial
关闭日期：2026-11-06
承接文档：knowledge-analysis.md
-->


状态：In Progress
任务类型：B
最后更新：2026-11-06
关联 ADR：[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项 demo 门）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（判据正本在台账行、过程落本壳）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（零新列零 DDL 的约束来源）、
[ADR 0029](../../adr/v1.1/0029-tracker-round-hierarchy-and-row-scope-cap.md)（本行＝知识点梳理模块细则行，
回指模块总任务行 REQ-151）
关联设计：[knowledge-analysis.md](../../../../Axiom-Flow/docs/design/knowledge-analysis.md) `KA-33`／`KA-38`／
`KA-41`（被延长的三条既有判据）与本轮新增 `KA-49`／`KA-50`、
[cross-project-contracts.md](../../../design/cross-project-contracts.md) §6 提升腿口径（净名向共享表的搬运）、
[api-contracts.md](../../../architecture/api-contracts.md) §④（本轮零新透传，只声明 AF 侧判据变化）
关联 Tracker：docs/trackers/todo.md（REQ-153 任务行登记在知识点梳理段子分组；承载对方的 PLAN-026 W28）
归档判定：Retain（六枚脏锚的失配形分类与「重跑目录腿在旧判据下救不回其中四枚」的实测读数不可再生，
它是任何后续回定位判据改动的对照基线）

> **用户 2026-11-06 裁决（本行立项出处）**：三问核查后出裁＝**丙**（AF 补回定位判据，随后重跑目录腿自动
> 定位），并明示「真实调用中处理过程都应该是 AF 端进行操作，8900 主要提供 LLM 调用接口和给前端传值，
> 按照这个方案进行代码改造，我给你授权改造 AF 代码」。同轮三裁：① 脏锚修法由「人工逐枚改锚」改判为丙；
> ② 习题集走「AF 加角色入参并分流目录腿」（本行不含，另登待办）；③ 在册脏名由「AF 条目名清洗判据补腿」
> 承载，本行以 `KA-50`「名以正文为准」吸收其全部效果。改码授权＝逐轮授予，下一轮须重新取得。

## 目标与成功标准

**目标**＝让 b05《数学分析原理》与 b07《数学分析习题集》的知识点梳理跑通到预期效果：目录行的锚点落在
正文页而不是书自身的目录页，行名写成正文的拼法（净名，随 `norm_key` 一起稳定），从而内容批能按节取材、
学习面不再出现脏名与「未梳理」。判据位＝AF 的 `KA-49`（容错回定位第二遍）与 `KA-50`（名以正文为准）。

条目化判据正本在台账行（ADR 0023）；行内 S1~S5 与本壳工作项的对应＝S1→W2、S2→W2、S3→W1（demo 门）、
S4→W3、S5→W4。

## 范围与非目标

**范围内**：

- **容错回定位（AF 侧）**＝第一遍「去空白前缀」查不中的条目，再过一趟 `_fold_math` 比对（数学定界符与
  宏壳折算、希腊宏名折字符、标点全删、相邻两块拼接、断词近似），仍只接受 `印刷页＋偏移 ± slack` 窗口内
  命中；偏移标定与页级复核（`KA-33`）继续只吃第一遍读数。
- **名以正文为准（AF 侧）**＝正文里有折叠同形的标题行时，成行名字与 `norm_key` 取那一行；判据不读偏移，
  保证逐页早落与定稿重算两趟给同一份名字（`KA-40` 的三列改写面一字不动）。
- **取证留档（根侧）**＝六枚在册脏锚的应在页／应在块与五形失配分类，只读取证已做完并进本壳。
- **跑通两本书的执行窗口（人工发令）**＝整本目录腿一轮 → b05 分段 content 批 → b07 按章＋节坐标形态。

**非目标（各给指针）**：

- 习题集角色入参与目录腿分流（裁决②）＝已登待办行 REQ-154（支线・高・待开始，锚 `../design/cross-project-contracts.md`），本壳零改 `af_books` 与批次入参形状；
- 人工补锚控件＝2026-11-05 令已撤出，本壳不复活该通道（改锚一律走重跑目录腿）；
- 内容批的覆盖率与「未梳理」文案＝REQ-150；确认位与提升门＝REQ-148／ADR 0029；
- 8900 与 8903 本轮零改码（新架构原则＝处理过程一律在 AF 端，8900 只透传与供 LLM 调用）。

## 现网取证（2026-11-06，只读）

取证脚本与原始读数＝`.qoder/tmp/probe_reanchor.py`／`probe_reanchor.txt`／`probe_reanchor_body.py`／
`probe_reanchor_body.txt`／`probe_b05_p92_98.txt`（引擎判据直调 AF 模块，零写库）。

| 书 | 引擎读数（判页／偏移／条目·命中·未定位） | 脏锚枚数 |
| --- | --- | --- |
| b05（317 页） | 目录页 [5, 7, 8]，偏移 8，条目 158／命中 104／未定位 54 | 锚落目录页的在册行 6 枚（其中 `重要符号表` p5 属符号页撞上目录形状，非脏锚） |
| b07（439 页） | 目录页 [7, 8, 9]，偏移 9，条目 90／命中 84／未定位 6；`GET /pages` 有 4 页因 `heading` 缺 `level` 严格校验失败 | 1 枚 |

| 节点 | 在册名 | 现锚 | 应在页／块（实测正文原文） | 失配形 |
| --- | --- | --- | --- | --- |
| `afkp-f3bdab5f3d02` | `数 e` | p7 blk1（目录页） | p62 blk11 `数 $e$` | 数学定界符 |
| `afkp-1c8c7a0bed99` | `Γ函数` | p8 blk1 | p181 blk11 `$\Gamma$ 函数` | 希腊宏名 |
| `afkp-6e7b1e3f29a0` | `$\mathscr{L}^2$ 类的函数` | p8 blk2 | p305 blk2 `$\mathcal{L}^2$ 类的函数` | 宏壳异形 |
| `afkp-cee53be7edef` | `第6章 RIEMANN-STIEI. TJES积分` | p7 blk1 | p115 blk0 `第 6 章 RIEMANN-STIELTJES 积分`（连带修 `第5章 微分法` 的 99..99 ⇒ 99..114） | OCR 断词掉字 |
| `afkp-3b9b932264e6`（b07） | `§ 2. 反函数的导数。用参数形式给出的函数的导数.隐函数的导数` | p7 blk1 | p93 blk17 `§ 2. 反函数的导数. 用参数形式给出的函数的导数.` ＋ blk18 `隐函数的导数` | 标题折两块 |
| `afkp-6ffd354658e2`（b05 第4章） | `习题` | p7 blk1 | **正文无该标题块**（p92–p98 全块转储确认，习题直接以 `1. 设 $f$ 是定义在 $R^1$ …` 起） | 无标题块（丙方案救不回，维持未定位披露） |

另两条已核事实（同轮三问的根因位）：问题1＝b05 从未发过覆盖 p21–317 的 content 批（`af_operations` 只有
`afkp-4d163932193f` p1–20 一枚），b07 零 content 批 ⇒「未梳理」是如实读数；问题2＝AF 全局无书目角色入参，
习题集按教材梳理；在册 live 行全部 `confirmed=0` ⇒ 整本重跑目录腿会按 `KA-36` 作废旧候选（b05 118 行、
b07 92 行），b05 反正要整本补内容、b07 的 53 枚节级总结本就该随裁决② 退役，故取「判据补腿＋重跑」而非
「就地补锚面」。

## 前置条件

1. 用户逐轮授权本仓改 Axiom-Flow 代码（2026-11-06 已授予，范围＝本壳 W2 的判据落地件）；AF 的 git 提交与
   推送仍归对方会话。
2. 8902 重启归人工（不热重载）；发批、写库、模型调用一律人工发令。
3. `KA-49`／`KA-50` 条文已先于代码落档（裁决先落文档）。

## 工作项

| ID | 工作项 | 落点 | 依赖 | 状态 |
| --- | --- | --- | --- | --- |
| W1 | **demo 门**＝真机 b05 整本目录腿重跑一轮（人工发令），读到：上表五枚脏锚的锚点页落在正文页且行名为正文拼法，`习题` 仍按未定位披露；到门暂停待人工验收，不径直冲进内容批 | 8902 真实批次＋8903 梳理屏读回 | W2 | **已跑 2026-11-07（批次 `afkp-95cecb96f776`，p1–317，经 8900 透传面受理）＝demo 门读数待人工验收**：`status=ok`、`outline_rows=113`（旧候选 116 行按 `KA-36` 让位）、`failed_chapters=0`／`failed_sections=0`、`dropped_toc_pages=[]`、`unlocated_outline_entries=["习题"]`、`outline_fallback_pages=[8]`。四枚可回定位脏锚全部落正文页且块号与「现网取证」表应在值逐枚相同：`数 $e$` p62 blk11（原 p7）、`$\Gamma$ 函数` p181 blk11（原 p8）、`$\mathcal{L}^2$ 类的函数` p305 blk2（原 p8）、`第 6 章 RIEMANN-STIELTJES 积分` p115 blk0（原 p7；OCR 脏名同时消失）；`第5章 微分法` 区间同时由 99..99 修成 99–114。`习题` 一枚维持未定位披露（正文无标题块，如设计）。**demo 门到此暂停，未发内容批**；见下条残留 |
| W2 | **AF 判据落地（TDD 先红后绿）**＝`_fold_math`＋`BodyNameIndex`／`BodyReading`＋`pick_in_window`（纯函数面），`build_outline` 两趟成行共用 `_anchor_from_body`（一处给锚与名），`_verify_outline_entries` 坏行面收窄为两遍都不中；五形各一条用例＋「第一遍读数逐字不变」「偏移标定不吃容错读数」「家具块不进候选」三条反向断言 | `Axiom-Flow/src/axiom_flow/normalize/toc.py`、`orchestrator/knowledge.py`、`tests/unit/test_normalize.py`、`tests/unit/test_knowledge_pipeline.py` | 前置 1／3 | 已实施（2026-11-06，TDD 先红后绿）＝纯函数面先 `ImportError`（`BodyNameIndex` 未在册，`TestTolerantBodyMatch` 13 枚收集期即炸）后 `tests/unit/test_normalize.py` 全量绿；编排面 `TestTolerantRelocate`＋`TestBodyNameWins` 首跑 **6 failed／4 passed** → 定向 **10 passed**；AF 全量 **1268 passed／18 skipped（52.46s）**、`ruff check src tests scripts` 全绿。全量首跑另抓到一处真缺陷：近似桶缺键时 `list + ()` 抛 `TypeError`（定向用例两把桶都非空遮不住，由两枚旧例撞出），默认值改 `[]` 后复绿。口径随步一句＝近似腿只在单块首行上判。详见对方 PLAN-026 W28 行与同日「过程与证据」行 |
| W3 | **净名搬运复验（根侧只读＋消费）**＝目录腿重跑后，提升腿写进共享表的 `name` 与 `af_kp` 净名同值可指认；学习面脏名（现网 11 处命中）计数下降并可逐条对账；本壳不因此改根侧任何写面 | `backend/qed_engine/services/learn/`（只读对账） | W1 | 未开始（排在 W1 之后） |
| W4 | **门禁与两侧文档随步**＝AF 全量 `pytest`＋`ruff`、根侧契约＋全量＋`ruff`；`code-map.md` 落点行、`api-contracts.md` §④ 的 AF 判据变化一句、PLAN-026 W28 与过程与证据节、本壳与台账行回填 | 两侧 `docs/` 与测试 | W2 | 已执行（2026-11-06）＝AF 全量 **1268 passed／18 skipped（52.46s）**＋`ruff check src tests scripts` 全绿；根侧 `pytest tests -q` **926 passed（69.51s，含契约与治理门）**＋`ruff check backend tests` 全绿。文档随步六处＝AF `code-map.md` 两行（`normalize/` 补三件纯函数落点、`orchestrator/knowledge.py` 补 `_anchor_from_body` 与 `KA-29~KA-50`）、`KA-49` 条文补「近似只在单块首行上判」一句、PLAN-026 W28 状态与同日过程与证据行；根侧 `api-contracts.md` §④ 新增「丙案起的判据增量」一段、本壳 W2／W4 与过程与证据、REQ-153 行状态改 `In Progress`（W1／W3 仍待人工发令） |

## 过程与证据

- **2026-11-06**：三问取证定档（只读）。引擎判据直调结果与六枚脏锚单见「现网取证」两张表；实测证明
  **在旧判据下重跑目录腿也救不回其中四枚**（正文没有可前缀命中的标题块），故丙方案的判据补腿是必要条件
  而非优化。取证脚本三件留在 `.qoder/tmp/`，`.qoder/tmp/probe_reanchor_body.txt`（830 行）是逐块原文读数。
- **2026-11-06**：blast radius 核定。读 `finalize_batch`（`KA-36`／`KA-13`）与库内 live 行背书位读数，
  确认全部 `confirmed=0` ⇒ 整本重跑目录腿将作废旧候选（b05 118、b07 92），据用户裁决② 对 b07 节级总结的
  处置与「b05 反正要整本补内容」两条，取重跑而非就地补锚。
- **2026-11-06**：裁决落文档（先文档后码）。AF 侧 `KA-49`／`KA-50` 两条成文、`KA-38` 加「两遍都不中」
  指针一句、PLAN-026 登 W28 工作项；根侧本壳与 REQ-153 台账行登记。名字判据不读偏移这一条在落档时定死，
  理由是 `KA-40` 的「同批改写面只有锚、序、挂父三列」——名字若随偏移读数变就会永久留在行里。
- **2026-11-06**：W2 落码（AF 侧，逐轮授权范围内，TDD 先红后绿）。**红证**两份留 `.qoder/tmp/`：
  `red_w2_normalize.txt`＝`TestTolerantBodyMatch` 13 枚收集期 `ImportError`（`BodyNameIndex` 未在册；两份测试
  同场跑时红证被收集期中止遮住，故分文件各跑一次），`red_w2_pipeline.txt`＝编排面 6 failed／4 passed（4 枚
  本就应绿的是反向断言，不构成红证）。**绿证**＝定向 10 passed（`green_w2_pipeline.txt`）、AF 全量
  1268 passed／18 skipped 52.46s（`green_w2_af_full.txt`）、`ruff` 全绿（`green_w2_af_ruff.txt`）。
  全量首跑抓到定向用例遮不住的一处真缺陷：`BodyNameIndex` 近似桶按首／尾字符两把存，缺键时返回默认 `()`
  与另一把的 `list` 相加抛 `TypeError`——两枚旧例（偏移标定不出的两条断言）撞上，修法＝默认值改 `[]`。
  同轮把「近似腿只看单块首行」补进 `KA-49` 条文：拼接候选若也进近似桶，`第 6 章 RIEMANN-STIELTJES 积分 正文。`
  以 ratio 0.957 混进候选面，最早一枚落在目录页自己，`KA-50` 的净名就换不出来。
- **2026-11-06**：W4 门禁与两侧文档随步。根侧 `pytest tests -q` 926 passed（69.51s，`green_w4_root_full.txt`）、
  `ruff check backend tests` 全绿；首轮契约红一枚＝`test_todo_plan_rows_exactly_mirror_active_plan_bodies`
  要求台账行链接标题与壳 H1 逐字相同，登记行时把标题写成「名以正文为准」带引号形而壳 H1 没带 ⇒ 壳 H1 随
  行改（行的链接文案是台账里唯一可见的那一份，保留引号形）。随步落点六处见 W4 行。
- **2026-11-06**：裁决② 的另半登记＋文档改动后的门禁复跑。**登记**＝习题集角色入参与目录腿分流已登
  REQ-154（支线・高・待开始，锚 `../design/cross-project-contracts.md`，行内回指本壳「范围与非目标」），
  本壳判据与 S 列一字未动；该行按 ADR 0021 属承载轮的细则行，普通任务轮声明的是 **承载轮** 而非分层轮，
  故不触发 G8d 的壳锚要求，发令时再按一任务一行一壳建承载壳。**复跑读数**＝AF 侧文档三份
  （`knowledge-analysis.md` 的 `KA-49`／`KA-50`、`code-map.md` 两行、`PLAN-026` 的 W28）改动后
  `pytest tests -q` 1268 passed／18 skipped（52.87s，`green_w4b_af_full.txt`）、`ruff check src tests scripts`
  全绿；根侧 `pytest tests -q` 926 passed（64.96s，含契约守护，`green_w4b_root_full.txt`）、
  `ruff check backend tests` 全绿。S1／S2／S3／S5 由此达成，S4（真机整本目录腿一轮）仍待人工发令＝8902 不热重载。

- **2026-11-07 REQ-153 W1 demo 门真跑（b05 整本目录腿，批次 `afkp-95cecb96f776`）**：经 8900
  `POST /api/v1/kp-jobs` 受理（`stage=outline`、p1–317、202），总耗时约 23 分钟（TOC 段两次模型调用
  `n_gen` 约 7.4k／10.1k，解码 23.3–23.6 t/s），`status=ok`。**归位读数**＝四枚可回定位脏锚逐枚对上
  「现网取证」表应在页／块（`数 $e$` p62 blk11、`$\Gamma$ 函数` p181 blk11、`$\mathcal{L}^2$ 类的函数`
  p305 blk2、`第 6 章 RIEMANN-STIELTJES 积分` p115 blk0），脏名零残留；`第5章 微分法` 的 99..99 同步
  修为 99–114；`习题`（第4章）按设计维持未定位披露（`unlocated_outline_entries=["习题"]`）；
  `dropped_toc_pages=[]`、`failed_chapters=0`／`failed_sections=0`；在册 113 行、`superseded_rows=116`；
  `review_flags=0`。**按 W1 约定到门暂停，未发内容批。**
- **2026-11-07 同日新发现（待裁，本壳不代裁）**＝未定位的 `习题` 行仍以目录页锚 p7 在册
  （`afkp-91dec518f747`，父＝第4章，`toc_role=reference`／`toc_kind=exercise`），树序派生区间
  **p7–98**（第4章正文止于 p98）。内容腿按 `KA-43`「锚在目录页的行跳过」自动跳过它（进
  `skipped_unlocated`），六段⑤以前无污染；但**教材侧习题腿 `extract_exercise_items` 没有这道跳过**，
  一旦发 b05 的 `stage=exercise`，会按 p7–98 扫行首题号，把第1–3章（p26–28／p44–48／p75–80）的题行
  重复挂到第4章 `习题` 节点下。处置候选（只列供裁）：甲＝未定位行不参与切段（读面区间记空并披露）；
  乙＝习题腿补同一道目录页跳过；丙＝人工补锚（正文无该标题块，补锚也不解决，须人工指定区间）。
- **2026-11-07 裁决②（乙案）**：未定位 `习题` 行的处置由用户裁「乙＝习题腿补同一道目录页跳过」。落码归 AF
  `extract_exercise_items`，判据与内容腿 `KA-43` 同源（`span.page_start ∈ 目录页集合` 即跳过并在台账披露），
  根侧零改；教材侧习题腿因此不会把第1–3章题行重复挂到第4章。甲、丙不采纳：甲改读面区间语义（超出本壳范围），
  丙在正文无该标题块时补不出有效锚。先红后绿，红证与绿证补入本节。

- **2026-11-07 乙案落码（AF 侧，逐轮授权范围内，TDD 先红后绿）**：`extract_exercise_items` 增一道目录页跳过
  ——`toc_pages` 由 `toc_entries` 认页（与内容腿同源、零模型调用），`span.page_start` 命中即整段不发，段名进
  `ExerciseItemBuild.skipped_unlocated`，并在 `run_knowledge_job` 的 `unlocated_outline_entries` 里与内容腿披露
  合流；AF `knowledge-analysis.md` 的 `KA-53` 补一句同源判据与理由。**红证**＝`TestExerciseStage` 定向
  1 failed／5 passed（新例照发落了 2 枚重复题行，`.qoder/tmp/red_ex_toc_skip.txt`）；**绿证**＝定向 6 passed、
  AF 全量 1413 passed／18 skipped（59.72s，`.qoder/tmp/green_yi_af_full2.txt`）、`ruff check src tests scripts`
  全绿（`.qoder/tmp/green_yi_af_ruff2.txt`）。零 DDL 零新端点，根侧零改码；AF 提交与推送归对方。
- **2026-11-07 乙案真机（b05 教材侧整本习题批 `afkp-34187178a88f`）**：8902 重启加载新码后经 8900 受理
  （`stage=exercise`、p1–317，202），`status=ok`；`exercise_item_rows=260`、`failed_sections=0`、
  `superseded_rows=0`，台账 `unlocated_outline_entries=["习题"]` 点名未定位段。**污染判据**＝十枚习题段各
  17–32 枚题行，题行页区间都落在本段锚页起算的正文页（26–28／44–47／75–80／108–114／131–135／156–161／
  185–192／224–230／270–280／310–312），第4章未定位的 `习题`（`afkp-91dec518f747`，锚 p7）**零子行**——
  第1–3章的题行没有被重复挂到它下面。本腿零模型调用；8902 重启经 8900 控制面执行（pid 27700，健康 `ok`）。
## 验证与验收

- W2 的门禁＝AF 定向用例（先红后绿，红证要留在本节日期行）＋全量 `pytest tests -q`＋`ruff check src tests scripts`；
  W4 再加根侧 `pytest tests/contract -q`＋根全量＋`ruff check backend tests`。
- W1 的验收＝真机读数：五枚脏锚的 `anchors` 页号与块号逐枚可指认对上「现网取证」表的应在页／块，
  行名等于正文拼法；`result.unlocated_outline_entries` 里 `习题` 仍在册且锚回目录页。
- 反向验收＝`重要符号表`（p5）不因容错趟变成 49 枚假章：`dropped_toc_pages` 与改造前逐页相等。

## 回滚

判据只在「第一遍不中」时启用，回滚＝撤 `KA-49`／`KA-50` 两条并复原 `build_outline` 的成行两处调用；
零 DDL、零新列、零新端点，库面无须迁移。已在册行不回改（`KA-13`／`KA-18`），故重跑批次由人工决定，
失败批次按 `KA-9` 的启动期归一处置。

## 关闭与归档

W1~W4 全达成 ⇒ `Achieved`；只到 W2（真机窗口未发令）⇒ `Partial` 并把 W1／W3 挪待做行。
归档判定 Retain（取证表是不可再生的对照基线）；关闭时按 `qed-closeout` 做台账迁移与索引登记。

- **2026-11-07 关闭（Partial，用户裁决）**：S1／S2／S3／S5 达成（读数见 W2／W4）；S4 仅 b05 达成（批次 `afkp-95cecb96f776`），b07 目录腿与净名搬运复验未跑，余项并入 REQ-159。本壳 Retain 归档 `docs/history/plans/2026-11/`。
