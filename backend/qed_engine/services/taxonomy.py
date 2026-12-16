"""模块职责：本地参考分类表索引（`dataset/raw/reference-taxonomies/`），为「领域检索」提供确定性本地证据。

设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_taxonomy.py

用户 2026-12-11 裁决：
  - **只有本目录内的证据算本地证据**；馆藏导引原文、书籍库（qt_books）与数据库内容都不算，
    拿它们当证据算违规。
  - 本地证据只用于**领域判定**（回答「这是不是一个领域/方向」的是或否），课程只要概念，
    书籍本地无证据。
  - 提交只提交证据文字：本地条目若原表无「简介/说明」，就用**原文条目名与代码**拼出结构证据
    （上级链 + 下级条目），不留 0 字空锚点。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class SourceSpec:
    """一份本地分类表的解析规格。`domain_max_depth` 按 MD 标题层级（1 = `##`）计。"""

    dir_name: str
    source_id: str
    language: str
    institution: str
    authority_code: str
    domain_max_depth: int
    enabled: bool = True


# 权威码沿用检索服务的 A1–A5 分层（2026-12-12 用户裁决：**从低到高 A1 最弱 → A5 最强**）。
# A5 国际标准/国标 → A4 部委目录/预印本分类 → A3 专业学会分类 → A2 开放学术元数据 → A1 社区聚合。
SOURCE_SPECS: tuple[SourceSpec, ...] = (
    SourceSpec("msc-2020", "msc2020", "en", "MSC 2020（TIB/zbMATH）", "A5", 2),
    SourceSpec("gbt-13745-2009", "gbt13745", "zh", "GB/T 13745—2009《学科分类与代码》", "A5", 2),
    SourceSpec("acm-ccs-2012", "acmccs", "en", "ACM CCS 2012", "A5", 2),
    SourceSpec("moe-discipline-catalog", "moe", "zh", "教育部《学位授予和人才培养学科目录》", "A4", 2),
    SourceSpec("arxiv", "arxiv", "en", "arXiv Category Taxonomy", "A4", 2),
    # 2026-12-11 用户裁决：NSFC 申请代码在本轮样例中未被用上，先停用（文件与解析保留，可复活）。
    SourceSpec("nsfc-application-codes", "nsfc", "zh", "NSFC 申请代码", "A3", 2, enabled=False),
)

# 排序键取负值：A5 最强排最前；未登记码按最弱处理。
AUTHORITY_SCALE: dict[str, float] = {
    "A5": 5.0,
    "A4.5": 4.5,
    "A4": 4.0,
    "A3": 3.0,
    "A2": 2.0,
    "A1": 1.0,
}


def _authority_key(code: str) -> float:
    return -AUTHORITY_SCALE.get((code or "").strip().upper(), 0.0)

_HEADING = re.compile(r"^(#{2,4})\s+(\S+)\s+(.+?)\s*$")
_INTRO = re.compile(r"^简介：(.+)$")
# 表格导出残留的页码噪声：「110 数学 3……………」→「110 数学」
_PAGE_NOISE = re.compile(r"\s*\d*\s*[…\.]{3,}.*$")
_SKIP_NAMES = {"目录", "采集完整性说明"}
# 噪声类目（「其他学科」「其它」尾巴）：匹配时排除
_NOISE_TAIL = re.compile(r"(其他学科|其它学科|其他|其它)$")


def _norm(text: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", (text or "").lower())


def _clean_name(name: str) -> str:
    return _PAGE_NOISE.sub("", name or "").strip()


@dataclass
class TaxonomyEntry:
    source_id: str
    language: str
    institution: str
    authority_code: str
    depth: int
    code: str
    name: str
    norm: str
    intro: str = ""
    parent: int | None = None
    children: list[int] = field(default_factory=list)


class TaxonomyIndex:
    """本地分类表只读索引：领域精确/前缀匹配、下级条目、结构证据渲染。"""

    def __init__(self, entries: list[TaxonomyEntry], specs: tuple[SourceSpec, ...]) -> None:
        self._entries = entries
        self._specs = {spec.source_id: spec for spec in specs}
        self._domain_max = {spec.source_id: spec.domain_max_depth for spec in specs}

    # ---------- 构建 ----------

    @classmethod
    def load(cls, root: Path | str) -> TaxonomyIndex:
        """从 `reference-taxonomies/` 根目录加载全部启用的分类表；缺失目录跳过。"""
        base = Path(root)
        entries: list[TaxonomyEntry] = []
        used: list[SourceSpec] = []
        for spec in SOURCE_SPECS:
            if not spec.enabled:
                continue
            folder = base / spec.dir_name
            if not folder.is_dir():
                continue
            used.append(spec)
            for path in sorted(folder.glob("*.md")):
                # 父子以全局下标表示，多份表合进同一列表时不能各自从 0 编号。
                _parse_markdown(path, spec, entries)
        return cls(entries, tuple(used))

    # ---------- 查询 ----------

    def __len__(self) -> int:
        return len(self._entries)

    def entry(self, index: int) -> TaxonomyEntry:
        return self._entries[index]

    def ancestors(self, entry: TaxonomyEntry) -> list[TaxonomyEntry]:
        chain: list[TaxonomyEntry] = []
        cursor = entry.parent
        while cursor is not None:
            parent = self._entries[cursor]
            chain.append(parent)
            cursor = parent.parent
        chain.reverse()
        return chain

    def children(self, entry: TaxonomyEntry) -> list[TaxonomyEntry]:
        return [self._entries[i] for i in entry.children]

    def search(self, term: str, *, limit: int = 6, domain_only: bool = True) -> list[TaxonomyEntry]:
        """领域匹配：exact > 前缀（双向）> 子串；排除噪声类目；每个来源最多一条。"""
        needle = _norm(term)
        if not needle:
            return []
        exact: list[TaxonomyEntry] = []
        prefix: list[TaxonomyEntry] = []
        substring: list[TaxonomyEntry] = []
        for entry in self._entries:
            if _NOISE_TAIL.search(entry.name):
                continue
            if entry.norm == needle:
                exact.append(entry)
            elif len(entry.norm) >= 2 and len(needle) >= 2 and (
                entry.norm.startswith(needle) or needle.startswith(entry.norm)
            ):
                prefix.append(entry)
            elif len(needle) >= 3 and needle in entry.norm and len(entry.norm) <= len(needle) + 4:
                substring.append(entry)
        hits = exact or prefix or substring
        if domain_only:
            hits = [e for e in hits if e.depth <= self._domain_max.get(e.source_id, 2)]
        hits.sort(key=lambda e: (
            0 if e.norm == needle else 1,
            len(e.norm),
            _authority_key(e.authority_code),
            e.depth,
        ))
        out: list[TaxonomyEntry] = []
        seen: set[str] = set()
        for entry in hits:
            if entry.source_id in seen:
                continue
            seen.add(entry.source_id)
            out.append(entry)
            if len(out) >= limit:
                break
        return out

    def exact(self, term: str, *, any_depth: bool = True) -> list[TaxonomyEntry]:
        """按名称精确命中（可用于核查「某范围是否存在于本地表」）。"""
        needle = _norm(term)
        if not needle:
            return []
        return [
            e for e in self._entries
            if e.norm == needle and not _NOISE_TAIL.search(e.name)
            and (any_depth or e.depth <= self._domain_max.get(e.source_id, 2))
        ]

    # ---------- 证据文字 ----------

    def structure_text(self, entry: TaxonomyEntry, *, with_children: bool = True,
                       max_children: int = 12) -> str:
        """把条目渲染成证据文字：上级链 + 条目 + 原表简介 + 下级条目（全部取原文名称与代码）。"""
        lines: list[str] = []
        chain = self.ancestors(entry)
        if chain:
            lines.append("上级：" + " > ".join(f"{a.code} {a.name}" for a in chain))
        lines.append(f"条目：{entry.code} {entry.name}")
        if entry.intro:
            lines.append(f"简介：{entry.intro}")
        if with_children:
            kids = self.children(entry)
            if kids:
                shown = kids[:max_children]
                tail = (f"（共 {len(kids)} 条，此处列前 {len(shown)} 条）"
                        if len(kids) > len(shown) else f"（共 {len(kids)} 条）")
                lines.append("下级条目：" + "；".join(f"{k.code} {k.name}" for k in shown) + tail)
        return "\n".join(lines)

    def children_text(self, entry: TaxonomyEntry, *, max_children: int = 20) -> str:
        """只渲染下级条目清单（用于核查「某范围是否为该领域的方向」）。"""
        kids = self.children(entry)
        if not kids:
            return f"条目：{entry.code} {entry.name}\n下级条目：无（本源该条目下不再细分）"
        shown = kids[:max_children]
        tail = (f"（共 {len(kids)} 条，此处列前 {len(shown)} 条）"
                if len(kids) > len(shown) else f"（共 {len(kids)} 条）")
        return (f"条目：{entry.code} {entry.name}\n下级条目："
                + "；".join(f"{k.code} {k.name}" for k in shown) + tail)

    # ---------- 组合词：判断「范围」是否为该「领域」下的方向 ----------

    def subtree(self, entry: TaxonomyEntry, *, max_depth: int = 4) -> list[TaxonomyEntry]:
        """按广度优先取该条目下的全部后裔（含直接下级），最多 max_depth 层。"""
        out: list[TaxonomyEntry] = []
        frontier = [entry]
        for _ in range(max_depth):
            next_frontier: list[TaxonomyEntry] = []
            for node in frontier:
                for child in self.children(node):
                    out.append(child)
                    next_frontier.append(child)
            if not next_frontier:
                break
            frontier = next_frontier
        return out

    def direction_match(
        self, entry: TaxonomyEntry, scope: str
    ) -> tuple[TaxonomyEntry | None, str]:
        """判断 `scope` 是否是该条目下的方向/范围。

        返回 (命中条目, 匹配方式)，匹配方式 ∈ {exact, prefix, substring, none}。
        只在该条目的后裔里找，不跨领域——「高等数学」在 GB/T 数学子树中不存在，
        因此判定为「本地表中不是数学下的方向」，由调用方转去取范围证据。
        """
        needle = _norm(scope)
        if not needle:
            return None, "none"
        nodes = self.subtree(entry)
        for node in nodes:
            if node.norm == needle:
                return node, "exact"
        for node in nodes:
            if len(node.norm) >= 2 and (node.norm.startswith(needle) or needle.startswith(node.norm)):
                return node, "prefix"
        for node in nodes:
            if len(needle) >= 3 and needle in node.norm and len(node.norm) <= len(needle) + 4:
                return node, "substring"
        return None, "none"


def _parse_markdown(path: Path, spec: SourceSpec, entries: list[TaxonomyEntry]) -> None:
    """解析单份分类表 MD 并**追加**到全局 `entries`：`##`/`###`/`####` 为条目，`简介：` 归上一条目。

    父子关系用**全局下标**表示（`index = len(entries)`），因此多份表合并后父链与下级清单
    不会指错条目；调用方按源顺序逐份追加即可。
    """
    stack: list[int] = []
    pending: int | None = None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return
    for raw in lines:
        line = raw.rstrip()
        intro = _INTRO.match(line.strip())
        if intro:
            if pending is not None:
                entries[pending].intro = intro.group(1).strip()
            continue
        heading = _HEADING.match(line)
        if not heading:
            continue
        depth = len(heading.group(1)) - 1  # `##` → 1
        code = heading.group(2).strip()
        name = _clean_name(heading.group(3))
        if not name or name.startswith("简介") or name in _SKIP_NAMES:
            continue
        while len(stack) >= depth:
            stack.pop()
        parent = stack[-1] if stack else None
        index = len(entries)
        entries.append(TaxonomyEntry(
            source_id=spec.source_id,
            language=spec.language,
            institution=spec.institution,
            authority_code=spec.authority_code,
            depth=depth,
            code=code,
            name=name,
            norm=_norm(name),
            parent=parent,
        ))
        if parent is not None:
            entries[parent].children.append(index)
        stack.append(index)
        pending = index
