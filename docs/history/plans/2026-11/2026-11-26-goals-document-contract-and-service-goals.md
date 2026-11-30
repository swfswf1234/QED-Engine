# goals 文档标准与四服务目标稿（goals-document-contract-and-service-goals）
<!-- HIST-SUMMARY
任务ID：REQ-191
主题：goals 文档标准与四服务目标稿
结论：Achieved
关闭日期：2026-11-28
承接文档：goals 文档结构契约
-->


状态：Completed
关闭结果：Achieved
任务类型：A
最后更新：2026-11-28
关联 ADR：[ADR 0034](../../../adr/0034-goals-document-structure-contract.md)（goals 五层结构，Accepted）；[ADR 0033](../../../adr/0033-management-components-model-spend-and-rag-boundary.md)（8900 目标边界）
关联设计：[goals 文档结构契约](../../../design/goals-document-contract.md)（已确认）
关联 Tracker：`docs/trackers/completed.md` REQ-191（父任务：REQ-050）
归档判定：Retain

## 目标与成功标准

建立 goals 文档的五层结构标准，并按同一结构整理 8900、8901、8902、8903 四份服务目标稿，使长期目标、能力基线、当前缺口与任务台账各归其位。成功标准的唯一正本见 completed.md 的 REQ-191 行；原 S1～S5 已在关闭时逐条对照，未改写。

## 范围与非目标

- 范围：goals 专项标准、Accepted ADR 0034、四份服务目标稿与总索引、标准/文档/Agent 导航、目标稿契约测试、REQ-191 计划与台账承载。
- 同步核对 todo 中现有服务大任务，只在目标稿写能力缺口，不复制任务编号、状态、判据或实现顺序。
- 非目标：不开始业务代码、前端构建、格式转换、数据库写入或子项目代码修改；不改动其他任务的既有成功标准；不执行 git 写操作；未获用户确认前不转正，本轮转正以 2026-11-28 用户确认为准。

## 前置条件

- 已确认五层结构及“服务边界/服务目标面向整个服务”的语义。
- 已读取现行文档治理、任务生命周期、ADR 治理与测试门禁。
- 8900 目标内容以 ADR 0033 为准；四服务事实由当前目标稿、架构/设计和 todo 现有承载共同约束。
- 契约测试先红后绿；契约初始按暂定管理，2026-11-28 用户确认后转正并迁入 design。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 建立 Proposed ADR 0034 与 REQ-191 独立计划/台账承载，登记普通任务轮条目 | 已完成 |
| W2 | 新增 goals 契约测试并在旧结构上取得红灯 | 已完成 |
| W3 | 建立 goals 文档标准，同步标准白名单、文档目录白名单、测试守护面与导航 | 已完成 |
| W4 | 按五层结构重写四份服务目标稿与 goals 总索引 | 已完成 |
| W5 | 跑目标稿契约、标准/ADR/计划/台账治理、链接与差异检查，归因并行在途失败 | 已完成 |
| W6 | 交用户审核四份目标稿与标准；按评审意见修订后再决定 ADR/标准转正与任务收口 | 已完成（2026-11-28 用户确认转正；契约迁移与收口批门禁通过） |

## 过程与证据

- 2026-11-26：确认 REQ-191 未被占用、ADR 下一编号为 0034；REQ-183 原范围不含 standards 实质新增，因此独立立项，不扩载既有任务。
- 2026-11-26：新增 `tests/contract/test_goals_document_contract.py`，对旧目标稿运行得 `5 failed, 1 passed`；失败覆盖五层结构、基线双子层、待开发表、旧结构与任务 ID/链接越界。
- 2026-11-26：goals 标准、标准/文档白名单、AGENTS 路由、testing 守护面、code-map 与导航已同步；四份目标稿及索引改为五层，Tracker 既有课程/教程能力归入当前现状，8903 原型流程移出 goals。修正探测器把“文档状态”误判为任务状态的问题后，goals 契约 `6 passed`。
- 2026-11-26：goals、标准、文档结构、ADR、计划与台账定向门禁 `48 passed`；全量 `tests/contract` 为 `98 passed, 2 failed`。失败分别来自当前工作树并行归档移动后的历史/跨仓链接，以及并行新增 `tests/test_retrieval.py` 未入根测试白名单，均未改动他人文件。
- 2026-11-26：本轮 18 个文件共 421 个本地相对链接检查 `missing=0`；修正 AGENTS 中已迁至 `docs/design/frontend/` 的旧前端设计链接。`git diff --check` 通过，9 个新增文件末尾换行与行尾空白检查 `0` 问题。
- 2026-11-26：用户确认优化口径：8902 以文档解析和知识点梳理为核心，突出本地模型切分、多教程课程结构及公式图片渲染；8903 在既有页面和模块上追求美观、流畅、简洁易用、流程清晰。向量数据库写入与 RAG 检索问答仍归 8900，不改变 ADR 0033。
- 2026-11-26：目标基线统一为“功能｜核心功能点｜目标基线（怎么确认完成）”，待开发功能统一为“功能缺口｜目标指引”。新增表头契约先得 `2 failed, 5 passed`，同步标准、ADR 0034 与四稿后得 `7 passed`；定向治理与 code-map 映射 `53 passed`。
- 2026-11-26：优化后全量 `tests/contract` 为 `99 passed, 2 failed`，仍为并行归档断链与 `tests/test_retrieval.py` 白名单问题；本轮 421 个本地链接 `missing=0`，`git diff --check` 与契约测试 lint 通过。
- 2026-11-28：用户确认 goals 契约转正并迁入 design，standards 最终形成 7 份＋index。ADR 0034 改 Accepted，四稿与索引转已确认；standard／design／ADR 定向 `17 passed`，goals 与 code-map 定向 `11 passed`，tracker／goals／标准／设计／结构／链接联合定向 `45 passed`。
- 2026-11-28 收口：S1 ADR 0034 先以 Proposed 登记、用户确认后转 Accepted；S2 契约迁入 design，standards／design 白名单、AGENTS 路由与守护面同步；S3 四稿及索引按五层落稿且无任务 ID、计划指针或实现顺序；S4 首轮 goals `5 failed, 1 passed`、迁移批次 `9 failed, 28 passed`，归档后最终治理契约 `121 passed`、根全量 `1046 passed`；S5 用户审核先于转正，零业务代码、零 DDL、零 git 写操作。归档后 Ruff 全绿，`git diff --check` 无空白错误。

## 验证与验收

- `PYTHONUTF8=1 D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract/test_goals_document_contract.py -q`
- `PYTHONUTF8=1 D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract/test_standard_governance.py tests/contract/test_document_structure.py tests/contract/test_adr_governance.py tests/contract/test_plan_governance.py tests/contract/test_tracker_governance.py tests/contract/test_markdown_links.py -q`
- `PYTHONUTF8=1 D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract -q`
- `git diff --check`；逐份核对五层结构、任务同步边界与本轮文件链接。
- 验收判据逐条对照 completed.md REQ-191；S1～S5 全部达成，W6 用户审核与转正顺序保持可追溯。

## 回滚

本轮只改文档与契约测试。若目标稿或规则未通过审核，按本轮差异逐文件恢复至修改前内容；若引用并行会话改动，先备份再回退，不使用会覆盖他人未提交工作的整树重置。ADR 0034 已按 2026-11-28 用户确认转为 Accepted；若需回滚转正，先经用户确认并保持契约单一正本，不静默删除证据。

## 关闭与归档

W1～W6 全部完成，用户审核通过后 ADR 0034 已转 Accepted，goals 契约已迁入 design；REQ-191 按 S1～S5 逐条达成，2026-11-28 以 Achieved 关闭，壳 Retain 归档至 `history/plans/2026-11/`。既有任务判据未随审核回写，未提交 git。
