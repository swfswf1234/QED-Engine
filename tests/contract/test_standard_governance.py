"""
模块职责：验证标准目录的边界、统一契约、索引和测试反向关联保持一致。
设计关联（DesignRef）：docs/standards/doc-governance.md
实现状态：Current
被测代码：docs/standards、AGENTS.md
守护面：标准治理
失效后果：标准目录、元数据或索引漂移，治理规则失去唯一事实源
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STANDARDS = ROOT / "docs" / "standards"
STANDARD_INDEX = STANDARDS / "index.md"
STANDARD_FILES = {
    "task-lifecycle.md",
    "doc-governance.md",
    "adr-governance.md",
    "code-standards.md",
    "storage-conventions.md",
    "testing.md",
    "cross-project-collaboration.md",
}
GOVERNED_STANDARDS = STANDARD_FILES
FACT_DOCUMENTS = set()
REQUIRED_FIELDS = ("状态", "最后更新", "治理对象", "依据 ADR", "关联测试", "确认状态")
FACT_FIELDS = ("状态", "最后更新", "治理对象", "确认状态")
REQUIRED_SECTIONS = ("## 目的与边界", "## 强制规则", "## 执行与门禁", "## 变更与取代")
CONFIRMED_STANDARDS = {
    "doc-governance.md",
    "cross-project-collaboration.md",
    "adr-governance.md",
    "task-lifecycle.md",
    "testing.md",
    "code-standards.md",
    "storage-conventions.md",
}
VALID_CONFIRM_STATUSES = {"暂定", "已确认"}
PATH_REFERENCE = re.compile(r"`((?:docs/adr|tests)/[^`]+)`")
INDEX_LINK = re.compile(r"\[(?P<title>[^]]+)]\((?P<path>[^)]+\.md)\)")


def _field(content: str, name: str) -> str:
    matches = re.findall(rf"^{re.escape(name)}：(.*)$", content, re.MULTILINE)
    assert len(matches) == 1, f"{name} 必须恰好出现一次"
    return matches[0].strip()


def _standards() -> dict[str, dict[str, object]]:
    records = {}
    for filename in sorted(STANDARD_FILES):
        content = (STANDARDS / filename).read_text(encoding="utf-8")
        records[filename] = {
            "title": content.splitlines()[0].removeprefix("# "),
            "content": content,
            "object": _field(content, "治理对象"),
            "tests": set(PATH_REFERENCE.findall(_field(content, "关联测试")))
            if filename in GOVERNED_STANDARDS
            else set(),
        }
    return records


def _index_entries() -> dict[str, dict[str, object]]:
    entries = {}
    for line in STANDARD_INDEX.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| ["):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        assert len(cells) == 4, line
        match = INDEX_LINK.fullmatch(cells[0])
        assert match, line
        entries[match.group("path")] = {
            "title": match.group("title"),
            "object": cells[1],
            "tests": set(PATH_REFERENCE.findall(cells[3])),
        }
    return entries


def test_standards_directory_has_only_governed_documents_and_index():
    filenames = {path.name for path in STANDARDS.glob("*.md")}
    assert filenames == {"index.md", *STANDARD_FILES}


def test_every_standard_has_uniform_metadata_and_sections():
    for filename, record in _standards().items():
        content = str(record["content"])
        fields = REQUIRED_FIELDS if filename in GOVERNED_STANDARDS else FACT_FIELDS
        for field in fields:
            assert _field(content, field), f"{filename}: {field} 不能为空"
        assert _field(content, "状态") == "Current", filename
        confirm = _field(content, "确认状态")
        assert confirm in VALID_CONFIRM_STATUSES, filename
        if filename in CONFIRMED_STANDARDS:
            assert confirm == "已确认", filename
        else:
            assert confirm == "暂定", filename
        sections = REQUIRED_SECTIONS if filename in GOVERNED_STANDARDS else ("## 目的与边界",)
        positions = [content.index(section) for section in sections]
        assert positions == sorted(positions), filename

        if filename in GOVERNED_STANDARDS:
            for reference in PATH_REFERENCE.findall(_field(content, "依据 ADR")):
                assert reference.startswith("docs/adr/"), reference
                assert (ROOT / reference).is_file(), reference
            assert record["tests"], filename
            for test_path in record["tests"]:
                assert (ROOT / test_path).is_file(), test_path


def test_declared_tests_reference_their_governing_standard():
    for filename, record in _standards().items():
        if filename not in GOVERNED_STANDARDS:
            continue
        design_ref = f"设计关联（DesignRef）：docs/standards/{filename}"
        for test_path in record["tests"]:
            content = (ROOT / test_path).read_text(encoding="utf-8")
            assert design_ref in content, f"{test_path} 未反向关联 {filename}"


def test_standards_index_matches_body_boundaries_and_tests():
    standards = _standards()
    entries = _index_entries()
    assert set(entries) == set(standards)
    for filename, record in standards.items():
        assert entries[filename] == {
            "title": record["title"],
            "object": record["object"],
            "tests": record["tests"],
        }


def test_agents_routes_to_all_standard_sources():
    content = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "`docs/standards/` 是工程治理规则的唯一事实源" in content
    for filename in STANDARD_FILES:
        assert f"docs/standards/{filename}" in content
    assert "docs/guides/local-dev.md" in content
    assert "docs/standards/local-dev.md" not in content
    assert "docs/standards/code-document-traceability.md" not in content
    assert "数据重建、正式发布和远端推送属于 D 类操作" not in content


def test_local_dev_is_a_guide_not_a_standard():
    assert not (STANDARDS / "local-dev.md").exists()
    local_dev = ROOT / "docs" / "guides" / "local-dev.md"
    assert local_dev.is_file()
    content = local_dev.read_text(encoding="utf-8")
    assert "Qoder" in content
    assert "DSH" in content
    assert "local-dev.md" not in _index_entries()


def test_goals_contract_is_design_owned_after_confirmation():
    adr = (ROOT / "docs" / "adr" / "0034-goals-document-structure-contract.md").read_text(encoding="utf-8")
    assert _field(adr, "状态") == "Accepted"
    assert "goals-document-contract.md" not in STANDARD_FILES
    assert not (STANDARDS / "goals-document-contract.md").exists()
    assert (ROOT / "docs" / "design" / "goals-document-contract.md").is_file()


def test_code_traceability_is_owned_by_code_standards():
    content = (STANDARDS / "code-standards.md").read_text(encoding="utf-8")
    assert "code-map" in content
    assert "DesignRef" in content
    assert not (STANDARDS / "code-document-traceability.md").exists()


def test_architecture_result_contract_has_one_governance_owner():
    governance = (STANDARDS / "doc-governance.md").read_text(encoding="utf-8")
    code = (STANDARDS / "code-standards.md").read_text(encoding="utf-8")
    testing = (STANDARDS / "testing.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "### architecture 结果文档契约" in governance
    assert "关联文档" in governance
    assert "过程性编号" in governance
    for managed_path in ("backend/qed_engine/", "tests/", "web-ui/src/", "scripts/"):
        assert managed_path in code, managed_path
    for guarded_area in ("文件集合", "稳定关联", "过程编号", "端点计数", "code-map 双向覆盖"):
        assert guarded_area in testing, guarded_area
    assert "architecture 是结果文档" in agents
    assert "docs/standards/doc-governance.md" in agents


def test_standards_index_contains_no_rule_body():
    content = STANDARD_INDEX.read_text(encoding="utf-8")
    assert "## 规则" not in content, "standards index 只导航，不保存正文事实（见 doc-governance.md）"
