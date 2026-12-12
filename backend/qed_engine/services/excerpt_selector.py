"""
模块职责：证据摘录的段落功能筛选（保留定义/范围/方法，剔除历史/应用），按 token 预算收口。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_token_budget.py

用户 2026-12-11 裁决：检索只做「找权威源 + 精准取对应文字」，摘录要的是**概念、核心定义、
关键方向**，不是历史沿革与应用清单。段落功能判定顺序按实测误判修正过三次：
  ① 定义句式优先（避免「起源」「应用」等词把定义段误判成历史/应用）；
  ② 历史先于方法（「起源于古希腊的演绎方法」属历史段）；
  ③ 方法先于应用（英文维基数学的 axioms 段含 applied 字样，不得判成应用段）。
"""

from __future__ import annotations

import re

from qed_engine.services.token_budget import count_tokens

# 单条证据 token 上限（非强制：宁可整段保留也不切句，只在必须时按句截）。
TARGET_MAX_TOKENS = 1000
# 有文字证据时的平均目标（由「取前 N 条」+ 段落筛选共同达成）。
TARGET_AVG_TOKENS = 300
# 单段按句截断时，剩余预算低于此值就不截（避免留半句）。
MIN_KEEP_TOKENS = 60

SCOPE_PAT = re.compile(
    r"\b(?:areas? of (?:mathematics|study|knowledge)|branches? of|subfields?|sub-fields?|"
    r"subdisciplines?|consists? (?:roughly )?of|comprises?|divided into|classified into|"
    r"major (?:branches|areas|fields)|other subfields|is a branch of|is a field of study)\b"
    r"|(?:分支|子领域|学科门类|一级学科|二级学科|分为|划分为|可分为)",
    re.IGNORECASE,
)

METHOD_PAT = re.compile(
    r"\b(?:axioms?|proofs?|theorems?|deductive (?:rules|reasoning)|methodolog|"
    r"formal system|uses? (?:pure )?reason|philosophers? use|thought experiments?)\b"
    r"|(?:公理|证明|定理|演绎|方法论|形式系统|理性论证|思想实验)",
    re.IGNORECASE,
)

HISTORY_PAT = re.compile(
    r"\b(?:first appeared|ancient|etymolog|originated|centur(?:y|ies)|history of|historically|"
    r"was (?:first )?(?:developed|introduced)|began in|dates? back)\b"
    r"|(?:最早|古代|古希腊|古埃及|中世纪|世纪|文艺复兴|起源|起源于|词源|得名|可追溯)",
    re.IGNORECASE,
)

APPLICATION_PAT = re.compile(
    r"\b(?:widely used|is used in|applications? (?:of|in)|applied mathematics|"
    r"used to model|in everyday life|led to the development|contributed to|"
    r"transformed modern society|contributions? to)\b"
    r"|(?:应用于|应用数学|广泛应用于|日常生活|实际应用|推动了|促进了|"
    r"大幅提升|显著的贡献|生活水平)",
    re.IGNORECASE,
)

DEFINITION_PAT = re.compile(
    r"\b(?:is (?:a|an|the) (?:field|branch|discipline|study|science|area|subfield)|"
    r"refers to|is concerned with|is defined as|deals with)\b"
    r"|(?:是一门|是研究|是一个|指的是|指研究|属于.{0,8}科学)",
    re.IGNORECASE,
)

KEEP_LABELS = ("DEFINITION", "SCOPE", "METHOD")

# 判定优先级（同分时靠前者胜）：定义 > 历史 > 应用 > 方法 > 范围。
# 「应用」排在「方法」之前，因为英文维基数学的应用段里出现 "proof" 一词，
# 若按首命中判定会被误留（实测：axioms 段应留、applications 段应剔）。
_LABEL_PRIORITY = ("DEFINITION", "HISTORY", "APPLICATION", "METHOD", "SCOPE")


def classify_paragraph(paragraph: str, *, first: bool = False) -> str:
    """判定单段功能：首段恒为 DEFINITION；其余按**标记计数**取最高分，同分按优先级。

    早期实现按「首个命中的正则」判定，实测误判三次（「起源」误伤定义段、
    「applied」误伤 axioms 段、「proof」误留应用段）。改计数后：
    一段里出现 4 个应用标记、1 个方法标记时判应用，不再被单个词带偏。
    """
    if first:
        return "DEFINITION"
    scores = {
        "DEFINITION": len(DEFINITION_PAT.findall(paragraph)),
        "HISTORY": len(HISTORY_PAT.findall(paragraph)),
        "APPLICATION": len(APPLICATION_PAT.findall(paragraph)),
        "METHOD": len(METHOD_PAT.findall(paragraph)),
        "SCOPE": len(SCOPE_PAT.findall(paragraph)),
    }
    best = max(scores.values())
    if best == 0:
        return "DEFINITION"
    for label in _LABEL_PRIORITY:
        if scores[label] == best:
            return label
    return "DEFINITION"


def _cut_by_sentence(paragraph: str, budget_tokens: int) -> str:
    """按句边界截到预算内；找不到合适句边界就整段保留（不硬切）。"""
    sentences = re.split(r"(?<=[。！？\.\!\?])\s*", paragraph)
    out = ""
    for sentence in sentences:
        if not sentence:
            continue
        if count_tokens(out + sentence) > budget_tokens and out:
            return out.strip()
        out += sentence
    return out.strip()


def select_excerpt(text: str, max_tokens: int = TARGET_MAX_TOKENS) -> tuple[str, dict]:
    """保留 DEFINITION / SCOPE / METHOD，剔除 HISTORY / APPLICATION，按 token 预算收口。

    返回 (摘录, 诊断)；诊断含 kept/dropped 段落标号与 token/字符数，供人工复核与复算。
    """
    paragraphs = [p.strip() for p in re.split(r"\n+", text or "") if p.strip()]
    if not paragraphs:
        return "", {"paras": 0, "kept": [], "dropped": [], "chars": 0, "tokens": 0}

    labels = [classify_paragraph(p, first=(i == 0)) for i, p in enumerate(paragraphs)]
    keep_index = [i for i, label in enumerate(labels) if label in KEEP_LABELS]
    dropped = [(i, labels[i]) for i in range(len(paragraphs)) if i not in keep_index]

    picked: list[str] = []
    used = 0
    for i in keep_index:
        paragraph = paragraphs[i]
        cost = count_tokens(paragraph)
        if used + cost <= max_tokens:
            picked.append(paragraph)
            used += cost
            continue
        # 超预算：已选到内容就停在段边界（整段保留优先）；否则对单段按句截。
        if picked:
            dropped.append((i, "TRUNCATED_AT_PARAGRAPH_BOUNDARY"))
            break
        remain = max_tokens - used
        if remain >= MIN_KEEP_TOKENS:
            picked.append(_cut_by_sentence(paragraph, remain))
            dropped.append((i, "TRUNCATED_BY_SENTENCE"))
        break

    excerpt = "\n".join(x for x in picked if x).strip()
    return excerpt, {
        "paras": len(paragraphs),
        "kept": [i for i in keep_index if i < len(paragraphs) and paragraphs[i] in picked],
        "dropped": dropped,
        "chars": len(excerpt),
        "tokens": count_tokens(excerpt),
    }
