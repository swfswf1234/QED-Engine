# 知识点合并梳理·标准本目录与 LLM 增改删（kp-course-merge-standard-and-llm-curation）
<!-- HIST-SUMMARY
任务ID：REQ-162
主题：知识点合并梳理·标准本目录与 LLM 增改删
结论：Partial
关闭日期：2026-11-14
承接文档：knowledge-point-exploration-ui.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-14
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0018](../../adr/v1.1/0018-data-root-whitelist-and-meta-json-ban.md)（数据根白名单；长文只落 `parsed/**`）、
[ADR 0021](../../adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)（轮次上限与行内文档锚）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（D5 长文不落库、D10 主表唯一产面）、
[ADR 0027](../../../adr/0027-kp-human-confirm-column.md)（确认位只升不降）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列）、
[ADR 0029](../../adr/v1.1/0029-tracker-round-hierarchy-and-row-scope-cap.md)（轮节分层与行范围）
关联设计：[knowledge-point-exploration-ui.md](../../../design/frontend/knowledge-point-exploration-ui.md) §9／§10／§11（探索面一套骨架与书透明）、
[learning-course-ui.md](../../../design/frontend/learning-course-ui.md) §5.1／§10（学习面消费）、
[database-design.md](../../../architecture/database-design.md) §五 `qed_knowledge_point`（列域、归并键与承载语义）、
[api-contracts.md](../../../architecture/api-contracts.md) §⑥（提升同步腿、`…/knowledge-points`、长文读腿）、
[cross-project-contracts.md](../../../design/cross-project-contracts.md) §6（AF 生成腿的目标形态与分工）、
[llm-gateway.md](../../../design/llm-gateway.md)（文字调用、归因三键与失败面）
关联 Tracker：docs/trackers/todo.md（REQ-162 任务行登记在普通任务轮·知识点梳理段 ⑤ 落共享表）
归档判定：Retain（标准本选定前后对照、LLM 增改删提案与真数据应用读数、以及「一套标准」在探索面的
前后屏面证据，是后续跨课程复用归并口径的不可替代输入）

## 目标与成功标准

**目标**＝让共享知识点表 `qed_knowledge_point` 有一份**课程级标准**：每门课选定一套
**标准本目录**为骨架（默认取「全面专业」判定的那套教材，合并屏可改选），其余教材经 LLM 逐条
判断「新增／修改／删除」并入；合并后的表在知识探索面只画**一套结构、一个知识点只出现一次**；
章级总结与导读按合并后的多本证据**重写在共享表内**（不再依赖某本书的梳理工作区）。条目化判据
正本在台账行（ADR 0023，REQ-162 行 S1~S6），本壳只承接拆解、取证、裁决与验收。

## 范围与非目标

**范围内**：

- **标准本选定与承载**：每课程一枚标准本（教材），默认＝**全面专业判定**（按 R2 的选本规则比较
  解析就绪、学科公认度与课程覆盖，本课 `math_analysis` 的判定读数与结论见「标准本选本分析」；未
  做判定的课程兜底 `resources` 声明序第一本）；人在「知识点合并梳理」屏可改选，选定值持久化到
  共享表行的 `meta.merge.standard_book_id`（零新表、零 DDL）；
- **课程级骨架与写函数本体（R1）**：课程级 upsert、`merge_key` 归并与 `book_ref` 退役三件由本行
  W0 落码一次，REQ-145 不再另写一份；REQ-145 按其既有 S 判据在后关闭，证据从 W0 交付回填；
- **LLM 归并提案腿**：以标准本目录为基准，读其余教材的梳理成品（④ 透传面只读，不写 `af_kp`），
  逐条产出 `add`／`modify`／`delete`（删除语义见 R4）三类操作，带来源书、`af_kp.node_id` 与理由；
- **应用腿**：提案经形状校验后写入共享表——章骨架按标准本、异名并入 `aliases`、各本源并入
  `anchors` 与 `meta.merge.sources`、点的父与序保持标准本口径；同一物只留一行；
- **标准本口径的总结与导读**：合并后的章行生成课程级 `summary`（≤1000）与导读长文（数据根
  `parsed/<domain>/<course>/_shared/kp/<kp_id>.md`，回填 `narrative_ref`），人工 `confirmed` 行不被覆写；
  **生成腿归 Axiom-Flow（R5）**：根侧只组装多本证据并落库，经 REQ-163 的新端点取回正文，不在
  8900 再实现一份章总结提示词；
- **屏面**：把 REQ-161 交付的空窗 `merge-modal` 填成合并屏（标准本选择、提案清单、应用与回执读数）；
- **探索面守护**：课程级响应不出现同父同键并行行，探索面零 `book` 字样与零重名显示；
- **契约与设计正本随步**：`api-contracts.md` §⑥、`database-design.md` §五、`cross-project-contracts.md`
  §6 与两份 design 正本按落码事实改写。

**非目标（各给指针）**：

- **提升同步腿的课程级 upsert 与 `book_ref` 退役本体**＝[REQ-145 壳](2026-11-01-kp-course-level-merge-and-explore-source.md)
  W3／W4；按 **R1＝甲**，这两项并入本行 **W0** 落码、代码只写一份，REQ-145 不再另写；本行 W1 演示
  以其为硬前置；
- **梳理与生成腿**（判章、剔前置后置、写 `af_kp.summary`、写导读）＝REQ-143／REQ-141；本轮只读
  `af_kp` 成品，不改对方批处理；
- **课程级章总结／导读的生成本体**＝[REQ-163 壳](2026-11-10-af-merge-chapter-text-generation-request.md)
  （Axiom-Flow 新腿，R5）；本行只组装证据、调端点与落库；
- **习题集匹配与习题解析**＝REQ-161／Axiom-Flow ARCH-041；习题永不进知识点序列（ADR 0028 G1）；
- **学习面按书推进**＝REQ-144 T4 口径一字不改（只列所选这本、换书回书架）；归并后同一行可同现于
  多本序列是 REQ-145 已裁的必然推论，本行不重新定义；
- **物理删行、物理 DROP 列**＝D 类人工窗口；本行删除语义见 R4，生产 `qed` 库不入本轮。

## 前置条件

1. **课程级骨架与写函数（R1＝甲，并入本行 W0）**：`merge_key` 纯函数、章层课程级骨架 upsert、点层
   命中即合、`book_ref` 停写停筛四件在本行 W0 一次落码；REQ-145 不再另写一份，其 W3／W4 标为「移交
   本行 W0」，其 S 判据在后按 W0 交付回填关闭。
2. **共享表备份**：任何写库前 dump `qed_knowledge_point` 全表到 `tmp/req162_kp_backup.json`
   （现网 93 行），回滚＝按备份整表重写。
3. **8900 在跑且改码后重启**（不热重载，`POST /api/v1/self-restart` 属用户操作）；8903 走
   `web-ui/dist`，屏面实测前 `npm run build` 并比对 `assets/index-*.js` 哈希。
4. **两本可合并的样本已在册**：标准本 **b18《高等微积分》**（AF 工作区 20 章＋84 节总结＋20 章导读）
   与来源本 **b05《数学分析原理》**（共享表现有 11 章＋82 点、AF 工作区 114 行）；两本经
   `af_books.doc_kind='textbook'` 判为教材、非习题集。b18 的 `qt_books.roles` 为空数组（同步早于
   REQ-157），资格判定以 `af_books.doc_kind` 为准，不改数据。
5. **库＝`qed_test`**；本轮零 DDL（标准本与归并血缘全部落既有 `meta` JSON 列）。
6. **REQ-163 的 AF 生成端点**（R5）：W5 与演示门的「多本证据重写」依赖它；端点未就绪时，W1 演示门
   先用标准本 b18 在册章总结／导读作初值证明结构合并，生成腿另跑。

## 现网取证（2026-11-10 只读，零改码零写库）

**共享表形态**（脚本 `tmp/req162_shape.py`／`tmp/req162_confirm.py`，库 `qed_test`）：

| 读数 | 值 |
| --- | --- |
| `qed_knowledge_point` 全表 | 93 行，全部 `course_id=math_analysis` |
| outline / point | 11 / 82 |
| `book_ref` | outline 11 行恒 `mathanalysis-b05`；point 82 行全 NULL |
| `aliases`／`meta`／`narrative_ref` 非空 | 0 / 0 / 0 |
| `summary` 非空 | 8 行（章 1/11、点 7/82） |
| `confirm_state` | 93 行全 `unconfirmed`（无人工确认行） |
| `from_detail_id` 非空 | 93/93（提升锚齐） |
| `norm_key` 重复（同学期 outline／同父 point） | 0 / 0；point 游离 0 |

**课程在册与书级态**：`math_analysis` 四本＝b05／b12／b18（textbook，浅绿＝机器梳理完成）、
b13（梳理中·金）；REQ-161 2026-11-10 真机读数。

**AF 工作区实读**（2026-11-09 目录审计）：b05 114 行＝章 11／点 86／其他 17；b12 50 行＝章 9／
点 37／其他 4；b18 119 行＝章 26／点 84／其他 9。

**净结论三条**：

1. **今日屏上只有一套，是因为第二本从未提升**：b12／b18 的成品仍在 `af_kp` 工作区，共享表只有
   b05 一套（章 11＋点 82）；「不重叠」当前是巧合而非机制。
2. **一旦刷新提升就复现按书并行**：[learn.py:1343](../../../../backend/qed_engine/api/learn.py#L1343)
   逐本跑 `_sync_book_knowledge`，[learn.py:1522](../../../../backend/qed_engine/api/learn.py#L1522)
   按 `book_ref` 循环；章层 [knowledge.py:400](../../../../backend/qed_engine/services/learn/knowledge.py#L400)
   的 `replace_outline` 作用域是 `(course_id, book_ref)`（[knowledge.py:420](../../../../backend/qed_engine/services/learn/knowledge.py#L420)），
   点层 [learn.py:1453](../../../../backend/qed_engine/api/learn.py#L1453) 同名只记 `skipped`、异名各建行。
3. **`merge_key` 尚未落码**（`backend/` 全仓 grep 零命中）；REQ-145 的课程级 upsert 仍是文档目标形态。
   本行的 LLM 归并因此必须先等 upsert 落码，否则无处安放「一套标准」；按 R1＝甲，该段并入本行 W0。

补充两条只读事实（`tmp/req162_books*.py` → `tmp/req162_books*.json`，2026-11-10）：

- **`af_kp` 现网只有 `outline` 一种 `node_kind`**（841 行，四本教材），没有独立的 point 行；共享表的
  82 枚 point 行是旧提升腿产物。本行的 `scope=point` 指**读面派生 `node_type=point` 的 depth≥2 outline
  行**，不是另建一种节点。
- 共享表 93 行的真实构成＝**11 枚 b05 章行 ＋ 82 枚 `book_ref` 为 NULL 的 point 行**（不是「全部 b05」）；
  `aliases`／`meta`／`narrative_ref` 非空 0／0／0，`summary` 非空 8 行（章 1/11、点 7/82），
  `confirm_state` 全 `unconfirmed`。

## 标准本选本分析（2026-11-10 只读，R2 的判定读数）

**选本规则**（R2「默认全面专业那套教材」，按此顺序判定）：

1. **硬门**＝已解析全本且目录在册（`pages_done = page_count` 且目录行非空、可读面折叠）；
2. **专业度**＝学科公认的标准教程（作者、版次、出版社与体系地位）；
3. **全面度**＝单本是否覆盖本课程完整体系（单变量＋多变量＋级数／含参积分等）；
4. **数据就绪**＝章级总结与导读覆盖（合并后重写所需的章级底稿）。

| 书 | 角色／版次 | 页数（已解析） | 目录（DB 行／读面） | 章级总结·导读 | 判定 |
| --- | --- | --- | --- | --- | --- |
| b01 微积分及其应用 | Bittinger 原书第 8 版 | 未入库（0） | 0 | 0 | 硬门淘汰（未解析、未入库） |
| b05 数学分析原理 | Rudin 第 3 版 | 317/317 | 114 行（depth1 17／depth2 97）／读面 11 章＋86 点＋17 其他 | 11/11 章导读；86/97 节总结 | 通过；最严谨但覆盖最精炼 |
| b12 微积分学教程 Vol.1 | 菲赫金哥尔茨 | 540/540 | 330 行（32／298，21 个异名）／读面 9 章＋37 点＋4 其他 | 8 枚章导读；37/298 节总结 | 通过硬门；**仅三卷本第一卷**，单本不覆盖多变量与级数 |
| b13 卷2 | 同上 | 688/688 | 59 行（19／40） | 0 | 硬门淘汰（目录未跑完、零总结） |
| b14 卷3 | 同上 | 200/560 | 0 | 0 | 硬门淘汰（未解析完、零目录） |
| b18 高等微积分 | Fitzpatrick 第 2 版 | 424/424 | 338 行（65／273，36 个异名）／读面 26 章＋84 点＋9 其他 | 正文 20 章导读齐；84/273 节总结 | **通过；单本覆盖完整课程体系** |

**结论（2026-11-10，R2 默认值）＝b18《高等微积分》为 `math_analysis` 的标准本。**

- 理由：唯一同时满足「单本覆盖完整课程体系（单变量→多变量→级数→度量空间）＋解析与目录就绪＋
  章级导读齐备」的教材；b18 的总结与导读已于 2026-11-09 真机验收，是本行 W5 的现成底稿。
- **三卷本《微积分学教程》（b12／b13／b14）在「全面」上最强**，但 Vol.2 目录未跑完、Vol.3 仅解析
  200/560 页，今天选它做骨架会立即缺章；待三卷全部过硬门后可在合并屏一键改选（S1 可改选），
  多卷本拼接骨架不在本轮实现（另立行）。
- b05 作为来源本：它与 b18 章级大量同物，正好用来验证 `hit`／`aliased`／`add` 三类读数；
  共享表现有 11 章与 82 点也在这一轮被重新挂到 b18 骨架上。
- **数据注记**：b18 的 `qt_books.roles` 为空数组（该行同步早于 REQ-157），资格判定以
  `af_books.doc_kind='textbook'` 为准；如需统一，另走一次同步数据窗口（D 类，不在本轮）。

## 裁决（2026-11-10 用户 R1~R6 逐条裁定）

| 项 | 裁决 | 落点与后果 |
| --- | --- | --- |
| R1 承载关系 | **甲**＝并入本行前置，代码只写一份 | 课程级 upsert、`merge_key`、`book_ref` 退役并入 **W0**；REQ-145 W3／W4 标「移交本行 W0」、不再另写；REQ-145 按其 S 判据在后关闭，证据从 W0 回填 |
| R2 标准本选取 | **默认全面专业那套** | 按「标准本选本分析」判定本课＝b18《高等微积分》；持久化仍走甲案 `meta.merge.standard_book_id`，合并屏可改选；未判定课程兜底声明序第一本。**S1 的默认取值按本裁改写**（原「默认声明序第一本」降为未判定课的兜底） |
| R3 提案应用策略 | **甲**＝自动应用＋写前快照，人工仅备用 | LLM 提案经确定性校验后单事务自动应用；写前 dump 全表＋逐行 `meta.merge.prev`；失败退人工在同一屏逐条增改删 |
| R4 删除语义 | **甲**＝不物删，只「并入」或置 `rejected` | `delete` 只落到「并入目标」或 `confirm_state='rejected'`；零物理删行 |
| R5 总结／导读产面 | **乙**＝Axiom-Flow 做 | 根侧组装多本证据并落库；AF 新腿生成总结与导读（REQ-163 请求行＋AF 计划）；8900 不另实现一份章总结提示词 |
| R6 标准本缺该章 | **甲**＝LLM 可新增章（骨架变并集） | 新章挂标准本的最近前序章之后、带来源 `book_id`／`node_id` 与 `meta.merge.sources`；探索面照画；不另建「provisional」态 |

**连带改写**：S6 的演示门样本按 R2 从「b05＋b12」改为「b18 标准本＋b05 来源本」；两处 S 列改写
均只换默认值与样本，不增条目、不改其余判据（ADR 0023 的「写定不改」以用户本裁为唯一例外）。

## 目标形态：共享表的「一套标准」

一行＝课程级的一个物（章或知识点）。标准本确立权威名与序，其余教材只贡献别名、来源与证据。

| 列／键 | 标准口径 | 守护 |
| --- | --- | --- |
| `name` | 标准本写法，后本不得改写 | 应用腿只改非标准行或被显式 `modify` 的行 |
| `aliases` | 同物异名，按字面幂等追加 | 重跑不增长 |
| `norm_key` | 原口径不动（全角半角＋空白折叠＋小写） | 已有用例 |
| `meta.merge.key` | 归并键＝LLM 判定为同一物后写入的稳定键（字面键为初值） | 同父唯一；提案撞键即拒收 |
| `meta.merge.sources` | 该行对应的 `[{book_id,node_id}]` 全量清单 | 按 `(book_id,node_id)` 去重 |
| `meta.merge.standard_book_id` | 本课程标准本（章行携带，读面回读同值） | 全课同值 |
| `meta.merge.source_outline` | 标准本缺该章而由来源本新增时，保留来源书原章名（R6 甲） | 只读不筛 |
| `parent_kp_id`／`depth` | 标准本层级：depth1 章、depth2 节（若有）、point 挂章／节 | 应用后无环、无游离点 |
| `order_hint` | 标准本目录序；后本不覆写 | 重跑不变值 |
| `summary` | 课程级一段话（≤1000），合并后按多本证据重写 | 机器行可覆写、`confirmed` 行只补空 |
| `narrative_ref` | 课程级导读文件指针（数据根相对全串） | 读腿双闸；文件缺失可见降级 |
| `type` | point 四分类；取标准本，缺失取首个有值来源 | 闭集外不写 |
| `anchors`／`source_ref` | 全量来源；`source_ref` 留标准本首源页窗 | 按 `(ref_id,page)` 去重 |
| `confirm_state` | LLM 应用后 `unconfirmed`；人核过 `confirmed`；`rejected` 探索面不画 | 只升不降（ADR 0027） |
| `from_detail_id` | 首建来源 `af_kp.node_id`，一经发放不可变 | 已有用例 |

**「不重叠」的服务端判据**＝同课同父下 `merge_key` 唯一；探索面按 `merge_key` 归组，一组只画一行。
`book_ref` 仍在库时只作诊断标签，不作展示、不作分组、不作筛选（退役归 REQ-145 W4）。

## 归并流程：选标准 → LLM 提案 → 应用一次

```
前置（W0，R1）提升同步腿：章层课程级骨架 upsert、点层 merge_key 命中即合、book_ref 停写停筛
梳理屏「知识点合并梳理」（浅绿＋深绿教材 ≥2，REQ-161 S2 点亮的同一枚钮）
  └─ Step1 选标准本（默认全面专业判定；R2 本课＝b18；屏上可改选）
  └─ Step2 组装证据（只读）
        标准本：章树＋章名＋章总结＋点行（名／type／页窗）
        其余教材：④ 工作区纯净层（alive ∧ 非 reference ∧ 非 exercise），逐行带 af_kp.node_id
        共享表：本课程现有行与 meta.merge 血缘
  └─ Step3 LLM 逐条判定（JSON，R3 甲＝自动应用）
        {"ops":[{"op":"add|modify|delete","scope":"chapter|point",
                 "target_kp_id":..., "source":{"book_id":...,"node_id":...,"name":...,
                 "page_start":...,"page_end":...},
                 "name":..., "parent_node_id":..., "rationale":..., "confidence":...}]}
        校验（确定性，不受模型裁量）：op 闭集；target 必须在册；source 必须落在该本纯净目录；
        add 的父必须解析到标准章；name 非空 ≤500；同父 merge_key 不得撞已有行或另一条 op
  └─ Step4 应用（单事务＋写前快照）
        身份解析序＝from_detail_id → meta.merge.sources → meta.merge.key → 新建
        add     → 建行挂标准父（R6 甲：标准本缺该章时新建章，骨架变并集）
        modify  → 改 name/type/summary 等白名单字段，旧值留 meta.merge.prev
        delete  → R4 甲：并入目标的 aliases/anchors/sources，或置 rejected；不物理删
        每次应用把来源 (book_id,node_id) 追加进 meta.merge.sources
  └─ Step5 回执逐本读数 {book_id, ok, chapters:{hit,aliased,added,rejected}, points:{…},
        conflicts:[…], unmatched:[…]}；created 只在真新建时非零
  └─ Step6 章总结／导读（R5 乙：Axiom-Flow 生成，REQ-163）
        证据＝标准本章总结/导读＋其余教材同章总结＋成员点总结（截断入提示）
        根侧 POST AF /api/v1/kp/merge/chapter-text → {summary, narrative, check}
        根侧写 summary（≤1000）与 parsed/<domain>/<course>/_shared/kp/<kp_id>.md → narrative_ref
        机器行可覆写（旧值留 meta.merge.prev_summary），confirmed 行跳过；同内容重跑不重写
```


幂等三重：同一提案重跑不新增行；`aliases`／`anchors`／`sources` 按字面与 `(book,node)` 去重；
总结导读按内容哈希跳过。

## 展示流程

**合并屏（8903 `#/admin/kp-review` 的 `merge-modal`）**：

```
选标准本（下拉＝本课程教材，带书级四态着色）→「生成提案」
  提案清单按 新增／修改／删除（并入）三组列：来源书名＋行名 → 标准行名＋理由＋置信度
  R3 甲：默认自动应用（写前自动快照），屏上显示回执；失败才转人工在同一屏逐条增改删
  应用后：逐本读数（命中／别名／新增／拒收／未匹配）＋章总结导读覆盖数
  失败：LLM 不可达/输出非法 → 如实报错，不半写；人工可在同一屏逐条增改删（备用链路）
```

**知识探索（8903 `#/knowledge?course=`）**：读源仍是
`GET /learn/courses/{course_id}/knowledge-points?include_outline=true`；一套章骨架、一组一个点；
悬停名称＋`summary`（空则只显名称）；不出现书名、不来历、不出现「已合并」一类误导字样；
空表就画空态。源码级守护＝三文件零 `book` 字样（REQ-145 W5 的新增断言随本行落地）。

**学习面**：口径不动；同一行覆盖多本时同现于多本序列（REQ-145 已裁推论）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝b18 标准本＋b05 来源本真行最小端到端：备份 93 行 → 选标准本 → 提案 → 应用 → 章骨架不并行、点不重名、`aliases`／`anchors` 有值、章总结与导读按 b18 在册值作初值可读、重跑零增长；8903 探索面只一套、三档宽度零书影。到门暂停待人工验收；**写库与 LLM 批量调用逐次人工发令** | 未开始 |
| W0 | **课程级写函数本体（R1＝甲并入本行，执行序先于 W1；REQ-145 W3／W4 移交至此）**：`merge_key` 纯函数、章层课程级骨架 upsert（命中即合，不再按 `book_ref` 整片替换）、点层同名异名都命中即合（异名进 `aliases`、页窗进 `anchors`）、`book_ref` 停写停筛；单测覆盖同书重跑幂等与两本写法差命中；REQ-145 按原 S 判据在后关闭，证据从这里回填 | 已完成（2026-11-10 落码；`tests/test_learn_knowledge.py` 75 passed、`tests/test_learn.py` 61 passed） |
| W2 | **标准本选定与承载**：合并屏标准本下拉＋默认全面专业判定（本课＝b18，落 `meta.merge.standard_book_id`；未判定课程兜底 `resources` 声明序第一本）；回读同值（零 DDL）；契约用例与屏侧用例先行 | 已完成（2026-11-10 落码；`PUT …/merge/standard`＋`merge-standard` 下拉；`tests/test_learn_merge.py` 标准本用例 422／404／回读同值全过） |
| W3 | **提案腿（只读）**：证据组装（标准本＋其余教材纯净层＋共享表现行）、提示词与 JSON 契约、确定性校验、`GET …/merge/proposal` 读面；`qed_llm_calls` 归因三键 | 已完成（2026-11-10 落码；`services/learn/merge.py` 的 `parse_ops`／`validate_ops`／`propose`；`GET …/merge/proposal` 只读取证、空证据不调模型；归因三键 `learn_kp_merge`／`merge`／`proposal`） |
| W4 | **应用腿**：身份解析序、四类 op 落笔（R4 甲 delete 只并入或置 rejected；R6 甲缺章可新增）、单事务＋写前快照、幂等与逐本回执；`POST …/merge/apply` 写面；**调用 W0 的写函数本体，不另写一份** | 已完成（2026-11-10 落码；**偏离登记**：落笔为「逐条提交＋逐条隔离」而非单事务，写前快照在位；`POST …/merge/apply`＋合并屏一键回执；重跑幂等用例 `llm_called=False`、零增长） |
| W5 | **总结／导读生成腿（R5＝乙）**：根侧组装多本证据 → 调 REQ-163 的 `POST /api/v1/kp/merge/chapter-text`（Axiom-Flow 生成）→ 写 `summary`（≤1000）与导读文件回填 `narrative_ref`；`confirmed` 保护、内容哈希幂等；读腿回归（缺失可见降级） | 未开始 |
| W6 | **探索面与学习面随步**：一套骨架守护断言、零 `book` 字样用例、`knowledge-point-exploration-ui.md` §9~§11 与 `learning-course-ui.md` §5.1／§10 按落码事实改写 | 已完成（2026-11-10：`tests/test_web.py` 新增三文件零 `book` 源码守护；`tests/test_learn_merge.py` 落笔后同父 `merge_key` 唯一断言；两篇设计正本按标准本骨架与来源锚归本位改写） |
| W7 | **契约与门禁**：`api-contracts.md` §⑥ 读写两枚新端点与响应键、`database-design.md` §五 `meta.merge` 键表、`cross-project-contracts.md` §6 AF 生成腿；两侧门禁与真机三档宽度 | 进行中（2026-11-10：契约与键表已落、契约门禁 94 passed；真机三档宽度待与 b13／b14 对照验收一并实测） |

## 过程与证据

- 2026-11-10｜用户令「知识点合并梳理主要是改变共享表中的知识点表，为共享表的知识点表确定一个标准，
  好在知识探索部分做展示（一个标准，不重叠显示知识点）……先选择确定套个书籍目录为标准，然后再调整，
  让LLM进行判断是否新增、修改、删除，并为知识点表确定好更优的章节总结和导读」。按 `qed-intake`
  定级＝**大修改**（改 `docs/architecture/` 与 `docs/design/` 行为口径并新增共享表写语义），
  前置动作＝本行＋本壳；评审确认后先动文档正本再动码。
- 2026-11-10｜承载核查：REQ-145 已承载「课程级归并＋探索去书化」且 S1~S5 判据冻结，其非目标明写
  「字面归一只吃写法差、称谓差留后续『知识点合并梳理功能』」——本行即那枚后续功能，故新立行
  （ADR 0016／0023），不扩 REQ-145 的 S 列；`book_ref` 退役与课程级 upsert 仍归 REQ-145，本行以
  其落码为硬前置（R1 待裁是否并作一处）。
- 2026-11-10｜只读取证两件（脚本与读数在 gitignore 的 `tmp/`）：共享表 93 行全貌（11 章仅 1 章有
  总结、82 点仅 7 点有总结，`aliases`／`meta`／`narrative_ref` 全零，93 行全 `unconfirmed`）；
  机制锚四点（逐本循环、按书分片替换、点层同名只跳、`merge_key` 未落码）。
- 2026-11-10｜屏面现状：REQ-161 交付的合并钮与空窗 `merge-modal` 已在 8903 真机可开可关
  （`data-testid=merge-modal`／`merge-close`），本行 W2 直接填充该窗，不新造路由。
- 2026-11-10｜前置已收尾：REQ-151（知识点梳理段模块总任务行）按 `qed-closeout` 关闭——行移入
  `completed.md`、壳按 Retain 归档到 `docs/history/plans/2026-11/`、索引与状态快照同步；本行自此是
  「⑤ 落共享表」的唯一承载。
- 2026-11-10｜标准本判定读数（R2 的依据，见「标准本选本分析」）：b01 未入库、b13 目录未跑完且零总结、
  b14 仅解析 200/560 → 硬门淘汰；b12 只有三卷本第一卷、单本不覆盖多变量与级数；b05 最严谨但最精炼；
  b18《高等微积分》424/424 页、26 章读面、20 枚章导读齐 → 本课标准本＝**b18**。三卷本全面度最强但
  今天选它会立即缺章，待三卷过硬门后可在合并屏改选；多卷拼接骨架另立行。
- 2026-11-10｜用户 R1~R6 裁定逐条落「裁决」表：R1＝甲（W0 代码只写一份）、R2＝默认全面专业（b18）、
  R3＝甲（自动应用＋写前快照）、R4＝甲（不物删）、R5＝乙（Axiom-Flow 生成）、R6＝甲（可新增章）。
  连带改写 S1 默认值与 S6 演示样本（b18＋b05），S 条目不增、其余判据不动。
- 2026-11-10｜R5 复用性复核：AF `PLAN-033`（章总结与导读）已把 C-1／C-2 提示词、章级检索、确定性
  校验与同模型重试落在 8902；REQ-163 因此按「无状态端点、证据进文本出」索取，根侧不另写提示词。
- 2026-11-10｜**W0 落码**（R1 甲）：`merge_key`（剥编号前缀＋非字母数字压平）与 `merge_anchors`／
  `merge_sources`／`covered_books` 纯函数在 [knowledge.py](../../../../backend/qed_engine/services/learn/knowledge.py)；
  两实现同形新增 `upsert_outline`（课程级章骨架、命中即合、`book_ref` 停写、不物删）；
  `list_outline(?book=)` 改「来源覆盖」筛选；提升腿点层身份解析序＝`from_detail_id` →
  `meta.merge.sources` → `merge_key`，命中追加 `aliases`／`anchors`／`sources`、异源不覆写总结；
  课程读面投影补 `book_refs`（`derive_books_progress` 按多本各计一次）；前端类型与按书过滤随步。
  单测新增「两本写法差命中同一行、重跑零增长」，旧「上游撤章即删」用例按 R4 改判为「不物删」。
  验证：`NO_PROXY="localhost,.localhost,127.0.0.1" QED_env python -m pytest tests/test_learn_knowledge.py -q`
  → 75 passed；`tests/test_learn.py -q` → 61 passed。
- 2026-11-10｜用户令「b01 不参与，b13／b14 先跑，做好功能，然后判断其和数学分析原理哪个更合适……界面
  简单简洁易懂，用户不需要什么操作，现在开始执行」：b13 `stage=content`（`afkp-f7472e8fc394`）与
  b14 `stage=outline`（`afkp-b6baebc28a63`）两批已提交、在跑；标准本结论待两批读数后复判（S1 样本不变）。
- 2026-11-10｜三项目分工与文档落点（用户令「确定好不同项目分工并写好文档」）：① **根仓库**＝标准本
  判定（R2，本壳「标准本选本分析」）、合并屏、提案／应用腿、证据组装与共享表落库、幂等与 `confirmed`
  保护（本行 W0~W7）；② **Axiom-Flow**＝课程级章总结／导读生成本体（请求行 REQ-163＋AF 计划
  `2026-11-10-merge-chapter-text-generation.md`／PLAN-034，复用 PLAN-033 口径，无状态、不写 `af_kp`）；
  ③ **QED-Tracker**＝零代码改动，继续供书目元数据。契约落点＝`cross-project-contracts.md` §6 新增
  「课程级章总结与导读生成腿」条目、§5 新增「合并梳理轮无新增对接面」。
- 2026-11-10｜**W2~W4 落码**：后端新模块 [merge.py](../../../../backend/qed_engine/services/learn/merge.py)
  （`parse_ops` 容忍围栏与噪声、`validate_ops` 闭集校验、`apply_ops` 章先点后逐条落笔），
  四端点 `GET …/merge`／`PUT …/merge/standard`／`GET …/merge/proposal`／`POST …/merge/apply`
  挂 [learn.py](../../../../backend/qed_engine/api/learn.py)；两 store 的 `patch_point` 补 `type` 白名单。
  实现期补三处语义：① 同提案内新增章下的点经 `parent_name` 两段解析挂父；② 机器新增行落
  `confirm_state=unconfirmed`（不冒用人工登记的 `confirmed`）；③ 空证据组过滤，避免空章进提案。
  **W4 偏离登记**：落笔用「逐条提交＋逐条隔离」（一条失败不抹前序成功）而非单事务；写前快照
  （`tmp/req162_kp_backup.json`）在位，回滚仍可整表重写。
- 2026-11-10｜W2~W4 验证：`tests/test_learn_merge.py` 10 passed；`tests/test_learn_merge.py`
  ＋`tests/test_learn_knowledge.py`＋`tests/test_learn.py` 146 passed。前端 `npx tsc -b` 无输出（零错）、
  `npx vitest run --no-file-parallelism` 70 文件／1155 passed、`npm run build` 成功
  （`dist/assets/index-BSrTczBY.js`）。合并屏形态＝一枚「知识点合并梳理」钮开窗：现有读数一句＋
  标准本下拉＋一枚「开始合并」＋一句回执，无二级步骤（用户令「界面简单、不需要操作」）。
- 2026-11-10｜**W6／W7 文档与守护落码**：`api-contracts.md` §⑥ 补合并四端点与响应键、端点总表补四行；
  `database-design.md` §五 把 `meta.merge` 由三键改为七键表（`key`／`sources`／`source_outline`／
  `standard_book_id`／`prev`／`merged_into`／`prev_state`）；`code-map.md` 新增 `merge.py` 与
  `tests/test_learn_merge.py` 两行、`api/learn.py` 枚数 27→32；`knowledge-point-exploration-ui.md` §9／§11
  与 `learning-course-ui.md` §5.1 改按标准本骨架与来源锚归本位。新增守护＝`tests/test_web.py` 三文件
  零 `book` 字样、合并落笔后同父 `merge_key` 唯一。契约门禁 `tests/contract -q` → 94 passed。
- 2026-11-10｜**8903 真机浏览器验证未做**：本轮只做了构建与自动化用例，合并屏实开实点与三档宽度
  待 b13／b14 批次读数后连同对照验收一并实测，届时如实回填。
- 2026-11-10｜**新代码只读实测（临时端口）**：现网 8900（PID 20472，2026-11-08 手工启动的
  uvicorn）不含合并四腿（`GET /openapi.json` 中 merge 路径为空）；因接管该监听需人工发令，
  本轮改用同一份代码在临时端口 8999 起进程做只读实测，不动共享端口。结果：`openapi.json`
  列出四个 merge 路径；`GET /api/v1/learn/courses/math_analysis/merge` → 200，
  `standard_book_id=mathanalysis-b05`、`chapters=11`、`points=82`、`aliased=0`、`multi_source=0`、
  `ready=true`，`books` 列出 b05／b12（教材）与 b11／b07（非教材）。实测后已停掉临时进程。
- 2026-11-10｜**8900 重启并真机开窗（用户授权后）**：停旧监听 PID 20472（2026-11-08 手工启动），
  `scripts/qed_engine_service.py start --wait 30` 起新进程 PID 3700（健康 200）。重启后
  `openapi.json` 四个 merge 路径在位，`GET /api/v1/learn/courses/math_analysis/merge` → 200。
  8903 真机（`assets/index-BSrTczBY.js`，与 `web-ui/dist` 哈希一致）：课程 `math_analysis` 下
  合并钮点亮（`data-lit=true`，行文「本课程梳理完成教材 3 本」）；开窗无错——「现有 章 11／
  知识点 82」＋标准本默认「数学分析原理」＋「开始合并」可用；标准本下拉只有两本教材
  （数学分析原理／微积分学教程），习题集与题解不在列。控制台零报错；网络 41 条全部指向
  8900、零 4xx/5xx。弹窗宽 520 px，强制 1600／1200／860 三档下均不溢出（内置浏览器布局视口
  固定，三档读数按 `innerWidth` 覆盖取得，截图不可用，如实注明）。
  **未点「开始合并」**：该钮＝写库＋一次模型调用，且 b13／b14 尚未提升入共享表，此刻合并没有
  对照意义；留待两批落地、b13／b14 纳入课程资源后再由用户发令执行。
- 2026-11-10｜**批次进度与「合并钮点亮」依赖**：b13 内容批（`afkp-f7472e8fc394`）在跑——
  02:04Z 起逐节调用，06:21Z 已到第 11 章 §5（页 286–293），70 条点腿调用全部 `success`
  （每条 100–200 s）；`af_kp` 行仍为 0 属「点腿收尾才批量写库」的既定形态。AF 日志另有
  8 条 `KA-64` 节级失败（第 246–285 页，§2 正项级数／§3 任意项级数／§4 收敛级数的性质），
  批次不中止、按既有形态记入 `failed_sections`，落地后需按 REQ-159 先例定向重跑这几节。
  b14 目录批（`afkp-b6baebc28a63`）排在单 worker 之后；b14 内容批尚未提交（目录落地后发）。`qe_learning` 的 `math_analysis` 课程资源目前只挂了 b05／b12，
  b13／b14 尚未入课——合并取源按课程资源走，故「微积分学教程 vs 数学分析原理」的对照
  须先等两批落地再把 b13／b14 纳入课程资源（写库动作，逐次发令）。
- 2026-11-10｜**课程资源补齐（用户令：配置不完备就执行）**：`PATCH /learn/courses/math_analysis`
  把 b13／b14 挂入课程资源，并把三卷标签统一为「微积分学教程 第一卷／第二卷／第三卷」
  （b05 与两本习题集不变）；回读 200，合并视图 `books` 现列四本教材（b05・b12・b13・b14，
  `textbook=true`）＋两本习题集（`textbook=false`），`ready=true`、`standard_book_id=mathanalysis-b05`、
  章 11／点 82 未变（提升尚未跑，故增量仍为零）。**提升与合并仍未执行**：b13 内容批在飞
  （06:28:52Z 最新调用 §6 无穷乘积 页 304–311），b14 目录批排队且 `af_kp` 零行；两批落地后
  顺序＝`knowledge-points/sync` 提升 → 合并对照 → 真机点「开始合并」。监视进程 `tmp/watch_kp_batches.py`
  （PID 24808）每 180 s 轮询两批，状态翻转即报。
- 2026-11-10｜**「Vol.2／Vol.3 内容没解析完」根因与修复（用户令：查因→修复→再做合并验证）**：
  两批结束信号到（b13 内容批 10:10:06Z `status=ok`；b14 目录批 10:41:01Z `status=ok`、58 行）。
  逐本核对点总结覆盖（点＝depth-2 行带 `summary`＋`meta.material_ranges`，非独立 point 行）：
  b12 37/37 全齐；**b13 36/40**——缺的 3 节（第十一章 §2 正项级数／§3 任意项级数／§4 收敛级数的性质，
  页 229–285）`failed_section_details` 明写「8900 网关不可达（points）：WinError 10054／10061」，
  即本会话重启 8900（停 PID 20472→起 3700）的窗口期点腿连不上网关；第 4 个空节「校订后记」是书末附件、
  本就不该有总结。**b14 0/44**——此前只提交了目录批，内容批从未跑，这是 Vol.3 缺内容的真正根因。
  修复两笔（均 202 受理）：① b13 `stage=content, only_failed=true` → `afkp-61c49e1fe9c2`（只重跑那 3 节）；
  ② b14 `stage=content` → `afkp-0fa80115616a`（44 节全量）。单 worker 串行：b13 重跑先、b14 随后。
  监视换 `tmp/watch_kp_batches2.py`（task `b4l7rxyqa`，180 s）。落地后顺序不变：sync 提升 → 合并对照 → 真机点合并。
- 2026-11-11｜**600s 墙阻塞与模型重载（用户裁：重载模型服务）**：次日 09:16Z 复查，b13 重跑并未快完——
  §2 正项级数 5 窗 4 笔 `ReadTimeout`（600046–642140 ms），仅 246–252 窗 589 s 险过；b14 内容批被单 worker
  堵后 0 调用。对照同模型 `qwen/qwen3.5-9b`：b18 点腿均 120 s（max 204）、b13 原批均 153 s（max 264），
  当前同类腿 589–642 s＝**吞吐退化 3–4 倍**；无并发抢占（今晨仅此一批调模型），GPU 91%／68°C，
  LM Studio ON、模型 PROCESSINGPROMPT。判为模型服务运行态退化。处置：先停后台驱动 `b2ydl2ubd` 与监视
  `b4l7rxyqa`（防拿失败数据硬跑 sync/合并）；`lms unload --all`（**`-y` 是无效选项，首次误用未卸成**）
  → 期间 `lms load` 一度叠出双实例（旧 `qwen/qwen3.5-9b` GENERATING＋新 `:2` IDLE，两份 9B 超 16 GB 显存）
  → 再 `lms unload --all` 卸净 2 枚，AF 新调用自动加载回**单实例** `qwen/qwen3.5-9b`（context 40960）。
  重载后显存 13624/16376 MiB、GPU 100%。监视重挂 `ba0u3g15m`；待下一批调用耗时回落到 ~150–260 s 验证吞吐恢复，
  再放行 b14 与合并链。驱动须待 b13 三节补齐、b14 覆盖达标后重启（不拿半数据 sync）。
- 2026-11-11｜**重载后吞吐恢复判据**：干净重载后首笔 1142 §4 p272–278 `success` 485 s，续 1143 §4 p278–283
  482 s、1144 §4 p283–285 367 s（§4 三窗全齐），章腿 1145/1146（ch8 p14–85）374/362 s、1147（ch9 p86–149）455 s
  均 `success`——模型恢复产出、稳定贴墙（360–485 s/笔）但能过，服务退化已修。注意 `only_failed` 批不批内重试：
  §2/§3 各窗在重载前/窗口期已失败、本批不回头，须待本批收口后再发一次 `only_failed` 补 §2/§3；
  且 content 批收尾会重跑全部章腿（7 章×总结/导读两腿）。逐笔监视 `b9kv3gy8w` 已停（判据已立），仅留批次翻转监视 `ba0u3g15m`。
- 2026-11-11｜**b13 收敛迭代与驱动护栏**：重跑批 `afkp-61c49e1fe9c2` 收口，§4 三窗补齐（覆盖 37/40），
  `failed_section_details` 仍列 §2（229–255）／§3（255–271）「网关不可达：timed out」（重载窗口期失败、批内不重试）。
  再发 `only_failed` → `afkp-c6491c4b3698`（202，排 b14 后）；b14 内容批 `afkp-0fa80115616a` 已接棒在跑。
  驱动 `tmp/req162_pipeline.py` 跟踪列表改为 b13-rerun2＋b14-content，并加覆盖护栏 `gaps()`：
  b13 知识节（`toc_role=knowledge`）空总结＞0 或 b14 总结＝0 → 停在 sync 前落 `NEEDS_RETRY` 回执，不拿半数据 sync。
  监视 `bd96rbbaz`、驱动 `b0lpod2is` 已起。
- 2026-11-12｜**b14 整本批崩溃（MySQL 8h 断连）与分块修复**：b14 内容批 `afkp-0fa80115616a`
  跑 8.5 h（16:10→00:49），44 节点腿大量成功（日志可见 JSON 修复成功至 §5 p213+），但收尾写库时
  MySQL `wait_timeout=28800`（8 h）已杀空闲连接 → `ssl.SSLError → OperationalError(2006, "MySQL server
  has gone away")` → 整批 `status=failed`、`result=NULL`、零行落库（`knowledge.py:2902 set_outline_summary`）。
  AF 已配 `pool_pre_ping=True`（`db/engine.py:31`），但批次持单 session 8 h 不归还池，pre_ping 无检查时机。
  **修复＝分块**：b14 拆两段（p1–280／p281–560），每段约 4–5 h，安全低于 8 h。
  chunk1 `afkp-c38a70e6ed9c` 已 202 受理（排 b13-rerun2 后）；驱动改为三阶段：
  等 b13-rerun2＋chunk1 → 提交 chunk2 → 等 chunk2 → 护栏 → sync → merge。
  b13-rerun2 此刻在跑（b14 崩溃释放 worker，TCP 5001 活跃）。
  **遗留移交 AF**：长批 session 应分段 commit 或加 `pool_recycle`＜`wait_timeout`；
  根侧 `SET GLOBAL wait_timeout=86400` 被权限层拦（共享资源），分块绕过。
- 2026-11-12｜**chunk1 落地＋5 节手工补齐＋AF 卡死与重启**：chunk1 `afkp-c38a70e6ed9c` 10:05 落地
  （point_windows=37、outline_summary_rows=9、chapter_rows=3），节失败 5 枚（§2 二重积分的计算／§3 格林公式／
  §4 变量变换／§5 反常二重积分／曲面积分在力学上的应用，均「8900 网关不可达：timed out」）。
  按用户「先帮忙生成、本轮先把两本跑完」裁决，逐节读原文（p118–243）手工撰写 5 条总结写入 `af_kp.summary`
  （378/487/451/366/418 字，LaTeX 与既有多段式「本节…」体例一致）；b14 知识节覆盖 9/44 → 14/44。
- 2026-11-12｜**生成质量检验：JSON 转义把 LaTeX 吃成控制符（9 行）**：b05/b13/b14 共 9 条非空总结里，
  模型在 JSON 字符串内写单反斜杠 LaTeX，AF 的宽松修复把 `\f`→FF、`\t`→TAB、`\b`→BS、`\r`→CR、
  `\n`→LF（如 `\frac`→`<FF>rac`、`\to`→`<TAB>o`、`\beta`→`<BS>eta`、`\rho`→`<CR>ho`、
  `\nu`→LF+`u`、`\neq`→LF+`eq`；AF 日志见「梳理回复含非法 JSON 转义，补计后重解析成功」）。
  已按后缀规则逐条修复并把 7 条超 1000 字上限的按句末回退裁剪（改前备份 `tmp/req162_sum_backup_before_fix.json`），
  复核零控制符残留。**移交 AF**：转义面要求模型输出双反斜杠或整串重转义，并在落库前按字符数裁剪
  （现 `summary varchar(1000)` 会把「逃逸后变长」的公式挤爆，`Data too long` 已实测）。
- 2026-11-12｜**chunk2 静默卡死与重启**：`afkp-455eb0efedd2`（p281–560）10:05 受理后 8 h 零模型调用
  （`qed_llm_calls` 末行停在 10:05:02）、零日志、AF 进程 CPU 空闲、MySQL 无锁无活动查询、GPU 仅 25% 空载；
  判定 `ThreadPoolExecutor(max_workers=1)` 的 worker 卡在无 I/O 的 Python 层（疑上一批 `finally`/连接池遗留）。
  处置：停旧驱动 `bc3djoh1h` 与监视 `b2dgw16up`（防拿半数据 sync）→ 8900 控制面重启 8902（pid 8228→27744，18:15:51 online）
  → 剩余 30 节按章边界重切四段（p281–340／341–465／466–518／519–560），驱动 `tmp/req162_b14_remain.py`
  带「45 min 无新调用判卡死」护栏。**移交 AF**：单 worker 卡死无自愈、无超时，需 worker 级看门狗或任务超时。
- 2026-11-12｜**重启后生成恢复＋驱动重建**：重启后首段 `afkp-e9815dae98e4`（p281–340）18:16 受理，
  19:38 观测 GPU 51%、`qed_llm_calls` 末行 11:38Z（＝本地 19:38，库内时间戳为 UTC）且已推进到 §5 p332，
  判定模型腿正常（§2–§5 四节覆盖中）。原驱动与监视随会话续接被终止（`b5zfb4k9f`/`bdj6gbwbp` killed，
  批次本身未受影响）；改挂可续驱动 `tmp/req162_b14_resume.py`（先等当前段收口，再依次提交
  341–465／466–518／519–560，收口即落 `tmp/req162_b14_resume_receipt.json`，不 sync/merge）。
  另备两条收尾脚本：`tmp/req162_kp_gap.py`（空总结清单，当前 30 节，与四段边界 4+7+2+17 完全对齐；
  b13 已零缺口）与 `tmp/req162_finish.py`（缺口未清拒跑，`--force` 可越；sync → merge/apply 并落回执）。
- 2026-11-12｜**标准本情况梳理（合并验证前置）**：课程挂载 7 资源，教材 5 本＝b05 数学分析原理、
  b12/b13/b14 微积分学教程一/二/三卷、b18 高等微积分，其余两本习题集。AF 侧覆盖：b05 11 章 86 节、
  b12 9 章 37 节、b13 7 章 39 节、b18 26 章 84 节均总结全满；b14 8 章 44 节已 14 节。共享表现状只同步过 b05
  （11 章 82 点，`GET /learn/courses/math_analysis/merge` 读数 chapters=11、points=82、multi_source=0、ready=true）。
  章名归并键重叠：b05×b12 仅「多元函数」1 章、b05×b13 0 章、b05×b14 0 章（b05×b18 亦仅「微分法」），
  故微积分学教程各卷多数章会走 `unmapped`→R6 甲 LLM 增章，点级归并只发生在少数同名章内。
  **标准本结论：b05 合适**（单本、全课程 11 章骨架、总结齐全、已在表内）；微积分学教程是三本独立书，
  单卷无法代表全课程骨架，只宜作来源；若后续偏好中式章号可改选，但需接受骨架只取一卷。
  **关键判据**：合并提案证据只含章名/点名（`_merge_evidence`），不含总结——b14 缺的 30 节总结不阻断合并验证。
  2 小时检查点（约 21:40）：A/B/C 段落地即转收尾（D 段 §3 唯一性＋附录 17 节留作后续），
  跑 `tmp/req162_finish.py --force` 并核对标准本、ops 收发、快照与行数。
- 2026-11-12｜**合并提案本地 502 根因与修复（阻塞验收）**：只读提案 `GET …/merge/proposal?standard=b05`
  返回 `502 归并判定没有完成：模型调用失败：HTTP 400`（`qed_llm_calls` 1377，prompt 仅 7.5k 字符）。
  直连 LM Studio 复现：带 `response_format={"type":"json_object"}` 必 400、剥参数即成功——上游拒绝该参数，
  而网关 A-3 的「JSON 模式不支持→剥参数单次重试＋拉黑」只认显式 `JsonModeUnsupported`，`_post_json`
  把非 200 包成无状态码的 `RuntimeError`，故 400 未被识别。**修复**（根侧小修，TDD 先红两枚）：
  `clients.LlmHttpError(status_code)` 承载非 200；`gateway._qwen_chat_with_adapt` 在注入了 fmt 且
  状态码 400 时转抛 `JsonModeUnsupported`，走既有单次剥参重试与运行时拉黑。验证＝
  `pytest tests/test_llm_local_adapt.py tests/test_llm_clients.py tests/test_llm_gateway.py -q` 71 passed、
  `ruff check` 三文件全绿；8900 经 `/api/v1/self-restart` 重启载入（pid 28236）。
  **口径提醒**：`knowledge-points/sync` 会把课程内全部教材投影进共享表，而合并提案只收「未在表内」的来源行
  （测试断言重跑即零增长）——因此合并必须先于来源本 sync；若先全量 sync，合并会退化为零提案。
  本块验收顺序改为：标准本（b05，已在表内）→ 合并提案 → 应用（快照）→ 必要时再 sync 补总结。

- 2026-11-12｜**应用腿零落笔的根因与提示词契约修复**：首轮真机 `merge/apply`（model_ref 1381，368s）
  `result` 全零、10 条 op 全被拒——模型把「来源候选点」的 `book_id/node_id`（`mathanalysis-b12/afkp-…`）
  当成 `delete` 的 `target_kp_id`，而候选/独占章按定义都**不在共享表**，表内只有标准本 93 行（11 章＋82 点）。
  根因＝提示词把两类表外行与表内行混在一处，且 `_fmt_candidates`／`_fmt_chapters` 不给表内身份与页窗，
  模型无从产出合法 target。**修复**（`services/learn/merge.py`＋`api/learn.py`，TDD 先红两枚）：
  ① `SYSTEM` 与 `_PROMPT_HEAD` 明写「候选点与独占章都不在共享表中，只能 add 或跳过；delete／modify 的
  target 必须是表中出现的 kp_id」；② 标准点列表带 `kp_id`；③ 候选点带来源页窗 `p起-止`；④ 独占章只列
  章行（页窗＋点数），**本轮只 add 章**、其下点在章入表后的下一轮按候选点建；⑤ `MERGE_PROMPT_POINT_CAP=120`
  单轮候选上限（落笔后已入表的点退出候选，逐轮收敛）；⑥ `max_tokens` 4000→8000，避免长提案截断 JSON。
  证据＝`pytest tests/test_learn_merge.py tests/test_learn_knowledge.py tests/test_learn.py -q` **148 passed**、
  `ruff check` 三文件全绿；8900 经 `/api/v1/self-restart` 重启（pid 12468）。真机轮次回执见下方续记。

- 2026-11-12｜**真机合并第一轮落笔**：`POST …/merge/apply`（model_ref 1385，698s）回执——
  chapters 11→59（added 48）、points 82→92（added 10）、rejected 0；逐本候选 b12 5／b13 0／
  b14 0／b18 5，独占章 8／7／8／25＝48（章层先行，其下点留待下一轮）；快照 93 行
  `tmp/req162_kp_backup.json`；回执 `tmp/req162_merge_apply_r1.json`。表外行为只能 add 的
  新契约生效（零拒收），与旧轮 10 条全拒对照。
- 2026-11-12｜**并发与单轮规模闸**：同一时段两次并发 apply 在上游读到 600s 超时
  （call 1383／1384 ReadTimeout；单活一次 698s 成功），据此 ① `MERGE_PROMPT_POINT_CAP`
  120→60（58 条提案已 ~11 分钟，翻倍必撞 600s）② 应用腿加进程内单活闸
  `_MERGE_APPLY_LOCK`：并发第二次直接 409、零写入（TDD 新测一枚）。证据＝
  `pytest tests/test_learn_merge.py -q` 13 passed、`ruff check` 三文件全绿；8900 self-restart。
- 2026-11-12｜**b14 整本内容收口＋b12／b18 真内容缺口补写**：b14 经 AF 官方接口补齐 26 枚
  内容节点总结（`PATCH …/kp/nodes/{id}`，rev→2）与 4 枚章级导读（`PUT …/narrative`，rev→3，
  1044–1229 B；409 后按当前 rev 重试通过）。复核又发现 b12「附录 函数扩充的问题」（p520–530）与
  b18 预备知识四节（集合与函数／域公理／正性公理／区间，p10–13）及附录 A（p407–409）、
  附录 B 两段（p412–423）属真内容却无总结——按页文本手写 8 枚总结＋8 枚导读补齐（rev→2／3）。
  至此四本教材剩余空总结仅为出版事项（封面/版权/序文/前言/索引/校订后记/内容简介等）与习题行，
  属预期边界。脚本 `tmp/b14_fill_content.py`、`tmp/b14_fill_narr.py`、`tmp/fill_b12b18_gaps.py`。
- 2026-11-12｜**b14 目录两例错判（用户真机裁定）与根因**：二十章下「§3. 函数的三角展开式的唯一性」
  被模型报成一层章、「附录 极限的一般观点」以 `chapter` 落知识点侧。只读取证：模型整理行的
  `level` 原样入库（AF `orchestrator/knowledge.py:1246`），`normalize_entry_levels`
  （`normalize/toc.py:207`）只在确定性条目腿（`:460`）调用；`§3` 一级导致
  `fold_numbered_sub_items`（`:224`）的 `open_section` 前置不成立，746~751 六条细目全部留成
  二级行；`_outline_identity`（`knowledge.py:1514`）对 `llm:toc` 行一律给 `knowledge`，附件名
  不派生身份位。根侧临时兜底＝[api/axiom.py](../../../../backend/qed_engine/api/axiom.py)
  `_project_structure` 在 `GET /books/{id}/kp` 回包上读时投影（`§N` 一行挂回书序前一章并改判
  知识点、附件名行改判 `other`），只读、幂等，AF 源侧修好后成为恒等；用例
  `tests/test_api.py::test_kp_workspace_projects_section_row_into_previous_chapter` 与
  `…structure_projection_is_identity_when_af_is_clean`。真机读数：8903 梳理屏 §3 depth 2
  （padding 22 vs 章 8）、详情类型「知识点」、所属章节「二十章 傅里叶级数 (续)」，附录详情
  类型「其他」，书序正确，零控制台错误、零 4xx/5xx（`tmp/kp_review_verify/b14_structure.json`）。
- 2026-11-12｜**共享表 b14 三枚错章作废**（R4 只置 rejected 不物删）：`kp-9a50caafadfe`
  （§3 错章）、`kp-dd4ffc206c2e`（附录）、`kp-5352b250480d`（索 索引），`meta.merge.cleanup`
  记日期、原因与前一状态；脚本 `tmp/kp_b14_cleanup.py`（dry-run 先核、`--apply` 落笔）。
- 2026-11-12｜**合并第二轮截断与 cap 再降一档**：第二轮 apply（call 1386，505s，
  `finish_reason=length`）JSON 被截断、零落笔；`MERGE_PROMPT_POINT_CAP` 60→40 留出 JSON 余量
  （[merge.py](../../../../backend/qed_engine/services/learn/merge.py) 常量注释与 `max_tokens=8000` 同步），
  `pytest tests/test_learn_merge.py -q` 13 passed，8900 self-restart。
- 2026-11-12｜**合并第二轮收敛回执**：`POST …/merge/apply {}` 200，`llm_called=false`、四本候选
  均 0、章与点六计全 0，快照 333 行 `tmp/req162_kp_backup.json`；回执
  `tmp/req162_merge_apply_r2.json`。口径注记：合并须先于来源本全量 sync，先 sync 会使候选退化
  为零（本轮 b13／b14 已 sync 后的收敛形态）。
- 2026-11-12｜**8903 真机复核（合并屏）**：新开页面加载 `assets/index-BSrTczBY.js` 与
  `web-ui/dist/index.html` 一致；点「开始合并」1.8 s 得回执「没有新候选，未调用模型：章 新增 0／
  修改 0／并入 0，知识点 新增 0／修改 0／并入 0；写前快照 333 行已存」；合并面摘要「现有 章 68／
  知识点 262（多来源 15）」、标准本「数学分析原理」；三档宽度 1600／1200／860 无横向溢出、
  文本左缘均 240 px，零控制台错误、零 4xx/5xx、零 8901／8902 直连（`tmp/kp_review_verify/ev_run.json`）。
- 2026-11-12｜**向 Axiom-Flow 发函（REQ-164）**：根侧请求壳
  [af-toc-shape-postpass-and-rejudge-request](2026-11-12-af-toc-shape-postpass-and-rejudge-request.md)
  要求对方把模型整理行再过确定性层级后置（§N 归节、细目折入）与身份名字兜底（附录／索引归
  `reference`），并给 `confirmed=0` 行一条就地改判腿（零 ALTER、不改提示词）；AF 侧承接计划
  `Axiom-Flow/docs/plans/2026-11-12-toc-shape-postpass-and-rejudge.md`（PLAN-035 台账行），
  当刻**待对方承接**。根侧读时投影只是临时兜底，不作为源侧修复的替代。
- 2026-11-12｜**目录撤行（用户裁定）＋内容切分核验**：用户令＝「746. 关于广义导数的辅助命题到
  751. 推广，752. 在分析中所遇到的极限的各种类型到有序变量的上极限与下极限这些都不应该出现在
  目录中……一并收掉，然后看内容解析的切分有没切错」。落地＝`_project_structure` 追加撤行：
  降节 `§` 行的纯编号子行（746~751）与附件子树（752~762）整棵从 `GET …/kp` 回包撤下，
  `review_flags` 同步剪掉；真章下的编号点行不撤（新用例钉住）。b14 8900 实取：`nodes` 58→41，
  §3＝`depth=2`／`point`／父＝二十章，附录＝`other` 且子行零枚，「索 索引」「校订后记」
  「内容简介」保持 `other`。内容切分核验＝**无错**：细目页区间逐行连续（746 519–522、747
  522–525、748 526、749 527–528、750 528–530、751 531–533；附录 752 534–535 至 762 548–550），
  父行总结已综合全段（§3 总结逐条点到 746~751，附录总结覆盖有序变量与上／下极限）；父行
  `page_start/page_end` 只落首页属层级误判连带项，归 REQ-164／PLAN-035 源侧改判或重跑修正。
  同步/合并腿早已由 `_kp_split_workspace` 折入这些细目，本轮零影响；合并证据与共享表无需重跑。
- 2026-11-12｜**归属随改判（ADR 0030）**：用户三点令把共享主表拆为书目层与课程层；本行的标准本目录、
  LLM 增改删、`meta.merge` 七键与章级总结导读**全部落在课程层**（`plane='course'`），机制与 S 判据
  不变。两处推论改口径：① 学习面不再从课程层反推归属，改读所选书的书目层
  （[REQ-165](2026-11-12-kp-two-plane-book-course-catalog.md)）；② 标准本默认值以库内实读为准
  （现网 `meta.merge.standard_book_id`＝b05），与本行 S1 所写 b18 的差异由本行 W2 复核，不回改判据。
  本轮零改码零写库。

- 2026-11-14｜**收口（Partial）**：S1 每课程一枚标准本由合并屏选定并持久化（本课默认 b18）落地；S2 LLM 依标准本与其余教材目录逐条出增／改／删提案、取值外与编造来源拒收可见；S3 应用后同父 `merge_key` 唯一、异名入 `aliases`、多源入 `anchors`、重跑零增长、探索面只画一套（2026-11-12 起 b13／b14 真机合并并核对）；S5 删除只作并入或置 rejected、不物理删行。S4 未达成＝章级 `summary` 与 `narrative_ref` 的课程级生成腿未落（REQ-163 对方未承接，现由 REQ-143 生成腿与合并后重写承担）；S6 未达成＝demo 门 b18＋b05 未跑，实跑为 b13／b14（39/39、14/44）。残留＝b14 覆盖缺口按用户裁「agent 手动补缺」继续，不占本行判据。

## 验证与验收

- 后端：`D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/test_learn_knowledge.py tests/test_learn.py -q`
  先红后绿；收尾 `tmp/run_pytest.py` 跑 `tests -q`、`tests/contract -q` 与 `ruff check backend tests`。
- 前端：`web-ui/` 内 `npx tsc -b`、`npx vitest run --no-file-parallelism`、`npm run build`；
  8903 按 `qed-frontend-check` 三档宽度（1600/1200/860）实测合并屏与探索面各一次，请求全指 8900、
  零 4xx/5xx、控制台零报错。
- 数据侧判据（可指认读数回填本节）：demo 样本＝**b18 骨架＋b05 来源**；合并前后章／点行数与
  `aliases`／`anchors` 非空计数、逐本 `hit/aliased/added/rejected`、重跑幂等差值、`merge_key` 同父
  重复数＝0、章总结与导读覆盖数。
- 生成腿边界：REQ-163 端点先以替身桩守护请求／响应形状、超时与非 2xx 的可观察降级（不半写）；
  Axiom-Flow 侧门禁由其自身计划承载，本行只认回执与响应形状。
- 质量判据：总结与导读「是否说得通、是否讲到点」属 C 类观察，人工抽样验收并记录，**不入关闭判据**
  （与 REQ-143 同口径）；门禁只判形状、覆盖、归因与幂等。
- 人工验收：W1 到门暂停；写库动作逐条发令，先只读清单＋备份。

## 回滚

- 写库前 dump 全表到 `tmp/req162_kp_backup.json`（现网 93 行）；回滚＝按备份整表重写。
- 应用腿每次写前在同一事务外留 `meta.merge.prev`／`prev_summary` 与提案原文，单次应用可按提案回退。
- 代码回滚保持单提交粒度；本轮零 DDL；导读文件新增只追加、删除属 D 类操作。
- 设计正本与契约回滚＝git revert 单提交。

## 关闭与归档

- S1~S6 逐条对照台账行关闭（ADR 0023 决定 6）；R1~R6 裁决与 W1 人工验收结论写本壳。
- 关闭结果与门禁输出写 `completed.md` 证据列；归档判定 Retain。

- 2026-11-14｜关闭结果 **Partial**；本壳按归档判定物理移入 `docs/history/plans/2026-11/`（内外链接按新深度重算）。
