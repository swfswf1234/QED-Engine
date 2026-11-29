# 数据库总设计（三项目共享 `qed` 库）

设计状态：Accepted
关联文档：[API 契约](api-contracts.md)、[代码映射](code-map.md)、[跨项目契约](../design/cross-project-contracts.md)、[数据目录约定](../design/dataset-conventions.md)、[存储规范](../standards/storage-conventions.md)、[代码规范](../standards/code-standards.md)、[项目配置](../design/project-configuration.md)

> 本文件是三个项目共用的 MySQL 库（业务库 `qed`、工作库 `qed_test`）的**数据库总设计正本**：
> 全库 16 张表的清单与所有权、命名空间与访问拓扑、跨族数据主线、关系视图、读写矩阵、逐列定义、
> 索引与约束、展示 DDL，以及表族实施与同步契约。`qt_*`／`af_*` 的列级设计同样以本文为准；子项目
> 数据库文档只说明建表面、迁移机制与实现镜像。库内差异、执行结果与裁决过程不进入本文。

## 一、前言

三个项目（QED-Engine 8900／QED-Tracker 8901／Axiom-Flow 8902）共用同一个 MySQL 实例与同一个库
（业务库 `qed`、工作库 `qed_test`），这是「三项目独立性铁律」的唯一明确例外：课程与知识体系是共享
资产，一次登记、三处消费。共享的收益是主数据只维护一份，共享的风险是同一张表在四处被各自描述。
本文的存在理由就是消除后者——**全库表形状只在一处定义**，代码、迁移与接口契约都指回这里。

数据分层是本项目的第一性约束：**dataset 只放资料**（原始 PDF 与解析产物），**元数据默认进数据库**
——登记、状态、进度、评价、课程体系、任务与调用账一律入库，`meta/` JSON 文件不再是事实源。数据库
因此不是某个服务的私事，而是三项目之间唯一持久的共享面。

全库 **16 张表**按功能域分五组（表族归属、逐表功能与结构事实源见第三章）：

| 功能域 | 承载表 |
| --- | --- |
| 课程与知识体系 | `qed_domain`、`qed_course`、`qed_knowledge_point` |
| 课程学习 | `qe_learning` |
| 课后练习与复习 | `qe_question`、`qe_attempt` |
| 书目与下载 | `qt_knowledge`、`qt_books`、`qt_sources`、`qt_tasks`、`qt_selections` |
| 解析产物与知识点梳理 | `af_books`、`af_operations`、`af_pages`、`af_kp` |
| 运行账目 | `qed_llm_calls` |

功能域与用户可见功能一一对上：**知识探索**只由三张共享表承载（领域表、课程表、知识点表），
**课程学习**由 `qe_learning` 一张承载（选课与学习路径、知识点终态与质性门），**课后练习**由
`qe_question`（题库）与 `qe_attempt`（作答事实）两张承载；练习与复习的到期队列是 `qe_attempt`
流水的读时重放，不另立调度表。知识点的生成与梳理工作区在 Axiom-Flow（`af_kp`），根侧只留
「拉取在册知识点 → 写共享主表」一条提升面，人的背书位由提升腿按 `af_kp.confirmed` 镜像进
`confirm_state`。

本文**负责**的粒度：全库 16 表的表清单与表族归属、列名与列序、SQL 类型与宽度、可空性与默认值
语义、列注释与表注释、索引与约束，以及每表的建表语句——改动其中任一项即须同批改本文。本文**不
负责**迁移执行编排、运行时连接配置与凭据、数据搬迁与回填脚本、端点契约与错误码、业务状态机与
终态写点矩阵、文件与目录布局：这些各有事实源，规范细则与指针统一落在第六章（表族实施与同步）
与第七章（变更与运维）。三条硬边界恒定：8903 前端不直连数据库、一律经 8900 API；列级设计正本
集中不改变表族实施所有权与 HTTP 边界；生产 `qed` 库的 DDL 执行属人工窗口，本文不安排执行。

## 二、遵循的规则

下列十二条是全库恒定约束，正文各处只引编号不复述；每条的机械守护见第八章，执行细则见第七章。

| 编号 | 规则 | 内容 |
| --- | --- | --- |
| R1 | 前缀即所有权 | `qed_*` 共享、`qe_*` 根私有、`qt_*` QED-Tracker、`af_*` Axiom-Flow；表族顺序即变更权重顺序 |
| R2 | 命名空间互不直连 | 8900 对 `qt_*`/`af_*` 一律走 HTTP；8901/8902 不读根私有表；共享 `qed_*` 按已确认契约读写，其中 `qed_knowledge_point` 仅开放 AF 对课程级 outline 的窄写，`qed_llm_calls` 生产账归 8900、8901 local 直写，AF 本地写器仅用于显式隔离测试 |
| R3 | 全表形状变更先经根登记 | 16 表 schema 变更均须先改本文；涉及共享表或接口语义时同批改接口契约并通知消费方，再由所有权方执行 |
| R4 | 逻辑引用不建跨命名空间外键 | 跨表族引用由应用层维护；同命名空间内允许物理外键 |
| R5 | 只引用不复制 | 领域／课程／书目／教程／解析版本一律存 `ref_id` + `label` 快照，素材 `kind` 闭集 `book`/`af_version`/`knowledge` |
| R6 | 人工位机器不写 | `retired`（题目退役）、`bookmarked`（错题收藏）、`resolved`（错题人工处置）、`learner_note` 与 `qualitative_*`（学习者自评位）只由人工置位；知识点的人工确认位＝共享主表 `confirm_state`（三值闭集），人工通道只有直登记与 `PATCH` 置位两条，机器侧唯一允许的写法是把梳理侧 `af_kp.confirmed` 镜像过来且只升不降，`rejected` 永不由机器产生；机器若要隐藏行（合并梳理 delete）只置正交的 `hidden` 列，不动 `confirm_state` |
| R7 | `meta` 扩展槽三红线 | 只读不筛（不进 `WHERE`／不建函数索引／不参与唯一键）、不放密钥与个人信息、不放跨项目契约字段；定档后升实体列并清空对应键 |
| R8 | 主键不可变 | `domain_id`／`course_id`／`kp_id` 一经写入不得改值——下游四族按 ID 逻辑串接 |
| R9 | 存储与字符集 | `ENGINE=InnoDB`、`CHARSET=utf8mb4`；根侧 DDL 一律显式声明库默认 `COLLATE=utf8mb4_0900_ai_ci`，不声明与共享族分裂的排序规则 |
| R10 | 根侧幂等建表 | 根不引入迁移框架；DDL 常量 + `ensure_tables()` 由首个端点请求懒建，启动路径不触碰 MySQL |
| R11 | 敏感字段 | 数据库密码绝不下发到响应、日志或异常；`model_ref`／`judge_note`／`meta` 等自由文本列不得含密钥与个人信息 |
| R12 | 固定文档去过程化 | 本文正文只写事实与规则；裁决过程与证据落承载壳与提交历史，正文不留编号引用 |

## 三、全库总览

表族顺序＝**共享 `qed_*` → 根私有 `qe_*` → `af_*` → `qt_*`**（本项目自视角，前缀即所有权＝R1，
阅读顺序即变更权重）。共 **16 张表**：共享 4 + 根私有 3 + `af_*` 4 + `qt_*` 5。

| 表名 | 表类型 | 表功能与负责范围 | 备注 | 结构事实源指针 |
| --- | --- | --- | --- | --- |
| `qed_domain` | 共享 | 一个学科领域；含学习阶段顺序与领域探索门面态 | 受托建表：所有权与可执行面在 QED-Tracker | 本文五章 + `QED-Tracker/src/qed_tracker/db/models.py::QedDomain`（建表面） |
| `qed_course` | 共享 | 一门课程：阶段、先修 DAG、别名、学习顺序 | 受托建表；根侧 `exploration_stage` 在线优先经 8901 写、不可达时按白名单降级直写 | 本文五章 + `QED-Tracker/src/qed_tracker/db/models.py::QedCourse`（建表面） |
| `qed_knowledge_point` | 共享 | 一条知识点或目录节点；outline/point 两级层级，按 `plane` 分书目层与课程层 | 结构由根定义；`confirm_state` 承载人工确认位；`type` 四分类只描述 point 行，outline 行必须 NULL；`book_ref` 在书目层为行身份键、课程层写 NULL；`aliases`／`narrative_ref`／`angles` 同表承载 | 本文五章 + 可执行 DDL `backend/qed_engine/services/learn/knowledge.py` |
| `qed_llm_calls` | 共享 | 一次 LLM 调用记录：完整输入输出、耗时、成败与审核态 | 生产调用账由 8900 统一写；8901 local 直连自写；AF 本地写器仅供显式隔离测试。存在外部写方，绝不 DROP 重建 | 本文五章 + 可执行 DDL `backend/qed_engine/services/llm/call_log.py` |
| `qe_learning` | 根私有 | 学习记录单表：course 行承载选课与学习路径，kp 行承载知识点终态与质性门 | 课程无独立 ID，course 行 `target_id` 直引 `qed_course.course_id`；学习路径为 `config.kp_path` 有序数组；进度、结课态与掌握分读时重算 | 本文五章 + `backend/qed_engine/services/learn/base.py` |
| `qe_question` | 根私有 | 一道题或一张卡：题面、服务端判分依据、题源溯源与产出事实 | `expected_answer` 不进入题面响应；题源只留 `book_ref` + `source_ref`，课程名读时从共享表取；不加 `owner` | `backend/qed_engine/services/learn/practice.py` |
| `qe_attempt` | 根私有 | 一次作答事实：作答原文、判分结果与错题本工位 | 幂等唯一键 `(owner, question_id, review_date, origin)`；趋势与到期档位由全量流水重放；`resolved` 与 `bookmarked` 为人工位 | 同上 |
| `af_books` | AF 私有 | 一册已验证书：`qt_books` 只读快照、内容指纹、解析进度与生效版本指针 | 24 列；迁移链以子项目实现镜像为准 | 本文五章 + `Axiom-Flow/docs/architecture/database-design.md`（实现镜像） |
| `af_operations` | AF 私有 | 一条事件明细：解析、人工编辑、结构意图与审阅判定全量入本表 | 27 列；event 流水与 intent 当前态分列 | 本文五章 + `Axiom-Flow/docs/architecture/database-design.md`（实现镜像） |
| `af_pages` | AF 私有 | 一个解析版本一页的解析状态、质量信号与产物指针 | 12 列；`job_id='legacy'` 是根视图哨兵，不是真实版本行 | 本文五章 + `Axiom-Flow/docs/architecture/database-design.md`（实现镜像） |
| `af_kp` | AF 私有 | 一个知识点节点：梳理工作区、去重谱系与长文正文文件指针 | 23 列；根侧经 HTTP 单向拉取在册行提升进共享主表，`confirmed` 镜像为 `confirm_state` 且只升不降 | 本文五章 + `Axiom-Flow/docs/architecture/database-design.md`（实现镜像） |
| `qt_knowledge` | Tracker 私有 | 一套教程或课程延展资料归类，两态 draft→confirmed | 与共享 `qed_knowledge_point` 语义不同且无引用关系 | 本文五章 + `QED-Tracker/docs/architecture/database-design.md`（实现镜像） |
| `qt_books` | Tracker 私有 | 一个资源：选用态、持有态与下载生命周期 | 根侧经 8901 API 透传消费，不直连 | 同上 |
| `qt_sources` | Tracker 私有 | 一次下载渠道尝试，挂 `book_id`，`ok` 标达成败 | `book_id` 与 `qt_books.book_id` 的声明宽度须由所有权方对齐 | 同上 |
| `qt_tasks` | Tracker 私有 | 一个后台任务：queued→running→succeeded/failed | 任务事实源 | 同上 |
| `qt_selections` | Tracker 私有 | 一个论文选择报告 | 报告事实源 | 同上 |

## 四、整体架构

### 4.1 命名空间与访问拓扑

共享库的第一架构问题不是表怎么连，而是**谁能碰到哪张表、经什么路径**。访问只有两种通道：直连
MySQL（自己的命名空间与共享 `qed_*`）与 HTTP 透传（跨命名空间一律如此，R2）。

```mermaid
flowchart LR
    UI["8903 QED-Engine 前端"]
    ROOT["8900 QED-Engine 后端"]
    TRK["8901 QED-Tracker"]
    AF["8902 Axiom-Flow"]
    QED[("qed_* 共享四表")]
    QE[("qe_* 根私有三表")]
    QT[("qt_* Tracker 私有五表")]
    AFT[("af_* AF 私有四表")]

    UI -->|"HTTP：唯一数据入口"| ROOT
    ROOT -->|"直连：所有权＋幂等建表"| QE
    ROOT -->|"直连：结构正本＋降级直写白名单"| QED
    ROOT -.->|"HTTP 透传"| TRK
    ROOT -.->|"HTTP 透传"| AF
    TRK -->|"直连：所有权"| QT
    TRK -->|"直连：受托建表＋只读坐标＋自写调用账"| QED
    AF -->|"直连：所有权＋迁移链"| AFT
    AF -->|"直连：只读坐标＋课程级窄写；生产账经 8900"| QED
```

- **前端零直连**：8903 一列在读写矩阵里全为「–」是硬约束而非疏漏，前端唯一数据入口是 8900。
- **跨命名空间零直连**：8900 消费 `qt_*`/`af_*` 一律经 8901/8902 的 HTTP API，不读其表。
- **共享表业务写权按契约分档**：8901 可 local 直写 `qed_llm_calls`；AF 可按显式
  `chapter_kp_id` 窄写 `qed_knowledge_point` 的课程级 outline 行，生产模型调用账仍归 8900。
  两类写权均不授予自行 ALTER、DROP 或重建共享表；调用账因存在外部写方而绝不 DROP 重建
  （4.5 审计账目、7.3 例外档）。
- **受托建表不改正本归属**：`qed_domain`/`qed_course` 的物理建表面在 8901，结构正本在本文；
  8900 对这两张表另有离线降级直写的逐列白名单（见 4.4）。
- **服务不在线不等于库不可用**：8901/8902 未启动时，8900 仍直连共享表与根私有表正常工作，
  只有跨命名空间的数据面转为空态或降级。

### 4.2 跨族数据主线

三项目的业务链在库内是一条**单向血缘**：书目获取 → 解析成版本 → 知识体系 → 学习课程 → 练习复习，
调用账贯穿全程。每一跳只带 ID 与 label 快照、不复制对方列（R5），因此任何一族重建都不碎下游；
这也是主键不可变（R8）与解析产物按 `job_id` 版本作用域存在的原因。

| 阶段 | 写入表 | 交给下游的引用键 | 只引用不复制的表现 |
| --- | --- | --- | --- |
| 发现与下载（8901） | `qt_knowledge`、`qt_books`、`qt_sources` | `qt_books.book_id`（`verified` 态才算可解析书目） | 渠道尝试与任务各自留痕，不改书目主行语义 |
| 解析与梳理（8902） | `af_books`、`af_operations`、`af_pages`、`af_kp` | `af_books.book_id` 同源快照 ＋ `job_id` 版本作用域 ＋ `af_kp.node_id` | `af_books` 只存 `qt_books` 的只读快照，不回写对方；长文正文落文件、表内只存指针 |
| 知识体系（8900＋AF 课程级窄写） | `qed_knowledge_point`（outline/point 单表两级，**书目层与课程层两条承载面**） | `kp_id`；书目层行身份另由 `book_ref`＋`from_detail_id` 承担，课程层来源书只由行内 `anchors[].ref_id`／`source_ref.ref_id` 承载 | 8900 单向拉取对方在册知识点（驳回行与习题行不入），**分两条腿落笔**：书目层按每本教材一份目录、按 `(course_id, book_ref, from_detail_id)` 幂等 upsert，学习面按书读这一层（AF 离线可用）；课程层按课程级归并一次后写入（同一物多本覆盖合为一行，异写法进 `aliases`、各本页窗进 `anchors`、知识点间关系进 `meta.relations`），知识探索只读这一层；AF 另按显式 `chapter_kp_id` 更新课程级 outline 的 `summary`/`narrative_ref`/`meta`/`updated_at`，不扩成主表通用写权；解析版本换代不碎任一层 |
| 课程学习与课后练习（8900） | `qe_learning`、`qe_question`、`qe_attempt` | `target_id`（course 行＝`qed_course.course_id`、kp 行＝`kp_id`）与 `question_id` | 题面只存 `book_ref` ＋ `source_ref{page,block_indexes}`，不存书目列；学习记录只存 `target_id`，不存课程名与知识点名快照 |
| 全程账目（三项目） | `qed_llm_calls` | 无入向引用（`service`/`task`/`step` 自描述） | 独立审计账，只追加不改写 |

血缘仍是单向，且**跨界引用键只有两个**（`course_id`、`kp_id`）：知识点梳理与长文正文的正本在
Axiom-Flow（`af_kp` + 数据根 `parsed/**` 文件），根侧经 HTTP 单向拉取在册行写入共享主表；课程级章腿
另由 AF 按显式 `chapter_kp_id` 更新既有 outline 行，不改写书目层或任意 point 行。`narrative_ref`
是指针而非正文（不入列内容、不入 `meta`）；间隔复习不是独立一跳，而是 `qe_attempt` 流水的读时重放。

### 4.3 关系视图

连线＝**逻辑引用**（应用层维护，跨命名空间不建外键；同命名空间内允许物理外键，如
`qt_sources`→`qt_books`）。按正本域与他项目域分两图，避免 16 节点单图不可读。

**图 A：共享表与根私有表（七表）**

```mermaid
erDiagram
    qed_domain ||--o{ qed_course : "domain_id"
    qed_domain ||--o{ qed_knowledge_point : "domain_id 坐标"
    qed_course ||--o{ qed_knowledge_point : "course_id 坐标"
    qed_course ||--o{ qe_learning : "course 行 target_id 直引"
    qed_knowledge_point ||--o{ qe_learning : "kp 行 target_id 直引"
    qe_learning |o--o{ qe_learning : "course 行 config.kp_path 指向同表 kp 行"
    qed_knowledge_point ||--o{ qe_question : "kp_id 归档"
    qe_question ||--o{ qe_attempt : "question_id"
    qe_learning {
        varchar target_kind "闭集 course 与 kp：单表继承"
        varchar target_id "直引共享表主键，不存名称快照"
    }
    qed_knowledge_point {
        varchar kp_id PK "outline 与 point 两类行"
    }
    qed_llm_calls {
        bigint id PK "8900 生产账＋8901 local 直写，无入向引用"
    }
```

- **一条自引用边**：course 行的 `config.kp_path` 指向同表 kp 行的 `target_id`——学习路径顺序是
  JSON 数组而非树表，故不建独立节点表。
- `qe_attempt` 与 `qed_knowledge_point` 之间**不画边**：到期队列按 `qe_question.kp_id` 二跳投影，
  作答事实只认 `question_id`（同一关系不在两处承载）。
- 知识点候选与梳理工作区不入本图：其正本在 Axiom-Flow `af_kp`（图 B），根侧经 HTTP 拉取在册行
  写入 `qed_knowledge_point`，AF 另有课程级 outline 窄写腿；跨族边不画进正本域图。

**图 B：Tracker 与 Axiom-Flow 私有表（九表）与跨界引用**

```mermaid
erDiagram
    qed_course ||--o{ qt_knowledge : "course_id"
    qed_course ||--o{ qt_books : "course_id"
    qt_knowledge }o--o{ qt_books : "教程 refs 承载归属"
    qt_books ||--o{ qt_sources : "book_id 物理外键"
    qt_books ||--o| af_books : "verified 书目同源只读快照"
    qe_question }o--o| qt_books : "book_ref 来源书"
    af_books ||--o{ af_operations : "book_id 全量事件流"
    af_books ||--o{ af_pages : "book_id × job_id 版本作用域"
    af_books ||--o{ af_kp : "book_id 梳理作用域"
    af_kp }o--o| af_kp : "parent_id 层级"
    af_operations }o--o| af_pages : "book × job × page_no"
    qt_tasks {
        varchar task_id PK "8901 后台任务，独立无入向引用"
    }
    qt_selections {
        varchar report_id PK "论文选择报告，独立无入向引用"
    }
```

- `qed_course → qed_domain` 的先修 DAG 存在 `prerequisites` JSON 里，图中不展开。
- `qe_learning` 对 `qed_*` 的引用是**直引主键**（`target_id`），不是快照——课程名与知识点名读时
  从共享表取，对方改值即自然生效（R5「只引用不复制」在本族取最严的一档）。
- 跨界边只有四条：课程坐标两条（`qt_knowledge`/`qt_books`）、书目同源一条（`af_books`）、
  题源书一条（`qe_question.book_ref`）——共享库的耦合面刻意压到最窄。
- 全图只表达表间逻辑引用；列级关系明细与单行语义见第五章各表小节。

### 4.4 读写矩阵

R＝可读，W＝可写，–＝不直连（经对应服务 HTTP API 消费）。`af_*` 与 `qt_*` 按表族合并行，
其表数与总览一致（16 表全覆盖）；两族逐列设计已在本文五章展开。降级直写的逐列白名单与终态
写点事实源：[downloads-flow.md](../design/downloads-flow.md) §5.2/§5.4。

| 段 | 表 | 8903 前端 | 8901 QED-Tracker | 8902 Axiom-Flow | 8900 QED-Engine |
| --- | --- | --- | --- | --- | --- |
| 共享 | `qed_domain` | –（经 8900） | R/W（受托建表方，形状事实源） | R | R + 离线降级直写（白名单：`description`/`stages`/`exploration_stage`/`explore_pending`；禁 `level`/`scope`/`classic_tracks`/`path_results`/`meta`） |
| 共享 | `qed_course` | –（经 8900） | R/W（同上） | R | R + 离线降级直写（白名单：`stage`/`sort_order`/`description`/`aliases`/`exploration_stage`——本列在线优先经 8901 `PATCH /courses` 写、仅降级时直写；`explore_pending` 无直写腿（8900 只可经 8901 `PATCH /courses` 在线写本列，不可达即不落库，见 [downloads-flow.md](../design/downloads-flow.md) §5.4）；禁 `track`/`related_targets`/`meta`；值域按课程 5 态分档校验，见 [downloads-flow.md](../design/downloads-flow.md) §5.2） |
| 共享 | `qed_knowledge_point` | –（经 8900） | R（共享表结构契约） | R＋课程级窄写（仅显式 `chapter_kp_id` 的课程级 outline：`summary`/`narrative_ref`/`meta`/`updated_at`） | R/W（结构定义方 + 知识点登记、提升、检索与审核端点） |
| 共享 | `qed_llm_calls` | –（经 8900） | R/W（local 直连自写） | R＋显式隔离测试 local 写（生产账由 8900 统一写） | R/W（生产账统一写 + 建表维护 + 检索与审核端点） |
| 根私有 | `qe_learning` | –（经 8900 `/api/v1/learn/*`） | –（不读） | –（不读） | R/W（所有权，根侧幂等建表） |
| 根私有 | `qe_question` / `qe_attempt` | –（经 8900 `/api/v1/learn/*`） | –（不读） | –（不读） | R/W（同上） |
| af_* | `af_books` / `af_operations` / `af_pages` / `af_kp` | –（经 8900） | – | R/W（所有权，迁移链维护） | –（经 8902 API 透传，R2；`GET /books/{book_id}/file` 只读 `file_path` 指向的 PDF 本体） |
| qt_* | `qt_knowledge` / `qt_books` / `qt_sources` / `qt_tasks` / `qt_selections` | –（经 8900） | R/W（所有权） | – | –（经 8901 API 透传，R2） |

- **`meta` 扩展槽只由该表既有写方写**：`qed_domain`/`qed_course` 归 8901（8900 降级直写白名单
  不含本列）；`qed_knowledge_point` 的主体写权归 8900，AF 课程级窄写腿只写既有 `chapter_text` 完成
  记录所在 `meta`；`qed_llm_calls` 生产账归 8900，8901 与 AF 隔离测试写器按其各自实现写入。读方
  一律按「键可能不存在」处理。
- 根私有族现居共享库但仅根一侧读写，是命名空间的**反向例外**；前缀 `qe_*` 即为其收口（R1）。
- **一条读文件腿**：8900 按主表 `narrative_ref` 读数据根 `parsed/**` 下的长文正文并经
  `/api/v1/learn/knowledge-points/{kp_id}/narrative` 下发。路径双闸（拒绝绝对路径、拒绝越数据根、
  只允许 `parsed/` 前缀）与 Axiom-Flow 侧同形；该腿**只读、不经 8902**，故独立性铁律不破
  （8902 离线时指针悬空按可见降级处理，不静默改写）。
- 表数增减不改「谁能碰哪张表」：读写矩阵按表族与所有权成文，与本族内合并几张无关。

### 4.5 表角色分类

角色决定这张表能怎么改：第七章的重建档位、备份要求与变更顺序都按本表归属。

| 角色 | 判据 | 表 | 架构后果 |
| --- | --- | --- | --- |
| 主数据 | 一处登记、多处消费，改动即波及全链 | `qed_domain`、`qed_course`、`qed_knowledge_point`、`qe_learning`、`qt_knowledge`、`qt_books` | 主键不可变（R8）；共享主数据变更走 7.1 首行顺序，根私有主数据走次行（本文与代码 DDL 同批） |
| 版本化产物 | 一行属一个解析版本或一次出题批次，换代不抹旧行 | `af_books`、`af_pages`、`qe_question` | 按 `job_id`／批次作用域读写；`qe_question` 取 `retired` 软删位；再生昂贵，属备份确认档 |
| 候选与待选池 | 机器写、人可驳回；在册且未被驳回即提升 | `af_kp` | 确认位在本池（R6），提升时镜像进主表 `confirm_state`（只升不降，机器不写 `rejected`）；设计正本在本文，实施归 AF，根侧经 HTTP 拉取在册行，AF 课程级章腿仅另窄写共享主表的既有 outline 行 |
| 事务事实 | 一行＝一次已发生的事件，全量保留不合并 | `qe_attempt`、`af_operations`、`qt_sources`、`qt_tasks`、`qt_selections` | 只追加不改写；判分由服务端写入，不信任客户端 |
| 审计账目 | 有外部写方的历史账 | `qed_llm_calls` | **绝不 DROP 重建**，只做追加式 ALTER |

- **`qe_learning` 是单表继承的跨角色例外**：course 行属主数据（`target_id` 即共享 `course_id`），
  kp 行属学习者终态事实（含 `learner_note` 等人工位，R6）。角色按 `target_kind` 分档判定，但
  **重建档位取两者中较严的一档**（备份确认档，见 7.3），不因 course 行可低成本再生而降档。
- **调度态整类在本库退出**：可重算的派生态一律不再持久化，到期队列与掌握门读 `qe_attempt`
  流水重放；进度与错题本不落列。
- `af_operations` 是 AF 侧的单表事件流（解析、编辑、结构意图与审阅判定同表），按事务事实对待。

## 五、详细设计（全库 16 表）

每表四件套＝**用途 → 涉及模块 → 字段明细 → 建表语句**（必要时加注释段）。五张根侧代码持有
DDL 的表（`qed_knowledge_point`、`qed_llm_calls`、`qe_learning`、`qe_question`、`qe_attempt`），
其建表语句与代码渲染结果**逐字对齐**（列名、列序、类型、注释、索引、表尾存储子句），
改动任一侧即契约红。其余 11 表的语句是 ORM 与完整迁移链派生的**等价展示 DDL**，守护比对列名·
列序·类型·可空性；默认值、索引、外键与注释仍须按各建表面人工核对。Tracker 应用层 `default=`
不写成数据库默认值；Axiom-Flow 的 `server_default` 按 base 与完整迁移链合并后的形状展示。

**共享 `qed_*` 四表**

### qed_domain（领域表）

**用途**：一行＝一个学科领域；领域标识采用 `math`，同一结构支持扩展。承载课程体系的第一层，同时是领域探索
门面的读模型载体：`exploration_stage` + `explore_pending` 两列构成「未开始→探索中→待确认→已生成→
已完成／失败」的对外状态，`stages` 定义该领域的学习阶段四档，被 `qed_course.stage` 的值域引用。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QedDomain`（形状与建表面）、
`backend/qed_engine/services/shared_tables.py`（根侧只读 SELECT + 离线降级直写白名单）、
`backend/qed_engine/api/domain_explore.py` + `services/explore_sessions.py`（探索门面写点）、
`backend/qed_engine/api/tracker.py`（`/api/v1/domains` 透传）、8902 只读消费。状态机与写点矩阵
事实源＝[downloads-flow.md](../design/downloads-flow.md) §5.2/§5.4。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `domain_id` | VARCHAR(64) | PK | NOT NULL | 领域标识（主键，创建后不可改值） | R8；设计宽度 64 |
| `name` | VARCHAR(100) | – | NOT NULL | 领域名称 | 下游 label 快照的来源 |
| `description` | TEXT | – | NOT NULL | 学科介绍 | 8900 离线降级直写白名单列 |
| `level` | VARCHAR(50) | – | NOT NULL，默认 `""`（应用层） | 默认学习层级（如 本科） | 列名与注释共同约束字段契约，列名保持稳定 |
| `scope` | TEXT | – | NOT NULL，默认 `""`（应用层） | 学科知识边界描述（可为空字符串） | 学科边界契约；8900 禁写列 |
| `exploration_stage` | VARCHAR(20) | – | NOT NULL，默认 `未开始`（应用层） | 流程状态 | 领域 **6 态**（含领域专用的「已生成」）；枚举与写点见 downloads-flow.md |
| `classic_tracks` | JSON | – | NOT NULL，默认 `[]`（应用层） | 课程方向 | 8900 禁写列 |
| `stages` | JSON | – | NOT NULL | 学习阶段顺序 | `qed_course.stage` 的值域来源（四档：基础/主干/分支/前沿） |
| `path_results` | JSON | – | 可空 | 学习流程 | 8900 禁写列；字段生命周期由所有权方契约确定 |
| `explore_pending` | JSON | – | 可空 | 探索待确认载荷 | 8900 离线降级直写白名单列 |
| `meta` | JSON | – | 可空 | 扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键 | R7；写方仅 8901 |
| `created_by` | VARCHAR(16) | – | NOT NULL，默认 `""`（应用层） | 创建人 | 服务标识口径，非人名 |
| `updated_by` | VARCHAR(16) | – | NOT NULL，默认 `""`（应用层） | 最后更新人 | 同上 |
| `created_at` | DATETIME | – | NOT NULL | 创建时间 | UTC |
| `updated_at` | DATETIME | – | NOT NULL | 更新时间 | UTC |

**建表语句**（等价展示 DDL；可执行面＝对方 `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qed_domain (
  domain_id VARCHAR(64) NOT NULL COMMENT '领域标识（主键，创建后不可改值）',
  name VARCHAR(100) NOT NULL COMMENT '领域名称',
  description TEXT NOT NULL COMMENT '学科介绍',
  level VARCHAR(50) NOT NULL COMMENT '默认学习层级（如 本科）',
  scope TEXT NOT NULL COMMENT '学科知识边界描述（可为空字符串）',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  classic_tracks JSON NOT NULL COMMENT '课程方向',
  stages JSON NOT NULL COMMENT '学习阶段顺序',
  path_results JSON COMMENT '学习流程',
  explore_pending JSON COMMENT '探索待确认载荷',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### qed_course（课程表）

**用途**：一行＝一门课程。承载课程体系第二层：`domain_id` 归属、`sort_order` 学习顺序、
`prerequisites` 先修数组（DAG）、`stage` 阶段档位、`aliases` 别名。。
课程探索是**单步单轮**：报告生成即进入待确认，确认后已完成，因此课程 `exploration_stage`
是 **5 态**（未开始/探索中/待确认/已完成/失败），**没有领域专用的「已生成」**。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QedCourse`（形状与建表面）、
`backend/qed_engine/services/shared_tables.py`（`set_course_stage` 等读写与降级直写）、
`backend/qed_engine/api/tracker.py`（`/api/v1/courses` 透传）、`services/explore_sessions.py`、
`services/learn/knowledge.py` 与 `services/learn/practice.py`（按 `course_id` 串接知识点与题）。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `course_id` | VARCHAR(64) | PK | NOT NULL | 课程标识（主键，创建后不可改值） | R8；被知识点主表、题目表与 `qe_learning` 的 course 行 `target_id` 直引 |
| `domain_id` | VARCHAR(64) | IDX | NOT NULL | 所属领域 | 设计宽度 64 |
| `sort_order` | INT | – | NOT NULL，默认 `0`（应用层） | 学习顺序 | 8900 降级直写白名单列 |
| `name` | VARCHAR(200) | – | NOT NULL | 课程名称 | label 快照来源 |
| `aliases` | JSON | – | NOT NULL，默认 `[]`（应用层） | 别名列表 | 8900 白名单列 |
| `track` | VARCHAR(50) | – | NOT NULL，默认 `""`（应用层） | 课程所属学术方向 | 8900 禁写列 |
| `stage` | VARCHAR(32) | – | NOT NULL | 所属阶段（基础/主干/分支/前沿） | 值域来自 `qed_domain.stages`，应用层约束、不落外键 |
| `prerequisites` | JSON | – | NOT NULL，默认 `[]`（应用层） | 先修课程 | DAG 边集，关系视图不展开 |
| `related_targets` | JSON | – | NOT NULL，默认 `[]`（应用层） | 已验收关联目标 | 8900 禁写列；字段生命周期由所有权方契约确定 |
| `description` | VARCHAR(1000) | – | NOT NULL，默认 `""`（应用层） | 课程介绍 | 8900 白名单列 |
| `exploration_stage` | VARCHAR(20) | – | NOT NULL，默认 `未开始`（应用层） | 流程状态 | 课程五态：未开始/探索中/待确认/已完成/失败；写路径＝8901 `PATCH /courses` 在线优先、不可达时按白名单降级直写；越界值拒绝 |
| `explore_pending` | JSON | – | 可空 | 探索待确认载荷 | 同上口径 |
| `meta` | JSON | – | 可空 | 扩展槽（同 `qed_domain`） | R7；写方仅 8901 |
| `created_by` | VARCHAR(16) | – | NOT NULL，默认 `""`（应用层） | 创建人 | 服务标识口径 |
| `updated_by` | VARCHAR(16) | – | NOT NULL，默认 `""`（应用层） | 最后更新人 | 同上 |
| `created_at` | DATETIME | – | NOT NULL | 创建时间 | UTC |
| `updated_at` | DATETIME | – | NOT NULL | 更新时间 | UTC |

**建表语句**（等价展示 DDL）：

```sql
CREATE TABLE IF NOT EXISTS qed_course (
  course_id VARCHAR(64) NOT NULL COMMENT '课程标识（主键，创建后不可改值）',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域',
  sort_order INT NOT NULL COMMENT '学习顺序',
  name VARCHAR(200) NOT NULL COMMENT '课程名称',
  aliases JSON NOT NULL COMMENT '别名列表',
  track VARCHAR(50) NOT NULL COMMENT '课程所属学术方向',
  stage VARCHAR(32) NOT NULL COMMENT '所属阶段（基础/主干/分支/前沿，qed_domain.stages 四档）',
  prerequisites JSON NOT NULL COMMENT '先修课程',
  related_targets JSON NOT NULL COMMENT '已验收关联目标',
  description VARCHAR(1000) NOT NULL COMMENT '课程介绍',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  explore_pending JSON COMMENT '探索待确认载荷',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (course_id),
  KEY ix_qed_course_domain_id (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### qed_knowledge_point（知识点主数据表）

**用途**：一行＝一条知识点或目录节点，承载「领域 → 课程 → 章节(outline) →
知识点(point)」四层体系的第三、四层。`node_kind` 把两类行合在一表：outline＝目录节点（章节，
可带层级与正文位置），point＝知识点；两型都可进入知识点序列，序列不含习题行。
本表按 `plane` 分两条承载面（`plane VARCHAR(16) NOT NULL DEFAULT 'course'`，
闭集 `book`／`course`，与 `type` 正交）：

- **书目层 `plane='book'`**：每本教材一份目录。行身份＝`book_ref`＋`from_detail_id`，
  按 `(course_id, book_ref, from_detail_id)` 幂等 upsert；`node_kind`／`depth`／`parent_kp_id`
  镜像书内层级。该层使按书学习不依赖 Axiom-Flow 在线。
- **课程层 `plane='course'`**：课程核心脉络。同一物被多本教材覆盖时合为一行，异名进 `aliases`、
  页窗与锚进 `anchors`、关系进 `meta.relations`，`book_ref` 写 NULL；知识探索、搜索与星图只读本层。
- 两层不互相折算：同一知识点在各书书目层各有行，课程层另有统摄行；学习进度按书绑定。
  归并按字面命中，写法差可合，称谓差不合并，由梳理侧合并功能处理。

本表是知识点的**唯一整合
结果**：一个知识点的别名（`aliases`）、长文详解指针（`narrative_ref`）与多角度叙述索引（`angles`）
都归本表，不归学习记录表。**权威名仍只在 `name` 一列**——权威性由「哪一行进了本表」表达，不由列
表达，故无 `is_canonical` 位、无别名谱系表。多版本叙述正文不落本表（落数据根的 Markdown），
掌握态也不在本表（归 `qe_learning` 的 kp 行）。**「人是否核过」由 `confirm_state` 列承载**：
进表不等于已确认——机器提升的行按列默认落 `unconfirmed`，人工直登记与 `PATCH` 置位才落 `confirmed`。

**涉及模块**：`backend/qed_engine/services/learn/knowledge.py`（可执行 DDL + 幂等建表 + 读写）、
`Axiom-Flow/src/axiom_flow/db/shared_knowledge.py` 与 `orchestrator/chapter_text.py`（课程级 outline 窄写）、
`services/learn/annotations.py`（批注生成，落 `angles` 的角度条目）、
`api/learn.py`（`GET|POST /learn/knowledge-points`、
`GET /learn/knowledge-points/{kp_id}/narrative`、`GET|PUT /learn/courses/{course_id}/outline`、
`POST /learn/courses/{course_id}/knowledge-points/sync`、
`PATCH /learn/knowledge-points/{kp_id}`、`GET /learn/star-map`、`GET /learn/knowledge-points`）、
`services/learn/practice.py`（按 `kp_id` 归档题）、
8903 `web-ui/src/pages/Knowledge.tsx`、`CourseKnowledge.tsx`。端点契约见
[api-contracts.md](api-contracts.md) §⑥。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `kp_id` | VARCHAR(64) | PK | NOT NULL | 行 ID（服务端生成 `kp-<hex12>`，与 AF 节点 `node_id` 不同族） | R8 不可变 |
| `domain_id` | VARCHAR(64) | IDX | NOT NULL，默认 `''` | 领域坐标（逻辑引用 `qed_domain`） | 标量列是为可筛可建唯一键；按 label 快照回填 |
| `domain_label` | VARCHAR(255) | – | 默认 `''` | 领域名快照 | 读展示用，不作筛选键 |
| `course_id` | VARCHAR(64) | IDX | NOT NULL | 课程坐标（逻辑引用 `qed_course`） | 所有课程级查询的主键前缀 |
| `course_label` | VARCHAR(255) | – | 默认 `''` | 课程名快照 | 同上 |
| `node_kind` | VARCHAR(16) | IDX | NOT NULL，默认 `'point'` | 闭集 `outline`=目录节点(章节) / `point`=知识点；知识点序列不含习题行 | **所有「只数知识点」的查询按它过滤**（星图徽标、检索列表） |
| `parent_kp_id` | VARCHAR(64) | IDX | 可空 | outline：父 outline（章=NULL，节=章）；point：所属 outline | NULL 的 point 行＝未归档池 |
| `depth` | TINYINT | – | 可空 | outline 层级：1=章 2=节 | point 行恒 NULL |
| `book_ref` | VARCHAR(64) | – | 可空 | 书身份键：书目层必填，与 `from_detail_id` 一起构成行身份；课程层写 NULL，来源书由 `anchors[].ref_id` 与 `source_ref.ref_id` 承载 | 书目层用于按书定位与幂等 upsert；课程层不参与筛选与归并 |
| `name` | VARCHAR(500) | – | NOT NULL | 展示名（章名 / 知识点权威名） | 恒为权威名，别名不进本列；归并时权威名由**骨架本**（该课素材声明序第一本教材）的写法确立，后本不改写本列 |
| `aliases` | JSON | – | 可空 | 同物异名列表 `["…"]`：多教程对同一章节／知识点的不同称谓 | 检索要命中别名⇒必须可 `WHERE`，故是列不是 `meta`（R7）；无权威位；归并命中时后本的异写法**幂等追加**进本列（按字面去重，重跑不增长） |
| `norm_key` | VARCHAR(200) | IDX | NOT NULL | 去重键（全角转半角 + 空白折叠 + 小写） | 索引是**普通索引**：同父级唯一由服务端校验保证，跨章同名合法；本列口径不因归并而改，跨写法的归并键见本节注释 |
| `type` | VARCHAR(16) | – | 可空 | point 行四分类 `memory`/`procedure`/`concept`/`design` | outline 行必须 NULL；四分类是**间隔序列依据**，题目行存快照不回溯 |
| `order_hint` | INT | – | 可空 | 书内/课程内顺序 | outline＝目录前序序号；point＝学习顺序提示；课程级一套结构下章序＝**骨架本的目录序**，归并复用行时不改值 |
| `summary` | VARCHAR(1000) | – | 默认 `''` | 一句话摘要（限长 1000） | outline 与 point 行都可写；学习面悬停只读这一列 |
| `narrative_ref` | VARCHAR(500) | – | NOT NULL，默认 `''` | 已确认长文正文的**数据根相对路径全串**（如 `parsed/<domain>/<course>/<book_id>/kp/<node_id>.md`），`''`＝无正文 | 正文只读不筛、正本由 8902 生成，故存指针不存正文（R5／R7）；8900 读端点按本列取文件，落点在数据根白名单既有区 `parsed/` |
| `angles` | JSON | – | 可空 | 正文内已承载的角度索引 `[{angle,note?}]`，`angle` 闭集六词 `summary`/`explanation`/`definition`/`theorem`/`proof`/`example` | 星图与学习面按角度出徽标⇒要可筛；数组序即权威排序；正文本身不复制进库 |
| `source_ref` | JSON | – | 可空 | 正文位置 `{kind,ref_id,page_start,page_end[,start_block,end_block,job_id]}` | 页序＝PDF 页序；point 行可空；`ref_id` 为来源书稳定 ID。`start_block > 0` 时从该块起读，`end_block >= 0` 且非末块时止于该块，`job_id` 为本地页读腿的作业指针；缺位时扫 `versions/` 取最新完整版；三键缺省表示整页 |
| `anchors` | JSON | – | 可空 | 来源锚点 `[{kind,ref_id,page?,snippet?}]`，同物多源时的**唯一多来源承载位** | DeepTutor K1 形状，降级不删；`ref_id` 归一为书 ID（非解析页 id）后写入，按 `(ref_id,page)` 去重⇒同一本重跑不增长 |
| `from_detail_id` | VARCHAR(64) | – | 可空 | 提升幂等锚＝Axiom-Flow `af_kp.node_id`（梳理侧节点稳定身份） | 标量列可 `WHERE`、可建唯一约束，比 JSON 锚硬；手工登记行无值；归并后一行可对应多本的梳理节点，本列只留**首建**那一本发放的锚，其余节点的对应关系落 `meta.merge.sources` |
| `meta` | JSON | – | 可空 | 扩展槽（只读不筛） | R7；主体写方 8900，AF 课程级窄写腿只增改 `chapter_text` 完成记录并保留其余键；课程级归并与合并梳理的七键 `merge.{key,sources,source_outline,standard_book_id,prev,merged_into,prev_state}` 落本列（见本节注释）；书目层章行另带 `toc_pages`（本书目录页集合，提升腿自 AF 批次账面落库，书级 stage 据此判未定位；缺席＝保守取「梳理中」） |
| `confirm_state` | VARCHAR(16) | – | NOT NULL，默认 `'unconfirmed'` | 人工确认位：闭集 `unconfirmed`／`confirmed`／`rejected` | 列名与三值沿用 `af_pages.confirm_state` 的族内判例；outline 与 point 行通用；人工两条通路＝直登记落 `confirmed` 与 `PATCH` 置位（可背书、可驳回、可翻案），提升腿只按上游 `af_kp.confirmed` 镜像且只升不降（R6）；学习面读判据＝排除 `rejected` 与机器隐藏行，其余照画，**不按 `confirmed` 过滤** |
| `hidden` | TINYINT | – | NOT NULL，默认 `0` | 机器隐藏位：0=可见、1=合并梳理机器 delete 隐藏源行 | 与 `confirm_state` 正交：机器删除腿只置本列、不写人工驳回位（R6）；人工 `PATCH confirm_state` 自动清 0 恢复可见；读判据在本列与 `confirm_state != 'rejected'` 上同时过滤；隐藏语义用真列承载不进 `meta`（R7 只读不筛）；历史行不回填 |
| `plane` | VARCHAR(16) | IDX | NOT NULL，默认 `'course'` | 承载面：闭集 `book`=每本教材一份目录（学习面读，`book_ref` 为身份键）／`course`=课程级梳理脉络（知识探索读，`book_ref` 恒 NULL） | 与 `type` 正交，不占用四分类与 outline 空值不变量；写入方只写本平面的行 |
| `created_by` | VARCHAR(16) | – | NOT NULL，默认 `''` | 创建写入方标识 | 根侧常量 `qed_engine`，与共享两表同口径、非人名 |
| `updated_by` | VARCHAR(16) | – | NOT NULL，默认 `''` | 最近写入方标识 | 同上 |
| `created_at` | DATETIME | – | NOT NULL | UTC 创建时间 | |
| `updated_at` | DATETIME | – | NOT NULL | UTC 更新时间 | |

**注释**：去重索引形态＝`idx_kp_course_kind_norm (course_id, node_kind, norm_key)`（普通索引）；
`idx_kp_plane (course_id, plane, book_ref, node_kind)` 服务双平面查询，同为普通索引。
命名避让：本表与 QED-Tracker 私有 `qt_knowledge` 语义不同且无引用关系——后者是教程或资料集合，
本表是知识点主数据；两者分属 `qed_*` 与 `qt_*` 命名空间。
`aliases` 参与检索、`narrative_ref` 是读路径的键、`angles` 要出徽标可筛，三者均升为实体列。
**归并键与课程级承载**：`norm_key` 是**同行去重**键（同父唯一由服务端校验），跨写法归并另用一枚
**归并键**＝在 `norm_key` 之上再剥去编号前缀（`第X章/节/讲/部分` 的中文或阿拉伯数字段、`§ n.` 段、
点分数字编号）与全部非字母数字字符后的字面串；提升腿按该键在**课程内**建桶，命中即复用行、
未命中才建行，桶只在应用层内存里存在。归并产生的补充结构落 `meta.merge` 七键：

| 键 | 写入方 | 含义 |
| --- | --- | --- |
| merge.key | 提升腿／合并腿 | 本行归并键（字母数字压平串），供复核与后续合并读取 |
| merge.sources | 提升腿／合并腿 | 该共享行对应的各本梳理节点 `[{book_id,node_id}]`；多来源计数与幂等判据 |
| merge.source_outline | 提升腿 | 点行所属来源书的原章名 |
| merge.standard_book_id | 合并屏 `PUT …/merge/standard`／apply | 本课标准本，课程内目录行同值；读面取值序＝本键 → `resources` 声明序第一本教材 → 第一本书 |
| merge.prev | 合并腿 `modify` | 改列前的旧值，按列名合并累积；单次应用的回退依据 |
| merge.merged_into | 合并腿 `delete`（并入） | 源行被并入的目标 `kp_id`；源行置 `rejected` 留档 |
| merge.prev_state | 合并腿 `delete` | 源行落笔前的 `confirm_state` |

七键**只读不筛**：`meta` 不进 `WHERE`、不建函数索引、不参与唯一键（R7 三红线不破）；属未定档承载，
一旦需要按其筛选或建唯一键即触发「升实体列」条件。
归并只覆盖**写法差**，**称谓差**（同一物的不同叫法）不同键、永不命中，归梳理侧合并功能范围——
本表因此不表达「该课程的知识点已合并完成」，任何消费方不得由行数推断合并完备。
长文正文指针的**失效口径**：指针悬空＝可见降级（正文区标「待复核」），不静默改写、不静默删、
不回落空串假装无正文；存全串而非 AF 侧的单段文件名，是为了让 8900 在 8902 离线时仍能自行解析
该指针（独立性铁律），路径前缀派生规则不外引也不复制。
人工确认位的**列序与存量口径**：本列可经追加式 `ALTER ADD COLUMN` 落库，
`ensure_columns()` 幂等补列且绝不隐式 DROP。声明序在 `meta` 之后；物理列序由追加式演进决定，
消费方不得依赖 `SELECT *` 的列位置。存量行按列默认落 `unconfirmed`，不以展示状态替代事实回填；
待复核队列取 `confirm_state='unconfirmed'` 且带 `from_detail_id` 的行。
**双平面口径**：`plane` 为闭集 `book`／`course` 的 VARCHAR(16)，`NOT NULL DEFAULT 'course'`；
配套 `idx_kp_plane (course_id, plane, book_ref, node_kind)` 为普通索引。「每本书唯一一份目录」由
写侧 upsert `(course_id, book_ref, from_detail_id)` 与读服务断言保证，不设跨平面唯一索引。
书目层重跑零增长，上游撤下的行保留最后值、不物理删、不由机器置 `rejected`；课程层行不因书目层
增删而改写。知识探索、搜索与星图默认只读课程层；学习面按所选书读书目层，缺书引用即拒绝。
存量行按列默认落 `course`，不自动改为书目层。幂等补列与补索引只追加，不隐式删除既有对象。

**`meta.relations`＝知识点关系的唯一承载位**：形态 `[{target, kind, note?}]`，`target` 取同课程内的
`norm_key`，`kind` 闭集 `prerequisite`（先修）／`feedback`（回馈）／`parallel`（并列）／`application`
（应用）；写入前校验同课程、非自指、单元级 `prerequisite` 无环。关系与合并键同属 `meta` 槽，**只读不筛**
（R7）；表族冻结下不另立关系表、不加关系列，一旦需要按关系筛选即触发「升实体列」条件。
**方向约定**：`prerequisite` 存在**后修行**（`target`＝所依先修的 `norm_key`，语义「我需要谁」），
其余 kind 存在**起端行**（`target`＝被指向的一方）；读侧据此把 `prerequisite` 画成「后修→先修」的
有向边、别类画成「起端→目标」。单元行与 point 行同用本约定（课程层标准答案即按此落库）。

本表可删除重建（无数据搬迁授权，档位见 7.3）。

**建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qed_knowledge_point (
  kp_id VARCHAR(64) PRIMARY KEY COMMENT '行 ID（服务端生成 kp-<hex12>，与梳理侧 af_kp.node_id 不同族）',
  domain_id VARCHAR(64) NOT NULL DEFAULT '' COMMENT '领域坐标（逻辑引用 qed_domain，标量列供检索与唯一键）',
  domain_label VARCHAR(255) DEFAULT '' COMMENT '领域名快照',
  course_id VARCHAR(64) NOT NULL COMMENT '课程坐标（逻辑引用 qed_course）',
  course_label VARCHAR(255) DEFAULT '' COMMENT '课程名快照',
  node_kind VARCHAR(16) NOT NULL DEFAULT 'point' COMMENT '闭集 outline=目录节点(章节) / point=知识点（两型都可进知识点序列；序列永不含习题行）',
  parent_kp_id VARCHAR(64) COMMENT 'outline：父 outline（章=NULL，节=章）；point：所属 outline（NULL=未归档池）',
  depth TINYINT COMMENT 'outline 层级：1=章 2=节；point 行 NULL',
  book_ref VARCHAR(64) COMMENT 'outline：来源书（qt_books.book_id，版本换代不碎树）；point 行 NULL（不用空串哨兵表意）',
  name VARCHAR(500) NOT NULL COMMENT '展示名（章名 / 知识点权威名，别名进 aliases）',
  aliases JSON COMMENT '同物异名列表 ["…"]（多教程对同一章节或知识点的不同称谓；name 恒为权威名，本列不表权威）',
  norm_key VARCHAR(200) NOT NULL COMMENT '去重键（全角转半角+空白折叠+小写）',
  type VARCHAR(16) COMMENT 'point 行四分类 memory/procedure/concept/design；outline 行必须 NULL',
  order_hint INT COMMENT '书内/课程内顺序（outline 行=目录前序序号，point 行=学习顺序提示，均可空）',
  summary VARCHAR(1000) DEFAULT '' COMMENT '一句话摘要（限长 1000）',
  narrative_ref VARCHAR(500) NOT NULL DEFAULT '' COMMENT '已确认长文正文的数据根相对路径（空串=无正文；正文不落库，读端点按本列取文件）',
  angles JSON COMMENT '多角度叙述索引 [{angle,note?}]（angle 闭集 summary/explanation/definition/theorem/proof/example；数组序=权威排序）',
  source_ref JSON COMMENT 'outline 正文位置 {kind,ref_id,page_start,page_end}（页序=PDF 页序）；point 行可空',
  anchors JSON COMMENT '来源锚点 [{kind,ref_id,page?,snippet?}]（DeepTutor K1 形状，降级不删）',
  from_detail_id VARCHAR(64) COMMENT '提升幂等锚=Axiom-Flow af_kp.node_id（梳理侧节点稳定身份，一经发放不可变）',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升为实体列并清空对应键',
  confirm_state VARCHAR(16) NOT NULL DEFAULT 'unconfirmed' COMMENT '人工确认位 闭集 unconfirmed/confirmed/rejected（人背书位；提升腿按上游 af_kp.confirmed 镜像只升不降，机器路径不写 rejected）',
  hidden TINYINT NOT NULL DEFAULT 0 COMMENT '机器隐藏位（0=可见；1=合并梳理机器 delete 隐藏源行，不改 confirm_state；人工 PATCH confirm_state 自动清位）',
  plane VARCHAR(16) NOT NULL DEFAULT 'course' COMMENT '承载面 闭集 book=每本教材自己唯一一份目录（学习面读，book_ref 为身份键） / course=课程级梳理脉络（知识探索读，book_ref 恒 NULL）；与 type 正交',
  created_by VARCHAR(16) NOT NULL DEFAULT '' COMMENT '创建写入方标识（qed_engine）',
  updated_by VARCHAR(16) NOT NULL DEFAULT '' COMMENT '最近写入方标识（qed_engine）',
  created_at DATETIME NOT NULL COMMENT 'UTC 创建时间',
  updated_at DATETIME NOT NULL COMMENT 'UTC 更新时间',
  KEY idx_kp_course_kind_norm (course_id, node_kind, norm_key),
  KEY idx_kp_parent (parent_kp_id),
  KEY idx_kp_course_kind (course_id, node_kind),
  KEY idx_kp_domain (domain_id),
  KEY idx_kp_plane (course_id, plane, book_ref, node_kind)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='知识点主数据（领域→课程→章节(outline)→知识点(point) 层级；人工确认态由 confirm_state 列承载，别名/长文指针/角度索引同表承载；结构由 QED-Engine 根定义）';
```

### qed_llm_calls（LLM 调用记录表）

**用途**：一行＝一次 LLM 调用（成功或失败），记录完整 prompt 输入、模型原始响应、耗时、错误与
审核态，用于 prompt 与工具调用调优。三项目共用一张账表，`service` 列区分调用方；生产调用账由
8900 经网关统一写，8901 在 local 模式下直连自写；AF 生产编排关闭本地记账，其本地写器仅供显式
显式隔离测试。

**涉及模块**：`backend/qed_engine/services/llm/call_log.py`（幂等建表 + `ensure_comments()` 注释
补齐 + `ensure_indexes()` 补索引 + 写入与分页检索）、`services/llm/`（api/local 两渠道调用路径）、
`api/control.py`（`GET /api/v1/llm/calls`、`PATCH /api/v1/llm/calls/{call_id}/review`）、
8903 `web-ui/src/pages/LlmCalls.tsx`。字段语义与调用链见
[llm-gateway.md](../design/llm-gateway.md)；端点契约见 [api-contracts.md](api-contracts.md)。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `id` | BIGINT | PK | 自增 | 行 ID | |
| `service` | VARCHAR(32) | IDX | NOT NULL | 调用方标识：`qed_engine`/`qed_tracker`/`axiom_flow` | 闭集三值 |
| `mode` | VARCHAR(16) | – | NOT NULL | 调用模式：`api`（经 8900 网关）/ `local`（直连厂商） | 决定 `provider` 与 `endpoint` 的语义 |
| `provider` | VARCHAR(32) | – | NOT NULL | 模型提供方：api 渠道为厂商名（qwen/deepseek/glm/gateway），local 模式为 runtime 名（lmstudio/llamacpp/mineru） | 两渠道语义不同，**列不拆** |
| `model` | VARCHAR(64) | – | NOT NULL | 实际模型名（如 qwen-plus、qwen3.7-plus） | |
| `endpoint` | VARCHAR(16) | – | NOT NULL | 调用类型：`text`/`vision`/`embedding` | |
| `prompt_template` | VARCHAR(255) | – | 可空 | 模板编号（`{task}/{step}@v{n}`，如 domain-explore/domain@v2） | 调优主键线索 |
| `prompt` | MEDIUMTEXT | – | 可空 | 完整 prompt（JSON 序列化的 messages 数组） | 可能含文档正文片段，不入导出与响应 |
| `response` | MEDIUMTEXT | – | 可空 | 模型原始响应文本 | 同上 |
| `duration_ms` | INT | – | 可空 | 调用耗时（毫秒） | |
| `status` | VARCHAR(16) | – | NOT NULL | 调用结果：`success`/`error` | |
| `error` | VARCHAR(500) | – | 可空 | 失败原因（截断至 500 字符） | 不得含密钥 |
| `created_at` | DATETIME | IDX | NOT NULL | UTC 调用时间 | 时间窗检索主键 |
| `task` | VARCHAR(64) | IDX | 可空 | 任务标识（如 paper-plan、domain-explore） | 任务级检索维度 |
| `step` | VARCHAR(32) | IDX | 可空 | 步骤标识（如 plan、assess、domain） | 步骤级检索维度，与 `task` 组成二级索引 |
| `review_status` | VARCHAR(16) | – | 默认 `'unreviewed'` | 审核态：`unreviewed`/`passed`/`rejected` | 人工审核态，经审核端点写入 |
| `review_note` | VARCHAR(1000) | – | 默认 `''` | 审核备注 | 不含密钥（R11） |
| `meta` | JSON | – | 可空 | 扩展槽：未定档字段先入本列（只读不筛，不进 WHERE/索引）；定档后升为实体列并清空对应键 | R7；写方 8900 |

**注释**：二级索引三枚（`idx_llm_created`／`idx_llm_service_created(service, created_at)`／
`idx_llm_task_step(task, step)`）构成检索契约——账表按时间窗、服务、任务步骤检索，零二级索引即全表扫。
**本表有外部写方（8901 local 直写；AF 本地写器仅用于显式隔离测试），绝不 DROP 重建**：
schema 变更只做追加式 ALTER，是自由重建档的**明确例外档**（见 7.3）。生产账由 8900 统一写。

**建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qed_llm_calls (
  id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '行 ID（自增主键）',
  service VARCHAR(32) NOT NULL COMMENT '调用方标识：qed_engine/qed_tracker/axiom_flow',
  mode VARCHAR(16) NOT NULL COMMENT '调用模式：api（经 8900 网关）/ local（直连厂商）',
  provider VARCHAR(32) NOT NULL COMMENT '模型提供方：api 渠道为厂商名（qwen/deepseek/glm/gateway），local 模式为 runtime 名（lmstudio/llamacpp/mineru）',
  model VARCHAR(64) NOT NULL COMMENT '实际模型名（如 qwen-plus、qwen3.7-plus）',
  endpoint VARCHAR(16) NOT NULL COMMENT '调用类型：text/vision/embedding',
  prompt_template VARCHAR(255) COMMENT '模板编号（{task}/{step}@v{n}，如 domain-explore/domain@v2）',
  prompt MEDIUMTEXT COMMENT '完整 prompt（JSON 序列化的 messages 数组）',
  response MEDIUMTEXT COMMENT '模型原始响应文本',
  duration_ms INT COMMENT '调用耗时（毫秒）',
  status VARCHAR(16) NOT NULL COMMENT '调用结果：success/error',
  error VARCHAR(500) COMMENT '失败原因（截断至 500 字符）',
  created_at DATETIME NOT NULL COMMENT 'UTC 调用时间',
  task VARCHAR(64) COMMENT '任务标识（如 paper-plan、domain-explore）',
  step VARCHAR(32) COMMENT '步骤标识（如 plan、assess、domain）',
  review_status VARCHAR(16) DEFAULT 'unreviewed' COMMENT '审核态：unreviewed/passed/rejected',
  review_note VARCHAR(1000) DEFAULT '' COMMENT '审核备注',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛，不进 WHERE/索引）；定档后升为实体列并清空对应键',
  KEY idx_llm_created (created_at),
  KEY idx_llm_service_created (service, created_at),
  KEY idx_llm_task_step (task, step)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='LLM 调用审计表：一行 = 一次 LLM 调用（成功或失败），记录完整 prompt 输入、模型响应、耗时与审核态（三项目共用，service 区分调用方）'
```

**根私有 `qe_*` 三表**（课程学习一张、课后练习两张；列数合计 51，所有权与可执行面均在根侧）

### qe_learning（学习记录表）

**用途**：一行＝**一个学习者对一个目标的状态**，用 `target_kind` 做单表继承：`course` 行＝选课
与学习路径（素材引用、`kp_path` 顺序），`kp` 行＝一个知识点的**学习事实**（终态位 + 质性门判定）。
承载「用户（默认 `admin`）→ 可学习内容 → 进度 → 备注」这条学习中心主线，一张表覆盖。
三条设计取向：**课程无独立 ID**（course 行的 `target_id` 直引共享 `qed_course.course_id`，
少一层从不由用户选择的间接）；**名称不落库**（`target_id` 直引主键，课程名／知识点名读时按坐标
从共享表取，R5）；**派生量不落列**（课程百分比、结课态与掌握分一律读时按本表 kp 行 ×
`qe_attempt` 流水 × 到期重放重算，非累加；**未落笔＝无行**，不为「还没学」写占位行）。

**涉及模块**：`backend/qed_engine/services/learn/base.py`（DDL + `ensure_tables()` + 选课/进度/
质性门读写 + 派生重算）、`services/learn/memory.py`（同形内存实现）、
`api/learn.py`（`GET|POST /learn/courses`、`POST /learn/courses/sync`、
`GET|PATCH|DELETE /learn/courses/{course_id}`、`GET|POST /learn/courses/{course_id}/progress`、
`GET /learn/courses/{course_id}/mastery`、`POST …/mastery/assess`）、
`services/learn/mastery.py`（门规则纯函数本体）、
8903 `web-ui/src/pages/LearnShelf.tsx`、`LearnWorkbench.tsx`。契约见
[api-contracts.md](api-contracts.md) §⑥；门规则与三态口径见
[learning-practice-ui.md](../design/frontend/learning-practice-ui.md)。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `id` | BIGINT | PK | 自增 | 行 ID（自增主键） | |
| `owner` | VARCHAR(64) | UQ/IDX | NOT NULL，默认 `'admin'` | 学习者标识 | 默认 `admin`，多用户扩展位；唯一键前缀（不加则第二学习者的行会被幂等键吃掉） |
| `target_kind` | VARCHAR(16) | UQ | NOT NULL | 闭集 `course`=学习课程行 / `kp`=知识点行 | 单表继承位：两类行各取所需列，其余列 NULL |
| `target_id` | VARCHAR(64) | UQ/IDX | NOT NULL | course 行＝共享 `qed_course.course_id`；kp 行＝共享 `qed_knowledge_point.kp_id` | R5 只引用不复制，不存名称快照；课程坐标即本行身份 |
| `status` | VARCHAR(16) | – | NOT NULL | course 行 `active`/`paused`/`done`；kp 行 `done`/`skipped`/`pending` | kp 行 `pending`＝只有质性判定或勾选撤销的痕迹，既不计 done 也不计 skipped；未落笔＝无行（读时派生，非累加） |
| `config` | JSON | – | 可空 | course 行专用 `{resources:[{kind,ref_id,label}],kp_path:[kp_id…]}` | 学习路径＝`kp_path` 的有序数组，数组序即学习序；缺键／`[]`＝按主表 `order_hint` 走；`resources.kind` 闭集 `book`/`af_version`/`knowledge`；整行读出不内部筛选，不触 R7 |
| `qualitative_passed` | TINYINT(1) | – | 可空 | kp 行专用：质性门结论 `1`/`0`，NULL＝未判 | 仅 `concept`/`design` 知识点行有值；量化门不占列（读时按作答序列派生） |
| `qualitative_note` | VARCHAR(1000) | – | 默认 `''` | kp 行专用：判读证据一句话 | 只存学习者自评理由；不得含密钥 |
| `assessed_by` | VARCHAR(16) | – | 默认 `''` | kp 行专用：provenance `learner`／`model` | `learner`＝自评位；`model` 为预留值，端点不接受该值 |
| `assessed_at` | DATETIME | – | 可空 | kp 行专用：最近一次质性判定 UTC 时刻 | 与勾选通路（`status`）各写各的列，互不覆盖 |
| `learner_note` | TEXT | – | 可空 | 学习者备注（course 行与 kp 行通用） | **人工位**，机器永不写（R6） |
| `created_at` | DATETIME | – | NOT NULL | UTC 创建时间 | |
| `updated_at` | DATETIME | – | NOT NULL | UTC 更新时间 | |

**注释**：唯一键 `uq_learning_target (owner, target_kind, target_id)`＝幂等位，一个学习者对一个
目标至多一行；`idx_learning_course (owner, target_id, status)` 服务「按课程取全部 kp 行重算进度」
与结课判定。质性门的四列上限：门态清单＝本表判定列 × `qe_attempt` 作答序列 ×
知识点投影行，三源在 `api/learn.py` 汇成、规则本体在 `services/learn/mastery.py`，分数与三态不落列。
`kp` 行的角色是学习者终态事实、`course` 行是主数据，故本表是**单表继承的跨角色例外**，重建档位取
较严的一档（见 4.5 与 7.3）。

**建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qe_learning (
  id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '行 ID（自增主键）',
  owner VARCHAR(64) NOT NULL DEFAULT 'admin' COMMENT '学习者标识（v1.0 恒 admin，多用户扩展位）',
  target_kind VARCHAR(16) NOT NULL COMMENT '闭集 course=学习课程行 / kp=知识点行（单表继承）',
  target_id VARCHAR(64) NOT NULL COMMENT 'course 行=共享 qed_course.course_id；kp 行=共享 qed_knowledge_point.kp_id（只引用不复制，不存名称快照）',
  status VARCHAR(16) NOT NULL COMMENT 'course 行：active/paused/done；kp 行：done/skipped/pending（pending＝只有质性判定或撤销痕迹，不计入完成数；未落笔=无行）',
  config JSON COMMENT 'course 行专用：{resources:[{kind,ref_id,label}],kp_path:[kp_id…]}；kp 行 NULL（整行读出、不内部筛选）',
  qualitative_passed TINYINT(1) NULL COMMENT 'kp 行专用：质性门结论 1/0，NULL=未判（仅 concept/design 知识点有值）',
  qualitative_note VARCHAR(1000) DEFAULT '' COMMENT 'kp 行专用：判读证据一句话（v1 只存学习者自评理由；不含密钥）',
  assessed_by VARCHAR(16) DEFAULT '' COMMENT 'kp 行专用：provenance learner=自评位／model=预留（本轮端点拒绝）',
  assessed_at DATETIME NULL COMMENT 'kp 行专用：最近一次质性判定 UTC 时刻',
  learner_note TEXT NULL COMMENT '学习者备注（课程级与知识点级通用；人工位，机器不写）',
  created_at DATETIME NOT NULL COMMENT 'UTC 创建时间',
  updated_at DATETIME NOT NULL COMMENT 'UTC 更新时间',
  UNIQUE KEY uq_learning_target (owner, target_kind, target_id),
  KEY idx_learning_course (owner, target_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='学习记录（owner×目标×状态单表：course 行=选课与学习路径，kp 行=终态与质性门；进度百分比与掌握分读时重算，所有权 QED-Engine）';
```

### qe_question（题目与记忆卡表）

**用途**：一行＝一道题或一张卡。承载抽取式题源入库的全套事实：题面与去重键、服务端判分依据、
形态与题型闭集、题源与答案来源溯源、产出批次与产出者。**判分依据只在作答后才回传**，题面下发
响应剔除 `expected_answer`/`keywords`/`explanation`。**本表不加 `owner`**——题库是内容、
跨学习者共享的主数据（一题多学习者共用），多用户按 `qe_attempt.owner` 分账；给题库加 `owner`
会造成同题多份复制，违「一处登记、多处消费」。题与课的关系只有两条腿：`course_id` 共享坐标
与 `kp_id` 归档（后者可空＝未归档池）。

**涉及模块**：`backend/qed_engine/services/learn/practice.py`（DDL + `MySQLPracticeStore`）、
`services/learn/grading.py`（确定性判分）、`api/learn.py`（`GET /learn/question-books`、
`POST|GET /learn/questions`、`PATCH /learn/questions/{question_id}`）、
8903 `web-ui/src/pages/Practice.tsx`。题面 LaTeX/Markdown 按前端渲染基线回原样。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `question_id` | VARCHAR(64) | PK | NOT NULL | 题目 ID（服务端生成 `q-<hex12>`） | |
| `course_id` | VARCHAR(64) | UQ/IDX | NOT NULL | 课程坐标 | 与知识点主表/星图/目录工作台同源；去重键前缀 |
| `kp_id` | VARCHAR(64) | IDX | 可空 | 归属细知识点 | 逻辑引用 `qed_knowledge_point` 的 point 行；NULL＝未归档题 |
| `kind` | VARCHAR(16) | IDX | NOT NULL，默认 `'quiz'` | 闭集 `quiz`=判分题 / `flashcard`=记忆卡（自评不判分） | `answer_source=none` 时强制本值 |
| `question_type` | VARCHAR(16) | – | 可空 | quiz 行判分闭集 `choice`/`short`/`open` | 与判分三类一一对应；flashcard 行 NULL |
| `stem` | TEXT | – | NOT NULL | 题干 | flashcard 存正面 |
| `stem_hash` | CHAR(64) | UQ | NOT NULL | 去重键（题干规范化后 sha256） | 重复入库幂等命中 |
| `options` | JSON | – | 可空 | choice 题选项 `[{label,body}]` | `label` 恰 A/B/C/D；其余题型 NULL |
| `answer_back` | MEDIUMTEXT | – | 可空 | flashcard 背面 | quiz 行 NULL；与 `expected_answer` 分列，判分路径不混用 |
| `expected_answer` | TEXT | – | 可空 | 服务端判分依据 | quiz 行必填；题面下发响应剔除本列 |
| `keywords` | JSON | – | 可空 | open 题关键词列表 | 命中比判分依据；choice/short 为 NULL |
| `explanation` | TEXT | – | 可空 | 答案解析 | 判分后才回传 |
| `difficulty` | VARCHAR(16) | – | NOT NULL，默认 `'medium'` | 闭集 `easy`/`medium`/`hard` | |
| `kp_type` | VARCHAR(16) | – | 可空 | 知识点四分类**快照** | 间隔序列依据；主表 `type` 后改不回溯 |
| `source_kind` | VARCHAR(16) | – | NOT NULL，默认 `'exercise_book'` | 题源闭集 `exercise_book`/`textbook_chapter`/`solutions_book`/`manual`/`generated` | 题源分类依据是 `qt_books.roles` 而非 `kind` |
| `book_ref` | VARCHAR(64) | IDX | NOT NULL，默认 `''` | 来源书（`qt_books.book_id`） | 书目级稳定，版本换代不碎树 |
| `source_ref` | JSON | – | 可空 | 溯源 `{page,block_indexes,answer_page?,section?}`；梳理同步腿另写 `{node_id,label,chapter_id,chapter_name,page_start,page_end,book_ref,source_book_id,source_pages,job_id,gen_batch}` | 页序＝PDF 页序；题面页与答案页分开记。`node_id` 为 AF 题行稳定身份，同时是该腿的同步幂等键；人工抽取行无此键 |
| `answer_source` | VARCHAR(16) | – | NOT NULL，默认 `'none'` | 闭集 `same_page`/`solution_section`/`sibling_book`/`manual`/`llm`/`none` | `sibling_book` 依赖 `qt_knowledge.textbook_ref↔exercise_ref` 配对；`none` 强制转 flashcard |
| `gen_batch` | VARCHAR(64) | IDX | NOT NULL，默认 `''` | 入库批次 | 抽取或生成一次作业一批，整批可核销 |
| `model_ref` | VARCHAR(128) | – | NOT NULL，默认 `''` | 产出者标识（`manual`/`extract`/模型名） | 不含密钥；人工面不可改 |
| `meta` | JSON | – | 可空 | 杂项 `{issues:[…],angle,extraction:{rule,confidence},plan_index}` | 只读不筛的字段一律进本列（R7 同口径） |
| `retired` | TINYINT(1) | IDX | NOT NULL，默认 0 | 坏题软删位 | 人工写、机器不写 1；作答复历全量保留 |
| `created_at` | DATETIME | – | NOT NULL | UTC 创建时间 | |
| `updated_at` | DATETIME | – | NOT NULL | UTC 更新时间 | |

**两条入库腿与各自的幂等键**：人工抽取腿经 `POST /learn/questions`
按 `(course_id, stem_hash)` 跳重；梳理同步腿经 `POST /learn/courses/{course_id}/exercises/sync`
按 `source_ref.node_id` 命中改列、未命中插入——不以 `stem_hash` 作同步键。同步腿的行恒为
`kind=flashcard`：题面进 `stem`（带章名与题号前缀）、题解进 `answer_back`，`explanation` 留空、
不进判分路径；`source_kind` 按宿主书 `qt_books.roles` 推出，`answer_source` 按题行
`source_book_id` 是否等于宿主书取 `sibling_book`／`same_page`。既有 `UNIQUE (course_id, stem_hash)`
与 `idx_question_book` 覆盖写入与按书筛选，无需新列新索引。

**建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qe_question (
  question_id VARCHAR(64) PRIMARY KEY COMMENT '题目 ID（服务端生成 q-<hex12>）',
  course_id VARCHAR(64) NOT NULL COMMENT '课程坐标（逻辑引用 qed_course，与知识点主表/星图/M6 工作台同源）',
  kp_id VARCHAR(64) COMMENT '归属细知识点（逻辑引用 qed_knowledge_point 的 point 行；NULL=未归档题）',
  kind VARCHAR(16) NOT NULL DEFAULT 'quiz' COMMENT '闭集 quiz=判分题 / flashcard=记忆卡（自评，不判分；裁决 ⑨：answer_source=none 时强制本值）',
  question_type VARCHAR(16) COMMENT 'quiz 行判分闭集 choice/short/open（与 M-3 三类一一对应）；flashcard 行 NULL',
  stem TEXT NOT NULL COMMENT '题干（LaTeX/Markdown 原文，按 M1 UI-1 渲染基线回原样；flashcard 存正面）',
  stem_hash CHAR(64) NOT NULL COMMENT '去重键（题干规范化：全角转半角+空白折叠+小写后 sha256），重复入库幂等命中',
  options JSON COMMENT 'choice 题选项 [{label,body}]，label 恰 A/B/C/D；其余 NULL',
  answer_back MEDIUMTEXT COMMENT 'flashcard 背面（quiz 行 NULL；与 expected_answer 分列，判分路径不混用）',
  expected_answer TEXT COMMENT '服务端判分依据（quiz 行必填，题面下发响应剔除本列，缝 2）；flashcard 行 NULL',
  keywords JSON COMMENT 'open 题关键词列表（命中比判分依据；choice/short 为 NULL）',
  explanation TEXT COMMENT '答案解析（判分后才回传）',
  difficulty VARCHAR(16) NOT NULL DEFAULT 'medium' COMMENT '闭集 easy/medium/hard',
  kp_type VARCHAR(16) COMMENT '知识点四分类**快照** memory/concept/procedure/design（间隔序列依据；主表 type 后改不回溯，R-6）',
  source_kind VARCHAR(16) NOT NULL DEFAULT 'exercise_book' COMMENT '题源闭集 exercise_book=习题集 / textbook_chapter=教材课后习题 / solutions_book=题解书 / manual=人工录入 / generated=v2 生成',
  book_ref VARCHAR(64) NOT NULL DEFAULT '' COMMENT '来源书（qt_books.book_id，书目级稳定，判例 M6 裁决 R10）',
  source_ref JSON COMMENT '溯源 {page,block_indexes,answer_page?,section?}（页序=PDF 页序；题面所在页与答案所在页分开记）',
  answer_source VARCHAR(16) NOT NULL DEFAULT 'none' COMMENT '答案来源闭集 same_page=同页 / solution_section=书内答案节 / sibling_book=关联题解书（qt_knowledge.textbook_ref↔exercise_ref 配对）/ manual=人工录入 / llm=v2 生成 / none=无答案（⑨：强制 flashcard 自评）',
  gen_batch VARCHAR(64) NOT NULL DEFAULT '' COMMENT '入库批次（抽取或生成一次作业一批，整批可核销；v1 取代作业表）',
  model_ref VARCHAR(128) NOT NULL DEFAULT '' COMMENT '产出者标识（manual/extract/模型名；不含密钥）',
  meta JSON COMMENT '杂项 {issues:[…],angle,extraction:{rule,confidence},plan_index}（J1：只读不筛的字段一律进本列）',
  retired TINYINT(1) NOT NULL DEFAULT 0 COMMENT '坏题软删位（人工写，机器不写 1；作答复历保留，R-4）',
  created_at DATETIME NOT NULL COMMENT 'UTC 创建时间',
  updated_at DATETIME NOT NULL COMMENT 'UTC 更新时间',
  UNIQUE KEY uq_question_course_hash (course_id, stem_hash),
  KEY idx_question_course (course_id, kind, retired),
  KEY idx_question_kp (kp_id),
  KEY idx_question_book (book_ref),
  KEY idx_question_batch (gen_batch)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='练习题库（根自建；一行=一道题/一张卡，expected_answer 只存服务端，所有权 QED-Engine）';
```

### qe_attempt（作答事实表）

**用途**：一行＝一次作答事实（含判分结果），是掌握门与复习调度的**唯一数据源**。
**全量保留逐次行**，不做「只留终态」的合并；判分由服务端确定性函数写入，不信任客户端。
两个派生量**不落列**：趋势 `score_trend` 是 `(上一次 is_correct, 本次 is_correct)` 的确定性四分支
函数（new／improved／declined／unchanged），到期档位与间隔序列是同一序列的逐档推进——都在读时
重放算出，端点响应字段名不变（前端零扰动）。`owner` 是本表的分账位：题库跨学习者共享，
「谁答的、答成怎样、谁的错题本」全部落在这里。

**涉及模块**：`backend/qed_engine/services/learn/practice.py`（DDL + 写入与幂等 + 错题本派生 +
到期队列重放）、`services/learn/grading.py`（判分与趋势派生）、`api/learn.py`（`POST /learn/attempts`、
`GET /learn/review/due`、`GET /learn/mistakes`、`PATCH /learn/attempts/{attempt_id}`、
掌握门经 `attempts_by_kp` 取逐知识点作答序列）、
8903 `web-ui/src/pages/Practice.tsx`。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `attempt_id` | BIGINT | PK | 自增 | 行 ID（时序即事实序） | |
| `owner` | VARCHAR(64) | UQ/IDX | NOT NULL，默认 `'admin'` | 学习者标识 | 默认 `admin`，多用户扩展位；**必须是唯一键前缀**，否则第二学习者的作答被幂等键静默吃掉 |
| `question_id` | VARCHAR(64) | UQ/IDX | NOT NULL | 题目 | 逻辑引用 `qe_question` |
| `course_id` | VARCHAR(64) | IDX | NOT NULL | 冗余课程坐标 | 错题本与统计按课程聚合 |
| `kp_id` | VARCHAR(64) | IDX | 可空 | 冗余知识点 | 掌握门按 kp 取近因序列、复习错题优先级判定 |
| `origin` | VARCHAR(16) | UQ | NOT NULL，默认 `'new'` | 闭集 `new`=首练 / `review`=复习队列 / `manual`=人工重做 | 唯一键成员 |
| `review_date` | DATETIME | UQ | 可空 | `origin=review` 时＝当次到期时刻 | 重放幂等依据；NULL 允许同题重复练 |
| `user_answer` | TEXT | – | NOT NULL | 学习者作答原文 | 不清洗不截断，判分函数内部规范化 |
| `is_correct` | TINYINT(1) | IDX | NOT NULL，默认 0 | 判分结果 | **服务端确定性判分写入**；自评卡由 `self_result` 置位 |
| `method` | VARCHAR(16) | – | NOT NULL，默认 `'deterministic'` | 闭集 `deterministic`/`llm`/`self` | open 题 LLM 批改与 flashcard 自评 |
| `judge_note` | VARCHAR(1000) | – | 默认 `''` | 判分/批改说明 | `method=llm` 时存模型意见；不含密钥 |
| `resolved` | TINYINT(1) | IDX | NOT NULL，默认 0 | 已解决位（**纯人工位**） | 只由学习者在错题本工位置位，机器判分不写本列（R6，与 `bookmarked` 同族） |
| `bookmarked` | TINYINT(1) | – | NOT NULL，默认 0 | 错题本收藏 | **人工位，机器不写**（R6） |
| `answered_at` | DATETIME | IDX | NOT NULL | UTC 作答时间 | 近因加权排序键 |

**注释**：判分只写 `is_correct`／`method`／`judge_note`，`resolved` 与 `bookmarked` 两列机器恒不写，
故 `idx_attempt_open (course_id, resolved, is_correct)` 承载的是「按课程取未解决错题」这一真实选择度。
到期队列与间隔档位是本表全量流水的确定性重放（读时按 `kp_type` 取间隔序列、从末次作答逐档推进），
`due_counts_by_kp` 的到期计数同源。

**建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qe_attempt (
  attempt_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '行 ID（自增主键，时序即事实序）',
  owner VARCHAR(64) NOT NULL DEFAULT 'admin' COMMENT '学习者标识（v1.0 恒 admin，多用户扩展位；幂等键前缀）',
  question_id VARCHAR(64) NOT NULL COMMENT '题目（逻辑引用 qe_question）',
  course_id VARCHAR(64) NOT NULL COMMENT '冗余课程坐标（错题本与统计按课程聚合）',
  kp_id VARCHAR(64) COMMENT '冗余知识点（掌握门按 kp 取近因序列、复习错题优先级判定）',
  origin VARCHAR(16) NOT NULL DEFAULT 'new' COMMENT '闭集 new=首练 / review=复习队列 / manual=人工重做',
  review_date DATETIME COMMENT 'origin=review 时=当次到期时刻（重放幂等依据）',
  user_answer TEXT NOT NULL COMMENT '学习者作答原文（不清洗不截断，判分函数内部规范化）',
  is_correct TINYINT(1) NOT NULL DEFAULT 0 COMMENT '判分结果（**服务端确定性判分写入，不信任客户端**，缝 1；自评卡由 self_result 置位）',
  method VARCHAR(16) NOT NULL DEFAULT 'deterministic' COMMENT '闭集 deterministic/llm/self（open 题 LLM 批改与 flashcard 自评）',
  judge_note VARCHAR(1000) DEFAULT '' COMMENT '判分/批改说明（method=llm 时存模型意见；不含密钥）',
  resolved TINYINT(1) NOT NULL DEFAULT 0 COMMENT '已解决位（**纯人工位**：只由学习者在错题本工位置位，机器判分不写本列）',
  bookmarked TINYINT(1) NOT NULL DEFAULT 0 COMMENT '错题本收藏（人工位，机器不写）',
  answered_at DATETIME NOT NULL COMMENT 'UTC 作答时间（近因加权排序键）',
  UNIQUE KEY uq_attempt_idem (owner, question_id, review_date, origin),
  KEY idx_attempt_question (owner, question_id, answered_at),
  KEY idx_attempt_kp (owner, kp_id, answered_at),
  KEY idx_attempt_course (owner, course_id, answered_at),
  KEY idx_attempt_open (course_id, resolved, is_correct)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='答题事实明细（掌握门的唯一数据源；全量保留逐次行不做只留终态的合并，缝 4；趋势与到期档位读时重放不落列）';
```

**Axiom-Flow 私有 `af_*` 四表**（版本化解析产物与知识点梳理；列级设计正本在本文，实施与迁移归 Axiom-Flow）

### af_books（解析书目快照表）

**用途**：一行＝一册已验证书的只读快照与解析治理状态。保存来源坐标、内容指纹、ingest/解析进度、最近任务结局和生效解析版本；同步 upsert 只更新 Tracker 侧快照列，不触碰 AF 自己的扩展槽。

**涉及模块**：`Axiom-Flow/src/axiom_flow/db/models.py::AfBook`、`db/repositories.py`、`ingest/importer.py`、`orchestrator/jobs.py`、`orchestrator/knowledge.py`；根侧经 8902 HTTP API 透传，不直连本表。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `book_id` | VARCHAR(100) | PK | NOT NULL | 同源 qt_books.book_id | 同源 `qt_books.book_id`；主键不可变 |
| `domain_id` | VARCHAR(32) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `course_id` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `course_name` | VARCHAR(200) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `knowledge_id` | VARCHAR(100) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `title` | VARCHAR(500) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `part` | VARCHAR(32) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `display_title` | VARCHAR(500) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `authors` | JSON | - | NOT NULL，默认 `[]`（应用层） | list[{name, role}] | 应用层默认 `[]`；list[{name, role}] |
| `file_path` | VARCHAR(512) | - | NOT NULL，默认 `''`（建表/应用层） | 数据根相对路径 | 数据根相对路径；不存绝对路径 |
| `doc_kind` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | 书种类两值闭集（同步行 roles 派生）；'' = 未声明 | 闭集 `textbook`/`exercise`/`''`；由 `roles` 派生 |
| `page_count` | INT | - | 可空 | ingest 时计算 |  |
| `sha256` | VARCHAR(64) | - | NOT NULL，默认 `''`（建表/应用层） | ingest 时计算 |  |
| `ingest_status` | VARCHAR(16) | - | NOT NULL，默认 `'none'`（建表/应用层） |  |  |
| `ingested_at` | DATETIME | - | 可空 | NULL = 从未 ingest |  |
| `parse_status` | VARCHAR(24) | IDX | NOT NULL，默认 `'pending'`（建表/应用层） | 解析进度（pending/parsing）；不表达结局 |  |
| `last_parse_result` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | '' = 从未有任务 | 空串＝从未有解析任务 |
| `last_curation_result` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | 最近一次梳理批次结局；'' = 从未梳理 | 空串＝从未梳理；非解析进度列 |
| `pages_done` | INT | - | NOT NULL，默认 `0`（建表/应用层） |  |  |
| `active_job_id` | VARCHAR(64) | - | 可空，默认 `NULL`（应用层） | 生效解析版本 = af_operations.op_id；NULL = 根视图 legacy | 逻辑引用 `af_operations.op_id`；NULL＝根视图 `legacy` |
| `notes` | TEXT | - | 可空 |  |  |
| `meta` | JSON | - | 可空 | 扩展槽；同步 upsert 不得触碰（双写者列域不重叠） | R7；同步 upsert 不得触碰 |
| `synced_at` | DATETIME | - | NOT NULL |  | Tracker 快照同步时刻 |
| `updated_at` | DATETIME | - | NOT NULL |  | AF 侧最近写入时刻 |

`active_job_id` 是生效解析版本的唯一指针，取值指向 `af_operations.op_id`；NULL 表示读取根视图 `legacy`，不是“没有解析过”。

`doc_kind` 只取 `textbook`/`exercise`/空串，由同步行 `roles` 派生；`last_curation_result` 只由梳理批次收尾与启动期归一写。两列由迁移链追加，base 迁移单独不能生成本表完整形状。

`parse_status` 只表达 pending/parsing 进度，任务结局看 `last_parse_result`；`pages_done` 是进度读数，不作版本就绪的唯一判据。

**建表语句**（等价展示 DDL；可执行面＝Axiom-Flow Alembic 完整迁移链）：

```sql
CREATE TABLE IF NOT EXISTS af_books (
  book_id VARCHAR(100) NOT NULL COMMENT '同源 qt_books.book_id',
  domain_id VARCHAR(32) NOT NULL DEFAULT '',
  course_id VARCHAR(64) NOT NULL DEFAULT '',
  course_name VARCHAR(200) NOT NULL DEFAULT '',
  knowledge_id VARCHAR(100) NOT NULL DEFAULT '',
  title VARCHAR(500) NOT NULL DEFAULT '',
  part VARCHAR(32) NOT NULL DEFAULT '',
  display_title VARCHAR(500) NOT NULL DEFAULT '',
  authors JSON NOT NULL COMMENT 'list[{name, role}]',
  file_path VARCHAR(512) NOT NULL DEFAULT '' COMMENT '数据根相对路径',
  doc_kind VARCHAR(16) NOT NULL DEFAULT '' COMMENT '书种类两值闭集（同步行 roles 派生）；'''' = 未声明',
  page_count INT COMMENT 'ingest 时计算',
  sha256 VARCHAR(64) NOT NULL DEFAULT '' COMMENT 'ingest 时计算',
  ingest_status VARCHAR(16) NOT NULL DEFAULT 'none',
  ingested_at DATETIME COMMENT 'NULL = 从未 ingest',
  parse_status VARCHAR(24) NOT NULL DEFAULT 'pending' COMMENT '解析进度（pending/parsing）；不表达结局',
  last_parse_result VARCHAR(16) NOT NULL DEFAULT '' COMMENT ''''' = 从未有任务',
  last_curation_result VARCHAR(16) NOT NULL DEFAULT '' COMMENT '最近一次梳理批次结局；'''' = 从未梳理',
  pages_done INT NOT NULL DEFAULT 0,
  active_job_id VARCHAR(64) COMMENT '生效解析版本 = af_operations.op_id；NULL = 根视图 legacy',
  notes TEXT,
  meta JSON COMMENT '扩展槽；同步 upsert 不得触碰（双写者列域不重叠）',
  synced_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL,
  PRIMARY KEY (book_id),
  KEY ix_af_books_course (course_id),
  KEY ix_af_books_status (parse_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='书目表：QED-Tracker 已验证书目快照 + ingest/解析进度 + 生效版本指针（Axiom-Flow 私有）'
```

### af_operations（操作事件与人工意图表）

**用途**：一行＝一次操作。`event` 是不可变流水，只回答发生过什么；`intent` 是人工当前态，靠 `intent_key` 唯一约束做幂等 upsert。解析行同时就是解析版本：`op_id` 即版本号，`job_id` 必须等于 `op_id`。

**涉及模块**：`Axiom-Flow/src/axiom_flow/db/models.py::AfOperation`、`db/repositories.py`、`orchestrator/jobs.py`、`orchestrator/reparse.py`、`normalize/intents.py`；根侧只经 8902 HTTP API 消费。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `op_id` | VARCHAR(64) | PK | NOT NULL | 事件身份；parse 行的 op_id 就是版本号（产物目录与生效指针按值指它） | 事件身份；parse 行即版本号 |
| `book_id` | VARCHAR(100) | IDX | NOT NULL |  |  |
| `job_id` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（建表/应用层） | parse 行等于 op_id；edit/confirm 行＝绑定版本；kp 行＝取证版本；structure/ingest/sync/purge 行＝'' | parse 行等于 `op_id`；其余按操作语义绑定版本或留空 |
| `op_kind` | VARCHAR(24) | IDX | NOT NULL | 闭集 parse/edit/structure/confirm/ingest/sync/purge/index/kp；kp 批次行＝`gen_batch` 操作，index 无写入口 | 九值闭集，无默认值 |
| `lifecycle` | VARCHAR(16) | - | NOT NULL，默认 `'event'`（建表/应用层） | event=不可变流水（禁作判据）/ intent=人工当前态（唯一合法判据位） | `event`=不可变流水；`intent`=人工当前态 |
| `actor` | VARCHAR(16) | - | NOT NULL，默认 `'human'`（建表/应用层） | human/system/model | 闭集 `human`/`system`/`model` |
| `page_no` | INT | IDX | 可空 | 页坐标；NULL＝不落在具体页 |  |
| `block_index` | INT | - | 可空 | edit 行的块坐标（绑版本） |  |
| `target_id` | VARCHAR(64) | - | NOT NULL，默认 `''`（建表/应用层） | structure 行＝region_id；kp 批次行＝`gen_batch`，不是单个节点 ID；其余 '' |  |
| `intent_key` | VARCHAR(64) | UQ | 可空 | 意图幂等键；event 行恒 NULL（多行 NULL ⇒ 只对意图行生效的唯一索引） | event 行恒 NULL；意图行唯一 |
| `engine` | VARCHAR(24) | - | NOT NULL，默认 `''`（建表/应用层） | parse 行的显式引擎名，无死兜底 |  |
| `pages` | JSON | - | 可空 | parse 行的请求页集；NULL = 全本 | NULL＝全本；非 NULL＝请求页集 |
| `page_count` | INT | - | 可空 | 建任务时的全书页数快照 |  |
| `source_sha256` | VARCHAR(64) | - | NOT NULL，默认 `''`（建表/应用层） | 本版实际源文件指纹 | 本版实际源文件指纹 |
| `parser_signature` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（建表/应用层） | 解析代际签名；'' = 未知代际（只判需重跑，不判过时） | 空串＝未知代际，只判需重跑不判过时 |
| `embedding_signature` | VARCHAR(64) | - | NOT NULL，默认 `''`（建表/应用层） | 检索索引代际签名；建列不创建写入口（守护断言非空计数恒 0） | 无写入口；非空计数恒 0 |
| `render_profile` | VARCHAR(32) | - | NOT NULL，默认 `''`（建表/应用层） | 版本级格式档案（闭集常量）；同代内不允许逐页异构 |  |
| `status` | VARCHAR(16) | IDX | NOT NULL，默认 `'queued'`（建表/应用层） | parse 行六态原值；非 parse 行只用 ok/failed |  |
| `progress` | JSON | - | NOT NULL，默认 `{}`（应用层） | {"parsed":N,"total":M}（被轮询的热列） | 被轮询热列；形状 `{parsed,total}` |
| `failed_pages` | JSON | - | NOT NULL，默认 `[]`（应用层） | 结构化失败页码数组，不截断 | 结构化失败页码数组，不截断 |
| `error` | VARCHAR(500) | - | NOT NULL，默认 `''`（建表/应用层） | 人读摘要 |  |
| `payload` | JSON | - | NOT NULL，默认 `{}`（应用层） | 操作载荷（形状闭集，禁自由键） | 形状闭集，禁自由键 |
| `result` | JSON | - | 可空 | 操作结果读数；NULL＝无额外读数 | NULL＝无额外读数 |
| `note` | VARCHAR(1000) | - | NOT NULL，默认 `''`（建表/应用层） | 人写备注 |  |
| `meta` | JSON | - | 可空 | 扩展槽 | R7；只读不筛，不放密钥与跨项目契约字段 |
| `created_at` | DATETIME | IDX | NOT NULL | 事件发生时刻 | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL | event 行恒等于 created_at | event 行通常恒等于 `created_at`；意图行记录最近改写 |

`op_kind` 闭集为 `parse`/`edit`/`structure`/`confirm`/`ingest`/`sync`/`purge`/`index`/`kp`。
`create_kp_batch()` 写 `op_kind='kp'` 的批次事件行，`target_id` 取该批 `gen_batch`，`job_id` 留作取证版本；
`index` 为保留枚举，不代表存在写入口。

`event` 行恒不参与当前态判据；`intent_key` 在 event 行恒 NULL，利用 MySQL 多行 NULL 可共存特性，使唯一约束只约束意图行。

`embedding_signature` 无写入口，非空行数守护恒为 0；`render_profile` 是版本级格式档案，同代内不允许逐页异构。

本表按 AF 保留约束一律不清理；被生效指针引用的 parse 行、全部 intent 行、在飞行和已确认/被引用的人类资产不可裁剪。

**建表语句**（等价展示 DDL；可执行面＝Axiom-Flow Alembic 完整迁移链）：

```sql
CREATE TABLE IF NOT EXISTS af_operations (
  op_id VARCHAR(64) NOT NULL COMMENT '事件身份；parse 行的 op_id 就是版本号（产物目录与生效指针按值指它）',
  book_id VARCHAR(100) NOT NULL,
  job_id VARCHAR(64) NOT NULL DEFAULT '' COMMENT 'parse 行等于 op_id；edit/confirm 行＝绑定版本；kp 行＝取证版本；structure/ingest/sync/purge 行＝''''',
  op_kind VARCHAR(24) NOT NULL COMMENT '闭集 parse/edit/structure/confirm/ingest/sync/purge/index/kp；kp 批次行＝gen_batch 操作，index 无写入口',
  lifecycle VARCHAR(16) NOT NULL DEFAULT 'event' COMMENT 'event=不可变流水（禁作判据）/ intent=人工当前态（唯一合法判据位）',
  actor VARCHAR(16) NOT NULL DEFAULT 'human' COMMENT 'human/system/model',
  page_no INT COMMENT '页坐标；NULL＝不落在具体页',
  block_index INT COMMENT 'edit 行的块坐标（绑版本）',
  target_id VARCHAR(64) NOT NULL DEFAULT '' COMMENT 'structure 行＝region_id；kp 批次行＝gen_batch，不是单个节点 ID；其余 ''''',
  intent_key VARCHAR(64) COMMENT '意图幂等键；event 行恒 NULL（多行 NULL ⇒ 只对意图行生效的唯一索引）',
  engine VARCHAR(24) NOT NULL DEFAULT '' COMMENT 'parse 行的显式引擎名，无死兜底',
  pages JSON COMMENT 'parse 行的请求页集；NULL = 全本',
  page_count INT COMMENT '建任务时的全书页数快照',
  source_sha256 VARCHAR(64) NOT NULL DEFAULT '' COMMENT '本版实际源文件指纹',
  parser_signature VARCHAR(64) NOT NULL DEFAULT '' COMMENT '解析代际签名；'''' = 未知代际（只判需重跑，不判过时）',
  embedding_signature VARCHAR(64) NOT NULL DEFAULT '' COMMENT '检索索引代际签名；建列不创建写入口（守护断言非空计数恒 0）',
  render_profile VARCHAR(32) NOT NULL DEFAULT '' COMMENT '版本级格式档案（闭集常量）；同代内不允许逐页异构',
  status VARCHAR(16) NOT NULL DEFAULT 'queued' COMMENT 'parse 行六态原值；非 parse 行只用 ok/failed',
  progress JSON NOT NULL COMMENT '{"parsed":N,"total":M}（被轮询的热列）',
  failed_pages JSON NOT NULL COMMENT '结构化失败页码数组，不截断',
  error VARCHAR(500) NOT NULL DEFAULT '' COMMENT '人读摘要',
  payload JSON NOT NULL COMMENT '操作载荷（形状闭集，禁自由键）',
  result JSON COMMENT '操作结果读数；NULL＝无额外读数',
  note VARCHAR(1000) NOT NULL DEFAULT '' COMMENT '人写备注',
  meta JSON COMMENT '扩展槽',
  created_at DATETIME NOT NULL COMMENT '事件发生时刻',
  updated_at DATETIME NOT NULL COMMENT 'event 行恒等于 created_at',
  PRIMARY KEY (op_id),
  UNIQUE KEY uq_af_operations_intent (intent_key),
  KEY ix_af_operations_book (book_id, op_kind, created_at),
  KEY ix_af_operations_version (job_id, page_no),
  KEY ix_af_operations_sig (book_id, parser_signature, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='事件明细表：一次操作一行（解析版本 / 块编辑 / 结构声明 / 确认 / ingest / 同步 / 清除 / 梳理流水）'
```

### af_pages（解析版本页结果索引表）

**用途**：一行＝一个解析版本中的一页，是 AF 全族唯一的结果索引。联合主键 `(book_id, job_id, page_no)` 固定版本作用域；就绪判据只读本表 `status` 与 `af_books.active_job_id`。

**涉及模块**：`Axiom-Flow/src/axiom_flow/db/models.py::AfPage`、`db/repositories.py`、`orchestrator/pipeline.py`、`ingest/artifacts.py`；根侧经 8902 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `book_id` | VARCHAR(100) | PK | NOT NULL |  | 联合主键之一；逻辑引用 `af_books.book_id` |
| `job_id` | VARCHAR(64) | PK | NOT NULL，默认 `'legacy'`（应用层） | 'legacy' = 根视图存量 | 联合主键之一；`legacy`＝根视图 |
| `page_no` | INT | PK | NOT NULL |  | 联合主键之一；PDF 页序 |
| `status` | VARCHAR(16) | - | NOT NULL，默认 `'pending'`（建表/应用层） |  | 应用层默认 `pending`；版本内页状态 |
| `source` | VARCHAR(24) | - | NOT NULL，默认 `''`（建表/应用层） | 实际引擎标识 | 实际解析引擎标识 |
| `quality` | JSON | - | 可空 | 质量信号 | 质量信号 JSON；可空 |
| `error` | VARCHAR(500) | - | NOT NULL，默认 `''`（建表/应用层） |  |  |
| `artifacts` | JSON | - | 可空 | 在位产物索引 {png/md/blocks:{present,bytes,sha256,block_count}}；不作就绪判据 | 只作完整性披露，不作就绪判据 |
| `confirm_state` | VARCHAR(16) | - | NOT NULL，默认 `'unconfirmed'`（建表/应用层） | 版本内人工确认态；不跨版本继承 | 版本内人工确认态，不跨版本继承 |
| `section_kind` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | 页域角色闭集 cover/preface/ack/toc/chapter/appendix/back/other；''＝未判 | 页域角色闭集；空串＝未判 |
| `meta` | JSON | - | 可空 | 扩展槽 | R7；只读不筛，不放密钥与跨项目契约字段 |
| `parsed_at` | DATETIME | - | 可空 |  | NULL＝尚未完成解析 |

`job_id='legacy'` 是根视图哨兵，不是真实解析版本；`af_operations` 内不出现该哨兵。

`artifacts` 只披露 png/md/blocks 的在位性、字节数、哈希与块数，不存正文和绝对路径，也不作就绪判据。

`confirm_state` 是版本内人工确认态，不跨版本继承；`section_kind` 空串表示未判页域。

**建表语句**（等价展示 DDL；可执行面＝Axiom-Flow Alembic 完整迁移链）：

```sql
CREATE TABLE IF NOT EXISTS af_pages (
  book_id VARCHAR(100) NOT NULL,
  job_id VARCHAR(64) NOT NULL COMMENT '''legacy'' = 根视图存量',
  page_no INT NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'pending',
  source VARCHAR(24) NOT NULL DEFAULT '' COMMENT '实际引擎标识',
  quality JSON COMMENT '质量信号',
  error VARCHAR(500) NOT NULL DEFAULT '',
  artifacts JSON COMMENT '在位产物索引 {png/md/blocks:{present,bytes,sha256,block_count}}；不作就绪判据',
  confirm_state VARCHAR(16) NOT NULL DEFAULT 'unconfirmed' COMMENT '版本内人工确认态；不跨版本继承',
  section_kind VARCHAR(16) NOT NULL DEFAULT '' COMMENT '页域角色闭集 cover/preface/ack/toc/chapter/appendix/back/other；''''＝未判',
  meta JSON COMMENT '扩展槽',
  parsed_at DATETIME,
  PRIMARY KEY (book_id, job_id, page_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='结果索引表：一页在一个解析版本内的状态/质量/产物索引/确认态/页域（唯一结果索引）'
```

### af_kp（知识点梳理表）

**用途**：一行＝一个梳理节点，承载书内层级、去重谱系、关系、来源锚点、长文指针、批次与人工确认。`book_id` 是梳理作用域，`job_id` 只作取证溯源，不进作用域键；节点跨解析版本存活。

**涉及模块**：`Axiom-Flow/src/axiom_flow/db/models.py::AfKp`、`db/repositories.py`、`orchestrator/knowledge.py`、`orchestrator/chapter_text.py`、`engines/kp_gateway.py`；根侧经 8902 HTTP API 单向拉取在册行提升进共享主表。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `node_id` | VARCHAR(64) | PK | NOT NULL | 稳定身份 afkp-<hex12>（服务端随机发放，一经发放不可变） | 稳定身份 `afkp-<hex12>`；一经发放不可变 |
| `book_id` | VARCHAR(100) | IDX | NOT NULL | 梳理作用域＝一册书 | 梳理作用域＝一册书 |
| `job_id` | VARCHAR(64) | - | NOT NULL，默认 `''`（建表/应用层） | 取证版本；只作溯源不进作用域键 | 只作取证版本；空串＝人工直填或根视图 |
| `node_kind` | VARCHAR(16) | IDX | NOT NULL，默认 `'point'`（建表/应用层） | outline/point | `outline`/`point`；默认 `point` |
| `parent_id` | VARCHAR(64) | IDX | 可空 | 自引用；NULL 的 point 行＝未归档池 | NULL 的 point 行＝未归档池 |
| `depth` | INT | - | 可空 | outline 1=章 2=节；point 恒 NULL | outline 1=章 2=节；point 恒 NULL |
| `order_hint` | INT | - | 可空 | 目录前序序号／学习顺序提示 |  |
| `name` | VARCHAR(500) | - | NOT NULL | 展示名 |  |
| `norm_key` | VARCHAR(200) | IDX | NOT NULL | 去重键；同父唯一由服务端校验，不建唯一键 | 同父唯一由服务端校验，不建唯一键 |
| `role` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | ''/core/explainer/example |  |
| `type` | VARCHAR(16) | - | NOT NULL，默认 `''`（建表/应用层） | point 行 memory/procedure/concept/design；outline 行必须 '' | point 四分类；outline 必须空串 |
| `summary` | VARCHAR(1000) | - | NOT NULL，默认 `''`（建表/应用层） | 一句话总结；长叙述不落本列 | 上限 1000；长叙述不落本列 |
| `links` | JSON | - | 可空 | [{kind,to,note}]；kind 闭集 | 关系 JSON 例外；kind 五值闭集 |
| `anchors` | JSON | - | 可空 | [{kind,ref_id,page,block_indexes,snippet}] | 页序＝PDF 页序 |
| `narrative_ref` | VARCHAR(200) | - | NOT NULL，默认 `''`（建表/应用层） | 长文数据根相对路径（单段名） | 数据根相对路径单段名；空串＝无 |
| `gen_status` | VARCHAR(16) | IDX | NOT NULL，默认 `'candidate'`（建表/应用层） | draft/candidate/rejected；只有机器写 | `draft`/`candidate`/`rejected`；只有机器写 |
| `confirmed` | INT | - | NOT NULL，默认 `0`（建表/应用层） | 人工确认位；机器恒写 0 | R6 人工位；机器恒写 0 |
| `gen_batch` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（建表/应用层） | 梳理批次（保留最新 2 批的分组键） | 整批复核/清理/回滚的分组键 |
| `model_ref` | VARCHAR(128) | - | NOT NULL，默认 `''`（建表/应用层） | manual/模型名 |  |
| `rev` | INT | - | NOT NULL，默认 `0`（建表/应用层） | 乐观并发序号 | 乐观并发序号 |
| `meta` | JSON | - | 可空 | 扩展槽 | R7；只读不筛，不放密钥与跨项目契约字段 |
| `created_at` | DATETIME | - | NOT NULL |  | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL |  | UTC 时间 |

层级只由 `parent_id` 自引用表达；`links` 是关系 JSON 的明文例外，kind 闭集为 `prerequisite`/`co_requisite`/`explains`/`exemplifies`/`extends`。一旦需要按关系筛选或建唯一键，须重新评审是否升实体列。

`norm_key` 的普通索引不替代同父唯一校验；同父唯一由服务端保证，跨章同名合法。

`confirmed` 是人工确认位，机器路径恒写 0；根侧提升只镜像该位且只升不降，机器不产生共享主表的 `rejected`。

`narrative_ref` 只存数据根下的单段名，长文正文不落本列；`rev` 是乐观并发序号，成功写入自增。

**建表语句**（等价展示 DDL；可执行面＝Axiom-Flow Alembic 完整迁移链）：

```sql
CREATE TABLE IF NOT EXISTS af_kp (
  node_id VARCHAR(64) NOT NULL COMMENT '稳定身份 afkp-<hex12>（服务端随机发放，一经发放不可变）',
  book_id VARCHAR(100) NOT NULL COMMENT '梳理作用域＝一册书',
  job_id VARCHAR(64) NOT NULL DEFAULT '' COMMENT '取证版本；只作溯源不进作用域键',
  node_kind VARCHAR(16) NOT NULL DEFAULT 'point' COMMENT 'outline/point',
  parent_id VARCHAR(64) COMMENT '自引用；NULL 的 point 行＝未归档池',
  depth INT COMMENT 'outline 1=章 2=节；point 恒 NULL',
  order_hint INT COMMENT '目录前序序号／学习顺序提示',
  name VARCHAR(500) NOT NULL COMMENT '展示名',
  norm_key VARCHAR(200) NOT NULL COMMENT '去重键；同父唯一由服务端校验，不建唯一键',
  role VARCHAR(16) NOT NULL DEFAULT '' COMMENT '''''/core/explainer/example',
  type VARCHAR(16) NOT NULL DEFAULT '' COMMENT 'point 行 memory/procedure/concept/design；outline 行必须 ''''',
  summary VARCHAR(1000) NOT NULL DEFAULT '' COMMENT '一句话总结；长叙述不落本列',
  links JSON COMMENT '[{kind,to,note}]；kind 闭集',
  anchors JSON COMMENT '[{kind,ref_id,page,block_indexes,snippet}]',
  narrative_ref VARCHAR(200) NOT NULL DEFAULT '' COMMENT '长文数据根相对路径（单段名）',
  gen_status VARCHAR(16) NOT NULL DEFAULT 'candidate' COMMENT 'draft/candidate/rejected；只有机器写',
  confirmed INT NOT NULL DEFAULT 0 COMMENT '人工确认位；机器恒写 0',
  gen_batch VARCHAR(64) NOT NULL DEFAULT '' COMMENT '梳理批次（保留最新 2 批的分组键）',
  model_ref VARCHAR(128) NOT NULL DEFAULT '' COMMENT 'manual/模型名',
  rev INT NOT NULL DEFAULT 0 COMMENT '乐观并发序号',
  meta JSON COMMENT '扩展槽',
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL,
  PRIMARY KEY (node_id),
  KEY ix_af_kp_book (book_id, node_kind, gen_status),
  KEY ix_af_kp_parent (parent_id),
  KEY ix_af_kp_batch (gen_batch),
  KEY ix_af_kp_norm (book_id, node_kind, norm_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='知识点表：章／节／知识点的当前结论（层级靠 parent_id、关系靠 links、并发靠 rev）'
```

### qt_knowledge（教程与课程延展资料归类表）

**用途**：一行＝一套教程或一组课程延展资料归类。承载套级简介、学习阶段、教材/习题集/平行读物引用数组和审阅状态，为资源检索、补书与课程组合提供结构化依据。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QtKnowledge`、`db/knowledge_repository.py`、`application/knowledge_import.py`、`application/tutorial_pool.py`、`api/main.py`；根侧经 8901 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `knowledge_id` | VARCHAR(32) | PK | NOT NULL | 教程标识（主键）：kt-{课程缩写}-{set_no}，服务端生成 | `kt-{course}-{set_no}`；主键不可变 |
| `course_id` | VARCHAR(64) | IDX | NOT NULL | 所属课程标识（对齐 `qed_course.course_id` 宽度） | 逻辑引用 `qed_course.course_id` |
| `kind` | VARCHAR(24) | - | NOT NULL | 教程类型：tutorial=一套教程；other_material=课程延展资料归类 | 无默认值；`tutorial`/`other_material` |
| `set_no` | VARCHAR(4) | - | NOT NULL，默认 `''`（应用层） | 套标记：1~4=中文套号；en=英文对照；空串=资料行 | 1~4/en/空串 |
| `name` | VARCHAR(128) | - | NOT NULL，默认 `''`（应用层） | 教程名：格式「教程N：作者《书名》」 |  |
| `position` | VARCHAR(24) | - | NOT NULL | 学习阶段（套级）：beginner/intermediate/advanced/comprehensive/elective |  |
| `intro` | TEXT | - | NOT NULL | 套级简介（散文，120~350字） |  |
| `textbook_ref` | JSON | - | NOT NULL，默认 `[]`（应用层） | 教材引用数组 |  |
| `exercise_ref` | JSON | - | 可空 | 习题集引用数组；NULL=教材含习题 |  |
| `parallel_ref` | JSON | - | 可空 | 平行读物引用数组 |  |
| `status` | VARCHAR(24) | IDX | NOT NULL，默认 `'draft'`（应用层） | 审阅状态：draft=探索中；confirmed=定稿 | 应用层默认 `draft`；人工定稿转 `confirmed` |
| `confirmed_at` | DATETIME | - | 可空 | 人工定稿时间 | NULL＝未定稿 |
| `notes` | TEXT | - | 可空 | 审阅备注或退役说明（人读散文） |  |
| `meta` | JSON | - | 可空 | 扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键 | R7；只读不筛 |
| `created_at` | DATETIME | - | NOT NULL | 创建时间 | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL | 最后更新时间 | UTC 时间 |

本表与共享 `qed_knowledge_point` 语义不同且无引用关系：前者是教程/资料集合，后者是知识点主数据。

`kind` 取 `tutorial`/`other_material`，ORM 不设默认值；`status` 两态 `draft`→`confirmed`，`confirmed_at` 只在人工定稿时写。

`textbook_ref`/`exercise_ref`/`parallel_ref` 是引用数组，不复制资源主行；题源配对由消费方按这些引用解析。

**建表语句**（等价展示 DDL；可执行面＝QED-Tracker `models.py` + `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qt_knowledge (
  knowledge_id VARCHAR(32) NOT NULL COMMENT '教程标识（主键）：kt-{课程缩写}-{set_no}，服务端生成',
  course_id VARCHAR(64) NOT NULL COMMENT '所属课程标识（对齐 `qed_course.course_id` 宽度）',
  kind VARCHAR(24) NOT NULL COMMENT '教程类型：tutorial=一套教程；other_material=课程延展资料归类',
  set_no VARCHAR(4) NOT NULL COMMENT '套标记：1~4=中文套号；en=英文对照；空串=资料行',
  name VARCHAR(128) NOT NULL COMMENT '教程名：格式「教程N：作者《书名》」',
  position VARCHAR(24) NOT NULL COMMENT '学习阶段（套级）：beginner/intermediate/advanced/comprehensive/elective',
  intro TEXT NOT NULL COMMENT '套级简介（散文，120~350字）',
  textbook_ref JSON NOT NULL COMMENT '教材引用数组',
  exercise_ref JSON COMMENT '习题集引用数组；NULL=教材含习题',
  parallel_ref JSON COMMENT '平行读物引用数组',
  status VARCHAR(24) NOT NULL COMMENT '审阅状态：draft=探索中；confirmed=定稿',
  confirmed_at DATETIME COMMENT '人工定稿时间',
  notes TEXT COMMENT '审阅备注或退役说明（人读散文）',
  meta JSON COMMENT '扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (knowledge_id),
  KEY ix_qt_knowledge_course_id (course_id),
  KEY ix_qt_knowledge_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='教程表：登记一套教程或一组课程延展资料，承载套级简介与教材/习题集/平行读物引用数组，指引资源检索与补书决策'
```

### qt_books（资源库表）

**用途**：一行＝一个资源（书本/论文/博客/网页）。选用状态、下载生命周期、持有状态与内容身份分列承载；文件路径、哈希、字节数和页数在确定性下载/校验成功后写入。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QtBook`、`application/books.py`、`application/resources.py`、`application/reconcile.py`、`inventory.py`、`db/schema.py`；根侧经 8901 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `book_id` | VARCHAR(100) | PK | NOT NULL | 资源标识（主键）：{课程缩写}-b{NN}，服务端生成 | 服务端生成；主键不可变 |
| `title` | VARCHAR(256) | - | NOT NULL | 资源名称（真实名称，支持 zh/en） |  |
| `original_title` | VARCHAR(256) | - | 可空 | 原题（外文原版书名，支撑原版检索；无则 NULL） | NULL＝无外文原题 |
| `part` | VARCHAR(8) | - | NOT NULL，默认 `''`（应用层） | 卷标识：空串=单卷本；上册/下册/Vol.1~3 |  |
| `authors` | JSON | - | NOT NULL，默认 `[]`（应用层） | 作者列表：[{name, role:"author\|translator"}] | list[{name, role}]；role 为 author/translator |
| `publisher` | VARCHAR(128) | - | NOT NULL，默认 `''`（应用层） | 出版社名称 |  |
| `edition` | VARCHAR(64) | - | NOT NULL，默认 `''`（应用层） | 版本/版次 |  |
| `year` | INT | - | 可空 | 出版年份（未知填 NULL） |  |
| `language` | VARCHAR(8) | - | NOT NULL | 主要语言：zh/en |  |
| `roles` | JSON | - | NOT NULL，默认 `[]`（应用层） | 书籍角色：textbook/exercises/solutions | 书籍角色；与 `kind` 正交 |
| `kind` | VARCHAR(16) | IDX | NOT NULL，默认 `'book'`（应用层） | 开放资源类别：book/paper/blog/webpage | 开放类别；应用层默认 `book` |
| `status` | VARCHAR(24) | IDX | NOT NULL，默认 `'candidate'`（应用层） | 选用状态：candidate=候选；decided=选用；parallel=平行读物；retired=退役 | candidate/decided/parallel/retired |
| `download_state` | VARCHAR(16) | IDX | NOT NULL，默认 `'none'`（应用层） | 下载生命周期，与 `status` 正交；仅 `status=decided` 可操作：none/downloading/downloaded/verified/failed | none/downloading/downloaded/verified/failed |
| `retire_reason` | VARCHAR(500) | - | NOT NULL，默认 `''`（应用层） | 退役原因（retired 时必填） |  |
| `holding` | VARCHAR(8) | IDX | NOT NULL，默认 `'missing'`（应用层） | 持有状态：owned=已到手；missing=未持有 | owned/missing；与下载状态正交 |
| `file_path` | VARCHAR(512) | - | 可空 | PDF 文件路径（数据根相对） | 数据根相对路径；NULL＝未落盘 |
| `sha256` | VARCHAR(64) | IDX | 可空 | 文件内容 SHA-256 小写十六进制；同内容多书可重复 | 普通索引；同内容多书可重复 |
| `size_bytes` | BIGINT | - | 可空 | 文件字节数 | BIGINT；NULL＝未知 |
| `page_count` | INT | - | 可空 | PDF 页数（下载校验的三项比较之一） |  |
| `priority` | INT | IDX | 可空 | 补书优先级：0=P0/1=P1/2=P2/NULL | 0=P0/1=P1/2=P2/NULL |
| `notes` | TEXT | - | 可空 | 备注（人读散文） |  |
| `meta` | JSON | - | 可空 | 扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键 | R7；只读不筛 |
| `domain_id` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（应用层） | 所属领域标识（对齐 `qed_domain.domain_id` 宽度） | 逻辑引用 `qed_domain.domain_id` |
| `course_id` | VARCHAR(64) | IDX | NOT NULL，默认 `''`（应用层） | 落位课程标识：空串=领域级（归属见 domain_id）；论文 pick 逐条落位 | 空串＝领域级资源 |
| `created_at` | DATETIME | - | NOT NULL | 创建时间 | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL | 最后更新时间 | UTC 时间 |

`kind` 是开放资源类别，采用 `book`/`paper`/`blog`/`webpage`；`roles` 是书籍角色 `textbook`/`exercises`/`solutions`，两者正交。

`status` 与 `download_state` 正交；只有 `status='decided'` 才进入下载操作，`holding` 只表达 owned/missing。

`sha256` 是普通索引而非唯一键：同内容多书可重复，去重查询按 `created_at` 取首行；`file_path` 只存数据根相对路径。

`meta` 可空且只读不筛；应用层不得依赖它承担跨项目契约字段。

**建表语句**（等价展示 DDL；可执行面＝QED-Tracker `models.py` + `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qt_books (
  book_id VARCHAR(100) NOT NULL COMMENT '资源标识（主键）：{课程缩写}-b{NN}，服务端生成',
  title VARCHAR(256) NOT NULL COMMENT '资源名称（真实名称，支持 zh/en）',
  original_title VARCHAR(256) COMMENT '原题（外文原版书名，支撑原版检索；无则 NULL）',
  part VARCHAR(8) NOT NULL COMMENT '卷标识：空串=单卷本；上册/下册/Vol.1~3',
  authors JSON NOT NULL COMMENT '作者列表：[{name, role:"author\|translator"}]',
  publisher VARCHAR(128) NOT NULL COMMENT '出版社名称',
  edition VARCHAR(64) NOT NULL COMMENT '版本/版次',
  year INT COMMENT '出版年份（未知填 NULL）',
  language VARCHAR(8) NOT NULL COMMENT '主要语言：zh/en',
  roles JSON NOT NULL COMMENT '书籍角色：textbook/exercises/solutions',
  kind VARCHAR(16) NOT NULL COMMENT '开放资源类别：book/paper/blog/webpage',
  status VARCHAR(24) NOT NULL COMMENT '选用状态：candidate=候选；decided=选用；parallel=平行读物；retired=退役',
  download_state VARCHAR(16) NOT NULL COMMENT '下载生命周期（与 status 正交，仅 status=decided 可操作）：none/downloading/downloaded/verified/failed',
  retire_reason VARCHAR(500) NOT NULL COMMENT '退役原因（retired 时必填）',
  holding VARCHAR(8) NOT NULL COMMENT '持有状态：owned=已到手；missing=未持有',
  file_path VARCHAR(512) COMMENT 'PDF 文件路径（数据根相对）',
  sha256 VARCHAR(64) COMMENT '文件内容 SHA-256 小写十六进制（同内容多书可重复，普通索引）',
  size_bytes BIGINT COMMENT '文件字节数',
  page_count INT COMMENT 'PDF 页数（下载校验的三项比较之一）',
  priority INT COMMENT '补书优先级：0=P0/1=P1/2=P2/NULL',
  notes TEXT COMMENT '备注（人读散文）',
  meta JSON COMMENT '扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域标识（对齐 `qed_domain.domain_id` 宽度）',
  course_id VARCHAR(64) NOT NULL COMMENT '落位课程标识：空串=领域级（归属见 domain_id）；论文 pick 逐条落位',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (book_id),
  KEY ix_qt_books_sha256 (sha256),
  KEY ix_qt_books_kind (kind),
  KEY ix_qt_books_status (status),
  KEY ix_qt_books_download_state (download_state),
  KEY ix_qt_books_holding (holding),
  KEY ix_qt_books_priority (priority),
  KEY ix_qt_books_domain_id (domain_id),
  KEY ix_qt_books_course_id (course_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='资源库表：域级资源库，登记一个资源（书本/论文/博客/网页，kind 区分）的选用状态与持有状态，承载补书优先级；下载执行由 qt_sources 承载'
```

### qt_sources（下载渠道尝试表）

**用途**：一行＝一次下载渠道尝试，挂接资源主行并记录检索关键词、页面/下载地址、成败与尝试时间。失败尝试留痕但不作为资源事实；来源适配器只搜索和解析地址，确定性服务负责写入、校验、哈希与去重。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QtSource`、`downloader.py`、`providers/`、`application/book_fetch.py`、`db/schema.py`；根侧经 8901 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `source_id` | VARCHAR(100) | PK | NOT NULL | 渠道标识（主键） | 一次渠道尝试的身份 |
| `book_id` | VARCHAR(100) | FK/IDX | NOT NULL | 所属书籍 | 物理外键；与 `qt_books.book_id` 等宽 |
| `channel` | VARCHAR(24) | - | NOT NULL | 渠道（manual=人工；internet_archive=互联网档案馆；open_library=开放图书馆；google_books=谷歌图书；libgen_li=图书馆链接） | manual/internet_archive/open_library/google_books/libgen_li |
| `provider_id` | VARCHAR(200) | - | NOT NULL，默认 `''`（应用层） | 提供方标识 |  |
| `page_url` | VARCHAR(1000) | - | NOT NULL，默认 `''`（应用层） | 页面地址 |  |
| `download_url` | VARCHAR(1000) | - | NOT NULL，默认 `''`（应用层） | 下载地址 |  |
| `file_keywords` | VARCHAR(500) | - | NOT NULL，默认 `''`（应用层） | 检索关键词 |  |
| `ok` | TINYINT | - | NOT NULL，默认 `0`（应用层） | 是否成功（1=成功；0=失败） | Boolean→TINYINT；1=成功，0=失败 |
| `note` | VARCHAR(1000) | - | NOT NULL，默认 `''`（应用层） | 备注 |  |
| `attempted_at` | DATETIME | - | NOT NULL | 尝试时间 | 渠道尝试时刻 |

`book_id` 引用 `qt_books.book_id`；引用列与被引用列必须等宽，重建外键前按本文件核对。

`ok` 在 ORM 是 Boolean，MySQL 展示类型为 TINYINT；应用层默认 0，只有确定性下载/校验链路可写 1。

`page_url`/`download_url` 是渠道事实，不是资源主行的文件路径；模型评估只留痕，不得直接触发下载。

**建表语句**（等价展示 DDL；可执行面＝QED-Tracker `models.py` + `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qt_sources (
  source_id VARCHAR(100) NOT NULL COMMENT '渠道标识（主键）',
  book_id VARCHAR(100) NOT NULL COMMENT '所属书籍',
  channel VARCHAR(24) NOT NULL COMMENT '渠道（manual=人工；internet_archive=互联网档案馆；open_library=开放图书馆；google_books=谷歌图书；libgen_li=图书馆链接）',
  provider_id VARCHAR(200) NOT NULL COMMENT '提供方标识',
  page_url VARCHAR(1000) NOT NULL COMMENT '页面地址',
  download_url VARCHAR(1000) NOT NULL COMMENT '下载地址',
  file_keywords VARCHAR(500) NOT NULL COMMENT '检索关键词',
  ok TINYINT NOT NULL COMMENT '是否成功（1=成功；0=失败）',
  note VARCHAR(1000) NOT NULL COMMENT '备注',
  attempted_at DATETIME NOT NULL COMMENT '尝试时间',
  PRIMARY KEY (source_id),
  KEY ix_qt_sources_book (book_id),
  CONSTRAINT qt_sources_ibfk_1 FOREIGN KEY (book_id) REFERENCES qt_books (book_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='下载渠道尝试表：一次渠道尝试一行，记录地址、检索词与成败；失败留痕不展示'
```

### qt_tasks（后台任务表）

**用途**：一行＝一个后台任务，替代旧 `meta/tasks/` JSON 事实源。承载任务类型、参数、queued/running/succeeded/failed 状态、进度、消息、结果与错误，供根侧任务适配按 `task_id` 回读。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QtTask`、`db/tasks_repository.py`、`api/tasks.py`、`orchestration/runner.py`；根侧经 8901 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `task_id` | VARCHAR(100) | PK | NOT NULL | 任务标识（主键） | 根侧任务适配的回读句柄 |
| `type` | VARCHAR(50) | IDX | NOT NULL | 任务类型 |  |
| `status` | VARCHAR(24) | IDX | NOT NULL | 状态（queued/running/succeeded/failed） | queued/running/succeeded/failed |
| `params` | JSON | - | NOT NULL | 任务参数 | 任务参数 JSON；应用层保证形状 |
| `progress` | INT | - | NOT NULL，默认 `0`（应用层） | 进度（0-100） | 0-100；应用层默认 0 |
| `message` | TEXT | - | NOT NULL，默认 `''`（应用层） | 状态消息 |  |
| `result` | JSON | - | 可空 | 成功结果 | NULL＝无成功结果 |
| `error` | TEXT | - | NOT NULL，默认 `''`（应用层） | 失败错误信息 | 应用层默认空串；不得含密钥 |
| `created_at` | DATETIME | - | NOT NULL | 创建时间 | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL | 最后更新时间 | UTC 时间 |

`params` 与 `result` 是任务载荷，不是跨项目契约；`progress` 应用层默认 0，状态终态为 succeeded/failed。

只有终态作业行可按所有权方保留口径裁剪；在飞行任务不可裁剪，删除前须保留计数与时间范围。

**建表语句**（等价展示 DDL；可执行面＝QED-Tracker `models.py` + `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qt_tasks (
  task_id VARCHAR(100) NOT NULL COMMENT '任务标识（主键）',
  type VARCHAR(50) NOT NULL COMMENT '任务类型',
  status VARCHAR(24) NOT NULL COMMENT '状态（queued/running/succeeded/failed）',
  params JSON NOT NULL COMMENT '任务参数',
  progress INT NOT NULL COMMENT '进度（0-100）',
  message TEXT NOT NULL COMMENT '状态消息',
  result JSON COMMENT '成功结果',
  error TEXT NOT NULL COMMENT '失败错误信息',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (task_id),
  KEY ix_qt_tasks_status (status),
  KEY ix_qt_tasks_type (type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='后台任务表：一行一个任务，承载参数、状态、进度、结果与错误'
```

### qt_selections（论文选择报告表）

**用途**：一行＝一个论文选择报告。实体列只承载索引/排序键，报告快照折进 `payload`；仓储层维持 dict-in/dict-out，读出时把 payload 摊平回顶层，外部报告形状不因折列而改变。

**涉及模块**：`QED-Tracker/src/qed_tracker/db/models.py::QtSelection`、`db/selection_repository.py`、`application/papers.py`、`providers/paper_advisor.py`；根侧经 8901 HTTP API 透传。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `selection_id` | VARCHAR(100) | PK | NOT NULL | 选择报告标识（主键） | 选择报告身份 |
| `schema_version` | INT | - | NOT NULL | Schema 版本号（3=payload 形态） | 3=payload 形态 |
| `status` | VARCHAR(24) | IDX | NOT NULL | 状态（planning/no_candidates/ranked/no_recommendations/failed） | 五态闭集 |
| `created_at` | DATETIME | IDX | NOT NULL | 创建时间 | UTC 时间 |
| `updated_at` | DATETIME | - | NOT NULL | 最后更新时间 | UTC 时间 |
| `payload` | JSON | - | NOT NULL，默认 `{}`（应用层） | 报告快照：profile/temporary_goal/allowed_categories/search_plan/search_failures/excluded_existing/candidates/assessments/recommendations/model/downloads/error | 报告快照；应用层默认 `{}`；整表保留 |

`payload` 位于 `updated_at` 之后；`to_dict()` 跳过实体 payload 列后执行 `result.update(self.payload or {})`，保持旧报告顶层字段。

本表是数据源表而非纯流水：`downloaded_arxiv_ids()` 从全表 `payload.downloads` 派生论文去重集，因此整表不进入按时间裁剪窗口。

`status` 取 planning/no_candidates/ranked/no_recommendations/failed；`schema_version=3` 表示 payload 形态。

**建表语句**（等价展示 DDL；可执行面＝QED-Tracker `models.py` + `create_all`/`ensure_schema`）：

```sql
CREATE TABLE IF NOT EXISTS qt_selections (
  selection_id VARCHAR(100) NOT NULL COMMENT '选择报告标识（主键）',
  schema_version INT NOT NULL COMMENT 'Schema 版本号（3=payload 形态）',
  status VARCHAR(24) NOT NULL COMMENT '状态（planning/no_candidates/ranked/no_recommendations/failed）',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  payload JSON NOT NULL COMMENT '报告快照：profile/temporary_goal/allowed_categories/search_plan/search_failures/excluded_existing/candidates/assessments/recommendations/model/downloads/error',
  PRIMARY KEY (selection_id),
  KEY ix_qt_selections_status (status),
  KEY ix_qt_selections_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='论文选择报告表：一行一个报告，实体列承载索引/排序键，报告快照折进 payload JSON'
```

## 六、表族实施与同步契约

### 6.1 正本关系

- **全库 16 表以本文为唯一列级设计正本**：列名、列序、类型、可空性、默认值语义、注释、索引与约束只在本文定义；运行代码、迁移和子项目文档不得另立列级正本。
- **建表面不转移所有权**：`qed_domain`/`qed_course` 与 `qt_*` 的可执行面在 QED-Tracker，`af_*` 在 Axiom-Flow Alembic，两张共享表与三张根私有表在根侧代码。
- **根私有 `qe_*` 三表**本文同样是正本，两项目不读不写（R2）；三表即「课程学习一张 ＋ 课后练习两张」，学习者面与内容面的分账只在 `owner` 列，不跨族暴露。
- **子项目数据库文档是实现说明**：保留列清单或 DDL 时必须声明为实现镜像，随 ORM／迁移同步，不替代本文；镜像与建表面漂移时以实现代码为运行事实并同批修正文档。
- **共享主表加列的跨项目口径**：`qed_knowledge_point` 的 `aliases`／`narrative_ref`／`angles` 对 8901/8902 是追加式且只读方零破坏；仅通知不函。人工确认位 `confirm_state` 与平面判别列 `plane` 同口径。根私有族变更只改本文与根代码，不通知两子项目。

### 6.2 同步矩阵

同步粒度＝**表信息与列级形状**。所有权方实施，根统一登记；任何表级或列级变化均不得绕过本文。

| 变更类型 | 发起方 | 必须同步的内容 | 实施与放行 |
| --- | --- | --- | --- |
| 共享 `qed_*` 列级／索引／注释变更 | 根或消费方 | 本文、接口契约（若语义变化）、消费方通知 | 受托两表由 Tracker 落地；根所属两表由根代码落地；生产 DDL 属人工窗口 |
| 根私有 `qe_*` 变更 | 根 | 本文与根代码 DDL 同批 | 根侧 `ensure_tables()`；两子项目无读写权 |
| `af_*` 列级变化 | Axiom-Flow | 本文五章、AF ORM／Alembic、AF 实现镜像与测试 | AF 实施；服务不自动迁移；生产升级属人工窗口 |
| `qt_*` 列级变化 | QED-Tracker | 本文五章、Tracker ORM／schema、Tracker 实现镜像与测试 | Tracker 实施；已有生产表按人工窗口先备份、先 ALTER、后改模型 |
| 任一族表级变化（改名／新增／删除） | 所有权方 | 本文总览、关系视图、读写矩阵、角色分类与守护数值 | 所有权方执行，根侧联调验收 |
| 库结构与设计偏差（宽度、物理列序、迁移位置） | 任一方发现 | 在所有权方迁移记录中登记；设计正文不回写临时读数 | 按所有权与生产人工窗口处置 |

### 6.3 两族实施路由

| 族 | 表数 | 列级设计正本 | 建表面 | 根侧消费方式 |
| --- | --- | --- | --- | --- |
| `af_*` | 4 | 本文五章 | Alembic 线性链；服务不自动迁移 | 经 8902 HTTP API 透传；提升腿语义见 [parsing-flow.md](../design/parsing-flow.md) |
| `qt_*` | 5 | 本文五章 | 无迁移链；`models.py` 即 schema，`create_all`/`ensure_schema` 建表 | 经 8901 HTTP API 透传，不直连（R2） |

### 6.4 同步验收

- **机械守护**：总览、关系视图、读写矩阵与角色分类覆盖全库 16 表；16 表字段明细与建表面同列同序；11 表展示 DDL 与 ORM 的列名·列序·类型·可空性一致；九张私有表在本文有完整列级小节。
- **逐字与等价两类判据不混用**：五张根侧表 DDL 与代码渲染结果逐字相等；其余 11 表只机械核对列形状，默认值、索引、外键与注释由所有权方人工复核。
- **子项目镜像验收**：Tracker 与 AF 数据库文档必须指向本文、声明实现镜像，且不再自称列级唯一正本。
- **表级或列级变化以本文与实现同批更新为完成标志**；仅改子项目文档或仅改库均视为同步未完成。
- 跨仓引用写纯路径；仓库内相对链接由链接守护校验。

## 七、变更与运维规范

### 7.1 变更顺序

跨项目影响面降序＝**共享 `qed_*` → 根私有 `qe_*` → `af_*` → `qt_*`**（阅读顺序即变更权重）。

| 对象 | 变更前置动作 | 执行面 |
| --- | --- | --- |
| 共享 `qed_*` schema | 先改本文与接口契约，通知消费方并登记跨项目请求，再由所有权方执行迁移（R3） | 受托两表由 QED-Tracker 落地；根所属两表由根侧代码落地；生产库 DDL 属人工窗口 |
| 根私有 `qe_*` schema | 本文与代码 DDL **同批**（逐字对齐守护锁死） | 根侧 `ensure_tables()` 幂等建表；工作库按 7.3 档位处理 |
| `af_*` / `qt_*` 列级 | 先改本文；涉及跨服务语义时同批改接口契约并通知消费方 | 所有权方同步 ORM／迁移与实现镜像，再执行建表面 |
| `af_*` / `qt_*` 表级（改名／新增／删除） | 对方通知根，本文总览行与读写矩阵行同批随步（6.2） | 对方执行，根侧只改本文 |
| 索引与列注释（存量表） | 本文与代码同批；追加式 ALTER | 根侧 `ensure_indexes()`/`ensure_comments()` 幂等补齐 |

### 7.2 追加式演进与列序口径

- 存量表只做**追加式** ALTER（加列、加索引、改注释）：不重排既有列、不改列名、不缩宽度。
- 追加导致的物理列序差异属预期；本文以声明序为设计正本，消费方不得依赖物理列位置。
- 新列一律可空或带应用层默认值，避免存量行写失败；确需 NOT NULL 的新列分两步（先可空回填、
  再收紧约束）。
- 改类型、改宽度、删列视为**破坏性变更**：先改本文与消费方，再择人工窗口执行，且必须临时备份。

### 7.3 schema 重建档位

判据是**数据可再生性**。档位归属以本文为唯一事实源，各仓库技能与私有表文档只放指针；
逐表角色归属见 4.5。

| 档位 | 判据 | 表族归属 | schema 变更做法 |
| --- | --- | --- | --- |
| 自由重建档 | 数据可自动或低成本再生 | 工作库 `qed_test`、纯日志账目表 | 改模型 → DROP+CREATE 重建或建表面自愈；免四步窗口、免备份 |
| **有外部写方例外档** | 本仓库建表但别的项目也在直写，重建即毁他项目历史 | `qed_llm_calls` | 只做追加式 ALTER（加列／加索引／改注释）；绝不 DROP 重建 |
| 备份确认档 | 再生昂贵或原件不可重得 | 解析产物登记 `af_*`、下载原件与登记、知识点树与练习数据、学习记录中的人工位 | 临时备份 → 用户确认 → 重建；备份只为本次回滚窗口存在，验收后清理 |
| 生产库红线 | — | 生产 `qed` 库 | 任何 schema 变更均属人工窗口 |

- 判不清先按备份确认档走，降档须用户裁决。
- `qe_learning` 同时含可再生的 course 行与不可再生的人工位，整表按备份确认档处理。
- `qed_knowledge_point` 与 `qe_question`／`qe_attempt`／`qe_learning` 可删除重建，但重建前的备份确认
  与生产人工窗口不可免。

### 7.4 建表与幂等维护

- **同一张表只有一个列级设计正本，但可执行建表面不止一种形态**：共享 `qed_domain`/`qed_course`
  在 QED-Tracker 的 ORM 建表面，其余共享两表与根私有三表在根侧，`qt_*` 私有表在 QED-Tracker，
  `af_*` 在其迁移链；兼容兜底不得反过来覆盖本文。
- 根侧：DDL 常量 + `ensure_tables()` 由首个相关端点请求懒建，启动路径不触碰 MySQL；
  根不引入迁移框架（R10）。
- QED-Tracker 的 `qed_llm_calls` 兼容建表通路只供独立启动；它是兼容兜底，**不是设计正本**，
  其形状不得替代本文，列、类型、索引与 collation 差异由所有权方对齐。
- 补列／补索引／补注释以各建表面的既有幂等规则执行，绝不隐式 DROP；按 `information_schema`
  探查的维护路径不自动修正未声明对象的类型、索引或 collation 漂移。
- 表级注释与列注释是设计的一部分；Axiom-Flow 使用线性迁移链，服务不自动迁移。

### 7.5 四步迁移窗口（共享表形状变更）

共享表在生产库改形状按固定四步执行；任一步失败即停在原地，不回滚已成功的步骤。

| 步 | 动作 | 完成判据 |
| --- | --- | --- |
| 1 | 临时备份目标表（单表 dump，落 `dataset/backups/YYYY-MM-DD-<任务标识>/`） | 备份文件存在且可导回 |
| 2 | 执行 ALTER（追加式，见 7.2） | `information_schema` 实查列名·类型·可空性与本文一致 |
| 3 | 同批同步建表面（ORM 模型或根侧 DDL 常量）与本文逐列定义、建表语句 | 逐字／等价对齐守护绿 |
| 4 | 跑建表面自愈与冒烟（幂等建表、注释与索引补齐、相关端点实测） | 端点 200 且行数核验通过 |

- 备份只为本次回滚窗口存在，验收确认后全部清理，不留残留。
- 工作库 `qed_test` 走自由重建档时免第 1 步（DROP+CREATE 即可）。
- 生产库执行属人工窗口：agent 只出命令原文与核验判据，不自行执行。

### 7.6 命名与库内改名规则

- 表族前缀即所有权（R1）；根私有表族使用 `qe_*`，不再使用 `qed_learn_*`／`qe_learn_*`。
- 表名变更不动列形状与语义。目标名未实存且旧名表有数据时直接 `RENAME TABLE`；目标名已实存时，
  先迁移旧表数据再删除旧表，空旧表可直接删除后由懒建重建。
- `RENAME TABLE` 不改存量表排序规则；改名后的形状归一仍按 7.2 与 7.5 核验。
- 根私有学习族固定为 `qe_learning`／`qe_question`／`qe_attempt` 三张；学习记录按 `target_kind`
  单表继承，复习调度由 `qe_attempt` 读时重放，不另立节点表、候选池表或调度表。
- 已退出表名的数据处置按是否含不可再生人工位分流：无独有信息时备份后整表删除；含人工位时先迁入
  目标表，映射解析不出即停在原地报人工；需要保留取证的行先导出黄金样本再删除。
- 生产 `qed` 库的建表、ALTER、改名与索引变更均属人工窗口。

### 7.7 敏感字段与连接配置

- 数据库密码绝不下发到任何接口响应、日志或异常信息（R11）。
- 配置中心 `/config/database` 只返回 host/port/name/user/configured/reachable/reason；`reachable`
  为启动时真实连接探测快照（3s 超时），未配置密码不探测。
- 可承载自由文本的列（`model_ref`、`judge_note`、`error`、`meta`、`prompt`、`response`）不得写入
  密钥与个人信息（R7、R11）。
- 连接变量 `QED_DB_HOST`/`QED_DB_PORT`/`QED_DB_NAME`/`QED_DB_USER`/`QED_DB_PASSWORD` 的默认值与
  说明以 [project-configuration.md](../design/project-configuration.md) 变量表为唯一事实源，
  本文不复制。

### 7.9 账本与作业表的保留期口径

治理对象＝`qed_llm_calls`（调用账）、`qt_tasks`（后台作业）、`qt_selections`（论文选择报告）与
`af_operations`（解析与编辑事件流）。本节回答**什么时候裁剪**，7.3 回答**能不能重建**，
[storage-conventions.md](../standards/storage-conventions.md) 回答盘上文件与备份的清理。

- **不设固定天数，只设触发条件**：表体积 ≥ 1 GB、行数 ≥ 10 万、消费端点延迟可辨识劣化，
  或备份／迁移窗口因表体积无法完成时，另立任务处置；写入路径不得挂自动清理。
- **不可裁剪对象**：未到终态的作业行、被生效指针或跨表句柄引用的行、派生集合的输入表，
  以及已确认或被引用的人工资产。`qt_selections` 以全表 `payload.downloads` 派生论文去重集，
  因此整表不进入按时间裁剪窗口。
- **分表口径**：
  - `qed_llm_calls` 按行删除终态流水，绝不 DROP 重建；删除前在台账记录计数与时间范围。
  - `qt_tasks` 只裁剪终态作业行；保留窗与执行由 QED-Tracker 所有权方确定。
  - `qt_selections` 整表保留；`af_operations` 与 `af_kp` 不自动清理，任何处置先经只读盘点、
    用户批准与逐表备份确认。
- **归档形态**：库内不建历史表、不设归档区。需要留证的批次以单表 dump 落
  `dataset/backups/YYYY-MM-DD-<任务标识>`，只为本次回滚窗口存在，验收后清理。
- **生产库红线**：生产 `qed` 库的任何 DELETE 属人工窗口，随发布批次执行。

## 八、守护与验证

| 守护 | 判据 | 文件 |
| --- | --- | --- |
| 全库逐列定义 | 16 表字段明细列名与列序 ↔ 根代码 DDL／Tracker ORM／AF ORM | `tests/contract/test_architecture_documents.py::test_database_design_carries_column_definitions_for_all_sixteen_tables` |
| 私有表晋升 | `af_*` 四表与 `qt_*` 五表均有完整列级小节 | `::test_database_design_includes_private_table_sections_as_master_design` |
| 子项目镜像 | 两份数据库文档指向本文、声明实现镜像、不自称列级唯一正本 | `::test_subproject_database_documents_delegate_column_design_to_root` |
| 建表语句逐字对齐 | 五张根侧表 DDL 围栏 ↔ 代码渲染后语句逐字相等 | `::test_database_design_ddl_matches_code_verbatim` |
| 等价展示 DDL | 11 张 ORM 表 ↔ 列名·列序·类型·可空性 | `::test_database_design_display_ddl_matches_all_orm_tables` |
| 每表四件套 | 16 表均含用途、涉及模块、字段明细、建表语句 | `::test_database_design_table_sections_carry_four_parts` |
| 总览↔矩阵↔角色 | 全库总览、读写矩阵与角色分类表集合、表数一致 | `::test_database_design_inventory_matrix_and_roles_cover_same_tables` |
| 前缀与排序规则 | 根侧三表前缀 `qe_*`；五张根侧 DDL 显式声明库默认 collation；旧形零残留 | `::test_root_private_table_prefix_and_collation_match_database_design` |
| 关系视图 | 保留 mermaid ER 图 | `::test_database_design_keeps_er_diagram` |
| 文档元数据 | 设计状态与关联文档各一次；关联文档仅指向稳定文档目录 | `::test_fixed_api_and_database_documents_declare_metadata` |

- 根侧门禁：`pytest tests/contract -q`、全量 `pytest -q`、`ruff check backend tests`，解释器按[开发指南](../guides/development.md)「环境速查与命令矩阵」。
- Tracker 门禁：其 ORM/schema/仓储测试与 `tests/test_documentation.py`；AF 门禁：其模型/迁移/文档契约。子项目测试只使用各自隔离环境。
- **守护数值**：`ROOT_PRIVATE_TABLES`＝三枚、总览表数＝16、`MASTER_TABLES`＝16、代码 DDL 表集合＝两张共享表＋三张根私有表、COLLATE 显式声明计数＝5。表族增删须两侧同批。
- 列数守护另在 `tests/test_learn_knowledge.py`：共享主表 `_POINT_COLUMNS` 为 27；表形状变化须同批更新。
- 运行面核验：8900 `/config/database` 返回真实连接状态且不含密码；生产形状只能在人工窗口核验，不以测试库结果替代。
- 跨仓引用一律写纯路径；仓库内相对链接由 `tests/contract/test_markdown_links.py` 守护。
