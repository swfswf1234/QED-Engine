"""
模块职责：本地参考分类表索引的契约测试（领域判定与结构证据渲染）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/services/taxonomy.py
"""

from pathlib import Path

import pytest
from qed_engine.services.taxonomy import SOURCE_SPECS, TaxonomyIndex

DATA_ROOT = Path(__file__).resolve().parents[1] / "dataset" / "raw" / "reference-taxonomies"


@pytest.fixture(scope="module")
def index() -> TaxonomyIndex:
    if not DATA_ROOT.is_dir():
        pytest.skip("本地分类表目录不存在（dataset 数据根未就位）")
    return TaxonomyIndex.load(DATA_ROOT)


def test_only_reference_taxonomies_directory_is_indexed() -> None:
    """用户裁决：只有 dataset/raw/reference-taxonomies/ 内的表算本地证据。"""
    assert DATA_ROOT.as_posix().endswith("dataset/raw/reference-taxonomies")
    enabled = {spec.dir_name for spec in SOURCE_SPECS if spec.enabled}
    assert enabled == {
        "msc-2020",
        "gbt-13745-2009",
        "acm-ccs-2012",
        "moe-discipline-catalog",
        "arxiv",
    }
    assert "nsfc-application-codes" not in enabled


def test_index_parses_all_enabled_sources(index: TaxonomyIndex) -> None:
    sources = {entry.source_id for entry in (index.entry(i) for i in range(len(index)))}
    assert sources == {"msc2020", "gbt13745", "acmccs", "moe", "arxiv"}
    assert len(index) > 5000


def test_domain_search_is_exact_first_and_one_entry_per_source(index: TaxonomyIndex) -> None:
    hits = index.search("数学")
    assert hits, "「数学」应在本地分类表中命中"
    assert hits[0].name == "数学"
    assert hits[0].source_id == "gbt13745"
    assert hits[0].code == "110"
    assert len({hit.source_id for hit in hits}) == len(hits)


def test_domain_only_filter_excludes_subfield_levels(index: TaxonomyIndex) -> None:
    """领域级判定：GB/T 数学（110，1 级）在，代数学（11021，2 级）在，线性代数（3 级）不在。"""
    names = {hit.name for hit in index.search("数学", domain_only=True, limit=10)}
    assert "数学" in names
    assert "线性代数" not in names


def test_structure_text_carries_code_name_children_and_no_fabrication(index: TaxonomyIndex) -> None:
    entry = index.search("哲学")[0]
    text = index.structure_text(entry)
    assert "720 哲学" in text
    assert "下级条目：" in text
    assert "72010 马克思主义哲学" in text
    # 原表无简介时不得臆造简介行
    assert "简介：" not in text


def test_intro_is_taken_verbatim_when_present(index: TaxonomyIndex) -> None:
    entry = next(
        item for item in index.search("马克思主义哲学", limit=3) if item.source_id == "gbt13745"
    )
    text = index.structure_text(entry)
    assert "72010 马克思主义哲学" in text
    assert "上级：720 哲学" in text


def test_children_text_lists_verbatim_subentries(index: TaxonomyIndex) -> None:
    entry = index.search("哲学")[0]
    text = index.children_text(entry)
    assert "72010 马克思主义哲学" in text
    assert "72015 自然辩证法" in text


def test_noise_categories_are_excluded_from_domain_hits(index: TaxonomyIndex) -> None:
    """「其他学科」尾巴是噪声类目，不得当作领域命中。"""
    hits = index.search("马克思主义哲学")
    assert all("其他学科" not in hit.name for hit in hits)


def test_high_mathematics_has_no_local_domain_entry(index: TaxonomyIndex) -> None:
    """高等数学在本地分类表中无领域条目——用户案例 2 的关键事实，须可复核。"""
    assert index.exact("高等数学") == []
    assert index.search("高等数学") == []


def test_direction_match_finds_local_track_of_a_domain(index: TaxonomyIndex) -> None:
    """「研究→研究者」「学习→学习者」是本地划分的方向；此用例验「代数学」是数学下的方向。"""
    math = index.search("数学")[0]
    hit, how = index.direction_match(math, "代数学")
    assert hit is not None
    assert hit.code == "11021"
    assert how == "exact"


def test_direction_match_returns_none_for_scope_outside_subtree(index: TaxonomyIndex) -> None:
    """高等数学不是数学下的本地方向 → 返回 none，调用方转去取范围证据。"""
    math = index.search("数学")[0]
    hit, how = index.direction_match(math, "高等数学")
    assert hit is None
    assert how == "none"


def test_subtree_is_bounded_and_covers_descendants(index: TaxonomyIndex) -> None:
    math = index.search("数学")[0]
    nodes = index.subtree(math, max_depth=2)
    codes = {node.code for node in nodes}
    assert "11011" in codes        # 二级
    assert "1102110" in codes      # 三级（经 11021 代数学）
    assert all(node.source_id == "gbt13745" for node in nodes)
