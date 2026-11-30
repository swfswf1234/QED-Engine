"""
模块职责：守护 8900 端点清单、总表、声明计数与关键端点语义契约。
设计关联（DesignRef）：docs/standards/code-standards.md
实现状态：Current
被测代码：docs/architecture/api-contracts.md、backend/qed_engine/api
守护面：架构与设计追溯
失效后果：端点契约漏写或遗漏登记，前端按文档联调时出现 404 或文档漂移
"""

import ast
import re
from collections import Counter
from pathlib import Path

from fastapi import FastAPI

ROOT = Path(__file__).resolve().parents[2]
API_DOC = ROOT / "docs" / "architecture" / "api-contracts.md"

HEADING = re.compile(r"^#{2,4}\s+(GET|POST|PUT|PATCH|DELETE)\s+(\S+)")
TABLE_CELL = re.compile(r"^\|\s+(GET|POST|PUT|PATCH|DELETE)\s+(\S+)\s+\|")
PLACEHOLDER = re.compile(r"\{[^}]*\}")
REGISTRY_BLOCK = re.compile(
    r"<!-- endpoint-registry:start -->\n(.*?)<!-- endpoint-registry:end -->", re.DOTALL
)
REGISTRY_ROW = re.compile(
    r"^\|\s*(GET|POST|PUT|PATCH|DELETE)\s*\|\s*(\S+)\s*\|\s*([①②③④⑤⑥])\s*\|\s*(在用|过渡)\s*\|\s*$"
)
DECLARED_TOTAL = re.compile(r"共\s*(\d+)\s*端点")
DECLARED_CATEGORY = re.compile(
    r"^\|\s*([①②③④⑤⑥])\s+[^|]+\|[^|]+\|\s*(\d+)\s*\|\s*$", re.MULTILINE
)


def _normalize(path: str) -> str:
    """占位符参数名不参与比较（{book_id} 与 {id} 视为同一）。"""
    return PLACEHOLDER.sub("{}", re.sub(r"\s+", "", path))


def _expand_union(path: str) -> list[str]:
    """展开路径段并集写法（如 services/{name}/start|stop|restart 展开为三条）。"""
    if "|" not in path:
        return [path]
    base, _, rest = path.partition("|")
    prefix = base.rsplit("/", 1)[0] + "/"
    segments = (base.rsplit("/", 1)[1] + "|" + rest).split("|")
    return [prefix + segment for segment in segments]


def _app_endpoints(app: FastAPI) -> set[tuple[str, str]]:
    return {
        (method, _normalize(route.path))
        for route in app.routes
        for method in getattr(route, "methods", set())
        if method in {"GET", "POST", "PUT", "PATCH", "DELETE"}
        and route.path.startswith("/api/v1")
    }


def _openapi_endpoints(app: FastAPI) -> set[tuple[str, str]]:
    schema = app.openapi()
    return {
        (method.upper(), _normalize(path))
        for path, operations in schema["paths"].items()
        for method in operations
        if method.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE"}
        and path.startswith("/api/v1")
    }


def test_endpoint_detector_reads_runtime_routes_and_openapi() -> None:
    app = FastAPI()

    @app.get("/api/v1/runtime/{item_id}")
    def runtime_route(item_id: str) -> dict[str, str]:
        return {"item_id": item_id}

    app.add_api_route(path="/api/v1/runtime/{item_id}", endpoint=lambda: None, methods=["POST"])
    expected = {("GET", "/api/v1/runtime/{}"), ("POST", "/api/v1/runtime/{}")}
    assert _app_endpoints(app) == expected
    assert _openapi_endpoints(app) == expected


def _code_endpoints() -> set[tuple[str, str]]:
    return _app_endpoints(_contract_app())


def _contract_app() -> FastAPI:
    from qed_engine.api import control, tracker
    from qed_engine.api.axiom import router as axiom_router
    from qed_engine.api.domain_explore import router as domain_explore_router
    from qed_engine.api.explore import router as explore_router
    from qed_engine.api.learn import router as learn_router
    from qed_engine.api.retrieval import create_retrieval_router
    from qed_engine.clients.axiom_client import AxiomClient
    from qed_engine.clients.tracker_client import TrackerClient
    from qed_engine.services.retrieval import RetrievalService, SecureHttpsFetcher

    app = FastAPI(title="QED-Engine route contract")
    app.state.tracker_client = TrackerClient(base_url="http://tracker.test")
    app.state.axiom_client = AxiomClient(base_url="http://axiom.test")
    app.state.retrieval_service = RetrievalService(SecureHttpsFetcher())
    app.include_router(create_retrieval_router(app.state.retrieval_service))
    app.include_router(control.router)
    app.include_router(tracker.router)
    app.include_router(axiom_router)
    app.include_router(explore_router)
    app.include_router(domain_explore_router)
    app.include_router(learn_router)
    return app


def test_contract_app_router_assembly_matches_production_entry() -> None:
    source = (ROOT / "backend" / "qed_engine" / "api" / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    create_app = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "create_app"
    )
    includes = [
        ast.unparse(node.args[0])
        for node in ast.walk(create_app)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "include_router"
        and node.args
    ]
    assert includes == [
        "create_retrieval_router(app.state.retrieval_service)",
        "control_router",
        "tracker_router",
        "axiom_router",
        "explore_router",
        "domain_explore_router",
        "learn_router",
    ]


def test_runtime_routes_and_openapi_are_identical() -> None:
    app = _contract_app()
    assert _app_endpoints(app) == _openapi_endpoints(app)
    assert len(_app_endpoints(app)) == 142


def _doc_endpoints() -> set[tuple[str, str]]:
    endpoints = set()
    content = API_DOC.read_text(encoding="utf-8")
    for raw_line in content.splitlines():
        line = raw_line.replace("`", "")
        match = HEADING.match(line)
        if match:
            method, path = match.group(1), match.group(2)
            for variant in _expand_union(path):
                endpoints.add((method, _normalize(variant)))
            continue
        match = TABLE_CELL.match(line)
        if match:
            method, path = match.group(1), match.group(2)
            if not path.startswith("/api/v1"):
                path = "/api/v1" + path  # 表格行省略前缀
            for variant in _expand_union(path):
                endpoints.add((method, _normalize(variant)))
    return endpoints


def test_documented_endpoints_match_implemented_endpoints():
    documented = _doc_endpoints()
    implemented = _code_endpoints()

    missing_in_doc = sorted(implemented - documented)
    ghost_in_doc = sorted(documented - implemented)
    assert not missing_in_doc, (
        f"以下端点已实现但 api-contracts.md 未登记（新增端点须同步文档）：\n{missing_in_doc}"
    )
    assert not ghost_in_doc, (
        f"以下端点在 api-contracts.md 已登记但代码不存在（删端点须同步文档）：\n{ghost_in_doc}"
    )
    assert documented, "api-contracts.md 未解析到任何端点"
    assert implemented, "backend/qed_engine/api 未解析到任何路由"


def _registry_rows() -> list[tuple[str, str, str, str]]:
    content = API_DOC.read_text(encoding="utf-8")
    block = REGISTRY_BLOCK.search(content)
    assert block, "api-contracts.md 缺少端点总表哨兵区（endpoint-registry）"
    rows = []
    for line in block.group(1).splitlines():
        match = REGISTRY_ROW.match(line.strip())
        if match:
            rows.append(match.groups())
    return rows


def test_registry_table_matches_implemented_endpoints():
    """端点总表（哨兵区）与代码路由独立二次比对：正文写了标题但漏登总表也是漂移。"""
    rows = _registry_rows()
    assert rows
    registry = {(method, _normalize(path)) for method, path, _domain, _status in rows}
    assert len(rows) == len(registry), "端点总表存在重复方法／路径行"
    implemented = _code_endpoints()

    missing_in_registry = sorted(implemented - registry)
    ghost_in_registry = sorted(registry - implemented)
    assert not missing_in_registry, (
        f"以下端点已实现但「端点总表」缺行：\n{missing_in_registry}"
    )
    assert not ghost_in_registry, (
        f"以下端点在「端点总表」登记但代码不存在：\n{ghost_in_registry}"
    )
    for method, path, domain, status in rows:
        assert path.startswith("/api/v1"), f"总表路径必须带 /api/v1 前缀：{method} {path}"
        assert domain in "①②③④⑤⑥"
        assert status in {"在用", "过渡"}


def test_paper_books_endpoint_documents_semantic_contract():
    content = API_DOC.read_text(encoding="utf-8")
    match = re.search(
        r"^#### `GET /api/v1/papers/books`\n(.*?)(?=^#{2,4} |\Z)",
        content,
        re.MULTILINE | re.DOTALL,
    )
    assert match, "api-contracts.md 缺少论文书行枚举端点正文"
    section = match.group(1)
    required_clauses = {
        "用途": "发现论文书行枚举",
        "消费方": "8903 领域论文栏",
        "上游": "8901 `GET /api/v1/books`",
        "读写": "只读",
        "查询参数": "`domain_id`（可选）、`course_id`（可选）",
        "返回": "200 `QtBook.to_dict()` 全列数组",
        "错误": "503",
        "生命周期": "在用",
    }
    missing = []
    for label, expected in required_clauses.items():
        clause = re.search(
            rf"^\*\*{re.escape(label)}：\*\*\s*(.+)$",
            section,
            re.MULTILINE,
        )
        if clause is None or expected not in clause.group(1):
            missing.append(label)
    assert not missing, f"论文书行枚举端点缺少语义契约字段：{missing}"


def test_knowledge_confirm_endpoint_documents_request_body():
    content = API_DOC.read_text(encoding="utf-8")
    match = re.search(
        r"^#### `POST /api/v1/knowledge/\{knowledge_id\}/confirm`\n(.*?)(?=^#{2,4} |\Z)",
        content,
        re.MULTILINE | re.DOTALL,
    )
    assert match, "api-contracts.md 缺少教程确认端点正文"
    section = match.group(1)
    required_fields = (
        "textbook_ref",
        "exercise_ref",
        "textbook_intro",
        "exercise_intro",
    )
    missing = [field for field in required_fields if f"`{field}`" not in section]
    assert not missing, f"教程确认端点请求体缺少字段：{missing}"
    assert "无 body" not in section, "教程确认端点存在可选 JSON 请求体，不得声明为无 body"


def test_book_registration_and_download_transitions_use_download_state():
    content = API_DOC.read_text(encoding="utf-8")
    register = re.search(
        r"^#### `POST /api/v1/books/\{book_id\}/register`\n(.*?)(?=^#{2,4} |\Z)",
        content,
        re.MULTILINE | re.DOTALL,
    )
    assert register, "api-contracts.md 缺少书籍原地登记端点正文"
    section = register.group(1)
    assert "holding=owned + file_path + download_state=downloaded" in section
    assert "`status` 不变" in section
    assert "status=downloaded" not in section

    transitions = {
        "start": "download_state none/failed → downloading，status 须为 decided",
        "fail": "download_state downloading → failed，holding 仍 missing",
        "verify": "download_state downloaded → verified",
        "cancel": "download_state downloading → none，status 保持 decided",
    }
    for operation, transition in transitions.items():
        endpoint = re.search(
            rf"^#### `POST /api/v1/books/\{{book_id\}}/{operation}`\n(.*?)(?=^#{{2,4}} |\Z)",
            content,
            re.MULTILINE | re.DOTALL,
        )
        assert endpoint, f"api-contracts.md 缺少书籍 {operation} 端点正文"
        assert transition in endpoint.group(1), f"{operation} 未按 download_state 描述"


def test_af_read_faces_use_visible_version_and_disclose_manifest_writeback():
    content = API_DOC.read_text(encoding="utf-8")
    pages = re.search(
        r"^\| `GET /books/\{book_id\}/pages` \|(.*)$",
        content,
        re.MULTILINE,
    )
    assert pages, "api-contracts.md 缺少 AF 页清单端点"
    page_row = pages.group(1)
    assert "可见读面版本" in page_row
    assert "已解析页最多" in page_row
    assert "并列时优先" in page_row
    assert "未激活＝书目录根" not in page_row

    manifest = re.search(
        r"^\| `GET /books/\{book_id\}/manifest` \|(.*)$",
        content,
        re.MULTILINE,
    )
    assert manifest, "api-contracts.md 缺少 AF manifest 端点"
    manifest_row = manifest.group(1)
    assert "写回" in manifest_row
    assert "manifest.json" in manifest_row


def _declared_endpoint_counts() -> tuple[int, dict[str, int]]:
    content = API_DOC.read_text(encoding="utf-8")
    total_match = DECLARED_TOTAL.search(content)
    assert total_match, "api-contracts.md 未声明端点总数"
    categories = {
        domain: int(count)
        for domain, count in DECLARED_CATEGORY.findall(content)
    }
    return int(total_match.group(1)), categories


def test_declared_endpoint_counts_match_registry_and_code():
    rows = _registry_rows()
    declared_total, declared_categories = _declared_endpoint_counts()
    actual_categories = dict(Counter(domain for _method, _path, domain, _status in rows))
    assert (declared_total, declared_categories) == (len(rows), actual_categories), (
        "api-contracts.md 端点总数／分类计数与总表不一致："
        f"声明={declared_total}/{declared_categories}，实际={len(rows)}/{actual_categories}"
    )
    assert len(rows) == len(_code_endpoints())
