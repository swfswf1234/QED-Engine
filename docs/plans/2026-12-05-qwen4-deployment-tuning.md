# Qwen4-35B-A3B 本地部署实测与调优（qwen4-deployment-tuning）

状态：In Progress
长期滚动：探索与调优记录（2026-12-05 用户裁决：非一次性计划，豁免 todo 镜像治理；按滚动复核持续，不随单轮关闭）
最后更新：2026-12-16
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
| W6 | T5 回归与上下文扩展 | **Strata 路线原判「不可用」（2026-12-08）已被 W8 推翻**：原判定把瓶颈归给 expert cache 覆盖率，实为 PLE 表 I/O 模式；llama.cpp 侧 64K/128K 档已测；64K+MTP/2 组合补测局部完成（2026-12-08，桌面 RAM 波动致矩阵不完整，用户裁决采信 12-06 定稿，见 REQ-207 壳）；业务链回归未做 |
| W7 | 结论定稿（必要时 ADR 化）+ 8900 注册切换 B 类任务移交 | **已完成（2026-12-11 定稿，随 REQ-207 收尾）**：双档定稿身份为 `qwen4-35b-a3b-64k`（默认/回退，ncmoe 24 + draft-mtp/2）与 `qwen4-35b-a3b-128k`（同 GGUF，ncmoe 28 + MTP/2），参数档案与调优结论定稿于[本地模型管理](../design/local-model-management.md)「Qwen4 双档定稿参数」节与 [LLM 网关](../design/llm-gateway.md) 身份目录；定稿过程与逐项证据见 [REQ-207 壳](../history/plans/2026-12/2026-12-08-qwen4-dual-profile-consolidation.md)；ADR 化未触发（选型结论由设计文档承载）；8900 注册切换后的 `.env` 默认档位如需变更另立 B 类任务承接；业务链回归经 2026-12-08/12-11 用户裁决豁免；后续档位优化（如 128K ncmoe 28 探索读数）另立任务 |
| W8 | Strata 路线复核 + 资源分配定谳（2026-12-15） | **已完成 2026-12-15**：定位真瓶颈为 PLE 表 I/O（`direct` 11.7 / `mmap` 10.0 / **`ram` 35.9 冷·106.1 热**）；64K + `--ple-io ram` 实测 **51.8 冷 / 109.6·129.3·144.7 热 t/s**，超 llama.cpp 59.5–63.3；产出显存/内存/磁盘逐项分配分解与四项后续优化方向（见下方「W8 Strata 路线复核与资源分配定谳」）；服务已在 5001 上线，监控端点全表见 W8-5 |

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

## W6 Strata 路线判定（2026-12-08，判定已被 W8 推翻）

> **结论更正（2026-12-15，见下方「W8 Strata 路线复核」）**：本节「不可用」判定**已失效**。
> 根因不是 expert cache 覆盖率，而是 **PLE 表 I/O 模式**——`--ple-io direct`（默认）在本机
> 只有 291 行/s ≈ 1 MB/s，是当时 8.9 t/s 的真正瓶颈；改用 `--ple-io ram` 后同一硬件
> 64K 档实测 **51.8（冷）/ 144.7（热）tok/s**，全面超过 llama.cpp 基线。
> 本节保留为**失败分母与判定过程留档**，不删改原始读数。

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

**决策（2026-12-08，已被 W8 推翻）**：本地文字模型继续走 llama.cpp（W3/W4 定稿配置）；Strata 保留为「大显存卡」备选路线，
**不在 16 GB 卡上继续投入调优**。证据全部落 `tmp/lm-bench-1204/strata/`
（`05-flag-semantics.md`、`07-results.md`、各档 run.log/samples.csv/summary.json、`run-arch.ps1`）。

## W8 Strata 路线复核与资源分配定谳（2026-12-15）

**背景**：用户指出 W6 判定「6.6→11.8 不合理，应 70 甚至 100 以上」，要求实测而非推理。
复核证实：W6 把 **expert cache 覆盖率**当成瓶颈是误判，真正瓶颈是 **PLE 表的 I/O 模式**。

### W8-1 根因定位：PLE 表 I/O（决定性）

引擎日志在 `--ple-io direct` 下即自报瓶颈：

```
WARNING: --ple-io direct measures slow here (291 rows/s, about 1 MB/s of random 4 KiB reads)
```

Qwen4 的 **PLE（Per-Layer Embedding，n-gram 表）** 是 `per_layer_token_embd.weight`，
形状 `[128, 160003584]`、类型 type=20（IQ4_NL 系）、**10.73 GiB**——shard2 里**只有这一个张量**，
整个 10.73 GiB 分片就是这张表（`tmp/strata-heretic-1215/gguf_sizes.py` 实测）。
每个 token 都要查若干行；direct 模式无缓冲直读绕过系统页缓存，每行约 3.4 ms，
按每 token 数十行计即 70 ms/token 量级——**正好补上 11.7 与 llama.cpp 63 tok/s 的差距**。

**三种 PLE I/O 模式实测（同硬件、同 32K 配置、256 token 生成）**：

| `--ple-io` | 解码 TPS | 判定 |
| --- | --- | --- |
| `direct`（默认） | **11.7** | 无缓冲随机 4K 读，291 行/s ≈ 1 MB/s，瓶颈 |
| `mmap` | **10.0** | 页缓存装不下 10.7 GiB 表，反复换页，反而更慢 |
| **`ram`（采用）** | **35.9**（冷）/ **106.1**（热） | 整表 VirtualLock 锁入 RAM，解码不再碰 SSD |

结论：**`--ple-io ram` 是 Strata 在本机可用的唯一前提**，不是可选优化项。
代价是该表独占约 **10.7 GiB RAM**，直接决定了下方所有内存分配。

### W8-2 实测读数（Heretic v3 UD-IQ4_XS，`--ple-io ram`）

| 档位 | ctx | 场景 | 解码 TPS | 显存 |
| --- | --- | --- | --- | --- |
| 32K | 32768 | 冷（首请求） | 35.9 | 14563 MiB |
| 32K | 32768 | 热（连续 3 次） | 97.2 / 117.5 / **130.2** | 14551 MiB |
| 32K | 32768 | 全新对话冷启动 | 85.4 | — |
| 32K | 32768 | 3472 token 长上下文 | **107.9** | — |
| **64K** | **65536** | **冷（首请求）** | **51.8** | 14725 MiB |
| **64K** | **65536** | **热（连续 3 次）** | **109.6 / 129.3 / 144.7** | 14725 MiB |
| **64K** | **65536** | **3472 token 长上下文** | **85.7**（draft 接受 34/72） | 15047 MiB |

**对照**：llama.cpp 同模型同机 59.5–63.3 tok/s（`logs/llama-server-5001.log`）。
**Strata 预热后为 llama.cpp 的 1.7–2.3 倍，冷启动持平或略低。**

关键观察：
1. **冷热差异极大**（51.8 → 144.7），原因是 expert cache 的**自适应换入**需要跑起来才收敛
   （日志 `asynchronous adaptive tier: 447 rounds, 999 experts swapped in, 6.4 ms per round`）。
   生产环境连续对话即稳态，首请求慢属正常预热。
2. **64K 不比 32K 慢**：64K 热态 144.7 > 32K 热态 130.2。KV 只多占约 1.3 GiB，
   未挤出专家槽位（5931 vs 6083，差 2.5%）。**64K 应作为生产档**。
3. **长上下文不衰减**：32K 档 3472 token prompt 仍 107.9 tok/s；64K 档同长度 85.7 tok/s
   （长上下文时 draft 接受率升到 34/72，投机解码补偿了部分 KV 读取开销）。

### W8-3 资源分配实况（64K 档，稳态实测）

**显存 16 376 MiB 分配**（`/metrics` + 引擎日志 + nvidia-smi 三方对齐）：

| 用途 | 占用 | 证据 |
| --- | --- | --- |
| 专家缓存（GPU） | **9 637 MiB**（5 931 / 10 240 slot = 57.9%） | `/metrics` `expert_cache_mib` |
| native 投影矩阵 | **1 501 MiB**（496 个矩阵） | 日志 `496 native projection matrices, 1500.66 MiB` |
| Q6_K 输出头 | **398 MiB**（417 177 600 B） | 日志 `experimental native Q6_K head` |
| Q8_0 超连接投影 | **348 MiB**（0.34 GiB） | 日志 `STRATA_HC_Q8=1` |
| 设备缓冲（12-token 验证窗口） | **76 MiB** | 日志 `window up to 12 tokens, 76.3 MiB` |
| 系统保留 | **1 280 MiB** | `--vram-reserve-mib 1280` |
| 上述可列项小计 | **13 240 MiB** | 逐项相加 |
| 剩余项（KV 驻留 32K 格 + CUDA context + 激活/工作区 + 碎片） | **约 1 752 MiB** | 差额，未逐项拆解 |
| **引擎记账合计** | **14 992 MiB**（= 16 376 − 1 384） | `/metrics` `vram_free_mib: 1384` |
| nvidia-smi 实测 | **15 052 MiB 用 / 1 324 MiB 余** | 比引擎记账多约 60 MiB 桌面基线 |

> 剩余项未逐项拆解是**如实标注的已知缺口**，不臆造明细。KV 部分可交叉验证：
> `--kv-resident 32768` 令 65 536 格中一半驻 VRAM、一半进 pinned RAM，后者日志明示
> **0.64 GiB**，故 VRAM 侧 KV 约 0.6–0.7 GiB，剩余约 1.0–1.1 GiB 属 CUDA context、
> 激活工作区与分配碎片。

**内存 31.69 GiB 分配**（这是当前**最紧的一环**，`ram_used 31.0 GiB` = 97.8%）：

| 用途 | 占用 | 说明 |
| --- | --- | --- |
| **PLE 表（锁定 RAM）** | **10.73 GiB** | `--ple-io ram`，VirtualLock，不参与换页 |
| **专家 arena（RAM 副本）** | **16.25 GiB** | 日志 `loaded 16.25 GiB`，覆盖 4 157 / 10 240 个不在 GPU 的专家 |
| KV 流式（pinned） | 0.64 GiB | `--kv-resident 32768`，后 32K 格进 pinned RAM |
| token embedding（映射宿主内存） | 0.33 GiB | 日志 `token embedding Q5_K in mapped host memory (333 MiB)` |
| 可列项小计 | **27.95 GiB** | 逐项相加 |
| 进程其余 + 系统 + 桌面 + 4 KB 页表 | **约 3.05 GiB** | 差额（含 OS、驱动、DSH 自身） |
| **合计** | **31.0 GiB / 31.69 GiB（97.8%）** | `/metrics` `ram_used` / `ram_total` |

> **97.8% 是危险水位**：引擎自己已多次警告 `the expert arena needs 23.25 GiB of RAM but
> 10.92 GiB is available (12.33 GiB short)` 与 `the whole machine can stall in memory
> reclaim`。当前能稳定跑，靠的是 PLE 表与 arena 都被 pin 住、不参与换页竞争；
> 但**任何额外内存需求（新开浏览器、IDE、另一个模型）都会把系统推入换页**。

**磁盘**：模型 2 分片 19.11 + 10.73 = **29.84 GiB**（`model/qwen/qwen4-35b-a3b/`）；
预处理产物 `tmp/strata-heretic-1215/data/`：trunk40 **18.55 GiB** + pack **0.76 GiB** +
expert-profile（`expert-profile-40x256.bin`，10 240 ranked pairs）。
**运行期 SSD 读取约 0**：PLE 表已锁入 RAM、专家 arena 已覆盖 4 157 个非 GPU 专家，
日志 `resident RAM: ... 0 blob reads from the file`；`/metrics` `disk_read_mb` 亦为 0.x MB 级
（仅启动期）。这与 W6 时期「每 token 反复读 SSD」的形态完全不同。

**三处存储的分工总结**：

| 存储 | 容量 | 承担什么 | 是否在关键路径上 |
| --- | --- | --- | --- |
| **显存 16 GiB** | 15 052 MiB 用 | 专家缓存 57.9% + 全部稠密权重/投影/头 + 半量 KV + 系统保留 | **是**（命中即算） |
| **内存 31.7 GiB** | 31.0 GiB 用（97.8%） | PLE 表 10.73 + 专家 arena 16.25 + KV 0.64 + 嵌入 0.33 | **是**（全部 pin，不换页） |
| **SSD** | 模型 29.84 GiB + 预处理 19.3 GiB | 仅启动期读取，运行期不参与 | **否**（运行期零读） |

> 这个分工解释了为什么 `--ple-io direct` 会灾难性变慢：它把 PLE 表**从内存踢回 SSD**，
> 让原本"运行期零读"的架构重新变成每 token 随机读盘。`--ple-io ram` 的本质是**把 PLE
> 放回它该在的层**。

### W8-4 当前分配的两个硬约束（后续优化方向）

1. **专家 arena 拿不到全额**：arena 需要 **23.25 GiB**，PLE 占 10.73 GiB 后只剩 10.92 GiB，
   差 **12.33 GiB**。后果（日志原文）：
   ```
   cudaHostRegister of the whole arena FAILED (out of memory); 32 slices pinned (13 GiB)
   large pages refused for 17450401792 B (VirtualAlloc error 1314); using 4 KB pages
   ```
   → 只能 pin 住 13 GiB 分片、退用 4 KB 页（大页被拒），且 Windows commit 仅剩 9.2 GiB。
   **这是"全专家驻留 RAM"没能实现的真实原因**，与 expert cache 覆盖率无关。
2. **conversation cache 被迫关闭**：日志 `conversation cache off: not enough free RAM to park
   conversations`。代价是跨请求上下文复用受限（实测仍有 prompt cache 命中 38/42 token）。
   CPU prefill share 同样因 RAM 不足未启用（`only 0.3 GiB of RAM is free`）。

**内存优化已定论（2026-12-15 用户裁决）：本机无可行的内存宽松路线，不再优化，只上线 64K 档。**

实测否证的两条候选（本轮真机验证，失败入分母不删）：
- **`--ram-keep-gib 10`（原以为能缩小 arena）：无效。** 该参数只改「arena 装不下时」的决策门槛
  （`the expert arena is used only if 10.00 GiB stay available after it`），**不缩小副本本身**：
  实测仍加载 **16.25 GiB**、剩余可用仅 **1039 MB**，且 arena 需求反而报 26.25 GiB（比默认 7.00 时
  的 23.25 更高，因为保留门槛抬升），TPS 降到 **45.0 冷 / 91.7 热**（默认 51.8 / 144.7）。
  结论：**负优化，不采用**。
- **`--mmap-experts`**：引擎接受该旗标（仅被 `--ple-gguf is required` 的后续校验拦下，说明语法有效），
  属「退回 MapViewOfFile」路线；但它放弃 pinned arena，与 `--ple-io ram` 抢页缓存，
  在 31.7 GiB 平台上无收益空间。用户裁决不再实测（2026-12-15）。

**定论**：`--ple-io ram` + 默认 `--ram-keep-gib`（Windows 规则 7 GiB）+ 64K 档为最终配置。
内存 97.8% 占用是该平台的**结构性事实**（PLE 10.73 + arena 16.25 + 系统），
**加内存条是唯一结构解**；在现有硬件上不再投入优化。后续若升级内存，按此节「A」路径复测即可。

### W8-5 服务上线与观测入口（64K 档）

**服务地址**：`http://127.0.0.1:5001`（OpenAI 兼容 `/v1/chat/completions`、
Anthropic 兼容 `/v1/messages`、`/v1/responses`）。

**可直接观测的监控端点**（全部实测 200）：

| 端点 | 内容 | 用途 |
| --- | --- | --- |
| `GET /` | 内置聊天网页（含 Monitor / Experts 视图） | 人工观测主入口 |
| `GET /health` | 就绪、ctx、`service: strata` | 探活 |
| `GET /v1/status` | 引擎版本、uptime、`machine.gpu`、`machine.ram`、上次 timings | **一屏看硬件** |
| `GET /metrics` | `engine`（expert_slots/cache_mib/arena_mib/kv）、`live`（tok_s 实时）、`requests`、`totals`、`hardware` | **调优主数据源** |
| `GET /metrics/prometheus` | 同上，Prometheus 文本格式 | 接 Grafana |
| `GET /v1/telemetry` | `devices`/`ram`/`topology`/`rates`/`quality` 结构化 | 长周期采集 |
| `GET /props` | 模型身份、模板能力、`build_info: Strata 0.1.79` | 身份核验 |
| `GET /slots` | 槽位与 `n_ctx` | 真机读回判据 |
| `GET /config` | 本次运行的完整参数 | 参数留档 |

> `/api/requests`、`/api/expert-heat`、`/api-monitor` 需额外开启（返回 404），非默认可用。

**启动方式（2026-12-15 起走仓库脚本，不再手工起）**：

```powershell
$py = "D:\software\anaconda3\envs\QED_env\python.exe"
& $py scripts\text-model\qed_strata_service.py start --profile 64k   # start / stop / restart / status
```

脚本按档位生成配置到 `logs/strata-<port>.json`、引擎日志落 `logs/strata-server-<port>.log`，
pid 记 `logs/strata-server-<port>.pid`；`start` 等待就绪（最长 900s）后才返回 0。
8900 控制台经 `runtimes/strata.py` 调同一脚本（身份参数注入 `--ctx`/`--profile`）。
**模型锁定（2026-12-16，BUGFIX-072）**：strata 唯一加载 Heretic 微调版
`Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-*`，官方 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-*`
只走 llamacpp。`registry.local["strata"]` 与脚本缺省解析均锁定 Heretic，显式传官方则
`ValueError`；配置元数据（`custom_source`/`own_gguf_files`/`--ple-gguf`）随 Heretic 分片派生，
与 trunk40/pack 的 Heretic 来源口径一致。裸 CLI 与 8900 启动都走同一模型。

**三条硬前提**：
1. **`--ple-io ram`**——脚本已硬编码；默认 `direct` 在本机只有 291 行/s ≈ 1 MB/s。
2. **完整权限运行**——DSH 沙箱拦截 `nvidia-smi` 管道会让引擎误报「no NVIDIA GPU found」，
   引擎子进程也可能被静默杀掉（曾致 trunk 文件归零）。
3. **绝不调 `strata launch`**——它会重跑 setup，且 `own_gguf_dir` 指向官方目录会覆盖
   Heretic 微调权重。脚本只调 `serve/server.py --config`。

**上线状态（2026-12-15）**：三件套落地——脚本 + `runtimes/strata.py` + 身份 `local["strata"]`；
`strata` 已进 `LOCAL_RUNTIMES`，8900 可启停。**仅 64K 一档**（用户裁决），128K 只走 llamacpp。
前端无需改动（渠道可用性由注册表派生）。契约测试 `tests/test_qed_strata_service.py` 21 项。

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
8. **2026-12-16 用户裁决双档调整（脚本与注册表已改，测试由人类完成）**：64K 维持 `ncmoe 24 + MTP on`；128K 由 `ncmoe 28 + MTP on` 改为 **`ncmoe 24 + MTP off`**。两档差异仅 ctx/mtp（ncmoe 同 24）。实现要点：① registry `qwen4-35b-a3b-128k` params 覆盖为 `ncmoe 24 / mtp False`；② `runtimes/llamacpp.py` 把 `mtp=False` 转 `--no-mtp` 旗标；③ 脚本新增 `--no-mtp`（`_build_server_cmd` 优先压过 `manifest.serve.mtp=true` 回退，`_serve_argv` 序列化供看门狗）。模型锁定：两档 llama-server `--model` 均为 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf`，非同目录的 Heretic 微调版（BUGFIX-067 的 manifest 引用锁定继续生效）。TDD：4 项新契约 + 档位预设断言先红后绿；`test_qed_qwen_service.py` + `test_llm_registry.py` + `test_llm_model_manager.py` **146 passed**；端到端只读核验脚本 `_verify_profile_adjust_1216.py` 两档全 PASS（用真实 manifest，128K 确认无 `--spec-type`）。本轮不改 `manifest.serve`（保持 64K 默认），未启动服务、未做实测——按用户指示由人类验证。
9. **2026-12-16 二次调整（人类实测反馈后）**：人类实测上轮档位 64K＝62 t/s、128K＝55 t/s，仍可优化，裁决两档 ncmoe 24→**20**（MTP 口径不变：64K on、128K off）。改动同上一轮三处：registry 两档 `ncmoe 20`、脚本 `PROFILE_NCMOE` 两档 20、设计文档参数档案同步。TDD：4 项断言先红后绿；全套相关 **154 passed**、ruff clean；端到端核验 `_verify_profile_adjust_1216.py`（期望改 ncmoe 20）两档 PASS，模型仍锁定 UD-IQ4_XS 非 Heretic。未启动服务、未做实测——按用户指示由人类验证。显存风险提示（据 W3 旧扫描）：ncmoe 20 + MTP 在 64K 曾 14805 MiB 贴 14.5 GB 上限，本轮 ncmoe 20 的稳定性/显存由人类实测确认。

### 统一基线 TPS 实测（2026-12-16，5 档 × 3 调用含 20k 上下文）

用户反馈：显存实际都在 ~13.6 GB、内存基本 30 GB，但 TPS 越来越好；要求统一基线验证，
ncmoe 20/24 都测，另加 64K MTP off + ncmoe 12 对照。工具 `_unified_baseline_tps.py`，
证据 `_unified_baseline_tps.json` / `_unified_baseline_server.log`。

**统一方法**（5 档逐字相同）：W3 参数底座（fa on、ctk/ctv q8_0、load-mode none、ub 2048、
lazy-mode off、override-tensor per_layer_token_embd=CPU、ple engram、threads 24、np 1），
每档启动后跑同一组 3 条 prompt（temperature=0、max_tokens=256）：
`short`（15 tok）/ `medium`（1309 tok）/ `long`（**20471 tok**，/tokenize 实测），
记 llama-server `timings.predicted_per_second`（decode TPS）与 prompt TPS、显存、RAM。
模型硬校验：主分片必须含 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-`，禁 Heretic/Uncensored——
本次 5 档全部通过该校验，排除同目录 Heretic 微调版干扰。所有调用 `finish=length` 且存活。

| 配置 | 加载显存 MiB | 峰值显存 MiB | RAM load% | decode short | decode medium | decode long(20k) | prompt TPS long |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 64K ncmoe24 MTP on | 13608 | 13889 | 90 | 65.11 | 76.56 | 69.74 | 3185 |
| 64K ncmoe20 MTP on | 15267 | 15555 | 85 | 68.12 | 80.93 | 77.25 | 3567 |
| 128K ncmoe24 MTP off | 13674 | 13843 | 90 | 57.74 | 59.00 | 55.97 | 3196 |
| 128K ncmoe20 MTP off | 15207 | 15381 | 83 | 62.74 | 64.09 | 60.10 | 3719 |
| 64K ncmoe12 MTP off | 16018 | 15993 | 77 | 43.79 | 35.04 | 33.81 | 402 |

关键结论：

1. **ncmoe 20 全面优于 24**：64K（MTP on）decode 提升 short +4.6% / medium +5.7% /
   **long +10.8%**；128K（MTP off）提升 +8.7% / +8.6% / +7.4%。20k 长上下文下 64K ncmoe20
   达 77.25 t/s、128K ncmoe20 达 60.10 t/s，均显著高于 ncmoe24——印证「TPS 越来越好」。
2. **显存吻合用户观察**：ncmoe24 峰值 13.6 GiB 级、ncmoe20 峰值 15.2–15.6 GiB（比 24 多
   ~1.6–1.7 GiB，即 4 层专家×0.27 GB×4 ≈ 1.1 GiB 再加缓冲），均在 16 GB 内未崩；ncmoe12
   顶到 16018 MiB（距 16376 仅 358 MiB），已贴上限。
3. **内存不是新瓶颈**：本轮各档 RAM 73–90%（可用 3–8 GiB），ncmoe 越小 RAM 省得越多（12 档
   仅 77%），20 档仍稳定——与 12-08 W1 桌面 RAM 挤爆场景不同，本轮桌面清闲。
4. **ncmoe12 是负面对照**：64K MTP off 下仅 33–44 t/s，且 20k prompt TPS 从 3000+ 掉到
   402（专家几乎全留 CPU、PCIe 读取主导），显存贴顶——**不可用**，不纳入候选。
5. **当前部署参数（两档 ncmoe 20）经本轮验证是最优方向**：64K ncmoe20+MTP on 在三种上下文
   下都是全场最高；128K ncmoe20+MTP off 比 ncmoe24 快约 8%。如需再优化只能牺牲显存余量
   （ncmoe20 已用 ~15.3 GiB，继续下调专家层将贴 16 GB），建议维持现值。
6. **终审定档（2026-12-16，用户确认两档）**：确认 **64K ncmoe20 MTP on / 128K ncmoe20 MTP off**
   为正式部署参数。只读终审 `_audit_final_1216.py`：A 两档身份参数、B 8900 路径、C CLI 默认路径
   的模型均为 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf`（非 Heretic），全 PASS。
   **新增防线**：终审发现 fallback 路径（manifest ref 缺失时）按字母序首个 shard 恰是 Heretic
   微调版——虽当前 ref 存在不触发，仍按 TDD 修复 `_pick_first_shard` 显式排除
   `heretic`/`uncensored`（测试 `test_pick_first_shard_never_selects_heretic` 先红后绿，
   `test_qed_qwen_service.py` **50 passed**）；修复后终审 D 项实际选中正确模型。E 项：strata
   脚本里的 `heretic` 仅为数据目录名 `tmp/strata-heretic-1215/data` 与 display_name，与 llama.cpp
   两档无关，不构成依赖。一致性核验 `_check_consistency_1216.py`：registry 参数 = 脚本
   `PROFILE_NCMOE` = 设计文档（local-model-management 参数档案表、llm-gateway 双档说明）
   全 PASS，无遗留「当前定稿 ncmoe 24/28」误导表述；相关套件 **155 passed**、ruff clean。
7. **裸启参数漂移修正（2026-12-16，用户实测反馈）**：用户裸启 `start --backend llamacpp` 得
   TPS ~60、显存 10.8 GB，与统一基线的 ncmoe20 读数不符。只读诊断定位：当前 5001 服务启动行
   为 `--n-cpu-moe 24`（12:45:21），因 `manifest.serve.ncmoe=24` 而 registry/脚本预设已是 20；
   裸启读 manifest 默认 → 24（下划线：带 `--profile 64k` 或 `--ncmoe 20` 才是 20）。用户裁决把
   `manifest.serve.ncmoe` 同步为 20 让裸启也走新值。按 TDD 加契约
   `test_manifest_serve_matches_64k_profile_no_drift`（断言 manifest.serve.ncmoe = 档位预设 = 20，
   先红后绿），改 manifest ncmoe 24→20 并同步 `_comment` 说明。诊断 `_diag_live_1216.py` 验证
   裸启/带 profile/带 ncmoe 三种路径现在都得 ncmoe20 MTP on；全套相关 **156 passed**、ruff clean。
   注：**需重启当前 5001 服务才能生效**（在跑的实例仍是 12:45 起的 ncmoe24）。

- **2026-12-15 W8 Strata 路线复核（推翻 W6）**：用户指出 6.6→11.8 不合理、应达 70–100+，
  并要求「先做再说、多沟通」。复核路径：① 32K + `--ple-io` 三模式对照（direct 11.7 /
  mmap 10.0 / ram 35.9 冷·106.1 热）定位 PLE 为真正瓶颈；② 64K + `--ple-io ram` 实测
  51.8 冷 / 109.6·129.3·144.7 热，超过 llama.cpp 59.5–63.3；③ 从 `/metrics`、`/v1/status`、
  `/v1/telemetry`、引擎日志三方对齐，产出上方「W8-3 资源分配实况」的显存/内存/磁盘逐项分解。
  证据落 `tmp/strata-heretic-1215/`（`08/10/13/17/19/21/23/26/27-*.json` 各轮 timings、
  `heretic-*.engine.log` 引擎日志、`25-metrics/` 各端点快照、`gguf_sizes.py` 张量尺寸解析）。
  同轮修正 W6 的两处误判：瓶颈归因（expert cache → PLE I/O）与路线结论（不可用 → 优于基线）。
  **W6 原始读数与失败分母保留不删**，仅在节首加更正指引。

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
