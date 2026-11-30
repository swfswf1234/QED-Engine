"""
模块职责：守护代码、设计文档和测试之间的双向映射关系。
设计关联（DesignRef）：docs/standards/code-standards.md
实现状态：Current
被测代码：docs/architecture/code-map.md
守护面：架构与设计追溯
失效后果：代码-文档-测试映射断裂，追溯失效
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE_MAP = ROOT / "docs" / "architecture" / "code-map.md"
MANAGED_DIRECTORIES = ("backend/qed_engine", "tests", "web-ui/src", "scripts")
EXEMPT_FILENAMES = {"__init__.py"}
MANAGED_SUFFIXES = {".py", ".ts", ".tsx"}


def _parse_code_map():
    """读取受控 Markdown 表格，避免额外引入配置格式和解析依赖。"""
    entries = []
    for line in CODE_MAP.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            raise AssertionError(f"映射表列数错误：{line}")
        entries.append(
            {
                "path": cells[0].strip("`"),
                "layer": cells[1],
                "status": cells[2],
                "design": cells[3].strip("`"),
                "tests": cells[4].strip("`"),
            }
        )
    return entries


def _managed_modules():
    modules = set()
    for directory in MANAGED_DIRECTORIES:
        for path in (ROOT / directory).rglob("*"):
            if not path.is_file() or path.suffix not in MANAGED_SUFFIXES:
                continue
            relative = path.relative_to(ROOT).as_posix()
            if path.name not in EXEMPT_FILENAMES:
                modules.add(relative)
    return modules


def test_every_non_exempt_module_is_mapped_once():
    entries = _parse_code_map()
    mapped_paths = [entry["path"] for entry in entries]

    assert len(mapped_paths) == len(set(mapped_paths))
    assert set(mapped_paths) == _managed_modules()


def test_mapped_paths_and_design_references_exist():
    for entry in _parse_code_map():
        assert (ROOT / entry["path"]).is_file()
        assert (ROOT / entry["design"]).is_file()
        if entry["tests"] != "—":
            for test_path in entry["tests"].split("、"):
                assert (ROOT / test_path.strip("`")).is_file()


def test_module_headers_match_mapping_status_and_design_reference():
    for entry in _parse_code_map():
        if not entry["path"].endswith(".py"):
            continue
        source = (ROOT / entry["path"]).read_text(encoding="utf-8")
        assert f"设计关联（DesignRef）：{entry['design']}" in source
        assert f"实现状态：{entry['status']}" in source
        if entry["status"] == "Legacy":
            assert entry["design"].startswith("docs/history/")
        else:
            assert entry["design"].startswith("docs/")
            assert not entry["design"].startswith("docs/history/")
