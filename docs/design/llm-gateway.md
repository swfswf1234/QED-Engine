# LLM 统一网关设计（llm-gateway）

设计状态：Accepted
实现状态：In Progress
最后更新：2026-11-29
确认状态：已确认
关联代码：`backend/qed_engine/services/llm/gateway.py`、`backend/qed_engine/services/llm/registry.py`、`backend/qed_engine/services/llm/clients.py`、`backend/qed_engine/services/llm/call_log.py`、`backend/qed_engine/services/llm/local_adapt.py`、`backend/qed_engine/services/learn/annotations.py`（学习面注解按需生成腿，经本网关 `call_text` 出行）、`scripts/qed_engine_service.py`、根 `.env.example`（`config.py`/`monitor.py`/`control.py` 的改动另归其主设计文档，`model_manager.py` 与本地模型生命周期操作归 [local-model-management.md](local-model-management.md)，本设计只在正文引用）
关联测试：`tests/test_llm_gateway.py`、`tests/test_llm_local_adapt.py`、`tests/test_llm_registry.py`、`tests/test_llm_clients.py`、`tests/test_llm_model_manager.py`、`tests/test_llm_call_log.py`、`tests/test_llm_endpoints.py`、`tests/test_qed_engine_service.py`、`tests/test_qed_qwen_service.py`、`tests/test_qed_mineru_service.py`
关联 ADR：[ADR 0002](../history/adr/v0.1/0002-frontend-and-port-centralization.md)、[ADR 0005](../history/adr/v0.1/0005-control-center-service-hosting.md)、[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)、[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)、[ADR 0033](../adr/0033-management-components-model-spend-and-rag-boundary.md)、[ADR 0035](../adr/0035-unified-sixteen-table-database-design.md)
关联计划：[PLAN-046](../history/plans/2026-09/2026-09-16-llm-registry-unification.md)（定档来源）

## 背景与目的

本设计定义三项目统一的**模型调用网关**：8900 提供 LLM 网关端点（文字/图像/向量），负责
槽位路由、资源互斥与调用记录。分工：本地模型生命周期与 runtime 适配归
[local-model-management.md](local-model-management.md)；配置变量唯一事实源归
[project-configuration.md](project-configuration.md)；控制台 UI 展示归 [admin-console.md](frontend/admin-console.md)；
文档解析不归本网关（[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)）——解析管线
归 Axiom-Flow 并经引擎适配器直连本地模型服务，`/llm/vision` 只服务控制台测试与通用视觉用途。

核心约束与约定：

- 根 `.env` 是密钥唯一事实源（`API_KEY` 唯一密钥 + `QED_API_PROVIDER` 选厂商），子项目公共键
  经「向上查找父目录 `.env`」由根兜底、不重复持有；统一 `QED_API_SELECT` + `API_KEY` +
  `QED_API_PROVIDER` 三个核心变量，QED-Tracker 与 Axiom-Flow 参照执行。
- 硬件约束：本机 4080（16GB 显存），文字模型与图像模型不能同时进 GPU，由此产生单活互斥设计。
- 调用方式按能力分路：QED-Tracker 文字能力支持 direct/gateway；Axiom-Flow 梳理文字固定经 8900
  网关，解析图像经自身引擎适配器直连模型服务。子项目 direct 能力不依赖 8900 在线。
- 生产调用账由 8900 统一写入 `qed_llm_calls`。8901 direct 模式是已确认的外部写方例外；AF 不
  重复自写生产账，本地写器只用于隔离测试与历史兼容验证。8900 提供账目检索端点。
- 模型供给限本地模型、当前可用免费模型或工具，以及经用户明确确认支出的模型或工具；登记模型
  身份不等于授权付费调用，付费供给不得自动启用（[ADR 0033](../adr/0033-management-components-model-spend-and-rag-boundary.md)）。
- 前端控制台布局：服务管理四卡 + 基础设施（MySQL）+ 资源监控（GPU 总览 + 文字/图像两槽位卡，
  向量不出卡）+ 调用记录检索页（见下文与 [admin-console.md](frontend/admin-console.md)）。

## 来源、渠道与调用拓扑

```mermaid
flowchart LR
    subgraph QEDEngine[QED-Engine 8900]
        GW[LLM 网关<br/>/llm/text /llm/vision]
        MM[模型管理器<br/>资源互斥 QED_RESOURCE_GUARD]
        CL[调用记录<br/>qed_llm_calls]
        MM --> GW
        GW --> CL
    end
    subgraph LocalText[本地文字 runtime（槽位渠道，默认 QED_LOCAL_RUNTIME）]
        LMS[LM Studio :5001（默认，半托管）<br/>llama-server :5001（预留）]
    end
    subgraph LocalImage[本地图像模型]
        MRU[MinerU 容器<br/>127.0.0.1:5002]
    end
    subgraph API[API 供应商]
        APIT[文字 qwen-plus]
        APII[图像 qwen-vl-ocr]
    end
    subgraph Tracker[QED-Tracker 8901]
        TR[llm_client 兼容层]
    end
    subgraph Axiom[Axiom-Flow 8902]
        AX[解析管线 + 引擎适配器]
    end
    subgraph FE[前端 8903]
        CON[控制台<br/>GPU 总览/依赖卡/调用检索]
    end
    GW -- api 模式 --> APIT
    GW -- api 模式 --> APII
    GW -- local 模式 --> LMS
    GW -- local 模式（测试） --> MRU
    TR -- direct 模式 --> APIT
    AX -- 梳理文字 --> GW
    AX -- 解析直连（ADR 0014） --> MRU
    AX -- 解析 api 档位 --> APII
    TR -- qed-engine 模式 --> GW
    GW --> CL
    TR -- direct 模式：外部写方 --> CL
    CON --> GW
    CON --> CL
```

- **来源（source）**：`api` | `local`，槽位级运行态选择（控制台每卡独立，写 `manifest.source`）；
  全局 `QED_API_SELECT` 仅为该槽位未选择时的默认值。
  - `api`（默认）：走 API key 调用供应商（文字/向量按身份解析，当前 qwen 系），不启动本地模型。
  - `local`：文字走槽位渠道所选本地 runtime、图像走 MinerU（5002）。
- **本地渠道（runtime）**：`lmstudio`（默认，半托管）/ `llamacpp`（llama-server）/
  `docker`（MinerU / 未来 llama.cpp 打包服务复用），同为槽位级运行态（`manifest.runtime`），
  全局 `QED_LOCAL_RUNTIME` 仅为默认值。runtime 同化语义见
  [local-model-management.md](local-model-management.md)。三项目经网关的调用透明性由注册表解析保证。
- **QED-Tracker 模式**：`QED_API_SELECT=qed-engine` 时文字调用 HTTP 走 8900 网关；direct 模式用
  自身 `API_KEY` 直连供应商，不依赖 8900 在线，并按外部写方例外记录调用账。
- **Axiom-Flow 分路**：梳理文本由 `kp_engine=qed-gateway` 固定走 8900 `POST /api/v1/llm/text`；
  解析图像由引擎适配器直连模型服务。AF 已删除 `QED_API_SELECT`／`QED_LLM_GATEWAY_URL`，
  网关地址由 `QED_ENGINE_GATEWAY_URL` 提供。
- **Axiom-Flow 与 MinerU**：MinerU 编排与模型文件归 QED-Engine 管理；文档解析不经本网关——
  Axiom-Flow 解析管线经引擎适配器直连本地模型服务（MinerU 5002 等），模型选择在 Axiom-Flow
  配置（`AXIOM_OCR_ENGINE`），换模型不改调用链
  （[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)）。
- 子项目按各自能力维护适配层：Tracker 用 `llm_client.py` 切换 direct/gateway；AF 梳理用
  `KpGatewayEngine`，解析用引擎适配器。适配差异不改变业务调用方的输入输出契约。

## .env 变量与网关约定（唯一事实源见 project-configuration.md）

### 通用变量（三项目 `.env` 均含）

```ini
# ============ 模型模式与密钥 ============
# 默认来源（槽位未选择时生效；控制台槽位级选择写 manifest.source）
# api（默认，API key 调用）| local（本地模型）| qed-engine（仅子项目，经 8900 网关）
QED_API_SELECT=api
# 唯一供应商 key（逐厂商 key 已取消）
API_KEY=
# 厂商选择（api 模式）：qwen（默认）/ deepseek / glm（注册表预留）
QED_API_PROVIDER=qwen
# qed-engine 模式读取；local/api 模式忽略
QED_LLM_GATEWAY_URL=http://127.0.0.1:8900
```

- **密钥收敛**：逐厂商 key（`QWEN_API_KEY` / `DEEPSEEK_API_KEY` / `GLM_API_KEY`）已取消，
  `API_KEY` 唯一 + `QED_API_PROVIDER` 选厂商，**没有旧变量别名回退**。子项目侧存量别名
  （`AXIOM_API_KEY` / `DASHSCOPE_API_KEY`）由其执行侧按自身门禁决定退役，本设计不要求一次性删光旧变量。
- 三项目各自的非密钥私有配置（端口、数据目录、模型名、`QED_DB_*` 等）继续由各自 `.env` 承载。

### 根 `.env`（QED-Engine）额外变量

```ini
# ============ 本地模型与资源互斥 ============
QED_LOCAL_RUNTIME=lmstudio                  # 本地渠道默认值：lmstudio（默认）/ llamacpp / docker
QED_MODEL_URL=http://127.0.0.1:5001/v1      # 文字模型地址（lmstudio / llamacpp 共用）
QED_OCR_MODEL_URL=http://127.0.0.1:5002    # 图像模型地址（MinerU 容器，健康端点 /health）
QED_LMSTUDIO_TOKEN=                         # 仅 lmstudio 渠道需鉴权（密钥类）
QED_RESOURCE_GUARD=true                     # 单活仲裁开关：启动一方前先停其他在跑本地模型
```

- 根仓库私有本地模型变量即上表五个（四段式：渠道默认 / 文字地址 / 图像地址 / 鉴权 + 互斥开关）；
  `QED_MODEL_URL` 合并 LM Studio 与 llama.cpp 地址。旧名 `QED_LMSTUDIO_URL` / `QED_QWEN_URL` /
  `QED_MINERU_URL` 已删除不用。跨项目变量（`QED_API_SELECT` / `QED_API_PROVIDER` / `API_KEY` /
  `QED_LLM_GATEWAY_URL` / `QED_MODEL` 等）保持原名，子项目零改动（MinerU 直连的 Axiom-Flow 除外，
  其直连地址读 `QED_OCR_MODEL_URL`，见 [project-configuration.md](project-configuration.md)）。
- `QED_LOCAL_RUNTIME`：槽位未在控制台选择渠道时的默认值；槽位级选择写运行态
  `manifest.runtime`（见 [local-model-management.md](local-model-management.md)）。
- **资源互斥语义（单活仲裁）**（`QED_RESOURCE_GUARD=true` 时，由模型管理器执行）：

  - 启动/调用任一本地模型前：遍历注册表其他全部本地候选槽位，在跑的一律停止（LM Studio 卸载
    模型释放显存；llamacpp/docker 停进程/容器）——本地同时最多一个模型进 GPU（4080 16GB）。
  - 批处理方向：文字批处理期间图像模型保持停止，图像批处理期间文字模型保持停止，不在同一批内
    交叉；互斥在模型服务启动时自动完成，批任务天然分阶段。
  - `QED_RESOURCE_GUARD=false` 时跳过自动互斥，模型共存由用户自行负责。

### 模型身份变量（每槽位一个，值不分 api/local）

```ini
# ============ 模型身份（值 = 注册表身份名，解析规则见下节）============
QED_MODEL=qwen-plus               # 文字槽位身份（运行态 manifest.active 优先）
QED_OCR_MODEL=qwen-vl-plus        # 图像槽位身份
QED_EMBEDDING_MODEL=text-embedding-v4   # 向量槽位身份
```

- 身份变量值统一为**模型身份**（模型参数不区分 API 还是本地两套）；身份 → api 引用 / 本地引用
  的映射归注册表，运行态覆盖经 `manifest.active`（见 [local-model-management.md](local-model-management.md)）。

## 模型身份注册表（`services/llm/registry.py`，唯一事实源）

注册表 = **身份目录**（模型身份 → api 引用 / 本地引用 / 备注）+ **槽位解析**（来源 × 渠道 ×
身份 → 具体端点与模型名）。api 侧地址解析层为 `clients.PROVIDERS`（降级为注册表 api 引用的
解析实现），本地侧由 runtime 适配器承载（见 [local-model-management.md](local-model-management.md)）；
两端统一经注册表解析，不分 api/local 双表。

**身份目录**（本地文字身份 2026-12-06 收窄为两枚，2026-12-08 REQ-207 双档化后为三枚）：

| 槽位 | 身份 | 备注（description，控制台一句话） | api 引用 | 本地引用（runtime: 标识） |
| --- | --- | --- | --- | --- |
| `text` | `qwen-plus` | 通义千问 Plus，云端通用文本模型 | qwen@dashscope | 无（API 停用后仅占位） |
| `text` | `deepseek-v4-flash-0731` | DeepSeek V4 Flash（0731），DashScope 兼容模式托管 | qwen@dashscope | 无（API 停用后仅占位） |
| `text` | `qwen4-35b-a3b-64k` | Qwen4-35B-A3B MoE，本机 llama.cpp b12977（默认文字模型，64K 档） | 无 | llamacpp: model/qwen/qwen4-35b-a3b/…-00001-of-00002.gguf |
| `text` | `qwen4-35b-a3b-128k` | Qwen4-35B-A3B MoE，本机 llama.cpp b12977（128K 长上下文档，同一份 GGUF） | 无 | llamacpp: model/qwen/qwen4-35b-a3b/…-00001-of-00002.gguf |
| `text` | `qwen3.5-9b` | Qwen3.5 9B，轻量本地模型（5001 lmstudio 后端，与 Qwen4 互斥） | 无 | lmstudio: qwen/qwen3.5-9b |
| `vision` | `qwen-vl-plus` | 通义千问 VL Plus，云端视觉模型 | qwen@dashscope | 无 |
| `vision` | `mineru` | MinerU 文档解析模型，本机 Docker 已部署 | 无 | docker: mineru |
| `embedding` | `text-embedding-v4` | 通义文本向量模型 v4 | qwen@dashscope | 无（预留） |

> **退役记录（2026-12-06）**：`qwen3.8-27b` 随 REQ-174 选型收尾移除；文字槽位本地回退身份
> （`SLOT_LOCAL_FALLBACKS`）由 27B 改为 `qwen4-35b-a3b`。llama.cpp 渠道只保留 Qwen4、
> LM Studio 渠道只保留 9B，共用 5001 互斥。
> **双档部署（2026-12-08 REQ-207 用户裁决）**：Qwen4 扩为 64K/128K 两枚部署身份——同一份
> GGUF、同一 llamacpp 渠道，仅加载参数不同（2026-12-16 起：64K＝ncmoe 20 + MTP on，
> 128K＝ncmoe 20 + MTP off；参数档案见
> [local-model-management.md](local-model-management.md)「Qwen4 定稿参数」）。默认/回退仍指
> 64K 档；strata 待上线三前置不变。**同日改名裁决**：64K 身份 `qwen4-35b-a3b` →
> `qwen4-35b-a3b-64k`（双档均不声明 label，下拉/显示直接用带档位后缀的身份名——原长
> label 在窄下拉里被截断成两档难分，用户实报）；旧名经 `LEGACY_IDENTITY_ALIASES` 兼容映射，
> 残留 `.env`/manifest 值不会静默回退槽位默认。

**来源与渠道（槽位级）**：

- **来源（source）**：`api` | `local`。取值优先级 `manifest.source`（运行态，控制台选择）
  > 全局 `QED_API_SELECT`（默认）> 槽位默认 `api`。
  **2026-12-06 用户裁决：API 模式停用（「当前API已经无效可用先空着」）**——控制台来源下拉对
  有本地候选的槽位（text / vision）只回「本地部署」一项，`.env` 默认 `QED_API_SELECT=local`；
  api 代码路径与 api 身份保留不删，恢复时改 `slot_source_options` 与 `.env` 默认即可。
- **渠道（runtime，仅 local）**：`lmstudio` | `llamacpp` | `docker`（可写入 `manifest.runtime`
  的三种形态，= `registry.LOCAL_RUNTIMES`）。取值优先级 `manifest.runtime`（运行态）> 槽位默认
  runtime（`text` = `QED_LOCAL_RUNTIME`，`vision` = `docker`，`embedding` 无）。`api` 来源下渠道
  恒为「直连」（`direct`）。
- **渠道选项**（控制台下拉，按槽位从注册表派生）：每槽位提供的渠道集合由 `SLOT_CHANNELS`
  决定（文字 = llama.cpp / LM Studio / strata，图像 = 只有 Docker）；集合内某 runtime 在槽位下
  有至少一个身份引用 = `available`（登记可用），否则 `pending`（待上线）。
  **口径变更（2026-12-07 用户裁决）**：文字槽位**移除 Docker 选项**、**新增 strata 选项
  （待上线）**；图像槽位**移除 llama.cpp 与 LM Studio 选项**（从未有图像身份引用）。控制台
  文字渠道下拉因此为「默认 / llama.cpp / LM Studio / strata(待上线)」，图像为「默认 / Docker」。
  strata 作为 Qwen4 的第二个本地渠道登记（同一身份、同一份 GGUF）；它**不在**
  `LOCAL_RUNTIMES` 内，上线前置见 [local-model-management.md](local-model-management.md)
  「槽位与 runtime」节的 strata 三件套。
- **模型选项**（控制台下拉，按「来源 × 渠道」过滤）：`api` → 有 api 引用的身份；`local` →
  有该 runtime 本地引用的身份。选项 `label` 取 `Identity.display_label`（有 `label` 用 label，
  否则用身份名），`value` 恒为身份名——Qwen4 双档不声明 label，下拉显示即
  `qwen4-35b-a3b-64k` / `qwen4-35b-a3b-128k`（2026-12-08 改名裁决：短名防窄下拉截断）。

**解析规则**（`registry.resolve(settings)`，gateway / model_manager / 端点层统一消费）：

1. 身份取值优先级：`manifest.active`（运行态，控制台选择）> `.env` 身份变量 > 槽位默认身份。
2. `api` 来源：身份的 api 引用；无 api 引用 → 回退 `.env` 身份变量对应的已注册 api 身份 >
   槽位厂商默认模型（告警一次，不阻断）。
3. `local` 来源：身份的本地引用（按生效 runtime 匹配）；身份无该 runtime 引用 → 回退槽位默认
   本地身份（告警一次，不阻断）；连回退身份也无该 runtime 引用时按槽位分岔——**文字槽位**
   走 A-6 继承兜底（`model` 留空，由网关发现式继承单活 runtime 已加载模型，见「本地模型
   适配层」节）、**图像槽位**仍写 `error` 判失败；**槽位无本地候选（embedding）→ 来源固定
   `api`**，不随全局 `QED_API_SELECT=local` 切换（解析恒成功，避免必失败槽位）。
4. `description` 供控制台「备注」行展示；`ready`（探针/配置）供「可用」行展示，不阻断解析。

- **插拔约定**：新增本地模型 = 注册表加身份条目（+ 对应 runtime 引用），不改 gateway/clients
  调用链；新增厂商 = api 引用加条目；未来 AGENT/MCP 统一配置以同一注册表为准，能力方向见
  [8900 服务目标](../goals/8900-qed-management.md)。

## 请求侧熔断与调用可观测（W11/W17④，待审设计）

> **设计状态：待审**——蓝图来自 [REQ-194 壳](../plans/2026-09-23-local-model-stability-round.md)
> 监督器设计 §7 与「文字模型三项优化设计」节，2026-12-08 用户裁决沉淀至此，**未经评审不实施**；
> W11 是 REQ-194 S7 判据正件，实施时按评审结论晋升并删除本声明。

- **请求侧熔断（W11）**：网关按槽位对连续失败（连接失败/5xx）计数，**3 次开熔断（60s 内快挂
  返回稳定 reason）**，窗口过放 1 次 half-open 试探（成功闭合、失败重开）；**open 事件供监督器
  消费为 down 观测源**（加速防抖，不替代主动探测）。参照 DeepTutor 熔断形态改造。busy/客户端
  取消/资源拒收**不计**服务损坏，不触发重启风暴；服务级连接/5xx 才按熔断分类。验收（S7）＝
  `test_llm_gateway` 熔断单测（假客户端）+ 真机杀容器在飞观察。
- **调用账可观测字段族（W17④ 候选 `meta.runtime_metrics`）**：trace、实际模型/量化/backend/
  加载参数、每次 attempt 的 usage、queue/load/prefill/decode 耗时、TTFT、finish_reason 与 GPU
  峰值；服务端测量与调用方 meta 分开，调用方不得覆盖实测值；上游不提供的字段写 null 并注明
  来源，不以字符数估算冒充；completion_tokens 是否含 reasoning 按 backend 口径标明。
  现有 meta 扩展槽先承载，不加表或 DDL。
- **超时总 deadline 形态（W16/W17 结论）**：600s 是预算上限而非目标延迟；冻结「从受理起」的
  总 deadline，排队/加载/生成/重试消耗同一剩余预算；取消传播需 backend 支持并实测，HTTP 断开
  后确认 runtime 已不在生成才释放占用；全链由业务编排决定一次有区别的纠错重试，网关饥饿重试
  计入同一 trace/预算；重复同 prompt/同响应 hash 只留失败证据不盲重试。

## 脚本布局

### 根仓库 `scripts/`

根仓库脚本目录布局与生命周期脚本范式（含 `text-model/`、`image-model/` 编排）由
[project-configuration.md](project-configuration.md)「脚本目录管理」节统一管理，
本设计不再重复登记。本地模型与网关相关的脚本事实：

- `qed_engine_service.py` 的 `--mode api|local` 写入运行状态，重启可换模式；模型管理器经
  生命周期脚本执行本地模型启停，脚本调用失败返回明确原因。
- 前端脚本不需要 .env（8903 纯静态文件服务，构建期配置在 `web-ui/.env.production`）。

### QED-Tracker 侧适配（请求方：QED-Tracker 仓库）

- 自身 `.env`：`QED_API_SELECT`、`API_KEY`、`QED_LLM_GATEWAY_URL`、`QED_MODEL`、`QED_DB_*`、`QED_TRACKER_PORT` 等。
- QED-Tracker **自身仓库**的 `QED-Tracker/scripts/qed_tracker_service.py` 的 `--mode local|qed-engine`：start/restart 可传，持久化（logs/ 状态文件），默认读自身 `.env` 的 `QED_API_SELECT`；重启可更改模式。（该脚本在子仓库内，不属根仓库 `scripts/`，根侧不持有副本。）
- `src/qed_tracker/llm_client.py` 兼容层：`direct`（用自身 `API_KEY` 直连供应商文字模型）/ `gateway`（HTTP 调 8900 `/llm/text`）。
- `config.py` 读自身 `.env`（直读根 `.env` 的 `QED_*` 逻辑保留为兜底）；direct 模式调用记录写 `qed_llm_calls` 表（`service=qed_tracker`），gateway 模式由 8900 统一记账。

### Axiom-Flow 侧适配（请求方：Axiom-Flow 仓库）

- 自身 `.env`：`API_KEY`、`QED_ENGINE_GATEWAY_URL`、`QED_DB_*` 及 `AXIOM_OCR_ENGINE` 等私有变量；`AXIOM_API_KEY`、`QED_API_SELECT`、`QED_LLM_GATEWAY_URL` 已删除且无别名回退。
- `src/axiom_flow/engines/kp_gateway.py::KpGatewayEngine`：梳理文字固定 HTTP 调 8900 `/llm/text`，生产账由网关统一写，适配器声明 `accounts_externally=True`。
- 解析图像由 `engines/` 适配器直连模型服务，不经 `/llm/vision`；该端点只服务控制台测试与通用视觉用途。
- **MinerU 编排不归 Axiom-Flow**（`compose.yaml`、`infra-*.ps1`、`docker/Dockerfile` 由 QED-Engine 根仓库承载）。
- `db/llm_ledger.py` 只保留给显式隔离测试与历史兼容验证，不是生产记账授权；图像直连也不恢复 AF 自写生产账。

## 后端能力（8900，根仓库实现）

### 模块布局（主流程内独立文件夹）

```
backend/qed_engine/services/llm/
├── __init__.py
├── gateway.py          # 网关路由：/llm/text、/llm/vision、/llm/embedding
├── registry.py         # 身份目录 + 槽位解析（唯一事实源，见上节）
├── runtimes/           # runtime 同化适配器（lmstudio/llamacpp/docker，见 local-model-management.md）
├── model_manager.py    # 槽位生命周期编排 + 单活互斥（QED_RESOURCE_GUARD）
├── local_adapt.py      # 本地模型适配层（M3：能力表/JSON 容错/清洗，见下节）
├── call_log.py         # qed_llm_calls 写入与查询
└── clients.py          # api 引用地址解析（原厂商注册表 PROVIDERS）+ qwen(OpenAI 兼容) / mineru / embeddings HTTP 客户端
```

### 端点契约（挂 `api/control.py`，前缀 /api/v1）

| 端点 | 语义 |
| --- | --- |
| `POST /llm/text` | 文字模型调用：`{prompt, system?, prompt_template?, max_tokens?}` → 按**槽位来源**路由（api：注册表解析身份 api 引用，按 `QED_API_PROVIDER` 选厂商；local：槽位渠道所选 runtime）；记录调用；`{reply, call_id}`。`max_tokens` 非 None 时透传上游写入请求体，不静默丢弃。**`response_format` 不对外暴露**（用户裁决 2026-09-29，v1 端点面不加此参数）：JSON 模式仅为网关内部 `call_text` 参数，供 M-2 编译管线与 M2 出题管线调用，按「本地模型适配层」节注入 |
| `POST /llm/vision` | 图像模型调用：`{image_url 或 base64, prompt?, prompt_template?, max_tokens?}` → 按**槽位来源**路由（api：注册表解析身份 api 引用，qwen-vl / glm-vl；local：MinerU PDF 解析，deepseek 无视觉）；记录调用；`{reply, call_id}`。`max_tokens` 语义同 text |
| `POST /llm/embedding` | 向量调用：`{input: [str], }` → 按模式路由（api：text-embedding-v4；local：槽位无本地候选报明确错误）；记录调用（response 记维度摘要，不存向量本体）；`{embeddings, model, call_id}` |
| `POST /llm/test/text` | 文字模型测试（控制台测试按钮）：小 prompt 真实调用，成功/失败 + 原因。**请求层限长** `LLM_TEST_MAX_TOKENS=512`（api/local 两渠道一致）：思考模型连通性验证必须让 reasoning 段跑完才出正文，上限不决定耗时（生成完即 stop），512 覆盖实测 reasoning 170~260+ token 并留余量 |
| `POST /llm/test/vision` | 图像模型测试：健康探测 + 最小识别调用，成功/失败 + 原因 |
| `POST /llm/test/embedding` | 向量模型测试：最小 embedding 调用，成功/失败 + 原因 |
| `GET /llm/calls` | 调用记录检索：`service / mode / model / status / start / end / task / step / prompt_template / review_status / page / size`，分页返回 |
| `PATCH /llm/calls/{id}/review` | 审核标注：`{review_status, review_note?}` → `{ok, call_id}`；不存在 404 |
| `POST /database/test` | MySQL 即时连接探测（控制台测试按钮，替代启动快照只读） |
| `GET /monitor/gpu` | 扩展：原 nvidia-smi 字段 + 系统内存（psutil，兜底 wmic） |
| `GET /monitor/{slot}` | 槽位化探测：text 按槽位渠道探对应端点、vision 探 MinerU `/health`、embedding 无本地 runtime（报明确状态）；旧名 `/monitor/qwen`、`/monitor/mineru` 为别名（deprecated，过渡期保留） |

**上游调用超时**：网关向所有文字/视觉上游客户端透传 `Settings.qed_llm_timeout`
（env `QED_LLM_TIMEOUT`，默认 **600 秒**；章级生成实测贴 300s，2026-11-05 放宽）；`clients.DEFAULT_TIMEOUT`
仅为直连 client 函数时的兜底默认。**全链同档（2026-11-05 用户令）**：同步生成腿的外层等待与它同值——
AF `AXIOM_KP_TIMEOUT`、8900 `_KP_SYNC_TIMEOUT`、前端三枚常量均 600s，原 660s 的「600＋60 余量」两段式撤销。

- 网关内部按**槽位来源**路由（运行态 `manifest.source` > 全局 `QED_API_SELECT` 默认）；密钥只在
  请求头，绝不下发、不入响应体。
- local 渠道调用前经 `model_manager.ensure_local_ready(slot)` 单活仲裁（先停其他在跑本地槽位再
  拉起当前身份，见 [local-model-management.md](local-model-management.md)）；文字经 OpenAI 兼容接口
  （模型名发现式取已加载模型），vision 走 MinerU PDF 解析（需 `pdf_bytes`）；向量槽位无本地候选，
  local 渠道报明确错误（仅 api）。
- 模型管理器经生命周期脚本（`scripts/text-model/`、`scripts/image-model/`）执行启停；脚本调用
  失败返回明确原因。
- 服务注册表（`/services`）四单元不变；本地模型属依赖组件，经 `/monitor/*` + 测试端点呈现，
  不占启停单元。

### 调用记录表 `qed_llm_calls`（qed 库，8900 统一生产记账）

以下字段清单只供网关消费；列级设计正本统一见
[database-design.md](../architecture/database-design.md) 第五章。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK AUTO_INCREMENT | — |
| `service` | VARCHAR(32) | 调用方：`qed_engine` / `qed_tracker` / `axiom_flow` |
| `mode` | VARCHAR(16) | `api` / `local` |
| `provider` | VARCHAR(32) | `qwen` / `deepseek` / `glm` / `lmstudio` / `llamacpp` / `mineru` / `gateway`（api 模式按 `QED_API_PROVIDER` 记录实际厂商；local 模式按实际 runtime 记录） |
| `model` | VARCHAR(64) | 实际模型名 |
| `endpoint` | VARCHAR(16) | `text` / `vision` / `embedding` |
| `prompt_template` | VARCHAR(255) | 模板名/标识，可空 |
| `prompt` | MEDIUMTEXT | 实际提问 |
| `response` | MEDIUMTEXT | 实际回答 |
| `duration_ms` | INT | 耗时 |
| `status` | VARCHAR(16) | `success` / `error` |
| `error` | VARCHAR(500) | 失败原因，可空 |
| `created_at` | DATETIME | 调用时间 |
| `task` | VARCHAR(64) | 任务标识（如 paper-plan、book-eval），可空 |
| `step` | VARCHAR(32) | 步骤标识（如 plan、assess、propose），可空 |
| `review_status` | VARCHAR(16) | 审核状态：`unreviewed` / `passed` / `rejected` |
| `review_note` | VARCHAR(1000) | 审核备注，可空 |
| `meta` | JSON | 扩展槽：未定档字段先入本列（只读不筛，不进 WHERE/索引）；定档后升实体列并清空对应键（REQ-118） |

- 二级索引三枚（REQ-118 定档，`ensure_indexes()` 幂等补齐）：`idx_llm_created(created_at)`／
  `idx_llm_service_created(service, created_at)`／`idx_llm_task_step(task, step)`。
- 表结构由根仓库 `services/llm/call_log.py` **幂等建表 + 追加式补列/补索引/补注释**落地（根不引入
  Alembic）；Tracker 的 `qed_llm_calls` 兼容兜底建表不是设计正本，其形状漂移由数据库总设计 §7.8 登记。
- **本表有外部写方（8901 local 直写），绝不 DROP 重建**——是 [database-design.md](../architecture/database-design.md)
  「1.0 前 schema 重建档位」自由重建档的明确例外；schema 变更只做加列/加索引/改注释。
- 写入方约定：生产调用账由 8900 网关统一写；8901 local 直连时可由其客户端自写；AF 生产编排
  关闭本地记账，本地写器只保留给显式隔离测试与历史兼容验证（`service` 标识调用方）。
- **prompt/response 调优用途**：记录完整提问与回答（响应体过大的可截断，策略实现时定），
  支撑后续 prompt 模板与工具调用调优。

## 本地模型适配层（`services/llm/local_adapt.py` + `registry._resolve_local`，ARCH-027-M3 A-1/A-3/A-4/A-5/A-6）

本地后端（LM Studio / llama.cpp / Ollama 级）对工具调用、结构化输出与长推理的支持
不一，网关在 local 渠道上按下述约定降级；**全局开关** `QED_LLM_LOCAL_ADAPT`（默认 true）
置 false 时能力表、注入、重试与拉黑全部旁路，行为回退本节之前的现状。作用面＝**网关内部
`call_text` 参数**，HTTP 端点 `/llm/text` 不暴露 `response_format`（用户裁决 2026-09-29）；
文本工具协议（A-2）连同其依赖项整块后置（同批裁决），首批只覆盖结构化 JSON 调用口径。

- **A-1 能力表**（`capabilities_for(channel, provider)`）：
  - local 渠道一律 `supports_tools=False`（禁原生 tool calling；文本工具协议归 A-2，已后置）；
    `supports_json_mode` 取 **三态**：local 为 `None`（未知，乐观尝试一次、被拒即拉黑），
    api 按端点表给 `True/False`（当前 dashscope 兼容模式工具与 JSON 模式均支持）。
    本批为硬编码表 + 运行时拉黑；探测兜底（启动时探 工具/JSON 能力）随 A-2 后置。
  - local 身份的 scratchpad 标签集 = `("think",)`（A-4 清洗与 A-5 饥饿判定共用）。
- **A-3 response_format 契约**（`gateway.call_text(..., response_format="json")`，仅内部调用面）：
  - local 渠道：`json_mode_allowed()` 通过（能力表非「确认不支持」且未被拉黑）时向请求体
    注入 `{"type": "json_object"}`；上游抛 `JsonModeUnsupported` 则**剥参数单次重试**并
    `blacklist(provider, model)`（进程态，重启清零），此后该身份不再注入。
  - api 渠道：**报错**「api 渠道暂不经网关注入 response_format」（首批口径：不静默丢弃，
    云端 JSON 模式行为不在本批范围）；开关关闭态同样不注入、不重试、不拉黑。
  - 开关关闭时 `clients.qwen_chat` 仍接收 `response_format` 参数但网关恒传 None（与现行为等价）。
- **A-3 JSON 容错三件套 + 一次 repair**（`parse_json_reply(text, repair=None)`，供 M-2 编译器 /
  M2 出题管线消费，纯函数不改网关返回形态）：先 A-4 清洗，再依次尝试
  **① 直接解析**→**② 围栏抽取**（```json 围栏内容）→**③ 最外层切片**（引号感知的
  括号匹配，容忍尾逗号与裸控制字符的宽松解析）；全部失败时若有 `repair` 回调则做
  **一次**修复重解（回调由调用方注入，A-5 轮接模型修复调用）；仍失败抛
  `JsonParseError`（`raw` 保留原文供记录与二次修复）。未闭合标签会吃掉尾部正文，
  此时回退原文交给②③ 处理。
- **A-4 thinking/scratchpad 清洗**（`scrub_thinking`）：割除成对标签段、未闭合标签到文末、
  残缺开头/闭合标签残留；`is_reasoning_starved(reply, reasoning)` 判预算饥饿——正文非空但
  清洗后为空，**或正文为空而思考段落在 `reasoning_content` 独立字段**（两种形状同口径）。
- **A-5 截断响应判定与饥饿降档重试**（`classify_reply(content, finish_reason, reasoning)` →
  不可用原因标签，空串＝可作结构化输入）：`clients` 的文字调用返回 `ChatReply`（str 本体＝
  正文，另携带 `finish_reason` 与 `reasoning_content`），网关在记 success 之前先过判定——
  **`finish_reason=length` 的响应（正文空或截半）与空正文一律 `success=false`、记 `status=error`，
  错误文案携带截断判据**；该判定不受 `QED_LLM_LOCAL_ADAPT` 旁路（正确性修复，api 渠道同样适用）。
  判定为**正文饥饿**且开关开启时，local 渠道按 `reasoning_effort="none"` **降档重试一次**，
  仍不可用即报错；截断正文（非空）不追发调用，避免二次长耗时空耗。降档取 `none` 而非 `low`：
  真机 A/B（2026-10-07，`qwen/qwen3.5-9b`）证 `low` 档思考段不缩（reasoning 3431 字，仍
  `finish_reason=length` 空正文），`none` 才直出正文（`finish_reason=stop`）。`reasoning` /
  `finish_reason` 只在网关内部返回面携带，`/llm/text` 对外响应字段不扩（与 `response_format`
  同族的最小面口径）。

- **A-6 文字槽位继承兜底**（`registry._resolve_local`）：文字槽位在生效 runtime 取不到任何本地
  身份引用时**不判解析失败**——`Resolved.model` 留空、`provider` 记该 runtime、`notes` 带继承
  标注，网关沿上文「模型名发现式取已加载模型」通路继承**单活 runtime 当前已加载的模型**
  （registry 纯解析不发网络请求，探测归 `clients.qwen_chat` 的空 model 分支）。覆盖面只限文字
  槽位：图像槽位＝MinerU 一脚本一模型的固定部署，没有「已加载模型」可继承，绑定缺失仍写
  `error`；向量槽位无本地候选不变。`QED_LLM_LOCAL_ADAPT=false` 时本兜底旁路，回到「无本地绑定
  即解析失败」口径（网关抛「文字槽位解析失败」并记 `status=error`）。继承态调用记录的 `model`
  为空串＝未指名身份，控制台槽位卡按「未就绪」展示（绑定探针无对象），成功调用仍走本地渠道
  并正常记账。

隔离与回归：适配层首批规则层纯单测（`tests/test_llm_local_adapt.py`，假 client / 无网络）；
拉黑清单为进程态，`clear_blacklist()` 供测试与运维复位。A-6 兜底的解析面归
`tests/test_llm_registry.py`、继承交接与开关关闭回退归 `tests/test_llm_gateway.py`（同假 client，
不触网不触真实模型）。

## 前端控制台（8903，根仓库实现）

布局（自上而下，UI 细节归 [admin-console.md](frontend/admin-console.md)）：

1. **服务管理（四服务卡）**：8900 仅重启。
2. **基础设施（MySQL）**：测试按钮 → `POST /database/test` 即时连接探测，反馈成功/失败+原因。
3. **资源监控（GPU 总览 + 两槽位卡）**：GPU 条 `/monitor/gpu` → 显卡型号 / 显存使用（used/total）/
   利用率 / 模型进程占用（进程名+显存）/ 系统内存使用；不可用降级显示原因。
   文字/图像两卡（`GET /models/{slot}` 取状态；向量槽位不出卡，见 [admin-console.md](frontend/admin-console.md) §3.3）五字段：**来源**（本地部署 / API 调用，下拉）→ **模型**（按来源 ×
     渠道过滤的身份下拉，带一句话备注）→ **渠道**（本地时按槽位渲染：文字 默认 / llama.cpp /
     LM Studio / strata(待上线)，图像 默认 / Docker；API 时显示「直连」）→ **可用**（探针判定 +
     右侧「验证」按钮走 `POST /llm/test/{slot}` 真实调用）→ **备注**（当前模型一句话介绍）。
   - 选择（来源/渠道/模型）经 `POST /models/{slot}/select` 写运行态 manifest；local 卡另有启停
     按钮（`POST /models/{slot}/{start|stop|restart}`，单活仲裁）；向量卡无本地候选（来源固定 api）。
4. **模型调用记录检索页**（`#/admin/llm-calls`）：读 `GET /llm/calls` 检索展示与审核标注；
   页面 UI 设计见 [admin-console.md](frontend/admin-console.md)「模型调用记录页」节。

**前端能力边界（2026-10-17 用户裁决 C18，REQ-117 W9）**：前端的**生成类请求一律经业务域端点**
由服务端编排——如学习面注解「点生成」走 `POST /learn/annotations/generate`，该端点在 8900 内调
`services/llm/gateway.call_text(service="learn_annotation")`（与 M-2 编译、M2 出题同一条网关通道，
调用账同样落 `qed_llm_calls`）。`POST /llm/text|vision|embedding` 与 `POST /llm/test/*` 属控制中心
的诊断面，不开放给业务界面直调；前端不拼装 prompt、不持有模型身份与密钥。
