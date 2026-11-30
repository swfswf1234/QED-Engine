"""
模块职责：守护跨项目协作规范的登记格式与边界：子项目独立 git、根仓库不越权修改、
todo 请求行标注目标仓库、设计文档模板字段齐全。
设计关联（DesignRef）：docs/standards/cross-project-collaboration.md
实现状态：Current
被测代码：docs/trackers/todo.md、.gitignore、docs/standards/cross-project-collaboration.md
守护面：跨项目协作
失效后果：跨项目协作登记或边界失控，根仓库越权修改风险
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TODO = ROOT / "docs" / "trackers" / "todo.md"
GITIGNORE = ROOT / ".gitignore"
STANDARD = ROOT / "docs" / "standards" / "cross-project-collaboration.md"
SUB_PROJECTS = ("Axiom-Flow", "QED-Tracker")
TARGET_RE = re.compile(r"请求：\s*([A-Za-z-]+)")
PLAN_LINK_RE = re.compile(r"\(\.\./plans/(?P<file>[^)]+\.md)\)")
TEMPLATE_FIELDS = ("需求方", "目标项目", "接口面", "评审方", "执行方", "验收标准")


def _todo_rows() -> list[dict[str, str]]:
    columns = ("ID", "类别", "优先级", "状态", "任务描述", "成功标准")
    lines = TODO.read_text(encoding="utf-8").splitlines()
    header = f"| {' | '.join(columns)} |"
    rows = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped == header:
            in_table = True
            continue
        if not stripped.startswith("|"):
            in_table = False
            continue
        if stripped.startswith("| ---") or not in_table:
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        assert len(cells) == len(columns), line
        rows.append(dict(zip(columns, cells, strict=True)))
    return rows


def test_sub_projects_are_isolated_git_repositories():
    for name in SUB_PROJECTS:
        assert (ROOT / name / ".git").exists(), f"{name} 应为独立 git 仓库"


def test_gitignore_keeps_sub_projects_out_of_root_index():
    ignored = GITIGNORE.read_text(encoding="utf-8")
    for name in SUB_PROJECTS:
        assert f"/{name}/" in ignored


def test_todo_request_rows_annotate_target_project():
    rows = _todo_rows()
    # 请求行：任务描述列包含「请求：<目标仓库>」标注（ID 前缀 REQ- 包含实现类，不可靠）
    # 空集合法：请求行全部关闭后 todo 可以没有请求行（判例 2026-09-23 REQ-086/087 收口）；
    # 本测试守护「有请求行时格式必须正确」，不守护「必须存在请求行」。
    requests = [row for row in rows if TARGET_RE.search(row["任务描述"])]
    for row in requests:
        match = TARGET_RE.search(row["任务描述"])
        assert match, f"{row['ID']} 任务描述列缺少「请求：<目标仓库>」标注"
        assert match.group(1) in SUB_PROJECTS, row["ID"]


def test_support_task_guard_scans_rows_after_the_first_section(tmp_path, monkeypatch):
    columns = ("ID", "类别", "优先级", "状态", "任务描述", "成功标准")
    header = f"| {' | '.join(columns)} |"
    separator = "| --- | --- | --- | --- | --- | --- |"
    core = "| REQ-999 | 核心任务 | 高 | 进行中 | [core](../plans/core.md) | S1 core |"
    support = (
        "| REQ-998 | 跨项目支持任务 | 中 | 待开始 | "
        "[support](../plans/support.md)（请求：QED-Tracker）；父任务：REQ-999 | S1 support |"
    )
    todo = tmp_path / "docs" / "trackers" / "todo.md"
    todo.parent.mkdir(parents=True)
    todo.write_text(
        "# todo\n\n### core\n\n" + header + f"\n{separator}\n{core}\n\n"
        "### ordinary\n\nscope\n\n" + header + f"\n{separator}\n{support}\n",
        encoding="utf-8",
    )
    shell = tmp_path / "docs" / "plans" / "support.md"
    shell.parent.mkdir()
    shell.write_text("# support\n\n本项目交付物。\n", encoding="utf-8")
    monkeypatch.setitem(globals(), "TODO", todo)
    standard = tmp_path / "cross-project.md"
    standard.write_text(
        "本项目内完成即可关闭。\n不得把“等待对方关闭 todo”写成本项目关闭前置。\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(globals(), "STANDARD", standard)
    assert [row["ID"] for row in _todo_rows()] == ["REQ-999", "REQ-998"]
    test_cross_project_support_tasks_close_on_local_deliverables()


def test_collaboration_standard_declares_template_fields():
    content = STANDARD.read_text(encoding="utf-8")
    for step in ("发起", "评审", "执行", "验收回执"):
        assert f"{step}" in content
    for field in TEMPLATE_FIELDS:
        assert field in content, f"设计文档模板缺少字段：{field}"


def test_collaboration_standard_declares_execution_boundary():
    """执行边界：默认请求制，用户明确委派可改代码，但子项目 git 永不豁免。"""
    content = STANDARD.read_text(encoding="utf-8")
    assert "执行纪律" in content, "跨项目协作标准必须声明「执行纪律」小节"
    assert "合法动作仅限" in content
    for marker in ("用户明确委派", "subagent 派发合规", "误产生的代码改动"):
        assert marker in content, f"执行边界小节缺少条款：{marker}"
    assert "用户明确委派根侧执行" in content
    assert "子项目 git 仍绝对禁止" in content


def test_todo_request_rows_track_receipt_progress():
    """请求行的承接/回执状态必须可在承载壳中查到（推动回执闭环，防请求悬空）。

    ADR 0023 后对方承接与回执属执行进展，落承载壳的 `## 过程与证据` 节而不落 todo 行，
    故本守护改判为：请求行所链接的壳必须含「承接 / 回执 / 对方执行 / 待开始」之一。
    """
    rows = _todo_rows()
    requests = [row for row in rows if TARGET_RE.search(row["任务描述"])]
    for row in requests:
        assert TARGET_RE.search(row["任务描述"]), f"{row['ID']} 任务描述列缺少「请求：<目标仓库>」标注"
        match = PLAN_LINK_RE.search(row["任务描述"])
        assert match, f"{row['ID']} 请求行缺少计划壳链接，承接与回执无处可查"
        shell = (TODO.parent.parent / "plans" / match.group(1)).resolve()
        content = shell.read_text(encoding="utf-8")
        assert any(marker in content for marker in ("承接", "回执", "对方执行", "待开始")), (
            f"{row['ID']} 承载壳 {shell.name} 未记录对方承接/回执状态"
        )

def test_delegated_execution_is_declared_in_all_agent_entries():
    for path in (
        ROOT / "AGENTS.md",
        ROOT / "QED-Tracker" / "AGENTS.md",
        ROOT / "Axiom-Flow" / "AGENTS.md",
    ):
        content = path.read_text(encoding="utf-8")
        assert "用户明确委派根侧执行" in content, str(path)
        assert "子项目 git 仍绝对禁止" in content, str(path)


def test_delegation_contract_records_scope_and_safeguards():
    content = STANDARD.read_text(encoding="utf-8")
    delegation = content.split("#### 用户明确委派根侧执行", 1)[1].split("####", 1)[0]
    for marker in (
        "目标仓库、范围、成功标准与授权原话",
        "目标仓库门禁",
        "数据边界",
        "独立性铁律",
    ):
        assert marker in delegation, f"明确委派契约缺少要素：{marker}"
    flow = content.split("### 协作流程", 1)[1].split("###", 1)[0]
    assert "默认由对方项目" in flow
    assert "明确委派时由根侧" in flow
    assert "代码、测试与配置" in delegation
    assert "文档按默认权限办理" in delegation


def test_root_completion_check_distinguishes_delegated_changes():
    content = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    completion = content.split("### 完成检查", 1)[1]
    assert "用户明确委派根侧执行" in completion
    assert "越权代码改动" in completion
    assert "**未在 Axiom-Flow / QED-Tracker 工作区产生代码改动**" not in completion


def test_af_quick_start_separates_root_readonly_probe():
    content = (ROOT / "Axiom-Flow" / "AGENTS.md").read_text(encoding="utf-8")
    assert "根仓库 agent" in content
    assert "非 git" in content


def test_subproject_git_commands_are_absolutely_forbidden():
    content = STANDARD.read_text(encoding="utf-8")
    assert "任何 git 命令" in content
    assert "包括只读" in content
    assert "不得以用户逐个授权" in content
    assert "授权例外" not in content
    assert "用户明确逐个授权例外" not in content


def test_cross_project_support_tasks_close_on_local_deliverables():
    """ADR 0036：跨项目支持任务只承诺根仓库交付物，不等待对方关闭。"""
    rows = _todo_rows()
    support_rows = [row for row in rows if row["类别"] == "跨项目支持任务"]
    for row in support_rows:
        match = TARGET_RE.search(row["任务描述"])
        assert match and match.group(1) in SUB_PROJECTS, (
            f"{row['ID']} 跨项目支持任务缺少目标仓库标注"
        )
        link = PLAN_LINK_RE.search(row["任务描述"])
        assert link, f"{row['ID']} 缺少承载壳"
        shell = (TODO.parent.parent / "plans" / link.group("file")).resolve()
        assert any(marker in shell.read_text(encoding="utf-8") for marker in ("本项目", "根侧")), (
            f"{row['ID']} 承载壳未声明本项目交付边界"
        )
    content = STANDARD.read_text(encoding="utf-8")
    assert "本项目内完成即可关闭" in content
    assert "不得把“等待对方关闭 todo”写成本项目关闭前置" in content
    assert "对方完成并关闭其 todo 后" not in content
