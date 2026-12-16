# Tracker 提示词重构与评测（tracker-prompt-reconstruction）

状态：Accepted
任务类型：C
最后更新：2026-12-03
关联 ADR：ADR 0022（实验范围冻结）、ADR 0036（任务身份）、ADR 0043（根侧在子仓写码须委派授权）
关联设计：[REQ-176 模板与调用链清单](2026-11-17-experiment-tracker-prompts-and-retrieval.md)、[REQ-174 双模型配置档](../history/plans/2026-12/2026-11-17-local-model-selection-benchmark.md)
关联 Tracker：`docs/trackers/todo.md` REQ-206（父任务：REQ-217；原父 REQ-196 已于 2026-12-16 Achieved 关闭，用户裁决改判）
归档判定：Retain（保留提示词版本对比、冻结材料与逐项得分）

## 目标与成功标准

本行为 REQ-217 下的 C 类实验任务（原父 REQ-196 已于 2026-12-16 关闭并改判）：Tracker 现有九项生产提示词结构较简陋（目标不清、条款互相
抵消、抽象不足），本行先**探索方向**再**重构并对照评测**，产出可复核的重构方案与实测结论。
成功标准唯一正本见任务台账 REQ-206 行；本壳不复制判据条目。

**用户 2026-12-03 原话要点**：「当前 prompt 比较简陋，需要做 github 高星项目的借鉴，看优秀的
prompt 是怎么设定的，特别是 qwen3 系列的 prompt，是否需要定义 role 或者动态定义 role，然后
输入（检索结果）部分是否也要调整为动态的，该任务先优先探索，然后再确认方向怎么优化，当前我看
有些简陋导致目标不清，没有抽象出来不通用（仅这个任务中也不通用），因此需要重构并测试分析」。

## 范围与非目标

**范围**：Tracker 九项生产模板（`prompt_lab/templates.py` 七项 + `prompt_lab/advisor_templates.py`
五项，按 REQ-176 清单核定为九项生产路径）的结构盘点、外部优秀实践调研、重构方向提案、重构后
同冻结样本的对照评测。

**非目标**：不改 8900 网关与模型默认值（归 REQ-195／REQ-174）；不改 Axiom-Flow 提示词（归其
自身仓库）；不把 REQ-176 的双模型模板评测结论重新跑一遍（本行只做**结构重构**这一变量，模型
选择沿用 REQ-176 结论）；不在用户确认方向前改 Tracker 提示词正本。

**执行身份约束（ADR 0043）**：Tracker 源码与测试属子仓库。根侧默认只读 + 写文档；若要改
`QED-Tracker/src/qed_tracker/prompt_lab/`，须用户明确委派根侧执行并在本壳记录授权后，方可在
委派范围内改码，且**子项目 git 绝对禁止**（含只读命令）。本轮先做探索与方案，不动子仓代码。

## 前置条件

- REQ-176 已核实九模板清单、调用链与 repair 边界（见其壳「提示词与调用链清单」节），本行复用该清单。
- REQ-174 双模型配置档已定稿，评测时按 9B 30K／GSQ 24K 分工执行。
- 外部调研须联网；`docs/history/plans/2026-08-prompt-optimization.md` 已删除，历史结论只能从
  `QED-Tracker/docs/plans/index.md` 与其归档基线追溯，不能凭记忆当事实。
- 用户已定：**先探索方向，确认后再重构**，不直接改正本。

## 已核实的现状（2026-12-03 只读盘点）

九项生产模板全部继承同一 `PromptTemplate` dataclass（含 task/step/version/name/system/build_user/
validate），**全部定义 role 并放入 system 段**；4 个探索族模板分区块编号，5 个顾问族模板是单段；
**九个模板无一带 few-shot 示例**；全部有 JSON 输出格式约束。

| 模板 ID | 位置 | system 角色 | 分区块 | few-shot | 输出约束 |
| --- | --- | --- | --- | --- | --- |
| domain-explore/domain@v9 | `templates.py:313-374` | 编目员+本步职责 | 1~7 编号块 | 无 | 严格 JSON 键名同 1~7 |
| domain-explore/courses@v9 | `templates.py:456-539` | 同上 | 选课骨架/数量/summary/stage/先修 | 无 | 字面 JSON 样例 |
| course-explore/nominations@v4 | `templates.py:702-759` | 同上 | 字段分条+tier 口径 | 无 | 字面 JSON |
| course-explore/tutorials@v5 | `templates.py:1004-1046` | 同上 | line_id/配对/硬门分条 | 无 | 字面 JSON |
| book-query/variants@v1 | `advisor_templates.py:50-66` | 检索词生成器 | 单段 | 无 | `{"queries":[…]}` |
| book-confirm/assess@v1 | `advisor_templates.py:100-116` | 匹配确认器 | 单段 | 无 | `{"confirmations":[…]}` |
| mainline-prefill/prefill@v1 | `advisor_templates.py:122-133/166-174` | 教材顾问 | 单段 | 无 | 格式写在 system 内 |
| paper-plan/plan@v2 | `advisor_templates.py:215-231` | arXiv 检索规划器 | 查询纪律 3 条 | 无 | `{"searches":[…]}` |
| paper-plan/assess@v1 | `advisor_templates.py:266-278` | 相关性评估器 | 单段 | 无 | `{"assessments":[…]}` |

**输入侧注入方式**：domain 步注入 `domain_name / scope_hint / user_input(=reference) /
prior_knowledge`；courses 步注入 `domain{name,description,level,classic_tracks,entry_requirements} /
scope_hint / user_input / prior_knowledge`。检索证据合并在 `user_input.text` 里，最终以
`json.dumps(payload)` 追加在 user 消息**末尾**；总预算 8 000 字符，其中证据块最多 2 000 字符
（`providers/definition_retrieval.py:21` `MAX_REFERENCE_CHARS = 2000`、
`providers/explore_advisor.py:27` `REF_TEXT_LIMIT = 8000`）。

**版本管理**：有版本号机制但无独立 changelog——变更历史写在 `templates.py` 模块 docstring 的版本
叙事里（v4→v9 逐版裁决记录），回滚靠 git；`register()` 拒绝低版本覆盖（`templates.py:219`）。
测试既断言 ID 注册（`tests/test_prompt_template_ids.py:194-204` 九条清单），也断言**文案内容**
（`tests/test_prompt_lab.py:188-232` 逐句 `in` 断言），故重构必然要同批改这些断言。

**历史结论（QED-Tracker `docs/plans/2026-09-28-exploration-pipeline-local.md`）**：§四已给出明确
A/B 归因——「主要卡点在提示词，不在资料」「条款之间会互相抵消」「覆盖的天花板在段1 主线数」；
few-shot 曾被用户撤回（「示例只是把问题掩盖」，该文档 §560）。重构方案须正面回应这三条既有结论，
不能重复已被否决的做法。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 现状盘点成文：九模板的 role/区块/few-shot/输出约束四维现状 + 测试断言耦合点清单 | 未开始 |
| W2 | 外部优秀实践调研：GitHub 高星 prompt 工程与 Qwen3 系列官方 prompt 实践，出可借鉴清单（带来源链接） | 未开始 |
| W3 | 重构方向提案：role 是否动态、输入区是否动态、条款如何避免互相抵消、抽象层次怎么抬，出 2~3 个方案对比 | 未开始 |
| W4 | **用户确认方向**（人工决策点，未确认不动 Tracker 提示词正本） | 未开始 |
| W5 | 重构后同冻结样本对照评测：重构前后各跑一轮，逐项记录质量与耗时，失败计入分母 | 未开始 |

## 过程与证据

- **2026-12-03 立项（用户裁决）**：用户明确要求「QED-Tracker 持续优化轮加一个 prompt 优化的任务
  （或者在 QED-Tracker 的 todo 中继续也行）来跟踪我们的核心任务3」。经裁决挂在根仓库
  REQ-196（QED-Tracker 持续优化轮核心任务）下作为普通任务，不另建核心任务行；该父锚已于 2026-12-16 改判为其关闭后新建的 REQ-217，成功标准不变。零代码、零模型
  调用、零库写、零子项目 git。
- **2026-12-03 只读盘点取证**：见上节「已核实的现状」，由根侧 subagent 只读 Tracker 源码与测试
  得到，未执行任何子项目 git 命令；`templates.py`、`advisor_templates.py`、`pipeline.py`、
  `explore_advisor.py`、`definition_retrieval.py` 与三份测试文件的路径与行号已核实。
- **2026-12-03 与 REQ-176 的分界**：REQ-176 是「以冻结输入比较 GSQ 与 9B，分开评测检索与生成」
  （模型变量）；本行是「重构提示词结构」（结构变量）。两者共用九模板清单与冻结样本，但不重复
  计分：REQ-176 的结论作为本行的基线，本行只测「结构变了之后是否更好」。
- **2026-12-03 与 Tracker 自身 QED-086 的关系**：Tracker 有在册 QED-086「探索链 prompt 与链路优化」
  （进行中）。本行与之**不冲突**：QED-086 归对方仓库、管其自身链路；本行归根侧、管「跨项目的
  提示词结构方法论与对照评测」，结论以指针形式交对方采纳，不代其定口径。

## 验证与验收

- 现状盘点须给文件路径与行号，不以历史台账或过时 docstring 当当前事实。
- 外部调研须给来源链接与抓取日期；不把博客观点当权威实践。
- 重构方案须注明「哪条历史结论被回应、哪条被否决做法没重犯」。
- 对照评测冻结完整 messages 与 hash，逐项记录质量与耗时；未测项标「未测」不补造。
- 改 Tracker 正本前必须有用户确认记录与 ADR 0043 委派授权记录。

## 回滚

本轮零代码改动，无回滚对象。后续若经授权改 Tracker 提示词，须先保存原文与模板版本号，回滚＝
恢复原文并同批恢复测试断言；不使用会覆盖并行工作的 git 恢复命令。

## 关闭与归档

REQ-206 行内 S 条目全部达成且用户确认重构方案与评测结论后按 Achieved 关闭；壳 Retain 归档。
不随原父任务 REQ-196（已关闭）或现行父任务 REQ-217 提前收口。
