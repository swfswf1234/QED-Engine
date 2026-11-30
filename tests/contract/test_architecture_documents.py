"""
模块职责：守护三项目 architecture 结果文档的集合、元数据、稳定关联与正文边界。
设计关联（DesignRef）：docs/standards/code-standards.md
实现状态：Current
被测代码：docs/architecture、QED-Tracker/docs/architecture、Axiom-Flow/docs/architecture
守护面：架构与设计追溯
失效后果：架构结果文档混入过程事实或偏离统一结构，失去稳定事实源地位
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURE = ROOT / "docs" / "architecture"
MERMAID_BLOCK = re.compile(r"```mermaid\s*\n(?P<body>.*?)```", re.DOTALL)
CURRENT_DOCUMENTS = {
    "four-service-architecture.md",
    "frontend-architecture.md",
    "backend-architecture.md",
    "api-contracts.md",
    "database-design.md",
    "code-map.md",
}
TARGET_ARCHITECTURE_DOCUMENTS = {
    "QED-Engine": {"index.md", *CURRENT_DOCUMENTS},
    "QED-Tracker": {
        "index.md",
        "overview.md",
        "api-contracts.md",
        "database-design.md",
        "code-map.md",
    },
    "Axiom-Flow": {
        "index.md",
        "overview.md",
        "api-contracts.md",
        "database-design.md",
        "code-map.md",
    },
}
ARCHITECTURE_METADATA = ("设计状态", "关联文档")
STABLE_DOCUMENT_DIRECTORIES = {"architecture", "design", "standards", "goals"}
VALID_DESIGN_STATUSES = {"Draft", "Proposed", "Accepted", "Rejected", "Superseded", "Historical"}
PROCESS_REFERENCE = re.compile(
    r"\b(?:REQ|QED|PLAN|DEFECT|ARCH|BUGFIX|OPS|FEAT)-\d+\b|\bADR[\s-]*\d+\b|\bM\d+\b"
)
DOCUMENT_REFERENCE = re.compile(r"`([^`]+)`|\[[^\]]+\]\(([^)]+)\)")


def _mermaid(document: str) -> list[str]:
    content = (ARCHITECTURE / document).read_text(encoding="utf-8")
    return [match.group("body") for match in MERMAID_BLOCK.finditer(content)]


def _field(content: str, name: str) -> str:
    matches = re.findall(rf"^{re.escape(name)}：(.*)$", content, re.MULTILINE)
    assert len(matches) == 1, f"{name} 必须恰好出现一次"
    return matches[0].strip()


def _metadata_keys(content: str) -> tuple[str, ...]:
    keys = []
    for line in content.splitlines():
        if line.startswith("## "):
            break
        if "：" in line and not line.startswith(("#", ">", "-")):
            keys.append(line.split("：", 1)[0].strip())
    return tuple(keys)


def _architecture_directories() -> dict[str, Path]:
    return {
        "QED-Engine": ARCHITECTURE,
        "QED-Tracker": ROOT / "QED-Tracker" / "docs" / "architecture",
        "Axiom-Flow": ROOT / "Axiom-Flow" / "docs" / "architecture",
    }


def _related_document_paths(content: str, directory: Path, project_root: Path) -> list[Path]:
    paths = []
    for backtick, link in DOCUMENT_REFERENCE.findall(_field(content, "关联文档")):
        reference = (backtick or link).split("#", 1)[0]
        if not reference.endswith(".md"):
            continue
        base = project_root if reference.startswith("docs/") else directory
        paths.append((base / reference).resolve())
    return paths


def _assert_result_metadata(document: str) -> str:
    return _assert_result_metadata_at(ARCHITECTURE / document)


def _assert_result_metadata_at(path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    assert _metadata_keys(content) == ARCHITECTURE_METADATA, path
    assert _field(content, "设计状态") in VALID_DESIGN_STATUSES, path
    return content


def test_architecture_directory_has_one_index_and_current_documents():
    assert {path.name for path in ARCHITECTURE.glob("*.md")} == {
        "index.md",
        *CURRENT_DOCUMENTS,
    }
    index = (ARCHITECTURE / "index.md").read_text(encoding="utf-8")
    for document in CURRENT_DOCUMENTS:
        assert f"]({document})" in index


def test_three_project_architecture_directories_match_target_sets():
    for project, directory in _architecture_directories().items():
        expected = TARGET_ARCHITECTURE_DOCUMENTS[project]
        assert directory.is_dir(), f"{project}: architecture 目录不存在 {directory}"
        actual = {path.name for path in directory.glob("*.md")}
        assert actual == expected, f"{project}: {sorted(actual)}"
        assert (directory / "index.md").is_file(), f"{project}: 缺少 index.md"
        index = (directory / "index.md").read_text(encoding="utf-8")
        for document in expected - {"index.md"}:
            assert f"]({document})" in index, f"{project}/index.md 缺少 {document}"


def test_architecture_contract_documents_declare_only_result_metadata():
    for project, directory in _architecture_directories().items():
        for document in sorted(TARGET_ARCHITECTURE_DOCUMENTS[project] - {"index.md"}):
            _assert_result_metadata_at(directory / document)


def test_architecture_related_documents_are_stable():
    for project, directory in _architecture_directories().items():
        project_root = ROOT if project == "QED-Engine" else ROOT / project
        for document in sorted(TARGET_ARCHITECTURE_DOCUMENTS[project] - {"index.md"}):
            path = directory / document
            for related in _related_document_paths(path.read_text(encoding="utf-8"), directory, project_root):
                assert related.is_file(), f"{project}/{document}: 关联文档不存在 {related}"
                # 稳定关联判定：目标须落在某项目 docs/<稳定目录>/ 下。
                # 子项目正文可指向另一项目的稳定文档（判例：Tracker 架构正文指向根 database-design.md），
                # 故按「docs 之后的首个目录是否为稳定目录」判定，而不是钉死本项目根。
                parts = related.parts
                stable = any(
                    parts[index] == "docs" and index + 1 < len(parts)
                    and parts[index + 1] in STABLE_DOCUMENT_DIRECTORIES
                    for index in range(len(parts) - 1)
                )
                assert stable, f"{project}/{document}: 关联文档只能指向稳定结果文档 {related}"


def test_architecture_documents_exclude_process_references():
    for project, directory in _architecture_directories().items():
        for document in sorted(directory.glob("*.md")):
            offenders = [
                f"{line_number}: {line.strip()[:100]}"
                for line_number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1)
                if PROCESS_REFERENCE.search(line)
            ]
            assert not offenders, f"{project}/{document.name}: 含过程性编号\n" + "\n".join(offenders)


def test_fixed_api_and_database_documents_declare_metadata():
    for document in ("api-contracts.md", "database-design.md"):
        _assert_result_metadata(document)
    api = (ARCHITECTURE / "api-contracts.md").read_text(encoding="utf-8")
    assert "前端无 API" in api


def test_database_design_keeps_er_diagram():
    """关系视图是总纲必备件（ADR 0025 决定 5：零建表语句断言由逐字对齐守护取代）。"""
    assert any("erDiagram" in body for body in _mermaid("database-design.md")), (
        "database-design 缺少 mermaid ER 关系视图"
    )


def test_four_service_architecture_declares_metadata_and_diagram():
    _assert_result_metadata("four-service-architecture.md")
    assert len(_mermaid("four-service-architecture.md")) >= 1
    for label in ("QED-Engine 前端", "QED-Engine 后端", "Axiom-Flow", "QED-Tracker"):
        assert label in _mermaid("four-service-architecture.md")[0]


def test_code_map_declares_metadata_and_mapped_modules():
    content = _assert_result_metadata("code-map.md")
    assert "| 代码路径 |" in content


TOTAL_ARCHITECTURE_SECTIONS = (
    "定位与开发模型",
    "系统结构",
    "服务职责与资源所有权",
    "数据流与共享资源",
    "独立性与失败降级",
    "改动归属与跨仓交付",
    "验证与维护",
)
SERVICE_ARCHITECTURE_SECTIONS = (
    "定位与边界",
    "运行时结构",
    "程序设计架构",
    "数据与资源边界",
    "验证与维护",
)
SERVICE_ARCHITECTURE_FILES = {
    "backend-architecture.md": ROOT / "docs" / "architecture" / "backend-architecture.md",
    "frontend-architecture.md": ROOT / "docs" / "architecture" / "frontend-architecture.md",
    "QED-Tracker": ROOT / "QED-Tracker" / "docs" / "architecture" / "overview.md",
    "Axiom-Flow": ROOT / "Axiom-Flow" / "docs" / "architecture" / "overview.md",
}


def test_architecture_documents_follow_the_confirmed_pure_architecture_skeleton():
    content = (ARCHITECTURE / "four-service-architecture.md").read_text(encoding="utf-8")
    headings = tuple(re.findall(r"^## (.+)$", content, re.MULTILINE))
    assert headings == TOTAL_ARCHITECTURE_SECTIONS
    for name, path in SERVICE_ARCHITECTURE_FILES.items():
        assert path.is_file(), f"{name}: 缺少目标服务架构文档 {path}"
        content = path.read_text(encoding="utf-8")
        headings = tuple(re.findall(r"^## (.+)$", content, re.MULTILINE))
        assert headings == SERVICE_ARCHITECTURE_SECTIONS, name


ROOT_PRIVATE_TABLES = (
    "qe_learning",
    "qe_question",
    "qe_attempt",
)


def test_root_private_table_prefix_and_collation_match_database_design():
    """总纲第四段与代码 DDL 两侧同步（REQ-120）：前缀 qe_ 且排序规则取库默认。"""
    sources = list((ROOT / "backend").rglob("*.py"))
    code = {path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8") for path in sources}
    stale = [name for name, text in code.items() if "qed_learn_" in text or "qe_learn_" in text]
    assert not stale, f"旧前缀或 learn_ 子域段仍留在代码里：{stale}"
    joined = "\n".join(code.values())
    for table in ROOT_PRIVATE_TABLES:
        assert f"CREATE TABLE IF NOT EXISTS {table}" in joined, f"代码 DDL 缺 {table}"
        assert table in (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8"), table
    unicode_ci = [name for name, text in code.items() if "utf8mb4_unicode_ci" in text]
    assert not unicode_ci, f"根侧 DDL 仍声明与共享族分裂的排序规则：{unicode_ci}"
    assert joined.count("COLLATE=utf8mb4_0900_ai_ci") >= 5, "五张根侧建表语句应显式声明库默认排序规则"


# REQ-122：database-design.md 是共享 qed_* 四表与根专业 qe_* 三表的**设计正本**——
# 逐列定义表与建表语句都落在文档里（ADR 0025 决定 2）：五张根侧表的文档语句与代码渲染结果
# 逐字相等，受托两表按对方 ORM 派生为等价展示，两侧任一改动未随步即红。
DDL_BLOCK = re.compile(r"CREATE TABLE IF NOT EXISTS (?P<name>\w+) \((?P<body>.*?)\n\) ENGINE", re.DOTALL)
DDL_NON_COLUMN = {"KEY", "UNIQUE", "PRIMARY", "CONSTRAINT", "INDEX", "FOREIGN", "FULLTEXT"}
TRACKER_MODELS = ROOT / "QED-Tracker" / "src" / "qed_tracker" / "db" / "models.py"
AF_MODELS = ROOT / "Axiom-Flow" / "src" / "axiom_flow" / "db" / "models.py"
MAPPED_COLUMN = re.compile(r"^    (?P<name>\w+): Mapped\[.*?] = mapped_column\(", re.MULTILINE)
# 逐列定义小节的固定写法：`### <表名>（<中文表义>）`，其下第一列为列名的 Markdown 表格。
DOC_TABLE_SECTION = "### {table}（"


def _code_columns() -> dict[str, list[str]]:
    """从根代码 DDL 抽取「表名 → 有序列名」，键序即代码内出现顺序。"""
    tables: dict[str, list[str]] = {}
    for path in sorted((ROOT / "backend").rglob("*.py")):
        for match in DDL_BLOCK.finditer(path.read_text(encoding="utf-8")):
            columns = []
            for line in match.group("body").splitlines():
                token = line.strip().split(" ", 1)[0].rstrip(",")
                if token and token.upper() not in DDL_NON_COLUMN:
                    columns.append(token)
            tables[match.group("name")] = columns
    return tables


def _doc_columns(content: str, table: str) -> list[str]:
    body = _doc_table_section(content, table)
    return [
        line.strip().strip("|").split("|")[0].strip().strip("`")
        for line in body.splitlines()
        if line.startswith("| `")
    ]


def _doc_table_section(content: str, table: str) -> str:
    heading = DOC_TABLE_SECTION.format(table=table)
    assert heading in content, f"database-design.md 缺 {table} 的逐列定义小节（写法＝{heading}…）"
    return content[content.index(heading):].split("\n## ", 1)[0].split("\n### ", 1)[0]


def _orm_block(models_path: Path, class_name: str) -> str:
    if not models_path.is_file():
        return ""
    text = models_path.read_text(encoding="utf-8")
    block = re.search(rf"^class {class_name}\(Base\):\n(?P<body>.*?)(?=^class |\Z)", text, re.MULTILINE | re.DOTALL)
    assert block, f"{models_path} 里找不到 {class_name}"
    return block.group("body")


def _tracker_columns(class_name: str) -> list[str] | None:
    """共享两表由 QED-Tracker ORM 建表：同级仓库在位即比对，缺仓则跳过（不假红）。"""
    if not TRACKER_MODELS.is_file():
        return None
    return MAPPED_COLUMN.findall(_orm_block(TRACKER_MODELS, class_name))


ORM_TABLES = (
    ("qed_domain", TRACKER_MODELS, "QedDomain"),
    ("qed_course", TRACKER_MODELS, "QedCourse"),
    ("af_books", AF_MODELS, "AfBook"),
    ("af_operations", AF_MODELS, "AfOperation"),
    ("af_pages", AF_MODELS, "AfPage"),
    ("af_kp", AF_MODELS, "AfKp"),
    ("qt_knowledge", TRACKER_MODELS, "QtKnowledge"),
    ("qt_books", TRACKER_MODELS, "QtBook"),
    ("qt_sources", TRACKER_MODELS, "QtSource"),
    ("qt_tasks", TRACKER_MODELS, "QtTask"),
    ("qt_selections", TRACKER_MODELS, "QtSelection"),
)


def test_database_design_carries_column_definitions_for_all_sixteen_tables():
    """ADR 0035：全库 16 表逐列定义齐备，并与各建表面同列同序。"""
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    expected = _code_columns()
    assert set(expected) == {"qed_knowledge_point", "qed_llm_calls", *ROOT_PRIVATE_TABLES}, sorted(expected)
    for table, models_path, class_name in ORM_TABLES:
        if models_path.is_file():
            expected[table] = MAPPED_COLUMN.findall(_orm_block(models_path, class_name))
    assert set(expected) == set(MASTER_TABLES) | {
        "af_books", "af_operations", "af_pages", "af_kp",
        "qt_knowledge", "qt_books", "qt_sources", "qt_tasks", "qt_selections",
    }
    drifted = [table for table, columns in expected.items() if _doc_columns(content, table) != columns]
    assert not drifted, (
        f"逐列定义与实现事实源不一致的表 {drifted}——全库设计正本须保持列名与列序同步"
    )


def test_database_design_includes_private_table_sections_as_master_design():
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    private = re.findall(r"^### ((?:qt|af)_\w+)（", content, re.MULTILINE)
    assert set(private) == {
        "af_books", "af_operations", "af_pages", "af_kp",
        "qt_knowledge", "qt_books", "qt_sources", "qt_tasks", "qt_selections",
    }


def test_subproject_database_documents_delegate_column_design_to_root():
    for project in ("QED-Tracker", "Axiom-Flow"):
        path = ROOT / project / "docs" / "architecture" / "database-design.md"
        content = path.read_text(encoding="utf-8")
        assert "../../../docs/architecture/database-design.md" in content, project
        assert "列级唯一正本" not in content, project
        assert "实现镜像" in content, project


# --- ADR 0025 决定 5：建表语句进文档后的三枚随步守护 -------------------------------
# 代码侧 DDL 常量渲染规则：f-string 的 `{PROVIDER_COMMENT}`／`{META_COMMENT}` 取同文件常量值，
# 转义花括号 `{{task}}` 还原为单花括号——文档围栏必须与**渲染后**的运行结果逐字相等。
CREATE_TABLE_CONST = re.compile(r'CREATE_TABLE_SQL = (?P<f>f?)"""(?P<body>.*?)"""', re.DOTALL)
COMMENT_CONST = re.compile(
    r'^(?P<name>PROVIDER_COMMENT|META_COMMENT) = "(?P<value>.*)"$', re.MULTILINE
)
ESCAPED_BRACE = re.compile(r"\{\{(\w+)\}\}")
SQL_FENCE = re.compile(r"```sql\n(?P<body>.*?)```", re.DOTALL)
DDL_COLUMN_LINE = re.compile(
    r"^  (?P<name>\w+) (?P<type>[A-Z]+(?:\(\d+\))?)(?=[\s,])(?P<rest>[^\n]*)$", re.MULTILINE
)
ORM_COLUMN_HEAD = re.compile(
    r"^    (?P<name>\w+): Mapped\[.*?\] = mapped_column\(", re.MULTILINE
)
ORM_TYPE = re.compile(r"\s*(?P<py>\w+)\s*(?P<width>\(\s*\d+\s*\))?")
ORM_TYPE_MAP = {
    "String": "VARCHAR",
    "Text": "TEXT",
    "JSON": "JSON",
    "Integer": "INT",
    "BigInteger": "BIGINT",
    "DateTime": "DATETIME",
    "Boolean": "TINYINT",
}
MASTER_TABLES = (
    "qed_domain",
    "qed_course",
    "qed_knowledge_point",
    "qed_llm_calls",
    *ROOT_PRIVATE_TABLES,
    "af_books",
    "af_operations",
    "af_pages",
    "af_kp",
    "qt_knowledge",
    "qt_books",
    "qt_sources",
    "qt_tasks",
    "qt_selections",
)
FOUR_PARTS = ("**用途**", "**涉及模块**", "**字段明细**", "**建表语句**")
TABLE_NAME_RE = re.compile(r"^(?:qed|qe_|af_|qt_)\w+$")


def _rendered_sql_constants(module_text: str) -> list[str]:
    bodies = []
    for match in CREATE_TABLE_CONST.finditer(module_text):
        body = match.group("body")
        for const in COMMENT_CONST.finditer(module_text):
            body = body.replace("{" + const.group("name") + "}", const.group("value"))
        bodies.append(ESCAPED_BRACE.sub(r"{\1}", body))
    return bodies


def _code_ddl_statements() -> dict[str, str]:
    """根代码渲染后的建表语句：表名 → 语句原文（多语句常量按 `CREATE TABLE` 切分）。"""
    statements: dict[str, str] = {}
    for path in sorted((ROOT / "backend").rglob("*.py")):
        for body in _rendered_sql_constants(path.read_text(encoding="utf-8")):
            for stmt in re.split(r"\n(?=CREATE TABLE IF NOT EXISTS)", body.strip()):
                table = re.match(r"CREATE TABLE IF NOT EXISTS (\w+)", stmt.strip())
                if not table:
                    continue
                name = table.group(1)
                assert name not in statements, f"代码里 {name} 的建表语句重复出现"
                statements[name] = stmt.strip()
    return statements


def _doc_sql_fences(content: str) -> dict[str, str]:
    fences: dict[str, str] = {}
    for match in SQL_FENCE.finditer(content):
        body = match.group("body").strip()
        names = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", body)
        if not names:
            continue
        assert len(names) == 1, f"一个 sql 围栏只能含一张表的建表语句：{names}"
        fences[names[0]] = body
    return fences


def _ddl_columns(statement: str) -> list[tuple[str, str, bool]]:
    """语句 → 有序 `(列名, 类型, 可空)`；索引与约束行不计入。"""
    columns = []
    for line in DDL_COLUMN_LINE.finditer(statement):
        token = line.group("name").upper()
        if token in DDL_NON_COLUMN:
            continue
        columns.append(
            (line.group("name"), line.group("type"), "NOT NULL" not in line.group("rest"))
        )
    return columns


def _balanced_args(text: str, open_index: int) -> str:
    """从 `mapped_column(` 的左括号起取到配对右括号，字符串字面量内的括号不计。"""
    depth = 0
    quote = ""
    for index in range(open_index, len(text)):
        char = text[index]
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[open_index + 1 : index]
    raise AssertionError("mapped_column( 括号未闭合")


def _orm_mapped_columns(models_path: Path, class_name: str) -> list[tuple[str, str, bool]] | None:
    """ORM 声明 → 有序 `(列名, 类型, 可空)`；同级仓库不在位则返回 None（不假红）。"""
    if not models_path.is_file():
        return None
    body = _orm_block(models_path, class_name)
    columns = []
    for match in ORM_COLUMN_HEAD.finditer(body):
        args = _balanced_args(body, match.end() - 1)
        type_match = ORM_TYPE.match(args)
        py_type = type_match.group("py")
        assert py_type in ORM_TYPE_MAP, f"ORM 出现未登记的类型映射：{py_type}（{class_name}.{match.group('name')}）"
        nullable = "nullable=False" not in args and "primary_key=True" not in args
        columns.append(
            (
                match.group("name"),
                ORM_TYPE_MAP[py_type] + (type_match.group("width") or ""),
                nullable,
            )
        )
    return columns


def test_database_design_ddl_matches_code_verbatim():
    """本文五张根侧表的建表语句 ↔ 代码渲染结果逐字相等（ADR 0025 决定 2）。"""
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    statements = _code_ddl_statements()
    assert set(statements) == {"qed_knowledge_point", "qed_llm_calls", *ROOT_PRIVATE_TABLES}
    fences = _doc_sql_fences(content)
    assert set(fences) == set(MASTER_TABLES), "文档 sql 围栏必须覆盖全库 16 张表"
    drifted = sorted(table for table in statements if fences[table] != statements[table])
    assert not drifted, (
        f"文档建表语句与代码不一致的表 {drifted}——本文是可执行 DDL 的设计正本，须逐字相等"
    )


def test_database_design_display_ddl_matches_all_orm_tables():
    """共享、Tracker 与 AF 十一表的展示 DDL ↔ ORM 列名·列序·类型·可空性。"""
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    fences = _doc_sql_fences(content)
    for table, models_path, class_name in ORM_TABLES:
        columns = _orm_mapped_columns(models_path, class_name)
        if columns is None:
            continue
        assert _ddl_columns(fences[table]) == columns, (
            f"{table} 的展示 DDL 与 {class_name} 不一致（schema 变更后须同批随步）"
        )


def test_database_design_table_sections_carry_four_parts():
    """全库 16 表每节四件套齐备：用途、涉及模块、字段明细、建表语句。"""
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    for table in MASTER_TABLES:
        section = _doc_table_section(content, table)
        missing = [part for part in FOUR_PARTS if part not in section]
        assert not missing, f"{table} 小节缺件：{missing}"
        assert "```sql" in section, f"{table} 小节缺建表语句围栏"


def _doc_section(content: str, heading_pattern: str) -> str:
    """按标题正则切出小节正文（到下一个 `##`/`###` 标题为止），使守护不依赖小节编号。"""
    match = re.search(heading_pattern, content, re.MULTILINE)
    assert match, f"database-design.md 未找到小节标题：{heading_pattern}"
    rest = content[match.end() :]
    nxt = re.search(r"^#{2,3} ", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest


def _table_cell_names(section: str, cell: int) -> set[str]:
    """取小节内表格第 cell 列（1 起）里出现的库表名，非表格行与分隔行跳过。"""
    found: set[str] = set()
    for line in section.splitlines():
        cells = line.split("|")
        if len(cells) <= cell or not cells[1].strip() or cells[1].strip().startswith("---"):
            continue
        found.update(n for n in re.findall(r"`(\w+)`", cells[cell]) if TABLE_NAME_RE.match(n))
    return found


def test_database_design_inventory_matrix_and_roles_cover_same_tables():
    """总览、读写矩阵与角色分类覆盖同一表集合（合并行拆分或表族增删时三处同批随步）。"""
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    inventory = set(
        re.findall(r"^\| `(\w+)` \|", _doc_section(content, r"^## 三、全库总览$"), re.MULTILINE)
    )
    matrix = _table_cell_names(_doc_section(content, r"^### 4\.\d+ 读写矩阵$"), 2)
    roles = _table_cell_names(_doc_section(content, r"^### 4\.\d+ 表角色分类$"), 3)
    assert inventory == matrix == roles, (
        f"总览/矩阵/角色分类表集合不一致：仅总览 {sorted(inventory - matrix - roles)}，"
        f"仅矩阵 {sorted(matrix - inventory)}，仅角色 {sorted(roles - inventory)}"
    )
    assert len(inventory) == 16, f"全库总览应为 16 张表（共享 4 + 根私有 3 + af_ 4 + qt_ 5），现状 {len(inventory)}"
    assert {*MASTER_TABLES, "af_books", "qt_books"} <= inventory


def test_shared_write_boundaries_match_accepted_cross_project_contracts():
    content = (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8")
    knowledge_row = next(
        line for line in content.splitlines() if line.startswith("| 共享 | `qed_knowledge_point`")
    )
    ledger_row = next(
        line for line in content.splitlines() if line.startswith("| 共享 | `qed_llm_calls`")
    )
    assert "课程级 outline" in knowledge_row
    assert "当前唯一写者" not in knowledge_row
    assert "生产账由 8900" in ledger_row
    assert "隔离测试" in ledger_row

    total = (ARCHITECTURE / "four-service-architecture.md").read_text(encoding="utf-8")
    assert "课程级窄写" in total
    assert "三项目在各自模型调用链直写" not in total


def test_af_operation_kp_batch_semantics_match_current_writer():
    section = _doc_table_section(
        (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8"),
        "af_operations",
    )
    assert "kp 批次行＝`gen_batch`" in section
    assert "kp 相关行＝node_id" not in section
    assert "index 无写入口" in section


def test_tracker_llm_audit_fallback_is_disclosed_as_noncanonical():
    section = _doc_section(
        (ARCHITECTURE / "database-design.md").read_text(encoding="utf-8"),
        r"^### 7\.4 建表与幂等维护$",
    )
    assert "qed_llm_calls" in section
    assert "兼容兜底" in section
    assert "不是设计正本" in section
