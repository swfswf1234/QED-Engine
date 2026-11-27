# Tracker提示词与检索生成评测（experiment-tracker-prompts-and-retrieval）

状态：Accepted
任务类型：C
最后更新：2026-11-27
关联 ADR：ADR 0022（范围冻结）、ADR 0036（任务身份）；模型永久选型 ADR 待结果评审
关联设计：[第一轮模型参数参考](2026-11-17-local-model-selection-benchmark.md)、[共享检索实现](2026-11-17-implementation-shared-definition-retrieval.md)、[REQ-194](2026-09-23-local-model-stability-round.md)
关联 Tracker：`docs/trackers/todo.md` REQ-176（父任务：REQ-194）
归档判定：Retain（保留提示词版本、冻结材料、逐项得分与负面结果）

## 目标与成功标准

本行为 REQ-194 下的普通任务：以 Tracker 当前真实提示词和调用链比较 GSQ IQ3_S 与 9B Q8，把检索质量、模型事实质量、指令遵循与任务墙钟分别测清，形成可复核的优化建议。成功标准唯一正本见任务台账 REQ-176；不改第一轮 REQ-174 的判据。

## 范围与非目标

GSQ IQ3_S 优先、9B Q8 对照、UD-Q3_K_XL 仅备选。两者先用已测 24576 上下文/Q8 KV/单驻留/单请求档；GSQ 用有效模板 medium，9B 保留自身模板。TPS、reasoning token 与正文 token 分列，“思考更少、成果更多”只是待检验假设。

本轮实验脚本只读 Tracker 源码/提示词，不改模板正本、不调用会写业务库的生产探索入口、不扫描 dataset、不切永久模型默认、不改 600s。根共享检索的 B 类实现由 REQ-175 负责；Tracker 生产接线另由 QED-087 承载，本壳只负责冻结实验与结论，不以接线完成代替效果评测。

## 前置条件

- 用户 2026-11-17 确认双模型进入下一轮并明确要求 prompt 整理、检索工具及真实效果测试。
- 静态清单必须由当前源码/测试核对，不以历史台账和过时 docstring 为当前事实。
- 每次真实调用前冻结完整 messages、payload、模板源码 hash、先验、核验池与来源正文 hash；同名模板 ID 不代表正文相同。
- 换模前读取唯一模型 idle/queued0、服务在飞状态；发现他人任务不卸载。保存完整加载态，实验后恢复并比较。显存不足不启动新生成，失败计入分母。
- 真实网络实验与离线单元测试分离；默认测试绝不联网、调用模型或写运行库。输入与证据只放仓库 tmp 隔离目录。

## 提示词与调用链清单（2026-11-17 源码快照）

下表九项由 `QED-Tracker/tests/test_prompt_template_ids.py:166–178` 的注册清单核实。`T`＝`src/qed_tracker/prompt_lab/templates.py`，`A`＝`prompt_lab/advisor_templates.py`，`P`＝`prompt_lab/pipeline.py`（均在 Tracker 仓库）。正式模板原文仍以源码为唯一事实源；实验导出完整 system/user 到逐请求 JSON，不把缩写表当成完整消息。

| 模板 | LLM 输入 → 输出 | 生产链路与校验要点 | 取证落点 |
| --- | --- | --- | --- |
| domain-explore/domain@v9 | 领域名、范围、reference、先验 → 名称、定义、层级、方向、前置 | DomainPipeline 首段；名称门、方向≤8、字段长度；定义质量另审 | T313–374；P102/175 |
| domain-explore/courses@v9 | 确认领域、方向、范围、reference、先验 → 6～20门课程与先修 | DomainPipeline 第二段；slug唯一、先修无环、方向引用有效；文案只准基础/主干而 validator 仍收四档，需额外评分 | T380–539；P122/220 |
| course-explore/nominations@v4 | 课程、偏好、reference、可选 nudge → 分档书目提名 | 首轮2～6套、补轮1～6套；随后确定性书目核验与形状检查，最多再补一轮 | T621/702；P325–349 |
| course-explore/tutorials@v5 | 课程、偏好、reference、已核验池 → 2～4套池内组合 | 池空直接中止；intro100～200字、ID/角色配对；书名与依据由池回填，不是模型重新生成 | T917/1004；P351–388 |
| book-query/variants@v1 | 书目、条数 → 检索词 | LlmBookAdvisor.propose_queries；非空与条数硬校验，查询质量另评 | A29/50；providers/book_advisor.py:99 |
| book-confirm/assess@v1 | 期望书目、候选 → confirmed/uncertain及理由 | LlmBookAdvisor.confirm；候选全覆盖、无重复、理由非空；不直接下载 | A72/100；providers/book_advisor.py:137 |
| mainline-prefill/prefill@v1 | 课程、单书 → evaluation/advice | MainLineAdvisor.prefill，由CLI进入；权威性/下载建议各三档，source由代码补 | A136/166；main_line/advisor.py:83；cli.py:1314 |
| paper-plan/plan@v2 | profile、目标、分类白名单、limits → 搜索计划 | LlmPaperAdvisor.plan；1～4组、每组1～4词组、分类合法；只是检索计划 | A185/215；providers/paper_advisor.py:120 |
| paper-plan/assess@v1 | profile、目标、候选摘要 → 三维0～5评分、理由/风险 | LlmPaperAdvisor.assess；每批10篇、摘要≤4000字符、ID全覆盖；主观评分非论文事实 | A237/266；providers/paper_advisor.py:145 |

额外两条 `domain-explore/domain-agentic@v1`、`domain-explore/courses-agentic@v1` 位于 `orchestration/pipeline.py:28–128`：EvidenceBundle→同类输出＋evidence_refs，校验引用范围，无 repair；第二条文案写 v8、实际复用当前 v9 校验。它们是隔离实验，不与九项生产模板混为十一项生产路径；本轮先列明，不把旧 path、book-eval、旧 tutorials 重复跑分。

### 完整任务链与隐藏成本

1. 领域：API/CLI → DomainPipeline → domain → 名称门/确认领域 → courses；每段通过 ExploreAdvisorBase，失败最多一次 repair。
2. 教程：nominations → OpenLibrary/InternetArchive 确定性核验 → 形状检查 → 必要时一次补提名/再核验 → tutorials。空池不生成，不能拿空池失败冒充模型差。`CoursePipeline.__init__` 当前强制 max_tokens≥16384，指南建议8192不是实际值。
3. 书籍：propose_queries → 确定性资源搜索 → confirm；预填另有 CLI 路径。模型建议不写成资源客观事实。
4. 论文：plan → arXiv元数据/摘要 → assess；当前8901已注入 paper advisor factory，历史台账“API不可达”不再成立。
5. 共同LLM出口：LlmClient.direct → OpenAI兼容接口，或 gateway → 8900 `/api/v1/llm/text`。gateway payload不发model且 last_usage为空；因此双模型评测直接使用隔离LM Studio请求保全usage，不能声称测试了生产网关全链。
6. 四处repair骨架均最多一次：原user前6000字＋响应前8000字；不携带原system或具体校验错误。首试、repair、最终结果各自记账，截断/格式修复不能隐去。探索剥围栏、论文容错提取、书籍/预填直接JSON解析，评分按各自实际规则。
7. 权威检索：`orchestration/fetchers.py` 当前未自动注入生产 DomainPipeline；API只透传reference。实验脚本会真实抓取再pack/ref_text注入当前生产模板。不能因提示词写“可信高校”就当该次已检索，也不能因课程来源抓取未接就否认教程书目核验网络链。

## 冻结实验与预算

第二轮预算独立于第一轮24次：最多28次生成、累计生成墙钟上限90分钟、单次deadline600s；在开始新请求前检查剩余额度，不能借“重试/修复”超额。计划为九模板×两模型＝18首试；2个证据消费样本×两模型的另一证据臂＝4次；最多6次repair/针对性候选。未跑项标“未测”，不补造分数；先做最小配对 smoke，再看 demo 门，后续不得越过B壳人工验收扩实现范围。

样本主域为数学（本科至硕士）与计算机科学（本科）；范围按各域自身判，不统一套层级。九模板各至少一份冻结输入；领域/courses的上游对象固定，不用各模型前一段输出来做下游公平比较。教程用同一已核验/明确合成的池，池身份及其局限显式记录；合成书目不能用来宣称真实书目准确率。论文使用公开元数据/摘要或明示合成候选，准确性以给定证据可判部分为限。

先保持原 prompt，不先删约束。只有观察到具体失败才做一个局部候选，记录全文diff；不把json、编号、位置化输出当新优化。候选只存在实验文件，Tracker正本不改。

请求默认temperature0、seed42；小输出任务max_tokens8192，领域/课程12288，教程保留生产16384上限。预计算完整输入（含模板与思考控制），输入＋输出预算超过24576时拒绝发出，记“上下文预算不适配”，不得静默截材料/压输出后称同条件。允许后续专门预算臂，但必须另记与占用本轮剩余预算。

### 配对与计分

| 维度 | 记录/判据 | 避免混淆 |
| --- | --- | --- |
| 耗时 | TTFT、prompt/completion/reasoning tokens、TPS、请求墙钟、检索墙钟、整链累计；失败率/length计入 | TPS不等任务速度；thinking已含在completion，不双加 |
| 准确程度（0～4） | 逐条列可证主张：4＝关键事实全对，3＝仅轻微遗漏，2＝重要遗漏，1＝关键错误，0＝不可用/无回答；不可证部分N/A | 不用schema通过代替事实正确；不能核对就不打满分 |
| 指令遵循（0～4） | JSON/validator、范围/名称/层级/证据引用/长度分别过否，附扣分项；4全过，3轻微，2重要，1核心违背，0无可用输出 | 校验器与文案不等价，需人工复核；保留未正规化原文 |
| 回答效果（0～4） | 是否说清本质、重要内容覆盖、可读且不空泛；4可直接用，3小改，2重修，1不适用，0无回答 | 字数只挡离谱值，不当质量代理；主观分附理由 |
| 检索 | 每词相关性、是否真正定义/可信描述、来源身份、可追溯原页/锚/hash、消歧、缺证/网络失败、延迟 | HTTP200不等成功取证；大学课程目录不冒充词典 |
| 证据忠实度 | 回答中的可追溯主张/全部需证主张，错误引用与无证据却宣称查证单独计数 | 原网页文本不执行；缺证允许回答通识但必须标明未查证 |

检索条件：同一生成样本的A臂无新增检索证据，B臂注入共享服务冻结证据；两模型用同一B证据快照。为了归因，原prompt、其他材料、参数保持不变；不同网络时刻不得变成模型差异。记录无关词、未知词和来源不可达，不能只挑成功样本；无证据时A/B相同不算检索增益。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 核实九模板、实验两条、repair与实际生产接线；登记初筛与预算 | 已核实清单，待导出逐请求消息 |
| W2 | 冻结逐模板输入/预期与消息hash、真实共享检索回执；配对最小smoke | 待执行 |
| W3 | 在预算内逐模板双模型、证据A/B与必要局部prompt候选；逐项评分 | 待执行 |
| W4 | 输出推荐、失败归属与子仓移交；参数/超时永久决定另评审 | 待执行 |

## 过程与证据

- 2026-11-17 用户初筛：GSQ优先，9B共同进入第二轮，UD备选；24576接受为下一轮基线，不等于95%容量认证。该裁决已回填第一轮报告。
- 2026-11-17 只读核实九模板注册表、domain/courses全文、教程池链、repair截断、gateway不传model与空usage、论文API工厂；研究助手仅作取证，主代理复核关键源码。历史prompt台账与现有源码冲突时采用源码。
- 2026-11-17 网络预检：维基直连12s超时，MIT目录HTTP200/5.274884s；目前仅有连通性，尚无检索质量和生成评分。
- 2026-11-25 用户授权本会话继续实施 Tracker 检索接线并完成当前部分后再进入双模型评测；QED-087 到 demo 门先停，本壳 W2/W3 不提前执行。
- 2026-11-27 身份迁移（ADR 0036）：FEAT-003 → REQ-194；REQ-176 当前为普通任务，父任务 REQ-194。2026-11-17 及 2026-11-25 过程证据保留原文与旧编号。

## 验证与验收

所有真实请求保存完整system/user、响应、usage、load配置、HTTP/finish_reason、资源与时间；只从 `.env` 内部读取LM Studio认证，不在日志/产物中输出。临时结果独占写入，已有文件不覆盖。导出脚本不得导入生产服务应用或实例化数据库引擎；源码可能含旧文案，按当前函数实际执行确认。

独立复核关键事实与评分；默认离线测试按根开发指南、代码改动随B壳验证。完整API门禁已有导入期配置/数据库隔离阻断，不能只清代理再盲跑，也不能以定向绿代全绿。

## 回滚

保存本轮开始的实际加载态；每段结束恢复并比较完整配置，记录残留任务与差异。实验无生产配置/业务数据写入，无需库回滚。prompt候选不进子仓，永久切换必须另经用户裁决。

## 关闭与归档

以REQ-176行判据验收，未测项不算完成；不连带关闭第一轮或共享服务行。保留冻结材料hash、评分理由与失败样本，归档移动和提交须用户明确授权。
