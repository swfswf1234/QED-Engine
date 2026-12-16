<!-- HIST-SUMMARY
任务ID：REQ-210
主题：检索结果评分与检索优化（评分框架、探索流程、来源裁决）
结论：Achieved
关闭日期：2026-12-14
承接文档：docs/plans/2026-12-14-retrieval-sources-and-evaluation-library.md（文档一）、docs/plans/2026-12-14-retrieval-optimization-rounds.md（文档二）
-->

# 检索结果评分与检索优化（retrieval-scoring-and-optimization）

状态：Achieved
关闭结果：Achieved
任务类型：C
最后更新：2026-12-14
关联 ADR：ADR 0039（demo 门与证据）、ADR 0036（任务身份）
关联设计：[检索来源整理与评估库](../../../plans/2026-12-14-retrieval-sources-and-evaluation-library.md)（文档一，承接评分框架与来源裁决）、[检索评分优化演进轮](../../../plans/2026-12-14-retrieval-optimization-rounds.md)（文档二，承接优化过程）、[检索需求与输入输出规范](../../../plans/2026-12-14-retrieval-requirements-and-io-spec.md)（文档三）
关联 Tracker：`docs/trackers/todo.md` REQ-210（已于 2026-12-14 关闭，归 QED-Tracker QED-090 长期任务）
归档判定：Retain（保留评分口径、来源裁决与探索流程）

> **关闭说明（2026-12-14，用户裁决）**：用户裁决「REQ-210 应该结束因为可以归为 QED-090 下」。本壳的三块内容已分别并入检索线三份文档：**评分框架**并入文档一（评估库的过关判据与评分口径）、**探索流程**并入文档一与文档二、**来源裁决**并入文档一（来源清单与七档阶梯）。故按「移交型」关闭为 **Achieved**。本壳正文按 ADR 0029 L5 保留原文，不改写历史裁决记录。

## 目标与成功标准

本行是 REQ-195「模型能力四路」下检索支线的子任务，与 REQ-175（共享可信术语检索）共用父任务与检索主线。REQ-175 回答「如何确定性地取到证据」，本行回答「如何对检索结果评分与分析，并据此找到合适的检索来源、从检索来源取到合适的资料」。本轮核心是来源选择与取料质量；交付物为评分与分析框架、整理成文的探索流程；来源接入与检索优化实施在用户拍板后另立 B 类壳推进，本壳不抢跑实现。成功标准的唯一权威来源是任务台账 REQ-210 行。本行不扩大 REQ-175、REQ-195 与长期任务 REQ-100 的冻结判据。

## 范围与非目标

范围：① 检索结果评分维度与分析方法（来源可信度、证据质量、覆盖度、新鲜度、术语匹配度），评分可复算、不臆造置信度小数；② 探索流程整理（来源发现与裁决→命名与定义检索→结果评分与分析→检索优化→领域命名确认）；③ 本轮来源裁决的落地记录（Wikidata 与 arXiv taxonomy 纳入候选，GB/T 13745 与 MOE 标记待人工核实不接入，排除项不接入）。

非目标：不修改检索服务代码与白名单（REQ-175 职责）；不新增数据表；不接受任意 URL；默认测试不访问公网、模型与业务库；评分结果不自动接入新来源，新增来源必须用户拍板；不重定义 domain_explore 五态门面（命名检索已入其 W4 链路）。

## 前置条件

- 2026-12-09 用户裁决：本轮核心是「找到合适的检索来源＋从检索来源取到合适的资料」；来源层级本轮限 Wikidata 与 arXiv taxonomy；GB/T 13745 与 MOE 延后待人工核实；ACM CCS、Britannica、zbMATH、MSC2020 排除不接入；OpenAlex 辅助；术语在线登记不启用。
- REQ-175 W4 设计稿已评审：领域命名与定义检索是 domain_explore 链路前置步骤，候选字段 `{name_zh, name_en, definition, source_url, source_version}`，零 LLM、零新表、零任意 URL。
- 检索服务 `POST /api/v1/retrieval/definitions` 已存在（零 LLM、零数据库），白名单与资源边界以 REQ-175 壳为准。
- 默认测试使用模拟传输；真实联网另管验收并记录于本壳「过程与证据」。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 评分与分析框架 | 定义检索结果评分维度（来源可信度、证据质量、覆盖度、新鲜度、术语匹配度）与分析方法，评分可复算、不臆造置信度小数，分析产出缺口清单与优化输入 | 已收口（并入文档一评估库过关判据） |
| W2 探索流程整理 | 整理来源发现与裁决→命名与定义检索→结果评分与分析→检索优化→领域命名确认全流程成文，与 REQ-175 W4 链路一致 | 已收口（并入文档一 §三 与文档二 §二） |
| W3 来源裁决落地 | 本轮来源裁决落地记录：Wikidata 与 arXiv taxonomy 纳入候选，GB/T 13745 与 MOE 标记待人工核实，排除项不接入 | 已收口（并入文档一 §一 七档阶梯与 §二 能力矩阵） |
| W4 优化建议 | 评分驱动的来源与检索优化建议，有证据支撑；新增来源经用户拍板且零新表 | 已收口（优化过程见文档二，下一轮待办见文档二 §四） |

### 探索流程整理（W2 草案）

1. **来源发现与裁决**：按白名单发现候选检索来源（本轮 Wikidata、arXiv taxonomy），记录来源层级与可用性；GB/T 13745 与 MOE 待人工核实，排除项不接入。
2. **命名与定义检索**（REQ-175 W4 前置步骤）：domain_explore 先按白名单来源检索领域精确命名与定义，产出候选 `{name_zh, name_en, definition, source_url, source_version}`；零 LLM、零任意 URL。
3. **结果评分与分析**（本壳 W1）：对检索结果按维度评分，分析无证据与不可用原因，形成缺口清单与优化输入。
4. **检索优化**（本壳 W4）：依评分提出来源与检索优化（扩源、白名单调整、检索策略），新增来源经用户拍板。
5. **领域命名确认**：候选交用户确认（domain_explore 待确认态），确认后提交探索任务（课程），进入探索中至已完成。

### 目标源梳理与候选清单（2026-12-10 用户梳理，仅记录不接入）

用户要求优先梳理现有目标源并登记候选源用于后续优化。本节只记录，不接入任何来源；接入须用户拍板并另立 B 类壳（与「范围与非目标」一致）。

**A. 当前已接入目标源**（`backend/qed_engine/services/retrieval.py`，SOURCE_POLICY_VERSION=w2-2026-12-10）：

| 来源 | 腿 | 权威码 | 派发条件 |
| --- | --- | --- | --- |
| wikipedia-zh（中文维基） | zh-authority | A4 | 中文术语恒派发 |
| wikipedia-en（英文维基） | en-authority | A4 | 英文术语恒派发；中文术语仅当登记于 `ZH_TO_EN_WIKI_TERMS`（5 枚：数学/物理学/天文学/哲学/马克思主义哲学；高等数学明确不登记）时**追加**跨语交叉腿 |
| mathworld | en-authority | A3 | 术语命中 `ZH_TO_EN_TERMS` 数学概念映射表才派发 |
| planetmath | en-authority | A3 | 同上 |
| nlab | en-supplement | A2 | 同上 |
| stanford-turing-machine（SEP 硬编码页） | en-supplement | A2 | 术语 ∈ STANFORD_ALIASES 且领域匹配才派发 |

另：Marxists Internet Archive 在 2026-12-09 来源适配性评价中被否决，未接入。

**B. 候选源清单**（用户 2026-12-10 提供；状态以 2026-12-09 裁决为基线，新候选待评估）：

中文侧：

1. **教育部《学位授予和人才培养学科目录》＋专业目录及专业介绍**（moe.gov.cn；requests＋BeautifulSoup；整表缓存后本地解析；低频请求；必须携带目录版本号，如 2011/2022 版）。状态：2026-12-09 裁决「待人工核实不接入」（探针实测 403），维持不变。
2. **NSFC 学科申请代码**（A/B/C…层级体系；覆盖人工智能/碳中和/量子科技等前沿方向；Excel/PDF 可下载；作为学科目录的下钻补充）。状态：新候选，待评估。
3. **GB/T 13745《学科分类与代码》**（国家标准；三级分类；权威性最高但可读性差；2009 版偏旧）。用户定位：仅作分类骨架，定义文本取自学科目录/专业介绍。状态：2026-12-09 裁决「待人工核实不接入」（探针实测 11.1–12.1s），维持不变。
4. **教育部学位中心学科评估参评学科名单**（可选；用于核实某方向是否独立学科）。状态：新候选，可选。

英文侧：

5. **CIP（Classification of Instructional Programs）**（完整代码表可下载；含 Definition、Instructional Program 示例、Related Occupations；英文定义用于中文需翻译/术语映射；美国中心；前沿覆盖有限）。状态：新候选，待评估。
6. **OpenAlex Topics/Fields of Study**（免费开放 API；全量快照可下载；concepts/fields/subfields/topics 分层；pyalex＋本地 SQLite 索引；回答「新课程/新方向映射到哪些研究主题」）。状态：2026-12-09 裁决「辅助」，用户补充全量快照＋本地索引路线，待评估。
7. **arXiv Category Taxonomy**（官方分类页含描述文本，如 cs.AI/cs.LG/quant-ph；体量小；一次性抓取＋缓存；覆盖计算机/物理/数学/统计）。状态：2026-12-09 裁决「纳入候选」，用户补充取数方式（官方分类页一次性抓取＋缓存）。
8. **领域专用分类表，按需选 1–2 个**：MSC 2020（数学）、ACM CCS 2012（计算机，可下载＋SKOS）、JEL（经济）、MeSH（医学，免费 XML）、ERIC Thesaurus（教育，免费 API）。状态：**MSC 2020 与 ACM CCS 在 2026-12-09 裁决中为排除项**，用户现提「按需选 1–2」属翻案项，标记待拍板、不改写既有记录；JEL/MeSH/ERIC 为新候选，待评估。

用户原则：逐步验证、先记录后优化；任何来源接入须用户拍板、零新表、默认测试不访问公网。

## 过程与证据

- **2026-12-09**：立壳并登记台账；来源裁决定稿记录（Wikidata 与 arXiv taxonomy 纳入候选，GB/T 13745 与 MOE 延后待人工核实，ACM CCS、Britannica、zbMATH、MSC2020 排除，OpenAlex 辅助，术语在线登记不启用）；探索流程整理与评分框架设计启动。探针证据：Wikidata Q395 与 Q21198 响应 0.6–1.1 秒，arXiv taxonomy 约 72 行约 5–6 秒，GB/T 13745 约 11.1–12.1 秒、MOE 返回 403 均待人工核实；探针脚本与结果 JSON 存 tmp/retrieval-test/（保留至 W4 验收）。
- **2026-12-10**：用户拍板第二轮实现方向（五枚 en-wiki 映射、预算分层、并行取证、行为化置信度标记），实施另立 B 类壳 REQ-211 承载（docs/history/plans/2026-12/2026-12-10-retrieval-source-admission-and-budget-implementation.md，2026-12-14 已 Achieved 归档）；本壳 W3 来源裁决落地仍指文档线，不抢跑实现。
- **2026-12-10**：用户梳理目标源清单并要求登记本壳（见「目标源梳理与候选清单」节）。其中 MSC 2020 与 ACM CCS 前裁决为排除、用户现提「按需选 1–2」，属翻案项，已标记待拍板、未改写既有记录；NSFC、CIP、JEL、MeSH、ERIC、学位中心评估名单为新候选，登记为待评估。本次记录不接入任何来源。
- **2026-12-10**：用户拍板 MSC 2020 与 ACM CCS 2012 翻案成立（推翻 2026-12-09 排除裁决，改为纳入并本地下载），并拍板分类表本地化落点为 `dataset/raw/reference-taxonomies/<source>/`（顶层 `raw/` 白名单内子目录，不新增顶层条目、不立 ADR；`docs/design/dataset-conventions.md` 已同步登记该子树，见设计小修台账 BUGFIX-061）。英文侧四源整表已下载落盘并经内容校验（魔数＋结构标记，4/4 通过）：① `arxiv/arxiv_category_taxonomy_cbbfc0cc.html`（81.2 KB，源 <https://arxiv.org/category_taxonomy>）；② `msc-2020/msc2020_skos_suggestion4_ee4afa1f.ttl`（4955.8 KB，源 TIBHannover/MSC2020_SKOS，许可 CC BY-NC-SA，登记备查）；③ `acm-ccs-2012/acm_ccs2012_skos_ab090f3f.xml`（1218.3 KB，源 filpia/acm-computing_classification_system，SKOS ConceptScheme）；④ `cip/cip2020_soc2018_crosswalk_ba3d59a1.xlsx`（418.8 KB，源 nces.ed.gov/IPEDS）。CIP 仅找到 CIP2020↔SOC2018 交叉表，CIP 2020 全表未在可达 URL 取得，属部分满足、待用户定夺是否另取全表。中文侧三源（MOE 专业目录、NSFC 申请代码、GB/T 13745）探针均不可达终态文件（MOE 附件 404/403/412、NSFC https SSL 拦截且 http 终态 404、GB/T openstd 仅 1868 字节预览页），记为「待手动获取」，待用户手动下载或提供链接后补录。下载脚本 `tmp/tool/download_taxonomies.py`（原子落地 tmp→raw、sha256 前 8 命名）。本条不改写「目标源梳理与候选清单」节既有排除裁决与 W3 状态，翻案以本条为准。
- **2026-12-11**：用户手动下载中文三源完成（落 `tmp/下载/`：MOE 学科目录 .doc、GB/T 13745—2009 .pdf、NSFC 申请代码 16 张 .jpg），并拍板：① 三源落 `dataset/raw/reference-taxonomies/<source>/` 并生成 MD；② 整合 6 份本地分类表做本地脚本索引；③ 教材简介先空、待检索均分 8–9+ 再补；④ 7 本归属分歧与 93 本落库等检索全部完成后再议；⑤ 中文 MD 沿用「总标题→H1→H2→简介」层级。已落实：三源原件＋派生 MD 按 sha8 命名原子落盘（MOE 13 门类/111 一级；GB/T 62/757/2835、329 条原表说明；NSFC 8 部/81 H1/797 H2，16 张原图均保留）；`tmp/tool/data/book-lookup-index.json`（256 书/14 课程/11909 术语/36 中文书名映射/全部 intro 为空/7 本标 disputed）＋`tmp/tool/query-book-index.py` 离线查询 CLI。第二轮用户重新评分：数学 6.5、高等数学 4.0、物理学 6.5、天文学 6.5、哲学 8.5、马克思主义哲学 4.5，均分 5.92（未达 8–9 门槛）；扣分集中在「摘录范围扩大到额外部分」「中英维基同源只值 +0.5」「高等数学重复出错」「马哲证据不足」，作为下一轮检索优化输入（本条不并入生产代码）。英文侧三份 MD 经检验：`tmp/tool/md-verification-report.md` 发现 arXiv 旧版正则漏 40 类目（源 8 组/155 类 vs MD 6 组/115），已重做 `arxiv-category-taxonomy_4543c97c.md`；ACM/MSC 头部措辞小修为 `acm-ccs-2012_ab87e3ea.md` / `msc-2020_48607d1f.md`。综合探索件 `tmp/tool/source-rating-and-chain-survey.md`，子代理证据 `tmp/probe_nsfc_report.md`、`tmp/probe_bookbase_report.md`。本条只记录文档/数据整理与评分，不接入任何来源到 8900、不改生产检索代码、不改 DB、不执行子项目 git。
- **2026-12-14（关闭为 Achieved，内容移交三份文档）**：用户裁决「REQ-210 应该结束因为可以归为 QED-090 下」。本壳三块内容分别并入：① 评分框架与来源裁决 → 文档一 `2026-12-14-retrieval-sources-and-evaluation-library.md`；② 探索流程与优化过程 → 文档二 `2026-12-14-retrieval-optimization-rounds.md`；③ 三类目标与输入输出 → 文档三 `2026-12-14-retrieval-requirements-and-io-spec.md`。来源评分规则挂 QED-Tracker QED-090 长期任务（用户 2026-12-14 裁决「保持一个目标挂一个任务」）。壳 Retain 归档 `history/plans/2026-12/`。

## 验证与验收

- 评分框架成文经用户确认；评分维度与分析方法可复算、不臆造置信度小数。
- 探索流程成文与 REQ-175 W4 链路一致；命名检索为前置步骤。
- 来源裁决记录与用户裁决一致；排除项未接入。
- 治理门禁（test_plan_governance、test_tracker_governance）全绿；默认测试模拟传输，零公网、模型、业务库。

## 回滚

本行为文档型 C 类壳（评分框架与流程整理），不改检索服务代码与数据库。回滚即删除本壳与 REQ-210 台账行，无代码与数据影响。来源裁决若需翻案，按用户重新裁决追加至本壳「过程与证据」，不静默改写既有记录。

## 关闭与归档

**已于 2026-12-14 关闭为 Achieved（移交型）**。归档判定 Retain，保留评分口径、来源裁决与探索流程——它们是文档一（来源清单与七档阶梯）、文档二（优化演进）与文档三（需求与输入输出规范）的直接前身。REQ-210 已移入 `docs/trackers/completed.md`。
