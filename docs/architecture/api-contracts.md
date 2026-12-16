# 8900 API 接口文档

设计状态：Accepted
关联文档：[后端架构](backend-architecture.md)、[前端架构](frontend-architecture.md)、[代码映射](code-map.md)、[跨项目契约](../design/cross-project-contracts.md)、[服务托管设计](../design/service-hosting.md)、[项目配置](../design/project-configuration.md)

> 本文件是 **QED-Engine 的固定 API 接口文档**，按接口类型描述契约；演进与退役规则见
> [跨项目契约](../design/cross-project-contracts.md)。
> **QED-Engine 前端无 API 接口**（静态页面 + 只连 8900，见 [前端架构](frontend-architecture.md)），
> 本文件为 8900 全部对外端点的契约总表；8901 / 8902 的 API 文档以各自仓库
> `docs/architecture/` 为准（8900 只做透传适配）。

## 目的与边界

8900 是 QED-Engine 后端（三域组织见 [backend-architecture.md](backend-architecture.md)）的
**对外 API 契约总表**：读取根 `.env`，向 QED-Engine 前端与子项目提供健康检查、模型路由、
数据域语义 API、服务托管与监控诊断。**密钥绝不下发**——子项目不经过中心获取 key，而是直读
根 `.env`，中心只回答"用哪个模型、是否已配置"。

8900 是 `.env` 的唯一只读语义代理。接口按类型分为**六类**（共 143 端点，清单与状态见
「端点总表」，逐端点语义见对应分节）：

| 类型 | 范围 | 端点数 |
| --- | --- | --- |
| ① 服务管理类 | 健康检查、服务注册表、启停托管、8900 自身重启 | 6 |
| ② 配置语义类 | 模型路由表、供应商配置状态、统一数据库快照 | 3 |
| ③ 数据透传·QED-Tracker | 目录/任务/教程/书籍/领域课程 + 探索会话与领域探索门面（8900 自有） | 46 |
| ④ 数据透传·Axiom-Flow | 书目/单本详情/PDF 流/页/逐页状态/manifest/块编辑与判定/结构意图声明/ingest/parse-jobs/parsing-tree ＋ 知识点梳理透传十条 | 29 |
| ⑤ 监控诊断、LLM 网关与共享检索 | 日志/GPU/槽位探针与启停/选择 + LLM 调用族 + MySQL 即时探测 + 可信术语定义取证 | 20 |
| ⑥ 学习域（8900 自有） | 课程学习（`qe_learning` 单表继承）+ 知识点主表与星图（`qed_knowledge_point`）+ 练习与复习（`qe_question`/`qe_attempt`） | 39 |

**启动自检**：LLM 供应商可达性与 MySQL 连接在 8900 启动时各探测一次——LLM
结果写日志，MySQL 结果为 `/config/database` 启动快照；不提供按需探测端点（MySQL 的
控制台即时探测走 `POST /database/test`）。

## 服务信息

- 服务名：`qed-engine-config`（兼容名；FastAPI 标题 QED-Engine Backend）
- 端口：`8900`
- 前缀：`/api/v1`
- 启动（根仓库目录）：`python -m uvicorn qed_engine.api.main:app --host 127.0.0.1 --port 8900`

## 通用约定

- **版本与前缀**：`/api/v1` 为唯一版本前缀；契约的兼容/破坏分级与发布流程见
  [cross-project-contracts §10](../design/cross-project-contracts.md)。
- **无认证**：仅 localhost 回环访问、服务间无认证（部署与安全假设见
  [cross-project-contracts §12](../design/cross-project-contracts.md)），不得暴露公网。
- **成功响应**：资源 JSON 原样返回；透传层把上游 201/204 一律规整为 200，
  除非端点显式声明创建语义（201，如 `POST /books`）或发起语义（202）。
- **发起语义（202 + 轮询）**：一切长操作（下载 fetch、领域探索任务、探索会话、解析任务、
  模型启停）受理后立即 202 + 句柄（`task_id` / `session_id` / `job_id` / 槽位状态），
  状态收敛由前端轮询对应资源端点；唯一分钟级同步例外是 `POST /books/{book_id}/ingest`
  （范式统一声明与超时预算见 [cross-project-contracts §11](../design/cross-project-contracts.md)）。
- **错误包络**：业务透传错误为 `{"detail": {"code": "<UPPER_SNAKE>", "message": "<展示文案>"}}`，
  `code` 由 8901/8902 产生、8900 同码透出（message 即前端展示文案）；8900 自有校验与
  门面错误 `detail` 为中文纯文本；子服务不可达为 503 + `"<服务名> 服务不可达：…"` 纯文本。
  状态码语义见「状态码」表，透传码字典见「业务错误码字典」。
- **路径参数命名**：本文档路径参数名与 FastAPI 路由一致（`{book_id}` `{page_no}`
  `{block_index}` `{job_id}` `{session_id}` `{task_id}` `{course_id}` `{domain_id}`
  `{knowledge_id}` `{name}` `{slot}` `{service}` `{call_id}`）。
- **相对地址重写**：8902 产物中的相对资源 URL（原页图）由 8900 重写为 8900 代理绝对地址
  后返回；浏览器只连 8900。
- **密钥**：任何响应体、日志与异常信息不含密钥值（见「强制规则」）。

## 端点总表

本表与 FastAPI 实际路由由契约测试双向比对守护，增删端点必须同步本表。状态：`在用`＝当前契约；
`过渡`＝兼容面，替代与处置见「退役与过渡」。未实现端点不入本表。

<!-- endpoint-registry:start -->

| Method | Path | 域 | 状态 |
| --- | --- | --- | --- |
| GET | /api/v1/health | ① | 在用 |
| GET | /api/v1/services | ① | 在用 |
| POST | /api/v1/services/{name}/start | ① | 在用 |
| POST | /api/v1/services/{name}/stop | ① | 在用 |
| POST | /api/v1/services/{name}/restart | ① | 在用 |
| POST | /api/v1/self-restart | ① | 在用 |
| GET | /api/v1/config/models | ② | 在用 |
| GET | /api/v1/config/keys | ② | 在用 |
| GET | /api/v1/config/database | ② | 在用 |
| GET | /api/v1/catalogs/{course_id} | ③ | 在用 |
| GET | /api/v1/tasks | ③ | 在用 |
| GET | /api/v1/tasks/{task_id} | ③ | 在用 |
| GET | /api/v1/knowledge | ③ | 在用 |
| GET | /api/v1/knowledge/{knowledge_id} | ③ | 在用 |
| POST | /api/v1/knowledge/{knowledge_id}/confirm | ③ | 在用 |
| PATCH | /api/v1/knowledge/{knowledge_id} | ③ | 在用 |
| DELETE | /api/v1/knowledge/{knowledge_id} | ③ | 在用 |
| POST | /api/v1/books | ③ | 在用 |
| GET | /api/v1/books/{book_id}/sources | ③ | 在用 |
| POST | /api/v1/books/{book_id}/sources | ③ | 在用 |
| POST | /api/v1/books/{book_id}/register | ③ | 在用 |
| POST | /api/v1/books/{book_id}/fetch | ③ | 在用 |
| POST | /api/v1/books/{book_id}/import | ③ | 在用 |
| POST | /api/v1/books/{book_id}/start | ③ | 在用 |
| POST | /api/v1/books/{book_id}/fail | ③ | 在用 |
| POST | /api/v1/books/{book_id}/verify | ③ | 在用 |
| POST | /api/v1/books/{book_id}/cancel | ③ | 在用 |
| POST | /api/v1/knowledge/{knowledge_id}/fetch | ③ | 在用 |
| GET | /api/v1/papers/books | ③ | 在用 |
| POST | /api/v1/papers/recommend | ③ | 在用 |
| GET | /api/v1/papers/selections | ③ | 在用 |
| GET | /api/v1/papers/selections/{selection_id} | ③ | 在用 |
| POST | /api/v1/papers/selections/{selection_id}/adopt | ③ | 在用 |
| GET | /api/v1/courses | ③ | 在用 |
| GET | /api/v1/domains | ③ | 在用 |
| POST | /api/v1/domains | ③ | 在用 |
| POST | /api/v1/domains/import | ③ | 在用 |
| DELETE | /api/v1/domains/{domain_id} | ③ | 在用 |
| PATCH | /api/v1/domains/{domain_id} | ③ | 在用 |
| POST | /api/v1/domains/{domain_id}/courses | ③ | 在用 |
| POST | /api/v1/domains/{domain_id}/commit-import | ③ | 在用 |
| PATCH | /api/v1/courses/{course_id} | ③ | 在用 |
| DELETE | /api/v1/courses/{course_id} | ③ | 在用 |
| POST | /api/v1/courses/{course_id}/knowledge | ③ | 在用 |
| POST | /api/v1/explore-sessions | ③ | 在用 |
| GET | /api/v1/explore-sessions/{session_id} | ③ | 在用 |
| POST | /api/v1/explore-sessions/{session_id}/confirm-name | ③ | 在用 |
| POST | /api/v1/explore-sessions/{session_id}/apply | ③ | 在用 |
| DELETE | /api/v1/explore-sessions/{session_id} | ③ | 在用 |
| POST | /api/v1/domains/{domain_id}/explore-knowledge | ③ | 在用 |
| POST | /api/v1/domains/{domain_id}/confirm-domain | ③ | 在用 |
| POST | /api/v1/domains/{domain_id}/confirm-knowledge | ③ | 在用 |
| GET | /api/v1/domains/{domain_id}/explore-status | ③ | 在用 |
| POST | /api/v1/courses/{course_id}/explore-knowledge | ③ | 在用 |
| POST | /api/v1/courses/{course_id}/confirm | ③ | 在用 |
| GET | /api/v1/books | ④ | 在用 |
| GET | /api/v1/books/{book_id} | ④ | 在用 |
| POST | /api/v1/books/sync | ④ | 在用 |
| GET | /api/v1/books/{book_id}/pages | ④ | 在用 |
| GET | /api/v1/books/{book_id}/pages/{page_no} | ④ | 在用 |
| GET | /api/v1/books/{book_id}/pages/{page_no}/image | ④ | 在用 |
| GET | /api/v1/books/{book_id}/file | ④ | 在用 |
| GET | /api/v1/books/{book_id}/manifest | ④ | 在用 |
| POST | /api/v1/books/{book_id}/ingest | ④ | 在用 |
| PUT | /api/v1/books/{book_id}/pages/{page_no}/blocks/{block_index}/edit | ④ | 在用 |
| GET | /api/v1/books/{book_id}/pages/{page_no}/edits | ④ | 在用 |
| PUT | /api/v1/books/{book_id}/pages/{page_no}/structure | ④ | 在用 |
| PUT | /api/v1/books/{book_id}/pages/{page_no}/blocks/{block_index}/review | ④ | 过渡 |
| GET | /api/v1/books/{book_id}/pages/{page_no}/blocks/{block_index}/review | ④ | 过渡 |
| POST | /api/v1/parse-jobs | ④ | 在用 |
| GET | /api/v1/parse-jobs | ④ | 在用 |
| GET | /api/v1/parse-jobs/{job_id} | ④ | 在用 |
| GET | /api/v1/parsing/tree | ④ | 在用 |
| POST | /api/v1/kp-jobs | ④ | 在用 |
| GET | /api/v1/books/{book_id}/kp-jobs/{gen_batch} | ④ | 在用 |
| GET | /api/v1/books/{book_id}/kp | ④ | 在用 |
| PATCH | /api/v1/kp/nodes/{node_id} | ④ | 在用 |
| POST | /api/v1/kp/nodes/{node_id}/confirm | ④ | 在用 |
| POST | /api/v1/kp/nodes/{node_id}/summary | ④ | 在用 |
| POST | /api/v1/kp/nodes/{node_id}/narrative/generate | ④ | 在用 |
| PUT | /api/v1/kp/nodes/{node_id}/narrative | ④ | 在用 |
| GET | /api/v1/kp/nodes/{node_id}/narrative | ④ | 在用 |
| PUT | /api/v1/books/{book_id}/kp/outline | ④ | 在用 |
| GET | /api/v1/books/{book_id}/kp/export | ④ | 在用 |
| POST | /api/v1/retrieval/definitions | ⑤ | 在用 |
| GET | /api/v1/logs/{service} | ⑤ | 在用 |
| GET | /api/v1/monitor/gpu | ⑤ | 在用 |
| GET | /api/v1/monitor/{slot} | ⑤ | 在用 |
| GET | /api/v1/monitor/qwen | ⑤ | 过渡 |
| GET | /api/v1/monitor/mineru | ⑤ | 过渡 |
| GET | /api/v1/models/{name} | ⑤ | 在用 |
| POST | /api/v1/models/{name}/start | ⑤ | 在用 |
| POST | /api/v1/models/{name}/stop | ⑤ | 在用 |
| POST | /api/v1/models/{name}/restart | ⑤ | 在用 |
| POST | /api/v1/models/{name}/select | ⑤ | 在用 |
| POST | /api/v1/llm/text | ⑤ | 在用 |
| POST | /api/v1/llm/vision | ⑤ | 在用 |
| POST | /api/v1/llm/embedding | ⑤ | 在用 |
| POST | /api/v1/llm/test/text | ⑤ | 在用 |
| POST | /api/v1/llm/test/vision | ⑤ | 在用 |
| POST | /api/v1/llm/test/embedding | ⑤ | 在用 |
| GET | /api/v1/llm/calls | ⑤ | 在用 |
| PATCH | /api/v1/llm/calls/{call_id}/review | ⑤ | 在用 |
| POST | /api/v1/database/test | ⑤ | 在用 |
| GET | /api/v1/learn/courses | ⑥ | 在用 |
| POST | /api/v1/learn/courses | ⑥ | 在用 |
| POST | /api/v1/learn/courses/sync | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id} | ⑥ | 在用 |
| PATCH | /api/v1/learn/courses/{course_id} | ⑥ | 在用 |
| DELETE | /api/v1/learn/courses/{course_id} | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/progress | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/progress | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/mastery | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/mastery/assess | ⑥ | 在用 |
| GET | /api/v1/learn/star-map | ⑥ | 在用 |
| GET | /api/v1/learn/knowledge-points | ⑥ | 在用 |
| POST | /api/v1/learn/knowledge-points | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/knowledge-points | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/knowledge-points/sync | ⑥ | 在用 |
| GET | /api/v1/learn/knowledge-points/{kp_id}/narrative | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/books/{book_id}/pages/{page_no} | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/books/{book_id}/pages/{page_no}/image | ⑥ | 在用 |
| POST | /api/v1/learn/annotations/generate | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/outline | ⑥ | 在用 |
| PUT | /api/v1/learn/courses/{course_id}/outline | ⑥ | 在用 |
| PATCH | /api/v1/learn/knowledge-points/{kp_id} | ⑥ | 在用 |
| GET | /api/v1/learn/question-books | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/exercises/sync | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/exercises/sync/status | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/exercises/sync/pending | ⑥ | 在用 |
| POST | /api/v1/learn/questions | ⑥ | 在用 |
| GET | /api/v1/learn/questions | ⑥ | 在用 |
| GET | /api/v1/learn/practice/plan | ⑥ | 在用 |
| GET | /api/v1/learn/questions/{question_id}/solution | ⑥ | 在用 |
| PATCH | /api/v1/learn/questions/{question_id} | ⑥ | 在用 |
| POST | /api/v1/learn/attempts | ⑥ | 在用 |
| GET | /api/v1/learn/review/due | ⑥ | 在用 |
| GET | /api/v1/learn/mistakes | ⑥ | 在用 |
| PATCH | /api/v1/learn/attempts/{attempt_id} | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/merge | ⑥ | 在用 |
| PUT | /api/v1/learn/courses/{course_id}/merge/standard | ⑥ | 在用 |
| GET | /api/v1/learn/courses/{course_id}/merge/proposal | ⑥ | 在用 |
| POST | /api/v1/learn/courses/{course_id}/merge/apply | ⑥ | 在用 |

<!-- endpoint-registry:end -->

## ① 服务管理类

### GET /api/v1/health

存活检查，返回服务状态与版本。

```json
{"status": "ok", "service": "qed-engine-config", "version": "0.1.0"}
```

### GET /api/v1/services

服务注册表状态快照（config/tracker/axiom/web 四单元），含每单元运行态与离线原因。
服务控制语义见 [服务托管设计](../design/service-hosting.md)。

**库名一致性字段**：响应顶层带 `db_name`（8900 自身生效库名），每单元另带三字段——
`db_name`（该单元最近一次经 8900 派发时注入的库名）、`db_source`（`injected`=本进程派发并注入 /
`unknown`=在线但非本进程派发或本进程无记录 / `self`=config 单元自身）、`db_mismatch`（派发库名≠当前
根库名，即其他库名进程仍在读写）。不一致时同步落一条 `db_mismatch` 告警到 `logs/config.log`（同一
「单元+派发库名+根库名」只记一次，轮询不刷屏）。口令与 `QED_DB_*` 键名不出现在任何字段、
日志或错误文本。

### POST /api/v1/services/{name}/start|stop|restart

服务启停托管（8901/8902/8903；`config` 单元不可经此启停）。15s 过渡窗口、409 冲突语义、
脚本黑盒管理见[服务控制设计](../design/service-hosting.md)。

### POST /api/v1/self-restart

8900 自身重启（控制台「重启」按钮）：spawn 新进程（同启动命令+端口）→ 新进程健康
探测通过 → 旧进程退出。`config` 单元不可经 /services 启停的既有限制保持（本端点只
用于 8900 自身重启，不开放启停）。

```json
{"status": "restarting"}
```

- Windows 下 spawn 失败时返回明确错误并提示人工重启。

## ② 配置语义类

### GET /api/v1/config/models

模型路由表（**单线路**：只返回当前生效用途，qwen 三用途）：
`default`/`ocr`/`embedding` 为**解析后生效档**（按 `QED_API_PROVIDER` 路由）。子项目不感知密钥。

```json
{
  "default":   {"model": "qwen-plus",    "provider": "qwen",     "configured": true},
  "ocr":       {"model": "qwen-vl-plus", "provider": "qwen",     "configured": true},
  "embedding": {"model": "text-embedding-v4", "provider": "qwen", "configured": true}
}
```

- `provider`：当前 `QED_API_PROVIDER`（qwen / deepseek / glm）。
- `configured`：`API_KEY` 是否已配置（空值视为未配置），子项目据此决定降级策略。
- `default`/`ocr` 模型为**解析后生效值**：显式配置（`QED_MODEL`/`QED_OCR_MODEL`）优先，否则按厂商
  默认；`embedding` 保持配置值（推荐值 `text-embedding-v4`）。
- 厂商无视觉时（deepseek）：`ocr` 的 `model` 显示 `（无视觉）` 约定。
- 模型名配置来源见 [项目配置](../design/project-configuration.md) 变量表。
- 备选线路（GLM 对话/专用文档 OCR、deepseek 对话）变量启用时恢复本接口对应路由；
  glm-ocr 文档解析专用接口由 Axiom-Flow 适配。

### GET /api/v1/config/keys

供应商配置状态（CLI/内部降级判断用）：单 key + 当前厂商选择 + 运行模式，只返回布尔与枚举，
**永不返回密钥值**。

```json
{"provider": "qwen", "configured": true, "mode": "api"}
```

- `provider`：当前 `QED_API_PROVIDER`（qwen / deepseek / glm）。
- `configured`：`API_KEY` 是否已配置。该布尔仅表示「key 是否已配置」，**不代表服务可达**。
  供应商可达性由 8900 **启动自检**负责（见下节）。
- `mode`：当前 `QED_API_SELECT`（api / local）。前端控制台依赖卡模式感知用——api 模式
  文字/图像模型为云端厂商（不探测 Qwen/MinerU），local 模式探测本地服务。

### GET /api/v1/config/database

统一数据库配置与**连接状态**（MySQL 8 共享 `qed` 库，见
[database-design.md](database-design.md)）。语义为**启动快照**——8900 启动时真实连接探测
一次，本端点只读快照，不按需探测。只返回主机/库名等非敏感信息与布尔配置状态，
**密码值绝不下发**。

```json
{
  "host": "127.0.0.1", "port": 3306, "name": "qed", "user": "root",
  "configured": true, "reachable": true, "reason": ""
}
```

- `configured`：`QED_DB_PASSWORD` 是否已配置（空视为未配置），子项目据此决定数据库能力降级。
- `reachable`：**启动时真实连接验证**（pymysql 认证探测，3s 超时）的结果快照，
  不得以配置布尔冒充；未配置密码不探测（`reason="未配置"`）。
- `reason`：不可达原因——`未配置`（不探测）/ `超时` / `认证失败` / `连接失败`
  （错误摘要不含密码与主机细节）。
- 变量来源与别名映射见[project-configuration.md](../design/project-configuration.md) 统一数据库小节。
- 字段变化（如新增库名列表）需同步更新本契约与 `backend/qed_engine/api/schemas.py`。
- 控制台**即时**连接探测走 `POST /database/test`（⑤），本端点始终保持启动快照语义。

### LLM 供应商启动自检

8900 **启动时对 `QED_API_PROVIDER` 对应厂商探测一次**（models 列表接口，免费、无 token
消耗，5s 超时），结果写启动日志（`启动自检：qwen LLM 可达=True（…）`）。未配置 key 不探测。
**强制规则**：密钥只出现在探测请求头，绝不进入日志/异常信息。

## ③ 数据透传·QED-Tracker（8901 适配）

前端（8903）只连 8900：目录/任务/教程/书籍契约归 8900 所有（数据域），内部经
`clients/tracker_client.py`（8901 客户端）适配 8901；8901 契约正文以 QED-Tracker
`docs/architecture/api-contracts.md` 为事实源，路径与 8901 一致（透传）。
8900 侧能力面分组语义（不构成端点契约）见
[cross-project-contracts §5](../design/cross-project-contracts.md)。

**五层语义**：教程（qt_knowledge）draft→confirmed（两态终态）；书籍（qt_books）为域级书库——选用态
`candidate/decided/parallel/retired` + 持有态 `owned/missing` + 下载生命周期
`downloading/downloaded/verified/failed`，归属由教程 refs 承载；渠道（qt_sources）一次尝试一条，
`ok` 表达成败。`GET /books` 被数据域·Axiom 预留路由占用（axiom.py，仅 GET，与 tracker 的
POST /books 不冲突）；书库按 kind/域/课枚举在 8901 侧为 `GET /books`，8900 论文面另以
`GET /papers/books` 承接（见「论文探索」节）。

### 目录与任务

#### `GET /api/v1/catalogs/{course_id}`

课程目录（知识点树，下载管理主数据源）。

**路径参数：** `course_id` — 课程目录标识。

**错误：** 404 未知目录、503 8901 不可达。

#### `GET /api/v1/tasks`

任务列表（前端任务面板轮询）。**返回：** `TaskRecord[]`。

#### `GET /api/v1/tasks/{task_id}`

任务详情（前端轮询单任务状态）。**路径参数：** `task_id`。**错误：** 404 任务不存在。

### 教程

#### `GET /api/v1/knowledge`

教程列表。默认过滤 rejected/superseded/failed（上游数据层保证）。

**查询参数：** `course_id`（可选）、`status`（可选）。

#### `GET /api/v1/knowledge/{knowledge_id}`

教程详情（含 `books[]` 所辖书籍列表）。**路径参数：** `knowledge_id`。
**错误：** 404 不存在。

#### `POST /api/v1/knowledge/{knowledge_id}/confirm`

教程 draft→confirmed（定稿：决定引用与简介，回填 `confirmed_at`）。
**路径参数：** `knowledge_id`。
**请求体（JSON，字段均可选）：** `textbook_ref`、`exercise_ref`（引用对象，含
`title`/`version`）；`textbook_intro`、`exercise_intro`（简介字符串，缺省为空串）。
**返回：** 200 定稿后的教程记录。**错误：** 404 不存在、409 非法状态迁移。

#### `PATCH /api/v1/knowledge/{knowledge_id}`

更新教程信息。**路径参数：** `knowledge_id`。
**请求体（字段均可选，仅传非空项）：** `name`、`position`、`intro`、`set_no`、`kind`、`notes`。
**返回：** 200 更新后的教程详情（含 `books[]`）。**错误：** 404 不存在。

#### `DELETE /api/v1/knowledge/{knowledge_id}`

物理删除教程及其孤立书籍数据（仍被其他教程引用的书保留）。**路径参数：** `knowledge_id`。
**返回：** 200 `{"ok": "true"}`。**错误：** 404 不存在。

### 书籍

#### `POST /api/v1/books`

书库化创建（201）：域级书库登记一本书（**无 `knowledge_id`**，归属由教程 refs 承载）。
必填 `book_id` + `title`；其余字段可选，8900 仅转发非空项。

**请求体：**
```json
{
  "book_id": "mathanalysis-b01",
  "title": "数学分析",
  "original_title": "Principles of Mathematical Analysis",
  "part": "",
  "authors": [{"name": "Rudin", "role": "author"}],
  "publisher": "高等教育出版社",
  "edition": "第3版",
  "year": 2006,
  "language": "zh",
  "roles": ["textbook"],
  "status": "candidate",
  "domain_id": "math",
  "notes": ""
}
```

**错误：** 409 `BOOK_ALREADY_EXISTS`；422 `INVALID_PARAMS`（book_id 格式错误/缺 title/值域错误）。

#### `GET /api/v1/books/{book_id}/sources`

书籍渠道尝试列表（详情弹窗，含失败留痕 `ok=0`，消费方自行过滤）。
**路径参数：** `book_id`。**错误：** 404 书籍不存在。

#### `POST /api/v1/books/{book_id}/sources`

登记一次渠道尝试（`ok` 表达成败；`channel` 默认 `manual`）。

**请求体：**
```json
{
  "channel": "internet_archive",
  "provider_id": "ia-12345",
  "page_url": "https://...",
  "download_url": "https://...",
  "file_keywords": "filename.pdf",
  "ok": true,
  "note": "可用"
}
```

#### `POST /api/v1/books/{book_id}/register`

原地登记（数据根内已有文件）：经 `mark_owned` 落 `holding=owned + file_path + download_state=downloaded`，
`status` 不变（跳过初筛门槛，保留完整性校验）。**请求体：** `{"relative_path"}`。

**错误：** 400 路径不在数据根内/PDF 校验失败、404 文件/书籍不存在、409 `CONTENT_IDENTITY_CONFLICT`、422 缺路径。

#### `POST /api/v1/books/{book_id}/fetch`

书级自动取书（完整五阶段：检索→确认→下载→staging 机器验收→`mark_owned` 登记）。
**返回：** 202 `{"task_id": "...", "book_id": "..."}`。

#### `POST /api/v1/knowledge/{knowledge_id}/fetch`

教程级批量取书（refs 聚合去重 → 排除已 owned → 默认仅 decided；顺序逐书，部分失败不中断）。
**返回：** 202 `{"task_id": "...", "knowledge_id": "..."}`。

#### `POST /api/v1/books/{book_id}/import`

人工导入书籍 PDF（**multipart/form-data**）：8900 将上传字节落系统临时文件 →
调 8901 import（完整性校验 / sha256 去重 / 原子落盘 → `raw/<domain>/<course>/<slug>_<sha8>.pdf`
+ `mark_owned`）→ 清理临时文件。**浏览器文件选择器上传，用户无需提供服务器路径。**

**请求体（multipart）：** `file`（必填，`.pdf`）+ `target_path`（可选，数据根相对路径；
缺省经 refs 反查课程目录，反查不到 422）。

**返回：** 200 登记结果（`{book_id, holding, file_path}`）。
**错误：** 400（非 PDF/空文件）、404 `BOOK_NOT_FOUND`、422、503。

#### `POST /api/v1/books/{book_id}/start`

开始下载（download_state none/failed → downloading，status 须为 decided）。**错误：** 404、409 `INVALID_TRANSITION`。

#### `POST /api/v1/books/{book_id}/fail`

标记下载失败（download_state downloading → failed，holding 仍 missing）。失败后可再次 `fetch` 重试。

#### `POST /api/v1/books/{book_id}/verify`

验收通过（download_state downloaded → verified 下载终态）。

#### `POST /api/v1/books/{book_id}/cancel`

取消下载（download_state downloading → none，status 保持 decided，不删除已落盘文件）；用于解除卡死的 `downloading`。
**错误：** 404、409（仅 `downloading` 可 cancel）。

### 领域与课程体系

领域/课程管理端点透传 8901。

#### `GET /api/v1/courses`

领域课程体系 `DomainSystem[]`（领域含嵌套课程，服务端按 sort_order 有序；下载管理数据源；
领域/课程行含 exploration_stage 探索状态）。

#### `GET /api/v1/domains`

领域列表（含 exploration_stage/level/classic_tracks/path_results）。

#### `POST /api/v1/domains`

手工新建领域。**请求体：**
`{"name","description?","stages?","level?","scope?","classic_tracks?"}`。

**错误：** 409 `DOMAIN_NAME_CONFLICT`（name 或 domain_id 已存在）、422 `INVALID_PARAMS`。

#### `PATCH /api/v1/domains/{domain_id}`

修改领域字段（name/domain_id 不可变；空 body = no-op）。
**可改字段：** `description/stages/level/scope/classic_tracks/path_results/exploration_stage`。

**错误：** 404 `DOMAIN_NOT_FOUND`。

#### `DELETE /api/v1/domains/{domain_id}`

删除领域（有课程 409 保护）。

**错误：** 404 `DOMAIN_NOT_FOUND`、409 `DOMAIN_NOT_EMPTY`。

#### `POST /api/v1/domains/{domain_id}/courses`

新增课程（手工维护与探索 apply 共用；course_id 缺省服务端生成）。**请求体：**
`{"name","stage?","sort_order?","description?","aliases?","track?","prerequisites?"}`。

**错误：** 404 `DOMAIN_NOT_FOUND`、409 `COURSE_ALREADY_EXISTS`、422 `INVALID_PARAMS`。

#### `PATCH /api/v1/courses/{course_id}`

修改课程（name/course_id 不可变；仅提交显式字段）。
**可改字段：** `stage/sort_order/description/aliases/track/prerequisites`。

**错误：** 404 `COURSE_NOT_FOUND`。

#### `DELETE /api/v1/courses/{course_id}`

删除课程（有教程 409 保护）。

**错误：** 404 `COURSE_NOT_FOUND`、409 `COURSE_HAS_KNOWLEDGE`。

#### `POST /api/v1/courses/{course_id}/knowledge`

导入/采纳课程知识（tutorials JSON，每套 = `set_no/name/position/intro/textbook_ref/
exercise_ref/parallel_ref`）：建 **draft** 教程行 + `status=decided` 书行（parallel_ref 建
`status=parallel`）并回填 `book_id`。**请求体：** `{"tutorials": [...]}`。

**返回：** 透传 8901 采纳结果体（形状以 8901 契约为准）；8900 在成功后把课程
`exploration_stage` 从未开始写为**待确认**。
**错误：** 404 `COURSE_NOT_FOUND`、409 `SET_NO_CONFLICT`、422 `INVALID_PARAMS`。

#### `POST /api/v1/domains/import`

手动领域 JSON 导入（六步流程第 1 步）：校验 manual@v1 → 写
`raw/{domain_id}/domains.json` → 既有领域置 `exploration_stage=已生成`。**只写文件不落库**
（课程由 confirm 双分支 / `courses/import` 承接）。

**请求体：** `{"domain": {...manual@v1 全文...}, "target_domain_id?": "..."}`。

**返回：** 200 `{"domain_id","file_path","exploration_stage":"已生成","message"}`。
**错误：** 400 `INVALID_PARAMS`（校验失败/文件不可读）、404 `DOMAIN_NOT_FOUND`（领域须先创建）、422 缺 domain。

#### `POST /api/v1/domains/{domain_id}/commit-import`

手动导入课程（六步流程第 3 步）：透传 8901 `POST /domains/{domain_id}/courses/import`，
从 `raw/{domain_id}/domains.json` 读 courses → upsert `qed_course` → 状态置 **待确认**。

**返回：** `{"domain_id","courses_created":N,"courses_updated":M,"exploration_stage":"待确认"}`。
**错误：** 400（domains.json 无课程）、404、409 `INVALID_TRANSITION`（状态须为 已生成/探索中）。

- 端点保留供离线/手动场景；前端「已导入」路径经 `confirm-domain` + `confirm-knowledge`
  桥接收口，`待确认` 状态下调本端点必 409（守卫只收 `已生成/探索中`）。

### 论文探索

发现论文＝`qt_books` 中 `kind=paper` 且无教程归属的书行。
**论文没有默认桶**——`domain_id` 必填且须为 `qed_domain` 已登记领域；8900 对论文面一律
**不补默认值、不做二次校验**，上游 422/404/409 原样透传给 8903 提示。链路分段责任与
展示态派生见 [downloads-flow §7](../design/downloads-flow.md)，UI 消费面见
[downloads-ui §4.4](../design/frontend/downloads-ui.md)。

#### `GET /api/v1/papers/books`

**用途：** 发现论文书行枚举。
**消费方：** 8903 领域论文栏，展示与分桶数据源见 [downloads-ui §4.4.6](../design/frontend/downloads-ui.md)。
**上游：** 8901 `GET /api/v1/books`，固定以 `kind=paper` 透传；调用方不能覆盖 `kind`。
**读写：** 只读；区别于 `GET /api/v1/books`（Axiom af_books 代理，占用中不可复用）。
**查询参数：** `domain_id`（可选）、`course_id`（可选）；AND 过滤，空值不施加该条件。

**返回：** 200 `QtBook.to_dict()` 全列数组（含 `kind`/`domain_id`/`course_id`＝8903 分桶唯一依据）；
无命中空数组。
**错误：** 上游 4xx 原样透传；503 表示 8901 不可达或返回 5xx。
**生命周期：** 在用。

#### `POST /api/v1/papers/recommend`

领域级论文探索任务提交（202，任务类型 `paper_recommend`）。请求体逐字段原样转发 8901。

**请求体：** `domain_id`（必填）、`recipe`（`frontier`\|`core`）、`goal`、`categories`、
`top`/`limit`/`years_limit`（缺省由 8901 配方决定）。

**返回：** 202 `{"task_id": "..."}`；进度经 `GET /api/v1/tasks/{task_id}` 轮询，
完成后经 `GET /api/v1/papers/selections/{selection_id}` 读报告。

**错误：** 422 领域缺失/不存在、`recipe` 非法、领域映射不到 arXiv 分类（须显式给 `categories`）；
409 同 scope 任务在跑（`TASK_ALREADY_RUNNING`）。

#### `GET /api/v1/papers/selections`

选书报告摘要列表（created_at 倒序）。**查询参数：** `domain_id`、`recipe`（AND 过滤，空值不过滤）、
`limit`。**返回：** 200 `{"selections": [{selection_id, domain_id, recipe, status, created_at,
recommendation_count}]}`。

#### `GET /api/v1/papers/selections/{selection_id}`

报告详情（候选 + 评分 + `status`）。**错误：** 404 `SELECTION_NOT_FOUND`。
评分理由只存报告侧（书行 `notes` 不含模型判断）——8903 要显示「为什么推荐」须读本端点。

#### `POST /api/v1/papers/selections/{selection_id}/adopt`

显式 pick → 8901 建 `kind=paper` 书行（202，任务类型 `paper_adopt`）。

**请求体：** `picks: [{rank, domain_id, course_id}]` 逐条落位——`domain_id` 必填且须已登记，
`course_id` 空=领域级（课程归属为纯逻辑分组，物理仍落领域级 `_general/papers/`）。
**返回：** 202 `{"task_id": "...", "selection_id": "..."}`。
**错误：** 422 picks 为空/rank 不在推荐内/落位领域或课程不存在或课程不属该领域；
404 报告不存在；409 同报告任务在跑。

**采纳不自动下载**：新行停在 `candidate`，取书须由调用方显式调
`POST /api/v1/books/{book_id}/fetch`（§③ 书籍面；8901 侧按 `kind=paper` 分叉直取 arXiv，
不做书名多渠道检索）。

### 探索会话（8900 自有）

会话态内存存储（进程重启即失，前端刷新后重新发起），TTL 2 小时惰性清理；管线执行中 8901
同步 dry-run（领域两步约 4 分钟/课程 tutorials@v2 约 90 秒），故 202+轮询必要；LLM 调用审计
由 8901 管线落 qed_llm_calls（经网关时 service=qed_tracker）。

#### `POST /api/v1/explore-sessions`

发起探索会话（202 + session_id + status；后台线程执行）。**请求体：**
`{"target":"domain"|"course","mode","domain_name?","domain_id?","course_id?","ref_text?","ref_doc_path?"}`。

**错误：** 422 target/mode 非法、target=domain 缺 domain_name、target=course 缺 course_id。

#### `GET /api/v1/explore-sessions/{session_id}`

轮询会话（status: running/waiting_name_confirm/ready/failed；ready 含 report + steps）。

**错误：** 404 会话不存在或已过期。

#### `POST /api/v1/explore-sessions/{session_id}/confirm-name`

名称确认（waiting_name_confirm → 以规范名重跑管线）。**请求体：** `{"name_override"}`。

**错误：** 404、422 缺 name_override、409 非 waiting 态。

#### `POST /api/v1/explore-sessions/{session_id}/apply`

应用所选（同步）：
- 领域 = POST /domains + 逐课 POST /domains/{id}/courses + exploration_stage=待确认（终态由 confirm-knowledge 收口）；
- 课程 = POST /courses/{id}/knowledge 采纳 draft 教程 + 课程 exploration_stage=待确认。

**请求体：** `{"selected":[...]}`。

**错误：** 404、422 selected 非数组、409 状态非法、503 8901 不可达。

#### `DELETE /api/v1/explore-sessions/{session_id}`

放弃会话（exploration_stage 回退未开始；会话即删）。

**错误：** 404。

### 领域探索五态门面（8900 自有）

`api/domain_explore.py` 六端点，定位为五态状态机门面：领域链路委托 8901 原生任务链
（`domain_explore`/`domain_explore_courses` 异步任务 + confirm/apply-results 端点，
六步流程含手动导入同链），8900 负责 task_id 内存登记、courses.json→课程行桥接
（apply-results 只删不建）与离线降级直写；课程探索保留 explore-sessions 会话通道，
课程确认经 `/courses/{course_id}/confirm` 收口（`exploration_stage` 走 8901 在线写，8901 不可达时降级直写）。
终态写点矩阵与降级规则见
[domain-explore 设计](../design/downloads-flow.md) §5.2/§5.4。

#### `POST /api/v1/domains/{domain_id}/explore-knowledge`

提交领域探索任务（未开始/失败/已生成→探索中，成功后由 8901 写已生成）：
校验领域存在后提交 8901 原生 `domain_explore` 任务；名称冲突时任务挂起待确认 +
`explore_pending.kind="name_confirmation"`（经 confirm-domain 重提）。
**请求体：** `{"mode":"direct"|"web"}`。
**返回 202：** `{"domain_id","task_id","exploration_stage":"探索中","message"}`；task_id 登记内存表
（进程重启失效，8901 侧任务不受影响）。
**错误：** 404 领域不存在、409 探索进行中、502/上游码透出（探索任务离线不可降级）。

#### `POST /api/v1/domains/{domain_id}/confirm-domain`

确认领域（已生成→探索中）：透传 8901 原生 confirm（upsert domain + 异步 courses@v8 任务，
成功后写 courses.json + 待确认）。`explore_pending.kind="name_confirmation"` 挂起时改为
改名（可选）并重提领域探索任务。
**请求体：** `{"name?"}`。**返回 202：** `{"domain_id","task_id","exploration_stage":"探索中","message"}`。
**错误：** 404、409 非「已生成」且非名称确认挂起。
**降级：** 8901 连接失败→共享表直写探索中 + `"degraded":true`（离线路径：任务未提交，
手动导入数据在 `domains.json`/`courses.json`，由 confirm-knowledge 收口）。

#### `POST /api/v1/domains/{domain_id}/confirm-knowledge`

确认课程（待确认→已完成）：唯一「已完成」收口写点。桥接 `raw/{id}/courses.json`→课程行
（同名更新、缺失建行）后调 8901 apply-results（未选课程行由 8901 级联删除）；手动导入
（六步流程）同路径。`explore_pending` 不承载导入挂起（kind 统一为 `review_results` /
`name_confirmation` / `error`）。
**请求体：** `{"selected?":[course_id|名称]}`（缺省全选，manual 六步流程步骤 4 语义）。
**返回：** `{"domain_id","ok":true,"exploration_stage":"已完成","applied":N,...}`。
**错误：** 404、409 非「待确认」/课程清单不可用（courses.json 缺失或为空）/选中不匹配、
降级失败 502（共享表不可写）。

#### `POST /api/v1/courses/{course_id}/explore-knowledge`

发起课程探索（目标态：探索中）：创建 `target=course` 会话（explore-sessions 通道）。
**请求体：** 同 explore-knowledge。**返回 202：** `{"session_id","status","message"}`。
**错误：** 500（课程存在性由会话管线校验）。

#### `POST /api/v1/courses/{course_id}/confirm`

课程探索确认：课程 `exploration_stage` 从「待确认」写为「已完成」
（`shared_tables.set_course_stage` 经 8901 `PATCH /courses` 在线写，8901 不可达时降级直写）。**返回 200：**
`{"course_id","ok":true,"exploration_stage":"已完成","message"}`。
**错误：** 404（课程不存在）、409（当前状态非「待确认」）、500（状态写入失败）。

#### `GET /api/v1/domains/{domain_id}/explore-status`

领域探索状态轮询：返回
`{"domain_id","name","exploration_stage","active_session","task_id","explore_pending","available"}`。
`active_session = (exploration_stage=="探索中")`；`task_id` 取内存登记表（重启后 null，
前端按阶段轮询不受影响）；`explore_pending` 取库内值，待确认且库内无值时从
courses.json 合成 `{"kind":"review_results","courses":[...]}`（原生任务链成功不写 pending）。
领域不存在或查询异常时降级返回 `available:false` + `exploration_stage="未开始"`（200，不抛错）。

### 错误映射（③ 数据透传·QED-Tracker）

8901 返回 4xx（如 409 状态机冲突）→ 8900 同码透传上游 detail（前端既有 409 处理生效）；
8901 连接失败/5xx → 503 + `QED-Tracker 服务不可达：…`（前端据此降级显示，独立性铁律）。
create/register 缺必填字段由 8900 校验直接 422，不请求 8901。

## ④ 数据透传·Axiom-Flow（8902 适配）

前端（8903）只连 8900：Axiom-Flow 解析管理数据归 8900 所有（数据域），内部经 8902 HTTP
客户端适配 8902。8902 契约事实源：Axiom-Flow `docs/architecture/api-contracts.md`；8900 侧能力面
分组语义见 [跨项目契约](../design/cross-project-contracts.md)，职责边界与全链路数据流见
[文档解析管理·全链路设计](../design/parsing-flow.md)。
**解析管线在 Axiom-Flow 直连模型服务，不经 8900 网关**（见 §⑤ 说明）。

### 端点表

| 端点 | 语义 | 内部适配 |
| --- | --- | --- |
| `GET /books` | 书目列表（af_books：课程归属 domain_id/course_id/course_name + ingest/解析进度） | AxiomClient.list_books |
| `GET /books/{book_id}` | 单本详情（8902 `BookOut` 原样透传：`file_path` 数据根相对路径 + `ingest_status`/`page_count`，前端 PDF 直显判定源） | AxiomClient.get_book |
| `POST /books/sync` | 同步已验证书目：8900 聚合 8901 verified 书目 → 8902 upsert af_books（幂等，book_id 同源 qt_books）；payload 按 8902 `BookSyncItem`（`file_path`=8901 relative_path、`authors` 为 `{name,role}` 对象数组、`roles` 原样透传供 8902 派生 `doc_kind`，不发 sha256/page_count） | AxiomClient.sync_books |
| `GET /books/{book_id}/pages` | 逐页状态清单（8902 `PageListOut` 原样透传：`scope`/`total`/`pages[{page_no,status,has_artifact,error,edit_count}]`，不分页）；作用域为可见读面版本＝已解析页最多的可见版本，`active_job_id` 仅在页数并列时优先；解析管理「解析全部未完成页」据此算未解析/失败页集合 | AxiomClient.list_page_states |
| `GET /books/{book_id}/pages/{page_no}` | 单页完整数据（原页图 URL + markdown + blocks + 编辑合并 + `furniture_blocks` 家具块标记——8902 读时派生的类型维∪跨页重复线块下标，本层原样透传）；8902 `PageData` 无 `page_no`，由 8900 用路径参数补写，并把相对 `image_url` 重写为 8900 页图代理绝对地址（serve_web 不代理 /api）；`blocks[].type` 是**人工改判后的生效类型**（8902 按同生效版本的 edit 意图行读时叠加，`markdown` 与产物文件不改写） | AxiomClient.get_book_page |
| `GET /books/{book_id}/pages/{page_no}/image` | 原页图代理（8902 image_url 为相对路径，浏览器只连 8900） | 透传流 |
| `GET /books/{book_id}/file` | **源 PDF inline 流（8900 本地端点，不透传 8902 内容）**：经 `GET /books/{book_id}` 取 `af_books.file_path`（数据根相对路径）→ 在 `QED_DATA_ROOT` 下解析并做包含性校验（越界 400）→ FileResponse inline；`file_path` 空或文件缺失 → 404（前端降级），8902 离线 → 503 | AxiomClient.get_book + FileResponse |
| `GET /books/{book_id}/manifest` | 产物清单（文件路径/大小/哈希）；8902 每次重算并写回该可见读面版本的 `manifest.json`，属读并持久化写回 | AxiomClient.get_book_manifest |
| `POST /books/{book_id}/ingest` | ingest 透传（8902 渲染页图，元数据落 af_books，不调模型）→ `{book_id,page_count,sha256,ingest_status}`（工作台/列表「书页入库」按钮硬依赖）；大书页图渲染分钟级 → 超时分层 8903 300s / 8900→8902 单请求 300s（通用约定的同步例外） | AxiomClient.ingest_book |
| `PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/edit` | **块编辑门面（本契约消费面一律走 `/edit`）**：`{verdict?, note?, corrected_text?, corrected_bbox?, corrected_type?}` 字段全可选（verdict 枚举 ok/bad、`corrected_type` 受 8902 `BlockType` 十枚闭集，非法皆 422 且不打上游），透传 8902 EditRecord 原样返回；`corrected_type`＝人工块类型改判，由 8902 在**读侧**叠加到块序列（8900 与 8903 都不自建类型合并腿） | AxiomClient.edit_block |
| `GET /books/{book_id}/pages/{page_no}/edits` | 页级块编辑记录列表（EditRecord[]，进入页时合并回显） | AxiomClient.get_page_edits |
| `PUT /books/{book_id}/pages/{page_no}/structure` | **页结构意图全量声明**：`{adds:[[x0,y0,x1,y1]…], deletes:[locator…], merges:[{targets:[locator…]}…]}`，三选一定位（block_index/region_id/bbox 恰好给一项）；**全量声明、缺席即撤销、幂等、跨版本存活**（页级作用域，`job_id` 恒 `''`）；8902 受理时把下标换算成可见读面版本的几何锚；响应 `RegionRecord[]`（region_id/op/bbox/anchor_bbox/members/kind/note）原样透传；判定序正本在 8902——无生效版本 404、意图取值违规 400（超每页 16 框/定位违规/越界 bbox）、请求体未知键 422 全部原样回给 8903；8900 **不套请求体形状模型**（pydantic 会静默丢未知键，把「拼错字段」变成「清空声明」）；不调模型（画框先于解析）。带 `add` 框的页解析改走区域驱动：逐框裁剪提交、一框至多一块、框间空隙不成块（PP-21） | AxiomClient.put_structure |
| `PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | 块判定写入（verdict 枚举 ok/bad；422 校验）；**过渡门面**（状态=过渡），内部转 8902 `PUT …/edit`；替代与处置见「退役与过渡」 | AxiomClient.edit_block |
| `GET /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | 块判定回显；**过渡门面**（状态=过渡），内部走 8902 页级 `GET …/edits` 过滤 block_index，无记录 → 8900 合成 404 | AxiomClient.get_page_edits |
| `POST /parse-jobs` | 提交解析任务（202；pages 缺省全书；`engine` 缺省 mineru） | AxiomClient.create_parse_job |
| `GET /parse-jobs` | 任务列表（透传 8902 列表端点：`book_id`/重复 `status` 过滤 + `active` 标记；前端打开工作台恢复在飞任务防重复建任务） | AxiomClient.list_parse_jobs |
| `GET /parse-jobs/{job_id}` | 任务状态与进度（queued/running/completed/failed；8902 `ParseJob` 主键为 `id`，`progress` 为对象 `{parsed,total,error}`，8900 原样透传） | AxiomClient.get_parse_job |
| `GET /parsing/tree` | 左侧树聚合信封 `{nodes, sources}`：`nodes`＝8900 共享表（领域→课程）+ 8902 af_books；`sources`＝`{shared_tables: ok\|empty, axiom_flow: ok\|offline}` 标两种降级来源，8902 离线时 `nodes` 仍含领域→课程且返 200 | 解析树聚合 |

### 知识点梳理透传面（④·af_kp，一比一镜像）

af_kp 的读写面**接口与库变更全归 Axiom-Flow**：8900 不建列、不重述形状、不给请求体套第二份
闭集校验，路径与 8902 逐字相同；8900 消费面与本表同序、不设别名。形状、判定序与
门槛的事实源仍是 Axiom-Flow `docs/architecture/api-contracts.md`，本表只登记消费面与本组的错误映射。

**唯一加工项＝工作区回包的书级 `stage`**：8902 带回则原样透传；8902 未带时由 8900 就同一份 `nodes` 与本书目录批次账面就地派生
`{rows, endorsed_rows, blank_summaries, unlocated_rows, done}`（统计域＝`gen_status='candidate'`
且 `node_type ∈ {chapter, point}`，`done`＝四条件合取，未定位＝锚点非空且全落目录页），取不到
目录页集合时整枚不补（宁可黄、不假绿）。前端只消费 `stage.done`，不在屏侧另算。

| 端点 | 语义 | 内部适配 |
| --- | --- | --- |
| `POST /kp-jobs` | 提交梳理批次（202 受理；请求体是 `book_id`＋可选 `page_start`/`page_end`＋可选 `review_note`＋可选 `stage`（`full`／`outline`／`content`／`exercise`，`outline`＝只梳理目录、知识点阶段整条不发起；`content`＝拿在册目录只补知识点并同批写节级总结、**该书零在册目录行时 422 点名「先解析目录」**；`exercise`＝习题梳理，受理面按「种类 × 阶段」闭集判：习题集只收 `exercise`、教材四值全开）＋可选 `target_book_id`（配套模式的教材书 id，只许与习题集 `stage='exercise'` 同批，目标须 `doc_kind='textbook'` 且整本达到可梳理状态）＋可选 `retry_node_ids`（选中题行重解析，只对 `stage='exercise'` 合法，逐枚要求「行在目标书 ∧ 来源书＝本书 ∧ 未确认」，空表＝首发、不设续跑），**无 `engine`**——引擎取 8902 槽位；页区间缺省＝整本、给出即单章范围，`content` 批次按「在册目录行的起点页落在区间内」筛选；8900 原样转发请求体 | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp-jobs/{gen_batch}` | 单批次进度与流水账面：`in_flight` 取本批 `draft` 行与解析进程内的在途登记，不看流水 `status`；「刚受理、行未落」时读 **200＋`counts` 全零**而不是 404；`ledger` 为 `null`＝流水还没写出 | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp` | 整册工作区（目录＋点＋未归档池＋复核标记＋书级 `stage`，习题书另带 `exercise` 读对象；不分页；空 `nodes` 返回 200 且属于合法空状态，不是 404）。`stage` 是根侧唯一加工项，口径见本节末段；`exercise` 与题行两枚来源键原样透传 | AxiomClient.kp_relay ＋ 根侧读时派生 |
| `PATCH /kp/nodes/{node_id}` | 人工背书域写入（只发被点名的键；显式 `null` 与缺席是两件事，8900 不改写请求体） | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/confirm` | 确认／撤回（置位跑可回指校验，撤回永远可执行；**422 正文与 200 同形**，界面判 `missing` 而非判状态码） | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/summary` | 单点总结重生成（梳理屏详情面「一键生成／重新生成」的**总结腿**；请求体＝`if_rev` ＋可选 `revision_note`；**章与知识点各走一条取材**——章取整章章材料，条取投影行页窗；「只有章／知识点可重生成（习题与其他 422）」「在飞批次 409」「模型空回复不写」由 8902 判定）。**同步腿**＝一次模型调用：上流超时 **600s**，其余梳理腿沿用 30s——不回 202、不建批次；`revision_note` 与 `if_rev` 同样逐字透传，8900 不解释 | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/narrative/generate` | 章导读单点生成（梳理屏详情面「一键生成／重新生成」的**导读腿**，课程学习只展示、不调用；请求体＝`if_rev` ＋可选 `revision_note`，「只有章节可生成」「在飞批次 409」「空导读不写」「覆盖已有导读」由 8902 判定）。**同步腿**＝一次章级模型调用：与总结腿同一档，上流超时 **600s**，不回 202、不建批次 | AxiomClient.kp_relay |
| `PUT /kp/nodes/{node_id}/narrative` | 长文写腿（收一篇**已成文**的正文 → 8902 落书目录并写指针列，回显正文；上限与判定序正本在 8902，本组只搬字节） | AxiomClient.kp_relay |
| `GET /kp/nodes/{node_id}/narrative` | 长文读回（8902 按派生路径读文件而不读列；**缺文件是 200 带 `exists=false`**，不是 404——「节点存在但正文缺」不等于「节点不存在」） | AxiomClient.kp_relay |
| `PUT /books/{book_id}/kp/outline` | 目录整批声明（缺席只降级、不删行、幂等） | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp/export` | 已确认视图（`confirmed=1`，目录先于点）＝根侧只读拉取面 | AxiomClient.kp_relay |

**本组的错误映射与解析面不同，且是刻意的**：8902 返回什么状态码与正文，8900 就原样回什么
（`Response(content=…, status_code=…)`），只有**连接失败**合成 503 + `Axiom-Flow 服务不可达：…`。
理由三条：① confirm 的 422 正文与 200 同形，套一层 `{"detail": …}` 等于把界面逼成先判码再判体；
② `if_rev` 冲突的 409 **先于**形状校验，响应正文应保留「当前 rev」这条人工可读信息；③ 槽位未接入与探活失败是上游**主动**的 503（detail 点名 `AXIOM_KP_ENGINE`），与「服务不可达」
是两件事，合成一条就把配置错误读成宕机。解析面（上方端点表）的「4xx 透传 detail、5xx → 503」
维持原样；两组共用 §④ 但各有一套映射，判定序、闭集与零写入门槛全在 8902，本表不复述。

**零新根侧列/表**：af_kp 归 8902 私有，本组不在 8900 落任何库。唯一的根侧记账面是模型调用——
梳理批次的文本调用由 8902 组好提示词后经 `POST /api/v1/llm/text` 上送归因，`qed_llm_calls`
只由 8900 落一行（口径见 §⑤ 与 [cross-project-contracts.md](../design/cross-project-contracts.md) §4）。

**工作区读面的派生字段**：整册工作区与导出面逐行提供 `page_start`／`page_end`：目录行＝本行起点页到下一枚目录行起点前 −1 页、末行到全书末页；点行＝自己锚点两端；缺 `af_books.page_count` 时折回起点页。整册工作区、导出面与单行回显另提供 `start_block`／`end_block`：起点页上属于本行的第一块、终点页上属于本行的最后一块（`null`＝整页）。`content` 批次的进度账面提供 `result.outline_summary_rows`，只计真正落笔的节级总结。上述字段均由 8902 派生，8900 原样透传。

**习题集工作区**：`stage='exercise'` 受理后，工作区回包提供 `exercise`——`kind∈{companion, standalone}`、`target_book_id`、`items[]`（题行身份 `node_id`／`item_no`／`parent_id`、页区间、三值 `status`、`pack`、`confirmed`、来源两键）、`packs`、`pending_reparse`、`unmatched[]`、`done`。`done` 是习题书的完成读数（题行 > 0 ∧ 题包数 == 题行数 ∧ 待重解析零枚）；未匹配解答只披露、不挡完成、不入库。题行在共享行上提供 `source_book_id`／`source_pages` 两枚来源键（非习题行恒空）。`exercise.items[]` 逐行可另带 `pair_state`、`pair_reason`、`verify_state`、`verify_verdict`、`verify_note` 五枚审核字段；审核只披露，不改配对、不删行、不自动确认。8900 对上述键与对象原样透传。

### 错误映射（④ 数据透传·Axiom-Flow）

8902 返回 4xx（400 参数非法 / 404 book/page 不存在）→ 8900 同码透传上游 detail；
8902 连接失败/5xx → 503 + `Axiom-Flow 服务不可达：…`；8901 连接失败/5xx →
503 + `QED-Tracker 服务不可达：…`（前端据此降级显示，独立性铁律：8901/8902 离线不影响
其他界面）。`/books/sync` 同时依赖 8901（取数），8901 不可达 → 503
`QED-Tracker 服务不可达（同步取数失败）：…`。

## ⑤ 监控诊断、LLM 网关与共享检索

支撑前端控制台的组件监控（GPU / 模型槽位 / 日志 / 8900 自身重启）、LLM 网关，以及供
Axiom-Flow / QED-Tracker 复用的可信术语定义取证。实现于 `services/log_viewer.py`、
`services/monitor.py`、`services/retrieval.py` 与 `services/llm/`（网关/客户端/模型管理器/
调用记录）；检索路由独立挂 `api/retrieval.py`，其余路由挂 `api/control.py`。

### POST /api/v1/retrieval/definitions

零模型、零数据库的术语定义取证。请求只接受术语与消歧背景，不接受任意 URL、路径、代理或
密钥；未知字段、空术语、超过 8 词、单词超过 120 字符或 `limit` 越界均返回 422。

```json
{"terms": ["图灵机", "Turing machine"], "domain": "计算机科学", "language": "zh", "limit": 3}
```

- `language ∈ {zh,en}`，默认 `zh`；`limit` 为每词证据上限，默认 **3**，范围 1～**4**
  （4 只用于组合词「领域（范围）」：领域 2 条 + 范围 2 条，2026-12-12 用户定案）。
- 来源按「腿」分层取证（2026-12-02 渠道定稿 v3）：**中文权威（中文维基）→ 英文权威
  （MathWorld、PlanetMath）→ 中文补充（术语在线，当前需登录故空置）→ 英文补充（nLab、
  SEP 专题）**；同词命中多条时先按此腿序合并，再按 `authority_code` 降序取前 `limit` 条
  （2026-12-12 权威阶梯反转后，英文维基 A4.5 排在中文维基 A4 之前，与「英文维基证据更硬」
  的裁决一致）。中文术语经服务端
  登记表映射为英文检索词后才查英文源，未登记不派英文源（不猜不模糊）。
- 各源抽取判据不同且均已实测：中文维基用 MediaWiki API（`redirects=1` 防简繁重定向说明页、
  `variant=zh-cn` 转简体、`pageprops.disambiguation` 判消歧）；MathWorld 取
  `Begin/End Content` 或 `div.entry-content`，公式图片 `alt` 内联回文本，空壳条目沿 See 段
  取真条目；PlanetMath 用无分隔 slug，**不存在的条目会返回 200 + 首页**，故必须标题严格匹配；
  nLab 正文不在首个 `<p>`（侧栏导航），锚定 `Idea/Definition` 章节标题。
- 定义成句用**结构判据**（长度 + 空洞数 + 系动词），不用线索词白名单。
- 顶层 `status` 与词级 `status` 均为 `ok/partial/no_evidence/unavailable`：`ok` 表示本次
  实际尝试来源均成功且有证据；`partial` 表示已有证据但存在失败；`no_evidence` 表示请求成功
  但无证据（含 404、源确无该条目、标题不匹配）；`unavailable` 表示无证据且网络或解析失败。
  状态不宣称绝对正确或全来源覆盖。
- 每条证据含 `source_id/title/url/institution/source_type/excerpt/locator/language/fetched_at/
  revision/content_sha256/license/matched_term`，另有 `granularity`（默认 `self`）、
  `via_proxy`（本次是否经代理取得）、`evidence_role`（`external`；教材正文腿预留 `textbook`）、
  `term_normalized`（源站实际命中的规范术语）、`authority_code`（**A1–A5，从低到高，A5
  最强**：A5 国际标准/国标/官方学科目录 → A4.5 英文权威百科 → A4 中文百科与部委目录/预印本
  分类 → **A3.5 顶尖高校课程目录与术语库** → A3 专业学会分类 → A2 开放学术元数据 →
  A1 社区/商业聚合；2026-12-12 用户裁决方向、2026-12-14 补 A3.5 档，旧口径 A1 最硬已反转）。
  **可用性分界**：A5/A4.5/A4 可直接支撑判断；A3.5 及以下只在带简介或定义时作有效参考。
  **课程用途提级**：高校源（MIT OCW／Stanford／清华）在 `#course_list` 与 `#prerequisite`
  两种用途上取 **A4.5**，其余用途沿用 A3.5。摘录为原文短引、
  不翻译，hash 对实际返回摘录计算；许可不明为 `unknown`，不合成统一定义或可信度小数。
- 安全与预算：HTTPS 443、精确主机/路径白名单、不跟随 HTTP 重定向、拒绝压缩传输。**直连模式**
  （`QED_HTTP_PROXY` 为空）仍做 DNS 全公网校验后固定 IP 连接，保留原域名 Host/SNI 与证书校验；
  **代理模式**（`QED_HTTP_PROXY` 非空，如 `http://127.0.0.1:7897`）由代理解析目标、不再做本机
  公网 IP 校验，TLS 仍对原域名校验、不关闭。每批总 deadline **12s**、每词最多 12 次 HTTP 尝试、
  并发 4、单响应与解码后正文各不超过 1MiB。摘录长度按语言分档（中文约 **1000** 字、英文约
  **4000** 字，1:4），再按**段落功能**筛出定义/范围/方法并剔除历史/应用，最后按 **token**
  （单条约 1000）收口；整批预算按 token 计（6000）。代理只由配置中心决定，请求侧不能传代理。
  出网失败如实降级。
- **组合词「领域（范围）」**（2026-12-12 用户定案）：`X（Y）` 表示「领域 X 下的范围/方向 Y」，
  两段都检索。先判 Y 是否为本地区分表中 X 的下级方向——是则给本地证据说明「这是本地的划分」；
  不是（如「高等数学」在本地表中无条目）则按独立词条取 Y 的范围证据。证据上限放宽到 4 条。
- **本地证据边界**（2026-12-12 用户裁决）：只有 `dataset/raw/reference-taxonomies/` 内的
  MSC 2020 / GB/T 13745—2009 / ACM CCS 2012 / MOE 学科目录 / arXiv 分类表算本地证据，
  `source_id` 形如 `local-<表名>`、`url` 用 `local://reference-taxonomies/...`、`locator` 为
  条目代码（`#domain` / `#direction` / `#course_list` 标用途），`excerpt` 为原表代码+名称+
  简介原文，不改写不总结。**原表无简介时简介为空**——领域证据不得拿下级条目冒充简介
  （2026-12-12 用户裁决），下级条目单独作为课程清单证据（`#course_list`）。
  **课程清单的取源优先级**（2026-12-14 用户裁决）：外部顶尖高校（MIT／清华等，课程用途
  A4.5）优先；本地清单**只在没有外部课程证据时兜底**输出，不占主体条数。
  **先修关系不得参考本地**（本地 `domains.json` 是我们经其他渠道梳理的，不是权威源）。
  馆藏导引原文与书籍库（`qt_books`）**不算证据**，用于书籍案例算违规；
  `qt_books` 书目查询链路不得作为书籍证据来源。
  本地表缺失（数据根未就位）时索引为空，检索只走网络腿，不因缺表失败。
- 进程内 LRU 缓存最多 1000 项，正结果 24h、负结果 5min；缓存键含术语、领域、语言、limit
  与来源策略版本（当前 `w3-2026-12-12`）。响应顶层含 `elapsed_ms/cache_hit`，词级含
  `reasons/cache_hit`。

### GET /api/v1/logs/{service}

服务日志查看（错误诊断）：读取 `/services` 注册表单元的**实际写入日志**（生命周期脚本托管单元
读其脚本产物 `<workdir>/logs/qed-<unit>-serve.log`，8901/8902 在各自仓库、8903 在根 `logs/`；
8900 自身读根 `logs/config.log`；**白名单**，越权 404；文件不存在返回空行）。

```json
{"service": "tracker", "log_path": "D:/coding/QED-Engine/QED-Tracker/logs/qed-tracker-serve.log",
 "lines": ["...", "..."]}
```

- 查询参数：`tail`（返回行数，默认 200，上限 1000）、`keyword`（子串过滤，可选）。
- 白名单 = 服务注册表（service-hosting.md）内各单元 name；未知服务 404。

### GET /api/v1/monitor/gpu

GPU 状态（nvidia-smi 解析 + Windows 性能计数器 + 系统内存）：型号、显存总量/已用、
利用率、占用进程列表（含 kind 分类）、系统内存使用。

```json
{"available": true, "name": "NVIDIA GeForce RTX 4080", "memory_total_mb": 16376,
 "memory_used_mb": 4096, "utilization_percent": 65,
 "processes": [{"pid": 1234, "name": "LM Studio", "memory_mb": 4096, "kind": "model"}]}
```

- `available=false` 附 `reason`（nvidia-smi 不存在/无 GPU/解析失败）。
- **双口径**：利用率取 Windows 性能计数器
  `\GPU Engine(*)\Utilization Percentage`（任务管理器同源），响应带 `utilization_source`；
  逐进程 `memory_mb` 用 `\GPU Process Memory(*)\Dedicated Usage`（分配口径）按 pid 匹配，
  缺失回落 `None`。nvidia-smi 整卡 `memory.used/total` 保持物理驻留口径——
  两口径定义不同（分配 vs 物理驻留），前端以脚注说明。
- **同源差异提示**：PDH 分配口径总和与 nvidia-smi 物理驻留可能不一致，属定义差异；
  前端饼图剩余片用 `max(0, used − Σ进程)` 兜底并标注。
- `processes[].kind`：模型进程名关键词白名单
  （lm studio/lmstudio/llama/qwen/mineru/python/vmmem/ollama，大小写不敏感包含匹配）
  命中 → `"model"`，其余 → `"other"`；前端饼图据此高亮「非模型任务占用」。
- Windows WDDM 模式下每进程显存为 `[N/A]`/`[Insufficient Permissions]` → 该行保留，
  `memory_mb` 由 PDH 补（取不到则为 `None`）；`[Insufficient Permissions]` 进程名按 pid 经
  tasklist 补全真实名；compute-apps 不含部分图形进程，前端以「总量 − Σ进程」呈现
  「系统·图形占用」片；全部无 MB 时饼图退化已用/空闲。
- 该数据用于控制台 GPU 总览条与显存构成饼图（≥95% 警告、60s 自动刷新）。

### POST /api/v1/models/{name}/start

本地模型槽位启动，经 `model_manager.operate_model`（**单活仲裁**：`QED_RESOURCE_GUARD`
启用时启动前先停其他在跑槽位）。`name ∈ {text, vision}`，旧名 `qwen`/`mineru` 为别名
（状态=过渡，见「退役与过渡」）。

```json
{"name": "text", "status": "starting"}
```

- **槽位来源 = api（`manifest.source` > `QED_API_SELECT`）→ 409**（云端无启停语义）；
  来源 = local 允许启停（按**槽位生效来源**判定）。
- 未知 `name` → 404（槽位校验同步完成）。
- **派发即返回**：启停操作在 8900 后台线程执行（local 模型加载可达分钟级），HTTP 响应不被
  操作本体阻塞；同槽位已有操作进行中 → 409（槽位级 in-flight 互斥，操作结束自动释放）。
- 状态收敛由前端轮询 `GET /models/{name}` 的 `ready` 字段判定（轮询窗口模型侧为 300s）。

### POST /api/v1/models/{name}/stop

停止本地模型槽位（lmstudio=卸载模型保留 server；docker=停生命周期脚本）；
槽位来源 = api → 409；未知 name 404；派发即返回 + in-flight 409（同 start）。

```json
{"name": "vision", "status": "stopping"}
```

### POST /api/v1/models/{name}/restart

重启本地模型槽位（先停后启，单活仲裁经 model_manager）；槽位来源 = api → 409；未知 name 404；
派发即返回 + in-flight 409（同 start）。

```json
{"name": "text", "status": "starting"}
```

### POST /api/v1/models/{name}/select

槽位运行态选择：`{source?, runtime?, model?}`（至少一项）写入
`model/<槽位>/manifest.json` 的对应字段（重启保留，解析优先级最高）：

| 字段 | 取值 | 写入 |
| --- | --- | --- |
| `source` | `api` \| `local` | `manifest.source`（槽位来源） |
| `runtime` | `lmstudio` \| `llamacpp` \| `docker` \| `default` | `manifest.runtime`（`default` = 清空回退全局默认） |
| `model` | 注册表身份名 | `manifest.active`（向后兼容 `{model}` 单字段） |

槽位名支持旧名别名（状态=过渡）；`embedding` 无运行态 manifest → 404；未知槽位/身份/runtime → 404；
`source`/`runtime` 非法取值 → 422。select 不受来源限制（两来源均可写）。

```json
{"name": "text", "status": "selected"}
```

### GET /api/v1/models/{name}

槽位状态（控制台三卡数据源）：

| 字段 | 说明 |
| --- | --- |
| `source` | 生效来源 `api` \| `local`（`manifest.source` > `QED_API_SELECT`；无本地候选的 embedding 固定 `api`） |
| `channel` | 生效渠道：api → `direct`（直连）；local → runtime 名 |
| `runtime` | local 时 `lmstudio`/`llamacpp`/`docker`；api 空 |
| `identity` / `model` / `provider` / `base_url` | 生效身份 / 模型 / 提供方 / 端点 |
| `description` | 当前身份一句话备注（控制台「备注」行） |
| `ready` | api=API_KEY 已配置；local=绑定模型探针就绪 |
| `availability` | 可用性文本：可用 / 不可用 / 未就绪 |
| `health_state` | 监督器防抖定态：`ready` \| `degraded` \| `down` \| `starting` \| `""`（未观测/监督器关闭）；`starting`＝start/restart 派发后的启动宽限窗口内（`QED_MODEL_START_GRACE_SECONDS` 默认 180s），窗口内不判掉线 |
| `health_reason` | 定态原因稳定文案（含水位/宽限等），进仪表盘徽章 tooltip |
| `gpu_visible` | 容器内 GPU 可见性（`true`/`false`；不适用＝`null`） |
| `last_flip` | 最后状态翻转 ISO 时刻 |
| `source_options` | 来源下拉：`[{value,label,status}]`（status = available / pending；embedding 的本地部署为 pending） |
| `channel_options` | 渠道下拉：`[{value,label,status}]`（status = available / pending；`default` 为全局默认） |
| `options` | 模型下拉（按来源 × 渠道过滤）：`[{value,label,description}]` |
| `notes` / `error` | 回退告警 / 解析失败原因 |

未知槽位 → 404。

```json
{"slot": "text", "source": "local", "channel": "lmstudio", "runtime": "lmstudio",
 "identity": "qwen3.8-27b", "model": "qwen3.8-27b", "provider": "lmstudio",
 "base_url": "http://127.0.0.1:5001/v1", "description": "Qwen3.8 27B，本机 LM Studio 已下载",
 "ready": true, "availability": "可用",
 "source_options": [{"value": "local", "label": "本地部署"}, {"value": "api", "label": "API 调用"}],
 "channel_options": [{"value": "default", "label": "默认", "status": "available"},
                     {"value": "lmstudio", "label": "LM Studio", "status": "available"},
                     {"value": "docker", "label": "Docker", "status": "pending"},
                     {"value": "llamacpp", "label": "llama.cpp", "status": "pending"}],
 "options": [{"value": "qwen3.8-27b", "label": "qwen3.8-27b",
              "description": "Qwen3.8 27B，本机 LM Studio 已下载"}],
 "notes": [], "error": ""}
```

### GET /api/v1/monitor/{slot}

槽位泛化探针：`text` 按槽位渠道探 OpenAI 兼容端点（`QED_MODEL_URL`）；
`vision` 探 MinerU `/health`（`QED_OCR_MODEL_URL`）；`embedding` 无本地 runtime
（恒 `reachable=false` + 原因）。未知槽位 → 404。
旧名 `/monitor/qwen`、`/monitor/mineru` 为过渡别名（状态=过渡，见「退役与过渡」）。

```json
{"slot": "text", "runtime": "lmstudio", "reachable": true,
 "base_url": "http://127.0.0.1:5001/v1", "models": ["qwen3.8-27b"], "reason": ""}
```

### GET /api/v1/monitor/qwen

**状态=过渡**（替代：`GET /monitor/{slot}` 之 `text`）。本地 LLM（Qwen，OpenAI 兼容）探测：
服务可达性 + 已加载模型。

```json
{"reachable": true, "base_url": "http://127.0.0.1:5001/v1", "models": ["qwen3-8b"],
 "reason": ""}
```

- 探测目标与超时沿启动自检模式（未配置不探测）；默认
  `http://127.0.0.1:5001/v1`（`QED_MODEL_URL` 可覆盖，变量表见
  [project-configuration.md](../design/project-configuration.md)）。

### GET /api/v1/monitor/mineru

**状态=过渡**（替代：`GET /monitor/{slot}` 之 `vision`）。mineru 解析服务（5002，WSL 容器）
健康探测。

```json
{"reachable": true, "port": 5002, "reason": ""}
```

- 容器未启动/WSL 不可达 → `reachable=false` + 中文原因（提示运行容器编排脚本），
  不泄漏堆栈。

### LLM 网关（`/llm/*` 端点族）

按**槽位来源**路由（`manifest.source` > `QED_API_SELECT` 默认）：api 按 `QED_API_PROVIDER` 选厂商
（当前 qwen），local 走本地模型（文字槽位渠道 runtime / 图像 MinerU，经 `QED_RESOURCE_GUARD`
互斥）。密钥只在请求头，绝不下发、不入响应体；8900 网关调用成功/失败均落 `qed_llm_calls`
记录表。生产调用账由 8900 统一写；8901 local 可直写，8902 本地写器仅用于显式隔离测试。
列级设计正本见 [database-design.md](database-design.md)，调用语义见
[llm-gateway.md](../design/llm-gateway.md)。

> **解析与网关边界**：文档解析不经 `/llm/vision` 网关——Axiom-Flow 解析管线经引擎适配器直连本地模型服务
> （MinerU 5002 等）；8900 只负责模型生命周期（`/models/{name}`）、探针与资源互斥。
> `/llm/vision` 保留为控制台测试与通用视觉用途；`/models/{name}` 的 `name` 按引擎注册
> （`qwen`/`mineru` 为 `text`/`vision` 的过渡别名，PaddleOCR-VL 接入时新增 `paddleocr`）。

| 端点 | 语义 |
| --- | --- |
| `POST /llm/text` | 文字模型调用：`{prompt, system?, prompt_template?, max_tokens?, service?, task?, step?, meta?}` → 注册表解析（身份 × 槽位来源/渠道）路由 api/local → `{reply, success, call_id?}`；超时经 `QED_LLM_TIMEOUT`（默认 600s）透传上游，`max_tokens` 非 None 时透传写入请求体。**归因四键由调用方上送**：子仓库经此调用时带 `service`（`^[a-z0-9_]{1,40}$`，如 `axiom_flow`）／`task`／`step`（各 `^[a-z0-9_-]{1,60}$`）／`meta`（任意对象，装 `book_id`/`gen_batch` 这类取证身份），8900 原样落账且**非法形状 422 不打模型**——一次调用的账只由本服务落一行，调用方不自写；四键缺席即按本服务自有调用记账（`service=qed_engine`）。**`response_format` 不对外暴露**：JSON 模式只是网关内部 `call_text` 参数，经能力表与运行时适配注入（开关 `QED_LLM_LOCAL_ADAPT`），语义见 [LLM 网关](../design/llm-gateway.md)「本地模型适配层」节 |
| `POST /llm/vision` | 图像模型调用：`{image_base64 或 pdf_base64+pdf_filename, prompt?, prompt_template?, max_tokens?}` → 注册表解析路由 api/local → `{reply, success, call_id?}`；超时与 `max_tokens` 语义同 text |
| `POST /llm/embedding` | 向量模型调用（仅 api）：`{input: [str]}` → `{embeddings, success, call_id?}`（顺序与 input 一致）；空 input 422；调用记录 prompt 记 JSON 输入、response 记维度摘要（不存向量本体） |
| `POST /llm/test/text` | 文字模型测试（控制台测试按钮）：小 prompt 真实调用，成功/失败 + 原因 |
| `POST /llm/test/vision` | 图像模型测试：健康探测 + 最小识别调用，成功/失败 + 原因 |
| `POST /llm/test/embedding` | 向量模型测试（控制台测试按钮）：小 input 真实调用，成功/失败 + 原因 |
| `GET /llm/calls` | 调用记录检索：`service / mode / model / status / start / end / task / step / prompt_template / review_status / page / size`，分页返回 |
| `PATCH /llm/calls/{call_id}/review` | 审核标注：`{review_status, review_note?}` → `{ok, call_id}`；不存在 404 |
| `POST /database/test` | MySQL 即时连接探测（控制台测试按钮）；`/config/database` 保持启动快照语义不受影响 |

## ⑥ 学习域（8900 自有：课程学习 + 知识点体系 + 练习与复习）

本域是 8900 自有语义面，非透传。本域使用三张根私有表（`qe_learning` / `qe_question` /
`qe_attempt`）与一张共享主表 `qed_knowledge_point`。推进序列＝共享主表知识点行的**读时投影**
（派生键 `unit_id=kp:{kp_id}`、零写入、零物化，首次勾选才落 `qe_learning` 的 kp 行）；
到期队列＝`qe_attempt` 流水读时重放。表结构事实源＝[数据库设计](database-design.md) 第五章。
错误包络＝8900 自有中文纯文本。

**课程坐标**：学习课程不自有 ID——`{course_id}` 恒等于共享 `qed_course.course_id`
（＝`qe_learning.target_id`＝`qe_attempt.course_id`），名称/领域/track/介绍一律按课程目录直读、
学习表零快照。目录（8901）不可达时读侧降级：`name` 回落 `course_id`、
`description` 与教程套展示元数据留空，**不出 503**；写侧同步腿（`…/courses/sync`）
是批量动作，上游不可达才明确 503。

三域表均由**首个对应端点请求**懒建表挂载，启动路径不触碰 MySQL：学习记录
`LEARN_MOUNT_RETRY_SECONDS`、知识点主表 `KNOWLEDGE_MOUNT_RETRY_SECONDS`、练习三表
`PRACTICE_MOUNT_RETRY_SECONDS` 各 60s——建表失败只锁窗口，MySQL 瞬断恢复后无需重启进程即自愈。

**知识点主表行序列化形状（27 列全出）**：本域所有返回主表行的端点
（`GET|POST /learn/knowledge-points`、`GET /learn/courses/{course_id}/knowledge-points`、
`.../outline`、`PATCH /learn/knowledge-points/{kp_id}`）与条级注解响应的行形状＝
`{kp_id, domain_id, domain_label, course_id, course_label, node_kind, parent_kp_id, depth, book_ref,
name, aliases, norm_key, type, order_hint, summary, narrative_ref, angles, source_ref, anchors,
from_detail_id, meta, confirm_state, hidden, plane, created_by, updated_by, created_at, updated_at}`。
`plane`＝**承载面判别位**（VARCHAR(16) 闭集 `book`／`course`，默认 `course`；`book` 行 `book_ref`
必填、`course` 行 `book_ref` 恒 NULL）；`confirm_state`＝**人工确认位**（VARCHAR(16) 三值闭集
`unconfirmed`／`confirmed`／`rejected`）：只有人工直登记与 `PATCH` 可置位，提升腿按上游
`af_kp.confirmed` 镜像只升不降、机器路径不写 `rejected`；另有正交的 `hidden` 机器隐藏位（合并 delete 只置该位、不改 `confirm_state`，人工 `PATCH confirm_state` 自动清位）。本域「已确认」只指
`confirm_state='confirmed'`；learner-facing 文案与端点描述称「已整理」＝`!= 'rejected'`。
`book_ref` 在书目层（`plane='book'`）为行身份键，在课程层（`plane='course'`）恒为 `null`；
课程层的来源书由行内 `anchors[].ref_id` 与 `source_ref.ref_id` 承载。
`aliases`＝同物异名列表（`name` 恒为权威名，本列不表权威；课程级归并时后到教材的异写法
幂等追加）；`angles`＝多角度叙述索引 `[{angle,note?}]`，`angle` 取六词闭集
`summary/explanation/definition/theorem/proof/example`、数组序＝权威排序、读端只展示最权威一位；
`narrative_ref`＝长文正文的**数据根相对路径**（空串＝无正文；正文不落库，只由本域读文件腿
`…/narrative` 取）；`meta`＝扩展槽（只读不筛）；`created_by`/`updated_by`＝写入方服务标识
（根侧恒 `qed_engine`）。

练习与复习使用 `qe_question` / `qe_attempt` 两表，由首个练习端点请求懒建表挂载。
题源两条，互不替代：**抽取式**（人工框页区间从前端抽取后经 `POST /learn/questions` 批量入库）
与**已梳同步式**（梳理屏把教材课后题与配套习题集的题解落成数据根题包后，由
`POST /learn/courses/{course_id}/exercises/sync` 投影进库）。LLM 两段式出题与
`POST /learn/questions/generate` 不属于本域。判分＝确定性规则三型（choice/short/open），
`method=llm` 分支默认关闭；无答案题只作 flashcard 自评。到期时刻由作答流水重放派生；
**未作答的题在其入库时刻即到期**。行为契约以本节为准。

| 端点 | 语义 |
| --- | --- |
| `GET /learn/courses` | 课程列表（course 行 × 知识点投影行的派生态）：每行＝`{learn_course_id,owner,status,resources,kp_path,learner_note,created_at,updated_at}` ＋目录直读的 `name/domain_id/track/description` ＋ `unit_count`（＝投影序列长度）＋ `derived`；`derived`＝`{status,total,done,skipped,percent,current_unit_id,mastered,next_unit_id,provenance,completed,books}`，`status` 闭集 `draft/learning/completed`；`books`＝按投影行 `source_ref.ref_id` 归集的**教材级进度与书架元数据** `[{ref_id,label,total,done,percent,roles,textbook,stage,intro,position,position_label,page_count}]`，无计数单位的教材 `total=0`／`percent=0`；`stage`＝**书级四态**（闭集 `none/curating/machine/done`，按书目层统计派生：行数 0→`none`；目录页集合缺席／空总结／未定位行任一非空→`curating`；否则确认未满→`machine`、确认满→`done`），书架只放行 `machine`／`done`；`intro`／`position`／`position_label`／`page_count` 由书目与教程元数据带回；`roles`＝`qt_books.roles` 原样数组（取不到＝`[]`），`textbook`＝服务端派生布尔（`roles` 非空且不含 `textbook` → `false`；空数组／不在书目腿／8901 不可达 → `true`），课程学习面只列 `textbook` 非 `false` 者。 |
| `POST /learn/courses` | **把一门共享课程加入学习面**（插一枚 course 行，不发放独立 ID、不建课程行）：`{course_id, resources:[{kind,ref_id,label,dismissed?}]≥1, kp_path?, learner_note?}`；kind 闭集 `book/af_version/knowledge`；已在学面 409、`resources` 空 409、字段非法 422；`course_id` 只作引用、不校验目录存在（目录不可达也能加入） |
| `POST /learn/courses/sync` | **解析好即同步**：读 `af_books`（`active_job_id` 非空且 `course_id` 非空）按课程分组，回查课程目录（8901）确认归属；命中既有学习行按共享 `qed_course.course_id` 直配，一课程一行，只并集补入新书（不覆盖 `dismissed`、不复制名称），未命中则加入学习面；坐标在目录查不到者跳过，不猜归属 → `{synced,created,updated,courses,books}`；`books`＝教材卡展示元数据 `[{ref_id,label,course_id,knowledge_id,intro,position,position_label,page_count,roles,textbook}]`；`intro` 优先取 `qt_books.meta.intro`，键位缺失时回落 `af_books.knowledge_id` 联接的 `qt_knowledge.intro`；`position`／`position_label` 由 `qt_knowledge.position` 给出（五档→入门/进阶/深入/综合/选修）；教程套或书库腿不可达时对应字段留空或回落套级，不阻断同步；课程目录回查与 8902 书目同为写侧依赖，任一不可达即 **503**。 |
| `GET /learn/courses/{course_id}` | 详情聚合（course 行 + 目录直读列 + derived + unit_count）；404 |
| `PATCH /learn/courses/{course_id}` | 课程行白名单 `{status:active/paused/done, resources, kp_path, learner_note}`（extra 422）；`resources` 整列提交，元素 `{kind,ref_id,label,dismissed?}`——`dismissed`＝书架面教材级忽略位，JSON 列内键、零 DDL；`kp_path`＝学习者给定的推进顺序（投影序列按其排序，未列入者按默认序垫尾）；名称/领域/track **不在本面**（学习表零快照，改这些归共享 `qed_course` 写面）；`learner_note`＝学习者备注（人工位，机器不写）；404。 |
| `DELETE /learn/courses/{course_id}` | **退课只删 course 行**；kp 行是学习者对知识点的独立记录、跨课程共享，不随课程删除；404 |
| `GET /learn/courses/{course_id}/progress` | 派生进度（读时重算非累加）：`{total,done,skipped,percent,current_unit_id,completed,mastered,next_unit_id,provenance}`；计数源＝`qe_learning` kp 行终态位，计数单位＝知识点投影行；`mastered`＝过门知识点数（任一 provenance）、`provenance`＝`{system,learner}` 分布、`next_unit_id`＝`next_step` 指向的行；`current_unit_id`＝**第一个未掌握知识点行**，`skipped`＝学习者显式让位；`POST` 响应的 `derived` 与本行同形状、`GET /learn/courses` 的 `derived` 同源。 |
| `POST /learn/courses/{course_id}/progress` | 勾选落笔＝写 kp 行终态位（首笔即起行、零物化）`{kp_id,status:done\|skipped\|pending,note?≤2000}`（extra 422）；`pending`＝撤销——该行**无质性判定痕迹时整行删除**并回 `{removed:true}`，有判定则留行；`note`＝学习者备注（人工位，R6：机器不写；整行撤销时备注随行作废）；`kp_id` 不在投影序列 404 → `{<kp 行>, derived:<同 GET progress>}` |
| `GET /learn/courses/{course_id}/mastery` | 逐知识点门态：只出投影的知识点行 → `{items:[{unit_id,kp_id,kp_type,gate,mastery,threshold,attempt_count,provenance,status,qualitative_passed,due_reviews}],next_step:{unit_id,kp_id,action,reason},summary:{total,mastered,learning,new}}`；门型按 `qed_knowledge_point.type` 分流（`memory`/`procedure`＝量化门 0.9、`concept`/`design`＝质性门显示 1.0、空或未知型回落 0.9）；分数＝近因加权正确率（最近 5 次、权重 `0.5/0.7/0.85/0.95/1.0`，置信上限 1 次 0.5／2 次 0.8）读时派生、**不落列**；`due_reviews`＝该知识点到期复习数（按题行 `kp_id` 归集的重放派生，未归档题不进门）；练习腿不可达＝按零作答派生、不 503；404（课程不存在）、503（学习记录存储未接入）。 |
| `POST /learn/courses/{course_id}/mastery/assess` | 质性门记录（学习者自评位）：`{kp_id,passed:bool,note?≤1000,by:learner=learner}`（extra 422）→ 只写 kp 行判定四列、**终态位不动**，首次落笔以 `status=pending` 起行，已勾位不被抹；回显 `{item:<门态行>, kp_row:<kp 行>, next_step:{...}}`；量化型（`memory`/`procedure`/空型）拒绝 **409**；404（课程或投影行不存在）、422、503。 |
| `GET /learn/star-map` | 星图一次取全：`?domain=` 过滤（未知领域 404）→ `{domains:[{domain_id,name,level,tracks:[{track,kind:main/branch/other,summary,courses:[{course_id,name,track,stage,sort_order,description,kp_confirmed,kp_total}]}]}], edges:[{from,to,domain_id,cross_track}]}`；簇内按 `sort_order`→`course_id` 稳定排序、簇间按成员数降序；`description`＝`qed_course.description` 透传，无介绍时空串；`kp_confirmed`＝该课程 `confirm_state='confirmed'` 的 point 行数；`kp_total`＝该课程**课程层**（`plane='course'`）非 `rejected` 的 point 行数，书目层不参与探索面计数；目录不可达 503、主表不可达按零计数降级。 |
| `GET /learn/knowledge-points` | 已整理知识点跨课程检索（读判据＝`confirm_state != 'rejected' AND hidden=0`，机器隐藏行同样不返回）：`?domain=&course=&type=&q=&limit=50&offset=0`（type 闭集非法 422，limit 1..500）→ `{points,total}`；**只出 `node_kind=point` 行**；只读**课程层**（`plane='course'`），书目层目录与各书点行不进检索；`q` 按 `name`/`summary` 模糊匹配。 |
| `POST /learn/knowledge-points` | **point 行人工直登记**，落 `confirm_state='confirmed'`：`{course_id,name,domain_id?,domain_label?,course_label?,parent_kp_id?,type?,summary?,aliases?,narrative_ref?≤500,anchors?,order_hint?,from_detail_id?}`；坐标标签缺省从课程目录补齐（目录不可达按入参快照落库）；父级非 outline 行或跨课程 409、父级不存在 404、同课程重复 `norm_key` 409（**合并走 `aliases`**）；**写入面跟父级**＝父为书目层行时落同书同平面（`plane='book'`＋`book_ref`＝父书），`parent_kp_id` 缺省时落课程层；空 `course_id`/`name`、`type` 非法 422 → 主表行；存储未接入 503。`from_detail_id`＝梳理侧节点稳定身份＝提升幂等锚、一经发放不可变。 |
| `GET /learn/courses/{course_id}/knowledge-points` | 课程知识点总览 → `{course:{course_id,name,track,domain_id,description}, points:[主表行], total, truncated, sequence:{enrolled,units,chapters,kp_path}}`；`sequence`＝该课程在工作台里的推进序列（知识点投影行 × kp 行），`units[]` 含派生键 `unit_id=kp:{kp_id}`、`parent_id`、取材 `source_ref`（含 `start_block`/`end_block` 与 `job_id`，缺位＝整页）/`window_source` 与 `learner`；`chapters`＝章行 `{kp_id,name,point_count,source_ref,summary,key_points,book_refs}`；未加入学习面时 `enrolled=false` 且序列为空、主数据照常出；默认只出 point 行，`?include_outline=true` 时带目录节点行。`points` 与 `sequence` 按平面分流：`points` 默认读**课程层**（`plane='course'`）；`sequence` 只读**书目层**（`plane='book'`），`?book=` 指定一本，缺省读该课全部书目层；书目层为空时 `sequence.units=[]`、不回落课程层（未整理的书由书架灰卡不可进承载）；`?book=` 给定时 `points` 与 `total` 也一并读该书的书目层。`total`＝所读平面主表全量行数，`truncated`＝取回数触到服务端整课读量封顶 `KP_COURSE_READ_LIMIT`（3000）；课程不存在 404、主表未接入 503。 |
| `POST /learn/courses/{course_id}/knowledge-points/sync` | **教材目录同步**：把梳理成品搬进主表的唯一写腿，无请求体；**只写书目层** `plane='book'`，每本教材一份目录、以 `book_ref` 为身份键，课程层由合并梳理单独落。按 `resources` 声明序逐本教材，经 `GET /api/v1/books/{book_id}/kp` 取全量节点，过滤在册、非前置后置、非习题行与遗留 point 行；章层按 `(course_id, book_ref)` upsert，按 `from_detail_id` 命中即复用并刷新页窗与锚，未命中才新建；知识点层在本书内按 `from_detail_id`（无锚时按同书 `norm_key`）命中复用，同书异写法进 `aliases`，`summary` 只补空不覆写，未命中才新建并挂到本书目层本章。确认位按上游 `af_kp.confirmed` 镜像带入，**只升不降**，永不写 `rejected`。8902 连接失败 **503**（整次不执行、零写入），单本上游非 200 只在该本报告；角色非空且不含 `textbook` 时整本跳过并报 `skipped_role:true`。页窗取数优先 `page_start`/`page_end`，再取锚页 min/max，无窗取 `(0,0)`；点行 `source_ref` 带 `start_block`/`end_block`/`job_id`，章行 `narrative_ref` 为数据根相对路径；锚的 `ref_id` 统一为书 id。同一本重跑时 `aliases` 与 `anchors` 长度不增。每本返回 `source`、`last_promoted_at`、`page_window_mismatch` 对账读数；404（课程未加入学习面）、503（主表未接入）。 |
| `GET /learn/knowledge-points/{kp_id}/narrative` | **本域读文件腿**：按主表 `narrative_ref` 从数据根取长文 → `{kp_id,narrative_ref,available,content,reason,bytes?,truncated?}`。双闸：拒绝绝对路径、拒绝越出数据根、**只允许 `parsed/` 前缀**；越闸 422。指针为空或文件缺失＝**可见降级**（200 + `available:false` + 中文 `reason`）；成功读取上限 512 KiB，超出截断并置 `truncated:true`；404（知识点不存在）、503（主表未接入）。 |
| `GET /learn/courses/{course_id}/books/{book_id}/pages/{page_no}` | **学习面本地正文读腿**：8900 直读数据根 `parsed/<course_id>/<book_id>/versions/<job_id>/pages/pNNNN.blocks.json`（`job_id` 优先取该书投影行 `source_ref.job_id`／AF 激活 job 指针，缺位扫 `versions/` 取最新完整版），**不经 8902**；形状与 ④ 页读腿一致 `{page_no, blocks:{page, image_size, source, blocks[]}}`，`image_url` 指向本域页图腿；该页无产物 404；路径越界/非法页号 422。 |
| `GET /learn/courses/{course_id}/books/{book_id}/pages/{page_no}/image` | 学习面本地页图（同一作业指针直读数据根 `pages/pNNNN.*`，`FileResponse` 流式；不经 8902；该页无图 404） |
| `POST /learn/annotations/generate` | **按需生成注解**：`{course_id,target_kind:point/chapter,kp_id,part:summary/key_points/annotation}`，用途与目标层配对闭集（章＝`summary`／`key_points`，条＝`summary`／`annotation`），不匹配 422。服务端按投影行取材页窗取块文本，拼课程、教材与既有介绍背景后调用文字网关；前端不拼 prompt、不直调 `/llm/*`。落库三式：章覆写 `summary` 或 `meta.chapter_key_points`；条×`summary` 覆写主表 `summary`；条×`annotation` 覆写 `angles` 中同 `angle` 项。长文正文仍只由 `narrative_ref` 指，本端点不写正文。章级同一目标 60s 内重复直接回上次成品，条级不去重。该端点的生成入口由知识点梳理屏承担。 |
| `GET /learn/courses/{course_id}/outline` | 章节树一次取全：`?book=` 给定时读**该书目层**（`plane='book'`＋`book_ref`），缺省读**课程层**（`plane='course'`）→ `{course_id,book_ref,outline:[{kp_id,name,depth,parent_kp_id,source_ref,point_count,node_kind,type,summary,...}]}`（前序平铺，左栏按 `depth` 缩进；`point_count`＝该章节下未驳回的 point 行数；`summary`＝该节点一句话介绍）；课程不存在 404、主表未接入 503。 |
| `PUT /learn/courses/{course_id}/outline` | 目录确认后**整树幂等替换**：作用域＝`(course_id, book_ref)`，只替换该书的书目层（`plane='book'`），`book_ref` 必填 `min_length=1`，课程层不受影响。请求 `{tree:[{name,page_start,page_end,summary?,children?}]}`（页范围＝PDF 页序；`summary` ≤1000 字符，整树重写时未提交该键的节点保持库内原值、显式空串才清空）；同父级下同名节点复用 `kp_id`，未复用旧节点删除，其下 point 行不删而归未归档池；新建行默认 `unconfirmed`，坐标列按课程目录补全 → `{reused,created,dropped,orphaned_points,outline}`；404；422（`book_ref` 空、树空、name 空、页范围非法、层级 >2、同父级重名、`summary` 超长）。 |
| `GET /learn/courses/{course_id}/merge` | **合并屏开场（只读、零写入）** → `{course_id, standard_book_id, books:[{book_ref,label,textbook}], chapters, points, aliased, multi_source, ready}`；`standard_book_id` 取值序＝课程内目录行 `meta.merge.standard_book_id` → `resources` 声明序第一本教材 → 第一本书；`chapters`＝depth=1 行数、`points`＝point 行数（皆 `confirm_state != 'rejected' AND hidden=0`）、`aliased`＝`aliases` 非空行数、`multi_source`＝`meta.merge.sources` ≥2 的行数、`ready`＝已有章骨架；404（课程未加入学习面）、503（主表未接入）。 |
| `PUT /learn/courses/{course_id}/merge/standard` | **改选标准本**：`{book_ref}` → 写课程内全部目录行的 `meta.merge.standard_book_id`（同值跳过）→ `{standard_book_id, rows_updated, persisted}`；404（课程未加入／书不在课程 `resources`）、422（该书不是教材）、503。 |
| `GET /learn/courses/{course_id}/merge/proposal` | **只读提案腿**：`?standard=` 可覆盖标准本 → 组装标准本骨架、其余教材工作区纯净层与共享表现行 → 调用文字网关 → 确定性校验（闭集／身份／已确认目标／跨类删除等拒收项进 `rejected`，每条带 `index` 与中文 `reason`）→ `{course_id, standard_book_id, model_ref, llm_called, ops, rejected, sources}`；**空候选不调模型**、**不写表、不落快照**；模型失败或输出不可解析 502；404／422 同 `merge/apply`。提示词先给良好梳理的正向定义，再以机械契约收紧；解析容忍代码围栏、前后噪声与可确定性补齐的尾部缺括号，结构错配仍判无效。 |
| `POST /learn/courses/{course_id}/merge/apply` | **一键合并**：`{standard_book_id?, requirement?}`（`requirement` ≤800 字符，超长 422；去空白后为空视同未填）→ 证据 → 提案 → 校验 → **写前快照** → 持久化标准本 → 逐条落笔（`add`/`modify`/`delete`；新增章先建，其下的点按 `parent_name` 挂父；`delete` 只并入或置机器隐藏位 `hidden=1`（不改 `confirm_state`，**不物删**）；机器新增行 `confirm_state=unconfirmed`）；`requirement` 写入提示词的固定小节（标题为「本轮人工要求」），但不得越过机械契约 → `{course_id, standard_book_id, standard_rows_updated, snapshot:{rows,path}, proposal:{model_ref,llm_called,ops,rejected,sources}, result:{chapters:{added,modified,merged,rejected,noop}, points:{…}, books, applied:[{op,scope,ok,target_kp_id?,name?,chapter?,reason?}]}}`；逐条提交＋逐条隔离，一条失败只在 `applied` 记 `ok:false`，不抹前序成功；重跑幂等；404、422、502、503。 |
| `PATCH /learn/knowledge-points/{kp_id}` | 人工面移动、改名、介绍与**确认位置位**：白名单 `{parent_kp_id,name,order_hint,summary,confirm_state}`（extra 422；`parent_kp_id=null`＝移入未归档池；`summary` ≤1000 字符；`confirm_state` 取三值闭集，人工可 `unconfirmed→confirmed`、任一→`rejected`、`rejected→` 另两态）；**任何 `confirm_state` 置位同时清 `hidden=0`**（人工背书/驳回/翻案恢复可见）→ 主表行；`node_kind`/`type` 分类列与 `narrative_ref`/`angles` 的产面**不在本面**；404；422（自挂、父非 outline 行、目录成环）。 |
| `GET /learn/question-books` | 题源书目（透传 8901 书库＋8900 应用层过滤）：`?course=&role=` → `{course_id,books:[{book_id,title,roles,course_id,parse_status,page_count,parsed_pages}]}`（`roles` 含 `textbook/exercises/solutions` 其一即认；课程归属先取书库行 `course_id`，空则回退解析表 `af_books` 同列，过滤在 8900 侧做；`parsed_pages` 取 `pages_done`，`parse_status` 由解析侧维护，解析侧离线按空值降级）；422（role 非闭集）、404（课程无坐标行）、503（目录不可达）。 |
| `POST /learn/courses/{course_id}/exercises/sync` | **已梳习题同步腿**：数据根题包 → 根题库，无请求体；`?book=` 只许课程 `resources` 内 `kind=book` 者，缺省按声明序逐本跑。逐本经工作区取节点，只认在册的 `node_type=exercise` 行，且**只投影人工确认过的行**；按 `narrative_ref` 读 `## 题目`／`## 解答`／`## 来源` 三段题包，只收三段齐备：缺包、缺题面或缺解答分别记 `skipped_no_pack`／`skipped_no_problem`／`skipped_no_solution`。入库项恒 `kind=flashcard`，题解走 `answer_back` 自评，不进判分路径；`stem`＝章名 + 题号 + 题面；`source_kind` 按宿主书 `roles` 判定，`answer_source` 按是否来自配套书判定，`source_ref` 保留节点、章节、页窗与来源键；按 `source_ref.node_id` 幂等 upsert。8902 连接失败＝整次 **503**（零写入），单本上游非 200 只在该本记 `ok:false`，其余本照跑；机器不写 `retired`；404、503。 |
| `GET /learn/courses/{course_id}/exercises/sync/status` | **习题同步状态（四数，零 DDL 现算）**：`?book=`（必填、只许课程 `resources` 内 `kind=book` 者，越界 404）→ `{course_id,book_ref,exercise_rows,confirmed_with_pack,synced,gap,pending_node_ids}`。`exercise_rows`＝在册 `node_type=exercise` 行（rejected 不计）；`confirmed_with_pack`＝其中人工确认非零且有 `narrative_ref` 者（缺键按未确认，与供给门同律）；`synced`＝题库 `course+book` 下 `source_ref.node_id` 非空的行（老手抽题无该键不计）；`gap`＝仍需投影的题数；`pending_node_ids`＝这些题的上游 `node_id` 清单（对应补同步端点的处理集合）。读数口径与写腿供给门一致，供习题集梳理屏第三行「同步状态」弹窗展示；8902 不可达 503（不静默回零）。 |
| `POST /learn/courses/{course_id}/exercises/sync/pending` | **只补未同步成功的题**：`?book=`（必填、同岗 404）→ 先算 `gap`，集合为空直接回零计数、**不发写**；否则只对该集合跑一次与整本同步腿同口径的投影（`only_node_ids` 过滤，已入库行连计数都不进），回 `{course_id,book_ref,pending,…同整本同步腿的计数键}`。幂等：重跑只碰仍未入库的那批；缺包／缺解仍按 `skipped_no_pack`／`skipped_no_solution` 如实计数。8902 不可达 503。 |
| `POST /learn/questions` | 人工确认后**批量入库** `{course_id,gen_batch?,model_ref?,questions:[{stem,kind,question_type,options,expected_answer,keywords,explanation,answer_back,difficulty,kp_type,kp_id?,source_kind,book_ref,source_ref,answer_source,meta?}]≥1}` → `{created,skipped_duplicates,gen_batch,model_ref,questions}`；`(course_id,stem_hash)` 命中即跳＝幂等，整批同事务；422（stem 空、闭集越界、quiz 缺 expected_answer、choice 选项非 A/B/C/D 四项、open 缺 keywords、`answer_source=none` 配 quiz）；503。批次级 `learn_course_id` 与项级 `unit_id`／`course_label` 为兼容键，多余键忽略不 422。 |
| `GET /learn/questions` | 题库浏览 `?course=&kp=&kind=&question_type=&source_kind=&book=&retired=active\|all\|only&limit=50&offset=0` → `{questions,total}`；**题面投影剔除 `expected_answer`/`keywords`/`explanation`**；422（闭集非法、limit 越界）；503 |
| `GET /learn/practice/plan` | **领域选题计划（只读、零写）**：`?domain=`（缺失 422、领域内无课程 404）＋`?max_items=`（默认 50，1..500）→ `{domain_id,items,total,gate}`。`items[]` 投影 `{question_id,index,course_id,course_label,domain_id,kp_id,kp_title,source_book,page_start,has_solution,stem,kind,question_type,options}`，判分依据与产出事实不出面；`index` 从 1 起、全局连续；`has_solution`＝`answer_back` 或 `explanation` 任一非空。排序＝课程目录 `sort_order` → 知识点在该课目录里的序 → `created_at` → `question_id`。`gate`＝`{courses_total,courses_unlocked,questions_total,questions_gated}`，仅作服务端自证与排障读数。基础课恒解锁且不按知识点筛；其余课程需该课至少 1 条 kp 行 `status='done'`，其下题行再按已勾 point 或其所属章放行。目录不可达＝**503**；单课目录树读失败＝该课只出课程级题并记日志。只读 `retired='active'` 题行，**零写**。 |
| `GET /learn/questions/{question_id}/solution` | **单题按需解答（§B4 练习域唯一白名单式放行点）**：学习者显式点开「查看解答」才下发判分依据 → `{question_id,answer_back,explanation,expected_answer,keywords,source}`（`source`＝题行 `answer_source` 闭集原值；`keywords` 恒为列表，缺位＝`[]`）。白名单方向与 `public_question()` 的黑名单**相反**：新增列默认不出面，必须在此逐字段认领。题行不存在 404（透传学习域 404 文案，不回显内部异常）；有行但题解正文为空（`has_solution=false`）＝**404「该题暂无解答：{question_id}」**，与计划投影的 `has_solution` 同判据，界面据此禁用而非弹空层。不留痕、不进判分事务：不写 `qe_attempt`，也不动 `resolved`/`bookmarked` 纯人工位。 |
| `PATCH /learn/questions/{question_id}` | 人工面白名单 `{kind,question_type,stem,options,expected_answer,keywords,explanation,answer_back,difficulty,kp_id,answer_source,retired}`（extra 422）→ 题行投影；无答案题升级路径＝补 `expected_answer` + `answer_source=manual` + `kind=quiz`；合并后的题行必须重新通过入库不变量；`gen_batch/model_ref/stem_hash/course_id/created_at` 不在白名单；404。 |
| `POST /learn/attempts` | 提交作答 `{question_id,user_answer,origin=new/review/manual,review_date?,self_result?}` → **同事务**判分＋作答行 → `{attempt_id,question_id,is_correct,method,judge_note,score_trend,resolved,answered_at,expected_answer,explanation,review:{target_kind,target_id,kp_type,interval_index,due_at,next_due_at}}`；`review` 段与 `score_trend` 由 `qe_attempt` 流水**读时重放**派生；机器不写 `resolved`/`bookmarked`；422（user_answer 空、origin 非闭集、flashcard 缺 `self_result`）；404（题不存在或已 retired）；409（quiz 传 `self_result`、同 `(question_id,review_date,origin)` 重复作答）。 |
| `GET /learn/review/due` | 到期队列（由 `qe_attempt` 流水重放派生，不落调度列）：`?course=&max_tasks=5`（1..100）→ `{course_id,tasks:[{target_kind,target_id,course_id,kp_type,interval_index,due_at,priority,reason:wrong/type,overdue_days,question}],total_due}`；排序 `(priority,due_at,target_id)`，错题 `priority=1` 恒先于类型档 2~5；间隔序列按 `kp_type` 档（memory `0,1,3,7,14,30,60`／concept·procedure `3,7,14`／design `14,28`），两次答对跳两档、答错退一档并置 `reason=wrong`；**未作答的题在其入库时刻即到期**；`total_due`＝截断前全量到期数；422（max_tasks 越界）；503。 |
| `GET /learn/mistakes` | 错题本（派生查询，**不建表**）：`?course=&kp=&book=&resolved=false/true/all&bookmarked=&trend=&limit=50&offset=0` → `{items:[{question(投影),last_attempt,attempt_count,wrong_count,is_correct,resolved,bookmarked,score_trend,due_today}],total,stats:{total,wrong,unresolved,bookmarked,due_today}}`；候选＝有判错作答历史的题，一题一行取最近作答；`resolved`＝**纯人工位**，`resolved`/`trend` 作用在最近一次作答行，`bookmarked` 为题下任一收藏行；`score_trend` 为流水重放的派生值；422（trend/resolved/bookmarked 非闭集）；503。 |
| `PATCH /learn/attempts/{attempt_id}` | 错题本人工位白名单 `{bookmarked,resolved}`（extra 422）→ 作答行；`is_correct/method/user_answer` 不在白名单（判分结果不可手改）；404；422（空体） |

- 投影序列的取材页窗三级回落：知识点自带 `source_ref` → 来源锚点页 → 所属章页窗，命中层级在
  `window_source ∈ point|anchor|chapter|''` 标注（整章呈现由该字段与前端区分）。
- 投影序列每行的**归本位**＝该行所属的书：书目层（`plane='book'`）行由 `book_ref` 列直接给定；
  投影仍按 **`anchors[].ref_id` ∪ `source_ref.ref_id`** 派生 `book_ref`／`book_refs` 供工作台按书切序列
  （读时派生、零写入；单读源下只从书目层派生）。
  **两平面推论**：书目层内同一个物在两本书里是**两行**（各书目录独立、互不改写），按书取只列该书那行；
  课程层（`plane='course'`）的课程脉络行才可能被多本覆盖，那层只供知识探索读，不进学习面。
- 正文读腿按书目层 `book_ref` 直读；书目层为空即空序列、不回落课程层（单读源）。
- **`owner` 不出契约面**：`qe_learning`／`qe_attempt` 的 `owner` 列只承载唯一键前缀与多用户扩展位，
  本域任何端点都不收、不回显；启用多用户时由服务端注入，契约零改动。

## 状态码

| 状态码 | 含义 |
| --- | --- |
| 200 | 成功（透传层把上游 201/204 规整为 200，除非端点声明创建/发起语义） |
| 202 | 任务已接受（后台执行，轮询收敛，见通用约定） |
| 400 | 请求格式错误 |
| 404 | 资源不存在（未知服务日志、探索会话不存在/过期、上游 404 透传、`UPSTREAM_NOT_IMPLEMENTED`） |
| 409 | 冲突（状态机非法迁移、服务窗口冲突、名称/唯一键冲突，码见字典） |
| 422 | 参数校验失败（缺必填字段、格式错误、枚举值非法） |
| 500 | 服务端错误 |
| 503 | 子项目服务不可达（8901/8902 连接失败/5xx → 纯文本 detail） |

## 业务错误码字典

`code` 由产生方给出，8900 同码透传（除标注 8900 产生外）；`message` 为可直接展示的中文文案。
8900 自有门面（domain_explore / explore-sessions / 配置域）错误为**纯文本 detail**，
不产出结构化码。

| code | 状态码 | 产生方 | 触发条件 | 客户端应对 |
| --- | --- | --- | --- | --- |
| `BOOK_ALREADY_EXISTS` | 409 | 8901 | `POST /books` book_id 已存在 | 改走详情/编辑，不重复建 |
| `BOOK_NOT_FOUND` | 404 | 8901 | 书籍行不存在（register/import 等） | 刷新书库列表 |
| `INVALID_PARAMS` | 422 | 8901 | book_id 格式错、缺 title、值域错误 | 表单标红 message |
| `INVALID_TRANSITION` | 409 | 8901/8902 | 状态机非法迁移（start/cancel/verify、commit-import 前置态不符） | 重新拉当前态后禁用按钮 |
| `DOMAIN_NAME_CONFLICT` | 409 | 8901 | `POST /domains` name 或 domain_id 已存在 | 改名或进既有领域 |
| `DOMAIN_NOT_FOUND` | 404 | 8901 | 领域不存在 | 刷新领域树 |
| `DOMAIN_NOT_EMPTY` | 409 | 8901 | 删除有课程的领域 | 先清课程 |
| `COURSE_ALREADY_EXISTS` | 409 | 8901 | 新增课程冲突 | 进既有课程 |
| `COURSE_NOT_FOUND` | 404 | 8901 | 课程不存在 | 刷新课程树 |
| `COURSE_HAS_KNOWLEDGE` | 409 | 8901 | 删除含教程的课程 | 先清教程 |
| `SET_NO_CONFLICT` | 409 | 8901 | 采纳教程 set_no 冲突 | 调整 set_no 重提 |
| `UPSTREAM_NOT_IMPLEMENTED` | 404 | 8900 | 手工维护端点尚未由上游实现 | 提示升级或改用已登记端点 |

## 退役与过渡

处置策略按 [跨项目契约](../design/cross-project-contracts.md)：退役＝直接删除（请求返回 404/405，
不保留 410 壳）；过渡面随存量消费面退役删除。

### 过渡面（在册，状态=过渡）

| 端点/入参 | 替代 | 处置 |
| --- | --- | --- |
| `GET/PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | `PUT …/edit` + `GET …/edits`（8902 原生形状） | 8900 门面兼容旧前端契约；存量消费面迁完后删除 |
| `GET /monitor/qwen`、`GET /monitor/mineru` | `GET /monitor/{slot}`（text/vision） | 别名兼容期，前端切槽位探针后删除 |
| 槽位旧名 `qwen`/`mineru`（`/models/{name}/*`、`/monitor/{slot}`、select） | `text`/`vision` | 别名解析保留，消费方迁移后删除 |

### 无独立前端消费的保留面

这些端点属于服务端诊断、兼容或外部集成能力，不纳入 8903 主流程。其生命周期在端点总表
粗粒度状态之外按下表声明。

| 端点 | 生命周期 | 定位与处置 |
| --- | --- | --- |
| `GET /api/v1/learn/courses/{course_id}/merge/proposal` | 兼容保留 | 只读合并预览与诊断面；一键合并仍由 apply 端点在服务内完成 |
| `GET /api/v1/logs/{service}` | 兼容保留 | 服务间与运维日志诊断面 |
| `POST /api/v1/llm/embedding` | 兼容保留 | 透明模型 API 的通用向量能力 |
| `POST /api/v1/llm/vision` | 兼容保留 | 透明模型 API 的通用视觉能力 |
| `POST /api/v1/learn/courses/sync` | 待裁移除 | 服务端课程同步入口；是否接回 8903 或移除需显式裁决 |
| `POST /api/v1/learn/courses/{course_id}/knowledge-points/sync` | 待裁移除 | 服务端教材目录同步入口；是否接回 8903 或移除需显式裁决 |

## 强制规则

- 配置域端点（health / models / keys / database）任何时刻都必须可用（离线自启动）：缺 `.env`
  或 key/密码为空时按未配置降级，不报错。
- 数据域/服务域在 8901/8902 离线时返回 503/409 等明确语义，**不影响配置域端点**。
- 密钥值（API key、数据库密码）不得出现在任何响应体、日志或异常信息中（含启动自检日志）。
- 子项目不依赖本中心获取 key；中心接口变更不影响子项目启动与降级运行。
- CORS 白名单允许 8900（配置中心自身）、8901（QED-Tracker）、8902（Axiom-Flow）、
  8903（前端）及 8000（Axiom-Flow 兼容端口）的 127.0.0.1/localhost 来源；白名单外来源拒绝预检（400）。

## 验证

- 端点总表必须与 FastAPI `app.routes` 双向一致；新增、删除或改变端点时同步更新本表。
- 配置域端点必须可独立启动并降级；数据域与服务域离线时不得拖垮配置域。
- 数据库响应必须返回启动快照，且不包含密钥值；启动自检不得输出模型密钥或数据库密码。
- LLM 调用必须经过统一网关并写入 `qed_llm_calls`；供应商账户状态不影响中心降级运行。
- 验证覆盖端点清单、请求与响应形状、错误码、独立性与 CORS；不以一次性运行读数替代契约。
