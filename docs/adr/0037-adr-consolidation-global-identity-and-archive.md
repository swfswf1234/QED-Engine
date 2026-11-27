# ADR 0037：ADR 分层收敛、同版本巩固归档与全局编号

状态：Accepted
日期：2026-11-27
领域：工程治理
决策阶段：v1.1
取代：[ADR 0031](../history/adr/v1.1/0031-dsh-agent-tooling-and-approval-conventions.md)
被取代：—

## 背景

当前根仓库共有 36 份 ADR：`docs/adr/` 25 份、`docs/history/adr/v0.1/` 11 份。固定文档已经承接多数
运行规则，但当前 ADR 目录仍同时存放高成本长期决策、已吸收规则、一次性退役决定和机器环境事实；
v0.1 的 11 份 ADR 又被批量标为 Superseded，却没有对应后继。编号规则残留“新版本从 0001 开始”，
与全局唯一守护冲突；同版本巩固归档也缺少明确入口。

2026-11-27 用户要求整体判别 ADR，将仍适用的结论载入稳定文档，把临时、过期和已被整合的决策归档，
并保留历史审计价值。本 ADR 只决定 ADR 体系的配置与归档机制，不复制架构、设计或任务正本文。

## 决定

1. **三层职责固定**：
   - `docs/adr/` 只保存仍在发挥作用的高成本决定、关键取舍与 Proposed 决策；
   - `standards/`、`architecture/`、`design/`、`goals/` 保存可执行规则和当前事实；
   - `docs/history/adr/<version>/` 保存已吸收、已整合、过期或一次性决定的审计证据。
2. **允许同版本巩固归档**：Accepted ADR 被稳定文档完整吸收，或被一份 Accepted 整合 ADR 完整取代时，
   可在同一版本移入 `history/adr/<version>/`。仅被吸收者保持 Accepted；被完整取代者改为 Superseded，
   并按既有规则登记双向关系。归档不删除正文、不销毁理由。
3. **编号全局永久唯一**：当前与全部历史 ADR 共用编号空间；下一号取所有已登记 ADR 的最大编号加一。
   任何版本、归档或重建索引都不得重置为 0001。
4. **版本末期归档不改变状态**：版本结束时只移动 Accepted ADR 与索引，不把 Accepted 批量改成
   Superseded。v0.1 的 0001～0011 因无完整后继，恢复为 Accepted；部分结论被后续 ADR 或稳定文档
   改判时，只在正文关联与历史索引注明，不伪造完整取代链。
5. **Superseded 必须有后继**：凡状态为 Superseded 的 ADR，必须至少指向一份 Accepted 后继，并由后继
   反向登记。取消“版本批量归档可无后继”的测试豁免。
6. **部分改判不改状态**：部分补充、范围收紧和例外扩展只写正文关联；完整取代才改变状态并立即归档。
7. **本轮归档清单**：

   | ADR | 处置 | 状态 | 承接位置 |
   | --- | --- | --- | --- |
   | 0013 | 稳定文档已完整吸收 | Accepted，归档 | `docs/standards/doc-governance.md` 规范体系与事实边界 |
   | 0015 | 一次性目录退役已完整吸收 | Accepted，归档 | `docs/standards/doc-governance.md` 目录边界 |
   | 0031 | DSH 环境事实、通用审核姿态与任务产物规则重新归位；目标剧变规则以现行任务生命周期为准 | Superseded，归档 | `docs/standards/local-dev.md`、`AGENTS.md`、`task-lifecycle.md`、`storage-conventions.md` |
   | 0016／0020／0021／0022／0029／0032 | 任务治理整合 | Superseded，归档 | [ADR 0038](0038-integrated-task-governance.md) 与 `task-lifecycle.md` |
   | 0024 | demo 门保留，schema 档位按现行数据库总设计收窄 | Superseded，归档 | [ADR 0039](0039-demo-gate-and-current-schema-rebuild-tiers.md) 与 `database-design.md` §7.3 |

8. **链接同批改造**：归档 ADR 的全部 Markdown 链接必须在同一变更重算；不保留兼容副本、不留下
   指向旧路径的悬空链接。纯文本 `ADR NNNN` 审计别名可保留。

## 后果

- 当前 ADR 目录从 25 份收敛到 18 份：保留 15 份仍有效决定，新增 0037～0039，归档 10 份。
- 历史状态恢复真实语义，Superseded 不再被误用为“已归档”的同义词。
- 编号与引用长期稳定，归档不会迫使下一号回退或产生重复编号。
- 本轮需要一次性改造约六百处相关 Markdown 链接；收益是后续归档不再积累兼容层。
- 0031 的机器事实仍可在本地开发标准查到，通用审核纪律仍由 AGENTS 约束，但不再以长期 ADR 形式
  占据当前决策目录。

## 关联

- 后续整合：[ADR 0038](0038-integrated-task-governance.md)、
  [ADR 0039](0039-demo-gate-and-current-schema-rebuild-tiers.md)
- 标准：[ADR 治理规范](../standards/adr-governance.md)、
  [文档治理规范](../standards/doc-governance.md)
- 守护：`tests/contract/test_adr_governance.py`、`tests/contract/test_markdown_links.py`
- 承载：[REQ-050 文档优化长期任务](../plans/2026-09-29-ordinary-tasks-round.md) W37
