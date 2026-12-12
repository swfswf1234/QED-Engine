"""
模块职责：token 估算与长度口径统一（检索证据摘录的预算单位）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_token_budget.py

用户 2026-12-11 裁决：长度按 **token** 计，不按字符计——字符数对中英文不等价
（英文 1 词≈5–6 字符却只算 1.3 token）。估算规则无需分词器、可复算：
中日韩字符 1.0 / 英文数字词 1.3 / 标点与空白 0.25。
"""

from __future__ import annotations

import re

_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_WORD = re.compile(r"[A-Za-z0-9]+(?:['\-][A-Za-z0-9]+)*")
_PUNCT = re.compile(r"[^\w\s\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def count_tokens(text: str) -> int:
    """估算 token 数（确定性、可复算、无外部依赖）。"""
    if not text:
        return 0
    cjk = len(_CJK.findall(text))
    words = len(_WORD.findall(text))
    punct = len(_PUNCT.findall(text))
    return int(round(cjk * 1.0 + words * 1.3 + punct * 0.25))


def count_cjk(text: str) -> int:
    """中文字符数（用于区分中英文证据）。"""
    return len(_CJK.findall(text))


def is_mostly_english(text: str) -> bool:
    """英文词数超过中文两倍即视为英文正文。"""
    return len(_WORD.findall(text)) > count_cjk(text) * 2
