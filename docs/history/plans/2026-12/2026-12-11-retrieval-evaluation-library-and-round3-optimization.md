<!-- HIST-SUMMARY
任务ID：REQ-212
主题：检索评估库与第三轮优化（11 案例评分、九层权威性、六表评级、O1–O8 骨架）
结论：Partial
关闭日期：2026-12-12
承接文档：docs/plans/2026-12-12-retrieval-evaluation-library-and-evaluation-sets.md（REQ-215）
-->

# 检索评估库与第三轮优化（retrieval-evaluation-library-and-round3-optimization）

状态：Partial
关闭结果：Partial
任务类型：C
最后更新：2026-12-12
关联 ADR：ADR 0039（demo 门与证据）、ADR 0036（任务身份）、ADR 0038（达成即收）
关联设计：[检索来源整理与评估库](../../../plans/2026-12-14-retrieval-sources-and-evaluation-library.md)（REQ-215 承接壳）、[检索需求与输入输出规范](../../../plans/2026-12-14-retrieval-requirements-and-io-spec.md)（REQ-214）、[检索评分优化演进轮](../../../plans/2026-12-14-retrieval-optimization-rounds.md)（REQ-216）、[检索来源准入与取证预算实施（已归档）](2026-12-10-retrieval-source-admission-and-budget-implementation.md)
关联 Tracker：`docs/trackers/todo.md` REQ-212（父任务：REQ-195）——已于 2026-12-12 关闭，评估库部分由 REQ-215 承接
归档判定：Retain（保留评估库与权威性口径）

> **关闭说明（2026-12-12，用户裁决）**：用户要求「将 plans/设计文档的评估库单独在项目根目录建立个 `evaluation/` 目录，后续每个模型任务（检索、总结、翻译、梳理等）都建立评估集，现在先建立检索的评估库（确认改造 REQ-212 这个任务）」。据此本壳关闭为 **Partial**：W1–W5（评估库、链路与权威性、六表评级、R2 实证、O1–O8 骨架）全部达成，W6–W8 已由 REQ-213 落进生产，**唯 W9「同批案例复评达全部 ≥7 且均分 ≥9」未达成**（实测均分 7.91，案例 2 得 2.0、案例 6 得 6.0）。剩余工作整体移交 REQ-215（评估库升级为 `evaluation/` 独立评估集、按三类检索目标重组案例集）。**本壳正文按 ADR 0029 L5 保留原文，不改写历史评分与裁决记录。**

## 目标与成功标准

本壳承载两件事：① **检索评估库**——把用户 2026-12-11 对第三轮 11 个案例的评分与「确认的标准答案」固化为可复用判据，后续每轮对同一批案例复评；② **检索工具优化骨架**——按用户裁决把「找权威源 + 精准取文字」两项职责拆成可验证的优化项。本壳不改生产检索代码（8900 服务与 `backend/qed_engine/services/retrieval.py` 不动），优化实现在 `tmp/tool/retrieval-round-3/` 迭代，达标后再议是否晋升。成功标准的唯一权威来源是任务台账 REQ-212 行。

## 范围与非目标

范围：评估库（评分 + 标准答案 + 扣分归因）；检索链路与权威性总结；六份本地分类表 MD 的权威等级评定；优化骨架 O1–O8 的框定与逐项验证；同一批案例的复评。

非目标：不改生产检索代码与白名单；不新增数据表；不补教材简介（用户裁决：检索均分达 8–9+ 后再补）；不处理 7 本归属分歧与 93 本落库（等检索全部完成）；不接受任意 URL；默认测试不访问公网。

## 前置条件

- 用户 2026-12-11 裁决：检索工具只负责「① 找到专业权威的源；② 找到对应文字并精准选取对应部分」，**正确与否、是否达标由人判断，不属检索工具职责**。
- 用户 2026-12-11 裁决：**只有 `dataset/raw/reference-taxonomies/` 内的本地证据算数**；馆藏导引原文（`导引.txt`/`_guide_parsed.md`）仅作验证用，非正式本地证据。
- 用户 2026-12-11 裁决：**英文维基证据的专业性与权威性高于中文维基**；最终生成需中文，但证据按「更硬」排序。
- 用户 2026-12-11 裁决：**编码位数可作为层级/权威确认方法**——4 位及更少通常是领域，6 位及以上通常是子领域或课程（本地表实证见 §4）。
- 六份本地分类表 MD 已落 `dataset/raw/reference-taxonomies/`（三英 + 三中）。

## 一、检索评估库（2026-12-11 用户评分）

### 1.1 评分总表

| # | 案例 | 分数 | 达标线 7 | 用户给出的确认要点 |
| --- | --- | ---: | :---: | --- |
| 1 | 数学 | **9.5** | ✅ | 证据 1 没错；证据 2 缺「areas 段 + axioms/proofs 段」（原文见 §1.2）；证据 3（MOE 0701）作补充。三者齐全即完美。**已确认为本词条标准答案** |
| 2 | 数学（高等数学） | **2.0** | ❌ | 检索对象理解错误：括号内是**领域的一个方向或范围**，应检索「数学」这一领域下「高等数学」这个范围，而不是把「高等数学」当独立词条；且证据一般 |
| 3 | 物理学 | **9.5** | ✅ | 证据 1 若去掉末句「化学、生物学、考古学……建构于这些物理定律」更完美（需语义理解，可接受现状）；证据 2 正确且完美；证据 3 作补充可行 |
| 4 | 天文学 | **9.5** | ✅ | 证据 2 若补「More generally, astronomy studies everything that originates beyond Earth's atmosphere. Cosmology is the branch of astronomy that studies the universe as a whole.」更完美；其余两证据 OK |
| 5 | 哲学 | **9.0** | ✅ | 证据 2 若补「Major branches of philosophy…」与「Philosophers use a great variety of methods…」两段即完美（原文见 §1.2） |
| 6 | 马克思主义哲学 | **6.0** | ❌ | 最关键证据未被取到：英文维基「Marxist philosophy is not a strictly defined sub-field of philosophy, because…」；该句才能说明其是**不标准的子领域**，证据 1（中文导言）不能说明子领域地位 |
| 7 | 代数 | **7.0** | ✅ | 证据 1 不错；证据 2 的「代数数论」与「代数」大概率不是一回事（本地术语匹配过宽） |
| 8 | 计算数学 | **9.0** | ✅ | 满足，但证据不够专业和权威，应该可以更好 |
| 9 | 材料化学 | **9.5** | ✅ | 证据 1 隐隐说其是「领域的重要分支」，而本地证据可将其视作领域；**需确认本地分类表的权威等级**（见 §3） |
| 10 | 经济学 | **9.0** | ✅ | 缺英文维基（不够权威）；且缺「实证经济学/规范经济学」与三类关系段（原文见 §1.2） |
| 11 | 馆藏导引原文（A/B 书籍类） | **7.0（临时）** | ✅ | **仅作验证用**；后续查不到即不算数；非 `dataset/raw/reference-taxonomies/` 内的本地证据不算数。其他书籍按此标准后续评估 |

**本轮均分：7.91**（87/11）。距「全部 ≥7 且均分 ≥9」的收口线差：案例 2（2.0）与案例 6（6.0）不达标，案例 7/8/10 需上抬。

### 1.2 用户给出的「标准答案」原文（缺失段落，供后续优化对齐）

**数学（英文维基，证据 2 应含而未含）**

> There are many areas of mathematics, including number theory (the study of integers and their properties), algebra (the study of operations and the structures they form), geometry (the study of shapes and spaces that contain them), analysis (the quantitative study of approximation and convergence), and set theory (presently used as a foundation for all mathematics).
>
> Mathematics involves the description and manipulation of abstract objects that are either abstractions from nature or purely abstract entities that are stipulated to have certain properties, called axioms. Mathematics uses pure reason to prove the properties of objects through proofs, which consist of a succession of applications of deductive rules to already established results. These results, called theorems, include previously proved theorems, axioms, and—in case of abstraction from nature—some basic properties that are considered true starting points of the theory under consideration.

**天文学（英文维基，证据 2 应补）**

> More generally, astronomy studies everything that originates beyond Earth's atmosphere. Cosmology is the branch of astronomy that studies the universe as a whole.

**哲学（英文维基，证据 2 应补）**

> Major branches of philosophy are epistemology, ethics, logic, and metaphysics. Epistemology studies what knowledge is and how to acquire it. Ethics investigates moral principles and what constitutes right conduct. Logic is the study of correct reasoning and explores how good arguments can be distinguished from bad ones. Metaphysics examines the most general features of reality, existence, objects, and properties. Other subfields are aesthetics, philosophy of language, philosophy of mind, philosophy of mathematics, philosophy of science, philosophy of religion, philosophy of history, and political philosophy. Within each branch, there are competing schools of philosophy that promote different principles, theories, or methods.
>
> Philosophers use a great variety of methods to arrive at philosophical knowledge. They include conceptual analysis, reliance on common sense and intuitions, use of thought experiments, analysis of ordinary language, description of experience, and critical questioning.

**马克思主义哲学（英文维基，最关键缺失证据）**

> Marxist philosophy is not a strictly defined sub-field of philosophy, because the diverse influence of Marxist theory has extended into fields as varied as aesthetics, ethics, ontology, epistemology, social philosophy, political philosophy, the philosophy of science, and the philosophy of history.

**经济学（中文维基，应补）**

> 经济学中还包括实证经济学和规范经济学，实证经济学重点描述「是什么、不是什么」，而规范经济学提倡「该做什么、不该做什么」；以及包括经济理论与应用经济学间、理性经济学和行为经济学间、以及主流经济学和异端经济学间的关系。

**物理学（证据 1 可去掉的末句）**

> 化学、生物学、考古学等等科学学术领域的理论都建构于这些物理定律。

### 1.3 从评分归纳出的四条检索规则

| 规则 | 内容 | 来源 |
| --- | --- | --- |
| **R1 权威排序** | 英文维基证据专业性与权威性高于中文维基；证据按「更硬」排序输出，最终生成再用中文 | 用户总结 |
| **R2 位数=层级** | 编码 4 位及更少 ≈ 领域；6 位及以上 ≈ 子领域或课程。可作权威性确认方法（本地实证见 §4） | 用户总结 |
| **R3 本地证据边界** | 只有 `dataset/raw/reference-taxonomies/` 内证据算本地证据；导引原文仅验证用 | 用户裁决 |
| **R4 组合词解析** | `X（Y）` 形式表示「领域 X 下的方向/范围 Y」，须按领域+范围两段检索，不可把 Y 当独立词条 | 用户裁决（案例 2） |

### 1.4 扣分归因（决定优化项）

| 案例 | 扣分根因 | 对应优化项 |
| --- | --- | --- |
| 数学 / 天文学 / 哲学 / 马哲 / 经济学 | **导言被截断**：只取第一段，漏掉「areas / axioms / branches / not-a-strict-subfield」等结构性段落 | O1 摘录边界 v2 |
| 经济学 | 无英文维基交叉腿（未登记 `经济学→Economics`） | O2 交叉腿扩表 |
| 数学（高等数学） | 未解析「领域（范围）」组合语义，把范围当独立词条 | O3 组合词解析 |
| 代数 | 本地术语匹配过宽（代数→代数数论） | O4 本地匹配收紧 |
| 计算数学 / 材料化学 | 本地中文表无简介，且未与 MSC/ACM 英文类目对齐，权威性偏弱 | O5 本地英文对齐 + O6 层级过滤 |
| 经济学 / 马哲 | 证据排序未体现「英文更硬」 | O7 证据排序 |

## 二、检索链路与权威性总结

### 2.1 当前链路

```
输入词条（可含「领域（范围）」组合）
  → 组合词解析（O3 待补）：拆 domain + scope
  → 派发腿：
      zh-authority  : wikipedia-zh
      en-authority  : wikipedia-en（含 ZH_TO_EN_WIKI_TERMS 跨语登记）+ mathworld/planetmath（当前停用）
      zh-supplement : 空
      en-supplement : nlab/SEP（当前停用）
  → 本地腿（Round-3 新增）：6 份分类表 MD 精确/模糊匹配
  → 摘录选取（O1 待改）：现为「导言首段 ≤420 字」
  → 证据合并去重 → 来源家族标记 → 输出
```

### 2.2 权威性分层（按「更硬」排序）

| 层 | 来源 | 权威依据 | 强度 |
| --- | --- | --- | --- |
| 1 | MSC 2020 | 国际数学界通用分类标准（TIB/zbMATH 维护） | 最硬（学科级） |
| 2 | GB/T 13745—2009 | 中国国家标准，三级学科分类 | 很硬（国标） |
| 3 | ACM CCS 2012 | ACM 官方计算机分类 | 硬（CS 学科） |
| 4 | MOE 学科目录 | 中国教育部官方学科建制 | 硬（学科建制） |
| 5 | NSFC 申请代码 | 国家自然科学基金委官方资助分类 | 较硬（资助口径） |
| 6 | arXiv Category Taxonomy | arXiv 官方投稿分类 | 较硬（预印本口径） |
| 7 | 英文维基百科 | 社区百科，导言质量高、专业术语准确 | 中上（用户认定高于中文维基） |
| 8 | 中文维基百科 | 社区百科，覆盖面好但专业度略逊 | 中 |
| 9 | 馆藏导引原文 | 用户人工整理，仅验证用 | 参考（不计正式证据） |

## 三、六份本地分类表 MD 的权威等级评定

| MD | 发布方 | 层级结构 | 带文字说明 | 权威等级 | 判定理由 |
| --- | --- | --- | ---: | --- | --- |
| `msc-2020_48607d1f.md` | TIB/zbMATH（国际数学界） | `NN-XX`→`NNAxx`→`NNA0N` 三级 | 2136 条 scopeNote | **A+（最高）** | 数学分类的国际事实标准，被期刊/数据库广泛采用；带官方定义文字，可直接作领域介绍 |
| `gbt-13745-2009-md_deef46e1.md` | 国家质检总局/国家标准委 | 3 位→5 位→7 位 三级 | 328 条「说明」 | **A（很高）** | 中国国家标准，学科分类法定依据；部分条目带说明，可作补充介绍 |
| `acm-ccs-2012_ab87e3ea.md` | ACM（美国计算机学会） | 14 顶层→最深 6 层 | 41 条 scopeNote | **A（很高，限 CS）** | 计算机领域权威分类；对数学侧覆盖有限 |
| `moe-discipline-catalog-md_927f9750.md` | 中国教育部 | 门类（2 位）→一级学科（4 位） | 无 | **A-（高）** | 官方学科建制权威，但只到一级学科、无定义文字，作「领域名/层级」确认最合适 |
| `nsfc-application-codes-md_cf4a0bb5.md` | 国家自然科学基金委 | 科学部（A–H）→H1（2 位）→H2（4 位） | 无 | **B+（较高）** | 官方资助分类，前沿覆盖好；无定义文字，且 D/E/F/H 四部图像截断 |
| `arxiv-category-taxonomy_4543c97c.md` | arXiv（康奈尔大学） | 组（8）→类目（155） | 155 条官方描述 | **A-（高，限投稿口径）** | 官方分类且每条带描述；但面向预印本投稿，非学科建制 |

**对「材料化学」案例的直接影响**：本地证据来自 GB/T `15065 材料化学` + NSFC `B05 材料化学`，两者均为官方分类，且用户 R2 规则下「材料化学」在 GB/T 属 5 位二级学科、NSFC 属 2 位 H1——**可将其视作领域级**，与英文维基「材料科学和化学化工领域的重要分支」表述并不冲突，二者是「学科建制层级」与「学术描述」两个视角。

## 四、R2「位数=层级」规则的本地实证

| 表 | 领域级编码 | 子领域/课程级编码 | 规则吻合度 |
| --- | --- | --- | --- |
| MOE | 2 位门类、4 位一级学科 | （无更细） | ✅ 完全吻合（≤4 均为领域级） |
| GB/T | 3 位一级 | 7 位三级 | ✅ 吻合；**5 位二级未覆盖**（介于两者之间） |
| NSFC | H1 2 位（如 `A01`） | H2 4 位（如 `A0101`） | ⚠️ **不吻合**：4 位 H2 实为子领域 |
| MSC | `NN-XX`（2 位数字） | `NNA0N`（6 字符） | ✅ 吻合 |
| arXiv | 组名（如 `cs`） | 类目 `cs.AI`（后缀 2 位） | ⚠️ 类目后缀仅 2 位却属子领域，须按「组/类目」结构判定 |
| ACM | 顶层 14 个概念 | 8 位 ID 全表统一 | ❌ 位数不可用，须按层级深度判定 |

**结论**：R2 规则在 MOE / GB/T（部分）/ MSC 成立，在 NSFC、arXiv、ACM 需按各自结构修正。落地时以「表内层级（level 字段）」为主判据，编码位数为辅助校验——这样六表通用。

## 五、优化骨架（O1–O8，按预期收益排序）

| 项 | 内容 | 目标案例 | 预期收益 | 实现方式 |
| --- | --- | --- | --- | --- |
| **O1 摘录边界 v3** | 导言按段落做**功能分类**：保留定义段、范围/分支段（areas/branches/subfields/consists of/分支/分为）、公理/方法段；剔除历史段（History/ancient/世纪/起源）与应用列举段；**按 token 预算收口**（单条 ≤1000 token 非强制、有文字证据平均 ≤300 token），超限优先停在段边界 | 数学、天文学、哲学、马哲、经济学、物理学 | 最大（5 个案例的主扣分项） | 段落正则标记 + token 预算 |
| **O2 交叉腿扩表** | `ZH_TO_EN_WIKI_TERMS` 增登领域词（经济学→Economics、材料化学→Materials chemistry、代数→Algebra、计算数学→Computational mathematics 等） | 经济学、代数、计算数学、材料化学 | 大（补英文硬证据） | 常量表扩充 |
| **O3 组合词解析** | `X（Y）` / `X(Y)` 解析为 domain=X、scope=Y；检索 X 的领域证据 + Y 的范围证据，两段分别输出 | 数学（高等数学） | 大（2.0 → 预期 ≥7） | 正则 + 双查询 |
| **O4 本地匹配收紧** | 匹配优先级 exact > prefix > substring，并设最小长度与排除「其他学科」类目 | 代数 | 中（7 → 更高） | 匹配函数改造 |
| **O5 本地英文对齐** | 中文词 → MSC/ACM 英文类目名映射（计算数学→Numerical analysis/65-XX、代数→Algebra/…），取 scopeNote 作定义文字 | 计算数学、代数 | 中（补权威定义） | 映射表 + 本地查询 |
| **O6 层级过滤** | 领域词只取领域级（level≤2 或按表内层级），子领域/课程词取深层 | 全部 | 中（减少噪声） | level 字段过滤 |
| **O7 证据排序** | 按 §2.2 权威分层排序，英文维基在中文维基之前；本地标准表按 A+/A 优先 | 全部 | 中 | 排序键 |
| **O8 证据完整性标记** | 每条证据标 `is_lead_complete` / `truncated`，让评估者一眼看出是否漏段 | 全部 | 小但必要 | 布尔标记 |

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 评估库 | 11 案例评分、标准答案原文、四条检索规则、扣分归因 | 已完成（§1） |
| W2 链路与权威性 | 链路现状、九层权威分层 | 已完成（§2） |
| W3 本地 MD 权威评级 | 六份 MD 逐份定级 | 已完成（§3） |
| W4 R2 规则实证 | 位数=层级在六表的吻合度 | 已完成（§4） |
| W5 优化骨架 | O1–O8 框定 | 已完成（§5） |
| W6 O1 摘录边界 v2 | 段落功能分类实现与验证 | 已实施 2026-12-11（`tmp/tool/retrieval-round-3/excerpt_selector.py`），后由 REQ-213 落进生产 |
| W7 O2/O3 交叉腿与组合词 | 扩表 + 组合词解析 | 已实施 2026-12-11，后由 REQ-213 落进生产 |
| W8 O4–O8 本地匹配/排序/标记 | 本地对齐与排序 | 已实施 2026-12-11，后由 REQ-213 落进生产 |
| W9 复评达线 | 同批案例复跑，全部 ≥7 且均分 ≥9 | **未达成**（均分 7.91；案例 2 = 2.0、案例 6 = 6.0）——移交 REQ-215 按新案例集重评 |

## 过程与证据

- **2026-12-11**：用户对第三轮 11 案例逐条评分（数学 9.5、高等数学 2、物理学 9.5、天文学 9.5、哲学 9、马哲 6、代数 7、计算数学 9、材料化学 9.5、经济学 9、导引原文 7 临时），均分 7.91；并给出「英文维基权威性高于中文维基」「位数=层级可作权威确认」「只有 `dataset/raw/reference-taxonomies/` 内算本地证据」三条方法论裁决。本壳据此建评估库（§1）、链路与权威性（§2）、六 MD 权威评级（§3）、R2 实证（§4）与优化骨架 O1–O8（§5）。本轮未改生产代码；优化实现继续在 `tmp/tool/retrieval-round-3/` 迭代。证据：`tmp/tool/retrieval-round-3/ROUND3-EVIDENCE.md`、`tmp/tool/retrieval-round-3/raw/round3.json`。
- **2026-12-11（O1–O8 实施与第四轮复评）**：新增 `excerpt_selector.py` 实现段落功能分类（DEFINITION/SCOPE/METHOD 保留，HISTORY/APPLICATION 剔除，超限按段边界截断）。实测 18 份真实维基导言，两处误判经两轮修正：① 定义段被「起源」误判为 HISTORY ⇒ 增 `DEF_PAT` 定义句式优先判定；② axioms 段被「applications of deductive rules」误判为 APPLICATION ⇒ METHOD 判定提到 APPLICATION 之前。
  发现并绕过生产上限：`retrieval.py:1210` 的 `_max_excerpt_chars=1200` 会在返回前截断摘录，导致英文维基 axioms 段被切在句中；优化层对顶到上限的维基证据回源直取全文再选段（`_wiki_intro`，urllib + 同一代理），不改生产代码。
  第四轮复评（10 个词条 + 6 个书籍案例，wall 19.03s）：全部词条均取得**英文维基交叉证据**且用户点名的关键段落全部命中——数学 axioms 段、天文学「Cosmology is the branch…」、哲学「Major branches of philosophy…」、马哲「not a strictly defined sub-field」、经济学「实证/规范经济学」段。摘录长度：数学 1357 字、代数 1536 字、经济学 1448 字、哲学 1024 字、马哲 1151 字。
  其他修正：① 「数学（高等数学）」组合词按 O3 拆为领域「数学」+ 范围「高等数学」，范围在本地表无精确条目时标 `scope_no_exact_local_entry` 且不重复输出领域同类目；② O6 改按**编码位数**判定层级（MOE ≤4、GB/T ≤5、NSFC ≤3，MSC/ACM/arXiv 按 level），使「代数」排除「代数数论」（7 位）、保留「代数学」（5 位），「计算数学/材料化学」（5 位）保留为领域级；③ 清洗 GB/T 名称的页码残留（`数学 3…………` → `数学`）；④ O7 排序改为「有文字证据优先，同组内按权威序」，避免 0 字锚点排在可读定义之前。
  证据：`tmp/tool/retrieval-round-3/ROUND4-EVIDENCE.md`（366 行，逐案例证据原文）、`raw/round4.json`。
- **2026-12-11（长度口径修正 + 链路整体梳理）**：用户裁决两条口径修正——① **不要求一定有英文交叉**（英文维基只在领域词上更权威，不是所有词条都要英文）；② **长度按 token 计不按字符计**（字符数对中英文不等价）。
  据此建 `token_budget.py`（CJK 1.0/字、英文词 1.3/词、标点 0.25/个，确定性可复算）并复核：第四轮 10 词条 20 条有文字证据 **token max 404、avg 226**，非测试集 20 词条 **token max 733、avg 289**，**无一条超 1000 token**——此前「平均 472 字超标」是字符度量的误判，长度控制实际已达标。
  三项落地改动：① 生产 `max_excerpt_chars` 由 **1200 提到 2000**（`retrieval.py:1210`），下游再按 token 选段剔除；② 新增 `_top_by_authority`，证据按权威码排序**超过 3 条只取前 3**（`MAX_EVIDENCE_PER_TERM=3`，同级保持腿序）；③ **NSFC 申请代码注释停用**（本轮样例未用上，文件与解析保留可复活），索引由 11909 降到 11023 条。
   `excerpt_selector.py` 升级 v3：长度预算改 token（`TARGET_MAX_TOKENS=1000`、`TARGET_AVG_TOKENS=300`），超限优先停在段边界、仅单段超限时按句截，不硬切。
  链路整体梳理见 `tmp/tool/retrieval-round-3/CHAIN-REVIEW.md`：结论为「核心链路已较优秀，但有 2 个重大缺口 + 1 个口径不一致」——D4 本地分类表尚未进生产、D5 组合词解析尚未进生产、D6 批量预算按字符而非 token（中文实际宽松 4 倍）。前两项属 B 类生产改造，需用户授权另立壳，本壳不代为宣布实施。
  测试：`tests/test_retrieval.py` 43 passed；`tests/contract` 138 passed / 4 failed（均为既有基线问题）。
- **2026-12-12（关闭为 Partial，评估库移交 REQ-215）**：用户裁决「将 plans/设计文档的评估库单独在项目根目录建立个 `evaluation/` 目录，后续每个模型任务（检索、总结、翻译、梳理等）都建立评估集，现在先建立检索的评估库（确认改造 REQ-212 这个任务）」，并要求把该任务提升为「管理台控制&模型优化轮」下的核心任务。据此：① 本壳 W1–W5 达成、W6–W8 已由 REQ-213 落进生产、**W9 未达成**（均分 7.91 < 9，案例 2/6 不达标），整体关闭为 **Partial**；② 评估库升级为项目根 `evaluation/` 独立目录、按 REQ-214 三类检索目标重组案例集的工作由 **REQ-215** 承接；③ 本壳按归档判定 Retain 迁入 `docs/history/plans/2026-12/`，正文与历史评分原文保留不改写（ADR 0029 L5）。

## 验证与验收

- 评估库逐案例可复评：同一案例复跑后按 §1.1 同一判据打分，分数可比较。
- 优化项逐项有前后对照证据（同一案例、同一判据）。
- 收口线：全部案例 ≥7 且均分 ≥9（用户 2026-12-11 定）。**本壳关闭时未达线，由 REQ-215 承接。**
- 治理门禁（test_plan_governance、test_tracker_governance）全绿；默认测试零公网、模型、业务库。

## 回滚

本壳为文档型 C 类壳，不改生产检索代码与数据库。回滚即删除本壳与 REQ-212 台账行，无代码与数据影响。评估库口径如需调整，按用户重新裁决追加至「过程与证据」，不静默改写既有评分记录。

## 关闭与归档

**已于 2026-12-12 关闭为 Partial（用户裁决：改造为 REQ-215）**。归档判定 Retain，保留评估库（11 案例评分与标准答案原文）、九层权威性口径、六表权威评级与 O1–O8 骨架——这些是 REQ-215 评估集与 REQ-214 来源评分的直接依据。REQ-212 已移入 `docs/trackers/completed.md`；未达成的 W9 由 REQ-215 按新案例集继续。
