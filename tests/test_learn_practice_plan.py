"""学习域·练习选题读面（REQ-130 设计本体 §B3 两枚新端点）契约测试。

模块职责：守护「按领域一次算出一条有序练习计划」与「单题按需解答」两条读面——
- 两档解锁门（§B1）：`stage='基础'` 恒解锁且不设知识点级过滤；其余 stage 取现成派生位
  `derived.done >= 1`，`stage` 缺失或未知一律按非基础课保守处理；
- 知识点级三分支（仅对非基础课生效）：point 行已勾即入池 / outline（章）行需章内≥1 point 已勾 /
  `kp_id` 空的课程级题恒入池并垫在档序末尾；
- 简单可用序（§B2 实装层）：课程目录序 → 知识点在课程目录中的序 → `created_at` → `question_id`；
- 显示门（§6，用户 2026-11-18 裁决）：**已解锁课程**的题行还必须过 `has_solution()` 才出列，
  不过的计入 `gate.questions_unsolved`——核心屏因此没有「该题暂无解答」禁用态；
- 计划投影逐字段显式构造，**不含**判分依据三列与产出事实（缝 2）；`total` 回全池、`max_items` 截 `items`；
- 解答端点是唯一白名单式放行点：无题解文本即 404，不写 `qe_attempt`、不改人工位；
- 两枚端点零写：练习面永远是进度事实源 `qe_learning` 的消费者（ADR 0028）。
内存 store，不写运行数据库、不读真实数据根、不触公网与外部模型。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/api/learn.py、backend/qed_engine/services/learn/practice.py
失效后果：练习面给未学课程的题、判分依据随计划下发、位次不稳定导致刷新跳题、看解答污染作答流水
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/learn"
DOMAIN = "math-advanced"

TOPOLOGY = {
    "course_id": "topology",
    "name": "点集拓扑",
    "track": "分析学",
    "stage": "进阶",
    "prerequisites": [],
    "sort_order": 1,
}
ANALYSIS = {
    "course_id": "math_analysis",
    "name": "数学分析",
    "track": "分析学",
    "stage": "基础",
    "prerequisites": [],
    "sort_order": 2,
}

GRADED_COLUMNS = ("expected_answer", "keywords", "explanation")


def _domains(*courses: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "domain_id": DOMAIN,
            "name": "数学（高等数学）",
            "classic_tracks": [{"kind": "main", "name": "分析学", "summary": "极限与连续"}],
            "courses": list(courses),
        }
    ]


@pytest.fixture(autouse=True)
def _mock_startup_probes(monkeypatch):
    """隔离铁律：测试不触真实网络/MySQL。"""
    from qed_engine.api import control as api_control
    from qed_engine.services.llm import call_log as llm_call_log

    monkeypatch.setattr(api_control, "_probe_llm", lambda provider, key, url: (True, ""))
    monkeypatch.setattr(llm_call_log, "ensure_table", lambda settings: None)
    monkeypatch.setattr(llm_call_log, "ensure_comments", lambda settings: None)


@pytest.fixture()
def make_env(monkeypatch, tmp_path):
    from qed_engine.api.main import create_app
    from qed_engine.clients import tracker_client
    from qed_engine.services.learn import (
        InMemoryKnowledgeStore,
        InMemoryLearnStore,
        InMemoryPracticeStore,
    )

    monkeypatch.setenv("QED_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("API_KEY", "")
    monkeypatch.setenv("QED_API_SELECT", "api")
    monkeypatch.setenv("QED_MODEL_SUPERVISOR", "false")
    monkeypatch.setenv("QED_DB_PASSWORD", "")

    def _make(*courses: dict[str, Any], catalog_error: bool = False,
              domains: list[dict[str, Any]] | None = None):
        table = domains if domains is not None else _domains(*courses)

        def _catalog(self):
            if catalog_error:
                raise RuntimeError("8901 离线")
            return table

        monkeypatch.setattr(tracker_client.TrackerClient, "list_courses_system", _catalog)
        learn_store = InMemoryLearnStore()
        knowledge_store = InMemoryKnowledgeStore()
        practice_store = InMemoryPracticeStore()
        client = TestClient(
            create_app(
                learn_store=learn_store,
                knowledge_store=knowledge_store,
                practice_store=practice_store,
            )
        )
        return SimpleNamespace(
            client=client, learn=learn_store, knowledge=knowledge_store, practice=practice_store
        )

    return _make


def _chapters(env, course_id: str, *names: str) -> dict[str, str]:
    """书目层章骨架（outline 行）：章名 → kp_id（REQ-201 单读源，与学习面同尺）。"""
    env.knowledge.replace_outline(
        course_id,
        "mathanalysis-b07",
        [
            {"name": name, "page_start": 9 + 40 * index, "page_end": 40 + 40 * index}
            for index, name in enumerate(names)
        ],
    )
    return {
        row["name"]: row["kp_id"]
        for row in env.knowledge.list_outline(course_id, plane="book")
    }


def _points(env, course_id: str, chapter_id: str, *names: str) -> list[str]:
    """章下 point 行：`order_hint` 按给定顺序 1 起，目录序＝给定顺序（与梳理成品同形态）。"""
    return [
        env.knowledge.add_point(
            course_id=course_id, name=name, parent_kp_id=chapter_id, type="concept",
            order_hint=index + 1, plane="book", book_ref="mathanalysis-b07",
        )["kp_id"]
        for index, name in enumerate(names)
    ]


def _ask(env, course_id: str, stem: str, *, kp_id: str | None = None,
         answer_back: str = "题解正文", explanation: str = "", answer_source: str = "same_page",
         expected_answer: str = "答案", kind: str = "quiz", page_start: int = 21,
         now: datetime | None = None) -> str:
    """落一题并返回 `question_id`（题面直入内存题库，不经抽取/同步腿）。

    默认带题解正文：显示门（§6）之后没题解的行不进计划，各用例要的若是别的门，
    显式传 `answer_back=""`／`explanation=""` 表达。
    """
    rows = env.practice.add_questions(
        course_id=course_id,
        items=[
            {
                "stem": stem,
                "kp_id": kp_id,
                "kind": kind,
                "question_type": "short" if kind == "quiz" else None,
                "expected_answer": expected_answer,
                "answer_back": answer_back,
                "explanation": explanation,
                "answer_source": answer_source,
                "book_ref": "mathanalysis-b07",
                "source_ref": {"page_start": page_start, "node_id": "afkp-ex1"},
            }
        ],
        now=now,
    )["questions"]
    return str(rows[0]["question_id"])


def _enroll(env, course_id: str) -> None:
    resp = env.client.post(
        f"{BASE}/courses",
        json={
            "course_id": course_id,
            "resources": [{"kind": "book", "ref_id": "mathanalysis-b07", "label": "习题集"}],
        },
    )
    assert resp.status_code == 200, resp.text


def _done(env, kp_id: str) -> None:
    assert env.learn.set_kp_status(kp_id, "done")["status"] == "done"


def _plan(env, *, domain: str = DOMAIN, **params: Any) -> dict[str, Any]:
    resp = env.client.get(f"{BASE}/practice/plan", params={"domain": domain, **params})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_basic_course_is_always_unlocked_without_any_learning_row(make_env):
    """前提二的例外档：`stage='基础'` 恒解锁，两档门都不设——未开课、未勾任何知识点也出题（§B1）。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数与函数")["第1章 实数与函数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    question_id = _ask(env, "math_analysis", "确界原理叙述并证明。", kp_id=point,
                       answer_back="完备性公理等价形式。")

    body = _plan(env)
    assert body["total"] == 1
    assert body["gate"] == {
        "courses_total": 1,
        "courses_unlocked": 1,
        "questions_total": 1,
        "questions_gated": 0,
        "questions_unsolved": 0,
    }
    item = body["items"][0]
    assert item["question_id"] == question_id
    assert item["index"] == 0
    assert item["course_id"] == "math_analysis"
    assert item["course_label"] == "数学分析"
    assert item["domain_id"] == DOMAIN
    assert item["kp_id"] == point
    assert item["kp_title"] == "确界原理"
    assert item["source_book"] == "mathanalysis-b07"
    assert item["page_start"] == 21
    assert item["has_solution"] is True
    assert item["stem"] == "确界原理叙述并证明。"
    assert item["kind"] == "quiz"
    assert item["question_type"] == "short"


def test_plan_orders_by_course_then_knowledge_point_then_created_at(make_env):
    """§B2 简单可用序四键：课程目录序 → 知识点目录序 → `created_at` → `question_id`（确定性）。"""
    env = make_env({**TOPOLOGY, "stage": "基础"}, {**ANALYSIS, "sort_order": 3})
    topo_ch = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    p1, p2 = _points(env, "topology", topo_ch, "开集", "闭包")
    ana_ch = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    a1 = _points(env, "math_analysis", ana_ch, "数列极限")[0]
    day = lambda index: datetime(2026, 11, index, tzinfo=UTC)  # noqa: E731

    late_on_first = _ask(env, "topology", "闭包题", kp_id=p1, now=day(3))
    early_on_first = _ask(env, "topology", "开集题", kp_id=p1, now=day(2))
    on_second = _ask(env, "topology", "导集题", kp_id=p2, now=day(1))
    other_course = _ask(env, "math_analysis", "极限题", kp_id=a1, now=day(1))

    ids = [item["question_id"] for item in _plan(env)["items"]]
    assert ids == [early_on_first, late_on_first, on_second, other_course]
    assert [item["index"] for item in _plan(env)["items"]] == [0, 1, 2, 3]
    assert ids == [item["question_id"] for item in _plan(env)["items"]]


def test_non_basic_course_stays_locked_until_first_point_is_done(make_env):
    """非基础课的门＝现成派生位 `derived.done >= 1`：未开课、开课未勾选都算被挡。"""
    env = make_env(TOPOLOGY, ANALYSIS)
    chapter = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    point = _points(env, "topology", chapter, "开集")[0]
    _ask(env, "topology", "开集题", kp_id=point)
    _ask(env, "topology", "课程级题", kp_id=None)

    body = _plan(env)
    assert body["items"] == []
    assert body["total"] == 0
    assert body["gate"] == {
        "courses_total": 2,
        "courses_unlocked": 1,  # math_analysis 是基础课，恒解锁（只是它一道题都没有）
        "questions_total": 2,
        "questions_gated": 2,
        "questions_unsolved": 0,
    }

    _enroll(env, "topology")
    assert _plan(env)["items"] == [], "开课但未勾任何知识点仍是 draft，不放题"

    _done(env, point)
    ids = [item["question_id"] for item in _plan(env)["items"]]
    assert len(ids) == 2
    assert _plan(env)["gate"]["courses_unlocked"] == 2


def test_missing_stage_is_treated_as_non_basic(make_env):
    """保守降级：目录行没有 `stage` ⇒ 按非基础课处理（宁可少出题，不给未学课程出题）。"""
    stageless = {key: value for key, value in TOPOLOGY.items() if key != "stage"}
    env = make_env(stageless)
    chapter = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    point = _points(env, "topology", chapter, "开集")[0]
    _ask(env, "topology", "开集题", kp_id=point)

    assert _plan(env)["items"] == []
    _enroll(env, "topology")
    _done(env, point)
    assert len(_plan(env)["items"]) == 1


def test_chapter_question_needs_one_done_point_in_that_chapter(make_env):
    """§B1 分支 2：题挂 outline（章级）行 ⇒ 该章至少 1 个 point 已勾才入池；别章的勾选不算。"""
    env = make_env(TOPOLOGY)
    chapters = _chapters(env, "topology", "第1章 拓扑空间", "第2章 连续映射")
    ch1, ch2 = chapters["第1章 拓扑空间"], chapters["第2章 连续映射"]
    p1 = _points(env, "topology", ch1, "开集定义")[0]
    p2 = _points(env, "topology", ch2, "连续等价刻画")[0]
    _ask(env, "topology", "第1章习题", kp_id=ch1)
    _ask(env, "topology", "第2章习题", kp_id=ch2)
    _enroll(env, "topology")

    _done(env, p2)
    body = _plan(env)
    assert [item["kp_title"] for item in body["items"]] == ["第2章 连续映射"]
    assert body["gate"]["questions_gated"] == 1

    _done(env, p1)
    assert len(_plan(env)["items"]) == 2


def test_course_level_question_is_admitted_and_ranked_last(make_env):
    """§B1 分支 3：`kp_id` 空的课程级题恒入池（不猜归属），并排在已归属题之后（§B2 档序）。"""
    env = make_env(TOPOLOGY)
    chapter = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    point = _points(env, "topology", chapter, "开集")[0]
    course_level = _ask(env, "topology", "全课程综合题", kp_id=None)
    on_point = _ask(env, "topology", "开集题", kp_id=point)
    _enroll(env, "topology")
    _done(env, point)

    items = _plan(env)["items"]
    assert [item["question_id"] for item in items] == [on_point, course_level]
    assert items[-1]["kp_id"] == ""
    assert items[-1]["kp_title"] == ""
    assert items[0]["kp_title"] == "开集"


def test_plan_drops_retired_rows_and_courses_outside_the_domain(make_env):
    """取池只收在库（非退役）行，且严格按领域 scoped——别域课程的题不进本域计划。"""
    other_domain = {
        "domain_id": "cs",
        "name": "计算机",
        "classic_tracks": [],
        "courses": [{"course_id": "algorithms", "name": "算法", "stage": "基础", "sort_order": 1}],
    }
    env = make_env(
        ANALYSIS,
        domains=[_domains(ANALYSIS)[0], other_domain],
    )
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    keep = _ask(env, "math_analysis", "留下的题", kp_id=point)
    drop = _ask(env, "math_analysis", "退役的题", kp_id=point)
    _ask(env, "algorithms", "别域题", kp_id=None)
    env.practice.patch_question(drop, retired=True)

    body = _plan(env)
    assert [item["question_id"] for item in body["items"]] == [keep]
    assert body["total"] == 1
    assert body["gate"]["courses_total"] == 1
    assert body["gate"]["questions_total"] == 1


def test_plan_total_is_full_pool_and_max_items_truncates_items(make_env):
    """§B2 步 4：`total` 回全池长度、`items` 按 `max_items` 截——不再犯 `limit` 静默截断那条口径。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    for index in range(4):
        _ask(env, "math_analysis", f"第{index}题", kp_id=point)

    body = _plan(env, **{"max_items": 2})
    assert len(body["items"]) == 2
    assert body["total"] == 4
    assert [item["index"] for item in body["items"]] == [0, 1]
    assert _plan(env)["total"] == 4


def test_plan_projection_carries_no_grading_columns(make_env):
    """缝 2：计划投影逐字段显式构造，判分依据三列与产出事实一律不下发（§B4）。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    _ask(
        env,
        "math_analysis",
        "确界原理题",
        kp_id=point,
        expected_answer="完备性",
        explanation="解析正文",
        answer_back="题解正文",
    )

    item = _plan(env)["items"][0]
    assert set(item) == {
        "question_id", "index", "course_id", "course_label", "domain_id", "kp_id", "kp_title",
        "source_book", "page_start", "has_solution", "stem", "kind", "question_type", "options",
    }
    for column in GRADED_COLUMNS:
        assert column not in item
    for internal in ("owner", "stem_hash", "gen_batch", "model_ref", "answer_source", "meta"):
        assert internal not in item


def test_plan_drops_questions_without_solution_text(make_env):
    """显示门（§6）：题解正文或解析任一非空才出列，只有判分依据不算——界面上不该有点不开的题。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    with_back = _ask(env, "math_analysis", "题解行", kp_id=point, answer_back="题解正文")
    with_explanation = _ask(env, "math_analysis", "解析行", kp_id=point,
                            answer_back="", explanation="解析正文")
    card = _ask(env, "math_analysis", "卡正面", kp_id=point, kind="flashcard",
                answer_back="卡背面", answer_source="none", expected_answer="")
    # 这两题只需落库占住计数（被显示门挡掉的样本），题号不进断言，故不接返回值。
    _ask(env, "math_analysis", "只有判分位", kp_id=point, answer_back="")
    _ask(env, "math_analysis", "空行", kp_id=point, answer_back="",
         answer_source="none", expected_answer="")

    body = _plan(env)
    # 同一知识点同秒插入的题按 `question_id` 十六进制随机尾 tie-break，故只断出列集合，不断次序
    assert {item["question_id"] for item in body["items"]} == {with_back, with_explanation, card}
    assert all(item["has_solution"] is True for item in body["items"])
    assert body["total"] == 3
    assert body["gate"]["questions_total"] == 5
    assert body["gate"]["questions_unsolved"] == 2
    assert body["gate"]["questions_gated"] == 0


def test_course_gate_counts_before_the_solution_door(make_env):
    """计数分档次序：课程门先判（被挡的题不重复计成「没解答」），解锁后才过显示门（§6 三类空态的判据依据）。"""
    env = make_env(TOPOLOGY, ANALYSIS)
    chapter = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    point = _points(env, "topology", chapter, "开集")[0]
    _ask(env, "topology", "没解答的未解锁题", kp_id=point, answer_back="")

    gate = _plan(env)["gate"]
    assert gate["questions_total"] == 1
    assert gate["questions_gated"] == 1
    assert gate["questions_unsolved"] == 0


def test_plan_writes_nothing_anywhere(make_env):
    """本轮不触写面：取计划不写 `qe_learning`、不写 `qe_attempt`（随停随进、看完不打卡）。"""
    env = make_env(TOPOLOGY)
    chapter = _chapters(env, "topology", "第1章 拓扑空间")["第1章 拓扑空间"]
    point = _points(env, "topology", chapter, "开集")[0]
    _ask(env, "topology", "开集题", kp_id=point)
    _enroll(env, "topology")
    _done(env, point)

    before_courses = env.learn.list_courses()
    before_rows = env.learn.kp_rows()
    body = _plan(env)
    env.client.get(f"{BASE}/questions/{body['items'][0]['question_id']}/solution")

    assert env.learn.list_courses() == before_courses
    assert env.learn.kp_rows() == before_rows
    assert env.practice.attempts_by_kp("topology") == {}


def test_plan_rejects_unknown_and_missing_domain(make_env):
    env = make_env(ANALYSIS)
    assert env.client.get(f"{BASE}/practice/plan", params={"domain": "no-such"}).status_code == 404
    assert env.client.get(f"{BASE}/practice/plan").status_code == 422
    bad = env.client.get(f"{BASE}/practice/plan", params={"domain": DOMAIN, "max_items": 0})
    assert bad.status_code == 422


def test_plan_degrades_to_503_when_catalog_unreachable(make_env):
    """目录不可达＝两档门的输入面没了 ⇒ 如实 503（前端话术「课程目录暂时不可用」＋重试）。"""
    env = make_env(catalog_error=True)
    resp = env.client.get(f"{BASE}/practice/plan", params={"domain": DOMAIN})
    assert resp.status_code == 503
    assert "课程目录不可达" in resp.json()["detail"]


def test_solution_returns_the_answer_fields_for_one_question(make_env):
    """§B3 端点 2＝唯一白名单式放行点：逐字段显式构造，含判分依据与来源标注。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    question_id = _ask(
        env, "math_analysis", "确界原理题", kp_id=point, answer_back="题解正文",
        explanation="解析正文", expected_answer="完备性", answer_source="sibling_book",
    )

    resp = env.client.get(f"{BASE}/questions/{question_id}/solution")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert set(body) == {
        "question_id", "answer_back", "explanation", "expected_answer", "keywords", "source",
    }
    assert body["question_id"] == question_id
    assert body["answer_back"] == "题解正文"
    assert body["explanation"] == "解析正文"
    assert body["expected_answer"] == "完备性"
    assert body["keywords"] == []
    assert body["source"] == "sibling_book"


def test_solution_404s_when_the_question_has_no_answer_text(make_env):
    """无题解可给＝404（服务端话术保留），同一条题行也不进选题计划（§6 显示门＝同一把尺）。"""
    env = make_env(ANALYSIS)
    chapter = _chapters(env, "math_analysis", "第1章 实数")["第1章 实数"]
    point = _points(env, "math_analysis", chapter, "确界原理")[0]
    question_id = _ask(
        env, "math_analysis", "无解答题", kp_id=point, answer_back="",
        answer_source="none", expected_answer="",
    )

    resp = env.client.get(f"{BASE}/questions/{question_id}/solution")
    assert resp.status_code == 404
    assert "该题暂无解答" in resp.json()["detail"]
    body = _plan(env)
    assert body["items"] == []
    assert body["gate"]["questions_unsolved"] == 1


def test_solution_404s_for_unknown_question_and_leaves_no_trace(make_env):
    env = make_env(ANALYSIS)
    resp = env.client.get(f"{BASE}/questions/q-ffffffffffff/solution")
    assert resp.status_code == 404

    for _ in range(3):
        env.client.get(f"{BASE}/practice/plan", params={"domain": DOMAIN})
    assert env.practice.attempts_by_kp("math_analysis") == {}
    assert env.learn.kp_rows() == {}
