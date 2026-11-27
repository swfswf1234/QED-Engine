# 共享可信术语检索（implementation-shared-definition-retrieval）

状态：Accepted
任务类型：B
最后更新：2026-11-27
关联 ADR：ADR 0007（前端单入口）、ADR 0039（demo 门）、ADR 0036（任务身份）；不改变已有服务边界
关联设计：[REQ-194 W19](2026-09-23-local-model-stability-round.md)、[API 契约](../architecture/api-contracts.md)
关联 Tracker：`docs/trackers/todo.md` REQ-175（父任务：REQ-194）
归档判定：Retain（保留接口、安全边界与实测依据）

## 目标与成功标准

本行为 REQ-194 下的普通任务：把可信原页的术语定义与描述转成可追溯证据，作为 8900 的确定性共享能力供两个子项目调用；检索本身零模型，不产生伪造定义。成功标准唯一正本见任务台账 REQ-175 行。本行不扩大父任务 REQ-194、长期任务 REQ-100 或 REQ-174 的冻结判据。

## 范围与非目标

首版为 8900 进程内服务与 `POST /api/v1/retrieval/definitions`，先确定性取证再进入既有生成。HTTP 是交付接口，function calling 是可选调用策略，MCP 是未来外部消费者的协议适配；首版均不引入，不改 `supports_tools=False`。

根服务代码只改根仓库；Tracker 最小生产接线由本会话在独立 QED-087 计划内执行，到 demo 门后暂停人工验收，不由根壳代为宣布子仓任务完成。不写运行数据库、不读写 dataset、不更改模型默认及 600s、不起第五服务。教材候选核验仍归 Tracker，不以定义检索取代 OpenLibrary/InternetArchive 的书目事实核验。

## 前置条件

- 2026-11-17 用户明确要求「事项1：做之前说的检索工具」，沿已讨论的 W19 HTTP 首版实施；下列限额是可验证的初版实现选择，不声称旧轮全部待裁项已获批准。
- 先登记本壳与台账，再同步端点文档/模块映射和测试、实现；保留工作区其他会话改动。
- 默认测试必须用模拟传输，无公网、密钥、模型、业务库；真实联网另作受控验收。
- 多工作项 B 壳与 Tracker QED-087 的 W1 组成同一个最小 demo；人工验收前不扩源、不进入双模型评测。

## 接口与证据契约

请求：`terms` 为 1～8 个非空术语（每个不超过 120 字符），`domain` 为可选消歧背景（不超过 120 字符），`language` 为 `zh` 或 `en`，`limit` 为每词证据上限 1～3。拒绝未知字段，不收任意 URL、路径、代理或密钥。中英文别名是服务端登记，不让模型造 URL。

响应含 `status`、`results`、`elapsed_ms`、`cache_hit`。每词返回原 `term`、`status`（`ok/partial/no_evidence/unavailable`）、`evidence`、`reasons`、`cache_hit`；`ok` 表示所有本次实际尝试的来源正常且有证据，不表示学术结论绝对正确或覆盖所有信源。已有证据但另一尝试失败为 partial；无证据且请求均成功/未登记为 no_evidence；无证据且网络或解析失败为 unavailable。整批按同一规则聚合，缺词不隐藏。

证据含稳定 `source_id`、`title`、`url`（规范原页）、`institution`、`source_type`、`excerpt`（原文短引，不翻译）、`locator`、实际 `language`、`fetched_at`、`revision`、`content_sha256`、`license`（不明为 unknown）、`matched_term`。不输出臆造可信度小数，不合成统一定义；页面只是非指令性材料，调用方应继续沿用不可信 reference 包裹。

### W1 有界黄金路径

- Wikipedia：按语言调用官方 MediaWiki API，精确标题、重定向解析、正文导言与修订号；拒绝消歧页，不把搜索摘要当引文。先不做模糊搜索，无准确页就明确无证据。
- 高校：Stanford Encyclopedia of Philosophy 已核验的图灵机原页，服务端固定索引接受「图灵机 / Turing machine(s)」，取正文导言而非导航，保留英文不冒称中文原文。域限制为计算机科学/理论计算机/数学及对应英文；不匹配的域不套用此索引。
- 首个演示目标：图灵机（中英文别名）→真实高校原页→带锚点与 hash 的证据响应；同时展示维基不可达与未知词的降级。这只是种子覆盖，不宣称任意数学/计算机术语均能命中。
- 已核验来源：https://plato.stanford.edu/entries/turing-machine/ 。该页具有定义正文；MIT 课程目录只能证明课程内容，不能混充任意术语定义。

### 网络与资源边界

HTTPS、443、精确主机/路径白名单，拒绝 URL 用户信息、非公网 IP、环回/私网/link-local/metadata。DNS 解析出的地址必须全部为公网；实际连接固定到其中已验证的 IP，以原域名作 Host/SNI 和证书验证，消除先校验再二次 DNS 的重绑定空隙。W1 不跟随 HTTP 重定向（MediaWiki 的词条重定向在可信 JSON 内处理）；不启用系统代理，不关闭 TLS。出网失败如实返回，不借工具代抓后伪装成本机服务成功。

每批总 deadline 10s（包含 DNS/读体），最多 8 次 HTTP 尝试（包括失败），并发最多 2；每响应线上与解码后正文均不超过 1MiB，拒绝压缩传输避免解压膨胀；摘录≤1200字符、整批≤16000字符。W1 不重试：429/503 只记录状态，不在 Retry-After 前再次打源。进程内 LRU 缓存最多 1000 项，正结果 24h、无证据/失败 5min；键含规范化术语、domain、language、limit、源策略版本，无新表。服务重启丢缓存属于预期。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 demo 门 | 一条真实定义请求从 HTTP 到原页摘录；安全/降级/缓存离线测试，真实环境记录请求回执；Tracker 假 LLM 端到端接线；到门暂停人工验收 | 已实现，待人工验收 |
| W2 覆盖扩展 | demo 验收后再补 Wikipedia 搜索与消歧、高校/专业术语索引；不以主机可信替代正文相关性 | 待 demo 验收 |
| W3 消费与收口 | 根侧契约/模块映射同步，向子项目提供调用与降级说明；Tracker 接线在 QED-087 独立验收，根侧完整门禁与独立审查 | 待 demo 验收 |

## 过程与证据

- 2026-11-17 定级：新增共享接口涉及 architecture，按大修改立 B 壳，与 prompt/模型实验 C 壳 REQ-176 分开关闭；不新立主线。
- 2026-11-17 来源盘点：Tracker orchestration/fetchers 有维基/MIT/清华材料抓取，但主要是课程体系取材，生产 DomainPipeline 未自动注入；书目核验另有真实生产网络链，不能说生产全无检索。
- 2026-11-17 本机直连探针：维基 summary 请求 12.011894s 超时、HTTP000；MIT 数学课程目录 HTTP200、5.274884s。仅是可达性，不是正文质量评分。网页读取工具取得 Stanford 图灵机定义，但不代表本机 Python 传输已验证。
- 2026-11-25 用户明确授权本会话操作和修改 QED-Tracker 代码；按跨项目规则的本次例外执行，Tracker 侧以 QED-087 独立承载，不修改长期协作标准、不改 QED-086 冻结判据。
- 2026-11-25 传输修复：真实探测发现 `httpcore.AsyncConnectionPool.request()` 会预消费并关闭响应流，导致再次读流报错；先以假连接池回归测试复现，再改用 `handle_async_request(httpcore.Request(...))` 保留未消费流， Streaming 读取、限额与取消语义由本服务控制。
- 2026-11-25 W1 真实 HTTP demo：临时 127.0.0.1 检索应用（非运行中的 8900）对「图灵机」返回 Stanford 原页证据，`status=partial`、首次 `elapsed_ms=4453`、第二次缓存 `elapsed_ms=0/cache_hit=true`；来源 `stanford-turing-machine`、URL `https://plato.stanford.edu/entries/turing-machine/`、定位 `#article`、SHA256 `a43c593b710ba01e08900ee7adb5170fc6b3bec065061c8ececd049b4718ab63`。Tracker dry-run 用假 LLM 完成 domain/courses 两步，同一证据 hash 进入四次生成请求。
- 2026-11-25 网络限制：Wikipedia 的中英文 DNS 均混入私网地址，按“全部解析地址必须公网”的策略拒绝；IPv4-only 与可信 DoH 直连探测亦未打通。未关闭 TLS、未启用代理、未用网页工具代抓冒充本机服务成功。
- 2026-11-25 W1 验证：根 retrieval `25 passed`、Tracker 定向 `83 passed`；根新文件 ruff format 与 lint 通过。运行中的 8900 尚未重启；检索连接池公开关闭与应用 shutdown 清理、Tracker 后台跨任务交接仍留待验收后处理。
- 2026-11-27 身份迁移（ADR 0036）：FEAT-003 → REQ-194；REQ-175 当前为普通任务，父任务 REQ-194。2026-11-17 及 2026-11-25 过程证据保留原文与旧编号。

## 验证与验收

定向 pytest 仅装载 retrieval 路由到独立 FastAPI 测试应用，避免导入生产 main 的启动数据库/API 探针；transport、DNS、时钟均可注入测试。覆盖参数边界、精确来源、消歧/缺证、HTTP失败、正文/请求限额、timeout、缓存分离、私网/DNS重绑定与TLS原域名、重定向拒绝。端点正文与总表、code-map 与模块头部随步同步。

真实检索与生成质量由 REQ-176 独立记录；本服务零 LLM。最终门禁仍依开发指南：完整 backend pytest、文档契约、ruff；既有全API收集隔离阻断未解决前不称全绿。

## 回滚

尚未部署前只保留定点差异；如需撤回本轮代码，按本轮文件与 diff 人工批准，不能恢复整棵工作区。无库/数据迁移，无子仓回滚。实验临时进程只关闭本轮启动的实例，不重启其他服务以掩盖失败。

## 关闭与归档

以 REQ-175 固定判据验收，demo 通过不等于整行关闭。归档保留接口、真实回执及安全证据，移动/删除须用户明确授权；不自动提交，不把子项目接线未做写成已完成。
