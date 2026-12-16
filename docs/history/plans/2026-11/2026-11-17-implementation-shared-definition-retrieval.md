# 共享可信术语检索（implementation-shared-definition-retrieval）

<!-- HIST-SUMMARY
任务ID：REQ-175
主题：共享可信术语检索（确定性 HTTP 取证、有界 HTTPS、证据/缓存/预算）
结论：Achieved
关闭日期：2026-12-15
承接文档：api-contracts.md、code-map.md
-->

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-15
关联 ADR：ADR 0007（前端单入口）、ADR 0039（demo 门）、ADR 0036（任务身份）；不改变已有服务边界
关联设计：[REQ-194 W19](../../../plans/2026-09-23-local-model-stability-round.md)、[API 契约](../../../architecture/api-contracts.md)
关联 Tracker：`docs/trackers/completed.md` REQ-175（父任务：REQ-195）
归档判定：Retain（保留接口、安全边界与实测依据）

## 目标与成功标准

本行为 REQ-195「模型能力四路」中的**检索**一路：把可信原页的术语定义与描述转成可追溯证据，作为 8900 的确定性共享能力供两个子项目调用；检索本身零模型，不产生伪造定义。成功标准唯一正本见任务台账 REQ-175 行。本行不扩大父任务 REQ-195、长期任务 REQ-100 或 REQ-174 的冻结判据。

**2026-12-03 父任务改挂**：用户裁决把 REQ-195 重写为「检索／梳理／翻译／解析四能力管理」，本行作为其中的检索子任务，父任务由 REQ-194 改挂 REQ-195；**S1~S5 一字未动**，W1 已实现、demo 待验收的状态保留。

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
| W1 demo 门 | 一条真实定义请求从 HTTP 到原页摘录；安全/降级/缓存离线测试，真实环境记录请求回执；Tracker 假 LLM 端到端接线；到门暂停人工验收 | 已实现并完成真机取证；人工验收于 2026-12-15 闭合 |
| W2 覆盖扩展 | demo 验收后再补 Wikipedia 搜索与消歧、高校/专业术语索引；不以主机可信替代正文相关性 | 扩展已由后续轮次实现并验收（REQ-211/213），本行不重复承载 |
| W3 消费与收口 | 根侧契约/模块映射同步，向子项目提供调用与降级说明；Tracker 接线在 QED-087 独立验收，根侧完整门禁与独立审查 | 达成；契约与模块映射已同步，门禁与独立审查见过程与证据 |
| W4 领域命名与定义检索 | domain_explore 链路新增命名检索前置步（2026-12-09 设计草案见下）：先按白名单来源检索领域准确命名与定义，候选交用户确认后再提交探索任务；零 LLM、零新表、零任意 URL | 设计草案移交 REQ-214/215/216 新逻辑滚动推进；不构成本行 S 判据 |

### W4 领域命名与定义检索链路设计（2026-12-09 草案）

**缺陷确认**（2026-12-09 通读 `api/domain_explore.py`）：domain_explore 链路
`POST /domains → 8901 domain_explore 任务 → LLM 生成 name/description/scope/classic_tracks
→ raw/{id}/domains.json → 置「已生成」` 全链路**无任何检索步骤**；8901 侧 `math-advanced`
的名称/描述/范围均为 LLM 生成物。现有 `POST /api/v1/retrieval/definitions` 是独立端点
（零 LLM、零 DB），未被 domain_explore 调用；`ZH_TO_EN_TERMS` 只覆盖数学术语。

**命名口径发现**（实测）：「数学（高等数学）域」把学科与课程混同——中文维基「高等数学」
条目定义为课程层级（「大学非数学专业的本科生所修习的数学」），非独立学科；学科层级应对应
GB/T 13745「数学」与教育部目录「数学类」。「计算机」在中文维基重定向到歧义页「計算機」，
准确标题应为「计算机科学」（服务已有歧义页拒绝逻辑，链路须用准确标题检索）。

**来源清单（2026-12-09 用户拍板：本轮仅新增 Wikidata + arXiv category taxonomy）**：

| 来源 | 实测（经代理 127.0.0.1:7897） | 裁决 |
| --- | --- | --- |
| Wikidata（www.wikidata.org） | 200，0.6–1.1s；Q395 數學「利用符號語言研究數量、結構、變化以及空間等概念的學科」、Q21198 計算機科學「研究信息和計算的理論基礎」，中英标签+描述齐全；搜索「高等数学」命中 Q4464 advanced mathematics | **本轮新增** |
| arXiv category taxonomy（arxiv.org/category_taxonomy） | 200，约 5–6s；`math.*` 33 类 + `cs.*` 39 类全量可解析，每类一行英文命名与范围 | **本轮新增** |
| GB/T 13745-2009（openstd.samr.gov.cn 检索页） | 200，11.1–12.1s 贴线；命中现行版；全文详情页本轮未取证 | 暂缓：人工核实后再登记 |
| 教育部学科专业目录（moe.gov.cn） | 首页 200/0.2s；站内搜索与目录发布页 403 | 暂缓：固定入口待人工确认 |
| 中文维基 / 英文维基 | 200，0.7–1.2s / 5.4–5.9s；精确标题与 search 均可用 | 已登记渠道，沿用 |
| OpenAlex topics | 200，2.2s；论文派生主题非学科定义 | 仅辅助，不用于命名/定义 |
| Encyclopedia of Mathematics | 502 | 维持登记待用 |
| 术语在线（termonline.cn） | 200 但为 SPA 空壳 | 维持「登记不启用」 |
| ACM CCS / Britannica / zbMATH | 403 | 排除 |
| MSC2020（msc2020.org） | 200 但仅指向页，无可机读分类表 | 不纳入 |

**链路设计**：`未开始 → [命名检索] → 已生成（候选命名+定义+来源）→ 待确认（用户拍板命名）
→ 探索中（携确认名提交 8901 任务）→ 待确认（courses）→ 已完成`。检索复用
`SecureHttpsFetcher` 与 host 白名单机制，各源按固定 URL 模板取数；候选形状
`{name_zh, name_en, definition, source_url, source_version}`；缺证时降级为「仅候选、
无权威定义」如实展示。新增 host `www.wikidata.org`、`arxiv.org` 实现时逐项评审入白名单；
零新表（候选可落 `raw/{id}/` 既有目录形态）、零任意 URL、默认测试全 mock。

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
- **2026-12-03 父任务改挂（用户裁决）**：REQ-195 重写为四能力管理后，本行父任务由 REQ-194 改挂 REQ-195，充当「检索」子任务。S1~S5 一字未动，W1 已实现/demo 待验收状态保留；同日新登 REQ-203（梳理）、REQ-204（翻译）、REQ-205（解析）三枚同父兄弟任务。
- **2026-12-02 前置探索（无 VPN 条件）**：按用户令做「探索任务、不做过多限制」，产出一份探索报告
  （`tmp/tool/trusted-retrieval/EXPLORATION.md`，一次性探索产物不入 docs），四条结论直接改变 W1/W2 的取源假设：
  ① **Wikipedia 在本机不可用**——中英文 DNS 均返回 `2001::1`／`31.13.x.x` 非公网地址，现实现的
  「全解析地址必须公网」拒绝是正确行为，但意味着 W1 把维基当主力来源的假设不成立；
  ② **MathWorld（200/10.8s）、nLab（200/3.6s）、SEP（200/9.8s）三源稳定可用**，arXiv 时通时断（只能作延伸阅读），
  中国大百科检索 404、术语在线参数未探明、Encyclopedia of Math 502——中文权威在线源**当前无一打通**；
  ③ **检索必须分两阶段**（先发现原页、再取证正文）：混在一起实测会把 `Boundedly Compact Space`、
  `relatively compact proposition` 类子概念与无关条目当定义证据，已固化为四级判据
  （标题即术语／正文共现／定义线索／本地成词）；另记录四个实测坑：站点标题后缀污染匹配、
  同分候选按字典序选错页、HTML 实体未解码污染引文、本地命中目录页；
  ④ **MCP 技术上跑通但不建议现在做**：`mcp==2.3.0` 的 streamable-http 端到端验证通过
  （握手→列工具→调工具→回证据），stdio 传输被沙箱拒绝（`WinError 5` 子进程管道），
  且 v2 API 改名破坏性大；消费方本就是 HTTP 客户端，上 MCP 只增故障点，维持 W19 既有判断。
  同批生成**本地可信资源清单**（教材 17 册／论文 4 篇／已解析 9 册 3081 页 2554 枚知识点），
  并暴露覆盖缺口：线代 3 册与概率 3 册**全部未解析**，本地兜底当前只对数学分析有效；本地全量扫描
  约 240ms/词，无需预建索引。产物在 `tmp/tool/trusted-retrieval/`（一次性探索件，未改生产代码）；
  基线 `pytest tests/test_retrieval.py` **25 passed**，零库写、零数据根写、零 git。
  **待用户裁决**：来源组合是否由「Wikipedia + SEP」改为「MathWorld + nLab + SEP + 本地 T4」，
  以及 W2 扩源是否优先攻「术语在线」。
- **2026-12-02 用户裁决（四轮探索后定稿）**：① 渠道册定稿为「中文维基 / MathWorld /
  PlanetMath / nLab / 术语在线」五条登记在册，**本地数据根不计入**（那是整理过后的成果，
  探索阶段不可用）；② 术语在线降级可接受（需登录，登记不启用）；③ 课程官网取证收敛可接受，
  `university_basis` 落 `courses.json`；④ 12s 硬截止 + 按腿短路可接受，**但必须确保能检索到
  足够信息**；⑤ 高校源登记为「已验证，待接入」；⑥ 腿预算 2.5/4.0/2.5/3.0s 可，但不要太严格，
  守住 12s 总耗时即可。
- **2026-12-02 第一步实现（W1 扩源）**：渠道定稿与实测依据见 `tmp/tool/trusted-retrieval/`
  （`CHANNELS.md`、`source-channels.json`、`SUMMARY.md`，一次性探索件不入 docs）。代码改动三处：
  ① `config.py` 加 `qed_http_proxy`（默认空=直连；只接受 `scheme://host:port`，拒绝用户信息/
  路径/查询/非 http(s)）；② `services/retrieval.py` 扩为五源分层取证（腿序：中文权威→英文权威
  →中文补充→英文补充，默认 `limit=3`，12s 硬截止，每词 12 次尝试），新增证据字段
  `granularity/via_proxy/evidence_role/term_normalized/authority_code`，传输层分「直连公网校验」
  与「代理出网」两条路径；③ `api/main.py` 由配置中心注入代理。
- **2026-12-02 实现期发现并修复的四个真实缺陷**（均由真机验收或新测试暴露，非推测）：
  ① **URL 非 ASCII**：中文术语直接拼进 URL 被 httpcore 拒绝（`url strings may not include
  unicode characters`），单元测试用假 fetcher 绕过了它，只有真机验收才暴露；已加 `_ascii_url`。
  ② **英文源用中文术语查**：`_jobs_for` 未做中英映射，导致 MathWorld/PlanetMath/nLab 全部
  404/title_mismatch，每词只剩 1 条中文证据；已加服务端登记表 `ZH_TO_EN_TERMS`（未登记不派
  英文源，遵循「不猜不模糊」）。
  ③ **nLab 锚点正则写错**：`</[h23]>` 是单字符类，永远匹配不到 `</h2>`，探针里是对的
  （`</h[23]>`），移植到生产时写错；已修正并由 `test_nlab_uses_heading_anchor_not_first_paragraph` 锁定。
  ④ **404 被当成源失败**：源「没有这个词条」被判为 `unavailable`（网络失败），语义错误；
  已改为 404/410/`missing_page`/`title_mismatch`/`no_anchor` 归 `no_evidence`。
- **2026-12-02 真机验收（生产 `RetrievalService` + 代理，30 词）**：零 no_evidence、
  24 词拿到 3 条 / 6 词 2 条、**中文腿 30/30**、平均 3.49s、最大 5.44s、**超 12s 零个**；
  探针脚本 `tmp/tool/trusted-retrieval/_live30.py`。该结果直接兑现裁决④「要确保能检索到足够信息」。
- **2026-12-02 门禁**：`pytest tests` **1091 passed**、`tests/test_retrieval.py` 35 passed、
  `tests/test_config.py` 30 passed、`tests/contract` 142 passed、`ruff check backend tests` 全过、
  改动文件 `ruff format --check` 全过。零库写、零数据根写、零 git 操作、未改子项目代码。
- **2026-12-09 领域命名来源调查（W4 设计草案）**：三轮探针落 `tmp/retrieval-test/domain-sources-probe{,2,3}.py`
  与 `domain-sources-result{,2,3}.json`（经代理；验收后按规范清理）：14 个候选源可达性/时延、
  可达源正文质量抽取（维基导言、Wikidata 标签描述、GB/T 检索命中、arXiv 72 类）、GB/T 详情页与
  MOE 入口补测（详情页未取证、MOE 候选页 403）。确认 domain_explore 链路全程无检索步、「高等数学」
  为课程层级命名、「计算机」须按「计算机科学」检索。**用户拍板**：W4 承载于本壳（不新立台账行、
  不占新执行槽）；来源清单本轮仅新增 Wikidata + arXiv category taxonomy，GB/T 13745 与 MOE 目录
  留待人工核实后再议。设计草案原拟独立壳，按拍板折入本壳「工作项」节。
- **2026-12-15 收尾（用户裁决「现在可以更改状态……确认我们已完成……如果都OK了那么就收口，新的逻辑已经在做了并会按照新的逻辑梳理」）**：本行按 REQ-175 冻结 S1–S5 逐条核对，取 Achieved 收尾；S 列零改写。
  - S1 达成＝2026-11-25 图灵机请求取得 Stanford 原页定义、URL `https://plato.stanford.edu/entries/turing-machine/`、定位 `#article` 与 SHA256 `a43c593b710ba01e08900ee7adb5170fc6b3bec065061c8ececd049b4718ab63`，同时保留维基不可达与未知词降级回执；2026-12-02 生产服务经代理完成 30 词真机跑（零 `no_evidence`、中文腿 30/30、平均 3.49s、最大 5.44s、超 12s 零个）。历史上扩源先于收尾验收的程序倒挂如实保留，人工验收以本轮用户明确裁决闭合，不改写历史时间线。
  - S2 达成＝`SecureHttpsFetcher` 固定 HTTPS 443、精确主机/路径白名单、全公网 DNS 结果校验后固定 IP、原域名 Host/SNI 与证书校验、不跟随重定向、拒绝压缩与超限正文；代理路径只由配置中心 `qed_http_proxy` 注入，请求侧不接受 URL/代理/密钥。定向 `tests/test_retrieval.py` 现跑 **57 passed**，默认测试零公网、零模型、零业务库。
  - S3 达成＝词级 `ok/partial/no_evidence/unavailable` 与 `reasons/cache_hit`、顶层 `elapsed_ms/cache_hit` 可复核；请求尝试、四腿预算、并发、摘录与整批 token 预算均有代码常量和回归用例；无任意 URL 输入、无新表。
  - S4 达成＝`api-contracts.md` §⑤、`code-map.md` 与模块头同步为 Current；现跑 `ruff check backend tests` 全绿，全量 `pytest tests` 与 `pytest tests/contract` 的既有 4 条 baseline 失败均与检索无关（StatusBadge 过程编号、code-map 未映射模块、0039 ADR 失效链接、两份 REQ-192 计划未镜像 todo），本行未引入新失败；独立审查记录落本条。
   - S5 达成＝根侧检索服务与路由只改根仓库，子仓调用/降级边界已在 `api-contracts.md` §⑤ 与 QED-087 独立计划写明；QED-087 的对方剩余验收不写为本行关闭前置。
   - W4 新逻辑移交＝领域命名检索草案由 REQ-214（需求与输入输出规范）、REQ-215（来源与评估库）、REQ-216（滚动优化轮）按新逻辑继续推进；W4 不在 REQ-175 冻结 S 判据内，不以未完成 W4 把本行判为 Partial。
   - **独立审查记录（2026-12-15）**＝独立 subagent 只读复核 REQ-175 根本目的、冻结 S1–S5、后续演进与 W4 归属，结论「可收口 Achieved，S1–S5 均达成，无阻断缺口」。复核确认端点（api/retrieval.py:12-17）、请求限制与证据字段（services/retrieval.py:301-343）、四态与缓存预算（同文件 :346-359、:1426-1452）、安全边界（:881-1014）、默认测试假 transport（tests/test_retrieval.py:56-66、329-352、424-461）及 QED-087 本地收口不构成本行前置。复核发现两项后续轮遗留口径漂移——生产默认 `deadline_seconds=120s`（services/retrieval.py:1390）与契约 12s 不一致、2026-12-10 停派四源但 API 契约仍写五源——均归 REQ-214/215/216 处理，不反判本行 Achieved。复核全程未写文件、未跑测试、未执行任何 git（含子仓），符合独立审查边界。

## 验证与验收

定向 pytest 仅装载 retrieval 路由到独立 FastAPI 测试应用，避免导入生产 main 的启动数据库/API 探针；transport、DNS、时钟均可注入测试。覆盖参数边界、精确来源、消歧/缺证、HTTP失败、正文/请求限额、timeout、缓存分离、私网/DNS重绑定与TLS原域名、重定向拒绝。端点正文与总表、code-map 与模块头部随步同步。

真实检索与生成质量由 REQ-176 独立记录；本服务零 LLM。最终门禁依开发指南执行完整 backend pytest、文档契约与 ruff，实测读数见「过程与证据」2026-12-15 条；既有 4 条与检索无关的 baseline 失败不冒充全绿，也不构成本行新增失败。

## 回滚

尚未部署前只保留定点差异；如需撤回本轮代码，按本轮文件与 diff 人工批准，不能恢复整棵工作区。无库/数据迁移，无子仓回滚。实验临时进程只关闭本轮启动的实例，不重启其他服务以掩盖失败。

## 关闭与归档

以 REQ-175 固定判据验收，2026-12-15 按 Achieved 收尾；demo 通过本身不等于整行关闭。归档判定 Retain，壳移入 `docs/history/plans/2026-11/`，保留接口、真实回执及安全证据；不自动提交，不把子项目接线未做写成已完成。
