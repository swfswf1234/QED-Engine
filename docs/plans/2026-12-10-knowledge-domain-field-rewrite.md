# 知识正本领域字段重写与研究视角先验登记（knowledge-domain-field-rewrite）

状态：In Progress
任务类型：B
最后更新：2026-12-15
关联 ADR：[ADR 0043 跨项目委派执行](../adr/0043-delegated-cross-project-execution.md)、[ADR 0023 成功标准正本在台账行](../adr/0023-todo-row-carries-scope-and-criteria.md)、[ADR 0036 任务身份与类别](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)
关联设计：[归位·覆盖·筛选消费契约](../design/placement-coverage-screening-contract.md)、[8901 服务目标](../goals/8901-qed-tracker.md)
关联 Tracker：`docs/trackers/todo.md` REQ-208（父任务：REQ-217；原父 REQ-196 已于 2026-12-16 Achieved 关闭，用户裁决改判）；QED-Tracker 侧归属 QED-088「本地资源梳理」（唯一入口，见 `QED-Tracker/docs/plans/2026-11-27-qed088-local-resource-intake.md`）
归档判定：Retain（两份正本字段定稿、ADR 0043 委派授权与全仓引用同步证据全部保留）

## 目标与成功标准

把 `QED-Tracker/docs/knowledge/` 下两份数学领域正本的**领域类字段**按统一口径重写，使它们能作为
后续 prompt 的领域卡输入：学习者视角与研究者视角各说清「覆盖什么、面向什么层次、按什么主线推进、
到哪里为止」；研究者视角正本改名为 `math-research.json` 并登记为已登记领域名；Tracker 侧领域先验
注册表同步增登该研究视角，使命名门禁与取材口径与正本一致。

成功标准唯一正本见任务台账 REQ-208 行；本壳不复制判据条目。

**2026-12-15 跨仓归并裁决（用户选择 A 口径）**：本行是 QED-Tracker QED-088「本地资源梳理」的数学正本字段重写子切片，全部产物落在 `QED-Tracker/docs/knowledge/` 并由 QED-088 作为唯一入口承接；根侧保留 REQ-208 行与冻结 S1–S4（成功标准一字不改），父锚按根侧机械守护已由 REQ-196（2026-12-16 关闭）改判为 REQ-217，不把 `QED-088` 写入父锚字段（根侧任务模型只接受本仓核心/长期任务为父任务）。该归属改判为用户裁决特例，证据与互指只登记于本壳与 QED-088 壳，不改 JSON 正本与源码。

## 范围与非目标

**范围**：`math-advanced.json` 与 `math-research-branches.json`（改名 `math-research.json`）的
`domain` / `name` / `scope` / `level` / `entry_requirements` / `stages` / `anchor_courses` /
`prior_knowledge` 八字段改写；子仓 `docs/knowledge/` 内两处文件名引用同步；Tracker 先验注册表
增登「数学（研究）」；根侧与子仓全仓文件名引用同步。

**非目标**：不改 `courses` / `extensions_planned` / `branches[]` 内部结构；不新增 `description` 与
`classic_tracks` 字段（研究者视角的这两项属体系同构议题，另轮讨论）；不改 `coverage` /
`gap_decisions` / `course_mapping_gaps` / `renumbering_impact` 等判定与溯源节；不改任何提示词
模板文案与九项生产模板；不改模型默认、数据库、运行库与数据根；不执行子项目 git。

## 前置条件

- 用户 2026-12-09~10 三轮裁决（原文要点）：① 两份正本先做**领域类**信息梳理，课程层本轮不碰；
  ② 以 `math-advanced.json` 的字段格式为优先；③ `scope` 只写覆盖范围、层次/材料与重点，
  具体教材范例与已探明方向移入 `prior_knowledge`，两者不重复；④ `level`：学习者视角保持
  `本科-硕士`，研究者视角取 `本科以上`（上不封顶）；⑤ `entry_requirements` 无应用点，
  学习者视角留空、研究者视角写一句；⑥ `stages` 两份统一；⑦ `anchor_courses` 两份一致；
  ⑧ `prior_knowledge` 只写结论（教材取舍）与学习建议，不贴体系裁决记录；
  ⑨ 研究者视角 `name` 取已登记名「数学（研究）」，并同步 Tracker 先验注册表。
- 字段语义的事实源（本轮实读）：`scope`＝「学科知识边界描述」（`qed_domain.scope` 列注释口径）；
  `prior_knowledge`＝「scope 整理 + 学习建议」（`prompt_lab/templates.py:11`、`:300`），
  上限 500 字、可空；`entry_requirements`＝入门起点一句话、上限 80 字、默认留空、只写
  「本领域课程不负责教且不满足就无法开始学习的外部前置」（`templates.py:37`、`:58`、`:363`）；
  `stages` 值域四档（`knowledge_import.py:20`）；`classic_tracks` 0~4 项、kind∈{main,branch}。
- 研究者视角正本取材自用户整理的 `D:\My Tale\书籍与教材\数学资料\导引.txt`（十节书单，面向数学系
  本科以上深入数学的研究者），是「他人整理的取材来源」而非体系结论来源。

### ADR 0043 委派授权记录

按 [ADR 0043](../adr/0043-delegated-cross-project-execution.md) 第 2 条，委派须落根仓库承载计划并
记录目标仓库、范围、成功标准与授权原话：

| 项 | 内容 |
| --- | --- |
| **目标仓库** | `QED-Tracker`（独立 git 仓库） |
| **授权原话** | 用户 2026-12-10 原话：「这版我认同，可以基于这个改 math-advanced.json 和 math-research.json（改名）两个文档；name="数学" 改为已登记名（「数学（研究）」）并同步 priors.py 这个确认做；「教材与习题集优先选用有中译本者」放在 scope 末句；entry_requirements 在 math-advanced.json 留空，在 math-research.json 中采纳。开始执行」 |
| **范围** | ① `QED-Tracker/docs/knowledge/math-advanced.json` 字段改写；② `QED-Tracker/docs/knowledge/math-research-branches.json` 改名为 `math-research.json` 并字段改写；③ 同目录 `math-placement-vocabulary.json`、`cs-paper-directions.json` 内文件名引用同步；④ `QED-Tracker/src/qed_tracker/prompt_lab/priors.py` 增登「数学（研究）」领域先验条目 |
| **成功标准** | Tracker 侧 `pytest tests/test_knowledge_import.py tests/test_prompt_lab.py tests/test_documentation.py` 全绿、`ruff check src tests` 全过；根侧 `pytest tests/contract` 全绿；两份正本 JSON 可解析且字段值符合上文契约上限 |
| **不授权事项** | 子项目 git（含只读 `status`/`log`/`diff`/`show`/`branch`）绝对禁止；不读写真实数据根；不改提示词模板文案与生产管线行为；不新增端点、表族与运行库写入 |
| **落点性质** | 文档正本改写与文件名迁移各一，加一处先验注册表条目；不改可执行管线的行为逻辑 |

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 两份正本字段定稿：按统一口径写 `scope`（边界＋层次/材料＋重点＋指引）、`level`、`entry_requirements`、`stages`、`anchor_courses`、`prior_knowledge`（结论＋建议，与 scope 不重复） | **已实施 2026-12-10** |
| W2 | 研究者视角正本改名 `math-research-branches.json` → `math-research.json`，`domain`=math、`name`=数学（研究），`schema_version`/`status`/`version_note` 随步 | **已实施 2026-12-10** |
| W3 | Tracker 先验注册表增登「数学（研究）」：命名口径、方向划分轴、层级、取材偏好与研究前沿组织目标，与该正本一致 | **已实施 2026-12-10** |
| W4 | 全仓文件名引用同步：子仓两份知识正本、根侧设计文档与关闭台账、REQ-202 承载壳加改名注记、`tmp/tool/` 下 13 份探针脚本与产物 | **已实施 2026-12-10** |
| W5 | 门禁：子仓 `test_knowledge_import` / `test_prompt_lab` / `test_documentation` + `ruff`，根侧 `tests/contract`；零子仓 git、零数据根读写 | **已跑（2026-12-10）**：子仓三枚 **113 passed**、`ruff check src tests` All checks passed、字段契约自证全绿；根侧全量 `pytest tests` **1134 passed / 4 failed**（4 红为 HEAD 存量与并行在途，非本轮引入，归因见下），`ruff check backend tests scripts` 唯一红在并行会话未跟踪的 `scripts/qwen4_server.py`（F401，非本轮文件）；**待用户验收** |

## 过程与证据

- **2026-12-09 字段语义实读**（三处口径互证）：`qed_domain.scope` 列注释＝「学科知识边界描述」；
  `prompt_lab/templates.py:11`、`:300`＝「`prior_knowledge` = scope 整理 + 学习建议」（2026-09-02
  用户裁定）；`templates.py:366`＝prior_knowledge 整理「用户已探明的信息（基础课程、方向、教材偏好等）」。
  由此定 `scope`＝边界声明、`prior_knowledge`＝结论化整理＋建议，二者不重复。
- **2026-12-09 落点落差取证**（本轮发现的真实缺口，非推测）：prompt 注入的 `prior_knowledge`
  取自 `prompt_lab/priors.py` 的 `DOMAIN_PRIORS` 硬编码注册表（键 `naming_convention` /
  `tracks_hint` / `anchor_courses` / `level_default` / `textbook_preference` / `capstone_hint`），
  经 `prompt_lab/pipeline.py:222`、`:249` 按步裁剪注入；知识 JSON 的 `prior_knowledge` 字段目前
  只进报告输出（`pipeline.py:266`、`orchestration/pipeline.py:92`）。教材偏好已有登记：
  `priors.py` 的 `textbook_preference`＝「美版经典教材内容更详细系统；优先选择已有中文翻译版的美版
  经典教材；宁缺勿滥……（如 Rudin、Zorich 级别），不选讲义式或应试类图书」——与用户所述
  「美版更好、苏版更全」一致，故本轮两处取材结论同源对齐，不各写一套。
- **2026-12-09 命名门禁取证**：`priors.py` 的 `naming_convention` 明写「『数学』为未登记裸名，不得
  作为规范名」，`legal_names()` 只认「高等数学」「数学（高等数学）」；`tests/test_prompt_lab.py:115`、
  `:123` 断言 `get_prior("数学") == {}`、`legal_names("数学") == set()`。故研究视角取名「数学（研究）」
  并按 W3 登记为独立正典键，不进别名表、不改既有裸名断言。
- **2026-12-09/10 用户三轮裁决**：字段语义表（十字段）→ `scope` 定义与两份 `scope` 重写 →
  追加裁决四项（level／entry_requirements／stages／anchor_courses）＋`prior_knowledge` 只写结论
  不贴裁决记录＋「中译本」归 scope 末句。裁决原文见「前置条件」。
- **2026-12-10 治理定级**：涉及子仓文档正本改写＋文件名迁移＋一处子仓源码条目，按 ADR 0043 记
  委派（见上表）；根侧新建本壳与 REQ-208 台账行（普通任务，父任务 REQ-196，执行槽 2/5；父锚已于 2026-12-16 改为 REQ-217）。
- **2026-12-10 W1/W2 字段定稿**（值域核对：`scope` ≤500、`level` ≤50、`entry_requirements` ≤80、
  `prior_knowledge` ≤500，两份均未超）：
  - `math-advanced.json`：`scope`＝「覆盖数学系本科至硕士阶段的知识内容，以数学分析、高等代数、
    概率论与数理统计三门基础课为起点，按数学系基本课程顺序推进至主干与分支；前沿方向留待后续
    扩展，本批只覆盖基础、主干、分支三档。教材与习题集优先选用有中译本者。」；`entry_requirements`
    留空；`prior_knowledge`＝「美版经典教材在概念讲解与习题质量上更系统，适合作主线；苏式教材覆盖
    更全、体系更完备，适作补充与深化。学习建议：按基础—主干—分支逐门推进，以 MIT 公开课教程作
    教学范本。」
  - `math-research.json`：`domain`＝`math`、`name`＝`数学（研究）`、`level`＝`本科以上`、
    `entry_requirements`＝「具备本科数学基础，能以抽象代数与测度论语言阅读文献。」、
    `stages`＝四档、`anchor_courses`＝三门基石课；`scope`＝「覆盖面向数学研究者的全部研究方向，
    按研究对象与方法组织，含基础理论、专门方向与交叉前沿，层次上不设上限。重点在分支的核心问题
    与研究方法，以及分支之间的依赖关系与统一语言。材料以研究生教材、专著与经典文献为准，不按
    本科课程体系组织，也不以馆藏卷数反推体系。教材与习题集优先选用有中译本者。」；
    `prior_knowledge`＝「各方向的标准专著与研究生教材即为主线取材：Rudin《泛函分析》、Feller
    《概率论》、Hartshorne《代数几何》、Evans《偏微分方程》、Atiyah-Macdonald《交换代数》、
    Golub《矩阵计算》、Hatcher《代数拓扑》。苏式教材覆盖更全、体系更完备，适作补充与深化阅读。
    学习建议：按分支间的依赖关系依次进入，先补齐基础分支再进入专门方向。」
- **2026-12-10 W3/W4**：先验注册表增登与文件名引用同步的实施与门禁读数见 W5 条目。
- **2026-12-10 门禁读数与归因**（子仓 113 passed／根侧 1134 passed，4 红全部非本轮引入，逐条实证）：
  - 子仓 `pytest tests/test_knowledge_import.py tests/test_prompt_lab.py tests/test_documentation.py`
    → **113 passed**（2 warnings 为 sqlalchemy datetime adapter 弃用告警）；`ruff check src tests`
    → All checks passed；本轮编辑的 `tmp/tool/curriculum/`、`tmp/tool/retrieval-optimization/`
    脚本 `ruff` → All checks passed。
  - 根侧 `pytest tests` → **1134 passed / 4 failed**（275.57s）。4 红归因：
    ① `test_architecture_documents_exclude_process_references`＝`docs/architecture/code-map.md:228-229`
    的 StatusBadge 两行含「REQ-193 v3／REQ-193 裁决」过程编号——该两行系并行会话在途改写（`git show
    HEAD:docs/architecture/code-map.md` 的 HEAD 版只一行且无过程编号），本轮未触 code-map；
    ② `test_every_non_exempt_module_is_mapped_once`＝并行会话新增的 `web-ui/src/components/`
    若干模块与 `scripts/qwen4_server.py` 尚未登记进 code-map；
    ③ `test_local_markdown_links_resolve` 唯一红＝`docs/design/frontend/knowledge-point-exploration-ui.md:22`
    指向 `../../adr/0039-prototype-first-ui-gate.md`（HEAD 第 22 行即同一链接，本轮未触该文件）；
    ④ `test_todo_plan_rows_exactly_mirror_active_plan_bodies`＝两枚已入库的 `docs/plans/2026-12-04-req192-*.md`
    无台账行（`git show HEAD:docs/trackers/todo.md` 在 HEAD 即无其链接）。
    根侧 `ruff check backend tests scripts` 唯一红＝并行会话未跟踪文件 `scripts/qwen4_server.py` 的 F401。
    ⇒ 本轮**未引入任何新红**；4 红均落在并行会话在途改动或 HEAD 存量范围，按「保留他人改动」纪律不代修。
- **2026-12-10 W5 复核**：本轮第一次 `pytest tests/contract` 报 5 红，其中 1 红为**本轮自造**——
    在 REQ-202 归档壳内新增的 REQ-208 链接层级写错（`../../plans/…` 应为 `../../../plans/…`，该壳位于
    `docs/history/plans/2026-12/`），已改正；改后复跑该红消失，余 4 红即上述存量项。
- **2026-12-10 引用复核**：`math-research-branches.json` 在全仓**现行**文档与脚本中零残留；仅存 6 处
    旧名，均为**记录改名事件本身**（本壳范围/W2/回滚/验证句、REQ-202 归档壳的改名注记、
    `math-research.json` 的 `version_note`），非失效指针。
- **2026-12-15 归属归并登记**：用户裁决「REQ-208 应该是 QED-088 的一部分，按 QED-088 唯一入口归并」，并选择 A 口径（真正跨仓归并）＋仅登记互指与裁决记录、不改 JSON 正本。本壳登记为 QED-088 W1/W2/W3 之上的数学领域正本字段定稿切片；根侧 todo 行任务描述不新增“父任务：QED-088”字面（机械守护只允许本仓父任务 ID），原父锚 REQ-196 已于 2026-12-16 改判为 REQ-217，S1–S4 均保持冻结。归并后本行验收证据由 QED-088 壳交叉引用，不为 QED-088 新增成功标准。

## 验证与验收

- 子仓：`pytest tests/test_knowledge_import.py tests/test_prompt_lab.py tests/test_documentation.py`
  全绿，`ruff check src tests` 全过；两份正本 JSON 可解析且字段值在契约上限内。
- 根侧：`pytest tests/contract -q` 全绿（新增计划壳与台账行须过计划治理、文档锚、成功标准列与
  执行槽守护）。
- 全仓文件名引用复核：`math-research-branches.json` 在**现行**文档与脚本中零残留（历史承载壳按
  ADR 0029 L5 保留原叙述并加带日期戳的改名注记，不改写历史授权记录）。
- 边界：零子仓 git、零数据根读写、零运行库写入、零模型调用。

## 回滚

本轮无库/数据迁移，无子仓 git 提交。回滚路径为按本轮 diff 定点撤回：两份正本 JSON 字段与文件名
（`math-research.json` → `math-research-branches.json`）、`priors.py` 新增条目、13 份 `tmp/` 脚本与
产物的文件名引用、根侧三处文档引用。撤回须人工批准，不整树恢复工作区。

## 关闭与归档

以 REQ-208 固定判据验收；门禁全绿且用户验收后关闭。归档保留两份正本字段定稿、ADR 0043 委派授权
原文、改名与引用同步证据；壳按 Retain 移入 `docs/history/plans/2026-12/`，移动须用户明确授权。
