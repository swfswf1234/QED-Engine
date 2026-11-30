# 文档优化（ordinary-tasks-round）

状态：In Progress
任务类型：B
最后更新：2026-11-30
关联 ADR：[ADR 0016](../history/adr/v1.1/0016-todo-registration-one-task-one-plan.md)、[ADR 0020](../history/adr/v1.1/0020-task-closure-cadence-and-thin-registration.md)、[ADR 0021](../history/adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)、[ADR 0032](../history/adr/v1.1/0032-functional-task-model.md)、[ADR 0036](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)、[ADR 0039](../adr/0039-demo-gate-and-current-schema-rebuild-tiers.md)、[ADR 0040](../adr/0040-standards-boundary-guides-and-subproject-git.md)、[ADR 0042](../history/adr/v1.1/0042-architecture-result-document-contract.md)、[ADR 0043](../adr/0043-delegated-cross-project-execution.md)
关联设计：[admin-console.md](../design/frontend/admin-console.md)（W1 落点：控制台破坏性操作确认框文案契约）、
[service-hosting.md](../design/service-hosting.md)（启停单元与状态判定口径）、
[文档治理规范](../standards/doc-governance.md)、[代码规范](../standards/code-standards.md)、
[三项目四服务总体架构](../architecture/four-service-architecture.md)、[API 契约](../architecture/api-contracts.md)、
[数据库总设计](../architecture/database-design.md)、[代码与设计映射表](../architecture/code-map.md)（W39 落点）
关联 Tracker：`docs/trackers/todo.md` REQ-050
归档判定：Retain
长期滚动：无终态

本壳保留归并关系与 W35 及以后的工作项与取证；W1～W34 历史批次及其过程证据已于 2026-11-30 收拢至[历史批次归档](../history/plans/2026-11/2026-11-30-ordinary-tasks-round-history-batches.md)。

## 目标与成功标准

**背景**（用户裁决 2026-09-29）：零散小修此前散挂在各主线轮次或仅留 design-bugfix-log，缺一个可登记的收口位置。2026-11-26 功能任务模型确立后，本方向归并为 REQ-050 文档优化长期任务。

**当前身份（2026-11-27，ADR 0036）**：REQ-050 为长期任务，与 REQ-062、REQ-100 同放 `### 长期任务` 单表，类别列直接写“长期任务”；普通任务轮收纳普通任务、修复任务与跨项目支持任务。

**目标**：持续优化文档结构、治理规范、代码架构审核、ADR 整理、历史文档与临时产物治理，以及 QED-Engine 开发指引；每项进入执行的普通任务、修复任务与跨项目支持任务有明确父任务、结束目标和收口证据。

**成功标准**：正本在台账 [todo.md](../trackers/todo.md) 的 `### 长期任务` 单表 REQ-050 行的「成功标准」列，本壳不复制判据条目（[ADR 0023](../adr/0023-todo-row-carries-scope-and-criteria.md)）。各判据的验收手段见「验证与验收」节，执行进展与取证见「过程与证据」节。

## 范围与非目标

- 范围：QED-Engine 文档与开发治理的结构优化、准确性修复、历史整理、tmp／logs 清理边界、代码架构审核、文档治理规范与 ADR 治理优化；已登记的 REQ-183、REQ-184、REQ-191 与 REQ-046 按其独立壳执行。
- 非目标：不再把普通任务轮当作默认承载轮；不替代具体普通任务、修复任务与跨项目支持任务的计划与判据；不承载业务功能重构；Axiom-Flow／QED-Tracker 侧问题按跨项目协作规范另发请求。

## 前置条件

- 条目具备可复现现象或明确的设计偏差描述（无复现路径的先取证再登记），并已回指 REQ-050 或另一唯一父任务。
- 进行中或待验收的普通任务、修复任务与跨项目支持任务合计受五执行槽限制；优先收口已有任务，再启动下一项。
- 前端条目需 8903 dist 可重建以便浏览器实测；后端条目用 QED_env 解释器跑门禁。

## 工作项（历史批次）

| 条目 | 类别 | 内容（根因一句话 + 落点） | 状态与证据 |
| --- | --- | --- | --- |
| W1～W34（历史批次，已收口归档） | — | 历史批次登记行（W1～W34 与占位行）于 2026-11-30 按用户裁决收拢至 [历史批次归档](../history/plans/2026-11/2026-11-30-ordinary-tasks-round-history-batches.md)，本表只保留 W35 及以后条目 | — |
| W35 / REQ-191 | 治理（ADR + standards + 契约守护 + goals 文档） | 目标稿结构漂移且混入任务事实：四服务各用不同骨架，8900/8902/8903 仍含细分目标、实现顺序与任务指针。落点＝Proposed ADR 0034、goals 文档结构契约、`test_goals_document_contract.py`、四份目标稿与总索引、治理白名单和导航；执行与取证留在 REQ-191 独立壳 | 进行中（2026-11-26 登记）：REQ-191 独立壳已建立，守护对旧稿先红 `5 failed, 1 passed`；ADR/标准/目标稿与门禁按壳 W3~W6 推进，未转正、未收口 |
| W36 / REQ-183 v1.1 指南文档梳理 | 治理（独立壳承载，回填历史登记表） | 按 ADR 0021「归并不删壳」承载：REQ-183 的执行记录、工作项与取证继续留在独立壳 [v1.1 指南文档梳理](../history/plans/2026-11/2026-11-25-v11-guide-documentation-survey.md)；范围＝四服务现状、目标差距、历史主题归类、todo/goals 提案与待裁清单；本行只补登记锚（原壳 :322/:336/:351 已载承载关系），不复制正文 | 已登记（2026-11-25；本行 2026-11-27 回填）：用户裁决 Q1～Q13 已落，goals 待审核稿、四轮台账框架、最小导航与原型流程已落地；完整契约 92 passed／2 failed，两项为并行存量（Tracker 归档断链、检索测试白名单）；不进入功能编码，未答项不默认采纳。执行与逐条证据见独立壳与本表过程与证据 2026-11-25 W36 行 |
| W37 / REQ-050 ADR 整体梳理 | 治理（当前 ADR 与历史 ADR 全量判别；稳定文档承接；归档；治理契约） | 用户 2026-11-27 令：结合当前稳定文档判别 ADR 能否沿用、是否已改变或仅属临时决定，保留结论载入固定文档，临时与过期件归档。先形成 36 份判别矩阵、目标 ADR 配置与精确归档清单，确认后再移动；不新增普通任务、不占执行槽、不提交 | 判别、稳定承接与归档已执行：当前 14 份 ADR、v1.1 归档 15 份、v0.1 历史 11 份；ADR 0034 仍 Proposed；0027／0030 业务语义待用户后续裁决，不阻塞 W38 的规范与引导收敛 |
| W38 / REQ-050 standards、ADR、架构与引导收敛 | 治理（standards 实质规则、文档结构、技能薄化与契约守护） | 用户 2026-11-27 裁决：最终 standards 为 7 份＋index，goals 契约待 ADR 0034 转正后迁 design；Qoder／DSH 双端保留，本轮只梳理 Qoder；根 agent 对子项目 git 统一绝对禁止；0027／0030 改文档或改实现留待后续确认；guides 结构测试只校验必需文件子集。落点＝ADR 0040、standards、guides/local-dev、AGENTS、五枚 QED skills 与契约测试 | 已收口（2026-11-28，仅 W38 工作项；REQ-050 长期任务继续）：ADR 0040 Accepted；standards 当前 8 份（7 份已确认＋goals 契约暂定），local-dev 迁 guides，代码追溯并入 code-standards；Qoder 五件套已薄化，DSH 四件套由其他 Agent 优化后本会话只审核、未覆盖；根全量 pytest 1045 passed、治理契约 120 passed、Ruff All checks passed。不提交、不推送；0027／0030 与 ADR 0034 保持既定待裁边界 |
| W39 / 三项目 architecture 结果契约收敛 | 治理（ADR + standards + architecture + API/数据库实证 + code-map + 三项目契约） | 用户 2026-11-28 确认：architecture 只存设计结果，正文仅保留设计状态并只关联稳定文档；根 7／Tracker 5／AF 5；前端／后端按 v1.0 口径 Accepted；逐 API 以源码、OpenAPI、HTTP 三源核验存在性与意义；正式 QED 库只读核对 16 表结构；规则入稳定文档后归档 ADR 0042。落点＝ADR 0042、两标准、三项目 architecture、code-map、API／数据库／映射契约测试 | W39.0 已验收并继续；W39.1／W39.2／W39.4／W39.5／W39.6 已完成（2026-11-29），其中 W39.4／W39.5 经独立审查退回并回修、复核无阻断后完成；W39.3 进行中，受保护 DDL 过程编号已定位，待 W39.7 同批清理文档与代码注释。W39.6A 已获执行授权，Tracker 100 宽回执、三项目 DDL、根全量门禁与只读 preflight 均已通过；多轮独立复核阻断已回修，正式库于 2026-11-29 23:59:02 完成原子切换、23:59:10 通过验收。2026-11-30 结果复核确认现库 16 表结构差异 0、备份哈希与 `qed_rollback` 旧副本一致、LLM 表内容未变，驱动与审计回归 `182 passed`。观察窗内保留备份与回滚副本；W39.7 根侧文档与映射已收敛，子项目差异按责任线移交 |

### W39 实施拆解

> 本节是 W39 的执行计划，不是新增任务实体；总体承载仍为 REQ-050 长期任务，API 实证复用 REQ-046 的独立计划。W39.0 已获用户验收并继续；W39.1／W39.2／W39.4／W39.5／W39.6 已完成（W39.4／W39.5 经独立审查退回、回修与复核）；W39.3 根侧结果化已完成，子项目遗留按 W39.9 责任线移交；旧形式契约修复归 W39.8；W39.6A 正式库重建、切换、验收与结果复核均已完成；W39.7 根侧 259 个受管模块双向映射与受保护 DDL 注释已收敛，Tracker／AF 差异已盘点并移交，观察窗与删除门保持独立。

| 条目 | 执行内容 | 产物与验收 | 状态 |
| --- | --- | --- | --- |
| W39.0 端到端最小 demo 门 | 选根仓库只读端点 `GET /api/v1/papers/books`，完成「源码路由 → 8900 OpenAPI → 8900 HTTP → 8901 上游 `GET /books?kind=paper` → 8903 消费方 → API 文档条目 → code-map → 语义契约用例」闭环；先补一条会失败的端点用途／响应形状守护，再修到绿。全程只读，不触发下载、解析或模型调用 | 单端点证据表、真实状态码与响应字段摘要、消费方定位、先红后绿输出；形成可复用的核验模板 | 已完成（2026-11-28），用户验收「没有问题，继续下一项」 |
| W39.1 治理规则与守护先红 | 按 ADR 0042 修改 `doc-governance.md`、`code-standards.md`、AGENTS 与相关导航；把 architecture 元数据、稳定关联、禁过程编号、文件集合、端点清单／分类计数、code-map 双向覆盖写成契约。architecture 与 design 的元数据规则分开，前端／脚本纳入根受管范围 | 新守护对现状取得预期红灯；规则正文唯一，索引只导航；不把 ADR 关联重新写回 architecture | 已完成（2026-11-28），待用户验收；对象层红灯按 W39.2／W39.3／W39.4／W39.7 保留 |
| W39.2 三项目结构与英文命名 | 根仓库保持 7 份；Tracker 由 6 份收敛为 5 份：`system-overview.md` → `overview.md`、`api.md` → `api-contracts.md`，`main-line.md` 的稳定主链路并入 overview、流程细节归 design、历史叙事归 history 后删除该文件；AF 保持 5 份，`api.md` → `api-contracts.md`。执行前展示精确移动／删除清单并取得当次确认，同批重算全部相对链接、测试白名单与索引 | 三项目各只剩目标文件集合；根 7＋Tracker 5＋AF 5＝17，索引 3、正文 14；无断链、无兼容空壳 | 文件与文档链接已完成（2026-11-28）：根 7／Tracker 5／AF 5，AF 当前文档与根 history 链接已同步；子项目测试白名单与源码 docstring 按授权边界移交责任线 |
| W39.3 architecture 结果化 | 三项目正文只保留 `设计状态`，删除实现状态、最后更新、确认状态、关联代码／测试／ADR；`关联文档` 只指稳定 `design/`、`standards/` 等文档。根前端／后端设计状态按用户确认落 `Accepted`；总体、API、数据库与 code-map 同步清理过程编号、规划段落、历史批次和现网读数。稳定项目名称、端口、表名与端点路径不误删 | 过程编号守护归零；正文只描述当前边界与契约；过程事实可在 plans／history 追溯 | 进行中：根侧结果化与受保护 DDL 注释清理已完成，过程编号复扫归零；Tracker／AF 的测试旧引用与源码 DesignRef 按 W39.9 责任线移交，不冒充三项目均完成 |
| W39.4 三服务逐 API 实证 | 以各服务实际 FastAPI app routes／OpenAPI 为机器清单，不沿用文档总数；逐端点记录 `service, method, path, source, operation_id, purpose, consumer, request_schema, response_schema, errors, read_write, lifecycle, source_check, openapi_check, http_check, conclusion`。GET／HEAD／OPTIONS 可安全实调；POST／PUT／PATCH／DELETE 只用 OpenAPI、非法参数 422、TestClient 或隔离临时环境证明存在，不在正式库执行写操作。无消费方端点逐项标为兼容保留、过渡或待裁移除 | 根、Tracker、AF 三份端点台账；总数＝分类计数之和＝文档条目数；每条均有存在性与意义结论；根现有 142 条与 Tracker 50 条作为审查基线，不作为真源 | 已完成（2026-11-29）：根 142／Tracker 50／AF 35（34 公共＋1 条件管理）；三服务 source／live／document 公共集合一致，131 条写端点实调数为 0；独立审查发现的台账旧状态语义已回修并复核 |
| W39.5 API 契约正文对齐 | 按 W39.4 台账重写稳定契约：补齐真实端点，删除不存在或未设计条目，修正请求／响应形状、状态字段、错误语义、状态码与读写边界。根清理规划端点与历史执行段；Tracker 修正课程详情 dict、`BookStatus` 四态、`download_state`、dry-run 实际链路等已证漂移；AF 区分激活指针与可见读面，核对 `scope=failed` 与 manifest 读写的真实契约。行为差异只登记修复／移交，不顺手改业务代码 | 每篇 API 文档可由机器清单逐项验证；分类计数准确；过渡／兼容项有明确理由；无语义性假承诺 | 已完成（2026-11-29）：三篇正文与分类已对齐；独立审查发现的根 `download_state` 迁移、AF 可见读面／manifest 写回与五处过程编号已修，两条新增语义守护转绿，独立复核无阻断；未修实现差异逐项登记，旧形式契约归 W39.8 |
| W39.6 正式 QED 库只读结构对账 | 使用已批准连接只读核对正式 `qed` 库：`information_schema`、`SHOW COLUMNS`、`SHOW INDEX`、`SHOW CREATE TABLE` 与迁移指针；对账 16 表的集合、列名／顺序、类型／宽度、可空性、默认值、索引、外键、collation。重点复核 `qt_sources.book_id VARCHAR(100)` 与 `qt_books.book_id VARCHAR(32)` 的目标宽度。任何 ALTER／DML 不在本工作项执行 | 表级／列级差异报告，区分「文档错」「实现／库错」「待用户裁决」；运行行数、体积、迁移执行过程移出 architecture；结构修正另走 D 类人工窗口 | 已完成只读对账（2026-11-29）：16/16 表、无额外表、索引／外键差异 0；最终结构 DIFF 为 `qed_knowledge_point` 缺 3 列且 collation 不符、`qed_llm_calls` 两列类型偏窄；57 处列序差异按 §7.2 归预期。`qt_sources` 100／`qt_books` 32 宽度冲突列待裁决。未执行 ALTER／DML，修正另走 D 类人工窗口 |
| W39.6A 正式 QED 库重建设计 | 参考 `qed_test` 与根 `database-design.md`，设计正式 `qed` 的备份、结构重建、数据迁移、切换、回滚与备份删除；`qed_test` 仅作结构参照，正式数据默认来自最终停写后的 `qed` 备份；`qed_llm_calls` 只 ALTER、不 DROP | 形成可执行的 D 类 runbook；覆盖停写、独立备份与恢复演练、影子库、逐表校验、原子切换、回滚和独立删除门；未决项单列，不擅自裁决 | **重建已执行完成（2026-11-29 23:59）**：停写四服务后按 runbook 顺序执行 preflight→backup（725KB dump）→restore（用户裁决剔除 `qt_sources` 孤儿 13 行，40→27 行，留痕于 state）→build（15 表 MATCH）→migrate（共有列哈希逐表一致）→rename-drill（前进+反向归零）→prepare-cutover（含 `qed_llm_calls` 原位扩宽 MEDIUMTEXT）→cutover（单条原子 RENAME）→verify（`validation_pending=false`）。执行驱动本轮回修：回滚对象证据契约、restore 采纳路径会话门、CHECK_CONSTRAINTS ENFORCED 兼容、drill 按拓扑哈希等，最终回归 `176 passed`。冒烟：16/17 表齐（含指针）、新列 `aliases/narrative_ref/angles/hidden` 齐、kp collation 全 `utf8mb4_0900_ai_ci`、孤儿 0、`qt_books.book_id varchar(100)`、`qed_rollback` 旧数据完整可回滚、`qed_rebuild` 已清空。API 冒烟：health/知识点列表/课程/论文/领域全部 200（此前两个 500 的知识点端点已恢复）。四服务已按 8900→8901→8902→8903 重启并全部 online。备份保留在 `dataset/backups/2026-11-29-w39-6a-qed-rebuild/`，删除走独立 D 类门 |
| W39.7 数据库与 code-map 收敛 | 根 `database-design.md` 保持全库 16 表列级正本；子项目数据库文档只写建表面、迁移机制与实现镜像。根 code-map 扩展覆盖 `backend/qed_engine/`、`tests/`、`web-ui/src/`、`scripts/`；Tracker／AF 按各自规则覆盖 `src/` 与 `tests/`。清除 code-map 与 DDL 注释中的过程叙事；若 DDL 文本与代码 SQL 常量受测试逐字保护，同批只清理注释常量，不改 SQL 行为 | 受管模块正向／反向覆盖完整；文件头 DesignRef 与测试可定位；无过程编号叙事；数据库正文不含运行现状 | 进行中（2026-11-30）：根侧完成。code-map 新增前端／脚本 169 条，受管 259 个模块正向／反向恰好一次；5 个脚本补 DesignRef，映射守护由 `1 failed, 2 passed` 转 `3 passed`。五张受保护 DDL 只清理注释，文档逐字契约 `21 passed`；根定向回归 `385 passed`，变更文件 Ruff 通过。根全量 pytest `1061 passed in 228.71s`，正式门禁 `ruff check backend tests` 为 `All checks passed!`。Tracker 旧 32 宽说明、映射与 ORM 注释，AF `api.md` 旧测试引用、幽灵路径、反向覆盖与源码 DesignRef 差异均移交责任线，未改子项目代码或执行其 git |
| W39.8 语义与形式契约 | 更新根 `test_architecture_documents.py`、`test_code_document_mapping.py`、`test_api_endpoint_inventory.py`、`test_design_documents.py`；端点提取改用 FastAPI routes／OpenAPI，不依赖单一装饰器正则。子项目由各自责任线更新对应契约，补充响应形状、状态字段、dry-run、版本可见性与读写副作用用例；先红后绿，并做探测器自证与变异校验 | 形式门禁＋语义门禁同时通过；测试数字按文件／用例实数记录，不以退出码代替 worker 结果 | 根侧已完成（2026-11-30）：端点探测器改为真实 FastAPI routes／OpenAPI 双源，142 条一致；新增动态路由探测器自证与生产入口 `include_router` 组装顺序守护，空实现变异产生 `5 failed, 4 passed` 后恢复。根形式与语义契约合计 `36 passed`，Ruff 通过；子项目旧形式契约与语义用例按 W39.9 移交 |
| W39.9 跨项目分责与回执 | 根仓库先完成总规则、总架构、总数据库与根端点台账，再向 Tracker／AF 发出精确差异清单；子项目正文、测试与必要代码由各自责任线实施。根仓库不执行子项目任何 git 命令，不越权改子项目业务代码；跨项目只核对稳定契约与回执，不把对方排期写成本地关闭前置 | 三项目规则一致、文件集合达标、接口指针互指；每项差异有归属与回执；未回执项明确移交，不冒充完成 | 根侧移交清单已完成（2026-11-30）：Tracker 9 项、AF 10 项均登记精确文件／证据、责任线与回执状态；未收到责任线完成回执，子项目门禁保持待对方提供，不冒充三项目均完成 |
| W39.10 全量验证、独立审查与收尾 | 根仓库串行运行契约、全量 pytest、Ruff；无前端代码变化时不跑浏览器门。Tracker／AF 各自运行完整门禁并提交本责任线证据。独立审查只读核对计划判据、API 台账、数据库差异与链接；规则被稳定文档和测试完整承接后，将 ADR 0042 巩固归档到 `history/adr/v1.1/`，状态仍 Accepted，同步重算链接 | 根与子项目门禁实数、独立审查结论、ADR 归档链接、W39 收口证据；未解决的行为／结构差异保持开启或移交 | 根侧验证与 ADR 0042 归档已完成（2026-11-30）：治理／端点／链接／映射／设计契约 `73 passed`，根全量 pytest `1064 passed in 178.07s`，Ruff `All checks passed!`，`git diff --check` 无错误；三服务台账按当前运行事实恢复，live 统一核验 `status=PASS`、`failures=[]`。独立只读复核无阻断，指出的历史链接残缺已修复。Tracker／AF 各自完整门禁与回执、W39.6A 观察窗及备份／临时库删除门仍独立待完成，故不宣称 W39 整体关闭 |

### W39.9 跨项目移交清单

> 本节先记录根仓库只读核对形成的移交基线；用户 2026-11-30 明确委派根侧执行后，根仓库按 ADR 0043 在授权范围内完成代码、测试与文档回修。根仓库仍不执行任何子项目 git，也不把对方排期写成本地关闭前置。

| 编号 | 责任线 | 差异与证据 | 对方动作 | 回执状态 |
| --- | --- | --- | --- | --- |
| T-01 | QED-Tracker | `docs/architecture/database-design.md` 仍称 `qt_books.book_id` 为 32 宽；ORM 与正式库均为 100 宽 | 修正文档宽度说明，补定向契约 | 待回执 |
| T-02 | QED-Tracker | `orchestration/` 六个源码只有目录行覆盖，未逐文件映射 | 按对方受管规则补 code-map 与 DesignRef | 待回执 |
| T-03 | QED-Tracker | 八个测试未进入 code-map | 补测试映射与反向覆盖守护 | 待回执 |
| T-04 | QED-Tracker | `db/models.py` 注释含任务与轮次过程叙事 | 只清理注释，保留 ORM 行为 | 待回执 |
| T-05 | QED-Tracker | `tests/test_schema_mysql_smoke.py` 列集合缺 `meta`、`download_state` | 更新 schema 冒烟期望并回归 | 待回执 |
| T-06 | QED-Tracker | API 正文仍写 `courses@v8`，实际提示词管线为 `courses@v9` | 对齐稳定契约并补版本语义用例 | 待回执 |
| T-07 | QED-Tracker | `code-map.md` 仍关联历史区文档 | 改为当前稳定 DesignRef | 待回执 |
| T-08 | QED-Tracker | 子项目 architecture／API／映射形式契约仍需按结果文档规则更新 | 由对方运行自身完整门禁并返回实数 | 待回执 |
| T-09 | QED-Tracker | 子项目语义契约需补响应形状、状态字段与 dry-run 副作用守护 | 先红后绿并做探测器自证 | 待回执 |
| A-01 | Axiom-Flow | 三份契约测试仍读取已改名的 `docs/architecture/api.md` | 改为 `api-contracts.md` 并更新白名单 | 待回执 |
| A-02 | Axiom-Flow | `api/main.py`、`api/admin.py` DesignRef 仍指旧文件名 | 同步文件头与 code-map | 待回执 |
| A-03 | Axiom-Flow | code-map 契约读取不存在的 `### 非受管配置`，实际为 `### 路径边界` | 修正契约标题并补失败自证 | 待回执 |
| A-04 | Axiom-Flow | 路径边界表含 `llm_client.py`、`fallback/`、`database.py`、`web/` 四个幽灵路径 | 删除或替换为真实路径 | 待回执 |
| A-05 | Axiom-Flow | code-map 缺 filesystem → 映射反向覆盖；精确 DesignRef 标记覆盖不足 | 补双向覆盖与文件头守护 | 待回执 |
| A-06 | Axiom-Flow | ORM 与基础迁移注释仍称 kp 无写者，实际 `repositories.py` 有写者 | 清理过期注释，不改行为 | 待回执 |
| A-07 | Axiom-Flow | 注释仍称 `target_id=node_id`，实际为 `target_id=gen_batch` | 修正注释与结构契约 | 待回执 |
| A-08 | Axiom-Flow | 基础迁移称所有 event 行创建／更新时间相同，正文已区分 parse event | 对齐注释与迁移语义 | 待回执 |
| A-09 | Axiom-Flow | 数据库文档仍含运行语义与完整列清单，当前契约依赖八章四表骨架 | 先调整契约，再收敛为实现镜像，避免直接删守护 | 待回执 |
| A-10 | Axiom-Flow | 子项目形式与语义契约需补版本可见性、读写副作用等用例 | 由对方运行自身完整门禁并返回实数 | 待回执 |

### W39.6A 正式 QED 库重建（已执行完成，观察窗已验收）

> 用户已于 2026-11-29 确认开始动正式库并全程授权执行；2026-11-29 23:59 正式切换完成并通过全部验收（见上表 W39.6A 行与本节过程证据）。用户于 2026-11-30 确认观察窗通过并授权删除最终备份、`qed_rollback` 与三个临时库；删除执行仍须通过独立删除门并取证。执行过程中发现的孤儿行（`qt_sources` 13 行引用不存在的书）经用户裁决从重建库剔除、原样保留在备份与 `qed_rollback` 中可回溯。执行驱动回修后的完整回归为 `176 passed`。

#### 1. 事实基线、目标与红线

| 项目 | 设计结论 |
| --- | --- |
| 正式库现状 | 2026-11-29 只读快照为 MySQL 8.0.45、16/16 目标表＋`alembic_version`，指针 `20261106_0001`；`qed_knowledge_point` 缺 `aliases`/`narrative_ref`/`angles` 且 collation 仍为 `utf8mb4_unicode_ci`，`qed_llm_calls.prompt`/`response` 仍为 `TEXT` |
| `qed_test` 定位 | 只读盘点为 12/16 表，缺四张 `af_*` 与 Alembic 指针，`qed_knowledge_point` 还缺 `hidden`，并保留旧 collation 与窄类型；因此只作运行形状参照，不能作为完整建表模板 |
| 正式数据源 | 默认只来自停写后取得的正式 `qed` 备份；`qed_test` 数据不得进入正式库。若用户另裁测试库数据源，须先冻结映射、冲突、覆盖与回滚规则，并作为新的执行门 |
| 结构正本 | 根 `docs/architecture/database-design.md` 与各所有权方当前建表面；`qed_test` 不能覆盖正本 |
| 表物理对象红线 | `qed_llm_calls` 属外部写方例外档：保留同一物理表，只做 `TEXT`→`MEDIUMTEXT` 的扩宽 ALTER 与注释对齐，绝不 DROP 重建 |
| 宽度裁决 | 用户 2026-11-29 裁定 `qt_books.book_id` 由 `VARCHAR(32)` 扩到 `VARCHAR(100)`，`qt_sources.book_id VARCHAR(100)` 保持；最新指令明确授权根会话完成 Tracker 这一模型改动。模型、数据库定义、100 字符回归与 Tracker 全量门禁回执已关闭，不构成备份前阻断 |
| 注释范围 | 重建后的表/列注释以当前建表面输出为准；不把 W39.3 的过程编号清理混入本次数据库窗口 |
| 数据规模 | 正式库当前业务行数远小于 `qed_test`，两组数据不可混用；执行时重新读取行数与内容哈希，不以本节快照作为迁移验收值 |

目标表按所有权分为三组：

| 所有权方 | 表 | 影子库构建面 | 迁移方式 |
| --- | --- | --- | --- |
| QED-Tracker 受托建表 | `qed_domain`、`qed_course`、`qt_knowledge`、`qt_books`、`qt_sources`、`qt_tasks`、`qt_selections` | Tracker `Base.metadata.create_all`，不使用可能 DROP 漂移表的 `ensure_schema` | 从最终备份恢复库做 data-only 迁移 |
| QED-Engine | `qed_knowledge_point`、`qe_learning`、`qe_question`、`qe_attempt` | 根 `services/learn/{knowledge,base,practice}.py` 的 `CREATE_TABLE_SQL` | 从最终备份恢复库做 data-only 迁移；新增列按目标默认值/NULL 落值 |
| QED-Engine 外部写方例外 | `qed_llm_calls` | 不新建、不 RENAME；始终保留在 `qed` 同一物理表 | 保留原行与原物理对象，停写后仅在 `qed` 原位扩宽 ALTER |
| Axiom-Flow | `af_books`、`af_operations`、`af_pages`、`af_kp`、`alembic_version` | AF Alembic 线性链升级到 `20261106_0001` | 四表 data-only 迁移；指针由迁移链生成并核对 |

#### 2. 执行前必须关闭的门

1. **授权门**：用户明确批准本节及实际执行日期，并逐项确认服务停启、备份、临时库创建/删除、`qed_llm_calls` 原位扩宽、数据导入、RENAME 切换、回滚与备份删除范围。
2. **数据边界门**：默认确认 `qed_test` 只作结构参照、不贡献正式数据；若改为数据源，须另附逐表映射与覆盖规则。
3. **宽度裁决门**：已关闭。方案裁为 `qt_books.book_id VARCHAR(100)`＋`qt_sources.book_id VARCHAR(100)`；用户授权根会话完成 Tracker 模型改动，模型、数据库定义、100 字符回归及 Tracker 全量门禁回执均已交付，根总数据库定义与三项目 DDL 静态编译已同步。
4. **观察窗门**：确定切换后的观察时长与回滚责任人；建议默认 24 小时，未定时备份与 `qed_rollback` 不得进入删除门。
5. **工具门**：备份、恢复、逐表哈希、影子构建与 RENAME 脚本须先在隔离库完成演练，并通过修复后的重新独立复核；现有 `backend/database/backup-qed.ps1` 缺 SHA-256、完整性断言与恢复演练，不得原样作为正式执行脚本。
6. **门禁门**：根仓库全量 pytest `1056 passed in 181.25s`、契约 `129 passed in 0.76s`、Ruff `All checks passed!` 已通过；Tracker 本轮全量 `836 passed, 1 skipped`、Ruff 通过。AF schema、ORM、迁移与启动测试由各责任线提供本轮证据。重门禁不并行，避免内存压力造成假红。
7. **停写门**：8900/8901/8902 停止，排空在途下载、解析、梳理、判分与外部写方；人工确认没有计划任务、连接池或其他进程继续写 `qed`。

#### 3. 备份与恢复演练

备份唯一落点为 `dataset/backups/<执行日期>-w39-6a-qed-rebuild/`，仓库内不设备份位。建议产物：

| 文件 | 内容 | 必须校验 |
| --- | --- | --- |
| `database.sql` | `SHOW CREATE DATABASE qed` 的库级字符集/collation 定义 | 与执行时库定义一致 |
| `tables.sql` | `mysqldump qed` 的 17 张 base table、triggers 与数据；routines/events 不作为迁移对象，存在即在 preflight 拒绝 | 退出码 0、非空、含全部表、含结束标记 |
| `manifest.json` | 时间、MySQL 版本、SQL mode、库/表/列/索引/外键快照、Alembic 指针、逐表行数与内容哈希、文件字节数与 SHA-256 | 可机器重放，无密钥 |
| `commands.log` | 已脱敏的命令、退出码与阶段时间 | 不含密码、连接串密钥或响应正文 |

执行要求：

- 在最终停写后备份；`mysqldump` 使用单事务、quick、hex-blob、utf8mb4，并直接写结果文件，避免 PowerShell 管道编码或退出码被遮蔽。
- Python、SQLAlchemy/Alembic 与 MySQL CLI 连接统一固定 `STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION`、UTC、外键／唯一性检查开启、utf8mb4 客户端／结果／连接字符集及 `utf8mb4_0900_ai_ci` 连接 collation；manifest 的 `source_session` 同时记录 global/session SQL mode、global/session timezone、system timezone 与 event scheduler，恢复入口拒绝缺失或漂移的旧 manifest。全局值只取证，不在本窗口改写服务器全局配置。
- 凭证从根 `.env` 读取，通过受保护的临时 defaults 文件或进程环境传入；不得放在命令行参数、日志或异常中。
- 先计算备份文件 SHA-256，再把 `tables.sql` 恢复到隔离库 `qed_rebuild_source`；库级定义按 manifest 创建，不依赖 `init-qed.sql` 的旧默认 collation。
- 恢复后逐表比较行数、确定性内容哈希、索引、外键与 Alembic 指针；任一不一致即停止，正式库保持停写或恢复旧服务，不进入重建。
- `qed_rebuild_source` 即后续 data-only 迁移的权威来源，保证迁移对象正是已验证备份，而不是停写期间可能变化的活库。

#### 4. 影子库构建与数据迁移

临时库名固定为 `qed_rebuild_source`、`qed_rebuild`、`qed_rollback`；失败现场通过带时间戳的 dump 与 `qed_rebuild` 中保留的新业务表承载，不创建 `qed_failed`。名字必须逐字核对，禁止通配符或模糊匹配。

1. 创建三个临时库，字符集/collation 按根数据库定义逐表设置；记录创建前都不存在。
2. 在 `qed_rebuild` 执行 Tracker `Base.metadata.create_all`、根四张 `CREATE_TABLE_SQL`、AF Alembic 到 head；不调用 Tracker `ensure_schema`，不启动任何服务。
3. 对 15 张需迁移业务表执行 data-only 导出/导入，排除 `qed_llm_calls` 与 `alembic_version`；使用完整列名 INSERT，目标新增列取默认值/NULL，源多出未知列或目标约束冲突时直接失败。
4. 保持外键检查开启。唯一物理外键为 `qt_sources → qt_books`，先导 `qt_books` 再导 `qt_sources`；发现孤儿行即停止，不通过关闭外键检查掩盖问题。
5. 在目标 `utf8mb4_0900_ai_ci` 下验证 `qed_knowledge_point` 唯一键无碰撞；collation 变化导致重复时停止，不自动去重。
6. 所有 JSON 列执行 `JSON_VALID`；逐表比较行数，对源库与目标共有列计算确定性内容哈希，目标新增列另核默认值/NULL。哈希按主键稳定排序、类型标记 NULL/文本/二进制/时间值，分块流式计算，不依赖内存中的全表结果。
7. 结构验收忽略物理列序，逐项核对列名、类型/宽度、可空性、默认值、完整 EXTRA、生成表达式、CHECK 约束、索引前缀／方向／可见性、外键、表级与列级 collation；注释漂移单独披露但不作结构阻断，因为 Tracker ORM 注释含 `REQ/QED` 过程编号，而 architecture 结果文档禁止此类编号。
8. 从源库 `SHOW CREATE TABLE` 记录并恢复各表 `AUTO_INCREMENT` 高水位；迁移验收与最终持锁验收均比较源／目标高水位，不能只依赖 `information_schema` 的缓存统计值。
9. 迁移按表续跑：目标表为空才执行整表事务复制；目标表非空时共有列哈希必须与恢复源完全一致，否则停止并拒绝覆盖。每表完成后原子记录进度，最终仍执行全量结构、内容、JSON、外键与默认值验收。

完成上述步骤后，服务仍保持停写，进入静态审计表扩宽：

- `qed_llm_calls` 始终留在 `qed`，不参与任何正式或隔离 RENAME；只在 `qed` 原位执行 `prompt`/`response` 到 `MEDIUMTEXT` 的扩宽 ALTER 与注释对齐。
- ALTER 前在同一持锁连接读取源结构、16 表内容哈希与 `qed_llm_calls` 的 `AUTO_INCREMENT` 高水位并持久化；随后解锁，再执行原位 ALTER。由于 ALTER 可能释放表锁，不假设 ALTER 期间仍冻结。
- 比较 ALTER 前后 `qed_llm_calls` 行数与内容哈希，ALTER 后断言高水位不降；中断续跑必须能恢复持久化基线，不自动缩窄或移动该表。
- 再次核对 `qed` 为 16 张业务表＋`alembic_version`，`qed_rebuild` 为 15 张重建业务表＋`alembic_version`，`qed_rollback` 为空，指针为 `20261106_0001`。

#### 5. 切换、冒烟与回滚

切换前必须在同版本隔离库演练完整 RENAME 序列。MySQL 8 不使用 `RENAME DATABASE`；正式切换只接受一条多表原子 `RENAME TABLE`：

1. 同一条语句将 `qed` 的 15 张旧业务表与 `alembic_version` 移到 `qed_rollback`，并将 `qed_rebuild` 的 15 张新业务表与 `alembic_version` 移到 `qed`；`qed_llm_calls` 始终留在 `qed`，不参与 RENAME。
2. 执行前在同一写锁连接内复核源备份基线、目标结构、目标新增列默认值、逐表内容哈希与自增高水位；服务必须停写且无活动事务。
3. RENAME 失败时 MySQL 保证整条语句不改动；响应丢失或进程中断则按三库真实表集合恢复状态标记，不重复执行切换。
4. RENAME 已返回后，无论停写门或结构验收是否失败，都保留切换后拓扑并记录 `validation_pending=True`，不执行第二次 RENAME 或自动反向补偿；需要回退时转入本节显式回滚流程。
5. 启动顺序为 8900→8901→8902；8903 只消费 8900。启动后先核对 Tracker 没有意外改写 `qt_tasks` 在途状态，再做只读冒烟。

隔离 RENAME 演练除表集合与内容哈希外，必须在前进后、反向前验证确定性 schema 指纹：列与类型、完整 EXTRA、生成列、CHECK、索引前缀／方向／可见性、外键规则、Alembic 指针与 `AUTO_INCREMENT` 高水位；外键 `referenced_schema` 必须指向表当前所在库。基线、前进态与恢复态三组指纹须持久化，前进态必须等于基线结构按 RENAME 配对后的映射，恢复态必须与基线完全一致；缺证据或任一漂移即阻断正式切换。演练只移动 15 张业务表与指针，`qed_llm_calls` 始终留在 `qed_rebuild_source`，其结构单独守护、内容纳入完整逐表哈希；前进态源库因此同时含新业务表与静态 LLM 表。反向 RENAME 已提交但响应丢失时，按真实拓扑与持久化意图只补验收，不再次 RENAME。

冒烟与验收：

- 三服务 health 与安全 GET 全部通过；此前两个知识点 GET 必须由 500 恢复为 200。
- 16/16 表、Alembic head、无缺列/多列、索引/外键/collation 与目标一致；15 张迁移表行数及共有列内容哈希与最终备份一致，目标新增列默认值/NULL 另核，`qed_llm_calls` 与停写时一致。
- `qt_sources` 无孤儿、JSON 全部有效、唯一键无冲突；`qed_test` 的结构指纹与行数保持不变，证明未被写入或用作数据源。
- 写路径只在隔离库或用户另行授权的正式 canary 中验证；本轮默认正式库只做只读冒烟。

回滚触发：任一表/列/索引/外键/collation 不符、行数或哈希不一致、JSON/唯一键/外键失败、关键 GET 仍 500、服务无法启动、数据损坏、密钥泄露或人工判定不可接受。

回滚顺序：

1. 停止三服务；先对当前新 `qed` 再做一次完整备份并校验，保留所有切换后新写入。dump 必须非空、含结束标记并核验字节数与 SHA-256；随后在 `qed_rebuild` 隔离恢复，逐表比对 `SHOW CREATE`、Alembic 指针、外键与内容哈希，通过后才清空隔离库并允许回滚 RENAME。恢复失败或响应丢失时保留进度，按真实拓扑续跑，不得提前回滚。
2. 以一条多表原子 RENAME 将当前 `qed` 的新业务表与指针移到 `qed_rebuild`，将 `qed_rollback` 的旧业务表与指针移回 `qed`；`qed_llm_calls` 保持在同一物理表 `qed.qed_llm_calls`，不迁移、不缩窄。
3. 验证旧结构、旧数据与 `qed_llm_calls` 哈希，重启服务；`qed_rebuild` 中其他表的新写入由人工逐表对账，禁止自动回放。
4. 回滚响应丢失或进程中断时按真实拓扑识别已完成回滚，只补做验收，不重复 RENAME；RENAME 已返回后的验收失败只保留回滚后拓扑并重试验收，不自动反向补偿；拓扑无法识别时保留现场，禁止猜测表位置。
5. 只有 `qed_rollback` 不可用或 RENAME 无法恢复时，才启用最终备份做灾难恢复；该最后手段可能重建 `qed_llm_calls`，须再次获得明确批准，不与例行回滚混用。

#### 6. 备份与回滚副本删除

删除是独立 D 类子操作，不与切换成功自动绑定：

1. 新库通过全部验收与观察窗，用户书面接受后才进入删除评估。
2. 先删除临时 dump 文件时，`qed_rollback` 必须仍完整可用；记录最终结构快照、逐表行数/哈希与备份 SHA-256 到本壳。
3. 默认规则要求先取得并恢复演练一份“已验收新库”备份，无第二份已验证备份时不得删除最后回滚副本。用户 2026-11-30 在确认观察窗通过后，明确授权删除本轮的 `qed_rollback`、三个临时库与最终备份，构成该默认门槛的一次性显式豁免；不推广为后续重建的默认流程。
4. 若 `qed_rebuild` 保留了切换后新业务表，先完成新写入对账；未对账前不得删除。
5. 每次删除前列出精确文件或精确库名，逐次取得用户确认；不使用递归通配符，不删除 `qed_test`，不触碰 `dataset/` 其他内容。
6. 备份目录只在内容清空后按精确路径删除；删除结果与保留的验收证据写回本壳。

#### 7. 本轮未决项与授权清单

- 数据边界按已确认默认执行：`qed_test` 只作结构参照，不向正式库贡献数据。
- 正式库重建与切换已于 2026-11-29 23:59 完成；2026-11-30 结果复核通过：16 张目标业务表结构差异 0，`af_books` 仅预期物理列序差异；缺列、索引、外键、宽度、collation、LLM 列宽与孤儿行问题均已消除。备份文件字节数／SHA-256 与 state 一致，`qed_rollback` 15 张旧业务表的 SHOW CREATE、内容哈希、高水位与停写备份一致，`qed_llm_calls` 内容哈希未变。驱动与审计隔离回归 `182 passed`。
- Tracker `qt_books.book_id VARCHAR(100)` 的模型、定义、测试与门禁回执已关闭；三项目 DDL 静态编译 `ready_for_database_build=true`。历次独立复核发现均已回修并通过正式执行验证；M2 保留 fail-closed 停写策略，因为 `DB IS NULL` 连接仍可用全限定名写 `qed`。
- 用户已于 2026-11-30 确认观察窗通过，回滚责任与可接受结果以该验收回执为准；备份、`qed_rollback` 与三个临时库的删除已获明确授权，只待删除门执行与结果取证。
- 是否将正式 canary 写入纳入执行授权；默认不写。
- 临时 dump、`qed_rollback` 与 scratch 库的删除时点已由用户裁为观察窗通过后执行；默认分两门，不一次性删除。

**安全与操作边界**：正式库写阶段已按用户授权完成；当前只做 W39 收尾、文档同步与已授权删除门，不执行新的正式库 DDL/DML、不触碰 `dataset/` 其他内容、不停启服务。`qed_test` 仍只读参照、不作正式数据源。不提交、不推送、不 reset/clean；文件移动/删除逐次确认；子项目 git 一律禁止。

## 过程与证据

> 本节是本轮各条目的执行与取证正本（[ADR 0023](../adr/0023-todo-row-carries-scope-and-criteria.md)
> 决定 5）：每条带日期戳，记录「做了什么、证据在哪、下一步条件」。台账行只写任务描述与固定
> 成功标准，进展不写回 todo。登记表「状态与证据」列的历史叙述保留作承证，不重复抄录。

| 日期 | 条目 | 过程与证据 |
| --- | --- | --- |
| 2026-11-28 | W39 立项与改造计划编制 | 用户确认三项目 architecture 目标结构、结果文档元数据、稳定关联、禁过程编号、前端／后端 v1.0 Accepted、逐 API 实证与正式 QED 库只读一致性核验，并同意先立治理 ADR、规则入稳定文档后归档。ADR 0042 已 Accepted 并登记索引；W39 在 REQ-050 既有长期壳承载，不新增任务实体，API 实证复用 REQ-046 独立计划。本轮只完成规划制品，未改 architecture 正文、standards 正文、测试、业务代码、数据库或文件位置；W39.0 demo 门待用户评审后执行。 |
| 2026-11-28 | W39.0 单端点端到端最小 demo | 用户令「开始执行」后，仅对 `GET /api/v1/papers/books` 完成只读实证：根路由固定 `kind=paper`，8900 OpenAPI 3.1 的 operationId＝`list_paper_books_api_v1_papers_books_get`，仅暴露 `domain_id`/`course_id`，200 schema 为数组；8900 与 8901 `GET /api/v1/books?kind=paper` 均返回 200 空数组且逐行一致，不匹配领域过滤也均返回 200 空数组；8903 经 `listPaperBooks()` 消费领域论文栏。新增语义守护先红（缺用途、消费方、上游、读写、查询参数、生命周期），最小补齐 API 条目与 code-map 后转绿。验证：端点清单 `3 passed`，相关 API／客户端 `174 passed`，契约全量 `122 passed`，Ruff `All checks passed!`；相关测试首次收集受本机 `NO_PROXY=[::1]` 解析错误阻断，改为测试进程内 `localhost,127.0.0.1` 后通过。demo 探针仅访问回环地址，未访问 dataset、未写数据库、未调用模型、未改业务代码。用户验收原话「没有问题，继续下一项」，随后进入 W39.1。 |
| 2026-11-28 | W39.1 治理规则与守护先红 | 将 architecture 结果文档契约写入 `doc-governance.md` AR-01～AR-07，并把 code-map 受管范围扩展为后端、测试、前端与脚本；architecture 与 design 元数据规则分离，AGENTS 与导航只保留单一规则指针。新增／扩展三项目文件集合、结果元数据、稳定关联、过程编号、端点总数／分类计数、code-map 双向覆盖守护。规则正本守护单独转绿 `1 passed`；初版定向红 `13 failed, 34 passed`，修正测试自身根路径、索引变量、分类正则与缺文件错误形态后，三项目定向红 `9 failed, 20 passed`；规则相关四文件 `1 failed, 26 passed`（唯一失败为 architecture 索引对象层预期红）；五测试文件 Ruff `All checks passed!`；全量契约 `12 failed, 115 passed`。12 项红灯均属计划内对象层差异：Tracker 旧集合／缺目标 overview 归 W39.2，旧元数据／旧索引／过程编号／缺稳定关联归 W39.3，端点声明 128、分类 6/3/46/27/20/27 与总表及源码 142、分类 6/3/46/28/20/39 不符归 W39.4／W39.5，前端／脚本未入 code-map 归 W39.7；数据库旧元数据随 W39.3 清理，结构对账仍归 W39.6。未为求全绿提前改 architecture 正文或业务代码，未移动／删除文件，未访问 dataset／数据库／外部模型，未执行子项目 git；并行工作树其他 WIP 不计作本轮完成证据。证据写入后复跑：计划／规则／台账契约 `38 passed`，全量契约仍为 `12 failed, 115 passed`（失败集合与上述归属逐项一致），Ruff `All checks passed!`。 |
| 2026-11-28 | W39.2 文件整理与引用同步 | Tracker `system-overview.md` 改名 `overview.md`、`api.md` 改名 `api-contracts.md`；`main-line.md` 的稳定主链路并入 overview 后删除，原件备份于 `tmp/w39.2-main-line-20261128.md.bak`，未新建 history 文件。用户经 AskUserQuestion 明确授权本轮仅做 AF 文档整理后，AF `api.md` 改名 `api-contracts.md`；未改 AF 源码或测试，未执行任何子项目 git。Tracker 当前 Markdown、README、AGENTS、ADR、guides、design、standards、completed 与根四服务架构共 18 文件完成 59 处旧路径替换；AF 当前文档及根文档（含 history）另有 35 文件完成 88 处替换，三项目 history 保留原文件名。Glob 复核根 7／Tracker 5／AF 5，共 17 份；AF 当前文档旧路径计数 0。根全量契约最终 `117 passed, 10 failed`，三项目文件集合全部转绿；10 项剩余失败归 W39.3／W39.4-5／W39.6-7。Tracker 文档门禁 `13 passed, 2 failed`，失败为 `REQUIRED_CURRENT_DOCS`／`DESIGN_DOCS` 仍含旧路径；AF 固定文档与架构契约 `28 passed, 10 failed`，失败均为测试硬编码 `api.md`；AF Markdown 链接契约 `1 passed`；证据写入后计划／规则／台账契约 `38 passed`，文件集合定向 `1 passed`，根 `git diff --check` 无错误（仅 LF→CRLF 警告）。移交 Tracker 责任线：`tests/test_documentation.py` 白名单与 `src/qed_tracker/api/main.py` docstring；移交 AF 责任线：`test_fixed_document_form.py`、`test_architecture_documents.py`、`test_code_document_mapping.py`、`test_api_v1_contract.py`、`test_db.py`、`test_service_scripts.py` 及 `src/axiom_flow/api/{admin,main}.py`、`scripts/axiom_flow_service.py` 的旧路径。未改业务代码、未访问 dataset／数据库／外部模型、未提交。 |
| 2026-11-28 | W39.3 正文结果化与验证 | 三项目 architecture 正文头部已收敛为仅 `设计状态`＋`关联文档`，索引只导航；根前端／后端保持 Accepted。清理根 API／数据库／code-map、Tracker API／code-map、AF API／database／code-map 的实现状态、历史决策标签与规划措辞，保留稳定端口、表名、端点、六列映射、DesignRef、关联测试及 AF `KA/PP/PM/MI` 条文编号；Tracker 索引用途中的“关联测试”改为“回归测试”后，根文档结构契约转绿。最终正式过程编号复扫：Tracker 0、AF 0；根数据库仅 7 处，全部位于 `test_database_design_ddl_matches_code_verbatim` 逐字保护的 SQL 注释（文档 511、514、600–604 行，源 `services/learn/knowledge.py:53,56` 与 `services/llm/call_log.py:22,39-42`）。另有 8 处同类过程标签位于受保护 DDL（文档 671、738、741、742、746、752、821、833 行，源 `services/learn/base.py:33` 与 `services/learn/practice.py:72,75,76,80,86,112,124`），包括 `本轮端点拒绝`、`M6`、`M-3`、`M1 UI-1`、`缝 1/2/4`。因此“过程编号归零”与“不改业务代码且 DDL 逐字不变”当前不能同时满足，W39.3 保持进行中，交由已列 W39.7 的代码 SQL 注释清理或后续契约裁决处理，未擅自改码或降低判据。验证：根 architecture `17 passed, 4 failed`；code-map `2 passed, 2 failed`；端点清单 `3 passed, 1 failed`；design `2 passed`；文档结构修复后 `8 passed`；计划 `8 passed`；台账 `20 passed`；根 Markdown 链接 `1 passed`；根全量契约 `120 passed, 7 failed`。7 项失败归因：1 项 W39.3 DDL 阻塞，2 项旧措辞断言（`index 当前无写者`、`不是设计正本`）与 1 项跨仓稳定链接 `relative_to` 判定缺陷归 W39.8，1 项端点 128/142 计数归 W39.4／W39.5，2 项前端／脚本 code-map 未覆盖归 W39.7。Tracker 文档门禁 `13 passed, 2 failed`，失败仍是旧文件白名单；AF 固定文档形式 `20 passed, 11 failed`、architecture `2 passed, 5 failed`、code-map `4 passed, 1 failed`，失败为旧 `api.md`／旧元数据／旧标题及既有图标签契约，归 W39.8；AF Markdown 链接 `1 passed`。未改业务代码或测试，未访问 dataset／数据库／外部模型，未执行子项目 git，未提交。 |
| 2026-11-28 | W39.4 根 8900 端点实证台账 | 以运行中 `/openapi.json`（124 paths／142 operations）与 142 条 AST 源码路由为机器真源，端点总表 142 行，三者集合完全一致；方法分布 POST 61／GET 61／PATCH 9／DELETE 5／PUT 6。逐端点台账 142 行通过必填字段、唯一性与 GET／写方法校验；61 条 GET 全部安全实调且不读取响应体，状态为 200×25／404×31／422×3／500×2，81 条写端点未调用，仅以 OpenAPI＋源码证明存在。生命周期复扫为在用 132／过渡 4／兼容保留 4／待裁移除 2；8 个无当前消费端点均有处置理由。根 API 正文总数由 128 改为 142，分类改为 6／3／46／28／20／39，补入无独立前端消费的保留面，端点清单契约先 `4 passed`。字段级请求核验另发现 `POST /knowledge/{knowledge_id}/confirm` 正文误写“无 body”，新增失败契约后补齐 `textbook_ref`、`exercise_ref`、`textbook_intro`、`exercise_intro` 四个可选字段，复跑端点契约 `5 passed`。两条稳定 500（`GET /learn/knowledge-points` 与 `GET /learn/knowledge-points/{kp_id}/narrative`）日志均为 `Unknown column 'meta' in 'field list'`，属正式库结构漂移，留交 W39.6／修复任务，本轮不改码或改库。状态码核验另发现书级与教程级 `fetch` 的正文及 8901 路由均为 202，8900 路由未声明 `status_code`、OpenAPI 实际为 200；属根适配实现漂移，同样只登记修复，不降低正文契约。证据快照暂存 `tmp/w39.4-root/`；根全量契约复跑 `122 passed, 6 failed`，128/142 计数失败已消除，余项仍为 W39.3 DDL 阻塞、W39.7 code-map 覆盖与 W39.8 旧契约。未访问 dataset／外部模型，未写数据库，未执行子项目 git，未提交。 |
| 2026-11-29 | W39.4 三服务逐 API 实证 | 在根 8900 既有证据上补齐 Tracker 与 AF：Tracker 源码 `app.routes`、运行 OpenAPI 与文档分类均为 50，方法分布 GET 17／POST 26／PATCH 4／DELETE 3，仅实调 `/openapi.json`、health 与两条目录 GET，33 条写端点调用数为 0；AF 源码 35＝34 公共＋1 条件管理，live OpenAPI 与公共文档均为 34 operation／30 path，17 条写端点调用数为 0，唯一 source/live 差集 `POST /api/v1/admin/purge` 为默认未挂载的条件管理端点。三份台账共 142／50／35 行，16 个必填字段缺失 0，method/path 与 operationId 均唯一。统一验证器最终 `status=PASS`、`failures=[]`：根与 Tracker 的 source/live/document 差集均为空，AF 公共集合差集为空，131 条写端点实调数为 0。证据位于 `tmp/w39.4-root/`、`tmp/w39.4-tracker/`、`tmp/w39.4-af/`，统一结果为 `tmp/w39.4-root/unified-verification.json`。未访问 dataset、公网或外部模型，未写正式数据库，未执行任何子项目 git。 |
| 2026-11-29 | W39.5 三项目 API 正文对齐与验证 | 根正文对齐为 142＝6／3／46／28／20／39，补教程确认四字段请求体，区分在用／过渡／兼容保留／待裁移除；稳定正文保持书级与教程级 fetch 的 202，登记 8900 实际 200 的实现漂移，两条知识点 GET 的 `Unknown column 'meta'` 500 移交 W39.6／修复线。Tracker 正文对齐为 50＝六组主线 43＋附录 7，分类 2／12／7／6／12／4；修正课程详情单对象、领域 dry-run 两步响应、三状态字段、BookKind 四值、七类任务与 `NO_COURSE_REF=422`，纠正三条实际有 8900 消费方的端点，Tracker→AF `/documents` 改为过渡消费面；未修 `explore_pending` 缺项、根 `update_domain(name=...)` 漂移、OpenAPI 弱约束与 `AxiomClient` 旧目标迁移。AF 正文公共分类补齐为 34＝1／6／15／12，补三项漏项，统一“激活指针”与“可见读面”，披露 manifest 每次写回和 chunks 条件写回，补齐图片媒体类型、400、DELETE 200、confirm 业务 422 与网关边界；F02／F04／F07～F11 只登记未修。验证：根端点契约 `5 passed in 0.03s`；Tracker 正文对齐 `checks=13 passed=13 failed=0`；统一核验 PASS。architecture 相关四门禁 `31 passed, 4 failed`，失败为跨仓稳定链接测试路径假设、W39.3 受保护 DDL 过程编号及 W39.8 两项旧语义断言；AF 旧契约组合 `32 passed, 16 failed`、Tracker 文档门禁 `12 passed, 3 failed`，均为旧文件名／元数据／骨架／跨仓豁免假设，未通过改子项目测试或恢复旧元数据凑绿。未改业务代码、数据库或子项目测试，未执行子项目 git，未提交。 |
| 2026-11-29 | W39.4／W39.5 独立审查退回与最小回修 | 独立只读审查发现三处阻断：根正文仍把 `mark_owned` 与下载四迁移按旧 `status` 描述；AF pages 仍随 `active_job_id`、manifest 漏写每次持久化写回；根正文残留五处过程编号。逐条对照 Tracker `knowledge_repository.py`／`api/main.py` 与 AF `api/main.py` 后确认审查成立：改为 `download_state` 迁移，pages 改为已解析页最多的可见版本且激活指针仅并列优先，manifest 标为读并写回；根台账同步两行。新增两条失败契约观察 `2 failed, 5 passed`，最小修正后根端点契约 `7 passed in 0.03s`，台账仍 142 行、必填字段缺失 0。计划当前状态由“已完成”改回回修中；此前 2026-11-29 证据作为初判历史保留，不改写。 |
| 2026-11-29 | W39.4／W39.5 回修复核与完成 | 第一次复核又发现根台账 register／start／fail／verify／cancel 五行仍复制旧 `status` 迁移；按源码全部改为 `download_state`，并补 register 的 409 `CONTENT_IDENTITY_CONFLICT`。复扫台账旧语义 0 行，142 行必填字段缺失 0。根端点契约最终 `7 passed in 0.03s`；live 统一核验 `status=PASS`、`failures=[]`，根 142／Tracker 50／AF 35（公共 34＋条件管理 1），131 条写端点实调数为 0；Tracker 正文对齐 `13 passed/13`。第二次独立只读复核结论＝无阻断，可据当前证据完成 W39.4／W39.5；两项状态改为已完成。W39.3 的 DDL 阻塞、W39.6～W39.10 未开始的范围不变。未改业务代码、数据库或子项目测试，未执行子项目 git，未提交。 |
| 2026-11-29 | API 文档与真实可调用性复核 | 用户要求确认 API 文档已对齐且存在真实可调用接口。三服务 live 统一核验再次 `status=PASS`、`failures=[]`：根 142／Tracker 50／AF 35 条台账，根与 Tracker 的 source/live/document 差集为空，AF 唯一 source/live 差集为默认未挂载的条件管理端点 `POST /api/v1/admin/purge`；131 条写端点实调数仍为 0。根端点契约 `7 passed in 0.03s`；三服务安全 GET 冒烟均 200。结论＝文档与真实路由集合已对齐、三服务存在真实可调用接口，但不能声称所有业务调用成功：两个知识点 GET 仍返回 500，只读复现为 `Unknown column 'aliases' in 'field list'`，与 W39.6 缺列结果对应。证据更新于 `tmp/w39.4-root/summary.md` 与 `unified-verification.json`；未写正式库、未调用模型、未访问 dataset、未执行子项目 git。 |
| 2026-11-29 | W39.6 正式 QED 库只读结构对账 | 以 `SET SESSION TRANSACTION READ ONLY`＋`START TRANSACTION READ ONLY` 连接正式 MySQL 8.0.45 `qed` 库，查询 `information_schema`、`SHOW CREATE TABLE` 与 Alembic 指针后显式回滚；未查询业务行数／体积，未执行 ALTER／DML。最终快照：16/16 表、无缺失／额外同族表、指针 `20261106_0001`、根代码 DDL 与文档逐字漂移 0、ORM 文档列形状漂移 0、索引差异 0、外键差异 0。结构 DIFF 两表：`qed_knowledge_point` 缺 `aliases`／`narrative_ref`／`angles`，表与 17 个字符列为 `utf8mb4_unicode_ci` 而目标 `utf8mb4_0900_ai_ci`；`qed_llm_calls.prompt`／`response` 为 `TEXT` 而目标 `MEDIUMTEXT`。`qt_sources.book_id` 实际 100、`qt_books.book_id` 实际 32 且外键存在，二者与文档一致但违反文档“等宽”规则，归待用户裁决的文档／设计冲突。57 处物理列序差异按 §7.2 归追加式演进预期；另有 33 处列注释、6 处表注释漂移。首次快照尚缺 `hidden`，最终快照已存在；本轮只读，变化来源不在证据内，最终以 13:19:22 快照为准。证据：`tmp/w39.6-schema/summary.md`、`schema-audit.json`、`audit_schema.py`。结构修正另走 D 类人工窗口，本轮不改码、不改库、不提交。 |
| 2026-11-29 | W39.3 受保护 DDL 过程编号分析 | 对五张逐字保护根侧 DDL 做文档／源码双向扫描：`qe_attempt`、`qe_learning`、`qe_question`、`qed_knowledge_point`、`qed_llm_calls` 均与渲染后 `CREATE_TABLE_SQL` 相等；受保护 SQL 注释共 16 处过程标记／15 行，其中 7 处标准过程编号、9 处过程标签，全部有源码对应。当前 `PROCESS_REFERENCE` 只捕获 7 处标准编号，不能覆盖 `M6`、`M-3`、`M1 UI-1`、`本轮`、`缝 1/2/4`。根数据库 architecture 另有 3 处 SQL 围栏外标准编号（`REQ-200`、`ADR 0027`、`REQ-200`）。候选 `R-6`／`R10`／`J1`／`R-4` 属历史计划标签，其中 `R10`／`R-4` 与当前注册表同名不同义，不应机械保留；应保留其业务语义、删除过程标签。单改文档会使 `test_database_design_ddl_matches_code_verbatim` 失败；最小安全处置是在 W39.7 或明确授权下同批清理文档与代码 SQL 注释，且不改变 SQL 行为。本轮只审计，未改 architecture、DDL 代码或契约测试。证据：`tmp/w39.3-ddl/summary.md`、`ddl-marker-audit.json`。 |
| 2026-11-29 | W39.6A 正式 QED 库重建设计 | 用户要求参考 `qed_test` 与数据库定义设计正式库备份、重建与删备份。按 D 类规则挂入 W39 既有壳，不新建计划、不改 todo 成功标准。新增 `tmp/w39.6-schema/audit_test_schema.py`，以只读事务同时快照 `qed_test` 与 `qed`；结果 `qed-test-audit.json` 显示测试库仅 12/16 表、缺四张 `af_*` 与 Alembic 指针，且缺 `hidden`、保留旧 collation 与窄类型，故不能作为完整模板。方案确定：正式数据默认来自停写后的 `qed` 备份，`qed_test` 只作结构参照；影子库按根定义与所有权方建表面生成；`qed_llm_calls` 保留物理表并只做扩宽 ALTER；15 表 data-only 迁移后逐表哈希，外键保持开启；表级 RENAME 切换，`qed_rollback` 与最终备份双回滚；备份删除拆为独立人工门。`qt_sources`/`qt_books` 宽度冲突、观察窗、测试库数据源与 canary 写入保持待裁。本轮只写计划与 tmp 证据，未备份、未执行 DDL/DML、未停启服务、未删除备份或文件、未提交。设计复核后补充：迁移表哈希按源目标共有列比对，目标新增列单独核对默认值/NULL。验证命令实报：`test_plan_governance.py`＋`test_tracker_governance.py` 共 28 passed，`test_markdown_links.py` 1 passed，`git diff --check` 无错误（仅 LF/CRLF 提示）。 |
| 2026-11-29 | W39.6A 执行授权与备份前阻断 | 用户确认“正式开始执行”，列宽裁为 `qt_books.book_id` 由 32 扩到 100、`qt_sources.book_id` 保持 100；`qed_test` 按默认只作结构参照。只读预检首次收集失败源于当前 `NO_PROXY` 同时含 `[::1]` 与 `::1`，httpx 0.28.1 报 `Invalid port ':1]'`；仅在测试进程移除该变量后全量门禁得到 `32 failed, 1025 passed`。归因为 31 项服务脚本元数据位于 docstring 外、1 项设计文档／code-map 主设计等值契约。本会话按授权把两个服务脚本元数据移入 docstring，暂调 `llm.ts`／`runtime.ts` 的 code-map 主设计，并移除配置文档关联代码中的脚本项；定向复测 `41 passed, 1 failed`。剩余失败证明多设计合法共享模块被“一代码只能归一个设计”的等值断言阻断；用户裁决契约修复移交并行责任线，本会话未改契约测试、未回退在途改动。Tracker 父列扩宽模型／定义／测试亦移交其责任线。当前暂停于备份前，未备份、未停启服务、未执行 DDL/DML/RENAME、未创建或删除临时库、未删除文件、未提交。证据：`tmp/w39.6-schema/preflight-gate.md`。计划／台账／链接契约复跑 `29 passed`，两个修复脚本 `py_compile` 与 Ruff `All checks passed!`，本轮触及文件 `git diff --check` 无错误（仅 LF/CRLF 提示）。 |
| 2026-11-29 | W39.6A 规范 DDL 编译与根定义同步 | 根数据库设计按用户裁决将 `qt_books.book_id` 的字段表和建表 SQL 改为 `VARCHAR(100)`，`qt_sources.book_id` 保持 100 并去掉宽度偏差措辞；64 宽逻辑引用不变。`build_target_ddl.py` 从 Tracker ORM、根 DDL 常量与 AF 两枚 Alembic 迁移离线渲染编译 15 张重建表，另保留 `qed_llm_calls` 物理表，目标共 16 表、指针 `20261106_0001`。本次实跑 `ready_for_database_build=false`：Tracker 模型仍为 `String(32)`，因此根定义与当前 Tracker 建表面的唯一结构失败为 `qt_books`；Tracker 自身文档相对其 32 宽模型无结构失败，AF 文档列失败为 0，五份根 DDL 常量与文档逐字相等。`execute_rebuild.py` 已通过 `py_compile`、Ruff 与非数据库 helper 检查，但未运行任何数据库阶段。未备份、未停启服务、未执行 DDL/DML/RENAME、未创建或删除库、未提交。 |
| 2026-11-29 | W39.6A 执行驱动独立审查回修 | 首轮独立只读审查发现 4 个阻断与 4 个重要问题：mysqldump 结束标记大小写、恢复输入未重验哈希、源库独有列被静默丢弃、切换补偿非原子且不完整；另补全连接停写、影子库显式 collation、哈希值／行边界、回滚审计基线。`execute_rebuild.py` 已改为长度分帧哈希、拒绝未知列、恢复前核验字节数与 SHA-256、`prepare-cutover` 停写与中间态持久化、`cutover` 单次原子补偿、`rollback` 单次原子 RENAME 并保留切换后 `qed_llm_calls`；回滚前拒绝超过原 TEXT 容量的审计行，成功后还原 TEXT 并逐表核对原 `SHOW CREATE` 与内容哈希。安全回归实跑 `7 passed in 0.58s`，`py_compile` 通过，Ruff `All checks passed!`。正式库只读复审仍为 16/16 表、指针 `20261106_0001`，差异仍限 `qed_knowledge_point`、`qed_llm_calls`、`qt_books`；Tracker 源码／文档仍为 32，故 DDL 就绪仍为 false。未运行任何数据库阶段、未停启服务、未提交。 |
| 2026-11-29 | W39.6A 执行驱动二次独立审查回修 | 更正上一证据行“成功后还原 TEXT”的过时表述：例行回滚保留 `qed_llm_calls` 同一物理表、切换后审计行与 `MEDIUMTEXT` 类型，不执行缩窄 ALTER。二次审查确认并回修：停写后以同一写锁连接核对源结构、指针与 16 表内容基线；切换以一条多表 `RENAME TABLE` 原子完成，失败时同连接反向原子补偿；回滚同时迁移新旧 Alembic 指针，LLM 表按目标 DDL 校验而不比较会变化的 `AUTO_INCREMENT`；回滚前完整备份并核验 mysqldump 结束标记，失败现场保留供人工对账，禁止自动回放。注释漂移继续披露但不作结构阻断，因 Tracker ORM 注释含 `REQ/QED` 过程编号，而 architecture 结果文档禁止此类编号；列类型、宽度、可空、默认值、自增、collation、索引、外键与表选项仍全部阻断。安全回归实跑 `13 passed in 0.58s`，Ruff `All checks passed!`，`py_compile` 通过。静态 DDL 对账仍仅 `qt_books` 因 Tracker 源／文档保持 32 而未就绪；未运行任何数据库阶段、未停启服务、未提交。 |
| 2026-11-29 | W39.6A 状态恢复、静态门禁与可恢复迁移 | 执行驱动二次审查剩余重要项已回修：state 改为同目录临时文件＋fsync＋原子替换；cutover/rollback 入口按三库真实表集合恢复丢失响应，切换后验收失败以反向原子 RENAME 补偿，回滚响应丢失只补验收不重复切换；所有数据库写阶段重新运行 DDL 编译器并要求当前 readiness，preflight/backup 强制 Alembic `20261106_0001`、16 表集合、无未预期视图/触发器；migrate 按表续跑，目标为空才整表事务复制，非空共有列哈希不一致即拒绝覆盖，并逐表持久化进度。计划正文同步为单条多表原子切换、`qed_llm_calls` 保留在 `qed` 且只扩宽、新表回滚后留在 `qed_rebuild`、失败现场用 dump 保留，删除 `qed_failed` 旧口径。验证实跑：驱动安全回归 `29 passed in 1.02s`，Ruff `All checks passed!`，`py_compile` exit 0；计划／台账／链接契约 `29 passed in 0.49s`。DDL 编译实跑仍 `ready_for_database_build=false`、exit 2，唯一宽度阻断仍为 Tracker 模型／文档 `qt_books.book_id VARCHAR(32)`，AF 文档列失败 0。未运行任何数据库阶段、未停启服务、未提交。 |
| 2026-11-29 | W39.6A Tracker 宽度回执与驱动恢复门加固 | 用户明确“确认开始动正式库，授权你将 Tracker 的 qt_books.book_id 改成 100”。Tracker 模型与数据库定义统一 100，新增父子列等宽及 100 字符主键落库回归；定向 `18 passed`，全量 `836 passed, 1 skipped, 9 warnings in 37.02s`，Ruff 通过、CLI `0.5.0`、catalog `["math-qe"]`。Tracker architecture 白名单、结果元数据与跨仓链接契约同批修复，未执行任何子项目 git。驱动测试 state 改为临时目录隔离；补运行／备份目录／manifest 绑定、丢失 cutover 响应恢复、持锁连接三库精确拓扑、回滚 LLM 持久化基线、目标新增列白名单、同版本隔离 RENAME 往返演练证据门；回滚前 dump 现须核验大小／SHA／结束标记，并在 `qed_rebuild` 隔离恢复比对结构、指针、外键和逐表哈希，通过后才清空隔离库并执行回滚 RENAME，支持恢复中断与校验完成后续跑。驱动完整回归 `52 passed in 0.76s`，Ruff `All checks passed!`；三项目 DDL 编译 `ready_for_database_build=true`、15 张重建表＋1 张保留物理表、结构失败 0；测试后仓库 scratch state 不存在。未运行任何数据库阶段、未停启服务、未提交。 |
| 2026-11-29 | W39.6A 根全量门禁与只读 preflight | 根仓库全量 pytest 实跑 `1056 passed in 181.25s`，契约全量 `129 passed in 0.76s`，Ruff `All checks passed!`；驱动完整回归 `52 passed in 0.76s`、Ruff 与 `py_compile` 均通过。三项目 DDL 编译再次 `ready_for_database_build=true`：15 张重建表＋`qed_llm_calls` 保留物理表，目标 16 表、指针 `20261106_0001`，根五份 DDL 与文档逐字相等，根／Tracker／AF 结构失败均为 0。只读 preflight 确认 8900／8901／8902／8903 均在监听，正式库为 MySQL 8.0.45、16 业务表＋`alembic_version`，备份目录及三个 scratch 库均不存在；仅在 `tmp/w39.6-schema/execution-state.json` 写入绑定 run_id `5cbe8e616b9b428986fd71698ca4dd3a` 的 preflight 阶段，`manifest_sha256=null`。未备份、未停启服务、未创建 scratch 库、未执行 DDL/DML/RENAME、未删除备份或临时库、未提交；独立审查结论待回。 |
| 2026-11-29 | W39.6A 首轮独立审查 6 项 Important 回修 | 独立只读审查确认无 Critical、6 项 Important：LLM RENAME 后 ALTER 前无法续跑；回滚复用旧 verified dump 且最终锁内未绑定当前新库；cutover 丢失响应后直接返回成功而未补验收；迁移未保留 AUTO_INCREMENT 高水位；结构验收遗漏 CHECK／生成表达式／索引前缀方向可见性与 EXTRA；manifest 缺 SQL mode 且迁移连接未固定会话语义。逐项核实后回修 #88～#93：prepare/reconcile 识别 LLM 已移动拓扑；rollback dump 在隔离库恢复并在最终写锁内重新绑定当前 16 表；cutover 恢复后强制完整 verify；manifest 记录 `source_auto_increment`，用 `SHOW CREATE TABLE` 读取、恢复并在迁移／切换验收；结构快照与文档解析器补齐 generation expression、CHECK、SUB_PART、方向、可见性和 EXTRA；Python／SQLAlchemy/Alembic／MySQL CLI 统一 init command，manifest 记录会话及全局时区／SQL mode／event scheduler，恢复拒绝缺失或漂移证据。#92 定向回归由 `9 failed` 到 `70 passed`，#93 扩展会话契约先 `17 failed`、补全局证据后 `6 failed`，最终驱动完整回归 `92 passed in 0.82s`，Ruff `All checks passed!`。三项目 DDL 仍 `ready_for_database_build=true`、结构失败 0。未运行真实数据库演练、未备份、未停启服务、未执行 DDL/DML/RENAME、未删除备份或临时库、未提交、未执行子项目 git；当前待重新独立复核。 |
| 2026-11-29 | W39.6A 第二轮独立复核阻断回修 | 第二轮独立只读复核发现 1 Critical／4 Important／1 Minor：COLUMNS 快照漏 `DATA_TYPE` 导致 JSON／迁移验收 KeyError；回滚 RENAME 已提交但客户端丢响应时误删意图与 LLM 基线；routines/events 被 dump 却不迁移；隔离 RENAME 只核表集合／内容而漏结构、外键库名、指针与水位；LLM ALTER 前无持久化高水位；只读审计连接未固定会话语义。逐项补回归后回修：快照补 `DATA_TYPE`、routines/events 清点与非空拒绝、dump 移除两类选项；回滚 RENAME 前持久化 `rename_intent`，异常按真实拓扑 reconcile；隔离演练新增确定性 schema 指纹与前进／恢复三组证据；LLM ALTER 前持锁读取并持久化高水位，之后断言不降且续跑强制基线；审计连接复用驱动 init command。定向红灯分别为 `1 failed`、`StopIteration`、`4 failed`、`2 failed`、`4 failed` 与 `AttributeError`，修复后驱动完整回归 `100 passed in 0.96s`，Ruff `All checks passed!`；三项目 DDL 编译 `ready_for_database_build=true`、15 张重建表＋1 张保留物理表、结构失败 0。未运行真实数据库演练、未备份、未停启服务、未执行 DDL/DML/RENAME、未删除备份或临时库、未提交、未执行子项目 git；当前待再次独立复核。 |
| 2026-11-29 | W39.6A 第三轮独立复核阻断回修 | 第三轮独立只读复核发现 1 Critical／2 Important／1 Minor，结论为不可放行：隔离 RENAME 的恢复源库实际含 `qed_llm_calls`，驱动却按 16 表建模；state/manifest 未绑定服务器身份；LLM 已移动且 progress 被补偿删除后续跑丢失高水位基线；完整备份已生成但 `backup` 阶段未记录时拒绝恢复。逐项补回归后修复：drill 源／目标与 RENAME 配对统一为完整 17 表；运行与 manifest 绑定规范化 host/port/database 及 MySQL `server_uuid`，所有写阶段复核；progress 缺失时从已完成 `prepare_cutover` 回补高水位；现有完整备份只读核验源绑定、结构、会话、内容哈希、水位、文件字节／SHA 与结束标记后采纳，不覆盖原件。另补旧 preflight-only state 入口：仅核心绑定完整且只有单一 preflight、无 manifest／身份时允许加载，身份只在 preflight 补绑，其他写阶段仍拒绝。定向回归先观察预期红灯；旧夹具补齐后驱动完整回归 `124 passed in 0.96s`，Ruff `All checks passed!`、`py_compile` exit 0；三项目 DDL 编译 `ready_for_database_build=true`、15 张重建表＋1 张保留物理表、结构失败 0。未运行真实数据库演练、未备份、未停启服务、未执行 DDL/DML/RENAME、未删除备份或临时库、未提交、未执行子项目 git；当前待再次独立复核。 |
| 2026-11-29 | W39.6A 第四轮独立复核回修与门禁复验 | 第四轮独立只读复核结论为不可放行（2 Critical／6 Important／2 Minor）。逐项核实后回修静态 `qed_llm_calls` 保留与切换／回滚拓扑、稳定 schema 比较、manifest 原子发布、完整恢复／构建现场采纳、隔离库中断恢复、阶段状态原子转换、隔离 RENAME 反向丢响应、迁移全表进度及正式切换提交后失败状态发布；新增回归暴露并修复 `stage_cutover` 异常分支漏传 `state`，确保 RENAME 已返回后只持久化待验拓扑、不自动补偿。M2 经源码核实保留 fail-closed：`DB IS NULL` 连接仍可用全限定名写 `qed`。驱动完整回归 `132 passed in 0.96s`；Ruff `All checks passed!`；`py_compile` exit 0；三项目 DDL 编译 `ready_for_database_build=true`、15 张重建表、16 张目标表、`qed_llm_calls` 保留，根／Tracker／AF 结构失败均为 0；计划／台账／链接契约 `29 passed in 0.48s`，全量治理契约 `129 passed in 0.75s`。计划同步为第四轮回修口径，待再次独立复核；未运行真实数据库演练、未备份、未停启服务、未执行 DDL/DML/RENAME、未创建或删除临时库、未提交、未执行子项目 git。 |
| 2026-11-29 | W39.6A 新一轮独立复核回修与门禁复验 | 两名独立只读复核合计确认 3 Critical／5 Important／1 Minor，结论仍为不可放行。逐项核实后回修：`stage_cutover` 放行正常 pre-cutover 并允许 aborted 后重试；post-cutover 丢失响应恢复必须存在精确匹配的持久化 RENAME intent；删除未投入生产但不安全的自动补偿函数，证据冲突时 fail-closed；回滚 dump 证据清理与锁内 LLM 基线改为一次原子状态转换；`stage_verify` 原子清除 `validation_pending`；正式切换最终持锁阶段重验 LLM 结构和自增高水位；恢复采纳补齐表集合、规范化库定义、views/triggers/routines/events 证据与比较；只读审计改为全库 BASE TABLE＋VIEWS 盘点，漏报非同族额外表与视图的缺口关闭。新增回归曾观察 `20 failed, 125 passed`，修复后依次为 `143 passed`、`151 passed`；补正式 cutover 成功／切换后停写失败／切换后结构失败三分支后，最终驱动与审计回归 `152 passed in 1.18s`。本次修改四文件 Ruff `All checks passed!`、`py_compile` exit 0；三项目 DDL `ready_for_database_build=true`、15 张重建表＋1 张原位保留表、六处父列引用均 100、结构失败 0；计划／台账／链接契约 `29 passed in 0.49s`、全量治理契约 `129 passed in 0.75s`。根目录裸 Ruff 扫描另见 `web-ui/tmp/` 未改动旧探针 18 项 UP020／E702，归并行存量；开发指南正式门禁 `ruff check backend tests` 实跑 `All checks passed!`。计划状态改为新一轮回修完成待复核；未运行真实数据库演练、未备份、未停启服务、未执行 DDL/DML/RENAME、未创建或删除临时库、未提交、未执行子项目 git。 |
| 2026-11-29 | W39.6A 执行驱动未登记回修回填与孤儿裁决 | 会话进场发现磁盘上 `execute_rebuild.py`／`test_execute_rebuild.py`（20:02/20:10）晚于计划登记（19:48），实跑 `7 failed, 169 passed`：测试已要求回滚 dump `restored_objects` 库对象证据与 restore 会话门，实现未跟上。回填实现并澄清契约：`restored_objects` 为可选证据（缺省跳过对象核对、存在时两侧规范化后比较）；restore 采纳已验证隔离库不强制实时会话核对（读得到且漂移即拒绝、读不到时新导入路径仍 fail-closed）。另修复 `parse_dump_values`／`split_dump_fields` 引号状态机存位置不存字面量的解析缺陷、`mysqldump` 不支持 `--init-command` 的客户端参数分裂、`CHECK_CONSTRAINTS` 缺 `ENFORCED` 列的服务器兼容回退（用户确认服务器未变更）、`audit_schema.compare_table` 在无 `referenced_schema` 文档键时的 KeyError、`stage_rename_drill` 按各库拓扑集合计算哈希、演练源库静态 LLM 表（未扩宽 TEXT）豁免目标结构校验、`require_stopped` 排除 event_scheduler 守护线程并核 `SHOW EVENTS`。孤儿取证：正式库 `qt_sources` 13 行（mathadvanced-b19～b23 五个 book_id）引用不存在的书，外键开启期间写入的存量漂移；用户裁决「剔除孤儿行」，实现 dump 级过滤并逐条留痕。驱动最终回归 `176 passed`、Ruff 通过。 |
| 2026-11-29 | W39.6A 正式库重建全链执行与切换完成 | 用户授权后按 runbook 顺序执行：停写门（8900/8901/8902/8903 全下线，含沙箱权限修复 dataset/backups 目录后创建）；`backup`（tables.sql 725664B、database.sql 128B、manifest 绑定 run_id `5cbe8e616b9b428986fd71698ca4dd3a`）；`restore`（剔除孤儿 13 行，隔离库 16 表 27 行 qt_sources，结构/指针/外键校验通过）；`build`（影子库 15 表全 MATCH，采纳已存在现场）；`migrate`（15 表 data-only，共有列哈希逐表一致、JSON 全有效、孤儿 0、新增列默认值符合）；`rename-drill`（前进 32 对 RENAME→指纹核对→反向 32 对→拓扑/哈希/指纹归零）；`prepare-cutover`（持锁基线：LLM 116 行哈希＋高水位 117，`qed_llm_calls` 原位扩宽 `prompt`/`response` 为 MEDIUMTEXT，内容哈希与高水位 ALTER 后不变）；`cutover`（23:59:02 单条原子 RENAME：15 旧业务表＋指针入 `qed_rollback`，15 新业务表＋指针入 `qed`，LLM 表不动）；`verify`（23:59:10 通过：`validation_pending=false`、回滚副本哈希核对通过、`qed_test` 未被触碰、结构 16 表全 MATCH）。冒烟：行数 qt_books 26/qt_sources 27/qt_tasks 31/qed_knowledge_point 96/qed_llm_calls 116；新列 aliases/narrative_ref/angles/hidden 齐、collation 全 `utf8mb4_0900_ai_ci`、孤儿 0、`qt_books.book_id varchar(100)`、`qed_rebuild` 已清空。四服务按 8900→8901→8902→8903 重启全部 online；API 冒烟 health/知识点列表/课程/论文/领域 200，此前因缺列 500 的两个知识点端点已恢复（narrative 404 为不存在 kp 的预期）。备份保留 `dataset/backups/2026-11-29-w39-6a-qed-rebuild/`，删除走独立 D 类门。未提交、未执行子项目 git。 |
| 2026-11-30 | W39.7 根侧数据库与 code-map 收敛、子项目差异盘点 | 扩展根映射守护至 `backend/qed_engine`、`tests`、`web-ui/src`、`scripts`，实跑预期红灯 `1 failed, 2 passed`，准确捕获 169 个未映射模块；按磁盘枚举补齐后共 259 个受管模块，正向／反向恰好一次，5 个脚本补文件头后 `3 passed`。无专属测试的前端模块关联测试如实写 `—`，不宽泛挂到 `tests/test_web.py`。五张根 DDL 的 `M-3`／`M6`／`本轮`／`缝`／`裁决`／旧表过程措辞按业务语义重写，并同批同步文档围栏，列名、类型、索引与 SQL 行为不变；架构文档契约 `21 passed`，映射＋契约＋学习／练习／服务脚本定向回归 `385 passed in 41.98s`，变更 Python 文件 Ruff `All checks passed!`。根数据库正文复扫 `REQ-200`／`ADR 0027` 均为 0，修正 27／28 列说明与 7.8 缺号。子项目只读复核：Tracker 文档仍残留 `qt_books VARCHAR(32)` 旧约束，6 个源码只有目录映射、8 个测试未映射，MySQL smoke 列集合缺 `meta`／`download_state`，ORM 注释与 API `courses@v8` 漂移；AF 多份测试仍读不存在的 `architecture/api.md`，`非受管配置` 标题与四个幽灵路径冲突，缺 filesystem 反向扫描与精确 DesignRef 守护，kp 写者／`target_id=gen_batch` 注释过期。以上涉及子项目测试或代码，按 W39.9 移交责任线；本轮未改子项目代码、未执行子项目 git、未操作数据库、未提交。 |
| 2026-11-30 | W39.6A 正式库重建结果复核 | 用户要求先审核结果再进入 W39.7。只读复核现库：16 张目标业务表全部存在，15 表 MATCH、`af_books` 仅预期物理列序差异，缺列／额外列／列结构／索引／外键差异均为 0；`qed_knowledge_point` 新列齐且字符列 collation 全为 `utf8mb4_0900_ai_ci`，`qed_llm_calls.prompt`／`response` 为 MEDIUMTEXT，两表 `book_id` 均 varchar(100)，孤儿 0，指针 `20261106_0001`。备份 `database.sql` 128B／SHA-256 `1048da24…daa`、`tables.sql` 725664B／SHA-256 `8c7f96f3…010` 与 state 一致；`qed_rollback` 15 张旧业务表的 SHOW CREATE、内容哈希、高水位与停写备份一致，LLM 表 116 行且内容哈希未变。只读审计脚本发现 MySQL 8.0.45 的 `CHECK_CONSTRAINTS` 无 `ENFORCED` 列，补兼容回退与两项回归后，驱动＋审计 `182 passed in 1.63s`；Ruff `All checks passed!`、`py_compile` exit 0。复核结论＝正式重建结果正确，未执行新的数据库写操作；备份与临时库保持原状，观察窗和删除门仍独立。 |
| 2026-11-30 | W39.8 根端点探测器升级与 W39.9 移交清单 | 根端点清单不再依赖装饰器正则：按生产入口同顺序组装 FastAPI 路由，以 `app.routes` 与 `app.openapi()` 双源提取 `/api/v1` 端点，142 条完全一致；新增 `add_api_route` 动态路由探测器自证。空探测器变异实跑 `5 failed, 4 passed`，恢复后根 architecture／mapping／design／API 四份契约 `35 passed in 1.13s`，Ruff `All checks passed!`。W39.9 登记 Tracker 9 项、AF 10 项精确移交，均标待责任线回执；未改子项目代码、未执行子项目 git、未操作数据库、未提交。 |
| 2026-11-28 | W38 DSH 技能归属校正与审核 | 2026-11-27 曾将 DSH 四件套纳入薄化授权；2026-11-28 用户说明已由其他 Agent 优化，本会话据此只审核、未覆盖其成果。四对 Qoder／DSH `SKILL.md` 的 SHA-256 全部一致（intake／plan／implement／closeout）；`scripts/check_dsh_skills.py` 校验 9 个技能、15 个文件、无效 0。其余五份 DSH 技能不动。 |
| 2026-11-27 | W38 立项与五项裁决 | 用户明确「现在开始执行」并确认：goals 契约转正后迁 design，最终 standards 为 7 份＋index；Qoder／DSH 双端保留，本轮只梳理 Qoder；根 agent 对子项目 git 绝对禁止；0027／0030 改文档或改实现后续确认；guides 测试采用必需文件子集。本轮承接 REQ-050 长期任务，不新增普通任务、不改 S1～S4、不占普通执行槽、不提交不推送。0027 待裁面＝合并删除腿写 rejected 与镜像函数 rejected→confirmed；0030 待裁面＝学习序列 `_course_tree` 仍回落课程层及 API／课程设计描述，二者均不在本轮擅改。 |
| 2026-11-28 | W38 规范、指南与引导落地 | ADR 0040 立为 Accepted 并登记索引；当前 ADR 14 份、v1.1 归档 15 份、v0.1 历史 11 份，下一编号 0041。standards 当前过渡态为 8 份＋index（7 份已确认，goals 契约暂定）；`local-dev.md` 迁入 guides，环境事实留在该处，通用开发与浏览器步骤归 development，服务启停归 operations；`code-document-traceability.md` 并入 code-standards 后删除，code-map／DesignRef 同批同步规则落入正文。cross-project-collaboration 明确根 agent 与 subagent 对子项目任何 git 命令（含只读）绝对禁止；AGENTS 标准映射、任务路由、技能清单与完成检查同步。Qoder 五件套改为薄触发＋标准指针，frontend-check 不绑定端专有工具名。 |
| 2026-11-28 | W38 契约、链接与跨项目文档修复 | guides 契约改为必需文件子集；标准契约守护 8→7 的最终形态、local-dev 位置、goals 随 ADR 0034 状态迁移、代码追溯合并与 Qoder／DSH 双端存在。根测试白名单补登 `test_retrieval.py`；AF overview 仅调整标题层级为批准后的五节，未改语义、未改 AF 测试。npm 缺失提示改指 `docs/guides/local-dev.md`，新增回归测试后整文件 23 passed。跨项目契约统一 `qed_knowledge_point` 写权与 AF 窄写例外，设计小修登记 BUGFIX-056（56 个编号唯一连续）。修复 10 份历史文档的 53 条存量断链，全仓 Markdown 断链归零。 |
| 2026-11-28 | W38 全量测试归因与稳定化 | 第一次根全量 `1 failed, 1044 passed`：`test_progress_writes_kp_row_and_counts_points` 把先登记知识点误当序列首项；learner 写入正确，测试改为按 `kp_id` 定位，定向 1 passed。第二次 `3 failed, 1042 passed`：无 order_hint 时 `created_at` 同刻并列，随机 `kp_id` 破同序，导致投影、mastery、due-review 三处顺序假设抖动；正本要求创建序，历史计划亦记录 Windows 15.6 ms 粒度问题。专用排序用例改为受控递增 `_now`，六个多点用例显式 order_hint，未改生产排序与 ADR 0030 双平面语义。八项定向 8 passed，整份 `tests/test_learn.py` 61 passed。 |
| 2026-11-28 | W38 最终门禁与工作项收口 | 串行门禁：根全量 pytest `1045 passed in 333.94s`；Ruff `All checks passed!`；计划证据写入后复跑治理契约 `120 passed`。W38 工作项达成并收口，REQ-050 长期任务仍为 In Progress，本壳继续 Retain，不移入 completed.md。ADR 0034 仍 Proposed，goals 契约继续暂留 standards；0027／0030 业务语义仍待用户后续裁决；AF 自身旧四节骨架测试未越权修改。本轮无前端代码变更，不跑浏览器门；本会话未执行提交、推送或打标签。 |
| 2026-11-26 | W35 / REQ-191 立项与守护先红 | 用户确认 goals 五层结构后，按 standards 实质新增先立 ADR 0034（Proposed），新建 REQ-191 独立计划/台账行；新增目标稿契约测试并对旧稿取得 `5 failed, 1 passed`，红灯覆盖结构、基线双子层、待开发表与任务 ID/链接越界。后续执行证据在 REQ-191 壳，不复制到 todo。 |
| 2026-11-26 | REQ-184 / REQ-050 功能任务迁移 | ARCH-035 普通任务轮退役，长期文档优化归并为 REQ-050 主任务；本壳不再是默认承载轮。W1～W38 历史批次与证据保留，当前普通子任务各自回指唯一父任务并受五执行槽约束。迁移与判据逐字保留证据见 [REQ-184 壳](2026-11-26-functional-task-model-restructure.md)。 |
| 2026-11-27 | ADR 0036 身份迁移 | REQ-050 当前为长期任务，与 REQ-062、REQ-100 同放长期任务单表；普通任务轮收纳普通任务、修复任务与跨项目支持任务。2026-11-26 及以前记录中的“主任务”等旧措辞保留为历史证据。 |
| 2026-11-25 | W36 / REQ-183 v1.1 指南文档梳理（治理批次；零代码、零 DDL、零稳定正文改判、零 git） | 现象＝v1.1 已把开发重点改为人工整理优先、三仓统一排期、模型与 AF 联合开发、goals 目录与前端原型先行，但现行文档仍以 v0.1、独立开发和直接实现为主，且端点汇总、索引与在途状态存在漂移。落点＝[REQ-183 壳](../history/plans/2026-11/2026-11-25-v11-guide-documentation-survey.md)、todo REQ-183 行；范围＝四服务现状、目标差距、历史主题归类、todo/goals 提案与待裁清单 | 已登记（2026-11-25）：形成计划首稿；机械复算 todo 15 个既有未关闭 ID、completed 274 个唯一 ID、docs 247 份 Markdown、静态路由 142 个；检索单测 25 passed、端点集合契约 2 passed；修正本计划精确章节标题后计划治理 7 passed，完整契约 3 failed／91 passed，三项失败均为并行在途的归档断链、test_retrieval 白名单与 roadmap 残留 ARCH-024。用户已裁决 Q1～Q13；goals 待审核稿、四轮台账框架、最小导航与原型流程已落地。2026-11-26 完整契约为 92 passed／2 failed，两项均属并行存量（Tracker 归档断链、检索测试白名单）；不进入功能编码，未答项不默认采纳 |
| 2026-11-27 | W37 / ADR 整体判别、稳定承接与归档（治理批次；零业务代码、零 DDL、零 git 操作） | **用户令与前置**＝整体判别仍可用、已改变、低价值临时项，结合稳定文档配置 ADR 体系，并把保留结论载入稳定文档、临时与过期项归档；归档移动前先交分类清单和承载方案。盘点基数＝原当前 25 份（0012～0036，0034 为 Proposed）＋v0.1 历史 11 份，共 36 份；三路只读语义审查覆盖工程治理、架构与边界、历史承接。**收敛结果**＝当前 `docs/adr/` 保留 0012／0014／0017／0018／0019／0023／0025／0026／0027／0028／0030／0033／0034／0035／0036 十五份，并新增 0037（ADR 分层收敛、同版本巩固归档与全局编号）、0038（五类任务治理整合）、0039（demo 门与当前 schema 重建档位），共十八份；0034 仍为 Proposed，未擅自转正。v1.1 归档十份＝0013／0015 因稳定文档已完整吸收保持 Accepted，0016／0020／0021／0022／0029／0032 由 0038 完整取代，0024 由 0039 完整取代，0031 由 0037 完整取代；被取代者均为 Superseded 且双向登记。v0.1 的 0001～0011 恢复 Accepted 作历史审计记录。全局编号永久唯一，下一号 0040。**稳定承接**＝0031 的通用审核姿态并入 `AGENTS.md`；0038 的现行任务治理指针并入开发指南；0039 的逐表重建档位归 `database-design.md` §7.3；LLM 网关、共享表写权、af_* 唯一列级正本、习题同步链与两平面读面按实现证据同步到 `llm-gateway.md`、`cross-project-contracts.md`、`parsing-flow.md`、后端架构、API 契约与学习面设计。旧 ADR 当前规则指针改道，历史计划与 completed 中的原始裁决编号保留。**链接与机械守护**＝十份归档文件及九十四份引用文件的相对链接同批重算；ADR 自身复扫 42 份、391 条本地链接、`broken_links=0`；ADR 治理定向测试 **5 passed**。完整文档契约当轮 **108 passed／3 failed**；根全量 pytest **1032 passed／3 failed（86.65s）**，三项失败同源且归因见下一行；`ruff check backend tests scripts` **All checks passed**。不冒充本轮全绿。**边界**＝REQ-050 原范围覆盖本轮，不新增普通任务；未提交、未推送、未删除历史证据 |
| 2026-11-27 | W37 / 待裁语义冲突与存量门禁归因（只登记，不擅改） | **ADR 0027 冲突取证**＝`services/learn/merge.py::_apply_delete` 由机器把 `confirm_state` 写成 `rejected`；`api/learn.py::_kp_confirm_mirror` 在上游已确认且当前不是 confirmed 时返回 confirmed，包含 `rejected→confirmed`，与 docstring「rejected 都不由本腿产生」不符；`knowledge.py::patch_point` 只校验三值闭集，无调用方身份或机器写 rejected 闸门。稳定文档仍要求「机器不写 rejected、提升镜像只升不降」。**ADR 0030 冲突取证**＝`api-contracts.md:1222` 仍写通用 outline 在书目层为空时回落课程层，而当前 `api/learn.py::get_outline` 已按 `book` 有无直接选面、不回落；REQ-166 的课程知识点读腿也已明确不回落。通用 outline 是否全等同学画面「必带 book」须按消费场景裁，不能只凭可选参数整体改判。**三项契约失败**＝① Axiom-Flow 服务架构五节骨架不一致，属 REQ-184 W9 遗留；② Markdown 链接失败主要来自并行窗口移动 Tracker 持续优化计划后的入站／内部断链，另有五条指向 AF `2026-10-26-annotation-replay-and-kp-text-engine.md` 的既存断链，本轮只修归档 ADR 0016 自身因该移动产生的一条链；③ `test_retrieval.py` 未入根测试白名单，属并行在途登记问题。**边界**＝上述两项业务语义与三项存量失败均未代改；REQ-184 保持开启，不声称其 S5 达成 |
| 2026-11-30 | W39.10 独立审查回修、证据恢复与 ADR 0042 归档 | 回修独立审查四项发现：①新增生产入口 `include_router` 顺序的 AST 守护，契约夹具不能再与生产组装静默漂移；②过程编号正则补入 `M\d+`，先观察 `1 failed` 后同步清理 `practice.py` 与数据库正文的 `M6 工作台`，五张受保护 DDL 仍逐字一致；③Tracker 移交数量由误写的 8 项更正为 T-01～T-09 共 9 项；④从原始会话记录恢复根台账生成器与探针，并按当前 8900／8901／8902 OpenAPI、源码与文档重建三服务台账，统一核验 `status=PASS`、`failures=[]`：根 142／Tracker 50／AF 35，16 必填字段缺失 0、131 条写端点实调 0；根 61 条 GET 复测 200×26／404×32／422×3，无 500。生成器与统一验证器保留在 `tmp/w39.4-root/`，子项目台账分别在 `tmp/w39.4-tracker/`、`tmp/w39.4-af/`。根四份形式／语义契约 `36 passed`，治理／链接等八份合计 `73 passed`，Ruff 通过。用户授权后 ADR 0042 移至 `docs/history/adr/v1.1/` 并保持 Accepted，索引、标准、计划及 ADR 内部相对链接同步；首次链接深度错误由链接门禁捕获，修正后 `73 passed`。未改子项目代码、未执行子项目 git、未操作数据库、未提交。 |
| 2026-11-30 | W39 跨项目执行授权落档 | 用户授权原话：「我给与你权限操作Tracker／AF 责任线，因为现在就是按照新规由QED-Engine这边开始开发，W39.6A 正式库观察窗我这边验证没问题，你可以继续完成你那部分，备份也可以删除了，继续完成qed_rollback／临时库删除门，然后结束W39.3 中涉及子项目测试旧引用和源码 DesignRef 的遗留项部分，整体完成W39 任务然后收尾」。目标仓库＝QED-Tracker／Axiom-Flow；范围＝T-01～T-09、A-01～A-10 及 W39.3／W39.7／W39.8／W39.9／W39.10 对应代码、测试、映射与文档；成功标准＝逐项红绿证据、两子项目完整门禁、根全量门禁与 W39 收口。新增 Accepted ADR 0043 并同步三项目 AGENTS、根与 Tracker 跨项目规范：默认请求制不变，明确委派且先记根承载计划后可写码；子项目 git 仍绝对禁止。契约先红 `1 failed, 8 passed`，落档后 ADR／跨项目契约 `16 passed`。授权不包含提交、推送、真实数据根 PDF 或正式库新增写入。 |
| 2026-11-30 | W39.6A 删除门只读预检 | 用户确认观察窗通过并授权删除。预检 `status=PASS`：备份文件 SHA-256 与 manifest 一致；`qed` 16 张业务表＋指针结构有效；`qed_rollback` 15 张迁移表逐表哈希与备份一致；`qed_rebuild_source` 符合已批准的 `qt_sources` 40→27 孤儿行剔除结果且无孤儿；`qed_rebuild` 为空；`qed_test` 行数与停写快照一致。证据 `tmp/w39.6a-delete/preflight.json`。实际删除命令被当前会话权限分类器拦截（压缩摘要授权不算可见授权），未执行任何 DROP／文件删除；`delete_gate.py` 仅白名单三个精确临时库与指定备份目录，待当前会话明确授权后执行。 |
| 2026-11-30 | W39 治理独立审查回修 | 独立只读审查无 Critical，指出 4 Important／1 Minor：根完成检查仍绝对禁止子项目代码改动、协作流程未区分默认与委派执行方、授权证据缺少原话与逐项范围、契约只查关键词、AF 快速开始未提醒根侧非 git 取证。逐项核实后补授权原话与 T-01～T-09／A-01～A-10 范围，修正根完成检查、执行流程与 AF 探针边界，并强化契约为授权四要素、目标门禁／数据边界／独立性、默认与委派执行方、完成检查与 AF 非 git 探针断言。先观察 `3 failed, 10 passed`，回修后跨项目／ADR／计划／台账／链接契约 `48 passed`，变更测试 Ruff 通过。 |
| 2026-11-30 | W39.10 最终门禁与独立复核 | 补登 ADR 0042 后根全量 pytest 由前次归档索引漏登的 `1 failed, 1063 passed` 转为 `1064 passed in 178.07s`；Ruff `All checks passed!`，`git diff --check` 无错误。重新读取 8900／8901／8902 `/openapi.json` 并离线复算，live 统一核验 `status=PASS`、`failures=[]`：根 142／Tracker 50／AF 35（公共 34＋条件管理 1），16 必填字段缺失 0、131 条写端点实调 0。独立只读复核确认无 Critical，Important 仅为需区分冻结快照与 live 复证，本轮已用 live 复证消除该边界；其指出的两份历史计划 6 处链接残缺逐处修复。根侧可收尾，Tracker／AF 回执与完整门禁、W39.6A 观察窗、独立备份／临时库删除门仍开启；未改子项目代码、未执行子项目 git、未操作数据库、未提交。 |
| 2026-11-30 | 历史批次收拢（W1～W34） | 按用户裁决把已收口历史批次收拢至 [历史批次归档](../history/plans/2026-11/2026-11-30-ordinary-tasks-round-history-batches.md)：工作项表 W1～W34 登记行与占位行、过程证据表 2026-09-29～2026-11-14 行与 W5 两条补记全部移入归档文件，出站相对链接按新目录深度重算并逐枚 resolve 校验；本表只保留 2026-11-25 及以后条目。门禁：治理契约 37 passed（plan/tracker/链接/结构四文件）＋归档文件与壳文档出站链接逐枚 resolve 校验零断链。 |
| 2026-11-30 | design/ 未处理项一致性梳理（REQ-050 S1 五面轮之 design 面） | 用户令「梳理 design/ 文档未处理项目……目标是一致性、更新现状，后续开发可直接根据文档对齐现状」。**事实底账**＝两路只读子代理分别审计顶层 10 份与 frontend 9 份，主线独立复核三处阻断：`dataset/parsed/**/kp/afkp-*.md` 实测 2554 个（推翻 dataset-conventions「尚未产出」）、`Axiom-Flow/api/main.py:1663` 已有 `POST /kp/merge/chapter-text`（推翻 cross-project「端点未建」）、REQ-119 R5 两列存亡在 design 与 completed:76 分裂。**用户五项裁决**（AskUserQuestion）＝A/B 类全部直接修；REQ-119 以 completed 为准「维持两列都删」；learning-course-ui／kp-review-ui 转已确认；learning-practice 按 completed 新口径更新数字与状态；修 design 契约路径正则。**执行**＝改 15 份文件（12 份 design 正文＋index＋测试正则＋原型 README）：5 项失实陈述更新；parsing-ui 10 处 REQ-099→REQ-181/ARCH-025-L1；REQ-116 文档分析处理「待晋升」三处作废并归位；`check-env-consistency` 假脚本删除、退役 API_KEY 别名订正；失效指针/元数据补齐（admin-dashboard、kp-review-ui、downloads-ui、frontend-overview、knowledge-point-exploration-ui）；两份 design 转正并同步 index；learning-practice 供给现状 2/191→521/877、状态两类→三类并同步原型 README。**门禁**＝设计＋链接契约 `3 passed`；根全量契约 `141 passed`（前次 AF 并发遗留三项已由责任线同批修复，本轮未碰该文件）；`git diff --check` 无错误（仅 workspace-wide LF→CRLF 警告）。一次性替换脚本已删除；未改业务代码、未操作数据库、未执行任何子项目 git、未提交。 |

## 验证与验收

- REQ-050 长期任务按 todo `### 长期任务` 单表行的固定判据验收；普通任务、修复任务与跨项目支持任务按各自 todo 行与独立壳验收。
- 前端条目：在 `web-ui/` 运行 `npx vitest run`、`npx tsc -b`、`npm run build`，并在真实浏览器（8903 dist）复核修复路径；in-app 视口限制以结构断言为证。
- 治理条目：新增契约守护须先红后绿；standards 实质规则变更先落 ADR 再改标准正文与契约常量。
- 文档：受影响 `design/` 段落同步，设计类小修登记 `docs/plans/design-bugfix-log.md`。
- 收口：运行 `tests/contract/`、根全量 pytest 与 ruff；并行窗口的存量失败单独归因，不冒充本任务门禁。


## 回滚

- 单条工作项独立提交，回滚即还原对应文件（本轮无数据迁移、无配置变更、无对外契约改动）。
- 文案类改动回滚不影响接口行为（端点与状态机未变）。
- 治理批次（W2）回滚＝还原 ADR/standards/契约测试/台账四类文件；已关闭任务行需同时回到 todo。

## 关闭与归档

REQ-050 是长期任务，无终态；用户明确退役时才关闭。普通任务、修复任务与跨项目支持任务达成后按各自判据写入 completed.md，不因长期任务存续而延迟收口。

用户退役本长期任务时，本壳按 Retain 归档，REQ-050 行移入 completed.md；历史 W1～W39 登记表与过程证据继续保留。
