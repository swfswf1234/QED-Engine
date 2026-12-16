"""
模块职责：共享可信术语定义检索（固定来源、有界 HTTPS、证据聚合与进程内缓存）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_retrieval.py

2026-12-02（REQ-175 第一步，渠道定稿 v3）：来源从「Wikipedia + Stanford」扩为
「中文维基 + MathWorld + PlanetMath + nLab + Stanford 专题」，并按裁决实现
「中文权威优先 → 英文权威 → 中文补充 → 英文补充」的按腿精选（上限 3 条）。
各源抽取差异与坑见 tmp/tool/trusted-retrieval/CHANNELS.md；本文件只留判据要点。
"""

from __future__ import annotations

import asyncio
import hashlib
import html as html_lib
import ipaddress
import json
import re
import socket
import ssl
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from time import monotonic
from typing import Literal
from urllib.parse import quote, urlencode, urlsplit

import anyio
import httpcore
from httpcore._backends.anyio import AnyIOStream
from pydantic import BaseModel, ConfigDict, Field, field_validator

from qed_engine.services.excerpt_selector import TARGET_MAX_TOKENS, select_excerpt
from qed_engine.services.taxonomy import TaxonomyIndex
from qed_engine.services.token_budget import count_tokens

# 来源策略版本：参与缓存键。来源组合/排序/预算变更时递增，旧键自然失效。
# w2（2026-12-10，REQ-211 Round 2）：跨语维基交叉腿 + 每源超时分层 + 腿间并行。
# w3（2026-12-12，REQ-213）：本地分类表证据（D4）+ 组合词解析（D5）+ 摘录长度口径改 token。
SOURCE_POLICY_VERSION = "w3-2026-12-12"
MAX_BODY_BYTES = 1024 * 1024
STANFORD_URL = "https://plato.stanford.edu/entries/turing-machine/"
STANFORD_ALIASES = {"图灵机", "turing machine", "turing machines"}

# 检索腿顺序（用户裁决 2026-12-02）：中文权威 → 英文权威 → 中文补充 → 英文补充。
# Round 2（REQ-211，用户定案 2026-12-10）：腿间 asyncio.gather 并行，每腿预算独立、
# 互不挤占；整批 deadline（_deadline_seconds）独立于腿预算，到点即收。
LEG_ZH_AUTHORITY = "zh-authority"
LEG_EN_AUTHORITY = "en-authority"
LEG_ZH_SUPPLEMENT = "zh-supplement"
LEG_EN_SUPPLEMENT = "en-supplement"
LEG_ORDER = (LEG_ZH_AUTHORITY, LEG_EN_AUTHORITY, LEG_ZH_SUPPLEMENT, LEG_EN_SUPPLEMENT)
# 每腿时间预算（秒）= 该腿内各源超时层级之和。数值依据 Round 1 实测延迟：
# en-wiki 5.4–6.3s、zh-wiki 5–12s、mathworld 10.7–12.4s、MIA 1.6–3.1s（已否决）、
# SEP 3.9–21.6s。旧值（2.5/4.0/2.5/3.0）在 Round 1 实测下导致 mathworld 必然超时、
# 整批 unavailable（验收判据 S2 要修的正是这个）。
LEG_BUDGETS = {
    LEG_ZH_AUTHORITY: 8.0,
    LEG_EN_AUTHORITY: 36.0,
    LEG_ZH_SUPPLEMENT: 8.0,
    LEG_EN_SUPPLEMENT: 28.0,
}
# 每源超时层级（秒）：单 job 超时上限 = min(腿截止, 该源层级)。用户定案：
# wiki 单腿 8s；mathworld 14s（实测 10.7–12.4s）。未登记源按默认层级。
SOURCE_TIMEOUT_TIERS = {
    "wikipedia": 8.0,
    "mathworld": 14.0,
    "planetmath": 14.0,
    "nlab": 14.0,
    "stanford": 14.0,
}
_SOURCE_TIMEOUT_DEFAULT = 14.0
MAX_EVIDENCE_PER_TERM = 3
# 组合词「领域（范围）」的证据上限（2026-12-12 用户定案）：领域 2 条 + 范围 2 条 = 4 条。
# 用户原话：「数学（高等数学）需要两个证据，数学的证据和数学（高等数学）的证据，因此放宽是 4 个证据」。
MAX_EVIDENCE_COMPOSITE = 4
MAX_EVIDENCE_CEILING = MAX_EVIDENCE_COMPOSITE
# 每词尝试预算（按实际 HTTP 请求计）。4 源 × 每源至多 2 次候选 = 8；
# 留到 12 保证中文 6 个别名 + 英文 3 源都有机会跑。
MAX_ATTEMPTS_PER_TERM = 12
# 摘录长度口径（2026-12-12 用户定案）：中文约 1000 字、英文约 4000 字（1:4），
# 先按字符截上限，再按 token 预算筛段（token 口径见 token_budget.py）。
MAX_EXCERPT_CHARS_ZH = 1000
MAX_EXCERPT_CHARS_EN = 4000
# 整批 token 预算（替代旧的 16000 字符口径）：按 token 计才对中英文等价。
MAX_BATCH_TOKENS = 6000

# 中文维基登记别名：裸术语无独立条目或落到消歧页时，用这些标题。
# 2026-12-02 实测：理想 → 理想 (环论)、秩 → 秩 (线性代数)、内积 → 点积（异名）。
ZH_TITLE_ALIASES = {
    "理想": ("理想 (环论)", "理想 (環論)"),
    "秩": ("秩 (线性代数)", "秩 (線性代數)"),
    "内积": ("点积", "內積", "点积 (向量)"),
    "迹": ("跡",),
    "像": ("像 (數學)",),
    "核": ("核 (代数)", "核 (代數)"),
    "基": ("基 (拓撲學)", "基 (拓扑学)"),
    "层": ("层 (数学)", "層 (數學)"),
    "格": ("格 (数学)", "格 (數學)"),
    "大数定律": ("大數法則", "大数定律"),
    "泊松分布": ("卜瓦松分布", "泊松分佈"),
}

# 中文维基构造标题时尝试的学科消歧后缀（简繁双写：条目标题多为繁体）
ZH_DISAMBIG_SUFFIXES = (
    "数学",
    "數學",
    "代数",
    "代數",
    "线性代数",
    "線性代數",
    "拓扑",
    "拓撲",
    "几何",
    "幾何",
    "分析",
    "抽象代数",
    "环论",
    "環論",
    "概率论",
    "概率論",
)
# 消歧页正文前缀（实测不止「可以指：」，还有「可能指：」）
ZH_DISAMBIG_MARKS = ("可以指：", "可以指:", "可能指：", "可能指:", "可以是指")
ZH_REDIRECT_MARKS = ("簡繁重定向", "简繁重定向")
ZH_MIN_EXTRACT_CHARS = 20
# 弱正文阈值（REQ-211 Round 2 校准值 150，依据见 tests/test_retrieval.py 该节首注释）：
# 摘录短于此值的证据打 `{source_id}:weak_body_evidence` 标记（W4：只标记不改评分）。
# 校准：真实中文条目导言 258–567 字符；消歧/重定向残页 55–74 字符。
# 弱正文阈值（字符）：低于此值的摘录标 weak_body_evidence。
WEAK_BODY_EXTRACT_CHARS = 150
# 「算不上证据」的维基短桩阈值（字符）：2026-12-12 用户裁决——马克思主义哲学的
# 中文维基只有 55 字、只说「是三个组成部分之一」，算不上证据，能剔除就剔除。
# 只在**同词已有更强证据**时剔除；若它是该词唯一证据（如高等数学 74 字）则保留，
# 否则组合词的「范围」段会失去唯一证据。
STUB_EXTRACT_CHARS = 80
# 中文别名上限：别名是兜底手段，无限制地试会吃光整词尝试预算
MAX_ZH_ALIASES = 6

# 中文术语 → 英文检索词（服务端登记，不让模型造 URL）。
# 没有登记的术语不会去英文源瞎猜：宁可少返回，也不拿错误 slug 的相邻条目冒充。
# 2026-12-02：翻译小模型接入后此表降级为「优先覆盖表」，未命中再走翻译腿。
ZH_TO_EN_TERMS = {
    "极限": "limit",
    "导数": "derivative",
    "积分": "integral",
    "连续函数": "continuous function",
    "一致连续": "uniform continuity",
    "中值定理": "mean value theorem",
    "泰勒级数": "taylor series",
    "级数": "series",
    "收敛": "convergence",
    "矩阵": "matrix",
    "行列式": "determinant",
    "特征值": "eigenvalue",
    "向量空间": "vector space",
    "线性变换": "linear transformation",
    "秩": "rank",
    "内积": "inner product",
    "点积": "dot product",
    "概率": "probability",
    "随机变量": "random variable",
    "正态分布": "normal distribution",
    "期望值": "expected value",
    "方差": "variance",
    "群": "group",
    "环": "ring",
    "域": "field",
    "同态": "homomorphism",
    "同构": "isomorphism",
    "理想": "ideal",
    "拓扑空间": "topological space",
    "紧空间": "compact space",
    "流形": "manifold",
    "同胚": "homeomorphism",
    "丛": "bundle",
    "纤维丛": "fiber bundle",
    "模": "module",
    "层": "sheaf",
    "范畴": "category",
    "函子": "functor",
    "对偶空间": "dual space",
    "正交": "orthogonality",
    "基": "basis",
    "维度": "dimension",
    "子空间": "subspace",
    "置换": "permutation",
    "组合": "combinatorics",
    "图": "graph",
    "树": "tree",
    "素数": "prime number",
    "整除": "divisibility",
    "最大公约数": "greatest common divisor",
    "数列": "sequence",
    "发散": "divergence",
    "可微": "differentiable",
    "可积": "integrable",
    "偏导数": "partial derivative",
    "梯度": "gradient",
    "散度": "divergence",
    "旋度": "curl",
    "重积分": "multiple integral",
    "曲线积分": "line integral",
    "傅里叶级数": "Fourier series",
    "拉普拉斯变换": "Laplace transform",
    "常微分方程": "ordinary differential equation",
    "偏微分方程": "partial differential equation",
    "马尔可夫链": "Markov chain",
    "大数定律": "law of large numbers",
    "中心极限定理": "central limit theorem",
    "条件概率": "conditional probability",
    "独立性": "independence",
    "协方差": "covariance",
    "相关系数": "correlation coefficient",
    "矩": "moment",
    "分布函数": "cumulative distribution function",
    "密度函数": "probability density function",
    "假设检验": "statistical hypothesis testing",
    "置信区间": "confidence interval",
}

# 跨语维基交叉登记（REQ-211 Round 2，用户核准恰好 5 条）：中文维基腿之外，同词
# 追加一条英文维基权威腿（A4），中英互证。仅限中英维基都有主条目、概念一一对应
# 的术语；与 ZH_TO_EN_TERMS 互斥（本表术语不派发数学站点）。
# 「高等数学」明确不登记：英文维基无对应主条目（enwiki-intro.json 实测
# Advanced mathematics missing=True），强行登记只会制造单源假象。
# 未登记的中词条目保持单源，由 single_source_evidence 标记表达置信度上限。
ZH_TO_EN_WIKI_TERMS = {
    "数学": "Mathematics",
    "物理学": "Physics",
    "天文学": "Astronomy",
    "哲学": "Philosophy",
    "马克思主义哲学": "Marxist philosophy",
}

# ---------------------------------------------------------------------------
# MIT OCW 课程登记（N1，2026-12-16）：中文课程术语 → OCW 课程 slug。
# 只登记「探针实测存在、课程名与中文术语语义对应」的课程，不猜不模糊。
# slug 来自 https://ocw.mit.edu/sitemap.xml 的课程 URL。
# ---------------------------------------------------------------------------
MIT_OCW_COURSES: dict[str, str] = {
    # R1-b 课程简介
    "数学分析": "18-100a-real-analysis-fall-2020",
    "宏观经济学": "14-02-principles-of-macroeconomics-spring-2023",
    "微观经济学": "14-01-principles-of-microeconomics-fall-2023",
    "高等代数": "18-06-linear-algebra-spring-2010",
    "计算数学": "18-330-introduction-to-numerical-analysis-spring-2012",
    "泛函分析": "18-102-introduction-to-functional-analysis-spring-2021",
    "偏微分方程": "18-152-introduction-to-partial-differential-equations-fall-2011",
}
# R1-a 课程清单：领域术语 → OCW 学科系号前缀（sitemap slug 的系号段）。
# 实测 sitemap 共 2589 门课程，18-* 数学 165 门、14-* 经济学 66 门。
MIT_OCW_DEPARTMENTS: dict[str, str] = {
    "数学": "18-",
    "经济学": "14-",
}
MIT_OCW_BASE = "https://ocw.mit.edu"
MIT_OCW_SITEMAP = "https://ocw.mit.edu/sitemap.xml"

# ---------------------------------------------------------------------------
# Stanford ExploreCourses 课程登记（N1 第二源，2026-12-16）：
# 中文课程术语 → (subject, code)。ExploreCourses 的 XML 查询
# https://explorecourses.stanford.edu/search?view=xml&q=<subject>+<code>&academicYear=20242025
# 返回全文匹配的课程块，解析时按 <subject>+<code> 精确过滤。
# 实测 2026-12-16：课程页 description 含先修信息（Prerequisite 字样）。
# ---------------------------------------------------------------------------
STANFORD_COURSES: dict[str, tuple[str, str]] = {
    "数学分析": ("MATH", "171"),        # Fundamental Concepts of Analysis
    "宏观经济学": ("ECON", "210"),      # Macroeconomics I
    "微观经济学": ("ECON", "202"),      # Microeconomics I
    "高等代数": ("MATH", "113"),        # Linear Algebra and Matrix Theory
    "计算数学": ("CME", "108"),         # Introduction to Scientific Computing
    "泛函分析": ("MATH", "175"),        # Elementary Functional Analysis
    "偏微分方程": ("MATH", "220A"),     # Partial Differential Equations of Applied Mathematics
}
STANFORD_DEPARTMENTS: dict[str, str] = {
    "数学": "MATH",
    "经济学": "ECON",
}
STANFORD_SEARCH = "https://explorecourses.stanford.edu/search"
STANFORD_YEAR = "20242025"


def _english_term(term: str) -> str:
    """把中文术语映射为英文检索词；未登记返回空串（不去英文源瞎猜）。"""
    if term.isascii():
        return term
    return ZH_TO_EN_TERMS.get(term.strip(), "")


# 定义成句的结构判据（替代脆弱的线索词白名单，见 CHANNELS.md §2.2）
_DEF_HOLE = re.compile(r"\.\s+\.|,\s*\.|\bis\s*\.|\bthe\s*\.|\bof\s*\.|\[\s*\]|\(\s*\)")
_DEF_COPULA = re.compile(
    r"\b(is|are|was|were|refers?|means?|describes?|denotes?|represents?|"
    r"consists?|called|defined|known as|aims to|concerned with|equipped with|"
    r"said to be|we say|such that|if and only if|let us|may be|"
    r"let\s+\w+\s+be|we define|given a|in this entry|show up)\b|"
    # 中文定义句式（中文无空格分词，不能用 \b）
    r"是指|是|称为|稱為|叫做|定義為|定义为|是一個|是一个|是一種|是一种|"
    r"又稱|又称|記為|记为|表示|即|為|为",
    re.IGNORECASE,
)
# 各源正文前的导航前缀（长度可达 700+ 字，能通过任何长度阈值）
_NAV_PREFIXES = (
    "algebra applied mathematics",
    "download mathematica",
    "skip the navigation",
    "context ",
    "nlab ",
    "planetmath is a virtual",
    "search ",
)


def _looks_like_definition(text: str) -> bool:
    """结构判据：长度 + 空洞数 + 系动词。不依赖具体措辞。"""
    if len(text) < 50:
        return False
    if len(_DEF_HOLE.findall(text)) > 1:
        return False
    return bool(_DEF_COPULA.search(text))


def _lead_text(text: str, *, max_chars: int = 500, min_chars: int = 120) -> str:
    """取开头到满足最短长度为止。

    数学定义常以短句开头（`Let F be a field.` / `Group.`），按句号硬截会切掉定义本体，
    因此「持续取句直到长度 >= min_chars」；若所有句界都早于 min_chars 则返回整段。
    """
    if not text:
        return ""
    if text.casefold().startswith(_NAV_PREFIXES):
        index = text.find(". ")
        text = text[index + 2 :] if index > 0 else text
    cut = text[:max_chars]
    ends = [match.end() for match in re.finditer(r"\.\s", cut)]
    if not ends:
        return cut
    for end in ends:
        if end >= min_chars:
            return cut[:end]
    return cut


class DefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    terms: list[str] = Field(min_length=1, max_length=8)
    domain: str = Field(default="", max_length=120)
    language: Literal["zh", "en"] = "zh"
    # 默认 3 条；组合词「领域（范围）」放宽到 4 条（领域 2 + 范围 2，用户 2026-12-12 定案）。
    limit: int = Field(default=MAX_EVIDENCE_PER_TERM, ge=1, le=MAX_EVIDENCE_CEILING)
    # 用途（N2，2026-12-16）：决定走哪条链路。默认 domain 保持旧行为不变。
    #   domain        领域检索（简介/定义）——维基 + 本地名称确认
    #   course_intro  R1-b 课程简介——只走高校课程目录（MIT OCW）
    #   course_list   R1-a 课程清单——只走高校课程清单（MIT OCW sitemap）
    #   prerequisite  R1-c 先修关系——只走高校课程大纲（MIT OCW syllabus）
    purpose: Literal["domain", "course_intro", "course_list", "prerequisite"] = "domain"

    @field_validator("terms")
    @classmethod
    def clean_terms(cls, value: list[str]) -> list[str]:
        terms = [term.strip() for term in value]
        if any(not term or len(term) > 120 for term in terms):
            raise ValueError("terms 每项必须为非空字符串且不超过 120 字符")
        return terms

    @field_validator("domain")
    @classmethod
    def clean_domain(cls, value: str) -> str:
        return value.strip()


class DefinitionEvidence(BaseModel):
    source_id: str
    title: str
    url: str
    institution: str
    source_type: str
    excerpt: str
    locator: str
    language: str
    fetched_at: str
    revision: str
    content_sha256: str
    license: str
    matched_term: str
    # 2026-12-02 新增：粒度、是否经代理、证据用途、规范化术语、权威码
    granularity: str = "self"
    via_proxy: bool = False
    evidence_role: Literal["textbook", "external"] = "external"
    term_normalized: str = ""
    authority_code: str = ""


class DefinitionResult(BaseModel):
    term: str
    status: Literal["ok", "partial", "no_evidence", "unavailable"]
    evidence: list[DefinitionEvidence]
    reasons: list[str]
    cache_hit: bool = False


class RetrievalResponse(BaseModel):
    status: Literal["ok", "partial", "no_evidence", "unavailable"]
    results: list[DefinitionResult]
    elapsed_ms: int
    cache_hit: bool


@dataclass(frozen=True)
class SourceJob:
    source_id: str
    term: str
    language: str
    url: str
    parser: str
    leg: str = LEG_ZH_AUTHORITY
    authority_code: str = ""
    # 该 job 在源站使用的英文检索词（中文术语经登记映射而来）。
    # 标题匹配与 slug 生成都用它，不能用中文术语。
    search_term: str = ""
    # 同一源对同一术语的候选（消歧别名 / 空壳兜底 slug），按优先级串行尝试、命中即停。
    # 并发只跨源，不跨候选，避免一次打满上游。
    candidates: tuple[str, ...] = ()


@dataclass(frozen=True)
class FetchResult:
    status_code: int
    body: bytes


class FetchError(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class SourceParseError(Exception):
    def __init__(self, reason: str, *, unavailable: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.unavailable = unavailable


def _excerpt_hash(excerpt: str) -> str:
    return hashlib.sha256(excerpt.encode("utf-8")).hexdigest()


def _evidence(
    *,
    source_id: str,
    title: str,
    url: str,
    institution: str,
    source_type: str,
    excerpt: str,
    locator: str,
    language: str,
    fetched_at: str,
    revision: str,
    matched_term: str,
    authority_code: str = "",
    via_proxy: bool = False,
    granularity: str = "self",
    term_normalized: str = "",
) -> DefinitionEvidence:
    return DefinitionEvidence(
        source_id=source_id,
        title=title,
        url=url,
        institution=institution,
        source_type=source_type,
        excerpt=excerpt,
        locator=locator,
        language=language,
        fetched_at=fetched_at,
        revision=revision,
        content_sha256=_excerpt_hash(excerpt),
        license="unknown",
        matched_term=matched_term,
        granularity=granularity,
        via_proxy=via_proxy,
        evidence_role="external",
        term_normalized=term_normalized or matched_term,
        authority_code=authority_code,
    )


def _wikipedia_url(term: str, language: str) -> str:
    query = urlencode(
        {
            "action": "query",
            "format": "json",
            "formatversion": "2",
            # redirects=1 必开：不带时简体标题「迹」会返回 138 字「簡繁重定向」说明页
            "redirects": "1",
            "prop": "extracts|info|pageprops|revisions",
            "inprop": "url",
            "rvprop": "ids|timestamp",
            "rvlimit": "1",
            "exintro": "1",
            "explaintext": "1",
            # variant=zh-cn 把繁体正文转简体（标题仍繁体）
            "variant": "zh-cn",
            "titles": term,
        }
    )
    return f"https://{language}.wikipedia.org/w/api.php?{query}"


def _ascii_url(url: str) -> str:
    """把 URL 的 path/query 中的非 ASCII 字符做百分号编码。

    httpcore 的 URL 只接受 ASCII（`url strings may not include unicode characters`），
    而中文术语天然出现在 path/query 里（如 nLab 的 /show/极限、维基的 titles=极限）。
    """
    try:
        url.encode("ascii")
        return url
    except UnicodeEncodeError:
        pass
    parts = urlsplit(url)
    safe = "/:?&=%#@!$'()*+,;[]~"
    path = quote(parts.path, safe="/%")
    query = quote(parts.query, safe=safe)
    return parts._replace(path=path, query=query).geturl()


def _parse_wikipedia(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceParseError("invalid_json", unavailable=True) from exc
    if not isinstance(payload, dict):
        raise SourceParseError("invalid_response", unavailable=True)
    if "error" in payload:
        raise SourceParseError("api_error", unavailable=True)
    pages = payload.get("query", {}).get("pages") if isinstance(payload.get("query"), dict) else None
    if not isinstance(pages, list) or not pages or not isinstance(pages[0], dict):
        raise SourceParseError("invalid_response", unavailable=True)
    page = pages[0]
    if page.get("missing") is True:
        raise SourceParseError("missing_page")
    # pageprops.disambiguation 的值是空字符串 ''，必须用 in 判断，不能判真值
    if "disambiguation" in (page.get("pageprops") or {}):
        raise SourceParseError("disambiguation")
    title = page.get("title")
    excerpt = page.get("extract")
    if not isinstance(title, str) or not title.strip():
        raise SourceParseError("invalid_response", unavailable=True)
    if not isinstance(excerpt, str) or not excerpt.strip():
        raise SourceParseError("empty_extract")
    excerpt = excerpt.strip()
    if any(mark in excerpt[:60] for mark in ZH_DISAMBIG_MARKS):
        raise SourceParseError("disambiguation")
    if excerpt.startswith(ZH_REDIRECT_MARKS):
        raise SourceParseError("lang_variant_redirect")
    if len(excerpt) < ZH_MIN_EXTRACT_CHARS:
        raise SourceParseError("empty_extract")
    revisions = page.get("revisions")
    revision = "unknown"
    if isinstance(revisions, list) and revisions and isinstance(revisions[0], dict):
        revision = str(revisions[0].get("revid", "unknown"))
    canonical = page.get("fullurl")
    if not isinstance(canonical, str) or not canonical:
        canonical = f"https://{job.language}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
    return _evidence(
        source_id=job.source_id,
        title=title.strip(),
        url=canonical,
        institution="Wikimedia Foundation",
        source_type="encyclopedia",
        excerpt=excerpt,
        locator="#Introduction",
        language=job.language,
        fetched_at=fetched_at,
        revision=revision,
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=title.strip(),
    )


class _StanfordParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.revision = "unknown"
        self.article_depth = 0
        self.blocked_depth = 0
        self.paragraph_depth = 0
        self.paragraph_parts: list[str] = []
        self.first_paragraph = ""
        self.has_article = False

    def handle_starttag(self, tag: str, attrs) -> None:
        attributes = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "meta" and attributes.get("name", "").casefold() in {
            "citation_revision",
            "citation_date",
            "dc.date",
            "revision",
        }:
            self.revision = attributes.get("content") or "unknown"
        if tag in {"script", "style", "nav"}:
            self.blocked_depth += 1
        if tag == "div" and attributes.get("id") in {"article", "main-content"}:
            if not self.has_article:
                self.article_depth = 1
                self.has_article = True
            else:
                self.article_depth += 1
        elif self.has_article:
            self.article_depth += 1
        if tag == "p" and self.has_article and not self.blocked_depth and not self.first_paragraph:
            self.paragraph_depth = 1
            self.paragraph_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag in {"script", "style", "nav"} and self.blocked_depth:
            self.blocked_depth -= 1
        if tag == "p" and self.paragraph_depth:
            self.first_paragraph = " ".join("".join(self.paragraph_parts).split())
            self.paragraph_depth = 0
            self.paragraph_parts = []
        if self.has_article:
            self.article_depth = max(0, self.article_depth - 1)

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.paragraph_depth:
            self.paragraph_parts.append(data)


def _parse_stanford(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    parser = _StanfordParser()
    parser.feed(html)
    title = " ".join("".join(parser.title_parts).split())
    excerpt = parser.first_paragraph
    if not excerpt:
        raise SourceParseError("empty_extract")
    return _evidence(
        source_id=job.source_id,
        title=title or "Turing Machine",
        url=STANFORD_URL,
        institution="Stanford University",
        source_type="academic_encyclopedia",
        excerpt=excerpt,
        locator="#article",
        language="en",
        fetched_at=fetched_at,
        revision=parser.revision,
        matched_term=job.term,
        authority_code=job.authority_code,
    )


# ---------------------------------------------------------------------------
# 英文三源正文抽取（MathWorld / PlanetMath / nLab）
# ---------------------------------------------------------------------------

_MW_CONTENT = re.compile(r"<!--\s*Begin Content\s*-->(.*?)<!--\s*End Content\s*-->", re.IGNORECASE | re.DOTALL)
_MW_ENTRY = re.compile(r'<div[^>]*class="[^"]*entry-content[^"]*"[^>]*>(.*?)</div>', re.IGNORECASE | re.DOTALL)
_MW_SEE_BLOCK = re.compile(r"<h2>\s*See\s*</h2>\s*<p[^>]*>(.*?)</p>", re.IGNORECASE | re.DOTALL)
_MW_SEE_LINK = re.compile(r'href="/([A-Za-z0-9\-]+)\.html"')
_MW_SKIP_ALT = {"search", "close", "download mathematica notebook"}
_NLAB_SUFFIX = re.compile(r"\s+in\s+nLab(?:\s*\(Rev\s*#?\d+\))?\s*$", re.IGNORECASE)
_SITE_SUFFIX = re.compile(
    r"\s*(?:[|—–]|--?)\s*(?:from\s+)?(?:Wolfram MathWorld|nLab|Wikipedia|PlanetMath).*$",
    re.IGNORECASE,
)
_NLAB_ANCHORS = ("Idea", "Definition", "Definitions")


def _inline_alt(html: str) -> str:
    """把 <img alt="X"> 内联回文本；否则公式图片被剥离后摘录出现 'Let be a linear transformation' 空洞。"""

    def replace(match: re.Match[str]) -> str:
        alt = re.search(r'alt="([^"]*)"', match.group(0), re.IGNORECASE)
        if not alt:
            return " "
        value = alt.group(1).strip()
        if not value or value.casefold() in _MW_SKIP_ALT:
            return " "
        return f" {value} "

    return re.sub(r"<img[^>]*>", replace, html, flags=re.IGNORECASE)


def _clean_html(fragment: str) -> str:
    fragment = re.sub(r"<svg.*?</svg>", " ", fragment, flags=re.IGNORECASE | re.DOTALL)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    for entity, char in (
        ("&nbsp;", " "),
        ("&minus;", "-"),
        ("&quot;", '"'),
        ("&amp;", "&"),
        ("&gt;", ">"),
        ("&lt;", "<"),
        ("&times;", "x"),
    ):
        fragment = fragment.replace(entity, char)
    return " ".join(fragment.split())


def _site_title(html: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    return " ".join(match.group(1).split()) if match else ""


def _title_matches(title: str, term: str) -> bool:
    stem = _NLAB_SUFFIX.sub("", _SITE_SUFFIX.sub("", title).strip()).strip().casefold()
    want = term.casefold()
    return stem in {want, f"{want}s", want.replace(" ", "")}


def _mathworld_slugs(term: str) -> list[str]:
    words = term.split()
    return list(dict.fromkeys(["".join(w.capitalize() for w in words), "-".join(w.capitalize() for w in words)]))


def _mathworld_body(html: str) -> str:
    for pattern in (_MW_CONTENT, _MW_ENTRY):
        match = pattern.search(html)
        if match:
            text = _clean_html(match.group(1))
            if text:
                return text
    return ""


def _mathworld_see_slugs(html: str) -> list[str]:
    """空壳条目的 See 段可能是纯文本 'See Mean-Value Theorem'，不能只靠 href。"""
    match = _MW_SEE_BLOCK.search(html)
    if match:
        block = match.group(1)
        links = _MW_SEE_LINK.findall(block)
        if links:
            return list(dict.fromkeys(links))
        text = _clean_html(block)
        if text:
            return ["".join(w.capitalize() for w in text.split())]
    fallback = re.search(r"See\s+([A-Z][A-Za-z\- ]{2,40})", _clean_html(html[:20000]))
    return ["".join(w.capitalize() for w in fallback.group(1).split())] if fallback else []


def _parse_mathworld(job: SourceJob, body: bytes, fetched_at: str, candidate: str = "") -> DefinitionEvidence:
    slug = candidate or job.term
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    text = _mathworld_body(_inline_alt(html))
    if not text:
        # 空壳条目（HTTP 200 但正文为空）：尝试 See 段指向的真条目
        for alt in _mathworld_see_slugs(html):
            if alt and alt != slug:
                raise SourceParseError(f"empty_body:see={alt}")
        raise SourceParseError("empty_body")
    head = _lead_text(text)
    if not _looks_like_definition(head):
        raise SourceParseError("not_a_definition")
    return _evidence(
        source_id=job.source_id,
        title=_SITE_SUFFIX.sub("", _site_title(html)).strip() or job.term,
        url=f"https://mathworld.wolfram.com/{slug}.html",
        institution="Wolfram Research",
        source_type="math_reference",
        excerpt=head,
        locator="#content",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=slug,
    )


def _parse_planetmath(job: SourceJob, body: bytes, fetched_at: str, candidate: str = "") -> DefinitionEvidence:
    slug = candidate or job.term
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    # 不存在的条目返回 HTTP 200 + 首页内容（title=PlanetMath.org），必须靠标题严格匹配识别
    if not _title_matches(_site_title(html), job.search_term or job.term):
        raise SourceParseError("title_mismatch")
    for raw in re.findall(r"<p[^>]*>(.*?)</p>", html, re.IGNORECASE | re.DOTALL):
        text = _clean_html(raw)
        if len(text) < 50 or text.casefold().startswith(_NAV_PREFIXES):
            continue
        head = _lead_text(text)
        if not _looks_like_definition(head):
            raise SourceParseError("not_a_definition")
        return _evidence(
            source_id=job.source_id,
            title=_SITE_SUFFIX.sub("", _site_title(html)).strip() or job.term,
            url=f"https://planetmath.org/{slug}",
            institution="PlanetMath.org",
            source_type="mathematical_encyclopedia",
            excerpt=head,
            locator="#content",
            language="en",
            fetched_at=fetched_at,
            revision="unknown",
            matched_term=job.term,
            authority_code=job.authority_code,
            term_normalized=slug,
        )
    raise SourceParseError("empty_extract")


def _parse_nlab(job: SourceJob, body: bytes, fetched_at: str, candidate: str = "") -> DefinitionEvidence:
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    # 正文不在 <p> 里：div#Content 开头有 50+ 个侧栏 <p>，必须锚定章节标题
    match = re.search(r'<div id="Content">(.*)', html, re.DOTALL | re.IGNORECASE)
    if not match:
        raise SourceParseError("no_content_div")
    inner = match.group(1)
    for anchor in _NLAB_ANCHORS:
        # 注意：结束标签必须写成 </h[23]>，不能写 </[h23]>（后者是单字符类，永远匹配不到）
        pattern = re.compile(rf"<h[23][^>]*>\s*{re.escape(anchor)}\s*</h[23]>", re.IGNORECASE)
        found = pattern.search(inner)
        if not found:
            continue
        head = _lead_text(_clean_html(inner[found.end() :]))
        if not head or not _looks_like_definition(head):
            continue
        title = _SITE_SUFFIX.sub("", _site_title(html)).strip()
        stem = _NLAB_SUFFIX.sub("", title).strip() or (candidate or job.term)
        return _evidence(
            source_id=job.source_id,
            title=title or job.term,
            url=f"https://ncatlab.org/nlab/show/{quote(stem.replace(' ', '_'))}",
            institution="nLab (ncatlab.org)",
            source_type="mathematical_wiki",
            excerpt=head,
            locator=f"#{anchor}",
            language="en",
            fetched_at=fetched_at,
            revision="unknown",
            matched_term=job.term,
            authority_code=job.authority_code,
            term_normalized=stem,
        )
    raise SourceParseError("no_anchor")


def _parse_mit_ocw(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    """解析 MIT OCW 课程页的 Course Description（R1-b 课程简介）。

    HTML 结构（2026-12-16 实测）：
      <h4>Course Description</h4>
      <div id="collapsed-description" class="description">短描述…</div>
      <div id="expanded-description" class="description">完整描述…</div>
    或 <div id="full-description" class="description">…</div>（单段式）。
    优先取 expanded/full（完整描述），没有则取 collapsed。
    """
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc

    def _div_text(div_id: str) -> str:
        m = re.search(
            r'<div[^>]+id="' + div_id + r'"[^>]*>(.*?)</div>', html, re.S
        )
        if not m:
            return ""
        text = re.sub(r"<[^>]+>", " ", m.group(1))
        text = html_lib.unescape(text)
        return " ".join(text.split())

    excerpt = _div_text("expanded-description") or _div_text("full-description") \
        or _div_text("collapsed-description")
    # 去掉「Show more」/「Show less」按钮残留文字
    excerpt = re.sub(r"\s*Show (?:more|less)\s*$", "", excerpt).strip()
    if not excerpt:
        raise SourceParseError("empty_extract")

    title = ""
    tm = re.search(r"<title>(.*?)</title>", html, re.S)
    if tm:
        title = html_lib.unescape(re.sub(r"\s+", " ", tm.group(1))).strip()
        # 「Real Analysis | Mathematics | MIT OpenCourseWare」→ 取首段
        title = title.split("|")[0].strip() or title

    return _evidence(
        source_id=job.source_id,
        title=title or job.term,
        url=job.url,
        institution="MIT OpenCourseWare",
        source_type="university_course",
        excerpt=excerpt,
        locator="#course-description",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=title or job.term,
    )


def _parse_mit_ocw_syllabus(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    """解析 MIT OCW syllabus 页的 Prerequisites（R1-c 先修关系）。

    HTML 结构（2026-12-16 实测）：<h3|h4 id="prerequisites">Prerequisites</h3|h4>
    之后到下一个标题（h3/h4）之前的内容，例如：
      <p><a ...>18.02 Multivariable Calculus</a></p>
      <p>Multivariable Calculus (18.02)</p>
    """
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc

    m = re.search(
        r'<h[34][^>]*id="prerequisites"[^>]*>.*?</h[34]>\s*(.*?)(?=<h[1-6]|\Z)',
        html, re.S | re.I,
    )
    if not m:
        raise SourceParseError("no_prerequisites_section")
    body_html = m.group(1)
    text = re.sub(r"<[^>]+>", " ", body_html)
    text = html_lib.unescape(text)
    excerpt = " ".join(text.split()).strip()
    if not excerpt:
        raise SourceParseError("empty_prerequisites")

    title = ""
    tm = re.search(r"<title>(.*?)</title>", html, re.S)
    if tm:
        title = html_lib.unescape(re.sub(r"\s+", " ", tm.group(1))).strip()
        title = title.split("|")[0].strip() or title
    # 课程页 URL（去掉 /pages/syllabus/）
    course_url = job.url.split("/pages/")[0] + "/"

    return _evidence(
        source_id=job.source_id,
        title=title or job.term,
        url=course_url,
        institution="MIT OpenCourseWare",
        source_type="university_course",
        excerpt=excerpt,
        locator="#prerequisites",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=title or job.term,
    )


def _parse_stanford_courses(
    job: SourceJob, body: bytes, fetched_at: str, candidate: str = ""
) -> DefinitionEvidence:
    """解析 Stanford ExploreCourses 的 view=xml 响应（N1 第二源）。

    响应是 `<courses><course>…</course></courses>`，每门课含 `<subject>` `<code>`
    `<title>` `<description>`。按 `<subject>` + `<code>` 精确过滤（`q` 是全文搜索，
    会返回大量其他课程）。`candidate` 形如 `SUBJECT|CODE`（job.search_term 传）。
    """
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    blocks = re.findall(r"<course>(.*?)</course>", text, re.S)
    if not blocks:
        raise SourceParseError("empty_course_xml")
    want_subj, _, want_code = (candidate or "").partition("|")
    target = None
    for b in blocks:
        sm = re.search(r"<subject>([^<]+)</subject>", b)
        cm = re.search(r"<code>([^<]+)</code>", b)
        if sm and cm and sm.group(1).strip() == want_subj and cm.group(1).strip() == want_code:
            target = b
            break
    if target is None:
        raise SourceParseError("course_not_found")
    tm = re.search(r"<title>(.*?)</title>", target, re.S)
    dm = re.search(r"<description>(.*?)</description>", target, re.S)
    title = html_lib.unescape(re.sub(r"\s+", " ", tm.group(1))).strip() if tm else ""
    desc = html_lib.unescape(re.sub(r"\s+", " ", dm.group(1))).strip() if dm else ""
    if not desc:
        raise SourceParseError("empty_extract")
    return _evidence(
        source_id=job.source_id,
        title=f"{want_subj} {want_code} {title}".strip(),
        url=job.url,
        institution="Stanford University (ExploreCourses)",
        source_type="university_course",
        excerpt=desc,
        locator="#course-description",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=f"{want_subj} {want_code}",
    )


def _parse_stanford_prereq(
    job: SourceJob, body: bytes, fetched_at: str, candidate: str = ""
) -> DefinitionEvidence:
    """从 Stanford ExploreCourses 课程 description 里提取先修（Prerequisite）句子。

    实测（2026-12-16）：description 里含「Prerequisite: …」「Prerequisites: …」字样。
    只取含 prerequisite 的句子（不整段贴 description），locator=#prerequisites。
    """
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    blocks = re.findall(r"<course>(.*?)</course>", text, re.S)
    want_subj, _, want_code = (candidate or "").partition("|")
    target = None
    for b in blocks:
        sm = re.search(r"<subject>([^<]+)</subject>", b)
        cm = re.search(r"<code>([^<]+)</code>", b)
        if sm and cm and sm.group(1).strip() == want_subj and cm.group(1).strip() == want_code:
            target = b
            break
    if target is None:
        raise SourceParseError("course_not_found")
    dm = re.search(r"<description>(.*?)</description>", target, re.S)
    desc = html_lib.unescape(re.sub(r"\s+", " ", dm.group(1))).strip() if dm else ""
    if not desc:
        raise SourceParseError("empty_extract")
    # 提取含 prerequisite 的句子（按句号切，保留含关键词的句子）
    sentences = re.split(r"(?<=[.!?])\s+", desc)
    picked = [s.strip() for s in sentences if "rerequisite" in s]
    excerpt = " ".join(picked).strip()
    if not excerpt:
        raise SourceParseError("no_prerequisites_section")
    tm = re.search(r"<title>(.*?)</title>", target, re.S)
    title = html_lib.unescape(re.sub(r"\s+", " ", tm.group(1))).strip() if tm else ""
    return _evidence(
        source_id=job.source_id,
        title=f"{want_subj} {want_code} {title}".strip(),
        url=job.url,
        institution="Stanford University (ExploreCourses)",
        source_type="university_course",
        excerpt=excerpt,
        locator="#prerequisites",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=f"{want_subj} {want_code}",
    )


def _parse_stanford_course_list(
    job: SourceJob, body: bytes, fetched_at: str, candidate: str = ""
) -> DefinitionEvidence:
    """解析 Stanford ExploreCourses 的系课程清单（q=系号，如 MATH / ECON）。"""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    blocks = re.findall(r"<course>(.*?)</course>", text, re.S)
    dept = (candidate or "").strip()
    rows: list[tuple[str, str, str]] = []
    for b in blocks:
        sm = re.search(r"<subject>([^<]+)</subject>", b)
        cm = re.search(r"<code>([^<]+)</code>", b)
        tm = re.search(r"<title>(.*?)</title>", b, re.S)
        if sm and cm and tm and sm.group(1).strip() == dept:
            rows.append((sm.group(1).strip(), cm.group(1).strip(),
                         html_lib.unescape(re.sub(r"\s+", " ", tm.group(1))).strip()))
    if not rows:
        raise SourceParseError("no_course_in_department")
    seen: set[tuple[str, str]] = set()
    uniq: list[tuple[str, str, str]] = []
    for r in rows:
        k = (r[0], r[1])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    shown = uniq[:20]
    lines = [f"Stanford ExploreCourses 课程清单（{dept}，共 {len(uniq)} 门，此处列前 {len(shown)} 门）："]
    lines.extend(f"- {s} {c} {t}" for s, c, t in shown)
    excerpt = "\n".join(lines)
    return _evidence(
        source_id=job.source_id,
        title=f"Stanford ExploreCourses 课程清单（{dept}）",
        url=job.url,
        institution="Stanford University (ExploreCourses)",
        source_type="university_course_list",
        excerpt=excerpt,
        locator="#course_list",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=dept,
    )


def _parse_source(job: SourceJob, body: bytes, fetched_at: str, candidate: str = "") -> DefinitionEvidence:
    if job.parser == "wikipedia":
        return _parse_wikipedia(job, body, fetched_at)
    if job.parser == "stanford":
        return _parse_stanford(job, body, fetched_at)
    if job.parser == "stanford-courses":
        return _parse_stanford_courses(job, body, fetched_at, candidate)
    if job.parser == "stanford-prereq":
        return _parse_stanford_prereq(job, body, fetched_at, candidate)
    if job.parser == "stanford-course-list":
        return _parse_stanford_course_list(job, body, fetched_at, candidate)
    if job.parser == "mathworld":
        return _parse_mathworld(job, body, fetched_at, candidate)
    if job.parser == "planetmath":
        return _parse_planetmath(job, body, fetched_at, candidate)
    if job.parser == "nlab":
        return _parse_nlab(job, body, fetched_at, candidate)
    if job.parser == "mit-ocw":
        return _parse_mit_ocw(job, body, fetched_at)
    if job.parser == "mit-ocw-syllabus":
        return _parse_mit_ocw_syllabus(job, body, fetched_at)
    if job.parser == "mit-ocw-sitemap":
        return _parse_mit_ocw_sitemap(job, body, fetched_at, candidate)
    raise SourceParseError("unsupported_source", unavailable=True)


async def _resolve_host(host: str) -> tuple[str, ...]:
    loop = asyncio.get_running_loop()
    records = await loop.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return tuple(dict.fromkeys(record[4][0] for record in records))


class _PinnedNetworkBackend(httpcore.AsyncNetworkBackend):
    def __init__(
        self,
        *,
        resolver: Callable[[str], Awaitable[tuple[str, ...]]],
        connector: Callable[[str, int], Awaitable[anyio.abc.ByteStream]],
    ):
        self._resolver = resolver
        self._connector = connector

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options=None,
    ) -> httpcore.AsyncNetworkStream:
        try:
            addresses = await self._resolver(host)
        except (OSError, ValueError) as exc:
            raise FetchError("dns_failed") from exc
        if not addresses:
            raise FetchError("dns_failed")
        for value in addresses:
            try:
                if "%" in value:
                    raise ValueError
                address = ipaddress.ip_address(value)
            except ValueError as exc:
                raise FetchError("unsafe_address") from exc
            if not address.is_global:
                raise FetchError("unsafe_address")
        stream = await self._connector(addresses[0], port)
        return AnyIOStream(stream)


def _response_header(headers: list[tuple[bytes, bytes]], name: str, default: str | None = None) -> str | None:
    expected = name.casefold().encode("ascii")
    for key, value in headers:
        if key.lower() == expected:
            return value.decode("latin-1")
    return default


# 各 parser 允许的精确主机（安全白名单，不接受任意 URL）
_ALLOWED_HOSTS = {
    "wikipedia": ("{language}.wikipedia.org", "/w/api.php"),
    "stanford": ("plato.stanford.edu", "/entries/turing-machine/"),
    "mathworld": ("mathworld.wolfram.com", None),
    "planetmath": ("planetmath.org", None),
    "nlab": ("ncatlab.org", None),
    # MIT OCW（N1，2026-12-16）：课程页 + syllabus 页，路径前缀 /courses/
    "mit-ocw": ("ocw.mit.edu", None),
    "mit-ocw-syllabus": ("ocw.mit.edu", None),
    "mit-ocw-sitemap": ("ocw.mit.edu", None),
    # Stanford ExploreCourses（N1 第二源，2026-12-16）：/search 查询
    "stanford-courses": ("explorecourses.stanford.edu", "/search"),
    "stanford-prereq": ("explorecourses.stanford.edu", "/search"),
    "stanford-course-list": ("explorecourses.stanford.edu", "/search"),
}
_ALLOWED_PATH_PREFIXES = {
    "mathworld": "/",
    "planetmath": "/",
    "nlab": "/nlab/show/",
    "mit-ocw": "/courses/",
    "mit-ocw-syllabus": "/courses/",
    "mit-ocw-sitemap": "/sitemap.xml",
    "stanford-courses": "/search",
    "stanford-prereq": "/search",
    "stanford-course-list": "/search",
}


class SecureHttpsFetcher:
    def __init__(
        self,
        *,
        resolver: Callable[[str], Awaitable[tuple[str, ...]]] | None = None,
        connector: Callable[[str, int], Awaitable[anyio.abc.ByteStream]] | None = None,
        ssl_context: ssl.SSLContext | None = None,
        request: Callable[..., Awaitable[httpcore.Response]] | None = None,
        proxy: str = "",
    ):
        self._pool: httpcore.AsyncConnectionPool | None = None
        self._proxy = proxy.strip()
        if request is None:
            backend = _PinnedNetworkBackend(
                resolver=resolver or _resolve_host,
                connector=connector or anyio.connect_tcp,
            )
            if self._proxy:
                # 代理模式：由代理解析目标，本机不再做公网 IP 校验（DNS 污染仍在，
                # 但目标是固定白名单主机）；TLS 仍对原域名校验，不关闭。
                self._pool = httpcore.AsyncHTTPProxy(
                    proxy_url=self._proxy,
                    ssl_context=ssl_context or ssl.create_default_context(),
                    max_connections=2,
                    retries=0,
                )
            else:
                self._pool = httpcore.AsyncConnectionPool(
                    ssl_context=ssl_context or ssl.create_default_context(),
                    network_backend=backend,
                    max_connections=2,
                    retries=0,
                )
        self._request = request

    @property
    def via_proxy(self) -> bool:
        return bool(self._proxy)

    async def aclose(self) -> None:
        if self._pool is not None:
            await self._pool.aclose()

    def _validate_target(self, job: SourceJob) -> None:
        try:
            parsed = urlsplit(job.url)
            port = parsed.port
        except ValueError as exc:
            raise FetchError("invalid_url") from exc
        spec = _ALLOWED_HOSTS.get(job.parser)
        if spec is None:
            raise FetchError("invalid_url")
        expected_host, expected_path = spec
        if job.parser == "wikipedia":
            expected_host = expected_host.format(language=job.language)
        if expected_path is not None:
            path_ok = parsed.path == expected_path
        else:
            path_ok = parsed.path.startswith(_ALLOWED_PATH_PREFIXES[job.parser])
        if (
            parsed.scheme != "https"
            or port not in (None, 443)
            or parsed.hostname != expected_host
            or not path_ok
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
        ):
            raise FetchError("invalid_url")

    async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
        self._validate_target(job)
        if timeout <= 0:
            raise FetchError("invalid_url")
        parsed = urlsplit(job.url)
        try:
            async with asyncio.timeout(timeout):
                headers = [
                    (b"Host", parsed.netloc.encode("ascii")),
                    (
                        b"User-Agent",
                        b"QED-Engine/0.1 shared-definition-retrieval (+https://github.com/qed-engine) python-httpx",
                    ),
                    (b"Accept", b"application/json" if job.parser == "wikipedia" else b"text/html"),
                    (b"Accept-Encoding", b"identity"),
                    (b"Connection", b"close"),
                ]
                extensions = {"timeout": {"connect": timeout, "read": timeout, "write": timeout, "pool": timeout}}
                if self._request is None:
                    assert self._pool is not None
                    response = await self._pool.handle_async_request(
                        httpcore.Request("GET", job.url, headers=headers, extensions=extensions)
                    )
                else:
                    response = await self._request("GET", job.url, headers=headers, content=None, extensions=extensions)
                try:
                    if response.status != 200:
                        return FetchResult(response.status, b"")
                    encoding = (_response_header(response.headers, "Content-Encoding") or "identity").casefold()
                    if encoding != "identity":
                        raise FetchError("compression_rejected")
                    length = _response_header(response.headers, "Content-Length")
                    if length is not None and int(length) > MAX_BODY_BYTES:
                        raise FetchError("response_too_large")
                    chunks: list[bytes] = []
                    size = 0
                    async for chunk in response.aiter_stream():
                        size += len(chunk)
                        if size > MAX_BODY_BYTES:
                            raise FetchError("response_too_large")
                        chunks.append(chunk)
                    return FetchResult(response.status, b"".join(chunks))
                finally:
                    await response.aclose()
        except TimeoutError as exc:
            raise FetchError("deadline_exceeded") from exc
        except FetchError:
            raise
        except (httpcore.NetworkError, httpcore.ProtocolError, httpcore.TimeoutException, OSError, ValueError) as exc:
            raise FetchError("transport_failed") from exc


def _domain_matches_stanford(domain: str, language: str) -> bool:
    value = domain.strip().casefold()
    if not value:
        return True
    if language == "zh":
        return any(token in value for token in ("计算机", "理论计算机", "数学"))
    return any(token in value for token in ("computer science", "theoretical computer", "mathematics", "math"))


def _zh_wikipedia_titles(term: str) -> list[str]:
    """裸术语优先，再按登记别名与学科后缀构造消歧标题（简繁双写）。

    上限 `MAX_ZH_ALIASES` 条：别名只是兜底，无限制地试会把尝试预算耗在别名上，
    导致后面的源完全没机会跑（实测 16 条别名足以吃光整词预算）。
    """
    titles = [term]
    titles.extend(ZH_TITLE_ALIASES.get(term, ()))
    titles.extend(f"{term} ({suffix})" for suffix in ZH_DISAMBIG_SUFFIXES)
    return list(dict.fromkeys(titles))[:MAX_ZH_ALIASES]


def _planetmath_slugs(term: str) -> list[str]:
    return [term.replace(" ", ""), term.replace(" ", "-"), term.replace(" ", "_")]


def _job_url(parser: str, term: str, language: str, candidate: str) -> str:
    """按 parser 与候选值构造 URL（保证 ASCII）。candidate 是该源的候选（维基标题 / 源站 slug）。"""
    if parser == "wikipedia":
        url = _wikipedia_url(candidate, language)
    elif parser == "mathworld":
        url = f"https://mathworld.wolfram.com/{candidate}.html"
    elif parser == "planetmath":
        url = f"https://planetmath.org/{candidate}"
    elif parser == "nlab":
        url = f"https://ncatlab.org/nlab/show/{candidate.replace(' ', '_')}"
    elif parser == "mit-ocw":
        url = f"{MIT_OCW_BASE}/courses/{candidate}/"
    elif parser == "mit-ocw-syllabus":
        url = f"{MIT_OCW_BASE}/courses/{candidate}/pages/syllabus/"
    elif parser == "mit-ocw-sitemap":
        url = MIT_OCW_SITEMAP
    elif parser == "stanford-courses":
        # candidate 形如 SUBJECT|CODE（如 MATH|171）→ 查询 q=SUBJECT+CODE
        subj, _, code = (candidate or "").partition("|")
        url = f"{STANFORD_SEARCH}?view=xml&q={quote(subj + ' ' + code)}&academicYear={STANFORD_YEAR}"
    elif parser == "stanford-prereq":
        subj, _, code = (candidate or "").partition("|")
        url = f"{STANFORD_SEARCH}?view=xml&q={quote(subj + ' ' + code)}&academicYear={STANFORD_YEAR}"
    elif parser == "stanford-course-list":
        url = f"{STANFORD_SEARCH}?view=xml&q={quote(candidate)}&academicYear={STANFORD_YEAR}"
    else:
        url = STANFORD_URL
    return _ascii_url(url)


def _slug_title(slug: str) -> str:
    """把 OCW 课程 slug 还原成可读标题：18-100a-real-analysis-fall-2020 → 18.100A Real Analysis。"""
    parts = slug.split("-")
    if len(parts) < 3:
        return slug
    dept, code = parts[0], parts[1]
    words = []
    for p in parts[2:]:
        if p in {"fall", "spring", "summer", "winter", "january", "iap"}:
            break
        if p.isdigit() and len(p) == 4:
            break
        words.append(p)
    title = " ".join(w.capitalize() for w in words if w)
    return f"{dept}.{code.upper()} {title}".strip()


def _parse_mit_ocw_sitemap(
    job: SourceJob, body: bytes, fetched_at: str, candidate: str = ""
) -> DefinitionEvidence:
    """解析 MIT OCW sitemap.xml，列出某系（candidate 前缀，如 18-）下全部课程（R1-a 课程清单）。"""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    slugs = re.findall(r"https://ocw\.mit\.edu/courses/([^/<]+)/sitemap\.xml", text)
    prefix = candidate or ""
    if prefix:
        slugs = [s for s in slugs if s.startswith(prefix)]
    # 去重并保持稳定顺序
    slugs = list(dict.fromkeys(slugs))
    if not slugs:
        raise SourceParseError("no_course_in_department")
    # 取前 20 门（受摘录长度上限约束），并如实标注总数
    shown = slugs[:20]
    lines = [f"MIT OCW 课程清单（前缀 {prefix}，共 {len(slugs)} 门，此处列前 {len(shown)} 门）："]
    lines.extend(f"- {_slug_title(s)}" for s in shown)
    excerpt = "\n".join(lines)
    return _evidence(
        source_id=job.source_id,
        title=f"MIT OCW 课程清单（{prefix}）",
        url=MIT_OCW_BASE + "/courses/",
        institution="MIT OpenCourseWare",
        source_type="university_course_list",
        excerpt=excerpt,
        locator="#course_list",
        language="en",
        fetched_at=fetched_at,
        revision="unknown",
        matched_term=job.term,
        authority_code=job.authority_code,
        term_normalized=prefix,
    )


def _course_jobs_for(term: str, purpose: str) -> list[SourceJob]:
    """课程线作业（N1，2026-12-16）：只派高校课程目录源，不派维基、不派本地分类表。

    用户 2026-12-16 裁决：「课程不接受无简介的证据」「R1-a 课程清单系列都走错了链路」
    「R1-c 先修关系也是找错了，这些都应该走顶尖大学课程设计的链路，这是核心问题」。

    两个来源：MIT OCW（主）+ Stanford ExploreCourses（第二源），满足「≥2 个不同 source_id」。
    """
    jobs: list[SourceJob] = []
    slug = MIT_OCW_COURSES.get(term.strip(), "")
    sc = STANFORD_COURSES.get(term.strip(), ("", ""))
    if purpose == "course_intro":
        if slug:
            jobs.append(SourceJob(
                source_id="mit-ocw", term=term, language="zh",
                url=f"{MIT_OCW_BASE}/courses/{slug}/", parser="mit-ocw",
                leg=LEG_EN_AUTHORITY, authority_code="A4.5", search_term=slug,
                candidates=(slug,),
            ))
        if sc[0] and sc[1]:
            jobs.append(SourceJob(
                source_id="stanford", term=term, language="zh",
                url=STANFORD_SEARCH, parser="stanford-courses",
                leg=LEG_EN_AUTHORITY, authority_code="A4.5",
                search_term=f"{sc[0]}|{sc[1]}", candidates=(f"{sc[0]}|{sc[1]}",),
            ))
    elif purpose == "prerequisite":
        if slug:
            jobs.append(SourceJob(
                source_id="mit-ocw", term=term, language="zh",
                url=f"{MIT_OCW_BASE}/courses/{slug}/pages/syllabus/",
                parser="mit-ocw-syllabus", leg=LEG_EN_AUTHORITY,
                authority_code="A4.5", search_term=slug, candidates=(slug,),
            ))
        if sc[0] and sc[1]:
            # Stanford 的先修在 description 里（Prerequisite 字样）；专用解析器只取含
            # prerequisite 的句子。
            jobs.append(SourceJob(
                source_id="stanford", term=term, language="zh",
                url=STANFORD_SEARCH, parser="stanford-prereq",
                leg=LEG_EN_AUTHORITY, authority_code="A4.5",
                search_term=f"{sc[0]}|{sc[1]}", candidates=(f"{sc[0]}|{sc[1]}",),
            ))
    elif purpose == "course_list":
        dept = MIT_OCW_DEPARTMENTS.get(term.strip(), "")
        if dept:
            jobs.append(SourceJob(
                source_id="mit-ocw", term=term, language="zh",
                url=MIT_OCW_SITEMAP, parser="mit-ocw-sitemap",
                leg=LEG_EN_AUTHORITY, authority_code="A4.5",
                search_term=dept, candidates=(dept,),
            ))
        sd = STANFORD_DEPARTMENTS.get(term.strip(), "")
        if sd:
            jobs.append(SourceJob(
                source_id="stanford", term=term, language="zh",
                url=STANFORD_SEARCH, parser="stanford-course-list",
                leg=LEG_EN_AUTHORITY, authority_code="A4.5",
                search_term=sd, candidates=(sd,),
            ))
    return jobs


def _jobs_for(term: str, domain: str, language: str, purpose: str = "domain") -> list[SourceJob]:
    """按腿顺序生成来源任务。每个源一个 job，job 内候选串行、命中即停。

    2026-12-16 N2：`purpose` 决定走哪条链路——
      - `domain`：旧行为（维基 + 本地分类表）；
      - `course_intro` / `course_list` / `prerequisite`：**只走高校课程目录**（MIT OCW），
        不派维基、不派本地表（课程不接受无简介的证据）。

    `term` 是调用方术语，`en_term` 是英文检索词：英文源必须用它，否则会拿中文术语
    去拼英文站 slug（实测全部 404/title_mismatch）。中文术语未登记英文映射时不派英文源，
    遵循「不猜不模糊」。

    Round 2（REQ-211）：登记于 ZH_TO_EN_WIKI_TERMS 的中文术语在中文维基腿之外
    **追加**一条英文维基权威腿（跨语交叉，A4）；两张登记表互斥，交叉腿不派发数学站点。

    2026-12-10 用户拍板：mathworld / planetmath / nlab / stanford-turing-machine
    四源在真实评估中从未产出证据（Round-2 六词条基线全部仅维基出证），先行注释停用。
    解析器、常量与登记表原样保留（可复活可弃），后续检索转向 dataset/ 本地分类表。
    """
    if purpose in {"course_intro", "course_list", "prerequisite"}:
        return _course_jobs_for(term, purpose)

    jobs: list[SourceJob] = []
    # 2026-12-10 停用：en_term 仅服务于下方被注释的 mathworld/planetmath/nlab 派发。
    # en_term = term if language == "en" else _english_term(term)
    if language == "zh":
        jobs.append(
            SourceJob(
                source_id="wikipedia-zh",
                term=term,
                language="zh",
                url=_wikipedia_url(term, "zh"),
                parser="wikipedia",
                leg=LEG_ZH_AUTHORITY,
                authority_code="A4",
                candidates=tuple(_zh_wikipedia_titles(term)),
            )
        )
        wiki_en_term = ZH_TO_EN_WIKI_TERMS.get(term.strip(), "")
        if wiki_en_term:
            jobs.append(
                SourceJob(
                    source_id="wikipedia-en",
                    term=term,
                    language="en",
                    url=_wikipedia_url(wiki_en_term, "en"),
                    parser="wikipedia",
                    leg=LEG_EN_AUTHORITY,
                    authority_code="A4.5",
                    search_term=wiki_en_term,
                    candidates=(wiki_en_term,),
                )
            )
    else:
        jobs.append(
            SourceJob(
                source_id="wikipedia-en",
                term=term,
                language="en",
                url=_wikipedia_url(term, "en"),
                parser="wikipedia",
                leg=LEG_EN_AUTHORITY,
                authority_code="A4.5",
                candidates=(term,),
            )
        )
    # ---- 2026-12-10 用户拍板停用四源派发（注释保留，可复活可弃）----
    # if en_term:
    #     jobs.append(
    #         SourceJob(
    #             source_id="mathworld",
    #             term=term,
    #             language="en",
    #             url=_job_url("mathworld", term, "en", _mathworld_slugs(en_term)[0]),
    #             parser="mathworld",
    #             leg=LEG_EN_AUTHORITY,
    #             authority_code="A3",
    #             search_term=en_term,
    #             candidates=tuple(_mathworld_slugs(en_term)),
    #         )
    #     )
    #     jobs.append(
    #         SourceJob(
    #             source_id="planetmath",
    #             term=term,
    #             language="en",
    #             url=_job_url("planetmath", term, "en", _planetmath_slugs(en_term)[0]),
    #             parser="planetmath",
    #             leg=LEG_EN_AUTHORITY,
    #             authority_code="A3",
    #             search_term=en_term,
    #             candidates=tuple(_planetmath_slugs(en_term)),
    #         )
    #     )
    #     jobs.append(
    #         SourceJob(
    #             source_id="nlab",
    #             term=term,
    #             language="en",
    #             url=_job_url("nlab", term, "en", en_term),
    #             parser="nlab",
    #             leg=LEG_EN_SUPPLEMENT,
    #             authority_code="A2",
    #             search_term=en_term,
    #             candidates=(en_term,),
    #         )
    #     )
    # if term.casefold() in STANFORD_ALIASES and _domain_matches_stanford(domain, language):
    #     jobs.append(
    #         SourceJob(
    #             source_id="stanford-turing-machine",
    #             term=term,
    #             language="en",
    #             url=STANFORD_URL,
    #             parser="stanford",
    #             leg=LEG_EN_SUPPLEMENT,
    #             authority_code="A2",
    #             candidates=(term,),
    #         )
    #     )
    return jobs


def _result_status(
    evidence: list[DefinitionEvidence], failed: bool
) -> Literal[
    "ok",
    "partial",
    "no_evidence",
    "unavailable",
]:
    if evidence:
        return "partial" if failed else "ok"
    return "unavailable" if failed else "no_evidence"


# 「源没有这个条目」的 HTTP 码：这是成功交互的结果，不算源失败
_NOT_FOUND_STATUS = frozenset({404, 410})

# 权威码强弱序（2026-12-12 用户裁决：**从低到高 A1 → A5，A5 最强**）。
# 旧口径 A1 最硬、A4 最软，与用户裁决相反，本轮反转；排序键按「数字越大越强」，故取负值升序。
#
# 2026-12-14 用户裁决补充：
#   - **A5 / A4.5 / A4 三档都算「正确」**，可直接支撑判断；
#   - **A3.5 = 顶尖高校课程目录与术语库**（MIT OCW / Stanford / 清华 / 术语在线）——
#     比「专业学会 / 学科专用分类」更通用且够专业，故单列 3.5；
#   - **A3 必要性不强**：学科专用分类过专、实际可用性低，不再主动探索新源；
#   - **A2 / A1 只在带简介或定义时作有效参考**（豆瓣定 A1 合适，因其不够专业）。
AUTHORITY_SCALE: dict[str, float] = {
    "A5": 5.0,
    "A4.5": 4.5,
    "A4": 4.0,
    "A3.5": 3.5,
    "A3": 3.0,
    "A2": 2.0,
    "A1": 1.0,
}
# 未登记权威码按最弱处理（排在已登记之后）。
_UNKNOWN_AUTHORITY_RANK = 0.0

# 课程清单与先修关系：顶尖高校课程目录比通用百科更贴合，故对这两类证据
# 把高校源从 A3.5 提升到 A4.5（2026-12-14 用户裁决：「在这块其应该是 A4.5 分的优先级
# （先修关系也是）」）。只按证据用途提升，不改源本身的通用档位。
_COURSE_EVIDENCE_ROLES = frozenset({"course_list", "prerequisite"})
_UNIVERSITY_SOURCE_IDS = frozenset({"mit-ocw", "stanford", "tsinghua"})
_COURSE_EVIDENCE_AUTHORITY = "A4.5"


def _authority_rank(evidence: DefinitionEvidence) -> int:
    """按权威码排降序（A5 最强在前）；未登记码排最后，同级保持原有腿序。"""
    return -_authority_rank_value((evidence.authority_code or "").strip().upper())


def _authority_rank_value(code: str) -> float:
    return AUTHORITY_SCALE.get(code, _UNKNOWN_AUTHORITY_RANK)


def evidence_authority_code(source_id: str, role: str, base_code: str) -> str:
    """按证据用途修正权威码：高校源的课程清单/先修关系证据提到 A4.5。

    `role` 取 `locator` 的 `#` 后缀（`domain` / `direction` / `course_list` /
    `prerequisite`）。其余用途一律沿用源本身档位，不擅自提级。
    """
    if role in _COURSE_EVIDENCE_ROLES and source_id in _UNIVERSITY_SOURCE_IDS:
        return _COURSE_EVIDENCE_AUTHORITY
    return base_code


def has_external_course_evidence(evidence: list[DefinitionEvidence]) -> bool:
    """是否已有外部课程清单证据（有则本地清单不再兜底）。

    2026-12-14 用户裁决：「课程清单可以参考内部但是优先外部 MIT 或清华等顶尖高校」——
    本地清单只补位，不挤掉更权威的高校来源。
    """
    return any(
        (item.locator or "").endswith("#course_list") and not item.source_id.startswith("local-")
        for item in evidence
    )


def _evidence_key(evidence: DefinitionEvidence) -> tuple[str, str, str]:
    """证据去重键：本地表的领域证据与课程清单证据共用 url，必须把 locator 计入。

    网络源 locator 多为空或锚点，同一 url 仍视为同一条；本地源靠 `#domain` /
    `#course_list` 后缀区分用途，故用三元组避免误删。
    """
    return (evidence.source_id, evidence.url, evidence.locator or "")


def _drop_stub_evidence(
    evidence: list[DefinitionEvidence], reasons: list[str]
) -> list[DefinitionEvidence]:
    """剔除「算不上证据」的维基短桩（2026-12-12 用户裁决）。

    用户原话：「wikipedia-zh 实际上算不上证据，最好能剔除也是能判断最好不能判断也可以」。
    规则只在**同词已有更强证据**（非维基证据，或另一条更长的维基证据）时生效；
    若短桩是该词唯一证据（如高等数学 74 字），保留并标 weak_body，不制造空证据。
    """
    if len(evidence) < 2:
        return evidence
    kept: list[DefinitionEvidence] = []
    for item in evidence:
        is_stub = item.source_id.startswith("wikipedia") and len(item.excerpt) < STUB_EXTRACT_CHARS
        if is_stub:
            has_stronger = any(
                other is not item
                and (
                    not other.source_id.startswith("wikipedia")
                    or len(other.excerpt) > len(item.excerpt)
                )
                for other in evidence
            )
            if has_stronger:
                reasons.append(f"{item.source_id}:stub_evidence_dropped")
                continue
        kept.append(item)
    return kept


def _top_by_authority(
    evidence: list[DefinitionEvidence], limit: int
) -> list[DefinitionEvidence]:
    """按权威码排序后取前 limit 条；同级保持原有腿序（sorted 稳定）。"""
    return sorted(evidence, key=_authority_rank)[:limit]


# ---------------------------------------------------------------------------
# D5 组合词解析（2026-12-12 用户定案）
# 「X（Y）」表示「领域 X 下的范围/方向 Y」，必须两段都检索：
#   ① 先判 Y 是不是 X 在本地区分表中的方向——是则给本地证据说明「这是本地的划分」；
#   ② 不是（如高等数学）则按独立词条取 Y 的范围证据。
# 证据上限放宽到 4 条（领域 2 + 范围 2）。
# ---------------------------------------------------------------------------
_COMPOSITE = re.compile(r"^\s*(?P<domain>[^（()）]+?)\s*[（(]\s*(?P<scope>[^（()）]+?)\s*[)）]\s*$")


def parse_composite_term(term: str) -> tuple[str, str]:
    """把「领域（范围）」拆成 (领域, 范围)；非组合词返回 (term, "")。"""
    match = _COMPOSITE.match(term or "")
    if not match:
        return (term or "").strip(), ""
    domain = match.group("domain").strip()
    scope = match.group("scope").strip()
    if not domain or not scope:
        return (term or "").strip(), ""
    return domain, scope


@dataclass(frozen=True)
class _CacheEntry:
    result: DefinitionResult
    stored_at: float


def _local_taxonomy_evidence(
    entry, *, fetched_at: str, matched_term: str, role: str, text: str
) -> DefinitionEvidence:
    """把本地分类表条目渲染成证据（D4）：`excerpt` 是原表文字（代码+名称+简介+下级）。

    用户裁决：本地证据只用于**领域判定**（说「是/否是本地的领域或方向」），
    且只有 `dataset/raw/reference-taxonomies/` 内的表算数；`url` 用 `local://` 方案，
    明确表示这不是网络来源，人工复核时按 `locator`（条目代码）回原表定位。
    `role` 写进 `locator` 前缀（`#domain` / `#direction` / `#scope`），不新增响应字段
    （api-contracts.md §⑤ 约定响应零新增字段）。
    """
    return DefinitionEvidence(
        source_id=f"local-{entry.source_id}",
        title=f"{entry.code} {entry.name}",
        url=f"local://reference-taxonomies/{entry.source_id}/{entry.code}",
        institution=entry.institution,
        source_type="local_taxonomy",
        excerpt=text,
        locator=f"{entry.code}#{role}",
        language=entry.language,
        fetched_at=fetched_at,
        revision="static",
        content_sha256=_excerpt_hash(text),
        license="unknown",
        matched_term=matched_term,
        granularity="self",
        via_proxy=False,
        evidence_role="external",
        term_normalized=entry.name,
        authority_code=entry.authority_code,
    )


@dataclass
class _AttemptBudget:
    """整词共享的尝试预算（Round 2）：并行腿取用同一对象，总数恒 ≤ limit。

    事件循环单线程下 peek（remaining）与 take() 之间无 await 点即无竞态；
    take() 返回 False 表示预算已满，调用方据此停机（不算源失败）。
    """

    limit: int
    used: int = 0

    @property
    def remaining(self) -> int:
        return self.limit - self.used

    def take(self) -> bool:
        if self.used >= self.limit:
            return False
        self.used += 1
        return True


class RetrievalService:
    def __init__(
        self,
        fetcher: SecureHttpsFetcher,
        *,
        clock: Callable[[], float] | None = None,
        wall_clock: Callable[[], datetime] | None = None,
        cache_size: int = 1000,
        positive_ttl: float = 24 * 60 * 60,
        negative_ttl: float = 5 * 60,
        # 整批 deadline（秒）：独立于腿预算（Round 2 用户定案）。覆盖维基与数学站点
        # 实测延迟（zh-wiki 最坏 12s、mathworld 最坏 12.4s）× 多词批次余量。
        deadline_seconds: float = 120.0,
        max_attempts: int = MAX_ATTEMPTS_PER_TERM,
        max_concurrency: int = 4,
        max_excerpt_chars: int | None = None,
        max_batch_tokens: int = MAX_BATCH_TOKENS,
        leg_budgets: dict[str, float] | None = None,
        taxonomy: TaxonomyIndex | None = None,
    ):
        self._fetcher = fetcher
        self._clock = clock or monotonic
        self._wall_clock = wall_clock or (lambda: datetime.now(UTC))
        self._cache_size = cache_size
        self._positive_ttl = positive_ttl
        self._negative_ttl = negative_ttl
        self._deadline_seconds = deadline_seconds
        self._max_attempts = max_attempts
        self._max_concurrency = max_concurrency
        # None = 按证据语言取 MAX_EXCERPT_CHARS_ZH/EN（中文 1000 / 英文 4000，用户 1:4 口径）；
        # 显式传值（测试与调用方）时对两种语言统一生效。
        self._max_excerpt_chars = max_excerpt_chars
        self._max_batch_tokens = max_batch_tokens
        self._leg_budgets = dict(leg_budgets or LEG_BUDGETS)
        self._taxonomy = taxonomy
        self._cache: OrderedDict[tuple, _CacheEntry] = OrderedDict()

    def _excerpt_cap(self, language: str) -> int:
        if self._max_excerpt_chars is not None:
            return self._max_excerpt_chars
        return MAX_EXCERPT_CHARS_EN if language == "en" else MAX_EXCERPT_CHARS_ZH

    def _timestamp(self) -> str:
        value = self._wall_clock()
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")

    def _cache_key(self, term: str, request: DefinitionRequest) -> tuple:
        return (
            " ".join(term.split()).casefold(),
            " ".join(request.domain.split()).casefold(),
            request.language,
            request.limit,
            # 2026-12-16 N2：用途不同 → 链路不同，必须进缓存键，否则 domain 命中会
            # 把 course_intro 的结果顶掉（同一术语两个用途）。
            request.purpose,
            SOURCE_POLICY_VERSION,
        )

    def _cache_get(self, key: tuple, term: str) -> DefinitionResult | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        ttl = self._positive_ttl if entry.result.evidence else self._negative_ttl
        if self._clock() - entry.stored_at >= ttl:
            del self._cache[key]
            return None
        self._cache.move_to_end(key)
        return entry.result.model_copy(update={"term": term, "cache_hit": True}, deep=True)

    def _cache_put(self, key: tuple, result: DefinitionResult) -> None:
        if self._cache_size <= 0:
            return
        self._cache[key] = _CacheEntry(result.model_copy(deep=True), self._clock())
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)

    async def _fetch_one(
        self, job: SourceJob, deadline: float, budget: _AttemptBudget
    ) -> tuple[DefinitionEvidence | None, str | None, bool]:
        """同一 job 内按候选顺序串行尝试，命中即停（并发只跨源，不跨候选）。

        `budget` 是整词共享的尝试预算（Round 2：并行腿取用同一对象），按**实际
        HTTP 请求**计（候选各算一次），耗尽即停，避免维基 16 个消歧别名把预算吃光。
        `deadline` 是单 job 截止 = min(腿截止, 该源超时层级)。
        MathWorld 空壳条目会在解析时抛出 `empty_body:see=<slug>`，这里把它追加到待试候选，
        实现「See 段指向真条目」的兜底。
        """
        reasons: list[str] = []
        failed = False
        queue = list(job.candidates or (job.term,))
        tried: set[str] = set()
        while queue:
            if not budget.remaining:
                # 预算耗尽不是「源失败」，只是没机会试：不置 failed，
                # 否则整词会被误判成 unavailable（无证据且网络失败）
                reasons.append(f"{job.source_id}:attempt_budget_exhausted")
                break
            if deadline - self._clock() <= 0.05:
                reasons.append(f"{job.source_id}:deadline_exceeded")
                failed = True
                break
            candidate = queue.pop(0)
            if candidate in tried:
                continue
            tried.add(candidate)
            # mit-ocw-sitemap 的 URL 固定（sitemap.xml），candidate 只是部门前缀过滤器；
            # 其余 parser 由 candidate 拼 URL。
            if job.parser in {"stanford", "mit-ocw-sitemap"}:
                url = job.url
            else:
                url = _job_url(job.parser, job.term, job.language, candidate)
            attempt = SourceJob(
                source_id=job.source_id,
                term=job.term,
                language=job.language,
                url=url,
                parser=job.parser,
                leg=job.leg,
                authority_code=job.authority_code,
                search_term=job.search_term,
                candidates=(candidate,),
            )
            if not budget.take():
                reasons.append(f"{job.source_id}:attempt_budget_exhausted")
                break
            try:
                timeout = max(0.001, deadline - self._clock())
                raw = await self._fetcher.fetch(attempt, timeout=timeout)
                if len(raw.body) > MAX_BODY_BYTES:
                    reasons.append(f"{job.source_id}:response_too_large")
                    failed = True
                    continue
                if raw.status_code != 200:
                    reasons.append(f"{job.source_id}:http_{raw.status_code}")
                    # 404/410 = 该源没有这个条目，属正常结果，不算源失败
                    if raw.status_code not in _NOT_FOUND_STATUS:
                        failed = True
                    continue
                evidence = _parse_source(attempt, raw.body, self._timestamp(), candidate)
                # 长度口径（2026-12-12 用户定案）：先按字符上限（中文 1000 / 英文 4000），
                # 再按段落功能筛出「定义 + 范围 + 方法」并按 token 预算收口。
                # 2026-12-16 N1：课程清单/先修关系是**结构化短文本**，不是「定义段落」，
                # 不能过 select_excerpt（它会把清单/先修段当非定义段剔掉）。
                if job.parser in {"mit-ocw-sitemap", "mit-ocw-syllabus"}:
                    evidence.excerpt = evidence.excerpt[: self._excerpt_cap(evidence.language)]
                else:
                    evidence.excerpt = evidence.excerpt[: self._excerpt_cap(evidence.language)]
                    evidence.excerpt, _diag = select_excerpt(
                        evidence.excerpt, max_tokens=TARGET_MAX_TOKENS
                    )
                evidence.content_sha256 = _excerpt_hash(evidence.excerpt)
                evidence.via_proxy = getattr(self._fetcher, "via_proxy", False)
                return evidence, None, False
            except FetchError as exc:
                reasons.append(f"{job.source_id}:{exc.reason}")
                failed = True
            except SourceParseError as exc:
                reasons.append(f"{job.source_id}:{exc.reason}")
                # 只有「解析不出/网络不可用」才算源失败；「源确实没有这个词条」
                # （missing_page/disambiguation/title_mismatch/no_anchor/empty_body）
                # 是正常查证结果，应归为 no_evidence 而不是 unavailable。
                failed = failed or exc.unavailable
                if exc.reason.startswith("empty_body:see="):
                    alt = exc.reason.split("=", 1)[1]
                    if alt and alt not in tried:
                        queue.append(alt)
        return None, (reasons[0] if reasons else None), failed

    async def _fetch_jobs(
        self,
        jobs: list[SourceJob],
        *,
        leg_deadline: float,
        budget: _AttemptBudget,
        want: int,
    ) -> tuple[list[DefinitionEvidence], list[str], bool]:
        """按腿内优先级**串行**执行候选源，**凑够 want 条即停**。

        Round 2（REQ-211）：并行发生在**腿间**（_retrieve_term 用 gather + Semaphore），
        腿内保持串行——尝试预算是整词硬上限，共享 `_AttemptBudget` 记账，
        腿内并发会让「命中即停」的候选序失效。
        单 job 超时 = min(腿截止, 该源超时层级)（SOURCE_TIMEOUT_TIERS），
        避免单一慢源把整腿预算吃光。
        """
        reasons: list[str] = []
        failed = False
        evidence: list[DefinitionEvidence] = []
        for job in jobs:
            if len(evidence) >= want:
                break
            if not budget.remaining:
                reasons.append(f"{job.source_id}:attempt_budget_exhausted")
                break
            if leg_deadline - self._clock() <= 0.05:
                reasons.append(f"{job.source_id}:deadline_exceeded")
                failed = True
                break
            job_deadline = min(
                leg_deadline,
                self._clock()
                + SOURCE_TIMEOUT_TIERS.get(job.parser, _SOURCE_TIMEOUT_DEFAULT),
            )
            item, reason, item_failed = await self._fetch_one(job, job_deadline, budget)
            if reason:
                reasons.append(reason)
            failed = failed or item_failed
            if item is not None:
                evidence.append(item)
        return evidence, reasons, failed

    async def _retrieve_term(
        self,
        term: str,
        request: DefinitionRequest,
        *,
        deadline: float,
    ) -> tuple[DefinitionResult, int]:
        """按腿**并行**取证据：中文权威 ∥ 英文权威 ∥ 中文补充 ∥ 英文补充，最多 limit 条。

        尝试预算按词计（`max_attempts`），不跨词共享：多源下若整批共享，
        后面的词会被前面的词耗尽预算而必然缺证。词内各腿共享同一 `_AttemptBudget`。
        腿间用 asyncio.gather 并行（Round 2，REQ-211），合并次序仍按 LEG_ORDER，
        保证 reasons[0] 与证据次序确定性（中文优先）。
        """
        jobs = _jobs_for(term, request.domain, request.language, request.purpose)
        by_leg: dict[str, list[SourceJob]] = {leg: [] for leg in LEG_ORDER}
        for job in jobs:
            by_leg.setdefault(job.leg, []).append(job)

        budget = _AttemptBudget(limit=self._max_attempts)
        semaphore = asyncio.Semaphore(self._max_concurrency)

        async def run_leg(leg: str) -> tuple[str, list[DefinitionEvidence], list[str], bool]:
            leg_jobs = by_leg.get(leg) or []
            if not leg_jobs:
                return leg, [], [], False
            async with semaphore:
                if deadline - self._clock() <= 0.05:
                    return leg, [], [f"{leg}:deadline_exceeded"], True
                remaining = deadline - self._clock()
                leg_budget = min(self._leg_budgets.get(leg, remaining), remaining)
                leg_deadline = min(deadline, self._clock() + leg_budget)
                evidence, leg_reasons, leg_failed = await self._fetch_jobs(
                    leg_jobs,
                    leg_deadline=leg_deadline,
                    budget=budget,
                    want=request.limit,
                )
                return leg, evidence, leg_reasons, leg_failed

        # gather 按入参次序返回结果 → 合并次序 = LEG_ORDER，确定性不变
        legs = await asyncio.gather(*(run_leg(leg) for leg in LEG_ORDER))

        collected: list[DefinitionEvidence] = []
        reasons: list[str] = []
        failed = False
        for _leg, evidence, leg_reasons, leg_failed in legs:
            reasons.extend(leg_reasons)
            failed = failed or leg_failed
            collected.extend(evidence)

        # 去重：同一源同一 url 只留一条
        seen: set[tuple[str, str]] = set()
        deduped: list[DefinitionEvidence] = []
        for item in collected:
            key = (item.source_id, item.url)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        # 2026-12-11 用户定案：证据按权威等级排序，超过 3 条只取前 3 条
        # （权威码 A1 最硬 → A4；同级保持腿序，确定性不变）。
        deduped = _top_by_authority(deduped, MAX_EVIDENCE_PER_TERM)

        # D4 本地领域证据（2026-12-12 用户授权进生产）：领域查询时给本地分类表的
        # 结构证据，回答「这是不是本地的领域」。只有 reference-taxonomies/ 内的表算数。
        # 2026-12-16 N2/N3：课程用途（course_intro/course_list/prerequisite）**不派本地证据**——
        # 用户裁决「R1-b 系列不应从本地获取」「课程不接受无简介的证据」。
        local = self._local_domain_evidence(term, role="domain", max_entries=1) \
            if request.purpose == "domain" else []
        if local:
            seen_keys = {(item.source_id, item.url) for item in deduped}
            for item in local:
                if (item.source_id, item.url) in seen_keys:
                    continue
                deduped.append(item)
                reasons.append(f"local_source:{item.source_id}:{item.locator}")
            deduped = _top_by_authority(deduped, MAX_EVIDENCE_PER_TERM)

        # R1-a 本地课程清单证据（2026-12-14 用户裁决：「课程清单证据可以接入响应」）。
        # 用户同时裁决：课程清单**可以参考内部但优先外部 MIT／清华等顶尖高校**，
        # 故本地清单只在没有外部课程证据时作为兜底补充，且不占主体条数——
        # 它回答「本地表把这门课归在哪」，不是「这门课讲什么」。
        # 2026-12-16 N2：课程用途不再走这条兜底（R1-a 走错链路是核心问题）。
        if request.purpose == "domain" and not has_external_course_evidence(deduped):
            course_list = self._local_course_list_evidence(term, max_entries=1)
            if course_list:
                # 本地证据的去重键必须带 locator：同一表同一条目的领域证据与课程清单证据
                # 共用 source_id 与 url，只差 locator 的 `#domain` / `#course_list` 后缀，
                # 用 (source_id, url) 去重会把课程清单误判为重复而丢掉。
                seen_keys = {_evidence_key(item) for item in deduped}
                for item in course_list:
                    if _evidence_key(item) in seen_keys:
                        continue
                    deduped.append(item)
                    reasons.append(f"local_source:{item.source_id}:{item.locator}")

        deduped = _drop_stub_evidence(deduped, reasons)

        # Round 2 置信度标记（W4：只标记不改评分）：
        # ① 去重后仅一条证据 → 单源，置信度有上限；
        # ② 摘录过短（< WEAK_BODY_EXTRACT_CHARS）→ 弱正文证据。
        if deduped and len(deduped) == 1:
            reasons.append("single_source_evidence")
        for item in deduped:
            if len(item.excerpt) < WEAK_BODY_EXTRACT_CHARS:
                reasons.append(f"{item.source_id}:weak_body_evidence")

        return DefinitionResult(
            term=term,
            status=_result_status(deduped, failed),
            evidence=deduped,
            reasons=reasons,
        ), budget.used

    def _local_domain_evidence(
        self, term: str, *, role: str = "domain", max_entries: int = 2
    ) -> list[DefinitionEvidence]:
        """D4：从本地分类表取领域证据（只查 `reference-taxonomies/`，见 taxonomy.py）。

        用户裁决：本地证据只回答「这是不是本地的领域/方向」，因此渲染原表的
        代码 + 名称 + 简介，**不改写、不总结**；未加载索引时返回空。

        2026-12-12 用户裁决修正：**原表无简介时简介必须为空**——旧实现把「下级条目」
        当简介塞进领域证据，用户明确判为错误（「本地缺少简介，而你将子条目当作简介
        给我这是错误的，没有简介应该为空」）。下级条目改由课程清单证据（role=
        `course_list`，见 `_local_course_list_evidence`）承担，因为用户同时裁决
        「下级条目这块我看了下适合做课程而非方向（因为太多了）」。
        """
        if self._taxonomy is None:
            return []
        fetched_at = self._timestamp()
        out: list[DefinitionEvidence] = []
        for entry in self._taxonomy.search(term, limit=max_entries):
            out.append(
                _local_taxonomy_evidence(
                    entry,
                    fetched_at=fetched_at,
                    matched_term=term,
                    role=role,
                    # 领域证据只给「上级 + 条目 + 简介」，不含下级条目
                    text=self._taxonomy.structure_text(entry, with_children=False),
                )
            )
        return out

    def _local_course_list_evidence(
        self, term: str, *, max_entries: int = 1, max_children: int = 20
    ) -> list[DefinitionEvidence]:
        """R1-a：领域下的课程清单（用户 2026-12-12 裁决：下级条目适合做课程而非方向）。

        只列原表的下级条目名称与代码，不改写、不判定「哪些是课程哪些是子领域」——
        用户指出「课程与子领域在本地表中同层，靠层级分不开」，性质判定属人工复核。
        """
        if self._taxonomy is None:
            return []
        fetched_at = self._timestamp()
        out: list[DefinitionEvidence] = []
        for entry in self._taxonomy.search(term, limit=max_entries, domain_only=True):
            out.append(
                _local_taxonomy_evidence(
                    entry,
                    fetched_at=fetched_at,
                    matched_term=term,
                    role="course_list",
                    text=self._taxonomy.children_text(entry, max_children=max_children),
                )
            )
        return out

    def _local_direction_evidence(
        self, domain: str, scope: str
    ) -> tuple[list[DefinitionEvidence], bool]:
        """D5：判断 `scope` 是否为本地区分表中 `domain` 下的方向。

        返回 (证据列表, 是否命中)。命中时证据文字明确说「是本地的划分」并列出该方向的
        上下级链；未命中（如 高等数学）返回空，调用方转去取范围证据。
        """
        if self._taxonomy is None:
            return [], False
        domains = self._taxonomy.search(domain, limit=1)
        if not domains:
            return [], False
        parent = domains[0]
        hit, how = self._taxonomy.direction_match(parent, scope)
        if hit is None:
            return [], False
        fetched_at = self._timestamp()
        chain = " > ".join(
            f"{node.code} {node.name}" for node in [*self._taxonomy.ancestors(hit), hit]
        )
        text = (
            f"本地划分：{scope} 是 {parent.code} {parent.name} 下的方向（匹配方式：{how}）\n"
            f"条目链：{chain}"
        )
        intro = hit.intro or ""
        if intro:
            text += f"\n简介：{intro}"
        return [
            _local_taxonomy_evidence(
                hit, fetched_at=fetched_at, matched_term=scope, role="direction", text=text
            )
        ], True

    async def _retrieve_composite_term(
        self,
        term: str,
        domain: str,
        scope: str,
        request: DefinitionRequest,
        *,
        deadline: float,
    ) -> DefinitionResult:
        """D5：`领域（范围）` 两段都查——领域 2 条 + 范围 2 条，合计上限 4 条。

        用户 2026-12-12 定案：「数学（高等数学）需要两个证据，数学的证据和
        数学（高等数学）的证据，因此放宽是 4 个证据」。
        范围若是本地区分表中该领域的方向（研究→研究者、学习→学习者这类本地划分），
        先给本地证据说明「这是本地的划分」；否则（高等数学）按独立词条取范围证据。
        """
        reasons: list[str] = ["composite_term", f"scope:{scope}"]
        domain_request = request.model_copy(update={"terms": [domain], "limit": 2})
        domain_result, _used = await self._retrieve_term(domain, domain_request, deadline=deadline)
        evidence = list(domain_result.evidence)
        failed = domain_result.status == "unavailable"

        direction_evidence, is_local_direction = self._local_direction_evidence(domain, scope)
        if is_local_direction:
            evidence.extend(direction_evidence)
            reasons.append(f"scope_is_local_direction:{scope}")
        else:
            reasons.append("scope_not_in_local_taxonomy")
            # 范围不是本地方向 → 按独立词条取范围证据（如 高等数学 / Calculus）
            scope_request = request.model_copy(update={"terms": [scope], "limit": 2})
            scope_result, _used = await self._retrieve_term(scope, scope_request, deadline=deadline)
            evidence.extend(scope_result.evidence)
            if scope_result.status == "unavailable":
                failed = True
            reasons.extend(f"scope:{reason}" for reason in scope_result.reasons)

        # 本地分类锚点：领域条目本身（证明「这是本地认定的领域」）
        local_domain = self._local_domain_evidence(domain, role="domain", max_entries=1)
        if local_domain:
            seen = {(item.source_id, item.locator) for item in evidence}
            for item in local_domain:
                if (item.source_id, item.locator) in seen:
                    continue
                evidence.append(item)
                reasons.append(f"local_source:{item.source_id}:{item.locator}")

        # 去重后按权威排序，组合词上限 4 条。
        # 注意：组合词**不做短桩剔除**——范围段（如高等数学 74 字）往往只有这一条证据，
        # 剔除会让「两段都查」的裁决落空；短桩剔除只用于单术语的领域证据。
        seen_keys: set[tuple[str, str]] = set()
        deduped: list[DefinitionEvidence] = []
        for item in evidence:
            key = (item.source_id, item.url)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            deduped.append(item)
        deduped = _top_by_authority(deduped, min(request.limit, MAX_EVIDENCE_COMPOSITE))

        for item in deduped:
            if len(item.excerpt) < WEAK_BODY_EXTRACT_CHARS:
                reasons.append(f"{item.source_id}:weak_body_evidence")

        return DefinitionResult(
            term=term,
            status=_result_status(deduped, failed),
            evidence=deduped,
            reasons=reasons,
        )

    def _apply_batch_budget(self, results: list[DefinitionResult]) -> list[DefinitionResult]:
        """整批 token 预算（D6）：超出预算时按段边界收缩摘录，收缩后重算 hash。

        旧口径按字符计 16000，对中英文不等价（英文 16000 字符≈3000 token）；
        2026-12-12 改为 token 口径，保证中英文批次拿到等价的证据量。
        """
        remaining = self._max_batch_tokens
        trimmed: list[DefinitionResult] = []
        for result in results:
            item = result.model_copy(deep=True)
            kept = []
            removed = False
            for evidence in item.evidence:
                if remaining <= 0:
                    removed = True
                    continue
                cost = count_tokens(evidence.excerpt)
                if cost <= remaining:
                    remaining -= cost
                    kept.append(evidence)
                    continue
                # 预算不足：按句边界截到剩余预算内，保留可读片段而非硬切半句
                excerpt, _diag = select_excerpt(evidence.excerpt, max_tokens=remaining)
                if not excerpt:
                    removed = True
                    continue
                evidence.excerpt = excerpt
                evidence.content_sha256 = _excerpt_hash(excerpt)
                remaining -= count_tokens(excerpt)
                kept.append(evidence)
            if removed:
                item.reasons.append("batch_excerpt_budget_exhausted")
                item.status = "partial" if kept else "unavailable"
            item.evidence = kept
            trimmed.append(item)
        return trimmed

    async def retrieve(self, request: DefinitionRequest) -> RetrievalResponse:
        started = self._clock()
        deadline = started + self._deadline_seconds
        results: list[DefinitionResult] = []
        for term in request.terms:
            key = self._cache_key(term, request)
            cached = self._cache_get(key, term)
            if cached is not None:
                results.append(cached)
                continue
            domain, scope = parse_composite_term(term)
            if scope:
                result = await self._retrieve_composite_term(
                    term, domain, scope, request, deadline=deadline
                )
            else:
                result, _used = await self._retrieve_term(
                    term,
                    request,
                    deadline=deadline,
                )
            self._cache_put(key, result)
            results.append(result)
        results = self._apply_batch_budget(results)
        has_evidence = any(item.evidence for item in results)
        if has_evidence:
            status = "ok" if all(item.status == "ok" for item in results) else "partial"
        else:
            status = "unavailable" if any(item.status == "unavailable" for item in results) else "no_evidence"
        return RetrievalResponse(
            status=status,
            results=results,
            elapsed_ms=max(0, round((self._clock() - started) * 1000)),
            cache_hit=all(item.cache_hit for item in results),
        )
