"""
模块职责：验证 QED 治理技能保持端无关、指针可达且不复制规范正文。
设计关联（DesignRef）：docs/standards/doc-governance.md
实现状态：Current
被测代码：.qoder/skills、docs/guides/development.md
守护面：标准治理
失效后果：技能漂移为单端工具说明或复制规则正文，后续开发无法定位唯一判据
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".qoder" / "skills"
QED_SKILLS = {
    "qed-intake",
    "qed-plan",
    "qed-implement",
    "qed-closeout",
    "qed-frontend-check",
}
BROWSER_TOOL_NAMES = (
    "navigate_page",
    "take_snapshot",
    "take_screenshot",
    "list_console_messages",
    "evaluate_script",
)
POINTER = re.compile(r"`((?:docs|tests)/[^`]+)`")


def _skill_content(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def _field(content: str, name: str) -> str:
    matches = re.findall(rf"^{re.escape(name)}：(.+)$", content, re.MULTILINE)
    assert len(matches) == 1, f"{name} 必须恰好出现一次"
    return matches[0].strip()


def test_qed_skills_have_valid_frontmatter_and_reachable_pointers():
    assert QED_SKILLS <= {path.parent.name for path in SKILLS.glob("*/SKILL.md")}
    for name in sorted(QED_SKILLS):
        content = _skill_content(name)
        assert content.startswith("---\n")
        frontmatter, _, _body = content[4:].partition("\n---\n")
        assert re.search(r"^name:\s*\S.+$", frontmatter, re.MULTILINE), name
        assert re.search(r"^description:\s*\S.+$", frontmatter, re.MULTILINE), name
        pointers = POINTER.findall(content)
        assert any(path.startswith(("docs/standards/", "docs/guides/")) for path in pointers), name
        for raw in pointers:
            target = raw.split("#", 1)[0]
            assert (ROOT / target).exists(), f"{name}: {raw}"


def test_qed_skills_are_end_neutral_and_do_not_copy_gate_lists():
    for name in sorted(QED_SKILLS):
        content = _skill_content(name)
        for tool_name in BROWSER_TOOL_NAMES:
            assert tool_name not in content, f"{name} 含端专有浏览器工具名 {tool_name}"
        assert "G1～G9" not in content, name


def test_implement_skill_points_to_all_safety_standards():
    content = _skill_content("qed-implement")
    for standard in ("testing.md", "storage-conventions.md", "code-standards.md"):
        assert f"docs/standards/{standard}" in content


def test_frontend_check_skill_points_to_qoder_browser_guide():
    content = _skill_content("qed-frontend-check")
    assert "docs/guides/development.md" in content
    guide = (ROOT / "docs" / "guides" / "development.md").read_text(encoding="utf-8")
    assert _field(guide, "状态") == "Current"
