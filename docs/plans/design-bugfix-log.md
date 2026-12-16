# 设计类小修与 bug 修复台账（design-bugfix-log）

状态：Current（长期滚动台账）
最后更新：2026-12-13
关联任务：REQ-069（见 [todo.md](../trackers/todo.md)）

> **定位声明**：本文档是**长期滚动台账**，不是一次性计划——**不随任务完成归档**
> （plans/ 归档规则的例外，本声明即依据，豁免清单见
> `tests/contract/test_plan_governance.py::STANDING_DOCS`）。承载 `design/` 文档的小修改
> 与 bug（行为与设计不符、错漏修正）：登记 → 修复 → 同步设计文档 → 关闭（ADR 0012）。
> 大修改不走本表，按根 `AGENTS.md`「变更分级与边界」建 todo + plans/ 计划。

## 记录格式

每条记录一个条目（`### BUGFIX-NNN：<一句话标题>`），字段：

| 字段 | 说明 |
| --- | --- |
| 发现日期 | 首次发现的日期（相对日期一律转绝对日期） |
| 设计文档 | 受影响的 `design/`（或 architecture/）文档路径 |
| 问题与根因 | 现象、与设计/预期的偏差、根因定位（文件：行号） |
| 修复与验证 | 修复方式、门禁证据（测试数字/构建结果） |
| 状态 | 待修复 / 已修复（附完成日期） |

条目关闭时同步检查对应设计文档是否需要补充措辞；设计文档本体随后更新，不在本表复制
设计正文。

## 台账

> **分段归档（2026-12-09 用户裁决）**：BUGFIX-001～038（发现日期 2026-09-09～2026-10-25，均已修复且设计同步）已逐字移入 [承接分册](../history/plans/2026-10/design-bugfix-log-2026-09-10.md)；全仓按 id 引用不受影响，新条目仍追加在本节末尾。

### BUGFIX-039：downloads-ui §3.1 只定字段口径、未定领域级字段的读面来源，致「编辑领域知识」保存把库内 `scope` 正文覆写成空串（缺陷行 DEFECT-024）

- **发现日期**：2026-10-25（REQ-103 S5 取证轮的浏览器实测中定位；缺陷已在 ARCH-024 壳线 3 登记为 DEFECT-024，本条只承接设计文档侧的缺漏）
- **设计文档**：`docs/design/frontend/downloads-ui.md` §3.1 领域维护表单、§6 状态与降级矩阵
- **问题与根因**：§3.1 把五字段的标签、顺序、默认值与非必填口径写死，却没有一处规定**编辑/确认表单的初值从哪个端点取**。实现按「左树数据源即唯一源」把领域对象取自 `GET /courses`，而 8901 的 `/courses` 领域层**结构性不返回 `scope`**，弹窗 `scope` 初值因此落空串 → 提交体带 `scope: ''` → 8900 `backend/qed_engine/clients/tracker_client.py:310-324`「非 None 才入 body」对空串照放行 → 对方 `knowledge_repository.py:300` 以 `if scope is not None` 判定「用户改了」并写入 ⇒ 用户正文被覆写。取证＝只读探针 `tmp/d024_sync_check.py`：`qed_test.qed_domain` 中 `math-advanced` 的 `scope_len=185`（**库数据完好**），`GET /domains`（经 8900 与直连 8901）均带 `scope` 185，`GET /courses`（两处）均**无 `scope` 键**——属**读面不全**，不是数据丢失，同时否证了「反复刷新 `/courses` 即可同步」的直觉。次生缺漏＝两条腿形状漂移：8900 离线降级读共享表的 `shared_tables.list_domains_with_courses`（`backend/qed_engine/shared_tables.py:228-264`）**带 `scope`** 且注释自称与 8901 `/courses` 一致 ⇒ 8901 在线时弹窗空、离线降级时弹窗有值，缺陷表现随服务状态翻转，更难从界面反推。
- **修复与验证**：口径补进 §3.1 两条要点（**领域级字段的读面**＝`scope` 由 `GET /domains` 同步补齐、只填缺键行、已有值不覆盖、对方补齐 `/courses` 时补齐腿自动让位；**取不到不等于空值**＝`undefined` 不进提交体、空串照常发送），§6 补一行降级矩阵（`GET /domains` 失败＝初值留空且不发该键，不新增错误横幅）。代码侧同步落地四枚源文件：`web-ui/src/api/tracker.ts`（新增 `listDomains`）、`web-ui/src/stores/downloads.ts`（store 状态 `domainFields` ＋纯函数 `withDomainScopeFields`／`mergeDomainScopeFields`，`fetchAll` 增同步腿，5s 轮询只换树不清补齐值）、`DownloadsTree.tsx` 与 `DomainConfirmModal.tsx`（初值取 `domain.scope`、提交体按 `undefined` 省略 `scope` 键）。因库数据完好、`/domains` 已返回全字段，**修复收在根侧前端，不向 QED-Tracker 发函**；原倾向的乙案（请对方补 `/courses` 载荷）当日曾降级为可选上游改进，**同日用户复裁「乙案要做」⇒ 已于 2026-10-25 发函 QED-Tracker**（函落其 todo `QED-083` 行＋其 `docs/plans/2026-09-24-v1-task-chain.md`「承载根仓库 DEFECT-024」节，根侧只代登其文档面、零改其码，代登后其 `tests/test_documentation.py` 9 passed；取证补强＝`_domain_view` 的复用面含 `GET /domains/{domain_id}` 的数据库回退分支，同一端点两分支一有一无，故按「一处补齐覆盖三枚读面」表述；去处登记见 [cross-project-contracts.md §4](../design/cross-project-contracts.md)，登记全貌见 [普通任务轮壳 W31](2026-09-29-ordinary-tasks-round.md)）。验证＝新增 8 例定向用例（41 passed）＋变异验证两条守护各自判红后精确回退＋前端三门禁（`tsc -b` exit 0、vitest 串行 67 files／855 tests passed、`vite build` exit 0）＋真机浏览器取证（8903 服务 `assets/index-W77EQg5i.js`、请求主机仅 8903＋8900、`GET /api/v1/domains` 200、控制台零消息、无弹窗报错、「编辑领域知识」的「学科知识」回填 185 字正文——**初值非空已由真机证实**；写侧另于 2026-10-25 用户发令后真机保存一次并通过（提交体含 `scope` 全文 837 B、保存前后九字段指纹逐字段相同），见[普通任务轮壳](2026-09-29-ordinary-tasks-round.md)同批过程证据条；防御腿（`undefined` 不进提交体）由单测与变异验证覆盖，真机未走到该分支）。
- **状态**：已修复（2026-10-25）

### BUGFIX-040：知识点梳理屏三栏按视口高定高，底边溢出约 116px、详情页脚落到折叠线外

- **发现日期**：2026-11-06（用户令复核整页布局与设计）
- **设计文档**：`../design/frontend/kp-review-ui.md`（新增 §8「整页骨架与版式」）
- **问题与根因**：`web-ui/src/pages/KpReview.tsx:87` 的 `PANE_HEIGHT = 'calc(100dvh - 56px)'`
  沿用 `LearnWorkbench` 的「仅全局 56px 顶栏」假设；本页全局顶栏之下还有自有头部（标题行／
  选书行／操作行，实测 116px），三栏卡直接按视口高定高 → 三栏底边落到视口外约 116px，
  详情栏页脚（上一个／下一个）被折到折叠线以下，页面与栏内出现双层滚动。
- **修复与验证**：页根改 flex 纵向列并定高 `calc(100dvh - 56px)`（`border-box`），Splitter 以
  `flex: 1 1 0% / min-height: 0 / height: auto` 弹性吃满头部之后的高度，面板卡片高 100%
  （`PANE_HEIGHT` 改 `'100%'`）；版式口径写入设计文档 §8。验证＝`tsc -b` 零错、定向
  vitest 168 passed、`npm run build` 成功（`index-C8-uMPmW.js`）；8903 真机以 1600／1200／860
  三档实测：面板宽 340／420／360、296／366／314、193／238／204，三档下列卡底边均止于内容区
  底边、详情页脚在视口内、页面级零滚动；三态色仍金 `rgb(250, 173, 20)`＋1px 边框、禁词零命中、
  请求全指 8900、控制台零消息。0×0 隐藏视口未出截图，版式以 DOM 读数取证。
- **状态**：已修复（2026-11-06）

### BUGFIX-041：知识点梳理屏「上一个／下一个」只换详情栏，目录选中线与正文页区间不动

- **发现日期**：2026-11-06（用户令复核三栏联动）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表
- **问题与根因**：`web-ui/src/stores/kpReview.ts` 的 `stepDetail` 只改 `detail`（右栏），
  未走三栏共用游标 `selectNode`；目录点击能三栏同动、「上一个／下一个」只动右栏，同一枚
  游标出现两条动作源。根因＝§7 操作表当时只写「按同级行页序」判定首末条，未规定按钮动作
  必须落在与目录点击相同的游标上。
- **修复与验证**：`stepDetail` 按 `detail.siblings` 的 `nodeId` 反查 `draft` 行键后调
  `selectNode(target.key)`（与目录点击同源），按钮位置不变、仍留详情页脚（2026-11-06 用户
  裁决）；§7 补该行口径、§10 补守护描述。先红 4 例后绿：`src/stores/kpReview.test.ts`
  加 `selectedKey`／`range`／正文读腿断言，`src/pages/KpReview.test.tsx` 加正文标题与目录
  选中线同步断言；定向 168 passed，全量串行 70 files／1101 passed，`tsc -b` 与 `tsc --noEmit`
  零错，`npm run build` 成功（`index-vm5TtxYX.js`），根侧 pytest 929 passed／contract 94 passed、
  ruff check 全绿。真机（8903 `?v=navfix#/admin/kp-review`）章级与点级两种页序实测：点「下一个」
  后详情名、正文标题、目录选中行同点移动，点「上一个」原路返回，两钮在有效页序内均可按；
  请求全指 8900、全 200，控制台零消息。
- **状态**：已修复（2026-11-06）

### BUGFIX-042：目录生成后左栏仍常驻「解析目录」，与第三行「重新解析目录」构成同一件事的双入口

- **发现日期**：2026-11-06（用户令：解析目录完成后不应再显示「解析目录」）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表
- **问题与根因**：W17 把整本「解析目录」挪到左栏目录下方并写成「常驻」，目录生成后这枚与
  第三行的「重新解析目录」同时在场、都能触发 `stage='outline'`；两枚钮的可用条件又互不相关
  （前者只认选书、后者另认目录非空），用户无从判断该按哪枚。根因＝§7 只写了位置（左栏），
  没写生命周期（何时出现、何时撤下）。
- **修复与验证**：左栏「解析目录」改为**只在目录零行时**渲染（`outlineEmpty` 为真），目录
  生成后该钮撤下，重跑只走第三行「重新解析目录」；后者本就按目录非空点亮，故「点击解析目录
  前置灰、生成目录后亮起」自动成立，无需新增状态。§7 两行同批改口径。验证＝页面用例改写两例
  （零行→点「解析目录」→批次收口且工作区回读拿到行→左栏钮消失、第三行钮点亮；目录非空→
  左栏钮缺席、第三行钮亮），变异验证（把渲染条件改为恒真后该例判红）后定向 70 passed；
  `tsc -b` 与 `tsc --noEmit` 零错、`npm run build` 成功（`index-BCrtFMcp.js`）；真机 8903
  以 b05（目录 118 行）实测：左栏无「解析目录」、第三行「重新解析目录」`data-lit=true` 且可按，
  控制台零消息、请求全指 8900 且全 200。目录零行的真机态当前无可用教材（仅 b05／b07 解析完成、
  均已有目录），该分支以用例取证。
- **状态**：已修复（2026-11-06）

### BUGFIX-043：习题／其他行的详情页脚两钮被禁用，前言等非知识点部分无法按书序翻页

- **发现日期**：2026-11-06（用户令：前言等部分应可按上一页／下一页，虽不参与梳理但可按书序过）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表、§10 守护清单
- **问题与根因**：`KpReview.tsx` 的详情页脚按 `!summaryEditable || saving` 置灰，把
  「不可梳理」误当成「不可翻页」——`stepDetail`／`selectNode` 本身对四类行同源可用，被一条
  UI 判据挡住。§7 当时只写「走同级行页序（章只与章、点只与同父点互跳）」，未说明
  习题／其他行在游标序列里的位置。
- **修复与验证**：页脚两钮改为只认 `saving`；习题／其他行仍不出总结框、导读、重生成与确认位
  （`summaryEditable` 只守梳理面）。§7 补「四类行都在游标序列里」、§10 补守护描述。用例改写
  一例：习题行点「上一个」落到同父上一节、其他行（参考书目）点「上一个」落到同级页序前一
  行（第1章），两处均断言梳理面缺席且 `writeCalls()` 为空；变异验证（还原旧置灰判据后该例判红）
  ；定向 70 passed，全量串行 70 files／1101 passed，`tsc -b` 零错，`npm run build` 成功
  （`index-DVqFY9zD.js`），根侧 pytest 929 passed／contract 94 passed、ruff 全绿。真机（8903
  `?v=kpnav043#/admin/kp-review`，实跑 `index-DVqFY9zD.js`）b05 实测：前言两钮可点、点
  「下一个」到重要符号表；习题（p311）点「上一个」到第 11 章；两处梳理面均不出现、零报错；
  请求全指 8900 且全 200、零写方法，控制台零消息。
- **状态**：已修复（2026-11-06）

### BUGFIX-044：书尾附件页被排到第 1 章之前（上游尾巴判据把目录自带的「参考书目／习题」条目算进正文末页），左栏又按库序展示

- **发现日期**：2026-11-06（用户令：修正第 1 章之前有两个「习题」，AF 侧授权优化，本次数据按书页顺序展示全文）
- **设计文档**：`../design/frontend/kp-review-ui.md` §8 目录行序、§10 守护清单；上游判据 `Axiom-Flow/docs/design/knowledge-analysis.md` `KA-39`（边界格补句）
- **问题与根因**：两层。
  ① 上游（AF）＝`build_outline` 以 `tail_from = max(knowledge_pages)` 把附件页分为正文前／后两组，
  而 `knowledge_pages` 取自**全部** `readings` 的页号——目录页里自带的「参考书目／习题」条目同样成行
  且指向书尾页，`max` 遂取到 313（参考书目）而不是正文末页 305，`page_no <= tail_from` 把书尾三枚
  附件行整批判成「正文前」，`order_hint` 1–5 依次给了前言／符号表／习题／习题／参考书目。b05 真机读数：
  `order_hint` 3–5 的页是 311／312／313，而第 1 章是 9。
  ② 根侧展示＝左栏直接按 `draft` 顺序渲染，即库序 `order_hint`，把「读到的行序」当成「书的顺序」；
  同一份数据在详情页脚的「上一个／下一个」走的是页序（`siblingRowsOf`），两个面互相打架。
- **修复与验证**：上游 `knowledge_pages` 只按 `role == TOC_ROLE_KNOWLEDGE` 的行定尾巴（b05 尾巴回落到
  305：前言／符号表留前，第 11 章习题页与参考书目归后），`KA-39` 边界格补「定尾巴只认 `toc_role=knowledge`」；
  AF 守护 `TestFrontMatterRows::test_a_toc_reference_entry_does_not_pull_back_matter_to_the_front` 先红后绿。
  根侧新增 `pageOrderedTree`（同父内按起点页升序、同页退回库序、无起点页排最后），左栏展示态用它，
  编辑态仍走库序（上移／下移换的是 `order_hint`，屏上不跟库序就看不出变化）；页面用例新增一例：
  习题行库序在前、页序在后时左栏按页序展示，切到编辑态回到库序；变异验证（左栏改回恒 `draft`）该例判红。
  门禁＝全量串行 vitest 70 files／1102 passed，`tsc -b` 零错，`npm run build` 成功（`index-CSWHpTNb.js`）；
  根侧 `pytest tests -q` 929 passed、`pytest tests/contract -q` 94 passed、`ruff` 全绿；AF `pytest tests -q`
  1317 passed／18 skipped、`ruff check src tests` 全绿（首轮 AF 契约红一处＝设计正文混入日期，已按体裁去除）。
  真机（8903 `?v=kporder044#/admin/kp-review`，实跑 `index-CSWHpTNb.js`）b05 实测：左栏顶序＝前言、重要符号表、
  第 1 章…第 11 章、习题、习题、参考书目…，118 行在每一父级下页号零倒挂；点「习题」详情出「习题」且
  页脚两钮可点、梳理面不出现；应用请求全指 8900 且全 200、控制台零消息（唯一 404 为本次取值探针的相对路径，
  非应用请求）。
- **状态**：已修复（2026-11-06）

### BUGFIX-045：解析管理顶栏无「完成页数/总页数」与三色进度；partial/interrupted 终态不收口

- **发现日期**：2026-11-07（用户令：解析管理加入「完成页数/总页数＋绿/黄/灰进度条」；同批质疑「解析得差不多却看不到结果」）
- **设计文档**：`../design/frontend/parsing-ui.md` §5／§6／§8／§12
- **问题与根因**：两层。
  ① 顶栏进度只在 `activeJob ∈ queued/running` 时渲染蓝色 `Progress`，任务一到终态（含 `partial`）
  即整条消失；`openWorkbench` 又只回填在飞任务，重开后终态读数无处可见
  （`web-ui/src/components/parsing/ParseToolbar.tsx`、`web-ui/src/stores/parsing.ts`）。
  ② `pollJob` 终态只认 `completed/failed`，AF 的 `partial/interrupted`（ADR 0007 决定 1）被当作未结束，
  每 2s 无限轮询；`ParseJob.status` 联合类型缺这两值，`pages` 亦未接受 AF 全本回包的 `null`。
- **修复与验证**：store 增 `lastFullJob`（最近一次全本任务，终态也回填；`openWorkbench` 一次
  `GET /parse-jobs?book_id=` 同时回填在飞任务与全本读数），终态判定收为四值；顶栏以 140px 三色条
  （绿 `#52c41a` 已解析／黄 `#faad14` 失败／灰 `#f0f0f0` 未完成）＋「已完成 X / 总 Y 页 · 失败 N」
  取代蓝条，在飞随轮询实时刷新；单页任务不冒充「总页数」，无全本任务退回书级
  `pages_done / page_count`；`ParseJob.pages` 接受 `null`。
  变异验证：「页子集不冒充全本」例在 `barJob` 回退为 `activeJob` 首选项时判红；删去
  `partial/interrupted` 终态后两枚轮询用例判红。
  门禁＝全量串行 vitest **70 files／1136 passed**；`tsc -b` 零错；`npm run build` 成功
  （`index-oYXR4kTu.js`，8903 实发同哈希）；根侧 `pytest tests/contract -q` 93 passed／1 failed
  （唯一红＝既存保活产物 `scripts/image-model/.keepalive.pid`，非本轮引入）。
  真机（8903 `?v=parsebar045#/admin/parsing`，实跑 `index-oYXR4kTu.js`）：b11＝「已完成 150 / 总 406 页 ·
  失败 256」（绿 36.95%／黄 63.05%，title＝模型服务不可用原文）；b12＝「已完成 1 / 总 540 页」（仅单页任务，
  无黄段）；b05＝「已完成 317 / 总 317 页」全绿；三本条宽均 140px；应用请求全指 8900 且无 4xx
  （唯一 404＝b11 页 1 未激活读面，即症状本体；另一条 8903 `/api/v1/books` 为本轮手动探针）。
- **状态**：已修复（2026-11-07）

### BUGFIX-046：三色条取源误用「最近一次全本任务」，逐段补齐的书仍显示未完成（b07 误报 270/439＋169 失败）

- **发现日期**：2026-11-07（用户复核：只有「数学分析原理」显示解析完成，「数学分析习题集」实际已全解析）
- **设计文档**：`../design/frontend/parsing-ui.md` §8
- **问题与根因**：三色条把「最近一次全本任务」当作读数源（`ParseToolbar.tsx` 的 `barJob`）。
  b07（数学分析习题集）的全本任务因模型不可用停在 `partial` 270/439（169 失败），但此后四个页子集任务
  （100＋100＋100＋39）已把剩余页逐段补齐：书级 `pages_done`＝439/439，逐页抽验 1/200/270/271/400/439
  六点全 200。显示仍停在旧任务读数 → 已补齐的书被误报未完成（且「解析全部未完成页」按钮不渲染）。
- **修复与验证**：口径拆成两条——①在飞全本任务（`queued/running` 且 `pages` 缺省/null）按轮询实时读数；
  ②终态/无任务按**已解析覆盖**：绿＝`max(书级 pages_done, 最近全本 parsed)`，黄＝`min(最近全本 failed,
  总数−绿)`（只计当前仍缺的页），补齐后不出黄段与旧错误文本，`title` 仅在黄段 > 0 时出现。
  加两条用例：b07 型（旧全本 270/439·169 失败＋书级 439/439 → 全绿、无黄段、无 title）；终态刚完成而
  书级未回填（书级 12、任务 20/20 → 100%）；「页子集不冒充全本」用例绿段随之改为按书级覆盖（13/20）。
  门禁：`ParseToolbar.test.tsx` 20 passed；全量串行 vitest **70 files／1140 passed**、`tsc -b` 零错、
  `npm run build` 成功（`index-DzI56635.js`，8903 实发同哈希）；根侧 `pytest tests/test_api.py -k axiom`
  33 passed、`pytest tests/contract -q` 93 passed／1 failed（唯一红＝既存保活产物
  `scripts/image-model/.keepalive.pid`）。真机复核（8903 `?v=20261107b`，实跑 `index-DzI56635.js`）：
  b07＝439/439 全绿、无黄段、无 title、无「未完成页」按钮；b05＝317/317 全绿；b12＝540/540 全绿；
  应用请求全指 8900、全 200，控制台零消息。
- **状态**：已修复（2026-11-07）

### BUGFIX-047：「解析全部未完成页」禁用占位且语义为整本重来；应为「未解析完全时出现、只补缺页」

- **发现日期**：2026-11-07（用户令：只在解析完成页数不足总页数时显示、不置灰；改为提交未解析/解析失败的全部页）
- **设计文档**：`../design/frontend/parsing-ui.md` §6／§8／§12
- **问题与根因**：按钮沿 REQ-099 R6 未承接时的禁用占位（tooltip 指向 R6），且被当作「无缺页清单」；
  实际 8902 已有 `GET /books/{id}/pages`（`PageListOut` 一次给逐页状态），8900 未透传，前端无从枚举缺页。
- **修复与验证**：① 8900 增只读透传 `GET /books/{id}/pages`（`AxiomClient.list_page_states`，
  api-contracts 端点总表 126→127、④ 类 26→27）；② store 增 `fetchPendingPages`：取
  `!(status==='parsed' && has_artifact)` 的页，与最近全本 `failed_pages` 取交集（子集任务已补齐的
  失败页不重解析），接口不可用退回 `failed_pages`；③ 顶栏按钮组按三色条同一读数三态：`已完成=0` →
  「全本解析」、`0<已完成<总页数` → 「解析全部未完成页」＋「重新全部解析」、`已完成=总页数` →
  「重新全部解析」；按钮只在在飞/提交中/未入库/无源 PDF 时禁用，**不因「未完成」置灰**；点击先拉
  清单、确认弹窗写明「将解析 N 个未解析/失败页」；空清单提示「没有未解析或失败的页」。
  用例：部分完成按状态只提交 8..20（13 页）；`failed_pages=[17..20]` 与现状缺页 `[19,20]` 取交集 →
  提交 `[19,20]`；状态接口 503 退回 `failed_pages=[18,19,20]`；在飞全本任务期间按钮组整体禁用
  （原「重开工作台」用例断言随新按钮组更新）。
  门禁：全量串行 vitest **70 files／1140 passed**、`tsc -b` 零错、`npm run build` 成功
  （`index-DzI56635.js`）；`pytest tests/test_api.py -k axiom` 33 passed、`tests/contract` 93 passed／
  1 failed（同上既存保活产物）。真机（`?v=20261107b`）：b11「解析全部未完成页」可见且可点、
  条读「150 / 406 · 失败 256」；b05/b07/b12 均全绿且无该按钮；`GET /api/v1/books/mathanalysis-b11/pages`
  返 200（scope=legacy、406 页）。按约束未点击提交，未创建任何解析批次。
- **状态**：已修复（2026-11-07）

### BUGFIX-048：部分完成（partial）版本的已解析页全不可读、逐页清单也不体现（b11 150/406 全部 404）

- **发现日期**：2026-11-07（用户令：吉米多维奇数学分析习题集题解这类「有解析完成的部分应该展示出来」）
- **设计文档**：`../design/frontend/parsing-ui.md` §12（原「未激活部分版本（读面约束）」限制段，已随修复删除）
- **问题与根因**（只读排查 Axiom-Flow 源码）：AF 读面唯一入口 `_read_scope`
  （`Axiom-Flow/src/axiom_flow/api/main.py:510-528`）只在 `af_books.active_job_id` 非空时读
  `versions/<job>/`，为空回落书目录根（legacy）；`partial` 任务不激活版本
  （`orchestrator/pipeline.py:736-768` 仅在 requested pages 齐备时 `set_active_job`）。b11 现状
  `active_job_id=null`、150 页已解析、256 失败 → 逐页 GET 与 `GET /books/{id}/pages` 全落在 legacy
  空根：页 1／150／151 均 404、清单 406 全 pending。AF 无按版本读页/激活端点；新任务基线取「生效
  作用域」（`pipeline.py:518-528`），legacy 为空 → 只补 256 失败页会生成 256 页版本，150 已解析页
  不被继承，激活后旧 partial 版本目录因 `replaced=legacy` 不删（留残盘、不可达）。
- **修复与验证**（2026-11-07，Axiom-Flow 承接）：AF 新增 `orchestrator/versions.py:resolve_visible_version()`，
  读面 `_read_scope` 与解析基线共用「已解析页最多的可见版本」（非 in-flight、目录在位、有 parsed 行、
  创建时刻不早于 ingest；并列按 active 指针→创建序；无候选回落根视图；active 目录缺失仍 404）；
  补页任务继承最全版本，激活后删除被替换版与被继承基线两目录。AF 全量 `1419 passed／1 failed／
  18 skipped`（唯一失败为既存断链）、`ruff check src tests` 全绿；契约用例
  `TestPartialVersionReadFace` 三例覆盖 partial 可读／补页继承并激活／指针目录缺失 404。
  真机：b11 补 201-250（任务 `49a3950dc972`）→ 406/406、全页可读；b13 补 301-688（任务
  `521d13cb765d`）→ 688/688；8903 页 201／688 正文可见、控制台零报错、请求全指 8900。
- **状态**：已修复（2026-11-07）

### BUGFIX-049：`/books/sync` 漏发 `roles`，8902 `doc_kind` 恒空使梳理屏不列书

- **发现日期**：2026-11-07（验证 b13 进入知识点梳理阶段时，梳理屏显示「另有 5 本已解析的书未声明种类」）
- **设计文档**：`../architecture/api-contracts.md` ④ `/books/sync` 行
- **问题与根因**：8900 `_verified_books_from_tracker` 组装 8902 `BookSyncItem` 时未带 `roles`，而 8902
  自 ADR 0019 起只按 `roles` 派生 `doc_kind`（`derive_doc_kind`）；`roles` 缺省即空串，于是每次同步都
  把 `doc_kind` 写成空、`KA-51` 种类门拒接梳理，8903 书籍框也不列这些书。轨迹：8901 详情里
  b11=`['exercises']`、b13=`['textbook']` 齐全，断点在 8900 载荷。
- **修复与验证**：`backend/qed_engine/api/axiom.py` 载荷补 `roles`（原样转发字符串数组，8900 不改写
  种类）；`api-contracts.md` ④ 同步说明补该字段；`tests/test_api.py::test_axiom_sync_books_via_gateway`
  断言 `roles` 转发。重启 8900 后重新同步：b05／b12／b13=`textbook`、b07／b11=`exercise`；
  8903 梳理屏书籍框列出五本，b13（微积分学教程 第二卷）以「教材」可选、「解析目录」入口可用。
- **状态**：已修复（2026-11-07）

### BUGFIX-050：梳理屏书籍框与中栏标题缺卷册尾缀，同名多卷无法区分

- **发现日期**：2026-11-08（多本真机验证前，b12／b13 同书名「微积分学教程」在书籍框只显示书名）
- **设计文档**：`../design/frontend/kp-review-ui.md` §3（入选项显示名）、§9（中栏标题）
- **问题与根因**：`catalogOf` 直接用解析树节点 `title` 作书籍显示名，而 8900 组树时只取
  `display_title or title or book_id`、不拼 `part`（`backend/qed_engine/api/axiom.py` 树节点构造）；
  b12／b13 的 `display_title` 为空、`part` 分别为 `Vol.1`／`Vol.2`，屏上两本都成「微积分学教程」。
  中栏标题只出节点名，选中后看不出正文属于哪本书。
- **修复与验证**：`stores/kpReview.ts` 新增 `bookTitleOf`＝树节点标题＋`part`（已含尾缀不重复拼），
  `catalogOf` 的 `label` 改用它；`KpReview.tsx` 的中栏（教材面 `BodyPane`／习题集面 `ExercisePane`）
  标题改`书名（含卷册尾缀）・节点名`，未选中＝`书名・第 1 页（封面）`。差异化口径同步进
  `kp-review-ui.md` §3／§9。新增 store 用例（Vol.1／Vol.2／上册／display_title 自带／单卷本）与页面用例
  （书籍框选项带尾缀、封面与选中两态标题）；web-ui 全量 `70 files／1142 tests` 通过、`npm run build`
  与 `npx tsc --noEmit` 无错。8903 真机（b12／b13）：书籍框与标题分别为「微积分学教程 Vol.1」「…Vol.2」，
  控制台零报错、请求全指 8900；当前的库是清空态，`书名・知识点名` 的选中态待目录重跑后复验（单测已覆盖）。
- **状态**：已修复（2026-11-08）

### BUGFIX-051：b14 目录把 §3 报成章、附录落知识点侧（读面兜底先行）

- **发现日期**：2026-11-12（用户真机读数：二十章下「§3. 函数的三角展开式的唯一性」应为知识点、
  「附录 极限的一般观点」应为其他类型）
- **设计文档**：`../design/cross-project-contracts.md` §6（目录结构读面兜底）
- **问题与根因**：AF 目录腿模型整理行的 `level` 原样入库，`normalize_entry_levels` 只作用于确定性
  条目腿，`§3` 以 `depth=1` 成章并使其下 746~751 纯编号细目不满足折入前置；`_outline_identity`
  对 `llm:toc` 行一律给 `knowledge`，附件名不派生身份位。两例原始行与代码行号见 REQ-164 请求壳
  「过程与证据」。
- **修复与验证**：8900 `api/axiom.py` 新增 `_project_structure`／`_projected_payload`，在
  `GET /books/{id}/kp` 回包上读时投影（§N 一行挂回前一章并改判知识点、附件名行改判 `other`），
  只读幂等、AF 源侧修好后恒等；用例 `tests/test_api.py` 三条（b14 两例、真章下编号点保留、
  形状已正确时恒等）。2026-11-12 续修：投影同时把降节 `§` 行的纯编号子行与附件子树整棵从目录
  撤下，并剪掉 `review_flags` 中对应行（用户裁定 746~751、752~762 属知识点下／附录下的细目，
  不应出现在目录）。b14 真机载荷：`nodes` 58→41、§3＝知识点、附录＝`other` 且子行零枚。
  存量回归（8902 vs 8900 逐节点对拍）：b05 0／b13 0／b12 6（附录下空总结细目）／b18 1
  （附录下习题行），真章下编号点零误撤。
  内容切分核验无错：细目逐行页区间连续、父行总结已综合全段；父行页锚只落首页归源侧修正。
  源侧修复已发函 REQ-164（AF 承接 PLAN-035）。
- **状态**：已修复（读面兜底，2026-11-12；源侧修复待对方回执）

### BUGFIX-052：习题集配套门「目标教材整本绿」与用户「浅绿也是绿」裁决不符（口径改判随步）

- **发现日期**：2026-11-14
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §7（配套模式前置）、
  `docs/architecture/api-contracts.md` §④ `POST /kp-jobs` 行 `target_book_id` 语义
- **问题与根因**：两处正本写「目标教材**整本绿**」，源自 AF 配套受理门
  （`orchestrator/knowledge.py:473-489`）与匹配候选面（`_exercise_match_candidates:3584-3587`）
  的 `done` 公式含 `endorsed == len(counted)`。现网七本已解析教材 `endorsed_rows` **全 0**，
  该门下配套模式恒不可达；而 b05 现读数 `stage{rows:97, blank:0, unlocated:0, endorsed:0}`
  按根侧浅绿正本（`web-ui/src/stores/kpReview.ts:274-293`）正是**浅绿**。
  用户 2026-11-14 裁「教材浅绿也是绿，应该放行」⇒ 设计正本口径落后于裁决。
- **修复与验证**：两处同批补注「2026-11-14 用户裁放宽到**浅绿及以上**，承载＝REQ-170 追加请求 A，
  **AF 落地后生效**」——不写成已生效，避免把目标形态当实现（AF 侧代码未改，根侧在子项目工作区
  只读）。判据改判同批落 `docs/trackers/todo.md` REQ-169 S1 与 REQ-170 任务描述 R1，
  裁决记录留 REQ-169／REQ-170 两壳「过程与证据」2026-11-14 条（ADR 0023 决定 6）。
  验证＝`pytest tests/contract -q` 全绿（文档链接与台账守护）。
- **状态**：已修复（设计正本随步，2026-11-14；AF 侧门槛放宽待其 PLAN-036 实施）

### BUGFIX-053：梳理屏设计正本仍写「书级三态」，实现与契约已是四态（浅绿中间态缺失）

- **发现日期**：2026-11-14
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §4（其索引行在 `docs/design/index.md`）
- **问题与根因**：REQ-161 S1 已于 2026-11-10 交付书级四态（`none`／`curating`／`machine` 浅绿
  `#73d13d`／`done` 深绿 `#52c41a`，唯一出处 `web-ui/src/stores/kpReview.ts` 的 `stageOfBook`），
  `api-contracts.md` 的 `GET /learn/courses` 行与 `learning-course-ui.md` 同批已按四态成文；
  仅梳理屏设计正本 §4 色表仍写三态、正文另五处「三态」措辞未随步——设计与实现不符。
- **修复与验证**：§4 改四态表并补「浅绿只认回包 `stage` 四枚读数（`rows>0`、空总结零、未定位零、
  确认未满），缺项或旧回包无 `stage` 退回金色」一条；全文「书级三态／三态着色」五处改「四态」。
  行为零改动（纯文档对齐已交付行为），`pytest tests/contract -q` 全绿。
- **状态**：已修复（2026-11-14，随知识点梳理段收尾批）

### BUGFIX-054：习题面设计正本未记「AF 读面已按目标章改挂」（归属达成后屏侧零改动）

- **发现日期**：2026-11-17
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §8（归属保证段）
- **问题与根因**：设计正本写「判定与题行产出归 Axiom-Flow……数据具备后不需要再改屏」，但未记
  AF 读面以何种形状把题行交上来；实现侧 2026-11-16 落的是本书章父行，根侧投影目标章后全册题行
  悬空（b17 实测 194／194 待梳理）。AF 2026-11-17 在 `exercise_workspace` 按章号改挂目标章后缺口
  闭合，本面无代码改动。
- **修复与验证**：§8 归属保证段补一条日期注记（读面父行＝目标教材同号章、库行不动、缺号退回
  本书章）；AF 侧判据见其 `KA-53` 与 PLAN-036 过程与证据。验证＝8903 真机 b17：待梳理消失，
  章 1~8 分别 20／30／25／14／29／19／26／31 个方框，章 9~11 无题（b17 未收录），控制台零报错、
  请求全 200；根侧 `pytest tests/contract -q` 全绿。
- **状态**：已修复（2026-11-17，随 AF 配套读面改挂收尾）

### BUGFIX-055：习题解公式被 KaTeX 报错块替代（题包开 `$$` 掉在上一节末尾）

- **发现日期**：2026-11-18
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §8（正文·方框两段渲染）
- **问题与根因**：b07 题框正文出现裸 `$$`／红字 LaTeX 报错块（共 50 盒、约 81 处），习题解不是
  排版后公式。根因＝AF 题包 markdown 把开 `$$` 留在「题目」段尾、解答段首行是公式正文（缺开标记）：
  `exercisePackSections`（`web-ui/src/stores/kpReview.ts:144`）按 `## 解答` 切段后，题目段尾剩
  悬空 `$$`、解答段公式失配，`MarkdownView` 的跨行公式分支把悬空 `$$` 当公式内容交给 KaTeX
  （`web-ui/src/components/MarkdownView.tsx:55`）；另有两条块内再套 `\(…\)` 定界符的坏例。
- **修复与验证**：切段后对每节悬空（奇数枚）整行 `$$` 归入下一节；`MarkdownView` 排版前剥离公式
  首尾 `\(…\)`／`\[…\]` 定界符、未闭合开标记不再按公式处理（按文本降级）。先红后绿：store 悬空
  `$$` 用例与页面/组件渲染用例 3 红→绿，定向 3 文件 247 passed；`tsc -b`＋`npm run build` OK
  （`assets/index-CYLht_e6.js`）。8903 真机 b07：895 题框中裸 `$$` 盒 0、`.katex-display` 2958、
  KaTeX 报错块仅 1（源数据括号不配平，保留原样降级）、控制台零 error。
- **状态**：已修复（2026-11-18，随 REQ-177 W6 正文渲染轮）

### BUGFIX-056：共享知识点主表「8900 唯一写者」旧口径与 AF 课程级窄写例外并存

- **发现日期**：2026-11-27（REQ-050 W38 文档治理复核）
- **设计文档**：`../design/cross-project-contracts.md` §4
- **问题与根因**：§4 开头已按现行边界写明「AF 仅按显式 `chapter_kp_id` 窄写课程级 outline」，
  但随后两段历史加列说明仍写「8900 是唯一写者」「8901／8902 对它只读」，与 2026-11-27
  AF 已接受的窄写例外直接冲突；结构所有权、通用写权与受控窄写例外没有在同一段统一表达。
- **修复与验证**：将两段历史叙述收敛为当前设计态——根侧持结构所有权与通用读写权，Tracker 只读，
  AF 仅可更新既有课程级 outline 行的四个字段；追加式且消费方无需改码时通知即可，需对方改码或
  删改语义时仍走跨项目请求流程。验证＝本轮三份相关文档断链 0；W38 治理契约定向
  `60 passed in 0.77s`。
- **状态**：已修复（2026-11-27）

### BUGFIX-057：design 族退役口径、索引状态与元数据漂移集中批修（A 组）

- **发现日期**：2026-11-29（design/ADR 全量只读梳理轮）
- **设计文档**：`../design/dataset-conventions.md`、`../design/cross-project-contracts.md`、
  `../design/service-hosting.md`、`../design/index.md`、`../design/project-configuration.md`、
  `../design/downloads-flow.md`、`../design/parsing-flow.md`、
  `../design/frontend/learning-course-ui.md`、`../design/frontend/knowledge-point-exploration-ui.md`、
  `../design/frontend/admin-console.md`、`../design/frontend/admin-dashboard.md`、
  `../design/llm-gateway.md`、`../design/local-model-management.md`、`../design/tech-stack.md`
- **问题与根因**：六类同根漂移——① 已关闭/退役事项仍以现行口径留在正文（JSON 岛、REQ-163、8902 双进程、
  `api/service_manager.py` 错路径）；② `design/index.md` 摘要与正文冲突（练习面两类 vs 三类、parsing-ui
  Implemented vs 文档 In Progress）；③ 7+ 篇头部「最后更新」早于正文自引的最新事实日期；④ 一处路径重复
  `dataset/<QED_DATA_ROOT>`；⑤ tech-stack 缺 ADR 0033/0035 关联；⑥ 同一事实多处维护（llamacpp 渠道、
  槽位卡数量）——llamacpp 由用户 2026-11-29 裁决「暂标不可用/待上线」，以 `admin-console` 两卡口径为准。
  根因＝design 文档多处复制易变状态（正文、摘要、头部日期），`test_design_documents.py` 只校验字段合法性与全集，
  不校验 index↔正文一致性。
- **修复与验证**：① dataset-conventions 两处 JSON 岛改「已退役，读路径全切 DB」；cross-project-contracts
  REQ-163 标题改「已关闭（Not Applicable），目标形状存档」；service-hosting 路径改 `services/service_manager.py`
  （路由在 `api/control.py`）、删 8902 双进程验收项。② index 练习面改三类状态、parsing-ui 实现状态改
  `In Progress`。③ 刷新 9 篇头部「最后更新」至正文最新事实日期。④ downloads-flow 路径改 `<QED_DATA_ROOT>/raw/...`。
  ⑤ tech-stack 关联 ADR 补 0033/0035。⑥ llm-gateway 三槽位卡改两卡（与 admin-console/local-model-management 对齐）；
  llamacpp 统一标「待上线（注册表已登记引用但用户裁决暂不启用）」，llm-gateway §身份目录表相应标注。
  验证＝改动面 29 项定向契约（`test_design_documents` / `test_markdown_links` / `test_document_structure` /
  `test_plan_governance` / `test_standard_governance`）29 passed；全量 `tests/contract` 122 passed／6 failed，
  6 红均落在未改的 architecture/code-map 面，经 HEAD 基线同批复跑确认既存（基线同两文件 16 passed／7 failed），
  非本条引入。
- **状态**：已修复（2026-11-29）

### BUGFIX-058：ADR 历史锚点 `§7.8 Tnn` 悬空与幽灵端点 `GET /learn/search`（冲突 5/6 文档回读）

- **发现日期**：2026-11-29（design/ADR 全量梳理轮冲突 5/6）
- **设计文档**：`../adr/0025-database-design-master-doc-and-ddl-ownership.md`、
  `../adr/0026-v1-root-table-family-freeze.md`、`../adr/0027-kp-human-confirm-column.md`、
  `../adr/0030-kp-book-and-course-planes.md`
- **问题与根因**：`database-design.md` 的 §7.8「待确认事项追溯表」（T1~T16）已被 ADR 0042 去过程化时删除
  （章节从 §7.7 直跳 §7.9），其内容按性质沉淀到 §五字段/DDL、§7.2 追加式演进、§7.3 重建档位、§7.6 改名、
  §7.9 保留期等现行稳定章节；但四份当前有效 ADR 的正文仍以「§7.8 Tnn」作落点/追溯锚（共 13 处），指针悬空。
  另 ADR 0027 D3 以幽灵端点 `GET /learn/search` 举例读判据，本仓从无该端点，检索面实为 `GET /learn/knowledge-points`。
  根因＝architecture 按新规去过程化时未回读 ADR 正文的历史锚点（ADR 是历史决策记录，不随架构改版自动更新）。
- **修复与验证**：按用户「按新规改下即可」裁决——在各 ADR 加统一勘误说明「§7.8 追溯表已按 ADR 0042 删除，
  现行事实源指向稳定章节」，把决定/关联节的落点指针改指现行章节，历史注记保留但明确标「历史锚点」；
  ADR 0027 D3 幽灵端点改 `GET /learn/knowledge-points`。不改 ADR 状态、不改决定语义（属明确勘误，
  依 ADR 治理规范「审查与优化留痕」）。`database-design.md` 侧幽灵端点已在 BUGFIX-057（REQ-200 W3）修掉。
  验证＝`test_adr_governance` + `test_markdown_links` + `test_document_structure` 全绿，破除锚点后零死链。
- **状态**：已修复（2026-11-29）

### BUGFIX-059：GPU 卡逐进程显存用 PDH 分配口径直接当驻留展示，出现「单进程 > 整卡真实占用」

- **发现日期**：2026-12-03（REQ-174 实测前置：用户要求释放显存并核对「dwm.exe 占 2.9 GB／17.9%」）
- **设计文档**：`../design/frontend/admin-console.md` §3.3 区 3「显存口径」「显存大户清单」
- **问题与根因**：`GpuOverview` 的 `buildHeavyProcesses` / `buildModelShares` 把
  `\GPU Process Memory(*)\Dedicated Usage`（PDH **分配/提交口径**）的逐进程值直接与整卡
  `nvidia-smi` 物理驻留总量作比，导致逻辑不可能的数。本机实测反例：dwm.exe 单进程
  分配 2545 MiB，而整卡 nvidia-smi 真实占用仅 1319 MiB；全部进程分配值求和 3531 MiB
  ＝真实驻留的 2.66 倍。饼图 `buildVramSlices` 早已按比例归一化，但大户清单与占用行没有，
  两者口径不一致。根因＝WDDM 不提供逐进程「当前驻留」真值，而实现把分配口径当成了驻留口径
  （`GpuOverview.tsx` `buildHeavyProcesses` / `buildModelShares`）。
- **修复与验证**：新增纯函数 `residencyScale(gpu) = memory_used_mb / Σ逐进程分配值` 与
  `toResidency`，`buildHeavyProcesses` / `buildModelShares` 统一经其归一化后再算 GB 与占比
  （**保序不保绝对量**：谁分配得多仍是最大嫌疑，只修正量纲；归一化后各进程之和＝已用显存）。
  无法归一化（无已用显存 / 无进程明细 / 分配和为 0）时退回原值。卡片 tooltip 补口径说明。
  **计数器选型取证**（`tmp/tool/gpu-counter-probe/_counter_probe.py`、`_local_probe.py`，3 轮采样）：
  五种 PDH 计数器全部排除——`Dedicated` 2.66–2.74×、`Total Committed` 1.52–1.58×、
  `Local Usage` 0.67–0.74× 且逐轮波动 7pp（逐进程会违反 Local ≤ Dedicated）、
  `Shared`/`NonLocal` 0.05–0.07×；故不能靠「换一个更准的计数器」解决，只能归一化。
  验证＝`GpuOverview.test.tsx` **19 passed**（新增 BUGFIX-059 回归 3 例：dwm 反例归一化后
  降为 7.3% 不再是大户、高占用下大户之和 ≤ 已用显存、residencyScale 三种 null 分支）；
  `tsc -b` 干净；前端全量 `vitest run` **1250 passed / 70 files**。
  连带修正：`admin-console.md` §3.3 显存口径段补归一化规则与五计数器实测依据。
- **状态**：已修复（2026-12-03）

### BUGFIX-060：停止模型只停 llama-server，前台看门狗 3 次心跳后把模型重新拉起（用户实报）

- **发现日期**：2026-12-06（用户点控制台「停止」后 Qwen4-35B-A3B 又被自动重启，日志实录
  `22:51:46 心跳失败 1/3` → `22:52:51 3/3` → `服务失活，第 1 次自动重启` → 新 pid 10992 起 Qwen4）
- **设计文档**：`../design/local-model-management.md`（Qwen4 定稿参数节「停止即停守护（W10）」）
- **问题与根因**：`qed_qwen_service.py` 的 W5 看门狗是**独立前台进程**，`stop` 只按端口终止
  `llama-server`，不知道守护的存在；守护随后连续 3 次心跳失败即按「失活」判定自动重启，
  用户的人工停止被自动恢复覆盖。设计上缺「人工停止优先于自动恢复」这条语义——同一仓库的
  8900 监督器早已有 `desired=stopped` 人工停止终态（BUGFIX-018），脚本侧未对齐。
- **修复与验证**：新增看门狗状态文件 `logs/llama-server-<port>.watchdog.json`（`pid` /
  `stopped` 停止意图 / `maintenance_until` 维护窗口），`stop` 先写停止意图再终止守护
  （`taskkill /T /F`，带 pid 复用防线：命令行须含本脚本名），守护每轮心跳与**每次重启前**
  都检查标记，置位即不重启并自行退出。三态 `--guard`：`stop`（缺省）/ `keep`（`restart`
  用，配合维护窗口防抢跑）/ `detach`（后端让位：摘守护但不置停止意图）。显式 `start` 清停止
  意图；看门狗发起的重启途中见停止标记则放弃启动（`from_watchdog`）。守护启动首载宽限
  （`HEALTH_TIMEOUT_SECONDS` 内 503 不计失败）。
  **链路收口（同日二轮用户裁决）**：守护不再需要人工 `watchdog` 子命令——`start` 收尾由
  `_ensure_guard` 自动拉起后台守护（`DETACHED_PROCESS`，脱离 8900 `run_script` 父进程；
  幂等；`--no-watchdog` 可关；`_serve_argv` 把后端/档位参数序列化回 CLI 供守护重启沿用），
  `stop` 开头先摘守护再停后端。至此无论调用方是 8900 控制台还是终端 CLI，链路都是
  「start 末尾挂 → stop 开头摘」。
  验证＝`tests/test_qed_qwen_service.py` **44 passed**（W10 回归 15 例：stop 置意图+杀守护、
  keep/detach 分支、心跳失败达阈值但停止意图置位不重启、维护窗口内不抢跑、停止态拒绝挂载、
  显式 start 清意图、守护重启途中放弃、pid 复用跳过、start 自动挂守护、幂等不重复挂、
  `--no-watchdog` 跳过、守护内重启不自挂、参数透传、`_serve_argv` 往返可解析）+ ruff clean。
  真机踩坑两处：①`--port` 是顶层参数须排在子命令之前（放后面报 `unrecognized arguments`）；
  ②守护脱离父进程后 `stop` 需等其登记 pid 才找得到（`_spawn_guard` 轮询 10s）。
- **状态**：已修复（2026-12-06）

### BUGFIX-061：dataset-conventions 目录图与契约表未含参考分类整表类目，REQ-210 分类表落盘 `raw/reference-taxonomies/` 后文档与磁盘不符

- **发现日期**：2026-12-10（REQ-210 来源裁决线分类表本地化落盘后，核对 conventions 与磁盘目录时发现缺类目）
- **设计文档**：`docs/design/dataset-conventions.md`（目录结构图与契约表）
- **问题与根因**：用户拍板将检索参考分类整表（arXiv / MSC 2020 / ACM CCS / CIP）落盘到
  `dataset/raw/reference-taxonomies/<source>/`（REQ-210 壳「过程与证据」2026-12-10 条），磁盘子树已建
  4 文件并通过内容校验，但 conventions 目录图 `raw/` 下只画到 `<domain_id>/` 领域层、契约表亦无该子域行——
  参考分类整表非领域教材/论文管线产物，原图未预留类目，属文档与磁盘不符的错漏。
- **修复与验证**：目录图 `raw/` 下增 `reference-taxonomies/` 兄弟节点（`<domain_id>/` 改 `├──`、子树重缩进），
  契约表增一行（写入方＝根侧 agent·REQ-210 来源裁决线，读取方＝根侧检索本地化待接入，内容＝参考分类整表，
  provenance 在 plans/ 壳、不入 DB / 不落 dataset JSON 岛）。验证＝`pytest tests/contract -q` **138 passed**
  （4 失败为存量、与本修无关：code-map 过程编号与模块映射、knowledge-point-exploration-ui 死链、REQ-192 两计划
  无 todo 镜像）；磁盘 4 文件内容校验 4/4 通过（见 REQ-210 壳「过程与证据」2026-12-10 条）。
- **状态**：已修复（2026-12-10）

### BUGFIX-062：reference-taxonomies 契约表未声明「派生可检索 MD」与原始整表并列，三份 MD 落盘后文档与磁盘不符

- **发现日期**：2026-12-11（arXiv / MSC 2020 / ACM CCS 三份派生 MD 落盘后，核对 conventions 契约表时发现）
- **设计文档**：`docs/design/dataset-conventions.md`（目录结构图与契约表）
- **问题与根因**：用户 2026-12-11 拍板「三份检索源可转 MD 并落 `dataset/raw/reference-taxonomies/`（CIP 除外）」。
  三份 MD 已按 `<语义标识>_<sha256前8>.md` 落进各自 source 目录，与原始整表（`.html`/`.ttl`/`.xml`）并列，
  但 conventions 契约表原行只声明「参考分类整表」，未说明同一目录还承载**派生可检索 MD**——
  读取方据此无法判断 `.md` 是合法落点还是野生文件，属文档与磁盘不符的错漏。
- **修复与验证**：契约表 `raw/reference-taxonomies/<source>/` 行补两点：① 写入方增「派生 MD 整理同属根侧」；
  ② 内容列明确「同一 source 目录并列两类文件：原始整表与派生可检索 MD（`.md`，由原始整表确定性转换，
  标题行 `<code> <name>` 为检索锚点），两者同按 `<语义标识>_<sha256前8>.<ext>` 命名，不建 `derived/` 子层」；
  目录图 `reference-taxonomies/` 节点下补一行并列说明。验证＝`pytest tests/contract -q` 见本轮收尾输出；
  磁盘三份 MD 的 sha256 与源文件逐一比对通过（见 `tmp/tool/taxonomy-md/out/_landed.json`）。
- **状态**：已修复（2026-12-11）

### BUGFIX-063：local-model-management 运行时概要 llamacpp 条保留 W9 前口径（PATH 优先、~/.lmstudio 模型路径、五项旗标清单），与正文 W9 修正及参数键表不一致

- **发现日期**：2026-12-11（REQ-207 确定性事实沉淀审计，核对运行时概要与正文及 `qed_qwen_service.py` 实现时发现）
- **设计文档**：`docs/design/local-model-management.md`（运行时概要 llamacpp 条）
- **问题与根因**：运行时概要 llamacpp 条保留 W9 前／Qwen4 调优批前口径，与正文和代码三处不符：① 二进制解析写「PATH 优先 → `~/.lmstudio/extensions/backends/` 自带后端」，而正文「运行期解析顺序（W9 修正）」与脚本实际解析为 `LLAMA_SERVER_PATH` → 仓库内置 `model/llamacpp-b12977/` → PATH → LM Studio 自带后端（LM Studio ≤2.71.0 自带后端不认识 `--ple`，内置 b12977 必须优先——2026-12-06 真机「服务起不来」根因）；② 模型引用写「直指 `~/.lmstudio/models/**.gguf`」，llamacpp 实际为仓库相对 GGUF（身份表相对引用）；③ 旗标清单仅 `--gguf/--ctx/--ngl/--fa/--parallel` 五项，缺 Qwen4 调优批旗标（全表在正文「llamacpp 参数键」）。读者按概要会误判解析顺序与模型落点。
- **修复与验证**：llamacpp 条三点修正：① 解析顺序改 `LLAMA_SERVER_PATH` → 仓库内置 `model/llamacpp-b12977/` → PATH → LM Studio 自带后端，注「W9 修正见下『运行期解析顺序』」；② 模型引用改仓库相对 GGUF `model/qwen/<模型>/*.gguf`；③ 旗标清单补「与 Qwen4 调优批旗标，全表见下『llamacpp 参数键』」（仅交叉引用不重复全表，避免二次漂移）。验证＝`pytest tests/contract -q` 见本轮收尾输出；回读确认落位。
- **状态**：已修复（2026-12-11）

### BUGFIX-064：local-model-management 未沉淀 CLI `_resolve_model_path` 档位后缀回落行为（2026-12-09 已修），设计文档漏载

- **发现日期**：2026-12-11（REQ-207 确定性事实沉淀审计，核对脚本 CLI 行为与设计文档时发现）
- **设计文档**：`docs/design/local-model-management.md`（运行时概要 llamacpp 条）
- **问题与根因**：`scripts/text-model/qed_qwen_service.py::_resolve_model_path` 2026-12-09 已修复（`docs/plans/2026-12-05-qwen4-deployment-tuning.md` 第 6 条记录；单测 `test_resolve_model_path_profile_suffixed_identity` / `test_resolve_model_path_missing_dir_still_raises` 回归守护）：未显式传 `--gguf` 时按 `manifest.active` 定位，目录不存在且身份名带档位后缀（`-64k`/`-128k`）时去 `-\d+k` 后缀回落规范目录 `model/qwen/qwen4-35b-a3b/`。设计文档只述 8900 显式 `--gguf` 路径，未沉淀该 CLI 直启回落语义，属错漏修正类漏载。
- **修复与验证**：llamacpp 条「脚本保留 CLI 入口」句后补一句：`_resolve_model_path` 未显式传 `--gguf` 时按 `manifest.active` 定位，目录不存在且身份名带档位后缀（`-64k`/`-128k`）时去 `-\d+k` 后缀回落规范目录 `model/qwen/qwen4-35b-a3b/`（2026-12-09；8900 路径显式传 `--gguf` 不受影响）。验证＝`pytest tests/contract -q` 见本轮收尾输出；回读确认落位。
- **状态**：已修复（2026-12-11）

### BUGFIX-065：QED-076 拆列后前端状态展示未接 `download_state`，上传/下载成功的书永远显示「待下载」

- **发现日期**：2026-12-13（用户上传 Apostol/Casella 后反馈「上传之后是待下载状态，应该变成已完成状态」）
- **设计文档**：`docs/design/frontend/downloads-ui.md` §4.1 详情弹窗、§4.2 筛选映射表、§5 状态口径表
- **问题与根因**：QED-076 把 `qt_books` 拆成 `status`（选用态，candidate/decided/parallel/retired）与 `download_state`（下载态，none/downloading/downloaded/verified/failed）两列正交后，8901 侧 `mark_owned` 只写 `holding=owned` + `download_state=downloaded`，`status` 停在 `decided`（**生产库实证：b02/b03/b05 三行均为 decided+downloaded+owned，数据层正确**）。但 web-ui 全部状态展示（`Downloads.tsx` 的 `BOOK_STATUS` 映射表、`bookInStage` 筛选、`paperStatusBadge`、`dashboard.ts` 四桶/领域四态/课程进度/统计）**只读 `status` 列**（grep `download_state` 在 web-ui 零命中），`decided` 映射标签＝「待下载」⇒ 上传成功仍显示「待下载」。属 QED-076 落地时的前端适配遗漏，不是上传链路 bug。
- **修复与验证**：按用户裁决「全面适配 + downloaded 即已完成」实现唯一派生源 `stores/downloads.ts::bookStage`（`holding × download_state` 两列→五档：owned 且 downloaded/verified＝已完成；遗留行 `download_state` 空串回退旧 status 口径，owned+downloaded/verified 旧书不误显示待下载）。切换面：`Downloads.tsx`（表格列/详情弹窗 `bookDownloadState`/书卡 Tag/教程行进度/探索与验证按钮可见性）、`PaperColumn.tsx`（`paperStatusBadge` 改收整行）、`dashboard.ts`（`bookDownloadBucket` 四桶/`buildDomainDownloadState` 拿齐判据保留「candidate 剩余不阻塞」旧裁决/`courseProgressState`/`buildDashboardStats` 统计）、`stores/index.ts`（`BookRecord` 增 `download_state` 显式字段）。设计文档 §4.1/§4.2/§5 同步两列口径与映射表。验证＝定向 3 文件 **83 passed**（stores/downloads + stores/dashboard.aggregate + pages/Downloads）＋全量 vitest **75 files / 1313 tests passed** ＋ `tsc --noEmit` exit 0；期间曾现 5 个无关页面超时/计数失败，复跑全绿证实为负载抖动非回归。
- **状态**：已修复（2026-12-13）

### BUGFIX-066：`axiom push` 直连 8902 旧字节上传端点 404，交付链迁移为共享数据根口径

- **发现日期**：2026-12-13（两条路径功能完备性梳理时只读探测确认 `POST /api/v1/documents` → 404）
- **设计文档**：`docs/design/cross-project-contracts.md` §3 对接点、§6 上下游、§9.2 端到端清单第 2 行；QED-Tracker `docs/architecture/api-contracts.md` §跨服务消费边界
- **问题与根因**：Tracker `AxiomClient.push` 仍调 8902 旧字节上传端点 `/api/v1/documents`，而 8902 v2 摄取面已无该路由（现行 34 operation 为共享数据根 + `books/sync` + `parse-jobs`），Tracker 侧契约早宣告旧链「按不兼容处理」但代码未迁移，实测 404 上传腿完全不可用。属 QED-050-D/Axiom v2 摄取面改造后的跨项目适配遗漏，不是业务逻辑 bug。
- **修复与验证**：按用户授权迁移为共享数据根交付链——`AxiomClient.push(sync_row, *, parse, page_start, page_end)`：交付＝`POST /books/sync`（upsert `af_books`，`book_id` 同源、`file_path` 指向共享数据根内 PDF）→ 显式 `--parse` 时 `POST /parse-jobs`；默认不解析边界保持。CLI `_axiom` 从 `qt_books` 行现场重算内容身份（changed 拒绝）并拼装 sync_row，作者兼容字符串/{name,role}两种仓储形状并归一为 8902 要求的 `Author` 对象列表。TDD：新契约 5 用例先红后绿；Tracker 全量 **884 passed, 1 skipped**，文档守护 24 passed，ruff clean。真机（qed_test + tmp 数据根）：路径B全链跑通——创建领域→课程→教程→人工导入 PDF（decided/downloaded/owned）→ `axiom push` 新链 → 8902 `af_books` 落行 1 本。根侧 `cross-project-contracts.md` 三处同步。
- **状态**：已修复（2026-12-13）

### BUGFIX-067：`_resolve_model_path` 不带 `--gguf` 时按字母序误选同目录另一套 GGUF（清理后暴露）→ 优先取 manifest 登记的 llamacpp 模型引用

- **发现日期**：2026-12-15（任务1 清理两个硬链接别名后，脚本不带 `--gguf` 的默认启动选到了 Heretic 的 shard1）
- **设计文档**：`docs/design/local-model-management.md`（运行时概要 llamacpp 条）
- **问题与根因**：`scripts/text-model/qed_qwen_service.py::_resolve_model_path` 未显式传 `--gguf` 时按 `manifest.active` 定位目录后调 `_pick_first_shard`，而该函数只按 `sorted(glob("*-00001-of-*.gguf"))[0]` 取字母序第一个 shard。以前目录里只有一套模型所以没问题；2026-12-15 目录里同时有保留的 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-...` 与 Heretic 微调后，字母序 Heretic 在前，默认启动会静默加载错模型（已用 5001 `/v1/models` 实测到：`Qwen4-35B-A3B-Uncensored-Heretic-v3-...`）。同时 `manifest.backends.llamacpp.model` 这个已登记的本渠道模型引用从未被读取。
- **修复与验证**：`_resolve_model_path` 在 `--gguf` 缺省时依次：① `manifest.backends.llamacpp.model`（存在且文件在则用，分片校验同显式路径）→ ② 原 `manifest.active` 目录 + `_pick_first_shard` 回退。TDD：新单测 `test_resolve_model_path_prefers_manifest_llamacpp_ref`（先红后绿，同目录放一个字母序更靠前的干扰 shard）；`pytest tests/test_qed_qwen_service.py` 47 passed，`tests/test_llm_registry.py + tests/test_llm_model_manager.py` 96 passed，ruff clean。真机：不带 `--gguf` 默认 start → 5001 `/v1/models` 加载的是保留的 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf`（ctx 65536），chat 冒烟通过（predicted ≈44.8 tok/s）。设计文档 line 75 同步补「先取 manifest 登记引用，再回退 active 目录」。
- **状态**：已修复（2026-12-15）

### BUGFIX-070：strata 适配器照抄 llamacpp 参数组，向脚本传 `--threads` → argparse rc=2，8900 点「启动」永不生效

- **发现日期**：2026-12-16（用户点控制台「启动」后 strata 一直未加载，查 8900 `config.log` 见 `start 槽位 text 失败：start text-model/qed_strata_service.py 失败（rc=2）`）
- **设计文档**：`docs/design/local-model-management.md`（§runtimes 的 strata 条）
- **问题与根因**：`runtimes/strata.py::_PARAM_FLAGS` 照抄了 llamacpp 的七项映射（`ple/threads/ncmoe/ctk/ctv` 等），但 `qed_strata_service.py` 的 CLI 只声明 `--gguf/--ctx/--profile/--port/--model-dir/--data-dir/--ram-keep-gib`。`registry.IDENTITIES["qwen4-35b-a3b-64k"].params["strata"]` 里还留着 `"threads": 24`（同为照抄残留）。链路 `binding_params → extra_start_args → run_script` 把它变成 argv 后，argparse 对未知参数**直接 rc=2 退出**，子进程根本没走到加载阶段，引擎从未被拉起——所以控制台只显示「未就绪」，日志里只有 rc=2 这一条线索。strata 引擎也没有 `--threads`（并行度由 `--pool-workers`/`--host-core` 决定，默认「每物理核一 worker」，本机自动 15 workers）。
- **修复与验证**：① `_PARAM_FLAGS` 收敛为脚本真正声明的 `ctx/profile` 两项，并写明「新增键前先确认脚本 `build_parser()` 声明了同名旗标」；② `_QWEN4_STRATA_BASE` 去掉 `threads`（strata 参数只留 `profile`，`ctx` 在身份条目内声明）。TDD：新增 3 个契约用例——`test_registry_strata_params_are_script_cli_flags`（身份表参数键 ⊆ 脚本 CLI 旗标）、`test_extra_start_args_from_registry_parse_cleanly`（registry → 适配器 → 脚本 CLI 全链路解析）、`test_strata_runtime_param_flags_subset_of_script_cli`（适配器 `_PARAM_FLAGS` ⊆ 脚本 CLI）。**三个用例均做过反向验证**：把 `"threads": 24` 加回 registry 后测试立刻变红（报 `--threads` 未声明），恢复后转绿。真机佐证：修复前同一组参数 rc=2；修复后 `start --gguf does-not-exist.gguf --ctx 65536 --profile 64k` 返回 **rc=1**（推进到 GGUF 存在性校验），证明 argparse 阶段已通过。
- **状态**：已修复（2026-12-16）

### BUGFIX-071：strata 冷启动约 300s，而父进程超时 600s < 脚本等待 900s、监督器宽限 180s < 冷启动 → 启动必被截断或反复重启

- **发现日期**：2026-12-16（排查 BUGFIX-070 时核对冷启动实测耗时与两处超时/宽限契约）
- **设计文档**：`docs/design/local-model-management.md`（§runtimes 的 strata 条、§本地模型监督器）
- **问题与根因**：两处阈值与 strata 冷启动实测（`experts loaded: 16.25 GiB at 0.10 GiB/s (213 s so far)`，再加 GPU 缓存填充与 12 窗口预热，端到端约 300s）倒挂：① `run_script` 硬编码 `timeout=600`，而脚本内部 `HEALTH_TIMEOUT_SECONDS=900`——脚本还在等健康端点就被父进程杀掉，8900 记「rc=1 失败」，引擎其实正在加载；② 监督器全局宽限 `qed_model_start_grace_seconds` 默认 **180s** < 冷启动 300s，宽限期满仍拒连即判掉线，W3 恢复派发会 `stop` 掉正在加载的引擎重来，形成**永远起不来的循环**（表现为控制台长期「未就绪」且引擎反复重启）。
- **修复与验证**：① `run_script` 增加 `timeout` 形参，`ScriptRuntime` 增加 `script_timeout` 类属性（默认仍 600，llamacpp/docker 不变），`StrataRuntime.script_timeout = 960`；② `ScriptRuntime` 增加 `startup_budget` 类属性（默认 None = 用全局宽限），`StrataRuntime.startup_budget = 900`；`supervisor.note_starting(slot, window)` 取 `max(全局, window)`——runtime 只能申请更长窗口、不能缩短既有纪律；`model_manager.operate_model` 经 `_startup_budget(rt)` 在 start/restart 两条路径传入。TDD：新增 `test_runtime_script_timeout_exceeds_script_wait`、`test_runtime_startup_budget_exceeds_default_grace`（均断言「父进程/宽限 > 脚本等待/冷启动」），并把 `test_operate_model_start_dispatch_marks_grace` 的桩改成接收 window 实参、断言 lmstudio 传 None。**budget 用例做过反向验证**：把 `startup_budget` 改成 120 立刻变红（`120 > 180.0` 失败），恢复 900 后转绿。
- **状态**：已修复（2026-12-16）

### BUGFIX-073：GPU 资源监控进程白名单漏 strata.exe，strata 占用显存全归灰框、无蓝色「模型占用」

- **发现日期**：2026-12-16（用户重启 8900、strata 启动/停止成功后观察控制台资源监控：只能识别到 strata，
  饼图没有蓝色「模型占用」框、只剩很长的灰色「其他」框）
- **设计文档**：`docs/design/frontend/admin-console.md`（§3.3 资源监控）、`docs/architecture/api-contracts.md`（`processes[].kind` 白名单，架构文档本次不改）
- **问题与根因**：`services/monitor.py::MODEL_PROCESS_PATTERNS` 关键词白名单为
  `lm studio/lmstudio/llama/qwen/mineru/python/vmmem/ollama`，没有 strata。strata 是 2026-12-15 上线的
  第二条本地文字模型路线，其引擎可执行文件 `strata.exe` 占着 ~15 GB 显存（4080 16 GB），但
  `classify_process("strata.exe")` 返回 `"other"`。前端 `buildVramSlices` 按 kind 拆片，`kind=other`
  使模型占用（蓝）为 0、其他（灰）≈15 GB，于是整条饼图几乎全灰，与用户所见一致。
- **修复与验证**：白名单补入 `"strata"`（大小写不敏感包含匹配，覆盖全路径 `...\strata.exe` 与 `STRATA.EXE`）。
  TDD：`test_gpu_process_kind_classifies_strata_engine_as_model` 先红后绿（红实录三种 strata 名
  全部 `kind=other`），恢复后三种全 `model`。**注意**：`docs/architecture/api-contracts.md` 的白名单
  枚举处（line 926-928）因属架构固定文档、改动须走大修改计划，本次未改，留待用户裁决是否单独立项同步。
- **状态**：已修复（2026-12-16）

### BUGFIX-072：strata 身份引用指向官方 GGUF，与 Heretic 预处理数据口径不符（可加载错模型）

- **发现日期**：2026-12-16（用户核对 strata 配置语义提出：registry 把 strata 的 GGUF 指向官方
  `UD-IQ4_XS_Qwen4-35B-A3B-...`，而 trunk40 / pack / PLE shard2 全由 Heretic 分片生成）
- **设计文档**：`docs/design/local-model-management.md`（§槽位与 runtime text 行、§runtimes strata 条）
- **问题与根因**：`registry.IDENTITIES["qwen4-35b-a3b-64k"].local["strata"]` 指向官方 GGUF，
  8900 经 `runtimes/strata.py::extra_start_args` 把它作为 `--gguf` 注入脚本，`build_config`
  的 `--ple-gguf`（shard2）、`custom_source`、`own_gguf_files` 全部由该参数派生——于是配置
  元数据指向官方、引擎实载却取 Heretic 的 trunk40/PLE，语义分裂且 `own_gguf_files` 误导后来人
  以为加载的是官方。裸 CLI 不带 `--gguf` 时 `_resolve_gguf` 按字母序取第一个分片，靠 `Q < U`
  的字母序侥幸选中 Heretic，目录里多一套 GGUF 时随时会误选。用户完整哈希对比验证：shard2
  （PLE 表）两模型完全一致、shard1 差异集中在 17.8–19.7 GB 区间；引擎实际只用 `--native`
  （trunk40）、`--pack`、`--ple-gguf`（shard2），shard1 不参与加载，故当前运行未受实际影响，
  但配置口径必须一致。
- **修复与验证**：① `registry.local["strata"]` 改指
  `Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf`；② `_resolve_gguf`
  显式传官方 GGUF 抛 `ValueError`、缺省只在 model_dir 内筛 Heretic 分片（不再按字母序）。
  这样 8900 启动 / 裸 CLI 启动 / 配置元数据三条路径全部锁定 Heretic，官方 GGUF 只走 llamacpp。
  TDD：`test_registry_strata_reference_points_at_heretic`、`test_build_config_locked_to_heretic_with_registry_reference`、
  `test_resolve_gguf_default_picks_heretic_over_official`、`test_resolve_gguf_rejects_explicit_official`
  **先红后绿**（红实录：registry 引用断言失败 2 项 + 官方显式路径未拒绝 1 项）；
  `tests/test_qed_strata_service.py` **30 passed**。设计文档 §strata 条同步。
- **状态**：已修复（2026-12-16）

### BUGFIX-069：strata 上线后设计文档三处仍写「待上线/待上线置灰」，与已落地事实不符

- **发现日期**：2026-12-15（strata 接入三件套落地并真机验证后核对设计文档）
- **设计文档**：`docs/design/local-model-management.md`（§槽位与 runtime text 行、§strata 接入前置、§runtimes strata 条、§控制台槽位卡 第 3 条）
- **问题与根因**：strata 三件套（生命周期脚本 + `runtimes/strata.py` + 身份 `local["strata"]`）已落地、`strata` 已进 `LOCAL_RUNTIMES`、8900 实测可切换渠道并显示 `available`，但设计文档四处仍写「待上线」「待上线置灰」「接入前置（缺一不可）」，口径落后于实现，会误导后续维护者以为尚未接入。
- **修复与验证**：① text 行改为「llama.cpp / LM Studio / strata 均登记可用」，并注明 **strata 只有 64K 一档**（2026-12-15 用户裁决，128K 只走 llama.cpp）；② 接入前置节改「已上线」，列出三件套与两条硬约束（`--ple-io ram`、禁调 `strata launch`）；③ runtimes 节新增 strata 条（直调 `serve/server.py --config`、健康判别须校验 `service=strata`）；④ 控制台槽位卡第 3 条去掉「待上线置灰」，明确 strata 只承载 Qwen4 64K。验证：`pytest tests -q` **1202 passed**（4 项存量失败与本轮无关：web-ui 组件未映射、失效 md 链接、StatusBadge 过程性编号、todo 镜像）；`ruff` clean。
- **状态**：已修复（2026-12-15）

### BUGFIX-068：local-model-management 把 strata 记为「待上线」并沿用 12-08「不可用」口径，与 2026-12-15 W8 实测不符

- **发现日期**：2026-12-15（W8 Strata 路线复核实测后核对设计文档）
- **设计文档**：`docs/design/local-model-management.md`（§槽位与 runtime 的 text 行、§strata 接入前置、§runtimes 的 strata 条）
- **问题与根因**：设计文档三处仍写 strata「待上线/暂不探索」，且 `SLOT_CHANNELS` 注释沿用 12-08「Strata 路线不可用」的判定。W8 实测推翻该判定——真瓶颈是 PLE 表 I/O 模式而非 expert cache 覆盖率：`--ple-io direct`（默认）在本机仅 291 行/s ≈ 1 MB/s，改 `--ple-io ram` 后同硬件 64K 档达 51.8 冷 / 144.7 热 t/s，优于 llama.cpp 59.5–63.3。文档口径落后于实测事实，会误导后续「是否需要接入控制台」的判断。
- **修复与验证**：① text 行改为「strata 已实测可用（2026-12-15 W8）… 仍未接入控制台（三件套未落地）」；② 接入前置节由「待上线」改「接入」，并补引擎侧已可用、`--ple-io ram` 硬前提与「不要用 `strata launch`」两条坑；③ runtimes 节新增 strata 条说明引擎可用但控制台适配器未落地。验证：`pytest tests/contract/test_plan_governance.py` **8 passed**（设计文档小修不触发 code-map 契约；`test_code_document_mapping` 的 web-ui 未映射项为存量失败，与本轮无关）。台账正本与逐项读数见 `docs/plans/2026-12-05-qwen4-deployment-tuning.md`「W8」节。
- **状态**：已修复（2026-12-15）
