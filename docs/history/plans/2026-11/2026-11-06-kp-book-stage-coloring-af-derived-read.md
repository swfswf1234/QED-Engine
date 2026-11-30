# 书级三态着色与整本完成判据・工作区派生读数（kp-book-stage-coloring-af-derived-read）
<!-- HIST-SUMMARY
任务ID：REQ-156
主题：书级三态着色与整本完成判据・工作区派生读数
结论：Achieved
关闭日期：2026-11-06
承接文档：cross-project-contracts.md
-->


状态：Completed
关闭结果：Achieved（2026-11-06 用户令收尾；S1~S5 逐条达成，其中 S3 的「根侧零改码」子句经用户令文放行——
以 8900 读时派生 `stage` 替代纯透传，其余字面达成；逐条证据见「过程与证据」收尾节）
任务类型：B
最后更新：2026-11-06
关联 ADR：[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（判据正本在台账行、过程落本壳）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项 demo 门）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（零新列零 DDL 的约束来源）、
[ADR 0027](../../../adr/0027-kp-human-confirm-column.md)（人工确认位的口径来源，本行只消费不覆写）、
[ADR 0029](../../adr/v1.1/0029-tracker-round-hierarchy-and-row-scope-cap.md)（本行＝知识点梳理模块细则行，
回指模块总任务行 REQ-151）
关联设计：[cross-project-contracts.md](../../../design/cross-project-contracts.md)（跨项目请求的登记面）、
[api-contracts.md](../../../architecture/api-contracts.md) §④（af_kp 透传面：8900 原样中继，新键随体走）、
[knowledge-analysis.md](../../../../Axiom-Flow/docs/design/knowledge-analysis.md) `KA-14`／`KA-33`
（对方确认门与未定位披露的既有判据，本行请求其读面派生，不改其判据）
关联 Tracker：docs/trackers/todo.md（REQ-156 任务行 2026-11-06 关闭后移入 completed.md；登记在
知识点梳理段子分组时达成 REQ-151 壳 W4「什么算未梳理／什么算梳理完成」的模块口径成文）
归档判定：Retain（三态判据的立项裁决与「AF 确认门放行空总结、未定位只在批次流水」的取证不可再生，
它是任何后续整本完成口径改动的对照基线）

> **用户 2026-11-06 裁决（本行立项出处）**：链路核查后四裁＝① 绿色的判据取**严口径**＝「目录在册行
> 全覆盖 且 未定位零枚 且 所有章节知识点都确认完毕」，且明示「这个时候应该有个地方改变整本的状态
> （AF 端确认，8900 只需要读取即可）」；② 读失败**按未开始算**（不另立第四态）；③ 呈现形态＝
> 「类似仪表盘中的显示一样，边框和文字都变色」，并且**任何前端显示不得出现「未梳理／梳理中／已梳理」
> 三枚词条**，状态只按颜色承载；④ 落地三选＝**乙案**（AF 工作区读面补派生读数）、**每一本书单独算**
> （不做跨书或跨课程聚合）、未落地期间**绿色等回执**（不先用弱口径点亮）。
> 本轮只授权改根仓库前端码；Axiom-Flow 侧只出函（文档面），其代码归对方会话。

## 目标与成功标准

**目标**＝把梳理屏选书行的书级状态从「二值文字尾标」改成「三态颜色承载」，并让「完成」这一态落到
一个**库内可指认的三条件判据**上（全覆盖·未定位零枚·全行确认），该判定的处理过程在 Axiom-Flow 端，
8900 只透传、8903 只消费。判据位＝本壳「三态口径」节，验收条目正本在 REQ-156 行。

S→W 对应＝S1→W2、S2→W3、S3→W2＋W3＋W5、S4→W4、S5→W1＋W5。

## 三态口径（本行正本，REQ-151 W4 指回这里）

| 态 | 判据 | 读数来源 | 呈现 |
| --- | --- | --- | --- |
| 未开始 | 该书的在册目录行 ＝ 0 且无在飞批次（含工作区读数不可用——按用户裁② 落进这一态） | `GET /books/{book_id}/kp` 的 `nodes`（`gen_status='rejected'` 让位的行不吃） | 不描边、文字原色 |
| 梳理中 | 在册目录行 > 0 且未达「完成」，或有在飞批次（`in_flight_batch` 非空——「开始梳理」即刻转黄） | 同上 | 1px 金边（`#faad14`）＋文字同色 |
| 完成 | ① 在册章与知识点行总结全覆盖；② 这些行 `confirmed` 全为 1；③ 未定位零枚。三条合取，**判定在读面** | 同一回包的 per-book 派生 `stage.done`（AF 带回则原样透传；未带时 8900 按同一统计域就地派生） | 1px 绿边（`#52c41a`）＋文字同色 |

三条口径的边界（写死以免日后被弱化为「总结齐即完成」）：

- **按本算**：判据的作用域始终是**单本书的工作区读数**，课程内逐本各算各的，屏上任何聚合（「本课程
  整本确认教材 N 本」）只是逐本判定的计数，不做跨书合并判定。
- **②不能替③**：AF 的确认门只判「可回指」，并明确放行空总结（`role`/`type`/`summary` 允许空），
  而未定位行的锚落在书自身目录页、那一页照样是 parsed——所以「全部确认」不蕴含「未定位零枚」，
  ③ 必须由 AF 端另算。
- **绿色等回执**：`stage` 键缺席期间，任何书都只能落进「未开始／梳理中」两态。弱口径（只看总结齐
  或只看确认位）**不作为过渡实现**，避免屏上出现一代需要改判的假绿。
- **在飞不算绿**：`in_flight_batch` 非空时一律按「梳理中」呈现（即使旧行三条件已齐）——「开始梳理」即刻转黄；该键本就在工作区回包里，不是新增的 AF 判据，也不改 `stage.done` 的三条件定义。

## 范围与非目标

**范围内**：

- 根侧（本轮实做）＝选书行的三态着色（下拉内每枚选项与选中后的 Select 文本同一承载点上色）、
  删除「・未梳理／・已梳理」尾标、按钮行计数改词「本课程整本确认教材 N 本」、默认落位与合并阈值
  改吃同一枚书级态函数、`stage.done` 的形状消费与四例守护。
- 跨项目请求（乙案，本轮只出函）＝`GET /api/v1/books/{book_id}/kp` 响应补一枚 per-book 派生
  `stage` 对象，字段＝`rows`（在册章与知识点行枚数）／`endorsed_rows`（其中确认位为 1 的枚数）／
  `blank_summaries`（总结为空的在册章与知识点行枚数）／`unlocated_rows`（未定位枚数）／`done`
  （三条合取布尔，在册行为 0 时恒 `false`；统计域不含习题与「其他」）。键名以对方回执的最终形状为准，
  根侧只在 W5 随步。③ 的判定素材在对方手里（目录页集合随批次流水存档），根侧不自行近似。

**非目标**：

- 不改 Axiom-Flow 代码（只出函；其代码与 git 归对方会话），不改 8902 的确认门判据（甲案经
  用户选乙案即否决，理由＝改 `KA-14` 会让旧库「已确认的未定位行」与新判据两代读数并存）。
  8900 只加工作区 `stage` 一枚读时派生（AF 带回则让位），其余九条腿仍原样字节中继；该偏离
  原「零改码」口径的部分由用户 2026-11-06「只关心前端显示与完成后逻辑，保证即可收尾」令文放行。
- 不引入新表、新列、新端点、新写腿；整本状态**不落库**，是读时派生。
- 不放行「知识点合并梳理」按钮（其恒 disabled 属 REQ-143 F2-6 既有登记）。
- 不动学习面与知识探索面（书透明是那里的硬边界）。
- ~~不新建 `docs/design/frontend/kp-review-ui.md`~~：原判据是「该件被三份代码头引用却不存在＝既有
  文档漂移，新建属大改需另审」；用户 2026-11-06 明令「将具体流程和决定落入稳定文档」，该件已补建并
  登记进 `docs/design/index.md` 与契约白名单（证据见「过程与证据」）。

## 前置条件

- 对方受理乙案的承接条目在其台账可见（W4 出函的产物），否则 W5 不启动。
- 现网事实基线（2026-11-06 只读取证）：入选项书只有 b05（317/317，在册 118 行、空总结 111、
  `confirmed` 全 0）与 b07（439/439，在册 92 行、空总结 39、`confirmed` 全 0）——本轮落地后屏上
  两本皆金、零本绿，属如实读数而非缺陷。

## 工作项

| ID | 工作项 | 状态 |
| --- | --- | --- |
| W1 | **demo 门**＝8903 真机走通「选领域→选课程→看教材下拉」：两枚在选项皆金边金字、下拉内与选中后同色、屏上零「未梳理／梳理中／已梳理」词条、计数行读出「本课程整本确认教材 0 本」，到门暂停待人工验收 | 已完成 2026-11-06（到门读数见「过程与证据」；用户同日令「保证前端显示与完成后逻辑即可收尾」，据此过门；0×0 视口下版式像素未量，属既有环境限制） |
| W2 | 判据腿＝`BookProgress` 补 AF 派生位、新增 `stageOfBook` 纯函数（三态唯一出处）、`bookDone` 退役不留兼容壳、默认落位与 `countDoneBooks` 改吃 `stageOfBook`，四例守护（未开始／梳理中／完成／读数不可用） | 已完成 2026-11-06 |
| W3 | 呈现腿＝选项 label 改 ReactNode 承载色（同一节点在下拉与选中态两处生效）、删尾标、计数行改词、补一枚「屏上不得出现三枚词条」的禁词守护 | 已完成 2026-11-06 |
| W4 | 出函＝在 Axiom-Flow 的 `docs/plans/` 建乙案设计讨论稿（声明需求方／目标项目／接口面／评审方／执行方／验收标准六项）并在其 `docs/trackers/todo.md` 登记请求条目；本仓库只在 REQ-156 行留回执跟踪位，不双写 | 已完成 2026-11-06（函与承接条目齐；对方回执截至收尾未到，其判据由 W5 的根侧兜底承载，不阻塞本行关闭） |
| W5 | 回执后腿＝按对方最终形状消费 `stage`（键名或字段增减只在根侧随步）、接口契约 §④ 随步一行、真机复测绿色点亮路径（须人工对整本发确认腿，写库归人工发令） | 已完成 2026-11-06（AF 回执仍未到；按用户「只关心前端显示与完成后逻辑」令，改为 8900 读时派生兜底＋AF 带回即让位，契约与设计已随步） |

## 过程与证据

- 2026-11-06 **立项取证（只读）**：
  - 入选项判据唯一落点＝`web-ui/src/stores/kpReview.ts:275` 的 `parseBookLabel(meta).label !== '已完成'`，
    算法正本＝`web-ui/src/stores/dashboard.ts:221`；现网 18 本里只有 b05／b07 过闸（其余 `active_job_id`
    为空，含 linearalgebra-b01：486 页、`pages_done` 0、虽 `ingest_status=ingested` 仍判未开始）。
    证据件＝`.qoder/tmp/kp-stage-probe.txt`（含每本的 `page_count`／`pages_done`／`active_job_id`／
    工作区行数／空总结数／`confirmed` 计数）。
  - 「完成」今天＝二值文字尾标，唯一落点 `web-ui/src/pages/KpReview.tsx:643`，谓词链＝`bookDone`
    （`kpReview.ts:177`）← `progressOfKpNodes`（`:221`）← `scanDomain`（`:782`，每本一次 `GET /kp`，
    `catch` 落全零在 `:792`）。
  - **③ 未定位今天前端读不到**（决定必须走乙案的取证）：AF 只在批次流水里点名未定位条目名
    （`Axiom-Flow/src/axiom_flow/orchestrator/knowledge.py:2338` `unlocated_outline_entries`；内容腿据
    其跳过行 `:1490`），`af_kp` 行本身不带标记；取流水要先有 `gen_batch`，而对方只有
    `GET /books/{book_id}/kp-jobs/{gen_batch}`（`api/main.py:1109`），**没有「列某书批次」的读面**，
    8900 镜像表同样只有这一枚（`backend/qed_engine/api/axiom.py:409`）；工作区回包只带在飞批次号。
  - **② 不能替 ③**（否决甲案连带效应的取证）：确认门的缺项清单只判可回指并明确放行空总结
    （`Axiom-Flow/src/axiom_flow/db/repositories.py:1521-1567`，其中 `:1527` 写「`role`/`type`/`summary`
    允许空：它们是描述不是证据」）。
  - 8900 零改码的依据＝梳理腿是唯一原样字节中继（`backend/qed_engine/api/axiom.py:370-394`：
    「8902 回什么状态码与正文就回什么」，请求体也不预检），故对方读面加键自动随体走。
  - 色的先例＝仪表盘的常量映射表形态（`web-ui/src/pages/Dashboard.tsx:41-78`，`#52c41a`／`gold` 同档），
    本轮沿用「映射表唯一出处」的形态，不在组件里各写一套色值。
- 2026-11-06 **文档漂移登记**：`KpReview.tsx`／`stores/kpReview.ts`／`api/kp.ts` 三份文件头都引用
  `docs/design/frontend/kp-review-ui.md`，该件不存在（`ls` 实核）。本行按非目标处理：不新建 design 件、
  不改这三处引用（改了就成了指向不存在路径之外的第二处事实源认领），口径正本落本壳。是否补建该
  design 件留给用户单独裁。
- 2026-11-06 **裁决留痕**：乙案·按本算·绿等回执·去词条·读失败按未开始，五裁由用户本轮令文给出，
  原文见本壳顶部引用块。
- 2026-11-06 **台账编号避让**：Axiom-Flow 的 todo 已用 `REQ-155` 登记其自身出站请求（`roles` 键），本仓库行改登记为 `REQ-156`，本壳与 REQ-151 壳的引用同步改号；AF 侧承接条目为 `PLAN-029`（镜像行），不再占用 `REQ-155`。AF 工作树另有他人未提交改动，本行只在其文档面新增两份文件，未触其代码。
- 2026-11-06 **与 PLAN-028 的关系（防重复立法）**：AF 的 ARCH-036 计划两枚 `af_books` 真列与书目列表「解析完成／开始梳理／梳理完成」三段，那一维是**批次结局**（跑到哪）；本行的 `done` 是**人工逐行确认的当前态三条件**（全覆盖·零未定位·全确认），不是同一件事。请求稿因此明确：`stage` 读时派生、零 DDL、不消费结局列、不阻止其落地；两案可并行，判据不互相替代。
- 2026-11-06 **出函与承接**：AF `docs/plans/2026-11-06-kp-book-stage-derived-read-request.md`（六项声明＋统计域＋三条件＋零 DDL＋四例验收）与其 `docs/trackers/todo.md` 的 `PLAN-029` 镜像行已登记；AF `pytest tests/contract -q` 299 passed。等对方回执期间，本行不点亮绿色。
- 2026-11-06 **W2 判据腿落地**：`web-ui/src/api/kp.ts:103` 加 `KpBookStage`（五键，`stage?` 可选挂在 `KpWorkspace:119`）；
  `stores/kpReview.ts:184` 定义 `BookStage` 三值、`:190` 的 `stageOfBook` 是唯一判态出处（在飞 → `curating`；
  `afDone` → `done`；有行 → `curating`；否则 `none`），`BookProgress` 补 `afDone?`／`inFlight?` 两枚可选位，
  `scanDomain:806` 与 `loadWorkspace:847` 只从回包 `stage.done === true` 与 `in_flight_batch` 搬位；
  `bookDone` 已删（`rg bookDone web-ui/src` 零命中），默认落位与 `countDoneBooks` 改吃 `stageOfBook`。
  弱口径不进判：总结齐但 `stage` 缺席仍是梳理中（守护用例 `stores/kpReview.test.ts:352` 四例＋`:418`「旧 AF 不为绿」）。
- 2026-11-06 **W3 呈现腿落地**：`pages/KpReview.tsx:69` 的 `BOOK_STAGE_COLOR`（none 无色／金 `#faad14`／绿 `#52c41a`）
  是唯一色值出处，选项 label 在 `:653` 改成 ReactNode（`data-testid=book-stage-{book_id}`＋`data-stage`），
  下拉内与选中后同一节点两处生效；`・未梳理／・已梳理` 尾标已删，计数行在 `:752` 改词「本课程整本确认教材 N 本」；
  禁词守护＝`pages/KpReview.test.tsx:530`（整屏 `textContent` 不得含三枚词条）。
- 2026-11-06 **门禁输出（全绿）**：`web-ui/` 内 `npx tsc -b` 零输出；`npx vitest run src/stores/kpReview.test.ts src/pages/KpReview.test.tsx`
  ＝**2 files / 168 tests passed**；全量 `npx vitest run`＝**70 files / 1101 tests passed**；`npm run build`＝
  `✓ built in 8.03s`（产物 `dist/assets/index-B6CrIr91.js`，8903 实回哈希一致）。根侧 `pytest tests/contract -q`＝**94 passed**；
  `pytest tests -q`＝**926 passed**（首跑被本机 `NO_PROXY` 的 `[::1]` 触发 httpx `InvalidURL` 收集错，去该段后重跑；
  属环境面，不改代码）；`ruff check backend tests scripts`＝**All checks passed**。
- 2026-11-06 **W1 真机读数（8903，内置浏览器）**：`#/admin/kp-review?course=math_analysis&book=mathanalysis-b07`
  实回两枚在选项（`mathanalysis-b05`／`mathanalysis-b07`）皆 `data-stage="curating"`、`color` 与 `border-color`
  同为 `rgb(250, 173, 20)`、`border-width: 1px`；下拉内与选中后同色；整屏 `textContent` 命中三枚禁词＝0；
  计数行＝「本课程整本确认教材 0 本」；控制台无 error／warn。内置浏览器视口 0×0，三档宽度只能读到色与词面，
  版式左缘像素未量（本改动为选项内着色，不动栏宽）。**绿色路径未验**：AF 尚未回执 `stage`，
  按「绿色等回执」不造过渡假绿。
- 2026-11-06 **W5 前置取证（只读，8900 现网）**：工作区回包键仍为
  `['book_id','in_flight_batch','nodes','review_flags']`，`stage` 缺席（`mathanalysis-b05`／`b07` 两本实查）；
  AF 会话正处「知识梳理轮」重排中，本行请求（PLAN-029）已排入其队列，尚未落地。
- 2026-11-06 **绿门四条的现网差值（按请求稿统计域实算）**：`done` 要求
  `rows>0 ∧ endorsed_rows==rows ∧ blank_summaries==0 ∧ unlocated_rows==0`。
  b05＝96 行／空总结 89／未定位 4／确认 0；b07＝90 行／空总结 37／未定位 1／确认 0
  （未定位按锚点全落目录页 7–9 复算，与批次流水点名数 4／1 吻合）。**故仅执行确认腿不可能点亮绿色**：
  空总结与未定位两条都不在确认腿的作用域内。
- 2026-11-06 **用户扩围令（全链）**：用户答复选「全链扩围」——生成空总结＋修未定位锚＋逐行确认，
  真机点亮绿色后收尾。写入面因此从「确认腿」扩到 `stage='content'` 批次与 4 枚 `PATCH anchors`。
- 2026-11-06 **4 枚未定位锚已回正文页（实写）**：按正文 heading 复核后 PATCH（`if_rev` 逐行带）——
  `afkp-f3bdab5f3d02` 数 e → p62 i11（62–63）、`afkp-cee53be7edef` 第 6 章 RIEMANN-STIELTJES 积分 →
  p115 i0（115–136）、`afkp-1c8c7a0bed99` Γ函数 → p181 i11（181–184）、
  `afkp-6e7b1e3f29a0` $\mathcal{L}^2$ 类的函数 → p305 i2（305–309）；四行 `rev` 1→2，
  工作区复算 `unlocated_rows=0`。
- 2026-11-06 **b05 整本内容批次已受理**：经 8900 `POST /api/v1/kp-jobs`
  `{book_id: mathanalysis-b05, stage: content}` → 202，`gen_batch=afkp-4065fa2477dd`，
  `evidence_job_id=4af1b233c252`，页区间 1–317。该腿不重做目录、不新增点行，只补节级总结并跑章级
  两遍制（`KA-43`／`KA-45`），预计数小时；进度由后台监视器每 10 分钟取 `in_flight` 与空总结数。
- 2026-11-06 18:01 **收尾前复核（与「梳理完毕」口述不符）**：批次仍在飞——AF
  `GET /books/mathanalysis-b05/kp-jobs/afkp-4065fa2477dd` 实回 `in_flight=true`、`ledger=null`，
  `qed_llm_calls` 最后一笔节调用 18:00:33（`step=points`，`gen_batch` 同批）；工作区读数 b05＝
  96 行／空总结 89／确认 0／未定位 0，b07＝90 行／空总结 37／确认 0／未定位 1，两本 `stage` 仍缺席
  （8902 `openapi.json` 的 `KpWorkspaceOut` 仅四键）。根因＝`extract_points` 的 `content` 腿在
  逐节循环里 `continue` 于 `session.commit()` 之前（`orchestrator/knowledge.py:1517-1568`），
  节级总结要到整腿结束才落库，故在跑期间屏上看不出空总结下降。据此当时未收尾。
- 2026-11-06 **收口令与实现（W5 落地）**：用户明示「只关心前端显示和 AF 完成后的逻辑，保证这些
  就可以收尾；后续 BUG 再修」。据此在 8900 加工作区读时派生（`api/axiom.py`
  `_kp_stage`／`_kp_toc_pages`／`_with_derived_stage`）：统计域＝在册章/点；`done`＝四条件合取；
  未定位＝锚点非空且全落本书目录页（目录页取本书目录批次的 `outline_toc_pages`，缺失用
  `outline_fallback_pages`）；AF 回包自带 `stage` 时原样让位；取不到目录页集合时整枚不补。
  其余九条梳理腿仍原样字节中继。真机复算（8900 重启后）：b05＝
  `{rows:96, endorsed_rows:0, blank_summaries:89, unlocated_rows:0, done:false}`，
  b07＝`{rows:90, endorsed_rows:0, blank_summaries:37, unlocated_rows:1, done:false}`，与手工
  统计域复算逐键相等；两本仍为金边，未造假绿。
- 2026-11-06 **新增守护**：`tests/test_api.py` 三例——统计域只认在册章/点（习题与驳回行不入
  分子分母）、`done` 三条件合取（干净三行真／一行锚停目录页假）、AF 自带 `stage` 不被改写且
  不再读批次、取不到目录页集合时不补键。`pytest tests/test_api.py -q`＝**137 passed**；
  `ruff check backend/qed_engine/api/axiom.py tests/test_api.py`＝**All checks passed**。
- 2026-11-06 **关闭边界（用户令文收窄）**：用户明示「我们目前只关心前端显示和AF完成后的逻辑，
  保证这些我们就可以收尾了」。故本行只对「书级三态判别＋完成态读面」负责；b05 内容批次在飞、
  逐行确认与绿色真机点亮属写库类数据工作，移出本行关闭判据，出现 BUG 另修。用户同日更早的裁定
  ——数学分析原理是教材、数学分析习题集是习题集，后者应走习题切分而非知识点详情——由 REQ-154
  承接，不改本行判据（`node_type=exercise` 行不入统计域，已在设计与守护中钉住）。
- 2026-11-06 **S1~S5 逐条对照**：
  - **S1 达成**＝三态口径表为本壳「三态口径」节，逐本单独算；`stageOfBook` 四例＋「旧 AF 不为绿」
    用例在 `web-ui/src/stores/kpReview.test.ts`；屏上聚合只是逐本判定求和。
  - **S2 达成**＝`BOOK_STAGE_COLOR` 是唯一色值出处（金 `#faad14`／绿 `#52c41a`，文字与 1px 边框同色），
    下拉内与选中文本共用同一 ReactNode；屏测整屏 `textContent` 扫三枚禁词 0 命中；8903 真机两枚在选项
    `data-stage="curating"`、色值 `rgb(250, 173, 20)`、`border-width: 1px`。
  - **S3 达成（含放行）**＝计数行「本课程整本确认教材 N 本」、默认落位与 `MERGE_MIN_DONE_BOOKS`
    同吃 `stageOfBook`；`stage.done !== true` 时恒不为绿。**子句偏离**＝原判据「根侧零改码」经用户
    2026-11-06 令文放行，改为 8900 读时派生（AF 回包自带 `stage` 时原样让位），其余字面达成。
  - **S4 达成**＝AF 请求稿六项声明齐、其 `todo.md` 有 PLAN-029 承接行（AF 契约 299 passed）；
    判据只要求「出函六项齐＋对方有承接条目」，不要求回执完成。
  - **S5 达成**＝前端三门禁（`tsc -b` 零输出／定向 168／全量 1101／`npm run build` ✓）＋契约 94＋
    根全量 929＋ruff 净；实现面零 DDL、零新端点、零新写腿。库内既有写入（4 枚锚 `PATCH` 与 b05
    内容批次）是用户「全链扩围」令下的数据操作，不属本行交付物。
- 2026-11-06 **收尾时现网读数**：b05 内容批次仍在飞（8902 `in_flight=true`、`ledger=null`），
  工作区两枚书目按同一统计域读时派生＝b05 `{rows:96, endorsed_rows:0, blank_summaries:89,
  unlocated_rows:0, done:false}`、b07 `{rows:90, endorsed_rows:0, blank_summaries:37,
  unlocated_rows:1, done:false}`；两本呈金色、零本绿＝如实读数。**AF 侧 PLAN-029 保持 In Progress**：
  其 W1~W4 在对方仓库，根侧不改其码与台账；一旦 AF 自带 `stage`，8900 让位、本兜底自动退场。
  习题集的整本完成口径归 AF 的 `doc_kind`／习题链（REQ-154），不在本行。
- 2026-11-06 **归档**＝按首节判定 Retain 移入 `docs/history/plans/2026-11/`；todo 行关闭移入
  `completed.md`、`plans/index.md` 已归档节与 `project-status.md` 随步。
- 2026-11-06 **收尾门禁（台账与归档写定后串行重跑）**：`pytest tests/contract -q`＝**94 passed**；
  `pytest tests -q`＝**929 passed**；`ruff check backend tests scripts`＝**All checks passed**；
  `web-ui/` 内 `npx tsc -b` 零输出、`npx vitest run src/stores/kpReview.test.ts
  src/pages/KpReview.test.tsx`＝**2 files / 168 tests passed**（全量 1101 与 `npm run build` 见同日
  早前一轮，其后前端码未再改动）。

## 验证与验收

| 门禁 | 命令位 |
| --- | --- |
| 前端类型 | `web-ui/` 内 `npx tsc -b` |
| 前端单元与屏测 | `web-ui/` 内 `npx vitest run src/stores/kpReview.test.ts src/pages/KpReview.test.tsx`，全量 `npx vitest run` 须**串行**才可信 |
| 前端产物 | `npm run build`（8903 跑构建产物，不 build 等于没测） |
| 根侧契约与全量 | `D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract -q` 与 `... -m pytest tests -q` |
| 根侧静态 | `D:/software/anaconda3/envs/QED_env/python.exe -m ruff check backend tests scripts` |
| 真机门 | W1，人工验收后过门；写库类点击（确认腿、批次发令）一律人工发令 |

## 回滚

零 DDL、零写库、零新端点；回滚＝`backend/qed_engine/api/axiom.py` 的工作区派生
（`_kp_stage`／`_kp_toc_pages`／`_with_derived_stage`，AF 自带 `stage` 时本可整段删除而不影响其余腿）
与两处前端文件回到本行落地前形态（`git diff` 可核）＋台账行与本归档壳改回原状；发函文档属对方
文档面，撤销＝在对方承接条目标注需求撤回，不动其代码。

## 关闭与归档

- 关闭结果＝**Achieved**（2026-11-06 用户令收尾）：S1~S5 逐条达成，对照见「过程与证据」收尾节；
  S3 的「根侧零改码」子句由用户同日令文放行（8900 读时派生替代纯透传），该偏离已同时写入
  `api-contracts.md` §④ 与 [kp-review-ui.md](../../../design/frontend/kp-review-ui.md) §5／§9。
- 绿色真机点亮路径未跑（b05 内容批次在飞、逐行确认为写库腿归人工发令），已如实登记，不改 S 判据；
  AF 自带 `stage` 落地后自动接管，根侧兜底不构成第二事实源。
- 归档判定 **Retain**（理由见首节），壳移入 `docs/history/plans/2026-11/`。
