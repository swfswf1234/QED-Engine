"""习题题包 → 根题库投影（REQ-168 W2）：三段落解析与题行构造的唯一规范化点。

题包由 Axiom-Flow 写数据根 `parsed/<course>/<book>/kp/<node_id>.md`，恒定三段
（`## 题目`／`## 解答`／`## 来源`，AF `KA-53`）。本模块**只读文本**，不碰文件系统与数据库：
- `parse_exercise_pack`：按二级标题切段，缺段给空串；
- `build_exercise_question`：题包 + 工作区题行 → `qe_question` 入库项（flashcard），
  题面缺失（空段或指针句）与解答缺失（空段或占位句）返回 `None` 并给跳过原因。
解答走 `answer_back`（自评翻开可见），不进 `explanation` 与判分路径（裁决 ⑨）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_learn_exercise_sync.py
"""

from __future__ import annotations

import re
from typing import Any

EXERCISE_NO_SOLUTION_TEXT = "未配到解答"
SECTION_PROBLEM = "题目"
SECTION_SOLUTION = "解答"
SECTION_SOURCE = "来源"

SKIP_NO_PROBLEM = "skipped_no_problem"
SKIP_NO_SOLUTION = "skipped_no_solution"

# AF 读不到正文时写的一行指针（`见《书》p.7`）：不是题面，不入库。
_POINTER_PROBLEM = re.compile(r"^见《[^》]+》(?:\s*p\.\s*[0-9]{1,4}(?:\s*[–-]\s*[0-9]{1,4})?)?$")


def parse_exercise_pack(text: str) -> dict[str, str]:
    """题包正文 → 三段文本（标题行不计入正文，未出现的段给空串）。"""
    sections: dict[str, str] = {}
    current = ""
    body: list[str] = []
    for line in (text or "").splitlines():
        if line.startswith("## "):
            if current:
                sections[current] = "\n".join(body).strip()
            current = line[3:].strip()
            body = []
            continue
        if current:
            body.append(line)
    if current:
        sections[current] = "\n".join(body).strip()
    return {
        SECTION_PROBLEM: sections.get(SECTION_PROBLEM, ""),
        SECTION_SOLUTION: sections.get(SECTION_SOLUTION, ""),
        SECTION_SOURCE: sections.get(SECTION_SOURCE, ""),
    }


def is_pointer_problem(text: str) -> bool:
    """题面只是「见《书》p.X」指针句＝正文没取到（与 AF 同口径，不当成一道题）。"""
    return bool(_POINTER_PROBLEM.match((text or "").strip()))


def build_exercise_question(
    *,
    node: dict[str, Any],
    pack_text: str,
    chapter_name: str = "",
    source_kind: str = "exercise_book",
    answer_source: str = "same_page",
    book_ref: str = "",
) -> tuple[dict[str, Any] | None, str]:
    """题包 + 工作区题行 → 入库项；题面/解答缺失返回 `(None, 跳过原因)`。

    题面带「章名 + 题号」前缀：同一句话在不同章/题号下是两道题，纯题干会撞
    `(course_id, stem_hash)` 唯一键而被静默丢掉。
    """
    sections = parse_exercise_pack(pack_text)
    problem = sections[SECTION_PROBLEM]
    solution = sections[SECTION_SOLUTION]
    if not problem or is_pointer_problem(problem):
        return None, SKIP_NO_PROBLEM
    if not solution or solution.strip() == EXERCISE_NO_SOLUTION_TEXT:
        return None, SKIP_NO_SOLUTION
    label = str(node.get("name") or "").strip()
    prefix = " ".join(part for part in (chapter_name.strip(), label) if part)
    stem = f"{prefix}\n\n{problem}".strip() if prefix else problem
    source_book_id = str(node.get("source_book_id") or "")
    source_ref = {
        "node_id": str(node.get("node_id") or ""),
        "label": label,
        "chapter_id": str(node.get("parent_id") or ""),
        "chapter_name": chapter_name,
        "page": node.get("page_start"),
        "page_start": node.get("page_start"),
        "page_end": node.get("page_end"),
        "book_ref": book_ref,
        "source_book_id": source_book_id,
        "source_pages": list(node.get("source_pages") or []),
        "job_id": str(node.get("job_id") or ""),
        "gen_batch": str(node.get("gen_batch") or ""),
    }
    return (
        {
            "kind": "flashcard",
            "stem": stem,
            "answer_back": solution,
            "explanation": "",
            "difficulty": "medium",
            "kp_id": None,
            "source_kind": source_kind,
            "book_ref": book_ref,
            "source_ref": source_ref,
            "answer_source": answer_source,
            "meta": {},
        },
        "",
    )


#: 同步改列的比较列（内容未变就不发 UPDATE，重跑才能报 `unchanged` 而不是假 `updated`）。
SYNC_COMPARE_COLUMNS = (
    "stem", "answer_back", "expected_answer", "explanation", "source_kind",
    "book_ref", "source_ref", "answer_source", "difficulty", "kp_type", "meta",
)


def exercise_row_changed(existing: dict[str, Any], incoming: dict[str, Any]) -> bool:
    """两行题面内容是否有差异（JSON 列按结构比较，其余按值比较）。"""
    for column in SYNC_COMPARE_COLUMNS:
        left, right = existing.get(column), incoming.get(column)
        if isinstance(right, dict) or isinstance(right, list):
            if (left or {}) != (right or {}):
                return True
        elif (left or "") != (right or ""):
            return True
    return False


__all__ = [
    "EXERCISE_NO_SOLUTION_TEXT",
    "SKIP_NO_PROBLEM",
    "SKIP_NO_SOLUTION",
    "SYNC_COMPARE_COLUMNS",
    "build_exercise_question",
    "exercise_row_changed",
    "is_pointer_problem",
    "parse_exercise_pack",
]
