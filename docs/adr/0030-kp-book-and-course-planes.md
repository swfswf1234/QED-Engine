# ADR 0030：共享知识点主表分书目层与课程层（plane 列与 book_ref 复兴）

状态：Accepted
日期：2026-11-12
领域：架构与边界
决策阶段：v0.1
取代：—
被取代：—

## 背景

用户 2026-11-12 下达三点令（原文摘要）：

1. 「知识点梳理其本身每本书的目录梳理（章节/知识点部分）应该存共享表，这是为了后续课程学习部分
   可以由 8900 服务单独使用不需要 AF 项目启动，但限制是**每套书有自己唯一一个目录**」；
2. 「知识点合并梳理的根本目的是为了知识探索-领域部分能够全面的展示其中的知识点以及其中的相关
   关系，因此做一个**单独的 type 类型**，当这种类型时在知识探索中展示，这就是我们梳理的成果」；
3. 「我们梳理知识点（合并）并不是单单要做合并，而是为了**梳理这门课程的核心脉络和知识点结构**，
   你先按照我们梳理的这些目录及其总结梳理一份标准答案写上去，然后再来优化调整看本地模型怎么
   迭代上来」。

三点令指向同一张表 `qed_knowledge_point` 上的**两条互不相同的承载面**，而现表只有一条：

| 读数（2026-11-12 只读探针，`tmp/_probe_plane_now.py`） | 值 |
| --- | --- |
| 行数 | 333＝outline 71＋point 262（其中 `confirm_state='rejected'` 3 行） |
| `book_ref` 非空 | 4 行（2026-10 语义退役后只余残值，无人消费） |
| `meta` 非空 | 329 行；`meta.relations` 零条 |
| 列数 | 26（`confirm_state` 为 2026-11-02 追加，ADR 0027） |
| 索引 | `PRIMARY`、`idx_kp_course_kind_norm`、`idx_kp_parent`、`idx_kp_course_kind`、`idx_kp_domain` |

同日的合并对照探针另读到：`math_analysis` 的 68 枚在册顶层目录行被归并为 57 个名字、11 组同物
异写。即：现表**既不是任何一本教材的完整目录**（唯一性、层级与书内位置都按课程级压平），也**不是
梳理后的课程脉络**（`meta.relations` 零条，探索面画不出知识点间的关系）。两条读面——学习面按书
推进、探索面展示课程全貌——共用同一个形状，是后续每次调整都互相踩踏的根因。

`type` 不能承担这个判别位：`type` 已是 point 行的四分类（ADR 0026 D5／REQ-152），且 outline 行必须
`type IS NULL`（ADR 0028 的序列约束依赖它）；塞入第五值会同时破坏四分类语义与 outline 的空值不变量。
判别位必须是与 `type` 正交的独立列。

## 决定

| ID | 决定 | 理由 | 落点 |
| --- | --- | --- | --- |
| D1 | 主表加一列 `plane VARCHAR(16) NOT NULL DEFAULT 'course'`，闭集 `book`／`course`；声明序置于 `confirm_state` 之后，物理列序因追加式 ALTER 落 `updated_at` 之后（同追加式 ALTER 既有形态；原引 §7.8 T14 追溯表已按 ADR 0042 删除）。主表 **26 → 27 列** | 判别位是「这一行属于哪条承载面」这一单一事实，一个事实一个位（承 AF「同一事实两处存是族内红线」的反面）；复用 `type` 会与四分类及 outline 空值不变量冲突 | 总纲 §五 用途与注释节、§7.2 追加式演进、`services/learn/knowledge.py` 的 `CREATE_TABLE_SQL`／`ensure_columns()`／`_POINT_COLUMNS`（原引 §7.8 T15 追溯表已按 ADR 0042 删除） |
| D2 | **书目层（`plane='book'`）＝每本教材唯一一份目录**。行身份＝`book_ref`（书）＋`from_detail_id`（AF 侧目录行）；写入走按 `(course_id, book_ref, from_detail_id)` 的**幂等 upsert**，同书重跑零增长；`book_ref` 在书目层必填，`node_kind`／`depth`／`parent_kp_id` 直接镜像书内层级 | 「每套书唯一一个目录」是用户令的限制条件；幂等 upsert 让它可重跑自愈而不产生第二份。唯一性由写侧 upsert＋读服务断言承担：给共享表加唯一索引须先清 4 行残值并处理 NULL 语义，属数据清理任务，不在本决定内假称由索引保证 | `knowledge.py` 的书目层写入腿、`api/learn.py` 的 sync 适配、`tests/test_learn_merge.py` |
| D3 | **课程层（`plane='course'`）＝梳理出的课程核心脉络（标准答案）**：章／单元的 `summary` 与 `narrative_ref` 承载导读，知识点间的先修与关联落 `meta.relations`；`book_ref` 在课程层一律写 NULL，行身份＝课程内 `norm_key`＋层级（沿用 REQ-145 的合并口径）；探索面只画这一层 | 用户令②③：合并的成果是「课程的脉络」，不是任何一本书的影子；课程层必须能脱离书单独成立，否则换书即换课程 | 总纲 §五 注释节、REQ-162 的 `meta.merge` 七键、REQ-165 W5 |
| D4 | **读写面分工**：知识探索／搜索／星图计数默认 `plane='course'`；学习面按所选书读 `plane='book'` 且必带 `book`（缺书 422）。切换在五本书目层回填完成后**一次性原子切**，不做按请求回退或双读兜底 | 两条读面对着同一条形状是现状混乱的根因；一次性切换让「读源」只有一个答案，观察行为（REQ-144 T4 换书回书架、到界提示）一字不改 | `api/learn.py` 三个读端点的参数面、`api-contracts.md` §⑥、REQ-165 W4 |
| D5 | `book_ref` **复兴为书目层行身份**，同时**撤销**总纲 §7.8 T13「`book_ref` 语义完全退役」中**属于书目层的那一半**：课程层仍不使用 `book_ref`（写 NULL），退役表述改为「课程层退役、书目层复兴」。ADR 0026 的 D5／D6 不动，本 ADR 不转其状态（部分改判，判据同 ADR 0027 D8） | 用户令①把书身份重新变成必要事实；一次改判只推翻被覆盖的那一半，不重做整张定档表 | 总纲 §五 `book_ref` 字段行与注释节（原 §7.8 T13 勘误注记所在追溯表已按 ADR 0042 删除，勘误结论并入 §五） |
| D6 | **关系只落 `meta.relations`**，形态 `[{target, kind, note?}]`；`target` 为同课程内的 `norm_key`，`kind` 闭集 `prerequisite`／`feedback`／`parallel`／`application`；写入前校验同课程、非自指、单元级 `prerequisite` 无环。**不新增表、不新增关系列** | 表族冻结在 16 张（ADR 0026 D1）；关系是梳理成果的附注而非第二套结构，`meta` 本就是「不参与筛」的脚本槽（§五 注释节） | `knowledge.py` 的写入校验、REQ-165 W5、探索面 W6 |
| D7 | **存量零回填**：`DEFAULT 'course'` 让现网 333 行落 `course`，与「现表即课程层」的事实一致；4 行 `book_ref` 残值与 3 行 `rejected` **不改值**，在 W2 探针里点名留档。书目层由 W3 逐本新写，不靠改动课程层行「就地拆」 | 回填取值必须来自事实；把课程层行改写成某本书的目录等于凭空发明书内位置 | 总纲 §7.3 重建档位、REQ-165 W2／W3 的过程读数（原 §7.8 T15 追溯表已按 ADR 0042 删除） |
| D8 | **执行编排**：`plane` 补列走 §7.2 追加式 ALTER＋§7.5 四步窗（`qed_test` 先单表 dump 再幂等补列）；**生产 `qed` 的补列属人工红线窗**，agent 只出命令原文与核验判据；代码可先行、库不动，中间态（代码已具列、库未具列）在读面靠幂等补列自愈，不得以 SELECT 不存在列报错；新增 `idx_kp_plane (course_id, plane, book_ref, node_kind)` 普通索引，与补列同窗 | 表族冻结下唯一合法形状变更路径；「生产何时执行」与「代码何时具备」必须分开（同 ADR 0027 D7） | 总纲 §7.2／§7.5（原 §7.8 T15 追溯表已按 ADR 0042 删除）、`knowledge.py::ensure_columns()` |
| D9 | **跨项目按 §6.1 只读列通知**：`plane` 对 8901／8902 是追加式、两族均不消费，只走「改本文＋改接口契约＋跨项目登记」，**不发函**；Axiom-Flow 侧无需改码（`af_kp` 的目录行本就是书目层事实源，`plane` 是根侧承载面的判别位） | 8901／8902 不读 `qed_knowledge_point` 的列形状；发函只会制造无消费方的接口面 | 总纲 §6.1、`cross-project-contracts.md` §6 |

考虑过的替代方案与排除原因：① **扩 `type` 枚举到五值（用户令字面「做一个单独的 type 类型」）**
——排除：`type` 是 point 行四分类且 outline 行必须 NULL，第五值会让「书目目录的章行」既像分类又像
平面，ADR 0026 D5 与 ADR 0028 的序列约束同时失效；用独立列 `plane` 满足同一意图而不破坏既有语义。
② **分表（`qed_kp_book`／`qed_kp_course`）**——排除：ADR 0026 D1 冻结 16 张表，且两平面共享
`domain_id`／`course_id`／确认位／审计列，分表会把同一事实复制两份。
③ **书目层放 `dataset/` 或 `meta/` JSON**——排除：元数据默认入库（数据库总纲前言），JSON 不再
是事实源，且学习面需要 SQL 读面。
④ **书目层按 `(course_id, book_ref)` 整批 replace（先删后写）**——排除：删除会撞 ADR 0027 的
「机器不得写 rejected」与「不物理删行」，upsert 才能重跑自愈且保留判定史。
⑤ **学习面读时从 `anchors` 派生书内目录**——排除：REQ-145 原 S4 的路数，`anchors` 只证页窗位置，
证不了书内层级与唯一目录，正是本 ADR 要消灭的「一本教材的目录不在表里」。
⑥ **探索面同时画两平面、靠前端区分**——排除：用户令②要的是「梳理的成果」，两平面混画等于把
一本教材的目录冒充课程脉络；分层必须在读面定死。

## 后果

- **正面**：学习面脱离 Axiom-Flow 启动（用户令①的直接收益）；探索面第一次有「课程脉络＋关系边」
  可画（用户令②）；`book_ref` 从闲置列变回必要身份；书目层可重跑零增长、可整批回滚；课程层
  标准答案成为「本地模型怎么迭代上来」的可比对基线（用户令③）。
- **负面/代价**：① 主表 26→27 列，`tests/test_learn_knowledge.py` 的列数守护、`_POINT_COLUMNS`、
  `tests/contract/test_architecture_documents.py` 的逐列／DDL 逐字对齐必须同批改数值，分批改即红；
  ② 生产库补列落在人工红线窗，「代码已具备、库未具列」的中间态跨窗存在；③ 学习面切读是原子动作，
  五本书目层齐备前新读腿不可上线，期间学习面只能读现表（课程层）或保持旧行为；④ 333 行存量在
  课程层，其中 4 行 `book_ref` 残值与 3 行 `rejected` 需在 W2 点名，不得顺手清理；
  ⑤ 与 REQ-145 的 R3／S4 触碰同一批判据，已由用户令改判并落 REQ-165 承载，两壳不可并行改同一段
  DDL 文本。
- **中性**：8901／8902 零改码；`plane` 对既有两个消费方是透明追加列；本书目层与课程层的行数
  规模（五本目录 vs 12 单元 102 点）不改变任何既有索引的可用性。

## 关联

- 被改判的正文（本 ADR 生效后须同批随步）：[数据库设计总纲](../architecture/database-design.md)
  §三 总览行／§4.2 主线行／§五 `qed_knowledge_point` 用途·注释节／§6.1 只读列通知／§7.2 追加式演进（原 §7.8 T13 勘误·T15 新行追溯表已按 ADR 0042 删除）、
  [api-contracts.md](../architecture/api-contracts.md) §⑥、
  [cross-project-contracts.md](../design/cross-project-contracts.md) §6、
  [knowledge-point-exploration-ui.md](../design/frontend/knowledge-point-exploration-ui.md) §9~§11、
  [learning-course-ui.md](../design/frontend/learning-course-ui.md) §5.1／§10；
- 前序决策：[ADR 0025](0025-database-design-master-doc-and-ddl-ownership.md)（总纲承载建表语句、
  逐字对齐）、[ADR 0026](0026-v1-root-table-family-freeze.md)（16 张表冻结、D5 四分类／D6 负面清单，
  D5／D6 本 ADR 不动）、[ADR 0027](0027-kp-human-confirm-column.md)（`confirm_state` 与「机器不写
  rejected」，本 ADR 的 upsert 口径受其约束）、[ADR 0028](../history/adr/v1.1/0028-exercise-out-of-kp-sequence.md)
  （习题不入序列，习题行不进任何平面）；
- 用户令与取证：2026-11-12 三点令（见「背景」）、`tmp/_probe_plane_now.py` 只读读数、
  `tmp/course_standard_answer.json`（12 单元／102 点／21 条关系的校验草稿）；
- 执行承载：[REQ-165 壳](../history/plans/2026-11/2026-11-12-kp-two-plane-book-course-catalog.md)；
  改判记录：[REQ-145 壳](../history/plans/2026-11/2026-11-01-kp-course-level-merge-and-explore-source.md)「改判」节、
  [REQ-162 壳](../history/plans/2026-11/2026-11-10-kp-course-merge-standard-and-llm-curation.md)；
- 治理判据正文：[文档治理规范](../standards/doc-governance.md)、[ADR 治理规范](../standards/adr-governance.md)；
- 守护：`tests/contract/test_architecture_documents.py`（逐列与 DDL 逐字对齐）、
  `tests/test_learn_knowledge.py`（列数、读写面）、`tests/test_learn_merge.py`（合并与幂等）。
