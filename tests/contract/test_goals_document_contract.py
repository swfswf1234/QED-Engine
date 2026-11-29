"""
模块职责：验证四份服务目标稿与 goals 索引遵守稳定五层结构，目标基线和待开发功能不承载任务执行事实。
设计关联（DesignRef）：docs/design/goals-document-contract.md
实现状态：Current
被测代码：docs/goals
守护面：标准治理
失效后果：目标稿结构漂移、服务长期目标被版本任务替代，或 goals 与 todo 形成第二套任务事实源
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOALS = ROOT / "docs" / "goals"
SERVICE_DOCS = (
    "8900-qed-management.md",
    "8901-qed-tracker.md",
    "8902-axiom-flow.md",
    "8903-qed-web.md",
)
SECTIONS = ("## 服务边界", "## 服务目标", "## 基线目标", "## 待开发功能", "## 非目标")
BASELINE_SECTIONS = ("### 当前现状", "### 目标基线")
TARGET_HEADER = ["功能", "核心功能点", "目标基线（怎么确认完成）"]
PENDING_HEADER = ["功能缺口", "目标指引"]
TASK_ID = re.compile(r"\b(?:REQ|ARCH|DEFECT|BUGFIX|FEAT)-[A-Z0-9]{3,}\b")
TASK_LINK = re.compile(r"\]\([^)]*(?:plans|trackers)/[^)]*\)")


def _section(content: str, heading: str, next_heading: str) -> str:
    start = content.index(heading) + len(heading)
    end = content.index(next_heading, start) if next_heading else len(content)
    return content[start:end]


def _table_header(content: str) -> list[str]:
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            return [cell.strip() for cell in stripped.strip("|").split("|")]
    raise AssertionError("缺少能力表")


def _table_rows(content: str) -> list[list[str]]:
    rows = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and not all(set(cell) <= {"-", ":", " "} for cell in cells):
            rows.append(cells)
    return rows[1:]


def test_goals_directory_has_exact_service_documents_and_index():
    assert {path.name for path in GOALS.glob("*.md")} == {*SERVICE_DOCS, "index.md"}
    index = (GOALS / "index.md").read_text(encoding="utf-8")
    for filename in SERVICE_DOCS:
        assert index.count(f"]({filename})") == 1
    assert "](../design/goals-document-contract.md)" in index
    assert "目标摘要" not in index
    assert "服务关系" not in index
    assert "|" not in index
    assert not TASK_ID.search(index)


def test_service_goal_documents_have_five_sections_in_stable_order():
    for filename in SERVICE_DOCS:
        content = (GOALS / filename).read_text(encoding="utf-8")
        headings = re.findall(r"^## .+$", content, re.MULTILINE)
        assert headings == list(SECTIONS), filename
        assert "文档状态：已确认" in content
        assert "确认状态：已确认" in content
        assert "最后更新：" in content
        for heading in SECTIONS[:2]:
            assert _section(content, heading, SECTIONS[SECTIONS.index(heading) + 1]).strip(), filename


def test_baseline_goal_has_current_and_target_tables():
    for filename in SERVICE_DOCS:
        content = (GOALS / filename).read_text(encoding="utf-8")
        baseline = _section(content, "## 基线目标", "## 待开发功能")
        headings = re.findall(r"^### .+$", baseline, re.MULTILINE)
        assert headings == list(BASELINE_SECTIONS), filename
        current = _section(baseline, "### 当前现状", "### 目标基线")
        target = baseline.split("### 目标基线", 1)[1]
        assert _table_rows(current), f"{filename} 当前现状缺少能力表"
        assert _table_rows(target), f"{filename} 目标基线缺少能力表"


def test_target_baseline_uses_completion_oriented_three_column_table():
    for filename in SERVICE_DOCS:
        content = (GOALS / filename).read_text(encoding="utf-8")
        baseline = _section(content, "## 基线目标", "## 待开发功能")
        target = baseline.split("### 目标基线", 1)[1]
        assert _table_header(target) == TARGET_HEADER, filename


def test_pending_development_is_a_delta_table_not_task_status():
    for filename in SERVICE_DOCS:
        content = (GOALS / filename).read_text(encoding="utf-8")
        pending = _section(content, "## 待开发功能", "## 非目标")
        assert _table_header(pending) == PENDING_HEADER, filename
        rows = _table_rows(pending)
        assert rows, f"{filename} 待开发功能缺少缺口表"
        assert all(len(row) == 2 for row in rows), filename
        assert re.search(r"(?m)^状态：", content) is None, f"{filename} 含任务状态字段"
        for forbidden in ("成功标准", "S1 ", "实现顺序", "任务指针", "细分目标"):
            assert forbidden not in content, f"{filename} 含执行结构 {forbidden}"


def test_service_goals_do_not_become_a_second_task_ledger():
    for filename in SERVICE_DOCS:
        content = (GOALS / filename).read_text(encoding="utf-8")
        assert not TASK_ID.search(content), f"{filename} 不应登记任务 ID"
        assert not TASK_LINK.search(content), f"{filename} 不应链接 plans/trackers"


def test_task_pointer_detector_flags_ledger_content():
    assert TASK_ID.search("由 REQ-191 承载")
    assert TASK_LINK.search("[计划](../plans/example.md)")
    assert not TASK_ID.search("由当前大任务承载")
    assert not TASK_LINK.search("[目标基线](#目标基线)")
