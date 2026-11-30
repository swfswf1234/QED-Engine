# ADR 0040：standards 边界收敛、指南迁移与子项目 git 绝对禁止

状态：Accepted
日期：2026-11-27
领域：工程治理
决策阶段：v1.1
取代：—
被取代：—

## 背景

REQ-050 只读审计发现三类治理问题：`standards/` 同时承载可复用规则、本机环境事实与代码追溯规则，部分规则在 AGENTS、索引和技能中重复；`local-dev.md` 混有 Qoder／DSH 工具层事实，却被当成跨项目工程标准；跨项目协作规范允许根 agent 在用户逐个授权后执行子项目 git，与根总纲的禁止口径不一致。

用户确认最终标准数量为 7 份＋索引，Qoder／DSH 双端都保留且本轮只梳理 Qoder，根 agent 对子项目 git 统一绝对禁止；guides 结构测试采用必需文件子集而非严格全集。上述内容改变 standards 实质规则、文档归属与执行边界，按 ADR 准入先立本决策。

## 决定

1. **standards 最终收敛为 7 份＋index**：文档治理、ADR 治理、任务生命周期、临时目录与数据存储、测试架构与门禁、跨项目协作、代码规范。索引只导航治理对象与门禁，不复制规则正文。
2. **代码追溯并入代码规范**：code-map 唯一事实源、模块 DesignRef、文件头与同步门禁由 `code-standards.md` 唯一承载；删除独立的 `code-document-traceability.md`，受管模块清单仍由 `code-map.md` 维护。
3. **本机环境事实迁入 guides**：`standards/local-dev.md` 迁至 `docs/guides/local-dev.md`，继续保留 Qoder 与 DSH 双端事实；standards 不保存机器路径、工具版本、浏览器控制等操作细节。Qoder 浏览器操作步骤归开发指南，技能正文只写端无关动作。
4. **goals 契约按条件迁移**：ADR 0034 转正并满足文档治理的确认条件后，`goals-document-contract.md` 从 standards 迁入 `docs/design/`；迁移完成前仍暂留 standards 并保持暂定，不借本 ADR 自动转正。最终 7 份是迁移完成后的形态，过渡态索引必须如实反映当前文件。
5. **子项目 git 绝对禁止**：根仓库 agent 及其派发的 subagent 不得在 Axiom-Flow／QED-Tracker 工作区执行任何 git 命令，包括只读的 `status`、`log`、`diff`；不得以用户逐个授权、上传指令或工作区存在未提交改动为由例外。需要状态时通过非 git 的只读文件与用户／对方回执获取，提交和推送由用户或对方仓库自行执行。
6. **guides 守护采用必需文件子集**：结构测试固定要求 `index.md`、`development.md`、`operations.md`、`local-dev.md` 存在且索引可达，但允许后续新增其他指南，不以目录全集相等作为门禁。
7. **技能薄化不丢约束**：QED 治理技能只保留触发、执行步骤与标准／指南指针；安全、测试隔离、任务登记和收口判据的正文不得因薄化删除。技能与 AGENTS 均保持端无关，具体浏览器工具操作不写入技能。
8. **本轮不改 0027／0030 业务语义**：两处实现与文档冲突只登记待裁；是否改文档或改实现由后续单独裁决，不随本 ADR 静默改判。

## 后果

- 过渡态 standards 为 8 份＋index；ADR 0034 转正并完成 goals 契约迁移后形成最终 7 份＋index。
- 可跨项目复用的工程规则与单机操作事实分离，子项目复制 standards 时不再带入根仓库工具环境。
- 代码风格与代码追溯只有一个正本，AGENTS、索引和技能改为指针，减少重复维护。
- 根 agent 对子项目只能进行非 git 的只读检查与经流程登记文档，不再保留代执行子项目 git 的授权通道。
- guides 可以继续增加操作文档而不被结构门禁误拦；必需入口缺失仍会判红。
- 0027／0030 的冲突继续可见，不会被误认为已由文档整理解决。

## 关联

- 前序：[ADR 0034](0034-goals-document-structure-contract.md)、
  [ADR 0037](0037-adr-consolidation-global-identity-and-archive.md)、
  [ADR 0038](0038-integrated-task-governance.md)
- 正本：[规范索引](../standards/index.md)、[代码规范](../standards/code-standards.md)、
  [文档治理规范](../standards/doc-governance.md)、[跨项目协作规范](../standards/cross-project-collaboration.md)、
  [本地开发环境](../guides/local-dev.md)
- 守护：`tests/contract/test_standard_governance.py`、`tests/contract/test_document_structure.py`、
  `tests/contract/test_markdown_links.py`、`tests/contract/test_code_document_mapping.py`、
  `tests/contract/test_adr_governance.py`
- 承载：[REQ-050 文档优化长期任务](../plans/2026-09-29-ordinary-tasks-round.md) W38
- 部分补充：[ADR 0043](0043-delegated-cross-project-execution.md) 仅增加明确委派下的根侧代码执行通道；本 ADR 的子项目 git 绝对禁止继续有效。
