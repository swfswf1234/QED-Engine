# trackers/goals 事实源收敛（req199-tracker-goals-convergence）
<!-- HIST-SUMMARY
任务ID：REQ-199
主题：trackers/goals 事实源收敛
结论：Achieved
关闭日期：2026-11-28
承接文档：goals 文档结构契约
-->


状态：Completed
关闭结果：Achieved
任务类型：A
最后更新：2026-11-28
关联 ADR：[ADR 0034](../../../adr/0034-goals-document-structure-contract.md)、[ADR 0036](../../../adr/0036-five-task-categories-and-local-cross-project-closeout.md)、[ADR 0038](../../../adr/0038-integrated-task-governance.md)、[ADR 0040](../../../adr/0040-standards-boundary-guides-and-subproject-git.md)、[ADR 0041](../../../adr/0041-task-ledger-and-service-goals-fact-boundary.md)
关联设计：[goals 文档结构契约](../../../design/goals-document-contract.md)
关联 Tracker：`docs/trackers/completed.md` REQ-199（父任务：REQ-050）
归档判定：Retain

## 目标与成功标准

把任务执行、服务能力和项目总体阶段分别落到唯一正本：todo 管任务，goals 管服务能力与长期方向，project-status 只记总体阶段；完成 roadmap 内容迁移后退役，并用契约测试防止再次膨胀。成功标准唯一正本见 [completed.md REQ-199 行](../../../trackers/completed.md) 的「证据」列；原 S1～S5 已在关闭时逐条对照，未改写。

## 范围与非目标

### 本轮范围

- 新增 ADR 0041，建立 REQ-199 独立承载并保持冻结判据不变。
- 配合 REQ-191 转正 ADR 0034，将 goals 契约从 standards 迁入 design，使 standards 最终为 7 份＋index。
- 收敛四份 goals 与 goals/index，补知识图谱、库盘一致性两项长期能力方向。
- 删除 roadmap，压缩 project-status，同步 trackers/index、task-lifecycle、doc-governance、AGENTS、README、docs/index、code-map 与 DesignRef。
- 调整 standard／design／goals／tracker 契约测试并先红后绿，完成全仓链接与根门禁。

### 本轮非目标

- 不新增任务实体，不修改 REQ-183／184／191／199 的成功标准、ID 或父任务。
- 不物理合并四个计划壳，不把 REQ-184 的架构门或 AF 测试冲突并入本任务。
- 不改业务代码、API、DDL、数据库、前端或子项目文件，不执行子项目 git。
- 不提交、不推送、不打标签。

## 前置条件

- 用户 2026-11-28 确认 todo／goals／project-status 单一事实源方案与 roadmap 退役边界。
- ADR 0034 已获用户确认转正；goals 契约迁移按 ADR 0040 执行。
- 工作树存在并行会话改动；只编辑本轮声明文件，不使用整树重置或清理。
- 文档契约测试先红后绿；重门禁串行，避免 Windows 环境并行 OOM 假红。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 新增 ADR 0041，建立 REQ-199 计划并同步台账状态与承载锚 | 已完成（2026-11-28） |
| W2 | 调整 standard／design／goals／tracker 契约测试并取得预期红灯 | 已完成（9 failed、28 passed） |
| W3 | 配合 REQ-191 转正 ADR 0034、迁移 goals 契约、收敛 standards 为 7＋index | 已完成 |
| W4 | 收敛 goals 四稿与索引，补长期能力方向并转为已确认 | 已完成 |
| W5 | 退役 roadmap、压缩 project-status，同步治理规则、导航与全仓引用 | 已完成 |
| W6 | 串行运行定向契约、全仓链接、根全量 pytest、ruff 与治理契约 | 已完成（治理契约 121 passed；根全量 1046 passed；ruff 全绿） |
| W7 | 按冻结 S 判据分别更新 REQ-191／199／183／184 的证据与收口边界 | 已完成（REQ-183／191／199 各自 Achieved 收口；REQ-184 保持 In Progress） |

## 过程与证据

- **2026-11-28 用户裁决**：确认“todo 管任务执行、goals 管服务能力与长期方向、project-status 只记总体阶段”；同意 goals 契约迁入 design、standards 形成 7＋index、roadmap 完成迁移后退役；授权开始执行，不提交、不推送。
- **2026-11-28 边界冻结**：REQ-199 作为 tracker 收敛主承载；REQ-191 负责 goals 契约迁移与四稿转正；REQ-183 仅按既有判据整体验收；REQ-184 独立复核 W9 与最终门禁。四个 ID、父任务和 S 判据不改。
- **2026-11-28 决策落笔**：新增 Accepted 的 ADR 0041，登记 ADR 索引；建立本计划并把 REQ-199 从待开始改为进行中。
- **2026-11-28 契约红灯**：standard／design／goals／tracker 四组守护实跑 `9 failed, 28 passed`；失败覆盖 standards 多一份 goals 契约、design 缺契约、goals 索引旧指针、四稿未确认、tracker 仍含 roadmap、project-status 超长。
- **2026-11-28 契约迁移**：ADR 0034 转 Accepted，goals 契约迁入 design，standards 精确 7 份＋index；standard／design／ADR 定向 `17 passed`，goals 与 code-map 定向 `11 passed`。
- **2026-11-28 能力迁移**：知识图谱方向补入 8900 目标基线，存储对账方向补入 8901 目标基线；RAG 已在 8900 基线，工程治理方向仍归 standards／todo。goals/index 改为纯导航，四稿转已确认。
- **2026-11-28 tracker 收敛**：删除无差异的 roadmap，project-status 重写为 28 行总体阶段入口；同步 task-lifecycle、doc-governance、testing、AGENTS、README、docs/index、code-map 与历史失效链接。定向结构／链接契约 `45 passed in 0.49s`。
- **2026-11-28 全量门禁（收口前）**：治理契约 `121 passed in 0.72s`；根全量 pytest `1046 passed in 334.18s`；tracker 定向 `20 passed`。
- **2026-11-28 归档后最终门禁**：三份计划归档及内部/入站链接重算后，治理契约 `121 passed in 0.73s`；Ruff `All checks passed`；根全量 pytest `1046 passed in 334.81s`；`git diff --check` 无空白错误（仅 Windows LF/CRLF 提示）。
- **2026-11-28 独立审查**：只读复审无 Critical／Important；三条 Minor 已修（证据回填、台账日期、快照守护禁表格与端口级服务明细）。

### S1 现状体量与冲突风险盘点（证据时点：2026-11-28 收口前）

| 文档 | 体量读数 | 职责重叠与冲突风险 | 处置 |
| --- | --- | --- | --- |
| todo.md | 111 行、21 个活跃任务 | 任务状态与计划指针集中，但历史进展与服务能力易被回写 | 保留为任务执行唯一正本 |
| completed.md | 290 行、278 个关闭任务 | 与 project-status 的历史进展重复；关闭值不可被快照覆盖 | 只保存关闭结果与证据 |
| project-status.md | 28 行；此前含服务明细与历史进展 | 同时写任务、服务和阶段，事实随其他文档漂移 | 压缩为一页总体阶段与阅读入口 |
| roadmap.md | HEAD 基线 29 行 | 能力方向与 goals 重叠，且夹任务 ID／状态，不能原样并入 goals | 内容迁入 goals／standards／todo 后退役 |
| trackers/index.md | 14 行 | 导航中夹状态与规则叙述，易形成第二张状态表 | 改为纯导航 |
| goals/ 五稿 | index 21 行；四服务稿 60／56／54／56 行 | 索引复制摘要与服务关系，知识图谱与存储对账方向缺唯一落点 | 索引纯导航；服务能力与长期方向归四稿 |

### S1～S5 收口对照

- **S1**：上表逐份列体量、重叠点与风险，证据时点为 2026-11-28 收口前；roadmap 体量取 Git HEAD 基线，其余取工作树实读。
- **S2**：todo／completed 保留，project-status 瘦身，roadmap 退役，index 纯导航，goals 承载服务能力；唯一事实源边界写入 ADR 0041 与两份标准。
- **S3**：project-status 只记总体阶段；历史进展归 completed 与归档壳；新增禁表格、禁端口级明细、固定四章节与自证变异用例。
- **S4**：ADR 0034 转正并迁入 design，ADR 0041 先立后改；docs 目录退役与移动均按用户 2026-11-28 批准执行。
- **S5**：归档后治理契约 121 passed、根全量 1046 passed、tracker 定向 20 passed，Ruff 全绿，`git diff --check` 无空白错误；零业务代码、零 DDL、零子项目改动、零 git 写操作。

## 验证与验收

- 定向红灯：`tests/contract/test_standard_governance.py`、`test_design_documents.py`、`test_goals_document_contract.py`、`test_tracker_governance.py`。
- 定向绿灯：上述四份加 `test_adr_governance.py`、`test_plan_governance.py`、`test_document_structure.py`、`test_markdown_links.py`、`test_code_document_mapping.py`。
- 全量门禁：根 `pytest`、`ruff check backend tests`、`tests/contract` 串行执行并保留真实输出。
- 结构复核：standards 精确 7 份＋index；design 白名单包含 goals 契约；trackers 精确四份；goals/index 无摘要与服务关系正文；project-status 无任务 ID、服务表或执行槽。
- 验收判据逐条对照 completed.md REQ-199；S1～S5 全部达成，REQ-184 的未结项不并入本任务。

## 回滚

- 文档回滚按本轮文件清单逐项进行；并行会话已修改的文件先备份再恢复，不使用 `git checkout --`、`git reset --hard` 或清理命令。
- goals 契约迁移若未完成，保留原 standards 文件并保持 ADR 0034 的转正执行状态可见，不制造两个正本。
- roadmap 只有在 goals 内容迁移、链接清扫和守护完成后才删除；删除前保留 Git 锚点与内容去向记录。

## 关闭与归档

- REQ-199 的 S1～S5 全部达成，2026-11-28 按 Achieved 关闭；壳 Retain 归档至 `history/plans/2026-11/`。
- REQ-183／191 按各自冻结判据同批 Achieved 收口；REQ-184 的 W9 仍有未结背景，保持 In Progress，不借本任务关闭。
- 关闭结果与逐 S 证据写入 completed.md；todo 移除三行，plans/index 补归档导航；未提交 git。
