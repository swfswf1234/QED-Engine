"""学习域路由（/api/v1/learn/*，37 端点）：v1.0 三表口径的 8900 自有域（非透传）。

模块职责：课程引用式注册（course 行直接引用共享 `qed_course.course_id`，ADR 0026 D4）、
知识点终态与质性门（kp 行）、派生进度与门游标只读；知识点体系（星图聚合、point 行直登记
与跨课程检索、长文正文按 `narrative_ref` 读文件、章/条注解按需生成、outline 整树幂等替换
与归属移动、在册梳理成品→主表的提升同步腿）；练习与复习（**领域选题计划**（进度门＋简单可用
序）与**单题按需解答**、题源书目透传、批量入库幂等跳重、题面敏感列投影、作答同事务判分、
到期队列由作答流水重放、错题本派生查询与纯人工位）。
单元树族与编译族、候选池族已随 ADR 0026 D1/D2 退出：知识点序列＝主表 point 行的读时投影
（派生键 `kp:{kp_id}`，零物化），多角度叙述与长文指针改由主表 `angles`／`narrative_ref` 承载。
错误包络：8900 自有校验=中文纯文本 detail（api-contracts 通用约定）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_learn.py、tests/test_learn_knowledge.py、tests/test_learn_practice.py、
tests/test_learn_practice_plan.py
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator
from qed_engine.api.axiom import kp_toc_pages
from qed_engine.clients.axiom_client import API_PREFIX, AxiomError
from qed_engine.services.learn import annotations as learn_annotations
from qed_engine.services.learn import mastery
from qed_engine.services.learn import merge as learn_merge
from qed_engine.services.learn.base import (
    KP_TARGET,
    LearnConflict,
    LearnNotFound,
    derive_books_progress,
    derive_progress,
)
from qed_engine.services.learn.exercise import (
    SKIP_NO_PROBLEM,
    SKIP_NO_SOLUTION,
    build_exercise_question,
)
from qed_engine.services.learn.knowledge import (
    CONFIRM_CONFIRMED,
    CONFIRM_STATES,
    CONFIRM_UNCONFIRMED,
    KP_TYPES,
    PLANE_BOOK,
    PLANE_COURSE,
    covered_books,
    merge_anchors,
    merge_key,
    norm_key,
)
from qed_engine.services.learn.practice import (
    ANSWER_SOURCES,
    ATTEMPT_ORIGINS,
    DEFAULT_MAX_TASKS,
    DIFFICULTIES,
    PLAN_FETCH_LIMIT,
    PLAN_MAX_ITEMS,
    QUESTION_KINDS,
    QUESTION_TYPES,
    RETIRED_FILTERS,
    SCORE_TRENDS,
    SELF_RESULTS,
    SOURCE_KINDS,
    build_practice_plan,
    has_solution,
    public_question,
    solution_view,
)

logger = logging.getLogger("qed_engine.learn")

router = APIRouter(prefix="/api/v1/learn", tags=["learn"])

KINDS = ("book", "af_version", "knowledge")
# 教程套面向对象（qt_knowledge.position 五档）中文口径（书架清单卡片徽章）
POSITION_LABELS = {
    "beginner": "入门",
    "intermediate": "进阶",
    "advanced": "深入",
    "comprehensive": "综合",
    "elective": "选修",
}
# 星图未归 track 的兜底簇名
STARMAP_UNSORTED_TRACK = "未归类"
# 三域存储懒挂载的重试窗口（判例 DEFECT-009）：瞬断恢复后无需重启进程即可自愈
KNOWLEDGE_MOUNT_RETRY_SECONDS = 60.0
LEARN_MOUNT_RETRY_SECONDS = 60.0
PRACTICE_MOUNT_RETRY_SECONDS = 60.0
# 练习选题的课程级门例外档（REQ-130 §B1）：领域内的地基课恒解锁，取值＝共享目录 `qed_course.stage`
PRACTICE_BASIC_STAGE = "基础"
# 注解条级腿的新落点（ADR 0026 D10）：生成用途 → 主表 `angles[].angle`（六词闭集内的既有值）
PART_ANGLES: dict[str, str] = {"annotation": "explanation"}
# 长文正文双闸（D5）：只允许数据根内 `parsed/**`，正文不落库
NARRATIVE_ALLOWED_PREFIX = "parsed"
NARRATIVE_MAX_BYTES = 512_000
# 教材角色判据（T5，2026-10-31 裁）：`qt_books.roles` 里的教材角色值——只有它才进课程学习面
TEXTBOOK_ROLE = "textbook"


class ResourceRef(BaseModel):
    kind: str
    ref_id: str
    label: str
    dismissed: bool = False

    @field_validator("kind")
    @classmethod
    def _kind_closed(cls, v: str) -> str:
        if v not in KINDS:
            raise ValueError(f"kind 必须是 {KINDS} 之一")
        return v

    @field_validator("ref_id", "label")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("ref_id/label 不可为空")
        return v


class CourseCreateBody(BaseModel):
    """把学习课程加入学习面＝插一枚 course 行，`course_id` 即共享表主键（D4：无独立 ID）。

    `extra=forbid`＝owner 等存储列不可由请求侧指定（D7：所有权只由服务端注入）。
    """

    model_config = {"extra": "forbid"}

    course_id: str = Field(min_length=1)
    resources: list[ResourceRef] = Field(min_length=1)
    kp_path: list[str] = Field(default_factory=list)
    learner_note: str = ""


class CoursePatchBody(BaseModel):
    """课程行白名单（extra=forbid）：名称/领域/坐标列不在学习表，改这些归共享表写面。"""

    model_config = {"extra": "forbid"}

    status: Literal["active", "paused", "done"] | None = None
    resources: list[ResourceRef] | None = None
    kp_path: list[str] | None = None
    learner_note: str | None = None


class ProgressBody(BaseModel):
    """勾选落笔（kp 行终态位）：`pending`＝撤销，附带学习者备注。"""

    model_config = {"extra": "forbid"}

    kp_id: str = Field(min_length=1)
    status: Literal["done", "skipped", "pending"]
    note: str = Field(default="", max_length=2000)


# ---------- 学习域存储挂载与守卫 ----------


def _store(request: Request) -> Any:
    store = getattr(request.app.state, "learn_store", None)
    if store is None:
        store = _mount_learn_store(request.app)
    if store is None:
        raise HTTPException(status_code=503, detail="学习域存储不可用（数据库离线且无注入存储）")
    return store


def _optional_learn(request: Request) -> Any | None:
    """学习记录可得性探测（知识点面的读侧便利）：不可得返回 None，知识点面照常出主数据。"""
    store = getattr(request.app.state, "learn_store", None)
    if store is not None:
        return store
    try:
        return _mount_learn_store(request.app)
    except Exception:  # noqa: BLE001 - 学习腿只是序列与勾选位，不可达时不拦知识点检索
        return None


def _mount_learn_store(app: Any) -> Any | None:
    """`qe_learning` 懒接入：首个 /learn 课程请求幂等建表并挂载（判例 DEFECT-009）。

    启动路径不触碰 MySQL（隔离铁律：测试 create_app 不连真实库）；未配置密码直接降级。
    建表失败只锁 `LEARN_MOUNT_RETRY_SECONDS` 秒。
    """
    store = getattr(app.state, "learn_store", None)
    if store is not None:
        return store
    settings = app.state.settings
    if not settings.qed_db_password.get_secret_value():
        return None
    if time.monotonic() < getattr(app.state, "learn_store_retry_after", 0.0):
        return None
    from qed_engine.services.learn import base as learn_store_module

    try:
        learn_store_module.ensure_tables(settings)
    except Exception as exc:  # noqa: BLE001 - 数据库不可达：短窗降级，不阻塞其他端点
        app.state.learn_store_retry_after = time.monotonic() + LEARN_MOUNT_RETRY_SECONDS
        logger.warning(
            "学习记录表建表跳过（数据库不可达），%.0fs 后重试：%s",
            LEARN_MOUNT_RETRY_SECONDS,
            type(exc).__name__,
        )
        return None
    app.state.learn_store_retry_after = 0.0
    app.state.learn_store = learn_store_module.MySQLLearnStore(settings)
    return app.state.learn_store


def _guard(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except LearnNotFound as exc:
        raise HTTPException(status_code=404, detail=f"学习域实体不存在：{exc}") from exc
    except LearnConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


# ---------- 知识点序列的读时投影（§V2.3：派生键 `kp:{kp_id}`，零物化） ----------


def _order_key(row: dict[str, Any]) -> tuple[int, str, str]:
    """章序/知识点序统一口径：有 `order_hint` 者在前，其余按创建序。"""
    hint = row.get("order_hint")
    return (
        hint if isinstance(hint, int) else 9999,
        str(row.get("created_at") or ""),
        str(row.get("kp_id") or ""),
    )


def _resolve_window(
    point: dict[str, Any], chain: list[dict[str, Any]], default_ref_id: str
) -> tuple[dict[str, Any] | None, str]:
    """取材页窗三级回落：知识点自身 → 来源锚点页 → 所属章页窗（整章呈现由 window_source 标注）。"""
    ref = point.get("source_ref") or {}
    if ref.get("page_start") or ref.get("page_end"):
        return {**ref, "ref_id": ref.get("ref_id") or default_ref_id}, "point"
    anchors = [a for a in (point.get("anchors") or []) if isinstance(a, dict) and a.get("page")]
    if anchors:
        pages = [int(a["page"]) for a in anchors]
        return (
            {
                "kind": "book",
                "ref_id": anchors[0].get("ref_id") or default_ref_id,
                "page_start": min(pages),
                "page_end": max(pages),
            },
            "anchor",
        )
    for node in reversed(chain):
        src = node.get("source_ref") or {}
        if src.get("page_start") or src.get("page_end"):
            return {**src, "ref_id": src.get("ref_id") or default_ref_id}, "chapter"
    return None, ""


def _point_and_chain(
    point: dict[str, Any], by_kp: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    chain: list[dict[str, Any]] = []
    parent = point.get("parent_kp_id")
    while parent:
        node = by_kp.get(str(parent))
        if node is None:
            break
        chain.append(node)
        if node.get("depth") == 1:
            break
        parent = node.get("parent_kp_id")
    return point, chain


def _course_tree(
    request: Request, store: Any, course: dict[str, Any], book: str | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """课程学习序列＝**书目层** point 行 × 章(outline) 的读时投影 + kp 行落笔态。

    三级形态沿用 M6：知识点归属折叠到所属章（`parent_kp_id` 为空的未归档知识点不进推进序列，
    整理归文档分析处理面）；`kp_path` 非空时按学习者给定的顺序重排，未列入者按默认序垫尾。
    `book` 给定时只读该书的书目层；缺省读本课全部书目层（书架逐本计数需要全量）。
    单读源（ADR 0030 D4 / REQ-201）：只读书目层，书目层为空即空序列，不回落课程层；
    未整理的书由书架灰卡不可进承载（stage=none/curating）。
    """
    rows = store.kp_rows()
    knowledge = _optional_knowledge(request)
    course_id = str(course["learn_course_id"])
    if knowledge is None:
        return [], [], rows
    outline_rows = knowledge.list_outline(
        course_id, book, exclude_rejected=True, plane=PLANE_BOOK
    )
    points, _total = knowledge.list_points(
        course_id=course_id, kind="point", plane=PLANE_BOOK, book=book,
        limit=5000, exclude_rejected=True,
    )
    by_kp = {str(row["kp_id"]): row for row in outline_rows}
    book_refs = [
        str(r.get("ref_id") or "")
        for r in (course.get("resources") or [])
        if str(r.get("kind") or "") == "book"
    ]
    course_ref = book_refs[0] if book_refs else ""
    chapters = sorted((row for row in outline_rows if row.get("depth") == 1), key=_order_key)
    nested = [
        (
            chapter,
            sorted(
                [
                    (point, chain)
                    for point, chain in (_point_and_chain(p, by_kp) for p in points)
                    if chain and chain[-1]["kp_id"] == chapter["kp_id"]
                ],
                key=lambda pair: _order_key(pair[0]),
            ),
        )
        for chapter in chapters
    ]
    units: list[dict[str, Any]] = []
    chapter_out: list[dict[str, Any]] = []
    seq = 0
    for chapter, members in nested:
        chapter_key = f"kp:{chapter['kp_id']}"
        chapter_books = sorted(covered_books(chapter)) or ([course_ref] if course_ref else [])
        chapter_out.append(
            {
                **_point_out(chapter),
                "unit_id": chapter_key,
                "point_count": len(members),
                # 归本位随投影给出：章被哪几本书的目录覆盖（合并后可能多本）
                "book_refs": chapter_books,
                # 章级注解成品位：进场一次随目录直读，缺失由前端出「生成」入口
                "key_points": list((chapter.get("meta") or {}).get("chapter_key_points") or []),
            }
        )
        for point, chain in members:
            point_books = sorted(covered_books(point) | set(chapter_books))
            default_ref = point_books[0] if point_books else ""
            source_ref, window_source = _resolve_window(point, chain, default_ref)
            units.append(
                {
                    **_point_out(point),
                    "unit_id": f"kp:{point['kp_id']}",
                    "parent_id": chapter_key,
                    "chapter_kp_id": chapter["kp_id"],
                    "title": point["name"],
                    "sort_order": seq,
                    "source_ref": source_ref,
                    "window_source": window_source,
                    # 归本位随投影给出（主表 point 行不带这列；提升行按来源锚取）——
                    # 工作台按书切序列只读这一枚（REQ-144 T4，REQ-162 起多本承载）
                    "book_ref": point_books[0] if point_books else "",
                    "book_refs": point_books,
                }
            )
            seq += 1
    kp_path = [str(kp_id) for kp_id in (course.get("kp_path") or [])]
    if kp_path:
        rank = {kp_id: index for index, kp_id in enumerate(kp_path)}
        units.sort(key=lambda unit: rank.get(str(unit["kp_id"]), len(rank) + unit["sort_order"]))
        for index, unit in enumerate(units):
            unit["sort_order"] = index
    return units, chapter_out, rows


def _tree_or_404(units: list[dict[str, Any]], kp_id: str) -> dict[str, Any]:
    """投影序列里没有这一条＝404（未归档池与别课知识点都不给落笔、不给生成）。"""
    unit = next((row for row in units if str(row.get("kp_id") or "") == kp_id), None)
    if unit is None:
        raise HTTPException(status_code=404, detail=f"学习域实体不存在：{kp_id}")
    return unit


BOOK_STAGES = ("none", "curating", "machine", "done")


def _book_stage(stats: dict[str, Any]) -> str:
    """书级四态（REQ-167 W3，与 AF 同口径）：none 未开始／curating 梳理中／machine 机器
    梳理完成／done 人工确认完成。

    目录页集合缺席时 unlocated 不判（见 `book_stats_from_rows`）；此时仍按空总结清零
    判定机器梳理完成，避免整理完毕的书因旧数据未落 toc_pages 而永远停在灰卡。
    浅绿＝空总结与未定位清零且确认未满，深绿＝再叠加确认满。
    """
    total = int(stats.get("rows") or 0)
    if total == 0:
        return "none"
    if stats.get("blank_summaries") or stats.get("unlocated_rows"):
        return "curating"
    return "done" if int(stats.get("endorsed_rows") or 0) >= total else "machine"


def _books_out(
    units: list[dict[str, Any]], rows: dict[str, dict[str, Any]], course: dict[str, Any],
    roles: dict[str, list[str]], *,
    book_rows: list[dict[str, Any]] | None = None,
    knowledge: dict[str, dict[str, Any]] | None = None,
    knowledge_store: Any = None,
) -> list[dict[str, Any]]:
    """教材级进度与书级四态（书架清单卡片用）：book 素材逐个给出，无计数单位者 total=0。

    归集口径与 `derived.total/done` 同源（投影行的取材 `source_ref.ref_id`），故素材外但
    知识点行引用了的 ref 也补入，标签回落 ref_id。`roles`/`textbook` 是服务端一处判据的
    投影位（T5）：前端只读 `textbook`，不自己解释角色数组。`stage` 由书目层统计在根侧
    派生，书架据此决定灰卡；`intro`／`position_label`／`page_count` 同批带回，书架不再
    依赖同步腿的书目元数据（REQ-167）。
    """
    course_id = str(course.get("learn_course_id") or "")
    progress = {str(row["ref_id"]): row for row in derive_books_progress(units, rows)}
    labels: dict[str, str] = {}
    ordered: list[str] = []
    for res in course.get("resources") or []:
        ref_id = str(res.get("ref_id") or "")
        if not ref_id:
            continue
        labels.setdefault(ref_id, str(res.get("label") or ""))
        if str(res.get("kind") or "") == "book" and ref_id not in ordered:
            ordered.append(ref_id)
    for ref_id in progress:
        if ref_id not in ordered:
            ordered.append(ref_id)
    by_id = {str(row.get("book_id") or ""): row for row in (book_rows or [])}
    intros = _book_intros(book_rows or [])
    knowledge = knowledge or {}
    books: list[dict[str, Any]] = []
    for ref_id in ordered:
        info = by_id.get(ref_id) or {}
        meta_row = knowledge.get(str(info.get("knowledge_id") or "")) or {}
        position = str(meta_row.get("position") or "")
        stats = (
            knowledge_store.book_knowledge_stats(course_id, ref_id)
            if knowledge_store is not None
            else {}
        )
        books.append({
            "ref_id": ref_id,
            "label": labels.get(ref_id) or ref_id,
            "total": int(progress.get(ref_id, {}).get("total") or 0),
            "done": int(progress.get(ref_id, {}).get("done") or 0),
            "percent": float(progress.get(ref_id, {}).get("percent") or 0.0),
            "roles": roles.get(ref_id, []),
            "textbook": _is_textbook(roles.get(ref_id, [])),
            "stage": _book_stage(stats),
            "intro": intros.get(ref_id) or str(meta_row.get("intro") or ""),
            "position": position,
            "position_label": POSITION_LABELS.get(position, position),
            "page_count": int(info.get("page_count") or 0),
        })
    return books


# ---------- 主链 M-3：门与判分（门态清单 · 质性判定 · 游标） ----------

MASTERY_ITEM_FIELDS = (
    "unit_id",
    "kp_id",
    "kp_type",
    "gate",
    "mastery",
    "threshold",
    "attempt_count",
    "provenance",
    "status",
    "qualitative_passed",
    "due_reviews",
)


class MasteryAssessBody(BaseModel):
    """质性门判定（D-M3-2：v1 只有学习者自评位，`model` 判读腿属 M-3b）。"""

    model_config = {"extra": "forbid"}

    kp_id: str = Field(min_length=1)
    passed: bool
    note: str = Field(default="", max_length=1000)
    by: Literal["learner"] = "learner"


def _mastery_item_out(state: dict[str, Any]) -> dict[str, Any]:
    """门态行的响应投影：只出冻结字段（`assessed_mastered`/`assessed_by` 留内部判定用）。"""
    return {key: state[key] for key in MASTERY_ITEM_FIELDS}


def _mastery_view(
    request: Request,
    store: Any,
    course: dict[str, Any],
    units: list[dict[str, Any]],
    rows: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """投影序列 × kp 行 × 练习域事实 → 门态序列（分数与结论读时派生，不落列）。

    D4 之后学习课程与题库共用同一枚 `qed_course.course_id`，故作答与到期和 kp 行同键取数，
    不再有两套课程坐标的分裂。
    """
    course_id = str(course["learn_course_id"])
    practice = _optional_practice(request)
    attempts: dict[str, list[bool]] = {}
    due: dict[str, int] = {}
    if practice is not None and course_id:
        attempts = practice.attempts_by_kp(course_id)
        due = practice.due_counts_by_kp(course_id)
    states = []
    for row in units:
        kp_id = str(row.get("kp_id") or "")
        gate_row = rows.get(kp_id, {})
        states.append(
            mastery.build_state(
                unit_id=str(row["unit_id"]),
                kp_id=kp_id,
                kp_type=row.get("type"),
                correctness=attempts.get(kp_id, []),
                qualitative_passed=gate_row.get("qualitative_passed"),
                assessed_by=gate_row.get("assessed_by") or "",
                learner_claimed=gate_row.get("status") == "done",
                due_reviews=int(due.get(kp_id, 0)),
            )
        )
    return {"states": states, "rows": rows}


def _gate_cursor(view: dict[str, Any]) -> str | None:
    """门就是游标（D-M3-1）：第一个未掌握知识点行；`skipped`＝学习者显式让位，不停靠。"""
    for state in view["states"]:
        if state["mastered"]:
            continue
        if view["rows"].get(state["kp_id"], {}).get("status") == "skipped":
            continue
        return str(state["unit_id"])
    return None


def _progress_out(
    request: Request,
    store: Any,
    course: dict[str, Any],
    units: list[dict[str, Any]],
    rows: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """进度响应＝原五字段口径不动（kp 行终态位仍是计数源）＋门态三字段，游标改判为门游标。"""
    view = _mastery_view(request, store, course, units, rows)
    provenance = {mastery.PROVENANCE_SYSTEM: 0, mastery.PROVENANCE_LEARNER: 0}
    for state in view["states"]:
        if state["provenance"] in provenance:
            provenance[state["provenance"]] += 1
    base = derive_progress(units, rows)
    step = mastery.next_step(view["states"])
    return {
        **base,
        "current_unit_id": _gate_cursor(view),
        "mastered": sum(1 for state in view["states"] if state["mastered"]),
        "next_unit_id": step["unit_id"] or None,
        "provenance": provenance,
    }


def _derived(
    request: Request, store: Any, course: dict[str, Any], units: list[dict[str, Any]],
    rows: dict[str, dict[str, Any]], book_rows: list[dict[str, Any]] | None = None,
    knowledge: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """课程派生态一律按知识点投影行计数；编译态随链路退役（只剩三态）。

    书目元数据（简介/面向对象/页数）与书级四态（`stage`）同批带回，书架不再走同步腿
    的书目信封（REQ-167）。`book_rows` 省略时自取 8901（非 AF）。
    """
    prog = _progress_out(request, store, course, units, rows)
    if prog["completed"]:
        status = "completed"
    elif prog["done"] or prog["skipped"]:
        status = "learning"
    else:
        status = "draft"
    if book_rows is None:
        book_rows = _tracker_book_rows(request)
    if knowledge is None:
        knowledge = _knowledge_meta(request)
    roles = _book_roles(book_rows)
    return {
        "status": status, **prog,
        "books": _books_out(
            units, rows, course, roles,
            book_rows=book_rows, knowledge=knowledge,
            knowledge_store=_optional_knowledge(request),
        ),
    }


def _course_out(
    request: Request, store: Any, course: dict[str, Any],
    book_rows: list[dict[str, Any]] | None = None,
    knowledge: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """课程响应＝kp 行 + 目录正式名称（名称/领域/track 只在共享 `qed_course`，R5 引用不复制）。

    `book_rows`＝调用方已取到的 8901 书库行（`POST /courses/sync` 一次取用传给逐门课，避免
    每门课重打一趟书目腿）；省略即自取。
    """
    course_id = str(course["learn_course_id"])
    if book_rows is None:
        book_rows = _tracker_book_rows(request)
    course = {**course, "resources": _resources_with_volume(course.get("resources"), book_rows)}
    catalog = _catalog_index_safe(request).get(course_id) or {}
    units, _chapters, rows = _course_tree(request, store, course)
    return {
        **course,
        "name": str(catalog.get("name") or course_id),
        "domain_id": str(catalog.get("domain_id") or ""),
        "track": str(catalog.get("track") or "").strip() or STARMAP_UNSORTED_TRACK,
        "description": str(catalog.get("description") or ""),
        "unit_count": len(units),
        "derived": _derived(request, store, course, units, rows, book_rows, knowledge),
    }


# ---------- 课程（qe_learning 的 course 行） ----------


@router.get("/courses")
def list_courses(request: Request) -> dict[str, Any]:
    """课程清单＋派生：书目元数据与角色一次取用（8901，非 AF），逐门课复用同批行。"""
    store = _store(request)
    book_rows = _tracker_book_rows(request)
    knowledge = _knowledge_meta(request)
    return {
        "courses": [
            _course_out(request, store, c, book_rows, knowledge) for c in store.list_courses()
        ]
    }


@router.post("/courses")
def create_course(request: Request, body: CourseCreateBody) -> dict[str, Any]:
    """把一门共享课程加入学习面：插 course 行；已在学习面 409、素材为空 409、目录外不校验。"""
    store = _store(request)
    course = _guard(
        store.create_course,
        course_id=body.course_id,
        resources=[r.model_dump() for r in body.resources],
        kp_path=body.kp_path,
        learner_note=body.learner_note,
    )
    return _course_out(request, store, course)


def _book_label(row: dict[str, Any]) -> str:
    """教材显示名：解析侧 `display_title`（含分册）优先，回落 `title` + `part`（同名多卷可辨），再回落 book_id。"""
    display = str(row.get("display_title") or "").strip()
    if display:
        return display
    title = str(row.get("title") or "").strip()
    part = str(row.get("part") or "").strip()
    if title and part:
        return f"{title} {part}"
    return title or str(row.get("book_id") or "")


def _resources_with_volume(resources: list[dict[str, Any]] | None, book_rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """书架卡片名补齐卷号：资源标签是历史落库值，8901 书库行 `part` 是权威卷标识。"""
    parts = {
        str(row.get("book_id") or ""): str(row.get("part") or "").strip()
        for row in (book_rows or [])
    }
    out: list[dict[str, Any]] = []
    for res in resources or []:
        item = dict(res)
        label = str(item.get("label") or "")
        part = parts.get(str(item.get("ref_id") or ""), "")
        if part and part not in label:
            item["label"] = f"{label} {part}" if label else part
        out.append(item)
    return out


def _knowledge_meta(request: Request) -> dict[str, dict[str, Any]]:
    """knowledge_id → 教程套行（取 `intro` 简介 + `position` 面向对象）。

    套级是**兜底层**：书级简介走 `qt_books.meta.intro`（见 `_book_intros`），键位缺失者
    才回落到本函数；8901 读不到按空值降级，不阻断同步。
    """
    try:
        rows = request.app.state.tracker_client.list_knowledge() or []
    except Exception as exc:  # noqa: BLE001 - 展示元数据缺失不影响课程物化
        logger.warning("教程套不可达，书架展示元数据留空：%s", type(exc).__name__)
        return {}
    return {
        str(row.get("knowledge_id") or ""): row
        for row in rows
        if str(row.get("knowledge_id") or "")
    }


def _tracker_book_rows(request: Request) -> list[dict[str, Any]]:
    """8901 书库腿一次取用（`qt_books` 全列）：书级简介与教材角色判据共用同一批行。

    不可达按空表降级（独立性铁律）——角色为空即「未知」，学习面不做任何过滤，同步照常执行。
    """
    try:
        return list(request.app.state.tracker_client.list_books() or [])
    except Exception as exc:  # noqa: BLE001 - 书目腿缺失只降级，不阻断学习与同步
        logger.warning("书库不可达，书级元数据与角色判据降级为空：%s", type(exc).__name__)
        return []


def _book_roles(rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    """book_id → `qt_books.roles`（数组，取值 textbook／exercises／solutions）。"""
    return {
        str(row.get("book_id") or ""): [str(item) for item in (row.get("roles") or [])]
        for row in rows
        if str(row.get("book_id") or "")
    }


def _is_textbook(roles: list[str]) -> bool:
    """教材角色判据（T5，服务端一处）：唯「`roles` 非空且不含 textbook」判 false。

    空角色＝未标、取不到＝未知，两者都按教材走——判据只能在有证据时收紧，不能把缺数据
    当成「不是教材」，否则 8901 离线会把整面教材抹掉。
    """
    return not (roles and TEXTBOOK_ROLE not in roles)


def _book_intros(rows: list[dict[str, Any]]) -> dict[str, str]:
    """book_id → 书级简介（REQ-121 R1 收窄后的键位约定＝`qt_books.meta.intro`，零 ALTER）。

    只收非空串：缺失者由调用方回落套级 `qt_knowledge.intro`。面向对象（`audience`）按
    2026-10-23 裁决推后，本函数不涉及。
    """
    intros: dict[str, str] = {}
    for row in rows:
        book_id = str(row.get("book_id") or "")
        meta = row.get("meta")
        intro = str(meta.get("intro") or "").strip() if isinstance(meta, dict) else ""
        if book_id and intro:
            intros[book_id] = intro
    return intros


@router.post("/courses/sync")
def sync_courses(request: Request) -> dict[str, Any]:
    """解析好即同步（REQ-117 W8/C9）：`af_books` 生效版本 → 学习面 course 行 + 教材素材。

    判据＝`active_job_id` 非空且 `course_id` 能在课程目录（8901）回查；查不到归属者 PASS、不猜。
    建行键＝共享 `qed_course.course_id`（D4 后与课程坐标同源，不再有两套 ID）。命中既有课程行
    只并集补入新书——不动已有素材的 `dismissed` 位（名称归共享表，本行不复制）。
    8902 不可达 503（书架降级为只读既有课程），8901 不可达由 `_catalog` 抛 503。
    """
    store = _store(request)
    index = _course_index(_catalog(request))
    try:
        books = request.app.state.axiom_client.list_books() or []
    except Exception as exc:  # noqa: BLE001 - 解析侧不可达：同步是写操作，明确报错不静默
        raise HTTPException(
            status_code=503, detail=f"解析侧书目不可达，同步未执行：{type(exc).__name__}"
        ) from exc

    parsed_by_course: dict[str, list[dict[str, Any]]] = {}
    for row in books:
        book_id = str(row.get("book_id") or "")
        course_id = str(row.get("course_id") or "")
        if not book_id or not str(row.get("active_job_id") or "") or course_id not in index:
            continue
        parsed_by_course.setdefault(course_id, []).append(row)

    existing = {str(course["learn_course_id"]): course for course in store.list_courses()}
    created: list[str] = []
    updated: list[str] = []
    for course_id, rows in sorted(parsed_by_course.items()):
        resource_rows = [
            {
                "kind": "book",
                "ref_id": str(row.get("book_id")),
                "label": _book_label(row),
                "dismissed": False,
            }
            for row in rows
        ]
        target = existing.get(course_id)
        if target is None:
            existing[course_id] = _guard(
                store.create_course, course_id=course_id, resources=resource_rows
            )
            created.append(course_id)
            continue
        have = list(target.get("resources") or [])
        known = {str(res.get("ref_id") or "") for res in have}
        added = [res for res in resource_rows if str(res["ref_id"]) not in known]
        if added:
            existing[course_id] = _guard(
                store.update_course, course_id, resources=have + added
            )
            updated.append(course_id)

    book_rows = _tracker_book_rows(request)
    knowledge = _knowledge_meta(request)
    courses = [
        _course_out(request, store, c, book_rows, knowledge) for c in store.list_courses()
    ]
    intros = _book_intros(book_rows)
    roles = _book_roles(book_rows)
    book_meta: list[dict[str, Any]] = []
    for course_id, rows in sorted(parsed_by_course.items()):
        for row in rows:
            book_id = str(row.get("book_id"))
            meta_row = knowledge.get(str(row.get("knowledge_id") or "")) or {}
            position = str(meta_row.get("position") or "")
            book_meta.append(
                {
                    "ref_id": book_id,
                    "label": _book_label(row),
                    "course_id": course_id,
                    "knowledge_id": str(row.get("knowledge_id") or ""),
                    "intro": intros.get(book_id) or str(meta_row.get("intro") or ""),
                    "position": position,
                    "position_label": POSITION_LABELS.get(position, position),
                    "page_count": int(row.get("page_count") or 0),
                    "roles": roles.get(book_id, []),
                    "textbook": _is_textbook(roles.get(book_id, [])),
                }
            )
    return {
        "synced": sum(len(rows) for rows in parsed_by_course.values()),
        "created": created,
        "updated": updated,
        "courses": courses,
        "books": book_meta,
    }


@router.get("/courses/{course_id}")
def get_course(request: Request, course_id: str) -> dict[str, Any]:
    store = _store(request)
    return _course_out(request, store, _guard(store.get_course, course_id))


@router.patch("/courses/{course_id}")
def patch_course(request: Request, course_id: str, body: CoursePatchBody) -> dict[str, Any]:
    store = _store(request)
    fields = {key: getattr(body, key) for key in body.model_fields_set}
    if "resources" in fields and fields["resources"] is not None:
        fields["resources"] = [r.model_dump() for r in fields["resources"]]
    course = _guard(store.update_course, course_id, **fields)
    return _course_out(request, store, course)


@router.delete("/courses/{course_id}")
def delete_course(request: Request, course_id: str) -> dict[str, Any]:
    """退课只删 course 行；kp 行是学习者对知识点的独立记录，跨课程共享，不随课程删除（D4）。"""
    store = _store(request)
    _guard(store.get_course, course_id)
    _guard(store.delete_course, course_id)
    return {"deleted": course_id}


@router.get("/courses/{course_id}/progress")
def get_progress(request: Request, course_id: str) -> dict[str, Any]:
    store = _store(request)
    course = _guard(store.get_course, course_id)
    units, _chapters, rows = _course_tree(request, store, course)
    return _progress_out(request, store, course, units, rows)


@router.post("/courses/{course_id}/progress")
def set_progress(request: Request, course_id: str, body: ProgressBody) -> dict[str, Any]:
    """勾选落笔＝写 kp 行终态位（首笔即起行，零物化）；`pending`＝撤销，无质性痕迹时整行删除。

    `note` 写学习者备注列（人工位，R6：机器不写）；整行被撤销删除时备注随行作废，不起新行。
    """
    store = _store(request)
    course = _guard(store.get_course, course_id)
    units, _chapters, rows = _course_tree(request, store, course)
    _tree_or_404(units, body.kp_id)
    row = _guard(store.set_kp_status, body.kp_id, body.status)
    if body.note and not row.get("removed"):
        row = _guard(store.set_note, KP_TARGET, body.kp_id, body.note)
    units, _chapters, rows = _course_tree(request, store, course)
    return {**row, "derived": _progress_out(request, store, course, units, rows)}


@router.get("/courses/{course_id}/mastery")
def course_mastery(request: Request, course_id: str) -> dict[str, Any]:
    """逐知识点门态（主链 M-3）：只出投影的知识点行，过门结论与三态一律读时重算。"""
    store = _store(request)
    course = _guard(store.get_course, course_id)
    units, _chapters, rows = _course_tree(request, store, course)
    view = _mastery_view(request, store, course, units, rows)
    return {
        "items": [_mastery_item_out(state) for state in view["states"]],
        "next_step": mastery.next_step(view["states"]),
        "summary": mastery.mastery_summary(view["states"]),
    }


@router.post("/courses/{course_id}/mastery/assess")
def assess_mastery(request: Request, course_id: str, body: MasteryAssessBody) -> dict[str, Any]:
    """质性门记录：只写 kp 行判定四列、不取代勾选通路（D-M3-1）；量化型拒绝（409）。"""
    store = _store(request)
    course = _guard(store.get_course, course_id)
    units, _chapters, rows = _course_tree(request, store, course)
    unit = _tree_or_404(units, body.kp_id)
    refusal = mastery.assess_refusal(unit.get("type"))
    if refusal:
        raise HTTPException(status_code=409, detail=refusal)
    row = _guard(
        store.assess_qualitative,
        body.kp_id,
        passed=body.passed,
        note=body.note,
        assessed_by=body.by,
    )
    view = _mastery_view(request, store, course, units, store.kp_rows())
    state = next(item for item in view["states"] if item["kp_id"] == body.kp_id)
    return {"item": _mastery_item_out(state), "kp_row": row,
            "next_step": mastery.next_step(view["states"])}


# ---------- 知识点体系（qed_knowledge_point 共享主表） ----------


class OutlineTreeBody(BaseModel):
    """目录整树写入（人工确认后的章/节树；页范围＝PDF 页序）。"""

    book_ref: str = Field(min_length=1)
    tree: list[dict[str, Any]] = Field(min_length=1)


class PointPatchBody(BaseModel):
    """知识点改列白名单（extra=forbid）：归属、展示名、顺序提示、介绍与人工确认位。

    `node_kind`/`type` 分类列与 `narrative_ref`/`angles` 的产面不在人工面（长文与角度归生成与梳理腿）。
    `confirm_state`＝人工确认位（三值闭集，`null`＝不改）：本端点是人工背书、驳回与翻案的唯一人工通道。
    """

    model_config = {"extra": "forbid"}

    parent_kp_id: str | None = None
    name: str | None = Field(default=None, min_length=1)
    order_hint: int | None = None
    # 摘要＝知识点一句话介绍（学习者可见）；上限对齐列宽 VARCHAR(1000)
    summary: str | None = Field(default=None, max_length=1000)
    confirm_state: str | None = None

    @field_validator("confirm_state")
    @classmethod
    def _confirm_state_closed(cls, v: str | None) -> str | None:
        if v is not None and v not in CONFIRM_STATES:
            raise ValueError(f"confirm_state 必须是 {CONFIRM_STATES} 之一")
        return v


class PointCreateBody(BaseModel):
    """point 行直登记（候选池退役后主表的唯一产面，ADR 0026 D10）。

    父级只允许同课程的 outline 行或 NULL（未归档池）；`from_detail_id`＝梳理侧节点稳定身份
    （提升幂等锚），一经发放不可变。确认位不进本模型：由「人点这一枚登记」这一动作直接落
    `confirmed`，取值不由请求侧指定（ADR 0027 D2①）。
    """

    course_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    domain_id: str = ""
    domain_label: str = ""
    course_label: str = ""
    parent_kp_id: str | None = None
    type: str | None = None
    summary: str = Field(default="", max_length=1000)
    aliases: list[str] = Field(default_factory=list)
    narrative_ref: str = Field(default="", max_length=500)
    anchors: list[dict[str, Any]] = Field(default_factory=list)
    order_hint: int | None = None
    from_detail_id: str = ""

    @field_validator("type")
    @classmethod
    def _type_closed(cls, v: str | None) -> str | None:
        if v is not None and v not in KP_TYPES:
            raise ValueError(f"type 必须是 {KP_TYPES} 之一")
        return v


def _validate_outline_tree(nodes: list[Any], depth: int = 1) -> None:
    if depth > 2:
        raise HTTPException(status_code=422, detail="目录树最深两级（章→节）")
    # 主表 (course_id, book_ref, norm_key) 只有普通索引（DEFECT-011），重名去重由本校验承载
    seen: set[str] = set()
    for node in nodes:
        if not isinstance(node, dict) or not str(node.get("name") or "").strip():
            raise HTTPException(status_code=422, detail="目录节点必须含非空 name")
        key = norm_key(str(node["name"]))
        if key in seen:
            raise HTTPException(status_code=422, detail="同一父级下目录节点重名（同名节须挂不同章）")
        seen.add(key)
        start, end = node.get("page_start"), node.get("page_end")
        if not isinstance(start, int) or not isinstance(end, int):
            raise HTTPException(status_code=422, detail="目录节点必须含整数 page_start/page_end")
        if start < 1 or end < start:
            raise HTTPException(status_code=422, detail="页范围非法（page_start≥1 且 page_end≥page_start）")
        summary = node.get("summary")
        if summary is not None and (
            not isinstance(summary, str) or len(summary) > 1000
        ):
            raise HTTPException(status_code=422, detail="summary 必须为不超过 1000 字符的字符串")
        children = node.get("children")
        if children is not None:
            if not isinstance(children, list):
                raise HTTPException(status_code=422, detail="children 必须为列表")
            # 叶节点常以 children=[] 显式提交（前端目录面板口径），空列表不下探，否则深度虚高
            if children:
                _validate_outline_tree(children, depth + 1)


def _knowledge(request: Request) -> Any:
    store = getattr(request.app.state, "knowledge_store", None)
    if store is None:
        store = _mount_knowledge_store(request.app)
    if store is None:
        raise HTTPException(status_code=503, detail="知识点存储未接入（数据库不可达或未配置）")
    return store


def _mount_knowledge_store(app: Any) -> Any | None:
    """知识点主表懒接入：首次请求幂等建表并挂载（判例 qed_llm_calls）。

    启动路径不触碰 MySQL（隔离铁律：测试 create_app 不连真实库）；未配置密码直接降级。
    建表失败只锁 `KNOWLEDGE_MOUNT_RETRY_SECONDS` 秒（DEFECT-009）：窗口内不重复打库。
    """
    store = getattr(app.state, "knowledge_store", None)
    if store is not None:
        return store
    settings = app.state.settings
    if not settings.qed_db_password.get_secret_value():
        return None
    if time.monotonic() < getattr(app.state, "knowledge_store_retry_after", 0.0):
        return None
    from qed_engine.services.learn import knowledge as knowledge_store_module

    try:
        knowledge_store_module.ensure_tables(settings)
    except Exception as exc:  # noqa: BLE001 - 数据库不可达：短窗降级，不阻塞其他端点
        app.state.knowledge_store_retry_after = time.monotonic() + KNOWLEDGE_MOUNT_RETRY_SECONDS
        logger.warning(
            "知识点主表建表跳过（数据库不可达），%.0fs 后重试：%s",
            KNOWLEDGE_MOUNT_RETRY_SECONDS,
            type(exc).__name__,
        )
        return None
    app.state.knowledge_store_retry_after = 0.0
    app.state.knowledge_store = knowledge_store_module.MySQLKnowledgeStore(settings)
    return app.state.knowledge_store


def _optional_knowledge(request: Request) -> Any | None:
    """知识点主表可得性探测（投影序列的取材面）：不可得返回 None，让课程面出空序列而不是 503。"""
    store = getattr(request.app.state, "knowledge_store", None)
    if store is not None:
        return store
    try:
        return _mount_knowledge_store(request.app)
    except Exception:  # noqa: BLE001 - 投影只是读侧便利，知识点腿不可达时课程面照常工作
        return None


def _catalog(request: Request) -> list[dict[str, Any]]:
    """领域课程体系快照（8901 透传；离线时 tracker_client 内部降级共享表直读）。"""
    try:
        return request.app.state.tracker_client.list_courses_system() or []
    except Exception as exc:  # noqa: BLE001 - 目录不可达由端点降级为 503/空态
        raise HTTPException(status_code=503, detail=f"课程目录不可达：{exc}") from exc


def _course_index(domains: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """course_id → 课程行（附 domain_id / domain_label）。"""
    index: dict[str, dict[str, Any]] = {}
    for domain in domains:
        for course in domain.get("courses") or []:
            course_id = str(course.get("course_id") or "")
            if not course_id or course_id in index:
                continue
            index[course_id] = {
                **course,
                "domain_id": domain.get("domain_id") or course.get("domain_id") or "",
                "domain_label": domain.get("name") or "",
            }
    return index


def _catalog_index_safe(request: Request) -> dict[str, dict[str, Any]]:
    """课程目录的可降级读取（独立性铁律）：8901 离线时返回空表，课程名回落 course_id。"""
    try:
        return _course_index(_catalog(request))
    except HTTPException:
        return {}


def _point_out(point: dict[str, Any]) -> dict[str, Any]:
    out = dict(point)
    out["anchors"] = out.get("anchors") or []
    return out


@router.get("/star-map")
def star_map(request: Request, domain: str | None = Query(default=None)) -> dict[str, Any]:
    """星图一次取全：领域 → track 星云 → 课程节点（含整理出来／人已背书两枚计数）+ 先修边（标跨 track）。

    数据源＝qed_domain/qed_course（既有）；候选位数随候选池退役一并摘除。
    """
    domains = _catalog(request)
    if domain is not None:
        domains = [d for d in domains if d.get("domain_id") == domain]
        if not domains:
            raise HTTPException(status_code=404, detail=f"领域不存在：{domain}")
    store = _mount_knowledge_store(request.app)
    counts = store.counts_by_course() if store is not None else {}
    known: dict[str, str] = {}
    out_domains: list[dict[str, Any]] = []
    for row in domains:
        track_kinds = {
            str(t.get("name") or ""): str(t.get("kind") or "other") for t in row.get("classic_tracks") or []
        }
        track_summaries = {str(t.get("name") or ""): str(t.get("summary") or "") for t in row.get("classic_tracks") or []}
        clusters: dict[str, dict[str, Any]] = {}
        for course in row.get("courses") or []:
            course_id = str(course.get("course_id") or "")
            if not course_id:
                continue
            known[course_id] = str(course.get("track") or "").strip() or STARMAP_UNSORTED_TRACK
            track_name = known[course_id]
            cluster = clusters.setdefault(
                track_name,
                {
                    "track": track_name,
                    "kind": track_kinds.get(track_name, "other"),
                    "summary": track_summaries.get(track_name, ""),
                    "courses": [],
                },
            )
            count = counts.get(course_id) or {}
            cluster["courses"].append(
                {
                    "course_id": course_id,
                    "name": course.get("name") or course_id,
                    "track": track_name,
                    "stage": course.get("stage") or "",
                    "sort_order": course.get("sort_order"),
                    "description": str(course.get("description") or ""),
                    # 两键各说各事（ADR 0027 D4）：整理度读 total，人工背书读 confirmed
                    "kp_total": int(count.get("total") or 0),
                    "kp_confirmed": int(count.get("confirmed") or 0),
                }
            )
        ordered = sorted(
            clusters.values(), key=lambda c: (-len(c["courses"]), c["track"])
        )
        for cluster in ordered:
            cluster["courses"].sort(key=lambda n: (n["sort_order"] if n["sort_order"] is not None else 9999, n["course_id"]))
        out_domains.append(
            {
                "domain_id": row.get("domain_id") or "",
                "name": row.get("name") or row.get("domain_id") or "",
                "level": row.get("level") or "",
                "tracks": ordered,
            }
        )
    edges: list[dict[str, Any]] = []
    for row in domains:
        for course in row.get("courses") or []:
            course_id = str(course.get("course_id") or "")
            for pre in course.get("prerequisites") or []:
                if str(pre) not in known:
                    continue
                edges.append(
                    {
                        "from": str(pre),
                        "to": course_id,
                        "domain_id": row.get("domain_id") or "",
                        "cross_track": known.get(str(pre)) != known.get(course_id),
                    }
                )
    edges.sort(key=lambda e: (e["from"], e["to"]))
    return {"domains": out_domains, "edges": edges}


@router.get("/knowledge-points")
def list_knowledge_points(
    request: Request,
    domain: str | None = Query(default=None),
    course: str | None = Query(default=None),
    type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """知识点跨课程检索（学习面判据＝排除 `rejected`，其余照画；`node_kind=point` 才进检索面）。"""
    if type is not None and type not in KP_TYPES:
        raise HTTPException(status_code=422, detail=f"type 必须是 {KP_TYPES} 之一")
    store = _knowledge(request)
    points, total = store.list_points(
        domain_id=domain, course_id=course, type=type, q=q, limit=limit, offset=offset,
        exclude_rejected=True, plane=PLANE_COURSE,
    )
    return {"points": [_point_out(p) for p in points], "total": total}


@router.post("/knowledge-points")
def create_knowledge_point(request: Request, body: PointCreateBody) -> dict[str, Any]:
    """point 行直登记＝候选池退役后主表的唯一产面（写入本表这一动作即承载确认）。

    坐标标签缺省时从课程目录补齐（目录不可达按入参快照落库）；父级非 outline 或跨课程 409、
    父级不存在 404、同课程重复 `norm_key` 409（合并走 `aliases`）。
    """
    store = _knowledge(request)
    fields = body.model_dump()
    if fields.get("parent_kp_id"):
        # 手工登记点跟父级同平面同书：书目层章下挂的点落书目层，未归档池缺省落课程层
        parent = _guard(store.get_point, fields["parent_kp_id"])
        fields["plane"] = str(parent.get("plane") or PLANE_COURSE)
        fields["book_ref"] = parent.get("book_ref")
    course = _catalog_index_safe(request).get(fields["course_id"]) or {}
    fields["domain_id"] = fields["domain_id"] or str(course.get("domain_id") or "")
    fields["domain_label"] = fields["domain_label"] or str(course.get("domain_label") or "")
    fields["course_label"] = fields["course_label"] or str(course.get("name") or "")
    return _point_out(_guard(store.add_point, **fields))


# 整课一次取全的封顶：知识探索面把一门课读成一张图，分页只会在图上留缺口。
# 取值须显著高于现网单课最大行数（2026-11-02 现网最大 93 行），触顶时响应以 `truncated` 自证。
KP_COURSE_READ_LIMIT = 3000


@router.get("/courses/{course_id}/knowledge-points")
def course_knowledge_points(
    request: Request, course_id: str, include_outline: bool = Query(default=False),
    book: str | None = Query(default=None),
) -> dict[str, Any]:
    """某课程知识点总览：主数据行 + 学习序列（投影行 × kp 行）一次取全。

    默认只出 point 行（章名不进知识点列表）；`include_outline=true` 时带目录节点行。
    `book` 给定时 `points`／`total` 读该书的书目层（合并弹窗的目录预览腿），缺省读课程层；
    书目层尚未回填时不回落——空就是空，由界面如实说。
    `sequence`＝该课程在工作台里的推进序列，`units[].learner` 携勾选与质性门态，未加入学习面
    时 `enrolled=false` 且序列为空（主数据照常出）。
    `total`＝该读面的全量行数，`truncated`＝本次没读全（行数触到 `KP_COURSE_READ_LIMIT`），
    读侧据此如实降级，不静默少给。
    """
    store = _knowledge(request)
    course = _require_catalog_course(request, course_id)
    points, total = store.list_points(
        course_id=course_id,
        kind=None if include_outline else "point",
        limit=KP_COURSE_READ_LIMIT,
        exclude_rejected=True,
        plane=PLANE_BOOK if book else PLANE_COURSE,
        book=book,
    )
    sequence: dict[str, Any] = {
        "enrolled": False, "units": [], "chapters": [], "kp_path": [],
    }
    learn = _optional_learn(request)
    course_row = None
    if learn is not None:
        try:
            course_row = learn.get_course(course_id)
        except LearnNotFound:
            course_row = None
    if course_row is not None:
        units, chapters, rows = _course_tree(request, learn, course_row, book)
        sequence = {
            "enrolled": True,
            "units": [{**unit, "learner": rows.get(str(unit["kp_id"]))} for unit in units],
            "chapters": chapters,
            "kp_path": list(course_row.get("kp_path") or []),
        }
    return {
        "course": {
            "course_id": course_id,
            "name": course.get("name") or course_id,
            "track": str(course.get("track") or "").strip() or STARMAP_UNSORTED_TRACK,
            "domain_id": course.get("domain_id") or "",
            "description": str(course.get("description") or ""),
        },
        "points": [_point_out(point) for point in points],
        "total": total,
        "truncated": len(points) < total,
        "sequence": sequence,
    }


# ---------- 提升同步腿（REQ-144 裁乙：在册 af_kp 成品 → 共享主表） ----------

# 纯净目录的三道过滤键（判据正本＝REQ-144 壳「纯净目录的过滤口径」＋ ADR 0028 G3 的第三道）：
# 在册＝gen_status 非 rejected；非前置后置＝toc_role 非 reference；非习题行＝node_type 非 exercise
KP_REJECTED = "rejected"
KP_REFERENCE_ROLE = "reference"
KP_EXERCISE = "exercise"
# ④ 工作区读腿的路径段（一比一照 8902 形状，本层不别名）
KP_WORKSPACE_PATH = f"{API_PREFIX}/books/{{book_id}}/kp"


def _kp_page_window(node: dict[str, Any]) -> tuple[int, int]:
    """梳理侧页区间：两键优先（KA-42）→ 锚页 min/max（KA-25）→ 无可用页归 0（读侧按缺位处理）。"""
    start, end = node.get("page_start"), node.get("page_end")
    if isinstance(start, int) and isinstance(end, int) and start >= 1 and end >= start:
        return start, end
    pages = [
        int(anchor["page"])
        for anchor in (node.get("anchors") or [])
        if isinstance(anchor, dict) and isinstance(anchor.get("page"), int)
    ]
    return (min(pages), max(pages)) if pages else (0, 0)


# 目录名尾部的目录页码（`第1章 实数系…… 1`／`导引 9`）：提升时洗净，主表名不带页码。
_KP_TRAILING_PAGE = re.compile(r"(?:…+|\.{2,}|·{2,})\s*\d{1,4}\s*$|\s+\d{1,4}\s*$")


def _kp_clean_name(name: str) -> str:
    """洗目录名：去尾部引导符＋页码；洗空就保留原名（不拿空串覆盖主表）。"""
    raw = str(name or "").strip()
    cleaned = _KP_TRAILING_PAGE.sub("", raw).strip()
    return cleaned or raw


def _kp_block_range(node: dict[str, Any]) -> tuple[int | None, int | None]:
    """块级区间（原页块号空间）：两键只认整数，缺键按 None（前端不切段）。"""
    start, end = node.get("start_block"), node.get("end_block")
    return (
        start if isinstance(start, int) else None,
        end if isinstance(end, int) else None,
    )


def _kp_chapter_window(
    chapter: dict[str, Any], children: list[dict[str, Any]]
) -> tuple[tuple[int, int], tuple[int | None, int | None]]:
    """章正文窗由子点派生（REQ-167）：页窗取子点 min(start)..max(end)，块序取首末子点。

    AF 章行自己的页窗常停在目录页（真机 b05 第 1 章 `9–9`），直接用会让整章只剩一块；
    无子点时回落章行自身页窗与块序。
    """
    located = [window for window in map(_kp_page_window, children) if window[0] >= 1]
    if located:
        start, end = min(window[0] for window in located), max(window[1] for window in located)
    else:
        start, end = _kp_page_window(chapter)
    blocks = [_kp_block_range(child) for child in children]
    chapter_blocks = _kp_block_range(chapter)
    start_block = blocks[0][0] if blocks and blocks[0][0] is not None else chapter_blocks[0]
    end_block = blocks[-1][1] if blocks and blocks[-1][1] is not None else chapter_blocks[1]
    return (start, end), (start_block, end_block)


def _kp_narrative_ref(course_id: str, book_ref: str, raw: Any) -> str:
    """章导读指针换算：AF 给的文件名 → 数据根 `parsed/<course>/<book>/kp/<file>`。"""
    value = str(raw or "").strip()
    if not value:
        return ""
    if value.startswith("parsed/"):
        return value
    return f"parsed/{course_id}/{book_ref}/kp/{PurePosixPath(value).name}"


def _kp_anchors(node: dict[str, Any], book_id: str) -> list[dict[str, Any]]:
    """锚的 `ref_id` 归一为书 id：梳理侧发的是页 id（`p0009`），根侧页窗按书寻址。"""
    return [
        {**anchor, "ref_id": book_id}
        for anchor in (node.get("anchors") or [])
        if isinstance(anchor, dict)
    ]


def _kp_is_exercise_row(node: dict[str, Any]) -> bool:
    """习题行判据（ADR 0028 G3）：主判据＝梳理侧派生键 `node_type`，该键缺席时回落 `toc_kind`。

    回落是为上游少发一枚键时闸仍不失效；`node_type` 有值即以其为准（不再回落），
    否则上游发出 `chapter`／`point`／`other` 的行会被 `toc_kind` 误判。
    """
    node_type = str(node.get("node_type") or "").strip()
    if node_type:
        return node_type == KP_EXERCISE
    return str(node.get("toc_kind") or "").strip() == KP_EXERCISE


def _kp_confirmed_upstream(node: dict[str, Any]) -> bool:
    """上游人工位读数（`af_kp.confirmed`）：非零即人已确认，缺键与 0 都按未确认处理。"""
    return str(node.get("confirmed") or "").strip() not in ("", "0")


def _kp_confirm_mirror(row: dict[str, Any], node: dict[str, Any]) -> str | None:
    """镜像目标（ADR 0027 D2③）：只有「上游已背书且主表这行还没背书」才置位。

    只升不降＝机器不得抹掉人的判定（撤回位、`rejected` 都不由本腿产生）。
    """
    if not _kp_confirmed_upstream(node):
        return None
    if str(row.get("confirm_state") or "") == CONFIRM_CONFIRMED:
        return None
    return CONFIRM_CONFIRMED


KP_NODE_TYPES = ("chapter", "point", "exercise", "other")


def _kp_node_type(node: dict[str, Any]) -> str:
    """工作区行的四值类型（`node_type` 优先；缺席时按 AF 同一口径回落，不含祖先判据）。"""
    value = str(node.get("node_type") or "").strip()
    if value in KP_NODE_TYPES:
        return value
    if _kp_is_exercise_row(node):
        return KP_EXERCISE
    if str(node.get("toc_role") or "knowledge") == KP_REFERENCE_ROLE:
        return "other"
    return "chapter" if (node.get("depth") or 0) <= 1 else "point"


def _kp_page_window_mismatch(
    rows: list[dict[str, Any]], nodes: list[dict[str, Any]]
) -> int:
    """主表行（带提升锚）与工作区现算页窗不一致的行数；无锚者不可对拍、不计。"""
    windows = {
        str(node.get("node_id") or ""): _kp_page_window(node)
        for node in nodes
        if str(node.get("node_id") or "")
    }
    count = 0
    for row in rows:
        window = windows.get(str(row.get("from_detail_id") or ""))
        if window is None:
            continue
        ref = row.get("source_ref") or {}
        if (ref.get("page_start"), ref.get("page_end")) != window:
            count += 1
    return count


def _kp_last_promoted_at(store: Any, course_id: str, book_ref: str) -> str | None:
    """该书书目层的最近落笔时间＝该书章行与点行 `MAX(updated_at)`（无行＝null）。"""
    rows = list(store.list_outline(course_id, book_ref, plane=PLANE_BOOK))
    points, _total = store.list_points(
        course_id=course_id, kind="point", plane=PLANE_BOOK, book=book_ref, limit=5000
    )
    rows.extend(points)
    stamps = [str(row["updated_at"]) for row in rows if row.get("updated_at")]
    return max(stamps) if stamps else None


# 读时结构兜底（根侧）：模型整理腿在某页目录从「§N」起头时会把节报成一层——b14 真机 p12 是
# 第二十章目录的续页，页首就是 `§3. 函数的三角展开式的唯一性`，成行处照模型给的一层落库，
# 读面按 depth 派生 `node_type` 后它就成了章（其下 746~751 细目也因此没被折掉）。
# 判据正本在 AF `normalize/toc.py`（`entry_level`／`reference_role_for_name`）；AF 把模型行也过
# 一遍确定性层级/身份后置后本兜底自然零命中，届时删掉。
_KP_SECTION_SHAPE = re.compile(r"^§\s*[0-9]")
# 书级附件里不会成为教学章的几类（AF 同一份闭集；`习题` 不在其中，它有自己的第三道闸）。
_KP_REFERENCE_NAME_SHAPES = (
    re.compile(r"符号表|记号表|重要符号"),
    re.compile(r"^\s*附\s*录|^\s*appendix", re.IGNORECASE),
    re.compile(r"参考文献|书目|参考书目"),
    re.compile(r"索\s*引|^\s*index", re.IGNORECASE),
    re.compile(r"(?:校订|译|编)?后\s*记|^\s*跋"),
)
# 编号起头的行是正文条目，不是附件（`§1. 引言` 是节）。
_KP_NUMBER_PREFIX = re.compile(r"^(?:§\s*)?[0-9]+[ \t.．·](?![0-9])")


def _kp_name_is_reference(name: str) -> bool:
    """名字像书级附件（深度没判对时兜底）：编号起头的一律不算。"""
    text = (name or "").lstrip()
    if not text or _KP_NUMBER_PREFIX.match(text):
        return False
    folded = text.casefold()
    return any(shape.search(folded) for shape in _KP_REFERENCE_NAME_SHAPES)


def _kp_split_workspace(nodes: list[Any]) -> dict[str, Any]:
    """工作区行 → 纯净层：章（depth1）＋知识点（depth2 且父章在册纯净）＋四类排除计数。

    depth2 落 point 行而非 outline 节行（第十令「章＝章节、节＝知识点」＋界面两级），
    遗留 `point` 行不入目录：其页区间与父节重合，进目录即同一段正文读两遍。
    习题行由第三道闸排除：知识点序列永不含习题（ADR 0028 G1／G3）。
    两条读时兜底（见上方常量）：附件名行不入骨架；`§N` 行即使被报成一层也只当节——
    挂到书序前一枚章下，其子行按三级细目折入（同 AF `fold_numbered_sub_items` 的归宿）。
    """
    live = [n for n in nodes if isinstance(n, dict) and str(n.get("gen_status") or "") != KP_REJECTED]
    rejected = len(nodes) - len(live)
    role_ok = [n for n in live if str(n.get("toc_role") or "knowledge") != KP_REFERENCE_ROLE]
    reference = len(live) - len(role_ok)
    non_exercise = [n for n in role_ok if not _kp_is_exercise_row(n)]
    exercise = len(role_ok) - len(non_exercise)
    knowledge: list[dict[str, Any]] = []
    for node in non_exercise:
        if _kp_name_is_reference(str(node.get("name") or "")):
            reference += 1
            continue
        knowledge.append(node)
    point_rows = sum(1 for n in knowledge if str(n.get("node_kind") or "") == "point")

    def _order(node: dict[str, Any]) -> tuple[int, str]:
        hint = node.get("order_hint")
        return (hint if isinstance(hint, int) else 9999, str(node.get("node_id") or ""))

    chapters: list[dict[str, Any]] = []
    section_parent: dict[str, str] = {}
    for node in sorted(
        (n for n in knowledge if n.get("node_kind") == "outline" and n.get("depth") == 1),
        key=_order,
    ):
        if _KP_SECTION_SHAPE.match(str(node.get("name") or "").lstrip()) and chapters:
            section_parent[str(node.get("node_id") or "")] = str(chapters[-1].get("node_id") or "")
            continue
        chapters.append(node)
    chapter_ids = {str(chapter.get("node_id") or "") for chapter in chapters}

    grouped: list[tuple[tuple[int, str], str, dict[str, Any]]] = []
    detached = 0
    folded = 0
    for node in (n for n in knowledge if n.get("node_kind") == "outline" and n.get("depth") == 2):
        parent = str(node.get("parent_id") or "")
        if parent in section_parent:
            folded += 1
        elif parent in chapter_ids:
            grouped.append((_order(node), parent, node))
        else:
            detached += 1
    for node in (n for n in knowledge if n.get("node_kind") == "outline" and n.get("depth") == 1):
        parent = section_parent.get(str(node.get("node_id") or ""))
        if parent:
            grouped.append((_order(node), parent, node))
    by_chapter: dict[str, list[dict[str, Any]]] = {}
    for _key, parent, node in sorted(grouped, key=lambda item: item[0]):
        by_chapter.setdefault(parent, []).append(node)
    by_type = {name: 0 for name in KP_NODE_TYPES}
    for node in nodes:
        if isinstance(node, dict):
            by_type[_kp_node_type(node)] += 1
    return {
        "chapters": chapters,
        "by_chapter": by_chapter,
        "detached": detached,
        "folded": folded,
        "source": {"total": len(nodes), "live": len(live), "by_type": by_type},
        "excluded": {
            "rejected": rejected,
            "reference": reference,
            "exercise": exercise,
            "point_rows": point_rows,
        },
    }


def _kp_workspace_body(request: Request, book_id: str) -> tuple[int, dict[str, Any]]:
    """读一本教材的梳理工作区原文：连接失败 503（整次同步不执行），上游状态码原样带回。"""
    try:
        status, raw, _ = request.app.state.axiom_client.kp_relay(
            "GET", KP_WORKSPACE_PATH.format(book_id=book_id)
        )
    except AxiomError as exc:
        raise HTTPException(
            status_code=503, detail=f"梳理侧不可达，同步未执行：{type(exc).__name__}"
        ) from exc
    if status != 200:
        return status, {}
    try:
        body = json.loads(raw)
    except ValueError:
        return status, {}
    return status, body if isinstance(body, dict) else {}


def _kp_workspace(request: Request, book_id: str) -> tuple[int, list[dict[str, Any]]]:
    """工作区节点面：只取 `nodes`（提升腿与习题同步腿共用同一次读）。"""
    status, body = _kp_workspace_body(request, book_id)
    nodes = body.get("nodes")
    return status, [node for node in (nodes or []) if isinstance(node, dict)]


def _sync_book_knowledge(
    request: Request, store: Any, *, course_id: str, book_ref: str, coords: dict[str, str],
) -> dict[str, Any]:
    """单本教材的提升落笔＝写**书目层**（`plane='book'`＋`book_ref`）：章骨架与点行都按
    `from_detail_id` 幂等 upsert，一本书一份目录；逐本隔离，一本失败不拖全批。"""
    status, nodes = _kp_workspace(request, book_ref)
    if status != 200:
        return {"book_ref": book_ref, "ok": False, "status": status}
    part = _kp_split_workspace(nodes)
    # 本腿是否已在这本书落过笔＝有没有提升锚；零纯净章且从未落笔＝还没梳理，整本跳过
    # （判据取「本腿的笔迹」而非「工作区是否空」：只出前置后置行的半梳理态也不该抹掉人工目录子树）
    outline_before = store.list_outline(course_id, book_ref, plane=PLANE_BOOK)
    owned = any(row.get("from_detail_id") for row in outline_before)
    if not part["chapters"] and not owned:
        return {
            "book_ref": book_ref, "ok": True, "skipped_empty": True,
            "chapters": {
                "hit": 0, "aliased": 0, "anchored": 0, "created": 0,
                "dropped": 0, "orphaned_points": 0,
            },
            "points": {
                "hit": 0, "aliased": 0, "anchored": 0, "created": 0,
                "reused": 0, "skipped": 0, "unmatched_outline": 0,
            },
            "detached": part["detached"], "folded": part["folded"],
            "excluded": part["excluded"], "source": part["source"],
            "last_promoted_at": _kp_last_promoted_at(store, course_id, book_ref),
            "page_window_mismatch": {"chapters": 0, "points": 0},
        }

    toc_pages = kp_toc_pages(request, book_ref, nodes)
    chapter_windows: list[dict[str, Any]] = []
    tree: list[dict[str, Any]] = []
    for chapter in part["chapters"]:
        node_id = str(chapter.get("node_id") or "")
        children = part["by_chapter"].get(node_id, [])
        (start, end), (start_block, end_block) = _kp_chapter_window(chapter, children)
        node: dict[str, Any] = {
            "name": _kp_clean_name(str(chapter.get("name") or "")),
            "page_start": start, "page_end": end,
            "node_id": node_id,
            "anchors": _kp_anchors(chapter, book_ref),
        }
        if start_block is not None:
            node["start_block"] = start_block
        if end_block is not None:
            node["end_block"] = end_block
        if str(chapter.get("job_id") or ""):
            node["job_id"] = str(chapter["job_id"])
        summary = str(chapter.get("summary") or "")
        if summary:
            # 空 summary 不提交＝保持主表原值（与 REQ-114 S2 整树重写口径同形）
            node["summary"] = summary
        narrative = _kp_narrative_ref(course_id, book_ref, chapter.get("narrative_ref"))
        if narrative:
            node["narrative_ref"] = narrative
        if toc_pages:
            node["meta"] = {"toc_pages": sorted(toc_pages)}
        tree.append(node)
        chapter_windows.append({"node_id": node_id, "page_start": start, "page_end": end})
    outline = _guard(
        store.upsert_book_catalog, course_id, book_ref, tree,
        domain_id=coords["domain_id"], domain_label=coords["domain_label"],
        course_label=coords["course_label"],
    )

    ids = list(outline.get("ids") or [])
    chapter_ids: dict[str, str] = {
        str(chapter.get("node_id") or ""): str(kp_id)
        for chapter, kp_id in zip(part["chapters"], ids, strict=True)
    }
    outline_rows = store.list_outline(course_id, book_ref, plane=PLANE_BOOK)
    rows_by_id = {str(row["kp_id"]): row for row in outline_rows}
    for chapter in part["chapters"]:
        kp_id = chapter_ids.get(str(chapter.get("node_id") or ""))
        node_id = str(chapter.get("node_id") or "")
        if kp_id is None or not node_id:
            continue
        row = rows_by_id.get(kp_id) or {}
        fields: dict[str, Any] = {}
        if not row.get("from_detail_id"):
            # 提升锚＝章导读腿的取数键（④ /kp/nodes/{node_id}/narrative）；首建那一本发放
            fields["from_detail_id"] = node_id
        mirrored = _kp_confirm_mirror(row, chapter)
        if mirrored:
            fields["confirm_state"] = mirrored
        if fields:
            _guard(store.patch_point, kp_id, **fields)

    point_rows, _total = store.list_points(
        course_id=course_id, kind="point", plane=PLANE_BOOK, book=book_ref, limit=5000
    )
    by_anchor = {
        str(row["from_detail_id"]): row for row in point_rows if row.get("from_detail_id")
    }
    hit = anchored = created = unmatched_outline = 0
    for chapter in part["chapters"]:
        parent_id = chapter_ids.get(str(chapter.get("node_id") or ""))
        if parent_id is None:
            unmatched_outline += len(part["by_chapter"].get(str(chapter.get("node_id")), []))
            continue
        for index, point in enumerate(part["by_chapter"].get(str(chapter["node_id"]), []), start=1):
            name = _kp_clean_name(str(point.get("name") or ""))
            node_id = str(point.get("node_id") or "")
            start, end = _kp_page_window(point)
            incoming = merge_anchors(
                [{"kind": "book", "ref_id": book_ref, "page": start}],
                _kp_anchors(point, book_ref),
            )
            source_ref: dict[str, Any] = {
                "kind": "book", "ref_id": book_ref, "page_start": start, "page_end": end,
            }
            start_block, end_block = _kp_block_range(point)
            if start_block is not None:
                source_ref["start_block"] = start_block
            if end_block is not None:
                source_ref["end_block"] = end_block
            if str(point.get("job_id") or ""):
                source_ref["job_id"] = str(point["job_id"])
            existing = by_anchor.get(node_id) if node_id else None
            if existing is None:
                row = _guard(
                    store.add_point,
                    course_id=course_id,
                    name=name,
                    parent_kp_id=parent_id,
                    order_hint=index,
                    summary=str(point.get("summary") or ""),
                    from_detail_id=node_id,
                    anchors=incoming,
                    source_ref=source_ref,
                    plane=PLANE_BOOK,
                    book_ref=book_ref,
                    confirm_state=(
                        CONFIRM_CONFIRMED if _kp_confirmed_upstream(point) else CONFIRM_UNCONFIRMED
                    ),
                    **coords,
                )
                if node_id:
                    by_anchor[node_id] = row
                created += 1
                continue
            kp_id = str(existing["kp_id"])
            fields: dict[str, Any] = {
                "parent_kp_id": parent_id,
                "order_hint": index,
                "source_ref": source_ref,
            }
            if name and norm_key(name) != str(existing.get("norm_key") or ""):
                fields["name"] = name
            merged_anchors = merge_anchors(existing.get("anchors") or [], incoming)
            if len(merged_anchors) > len(existing.get("anchors") or []):
                fields["anchors"] = merged_anchors
                anchored += 1
            summary = str(point.get("summary") or "")
            if summary and summary != str(existing.get("summary") or ""):
                fields["summary"] = summary
            if node_id and not existing.get("from_detail_id"):
                fields["from_detail_id"] = node_id
            mirrored = _kp_confirm_mirror(existing, point)
            if mirrored:
                fields["confirm_state"] = mirrored
            row = _guard(store.patch_point, kp_id, **fields)
            by_anchor[node_id] = row
            hit += 1
    return {
        "book_ref": book_ref, "ok": True, "skipped_empty": False,
        "chapters": {
            "hit": outline["hit"], "aliased": 0,
            "anchored": outline["anchored"], "created": outline["created"],
            "dropped": 0, "orphaned_points": 0,
        },
        "points": {
            "hit": hit, "aliased": 0, "anchored": anchored, "created": created,
            "reused": 0, "skipped": 0, "unmatched_outline": unmatched_outline,
        },
        "detached": part["detached"], "folded": part["folded"],
        "excluded": part["excluded"], "source": part["source"],
        "last_promoted_at": _kp_last_promoted_at(store, course_id, book_ref),
        "page_window_mismatch": {
            "chapters": _kp_page_window_mismatch(outline_before, chapter_windows),
            "points": _kp_page_window_mismatch(
                point_rows,
                [node for nodes in part["by_chapter"].values() for node in nodes],
            ),
        },
    }


# ---------- 课程级知识点合并（REQ-162 W2~W4：标准本 → LLM 提案 → 自动应用） ----------


class MergeStandardBody(BaseModel):
    book_ref: str = Field(min_length=1)


class MergeApplyBody(BaseModel):
    model_config = {"extra": "forbid"}

    standard_book_id: str | None = None
    # 本轮人工要求：入提示词「本轮人工要求」节；空串／空白视同未填（REQ-166）
    requirement: str | None = Field(default=None, max_length=800)


def _merge_snapshot_path() -> Path:
    """写前快照落点（仓库 tmp/，gitignore）；测试可 monkeypatch 到临时目录。"""
    return Path(__file__).resolve().parents[3] / "tmp" / "req162_kp_backup.json"


def _merge_book_refs(course: dict[str, Any]) -> list[str]:
    return [
        str(res.get("ref_id") or "")
        for res in (course.get("resources") or [])
        if str(res.get("kind") or "") == "book" and str(res.get("ref_id") or "")
    ]


def _merge_standard_id(
    store: Any, learn_course_id: str, book_refs: list[str], roles: dict[str, list[str]]
) -> str:
    """标准本：行内 `meta.merge.standard_book_id` 优先，其次声明序第一本教材，再次第一本书。"""
    for row in store.list_outline(learn_course_id, exclude_rejected=True, plane=PLANE_COURSE):
        picked = str(((row.get("meta") or {}).get("merge") or {}).get("standard_book_id") or "")
        if picked and picked in book_refs:
            return picked
    return next(
        (ref for ref in book_refs if _is_textbook(roles.get(ref, []))),
        book_refs[0] if book_refs else "",
    )


def _merge_persist_standard(store: Any, learn_course_id: str, book_ref: str) -> int:
    changed = 0
    for row in store.list_outline(learn_course_id, exclude_rejected=True, plane=PLANE_COURSE):
        meta = dict(row.get("meta") or {})
        merge = dict(meta.get("merge") or {})
        if merge.get("standard_book_id") == book_ref:
            continue
        merge["standard_book_id"] = book_ref
        meta["merge"] = merge
        store.patch_point(str(row["kp_id"]), meta=meta)
        changed += 1
    return changed


def _merge_evidence(
    request: Request, store: Any, *, course: dict[str, Any], standard_book_id: str
) -> dict[str, Any]:
    """组装一次归并判定所需的只读证据（标准本骨架＋来源未入表候选＋来源独占章）。"""
    course_id = str(course["learn_course_id"])
    outline = store.list_outline(course_id, exclude_rejected=True, plane=PLANE_COURSE)
    points, _total = store.list_points(
        course_id=course_id, kind="point", limit=2000, exclude_rejected=True,
        plane=PLANE_COURSE,
    )
    chapters = sorted((row for row in outline if row.get("depth") == 1), key=_order_key)
    chapter_points: dict[str, list[dict[str, Any]]] = {str(ch["kp_id"]): [] for ch in chapters}
    for point in points:
        parent = str(point.get("parent_kp_id") or "")
        if parent in chapter_points:
            chapter_points[parent].append(point)
    key_index: dict[str, str] = {}
    known_keys: dict[str, set[str]] = {}
    standard: list[dict[str, Any]] = []
    for chapter in chapters:
        kp_id = str(chapter["kp_id"])
        key_index[merge_key(str(chapter.get("name") or ""))] = kp_id
        for alias in chapter.get("aliases") or []:
            key_index.setdefault(merge_key(str(alias or "")), kp_id)
        names = set()
        for point in chapter_points[kp_id]:
            names.add(merge_key(str(point.get("name") or "")))
            for alias in point.get("aliases") or []:
                names.add(merge_key(str(alias or "")))
        known_keys[kp_id] = names - {""}
        standard.append({
            "kp_id": kp_id,
            "name": str(chapter.get("name") or ""),
            "points": [
                {"kp_id": str(p["kp_id"]), "name": str(p.get("name") or "")}
                for p in chapter_points[kp_id]
            ],
        })
    known_detail = {str(p["from_detail_id"]) for p in points if p.get("from_detail_id")}
    known_sources: set[tuple[str, str]] = set()
    for point in points:
        for item in ((point.get("meta") or {}).get("merge") or {}).get("sources") or []:
            if isinstance(item, dict):
                known_sources.add(
                    (str(item.get("book_id") or ""), str(item.get("node_id") or ""))
                )
    roles = _book_roles(_tracker_book_rows(request))
    groups: list[dict[str, Any]] = []
    unmapped: list[dict[str, Any]] = []
    sources_out: list[dict[str, Any]] = []
    for book_ref in _merge_book_refs(course):
        if book_ref == standard_book_id or not _is_textbook(roles.get(book_ref, [])):
            continue
        status, nodes = _kp_workspace(request, book_ref)
        if status != 200:
            sources_out.append({
                "book_id": book_ref, "ok": False, "status": status,
                "candidates": 0, "unmapped_chapters": 0,
            })
            continue
        part = _kp_split_workspace(nodes)
        mapped: dict[str, str] = {}
        book_unmapped = 0
        for chapter in part["chapters"]:
            target = key_index.get(merge_key(str(chapter.get("name") or "")))
            node_key = str(chapter.get("node_id") or "")
            if target:
                mapped[node_key] = target
                continue
            book_unmapped += 1
            start, end = _kp_page_window(chapter)
            unmapped.append({
                "book_id": book_ref, "node_id": node_key,
                "name": str(chapter.get("name") or ""),
                "page_start": start, "page_end": end,
                "points": [
                    str(node.get("name") or "")
                    for node in part["by_chapter"].get(node_key, [])
                ],
            })
        candidates = 0
        for chapter_node, target in mapped.items():
            group = next((g for g in groups if g["chapter_kp_id"] == target), None)
            if group is None:
                chapter_name = next(
                    (str(ch["name"]) for ch in chapters if str(ch["kp_id"]) == target), ""
                )
                group = {"chapter_kp_id": target, "chapter_name": chapter_name, "points": []}
                groups.append(group)
            for node in part["by_chapter"].get(chapter_node, []):
                node_id = str(node.get("node_id") or "")
                name = str(node.get("name") or "")
                if not name or node_id in known_detail or (book_ref, node_id) in known_sources:
                    continue
                if merge_key(name) in known_keys.get(target, set()):
                    continue
                start, end = _kp_page_window(node)
                group["points"].append({
                    "book_id": book_ref, "node_id": node_id, "name": name,
                    "page_start": start, "page_end": end,
                })
                candidates += 1
        sources_out.append({
            "book_id": book_ref, "ok": True, "status": 200,
            "candidates": candidates, "unmapped_chapters": book_unmapped,
        })
    return {
        "standard": standard,
        "groups": [group for group in groups if group["points"]],
        "unmapped": unmapped,
        "sources": sources_out,
        "rows": [*outline, *points],
    }


def _merge_propose(
    request: Request, evidence: dict[str, Any], requirement: str | None = None
) -> dict[str, Any]:
    if not evidence["groups"] and not evidence["unmapped"]:
        return {"ops": [], "model_ref": "", "called": False}
    try:
        proposal = learn_merge.propose(
            request.app.state.settings,
            standard=evidence["standard"],
            groups=evidence["groups"],
            unmapped=evidence["unmapped"],
            requirement=requirement,
        )
    except LearnConflict as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    proposal["called"] = True
    return proposal


def _merge_snapshot(store: Any, course_id: str) -> dict[str, Any]:
    rows, _total = store.list_points(
        course_id=course_id, kind=None, limit=100000, plane=PLANE_COURSE
    )
    path = _merge_snapshot_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"rows": len(rows), "path": str(path)}


def _merge_prepare(
    request: Request, store: Any, course: dict[str, Any], standard_book_id: str | None
) -> tuple[str, dict[str, Any]]:
    book_refs = _merge_book_refs(course)
    roles = _book_roles(_tracker_book_rows(request))
    standard = standard_book_id or _merge_standard_id(
        store, str(course["learn_course_id"]), book_refs, roles
    )
    if standard not in book_refs:
        raise HTTPException(status_code=404, detail=f"课程里没有这本书：{standard}")
    if not _is_textbook(roles.get(standard, [])):
        raise HTTPException(status_code=422, detail="标准本只能选本课程的教材")
    evidence = _merge_evidence(request, store, course=course, standard_book_id=standard)
    return standard, evidence


@router.get("/courses/{course_id}/merge")
def merge_overview(request: Request, course_id: str) -> dict[str, Any]:
    """合并屏开场：标准本、可选教材与现有骨架读数（只读，零写入）。"""
    store = _knowledge(request)
    course = _guard(_store(request).get_course, course_id)
    book_refs = _merge_book_refs(course)
    roles = _book_roles(_tracker_book_rows(request))
    standard = _merge_standard_id(
        store, str(course["learn_course_id"]), book_refs, roles
    )
    outline = store.list_outline(
        str(course["learn_course_id"]), exclude_rejected=True, plane=PLANE_COURSE
    )
    points, _total = store.list_points(
        course_id=str(course["learn_course_id"]), kind="point", limit=2000,
        exclude_rejected=True, plane=PLANE_COURSE,
    )
    labels = {
        str(res.get("ref_id") or ""): str(res.get("label") or "")
        for res in (course.get("resources") or [])
    }
    multi = 0
    for row in [*outline, *points]:
        sources = ((row.get("meta") or {}).get("merge") or {}).get("sources") or []
        if len(sources) > 1:
            multi += 1
    return {
        "course_id": course_id,
        "standard_book_id": standard,
        "books": [
            {
                "book_ref": ref,
                "label": labels.get(ref) or ref,
                "textbook": _is_textbook(roles.get(ref, [])),
            }
            for ref in book_refs
        ],
        "chapters": sum(1 for row in outline if row.get("depth") == 1),
        "points": len(points),
        "aliased": sum(
            1 for row in [*outline, *points] if row.get("aliases")
        ),
        "multi_source": multi,
        "ready": any(row.get("depth") == 1 for row in outline),
    }


@router.put("/courses/{course_id}/merge/standard")
def set_merge_standard(
    request: Request, course_id: str, body: MergeStandardBody
) -> dict[str, Any]:
    """改选标准本：写入课程内全部目录行的 `meta.merge.standard_book_id`（零 DDL）。"""
    store = _knowledge(request)
    course = _guard(_store(request).get_course, course_id)
    if body.book_ref not in _merge_book_refs(course):
        raise HTTPException(status_code=404, detail=f"课程里没有这本书：{body.book_ref}")
    roles = _book_roles(_tracker_book_rows(request))
    if not _is_textbook(roles.get(body.book_ref, [])):
        raise HTTPException(status_code=422, detail="标准本只能选本课程的教材")
    changed = _merge_persist_standard(
        store, str(course["learn_course_id"]), body.book_ref
    )
    return {
        "standard_book_id": body.book_ref,
        "rows_updated": changed,
        "persisted": changed > 0,
    }


@router.get("/courses/{course_id}/merge/proposal")
def merge_proposal(
    request: Request, course_id: str, standard: str | None = Query(default=None)
) -> dict[str, Any]:
    """只读提案：候选证据→模型判定→确定性校验；不写共享表、不落快照。"""
    store = _knowledge(request)
    course = _guard(_store(request).get_course, course_id)
    standard_id, evidence = _merge_prepare(request, store, course, standard)
    proposal = _merge_propose(request, evidence)
    accepted, rejected = learn_merge.validate_ops(
        proposal["ops"], rows=evidence["rows"]
    )
    return {
        "course_id": course_id,
        "standard_book_id": standard_id,
        "model_ref": proposal["model_ref"],
        "llm_called": proposal["called"],
        "ops": accepted,
        "rejected": rejected,
        "sources": evidence["sources"],
    }


# 合并应用腿的单活闸：一次应用含一轮本地模型生成（真机 10 分钟量级），两次并发会在同一
# 模型槽位上互相拉长到网关读超时（2026-11-12 真机两轮 ReadTimeout 取证）。进程内非阻塞，
# 撞上即 409、零写入；不做跨进程排队（服务重启即清空）。
_MERGE_APPLY_LOCK = threading.Lock()


@router.post("/courses/{course_id}/merge/apply")
def merge_apply(
    request: Request, course_id: str, body: MergeApplyBody
) -> dict[str, Any]:
    """一键合并（R3 甲）：写前快照 → 提案 → 校验 → 自动落笔 → 逐本回执。"""
    if not _MERGE_APPLY_LOCK.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="合并生成正在进行，请等本轮结束再点")
    try:
        return _merge_apply_locked(request, course_id, body)
    finally:
        _MERGE_APPLY_LOCK.release()


def _merge_apply_locked(
    request: Request, course_id: str, body: MergeApplyBody
) -> dict[str, Any]:
    store = _knowledge(request)
    course = _guard(_store(request).get_course, course_id)
    standard_id, evidence = _merge_prepare(request, store, course, body.standard_book_id)
    requirement = str(body.requirement or "").strip() or None
    proposal = _merge_propose(request, evidence, requirement)
    accepted, rejected = learn_merge.validate_ops(proposal["ops"], rows=evidence["rows"])
    snapshot = _merge_snapshot(store, str(course["learn_course_id"]))
    persisted = _merge_persist_standard(store, str(course["learn_course_id"]), standard_id)
    coords = {
        "domain_id": "",
        "domain_label": "",
        "course_label": str(course.get("name") or course_id),
    }
    catalog = _catalog_index_safe(request).get(course_id) or {}
    coords["domain_id"] = str(catalog.get("domain_id") or "")
    coords["domain_label"] = str(catalog.get("domain_label") or "")
    labels = {
        str(row["kp_id"]): str(row.get("name") or "")
        for row in evidence["rows"]
        if row.get("node_kind") == "outline"
    }
    result = learn_merge.apply_ops(
        store, accepted, course_id=str(course["learn_course_id"]),
        coords=coords, standard_book_id=standard_id, chapter_labels=labels,
    )
    return {
        "course_id": course_id,
        "standard_book_id": standard_id,
        "standard_rows_updated": persisted,
        "snapshot": snapshot,
        "proposal": {
            "model_ref": proposal["model_ref"],
            "llm_called": proposal["called"],
            "ops": accepted,
            "rejected": rejected,
            "sources": evidence["sources"],
        },
        "result": result,
    }


@router.post("/courses/{course_id}/knowledge-points/sync")
def sync_course_knowledge_points(request: Request, course_id: str) -> dict[str, Any]:
    """提升同步腿：逐本教材把在册 `af_kp` 成品投影进共享主表（学习面读源，REQ-144 裁乙）。

    读腿＝④ 工作区 `GET /books/{book_id}/kp`（一比一透传，本层不别名）；过滤三道＝教材角色
    （`textbook` 判据，T5）、在册（`gen_status != rejected`）、非前置后置（`toc_role != reference`）；
    章层（`depth=1`）走课程级 `upsert_outline`：按 `(父节点, merge_key)` 命中即合、未命中新建
    （R6 并集），不整树替换、不物删（R4）；知识点层先按提升锚 `from_detail_id`、再按
    `meta.merge.sources`、最后按 `merge_key` 命中即合，全无命中才 `add_point`。
    逐本隔离：8902 连接失败 503（整次不执行）、单本上游非 200 只在该本报告 `ok=false`、
    零纯净章且本腿未在此落过笔＝整本跳过（保护未梳理／半梳理教材的人工目录子树）。
    角色取不到＝未知、不过滤（判据只在有证据时收紧）。
    确认位＝按上游 `af_kp.confirmed` 镜像带入（1→`confirmed`、0 或缺键→`unconfirmed`）且只升不降，
    本腿永不写 `rejected`（ADR 0027 D2③）。
    """
    store = _knowledge(request)
    course = _guard(_store(request).get_course, course_id)
    catalog = _catalog_index_safe(request).get(course_id) or {}
    coords = {
        "domain_id": str(catalog.get("domain_id") or ""),
        "domain_label": str(catalog.get("domain_label") or ""),
        "course_label": str(catalog.get("name") or course_id),
    }
    book_refs = [
        str(res.get("ref_id") or "")
        for res in (course.get("resources") or [])
        if str(res.get("kind") or "") == "book" and str(res.get("ref_id") or "")
    ]
    roles = _book_roles(_tracker_book_rows(request))
    # 标准本＝课程声明顺序里的第一本教材（无教材时退回第一本书），随行写入 meta.merge
    standard_book_id = next(
        (ref for ref in book_refs if _is_textbook(roles.get(ref, []))),
        book_refs[0] if book_refs else "",
    )
    books_out: list[dict[str, Any]] = []
    for book_ref in book_refs:
        if not _is_textbook(roles.get(book_ref, [])):
            # 非教材（习题集／答案本）整本不进学习面（T5）：不起读腿、零写入，已有提升行不动
            # （存量清理是另一件事，判据本身不带删除动作）
            books_out.append({
                "book_ref": book_ref, "ok": True, "skipped_role": True, "skipped_empty": False,
                "chapters": {
                    "hit": 0, "aliased": 0, "anchored": 0, "created": 0,
                    "dropped": 0, "orphaned_points": 0,
                },
                "points": {
                    "hit": 0, "aliased": 0, "anchored": 0, "created": 0,
                    "reused": 0, "skipped": 0, "unmatched_outline": 0,
                },
            })
            continue
        books_out.append(
            _sync_book_knowledge(
                request, store, course_id=str(course["learn_course_id"]), book_ref=book_ref,
                coords=coords,
            )
        )
    ok_books = [item for item in books_out if item.get("ok")]
    return {
        "course_id": course_id,
        "standard_book_id": standard_book_id,
        "books": books_out,
        "totals": {
            "chapters": {
                key: sum(item["chapters"][key] for item in ok_books)
                for key in ("hit", "aliased", "anchored", "created", "dropped", "orphaned_points")
            },
            "points": {
                key: sum(item["points"][key] for item in ok_books)
                for key in (
                    "hit", "aliased", "anchored", "created", "reused", "skipped",
                    "unmatched_outline",
                )
            },
        },
    }


# ---------- 学习面正文读腿（REQ-167：数据根只读，AF 停机也可读） ----------


def _book_data_dir(settings: Any, course_id: str, book_id: str) -> Path:
    """书的数据根目录：复用正文腿的双闸（相对路径、`parsed/` 前缀、不越根）。"""
    return _narrative_path(settings, f"parsed/{course_id}/{book_id}")


def _book_job_id(store: Any, course_id: str, book_id: str) -> str:
    """书的解析批次号：书目层行 `source_ref.job_id` 优先；无该键时交给目录扫描。"""
    for row in store.list_outline(course_id, book_id, plane=PLANE_BOOK):
        ref = row.get("source_ref") or {}
        if str(ref.get("ref_id") or "") == book_id and str(ref.get("job_id") or ""):
            return str(ref["job_id"])
    return ""


def _page_file(
    settings: Any, course_id: str, book_id: str, job_id: str, page_no: int, suffix: str
) -> Path | None:
    """在一本书的 `versions/<job>/pages/` 里找该页文件；指针缺席或指向落空时扫批次目录。"""
    base = _book_data_dir(settings, course_id, book_id)
    name = f"p{page_no:04d}{suffix}"
    if job_id:
        candidate = base / "versions" / job_id / "pages" / name
        if candidate.is_file():
            return candidate
    versions = base / "versions"
    if versions.is_dir():
        for child in sorted(versions.iterdir()):
            candidate = child / "pages" / name
            if child.is_dir() and candidate.is_file():
                return candidate
    return None


@router.get("/courses/{course_id}/books/{book_id}/pages/{page_no}")
def get_book_page_local(request: Request, course_id: str, book_id: str, page_no: int) -> dict[str, Any]:
    """页正文直读数据根（形状同 8902 页接口）：`page_no` 根侧补写，`image_url` 指本服务页图腿。"""
    _guard(_store(request).get_course, course_id)
    store = _optional_knowledge(request)
    job_id = _book_job_id(store, course_id, book_id) if store is not None else ""
    path = _page_file(
        request.app.state.settings, course_id, book_id, job_id, page_no, ".blocks.json"
    )
    if path is None:
        raise HTTPException(
            status_code=404, detail=f"该页正文不在数据根里：{book_id} 第 {page_no} 页"
        )
    try:
        blocks = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=503, detail=f"数据根页文件不可读：{type(exc).__name__}"
        ) from exc
    return {
        "page_no": page_no,
        "blocks": blocks,
        "image_url": str(request.url_for(
            "get_book_page_image_local",
            course_id=course_id, book_id=book_id, page_no=page_no,
        )),
    }


@router.get("/courses/{course_id}/books/{book_id}/pages/{page_no}/image")
def get_book_page_image_local(
    request: Request, course_id: str, book_id: str, page_no: int,
) -> FileResponse:
    """页图直读数据根（PNG）；与页正文共用批次解析，缺图 404。"""
    _guard(_store(request).get_course, course_id)
    store = _optional_knowledge(request)
    job_id = _book_job_id(store, course_id, book_id) if store is not None else ""
    path = _page_file(request.app.state.settings, course_id, book_id, job_id, page_no, ".png")
    if path is None:
        raise HTTPException(
            status_code=404, detail=f"该页图片不在数据根里：{book_id} 第 {page_no} 页"
        )
    return FileResponse(path, media_type="image/png")


# ---------- 长文正文读文件腿（ADR 0026 D5：正文不落库，按 narrative_ref 取） ----------


def _narrative_path(settings: Any, ref: str) -> Path:
    """双闸：拒绝绝对路径、拒绝越数据根、只允许 `parsed/` 前缀（数据根内的既有白名单区）。"""
    pure = PurePosixPath(ref.replace("\\", "/"))
    if pure.is_absolute() or (len(ref) > 1 and ref[1] == ":"):
        raise HTTPException(status_code=422, detail="正文指针必须是数据根相对路径，不接受绝对路径")
    parts = [str(part) for part in pure.parts]
    if not parts or parts[0] != NARRATIVE_ALLOWED_PREFIX:
        raise HTTPException(
            status_code=422, detail=f"正文指针只能指向数据根内 {NARRATIVE_ALLOWED_PREFIX}/ 目录"
        )
    if ".." in parts:
        raise HTTPException(status_code=422, detail="正文指针不得越出数据根")
    root = Path(settings.data_root_path).resolve()
    target = (root / Path(*parts)).resolve()
    if not target.is_relative_to(root):
        raise HTTPException(status_code=422, detail="正文指针不得越出数据根")
    return target


@router.get("/knowledge-points/{kp_id}/narrative")
def get_point_narrative(request: Request, kp_id: str) -> dict[str, Any]:
    """按主表 `narrative_ref` 取长文正文；指针悬空＝可见降级（明示缺失，不静默回落空串）。"""
    store = _knowledge(request)
    row = _guard(store.get_point, kp_id)
    ref = str(row.get("narrative_ref") or "")
    base = {"kp_id": kp_id, "narrative_ref": ref}
    if not ref:
        return {**base, "available": False, "content": "",
                "reason": "这条知识点还没有登记正文指针"}
    path = _narrative_path(request.app.state.settings, ref)
    if not path.is_file():
        return {**base, "available": False, "content": "",
                "reason": "指针指向的正文文件不在数据根里（可能已被移动或删除）"}
    data = path.read_bytes()
    truncated = len(data) > NARRATIVE_MAX_BYTES
    return {
        **base,
        "available": True,
        "content": data[:NARRATIVE_MAX_BYTES].decode("utf-8", errors="replace"),
        "truncated": truncated,
        "bytes": len(data),
        "reason": "",
    }


# ---------- REQ-117 W9：注解按需生成腿（§V2.11；生成经网关，前端不拼 prompt、不直调 /llm/*） ----------


class AnnotationGenerateBody(BaseModel):
    course_id: str = Field(min_length=1)
    target_kind: Literal["point", "chapter"]
    kp_id: str = Field(min_length=1)
    part: Literal["summary", "key_points", "annotation"]


def _page_block_text(data: Any) -> str:
    """书页 → 取材文本（与前端 `blockText` 同口径：公式取 latex、表取 html、列表取 items）。"""
    if not isinstance(data, dict):
        return ""
    blocks = data.get("blocks")
    if isinstance(blocks, dict):
        blocks = blocks.get("blocks")
    out: list[str] = []
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        kind = str(block.get("type") or "")
        if kind == "formula":
            text = str(block.get("latex") or "")
        elif kind == "table":
            text = str(block.get("html") or "")
        elif kind == "list":
            text = "\n".join(str(item) for item in (block.get("items") or []))
        else:
            text = str(block.get("text") or "")
        if text.strip():
            out.append(text.strip())
    return "\n".join(out)


def _annotation_source(request: Request, window: Any, part: str) -> tuple[str, int, str]:
    """按页窗取取材正文（经既有 8900 书页读面）；返回 (文本, 首个可用页, ref_id)。"""
    window = window if isinstance(window, dict) else {}
    ref_id = str(window.get("ref_id") or "")
    try:
        start = int(window.get("page_start") or 0)
        end = int(window.get("page_end") or start)
    except (TypeError, ValueError):
        return "", 0, ref_id
    client = getattr(request.app.state, "axiom_client", None)
    if not ref_id or start <= 0 or end < start or client is None:
        return "", 0, ref_id
    limit = learn_annotations.source_page_limit(part)
    chunks: list[str] = []
    first_page = 0
    for page in range(start, min(end, start + limit - 1) + 1):
        try:
            text = _page_block_text(client.get_book_page(ref_id, page))
        except Exception:  # noqa: BLE001 - 单页取不到即跳过，全窗零文本由调用方降 503
            continue
        if not text:
            continue
        first_page = first_page or page
        chunks.append(text)
    return "\n".join(chunks), first_page, ref_id


def _annotation_target(
    request: Request, store: Any, course: dict[str, Any], body: AnnotationGenerateBody
) -> tuple[dict[str, Any], dict[str, Any]]:
    """目标定位：投影行给取材页窗（章＝章行／条＝point 行），主表行给名称与坐标。

    知识点主表不可达＝503，投影序列里没有这一条＝404（未归档池与别课知识点都不给生成）。
    """
    knowledge = _optional_knowledge(request)
    if knowledge is None:
        raise HTTPException(status_code=503, detail="知识点数据还没准备好，暂时生成不了")
    units, chapters, _rows = _course_tree(request, store, course)
    rows = chapters if body.target_kind == "chapter" else units
    projected = next((row for row in rows if str(row.get("kp_id") or "") == body.kp_id), None)
    if projected is None:
        raise HTTPException(status_code=404, detail=f"学习域实体不存在：{body.kp_id}")
    return _guard(knowledge.get_point, body.kp_id), projected


def _annotation_intros(request: Request, course_id: str, book_ref: str) -> tuple[str, str]:
    """提示词的两段背景（REQ-143 W5）：课程介绍（目录行 description）与教材介绍（`qt_books.meta.intro`）。

    两枚都走本仓既有的可降级读腿：8901 不可达时返回空串，`build_prompt` 整段不渲染，
    生成腿不因背景缺失而失败（独立性铁律）。
    """
    catalog = _catalog_index_safe(request).get(course_id) or {}
    course_intro = str(catalog.get("description") or "").strip()
    book_intro = ""
    if book_ref:
        book_intro = _book_intros(_tracker_book_rows(request)).get(book_ref, "")
    return course_intro, book_intro


@router.post("/annotations/generate")
def generate_annotation(request: Request, body: AnnotationGenerateBody) -> dict[str, Any]:
    """按需生成注解（C18＋REQ-143 W5）：章级覆写章行 `summary`／`meta.chapter_key_points`，
    条级总结覆写主表 `summary`、条级注解追加 `angles` 一元素（同角不堆叠，ADR 0026 D10）；
    两式的正文长文都仍只由 `narrative_ref` 指。
    """
    if body.target_kind not in learn_annotations.PART_TARGETS[body.part]:
        raise HTTPException(
            status_code=422, detail="生成用途与目标层不匹配：章＝章节总结／学习要点，条＝总结与注解"
        )
    store = _store(request)
    course = _guard(store.get_course, body.course_id)
    row, projected = _annotation_target(request, store, course, body)
    text, _first_page, ref_id = _annotation_source(request, projected.get("source_ref"), body.target_kind)
    if not text:
        label = "章" if body.target_kind == "chapter" else "条"
        raise HTTPException(status_code=503, detail=f"这一{label}的正文还没准备好，暂时生成不了")
    course_intro, book_intro = _annotation_intros(request, body.course_id, ref_id)
    key = learn_annotations.throttle_key(body.course_id, body.target_kind, body.kp_id, body.part)
    if body.target_kind == "chapter":
        hit = learn_annotations.cached(key)
        if hit is not None:
            return hit
    outcome = learn_annotations.generate(
        request.app.state.settings,
        body.part,
        body.target_kind,
        str(row["name"]),
        text,
        course_intro=course_intro,
        book_intro=book_intro,
        existing_intro=str(row.get("summary") or ""),
    )
    if not outcome["ok"]:
        raise HTTPException(status_code=502, detail=f"生成没能完成：{outcome['reason']}，可以再点一次")
    target = {"kind": body.target_kind, "kp_id": body.kp_id, "name": str(row["name"])}
    knowledge = _knowledge(request)
    if body.target_kind == "chapter":
        fields: dict[str, Any] = (
            {"summary": outcome["text"]}
            if body.part == "summary"
            else {"meta": {"chapter_key_points": outcome["items"]}}
        )
        saved = _guard(knowledge.patch_point, body.kp_id, **fields)
        chapter = {
            "kp_id": body.kp_id,
            "summary": saved.get("summary") or "",
            "key_points": list((saved.get("meta") or {}).get("chapter_key_points") or []),
        }
        response = {"ok": True, "target": target, "chapter": chapter}
    elif body.part == "summary":
        saved = _guard(knowledge.patch_point, body.kp_id, summary=outcome["text"])
        response = {"ok": True, "target": target, "point": _point_out(saved)}
    else:
        angle = PART_ANGLES[body.part]
        saved = _guard(
            knowledge.append_angle, body.kp_id, angle, note=str(outcome["text"] or "")
        )
        response = {"ok": True, "target": target, "point": _point_out(saved)}
    if body.target_kind == "chapter":
        learn_annotations.remember(key, response)
    return response


# ---------- M6：章节目录树（outline 行）与知识点归属 ----------


def _require_catalog_course(request: Request, course_id: str) -> dict[str, Any]:
    course = _course_index(_catalog(request)).get(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail=f"课程不存在：{course_id}")
    return course


@router.get("/courses/{course_id}/outline")
def get_outline(
    request: Request, course_id: str, book: str | None = Query(default=None)
) -> dict[str, Any]:
    """章节树一次取全（前序平铺 + 每节点本章知识点计数），左栏按 depth 缩进渲染。

    学习面判据＝排除 `rejected`（ADR 0027 D3）：驳回的章行不再进目录，其余照画。
    """
    store = _knowledge(request)
    _require_catalog_course(request, course_id)
    return {
        "course_id": course_id,
        "book_ref": book or "",
        "outline": store.list_outline(
            course_id, book, exclude_rejected=True,
            plane=PLANE_BOOK if book else PLANE_COURSE,
        ),
    }


@router.put("/courses/{course_id}/outline")
def put_outline(request: Request, course_id: str, body: OutlineTreeBody) -> dict[str, Any]:
    """目录确认后的整树写入：幂等替换同 book_ref 的 outline 子树；写入只落结构、不替人签字
    （新建行按列默认落 `unconfirmed`，ADR 0027 D2）。

    point 行一律不删；其父 outline 被替换掉时归未归档池（parent_kp_id=NULL）。
    坐标列按课程目录补全（REQ-118 D1）。
    """
    store = _knowledge(request)
    course = _require_catalog_course(request, course_id)
    _validate_outline_tree(body.tree)
    result = _guard(
        store.replace_outline,
        course_id,
        body.book_ref,
        body.tree,
        domain_id=str(course.get("domain_id") or ""),
        domain_label=str(course.get("domain_label") or ""),
        course_label=str(course.get("name") or ""),
    )
    return {
        **result, "book_ref": body.book_ref,
        "outline": store.list_outline(course_id, body.book_ref, plane=PLANE_BOOK),
    }


@router.patch("/knowledge-points/{kp_id}")
def patch_knowledge_point(request: Request, kp_id: str, body: PointPatchBody) -> dict[str, Any]:
    """人工面移动与改名：开放归属、展示名、顺序提示与摘要；`confirm_state` 的背书／驳回／翻案
    也只走本端点（四分类 `type` 不走）。"""
    store = _knowledge(request)
    row = _guard(store.get_point, kp_id)
    fields = {k: getattr(body, k) for k in body.model_fields_set}
    if "parent_kp_id" in fields:
        _validate_parent(store, row, fields["parent_kp_id"])
    moved = _guard(store.patch_point, kp_id, **fields)
    return _point_out(moved)


def _validate_parent(store: Any, row: dict[str, Any], parent_kp_id: str | None) -> None:
    if parent_kp_id is None:
        return
    if parent_kp_id == row["kp_id"]:
        raise HTTPException(status_code=422, detail="不能把节点挂到自己下面")
    parent = _guard(store.get_point, parent_kp_id)
    if parent["node_kind"] != "outline":
        raise HTTPException(status_code=422, detail="只能挂在目录节点（章/节）下")
    if row["node_kind"] == "outline":
        cursor: dict[str, Any] = parent
        seen = {row["kp_id"]}
        while cursor.get("parent_kp_id"):
            if cursor["parent_kp_id"] in seen:
                raise HTTPException(status_code=422, detail="目录层级成环")
            seen.add(cursor["parent_kp_id"])
            cursor = _guard(store.get_point, cursor["parent_kp_id"])


# ---------- 练习与复习（qe_question / qe_attempt；到期态由流水重放） ----------


# 题源书目的可用角色（R-11 宽容读：qt_books.roles 数组含其一即认）
QUESTION_BOOK_ROLES = ("textbook", "exercises", "solutions")
# 三态过滤位取值（resolved / bookmarked / retired 共用；all=不过滤）
TRI_STATE_FILTERS = ("true", "false", "all")


def _enum_or_422(value: str | None, allowed: tuple[str, ...], label: str) -> None:
    """查询面闭集校验：None 表示不过滤，其余非闭集值一律 422。"""
    if value is not None and value not in allowed:
        raise HTTPException(status_code=422, detail=f"{label} 必须是 {allowed} 之一")


def _question_invariant_error(row: dict[str, Any]) -> str | None:
    """题面不变量单点判定（入库与改列共用）：违规返回说明，合规返回 None。

    裁决 ⑨＝`answer_source=none` 的题只能作 flashcard 自评（无答案不阻塞入库，也不进判分路径）。
    """
    if not str(row.get("stem") or "").strip():
        return "stem 不可为空"
    kind = row.get("kind") or "quiz"
    if kind == "quiz":
        if row.get("question_type") not in QUESTION_TYPES:
            return f"quiz 题的 question_type 必须是 {QUESTION_TYPES} 之一"
        if row.get("answer_source") == "none":
            return "answer_source=none 的题只能作 flashcard 自评（裁决 ⑨）"
        if not str(row.get("expected_answer") or "").strip():
            return "quiz 题必须有 expected_answer"
        if row.get("question_type") == "choice":
            labels = sorted(str((o or {}).get("label") or "").strip().upper() for o in row.get("options") or [])
            if labels != ["A", "B", "C", "D"]:
                return "choice 题的 options 必须是标签 A/B/C/D 恰好四项"
        if row.get("question_type") == "open" and not (row.get("keywords") or []):
            return "open 题必须有 keywords 关键词表"
    if kind == "flashcard" and not str(row.get("answer_back") or "").strip():
        return "flashcard 必须有背面内容 answer_back"
    return None


class QuestionItemBody(BaseModel):
    """入库项：结构闭集与裁决 ⑨ 在 API 面校验（缝 5 输入面；store 只兜空题干）。

    `unit_id`／`course_label` 随单元树与列面收敛退役（ADR 0026 D2/D9），多余键一律忽略。
    """

    stem: str
    kind: str = "quiz"
    question_type: str | None = None
    options: list[dict[str, Any]] | None = None
    expected_answer: str | None = None
    keywords: list[str] | None = None
    explanation: str = ""
    answer_back: str = ""
    difficulty: str = "medium"
    kp_type: str | None = None
    source_kind: str = "exercise_book"
    answer_source: str = "none"
    book_ref: str = ""
    source_ref: dict[str, Any] | None = None
    kp_id: str | None = None
    meta: dict[str, Any] | None = None

    @field_validator("kind", "question_type", "difficulty", "source_kind", "answer_source", "kp_type")
    @classmethod
    def _closed_sets(cls, v: str | None, info: ValidationInfo) -> str | None:
        allowed = {
            "kind": QUESTION_KINDS,
            "question_type": QUESTION_TYPES,
            "difficulty": DIFFICULTIES,
            "source_kind": SOURCE_KINDS,
            "answer_source": ANSWER_SOURCES,
            "kp_type": KP_TYPES,
        }[info.field_name]
        if v is not None and v not in allowed:
            raise ValueError(f"{info.field_name} 必须是 {allowed} 之一")
        return v

    @model_validator(mode="after")
    def _invariants(self) -> QuestionItemBody:
        error = _question_invariant_error(self.model_dump())
        if error:
            raise ValueError(error)
        return self


class QuestionBatchBody(BaseModel):
    """批量入库请求体：一批一 `gen_batch`（抽取批次号），整批同事务（缝 6）。

    课程键只有共享 `qed_course.course_id` 一枚（D4：`learn_course_id` 随学习课程独立 ID 退役）。
    """

    course_id: str = Field(min_length=1)
    gen_batch: str = ""
    model_ref: str = ""
    questions: list[QuestionItemBody] = Field(min_length=1)


class QuestionPatchBody(BaseModel):
    """题行人工面白名单（extra=forbid）：`gen_batch`/`model_ref`/`stem_hash`/`course_id` 等
    产出事实不可改；`answer_back` 随裁决 ⑨ 的升级路径开放（壳列表的补列）。"""

    model_config = {"extra": "forbid"}

    kind: str | None = None
    question_type: str | None = None
    stem: str | None = None
    options: list[dict[str, Any]] | None = None
    expected_answer: str | None = None
    keywords: list[str] | None = None
    explanation: str | None = None
    answer_back: str | None = None
    difficulty: str | None = None
    kp_id: str | None = None
    answer_source: str | None = None
    retired: bool | None = None

    @field_validator("kind", "question_type", "difficulty", "answer_source")
    @classmethod
    def _closed_sets(cls, v: str | None, info: ValidationInfo) -> str | None:
        allowed = {
            "kind": QUESTION_KINDS,
            "question_type": QUESTION_TYPES,
            "difficulty": DIFFICULTIES,
            "answer_source": ANSWER_SOURCES,
        }[info.field_name]
        if v is not None and v not in allowed:
            raise ValueError(f"{info.field_name} 必须是 {allowed} 之一")
        return v


class AttemptBody(BaseModel):
    """作答提交体：`origin` 闭集，`review_date` 与唯一键 (owner, question_id, review_date, origin) 同义。

    `extra=forbid`＝`owner` 等所有权列不可由请求侧指定（D7：只由服务端注入）。
    """

    model_config = {"extra": "forbid"}

    question_id: str = Field(min_length=1)
    user_answer: str
    origin: str = "new"
    review_date: datetime | None = None
    self_result: str | None = None

    @field_validator("user_answer")
    @classmethod
    def _answer_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("user_answer 不可为空")
        return v

    @field_validator("origin")
    @classmethod
    def _origin_closed(cls, v: str) -> str:
        if v not in ATTEMPT_ORIGINS:
            raise ValueError(f"origin 必须是 {ATTEMPT_ORIGINS} 之一")
        return v

    @field_validator("self_result")
    @classmethod
    def _self_result_closed(cls, v: str | None) -> str | None:
        if v is not None and v not in SELF_RESULTS:
            raise ValueError(f"self_result 必须是 {SELF_RESULTS} 之一")
        return v


class AttemptPatchBody(BaseModel):
    """错题本人工位白名单（extra=forbid）：判分结果列不可手改；`resolved` 现为纯人工位（D9 C2）。"""

    model_config = {"extra": "forbid"}

    bookmarked: bool | None = None
    resolved: bool | None = None


def _practice(request: Request) -> Any:
    store = getattr(request.app.state, "practice_store", None)
    if store is None:
        store = _mount_practice_store(request.app)
    if store is None:
        raise HTTPException(status_code=503, detail="练习域存储未接入（数据库不可达或未配置）")
    return store


def _optional_practice(request: Request) -> Any | None:
    """练习域事实可得性探测（门的输入面）：不可得返回 None，门按零作答派生而不是 503（D-M3-4）。"""
    store = getattr(request.app.state, "practice_store", None)
    if store is not None:
        return store
    try:
        return _mount_practice_store(request.app)
    except Exception:  # noqa: BLE001 - 门只是读侧派生，练习腿不可达时学习面照常推进
        return None


def _mount_practice_store(app: Any) -> Any | None:
    """练习域两表懒接入：首个练习请求幂等建表并挂载（判例 DEFECT-009 知识点两表）。

    启动路径不触碰 MySQL（隔离铁律：测试 create_app 不连真实库）；未配置密码直接降级。
    建表失败只锁 `PRACTICE_MOUNT_RETRY_SECONDS` 秒：MySQL 瞬断恢复后无需重启进程即可自愈。
    """
    store = getattr(app.state, "practice_store", None)
    if store is not None:
        return store
    settings = app.state.settings
    if not settings.qed_db_password.get_secret_value():
        return None
    if time.monotonic() < getattr(app.state, "practice_store_retry_after", 0.0):
        return None
    from qed_engine.services.learn import practice as practice_store_module

    try:
        practice_store_module.ensure_tables(settings)
    except Exception as exc:  # noqa: BLE001 - 数据库不可达：短窗降级，不阻塞其他端点
        app.state.practice_store_retry_after = time.monotonic() + PRACTICE_MOUNT_RETRY_SECONDS
        logger.warning(
            "练习域两表建表跳过（数据库不可达），%.0fs 后重试：%s",
            PRACTICE_MOUNT_RETRY_SECONDS,
            type(exc).__name__,
        )
        return None
    app.state.practice_store_retry_after = 0.0
    app.state.practice_store = practice_store_module.MySQLPracticeStore(settings)
    return app.state.practice_store


def _axiom_parse_index(request: Request) -> dict[str, dict[str, Any]]:
    """8902 书目解析态（独立性铁律：8902 离线时返回空表，由调用方按空值降级）。"""
    try:
        rows = request.app.state.axiom_client.list_books() or []
    except Exception as exc:  # noqa: BLE001 - 解析侧不可达不影响题源书目可读
        logger.warning("8902 书目不可达，题源书目的解析态留空：%s", type(exc).__name__)
        return {}
    return {str(row.get("book_id") or ""): row for row in rows}


@router.get("/question-books")
def list_question_books(
    request: Request,
    course: str | None = Query(default=None),
    role: str | None = Query(default=None),
) -> dict[str, Any]:
    """题源书目（R-10 根侧透传 8901 + 应用层 roles 过滤）：抽取管线的选书入口。

    `roles` 为数组，含 `textbook/exercises/solutions` 其一即认为题源可用（R-11 宽容读）；
    课程归属**先取书库行 `course_id`，空则回退解析表（af_books）同列**——现网书库行该列全空
    （2026-10-07 真机核验），透传过滤会恒返空表，故过滤在 8900 侧做；解析侧离线按空值降级。
    可抽取页数取 `parsed_pages`（`pages_done`）；`parse_status` 由解析侧维护、现网恒 `pending`，
    只作展示不作判据。
    """
    _enum_or_422(role, QUESTION_BOOK_ROLES, "role")
    if course is not None:
        _require_catalog_course(request, course)
    rows = request.app.state.tracker_client.list_books() or []
    parse_index = _axiom_parse_index(request)
    books: list[dict[str, Any]] = []
    for row in rows:
        roles = [str(item) for item in (row.get("roles") or [])]
        if not any(item in QUESTION_BOOK_ROLES for item in roles):
            continue
        if role is not None and role not in roles:
            continue
        book_id = str(row.get("book_id") or "")
        info = parse_index.get(book_id) or {}
        row_course = str(row.get("course_id") or info.get("course_id") or "")
        if course is not None and row_course != course:
            continue
        books.append(
            {
                "book_id": book_id,
                "title": row.get("title") or book_id,
                "roles": roles,
                "course_id": row_course,
                "parse_status": str(info.get("parse_status") or ""),
                "page_count": int(info.get("page_count") or 0),
                "parsed_pages": int(info.get("pages_done") or 0),
            }
        )
    books.sort(key=lambda item: item["book_id"])
    return {"course_id": course, "books": books}


@router.post("/questions")
def add_questions(request: Request, body: QuestionBatchBody) -> dict[str, Any]:
    """人工确认后的批量入库：`(course_id, stem_hash)` 命中即跳（幂等），整批同事务。"""
    store = _practice(request)
    result = store.add_questions(
        course_id=body.course_id,
        items=[item.model_dump() for item in body.questions],
        gen_batch=body.gen_batch,
        model_ref=body.model_ref,
    )
    return {
        "created": result["created"],
        "skipped_duplicates": result["skipped_duplicates"],
        "gen_batch": body.gen_batch,
        "model_ref": body.model_ref,
        "questions": [public_question(row) for row in result["questions"]],
    }


def _exercise_source_kind(roles: list[str], source_book_id: str) -> str:
    """题源种类（`source_kind` 闭集）：按宿主书角色判定，角色不可得时按习题集计。

    教材章末习题（含配套并入教材的题行）＝`textbook_chapter`；纯题解书＝`solutions_book`；
    其余（自带答案的习题集／独立答案本）＝`exercise_book`。答案书 id 只影响 `answer_source`。
    """
    if "textbook" in roles:
        return "textbook_chapter"
    if "solutions" in roles and "exercises" not in roles:
        return "solutions_book"
    return "exercise_book"


def _exercise_chapter_name(node: dict[str, Any], index: dict[str, dict[str, Any]]) -> str:
    """题行所属章名：沿 `parent_id` 上溯到第一枚章行（`node_type=chapter`）；找不到给空串。"""
    parent_id = str(node.get("parent_id") or "")
    fallback = ""
    for _ in range(12):
        parent = index.get(parent_id)
        if parent is None:
            break
        name = str(parent.get("name") or "").strip()
        if fallback == "" and name:
            fallback = name
        if str(parent.get("node_type") or "") == "chapter" or int(parent.get("depth") or 0) <= 1:
            return name
        parent_id = str(parent.get("parent_id") or "")
    return fallback


def _sync_book_exercises(
    request: Request,
    store: Any,
    *,
    course_id: str,
    book_ref: str,
    nodes: list[dict[str, Any]],
    roles: list[str],
    only_node_ids: set[str] | None = None,
) -> dict[str, Any]:
    """单本工作区 → 题库投影（REQ-168 W2）：只认在册题行、只收三段齐备的题包。

    题包路径按 AF 同一条派生式现算（`narrative_ref` 只存文件名，路径由书目录拼出）；
    文件缺失、题面是指针句、解答是占位句都只计数不落库（机器不猜题）。

    **供给门（2026-11-20 用户令三步链）**：③ 确认这道题（切分对、题目对、题解对）之后才进
    课后练习；后台梳理屏展示全部题行，本腿只投影 `confirmed` 非零的行，未确认行记
    `skipped_unconfirmed`。确认门在先、题解门在后——已确认但缺解答仍记 `skipped_no_solution`，
    两件事各说各事。

    `only_node_ids` 非空时只处理集合内的题行（「只补未同步成功的」那条腿用），集合外的行
    连计数都不进——它们不是本轮的工作对象，混进 `skipped_*` 会让回执读成「这轮失败了很多」。
    """
    index = {str(node.get("node_id") or ""): node for node in nodes}
    counters = {
        "exercise_rows": 0, "skipped_rejected": 0, "skipped_no_pack": 0,
        "skipped_unconfirmed": 0, SKIP_NO_PROBLEM: 0, SKIP_NO_SOLUTION: 0,
        "created": 0, "updated": 0, "unchanged": 0, "skipped_duplicates": 0,
    }
    items: list[dict[str, Any]] = []
    for node in nodes:
        if not _kp_is_exercise_row(node):
            continue
        if only_node_ids is not None:
            if str(node.get("node_id") or "") not in only_node_ids:
                continue
        if str(node.get("gen_status") or "") == KP_REJECTED:
            counters["skipped_rejected"] += 1
            continue
        counters["exercise_rows"] += 1
        # 供给门：人工背书是唯一放行位（缺键按未确认，与 `_kp_confirmed_upstream` 同律）
        if not _kp_confirmed_upstream(node):
            counters["skipped_unconfirmed"] += 1
            continue
        raw_ref = str(node.get("narrative_ref") or "").strip()
        if not raw_ref:
            counters["skipped_no_pack"] += 1
            continue
        pack_ref = _kp_narrative_ref(course_id, book_ref, raw_ref)
        try:
            pack_path = _narrative_path(request.app.state.settings, pack_ref)
        except HTTPException:
            counters["skipped_no_pack"] += 1
            continue
        try:
            pack_text = pack_path.read_text(encoding="utf-8")
        except OSError:
            counters["skipped_no_pack"] += 1
            continue
        source_book_id = str(node.get("source_book_id") or "")
        item, reason = build_exercise_question(
            node=node,
            pack_text=pack_text,
            chapter_name=_exercise_chapter_name(node, index),
            source_kind=_exercise_source_kind(roles, source_book_id),
            answer_source=(
                "sibling_book" if source_book_id and source_book_id != book_ref else "same_page"
            ),
            book_ref=book_ref,
        )
        if item is None:
            counters[reason] += 1
            continue
        items.append(item)
    if items:
        result = store.upsert_exercise_questions(course_id=course_id, items=items)
        for key in ("created", "updated", "unchanged", "skipped_duplicates"):
            counters[key] = int(result.get(key) or 0)
    return {"book_ref": book_ref, "ok": True, **counters}


@router.post("/courses/{course_id}/exercises/sync")
def sync_course_exercises(
    request: Request,
    course_id: str,
    book: str | None = Query(default=None),
) -> dict[str, Any]:
    """习题题包同步腿（REQ-168 W2）：数据根题包 → `qe_question`，按 `source_ref.node_id` 幂等。

    逐本读 8902 工作区（教材与习题书都读：教材章末习题与配套并入的题行都在各自书里），
    只取在册 `node_type=exercise` 行与已落盘的题包；**只投影人工确认过的行**（2026-11-20 用户令：
    后台展示全部、课后练习只吃确认正确的），未确认只计数；未解答题只计数不入库（裁决 ⑨ 自评面）。
    8902 不可达整次 503；单本上游非 200 只在该本报告 `ok=false`。`book` 只允许课程声明内的书。
    """
    store = _practice(request)
    course = _guard(_store(request).get_course, course_id)
    book_refs = [
        str(res.get("ref_id") or "")
        for res in (course.get("resources") or [])
        if str(res.get("kind") or "") == "book" and str(res.get("ref_id") or "")
    ]
    if book is not None and book not in book_refs:
        raise HTTPException(status_code=404, detail=f"课程未声明这本书：{book}")
    targets = [book] if book is not None else book_refs
    roles = _book_roles(_tracker_book_rows(request))
    books_out: list[dict[str, Any]] = []
    for book_ref in targets:
        status, body = _kp_workspace_body(request, book_ref)
        if status != 200:
            books_out.append({"book_ref": book_ref, "ok": False, "status": status})
            continue
        nodes = [node for node in (body.get("nodes") or []) if isinstance(node, dict)]
        books_out.append(
            _sync_book_exercises(
                request, store, course_id=course_id, book_ref=book_ref,
                nodes=nodes, roles=list(roles.get(book_ref) or []),
            )
        )
    totals: dict[str, int] = {}
    for item in books_out:
        for key in (
            "exercise_rows", "skipped_rejected", "skipped_no_pack", "skipped_unconfirmed",
            SKIP_NO_PROBLEM, SKIP_NO_SOLUTION, "created", "updated", "unchanged",
            "skipped_duplicates",
        ):
            totals[key] = totals.get(key, 0) + int(item.get(key) or 0)
    return {"course_id": course_id, "books": books_out, "totals": totals}


def _require_book_in_course(request: Request, course_id: str, book: str) -> dict[str, Any]:
    """书的归属闸（三枚同步腿同岗）：`book` 必须是课程 `resources` 里声明的 `kind=book`。

    返回课程行供调用方复用（少查一次库）。越界 404 用中文点名，与写腿原口径一致。
    """
    course = _guard(_store(request).get_course, course_id)
    book_refs = [
        str(res.get("ref_id") or "")
        for res in (course.get("resources") or [])
        if str(res.get("kind") or "") == "book" and str(res.get("ref_id") or "")
    ]
    if book not in book_refs:
        raise HTTPException(status_code=404, detail=f"课程未声明这本书：{book}")
    return course


def _exercise_sync_counts(
    request: Request, course_id: str, book: str
) -> dict[str, Any]:
    """同步状态四数（零 DDL 现算）＋「还差哪些题」的 node_id 集合。

    口径与同步腿的供给门逐条对齐：在册题行剔除 rejected；可同步＝`confirmed≠0` 且有题包；
    已入库＝题库按 `course+book` 计 `source_ref.node_id` 非空的行（老手抽题无该键，不计）。
    `pending_node_ids` 是「已确认且有包、但 `node_id` 还不在题库里」的那些题——第二枚端点
    就只处理这一集合，重跑幂等、已入库的行零触碰。
    """
    status, body = _kp_workspace_body(request, book)
    if status != 200:
        raise HTTPException(status_code=503, detail=f"梳理侧不可达，同步状态未取到：{status}")
    nodes = [node for node in (body.get("nodes") or []) if isinstance(node, dict)]
    exercise_rows = 0
    confirmed_with_pack: list[dict[str, Any]] = []
    for node in nodes:
        if not _kp_is_exercise_row(node):
            continue
        if str(node.get("gen_status") or "") == KP_REJECTED:
            continue
        exercise_rows += 1
        if _kp_confirmed_upstream(node) and str(node.get("narrative_ref") or "").strip():
            confirmed_with_pack.append(node)
    rows, _total = _practice(request).list_questions(
        course_id=course_id, book_ref=book, retired="active", limit=PLAN_FETCH_LIMIT
    )
    synced_ids = {
        str((row.get("source_ref") or {}).get("node_id") or "").strip()
        for row in rows
        if str((row.get("source_ref") or {}).get("node_id") or "").strip()
    }
    pending = [
        str(node.get("node_id") or "")
        for node in confirmed_with_pack
        if str(node.get("node_id") or "") not in synced_ids
    ]
    return {
        "course_id": course_id,
        "book_ref": book,
        "exercise_rows": exercise_rows,
        "confirmed_with_pack": len(confirmed_with_pack),
        "synced": len(synced_ids),
        "gap": len(pending),
        "pending_node_ids": pending,
    }


@router.get("/courses/{course_id}/exercises/sync/status")
def sync_course_exercises_status(
    request: Request,
    course_id: str,
    book: str = Query(min_length=1),
) -> dict[str, Any]:
    """习题同步状态（四数，零 DDL 现算）：在册题行／已确认且有题包／已入库／缺口。

    供习题集梳理屏第三行的「同步状态」弹窗读数。口径见 `_exercise_sync_counts`：
    - `exercise_rows`＝在册 `node_type=exercise` 行（rejected 不计）；
    - `confirmed_with_pack`＝其中 `confirmed≠0` 且有 `narrative_ref` 的行（缺键按未确认，与
      `_kp_confirmed_upstream` 同律）——这是供给门实际会投影的规模；
    - `synced`＝题库里 `course+book` 下 `source_ref.node_id` 非空的行（老手抽题无该键，不计）；
    - `gap`＝还需投影的题数；`pending_node_ids`＝这些题的上游 node_id（第二枚端点的输入）。

    `book` 同样只许课程声明内的书（与写腿同岗），8902 不可达 503（不静默回零，宁可报出来）。
    """
    _require_book_in_course(request, course_id, book)
    return _exercise_sync_counts(request, course_id, book)


@router.post("/courses/{course_id}/exercises/sync/pending")
def sync_pending_course_exercises(
    request: Request,
    course_id: str,
    book: str = Query(min_length=1),
) -> dict[str, Any]:
    """**只补未同步成功的题**（第二枚腿）：把「已确认且有包、题库里还没有」的那些题投影一次。

    与整本同步腿的差别只有一处：处理集合由 `_exercise_sync_counts` 的 `gap` 决定，已入库的行
    连计数都不进（它们不是本轮工作对象）。已入库的行零触碰、重跑幂等；`gap=0` 时不发写、
    直接回零计数。8902 不可达 503、`book` 越界 404（与两枚同岗腿一致）。
    """
    _require_book_in_course(request, course_id, book)
    counts = _exercise_sync_counts(request, course_id, book)
    pending = set(counts["pending_node_ids"])
    if not pending:
        return {
            "course_id": course_id, "book_ref": book, "ok": True, "pending": 0,
            "exercise_rows": 0, "skipped_rejected": 0, "skipped_no_pack": 0,
            "skipped_unconfirmed": 0, SKIP_NO_PROBLEM: 0, SKIP_NO_SOLUTION: 0,
            "created": 0, "updated": 0, "unchanged": 0, "skipped_duplicates": 0,
        }
    status, body = _kp_workspace_body(request, book)
    if status != 200:
        raise HTTPException(status_code=503, detail=f"梳理侧不可达，同步未执行：{status}")
    nodes = [node for node in (body.get("nodes") or []) if isinstance(node, dict)]
    roles = _book_roles(_tracker_book_rows(request))
    result = _sync_book_exercises(
        request, _practice(request), course_id=course_id, book_ref=book,
        nodes=nodes, roles=list(roles.get(book) or []), only_node_ids=pending,
    )
    return {
        "course_id": course_id, "book_ref": book,
        "pending": len(pending), **result,
    }


@router.get("/questions")
def list_questions(
    request: Request,
    course: str | None = Query(default=None),
    kp: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    question_type: str | None = Query(default=None),
    source_kind: str | None = Query(default=None),
    book: str | None = Query(default=None),
    retired: str = Query(default="active"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """题库浏览：题面投影剔除判分依据三列（缝 2），`retired=all/only` 控制退役行可见性。"""
    _enum_or_422(kind, QUESTION_KINDS, "kind")
    _enum_or_422(question_type, QUESTION_TYPES, "question_type")
    _enum_or_422(source_kind, SOURCE_KINDS, "source_kind")
    _enum_or_422(retired, RETIRED_FILTERS, "retired")
    store = _practice(request)
    rows, total = store.list_questions(
        course_id=course,
        kp_id=kp,
        kind=kind,
        question_type=question_type,
        source_kind=source_kind,
        book_ref=book,
        retired=retired,
        limit=limit,
        offset=offset,
    )
    return {"questions": [public_question(row) for row in rows], "total": total}


def _practice_pool(
    request: Request, learn_store: Any, practice: Any, course: dict[str, Any]
) -> dict[str, Any]:
    """单课程选题池：课程级门（§B1）＋ 知识点序与标题（与学习面同源）＋ 该课在库题行。

    门与序都在读时算：`_course_tree` 给的投影序列就是课程学习面的序列（含学习者 `kp_path` 重排），
    「学到哪」与「练哪题」因此共用同一把尺；本函数只读不写（ADR 0028 习题不入 kp 序列）。
    知识点级三分支：point 行已勾即入池／outline（章）行需章内至少 1 个 point 已勾／`kp_id` 空的
    课程级题恒入池并垫尾。基础课两档全放行（`kp_gate=None`）；进度腿读失败时非基础课只出课程级题
    （`kp_gate=set()`），如实降级不静默。
    """
    course_id = str(course.get("course_id") or "")
    basic = str(course.get("stage") or "") == PRACTICE_BASIC_STAGE
    try:
        units, chapters, rows = _course_tree(
            request, learn_store, {"learn_course_id": course_id, "resources": [], "kp_path": []}
        )
        tree_failed = False
    except Exception as exc:  # noqa: BLE001 - 进度腿不可达：保守降级，只出课程级题
        logger.warning(
            "练习选题读进度腿失败，课程 %s 本轮只出课程级题：%s", course_id, type(exc).__name__
        )
        units, chapters, rows, tree_failed = [], [], {}, True
    done_ids = {
        str(unit["kp_id"])
        for unit in units
        if rows.get(str(unit["kp_id"]), {}).get("status") == "done"
    }
    rank: dict[str, int] = {
        str(unit["kp_id"]): int(unit.get("sort_order") or 0) for unit in units
    }
    titles: dict[str, str] = {
        str(unit["kp_id"]): str(unit.get("title") or "") for unit in units
    }
    first_child: dict[str, int] = {}
    for unit in units:
        chapter_id = str(unit.get("chapter_kp_id") or "")
        if chapter_id:
            first_child[chapter_id] = min(
                first_child.get(chapter_id, 10**9), int(unit.get("sort_order") or 0)
            )
    for index, chapter in enumerate(chapters):
        kp_id = str(chapter["kp_id"])
        titles.setdefault(kp_id, str(chapter.get("title") or chapter.get("name") or ""))
        rank.setdefault(kp_id, first_child.get(kp_id, len(units) + index))
    questions, _total = practice.list_questions(
        course_id=course_id, retired="active", limit=PLAN_FETCH_LIMIT
    )
    chapter_gate = {
        str(unit.get("chapter_kp_id") or "")
        for unit in units
        if str(unit["kp_id"]) in done_ids
    }
    catalog_order = course.get("sort_order")
    return {
        "course_id": course_id,
        "course_label": str(course.get("name") or course_id),
        "domain_id": str(course.get("domain_id") or ""),
        "course_order": catalog_order if isinstance(catalog_order, int) else 9_999,
        "unlocked": True if (basic or tree_failed) else len(done_ids) >= 1,
        "kp_gate": (
            None if basic else (set() if tree_failed else done_ids | chapter_gate)
        ),
        "kp_rank": rank,
        "kp_titles": titles,
        "questions": questions,
    }


@router.get("/practice/plan")
def practice_plan(
    request: Request,
    domain: str = Query(min_length=1),
    max_items: int = Query(default=PLAN_MAX_ITEMS, ge=1, le=500),
) -> dict[str, Any]:
    """领域选题计划（§B1 两档门 ＋ §B2 简单可用序）：一次请求算出一条有序可练题列。

    选题语义与 `GET /questions` 的题库浏览语义分家：入参只有领域，出参是排好序的题列加门计数，
    前端只做本地位次推进（随停随进、位次不进契约、不写任何表）。`total` 回全池长度、`items` 按
    `max_items` 截。**筛选全在本端点内完成**（2026-11-22 用户令）：进度门与显示门在此合取，
    被挡的题与缺解的题根本不出列；`gate` 仅作服务端自证与排障读数，消费侧不据此渲染业务空态
    （口径见 `learning-practice-ui.md` §6／§10）。目录不可达 503、领域不存在 404。
    投影逐字段显式构造，不含判分依据三列（缝 2／§B4）。
    """
    domains = [row for row in _catalog(request) if str(row.get("domain_id") or "") == domain]
    if not domains:
        raise HTTPException(status_code=404, detail=f"领域不存在：{domain}")
    learn_store = _store(request)
    practice = _practice(request)
    pools = [
        _practice_pool(request, learn_store, practice, course)
        for course in _course_index(domains).values()
    ]
    return {"domain_id": domain, **build_practice_plan(pools, max_items=max_items)}


@router.get("/questions/{question_id}/solution")
def question_solution(request: Request, question_id: str) -> dict[str, Any]:
    """单题按需解答（§B4 唯一白名单式放行点）：学习者显式点开才下发判分依据。

    无题解正文可给＝404「该题暂无解答」，与计划投影的 `has_solution=false` 同判据（§A4 禁用态）。
    不留痕、不进判分事务：不写 `qe_attempt`，也不改 `resolved`/`bookmarked` 纯人工位。
    """
    store = _practice(request)
    row = _guard(store.get_question, question_id)
    if not has_solution(row):
        raise HTTPException(status_code=404, detail=f"该题暂无解答：{question_id}")
    return solution_view(row)


@router.patch("/questions/{question_id}")
def patch_question(request: Request, question_id: str, body: QuestionPatchBody) -> dict[str, Any]:
    """题行改列：白名单外的产出事实 422；合并后的题行必须重新通过入库不变量。"""
    store = _practice(request)
    row = _guard(store.get_question, question_id)
    fields = {key: getattr(body, key) for key in body.model_fields_set}
    merged = {**row, **{key: value for key, value in fields.items() if value is not None}}
    error = _question_invariant_error(merged)
    if error:
        raise HTTPException(status_code=422, detail=error)
    return public_question(_guard(store.patch_question, question_id, **fields))


@router.post("/attempts")
def add_attempt(request: Request, body: AttemptBody) -> dict[str, Any]:
    """提交作答：判分 + 作答行同事务（缝 6）；`review` 段与 `score_trend` 都由流水读时重放派生。

    判分依据只在作答响应里回传（缝 2）；flashcard 走自评、不进判分路径（裁决 ⑨）。
    机器不写 `resolved`/`bookmarked`（R6 纯人工位，D9 C2）。
    """
    store = _practice(request)
    question = _guard(store.get_question, body.question_id)
    if question["kind"] == "flashcard":
        if body.self_result is None:
            raise HTTPException(status_code=422, detail="flashcard 自评必须提交 self_result")
    elif body.self_result is not None:
        raise HTTPException(status_code=409, detail="self_result 只用于 flashcard 自评")
    result = _guard(
        store.add_attempt,
        question_id=body.question_id,
        user_answer=body.user_answer,
        origin=body.origin,
        review_date=body.review_date,
        self_result=body.self_result,
    )
    attempt = result["attempt"]
    return {
        "attempt_id": attempt["attempt_id"],
        "question_id": attempt["question_id"],
        "is_correct": attempt["is_correct"],
        "method": attempt["method"],
        "judge_note": attempt["judge_note"],
        "score_trend": attempt["score_trend"],
        "resolved": attempt["resolved"],
        "answered_at": attempt["answered_at"],
        "expected_answer": result["expected_answer"],
        "explanation": result["explanation"],
        "review": result["review"],
    }


@router.get("/review/due")
def review_due(
    request: Request,
    course: str | None = Query(default=None),
    max_tasks: int = Query(default=DEFAULT_MAX_TASKS, ge=1, le=100),
) -> dict[str, Any]:
    """到期队列（D3）：由 `qe_attempt` 流水重放派生，不落调度列；优先级即时派生
    （错题 1 先于类型档 2~5），`total_due` 为截断前的全量到期数。"""
    store = _practice(request)
    tasks = store.review_due(course, max_tasks=max_tasks)
    return {
        "course_id": course,
        "tasks": [
            {**task, "question": public_question(task["question"]) if task.get("question") else None}
            for task in tasks
        ],
        "total_due": store.count_review_due(course),
    }


@router.get("/mistakes")
def list_mistakes(
    request: Request,
    course: str | None = Query(default=None),
    kp: str | None = Query(default=None),
    book: str | None = Query(default=None),
    resolved: str = Query(default="false"),
    bookmarked: str | None = Query(default=None),
    trend: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """错题本（派生查询，不建表）：一题一行取最近作答，题面同样剔除判分依据（缝 2）。"""
    _enum_or_422(resolved, TRI_STATE_FILTERS, "resolved")
    _enum_or_422(bookmarked, TRI_STATE_FILTERS, "bookmarked")
    _enum_or_422(trend, SCORE_TRENDS, "trend")
    store = _practice(request)
    items, total = store.list_mistakes(
        course_id=course,
        kp_id=kp,
        book_ref=book,
        resolved=resolved,
        bookmarked=bookmarked,
        trend=trend,
        limit=limit,
        offset=offset,
    )
    return {
        "items": [{**item, "question": public_question(item["question"])} for item in items],
        "total": total,
        "stats": store.mistake_stats(course_id=course, kp_id=kp, book_ref=book),
    }


@router.patch("/attempts/{attempt_id}")
def patch_attempt(request: Request, attempt_id: int, body: AttemptPatchBody) -> dict[str, Any]:
    """错题本人工位（收藏/已解决）；判分结果列不在白名单（extra=forbid 直接 422）。"""
    store = _practice(request)
    fields = {key: getattr(body, key) for key in body.model_fields_set}
    if not fields:
        raise HTTPException(status_code=422, detail="没有可更新的字段")
    return _guard(store.patch_attempt, attempt_id, **fields)
