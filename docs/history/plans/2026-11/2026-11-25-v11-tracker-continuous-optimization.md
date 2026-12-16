# 手动批量上传与自动梳理（v11-tracker-continuous-optimization）

<!-- HIST-SUMMARY
任务ID：REQ-196
主题：手动批量上传与自动梳理（163 本执行批·三份根侧消费契约）
结论：Achieved
关闭日期：2026-12-16
承接文档：placement-coverage-screening-contract.md
-->

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-16
关联 ADR：ADR 0014、0024、0032、0036（Accepted）；功能分组与人工整理优先裁决见 REQ-183
关联设计：docs/goals/8901-qed-tracker.md、docs/design/downloads-flow.md、docs/design/cross-project-contracts.md、docs/standards/cross-project-collaboration.md
关联 Tracker：`docs/trackers/todo.md` REQ-196
归档判定：Retain

> 归档说明（2026-12-16）：REQ-196 已按 Achieved 关闭，本壳 Retain 归档至
> `docs/history/plans/2026-11/2026-11-25-v11-tracker-continuous-optimization.md`。
> 文内相对链接已按归档位置改写；关闭证据见 `docs/trackers/completed.md`。

## 目标与成功标准

目标：让用户一次选择一个文件夹或多个文件，由模型给出可审阅的元数据、分类和价值判断建议，确定性服务完成校验、去重、登记和既有领域—课程—教程归位，形成高价值教材、习题集与论文筛选的最短链。

验收判据正本见 [todo.md](../../../trackers/todo.md) 的 REQ-196 行（历史归档，任务已关闭，现见 [completed.md](../../../trackers/completed.md)）；本壳不复制 S 条目。

## 范围与非目标

- 范围：批量导入、LLM 可审阅建议、人工修正、确定性写入、重复/冲突处理、高价值资源筛选和既有目录归位。
- 资料格式统一由 [REQ-190](2026-11-26-req190-resource-format-unification.md) 独立承载；自动下载链评估由 [REQ-182](../../../plans/2026-11-25-tracker-download-chain-evaluation.md) 独立承载。
- 自动探索、发现、评分、人工采纳和下载能力保留为辅助，不删除既有投资。
- 非目标：新增学习方略、修改资料正文、在 Tracker 承担解析/OCR/知识点梳理、恢复 ARCH-024、把自动检索重新设为核心、绕过授权与文件通用服务、在根仓库改 8901 源码或合并仓库/表族。

## 前置条件

- 用户已确认以已有书籍、论文为主、在线资源为辅，边界仅为资源获取与整理。
- 手动批量上传支持文件夹或多文件，上传后由 LLM 梳理而非人类填写；领域/课程结构、先修关系、学习顺序和课程教程方案沿用既有能力。
- 子项目代码由 QED-Tracker／Axiom-Flow 仓库会话实施；根侧只登记需求、消费契约和回执。
- Tracker 现行模型边界只允许检索计划与可审阅评估；元数据/分类/价值建议属于待对方评审的输出扩边，实施前须由 QED-Tracker 更新自身治理、计划与回执。
- 当前只梳理任务与文档，不读取真实数据根，不执行下载、转换或数据库写入。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0039）**：一批经用户授权的已有资料走通文件夹或多文件导入、LLM 自动整理、校验、归类、登记、高价值资源筛选与既有目录归位，到门请用户验收 | 已收口（2026-12-16 用户确认「确认 REQ-196 收口」，demo 门人工验收通过；证据见下方 12-13 两条路径真机验证） |
| W2 | 冻结批量上传与自动整理的最短流程、LLM 建议边界、确定性写入和人工修正规则 | 已完成（范围/边界已确认并落契约；LLM 只给可审阅建议、确定性服务负责写入） |
| W3 | 完成批量操作、重复识别、版本/语言/领域/资料类型分类和冲突处理的实现设计 | 已完成（163 本清单重复/冲突处理与 language 按 CJK 占比回填已落地，见 2026-12-10 执行与验收取证） |
| W4 | 复用既有领域—课程—教程探索与目录，确定归位、覆盖展示和高价值筛选契约 | **已完成（2026-12-16 确认转正）**：`docs/design/placement-coverage-screening-contract.md`（三份根侧消费契约，确认状态升为「已确认」、实现状态升为 `Verified`） |
| W5 | 与 8902 解析、8900/8903 消费面的契约和回执边界 | 已完成（跨项目契约三处同步；`axiom push` 上传腿 404 修复见 BUGFIX-066，交付链迁共享数据根口径，8902 `af_books` 真机落行） |
| W6 | REQ-182 与 REQ-190 按各自独立壳推进，不在本壳复制判据或替代关闭 | 待开始（REQ-190 基本实现已完成，独立关闭） |
| W7 | **执行批：已确认 163 本落盘与登记**：W0 清单固化 → W1 格式分流（34 复用 Markdown、1 复用扫描 PDF、128 原样复制）→ W2 原子落 `dataset/raw/math-research/<course_id>/` → W3 脚本直连 QED 库登记（先备清理脚本）→ W5 对账验收；领域—课程体系须先经 8901 接口建好再导书；转换只做 DjVu，后续可解析→`.md`、扫描件→PDF | 已完成（163 本落盘 + 165 教程 + 163 书行，`verify_all.py` 14 门课孤儿=0、problems=0） |

## 过程与证据

- **2026-11-25 用户裁决**：确认 QED-Tracker 持续优化轮；自动下载链保留，v1.1 核心改为手动批量上传＋自动梳理。
- **2026-11-25 框架登记**：新增 ARCH-044 主线与 ARCH-044-IMPORT 总任务行；REQ-182 保留原 ID、原计划和 S1～S5，作为轮内自动下载链评估总任务；不恢复 ARCH-024。
- **2026-11-25 目标稿同步**：`docs/goals/8901-qed-tracker.md` 以待审核稿表达手动批量上传与自动梳理核心；自动探索/下载保留为辅助，未执行下载、数据库写入或子项目代码改动。
- **2026-11-26 用户范围改判**：确认 8901 以已有书籍、论文和网上资源为整体对象，当前以已有为主；边界仅为资源获取与整理，不涉及内容改动；手动批量上传支持一次选择一个文件夹或多个文件，上传后由 LLM 梳理而非人类填写；主要目标补入筛选、分析并确定高价值教材、习题集和论文。
- **2026-11-26 学习方略改判**：用户明确“学习方略不需要做，这是课程分析的事情，已实现”。据此改判 todo 的 ARCH-044 S2 与 ARCH-044-IMPORT S1/S2：移除学习方略，补入文件夹/多文件、LLM 可审阅建议和高价值资源筛选；文件写入、校验、哈希、去重、根侧零子项目代码改动等红线保持不变。
- **2026-11-26 目标稿结构改判**：用户明确 goal 只保留边界、目标、当前基线、目标基线和非目标；领域/课程结构、先修关系、学习顺序和课程教程方案属既有能力，v1.1 不重复建设“应学内容与资源组合”模型。据此重排 8901 目标稿，计划 W4 改为复用既有目录，todo 相应口径改为高价值资源筛选与目录归位；实现顺序和任务指针只留在计划与台账。
- **2026-11-26 格式统一立项**：用户确认 DjVu 不做单格式补丁，而是汇总现有格式、统一为 PDF；能无需 OCR 且更合适的原生文本格式优先保留，最终区分需要 OCR 与无需 OCR 两类文档。REQ-190 独立承载并保持稳定 ID。
- **2026-11-26 只读样本取证**：格式清点、当前 PDF-only 验收/ingest 路径和 DjVu 探针结果记入 [REQ-190 计划](2026-11-26-req190-resource-format-unification.md)「过程与证据」；未移动、转换或写入任何真实资料。
- **2026-11-26 功能任务迁移**：ARCH-044-IMPORT 改为 FEAT-005；本壳只承载手动批量上传与自动梳理，REQ-182／REQ-190 独立关闭，成功标准逐字保留。
- **2026-11-27 任务身份迁移（[ADR 0036](../../../adr/0036-five-task-categories-and-local-cross-project-closeout.md)）**：FEAT-005 → REQ-196；仅同步当前元数据、目标、范围与指针及关闭条件，2026-11-27 前过程记录保留旧编号，成功标准不改。
- **2026-12-03 W4 交付**：新增根侧契约文档 `docs/design/placement-coverage-screening-contract.md`（设计状态 Accepted / 实现状态 Not Started / 确认状态暂定），登记三份消费契约：
  - **归位**：四步判定（类型参考 → 领域锚定优先 → 课程三级消歧 → 格位落点）+ 三条硬规则（R-唯一性 / R-歧义 / R-无落点）+ 四种合法结局。判定器与 9/9 试跑证据复用 REQ-202 W6 交付物（`tmp/tool/curriculum/place_resource.py`、`w6-placement-contract.md`），本壳只登记消费口径、不复制代码。
  - **覆盖展示**：三层口径（体系层 / 落位层 / 缺口层）+ 四条展示口径（覆盖≠完整、缺口须可解释、两侧不对称正常、不按数量判优劣）。**复用**既有 `course_closure(course_id)`（已返回 total_books/decided_count/owned_count/missing_book_ids/closed），领域级与分支级覆盖为新增派生查询，**不落库**避免与事实表漂移。
  - **高价值筛选**：四维加权（目标契合 10 / 基础价值 6 / 可读性 4 / **稀缺性 3 新增**），沿用既有 `PaperAssessment.score` 模型并扩展到教材习题集。稀缺性为新增维度——既有论文发现评分无「该格位是否已饱和」概念。三条边界：LLM 只给可审阅建议不写资源事实、确定性服务负责写入、低分不等于拒绝。
  - **三份契约边界与不重叠声明**：归位答「该放哪」、覆盖答「现在什么样」、筛选答「先处理哪些」，串联即批量上传最短链（导入→归位→覆盖→筛选）。
  - **落点说明**：未写入 `QED-Tracker/docs/design/`，因该目录 `REQUIRED_CURRENT_DOCS` 是精确白名单、新增 `.md` 须同批改 Tracker 测试（属子项目代码/测试改动，超出根侧权限）；按跨项目协作规范，子项目设计文档由其自身会话按自身门禁编写。REQ-196 范围亦明列「根侧零子项目代码改动」。
  - **同批登记**：`docs/design/index.md` 新增该文档行（后端全链路表），`tests/contract/test_design_documents.py` 的 `CURRENT_DOCUMENTS` 同步加行——design/ 目录是精确白名单，新增文档必须同批登记索引与守护，否则契约测试红。
  - 零生产代码改动、零库写、零数据根读写、零子项目 git。

- **2026-12-10 执行批立项（W7，用户裁决）**：用户确认库实例＝`QED`、脚本允许直连 8901/DB、但须先备清理脚本；计划写回＝并入本壳 W7 且在 REQ-190 壳把 W2/W3 标为执行批。用户裁定「模拟新链路」的领域/课程方案**复用上一轮已确认的** `math-research.json` + 14 份 course JSON（不重新梳理），缺书「只标在导入清单、不改 course JSON」。范围＝163 本全量（34 `reuse_markdown` + 1 `reuse_scan_pdf` + 128 `copy_pdf`），先跑 3~5 本样本门；转换本批只做 DjVu，其他格式预留扩展位。W0 产物：`tmp/tool/curriculum/import-manifest.json` / `import-manifest.md`，163/163 ready、missing 0、目标路径与源路径均唯一，零 dataset/DB 写入。清理脚本为 W3 库写前置条件，未完成不得写库。用户同日进一步裁定：领域—课程体系必须**先在 qed 库经 8901 接口新建**（本轮首跑由脚本直建领域/课程/教程，已用清理脚本按账本完整回退，不视为合规样本），然后才导入书籍；书籍行仍由脚本按清单写库。用户续令进一步细化：先建数学（研究）的具体教程——**只导入已写 intro（接口要求 ≥100 字）的教程**，14 条达标；其余空 intro 教程不进库、不编造，结构留在 JSON 正本；教程导入后才按流程用脚本批量导书。

- **2026-12-10 执行与验收取证**：领域/课程 ID 冲突裁决＝研究域偏微分方程改用独立 `partial_differential_equations_research`（同步改 `math-research.json`、课程文件名、`math-placement-vocabulary.json`；math-advanced 同名课程不变）。经 8901 接口建 `math-research` 领域 + 14 门课程；只导入 14 条 intro≥100 字的教程，其余空 intro 不进库、不编造；教程接口带出 21 本书行，其 `course_id` 由脚本补齐。脚本按清单落盘 163 文件（34 md + 129 pdf）并建齐 163 书行，`holding=owned`、内容身份三列齐全；接口另生成 9 份 `raw/math-research/<course>/tutorials.json`（REQ-078 知识正本例外）。`verify_import.py` 最终读数：`manifest=163 files_on_disk=172 db_books=163 extra_files=0 problems=0`。清理账本四份（课程系统/教程/样本/全量）均可用 `cleanup_import.py` 按账本回退。

- **2026-12-10 链路修复批（用户三条反馈驱动）**：用户指出 ① 界面只见「教程1：Algebra 2e」而目录有 10 本；② 教程名应中文化、language 识别错误（代数几何全英文却标 zh）；③ 脚本与系统配合有问题。
  - **根因**：脚本只建书行不建 refs ⇒ 142 本成孤儿书；8901 教程接口 `intro ≥100 字` 硬校验挡住 101 条空 intro 教程 ⇒ 5 门课 0 教程；`language` 一律写死 `zh`。
  - **裁决**：接口硬校验保留但门槛 100→20 字（用户原话「调整成≥20字即可」）；教程名「中文译名 + 原书名并列」；language 按实测 CJK 占比回填。
  - **代码改动**：`application/knowledge_import.py:_INTRO_MIN` 100→20、`api/main.py:1814` 同步 20；`tests/test_knowledge_import.py` 同步断言并新增两条守护（20~99 字必须接受、<20 必须拒）。定向 `pytest tests/test_knowledge_import.py -q` **47 passed**；8901 经 8900 `POST /services/tracker/restart` 重启生效。
  - **数据修复**：101 条空 intro 按「正式/常用译名」准则撰写并写入正本（长度 51–166 字）；49 条英文教程名改「中文译名（原书名）」；language 按 CJK 占比回填（zh 102 / en 61，JSON 60 处 + 库 162 行）。全量教程重导入 136 条，`PATCH /knowledge/{id}` 同步 49 条名称。
  - **验收读数**：`verify_all.py` ＝ 14 门课全部 `孤儿=0`、`problems=0`；`教程=165 书=163 空语言=0`（165 含 math-advanced 域既有 15 条，本域实为 150）。代数课程 10 教程 / 10 书 / 10 文件三者一致。

- **2026-12-13 核心开发完成确认与两条路径真机验证（用户授权收尾）**：用户确认「REQ-196 整体任务已完成核心开发」，据此本壳标注阶段＝核心开发完成（状态字段仍为 In Progress，待 demo 门人工验收后按 Achieved 关闭）。证据：
  - **上传腿修复**：`axiom push` 旧字节上传端点 404 已修复（Tracker BUG-009 / 根 BUGFIX-066），交付链迁共享数据根口径（`books/sync` + 显式 `--parse` 才提交 parse-job，默认不解析边界保持）；Tracker 全量 884 passed/1 skipped、文档守护 24 passed、ruff clean。
  - **路径 B（已有整理）全链跑通**：经 8901 接口建领域→课程→教程、人工导入 PDF（书行 `decided+downloaded+owned`，即 QED-076 两列口径的「已完成」）→ `axiom push` 新链 `synced=1` → 8902 `af_books` 落行；前后端状态展示与跨项目契约同步。
  - **路径 A（普通探索）前半段跑通**：本地 Qwen4-35B 经 8900 网关真实生成，领域探索 + 课程清单（`domain_explore`/`domain_explore_courses` 两任务 succeeded，15 门课程落库）+ `confirm-knowledge` applied=15；后半段课程探索生成教程→下载被 QED-086 在途改造（课程 dry-run 300s 超时、course_id 口径、`qed_llm_calls.model` 列 1406）阻断，已按路径分记入 [QED-086 联调清单](../../../../QED-Tracker/docs/plans/2026-09-28-exploration-pipeline-local.md)，不属本壳核心开发范围、非本轮上传腿修复引入。
  - **环境收尾**：两个 `.env` 已回切 qed / `dataset`；qed_test 业务表清空、`tmp/qed-test-data` 删除；8900 四服务 online、当前库 qed。验证后完成，未改子项目 git。
  - **状态边界**：核心开发完成 ≠ 整行关闭；S1 demo 门仍待用户人工验收，REQ-182 独立壳、REQ-190 独立壳不随本壳隐式关闭。

- **2026-12-16 收尾（用户裁决「那么就确认 REQ-196 收口，将确认方案在 design/ 设计文档中更新至最新，然后收尾」）**：demo 门人工验收通过，S1–S4 逐条核账达成，按 Achieved 关闭，壳 Retain 归档 `history/plans/2026-11/`。
  - **S1 demo 门**＝经用户授权的一批资料端到端走通：12-10 执行批 163 本落盘+登记（`verify_all.py` 14 门课孤儿=0／problems=0）、12-13 路径 B 全链 `axiom push synced=1` → 8902 `af_books` 落行、路径 A 领域／课程探索落地，人工验收于本轮闭合。
  - **S2 LLM 建议与确定性写入分离**＝W2 冻结口径（LLM 只给可审阅建议、确定性服务负责写入、人工可修正、重复/冲突有明确处理）已随 REQ-208 字段重写与 W7 执行批落地；QED-Tracker 侧建议扩边按其自身治理与回执承接，不写成本行未达成项。
  - **S3 通用服务写入**＝163 文件经清单落 `dataset/raw/math-research/<course_id>/`，写入/校验/哈希/去重经通用服务，内容身份三列齐全、空语言=0。
  - **S4 消费契约与独立性**＝W4 三份根侧契约（归位/覆盖/筛选）本轮经用户确认转正；`axiom push` 上传腿与 8902 交付链真机回归、8900/8903 消费面同步；沿用既有领域—课程—教程目录，未新增学习方略或课程分析模型。
  - **design 同步**＝`docs/design/placement-coverage-screening-contract.md` 确认状态「暂定」→「已确认」、实现状态 `Not Started` → `Verified`，`docs/design/index.md` 同步；三契约继续作为权威根侧事实源。
  - **门禁实测（本日）**＝全量 `pytest tests -q` **5 failed / 1223 passed**；契约 `pytest tests/contract -q` **4 failed / 138 passed**；`ruff check backend tests` **All checks passed**。5 条红全为存量且与本行无关：4 条契约存量（StatusBadge 过程编号、code-map 未映射模块、ADR 0039 断链、两份 REQ-192 计划无 todo 镜像）＋1 条 2026-12-16 模型档位漂移（`test_manifest_serve_matches_64k_profile_no_drift`，manifest active=128k vs 期望 64k）。本行零新增失败。
  - **不隐式关闭**＝REQ-182、REQ-206、REQ-208 按各自成功标准独立收尾；本行关闭不替代其子任务。
  - **零 git 写操作**。

## 验证与验收

- demo 阶段：文件写入、校验、哈希与去重经过通用服务，样本经用户授权；LLM 建议与确定性事实写入分开留痕。
- 子项目验收在 QED-Tracker／Axiom-Flow 仓库进行；根侧只验消费契约，不把根侧门禁冒充子项目门禁。
- REQ-196 按自身判据验收；REQ-182 与 REQ-190 不随本壳隐式关闭。

## 回滚

当前无文件、数据库或子项目代码变更。批量导入实施前先做可回滚登记与样本清单；文档回滚须获用户授权，不使用会覆盖并行工作的 git 恢复命令。

## 关闭与归档

REQ-196 行内 S 条目全部达成且用户确认批量整理 demo 后，按 Achieved 关闭；壳 Retain 归档。REQ-182 与 REQ-190 按各自成功标准独立关闭。

**2026-12-16 执行结论**：用户已确认收口，按 **Achieved** 关闭；本壳 Retain 归档至 `history/plans/2026-11/`。REQ-182、REQ-190 已按各自结果独立关闭（REQ-190 Partial）；REQ-206、REQ-208 仍在册，按自身判据独立收尾，不随本壳关闭。**后继归属**：用户同日裁决新建 REQ-217「Tracker 后续优化」作为 REQ-182／REQ-206／REQ-208 的唯一父锚（各自 S 判据逐字保值），本壳不再承担父任务角色，仅作历史事实源保留。
