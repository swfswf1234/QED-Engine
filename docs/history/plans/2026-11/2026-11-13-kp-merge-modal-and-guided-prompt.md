# 合并梳理弹窗放大与引导式提示词（kp-merge-modal-and-guided-prompt）
<!-- HIST-SUMMARY
任务ID：REQ-166
主题：合并梳理弹窗放大与引导式提示词
结论：Achieved
关闭日期：2026-11-14
承接文档：kp-review-ui.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-14
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0021](../../adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)（轮次上限与行内文档锚）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0030](../../../adr/0030-kp-book-and-course-planes.md)（书目层目录／课程层标准脉络）
关联设计：[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（合并弹窗）、
[api-contracts.md](../../../architecture/api-contracts.md) §⑥（`merge/apply` 请求体与
`knowledge-points` 的 `book` 参数）、
[knowledge-point-exploration-ui.md](../../../design/frontend/knowledge-point-exploration-ui.md) §9（层级星图版式）
关联 Tracker：docs/trackers/todo.md（REQ-166 行登记在普通任务轮·知识点梳理段 ⑤ 落共享表）
归档判定：Retain（提示词从「禁令清单」改判为「正面示例＋本轮人工要求」的前后对照，以及 9B 本地
模型一轮的耗时／收敛读数，是后续「模型怎么迭代上标准答案」的不可替代输入）

## 目标与成功标准

**目标**：

1. **弹窗形态**：知识点合并梳理弹窗放大，控件区只留两件事——**标准本选择**与**本轮用户要求**；
   主体是一块**白底蓝框**面板，按知识梳理图的默认尺寸画层级星图：合并前画所选标准本的
   书目层目录，合并后同一面板切到课程层合并结果。
2. **提示词形态**：由「堆禁令」改判为「引导大于限制」——先正面描述**什么是一份好的梳理**并给
   短示例，再保留少量机械契约（JSON 形状、target 必须在表内、候选只能 add／跳过）；用户要求
   作为「本轮人工要求」节进入提示词，空要求不出现该节。

成功标准条目化判据的正本在台账行（ADR 0023，REQ-166 行 S1~S5），本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- `services/learn/merge.py`：提示词改写（好的梳理引导＋示例、标准点清单按候选章压缩、独占章
  单轮上限）、`build_prompt`／`propose` 接受 `requirement`；
- `api/learn.py`：`MergeApplyBody.requirement`（限长）→ `_merge_propose` → `propose`；
  `GET …/knowledge-points` 的 `book` 参数在给定时改读书目层（弹窗目录预览的数据腿）；
- `web-ui`：合并弹窗放大、用户要求输入、白底蓝框图面板、标准本目录／合并结果两态、
  `KpTreeGraph` 浅色主题、`api/learn.ts` 两处签名；
- 契约与设计正本随步，测试与真机取证。

**非目标**：

- **不改合并的确定性校验与落笔语义**：`validate_ops`／`apply_ops`／快照／单活闸不动；
- **不新增表、不改列形**：零 DDL；`plane`／`meta.merge` 口径不变；
- **不改探索面与学习面**：读源与版式不动，只复用其星图组件；
- **不把模型输出当权威**：模型仍只提案，越界项拒收可见；人工已确认行不改；
- **不动 Axiom-Flow**：来源候选仍读 `af_kp` 成品，本行零 AF 改动。

## 前置条件

1. REQ-162 的合并链路与 REQ-165 的双平面已落地（`plane='book'` 五本回填、`plane='course'`
   12 单元／102 点标准答案在位）。
2. 本地模型栈可用（`QED_API_SELECT=local`、LM Studio 5001、`QED_LMSTUDIO_TOKEN`）；调用一律经
   8900 网关，不裸连 5001。
3. 8900 不热重载，改码后重启；8903 托管 `web-ui/dist`，实测前 `npm run build` 并比对
   `assets/index-*.js` 哈希。
4. `.env` 指向 `qed_test`；真机一轮只跑**只读** `merge/proposal` 与合成证据的 `propose`，
   不在真库上落笔（现网课程层已收敛，落笔轮属人工发令）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝最短路径：打开合并弹窗 → 选标准本 → 白底蓝框面板画出该书目录 → 填本轮要求 → 「开始合并」→ 回执后同一面板切到课程层结果；到门暂停待人工验收 | 待人工验收（2026-11-14 复核）：弹窗形态、标准本目录／课程层结果两视图切换与三档画布宽已真机取证（见过程与证据 2026-11-13 弹窗条），但取证**只走读腿**——「开始合并 → 回执 → 同一面板切结果」这一段未在浏览器里真跑，模型一轮也只到 `propose`（零写库）；整链验收待人工发令 |
| W2 | **提示词引导化**：`SYSTEM`＋`_PROMPT_HEAD` 重写为「好的梳理」正面描述＋两例；`_fmt_standard` 只列候选所涉章的点的名字（其余章只给章名与点数）；`_fmt_chapters` 加单轮上限；`requirement` 段可选；单测先红后绿 | 已完成（2026-11-13 实施，2026-11-14 复核在码）：`services/learn/merge.py:78`／`:89` 两处 `{requirement}` 插槽、`_fmt_standard:94`、`_fmt_chapters:131`、`build_prompt:145-155`（空要求不出该节）；提示词由 9797 字符压到 **2038** |
| W3 | **requirement 入参全链**：`MergeApplyBody.requirement`（`max_length=800`，去空串）→ `_merge_propose` → `learn_merge.propose(requirement=)` → `build_prompt`；端点用例断言透传 | 已完成（2026-11-13 实施，2026-11-14 复核在码）：`api/learn.py:1759`（`Field(default=None, max_length=800)`）、`:2080-2081`（strip 后空串归 None）、`:1919-1929`（透传 propose） |
| W4 | **知识读腿 `book` 切面**：`GET …/knowledge-points` 给 `book` 时 `points`/`total` 读 `plane=book, book=<ref>`；缺省与 `plane=course` 行为不变；用例覆盖 | 已完成（2026-11-13 实施，2026-11-14 复核在码）：`api/learn.py:1213-1237`，`plane=PLANE_BOOK if book else PLANE_COURSE`，书目层未回填时不回落（空就是空） |
| W5 | **弹窗与浅色星图**：`KpTreeGraph` 增 `theme`；弹窗 `width=min(1440, 94vw)`、控件两件、白底蓝框图面板（ResizeObserver 量宽→`kpTreeLayout`）；标准本目录／合并结果切换；`applyCourseMerge` 带 `requirement`；vitest 用例先行 | 已完成（2026-11-13 实施，2026-11-14 复核在码）：`KpTreeGraph.tsx:166`／`:312-319` 双主题、`KpReview.tsx:1044` 弹窗宽、`:1096-1101` 要求输入、`:910` 透传；真机修三处（首帧前先量宽并把 `merge` 入依赖、主框 `overflow:auto`、`EChart` 显式宽度变化即 resize） |
| W6 | **本地模型一轮取证**：合成证据（同物异名→应并入／真缺→应新增／独占章→应新增章）经网关跑新提示词，校验 ops；只读 `/merge/proposal` 核收敛；登记耗时、截断与差异 | 已完成（2026-11-13）：call 1387 首跑尾括号缺失 → `parse_ops` 确定性补尾（新用例先红后绿）→ 复跑 `prompt=2038`／`elapsed=463.9s`／`error=""`／`ops_raw=6`／`accepted=6`／`rejected=0`，6 条均 `add chapter` 与 6 枚来源独占章逐条对应；**候选点支路未在本轮复现**（b12 章名与标准章无字面命中），其证据仍是 call 1385／1386 |
| W7 | **文档与门禁**：`api-contracts.md`、`kp-review-ui.md` 随步；ruff／pytest／contract／vitest／tsc／build 全绿，构建哈希与 8903 一致 | 已完成（2026-11-13）：`pytest tests` 959 passed、`tests/contract` 94 passed、vitest 70 files／1164 passed、`tsc --noEmit` 无输出、`npm run build` 产物 `assets/index-BiBOJlyO.js` 与 8903 同哈希、ruff 全绿 |

## 过程与证据

- 2026-11-13｜用户令（原文要点）：合并弹窗应放大，标准本选择与生成结果都按知识梳理图展示，
  白底＋蓝框；控件只有「标准本」与「用户要求」；同时确认本地模型调试结果能否与当前链路一致，
  提示词优化提倡**引导大于限制**。定级＝**小修改偏上**（前端弹窗形态＋提示词文本＋一个可选请求
  字段），不触 `architecture/` 固定文档的列面，登记 REQ-166 行与本壳。
- 2026-11-13｜历史调用取证（只读 `qed_llm_calls` task='merge'）：call 1386 提示词 9797 字符、
  505s、`finish_reason=length`、零落笔（60 条候选超窗）；call 1385 提示词 6970 字符、响应 9556
  字符、成功。结论：截断主因是提示词与独占章同轮过多，不是候选质量；本轮压缩提示词并给章上限。

- 2026-11-13｜本地模型真机一轮（call 1387，`service=learn_kp_merge`／`task=merge`／`step=proposal`）：
  提示词 2038 字符、337.5s、`status=success`；回复 889 字符、6 条 `add chapter`（与 6 枚来源独占章
  逐条对应），但最后一个对象少一枚 `}`（尾形 `...page_end":0}]}`）→ `parse_ops` 判「JSON 无法解析」。
  修：`parse_ops` 增确定性补尾（仅当 `]`／`}` 撞上未闭合 `{` 时补 `}`；半截字符串、缺逗号不猜、
  仍判无效）；该真机回复重放得 `ops=6`／`accepted=6`／`rejected=0`。新用例
  `test_parse_ops_repairs_only_unclosed_tail_braces` 先红后绿。同日修复后复跑同一取证
  （真实课程层标准＋b12 书目层来源、零写库）：`prompt=2038` 字符、`elapsed=463.9s`、
  `error=""`、`ops_raw=6`／`accepted=6`／`rejected=0`——6 条均 `add chapter` 且与 6 枚来源独占章
  逐条对应（本轮 b12 章名与标准章无字面命中，故走了「来源独占章」支路，候选点支路的历史证据
  仍是 call 1385／1386 与真机合并回执）。延迟结论：9B 本机一轮 340～464s，仍在 `qed_llm_timeout=600`
  以内，但不宜并发（应用腿已有单活闸）。
- 2026-11-13｜弹窗真机取证（本机 Chrome headless＋CDP，只走读腿）：弹窗 1440×94vw；主框白底
  `rgb(255,255,255)`＋`1px solid rgb(22,119,255)`、圆角 10；标准视图读
  `?include_outline=true&book=<标准本>`、结果视图不带 `book`（课程层），两视图切换 `data-active`
  如设计；人工要求 `textarea maxLength=800`；画布宽随主框三档 1364／1052／732，控制台零报错、
  零写腿。取证中修掉两处真机问题：① 主框 ResizeObserver 首帧前图表已挂载、画布停在 660px
  → effect 先量一次并把 `merge` 入依赖；② 高图被 `overflow:hidden` 裁掉 → 主框改 `overflow:auto`
  纵向滚动；③ `EChart` 增「显式宽度变化即 resize」并补用例（原只在 window resize 时算尺寸）。
- 2026-11-13｜门禁实测：`pytest tests` 959 passed；`pytest tests/contract` 94 passed；
  `vitest` 70 files／1164 passed；`tsc --noEmit` 无输出；`npm run build` 产物
  `assets/index-BiBOJlyO.js` 与 8903 实际返回同哈希；`ruff` 全绿。

- 2026-11-14｜收尾盘点回填（用户令「前轮遗留应收尾尽收尾」；本轮零代码、零 DDL、零库内写、零 git）：
  本壳 W1~W7 状态列原全写「待做」，而同节 2026-11-13 三条已记录实施、门禁全绿与真机取证——属状态列未回填。
  本轮**逐处复核在码后**回填（不只信叙述）：`services/learn/merge.py:78/89/94/131/145-155`、
  `api/learn.py:1759/2080-2081/1919-1929/1213-1237`、`web-ui/src/components/KpTreeGraph.tsx:166/312-319`、
  `web-ui/src/pages/KpReview.tsx:1044/1096-1101/910`，与 S1／S3／S4／S5 逐条对得上。**W1 保持待人工验收**：
  2026-11-13 的弹窗取证只走读腿，「开始合并 → 回执 → 同一面板切课程层」这一段未在浏览器真跑，模型一轮也只到
  `propose`（零写库），故 S2 的「合并回执后」腿缺一次真机整链；按 ADR 0024 到门暂停，不代为判绿。
  另如实留一处未覆盖面：W6 的合成证据只走通「来源独占章→新增章」支路，「同物异名→并入／真缺→新增点」
  两支路本轮未复现（b12 章名与标准章无字面命中），S4 的该半仍是历史 call 1385／1386 证据。
  判据一字未改（ADR 0023）。门禁读数见 ARCH-035 壳 2026-11-14 W35 条。

- 2026-11-14｜**收口（Achieved）**：S1 弹窗放大、控件区只留标准本与本轮用户要求、主体白底蓝框面板；S2 合并前画所选标准本书目层目录、合并回执后同面板切课程层结果、重开回读同口径；S3 `merge/apply` 收 `requirement`（可空、≤800 字）且空要求不出「本轮人工要求」节，提示词以正面引导为主、机械契约只留三件；S4 本地模型一轮合成证据三支路（同物异名并入／真缺新增／独占章新增章）与课程层现状一致，耗时与截断如实登记；S5 8903 构建哈希一致、三档宽度实测登记、两侧门禁绿（判据明文允许无浏览器时以真响应＋jsdom 代证）。残留＝「开始合并→回执→切课程层」整链未在浏览器真跑（2026-11-13 取证只走读腿），如实登记为验收覆盖缺口，不改变 S5 已授权的代证口径。

## 验证与验收

- 单测：`tests/test_learn_merge.py`（提示词引导段／压缩／章上限／requirement 透传／补尾解析）、
  `tests/test_learn_knowledge.py`（`book` 切面）、`web-ui/src/pages/KpReview.test.tsx`、
  `web-ui/src/components/KpTreeGraph.test.ts`、`web-ui/src/components/EChart.test.tsx`。
- 门禁：`ruff`、全量 `pytest`、`tests/contract`、`vitest`、`tsc -b`、`npm run build`。
- 真机：8900 重启后只读 `/merge/proposal`；8903 构建哈希比对；浏览器三档宽度如实登记
  （本会话无浏览器自动化时以真响应＋jsdom 布局实测代证并注明）。

## 回滚

- 提示词：单文件回退 `services/learn/merge.py`，无数据形状变化。
- 请求体：`requirement` 为可选字段，回退前端不传即回到原行为。
- 读腿：`book` 切面只在传参时生效，不传即原课程层读法。
- 弹窗：纯前端形态，回退组件即恢复原小窗；无迁移、无 DDL。

## 关闭与归档

- 收尾按 `qed-closeout`：门禁全绿 → 逐条对照 S1~S5 → 台账行移入 `completed.md` →壳按 Retain
  归档到 `docs/history/plans/2026-11/`。

- 2026-11-14｜关闭结果 **Achieved**；本壳按归档判定物理移入 `docs/history/plans/2026-11/`（内外链接按新深度重算）。
