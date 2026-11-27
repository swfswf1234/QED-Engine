# ADR 0038：任务治理整合为五类任务与薄登记闭环

状态：Accepted
日期：2026-11-27
领域：工程治理
决策阶段：v1.1
取代：[ADR 0016](../history/adr/v1.1/0016-todo-registration-one-task-one-plan.md)、[ADR 0020](../history/adr/v1.1/0020-task-closure-cadence-and-thin-registration.md)、[ADR 0021](../history/adr/v1.1/0021-round-proliferation-cap-and-per-row-doc-anchor.md)、[ADR 0022](../history/adr/v1.1/0022-task-chain-clarifications.md)、[ADR 0029](../history/adr/v1.1/0029-tracker-round-hierarchy-and-row-scope-cap.md)、[ADR 0032](../history/adr/v1.1/0032-functional-task-model.md)
被取代：—

## 背景

0016、0020～0022、0029、0032 分别建立了任务登记、薄登记、文档锚、缺陷通道、分层轮和功能任务模型。
后续 0036 又将任务实体固定为五类并取消活跃 FEAT/ARCH。六份旧 ADR 的有效规则已经由
`task-lifecycle.md` 完整承接，但取代关系分散、部分规则已被改判，继续并列会造成读者必须拼接多份
决定才能判断当前任务治理。

用户要求整体梳理 ADR，把仍有效的结论载入稳定文档、把已被整合的决策归档。本 ADR 将上述六份决定
整合为一份当前基准；不改变 0036 的五类定义，也不改变 0023 的台账列与判据冻结正本。

## 决定

1. **任务实体固定为五类**：核心任务、普通任务、长期任务、修复任务、跨项目支持任务，与 A/B/C/D
   风险分类正交。核心、普通、长期和跨项目支持使用稳定 `REQ-NNN`；修复使用 `DEFECT-NNN`。
   活跃配置不再新发 `FEAT-NNN`、`ARCH-NNN` 或 `PLAN-NNN`。
2. **长期任务只有一张表**：长期方向持续复核、无单一终态，不占普通执行槽，也不拆成多张子表。
3. **一任务一行一壳**：普通计划与 todo 行严格镜像；修复任务按父任务壳登记表或普通任务轮承载，
   不单独建壳；standing 收件箱与设计小修台账沿用既有豁免。
4. **唯一父锚与五执行槽**：普通、修复、跨项目支持必须且只能回指核心或长期父任务；普通任务轮中
   进行中与待验收的上述三类任务合计至多五枚，核心与长期不占槽。
5. **成功标准唯一正本在 todo 行**：S 列条目化、可判定、写定不改；日期、进展词和待提交占位不得进入
   S 列。执行进展、裁决、门禁输出与证据写入计划 `## 过程与证据`，按日期滚动追加。
6. **薄登记与稳定锚**：todo 行只写任务范围、父锚和固定判据；计划壳承载细节。功能轮和普通任务轮
   只是导航分组，不成为独立任务实体；任务描述含稳定文档锚，链接必须可解析。
7. **缺陷两通道不变**：代码行为缺陷走 `DEFECT-NNN` 并补回归测试；仅文档正文错漏走设计类小修台账。
   关闭结果使用 Achieved／Partial／Not Applicable，证据落 completed 与承载壳。
8. **归并不删壳、改判须用户裁决**：整理只改归属与当前身份，不删除历史证据；改判据、改父任务、
   改核心或长期身份、改跨项目责任须用户裁决并留日期记录。
9. **跨项目支持本地收口**：根任务只验收本项目可完成并取证的交付物；对方剩余工作由对方任务体系
   承接，不把等待对方关闭 todo 写成本项目关闭前置。
10. **完整取代六份旧 ADR**：0016、0020、0021、0022、0029、0032 的有效规则由本 ADR 与
    `task-lifecycle.md` 承接，旧 ADR 状态改为 Superseded 并归档。0023 与 0036 继续作为当前基准。

## 后果

- 任务治理只需阅读 0038、0036、0023 三份当前决策，运行规则回到 `task-lifecycle.md`。
- 旧轮次、FEAT/ARCH 迁移和缺陷通道的历史理由仍可在归档 ADR 与 Git 中追溯。
- 成功标准冻结、过程落壳、唯一父锚、五槽与跨项目本地收口没有因整合而放宽。
- 后续任务模型变化只新增一份完整取代 ADR，不再靠多份勘误拼接。

## 关联

- 当前基准：[ADR 0036](0036-five-task-categories-and-local-cross-project-closeout.md)、
  [ADR 0023](0023-todo-row-carries-scope-and-criteria.md)
- 标准：[任务生命周期](../standards/task-lifecycle.md)、
  [跨项目协作规范](../standards/cross-project-collaboration.md)
- 守护：`tests/contract/test_tracker_governance.py`、`tests/contract/test_plan_governance.py`、
  `tests/contract/test_cross_project_collaboration.py`
- 承载：[REQ-050 文档优化长期任务](../plans/2026-09-29-ordinary-tasks-round.md) W37
