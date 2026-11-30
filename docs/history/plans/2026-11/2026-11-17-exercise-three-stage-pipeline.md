# 习题集三阶段链路・类型判定与审核披露（exercise-three-stage-pipeline）
<!-- HIST-SUMMARY
任务ID：REQ-177
主题：习题集三阶段链路・类型判定与审核披露
结论：Achieved
关闭日期：2026-11-22
承接文档：kp-review-ui.md
-->


状态：Completed
关闭结果：Achieved（2026-11-22 用户令「REQ-177 既然只有 W1 demo 门是唯一待办那么可直接收」：
S1~S5 逐条达成——W1 demo 门的 b07 半边已由 2026-11-17/18 真机批与 2026-11-22 供给门批实质走通
（895 题框、徽章四态真实读数、KaTeX 排版、快捷勾选五钮、批量确认 330/330 全 200），b11 半边经用户
明裁不重跑（同 REQ-178 收尾裁决）；「遗留与移交」节的两项前置（前端门禁受限、AF W18/19 待落地）
均已解除——vitest 70 文件 1229 passed＋build 产出已上 8903、AF W18/19/22 全部落码）
任务类型：B
最后更新：2026-11-22
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）
关联设计：[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（梳理屏习题面形态正本）、
[api-contracts.md](../../../architecture/api-contracts.md)（8900 端点形状总纲）、
Axiom-Flow `docs/design/knowledge-analysis.md`（`KA-*` 判据正本，本壳只消费读面形状）
关联 Tracker：docs/trackers/todo.md（REQ-177 行登记在练习与探索段细则）
归档判定：Retain（三阶段判定顺序、80% 配套门与审核三态是后续题行与练习面的消费口径）

## 目标与成功标准

**目标**：把习题集的处理固定为**先配套、后独立、皆无则红**的三阶段链路——预处理先判同套教材能否
覆盖本书（书名同族或章覆盖 ≥80%），不成立再判独立型（本书或同套题解本能否配出题目＋解答），
两者皆不成立＝红灯、不落目录；匹配梳理按章配题；审核以确认／存疑／否认三态披露在每题右上角。
目标＝可用书不被解析噪声误杀、不可用书不落假目录、审核结论在题框即可读。

条目化验收判据的正本在台账行（ADR 0023，REQ-177 行 S1~S5），本壳只承接拆解、取证与验收。

**边界**：根侧只改前端披露与契约文档；匹配门、红灯与审核腿的全部算法改动在 Axiom-Flow，
由请求壳 [REQ-178 壳](2026-11-17-af-exercise-three-stage-pipeline-request.md) 承接。

## 范围与非目标

**范围内**：

- `docs/design/frontend/kp-review-ui.md` §8／§11：三阶段顺序、80%／书名同族配套门、红灯零目录、
  审核三态徽章与守护；
- `docs/architecture/api-contracts.md`：习题读面补 `pair_state`／`pair_reason`／`verify_state`／
  `verify_verdict`／`verify_note` 五键与三态词；
- `web-ui/src/pages/KpReview.tsx`：题框右上审核徽章（确认／存疑／否认，中文 note 悬浮，
  `verify_state!=='done'` 不出）；
- `web-ui/src/stores/kpReview.ts`：三态文案／色值常量与纯函数；
- b07／b11 分开真机联调与门禁取证。

**非目标**：

- **不改 AF 算法**：配套覆盖计算、红灯、审核 prompt 与独立模式补 verify 全在 AF；
- **不加端点、不加表、不加列**：根侧零新端点、零 DDL，只消费既有读面；
- **不自动写库**：审核三态只披露，人工「审核成功」仍是唯一写入数据根的确认位；
- **不改教材面**：教材两层目录、知识点四态与合并梳理逐字不动；
- **不扩 REQ-171 判据**：其 S 列冻结；红灯新口径在本壳承载，回执写 REQ-171 壳的过程与证据。

## 前置条件

1. 2026-11-17 用户两裁已落：先匹配教材再判独立；80% 章覆盖或书名同族即算配套；
2. AF 侧 R1~R6 经发函→评审→执行→回执落地，8902 重启后 `openapi.json` 与读面形状可核；
3. b07／b11 目录批、内容批属 LLM 机时，**须用户逐段发令**；
4. `.env` 指向 `qed_test`；8900 不热重载（改码后重启）；8903 托管 `web-ui/dist`（改前端须
   `npm run build` 并比对哈希）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝b07 与 b11 **分开**各跑一轮：目录按本书 8 章落、题框可点、右上审核三态有真实读数；到门暂停待人工验收 | 已完成（b07 半边＝2026-11-17 真机徽章读数 110/81/26/662＋16 未判、2026-11-18 批量确认 81/81 全 200、2026-11-22 供给门批 521 题入库＋审核补跑 failed 662→2；b11 半边经用户 2026-11-22 明裁「b11 不用重跑」取消，同 REQ-178 收尾裁决） |
| W2 | **设计先行**：`kp-review-ui.md` 三阶段顺序／80% 门／红灯／审核徽章；`api-contracts.md` 五键；REQ-171 壳回执注记 | 已完成 |
| W3 | **前端审核披露**：题框右上徽章＋store 三态常量与纯函数；先红后绿 | 已完成 |
| W4 | **契约与文档守护**：§11 守护清单、API 契约测试随步 | 已完成 |
| W5 | **验收与门禁**：b07／b11 真机、三档宽度、根侧三门禁、AF 回执回填 | 已完成（b17 真机三档已验；b07 徽章与批量确认真机在册；前端门禁 2026-11-22 补齐＝vitest 70 文件 1229 passed／`tsc --noEmit` exit 0／build 产出已上 8903；AF 回执已回填，W18/19/22 落码；b11 半边经用户明裁取消） |
| W6 | **正文渲染与批量勾选（2026-11-18 用户令）**：题目／习题解走 `MarkdownView`（`$$…$$`→KaTeX，题包悬空 `$$` 归下一节、`\(…\)` 剥离、未闭合降级）；题框补「审核失败」徽章；详情加快捷勾选四钮（全部／存疑／否认／审核失败）；b07 上对存疑组一键审核成功 | 已完成 |
| W7 | **正文层级编号与字号（2026-11-18 用户令，同日改判）**：首行 `题目 1、25：` 加粗 15px，题面正文常规；空一行后独立加粗「习题解」标题，解答正文常规（公式仍 KaTeX）；编号＝「章序号、章内题序」由 store 纯函数派生（章号取章名、章内题序按正文同序），库内题号不动、悬空题回退原题号 | 已完成 |
| W8 | **习题解默认收起、点开就地展开（2026-11-20 用户令）**：「习题解」改可点折叠标题（▸／▾、`aria-expanded`），在题框内展开／收起、逐题独立、不弹层；题面恒常显；缺解答与读数失败在**收起态**即以标题旁灰字标出；切换钮吞冒泡不改整框勾选 | 已完成（代码＋用例；前端门禁与真机待跑，见「遗留与移交」） |
| W9 | **三步链口径落定与后台／练习分层（2026-11-20 用户令）**：① 红灯只判「这本习题集能不能用」（目录层）；② 梳理题目＋习题解、归章或待整理；③ 逐题确认（切分／题目／题解）。**后台展示全部题行**，课后练习只吃③确认正确的 | 已完成（`kp-review-ui.md` §8、`learning-practice-ui.md` §7、契约与代码随步） |

## 过程与证据

- 2026-11-17｜用户定档（原文要点）：①「第一步中首先是匹配教材，看是否已有教材能够覆盖，也就是
  判断是否是配套型，如果确认不是配套型才看是否是独立型（且可做习题+习题解匹配），是这两种类型
  才能落目录」；②「也不是都匹配才能。80%匹配就可以算，尤其是名称一致（XXX和XXX习题集等这种
  类型），万一解析有一点问题就失败实际效果肯定很差」。据此定级＝**大修改**（跨仓设计契约变更＋
  屏面改造＋算法腿），登记 REQ-177 行与本壳；对 AF 的发函登记 REQ-178 行。
- 2026-11-17｜只读取证（本轮未改任何代码）：b17 书名「数学分析原理（英文版）习题完整答案」含
  b05 书名「数学分析原理」→ 书名同族＝配套；b07「数学分析习题集」、b11「吉米多维奇数学分析
  习题集题解」不含 b05 书名，章名集合也与 b05 不同 → 独立型。解答证据：b07 行首「证／解」
  945 处、b11 答案段 p348-400、b17 英文 `Solution/Proof` 221 处——三本都有证据，红灯门不会误杀。
- 2026-11-17｜旧口径冲突登记：REQ-171 S1 的「零证据新书不判红、可跑一轮取样」与用户「否则红灯」
  冲突，按最新用户令由本壳取代，回执写入 REQ-171 壳过程与证据节，**不改其 S 列**（ADR 0022）。
- 2026-11-17｜根侧 W3 落码（先红后绿）：`stores/kpReview.ts` 增 `ExerciseVerifyVerdict`、
  `EXERCISE_VERIFY_LABEL`（确认／存疑／否认）、`EXERCISE_VERIFY_COLOR`（success／warning／error）
  与纯函数 `exerciseVerifyOf`（仅 `verify_state='done'` 且在闭集内才给值）；`api/kp.ts` 的
  `verify_verdict` 注释对齐三值；`pages/KpReview.tsx` 题框框头右端出审核徽章（`marginLeft:auto`、
  `data-testid=exercise-verify-{node_id}`、`data-verify`、中文 note 只进 `title` 悬浮）。
  新用例先红（`exercise-verify-afx-q1` 不存在）后绿：三文案三色、`failed` 与域外结论 `mismatch`
  零徽章、note 不进正文；store 侧另守护三态映射与色值表。页面整份 100 passed、store 整份
  135 passed；`npm run build` OK（`assets/index-D7yltY1F.js` 不变）、`npm test`＝70 文件 /
  1195 passed。
- 2026-11-17｜8903 真机（`?v=20261117w` 破缓存，实测包＝`assets/index-D7yltY1F.js`）：
  `book=mathanalysis-b17` 工作区 194 题框出 77 枚徽章＝22 确认＋55 存疑，与读面 `verify_state`
  逐项相符（26 failed＋91 无键零徽章）；样例悬浮 note 为中文（「解答末尾截断…」），ok 无 title；
  三档 1600／1200／860 徽章恒 77 枚、框右距恒 11px；213 条 API 请求全指 8900；控制台仅两条
  既存 KaTeX 数学字符警告。`reject` 现网无行，第三态由用例守护。
- 2026-11-18｜用户令（原文要点）：「正文部分的习题解没有好好渲染…需要优化正文渲染，另外在每个正文框上
  标注是 suspect、reject、failed，右侧栏加一个一键勾选（全部、suspect、reject、failed）…然后将
  suspect 部分一键审核成功，在 b07 这个范围内验证」。定级＝**小修改**（REQ-177 在途屏面的披露与操作增量，
  零新端点／表／列），承载本壳 W6；S2 判据随用户令改为四态（`failed`＝审核失败中性徽章）＋快捷勾选四钮。
  落码（先红后绿）：`stores/kpReview.ts` 的 `exerciseVerifyOf` 对 `verify_state='failed'` 给 `failed`，
  常量表补「审核失败」（色值 `undefined`＝中性），新增纯动作 `selectExerciseItems(preset)`（整批替换
  勾选、零命中可见拒绝、零出网）；`pages/KpReview.tsx` 题框两段改 `MarkdownView`（`$$…$$` 同行与跨行
  均走 KaTeX），详情栏章名与三钮之间加快捷勾选四钮。定向用例 `vitest run src/stores/kpReview.test.ts
  src/pages/KpReview.test.tsx --no-file-parallelism`＝238 passed（2 文件）。
- 2026-11-18｜W6 真机轮（8903，`?v=20261118d`，实测包＝`assets/index-CYLht_e6.js`）：
  b07 工作区 895 题框，徽章读数 110 确认／81 存疑／26 否认／662 审核失败＋16 未判；裸 `$$`
  盒 0（修复前 50 盒／81 处，报错源＝题包开 `$$` 掉在「题目」段尾，解答段失配，详见
  BUGFIX-055），`.katex-display` 2958，KaTeX 报错块仅 1（源数据括号不配平，原样降级是设计内）；
  控制台 148 条均为 KaTeX 严格模式 Unicode 警告、零 error；三档 1600／1200／860 快捷勾选四钮
  恒在场（右栏 221px 内折两行）。批量确认：点「存疑」得「整册已选 81 题」，点「审核成功」后
  81 条 `POST /kp/nodes/{id}/confirm` 全 200、收口 `GET /books/mathanalysis-b07/kp` 200，
  勾选清零；库侧回读 `exercise.items[]`＝suspect 81／confirmed 81，其余三组 confirmed 0
  （确认只落存疑集）。定向 3 文件 247 passed；全量见门禁行。
  带 `pair_state`／`pair_reason`／`verify_state`／`verify_verdict`／`verify_note`，断言五键原样
  过 8900；定向 2 passed。门禁：根侧 `ruff check backend tests` 全过；全量 `pytest tests -q`＝
  967 passed / 1 failed，唯一红为 `test_todo_plan_rows_exactly_mirror_active_plan_bodies`——
  REQ-176 台账行锚标题与 `2026-11-17-experiment-tracker-prompts-and-retrieval.md` 首行不一致，
  两件均为**他人在途未提交件**（`git status`：todo.md 已改未提交＋计划壳未跟踪），与本轮无关，
  归因不修；前端 `npm run build && npm test` 全绿（见上条）。
- 2026-11-18｜W7 落码（用户令「正文中的习题和习题解需要加粗加大字号，编号也要优化」）：
  `stores/kpReview.ts` 增 `chapterNoOf` 与 `exerciseDisplayNumbers`（章号取章名 `第X章`
  中文／阿拉伯数字，章内题序按页序＋题号自然序从 1 起；库内题号不动，悬空题回退原题号）；
  `pages/KpReview.tsx` 框头与两段标签统一带层级编号，标签／正文 15px、600 加粗。先红后绿：
  store 用例（章内自然序、中文章号、悬空回退、无习题空表）、页面用例（`1、1  题目：` 双空格、
  `15px/600` 计算样式）；定向 3 文件 250 passed；`npx tsc -b` 通过；`npm run build` 产出
  `assets/index-WFkT_1f3.js`；全量串行 `vitest run --no-file-parallelism`＝70 文件 / 1205 passed。
- 2026-11-18｜W7 真机轮（8903 新开页面，实测包＝`assets/index-WFkT_1f3.js`）：b07 895 题框，
  编号 `1、1`→`8、131`（章界 i171=`1、172`／i172=`2、1`，i379=`2、208`／i380=`3、1`，与正文
  同序）；标签文本 `1、1  题目：`／`1、1  习题解：`（双空格保留），标签与正文计算样式恒
  `15px`／`600`；悬浮 `原题 1`／`原题 4457`。读面只有一层章，故呈现两段；三段落形式需上游
  节层，未虚造。三档 1600／1200／860 标签恒 1790 枚（895×2）且 15px/600；242 条请求全指
  8900、状态全 200，静态资源仅 8903，零直连 8901／8902；控制台 66 条全为 KaTeX 严格模式
  Unicode 警告、零 error。观察（未修，待裁）：860 宽下长行内公式把题卡撑出横向滚动
  （栏 251／scrollWidth 681，最宽行内公式 469px；压到 13px 仍 407px），属 W6 `MarkdownView`
  渲染切换的既有形态，本轮字号使其增大约 15%。（该轮标签／正文双 15px 版式当日被用户改判，见下条）
- 2026-11-18｜W7 版式改判（用户令：「题目 1、1：」是首行、加粗加大；下一行起题面正文常规；
  空一行；大写加粗「习题解」；再下一行起正常正文格式的习题解）：页面用例先改后绿（104 passed），
  全量串行 70 文件 / 1220 passed；`npm run build` 产出 `assets/index-BqDH7pnZ.js`（8903 同哈希）；
  根契约 93 passed / 1 failed（另册 `experiment-tracker-prompts-and-retrieval` 壳标题不符，他人
  在途，归因不修）；8903 真机首盒
  `afkp-c23b36fc38b0`＝首行 `题目 1、1：` 计算样式 15px/600，题面与解答正文 14px/400（KaTeX
  在场），「习题解」独立标题 15px/600、上距 16px（题目标题 8px，即空一行），三档
  1600／1200／860 读数一致（中栏 251，正文 224=224 不出横向滚动）；248 条请求全指 8900、
  静态仅 8903、零直连 8901／8902，控制台零 error。设计正本 §8／§11 与 REQ-177 S2 措辞同步。
- 2026-11-18｜审核失败归因（用户问「1.4～1.8 习题解都是对的，为何审核失败」）：读面 895 题＝
  done 217／failed 662／empty 16（16 题 problem_only 从未送审）；`qed_llm_calls` 102 条
  exercise_verify 全部 `status=success`，失败不在调用层。逐条对账 prompt 方括号题号与回包
  item_no：662 枚缺失恰等于 failed 数，分三类——55 轮回 `[N]`（472 题）、10 轮回全角 `（N）`
  （98 题）、8 轮非 JSON／空回包（92 题）；另有 570 枚多余读数。1.4～1.8＝item_no
  6／8／10／11／13，属 call 1665（第一章 分析引论，2026-11-17 20:04，285s，11 题全以 `[N]`
  回包）→ 全部落 failed。根因＝AF「item_no 与允许集逐字相等」配对＋提示词「照抄方括号题号」
  歧义，非内容判否；修在 AF（包装归一、提示词给样例、坏轮重试／拆分），根侧零改动，待用户裁决。
- 2026-11-18｜用户令（原文）：「全部、成功、存疑、否认、审核失败需要对应正文进行筛选（加个成功项）」。
  定级＝**小修改**（在途屏面披露与操作增量，零新端点／表／列），承载本壳。落码（先红后绿）：
  `stores/kpReview.ts` 增 `ExerciseSelectPreset` 的 `ok` 与 `exerciseVerifyFilter`
  （`ExerciseVerifyVerdict | null`，`null`＝不筛），`selectExerciseItems` 五预设整批替换勾选的同时
  置筛选；`resetBody`／`loadWorkspace`／`selectNode` 习题分支、`setExerciseTarget`、开待梳理时清零。
  `pages/KpReview.tsx` 快捷钮改五枚（全部／成功／存疑／否认／审核失败），`ExercisePane` 在章与
  keep 过滤之上叠加 `exerciseVerifyOf(item) === verifyFilter`。新用例先红后绿：store（`ok`→
  `afx-q1`、筛选值、零命中不改筛选、开待梳理与选章清筛选）、page（成功／存疑／否认／审核失败
  只铺对应正文、全部还原、取消勾选题框不消失、选章退出筛选）；定向 2 文件 244 passed；
  `npm run build` 产出 `assets/index-B1oz0NIv.js`（8903 同哈希）。
  8903 真机 b07（`?v=20261118f`）：五钮在场；点「审核失败」→ 正文 662 框、徽章全
  `data-verify="failed"`、右栏「整册已选 662 题」；点「成功」→ 110 框全 `data-verify="ok"`、
  「整册已选 110 题」（与四组读数 110／81／26／662 相符）；点「全部」→ 徽章还原
  110＋81＋26＋662＝879 枚、16 枚未判零徽章即 895 框。控制台 189 条全为 KaTeX 严格模式
  Unicode 警告、零 error；资源 248 条全指 8900、静态 2 条指 8903、零直连 8901／8902。
  （大数据下指针点击与全量 DOM 读数多次超时，落点为筛选后读数与用例双证。）

- 2026-11-20｜**用户三步链定档（原文要点）**：「红灯我记得是目录这块，确认是否要梳理目录，也就是这个
  习题集是否可用，而题目梳理是第二步，梳理题目+习题解，然后归入章中或者待整理部分，而第三步则是确认
  习题+习题解是否正确（切分正确、题目正确、题解正确），梳理好的和待梳理的题目和习题解都应该显示在
  后台整体部分，课后练习才是只看整理并确认正确的部分」。据此定档两条硬边界（写入 `kp-review-ui.md` §8）：
  ① **后台展示全部**——梳理屏把已梳理与待梳理的题目＋习题解都放在屏上，确认态与审核态**不**决定
  「看不看得见」；② **课后练习只吃③确认**——供给判据＝已确认 ∧ 题包齐备。同步落「习题解默认收起、
  点开就地展开」的用户令。
- 2026-11-20｜**W8 落码（先红后绿）**：`pages/KpReview.tsx` 的 `ExerciseBox` 增本地 `solutionOpen`，
  「习题解」由静态标题改为 `role=button`＋`aria-expanded`＋▸／▾ 的折叠标题，解答正文仅展开时进 DOM；
  `onClick`／`onKeyDown` 均 `stopPropagation`（框本身是选择按钮，点标题不得顺带切换勾选）；
  解答缺失与读数失败先算一次 `solutionMissing`，**收起态**即以标题旁灰字「（未配到解答）」／
  「（解答未取到）」标出，展开后的占位同源。旧 `exercise-label-*-solution` testid 退役。
  用例（先红后绿）：新增三枚（默认收起／点开就地展开／再点收起且不改勾选；逐题独立＋`aria-expanded`
  两态；缺解答在收起态即可见），按新口径改判三枚旧例（三栏形态里的解答断言、层级编号里的
  「习题解」标题断言、两枚 KaTeX 公式例改为先展开再断言）。
- 2026-11-20｜**W9 落码（先红后绿）**：`stores/kpReview.ts` 增纯函数 `exercisePracticeReady`
  （`true`／`false`＝已确认但题包缺解／`null`＝未确认，与服务端 `has_solution()` 同律）；
  `api/learn.py` 的 `_sync_book_exercises` 增**供给门**——人工确认位为唯一放行位，未确认行记
  `skipped_unconfirmed` 只计数不入库，缺键按未确认（与 `_kp_confirmed_upstream` 同律）。
  **两件事不合并**：确认门在先、题解门在后，已确认但缺解答仍记 `skipped_no_solution`。
  用例（先红后绿）：`tests/test_learn_exercise_sync.py` 新增三枚（只投影确认行且未确认计数／旧批次
  缺键按未确认／已确认缺解仍走题解门），`_nodes()` 夹具在册行补 `confirmed=1` 并注明夹具语义变更；
  `stores/kpReview.test.ts` 新增一枚三值语义用例。
- 2026-11-20｜**只读取证（b07，经 8900）**：工作区 **903 行＝8 章＋895 题，题行 895/895 全挂章、
  待梳理 0**（此读数纠正 2026-11-13 的「61 行／缺章」旧象——那是被 11-16 删除的旧批）；
  题包 895 份齐备、其中 **883 份有实质解答**（12 份为「未配到解答」占位）；`confirmed`＝确认 191／
  未确认 704；审核读数＝`ok` 110／`suspect` 81／`reject` 26／`failed` 662／未判 16。
  ⇒ 供给门落地后「确认 ∧ 有解」交集是一趟可投影的真实规模。

- 2026-11-22｜**审核补跑全量完成＋ok 批确认（用户令「按章跑、逐章验收」）**：先只读取证定性 662 笔
  `failed` 是**修复前的陈旧读数**——全部 662 行的 `updated_at` 精确同一秒 `2026-11-18T02:27:40`
  （即 11-18 那次跑到 17 轮被暂停、`_verify_independent_pairs` 整批只在结尾 `commit()` 故未落库的
  那一轮），且 `verify_note` 全空；题号切分实证无缺陷（`split_exercise_items` 对真实原文切出
  `132`／`3911`，与库内 `item_no` 逐字一致；`exercise_item_key` 把 `3911`／`【3911】`／`[3911]`／
  `（3911）`／`3911.` 十种形状全折到同一把键），故 W22 修复有效、补跑是覆盖而非破坏。
  **脚本改造**（AF `tmp/verify_backfill.py`，用户 2026-11-22 授权）：加 `--chapter`（章名子串或序号）
  ＋**逐章 commit**——每次 `_verify_independent_pairs` 收尾各提交一次，中断只损当前章；
  原整本一次提交是 11-18 丢机时的根因。**逐章真跑**（本地 qwen，8900 网关，`qed_test`）：
  第一章 127→第二章 141→第三章 90→第四章 74→第六章 89→第七章 47→第八章 92，
  **`failed` 662 → 2（降 99.7%）**、`done` 217 → 877，合计约 73 轮模型调用、约 5.5 小时。
  **ok 批确认**（`tmp/confirm_ok_excluding_images.py`）：对 `verify_verdict='ok' ∧ confirmed=0`
  逐行 `POST /kp/nodes/{id}/confirm`（`if_rev` 守卫、不直改库），**排除题包含图片引用的 40 笔**
  （图片在屏上渲染不出，按用户 2026-11-22 口径不算审核成功）⇒ **330/330 成功、零失败**，
  `confirmed` 191 → **521**；导出面 521 行全 `confirmed=1`（练习消费门已通）。
  门禁：根 `tests/contract` **94 passed**、`ruff check backend tests scripts` 净、AF `tmp` 两脚本 `ruff` 净。

## 遗留与移交

- **（2026-11-22 收尾时已全部解除）**：原两项遗留＝①前端门禁与真机受 `spawn EPERM` 受限（已于
  本会话提权补跑：vitest 70 文件 1229 passed、`tsc --noEmit` exit 0、build 产出 `index-5mYVCREj.js`
  已上 8903 并经 CDP 真机验证）；②AF W18/W19「待开始」（已落码：80% 门 `EXERCISE_COMPANION_COVERAGE`、
  审核三态升级、W22 机械修复，AF 全量 1721 passed）。原记录保留如下以存证：
- **前端门禁与真机未跑（本轮能力边界，非漏做）**：`npx vitest run` 与 `npm run build` 需要加载
  `vite.config.ts`（启动子进程），在受限执行下被拦成 `spawn EPERM`，`npm run build` exit 1 且
  `dist/` 仍是 2026-11-18 的 `assets/index-B1oz0NIv.js`（未含本轮前端改动）。已跑到的：
  `npx tsc -b` **exit 0**；后端 `tests/contract` **94 passed**、
  `tests/test_learn_exercise_sync.py`＋`tests/test_learn_practice_plan.py` **26 passed**、
  `ruff check backend` **All checks passed**（仅 `tests/test_learn_practice_plan.py` 两处既有 F841
  红，属并行会话未跟踪文件，本轮不代改）。**本轮不得声称前端已通过门禁或真机已验收**；
  恢复更宽执行后须补跑 `vitest`／`build`／8903 三档真机。
- **AF 侧 W18／W19 仍「待开始」**（只读取其 PLAN-036）：配套 80% 门（`KA-71`）与审核三态升级
  （`KA-70`）未落地，`W20` b07／b11 重跑与 `W21` 回执因此未发车。本轮根侧零改动依赖它们——
  供给门、折叠展示与三值判据都只消费既有读面，AF 落地后自动接管。

- **2026-11-22 实测查出四条 AF 数据面缺陷（根侧前端行为正确，优化腿全部移交 Axiom-Flow）**——
  用户 2026-11-22 裁决「优化腿给 AXIOM-FLOW，我们这部分可以收尾」：
  1. **题包含图片时屏上渲染不出（98 题含 `![图N](pages/images/<sha>.jpg)`）**：根因两侧各一半——
     根侧 `MarkdownView` 只切 `heading`／`formula`／`paragraph` 三类、**无图片分支**，图片语法被
     当纯文本转义；且题包内是**相对路径**，8903 下解析不到、图片实存于数据根需经服务代理取。
     移交项＝AF 出**可访问的图片 URL**（绝对或代理路径）＋根侧补 `MarkdownView` 图片渲染分支。
     本轮**未确认**这 40 笔含图题（用户口径：图片显示不出不算审核成功）。
  2. **12 个题包解答段是占位文本「未配到解答」**（形态：`(N)` 子问 10、`1 - 1` 1、`【N】` 1）——
     AF 生成题包时判定失败就把提示语当正文写进 `## 解答`，来源段同时写「对应读数：模型判定失败
     （未造读数）」。屏面如实显示「未配到解答」，行为正确。移交项＝AF 该 12 题的切分修复。
  3. **题面串位（含教材正文）**：如 `【2】` 题包题目段把下确界定义、绝对误差与相对误差、
     数学归纳法等**整段教材正文**当成题面（661 字节里前 29 行都不是题）。归属 AF 题号切分。
  4. **存疑／否认的绝对主因＝切分不到位（397 笔里 318 笔占 80%）**：`suspect` 289 中
     **截断/不完整 158 ＋ 解答越界到下一题 80**；`reject` 108 中**越界 62 ＋ 越界类合计占多数**。
     根因＝`KA-56` 只让模型给 `solution_start`（解答起始行号）、**没有结束边界**，程序默认切到下一
     道被接受的题为止 ⇒ 切点一松，解答就吞进邻题；切点偏早则尾部被截断。移交项＝AF 在切分腿补
     「解答结束行号」或按题号边界收口，并复核 `split_exercise_items` 的题号候选面。
     判据建议：修后 b07 重跑，`suspect`＋`reject` 中截断／越界两类合计应从 318 笔显著下降。

## 验证与验收

- 单测：`web-ui/src/stores/kpReview.test.ts`（四态映射、快捷勾选五组（含成功）与零命中拒绝、
  正文筛选置位与开待梳理／选章清零、悬空 `$$`
  归下一节、层级编号的章号＋章内题序与悬空回退）、`web-ui/src/pages/KpReview.test.tsx`
  （徽章文案／色值／悬浮 note／failed 徽章、快捷勾选与存疑组一键确认、五钮筛选与全部还原、
  `$$…$$` 经 KaTeX 排版
  与开标记掉在题目段尾的实况、首行 `题目 1、1：` 与「习题解」标题 15px/600、两段正文不出 15px/600）、
  `web-ui/src/components/MarkdownView.test.tsx`（未闭合开标记降级、块内 `\(…\)` 剥离）；
  根侧 `tests/test_api.py`（五键透传不变形）。
- 门禁：根侧 `ruff check backend tests`、`NO_PROXY= D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/ -q --strict-markers`、`tests/contract`；前端 `npx vitest run`（串行）、`npx tsc -b`、`npm run build`。
- 真机：8903 新开页面加 `?v=`，比对 `assets/index-*.js` 哈希；b07／b11 分开走目录→题框→徽章；
  三档宽度 1600／1200／860；全请求指向 8900，无 4xx/5xx、零直连 8901／8902。
- 逐条对照台账行 S1~S5，达成证据回填本节（带日期戳）。

## 回滚

- 前端徽章与 store 常量独立，撤下即回旧题框；读面五键为增量，不消费即无影响。
- 文档口径回滚＝恢复 §8 旧段落与 API 契约旧行；AF 算法回滚在其仓库内由其会话执行。
- 红灯导致可用书被锁死时，以 AF 侧开关或回退匹配腿恢复旧行为，不删数据。

## 关闭与归档

- **收尾事实（2026-11-22）**＝`Achieved`（用户令「REQ-177 既然只有 W1 demo 门是唯一待办那么可直接收」）：
  S1 设计正本三阶段口径＝达成（`kp-review-ui.md` §8，旧「零证据不判红」改判留档）；S2 审核徽章四态＋
  快捷勾选五钮＋KaTeX 排版＋层级编号＝达成（store／页面／组件用例先红后绿，vitest 1229 passed）；
  S3 契约与 AF 读面五键＝达成（`api-contracts.md` §④，根侧零新端点零新表）；S4 真机＝b07 半边达成
  （895 题框、徽章真实读数、批量确认全 200；b11 半边经用户明裁取消，同 REQ-178）；S5 门禁与回执＝
  达成（根侧 contract 94／前端 1229／AF 1721＋ruff 净，AF 回执与 b07 证据已回填本壳）。
  **台账行 S 列零改写**（ADR 0023）。壳按 `Retain` 归档 `docs/history/plans/2026-11/`；零 DDL、零 git。
- b07／b11 联调完成后先请用户验收，再进入根表同步与课后练习面消费（已完成，b07 全量投影见 REQ-168）。
- **2026-11-22 用户裁决＝保留本行在册，仅回填证据与移交**（不关闭）：S1~S3 已达成；S4 的
  b07 一侧三档真机已走通（目录→按章题框→审核徽章，8903 实测），**S5 与 S4 的 b11 半面待 AF
  四条缺陷修复后重跑再判**。b11 当前 `items=0`（连题行都未成），用户令**暂缓**，与 b07 一并处理。
  故本壳继续留在 `docs/plans/`，不归档。
