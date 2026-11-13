# 8900 书目同步补 roles 键・AF 种类分流的前置（sync-books-roles-key）

状态：Accepted
任务类型：B
最后更新：2026-11-06
关联 ADR：[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（前端与下游只经 8900）、
[ADR 0016](../adr/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../adr/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项演示门）
关联设计：[api-contracts.md](../architecture/api-contracts.md) §④ `POST /books/sync` 与 §6.1 同步 payload 表、
[cross-project-contracts.md](../design/cross-project-contracts.md) §2 书目同步口径、
Axiom-Flow [todo.md](../../Axiom-Flow/docs/trackers/todo.md)（其 REQ-155 是发函行，其在册承接面＝ARCH-036 底座）、
[REQ-151 壳](../history/plans/2026-11/2026-11-03-kp-curation-module-master-task.md)（本行是知识点梳理段 ① 段的前置支撑）
关联 Tracker：docs/trackers/todo.md（REQ-157 任务行登记在普通任务轮 ARCH-035 节·知识点梳理段 ① 解析完毕）
归档判定：Retain（「一条同步行少一键就整轮种类闸失效」的因果取证与 Axiom-Flow 发函原文是本行不可替代的过程记录）

## 目标与成功标准

**目标**＝让 Axiom-Flow 拿得到书目的角色，从而能按两值闭集派生「教材／习题集」并把目录腿、内容腿按书分流：
今天 8900 转发 8902 的 `BookSyncItem` 是**逐键白名单构造**，`roles` 不在名单里——8901 的 `qt_books.roles`
已出全列，8900 却在最后一步把它丢掉，AF 侧只能把每本书都当教材梳理。

条目化判据正本在台账行（ADR 0023，REQ-157 行 S1~S4）；本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- `_verified_books_from_tracker()` 的逐书字典补 `roles` 一键，取值＝8901 书行原值（缺失或非列表→空数组，
  不构造默认角色），其余键与值逐字不变；
- `api-contracts.md` §④ 与 §6.1 同步 payload 表补该键并写明取值来源；
- 契约用例先红后绿：8901 返回带 `roles` 的书行时，转发体逐行含该键且原值透传。

**非目标（各给指针）**：

- **种类派生与种类闸**＝Axiom-Flow ARCH-036（`BookSyncItem.roles` → 种类列 → 受理门种类闸），本仓不复制判据；
- **习题集题目腿与跨书挂章**＝Axiom-Flow ARCH-041；目录三分支分流＝其 ARCH-037；
- 本行**零新端点、零新列、零 DDL**，不改 8902 的 `BookSyncItem` 形状（该形状由对方定义，本仓只补键）。

## 前置条件

1. **8901 已出全列**＝`QtBook.to_dict` 逐列序列化，`roles` 在列内（`QED-Tracker/src/qed_tracker/db/models.py`
   的 `QtBook.roles`）；8900 的 `_knowledge_view` 原样透出书目行，故本行不需要对方任何改动。
2. **AF 发函在册**＝Axiom-Flow `todo.md` 的 REQ-155 明写「8900 侧逐键白名单构造未带 `roles`」，本行即其承接。
3. **不宽于发函口径**＝只补 `roles` 一键；`sha256`／`page_count` 等 `BookSyncItem` 无定义的键仍不发送。

## 工作项

| # | 工作项 | 状态 |
| --- | --- | --- |
| W1 | **补键**：`backend/qed_engine/api/axiom.py` 的 `_verified_books_from_tracker()` 逐书字典加 `roles`（`b.get("roles")`，非列表归一空数组）；8901 书目行读面零改动 | 未开始 |
| W2 | **契约用例先红后绿**：`tests/test_api.py` 的同步腿用例在 8901 回包里加 `roles`，断言转发体逐行含该键、值与 8901 逐字相同、既有键集合与值不变；缺列时不出现伪造角色 | 未开始 |
| W3 | **契约随步**：`api-contracts.md` §④ 同步行与 §6.1 payload 表补 `roles`（取值来源＝8901 书行原值、缺列空数组）；`cross-project-contracts.md` §2 补一句「种类由对方按 roles 派生，本仓不解释取值」 | 未开始 |
| W4 | **演示门**：一本真书经 `POST /books/sync` 后，8902 侧入库行的种类列非空且与原书 `roles` 同向；到门暂停待人工验收（写库动作归人工发令） | 未开始 |

## 过程与证据

- 2026-11-06｜立项：读 Axiom-Flow 2026-11-06 重组后的台账（知识梳理轮 ARCH-035 聚合行＋ARCH-036 底座＋
  ARCH-037 目录探索＋ARCH-038 内容解析＋ARCH-039 详情＋ARCH-040 联调＋ARCH-041 习题集题目腿），其底座
  第一步即「`BookSyncItem` 收 `roles` 并按两值闭集派生种类」；对方在册发函行＝REQ-155（目标 QED-Engine）。
  本仓实核：`_verified_books_from_tracker()` 的字典键＝`book_id`／`domain_id`／`course_id`／
  `course_name`／`knowledge_id`／`title`／`part`／`display_title`／`authors`／`file_path`，`roles` 不在其中；
  8901 `QtBook` 已有 `roles` 列并经 `to_dict()` 全列序列化 ⇒ 缺口只在 8900 的键白名单一处。
- 2026-11-06｜同批复核（归类口径）：本行属知识点梳理段 **① 解析完毕**的段前置——没有种类就谈不上
  「教材走目录腿、习题集走题目腿」，故排在 ② 目录梳理之前，但本行不改任何六段判据。

## 验证与验收

- `D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/test_api.py -q`（先红后绿，含同步腿四例）；
- `D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract -q`＋全量＋`ruff check backend tests`；
- 演示门以真书取读数（写入 8902 归人工发令）。

## 回滚

- 回滚＝撤该键与用例断言，8902 回到「roles 缺失→种类空」的现状；零库内改动、零 DDL，无数据回滚面。

## 关闭与归档

S1~S4 逐条对照台账行关闭（ADR 0023）：W1~W3 落码与契约随步、W4 演示门到门待人工验收；归档判定 Retain。
