"""课程级知识点合并（REQ-162 W2~W4）契约测试：提案解析、确定性校验、逐条落笔与四端点。

模块职责：守护「标准本骨架＋来源候选 → 模型只出 add/modify/delete → 闭集与身份校验 →
写前快照 → 自动落笔」这条链的边界：模型裁量不越过校验层、`delete` 只并入或置驳回
（R4 不物删）、新增章与其下的点在同一提案内可一口气落笔、重跑不多建行（身份锚收敛）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
隔离铁律：内存主表＋替身模型＋MockTransport 工作区，不写运行数据库、不访问公网。
关联测试：tests/test_learn_knowledge.py（提升腿）、tests/test_learn.py
实现状态：Current
被测代码：backend/qed_engine/services/learn/merge.py、backend/qed_engine/api/learn.py
失效后果：合并梳理把人工确认行改掉、物删知识点或重复建行，标准本判定失真
"""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from qed_engine.api.main import create_app
from qed_engine.clients.axiom_client import AxiomClient
from qed_engine.services.learn import InMemoryKnowledgeStore, InMemoryLearnStore
from qed_engine.services.learn import merge as learn_merge
from qed_engine.services.learn.base import LearnConflict
from qed_engine.services.learn.knowledge import merge_key

STANDARD_BOOK = "mathanalysis-b13"
SOURCE_BOOK = "mathanalysis-b14"
EXERCISE_BOOK = "mathanalysis-b11"
COURSE = "math_analysis"

DEMO_DOMAINS = [
    {
        "domain_id": "math-advanced",
        "name": "数学（高等数学）",
        "classic_tracks": [
            {"kind": "main", "name": "分析学", "summary": "极限与连续"},
        ],
        "courses": [
            {
                "course_id": COURSE,
                "name": "数学分析",
                "track": "分析学",
                "stage": "基础",
                "description": "",
                "prerequisites": [],
                "sort_order": 1,
            }
        ],
    }
]

ROLES = [
    {"book_id": STANDARD_BOOK, "roles": ["textbook"]},
    {"book_id": SOURCE_BOOK, "roles": ["textbook"]},
    {"book_id": EXERCISE_BOOK, "roles": ["exercises"]},
]


@pytest.fixture(autouse=True)
def _mock_startup_probes(monkeypatch):
    """隔离铁律：测试不触真实网络/MySQL（判例 test_learn._mock_startup_probes）。"""
    from qed_engine.api import control as api_control
    from qed_engine.services.llm import call_log as llm_call_log

    monkeypatch.setattr(api_control, "_probe_llm", lambda provider, key, url: (True, ""))
    monkeypatch.setattr(llm_call_log, "ensure_table", lambda settings: None)
    monkeypatch.setattr(llm_call_log, "ensure_comments", lambda settings: None)


def _node(node_id, name, *, depth, parent_id=None, pages=(9, 20), book=SOURCE_BOOK):
    """造一枚梳理侧工作区行（形状照现网 ④ 透传读数）。"""
    start, end = pages
    return {
        "node_id": node_id, "book_id": book, "job_id": "job-1", "node_kind": "outline",
        "parent_id": parent_id, "depth": depth, "order_hint": 1, "name": name,
        "role": "", "type": "", "summary": "", "links": [], "anchors": [],
        "narrative_ref": "", "gen_status": "candidate", "gen_batch": "batch-1",
        "model_ref": "rule:toc", "toc_role": "knowledge", "toc_kind": "", "confirmed": 0,
        "rev": 1, "page_start": start, "page_end": end,
        "created_at": "2026-11-10T00:00:00", "updated_at": "2026-11-10T00:00:00",
    }


# 标准本：1 章 + 1 点；来源本：同物章（写法差命中）＋独占章（带 1 点）
WORKSPACE = {
    SOURCE_BOOK: [
        _node("b14-ch1", "第一章 实数系", depth=1, pages=(9, 19)),
        _node("b14-p1", "确界原理", depth=2, parent_id="b14-ch1", pages=(9, 9)),
        _node("b14-ch2", "第二章 极限论", depth=1, pages=(20, 40)),
        _node("b14-p3", "夹逼定理", depth=2, parent_id="b14-ch2", pages=(21, 23)),
    ],
}


def _seed_standard(store):
    out = store.upsert_outline(
        COURSE,
        STANDARD_BOOK,
        [{"name": "第1章 实数系", "page_start": 9, "page_end": 19, "node_id": "b13-ch1"}],
        domain_id="math-advanced",
        domain_label="数学（高等数学）",
        course_label="数学分析",
    )
    chapter_id = out["ids"][0]
    store.add_point(
        course_id=COURSE,
        name="确界原理",
        parent_kp_id=chapter_id,
        type="concept",
        from_detail_id="b13-p1",
        confirm_state="unconfirmed",
        anchors=[{"kind": "book", "ref_id": STANDARD_BOOK, "page": 9}],
        meta={"merge": {"key": merge_key("确界原理"),
                        "sources": [{"book_id": STANDARD_BOOK, "node_id": "b13-p1"}]}},
    )
    return chapter_id


def _client(monkeypatch, store, *, workspace=None):
    from qed_engine.clients import tracker_client

    monkeypatch.setenv("API_KEY", "")
    monkeypatch.setenv("QED_API_SELECT", "api")
    monkeypatch.setenv("QED_MODEL_SUPERVISOR", "false")
    monkeypatch.setenv("QED_DB_PASSWORD", "")
    monkeypatch.setattr(
        tracker_client.TrackerClient, "list_courses_system", lambda self: DEMO_DOMAINS
    )
    monkeypatch.setattr(
        tracker_client.TrackerClient, "list_books", lambda self, **kw: list(ROLES)
    )
    rows = WORKSPACE if workspace is None else workspace

    def handler(request):
        parts = request.url.path.split("/")
        book_id = parts[parts.index("books") + 1]
        return httpx.Response(
            200, json={"book_id": book_id, "nodes": rows.get(book_id, [])}
        )

    learn_store = InMemoryLearnStore()
    client = TestClient(
        create_app(
            learn_store=learn_store,
            knowledge_store=store,
            axiom_client=AxiomClient(
                base_url="http://axiom.test", transport=httpx.MockTransport(handler)
            ),
        )
    )
    resp = client.post(
        "/api/v1/learn/courses",
        json={
            "course_id": COURSE,
            "resources": [
                {"kind": "book", "ref_id": STANDARD_BOOK, "label": "微积分学教程"},
                {"kind": "book", "ref_id": SOURCE_BOOK, "label": "数学分析原理"},
                {"kind": "book", "ref_id": EXERCISE_BOOK, "label": "习题集"},
            ],
        },
    )
    assert resp.status_code == 200, resp.text
    return client


def _stub_proposal(monkeypatch, ops, *, model_ref="call-merge-1", seen=None):
    def fake(settings, *, standard, groups, unmapped, requirement=None):
        if seen is not None:
            seen.update(standard=standard, groups=groups, unmapped=unmapped)
        return {"ops": list(ops), "model_ref": model_ref}

    monkeypatch.setattr(learn_merge, "propose", fake)


def _add_ops(unmapped):
    """把「来源独占章」按 add 章 + add 点（父级＝新章名）的形状转成模型提案。"""
    ops = []
    for item in unmapped:
        ops.append({
            "op": "add", "scope": "chapter", "name": item["name"],
            "source": {"book_id": item["book_id"], "node_id": item["node_id"],
                       "page_start": 20, "page_end": 40},
        })
        for name in item["points"]:
            ops.append({
                "op": "add", "scope": "point", "parent_kp_id": item["name"],
                "name": name, "type": "concept",
                "source": {"book_id": item["book_id"], "node_id": "b14-p3",
                           "page_start": 21, "page_end": 23},
            })
    return ops


# ---------- 提案解析与模型腿 ----------


def test_parse_ops_tolerates_fence_and_noise_but_requires_ops_array():
    body = {"ops": [{"op": "add", "scope": "chapter", "name": "第2章"}]}
    assert learn_merge.parse_ops(json.dumps(body)) == body["ops"]
    assert learn_merge.parse_ops(f"说明文字\n```json\n{json.dumps(body)}\n```\n") == body["ops"]
    assert learn_merge.parse_ops(f"前缀 {json.dumps(body)} 后缀") == body["ops"]

    for bad in ("", "不是 JSON", '{"items":[]}', "[]", '{"ops": "x"}'):
        with pytest.raises(LearnConflict):
            learn_merge.parse_ops(bad)
    too_many = {"ops": [{"op": "add"}] * (learn_merge.MAX_OPS + 1)}
    with pytest.raises(LearnConflict, match="上限"):
        learn_merge.parse_ops(json.dumps(too_many))


def test_parse_ops_repairs_only_unclosed_tail_braces():
    """真机 call 1387：小模型最后一个 op 少一枚 `}`（尾形 `...0}]}`）→ 补尾仍可用。"""
    broken = (
        '{"ops":[{"op":"add","scope":"chapter","name":"第1章","source":{'
        '"book_id":"b12","node_id":"n1","page_start":0,"page_end":0}}'
        ',{"op":"add","scope":"chapter","name":"第2章","source":{'
        '"book_id":"b12","node_id":"n2","page_start":0,"page_end":0}]}'
    )
    ops = learn_merge.parse_ops(broken)
    assert [op["name"] for op in ops] == ["第1章", "第2章"]

    # 断在字符串中间：不猜内容、不补引号，照旧判无效
    with pytest.raises(LearnConflict):
        learn_merge.parse_ops('{"ops":[{"op":"add","name":"第')
    # 括号都在但缺逗号：补尾救不了，照旧判无效
    with pytest.raises(LearnConflict):
        learn_merge.parse_ops('{"ops":[{"op":"add" "scope":"chapter"}]}')


def test_propose_wraps_gateway_result_and_fails_closed(monkeypatch):
    from qed_engine.services.llm import gateway

    calls = []

    def fake_call(settings, **kw):
        calls.append(kw)
        return {"success": True, "reply": '{"ops": [{"op":"add","scope":"chapter","name":"C"}]}',
                "call_id": "call-1"}

    monkeypatch.setattr(gateway, "call_text", fake_call)
    proposal = learn_merge.propose(object(), standard=[], groups=[], unmapped=[])
    assert proposal["ops"] == [{"op": "add", "scope": "chapter", "name": "C"}]
    assert proposal["model_ref"] == "call-1"
    assert calls[0]["service"] == "learn_kp_merge" and calls[0]["response_format"] == "json"

    monkeypatch.setattr(
        gateway, "call_text", lambda settings, **kw: {"success": False, "error": "上游炸了"}
    )
    with pytest.raises(LearnConflict, match="归并判定没有完成"):
        learn_merge.propose(object(), standard=[], groups=[], unmapped=[])


def test_propose_carries_requirement_into_prompt(monkeypatch):
    """用户要求必须原样进提示词，且只在此轮出现；空要求不出该节。"""
    from qed_engine.services.llm import gateway

    seen = {}

    def fake_call(settings, **kw):
        seen["prompt"] = kw["prompt"]
        return {"success": True, "reply": '{"ops": []}', "call_id": "call-2"}

    monkeypatch.setattr(gateway, "call_text", fake_call)
    learn_merge.propose(object(), standard=[], groups=[], unmapped=[],
                        requirement="先把各章的定理级对象补齐")
    assert "本轮人工要求" in seen["prompt"]
    assert "先把各章的定理级对象补齐" in seen["prompt"]

    learn_merge.propose(object(), standard=[], groups=[], unmapped=[])
    assert "本轮人工要求" not in seen["prompt"]


def test_build_prompt_carries_table_ids_and_marks_sources_unlisted():
    """候选/独占章都在表外：提示词必须标出这一身份，否则模型会拿 afkp 号当 delete 目标。"""
    standard = [{
        "kp_id": "ch-1", "name": "第1章 实数系",
        "points": [{"kp_id": "p-1", "name": "确界原理"}],
    }]
    groups = [{
        "chapter_kp_id": "ch-1", "chapter_name": "第1章 实数系",
        "points": [{"book_id": SOURCE_BOOK, "node_id": "b14-p1", "name": "确界原理",
                    "page_start": 9, "page_end": 9}],
    }]
    unmapped = [{
        "book_id": SOURCE_BOOK, "node_id": "b14-ch2", "name": "第二章 极限论",
        "page_start": 20, "page_end": 40, "points": ["夹逼定理"],
    }]

    prompt = learn_merge.build_prompt(standard, groups, unmapped)

    assert "p-1｜确界原理" in prompt
    assert "b14-p1" in prompt and "p9-9" in prompt
    assert "b14-ch2" in prompt and "p20-40" in prompt
    # 独占章本轮只建章：点名单不进提示词（下一轮才按候选点出）
    assert "夹逼定理" not in prompt
    assert "不在共享表" in prompt


def test_build_prompt_caps_candidate_points_per_round():
    cap = learn_merge.MERGE_PROMPT_POINT_CAP
    points = [
        {"book_id": SOURCE_BOOK, "node_id": f"n-{index:03d}", "name": f"点{index}",
         "page_start": index, "page_end": index}
        for index in range(cap + 5)
    ]
    prompt = learn_merge.build_prompt(
        [], [{"chapter_kp_id": "ch-1", "chapter_name": "第1章", "points": points}], []
    )
    assert f"n-{cap - 1:03d}" in prompt
    assert f"n-{cap:03d}" not in prompt


def test_build_prompt_leads_with_guidance_not_prohibitions():
    """提示词先讲「什么是一份好的梳理」并给正例：论据在偏好，不在禁令数量。"""
    prompt = learn_merge.build_prompt([], [], [])
    assert "什么样的梳理是好梳理" in prompt
    assert "同一个数学对象只出现一次" in prompt
    assert "宁缺毋滥" in prompt
    # 机械契约只留三件：候选表外身份、target 必须在表内、人工确认行不改
    assert "只能 add 或跳过" in prompt
    assert "只能是下表中出现的 kp_id" in prompt
    assert "人工已确认的行不改" in prompt


def test_build_prompt_lists_points_only_for_candidate_chapters():
    """未涉及候选的标准章只给章名与点数：整表点名会让提示词在 9B 上挤掉输出预算。"""
    standard = [
        {"kp_id": "ch-1", "name": "第1章 实数系",
         "points": [{"kp_id": "p-1", "name": "确界原理"}]},
        {"kp_id": "ch-2", "name": "第2章 拓扑",
         "points": [{"kp_id": "p-2", "name": "紧集"}]},
    ]
    groups = [{
        "chapter_kp_id": "ch-1", "chapter_name": "第1章 实数系",
        "points": [{"book_id": SOURCE_BOOK, "node_id": "b14-p1", "name": "确界原理",
                    "page_start": 9, "page_end": 9}],
    }]
    prompt = learn_merge.build_prompt(standard, groups, [])
    assert "p-1｜确界原理" in prompt
    assert "ch-2｜第2章 拓扑" in prompt
    assert "p-2｜紧集" not in prompt


def test_build_prompt_caps_unmapped_chapters_per_round():
    cap = learn_merge.MERGE_PROMPT_CHAPTER_CAP
    unmapped = [
        {"book_id": SOURCE_BOOK, "node_id": f"c-{index:02d}", "name": f"第{index}章",
         "page_start": index, "page_end": index, "points": []}
        for index in range(cap + 3)
    ]
    prompt = learn_merge.build_prompt([], [], unmapped)
    assert f"c-{cap - 1:02d}" in prompt
    assert f"c-{cap:02d}" not in prompt
    assert "其余 3 章留到下一轮" in prompt


# ---------- 确定性校验 ----------


def _rows():
    return [
        {"kp_id": "ch-1", "node_kind": "outline", "name": "第1章 实数系",
         "confirm_state": "unconfirmed"},
        {"kp_id": "p-1", "node_kind": "point", "name": "确界原理",
         "confirm_state": "unconfirmed"},
        {"kp_id": "p-2", "node_kind": "point", "name": "上确界原理",
         "confirm_state": "unconfirmed"},
        {"kp_id": "p-c", "node_kind": "point", "name": "人工确认点",
         "confirm_state": "confirmed"},
        {"kp_id": "p-r", "node_kind": "point", "name": "已驳回点",
         "confirm_state": "rejected"},
    ]


def test_validate_ops_accepts_closed_ops_and_rejects_model_overreach():
    ops = [
        {"op": "modify", "scope": "point", "target_kp_id": "p-1",
         "name": "确界原理", "summary": "新总结", "type": "design"},
        {"op": "delete", "scope": "point", "target_kp_id": "p-2",
         "merge_into_kp_id": "p-1"},
        {"op": "delete", "scope": "point", "target_kp_id": "p-r"},
        {"op": "add", "scope": "chapter", "name": "第二章 极限论"},
        {"op": "add", "scope": "point", "parent_kp_id": "第二章 极限论", "name": "夹逼定理",
         "type": "concept",
         "source": {"book_id": SOURCE_BOOK, "node_id": "b14-p3",
                    "page_start": 21, "page_end": 23}},
        # 拒收面
        {"op": "rename", "scope": "point", "target_kp_id": "p-1"},
        {"op": "modify", "scope": "point", "target_kp_id": "missing", "name": "x"},
        {"op": "modify", "scope": "chapter", "target_kp_id": "p-1", "name": "x"},
        {"op": "modify", "scope": "point", "target_kp_id": "p-c", "name": "x"},
        {"op": "delete", "scope": "point", "target_kp_id": "p-1",
         "merge_into_kp_id": "p-1"},
        {"op": "delete", "scope": "point", "target_kp_id": "p-1",
         "merge_into_kp_id": "ch-1"},
        {"op": "add", "scope": "point", "parent_kp_id": "p-1", "name": "挂在点上"},
        {"op": "add", "scope": "point", "parent_kp_id": "不存在的章", "name": "无主点"},
        {"op": "add", "scope": "point", "parent_kp_id": "ch-1", "name": "错类型",
         "type": "poem"},
        {"op": "modify", "scope": "point", "target_kp_id": "p-1"},
        {"op": "add", "scope": "point", "parent_kp_id": "ch-1"},
    ]
    accepted, rejected = learn_merge.validate_ops(ops, rows=_rows())

    assert [op["op"] for op in accepted] == ["modify", "delete", "noop", "add", "add"]
    assert accepted[0]["fields"] == {"name": "确界原理", "summary": "新总结", "type": "design"}
    assert accepted[1]["merge_into_kp_id"] == "p-1"
    assert accepted[3]["name"] == "第二章 极限论"
    assert accepted[4]["parent_name"] == "第二章 极限论"
    assert accepted[4]["source"] == {
        "book_id": SOURCE_BOOK, "node_id": "b14-p3", "page_start": 21, "page_end": 23
    }
    assert len(rejected) == 11
    assert any("人工已确认" in item["reason"] for item in rejected)


# ---------- 逐条落笔 ----------


def _seeded_store():
    store = InMemoryKnowledgeStore()
    chapter_id = _seed_standard(store)
    upper = store.add_point(
        course_id=COURSE,
        name="上确界原理",
        parent_kp_id=chapter_id,
        type="concept",
        from_detail_id="b14-p2",
        confirm_state="unconfirmed",
        anchors=[{"kind": "book", "ref_id": SOURCE_BOOK, "page": 12}],
        meta={"merge": {"key": merge_key("上确界原理"),
                        "sources": [{"book_id": SOURCE_BOOK, "node_id": "b14-p2"}]}},
    )
    return store, chapter_id, upper["kp_id"]


def test_apply_ops_adds_modifies_and_merges_without_physical_delete():
    store, chapter_id, upper_id = _seeded_store()
    before = set(store.points)
    ops = [
        {"op": "modify", "scope": "point", "target_kp_id": None,
         "fields": {"summary": "修订后的总结", "type": "design"}},
        {"op": "delete", "scope": "point", "target_kp_id": upper_id,
         "merge_into_kp_id": None},
        {"op": "add", "scope": "chapter", "name": "第二章 极限论",
         "source": {"book_id": SOURCE_BOOK, "node_id": "b14-ch2",
                    "page_start": 20, "page_end": 40}},
        {"op": "add", "scope": "point", "parent_kp_id": "", "parent_name": "第二章 极限论",
         "name": "夹逼定理", "type": "concept", "summary": "",
         "source": {"book_id": SOURCE_BOOK, "node_id": "b14-p3",
                    "page_start": 21, "page_end": 23}},
    ]
    lower_id = next(
        kp for kp, row in store.points.items()
        if row["node_kind"] == "point" and row["name"] == "确界原理"
    )
    ops[0]["target_kp_id"] = lower_id
    ops[1]["merge_into_kp_id"] = lower_id

    result = learn_merge.apply_ops(
        store, ops, course_id=COURSE, coords={"course_label": "数学分析"},
        standard_book_id=STANDARD_BOOK,
    )

    assert result["points"] == {"added": 1, "modified": 1, "merged": 1,
                                "rejected": 0, "noop": 0}
    assert result["chapters"]["added"] == 1
    # 不物删：原行仍在，来源行只置机器隐藏位、不写人工驳回位（ADR 0027），并留并入痕迹
    assert before <= set(store.points)
    merged = store.get_point(upper_id)
    assert merged["confirm_state"] == "unconfirmed"
    assert merged["hidden"] == 1
    assert merged["meta"]["merge"]["merged_into"] == lower_id
    assert merged["meta"]["merge"]["prev_state"] == "unconfirmed"

    target = store.get_point(lower_id)
    assert target["summary"] == "修订后的总结" and target["type"] == "design"
    assert "上确界原理" in target["aliases"]
    assert {anchor["ref_id"] for anchor in target["anchors"]} == {STANDARD_BOOK, SOURCE_BOOK}
    assert {"book_id": SOURCE_BOOK, "node_id": "b14-p2"} in target["meta"]["merge"]["sources"]

    new_chapter = next(
        row for row in store.points.values()
        if row["node_kind"] == "outline" and row["name"] == "第二章 极限论"
    )
    assert new_chapter["book_ref"] is None
    assert new_chapter["meta"]["merge"]["standard_book_id"] == STANDARD_BOOK
    new_point = next(
        row for row in store.points.values()
        if row["node_kind"] == "point" and row["name"] == "夹逼定理"
    )
    assert new_point["parent_kp_id"] == new_chapter["kp_id"]
    assert new_point["from_detail_id"] == "b14-p3"
    assert new_point["meta"]["merge"]["key"] == merge_key("夹逼定理")
    assert new_point["confirm_state"] == "unconfirmed"
    # 一套骨架：落笔后同父 merge_key 唯一（含本章层与点层）
    live = [
        row for row in store.points.values()
        if row.get("course_id") == COURSE and row.get("confirm_state") != "rejected"
    ]
    assert len(live) == len({(row.get("parent_kp_id"), merge_key(row["name"])) for row in live})


def test_merge_delete_uses_hidden_bit_and_human_patch_restores_visibility():
    """demo 门：机器 delete 只置 hidden，不改 confirm_state；人工 PATCH 清 hidden 恢复可见（REQ-200）。"""
    store, chapter_id, upper_id = _seeded_store()
    lower_id = next(
        kp for kp, row in store.points.items()
        if row["node_kind"] == "point" and row["name"] == "确界原理"
    )
    learn_merge.apply_ops(
        store,
        [{"op": "delete", "scope": "point", "target_kp_id": upper_id,
          "merge_into_kp_id": lower_id}],
        course_id=COURSE, coords={"course_label": "数学分析"},
        standard_book_id=STANDARD_BOOK,
    )
    merged = store.get_point(upper_id)
    assert merged["confirm_state"] == "unconfirmed", "机器不得写 rejected（ADR 0027）"
    assert merged["hidden"] == 1
    hidden_ids = [row["kp_id"] for row in store.list_points(
        course_id=COURSE, kind="point", exclude_rejected=True)[0]]
    assert upper_id not in hidden_ids

    restored = store.patch_point(upper_id, confirm_state="confirmed")
    assert restored["hidden"] == 0
    visible_ids = [row["kp_id"] for row in store.list_points(
        course_id=COURSE, kind="point", exclude_rejected=True)[0]]
    assert upper_id in visible_ids


def test_apply_ops_isolates_single_operator_failure():
    store, _chapter_id, _upper_id = _seeded_store()
    ops = [
        {"op": "add", "scope": "point", "parent_kp_id": "缺失的父级",
         "name": "孤儿点", "source": {}},
        {"op": "add", "scope": "chapter", "name": "第二章 极限论",
         "source": {"book_id": SOURCE_BOOK, "node_id": "b14-ch2",
                    "page_start": 20, "page_end": 40}},
    ]
    result = learn_merge.apply_ops(
        store, ops, course_id=COURSE, coords={}, standard_book_id=STANDARD_BOOK,
    )
    assert result["chapters"]["added"] == 1
    assert result["points"]["added"] == 0
    failed = [entry for entry in result["applied"] if not entry["ok"]]
    assert len(failed) == 1 and "父级知识点不存在" in failed[0]["reason"]


# ---------- 端点 ----------


def test_merge_overview_reports_standard_and_counts(monkeypatch):
    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)

    body = client.get(f"/api/v1/learn/courses/{COURSE}/merge").json()
    assert body["standard_book_id"] == STANDARD_BOOK
    assert body["chapters"] == 1 and body["points"] == 1
    assert body["ready"] is True
    books = {item["book_ref"]: item for item in body["books"]}
    assert set(books) == {STANDARD_BOOK, SOURCE_BOOK, EXERCISE_BOOK}
    assert books[STANDARD_BOOK]["textbook"] is True
    assert books[EXERCISE_BOOK]["textbook"] is False
    assert books[STANDARD_BOOK]["label"] == "微积分学教程"


def test_merge_standard_requires_course_textbook_and_persists(monkeypatch):
    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    url = f"/api/v1/learn/courses/{COURSE}/merge/standard"

    assert client.put(url, json={"book_ref": EXERCISE_BOOK}).status_code == 422
    assert client.put(url, json={"book_ref": "mathanalysis-b99"}).status_code == 404

    body = client.put(url, json={"book_ref": SOURCE_BOOK}).json()
    assert body == {"standard_book_id": SOURCE_BOOK, "rows_updated": 1, "persisted": True}
    outline = store.list_outline(COURSE)
    assert outline[0]["meta"]["merge"]["standard_book_id"] == SOURCE_BOOK
    assert client.get(f"/api/v1/learn/courses/{COURSE}/merge").json()[
        "standard_book_id"
    ] == SOURCE_BOOK


def test_merge_proposal_reads_evidence_and_writes_nothing(monkeypatch):
    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    seen = {}

    def fake(settings, *, standard, groups, unmapped, requirement=None):
        seen.update(standard=standard, groups=groups, unmapped=unmapped)
        return {"ops": _add_ops(unmapped), "model_ref": "call-merge-1"}

    monkeypatch.setattr(learn_merge, "propose", fake)
    before = set(store.points)

    body = client.get(
        f"/api/v1/learn/courses/{COURSE}/merge/proposal",
        params={"standard": STANDARD_BOOK},
    ).json()
    assert body["standard_book_id"] == STANDARD_BOOK
    assert body["llm_called"] is True and body["model_ref"] == "call-merge-1"
    assert body["rejected"] == []
    assert [op["scope"] for op in body["ops"]] == ["chapter", "point"]
    assert body["ops"][1]["parent_name"] == "第二章 极限论"
    sources = {item["book_id"]: item for item in body["sources"]}
    assert sources[SOURCE_BOOK] == {"book_id": SOURCE_BOOK, "ok": True, "status": 200,
                                    "candidates": 0, "unmapped_chapters": 1}
    # 标准本自身不进来源候选；同物章按 merge_key 命中（写法差不算独占）
    assert [item["name"] for item in seen["unmapped"]] == ["第二章 极限论"]
    assert seen["groups"] == []
    assert seen["standard"][0]["name"] == "第1章 实数系"
    assert set(store.points) == before


def test_merge_proposal_filters_out_of_scope_model_ops(monkeypatch):
    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    _stub_proposal(monkeypatch, [
        {"op": "delete", "scope": "point", "target_kp_id": "不存在"},
        {"op": "hack", "scope": "point"},
    ])

    body = client.get(
        f"/api/v1/learn/courses/{COURSE}/merge/proposal",
        params={"standard": STANDARD_BOOK},
    ).json()
    assert body["ops"] == []
    assert len(body["rejected"]) == 2


def test_merge_apply_carries_requirement_and_rejects_overlong(monkeypatch, tmp_path):
    from qed_engine.api import learn as learn_api

    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    seen = []

    def fake(settings, *, standard, groups, unmapped, requirement=None):
        seen.append(requirement)
        return {"ops": [], "model_ref": "call-req"}

    monkeypatch.setattr(learn_merge, "propose", fake)
    monkeypatch.setattr(learn_api, "_merge_snapshot_path", lambda: tmp_path / "b.json")
    url = f"/api/v1/learn/courses/{COURSE}/merge/apply"

    body = client.post(
        url, json={"standard_book_id": STANDARD_BOOK,
                   "requirement": "先把定理级对象补齐"}
    ).json()
    assert body["proposal"]["model_ref"] == "call-req"
    assert seen[-1] == "先把定理级对象补齐"

    client.post(url, json={"standard_book_id": STANDARD_BOOK, "requirement": "   "})
    assert seen[-1] is None
    assert client.post(
        url, json={"standard_book_id": STANDARD_BOOK, "requirement": "x" * 801}
    ).status_code == 422


def test_merge_apply_snapshots_autowrites_and_is_rerun_idempotent(monkeypatch, tmp_path):
    from qed_engine.api import learn as learn_api

    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    calls = []

    def fake(settings, *, standard, groups, unmapped, requirement=None):
        calls.append(unmapped)
        return {"ops": _add_ops(unmapped), "model_ref": f"call-{len(calls)}"}

    monkeypatch.setattr(learn_merge, "propose", fake)
    snapshot_path = tmp_path / "req162_kp_backup.json"
    monkeypatch.setattr(learn_api, "_merge_snapshot_path", lambda: snapshot_path)
    url = f"/api/v1/learn/courses/{COURSE}/merge/apply"
    rows_before = len(store.points)

    body = client.post(url, json={"standard_book_id": STANDARD_BOOK}).json()
    assert body["standard_book_id"] == STANDARD_BOOK
    assert body["standard_rows_updated"] == 1
    assert body["snapshot"]["rows"] == rows_before
    assert len(json.loads(snapshot_path.read_text(encoding="utf-8"))) == rows_before
    assert body["proposal"]["llm_called"] is True
    assert body["result"]["chapters"]["added"] == 1
    assert body["result"]["points"]["added"] == 1

    new_point = next(
        row for row in store.points.values()
        if row["node_kind"] == "point" and row["name"] == "夹逼定理"
    )
    new_chapter = next(
        row for row in store.points.values()
        if row["node_kind"] == "outline" and row["name"] == "第二章 极限论"
    )
    assert new_point["parent_kp_id"] == new_chapter["kp_id"]

    again = client.post(url, json={"standard_book_id": STANDARD_BOOK}).json()
    assert again["proposal"]["llm_called"] is False
    assert again["result"]["chapters"]["added"] == 0
    assert again["result"]["points"]["added"] == 0
    assert len(store.points) == rows_before + 2
    assert len(calls) == 1


def test_merge_apply_refuses_while_another_run_in_flight(monkeypatch):
    from qed_engine.api import learn as learn_api

    store = InMemoryKnowledgeStore()
    _seed_standard(store)
    client = _client(monkeypatch, store)
    calls = []

    def fake(settings, *, standard, groups, unmapped, requirement=None):
        calls.append(1)
        return {"ops": [], "model_ref": ""}

    monkeypatch.setattr(learn_merge, "propose", fake)
    rows_before = len(store.points)
    assert learn_api._MERGE_APPLY_LOCK.acquire(blocking=False)
    try:
        resp = client.post(
            f"/api/v1/learn/courses/{COURSE}/merge/apply",
            json={"standard_book_id": STANDARD_BOOK},
        )
    finally:
        learn_api._MERGE_APPLY_LOCK.release()
    assert resp.status_code == 409
    assert calls == []
    assert len(store.points) == rows_before
