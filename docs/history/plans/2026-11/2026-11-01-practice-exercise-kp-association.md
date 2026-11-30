# 课后练习与梳理习题打通・习题—知识点归档与答案配对（practice-exercise-kp-association）
<!-- HIST-SUMMARY
任务ID：REQ-146
主题：课后练习与梳理习题打通・习题—知识点归档与答案配对
结论：Not Applicable
关闭日期：2026-11-22
承接文档：frontend/learning-practice-ui.md
-->


状态：Completed
关闭结果：Not Applicable（2026-11-22 用户裁决「需求已被取代、无实际执行」：本行设计的那条消费链
——「习题行带页区间 → 练习面就地抽取 → 人工配对答案」——在实施前已被 REQ-168／169／171／177 的
「题包落数据根 → 同步腿投影 `qe_question` → 供给门只吃已确认」另一条链整体取代，本行 W3~W11 从未开工；
S1 的结构腿成果已作为既有能力被新链继承并在册）
任务类型：B
最后更新：2026-11-22
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0021](../../adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)（薄登记与行级文档锚）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行、进展只落本壳）、
[ADR 0025](../../../adr/0025-database-design-master-doc-and-ddl-ownership.md)（前缀即所有权：`af_kp` 归对方，本仓只经 HTTP 消费）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（D10 主表唯一产面与 `from_detail_id` 提升锚）
关联设计：[frontend/learning-practice-ui.md](../../../design/frontend/learning-practice-ui.md)（练习面设计正本，抽取规格当前在 §8——2026-11-18 REQ-130 重写后节号，原 §7）、
[api-contracts.md](../../../architecture/api-contracts.md) §④（梳理透传面）与 §⑥（学习域与练习域）、
[database-design.md](../../../architecture/database-design.md)（`qe_question` 的 `source_kind`／`answer_source`／`source_ref`／`kp_id` 列域）、
[frontend/knowledge-point-exploration-ui.md](../../../design/frontend/knowledge-point-exploration-ui.md)（习题行在梳理屏的可见面）、
[frontend/learning-course-ui.md](../../../design/frontend/learning-course-ui.md)（纯净目录的过滤口径，习题行的排除面）
关联 Tracker：docs/trackers/todo.md（REQ-146 任务行，登记在学习设计轮节＝四段收口顺序 ③ 课后练习段的第二枚承载行）
归档判定：Retain（三形态同一条流程的对照读数、习题行与在册目录行去重的取值、以及「习题不需要 summary」这条口径的取舍属不可替代的过程记录）

> **用户 2026-11-01 令（本壳口径正本，与其他条文冲突时以本令为准）**：理论上是「教材上的习题 ＋ 习题集中的答案」，
> 或者「习题集中本身有习题 ＋ 答案」，这才算梳理完整；**我们只需要梳理习题属于哪个知识点，不需要 summary**，
> 只需要对应好「习题 ＋ 答案」。同轮两裁＝「**AF 补结构腿（推荐）**」（结构归 Axiom-Flow）与
> 「**沿用人工选页（推荐）**」（答案仍由人在练习面选书与选页）。

> **用户 2026-11-06 令（本轮口径正本；与 11-01 令冲突处以本令为准）**：「先做完数学分析原理的内容面和数学分析习题集（习题）
> 这块的解析，习题就不是按照知识点，而是按照课程+章节，能对应上知识点最好，第一版就先到章节即可，习题这块就是对应习题和习题解，
> 确认好题目和回答记录起来做后续课后练习的习题，因为是书本上的可信度极高，因此关键就是对应上章节内容、题目和解答，
> 后续如果练习错误通过LLM进行优化。」
>
> 同轮四裁（取值与代价见「待裁点与裁决」节 T5~T8）＝① 题目级结构腿**归 Axiom-Flow 新增**（超出 `KA-46` 的目录行级结构腿）；
> ② 章节坐标**零 DDL**（进 `source_ref`＋`meta`，读侧应用层分组）；③ 知识点映射 **v1 不做**（`kp_id` 留空，S4 延后至 v1.1）；
> ④ 推进方式＝**先落壳与设计稿，等用户批再动码**（本批零代码）。
> 对 11-01 令的两处改判＝「沿用人工选页」改为**按在册节行一键抽题**（人选节，不再人选页），
> 「习题挂到知识点」改为 **v1 只到章节**（映射入口留 v1.1）。

## 目标与成功标准

**目标**＝把「习题」两侧都缺位的一件事接成一条链，让一条课程链路在「读完一章」之后能直接练这一章：
结构由 Axiom-Flow 用确定性规则派生（章末的习题段成为目录行，不再靠模型偶发产出），内容由根侧既有抽题腿消费
（页区间与归属直接从习题行取，人不再猜「习题在哪几页」），答案仍由人配对（沿用现成的「选答案书 ＋ 答案页范围」），
习题挂到它所属的知识点上（能对上节的挂该点、否则挂章，未归档记未归档），完成度按「N 题里 M 题有答案」显示。

用户可见的四个变化：

- **看得见习题**：梳理屏的目录里出现「习题」这类行，带它自己的页区间；课程学习面的纯净目录不列它（它不是知识点）；
- **抽得准**：练习面多一条「按本章习题抽题」的入口，页范围与所属章由行带入，不再靠人选页碰运气；
- **配得齐**：答案侧三条路（同页答案／章末答案段／另一本的答案页）沿用现成规则，同一条流程不再按书的种类分叉；
- **挂得住**：习题的 `kp_id` 指向它所属章（或编号唯一对得上的那一节）的知识点，主表里没有那一行时记「未归档」而不是造假行。

成功标准条目化判据的正本在台账行（ADR 0023），本壳只承接拆解与执行；行内 S1~S5 与本壳工作项的对应
（2026-11-06 按 T5~T8 改判后）＝S1→W2（已完成）、S2→W3＋W9、S3→W3＋W5＋W9、
**S4→延后至 v1.1**（T7 裁值：`kp_id` v1 恒空；W4 本轮只做章节坐标与 `from_detail_id` 铺路）、
S5→W6；文档随步＝W7，跨项目请求＝W8，抽题前置修正＝W10，执行窗口＝W11。

**上文「目标」段与「挂得住」一条是 2026-11-01 令的原样陈述，保留不改以存证；本轮实际口径以 11-06 令与
T5~T8 为准**＝v1 的组织坐标是**课程＋章节**（不是知识点），题目级结构腿在 Axiom-Flow（不是只成目录行），
抽题由人选节（不是人选页）。

## 范围与非目标

**范围内**（2026-11-06 按 T5~T8 补入三条）：

- **结构侧（Axiom-Flow）**：章末习题段的确定性成行腿——证书式规则识别、父＝所属章、带块锚点与树序页区间、
  复用既有 `meta.toc_kind='exercise'`／四值 `node_type`，零模型调用、零 summary、零正文、零产物改动；
- **题目级结构侧（Axiom-Flow，本轮新增＝T5）**：按在册节行页区间取块流 → 全书顺序拼接 → 题号锚切题 →
  引导词切「题干／解答」→ 出题目级读面；判据正本＝本壳 D2（R1~R10），发函面＝W8；
- **内容侧（根仓库）**：练习面「按梳理习题行抽题」入口、`source_kind`／`answer_source` 的取值切换、
  完成度口径与未归档态显示；本轮改判为**章→节两级树按节抽题**＋AF 题目读面透传与入库映射（W3／W9）；
- **归属**：⑥ 学习域投影补一枚只读键（`from_detail_id`），供屏侧把习题行落到主表 `kp_id`；零 DDL；
  **v1 只落章节坐标（`source_ref.section`＋`meta.chapter_name`），知识点映射延后至 v1.1（T6／T7）**；
- **文档随步**：`api-contracts.md` §④／§⑥、`database-design.md` 的 `source_ref` 字段表、
  `learning-practice-ui.md` 抽取规格（现 §8）、以及 Axiom-Flow 的 `knowledge-analysis.md` 与 `PLAN-026`。

**非目标（各给指针）**：

- **不给习题写 `summary`、不生成习题正文、不写详解长文**（用户令明写）——习题行只承载「它是哪一章的习题、
  在哪几页」；总结与导读仍只属于章与知识点（[REQ-143 壳](2026-10-26-kp-generation-leg-and-one-click-summary.md)）；
- **不新增练习域端点、不新增表、不加列**——`POST /learn/questions` 与练习域三表冻结，
  `source_ref` 只加 JSON 键（[database-design.md](../../../architecture/database-design.md) 列域正本随步）；
  本轮唯一新端点在**数据域·Axiom-Flow 适配**（`GET /api/v1/books/{book_id}/questions` 透传，W9），不在练习域；
- **不改判分规则与间隔序列**（`services/learn/grading.py`／`services/learn/practice.py` 的判分与调度语义冻结，
  本壳只消费结论字段）；
- **不做自动配对答案，也不让机器猜题**（11-01 令原文「答案仍由人在练习面选书与选页」；
  **2026-11-06 改判＝人选「节」不人选「页」**，页区间由在册节行带入；题解合一的书（b07）解答与题目同页，
  按 D2 R6 确定性切出即记 `answer_source='same_page'`，这不是「机器猜」而是版式规则；
  真需要另一本答案书时仍走人工选书选页的 `sibling_book` 腿）；
- **不碰课程学习面的纯净目录**：习题行 `toc_role='reference'` 已被该面过滤掉
  （[learning-course-ui.md](../../../design/frontend/learning-course-ui.md) 的六条口径与 REQ-144 的 W2 同步腿），
  也不进知识点主表；
- **不做跨书合并**：两本书各自的习题行只挂各自课上已提升的知识点，`kp_id` 不跨书推断；
- **Axiom-Flow 侧改码凭逐轮明示授权**；子仓库 git 提交与推送归对方或人工，本壳不执行。

## 前置条件

1. Axiom-Flow 的四值 `node_type` 读键（`KA-44`）与树序派生区间（`KA-42` 经 W23 改判）已在册；
2. 根侧练习面的既有抽题腿可用：`web-ui/src/exerciseParse.ts` 的三条答案通路（`same_page`／`solution_section`／
   `sibling_book`）与 `none`→闪卡的分支都在册，`web-ui/src/stores/practice.ts` 已有 `range`／`answerRange`／
   `sourceBookId`／`answerBookId` 与 `EXTRACT_MAX_PAGES=40`；
3. 至少一门课有一册生效版本的梳理成品，且该册的章行在册（`gen_status` 为 `candidate` 及以上）；
4. 若要把 `kp_id` 真正挂上，该章须有主表提升行（`qed_knowledge_point.from_detail_id` 非空）；
   无提升行时 `kp_id=null` 属合法「未归档」态，**不阻塞抽题**；
5. 本壳不动用户数据根（`dataset/`），任何真机取证只读不写。
6. **本轮补（2026-11-06）**：习题集侧的抽题前置＝b07 已全本解析（439/439）且章节骨架在册（8 章 82 节），
   但须先修那枚 `p7–95` 脏节区间（W10，写库归人工）；Axiom-Flow 侧的题目结构腿须先获用户逐轮明示授权（W8），
   未授权时按 D6 末行的过渡腿备选交用户裁定，不预自动码。

## 现网取证（2026-11-01 只读，零改码）

| 事实 | 读数与落点 | 推论 |
| --- | --- | --- |
| 「习题」这个概念结构侧已在册 | `Axiom-Flow/src/axiom_flow/normalize/toc.py` 的 `TOC_REFERENCE_KINDS` 七值内含 `exercise`；`_REFERENCE_NAME_SHAPES` 已有 `^\s*习\s*题`／`^\s*练\s*习`／`习题解答`／`习题提示` 四条形态；`node_type_of` 已按本行或祖先 `toc_kind` 派生 `exercise`（`KA-44`） | 缺的不是概念与标签，是**成行**：现网只有模型整理腿偶尔给出习题行时才落行 |
| 教材章末习题段多数不成行 | `mathanalysis-b05` 在册 140 行里 `toc_role=reference` 22 行（含 2 枚「习题」），`mathanalysis-b07` 92 行 reference 2 行（两枚前言、零习题行）——读数见 REQ-144 壳的「现网取证」第二节 | 习题行产出不稳定且不成体系；b07 的习题段完全在册外 ⇒ 结构腿必须是确定性规则，不能继续靠模型 |
| 区间口径有一处要开例外 | `section_spans_of` 已改树序（`KA-42` 经 W23 改判）：`toc_role='reference'` 行只发起点＝终点 | 前置后置的正文不在条目页，单页是对的；习题段的正文就在标题页起向下延伸，照单页发会让练习面只抽到一页 ⇒ 本轮唯一一条改判＝习题行按知识行的树序算式给真区间 |
| 根侧抽题腿已具备 | `exerciseParse.ts` 三条答案通路全在册；`stores/practice.ts` 的页区间与答案书状态齐全；`confirmImport` 恒写 `kp_id: null`（课级归属，裁决 R2） | 三形态**同一条流程**，差的只有两样：页区间从哪来、`source_kind`／`answer_source` 取什么值 |
| 归属缺的是一枚只读键 | `backend/qed_engine/api/learn.py` 的 `_course_tree()` 不发 `from_detail_id`，而主表该列自 REQ-144 的同步腿起已有值 | 屏侧拿不到 Axiom-Flow 的 `node_id` → 主表 `kp_id` 的映射；补读键即可，零 DDL、零新表 |
| 列域已够 | `qe_question.source_kind` 五值（`exercise_book`／`textbook_chapter`／`solutions_book`／`manual`／`generated`）、`answer_source` 六值（`same_page`／`solution_section`／`sibling_book`／`manual`／`llm`／`none`） | 教材习题／自带答案的习题集／独立答案本三形态零 DDL、零新列 |
| 习题行与知识点序列的边界已由 [ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md) 定档（2026-11-02 随步） | 用户令「两个关口」落该 ADR G1~G5：关口①＝本行 S1 产的 `node_type=exercise` 派生键被根侧提升腿**升格为提升判据的输入**（零对方改码）；关口②＝根侧写共享表前的第三道行级过滤，落码承载＝[REQ-149 壳](2026-11-02-exercise-out-of-kp-sequence.md) W2，**排在本行 S1 编码之前**（G4 的排他性动机） | 本行 S1 照做（习题行只成在 8902 结构面）、S4 挂点只匹配主表的**章行与点行**且永不匹配或新建习题行，主表无对应行时 `kp_id=null` 记未归档 ⇒ 与本令不冲突，**S 判据不改**；现网 b05 的 23 枚 exercise 行零污染属**巧合**（恰全落在被现有过滤排除的档位），落闸后才成为防线 |

## 现网取证（2026-11-06 只读，零改码零写库）

取证路径＝经 8900 只读端点（`/api/v1/books`、`/api/v1/learn/question-books`、`/api/v1/books/{id}/kp`、
`/api/v1/books/{id}/pages/{n}`、`/api/v1/learn/courses/{id}/knowledge-points`）＋直读
`web-ui/src/exerciseParse.ts` 与 `backend/qed_engine/services/learn/practice.py`；读数原文留
`.qoder/tmp/probe_b07*.txt`／`probe_books.txt`／`probe_learn4~6.txt`（临时件，不入库）。

| 事实 | 读数与落点 | 推论 |
| --- | --- | --- |
| 习题集**已全本解析**，缺的不是解析 | `mathanalysis-b07`（吉米多维奇）439/439 页生效、`roles=['exercises']`、`course_id='math_analysis'`；`question-books` 读面 `parsed_pages=439` | 用户所说「习题这块的解析」在页/块层已完成，本轮缺的是**题目级结构** |
| 章节骨架已在册，正是「课程＋章节」坐标 | b07 在册 92 行＝8 章＋82 节＋2 前言，单批 `afkp-a75028bcd608`；章页区间连续覆盖 p10–439（第一章 p10–80 … 第八章 p374–439）；节级总结 48/82、章总结 5/8、`confirmed` 0 | v1 的章节坐标**今天就有**，零新解析、零新表 |
| b07 是**题解合一**版 | 页眉实文「吉米多维奇数学分析习题经典解析」；p12 实文＝`【8】证明不等式：…` 后紧跟 `提示 注意不等式…`／`证 当 $n=2$ 时…`；p438 题号已到 `4455` | `answer_source='same_page'` 可覆盖全书 ⇒ `mathanalysis-b11`（题解书，未入库、0 页）与 `b17`（答案书，未入库）**非必需**，省掉一整本下载＋解析窗口 |
| 现有抽取器**认不出这本书** | [exerciseParse.ts:95](../../../../web-ui/src/exerciseParse.ts) 题号锚 `^\s*(\d+(?:\.\d+)*)\s*[、.．)） 　]` 不命中 `【N】`；[:98](../../../../web-ui/src/exerciseParse.ts) 答案引导 `^(答案\|解答\|答\|解\|提示)[：:]` **要求冒号**，而 b07 是「证 当 $n=1$ 时…」空格分隔 | 两条版式判据不补则抽题零命中；这是本轮最小必修项（规格见「设计稿」D2） |
| 长题跨页，按页切必错 | p30 整页 `【N】` 命中 **0 枚**（页首即 `$$`），而其前后页题号连续（p13＝13/15/18/19/26；p60＝645/646） | 切题必须在**全书顺序拼接后**做；这也是「439 页在浏览器里拼」不宜留在前端的原因（支撑 T5 裁归 AF） |
| 一枚脏节区间（抽题前置必修） | 节行「§ 2. 反函数的导数。用参数形式给出的函数的导数.隐函数的导数」`page_start=7 page_end=95`（跨 89 页、锚落前置页） | 按页区间归题会把 p7–95 全部题目错归本节 ⇒ 承载 W10（重跑目录腿或人工改锚，写库归人工） |
| 习题行仍为零，且习题集不需要它 | b07 在册 92 行里 `node_type='exercise'` **0 枚**（reference 只有两枚前言）；`KA-46` 结构腿已落码但 b07 未重跑目录腿 | 对**习题集**而言节行本身就是题组坐标，不必依赖章末习题行；`KA-46` 那条腿服务的是教材（b05 那类）章末习题段 |
| 练习域列域与两道门 | `qe_question` 无章节列（[practice.py:62-93](../../../../backend/qed_engine/services/learn/practice.py)）；`kp_id` 为 NULL 的题**不进掌握门**（[practice.py:738](../../../../backend/qed_engine/services/learn/practice.py) 的 `attempts_by_kp` 跳过 NULL）；`kp_type` 空则间隔回落 memory 档（[practice.py:157](../../../../backend/qed_engine/services/learn/practice.py)） | 章节坐标只能进 JSON（T6）；v1 不做映射的代价必须明写（T7、设计稿 D6） |
| 内容面（b05）现状 | 主表 93 行＝11 章＋82 点；点总结 **7/82**、章总结 **1/11**、导读指针 **0/11**、`key_points` **0/11**、`confirm_state` 全 unconfirmed；3 枚知识行锚在前置页（p7–p8） | 「先做完数学分析原理的内容面」＝腿已在（AF `stage:'content'`），缺执行与两处呈现；承载在 [REQ-150 壳](2026-11-02-review-to-learn-content-and-reconcile.md) W3／W6／W9，本壳只在 W11 排执行顺序，不重复承载 |

## 待裁点与裁决

**四问已裁（W1 回填，2026-11-01）**：取值依据＝用户审阅本壳后之令「开始执行，先做 W1 回填 T1~T4」，
四问按下方「裁决取值」列成文；若某条与您的本意不同，请在 W2 动码前指出，我按您的取值改本表再动码。

| 问 | 裁决取值 | 后果与代价 |
| --- | --- | --- |
| T1・结构腿挂在哪一批 | **挂在既有目录腿的同一批**（`stage=full` 的成行阶段与 `stage=outline` 都跑），零新增入参、零新端点 | 已在册的书要重跑一次目录腿才出习题行（写库动作，归人工发令）；不单开批次＝不让一本书的习题行与目录行分属两批而互相覆盖 |
| T2・习题行在屏上的可见范围 | **梳理屏左栏可见并标「习题」，课程学习面与知识点主表均不列** | 课程学习面的纯净目录已被 `toc_role='reference'` 天然排除，零新增开关；练习面按行选，不另造「习题目录」第二张表 |
| T3・章未提升到主表时的 `kp_id` | **记 `null`（未归档），照常允许抽题**，屏上按「未归档」显示 | 不阻断练习；也不为凑归属去新建 `qed_knowledge_point` 行（ADR 0026 D10 的唯一产面是提升端点） |
| T4・习题挂到哪一级知识点 | **习题行名里的编号唯一对得上某一节行 ⇒ 挂该节；否则挂所属章；对不上任何行 ⇒ `null`** | 编号对上就细、对不上就退到章，不猜；错挂比不挂更难查，故宁可退到章 |

T1~T4 全部回填完毕，W1 关闭；其后工作项按上表取值动码，不再逐条回问。

**T5~T8 已裁（2026-11-06，用户当场四选）**：

| 问 | 裁决取值 | 后果与代价 |
| --- | --- | --- |
| T5・题目级结构腿落在哪一层 | **归 Axiom-Flow 新增一条题目结构腿**（确定性规则、零模型；b07 约 4400 题／439 页） | 跨项目：AF 改码须用户逐轮明示授权，本壳先出发函稿（W8）；根侧只消费其读面，不在前端拼 439 页 |
| T6・章节坐标载体 | **零 DDL**＝题目写 `source_ref.section`（节名＋节 `node_id`＋节页区间）与 `meta.chapter_name`；读侧应用层分组 | 章节不是列 ⇒ 不能按章节做 SQL 索引聚合；练习面按节统计在前端算（题量与现状 `_replay` 全量读同量级，不增成本） |
| T7・知识点映射时机 | **v1 不做**，`kp_id` 留 NULL；映射入口留 v1.1＝练习面「本节对应知识点」一次选择 → 批量 PATCH 该节题目 | **S4 延后**（成功标准列不改写，改判只落本壳）：映射前习题证据不进掌握门，课程级到期队列与错题本照常可用；`kp_type` 空则复习间隔回落 memory 档 |
| T8・本轮推进方式 | **先落壳与设计稿，等用户批再动码**（本批零代码、零 AF 写入、零 git） | 设计稿在「设计稿（待评审）」节（D1~D7）；用户批后按 W7 把规格正文迁入 `design/` 与 `architecture/`，再开 W8~W11 |

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 四问四答交用户裁决并回填上表（T1~T4），回填前不动码 | 已完成（2026-11-01；用户令「开始执行，先做 W1 回填 T1~T4」，四问按推荐取值回填） |
| W2 | **Axiom-Flow 结构腿**（跨项目，对方工作区）＝`normalize/toc.py` 新增纯函数 `is_exercise_label`／`exercise_entries`（整块短标签匹配 `习题／练习／Exercises／Problems` ＋可选编号，排除含 `解答／答案／提示` 者与目录页）＋ `orchestrator/knowledge.py:build_outline` 成行阶段追加一趟（逐章在章区间内扫描，命中页以该块为锚成一枚 `depth=2` 行，父＝所属章、`meta.toc_kind='exercise'`、`meta.toc_role='reference'`、`summary` 空、`model_ref='rule:exercise'`）＋ `orchestrator/knowledge.py:_outline_identity` 两趟同判：正腿／回落腿抄进的整块习题标签同样归 `reference`／`exercise`，逐页早落与定稿重算身份位一致 ＋ `section_spans_of`／`SpanRow.toc_kind`／读面 `_kp_page_spans` 给习题行真区间（树序，不复用 reference 单页退化）＋ **同页已有习题行**才跳过（其他身份的行不影响，节标题与习题段同页是常态）；**零模型调用、零 summary、零正文、零产物改动、零 DDL**；识别不出即零行。判据正文＝`KA-46`，`PLAN-026` W26 与「承载 REQ-146」节同批 | 已完成（2026-11-01；用户「开始执行」并逐轮授权 AF 动码。AF 全量 `pytest tests -q` 1231 passed／18 skipped、`ruff check src tests` 干净、`tests/contract` 289 passed；`KA-46` 与验收第 18 条已随步对齐实现口径；AF 侧零 git，提交归另一 AGENT） |
| W3 | **练习面按册内坐标抽题**（8903；2026-11-06 按 T5／T7 改判）＝一条流程吃两种坐标：**教材**列在册习题行（`node_type='exercise'`，`KA-46` 产物），**习题集**列在册节行（b07 那类 8 章 82 节）；「本课题卡」区改**章→节两级树**，每节显示题数与「N 题里 M 题有答案」；选节即带入 `sourceBookId`＋该节页区间，`source_kind` 按 `qt_books.roles` 判（教材→`textbook_chapter`、习题集→`exercise_book`）；**人选节、不再人选页**（改判 11-01 的「沿用人工选页」），区间超 `EXTRACT_MAX_PAGES=40` 的节如实拒绝并给原因，不静默截断 | 待开始（前置＝W8 的 AF 题目读面在册，或用户裁定的过渡腿） |
| W4 | **坐标接通**（2026-11-06 按 T6／T7 改判：章节坐标做、知识点归属延后）＝① 题目入库写 `source_ref.section`＋`source_ref.outline_node_id`＋`meta.chapter_name`（零 DDL、零新列）；② `GET /learn/questions` 增一枚 `section` 过滤位（应用层过滤，不动 SQL 索引）；③ ⑥ 投影 `_course_tree()` 补只读 `from_detail_id` 仍做（为 v1.1 映射铺路，零 DDL）；④ **`kp_id` v1 恒 `null`**，`confirmImport` 不改；映射入口（本节对应知识点 → 批量 PATCH 该节题目）留 v1.1 另行 | 待开始 |
| W5 | **完成度口径**＝练习面显示「N 题里 M 题有答案」，`N`＝本轮入库题数、`M`＝`answer_source != 'none'` 的题数；不新建统计端点，前端按已取题卡算；`summary` 不参与 | 待开始 |
| W6 | **demo 门真机**＝数学分析一门课：从节行抽题 → 题面与解答回显（含 `same_page` 与一本独立答案书的 `sibling_book` 腿各一次）→ 作答判分 → 刷新后题卡与章节坐标仍在；8903 三门禁＋根侧契约与全量全绿，到门暂停待人工验收 | 待开始 |
| W7 | **文档随步（含本轮设计稿晋升）**＝`api-contracts.md` §④（`node_type`／两枚区间键在练习面的消费口径）与 §⑥（`section` 过滤位、`kp_id` 归档语义、`source_ref` 的 `section`／`outline_node_id` 键域）、`database-design.md` 的 `source_ref` 字段表、`learning-practice-ui.md` §7 抽取规格补**两条版式判据**（题号锚 `【N】`、无冒号引导词）与「按节抽题」入口、`Axiom-Flow/knowledge-analysis.md` 的 `KA-46` 与验收判据第 18 条＋W8 请求的新判据（`KA-49` 草案由对方或代登承接）、`cross-project-contracts.md` §4 在途登记 | 待开始（前置＝用户批本壳「设计稿（待评审）」节；批后正文迁入 `design/` 与 `architecture/`，壳内只留指针） |
| W8 | **AF 题目结构腿发函**（跨项目请求面，T5 裁值）＝请求 Axiom-Flow 新增**确定性题目结构腿**：按在册节行页区间取页数据 → 全书顺序拼接 → 按题号锚切题 → 题内按引导词切「题干／提示／解答」→ 出题目级读面；零模型、零 DDL、不改 `af_kp` 的知识点行语义；请求条目与读面形状的正本＝本壳「设计稿（待评审）」节 D2／D3／D5 | 待开始（前置＝用户明示授权 AF 动码；本批只成请求稿，不写对方文档、不产生对方代码） |
| W9 | **根侧消费腿**（8900）＝① 透传 AF 题目读面（只连 8900，ADR 0007）；② 入库腿把题目行映射到 `qe_question`（`stem`／`explanation`／`expected_answer`／`answer_source`／`source_ref`／`meta` 的取值表见 D4）；③ `section` 过滤位与按节计数；零新表、零新列 | 待开始（前置＝W8 落地或过渡腿裁定） |
| W10 | **b07 抽题前置修正**＝那枚 `page_start=7 page_end=95` 的脏节区间必须先修（重跑目录腿或人工改锚，写库归人工窗口）；修完出只读复核读数＝82 节区间两两不重叠、连续覆盖 p10–439、无前置页锚 | 待开始（写库归人工；本壳只出执行清单与复核判据） |
| W11 | **执行窗口清单（人工发令）**＝顺序＝① b05 一章内容试点（`stage:'content'`）→ 用户读判质量 → ② b05 全册分段（317 页；AF 无自动分段，人工按区间多次提交）→ ③ b07 第一章 §1–§10 抽题试点 → 用户验收题面／解答 → ④ b07 全册 82 节。①② 的承载在 [REQ-150 壳](2026-11-02-review-to-learn-content-and-reconcile.md) W3／W9，本行只排顺序不重复承载 | 待开始（模型调用与写库归人工） |

## 设计稿（待评审）：习题集题目级抽取与章节化组织

> 本节是 T8 裁值的落点＝**待评审设计**，按文档治理规范随壳承载；用户批准后按 W7 把 D2／D4 的规格正文
> 迁入 [learning-practice-ui.md](../../../design/frontend/learning-practice-ui.md) §8 与
> [api-contracts.md](../../../architecture/api-contracts.md) §④／§⑥、D3／D5 的请求正文发函给 Axiom-Flow，
> 壳内只留指针。**批准前不动码**（本批零代码、零 AF 写入、零 git）。

### D1・目标形态（用户可见）

练习面「本课题卡」区从**一枚页区间输入框**变成**章→节两级树**：

- 第一级＝课程在册的章行（b07＝8 章，b05＝11 章），第二级＝该章在册的节行（b07＝82 节）；
- 每个节行右侧显示两枚读数：**题数**与**「N 题里 M 题有答案」**（W5 口径）；
- 点节行 → 该区题目按节过滤显示；点「从本节抽题」→ 该节页区间与所属书自动带入，人不再输入页号
  （改判 11-01 令的「沿用人工选页」）；
- 题目卡上显示它的**章节坐标**（`第一章 分析引论 › §1 实数`）与**页码**，不显示知识点（v1 `kp_id` 为空，T7）；
- 教材（b05 那类）走同一条流程，第二级换成在册的**习题行**（`node_type='exercise'`，`KA-46` 产物）；
  习题集与教材不分叉，差别只在第二级行的来源与 `source_kind` 取值。

用户所得＝「读完一章 → 练这一章的题 → 题与书上解答逐题对得上」，题目全部出自书本（可信度极高，用户令原文），
机器不生成、不改写题目文字。

### D2・题目切分规格（确定性规则，零模型调用）

切分对象＝**全书顺序拼接后的块流**（按 `page_no` 升序、页内按块 `index` 升序），不是逐页切
（取证：b07 p30 整页题号命中 0 枚，长题跨页；逐页切必错）。

| # | 判据 | 规则 | 取证依据 |
| --- | --- | --- | --- |
| R1 | **家具先除** | `header`／`footer`／`page_number` 类型块与页数据 `furniture_blocks` 列出的块**整块不参与切分**，也不进题干 | b07 每页页眉实文「吉米多维奇数学分析习题经典解析」，不除则每题插一行噪声 |
| R2 | **题号锚（主形态）** | 行首 `【\s*(\d+)\s*】` ⇒ 新题开始，锚号＝该数字 | b07 p12 实文 `【8】证明不等式：…`、p438 题号到 `4455`（全书连续编号） |
| R3 | **题号锚（回落形态）** | 主形态全书零命中时回落 `^\s*(\d+(?:\.\d+)*)\s*[、.．)）　 ]`（现有 `QUESTION_ANCHOR_RE`） | 教材章末题与多数习题集用 `1.`／`1.1`；两形态互斥取用，不混判 |
| R4 | **解答引导词（无冒号）** | 行首命中 `提示｜证｜证明｜解｜答｜解题思路｜证明思路｜分析`，且其后紧跟**空白、`（(`、或行尾**⇒ 该题的解答段开始 | b07 实文是「证 当 $n = 1$ 时…」「提示 注意不等式…」空格分隔；现有 `ANSWER_PREFIX_RE` 要求冒号故零命中 |
| R5 | **引导词只在题内认** | R4 只在**已开始的题内**且**题干已有一行以上**时生效；题首第一行即引导词 ⇒ 记 `unrecognized`（孤儿解答），不回追上一题 | 避免把题干里的「求证：」「证明下列不等式」误判为解答开始 |
| R6 | **一题一段，段内二分** | 题段＝本锚到下一锚之前；段内首个 R4 命中处切开＝`stem`（题干）／`answer`（解答，保留引导词原文）；无 R4 命中 ⇒ `answer` 空 | b07 题解合一（取证第 3 行），同页即有解答 ⇒ `answer_source='same_page'` |
| R7 | **公式保真** | `formula` 块取 `latex`，按判例 BUGFIX-011 处理定界符（老代产物自带 `$$…$$` 不重复包裹）；`table` 块取 `html`；`list` 块换行拼接 | 与 `exerciseParse.ts:exerciseBlocksOf` 同口径，避免两处解析漂移 |
| R8 | **跨页锚如实记** | 每题记 `page_start`／`page_end` 与逐块锚 `[{page,index}]`；`answer` 在另一页时另记 `answer_page` | 长题跨页（p30）与答案在次页是常态 |
| R9 | **未识别不静默丢** | 无锚且非引导词的行 ⇒ `unrecognized{raw,reason,page,index}`，`reason ∈ {no-anchor, answer-orphan, excluded}`；整段无可切 ⇒ 该节零题并出 `notice` | 沿用现网判例（解析不落库、未识别行可见可改可删） |
| R10 | **连续性自检（可核证据）** | 全书题号应**严格递增且无缺号**；出现缺号／乱序 ⇒ 出 `notice` 列出断点，**不自动补、不改号** | 这条是「抽得准」的机械判据：b07 若切出 1…4455 连续即证切分对齐版式 |

**归属（章节坐标）规则**：题目按 `page_start` 落进**页区间包含它的节行**；若该页同时落在多枚节行
（区间重叠）⇒ 不猜，记 `section=null` 并出 `notice`（这正是 W10 那枚脏节 `p7–95` 会被如实暴露的地方，
而不是被静默错归）。章坐标＝该节的父章行。

### D3・请求 Axiom-Flow 的题目读面形状（发函稿，落库形状归对方）

**边界**：本壳只请求**判据与读面**；AF 侧的落库形状（表／文件／前缀）归对方，`af_` 前缀即所有权
（ADR 0025），根侧只经 HTTP 消费。

- 作业面：`POST /api/v1/books/{book_id}/questions/jobs`，入参 `{version?, page_start?, page_end?, section_node_id?}`；
  四道闸沿用知识梳理作业同判（书不存在 404／版本不生效 422／区间越界 422／同书在途 409）；
  零模型调用 ⇒ 纯计算，但 439 页仍需异步，超时沿用 `AXIOM_KP_TIMEOUT=660s`。
- 读面：`GET /api/v1/books/{book_id}/questions?version=&page_start=&page_end=&section=`，回
  `{book_id, version, batch, in_flight_batch, items[], unrecognized[], notices[]}`。
- `items[]` 每行请求字段：`question_id`／`number`／`stem`／`answer`／`answer_lead`（提示｜证｜解…）／
  `page_start`／`page_end`／`block_anchors[]`／`answer_page`／`section_node_id`／`section_name`／
  `chapter_node_id`／`chapter_name`／`status`（`candidate`｜`confirmed`）／`rev`。
- **明确不请求**：不请求 summary、不请求详解改写、不请求知识点归属、不请求难度与 `kp_type`
  （这四样归根侧或归 v1.1，见 D4／D6）。
- 幂等：同书同区间重跑覆盖上一批；题目身份建议 `(book_id, version, number)`；作废面＝按 `batch` 反查删除。
- **不改 `af_kp` 语义**：题目行不得写进知识点行族，`node_type` 四值闭集不扩
  （ADR 0028／0029 的关口②已把 `exercise` 挡在共享表外，题目行更不该进）。

### D4・根侧落库与读面（零新表、零新列）

**透传**（8900，ADR 0007 只连 8900）：`GET /api/v1/books/{book_id}/questions` → AF 同名读面。

**入库映射（AF 题目行 → `qe_question` 列）**：

| `qe_question` 列 | 取值 | 说明 |
| --- | --- | --- |
| `stem` | `item.stem` | 原文不改写；公式已保真（R7） |
| `kind`／`question_type` | 根侧 `classifyAnswer` 判（四项齐→`quiz/choice`；短答→`quiz/short`；可枚举→`quiz/open`；否则 `flashcard/short`） | **不请 AF 判**：判分型归属根侧既有纯函数，避免两处口径 |
| `expected_answer`／`keywords`／`answer_back` | 同上 `classifyAnswer` 产出 | 无解答 ⇒ 转闪卡自评（裁决⑨） |
| `explanation` | `item.answer` 原文（含引导词） | 书本解答即详解，不再 LLM 改写（用户令：后续练习错了才用 LLM 优化） |
| `answer_source` | `same_page`（题解合一，b07）／`solution_section`（教材章末答案段）／`sibling_book`（另册答案） | 六值闭集内，零新值 |
| `source_kind` | 按 `qt_books.roles`：`exercises`→`exercise_book`、教材→`textbook_chapter` | 题源分类器是 `roles` 不是 `kind`（现网事实） |
| `book_ref` | `book_id` | — |
| `source_ref` | `{page, page_end, block_indexes, answer_page?, section:{node_id,name,page_start,page_end}, outline_node_id}` | **T6 零 DDL 的落点**：章节坐标只进 JSON |
| `meta` | `{chapter_name, chapter_node_id, number, answer_lead, confidence, attachments}` | 章名进 `meta` 供列表直接显示，省一次 join |
| `kp_id` | **恒 `null`**（T7） | v1.1 才映射 |
| `kp_type` | `null` ⇒ 复习间隔回落 memory 档 | 代价见 D6 |
| `gen_batch`／`model_ref` | 本轮批次号／`rule:question`（零模型） | 与 `KA-46` 的 `rule:exercise` 同族命名 |
| 幂等 | `(course_id, stem_hash)`，`stem_hash=sha256(norm_key(stem))` | 既有机制，重跑不产生重复题卡 |

**读面**：`GET /learn/questions` 增一枚 `section`（节 `node_id`）过滤位＝**应用层过滤**（不动 SQL、不建索引，T6）；
按节计数（题数／有答案数）由前端按已取题卡算，不新建统计端点（W5）。

### D5・跨项目请求条目清单（W8 发函用）

1. 新增题目结构腿：实现 D2 的 R1~R10，零模型、零 summary、零改写；
2. 新增作业面与读面：形状按 D3；四道闸与超时沿用知识梳理作业同判；
3. 归属规则：题目按 `page_start` 落节行，重叠即 `section=null`＋`notice`，不猜；
4. 自检读数：出「题号连续性」与「未识别行数」两枚计数（R9／R10），供根侧验收；
5. **`KA-49` 判据草案**（编号＝对方 `knowledge-analysis.md` 现网最高条 `KA-48`「修改建议＋底稿」之后的下一号；
   请对方立条，或授权本仓代登文档面）：
   「题目级结构腿＝确定性规则派生，输入＝在册节行页区间内的块流，输出＝题目行（题号／题干／解答／引导词／
   逐块锚／章节坐标）；零模型调用、零 summary、零知识点归属；未识别行如实回传不静默丢弃；
   题号连续性自检为验收判据」；
6. 明确不做：不改 `af_kp` 行族语义、不扩 `node_type` 闭集、不动 `KA-46`（那条腿服务教材章末习题段，与本题目腿并列）。

### D6・v1 边界与已知代价（明写，不藏）

| 代价 | 触发面 | 影响 | v1 处置 |
| --- | --- | --- | --- |
| `kp_id` 为 NULL 的题**不进掌握门** | `attempts_by_kp` 跳过 NULL（[practice.py:738](../../../../backend/qed_engine/services/learn/practice.py)） | 习题证据不汇入知识点掌握度 | 照收（T7）；课程级到期队列、错题本、复习回放不受影响（它们不依赖 `kp_id`） |
| `kp_type` 空 ⇒ 间隔回落 **memory 档** | `interval_sequence`（[practice.py:157](../../../../backend/qed_engine/services/learn/practice.py)） | 证明题／计算题都用记忆档间隔（0,1,3,7,14,30,60） | 照收；v1.1 映射时一并给 `kp_type` |
| 章节坐标在 JSON，**不能 SQL 聚合** | `source_ref.section` 非列（T6） | 「本章共几题」只能在应用层算 | 照收；题量与现状 `_replay` 全量读同量级 |
| b07 约 **4400 题**，前端一次拉全会卡 | 练习面按节过滤前的初始态 | 首屏渲染与内存压力 | 抽题按节进行（一次一节，不是一次全书）；列表默认按节分页 |
| **脏节区间会阻断归属** | b07 `§2 反函数的导数…` `p7–95`（取证第 6 行） | p7–95 的题目 `section=null` 并出 notice | W10 先修（写库归人工）；修前该区间题目仍可抽、只是无章节坐标 |
| AF 侧改码须**逐轮明示授权** | 跨项目铁律 | W8 可能停在发函态 | 若用户不授权，备选＝根侧服务端过渡腿（同一套 R1~R10 判据在 8900 实现，读 AF 既有 `/pages/{n}`），代价是 439 页在根侧串行拉取；**此备选须用户裁定，本批不预设** |

### D7・分期与门禁

- **v1（本壳 W3~W10）**：题目切分与章节化组织、按节抽题入库、完成度显示、demo 门真机。
- **v1.1（另行，不在本壳）**：知识点映射入口＝练习面「本节对应知识点」一次选择 → 批量 PATCH 该节题目的
  `kp_id`／`kp_type`（S4 的达成面）；`GET /learn/questions` 的 `kp_id` 过滤位。
- **v2（用户令的「后续」）**：练习答错后经 LLM 优化解答（`answer_source='llm'` 通路已在闭集内），
  本轮不设计、不动码。
- 门禁＝本壳「验证与验收」节所列三门禁；AF 侧改动由对方门禁承接（其 `pytest tests -q`＋`ruff`＋`tests/contract`）。

## 过程与证据

- **2026-11-22｜收尾（Not Applicable）**：用户裁决原文＝「S5 demo 门…这块实际上走了另一条路了，那么如是记载
  将功能开发交付给其他最新任务（基本已经交付）然后收尾『需求已被取代、无实际执行』」。逐条对照台账行 S1~S5
  与只读复核（零代码、零 DDL、零 git）：
  - **功能去向如实记载**：本行设想的「习题行带页区间 → 练习面按行抽取 → 人工配对答案」三段，实际由下列
    在册任务交付并已跑通，本行不再另建一条并行链——
    ① **结构成行**：本行 S1 的 Axiom-Flow 确定性结构腿（`KA-46`）**已达成并保留在册**，由 REQ-169 的
    套级一层章与 REQ-177 的三阶段链路直接消费；
    ② **题目与解答成对**：由 Axiom-Flow `KA-53` 的 `stage='exercise'` 习题梳理腿承担（按「章 → 题号」成行、
    题包三段落数据根），根侧承接行＝REQ-169／REQ-171／REQ-177；
    ③ **进练习面**：由 REQ-168 的同步腿 `POST /learn/courses/{course_id}/exercises/sync` 承担
    （读数据根题包 → 按 `source_ref.node_id` 幂等投影 `qe_question`），并由 REQ-177 W9／REQ-168 W7 的
    **供给门**收口为「只投影人工确认过的行」；
    ④ **屏上消费**：`#/practice` 已在 REQ-130（2026-11-18）重构为一屏一题的领域单题流，本行描述的
    「已梳习题」区（`CuratedPractice.tsx`／`PracticePane.tsx`）随旧四区**下线、实现不下架**，
    全前端零页面挂载（只余自身用例在册）。
  - **本行自身工作的实况**：W1／W2 已完成（W2 即 S1 的结构腿，AF 侧 `is_exercise_label`／
    `exercise_entries` 与 `OUTLINE_MODEL_REF_EXERCISE='rule:exercise'` 在册）；**W3~W11 全部从未开工**。
  - **S 判据逐条**：S1 达成（成果已并入新链）；S2 未达成且其前提「零新端点、复用既有抽取腿」被
    REQ-168 反向取代（新链恰以一枚新同步端点为轴线）；S3 仅「三形态只以 `source_kind`／
    `answer_source` 区分」这条口径被 REQ-168 S4／REQ-177 S2 继承，「N 题里 M 题有答案」的完成度读数
    从未落地（同步腿改用 `skipped_*` 四键报数）；S4 经用户 T7（2026-11-06）明裁后置 v1.1，从未开工；
    S5 的 demo 门从未按本行口径执行，其真机读数由 REQ-168／REQ-177 批次顺带覆盖。
  - **关闭取值依据**：task-lifecycle「关闭判定」的 `Not Applicable` ＝「需求不存在、已被取代或无实际执行」。
    本行主体（W3~W11 与 S2／S4／S5）**无实际执行**且其设计前提**已被取代**，故取该值而**不取 `Partial`**
    （`Partial` 要求「部分达成」，本行除 S1 外没有本行自有的部分成果）；亦不取移交型 `Achieved`
    （S2／S4／S5 未达成，不属「成功标准全达成、残余仅为观察窗」）。
    **台账行 S 判据零改写**（ADR 0023 冻结）。
  - **归因披露**：S1 的达成是本行真实交付，不在收尾中抹去——它在 `completed.md` 的关闭证据列逐条写明，
    并注明已被 REQ-169／171／177 消费；壳按 `Retain` 归档（D1~D7 设计稿与 R1~R10 切分规格是
    `KA-53` 之前的口径沿革，属不可再生过程记录）。

- **2026-11-01**：接用户令进场（qed-intake）。用户先给口径（习题＋答案两半才算梳理完整、只要归属不要 summary、
  只需把习题与答案对应好），随后两裁＝结构归 Axiom-Flow 补一条确定性结构腿、答案侧沿用人工选页。本批只读取证：
  Axiom-Flow 的 `normalize/toc.py`（七值 `TOC_REFERENCE_KINDS` 含 `exercise`、四条习题名形态、`node_type_of` 的
  祖先判定）、`orchestrator/knowledge.py`（`build_outline` 的成行阶段、`section_spans_of` 的树序算式），
  根侧的 `web-ui/src/exerciseParse.ts`（三条答案通路与 `none`→闪卡）、`web-ui/src/stores/practice.ts`
  （页区间状态与 `confirmImport` 的 `kp_id: null`）、`backend/qed_engine/api/learn.py`（`_course_tree()` 不发
  `from_detail_id`）、`backend/qed_engine/services/learn/practice.py`（`SOURCE_KINDS`／`ANSWER_SOURCES` 两个闭集）。
  定级＝**大修改**（跨两侧结构＋消费面），故先立 REQ-146 行与本壳、四问交裁，**零改码零改在册文档**。
- **2026-11-01**：本批另写成 Axiom-Flow 的 `PLAN-026` W26 与「承载 REQ-146」节、`knowledge-analysis.md` 的
  `KA-46` 与验收判据第 18 条（跨项目承接的文档面，对方工作区只写文档、零代码、零 git）。
- **2026-11-01**：W1 关闭。「待裁点与裁决」节由「推荐口径」改为「裁决取值」并留取值依据（用户令
  「开始执行，先做 W1 回填 T1~T4」，四问按推荐取值：T1 挂既有目录腿同批／T2 仅梳理屏可见／
  T3 `kp_id=null` 照常抽题／T4 编号唯一对上节则挂节否则挂章）；W2 判据口径同步为「`KA-46` 已成文、
  AF 动码待逐轮明示授权」。本轮零改码、零改 Axiom-Flow 代码、零 git。
- **2026-11-01**：W2 关闭。用户令「授予你权限进行改动」（AF 工作区逐轮授权，前一轮不沿用）后按 TDD 动码：
  先写四组红用例（`TestExerciseLabels`／`TestExerciseRows`／`TestSectionSpansOf` 新用例／
  `TestDerivedPageRange` 新用例），再落 `normalize/toc.py` 两枚纯函数与 `build_outline` 结构趟。
  实现中改判两处口径并同步 `KA-46`：① 同页去重只对**习题行**（原稿写「同页任一在册行」——那样会把与
  节标题同页的习题段整段吞掉）；② 模型正腿抄进的整块习题标签也归 `reference`／`exercise`，身份位收进
  `_outline_identity` 供逐页早落与定稿两趟共用（`KA-40` 改写面不含身份列，两趟不一致会永久留在行里）。
  门禁：AF `pytest tests -q` 1231 passed／18 skipped、`tests/contract` 289 passed、`ruff check src tests`
  干净。AF 侧零 git 操作，代码提交由用户指派的另一 AGENT 执行。
- **2026-11-03**：与 [REQ-149 壳（已关闭）](2026-11-02-exercise-out-of-kp-sequence.md) 的互读注记＝
  习题行只成在 8902 结构面（`af_kp` 行，供练习面抽题），**落共享表前经 REQ-149 的行级闸**
  （`node_type=exercise` 主判据、缺席回落 `toc_kind=exercise`）；本行 S1 产出的 depth2 习题行
  不会进入 `qed_knowledge_point`，也不出现在知识探索与课程学习序列（ADR 0028 G1／G5）。
- **2026-11-06**：接用户令二次进场（qed-intake）。用户令＝「先做完数学分析原理的内容面和数学分析习题集（习题）
  这块的解析，习题就不是按照知识点，而是按照课程＋章节，能对应上知识点最好，第一版就先到章节即可……
  关键就是对应上章节内容、题目和解答，后续如果练习错误通过 LLM 进行优化」。定级＝**大修改**（跨项目新增结构腿
  ＋根侧消费面＋练习面形态改判）。**归并判定**：本令与本壳 11-01 令是同一条链（习题→抽题→配对→归属），
  按 ADR 0016 一任务一行一壳与「归并不删壳」，**并入本壳**而不新开 REQ-153；壳状态 `Accepted`→`In Progress`，
  台账行 S1~S5 **冻结不改写**，S4 的延后改判只落本壳（ADR 0023 的改判须用户裁决＝本轮 T7 已由用户当场选定）。
- **2026-11-06**：本轮只读取证（零改码、零写库、零 AF 写入、零 git）＝经 8900 只读端点读 b07 全本状态、
  92 行章节骨架与页数据实文，直读 `exerciseParse.ts` 与 `practice.py` 的列域与两道门，九条读数落
  「现网取证（2026-11-06）」表；原始读数留 `.qoder/tmp/probe_b07*.txt`（临时件，不入库）。
  三条决定性事实＝① b07 **题解合一**（页眉实文与 p12「【8】…证 当 $n=2$…」实证），故未入库的
  `mathanalysis-b11`／`b17` **非必需**，省掉一整本下载＋解析窗口；② 现有抽取器**两条版式判据都不命中**
  （题号锚不认 `【N】`、答案引导要求冒号），这是本轮最小必修项；③ 长题跨页（p30 题号零命中）⇒ 切题必须
  在全书拼接后做，支撑「439 页不宜留在前端」的 T5 裁值。
- **2026-11-06**：四问交裁并回填 T5~T8（用户当场四选）＝T5 题目结构腿归 AF／T6 章节坐标零 DDL 进
  `source_ref`＋`meta`／T7 v1 不做知识点映射（`kp_id` 留空，S4 延后）／T8 先落壳与设计稿等批再动码。
  据此改判 W3（按册内坐标抽题、人选节不人选页）、W4（章节坐标做、知识点归属延后）、W6（demo 门改从节行抽题）、
  W7（含设计稿晋升与两条版式判据），新增 W8（AF 发函）、W9（根侧消费腿）、W10（b07 脏节前置修正）、
  W11（执行窗口清单，b05 内容面顺序排在此、承载仍在 REQ-150）。写成「设计稿（待评审）」节 D1~D7
  ＝目标形态／切分规格 R1~R10／AF 读面请求稿／入库映射表／发函条目与 `KA-49` 草案／v1 边界与六条代价／分期与门禁。
  **本批到此为止等用户批**：批准前不动码、不写 AF 侧文档、不发函、不 git。

## 验证与验收

- 文档面：根侧 `pytest tests/contract -q`（计划／台账／链接三类）全绿；Axiom-Flow 的文档类契约测试全绿。
- 实现面（动码后）：Axiom-Flow `pytest tests -q`＋`ruff check src tests scripts`；根侧 `pytest tests -q`＋
  `ruff`；`web-ui/` 内 `npx tsc -b`、`npx vitest run --no-file-parallelism`、`npm run build`。
- 真机：W6 的 demo 门读数（请求全 200、只指 8900、控制台零报错、三档宽度）。

## 回滚

- 结构腿是**新增行**，回滚＝按 `model_ref='rule:exercise'` 反查本腿产出的行并逐条删除（与在册行去重过，
  不会误伤模型行）；删除前先出只读计数与逐条清单交用户签认。
- 根侧改动集中在练习面一处入口与 `kp_id` 的写入值，回滚＝入口下线、`confirmImport` 退回恒 `null`；
  已入库题卡不受影响（`kp_id` 只是可空归属列）。
- 两侧均零 DDL、零迁移，无不可逆的数据形状变化。
- **本轮新增面（2026-11-06）**：题目结构腿是 AF 侧**新增读面与新增行族**（不碰 `af_kp`），回滚＝按 `batch`
  反查删除，删除前出只读计数与逐条清单交用户签认；根侧入库题按 `model_ref='rule:question'` 反查，
  逐条 `retired` 置位（软退，不物理删，既有列）；章节坐标只在 `source_ref`／`meta` 的 JSON 键里，
  回滚＝停止写入，已入库题卡不受影响（读侧对缺键容错）；练习面两级树回滚＝退回单枚页区间输入框。

## 关闭与归档

- **关闭事实（2026-11-22）**＝`Not Applicable`：本行设计的消费链已被 REQ-168／169／171／177 整体取代，
  W3~W11 无实际执行；S1 的结构腿成果保留在册并由新链消费（逐条见「过程与证据」收尾条）。
  归档判定 `Retain`，已移入 `docs/history/plans/2026-11/`。
- 以下四行是收口前的原判据原文，保留以存证（已不再作为关闭前置）：
- 关闭前置＝S1~S5 逐条达成（Axiom-Flow 侧结构与根侧消费面各有取证读数），文档随步完成，三门禁全绿。
- **S4 的达成面已被 T7 延后至 v1.1**（用户 2026-11-06 当场裁定）：v1 收口时 S4 未达成 ⇒ 本行按任务生命周期取
  `Partial`（或用户裁定的移交型 `Achieved`，把 v1.1 映射另立行承载），**不静默关闭、不改写台账行的 S 列**。
- 若对方（Axiom-Flow）侧结构腿未落地而根侧消费面已就绪，按任务生命周期取 `Partial` 或移交型 `Achieved`，
  由用户裁定后回填；不静默关闭。
- 归档判定 `Retain`：过程记录（三形态对照、去重取值、区间例外的前后对照）不可再生。
