# 三项目四服务总体架构

设计状态：Accepted
实现状态：In Progress
最后更新：2026-11-27
确认状态：已确认
关联代码：`web-ui/`、backend/qed_engine/、`QED-Tracker/src/qed_tracker/`、`Axiom-Flow/src/axiom_flow/`；逐文件模块映射见 [code-map.md](code-map.md)
关联测试：`tests/contract/test_architecture_documents.py`、三项目各自服务与文档契约测试
关联 ADR：[ADR 0002](../history/adr/v0.1/0002-frontend-and-port-centralization.md)、[ADR 0003](../history/adr/v0.1/0003-shared-qed-database-independence.md)、[ADR 0005](../history/adr/v0.1/0005-control-center-service-hosting.md)、[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)、[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)、[ADR 0033](../adr/0033-management-components-model-spend-and-rag-boundary.md)、[ADR 0035](../adr/0035-unified-sixteen-table-database-design.md)

## 定位与开发模型

QED-Engine 是长期演进的**个人图书馆**系统，当前以高等数学学习起步，个人核心领域为数学与计算机科学（AI 方向）。资料覆盖教材、习题集、论文、博客与官方文档；产品仍处探索阶段，形态随真实学习需求演进。

系统由三个独立 git 仓库、四个服务组成：

- **QED-Engine 根仓库**：8900 后端与 8903 前端，承担总体设计、任务编排、跨仓契约、联调与验收。
- **QED-Tracker 子仓库**：8901 资源获取与整理服务。
- **Axiom-Flow 子仓库**：8902 文档解析与知识点梳理服务。

“QED-Engine 总体开发”指根仓库统一产品方向、总体架构和跨仓验收，不改变各仓库对代码、服务、git、专用表族实施与专用门禁的所有权。根仓库不包含子项目代码，也不得把总体协调权等同于直接修改子项目实现。

产品按三个中心呈现，三者是同一系统的用户视图，不是新增服务：

| 中心 | 用户目标 | 当前承载 |
| --- | --- | --- |
| 学习中心 | 探索课程与知识结构、学习教材、完成练习与复习 | 8903 学习页面，业务由 8900 裁定 |
| 管理中心 | 整理资料、下载登记、解析对照、知识点复核 | 8903 管理页面，经 8900 适配 8901/8902 |
| 控制中心 | 管理配置、服务、模型与数据库状态 | 8903 控制台，经 8900 控制域执行 |

## 系统结构

```mermaid
flowchart LR
    subgraph ROOT[QED-Engine 根仓库]
        FE["QED-Engine 前端<br/>学习中心 + 管理中心 + 控制中心 8903"]
        BE["QED-Engine 后端<br/>控制域 + 数据域 + 根业务域 8900"]
    end
    subgraph TRACKER[QED-Tracker 子仓库]
        QT["QED-Tracker<br/>资源获取与整理 8901"]
    end
    subgraph AF[Axiom-Flow 子仓库]
        AX["Axiom-Flow<br/>解析与知识点梳理 8902"]
    end
    MODEL["本地模型运行时<br/>8900 管生命周期；8902 直连解析"]
    DB[("MySQL<br/>qed / qed_test")]
    RAW[("dataset/raw<br/>Tracker 拥有")]
    PARSED[("dataset/parsed<br/>Axiom-Flow 拥有")]

    FE -->|"唯一业务入口"| BE
    BE -->|"HTTP 数据适配"| QT
    BE -->|"HTTP 数据适配"| AX
    BE -->|"服务托管与探测"| QT
    BE -->|"服务托管与探测"| AX
    BE -->|"模型生命周期"| MODEL
    BE -->|"共享表 + 根私有表"| DB
    QT -->|"私有表 + 受托共享表"| DB
    AX -->|"私有表 + 只读共享坐标"| DB
    AX -->|"引擎适配器直连"| MODEL
    QT --> RAW
    AX --> PARSED
    BE -->|"授权文件与图片端点"| RAW
    BE -->|"授权文件与图片端点"| PARSED
```

| 服务 | 端口 | 运行时职责 | 服务架构 |
| --- | --- | --- | --- |
| QED-Engine 前端 | 8903 | SPA、页面流程、状态呈现与静态托管；不提供业务 API | [frontend-architecture.md](frontend-architecture.md) |
| QED-Engine 后端 | 8900 | 配置、密钥状态、服务托管、监控诊断、模型生命周期、LLM 网关、子项目数据适配与根业务编排 | [backend-architecture.md](backend-architecture.md) |
| QED-Tracker | 8901 | 候选发现、检索计划、匹配评估、确定性下载、校验、登记与资源整理 | `QED-Tracker/docs/architecture/system-overview.md` |
| Axiom-Flow | 8902 | ingest、OCR/解析、归一化、版本产物、质量审阅、人工编辑与知识点梳理 | `Axiom-Flow/docs/architecture/overview.md` |

浏览器只访问 8900，不直连 8901、8902、MySQL 或模型服务。8900 对 `qt_*`、`af_*` 一律经 HTTP 消费，不直连这两族表。解析流量由 Axiom-Flow 引擎适配器直连模型运行时；8900 只管理其生命周期、健康与可用状态。

## 服务职责与资源所有权

| 资源 | 所有者与实施方 | 消费边界 |
| --- | --- | --- |
| 共享 `qed_domain`、`qed_course` | QED-Engine 所有；QED-Tracker 受托物理建表并维护行数据 | 8900 优先经 8901；明确的离线降级白名单可直写 |
| 共享 `qed_knowledge_point` | QED-Engine 所有；根侧维护主表与提升腿 | 8900 直接读写；8901 按共享契约消费；8902 读坐标，并仅按显式 `chapter_kp_id` 做课程级窄写 |
| 共享 `qed_llm_calls` | 三项目共享审计；根侧维护建表 | 生产调用账由 8900 统一写；8901 local 直写；8902 生产经 8900，本地写器仅用于隔离测试与历史兼容验证 |
| 根私有 `qe_learning`、`qe_question`、`qe_attempt` | QED-Engine 所有；根侧建表与维护 | 仅 8900 直接访问，8903 经 8900 |
| Tracker 私有 `qt_*` 五表 | QED-Tracker 所有；Tracker ORM 与 schema 建面 | 8900 仅经 8901 HTTP，8903 再经 8900 |
| Axiom-Flow 私有 `af_*` 四表 | Axiom-Flow 所有；Alembic 迁移实施 | 8900 仅经 8902 HTTP，8903 再经 8900 |
| `dataset/raw/` | QED-Tracker | 下载、校验与原子提升归 Tracker；其他服务按授权只读 |
| `dataset/parsed/` | Axiom-Flow | 解析产物与版本布局归 AF；8900 按路径守卫读取 |
| 根 `.env` 与运行密钥 | 本机部署者与 8900 运行时 | 仅后端进程使用，不下发、不进入日志/异常/响应、不版本化 |
| 模型运行时 | 8900 控制域管理生命周期 | 8902 解析直连；模型调用与支出遵守用户确认边界 |

全库 16 张表的列级设计、索引、约束与展示 DDL 以 [database-design.md](database-design.md) 为唯一正本。建表面仍按所有权分布：Tracker ORM 建 `qed_domain`/`qed_course` 与 `qt_*`，根侧代码建两张共享表与三张根私有表，Axiom-Flow Alembic 建 `af_*`。正本集中不转移实施所有权，也不授权自动迁移。

向量数据库当前没有已实现的存储、索引或运行时组件。向量写入、索引、召回与 RAG 编排归 8900 后续能力，须另行设计确认，不改变现有表族和访问边界。

## 数据流与共享资源

| 数据主线 | 生产者 | 正本落点 | 下游消费 |
| --- | --- | --- | --- |
| 资源发现、下载与登记 | 8901 | `qt_*` 与 `dataset/raw/` | 8900 管理面；8902 ingest |
| 文档 ingest、解析与版本产物 | 8902 | `af_books`、`af_operations`、`af_pages` 与 `dataset/parsed/` | 8900 解析管理、原文与图片读取 |
| 知识点梳理 | 8902 | `af_kp` 与长文文件 | 8900 经 HTTP 单向拉取在册节点 |
| 共享知识体系 | 8900 | `qed_knowledge_point` 的书目层与课程层 | 8903 知识探索与学习；AF 离线后仍可读取已提升内容 |
| 学习、练习与复习 | 8900 | `qe_learning`、`qe_question`、`qe_attempt` | 8903 学习中心；进度与判分由服务端裁定 |
| 模型调用审计 | 三项目调用方 | `qed_llm_calls` | 8900 检索、审核与诊断面 |

跨项目引用使用稳定 ID、来源锚点与必要标签快照，不复制对方整行事实。`af_kp` 是梳理工作区正本；提升腿镜像人工确认结果且只升不降，机器不产生人工驳回。解析版本换代不抹掉共享主表中的已提升学习资产。

共享 `dataset/` 按目录所有权隔离，不隐式扫描、移动或删除用户资料。文件读取只接受数据根内相对路径并做越界检查；数据库保存元数据与文件指针，PDF 与解析正文保存在文件系统。`meta/` JSON 不再作为资源、任务或报告的事实源。

运行时接口形状见 [api-contracts.md](api-contracts.md)，跨项目契约见 `docs/design/cross-project-contracts.md`，模块定位见 [code-map.md](code-map.md)。这些文档承接契约与映射，不在架构正文重复维护端点或字段清单。

## 独立性与失败降级

| 故障或离线对象 | 必须保持可用 | 明确降级 |
| --- | --- | --- |
| 8901 离线 | 8903 前端、8900 配置/监控/学习、8902 独立解析 | Tracker 数据区显示离线或错误；不回退为虚构资源事实 |
| 8902 离线 | 8903 前端、8900 配置/监控、已提升课程与知识点学习 | 解析与梳理区显示离线；原文/图片不可用时显式提示 |
| 8900 离线 | 8901/8902 用本地默认配置独立运行 | 8903 显示全局错误与本地兜底，不伪造业务成功 |
| MySQL 不可用 | 静态前端、健康探测、不依赖数据库的诊断 | 依赖数据库的端点显式报错；不回退到 JSON 岛 |
| 模型运行时不可用 | 资源管理、已登记数据展示、非模型学习操作 | 模型操作与解析调用显式失败；不静默更换付费渠道 |
| 单页或单组件请求失败 | 同页无关分区与全局导航 | 失败限制在所属分区，提供重试，不升级为整页白屏 |

三个项目独立开发、独立部署、独立升级，不共享 Python 包或代码仓库。共享 MySQL 实例与 `dataset/` 是明确例外：前者以命名空间和 HTTP 边界隔离表族，后者以目录所有权和路径守卫隔离写入。

服务托管采用黑盒生命周期脚本，状态由端口预检与健康请求共同判定。外部依赖不可达不阻塞 8900 应用启动；运行错误由所属端点映射，单组件失败不伪装成整体健康。

## 改动归属与跨仓交付

| 改动对象 | 实施所有者 | 根仓库职责 |
| --- | --- | --- |
| 8903 页面、交互、状态与视觉 | QED-Engine 根仓库 | 产品方向、总体验收与前端门禁 |
| 8900 三域、LLM 网关、服务托管、根业务 | QED-Engine 根仓库 | 模块映射、API/数据库契约与根侧测试 |
| 发现、下载、校验、登记与 `qt_*` | QED-Tracker | 消费契约、跨仓联调与根侧验收 |
| ingest、OCR、解析产物、编辑与 `af_*` | Axiom-Flow | 消费契约、跨仓联调与根侧验收 |
| 模型生命周期与探针 | 8900 控制域 | 与 AF 解析直连边界保持一致 |
| 解析引擎适配与模型调用 | Axiom-Flow | 只协调契约，不接管实现 |
| 共享表形状与跨项目 API 语义 | 表/API 所有权方，根统一登记 | 先文档、后实现、跨仓验收 |
| 生产 `qed` 库 DDL | 人工窗口 | 提供命令与核验判据，不自动执行 |

跨仓变更按“需求与裁决落文档 → 所有权方实施 → 子项目门禁 → 根侧联调验收”交付。根仓库可协调子项目文档与契约，但不隐式修改子项目源码、不执行其 git。表族实施所有权、建表面和 HTTP 边界不因总体开发或数据库正本集中而改变。

破坏性 schema 变更、生产库变更、共享契约变更和端口/目录布局变更先完成相应治理流程。生产备份、ALTER、数据搬迁与回填由人工窗口执行；测试库通过不等于生产已同步。

## 验证与维护

| 验证面 | 执行方 | 最低判据 |
| --- | --- | --- |
| 根服务与文档契约 | QED-Engine | `tests/`、`tests/contract/`、ruff 与代码-文档映射通过 |
| 前端功能与类型 | QED-Engine | `web-ui/` 构建、单测、类型检查通过 |
| 前端真实浏览器 | QED-Engine | 8903  golden path、空态/错误态/窄屏与 Network 只指向 8900 |
| Tracker 服务与文档 | QED-Tracker | 其 API、仓储、schema、模型边界与文档契约通过 |
| Axiom-Flow 服务与迁移 | Axiom-Flow | 其解析、版本、梳理、迁移与文档契约通过 |
| 跨仓联调 | 根统一组织 | 单服务态与合并态矩阵、离线降级、数据提升与文件边界实测 |
| 生产数据库 | 人工窗口 | 备份、执行、列形状/行数核验与端点冒烟留证 |

架构文档只写稳定边界与维护规则，不记录逐轮过程和临时读数。服务实现、API 契约、数据库总设计、code-map 与对应测试必须同批维护；变更完成后更新本文件的服务拓扑、资源所有权或降级规则，并由各仓库运行自己的门禁。
