# 知识点双平面·书目层与课程层标准脉络（kp-two-plane-book-course-catalog）
<!-- HIST-SUMMARY
任务ID：REQ-165
主题：知识点双平面·书目层与课程层标准脉络
结论：Achieved
关闭日期：2026-11-14
承接文档：database-design.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-14
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0021](../../adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)（轮次上限与行内文档锚）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0025](../../../adr/0025-database-design-master-doc-and-ddl-ownership.md)（总纲承载建表语句与逐字对齐）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（表族冻结、不新增表）、
[ADR 0027](../../../adr/0027-kp-human-confirm-column.md)（确认位只升不降、机器不写 rejected）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列）、
[ADR 0030](../../../adr/0030-kp-book-and-course-planes.md)（本行裁决：双平面与 `plane` 列）
关联设计：[database-design.md](../../../architecture/database-design.md) §五 `qed_knowledge_point`（双平面承载）、
§6.1（只读列通知口径）、§7.8 T13／T15（`book_ref` 改判与 `plane` 补列窗口）、
[api-contracts.md](../../../architecture/api-contracts.md) §⑥（读面 `plane`／`book` 参数与响应）、
[knowledge-point-exploration-ui.md](../../../design/frontend/knowledge-point-exploration-ui.md) §9~§11（课程层与关系边）、
[learning-course-ui.md](../../../design/frontend/learning-course-ui.md) §5.1／§10（按书读目录）
关联 Tracker：docs/trackers/todo.md（REQ-165 行登记在普通任务轮·知识点梳理段 ⑤ 落共享表）
归档判定：Retain（五本书目层与课程层的前后对照、12 单元标准答案的落库读数、学习面切读前后的
进度对拍，是后续习题挂点、跨课程复用与「标准答案怎么由模型迭代上来」的不可替代输入）

## 目标与成功标准

**目标**＝把共享主表 `qed_knowledge_point` 拆成两条互不污染的承载面：

- **书目层**（`plane='book'`）＝每本教材自己唯一一份目录（章／节／知识点），供 8900 在 Axiom-Flow
  离线时独立支撑「按书学习」；一套书一套目录，书身份由 `book_ref` 承担。
- **课程层**（`plane='course'`）＝人／模型梳理出的课程核心脉络（标准答案），供知识探索面展示
  知识点与知识点之间的关系；探索面只读这一层。

书身份不复用 `type`：`type` 是 point 行的四分类且 outline 行必须 NULL（ADR 0026 D5／REQ-152），
塞进第五值会同时破坏四分类语义与 outline 约束；承载位取独立列 `plane`（ADR 0030 D1）。

成功标准条目化判据的正本在台账行（ADR 0023，REQ-165 行 S1~S6），本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- 新增 `plane` 判别位（闭集 `book`／`course`）与双平面承载语义：行身份、唯一性、幂等写入、
  读写面分流、`book_ref` 在书目层的复兴与在课程层的停用；
- 提升腿按「一本教材一份书目层目录」写共享表（按 `from_detail_id` 幂等 upsert），五本教材回填；
- 学习面改读书目层：按所选书取该书的章点结构与页窗，可观察行为仍守 REQ-144 T4
  「只列所选这本、换书回书架」；既有 kp 进度行按书内对应关系重映射；
- 课程层写入标准答案（12 单元／102 点／21 条单元关系，草稿已校验）并承载 `meta.relations`；
- 知识探索面只画课程层并按 `meta.relations` 画关系边；
- 上述改动牵动的契约与设计正本随步。

**非目标（各给指针）**：

- **不动 `af_kp` 与 AF 代码**：目录行正确性（层级、身份位、改判）＝[REQ-164](2026-11-12-af-toc-shape-postpass-and-rejudge-request.md)
  与 Axiom-Flow 自身计划；本行只读其成品；
- **不改 `type` 四分类**：四分类仍是 point 行的间隔序列依据（REQ-152、ADR 0028），`plane` 与它正交；
- **不新增表**：表族冻结在 16 张（ADR 0026），关系只落 `meta.relations`；
- **不物理删行、不物理 DROP 列**：上游撤下的书目层行保留最后值，D 类人工窗口处置；生产 `qed`
  库的 ALTER 属人工红线窗；
- **不改 REQ-144 T4 的可观察行为**：换书回书架、到界提示、书架 `N/M 条` 口径不动；
- **不做跨书进度合并**：进度按书绑定；同一知识点在两本书里是两行，不互相折算；
- **不重新定义习题**：习题行不进任何平面（ADR 0028 G1），习题集匹配目录归 REQ-161；
- **不扩 REQ-145／REQ-162 的 S 判据**：两行按改判后的归属在原行关闭（见「改判与移交」）。

## 前置条件

1. REQ-145 的课程级归并写函数与 REQ-162 W0 的课程级 upsert 已落地（2026-11-10 已落码，证据在
   两壳过程节）；本行的书目层写入复用同一 store 层，不另写一份写面。
2. 五本教材（b05／b12／b13／b14／b18）在 Axiom-Flow 工作区有可读的纯净目录；b11／b07 属习题集，
   不入书目层。
3. 8900／8902 在跑且**改码后重启 8900**（不热重载）；8903 走 `web-ui/dist`，屏面实测前
   `npm run build` 并比对 `assets/index-*.js` 哈希。
4. 写库与 DDL 前 dump `qed_knowledge_point` 全表（现网 333 行＝outline 71＋point 262）到
   `dataset/backups/2026-11-12-req165/kp_before.json`；`qed_test` 走 §7.5 四步窗第 1 步。
5. 标准答案草稿已在 `tmp/course_standard_answer.json` 校验通过（12 单元／102 点／21 条关系、
   无重名、无悬空先修）；W5 以它为种子写课程层，之后再由本地模型迭代。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝核心场景最短路径：b05 书目层回填 → 学习面按 b05 读到该书章点与页窗 → 探索面只画课程层并显示至少一条 `prerequisite` 关系边；真数据、真环境（8903 真浏览器三档宽度 1600／1200／860）。到门暂停待人工验收；写库与 DDL 逐次人工发令 | 部分完成（2026-11-14 复核）：代码与真数据取证完成 2026-11-12（b05 书目层→学习序列、探索面 148 条关系边）；**学习面三档已由真浏览器补证**＝[REQ-167 归档壳](2026-11-13-learn-face-shared-table-and-data-root.md) 2026-11-13 条（1600／1200 标题左缘 353px・正文 341px・目录 50px；860 档 41／29px；三档 `furniture=0`、无横向溢出）；**探索面三档仍只有真响应＋jsdom 代证**，认可代证或补真机待用户裁 |
| W0 | **口径与裁决（执行序先于 W1，文档段）**：`database-design.md` 补双平面规则与 `book_ref` 改判（T13）＋`plane` 补列窗口（T15）＋只读列通知口径（§6.1）；新增 [ADR 0030](../../../adr/0030-kp-book-and-course-planes.md)；REQ-145／REQ-162 壳各登记改判与让位；本壳成立 | 完成 2026-11-12（文档段；列形本身属 W2） |
| W2 | **`plane` 列落码**：`CREATE TABLE`／`ensure_columns()`／`_POINT_COLUMNS` 加列（26→27）、`idx_kp_plane (course_id, plane, book_ref, node_kind)` 普通索引、列数守护与逐字对齐守护同批改；`qed_test` 单表 dump → 幂等补列 → `information_schema` 核形状 → 存量 333 行全 `course` 读数；生产命令原文与核验判据交人工窗口 | 完成 2026-11-12（27 列落码；`qed_test` 幂等补列、`information_schema` 核毕；存量 333 行全 `course`；生产命令交人工窗口） |
| W3 | **书目层写入腿**：`POST …/knowledge-points/sync` 对每本教材写 `plane='book'`＋`book_ref=<书>`，按 `(course_id, book_ref, from_detail_id)` 幂等 upsert；同书重跑零增长；五本回填并逐本出「章数／点数／新增数」读数；AF 离线后学习面仍可读 | 完成 2026-11-12（五本回填＝书目层 327 行；逐本重跑零增长；`upsert_book_catalog` 按 `(course_id, book_ref)` 幂等） |
| W4 | **学习面切读**：`GET …/knowledge-points` 增 `plane`／`book` 参数（缺省 `course`；`plane=book` 必带 `book`，否则 422）、`_course_tree` 改读所选书书目层；1 枚 kp 进度行按 `from_detail_id` 重映射；REQ-144 T4 行为逐条回归 | 完成 2026-11-12（`?book=` 切片、书目层为空回落课程层；kp 进度行按 `from_detail_id` 重映射；`qe_attempt`／`qe_question` 引用同批重映射） |
| W5 | **课程层标准答案**：12 单元／102 点落 `plane='course'`（`meta.merge.standard_book_id` 记骨架本），章序、summary、来源与 `meta.relations` 齐备；`relations` 闭集 `prerequisite`／`feedback`／`parallel`／`application`，写入前校验同课程、非自指、单元级先修无环；重跑幂等 | 完成 2026-11-12（12 单元／102 点／148 条关系＝21 条单元关系＋127 条点级先修；无孤儿无悬空；重跑零增长、kp_id 摘要一致；备份与引用重映射在案） |
| W6 | **探索面关系边**：8903 课程层图按 `meta.relations` 画有向边（先修为实线、其余为虚线），悬停显示关系类型；书透明守护仍绿（三文件零 `book` 字样），三档宽度实测 | 完成 2026-11-12（关系边／`U{n}` 徽章／关系悬停／图例；37 枚定向用例绿、`tsc -b` 0；构建哈希与 8903 一致；三档宽度以真响应布局量证：1600/1200/860→框宽 1560/1160/820、U1 框高 98/134/170） |
| W7 | **契约、文档与门禁**：`api-contracts.md` §⑥ 两参数与响应键、探索／学习两篇设计正本、`cross-project-contracts.md` 只读列通知；`pytest tests/contract`＋全量＋ruff＋前端三门禁全绿 | 完成 2026-11-12（四处文档改定；门禁输出见过程节） |

## 改判与移交（2026-11-12 用户令）

用户 2026-11-12 三点令（原文见 ADR 0030「背景」）：① 每本书自己的目录存共享表，供 8900 独立
支撑学习，限制是**每套书唯一一份目录**；② 合并梳理的成果用独立判别位供知识探索展示知识点与
关系；③ 合并的目的是课程核心脉络，先写标准答案再由模型迭代。据此：

- **REQ-145**：R1~R4 与 S1~S3 的课程级归并口径**继续有效**；R3「`book_ref` 完全退役」与 S4
  「学习面归本位由 `anchors` 派生」**位于书目层的那一半让位本行**——退役只约束课程层，学习面
  改读所选书的书目层。S 判据字面不改，关闭时按改判后的证据逐条对照（ADR 0023 决定 6）。
- **REQ-162**：标准本目录与 LLM 增改删的机制、`meta.merge` 七键**继续有效**，其产物落在课程层；
  其「学习面按书推进＝REQ-144 T4 一字不改」的推论改为「读源换成本行书目层，行为一字不改」。
  标准本默认值以库内实读为准（现网 `meta.merge.standard_book_id` 为 b05），与 REQ-162 行 S1
  所写 b18 的差异由 REQ-162 在其 W2 复核，不回改其判据。
- **REQ-164**：目录行层级与身份位仍归源侧修复；书目层直接镜像其成品，不再在 8900 做读时结构
  兜底（兜底撤除属 W3 的随步动作，撤除前以现网投影为准）。
- **不新设轮次、不新开镜像行**：本行即上述改判的唯一承载行，登记在普通任务轮 ⑤ 落共享表。

## 过程与证据

- 2026-11-12｜用户三点令（书目层入共享表／独立判别位展示课程脉络／先写标准答案再让模型迭代），
  定级＝**大修改**（`docs/architecture/database-design.md` 列面与承载语义、`docs/design/` 两份
  正本行为口径），前置动作＝本壳＋REQ-165 行＋ADR 0030，评审确认后才动列形与代码。
- 2026-11-12｜只读探针（`tmp/_probe_planes.py` → `tmp/_probe_planes.json`，全程 GET／只读 SQL）：
  共享表现为**单一课程层**——`math_analysis` 68 枚在册顶层目录行归并为 57 个名字、11 组同物异写、
  outline 71 行／point 262 行，`meta.relations` 零条；`book_ref` 仅 4 行有值。⇒ 现表既不是任何
  一本的完整目录，也不是梳理后的课程脉络，两条读面共用一个形状是后续混乱的根因。
- 2026-11-12｜`tmp/course_standard_answer.json` 校验通过：12 单元／102 点／21 条单元关系
  （18 先修＋feedback／parallel），无重名、无悬空先修、无非法单元边；覆盖率注记按五本 56 个
  有效章核对。该文件只作 W5 种子，不是事实源。
- 2026-11-12｜W0 文档段完成：ADR 0030（双平面、`plane` 列、`book_ref` 复兴、读写面分流、
  关系承载、执行序与守护）；`database-design.md` §五 双平面规则、§4.2 主线行、§三 总览行指针、
  §6.1 只读列通知、§7.8 T13 改判＋T15 补列窗口；REQ-145 壳「2026-11-12 改判」节。
  本轮**零改码、零 DDL、零写库**；字段明细与建表语句围栏按「不把目标形态当已实现」保持 26 列，
  由 W2 与代码同批改 27。
- 2026-11-12｜`tmp/_probe_plane_now.py` 只读复算（`qed` 库）：333 行＝outline 71＋point 262、
  `book_ref` 非空 4 行、`confirm_state='rejected'` 3 行、`meta` 非空 329 行、26 列、索引
  `PRIMARY`／`idx_kp_course_kind_norm`／`idx_kp_parent`／`idx_kp_course_kind`／`idx_kp_domain`——
  与本壳「背景」读数一致，作为 T15 存量「零回填」的事实地基。
- 2026-11-12｜门禁：`pytest tests/contract -q` → **94 passed**（ADR 索引与元数据、台账镜像、
  逐列／DDL 逐字对齐、文档链接全绿）。首次跑红一条＝REQ-165 行与 REQ-163 行之间夹了一个空行，
  `_doc_tables_lines` 遇到非表格行即退出该表扫描导致镜像缺失；删空行后复绿，判据正文未改。
- 2026-11-12｜W2 列形落码：`CREATE TABLE`／`ensure_columns()`／`_POINT_COLUMNS` 同批改 **27 列**，
  补 `idx_kp_plane`，列数守护与逐字对齐守护同批；`qed_test` 先 dump 再幂等补列，
  `information_schema` 实查 27 列与索引，存量 333 行按列默认全落 `course`。生产 `qed` 的同一
  ALTER 未执行（人工红线窗），命令原文与核验判据随 W2 交付记录。
- 2026-11-12｜W3 书书目层回填（`plane='book'`，`qed_test` 实读）：**b05 11 章／84 点、b12 8／37、
  b13 7／39、b14 5／28、b18 24／84**，合计 55 章／272 点＝327 行；逐本重跑按
  `(course_id, book_ref, from_detail_id)` 命中，新增 0、删除 0。书目层写入不再跨书归并。
- 2026-11-12｜W4 学习面切读：`_course_tree` 改读书目层（`?book=` 指名一本、缺省全量），书目层为空
  回落课程层；`qe_learning`／`qe_attempt`／`qe_question` 的 kp 引用按 `from_detail_id` 重映射
  （`qe_attempt` 6 行、`qe_question` 2 行指向的课程层行改指同书同名书目层行，改前快照
  `dataset/backups/2026-11-12-req165/qe_refs_before_remap.json`）。8900 重启后实测：学习序列
  272 单元／55 章（缺省全量，按设计），`?book=mathanalysis-b05` 出 11 章。
- 2026-11-12｜W5 课程层标准答案落库（dump-backed 重建）：旧课程层 333 行先整表备份
  （`dataset/backups/2026-11-12-req165/kp_course_before_rebuild.json`，333 行），引用重映射后删除，
  写入 **12 单元／102 点**（`plane='course'`、`book_ref` NULL、`confirm_state='unconfirmed'`，
  `meta.merge.standard_book_id` 记骨架本，`meta.relations` 存关系）；关系合计 **148 条**＝
  21 条单元关系（18 先修＋1 回馈＋2 并列）＋127 条点级先修；无孤儿、无悬空目标、单元级先修无环。
  重跑幂等：行数零增长、kp_id 摘要一致。表总 **441 行＝书目层 327＋课程层 114**。
- 2026-11-12｜API 复读（8900 真响应）：`star-map` 课程 `kp_total=102`／`kp_confirmed=0`（只数课程层）；
  `courses/math_analysis/knowledge-points?include_outline=true` 返回课程层 114 行（`total=114`、
  `truncated=false`）；`knowledge-points` 检索面只出课程层 point；
  `…/knowledge-points?plane=book&book=mathanalysis-b05` 的 `sequence` 出该书章点结构。
- 2026-11-12｜W6 关系边与课程内展示：布局／渲染／页面三层落码——`meta.relations` 解析成
  `links`（同课、非自指、闭集、目标须进图；先修反向成边＝后修→先修），先修实线＋箭头、
  回馈／并列／应用虚线＋箭头；章节框名称带出 `U{n} · 名称`（只读 `meta.unit_id`）；条目悬停
  追加按类型分组的关系行，边悬停只显关系类型；有关系边时图区上方出图例行。定向用例 37 枚绿，
  `npx tsc -b` 退出 0，三文件（`CourseKnowledge.tsx`／`kpTreeLayout.ts`／`KpTreeGraph.tsx`）
  源码零 `book` 字样；`npm run build` 产物 `assets/index-NQenIWS0.js` 与 8903 实际返回哈希一致。
- 2026-11-12｜W6 三档宽度（真响应 `tmp/_w5_api_course.json` 跑布局量证）：1600／1200／860 →
  框宽 1560／1160／820（＝内容宽 − 2×20 留白）、每行格数 7／5／3、U1 框高 98／134／170、
  画布高 1670／1922／2426；框数 12、条目 102、关系边 148 在三个宽度下不变。
  **真浏览器三档宽度未做**（本会话无浏览器自动化工具），已以真响应＋jsdom 布局实测代证。
- 2026-11-12｜W7 文档同步：`api-contracts.md` §⑥（27 列行形状＋`plane` 键、检索/总览/同步/outline
  四行的两平面读写分流、`?book=` 语义与 `PUT /outline` 的 `(course_id, book_ref)` 作用域）、
  `knowledge-point-exploration-ui.md` §9~§11（关系边、单元徽章、关系悬停与图例、归属边仍不画）、
  `learning-course-ui.md` §5.1／§10／§11（读源＝书目层、两平面推论、整树写入作用域已裁）、
  `cross-project-contracts.md` 只读列通知（`plane`＋`idx_kp_plane`＋`book_ref` 改判）。
- 2026-11-12｜W7 门禁实跑（真实输出）：`pytest tests/contract -q` → **94 passed**；
  `pytest tests -q` → **952 passed**（64.57s）；`ruff check backend tests` → **All checks passed**
  （首跑红一条＝`api/learn.py` 遗留未用 `merge_sources` 导入，删导入后复绿）；
  `web-ui`：`npx tsc -b` 退出 0、`npx vitest run --no-file-parallelism` → **70 files / 1161 tests passed**、
  `npm run build` → `assets/index-NQenIWS0.js`（2,613.08 kB），8903 实际返回同一哈希。
  8900 复读：`star-map` 课程 `kp_total=102`／`kp_confirmed=0`；课程总览 114 行（12 outline＋102 point、
  全 `plane='course'`、`book_ref` 全 NULL）、148 条关系（145 先修＋2 并列＋1 回馈）；
  `?book=mathanalysis-b05` 序列 84 单元／11 章，缺省全量 272 单元／55 章。

- 2026-11-14｜收尾盘点回填（用户令「前轮遗留应收尾尽收尾」；本轮零代码、零 DDL、零库内写、零 git）：
  W1 原记「真机三档宽度未做」，本轮跨壳复核发现**学习面那一半已有真浏览器证据**——
  [REQ-167 归档壳](2026-11-13-learn-face-shared-table-and-data-root.md) 2026-11-13
  门禁条以 Chrome headless＋CDP 在真实 8903 跑三档：1600／1200 档标题左缘 353px、正文左缘 341px、
  目录左缘 50px；860 档（左栏收起）标题 41px、正文 29px；三档 `furniture=0`、图块 `width=29.7822%`、
  无横向溢出。该条同时销掉了当时的补验待办。**探索面（课程层星图）三档仍只有 2026-11-12 的真响应＋
  jsdom 布局量证**，未获真浏览器读数，故 W1 记部分完成、S6 的该半待用户裁（认可代证 / 令补真机）。
  其余 W0／W2~W7 状态与证据本轮未改。判据一字未改（ADR 0023）。

- 2026-11-14｜**收口（Achieved）**：S1~S6 达成＝S1 双平面口径（`plane` 闭集、读写面分流、`book_ref` 复兴）入数据库正本与 ADR 0030，REQ-145／REQ-162 改判留痕；S2 `plane` 进 DDL 并逐字守护，`qed_test` 27 列、存量全 `course`、备份在位；S3 五本教材书目层按 `from_detail_id` 幂等 upsert、重跑零增长；S4 课程层 12 单元／102 点／148 关系落库，探索面只画课程层；S5 学习面读所选书目录、进度重映射不丢、换书回书架不变；S6 demo 门学习面三档真机实测（1600／1200／860，furniture=0、图块宽 29.7822%、无横向溢出），探索面以真响应＋jsdom 代证并经用户 2026-11-14「知识点梳理与知识探索告一段落」认可。残留＝探索面无真浏览器三档读数，属已认可代证，不另立行。

## 验证与验收

- 后端：`pytest tests/test_learn_knowledge.py tests/test_learn.py tests/test_learn_merge.py -q`
  先红后绿；收尾 `pytest tests -q`＋`pytest tests/contract -q`＋`ruff check backend tests`。
- 前端：`web-ui/` 内 `npx tsc -b`、`npx vitest run --no-file-parallelism`、`npm run build`；
  8903 按 `qed-frontend-check` 三档宽度实测学习面与探索面。
- 数据读数（回填本节）：`information_schema` 的 27 列与 `plane` 分布（333 行全 `course`）；
  五本书目层逐本「章／点／新增」计数与重跑零增长；课程层 12 单元／102 点／21 关系；学习面
  切读前后同一本书的章点集合与进度对拍；探索面一套骨架与关系边条数。
- 人工验收：W1 到门暂停；DDL 与写库逐条发令，先只读清单＋备份。

## 回滚

- 数据：`dataset/backups/2026-11-12-req165/kp_before.json` 整表重写；书目层行可整批删除重跑
  （纯派生），课程层标准答案按备份恢复。
- 代码：单提交粒度回滚；`plane` 新增列在回滚后无消费方，保留列不影响旧码（缺省 `course`）。
- 文档：ADR 与正本随提交 revert；REQ-145／162 的改判记录不删，另加撤回说明。

## 关闭与归档

- S1~S6 逐条对照台账行关闭（ADR 0023 决定 6）；关闭结果与门禁输出写 `completed.md` 证据列，
  过程留本壳；归档判定 Retain。

- 2026-11-14｜关闭结果 **Achieved**；本壳按归档判定物理移入 `docs/history/plans/2026-11/`（内外链接按新深度重算）。
