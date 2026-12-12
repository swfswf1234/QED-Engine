"""QED-Engine 后端 API 入口：三域组装（控制域 control / 数据域·Tracker tracker）。

对外契约见 docs/architecture/api-contracts.md（配置/数据域/服务域/监控诊断）与
docs/design/service-hosting.md（/services）；三域组织见 docs/architecture/backend-architecture.md。
LLM 供应商可达性与 MySQL 连接为启动自检（ARCH-014：/config/llm-status 端点已删除，
database 端点只读启动快照）。

设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_api.py
"""

import logging
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from qed_engine import __version__
from qed_engine.api import control as api_control
from qed_engine.api.axiom import router as axiom_router
from qed_engine.api.control import router as control_router
from qed_engine.api.retrieval import create_retrieval_router
from qed_engine.api.tracker import router as tracker_router
from qed_engine.clients.axiom_client import AxiomClient
from qed_engine.clients.tracker_client import TrackerClient
from qed_engine.config import Settings
from qed_engine.services.llm import call_log as llm_call_log
from qed_engine.services.retrieval import RetrievalService, SecureHttpsFetcher
from qed_engine.services.service_manager import configure as configure_services
from qed_engine.services.taxonomy import TaxonomyIndex

logger = logging.getLogger("qed_engine")


def _ensure_event_log_handler() -> None:
    """事件账落点（ARCH-028 真机观测 2026-09-23）：uvicorn 不给 root 挂 handler，

    qed_engine.* 的 INFO 日志（模型监督事件/恢复尝试/掉线诊断包）会被 logging 兜底
    静默丢弃（lastResort 只放 WARNING+ 进 stderr）。幂等挂 stderr INFO handler——
    8900 由服务托管启动时 stderr 并入 logs/config.log，事件账 v1「走 8900 日志」由此成立。
    每次 create_app 重建 handler 并绑定当前 sys.stderr（测试 capsys 依赖该语义）。
    """
    eng = logging.getLogger("qed_engine")
    for h in list(eng.handlers):
        if getattr(h, "qed_engine_stream", False):
            eng.removeHandler(h)
    h = logging.StreamHandler(sys.stderr)
    h.setLevel(logging.INFO)
    h.setFormatter(logging.Formatter("%(levelname)s: %(name)s: %(message)s"))
    h.qed_engine_stream = True
    eng.addHandler(h)
    # 级别同批设到包级 logger：只挂 handler 不设级别时，未显式设过级别的子 logger
    # （如 control.py 的 qed_engine.llm）仍按 root 的 WARNING 过滤，INFO 到不了 handler
    # （DEFECT-008 ② 真机复现：槽位启停失败原因传了 log 也不落事件账）
    if eng.level == logging.NOTSET or eng.level > logging.INFO:
        eng.setLevel(logging.INFO)


def _startup_db_check(settings: Settings) -> dict:
    """启动自检：真实连接 qed 库一次（3s 超时），结果为 /config/database 的启动快照。

    未配置密码不探测（reachable=false, reason=未配置）；密码绝不下发。
    """
    configured = settings.qed_db_password.get_secret_value() != ""
    reachable, reason = (False, "未配置") if not configured else api_control._probe_mysql(settings)
    return {"configured": configured, "reachable": reachable, "reason": reason}


def _startup_llm_check(settings: Settings) -> None:
    """启动自检：对 QED_API_PROVIDER 对应供应商探测一次（免费 models 接口，5s 超时）。

    密钥只出现在探测请求头，绝不进入日志（ARCH-014：按需探测端点已删除）。
    """
    provider = settings.qed_api_provider
    api_key = settings.resolved_api_key()
    if not api_key:
        return
    reachable, reason = api_control._probe_llm(provider, api_key, api_control.PROBE_URLS[provider])
    logger.info("启动自检：%s LLM 可达=%s（%s）", provider, reachable, reason)


def create_app(
    settings: Settings | None = None,
    tracker_client: TrackerClient | None = None,
    axiom_client: AxiomClient | None = None,
    learn_store: object | None = None,
    knowledge_store: object | None = None,
    practice_store: object | None = None,
) -> FastAPI:
    """组装 API；测试可注入确定性 Settings 与 8901/8902 客户端（MockTransport）。

    learn_store：学习域存储注入点（测试用 InMemoryLearnStore，隔离铁律）；
    缺省 None 时由首个 /learn 课程请求懒建 qe_* 三表并挂载 MySQL 存储（判例 qed_llm_calls）。
    knowledge_store：M5 知识点两表存储注入点（测试用 InMemoryKnowledgeStore）；
    缺省 None 时由首个 /learn 知识点请求懒建两表并挂载（判例 qed_llm_calls）。
    """
    # 配置 qed_engine.services 日志级别：探测失败等诊断信息需要 DEBUG 可见
    _ensure_event_log_handler()
    logging.getLogger("qed_engine.services").setLevel(logging.DEBUG)
    resolved = settings or Settings()

    app = FastAPI(title="QED-Engine Backend", version=__version__)
    app.state.settings = resolved
    app.state.db_status = _startup_db_check(resolved)
    _startup_llm_check(resolved)
    app.state.tracker_client = tracker_client or TrackerClient(base_url=resolved.qed_tracker_url, settings=resolved)
    app.state.axiom_client = axiom_client or AxiomClient(base_url=resolved.qed_axiom_url)
    from qed_engine.services.explore_sessions import ExploreSessionManager

    # 测试注入 tracker_client（MockTransport）时 dry-run 复用同一客户端；
    # 生产环境由 manager 自建长超时客户端（LLM 管线数分钟）
    app.state.explore_sessions = ExploreSessionManager(
        resolved,
        tracker_client=app.state.tracker_client,
        dry_run_client=tracker_client,
    )
    # 领域探索原生任务登记表（domain_id → task_id，内存态；8901 侧任务存活不受影响）
    app.state.domain_explore_tasks = {}
    # 学习域存储（M-1）：测试注入内存实现；生产由首个 /learn 课程请求懒建三表并挂载
    # （api/learn.py 内，建表失败按 LEARN_MOUNT_RETRY_SECONDS 短窗重试，判例 qed_llm_calls）。
    # 启动路径不触碰 MySQL，保测试与真实库隔离。
    app.state.learn_store = learn_store
    # M5 知识点两表存储：测试注入内存实现；生产由首个请求懒建表挂载（api/learn.py 内，
    # 建表失败按 KNOWLEDGE_MOUNT_RETRY_SECONDS 短窗重试）
    app.state.knowledge_store = knowledge_store
    app.state.practice_store = practice_store
    configure_services(resolved)
    try:
        llm_call_log.ensure_table(resolved)
        llm_call_log.ensure_columns(resolved)
        llm_call_log.ensure_comments(resolved)
        llm_call_log.ensure_indexes(resolved)
    except Exception as exc:  # 数据库不可达：降级日志，不阻塞启动
        logger.warning("qed_llm_calls 建表/列/注释/索引补齐跳过（数据库不可达）：%s", type(exc).__name__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            # 全局端口规划（ADR 0002）：8900 配置中心 / 8901 QED-Tracker /
            # 8902 Axiom-Flow / 8903 前端；8000 为 Axiom-Flow 迁移前兼容
            "http://127.0.0.1:8000",
            "http://localhost:8000",
            "http://127.0.0.1:8900",
            "http://localhost:8900",
            "http://127.0.0.1:8901",
            "http://localhost:8901",
            "http://127.0.0.1:8902",
            "http://localhost:8902",
            "http://127.0.0.1:8903",
            "http://localhost:8903",
        ],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 共享检索：代理由配置中心 QED_HTTP_PROXY 决定（空=直连并保留公网 IP 校验；
    # 非空=经代理出网，由代理解析目标）。2026-12-02 REQ-175 第一步。
    # 本地分类表索引（D4，2026-12-12 用户授权进生产）：只读 dataset/raw/reference-taxonomies/，
    # 目录缺失时索引为空，检索照常走网络腿（不因数据根未就位而启动失败）。
    taxonomy_index = TaxonomyIndex.load(Path(resolved.data_root_path) / "raw" / "reference-taxonomies")
    app.state.retrieval_service = RetrievalService(
        SecureHttpsFetcher(proxy=resolved.qed_http_proxy), taxonomy=taxonomy_index
    )
    app.include_router(create_retrieval_router(app.state.retrieval_service))
    app.include_router(control_router)
    app.include_router(tracker_router)
    app.include_router(axiom_router)
    from qed_engine.api.domain_explore import router as domain_explore_router
    from qed_engine.api.explore import router as explore_router
    from qed_engine.api.learn import router as learn_router
    from qed_engine.services.llm import supervisor as llm_supervisor

    # 本地模型监督器（ARCH-028）：观测型常驻线程（先等一个周期再首探测）；
    # QED_MODEL_SUPERVISOR=false 或测试注入关闭时不建（健康字段留空）
    if resolved.qed_model_supervisor:
        app.state.model_supervisor = llm_supervisor.ModelSupervisor(resolved)
        app.state.model_supervisor.start()
    else:
        app.state.model_supervisor = None

    app.include_router(explore_router)
    app.include_router(domain_explore_router)
    app.include_router(learn_router)
    return app


app = create_app()
