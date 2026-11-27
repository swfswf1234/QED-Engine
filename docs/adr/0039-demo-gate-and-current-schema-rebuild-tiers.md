# ADR 0039：demo 门续行与 schema 重建档位按外部写方收窄

状态：Accepted
日期：2026-11-27
领域：工程治理
决策阶段：v1.1
取代：[ADR 0024](../history/adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)
被取代：—

## 背景

ADR 0024 将 `qed_llm_calls` 与测试库一并归入自由重建档，并规定免备份。当前数据库总设计 §7.3 已把
`qed_llm_calls` 单列为“有外部写方例外档”：8901 local 会直写审计行，DROP 重建会毁掉他项目历史；
`qed_test` 则归入自由重建档。0026 的背景仍称 `qed_test` 属备份确认档，与总设计相反。

稳定文档与后续数据库决策已经给出当前口径，但 ADR 未同步，导致读者从 0024 会得出错误操作结论。
用户要求把已改变的决策从当前 ADR 中清理并归档。本 ADR 保留 0024 的 demo 门与范围锁死，只改判
schema 档位，并以数据库总设计为唯一运行事实源。

## 决定

1. **demo 门继续有效**：多工作项 B 类计划的第一项必须是核心场景端到端最小可跑 demo，到门暂停等待
   人工验收；范围不得超出已批准设计与计划。运行规则由 `task-lifecycle.md` 与 `code-standards.md`
   承载。
2. **schema 重建按数据再生性与外部写方定档**：
   - `qed_test` 全库与纯日志账目表属自由重建档，可 DROP+CREATE 或由建表面自愈；
   - `qed_llm_calls` 因存在 8901 local 外部写方，属例外档，只做追加式 ALTER，绝不 DROP 重建；
   - 解析产物、下载登记、知识点树、练习数据与学习人工位属备份确认档，临时备份后经用户确认再重建；
   - 生产 `qed` 库任何档位都不适用，DDL 一律走人工窗口；
   - 单表继承表按较严档位定档，判不清时按备份确认档执行。
3. **唯一事实源**：逐表档位与操作边界只写在 `database-design.md` §7.3；子项目文档、技能和 ADR 只放
   指针，不复制第二份档位表。
4. **0026 的背景注记勘误**：其“`qed_test` 属备份确认档”只反映当时执行窗口，不再作为当前档位；
   当前 `qed_test` 自由重建，以数据库总设计 §7.3 为准。
5. **完整取代 0024**：旧 ADR 状态改为 Superseded、双向登记并归档；demo 门与范围锁死由本 ADR 与稳定
   文档继续承载。

## 后果

- 读取 ADR 不再得到“可 DROP `qed_llm_calls`”的危险结论。
- 测试库仍可快速重建，生产库与外部写方审计账仍受严格保护。
- demo 门和范围锁死没有回退，任务仍须先证明核心价值再扩展。
- 档位变化以后只改数据库总设计；若档位模型本身再次改变，再新增 ADR，不再静默修改旧决定。

## 关联

- 前序：[ADR 0019](../history/adr/v1.1/0019-runtime-artifact-placement-and-no-long-term-backups.md)、
  [ADR 0026](0026-v1-root-table-family-freeze.md)、
  [ADR 0035](0035-unified-sixteen-table-database-design.md)
- 正本：[数据库总设计](../architecture/database-design.md) §7.3、
  [任务生命周期](../standards/task-lifecycle.md)、[代码规范](../standards/code-standards.md)
- 守护：`tests/contract/test_architecture_documents.py`、`tests/contract/test_adr_governance.py`
- 承载：[REQ-050 文档优化长期任务](../plans/2026-09-29-ordinary-tasks-round.md) W37
