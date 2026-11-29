"""知识点主表的内存实现（M5 语义 + M6 层级）：契约测试注入 + 数据库未接入期降级。

模块职责：InMemoryKnowledgeStore——主表层级（outline 目录节点 / point 知识点）、
point 行直登记（`add_point`）、多角度索引追加（`append_angle`）与目录整树幂等替换
（同名复用 kp_id、失父 point 归未归档池）的进程内实现，接口与 MySQLKnowledgeStore 同形。
候选池 `qe_kp_detail` 及其六枚方法已随 ADR 0026 D1/D10 退出。
隔离铁律：默认测试走本类，不写运行数据库。
设计关联（DesignRef）：docs/architecture/database-design.md
实现状态：Current
关联测试：tests/test_learn_knowledge.py
"""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime
from typing import Any

from qed_engine.services.learn.base import LearnConflict, LearnNotFound
from qed_engine.services.learn.knowledge import (
    ANGLE_KINDS,
    CONFIRM_CONFIRMED,
    CONFIRM_REJECTED,
    CONFIRM_STATES,
    CONFIRM_UNCONFIRMED,
    KP_TYPES,
    PLANE_BOOK,
    PLANE_COURSE,
    PLANES,
    WRITER,
    book_stats_from_rows,
    covered_books,
    flatten_outline,
    merge_anchors,
    merge_key,
    merge_sources,
    norm_key,
)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _plane(row: dict[str, Any]) -> str:
    return str(row.get("plane") or PLANE_COURSE)


class InMemoryKnowledgeStore:
    """知识点主表（outline + point 两层，含别名 / 长文指针 / 角度索引）的进程内存储。"""

    def __init__(self) -> None:
        self.points: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    # ---------- 知识点主数据（point 行） ----------

    def add_point(
        self,
        *,
        course_id: str,
        name: str,
        domain_id: str = "",
        domain_label: str = "",
        course_label: str = "",
        parent_kp_id: str | None = None,
        type: str | None = None,
        summary: str = "",
        aliases: list[str] | None = None,
        narrative_ref: str = "",
        anchors: Any = None,
        order_hint: int | None = None,
        from_detail_id: str = "",
        source_ref: dict[str, Any] | None = None,
        meta: dict[str, Any] | None = None,
        confirm_state: str = CONFIRM_CONFIRMED,
        plane: str = PLANE_COURSE,
        book_ref: str | None = None,
    ) -> dict[str, Any]:
        """直登记一条 point 行＝候选池退役后主表的唯一产面（与 MySQL 实现同校验口径）。

        `source_ref`＝机器腿专用页窗（提升同步腿写；请求侧 `PointCreateBody` 未声明该键）；
        `confirm_state` 同为机器腿可显式传入的键，缺省＝人工直登记落 `confirmed`。
        `plane`／`book_ref`＝承载面（ADR 0030）：书目层带 `book_ref`，课程层恒 NULL。
        """
        if not str(course_id or "").strip():
            raise LearnConflict("course_id 不可为空")
        if not str(name or "").strip():
            raise LearnConflict("name 不可为空")
        if type is not None and type not in KP_TYPES:
            raise LearnConflict(f"type 必须是 {KP_TYPES} 之一")
        if confirm_state not in CONFIRM_STATES:
            raise LearnConflict(f"confirm_state 必须是 {CONFIRM_STATES} 之一")
        if plane not in PLANES:
            raise LearnConflict(f"plane 必须是 {PLANES} 之一")
        if plane == PLANE_BOOK and not str(book_ref or "").strip():
            raise LearnConflict("书目层 point 行必须带 book_ref")
        if plane == PLANE_COURSE:
            book_ref = None
        key = norm_key(name)
        with self._lock:
            if parent_kp_id:
                parent = self.points.get(parent_kp_id)
                if parent is None:
                    raise LearnNotFound(f"父级知识点不存在：{parent_kp_id}")
                if parent["node_kind"] != "outline" or parent["course_id"] != course_id:
                    raise LearnConflict("point 行的父级必须是同课程下的 outline 行")
                if _plane(parent) != plane or (
                    plane == PLANE_BOOK and parent.get("book_ref") != book_ref
                ):
                    raise LearnConflict("point 行的父级必须与自身同平面、同书")
            if (plane == PLANE_COURSE or not from_detail_id) and any(
                point["course_id"] == course_id
                and point["norm_key"] == key
                and point["node_kind"] == "point"
                and _plane(point) == plane
                and point.get("book_ref") == book_ref
                for point in self.points.values()
            ):
                raise LearnConflict(f"该课程下同名知识点已存在（norm_key={key}），请走合并")
            kp_id = f"kp-{uuid.uuid4().hex[:12]}"
            now = _now()
            point = {
                "kp_id": kp_id,
                "domain_id": domain_id,
                "domain_label": domain_label,
                "course_id": course_id,
                "course_label": course_label,
                "node_kind": "point",
                "parent_kp_id": parent_kp_id,
                "depth": None,
                "book_ref": book_ref,
                "name": name,
                "aliases": list(aliases or []),
                "norm_key": key,
                "type": type,
                "order_hint": order_hint,
                "summary": summary,
                "narrative_ref": narrative_ref or "",
                "angles": [],
                "source_ref": source_ref,
                "anchors": anchors or [],
                "from_detail_id": from_detail_id or None,
                "meta": dict(meta) if meta else None,
                "confirm_state": confirm_state,
                "hidden": 0,
                "plane": plane,
                "created_by": WRITER,
                "updated_by": WRITER,
                "created_at": now,
                "updated_at": now,
            }
            self.points[kp_id] = point
            return dict(point)

    def append_angle(self, kp_id: str, angle: str, *, note: str = "") -> dict[str, Any]:
        """`angles` 追加一元素＝按需生成注解条级腿的新落点（同角不堆叠、只更新 note）。"""
        if angle not in ANGLE_KINDS:
            raise LearnConflict(f"angle 必须是 {ANGLE_KINDS} 之一")
        with self._lock:
            row = self.get_point(kp_id)
            angles = [dict(item) for item in (row["angles"] or []) if isinstance(item, dict)]
            entry = next((item for item in angles if item.get("angle") == angle), None)
            if entry is None:
                entry = {"angle": angle}
                angles.append(entry)
            if note:
                entry["note"] = note
            row["angles"] = angles
            row["updated_by"] = WRITER
            row["updated_at"] = _now()
            self.points[kp_id] = row
            return dict(row)

    def get_point(self, kp_id: str) -> dict[str, Any]:
        with self._lock:
            row = self.points.get(kp_id)
        if row is None:
            raise LearnNotFound(f"知识点不存在：{kp_id}")
        return dict(row)

    def list_points(
        self,
        *,
        domain_id: str | None = None,
        course_id: str | None = None,
        type: str | None = None,
        q: str | None = None,
        kind: str | None = "point",
        limit: int = 50,
        offset: int = 0,
        exclude_rejected: bool = False,
        plane: str | None = None,
        book: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        needle = (q or "").lower()
        with self._lock:
            rows = [
                dict(row)
                for row in self.points.values()
                if (not exclude_rejected or row.get("confirm_state") != CONFIRM_REJECTED)
                and not row.get("hidden")
                and (not plane or _plane(row) == plane)
                and (not book or row.get("book_ref") == book)
                and (not kind or row["node_kind"] == kind)
                and (not domain_id or row["domain_id"] == domain_id)
                and (not course_id or row["course_id"] == course_id)
                and (not type or row["type"] == type)
                and (
                    not needle
                    or needle in row["name"].lower()
                    or needle in (row["summary"] or "").lower()
                )
            ]
        rows.sort(key=lambda r: (r["course_id"], r["name"], r["kp_id"]))
        return rows[offset : offset + limit], len(rows)

    def counts_by_course(self) -> dict[str, dict[str, int]]:
        """星图两键分桶（与 MySQL 同形）：`total`＝整理出来的点数、`confirmed`＝人已背书的点数。"""
        counts: dict[str, dict[str, int]] = {}
        with self._lock:
            for point in self.points.values():
                if point["node_kind"] != "point" or _plane(point) != PLANE_COURSE:
                    continue
                if point.get("hidden") or str(point.get("confirm_state") or "") == CONFIRM_REJECTED:
                    continue
                entry = counts.setdefault(point["course_id"], {"total": 0, "confirmed": 0})
                state = str(point.get("confirm_state") or CONFIRM_UNCONFIRMED)
                if state != CONFIRM_REJECTED:
                    entry["total"] += 1
                if state == CONFIRM_CONFIRMED:
                    entry["confirmed"] += 1
        return counts

    def patch_point(self, kp_id: str, **fields: Any) -> dict[str, Any]:
        """白名单改列；三枚机器腿键（`from_detail_id`／`source_ref`／`anchors`）与 MySQL 同形。

        请求侧 `PointPatchBody` 是 `extra=forbid` 且未声明这三键，故只有进程内同步腿能传到。
        """
        with self._lock:
            row = self.get_point(kp_id)
            if "name" in fields:
                row["name"] = fields["name"]
                row["norm_key"] = norm_key(fields["name"])
            if "order_hint" in fields:
                row["order_hint"] = fields["order_hint"]
            if "parent_kp_id" in fields:
                row["parent_kp_id"] = fields["parent_kp_id"]
            if "summary" in fields:
                row["summary"] = fields["summary"]
            if "type" in fields:
                if fields["type"] is not None and fields["type"] not in KP_TYPES:
                    raise LearnConflict(f"type 必须是 {KP_TYPES} 之一")
                row["type"] = fields["type"]
            if "aliases" in fields:
                row["aliases"] = list(fields["aliases"] or [])
            if fields.get("confirm_state") is not None:
                state = str(fields["confirm_state"])
                if state not in CONFIRM_STATES:
                    raise LearnConflict(f"confirm_state 必须是 {CONFIRM_STATES} 之一")
                row["confirm_state"] = state
                # 人工翻案/背书即恢复可见（REQ-200）；hidden 只由机器删除腿置 1。
                row["hidden"] = 0
            if "hidden" in fields:
                row["hidden"] = 1 if fields["hidden"] else 0
            if "from_detail_id" in fields:
                row["from_detail_id"] = fields["from_detail_id"] or None
            if "source_ref" in fields:
                row["source_ref"] = fields["source_ref"]
            if "anchors" in fields:
                row["anchors"] = fields["anchors"] or []
            if "meta" in fields:
                merged = dict(row.get("meta") or {})
                merged.update(fields["meta"] or {})
                row["meta"] = merged
            row["updated_by"] = WRITER
            row["updated_at"] = _now()
            self.points[kp_id] = row
            return dict(row)

    # ---------- 章节目录树（outline 行） ----------

    def list_outline(
        self, course_id: str, book_ref: str | None = None, *,
        exclude_rejected: bool = False, plane: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                dict(row)
                for row in self.points.values()
                if row["node_kind"] == "outline"
                and row["course_id"] == course_id
                and (not exclude_rejected or row.get("confirm_state") != CONFIRM_REJECTED)
                and not row.get("hidden")
                and (not plane or _plane(row) == plane)
                and (
                    not book_ref
                    or (
                        row.get("book_ref") == book_ref
                        if plane == PLANE_BOOK
                        else book_ref in covered_books(row)
                    )
                )
            ]
            rows.sort(key=lambda r: (r["order_hint"] if r["order_hint"] is not None else 9999, r["kp_id"]))
            for row in rows:
                row["point_count"] = sum(
                    1
                    for point in self.points.values()
                    if point["node_kind"] == "point"
                    and point["parent_kp_id"] == row["kp_id"]
                    and point.get("confirm_state") != CONFIRM_REJECTED
                    and not point.get("hidden")
                )
        return rows

    def replace_outline(
        self,
        course_id: str,
        book_ref: str,
        tree: list[dict[str, Any]],
        *,
        domain_id: str = "",
        domain_label: str = "",
        course_label: str = "",
    ) -> dict[str, Any]:
        """整树幂等替换同 book_ref 的 outline 子树；point 行不删，失父者归未归档池。

        坐标由调用方传入，与 MySQLKnowledgeStore 同形（REQ-118 D1）。"""
        flat = flatten_outline(tree, book_ref)
        with self._lock:
            existing = {
                (row["parent_kp_id"], row["norm_key"]): row["kp_id"]
                for row in self.points.values()
                if row["node_kind"] == "outline"
                and row["course_id"] == course_id
                and row["book_ref"] == book_ref
                and _plane(row) == PLANE_BOOK
            }
            reused: set[str] = set()
            now = _now()
            for index, node in enumerate(flat):
                node["parent_kp_id"] = (
                    None if node["parent_idx"] is None else flat[node["parent_idx"]]["kp_id"]
                )
                key = norm_key(node["name"])
                kp_id = existing.get((node["parent_kp_id"], key))
                if kp_id is None:
                    kp_id = f"kp-{uuid.uuid4().hex[:12]}"
                    self.points[kp_id] = {
                        "kp_id": kp_id,
                        "domain_id": domain_id,
                        "domain_label": domain_label,
                        "course_id": course_id,
                        "course_label": course_label,
                        "node_kind": "outline",
                        "parent_kp_id": node["parent_kp_id"],
                        "depth": node["depth"],
                        "book_ref": book_ref,
                        "name": node["name"],
                        "aliases": [],
                        "norm_key": key,
                        "type": None,
                        "order_hint": index + 1,
                        "summary": node.get("summary", ""),
                        "narrative_ref": "",
                        "angles": [],
                        "source_ref": node["source_ref"],
                        "anchors": [],
                        "from_detail_id": None,
                        "meta": None,
                        "confirm_state": CONFIRM_UNCONFIRMED,
                        "hidden": 0,
                        "plane": PLANE_BOOK,
                        "created_by": WRITER,
                        "updated_by": WRITER,
                        "created_at": now,
                        "updated_at": now,
                    }
                else:
                    reused.add(kp_id)
                    row = self.points[kp_id]
                    self.points[kp_id] = {
                        **row,
                        "parent_kp_id": node["parent_kp_id"],
                        "depth": node["depth"],
                        "name": node["name"],
                        "order_hint": index + 1,
                        "source_ref": node["source_ref"],
                        "domain_id": domain_id,
                        "domain_label": domain_label,
                        "course_label": course_label,
                        "updated_by": WRITER,
                        "updated_at": now,
                    }
                if "summary" in node:
                    # 未提交 summary 的节点保持原值（REQ-114 S2）
                    self.points[kp_id]["summary"] = node["summary"]
                node["kp_id"] = kp_id
            dropped = [kp for kp in existing.values() if kp not in reused]
            orphaned = 0
            for kp_id in dropped:
                del self.points[kp_id]
            for point in self.points.values():
                if point["node_kind"] == "point" and point["parent_kp_id"] in dropped:
                    point["parent_kp_id"] = None
                    point["updated_at"] = now
                    orphaned += 1
            return {
                "reused": len(reused),
                "created": len(flat) - len(reused),
                "dropped": len(dropped),
                "orphaned_points": orphaned,
            }

    def upsert_outline(
        self,
        course_id: str,
        book_ref: str,
        tree: list[dict[str, Any]],
        *,
        domain_id: str = "",
        domain_label: str = "",
        course_label: str = "",
        standard_book_id: str = "",
    ) -> dict[str, Any]:
        """课程级骨架 upsert（与 MySQL 同形）：merge_key 命中即合、未命中新建、不删行。"""
        flat = flatten_outline(tree, book_ref)
        stats = {"hit": 0, "aliased": 0, "anchored": 0, "created": 0, "dropped": 0,
                 "orphaned_points": 0}
        ids: list[str] = []
        now = _now()
        with self._lock:
            rows = [
                row for row in self.points.values()
                if row["node_kind"] == "outline"
                and row["course_id"] == course_id
                and _plane(row) == PLANE_COURSE
                and row.get("confirm_state") != CONFIRM_REJECTED
            ]
            buckets: dict[tuple[Any, str], dict[str, Any]] = {}
            max_hint = 0
            for row in rows:
                key = str(
                    ((row.get("meta") or {}).get("merge") or {}).get("key")
                    or merge_key(str(row.get("name") or ""))
                )
                buckets.setdefault((row.get("parent_kp_id"), key), row)
                hint = row.get("order_hint")
                if isinstance(hint, int) and hint > max_hint:
                    max_hint = hint
            for node in flat:
                node["parent_kp_id"] = (
                    None if node["parent_idx"] is None else flat[node["parent_idx"]]["kp_id"]
                )
                key = merge_key(node["name"])
                window = {"kind": "book", "ref_id": book_ref,
                          "page": node["source_ref"]["page_start"]}
                incoming = merge_anchors([window], node.get("anchors") or [])
                row = buckets.get((node["parent_kp_id"], key))
                node_id = str(node.get("node_id") or "")
                if row is None:
                    kp_id = f"kp-{uuid.uuid4().hex[:12]}"
                    max_hint += 1
                    merge_meta: dict[str, Any] = {"key": key, "sources": []}
                    if node_id:
                        merge_meta["sources"] = [{"book_id": book_ref, "node_id": node_id}]
                    if standard_book_id:
                        merge_meta["standard_book_id"] = standard_book_id
                    created_row = {
                        "kp_id": kp_id,
                        "domain_id": domain_id,
                        "domain_label": domain_label,
                        "course_id": course_id,
                        "course_label": course_label,
                        "node_kind": "outline",
                        "parent_kp_id": node["parent_kp_id"],
                        "depth": node["depth"],
                        "book_ref": None,
                        "name": node["name"],
                        "aliases": [],
                        "norm_key": norm_key(node["name"]),
                        "type": None,
                        "order_hint": max_hint,
                        "summary": node.get("summary", ""),
                        "narrative_ref": "",
                        "angles": [],
                        "source_ref": node["source_ref"],
                        "anchors": incoming,
                        "from_detail_id": node_id or None,
                        "meta": {"merge": merge_meta},
                        "confirm_state": CONFIRM_UNCONFIRMED,
                        "hidden": 0,
                        "plane": PLANE_COURSE,
                        "created_by": WRITER,
                        "updated_by": WRITER,
                        "created_at": now,
                        "updated_at": now,
                    }
                    self.points[kp_id] = created_row
                    buckets[(node["parent_kp_id"], key)] = created_row
                    node["kp_id"] = kp_id
                    stats["created"] += 1
                    ids.append(kp_id)
                    continue
                kp_id = str(row["kp_id"])
                stats["hit"] += 1
                aliases = list(row.get("aliases") or [])
                if (
                    norm_key(node["name"]) != str(row.get("norm_key") or "")
                    and node["name"] not in aliases
                ):
                    aliases.append(node["name"])
                    stats["aliased"] += 1
                merged = merge_anchors(row.get("anchors") or [], incoming)
                if len(merged) > len(row.get("anchors") or []):
                    stats["anchored"] += 1
                ref = dict(row.get("source_ref") or {})
                if not ref.get("ref_id") or str(ref.get("ref_id")) == book_ref:
                    ref = node["source_ref"]
                meta = dict(row.get("meta") or {})
                current = dict(meta.get("merge") or {})
                next_merge = dict(current)
                next_merge["key"] = current.get("key") or key
                next_merge["sources"] = merge_sources(current.get("sources"), book_ref, node_id)
                if standard_book_id and not next_merge.get("standard_book_id"):
                    next_merge["standard_book_id"] = standard_book_id
                meta["merge"] = next_merge
                summary = row.get("summary") or ""
                if str(node.get("summary") or "").strip() and (
                    not str(summary).strip() or str(ref.get("ref_id") or "") == book_ref
                ):
                    summary = str(node["summary"])
                row.update({
                    "aliases": aliases,
                    "anchors": merged,
                    "source_ref": ref,
                    "meta": meta,
                    "summary": summary,
                    "book_ref": None,
                    "updated_by": WRITER,
                    "updated_at": now,
                })
                node["kp_id"] = kp_id
                ids.append(kp_id)
        return {**stats, "ids": ids}

    def upsert_book_catalog(
        self,
        course_id: str,
        book_ref: str,
        tree: list[dict[str, Any]],
        *,
        domain_id: str = "",
        domain_label: str = "",
        course_label: str = "",
    ) -> dict[str, Any]:
        """书目层章骨架（与 MySQL 同形）：`(course_id, book_ref, from_detail_id)` 幂等 upsert。"""
        flat = flatten_outline(tree, book_ref)
        stats = {"hit": 0, "created": 0, "anchored": 0}
        ids: list[str] = []
        now = _now()
        with self._lock:
            rows = [
                row for row in self.points.values()
                if row["node_kind"] == "outline"
                and row["course_id"] == course_id
                and row.get("book_ref") == book_ref
                and _plane(row) == PLANE_BOOK
            ]
            by_anchor = {
                str(row["from_detail_id"]): row for row in rows if row.get("from_detail_id")
            }
            by_key = {(row.get("parent_kp_id"), row.get("norm_key")): row for row in rows}
            for index, node in enumerate(flat):
                node["parent_kp_id"] = (
                    None if node["parent_idx"] is None else flat[node["parent_idx"]]["kp_id"]
                )
                key = norm_key(node["name"])
                node_id = str(node.get("node_id") or "")
                row = by_anchor.get(node_id) if node_id else None
                if row is None:
                    row = by_key.get((node["parent_kp_id"], key))
                if row is None:
                    kp_id = f"kp-{uuid.uuid4().hex[:12]}"
                    created_row = {
                        "kp_id": kp_id,
                        "domain_id": domain_id,
                        "domain_label": domain_label,
                        "course_id": course_id,
                        "course_label": course_label,
                        "node_kind": "outline",
                        "parent_kp_id": node["parent_kp_id"],
                        "depth": node["depth"],
                        "book_ref": book_ref,
                        "name": node["name"],
                        "aliases": [],
                        "norm_key": key,
                        "type": None,
                        "order_hint": index + 1,
                        "summary": node.get("summary", ""),
                        "narrative_ref": str(node.get("narrative_ref") or ""),
                        "angles": [],
                        "source_ref": node["source_ref"],
                        "anchors": list(node.get("anchors") or []),
                        "from_detail_id": node_id or None,
                        "meta": dict(node["meta"]) if node.get("meta") else None,
                        "confirm_state": CONFIRM_UNCONFIRMED,
                        "hidden": 0,
                        "plane": PLANE_BOOK,
                        "created_by": WRITER,
                        "updated_by": WRITER,
                        "created_at": now,
                        "updated_at": now,
                    }
                    self.points[kp_id] = created_row
                    by_key[(node["parent_kp_id"], key)] = created_row
                    if node_id:
                        by_anchor[node_id] = created_row
                    stats["created"] += 1
                    ids.append(kp_id)
                    continue
                kp_id = str(row["kp_id"])
                stats["hit"] += 1
                merged = merge_anchors(row.get("anchors") or [], node.get("anchors") or [])
                row.update({
                    "parent_kp_id": node["parent_kp_id"],
                    "depth": node["depth"],
                    "name": node["name"],
                    "norm_key": key,
                    "order_hint": index + 1,
                    "source_ref": node["source_ref"],
                })
                if len(merged) > len(row.get("anchors") or []):
                    row["anchors"] = merged
                    stats["anchored"] += 1
                if str(node.get("summary") or "").strip():
                    row["summary"] = str(node["summary"])
                incoming_ref = str(node.get("narrative_ref") or "")
                if incoming_ref and incoming_ref != str(row.get("narrative_ref") or ""):
                    row["narrative_ref"] = incoming_ref
                if node.get("meta"):
                    row["meta"] = {**dict(row.get("meta") or {}), **dict(node["meta"])}
                if node_id and not row.get("from_detail_id"):
                    row["from_detail_id"] = node_id
                row["updated_by"] = WRITER
                row["updated_at"] = now
                ids.append(kp_id)
        return {**stats, "ids": ids}

    def book_knowledge_stats(self, course_id: str, book_ref: str) -> dict[str, Any]:
        """书目层统计（与 MySQL 同形）：书级四态在根侧派生，AF 停机也可读。"""
        with self._lock:
            rows = [
                dict(row) for row in self.points.values()
                if row["course_id"] == course_id
                and row.get("book_ref") == book_ref
                and _plane(row) == PLANE_BOOK
            ]
        return book_stats_from_rows(rows)
