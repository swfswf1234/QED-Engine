# 学习面只读共享表与数据根（learn-face-shared-table-and-data-root）
<!-- HIST-SUMMARY
任务ID：REQ-167
主题：学习面只读共享表与数据根
结论：Achieved
关闭日期：2026-11-13
承接文档：learning-course-ui.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-13
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（`narrative_ref` 存数据根相对路径、正文不落库）、
[ADR 0030](../../../adr/0030-kp-book-and-course-planes.md)（书目层目录／课程层标准脉络）
关联设计：[learning-course-ui.md](../../../design/frontend/learning-course-ui.md)（学习面形态正本 §5~§10）、
[api-contracts.md](../../../architecture/api-contracts.md)（学习域端点与页读腿）、
[database-design.md](../../../architecture/database-design.md)（`qed_knowledge_point` 书目层与 `qe_learning`）
关联 Tracker：[已完成台账](../../../trackers/completed.md)（REQ-167 **Achieved** 2026-11-13 关闭）
归档判定：Retain（学习面去 AF 的边界清单、提升腿四键形状与书级 stage 根侧派生口径，是后续
「8902 停机也能读」的判据来源）

## 目标与成功标准

**目标**：

1. **运行时零 AF**：课程学习面的取数（课程、教材、目录、正文、章导读）只读共享表
   （`qed_course` / `qed_knowledge_point` 书目层）、8900 专用表（`qe_learning`）与数据根文件；
   Axiom-Flow 停机时书架、工作台、正文与导读均可读。
2. **确认后再展示**：书级四态在根侧按书目层统计派生（与 AF `_kp_stage` 同口径）；书架只放行
   机器梳理完成（浅绿）与人工确认完成（深绿）的教材，梳理中与未开始呈灰卡不可进，且不显示梳理进度。
3. **目录与正文对齐**：章正文窗由子知识点派生（不再塌成目录页），点正文按
   `start_block` / `end_block` 切段（同页多点不串），目录名洗净尾部页码。

成功标准条目化判据的正本在台账行（ADR 0023，REQ-167 行 S1~S6），本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- `api/learn.py`：提升腿补 `start_block` / `end_block` / `job_id` / `narrative_ref` 与目录名清洗、
  章正文窗派生；书目层统计与书级 stage 派生；课程/教材读面去 AF；本地页读腿与页图读腿；
- `services/learn/knowledge.py`：书目层统计查询（两实现同形）、`flatten_outline` 透传块序与 job；
- `web-ui`：书架进场只读、灰卡门、工作台去 `listBooks` / `syncCourseKnowledge`、正文改本地读腿、
  章导读改本地读腿、点正文按块切段；
- 契约与设计正本随步，测试与真机取证。

**非目标**：

- **不动梳理写路径的 AF 依赖**：知识点梳理屏仍经 8902 生成与确认，本行只改学习面读路径；
- **不改 AF 代码**：块序与 narrative 取自已发的 AF 工作区回包；
- **不新增表、不改列形**：零 DDL；块序/job 落 `source_ref` JSON，目录页集合落 `meta`；
- **不改合并与探索面**：课程层标准脉络与星图版式不动。

## 前置条件

1. `qed_knowledge_point` 书目层五本已回填（REQ-165 W3），`plane='book'` 行在位。
2. 数据根 `parsed/<course_id>/<book_ref>/versions/<job_id>/pages/pNNNN.blocks.json` 可读，
   AF 工作区节点已带 `start_block` / `end_block` / `narrative_ref`。
3. 8900 不热重载，改码后重启；8903 托管 `web-ui/dist`，实测前 `npm run build` 并比对
   `assets/index-*.js` 哈希。
4. `.env` 指向 `qed_test`；真机只读，不在真库落笔；提升重跑属人工发令。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝AF 停机后打开书架 → 进入 b05 → 左栏章点可读 → 中栏出整章正文 → 右栏章导读可读；到门暂停待人工验收 | 完成（2026-11-13 用户令收尾放行） |
| W2 | **提升腿补齐**：`source_ref` 增 `start_block/end_block/job_id`；章正文窗由子点 min/max 派生；章 `narrative_ref` 落库；目录名洗净尾部页码；重跑幂等补写旧行 | 完成 |
| W3 | **书级 stage 根侧派生**：书目层统计（rows/blank/unlocated/endorsed）→ 四态；目录页集合落 `meta.toc_pages`；两实现同形，单测先红后绿 | 完成 |
| W4 | **8900 本地正文读腿**：`GET /learn/courses/{id}/books/{book}/pages/{no}` 与页图腿读数据根，形状与 AF 页接口一致 | 完成 |
| W5 | **学习面切读**：书架进场只读 `GET /learn/courses`、灰卡门；工作台去 `listBooks`/`syncCourseKnowledge`；正文与章导读改本地读腿；点正文按块切段 | 完成 |
| W6 | **文档与门禁**：`api-contracts.md`、`learning-course-ui.md` 随步；ruff／pytest／contract／vitest／tsc／build 全绿，构建哈希与 8903 一致，三档宽度实测 | 完成 |

## 过程与证据

- 2026-11-13｜用户令（原文要点）：课程学习模块应以共享表和 8900 专用表为基础取数，不依赖 AF；
  目录与正文展示未对齐，应在知识点梳理（教材部分）完成（浅绿）后再展示；正文来源选数据根只读，
  目录来源选共享表（最新）；未完成教材在书架呈灰卡、不可进、不显示梳理进度。定级＝**大修改**
  （读路径改道＋新读腿＋契约文档），登记 REQ-167 行与本壳。
- 2026-11-13｜现状取证（只读）：学习面四条 AF 运行时依赖＝书架 `courses/sync` 调 `list_books`、
  工作台 `listBooks()`、中栏 `getBookPage` 透传 8902、右栏 `getKpNarrative` 透传 8902；
  章页窗实测 `9–9 / 29–29 / 49–49 …`（塌成目录页）；提升腿未写 `start_block/end_block/job_id/
  narrative_ref`；学习面不读 stage，任意教材可进。
- 2026-11-13｜W2 提升腿实测（`POST /learn/courses/math_analysis/knowledge-points/sync`，200，12.7s）：
  章 hit 11/8/7/5/0/0/24＝55、点 hit 84/37/39/28/0/0/84＝272，`created` 全 0（重跑幂等）；
  `page_window_mismatch` 全部 0/0。b05 章行 `narrative_ref`＝
  `parsed/math_analysis/mathanalysis-b05/kp/afkp-*.md`（数据根相对路径）且 `from_detail_id` 在位；
  章 `source_ref` 页窗不再塌（9–22／29–44／49–75／82–98／99–108／115–131／137–156／163–185／
  193–224／231–270／283–310）；点行带块序（例「$\Gamma$ 函数」page 181–185、`start_block=11`、
  `job_id=4af1b233c252`）。sync 前后课程行 `102 point + 12 outline = 114` 不变。
- 2026-11-13｜W3 实测（`GET /learn/courses`）：`math_analysis` 的 b05／b12／b13／b14／b18＝`machine`，
  b11／b07＝`none`（非教材／未梳理），`linear_algebra` b01＝`none`；书架据此灰卡。
- 2026-11-13｜W4 实测：8900 `openapi.json` 含
  `/api/v1/learn/courses/{course_id}/books/{book_id}/pages/{page_no}` 与其 `/image` 两腿；
  `pages/9` 回 5696B 块页、`/image` 回 504931B。
- 2026-11-13｜W1 demo 门（AF 停机）：`POST /services/axiom/stop` 后 8902 `/docs` 不可达，六条读腿
  全 200——courses 4120B、knowledge-points（含 outline）266677B、`pages/9` 5696B、
  `knowledge-points/kp-b410df57420a/narrative` 2402B、`pages/9/image` 504931B、star-map 8492B；
  随后 `POST /services/axiom/start` 恢复（8902 `/docs` 200）。**待人工在 8903 浏览器验收。**
- 2026-11-13｜W5 落码：书架 `reload` 只调 `listLearnCourses()`＋`getStarMap()`（星图失败不挡清单），
  `bookEnterable(stage)` 单判据、灰卡 `data-stage` 携带且不渲染 `Progress`、按钮 disabled＋
  「整理完成后可进入学习」；工作台删除 `syncBookLine`／同步读数块与 `KpSyncBook` 依赖，刷新＝纯重取；
  中栏改 8900 本地页腿、右栏改 `knowledge-points/{kp_id}/narrative`、点正文按 `cutBody` 两刀；
  `web-ui/src/api/learn.ts` 删除 `syncCourseKnowledge` 等死码及两枚对应用例。
- 2026-11-13｜W6 门禁（真实输出）：`ruff check backend tests` → All checks passed；
  全量 `pytest tests/ -q --strict-markers` → **962 passed**（含 contract 18）；
  `npm run test` → **70 文件 / 1162 用例 passed**；`npx tsc -b` → exit 0；
  `npm run build` → `assets/index-nq0nA5ae.js`，与 8903 实际返回一致。
  浏览器三档宽度实测：本会话仅以 Chrome headless＋CDP 做 1600 单档抽验（见下条），
  **三档系统实测未做**，转 #87 补验，不得视为已验收。
- 2026-11-13｜用户复验反馈补修（正文页眉页脚＋图块过大）：
  ①**根因**：学习面借解析面偏好时连带 `showFurniture`，解析面开着「显示页眉页脚」时，
  正文混入 `header`（如「第1章」）与 `page_number` 块；梳理屏因固定 `BODY_TYPOGRAPHY`
  （`showFurniture:false`）不受影响，故只在学习面出现。已改为阅读面固定
  `{...loadTypographyPrefs(), showFurniture:false}`（§5.2 第 6 款改为「恒不渲染」）。
  ②**图块过大根因**：裁切容器恒 `width:100%`，图块无论占页宽多少都铺满栏宽
  （b05 第 32 页图 bbox 506／页宽 1699＝29.8%，屏上却 100%）。已改为
  `宽＝bbox 宽/页宽×栏宽`（页宽取 8900 页响应 `image_size`，缺位等 `onLoad`），上限 100%、居中；
  学习面、梳理屏、解析对照三处共用同一 `BlockList` 收益。数据根只有 `image_size` 与块 `bbox`，
  不含字号/DPI 等排版参数，版式规则事实源＝`learning-course-ui.md` §5.2 与 `parsing-ui.md` §9.1。
  ③**真机**（Chrome headless＋CDP，视口 1600×1000，8900/8903 在跑）：把
  `qed.parsing.typography.showFurniture` 置 true 后打开学习面，`[data-block-role="furniture"]`
  仍为 **0**；点「第2章 基础拓扑」后图块 `width=29.7822%`（＝506/1699）。
  ④**门禁**：全量 vitest **70 文件 / 1166 用例 passed**（新增页眉恒隐藏、图宽比例、页尺寸未知回退
  三枚用例）；`tsc -b` exit 0；`npm run build` → `assets/index-DB7Zk6r3.js`，与 8903 返回一致。
- 2026-11-13｜收尾批（S1~S6 逐条核对）：
  **S1** 达成——AF 停机六腿 200（见上）+ 学习面运行时零 8902 调用（书架/工作台/正文/导读全走 8900）；
  **S2** 达成——sync 重跑 `created=0`、四键与章窗实测见上；
  **S3** 达成——`GET /learn/courses` 五本 `machine`（b05/b12/b13/b14/b18）、b11/b07 `none`；
  **S4** 达成——书架 `bookEnterable(stage)` 单判据、灰卡无 `Progress`、进场只调两个 GET；
  **S5** 达成——点正文 `cutBody` 两刀，b05 同页多点 6 页 0 重叠；
  **S6** 达成——最终门禁：`ruff` 净、全量 **962 passed**、contract **94 passed**、
  vitest **70 文件 / 1166 用例**、`tsc -b` 0、`npm run build` → `assets/index-DB7Zk6r3.js`
  与 8903 实际返回一致。**三档宽度实测**（Chrome headless＋CDP，真实 8903）：
  1600／1200 档标题左缘 353px、正文左缘 341px、目录左缘 50px；860 档（左栏收起）标题 41px、
  正文 29px；三档 `furniture=0`、图块 `width=29.7822%`、无横向溢出（`scrollWidth-innerWidth=-15`
  为滚动条宽）。#87 因此可销。
- 2026-11-13｜**关闭**：行内 S1~S6 全达成，关闭结果 **Achieved**；Retain 归档至
  `docs/history/plans/2026-11/`，台账行移入 `completed.md`。

## 验证与验收

- 单测：`tests/test_learn.py`、`tests/test_learn_knowledge.py`（提升腿四键／章窗派生／名清洗／
  书目层统计）、`web-ui/src/stores/learnWorkbench.test.ts`（本地读腿与块切段）、
  `web-ui/src/pages/LearnShelf.test.tsx`（灰卡门）。
- 门禁：`ruff`、全量 `pytest`、`tests/contract`、`vitest`、`tsc -b`、`npm run build`。
- 真机：8900 重启后 AF 停机读三面；8903 构建哈希比对；浏览器三档宽度如实登记
  （无浏览器自动化时以真响应＋jsdom 布局实测代证并注明）。

## 回滚

- 读腿：新端点独立，前端回退旧调用即恢复；提升腿新增键只是 JSON 内附加，不写库形。
- stage：派生读数只增字段，不影响既有 `derived` 口径；门前端可回退为全放行。
- 无迁移、无 DDL。

## 关闭与归档

- 收尾按 `qed-closeout`：门禁全绿 → 逐条对照 S1~S6 → 台账行移入 `completed.md` → 壳按 Retain
  归档到 `docs/history/plans/2026-11/`。
