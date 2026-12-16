# REQ-195 模型能力四路与服务资源控制（v11-management-console-model-round）

状态：In Progress
任务类型：B
最后更新：2026-12-03
关联 ADR：ADR 0014、0024、0032、0033、0036；功能分组与模型方向裁决见 REQ-183
关联设计：docs/design/llm-gateway.md、docs/design/local-model-management.md、docs/design/service-hosting.md、docs/architecture/api-contracts.md
关联 Tracker：`docs/trackers/todo.md` REQ-195
归档判定：Retain

## 目标与成功标准

目标：以四服务与资源控制为底座，把**检索、梳理、翻译、解析**四种模型能力各立子任务推进，
每路都有成文契约、可复核判据与缺证/失败时的降级边界；以真实请求、资源状态、调用账和故障
恢复证据推进本地＋可用免费模型＋用户确认支出的模型策略。

验收判据正本见 [todo.md](../trackers/todo.md) 的 REQ-195 行；本壳不复制 S 条目。

### 四路子任务（用户 2026-12-03 裁决）

| 能力路 | 承载任务 | 边界 |
| --- | --- | --- |
| 检索 | [REQ-175 共享可信术语检索](../history/plans/2026-11/2026-11-17-implementation-shared-definition-retrieval.md) | 8900 确定性 HTTP 取证；零模型、不产生伪造定义 |
| 梳理 | [REQ-203 知识梳理模型能力](2026-12-03-capability-knowledge-curation.md) | 只管 8900 侧能力供给、参数预算与质量门；产物生产归 Axiom-Flow |
| 翻译 | [REQ-204 中文翻译模型能力](2026-12-03-capability-chinese-translation.md) | 原文／译文／差异审阅链；不做整本流水线 |
| 解析 | [REQ-205 解析能力协作面](2026-12-03-capability-parsing-collaboration.md) | 只管质量五面判据、抽样与 OCR 分工记录；管线实施归 Axiom-Flow |

四路均为本壳下的普通任务，各自独立关闭，不随本壳提前收口。

## 范围与非目标

- 范围：四服务与 MySQL 的状态、日志、GPU/内存、启停恢复和诊断；text/vision/embedding 透明网关；检索、梳理、翻译、解析四路能力的承载与判据。
- 本地模型稳定性已拆为 [REQ-194](2026-09-23-local-model-stability-round.md)；模型选型与参数档由 REQ-174 承载；Tracker 提示词重构评测由 REQ-206 承载。
- 四路子任务：检索＝REQ-175、梳理＝REQ-203、翻译＝REQ-204、解析＝REQ-205；各自独立判据与关闭。
- 后台管理 UI 的信息架构与交互归 [REQ-193](2026-11-26-feat002-admin-ui.md)；本任务负责后端能力与契约。
- 非目标：新增第五服务、合并仓库/表族、把解析管线迁入 8900、臆造供应商参数、提前确定点级承载或 demo 数据。

## 前置条件

- 用户已确认服务资源控制与模型能力为独立核心任务，本地模型稳定性单独承载。
- WorkBuddy hy4 flash 当前无额度，模型方向转本地＋可用免费 API；收费模型须用户确认支出。
- [8900 服务目标](../goals/8900-qed-management.md) 与 ADR 0014 的模型生命周期、解析管线边界继续有效。
- 真实模型实验按 C 类冻结样本、预算和评分口径执行。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0039）**：走通一条真实模型请求的加载/互斥、调用、调用账、资源状态与故障恢复，到门请用户验收 | 未开始 |
| W2 | 盘点四服务、MySQL、模型槽位与现有控制端点，形成真实基线和差距清单 | 未开始 |
| W3 | 按确认范围实施服务/资源控制与 text/vision/embedding 透明网关，保持密钥不下发 | 未开始 |
| W4 | 四路能力各出成文契约与判据：检索（REQ-175）、梳理（REQ-203）、翻译（REQ-204）、解析（REQ-205），逐路写明缺证或失败时的降级边界 | 未开始 |
| W5 | 检索与翻译两路各跑一条真实流程并交人工验收，答不出时明确缺证不臆造 | 未开始 |
| W6 | 同步 API 契约、设计文档与普通任务回执，再交用户验收 | 未开始 |

## 过程与证据

- **2026-12-07 文字模型渠道口径整理（用户裁决，零新任务）**：用户令「脚本增加 strata 的 qwen4 模型，
  原有的文字模型进行清理，界面中 llama.cpp 的注明『Qwen4-35B-A3B IQ4_XS模型（64K）』，取消文字模型中
  『Docker(待上线)』的选择和图像模型 llama.cpp(待上线) 与 LM Studio(待上线) 的选择，加上文字模型的
  strata(待上线) 选择」；经三问裁决：**保留 9B**、strata **作为 Qwen4 的第二渠道**、**只登记为待上线**。
  - **注册表（唯一事实源）**：`LOCAL_RUNTIMES` 维持三值（strata 不写入，避免 `operate_model` 取不到
    适配器）；新增 `CHANNEL_LABELS` + `SLOT_CHANNELS`（文字 = llamacpp / lmstudio / strata，
    图像 = 只有 docker）替代原 `CHANNEL_CHOICES` 全槽位铺开；`Identity` 新增 `label` 与
    `display_label`（下拉显示文案与身份名解耦）；新增 `STRATA_ONLINE_CHECKLIST` 记录上线三件套。
  - **端点**：`GET /models/{slot}` 的 `options[].label` 改取 `display_label`（`value` 仍是身份名）。
  - **前端**：`Console.tsx` 补 `strata` 渠道显示名与注释；渠道集合改为后端驱动，前端零逻辑改动。
  - **文档**：`local-model-management.md`（槽位与 runtime 表、strata 三件套、控制台需求 2/3 条）、
    `llm-gateway.md`（渠道/渠道选项/模型选项、前端控制台段）、`admin-console.md`（五字段表、两槽位渠道列）
    同步为本轮口径；`qed_qwen_service.py` 补 W11 修订说明（strata 不归本脚本）。
  - **门禁**：`pytest tests/test_llm_registry.py` 51 passed（新增 strata 登记与图像渠道两条契约）；
    `pytest tests/test_llm_endpoints.py tests/test_llm_gateway.py tests/test_llm_model_manager.py` 152 passed；
    `pytest tests/test_qed_qwen_service.py` 44 passed；`vitest Console.test.tsx` 32 passed；
    `tsc --noEmit` 与 `npm run build` 通过；`ruff check backend tests` All checks passed。
  - **全量 pytest**：1129 passed / 4 failed，4 项均为既有失败（code-map StatusBadge 条目、
    缺失 `adr/0039-prototype-first-ui-gate.md`、REQ-192 两条计划未镜像），与本次改动无关。
  - **未做（明确边界）**：未写 strata 生命周期脚本、未加 runtime 适配器、未补身份 `local["strata"]`
    引用（三者齐备前渠道保持 pending）；未动 `.env` 与 8900 注册表默认值。

- **2026-11-25 用户裁决**：确认管理台控制&模型优化轮包含当前本地模型稳定性轮；WorkBuddy 当前无额度，转本地＋免费 API；保留代码、服务、表族、git 与运行时边界。
- **2026-11-25 框架登记**：新增 ARCH-042 主线与 ARCH-042-CAP 总任务行；ARCH-028 原计划与 S1～S7 保持不变，只在本轮登记其总任务归属。
- **2026-11-25 目标稿同步**：`docs/goals/8900-qed-management.md` 以待审核稿承载服务/资源、本地模型、透明模型能力与 demo 方向；目标稿不替代本计划判据，模型实验与功能实现尚未开始。
- **2026-11-26 功能任务迁移**：ARCH-042-CAP 改为 FEAT-004，ARCH-028 改为 FEAT-003；本壳只承载服务资源控制与模型能力，成功标准逐字保留。
- **2026-11-27 任务身份迁移（[ADR 0036](../adr/0036-five-task-categories-and-local-cross-project-closeout.md)）**：FEAT-004 → REQ-195、FEAT-003 → REQ-194、FEAT-002 → REQ-193；仅同步当前标题、元数据、目标、范围与指针、工作项身份及关闭条件，2026-11-27 前过程记录保留旧编号，成功标准不改。
- **2026-12-03 核心任务重写为「四能力管理」（用户裁决）**：用户原话＝「REQ-194 实质分为检索、梳理、翻译、解析四种能力的管理，可以重写该核心任务，然后将这四种能力分开成四个子任务进行展开」。经四选一裁决**重写 REQ-195 而非 REQ-194**（REQ-195 现有范围本就含可信检索、中文翻译与知识分析，改动代价最小；REQ-194 保持本地模型稳定性身份、S1~S7 与哈希基线不动）。
  - **S 列改写（须留痕）**：原 S1/S2 保留；原 S3「可信检索、翻译或分析至少一条真实流程有人工验收」**拆为**新 S3「四路各有承载任务与成文契约，缺证或失败时的降级边界逐路写明」+ 新 S4「检索与翻译两路各有一条真实流程经人工验收，答不出时明确缺证不臆造」；原 S4 demo 门改为 S5。改写理由＝四路拆开后「至少一条」不再能覆盖四路承载。
  - **同批任务关系调整**：REQ-175（共享可信检索）父任务由 REQ-194 改挂 REQ-195，充当「检索」子任务（其 S1~S5 一字未动，W1 已实现、demo 待验收的状态保留）；新登 REQ-203（梳理）、REQ-204（翻译）、REQ-205（解析）三枚普通任务及其 C/B 类壳；新登 REQ-206（Tracker 提示词重构与评测）挂 REQ-196。
  - **执行槽核对**：普通任务轮进行中与待验收合计＝REQ-174、REQ-175、REQ-182、REQ-203、REQ-204、REQ-205、REQ-206 中「进行中/待验收」者，本轮新增均为「待开始」，不占槽。
  - 零代码改动、零模型调用、零库写、零子项目 git；哈希基线同批更新。

## 验证与验收

- 真实请求、资源状态、调用账和恢复证据可复核；测试默认不访问公网、不调用模型、不写业务库。
- 透明网关不得泄露密钥；模型实验不改永久默认值、600s 墙或子项目代码。
- 涉及前端的验收由 REQ-193 按真实浏览器门禁执行，本任务不以后台静态页面冒充能力验收。
- REQ-195 逐条达成并经用户确认后收口。

## 回滚

当前无代码、模型配置或数据库变更。后续服务与模型改动按原计划独立回滚；实验前后恢复模型加载态，文档回滚须获用户授权且不得覆盖并行工作。

## 关闭与归档

REQ-195 行内 S 条目全部达成且用户确认 demo 与能力验收后，按 Achieved 关闭；壳 Retain 归档。REQ-194 与各普通任务独立关闭，不随本壳提前收口。
