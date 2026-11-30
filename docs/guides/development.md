# 开发指南

状态：Current
最后更新：2026-11-27
依据 ADR：[0001 契约测试](../history/adr/v0.1/0001-root-contract-tests.md)、
[0012 AI 开发守则](../history/adr/v1.1/0012-ai-development-conduct.md)、
[0036 五类任务与跨项目本地收口](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)

本指南保存根仓库 QED-Engine **怎么开发**：流程、步骤与边界。事实分工如下——

| 内容 | 唯一维护位置 |
| --- | --- |
| 本机环境事实（conda 名/路径/版本、Node/npm、机器标识、端口） | [本地开发环境](local-dev.md) |
| 可复制命令（安装/测试/门禁/构建/启动） | 本指南「环境速查与命令矩阵」 |
| 服务启停与排障 | [操作指南](operations.md) |
| 工程治理规则（测试/文档/任务/ADR） | [规范索引](../standards/index.md) |
| Agent 入口与变更分级判据 | 根 [AGENTS.md](../../AGENTS.md) |

子项目开发命令以各自 `docs/guides/development.md` 为准（跨项目契约只链接不复制）。

## 定位与边界

- **本指南负责**：开发流程与步骤、门禁命令、代码-文档追溯的落地做法。
- **本指南不负责**：治理规则正文（在 `standards/`）、架构与设计契约（在 `architecture/`、
  `design/`）、服务运维（在 [operations.md](operations.md)）。
- **维护契约**：[文档治理规范](../standards/doc-governance.md) 规定 `guides/` 为人类文档、
  agent 不主动整理；唯一例外是本指南「开发流程」节——AI 开发守则由
  [ADR 0012](../history/adr/v1.1/0012-ai-development-conduct.md) 授权 agent 维护，其余节默认由人类维护，
  agent 只提建议。

## 环境速查与命令矩阵

环境事实（conda 名、解释器路径、Python/Node 版本、机器 UUID、端口速查）以
[本地开发环境](local-dev.md) 为准，本节不复制。可复制命令统一在本节维护：

| 操作 | 命令 |
| --- | --- |
| 安装/更新依赖 | `conda run -n QED_env python -m pip install -e ".[dev]"` |
| 全量测试 | `conda run -n QED_env python -m pytest tests -q` |
| 契约门禁 | `conda run -n QED_env python -m pytest tests/contract -q` |
| 单文件测试 | `conda run -n QED_env python -m pytest tests/test_llm_gateway.py -q` |
| 代码质量 | `conda run -n QED_env python -m ruff check backend tests`（缓存落 `tmp/ruff-cache/`，不生成根目录 `.ruff_cache/`） |
| 手动起 8900 | backend/ 目录下 `conda run -n QED_env python -m uvicorn qed_engine.api.main:app --port 8900` |
| 前端门禁 | web-ui/ 下 `npm run build && npm test && npx tsc --noEmit` |

> 命令中的环境名以 [本地开发环境](local-dev.md) 为准（本机为 `QED_env`，注意大小写）。
> 服务启停与常见环境坑见 [本地开发环境](local-dev.md)「常见环境坑」与
> [操作指南](operations.md)。
> 运行产物按 [临时目录与数据存储规范](../standards/storage-conventions.md) 收口：pytest 已配
> `-p no:cacheprovider`（不生成 `.pytest_cache/`），ruff 缓存落 `tmp/ruff-cache/`；`pip install -e`
> 用现代 setuptools editable 钩子、不在源码树生成 `*.egg-info/`（旧 `backend/qed_engine.egg-info/`
> 为 2026-09 遗留，可直接删除）；一次性探针目录 `.zz-probe/` 已入忽略名单。

## 开发流程（六步）

每项目独立走六步；变更边界判据见根 [AGENTS.md](../../AGENTS.md)「变更分级与边界」。技能只做
薄触发与指路，正文以本仓库 docs 为准。

| 步 | agent 动作 | 人类决策点 | 事实源 | 技能 |
| --- | --- | --- | --- | --- |
| 1 进场读必读 | 读状态快照、台账与相关标准 | 交付任务、定优先级 | [project-status](../trackers/project-status.md)、[todo](../trackers/todo.md)、[standards](../standards/index.md) | `qed-intake` |
| 2 定级 | 判变更对象与 A/B/C/D 分类，给出方案 | **拍板定级**（未定级不实施） | [AGENTS.md](../../AGENTS.md)、[task-lifecycle](../standards/task-lifecycle.md) | `qed-intake` |
| 3 立项 | 写 `plans/` 计划 + todo 登记（元数据/章节/关联 Tracker） | **评审计划** | [task-lifecycle](../standards/task-lifecycle.md)、[doc-governance](../standards/doc-governance.md) | `qed-plan` |
| 4 实现 | 用 code-map 定位模块；前端先出最小单屏原型并逐轮吸收反馈，用户确认满意后才修改 `web-ui/src/`；其余实现先测试后实现（TDD） | **前端确认原型**；大任务到 demo 门暂停待人工验收（ADR 0039） | [code-map](../architecture/code-map.md)、`design/`、[testing](../standards/testing.md) | `qed-implement` |
| 5 验证 | 跑完整门禁，前端按构建、测试、类型检查与真实浏览器验证整理证据（测试数字/提交 hash） | **验收** | [testing](../standards/testing.md)、[local-dev](local-dev.md) | `verification-before-completion`、`qed-frontend-check`（前端条目） |
| 6 收尾 | 计划两态判定、todo 移 `completed.md`、同步设计/架构/索引 | **确认关闭** | [task-lifecycle](../standards/task-lifecycle.md)、[doc-governance](../standards/doc-governance.md) | `qed-closeout` |

- **本指南不复述治理规则**：变更分级判据在根 [AGENTS.md](../../AGENTS.md)「变更分级与边界」表；
  登记与收口细则（行的两列承载口径、400 上限与禁进展词、达成即收、一行一文档锚、轮次不增设与
  归并不删壳、关闭取值与证据落点，由 `tests/contract/` 的 G1~G9 守护）**唯一正文在**
  [任务生命周期](../standards/task-lifecycle.md)。现行基准为 [ADR 0038](../adr/0038-integrated-task-governance.md)／[0036](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)／[0023](../adr/0023-todo-row-carries-scope-and-criteria.md)；历史决策按编号读
  [ADR 0016](../history/adr/v1.1/0016-todo-registration-one-task-one-plan.md) /
  [0020](../history/adr/v1.1/0020-task-closure-cadence-and-thin-registration.md) /
  [0021](../history/adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md) /
  [0022](../history/adr/v1.1/0022-task-chain-clarifications.md) /
  [0023](../adr/0023-todo-row-carries-scope-and-criteria.md)，不在本指南重述。
- **裁决先落笔**：会话内的设计裁决（含验收改判、多选问答拍板）必须**先登记为计划壳
  （或对应设计文档）的裁决记录行，再开始改代码**；收口时补文档不算数。多轮改判每轮各记
  一行（判据：2026-09-24 REQ-033 二改/三改轮，裁决只存对话导致事实源断档）。
- **冲突先复述**：新指令与本会话刚确认的裁决或现行文档**直接冲突**时，先向用户复述冲突点
  并获确认再动手（判据：2026-09-24 发错窗口的误令被字面执行、全链路回退）。
- 遇到 bug/测试失败先用 `systematic-debugging` 定位根因，禁止猜测性修复。

## 门禁与证据

命令原文只在「环境速查与命令矩阵」节维护，本节不重复：完成前跑**全量测试** +
**契约门禁** + **代码质量**三行，命令逐条取自该表（解释器与环境事实见
[本地开发环境](local-dev.md)）。

- 分层：单元/集成测试 `tests/`（根）+ 契约测试 `tests/contract/`；规则见
  [测试架构与门禁](../standards/testing.md)。
- 使用 `--strict-markers`，标记需在 `pyproject.toml` 注册；当前测试不使用 marker。
- 文档治理规则变更必须同步运行 `tests/contract/` 守护测试。
- 前端门禁（web-ui 改版后）：`cd web-ui && npm run build && npm test`（vitest）+ `tsc` 无错。
- 证据格式：门禁数字、提交 hash、验收记录写入承载壳的 `## 过程与证据` 节；任务关闭时该批
  证据随 `completed.md` 行摘要承接，**不写回 todo 行**（[ADR 0023](../adr/0023-todo-row-carries-scope-and-criteria.md)）。

## Qoder 浏览器验证

8903 的真实浏览器验收统一按以下步骤执行；技能只保留触发与判据，不绑定具体工具名。

1. 确认 8903 前端与 8900 后端在运行，前端改动已先执行 `npm run build`；比对 8903 实际加载的
   `assets/index-*.js` 与 `web-ui/dist/index.html` 的哈希，不一致即仍在查看旧产物。
2. 新开页面或加 `?v=<批次>` 强刷，避免 SPA hash 路由继续使用旧标签页中的旧包。
3. 用浏览器自动化能力打开 `http://127.0.0.1:8903/`，先确认页面骨架，再完整走一次本次改动的黄金路径。
4. 检查控制台无新增报错、网络请求全部指向 8900 且无 4xx/5xx；抽查空数据态、加载态及改动涉及的子视图。
5. 版式或形态改动必须在 1600 / 1200 / 860 三档宽度实测。Qoder 内置浏览器视口可能为 0×0，
   此时截图与指针点击不可用，改用脚本读取布局：设置 `innerWidth` 后触发 `resize`，并用
   `Range.selectNodeContents(node)` 量文本左缘像素；记录实测值，不以窄屏侧滑形态代替对齐结论。
6. 留存最终截图；截图不可用时记录按钮名单、文本左缘像素、禁现词命中数等脚本读数，并如实注明
   「未取得截图」。任一步失败即转 `systematic-debugging`，修复后整条路径重跑。

无法启动服务或浏览器不可用时，明确声明「未做浏览器验证」；静态类型检查与测试通过不等于功能正确。

## 文档与映射同步

- 受管模块（`backend/qed_engine/` 与 `tests/`）文件头必须声明
  `设计关联（DesignRef）：docs/...<文档>.md` 与 `实现状态：Current`。
- 架构或设计契约变化同步 `docs/architecture/code-map.md` 后运行
  `tests/contract/test_code_document_mapping.py`；架构变更运行
  `tests/contract/test_architecture_documents.py`；设计变更运行
  `tests/contract/test_design_documents.py`。
- 文档体系规则（确认状态、版本机制、归档）见
  [文档治理规范](../standards/doc-governance.md)。

## 子项目开发速览

| 项目 | 现状 | 分支与门禁 |
| --- | --- | --- |
| Axiom-Flow | 8902（已迁移，8000 兼容保留） | 分支 `release`；本地门禁 + 契约测试；启动/验证命令见 `Axiom-Flow/docs/guides/` |
| QED-Tracker | 8901（已服务化，写操作后台任务 + 轮询） | 分支 `develop`→`release`→`main`；启动/验证命令见 `QED-Tracker/docs/guides/` |

跨项目执行的简要流程、授权记录与 git 红线见
[跨项目协作规范](../standards/cross-project-collaboration.md) 与 [ADR 0043](../adr/0043-delegated-cross-project-execution.md)。

### 跨项目执行简要流程

1. **默认请求制**：根仓库登记请求与成功标准；目标仓库建计划、评审后实施并回执。
2. **明确委派制**：用户对具体任务明确委派根侧执行，根仓库先把目标仓库、范围、判据和授权原话
   写入承载计划，再修改子项目源码、测试、配置与文档；含糊的“优化／改造”不构成授权。
3. **执行与验证**：遵守目标仓库 AGENTS、测试门禁、数据边界与独立性铁律，先红后绿；完整门禁串行运行。
4. **回执与收口**：记录实际改动、门禁实数与未决项，只验收本地成功标准，不把对方排期写成本地关闭前置。
5. **git 红线**：子项目 git 始终绝对禁止，包括只读 `status`/`log`/`diff`；提交与推送只由用户明确要求后执行。
