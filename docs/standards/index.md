# 规范索引

状态：Current
最后更新：2026-11-27

本目录是工程治理规则的唯一事实源。根 [AGENTS.md](../../AGENTS.md) 负责快速路由，指南负责操作
步骤，ADR 负责决定及理由；这些位置不得复制标准正文。

**确认状态**：当前过渡态为 8 份标准，其中 7 份已确认；[goals 文档结构契约](goals-document-contract.md)
暂定。ADR 0034 正式转正后，该契约迁入 `design/`，standards 收敛为 7 份＋index。本地环境事实已迁至
[本地开发环境](../guides/local-dev.md)，代码追溯规则由[代码规范](code-standards.md)单一承接。

任务实体、编号、唯一父任务、长期单表、执行槽与跨项目支持本地收口以[任务生命周期](task-lifecycle.md)「任务实体与功能归属」为准；索引只列治理对象与门禁。

| 标准 | 治理对象 | 权威产物 | 自动门禁 |
| --- | --- | --- | --- |
| [任务生命周期](task-lifecycle.md) | 任务分类、计划准入、tracker 状态、实施门禁与关闭交付 | 计划正文及 tracker | `tests/contract/test_plan_governance.py`、`tests/contract/test_tracker_governance.py` |
| [文档治理规范](doc-governance.md) | 文档分类与事实边界、设计文档结构契约、goals 服务目标文档分类、确认状态、文档生命周期、任务与文档绑定、写作命名索引元数据、归档与删除 | 当前文档树及 History | `tests/contract/test_document_structure.py`、`tests/contract/test_markdown_links.py`、`tests/contract/test_standard_governance.py` |
| [ADR 治理规范](adr-governance.md) | ADR 准入、全局编号、元数据、状态、取代关系与归档路径 | ADR 正文及 ADR index | `tests/contract/test_adr_governance.py` |
| [代码规范](code-standards.md) | 代码风格、命名、类型与错误处理、日志、依赖声明、前后端分层、允许/禁止清单、code-map 与模块 DesignRef 同步 | 受管源码、`docs/architecture/code-map.md` 与工具配置（`pyproject.toml`、`tsconfig`） | `tests/contract/test_code_standards_governance.py`、`tests/contract/test_code_document_mapping.py`、`tests/contract/test_api_endpoint_inventory.py` |
| [临时目录与数据存储规范](storage-conventions.md) | 统一数据根、顶层白名单、raw/tmp/parsed 三区规则、元数据 JSON 岛禁止、临时目录生命周期、原子落盘、测试隔离与 Agent 工作临时目录、仓库根运行时产物落点与备份面 | `dataset/` 目录约定、数据根布局与仓库根 `logs/`/`tmp/` 运行面 | `tests/contract/test_storage_conventions_governance.py` |
| [测试架构与门禁](testing.md) | 测试职责、分层、隔离、替身、门禁与覆盖率证据；治理契约测试的守护面清单、契约头、编写约定与新增流程 | 分层测试目录、`tests/contract/` 契约测试与守护面清单 | `tests/contract/test_test_suite_governance.py` |
| [跨项目协作规范](cross-project-collaboration.md) | 三项目间的需求传递、评审、执行、验收回执与执行纪律 | 对方项目设计文档 + todo 任务 + 根总台账 | `tests/contract/test_cross_project_collaboration.py` |
| [goals 文档结构契约](goals-document-contract.md) | docs/goals 服务目标稿的五层结构、能力事实边界与 todo 大任务同步 | `docs/goals/` 四份服务目标稿及索引 | `tests/contract/test_goals_document_contract.py` |
