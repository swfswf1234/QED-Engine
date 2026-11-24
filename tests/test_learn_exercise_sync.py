"""学习域·习题同步腿（REQ-168 W2）：题包三段 → `qe_question` 的幂等投影。

模块职责：守护「数据根题包是事实源、根题库只读投影」的边界——
- 题包三段解析（`## 题目`／`## 解答`／`## 来源`）与题面指针句识别；
- 解答缺失（占位句或空段）的题不入库、只计数；题面缺失同理；
- 同步键＝`source_ref.node_id`：重跑不新增、重梳理只更新对应行且 `question_id` 不变；
- `book_ref`＝题行所属书，配套模式的答案来源记 `sibling_book`（`source_ref.source_book_id`）。
内存 store + MockTransport，不写运行数据库、不读真实数据根。
设计关联（DesignRef）：docs/architecture/api-contracts.md、docs/architecture/database-design.md
实现状态：Current
被测代码：backend/qed_engine/api/learn.py、backend/qed_engine/services/learn/exercise.py、
backend/qed_engine/services/learn/practice.py
失效后果：重梳理在根表造重影题、无解答题进判分面、练习面读不到题包原文
"""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

DEMO_DOMAINS = [
    {
        "domain_id": "math-advanced",
        "name": "数学（高等数学）",
        "classic_tracks": [{"kind": "main", "name": "分析学", "summary": "极限与连续"}],
        "courses": [
            {
                "course_id": "math_analysis",
                "name": "数学分析",
                "track": "分析学",
                "stage": "基础",
                "prerequisites": [],
                "sort_order": 1,
            },
        ],
    }
]

TEXTBOOK = "mathanalysis-b05"
EXERCISE_BOOK = "mathanalysis-b07"
SOLUTIONS_BOOK = "mathanalysis-b11"

PACK_OK = """# 1.

## 题目

求 $\\lim_{x\\to 0} \\frac{\\sin x}{x}$。

## 解答

极限为 $1$。

## 来源

《数学分析教程》p.21
"""

PACK_PLACEHOLDER = """# 2.

## 题目

证明 $\\sqrt{2}$ 不是有理数。

## 解答

未配到解答

## 来源

《数学分析教程》p.22
"""

PACK_POINTER = """# 3.

## 题目

见《数学分析教程》p.23

## 解答

略。

## 来源

《数学分析教程》p.23
"""


def _nodes():
    """一本教材的工作区：章 + 三枚题行（第三枚已作废，同步必须跳过）。

    在册题行默认 `confirmed=1`（2026-11-20 用户令供给门：未确认行只计数不投影；
    未确认与旧批次缺键两种形态由专项用例覆盖）。
    """
    return [
        {
            "node_id": "afkp-ch1", "book_id": TEXTBOOK, "node_kind": "outline",
            "node_type": "chapter", "depth": 1, "name": "第1章 实数", "parent_id": None,
            "order_hint": 1, "gen_status": "candidate", "narrative_ref": "",
            "page_start": 9, "page_end": 20, "source_book_id": "", "source_pages": [],
        },
        {
            "node_id": "afkp-ex1", "book_id": TEXTBOOK, "node_kind": "point",
            "node_type": "exercise", "depth": 2, "name": "1.", "parent_id": "afkp-ch1",
            "order_hint": 1, "gen_status": "candidate", "narrative_ref": "afkp-ex1.md",
            "page_start": 21, "page_end": 21, "source_book_id": "", "source_pages": [21],
            "confirmed": 1,
        },
        {
            "node_id": "afkp-ex2", "book_id": TEXTBOOK, "node_kind": "point",
            "node_type": "exercise", "depth": 2, "name": "2.", "parent_id": "afkp-ch1",
            "order_hint": 2, "gen_status": "candidate", "narrative_ref": "afkp-ex2.md",
            "page_start": 22, "page_end": 22, "source_book_id": "", "source_pages": [22],
            "confirmed": 1,
        },
        {
            "node_id": "afkp-ex3", "book_id": TEXTBOOK, "node_kind": "point",
            "node_type": "exercise", "depth": 2, "name": "3.", "parent_id": "afkp-ch1",
            "order_hint": 3, "gen_status": "rejected", "narrative_ref": "afkp-ex3.md",
            "page_start": 23, "page_end": 23, "source_book_id": "", "source_pages": [23],
            "confirmed": 1,
        },
    ]


def _tracker_books():
    return [
        {"book_id": TEXTBOOK, "title": "数学分析教程", "roles": ["textbook"], "course_id": ""},
        {"book_id": EXERCISE_BOOK, "title": "习题集", "roles": ["exercises"], "course_id": ""},
        {"book_id": SOLUTIONS_BOOK, "title": "题解", "roles": ["solutions"], "course_id": ""},
    ]


def _client(monkeypatch, tmp_path, store, workspace=None, *, offline=False):
    from qed_engine.api.main import create_app
    from qed_engine.clients import tracker_client
    from qed_engine.clients.axiom_client import AxiomClient
    from qed_engine.services.learn import InMemoryKnowledgeStore, InMemoryLearnStore

    monkeypatch.setenv("QED_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("API_KEY", "")
    monkeypatch.setenv("QED_API_SELECT", "api")
    monkeypatch.setenv("QED_MODEL_SUPERVISOR", "false")
    monkeypatch.setenv("QED_DB_PASSWORD", "")
    monkeypatch.setattr(
        tracker_client.TrackerClient, "list_courses_system", lambda self: DEMO_DOMAINS
    )
    monkeypatch.setattr(
        tracker_client.TrackerClient, "list_books", lambda self, **kw: _tracker_books()
    )
    rows = {TEXTBOOK: _nodes()} if workspace is None else workspace

    def _handler(request):
        if offline:
            raise httpx.ConnectError("axiom down", request=request)
        parts = request.url.path.split("/")
        book_id = parts[parts.index("books") + 1]
        return httpx.Response(
            200,
            json={
                "book_id": book_id,
                "nodes": rows.get(book_id, []),
                "in_flight_batch": None,
                "review_flags": [],
                "exercise": None,
            },
        )

    learn_store = InMemoryLearnStore()
    client = TestClient(
        create_app(
            learn_store=learn_store,
            knowledge_store=InMemoryKnowledgeStore(),
            practice_store=store,
            axiom_client=AxiomClient(
                base_url="http://axiom.test", transport=httpx.MockTransport(_handler)
            ),
        )
    )
    client.post(
        "/api/v1/learn/courses",
        json={
            "course_id": "math_analysis",
            "resources": [
                {"kind": "book", "ref_id": TEXTBOOK, "label": "数学分析教程"},
                {"kind": "book", "ref_id": EXERCISE_BOOK, "label": "习题集"},
                {"kind": "book", "ref_id": SOLUTIONS_BOOK, "label": "题解"},
            ],
        },
    )
    return client


def _write_pack(tmp_path, book_id, name, text):
    path = tmp_path / "parsed" / "math_analysis" / book_id / "kp" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(autouse=True)
def _mock_startup_probes(monkeypatch):
    """隔离铁律：测试不触真实网络/MySQL。"""
    from qed_engine.api import control as api_control
    from qed_engine.services.llm import call_log as llm_call_log

    monkeypatch.setattr(api_control, "_probe_llm", lambda provider, key, url: (True, ""))
    monkeypatch.setattr(llm_call_log, "ensure_table", lambda settings: None)
    monkeypatch.setattr(llm_call_log, "ensure_comments", lambda settings: None)


@pytest.fixture()
def store():
    from qed_engine.services.learn import InMemoryPracticeStore

    return InMemoryPracticeStore()


def _sync(client, book=TEXTBOOK):
    resp = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync", params={"book": book}
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _questions(client, **params):
    query = {"course": "math_analysis", **params}
    resp = client.get("/api/v1/learn/questions", params=query)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_sync_projects_pack_to_flashcard_and_skips_missing_solution(
    monkeypatch, tmp_path, store
):
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_PLACEHOLDER)
    client = _client(monkeypatch, tmp_path, store)

    body = _sync(client)
    book = body["books"][0]
    assert book["book_ref"] == TEXTBOOK and book["ok"] is True
    assert book["exercise_rows"] == 2  # 在册题行两枚；作废行另计
    assert book["skipped_rejected"] == 1
    assert book["created"] == 1
    assert book["skipped_no_solution"] == 1
    assert book["skipped_no_problem"] == 0

    rows = _questions(client)["questions"]
    assert len(rows) == 1
    row = rows[0]
    assert row["kind"] == "flashcard"
    assert row["kp_id"] is None
    assert row["book_ref"] == TEXTBOOK
    assert row["source_kind"] == "textbook_chapter"
    assert row["answer_source"] == "same_page"
    assert "第1章 实数 1." in row["stem"]
    assert "\\frac{\\sin x}{x}" in row["stem"]
    assert row["answer_back"].strip() == "极限为 $1$。"
    assert row["source_ref"]["node_id"] == "afkp-ex1"
    assert row["source_ref"]["chapter_name"] == "第1章 实数"
    assert row["source_ref"]["page_start"] == 21
    assert "expected_answer" not in row and "explanation" not in row


def test_resync_is_idempotent_and_recuration_updates_same_question(
    monkeypatch, tmp_path, store
):
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_PLACEHOLDER)
    client = _client(monkeypatch, tmp_path, store)

    first = _sync(client)["books"][0]
    assert first["created"] == 1

    again = _sync(client)["books"][0]
    assert again["created"] == 0 and again["updated"] == 0
    assert again["unchanged"] == 1
    assert again["skipped_duplicates"] == 0

    before = _questions(client)["questions"]
    assert len(before) == 1
    _write_pack(
        tmp_path, TEXTBOOK, "afkp-ex1.md",
        PACK_OK.replace("极限为 $1$。", "极限为 $1$（重梳理后的解答）。"),
    )
    rerun = _sync(client)["books"][0]
    assert rerun["created"] == 0 and rerun["updated"] == 1

    after = _questions(client)["questions"]
    assert len(after) == 1
    assert after[0]["question_id"] == before[0]["question_id"]
    assert "重梳理后的解答" in after[0]["answer_back"]

    # 原先无解答的题在配对补上解答后第一次入库：新增行，不动已存在的题
    _write_pack(
        tmp_path, TEXTBOOK, "afkp-ex2.md",
        PACK_PLACEHOLDER.replace("未配到解答", "配对题解后补上的解答。"),
    )
    filled = _sync(client)["books"][0]
    assert filled["created"] == 1 and filled["updated"] == 0
    by_node = {row["source_ref"]["node_id"]: row for row in _questions(client)["questions"]}
    assert by_node["afkp-ex1"]["question_id"] == before[0]["question_id"]
    assert by_node["afkp-ex2"]["kind"] == "flashcard"
    assert by_node["afkp-ex2"]["answer_back"].strip() == "配对题解后补上的解答。"


def test_pointer_problem_is_counted_not_imported(monkeypatch, tmp_path, store):
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex3.md", PACK_POINTER)
    chapter = next(row for row in _nodes() if row["node_id"] == "afkp-ch1")
    pointer = next(row for row in _nodes() if row["node_id"] == "afkp-ex3")
    pointer = {**pointer, "gen_status": "candidate"}
    client = _client(monkeypatch, tmp_path, store, workspace={TEXTBOOK: [chapter, pointer]})

    book = _sync(client)["books"][0]
    assert book["exercise_rows"] == 1
    assert book["created"] == 0
    assert book["skipped_no_problem"] == 1
    assert _questions(client)["questions"] == []


def test_missing_pack_file_is_counted(monkeypatch, tmp_path, store):
    client = _client(monkeypatch, tmp_path, store)
    book = _sync(client)["books"][0]
    assert book["skipped_no_pack"] == 2  # 在册题行两枚；作废行不进
    assert book["created"] == 0


def test_companion_solution_marks_sibling_book(monkeypatch, tmp_path, store):
    """配套模式：题行挂在教材、解答来自习题集/题解书 → `sibling_book`，两书都进 `source_ref`。"""
    node = {
        "node_id": "afkp-ex9", "book_id": TEXTBOOK, "node_kind": "point",
        "node_type": "exercise", "depth": 2, "name": "1.", "parent_id": "afkp-ch1",
        "order_hint": 1, "gen_status": "candidate", "narrative_ref": "afkp-ex9.md",
        "page_start": 30, "page_end": 30,
        "source_book_id": EXERCISE_BOOK, "source_pages": [7],
        "confirmed": 1,
    }
    chapter = {**_nodes()[0]}
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex9.md", PACK_OK)
    client = _client(monkeypatch, tmp_path, store, workspace={TEXTBOOK: [chapter, node]})

    book = _sync(client)["books"][0]
    assert book["created"] == 1
    row = _questions(client)["questions"][0]
    assert row["answer_source"] == "sibling_book"
    assert row["book_ref"] == TEXTBOOK
    assert row["source_ref"]["source_book_id"] == EXERCISE_BOOK
    assert row["source_ref"]["source_pages"] == [7]


def test_only_confirmed_rows_are_projected_to_practice(monkeypatch, tmp_path, store):
    """2026-11-20 用户令三步链：③ 确认之后的题才进课后练习。

    后台（梳理屏）展示全部题行，本腿只把**人工确认过且三段齐备**的投影进 `qe_question`；
    未确认行只计数不入库（`skipped_unconfirmed`），已确认但缺解答仍走既有 `skipped_no_solution`。
    """
    chapter = {**_nodes()[0]}
    confirmed = {**_nodes()[1], "confirmed": 1}
    unconfirmed = {**_nodes()[2], "confirmed": 0}
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_OK)
    client = _client(
        monkeypatch, tmp_path, store, workspace={TEXTBOOK: [chapter, confirmed, unconfirmed]}
    )

    book = _sync(client)["books"][0]
    assert book["exercise_rows"] == 2
    assert book["created"] == 1
    assert book["skipped_unconfirmed"] == 1

    rows = _questions(client)["questions"]
    assert len(rows) == 1
    assert rows[0]["source_ref"]["node_id"] == "afkp-ex1"


def test_missing_confirmed_key_counts_as_unconfirmed(monkeypatch, tmp_path, store):
    """旧批次不带 `confirmed` 键＝未背书，按未确认处理（与 `_kp_confirmed_upstream` 同律）。"""
    chapter = {**_nodes()[0]}
    legacy = {k: v for k, v in _nodes()[1].items() if k != "confirmed"}
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    client = _client(monkeypatch, tmp_path, store, workspace={TEXTBOOK: [chapter, legacy]})

    book = _sync(client)["books"][0]
    assert book["created"] == 0
    assert book["skipped_unconfirmed"] == 1
    assert _questions(client)["questions"] == []


def test_confirmed_row_without_solution_stays_out(monkeypatch, tmp_path, store):
    """已确认但题包缺解答：不算未确认，仍记 `skipped_no_solution`（供给门与题解门各说各事）。"""
    chapter = {**_nodes()[0]}
    confirmed = {**_nodes()[2], "confirmed": 1}
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_PLACEHOLDER)
    client = _client(monkeypatch, tmp_path, store, workspace={TEXTBOOK: [chapter, confirmed]})

    book = _sync(client)["books"][0]
    assert book["skipped_unconfirmed"] == 0
    assert book["skipped_no_solution"] == 1
    assert book["created"] == 0


def test_sync_status_reports_four_counts_before_and_after_sync(monkeypatch, tmp_path, store):
    """同步状态查询（四数）：在册题行／已确认且有题包／已入库／缺口，全零 DDL 现算。

    口径与供给门一致：分子＝`node_type=exercise ∧ gen_status!=rejected ∧ confirmed≠0 ∧ narrative_ref`；
    `synced`＝题库里按 `course+book` 计 `source_ref.node_id` 非空的行（老手抽题没有该键，不计入）。
    """
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_PLACEHOLDER)  # 已确认但占位解答，仍算「有包可投」
    client = _client(monkeypatch, tmp_path, store)

    def _status():
        resp = client.get(
            "/api/v1/learn/courses/math_analysis/exercises/sync/status",
            params={"book": TEXTBOOK},
        )
        assert resp.status_code == 200, resp.text
        return resp.json()

    before = _status()
    assert before["course_id"] == "math_analysis"
    assert before["book_ref"] == TEXTBOOK
    assert before["exercise_rows"] == 2  # 第三枚 rejected 不计
    assert before["confirmed_with_pack"] == 2  # ex1/ex2 均 confirmed=1 且有 narrative_ref
    assert before["synced"] == 0
    assert before["gap"] == 2

    _sync(client)
    after = _status()
    assert after["synced"] == 1  # ex2 占位解答被题解门挡下，只有 ex1 入库
    assert after["gap"] == 1


def test_pending_sync_only_projects_the_unsynced_ones(monkeypatch, tmp_path, store):
    """只补未同步成功的题（第二枚腿）：已入库行零触碰、只处理 gap 那批，重跑幂等。

    ex1 已有题包、ex2 的题包后补——先整本同步只进 ex1，补上 ex2 的包后再跑「只补未同步的」，
    应只新进 ex2 且不动 ex1（`updated/unchanged` 都不计，因为它根本不在本轮处理集合里）。
    """
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    client = _client(monkeypatch, tmp_path, store)
    _sync(client)
    assert len(_questions(client)["questions"]) == 1

    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_PLACEHOLDER)
    status = client.get(
        "/api/v1/learn/courses/math_analysis/exercises/sync/status",
        params={"book": TEXTBOOK},
    ).json()
    assert status["gap"] == 1
    assert status["pending_node_ids"] == ["afkp-ex2"]

    resp = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync/pending",
        params={"book": TEXTBOOK},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["pending"] == 1
    assert body["skipped_no_solution"] == 1  # ex2 是占位解答，仍被题解门挡下
    assert body["created"] == 0

    # 幂等：再跑一次仍未入库，且 gap 稳定
    again = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync/pending",
        params={"book": TEXTBOOK},
    ).json()
    assert again["pending"] == 1


def test_pending_sync_returns_zero_when_nothing_left(monkeypatch, tmp_path, store):
    """`gap=0` 时不发写、直接回零计数（两枚题包齐备且都同步完的那一形）。"""
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex1.md", PACK_OK)
    _write_pack(tmp_path, TEXTBOOK, "afkp-ex2.md", PACK_OK)
    client = _client(monkeypatch, tmp_path, store)
    _sync(client)
    status = client.get(
        "/api/v1/learn/courses/math_analysis/exercises/sync/status",
        params={"book": TEXTBOOK},
    ).json()
    assert status["gap"] == 0
    assert status["pending_node_ids"] == []

    resp = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync/pending",
        params={"book": TEXTBOOK},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["pending"] == 0
    assert body["created"] == 0 and body["updated"] == 0


def test_pending_sync_rejects_undeclared_book_and_af_outage(monkeypatch, tmp_path, store):
    """第二枚腿与状态腿同岗：`book` 越界 404、8902 不可达 503。"""
    client = _client(monkeypatch, tmp_path, store)
    missing = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync/pending",
        params={"book": "no-such-book"},
    )
    assert missing.status_code == 404

    offline = _client(monkeypatch, tmp_path, store, offline=True)
    resp = offline.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync/pending",
        params={"book": TEXTBOOK},
    )
    assert resp.status_code == 503


def test_sync_status_rejects_undeclared_book_and_af_outage(monkeypatch, tmp_path, store):
    """状态查询与写腿同岗：`book` 越界 404、8902 不可达 503（不静默回零）。"""
    client = _client(monkeypatch, tmp_path, store)
    missing = client.get(
        "/api/v1/learn/courses/math_analysis/exercises/sync/status",
        params={"book": "no-such-book"},
    )
    assert missing.status_code == 404

    offline = _client(monkeypatch, tmp_path, store, offline=True)
    resp = offline.get(
        "/api/v1/learn/courses/math_analysis/exercises/sync/status",
        params={"book": TEXTBOOK},
    )
    assert resp.status_code == 503


def test_sync_requires_book_in_course_and_reports_af_outage(monkeypatch, tmp_path, store):
    client = _client(monkeypatch, tmp_path, store)
    missing = client.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync", params={"book": "no-such-book"}
    )
    assert missing.status_code == 404

    offline = _client(monkeypatch, tmp_path, store, offline=True)
    resp = offline.post(
        "/api/v1/learn/courses/math_analysis/exercises/sync", params={"book": TEXTBOOK}
    )
    assert resp.status_code == 503
