# 8900 书目同步补 roles 键・AF 种类分流的前置（sync-books-roles-key）
<!-- HIST-SUMMARY
任务ID：REQ-157
主题：8900 书目同步补 roles 键・AF 种类分流的前置
结论：Achieved
关闭日期：2026-11-14
承接文档：api-contracts.md
-->


状态：Completed
任务类型：B
最后更新：2026-11-14
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端与下游只经 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项演示门）
关联设计：[api-contracts.md](../../../architecture/api-contracts.md) §④ `POST /books/sync` 与 §6.1 同步 payload 表、
[cross-project-contracts.md](../../../design/cross-project-contracts.md) §2 书目同步口径、
Axiom-Flow [todo.md](../../../../Axiom-Flow/docs/trackers/todo.md)（其 REQ-155 是发函行，其在册承接面＝ARCH-036 底座）、
[REQ-151 壳](2026-11-03-kp-curation-module-master-task.md)（本行是知识点梳理段 ① 段的前置支撑）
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
| W1 | **补键**：`backend/qed_engine/api/axiom.py` 的 `_verified_books_from_tracker()` 逐书字典加 `roles`（`b.get("roles")`，非列表归一空数组）；8901 书目行读面零改动 | 已落地（2026-11-14 复核在码）：`api/axiom.py:154-155` 带 ADR 0019 注记，`[str(role) for role in (b.get("roles") or [])]` ⇒ 缺列即空数组、不构造默认角色 |
| W2 | **契约用例先红后绿**：`tests/test_api.py` 的同步腿用例在 8901 回包里加 `roles`，断言转发体逐行含该键、值与 8901 逐字相同、既有键集合与值不变；缺列时不出现伪造角色 | 已完成（2026-11-14 补齐）：`tests/test_api.py:1898-1899` 断言原值透传、`:1895-1897` 断言既有键集合不变，503 两例在位（`:1912`／`:1928`）；`:1958` 真实形状用例补「缺列→空数组」显式断言（`:1984`），变异验证＝源码改 `or ["author"]` → 1 failed、还原后复跑 4 passed |
| W3 | **契约随步**：`api-contracts.md` §④ 同步行与 §6.1 payload 表补 `roles`（取值来源＝8901 书行原值、缺列空数组）；`cross-project-contracts.md` §2 补一句「种类由对方按 roles 派生，本仓不解释取值」 | 已完成（2026-11-14 补齐）：`api-contracts.md:766` 已写明「`roles` 原样透传供 8902 派生 `doc_kind`」、§6.1 示例（`:410`）含该键；`cross-project-contracts.md` §2 已补书目种类派生判据一条（种类归 AF ARCH-036，8900 原值透传、缺列空数组、不解释取值） |
| W4 | **演示门**：一本真书经 `POST /books/sync` 后，8902 侧入库行的种类列非空且与原书 `roles` 同向；到门暂停待人工验收（写库动作归人工发令） | 待人工验收：真机读数已在 REQ-160 壳（`2026-11-07-af-partial-version-read-face-request.md`）2026-11-07 条＝修复并重启 8900 后同步得 b05/b12/b13=`textbook`、b07/b11=`exercise`，8903 梳理屏列出五本、b13 可选；本壳未另跑写腿 |

## 过程与证据

- 2026-11-06｜立项：读 Axiom-Flow 2026-11-06 重组后的台账（知识梳理轮 ARCH-035 聚合行＋ARCH-036 底座＋
  ARCH-037 目录探索＋ARCH-038 内容解析＋ARCH-039 详情＋ARCH-040 联调＋ARCH-041 习题集题目腿），其底座
  第一步即「`BookSyncItem` 收 `roles` 并按两值闭集派生种类」；对方在册发函行＝REQ-155（目标 QED-Engine）。
  本仓实核：`_verified_books_from_tracker()` 的字典键＝`book_id`／`domain_id`／`course_id`／
  `course_name`／`knowledge_id`／`title`／`part`／`display_title`／`authors`／`file_path`，`roles` 不在其中；
  8901 `QtBook` 已有 `roles` 列并经 `to_dict()` 全列序列化 ⇒ 缺口只在 8900 的键白名单一处。
- 2026-11-06｜同批复核（归类口径）：本行属知识点梳理段 **① 解析完毕**的段前置——没有种类就谈不上
  「教材走目录腿、习题集走题目腿」，故排在 ② 目录梳理之前，但本行不改任何六段判据。
- 2026-11-14｜收尾盘点回填（用户令「前轮遗留应收尾尽收尾」；本轮零代码、零 DDL、零 git）：本壳四项工作项
  原写「未开始」，与四面既存证据正面矛盾——代码 `api/axiom.py:154-155`、用例 `tests/test_api.py:1898-1899`、
  契约 `api-contracts.md:766` 与 §6.1 示例、真机（REQ-160 壳 2026-11-07 条：BUGFIX-049 修复后五本种类派生成功、
  梳理屏列书）。按证据回填状态列，**不改 S1~S4 判据、不改归属**。回填后如实留两处未覆盖面：
  ① W2 的「缺列→空数组」只有代码行为、无显式断言（`:1958` 用例的书行不带 `roles` 却未断言该键）；
  ② W3 的 `cross-project-contracts.md` §2 一句未落（该文件 §2 全文无 `roles`／`doc_kind`／种类 命中）。
  两处均属本壳既定工作项范围内的尾巴、不是新判据，**是否本轮补齐交用户裁**（补断言属码面、补设计句属
  `design/` 小修通道）。W4 演示门按 ADR 0024 到门暂停，待人工验收。门禁读数见 ARCH-035 壳 2026-11-14 W35 条。

- 2026-11-14｜**收口（Achieved）**（用户令「知识点梳理段到练习与探索段细则范围内的任务大部分可以收尾，判断其重要性，不重要的舍弃」）：S1~S4 全达成＝S1 `api/axiom.py:154-155` 逐书字典补 `roles` 原值透传（`[str(role) for role in (b.get("roles") or [])]`），缺列或非列表归一空数组、不构造默认角色，8901 不可达仍 503；S2 同步腿四例 4 passed，补上此前无显式断言的「缺列→空数组」用例后做变异验证（源码改 `or ["author"]` → 1 failed at `tests/test_api.py:1984`，还原后复跑 4 passed）；S3 `api-contracts.md` §④ 与 §6.1 同步 payload 示例在位，并补 `cross-project-contracts.md` §2「种类由 Axiom-Flow 按 roles 派生，8900 只透传不解释取值」；S4 零 DDL 零新端点，门禁读数见本批收口记录。W4 演示门以 REQ-160 壳 2026-11-07 真机读数为准＝b05／b12／b13 派生 textbook、b07／b11 派生 exercise，梳理屏列五本。零残留。

## 验证与验收

- `D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/test_api.py -q`（先红后绿，含同步腿四例）；
- `D:/software/anaconda3/envs/QED_env/python.exe -m pytest tests/contract -q`＋全量＋`ruff check backend tests`；
- 演示门以真书取读数（写入 8902 归人工发令）。

## 回滚

- 回滚＝撤该键与用例断言，8902 回到「roles 缺失→种类空」的现状；零库内改动、零 DDL，无数据回滚面。

## 关闭与归档

S1~S4 逐条对照台账行关闭（ADR 0023）：W1~W3 落码与契约随步、W4 演示门到门待人工验收；归档判定 Retain。

- 2026-11-14｜关闭结果 **Achieved**；本壳按归档判定物理移入 `docs/history/plans/2026-11/`（内外链接按新深度重算）。
