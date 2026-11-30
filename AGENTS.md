# QED-Engine 项目总纲（Agent 执行入口）

## 项目目标

从公理到证明，重构数学认知边界。根仓库 **QED-Engine** 是三个子项目的总控：
构建**个人图书馆**（个人核心：数学 + 计算机科学（AI 方向），当前以高等数学起步），
提供学习界面（**学习中心**）、对 Axiom-Flow 与 QED-Tracker 的管理界面
（**管理中心** + **控制中心**），并集中管理模型/API-key/数据库配置。
项目仍处探索阶段，形态随学习需求持续演进。

- **学习中心**（前端主界面，规划中）：课程学习（按知识节点推进）+ 知识问答（多 Agent），
  是项目最终向用户展示的核心功能；管理功能是它的准备工作，对用户透明。
- **管理中心**（后台内容）：文档下载管理、文档解析进度、原始文档对照。
- **控制中心**（后台运行）：三 Python 服务启停托管；容器化依赖只进规划不展示。

## 仓库结构（本仓库不包含子项目代码）

```
QED-Engine/            # 本仓库（git：QED-Engine）
├── Axiom-Flow/        # 独立 git 仓库（PDF 解析/OCR/质量审阅，不进本仓库版本控制）
├── QED-Tracker/       # 独立 git 仓库（书籍/论文下载、校验、登记，不进本仓库版本控制）
├── dataset/           # 共享数据目录：原始文档 + 解析产物（git 忽略，仅保留目录骨架）
└── docs/              # 本仓库文档（导航入口见 docs/index.md）
```

- 进入 Axiom-Flow / QED-Tracker 目录工作前，**必须先读各自的 AGENTS.md**，遵守其分支与门禁规则。
- 不得把子项目代码提交到本仓库；`.gitignore` 已忽略，勿手动添加。

## 开发状态指针

**接手任何任务前，先读[项目总体状态](docs/trackers/project-status.md)**：了解当前开发阶段并找到任务、服务目标与关闭证据入口。未关闭任务以[任务台账](docs/trackers/todo.md)为准，服务能力和长期方向以[服务目标](docs/goals/index.md)为准。

**文档优先级**：agent 与项目开发优先读取**已确认文档**（`standards/` 共 7 份已确认标准＋index；goals 结构契约已迁入 `design/` 并确认）。**architecture 是结果文档**：正文只声明设计状态与稳定关联文档，不保存实现状态、确认状态、任务过程或运行现状；规则见[文档治理规范](docs/standards/doc-governance.md)。`design/` 按各自声明的确认状态读取，暂定文档可读可执行但地位低于已确认文档。

## 四个服务与独立性

| 服务 | 位置 | 端口 | 实现状态 | 职责 |
| --- | --- | --- | --- | --- |
| QED-Engine 前端 | 本仓库 `web-ui/`（构建产物 dist/ 由 serve_web.py 托管） | 8903 | 已运行 | 学习中心（建设中）+ 管理后台：控制台 / 仪表盘 / 文档下载管理 / 文档解析管理（含解析进度、原始文档对照两个子视图）；**只连 8900**（ADR 0007） |
| QED-Engine 后端 | 本仓库 `backend/qed_engine/` | 8900 | 已运行 | 三域组织：控制域（配置五端点 + /services 启停托管 + /logs、/monitor/gpu、qwen、mineru、/self-restart 监控诊断）+ 数据域·QED-Tracker（目录/三表/任务适配 8901）+ 数据域·Axiom-Flow（解析与梳理适配）；密钥不下发 |
| Axiom-Flow | 子仓库 | 8902（已迁移，8000 兼容保留） | 已实现 | 下载后文档的解析、OCR、图表/公式还原、质量审阅 |
| QED-Tracker | 子仓库 | 8901 | 已服务化 | 教材/习题集/论文的发现、下载、校验、登记 |

**独立性铁律**：Axiom-Flow 与 QED-Tracker 未启动时，QED-Engine 前端对话/展示必须正常；QED-Engine 后端离线时，前两者用本地默认配置降级运行。三个项目均可独立开发、独立部署。

## 阅读顺序

1. 先读本文件；进入子项目目录前必须先读其 `AGENTS.md`。
2. 接手任务前读[项目总体状态](docs/trackers/project-status.md)（30 秒现状）。
3. `docs/standards/` 是工程治理规则的唯一事实源，入口[规范索引](docs/standards/index.md)。
4. 按下方「标准映射」定位本任务需要的标准与文档；用 `rg` 搜索真实实现和测试，不根据历史文件名推断行为。
5. 未关闭任务见[任务台账](docs/trackers/todo.md)；只有追溯旧系统时才读 `docs/history/`。

事实冲突时依次采用：运行代码和测试、当前设计、当前架构、当前指南、服务目标、历史资料。历史资料不能覆盖当前实现。

## 文档入口与标准映射（概念 → 本仓库文件）

全局 agent 工具层与技能只引用「概念」，实际文件以本表为准；子项目各自维护同名表。

| 概念 | 本仓库文件 |
| --- | --- |
| 项目总体状态 | [docs/trackers/project-status.md](docs/trackers/project-status.md) |
| 服务目标与长期方向 | [docs/goals/index.md](docs/goals/index.md) |
| 文档治理 | [docs/standards/doc-governance.md](docs/standards/doc-governance.md) |
| goals 文档结构 | [docs/design/goals-document-contract.md](docs/design/goals-document-contract.md) |
| ADR 治理 | [docs/standards/adr-governance.md](docs/standards/adr-governance.md) |
| 任务生命周期 | [docs/standards/task-lifecycle.md](docs/standards/task-lifecycle.md) |
| 测试门禁 | [docs/standards/testing.md](docs/standards/testing.md) |
| 跨项目协作 | [docs/standards/cross-project-collaboration.md](docs/standards/cross-project-collaboration.md) |
| 代码规范与文档追溯 | [docs/standards/code-standards.md](docs/standards/code-standards.md) |
| 临时目录与数据存储 | [docs/standards/storage-conventions.md](docs/standards/storage-conventions.md) |
| 本地环境 | [docs/guides/local-dev.md](docs/guides/local-dev.md) |
| 模块映射 | [docs/architecture/code-map.md](docs/architecture/code-map.md) |
| 系统结构与服务边界 | [docs/architecture/index.md](docs/architecture/index.md) |
| 服务契约与相对确定设计 | [docs/design/index.md](docs/design/index.md) |
| 开发/联调门禁 | [docs/guides/development.md](docs/guides/development.md) |
| 未关闭任务与关闭证据 | [docs/trackers/index.md](docs/trackers/index.md) |
| 长期决策（ADR） | [docs/adr/index.md](docs/adr/index.md) |
| 全部入口汇总 | [docs/index.md](docs/index.md) |

## 任务路由

| 任务 | 首查实现 | 当前文档 | 定向测试 |
| --- | --- | --- | --- |
| 配置中心、密钥与 CLI | `backend/qed_engine/config.py`、`cli.py`、`api/control.py` | [docs/design/project-configuration.md](docs/design/project-configuration.md)、[api-contracts.md](docs/architecture/api-contracts.md) | `tests/test_config.py`、`tests/test_cli.py`、`tests/test_api.py` |
| 服务启停托管与监控诊断（8900 控制域） | `api/control.py`、`services/service_manager.py`、`log_viewer.py`、`monitor.py` | [docs/design/service-hosting.md](docs/design/service-hosting.md) | `tests/test_api.py`、`tests/test_log_viewer.py`、`tests/test_monitor.py`、`tests/test_self_restart.py` |
| 数据域·QED-Tracker 适配（8901） | `api/tracker.py`、`clients/tracker_client.py` | [api-contracts.md](docs/architecture/api-contracts.md)、[cross-project-contracts.md](docs/design/cross-project-contracts.md) | `tests/test_api.py`、`tests/test_tracker_client.py` |
| 数据域·领域探索 | `api/domain_explore.py`、`api/explore.py`、`services/explore_sessions.py`、`shared_tables.py` | [docs/design/downloads-flow.md](docs/design/downloads-flow.md) | `tests/test_domain_explore.py`、`tests/test_explore_sessions.py` |
| 数据域·Axiom-Flow 适配（8902） | `api/axiom.py`、`clients/axiom_client.py` | [api-contracts.md](docs/architecture/api-contracts.md) | `tests/test_api.py` |
| LLM 网关与本地模型 | `services/llm/` | [llm-gateway.md](docs/design/llm-gateway.md)、[local-model-management.md](docs/design/local-model-management.md) | `tests/test_llm_gateway.py`、`tests/test_llm_clients.py`、`tests/test_llm_call_log.py`、`tests/test_llm_endpoints.py` |
| 课程学习与掌握度 | `api/learn.py`、`services/learn/knowledge.py`、`services/learn/mastery.py`、`web-ui/src/pages/LearnWorkbench.tsx` | [learning-course-ui.md](docs/design/frontend/learning-course-ui.md) | `tests/test_learn.py`、`tests/test_learn_knowledge.py`、`tests/test_learn_mastery.py` |
| 课后练习与判分 | `api/learn.py`、`services/learn/practice.py`、`services/learn/exercise.py`、`services/learn/grading.py`、`web-ui/src/pages/Practice.tsx` | [learning-practice-ui.md](docs/design/frontend/learning-practice-ui.md) | `tests/test_learn_practice.py`、`tests/test_learn_practice_plan.py`、`tests/test_learn_exercise_sync.py` |
| 知识点探索、梳理与合并 | `api/learn.py`、`services/learn/knowledge.py`、`services/learn/merge.py`、`web-ui/src/pages/Knowledge.tsx`、`web-ui/src/pages/KpReview.tsx` | [knowledge-point-exploration-ui.md](docs/design/frontend/knowledge-point-exploration-ui.md)、[kp-review-ui.md](docs/design/frontend/kp-review-ui.md) | `tests/test_learn_knowledge.py`、`tests/test_learn_merge.py` |
| 前端（8903） | `web-ui/src/` | [frontend-architecture.md](docs/architecture/frontend-architecture.md)、[downloads-ui.md](docs/design/frontend/downloads-ui.md) | `web-ui/src/**/*.test.tsx`（vitest）、`tests/test_web.py` |
| 代码-设计-测试映射、模块定位 | 全受管模块（映射唯一事实源） | [code-map.md](docs/architecture/code-map.md) | `tests/contract/test_code_document_mapping.py` |
| 项目状态与主线 | —（状态快照） | [docs/trackers/project-status.md](docs/trackers/project-status.md) | — |
| 服务目标与 goals | `docs/goals/` | [docs/design/goals-document-contract.md](docs/design/goals-document-contract.md) | `tests/contract/test_goals_document_contract.py` |
| 文档治理与契约 | `docs/`、`tests/contract/` | [docs/standards/doc-governance.md](docs/standards/doc-governance.md) | `tests/contract/` |

## 强制约束

- 不得隐式扫描、移动或删除用户数据根（`dataset/`）内的 PDF；测试只用临时目录，禁止读写真实数据根。
- 来源适配器只搜索和解析下载地址；文件写入、重试、校验、哈希与去重必须经过通用服务。
- 默认测试不访问公网、不要求 API key、不调用外部模型、不写运行数据库；TLS 校验默认开启，仅用户显式配置可关闭。
- 密钥（`API_KEY` 等）只存 `.env`，不下发、不进入日志 / 异常 / 响应。
- 前端唯一入口为 8900（ADR 0007），不直连 8901 / 8902。
- 本仓库不包含子项目代码；默认在 Axiom-Flow / QED-Tracker 工作区只读 + 写文档，不产生代码改动。用户明确委派根侧执行并在承载计划记录授权后，根仓库 agent 与 subagent 可在委派范围内修改子项目源码、测试与配置（文档默认可写）（ADR 0043）；子项目 git 仍绝对禁止，包括只读 `status`/`log`/`diff`，且不得以逐个授权豁免。
- 细则见 [代码规范](docs/standards/code-standards.md) 与 [临时目录与数据存储规范](docs/standards/storage-conventions.md)。

## 协作流程（六步 + 技能）

每项目独立走六步：**进场读必读 → 定级 → 立项 → 实现（TDD）→ 验证 → 收尾**；流程正文见[开发指南·开发流程（六步）](docs/guides/development.md)。

- 技能清单（三层模型，每层唯一正本落点；Qoder 与 DSH 双端保留，本轮只整理 Qoder 端）：
  - **L1 通用行为层（Qoder）**（正本在全局 `~/.qoder/skills/`，机器级、随用户走、项目零拷贝）：
    `test-driven-development`、`systematic-debugging`、`verification-before-completion`、
    `requesting-code-review`、`receiving-code-review`、`cjk-safe-edit-and-verify`、
    `dispatching-parallel-agents`。该目录由 Qoder 自动发现，无需任何技能清单配置。
  - **L2 治理模板层（Qoder）**（正本在各仓库 `.qoder/skills/`）：`qed-intake`（进场/定级/立项）、
    `qed-plan`（计划契约）、`qed-implement`（code-map + TDD）、`qed-closeout`（收尾/台账/文档同步）。
    四件套只引用「概念」（标准映射表、变更分级表、承载壳、门禁指南），判据正文在各仓库 docs；
    移植到新项目 = 复制四个目录 + 新项目补齐「最小文档契约」：① AGENTS.md 有「标准映射」表与
    「变更分级与边界」表；② `docs/standards/` 有任务生命周期与文档治理两份判据正文；
    ③ 一份门禁指南（命令矩阵）；④ 一份模块映射（code-map）。
  - **L3 项目事实层（Qoder）**（正本在所属仓库 `.qoder/skills/`，薄触发+指路，事实指向该仓库 docs）：
    根仓库 `qed-frontend-check`（8903 前端浏览器实测）；QED-Tracker `qed-db-alter-redline-window`
    （私有表加列 ALTER 窗口，2026-10-14 自根仓库迁正）。
  - **DSH 端**：技能正本独立位于各仓库 `.dsh/skills/`，不由 `.qoder/skills/` 镜像；扫描优先级、
    权限与浏览器事实见[本地开发环境](docs/guides/local-dev.md)「Agent 工具层（DSH 端）」。本轮不删除、
    不改写 DSH 技能事实。
  - 已停用：`brainstorming`、`writing-plans`、`executing-plans`、`subagent-driven-development`、`using-superpowers`、`using-git-worktrees`、`writing-skills`、`finishing-a-development-branch`（不再挂载；备查位＝机器级备份目录 `~/.config/opencode.disabled-2026-10-20/skills-disabled/`）。
- **`.qoder/` 版本控制与工具层（2026-10-20 三仓统一）**：三仓 `.gitignore` 一律写
  `.qoder/*` ＋ `!.qoder/skills/` ＋ `!.qoder/settings.json`——**技能正本与权限边界入库**，
  `scratch/`、`tmp/`、缓存等本机面继续忽略（目录模式必须改成内容模式，否则被排除目录的子项
  无法重新纳入）。`.qoder/settings.json` 是本仓权限边界（只读放行 / git 写与 rm·mv 询问 /
  `dataset/**` 拦截）。原 opencode 接线层已取消（用户 2026-10-20 授权，不立 ADR）：删除三仓
  `.opencode/skills` 联接与根 `opencode.json`，机器级配置目录改名停用为
  `~/.config/opencode.disabled-2026-10-20`（可逆备份，非硬删）。技能只做薄触发与指路，
  正文以各仓库 docs 为准。
- **技能正本（Qoder）**：各仓库 `.qoder/skills/` 是该仓库 Qoder 端 L2/L3 技能的**唯一正本**，
  agent 端直读正本、不持有副本，副本差异不计为缺陷。DSH 端以 `.dsh/skills/` 为独立正本，双端
  不互镜像。子仓库（QED-Tracker / Axiom-Flow）治理四件套各自持正、口径独立演化；口径正文以各仓库
  `docs/` 为准。**端无关防线**（每次技能改动均适用）：技能正文与 `description` 不得直接引用单一
  agent 端的专有工具名，应使用概念名。
- **GitHub 探索**：不依赖专用 MCP/CLI，以联网检索、网页读取与浏览器能力为可用品。
- 决策机制：关键决策由用户拍板（多选问答），agent 不擅自决定方向；方向取舍以核心价值为准绳（第一性原理，非强制）。
- **跨项目协作**：规则见[跨项目协作规范](docs/standards/cross-project-collaboration.md)。
  核心要点：① 默认根仓库 agent 在子项目工作区只读+写文档；用户明确委派根侧执行并记录授权后可在范围内改码（ADR 0043）；② 根仓库 agent 与
  subagent 不得执行子项目任何 git 命令（含只读），不得以逐个授权豁免；③ 误产生的代码改动须登记移交。
- 中文交流；文档默认中文，标识符/API 字段保持英文。

## 变更分级与边界（AI 开发守则）

本项目以**文档控制代码**：先文档后实现，实现完成后文档与代码同步收口。任何改动先按下表
定级，再按[开发指南·开发流程（六步）](docs/guides/development.md)六步模式执行；本节只保留
边界判据，流程细则与治理正文见 development.md 与 [文档治理规范](docs/standards/doc-governance.md)。

| 变更对象 | 定级 | 前置动作 |
| --- | --- | --- |
| `docs/architecture/`（固定架构：总体/服务架构、API 设计、数据库设计、服务架构总体框架等） | 大修改 | 必须先建 todo 任务 + `plans/` 改造计划，评审后才动文档与代码 |
| `docs/` 目录结构（新建/删除/移动目录或治理类目，判例：曾出现的 `docs/superpowers/`） | **阻止项** | 默认阻止；仅人类明确同意且建 todo + `plans/` 改造计划后方可执行 |
| `docs/design/` 大变更（新增/重写设计契约） | 大修改 | todo + `plans/` 计划，评审确认后晋升固定文档 |
| `docs/design/` 小修改或 bug（错漏修正、行为与设计不符的小修） | 小修改 | 登记[设计类小修与 bug 修复台账](docs/plans/design-bugfix-log.md)（无则新建）并补充设计文档，不单独立项 |
| `standards/` 实质规则变更（新增/转正标准、改变强制规则） | 先立 ADR | 按[文档治理规范·变更与取代](docs/standards/doc-governance.md)新增 ADR，再改标准与契约白名单 |
| 一般小改（措辞、链接、错别字、无行为修正） | 豁免 | 差异 + 验证记录承接，不入 todo |

- **未定级不实施**：无法判定属于哪级时询问用户，不擅自降级或跳过前置动作。
- **本节只保留边界判据，不重述登记与收口细则**：五类任务实体、唯一父任务、长期单表、缺陷与小修
  分通道、移交型关闭取值、成功标准冻结、改判父任务/归属须用户裁决、普通任务轮内普通／修复／跨项目
  支持合计五执行槽、跨项目支持本地收口与文档锚等细则的唯一正文在[任务生命周期](docs/standards/task-lifecycle.md)（当前决策见
  [ADR 0038](docs/adr/0038-integrated-task-governance.md) /
  [0023](docs/adr/0023-todo-row-carries-scope-and-criteria.md) /
  [0036](docs/adr/0036-five-task-categories-and-local-cross-project-closeout.md) 与其索引）。
- 任务分类器（[任务生命周期](docs/standards/task-lifecycle.md)）的 A/B/C/D 分类与
  准入规则可随守则演进重构，调整走 `plans/` 计划（ADR 0012）。

## 执行规范

### 本地环境识别

当 agent 检测到当前机器 UUID 为 `2C6ECD2C-BBEE-11ED-8A95-F0D4154ABBA8` 时，必须遵循 [本地开发环境](docs/guides/local-dev.md) 中的配置约定，其他环境需复制该文档并修改 UUID 和主机名。

### 文档治理遵守

修改文档或执行 todo 任务时，必须遵守 [文档治理规范](docs/standards/doc-governance.md) 中的规定，包括文档生命周期、确认状态和归档规则。

### 工具调用与审核边界

- 非修改性的读取、检索与已批准测试按当前权限执行，不重复申请同一动作的授权；命令说明写清动作、范围与预期影响。
- 稳定文档写入、工作区外写入、文件移动或删除以及 git 写操作逐次接受人工审核；一次批准不构成永久授权。
- 机器与工具版本事实归[本地开发环境](docs/guides/local-dev.md)；通用审核姿态留在本节，不另立长期 ADR。

## 分支与完成门禁

- 本仓库不定义额外分支规则；分支与提交遵循用户指令与各子项目自身 `AGENTS.md`。
- **写操作纪律**：`git commit` / `git push` / `git reset` / `git clean` 与文件删除 / 移动
  仅在用户明确要求时执行，agent 不主动触发；执行前展示 `git status` / `git diff` 或待操作
  文件清单供用户确认。提交保持单一目的。权限层以 `ask` 拦截，逐次人工批准。
- 完成前运行[开发指南](docs/guides/development.md)中的完整门禁并展示输出。

### 完成检查

1. 不把子项目文件或 dataset 数据加入本仓库索引。
2. **未在 Axiom-Flow / QED-Tracker 工作区产生越权代码改动**；仅用户明确委派根侧执行、范围与授权已记录且遵守目标仓库门禁的改动可保留，其余误产生改动仍登记移交。
3. 涉及子项目的改动遵守其门禁；无论默认请求制还是明确委派制，根仓库 agent 与 subagent 均不执行子项目 git。
4. 声称完成前已运行验证命令并展示输出。
5. 未获得明确要求不得提交 git。
