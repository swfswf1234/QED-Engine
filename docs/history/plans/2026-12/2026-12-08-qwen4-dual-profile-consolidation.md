# Qwen4 双档部署定稿与设计沉淀（qwen4-dual-profile-consolidation）

状态：Achieved（2026-12-11 收尾，用户裁决）
任务类型：B
最后更新：2026-12-11
关联 ADR：无（选型结论由 [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md) 承载，ADR 化未触发——结论由设计文档承载）
关联设计：[本地模型管理](../../../design/local-model-management.md)、[LLM 网关](../../../design/llm-gateway.md)
关联 Tracker：`docs/trackers/completed.md` REQ-207（父任务：REQ-194）
归档判定：Retain（双档定稿参数、补测读数与设计沉淀依据全部保留）

## 目标与成功标准

把 Qwen4-35B-A3B 的本地部署从「单一 64K 定稿档」扩为**64K/128K 双档部署**并完成设计沉淀：
64K 档补测 draft-mtp/2 + 更大 ncmoe 的组合选出预算内最优参数；注册表落地两枚部署身份；
调优探索计划与 tmp 证据的结论归纳进 design 设计文档；strata 保持待上线不探索；文字模型以
Qwen4-35B-A3B 本地部署为基线继续开发。成功标准唯一正本见任务台账 REQ-207 行；本壳不复制判据条目。

## 范围与非目标

**范围**：64K 档真机补测与参数定稿；`registry.py` 双身份落地（含测试锚定）；脚本档位预设核账；
`local-model-management.md` / `llm-gateway.md` 双档参数档案与调优结论沉淀（含证据指针）；业务链
双档回归与门禁；调优计划 W7 结论定稿记录。

**非目标**：strata 不探索、不投入调优（保持待上线三前置不变，2026-12-08 用户确认）；不做跨模型
再评测（REQ-174 已定谳）；不改 `.env` 默认身份与全局默认值（默认/回退保持 64K 档）；不动子项目
代码；不做控制台 UI 改版（下拉由注册表派生，仅 label 驱动显示）；不做大规模质量榜单。

## 前置条件

- 用户 2026-12-08 四项裁决确认：① 身份命名＝保留 `qwen4-35b-a3b`（64K）+ 新增
  `qwen4-35b-a3b-128k`；② 默认/回退档位＝64K；③ 补测矩阵＝64K + draft-mtp/2 × ncmoe 22/24/26；
  ④ 本轮立项登记。
- 调优计划 W3/W4/W5 已定稿：ncmoe 扫描、MTP +36%、看门狗落地；128K 档已有读数
  （ncmoe 28 + MTP/2 = 13520 MiB / 64.16 t/s）；W6 Strata 路线已判定不可用（2026-12-08）。
- 现读数缺口（W3/W4 未见组合）：64K + draft-mtp/2 + ncmoe 22/24/26 未测——ncmoe 24 无 MTP
  = 59.8 t/s @ 13143 MiB，ncmoe 20 + MTP/2 = 77.2 t/s @ 14805 MiB 贴上限，组合预期落中间。
- 实验纪律（承调优计划）：单模型驻留、冻结样本、失败入分母、实验后恢复原加载态；
  换参数前核对显存/RAM 空闲，OOM 不强行制造；证据落 `tmp/lm-bench-1204/`。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 64K 档真机补测：draft-mtp/2 × ncmoe 22/24/26 各一轮，记录显存/TPS/稳定性，选 14.5 GiB 预算内最优定稿 64K 参数；失败入分母 | **收口（2026-12-08 用户裁决）**：矩阵局部完成——24 档预算内两轮存活（13806 MiB / 62.4 t/s）、22/26 两方向不可用证据入分母；采信 12-06 W3/W4 定稿 `ncmoe 24 + draft-mtp/2`，剩余档不再实测 |
| W2 | `registry.py` 双身份落地：`qwen4-35b-a3b` 保持原名（64K 定稿参数 + label 档位标注），新增 `qwen4-35b-a3b-128k`（同一 GGUF + ctx 131072 / ncmoe 28 / mtp/2 参数组 + label「（128K）」）；`SLOT_LOCAL_FALLBACKS`、`STRATA_ONLINE_CHECKLIST` 引用核账；`test_llm_registry.py` 单身份断言更新为双档口径 | **已完成**：`_QWEN4_LLAMACPP_BASE` 底座 + 128K 身份落地；registry **53 passed**、LLM 全家 **235 passed**、前端 vitest **33 passed**、tsc 零错误 |
| W3 | 脚本档位预设核账：`PROFILE_NCMOE` 64k 值与 W1 定稿一致性；身份 params 与 `--profile` 双通道参数验证（128K 身份走身份 params，档位预设仅脚本直跑兼容） | **已完成（核账零改动）**：`PROFILE_NCMOE` 64k→24 / 128k→28 与定稿一致；身份 params 直发 ctx/ncmoe 优先于档位预设（`_start_llamacpp` 合并顺序），两通道数值一致无冲突 |
| W4 | 设计文档沉淀：`local-model-management.md` 双档参数档案与调优结论（资源定谳、冷页消除、ncmoe 显存主变量、MTP 收益、已否证项、Strata 判定指针），`llm-gateway.md` 身份目录表加 128K 行；证据指针指向调优计划与 `tmp/lm-bench-1204/` | **已完成**：local-model-management「Qwen4 双档定稿参数」节重写（含 12-08 补测记录与 RAM 隐约束结论）、槽位表/参数档案表/控制台身份口径三处同步；llm-gateway 身份目录表 + 双档裁决注 + 模型选项口径更新 |
| W5 | 业务链回归：domain→courses 双档各一轮，墙钟对照基线 5.8 分钟；门禁＝定向测试 + `tests/contract` + 前端 vitest | **业务链回归豁免（2026-12-08 用户裁决：读数环境不可控不再实测；2026-12-11 用户裁决再次确认豁免，收尾口径收窄为门禁 + W7 定稿）**；门禁部分已跑：registry/LLM 全家 pytest、Console vitest、tsc 全绿；**收尾全门禁（2026-12-11 实跑）**：`pytest tests` **1142 passed / 4 failed**（四条全预存红、零新增，明细见过程与证据 2026-12-11 条目）、`ruff check backend tests` **All checks passed**、前端 build+vitest+tsc 链 exit 0（vitest **75 文件 / 1310 用例全过**、tsc 零错误） |
| W6 | 调优计划 W7 结论定稿记录（双档定稿指针、8900 注册切换 B 类移交口径）+ 本壳收尾（qed-closeout） | **已完成（2026-12-11）**：调优计划 W7 行定稿（双档定稿指针、身份名更正为 `qwen4-35b-a3b-64k`/`-128k`、ADR 化未触发、8900 `.env` 默认档位变更另立 B 类）；本壳按 2026-12-11 用户裁决收尾 Achieved，Retain 归档 `docs/history/plans/2026-12/` |

## 过程与证据

- **2026-12-08 立项（用户裁决四项）**：探索轮确认——① 调优计划 W3/W4/W5 已完成且 128K 档
  读数在案，唯一缺口是「64K + draft-mtp/2 + 更大 ncmoe」组合未测（ncmoe 24 无 MTP = 59.8 t/s
  @ 13143 MiB；ncmoe 20 + MTP/2 = 77.2 t/s @ 14805 MiB 贴 14.5 GB 上限）；② Strata 已于
  W6 判定不可用（8.9 t/s，显存守不住），用户确认保持待上线不探索；③ 文字模型基线确认 =
  Qwen4-35B-A3B 本地部署（llamacpp）。经四问裁决：保留 64K 原名 + 新增 `-128k`、默认/回退
  保持 64K、补测矩阵 ncmoe 22/24/26 × MTP/2、本轮立项登记 REQ-207（父任务 REQ-194）。
  同批登记台账行与本计划壳，零代码改动、零模型调用、零子项目 git。
- **2026-12-08 受影响面核账**：`tests/test_llm_registry.py` 现有「本地文字身份只剩两枚」「
  llamacpp 渠道只有 Qwen4」等单身份断言（约 10 处引用 `qwen4-35b-a3b`）需扩为双档口径；
  `llm-gateway.md` 身份目录表（首版两枚本地文字身份）需加 128K 行；`SLOT_CHANNELS` 为
  runtime 级不受影响；`STRATA_ONLINE_CHECKLIST` 引用 `IDENTITIES["qwen4-35b-a3b"].local["strata"]`
  保持原身份名不变。
- **2026-12-08 W2 先行落地（128K 身份不依赖 W1）**：`registry.py` 抽出
  `_QWEN4_LLAMACPP_BASE` 公共参数底座，新增 `qwen4-35b-a3b-128k` 身份（同一 GGUF、
  ctx 131072 / ncmoe 28，其余键与 64K 档全同）；`SLOT_LOCAL_FALLBACKS` 保持 64K 并补裁决注释。
  测试锚定：`test_llm_registry.py` 双档口径更新 + 新增
  `test_qwen4_128k_identity_registered_with_llamacpp_params`（两档参数差异必须仅 ctx/ncmoe）与
  `test_qwen4_default_and_fallback_stay_64k`；`pytest tests/test_llm_registry.py` **53 passed**；
  LLM 全家（gateway/clients/endpoints/model_manager/supervisor/call_log/qed_qwen_service）
  **235 passed**。前端 `Console.test.tsx` mock 选项扩为双档 + 新增模型选择流测试
  （选 128K → POST select {model}），vitest **33 passed**（npm test 经完整进程权限运行：
  vitest 加载 vite.config.ts 需子进程 spawn，Windows 沙箱在 workspace-write 下仍 EPERM，
  按 the agent harness 文档化边界逐级提权到 danger-full-access，仅此测试执行）。
- **2026-12-08 W1 真机补测（draft-mtp/2 × ncmoe 26/24/22 @ 64K，工具
  `tmp/lm-bench-1204/_q4_w1_mtp_sweep.py`，证据 `_w1_mtp_sweep.json`）**：
  - ncmoe=26：启动失败（`ggml-cuda.cu:117 CUDA error`，-lv 1 下错误原文被截断）——已安排
    -lv 3 定向复测取证；
  - ncmoe=24 + MTP/2：**首轮 56.04 t/s、复测 62.41 t/s（均 finish=length、存活），
    显存 13806 MiB（预算内，余 ~1 GiB）；RAM load 90% / 可用 2.99 GiB**；
  - ncmoe=22 + MTP/2：**首轮请求 1800s 超时，判不可用；RAM load 96% / 可用 0.99 GiB——
    RAM 是本组合的隐约束**（ncmoe 越小 GPU 占用越大但 RAM 省得越多，22 档反而先把系统
    页缓存挤爆：桌面负载 + engram 11.5 GiB 常驻 + CPU 专家层三者叠加）。
  - 判读：本日机器桌面负载（Chrome/Edge/DeepSeek Harness 等）使 RAM 水位远高于 12-06
    扫描日，读数整体承压；即便如此 **ncmoe 24 + MTP/2 稳态 62.4 t/s 仍优于 W3 定稿
    59.8 t/s（无 MTP），且显存 13806 在预算内、两轮生成存活**——64K 档维持
    `ncmoe 24 + draft-mtp/2`（现注册表值）为最合适档；MTP 在预算内档增益有限（+4.3%
    稳态）而非 W4 在 ncmoe 20 观察到的 +36%，RAM 压力下 CPU 专家读取墙盖过投机收益。
    ncmoe 22/26 均不可用（RAM 挤爆 / 启动失败，失败入分母不删）。
- **2026-12-08 W1 收口裁决（用户）**：当日桌面 RAM 波动过大（pre-start RAM 实测在 22%↔96%
  间往复；26 档首启失败被复测证实为 RAM 高压所致——RAM load 22% 时可启动，56.13/58.96 t/s，
  稳态劣于 24 档），读数环境不可控——**剩余矩阵与业务链回归不再实测**；64K 档采信 12-06
  W3/W4 定稿（`ncmoe 24 + draft-mtp/2`，注册表现值不变）+ 12-08 局部读数（24 档预算内、
  两轮存活），128K 档采信 12-06 W3 128K 定稿（`ncmoe 28 + draft-mtp/2`）。S1 的
  「22/24/26 各一轮读数」按该裁决以「24 档读数 + 两方向不可用证据」收口，S5 业务链回归
  同步豁免——两处与冻结判据的偏差在收口时逐条对照复述，不擅自改写判据。补测证据全部
  Retain（`_q4_w1_mtp_sweep.py` / `_w1_mtp_sweep.json` / `_w1_mtp_server.log`）。
- **2026-12-08 收口裁决（用户，ask 四选一）**：REQ-207 **保持进行中**——双档定稿、注册表
  落地与文档沉淀保持已落地状态；S1/S5 偏差记录在案不关行，待环境干净（桌面 RAM 波落）
  时补一轮业务链回归后再按判据全额收口。契约门禁本轮 138 passed / 4 failed 全为既有问题
  （ADR 0039 死链、code-map 未映射模块、StatusBadge 过程编号、req192 两计划未登记 todo，
  2026-11-26 feat002 计划日志已记录在案），本轮零新增失败；ruff 全绿。
- **2026-12-08 显示改名（用户第二轮裁决）**：用户实报下拉「只能看到 Qwen4-35B-A3B IQ4_XS模型」
  ——原 2026-12-07 长 label 在窄下拉被截断成两档难分；裁决＝下拉直接显示
  `qwen4-35b-a3b-64k` / `qwen4-35b-a3b-128k`。落地：64K 身份 `qwen4-35b-a3b` 改名
  `qwen4-35b-a3b-64k`，双档均不声明 label（display_label 回退身份名），备注 description
  分档标注；新增 `LEGACY_IDENTITY_ALIASES` 兼容映射（旧 `.env`/manifest 值不静默回退
  qwen-plus）；`.env` QED_MODEL 显式改新名（manifest.active 已是 -128k 无需迁移）；
  `SLOT_LOCAL_FALLBACKS`/`STRATA_ONLINE_CHECKLIST`/测试/两设计文档同步。
- **2026-12-11 收尾裁决与逐条对照（用户原话「S1 64K 档补测读数 可以PASS，64K和128K已经找到相当合适的挡位实测正常，后续再做新任务优化即可，S5 业务链回归 + 门禁 + W7 定稿不用该任务全部完成，就只需要门禁 + W7 定稿即可；现在已经可以收尾了，现在开始执行」）**：
  - **S1 达成**：64K 档补测按 2026-12-08 收口裁决闭环——ncmoe 24 + draft-mtp/2 两轮存活预算内（13806 MiB / 62.4 t/s），ncmoe 22/26 不可用证据入分母（`_w1_mtp_sweep.json`）；64K/128K 双档均有合适实测挡位（128K＝ncmoe 28 + MTP/2：13520 MiB / 64.16 t/s 受控读数、12-09 在线解码中位 53.54），用户裁决「相当合适的挡位实测正常」，后续优化方向另立新任务承接。
  - **S2 达成**：注册表双身份 `qwen4-35b-a3b-64k`（默认/回退）与 `qwen4-35b-a3b-128k`（同 GGUF、仅 ctx/ncmoe 差异），`SLOT_LOCAL_FALLBACKS` 指向 64K，strata 上线前置不变；`pytest tests/test_llm_registry.py` **53 passed**。
  - **S3 达成**：控制台文字模型下拉两档可选、按身份名显示（2026-12-08 改名裁决、双档无 label），选中值与回退行为测试锚定（`Console.test.tsx` 双档 mock + 128K 选择流程用例，vitest 全绿）。
  - **S4 达成**：`local-model-management.md`「Qwen4 双档定稿参数」节与 `llm-gateway.md` 身份目录双档沉淀，与注册表/脚本预设逐字段核对零冲突（W3 核账零改动）。
  - **S5 达成（口径按本裁决收窄为门禁 + W7 定稿）**：业务链回归豁免（2026-12-08 裁决 + 本次再确认）；**收尾全门禁实跑**——`pytest tests` **1142 passed / 4 failed in 130.29s**（四条全预存红、零新增：code-map StatusBadge 过程编号 REQ-193、未映射模块 scripts/qwen4_server.py + CourseChain/courseChainLayout + KnowledgeGraph/graphLayout REQ-192、knowledge-point-exploration-ui.md 的 ADR 0039 死链、todo/plan 镜像测试五个他任务计划文件失配）；`ruff check backend tests` **All checks passed**；前端 `npm run build && npm test -- --run && npx tsc --noEmit` 链 **exit 0**（vitest **75 测试文件 / 1310 用例全过**、tsc 零错误；build 成功由 `&&` 链语义证明——vitest 仅在 build 成功后执行）。
- **归档终态契约门禁复跑（2026-12-11，壳移入 `docs/history/plans/2026-12/` 后）**：`pytest tests/contract` **4 failed / 138 passed（15.89s）**——四条失败与收尾前全量跑逐条同 ID、零新增；镜像测试多余集合为五个他任务计划文件（REQ-192 原型 ×2、检索评分、检索准入、领域字段重写），不含本壳；死链测试仅报既有 ADR 0039 链接，本壳改基后全部解析。

## 验证与验收

- W1 每档读数（显存 MiB / TPS / 是否崩溃）落本节过程与证据，失败档不入定稿但入分母；
  定稿档复跑一轮确认稳定后再写死参数。
- W2/W3 以 `pytest tests/test_llm_registry.py tests/test_llm_gateway.py tests/test_qed_qwen_service.py`
  定向回归；真机读回判据按设计文档「真机读回判据」节（`/slots` 的 `n_ctx` + 进程命令行）。
- W4 双档参数与注册表/脚本预设逐字段对照零冲突；证据指针可达（链接与 tmp 路径存在）。
- W5 业务链墙钟与基线对照（豁免，见过程与证据 2026-12-08/12-11 裁决）；门禁命令按[开发指南](../../../guides/development.md)命令矩阵执行并展示输出。

## 回滚

注册表与脚本改动按 git 差异可控（单身份回退＝删 128K 条目 + 恢复原断言）；设计文档改动随
收口同步；模型文件与引擎不动。补测实验后恢复原加载态（64K 定稿档或实验前在跑档）。

## 关闭与归档

REQ-207 行内 S 条目全部达成且门禁全绿后按 Achieved 关闭；壳 Retain 归档（双档参数档案是
后续部署与调优的引用正本）。8900 注册切换后的 `.env` 默认档位如需变更另立 B 类任务承接。

**2026-12-11 收尾执行记录（用户裁决）**：S5 口径按裁决收窄为门禁 + W7 定稿（业务链回归豁免），
本壳按 **Achieved** 关闭；todo REQ-207 行原子移入 `docs/trackers/completed.md`（S 列零改写，
ADR 0023）；本壳 Retain 归档 `docs/history/plans/2026-12/`（壳内相对链接已同步改 `../../../`
前缀）；父任务 REQ-194 与调优计划 `2026-12-05-qwen4-deployment-tuning.md` 均保持进行中
（其各自关闭条件未由本裁决触发）；零 git commit/push。
