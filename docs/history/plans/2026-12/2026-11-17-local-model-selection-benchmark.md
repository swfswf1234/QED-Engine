# 本地文字模型筛选与参数实测参考（local-model-selection-benchmark）

状态：Achieved（2026-12-06 收尾，用户裁决）
任务类型：C
最后更新：2026-12-06
关联 ADR：无（选型结论暂以本计划与 [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md) 为承载，未 ADR 化——2026-12-05 用户裁决）；治理依据 ADR 0022、ADR 0036
关联设计：[本地模型管理](../../../design/local-model-management.md)、[LLM 网关](../../../design/llm-gateway.md)
关联 Tracker：`docs/trackers/todo.md` REQ-174（父任务：REQ-194）
归档判定：Retain（保留样本、参数、实测与选型依据）

> **收尾声明（2026-12-06 用户裁决）**：本计划承载的三款实测（9B Q8 / 27B UD-Q3_K_XL / GSQ IQ3_S）
> 与选型过程已全部落档，**REQ-174 阶段性告一段落**。选型结论＝Qwen4-35B-A3B 为本地文字模型默认
> （llamacpp 渠道），9B 与 GSQ 退役；后续调优（W3/W4/W5 已完成）归
> [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md) 持续承载，不在本计划继续。

## 选型结论（2026-11-17 实测）

**27B不是解码更快，而是在部分任务上用更少的思考token完成工作。优先保留GSQ作为27B候选，
本轮已测Unsloth部署不优先；目前没有一款达到全部输出契约无缺陷，尚不能无条件替换业务默认。**
Unsloth显式关闭MTP后能否改善全GPU余量尚未验证，因此不能把本轮受限部署当作该模型的最终性能上限。

| 模型与已测可用部署 | 解码 token/s | 40题墙钟/严格结果 | 120题墙钟/严格结果 | 推理最低空闲显存 | 当前定位 |
| --- | --- | --- | --- | --- | --- |
| 9B Q8，24K全GPU/Q8 KV | 52.56–54.59 | 155.10s，40/40 | 40K扩展档257.52s后截断，无正文；该档48.33TPS | 24K为5095MiB，40K为4757MiB | 资源余量和原始JSON/篇幅更好；长CoT与身份格式仍有缺口 |
| GSQ IQ3_S，24K全GPU/Q8 KV/medium | 34.76–39.26 | 60.60s，40/40 | 124.88s，120/120 | 1590MiB | 本机27B优先候选，位置类任务明显更省时；章节JSON及篇幅待修 |
| UD-Q3_K_XL，16K/60层GPU/Q8 KV | 23.54–24.37（实际MTP开启） | 104.47s，40/40 | 未测 | 1346MiB | 同桌面资源条件下不优先；全GPU8K仅剩558MiB，未生成 |

这些范围是逐样本观察值，不是P95或总体分布。GSQ与优化9B的40题任务相比，耗时减少约61%，
输出从8093降至2178（约少73%），虽然解码TPS更低。120题9B即使给12288输出预算也未完成，
GSQ仅用4008输出完成；这支持GSQ的位置类效率优势，但不能外推为数学推理或所有章节质量全面更优。

### 最佳已测参数与适用范围

| 参数 | 9B资源/吞吐候选 | GSQ位置类任务候选 | UD保留对照档 |
| --- | --- | --- | --- |
| contextLength | 24576；40960已加载并生成，但长样本截断 | 24576 | 16384 |
| GPU | 全GPU，gpu.ratio=max | 全GPU，gpu.ratio=max | worker显式--n-gpu-layers 60 |
| gpuStrictVramCap | false，仅限受控资源窗口 | false，仅限受控资源窗口 | false，另显式限制层数 |
| K/V缓存 | q8_0 / q8_0，offloadKVCacheToGpu=true | 同左 | 同左 |
| Flash Attention | true | true | 请求true，部分CPU部署不保证各路径都启用 |
| 并行/统一KV | 1 / true | 1 / true | 1 / true |
| evalBatchSize / physicalBatchSize | 2048 / 128 | 2048 / 128 | 2048 / 128 |
| contextCheckpoints | 0 | 0 | 0 |
| mmproj | 禁用，纯文字实例 | 禁用，纯文字实例 | 禁用，纯文字实例 |
| 思考 | 原模型模板，仍开启 | 模板默认medium，仍开启 | 默认xhigh；不是推荐业务档 |
| max_tokens | 8192对照；12288未解决120题长CoT | 8192，15K输入样本实际只用4008 | 8192，章节截断 |
| MTP | 未见启用 | 未见启用，文件未见预测层 | 实际draft-mtp、草稿长度3；SDK false不足以保证关闭 |
| temperature / seed | 0 / 42（复现实验值，不是质量最优采样宣言） | 同左 | 同左 |

此处“最佳”只指本轮已测组合与任务适配，不是全局参数最优，也不是95%成功承诺。
关闭估算封顶不构成生产级安全方案：加载后、生成前必须看物理空闲，生成期间监测；本轮没有实时硬取消器、
没有测Windows共享GPU内存或桌面交互流畅度，不能声称绝不溢出或完全不影响桌面。显存值为全卡总量，
已包含当时桌面与其他进程，不再额外重复扣除“桌面2GB+保留3GB”。

### 600秒与95%边界

- **当前建议保留600s，不因27B自动延长，也不凭本轮缩成120s。** GSQ健康全GPU档按最低已测34.76TPS，
  8192输出约236s，加最长已测TTFT约9s、冷加载约13s，约258s；这是预算算式，不是实际最坏时间或P95。
  受限CPU档12.69TPS生成8192约646s，已实际越过600s，应先修部署，不应靠加超时掩盖。
- 输出预算和上下文独立：GSQ暂用24K、输入以已验证约15K为边界、输出8192；超出取材应拆分或另测，
  不把输入与思考各给24K。9B长样本有剩余上下文且显存充足，却耗尽12288输出预算，单纯加KV不能解决。
- 24次调用是跨模型/配置、少数冻结合成任务，共5次length截断，另有JSON/身份/篇幅问题；
  不能用24/24 HTTP200声称95%可接受。后续固定候选后，用代表性的真实章节、习题、批次长度与桌面负载
  单独验证质量、deadline、显存、排队和取消；统计请求级成功，不把同一响应的120题当120次独立成功。

## 双模型配置档（2026-12-03 实测；历史配置，已被 12-05 裁决取代）

> **历史配置档（2026-12-03 定稿，已被 12-05 裁决取代）**：用户 2026-12-03 裁决 9B Q8 担 30K、
> GSQ IQ3_S 担 24K。2026-12-05 用户裁决将文字模型默认定为 Qwen4-35B-A3B（24K 档），
> 9B/GSQ 退役；本节保留作复现与回滚参考，不再作为生产配置。

### 分工原则

| 场景 | 用哪个 | 为什么 |
| --- | --- | --- |
| 输入+思考+输出可能超过 24K | **9B Q8** | 实测 30K 可加载且剩余 4 142 MiB；GSQ 30K 未测且显存无余量 |
| 24K 以内、要质量（长文本理解、定义归纳） | **GSQ IQ3_S** | REQ-174 已证位置类任务用更少思考 token 完成；本机 27B 优先候选 |
| 需要长思考（reasoning 预算大） | **9B Q8** | GSQ 的 medium 档在长 prompt 下不收敛（见下节），无法安全给思考预算 |

**关键约束**：两模型**不可同时驻留**。9B 30K 占 10 520 MiB 增量、GSQ 24K 占约 12 000 MiB 增量，
叠加必然超 16 376 MiB。切换必须串行卸载，切换成本见下。

### 配置 A：9B Q8 / 30 720 上下文（长上下文档）

| 参数 | 值 | 设置位置 |
| --- | --- | --- |
| 上下文 | `30720` | 加载命令 `-c 30720` |
| GPU 卸载 | 全 GPU（`--gpu max`） | 加载命令 |
| 并行 | `1`（`--parallel 1`） | 加载命令 |
| KV 量化 | q8_0 | 模型默认配置 |
| Flash Attention | 开 | 模型默认配置 |
| 思考 | 按任务用 `reasoning_effort`（`none` 或 medium 均可用） | 请求体 |

**加载命令**（照抄）：

```
lms load "qwen/qwen3.5-9b" -c 30720 --gpu max --parallel 1 -y
```

**实测读数（2026-12-03）**：加载 25.42s；加载后显存 12 234 MiB，**剩余 4 142 MiB**；
4096-token 长输出 **61.04 TPS**（completion 2 164 / 35.45s）。与 24K 档 61.69 TPS 基本一致
⇒ **上下文 24K→30K 不伤吞吐**。

### 配置 B：GSQ IQ3_S / 24 576 上下文（质量档）

逐项配置写在 per-model 配置文件
`~/.lmstudio/.internal/user-concrete-model-default-config/ISTA-DASLab/Qwen3.8-27B-GSQ-RCO-GGUF/Qwen3.8-27B-GSQ-RCO-IQ3_S.gguf.json`：

| 参数键 | 值 |
| --- | --- |
| `llm.load.contextLength` | `24576` |
| `llm.acceleration.offloadRatio` | `"max"` |
| `llm.load.llama.kCacheQuantizationType` | `{checked: true, value: "q8_0"}` |
| `llm.load.llama.vCacheQuantizationType` | `{checked: true, value: "q8_0"}` |
| `llm.load.offloadKVCacheToGpu` | `true` |
| `llm.load.useUnifiedKvCache` | `true` |
| `llm.load.flashAttention` | `true` |
| `llm.load.numParallelSessions` | `1` |
| `llm.load.evalBatchSize` | `2048` |
| `llm.load.physicalBatchSize` | `128` |
| `llm.load.gpuStrictVramCap` | `false` |
| `llm.load.contextCheckpoints` | `0` |

**加载命令**（照抄，**不要加 `-c`／`--parallel`**，会覆盖配置文件）：

```
lms load qwen3.8-27b-gsq-rco -y
```

**实测读数（2026-12-03）**：加载后显存 13 685–13 777 MiB，剩余约 2 600–2 700 MiB；
4096-token 长输出 **14.4–17.3 TPS**（多次运行波动，见下节）。

### 参数取舍的实测依据

| 改动 | 效果 | 结论 |
| --- | --- | --- |
| 加 `offloadRatio="max"` | 15.80 → 17.29 TPS（+9%） | **唯一有效的参数改进**，必设 |
| `useUnifiedKvCache=true` + `flashAttention=true` | 四组对照 17.18–17.55 TPS | 差异很小，取最快组 |
| KV 从 f16 降到 q8_0 | 仅省 289 MiB（理论 2.81 GiB） | 因为只有约 45% KV 在 GPU，省不到理论值 |
| 上下文 8K→24K 扫描 | TPS 15.15–15.74（**几乎不变**） | **KV 是否在 GPU 不是吞吐瓶颈** |
| `numParallelSessions` 4→1 | 必需（默认 4 会让 KV 需求翻倍） | 必设 |

### 思考档位：GSQ 的 medium 档不可用（负面结论）

GSQ 的聊天模板默认 `reasoning_effort=xhigh`，但实测该模型**只有开/关两态，没有真正的多档**：

| 档位 | 短问题 reasoning tokens | 行为 |
| --- | --- | --- |
| `none` | 0 | 正常输出 |
| `low` / `medium` / `high` | 27（三者完全相同） | 无差别 |

**长 prompt 下 medium 完全失控**（真实 `domain@v9` prompt，2 966 字符）：

| max_tokens | 耗时 | reasoning | 正文 | finish |
| --- | --- | --- | --- | --- |
| 512 | 30.67s | 512 | **0 字** | length |
| 2 048 | 121.39s | 2 046 | **0 字** | length |
| 4 096 | 243.36s | 4 082 | **0 字** | length |
| 8 192 | 494.72s | 8 145 | **0 字** | length |

⇒ reasoning 随预算**线性增长、永不收敛**，正文一个字都不输出。**生产上 GSQ 必须关思考
（`reasoning_effort="none"`）**，否则给多少烧多少、必然 600s 撞墙。这与 REQ-174 记录的
「GSQ 用 medium 达到 34.76 TPS」直接冲突——见下节。

### 未解释的 2 倍差距（假设已逐条否证，待裁决）

REQ-174 记录 GSQ 34.76–39.26 TPS，本轮实测 14.4–17.3 TPS。**同一测法下 9B 实测 61.04–61.69，
高于记录的 52.56–54.59**，证明测法本身没问题。已排除的可能原因：

| 假设 | 检验方式 | 结果 |
| --- | --- | --- |
| 模型文件被替换 | 查 GGUF 体积与 mtime | **否证**：10.9631 GiB，mtime 2026-09-17（早于 11-17 实测） |
| LM Studio 运行时升级导致退化 | 切回记录的 `2.73.0` 重测 | **否证**：2.73.0 = 14.39 TPS，2.84.0 = 14.85 TPS，旧版更慢 |
| 参数没配好 | 逐项 A/B 对照（上表） | **否证**：已取到最优组合 |
| KV 不在 GPU 拖慢 | 上下文扫描 + KV 占用量测 | **否证**：TPS 与 KV 位置无关 |

剩余未检验的可能：① 当时 GPU 状态更空、无其他进程干扰；② 原记录 TPS 算法不同（例如只算
decode 阶段、剔除首 token 与预热）；③ 当时用的是不同的 GGUF 量化文件（体积相同不代表内容相同，
无 hash 可查——**REQ-174 的原始证据目录 `tmp/lm-bench-1117/` 已丢失**）。
**本轮不再追加实验**，差距作为已知未解释项交用户裁决。

### 切换成本

两模型不可共存，切换＝卸载 + 加载。实测：9B 30K 加载 25.42s、GSQ 24K 加载约 13s，
卸载约 5s ⇒ **单次切换约 20–35s**。业务侧批量任务应一次跑完再换模型，不要按请求切换。

## Qwen4-35B-A3B 配置档（2026-12-05 实测定稿；后续调优见探索计划）

> 用户 2026-12-05 裁决：Qwen4-35B-A3B（unsloth UD-IQ4_XS）为本地文字模型默认，
> 淘汰 9B Q8 与 GSQ IQ3_S；Tracker 侧默认 24 576 上下文。本节是拿到本文件就能复现的配置正本。

### 部署事实

| 项 | 值 |
| --- | --- |
| 模型文件 | `model/qwen/UD-IQ4_XS_...-0000X-of-00002.gguf` 两分片（19.11+10.73 GiB）+ `engram_...-IQ4_NL.gguf_file`（10.73 GiB） |
| 文件校验 | 三文件 SHA-256 与声明尺寸精确匹配（`tmp/lm-bench-1204/hashes.json`） |
| 推理引擎 | llama.cpp b12977（v1.1.1，CUDA 12.4 Windows 预编译），`tmp/lm-bench-1204/llamacpp/` |
| 启停脚本 | `scripts/qwen4_server.py`（start/stop/status，端口 8905，PID/日志落 `tmp/lm-bench-1204/`） |
| 资源占用 | 显存 ~4.5 GiB；进程 RSS ~17.2 GiB；加载 ~2 分钟 |
| 平台上限 | DDR4 双通道实测 29 GB/s（memcpy 法）；MTP 未开（上游 bug #33673） |

### 启动参数（照抄）

```
llama-server -m <分片1.gguf> --ple <engram-IQ4_NL.gguf_file> \
  -fa on -ctk q8_0 -ctv q8_0 -c 24576 \
  --cpu-moe --load-mode none -ub 2048 -ngl 999999 \
  --no-mmproj --host 127.0.0.1 --port 8905 --threads 24 --no-webui -np 1
```

**禁用项**：`--n-cpu-moe N` 数字形式触发 GGML 断言崩溃（必须 `--cpu-moe`）；MTP/draft 相关
参数未开（#33673）；`--no-mmap` 概念澄清＝`--load-mode none` 只作用于主模型分片，
engram 经 `--ple` 不受影响（官方 mmap+lazy 对照 41.8 TPS 与 none 档 41.65 无差异）。

### 请求侧义务

- **必须 `reasoning_effort="off"`**：默认思考不收敛且 `reasoning_tokens` 恒报 0，
  8192 token 可全烧思考正文为空。
- **engram 冷页热身**：服务启动后首轮长输出约 320s（6 TPS），第二跑起 41–43 TPS；
  批量任务先热身一轮。
- **采样参数**（unsloth 推荐）：thinking 档 temp 1.0 / top-p 0.95 / top-k 20 / min-p 0；
  非思考档 temp 0.7 / top-p 0.80 / top-k 20 / min-p 0 / presence-penalty 1.5。
  温度 0/seed 42 为实验复现值，不是质量采样宣言。
- **idle 边界**：服务空闲数分钟可触发 fastfail 崩溃（b12977 已知级问题，连续请求不受影响），
  空置后需重启；跟踪 llama.cpp 后续版本修复。

### 实测读数（2026-12-05）

| 场景 | 读数 | 证据 |
| --- | --- | --- |
| 稳态解码 TPS（2048+ 输出，热身） | 41.06 / 41.53 / 41.65 / 41.8 / **42.93**（复现 5 次） | `idle-test.json`、`mmap-test.json`、`final2.json` |
| 冷启动首轮（engram 冷页） | 6.05–6.63 TPS，约 320s | 同上 |
| 业务链 B-domain（domain@v9 + 检索证据） | ok，132.2s，1043 token，7.89 TPS | `raw-q4/qwen4-B-domain.json` |
| 业务链 B-courses（courses@v9 全链） | **ok，10 门课一次通过**，213.84s，1705 token，7.97 TPS | `raw-q4/qwen4-B-courses.json` |
| 业务链双步墙钟 | 约 5.8 分钟 | 同上 |
| 上下文实测 | 生产链输入 1 306–3 206 token；24 576 定档（生产 max_tokens≥16384） | 同上 |
| 默认思考陷阱 | A 臂 8192 token 全烧 reasoning、正文 0 字 | `raw-q4/`（第一轮记录） |

## 目标与成功标准

在 RTX 4080 16GB、Windows 桌面和本地推理栈上，比较候选文字模型（9B Q8、27B UD-Q3_K_XL、
GSQ IQ3_S、Qwen4-35B-A3B IQ4_XS），给出有效可调参数、质量与耗时对照、最佳已测配置和
剩余验证边界；最终选型决定（Qwen4-35B-A3B 为默认）已由 2026-12-05 用户裁决确认，
后续调优与部署记录见 [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md)。
验收判据正本见 todo 的 REQ-174 行。
本行为 REQ-194 下的普通任务，属于独立 C 类实验；不改变父任务 REQ-194 或长期任务 REQ-100 的目标或冻结判据。

## 范围与非目标

范围＝9B Q8_0、Unsloth 27B UD-Q3_K_XL、GSQ-RCO 27B IQ3_S、Qwen4-35B-A3B UD-IQ4_XS 的
受控加载、推理、必要调参及参考报告；11-17 至 12-03 集中前三款，12-04 起转向 Qwen4。
沿用 AF 当前提示词，以合成数学材料测试，不读取 dataset 教材、不修改业务库、不导入 API 应用。
不修改子仓代码，不永久更换 8900 默认模型、600 秒超时或注册表；不实施三线规划的服务保护与检索工具。
本轮不是大型质量榜单，不以有限样本宣称普遍 95% 可靠或全局最优。

## 前置条件

- 用户 2026-11-17 明确授权三模型加载、必要参数调整、现有 prompt 测试与专门参考文档。
- 先读取书目在飞标志、解析任务列表和 LM Studio 队列；每次换模再查，只在空闲窗口执行。
- 单模型驻留、单请求串行，不杀其他程序；额外空闲显存目标至少 1 GiB，争取 1–2 GiB。
- 运行前保存加载参数与身份，实验后恢复原 9B；密钥只从既有环境文件在进程内读取，不输出或复制。
- 临时 SDK、驱动、样本、结果全部放根 tmp 的本轮独立位置；正式结论与复现参数保留本文。

## 冻结实验

### 假设与采纳门槛

H1：27B Q3 可能提高复杂材料理解质量，但不预设速度超过 9B Q8。
H2：纯文字卸下视觉投影、Flash Attention、单生成与 Q8 KV 有机会给 27B 腾出有效上下文。
H3：内建 MTP 只有吞吐收益超过额外显存代价且输出质量不过退时才值得采用。

先使三款模型在相同采样、相同材料与输出上限下可比，再按实际显存单因素扩大上下文或开启 MTP。
解码 TPS 提升至少 20% 才称显著提速；墙钟另算，不能把更短输出等同引擎提速。
采纳候选必须加载与推理无 OOM、可判定样本无关键事实错误/漏项、无截断；出现问题记录失败分母，不删坏结果。

### 样本、预算与计量

- S-EX：AF 习题题干/答案分界提示词；合成有题有解、只有题、只有解三类，边界有精确答案。
- S-CH：AF 章总结与导读提示词；合成微积分定义/定理/反例，审阅条件、公式、例子与篇章关系。
- S-LONG：同一节的40道合成习题，检验长输入而非只对极短问候跑分；S-XL扩为120题作容量补充。
- 基线保留思考，固定 temperature=0、seed=42（若后端接受），输出预算 8192；先小样本摸底，
  截断可在容量允许时加到 12288，不把 512 token 验证档拿来衡量复杂推理。
- 初筛每模型三样本，后续每候选最多三个参数变体、总调用不超过 24 次；墙钟预算约 90 分钟。
  达预算或连续异常即停，不用反复重试刷成绿。资源不够时先减视觉开销/KV或上下文，不故意制造 OOM。
- 样本在首次推理前落 JSON 并记录 SHA-256；三模型复用同一份。参数改变另记试验，不混入基线。
- 记录输入/输出 token、思考与正文（供应商未给细分就不伪造）、TTFT、prefill/decode TPS、墙钟、
  finish_reason、加载耗时、显存采样峰值、可读取时的共享显存/系统提交量。指标缺失记未提供。
- 600s 仅作现有业务对照线；实验可等候至 1200s，但必须记录超过 600s 的业务不适配结果。
- 小样本报告逐样本和最大值，P95 仅作样本统计不称覆盖保证；95%配置须后续代表性工作负载验证。

## 常用有效参数

下表来自 LM Studio 0.4.24+1、公开 SDK 2.1.0 类型声明与本机读回；接口存在不等于本模型全部支持。
CLI 不具备的字段可用正式 SDK 指定并在加载后 getLoadConfig 读回；不写内部配置文件。

| 参数 | 对本项目的用途与代价 | 正式接口 / 当前建议 |
| --- | --- | --- |
| 上下文 | 输入、模板、思考、正文共同占容量；不是生成上限，也不是免费虚拟显存 | CLI --context-length；SDK contextLength。逐档实测，不直接照抄模型标称 262144 |
| 生成上限 | 限制本次输出（含思考），过小会只有思考没有正文 | 请求 max_tokens；8900 已透传。基线 8192，必要时 12288 |
| 思考 | 简单位置分类可能不需要长推理，复杂总结保留思考作为质量参照 | REST 模型能力回包三款均允许 on/off；不能把关思考推定为质量不降 |
| GPU 卸载 | 优先全 GPU；CPU 层会损失解码速度，max 不是硬显存限额 | CLI --gpu max；SDK gpu.ratio 与 gpuStrictVramCap。以后端日志核对实际层数 |
| KV 量化 | Q8 节省注意力缓存，牺牲少量数值精度；与 GGUF 权重量化不同 | SDK llamaKCacheQuantizationType / llamaVCacheQuantizationType='q8_0'。V 量化要求 Flash Attention |
| KV 放 GPU | 避免缓存计算/传输落 CPU，显存紧时也不能假设移 RAM 不降速 | SDK offloadKVCacheToGpu=true |
| Flash Attention | 减少 attention 开销与显存，受模型/runtime 支持限制 | SDK flashAttention=true；原 9B 已开，不是新收益 |
| 并行与共享 KV | 当前优先单调用延迟与资源稳定；parallel=4 不等于四倍 KV | SDK maxParallelPredictions=1、useUnifiedKvCache=true；原 9B 是 4 |
| 输入批量 | evalBatchSize 影响 prefill；physicalBatchSize 是实际微批，上调可能增峰值 | 原 9B 为 2048/512；仅在 prefill 成瓶颈时调，不当解码 TPS 按钮 |
| 上下文检查点 | 缓存复用状态的数量，混合循环模型可能占额外状态内存 | SDK contextCheckpoints；原 9B 是 32。减少后须观察复用收益与实际显存 |
| 视觉投影 | 纯文字卸下 mmproj，节约资源；此实例不能承担图片请求 | 正式 SDK 的实验性 llamaCppArgumentsOverride：disabledParameters=['--mmproj']，overrideParameters=[{key:'--no-mmproj',value:''}]。已核实 worker 无 mmproj；info.vision 仍显示模型能力，不能当作投影加载状态 |
| 内建 MTP | UD文件存在预测层；可能加速，也额外占缓存/计算，GSQ未见预测层 | SDK speculativeDraftMtp=false本轮未阻止UD实际draft-mtp；必须核worker/usage。未获得真正关闭对照，不报告提速百分比 |
| 采样 | 决定输出变异而非主要引擎性能，比较时必须固定 | temperature=0、seed=42；保留思考，不做质量最优采样结论 |
| 超时 | 必须包含输入、全部解码、排队与业务收尾；单次超时不等于服务端停止 | 暂保留业务600s；健康档预算有余量，但截断/格式问题不能靠延长解决。实验限1200s，不是生产推荐 |

8900 当前参数映射见 registry.py（context/gpu）及 lmstudio runtime（context/parallel/ttl），GSQ 尚未注册。
本轮底座测试直接调用同机 LM Studio，不通过会写调用账的业务生成端点；因此不等于 8900 全链验收。

## 实测结果与配置建议

### 样本冻结与原加载基线

三份样本的实际提示词包含 AF 原常量，合成材料不来自用户教材。内容哈希（UTF-8 SHA-256）：

| 样本 | prompt 字符数 | SHA-256 |
| --- | --- | --- |
| S-EX（8题） | 1089 | cd36b5928a83c4aa7d4b3ba450a7cf1e1e9a62ea2a20a7b62153d185b0f9e964 |
| S-CH（中值定理章） | 1936 | 9246e0be27c6b1a0cbe60e1d0a3a3a8d06037c3d6b15bc4fa9b574a6163922a7 |
| S-LONG（40题） | 6578 | 5c81bd699e389a322315e006e7d98c79b45708a3a696a6f5c32ce3423db7e168 |
| S-XL（120题，补充容量样本） | 19265 | 4a129480162912038103ffcda47c2b278e31e19581e687da5a4e0b43c82899f1 |

S-LONG 的真实输入只有约 5K token，不把名字里的 LONG 当作 16K 长上下文证明。

9B 当前基线＝40K/FP16 KV/parallel4/检查点32/FA on/MTP off；请求 temperature0、seed42、max_tokens8192。
三次均 HTTP200、finish=stop，且 completion_tokens_details 提供 reasoning_tokens，思考已包含在 completion_tokens，不能相加双计。

| 样本 | 输入 token | 输出 token（其中思考） | 解码 TPS | TTFT 秒 | 墙钟秒 | GPU 总占用采样峰值 MiB | 审阅 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S-EX | 830 | 6710（6290） | 41.20 | 0.556 | 163.40 | 12920 | 8/8 边界与题号精确相同 |
| S-CH | 1288 | 5714（5224） | 41.16 | 0.366 | 139.26 | 12810 | JSON合规；结论链可读，但未完整写出罗尔/拉格朗日连续与可导条件 |
| S-LONG | 5117 | 7930（6918） | 40.79 | 1.158 | 195.60 | 12818 | 40/40 边界语义正确，但所有题号多带方括号，严格身份契约失败 |

注意：9B 总结不是关键事实反转，但条件遗漏仍是质量缺口，不能写全绿；长样本题号也不能静默正规化后冒称原始输出通过。

### GSQ 的首轮失败部署形态（不作为最终性能）

16K/Q8 KV/parallel1/检查点0，保守显存封顶开启，实际只卸载54层且仍加载视觉投影。

| 样本 | 输入 | 输出（思考） | TPS | 墙钟秒 | 峰值/最低空闲 MiB | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| S-EX | 872 | 1858（1750） | 13.07 | 143.49 | 13909/2140 | 8/8精确匹配 |
| S-CH | 1330 | 8192（8130） | 12.69 | 646.58 | 13919/2130 | length 截断且正文空，600s业务窗不适配 |
| S-LONG | 5159 | 1929（1155） | 12.66 | 156.66 | 13924/2125 | 40/40题号与边界精确匹配 |

三款模型聊天模板不完全相同：两版27B模板默认 reasoning_effort=xhigh，而9B模板没有该默认指令。
同一用户prompt不等于完全相同的模型输入；差42个输入token有模板依据，需区分默认体验和后续思考档位对照。
当前失败首先解决 CPU 回退，随后再评估思考档位/预算，不简单把600s延长就算解决。

### 全 GPU 部署修正与资源门

GSQ 16K/Q8 KV/单并行/检查点0，禁用投影并关闭估算封顶后，worker 的 GPU 层数参数为999999，
无 mmproj；加载7.37s，加载后物理空闲1894MiB。S-EX：38.74TPS、70.37s、2690输出（2552思考），
峰值14406/free1643MiB；第2题与预设不一致，严格匹配7/8。复核发现第2题包含“提示：使用导数定义”，
是否属于解答起点未在原prompt定义，这是样本判据歧义，不再把该差异判成确定能力错误；原expected与结果保留不改。
S-CH：37.74TPS、217.76s、8192输出（8128思考），正文仍空，峰值14412/free1637MiB。
全GPU使解码约增至原来的2.9倍，但没有解决默认思考截断与质量问题。

请求中添加 reasoning_effort=medium 的两次对照未生效：输入仍872/1330，输出token、正文与原档一致，
S-EX为69.72s/38.95TPS，S-CH为218.16s/37.66TPS且仍截断。不得将HTTP200当作参数已生效；
后续用加载态正式 promptTemplate 仅将默认 xhigh 改为 medium（原值可恢复），并核验输入token差异；
不再重复发送已证实无效的请求字段。该档保留思考，非关闭思考。GSQ容量变体同时扩至24K、微批128，
为15K输入和8192输出留空间，不将此组合收益只归给其中一个参数。

Unsloth 8K/Q8 KV/单并行/检查点0/无投影/全GPU，请求MTP关闭但当时未核实实际状态，加载16.64s，路径为
UD-Q3_K_XL。加载后显存15491MiB、空闲558MiB，未通过1024MiB门，**没有生成**，不是OOM。
限制60层GPU、physicalBatchSize=128后，8K加载9.01s、空闲1774MiB；为容纳相同8192输出预算与
5K输入，进一步扩到16K，加载9.26s、空闲1476MiB。16K档才进行同样三样本推理，8K档只计加载与资源门。
这是桌面显存约束下的部分卸载配置，不冒称Unsloth全GPU性能。

### Unsloth 16K、60层 GPU 的推理结果

| 样本 | 输入 | 输出（思考） | TPS | 墙钟秒 | 峰值/最低空闲 MiB | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| S-EX | 872 | 1167（1009） | 23.54 | 51.09 | 14699/1350 | 第2题同提示歧义，严格7/8，其余正确 |
| S-CH | 1330 | 8192（8149） | 24.37 | 338.08 | 14703/1346 | 截断，无正文 |
| S-LONG | 5159 | 2292（1554） | 23.57 | 104.47 | 14692/1357 | 40/40题号与边界精确匹配 |

**MTP配置回读与实际不符**：requested/getLoadConfig为speculativeDraftMtp=false，但worker实际
--spec-type draft-mtp、--spec-draft-n-max 3，usage也提供1197/7758/2262个草稿token与接受数量。
上述必须标为“实际MTP开启”，不能作为关闭基线或据此计算MTP提速幅度。未加载第二独立模型。
当前不继续扩大Unsloth显存或盲测更长上下文，先完成GSQ有效思考档与容量验证。

### GSQ 24K、中等思考（有效模板档）

将加载态Jinja默认xhigh改为medium后，输入token从872/1330降为830/1288，与9B一致，确认实际生效。
上下文24576、Q8 KV、全GPU、无投影、检查点0、微批128，加载13.22s；未关闭思考。

| 样本 | 输入 | 输出（思考） | TPS | TTFT秒 | 墙钟秒 | 峰值/最低空闲 MiB | 结果 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S-EX | 830 | 1403（1227） | 39.26 | 1.09 | 36.82 | 14451/1598 | 第2题同提示歧义，严格7/8 |
| S-CH | 1288 | 3478（2611） | 38.53 | 0.77 | 91.09 | 14459/1590 | 有正文、数学条件更完整，但原始JSON含未转义引号，且导读超两段，不能直接入库 |
| S-LONG | 5117 | 2178（1575） | 37.84 | 2.96 | 60.60 | 14459/1590 | 40/40精确 |
| S-XL | 15163 | 4008（2050） | 34.76 | 9.32 | 124.88 | 14453/1596 | 120/120精确；总token19171，无截断 |

GSQ容量已实测到约15K输入+4K输出，24K配置不等于已填满24K或任意任务95%成功。
章总结比9B写全了罗尔/拉格朗日条件，但存在JSON和篇幅契约问题，因此不能称整体质量已胜出。
下一对照仅把同模板medium改为low，保留思考及原AF prompt；检查格式、内容与耗时是否同时改善。

### GSQ low 对照与9B公平配置复核

GSQ低思考档三样本分别为34.53/106.86/55.03s，39.33/38.49/37.78TPS，输出1330/4082/1962，
思考1175/3254/1357；最低空闲1580MiB。章节JSON合法，但导读仍为7段、超约定篇幅，且比medium更慢；
长习题40个题号全多带方括号（分界40/40语义正确）。因此不采纳low为通用档位。

13:02首次恢复9B，配置逐项回读与原快照一致、worker唯一，但实际GPU只有31层；
不能只优化27B却把旧9B部署当其最优。剩余预算补9B相同24K/Q8 KV/单并行/无投影/检查点0/微批128的
全GPU对照与15K输入，随后再次恢复原40K配置。本轮总生成仍限制24次内。

9B相同24K全GPU配置加载5.62s，峰值10954MiB、最低空闲5095MiB；三样本解码52.56–54.59TPS，
高于GSQ约38TPS。S-LONG严格40/40通过，但输出8093已接近8192上限，其中7044是思考。
最后一次调用在9B相同优化配置扩至40K后测试15K输入，输出上限12288，避免把容量不足误当模型能力失败；
这不是与GSQ完全相同的上下文档，分别报告输出是否自然结束与实际消耗。随后恢复原始配置。

### 9B优化档完整结果

| 样本/配置 | 输入 | 输出（思考） | TPS | TTFT秒 | 墙钟秒 | 峰值/最低空闲 MiB | 结果 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S-EX / 24K | 830 | 4131（3753） | 54.59 | 0.38 | 76.06 | 10953/5096 | 分界8/8，题号全部多方括号，严格失败 |
| S-CH / 24K | 1288 | 6387（5817） | 53.37 | 0.31 | 120.00 | 10953/5096 | JSON合法，249/421字符、导读2段；中值定理条件仍遗漏 |
| S-LONG / 24K | 5117 | 8093（7044） | 52.56 | 1.06 | 155.10 | 10954/5095 | 40/40精确 |
| S-XL / 40K | 15163 | 12288（11581） | 48.33 | 3.26 | 257.52 | 11292/4757 | length，无正文，未完成120题 |

全部24次生成已结束。最终恢复原9B，完整配置字典与实验前快照逐项相同；当前唯一模型idle、queued=0，
AF在飞书数0、queued/running解析任务0。没有永久切换默认模型或修改600s。

### 环境、证据与复现

LM Studio 0.4.24+1；llama.cpp CUDA12 runtime 2.73.0；正式SDK 2.1.0；Windows 10.0.26200、RTX4080，
卡总显存16376MiB。首次生成11:56:56，末次13:10:12开始并用257.52s，13:15恢复；生成窗口约78分钟。

| 本地模型键 | 实际量化 | 主权重GiB（不含mmproj） |
| --- | --- | --- |
| qwen/qwen3.5-9b | Q8_0 | 8.8732 |
| qwen3.8-27b | Unsloth UD-Q3_K_XL | 12.2435 |
| qwen3.8-27b-gsq-rco | ISTA-DASLab GSQ-RCO IQ3_S | 10.9631 |

- 原始证据在根 `tmp/lm-bench-1117/`：`samples.json`、`sample-xl.json`、`*-S-*.json`共24份，
  `summary-results.json`逐次汇总usage、stats、资源与严格判定。目录不入git，清理前应保留本报告引用的证据；
  本文的参数与结果表是入库参考，不依赖临时日志才可读懂。
- `runtime.mjs`保存requested/getLoadConfig/身份；`inspect_worker.py`仅输出白名单参数；
  `original-runtime.json`与`final-restored-9b-load.json`的config相等，different_keys=[]。
  `benchmark.py`复用冻结材料，温度0、seed42、默认8192；9B最后长样本显式12288。
- GSQ medium的有效改动是正式加载参数promptTemplate中
  `reasoning_effort|default('xhigh')`→`reasoning_effort|default('medium')`，其余模板不变；
  后验输入token减少42。REST v0请求reasoning_effort=medium实测被忽略；公开runtime同名参数未单独验证。
- 纯文字模式的正式SDK实验性参数：llamaCppArgumentsOverride.enabled=true，
  disabledParameters=['--mmproj']，overrideParameters=[{key:'--no-mmproj',value:''}]，excludeAllConfig=false。
  UD另移除自动生成的--n-gpu-layers并显式指定60；只读回gpu=max不能代表实际层数。
- 资源采样每约1s，不是瞬时硬峰值。全部生成未记录OOM；最低可用RAM约6.00GiB、可用系统提交量约11.63GiB；
  UD全GPU的558MiB余量在生成前被拒绝，单独列为资源门失败。未测试模型冷启动连续循环、休眠恢复、
  共享显存、后台抢占、其他用户同时请求或8900端到端排队，不能外推为长期稳定性验证。
- 一次早期进程取证误输出内部临时认证字段，已停止完整命令行输出、改为白名单；未将该字段写入报告或结果，
  对应旧worker已卸载。正式.env认证值未输出。后续不应打印原始进程命令行。
- SDK配置依据：[官方加载配置](https://lmstudio.ai/docs/typescript/api-reference/llm-load-model-config)、
  [SDK 2.1.0类型声明](https://unpkg.com/@lmstudio/sdk@2.1.0/dist/index.d.ts)、
  [MTP发布说明](https://lmstudio.ai/changelog/lmstudio/lmstudio-v0.4.14)。配置说明只是依据，最终以本机worker与请求证据为准。

后续仅待选型/8900落点评审：GSQ章输出应验证结构化输出约束和篇幅提示是否改善，不能默默修复后冒充原始JSON；
先明确习题“提示”的归属，再冻结无歧义判据。实际MTP关闭、无思考模式、32K以上GSQ和代表性95%验证均未完成，
不将未测参数列成已证实推荐。达到本轮24次预算即停止，不为刷出好结果追加调用。

## 工作项

| 条目 | 交付 | 状态 |
| --- | --- | --- |
| W1 | 冻结样本、恢复基线及安全窗口 | 已完成，原配置逐项恢复 |
| W2 | 三模型加载与同条件推理、输出审阅 | 已完成实验，质量缺口如实保留 |
| W3 | 有收益的参数变体、长输入与资源边界 | 已完成预算内24次调用，不宣称全局最优 |
| W4 | 参数参考、比较结论、超时建议与验证 | 已完成，文档契约94项及ruff通过；完整API门禁仍有既有阻断 |
| W5 | 选型决定评审与后续 8900 落点 | 2026-12-05 用户裁决：Qwen4-35B-A3B 为本地文字模型默认（llamacpp 渠道），9B/GSQ 退役；结论承载移至 [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md)，本计划保持归档口径（前三款实测记录），8900 注册切换另立 B 类任务 |
| W6 | **双模型配置档定稿（2026-12-03 用户裁决）**：9B 担 30K、GSQ 担 24K，产出可直接照抄的配置正本与实测依据 | 已完成（见「双模型配置档」节），含 medium 档不可用负面结论与 2 倍差距否证清单；**已被 12-05 裁决取代**（GSQ/9B 退役） |
| W7 | **Qwen4-35B-A3B 部署与调优（2026-12-04/05）**：UD-IQ4_XS + engram 下载部署、24K 定档、启停脚本、业务链两轮实测、内存带宽上限确认（DDR4 29 GB/s）、mmap 对照 | 部署定稿已完成；**后续调优（Engram 常驻/ncmoe 分层/MTP/看门狗）移至 [Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md)** |

## 过程与证据

- **2026-12-05 选型确认 + 业务层真实任务实测（用户裁决：REQ-174 确认使用 Qwen4-35B-A3B，进入业务层面测试）**：
  ① **24K 上下文档部署**＝`scripts/qwen4_server.py` 定稿（`--cpu-moe` + `--load-mode none` +
  `-ub 2048` + `--ple` engram + `-np 1`，CTX 24576——生产 `DomainPipeline`/`CoursePipeline`
  强制 max_tokens≥16384，8192 档装不下）。加载 ~2 分钟，显存 ~4.5 GiB + RAM ~17.2 GiB。
  ② **服务稳定性定谳**＝夜间三次 0xc0000409（WER BEX64）均为空闲触发；今晨「进程消失」
  复核为脚本包装层生命周期问题（父进程退出连带管道关闭），非模型缺陷。**idle-test 三连发
  全程存活**（[idle-test.json](../../../../tmp/lm-bench-1204/idle-test.json)：冷 6.4 → 热 41.06 →
  41.53 TPS），业务链全程存活；engram 冷页热身约 320s 为固定成本，热身后 41–43 TPS 稳定复现。
  ③ **业务链两轮实测**（生产 `domain@v9 → courses@v9` 真实模板+校验器+修复重试，样本=高等数学/
  本科-硕士，与 12-03 9B/GSQ 同表对照；证据 `tmp/lm-bench-1204/raw-q4/`）：
  - 第一轮（默认思考）：Qwen4 默认开思考且 `reasoning_content` 不计入 `reasoning_tokens`
    （usage 恒 0）——A 臂 8192 token 全烧 reasoning、正文 0 字（与 12-03 9B 同病），
    B-domain 因证据充分收敛（591.58s，11.93 TPS，正文 1822 字）。
  - 第二轮（`reasoning_effort=off`）：**B 臂全通**——B-domain 132.2s / 1043 token /
    7.89 TPS，方向 6 个（main 4 + branch 2），无名称漂移；B-courses 213.84s / 1705 token /
    7.97 TPS，**10 门课一次通过校验**（基础 4 / 主干 6，先修链正确），JSON 合法无转义问题，
    是三款模型中**首个 courses@v9 一次通过**的（GSQ 两次 validate_failed）。
  - A 臂单点缺陷：reason 值内出现未转义引号（`""高等数学"是…"`）导致 JSON 解析失败，
    修复重试复现同样转义（repair 也带同缺陷）；属可修复的输出形状缺陷，不是能力缺陷。
  ④ **TPS 口径澄清**＝业务链 7.9–12.1 TPS 是**含 thinking 关断+短输出（952–1705 token）+
  per-request 墙钟**的读数；41–43 TPS 是 2048+ token 纯解码稳态。**有效墙钟**：
  B-domain 132s + B-courses 214s ≈ 5.8 分钟完成双步链，对照 9B 同链约 26s+19s（含思考关断）。
  ⑤ **真实上下文测算**＝生产链实测 prompt token：domain@v9 无证据 1306 / 带检索证据 1905 /
  courses@v9 3206；`REF_TEXT_LIMIT=8000` 字符（≈4K token）是上游输入截断上限；
  `max_tokens≥16384` 强制 + 输入 5K → **24K 上下文档确认为生产适配档**（与 12-03 双模型
  配置档一致），30K 档（9B 分工）对 Qwen4 显存无余量（4.5 GiB 已占 + 4080 16 GiB 总量）。
  ⑥ **对比结论（供 S4 评审）**＝质量：Qwen4 B 臂 courses 一次通过 10 门课，胜 GSQ（两次
  validate_failed）与 9B（6-8 门但 B-domain 名称漂移「数学分析」）；速度：稳态解码 41–43 TPS
  为 GSQ 2.5 倍、9B 的 70%；业务链墙钟 5.8 分钟 vs 9B 约 0.75 分钟 vs GSQ 约 5.3 分钟（且
  GSQ courses 失败）。**风险**：A 臂引号转义缺陷需在 Tracker 修复链路中验证 repair 兜底
  有效性；idle fastfail 需业务侧避免长时间空置（或升级 llama.cpp 修复版本）。
  未改业务默认值，8900 注册表落点仍待 ADR 评审。

- **2026-12-04/05 Qwen4-35B-A3B 部署实测（用户裁决：GSQ 出局、转向 Qwen4-35B-A3B UD-IQ4_XS）**：
  ① **GSQ「KV 溢出」假说否证**＝用户提交的「27B 因 KV PCIe 溢出掉速、≤8K 可回 34–40」与
  12-03 证据矛盾：74-token 短 prompt 稳态仍 17.31 TPS（KV 仅几 MB 零 PCIe）、8K→24K 扫描
  溢出比例变化 TPS 恒定、8K 全 GPU 档实测 15.48。瓶颈为逐 token 全量权重读取带宽墙
  （IQ3_S 11.77 GB ÷ 17.31 ≈ 4080 峰值带宽 43%）。GSQ 按「TPS 无法 30+ 且思考档缺陷」出局，
  存档对照，不再投入调优。
  ② **新模型部署**＝Qwen/Qwen4-35B-A3B（MoE 256 选 8+1，40 层仅 10 层全注意力，KV 头 2×256）
  unsloth UD-IQ4_XS（29.84 GiB 两分片）+ engram-IQ4_NL（10.73 GiB，`--ple` 必需件），
  落 `model/qwen/`（.gitignore `/model` 已覆盖），三文件 SHA-256 记 `tmp/lm-bench-1204/hashes.json`。
  llama.cpp 支持 2026-12-03 才合入（PR #33626），LM Studio runtime 2.84.0 尚不支持，
  经官方 CUDA 12.4 预编译 b12977（v1.1.1）承接，启停脚本 `scripts/qwen4_server.py`（端口 8905）。
  ③ **瓶颈定谳（三轮诊断）**＝首测 6.63 TPS 远低于 30–40 预期；分层扫描全专家 CPU 2.89 /
  部分 GPU 回收反降 2–4 / 全 GPU OOM 崩溃；三假设对照（mmap/none/ub）定位
  **模型 17 GB mmap 工作集换页**为主因（`--load-mode none` + `-ub 2048` 后短输出 512 达 43.12）；
  长输出冷启动仍 6–8 的残差由 diag3 定谳为 **engram/ngram 冷页换入**：同进程第二跑
  **41.65 TPS**，去 engram 反降至 3.30（证明 engram 热态为正收益）。final2 复现
  冷 6.05 → 热 **42.93 TPS**，业务批量任务须先热身一轮再计吞吐。
  ④ **已知边界**＝服务空闲数分钟内可触发 ucrtbase 0xc0000409 fastfail 崩溃（WER BEX64），
  连续请求模式下全程存活（crash-watch 15/15 探活通过），业务使用不受影响，重启即可恢复；
  engram 冷页首跑约 5 分钟属预期行为；`--n-cpu-moe N` 数字形式触发 GGML 断言崩溃，
  必须用 `--cpu-moe`；draft-MTP 有已知 CUDA bug（#33673）本轮未开。
  ⑤ **结论与落点（待评审）**＝Qwen4-35B-A3B 热身稳态 42.93 TPS 达用户 30–40 预期，
  为 GSQ（17.31）2.5 倍、9B Q8（61.69）的 70%；长上下文档待测（本轮 8K 探路档），
  模型能力对照（REQ-174 S4 评审材料）与生产注册表落点另行评审，未改业务默认值。
  证据：`tmp/lm-bench-1204/`（hashes.json、q4-bench-r1.json、sweep-ncmoe.json、
  diag2.json、diag3.json、q4-bench-final.json、final2.json、crash-watch.log、
  unsloth-readme.md、unsloth-qwen4-docs.html）。

- 2026-11-17 用户初筛裁决：GSQ IQ3_S优先，9B Q8共同进入第二轮，UD-Q3_K_XL仅备选；  GSQ的24576上下文接受为下一轮基线，不是95%稳定容量定档。“思考更少、成果更多”只作为待验证
  假设。下一轮以Tracker现有prompt为准，分别验证共享检索与生成效果，不续用本轮24次预算；
  不改本行S判据、不切生产默认，永久配置及ADR另行评审。

- **2026-12-03 双模型配置档定稿（用户裁决：9B 担 30K、GSQ 担 24K）**：本轮实测补三条硬读数，
  全部落「双模型配置档」节，本节记取证过程与负面结论。
  ① **9B Q8 30K 可行性**＝`lms load "qwen/qwen3.5-9b" -c 30720 --gpu max --parallel 1` 加载
  25.42s 成功，加载后显存 12 234 MiB（增量 10 520 MiB）、**剩余 4 142 MiB**；同题 4096-token
  长输出 **61.04 TPS**（completion 2 164／35.45s，finish=stop），与 24K 档 61.69 TPS 基本持平
  ⇒ 上下文 24K→30K 不伤吞吐，9B 可稳定担 30K。脚本 `tmp/lm-bench-1203/_bench_30k.py`，
  原始读数 `bench-30k.json`；实验后已恢复原加载态（qwen3.8-27b／8192／parallel 4）。
  ② **GSQ medium 档不可用**（决定性负面结论）＝短问题上 `low`/`medium`/`high` 三档 reasoning
  均为 27 token、行为完全相同，证明该模型只有开/关两态；真实 `domain@v9` prompt（2 966 字符）
  下 reasoning 随 max_tokens **线性增长且永不收敛**（512→512／2048→2046／4096→4082／8192→8145），
  正文恒为 0 字、finish 恒为 length，8192 档耗 494.72s。⇒ 生产上 GSQ 必须
  `reasoning_effort="none"`，不能给思考预算。
  ③ **2 倍差距的假设逐条否证**＝REQ-174 记录 34.76–39.26 TPS，本轮多次实测 14.39–17.31 TPS。
  先证测法无问题（同法 9B 61.04–61.69 高于记录 52.56–54.59），再逐条排除：**模型文件未替换**
  （IQ3_S 10.9631 GiB、mtime 2026-09-17，早于 11-17 实测）；**运行时升级非原因**（切回记录所用
  `llama.cpp-win-x86_64-nvidia-cuda12-avx2@2.73.0` 重测得 **14.39 TPS**，当前 2.84.0 得 14.85 TPS，
  旧版反而更慢——脚本 `_probe_runtime_regression.py`、读数 `runtime-regression.json`，实验后已
  切回 2.84.0 并恢复加载态）；**参数未配好非原因**（offloadRatio=max 已把 15.80 提到 17.29，
  unified/fa 四组对照 17.18–17.55 已是上限）；**KV 位置非原因**（上下文 8K→24K 扫描 TPS
  15.15–15.74 几乎不变）。剩余未检验项＝当时 GPU 更空／原记录 TPS 算法不同／当时 GGUF 内容不同
  （REQ-174 原始证据目录 `tmp/lm-bench-1117/` 已丢失，无 hash 可查）。**本轮不追加实验**，
  差距作为已知未解释项交用户裁决，不写成已解释。
  ④ **参数调优全景**（含唯一有效项与无效项）已并入配置档「参数取舍的实测依据」表；
  最终 GSQ 配置写入 per-model 配置文件并重载验证（24K／parallel 1／13 685 MiB）。

- 2026-11-17：当前 9B Q8_0 已加载（不是本会话加载），ctx=40960、parallel=4、vision=true、
  idle、queued=0、TTL=null；总显存 16376 MiB，used=12838 MiB，free=3211 MiB。
  8900 文字槽指向 9B，图像 MinerU 未运行、Tracker 离线；17 本书的 curation_in_flight 全假，
  queued/running 解析任务共 0。本会话不因此宣称有跨进程排他锁，换模前重查。
- 2026-11-17：样本哈希在首次推理前冻结；隔离驱动最初因缺 psutil 在请求前退出，零模型调用，
  改用 Windows 标准内存 API 后执行。9B 三样本共约 498s，见结果表。GSQ 的首样本约 13 TPS；
  runtime 日志明确 layer 3 on CPU、Flash Attention over K/V rows 被禁用，说明 gpuStrictVramCap
  的保守估算触发层卸载，getLoadConfig 里的 gpu=max/FA=true 不能冒充实际全 GPU/FA 生效。
  本轮继续先取证实际层数，再用有余量的受控配置修正，不把慢配置当成模型本身最终性能。
- 2026-11-17：实际 worker 参数确认 GSQ 只有 --n-gpu-layers 54，而非全卸载；首样本显存峰值
  13909 MiB、空闲最低 2140 MiB、GPU利用率中位31%、功耗78W，慢因有 CPU 往返证据。
  下一变体使用正式 SDK 的 llamaCppArgumentsOverride 移除 --mmproj，保持原聊天模板与文字任务；
  关闭保守估算的 gpuStrictVramCap 才能请求全 GPU，以实际物理空闲≥1024 MiB 的观测门替代，
  不修改 LM Studio 持久设置。加载后若余量不足不生成，卸下本轮实例并回到安全配置。
  此变体同时改变投影与放置，属于纠正部署形态的组合，不把收益单独归给某一参数。
- 2026-11-17：新授权下 estimate-only 成功：GSQ 16K/full GPU/parallel1 估算 14.57 GiB；
  UD 8K/full GPU/parallel1、估算请求MTP off时为15.30GiB（不代表实际关闭状态）。UD 的 key 同时匹配两款，CLI 明确选第一款
  qwen3.8-27b；实际加载必须核对具体路径，不能把估算当身份/显存实测。

- 2026-11-27 身份迁移（ADR 0036）：FEAT-003 → REQ-194；REQ-174 当前为普通任务，父任务 REQ-194。2026-11-17 及以前过程证据保留原文与旧编号。

## 验证与验收

2026-12-03：双模型配置档新增后，`pytest tests/contract -q` **142 passed**；配置档的每条读数都可
追溯到 `tmp/lm-bench-1203/` 下的原始 JSON（`bench-30k.json`、`runtime-regression.json`、
`steady-tps.json`、`context-sweep.json`、`offload-diag.json`、`tune-remaining.json`、
`kv-on-gpu.json`）。两个实验脚本结束时均恢复实验前加载态并读回确认，未留下非原状实例。

2026-11-17：QED_env下 `pytest tests/contract -q` 为 **94 passed**，`ruff check backend tests`
为 **All checks passed!**，本轮受管文档diff无空白错误。独立审阅核对24份汇总及恢复快照，指出UD8K的
“MTP关闭”无实际证据；已改为“请求关闭、实际未核实”，并收窄Unsloth选型结论。
换模探针每次复核LM身份/idle/queued与书目在飞标志；解析任务列表只在进出场复核，未每次重复，
因此不声称完整跨服务排他控制。新增报告仍为未跟踪文件，未擅自提交；REQ-174保持In Progress等待S4评审。

逐款保存输入哈希、完整输出、真实统计、加载参数及失败；人工审阅正文而非只看 JSON 可解析。
文档契约门禁和差异检查独立执行。本轮不重跑存在导入期真实配置/数据库副作用的 API 全量门禁，
此前全量收集失败不冒充已修复或全绿。

## 回滚

实验前快照保存 9B 的实际加载配置；仅卸载本轮空闲实例。结束后用快照恢复 9B，读回身份与参数、
确认无在飞/无额外驻留。临时依赖不写项目 package.json、不改变系统默认环境。业务配置没有改动则无需回退。

## 关闭与归档

三模型与变体证据完成后提交结论评审，选型决定经 ADR 接受才进入 B 类 8900 配置实施。
参考报告按 Retain 保留；未达到的质量或 95%代表性验证如实列出，不以研究工作量替代验收结果。

### 关闭判定（2026-12-06）

**用户原话**：「现在可以先确认REQ-174阶段性告一段落，可以收尾，特别是（本地文字模型筛选与参数实测参考（local-model-selection-benchmark））等可以收尾」。

| 判据 | 达成情况 | 证据 |
| --- | --- | --- |
| S1 三款逐一受控加载并记录成功或失败与调整证据，单模型串行且恢复原加载态 | 达成 | 「实测结果与配置建议」节逐款读数；2026-12-03 实验脚本结束时恢复原加载态并读回 |
| S2 同一冻结样本有输入哈希、输出审阅、token、TPS、耗时和资源证据，不以估算冒充实测 | 达成 | `tmp/lm-bench-1203/` 原始 JSON（bench-30k / runtime-regression / steady-tps / context-sweep / offload-diag / tune-remaining / kv-on-gpu） |
| S3 专门文档列常用有效参数、模型比较、最佳已测配置、600s 适配判断与 95% 证据边界 | 达成 | 本计划「最佳已测参数与适用范围」「600秒与95%边界」两节 |
| S4 选型结论与 8900 后续落点经评审，不静默更改业务默认值，文档契约门禁通过 | 达成 | 2026-12-05 用户裁决 Qwen4 为默认、9B/GSQ 退役；8900 注册切换已随 Qwen4 调优计划 W7 落地；门禁见「验证与验收」 |

**移交**：后续调优（Engram 常驻 / ncmoe 分层 / MTP / 看门狗）归
[Qwen4 调优探索计划](../../../plans/2026-12-05-qwen4-deployment-tuning.md)，已于 2026-12-06 完成 W3/W4/W5。
本计划按 **Retain** 归档（保留三款实测与失败分母），不随 REQ-174 行关闭而删除。
