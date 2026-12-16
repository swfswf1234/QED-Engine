# 计划索引

状态：Current
最后更新：2026-12-15

本目录保存对应**进行中任务的讨论与计划**（不确定文档，ADR 0010）；待评审设计随计划承载，
确定后按 [ADR 0011](../history/adr/v0.1/0011-pending-design-location.md) 迁入 `design/` 或合并固定文档。
完成后归档（`../history/plans/<year-month>/`）。文档分类与元数据规则见
[文档治理规范](../standards/doc-governance.md)。

## 目录边界

- 本索引只解释目录边界并链接任务台账，不维护第二张计划状态表。
- 活跃计划状态与任务清单见[任务台账](../trackers/todo.md)；关闭计划在事实
  同步且 Git 锚点有效后删除，或按归档规则进入 `../history/plans/<year-month>/`。

## 活跃计划

状态与任务清单只以[任务台账](../trackers/todo.md)为准，本索引不维护第二张状态表。

### 主要轮（导航分组）

- **前端 UI 显示轮**：收纳前端整体原型、主界面与后台 UI、响应与缓冲优化等核心任务；具体页面切片进普通任务轮。
- **管理台控制&模型优化轮**：收纳服务启停、状态与资源监控、模型能力、本地模型稳定性等核心任务。
- **QED-Tracker 持续优化轮**：收纳已有书籍、论文与网上资源的获取、整理、筛选和登记等核心任务。
- **Axiom-Flow 持续优化轮**：收纳文档解析、知识库、解析后的文档渲染等核心任务。

### 普通任务轮

QED-Engine 端有明确结束目标的普通任务、修复任务与跨项目支持任务逐行回指唯一父任务；进行中与待验收合计不超过五枚。具体任务、状态和计划链接只以[任务台账](../trackers/todo.md)为准。

### 长期任务

- **AI 开发指引优化（REQ-062）**：沉淀配合 AI 开发的有效约定、技能与经验。
- **文档优化（REQ-050）**：文档结构、历史与临时产物治理、代码架构审核、治理规范与 ADR 整理。
- **本地模型优化（REQ-100）**：模型接入与更新、性能、资源利用率和参数标定。

任务类别、唯一父任务、长期单表与执行槽口径见[任务生命周期](../standards/task-lifecycle.md)「任务实体与功能归属」；本索引不复述。

## 已归档计划（2026-12）
- [领域—课程体系梳理与评估标准（domain-course-taxonomy-curation）](../history/plans/2026-12/2026-12-02-domain-course-taxonomy-curation.md)（REQ-202，Achieved 2026-12-03，归档 2026-12）——两套领域—课程体系、交叉映射与归位契约，产出 `math-advanced.json`/`math-research.json` 等正本，Retain 归档
- [检索结果评分与检索优化（retrieval-scoring-and-optimization）](../history/plans/2026-12/2026-12-09-retrieval-scoring-and-optimization.md)（REQ-210，Achieved 2026-12-14，归档 2026-12）——评分框架、探索流程与来源裁决分别并入检索线三份文档，来源评分规则挂 QED-090 长期任务，Retain 归档
- [检索评估库与第三轮优化（retrieval-evaluation-library-and-round3-optimization）](../history/plans/2026-12/2026-12-11-retrieval-evaluation-library-and-round3-optimization.md)（REQ-212，Partial 2026-12-12，归档 2026-12）——11 案例评分、九层权威性与六表评级成文，O1–O8 已由 REQ-213 落进生产；W9 复评均分 7.91 未达线，评估库改造为 REQ-215 承接，Retain 归档
- [本地文字模型筛选与参数实测参考（local-model-selection-benchmark）](../history/plans/2026-12/2026-11-17-local-model-selection-benchmark.md)（REQ-174，Achieved 2026-12-06，归档 2026-12）——三款本地模型受控实测选型，定 Qwen4-35B-A3B 为默认，9B/GSQ 退役，Retain 归档

## 已归档计划（2026-11）
- [手动批量上传与自动梳理（v11-tracker-continuous-optimization）](../history/plans/2026-11/2026-11-25-v11-tracker-continuous-optimization.md)（REQ-196，Achieved 2026-12-16，归档 2026-11）——163 本执行批落盘登记、两条路径真机跑通、三份根侧消费契约确认转正，design 契约状态升 Verified/已确认，Retain 归档
- [共享可信术语检索（implementation-shared-definition-retrieval）](../history/plans/2026-11/2026-11-17-implementation-shared-definition-retrieval.md)（REQ-175，Achieved 2026-12-15，归档 2026-11）——8900 确定性 HTTP 取证、有界 HTTPS、证据/缓存/预算与子仓降级边界，W4 新逻辑移交 REQ-214/215/216，Retain 归档
- [资料格式统一（已有资料类型清单·PDF 归一·双文档类型）（req190-resource-format-unification）](../history/plans/2026-11/2026-11-26-req190-resource-format-unification.md)（REQ-190，Partial 2026-12-13，归档 2026-11）——四格式清单/归一/双类型分流达成，8903 富文本直显与 D 类真实批量转换未完成；核心改造落 dataset-conventions.md
- [REQ-099 欠账回收·structure 透传与逐条回执（req099-structure-passthrough-debt）](../history/plans/2026-11/2026-11-25-req099-structure-passthrough-debt.md)（REQ-181，Achieved 2026-12-01，归档 2026-11）——8900 structure 透传与逐条回执落地，8903 真机 bbox 判据先红后绿
- [功能任务模型重构与 8900 目标边界对齐（functional-task-model-restructure）](../history/plans/2026-11/2026-11-26-functional-task-model-restructure.md)（REQ-184，Achieved 2026-12-01，归档 2026-11）——五类任务模型、长期单表与跨项目本地收口落地
- [学习序列单读源：撤销书目层回落课程层（req201-kp-plane-single-read-source）](../history/plans/2026-11/2026-11-29-req201-kp-plane-single-read-source.md)（REQ-201，Achieved 2026-12-01，归档 2026-11）——书目层空即空序列、不回落课程层，带守护用例
- [trackers/goals 事实源收敛（req199-tracker-goals-convergence）](../history/plans/2026-11/2026-11-28-req199-tracker-goals-convergence.md)（REQ-199，Achieved 2026-11-28，归档 2026-11）——todo／completed／project-status／goals 各归唯一事实源，roadmap 退役
- [goals 文档标准与四服务目标稿（goals-document-contract-and-service-goals）](../history/plans/2026-11/2026-11-26-goals-document-contract-and-service-goals.md)（REQ-191，Achieved 2026-11-28，归档 2026-11）——goals 契约迁 design，standards 收敛 7＋index
- [v1.1 指南文档梳理与台账/goals 提案（v11-guide-documentation-survey）](../history/plans/2026-11/2026-11-25-v11-guide-documentation-survey.md)（REQ-183，Achieved 2026-11-28，归档 2026-11）——四服务现状与 v1.1 冲突盘点成文，台账/goals 提案
- [DSH 约定固化与审核姿态（dsh-conventions-and-approval-posture）](../history/plans/2026-11/2026-11-25-dsh-conventions-and-approval-posture.md)（REQ-180，Achieved 2026-11-27，归档 2026-11）——机器级约定卡与全局技能落位，ADR 0031 由 0037 取代
- [学习设计轮·主链路（课程注册·链路编译·判分推进）（learning-design-mainline）](../history/plans/2026-11/2026-09-22-learning-design-mainline.md)（ARCH-027，Partial 2026-11-25，归档 2026-11）——主链路四段终态，M3 本地模型冒烟未跑记 Partial
- [习题集梳理缺口回流文档下载管理（exercise-gap-feedback-to-downloads）](../history/plans/2026-11/2026-11-14-exercise-gap-feedback-to-downloads.md)（REQ-173，Not Applicable 2026-11-25，归档 2026-11）——缺口回流需求被习题链实质覆盖，从未开工
- [（请求：Axiom-Flow）解析页区域驱动重解析与块结构编辑（parsing-region-edit-request）](../history/plans/2026-11/2026-09-26-req098-parsing-region-edit-typography-axiom-flow-request.md)（REQ-099，Partial 2026-11-25，归档 2026-11）——区域重编请求部分达成，欠账另立 REQ-181
- [文档知识生产线集群总纲（doc-knowledge-cluster-master-outline）](../history/plans/2026-11/2026-10-20-doc-knowledge-cluster-master-outline.md)（REQ-131，Not Applicable 2026-11-23，归档 2026-11）——集群三成员全部终态，总纲整合对象消失
- [（请求：Axiom-Flow）习题集目录腿缺陷修复与整段抄录提速(af-exercise-outline-leg-fix-and-stream-request)](../history/plans/2026-11/2026-11-13-af-exercise-outline-leg-fix-and-stream-request.md)（REQ-172，Not Applicable 2026-11-23，归档 2026-11）——目录腿修复被教材复用链取代，触发场景消失
- [（请求：Axiom-Flow）习题切分四条缺陷修复・图片 URL 与解答边界（af-exercise-split-and-image-url-request）](../history/plans/2026-11/2026-11-22-af-exercise-split-and-image-url-request.md)（REQ-179，Achieved 2026-11-24，归档 2026-11）——AF 四缺陷与图片 URL 修复全落地，b17 全本重跑验证
- [习题集内容梳理・可用性红黄门与确认入库（exercise-content-curation-gate）](../history/plans/2026-11/2026-11-13-exercise-content-curation-gate.md)（REQ-171，Not Applicable 2026-11-22，归档 2026-11）——红黄门与确认链被 REQ-177/178 整体取代
- [（请求：Axiom-Flow）习题集目录套级匹配与一层章（af-exercise-outline-set-matching-request）](../history/plans/2026-11/2026-11-13-af-exercise-outline-set-matching-request.md)（REQ-170，Achieved 2026-11-22，归档 2026-11）——AF 套级匹配与一层章落地，b07 新批在册
- [（请求：Axiom-Flow）习题集三阶段链路・配套 80% 门与审核三态（af-exercise-three-stage-pipeline-request）](../history/plans/2026-11/2026-11-17-af-exercise-three-stage-pipeline-request.md)（REQ-178，Achieved 2026-11-22，归档 2026-11）——80% 门与审核三态落地，b07 895 题带读数
- [习题集目录・套级匹配与一层章（exercise-outline-set-matching）](../history/plans/2026-11/2026-11-13-exercise-outline-set-matching.md)（REQ-169，Achieved 2026-11-22，归档 2026-11）——套级匹配＋一层章落地，全局解答证据门同批生效
- [习题梳理与课后练习全链・根表同步与重梳理粒度（exercise-curation-and-practice-chain）](../history/plans/2026-11/2026-11-13-exercise-curation-and-practice-chain.md)（REQ-168，Achieved 2026-11-22，归档 2026-11）——习题梳理→题包→根库→课后练习全链打通，b07 521 题入库
- [学习中心·课后练习面按领域与实际学习进度重组轮（practice-by-domain-and-progress）](../history/plans/2026-11/2026-10-18-practice-by-domain-and-progress.md)（REQ-130，Partial 2026-11-22，归档 2026-11）——S2 达成，S3/S4 部分达成，S1 未做
- [课后练习与梳理习题打通・习题—知识点归档与答案配对（practice-exercise-kp-association）](../history/plans/2026-11/2026-11-01-practice-exercise-kp-association.md)（REQ-146，Not Applicable 2026-11-22，归档 2026-11）——配对链被取代未开工，KA-46 成果保留在册
- [8900 书目同步补 roles 键・AF 种类分流的前置（sync-books-roles-key）](../history/plans/2026-11/2026-11-06-sync-books-roles-key.md)（REQ-157，Achieved 2026-11-14，归档 2026-11）——书目同步补 roles 键，证据见 completed.md
- [（请求：Axiom-Flow）部分解析版本读面可见与补页跑通（af-partial-version-read-face-request）](../history/plans/2026-11/2026-11-07-af-partial-version-read-face-request.md)（REQ-160，Achieved 2026-11-14，归档 2026-11）——部分解析版本读面可见与补页跑通，证据见 completed.md
- [知识点双平面·书目层与课程层标准脉络（kp-two-plane-book-course-catalog）](../history/plans/2026-11/2026-11-12-kp-two-plane-book-course-catalog.md)（REQ-165，Achieved 2026-11-14，归档 2026-11）——双平面书目层／课程层标准脉络，证据见 completed.md
- [合并梳理弹窗放大与引导式提示词（kp-merge-modal-and-guided-prompt）](../history/plans/2026-11/2026-11-13-kp-merge-modal-and-guided-prompt.md)（REQ-166，Achieved 2026-11-14，归档 2026-11）——合并梳理弹窗放大与引导式提示词，证据见 completed.md
- [共享知识点表课程级归并与知识探索去书化（kp-course-level-merge-and-explore-source）](../history/plans/2026-11/2026-11-01-kp-course-level-merge-and-explore-source.md)（REQ-145，Achieved 2026-11-14，归档 2026-11）——课程级归并与知识探索去书化，证据见 completed.md
- [知识点梳理模块 Axiom-Flow 承接请求（分析模块条文·写者与端点三面，归知识点梳理段）（kp-review-af-request）](../history/plans/2026-11/2026-10-23-kp-review-af-request.md)（REQ-139，Partial 2026-11-14，归档 2026-11）——AF 承接梳理三面请求，部分达成，证据见 completed.md
- [目录生成腿落地与梳理屏一键总结／详解（kp-generation-leg-and-one-click-summary）](../history/plans/2026-11/2026-10-26-kp-generation-leg-and-one-click-summary.md)（REQ-143，Partial 2026-11-14，归档 2026-11）——目录生成腿与一键总结／详解，部分达成
- [知识点梳理屏前端与 8900 梳理透传（kp-review-screen-and-kp-passthrough）](../history/plans/2026-11/2026-10-24-kp-review-screen-and-kp-passthrough.md)（REQ-141，Partial 2026-11-14，归档 2026-11）——梳理屏前端与 8900 透传，部分达成
- [梳理屏书级四态与习题集匹配目录／习题解析（kp-four-state-and-exercise-book-flow）](../history/plans/2026-11/2026-11-10-kp-four-state-and-exercise-book-flow.md)（REQ-161，Partial 2026-11-14，归档 2026-11）——书级四态与习题集匹配目录，部分达成
- [知识点合并梳理·标准本目录与 LLM 增改删（kp-course-merge-standard-and-llm-curation）](../history/plans/2026-11/2026-11-10-kp-course-merge-standard-and-llm-curation.md)（REQ-162，Partial 2026-11-14，归档 2026-11）——标准本目录与 LLM 增改删，部分达成
- [梳理→学习链路内容面与序列对账补强（review-to-learn-content-and-reconcile）](../history/plans/2026-11/2026-11-02-review-to-learn-content-and-reconcile.md)（REQ-150，Partial 2026-11-14，归档 2026-11）——内容面与序列对账补强，部分达成
- [管理台文档解析渲染与知识点梳理两屏核心流程核查与实施设计（admin-render-and-kp-review-workspace）](../history/plans/2026-11/2026-10-23-admin-render-and-kp-review-workspace.md)（REQ-138，Partial 2026-11-14，归档 2026-11）——两屏核查与实施设计，部分达成
- [知识点四分类生产与搬运链・质性门可生效（kp-type-production-and-carry-chain）](../history/plans/2026-11/2026-11-03-kp-type-production-and-carry-chain.md)（REQ-152，Not Applicable 2026-11-14，归档 2026-11）——四分类生产与搬运链未实施关闭
- [知识点梳理六段・整本真机验收合并行（kp-wholebook-real-machine-acceptance）](../history/plans/2026-11/2026-11-07-kp-wholebook-real-machine-acceptance.md)（REQ-159，Not Applicable 2026-11-14，归档 2026-11）——整本真机验收合并行未实施关闭
- [文档解析管理·版式模式改判为几何复刻（parsing-layout-geometry-replica）](../history/plans/2026-11/2026-10-24-parsing-layout-geometry-replica.md)（REQ-140，Not Applicable 2026-11-14，归档 2026-11）——版式模式改判几何复刻未实施关闭
- [（请求：Axiom-Flow）目录行层级与身份确定性后置＋既有行改判腿（af-toc-shape-postpass-and-rejudge-request）](../history/plans/2026-11/2026-11-12-af-toc-shape-postpass-and-rejudge-request.md)（REQ-164，Not Applicable 2026-11-14，归档 2026-11）——目录行层级后置请求未实施关闭
- [（请求：Axiom-Flow）课程级章总结与导读生成腿（af-merge-chapter-text-generation-request）](../history/plans/2026-11/2026-11-10-af-merge-chapter-text-generation-request.md)（REQ-163，Not Applicable 2026-11-14，归档 2026-11）——章总结生成腿请求未实施关闭
- [学习设计轮 M4·知识探索（问答与召回消费面，后置）（knowledge-exploration）](../history/plans/2026-11/2026-09-23-knowledge-exploration.md)（ARCH-027-M4，Not Applicable 2026-11-14，归档 2026-11）——知识探索问答消费面后置关闭
- [学习面只读共享表与数据根（learn-face-shared-table-and-data-root）](../history/plans/2026-11/2026-11-13-learn-face-shared-table-and-data-root.md)（REQ-167，Achieved 2026-11-13，归档 2026-11）——学习面只读共享表与数据根，AF 停机六腿 200 验证
- [知识点梳理模块总任务・链路断点定档与逐段承载（kp-curation-module-master-task）](../history/plans/2026-11/2026-11-03-kp-curation-module-master-task.md)（REQ-151，Achieved 2026-11-10，归档 2026-11）——梳理模块断链逐段归位，六段承载在册
- [块类型人工标注通路、页域几何识别与 Axiom-Flow 取材回放（block-label-and-furniture-identification）](../history/plans/2026-11/2026-10-26-block-label-and-furniture-identification.md)（REQ-142，Achieved 2026-11-07，归档 2026-11）——块类型人工标注与页域几何识别落地
- [课程学习面接梳理成品・最简核心阅读闭环（learn-course-clean-reading-core）](../history/plans/2026-11/2026-10-30-learn-course-clean-reading-core.md)（REQ-144，Achieved 2026-11-07，归档 2026-11）——纯净阅读闭环最简核心，demo 门真机走通
- [目录腿容错回定位与「名以正文为准」・两本书梳理跑通（kp-toc-tolerant-relocate-and-body-name）](../history/plans/2026-11/2026-11-06-kp-toc-tolerant-relocate-and-body-name.md)（REQ-153，Partial 2026-11-07，归档 2026-11）——容错回定位 b05 跑通，b07 腿未跑记 Partial
- [学习设计轮 M3·本地模型适配层（local-model-adaptation）](../history/plans/2026-11/2026-09-23-local-model-adaptation.md)（ARCH-027-M3，Partial 2026-11-07，归档 2026-11）——适配层两项落地，真机冒烟移交 REQ-159
- [习题集梳理面·第二种类书的题目与解答（exercise-book-curation-face）](../history/plans/2026-11/2026-11-06-exercise-book-curation-face.md)（REQ-158，Achieved 2026-11-07，归档 2026-11）——梳理屏接第二种类书，题面／解答／状态三值落地
- [知识点人工确认位落共享主表・「已确认」口径落真（kp-human-confirm-column）](../history/plans/2026-11/2026-11-02-kp-human-confirm-column.md)（REQ-148，Achieved 2026-11-06，归档 2026-11）——确认位落共享主表 confirm_state，三通路置位
- [文档分析处理模块设计稿（doc-analysis-processing）](../history/plans/2026-11/2026-10-15-doc-analysis-processing.md)（REQ-116，Not Applicable 2026-11-06，归档 2026-11）——独立分析处理屏作废，四职责归既有在册行
- [书级三态着色与整本完成判据・工作区派生读数（kp-book-stage-coloring-af-derived-read）](../history/plans/2026-11/2026-11-06-kp-book-stage-coloring-af-derived-read.md)（REQ-156，Achieved 2026-11-06，归档 2026-11）——书级三态着色与完成判据读时派生落地
- [知识探索全局可信・整理度上屏与读量如实（kp-explore-coverage-and-read-truth）](../history/plans/2026-11/2026-11-01-kp-explore-coverage-and-read-truth.md)（REQ-147，Achieved 2026-11-03，归档 2026-11）——整理度上屏与 truncated 如实，人工验收通过
- [习题不入知识点序列・两级闸（exercise-out-of-kp-sequence）](../history/plans/2026-11/2026-11-02-exercise-out-of-kp-sequence.md)（REQ-149，Achieved 2026-11-03，归档 2026-11）——习题不入序列两级闸落地，复跑幂等

## 已归档计划（2026-10）
- [Axiom-Flow 专用表族架构梳理与知识点梳理承载设计稿（af-table-architecture-design）](../history/plans/2026-10/2026-10-21-af-table-architecture-design.md)（REQ-134，Achieved（移交型）2026-10-24，归档 2026-10）——表族架构设计稿，逐列正本移交对方 PLAN-024，壳退为指针
- [（请求：QED-Tracker）论文链路领域/课程 scope 化与书本化采纳（paper-scope-books-adoption-request）](../history/plans/2026-10/2026-09-30-req101-paper-scope-books-adoption-request.md)（REQ-101，Achieved 2026-10-24，归档 2026-10）——论文链路 scope 化采纳达成，「论文没有默认桶」口径成文
- [af_ 表族重构综合请求·Axiom-Flow 承接（整合 REQ-123／129／133／135）（af-family-rebuild-consolidated-request）](../history/plans/2026-10/2026-10-21-af-family-rebuild-consolidated-request.md)（REQ-136，Achieved 2026-10-24，归档 2026-10）——AF 表族档 B 整族重建执行，四张 af 表定档旧表零存活
- [教材级「简介／面向对象」两列落 qt_books 跨项目请求稿·QED-Tracker 承接（book-intro-audience-tracker-request）](../history/plans/2026-10/2026-10-16-book-intro-audience-tracker-request.md)（REQ-121，Achieved 2026-10-24，归档 2026-10）——qt_books.meta.intro 单键落地零 ALTER，audience 推后
- [共享表 `qed_domain`／`qed_course` 形状定档跨项目请求稿·QED-Tracker 承接（shared-tables-tracker-request）](../history/plans/2026-10/2026-10-16-shared-tables-tracker-request.md)（REQ-119，Partial 2026-10-23（2026-11-18 改判），归档 2026-10）——共享表形状定档请求，R5 经裁决取消、双仓同批作废
- [`qe_*` 族表名定档去 `learn_` 段与逐表重构梳理轮（qe-family-rename-and-refactor）](../history/plans/2026-10/2026-10-21-qe-family-rename-and-refactor.md)（REQ-132，Achieved 2026-10-23，归档 2026-10）——qe_ 族表名定档，ADR 0026 改判后三张兑现
- [根私有表前缀定档 qe_ 去 learn_ 段与共享库总纲四段式重排（root-private-prefix-and-four-part-design）](../history/plans/2026-10/2026-10-16-root-private-prefix-and-four-part-design.md)（REQ-120，Achieved 2026-10-23，归档 2026-10）——根私有表前缀定档与共享库总纲四段式重排
- [v1.0 根私有表族定档为三张与库内重建（v1-root-table-family-freeze）](../history/plans/2026-10/2026-10-21-v1-root-table-family-freeze.md)（REQ-137，Achieved 2026-10-22，归档 2026-10）——根私有表七张定三张，qed_test 重建与 8900/8903 原子切换
- [af_books 书级三列回写与跨库分叉归一跨项目请求稿（Axiom-Flow 承接）（af-books-parse-status-request）](../history/plans/2026-10/2026-10-17-af-books-parse-status-request.md)（REQ-123，Not Applicable 2026-10-21，归档 2026-10）——并入综合请求 REQ-136，Superseded 归档
- [af_ 表族结构梳理与迁移指针对齐跨项目请求稿（Axiom-Flow 承接）（af-family-table-refactor-request）](../history/plans/2026-10/2026-10-21-af-family-table-refactor-request.md)（REQ-133，Not Applicable 2026-10-21，归档 2026-10）——并入综合请求 REQ-136，判据原文留存
- [af_* 表族档 B 整族重建与知识点梳理两表跨项目请求稿（Axiom-Flow 承接）（af-family-rebuild-kp-tables-request）](../history/plans/2026-10/2026-10-21-af-family-rebuild-kp-tables-request.md)（REQ-135，Not Applicable 2026-10-21，归档 2026-10）——并入综合请求 REQ-136，档 B 必答事项留存
- [子仓库技能正本治理跨项目请求稿·QED-Tracker 承接（subproject-skills-canon-tracker-request）](../history/plans/2026-10/2026-10-17-subproject-skills-canon-tracker-request.md)（REQ-124，Achieved 2026-10-20，归档 2026-10）——Tracker 技能正本治理达成，对方会话自写回执
- [子仓库技能正本治理跨项目请求稿·Axiom-Flow 承接（subproject-skills-canon-af-request）](../history/plans/2026-10/2026-10-17-subproject-skills-canon-af-request.md)（REQ-125，Partial 2026-10-20，归档 2026-10）——AF 技能治理 R1/R2 达成，R3 骨架对齐未做
- [四张共享表字段定档与 meta 扩展槽轮（领域·课程·知识点·LLM 记录）（shared-tables-field-freeze）](../history/plans/2026-10/2026-10-15-shared-tables-field-freeze.md)（REQ-118，Achieved 2026-10-18，归档 2026-10）——四张共享表逐列定档与 meta JSON 扩展槽
- [开发流程演进轮（schema 重建档位·demo 门·范围锁死）（dev-process-evolution-round）](../history/plans/2026-10/2026-10-14-dev-process-evolution-round.md)（REQ-112，Achieved 2026-10-18，归档 2026-10）——三项流程裁决入标准正文，ADR 0024 立档
- [学习中心·课程学习面重设计轮（消费成品·与文档分析处理划界）（learn-course-study-redesign）](../history/plans/2026-10/2026-10-15-learn-course-study-redesign.md)（REQ-117，Achieved 2026-10-18，归档 2026-10）——课程学习面重设计，v2 本体晋升 learning-course-ui.md
- [学习中心三界面拆分与设计稿轮（原学习功能现状基座）（learning-center-current-state）](../history/plans/2026-10/2026-09-10-learning-center-current-state.md)（REQ-070-LEARN，Achieved 2026-10-18，归档 2026-10）——三界面设计层拆净，三份设计稿晋升 design/frontend/
- [数据库设计总纲升为三项目数据库总正本（共享四表与根私有七表逐列定义＋建表语句）（database-design-core-registry）](../history/plans/2026-10/2026-10-16-database-design-core-registry.md)（REQ-122，Achieved 2026-10-17，归档 2026-10）——数据库总纲升三项目总正本，21 表总览＋逐列 DDL
- [学习中心·课程学习界面设计稿（learning-course-ui）](../history/plans/2026-10/2026-10-11-learn-ui-course-study.md)（REQ-105，Achieved 2026-10-16，归档 2026-10）——课程学习界面设计稿，本体留改不晋升随壳归档
- [前端设计整合轮（frontend-design-consolidation）](../history/plans/2026-10/2026-10-15-frontend-design-consolidation.md)（REQ-115，Achieved 2026-10-15，归档 2026-10）——design/frontend/ 子目录建立，六份 UI 文档迁入
- [论文展示行与行内探索·根侧实现（paper-display-row-root-impl）](../history/plans/2026-10/2026-09-30-req102-paper-display-row-root-impl.md)（REQ-102，Achieved 2026-10-09，归档 2026-10）——论文展示行与行内探索根侧实现，真机端到端取证
- [学习设计轮 M1·学习面 UI 与渲染基线（learning-ui-rendering）](../history/plans/2026-10/2026-09-23-learning-ui-rendering.md)（ARCH-027-M1，Achieved 2026-10-09，归档 2026-10）——学习面书架与三栏工作台渲染基线真机跑通
- [学习设计轮 M2·练习与复习（practice-review）](../history/plans/2026-10/2026-09-23-practice-review.md)（ARCH-027-M2，Achieved 2026-10-09，归档 2026-10）——练习域三表八端点与间隔复习，课后练习真机全链
- [知识点体系与知识梳理星图（knowledge-point-star-map）](../history/plans/2026-10/2026-09-30-knowledge-point-star-map.md)（ARCH-027-M5，Achieved 2026-10-01，归档 2026-10）——知识点两表契约冻结与星图页落地
- [书籍目录知识点树与三栏学习工作台（toc-knowledge-tree-and-learn-workbench）](../history/plans/2026-10/2026-10-01-toc-knowledge-tree-and-learn-workbench.md)（ARCH-027-M6，Achieved 2026-10-05，归档 2026-10）——知识点树层级化与三栏工作台确认闭环
- [学习中心·课后练习独立面设计稿（learning-practice-ui）](../history/plans/2026-10/2026-10-11-learn-ui-practice.md)（REQ-106，Achieved 2026-10-14，归档 2026-10）——课后练习独立面上线，设计晋升 learning-practice-ui.md
- [文档下载管理·论文线合并设计与实施基准（paper-explore-ui-and-papers-column）](../history/plans/2026-10/2026-10-11-paper-explore-ui-and-papers-column.md)（REQ-107，Achieved 2026-10-14，归档 2026-10）——论文线单一执行基准，正文并入 downloads-ui／downloads-flow
- [文档下载管理·论文线界面实施（paper-ui-implementation）](../history/plans/2026-10/2026-10-11-paper-ui-implementation.md)（REQ-108，Achieved 2026-10-14，归档 2026-10）——论文线界面 I1~I7 落地，纯前端零新端点
- [文档下载管理·论文线界面第二轮迭代（paper-ui-iteration-2）](../history/plans/2026-10/2026-10-11-paper-ui-iteration-2.md)（REQ-109，Achieved 2026-10-14，归档 2026-10）——论文线第二轮 I8~I14 落地，四方向真实探索留证
- [学习中心·知识点探索课程层关系星图改造（learn-ui-course-star-graph）](../history/plans/2026-10/2026-10-14-learn-ui-course-star-graph.md)（REQ-111，Achieved 2026-10-15，归档 2026-10）——课程层星图发光圆点改造，真机 96 行取证
- [学习中心·知识点探索界面设计稿（learn-ui-knowledge-point-exploration）](../history/plans/2026-10/2026-10-11-learn-ui-knowledge-point-exploration.md)（REQ-104，Achieved 2026-10-15，归档 2026-10）——知识点探索设计稿实施并晋升
- [学习中心·知识点探索同页化与星图悬停叙述（learn-ui-knowledge-single-page）](../history/plans/2026-10/2026-10-11-learn-ui-knowledge-single-page.md)（REQ-110，Achieved 2026-10-15，归档 2026-10）——#/knowledge 单页两视图与悬停叙述
- [学习中心·知识点探索课程层大小知识点重设计（learn-ui-course-kp-boxmap）](../history/plans/2026-10/2026-10-15-learn-ui-course-kp-boxmap.md)（REQ-113，Achieved 2026-10-15，归档 2026-10）——课程层大小知识点重设计，真机 9 框／87 条目验收
- [学习中心·知识点摘要写入通道（learn-outline-summary-channel）](../history/plans/2026-10/2026-10-15-learn-outline-summary-channel.md)（REQ-114，Achieved 2026-10-15，归档 2026-10）——outline/point summary 写入通道开放

## 已归档计划（2026-09）
- [运行时产物与备份面规范化（logs/tmp/scripts/backups 落点收口）（runtime-artifact-placement-round）](../history/plans/2026-09/2026-09-29-runtime-artifact-placement-round.md)（ARCH-036，Achieved 2026-10-17，归档 2026-09）——运行时产物与备份面落点收口，ADR 0019＋契约守护
- [解析页框图编辑与版式重排版设计（parsing-region-edit-typography）](../history/plans/2026-09/2026-09-26-req098-parsing-region-edit-typography.md)（REQ-098，Achieved 2026-09-29，归档 2026-09）——框图工作台＋版式重排版＋顶栏重排落地
- [解析产物存储单一事实源优化（parsing-storage-single-truth）](../history/plans/2026-09/2026-09-26-parsing-storage-single-truth.md)（REQ-097，Achieved 2026-09-26，归档 2026-09）——解析产物存储单一事实源，AF PLAN-017 回执＋真机回归
- [本地模型启动参数配置（model-startup-params）](../history/plans/2026-09/2026-09-24-model-startup-params-round.md)（ARCH-033，Achieved 2026-09-24，归档 2026-09）——本地模型启动参数全链路生效，llamacpp 通道真做
- [管理台展示优化（admin-display-optimization）](../history/plans/2026-09/2026-09-24-req033-admin-display-optimization.md)（REQ-033，Completed 2026-09-24，归档 2026-09）——管理台五改验收收尾，GPU 提速与增量刷新落地
- [架构文档契约形态轮（architecture-contract-shape-round）](../history/plans/2026-09/2026-09-24-architecture-contract-shape-round.md)（ARCH-031，Achieved 2026-09-24，归档 2026-09）——架构文档契约形态收口，端点总表双向守护
- [存储链路规范化轮（storage-chain-governance-round）](../history/plans/2026-09/2026-09-24-storage-chain-governance-round.md)（ARCH-032，Achieved 2026-09-26，归档 2026-09）——存储链路规范化 W1~W8，ADR 0018 立档
- [跨项目契约总指引轮滚动记录（运行矩阵·契约演进·错误透传·归属指引）（cross-project-contract-guide-round）](../history/plans/2026-09/2026-09-24-cross-project-contract-guide-round.md)（ARCH-030，Achieved 2026-09-24，归档 2026-09）——契约总指引并入固定文档，8901/8902 只留能力面
- 设计文档结构契约轮（design-doc-structure-contract）（PLAN-053 / ARCH-029，Achieved 2026-09-24，归档 2026-09，Delete 移除）——规范正文并入 ADR 0017 与 doc-governance.md
- [文档解析管理·与 Axiom-Flow 交互全链路（parsing-flow）](../history/plans/2026-09/2026-09-14-parsing-management-axiom-flow-chain.md)（PLAN-044，Achieved 2026-09-23，归档 2026-09）——design/parsing-flow.md 独立晋升，af_* DDL 快照吸收
- [根仓库前端（8903）渲染优化滚动记录（web-ui-rendering-optimization）](../history/plans/2026-09/2026-09-22-web-ui-rendering-optimization.md)（PLAN-051 / ARCH-026，Not Applicable 2026-09-22，归档 2026-09）——渲染线并入学习设计轮，壳 Superseded
- [learning/ 类目退役改造计划（learning-retirement）](../history/plans/2026-09/2026-09-22-learning-retirement.md)（PLAN-052 / REQ-090，Achieved 2026-09-22，归档 2026-09）——docs/learning/ 类目整体退役，引用改道
- [b05 全本解析止血与根治轮（b05-fullbook-remediation）](../history/plans/2026-09/2026-09-21-arch020e-b05-fullbook-remediation.md)（PLAN-048 / ARCH-020-E，Completed 2026-09-22，归档 2026-09）——b05 全本解析止血，用户裁决部分验收收口
- [design 文档整合轮（design-docs-consolidation）](../history/plans/2026-09/2026-09-21-design-docs-consolidation.md)（PLAN-047，Achieved 2026-09-21，归档 2026-09）——design/ 13 份去过程化重写并晋升
- [模型注册表与三接口统一轮（llm-registry-unification）](../history/plans/2026-09/2026-09-16-llm-registry-unification.md)（PLAN-046 / ARCH-023，Achieved 2026-09-21，归档 2026-09）——registry/runtimes 与四段式 env 落地
- [解析界面单屏回调轮（parsing-sidebar-single-view）](../history/plans/2026-09/2026-09-20-parsing-sidebar-single-view.md)（ARCH-020-G，Achieved 2026-09-20，归档 2026-09）——单屏「左树纯选择＋右对照」定档
- [解析界面工作台重设计轮（parsing-workbench-redesign）](../history/plans/2026-09/2026-09-20-parsing-workbench-redesign.md)（ARCH-020-WB，Partial 2026-09-20，归档 2026-09）——两级界面形态被 G 轮裁决取代
- [解析界面展示优化轮（parsing-display-round）](../history/plans/2026-09/2026-09-20-parsing-display-round.md)（ARCH-020-UI，Achieved 2026-09-20，归档 2026-09）——大屏／A4 基准并入 parsing-ui
- [本地模型部署轮（local-model-deployment）](../history/plans/2026-09/2026-09-14-local-model-deployment.md)（PLAN-045，Achieved 2026-09-14，归档 2026-09）——MinerU 去模型化部署与 8900 集成
- [文档解析管理·前端设计（parsing-ui）](../history/plans/2026-09/2026-09-14-parsing-management-frontend-design.md)（PLAN-043，Achieved 2026-09-14，归档 2026-09）——解析前端设计晋升 design/parsing-ui.md
- [本地模型管理整理轮（local-model-management-reorg）](../history/plans/2026-09/2026-09-14-local-model-management-reorg.md)（PLAN-042，Achieved 2026-09-14，归档 2026-09）——Qwen 切 llama.cpp 与槽位目录落地
- [文档解析管理界面优化（ARCH-020 前端部分）](../history/plans/2026-09/2026-09-14-arch020-parsing-ui-redesign.md)（Superseded 2026-09-14，归档 2026-09）——随 ARCH-020 重构归档，内容并入 design/parsing-ui.md
- [文档解析管理现状（Parsing）](../history/plans/2026-09/2026-09-10-parsing-management-current-state.md)（REQ-070-PARS，Achieved 2026-09-14，归档 2026-09）——现状并入 parsing-ui 与 PLAN-044 后退役
- [REQ-032 meta/ JSON 退役计划](../history/plans/2026-09/2026-09-01-req032-meta-json-retirement.md)（REQ-032，已归档，归档 2026-09）——Phase 1+2 完成，Phase 3 暂缓
- [文档探索+下载全流程计划（exploration-download-flow）](../history/plans/2026-09/2026-08-27-exploration-download-flow.md)（PLAN-022，Achieved 2026-09-11，归档 2026-09）——探索下载全流程，事实源迁 downloads-flow
- [文档下载管理页面交互规范（downloads-interaction-spec）](../history/plans/2026-09/2026-09-10-downloads-interaction-spec.md)（PLAN-037，Achieved 2026-09-11，归档 2026-09）——下载管理交互规范与确认下载链路落地
- [文档下载管理全链路文档对齐轮（downloads-doc-alignment）](../history/plans/2026-09/2026-09-11-downloads-doc-alignment.md)（PLAN-038，Achieved 2026-09-11，归档 2026-09）——领域／课程／书籍状态口径统一
- [统一上传与书目详情界面优化（unified-upload-book-detail）](../history/plans/2026-09/2026-09-11-unified-upload-book-detail.md)（PLAN-039，Achieved 2026-09-11，归档 2026-09）——multipart 上传与书目详情重设计
- [8900 书籍路由集对齐（book-route-alignment）](../history/plans/2026-09/2026-09-11-book-route-alignment.md)（PLAN-040，Achieved 2026-09-11，归档 2026-09）——8900 书籍路由集对齐 201 契约
- [领域探索阶段修正与第二轮主线收尾（arch019-stage-fixes-closeout）](../history/plans/2026-09/2026-09-11-arch019-stage-fixes-closeout.md)（PLAN-041，Achieved 2026-09-11，归档 2026-09）——领域探索修正与第二轮主线收尾
- [联调问题解决清单（QED-Engine ↔ QED-Tracker）](../history/plans/2026-09/2026-09-08-integration-issues-checklist.md)（REQ-068-PLAN，Achieved 2026-09-11，归档 2026-09）——联调 ISSUE-001~008 全部 Closed
- 根开发指南重整（dev-guide-rework）（REQ-072 关闭，Delete 判定，归档 2026-09）——事实并入 docs/guides/ 三份指南
- Agent 开发流程规范体系（agent-doc-governance）（REQ-071 关闭，Delete 判定，归档 2026-09）——事实并入 standards 两份、AGENTS.md 骨架与 ADR 0013
- [课程详情弹窗状态机优化（course-detail-state-machine）](../history/plans/2026-09/2026-09-09-course-detail-state-machine.md)（PLAN-035，已归档，归档 2026-09）——合并入 PLAN-037 交互规范
- [书目详情"确认下载"链路重构（book-detail-download-flow）](../history/plans/2026-09/2026-09-09-book-detail-download-flow.md)（PLAN-036，已归档，归档 2026-09）——合并入 PLAN-037 交互规范
- 知识 API 对接与 exploration_stage 修复（knowledge-api-and-exploration-stage）（已删除，归档 2026-09）——事实并入 architecture/api-contracts.md，Git 锚点 fc7a94c
- [design/ 文档体系固定化重构计划（REQ-070）](../history/plans/2026-09/2026-09-10-req070-design-restructure.md)（REQ-070，Achieved 2026-09-10，归档 2026-09）——design/ 20 份固定为 12 份语义名五组
- [AI 开发守则整合轮（REQ-069）](../history/plans/2026-09/2026-09-10-req069-ai-dev-conduct.md)（REQ-069，Achieved 2026-09-10，归档 2026-09）——AI 开发守则落位，ADR 0012
- [文档下载管理界面共享表优化（REQ-067 综合计划补充）](../history/plans/2026-09/2026-09-02-req067-shared-tables-optimization.md)（PLAN-028，已归档，归档 2026-09）——REQ-067 补充计划，成功标准 8/8 达成
- [文档下载管理领域探索 UI 逻辑与展示规范（arch019-explore-ui-logic）](../history/plans/2026-09/2026-09-08-arch019-explore-ui-logic.md)（PLAN-033，已归档，归档 2026-09）——领域探索 UI 实现完成，事实迁 downloads-flow
- [领域探索后端链路与端点契约（arch019-explore-backend-chain）](../history/plans/2026-09/2026-09-08-arch019-explore-backend-chain.md)（PLAN-034，已归档，归档 2026-09）——领域探索后端 5 端点实装与契约登记
- [领域探索状态机设计（exploration-state-machine）](../history/plans/2026-09/2026-09-07-exploration-state-machine.md)（已归档，归档 2026-09）——被 PLAN-033 吸收合并
- [领域探索状态机实施计划（exploration-state-machine-plan）](../history/plans/2026-09/2026-09-07-exploration-state-machine-plan.md)（已归档，归档 2026-09）——残余缺口由 PLAN-033 §4 承接
- [控制台（Console）设计快照](../history/plans/2026-09/2026-09-01-console-design-snapshot.md)（PLAN-030，已归档，归档 2026-09）——控制台设计迁 design/admin-console.md
- [控制台重构与资源监控改造（console-refactor）](../history/plans/2026-09/2026-09-06-console-refactor.md)（PLAN-032，已归档，归档 2026-09）——控制台重构设计迁 admin-console 与 local-model-management
- [文档下载管理界面修复计划（downloads-tree-fixes）](../history/plans/2026-09/2026-09-07-downloads-tree-fixes.md)（已归档，归档 2026-09）——修复问题 1-3，测试与构建通过
- [仪表盘（Dashboard）设计快照](../history/plans/2026-09/2026-09-01-dashboard-design-snapshot.md)（PLAN-031，已归档，归档 2026-09）——仪表盘设计迁 design/admin-dashboard.md

## 已归档计划（2026-08）
- [文档切分与召回草案（document-chunking-recall）](../history/plans/2026-08/2026-08-18-document-chunking-recall.md)（REQ-082，Not Applicable 2026-09-22，归档 2026-08）——切分召回草案被 ARCH-025 滚动壳吸收
- [文档下载全流程交互规范（ARCH-019）](../history/plans/2026-08/2026-08-27-download-ux-flow.md)（PLAN-023，已归档（Superseded），归档 2026-08）——旧 8 态按钮矩阵废弃，事实源迁 downloads-flow
- [文档下载管理界面优化（REQ-067 综合计划）](../history/plans/2026-08/2026-08-29-req067-downloads-optimization.md)（PLAN-025，已归档，归档 2026-08）——§A/§B 全量完成，事实迁 downloads-flow
- [课程探索界面设计计划（探索界面）](../history/plans/2026-08/2026-08-23-arch019-exploration-ui.md)（PLAN-020，已归档，归档 2026-08）——有效交互裁决并入 PLAN-023/REQ-067
- [文档下载管理界面术语统一与排序优化计划](../history/plans/2026-08/2026-08-28-downloads-terminology-sorting.md)（PLAN-024，已归档，归档 2026-08）——术语排序 6 项并入 REQ-067 §A
- [教材下载轮计划（textbook-download-round）](../history/plans/2026-08/2026-08-05-textbook-download-round.md)（ARCH-002，已归档，归档 2026-08）——概念被 ARCH-019 继承，数据模型过时
- [REQ-067 领域探索优化（B9-B12）](../history/plans/2026-08/2026-08-31-req067-explore-optimizations.md)（REQ-067 配套，Draft 收档，归档 2026-08）——B10 不做／B12 达成，计划壳归档
- [导入领域知识 API 契约（REQ-067-A 配套）](../history/plans/2026-08/2026-08-30-req067-import-api.md)（PLAN-026，Achieved 2026-09-01，归档 2026-08）——导入契约并入 architecture/api-contracts.md
- 课程探索 API 契约（arch019-exploration-api）（PLAN-021，Completed 2026-08-25，归档 2026-08，Delete 移除）——事实并入 architecture/api-contracts.md，Git 锚点 0517e5d
- [REQ-060 模型调用记录扩展与审核 UI（req060-llm-call-review）](../history/plans/2026-08/2026-08-req060-llm-call-review.md)（REQ-060，Completed 2026-08-24，归档 2026-08）——模型调用记录扩展与审核 UI
- [数据前置轮计划：数据库清理重置与统一数据根规范（arch019-data-foundation）](../history/plans/2026-08/2026-08-arch019-data-foundation.md)（PLAN-019，Completed 2026-08-23，归档 2026-08）——数据库清理重置与统一数据根前置
- [2026-08 LLM 网关与模型管理实施轮（llm-gateway-and-model-management）](../history/plans/2026-08/2026-08-llm-gateway-and-model-management.md)（ARCH-016，Completed 2026-08-23，归档 2026-08）——LLM 网关与模型管理实施轮
- [2026-08 文档规范与架构确定轮（docs-restructure-round）](../history/plans/2026-08/2026-08-docs-restructure-round.md)（ARCH-018，Completed 2026-08-21，归档 2026-08）——文档规范与架构确定轮
- [2026-08 后端三域拆分轮（backend-domain-refactor）](../history/plans/2026-08/2026-08-backend-domain-refactor.md)（ARCH-012，Completed 2026-08-21，归档 2026-08）——后端三域拆分轮
- [2026-08 文档与数据边界整理轮（docs-data-boundary-round）](../history/plans/2026-08/2026-08-docs-data-boundary-round.md)（ARCH-013，Completed 2026-08-21，归档 2026-08）——文档与数据边界整理轮
- [2026-08 LLM 状态收敛与 DB 启动快照轮（llm-status-convergence）](../history/plans/2026-08/2026-08-llm-status-convergence.md)（ARCH-014，Completed 2026-08-21，归档 2026-08）——LLM 状态收敛与 DB 启动快照轮
- [2026-08 前端重构主轮（frontend-react-refactor）](../history/plans/2026-08/2026-08-frontend-react-refactor.md)（ARCH-011，Completed 2026-08-21，归档 2026-08）——前端 React 重构主轮
- [2026-08 下载管理界面重构轮（downloads-manage-redesign）](../history/plans/2026-08/2026-08-downloads-manage-redesign.md)（ARCH-015，Completed 2026-08-21，归档 2026-08）——下载管理界面重构轮
- [文档与代码双向追溯规范精简计划（traceability-refactor）](../history/plans/2026-08/2026-08-30-traceability-refactor.md)（PLAN-027，已归档，归档 2026-08）——追溯规范精简并入 standards/code-standards.md
- [架构文档 Mermaid 图设计计划（architecture-diagrams）](../history/plans/2026-08/2026-08-31-architecture-diagrams.md)（PLAN-029，已归档，归档 2026-08）——Mermaid 图合并至 architecture/ 三份固定文档
