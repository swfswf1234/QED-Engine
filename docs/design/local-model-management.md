# 本地模型管理设计（local-model-management）

设计状态：Accepted
实现状态：In Progress
最后更新：2026-11-29
确认状态：已确认
关联代码：`backend/qed_engine/services/llm/model_manager.py`、`backend/qed_engine/services/llm/supervisor.py`、`backend/qed_engine/services/llm/runtimes/base.py`、`backend/qed_engine/services/llm/runtimes/lmstudio.py`、`backend/qed_engine/services/llm/runtimes/llamacpp.py`、`backend/qed_engine/services/llm/runtimes/docker.py`、`scripts/text-model/qed_qwen_service.py`、`scripts/image-model/qed_mineru_service.py`、`model/`（根模型文件目录）、`web-ui/src/stores/runtime.ts`（operateModel/selectModel/fetchSlots）、`web-ui/src/api/llm.ts`（operateModel/selectModel/getSlotStatus。注册表 `services/llm/registry.py` 主登记见 [llm-gateway.md](llm-gateway.md)、runtimes/ 四件适配器见本设计「槽位与 runtime」节与「关键组件文件」表；控制域路由注册与模型探针见 [api-contracts](../architecture/api-contracts.md)，不重复登记）
关联测试：`tests/test_llm_model_manager.py`、`tests/test_llm_supervisor.py`、`tests/test_llm_endpoints.py`、`web-ui/src/pages/Console.test.tsx`
关联 ADR：[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)、[ADR 0005](../history/adr/v0.1/0005-control-center-service-hosting.md)、[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)
关联设计：[llm-gateway.md](llm-gateway.md)（网关/调用记录/全局模式/身份目录——分工见下）、[admin-console.md](frontend/admin-console.md)（控制台三区）、[dataset-conventions.md](dataset-conventions.md)（数据目录约定）
关联计划：[PLAN-046](../history/plans/2026-09/2026-09-16-llm-registry-unification.md)（定档来源）、[2026-09-06-console-refactor](../history/plans/2026-09/2026-09-06-console-refactor.md)（晋升来源）

## 背景与定位

本地模型（文字：Qwen / LM Studio / llama.cpp；图像：MinerU）的生命周期管理提供**可操作**入口：
启动/停止/重启 + 测试 + 显存摘要 + 来源/渠道/模型选择。本设计定义操作入口、模型文件目录与
容器编排；**模型调用网关、api/local 路由、调用记录、身份目录不在本文件**（归 llm-gateway.md）。

分工边界：

- **网关/路由/调用记录/来源渠道解析/身份目录**：`llm-gateway.md`（/llm/text /llm/vision /llm/embedding）。
- **runtime 同化/生命周期操作/模型文件/编排**：本文件（/models/{slot}、model/ 目录、runtimes/）。
- **UI 展示（三区 · 槽位卡五字段）**：`admin-console.md`。
- **维护职责（本模块定位，2026-09-23 裁决）**：本设计所辖 `model_manager + runtimes/ + supervisor` 合为本项目**唯一**的本地模型服务维护模块，负责启停/重启、单活仲裁、健康监督、受控恢复（ARCH-028 W3）、显存水位门（W5）与批次控量口径——**只管模型服务本身，不含 prompt**：prompt 组装与调用内容归 [llm-gateway.md](llm-gateway.md) 及各调用方。

核心原则：无论经 LM Studio、llama.cpp 还是 docker 部署，都同化为统一的
「本地模型」进行启停与服务，后续 AGENT、MCP 等以同样方式配置；资源互斥保证本地同时只有一个
模型在跑（最关键约束）。

## 槽位与 runtime（来源/渠道槽位级）

| 槽位（slot） | 类别 | api 身份 | 本地渠道选项（默认 → 可选） | 探针 | 测试端点 |
| --- | --- | --- | --- | --- | --- |
| `text` | 文字 | qwen-plus | 默认（=全局 `QED_LOCAL_RUNTIME`）；**LM Studio 登记可用**；llama.cpp / Docker 待上线（llama.cpp 按 2026-11-29 用户裁决暂不启用，注册表已有引用但控制台维持置灰，见 [llm-gateway.md](llm-gateway.md)「渠道选项」） | `GET /monitor/text`（旧 `/monitor/qwen` 别名） | `POST /llm/test/text` |
| `vision` | 图像 | qwen-vl-plus | 默认（=docker）；**Docker（MinerU）登记可用**；LM Studio / llama.cpp 待上线 | `GET /monitor/vision`（旧 `/monitor/mineru` 别名） | `POST /llm/test/vision` |
| `embedding` | 向量 | text-embedding-v4 | 无本地候选（全待上线；**来源固定 api，全局 local 不影响**） | — | `POST /llm/test/embedding` |

- **来源（source）**：`api` | `local`，槽位级运行态（`manifest.source`）> 全局 `QED_API_SELECT` 默认。
- **渠道（runtime）**：仅 `local` 来源有意义，槽位级运行态（`manifest.runtime`）> 槽位默认
  runtime（`text` = `QED_LOCAL_RUNTIME`，`vision` = `docker`）。`api` 来源渠道显示「直连」。
- **渠道选项**（控制台下拉，从注册表派生）：该 runtime 在槽位下有身份引用 = 登记可用，否则
  待上线（置灰不可选）。新增部署形态 = 注册表加身份本地引用，渠道选项自动出现。
  **现行例外（2026-11-29 用户裁决）**：llamacpp 虽已被注册表两个 text 身份引用（物性登记），仍按待上线置灰、
  不作为可用渠道呈现；放开须由用户再次裁决并同步 [llm-gateway.md](llm-gateway.md)「渠道选项」。

- **runtime 同化接口**（`services/llm/runtimes/`）：三种部署形态各实现同一接口，`model_manager`
  只面向接口，不感知部署细节：

```python
class LocalRuntime(Protocol):
    def probe(self, settings, model: str = "") -> bool                 # 就绪 =「模型可用」而非仅进程存活
    def start(self, settings, model: str = "", ...) -> RuntimeResult   # 幂等；ok=False 时 detail 为明确中文原因
    def stop(self, settings, model: str = "", ...) -> RuntimeResult    # 释放显存/进程
```

- **lmstudio（半托管）**：probe = `GET /api/v0/models`（REST v0）且 `state == "loaded"` 的模型
  含当前身份（`/v1/models` 列**全量已下载**模型，不能当已加载判定）；start = server 未起时
  尝试 `lms server start`（PATH 探测，失败报明确原因；5001 被 llama-server 占位时先脚本 stop
  清位）→ 先 `lms unload` 其他已加载模型（单活 + 显存释放）→ `lms load <模型key>` 按身份参数表
  带旗标并恒附 `-y` 非交互（幂等，见「本地模型启动参数契约」）；stop = `lms unload`（全量释放用
  `lms unload --all`），server 进程本身由 LM Studio 自管，不杀。REST API v0 **无 load/unload
  端点**，生命周期一律走 `lms` CLI；LM Studio 开启 API token 认证时探活请求经
  `QED_LMSTUDIO_TOKEN` 带 Bearer（密钥只存 .env）。
- **llamacpp**：`scripts/text-model/qed_qwen_service.py`（llama-server 进程），二进制解析
  PATH 优先 → `~/.lmstudio/extensions/backends/` 自带后端（CUDA 变体优先、版本数值最大）；
  模型引用直指 `~/.lmstudio/models/**.gguf`（身份表相对引用，零额外安装）；加载参数由 8900 经
  CLI 旗标注入（`--gguf/--ctx/--ngl/--fa/--parallel`，manifest `serve` 仅作脚本直跑兼容回退）；
  启动前常驻 LM Studio server 占用共用端口时自动 `lms unload --all` + `lms server stop` 让位。
  脚本保留 CLI 入口（start/stop/restart/status）。
- **docker**：现 `scripts/image-model/qed_mineru_service.py`（infra-*.ps1 + compose）平移，
  脚本保留 CLI 入口。未来 llama.cpp 打包 docker 服务复用本 runtime（新增一份 compose）。

> **OCR 引擎槽位（[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)）**：
> vision 槽位本地候选按引擎扩展——当前引擎为 `mineru`，PaddleOCR-VL 等接入时新增引擎身份条目
> （模型槽位 `model/<引擎>/`）；控制台依赖组件卡展示当前生效 OCR 引擎。**模型生命周期归 8900，
> 解析调用不归**——Axiom-Flow 解析管线经引擎适配器直连模型服务，8900 只负责启停、探针与资源互斥
> （换引擎不改 8900 调用链）。

## 本地模型启动参数契约（加载层）

本地模型参数分三层，各层事实源唯一、互不越界：

| 层 | 内容 | 事实源 | 变更方式 |
| --- | --- | --- | --- |
| 进程层 | 端口、URL、token 等宿主连接参数 | `.env`（Settings） | 改 .env + 重启 8900 |
| **加载层** | 模型加载参数（上下文长度、GPU 卸载、并行、TTL、flash-attn） | registry `IDENTITIES` 身份表 `Identity.params: dict[runtime, dict]`（键为 runtime 原生语义） | 改身份表 + 重启 8900（无热重载；**不做 UI 编辑与热更新**） |
| 请求层 | temperature / max_tokens 等采样参数 | 调用方逐请求透传（归 [llm-gateway.md](llm-gateway.md)） | 不归本契约 |

- **生效链**：`registry.binding_params(settings, slot)`（生效绑定 = 渠道解析 × 身份 params）
  → `ensure_local_ready` 注入 `runtime.start(params=…)`；**监督器受控恢复经 `operate_model`
  同链路重启**，恢复不丢参数。未声明 params 的 runtime 键（如 docker）恒 `{}`，行为不变。
- **lmstudio 参数键**（`lms load` 旗标映射）：`context`→`-c`、`gpu`→`--gpu`（缺省 `max`）、
  `parallel`→`--parallel`、`ttl`→`--ttl`；load 命令恒附 `-y`（脚本化非交互：本机存在前缀歧义
  key，无 TTY 时交互提示会挂死后台线程；歧义时 LM Studio 取第一匹配，**保持本地模型 key 唯一
  是消歧唯一手段**）。
- **llamacpp 参数键**（8900 → 脚本旗标 → llama-server 原生参数）：`ctx`→`--ctx`→`--ctx-size`、
  `ngl`→`--ngl`→`--n-gpu-layers`、`fa`→`--fa`→`--flash-attn on`（**必须取值式**，裸旗标吞后续
  参数）、`parallel`→`--parallel`→`--parallel`；GGUF 同级 `mmproj-*.gguf` 存在时自动挂
  `--mmproj`。
- **当前参数档案**（4080 16GB 显存约束，`lms load --estimate-only` 实测预估）：

| 身份 | lmstudio | llamacpp |
| --- | --- | --- |
| qwen3.8-27b | `context: 8192, gpu: max`（16384 档预估 16.10 GiB 超卡，回落 8192） | `ctx: 8192, ngl: -1, fa: true`（同显存约束） |
| qwen3.5-9b | `context: 40960, gpu: max`（40960 档实占 12879 MiB / 16376 MiB，逐档实测 16384→12095 / 24576→12351 / 32768→12615 MiB；思考链与长文上下文需 40960 档） | `ctx: 40960, ngl: -1, fa: true`（同档，llamacpp 渠道未真机复测） |

- **真机读回判据**（参数是否生效以此为准，不信任请求侧）：lmstudio =
  `GET /api/v0/models` 目标模型 `loaded_context_length`；llamacpp = `GET /slots` 的 `n_ctx`
  （本机 llama-server 0.4.1-dev `/props` 无 ctx 字段）与进程命令行。
- **端口互斥**（text 槽两渠道共用 `QED_MODEL_URL` 端口）：占用判别 = REST v0 `/api/v0/models`
  有应答为 LM Studio、仅 `/v1/models` 有应答为 llama-server；llamacpp 启动前让位序列
  `lms unload --all` → `lms server stop` → 轮询端口释放（单独 `server stop` 不终止 LM Studio
  自带 worker，显存不释放）；lmstudio 启动前反向以脚本 stop 清 llama-server 占位。

## 统一操作入口：operate_model(slot, op)

```python
# 槽位 → runtime 适配器（槽位级，不硬编码部署单元）
SLOT_RUNTIMES = {"text": <槽位渠道解析：manifest.runtime > QED_LOCAL_RUNTIME>, "vision": docker_runtime, "embedding": None}

def operate_model(slot: str, op: str) -> dict:
    # start/restart：ensure_local_ready(slot)（单活互斥已含，QED_RESOURCE_GUARD）
    # stop：直调 runtime.stop（LM Studio=卸载模型；llamacpp=停进程；docker=compose down）
    # 未知 slot / op：抛 ValueError（端点层映射 404）
```

规则：

- **start/restart 复用 ensure_local_ready**：单活互斥语义（见下）由其生效，不重复实现。
- **stop 直调 runtime**：不经过就绪检查。
- **select**：独立端点 `POST /models/{slot}/select`（不走 operate_model）经
  `registry.set_manifest_active(slot, identity)` 写 `model/<slot>/manifest.json` 的 `active`
  字段（运行态事实源）。校验仅限「槽位支持运行态选择 + 身份属于该槽位」——未知槽位/身份、
  embedding → 404；**api/local 渠道均可写**（运行态在下次 local 调用/启动时生效），不校验本地
  引用归属（api-only 身份也可选，渠道解析按注册表回退规则兜底）。
- 返回值统一：`{ slot, op, ok, ... }`（实际以 model_manager 实现为准，端点层再包一层 409/404 语义）。

## 端点契约：/models/{slot}（8900 聚合）

| 端点 | 语义 | 非 200 分支 |
| --- | --- | --- |
| `POST /models/{slot}/start` | 启动本地模型（槽位来源 = local），**派发即返回** | 槽位来源 api → 409；未知 slot → 404；同槽位操作进行中 → 409 |
| `POST /models/{slot}/stop` | 停止本地模型 | 同上 |
| `POST /models/{slot}/restart` | 重启本地模型 | 同上 |
| `POST /models/{slot}/select` | 写运行态 `manifest`：`{source?, runtime?, model?}`（至少一项；`{model}` 向后兼容） | 未知槽位/身份/runtime、embedding 写运行态 → 404 |
| `GET /models/{slot}` | 槽位状态：来源 / 渠道 / 身份 / 模型 / 可用性 / 备注 / 选项 | 未知 slot → 404 |

- **启停派发即返回**：端点把 `operate_model` 放入后台守护线程后立即返回
  `starting`/`stopping`——local 模型加载可达分钟级，响应不阻塞。槽位级 in-flight 互斥：
  同槽位操作进行中再发 → 409（操作结束自动释放）；后台异常只进日志，成败由前端轮询
  `ready` 收敛判定（窗口 `MODEL_POLL_TIMEOUT_MS` = 300s）。

- **来源判定按槽位生效值**：槽位来源（`manifest.source` > 全局 `QED_API_SELECT`）为 `api`
  时启停端点返回 409（「该槽位为 api 来源，本地模型仅支持测试」）；为 `local` 时允许启停。
  控制台据此渲染启停按钮（来源为 local 才显示）。
- **select 不受来源限制**（运行态选择两来源均可写）：写 `manifest.source` / `manifest.runtime` /
  `manifest.active`；`embedding` 无运行态 manifest → 404。
- **未知 slot**：start/stop/restart 仅 `text`/`vision`；GET 支持 `text`/`vision`/`embedding`。
- **旧名别名**：`qwen` → text、`mineru` → vision（deprecated，过渡期保留，响应注记提示新名）。
- 全部经 8900 聚合（ADR 0007）：前端不直连本地模型端口或脚本宿主。

## 控制台需求（UI 细节归 admin-console.md）

槽位卡五字段，控制台渲染**文字/图像两卡**（向量卡按 ARCH-039 不出版面，其来源固定 API、验证入口保留在 store 动作层）；数据源 `GET /models/{slot}`（`GET /config/models` 保留为路由表）：

1. **来源**：Select「本地部署 / API 调用」，选择即 `POST /models/{slot}/select {source}` 写运行态。
2. **模型**：Select 按「来源 × 渠道」过滤的注册表身份，选项带一句话备注；选择即写 `manifest.active`。
3. **渠道**：来源 = 本地时 Select「默认 / LM Studio / Docker / llama.cpp(待上线置灰)」（登记可用
   可选、待上线置灰）；来源 = API 时显示「直连」。
4. **可用**：探针自动判定（选中后刷新即显示 可用 / 不可用 / 未就绪）；右侧「验证」按钮 →
   `POST /llm/test/{slot}` 真实小调用，反馈成功/失败 + 原因。
5. **备注**：当前身份 `description`（一句话介绍）。

- 启停/重启按钮保留（来源 = local 才渲染，单活仲裁）；向量槽位不出卡（ARCH-039）。
- **受限启动走前端预检 + 确认两段式（ARCH-040，2026-10-03 用户裁决）**：点「启动」时若对方本地槽位
  在跑（`source=local` 且 `ready`），先出确认框说明「需先停止 <对方槽位>」，确认后按 stop→start 两段
  派发、取消则零请求；本模块的仲裁**不改行为**，继续作自动链路与竞态兜底。交互细节见
  [admin-console.md](frontend/admin-console.md) §3.3。

## 模型文件目录与 manifest 约定

根 `model/` 为**模型文件唯一事实库**（git 忽略，仅保留骨架）；**LM Studio 模型不迁移**，留在
`~/.lmstudio/models/` 由注册表本地引用（runtime 标识）。

```text
model/
├── qwen/                  # 文字槽位模型文件（llama.cpp/docker runtime 用）
│   ├── manifest.json      # active = 运行态身份 + serve 参数
│   └── <模型目录>/         # 具体 GGUF（llama-server 加载）
└── mineru/                # 图像槽位模型文件（docker runtime 用）
    ├── manifest.json      # active = 登记性（MinerU 运行时以 compose 挂载为准）
    └── <模型目录>/         # 具体权重（modelscope / hf）
```

**manifest.json 约定**：

```json
{
  "active": "<身份名>",
  "source": "local",
  "runtime": "lmstudio",
  "serve": {
    "port": 5001,
    "ctx": 8192,
    "n_gpu_layers": -1
  }
}
```

- `active`：**运行态事实源**——当前生效的模型身份（注册表身份名；lmstudio 身份无需本地目录；
  空字符串 = 未选择，回退 `.env` 身份变量默认值）。控制台模型下拉经 `/models/{slot}/select`
  写入；生命周期与网关解析（registry）消费。
- `source`：**槽位来源运行态**——`api` | `local`；空 = 未选择，回退全局 `QED_API_SELECT`。
- `runtime`：**槽位本地渠道运行态**——`lmstudio` | `llamacpp` | `docker`；空 = 未选择，
  回退槽位默认 runtime（`text` = `QED_LOCAL_RUNTIME`，`vision` = `docker`）。
- `serve`：服务启动参数（llamacpp runtime 的 llama-server 读取；docker runtime 以 compose 为准）。
- **换模型/来源/渠道只改 manifest（控制台）或身份目录（代码）**：不动 env、不动 gateway/clients 调用链。
- **参数解耦**：env 只存端点与全局默认（`QED_LOCAL_RUNTIME` / `QED_MODEL_URL` /
  `QED_OCR_MODEL_URL`），模型身份变量（`QED_MODEL` 等）值不分 api/local，由注册表解析。
- **MinerU manifest 为登记性**：MinerU 容器实际模型路径由 compose 卷挂载 + 镜像内
  `/root/mineru.json` 决定（见下节），`manifest.active` 不参与容器运行时，不强行统一。

**当前 manifest 骨架**：
- `model/qwen/manifest.json`：`{ "active": "", "serve": { "port": 5001, "ctx": 8192, "n_gpu_layers": -1 } }`
- `model/mineru/manifest.json`：`{ "active": "", "serve": { "port": 5002, "model_source": "local" } }`

**模型文件结构**：
- `.gitignore`：`/model/*` 忽略全部内容（目录骨架经 `.gitkeep` 保留）。
- 下载脚本：`scripts/image-model/download-models.py`（MinerU 权重）。
  - `-s/--source`：modelscope（默认）/ hf
  - `-m/--model`：指定模型名，默认 all（全部）
  - `--target`：输出目录（默认 `model/mineru`）
  - PowerShell 示例：`python scripts/image-model/download-models.py -s modelscope`（QED_env）
- llama.cpp 路径：llama-server 从 `model/qwen/<模型目录>/` 加载（OpenAI 兼容端口 5001）。
- LM Studio 路径：模型在 `~/.lmstudio/models/<发布者>/<模型名>-GGUF/`，注册表按身份记录
  runtime 标识（lms CLI 的模型 key，如 `qwen3.8-27b`、`qwen/qwen3.5-9b`——**不是**磁盘目录的
  `发布者/xxx-GGUF` 路径），不做文件搬运。

## MinerU 容器部署

**模型文件不入镜像，宿主卷挂载**（避免重建反复下载）：

- `scripts/image-model/docker/Dockerfile`：只含运行时依赖，不含模型下载步骤。
- `scripts/image-model/docker/mineru.json`：**COPY 进镜像 `/root/mineru.json`**——MinerU 在
  `MINERU_MODEL_SOURCE=local` 时读该配置的 `models-dir`（`pipeline`/`vlm`），**不读**
  `MINERU_MODELS_DIR` 环境变量；指向挂载点下的 `PDF-Extract-Kit-1.0` / `MinerU2.5-Pro-2605-1.2B`。
- `scripts/image-model/compose.yaml`：卷挂载 `../../model/mineru:/root/mineru_models`，
  宿主端口映射 **5002**。
- 首次准备：`download-models.py` 下载权重到 `model/mineru/`，再 `docker build` + `infra-up.ps1`。
- **健康端点**：`GET http://127.0.0.1:5002/health`（**不是** `/api/v1/health`）。
- Axiom-Flow 直连地址读根 `.env` 的 `QED_OCR_MODEL_URL`
  （见 [llm-gateway.md](llm-gateway.md) 与 [project-configuration.md](project-configuration.md)）。

## 资源互斥与模式（单活仲裁）

- **本地单活（最关键约束）**：`QED_RESOURCE_GUARD=true`（默认开）时，启动任何本地模型前，**目标
  已就绪则直接返回**；否则遍历注册表**其他全部本地候选槽位**，在跑的一律 stop（LM Studio 按
  模型已加载判定，卸载即释放显存；llamacpp/docker 按探针/进程判定），再启动目标——本地同时
  最多一个模型进 GPU（4080 16GB）。
- **判定与执行收敛在 `model_manager.ensure_local_ready(slot)`**，runtime 细节不外泄；启动关键段
  （持锁复核探针 → 单活仲裁 → start）经进程级互斥锁串行化（DEFECT-005，2026-09-26）——双槽位
  并发退避重启下，后启动者的仲裁必见先启动者在跑并停之，最终在跑 ≤1，不再绕过互斥。
- `QED_RESOURCE_GUARD=false` 时跳过自动互斥，模型共存由用户自行负责。
- **仲裁的静默停他槽在控制台已显式化（ARCH-040）**：本地模型卡点「启动」时由前端预检对方槽位并
  请求确认，取消即不派发；本节的自动互斥语义与 `QED_RESOURCE_GUARD` 取值均不变（前端只负责把代价
  说清楚，不接管正确性）。
- 来源/渠道（api/local）语义与调用拓扑见 [llm-gateway.md](llm-gateway.md)：`api` 来源不启动任何
  本地模型；`local` 来源文字走槽位渠道所选 runtime、图像走 MinerU。

## 健康监督与受控恢复（supervisor）

`services/llm/supervisor.py` 随 app 建起守护线程（`QED_MODEL_SUPERVISOR=true` 默认开；测试进程注入
false），每 30s 对 **local 来源槽位**分级探测并执行受控恢复；api 来源槽位**暂停观测**：不探测并清空快照与期望状态（切换不残留旧观测）。监督器只观测、
告警与重启模型服务本身，不触碰 prompt 与业务参数（见「分工边界」维护职责条）。

- **T1 存活**：复用 `monitor.probe_slot`（5s 预算），失败记 down。
- **T2 GPU 可见性**：仅 docker 渠道槽位（当前 vision）——`wsl -e docker exec mineru-api nvidia-smi -L`；
  T1 绿且 T2 确认不可见 → **degraded**（「活着但废了」，即已知约束 7 的 GPU blocked 形态）；
  探测异常按不可见处理（fail-closed）。
- **状态机防抖**：翻转需连续 3 次同向观测，初始观测即时定态；翻转写结构化事件日志
  （`模型监督事件 slot=… frm->to reason=…`），经 `GET /models/{slot}` 的 health_state/health_reason/
  gpu_visible/last_flip 供给仪表盘「本地模型列表」分节。
- **期望状态（desired）**：每槽位记 `running / stopped / 未声明`——观测到 ready 即采纳 running（人工停止优先，不被观测覆盖）；`operate_model` start/restart 上报 running、stop 上报 stopped；api 来源暂停时清空。人工停止是合法终态：在下次显式启动前不参与自动恢复。
- **受控恢复**：槽位处于 down/degraded 期间每 4 个 tick（约 2min）派发一次
  `operate_model(slot, "restart")`（独立线程执行，不阻塞 tick）；连续 ≤3 次仍救不活 → 放弃转纯告警
  （WARNING「模型恢复放弃」），翻回 ready 即重置预算。恢复仅对 desired=running 的槽位派发（期望状态门）；人工停止/未声明不派发，每 Episode 只告警一次（INFO「模型监督告警」）。
- **启动宽限期与恢复闩锁（W7/W8，2026-09-26 实施）**：`operate_model` 派发 start/restart 即置槽位
  宽限窗口（`QED_MODEL_START_GRACE_SECONDS` 默认 180s，≤0 关闭）——窗口内 down/degraded 观测一律
  抑制（不推进防抖、不触发诊断包、冻结恢复 tick＝不消耗预算、不叠发第二发闩锁）；ready 观测走
  正常防抖，**翻回 ready 才解锁**；期满仍未就绪转正常防抖翻 down。窗口内快照以
  `health_state="starting"` 呈现（仪表盘徽章「启动中」）；人工 stop（desired=stopped）与 api
  暂停即时清窗。演练证据：09-23 18:57:27 启动窗口拒连×3 被防抖误定态 down。
- **在飞门（与已知约束 9 运维约定并行）**：解析在飞时跳过重启只告警。判据仅 vision 适用：
  8902 `GET /api/v1/parse-jobs?status=queued,running`（REQ-088；旧码无端点 404/405 回退书目级
  active_job_id 判定）；8902 连接失败＝不可能有解析在跑 → 不在飞放行；其余查询失败保守按在飞
  （宁可不重启，不可杀在飞解析）。
- **掉线诊断包**：翻转至非就绪时对 docker 渠道槽位采集 docker events（近 10min）、mineru-api 日志尾
  （2000 行）、容器内 GPU 可见性与 `docker inspect`（`State.OOMKilled`/`ExitCode`/`RestartCount`，
  W10 补强：「被外部杀」与「vLLM OOM」现场直接定谳），落运行日志（单段截断、内存有界），供掉线根因定谳取证。

## 仪表盘与控制台双口径契约

`GET /models/{slot}` 同时应答两组状态字段，两界面各消费一组，二者偏差属设计、不强行拉平：

| 口径 | 字段 | 语义 | 消费方 |
| --- | --- | --- | --- |
| 实时单发探针 | `ready` / `availability` | 请求时刻单发探测（local＝绑定模型探针；api＝API key 已配置即「可用」） | 控制台槽位卡 |
| 防抖定态 | `health_state` / `health_reason` / `gpu_visible` / `last_flip` | 监督器状态机（30s tick、连续 3 次同向观测才翻转；含降级态与 W7 `starting` 宽限态） | 仪表盘「本地模型列表」分节 |

- 允许偏差：状态变更后仪表盘需 3×探测间隔 + 30s 前端轮询（最长约 2 分钟）才收敛；
  GPU blocked 时控制台显示「可用」而仪表盘显示「未加载」（degraded 并入未加载徽章，
  原因在 tooltip），属设计目标差异（仪表盘更敏感）。
- 两口径不混用：仪表盘徽章以 health_state 为准（仅监督器关闭时按 ready 推导兼容回退）；
  控制台不消费 health_state。仪表盘块一为合卡「服务详情」，其「本地模型列表」常驻分节
  （文字/图像左右两栏，栏内 槽位名→模型名→徽章，模型名 `slot.model` 非空即显示）
  徽章四态（已加载/未加载/未启动/启动中，degraded 与全 api 并入未加载；「启动中」＝
  health_state=starting 宽限窗口），滞后口径不写入卡面，双口径语义以本节为事实源。
- 未加载态呈现：`health_state=ready` 且 `ready=false`（服务存活但模型未加载）时，仪表盘徽章
  呈中性灰色「未加载」，`health_reason` 只进 tooltip；服务与模型双就绪才显示绿色「已加载」。
  该派生仅在前端显示层，监督器状态机与 health_state 字段语义不变。
- 前端保鲜说明：仪表盘 30s 轮询取数（隐藏页跳过）；控制台槽位卡为进页、操作后与手动刷新时
  取数、不轮询——两页并排久开后各自过期是偏差的口径外来源。

## 关键组件文件

| 文件 | 职责 |
| --- | --- |
| `backend/qed_engine/services/llm/registry.py` | 身份目录 + 槽位解析（主登记见 llm-gateway.md） |
| `backend/qed_engine/services/llm/runtimes/` | runtime 同化适配器：lmstudio（半托管）/ llamacpp / docker |
| `backend/qed_engine/services/llm/model_manager.py` | operate_model(slot, op) + ensure_local_ready（单活互斥） |
| `backend/qed_engine/services/llm/supervisor.py` | 健康监督与受控恢复：T1/T2 分级探测 + 防抖状态机 + 翻转事件（/models/{slot} health_* 字段供给）+ 在飞门/退避重启/掉线诊断包 |
| `backend/qed_engine/api/control.py` | /models/{slot}/{start\|stop\|restart\|select}、GET /models/{slot} 端点（409/404 语义） |
| `scripts/text-model/qed_qwen_service.py` | llamacpp runtime 生命周期脚本（start/stop/restart/status + 健康探测） |
| `scripts/image-model/qed_mineru_service.py` | docker runtime（MinerU）生命周期脚本（infra-*.ps1 编排） |
| `scripts/image-model/download-models.py` | MinerU 权重下载（modelscope/hf） |
| `scripts/image-model/docker/Dockerfile`、`compose.yaml` | MinerU 镜像（去模型固化）+ 卷挂载配置 |
| `model/qwen/`、`model/mineru/` | 模型文件目录 + manifest（git 忽略，骨架保留） |
| `web-ui/src/stores/runtime.ts` | operateModel action + 模型选择（收敛轮询） |
| `web-ui/src/api/llm.ts` | operateModel / selectModel API 封装 |

## 已知约束与约定

1. **全部经 8900**（ADR 0007）：模型操作不让前端直连脚本/容器端口。
2. **来源 = api 时只读**：云端来源不渲染启停按钮（仅「验证」）；LM Studio 模型在 api 来源不加载。
   来源 = local 时渲染启停与模型下拉。
3. **模型文件不提交**：`model/` 内容 git 忽略；下载脚本与 README 提交；LM Studio 模型留在
   `~/.lmstudio/` 不迁移、不提交。
4. **权重下载可重复**：download-models.py 幂等（已存在跳过），断点续传不保证（modelscope 下载器行为）。
5. **MinerU 挂载路径稳定**：卷挂载点 `/root/mineru_models` 与镜像内 `/root/mineru.json` 的
   `models-dir` 一致，避免容器内模型路径变化导致行为漂移。
6. **MinerU 健康端点**：`/health`（非 `/api/v1/health`）；探针与脚本统一该路径。
7. **GPU 掉线偶发**：多次启停 / WSL VM 挂起后容器内 GPU 可能不可见（`nvidia-smi` 报
   `GPU access blocked by the operating system`），`docker restart mineru-api` 或重跑
   `infra-up.ps1` 恢复；解析前建议先确认容器内 GPU 可见。
8. **LM Studio 生命周期经 `lms` CLI**：REST API v0 无 load/unload 端点，加载/卸载一律经
   `lms load <key> … -y` / `lms unload`（旗标按身份参数表，见「本地模型启动参数契约」；key 前缀歧义时 `-y` 取第一匹配，保持本地 key 唯一）；探活用 `GET /api/v0/models` 的 `state == "loaded"`
   （`/v1/models` 列全量已下载模型）。端口以本机实际配置为准（`lms server status` 查看，默认
   1234，本机为 5001，经 `QED_MODEL_URL` 配置）；本机开启 API token 认证，经
   `QED_LMSTUDIO_TOKEN` 带 Bearer。`lms` CLI 不在 PATH 时 start 报明确原因（半托管降级为
   探活 + 调用）。
9. **MinerU 单实例与解析在飞约定（REQ-085，2026-09-21 边界审核）**：本机只有一个 MinerU
   容器（5002，生命周期归本设计 docker runtime）。**解析调用唯一链路** = 8902 Axiom-Flow
   引擎适配器直连（ADR 0014）；8900 侧仅两类非解析访问：健康探测（`/monitor/vision`、
   `/llm/test/vision`，只读 `/health`）与控制台「视觉模型调用」的 local 直连。**8900 不做
   「解析在飞」硬互斥**（用户裁决 2026-09-21）：同刻单解析由 Axiom-Flow ARCH-017 占用闸门
   与 MinerU 自身队列保障；运维约定为 8902 有 `queued`/`running` 任务时不重启/换起 vision
   槽位——容器重启会把两仓库的在飞任务一并误判为失败（R1 窗口实证）。
10. **控制台视觉直连仍走 MinerU 旧同步协议**：`clients.mineru_parse` 用
    `/file_parse` + `/get_task_results`（新异步 `/tasks` 协议归 Axiom-Flow，REQ-075 对齐）；
    3.4.4 实测旧路由仍在（405/带参 404，未摘除），若引擎未来移除旧端点，本链路需同步对齐。
11. **回环探针与子进程输出编码（8900 → 本机模型服务）**：`http://127.0.0.1:*` 一律走**显式
    禁代理**通道（`urllib` 用空 `ProxyHandler` 构造的 opener，共享于
    `runtimes/base.NO_PROXY_OPENER`）——Windows 注册表代理会命中回环地址，带代理的探针把
    在线服务读成不可达。`lms` / 脚本子进程捕获输出按 **UTF-8** 解码
    （`base.CHILD_OUTPUT_ENCODING`，`errors="replace"`），不受系统 ANSI 代码页影响——模型 key
    含中文时按 GBK 解码会在读取线程抛 `UnicodeDecodeError`，启停结果永久丢失。
12. **槽位启停过程与失败原因入事件账**：`/models/{slot}/{op}` 派发与监督器恢复都必须把
    `log` 回调传到 `operate_model`，落 `qed_engine` logger（`create_app` 同时设该 logger 级别为
    INFO 并挂 stderr handler，否则子 logger 的 INFO 被 root WARNING 丢弃）；只回 `ok/false` 而
    不落日志时，界面侧唯一可观测的是超时。
