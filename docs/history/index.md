# 历史索引

状态：Current
最后更新：2026-11-30

本目录选择性保留长期审计证据、旧基线文档和 Git 锚点。归档与删除规则见
[文档治理规范](../standards/doc-governance.md)。

> W40 两级索引（2026-11-30）：L1 本页只做入口导航；四个月份计划归档见各月 L2 索引，
> ADR／标准／基线保持原有专门索引。查询顺序：L1 → L2 → 摘要卡（正文头部）→ 正文证据锚。
> 索引与摘要卡由 `tests/contract/test_history_index.py` 守护；索引本身不保存判据正文。

## 归档入口

| 类别 | 索引 | 说明 |
| --- | --- | --- |
| ADR（v0.1） | [adr/v0.1/index.md](adr/v0.1/index.md) | 11 份，保持 Accepted 作历史审计 |
| ADR（v1.1） | [adr/v1.1/index.md](adr/v1.1/index.md) | 15 份，已吸收或已整合 |
| 计划（2026-08） | [plans/2026-08/index.md](plans/2026-08/index.md) | 30 份归档计划 |
| 计划（2026-09） | [plans/2026-09/index.md](plans/2026-09/index.md) | 43 份归档计划 |
| 计划（2026-10） | [plans/2026-10/index.md](plans/2026-10/index.md) | 36 份归档计划 |
| 计划（2026-11） | [plans/2026-11/index.md](plans/2026-11/index.md) | 50 份归档计划 |
| 标准（已并入） | [standards/governance-contract.md](standards/governance-contract.md) | 已并入 standards/testing.md |
| 起源基线 | [QED设计文档.txt](QED设计文档.txt) | 立项原始设计，仅背景参考 |

## 摘要卡契约（W40 约定，非 standards 规则）

归档文件标题之后以 HTML 注释承载 `HIST-SUMMARY` 卡：`任务ID / 主题 / 结论 / 关闭日期 / 承接文档`。
超过 50 KB 的归档文件另附 `.summary.md` 伴生卡；原正文不拆分、结论不改写。

W40 收口读数（2026-11-30）：159 份归档计划 100% 登记 L2 索引、100% 带摘要卡；18 份 >50KB 文件附伴生卡；任务ID 缺失 5、承接文档缺失 43（均为早期无标引文档，按 `—` 如实登记）。门禁：契约 134 passed、根全量 pytest 1061 passed、Ruff `All checks passed`、Markdown 链接与索引守护 6 passed。索引与卡片由 `tests/contract/test_history_index.py` 守护，新归档文件若缺卡片或漏登记即红。
