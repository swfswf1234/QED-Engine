# 8900 API 接口文档

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-25
确认状态：已确认
关联代码：`backend/qed_engine/api/main.py`、`backend/qed_engine/api/schemas.py`、`backend/qed_engine/api/control.py`、`backend/qed_engine/api/retrieval.py`、`backend/qed_engine/services/retrieval.py`、`backend/qed_engine/api/tracker.py`、`backend/qed_engine/api/axiom.py`、`backend/qed_engine/clients/axiom_client.py`、`backend/qed_engine/services/log_viewer.py`、`backend/qed_engine/services/monitor.py`（探索会话与 LLM 网关模块的契约事实源见设计文档，归属见 [code-map.md](code-map.md)）
关联测试：`tests/test_api.py`、`tests/test_tracker_client.py`、`tests/test_web.py`、`tests/test_log_viewer.py`、`tests/test_retrieval.py`、`tests/test_monitor.py`、`tests/test_self_restart.py`、`tests/test_explore_sessions.py`、`tests/test_llm_gateway.py`、`tests/test_llm_endpoints.py`、`tests/contract/test_api_endpoint_inventory.py`
关联 ADR：`../history/adr/v0.1/0002-frontend-and-port-centralization.md`、`../history/adr/v0.1/0007-qed-engine-backend-gateway.md`、`../history/adr/v0.1/0008-frontend-react-refactor.md`、`../history/adr/v0.1/0010-documentation-versioning.md`、`../adr/0014-parsing-ownership-and-model-boundary.md`、`../adr/0026-v1-root-table-family-freeze.md`

> 本文件是 **QED-Engine 的固定 API 接口文档**（ADR 0010），按**接口类型**组织（REQ-046），
> 只描述**当前契约**：演进与退役规则见 [cross-project-contracts §10](../design/cross-project-contracts.md)，
> 历史过程叙事见 `docs/history/` 各计划壳与 Git 历史。
> **QED-Engine 前端无 API 接口**（静态页面 + 只连 8900，见 [frontend-architecture.md](frontend-architecture.md)），
> 本文件为 8900 全部对外端点的契约总表；8901 / 8902 的 API 文档以各自仓库
> `docs/architecture/` 为准（8900 只做透传适配）。版本末期确认更新后，前版本契约进 `history/`。

## 目的与边界

8900 是 QED-Engine 后端（三域组织见 [backend-architecture.md](backend-architecture.md)）的
**对外 API 契约总表**：读取根 `.env`，向 QED-Engine 前端与子项目提供健康检查、模型路由、
数据域语义 API、服务托管与监控诊断。**密钥绝不下发**——子项目不经过中心获取 key，而是直读
根 `.env`，中心只回答"用哪个模型、是否已配置"。

8900 是 `.env` 的唯一只读语义代理。接口按类型分为**六类**（共 128 端点，清单与状态见
「端点总表」，逐端点语义见对应分节）：

| 类型 | 范围 | 端点数 |
| --- | --- | --- |
| ① 服务管理类 | 健康检查、服务注册表、启停托管、8900 自身重启 | 6 |
| ② 配置语义类 | 模型路由表、供应商配置状态、统一数据库快照 | 3 |
| ③ 数据透传·QED-Tracker | 目录/任务/教程/书籍/领域课程 + 探索会话与领域探索门面（8900 自有） | 46 |
| ④ 数据透传·Axiom-Flow | 书目/单本详情/PDF 流/页/逐页状态/manifest/块编辑与判定/ingest/parse-jobs/parsing-tree ＋ 知识点梳理透传十条 | 27 |
| ⑤ 监控诊断、LLM 网关与共享检索 | 日志/GPU/槽位探针与启停/选择 + LLM 调用族 + MySQL 即时探测 + 可信术语定义取证 | 20 |
| ⑥ 学习域（8900 自有） | 课程学习（`qe_learning` 单表继承）+ 知识点主表与星图（`qed_knowledge_point`）+ 练习与复习（`qe_question`/`qe_attempt`）——v1.0 三表口径，编译/单元树/候选池已退役 | 27 |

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
  后返回（浏览器只连 8900，ADR 0007）。
- **密钥**：任何响应体、日志与异常信息不含密钥值（见「强制规则」）。

## 端点总表

本表与 FastAPI 实际路由由契约测试双向比对守护（`tests/contract/test_api_endpoint_inventory.py`，
增删端点必须同步本表）。状态：`在用`＝当前契约；`过渡`＝deprecated 兼容面，替代与处置见
「退役与过渡」。未实现的规划端点不入本表，见 §③/§④「规划契约」。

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
契约事实源：[服务控制设计](../design/service-hosting.md)（服务注册表/过渡窗口/错误语义），
实现于 `services/service_manager.py`（能力层）与 `api/control.py`（路由层）。

**库名一致性字段（DEFECT-015 S2）**：响应顶层带 `db_name`（8900 自身生效库名），每单元另带三字段——
`db_name`（该单元最近一次经 8900 派发时注入的库名）、`db_source`（`injected`=本进程派发并注入 /
`unknown`=在线但非本进程派发或本进程无记录 / `self`=config 单元自身）、`db_mismatch`（派发库名≠当前
根库名，即旧库名进程仍在读写）。不一致时同步落一条 `db_mismatch` 告警到 `logs/config.log`（同一
「单元+派发库名+根库名」只记一次，轮询不刷屏）。口令与 `QED_DB_*` 键名不出现在任何字段、
日志或错误文本（S4；回归用例 `tests/test_api.py`）。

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
  默认（`backend/qed_engine/services/llm/clients.py` `PROVIDERS` 注册表）；`embedding` 保持配置值
  （推荐值 `text-embedding-v4`）。
- 厂商无视觉时（deepseek）：`ocr` 的 `model` 显示 `（无视觉）` 约定。
- 模型名配置来源见 [project-configuration.md](../design/project-configuration.md) 变量表。
- 备选线路（GLM 对话/专用文档 OCR、deepseek 对话）变量启用时恢复本接口对应路由；
  glm-ocr 文档解析专用接口的接入适配在 Axiom-Flow 对接轮完成（REQ-008）。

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
`docs/architecture/api.md` 为事实源，路径与 8901 一致（透传）。
8900 侧能力面分组语义（不构成端点契约）见
[cross-project-contracts §5](../design/cross-project-contracts.md)。

**五层语义（QED-031 两态 + QED-050/060 书库化）**：教程（qt_knowledge）draft→confirmed
（两态终态）；书籍（qt_books）为域级书库——选用态 `candidate/decided/parallel/retired` +
持有态 `owned/missing` + 下载生命周期 `downloading/downloaded/verified/failed`（QED-060），
归属由教程 refs 承载；渠道（qt_sources）一次尝试一条，`ok` 表达成败。
`GET /books` 被数据域·Axiom 预留路由占用（axiom.py，仅 GET，与 tracker 的 POST /books 不冲突）；书库按 kind/域/课枚举在 8901 侧为 `GET /books`，8900 论文面另以 `GET /papers/books` 承接（见「论文探索」节）。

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

教程 draft→confirmed（定稿，无 body，回填 `confirmed_at`）。
**错误：** 404 不存在、409 非法状态迁移。

#### `PATCH /api/v1/knowledge/{knowledge_id}`

更新教程信息。**路径参数：** `knowledge_id`。
**请求体（字段均可选，仅传非空项）：** `name`、`position`、`intro`、`set_no`、`kind`、`notes`。
**返回：** 200 更新后的教程详情（含 `books[]`）。**错误：** 404 不存在。

#### `DELETE /api/v1/knowledge/{knowledge_id}`

物理删除教程及其孤立书籍数据（仍被其他教程引用的书保留）。**路径参数：** `knowledge_id`。
**返回：** 200 `{"ok": "true"}`。**错误：** 404 不存在。

### 书籍（QED-060 书库化）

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

原地登记（数据根内已有文件）：经 `mark_owned` 落 `holding=owned + file_path + status=downloaded`
（跳过初筛门槛，保留完整性校验）。**请求体：** `{"relative_path"}`。

**错误：** 400 路径不在数据根内/PDF 校验失败、404 文件/书籍不存在、422 缺路径。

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

开始下载（`decided → downloading`，QED-060）。**错误：** 404、409 `INVALID_TRANSITION`。

#### `POST /api/v1/books/{book_id}/fail`

标记下载失败（`downloading → failed`，holding 仍 missing）。失败后可再次 `fetch` 重试。

#### `POST /api/v1/books/{book_id}/verify`

验收通过（`downloaded → verified` 下载终态）。

#### `POST /api/v1/books/{book_id}/cancel`

取消下载（`downloading → decided` 复位，不删除已落盘文件）；用于解除卡死的 `downloading`。
**错误：** 404、409（仅 `downloading` 可 cancel）。

### 领域与课程体系（REQ-059，8901 承接）

领域/课程管理端点透传 8901。

#### `GET /api/v1/courses`

领域课程体系 `DomainSystem[]`（领域含嵌套课程，服务端按 sort_order 有序；下载管理左树 v2
数据源，QED-033；领域/课程行含 exploration_stage 探索状态）。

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

### 论文探索（REQ-102 W2a 枚举 / W2b 探索面；上游=QED-068 A/B 步）

发现论文＝`qt_books` 中 `kind=paper` 且无教程归属的书行（2026-09-30 裁决①书本化采纳）。
**论文没有默认桶**——`domain_id` 必填且须为 `qed_domain` 已登记领域；8900 对论文面一律
**不补默认值、不做二次校验**，上游 422/404/409 原样透传给 8903 提示。链路分段责任与
展示态派生见 [downloads-flow §7](../design/downloads-flow.md)，UI 消费面见
[downloads-ui §4.4](../design/frontend/downloads-ui.md)。

#### `GET /api/v1/papers/books`

发现论文书行枚举（8903 领域论文栏数据源，见 downloads-ui §4.4.6）。固定以 `kind=paper` 透传 8901 `GET /books`
（调用方传入的 `kind` 被忽略）；**区别于 `GET /api/v1/books`**（Axiom af_books 代理，占用中不可复用）。

**查询参数：** `domain_id`（可选）、`course_id`（可选，AND 过滤；空=领域级）。

**返回：** 200 `QtBook.to_dict()` 全列数组（含 `kind`/`domain_id`/`course_id`＝8903 分桶唯一依据）；
无命中空数组。**错误：** 503 8901 不可达（前端据此静默空态、整行隐藏）。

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
评分理由只存报告侧（对方裁决 #3，书行 `notes` 不含模型判断）——8903 要显示「为什么推荐」须读本端点。

#### `POST /api/v1/papers/selections/{selection_id}/adopt`

显式 pick → 8901 建 `kind=paper` 书行（202，任务类型 `paper_adopt`）。

**请求体：** `picks: [{rank, domain_id, course_id}]` 逐条落位——`domain_id` 必填且须已登记，
`course_id` 空=领域级（课程归属为纯逻辑分组，物理仍落领域级 `_general/papers/`）。
**返回：** 202 `{"task_id": "...", "selection_id": "..."}`。
**错误：** 422 picks 为空/rank 不在推荐内/落位领域或课程不存在或课程不属该领域；
404 报告不存在；409 同报告任务在跑。

**采纳不自动下载**（对方裁决 #5）：新行停在 `candidate`，取书须由调用方显式调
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

### 规划契约（8900 待实施）

> 未实现面不入端点总表；跟进经[任务台账](../trackers/todo.md)对应 REQ 行。

| 规划端点 | 方法 | 语义 | 依赖 |
| --- | --- | --- | --- |
| `/courses/{domain_id}` | GET | 透传 8901 单领域课程详情 | 无（8901 已就绪） |
| `/courses/{course_id}` | PATCH | 支持 `exploration_stage` 字段（课程阶段流转经本端点，取消 8900 共享表直写依赖）；`explore_pending` 同样透传，且该列 8900 只经本端点在线写（无直写腿，8901 不可达即不落库，DEFECT-017） | 8901 支持（REQ-077） |

> 论文面五行已随 REQ-102 W2a/W2b 实装挪入 §③「论文探索」正文并登记端点总表；
> 上游（8901 侧）契约事实源=对方 `docs/architecture/api.md`「⑥ 论文探索」。

### 错误映射（③ 数据透传·QED-Tracker）

8901 返回 4xx（如 409 状态机冲突）→ 8900 同码透传上游 detail（前端既有 409 处理生效）；
8901 连接失败/5xx → 503 + `QED-Tracker 服务不可达：…`（前端据此降级显示，独立性铁律）。
create/register 缺必填字段由 8900 校验直接 422，不请求 8901。

## ④ 数据透传·Axiom-Flow（8902 适配）

前端（8903）只连 8900：Axiom-Flow 解析管理数据归 8900 所有（数据域），内部经
`clients/axiom_client.py`（8902 客户端）适配 8902。8902 契约事实源：Axiom-Flow
`docs/architecture/api.md`；8900 侧能力面分组语义（不构成端点契约）见
[cross-project-contracts §6](../design/cross-project-contracts.md)；职责边界与全链路数据流见根仓库设计
[文档解析管理·全链路设计](../design/parsing-flow.md)（按
[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md) 确立）。
**解析管线在 Axiom-Flow 直连模型服务，不经 8900 网关**（见 §⑤ 说明）。

### 端点表（已实现）

| 端点 | 语义 | 内部适配 |
| --- | --- | --- |
| `GET /books` | 书目列表（af_books：课程归属 domain_id/course_id/course_name + ingest/解析进度） | AxiomClient.list_books |
| `GET /books/{book_id}` | 单本详情（8902 `BookOut` 原样透传：`file_path` 数据根相对路径 + `ingest_status`/`page_count`，前端 PDF 直显判定源） | AxiomClient.get_book |
| `POST /books/sync` | 同步已验证书目：8900 聚合 8901 verified 书目 → 8902 upsert af_books（幂等，book_id 同源 qt_books）；payload 按 8902 `BookSyncItem`（`file_path`=8901 relative_path、`authors` 为 `{name,role}` 对象数组、`roles` 原样透传供 8902 派生 `doc_kind`，不发 sha256/page_count） | AxiomClient.sync_books |
| `GET /books/{book_id}/pages` | 逐页状态清单（8902 `PageListOut` 原样透传：`scope`/`total`/`pages[{page_no,status,has_artifact,error,edit_count}]`，不分页）；作用域随 `active_job_id`（未激活＝书目录根，全部 `pending`）；解析管理「解析全部未完成页」据此算未解析/失败页集合 | AxiomClient.list_page_states |
| `GET /books/{book_id}/pages/{page_no}` | 单页完整数据（原页图 URL + markdown + blocks + 编辑合并 + `furniture_blocks` 家具块标记——8902 读时派生的类型维∪跨页重复线块下标，本层原样透传）；8902 `PageData` 无 `page_no`，由 8900 用路径参数补写，并把相对 `image_url` 重写为 8900 页图代理绝对地址（serve_web 不代理 /api）；`blocks[].type` 是**人工改判后的生效类型**（8902 按同生效版本的 edit 意图行读时叠加，`markdown` 与产物文件不改写） | AxiomClient.get_book_page |
| `GET /books/{book_id}/pages/{page_no}/image` | 原页图代理（8902 image_url 为相对路径，浏览器只连 8900） | 透传流 |
| `GET /books/{book_id}/file` | **源 PDF inline 流（8900 本地端点，不透传 8902 内容）**：经 `GET /books/{book_id}` 取 `af_books.file_path`（数据根相对路径）→ 在 `QED_DATA_ROOT` 下解析并做包含性校验（越界 400）→ FileResponse inline；`file_path` 空或文件缺失 → 404（前端降级），8902 离线 → 503 | AxiomClient.get_book + FileResponse |
| `GET /books/{book_id}/manifest` | 产物清单（文件路径/大小/哈希） | AxiomClient.get_book_manifest |
| `POST /books/{book_id}/ingest` | ingest 透传（8902 渲染页图，元数据落 af_books，不调模型）→ `{book_id,page_count,sha256,ingest_status}`（工作台/列表「书页入库」按钮硬依赖）；大书页图渲染分钟级 → 超时分层 8903 300s / 8900→8902 单请求 300s（通用约定的同步例外） | AxiomClient.ingest_book |
| `PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/edit` | **块编辑门面（本契约消费面一律走 `/edit`）**：`{verdict?, note?, corrected_text?, corrected_bbox?, corrected_type?}` 字段全可选（verdict 枚举 ok/bad、`corrected_type` 受 8902 `BlockType` 十枚闭集，非法皆 422 且不打上游），透传 8902 EditRecord 原样返回；`corrected_type`＝人工块类型改判，由 8902 在**读侧**叠加到块序列（8900 与 8903 都不自建类型合并腿） | AxiomClient.edit_block |
| `GET /books/{book_id}/pages/{page_no}/edits` | 页级块编辑记录列表（EditRecord[]，进入页时合并回显） | AxiomClient.get_page_edits |
| `PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | 块判定写入（verdict 枚举 ok/bad；422 校验）；**过渡门面**（状态=过渡），内部转 8902 `PUT …/edit`；替代与处置见「退役与过渡」 | AxiomClient.edit_block |
| `GET /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | 块判定回显；**过渡门面**（状态=过渡），内部走 8902 页级 `GET …/edits` 过滤 block_index，无记录 → 8900 合成 404 | AxiomClient.get_page_edits |
| `POST /parse-jobs` | 提交解析任务（202；pages 缺省全书；`engine` 缺省 mineru） | AxiomClient.create_parse_job |
| `GET /parse-jobs` | 任务列表（透传 8902 列表端点：`book_id`/重复 `status` 过滤 + `active` 标记；前端打开工作台恢复在飞任务防重复建任务） | AxiomClient.list_parse_jobs |
| `GET /parse-jobs/{job_id}` | 任务状态与进度（queued/running/completed/failed；8902 `ParseJob` 主键为 `id`，`progress` 为对象 `{parsed,total,error}`，8900 原样透传） | AxiomClient.get_parse_job |
| `GET /parsing/tree` | 左侧树聚合信封 `{nodes, sources}`：`nodes`＝8900 共享表（领域→课程）+ 8902 af_books；`sources`＝`{shared_tables: ok\|empty, axiom_flow: ok\|offline}` 标两种降级来源（DEFECT-015 S3），8902 离线时 `nodes` 仍含领域→课程且返 200 | 见 `api/axiom.py` `_build_parsing_tree` |

### 知识点梳理透传面（④·af_kp，一比一镜像）

af_kp 的读写面**接口与库变更全归 Axiom-Flow**：8900 不建列、不重述形状、不给请求体套第二份
闭集校验，路径与 8902 逐字相同——前端 [web-ui/src/api/kp.ts](../../web-ui/src/api/kp.ts) 的
`KP_MIRROR` 与本表同序，一比一是刻意的（起别名或改形状等于把漂移藏进映射里）。形状、判定序与
门槛的事实源仍是 Axiom-Flow `docs/architecture/api.md` §④，本表只登记消费面与本组的错误映射。

**唯一加工项＝工作区回包的书级 `stage`**：AF 带回则原样透传（按其最终形状，含未来按书种类分维
的派生）；AF 未带时由 8900 就同一份 `nodes` 与本书目录批次账面就地派生
`{rows, endorsed_rows, blank_summaries, unlocated_rows, done}`（统计域＝`gen_status='candidate'`
且 `node_type ∈ {chapter, point}`，`done`＝四条件合取，未定位＝锚点非空且全落目录页），取不到
目录页集合时整枚不补（宁可黄、不假绿）。前端只消费 `stage.done`，不在屏侧另算。

| 端点 | 语义 | 内部适配 |
| --- | --- | --- |
| `POST /kp-jobs` | 提交梳理批次（202 受理；请求体是 `book_id`＋可选 `page_start`/`page_end`＋可选 `review_note`（人工评审备注，8902 注入该轮 prompt 并随批次流水存档＝其 `KA-31`）＋可选 `stage`（`full`／`outline`／`content`／`exercise`，`outline`＝只梳理目录、知识点阶段整条不发起；`content`＝拿在册目录只补知识点并同批写节级总结、**该书零在册目录行时 422 点名「先解析目录」**；`exercise`＝习题梳理，受理面按「种类 × 阶段」闭集判：习题集只收 `exercise`、教材四值全开；三值＋第四值的域、缺省与域外 422 的判据正本都在 8902＝其 `KA-34`／`KA-43`／`KA-51`／`KA-53`）＋可选 `target_book_id`（配套模式的教材书 id，只许与习题集 `stage='exercise'` 同批，目标须 `doc_kind='textbook'` 且整本绿——**2026-11-14 用户裁放宽到浅绿及以上**，承载＝REQ-170 追加请求 A，AF 落地后生效）＋可选 `retry_node_ids`（选中题行重解析，只对 `stage='exercise'` 合法，逐枚要求「行在目标书 ∧ 来源书＝本书 ∧ 未确认」，空表＝首发、不设续跑），**无 `engine`**——引擎取 8902 槽位；页区间缺省＝整本、给出即单章范围，`content` 批次按「在册目录行的起点页落在区间内」筛选；本层连备注、`stage`、两枚习题键与区间筛选都不解释、不校验） | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp-jobs/{gen_batch}` | 单批次进度与流水账面（`in_flight` 与 404 的判据正本在 8902（其 `KA-4`／`KA-40`＝本批 `draft` 行 ∧ 8902 进程内的在途登记，都不看流水 `status`），本层只搬不解释；「刚受理、行未落」那一窗因此读 **200＋`counts` 全零**而不是 404；`ledger` 为 `null`＝流水还没写出） | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp` | 整册工作区（目录＋点＋未归档池＋复核标记＋书级 `stage`，习题书另带 `exercise` 读对象；不分页；空 `nodes` 是合法现状，不是 404）。`stage` 是根侧唯一加工项，口径见本节末段；`exercise` 与题行两枚来源键原样透传 | AxiomClient.kp_relay ＋ 根侧读时派生 |
| `PATCH /kp/nodes/{node_id}` | 人工背书域写入（只发被点名的键；显式 `null` 与缺席是两件事，8900 不改写请求体） | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/confirm` | 确认／撤回（置位跑可回指校验，撤回永远可执行；**422 正文与 200 同形**，界面判 `missing` 而非判状态码） | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/summary` | 单点总结重生成（梳理屏详情面「一键生成／重新生成」的**总结腿**；请求体＝`if_rev` ＋可选 `revision_note`（本次修改建议，上限与批次备注同一枚常量，8902 超限判 422 不截断＝其 `KA-48`）；**章与知识点各走一条取材**——章取整章章材料（`KA-45` 2026-11-05 扩章），条取投影行页窗；「只有章／知识点可重生成（习题与其他 422）」「在飞批次 409」「模型空回复不写」全判在 8902＝其 `KA-45`）。**同步腿**＝一次百秒级模型调用：8900 显式放长上流超时到 **600s**（＝8902 适配器 `kp_timeout`，与模型网关上游 `QED_LLM_TIMEOUT` 同值，全链统一不设各级余量），其余梳理腿沿用 30s——不回 202、不建批次；`revision_note` 与 `if_rev` 同样逐字透传，本层不解释 | AxiomClient.kp_relay |
| `POST /kp/nodes/{node_id}/narrative/generate` | 章导读单点生成（梳理屏详情面「一键生成／重新生成」的**导读腿**，课程学习只展示、不调用；请求体＝`if_rev` ＋可选 `revision_note`（同上 `KA-48`），「只有章节可生成」「在飞批次 409」「空导读不写」「覆盖已有导读」全判在 8902＝其 `KA-47`）。**同步腿**＝一次章级模型调用：与总结腿同一档，上流超时 **600s**，不回 202、不建批次 | AxiomClient.kp_relay |
| `PUT /kp/nodes/{node_id}/narrative` | 长文写腿（收一篇**已成文**的正文 → 8902 落书目录并写指针列，回显正文；上限与判定序正本在 8902，本组只搬字节） | AxiomClient.kp_relay |
| `GET /kp/nodes/{node_id}/narrative` | 长文读回（8902 按派生路径读文件而不读列；**缺文件是 200 带 `exists=false`**，不是 404——「节点存在但正文缺」不等于「节点不存在」） | AxiomClient.kp_relay |
| `PUT /books/{book_id}/kp/outline` | 目录整批声明（缺席只降级、不删行、幂等） | AxiomClient.kp_relay |
| `GET /books/{book_id}/kp/export` | 已确认视图（`confirmed=1`，目录先于点）＝根侧只读拉取面 | AxiomClient.kp_relay |

**本组的错误映射与解析面不同，且是刻意的**：8902 返回什么状态码与正文，8900 就原样回什么
（`Response(content=…, status_code=…)`），只有**连接失败**合成 503 + `Axiom-Flow 服务不可达：…`。
理由三条：① confirm 的 422 正文与 200 同形，套一层 `{"detail": …}` 等于把界面逼成先判码再判体；
② `if_rev` 冲突的 409 **先于**形状校验，转写成 8900 自己的 detail 串会丢掉「当前 rev」这条人要读的
信息；③ 槽位未接入与探活失败是上游**主动**的 503（detail 点名 `AXIOM_KP_ENGINE`），与「服务不可达」
是两件事，合成一条就把配置错误读成宕机。解析面（上方端点表）的「4xx 透传 detail、5xx → 503」
维持原样；两组共用 §④ 但各有一套映射，判定序、闭集与零写入门槛全在 8902，本表不复述。

**零新根侧列/表**：af_kp 归 8902 私有，本组不在 8900 落任何库。唯一的根侧记账面是模型调用——
梳理批次的文本调用由 8902 组好提示词后经 `POST /api/v1/llm/text` 上送归因，`qed_llm_calls`
只由 8900 落一行（口径见 §⑤ 与 [cross-project-contracts.md](../design/cross-project-contracts.md) §4）。

**第九令起的读面增量（2026-10-29，8902 已发、本层字节转发）**：整册工作区与导出面逐行多出派生
`page_start`／`page_end`（8902 `KA-42`：目录行＝本行起点页到下一枚目录行起点前 −1 页、末行到全书末页；
点行＝自己锚点两端；缺 `af_books.page_count` 时折回起点页）；`content` 批次的进度账面多出
`result.outline_summary_rows`（8902 `KA-43` 第二十三键，只计真正落笔的节级总结）。前者的消费方＝
前端梳理屏（`stores/kpReview.ts` 的 `anchorRange` 优先读两键、缺席才回落锚点 min／max；「重新解析目录」
两枚下拉按派生起点页升序、标签「第 X–Y 页」），后者只进账面、UI 不常驻。本层零改码、零新列。

**同页按块切点（2026-11-09，8902 已发、本层字节转发）**：整册工作区、导出面与单行回显再逐行多出
`start_block`／`end_block`（8902 `KA-67`，同一条派生腿）：起点页上属于本行的第一块、终点页上属于本行的
最后一块（`null`＝整页）；同页两点据此各读各的块段，屏侧不再自己从锚推块号。本层零改码、零新列。

**丙案起的判据增量（2026-11-06，全在 8902 侧，本层零改码）**：目录腿在「去空白前缀」的第一遍定锚之外
再过一趟容错比对（8902 `KA-49`＝LaTeX 定界符与宏壳折叠＋希腊宏名折字符＋标点全删＋同页相邻两块首行拼接
＋断词近似，命中仍只接受 `印刷页＋偏移 ± slack` 窗口内的最早一枚；容错读数不进偏移标定、也不进 `KA-33`
页级复核），且成行名字改取正文标题行那一行（8902 `KA-50`，`norm_key` 随净名）。两条都是 8902 的内部判据：
端点、请求体与响应形状一字未动。可见效果＝梳理屏目录行与提升腿写进共享表的 `name` 在下一次整本目录腿
重跑后换成正文拼法（已在册旧行不回改）。

**习题集读面的判据增量（2026-11-07，全在 8902 侧，本层零改码）**：`stage='exercise'` 受理后，工作区回包
多一枚 `exercise`（`KpExerciseOut`）——`kind∈{companion, standalone}`、`target_book_id`、`items[]`（题行
身份 `node_id`／`item_no`／`parent_id`、页区间、三值 `status`、`pack`、`confirmed`、来源两键）、`packs`、
`pending_reparse`、`unmatched[]`、`done`。`done` 是习题书**唯一**完成读数（题行 > 0 ∧ 题包数 == 题行数 ∧
待重解析零枚），不借 `stage.done`（其统计域只有章／点，在习题书上恒零行）；未匹配解答只披露、不挡完成、
不入库。题行在共享行上多出 `source_book_id`／`source_pages` 两枚来源键（取自 `meta`，非习题行恒空）；
三值键名由 8902 原样给出，**中文文案是根侧屏的唯一常量表**，8902 不出口径词。本层对上述键与对象零解释、
零校验，原样透传。

**习题集审核读面（2026-11-17，全在 8902 侧，本层零改码）**：`exercise.items[]` 逐行另有五枚可缺省键——
`pair_state`（`matched`／`missing`／空串）、`pair_reason`（中文）、`verify_state`（`done`／`failed`／
空串）、`verify_verdict`（`ok`／`suspect`／`reject`／空串）、`verify_note`（中文）。`verify_verdict`
三态的中文文案是根侧屏的唯一常量表（确认／存疑／否认），8902 不出口径词；`verify_state='failed'`
或五键缺席时屏侧不出审核徽章。审核只披露，不改配对、不删行、不自动确认；人工确认腿不变。
本层对五键零解释、零校验，原样透传。

### 规划契约（8902 已实现、8900 透传待实施）

> 下列端点 **8902 已全部实现**（契约事实源 Axiom-Flow `docs/architecture/api.md`），
> 8900 透传与前端消费未排期；未实现面不入端点总表。

| 规划端点 | 方法 | 语义 |
| --- | --- | --- |
| `/books/{book_id}` | PATCH | 修改书目（notes 等） |
| `/books/{book_id}` | DELETE | 删除 af_books 行（`?purge=true` 连产物） |
| `/books/{book_id}/versions` | GET | 解析版本列表（只读；对比/回滚另议） |
| `/books/{book_id}/chunks` | GET | 块集读取（RAG 切片预留） |

> 完整契约以 Axiom-Flow `docs/architecture/api.md` 为事实源；全链路语义与根侧消费要点见
[文档解析管理·全链路设计](../design/parsing-flow.md)。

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
{"terms": ["图灵机", "Turing machine"], "domain": "计算机科学", "language": "zh", "limit": 1}
```

- `language ∈ {zh,en}`，默认 `zh`；`limit` 为每词证据上限，默认 1，范围 1～3。
- 首批来源为 Wikipedia 官方 MediaWiki API（精确标题、API 内重定向、导言与修订号）和
  Stanford Encyclopedia of Philosophy 的固定图灵机页；后者仅接受固定别名与匹配领域，
  英文证据不伪装成中文原文。来源覆盖失败按词返回原因，不隐藏缺词。
- 顶层 `status` 与词级 `status` 均为 `ok/partial/no_evidence/unavailable`：`ok` 表示本次
  实际尝试来源均成功且有证据；`partial` 表示已有证据但存在失败或缺词；`no_evidence` 表示
  请求成功但无证据；`unavailable` 表示无证据且网络或解析失败。状态不宣称绝对正确或全来源覆盖。
- 每条证据含 `source_id/title/url/institution/source_type/excerpt/locator/language/fetched_at/
  revision/content_sha256/license/matched_term`。摘录为原文短引，hash 对实际返回摘录计算；
  许可不明为 `unknown`，不合成统一定义或可信度小数。
- 安全与预算：HTTPS 443、精确主机/路径白名单、DNS 全公网校验后固定 IP 连接（保留原域名
  Host/SNI 与证书校验）、不跟随 HTTP 重定向、拒绝压缩传输；每批总 deadline 10s、最多 8 次
  HTTP 尝试、并发 2、单响应与解码后正文各不超过 1MiB、单摘录 1200 字符、整批 16000 字符。
  出网失败如实降级，不使用系统代理，不关闭 TLS。
- 进程内 LRU 缓存最多 1000 项，正结果 24h、负结果 5min；缓存键含术语、领域、语言、limit
  与来源策略版本。响应顶层含 `elapsed_ms/cache_hit`，词级含 `reasons/cache_hit`。

### GET /api/v1/logs/{service}

服务日志查看（错误诊断）：读取 `/services` 注册表单元的**实际写入日志**（生命周期脚本托管单元
读其脚本产物 `<workdir>/logs/qed-<unit>-serve.log`，8901/8902 在各自仓库、8903 在根 `logs/`；
8900 自身读根 `logs/config.log`；ADR 0019 第 3 条，**白名单**，越权 404；文件不存在返回空行）。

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
- **同源差异提示**：PDH 分配口径总和与 nvidia-smi 物理驻留可能不一致，属定义差异非 bug；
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
| `health_state` | 监督器防抖定态（ARCH-028 W1/W7）：`ready` \| `degraded` \| `down` \| `starting` \| `""`（未观测/监督器关闭）；`starting`＝start/restart 派发后的启动宽限窗口内（`QED_MODEL_START_GRACE_SECONDS` 默认 180s），窗口内不判掉线 |
| `health_reason` | 定态原因稳定文案（含水位/宽限等），进仪表盘徽章 tooltip |
| `gpu_visible` | T2 容器内 GPU 可见性（`true`/`false`；不适用＝`null`） |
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
记录表。生产调用账由 8900 统一写；8901 local 可直写，8902 本地写器仅用于隔离测试与历史兼容验证。
列级设计正本见 [database-design.md](database-design.md)，调用语义见
[llm-gateway.md](../design/llm-gateway.md)。

> **解析与网关边界（[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)）**：
> 文档解析不经 `/llm/vision` 网关——Axiom-Flow 解析管线经引擎适配器直连本地模型服务
> （MinerU 5002 等）；8900 只负责模型生命周期（`/models/{name}`）、探针与资源互斥。
> `/llm/vision` 保留为控制台测试与通用视觉用途；`/models/{name}` 的 `name` 按引擎注册
> （`qwen`/`mineru` 旧名过渡别名 → `text`/`vision`，PaddleOCR-VL 接入时新增 `paddleocr`）。

| 端点 | 语义 |
| --- | --- |
| `POST /llm/text` | 文字模型调用：`{prompt, system?, prompt_template?, max_tokens?, service?, task?, step?, meta?}` → 注册表解析（身份 × 槽位来源/渠道）路由 api/local → `{reply, success, call_id?}`；超时经 `QED_LLM_TIMEOUT`（默认 600s）透传上游，`max_tokens` 非 None 时透传写入请求体（REQ-061）。**归因四键由调用方上送**（R8 甲）：子仓库经此调用时带 `service`（`^[a-z0-9_]{1,40}$`，如 `axiom_flow`）／`task`／`step`（各 `^[a-z0-9_-]{1,60}$`）／`meta`（任意对象，装 `book_id`/`gen_batch` 这类取证身份），8900 原样落账且**非法形状 422 不打模型**——一次调用的账只由本服务落一行，调用方不自写；四键缺席即按本服务自有调用记账（`service=qed_engine`）。**`response_format` 暂不对外暴露**（用户裁决 2026-09-29）：JSON 模式只是网关内部 `call_text` 参数，经 M3 适配层按能力表与运行时拉黑注入（开关 `QED_LLM_LOCAL_ADAPT`），语义见 [llm-gateway.md](../design/llm-gateway.md)「本地模型适配层」节 |
| `POST /llm/vision` | 图像模型调用：`{image_base64 或 pdf_base64+pdf_filename, prompt?, prompt_template?, max_tokens?}` → 注册表解析路由 api/local → `{reply, success, call_id?}`；超时与 `max_tokens` 语义同 text（REQ-061） |
| `POST /llm/embedding` | 向量模型调用（仅 api）：`{input: [str]}` → `{embeddings, success, call_id?}`（顺序与 input 一致）；空 input 422；调用记录 prompt 记 JSON 输入、response 记维度摘要（不存向量本体） |
| `POST /llm/test/text` | 文字模型测试（控制台测试按钮）：小 prompt 真实调用，成功/失败 + 原因 |
| `POST /llm/test/vision` | 图像模型测试：健康探测 + 最小识别调用，成功/失败 + 原因 |
| `POST /llm/test/embedding` | 向量模型测试（控制台测试按钮）：小 input 真实调用，成功/失败 + 原因 |
| `GET /llm/calls` | 调用记录检索：`service / mode / model / status / start / end / task / step / prompt_template / review_status / page / size`，分页返回（REQ-060） |
| `PATCH /llm/calls/{call_id}/review` | 审核标注（REQ-060）：`{review_status, review_note?}` → `{ok, call_id}`；不存在 404 |
| `POST /database/test` | MySQL 即时连接探测（控制台测试按钮）；`/config/database` 保持启动快照语义不受影响 |

## ⑥ 学习域（8900 自有：v1.0 三表口径 · 课程学习 + 知识点体系 + 练习与复习）

本域是 8900 自有语义面，非透传。**v1.0 定档（ADR 0026）后本域只有三张根私有表**
（`qe_learning` / `qe_question` / `qe_attempt`）＋第四张共享主表 `qed_knowledge_point`：
编译链与单元树（`qe_unit`）、候选池（`qe_kp_detail`）、复习调度表（`qe_review_task`）已整族
退出。推进序列＝共享主表知识点行的**读时投影**（派生键 `unit_id=kp:{kp_id}`、零写入、零物化，
首次勾选才落 `qe_learning` 的 kp 行）；到期队列＝`qe_attempt` 流水读时重放。表结构与裁决
（D1~D10）事实源＝[database-design.md](database-design.md) §五与
[ADR 0026](../adr/0026-v1-root-table-family-freeze.md)；执行批＝[REQ-137 壳](../history/plans/2026-10/2026-10-21-v1-root-table-family-freeze.md)。
错误包络＝8900 自有中文纯文本。

**课程坐标（D4）**：学习课程不再有自有 ID——`{course_id}` 恒等于共享 `qed_course.course_id`
（＝`qe_learning.target_id`＝`qe_attempt.course_id`），名称/领域/track/介绍一律按课程目录直读、
学习表零快照（R5 引用不复制）。目录（8901）不可达时读侧降级：`name` 回落 `course_id`、
`description` 与教程套展示元数据留空，**不出 503**（独立性铁律）；写侧同步腿（`…/courses/sync`）
是批量动作，上游不可达才明确 503。

三域表均由**首个对应端点请求**懒建表挂载（判例 `qed_llm_calls`，启动路径不触碰 MySQL）：
学习记录 `LEARN_MOUNT_RETRY_SECONDS`、知识点主表 `KNOWLEDGE_MOUNT_RETRY_SECONDS`、
练习三表 `PRACTICE_MOUNT_RETRY_SECONDS` 各 60s——建表失败只锁窗口，MySQL 瞬断恢复后无需重启进程即自愈。

**知识点主表行序列化形状（27 列全出）**：本域所有返回主表行的端点
（`GET|POST /learn/knowledge-points`、`GET /learn/courses/{course_id}/knowledge-points`、
`.../outline`、`PATCH /learn/knowledge-points/{kp_id}`）与条级注解响应的行形状＝
`{kp_id, domain_id, domain_label, course_id, course_label, node_kind, parent_kp_id, depth, book_ref,
name, aliases, norm_key, type, order_hint, summary, narrative_ref, angles, source_ref, anchors,
from_detail_id, meta, confirm_state, plane, created_by, updated_by, created_at, updated_at}`——
`plane`＝**承载面判别位**（VARCHAR(16) 闭集 `book`／`course`，默认 `course`；`book` 行 `book_ref`
必填、`course` 行 `book_ref` 恒 NULL，读写面分流见 [ADR 0030](../adr/0030-kp-book-and-course-planes.md)）；
`confirm_state`＝**人工确认位**（VARCHAR(16) 三值闭集 `unconfirmed`／`confirmed`／`rejected`，
列名与三值沿用族内 `af_pages.confirm_state` 判例；置位权与读判据＝
[ADR 0027](../adr/0027-kp-human-confirm-column.md) D1~D3：只有人工直登记与 `PATCH` 可置位，
提升腿按上游 `af_kp.confirmed` 镜像只升不降、机器路径不写 `rejected`）。本域「已确认」一词此后
**只指 `confirm_state='confirmed'`**；learner-facing 文案与端点描述改称「已整理」＝
`!= 'rejected'`（D5 措辞正名）。**落码状态**＝该列与键由 REQ-148 W2／W3 落下（`qed_test` 已幂等补列、
生产 `qed` 待人工窗口）；`plane` 列由 REQ-165 W2 落下（`qed_test` 27 列，生产同待人工窗口）；
`book_ref` **在书目层（`plane='book'`）为行身份键**（必填），在课程层（`plane='course'`）**恒为 `null`**——
课程层的来源书只由行内 `anchors[].ref_id` 与 `source_ref.ref_id` 承载、不作课程层的筛选键与归本位判据；
两平面读写分流见 [ADR 0030](../adr/0030-kp-book-and-course-planes.md)（承载语义见 [database-design.md](database-design.md) §五 该表小节）；`aliases`＝同物异名列表
（`name` 恒为权威名，本列不表权威；课程级归并时后到教材的异写法**幂等追加**进本列）；
`angles`＝多角度叙述索引 `[{angle,note?}]`，`angle` 取六词闭集 `summary/explanation/definition/theorem/proof/example`、
数组序＝权威排序、读端只展示最权威一位；`narrative_ref`＝已确认长文正文的**数据根相对路径**
（空串＝无正文；**正文不落库**，只由本域唯一读文件腿 `…/narrative` 取）；`meta`＝扩展槽
（只读不筛，三红线＝[database-design.md](database-design.md) 二章 R7；课程级归并与合并梳理的七键
`merge.{key,sources,source_outline,standard_book_id,prev,merged_into,prev_state}` 落本列，逐键口径见
该文档 §五 该表小节）；
`created_by`/`updated_by`＝写入方服务标识（根侧恒 `qed_engine`）。

M2 练习与复习（`qe_question` / `qe_attempt` 两表 + 11 端点）由**首个练习端点请求**懒建表挂载。
v1 题源两条，互不替代：**抽取式**（人工框页区间从前端抽取后经 `POST /learn/questions` 批量入库）
与**已梳同步式**（梳理屏把教材课后题与配套习题集的题解落成数据根题包后，由
`POST /learn/courses/{course_id}/exercises/sync` 投影进库，REQ-168）。LLM 两段式出题与
`POST /learn/questions/generate` 归 v2（不在本域登记）；判分＝确定性规则三型（choice/short/open），
`method=llm` 分支默认关闭；无答案题按裁决 ⑨ 只作 flashcard 自评。复习调度表已随 D3 退表：
到期时刻由作答流水重放派生，`seed_state` 复刻退役前 `_ensure_task` 的口径——**未作答的题在其入库时刻即到期**。
语义事实源＝[学习设计轮 M2 壳](../history/plans/2026-10/2026-09-23-practice-review.md)（调度表与
`score_trend` 落列两段已随 D3／D9-C1 失效，当前行为以本节为准）。

| 端点 | 语义 |
| --- | --- |
| `GET /learn/courses` | 课程列表（course 行 × 知识点投影行的派生态）：每行＝`{learn_course_id,owner,status,resources,kp_path,learner_note,created_at,updated_at}` ＋目录直读的 `name/domain_id/track/description` ＋ `unit_count`（＝投影序列长度）＋ `derived`；`derived`＝`{status,total,done,skipped,percent,current_unit_id,mastered,next_unit_id,provenance,completed,books}`，`status` 闭集 `draft\|learning\|completed`（编译态随链路退役）；`books`＝按投影行 `source_ref.ref_id` 归集的**教材级进度与书架元数据** `[{ref_id,label,total,done,percent,roles,textbook,stage,intro,position,position_label,page_count}]`，无计数单位的教材 `total=0`／`percent=0`（REQ-117 W8/C9）；`stage`＝**书级四态**（闭集 `none`／`curating`／`machine`／`done`，根侧按书目层统计派生、AF 停机照常可读：行数 0→`none`；目录页集合缺席／空总结／未定位行任一非空→`curating`；否则确认未满→`machine`、确认满→`done`；判据正本＝`_book_stage`＋`book_stats_from_rows`），书架只放行 `machine`／`done`（REQ-167 W3/W5）；`intro`／`position`／`position_label`／`page_count` 同批带回，书架卡片不再依赖同步腿的书目元数据（REQ-167）；`roles`＝8901 书目腿的 `qt_books.roles` 原样数组（取不到＝`[]`），`textbook`＝服务端**单一判据**的派生布尔（`roles` 非空且不含 `textbook` → `false`；空数组／不在书目腿／8901 不可达 → `true`），课程学习面只列 `textbook` 非 `false` 者，习题集与答案本退出本面（REQ-144 T5）。 |
| `POST /learn/courses` | **把一门共享课程加入学习面**（插一枚 course 行；D4 不发独立 ID、不建课程行）：`{course_id, resources:[{kind,ref_id,label,dismissed?}]≥1, kp_path?, learner_note?}`；kind 闭集 `book/af_version/knowledge`；已在学面 409、`resources` 空 409、字段非法 422；`course_id` 只作引用、不校验目录存在（目录不可达也能加入） |
| `POST /learn/courses/sync` | **解析好即同步**：读 `af_books`（`active_job_id` 非空且 `course_id` 非空）按课程分组，回查课程目录（8901）确认归属；命中既有学习行按共享 `qed_course.course_id` **直配**（D4 后学习行 ID＝课程坐标，一课程一行、无「多门取最早」的回落）只并集补入新书（不覆盖 `dismissed`、不复制名称），未命中则加入学习面；坐标在目录查不到者 PASS 不猜归属 → `{synced,created,updated,courses,books}`；`books`＝教材卡展示元数据 `[{ref_id,label,course_id,knowledge_id,intro,position,position_label,page_count,roles,textbook}]`（末两枚与 `GET /learn/courses` 的 `books` 同判据、同批给出——`qt_books` 书目腿在一次同步里只取一趟，简介与角色共用同一批行），其中 `intro` **书级优先**＝`qt_books.meta.intro`（REQ-121 收窄裁决的键位，经 8901 `GET /books` 的 `to_dict()` 全列透传；2026-10-23 只读探针＝现网 26 行 `meta` 全 NULL，故当前实际值仍来自套级），键位缺失者回落 `af_books.knowledge_id` 联接的 `qt_knowledge.intro` 套级（REQ-117 W8/C10 原口径）；`position`／`position_label` 仍只由套级 `qt_knowledge.position` 给出（五档→入门/进阶/深入/综合/选修），书级「面向对象」按 2026-10-23 用户裁决**推后**、不入本批；8901 教程套（`qt_knowledge`）或书库（`qt_books`）腿不可达时对应字段留空或回落套级、不阻断同步；但课程目录回查与 8902 书目同为写侧依赖，任一不可达即 **503**（同步是批量写操作，明确报错不静默）——REQ-117 W8/C9 |
| `GET /learn/courses/{course_id}` | 详情聚合（course 行 + 目录直读列 + derived + unit_count）；404 |
| `PATCH /learn/courses/{course_id}` | 课程行白名单 `{status:active\|paused\|done, resources, kp_path, learner_note}`（extra 422）；`resources` 整列提交，元素 `{kind,ref_id,label,dismissed?}`——`dismissed`＝书架面教材级忽略位，JSON 列内键、零 DDL（REQ-117 W8/C11）；`kp_path`＝学习者给定的推进顺序（投影序列按其排序，未列入者按默认序垫尾）；名称/领域/track **不在本面**（学习表零快照，改这些归共享 `qed_course` 写面）；`learner_note`＝学习者备注（人工位，机器不写）；404 |
| `DELETE /learn/courses/{course_id}` | **退课只删 course 行**；kp 行是学习者对知识点的独立记录、跨课程共享，不随课程删除（D4）；404 |
| `GET /learn/courses/{course_id}/progress` | 派生进度（读时重算非累加）：`{total,done,skipped,percent,current_unit_id,completed,mastered,next_unit_id,provenance}`——**原五字段口径不动**（计数源＝`qe_learning` kp 行终态位，计数单位＝知识点投影行，`qe_unit` 退役后无单元行）；`mastered`＝过门知识点数（任一 provenance）、`provenance`＝`{system,learner}` 分布、`next_unit_id`＝`next_step` 指向的行；`current_unit_id`＝**第一个未掌握知识点行**（门就是游标，D-M3-1；`skipped`＝学习者显式让位，不停靠）；`POST` 响应的 `derived` 与本行同形状、`GET /learn/courses` 的 `derived` 同源（主链壳 M-3 W3） |
| `POST /learn/courses/{course_id}/progress` | 勾选落笔＝写 kp 行终态位（首笔即起行、零物化）`{kp_id,status:done\|skipped\|pending,note?≤2000}`（extra 422）；`pending`＝撤销——该行**无质性判定痕迹时整行删除**并回 `{removed:true}`，有判定则留行；`note`＝学习者备注（人工位，R6：机器不写；整行撤销时备注随行作废）；`kp_id` 不在投影序列 404 → `{<kp 行>, derived:<同 GET progress>}` |
| `GET /learn/courses/{course_id}/mastery` | 逐知识点门态（主链 M-3）：只出投影的知识点行 → `{items:[{unit_id,kp_id,kp_type,gate,mastery,threshold,attempt_count,provenance,status,qualitative_passed,due_reviews}],next_step:{unit_id,kp_id,action,reason},summary:{total,mastered,learning,new}}`；门型按 `qed_knowledge_point.type` **现值**分流（`memory`/`procedure`＝量化门 0.9、`concept`/`design`＝质性门显示 1.0、空或未知型回落 0.9 不猜——D-M3-3）；分数＝近因加权正确率（最近 5 次、权重 `0.5/0.7/0.85/0.95/1.0`、置信上限 1 次 0.5／2 次 0.8）由 `services/learn/mastery.py` 读时派生、**不落列**；`due_reviews`＝该知识点到期复习数（按题行 `kp_id` 归集的重放派生，未归档题不进门）；练习腿不可达＝按零作答派生、不 503（D-M3-4）；404（课程不存在）、503（学习记录存储未接入） |
| `POST /learn/courses/{course_id}/mastery/assess` | 质性门记录（v1＝学习者自评位，D-M3-2；`model` 判读腿属 M-3b）`{kp_id,passed:bool,note?≤1000,by:learner=learner}`（extra 422）→ 只写 kp 行判定四列、**终态位不动**（门与勾选各写各的列，D-M3-1；首次落笔以 `status=pending` 起行，已勾位不被抹）＋回显 `{item:<门态行>, kp_row:<kp 行>, next_step:{...}}`；量化型（`memory`/`procedure`/空型）拒绝 **409**（量化型按答题序列过门）；404（课程或投影行不存在）、422（`passed` 缺失或非布尔、`by` 越界、`note` 超长）、503 |
| `GET /learn/star-map` | 星图一次取全：`?domain=` 过滤（未知领域 404）→ `{domains:[{domain_id,name,level,tracks:[{track,kind:main\|branch\|other,summary,courses:[{course_id,name,track,stage,sort_order,description,kp_confirmed}]}]}], edges:[{from,to,domain_id,cross_track}]}`；簇内按 `sort_order`→`course_id` 稳定排序、簇间按成员数降序；`description`＝`qed_course.description` 透传（星图课程卡悬停叙述，REQ-110 W2），无介绍时空串；`kp_confirmed`＝该课程 `confirm_state='confirmed'` 的 point 行数（**键名保留、语义按 ADR 0027 D4 改真**，旧义「point 行数」作废；现网读数 0）；`kp_total`＝该课程**课程层**（`plane='course'`）非 `rejected` 的 point 行数——书目层是各书目录、不参与探索面计数（ADR 0030，REQ-165 W5）——**8903 的整理度分档与悬停计数改读 `kp_total`**，学习面不引入「人工确认」这一编辑侧概念（同令 **候选位数 `kp_candidates` 随候选池退表摘除**）；两键与 `counts_by_course` 的确认态分桶已由 REQ-148 W4 落码；2026-11-12 课程层标准答案落库后实测 `math_analysis` 出 `kp_total=102`／`kp_confirmed=0`（课程层 102 个 point 行、确认态全 `unconfirmed`；书目层 327 行不计入）；目录不可达 503、主表不可达按零计数降级 |
| `GET /learn/knowledge-points` | 已整理知识点跨课程检索（读判据＝`confirm_state != 'rejected'`，ADR 0027 D3；「已确认」一词只指 `confirmed`）：`?domain=&course=&type=&q=&limit=50&offset=0`（type 闭集非法 422，limit 1..500）→ `{points,total}`；**只出 `node_kind=point` 行**（目录节点不进检索面）；只读**课程层**（`plane='course'`，ADR 0030：检索面展示的是课程脉络，书目层目录与各书点行不进检索）；`q` 按 `name`/`summary` 模糊匹配 |
| `POST /learn/knowledge-points` | **point 行直登记＝候选池退役后主表的唯一人工产面**（ADR 0026 D10 产面平移；ADR 0027 D2①：登记动作由人做出，故本端点落 `confirm_state='confirmed'`——「写入本表即已确认」的旧承载随该列实存作废）`{course_id,name,domain_id?,domain_label?,course_label?,parent_kp_id?,type?,summary?,aliases?,narrative_ref?≤500,anchors?,order_hint?,from_detail_id?}`；坐标标签缺省从课程目录补齐（目录不可达按入参快照落库）；父级非 outline 行或跨课程 409、父级不存在 404、同课程重复 `norm_key` 409（**合并走 `aliases`**，不再走 `dedup_of`）；**写入面跟父级**＝父为书目层行时落同书同平面（`plane='book'`＋`book_ref`＝父书），`parent_kp_id` 缺省（未归档池）落课程层（REQ-165 W4）；空 `course_id`/`name`、`type` 非法 422 → 主表行；存储未接入 503。`from_detail_id`＝梳理侧（Axiom-Flow `af_kp`）节点稳定身份＝提升幂等锚、一经发放不可变，**AF 同步腿复用本端点** |
| `GET /learn/courses/{course_id}/knowledge-points` | 课程知识点总览 → `{course:{course_id,name,track,domain_id,description}（`description`＝`qed_course.description` 直读透传，无介绍时空串，REQ-104 W7）, points:[主表行], total, truncated, sequence:{enrolled,units,chapters,kp_path}}`；`sequence`＝该课程在工作台里的推进序列（知识点投影行 × kp 行），`units[]` 含派生键 `unit_id=kp:{kp_id}`、`parent_id`、取材 `source_ref`（含 REQ-167 块序 `start_block`/`end_block` 与 `job_id`，缺位＝整页）/`window_source` 与 `learner`（＝kp 行：勾选、质性门态），`chapters`＝章行 `{kp_id,name,point_count,source_ref,summary,key_points,book_refs}`（章行不带 `book_ref` 单值列，覆盖书由派生键 `book_refs` 给出；`summary`/`key_points`＝章行 `meta.chapter_key_points`＝注解段章级成品位，进场一次直读）；未加入学习面时 `enrolled=false` 且序列为空、主数据照常出；默认只出 point 行，`?include_outline=true` 时带目录节点行。**两段读源分流（ADR 0030，REQ-165 W4/W5）**：`points` 读**课程层**（`plane='course'`，探索面数据，关系只存课程层）；`sequence` 读**书目层**（`plane='book'`）——`?book=` 指定一本（该书自己唯一一份目录的章点与页窗），缺省读该课全部书目层，书目层为空时回落课程层（可观察行为与 REQ-144 T4 一致）。**`?book=` 给定时 `points` 与 `total` 也一并读该书的书目层**（同书同平面、同一平面谓词）：8903 合并弹窗的「标准本目录预览」与「合并结果预览」都走这一读腿——前者带 `book=` 看教科书自己的目录，后者不带看合并后的课程层（REQ-166）；`book` 缺省时 `points`／`total` 仍读课程层。`total`＝所读平面（`book` 给定时书目层／缺省课程层）主表全量行数（与 `points` 的取回数分得开），`truncated`＝取回数触到服务端整课读量封顶 `KP_COURSE_READ_LIMIT`（现值 3000，REQ-147 W2：封顶值不得回落成调用行的魔法数）；触顶时课程层在图区上方出一行「共 M 条，本次只载入 N 条」，未触顶不出该行，不把载入数当全量；课程不存在 404、主表未接入 503（候选段 `candidates`/`candidate_total` 随候选池退表删除） |
| `POST /learn/courses/{course_id}/knowledge-points/sync` | **提升同步腿**（REQ-144 裁乙：学习面读源＝主表投影，本端点是 8900 侧把梳理成品搬进主表的唯一写腿，无请求体；**只写书目层**`plane='book'`——每本教材一份自己的目录、以 `book_ref` 为身份键（ADR 0030 D1/D2，REQ-165 W3）；课程层（`plane='course'`）由合并梳理／标准答案单独落，本腿不触碰）：**按 `resources` 声明序逐本**教材（course 行 `kind=book` 素材中**服务端角色判据 `textbook` 非 `false`** 者，共享 `qt_books.roles` 经 8901 书目腿联查，REQ-144 T5）经 ④ 整册工作区读面 `GET /api/v1/books/{book_id}/kp` 取全量节点（**不取 `kp/export`**——那是 `confirmed=1` 视图，现网恒空）→ 三道过滤＝在册（`gen_status != rejected`）∧ 非前置后置（`toc_role != reference`）∧ **非习题行**（`node_type != 'exercise'`，该键缺席时回落 `toc_kind != 'exercise'`——ADR 0028 G3 的关口②，整本闸门判据不动、两道缺一不可），`node_kind=point` 遗留行不进目录（页窗与父节重合，进目录即同一段正文读两遍）→ **章层**＝**本书目层骨架 upsert**（作用域＝`(course_id, book_ref)`，一本一份、书间不归并不改写，REQ-165 W3）：按 `from_detail_id` 命中即**复用行**（页窗与锚按工作区现值刷新），未命中才新建；`name` 取本书目录原名（本书权威名），别的书不参与也不改写它；首建章行落 `from_detail_id` 提升锚（＝④ 导读腿 `/kp/nodes/{node_id}/narrative` 的取数键）；`summary` 只在非空时提交，未提交者保持库内原值（REQ-114 S2 同形）；**知识点层**＝**本书内命中**：在 `(course_id, book_ref)` 内按 `from_detail_id`（无锚时按同书 `norm_key`）建桶，命中即复用行——同书异写法进 `aliases`、页窗进 `anchors`、`parent_kp_id` 与 `order_hint` 保持原值不改、`summary` 只补空不覆写；未命中才 `add_point` 新建并挂到本书目层本章，解析不出章即报 `detached`、不建行；已有 `from_detail_id` 者仍先按该锚复用行并刷 `source_ref`/`anchors`（上游改名撞名则留原名，`add_point` 的 409 不炸整批）→ `{course_id, books:[{book_ref, ok, status?, skipped_empty, skipped_role, chapters:{hit, aliased, anchored, created, dropped, orphaned_points}, points:{hit, aliased, anchored, created, reused, skipped, unmatched_outline}, detached, excluded:{rejected,reference,point_rows,exercise}}], totals:{chapters:{…},points:{…}}}`——`book_ref` 是本书目层行的**身份列**（`plane='book'` 行必填、`plane='course'` 行恒 NULL，ADR 0030 D2），不再是「只是报数标签」；同一本重跑只命中自己的行，书间不会互相覆盖。`created` 只在真新建时非零，故「又写出一套并行结构」可由报数直接指认。确认位按上游镜像带入（ADR 0027 D2③：`af_kp.confirmed`＝1→`confirmed`、0→`unconfirmed`），**只升不降**——本腿不得把人已置的 `confirmed` 抹回 `unconfirmed`，也永不写 `rejected`；提升**范围**仍按在册（REQ-144 裁乙不改，「只提升 `confirmed=1`」是 `cross-project-contracts.md` 的旧表述，分歧消解见 ADR 0027 D8）。**逐本隔离**：8902 连接失败 **503**（整次同步不执行、零写入）、单本上游非 200 只在该本报告 `ok:false`＋原状态码、该本**零纯净章且本腿从未在此落笔**（`list_outline` 无提升锚）时**整本跳过**（未梳理／只出前置后置行的半梳理态都不动它已有的人工目录子树）；该本 `roles` **非空且不含 `textbook`**（习题集／答案本，与服务端 `textbook` 位同形，REQ-144 T5）时也整本跳过并报 `skipped_role:true`、**零写入**（`roles` 空／该书不在书目腿／8901 不可达＝**不跳**——未标角色不许被当成习题集，判据失效不许把教材挤出学习面）。页窗取数＝`page_start`/`page_end` 两键优先（KA-42）→ 锚页 min/max（KA-25）→ `(0,0)` 无窗；**REQ-167 W2 补齐四键**：点行 `source_ref` 增 `start_block`／`end_block`／`job_id`（块序两刀与页读腿作业指针，缺位＝整页），章行 `narrative_ref` 转数据根相对路径 `parsed/<course_id>/<book_id>/kp/<file>`（学习面按 `knowledge-points/{kp_id}/narrative` 直读，不经 8902）；**章正文窗由子知识点 min/max 派生**（不再塌成目录页，`_kp_chapter_window`），目录名洗净尾部页码（`_kp_clean_name`）；本书目录页集合（AF 批次账面 `outline_toc_pages`／`outline_fallback_pages`，`kp_toc_pages`）落章行 `meta.toc_pages`，书级 stage 根侧据此判未定位；**锚归一**＝`anchors[].ref_id` 由 8902 的页 id（`p0009`）改写为书 id，否则读侧 `_resolve_window` 寻不到书。机器腿专用三键 `from_detail_id`/`source_ref`/`anchors` 只由本腿进程内写、`PointCreateBody`/`PointPatchBody` 未声明（`extra=forbid` ⇒ 请求侧递进来 422）。**幂等防线**＝同一本重跑 N 次，`aliases` 与 `anchors` 长度不增（分别按字面、按 `(ref_id,page)` 去重）。**落码状态**：书目层写入腿（`upsert_book_catalog`，作用域 `(course_id, book_ref)`）**已落码并回填五本**（REQ-165 W3，2026-11-12；书目层 327 行、逐本重跑零增长）；课程层合并口径（`upsert_outline`／命中即合）保留给合并梳理腿（REQ-145／REQ-162），提升腿不再跨书归并；`PUT /outline` 的按书面整树替换**已落码**（REQ-165 W4：`book_ref` 必填、写 `plane='book'`）；「三道过滤中的习题行级闸」与「确认位按上游 `af_kp.confirmed` 镜像」**已落码**（REQ-149 W2／REQ-148 W3）；8900 已于 2026-11-03 重启，运行进程已带第三道过滤并消费该键（同日现网复跑 `math_analysis` 幂等：新增/删除 0，`excluded={rejected:234,reference:22,exercise:0,point_rows:0}`）；`chapters` 未命中骨架章的处置仍**待裁**（见 REQ-145 壳 U1）；人工整树写面的分片键已由 REQ-165 W4 定为 `(course_id, book_ref)`（ADR 0030），不再待裁。**对账读数**（REQ-150 W2，2026-11-05 落码）：每本再带 `source:{total,live,by_type:{chapter,point,exercise,other}}`（工作区源行按四值 `node_type` 计，该键缺席时按 AF 同口径回落 `toc_kind`→`toc_role`→`depth`）、`last_promoted_at`（该书章行与以该书为来源的点行 `MAX(updated_at)`，无行＝null）、`page_window_mismatch:{chapters,points}`（**本次提升写库前**主表行页窗与工作区现算值不一致的行数；只读对拍，计数不改任何数据，同步本身照旧按工作区刷新页窗）；按角色整本跳过者不带 `source`／`page_window_mismatch`（没起读腿）、仍带 `last_promoted_at`；零 DDL、零新表、零新端点；消费面＝学习面课程名下方一行可展开读数（默认收起，[learning-course-ui.md](../design/frontend/learning-course-ui.md) §4／§10）；404（课程未加入学习面）、503（主表未接入） |
| `GET /learn/knowledge-points/{kp_id}/narrative` | **本域唯一读文件腿**（D5：正文不落库）：按主表 `narrative_ref` 从数据根取长文 → `{kp_id,narrative_ref,available,content,reason,bytes?,truncated?}`。双闸：拒绝绝对路径、拒绝越出数据根、**只允许 `parsed/` 前缀**（ADR 0018 既有白名单区，故不新增白名单条目）；越闸 422。指针为空或文件缺失＝**可见降级**（200 + `available:false` + 中文 `reason`，不静默改写、不回落空串）；成功读取上限 512 KiB，超出截断并置 `truncated:true`；404（知识点不存在）、503（主表未接入） |
| `GET /learn/courses/{course_id}/books/{book_id}/pages/{page_no}` | **学习面本地正文读腿**（REQ-167 W4）：8900 直读数据根 `parsed/<course_id>/<book_id>/versions/<job_id>/pages/pNNNN.blocks.json`（`job_id` 优先取该书投影行 `source_ref.job_id`／AF 激活 job 指针，缺位扫 `versions/` 取最新完整版），**不经 8902**；形状与 ④ 页读腿一致 `{page_no, blocks:{page, image_size, source, blocks[]}}`，`image_url` 指向本域页图腿；该页无产物 404（前端单独给空态、其余页照常排版）；路径越界/非法页号 422 |
| `GET /learn/courses/{course_id}/books/{book_id}/pages/{page_no}/image` | 学习面本地页图（同一作业指针直读数据根 `pages/pNNNN.*`，`FileResponse` 流式；不经 8902；该页无图 404） |
| `POST /learn/annotations/generate` | **按需生成注解**（REQ-117 W9／C18）：`{course_id,target_kind:point\|chapter,kp_id,part:summary\|key_points\|annotation}`，用途与目标层配对闭集（章＝`summary`／`key_points`，条＝`summary`／`annotation`＝REQ-143 W5 放开点级总结），不匹配 422。服务端编排＝按投影行的取材页窗（知识点 `source_ref` → 来源锚点 → 所属章三级回落）经 8900 书页读面取块文本（限页＝章 12 页／条 6 页，限字按目标层定档＝章 6000 字／条 3000 字（REQ-143 T2 甲），`max_tokens` 随 `part` 定档）→ 拼三段背景 prompt（课程介绍＝目录行 `description`、教材介绍＝`qt_books.meta.intro`、该条既有介绍＝主表 `summary`；缺位则整段不出现不留空标题，8901 不可达只降级不阻断生成）→ `services/llm/gateway.call_text(service=learn_annotation)`；**前端不拼 prompt、不直调 `/llm/*`**。落库三式：章＝**覆写**章行 `summary` 或 `meta.chapter_key_points`（成品位单一，零 DDL）；条×`summary`＝**覆写**主表 `summary`（VARCHAR(1000)，与 8903 人工「保存结果」同一列＝REQ-143 T4 甲，零双写）；条×`annotation`＝**追加**主表 `angles` 一元素 `{angle:"explanation", note:生成文本}`（六词闭集内既有值、数组序＝权威序、**同一 `angle` 不堆叠**＝同角重复生成覆写该项；ADR 0026 D10）。各式的长文正文都仍只由 `narrative_ref` 指，本端点不写正文。响应＝章 `{ok,target:{kind,kp_id,name},chapter:{kp_id,summary,key_points}}`／条 `{ok,target,point:<主表行>}`。章级同一 `(course_id,target_kind,kp_id,part)` 60s 内重复＝直接回上次成品（不重烧模型），条级不去重。错误口径（中文纯文本、过学习面话术净化）：取材零可用页 503、上游失败或空成品 502、目标不在投影序列 404（未归档池与别课知识点不给生成）、课程不存在 404、主表不可达 503。消费面＝**二次改判（2026-11-05 用户令）**：三段成品（本章总结／本章学习导读／知识点总结）的生成全归**知识点梳理屏**，走 AF 对等单点腿（本表 ④ 组 `POST /kp/nodes/{node_id}/summary` 与 `…/narrative/generate`，写 `af_kp`）；**学习面零生成入口**，梳理屏改走 8902 对等腿（REQ-143 W25③ 的既有改判继续有效）；本端点不再被前端调用，只为历史数据与在册契约保留 |
| `GET /learn/courses/{course_id}/outline` | 章节树一次取全（M6）：`?book=` 给定时读**该书目层**（`plane='book'`＋`book_ref`，一本自己的目录），缺省读**课程层**（`plane='course'`，探索面骨架；ADR 0030／REQ-165 W4）→ `{course_id,book_ref,outline:[{kp_id,name,depth,parent_kp_id,source_ref,point_count,node_kind,type,summary,...}]}`（前序平铺，左栏按 `depth` 缩进；`point_count`＝该章节下未驳回（`confirm_state != 'rejected'`）的 point 行数；`summary`＝该节点一句话介绍，与 point 行同一列同一序列化通道）；`{course_id}`＝共享课程 ID（outline 行按 `course_id` 索引，与学习面同键——D4）；课程不存在 404、主表未接入 503 |
| `PUT /learn/courses/{course_id}/outline` | 目录确认后**整树幂等替换**（作用域＝`(course_id, book_ref)`：整树幂等替换**该书的书目层**（`plane='book'`，ADR 0030／REQ-165 W4），`book_ref` 必填 `min_length=1`，课程层（`plane='course'`）不受本端点影响）`{tree:[{name,page_start,page_end,summary?,children?}]}`（页范围＝**PDF 页序**；叶节点常显式带 `children:[]`，空列表不下探层级；`summary` 可选＝该节点介绍，≤1000 字符，**整树重写时未提交该键的节点保持库内原值**、显式提交空串才清空——REQ-114）；**同父级下**同名节点复用 `kp_id`（跨章同名节各自成行——主表该组合只有普通索引，DEFECT-011 裁决）、未复用旧节点删除，其下 point 行不删而归未归档池（`parent_kp_id=NULL`）；整树重写的新建行按列默认落 `unconfirmed`，人工背书由本域 `PATCH` 置位（ADR 0027 D1/D2；「写入即视为已确认（主表无人工确认列）」的旧口径随该列实存作废）；坐标列按课程目录补全（REQ-118 D1） → `{reused,created,dropped,orphaned_points,outline}`；404；422（`book_ref` 空、树空、name 空、页范围非法、层级 >2、同一父级下重名、`summary` 超 1000 字符） |
| `GET /learn/courses/{course_id}/merge` | **合并屏开场（只读、零写入）**（REQ-162 W2）→ `{course_id, standard_book_id, books:[{book_ref,label,textbook}], chapters, points, aliased, multi_source, ready}`；`standard_book_id` 取值序＝课程内目录行 `meta.merge.standard_book_id` → `resources` 声明序第一本**教材**（`textbook` 服务端判据）→ 第一本书；`chapters`＝depth=1 行数、`points`＝point 行数（皆 `confirm_state != 'rejected'`）、`aliased`＝`aliases` 非空行数、`multi_source`＝`meta.merge.sources` ≥2 的行数、`ready`＝已有章骨架（无骨架时屏侧只出空态、不给合并钮）；404（课程未加入学习面）、503（主表未接入） |
| `PUT /learn/courses/{course_id}/merge/standard` | **改选标准本**（REQ-162 W2；零 DDL）：`{book_ref}` → 写课程内**全部目录行**的 `meta.merge.standard_book_id`（`patch_point` 逐行、同值跳过）→ `{standard_book_id, rows_updated, persisted}`；404（课程未加入／书不在课程 `resources`）、422（该书不是教材）、503 |
| `GET /learn/courses/{course_id}/merge/proposal` | **只读提案腿**（REQ-162 W3）：`?standard=` 可覆盖标准本 → 证据组装（标准本骨架＋其余教材 ④ 工作区纯净层＋共享表现行；`sources` 逐本报 `{book_id,ok,status,candidates,unmapped_chapters}`，上游非 200 只记 `ok:false` 不中断）→ `call_text(service=learn_kp_merge, task=merge, step=proposal)` → 确定性校验（闭集／身份／已确认目标／跨类删除等拒收项进 `rejected`，每条带 `index` 与中文 `reason`）→ `{course_id, standard_book_id, model_ref, llm_called, ops, rejected, sources}`；**空候选不调模型**（`llm_called:false`）、**不写表、不落快照**；模型失败或输出不可解析 502；404／422 同 `merge/apply`。**提示词口径（REQ-166，引导大于限制）**：`_PROMPT_HEAD` 先写「什么样的梳理是好梳理」——一门课一条主线、同一数学对象只出现一次（同物异名以标准本名为准）、标准本缺失而来源本确有者补入、节标题／习题／附录不是知识点、宁缺毋滥——并给三条正例；机械契约（候选项只能 add／target 必须是表内 kp_id／人工已确认行不改）随后收紧，作硬边界而非主体。模型回复解析容忍代码围栏、前后噪声与**尾部缺右括号**（仅当 `]`／`}` 撞上未闭合 `{` 时确定性补 `}`；半截字符串或结构错配仍判无效——2026-11-13 真机 call 1387 即少一枚 `}`） |
| `POST /learn/courses/{course_id}/merge/apply` | **一键合并（R3 甲＝自动应用）**（REQ-162 W4）：`{standard_book_id?, requirement?}`（`requirement` ≤800 字符，超长 422；去空白后为空视同未填，不入提示词）→ 证据 → 提案 → 校验 → **写前快照**（全课行落 `tmp/req162_kp_backup.json`）→ 持久化标准本 → 逐条落笔（`add`／`modify`／`delete`；同提案内新增章先建、其下的点按 `parent_name` 挂父；`delete` 只并入（`aliases`／`anchors`／`meta.merge.sources` 转移、源行置 `rejected`）或置 `rejected`，**不物删**；机器新增行 `confirm_state=unconfirmed`）；`requirement` 写入提示词「本轮人工要求」节（REQ-166：优先于通用偏好，但不得越过机械契约；8903 合并弹窗的两枚控件即「标准本选择」＋「本轮人工要求」）→ `{course_id, standard_book_id, standard_rows_updated, snapshot:{rows,path}, proposal:{model_ref,llm_called,ops,rejected,sources}, result:{chapters:{added,modified,merged,rejected,noop}, points:{…}, books, applied:[{op,scope,ok,target_kp_id?,name?,chapter?,reason?}]}}`；**逐条提交＋逐条隔离**（一条失败只在 `applied` 记 `ok:false`，不抹前序成功；单事务未实施，属登记偏离）；重跑幂等（证据空 → `llm_called:false`、零增长）；404（课程／标准本不在课程）、422（标准本非教材）、502（模型判定失败）、503 |
| `PATCH /learn/knowledge-points/{kp_id}` | 人工面移动、改名、介绍与**确认位置位**：白名单 `{parent_kp_id,name,order_hint,summary,confirm_state}`（extra 422；`parent_kp_id=null`＝移入未归档池；`summary` ≤1000 字符，超限由 pydantic 422；`confirm_state` 取三值闭集、闭集外 422，人工可 `unconfirmed→confirmed`、任一→`rejected`、`rejected→` 另两态（复核可翻案）——ADR 0027 D2②；outline 行同样可编辑自身介绍）→ 主表行；`node_kind`/`type` 分类列与 `narrative_ref`/`angles` 的产面**不在本面**（长文与角度归生成／梳理腿）；404；422（自挂、父非 outline 行、目录成环） |
| `GET /learn/question-books` | 题源书目（R-10 根侧透传 8901 书库＋8900 应用层过滤）：`?course=&role=` → `{course_id,books:[{book_id,title,roles,course_id,parse_status,page_count,parsed_pages}]}`（`roles` 含 `textbook/exercises/solutions` 其一即认＝R-11 宽容读；**课程归属先取书库行 `course_id`，空则回退解析表 `af_books` 同列**——现网书库行该列全空，故过滤在 8900 侧做、不把 `course_id` 传给 8901；`parsed_pages`＝已解析出产物的页数（取 `pages_done`），`parse_status` 由解析侧维护、现网恒 `pending` 只作展示；解析侧离线按空值降级）；422（role 非闭集）、404（课程无坐标行）、503（目录不可达） |
| `POST /learn/courses/{course_id}/exercises/sync` | **已梳习题同步腿**（REQ-168 W2：数据根题包 → 根题库，零 DDL、零新表、无请求体）：`?book=` 只许课程 `resources` 内 `kind=book` 者（越界 404），缺省按声明序逐本跑 → 逐本经 ④ 工作区 `GET /api/v1/books/{book_id}/kp` 取节点，只认**在册**（`gen_status != rejected`）的 `node_type=exercise` 行（该键缺席时回落 `toc_kind`）→ **供给门：只投影人工确认过的行**（`af_kp.confirmed` 非零；缺键按未确认，与 `_kp_confirmed_upstream` 同律；未确认记 `skipped_unconfirmed` 只计数不入库——2026-11-20 用户令：后台梳理屏展示全部题行，课后练习只吃③确认正确的），按题行 `narrative_ref` 在数据根读三段题包 `parsed/<course_id>/<book_id>/kp/<file>`（`## 题目`／`## 解答`／`## 来源`，AF `KA-53`）→ **只收三段齐备**：题包缺失或越闸＝`skipped_no_pack`、题面空或只是「见《书》p.X」指针句＝`skipped_no_problem`、解答为空或占位句「未配到解答」＝`skipped_no_solution`（机器不猜题，缺解答的题在梳理侧重解析后才会进库）→ 入库项恒 `kind=flashcard`（题解走 `answer_back`＝自评翻开可见，**不进 `explanation`、不进判分路径**，裁决 ⑨）、`stem`＝「章名 + 题号」前缀 + 题面（同一句话在不同章/题号下是两道题，纯题干会撞 `(course_id, stem_hash)` 唯一键被静默丢掉）、`source_kind` 按宿主书 `roles` 判定（含 `textbook`→`textbook_chapter`、纯 `solutions`→`solutions_book`、其余→`exercise_book`）、`answer_source`＝`sibling_book`（题行 `source_book_id` 非空且不等于本书）否则 `same_page`、`source_ref` 记 `{node_id,label,chapter_id,chapter_name,page_start,page_end,book_ref,source_book_id,source_pages,job_id,gen_batch}` → **按 `source_ref.node_id` 幂等 upsert**（不以 `stem_hash` 为同步键：重梳理改题面时不得造出重影行；内容无变则不发 UPDATE，故 `unchanged` 与 `updated` 不混算）→ `{course_id,books:[{book_ref,ok,status?,exercise_rows,skipped_rejected,skipped_no_pack,skipped_unconfirmed,skipped_no_problem,skipped_no_solution,created,updated,unchanged,skipped_duplicates}],totals:{同键求和}}`。**逐本隔离**：8902 连接失败＝整次 **503**（零写入）、单本上游非 200 只在该本记 `ok:false`＋原状态码、其余本照跑；`ok:true` 且各项计数全零＝该本没有可同步的题，不是错误。机器不写 `retired`（上游删题只计数披露，坏题软删仍是人工位）；404（课程不在学习面／`book` 未在课程 `resources` 声明）、503（题库存储未接入、梳理侧不可达）。消费面＝`#/practice`「已梳习题」分区（`source_ref.node_id` 非空即已梳，[learning-practice-ui.md](../design/frontend/learning-practice-ui.md) §3／§4） |
| `GET /learn/courses/{course_id}/exercises/sync/status` | **习题同步状态（四数，零 DDL 现算）**：`?book=`（必填、只许课程 `resources` 内 `kind=book` 者，越界 404）→ `{course_id,book_ref,exercise_rows,confirmed_with_pack,synced,gap,pending_node_ids}`。`exercise_rows`＝在册 `node_type=exercise` 行（rejected 不计）；`confirmed_with_pack`＝其中人工确认非零且有 `narrative_ref` 者（缺键按未确认，与供给门同律）；`synced`＝题库 `course+book` 下 `source_ref.node_id` 非空的行（老手抽题无该键不计）；`gap`＝仍需投影的题数；`pending_node_ids`＝这些题的上游 `node_id` 清单（第二枚端点的处理集合）。读数口径与写腿供给门一致，供习题集梳理屏第三行「同步状态」弹窗展示；8902 不可达 503（不静默回零）。 |
| `POST /learn/courses/{course_id}/exercises/sync/pending` | **只补未同步成功的题**：`?book=`（必填、同岗 404）→ 先算 `gap`，集合为空直接回零计数、**不发写**；否则只对该集合跑一次与整本同步腿同口径的投影（`only_node_ids` 过滤，已入库行连计数都不进），回 `{course_id,book_ref,pending,…同整本同步腿的计数键}`。幂等：重跑只碰仍未入库的那批；缺包／缺解仍按 `skipped_no_pack`／`skipped_no_solution` 如实计数。8902 不可达 503。 |
| `POST /learn/questions` | 人工确认后**批量入库** `{course_id,gen_batch?,model_ref?,questions:[{stem,kind,question_type,options,expected_answer,keywords,explanation,answer_back,difficulty,kp_type,kp_id?,source_kind,book_ref,source_ref,answer_source,meta?}]≥1}` → `{created,skipped_duplicates,gen_batch,model_ref,questions}`；`(course_id,stem_hash)` 命中即跳＝幂等，整批同事务（缝 6）；422（stem 空、闭集越界、quiz 缺 expected_answer、choice 选项非 A/B/C/D 四项、open 缺 keywords、`answer_source=none` 配 quiz＝裁决 ⑨）；503。**退役键**：批次级 `learn_course_id` 与项级 `unit_id`／`course_label` 已随 D4／D2／D9 取消，**多余键一律忽略不 422**（外部抽取器免扰动） |
| `GET /learn/questions` | 题库浏览 `?course=&kp=&kind=&question_type=&source_kind=&book=&retired=active\|all\|only&limit=50&offset=0` → `{questions,total}`；**题面投影剔除 `expected_answer`/`keywords`/`explanation`（缝 2）**；422（闭集非法、limit 越界）；503 |
| `GET /learn/practice/plan` | **领域选题计划（只读、零写）**（REQ-130 §B1／§B2）：`?domain=`（缺失 422、领域内无课程 404）＋`?max_items=`（默认 `PLAN_MAX_ITEMS`＝50，1..500 越界 422）→ `{domain_id,items,total,gate}`。`items[]` 逐字段显式投影 `{question_id,index,course_id,course_label,domain_id,kp_id,kp_title,source_book,page_start,has_solution,stem,kind,question_type,options}`——**判分依据三列 `expected_answer`/`keywords`/`explanation` 与产出事实 `owner/stem_hash/gen_batch/model_ref/answer_source/meta` 一概不出面**（缝 2 同一红线；`index` 从 1 起、全局连续；`kp_id` 空的课程级题 `kp_title` 亦空；`page_start` 取 `source_ref.page_start`，抽取式老行回落 `source_ref.page`，无窗＝null；`has_solution`＝`answer_back` 或 `explanation` 任一非空，**`expected_answer` 不计入**——「查看解答」要开的是题解而非判分位）。排序四键＝课程目录 `sort_order`（非整数者垫尾 9999）→ 知识点在该课目录里的序（`_course_tree` 投影行 `sort_order`，与学习面同源；章行取其首个子点序；解不出序者与 `kp_id` 空的课程级题垫同档尾）→ `created_at` → `question_id`。`gate`＝`{courses_total,courses_unlocked,questions_total,questions_gated}`，**仅作服务端自证与排障读数**——2026-11-22 用户令：领域有无题、课程是否学到、题目是否配齐解答的筛选全在服务端完成，前端不据此渲染任何业务空态分支（消费侧口径见 [learning-practice-ui.md](../design/frontend/learning-practice-ui.md) §6／§10）。**进度门（§B1 两档）**：课程目录 `stage='基础'` 恒解锁且**不按知识点筛**（`kp_gate=null`）；其余课程需 `qe_learning` 该课**至少 1 条 kp 行 `status='done'`**（已勾即入池，与学习面「学到哪」同尺），其下题行再按知识点级放行——point 行已勾、或该题挂在已勾 point 所属章下；未解锁课程的题整批计入 `questions_gated`。**降级如实、不静默**：目录（8901）不可达＝**503**（detail 中文「课程目录不可达：…」）；单课 `_course_tree` 读失败＝该课只出课程级题（`kp_gate=set()`）＋`logger.warning`，基础课不受影响。取池上限 `PLAN_FETCH_LIMIT`＝2000 是服务端内部数、不进契约面；`total` 恒为截断前全池长度。只读 `retired='active'` 题行；**零写**——不碰 `qe_attempt`、不改 `qe_question`／`qe_learning` 任何列（位次不落表，随停随进由前端本地位次承载）。 |
| `GET /learn/questions/{question_id}/solution` | **单题按需解答（§B4 练习域唯一白名单式放行点）**：学习者显式点开「查看解答」才下发判分依据 → `{question_id,answer_back,explanation,expected_answer,keywords,source}`（`source`＝题行 `answer_source` 闭集原值；`keywords` 恒为列表，缺位＝`[]`）。白名单方向与 `public_question()` 的黑名单**相反**：新增列默认不出面，必须在此逐字段认领。题行不存在 404（透传学习域 404 文案，不回显内部异常）；有行但题解正文为空（`has_solution=false`）＝**404「该题暂无解答：{question_id}」**，与计划投影的 `has_solution` 同判据，界面据此禁用而非弹空层。不留痕、不进判分事务：不写 `qe_attempt`，也不动 `resolved`/`bookmarked` 纯人工位。 |
| `PATCH /learn/questions/{question_id}` | 人工面白名单 `{kind,question_type,stem,options,expected_answer,keywords,explanation,answer_back,difficulty,kp_id,answer_source,retired}`（extra 422）→ 题行投影；**裁决 ⑨ 的升级路径＝补 `expected_answer` + `answer_source=manual` + `kind=quiz`**；合并后的题行必须重新通过入库不变量（否则 422）；`gen_batch/model_ref/stem_hash/course_id/created_at` 不在白名单（产出事实不可改）；404 |
| `POST /learn/attempts` | 提交作答 `{question_id,user_answer,origin=new\|review\|manual,review_date?,self_result?}` → **同事务**（缝 6）判分＋作答行 → `{attempt_id,question_id,is_correct,method,judge_note,score_trend,resolved,answered_at,expected_answer,explanation,review:{target_kind,target_id,kp_type,interval_index,due_at,next_due_at}}`（判分依据只在作答响应回传＝缝 2）；`review` 段与 `score_trend` 都由 `qe_attempt` 流水**读时重放**派生（调度表已退，D3；`score_trend` 已退列，D9-C1）；机器不写 `resolved`/`bookmarked`（R6 纯人工位）；422（user_answer 空、origin 非闭集、flashcard 缺 `self_result`）；404（题不存在或已 retired）；409（quiz 传 `self_result`、同 `(question_id,review_date,origin)` 重复作答） |
| `GET /learn/review/due` | 到期队列（**D3：由 `qe_attempt` 流水重放派生，不落调度列**）`?course=&max_tasks=5`（1..100）→ `{course_id,tasks:[{target_kind,target_id,course_id,kp_type,interval_index,due_at,priority,reason:wrong\|type,overdue_days,question}],total_due}`；排序 `(priority,due_at,target_id)`，错题 `priority=1` 恒先于类型档 2~5；间隔序列按 `kp_type` 档（memory `0,1,3,7,14,30,60`／concept·procedure `3,7,14`／design `14,28`），两次答对跳两档、答错退一档并置 `reason=wrong`；**未作答的题在其入库时刻即到期**（`seed_state` 复刻退役前 `_ensure_task` 口径）；`total_due`＝截断前全量到期数；`question`＝题面投影（缝 2）；422（max_tasks 越界）；503 |
| `GET /learn/mistakes` | 错题本（派生查询，**不建表**）`?course=&kp=&book=&resolved=false\|true\|all&bookmarked=&trend=&limit=50&offset=0` → `{items:[{question(投影),last_attempt,attempt_count,wrong_count,is_correct,resolved,bookmarked,score_trend,due_today}],total,stats:{total,wrong,unresolved,bookmarked,due_today}}`；候选＝有判错作答历史的题，一题一行取最近作答；`resolved`＝**纯人工位**（机器不再自动置位，D9-C2），`resolved`/`trend` 作用在最近一次作答行，`bookmarked` 为题下任一收藏行；`score_trend` 为流水重放的派生值（列已退，D9-C1）；422（trend/resolved/bookmarked 非闭集）；503 |
| `PATCH /learn/attempts/{attempt_id}` | 错题本人工位白名单 `{bookmarked,resolved}`（extra 422）→ 作答行；`is_correct/method/user_answer` 不在白名单（判分结果不可手改）；404；422（空体） |

- 投影序列的取材页窗三级回落：知识点自带 `source_ref` → 来源锚点页 → 所属章页窗，命中层级在
  `window_source ∈ point|anchor|chapter|''` 标注（整章呈现由该字段与前端区分）。
- 投影序列每行的**归本位**＝该行所属的书：书目层（`plane='book'`）行由 `book_ref` 列直接给定（ADR 0030 D2）；
  投影仍按 **`anchors[].ref_id` ∪ `source_ref.ref_id`** 派生 `book_ref`／`book_refs` 供工作台按书切序列
  （读时派生、零写入；课程层回落时同一派生同样可用）。工作台按书切序列只读这一枚（REQ-144 T4 口径不变）。
  **两平面推论**：书目层内同一个物在两本书里是**两行**（各书目录独立、互不改写），按书取只列该书那行；
  课程层（`plane='course'`）的课程脉络行才可能被多本覆盖，那层只供知识探索读，不进学习面。
- 现网腿按书目层 `book_ref` 直读；书目层为空时回落课程层（同一投影函数，行为不变）。
- **`owner` 不出契约面**：`qe_learning`／`qe_attempt` 的 `owner` 列（v1.0 恒 `admin`，D7）只承载
  唯一键前缀与多用户扩展位，本域任何端点都不收、不回显；启用多用户时由服务端注入，契约零改动。

> **v1.0 表族定档在本域的落地结果（2026-10-21 用户裁决「A 全批同改」）**——正本＝
> [ADR 0026](../adr/0026-v1-root-table-family-freeze.md) 与 [REQ-137 壳](../history/plans/2026-10/2026-10-21-v1-root-table-family-freeze.md) W4。
>
> - **整族退役 12 枚**（表退即端点退，请求一律 404）：候选池族五枚
>   `GET|POST /learn/kp-details`、`POST /learn/kp-details/{detail_id}/confirm`、`…/reject`、`…/like`；
>   单元树族四枚 `GET /learn/courses/{course_id}/units`、`PUT …/syllabus`、
>   `GET|PATCH /learn/units/{unit_id}`；编译族三枚 `POST …/compile/propose`、`POST …/compile/start`、
>   `GET …/compile`。
> - **新增 2 枚**：`POST /learn/knowledge-points`（主表 point 行的唯一产面，接住候选池 `…/confirm`
>   退役后的提升腿；Axiom-Flow 同步腿复用本端点，`from_detail_id` 承载幂等锚）与
>   `GET /learn/knowledge-points/{kp_id}/narrative`（按 `narrative_ref` 的读文件腿）。
> - **路径参数改名即语义**：`{learn_course_id}`／`{course_ref}` 统一为 `{course_id}`，恒等于共享
>   `qed_course.course_id`（守护把占位符归一为 `{}`，故总表行数变化只来自退役与新增）。
> - **两条改判留痕**：① 编译链退役抽掉了 ARCH-027 主链行 S2／S4 判据的承载物，改判属用户裁决，
>   三条选法与登记见[REQ-137 壳「遗留与移交」第 7 项](../history/plans/2026-10/2026-10-21-v1-root-table-family-freeze.md)；
>   ② `POST /learn/annotations/generate` 条级腿的落点由候选池改主表 `angles`，扩了 ADR 0026 D6
>   负面清单的边界，已由 D10 记录。
> - **重启红线（本批已解除）**：本节与端点总表落地后、库内三张 `qe_*` 表按新结构重建完成前 **8900 不得重启**——
>   懒建表会建出空新表而现网数据留在旧名表。2026-10-22 REQ-137 W1 窗口已按「停机先于动库 → 核验先于重启」
>   完成 `qed_test` 的零迁移重建与 8900／8903 切换（12 项出口判据全绿、只读冒烟 15 枚 GET 全 200 且四枚退役路径全 404），
>   **红线解除**；生产 `qed` 的首次建表仍属人工窗口，命令原文与核验判据见[归档壳](../history/plans/2026-10/2026-10-21-v1-root-table-family-freeze.md) W6 与「遗留与移交」第 5 条 B 段。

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
| `UPSTREAM_NOT_IMPLEMENTED` | 404 | 8900 | 手工维护端点 8901 尚未实现（REQ-059 承接中） | 提示升级/走规划路径 |

## 退役与过渡

处置策略按 [cross-project-contracts §10](../design/cross-project-contracts.md)：退役＝直接删除
（请求返回 404/405，不保留 410 壳）；过渡面随存量消费面退役删除。过程细节可自
`docs/history/` 计划壳与 Git 历史追溯。

### 已删除（请求返回 404/405）

| 旧端点面 | 后继 |
| --- | --- |
| `/books/{book_id}/decide·retry·complete·reject·supersede`（POST，旧八态下载机） | 下载生命周期 `start/fail/verify/cancel` + 五阶段编排内部 `mark_owned`（QED-060）；候选→决定由采纳端点 `POST /courses/{id}/knowledge` 建 decided 行；退役写入面待 REQ-079（QED-Tracker） |
| `/config/llm-status`（GET） | 启动自检 + `GET /config/keys`（可达性不再按需探测） |
| `/resources` 清单/详情/预览/状态机族、`/tasks/catalog/evaluate`、`/tasks/books/download` | qt_resources 退役（QED-030），五层模型端点承接 |
| 三表语义 API 族 | QED-031 知识层次重构退役（历史契约原文自 Git 历史查阅） |
| `/domains/{domain_id}/explore`、`/domains/{domain_id}/confirm-name`（POST） | 领域探索与名称确认由 ExploreFlowModal（`/explore-sessions` 通道）承接 || `/learn` 三族 12 枚（2026-10-21，ADR 0026 D1/D2/D3/D10）：编译族 `POST /learn/courses/{course_id}/compile/propose`、`POST …/compile/start`、`GET …/compile`；单元树族 `GET /learn/courses/{course_id}/units`、`PUT …/syllabus`、`GET|PATCH /learn/units/{unit_id}`；候选池族 `GET|POST /learn/kp-details`、`POST /learn/kp-details/{detail_id}/confirm`、`…/reject`、`…/like` | 推进序列与勾选＝知识点投影行 × `qe_learning` kp 行（`GET /learn/courses/{course_id}/knowledge-points` 的 `sequence`、`…/progress`）；主表 point 行产面＝`POST /learn/knowledge-points`；到期队列＝`qe_attempt` 流水重放（`GET /learn/review/due`）；注解条级腿落点＝主表 `angles`（`POST /learn/annotations/generate`） |


### 过渡面（在册，状态=过渡）

| 端点/入参 | 替代 | 处置 |
| --- | --- | --- |
| `GET/PUT /books/{book_id}/pages/{page_no}/blocks/{block_index}/review` | `PUT …/edit` + `GET …/edits`（8902 原生形状） | 8900 门面兼容旧前端契约；存量消费面迁完后删除 |
| `GET /monitor/qwen`、`GET /monitor/mineru` | `GET /monitor/{slot}`（text/vision） | 别名兼容期，前端切槽位探针后删除 |
| 槽位旧名 `qwen`/`mineru`（`/models/{name}/*`、`/monitor/{slot}`、select） | `text`/`vision` | 别名解析保留，消费方迁移后删除 |

## 强制规则

- 配置域端点（health / models / keys / database）任何时刻都必须可用（离线自启动）：缺 `.env`
  或 key/密码为空时按未配置降级，不报错。
- 数据域/服务域在 8901/8902 离线时返回 503/409 等明确语义，**不影响配置域端点**。
- 密钥值（API key、数据库密码）不得出现在任何响应体、日志或异常信息中（含启动自检日志）。
- 子项目不依赖本中心获取 key；中心接口变更不影响子项目启动与降级运行。
- CORS 白名单按全局端口规划（ADR 0002）：允许 8900（配置中心自身）、8901（QED-Tracker）、
  8902（Axiom-Flow）、8903（前端）及 8000（Axiom-Flow 迁移前兼容）的 127.0.0.1/localhost
  来源；白名单外来源拒绝预检（400）。子项目 CORS 收窄为后续可选请求（ADR 0007 决定 6）。

## 验证

- `tests/contract/test_api_endpoint_inventory.py`：端点总表 ↔ FastAPI `app.routes` 双向一致
  （本文件增删端点必须同步总表，否则契约门禁红）。
- `pytest tests -q` 全绿；`ruff check backend tests` 无错误。
- uvicorn 启动后：配置域四接口均返回 200；启动日志含 LLM 启动自检与 MySQL 快照信息；
  `/config/llm-status` 返回 404（已退役）；`/config/database` 返回启动快照
  （`reachable`/`reason` 与启动时一致，不按需探测）。
- 8901 在线时 `/catalogs/math-qe` 返回真实数据；8901 离线时返回 503 且配置域
  不受影响（独立性铁律）。
- LLM 网关 api/local 模式真实冒烟（`/llm/test/text` ok=true、`qed_llm_calls` 落库）。
- 供应商 key 真实可用性以各服务实际调用为准（glm 曾返 429 余额不足，属账户状态，
  不影响中心降级运行）。
