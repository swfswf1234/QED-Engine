# 代码与设计映射表

设计状态：Accepted
关联文档：[文档索引](index.md)、[代码规范](../standards/code-standards.md)、[测试规范](../standards/testing.md)、[API 契约](api-contracts.md)、[数据库设计](database-design.md)

本表是代码与文档关系的唯一事实源。`__init__.py` 豁免；子项目代码不进
入本表，以各自仓库 `docs/architecture/code-map.md` 为准。

## 映射表

### 核心配置

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `backend/qed_engine/config.py` | 统一配置读取 | Current | `docs/design/project-configuration.md` | `tests/test_config.py` | 根 `.env` 唯一事实源（四段式：全局 / API 调用 / 本地模型 / 元数据库），空 key 降级。 |
| `backend/qed_engine/cli.py` | 统一 CLI `qed` | Current | `docs/design/project-configuration.md` | `tests/test_cli.py` | config 子命令、tracker 客户端子命令、服务发现与最小配置尾注。 |

### API 层

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `backend/qed_engine/api/main.py` | 后端 API 入口（三域组装） | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py` | 组装控制域与数据域路由，CORS 8900-8903，state 注入；配置五端点由 control.py 承载。 |
| `backend/qed_engine/api/control.py` | 控制域路由 | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py`、`tests/test_log_viewer.py`、`tests/test_monitor.py`、`tests/test_self_restart.py`、`tests/test_llm_endpoints.py` | /services 端点族、配置五端点、监控诊断、/models 槽位管理与 /llm 网关；模型选择写入 source/runtime/active，槽位来源冲突返回 409。 |
| `backend/qed_engine/api/retrieval.py` | 共享定义检索路由 | Current | `docs/architecture/api-contracts.md` | `tests/test_retrieval.py` | `/api/v1/retrieval/definitions` 独立路由；请求校验与响应模型由检索服务提供，不导入生产 main 即可测试。 |
| `backend/qed_engine/api/schemas.py` | API 请求与响应模型 | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py` | 健康、模型路由、密钥布尔状态、数据库状态与 LLM 可达性；SlotStatus（v3 五字段卡：source/channel/description/availability + 三下拉）、ModelSelectRequest（source/runtime/model）。 |
| `backend/qed_engine/api/tracker.py` | 数据域·QED-Tracker 适配路由 | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py` | catalogs/tasks/三表/论文面契约归 8900，内部经 tracker_client.py 适配 8901；`/books/{id}/import` 浏览器上传接受 pdf/md/txt/djvu 四格式，按原后缀落临时文件再透传 8901。 |
| `backend/qed_engine/api/explore.py` | 数据域·探索会话路由 | Current | `docs/design/downloads-flow.md` | `tests/test_explore_sessions.py` | /explore-sessions 五端点会话契约。 |
| `backend/qed_engine/api/domain_explore.py` | 数据域·领域探索五态门面路由 | Current | `docs/design/downloads-flow.md` | `tests/test_domain_explore.py` | 五端点委托 8901 原生任务链：task_id 登记、courses.json 课程桥接、explore_pending 合成与离线降级。 |
| `backend/qed_engine/api/axiom.py` | 数据域·Axiom-Flow 适配路由 | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py` | 书目、页、manifest、解析任务、解析树、块编辑与知识点梳理均经 axiom_client 适配 8902；/books/{id}/file 由 8900 按数据根相对路径守卫读取。梳理透传保留上游状态码与正文，连接失败映射 503。页级结构意图声明（PUT …/pages/{no}/structure）一比一透传：请求体不套形状模型、状态码与正文原样回，形状正本在 8902。 |
| `backend/qed_engine/api/learn.py` | 学习域路由（8900 自有，非透传） | Current | `docs/architecture/api-contracts.md` | `tests/test_learn.py`、`tests/test_learn_knowledge.py`、`tests/test_learn_practice.py`、`tests/test_learn_practice_plan.py` | 课程注册、知识点树与长文、学习进度、注解生成、掌握门、练习复习与合并梳理端点；业务规则由 services/learn 承载。文件读取只接受数据根内相对路径并做越界检查。 |
| `backend/qed_engine/clients/tracker_client.py` | QED-Tracker 服务客户端 | Current | `docs/design/cross-project-contracts.md` | `tests/test_tracker_client.py` | 8901 HTTP 客户端：资源/任务/三表，transport 可注入。 |
| `backend/qed_engine/clients/axiom_client.py` | Axiom-Flow 服务客户端 | Current | `docs/architecture/api-contracts.md` | `tests/test_api.py` | 8902 HTTP 客户端：books/单本详情(get_book)/ingest_book/pages/manifest/parse-jobs（含列表 list_parse_jobs）/sync/edit（engine/id/progress 对象按 8902 v2 契约；edit_block verdict 可选支持部分修正），transport 可注入；/review 门面内部转 /edit。梳理面走 `kp_relay`（一比一镜像原语：返回 (状态码, 字节, content-type)，4xx/5xx 不抛异常、只在连接失败抛 AxiomError，路径由调用方按 8902 原样拼）；页级结构意图声明走 `put_structure`（kp_relay 同源透传纪律）。 |

### 服务层·控制域

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `backend/qed_engine/services/service_manager.py` | 服务控制能力层 | Current | `docs/design/service-hosting.md` | `tests/test_api.py`、`tests/test_self_restart.py`、`tests/test_log_viewer.py` | 注册表、HTTP 探测、Popen 启动、优雅停止与自身重启；unit_log_path 解析生命周期脚本实际写入的日志路径。 |
| `backend/qed_engine/services/log_viewer.py` | 服务日志查看能力 | Current | `docs/architecture/api-contracts.md` | `tests/test_log_viewer.py` | 白名单 tail/keyword；未知服务 LogError→404；路径经 `service_manager.unit_log_path`（不按命名猜测），文件缺失返回空行。 |
| `backend/qed_engine/services/retrieval.py` | 共享可信术语定义检索 | Current | `docs/architecture/api-contracts.md` | `tests/test_retrieval.py` | 固定五源（中文维基/MathWorld/PlanetMath/nLab/Stanford 专题）按腿分层取证、有界可取消 HTTPS（直连公网校验 + 可选代理两条路径）、结构判据成句、证据聚合、正负缓存与摘录预算；组合词「领域（范围）」两段检索（上限 4 条）并追加本地分类表结构证据；摘录先按语言字符上限（中 1000 / 英 4000）再按 token 收口；不调用模型、不写数据库。 |
| `backend/qed_engine/services/taxonomy.py` | 本地参考分类表索引 | Current | `docs/architecture/api-contracts.md` | `tests/test_taxonomy.py` | 只读 `dataset/raw/reference-taxonomies/`（MSC 2020 / GB/T 13745 / ACM CCS / MOE / arXiv，NSFC 停用）；领域精确→前缀→子串匹配、层级过滤、下级条目与上级链渲染；`direction_match` 判定「范围是否为本地方向」。导引原文与书籍库不算本地证据。 |
| `backend/qed_engine/services/token_budget.py` | token 估算口径 | Current | `docs/architecture/api-contracts.md` | `tests/test_token_budget.py` | CJK 1.0/字、英文词 1.3、标点 0.25；中英文长度等价口径的唯一实现。 |
| `backend/qed_engine/services/excerpt_selector.py` | 摘录段落功能筛选 | Current | `docs/architecture/api-contracts.md` | `tests/test_token_budget.py` | 段落分类 DEFINITION/SCOPE/METHOD 保留、HISTORY/APPLICATION 剔除；判定序为定义>历史>方法>应用>范围（三次实测误判修正）；按 token 预算在段边界收口，不硬切句子。 |
| `backend/qed_engine/services/monitor.py` | 组件监控探测 | Current | `docs/architecture/api-contracts.md` | `tests/test_monitor.py` | GPU + 槽位泛化探测（probe_slot：text 探 `QED_MODEL_URL` / vision 探 `QED_OCR_MODEL_URL`（5002）；qwen/mineru 经 probe_slot 泛化探测）；尽力报告不抛 5xx。 |

### 服务层·数据域

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `backend/qed_engine/services/explore_sessions.py` | 探索会话管理 | Current | `docs/design/downloads-flow.md` | `tests/test_explore_sessions.py` | 内存会话 + 后台线程调 8901 dry-run；状态机 + TTL 2h；失败态落库两侧不对称（领域直写 `explore_pending`，课程只经 8901 在线写、不可达不落库）。 |
| `backend/qed_engine/services/shared_tables.py` | 共享表 exploration_stage 直读写层 | Current | `docs/design/downloads-flow.md` | `tests/test_explore_sessions.py` | 领域/课程 stage 状态流转（8901 在线优先、不可达时降级直写）；`_require_stage` 按表分档校验取值（领域 6 态／课程 5 态，越界抛 `ValueError`）；QED_DB_PASSWORD 未配置时静默跳过。 |
| `backend/qed_engine/services/learn/base.py` | 学习域存储基座（`qe_learning` 单表 DDL+异常+源指纹+MySQL 存储） | Current | `docs/architecture/database-design.md` | `tests/test_learn.py` | qe_learning 幂等建表、源指纹、存储接口与 MySQL 实现；质性判定、进度与掌握状态分列写入，进度和掌握分读时派生。 |
| `backend/qed_engine/services/learn/memory.py` | 学习域存储内存实现 | Current | `docs/architecture/database-design.md` | `tests/test_learn.py` | InMemoryLearnStore：`qe_learning` 单表接口的进程内实现（供契约测试注入），线程锁保护后台读写。同形承载学习判定面（`progress_rows`/`assess_qualitative`）：勾选只并写终态位，不抹质性判定列。 |
| `backend/qed_engine/services/learn/knowledge.py` | 学习域知识点主表存储（outline/point 两级 + 书目/课程双平面，28 列） | Current | `docs/architecture/database-design.md` | `tests/test_learn_knowledge.py` | qed_knowledge_point 的幂等建表、规范化去重、双平面 outline/point 存储、星图计数、学习投影与 outline 替换；人工确认位只升不降，合并锚点与归属移动由白名单校验。 |
| `backend/qed_engine/services/learn/knowledge_memory.py` | 知识点主表存储内存实现 | Current | `docs/architecture/database-design.md` | `tests/test_learn_knowledge.py` | InMemoryKnowledgeStore 提供与 MySQL 存储同形的 outline/point、双平面与合并接口，供契约测试注入。 |
| `backend/qed_engine/services/learn/merge.py` | 知识点合并梳理编排纯函数面（提案／校验／落笔） | Current | `docs/architecture/api-contracts.md` | `tests/test_learn_merge.py` | parse_ops、validate_ops、propose 与 apply_ops 组成合并梳理纯函数面；提案经网关生成，落笔按确定性规则执行并保留来源与合并轨迹，不物删源行。 |
| `backend/qed_engine/services/learn/annotations.py` | 学习面注解按需生成腿（取材 prompt＋成品清洗＋章级节流） | Current | `docs/design/llm-gateway.md` | `tests/test_learn.py` | 按用途与目标层闭集组装提示词，清洗模型成品并经网关生成；章级节流、条级追加，不直接访问数据库或网络。 |
| `backend/qed_engine/services/learn/grading.py` | 练习域确定性判分纯函数 | Current | `docs/architecture/api-contracts.md` | `tests/test_learn_practice.py` | 练习判分规则层：闭集三型判定规则（choice 全等且 expected∈A/B/C/D、short 全等或相似度 ≥0.85 且 expected ≤30 字、open 关键词命中比 ≥0.6），未知型与空 expected 一律判 False 不猜，残余问题记进 `question.meta.issues`；无 LLM 无数据库；LLM 判分不属于本文件。 |
| `backend/qed_engine/services/learn/practice.py` | 练习域两表 MySQL 存储与调度纯函数 | Current | `docs/architecture/database-design.md` | `tests/test_learn_practice.py`、`tests/test_learn_practice_plan.py` | qe_question/qe_attempt 幂等建表与 MySQLPracticeStore；批量入库跳重、敏感列投影、到期态由作答流水重放、练习计划与题解投影、判分同事务回写。 |
| `backend/qed_engine/services/learn/mastery.py` | 知识点掌握门与推进游标规则层 | Current | `docs/architecture/api-contracts.md` | `tests/test_learn_mastery.py` | 按最近作答窗口、置信上限与知识点类型计算掌握门；系统判定与学习者自评分离，推进游标按到期复习、未掌握与结课优先级派生，不落分数列。 |
| `backend/qed_engine/services/learn/exercise.py` | 习题题包 → 根题库投影纯函数 | Current | `docs/architecture/api-contracts.md` | `tests/test_learn_exercise_sync.py` | `parse_exercise_pack`（按 `## 题目`／`## 解答`／`## 来源` 切三段，缺段给空串）、`is_pointer_problem`（「见《书》p.X」指针句不当题面）、`build_exercise_question`（题面缺／解答缺或占位句「未配到解答」→ `(None, 跳过原因)`；成项恒 `kind=flashcard`，题解进 `answer_back`、不进 `explanation` 与判分路径；题面加「章名 + 题号」前缀防跨章同文撞 `(course_id,stem_hash)`；`source_ref` 带 `node_id` 同步幂等键）、`exercise_row_changed`／`SYNC_COMPARE_COLUMNS`（内容无变不发 UPDATE）。不碰文件系统、数据库与网络。 |
| `backend/qed_engine/services/learn/practice_memory.py` | 练习域两表内存实现 | Current | `docs/architecture/database-design.md` | `tests/test_learn_practice.py` | InMemoryPracticeStore 提供与 MySQL 存储同形的入库、作答、计划与到期重放接口，供契约测试注入。 |

### 服务层·LLM 网关

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `backend/qed_engine/services/llm/registry.py` | 模型身份注册表 | Current | `docs/design/llm-gateway.md` | `tests/test_llm_registry.py` | 身份目录、槽位来源与渠道运行态、渠道和模型选项派生；身份参数由运行时配置注入，本地文字槽位无引用时按适配策略继承或失败。 |
| `backend/qed_engine/services/llm/gateway.py` | LLM 网关 | Current | `docs/design/llm-gateway.md` | `tests/test_llm_gateway.py`、`tests/test_llm_local_adapt.py` | 文字/视觉/向量统一入口，经注册表解析按 QED_API_SELECT 路由 api/local（local 经单活仲裁拉起）。success 前过 `classify_reply` 截断/空正文判定，local 正文饥饿按 `reasoning_effort=none` 单次降档重试。`resolved.model` 为空时，从 `clients.qwen_chat` 发现当前 runtime 已加载模型。 |
| `backend/qed_engine/services/llm/clients.py` | LLM 供应商客户端 | Current | `docs/design/llm-gateway.md` | `tests/test_llm_clients.py` | qwen 文字/视觉、MinerU、provider_embeddings（向量）；httpx transport 可注入。文字调用返回 `ChatReply`（正文 str + `finish_reason`/`reasoning_content`，作为截断判定输入面）。 |
| `backend/qed_engine/services/llm/local_adapt.py` | 本地模型适配层 | Current | `docs/design/llm-gateway.md` | `tests/test_llm_local_adapt.py` | 能力表（本地无工具 / JSON 模式三态）、response_format 注入判定与运行时拉黑、JSON 容错三件套 + 一次 repair、thinking 清洗、`classify_reply` 截断判定与饥饿口径；开关 `QED_LLM_LOCAL_ADAPT`。 |
| `backend/qed_engine/services/llm/model_manager.py` | 本地模型服务维护（启停与单活仲裁） | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | ensure_local_ready 执行槽位单活仲裁，operate_model 提供槽位化启停；启动宽限与进程级锁防止并发恢复越过互斥。 |
| `backend/qed_engine/services/llm/runtimes/base.py` | 本地 runtime 基座 | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | LocalRuntime 协议与 RuntimeResult；脚本型 runtime 复用生命周期脚本并通过 extra_start_args 注入参数。 |
| `backend/qed_engine/services/llm/runtimes/lmstudio.py` | LM Studio 半托管 runtime | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | REST v0 探测已加载状态，启停使用 lms server/load/unload；按身份参数加载模型，认证经 QED_LMSTUDIO_TOKEN，端点为 QED_MODEL_URL。 |
| `backend/qed_engine/services/llm/runtimes/llamacpp.py` | llamacpp runtime | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | llama-server 生命周期复用文字模型脚本，与 LM Studio 共用 5001；启动前清理占用端口的 LM Studio worker，再按 GGUF 引用和身份参数加载。 |
| `backend/qed_engine/services/llm/runtimes/strata.py` | strata runtime | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | Strata 引擎生命周期复用 strata 脚本，与 llamacpp 共用 5001；健康端点取 `/health` 并校验 `service=strata`（llama-server 也有 `/health`）；启动前让位 LM Studio 常驻 server。 |
| `backend/qed_engine/services/llm/runtimes/docker.py` | docker runtime | Current | `docs/design/local-model-management.md` | `tests/test_llm_model_manager.py` | MinerU 容器生命周期复用图像模型脚本，端点为 QED_OCR_MODEL_URL（5002），作为视觉槽位默认 runtime。 |
| `backend/qed_engine/services/llm/supervisor.py` | 本地模型服务维护·健康监督 | Current | `docs/design/local-model-management.md` | `tests/test_llm_supervisor.py` | 分级探测、N=3 防抖状态机、退避受控恢复、在飞门与启动宽限共同防止重复操作；非就绪时采集日志、GPU 与容器诊断。 |
| `backend/qed_engine/services/llm/call_log.py` | LLM 调用记录 | Current | `docs/design/llm-gateway.md` | `tests/test_llm_call_log.py` | qed_llm_calls 幂等建表/写入/分页检索；DB 不可达降级。 |

### 测试·根目录

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `tests/test_config.py` | 配置读取单元测试 | Current | `docs/design/project-configuration.md` | — | 默认值与空值降级。 |
| `tests/test_cli.py` | 统一 CLI 契约测试 | Current | `docs/design/project-configuration.md` | — | 子命令、服务地址与尾注提醒。 |
| `tests/test_tracker_client.py` | QED-Tracker 客户端契约测试 | Current | `docs/design/cross-project-contracts.md` | — | 方法/路径/请求体、错误响应与任务轮询。 |
| `tests/test_learn.py` | 学习域契约测试 | Current | `docs/architecture/api-contracts.md` | — | 选课引用、知识点终态与质性门、进度派生、注解写入、三域存储懒挂载与掌握门端点契约。 |
| `tests/test_learn_knowledge.py` | 学习域知识点契约测试 | Current | `docs/architecture/api-contracts.md` | — | 星图聚合形状与跨 track 边、norm_key 规范化去重、point 行直登记、归属移动与 outline 整树幂等替换、`aliases`/`narrative_ref`/`angles` 三列读写通路、长文指针的数据根越根与绝对路径双闸拒绝、存储不可用 503。 |
| `tests/test_learn_practice.py` | 学习域练习与复习契约测试 | Current | `docs/architecture/api-contracts.md` | — | 练习入库、敏感列投影、作答判分、到期重放、错题本、题源角色、幂等键与两实现同形契约。 |
| `tests/test_learn_practice_plan.py` | 领域选题计划与单题按需解答契约测试 | Current | `docs/architecture/api-contracts.md` | — | 领域选题计划、章级门、课程级题、稳定排序、截断、题解投影与单题按需解答契约。 |
| `tests/test_learn_exercise_sync.py` | 习题题包同步腿契约测试 | Current | `docs/architecture/api-contracts.md` | — | 题包切分、指针题跳过、source_ref 幂等、角色判定、上游错误隔离与同步汇总契约。 |
| `tests/test_learn_mastery.py` | 掌握门与判分规则层单测 | Current | `docs/architecture/api-contracts.md` | — | 纯函数契约：空序列 0.0／单次与两次置信上限／三次方可过门／最近 5 次窗口滑动／权重老→新递增，门阈按四分类分流与空型回落 0.9，质性门类型 refusal，门态行三态与 `system`/`learner` provenance 分离（勾选不冒充判定），门即游标的到期复习→第一个未掌握→结课优先级与三态计数。不依赖 LLM、网络与数据库。 |
| `tests/test_learn_merge.py` | 知识点合并梳理契约测试 | Current | `docs/architecture/api-contracts.md` | — | 提案解析、网关失败、确定性校验、合并落笔、父子挂接、机器新增确认位、逐条隔离、标准本与写前快照契约。 |
| `tests/test_api.py` | 配置中心 API 契约测试 | Current | `docs/architecture/api-contracts.md` | — | 密钥值不泄露。 |
| `tests/test_web.py` | 8903 前端契约测试 | Current | `docs/architecture/frontend-architecture.md` | — | serve_web.py + web-ui/src 源码契约。 |
| `tests/test_log_viewer.py` | 日志查看契约测试 | Current | `docs/architecture/api-contracts.md` | — | 白名单/tail/keyword/越权/编码容错。 |
| `tests/test_retrieval.py` | 共享定义检索契约测试 | Current | `docs/architecture/api-contracts.md` | — | 请求边界、五源证据、腿序与中文优先、缺词聚合、缓存、预算、可取消超时、代理/直连两条传输路径与主机白名单；组合词两段检索与 4 条上限、本地区分表证据注入与缺席降级、摘录字符上限的语言比例。 |
| `tests/test_taxonomy.py` | 本地分类表索引契约测试 | Current | `docs/architecture/api-contracts.md` | — | 只索引 `reference-taxonomies/`、领域匹配序、层级过滤、结构证据不臆造简介、噪声类目排除、方向判定（代数学命中 / 高等数学不命中）、子树有界。 |
| `tests/test_token_budget.py` | token 口径与摘录筛选契约测试 | Current | `docs/architecture/api-contracts.md` | — | token 权重、语言判别、段落分类优先级、历史/应用剔除、段边界收口与空输入。 |
| `tests/test_monitor.py` | 组件监控契约测试 | Current | `docs/architecture/api-contracts.md` | — | GPU / 文字模型（QED_MODEL_URL）/ MinerU（5002）各分支。 |
| `tests/test_self_restart.py` | 自身重启契约测试 | Current | `docs/architecture/api-contracts.md` | — | 延迟 spawn/失败语义。 |
| `tests/test_explore_sessions.py` | 探索会话契约测试 | Current | `docs/design/downloads-flow.md` | — | 五端点/状态机/apply 双链路/TTL。 |
| `tests/test_domain_explore.py` | 领域探索五态门面契约测试 | Current | `docs/design/downloads-flow.md` | — | 五端点：原生任务提交/透传/桥接/降级/状态合成。 |
| `tests/test_qed_web_service.py` | 8903 前端生命周期脚本契约测试 | Current | `docs/design/service-hosting.md` | — | PID 文件/serve 命令/health 端口/停止三形（真停·未纳管端口在听退出码 3·停不住 1）与 restart 见非 0 中止。 |
| `tests/test_qed_engine_service.py` | 8900 后端生命周期脚本契约测试 | Current | `docs/design/llm-gateway.md` | — | PID、serve、health、--mode、子命令与三种停止结果契约。 |
| `tests/test_qed_qwen_service.py` | 本地文字模型脚本契约测试 | Current | `docs/design/llm-gateway.md` | — | lms CLI 启停/健康探测/子命令。 |
| `tests/test_qed_strata_service.py` | strata 渠道脚本契约测试 | Current | `docs/design/local-model-management.md` | — | 子命令、配置生成（PLE 必须 ram）、引擎解析、`service=strata` 健康判别、禁调 `strata launch`。 |
| `tests/test_qed_mineru_service.py` | 本地图像模型脚本契约测试 | Current | `docs/design/llm-gateway.md` | — | infra-*.ps1 编排/健康探测/子命令。 |
| `tests/test_llm_gateway.py` | LLM 网关契约测试 | Current | `docs/design/llm-gateway.md` | — | api/local 路由、调用记录字段。 |
| `tests/test_llm_local_adapt.py` | 本地模型适配层契约测试 | Current | `docs/design/llm-gateway.md` | — | 能力表、response_format 注入/拉黑/剥参数重试、JSON 三件套与修复回调、scratchpad 清洗、截断与空正文判失败 + 饥饿降档单次重试（假 client，不触网）。 |
| `tests/test_llm_clients.py` | LLM 供应商客户端契约测试 | Current | `docs/design/llm-gateway.md` | — | qwen 文字/视觉、Qwen、MinerU；`ChatReply` 截断判据与 `reasoning_effort` 入请求体。 |
| `tests/test_llm_model_manager.py` | 本地模型资源互斥契约测试 | Current | `docs/design/local-model-management.md` | — | api 模式不启本地模型/互斥；operate_model 端点路径（start/stop/restart）。 |
| `tests/test_llm_registry.py` | 模型身份注册表契约测试 | Current | `docs/design/llm-gateway.md` | — | 身份目录覆盖、来源/渠道/身份三级运行态优先级、渠道与模型选项派生、api/local 解析与回退。 |
| `tests/test_llm_call_log.py` | LLM 调用记录契约测试 | Current | `docs/design/llm-gateway.md` | — | 建表 SQL、写入字段、分页检索。 |
| `tests/test_llm_endpoints.py` | LLM 网关端点契约测试 | Current | `docs/design/llm-gateway.md` | — | /llm/text、/llm/vision、/llm/test/* 端点。 |
| `tests/test_llm_supervisor.py` | 本地模型监督器契约测试 | Current | `docs/design/local-model-management.md` | — | 分级探测定态/防抖翻转事件/退避恢复≤3 在飞门双路/期望状态（人工停止不复活、api 暂停清位）/诊断包异常不阻断。 |
| `tests/conftest.py` | 根测试基座（autouse 打桩） | Current | `docs/architecture/api-contracts.md` | — | probe_pdh/monitor.subprocess.run 打桩，隔离真实 PowerShell 调用与测试污染。 |

### 测试·契约

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `tests/contract/test_standard_governance.py` | 标准治理测试 | Current | `docs/standards/doc-governance.md` | — | 守护标准目录、元数据、索引与 AGENTS 路由。 |
| `tests/contract/test_qoder_skills_governance.py` | Qoder 技能治理测试 | Current | `docs/standards/doc-governance.md` | — | 守护 QED 技能端无关、指针可达且不复用规范正文。 |
| `tests/contract/test_goals_document_contract.py` | 服务目标文档契约测试 | Current | `docs/design/goals-document-contract.md` | — | 守护 goals 五层结构、基线双子层、完成导向基线三列表、待开发指引两列表与任务事实边界。 |
| `tests/contract/test_adr_governance.py` | ADR 治理测试 | Current | `docs/standards/adr-governance.md` | — | 守护编号、登记表、元数据与取代关系。 |
| `tests/contract/test_plan_governance.py` | 计划治理测试 | Current | `docs/standards/task-lifecycle.md` | — | 守护计划命名、元数据与索引边界。 |
| `tests/contract/test_tracker_governance.py` | 台账治理测试 | Current | `docs/standards/task-lifecycle.md` | — | 守护任务 ID、计划镜像、tracker 目录边界与总体阶段快照。 |
| `tests/contract/test_doc_test_id_alignment.py` | 文档-测试正则对齐测试 | Current | `docs/standards/task-lifecycle.md` | — | 守护 task-lifecycle.md 中 TASK_ID 正则与契约测试中的正则一致，防止 doc/test 漂移。 |
| `tests/contract/test_document_structure.py` | 文档结构测试 | Current | `docs/standards/doc-governance.md` | — | 守护目录入口与 Agent 协议。 |
| `tests/contract/test_history_index.py` | 归档索引测试 | Current | `docs/standards/doc-governance.md` | — | 守护 history 两级索引覆盖率与摘要卡契约。 |
| `tests/contract/test_markdown_links.py` | Markdown 链接测试 | Current | `docs/standards/doc-governance.md` | — | 本地相对链接可解析。 |
| `tests/contract/test_api_endpoint_inventory.py` | 端点清单与语义契约测试 | Current | `docs/standards/code-standards.md` | — | 守护 api-contracts 端点清单与 api/ 路由文件双向一致（占位符归一、并集展开），并校验论文书行枚举端点的用途、消费方、上游、只读属性、参数、响应、错误与生命周期。 |
| `tests/contract/test_architecture_documents.py` | 架构与数据库文档语义测试 | Current | `docs/standards/code-standards.md` | — | 守护固定架构骨架、元数据与 Mermaid 视图；全库 16 表逐列定义、展示 DDL、子项目实现镜像与表族所有权边界。 |
| `tests/contract/test_design_documents.py` | 设计文档语义测试 | Current | `docs/standards/code-standards.md` | — | 守护设计元数据与索引。 |
| `tests/contract/test_code_document_mapping.py` | 映射一致性测试 | Current | `docs/standards/code-standards.md` | — | 守护本表和文件头。 |
| `tests/contract/test_test_suite_governance.py` | 测试套件治理测试 | Current | `docs/standards/testing.md` | — | 守护测试目录边界与分层。 |
| `tests/contract/test_cross_project_collaboration.py` | 跨项目协作治理测试 | Current | `docs/standards/cross-project-collaboration.md` | — | 守护根台账与子项目请求登记。 |
| `tests/contract/test_code_standards_governance.py` | 代码规范治理测试 | Current | `docs/standards/code-standards.md` | — | 守护代码规范与 ruff / tsconfig / AGENTS 强制约束一致。 |
| `tests/contract/test_storage_conventions_governance.py` | 存储规范治理测试 | Current | `docs/standards/storage-conventions.md` | — | 守护存储规范与 dataset 设计 / doc-governance / .gitignore 一致。 |

### 前端·API 客户端

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/api/axiom.test.ts` | 契约测试：axiom | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/axiom.ts` | 前端 API 客户端：axiom | Current | `docs/architecture/api-contracts.md` | `web-ui/src/api/axiom.test.ts` | 仅经 8900 访问后端 |
| `web-ui/src/api/client.test.ts` | 契约测试：client | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/client.ts` | 前端 API 客户端：client | Current | `docs/architecture/api-contracts.md` | `web-ui/src/api/client.test.ts` | 仅经 8900 访问后端 |
| `web-ui/src/api/explore-helpers.ts` | 前端 API 客户端：explore-helpers | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/kp.test.ts` | 契约测试：kp | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/kp.ts` | 前端 API 客户端：kp | Current | `docs/architecture/api-contracts.md` | `web-ui/src/api/kp.test.ts` | 仅经 8900 访问后端 |
| `web-ui/src/api/learn.test.ts` | 契约测试：learn | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/learn.ts` | 前端 API 客户端：learn | Current | `docs/architecture/api-contracts.md` | `web-ui/src/api/learn.test.ts` | 仅经 8900 访问后端 |
| `web-ui/src/api/llm.ts` | 前端 API 客户端：llm | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/services.ts` | 前端 API 客户端：services | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/tracker.explore.test.ts` | 契约测试：tracker | Current | `docs/architecture/api-contracts.md` | `—` | 仅经 8900 访问后端 |
| `web-ui/src/api/tracker.ts` | 前端 API 客户端：tracker | Current | `docs/architecture/api-contracts.md` | `web-ui/src/api/tracker.explore.test.ts` | 仅经 8900 访问后端 |


### 前端·领域工具

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/App.test.tsx` | 契约测试：App | Current | `docs/design/frontend/frontend-overview.md` | `—` | 领域数据转换与对应契约测试 |
| `web-ui/src/exerciseParse.test.ts` | 契约测试：exerciseParse | Current | `docs/design/frontend/frontend-overview.md` | `—` | 领域数据转换与对应契约测试 |
| `web-ui/src/exerciseParse.ts` | 习题文本解析工具 | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/exerciseParse.test.ts` | 题面与解答结构解析 |
| `web-ui/src/paperDirections.test.ts` | 契约测试：paperDirections | Current | `docs/design/frontend/frontend-overview.md` | `—` | 领域数据转换与对应契约测试 |
| `web-ui/src/paperDirections.ts` | 论文方向整理工具 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/paperDirections.test.ts` | 论文候选方向归类 |
| `web-ui/src/paperShortlist.test.ts` | 契约测试：paperShortlist | Current | `docs/design/frontend/frontend-overview.md` | `—` | 领域数据转换与对应契约测试 |
| `web-ui/src/paperShortlist.ts` | 论文候选筛选工具 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/paperShortlist.test.ts` | 论文候选排序与筛选 |
| `web-ui/src/tocParse.test.ts` | 契约测试：tocParse | Current | `docs/design/frontend/frontend-overview.md` | `—` | 领域数据转换与对应契约测试 |
| `web-ui/src/tocParse.ts` | 目录文本解析工具 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/tocParse.test.ts` | 目录层级与条目解析 |


### 前端·入口

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/App.tsx` | 应用路由与布局入口 | Current | `docs/design/frontend/frontend-overview.md` | `web-ui/src/App.test.tsx` | 按哈希路由组装页面 |
| `web-ui/src/design/admin-tokens.test.ts` | 契约测试：admin-tokens | Current | `docs/design/frontend/admin-console.md` | `—` | 页面区 token 守护（页脊/页顶 2026-12-07 回退 HEAD，仅留页面区） |
| `web-ui/src/main.tsx` | React 挂载入口 | Current | `docs/design/frontend/frontend-overview.md` | `—` | 挂载根应用与全局样式 |
| `web-ui/src/theme.ts` | 前端主题常量 | Current | `docs/design/frontend/frontend-overview.md` | `—` | AntD 主题与视觉基线 |
| `web-ui/src/vite-env.d.ts` | Vite 类型声明 | Current | `docs/design/frontend/frontend-overview.md` | `—` | 前端构建环境类型 |


### 前端·共享组件

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/components/AdminLayout.test.tsx` | 契约测试：AdminLayout | Current | `docs/design/frontend/admin-console.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/AdminLayout.tsx` | 共享组件：AdminLayout | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/components/AdminLayout.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/AppHeader.test.tsx` | 契约测试：AppHeader | Current | `docs/design/frontend/admin-console.md` | `—` | HEAD 原版顶栏：深蓝渐变 +「从公理到证明」单形态 |
| `web-ui/src/components/AppHeader.tsx` | 共享组件：AppHeader | Current | `docs/design/frontend/frontend-overview.md` | `web-ui/src/components/AppHeader.test.tsx` | 2026-12-07 回退 HEAD 单形态；顶栏深蓝渐变由内联 headerGradient 提供 |
| `web-ui/src/components/CourseConfirmModal.tsx` | 共享组件：CourseConfirmModal | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/CourseKnowledgeConfirmModal.tsx` | 共享组件：CourseKnowledgeConfirmModal | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DomainCard.test.tsx` | 契约测试：DomainCard | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DomainCard.tsx` | 共享组件：DomainCard | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/DomainCard.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DomainConfirmModal.test.tsx` | 契约测试：DomainConfirmModal | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DomainConfirmModal.tsx` | 共享组件：DomainConfirmModal | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/DomainConfirmModal.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/domainFormDefaults.ts` | 共享组件：domainFormDefaults | Current | `docs/design/frontend/frontend-overview.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.domainForm.test.tsx` | 契约测试：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.explore.test.tsx` | 契约测试：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.form.test.tsx` | 契约测试：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.papers.test.tsx` | 契约测试：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.state.test.tsx` | 契约测试：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/DownloadsTree.tsx` | 共享组件：DownloadsTree | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/DownloadsTree.domainForm.test.tsx、web-ui/src/components/DownloadsTree.explore.test.tsx、web-ui/src/components/DownloadsTree.form.test.tsx、web-ui/src/components/DownloadsTree.papers.test.tsx、web-ui/src/components/DownloadsTree.state.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/EChart.test.tsx` | 契约测试：EChart | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/EChart.tsx` | 共享组件：EChart | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/EChart.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/ErrorBoundary.tsx` | 共享组件：ErrorBoundary | Current | `docs/design/frontend/frontend-overview.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/ExploreFlowModal.tsx` | 共享组件：ExploreFlowModal | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/GpuOverview.test.tsx` | 契约测试：GpuOverview | Current | `docs/design/frontend/admin-dashboard.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/GpuOverview.tsx` | 共享组件：GpuOverview | Current | `docs/design/frontend/admin-dashboard.md` | `web-ui/src/components/GpuOverview.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/HelpModal.test.tsx` | 契约测试：HelpModal | Current | `docs/design/frontend/frontend-overview.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/HelpModal.tsx` | 共享组件：HelpModal | Current | `docs/design/frontend/frontend-overview.md` | `web-ui/src/components/HelpModal.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/KpTreeGraph.test.ts` | 契约测试：KpTreeGraph | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/KpTreeGraph.tsx` | 共享组件：KpTreeGraph | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/components/KpTreeGraph.test.ts` | 资源探索、确认与展示组件 |
| `web-ui/src/components/kpTreeLayout.test.ts` | 契约测试：kpTreeLayout | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/kpTreeLayout.ts` | 共享组件：kpTreeLayout | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/kpTreeLayout.test.ts` | 资源探索、确认与展示组件 |
| `web-ui/src/components/MarkdownView.test.tsx` | 契约测试：MarkdownView | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/MarkdownView.tsx` | 共享组件：MarkdownView | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/MarkdownView.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperCandidateDetail.tsx` | 共享组件：PaperCandidateDetail | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperColumn.test.tsx` | 契约测试：PaperColumn | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperColumn.tsx` | 共享组件：PaperColumn | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/PaperColumn.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperExploreModal.test.tsx` | 契约测试：PaperExploreModal | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperExploreModal.tsx` | 共享组件：PaperExploreModal | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/PaperExploreModal.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperOriginSection.test.tsx` | 契约测试：PaperOriginSection | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/PaperOriginSection.tsx` | 共享组件：PaperOriginSection | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/PaperOriginSection.test.tsx` | 资源探索、确认与展示组件 |
| `web-ui/src/components/ProposalCard.tsx` | 共享组件：ProposalCard | Current | `docs/design/frontend/kp-review-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/StarMapGraph.test.ts` | 契约测试：StarMapGraph | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/StarMapGraph.tsx` | 共享组件：StarMapGraph | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/components/StarMapGraph.test.ts` | 资源探索、确认与展示组件 |
| `web-ui/src/components/starMapLayout.test.ts` | 契约测试：starMapLayout | Current | `docs/design/frontend/downloads-ui.md` | `—` | 资源探索、确认与展示组件 |
| `web-ui/src/components/starMapLayout.ts` | 共享组件：starMapLayout | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/components/starMapLayout.test.ts` | 资源探索、确认与展示组件 |
| `web-ui/src/components/StatusBadge.test.tsx` | 契约测试：StatusBadge | Current | `docs/design/frontend/admin-console.md` | `—` | 离线灰 #94a3b8（REQ-193 v3）与在线绿的状态色守护 |
| `web-ui/src/components/StatusBadge.tsx` | 共享组件：StatusBadge | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/components/StatusBadge.test.tsx` | 服务状态点；离线态 REQ-193 裁决改灰，不再用红 |


### 前端·仪表盘

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/components/dashboard/LocalModelStatus.test.tsx` | 契约测试：LocalModelStatus | Current | `docs/design/frontend/admin-dashboard.md` | `—` | 本地模型与资源状态展示 |
| `web-ui/src/components/dashboard/LocalModelStatus.tsx` | 仪表盘组件：LocalModelStatus | Current | `docs/design/frontend/admin-dashboard.md` | `web-ui/src/components/dashboard/LocalModelStatus.test.tsx` | 本地模型与资源状态展示 |


### 前端·课程学习

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/components/learning/AdvancePane.tsx` | 学习组件：AdvancePane | Current | `docs/design/frontend/learning-course-ui.md` | `—` | 注解、推进与章节学习交互 |
| `web-ui/src/components/learning/AnnotationForm.tsx` | 学习组件：AnnotationForm | Current | `docs/design/frontend/learning-course-ui.md` | `—` | 注解、推进与章节学习交互 |
| `web-ui/src/components/learning/AnnotationPane.test.tsx` | 契约测试：AnnotationPane | Current | `docs/design/frontend/learning-course-ui.md` | `—` | 注解、推进与章节学习交互 |
| `web-ui/src/components/learning/AnnotationPane.tsx` | 学习组件：AnnotationPane | Current | `docs/design/frontend/learning-course-ui.md` | `web-ui/src/components/learning/AnnotationPane.test.tsx` | 注解、推进与章节学习交互 |
| `web-ui/src/components/learning/ChapterNotePane.tsx` | 学习组件：ChapterNotePane | Current | `docs/design/frontend/learning-course-ui.md` | `—` | 注解、推进与章节学习交互 |


### 前端·解析对照

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/components/parsing/BlockEditor.tsx` | 解析对照组件：BlockEditor | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/BlockList.test.tsx` | 契约测试：BlockList | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/BlockList.tsx` | 解析对照组件：BlockList | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/BlockList.test.tsx` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/blocks.test.ts` | 契约测试：blocks | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/blocks.ts` | 解析对照组件：blocks | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/blocks.test.ts` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/BookTree.tsx` | 解析对照组件：BookTree | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/CompareView.test.tsx` | 契约测试：CompareView | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/CompareView.tsx` | 解析对照组件：CompareView | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/CompareView.test.tsx` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/PageImagePane.test.tsx` | 契约测试：PageImagePane | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/PageImagePane.tsx` | 解析对照组件：PageImagePane | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/PageImagePane.test.tsx` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/ParseToolbar.test.tsx` | 契约测试：ParseToolbar | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/ParseToolbar.tsx` | 解析对照组件：ParseToolbar | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/ParseToolbar.test.tsx` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/regions.test.ts` | 契约测试：regions | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/regions.ts` | 解析对照组件：regions | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/regions.test.ts` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/ResourceWatch.test.tsx` | 契约测试：ResourceWatch | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/ResourceWatch.tsx` | 解析对照组件：ResourceWatch | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/ResourceWatch.test.tsx` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/treeEmptyHint.test.ts` | 契约测试：treeEmptyHint | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/treeEmptyHint.ts` | 解析对照组件：treeEmptyHint | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/treeEmptyHint.test.ts` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/typography.test.ts` | 契约测试：typography | Current | `docs/design/frontend/parsing-ui.md` | `—` | 页图、块编辑、目录树与区域交互 |
| `web-ui/src/components/parsing/typography.ts` | 解析对照组件：typography | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/components/parsing/typography.test.ts` | 页图、块编辑、目录树与区域交互 |


### 前端·练习

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/components/practice/ChapterPractice.test.tsx` | 契约测试：ChapterPractice | Current | `docs/design/frontend/learning-practice-ui.md` | `—` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/ChapterPractice.tsx` | 练习组件：ChapterPractice | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/components/practice/ChapterPractice.test.tsx` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/CuratedPractice.tsx` | 练习组件：CuratedPractice | Current | `docs/design/frontend/learning-practice-ui.md` | `—` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/ExerciseConfirmPanel.test.tsx` | 契约测试：ExerciseConfirmPanel | Current | `docs/design/frontend/learning-practice-ui.md` | `—` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/ExerciseConfirmPanel.tsx` | 练习组件：ExerciseConfirmPanel | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/components/practice/ExerciseConfirmPanel.test.tsx` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/PracticePane.test.tsx` | 契约测试：PracticePane | Current | `docs/design/frontend/learning-practice-ui.md` | `—` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/PracticePane.tsx` | 练习组件：PracticePane | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/components/practice/PracticePane.test.tsx` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/QuestionCard.test.tsx` | 契约测试：QuestionCard | Current | `docs/design/frontend/learning-practice-ui.md` | `—` | 题目、确认与练习窗交互 |
| `web-ui/src/components/practice/QuestionCard.tsx` | 练习组件：QuestionCard | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/components/practice/QuestionCard.test.tsx` | 题目、确认与练习窗交互 |


### 前端·帮助

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/help/helpPages.test.ts` | 契约测试：helpPages | Current | `docs/design/frontend/frontend-overview.md` | `—` | 页面帮助文案与结构 |
| `web-ui/src/help/sections.ts` | 帮助内容模块：sections | Current | `docs/design/frontend/frontend-overview.md` | `—` | 页面帮助文案与结构 |


### 前端·页面

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/pages/Console.test.tsx` | 契约测试：Console | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Console.tsx` | 控制台页面 | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/pages/Console.test.tsx` | 配置、服务与模型管理 |
| `web-ui/src/pages/CourseKnowledge.test.tsx` | 契约测试：CourseKnowledge | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/CourseKnowledge.tsx` | 课程知识点页面 | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/pages/CourseKnowledge.test.tsx` | 课程内知识点树与确认 |
| `web-ui/src/pages/Dashboard.test.tsx` | 契约测试：Dashboard | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Dashboard.tsx` | 仪表盘页面 | Current | `docs/design/frontend/admin-dashboard.md` | `web-ui/src/pages/Dashboard.test.tsx` | 资源、模型与解析状态总览 |
| `web-ui/src/pages/Downloads.test.tsx` | 契约测试：Downloads | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Downloads.tsx` | 文档下载管理页面 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/pages/Downloads.test.tsx` | 资源目录、任务与探索交互 |
| `web-ui/src/pages/Home.test.tsx` | 契约测试：Home | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Home.tsx` | 学习中心首页 | Current | `docs/design/frontend/frontend-overview.md` | `web-ui/src/pages/Home.test.tsx` | 学习与管理面导航入口 |
| `web-ui/src/pages/Knowledge.test.tsx` | 契约测试：Knowledge | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Knowledge.tsx` | 知识点探索页面 | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/pages/Knowledge.test.tsx` | 课程层级与知识点探索 |
| `web-ui/src/pages/KpReview.test.tsx` | 契约测试：KpReview | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/KpReview.tsx` | 知识点梳理页面 | Current | `docs/design/frontend/kp-review-ui.md` | `web-ui/src/pages/KpReview.test.tsx` | 总结、导读与合并梳理 |
| `web-ui/src/pages/learnPlaneCopy.test.tsx` | 契约测试：learnPlaneCopy | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/LearnShelf.test.tsx` | 契约测试：LearnShelf | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/LearnShelf.tsx` | 学习书架页面 | Current | `docs/design/frontend/learning-course-ui.md` | `web-ui/src/pages/LearnShelf.test.tsx` | 课程与教材选择 |
| `web-ui/src/pages/LearnWorkbench.test.tsx` | 契约测试：LearnWorkbench | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/LearnWorkbench.tsx` | 课程学习工作台 | Current | `docs/design/frontend/learning-course-ui.md` | `web-ui/src/pages/LearnWorkbench.test.tsx` | 章节、知识点与注解学习 |
| `web-ui/src/pages/LlmCalls.test.tsx` | 契约测试：LlmCalls | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/LlmCalls.tsx` | 模型调用记录页面 | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/pages/LlmCalls.test.tsx` | LLM 调用审计检索 |
| `web-ui/src/pages/Parsing.test.tsx` | 契约测试：Parsing | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Parsing.tsx` | 文档解析管理页面 | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/pages/Parsing.test.tsx` | 解析进度、页图与原文对照 |
| `web-ui/src/pages/Practice.test.tsx` | 契约测试：Practice | Current | `docs/design/frontend/frontend-overview.md` | `—` | 按路由组织的用户界面 |
| `web-ui/src/pages/Practice.tsx` | 课后练习页面 | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/pages/Practice.test.tsx` | 选题、作答与判分反馈 |


### 前端·状态

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/stores/courseKnowledge.test.ts` | 契约测试：courseKnowledge | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/courseKnowledge.ts` | 课程知识点状态 | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/stores/courseKnowledge.test.ts` | 知识点树与确认状态 |
| `web-ui/src/stores/dashboard.aggregate.test.ts` | 契约测试：dashboard | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/dashboard.ts` | 仪表盘状态 | Current | `docs/design/frontend/admin-dashboard.md` | `web-ui/src/stores/dashboard.aggregate.test.ts` | 监控与资源聚合状态 |
| `web-ui/src/stores/downloads.test.ts` | 契约测试：downloads | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/downloads.ts` | 下载管理状态 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/stores/downloads.test.ts` | 资源、任务与目录状态 |
| `web-ui/src/stores/explore.mock.ts` | 前端状态模块：explore | Current | `docs/design/frontend/frontend-overview.md` | `web-ui/src/stores/explore.test.ts` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/explore.test.ts` | 契约测试：explore | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/explore.ts` | 探索会话状态 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/stores/explore.test.ts` | 领域与课程探索交互状态 |
| `web-ui/src/stores/exploreRules.ts` | 前端状态模块：exploreRules | Current | `docs/design/frontend/downloads-ui.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/index.ts` | 前端状态模块：index | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/kpReview.test.ts` | 契约测试：kpReview | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/kpReview.ts` | 知识点梳理状态 | Current | `docs/design/frontend/kp-review-ui.md` | `web-ui/src/stores/kpReview.test.ts` | 梳理批次与合并操作状态 |
| `web-ui/src/stores/learnWorkbench.test.ts` | 契约测试：learnWorkbench | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/learnWorkbench.ts` | 学习工作台状态 | Current | `docs/design/frontend/learning-course-ui.md` | `web-ui/src/stores/learnWorkbench.test.ts` | 课程、章节与注解状态 |
| `web-ui/src/stores/llmCalls.test.ts` | 契约测试：llmCalls | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/llmCalls.ts` | 模型调用状态 | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/stores/llmCalls.test.ts` | 调用记录查询与展示状态 |
| `web-ui/src/stores/mockFlag.ts` | 前端状态模块：mockFlag | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/paperExplore.test.ts` | 契约测试：paperExplore | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/paperExplore.ts` | 论文探索状态 | Current | `docs/design/frontend/downloads-ui.md` | `web-ui/src/stores/paperExplore.test.ts` | 论文候选与方向选择状态 |
| `web-ui/src/stores/parsing.test.ts` | 契约测试：parsing | Current | `docs/design/frontend/parsing-ui.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/parsing.ts` | 前端状态模块：parsing | Current | `docs/design/frontend/parsing-ui.md` | `web-ui/src/stores/parsing.test.ts` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/practice.test.ts` | 契约测试：practice | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/practice.ts` | 练习状态 | Current | `docs/design/frontend/learning-practice-ui.md` | `web-ui/src/stores/practice.test.ts` | 选题、作答与反馈状态 |
| `web-ui/src/stores/runtime.test.ts` | 契约测试：runtime | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/runtime.ts` | 运行时状态 | Current | `docs/design/frontend/admin-console.md` | `web-ui/src/stores/runtime.test.ts` | 配置、服务与模型运行态 |
| `web-ui/src/stores/starMap.test.ts` | 契约测试：starMap | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |
| `web-ui/src/stores/starMap.ts` | 星图状态 | Current | `docs/design/frontend/knowledge-point-exploration-ui.md` | `web-ui/src/stores/starMap.test.ts` | 知识点图布局与选择状态 |
| `web-ui/src/stores/uiFlags.ts` | 前端状态模块：uiFlags | Current | `docs/design/frontend/frontend-overview.md` | `—` | 服务端事实拉取与页面状态 |


### 前端·测试基座

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `web-ui/src/test/setup.ts` | 前端测试基座：setup | Current | `docs/standards/testing.md` | `—` | vitest 环境与共用初始化 |


### 脚本·服务与治理

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `scripts/check_dsh_skills.py` | DSH 技能静态检查脚本 | Current | `docs/standards/doc-governance.md` | `tests/contract/test_qoder_skills_governance.py` | 校验技能正本与目录结构 |
| `scripts/qed_engine_service.py` | 8900 生命周期脚本 | Current | `docs/design/service-hosting.md` | `tests/test_qed_engine_service.py` | 后端服务启停与健康检查 |
| `scripts/qed_web_service.py` | 8903 生命周期脚本 | Current | `docs/design/service-hosting.md` | `tests/test_qed_web_service.py` | 前端服务启停与健康检查 |
| `scripts/serve_web.py` | 8903 静态服务脚本 | Current | `docs/architecture/frontend-architecture.md` | `tests/test_web.py` | 托管前端构建产物 |


### 脚本·图像模型

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `scripts/image-model/download-models.py` | 模型下载脚本 | Current | `docs/design/local-model-management.md` | `tests/test_qed_mineru_service.py` | 按模型清单下载并校验 |
| `scripts/image-model/qed_mineru_service.py` | MinerU 生命周期脚本 | Current | `docs/design/local-model-management.md` | `tests/test_qed_mineru_service.py` | 图像模型容器启停与健康检查 |


### 脚本·文字模型

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `scripts/text-model/qed_qwen_service.py` | 文字模型脚本：qed_qwen_service | Current | `docs/design/local-model-management.md` | `tests/test_qed_qwen_service.py` | 本地文字模型生命周期 |
| `scripts/text-model/qed_strata_service.py` | 文字模型脚本：qed_strata_service | Current | `docs/design/local-model-management.md` | `tests/test_qed_strata_service.py` | Strata 渠道生命周期（直调 serve/server.py，禁调 strata launch） |
