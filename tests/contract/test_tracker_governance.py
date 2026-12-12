"""
模块职责：验证任务 ID、活跃计划镜像、收口纪律（状态枚举·成功标准列·文档锚·节归属）和关闭证据、总体阶段快照边界保持一致。
设计关联（DesignRef）：docs/standards/task-lifecycle.md
实现状态：Current
被测代码：docs/trackers、docs/plans
守护面：计划与任务治理
失效后果：任务 ID、计划镜像或总体阶段快照漂移，终态行滞留 todo、执行进展混进成功标准列、无锚行与已关闭轮次残留节无人发现，任务状态失真
"""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACKERS = ROOT / "docs" / "trackers"
PLANS = ROOT / "docs" / "plans"
TASK_ID = re.compile(r"[A-Z][A-Z0-9]*-[A-Z0-9]{3}(?:-[A-Z][A-Z0-9]*)?")
# 任务描述列计划链接（ADR 0038 一任务一行一壳）：链接后允许「——」追加一句话任务定义/
# 目标效果（不得含方括号与竖线），链接与描述均不改变标题/状态镜像校验口径。
PLAN_LINK = re.compile(
    r"^\[(?P<title>[^]]+)]\(\.\./plans/(?P<path>[^)]+\.md)\)(?:\s*——\s*(?P<note>[^|\[\]]*))?$"
)
ACTIVE_STATUSES = {"Accepted", "In Progress", "Blocked"}
PLAN_STATUS_TO_TODO = {
    "Accepted": "待开始",
    "In Progress": "进行中",
    "Blocked": "Blocked",
}
TODO_OPEN_STATUSES = {"待开始", "进行中", "待验收", "Blocked"}
TODO_COLUMNS = ("ID", "类别", "优先级", "状态", "任务描述", "成功标准")
TASK_CATEGORIES = {"核心任务", "普通任务", "长期任务", "修复任务", "跨项目支持任务"}
PRIMARY_SECTIONS = (
    "前端 UI 显示轮",
    "管理台控制&模型优化轮",
    "QED-Tracker 持续优化轮",
    "Axiom-Flow 持续优化轮",
)
ORDINARY_SECTION = "普通任务轮"
LONGTERM_SECTION = "长期任务"
LONGTERM_TASK_IDS = {"REQ-062", "REQ-050", "REQ-100"}
ORDINARY_CATEGORIES = {"普通任务", "修复任务", "跨项目支持任务"}
PARENT_CATEGORIES = {"核心任务", "长期任务"}
EXECUTION_STATUSES = {"进行中", "待验收"}
MAX_CONCURRENT_TASKS = 5
ARCH_MIGRATION = {
    "ARCH-043": None,
    "ARCH-043-LEARN": "FEAT-001",
    "ARCH-043-ADMIN": "FEAT-002",
    "ARCH-042": None,
    "ARCH-028": "FEAT-003",
    "ARCH-042-CAP": "FEAT-004",
    "ARCH-035": None,
    "ARCH-044": None,
    "ARCH-044-IMPORT": "FEAT-005",
    "ARCH-025": None,
    "ARCH-025-L1": "FEAT-006",
    "ARCH-025-L3": "FEAT-007",
}
FEATURE_TO_REQ_MIGRATION = {
    "FEAT-001": "REQ-192",
    "FEAT-002": "REQ-193",
    "FEAT-003": "REQ-194",
    "FEAT-004": "REQ-195",
    "FEAT-005": "REQ-196",
    "FEAT-006": "REQ-197",
    "FEAT-007": "REQ-198",
}
SUCCESS_CRITERIA_BASELINE = {
    # 冻结基线：任务改名/身份迁移只改身份，S 列必须逐字一致。
    # 例外＝用户明确裁决改判任务范围。在册例外：
    # REQ-195（2026-12-03 用户裁决把核心任务重写为「检索/梳理/翻译/解析四能力管理」）——
    # 原 S3「可信检索、翻译或分析至少一条真实流程」拆为新 S3（四路各有承载与成文契约）+
    # 新 S4（检索与翻译两路各一条真实流程），原 S4 demo 门顺延为 S5；裁决记录见承载壳
    # docs/plans/2026-11-25-v11-management-console-model-round.md「过程与证据」节。
    # REQ-176（2026-12-11 用户裁决只评估 Qwen4-35B-A3B 单模型并基于该模型优化）——
    # S2「两模型逐项」改为「Qwen4 逐项」（GSQ IQ3_S 与 9B Q8 已按 2026-12-05 选型裁决退役）；
    # 裁决记录见承载壳 docs/plans/2026-11-17-experiment-tracker-prompts-and-retrieval.md
    # 「过程与证据」节。
    "REQ-192": "41b0ef7f7fda68b0d7667b3e4d48cdf70bb29fc91dae6d8d184656fb1851aad4",
    "REQ-193": "553d9539a2c075c4bd03317e51a43955d370467c1f58063577f97478980f019e",
    "REQ-194": "220d5d51ba59a9bc1f6fad6adb5f3f743c19aa5b94edffda2089fb6c7e1cdf92",
    "REQ-195": "5e5390f5fcbb5fec4119bda90e7ba4afdd738bd1e3584cab8947210ba88c49cd",
    "REQ-196": "c62d8a6ff26ca7430204125bd7223c89c987a5dd07cd5729ded7832ee2dab1bf",
    "REQ-190": "1bd9da7af82e8384e8702f5e2982872ea8274c979b5abb23c18b73758baa7b2c",
    "REQ-197": "399a6b74d82a3465a3c1a74bd407ac21896d329c4a0b0d8bee17131d42beb3b3",
    "REQ-198": "e915f0391933ed8873604d7f0a76353420e3205f85486b532d4e75aadc24ae7d",
    "REQ-180": "2e8bf9714e02ebac78fdfa1bc4fdbee68a9a83d99618198db30106e17680b210",
    "REQ-181": "36c88e1d33432b486c2ec4068ba6e9fbdaa5138f61f1a61a6d048b8ad72724c8",
    "REQ-174": "a4eeb32c2869066664c088350ba4eeb77e322352a9160658a57ad4e1192ab80e",
    "REQ-175": "3735c47a501f183e794baca1014927de8455dfa70dc65d0ad7dd853b20be8ae7",
    "REQ-176": "6ff55940d644191d5ecc46f3c741c56e3a0d1cb5872e0b111299a1bf0e79ce71",
    "REQ-183": "cf3cc309ec8c3e2d06221148fbd345562028b70af68a5c569295b795554ceced",
    "REQ-184": "2d8cb4a2ce325603f978586b4aaea6684f1371b0a4d9847e55fe90c575a0f57b",
    "REQ-191": "ff400b4d60d538970324a5131e347d858b9bb63a0a6c2b2ec932824cf0dcadf2",
    "REQ-182": "ccce23534c871bf39234ae2018a752b3ee771f5c60e53ae6ca4e594fc9bd5eec",
    "REQ-046": "7a42743f49c216e0bf21e63ad3a3aa119fd0f6e71d30e4e7f7c7bdf1df46f8c5",
    "REQ-062": "e3fb29ff158a6b3d0e13b3a6963b0c1e62814a1e5e3f4f2593f860fd2870a6ac",
    "REQ-050": "837141b320dac02b83d1bb63d92bfc380b1acafca1a82c8b0f5e68023e21d2ea",
    "REQ-100": "662dfa46225d147929d996213bd30ee1b0cf5e5600d00d9f3a1015221f4c0a13",
}
SUCCESS_CRITERIA_MAX_CHARS = 400
SUCCESS_CRITERIA_FIRST_ITEM = re.compile(r"S1(?![0-9])")
PROCESS_NARRATIVE = re.compile(
    r"已(?:收口|实施|修复|完成|关闭|落地|达成)|\d{4}-\d{2}-\d{2}|待提交"
)
LONGTERM_MARKER = "长期滚动：无终态"
DOC_LINK = re.compile(r"\]\(([^)\s]+\.md)\)")
TODO_HEADER = f"| {' | '.join(TODO_COLUMNS)} |"
ROUND_HEADING_MAX_CHARS = 64
ROUND_HEADING_FORBIDDEN = ("——", "；")
TASK_DESC_MAX_CHARS = 500
PARENT_ANCHOR = re.compile(r"父任务：([A-Z][A-Z0-9]*-[A-Z0-9]{3}(?:-[A-Z][A-Z0-9]*)?)")


def _table(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    header = f"| {' | '.join(columns)} |"
    start = lines.index(header)
    rows = []
    for line in lines[start + 2 :]:
        stripped = line.strip()
        # 分节标题（### 主线分组 / #### 块级子分组）、空行、重复表头与分隔行（每分节独立
        # 表格）不是任务行，跳过；startswith("###") 同时覆盖 ### 与 #### 两级分节
        if not line.startswith("|"):
            if line.startswith("###") or not stripped:
                continue
            break
        if stripped == header or stripped.startswith("| ---"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        assert len(cells) == len(columns), line
        rows.append(dict(zip(columns, cells, strict=True)))
    return rows


def _field(content: str, name: str) -> str:
    matches = re.findall(rf"^{re.escape(name)}：(.*)$", content, re.MULTILINE)
    assert len(matches) == 1, f"{name} 必须恰好出现一次"
    return matches[0].strip()


def _doc_tables(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    """跨分节扫描同表头的全部表格行：分节标题、空行与**正文段落只作表格分隔**，不作终止。

    ADR 0038 L1 把轮次叙述从 `### ` 标题挪到标题与表头之间的备注段，`_table` 的「首个非表格行
    即终止」口径会从此截断后续分节，故 todo 的行集合改用本扫描器。
    """
    return _doc_tables_lines(path.read_text(encoding="utf-8").splitlines(), columns, strict=True)


def _todo_sections() -> list[tuple[str, str, list[dict[str, str]]]]:
    """按 `### ` 切节，返回 `(节标题, 节下备注段, 该节任务行)`；`#`／`##` 级标题不开节。

    备注段＝标题与任务表头之间的非空正文（分层声明与轮次叙述的落点，ADR 0038 L1／L2）。
    """
    sections: list[tuple[str, list[str]]] = []
    heading = ""
    bucket: list[str] = []
    for line in (TRACKERS / "todo.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            if heading:
                sections.append((heading, bucket))
            heading, bucket = line.removeprefix("### ").strip(), []
            continue
        if line.startswith("####"):
            # 块级子分组（ADR 0038「分节标题与承载」）只是节内导航，不切断本节的行集合
            bucket.append(line)
            continue
        if line.startswith("#"):
            if heading:
                sections.append((heading, bucket))
            heading, bucket = "", []
            continue
        if heading:
            bucket.append(line)
    if heading:
        sections.append((heading, bucket))
    out: list[tuple[str, str, list[dict[str, str]]]] = []
    for title, bucket in sections:
        headers = [index for index, line in enumerate(bucket) if line.strip() == TODO_HEADER]
        note = "\n".join(bucket[: headers[0]] if headers else bucket).strip()
        out.append((title, note, _doc_tables_lines(bucket, TODO_COLUMNS)))
    return out


def _doc_tables_lines(
    lines: list[str], columns: tuple[str, ...], *, strict: bool = False
) -> list[dict[str, str]]:
    header = f"| {' | '.join(columns)} |"
    rows: list[dict[str, str]] = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped == header:
            in_table = True
            continue
        if stripped.startswith("| ---"):
            continue
        if stripped.startswith("#") or not stripped.startswith("|"):
            in_table = False
            continue
        if not in_table:
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != len(columns):
            assert not strict, line
            continue
        rows.append(dict(zip(columns, cells, strict=True)))
    return rows


def _todo_rows() -> list[dict[str, str]]:
    return _doc_tables(TRACKERS / "todo.md", TODO_COLUMNS)


def test_tracker_directory_has_exact_governed_files_and_index_links():
    names = {path.name for path in TRACKERS.glob("*.md")}
    assert names == {"index.md", "todo.md", "completed.md", "project-status.md"}
    index = (TRACKERS / "index.md").read_text(encoding="utf-8")
    for filename in ("todo.md", "completed.md", "project-status.md"):
        assert f"]({filename})" in index
    assert "roadmap.md" not in index


def test_completed_log_rows_reference_closed_tasks():
    completed = TRACKERS / "completed.md"
    if not completed.exists():
        return
    rows = _table(completed, ("ID", "类型", "任务", "关闭结果", "证据"))
    assert rows
    ids = [row["ID"] for row in rows]
    assert all(TASK_ID.fullmatch(task_id) for task_id in ids)
    assert len(ids) == len(set(ids))
    assert all(row["关闭结果"] in {"Achieved", "Rejected", "Partial", "Not Applicable"} for row in rows)
    assert all(all(row.values()) for row in rows)


def test_task_ids_are_stable_unique_and_rows_are_complete():
    todo = _todo_rows()
    ids = [row["ID"] for row in todo]

    assert ids
    assert all(TASK_ID.fullmatch(task_id) for task_id in ids)
    assert len(ids) == len(set(ids))
    assert all(all(row.values()) for row in todo)


def test_task_categories_follow_functional_enum():
    """ADR 0036：任务类别固定为五类；没有在途修复行不构成枚举缺项。"""
    assert TASK_CATEGORIES == {"核心任务", "普通任务", "长期任务", "修复任务", "跨项目支持任务"}
    rows = _todo_rows()
    categories = {row["类别"] for row in rows}
    assert categories <= TASK_CATEGORIES
    assert not any(row["ID"].startswith(("ARCH-", "FEAT-")) for row in rows)
    for row in rows:
        expected_prefix = "DEFECT-" if row["类别"] == "修复任务" else "REQ-"
        assert row["ID"].startswith(expected_prefix), (
            f"{row['ID']} 的 {row['类别']} 应使用 {expected_prefix} 编号"
        )


def test_current_task_rename_preserves_success_criteria_hashes():
    """ADR 0036 迁移只改身份；仍活跃任务的 S 列必须与冻结基线逐字一致。"""
    rows = {row["ID"]: row for row in _todo_rows()}
    active_baseline = rows.keys() & SUCCESS_CRITERIA_BASELINE.keys()
    expected_by_hash = {digest: task_id for task_id, digest in SUCCESS_CRITERIA_BASELINE.items()}
    wrong_identity = {}
    mismatches = {}
    for task_id, row in rows.items():
        digest = hashlib.sha256(row["成功标准"].encode("utf-8")).hexdigest()
        if digest in expected_by_hash and task_id != expected_by_hash[digest]:
            wrong_identity[task_id] = expected_by_hash[digest]
        if task_id in active_baseline and digest != SUCCESS_CRITERIA_BASELINE[task_id]:
            mismatches[task_id] = digest
    assert not wrong_identity, f"任务改名改变了任务身份: {wrong_identity}"
    assert not mismatches, f"任务改名改写了成功标准: {mismatches}"


def test_todo_plan_rows_exactly_mirror_active_plan_bodies():
    standing = {"ai-agent-knowledge-inbox.md", "design-bugfix-log.md"}
    # 长期探索/调优记录（非一次性计划，定位声明见文档头部）：REQ-174 Qwen4 调优
    # （2026-12-05 用户裁决，挂 REQ-194 承载）。豁免 todo 镜像，仍受 plan 治理校验
    # （test_plan_governance 按命名规则仍会校验其元数据与 section）。
    standing.add("2026-12-05-qwen4-deployment-tuning.md")
    plan_rows = {}
    for row in _todo_rows():
        link = PLAN_LINK.fullmatch(row["任务描述"])
        if not link or link.group("path") in standing:
            continue
        assert link.group("path") not in plan_rows
        plan_rows[link.group("path")] = (row, link.group("title"))

    plan_files = {
        path.name: path
        for path in PLANS.glob("*.md")
        if path.name != "index.md" and path.name not in standing
    }
    assert set(plan_rows) == set(plan_files)
    for filename, path in plan_files.items():
        content = path.read_text(encoding="utf-8")
        row, linked_title = plan_rows[filename]
        assert linked_title == content.splitlines()[0].removeprefix("# ")
        plan_status = _field(content, "状态")
        expected_todo_status = PLAN_STATUS_TO_TODO[plan_status]
        assert row["状态"] == expected_todo_status or (
            row["状态"] == "待验收" and plan_status == "In Progress"
        )
        tracker = _field(content, "关联 Tracker")
        assert "docs/trackers/todo.md" in tracker
        assert row["ID"] in tracker


def _assert_slim_project_status(content: str) -> None:
    assert len(content.splitlines()) <= 40
    assert not TASK_ID.search(content)
    assert not any(line.lstrip().startswith("|") for line in content.splitlines())
    assert not re.search(r"\b89(?:00|01|02|03)\b", content)
    for forbidden in ("| 服务 |", "| ID |", "执行槽", "历史进展", "路线图"):
        assert forbidden not in content
    for heading in ("## 用途", "## 当前阶段", "## 阅读入口", "## 维护规则"):
        assert heading in content
    for filename in ("todo.md", "completed.md", "../goals/index.md"):
        assert f"]({filename})" in content


def test_project_status_is_a_slim_overall_phase_entry():
    content = (TRACKERS / "project-status.md").read_text(encoding="utf-8")
    _assert_slim_project_status(content)
    assert not (TRACKERS / "roadmap.md").exists()


def test_project_status_guard_rejects_tables_and_service_details():
    content = (TRACKERS / "project-status.md").read_text(encoding="utf-8")

    def rejects(sample: str) -> bool:
        try:
            _assert_slim_project_status(sample)
        except AssertionError:
            return True
        return False

    assert rejects(content.replace("## 当前阶段", "| 模块 | 说明 |\n| --- | --- |\n| 8900 | 服务明细 |"))
    assert rejects(content + "\n8900 服务当前状态：已运行。\n")
    assert rejects(content.replace("## 阅读入口", "## 其他"))


def test_todo_status_column_uses_open_status_enum_only():
    """G1（ADR 0038）：状态列只允许进行中态；终态词必须移出 todo 写入 completed.md。"""
    for row in _todo_rows():
        assert row["状态"] in TODO_OPEN_STATUSES, (
            f"{row['ID']} 状态列 {row['状态']!r} 不在进行中态枚举 "
            f"{sorted(TODO_OPEN_STATUSES)}——已达终态请写 completed.md 并从 todo 移除该行"
        )


def test_todo_success_criteria_column_is_fixed_and_bounded():
    """G2（ADR 0038 上限 + ADR 0023 验收判据列）：成功标准列必须 S 编号条目化、不承载执行进展、
    长度受限——固定判据写在行里，逐日证据与下一条件写进 plans/ 壳的「过程与证据」节。"""
    rows = _todo_rows()
    unnumbered = [row["ID"] for row in rows
                  if not SUCCESS_CRITERIA_FIRST_ITEM.search(row["成功标准"])]
    narrated = [row["ID"] for row in rows if PROCESS_NARRATIVE.search(row["成功标准"])]
    oversized = [(row["ID"], len(row["成功标准"])) for row in rows
                 if len(row["成功标准"]) > SUCCESS_CRITERIA_MAX_CHARS]
    assert not unnumbered, (
        f"成功标准列未以 S1 起始编号条目化的行 {unnumbered}——验收判据须逐条可对照（ADR 0023）"
    )
    assert not narrated, (
        f"成功标准列写进了执行进展或日期戳的行 {narrated}——进展与证据落 plans/ 壳"
        "「过程与证据」节，行内判据立项后不改写（ADR 0023）"
    )
    assert not oversized, (
        f"成功标准列超过 {SUCCESS_CRITERIA_MAX_CHARS} 字符的行 {oversized}——"
        "判据写不短说明范围没定清，拆行或落壳"
    )


def test_success_criteria_progress_detector_flags_narrative_not_criteria():
    """探测器自证：验收判据文本放行，把进展或日期写进判据列的文本必红。"""
    assert not PROCESS_NARRATIVE.search("S1 重启后按 session_id 取回会话；S2 契约全绿")
    for narrative in ("S1 已实施（2026-09-30）", "S1 待提交后补登 hash", "S1 已收口"):
        assert PROCESS_NARRATIVE.search(narrative), narrative
    assert SUCCESS_CRITERIA_FIRST_ITEM.search("S1 首条判据")
    assert not SUCCESS_CRITERIA_FIRST_ITEM.search("S10 第十条判据")
    assert not SUCCESS_CRITERIA_FIRST_ITEM.search("见壳 S2 起的判据清单")


def test_longterm_rolling_shells_are_mirrored_only_by_longterm_tasks():
    """ADR 0036：只有长期任务节的三行可声明无终态，类别直接写长期任务。"""
    for row in _todo_rows():
        link = PLAN_LINK.fullmatch(row["任务描述"])
        if not link:
            continue
        path = PLANS / link.group("path")
        if not path.exists():
            continue
        metadata = path.read_text(encoding="utf-8").split("\n## ", 1)[0]
        if LONGTERM_MARKER in metadata:
            assert row["ID"] in LONGTERM_TASK_IDS and row["类别"] == "长期任务", (
                f"{row['ID']} 声明无终态但不是长期任务节的长期任务"
            )


def test_todo_task_rows_carry_a_document_anchor():
    """G5（ADR 0038）：每行任务描述列必须链接一个仓库内文档（活跃壳或其他 docs 文档）——
    过程、边界与细节留在被链文档，todo 不承载叙述。链接文件必须存在。"""
    offenders = []
    dead_links = []
    for row in _todo_rows():
        hrefs = DOC_LINK.findall(row["任务描述"])
        if not hrefs:
            offenders.append(row["ID"])
        for href in hrefs:
            target = (TRACKERS / href).resolve()
            if not target.exists():
                dead_links.append((row["ID"], href))
    assert not offenders, (
        f"任务描述列无任何文档锚的行 {offenders}——按 ADR 0038 每行须链接承载它的"
        " plans/ 壳或其他事实源文档（缺陷/待开始条目可链父任务壳的登记表条目）"
    )
    assert not dead_links, f"文档锚指向不存在文件的行 {dead_links}"


def test_todo_sections_follow_the_confirmed_navigation_order():
    """ADR 0036：四个主要轮置顶，普通任务轮随后，长期任务单表收尾。"""
    sections = _todo_sections()
    flat = [row["ID"] for row in _todo_rows()]
    sectioned = [row["ID"] for _, _, rows in sections for row in rows]
    assert sectioned == flat
    assert [title for title, _, _ in sections] == [
        *PRIMARY_SECTIONS,
        ORDINARY_SECTION,
        LONGTERM_SECTION,
    ]
    assert all(rows for _, _, rows in sections), "出现空任务节"


def test_todo_round_headings_carry_no_narrative():
    """G8a（ADR 0038 L1）：`### ` 轮节标题只写轮名——长度受限、不含破折号与分号。

    轮次定位、批次沿革、收口顺序与裁决出处写节下备注段（标题与表头之间的正文）。
    """
    offenders = [
        (title[:24], len(title))
        for title, _, _ in _todo_sections()
        if len(title) > ROUND_HEADING_MAX_CHARS
        or any(token in title for token in ROUND_HEADING_FORBIDDEN)
    ]
    assert not offenders, (
        f"轮节标题超长或承载叙述的节 {offenders}——标题只写轮名（≤{ROUND_HEADING_MAX_CHARS} 字符、"
        f"不出现 {'、'.join(ROUND_HEADING_FORBIDDEN)}），叙述下移到节下备注段"
    )


def test_primary_rounds_contain_only_core_tasks():
    sections = {title: (note, rows) for title, note, rows in _todo_sections()}
    registered = {row["ID"]: row for row in _todo_rows()}
    for title in PRIMARY_SECTIONS:
        note, rows = sections[title]
        assert "范围" in note and "边界" in note, f"{title} 缺少范围或边界说明"
        assert all(row["类别"] == "核心任务" for row in rows), title
        assert all(PARENT_ANCHOR.search(row["任务描述"]) is None for row in rows), title

    ordinary_note, ordinary_rows = sections[ORDINARY_SECTION]
    assert "范围" in ordinary_note and "边界" in ordinary_note
    assert all(row["类别"] in ORDINARY_CATEGORIES for row in ordinary_rows)
    for row in ordinary_rows:
        anchors = PARENT_ANCHOR.findall(row["任务描述"])
        assert len(anchors) == 1, f"{row['ID']} 必须且只能回指一枚父任务"
        assert anchors[0] in registered, f"{row['ID']} 的父任务未注册"
        assert registered[anchors[0]]["类别"] in PARENT_CATEGORIES, (
            f"{row['ID']} 的父任务不是核心任务或长期任务"
        )

    _, longterm_rows = sections[LONGTERM_SECTION]
    content = (TRACKERS / "todo.md").read_text(encoding="utf-8")
    longterm_body = content.split(f"### {LONGTERM_SECTION}\n", 1)[1].split("\n## ", 1)[0]
    assert "#### " not in longterm_body, "长期任务不得再拆子表"
    assert longterm_body.count(TODO_HEADER) == 1, "长期任务必须且只能有一张表"
    assert [row["ID"] for row in longterm_rows] == ["REQ-062", "REQ-050", "REQ-100"]
    assert all(row["类别"] == "长期任务" for row in longterm_rows)
    assert all(PARENT_ANCHOR.search(row["任务描述"]) is None for row in longterm_rows)


def test_todo_task_description_column_is_within_scope_cap():
    """G8c（ADR 0038 L4）：任务描述列只写「做什么＋目标/效果＋锚」，长度受限。

    现网取证数字、文件行号、令文与裁值沿革、代价登记、工作项拆解与逐批门禁输出都不属于行。
    """
    offenders = [
        (row["ID"], len(row["任务描述"]))
        for row in _todo_rows()
        if len(row["任务描述"]) > TASK_DESC_MAX_CHARS
    ]
    assert not offenders, (
        f"任务描述列超 {TASK_DESC_MAX_CHARS} 字符的行 {offenders}——先逐行核对承载壳是否已有该正文，"
        "缺失先回填壳（带日期戳）再瘦身，不得直接删（ADR 0038 L5）"
    )


def test_ordinary_execution_slots_are_capped_at_five():
    """G9（ADR 0038／0036）：普通任务轮进行中与待验收任务合计至多五枚。"""
    ordinary = next(
        rows for title, _, rows in _todo_sections() if title == ORDINARY_SECTION
    )
    active = [row["ID"] for row in ordinary if row["状态"] in EXECUTION_STATUSES]
    assert len(active) <= MAX_CONCURRENT_TASKS, active


def test_arch_rows_are_migrated_without_reusing_active_ids():
    """ADR 0036：ARCH 与 FEAT 均退出活跃身份，历史分线最终落到稳定 REQ。"""
    ids = {row["ID"] for row in _todo_rows()}
    rows = {row["ID"]: row for row in _todo_rows()}
    assert not any(task_id.startswith(("ARCH-", "FEAT-")) for task_id in ids)
    for old_id, interim_id in ARCH_MIGRATION.items():
        assert old_id not in ids
        if interim_id is not None:
            new_id = FEATURE_TO_REQ_MIGRATION[interim_id]
            if new_id in ids:
                assert rows[new_id]["类别"] == "核心任务", (
                    f"{old_id} 的现行身份 {new_id} 不再是核心任务"
                )
    if "REQ-190" in rows:
        assert rows["REQ-190"]["类别"] == "核心任务"


def test_todo_section_headings_point_at_live_rounds_or_generic_sections():
    """G6（ADR 0038）：分节标题出现的任务 ID 必须是台账活跃行——轮次已关闭而其节残留
    （或残留支线仍挂在已归档轮名下）即红，须把该节条目并入承载轮或长期任务节。"""
    registered = {row["ID"] for row in _todo_rows()}
    lines = (TRACKERS / "todo.md").read_text(encoding="utf-8").splitlines()
    stale = []
    for line in lines:
        if not line.startswith("### "):
            continue
        for task_id in TASK_ID.findall(line):
            if task_id not in registered:
                stale.append((line.removeprefix("### ").strip(), task_id))
    assert not stale, (
        f"分节标题引用了非活跃任务 ID 的节 {stale}——已关闭轮次不留节，"
        "其残留支线按 ADR 0038 并入普通任务轮或长期任务节"
    )
