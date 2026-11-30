# ADR 0042：架构结果文档契约与稳定关联边界

状态：Accepted
日期：2026-11-28
领域：工程治理
决策阶段：v1.1
取代：—
被取代：—

## 背景

三项目 `docs/architecture/` 当前同时承载架构结果、实现进展、任务裁决、历史批次与运行读数，导致同一事实在多处维护并相互漂移。已确认的审查发现包括：根 API 总数与分类计数不一致，子项目 API 文档存在漏项与响应形状错误，数据库正文混入正式库运行现状，code-map 对前端与脚本覆盖不足。

用户确认 architecture 只保存当前架构结果，过程事实归 plans、trackers 与 history；三项目采用统一的英文文件命名和结果文档元数据，并在规则进入稳定文档后巩固归档本决策。

## 决定

1. **architecture 是结果文档**：正文描述当前边界、契约、数据设计与模块映射，不保存任务进展、验收过程、迁移执行记录、历史改判或现网读数。
2. **元数据只保留设计状态**：architecture 正文只声明 `设计状态`；不声明实现状态、最后更新、确认状态。`关联文档` 只指向稳定文档，例如 `design/` 与 `standards/`；代码、测试与 DesignRef 映射由 code-map 承担，不关联 ADR、todo 或计划。
3. **禁止过程性编号进入正文**：不得出现任务、缺陷、计划或决策编号，包括 `REQ-*`、`PLAN-*`、`DEFECT-*`、`ARCH-*` 与 `ADR *`。端口、表名、端点路径、组件名与稳定项目名称不在禁止范围，`QED-Engine`、`QED-Tracker` 等名称照常使用。
4. **三项目目标结构统一为 17 份**：QED-Engine 7 份，QED-Tracker 5 份，Axiom-Flow 5 份；合计索引 3 份、稳定正文 14 份。文件命名使用英文；Tracker 的 `system-overview.md`、`api.md` 与 AF 的 `api.md` 分别改为 `overview.md`、`api-contracts.md`。Tracker 主链路稳定结论并入 overview，流程细节归 design，历史叙事归 history。
5. **API 契约以运行事实核验**：逐端点交叉核对源码路由、FastAPI OpenAPI 与实际 HTTP，记录方法、路径、用途、消费方、请求与响应形状、错误语义、读写属性、存活状态和处置结论。只有设计确定且实际存在的接口进入稳定正文；无消费方端点必须明确标为兼容保留、过渡或待裁移除。规划端点与历史过程移出正文，行为差异另立修复或移交，不在文档任务中改业务代码。
6. **数据库设计保持根仓库总正本**：根 `database-design.md` 继续承载全库 16 表列级设计；子项目数据库文档只写建表面、迁移机制与实现镜像。正式 QED 库核验只读，对账表集合、列、类型、可空性、默认值、索引、外键、字符集与迁移指针。结构差异先区分文档错误与实现错误；任何 DDL/DML 另走人工窗口。
7. **code-map 扩展为完整代码追溯面**：根仓库受管范围扩展至 `backend/qed_engine/`、`tests/`、`web-ui/src/` 与 `scripts/`；子项目按各自规则覆盖 `src/` 与 `tests/`。code-map 只保存职责、边界、DesignRef、测试与稳定文档关联，不保存任务叙事。
8. **规则与守护同批落地**：文档治理、代码规范、AGENTS、导航、code-map、DesignRef 与契约测试在同一变更内同步。守护至少覆盖文件集合、元数据、稳定关联、过程编号、端点清单与分类计数、code-map 双向覆盖；语义守护补充请求响应形状、状态字段与读写边界。
9. **三项目分责实施**：根仓库负责根文档与跨项目总契约；Tracker 与 Axiom-Flow 的正文、测试和必要代码由各自责任线按本规则落地。根仓库不执行子项目 git，不越权修改子项目代码或数据库。
10. **巩固归档**：本决策被稳定文档与契约测试完整承接后，按 ADR 治理规范移入 `history/adr/v1.1/`，状态保持 Accepted，不改为 Superseded；归档时同步重算相对链接。

## 后果

- architecture 不再随普通任务开关更新，过程事实只在 plans、trackers 与 history 维护。
- API 文档从“静态清单”升级为“运行事实可核验的契约”，计数错误与语义漂移由统一端点清单和语义用例共同守护。
- 数据库正文不再记录库内现状；正式库差异形成只读报告，结构修正与实施窗口分离。
- code-map 能反向定位前端、脚本和测试模块，但不再承载历史任务叙述。
- 文件更名、删除与数据库核验仍按阻止项和正式库操作边界执行；本决策不授权业务代码、DDL 或子项目 git 操作。

## 关联

- 前序：[ADR 0025](../../../adr/0025-database-design-master-doc-and-ddl-ownership.md)、[ADR 0035](../../../adr/0035-unified-sixteen-table-database-design.md)、[ADR 0037](../../../adr/0037-adr-consolidation-global-identity-and-archive.md)、[ADR 0040](../../../adr/0040-standards-boundary-guides-and-subproject-git.md)、[ADR 0041](../../../adr/0041-task-ledger-and-service-goals-fact-boundary.md)
- 正本：[文档治理规范](../../../standards/doc-governance.md)、[代码规范](../../../standards/code-standards.md)、[三项目四服务总体架构](../../../architecture/four-service-architecture.md)、[代码与设计映射表](../../../architecture/code-map.md)
- 守护：`tests/contract/test_architecture_documents.py`、`tests/contract/test_code_document_mapping.py`、`tests/contract/test_api_endpoint_inventory.py`、`tests/contract/test_design_documents.py`
- 承载：[REQ-050 文档优化长期任务](../../../plans/2026-09-29-ordinary-tasks-round.md)、[REQ-046 API 接口文档对齐计划](../../plans/2026-11/2026-11-26-req046-api-documentation-alignment.md)
