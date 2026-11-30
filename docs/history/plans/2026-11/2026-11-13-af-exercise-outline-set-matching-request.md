# （请求：Axiom-Flow）习题集目录套级匹配与一层章（af-exercise-outline-set-matching-request）
<!-- HIST-SUMMARY
任务ID：REQ-170
主题：（请求：Axiom-Flow）习题集目录套级匹配与一层章（af-exercise-outline-set-matching-request）
结论：Achieved
关闭日期：2026-11-22
承接文档：cross-project-contracts.md
-->


状态：Completed
关闭结果：Achieved（2026-11-22 用户令「REQ-170 和 REQ-178 这两个任务应该是做完了，确认一下然后收尾」：
S1~S4 逐条达成——S1 承接面 PLAN-036 与台账行在册、S2 联调面 b07 旧 61 行删除＋新批一层章现网在册、
S3 回执面 AF 门禁读数入壳＋四本教材目录现网复核未变、S4 根侧复核读时投影恒等＋习题面真机在册；
S2 的「b15/b16 逐章分派」腿经用户 2026-11-22 链路裁决收敛为整本匹配而作废，且 b15/b16 至今未解析、
无执行对象）
任务类型：A
最后更新：2026-11-22
关联 ADR：[ADR 0014](../../../adr/0014-parsing-ownership-and-model-boundary.md)（解析与模型边界）、
[ADR 0025](../../../adr/0025-database-design-master-doc-and-ddl-ownership.md)（`af_kp` 归对方，根侧只经 HTTP 读）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列）
关联设计：[cross-project-contracts.md](../../../design/cross-project-contracts.md) §6（8902 能力面）、
[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（梳理屏习题面形态正本）、
Axiom-Flow `docs/design/knowledge-analysis.md` 的 `KA-6`（两层封顶）／`KA-44`／`KA-51`（exercise
必须带目标教材）／`KA-53`（来源书清单）／`KA-68`（无内容子行降 other）
关联 Tracker：docs/trackers/todo.md（REQ-170 登记在练习与探索段细则；根侧实施行＝REQ-169）
归档判定：Retain（套级候选口径、章级分派的载荷形状与一层章的 KA-68 豁免，是后续题行归属与
「读面兜底何时可撤」的不可替代输入）

**执行分工**：需求方＝QED-Engine 根仓库；目标项目＝Axiom-Flow；接口面＝`POST /api/v1/kp-jobs`
受理与匹配腿、`GET /api/v1/books/{id}/kp` 的 `exercise` 读面、数据根来源书清单
（`parsed/<course>/<book>/kp/` 的 meta JSON）；评审方＝用户；执行方＝Axiom-Flow；验收标准＝本文件
「验证与验收」节与台账行 REQ-170 的 S 条目。

## 目标与成功标准

**目标**＝请 Axiom-Flow 把习题集的**目录部分**改成与教材明确分形的形态：匹配候选落在「套」内
（一套可含多本教材、多本习题集）、AI 按章分派到套内不同教材、目录只留一层章不含知识点，
并解开一层章带来的 KA-68 死锁、给整本替换一条不连带题行的作废面。

成功标准条目化判据的正本在台账行（ADR 0023，REQ-170 行 S1~S4），本壳只承接能力需求、执行拆解
与回执；AF 的实施事实源是 AF 侧台账行与计划（承接落点见「工作项」W2）。

## 范围与非目标

**范围内**（能力需求，实施形态由 Axiom-Flow 自定）：

- **R1 套级候选面**：`_exercise_match_candidates` 的候选判据由 `course_id` 收窄到
  **同 `knowledge_id`**（`af_books.knowledge_id` 已在库且 17 本全填，零 DDL、零同步改造）；
  仍保留 `doc_kind=textbook` 闸；教材门由**整本绿放宽到浅绿及以上**（2026-11-14 用户裁，
  落点见追加请求 A）。`knowledge_id` 为空时退回现行 `course_id`
  口径并在回执中写明（不得静默扩面）。
- **R2 章级分派到套内多本教材**：匹配 prompt 与输出形状由「选一本」改为「**逐章选一本**」——
  每个章对应带自己的目标 `book_id`，同一本习题集的不同章可落到套内不同教材
  （b15/b16 面对 Vol.1/2/3 三本的实际情形）；请求 schema、`exercise` 读面与数据根来源书清单
  三处同步由单值改章级映射，**一次写全**（现行清单是整文件覆写，分批写会抹掉前批）。
- **R3 习题集目录一层章**：`doc_kind=exercise` 的书目录只成**一层章行**，不再产 `§N` 节行与
  知识点行；教材侧两层口径（`KA-6`／`KA-62`／PLAN-035 R1 的 `§N` 归节）**逐字不动**，
  分流判据是 `doc_kind` 而不是书名或猜测。
- **R4 习题书豁免 KA-68**：`node_types_of` 的第二趟降级对 `doc_kind=exercise` 的书跳过——
  一层章直接认 `chapter`，不看有无内容子行。解死锁：一层章＋题行未落时全部章被判 `other`
  → `book_stage_reading` 统计域零行 → exercise 阶段受理门永远拒绝。
- **R5 整本替换的作废面收窄**：outline 重跑批的 KA-36 作废面按 `node_kind` 收窄到目录行，
  使「重新匹配并整本替换目录」不连带作废已梳理的题行（`node_kind='point'`）。

**非目标**：

- **不做题行与练习面**：题包、`qe_question` 同步、`#/practice` 消费归 REQ-168，不在本请求；
- **不做点级映射**：归属粒度仍是章节级，点级归 v1.1；
- **不改教材两层口径**：R3／R4 只按 `doc_kind` 分流，教材侧零改动；
- **b07 清理口径已改判（2026-11-14 用户令「b07 旧 61 行全删」）**：原「KA-36 作废（`rejected`
  留痕）、不开 admin `/purge`」改为**物理删除**；但 AF 现无只删 `af_kp` 行的 HTTP 通路
  （取证见「过程与证据」同日「真删通路阻塞」条），故本请求**新增追加请求 D＝行级/按批删除通路**，
  在对方落地前不执行任何删除，也不开整本 `/purge`（会连带毁掉 439 页解析产物）；
- **不加列、不改列形**：套标识复用 `af_books.knowledge_id`，零 ALTER、零新表；
- **不要求根侧撤兜底**：8900 的读时投影（REQ-164）在 AF 修好后自动成为恒等，本请求不据此
  要求根侧保留或撤掉它；
- **AF 侧代码由本会话编写＝不**：根仓库在子项目工作区只读＋写文档，实施与提交归 AF 自己的会话。

## 前置条件

1. 四项用户裁决已落（2026-11-13，见「过程与证据」）；
2. `af_books.knowledge_id` 已由 `POST /books/sync` 填齐（现网 17 本全有值，只读核过）；
3. **与 PLAN-035 协调**：该壳 R1 要把模型整理行过 `normalize_entry_levels`（`§N` 归节、
   纯编号细目折入），那是**教材**口径；本请求 R3 要习题集**只留一层章**。两者必须在同一处
   后置里按 `doc_kind` 分流，不得各写一次让习题集先归节再撤节；
4. b07 重跑 outline 批属 LLM 机时，须用户逐段发令；AF 落地前不得重跑（否则新批仍是两层）；
5. AF 侧新增文档须同步其文档白名单（历史坑，见 AF `AGENTS.md`）。

## 能力需求清单

| # | 能力 | 需求描述（含只读取证的代码行号） | 消费侧验收判据 |
| --- | --- | --- | --- |
| R1 | 套级候选面 | `orchestrator/knowledge.py:3590-3597` 现按 `if not book.course_id: return []` ＋ `other.course_id != book.course_id` 粗筛；改为同 `knowledge_id`（`db/models.py:95` 该列已在库）。`knowledge_id` 空则退回旧口径并回执写明 | b07 的候选集只含 b05（`kt-mathanalysis-3`）；b15/b16 的候选集只含 b12/b13/b14（`kt-mathanalysis-4`）；b18 所在套无其它教材时候选为空且匹配 `state=skipped`，不报错 |
| R2 | 章级分派 | `engines/kp_gateway.py:585-598` prompt 明写「最可能配套哪**一本**候选教材」、输出 `{"book_id":…,"chapters":[{"source","target"}]}`（章对无 `book_id`）；`schemas.py:684-689` 请求单值 target、`:891-904` 读面单值；`orchestrator/knowledge.py:3534-3539` 清单 payload 单键 `target_book_id` 且 `atomic_write_text` 整文件覆写。四处同步改章级映射 | b15 重跑后不同章的 `target_book_id` 可分别落 b12/b13/b14；读面逐章带目标；清单一次写全，第二次习题腿重写不抹掉章级映射 |
| R3 | 一层章 | `orchestrator/knowledge.py:133` `OUTLINE_MAX_DEPTH=2`、`:881-888` 成行 `parent_id = None if depth==1 else chapter_id`；习题集须只成 depth=1 章行。分流判据＝`doc_kind`，与 PLAN-035 R1 的教材后置同处分流 | b07 重跑后目录行全部 `depth=1`、`node_type=chapter`、零 `§N` 行、零 `point` 行；b05/b12/b13/b18 目录行集合与身份位逐行不变 |
| R4 | 豁免 KA-68 | `normalize/toc.py:1073-1075` 把无内容子行的章降 `other`；`orchestrator/knowledge.py:295-297` 统计域只认 chapter/point、`:397-406` exercise 受理门要求在册目录行非零。习题书跳过第二趟 | b07 一层章且题行 0 时 `stage.rows>0`、`node_type` 全 `chapter`，exercise 阶段受理门放行；教材侧 KA-68 用例不改即绿 |
| R5 | 作废面收窄 | `db/repositories.py:1905-1924` KA-36 四元合取＋页区间，`node_kind=None` 时目录行与题行都在面里；outline 重跑须只作废目录行 | 已有题行的习题集重跑 outline 后题行 `gen_status` 与 `rev` 零变化；目录旧行按判据翻 `rejected` |

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 请求稿成文（本文件）：R1~R5 与两侧分工、套级成员与 b07 错误数据的只读读数、代码行号证据 | 完成 2026-11-13 |
| W2 | AF 承接：在其 `docs/plans/` 建计划（`2026-11-13-exercise-outline-set-matching.md`，PLAN-036）与台账行，实施 R1~R5 并跑自身门禁 | 计划与台账行已建；实施待用户评审后由 AF 会话执行 |
| W3 | 用户发令后重跑 b07 全书 outline 批：旧 61 行物理删除（2026-11-14 改判，DB 直删已获授权）、新目录一层章、归属按范围一致性判定（b07 与 b05 范围不一致 ⇒ 按本书 8 章独立收录，不判红） | 已完成（删除半面 2026-11-16 执行并复核；现网 b07＝8 章 depth=1＋895 题行、零知识点行；范围不一致按本书章收录的语义由 KA-71 独立型承载） |
| W4 | 回归 b05/b12/b13/b18 教材目录与 b15/b16 章级分派并回执：行数、身份位、既有批次账本零变化 | 已完成（四本教材现网复核 b05=114/b12=278/b13=59/b18=140 节点、两层形态完好；**b15/b16 章级分派腿经用户 2026-11-22 链路裁决作废**——匹配收敛为整本匹配，且两书至今未解析、无执行对象） |
| W5 | 根侧复核：8900 读时投影在新形状下成为恒等；8903 习题面左栏一层章、右栏逐章目标、刷新处进行时 | 已完成（读面恒等＝b07 读面 8 章＋895 题原样透传；左栏一层章与刷新处进行时真机在册；「逐章目标」经用户裁决不另设，见 W4） |

## 过程与证据

- 2026-11-13｜用户令（原文要点）：未梳理目录时可一键梳理目录，优先匹配**已生成的套**的教材
  （一套不是一本，一套可有多本教材，一套习题集可有多本习题集）；首先 AI 匹配，匹配完成后最右侧
  可重新自动匹配生成然后替换（刷新处应有正在进行时）；完成后习题集目录**只有章节、一层、
  不再包含知识点**（与教材区分）；已生成的是错误数据，清理掉再优化；先完成目录部分，确认完成后
  再继续下一步。根侧实施行＝REQ-169，本请求行＝REQ-170。
- 2026-11-13｜用户四裁（AskUserQuestion，均取推荐项）：①套级候选口径＝**复用已在库的
  `af_books.knowledge_id`**（零 DDL，不扩 `books/sync`、不加列）；②匹配粒度＝**章级分派到套内
  不同教材**（每章选一本，非书级单目标）；③b07 清理＝**KA-36 作废**（`rejected` 留痕，不真删）；
  ④一层章死锁＝**习题书豁免 KA-68**（教材侧逐字不动）。
- 2026-11-13｜套级成员取证（只读 `GET 8902 /api/v1/books`，17 本全填 `knowledge_id`）：
  `kt-mathanalysis-3`＝教材 b05＋习题集 b07/b11/b17；`kt-mathanalysis-4`＝教材 **b12/b13/b14
  三本**（微积分学教程 Vol.1/2/3）＋习题集 b15/b16；`kt-mathanalysis-2`＝b18；
  `kt-mathanalysis-1`＝b01。现行候选面按 `course_id` 粗筛 → b07 匹配时 b01/b05/b12/b13/b14/b18
  **六本混选**，b15/b16 本该只看 Vol.1/2/3。套级正本 `qt_knowledge` 的三引用数组在 QED-Tracker
  （`db/models.py:146-184`），AF 无 8901 客户端不可达；但 `knowledge_id` 已够判成员，**零 DDL**。
- 2026-11-13｜b07 错误数据取证（只读 `GET 8902 /api/v1/books/mathanalysis-b07/kp`，61 行）：
  `model_ref='llm:toc'`、`gen_batch=afkp-d94471b5ba6c`、`job_id=31c52a287f44`、`node_kind` 全
  `outline`、`gen_status` 全 `candidate`、`confirmed` 全 **0**；depth=1 仅 **6** 行、depth=2 有
  **55** 行「§ N. …」；读面派生 `node_type`＝**point 55／chapter 5／other 1**、
  `toc_role`＝reference 1／knowledge 60。父挂错乱：**「前言」（`afkp-728c1aa9a547`）下挂 5 枚
  第三章的节**（§2 有理函数的积分法 … §6 求函数积分的各种例子），第一/二/三章章行未生成；
  章号跳号只有第四~八章。「前言」显示段 `page_start=6, page_end=158` 吞 152 页。锚点页跨
  **6~434**（正文页而非目录页）→ 目录腿把正文节标题当成了目录行。题行 0、题包 0、
  `exercise.kind=standalone`、`target_book_id=null`、`stage.done=false`。其余习题集无错数据：
  b11 目录 0 行，b15/b16/b17 `pages_done=0`，**清理范围就是 b07 一本**。
- 2026-11-13｜清理路径定谳（只读代码核对，零 LLM 腿不存在）：`accept_kp_job` 不传页区间时默认
  全书 `start=1, end=page_count`（`orchestrator/knowledge.py:392-393`）；KA-36 作废面＝同书 ∧
  非本批 ∧ `candidate` ∧ `confirmed=0` ∧ 任一锚点页入区间（`db/repositories.py:1905-1924`）。
  b07 的 61 行锚点 6~434 全落在 1..page_count 内且 `confirmed=0` → **重跑一次全书 outline 批
  即把 61 行全部作废**，无需单独作废腿、无需真删。另核：`reject_draft_nodes`
  （`db/repositories.py:1939`）只在 `finalize_batch` 内部被调（`knowledge.py:5774`，KA-13 让位），
  **无 API 端点暴露**；`PUT /books/{id}/kp/outline`（KA-8，`api/main.py:1503-1547`）经
  `replace_outline` 只写 `parent_id`/`order_hint` 两列，不能删行也不能改 depth/name，
  故它不是清理通路。结论＝清理与「一键梳理目录」是同一个动作，但须等 R3/R4 落地后再跑。
- 2026-11-13｜一层章死锁取证：`normalize/toc.py:1073-1075`（KA-68）把「其下无知识点/题行子行」
  的章降判 `other`；`book_stage_reading` 统计域只认 chapter/point（`knowledge.py:295-297`），
  exercise 阶段受理门要求本书在册目录行非零（`knowledge.py:397-406`）。习题集只留一层章且题行
  未落时全部章被判 `other` → 本书 0 行 → **永远无法进 exercise 阶段**（先有鸡还是先有蛋）。
  按裁决④由 R4 对 `doc_kind=exercise` 豁免第二趟降级解此死锁。
- 2026-11-13｜与在途 PLAN-035 的边界核对：该壳（根侧 REQ-164）R1 要求模型整理行过
  `normalize_entry_levels`（`normalize/toc.py:207`）使 `§N` 归节、纯编号细目按 `KA-62` 折入，
  R3 要求既有行就地改判腿。本请求 R3 的一层章与之**方向相反但对象不同**（教材归节 vs 习题集
  只留章），故必须同处按 `doc_kind` 分流；本请求不复制也不改写 PLAN-035 的 S 判据
  （ADR 0022 决定 4 成功标准冻结）。另：PLAN-035 R3 的改判腿若先落地，可作为 b07 清理的
  **零 LLM 备选通路**（把 55 枚节行置 `rejected`），但用户已裁 KA-36 作废，本请求以重跑批为准。
- 2026-11-13｜发函三件已产出（跨项目协作规范「接口/契约级」＝对方计划文档＋对方 todo 请求＋
  根仓库登记）：①本请求壳＋根 todo REQ-170 行；②AF 侧承接计划
  `Axiom-Flow/docs/plans/2026-11-13-exercise-outline-set-matching.md`（PLAN-036，S1~S5＋W1~W8，
  含「接口契约（拟）」与受理门 `knowledge.py:450-456` 的取舍留白）；③AF todo 镜像行
  （`**请求接收（QED-Engine 根仓库 REQ-170）**` 标记写在「任务」列句首，承载列恰好一枚链接）。
  AF 侧只写文档、零代码改动、零 git 操作。根侧实施行＝REQ-169。
- 2026-11-13｜门禁取证：根侧 `pytest tests/contract/ -q --strict-markers`＝**94 passed**；
  AF 侧 tracker／plan／markdown 三守护＝**16 passed**。AF 全量 `tests/contract/` 在其工作区
  自带未提交代码改动（13 源文件／3861 insertions）下＝**2 failed, 328 passed**，两枚红用例属
  API 行为面、与本轮只写文档无因果关系，已登记移交由对方审阅（详见 REQ-169 壳同日条目）。
- 2026-11-13｜发函状态：**待用户评审 → 待 AF 会话承接实施**。按协作流程第 2 步，用户评审 AF 侧
  计划文档与 todo 请求确认方向后，由 AF 自己的会话执行 R1~R5；根侧只在 W4 回执时复核。

- 2026-11-14｜用户令（原文要点）：**「优先匹配教材目录，如果不行可以回填习题集本身目录，注意
  章节不能重复两个『第一章』这样的事故」**；澄清：**「并非是直接对比，而是提取出目录之后对应
  不同的目录进行分析，尤其是分析其范围是否一致，而非名称完全一致……如果章节名称不一致那么
  实际就是落入异常处理逻辑，而异常处理逻辑不要花费过多精力，返回错误重新找习题集都是一个合适
  的思路，当前的目标是把核心链路打通，异常链路可不深入」**。
- 2026-11-14｜用户两裁（AskUserQuestion）：①核心链路配对＝**b05 ↔ b17**（Rudin《数学分析原理》
  ＋《数学分析原理（英文版）习题完整答案》R. Phillips，107 页；选项含「需你发令解析 b17」＝授权
  该路径）；②教材整本绿前置＝用户自定义答案**「教材浅绿也是绿，应该放行」**。
- 2026-11-14｜**追加请求 A（R1 口径改判，用户已裁）＝整本绿放宽到浅绿**。两处同源落点：
  ①配套受理门 `orchestrator/knowledge.py:473-489`——`reading = book_stage_reading(...)` 后
  `if not selected and not reading.done: raise KpGateError(422, "配套模式不受理：目标教材 …
  尚未整本绿…")`；②匹配候选面 `_exercise_match_candidates:3584-3587` docstring 明写「同课程
  整本绿的教材候选（REQ-161 W4）……整本绿与配套受理门同源（`book_stage_reading`）——只有能
  承载习题的教材才进匹配材料；没绿的书连候选都不是，匹配调用一次都不发」。
  `done` 公式在 `:310-324`＝`bool(counted) ∧ toc is not None ∧ endorsed == len(counted) ∧
  blank == 0 ∧ unlocated == 0`。**请求改动＝去掉 `endorsed == len(counted)` 一项**，保留
  `rows>0 ∧ toc 可得 ∧ blank==0 ∧ unlocated==0`（即根侧「浅绿＝机器完成」口径，正本
  `web-ui/src/stores/kpReview.ts:274-293`）。**现网必要性**：17 本中已解析 7 本
  （b05/b07/b11/b12/b13/b14/b18）**全部 `endorsed_rows=0`，无一整本绿**，故现行门下配套模式
  与匹配候选面**恒空**、核心链路一次也跑不起来。b05 现读数 `stage{rows:97, endorsed:0,
  blank:0, unlocated:0}`＝**正好浅绿**，放宽后立即可作配套目标。**边界**：只放宽「人工背书
  进度」这一项，空白总结与未定位锚点两道闸**不动**（它们保证锚点可解释）；教材自身六段流程与
  KA-53 的 `done` 语义是否同改，请 AF 在回执中明确（本请求只要求配套受理与匹配候选两处）。
- 2026-11-14｜**追加请求 B（新增能力，编号与承载待用户裁决）＝范围一致性判定＋不一致浅处理**。
  判据＝两本一层章的**覆盖范围是否一致**（语义/主题范围），**不是章名逐字相等**；一致→按教材章
  划分习题（现行配套模式已实现，见下）；不一致→**返回错误＋提示重新找习题集**，不做逐章映射
  修复、不降级硬配。落点建议＝匹配腿（`engines/kp_gateway.py:585-598` 的 prompt 与输出形状）
  增一枚范围一致性结论位，受理侧据此拒批并给可读原因。**异常样本取证（只读）**：b07／b11 都是
  **吉米多维奇 8 章**（分析引论／一元函数微分学／不定积分／定积分／级数／多元函数微分学／
  带参数的积分／多重积分和曲线积分），b05 是 **Rudin 11 章**（实数系和复数系／基础拓扑／
  数列与级数／连续性／微分法／RIEMANN-STIELTJES 积分／函数序列与函数项级数／一些特殊函数／
  多元函数／微分形式的积分／LEBESGUE 理论）→ 计算技巧体系 vs 实分析理论体系，**范围不一致**，
  正确结果是**不配 b05**（不等于「整本不可用」）。b07／b11 内容形态见下方同日「事实纠正」条
  ——b07 题解合一（1027 题／961 处详解）、b11 题目＋答案键，两本都可按本书 8 章独立梳理。
  **处置改判（2026-11-14 用户令，待落表）**：原写「不一致→返回错误＋提示重新找习题集」，
  按新令「先区分章、按大范围收录题目和题解，先梳理出来后续再归知识点」改为
  **不一致→按习题集本书章独立收录＋右栏说明未匹配到教材**，报错换书只用于「结构读不出」
  或「全无解答证据」。范围一致性结论位仍需要（它决定归属，不决定是否梳理）。
  **治理说明**：本条属新范围，按「成功标准冻结与不扩载」
  （`docs/standards/task-lifecycle.md:308-313`）**暂不编入 R1~R5、不改 REQ-170 的 S 列**；
  编号（R6 或另立请求行）与承载归属**待用户裁决**后再落表。
- 2026-11-14｜**联调样本改判（已获用户确认，S2 已同批改定）**：REQ-170 S2 与 W3 原写「b07 重跑后…
  匹配落套内 **b05**」，与追加请求 B 的范围一致性定谳**直接冲突**（b07 与 b05 范围不一致）。
  用户令「以我说的为准，修改掉之前的措辞」⇒ S2 撤「匹配落套内 b05」，改为「归属按范围一致性
  判定（一致才配教材章，不一致按本书章独立收录不判红）」。**b17 ↔ b05 仍是「配到教材」的核心
  链路样本**（同套 `kt-mathanalysis-3`，Rudin 教材＋Rudin 习题完整答案），b07/b11 作**独立收录
  样本**（期望＝按本书 8 章成目录＋右栏说明未匹配到教材，而非落 b05、也非判红）。
- 2026-11-14｜**核心链路 AF 侧已实现（只读核，避免对方重复造）**：配套模式
  `orchestrator/knowledge.py:4220-4235` docstring＝题面取**目标教材**锚点页原文（同一把分题规则
  在该段页产物上重跑）、解答由本批模型从习题集读出、按（章＋题号）合并进教材题行、命中只补空位、
  `confirmed=1` 一枚不碰、已有题包不覆盖、未命中在对应章下新增一行（父＝章行、锚点为空）、
  题包落**目标书**目录；`:4251` `aliases = _match_chapter_aliases(read_exercise_meta(...))` 已有
  章名别名兜底。故追加请求 B **只需加范围门**，不需重写配对与合并。另核 AF **无答案本配对能力**：
  `db/models.py:82-144` `AfBook` 无 roles 列、`:63-79` `derive_doc_kind` 把 exercises 与 solutions
  都归 `exercise`、`schemas.py:891-905` `KpExerciseOut` 无 answer_book_id/pairing；独立模式
  `:3986-4104` 会把 b11「答案」段（role=knowledge，不被 reference 跳过规则排除）切成**另一套**
  题行挂「答案」章下、**不回配** §1 题目行。该能力缺口属 REQ-171 范围，本请求不扩。
- 2026-11-14｜**b17 数据前置（根侧已推进，写操作两笔）**：`POST 8902
  /books/mathanalysis-b17/ingest` → 200（107 页、
  sha `034a5ef168471decc664bce6cce4cc18f26e946e5aeda4ff1ae59f7a61d23f8d`）；
  `POST 8902 /parse-jobs {"book_id":"mathanalysis-b17"}` → 202，job `b07131ed6289`、
  `engine=mineru`、`total=107`、`queued→running`。**AF 落地前 b17 的 outline 批只能走独立模式**
  （候选面恒空，见追加请求 A），产出本书一层章骨架，供根侧做范围对照；配套模式须等 A 落地。
- 2026-11-14｜**运行前置口径（供 AF 联调排期参考）**：8900 资源守卫下 **text 与 vision 单活互斥**
  （`logs/qed-engine-serve.log:70107` `stop vision（docker，单活互斥）`），故 b17 链路须
  「vision 解析 → 切 text 跑 outline／exercise」两段串行，不能并行；`GET /monitor/qwen` 回
  **401 不是掉线**（LM Studio HTTP 需 Bearer token，网关自带），判活看 `lms ps`。

- 2026-11-14｜**b17 解析完成＋范围取证（只读，核心链路配对成立但只覆盖 8/11 章）**：
  job `b07131ed6289`＝`completed`、`107/107`、`failed=0`；`pages_done=107`、
  `last_parse_result=completed`。逐页扫 `^Problem\s+(\d+)\s*\.\s*(\d+)` 聚合 107 页产物
  （探针 `tmp/b17_toc.mjs` → `tmp/b17_toc.json`）：**135 枚题、154 段 Solution、章号只出现 1~8**
  ——ch1 7 题／ch2 17／ch3 17／ch4 19／ch5 15／ch6 21／ch7 14／ch8 25。b05 是 Rudin **11 章**
  → b17 覆盖第 1~8 章，**缺第 9（多元函数）／10（微分形式的积分）／11（LEBESGUE 理论）章**。
  配套关系铁证＝`pages/p0051.md:43`「…using the diferentiation rules proved in **Chapter 5 of
  Rudin's book**, we get」（全书唯一一处 "Chapter"）。题号 `N.M` 首位＝Rudin 章号、次位＝Rudin
  习题号 → **与配套模式按（章＋题号）合并的键天然对齐**，b17 是范围内最理想的配套题解。
  **数据 caveat（待核）**：ch5/6/7/8 的首末页区间互相重叠（ch5 `[43,92]`、ch6 `[53,77]`、
  ch7 `[62,77]`），且多章 `distinctNos < problems`（ch6 21 次提及只有 8 个不同题号）→ 疑为解答
  正文交叉引用别章题号，故「章→页区间」不能按首末页简单投影；逐题页号仍可信（每枚 `Problem`
  行自带页号）。
- 2026-11-14｜**追加请求 C（新增能力，编号与承载待用户裁决）＝无目录页习题集的两处硬阻塞**。
  b17 **全书无目录页、无章标题**（`headingCandidates=[]`；grep `contents|chapter|lebesgue|
  stieltjes|differential forms|special functions|several variables` 全 107 页只命中 p0051 那一句），
  正文是 `Problem N.M: … / Solution: …` 平铺。只读核 AF 两条腿，**b17 在现行实现下都产不出东西**：
  - **C1 目录腿产 0 章行**：`build_outline` 的三条通路——判页腿 `_pick_toc_pages`
    （`orchestrator/knowledge.py:1659/1666`）、逐页腿 `_sequential_toc_readings`（`:1654`）、
    全书回落 `_whole_book_entries`（`:1682-1685` → `:1320-1322` → `_toc_pages:636`）——
    都以「目录条目」为输入；b17 三者皆空。另 `_EXERCISE_LABEL`（`normalize/toc.py:900-904`）
    要求**整块**只是「习题／Exercises／Problems＋可选编号」（`$` 锚），b17 的块是完整题干
    → 不匹配（该处注释明写「带题干的段落是题目本身」）。
  - **C2 分题腿产 0 题**：`_ITEM_NO`（`normalize/exercise.py:24-32`）只认**行首**数字形状
    （`【N】`／`[N]`／`(N)`／`N-M`／`N.`／`N、`），b17 行首是英文词 `Problem 1.1:` → `^\s*` 后
    接不上数字，`_match_label:74` 返回 `None`。AF 无剥该前缀的预处理（全 src grep `Problem`
    只命中 `toc.py:897` 的段标签注释与 `knowledge.py:1440` 的去重注释）。
  - **建议通路（确定性、零 LLM，直接回答用户「有没有更简洁高效的方法」）**：习题集无目录页时，
    按题号首位派生一层章——扫 `^Problem\s+(\d+)\s*\.\s*(\d+)`（中文书对应 `^(\d+)` 后接
    `[-—.]` 再接 `(\d+)` 的既有闭集形状）→ 章号集合 → 一层章行，锚点取该章首枚题行所在页。b17 即得 8 行、秒级、零机时，
    且不会像 b07 那样把正文节标题当目录行（b07 错数据根因）。**范围一致性判定（追加请求 B）
    同样可确定性做**：习题集章号集合 ⊆ 教材章号集合 → 一致（允许部分覆盖）；否则报错换书。
    LLM 只须兜底「题号形状不认」的书，不进核心链路。
  - **治理说明**：本条属新范围，按「成功标准冻结与不扩载」
    （`docs/standards/task-lifecycle.md:308-313`）**暂不编入 R1~R5、不改 REQ-170 的 S 列**；
    编号（R6/R7 或另立请求行）与承载归属**待用户裁决**后再落表。C1/C2 是 b17 联调的**硬前置**
    ——不修则核心链路即使放开浅绿门也跑不出任何行。
- 2026-11-14｜**事实纠正（推翻本壳与 REQ-169／REQ-171 三处旧判定）＝b07 题解合一、完全可用**。
  旧判定「b07 439 页纯题目无解答」**错**，且与仓库既有正确取证冲突——
  [REQ-146 壳:84](2026-11-01-practice-exercise-kp-association.md) 早已写「**题解合一的书（b07）
  解答与题目同页**」、:211 有 `answer_source='same_page'` 判据。本轮全书探针
  （`tmp/b07_b11_probe.mjs` → `tmp/b07_b11_probe.json`，只读 439 页产物）实测：
  **1027 枚题号【N】全局连续 5~4457、零重复**；**961 处解答起首（行首「证」／「解」）**、
  400/439 页含解答；**8 章齐全**且**目录页 p7-9 完整带页码**（「分析引论 …… 1」…
  「多重积分和曲线积分 …… 365」），正文章标题在 p10/81/149/185/222/285/348/374；164 处 § 节、
  276 处「提示」。逐题样本：`p0010.md:53`【5】→ `p0011.md:3`「证 当 n=1 时…」；
  `p0011.md:45`【6】→ `:53`「证 …」。封面 `p0001.md`＝「吉米多维奇 数学分析习题**经典解析**」
  （费定晖编演，山东科学技术出版社）。**b07 讲解用 `N°`、题目用 `【N】`，形状可区分，机器友好**。
  另：「b07 缺第一~三章」是 **AF 目录腿产出缺陷（DEFECT-025）**，书本身 8 章与目录页齐全。
- 2026-11-14｜**b11 形态取证（只读 406 页）＝可用，但题号与讲解同形有切分歧义**：
  8 章齐全、目录页 p9-11、正文章标题 p15/75/128/152/181/231/275/292、**164 处 § 节与 b07 逐一对应**
  → 同一套吉米多维奇。题号形状是 **`N.`（不是【N】）且全局连续**：`p0076.md:29` 起
  `821. 822. 823. 824.`（第二章）。答案段 p348-406 按章分组、题号与题目段一一对应
  （`p0353`「第二章 821. $\Delta x=999; \Delta y=3$」↔ `p0076.md:29` 的 821 题「x 由 1 变到 1000」）。
  **歧义**：知识讲解条目也用 `N.`（`p0015.md:5`「1. 数学归纳法.」、`:7`「2. 分割.」），
  与第一章题号 1~5 **撞号同形** → AF `_ITEM_NO` 的单调序规则会把讲解切成假题
  （b07 用 `N°` 讲解故无此问题）。答案是**结果/提示级答案键**非逐题详解，
  且 `p0348.md:6-43` 几十行重复「-∞ |x| > -∞」＝OCR 污染。
- 2026-11-14｜**b07⊕b11 联立定谳＝可行，配对键＝全局题号，但方向与旧设想相反**：
  b07【821】↔ b11 `821.` 是同一道题（两本同源于吉米多维奇全局题号 1~4462）。
  **b07 自带 961 处详解，不需要 b11 补解答**；有价值的方向是**反向**——b11 缺详解，
  可由 b07 给它补，或用 b11 答案键**校验** b07 详解的结论。旧裁决①「b07 只有题目、
  解答在 b11」的前提不成立（见上条纠正），但「允许同套答案本配对」的能力本身仍需要
  （b11 独立梳理时要用 b07 补详解）。
- 2026-11-14｜**b07／b11 与 b05 的关系＝范围不一致，但按用户设计哲学不该判红锁死**：
  两本都是**吉米多维奇 8 章**（分析引论／一元函数微分学／不定积分／定积分／级数／多元函数微分学／
  带参数的积分／多重积分和曲线积分）＝计算技巧体系，b05 是 **Rudin 11 章**＝实分析理论体系。
  用户 2026-11-14 令：**「习题集模块应该是先区分章，按照大的范围来收录题目和题解，先把题目和
  题解梳理出来，后续再梳理到知识点下」**——故范围不一致只影响**归属**（配不到 b05），
  不影响**是否梳理**：b07/b11 应按**本书自己的 8 章**独立收录入库，将来配别的教材或独立使用。
  这与 REQ-146 S3／REQ-168 S4 既有「三形态走同一流程，只以 `source_kind`／`answer_source` 区分」
  一致（b07＝自带答案的习题集，b11＝题目＋答案键）。**判红只该用于「机器读不出结构或全无解答证据」，
  不用于「与某本教材范围不一致」**。

- 2026-11-14｜**用户四裁（原文要点）＝「认可三门分离与 A 门四级规则；缺口回流下载管理另立 todo
  行先不做，只挂红；b07 旧 61 行全删；前轮遗留应收尾尽收尾，知识点梳理段的教材以及知识探索和
  课程学习部分都告一段落，只剩下课后练习及其前置的习题集知识点梳理部分」**。与本壳相关的两项：
  ①**三门分离与 A 门四级获批**（正本迁 `kp-review-ui.md` §8，草案一二三仍待评审）——A 门四级
  （A1 目录页／A2 章标题／A3 题号首位派生零 LLM／A4 红＋原因＋建议换书）正是本壳追加请求 C
  的 C1 建议通路，**用户已认可，编号与承载仍待裁**；③**b07 旧 61 行全删**＝把 2026-11-13
  裁决③「KA-36 作废（`rejected` 留痕）」**改判为物理删除**，本壳「非目标」与「回滚」两节已随步，
  REQ-169 S5 与 REQ-170 S2 两行判据同批改判（ADR 0022 决定 4 允许经用户确认改判，留裁决记录）。
  **S1／S3／S4 未动**；S2 的「匹配落套内 b05」已于同日获用户令改判为范围一致性判定
  （见下条「三项改判获用户确认」），R1 教材门同批放宽到浅绿及以上。
- 2026-11-14｜**真删通路阻塞（双重只读取证，未执行任何删除）＝AF 无只删 `af_kp` 行的 HTTP 通路**：
  - **路由面**：`api/main.py` 全文唯一 DELETE 路由是 `@app.delete("/api/v1/books/{book_id}")`
    （`:668`，删 `af_books`＋`af_pages`＋`af_operations`＋可选 rmtree，**不删 `af_kp`**）；
    KP 端点全清单（`POST /kp-jobs:1191`、`POST /kp/nodes/{id}/confirm:1352`、
    `PUT …/narrative:1390`、`POST …/narrative/generate:1448`、`POST …/summary:1476`、
    `PUT /books/{id}/kp/outline:1503`）**无行级删除**；KA-8 目录声明「缺席只降级」不删行。
    （首轮 grep 用 `@router\.` 只命中 `admin.py`，因 `main.py` 用 `@app.` 装饰器而漏，
    已改扫 `\.delete\(` 与 `methods=[…DELETE` 重核，**不据不完整结果下结论**。）
  - **仓储面**：`af_kp` 物理删除原语只有 `KpRepository.delete_for_book`
    （`db/repositories.py:2304-2309`）与 `delete_all`（`:2310-2313`），**唯一调用方**是
    `api/admin.py:132-138` 的 `_delete_rows_for_book`，属 `POST /api/v1/admin/purge`
    （`admin.py:264`）＝**整本作用域**：先 `rmtree(directory)` 毁掉解析产物目录，再删
    `af_books`／`af_operations`／`af_pages`／`af_kp` 四表。需 `X-QED-Admin-Token` 头、
    `dry_run` 缺省 true、真删须逐字 `confirm == "PURGE"`、作用域内有 queued/running 任务回 409；
    `mount_admin:298-310` 默认不挂载。
  - **结论**：用 `/purge` 删 b07 的 61 行会**连带毁掉 439 页解析产物**（重跑需巨额 vision 机时），
    不可接受；直接 DB DELETE 违反 **ADR 0025**（`af_kp` 归 AF，根侧只经 HTTP 读）；
    KA-36 作废行留库不满足「全删」。**三条候选路径待用户裁决**：①发函 AF 加行级/按批删除端点
    （合规，可并入本壳追加请求 D）；②用户授权破例直接 DB 删（须先备份、按 D 类做回滚与完整
    差异复核）；③退回 KA-36 作废（读面即不显示，满足「展示应有结果」但行留库，不满足「全删」）。
    **本会话零删除、零 git 操作、零子项目工作区写入。**
- 2026-11-14｜**追加请求 D（新增能力，编号与承载待用户裁决）＝`af_kp` 行级/按批删除通路**。
  需求＝一条**只删目录行、不碰解析产物**的 HTTP 通路，作用域可按 `book_id`＋`gen_batch`
  （或 `node_kind`）收窄，供「重新匹配并整本替换目录」与「清理错误批」两个动作复用。
  建议形态（实施由 AF 自定）：`DELETE /api/v1/books/{id}/kp/nodes`，载荷 `gen_batch`／`node_ids`
  二选一，`dry_run` 缺省 true 返回将删行数与身份位，真删须显式确认；**不得**复用整本 `/purge`。
  消费侧验收＝b07 旧错误批删除后 `af_pages` 行数与数据根产物目录**逐字节不变**、
  `af_books` 行仍在、读面只剩新批一层章。
  **治理说明**：本条属新范围，按「成功标准冻结与不扩载」
  （`docs/standards/task-lifecycle.md:308-313`）**暂不编入 R1~R5、不改 REQ-170 的 S 列**；
  编号（R6 或另立请求行）与承载归属**待用户裁决**后再落表。
- 2026-11-14｜**b07 现读面实测与「旧 61 行」范围歧义（只读 `GET 8902 /books/mathanalysis-b07/kp`，
  探针 `tmp/b07_kp_now.mjs` → `tmp/b07_kp_now_summary.json`）**：读面 **62 行**，
  `gen_batch` 全 **`afkp-2789693b9ce2`**（用户 2026-11-13 自行跑的新批）、`gen_status` 全
  `candidate`、`confirmed` 全 **0**、`node_kind` 全 `outline`、depth=1 **6** 行／depth=2 **56** 行、
  `job_id=31c52a287f44`；`stage{rows:61, endorsed:0, blank:61, unlocated:0, done:false}`、
  `exercise{kind:standalone, target_book_id:null, items:[], packs:0}`。
  **旧 61 行（`afkp-d94471b5ba6c`）已不在读面**——KA-36 作废后 `rejected`，读面过滤。
  → **「b07 旧 61 行全删」的作用域有歧义，须用户裁决**：(a) 只删 61 枚 `rejected` 旧行
  （屏上无变化，因它们本就不显示）；(b) 删 62 枚新批 `candidate` 行（屏上清空，等 AF 修好后重跑）；
  (c) 两批共 123 行全删（回到零目录，重跑一次得正确一层章）。**三者的屏上结果与机时代价不同**，
  本壳不擅自选定；且 (b)/(c) 都落在追加请求 D 的通路阻塞上。
- 2026-11-14｜**三项改判获用户确认＋删除通路获授权（本轮唯一新指令，原话＝「b07旧 61 行全删
  可以直接删数据库表数据，前轮改判未答项：REQ-169 S1 整本绿→浅绿、REQ-170 R1 同口径、
  REQ-170 S2『b07 匹配落 b05』以我说的为准，修改掉之前的措辞」）**：
  - **R1 教材门放宽**（追加请求 A 由「待裁」转「已裁」）：整本绿 → **浅绿及以上**。
    两处 AF 落点不变（配套受理门 `orchestrator/knowledge.py:473-489`、匹配候选面
    `_exercise_match_candidates:3584-3587`），判据＝去掉 `endorsed == len(counted)` 一项，
    保留 `bool(counted) ∧ toc is not None ∧ blank == 0 ∧ unlocated == 0`；根侧浅绿正本
    `web-ui/src/stores/kpReview.ts:274-293` 与之同源。REQ-169 S1 与 REQ-170 任务描述 R1 已同批改定。
  - **S2 归属判据改判**：撤「匹配落套内 b05」，改「归属按范围一致性判定（一致才配教材章，
    不一致按本书章独立收录不判红）」。理由＝b07/b11（吉米多维奇 8 章计算技巧）与 b05
    （Rudin 11 章实分析理论）范围不一致，原措辞与用户范围一致性定谳及三门分离
    「C 门失败不阻塞 A/B」直接冲突。**b05 ↔ b17 仍是配到教材的核心链路样本**。
  - **追加请求 D 由「待裁」转「已裁＝路径②用户授权破例 DB 删」**：不再等 AF 加行级删除端点，
    也不开整本 `/purge`。作用域按字面取**旧批 61 行**（`gen_batch='afkp-d94471b5ba6c'`）。
    执行纪律（D 类）＝先只读清点 → `mysqldump` 备份被删行与 `af_pages` 计数锚 → 完整差异复核
    → DELETE → 复核（`af_pages` 行数与数据根产物逐字节不变、`af_books` 行仍在、新批 62 行不动）
    → 回滚锚在案。**如实披露：删旧批不改变屏上读面**（旧批已 `rejected` 被读面过滤）。
    追加请求 D 的**长期能力**（AF 侧行级删除端点）仍保留为请求项，供「整本替换目录」复用，
    本轮破例不替代它。
- 2026-11-16｜**追加请求 D 的删除半面已执行并复核通过（用户原话授权＝「批准删除这 61 行」）**：
  作业前只读清点确认作用域无歧义（b07 在 `af_kp` 只有两批：旧 `afkp-d94471b5ba6c` 61 行全
  `rejected`、新 `afkp-2789693b9ce2` 62 行 `candidate`）。备份＝`dataset/backups/2026-11-16-b07-kp-purge/`
  下 `qed_test-af_kp-full.sql`（985165 B，全表）与 `qed_test-af_kp-b07-old-batch.sql`（27980 B，
  定向 61 行）；长驻 `af_pages` 未单独 dump，一致性由前后计数锚判定。删除＝单事务
  `DELETE … book_id='mathanalysis-b07' AND gen_batch='afkp-d94471b5ba6c' AND gen_status='rejected'`，
  affected=61、COMMITTED。复核＝`af_kp` 1126→1065（差 61）、旧批 0、新批 62 不动、`af_pages` 9178、
  `af_books` 17；8900 读面 `GET /api/v1/books/mathanalysis-b07/kp` 200，62 行全为新批、
  `in_flight_batch=null`、`stage.rows=61`——**屏上读面与删除前一致**，与上述披露相符。
  脚本与日志＝`tmp/purge_b07_kp.py`、`tmp/_b07_delete.txt`；根侧同批记录见
  [REQ-169 壳](2026-11-13-exercise-outline-set-matching.md)（S5）。**AF 侧无代码改动**：本次为
  根侧代行的 D 类数据窗口，行级删除端点（长期能力）仍待 AF 承接。

- 2026-11-16｜**AF 侧回执：R1 浅绿门＋套级候选＋代码编写授权后的目录复用与配套提取全链落地
  （PLAN-036 W6／W13~W17）**。用户授权原文「我授权你改AF项目…先保证这两个流程正确且成功」；
  用户定链路原文「第一步匹配教材目录只筛章节；第二步按章节和块提取题目与习题解；第三步按章节拼成
  每块题＋解并让 LLM 判断切分与对应」。AF 侧落地：
  - `finalize_batch` 增 `doc_kind` 参——习题集 `stage='outline'` 重跑只作废旧目录行，`llm:exercise`
    题行 `rev` 零变化（`KA-36` 作废面收窄，真机成立）。
  - 目录复用：同套单候选确定性命中、零模型调用；习题集章行直接取目标教材章名（一层章）。
  - 配套提取：题面取教材本章习题段（按本章同版页产物重切）、解答取本书同章，章号＋章内题号配对，
    行与题包落**本书**自己的章下，教材零写入；未配对上点名原因，多余解答成尾行，教材有题无解留占位。
  - `exercise_verify` 腿：按章批检题面／解答是否同题与切分是否正确，读数落 `meta.verify_state`，
    不否决成行。条文新增 `KA-70`。
  - 门禁（AF 工作区，2026-11-16）：`pytest tests -q`＝**1694 passed／18 skipped**（141.92s）；
    `ruff check src tests`＝`All checks passed!`。AF 改动尚未提交（按协作规范根侧不代提交），
    提交号待 AF 会话补登。
  - **b17 真机全链**（107 页，目标 `mathanalysis-b05`）：outline 批复用 b05 目录落 8 行一层章、
    零模型调用、旧 8 行 `rejected`；exercise 批落 194 行／194 题包，配对 `matched=89`／`unpaired=105`，
    状态 `complete=103`／`problem_only=91`，`unmatched_solutions=4`，`failed_sections=0`，
    上一轮旧题行 94 行全 `rejected`（`superseded_rows=89`）；教材 b05 零新增；数据根
    `b17/kp/exercises/meta.json`＋8 枚章索引合计 194。根侧 `GET /books/{id}/kp` 原字节透传
    （只增补 `stage` 键），读面三态键直达屏面。
  - **如实披露（待用户裁决，未修）**：校验腿送检 103 行＝ok 22／suspect 55／failed 26；26 枚失败
    的模型回复为截断 JSON（`_object` 能修转义不能修截断），分布 ch1=4／ch3=5／ch4=3／ch7=5／ch8=9；
    91 行占位（只出题目）按设计不送检。属核心链路外的异常处理面。
  - 未完成面：b07／b11 尚未按新链路重跑（PLAN-036 W12 仍进行中）；b05 第 4 章习题段旧锚
    （p7，真实位置约 p93）挡住该章配套提取，属数据侧修复待办；b05/b12/b13/b18 教材目录回归
    待 W8／W12 重跑时同批取证。
- 2026-11-17｜**AF 读面改挂目标章（根侧待梳理清零）**：AF `exercise_workspace` 在
  `kind='companion'` 时把 `items[].parent_id` 按章号改挂**目标教材**同号章（读时派生，库行仍落
  本书自己的章下、教材零写入；目标书缺同号章退回本书章号）。新增用例
  `TestExerciseIndexAndReadFace::test_a_companion_read_face_reparents_items_to_the_target_chapter`。
  门禁（AF 工作区）：`pytest tests -q`＝**1695 passed／18 skipped**；`ruff check src tests`＝
  `All checks passed!`。真机（b17→b05）：读面 194 枚题行父 id 全落 b05 的 8 枚章（章 1~8 分别
  20／30／25／14／29／19／26／31），章 9~11 无题（b17 本无对应题）；8903 习题面「待梳理」消失、
  点章过滤正常、详情区不变，控制台零报错、228 次请求全 200（经 8900）。根侧零代码改动，
  `pytest tests/contract -q`＝**94 passed**。AF 改动尚未提交，提交号待 AF 会话补登。


## 验证与验收

- **AF 侧**：单测覆盖「同 `knowledge_id` 候选收窄」「`knowledge_id` 空退回旧口径」「章级分派
  逐章带目标」「习题集只成一层章」「习题书豁免 KA-68 后受理门放行」「outline 重跑只作废目录行」；
  b07 重跑真机读数（旧错误目录行**物理删除**、新行全 `depth=1`／`chapter`、归属按范围一致性
  判定＝b07 按本书 8 章独立收录）；b05 ↔ b17 作「配到教材」样本；
  b05/b12/b13/b18 教材目录行集合与身份位逐行相等；以其自身门禁为准（`pytest tests -q`＋
  `ruff check src tests`，改类型派生与持久化语义须补 MySQL 集成层）。
- **根侧**：`tests/test_api.py` 的读时投影用例在 AF 修好后仍须绿（投影变恒等）；
  `web-ui` 习题面用例（左栏只一层章、右栏逐章目标、刷新处进行时）；`pytest tests/contract` 全绿。
- **联调**：b07 重跑的请求／响应读数与 b15/b16 章级分派样本入 AF 壳，根侧回执引用其提交号。
- **文档**：两侧契约段落（`cross-project-contracts.md` §6 与 AF `api.md`／`KA-6`／`KA-51`／
  `KA-68`）逐名互等；`knowledge-analysis.md` 的 KA-68 须写明习题书豁免边界。

## 回滚

- R1／R2＝匹配腿与读面改动，退回 `course_id` 粗筛＋单值 target 即恢复旧行为；读面新增键为增量，
  根侧不消费即回旧形态。
- R3／R4＝按 `doc_kind` 分流，撤分流即回两层；教材侧从未改动，无需回滚。
- R5＝作废面收窄是 `node_kind` 参数，传 `None` 即回旧口径。
- b07 清理**已改判物理删除**（2026-11-14 用户令）：删除前须按 D 类做**备份＋回滚锚＋完整差异
  复核**（AF `AGENTS.md`），删的是 `af_kp` 目录行、不是解析产物；`admin/purge` **不可用**
  （整本作用域会先 `rmtree` 毁掉 b07 的 439 页产物）。回滚＝从备份恢复被删行，须人工发令。
- 零 DDL、零迁移；真删只限 `af_kp` 目录行，不碰 `af_pages` 与数据根产物。

## 关闭与归档

- **收尾事实（2026-11-22）**＝`Achieved`：S1~S4 逐条达成（逐条证据见 completed.md 关闭行与上方
  工作项状态列）；「b15/b16 逐章分派」腿经用户同日链路裁决作废（整本匹配收敛＋两书未解析无执行对象）。
  壳按 Retain 归档 `docs/history/plans/2026-11/`；台账行 S 列零改写（ADR 0023）。
- 台账行 S1~S4 逐条有对方回执与 b07 真机读数后关闭；AF 侧以其自身台账（PLAN-036）为实施事实源。
- 根侧回执写本壳「过程与证据」；关闭结果与门禁输出写 `completed.md`；归档判定 Retain。
- 目录部分完成后先请用户确认，再进入题行/练习下一步（题行与练习消费已由 REQ-168 承载并收尾）。