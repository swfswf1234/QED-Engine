# REQ-099 欠账回收·structure 透传与逐条回执（req099-structure-passthrough-debt）

状态：Accepted
任务类型：B
最后更新：2026-11-27
关联 ADR：[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)（解析能力归属：结构写入归 8902，
8900 只透传）、[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0036](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)（任务身份与父锚）
关联设计：[api-contracts.md](../architecture/api-contracts.md) §④（8900 透传契约登记位）、
[parsing-ui.md](../design/frontend/parsing-ui.md)（页框图工作台与 R1 承接位）、
[cross-project-contracts.md](../design/cross-project-contracts.md)（跨项目回执口径）
关联 Tracker：`docs/trackers/todo.md` REQ-181（父任务：REQ-197）
归档判定：Retain（欠账回收与跨项目回执是解析面接缝的判据来源）

> 本壳只写目标陈述与过程证据；成功标准正本在 todo 行的 REQ-181 行（ADR 0023，不复制判据）。

## 目标与成功标准

目标：回收 REQ-099 以 Partial 关闭时明确留下的两项硬欠账——① 8900 对 8902 structure/regions 的透传与
前端读视图合并，使"画 N 框→解析→出 N 块且 bbox 一致"端到端判据成立；② Axiom-Flow PLAN-018 R1~R6
逐条书面回执（落地/推后/拒绝＋排期）。验收判据正本见 [todo.md REQ-181 行](../trackers/todo.md) 的
成功标准列（S1~S4）。

## 范围与非目标

- 范围内：`backend/qed_engine/api/axiom.py` 与 `clients/axiom_client.py` 增 structure/regions 透传；
  `api-contracts.md` §④ 与 `parsing-ui.md` 同步登记；前端 page-image regions 读视图合并
  （`web-ui/src/stores/parsing.ts`、`api/axiom.ts`、`ParseToolbar.tsx` 现有接线收口）；定向回归测试与
  契约测试；向 Axiom-Flow 发函取 W3/W5/W7/W8 逐条回执并在本壳留痕。
- 非目标：不实现 R4（双栏取字）与 R5（节题类型）——对方裁长线、归 REQ-197；不改 8902 侧代码；
  不新增表/DDL；不重开 REQ-099（其 Partial 关闭结论与判据零改写不倒退）。

## 前置条件

1. REQ-099 已于 2026-11-25 按 Partial 关闭，欠账范围以本壳与 completed.md REQ-099 行为准；
2. Axiom-Flow PLAN-018 已按用户口述收尾，但逐条回执与「AF 达 V1.0」门槛未兑现——发函前先确认对方
   承接意愿与新排期（门槛倒挂须由用户裁决是否豁免）；
3. 8902 `PUT /books/{id}/pages/{no}/structure` 与 regions 读投影实际可用（对方已完成 W1/W2 实施，需现网
   复验端点形状）；
4. 本任务为代码＋契约改动，按 AGENTS.md 变更分级先评审本壳再动代码。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 现网复验 8902 structure/regions 端点形状与「画 N 框→出 N 块」可行性 | 未开始 |
| W2 | 8900 `PUT …/pages/{no}/structure` 透传＋`axiom_client` 方法＋`api-contracts.md` §④ 登记（TDD） | 未开始 |
| W3 | 前端 regions 读视图合并与端到端判据用例（先红后绿） | 未开始 |
| W4 | 向 Axiom-Flow 发函取 PLAN-018 W3/W5/W7/W8 逐条书面回执并留痕；门槛倒挂裁决记录 | 未开始 |
| W5 | 全量门禁（pytest/ruff/contract/前端）+ demo 门真机走通一条「画框→解析→bbox 一致」 | 未开始 |

## 过程与证据

- **2026-11-25**：REQ-099 按用户裁决 Partial 关闭，S1（逐条回执）与 S2（8900 structure 透传＋端到端
  判据）两项硬欠账未达，按 ADR 0022 决定 4「新工作另登行不扩载」另立本行。取证：实测
  `backend/qed_engine/api/axiom.py` 无 structure 路由（仅 `_project_structure` 的 KP 派生）、
  `api-contracts.md` §④ 仍标「8900 透传待实施」、对方 PLAN-018 W6 仍「待开始」（对方归档壳 :369）。
  本行不追认 REQ-099 的 S1/S2 达成，仅承接其回收工作。
- **2026-11-27（ADR 0036）**：FEAT-006 → REQ-197；REQ-181 当前父任务为 REQ-197。2026-11-25 过程证据保留原文与旧编号。

## 验证与验收

- 后端：`pytest tests/test_api.py -q` 新增透传用例；`pytest tests/contract -q` 端点总表双向等值；
  `ruff check backend tests` 净。
- 前端：`vitest` 定向用例（regions 读视图合并、画框提交载荷逐键相等）＋`tsc --noEmit`＋`npm run build`。
- 真机 demo 门：8903 画 N 框→解析本页→出 N 块且每块 bbox 与框一致（N≥2），请求全指 8900、控制台零错；
  记录在壳「过程与证据」，到门暂停待人工验收。

## 回滚

- 透传端点与客户端方法为纯增量，撤下即回现状；契约登记随端点同步撤销；
- 前端读视图合并为纯消费层改动，不写库、不重解析；零 DDL、零迁移、零真删。

## 关闭与归档

W1~W5 全部达成且 demo 门人工通过后，对照 REQ-181 行 S1~S4 逐条打勾，关闭本壳（终态＋关闭结果）
并把任务行移入 completed.md；壳按 Retain 归档 `history/plans/2026-11/`。
