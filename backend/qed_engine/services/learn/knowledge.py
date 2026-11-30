"""学习域·知识点主表存储（M5）：`qed_knowledge_point`（共享主数据，28 列）。

模块职责：第四张共享表的幂等建表与追加式补列、norm_key 规范化、point 行直登记与检索聚合、
outline 整树幂等替换与归属移动；事实源＝docs/architecture/database-design.md §五。
两段式口径：主表一行＝一条知识点或目录节点，「人已背书」由实列 `confirm_state` 承载
（三值闭集，默认 `unconfirmed`；直登记落 `confirmed`，提升腿按上游人工位镜像只升不降）。
候选池 `qe_kp_detail` 与其五枚端点已随 ADR 0026 D1/D10 退出，point 行的产面
平移为 `add_point()`（`POST /learn/knowledge-points` 直登记）；多版本叙述改由主表
`angles` 索引 + `narrative_ref` 指针承载，正文落在数据根 `parsed/**`，不落库。
设计关联（DesignRef）：docs/architecture/database-design.md
实现状态：Current
关联测试：tests/test_learn_knowledge.py
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Any

import pymysql

from qed_engine.config import Settings
from qed_engine.services.learn.base import LearnConflict, LearnNotFound
from qed_engine.services.llm.call_log import _connect

logger = logging.getLogger("qed_engine.learn")

KP_TYPES = ("memory", "procedure", "concept", "design")
# 多角度叙述闭集（主表 `angles` 列内元素；ADR 0026 D5，复用退役候选池的既有六词，不新造）
ANGLE_KINDS = ("summary", "explanation", "definition", "theorem", "proof", "example")
# M6：主表一行 Either 目录节点（章节）或知识点
NODE_KINDS = ("outline", "point")
# 人工确认位三值闭集：列名与取值沿用 Axiom-Flow `af_pages.confirm_state` 的族内判例，不造第二形
CONFIRM_UNCONFIRMED = "unconfirmed"
CONFIRM_CONFIRMED = "confirmed"
CONFIRM_REJECTED = "rejected"
CONFIRM_STATES = (CONFIRM_UNCONFIRMED, CONFIRM_CONFIRMED, CONFIRM_REJECTED)
# 审计列取值：写入方服务标识（与 qed_domain/qed_course 的 created_by/updated_by 同口径）
WRITER = "qed_engine"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS qed_knowledge_point (
  kp_id VARCHAR(64) PRIMARY KEY COMMENT '行 ID（服务端生成 kp-<hex12>，与梳理侧 af_kp.node_id 不同族）',
  domain_id VARCHAR(64) NOT NULL DEFAULT '' COMMENT '领域坐标（逻辑引用 qed_domain，标量列供检索与唯一键）',
  domain_label VARCHAR(255) DEFAULT '' COMMENT '领域名快照',
  course_id VARCHAR(64) NOT NULL COMMENT '课程坐标（逻辑引用 qed_course）',
  course_label VARCHAR(255) DEFAULT '' COMMENT '课程名快照',
  node_kind VARCHAR(16) NOT NULL DEFAULT 'point' COMMENT '闭集 outline=目录节点(章节) / point=知识点（两型都可进知识点序列；序列永不含习题行）',
  parent_kp_id VARCHAR(64) COMMENT 'outline：父 outline（章=NULL，节=章）；point：所属 outline（NULL=未归档池）',
  depth TINYINT COMMENT 'outline 层级：1=章 2=节；point 行 NULL',
  book_ref VARCHAR(64) COMMENT 'outline：来源书（qt_books.book_id，版本换代不碎树）；point 行 NULL（不用空串哨兵表意）',
  name VARCHAR(500) NOT NULL COMMENT '展示名（章名 / 知识点权威名，别名进 aliases）',
  aliases JSON COMMENT '同物异名列表 ["…"]（多教程对同一章节或知识点的不同称谓；name 恒为权威名，本列不表权威）',
  norm_key VARCHAR(200) NOT NULL COMMENT '去重键（全角转半角+空白折叠+小写）',
  type VARCHAR(16) COMMENT 'point 行四分类 memory/procedure/concept/design；outline 行必须 NULL',
  order_hint INT COMMENT '书内/课程内顺序（outline 行=目录前序序号，point 行=学习顺序提示，均可空）',
  summary VARCHAR(1000) DEFAULT '' COMMENT '一句话摘要（限长 1000）',
  narrative_ref VARCHAR(500) NOT NULL DEFAULT '' COMMENT '已确认长文正文的数据根相对路径（空串=无正文；正文不落库，读端点按本列取文件）',
  angles JSON COMMENT '多角度叙述索引 [{angle,note?}]（angle 闭集 summary/explanation/definition/theorem/proof/example；数组序=权威排序）',
  source_ref JSON COMMENT 'outline 正文位置 {kind,ref_id,page_start,page_end}（页序=PDF 页序）；point 行可空',
  anchors JSON COMMENT '来源锚点 [{kind,ref_id,page?,snippet?}]（DeepTutor K1 形状，降级不删）',
  from_detail_id VARCHAR(64) COMMENT '提升幂等锚=Axiom-Flow af_kp.node_id（梳理侧节点稳定身份，一经发放不可变）',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升为实体列并清空对应键',
  confirm_state VARCHAR(16) NOT NULL DEFAULT 'unconfirmed' COMMENT '人工确认位 闭集 unconfirmed/confirmed/rejected（人背书位；提升腿按上游 af_kp.confirmed 镜像只升不降，机器路径不写 rejected）',
  hidden TINYINT NOT NULL DEFAULT 0 COMMENT '机器隐藏位（0=可见；1=合并梳理机器 delete 隐藏源行，不改 confirm_state；人工 PATCH confirm_state 自动清位）',
  plane VARCHAR(16) NOT NULL DEFAULT 'course' COMMENT '承载面 闭集 book=每本教材自己唯一一份目录（学习面读，book_ref 为身份键） / course=课程级梳理脉络（知识探索读，book_ref 恒 NULL）；与 type 正交',
  created_by VARCHAR(16) NOT NULL DEFAULT '' COMMENT '创建写入方标识（qed_engine）',
  updated_by VARCHAR(16) NOT NULL DEFAULT '' COMMENT '最近写入方标识（qed_engine）',
  created_at DATETIME NOT NULL COMMENT 'UTC 创建时间',
  updated_at DATETIME NOT NULL COMMENT 'UTC 更新时间',
  KEY idx_kp_course_kind_norm (course_id, node_kind, norm_key),
  KEY idx_kp_parent (parent_kp_id),
  KEY idx_kp_course_kind (course_id, node_kind),
  KEY idx_kp_domain (domain_id),
  KEY idx_kp_plane (course_id, plane, book_ref, node_kind)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
COMMENT='知识点主数据（领域→课程→章节(outline)→知识点(point) 层级；人工确认态由 confirm_state 列承载，别名/长文指针/角度索引同表承载；结构由 QED-Engine 根定义）';
"""

_POINT_COLUMNS = (
    "kp_id, domain_id, domain_label, course_id, course_label, node_kind, parent_kp_id, depth, "
    "book_ref, name, aliases, norm_key, type, order_hint, summary, narrative_ref, angles, "
    "source_ref, anchors, from_detail_id, meta, confirm_state, hidden, plane, created_by, updated_by, "
    "created_at, updated_at"
)
# 承载面闭集（ADR 0030 D1）：book＝每本教材自己唯一一份目录；course＝课程级梳理脉络
PLANE_BOOK = "book"
PLANE_COURSE = "course"
PLANES = (PLANE_BOOK, PLANE_COURSE)
_JSON_COLUMNS = ("anchors", "aliases", "angles")


def _create_column_ddl(name: str) -> str:
    """取建表语句里该列的原文行（去尾逗号）＝补列 ALTER 的唯一片段来源，两侧不各写一份。"""
    return next(
        line.strip().rstrip(",")
        for line in CREATE_TABLE_SQL.splitlines()
        if line.strip().startswith(f"{name} ")
    )


# 追加式补列清单：库内缺哪列就 ALTER 哪列（绝不隐式 DROP）；新列定档即在此登记
_ADDABLE_COLUMNS = {
    "confirm_state": _create_column_ddl("confirm_state"),
    "hidden": _create_column_ddl("hidden"),
    "plane": _create_column_ddl("plane"),
}
# 追加式补索引清单：旧库补列后一并收敛到同一形状（普通索引，非唯一）
_ADDABLE_INDEXES = {
    "idx_kp_plane": "ADD INDEX idx_kp_plane (course_id, plane, book_ref, node_kind)",
}


def norm_key(name: str) -> str:
    """去重键规范化：全角转半角 → 空白折叠 → 小写；超长退化为 前缀+摘要 保唯一容量。"""
    chars = []
    for ch in (name or "").strip():
        code = ord(ch)
        if code == 0x3000:
            code = 0x20
        elif 0xFF01 <= code <= 0xFF5E:
            code -= 0xFEE0
        chars.append(chr(code))
    key = re.sub(r"\s+", " ", "".join(chars)).lower()
    if len(key) <= 200:
        return key
    return f"{key[:180]}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:12]}"


_NUMBERING_PREFIXES = (
    re.compile(r"^第[0-9一二三四五六七八九十百千零〇两]+[章节篇部卷讲课]"),
    re.compile(r"^§+\s*[0-9]+(?:\.[0-9]+)*\.?"),
    re.compile(r"^[0-9]+(?:\.[0-9]+)*(?=[.、)）\s])"),
    re.compile(r"^[（(][0-9一二三四五六七八九十百]+[)）]"),
    re.compile(r"^[一二三四五六七八九十百]+[、.．]"),
    re.compile(r"^(?:chapter|part|section)\s+[0-9ivxlcdm]+\.?"),
)


def merge_key(name: str) -> str:
    """归并键＝norm_key 之上再剥章节编号与非字母数字字符（课程级归并的命中判据）。

    只吃**写法差**（`§ 5. 函数的极限` 与 `函数的极限` 同键），不吃**称谓差**
    （`第9章 多元函数` 与 `第六章 多元函数微分学` 不同键）——后者留给合并梳理功能的
    LLM 判定，字面键不得假装已解决。
    """
    key = norm_key(name)
    changed = True
    while changed:
        changed = False
        for pattern in _NUMBERING_PREFIXES:
            stripped = pattern.sub("", key, count=1).strip()
            if stripped != key:
                key, changed = stripped, True
    squashed = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", key)
    return squashed or key


def _anchor_marker(anchor: dict[str, Any]) -> tuple[str, str]:
    page = anchor.get("page")
    return (str(anchor.get("ref_id") or ""), "" if page is None else str(page))


def merge_anchors(*groups: Any) -> list[dict[str, Any]]:
    """多来源锚合并：按 `(ref_id,page)` 去重、先到先留（顺序＝首来源在前的稳定序）。"""
    merged: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for group in groups:
        for anchor in group or []:
            if not isinstance(anchor, dict):
                continue
            marker = _anchor_marker(anchor)
            if marker in seen:
                continue
            seen.add(marker)
            merged.append(dict(anchor))
    return merged


def merge_sources(
    existing: Any, book_id: str, node_id: str
) -> list[dict[str, str]]:
    """`meta.merge.sources` 幂等追加：按 `(book_id,node_id)` 去重。"""
    sources = [dict(item) for item in (existing or []) if isinstance(item, dict)]
    if book_id and node_id and not any(
        str(item.get("book_id") or "") == book_id and str(item.get("node_id") or "") == node_id
        for item in sources
    ):
        sources.append({"book_id": book_id, "node_id": node_id})
    return sources


def covered_books(row: dict[str, Any]) -> set[str]:
    """归本位派生：`anchors[].ref_id` ∪ `source_ref.ref_id`（`book_ref` 只作未迁移行回落）。"""
    books = {
        str(anchor.get("ref_id") or "")
        for anchor in (row.get("anchors") or [])
        if isinstance(anchor, dict)
    }
    ref_id = (row.get("source_ref") or {}).get("ref_id")
    if ref_id:
        books.add(str(ref_id))
    if row.get("book_ref"):
        books.add(str(row["book_ref"]))
    books.discard("")
    return books


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _to_json(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False)


def _from_json(value: Any) -> Any:
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None
    return value


def flatten_outline(tree: list[dict[str, Any]], book_ref: str) -> list[dict[str, Any]]:
    """目录树前序展开为写库行（父指针按索引回指，两表存储与端点校验共用同一展开口径）。

    `source_ref` 除页窗外还承接块级区间与批次号（REQ-167：学习面按块切段、按批次读数据根）；
    章导读指针（`narrative_ref`）与章行 `meta`（如 `toc_pages`）按显式提交直落。
    """
    flat: list[dict[str, Any]] = []

    def _walk(nodes: list[Any], parent_idx: int | None, depth: int) -> None:
        for node in nodes:
            idx = len(flat)
            ref: dict[str, Any] = {
                "kind": "book",
                "ref_id": book_ref,
                "page_start": int(node["page_start"]),
                "page_end": int(node["page_end"]),
            }
            for key in ("start_block", "end_block"):
                if isinstance(node.get(key), int):
                    ref[key] = node[key]
            if str(node.get("job_id") or ""):
                ref["job_id"] = str(node["job_id"])
            flat.append(
                {
                    "name": str(node["name"]),
                    "depth": depth,
                    "parent_idx": parent_idx,
                    "parent_kp_id": None,
                    "source_ref": ref,
                }
            )
            if node.get("summary") is not None:
                # 只有显式提交 summary 的节点才带该键：整树重写据此保持未提交节点原值
                flat[idx]["summary"] = str(node["summary"])
            if node.get("node_id"):
                # 梳理侧节点身份：课程级 upsert 据此写 meta.merge.sources 与首建提升锚
                flat[idx]["node_id"] = str(node["node_id"])
            if node.get("anchors"):
                flat[idx]["anchors"] = [
                    dict(anchor) for anchor in node["anchors"] if isinstance(anchor, dict)
                ]
            if str(node.get("narrative_ref") or ""):
                flat[idx]["narrative_ref"] = str(node["narrative_ref"])
            if isinstance(node.get("meta"), dict) and node["meta"]:
                flat[idx]["meta"] = dict(node["meta"])
            _walk(node.get("children") or [], idx, depth + 1)

    _walk(tree, None, 1)
    return flat


def book_stats_from_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """书级统计（REQ-167 W3）：书目层活行的行数·确认数·空总结数·未定位数＋目录页集合。

    统计域＝未驳回的 outline／point 行（与 AF `_kp_stage` 同口径）；未定位＝锚非空且全停
    目录页（目录页集合取章行 `meta.toc_pages`，缺席时不判未定位）。
    """
    live = [
        row for row in rows
        if str(row.get("confirm_state") or "") != CONFIRM_REJECTED and not row.get("hidden")
    ]
    toc_pages: set[int] = set()
    for row in live:
        if str(row.get("node_kind") or "") != "outline":
            continue
        pages = (row.get("meta") or {}).get("toc_pages")
        if isinstance(pages, list):
            toc_pages.update(page for page in pages if isinstance(page, int))

    def _on_toc(row: dict[str, Any]) -> bool:
        pages = [
            anchor.get("page")
            for anchor in (row.get("anchors") or [])
            if isinstance(anchor, dict) and isinstance(anchor.get("page"), int)
        ]
        return bool(pages) and all(page in toc_pages for page in pages)

    return {
        "rows": len(live),
        "endorsed_rows": sum(
            1 for row in live if str(row.get("confirm_state") or "") == CONFIRM_CONFIRMED
        ),
        "blank_summaries": sum(1 for row in live if not str(row.get("summary") or "").strip()),
        "unlocated_rows": sum(1 for row in live if toc_pages and _on_toc(row)),
        "toc_pages": sorted(toc_pages),
    }


def _row_to_dict(row: dict[str, Any] | None) -> dict[str, Any]:
    if row is None:
        return {}
    out = dict(row)
    for column in _JSON_COLUMNS:
        if column in out:
            out[column] = _from_json(out[column]) or []
    if "source_ref" in out:
        out["source_ref"] = _from_json(out["source_ref"])
    if "meta" in out:
        out["meta"] = _from_json(out["meta"])
    for column in ("created_at", "updated_at"):
        if column in out and out[column] is not None:
            out[column] = out[column].isoformat()
    return out


class MySQLKnowledgeStore:
    """知识点主表 MySQL 存储（qed 库共享表 `qed_knowledge_point`，结构正本在总纲 §五）。"""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _connect(self) -> pymysql.Connection:
        return _connect(self._settings)

    # ---------- 知识点主数据 ----------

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
        """直登记一条 point 行＝候选池退役后主表的唯一产面（ADR 0026 D10）。

        父级只允许同课程的 outline 行或 NULL（未归档池）；同课程重复 `norm_key` 拒绝 409；
        默认落 `confirmed`＝「人坐在键盘前点这一枚登记」即人的背书（ADR 0027 D2①），
        请求侧 `PointCreateBody` 未声明本键，取值不由调用方指定。

        `source_ref`＝机器腿专用页窗（提升同步腿写，`PointCreateBody` 未声明 ⇒ 请求侧不可达）：
        梳理侧的 `page_start`／`page_end` 两键在此落地，读侧三级回落的第一级即命中。
        `confirm_state` 同属机器腿可显式传入的键＝提升腿按上游 `af_kp.confirmed` 镜像的结果。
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
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                if parent_kp_id:
                    cursor.execute(
                        "SELECT node_kind, course_id, plane, book_ref FROM qed_knowledge_point "
                        "WHERE kp_id=%s",
                        (parent_kp_id,),
                    )
                    parent = cursor.fetchone()
                    if parent is None:
                        raise LearnNotFound(f"父级知识点不存在：{parent_kp_id}")
                    if parent["node_kind"] != "outline" or parent["course_id"] != course_id:
                        raise LearnConflict("point 行的父级必须是同课程下的 outline 行")
                    if parent["plane"] != plane or (
                        plane == PLANE_BOOK and parent["book_ref"] != book_ref
                    ):
                        raise LearnConflict("point 行的父级必须与自身同平面、同书")
                # 书目层行身份＝from_detail_id（同书同目录内可有同名节点，各是各的行）；
                # 课程层身份＝课程内 norm_key＋层级，脏同形在此闸住（ADR 0030 D2/D3）
                if plane == PLANE_COURSE or not from_detail_id:
                    cursor.execute(
                        "SELECT kp_id FROM qed_knowledge_point "
                        "WHERE course_id=%s AND node_kind='point' AND plane=%s "
                        "AND norm_key=%s AND ((book_ref=%s) OR (book_ref IS NULL AND %s IS NULL))",
                        (course_id, plane, key, book_ref, book_ref),
                    )
                    if cursor.fetchone():
                        raise LearnConflict(f"该课程下同名知识点已存在（norm_key={key}），请走合并")
                kp_id = f"kp-{uuid.uuid4().hex[:12]}"
                now = _now()
                cursor.execute(
                    "INSERT INTO qed_knowledge_point "
                    "(kp_id, domain_id, domain_label, course_id, course_label, node_kind, "
                    " parent_kp_id, depth, book_ref, name, aliases, norm_key, type, order_hint, "
                    " summary, narrative_ref, angles, source_ref, anchors, from_detail_id, meta, "
                    " confirm_state, hidden, plane, created_by, updated_by, created_at, updated_at) "
                    "VALUES (%(kp_id)s, %(domain_id)s, %(domain_label)s, %(course_id)s, "
                    " %(course_label)s, 'point', %(parent_kp_id)s, NULL, %(book_ref)s, %(name)s, "
                    " %(aliases)s, %(norm_key)s, %(type)s, %(order_hint)s, %(summary)s, "
                    " %(narrative_ref)s, NULL, %(source_ref)s, %(anchors)s, %(from_detail_id)s, "
                    " %(meta)s, %(confirm_state)s, 0, %(plane)s, %(writer)s, %(writer)s, "
                    " %(now)s, %(now)s)",
                    {
                        "kp_id": kp_id,
                        "domain_id": domain_id,
                        "domain_label": domain_label,
                        "course_id": course_id,
                        "course_label": course_label,
                        "parent_kp_id": parent_kp_id,
                        "book_ref": book_ref,
                        "plane": plane,
                        "name": name,
                        "aliases": _to_json(list(aliases or [])),
                        "norm_key": key,
                        "type": type,
                        "order_hint": order_hint,
                        "summary": summary,
                        "narrative_ref": narrative_ref or "",
                        "source_ref": _to_json(source_ref),
                        "anchors": _to_json(anchors or []),
                        "from_detail_id": from_detail_id or None,
                        "meta": _to_json(meta),
                        "confirm_state": confirm_state,
                        "writer": WRITER,
                        "now": now,
                    },
                )
            conn.commit()
        finally:
            conn.close()
        return self.get_point(kp_id)

    def get_point(self, kp_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(f"SELECT {_POINT_COLUMNS} FROM qed_knowledge_point WHERE kp_id=%s", (kp_id,))
                row = cursor.fetchone()
        if row is None:
            raise LearnNotFound(f"知识点不存在：{kp_id}")
        return _row_to_dict(row)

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
        where: list[str] = ["hidden=0"]
        params: list[Any] = []
        if exclude_rejected:
            where.append("confirm_state<>%s")
            params.append(CONFIRM_REJECTED)
        if plane:
            where.append("plane=%s")
            params.append(plane)
        if book:
            where.append("book_ref=%s")
            params.append(book)
        if kind:
            where.append("node_kind=%s")
            params.append(kind)
        if domain_id:
            where.append("domain_id=%s")
            params.append(domain_id)
        if course_id:
            where.append("course_id=%s")
            params.append(course_id)
        if type:
            where.append("type=%s")
            params.append(type)
        if q:
            where.append("(name LIKE %s OR summary LIKE %s)")
            params += [f"%{q}%", f"%{q}%"]
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        with self._connect() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(f"SELECT COUNT(*) AS n FROM qed_knowledge_point {clause}", params)
                total = int(cursor.fetchone()["n"])
                cursor.execute(
                    f"SELECT {_POINT_COLUMNS} FROM qed_knowledge_point {clause} "
                    "ORDER BY course_id, name, kp_id LIMIT %s OFFSET %s",
                    [*params, limit, offset],
                )
                rows = cursor.fetchall()
        return [_row_to_dict(row) for row in rows], total

    def counts_by_course(self) -> dict[str, dict[str, int]]:
        """星图两键分桶（ADR 0027 D4）：`total`＝机器整理出来的点数（驳回行不数）、
        `confirmed`＝人真背过的点数；只数课程层 point 行（书目层是各书目录，不参与探索面计数）。"""
        counts: dict[str, dict[str, int]] = {}
        with self._connect() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT course_id, "
                    "SUM(confirm_state <> 'rejected') AS total, "
                    "SUM(confirm_state = 'confirmed') AS confirmed FROM qed_knowledge_point "
                    "WHERE node_kind='point' AND plane=%s AND hidden=0 GROUP BY course_id",
                    (PLANE_COURSE,),
                )
                for row in cursor.fetchall():
                    counts[row["course_id"]] = {
                        "total": int(row["total"] or 0),
                        "confirmed": int(row["confirmed"] or 0),
                    }
        return counts

    # ---------- 章节目录树（outline 行） ----------

    def list_outline(
        self, course_id: str, book_ref: str | None = None, *,
        exclude_rejected: bool = False, plane: str | None = None,
    ) -> list[dict[str, Any]]:
        where = ["node_kind='outline'", "course_id=%s", "hidden=0"]
        params: list[Any] = [course_id]
        if exclude_rejected:
            where.append("confirm_state<>%s")
            params.append(CONFIRM_REJECTED)
        if plane:
            where.append("plane=%s")
            params.append(plane)
        if book_ref and plane == PLANE_BOOK:
            where.append("book_ref=%s")
            params.append(book_ref)
        with self._connect() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    f"SELECT {_POINT_COLUMNS} FROM qed_knowledge_point "
                    f"WHERE {' AND '.join(where)} ORDER BY order_hint, kp_id",
                    params,
                )
                rows = [_row_to_dict(row) for row in cursor.fetchall()]
                if book_ref and plane != PLANE_BOOK:
                    # 课程层归本位筛选＝来源覆盖（anchors∪source_ref）；书目层直接按 book_ref 列筛
                    rows = [row for row in rows if book_ref in covered_books(row)]
                cursor.execute(
                    "SELECT parent_kp_id, COUNT(*) AS n FROM qed_knowledge_point "
                    "WHERE node_kind='point' AND course_id=%s AND confirm_state<>%s AND hidden=0 "
                    "GROUP BY parent_kp_id",
                    (course_id, CONFIRM_REJECTED),
                )
                points = {row["parent_kp_id"]: int(row["n"]) for row in cursor.fetchall() if row["parent_kp_id"]}
        for row in rows:
            row["point_count"] = points.get(row["kp_id"], 0)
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

        坐标由调用方按课程目录传入（REQ-118 D1：历史上本函数把三枚坐标列硬编码成空串，
        与候选提升写入的 point 行两套口径，导致跨领域检索与 idx_kp_domain 对 outline 失效）。"""
        flat = flatten_outline(tree, book_ref)
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT kp_id, parent_kp_id, norm_key FROM qed_knowledge_point "
                    "WHERE node_kind='outline' AND course_id=%s AND book_ref=%s "
                    "AND plane='book'",
                    (course_id, book_ref),
                )
                # 复用键含父级：跨章同名节各自成行（DEFECT-011 唯一键降级后由本映射承载口径）
                existing = {
                    (row["parent_kp_id"], row["norm_key"]): row["kp_id"] for row in cursor.fetchall()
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
                        cursor.execute(
                            "INSERT INTO qed_knowledge_point "
                            "(kp_id, domain_id, domain_label, course_id, course_label, node_kind, "
                            " parent_kp_id, depth, book_ref, name, norm_key, type, order_hint, summary, "
                            " source_ref, anchors, from_detail_id, meta, plane, "
                            " created_by, updated_by, created_at, updated_at) "
                            "VALUES (%(kp_id)s, %(domain_id)s, %(domain_label)s, %(course_id)s, "
                            " %(course_label)s, 'outline', %(parent)s, "
                            " %(depth)s, %(book_ref)s, %(name)s, %(norm_key)s, NULL, %(hint)s, %(summary)s, "
                            " %(source_ref)s, NULL, NULL, NULL, 'book', %(writer)s, %(writer)s, "
                            " %(now)s, %(now)s)",
                            {
                                "kp_id": kp_id, "course_id": course_id, "parent": node["parent_kp_id"],
                                "domain_id": domain_id, "domain_label": domain_label,
                                "course_label": course_label,
                                "depth": node["depth"], "book_ref": book_ref, "name": node["name"],
                                "norm_key": key,
                                "hint": index + 1,
                                "summary": node.get("summary", ""),
                                "source_ref": _to_json(node["source_ref"]), "now": now,
                                "writer": WRITER,
                            },
                        )
                    else:
                        reused.add(kp_id)
                        sets = [
                            "parent_kp_id=%(parent)s",
                            "depth=%(depth)s",
                            "name=%(name)s",
                            "order_hint=%(hint)s",
                            "source_ref=%(source_ref)s",
                            "domain_id=%(domain_id)s",
                            "domain_label=%(domain_label)s",
                            "course_label=%(course_label)s",
                            "updated_by=%(writer)s",
                            "updated_at=%(now)s",
                        ]
                        params = {
                            "kp_id": kp_id,
                            "parent": node["parent_kp_id"],
                            "domain_id": domain_id,
                            "domain_label": domain_label,
                            "course_label": course_label,
                            "depth": node["depth"],
                            "name": node["name"],
                            "hint": index + 1,
                            "source_ref": _to_json(node["source_ref"]),
                            "now": now, "writer": WRITER,
                        }
                        # 未提交 summary 的节点保持原值（REQ-114 S2：整树重写不抹已写好的摘要）
                        if "summary" in node:
                            sets.append("summary=%(summary)s")
                            params["summary"] = node["summary"]
                        cursor.execute(
                            f"UPDATE qed_knowledge_point SET {', '.join(sets)} WHERE kp_id=%(kp_id)s",
                            params,
                        )
                    node["kp_id"] = kp_id
                dropped = [kp for kp in existing.values() if kp not in reused]
                orphaned = 0
                if dropped:
                    marks = ", ".join(["%s"] * len(dropped))
                    orphaned = cursor.execute(
                        f"UPDATE qed_knowledge_point SET parent_kp_id=NULL, updated_at=%s "
                        f"WHERE node_kind='point' AND parent_kp_id IN ({marks})",
                        [now, *dropped],
                    )
                    cursor.execute(f"DELETE FROM qed_knowledge_point WHERE kp_id IN ({marks})", dropped)
            conn.commit()
        finally:
            conn.close()
        return {
            "reused": len(reused),
            "created": len(flat) - len(reused),
            "dropped": len(dropped),
            "orphaned_points": int(orphaned),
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
        """课程级章骨架 upsert（REQ-145 W3／REQ-162 W0）：`merge_key` 命中即合、未命中新建。

        不做按书的整片替换、不删行（R4 不物删）——同课各来源共用一套骨架。`book_ref` 停写
        （新行恒 NULL、命中行顺手退役该列），来源书与页窗只进 `source_ref`／`anchors`／
        `meta.merge.sources`；命中行 `name` 不改（权威名归骨架本），异写法进 `aliases`，
        `summary` 只补空或同源刷新。返回 `ids` 与 `flat` 同序，供调用方回挂知识点。
        """
        flat = flatten_outline(tree, book_ref)
        now = _now()
        stats = {"hit": 0, "aliased": 0, "anchored": 0, "created": 0, "dropped": 0,
                 "orphaned_points": 0}
        ids: list[str] = []
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT kp_id, parent_kp_id, depth, book_ref, name, norm_key, aliases, "
                    "anchors, meta, source_ref, summary, order_hint FROM qed_knowledge_point "
                    "WHERE node_kind='outline' AND course_id=%s AND plane='course' "
                    "AND confirm_state<>%s AND hidden=0 FOR UPDATE",
                    (course_id, CONFIRM_REJECTED),
                )
                buckets: dict[tuple[Any, str], dict[str, Any]] = {}
                max_hint = 0
                for raw in cursor.fetchall():
                    row = _row_to_dict(raw)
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
                        cursor.execute(
                            "INSERT INTO qed_knowledge_point "
                            "(kp_id, domain_id, domain_label, course_id, course_label, node_kind, "
                            " parent_kp_id, depth, book_ref, name, aliases, norm_key, type, "
                            " order_hint, summary, narrative_ref, angles, source_ref, anchors, "
                            " from_detail_id, meta, confirm_state, hidden, plane, "
                            " created_by, updated_by, created_at, updated_at) "
                            "VALUES (%(kp_id)s, %(domain_id)s, %(domain_label)s, %(course_id)s, "
                            " %(course_label)s, 'outline', %(parent)s, %(depth)s, NULL, "
                            " %(name)s, %(aliases)s, %(norm_key)s, NULL, %(hint)s, %(summary)s, "
                            " '', NULL, %(source_ref)s, %(anchors)s, %(from_detail_id)s, "
                            " %(meta)s, %(confirm_state)s, 0, 'course', %(writer)s, %(writer)s, "
                            " %(now)s, %(now)s)",
                            {
                                "kp_id": kp_id, "parent": node["parent_kp_id"],
                                "domain_id": domain_id, "domain_label": domain_label,
                                "course_id": course_id, "course_label": course_label,
                                "depth": node["depth"], "name": node["name"],
                                "aliases": _to_json([]), "norm_key": norm_key(node["name"]),
                                "hint": max_hint, "summary": node.get("summary", ""),
                                "source_ref": _to_json(node["source_ref"]),
                                "anchors": _to_json(incoming),
                                "from_detail_id": node_id or None,
                                "meta": _to_json({"merge": merge_meta}),
                                "confirm_state": CONFIRM_UNCONFIRMED,
                                "writer": WRITER, "now": now,
                            },
                        )
                        row = {
                            "kp_id": kp_id, "parent_kp_id": node["parent_kp_id"],
                            "book_ref": None, "name": node["name"],
                            "norm_key": norm_key(node["name"]), "aliases": [],
                            "anchors": incoming, "meta": {"merge": merge_meta},
                            "source_ref": node["source_ref"],
                            "summary": node.get("summary", ""), "order_hint": max_hint,
                        }
                        buckets[(node["parent_kp_id"], key)] = row
                        node["kp_id"] = kp_id
                        stats["created"] += 1
                        ids.append(kp_id)
                        continue
                    kp_id = str(row["kp_id"])
                    stats["hit"] += 1
                    sets: list[str] = []
                    params: dict[str, Any] = {"kp_id": kp_id, "writer": WRITER, "now": now}
                    aliases = list(row.get("aliases") or [])
                    if (
                        norm_key(node["name"]) != str(row.get("norm_key") or "")
                        and node["name"] not in aliases
                    ):
                        aliases.append(node["name"])
                        sets.append("aliases=%(aliases)s")
                        params["aliases"] = _to_json(aliases)
                        stats["aliased"] += 1
                    merged = merge_anchors(row.get("anchors") or [], incoming)
                    if len(merged) > len(row.get("anchors") or []):
                        sets.append("anchors=%(anchors)s")
                        params["anchors"] = _to_json(merged)
                        stats["anchored"] += 1
                    ref = dict(row.get("source_ref") or {})
                    if not ref.get("ref_id") or str(ref.get("ref_id")) == book_ref:
                        ref = node["source_ref"]
                        sets.append("source_ref=%(source_ref)s")
                        params["source_ref"] = _to_json(node["source_ref"])
                    meta = dict(row.get("meta") or {})
                    current = dict(meta.get("merge") or {})
                    next_merge = dict(current)
                    next_merge["key"] = current.get("key") or key
                    next_merge["sources"] = merge_sources(
                        current.get("sources"), book_ref, node_id
                    )
                    if standard_book_id and not next_merge.get("standard_book_id"):
                        next_merge["standard_book_id"] = standard_book_id
                    if next_merge != current:
                        meta["merge"] = next_merge
                        sets.append("meta=%(meta)s")
                        params["meta"] = _to_json(meta)
                    if (
                        str(node.get("summary") or "").strip()
                        and (
                            not str(row.get("summary") or "").strip()
                            or str(ref.get("ref_id") or "") == book_ref
                        )
                    ):
                        sets.append("summary=%(summary)s")
                        params["summary"] = str(node["summary"])
                    if row.get("book_ref"):
                        sets.append("book_ref=NULL")
                        row["book_ref"] = None
                    if sets:
                        sets += ["updated_by=%(writer)s", "updated_at=%(now)s"]
                        cursor.execute(
                            f"UPDATE qed_knowledge_point SET {', '.join(sets)} "
                            f"WHERE kp_id=%(kp_id)s",
                            params,
                        )
                    row.update({
                        "aliases": aliases, "anchors": merged, "source_ref": ref,
                        "meta": meta, "order_hint": row.get("order_hint"),
                    })
                    if "summary" in params:
                        row["summary"] = params["summary"]
                    node["kp_id"] = kp_id
                    ids.append(kp_id)
            conn.commit()
        finally:
            conn.close()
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
        """书目层章骨架：按 `(course_id, book_ref, from_detail_id)` 幂等 upsert＝一本书一份目录。

        只读写本平面的行：不跨书并名、不删行（上游撤下的行保留最后值，人工处置归 D 类窗口）。
        无 `node_id` 的节点（手工树）退化为 `(父级, norm_key)` 命中；命中行只更新结构与页窗，
        不覆盖人工确认位。
        """
        flat = flatten_outline(tree, book_ref)
        now = _now()
        stats = {"hit": 0, "created": 0, "anchored": 0}
        ids: list[str] = []
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT kp_id, parent_kp_id, from_detail_id, name, norm_key, anchors, "
                    "source_ref, summary, order_hint, narrative_ref, meta FROM qed_knowledge_point "
                    "WHERE node_kind='outline' AND course_id=%s AND book_ref=%s "
                    "AND plane='book' FOR UPDATE",
                    (course_id, book_ref),
                )
                rows = [_row_to_dict(row) for row in cursor.fetchall()]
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
                        cursor.execute(
                            "INSERT INTO qed_knowledge_point "
                            "(kp_id, domain_id, domain_label, course_id, course_label, node_kind, "
                            " parent_kp_id, depth, book_ref, name, aliases, norm_key, type, "
                            " order_hint, summary, narrative_ref, angles, source_ref, anchors, "
                            " from_detail_id, meta, confirm_state, hidden, plane, "
                            " created_by, updated_by, created_at, updated_at) "
                            "VALUES (%(kp_id)s, %(domain_id)s, %(domain_label)s, %(course_id)s, "
                            " %(course_label)s, 'outline', %(parent)s, %(depth)s, %(book_ref)s, "
                            " %(name)s, %(aliases)s, %(norm_key)s, NULL, %(hint)s, %(summary)s, "
                            " %(narrative_ref)s, NULL, %(source_ref)s, %(anchors)s, "
                            " %(from_detail_id)s, %(meta)s, "
                            " %(confirm_state)s, 0, 'book', %(writer)s, %(writer)s, %(now)s, %(now)s)",
                            {
                                "kp_id": kp_id, "parent": node["parent_kp_id"],
                                "domain_id": domain_id, "domain_label": domain_label,
                                "course_id": course_id, "course_label": course_label,
                                "depth": node["depth"], "book_ref": book_ref,
                                "name": node["name"], "aliases": _to_json([]),
                                "norm_key": key, "hint": index + 1,
                                "summary": node.get("summary", ""),
                                "narrative_ref": str(node.get("narrative_ref") or ""),
                                "source_ref": _to_json(node["source_ref"]),
                                "anchors": _to_json(node.get("anchors") or []),
                                "from_detail_id": node_id or None,
                                "meta": _to_json(node["meta"]) if node.get("meta") else None,
                                "confirm_state": CONFIRM_UNCONFIRMED,
                                "writer": WRITER, "now": now,
                            },
                        )
                        row = {
                            "kp_id": kp_id, "parent_kp_id": node["parent_kp_id"],
                            "from_detail_id": node_id or None, "name": node["name"],
                            "norm_key": key, "anchors": list(node.get("anchors") or []),
                        }
                        by_key[(node["parent_kp_id"], key)] = row
                        if node_id:
                            by_anchor[node_id] = row
                        stats["created"] += 1
                        ids.append(kp_id)
                        continue
                    kp_id = str(row["kp_id"])
                    stats["hit"] += 1
                    sets = [
                        "parent_kp_id=%(parent)s", "depth=%(depth)s", "name=%(name)s",
                        "norm_key=%(norm_key)s", "order_hint=%(hint)s",
                        "source_ref=%(source_ref)s",
                    ]
                    params: dict[str, Any] = {
                        "kp_id": kp_id, "parent": node["parent_kp_id"], "depth": node["depth"],
                        "name": node["name"], "norm_key": key, "hint": index + 1,
                        "source_ref": _to_json(node["source_ref"]),
                        "writer": WRITER, "now": now,
                    }
                    merged = merge_anchors(row.get("anchors") or [], node.get("anchors") or [])
                    if len(merged) > len(row.get("anchors") or []):
                        sets.append("anchors=%(anchors)s")
                        params["anchors"] = _to_json(merged)
                        stats["anchored"] += 1
                    if str(node.get("summary") or "").strip():
                        sets.append("summary=%(summary)s")
                        params["summary"] = str(node["summary"])
                    incoming_ref = str(node.get("narrative_ref") or "")
                    if incoming_ref and incoming_ref != str(row.get("narrative_ref") or ""):
                        sets.append("narrative_ref=%(narrative_ref)s")
                        params["narrative_ref"] = incoming_ref
                    incoming_meta = dict(node.get("meta") or {})
                    if incoming_meta:
                        merged_meta = {**dict(row.get("meta") or {}), **incoming_meta}
                        if merged_meta != dict(row.get("meta") or {}):
                            sets.append("meta=%(meta)s")
                            params["meta"] = _to_json(merged_meta)
                    if node_id and not row.get("from_detail_id"):
                        sets.append("from_detail_id=%(from_detail_id)s")
                        params["from_detail_id"] = node_id
                    sets += ["updated_by=%(writer)s", "updated_at=%(now)s"]
                    cursor.execute(
                        f"UPDATE qed_knowledge_point SET {', '.join(sets)} WHERE kp_id=%(kp_id)s",
                        params,
                    )
                    ids.append(kp_id)
            conn.commit()
        finally:
            conn.close()
        return {**stats, "ids": ids}

    def book_knowledge_stats(self, course_id: str, book_ref: str) -> dict[str, Any]:
        """书目层统计（REQ-167 W3）：学习面书级四态在根侧派生，AF 停机也可读。"""
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT node_kind, summary, anchors, confirm_state, meta "
                    "FROM qed_knowledge_point "
                    "WHERE course_id=%s AND book_ref=%s AND plane='book'",
                    (course_id, book_ref),
                )
                rows = [_row_to_dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
        return book_stats_from_rows(rows)

    def patch_point(self, kp_id: str, **fields: Any) -> dict[str, Any]:
        """白名单改列（parent_kp_id / name / order_hint / summary / type / confirm_state），归属与改名不重开确认。

        `confirm_state`＝人工确认位（三值闭集，`None`＝不改）：人工背书、驳回与翻案都走本键，
        提升腿只在镜像目标为 `confirmed` 时传入（只升不降，机器永不写 `rejected`）。

        `meta`＝扩展槽合并写入（REQ-117 C20：章级学习要点落 `meta.chapter_key_points`，零 DDL）；
        只覆盖给出的键，不开放给人工面端点。

        机器腿专用三键（REQ-144 W2 提升同步腿）＝`from_detail_id`（梳理侧节点身份锚，章行也写）、
        `source_ref`（页窗）、`anchors`（归一后的锚）：`PointPatchBody` 未声明且 `extra=forbid`
        ⇒ 请求侧递进来即 422，只有进程内同步腿能写。
        """
        now = _now()
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT kp_id, meta FROM qed_knowledge_point WHERE kp_id=%s FOR UPDATE", (kp_id,)
                )
                existing = cursor.fetchone()
                if existing is None:
                    raise LearnNotFound(f"知识点不存在：{kp_id}")
                sets, params = ["updated_by=%s", "updated_at=%s"], [WRITER, now]
                if "name" in fields:
                    sets += ["name=%s", "norm_key=%s"]
                    params += [fields["name"], norm_key(fields["name"])]
                if "order_hint" in fields:
                    sets.append("order_hint=%s")
                    params.append(fields["order_hint"])
                if "parent_kp_id" in fields:
                    sets.append("parent_kp_id=%s")
                    params.append(fields["parent_kp_id"])
                if "summary" in fields:
                    sets.append("summary=%s")
                    params.append(fields["summary"])
                if "type" in fields:
                    # 课程级合并腿的 modify 可改类型（闭集已在 merge.validate_ops 校验）
                    sets.append("type=%s")
                    params.append(fields["type"])
                if "aliases" in fields:
                    # 机器腿专用（课程级归并的异名承载位）：请求侧 PointPatchBody 未声明
                    sets.append("aliases=%s")
                    params.append(_to_json(list(fields["aliases"] or [])))
                if fields.get("confirm_state") is not None:
                    state = str(fields["confirm_state"])
                    if state not in CONFIRM_STATES:
                        raise LearnConflict(f"confirm_state 必须是 {CONFIRM_STATES} 之一")
                    sets.append("confirm_state=%s")
                    params.append(state)
                    # 人工背书/驳回/翻案即恢复可见（REQ-200）；hidden 只由机器删除腿置 1。
                    sets.append("hidden=0")
                if "hidden" in fields:
                    sets.append("hidden=%s")
                    params.append(1 if fields["hidden"] else 0)
                if "from_detail_id" in fields:
                    sets.append("from_detail_id=%s")
                    params.append(fields["from_detail_id"] or None)
                if "source_ref" in fields:
                    sets.append("source_ref=%s")
                    params.append(_to_json(fields["source_ref"]))
                if "anchors" in fields:
                    sets.append("anchors=%s")
                    params.append(_to_json(fields["anchors"] or []))
                if "meta" in fields:
                    merged = dict(_from_json(existing["meta"]) or {})
                    merged.update(fields["meta"] or {})
                    sets.append("meta=%s")
                    params.append(_to_json(merged))
                params.append(kp_id)
                cursor.execute(
                    f"UPDATE qed_knowledge_point SET {', '.join(sets)} WHERE kp_id=%s", params
                )
            conn.commit()
        finally:
            conn.close()
        return self.get_point(kp_id)

    def append_angle(self, kp_id: str, angle: str, *, note: str = "") -> dict[str, Any]:
        """`angles` 追加一元素＝按需生成注解条级腿的新落点（ADR 0026 D10）。

        同角不堆叠、只更新 `note`；数组序即权威排序，正文本身不落库（R5）。
        """
        if angle not in ANGLE_KINDS:
            raise LearnConflict(f"angle 必须是 {ANGLE_KINDS} 之一")
        conn = self._connect()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                cursor.execute(
                    "SELECT angles FROM qed_knowledge_point WHERE kp_id=%s FOR UPDATE", (kp_id,)
                )
                row = cursor.fetchone()
                if row is None:
                    raise LearnNotFound(f"知识点不存在：{kp_id}")
                angles = [item for item in (_from_json(row["angles"]) or []) if isinstance(item, dict)]
                entry = next((item for item in angles if item.get("angle") == angle), None)
                if entry is None:
                    entry = {"angle": angle}
                    angles.append(entry)
                if note:
                    entry["note"] = note
                cursor.execute(
                    "UPDATE qed_knowledge_point SET angles=%s, updated_by=%s, updated_at=%s "
                    "WHERE kp_id=%s",
                    (_to_json(angles), WRITER, _now(), kp_id),
                )
            conn.commit()
        finally:
            conn.close()
        return self.get_point(kp_id)


def ensure_columns(settings: Settings) -> list[str]:
    """幂等补齐主表缺失列与索引（判例 qed_llm_calls）；只做追加式 ADD COLUMN／ADD INDEX，绝不隐式 DROP。

    返回本次新增的列名与索引名。已存在的表不因本函数改形：列残留无害，删除列属破坏性变更。
    """
    conn = _connect(settings)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'qed_knowledge_point'",
                (settings.qed_db_name,),
            )
            existing = {row[0] for row in cursor.fetchall()}
            added: list[str] = []
            for column, ddl in _ADDABLE_COLUMNS.items():
                if column not in existing:
                    cursor.execute(f"ALTER TABLE qed_knowledge_point ADD COLUMN {ddl}")
                    added.append(column)
            cursor.execute(
                "SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'qed_knowledge_point'",
                (settings.qed_db_name,),
            )
            indexes = {row[0] for row in cursor.fetchall()}
            for name, ddl in _ADDABLE_INDEXES.items():
                if name not in indexes:
                    cursor.execute(f"ALTER TABLE qed_knowledge_point {ddl}")
                    added.append(name)
        conn.commit()
        return added
    finally:
        conn.close()


def ensure_tables(settings: Settings) -> None:
    """幂等建主表并补齐定档列（判例 qed_llm_calls）；数据库不可达抛异常由调用方降级。"""
    conn = _connect(settings)
    try:
        with conn.cursor() as cursor:
            for statement in CREATE_TABLE_SQL.split(";"):
                sql = statement.strip()
                if sql:
                    cursor.execute(sql)
        conn.commit()
    finally:
        conn.close()
    ensure_columns(settings)


def build_store(settings: Settings) -> MySQLKnowledgeStore | None:
    """存储工厂：未配置数据库密码（测试/未配置环境）时返回 None → 端点 503。"""
    if not settings.qed_db_password.get_secret_value():
        return None
    return MySQLKnowledgeStore(settings)
