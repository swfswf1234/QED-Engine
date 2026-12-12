# Qwen4-35B-A3B 本地部署实测与调优（qwen4-deployment-tuning）

状态：In Progress
长期滚动：探索与调优记录（2026-12-05 用户裁决：非一次性计划，豁免 todo 镜像治理；按滚动复核持续，不随单轮关闭）
最后更新：2026-12-09
任务类型：C
关联 ADR：无（探索中；选型经用户 2026-12-05 裁决确认，稳定后视需要另立 ADR）
关联设计：[本地模型管理](../design/local-model-management.md)、[LLM 网关](../design/llm-gateway.md)
关联 Tracker：`docs/trackers/todo.md` REQ-174（父任务：REQ-194）
归档判定：Retain（部署参数、调优读数与失败分母全部保留）

> **定位声明**：本文档是**长期探索/调优记录**，不是一次性计划——随 Qwen4 调优探索
> 持续更新，不随单轮任务完成归档（豁免 `test_todo_plan_rows_exactly_mirror_active_plan_bodies`
> 镜像治理，2026-12-05 用户裁决，豁免依据写于守护测试 standing 集合）；计划元数据
> 与 section 完整性仍受 `test_plan_governance` 校验。选型结论（Qwen4-35B-A3B 为
> 本地文字模型默认、9B/GSQ 退役）由 2026-12-05 用户裁决确认并记录于 REQ-174。

## 定位与边界

REQ-174（2026-11-17 三款初筛 + 12-03 双模型档 + 12-04/05 Qwen4 部署）确认
**Qwen4-35B-A3B（unsloth UD-IQ4_XS）为本地文字模型默认（llamacpp 渠道），9B Q8 与
GSQ IQ3_S 退役**（用户 2026-12-05 裁决；旧 ADR 0045 已撤销，结论以本探索计划承载，
稳定后再议 ADR 化）。本计划承载 Qwen4 的**持续实测与调优**：机器资源定谳、Engram
冷页修复、专家分层、MTP 投机解码、服务稳定性与业务回归。

边界：不改子项目代码；`.env` 业务默认与 8900 注册表切换另立 B 类任务承接；
调优实验遵循 REQ-174 既有纪律（单模型驻留、冻结样本、失败入分母、实验后恢复原状）。

## 机器资源定谳（2026-12-05 实测）

| 项 | 读数 | 方法/证据 |
| --- | --- | --- |
| GPU | RTX 4080，16 376 MiB，compute capability 8.9 | nvidia-smi |
| 驱动 / CUDA | Driver 595.95 / **CUDA 13.2**（驱动级），nvcc 工具链 12.2 | nvidia-smi / nvcc --version |
| 运行时 | llama.cpp CUDA 12.4 构建（cudart64_12.dll），驱动 13.2 向下兼容 ✓ | 本机实测跑通 |
| RAM | 31.69 GiB 总 / 可用 20–25 GiB（随桌面负载波动） | GlobalMemoryStatusEx |
| 内存带宽 | **实测 ~29 GB/s**（单线程 memcpy 读+写 4 轮最佳） | `tmp/lm-bench-1204/_mem_bw.py` |
| 内存代际 | DDR4 双通道（29 GB/s 落在 DDR4-3200 实测区间 28–34；DDR5-5600 应为 45–60） | 带宽实测判定 |
| 平台 | HP OMEN 台机（SKU 7F6R6PA#AB2，主板 8A96，13 代 Raptor Lake） | 注册表 SMBIOS |

**上限结论**：MoE 逐 token 专家读取是 DDR4 带宽墙——每 token 需从 RAM 读约 350 MB
激活专家（40 层 × 8.8 MB），理论解码下限 ~9 ms/tok；当前 41–43 TPS（~24 ms/tok）
说明 GPU 侧权重读取 + 固定开销约占其余时间。专家层部分回收 GPU（ncmoe）是唯一
大幅提速路径；MTP 投机解码是第二路径（+15–30% 预期）。

## 已定稿基线（2026-12-05，REQ-174 交付）

- 模型文件：`model/qwen/`（UD-IQ4_XS 两分片 19.11+10.73 GiB + engram-IQ4_NL 10.73 GiB，
  SHA-256 已留档）；引擎：llama.cpp b12977 CUDA 12.4（`tmp/lm-bench-1204/llamacpp/`）；
  启停：`scripts/qwen4_server.py`（端口 8905）。
- 启动参数：`-c 24576 -fa on -ctk q8_0 -ctv q8_0 --cpu-moe --load-mode none -ub 2048
  -ngl 999999 --ple <engram> -np 1 --no-mmproj`。
- 基线读数：稳态 41–43 TPS（热身后）；engram 冷页首跑 ~320s/6 TPS；业务链
  B-domain 132s + B-courses 214s（10 门课一次通过）；24K 为生产适配档
  （业务输入 1.3–3.2K token + 生产 max_tokens≥16384）。
- 已否证项：`--n-cpu-moe N` 数字形式触发 GGML 断言崩溃；MTP depth≥2+多 slot 有
  CUDA bug（#33673，单 slot 不触发）；`--load-mode none` 不影响 engram（--ple 分片
  始终 mmap，官方 mmap+lazy 对照 41.8 vs 41.65 TPS 无差异）；默认思考烧 token
  （必须 `reasoning_effort=off`）。

## 前置条件

- 用户 2026-12-05 裁决授权：Qwen4 部署调优、ADR 0045 撤销、REQ-174 归档口径维持。
- 模型文件与引擎已就位（REQ-174 W7 交付）；实验遵循单模型驻留、失败入分母、
  实验后恢复原加载态；临时证据落 `tmp/lm-bench-1204/`，不入业务库。
- 换参数启动前核对显存/RAM 空闲（nvidia-smi + GlobalMemoryStatusEx）；OOM 不强行制造。

## 调优工作项（探索中）

### T1 Engram 冷页消除（高优先）

- 假设：冷页 6 TPS 的根因是 lazy tensor（>4 GiB 张量默认 lazy，逐行从 SSD 按需读，
  页缓存被驱逐后回落 SSD）；`--lazy-mode off -ot per_layer_token_embd=CPU` 可令
  engram 启动时常驻 RAM，代价 +11.5 GiB。
- 前提：RAM 预算 = 主体 17.2 + engram 11.5 + 系统 ≈ 30+ GiB——**必须与 T2 专家
  回收合并执行**，否则 32 GiB 装不下。
- 验收：热身成本从 320s 降到加载期一次性；首轮输出 TPS 即达 40+ 档。

### T2 专家层回收 GPU（ncmoe 扫描，高优先）

- 假设：每层专家 ~0.27 GiB；前 N 层留 CPU（`-ncmoe N`），其余 40-N 层专家随层进
  GPU。N=12 时显存约 4+28×0.27+KV 0.2+缓冲 0.7 ≈ 12.5–13.5 GiB，RAM ≈ 19 GiB。
- 预期：CPU 每 token 读量 350 MB→100 MB，解码 25ms→18–19ms ⇒ 50–60 TPS。
- 步骤：先读启动日志 CUDA0/CPU model buffer size 校正每层估算 → N 逐档递减直到
  ~14 GiB 或 OOM → 每档记 TG → 退回最优。
- 已知约束：`--n-cpu-moe N` 数字形式在本机 b12977 触发 GGML 断言（W7 已证），
  需先验证 `-ncmoe`（等价新写法）是否绕开该断言；若同样崩溃，此路线阻塞待上游修复。
- MoE 热专家缓存（`--moe-cache-mib`，b11480+）：二步实验备选
  （`-ncmoe 20 --moe-cache-mib 3000`），不作为主方案——RAM 预算回到 26 GiB 风险区，
  且命中率 <60% 在慢 PCIe 上倒退。

### T3 MTP 投机解码（中优先，不用等上游修复）

- 依据：#33673 崩溃条件是 **depth≥2 且 --parallel 2**；报告者对照矩阵里
  **-np 1 + depth 3 全程存活**。unsloth 实测 depth 2 为最佳默认（约 1.3x，
  接受率 depth1 0.89 / depth2 0.68）；另有单流用户仅 +10–13%。
- 实验：`-np 1 --spec-type draft-mtp --spec-draft-n-max 2`；不稳则降 depth 1。
- 复现性注意：greedy+量化 target 的投机解码有过输出不一致报告（#25618），
  **批量数学任务（temperature=0 冻结复现）先关 MTP**，探索性任务再开。

### T4 服务看门狗（服务稳定性）

- 背景：空闲数分钟 ucrtbase 0xc0000409（CRT abort 路径，非真栈溢出）；
  最接近上游 issue：#31245（set_prompt_last GGML_ASSERT）与 #32580（长流式崩），
  均未确证与 idle 场景对应——需自取证。
- 措施：① `qed_qwen_service.py` 增加 `--watchdog SEC`（缺省 30s）心跳保活 + 失败自动重启，
  同时承担 T1 之后的页缓存保温；② 复现时用 `-lv 4` 日志 + WER LocalDumps
  minidump 抓 assert 原文，若确证为上游 bug 则带证据提 issue。
- 验收：服务连续空置 30 分钟后仍可用（自动恢复 ≤60s）。
- **落地（2026-12-06）**：`--watchdog [SEC]` 已实现——每 SEC 秒发 1 tok 心跳，
  连续 3 次失败即判定失活并调用 `_restart_backend`（停当前后端含 LM Studio → 按原参数重启），
  重启失败退出码 1 不静默吞；Ctrl+C 正常退出。契约测试
  `test_watchdog_restarts_after_consecutive_failures` /
  `test_watchdog_returns_nonzero_when_restart_fails` 锚定行为。
  运行方式：`python scripts/text-model/qed_qwen_service.py start --backend llamacpp --profile 64k --watchdog 30`。

### T5 业务回归与上下文扩展（低优先）

- 24K→32K/64K 档扫描（KV f16 vs q8 在 ncmoe 布局下重估）；
- 业务链（domain@v9→courses@v9）每轮调优后回归一次，对照基线 5.8 分钟；
- A 臂引号转义缺陷确认 Tracker repair 链路兜底有效性（不在本计划改代码）。

## 范围与非目标

范围＝Qwen4-35B-A3B 在本机（RTX 4080 / DDR4 32GB / llama.cpp b12977+）的推理调优、
服务稳定性与业务回归；实验证据落 `tmp/lm-bench-1204/` 与本计划。
非目标：不改子项目代码；不修改 `.env` 业务默认与 8900 注册表（另立 B 类任务）；
不做跨模型再评测（REQ-174 已定谳）；不做大规模质量榜单。

## 目标与成功标准

把 Qwen4-35B-A3B 在本机调到资源上限内的最优：消除 Engram 冷页、专家层显存/内存
分层收益定谳、MTP 投机解码收益定谳、服务 idle 稳定性可自动化兜底。验收判据正本见
todo REQ-174 行（父任务 REQ-194）；各工作项的完成判定见上方各节「验收」句与
「验证与验收」节。

## 工作项

| 条目 | 交付 | 状态 |
| --- | --- | --- |
| W1 | 部署定稿 + 基线读数 + 业务链两轮（REQ-174 W7 交付物） | 已完成 |
| W2 | 机器资源定谳（CUDA/内存代际/带宽上限） | 已完成 |
| W3 | T1+T2 合并实验（Engram 常驻 + ncmoe 分层扫描） | **已完成 2026-12-06**：冷页消除，59.8 t/s @ 13143 MiB |
| W4 | T3 MTP 单 slot 实验 | **已完成 2026-12-06**：+36%（56.8 → 77.2 t/s @ ncmoe 20） |
| W5 | T4 看门狗 + idle 崩溃取证 | **已完成 2026-12-06**：`--watchdog` 心跳保活 + 自动重启落地 |
| W6 | T5 回归与上下文扩展 | **Strata 路线已判定不可用（2026-12-08）**：128K/256K 两档均守不住 14.5 GiB 且 TPS 8.9（基线 64.16）；llama.cpp 侧 64K/128K 档已测；64K+MTP/2 组合补测局部完成（2026-12-08，桌面 RAM 波动致矩阵不完整，用户裁决采信 12-06 定稿，见 REQ-207 壳）；业务链回归未做 |
| W7 | 结论定稿（必要时 ADR 化）+ 8900 注册切换 B 类任务移交 | **已完成（2026-12-11 定稿，随 REQ-207 收尾）**：双档定稿身份为 `qwen4-35b-a3b-64k`（默认/回退，ncmoe 24 + draft-mtp/2）与 `qwen4-35b-a3b-128k`（同 GGUF，ncmoe 28 + MTP/2），参数档案与调优结论定稿于[本地模型管理](../design/local-model-management.md)「Qwen4 双档定稿参数」节与 [LLM 网关](../design/llm-gateway.md) 身份目录；定稿过程与逐项证据见 [REQ-207 壳](../history/plans/2026-12/2026-12-08-qwen4-dual-profile-consolidation.md)；ADR 化未触发（选型结论由设计文档承载）；8900 注册切换后的 `.env` 默认档位如需变更另立 B 类任务承接；业务链回归经 2026-12-08/12-11 用户裁决豁免；后续档位优化（如 128K ncmoe 28 探索读数）另立任务 |

## W3/W4/W5 实测读数（2026-12-06 真机扫描）

统一参数底座：`ctk/ctv q8_0`、`load_mode none`、`ub 2048`、`threads 24`、`parallel 1`、
`lazy_mode off`、`override_tensor per_layer_token_embd=CPU`、`ple <engram>`。

| 档位 | ncmoe | MTP | ctx | 显存 | 首轮解码 | 结论 |
| --- | --- | --- | --- | --- | --- | --- |
| 基线（W1） | `--cpu-moe`（全留 CPU） | 无 | 24576 | ~4.5 GiB | **6.48 t/s** | 冷页未消，对照基准 |
| W3-a | 12 | 无 | 65536 | 16016 MiB | 45.13 t/s（崩） | 顶满 16 GB，解码期崩溃 |
| W3-b | 16 | 无 | 65536 | 14988 MiB | 70.40 t/s | 超预算，贴上限 |
| W3-c | 20 | 无 | 65536 | 13353 MiB | 56.76 t/s | 预算内，但余量小 |
| **W3 定稿** | **24** | 无 | **65536** | **13143 MiB** | **59.83 t/s** | **64K 档定稿（预算内最优）** |
| W4 | 20 | draft-mtp/2 | 65536 | 14805 MiB | **77.24 t/s** | +36%，但显存贴 14.5 GB 上限 |
| W3 128K | 28 | draft-mtp/2 | 131072 | 13520 MiB | 64.16 t/s | 128K 档定稿 |

关键结论：

1. **冷页已消除**：`lazy_mode off` + `override_tensor per_layer_token_embd=CPU` 令 engram
   启动即常驻 RAM，首轮解码直接进 40–70 t/s 档，基线 320s/6 t/s 的热身固定成本消失。
2. **ncmoe 是显存主变量**（每层专家约 0.27 GB）：12→顶满崩、20→77.2 t/s 但余量 0.5 GB、
   24→59.8 t/s 且留 1.3 GB 余量。**定稿 24**（吞吐换稳定，符合「服务稳定可用」优先）。
3. **MTP 收益确认 +36%**（56.76 → 77.24 t/s @ ncmoe 20），draft 接受率 0.68–0.75，
   与 unsloth 实测一致；`--parallel 1` 下单 slot 全程存活，未触发 #33673。
4. **`ctk/ctv q8_0` 是预算前提**：缺它 64K 档 KV 涨约 2.4 GB，`ncmoe 12` 直接顶满 16 GB。
5. **`--n-cpu-moe N` 数字形式不再崩溃**：b12977 的 `-ncmoe N` 正常工作，W1 记录的
   「GGML 断言」约束在新写法下已不成立（`--cpu-moe` 保留为旧基线回退）。
6. **idle 崩溃**：扫描期间两次「加载成功后生成即崩」均发生在显存顶满档（ncmoe 12/20 贴限），
   预算内档（24/28）连续多次生成无异常；W5 看门狗已落地兜底。

## W6 Strata 路线判定（2026-12-08，不可用）

**背景**：探索 Strata 作为 llama.cpp 之外的第二条部署路线，目标 128K / 256K 两档，
硬约束显存 ≤ 14848 MiB，对照基线 llama.cpp 128K 档 64.16 t/s / 13520 MiB。

**环境事实**（前一轮调查 + 本轮确认）：
- 必须用 **0.1.76** 的 `strata.exe`（`tmp/strata/components/shapes/q4_lite/engine/`）；
  0.1.73 版跑该 pack 报 `native experts: expert geometry is not whole blocks`。
- **无子命令**，直接传 flag（`strata generate --pack ...` 报 `unknown argument: generate`）。
- `--expert-cache auto` 必需，缺它同样报 `expert geometry is not whole blocks`。
- 走既有预处理产物（pack + trunk40 + expert-profile-40x256.bin），未复制/改名/下载模型。

**实测（7 次运行，`--max-new 128`，`--tokens 1,2,3`）**：

| 档 | ctx | kv-resident | 峰值显存 | 超线 | decode TPS | 判定 |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | 131072 | 32768 | 14737 / 14779 / **15234** | 3 次中 1 次 | 8.99 / 8.88 / 13.14 | **失败（不稳定）** |
| A2 | 131072 | 131072（全驻留） | 14728 | 未超 | 8.89 | 样本不足，仅参考 |
| B1 | 262144 | 32768 | 14733 / **15083** / **15077** | 3 次中 2 次 | 8.94 / 8.71 / 8.85 | **失败（不稳定）** |

**结论：两档均不可用。**
1. **显存守不住**：A1/B1 各 3 次运行分别有 1 次、2 次超 14848 MiB（超 386 / 235 / 229 MiB），
   属稳定复现的溢出而非噪声。全部运行 exit 0（无崩溃），但超线即硬失败。
2. **TPS 远低于基线**：8.9 vs 64.16，**慢 7.1 倍**。不是配置问题——Strata 的 expert cache
   在 16 GB 卡上只放得下 5995–6384 / 10240 slot（约 60%），其余专家留 pinned RAM 走 PCIe
   按需读（日志实测每层 0.32–0.34 个 distinct expert 走 PCIe），decode 自然掉到个位数。
3. **回退无意义**：任务书回退序列里只有「提 `--vram-reserve-mib` 至 2048」能真正压峰值
   （它让 `--expert-cache auto` 少算 slot），但代价是 cache 更小、TPS 更低。而降
   `--kv-resident` / 换 `--kv q4_0` 只能省 300 MiB 以内（KV 仅占 1.29 GiB），且都会
   增加 PCIe 读取使 TPS 更差。**即使压进 14848，也满足不了「TPS 优于 64.16」这条候选门槛**，
   故未执行回退（未跑的组合不计入分母，已在此显式声明）。

**决策**：本地文字模型继续走 llama.cpp（W3/W4 定稿配置）；Strata 保留为「大显存卡」备选路线，
**不在 16 GB 卡上继续投入调优**。证据全部落 `tmp/lm-bench-1204/strata/`
（`05-flag-semantics.md`、`07-results.md`、各档 run.log/samples.csv/summary.json、`run-arch.ps1`）。

## 过程与证据

- **2026-12-05 计划建立**：用户裁决——ADR 0045 撤销（已删除并同步 ADR 索引，
  下一个可用编号回到 0045）、REQ-174 保持归档口径（前三款实测），Qwen4 部署与
  调优移入本计划；外部调优分析（lazy-mode/ncmoe/MTP 安全矩阵/moe-cache）经用户
  提供并入 W3–W5 实验设计。
- **2026-12-06 W3/W4/W5 落地（本轮）**：真机扫描 7 档（ncmoe 12/16/20/24/28/30 ×
  ctx 64K/128K × MTP 开/关），读数见上方「W3/W4/W5 实测读数」表。同轮修复两处阻塞：
  ① **启动失败根因**——脚本运行时解析回退到 LM Studio 自带后端（2.71.0），该构建不认识
  `--ple`，`error: invalid argument: --ple` 立即退出；改为优先仓库内置 `model/llamacpp-b12977/`。
  ② **LM Studio 后端不可用根因**——本机 LM Studio 开启 API token 认证，脚本探活未带
  `Authorization: Bearer` 头，`/api/v0/models` 返回 `invalid_api_key`，被判为「server 启动超时」；
  改为统一带 token，并把 401/403 视为「LM Studio 在位」。两处均补 TDD 契约。
- 机器资源定谳：CUDA 驱动 13.2（595.95）、RTX 4080 cc 8.9、DDR4 双通道实测
  29 GB/s（`tmp/lm-bench-1204/_mem_bw.py`）；cudart 12.4 构建在驱动 13.2 下正常
  （本机已跑通全部基线）。
- 基线与已否证项：见「已定稿基线」节，证据在 `tmp/lm-bench-1204/`
  （hashes/idle-test/mmap-test/final2/raw-q4 等）。
- **2026-12-08 W6 Strata 路线**：按 `05-flag-semantics.md` 先做语义确认（发现无子命令、
   必须 0.1.76 引擎、`--expert-cache auto` 必需），再跑 A1/A2/B1 三档共 7 次，
   读数与判定见上方「W6 Strata 路线判定」节。证据 `tmp/lm-bench-1204/strata/`。
- **2026-12-08 W1 64K+MTP 组合补测（REQ-207 承载，矩阵不完整收口）**：工具
  `tmp/lm-bench-1204/_q4_w1_mtp_sweep.py`，证据 `_w1_mtp_sweep.json`（失败档入分母不删）。
  读数：ncmoe 24 + MTP/2 → 13806 MiB / 首轮 56.04 / 稳态 62.41 t/s（两轮存活，RAM load 90%）；
  ncmoe 22 + MTP/2 → RAM 挤爆（load 96% / 可用 0.99 GiB）首轮 1800s 超时，判不可用；
  ncmoe 26 + MTP/2 → 桌面 RAM 高压下首启 CUDA error（ggml-cuda.cu:117，错误原文被截断），
  RAM 清闲（load 22%）后可启动：56.13 / 58.96 t/s，劣于 24 档。结论：64K+MTP 组合的隐约束是
  **RAM**（engram 11.5 GiB 常驻 + CPU 专家层 + 桌面负载），MTP 在预算内档稳态增益有限
  （+4.3%）而非贴限档的 +36%；64K 维持 `ncmoe 24 + draft-mtp/2` 定稿。**用户裁决
  （2026-12-08）**：当日桌面 RAM 波动过大（40%↔96% 往复）、读数环境不可控，剩余矩阵与
  业务链回归不再实测，采信 12-06 W3/W4 定稿 + 12-08 局部读数，收口进设计文档
  （[REQ-207 壳](../history/plans/2026-12/2026-12-08-qwen4-dual-profile-consolidation.md)）。

## W3 标准重优化补测（2026-12-09，基于 W3 底座重测 ctx/ncmoe/MTP 组合）

用户诉求：暂不看 W4 与 W3 128K 旧结论，基于 W3 统一参数底座重测「64K ncmoe=28+MTP」
与「128K ncmoe=32+MTP / ncmoe=28」，核对显存是否落在 13.1 GB / 13 GB 附近并读 TPS；
先保证服务正常，再逐步优化性能。

方法：复用 W3/W4 统一底座（`ctk/ctv q8_0`、`load_mode none`、`ub 2048`、`threads 24`、
`parallel 1`、`lazy_mode off`、`override_tensor per_layer_token_embd=CPU`、`ple engram`、
`fa on`、`ngl 999999`、`no-mmproj`），MTP on＝`draft-mtp/2`；每项 2048 tokens 两轮
（first/second），记加载后与每轮后显存、两轮 TPS、存活。工具 `_q4_w3_reopt_sweep.py`，
证据 `_w3_reopt_sweep.json`、`_w3_reopt_sweep_64k-clean-20261209.json`、
`_w3_reopt_sweep_128k32-clean-20261209.json`。

| 档位 | ncmoe | MTP | ctx | 峰值显存 MiB | 墙钟 TPS 首/稳 | 解码 TPS 首/稳 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 64K | 28 | on | 65536 | 11973 | 50.14 / 52.94 | 55.10 / 53.17 | 两轮存活；~11.7 GiB，低于 13.1 GB 预期约 1.4 GB |
| 128K | 32 | on | 131072 | 11979 | 45.45 / 47.08 | 50.34 / 47.29 | 两轮存活；加载 ~8 分钟（RAM 96%），~11.7 GiB，低于 13 GB 预期 |
| 128K | 28 | off | 131072 | 11554 | 47.75 / 51.02 | 51.82 / 51.15 | 两轮存活；~11.3 GiB |
| 128K | 28 | on | 131072 | 13633 | 50.49 / 52.45 | 54.65 / 52.66 | 两轮存活；~13.3 GiB，吻合 13 GB 预期；TPS 优于 ncmoe 32 档 |

结论：

1. **服务正常**：四档均成功加载、2048 tokens 两轮生成 `finish=length` 且存活；实验后停服恢复原状（机位实测 clean，RAM 26 GiB 可用 / GPU 1033 MiB）。
2. **显存预期核对**：64K ncmoe=28+MTP 实际 ~11.7 GiB（峰值 11973 MiB）而非 13.1 GB，低约 1.4 GB；128K ncmoe=32+MTP 实际 ~11.7 GiB（11979 MiB）而非 13 GB；128K ncmoe=28+MTP 实际 ~13.3 GiB（13633 MiB），与 13 GB 预期吻合。
3. **TPS 与取舍**：128K 档 ncmoe=28+MTP（稳态解码 52.66）优于 ncmoe=32+MTP（47.29）且显存仍在 14.5 GB 预算内；ncmoe=32 多回收 4 层只省 ~1.7 GB 却慢约 10%、加载受 RAM 挤压拖到 ~8 分钟，不值得。64K 与 128K 的 ncmoe=28+MTP 解码 TPS 几乎持平（53.17 vs 52.66），差异主要是 128K KV 多占 ~1.8 GB。
4. **工具链缺陷（已修）**：首轮扫描发现 `taskkill /F` 对本机 llama-server 报 `Access denied`，残留进程同时持 8905 端口与 RAM 污染读数；改用 PowerShell `Stop-Process -Force`＋端口归属校验＋RAM 回落确认后重跑。污染数据另存 `_w3_reopt_sweep_contaminated-20261209.json` 入分母不删。
5. 本轮为探索读数，未改注册表／设计文档参数。后续优化方向：64K 显存尚有 ~3 GB 余量，可向下试 ncmoe 24/26 + MTP 找预算内更高 TPS（需桌面 RAM 清闲，以排除 W1 观察的 RAM 隐约束）。
6. **CLI 直启路径修复（2026-12-09，TDD）**：核验正式 128K 部署时发现 `qed_qwen_service.py::_resolve_model_path` 拿 `manifest.active=qwen4-35b-a3b-128k` 当目录名，但模型实际在 `model/qwen/qwen4-35b-a3b/`，CLI `start --profile 128k`（不带 `--gguf`）会报「模型目录不存在」。已改为对带档位后缀的身份名去 `-<数字>k` 后缀回落规范目录（8900 路径显式传 `--gguf`，本就不受影响；`manifest.serve` 按用户裁决保持 64K 默认不变）。契约 `test_resolve_model_path_profile_suffixed_identity` / `test_resolve_model_path_missing_dir_still_raises` 先红后绿，全套 `test_qed_qwen_service.py` + `test_llm_registry.py` **100 passed**。
7. **正式 128K 部署真实 TPS（2026-12-09 17:00，用户控制台使用中）**：服务由 8900 于 16:10:38 以本档参数启动（`logs/llama-server-5001.log` 启动行核验：ctx 131072 / ncmoe 28 / q8_0 / draft-mtp/2）。只读解析当前会话日志（脚本 `_parse_live_tps.py`，不干扰用户请求）：14 个实质生成（≥32 tok）**解码 TPS min 48.78 / 中位 53.54 / 均值 54.03 / max 58.47**；其中 43K prompt 的长上下文请求 48.78 t/s，与受控实测稳态 52.66 t/s 同区间（长 KV 与桌面负载略降）。显存 ~14190 MiB（含桌面基线）。

## 验证与验收

每轮调优后：① 稳态 TPS 对照基线 41–43；② 业务链双步墙钟对照 5.8 分钟；
③ 冻结样本输出与基线一致（temperature=0 复现项；开 MTP 的探索项单独标注）；
④ 实验后恢复原加载态。全部读数落本计划过程与证据节，失败入分母不删。

## 回滚

模型文件与引擎均在 `model/qwen/` 与 `tmp/lm-bench-1204/llamacpp/`，不进系统目录；
`.env` 与 8900 注册表未动，无需回退。`qwen4_server.py` 参数变更按 git 差异可控。

## 关闭与归档

调优收益收敛（连续两轮无显著提升）或用户裁决停止时收口：结论定稿、必要时
ADR 化选型与参数档案、8900 注册切换移交 B 类任务；本计划按 Retain 归档。
