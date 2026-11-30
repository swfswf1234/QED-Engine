# （请求：Axiom-Flow）课程级章总结与导读生成腿（af-merge-chapter-text-generation-request）
<!-- HIST-SUMMARY
任务ID：REQ-163
主题：（请求：Axiom-Flow）课程级章总结与导读生成腿（af-merge-chapter-text-generation-request）
结论：Not Applicable
关闭日期：2026-11-14
承接文档：cross-project-contracts.md
-->


状态：Completed
任务类型：A
最后更新：2026-11-14
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0014](../../../adr/0014-parsing-ownership-and-model-boundary.md)（解析与模型边界）、
[ADR 0025](../../../adr/0025-database-design-master-doc-and-ddl-ownership.md)（`af_kp` 归对方，根侧只经 HTTP 读）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（D5 长文不落库）
关联设计：[cross-project-contracts.md](../../../design/cross-project-contracts.md) §6（8902 能力面；
本腿的目标形态在此登记）、[api-contracts.md](../../../architecture/api-contracts.md) §⑥（根侧调用面）、
[llm-gateway.md](../../../design/llm-gateway.md)（文字槽位与归因三键）
关联 Tracker：docs/trackers/todo.md（REQ-163 任务行登记在普通任务轮·知识点梳理段 ⑤ 落共享表；
根侧消费归属＝[REQ-162](2026-11-10-kp-course-merge-standard-and-llm-curation.md) W5）
归档判定：Retain（AF 端点的请求／响应形状、检索与校验口径、以及两侧联调读数，是后续跨课程复用
课程级生成腿的不可替代输入）

## 目标与成功标准

**目标**＝请 Axiom-Flow 新增一条**无状态**的课程级章总结与导读生成腿：
`POST /api/v1/kp/merge/chapter-text`，入参是合并后的多本证据（章名、标准本章总结／导读、其余教材
同章总结、成员点总结），出参是 `{summary, narrative, check}`。根侧（8900）在 REQ-162 W5 组装证据、
调该端点、把 `summary` 与导读长文落共享表与数据根；**8900 不另写一份章总结提示词**。

成功标准条目化判据的正本在台账行（ADR 0023，REQ-163 行 S1~S4），本壳只承接能力需求、执行拆解
与回执；AF 的实施事实源是 AF 侧台账行与计划（承接落点见「工作项」W2）。

## 范围与非目标

**范围内**（能力需求，实施形态由 Axiom-Flow 自定）：

- **R1 新端点**：`POST /api/v1/kp/merge/chapter-text`，无状态、只读 `af_kp`（不写行、不改批次、
  不落库），请求带证据包，响应带正文与校验注记；路径或字段若需调整，以 AF 的实现为准并在回执中
  写明最终形状。
- **R2 复用既有生成口径**：提示词、章级检索（中文维基优先→英文维基→数学专业源，≤8 条、限长去重、
  fail-open）、确定性校验与同模型一次重试，全部复用本仓 [`PLAN-033`](../../../../Axiom-Flow/docs/history/plans/2026-11/2026-11-09-chapter-summary-retrieval.md)
  已落地的 `C-1`／`C-2`／`C-4`／`C-5`／`C-6`；只把章腿材料来源从「本书工作区」换成「调用方证据包」。
- **R3 错误面**：证据不合法 → 422 并点名缺哪块；文字槽位不可用 → 503（与既有梳理腿同语义）；
  重试后仍不过校验 → **照写**并在 `check` 里带 `{passed:false, issues, model}`，不阻断。
- **R4 归因**：每次调用在 `qed_llm_calls` 留一行，`step` 归因到本腿、槽位由 8900 当前生效配置决定，
  请求体不点名模型。

**非目标**：

- **共享表写面**＝REQ-162（根侧组装证据与落库、`confirmed` 保护、内容哈希幂等）；
- **章总结／导读的既有按书生成**＝PLAN-033 与 REQ-143，本请求不改其阶段、批次与端点；
- **检索源扩展、点级检索**＝不做；点腿不增加任何外部请求（PLAN-033 已裁）；
- **多语言与多课程模板**＝不做，口径仍是中文数学教材；
- **AF 侧代码由本会话编写**＝不；根仓库在子项目工作区只读＋写文档，实施与提交归 AF 自己的会话。

## 前置条件

1. PLAN-033 的 W2~W6 已落地（两段提示词、章级检索包、模型名只读探测、校验与重试链）——本请求
   只加「材料来源」这一层，不重写提示词。
2. 8900 文字网关可达且当前槽位可用；AF 出站唯一通道不变。
3. 根侧消费能力随 REQ-162 W5 就绪（证据组装、落库、幂等）；本请求可先于其实现，不互为阻塞。
4. 零 DDL、零新表；端点不持久化任何请求或结果。
5. AF 侧新增文档须同步其文档白名单（历史坑，见 AF `AGENTS.md`）。

## 能力需求清单

| # | 能力 | 需求描述 | 消费侧验收判据 |
| --- | --- | --- | --- |
| R1 | 证据驱动的章正文生成 | 入参：`course_id`、`chapter{name, summary?, narrative?}`、`sources[]{book_id, title, chapter_name, summary?, points[]{name, summary?}}`；出参：`summary`（课程级一段话）、`narrative`（三段导读长文）、`check{passed, issues[], model}`；不读调用方未给的证据、不写库 | 同一证据两次调用形状一致；响应可被 8900 原样解析；`af_kp` 行数与批次账本零变化 |
| R2 | 复用检索与校验口径 | 章级检索与确定性校验按 PLAN-033 的 C-4／C-6；检索失败或无条目 → 空资料继续生成；禁全书结构、页数、后续章节承接句、无出处定理名 | 断网替身下仍出正文；注入禁句样本时 `check.passed=false` 且 `issues` 点名 |
| R3 | 失败语义 | 422＝证据缺块（点名）；503＝文字槽位不可用；校验两次不过 → 200 照写＋`check.passed=false` | 三形态各有用例；响应不含密钥、不泄露提示词原文 |
| R4 | 归因 | 每笔调用一行 `qed_llm_calls`，`step` 可指认本腿；模型由 8900 槽位决定 | 账本可查到对应行，根侧回执能对上 |

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 请求稿成文（本文件）：能力需求 R1~R4 与两侧分工 | 完成 2026-11-10 |
| W2 | AF 承接：在其 `docs/plans/` 建计划（`2026-11-10-merge-chapter-text-generation.md`）与台账行，实现端点并跑自身门禁 | 待 AF 会话 |
| W3 | 根侧消费接线与契约登记：`cross-project-contracts.md` §6 与 `api-contracts.md` §⑥ 随 REQ-162 W5 落笔 | 待 REQ-162 W5 |
| W4 | 联调读数：b18 标准本＋b05 来源本走通一章生成，回执含 `check`、账本行与耗时 | 待 W2＋W3 |
| W5 | 回执入壳并随 REQ-162 收口 | 待 W4 |

## 过程与证据

- 2026-11-10｜用户 2026-11-10 裁定 **R5＝乙**：合并后的课程级章总结与导读由 Axiom-Flow 生成，
  根侧只组装证据与落库。据此立本请求行（REQ-163），根侧消费归属
  [REQ-162](2026-11-10-kp-course-merge-standard-and-llm-curation.md) W5。
- 2026-11-10｜复用性复核：AF [`PLAN-033`](../../../../Axiom-Flow/docs/history/plans/2026-11/2026-11-09-chapter-summary-retrieval.md)
  已把 C-1／C-2 提示词、章级检索、确定性校验与同模型重试落地，且 b05 第 3 章质量窗口已跑通；
  本请求因此只新增「证据包入口」与「无状态返回」，不新写提示词、不改 `af_kp`。
- 2026-11-10｜分工口径：AF 侧实施与提交归其自身会话（根仓库在子项目工作区只读＋写文档）；
  根侧随 REQ-162 W5 接线，替身桩先守护形状，真机读数在 W4 回填。

- 2026-11-14｜**收口（Not Applicable）**：S1~S4 全未开始（对方未承接，AF 端点 `POST /api/v1/kp/merge/chapter-text` 不存在）。评估＝课程级章总结与导读已由 REQ-143 生成腿＋REQ-162 合并后按多本证据重写承担，独立端点属复用优化而非链路缺口，按「不重要舍弃任务收尾」关闭。代价＝章级正文仍由根侧组装证据后经现有生成腿产出；对方若后置实现，另立行。

## 验证与验收

- **AF 侧**：端点单测（三形态、检索 fail-open、校验禁句）＋门禁（以 AF 自身指南为准）；替身下零出站。
- **根侧**：REQ-162 以一个替身桩守护请求／响应形状与超时降级；真机在 W4 读数中核对
  `summary` 长度 ≤1000、导读落点与 `narrative_ref`。
- **联调**：一次真机往返的请求体、响应体、`check` 与账本行截图或 JSON 读数入壳。
- **文档**：两侧契约段落与 AF `api.md` 三方逐名互等；根侧 `tests/contract` 全绿。

## 回滚

- 端点新增，回滚＝AF 侧删除路由与实现（单提交）；根侧回退到 REQ-162 W1 的「标准本在册值作初值」
  路径，不触碰已落库的 `summary`／`narrative_ref`。
- 零 DDL、零迁移；账本行只增不改，不需要清理。

## 关闭与归档

- 台账行 S1~S4 逐条有回执与读数后关闭；AF 侧以其自身台账为实施事实源。
- 根侧回执写本壳「过程与证据」；关闭结果与门禁输出写 `completed.md`；归档判定 Retain。

- 2026-11-14｜关闭结果 **Not Applicable**；本壳按归档判定物理移入 `docs/history/plans/2026-11/`（内外链接按新深度重算）。
