"""
模块职责：token 估算与摘录段落功能筛选的契约测试。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/services/token_budget.py、backend/qed_engine/services/excerpt_selector.py
"""

from qed_engine.services.excerpt_selector import (
    TARGET_MAX_TOKENS,
    classify_paragraph,
    select_excerpt,
)
from qed_engine.services.token_budget import count_cjk, count_tokens, is_mostly_english


def test_token_count_weights_cjk_word_and_punct() -> None:
    """中文按字计 1.0、英文按词计 1.3、标点 0.25；空串为 0。"""
    assert count_tokens("") == 0
    assert count_tokens("数学") == 2
    assert count_tokens("Mathematics") == 1  # 1 词 × 1.3 四舍五入
    assert count_tokens("数学 mathematics") == round(2 + 1.3)


def test_cjk_count_and_language_detection() -> None:
    assert count_cjk("数学 mathematics") == 2
    assert is_mostly_english("This is an English sentence about mathematics")
    assert not is_mostly_english("这是关于数学的中文句子")


def test_first_paragraph_is_always_definition() -> None:
    assert classify_paragraph("Originated in ancient Greece.", first=True) == "DEFINITION"


def test_definition_wins_over_history_and_application_markers() -> None:
    """定义句式优先：「起源」「应用」等词出现在定义段里不得误判成历史/应用段。"""
    assert classify_paragraph("数学是研究数量、结构以及空间等概念的一门学科。") == "DEFINITION"
    assert classify_paragraph(
        "Mathematics is a field of study that discovers underlying structures."
    ) == "DEFINITION"


def test_history_method_application_scope_classification() -> None:
    assert classify_paragraph("微积分起源于十七世纪的欧洲。") == "HISTORY"
    assert classify_paragraph("Mathematics uses axioms and deductive reasoning.") == "METHOD"
    assert classify_paragraph("该理论广泛应用于工程实践。") == "APPLICATION"
    assert classify_paragraph("Its main branches of study are analysis and algebra.") == "SCOPE"


def test_select_excerpt_drops_history_and_application_keeps_definition_scope() -> None:
    text = "\n".join([
        "高等数学是比初等数学更高深的数学。",
        "微积分起源于十七世纪的欧洲，最早可追溯到古希腊。",
        "该理论广泛应用于工程实践与日常生活。",
        "它的主要分支包括微分学与积分学。",
    ])
    excerpt, diag = select_excerpt(text)
    assert "高等数学" in excerpt
    assert "分支" in excerpt
    assert "起源" not in excerpt
    assert "广泛应用于" not in excerpt
    assert diag["paras"] == 4
    assert diag["tokens"] == count_tokens(excerpt)
    assert {label for _index, label in diag["dropped"]} == {"HISTORY", "APPLICATION"}


def test_select_excerpt_respects_token_budget_and_keeps_whole_paragraphs() -> None:
    """超预算时停在段边界（整段保留优先），不产出半句。"""
    first = "定义段。" * 20
    second = "范围段。" * 200
    excerpt, diag = select_excerpt(f"{first}\n{second}", max_tokens=120)
    assert excerpt == first.strip()
    assert ("TRUNCATED_AT_PARAGRAPH_BOUNDARY" in {label for _i, label in diag["dropped"]}
            or diag["tokens"] <= 120)
    assert diag["tokens"] <= 120


def test_select_excerpt_returns_empty_for_blank_text() -> None:
    assert select_excerpt("") == ("", {"paras": 0, "kept": [], "dropped": [], "chars": 0, "tokens": 0})


def test_target_max_tokens_is_one_thousand() -> None:
    """用户 2026-12-11 裁决：单条证据 token 上限 1000（中文 1000 字 / 英文 4000 字，比例 1:4）。"""
    assert TARGET_MAX_TOKENS == 1000
