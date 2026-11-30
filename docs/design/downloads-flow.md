# 文档下载管理·后台全链路设计（downloads-flow）

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-30
确认状态：已确认
关联代码：backend/qed_engine/api/domain_explore.py、backend/qed_engine/api/explore.py、backend/qed_engine/services/explore_sessions.py、backend/qed_engine/services/shared_tables.py、backend/qed_engine/clients/tracker_client.py、web-ui/src/pages/Downloads.tsx、web-ui/src/components/{DownloadsTree,DomainCard,DomainConfirmModal,CourseConfirmModal,ExploreFlowModal}.tsx、web-ui/src/api/{tracker,explore-helpers}.ts、web-ui/src/stores/downloads.ts（端点请求/返回细节见 [api-contracts](../architecture/api-contracts.md)，不重复登记）
关联测试：tests/test_domain_explore.py、tests/test_explore_sessions.py、web-ui/src/pages/Downloads.test.tsx、web-ui/src/components/DownloadsTree.state.test.tsx
关联 ADR：[ADR 0011](../history/adr/v0.1/0011-pending-design-location.md)（设计晋升位置）、[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（8900 网关唯一入口）、[ADR 0017](../history/adr/v1.1/0017-design-doc-structure-contract.md)（设计文档结构契约）
关联文档：[downloads-ui.md](frontend/downloads-ui.md)（UI 展示规范与异常降级的用户可见表现唯一事实源）、[api-contracts](../architecture/api-contracts.md)（8900 端点请求/返回细节唯一事实源）；8901 原生契约以 QED-Tracker `docs/architecture/api-contracts.md` 为事实源（不复制）
关联计划：[arch019-explore-ui-logic](../history/plans/2026-09/2026-09-08-arch019-explore-ui-logic.md)、
[arch019-explore-backend-chain](../history/plans/2026-09/2026-09-08-arch019-explore-backend-chain.md)（PLAN-033/034 晋升来源）；
论文链路（§7）界面形态唯一事实源＝[downloads-ui.md](frontend/downloads-ui.md) §4.4；
链路演进经 git 历史与 `history/plans/2026-10/` 论文线各计划壳（链路轮＋界面两轮）追溯

## 1. 定位与目标

本文档是文档下载管理页（`#/admin/downloads`）领域探索的**设计事实源**：统一状态机口径、
8900 后端链路与终态写点、降级规则本身与课程收集业务规则（展示规范与异常降级的用户可见
表现归 [downloads-ui.md](frontend/downloads-ui.md)）。

单管理员在下载管理页发起领域探索/导入，8900 负责会话编排、状态落库与 8901 透传。
设计取向：等待可观测（5s 轮询）、中断可恢复（刷新直读共享表）、失败可重试
（异常态落库）。8900 对 8901 **纯透传 + 信任**。

链路总图（前端 → 8900 编排层 → 8901/共享表；探索链路 8900 是唯一写点，前端与 8901 无直连；
论文链路的落库写点在 8901，见 §7.3）：

```mermaid
flowchart LR
    subgraph FE["前端 8903"]
        UI["右键 / 按钮直触<br/>5s 轮询"]
    end
    subgraph ENG["QED-Engine 8900"]
        DE["五态门面<br/>api/domain_explore.py"]
        EX["课程探索通用通道<br/>api/explore.py"]
        MGR["ExploreSessionManager<br/>内存会话 · 2h TTL"]
    end
    subgraph TKDB["数据侧"]
        TK["QED-Tracker 8901<br/>dry-run / 任务查询"]
        DB[("共享表<br/>domains.exploration_stage<br/>explore_pending")]
    end
    UI -->|"fetch 包装"| DE
    UI -->|"fetch 包装"| EX
    DE -->|委托| MGR
    EX -->|委托| MGR
    MGR -->|"纯透传"| TK
    MGR -->|"set_*_stage 单点写"| DB
    DB -->|"轮询直读"| UI
```

要点：共享表是唯一恢复源——8900 重启后轮询直读库态，内存会话丢失由
`active_session=false` 承接，不自动回写。

**成功标准**：
1. 探索状态机（领域 6 态 / 课程 5 态）、终态写点矩阵与降级规则**只在本文件定义**，
   UI 文档与 api-contracts 以指针引用，不产生第二口径；
2. 课程收集五阶段（§6）是下载/评估操作的唯一业务口径，后续流程改动先改本文档。

## 2. 范围与非目标

**范围内**：探索状态机与操作×状态×接口矩阵、8900 后端链路与终态写点矩阵、
explore-status 口径、降级链路规则、课程收集业务流程规则（五阶段）、
论文链路（§7，领域级发起·领域/课程落位·展示态派生）。
**非目标**：不含 UI 展示规范与异常降级的用户可见表现；不含 8900 端点请求/返回字段级
契约；不涉及 8901 内部实现与其原生契约细节。

| 事实主题 | 唯一事实源 |
| --- | --- |
| UI 展示层级、筛选、弹窗与异常降级的用户可见表现 | [downloads-ui.md](frontend/downloads-ui.md) |
| 8900 端点请求/返回细节 | [api-contracts](../architecture/api-contracts.md) |
| 8901 原生契约 | QED-Tracker `docs/architecture/api-contracts.md`（不复制） |
| 书籍状态机字段口径（选用 + 生命周期） | QED-Tracker `architecture/database-private-tables.md`（本文档仅使用术语分组，见 §6） |
| 数据根与产物目录约定 | [dataset-conventions.md](dataset-conventions.md) |

## 3. 探索状态机（唯一口径）

> **领域与课程不混用**：领域 **6 态**、课程 **5 态**；课程**无「已生成」**。
> 两套值域均落在 `qed_domain.exploration_stage` / `qed_course.exploration_stage`，
> 常量定义见 `services/shared_tables.py` 的 `STAGE_*`。

### 3.1 领域探索状态机（6 态）

| 状态 | 字段值 | 含义 |
| --- | --- | --- |
| 未开始 | `未开始` | 领域刚创建，尚未探索/导入 |
| 已生成 | `已生成` | 领域知识已生成（探索第一轮 domain@v4，或手动导入），等待人工确认；可再次发起探索 |
| 探索中 | `探索中` | 第一轮已确认，第二轮 courses@v8 后台生成中 |
| 待确认 | `待确认` | 课程知识生成完成，等待人工确认 |
| 已完成 | `已完成` | 领域探索全流程完成（终态） |
| 失败 | `失败` | 管线异常（可重试），`explore_pending={kind:'failed', error}`（8900 会话写点；8901 原生任务的 `PipelineError` 写「待确认」+ `error`，见 §5.4） |

```mermaid
flowchart LR
    A["未开始"] -->|"探索领域知识 / 导入领域知识"| B["已生成"]
    B -->|"确认领域"| C["探索中"]
    C -->|"后台完成"| D["待确认"]
    D -->|"确认课程"| E["已完成"]
    C -->|"管线异常"| F["失败"]
    D -->|"管线异常"| F
    F -->|"重试"| A
    D -->|"重新探索"| C
    classDef terminal fill:#d4edda,stroke:#28a745,color:#000
    classDef fail fill:#f8d7da,stroke:#dc3545,color:#000
    class E terminal
    class F fail
```

### 3.2 课程探索状态机（5 态）

| 状态 | 字段值 | 含义 |
| --- | --- | --- |
| 未开始 | `未开始` | 课程刚创建，尚未探索 |
| 探索中 | `探索中` | 课程探索会话执行中（tutorials@v2） |
| 待确认 | `待确认` | 教程方案生成完成，等待人工确认 |
| 已完成 | `已完成` | 课程探索确认（终态） |
| 失败 | `失败` | 管线异常（可重试），可重新发起探索 |

```mermaid
flowchart LR
    A["未开始"] -->|"开始探索"| B["探索中"]
    B -->|"后台完成"| C["待确认"]
    C -->|"确认课程"| D["已完成"]
    B -->|"管线异常"| E["失败"]
    C -->|"管线异常"| E
    E -->|"重试"| B
    B -->|"放弃会话"| A
    classDef terminal fill:#d4edda,stroke:#28a745,color:#000
    classDef fail fill:#f8d7da,stroke:#dc3545,color:#000
    class D terminal
    class E fail
```

### 3.3 操作×状态×接口统一表

| 操作 | 层级 | 起始状态 | 目标状态 | 前端调用 | 落库写点 |
| --- | --- | --- | --- | --- | --- |
| 探索领域知识 | 领域 | 未开始 / 已生成 / 失败 | 探索中（成功后上游写已生成） | `POST /domains/{id}/explore-knowledge` | 8901 `domain_explore` handler 写已生成 |
| 导入领域知识 | 领域 | 未开始 | 已生成 | 文件选择器 → `POST /domains/import` | `import_domain_manual`（只写 domains.json + 已生成） |
| 添加课程 | 领域 | 待确认 / 已完成 / 失败 | 不变 | 手工表单 → `POST /domains/{id}/courses` | 课程行创建（`未开始`/`已生成` 禁用） |
| 确认领域 | 领域 | 已生成 | 探索中 | `POST /domains/{id}/confirm-domain` | `confirm_domain_info` 写 RUNNING |
| 领域后台完成 | 领域 | 探索中 | 待确认 | 5s 轮询感知 | courses.json 落盘 + 状态置 PENDING |
| 确认课程名单 | 领域 | 待确认 | 已完成 | `POST /domains/{id}/confirm-knowledge` | apply 成功写 COMPLETED |
| 课程探索 | 课程 | 未开始 / 失败 | 探索中 | `POST /courses/{id}/explore-knowledge` | 会话启动写 RUNNING |
| 课程后台完成 | 课程 | 探索中 | 待确认 | 5s 轮询感知 | 会话 ready 写 PENDING |
| 确认课程 | 课程 | 待确认 | 已完成 | `POST /courses/{id}/confirm` | `set_course_stage` 写 COMPLETED（在线写，降级见 §5.4） |
| 管线异常 | 领域/课程 | 探索中 / 待确认 | 失败 | 轮询感知 | `_write_failure` 写 FAILED + `explore_pending={kind:'failed', error}`（领域直写共享表；课程只经 8901 在线腿，不可达即不落库） |

### 3.4 前端禁写原则

前端**禁止**直写 `exploration_stage`，一律由 8900 写点驱动；`PATCH /domains` 仅允许更新
描述/学科知识/课程方向等维护字段（课程 `exploration_stage` 由 8901
`PATCH /courses` 支持）。领域 6 态与课程 5 态分别按 §3.1/§3.2 流转，不互相推断。

## 4. 展示与降级表现（指向）

右侧四层展示规范（领域 DomainCard / 课程操作条 / 教程行 / 书目卡，教程与书目详情弹窗、
筛选规则）由 [downloads-ui.md](frontend/downloads-ui.md)（UI 设计文档）§4 承载；异常与降级的
**用户可见表现**（横幅、提示条、toast、会话失效提示）由其 §6 承载。
本文件只定义状态机、后端链路、写点与降级规则本身（§3、§5）。

## 5. 后端链路与终态写点矩阵

一次领域探索会话的完整时序（发起 → 后台生成 → 轮询感知 → 确认收口；8901 离线降级见 §5.4）：

```mermaid
sequenceDiagram
    autonumber
    participant UI as 前端 8903
    participant ENG as 8900 五态门面
    participant MGR as ExploreSessionManager
    participant TK as QED-Tracker 8901
    participant DB as 共享表

    UI->>ENG: POST /domains/{id}/explore-knowledge
    ENG->>MGR: 委托建会话
    MGR->>TK: dry-run / 提交任务（纯透传）
    MGR-->>ENG: task_id
    ENG-->>UI: 202 Accepted
    Note over MGR,DB: 第一轮完成 _finish_ready → 写「已生成」
    UI->>ENG: POST /domains/{id}/confirm-domain
    ENG->>DB: confirm_domain_info 写「探索中」
    loop 每 5s 轮询
        UI->>ENG: GET /domains/{id}/explore-status
        ENG->>DB: 库态直读（8900 重启后会话丢失仍可用）
        ENG-->>UI: active_session + exploration_stage
    end
    Note over MGR,DB: courses.json 落盘 → 置「待确认」
    UI->>ENG: POST /domains/{id}/confirm-knowledge
    ENG->>DB: apply 成功写「已完成」（终态）
    ENG-->>UI: 200 OK
```

### 5.1 双栈收敛

- `api/domain_explore.py` = **五态门面**（6 端点，委托 `ExploreSessionManager`）；
- `api/explore.py` = 课程探索通用通道（explore-sessions 会话 CRUD）；
- 两栈共用同一 Manager 实例与写点。

6 端点：`POST /domains/{id}/explore-knowledge`（202）、`POST /domains/{id}/confirm-domain`、
`POST /domains/{id}/confirm-knowledge`、`POST /courses/{id}/explore-knowledge`（202）、
`POST /courses/{id}/confirm`、`GET /domains/{id}/explore-status`。
`POST /domains/import` 与 `POST /domains/{id}/commit-import` 属 `tracker.py` 透传层（非门面）。

### 5.2 终态写点矩阵（全部经 `set_*_stage` 单点门面，前端禁写）

**领域（6 态）**

| 目标态 | 写入点 |
| --- | --- |
| 未开始 | 领域创建默认；放弃探索会话回退 |
| 已生成 | `_finish_ready`（领域会话 ready）+ `import_domain_manual`（导入） |
| 探索中 | `explore-knowledge` 提交任务；`confirm_domain_info` 写 RUNNING |
| 待确认 | courses.json 落盘后置 PENDING；`_apply_domain` 写 PENDING |
| 已完成 | `confirm_course_knowledge` → apply；`commit_import_courses` 写 COMPLETED |
| 失败 | `_write_failure` 异常分支写 FAILED + `explore_pending={kind:'failed', error}`（直写共享表，8901 不可达亦落库） |

**课程（5 态）**

| 目标态 | 写入点 |
| --- | --- |
| 未开始 | 课程创建默认；放弃探索会话回退 |
| 探索中 | 课程探索会话启动写 RUNNING |
| 待确认 | `_finish_ready`（课程会话 ready）写 PENDING；`import_course_knowledge` 后写 PENDING |
| 已完成 | `POST /courses/{id}/confirm` → `set_course_stage` 写 COMPLETED |
| 失败 | `_write_failure` 写 FAILED + `explore_pending={kind:'failed', error}`（只经 8901 在线写，见 §5.4；8901 不可达不落库） |

**写路径与值域分档**（`set_domain_stage` / `set_course_stage` 单点门面）

- **在线优先**：领域经 8901 `PATCH /domains/{domain_id}`、课程经 8901 `PATCH /courses/{course_id}`
  写入本列（两端点均透传 `exploration_stage`，对方仓储层各自校验值域、非法值 422）。
- **降级例外**：仅当调用方标记 8901 不可用（`online=False`）或其写请求失败时，才落 `direct_write_stage`
  直写共享表（例外登记与恢复条件见 §5.4）。
- **值域按表分档**：领域 6 态含领域专用的「已生成」，课程 5 态没有它。`direct_write_stage` 落笔前
  必过 `shared_tables._require_stage`，课程门面在分流前先校验（领域在线路径由 8901 仓储层校验）；
  越界取值抛 `ValueError`——课程列没有写「已生成」的通道。

confirm-knowledge 会话定位顺序：显式 `session_id` → `_active_by_domain[domain_id]` → 404；
`selected` 缺省取 report 全量课程清单（一键全收）。8901 离线时 409 降级：仅写本地 COMPLETED
+ `explore_pending` 留存。

### 5.3 explore-status 口径

`active_session = (exploration_stage == 探索中)`（与 [api-contracts](../architecture/api-contracts.md) 一致）；
8900 重启后内存会话丢失 → `task_id=null`，库态直读永远可用，前端据 `active_session=false` 提示
「探索会话已失效，请重试」（用户可见表现见 [downloads-ui.md](frontend/downloads-ui.md) §6），不做自动回写。
8901 离线兜底：跳过 task 查询仅返回库态。

### 5.4 降级链路规则

| 场景 | 8900 行为 |
| --- | --- |
| 8901 离线 + 导入领域 | `import_domain_manual` 本地已生成（手动导入只写 domains.json + 状态，不写 pending；六步流程由 confirm-domain→confirm-knowledge 收口） |
| 8901 离线 + 确认课程 | 409 降级本地 COMPLETED + 待同步 |
| 8901 离线 + explore-status | 库态直读兜底 |
| 探索管线失败 | 失败 + `explore_pending={kind:'failed', error}`（领域直写；课程该列无直写腿，8901 不可达即不落库） |
| 8900 重启（会话丢失） | 不自动回写；active_session=false 承接 |

**课程 `exploration_stage` 的降级直写例外**：8901 `PATCH /courses` 已透传本列（REQ-077 D3=B），
正常路径不经直写；只在 `online=False` 或该请求失败时降级 `direct_write_stage`，降级写同样受课程 5 态
值域校验。恢复条件＝8901 常驻可达时降级路径自然不再发生（无常驻开关、无一次性标记）。

**课程 `explore_pending` 只在线写**（DEFECT-017，2026-10-18 用户裁决「只在线写，离线不落库」）：该列在总纲读写矩阵里属 8900 禁写列，故课程侧失败原因只经 8901 `PATCH /courses` 写入
（`clients/tracker_client.py:update_course` 透传本字段，且 8901 不可达时**不降级**、直接抛错）；写前先读现值、合并同列既有键后整列写回，不覆盖其它 pending 键。
8901 离线时失败原因只留在会话内存态（`GET /api/v1/explore-sessions/{id}` 的 `error`），不落库——课程侧不留直写腿，与领域分支的直写腿不对称，属裁决而非缺陷。

**越界历史行检出**（只读，`qed` 与 `qed_test` 各跑一次，结果应为 0 行）：

```sql
SELECT course_id, exploration_stage FROM qed_course
 WHERE exploration_stage NOT IN ('未开始','探索中','待确认','已完成','失败');
```

`explore_pending.kind` 值域（后端写点契约，前端据其渲染提示条，见 [downloads-ui.md](frontend/downloads-ui.md) §6）：
`failed`（8900 会话管线失败，领域/课程两侧）／`review_results`（8900 采纳后待审）／
`import_courses`（8900 导入降级暂存）／`name_confirmation`（8901 写、8900 只读）／
`error`（8901 原生任务 `PipelineError` 写点，含课程任务把状态写回「待确认」）。

## 6. 业务流程规则（课程收集五阶段）

> 书籍状态术语：选用态 `candidate/decided/parallel/retired` + 生命周期
> `downloading/downloaded/verified/failed`（`failed` 可重试，`retired` 留痕退出）；
> 字段口径事实源见 §2 指针表。
> UI 筛选 5 档（待下载/下载中/待验证/已完成/失败）见 [downloads-ui.md](frontend/downloads-ui.md) §4.2。
> 当前聚焦数学课程体系（13 门），后续轮次扩展计算机科学（AI 方向），五阶段规则通用。

五阶段总览（阶段 0 定体系 → 逐课程走 1→4；未达完成判定可回下载补充，上限四套不可突破）：

```mermaid
flowchart LR
    S0["阶段 0<br/>先验课程体系<br/>清单 + 学习顺序"] --> S1["阶段 1<br/>第一轮评估·选书<br/>每课程 2~4 套"]
    S1 --> S2["阶段 2<br/>下载<br/>按套下载 · 逐课程推进"]
    S2 --> S3["阶段 3<br/>第二轮评估·人工审核<br/>系统预检 + verify / retired"]
    S3 --> Q{"≥2 套全部 verified?"}
    Q -->|"是"| S4["阶段 4<br/>一轮课程完成<br/>进入维护态"]
    Q -->|"否（四套上限内补充）"| S2
```

### 6.1 阶段 0：先验课程体系

- 课程体系先于教材收集确定，不仅包含课程清单，还包含**学习顺序**（先修的在前、依赖的在后）。
- 来源：参考顶尖高校课程安排（Top 10 US Math PhD Qualifying Exams 水准），事实源为前端
  `COURSE_ORDER`（旧学习资料《突破朗道位垒》已随 learning/ 类目 2026-09-22 退役，
  [ADR 0015](../history/adr/v1.1/0015-learning-category-retirement.md)，靠 Git 历史找回）。
- 课程体系变更属内容维护，直接更新数据，不视为架构变更。

### 6.2 阶段 1：第一轮评估（选书）

按课程搜索教程及附属习题集，选择经典教程。**版本偏好顺序**：

1. **美版经典教材的中文翻译版本**为第一优先（详细、便于自学、便于解析）；搜得到英文原版
   一并下载作为对照。
2. **其他经典美版教程**作为补充。
3. 无合适美版时，搜索**苏版经典教程（中文翻译版本）**（如菲赫金哥尔茨、吉米多维奇体系）。

**套数底线**：每课程固定两套；有其他优质选择可到三套；**最多不超过四套**（不可突破）。
**一套 = 教材 + 配套习题集**（同作者/同系列配套；英文原版对照单独计为英文套）。

评估动作：候选人工三态（确定 / 备选 / 否定，可带评审建议）——在探索会话与教程/书目
操作中执行（确认下载/否决等操作见 [downloads-ui.md](frontend/downloads-ui.md) §4.1 教程详情弹窗，
端点见 api-contracts.md）。

### 6.3 阶段 2：下载

- **当前课程的书籍全部按套下载完成后，才进入下一课程**（逐课程推进）。
- 下载动作：书目经自动下载任务（`POST /books/{id}/fetch`，8901 书库化链路）或
  **人工导入登记**（`POST /books/{id}/register`，数据根内相对路径）；成品落
  `<QED_DATA_ROOT>/raw/<领域>/<课程>/`（`QED_DATA_ROOT` 默认已含 `dataset/` 顶层；目录约定见 [dataset-conventions.md](dataset-conventions.md)）。

### 6.4 阶段 3：第二轮评估（人工审核）

- **系统预检**：下载完成时自动校验 PDF 完整性（sha256 / 页数 / 大小）。
- **人工审核**：打开本地下载目录/预览 PDF，确认版本（书名、语言、版次、内容完整性）；
  验收通过（`verify` → verified 终态）或否定（`retired` + `retire_reason` 留痕）。
- **版本核对（REQ-019 已于 2026-09-14 以 Achieved 关闭，见 [completed.md](../trackers/completed.md)）**：
  「登记版本 vs PDF 首页标题」自动核对属 QED-Tracker 侧已收口请求；现行预检能力以对方
  [下载管线设计](../../QED-Tracker/docs/design/download-pipeline.md)为准，本文只记对接口径。

### 6.5 阶段 4：一轮课程完成

- 完成判定：课程下 **≥2 套全部 verified**（每套含教材与习题集；英文对照套可计入）。
- 完成后该课程进入维护态：只接受补充资料（补充的习题集/勘误等），不改变完成状态。
- 剩余候选若未达完成，可继续补充至三套/四套上限；超出底线的候选经 `retired` 留痕退出。

### 6.6 相关榜单（QED-Tracker 侧执行）

找资料权威性榜单（教材权威性排序）与找书找得率榜单（渠道命中率统计）为执行任务，
REQ-020 已于 2026-09-14 以 Achieved 关闭（见 [completed.md](../trackers/completed.md)）；
产出回填阶段 1 选书规则与 QED-Tracker 来源评估矩阵，根仓库不建界面、不重复登记数据。

## 7. 论文链路（领域级探索与领域/课程沉淀）

论文链路为领域与课程持续沉淀**领域相关论文**（界面按四个检索方向发起，落到请求体仍只用
`frontier`／`core` 两个服务端配方 + 年窗/抓取量/目标追加语覆盖；方向与参数的映射正本在
[downloads-ui.md](frontend/downloads-ui.md) §4.4.3），与课程收集五阶段（§6）并行：探索
**仅由领域语境发起**（goal 取领域描述），确认后的论文可落位到**领域或该领域下课程**
（逻辑分组）。本节定义链路、展示状态派生与写点归属；界面形态见
[downloads-ui.md](frontend/downloads-ui.md) §4.4，端点形状见
[api-contracts](../architecture/api-contracts.md) §③「规划契约」。本节为设计态，
实施承载＝任务台账 REQ-101（8901 侧）/REQ-102（根侧）。

### 7.1 分段与责任分界

| 段 | 执行方 | 要点 |
| --- | --- | --- |
| 探索发起 | 8903→8900 透传→8901 | `papers/recommend`（domain_id 必填 + recipe `frontier\|core`，可选 `top`/`limit`/`years_limit`/`goal`/`categories`），202 返回 task_id；8901 执行 LLM 计划→arXiv 检索→相关性评估 |
| 报告 | 8901 | `qt_selections` 携带领域 scope，状态 `planning→ranked`；候选评分（goal_fit/foundational_value/readability） |
| 评审与 pick | 8903 | 候选清单 + **逐条落位选择（领域\|该领域下课程）**；显式采纳（adopt）由人确认，模型不写任何资源事实 |
| 书本化 | 8901 | adopt 生成 `qt_books` kind=paper 行（标识=arXiv ID、refs=落位 domain_id/course_id），下载/验收复用 §6 书本五层态链；查重=书库命中（arXiv ID/标题） |
| 透传 | 8900 | papers 面纯透传+信任，对 DB 与数据根零写点 |

- 课程**不独立发起论文探索**；课程级论文仅来自 pick 落位，且统一在该领域的「论文」栏一处看全
  （卡片带课程归属标签，见 downloads-ui §4.4.6）；
- 论文**没有默认落盘桶**（2026-10-01 用户裁定，正本=对方 QED-068 壳「F9 裁定」）：`domain_id`
  必填且须为 `qed_domain` 已登记领域，领域不存在即拒绝落盘/建书行；8900/8903 透传**不补默认值**，
  论文只会落在真实领域的 `raw/<domain>/_general/papers/`，与书行 `domain_id` 天然一致；
- 报告状态只是审计快照，落位完成后消费侧长期状态一律以**书行五层态**为事实源。
- 采纳（adopt）**不自动取书**：取书须显式 `POST /books/{book_id}/fetch`（8900 透传），自动下载链止于 `downloaded`（论文栏「待验证」）；`verified`（论文栏「已验收」）是**人工验收档**，只由书目详情「验证通过」置位，论文栏、透传面与探索弹窗均不代做验收。

### 7.2 论文行展示态派生（不引入第四套状态机）

论文线的三个界面形态——左树「论文」节点计数、领域论文栏卡片徽标、汇总行活动态徽标——
都是**派生视图**，来源字段与显示一一对应：

| 展示态 | 派生条件（任务态 × 报告态 × 书行态） |
| --- | --- |
| 隐藏 | 该 refs 下无 kind=paper 书行，且领域无活动报告/任务 |
| 探索中 | 最近论文任务 `queued/running` 且报告 `planning` |
| 待评审 | 最近报告 `ranked`（有 N 条未处理候选） |
| 已沉淀 k 篇 | 该 refs 下存在 k 条 kind=paper 书行（内部按书五档细分：待下载/下载中/待验证/已验收/失败，口径同 §6） |
| 失败 | 最近任务 `failed`（带 error 原因，重试入口=论文探索管理弹窗） |

论文行**不进入**领域 6 态/课程 5 态 `exploration_stage` 状态机（§3），不写 `explore_pending`；
教程附属论文（kind=paper 挂 knowledge）与本链路发现论文（refs=domain/course）以 refs 区分，互不混列。
派生视图只读不写：三个形态一律由任务态×报告态×书行态现算，不新增状态字段、不落任何课程记录，
界面侧对论文视图零写点（写点全在 §7.1 责任分界与 §7.3）。

同一领域同时命中多态时按**探索中 > 待评审 > 失败 > 已沉淀 > 隐藏**取一（任务发起即就地转
「探索中」，不等任务列表回读）；「待评审」「失败」两态徽标可点击直达管理弹窗——待评审续看候选
评审与落位，失败为改目标/分类后重试的入口。

### 7.3 写点与降级

- 论文链路落库写点（报告生成、书本化、文件登记）全部在 8901；8900/8903 **零写点**，
  本链路不新增也不改动任何 `set_*_stage`；
- 8901 离线：书行清单经 DB 直读仍显示，探索发起入口禁用（口径与 §5.4 降级规则一致）；
- 8900 重启：论文任务事实源在 8901 `qt_tasks`，弹窗按 task_id 续轮询，论文栏与徽标派生不受影响。

## 8. 已知约束与维护规则

1. **8900 唯一写点**：前端与 8901 均不直写 `exploration_stage`（§3.4）；共享表是唯一恢复源。
2. **内存会话可丢**：`ExploreSessionManager` 会话为 2h TTL 内存态，丢失由
   `active_session=false` 承接，不自动回写、不做持久化会话。
3. **领域/课程状态不混用**：6 态与 5 态值域独立流转（§3.1/§3.2），UI 与写点均不互相推断。

维护规则：状态机/写点矩阵变更须先改本文档再改代码，展示规范与异常降级的用户可见表现
变更先改 [downloads-ui.md](frontend/downloads-ui.md)；端点请求/返回细节以
[api-contracts.md](../architecture/api-contracts.md) 为唯一事实源。
