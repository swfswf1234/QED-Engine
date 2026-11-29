"""课程级知识点合并：LLM 提案的提示词、确定性校验与落笔（REQ-162 W3／W4）。

模块职责：把「标准本目录 + 其余教材成品 + 共享表现行」组装成一次受限的归并判定，模型只
回答 `add`／`modify`／`delete` 三类操作；操作在落笔前经闭集与身份校验（模型的裁量不越过
这里），`delete` 按 R4 只并入目标或置 `rejected`，永不物删。身份解析序与提升腿同形：
`from_detail_id` → `meta.merge.sources` → `meta.merge.key` → 新建。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/api/learn.py、backend/qed_engine/services/learn/knowledge.py
隔离铁律：默认测试走内存主表与替身模型，不写运行数据库、不访问公网。
关联测试：tests/test_learn_merge.py
"""

from __future__ import annotations

import json
import re
from typing import Any

from qed_engine.services.learn.base import LearnConflict
from qed_engine.services.learn.knowledge import (
    CONFIRM_CONFIRMED,
    CONFIRM_REJECTED,
    CONFIRM_UNCONFIRMED,
    KP_TYPES,
    merge_anchors,
    merge_key,
    merge_sources,
)

MERGE_OPS = ("add", "modify", "delete")
MERGE_SCOPES = ("chapter", "point")
MAX_OPS = 400
# 单轮提示词的候选点／独占章上限：来源本合计数百个点、数十个独占章，一轮装不下就留到下一轮
# （落笔后已入表的行不再出现在候选里，逐轮收敛）。9B 单活实测：call 1386 提示词 9797 字符、
# 505s、finish_reason=length、零落笔；call 1385 提示词 6970 字符、响应 9556 字符、成功。
# 故同时压提示词（标准点只列候选所涉章）与输出（章 12／点 28 一档），给思考段留出窗内余量。
MERGE_PROMPT_POINT_CAP = 28
MERGE_PROMPT_CHAPTER_CAP = 12
_NAME_LIMIT = 500
_SUMMARY_LIMIT = 1000
_REQUIREMENT_LIMIT = 800
_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)

SYSTEM = (
    "你是课程知识点梳理的主笔。你读标准本目录与其余教材的目录，交出一份让学习者能顺着走完"
    "一门课的课程脉络。只输出一个 JSON 对象，不写解释、不使用 Markdown。"
    "判定以数学对象为准，不以章节标题的字面为准。"
)

_PROMPT_HEAD = """任务：把各来源教材的目录并入课程标准骨架（标准本），得到一份课程级知识脉络。

## 什么样的梳理是好梳理（先读这一节）
- 一门课只有一条主线：章是学习者要依次走过的台阶，知识点是每级台阶上真正要掌握的对象。
- 同一个数学对象只出现一次。教材之间往往只是叫法、粒度不同：同物异名以标准本的名字为准
  （异名与多来源由系统自动记入，不必你写），标准本把两件事写成一条、来源本拆成两条时按概念收紧。
- 标准本没有、来源本确实讲了的对象要补进来；节标题、习题、附录、索引不是知识点。
- 点的类型按它要求学习者做什么来判断，只能取 {types}。
- 名称用教材里的数学名，能独立看懂，不加「§」「1.」这类编号前缀。
- 正例：来源「§1 确界原理」与标准「上确界原理」讲同一件事 → 并入，不新增；
  来源「柯西收敛准则」标准本没有 → 新增到所属章下；
  来源整章「反常积分」标准本没有同物章 → 新增该章，其下点下一轮再建。
- 先想清楚「这门课应该长成什么样」，再逐条落成操作；宁缺毋滥，不为凑数而新增。

## 输出格式
返回 JSON：{{"ops":[{{"op":"add|modify|delete","scope":"chapter|point", ...}}]}}
- add：scope=chapter 时给 name、source（book_id,node_id,page_start,page_end）；
  scope=point 时给 parent_kp_id（下表中的标准章 kp_id，或同一提案里 add 的章名）、name、source，
  可选 summary 与 type。
- modify：target_kp_id（下表里的 kp_id）、name?／summary?／type?
- delete：target_kp_id（下表里的 kp_id）、merge_into_kp_id（并入目标；不填＝置驳回）

## 机械契约（越界项会被系统拒收）
1. 「来源候选点」与「来源独占章」都不在共享表中，只能 add 或跳过；对它们用 delete／modify 一律无效。
2. delete／modify 的 target 只能是下表中出现的 kp_id。
3. 人工已确认的行不改；本轮独占章只做章层 add；名称≤500 字，不改标准行的权威名。

{requirement}## 标准章与标准点（表内 kp_id 可直接作 target／parent_kp_id；候选未涉及的章只给点数）
{standard}

## 来源候选点（未入表；已按目标标准章分组；p起-止＝来源页窗）
{candidates}

## 来源独占章（未入表；本轮只 add 章，不列其下点）
{chapters}
"""

_REQUIREMENT_SECTION = """## 本轮人工要求（优先于上面的通用偏好；不得越过机械契约）
{requirement}

"""


def _fmt_standard(
    chapters: list[dict[str, Any]], focus_ids: set[str]
) -> str:
    """标准章清单：候选所涉章列全部点名，其余章只给点数（省提示词预算，不丢章名）。"""
    lines: list[str] = []
    for chapter in chapters:
        points = chapter.get("points") or []
        kp_id = str(chapter.get("kp_id") or "")
        if kp_id in focus_ids:
            names = "／".join(
                f"{point.get('kp_id') or ''}｜{point.get('name') or ''}"
                for point in points[:80]
            )
            lines.append(f"- {kp_id}｜{chapter['name']}｜点：{names or '（无）'}")
        else:
            lines.append(f"- {kp_id}｜{chapter['name']}｜点 {len(points)} 个")
    return "\n".join(lines) or "（无）"


def _fmt_candidates(groups: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    budget = MERGE_PROMPT_POINT_CAP
    for group in groups:
        if budget <= 0:
            break
        lines.append(f"### 目标标准章 {group['chapter_kp_id']}｜{group['chapter_name']}")
        for item in group.get("points") or []:
            if budget <= 0:
                break
            lines.append(
                f"- 来源点 {item['book_id']}／{item['node_id']}｜{item['name']}"
                f"｜p{item.get('page_start') or 0}-{item.get('page_end') or 0}"
            )
            budget -= 1
    return "\n".join(lines) or "（无）"


def _fmt_chapters(items: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for item in items[:MERGE_PROMPT_CHAPTER_CAP]:
        lines.append(
            f"- 来源章 {item['book_id']}／{item['node_id']}｜{item['name']}"
            f"｜p{item.get('page_start') or 0}-{item.get('page_end') or 0}"
            f"｜点 {len(item.get('points') or [])} 个"
        )
    rest = len(items) - MERGE_PROMPT_CHAPTER_CAP
    if rest > 0:
        lines.append(f"（其余 {rest} 章留到下一轮）")
    return "\n".join(lines) or "（无）"


def build_prompt(
    standard: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    unmapped_chapters: list[dict[str, Any]],
    requirement: str | None = None,
) -> str:
    """证据 → 提示词；候选只含「未在共享表里找到身份」的行（收敛模型裁量面）。"""
    wanted = _text(requirement, _REQUIREMENT_LIMIT)
    return _PROMPT_HEAD.format(
        types="／".join(KP_TYPES),
        requirement=_REQUIREMENT_SECTION.format(requirement=wanted) if wanted else "",
        standard=_fmt_standard(
            standard, {str(group.get("chapter_kp_id") or "") for group in candidates}
        ),
        candidates=_fmt_candidates(candidates),
        chapters=_fmt_chapters(unmapped_chapters),
    )


def propose(
    settings: Any,
    *,
    standard: list[dict[str, Any]],
    groups: list[dict[str, Any]],
    unmapped: list[dict[str, Any]],
    requirement: str | None = None,
) -> dict[str, Any]:
    """调文字槽取归并提案；上游失败或输出非法一律抛错（R3 甲：失败不半写）。"""
    from qed_engine.services.llm.gateway import call_text

    result = call_text(
        settings,
        prompt=build_prompt(standard, groups, unmapped, requirement),
        system=SYSTEM,
        # 一轮最多 MERGE_PROMPT_POINT_CAP 条点行或 MERGE_PROMPT_CHAPTER_CAP 条章行；
        # 6000 与 9B 的窗内余量匹配（提示词压缩后输出仍可能含思考段）。
        max_tokens=6000,
        response_format="json",
        service="learn_kp_merge",
        task="merge",
        step="proposal",
    )
    if not result.get("success"):
        raise LearnConflict(f"归并判定没有完成：{str(result.get('error') or '无返回')[:120]}")
    ops = parse_ops(str(result.get("reply") or ""))
    return {
        "ops": ops,
        "model_ref": str(result.get("call_id") or result.get("model") or "")[:64],
    }


_OPENERS = {"(": ")", "[": "]", "{": "}"}
_CLOSERS = {")": "(", "]": "[", "}": "{"}


def _close_unclosed(text: str) -> str | None:
    """只在「右括号来早了／来少了」时补齐（真机 call 1387：最后一个 op 少一枚 `}`，
    尾形 `...page_end":0}]}`）。

    逐字符扫描（认得字符串与转义）：`]`／`}` 撞上未闭合的 `{` 时按「对象忘闭合」补一枚
    `}` 再继续；其它错配或结束时仍在字符串里返回 None——半截字符串不猜内容，交回调用方
    判无效；缺逗号等结构错误补尾也救不了，json 会再抛。
    """
    out: list[str] = []
    stack: list[str] = []
    in_str = False
    escaped = False
    for ch in text:
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in _OPENERS:
            stack.append(ch)
        elif ch in _CLOSERS:
            while stack and stack[-1] != _CLOSERS[ch]:
                if stack[-1] != "{":
                    return None
                stack.pop()
                out.append("}")
            if not stack:
                return None
            stack.pop()
        out.append(ch)
    if in_str or escaped:
        return None
    out.append("".join(_OPENERS[ch] for ch in reversed(stack)))
    return "".join(out)


def parse_ops(reply: str) -> list[dict[str, Any]]:
    """从模型回复里取 `ops` 数组：容忍代码围栏、前后噪声与尾部缺右括号，其它形状判无效。"""
    text = str(reply or "").strip()
    fenced = _FENCE.search(text)
    if fenced:
        text = fenced.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise LearnConflict("归并提案不是 JSON 对象")
    raw = text[start : end + 1]
    try:
        body = json.loads(raw)
    except ValueError as exc:
        repaired = _close_unclosed(raw)
        if repaired is None:
            raise LearnConflict(f"归并提案 JSON 无法解析：{exc}") from exc
        try:
            body = json.loads(repaired)
        except ValueError as exc2:
            raise LearnConflict(f"归并提案 JSON 无法解析：{exc2}") from exc2
    ops = body.get("ops") if isinstance(body, dict) else None
    if not isinstance(ops, list):
        raise LearnConflict("归并提案缺少 ops 数组")
    if len(ops) > MAX_OPS:
        raise LearnConflict(f"归并提案超过 {MAX_OPS} 条上限")
    return [op for op in ops if isinstance(op, dict)]


def _text(value: Any, limit: int = _NAME_LIMIT) -> str:
    return str(value or "").strip()[:limit]


def validate_ops(
    ops: list[dict[str, Any]],
    *,
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """闭集与身份校验：返回 (可落笔操作, 拒收清单)；模型说的 target 必须真在课程里。

    同一提案里新增的章可作点行的父级：按章名归并键预登记，落笔时换成新建行的 `kp_id`
    （`parent_name` 键承载这层指认，不猜顺序）。
    """
    by_id = {str(row.get("kp_id") or ""): row for row in rows}
    chapter_adds = {
        merge_key(_text(op.get("name"))): _text(op.get("name"))
        for op in ops
        if str(op.get("op") or "") == "add"
        and str(op.get("scope") or "") == "chapter"
        and _text(op.get("name"))
    }
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, op in enumerate(ops):
        kind = str(op.get("op") or "")
        scope = str(op.get("scope") or "")
        if kind not in MERGE_OPS or scope not in MERGE_SCOPES:
            rejected.append({"index": index, "reason": "op／scope 不在闭集内"})
            continue
        target = str(op.get("target_kp_id") or "")
        row = by_id.get(target)
        if kind in ("modify", "delete"):
            if row is None:
                rejected.append({"index": index, "reason": f"目标不存在：{target}"})
                continue
            if str(row.get("node_kind") or "") != scope:
                rejected.append({"index": index, "reason": "scope 与目标行类型不符"})
                continue
            if str(row.get("confirm_state") or "") == CONFIRM_CONFIRMED:
                rejected.append({"index": index, "reason": "人工已确认的行不改"})
                continue
            if str(row.get("confirm_state") or "") == CONFIRM_REJECTED:
                accepted.append({**op, "op": "noop", "reason": "目标已是驳回态"})
                continue
        if kind == "modify":
            fields: dict[str, Any] = {}
            if op.get("name") is not None:
                name = _text(op.get("name"))
                if not name:
                    rejected.append({"index": index, "reason": "name 为空"})
                    continue
                fields["name"] = name
            if op.get("summary") is not None:
                fields["summary"] = _text(op.get("summary"), _SUMMARY_LIMIT)
            if op.get("type") is not None:
                if str(op["type"]) not in KP_TYPES or scope != "point":
                    rejected.append({"index": index, "reason": "type 不合法或不属于 point"})
                    continue
                fields["type"] = str(op["type"])
            if not fields:
                rejected.append({"index": index, "reason": "modify 没有可改字段"})
                continue
            accepted.append({**op, "target_kp_id": target, "fields": fields})
            continue
        if kind == "delete":
            into = str(op.get("merge_into_kp_id") or "")
            if into:
                target_row = by_id.get(into)
                if target_row is None or into == target:
                    rejected.append({"index": index, "reason": "并入目标不存在或指向自身"})
                    continue
                if str(target_row.get("node_kind") or "") != scope:
                    rejected.append({"index": index, "reason": "并入目标类型不同"})
                    continue
            accepted.append({**op, "target_kp_id": target, "merge_into_kp_id": into})
            continue
        name = _text(op.get("name"))
        if not name:
            rejected.append({"index": index, "reason": "add 的 name 为空"})
            continue
        parent = str(op.get("parent_kp_id") or "")
        parent_name = ""
        if scope == "point":
            parent_row = by_id.get(parent)
            if parent_row is not None:
                if str(parent_row.get("node_kind") or "") != "outline":
                    rejected.append({"index": index, "reason": "add point 的父级不是目录行"})
                    continue
            else:
                parent_name = chapter_adds.get(merge_key(parent), "")
                if not parent_name:
                    rejected.append({"index": index, "reason": "add point 的父级不是目录行"})
                    continue
        if op.get("type") is not None and (
            str(op["type"]) not in KP_TYPES or scope != "point"
        ):
            rejected.append({"index": index, "reason": "type 不合法或不属于 point"})
            continue
        accepted.append({
            **op,
            "name": name,
            "summary": _text(op.get("summary"), _SUMMARY_LIMIT),
            "parent_kp_id": parent,
            **({"parent_name": parent_name} if parent_name else {}),
            "source": {
                "book_id": _text((op.get("source") or {}).get("book_id"), 128),
                "node_id": _text((op.get("source") or {}).get("node_id"), 128),
                "page_start": int((op.get("source") or {}).get("page_start") or 0),
                "page_end": int((op.get("source") or {}).get("page_end") or 0),
            },
        })
    return accepted, rejected


def _merge_meta(row: dict[str, Any], **updates: Any) -> dict[str, Any]:
    meta = dict(row.get("meta") or {})
    merge = dict(meta.get("merge") or {})
    merge.update(updates)
    meta["merge"] = merge
    return meta


def apply_ops(
    store: Any,
    ops: list[dict[str, Any]],
    *,
    course_id: str,
    coords: dict[str, str],
    standard_book_id: str,
    chapter_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    """逐条落笔（R4 甲）：add 建行、modify 白名单改列、delete 并入或驳回；不物删。"""
    labels = chapter_labels or {}
    stats = {
        "chapters": {"added": 0, "modified": 0, "merged": 0, "rejected": 0, "noop": 0},
        "points": {"added": 0, "modified": 0, "merged": 0, "rejected": 0, "noop": 0},
        "books": {},
    }
    applied: list[dict[str, Any]] = []
    created_chapters: dict[str, str] = {}
    chapter_adds = [
        op for op in ops
        if str(op.get("op") or "") == "add" and str(op.get("scope") or "") == "chapter"
    ]
    rest = [
        op for op in ops
        if not (str(op.get("op") or "") == "add" and str(op.get("scope") or "") == "chapter")
    ]
    for op in [*chapter_adds, *rest]:
        kind = str(op.get("op") or "")
        scope = str(op.get("scope") or "")
        if scope not in MERGE_SCOPES:
            continue
        bucket = stats["chapters" if scope == "chapter" else "points"]
        if kind == "noop":
            bucket["noop"] += 1
            continue
        try:
            if kind == "add":
                row = _apply_add(
                    store, op, scope=scope, course_id=course_id, coords=coords,
                    standard_book_id=standard_book_id, created_chapters=created_chapters,
                )
                bucket["added"] += 1
            elif kind == "modify":
                target = store.get_point(str(op["target_kp_id"]))
                fields = dict(op.get("fields") or {})
                old = {key: target.get(key) for key in fields}
                meta = _merge_meta(target)
                meta["merge"]["prev"] = {**(meta["merge"].get("prev") or {}), **old}
                fields["meta"] = meta
                row = store.patch_point(str(op["target_kp_id"]), **fields)
                bucket["modified"] += 1
            else:
                row = _apply_delete(store, op, scope=scope)
                bucket["merged" if op.get("merge_into_kp_id") else "rejected"] += 1
        except Exception as exc:  # noqa: BLE001 - 逐条隔离：一条失败不抹掉前序成功
            applied.append({"op": kind, "scope": scope, "ok": False,
                            "target_kp_id": op.get("target_kp_id"), "reason": str(exc)[:160]})
            continue
        book = str((op.get("source") or {}).get("book_id") or "")
        if book:
            entry = stats["books"].setdefault(book, {"ops": 0})
            entry["ops"] += 1
        applied.append({
            "op": kind, "scope": scope, "ok": True,
            "target_kp_id": row.get("kp_id"), "name": row.get("name"),
            "chapter": labels.get(str(row.get("parent_kp_id") or ""), ""),
        })
    return {**stats, "applied": applied}


def _apply_add(
    store: Any,
    op: dict[str, Any],
    *,
    scope: str,
    course_id: str,
    coords: dict[str, str],
    standard_book_id: str,
    created_chapters: dict[str, str],
) -> dict[str, Any]:
    source = op.get("source") or {}
    book_id = str(source.get("book_id") or "")
    node_id = str(source.get("node_id") or "")
    page_start = int(source.get("page_start") or 0)
    page_end = int(source.get("page_end") or page_start)
    name = str(op.get("name") or "")
    if scope == "chapter":
        tree = [{
            "name": name, "page_start": page_start, "page_end": page_end,
            "node_id": node_id, "anchors": [{"kind": "book", "ref_id": book_id, "page": page_start}],
        }]
        result = store.upsert_outline(
            course_id, book_id, tree,
            domain_id=coords.get("domain_id", ""), domain_label=coords.get("domain_label", ""),
            course_label=coords.get("course_label", ""), standard_book_id=standard_book_id,
        )
        kp_id = str((result.get("ids") or [""])[0])
        if kp_id:
            created_chapters[merge_key(name)] = kp_id
        return store.get_point(kp_id)
    key = merge_key(name)
    parent = str(op.get("parent_kp_id") or "")
    if op.get("parent_name"):
        # 同一提案里新增的章：按归并键入表取真实行 id（章先落笔，见 apply_ops 排序）
        parent = created_chapters.get(merge_key(str(op["parent_name"])), "") or parent
    return store.add_point(
        course_id=course_id,
        name=name,
        parent_kp_id=parent or None,
        confirm_state=CONFIRM_UNCONFIRMED,
        type=str(op["type"]) if op.get("type") else None,
        summary=str(op.get("summary") or ""),
        from_detail_id=node_id,
        anchors=[{"kind": "book", "ref_id": book_id, "page": page_start}] if book_id else [],
        source_ref={"kind": "book", "ref_id": book_id, "page_start": page_start,
                    "page_end": page_end},
        meta={"merge": {
            "key": key,
            "sources": [{"book_id": book_id, "node_id": node_id}] if book_id and node_id else [],
            **({"standard_book_id": standard_book_id} if standard_book_id else {}),
        }},
        **coords,
    )


def _apply_delete(store: Any, op: dict[str, Any], *, scope: str) -> dict[str, Any]:
    source = store.get_point(str(op["target_kp_id"]))
    into = str(op.get("merge_into_kp_id") or "")
    if into:
        target = store.get_point(into)
        aliases = list(target.get("aliases") or [])
        for name in [source.get("name"), *(source.get("aliases") or [])]:
            name = str(name or "")
            if name and name != target.get("name") and name not in aliases:
                aliases.append(name)
        anchors = merge_anchors(target.get("anchors") or [], source.get("anchors") or [])
        meta = _merge_meta(target)
        sources = list(meta["merge"].get("sources") or [])
        for item in ((source.get("meta") or {}).get("merge") or {}).get("sources") or []:
            sources = merge_sources(sources, str(item.get("book_id") or ""),
                                    str(item.get("node_id") or ""))
        meta["merge"]["sources"] = sources
        store.patch_point(
            into, aliases=aliases, anchors=anchors, meta=meta,
        )
    merged_meta = _merge_meta(source)
    merged_meta["merge"]["merged_into"] = into or None
    merged_meta["merge"]["prev_state"] = source.get("confirm_state")
    # 机器只置隐藏位，不写人工驳回位（ADR 0027 / REQ-200）：confirm_state 保持源值。
    return store.patch_point(str(op["target_kp_id"]), hidden=1, meta=merged_meta)
