# 习题集梳理面·第二种类书的题目与解答（exercise-book-curation-face）
<!-- HIST-SUMMARY
任务ID：REQ-158
主题：习题集梳理面·第二种类书的题目与解答
结论：Achieved
关闭日期：2026-11-07
承接文档：kp-review-ui.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-07
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列·两级闸；本行不放宽）
关联设计：[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（本屏正本：§3 入选项、§4 三态、§5 完成判据、
§7 写面随本行加一节）、[api-contracts.md](../../../architecture/api-contracts.md)（8900 梳理透传面 ⑥）、
Axiom-Flow [knowledge-analysis.md](../../../../Axiom-Flow/docs/design/knowledge-analysis.md)（`KA-51`／`KA-52`／`KA-53`
正本，本行只消费其读面形状）、Axiom-Flow
[知识梳理轮壳](../../../../Axiom-Flow/docs/history/plans/2026-11/2026-11-06-knowledge-curation-round.md)（对方承载体：C12~C16 四裁与
W9／W10／W16／W17 是本书面全部数据面的前置）
关联 Tracker：docs/trackers/todo.md（REQ-158 任务行原登记于普通任务轮 ARCH-035 节·跨种类：习题集梳理面；
2026-11-07 Achieved 关闭后移入[已完成台账](../../../trackers/completed.md)）
归档判定：Retain（第二种类在屏上的三处独有判据——模式徽章、题框成对、未匹配披露——与其零改码透传面的
事实取证不可再生；判据本体晋升到 `kp-review-ui.md`）

## 目标与成功标准

**目标**＝让 8903 知识点梳理屏接住 Axiom-Flow 的**第二种类书**：教材与习题集同列一枚「书籍」框
（2026-11-07 用户令改判；种类作行尾徽章，一屏只选一本书），习题集按
「目录-章节 → 章下题框」展示每一道题的题面、解答与来源，配模式徽章（配套／独立）与未匹配解答披露，
并可按题框勾选重解析——习题集这类书因此在屏上有自己的梳理面与完成读数，教材面判据一字不动。

判据正本在台账行（ADR 0023，REQ-158 行 S1~S5）；本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- 选书行按种类分列：教材框只出 `doc_kind='textbook'`、习题集框只出 `doc_kind='exercise'`，徽章文字承载口径；
  未声明种类（`doc_kind` 空）两边都不出，空态如实说明（这类书受理必 422，不得先放进来再报错）；
- 习题集视图：左栏该书 `outline` 行（目录-章节），中栏按序题框＝题号／题面／解答／来源／状态，题包正文经
  既有 `GET …/narrative` 读腿取回（不加新端点）；
- 模式徽章与未匹配面板：配套＝目标教材名，独立＝本书；未匹配条数与明细取 AF 的 `exercise.unmatched`；
- 重解析：单框勾选或全选 → `POST /kp-jobs {"stage":"exercise","retry_node_ids":[…],"target_book_id":…}`，
  确认行置灰不可选，批次号由 8902 新发，进度沿既有批次轮询；
- 习题集三态：`in_flight` 优先，其余只认 `exercise.done`；**不拿 `stage.done` 判习题集**；
- 契约与设计文档随步：`api-contracts.md` ⑥ 补新键与新对象，`kp-review-ui.md` 加习题集面一节。

**非目标（各给指针）**：

- **题目切分、配对与题包写入**＝Axiom-Flow W9／W10／W16／W17（切分判据、章级索引、`meta` 两键、受理门全在
  对方，本行零改码）；
- **本行不派生任何习题读数**：题行数、题包数、未匹配、`done` 一律取 AF 回包，根侧不另算一份（与 §5
  「取不到不补键」同一条纪律）；
- **不自动配对、不读配对表**：目标教材由人工在选书行指定；
- **共享主表与学习／练习面不入本行**（ADR 0028 两级闸、REQ-146 在册）；
- **8900 后端零改动**：`POST /kp-jobs` 请求体是 `payload: dict` 直传、`GET /books/{id}/kp` 只在缺 `stage`
  时补派生，新键与 `exercise` 对象原样过；本书面只改前端与文档。若真机发现需改 8900，先回文档面补设计再裁。

## 前置条件

1. **AF 侧先落地**：C12~C16 四裁入其壳（题包文件＋章级索引、整本绿才放行、允许 `outline` 结构腿、人工指定
   目标教材）与 W9／W10／W16／W17 交付 `exercise` 对象、`source_book_id`／`source_pages` 两枚读键、
   `target_book_id`／`retry_node_ids` 两枚载荷键。今天 `exercise` 仍在 `UNSHIPPED_KP_STAGES` 里，受理面 422。
2. **一本书要先有自己的目录**：习题集须先跑 `stage='outline'`（C14 改判后合法）；配套模式还要求目标教材
   `stage.done=true`（C13 整本绿门），不绿即 422 零写入——屏上须把这两种前置写成可指的提示，不吞成通用错误。
3. **现网样本**：`b07` 是习题集（439 页、`【N】` 题号），`b05` 是教材（116 行目录、确认位全 0）；两本**不是**
   配套对（b05 十一章 vs b07 八章），故真机验收主走 b07 独立模式，配套模式用构造数据或另找一对。
4. **种类已在回包里**：`/parsing/tree` 的书节点 `book` 字段是 AF `GET /books` 行的原样字典（`BookOut` 已带
   `doc_kind`），前端 `BookMeta` 有索引签名；本行只需补两枚显式可选键的类型与 `catalogOf` 的分列判据。
5. **词条与通路的在册约束不变**：屏上不得出现「未梳理／梳理中／已梳理」；请求一律指向 8900。

## 工作项

| # | 工作项 | 状态 |
| --- | --- | --- |
| W1 | **demo 门**（黄金路径最短验证）：选 b07（习题集）→ 徽章「习题集·独立」→ 跑 `outline` → 跑 `stage='exercise'` → 左栏出章、中栏出题框（题面＋解答＋来源）、未匹配面板出条数 → 勾选一框重解析；到门暂停待人工验收（发批次属写库，须人工发令） | 已完成（2026-11-07 关闭）：真机走通 b07 独立模式——批次 `afkp-17c4df1b8d7a` 发起后徽章「习题集·独立」、左栏章、中栏题框（题面＋解答＋来源＋状态三值）、未匹配面板 0 条如期；写库类点击（整本 `exercise` 批次）由人工发令后真实发出即同一通路；整本读数后置 [ARCH-028 W16](../../../plans/2026-09-23-local-model-stability-round.md)，不占本行判据 |
| W2 | 选书行按种类归口：`catalogOf` 按 `book.doc_kind` 带出种类，徽章文字（教材／习题集）＋未声明不列；`BookMeta` 补 `doc_kind`／`last_curation_result` 两枚显式可选键；空态文案与「未声明种类」提示各有用例 | 已完成（2026-11-07；`textbooksOf`／`exerciseBooksOf`／`undeclaredKindCount` 先行落地，当日用户令改判：教材与习题集同列一枚「书籍」框、种类作行尾徽章、一屏只选一本书，遂增 `booksOf`／`pickAnyBook` 并删两框互不覆盖语义；store 与页面用例各覆盖） |
| W3 | 习题集视图：左栏该书目录行（章／节），中栏题框列表按题号序（父行各自计序），每框读三段（题目／解答／来源）与状态三值（`complete`／`problem_only`／`source_missing`）；题包正文走既有 narrative 读腿，空态与读失败各有表现 | 已完成（2026-11-07）；屏上状态文案固定中文＝`complete`→「题解齐」、`problem_only`→「仅题面」、`source_missing`→「题面未取到」（唯一常量表 `EXERCISE_STATUS_LABEL`，用例守三对一） |
| W4 | 模式徽章与未匹配面板：`exercise.kind` 两值＋目标教材名解析（目标书不在本课程时只显 id 并注明）；未匹配面板条数与 `exercise.unmatched` 逐项相等（题号／页／原因），文案点明「未入库」 | 已完成（2026-11-07；`bookLabelOf`＋「（不在本课程）」、条数与明细逐项、标题带「未入库」） |
| W5 | 重解析：单框与全选、确认行置灰（`confirmed=1` 不可选并说明原因）、`retry_node_ids` 与选中集逐枚相等、`target_book_id` 随模式带上、批次号新发与进度轮询；422（确认行／越权行）回显不吞成 500 | 已完成（2026-11-07；四条拒绝零出网＋载荷逐键相等，store／页面各有用例；422 原样回显归既有拒绝出口） |
| W6 | 习题集三态与完成读数：`stageOfBook` 增种类分维——习题集只认 `in_flight` 与 `exercise.done`，教材仍认 `stage.done`；两维各有用例，且「习题集不因 `stage` 的行数零而假绿、不因教材绿而绿」 | 已完成（2026-11-07；`stageOfBook(progress, kind)` 与 `exerciseDone`／`exerciseRows` 两枚进度位，双向不串的用例已落） |
| W7 | 契约与设计文档随步：`api-contracts.md` ⑥ 补 `target_book_id`／`retry_node_ids` 载荷键与 `exercise` 读对象、`source_book_id`／`source_pages` 两枚读键；`kp-review-ui.md` 加「习题集面」一节（分列、题框、徽章、未匹配、重解析、完成口径）并把 §3／§4／§5 的种类分维写清 | 已完成（2026-11-07；api-contracts 梳理透传面补两枚载荷键＋`exercise` 读面段落；kp-review-ui 新增 §8 习题集面并改写 §1~§11 的种类分维） |
| W8 | 门禁与真机取证：前端 `npm run build`＋vitest（串行）＋`tsc -b`，根侧 `pytest tests -q`＋`tests/contract`＋`ruff check backend tests`；真机读数按 W1 路径留存进本壳「过程与证据」 | 已完成（2026-11-07；前端三门禁＋根侧 pytest 929／contract 94／ruff 全绿；8902 已恢复、题框三值与在飞徽章在屏上已核；整本读数受阻于模型侧 600 秒撞墙——批次 `afkp-17c4df1b8d7a` 已停批归一，修复登记为 [ARCH-028 W16](../../../plans/2026-09-23-local-model-stability-round.md)，不构成本行判据缺口） |

## 过程与证据

- 2026-11-06｜立项取证（只读）：① AF `KpStage` 四值但 `UNSHIPPED_KP_STAGES={"exercise"}`，今天
  `stage='exercise'` 一律 422 ⇒ 本书面在对方 W9 交付前只能到账不落屏；② AF `KpJobCreate` 无
  `target_book_id`／`retry_node_ids`，`KP_RESULT_KEYS` 28 键、`KP_META_KEYS` 2 键 ⇒ 新键全部待对方 W16／W17；
  ③ 根侧 `POST /kp-jobs` 是 `payload: dict` 直传、`GET /books/{id}/kp` 只在缺 `stage` 时补派生（`axiom.py`
  的 `_with_derived_stage`），新键与 `exercise` 对象零改码可达 ⇒ 本行 8900 后端零改动；
  ④ `/parsing/tree` 的书节点 `book` 是 AF 书目行原样字典（`_build_parsing_tree` 直接放 `b`），AF `BookOut`
  已带 `doc_kind`／`last_curation_result` ⇒ 分列所需种类已到屏，缺的只是 `catalogOf` 的分列判据与
  `BookMeta` 两枚显式可选键；⑤ `catalogOf` 今天只按 `parseBookLabel==='已完成'` 过滤，不看种类 ⇒ 习题集与
  教材混在同一框；⑥ b07 现网 `doc_kind=exercise`、439 页、92 行章→节、`【N】` 题号；b05 在册 116 行、确认位
  全 0 ⇒ 配套模式首发会被整本绿门挡住，真机主走 b07 独立模式。
- 2026-11-06｜口径来源：用户当日四裁（题包文件＋章级索引／整本绿才放行／允许 `outline` 结构腿／人工指定
  目标教材）已落 Axiom-Flow 知识梳理轮壳「习题集梳理方案与边界」节（C12~C16）；本行只承接屏面与读面，
  不复述对方判据。
- 2026-11-07｜W2~W6 落码（前端，`web-ui/src/stores/kpReview.ts`＋`pages/KpReview.tsx`）：
  ① 选书行拆两框 `textbookId`／`exerciseBookId` 分记，`catalogOf` 按 `book.doc_kind` 分列，
  未声明种类两框皆无并在行尾出「另有 N 本未声明种类」提示，`bookLabelOf` 出「教材」／「习题集」徽章词；
  ② 习题集视图＝左栏该书目录行、中栏题框按父行内 `item_no` 序、每框读 `## 题目`／`## 解答`／`## 来源`
  三段（题包正文走既有 `GET …/narrative` 读腿，`exists=false` 与读失败各有屏内表现），每框挂
  「选重解析 N」勾选框，`confirmed=1` 置灰加「已人工确认」标记；
  ③ 状态三值中文文案落唯一常量表 `EXERCISE_STATUS_LABEL`＝`complete`→「题解齐」（success）、
  `problem_only`→「仅题面」（default）、`source_missing`→「题面未取到」（error），屏上零裸键名；
  ④ 模式徽章随 `exercise.kind`（配套显目标教材名、独立显本书），侧栏出题行／题包／待重解析三计数与
  未匹配面板（条数取 `exercise.unmatched`、文案点明「未入库」）；
  ⑤ `stageOfBook(progress, kind)` 增种类分维：习题集只认 `in_flight` 与 `exercise.done`，教材仍认
  `stage.done`；`BookProgress` 增 `exerciseDone`／`exerciseRows`；
  ⑥ 整本解析发 `{book_id, stage:'exercise'}`（配套另带 `target_book_id`），选中重解析发
  `{book_id, stage:'exercise', retry_node_ids}`，三条屏侧拒绝（无题行／未勾选／配套缺目标教材）走
  `jobError` 不出网；批次轮询收口后清题包缓存并以 `exercisePacksEpoch` 触发重读。
- 2026-11-07｜用例与门禁（前端三门禁全绿）：`web-ui` 内 `npx tsc -b` 无输出；vitest 串行单跑
  `src/stores/kpReview.test.ts` **110 passed**、`src/pages/KpReview.test.tsx` **79 passed**、全量
  **70 files / 1122 tests passed**；`npm run build` **✓ built in 16.58s**（`dist/index-BrpJF2CG.js`
  2,603.60 kB）。新增用例覆盖：状态文案三对一逐字相等、分列与未声明计数、种类分维的
  `stageOfBook` 四组合、深链 b08 落习题集面且两框各自记住、配套目标回填、题包读取／缓存／缺文件、
  确认行不可选与全选交集、两种提交体逐键相等、三条拒绝零写入、轮询收口后缓存清空。
- 2026-11-07｜W7 文档随步：`api-contracts.md` 的 `POST /kp-jobs` 行补 `stage` 四值与
  `target_book_id`／`retry_node_ids` 语义、`GET /books/{id}/kp` 行补 `exercise` 对象与
  `source_book_id`／`source_pages` 两枚读键，并加「习题集读面的判据增量」段（`KpExerciseOut`、
  `done` 公式、中文文案归根侧）；`kp-review-ui.md` 新增 §8「习题集面」（三栏语义、题包三段、
  状态三值表、侧栏行为、勾选与重解析规则），§1／§2／§3／§4／§5／§6／§7／§9／§10／§11 补种类分维，
  原 §8~§11 顺延为 §9~§12（标题 1~12 唯一性已核）。
- 2026-11-07｜边界（与并行会话「内容解析」线的分工）：本行只碰
  `web-ui/src/stores/kpReview.ts`、`web-ui/src/pages/KpReview.tsx` 及其两枚测试与本壳所列两篇文档；
  本行对 8900 后端零改动（工作区 `backend/` 的改动归其他在途会话，非本行产出）；AF 工作树的在途未提交
  改动（含 `kp_gateway.py` 当下 `IndentationError`）只读不碰、不 stage、不 commit。
- 2026-11-07｜根侧门禁全绿：`pytest tests -q` **929 passed in 67.11s**（首轮 928 passed／1 failed 是
  G-guard `test_todo_plan_rows_exactly_mirror_active_plan_bodies`：壳已改 `In Progress` 而行仍 `Accepted`；
  改行后该文件 17 passed、全量重跑 929 passed）；`ruff check backend tests` **All checks passed!**。
  注：直跑 pytest 需把 `NO_PROXY` 收成 `localhost,127.0.0.1`（现网含 `[::1]` 会被 httpx 当非法端口）
  并预置 `platform._uname_cache`（躲开本机 WMI 卡死）。
- 2026-11-07｜AF 侧部分取证与阻断：习题切分纯函数腿 `tests/unit/test_normalize_exercise.py`
  **13 passed**，`ruff check src/axiom_flow/normalize/exercise.py tests/unit/test_normalize_exercise.py
  src/axiom_flow/schemas.py` **All checks passed!**；AF 全树 `ruff check src tests` 只剩 1 枚
  `invalid-syntax: Unexpected indentation (src/axiom_flow/engines/kp_gateway.py:708)`——并行会话（内容解析）
  在途改动的 `_post_text` 定义行与 docstring 之间丢了换行，`py_compile` 同点报 `IndentationError`。
  故 AF contract／API 级用例（import 链路必经该文件）与「重启 8902 跑真机整本解析」在对方编译恢复前
  不可执行；本行只读报障、不改对方在途文件。
- 2026-11-07｜真机读面（8903 内置浏览器，`index-BrpJF2CG.js` 与 `dist/` 哈希一致，`?v=req158c` 强刷）：
  ① 选书行四框齐（领域／课程／教材／习题集），教材框＝`数学分析原理`(b05)、习题集框＝`数学分析习题集`(b07)，
  两本都在 `/parsing/tree` 里 `parse_status+pages_done≥page_count+active_job_id` 判为「已完成」；
  ② 深链 `?book=mathanalysis-b07` 落习题集面：左栏 92 行 b07 目录、中栏「题行 0 · 题解齐 0 · 仅题面 0 ·
  题面未取到 0」＋空态「这本书还没有题目行：先在右栏整本解析一次。」、右栏「习题集」徽章＋「独立」＋
  「题目未齐」＋「题行 0 · 题包 0 · 待重解析 0」＋「整本解析题目」＋目标框「独立（不配教材）」；
  ③ 切回 b05 教材面：无习题集 UI、目录／知识展示／知识点详情三栏与详情页脚照旧；
  ④ 全程请求只打 8900（15 条，全 200）、控制台零消息、屏上三枚禁词零命中；
  ⑤ 题框三值中文与未匹配面板未能在真机出现的原因＝在跑的 8902 是旧进程（`GET /books/mathanalysis-b07/kp`
  回包无 `exercise` 键，184 行 `nodes`），新码需重启 8902 而重启被上一条的语法错误挡住 ⇒ 三值与题包
  读取的真机取证转入恢复后重跑，当前由用例守（store 110／页面 79）。
  ⑥ 版式：内置浏览器视口 0×0（截图与指针点击不可用），按容器内联宽度模拟量得三栏
  1600／1200＝340｜420｜360，860＝254｜313｜269 且选书行换成两行（58px），无页面级横向挤压；
  此读数标明为容器模拟、非真实视口三档。
- 2026-11-07｜8902 启动阻断解除与恢复：`kp_gateway.py:708` 的 `IndentationError` 由并行会话（内容解析）在同一
  文件补回换行后消失，本行只读复验（`py_compile` 通过、`ruff check` 全绿），经 8900 控制域
  `POST /api/v1/services/axiom/start` 拉起，现网 `axiom online`（pid 34436，8902）；启动失败原因即该语法错误，
  非配置或端口问题。
- 2026-11-07｜AF 全量门禁复跑（本行兜底修正后）：`pytest tests -q` **1390 passed, 18 skipped**；
  `ruff check src tests` **All checks passed!**。
- 2026-11-07｜读面兜底修正（题框在飞期状态如实）：章索引只在批次收尾写，在飞期读面原先以
  「有 `narrative_ref` 即 `complete`」兜底，会把解答位只剩「未配到解答」占位符的题框显示成「题解齐」；
  改为索引缺席时按题包正文反推（`_exercise_pack_status_of`），新增用例
  `test_without_an_index_the_status_still_comes_from_the_pack`（缺解答题包＋无索引 ⇒ `problem_only` 且 `done=true`）。
- 2026-11-07｜根侧门禁复跑（文档随步后）：`pytest tests -q` 首轮 **4 failed / 925 passed**、次轮
  **929 passed in 62.51s**；四条失败全在 `tests/test_learn.py` 的序列排序用例（同一毫秒内创建的无序号点
  以 `created_at` 当兜底键，Windows 时钟精度 15.6 ms 造成同刻并列序不稳），单独跑三条均通过 ⇒ 既有
  时钟粒度抖动、与本行零代码改动面相关（本行根侧只改文档）；`tests/contract` **94 passed**、
  `ruff check backend tests` **All checks passed!**。
- 2026-11-07｜真机整本批次发起：b07 `stage=exercise`、页区间 1–439，`gen_batch afkp-486a915ed6f7`、
  取证 job `31c52a287f44`，8900 回 202 受理并在飞；单节模型调用实测约 205 s，整本读数（题行／题包／
  三值分布／`exercise.done`／未匹配面板／模式徽章）待批次收尾后回填。
- 2026-11-07｜批次与修复的时序事实：在飞的 8902 进程起于 11:06:51，而分轮正文预算
  （`EXERCISE_CHUNK_TEXT_BUDGET`）与读面兜底落到 `knowledge.py` 是 11:44:51——**本批跑的是旧码**，
  最长那节（约 4.5 万字）预计仍会以 `finish_reason=length` 失败并在读面如实披露；分轮修复要等本批收口、
  重启 8902 后才生效，届时就该节页区间补跑一次。
- 2026-11-07｜偏差异常登记（非本行缺陷）：未声明种类提示在现网不显形——15 本
  `doc_kind` 为空的书都还没跑解析（`未开始`，被 §3「解析完成才入围」先挡掉），故未声明计数为 0；
  用例已覆盖该分支。
- 2026-11-07｜第二行改判落码（用户令：教材与习题集都是书籍，去掉两栏、只留一栏书籍）：`PickerRow` 改
  单枚「书籍」框（领域／课程／书籍），候选＝`booksOf`（`doc_kind ∈ {textbook, exercise}`），选项行＝
  书名＋右侧种类 `Tag`（`data-kind`／教材蓝白、习题集蓝），行尾另有未声明计数提示；`enter()` 深链习题集
  不再顺带选一本教材，`pickBook`／`pickExerciseBook` 互换时清掉另一面的 id，新增 `pickAnyBook` 按
  `doc_kind` 分派——一屏只显示选中的这一本。`kp-review-ui.md` §2／§3／§4／§8／§9／§11 同步改写。
- 2026-11-07｜改判后前端门禁：`npx tsc -b` 无输出；vitest 串行 `src/stores/kpReview.test.ts`＋
  `src/pages/KpReview.test.tsx` **191 passed**、全量 **70 files / 1124 tests passed**；
  `npm run build` **✓ built in 19.97s**（`dist/index-dVi1F1cJ.js` 2,603.71 kB）。
- 2026-11-07｜改判后真机复验（8903 内置浏览器，`?v=books1107` 强刷，`index-dVi1F1cJ.js` 与 `dist/`
  `index.html` 哈希一致）：① 第二行只剩三枚下拉（领域／课程／书籍），屏上无「教材」「习题集」两个选框；
  ② 书籍框候选两本：`数学分析原理`＋行尾「教材」、`数学分析习题集`＋行尾「习题集」，徽章右缘 916px 对齐
  选项右缘 928px（12px 内边距），金框三态色随行带出（两本均 `curating`）；
  ③ 选习题集：行内只剩「数学分析习题集 习题集」，中右栏出题框面（98 枚题框，首批三框「题解齐」），
  教材面 `detail-card` 消失、`narrative` 计数 98→98 未增（习题面不取章导读）；三枚禁词零命中；
  ④ 选回教材：`detail-card` 回归、题框面消失；⑤ 全程请求只打 8900（含 OPTIONS 全 2xx），控制台仅
  KaTeX 汉字入公式的既有 warn、零 error；⑥ 宽度 1600／1200／860 三档选书行均为 3 枚下拉、行高 24px，
  页面最小宽 1144px 来自既有三栏常驻版式（本次未改）。
- 2026-11-07｜在飞期完成徽章如实（真机发现）：整本批次跑到一半时 AF 的 `exercise.done` 已回
  `true`（公式只按当前已落行算），右栏却显「题目已齐」——与书级三态「在飞不算绿」不是一条纪律。
  改为 `done = exercise.done ∧ !busy`（`busy`＝本屏作业在跑或 `in_flight_batch` 非空），新增用例
  「在飞期即使 AF 的 `done` 为 true 也不认绿」；真机复验（`index-CDaSm6u9.js`）b07 批次在飞 ⇒ 徽章
  「题目未齐」`data-done=false`。同时补一处同源边角：`pickDefaultBook` 在本课无教材项时落到第一本
  可选项（`booksOf` 首项，通常是习题集），`pickDomain`／`pickCourse`／`enter` 按该书的 `doc_kind`
  决定进哪一面，书籍框不留空（新增用例「本课没有教材入选项时默认落到第一本可选项」）。
  前端复跑：tsc 无输出、两枚测试文件 **193 passed**（store 112＋页面 81）、`npm run build`
  （`dist/index-BZi_e7Rh.js`）；根侧 `pytest tests -q` **929 passed**、`tests/contract` **94 passed**、
  `ruff check backend tests` 全绿。
- 2026-11-07｜整本读数停批与转轮（用户裁决：撞墙属模型侧，登 ARCH-028 W16，先收尾后续优化）：
  ① 12:33 按「启动期归一」重启 8902（pid 26080）清掉上一批 `afkp-486a915ed6f7` 的 98 行 draft（日志原文
  「启动期归一：mathanalysis-b07 的批次 afkp-486a915ed6f7 残留 98 行 draft，整批判 rejected（中断批次，
  不进导出面）」）；② 新批 `afkp-17c4df1b8d7a`（b07，1–439 页，`stage=exercise`）12:34 起跑，分轮修复生效
  ——首节 539 秒成功（旧码同位置 600 秒 `ReadTimeout`），前四节 83 题行落地（页 10–42），读数＝
  `items 83／packs 83／complete 45／problem_only 5／source_missing 33／pending_reparse 33／done=false／unmatched 0`；
  ③ 随后连续 4 轮撞 8900 的 600 秒切断（13:33:58／13:43:58／13:53:58／14:03:58），而 13:23:57 那轮服务端
  13:34:03 已完成 16579 token（仅晚 5 秒）；④ 定性＝输入侧受控、输出侧失控（单轮 `n_tokens` 15k–38k），
  且解码 55→6–25 t/s 退化、显存 15734/16376 MiB 近满；⑤ 14:06 停批（重启归一：83 行 draft → rejected、
  `in_flight_batch` 归空），整本读数不落本壳，转 [ARCH-028 W16](../../../plans/2026-09-23-local-model-stability-round.md)
  修复后重跑；⑥ 本行 W8 只记「屏面与真机读面已验、整本读数后置」。
- 2026-11-07｜未决（转内容解析线）：同一条用户令里「章节总结＝各知识点总结＋前 1000 字（不取全文）」
  与「知识点正文 ≤10000 字」属内容腿提示词与截断预算，落在 `kp_gateway.py`／`knowledge.py`，由并行
  「内容解析」会话承载，本行不越界改；「习题+答案」这一显示位（配套习题集书在书籍框行尾是否改写徽章词）
  待裁：种类/配套关系要从读面 `exercise.kind` 才知道，书籍框候选只带 `doc_kind`。

## 验证与验收

- **书籍框与徽章**＝一框同列两类、行尾徽章词本身承载口径（不靠小字脚注）；未声明书不列；选中即只显示该
  书的一面，换书清另一面；用例先红后绿。
- **题框按序成对**＝同一父行下题号单调、跨章重置；每框三段标题齐（`## 题目`／`## 解答`／`## 来源`）或给出
  对应的缺省行（指针／未配到解答）；状态三值与回包逐框相等。
- **未匹配只披露**＝面板条数与 `exercise.unmatched` 逐项相等，题行数不含未匹配行，文案点明未入库。
- **重解析有界**＝确认行不可选；选中集与 `retry_node_ids` 逐枚相等；批次号与上一批不同；422 回显照实。
- **完成口径单一**＝习题集转绿只由 `exercise.done`；`stage.done=false` 不误判、`stage.done=true` 不致假绿
  （习题书统计域零行）；教材三态判据零回归。
- **零改码面**＝8900 后端与本行同步为零 diff；8903 请求全指向 8900（网络面板核对）；屏上三枚禁词零命中。
- **门禁**＝前端 `npm run build`＋vitest（串行）＋`tsc -b`；根侧 `pytest tests -q`＋`tests/contract`＋
  `ruff check backend tests`，输出原文留档。

## 回滚

- **前端**＝撤分列与习题集视图即回到单框教材面；无库结构、无数据、无 8900 改动，回滚面只有代码一处。
- **已发批次**＝`gen_batch` 留在 AF 流水，撤屏不影响账面；不再发起即无新增写入。
- **文档**＝`kp-review-ui.md` 与 `api-contracts.md` 的随步条目可整节撤下，与前端同批。

## 关闭与归档

- 2026-11-07 关闭（用户裁决：「关为 Achieved 并归档壳」）。逐条对照台账行（ADR 0023）：
  - **S1** 书籍框按 `book.doc_kind` 带出种类徽章（教材／习题集），未声明种类不列并出「另有 N 本未声明种类」
    提示；当日用户令改判为「一框同列两类、种类作行尾徽章、一屏只选一本书」（`booksOf`／`pickAnyBook`），
    改判后空态与默认落位用例同步补齐。
  - **S2** 习题集视图＝左栏该书目录行＋中栏按父行题号序的题框，每框三段（`## 题目`／`## 解答`／`## 来源`），
    题包正文走既有 `GET …/narrative` 读腿、零新端点；状态三值中文常量表 `EXERCISE_STATUS_LABEL` 三对一
    （`complete`→「题解齐」／`problem_only`→「仅题面」／`source_missing`→「题面未取到」）。
  - **S3** 模式徽章（配套＝目标教材名，不在本课程时注明；独立＝本书）与未匹配面板条数／明细逐项取
    `exercise.unmatched`，标题点明「未入库」；未匹配零入库。
  - **S4** 勾选／全选只对未确认题框（`confirmed=1` 置灰并标「已人工确认」），payload 与选中集逐键相等、
    批次号由 8902 新发；三条屏侧拒绝零出网、422 原样回显；写腿真机已发（整本 `stage='exercise'` 批次
    `afkp-17c4df1b8d7a`）。
  - **S5** 习题集三态只由 `in_flight` 与 `exercise.done` 派生（不拿 `stage.done` 判），在飞期即使 AF 的
    `done=true` 也不认绿；b07 真机徽章「题目未齐」`data-done=false`、题框三值与未匹配面板在屏已核。
    门禁：前端 `tsc -b` 无输出、两枚测试 **193 passed**（store 112＋页面 81）、`npm run build`
    （`dist/index-BZi_e7Rh.js`）；根侧 `tests/contract` **94 passed**、`ruff check backend tests` 全绿；
    全量 `pytest tests -q` 本日复跑 **927 passed／2 failed**，红项全在 `tests/test_learn.py` 的排序与
    读数类用例（`test_qualitative_assess_records_learner_provenance_and_moves_cursor`、
    `test_due_review_pulls_next_step_before_the_cursor`、`test_point_units_project_confirmed_points_without_writing`、
    `test_mastery_lists_gate_states_and_degrades_without_practice`）——单文件 **61 passed**、逐轮红项漂移，
    且本轮零代码改动、工作树另含并行会话在飞的 `backend/qed_engine/api/learn.py` 等改动，不归本行；
    前次同一代码全量 **929 passed** 已留档。
- **遗留与移交**（均已有承载，不占本行判据）：整本读数随 [ARCH-028 W16](../../../plans/2026-09-23-local-model-stability-round.md)
  修复后重跑取回（83 行 draft 已按 8902 启动期归一 rejected，`in_flight` 归空）；「习题+答案」显示位待裁
  （种类／配套关系须从读面 `exercise.kind` 得知，书籍框候选只带 `doc_kind`）；章节总结口径与知识点正文
  截断预算归并行「内容解析」会话。
- 归档判定 **Retain**（第二种类三处独有判据——模式徽章、题框成对、未匹配披露——及其零改码透传面的事实
  取证不可再生），判据本体随 W7 晋升 `kp-review-ui.md`；壳归档 `docs/history/plans/2026-11/`。
