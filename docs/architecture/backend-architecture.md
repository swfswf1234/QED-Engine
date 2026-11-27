# QED-Engine 后端架构（8900）

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-27
确认状态：暂定
关联代码：backend/qed_engine/ 全部受管模块、`scripts/qed_engine_service.py`、`web-ui/`（唯一浏览器消费方）；逐文件 DesignRef 见 [code-map.md](code-map.md)
关联测试：`tests/test_api.py`、`tests/test_config.py`、`tests/test_tracker_client.py`、`tests/test_log_viewer.py`、`tests/test_monitor.py`、`tests/test_self_restart.py`、`tests/test_llm_gateway.py`、`tests/test_llm_clients.py`、`tests/test_llm_call_log.py`、`tests/test_llm_endpoints.py`、`tests/test_learn.py`、`tests/test_learn_practice.py`、`tests/test_learn_knowledge.py`、`tests/test_explore_sessions.py`、`tests/test_retrieval.py`、`tests/contract/test_architecture_documents.py`
关联 ADR：[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（前端唯一入口）、[ADR 0005](../history/adr/v0.1/0005-control-center-service-hosting.md)（服务托管）、[ADR 0008](../history/adr/v0.1/0008-frontend-react-refactor.md)（前端独立演进）、[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)（解析与模型边界）、[ADR 0026](../adr/0026-v1-root-table-family-freeze.md)（根私有表族）、[ADR 0030](../adr/0030-kp-book-and-course-planes.md)（知识点双平面）、[ADR 0033](../adr/0033-management-components-model-spend-and-rag-boundary.md)（组件与 RAG 边界）、[ADR 0035](../adr/0035-unified-sixteen-table-database-design.md)（数据库总设计）

## 定位与边界

QED-Engine 根仓库负责三项目的总体设计、任务编排、跨仓契约、联调与验收。QED-Tracker 与
Axiom-Flow 仍各自拥有代码、服务、git 仓库、专用表族实施与开发门禁；8900 不替代子项目实现，
也不把子项目代码纳入根仓库。总体拓扑见
[four-service-architecture.md](four-service-architecture.md)。

8900 是浏览器访问 QED-Engine 能力的唯一入口，对外提供 `/api/v1` 契约，职责包括：

- 配置语义、密钥状态、服务启停托管、日志与资源监控、自身重启诊断。
- MySQL 组件状态、模型生命周期、LLM 能力网关与模型调用审计。
- QED-Tracker 数据域适配、Axiom-Flow 解析与知识梳理适配。
- 学习、练习、知识梳理、领域探索会话等 8900 自有业务编排。

浏览器不得直连 8901、8902 或 MySQL；8900 对 `qt_*`、`af_*` 一律通过 HTTP 访问，不直连表。
完整解析管线归 Axiom-Flow，模型运行时与生命周期归 8900。8901/8902 离线时，8900 的配置、
监控及已落地本地数据能力按各自降级规则继续可用。

## 运行时结构

### 服务拓扑

```text
浏览器 / 8903 SPA
        │ 唯一业务入口
        ▼
8900 QED-Engine 后端
        ├── HTTP ──► 8901 QED-Tracker
        ├── HTTP ──► 8902 Axiom-Flow
        ├── MySQL ──► 共享 qed_* 与根私有 qe_*
        └── 模型运行时 / GPU / 日志 / 生命周期脚本
```

Axiom-Flow 的解析管线经自身引擎适配器访问模型服务，不把解析流量串入 8900 LLM 网关。
子项目可使用本地默认配置独立降级运行；根仓库离线不构成其启动前提。

### 应用组装

`api/main.py::create_app` 组装 FastAPI 应用、CORS、路由与 `app.state`。TrackerClient 与
AxiomClient 在应用工厂创建；探索会话管理器随应用建立；学习、知识点与练习存储按请求懒挂载，
生产实现使用 MySQL，测试可注入内存实现。启动路径探测 MySQL 与 LLM 供应商，并尽力维护模型
调用审计表；外部依赖不可达时不阻塞应用启动，运行错误由对应端点显式映射。

### 三域组织

| 域 | 路由与依赖 | 当前职责 |
| --- | --- | --- |
| 控制域 | `api/control.py`；`services/` 与 `services/llm/` | 配置与密钥布尔状态、数据库快照与即时探测、服务托管、日志/GPU/模型监控、自身重启、LLM 网关与调用记录 |
| 数据域·QED-Tracker | `api/tracker.py` → `clients/tracker_client.py` → 8901 | 目录、领域/课程、教程、书籍、任务、论文与领域探索状态适配 |
| 数据域·Axiom-Flow | `api/axiom.py` → `clients/axiom_client.py` → 8902 | 书目、页、manifest、解析任务、解析树、块编辑与知识点梳理适配；未实现端点保持预留，不冒充可用能力 |

`api/domain_explore.py`、`api/explore.py` 与 `services/explore_sessions.py` 组合领域任务门面和
8900 自有会话状态；`api/retrieval.py` 提供有界、零模型的共享术语定义检索，不等同于 RAG。

### 服务与组件生命周期

服务托管注册表固定为 `config`、`tracker`、`axiom`、`web` 四个单元。后三者通过各自生命周期
脚本启停，状态由 socket 预检与 health 请求判定；8900 自身不经 `/services` 启停，只提供
`/self-restart`。配置单元拒绝经服务托管执行启停。日志从实际生命周期产物定位，不按服务名猜测。

MySQL 已纳入组件管理面，当前实现为连接配置、启动快照、即时连通性测试与服务状态展示，
不包含 MySQL 进程启停托管。模型槽位由 8900 执行单活仲裁、健康探测、受控恢复与诊断。

## 程序设计架构

### 分层与依赖

采用 **API → 服务 → 客户端/存储实现** 的单向分层：

- `api/`：HTTP 路由、请求校验、响应与错误映射，不承载跨域业务规则。
- `services/`：业务编排、状态机、规则计算、监控与生命周期实现。
- `clients/`：8901/8902 的 HTTP 适配，transport 可注入，隔离外部服务。
- 存储实现：根私有与共享表的直接访问，以及学习域可替换的内存实现。
- `config.py`：统一读取根 `.env` 与服务地址；密钥使用 SecretStr，仅运行时使用，不下发、不进入日志/异常/响应。

### 控制与诊断

配置端点只公开非敏感语义；`/config/keys` 返回是否配置，不返回密钥值。服务管理、日志、GPU、
模型槽位与数据库探测各自返回状态，单组件失败不伪装成整体健康。本地模型操作异步派发并暴露
过渡态，同槽位在飞操作以冲突状态拒绝重复操作。

### LLM 网关

`registry` 解析模型身份及 API/本地渠道，`gateway` 统一文字、视觉与向量调用。本地调用先经
模型管理器确认资源可用，监督器负责防抖、健康状态与受控恢复；成功和失败调用均写入审计表。
当前已实现 embedding 调用，但没有向量数据库、索引、召回或 RAG 编排；这些属于后续能力，
不得作为现有运行时依赖。

### 数据适配与错误边界

Tracker/Axiom 路由经各自客户端消费上游语义 API，上游客户端错误统一转换为 8900 的可理解响应；
连接失败与上游服务错误不泄漏连接细节。书目同步可组合 8901 的书籍事实与 8902 的解析同步能力。
8900 的解析文件读取腿只接受数据根内相对路径，解析后越界即拒绝，不开放任意文件读取。

### 学习、练习与知识梳理

`api/learn.py` 与 `services/learn/` 是 8900 自有业务域，不是对子项目的简单透传：

- 课程引用共享课程事实，学习记录、题库与作答事实由根私有存储承载。
- 练习计划、判分、掌握门与到期复习由服务端规则和作答流水派生，前端只展示与提交动作。
- Axiom-Flow 的 `af_kp` 是梳理工作区正本；8900 经 HTTP 单向拉取在册知识点，提升到共享
  `qed_knowledge_point`，并区分书目层与课程层。
- 提升腿镜像人工确认结果，只升不降，机器不产生人工驳回；学习读取排除人工驳回项。
- 已提升的共享课程与知识点支持脱离 Axiom-Flow 的学习展示；解析原文与图片仍按解析侧边界访问。

## 数据与资源边界

本节只登记生产者、所有权、访问路径与正本指针。表结构、字段与 DDL 的唯一正本是
[database-design.md](database-design.md)；运行时 API 边界见 [api-contracts.md](api-contracts.md)，
模块归属见 [code-map.md](code-map.md)，服务拓扑见
[four-service-architecture.md](four-service-architecture.md)。

| 资源 | 生产者 | 所有权与实施 | 8900 访问路径 |
| --- | --- | --- | --- |
| 共享 `qed_domain`、`qed_course` | QED-Tracker 与获准的领域探索流程 | 三项目共享；Tracker ORM 建表，根总设计管形状 | 优先 HTTP 8901；既有共享表降级读写仅限明确白名单 |
| 共享 `qed_knowledge_point` | 8900 人工登记与 Axiom-Flow HTTP 提升 | 共享主表；根侧维护学习投影与提升 | 根服务直接读写；AF 工作区数据只经 HTTP 拉取 |
| 共享 `qed_llm_calls` | 8900、8901 的生产调用与 AF 生产经 8900 记账 | 共享审计；根侧维护建表与生产账 | 8900 统一生产写入；8901 local 可直写；AF 本地写器仅隔离测试与历史兼容；8900 提供查询 API |
| 根私有 `qe_*` | 8900 学习与练习服务 | QED-Engine 私有；根侧建表与迁移 | 8900 直接访问；子项目与浏览器不直连 |
| QED-Tracker 私有 `qt_*` | QED-Tracker | QED-Tracker 私有；Tracker ORM 与 schema 实施 | **仅 HTTP 8901，不直连** |
| Axiom-Flow 私有 `af_*` | Axiom-Flow | Axiom-Flow 私有；AF 迁移实施 | **仅 HTTP 8902，不直连** |
| `dataset/raw/` | QED-Tracker | Tracker 拥有的原始资料区 | 8900 仅按业务与路径守卫读取；浏览器经 8900 |
| `dataset/parsed/` | Axiom-Flow | AF 拥有的解析产物区 | 8900 仅按业务与路径守卫读取；浏览器经 8900 |
| 根 `.env` 与运行密钥 | 本机部署者 | QED-Engine 运行配置 | 仅后端进程读取，不下发、不版本化 |

向量数据库当前没有已实现的存储、索引或运行时组件；RAG 的接入须另行设计并确认，不改变
现有表族与访问边界。

## 验证与维护

### 自动门禁

在根仓库执行，命令以[开发指南](../guides/development.md)为准：

```bash
conda run -n QED_env python -m pytest tests -q
conda run -n QED_env python -m pytest tests/contract -q
conda run -n QED_env python -m ruff check backend tests
```

默认测试不访问公网、不要求 API key、不调用外部模型、不写运行数据库或 `dataset/`。HTTP
transport 与学习存储必须可注入；契约测试验证源码、文档与映射，不加载生产应用。

### 联调与浏览器验收

- 从 8903 逐页确认浏览器网络请求只指向 8900，不出现 8901/8902/MySQL 直连或密钥下发。
- 验证四服务启停、8900 自身重启、日志/GPU/模型状态与 MySQL 即时探测的真实反馈。
- 验证 8901/8902 离线时相关分区降级；验证已提升课程与知识点在 Axiom-Flow 离线时仍可学习。
- 验证学习、练习与知识点提升的读写权限和错误语义；外部依赖不可用时不得返回伪装成功。

### 维护约束

运行代码、[api-contracts.md](api-contracts.md)、[database-design.md](database-design.md) 与
[code-map.md](code-map.md) 必须同批维护。表族实施与迁移仍归各仓库；生产数据库变更须经人工
窗口。跨仓契约变化在根仓库协调验收，子项目门禁仍在各自仓库执行。
