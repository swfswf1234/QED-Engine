# 学习序列单读源：撤销书目层回落课程层（req201-kp-plane-single-read-source）

状态：Accepted
任务类型：B
最后更新：2026-11-29
关联 ADR：ADR 0030 D4（读写面分工：学习面读书目层、不做按请求回退或双读兜底；本任务是回归既定决定，不新 ADR）
关联设计：docs/architecture/api-contracts.md（§⑥ 学习域 `GET /learn/courses/{course_id}/knowledge-points` 与投影序列段）、docs/design/frontend/learning-course-ui.md（§5.1 序列读源、§10 降级矩阵）
关联 Tracker：`docs/trackers/todo.md` REQ-201（父任务：REQ-050）
归档判定：Retain

## 目标与成功标准

目标：撤销学习序列在书目层为空时回落课程层的过渡兜底，使学习面只对书目层（`plane='book'`）形成单一读源，回归 ADR 0030 D4；书目层为空的书由书架既有「灰卡不可进＋提示先提升」门禁承载，课程层脉络不再混入学习序列。

验收判据正本见 [todo.md](../trackers/todo.md) 的 REQ-201 行；本壳不复制 S 条目。

## 范围与非目标

- 范围：`backend/qed_engine/api/learn.py` 的 `_course_tree` 去掉 `if not outline_rows and not points: → plane='course'` 回落分支；docstring 与依赖它的端点注释同步；`api-contracts.md` §⑥ 与 `learning-course-ui.md` §5.1/§10 去掉「书目层为空回落课程层」口径、改灰卡不可进。
- 非目标：不改 `plane`/`book_ref` 列形状；不改 REQ-144 T4 换书回书架等可观察行为；不改前端灰卡门禁（已存在）；不回填历史数据、不访问真库、不改子项目代码、不立新 ADR。

## 前置条件

- 用户 2026-11-29 裁决：路线 A（改实现回归 ADR 0030）+ 书目层为空时灰卡不可进、明确提示。
- REQ-165 已于 2026-11-14 收口：五本教材书目层按 `from_detail_id` 幂等 upsert 完成、学习面读所选书真机验收通过（completed.md REQ-165 行）；原子切换的数据前提已具备。
- 本行为变更按 AGENTS「变更分级与边界」立 todo + 本计划壳；demo 门通过后进扩展批次。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1（demo 门） | TDD 最小闭环：`_course_tree` 书目层为空时不再回落课程层，返回空序列；既有一本教材的书目层投影不变。先红后绿 | 未开始 |
| W2 | 全调用面回归：progress／mastery／outline／merge 等 `_course_tree` 调用点用例全绿，无课程层数据混入 | 未开始 |
| W3 | 文档同步：api-contracts §⑥ 与 learning-course-ui §5.1/§10 去回落口径，改灰卡不可进 | 未开始 |
| W4 | 全量门禁与 demo 真机复核，逐条对照 S 条目收口 | 未开始 |

### W1 demo 门判据

一条黄金路径：课程仅课程层有章/点、书目层为空 → `GET /learn/courses/{id}/knowledge-points` 的 `sequence.units` 为空、不再投影课程层行；同一课程写入一本教材的书目层（outline + point）后 `sequence.units` 恢复投影该书目层。先红（现实现会回落出课程层单元）后绿，内存 store 真跑，用户验收后进入 W2。

## 过程与证据

- **2026-11-29**：冲突 2 裁决——用户确认路线 A（改实现回归 ADR 0030）＋书目层为空灰卡不可进。调研确认：回落唯一在 `_course_tree:306-313`；api-contracts:1111/1145、learning-course-ui:129/145/290 已把回落写进口径；REQ-165 已完成五本回填；前端 `LearnShelf.tsx:288` 已有 `disabled={!enterable}` 灰卡门禁（stage=machine/done 才点亮），空书呈现无需前端改造。本壳建立。
- **2026-11-29（W1 demo 门 RED→GREEN）**：新增 `test_sequence_does_not_fall_back_to_course_plane_when_book_plane_empty`——先红：课程层有 outline+point、书目层为空时 `sequence.units` 仍投影出课程层点（`assert [] == [课程层点]` 失败），失败原因正确。GREEN：`_course_tree` 删去 `if not outline_rows and not points → plane=PLANE_COURSE` 回落分支，docstring 改单读源口径。`tests/test_learn.py 62 passed`（既有 fixture 全部走书目层投影，零回归）。
- **2026-11-29（W2 调用面回归）**：全量首次 `13 failed, 1042 passed`——7 红在 `test_learn_practice_plan.py`：该档 fixture `_chapters`／`_points` 用 `upsert_outline` 建**课程层**骨架（docstring 自称「课程层章骨架」），而设计 `learning-practice-ui.md:41` 明确练习选题「按课程学习面同一把尺」、生产由同步腿写书目层，属 fixture 相对单读源的陈旧形态。修正 fixture 改 `replace_outline(plane='book')` + `add_point(plane='book', book_ref='mathanalysis-b07')`，17 passed。另 6 红为未改 architecture/code-map 面既存失败（HEAD 基线已证）。顶层 `plane`/`book_ref` 列形状零改动。
- **2026-11-29（W3 文档同步）**：`learning-course-ui.md` §5.1/§10 去「回落课程层」改「空序列＋灰卡不可进」；`api-contracts.md` §⑥ `GET .../knowledge-points` 行去回落改 `sequence.units=[]`、投影派生段去「课程层回落」措辞。顶层 `plane`/`book_ref` 列形状零改动。

- **2026-11-29（全量门禁）**：`pytest tests -q 1049 passed / 6 failed`，6 红为 HEAD 基线已证的 architecture/code-map 既存失败（非本任务面），与冲突 2 处理前基线失败集合一致；`ruff check backend tests All checks passed!`；治理契约（plan/tracker/markdown）29 passed。

- **2026-11-29（demo 门验收待办）**：W1 demo 门「课程层有数据/书目层空 → 空序列；写入书目层 → 恢复投影」已由新回归用例全程覆盖；**真机灰卡不可进**（8903 书架 stage=none/curating 灰卡、提示先提升）未做浏览器实测——行为由既有 `LearnShelf.tsx:288 disabled={!enterable}` 与 vitest 用例守护，前端代码零改动，待用户择时真机复核后 W4 收口。

## 验证与验收

- 定向：`tests/test_learn.py` 中投影序列相关用例全绿，新增「书目层空不回落」回归用例先红后绿。
- 全量：`pytest tests -q`、`pytest tests/contract -q`、`ruff check backend tests`；前端 LearnShelf/LearnWorkbench vitest 与 tsc（只读复核，不期望改动前端代码）。
- demo 门真机读数与灰卡行为以测试证据与人工验收记录为准；不访问 dataset、不写真库、不改子项目。

## 回滚

- 代码改动按文件回退，不使用覆盖并行工作的 git 恢复命令；回落分支如恢复须经新用户裁决（不得静默回退）。

## 关闭与归档

REQ-201 行 S 条目全部达成、demo 门经用户验收、全量门禁通过后按 Achieved 关闭并移出 todo；壳 Retain 归档。真机验收若需用户择时重启 8900，按移交型 Achieved 记，重启不冒充本任务完成前置。
