"""控制域路由：服务域 /services + 配置四端点 + 监控诊断（/logs、/monitor/*、/self-restart）。

能力在 services/（service_manager.py / log_viewer.py / monitor.py），本模块只做参数解析、
领域异常 → HTTP 映射与 app.state 缓存访问。对外路径与错误语义保持既有契约不变。
LLM 供应商可达性与 MySQL 连接为 8900 **启动自检**（create_app 时探测一次，见
api/main.py），本模块保留探测函数供启动检查引用；/config/llm-status 端点已删除（ARCH-014）。

设计关联（DesignRef）：docs/architecture/api-contracts.md
（服务域契约见 docs/design/service-hosting.md；三域组织见 docs/architecture/backend-architecture.md；
LLM 网关端点契约见 docs/design/llm-gateway.md）
实现状态：Current
关联测试：tests/test_api.py、tests/test_log_viewer.py、tests/test_monitor.py、tests/test_self_restart.py、
tests/test_llm_endpoints.py
"""

import base64
import binascii
import logging
import threading
import time

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from qed_engine import __version__
from qed_engine.api.schemas import (
    CallLogItem,
    CallsResponse,
    DatabaseResponse,
    GpuStatus,
    HealthResponse,
    KeysResponse,
    LlmCallResponse,
    LlmEmbeddingRequest,
    LlmEmbeddingResponse,
    LlmTestResponse,
    LlmTextRequest,
    LlmVisionRequest,
    LogsResponse,
    MineruStatus,
    ModelRoute,
    ModelSelectRequest,
    ModelsResponse,
    QwenStatus,
    ReviewCallRequest,
    ReviewCallResponse,
    SlotMonitorResponse,
    SlotStatus,
)
from qed_engine.config import Settings

# service_manager 经模块属性访问（DEFECT-001）：_probe_http/_MANAGED/_start/_stop 是
# 测试注入点，from-import 会绑定旧函数引用导致 patch 失效；动态取模块属性保持可替换性。
from qed_engine.services import service_manager as sm
from qed_engine.services.llm import call_log as llm_call_log
from qed_engine.services.llm import clients as llm_clients
from qed_engine.services.llm import gateway as llm_gateway
from qed_engine.services.llm import model_manager as mm
from qed_engine.services.llm import registry as llm_registry
from qed_engine.services.llm import runtimes as llm_runtimes
from qed_engine.services.log_viewer import LogError, read_log
from qed_engine.services.monitor import (
    probe_gpu,
    probe_memory,
    probe_mineru,
    probe_qwen,
    probe_slot,
)
from qed_engine.services.service_manager import (
    ServiceError,
    get_specs,
    require_service,
    restart_self,
    service_status,
)

# LLM 可达性探测（启动自检用）：调各供应商 models 列表接口（免费、无 token 消耗），5s 超时。
PROBE_URLS = {
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1/models",
    "glm": "https://open.bigmodel.cn/api/paas/v4/models",
    "deepseek": "https://api.deepseek.com/models",
}
PROBE_TIMEOUT_SECONDS = 5.0

# MySQL 连接探测（启动自检用）：真实认证（pymysql），3s 超时；密码绝不下发。
DB_PROBE_TIMEOUT_SECONDS = 3.0

router = APIRouter(prefix="/api/v1", tags=["control"])


class ActionResponse(BaseModel):
    name: str
    status: str
    pid: int | None = None


def _service_call(fn, *args, **kwargs):
    """执行能力层调用并映射 ServiceError → HTTPException（404/409/500）。"""
    try:
        return fn(*args, **kwargs)
    except ServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/services")
def list_services() -> dict:
    """三服务状态快照，同步返回（service-hosting.md 契约）。

    顶层 `db_name` 与每单元 `db_name`/`db_source`/`db_mismatch` 承载库名一致性口径
    （DEFECT-015 S2）：单元字段只透出库名，不含主机、用户与口令。
    """
    return {
        "services": [service_status(spec) for spec in get_specs().values()],
        "db_name": sm.root_db_name(),
    }


@router.post("/services/{name}/start", response_model=ActionResponse)
def start_service(name: str) -> ActionResponse:
    """启动服务，后台托管；config 单元 409（不可经自身启停）。"""

    def _run():
        spec = require_service(name)
        if spec.name == "config":
            raise ServiceError("config（8900 自身）不可经控制中心启停")
        return ActionResponse(**sm._start(spec))

    return _service_call(_run)


@router.post("/services/{name}/stop", response_model=ActionResponse)
def stop_service(name: str) -> ActionResponse:
    """优雅停止：CTRL_BREAK 到进程组，5s 宽限后强杀兜底；config 单元 409。"""

    def _run():
        spec = require_service(name)
        if spec.name == "config":
            raise ServiceError("config（8900 自身）不可经控制中心启停")
        return ActionResponse(**sm._stop(spec))

    return _service_call(_run)


@router.post("/services/{name}/restart", response_model=ActionResponse)
def restart_service(name: str) -> ActionResponse:
    """先停后启（复用 stop → start 语义）；config 单元 409。

    生命周期脚本单元（tracker/web）：运行中（托管记录或端口探测在线，含外部/脚本手动
    启动）即先经脚本停止——脚本幂等，未托管但在线时同样生效（REQ-017① 契约）；离线则
    直接启动。Popen 单元维持原语义：仅托管记录存在时先停后启。
    """

    def _run():
        spec = require_service(name)
        if spec.name == "config":
            raise ServiceError("config（8900 自身）不可经控制中心启停")

        if spec.lifecycle_script:
            if sm._MANAGED.get(spec.name) is not None or sm._probe_http(spec.port):
                sm._stop(spec)
        else:
            if sm._MANAGED.get(spec.name) is not None:
                sm._stop(spec)
        return ActionResponse(**sm._start(spec))

    return _service_call(_run)


# --- 本地模型端点族（Task 5，2026-09-06；PLAN-046 槽位化泛化 + v3 五字段卡）---
# 路径用槽位名：/models/{text|vision}（2026-09-16），旧名 qwen/mineru 经 SLOT_ALIASES
# 兼容（deprecated）。槽位来源（manifest.source > QED_API_SELECT）= api 时本地模型无启停
# 语义 → 409；未知槽位 → 404。GET /models/{slot} 为控制台五字段卡数据源
# （来源/渠道/身份/备注/可用性 + 三个下拉）；POST /models/{slot}/select 写运行态
# manifest source/runtime/active。动作经 model_manager.operate_model（单活仲裁，见 model_manager.py），
# **后台线程派发、立即返回**（BUGFIX-010：模型加载可达分钟级，同步阻塞会击穿前端超时；
# 契约本意即派发即返回 starting，收敛由前端轮询 ready 判定）。同槽位操作进行中 → 409。


def _require_local_source(settings: Settings, name: str) -> None:
    """槽位来源 = api 时本地模型不支持启停（仅测试）→ 409（v3：按槽位生效来源判定）。"""
    slot = mm.SLOT_ALIASES.get(name, name)
    if slot in mm.SLOTS and llm_registry.configured_source(settings, slot) != "local":
        raise HTTPException(status_code=409, detail="该槽位为 api 来源，本地模型仅支持测试")


def _model_action(fn):
    """执行模型动作并映射 ValueError（未知 name/op）→ 404、_ModelOpBusy（同槽位进行中）→ 409。"""
    try:
        return fn()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except _ModelOpBusy as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


LOG = logging.getLogger("qed_engine.llm")

_MODEL_OP_LOCK = threading.Lock()
_MODEL_OP_INFLIGHT: set[str] = set()


class _ModelOpBusy(Exception):
    """槽位已有操作进行中（路由层映射 409）。"""


def _dispatch_model_op(settings: Settings, name: str, op: str) -> None:
    """槽位启停后台派发：槽位校验与 in-flight 登记同步完成，操作本体进守护线程。

    未知槽位抛 ValueError（路由映射 404，不进入后台）；同槽位并发操作抛 _ModelOpBusy
    （409）。后台异常只记日志——响应已发出，前端以轮询 GET /models/{slot} ready 收敛判成败。
    操作过程与 runtime 失败原因经 `log` 一并入日志（DEFECT-008 ②：不传 log 时 model_manager
    的「start 槽位 … 失败：<原因>」落 _noop_log，界面上只剩超时猜测）。
    """
    slot = mm.SLOT_ALIASES.get(name, name)
    if slot not in mm.SLOTS:
        raise ValueError(f"未知模型槽位：{name}（支持 text / vision，旧名 qwen / mineru 过渡期可用）")
    with _MODEL_OP_LOCK:
        if slot in _MODEL_OP_INFLIGHT:
            raise _ModelOpBusy(f"槽位 {slot} 操作进行中，请等待收敛后再试")
        _MODEL_OP_INFLIGHT.add(slot)

    def _log(msg: str) -> None:
        LOG.info("模型槽位操作 slot=%s op=%s：%s", slot, op, msg)

    def _run() -> None:
        try:
            mm.operate_model(name, op, settings, log=_log)
        except Exception:
            LOG.exception("模型槽位操作后台失败：%s %s", slot, op)
        finally:
            with _MODEL_OP_LOCK:
                _MODEL_OP_INFLIGHT.discard(slot)

    threading.Thread(target=_run, daemon=True, name=f"model-op-{slot}-{op}").start()


@router.post("/models/{name}/start", response_model=ActionResponse)
def model_start(name: str, request: Request) -> ActionResponse:
    """启动本地模型槽位（name=text/vision；旧名 qwen/mineru 过渡）；槽位来源 api → 409；派发即返回。"""
    settings = request.app.state.settings

    def _run():
        _require_local_source(settings, name)
        _dispatch_model_op(settings, name, "start")
        return ActionResponse(name=name, status="starting")

    return _model_action(_run)


@router.post("/models/{name}/stop", response_model=ActionResponse)
def model_stop(name: str, request: Request) -> ActionResponse:
    """停止本地模型槽位（lmstudio=卸载模型保留 server；docker=停脚本）；槽位来源 api → 409；派发即返回。"""
    settings = request.app.state.settings

    def _run():
        _require_local_source(settings, name)
        _dispatch_model_op(settings, name, "stop")
        return ActionResponse(name=name, status="stopping")

    return _model_action(_run)


@router.post("/models/{name}/restart", response_model=ActionResponse)
def model_restart(name: str, request: Request) -> ActionResponse:
    """重启本地模型槽位（先停后启，单活仲裁见 model_manager）；槽位来源 api → 409；派发即返回。"""
    settings = request.app.state.settings

    def _run():
        _require_local_source(settings, name)
        _dispatch_model_op(settings, name, "restart")
        return ActionResponse(name=name, status="starting")

    return _model_action(_run)


@router.post("/models/{name}/select", response_model=ActionResponse)
def model_select(name: str, payload: ModelSelectRequest, request: Request) -> ActionResponse:
    """槽位运行态选择（控制台五字段卡）：写 manifest source / runtime / active（至少一项）。

    text/vision 槽位支持（经旧名别名）；embedding 无运行态 manifest → 404；
    未知槽位/身份 → 404；source/runtime 非法取值或三项全空 → 422。
    """

    def _run():
        slot = mm.SLOT_ALIASES.get(name, name)
        if payload.source is None and payload.runtime is None and payload.model is None:
            raise HTTPException(status_code=422, detail="至少提供 source / runtime / model 之一")
        if payload.source is not None and payload.source not in llm_registry.SOURCES:
            raise HTTPException(
                status_code=422, detail=f"未知来源：{payload.source}（仅支持 api / local）")
        if payload.runtime is not None and payload.runtime not in (*llm_registry.LOCAL_RUNTIMES, "default"):
            raise HTTPException(
                status_code=422, detail=f"未知本地渠道：{payload.runtime}（仅支持 lmstudio / llamacpp / docker / default）")
        llm_registry.set_manifest_state(
            slot, source=payload.source, runtime=payload.runtime, active=payload.model)
        return ActionResponse(name=slot, status="selected")

    return _model_action(_run)


@router.get("/models/{name}", response_model=SlotStatus)
def model_status(name: str, request: Request) -> SlotStatus:
    """槽位状态（控制台五字段卡数据源）：来源 / 渠道 / 身份 / 备注 / 可用性 / 三个下拉。

    api 来源 ready=API_KEY 已配置、渠道=direct；local 来源 ready=绑定模型探针就绪。
    未知槽位 → 404。
    """
    settings = request.app.state.settings
    slot = mm.SLOT_ALIASES.get(name, name)
    if slot not in llm_registry.SLOTS:
        raise HTTPException(status_code=404, detail=f"未知模型槽位：{name}（支持 text / vision / embedding）")
    resolved = llm_registry.resolve(settings)[slot]
    ident = llm_registry.IDENTITIES.get(resolved.identity)
    source = llm_registry.configured_source(settings, slot)
    if source == "api":
        runtime = ""
        ready = settings.api_configured
        model_options = llm_registry.slot_model_options(slot, "api")
    else:
        runtime = llm_registry.slot_runtime(settings, slot)
        binding = llm_registry.local_binding(settings, slot)
        ready = bool(binding) and llm_runtimes.get_runtime(binding[0]).probe(settings, binding[1])
        model_options = llm_registry.slot_model_options(slot, "local", runtime)
    if resolved.error:
        availability = "不可用"
    elif ready:
        availability = "可用"
    else:
        availability = "未就绪"
    # 监督器健康观测（ARCH-028 W1）：availability 语义不变（控制台零改动），
    # degraded 等新态由 health_state 承载（仪表盘状况卡消费）
    supervisor_obj = getattr(request.app.state, "model_supervisor", None)
    snap = supervisor_obj.snapshot(slot) if supervisor_obj is not None else {}
    return SlotStatus(
        slot=slot, source=source,
        channel="direct" if source == "api" else runtime,
        runtime=runtime, identity=resolved.identity, model=resolved.model,
        provider=resolved.provider, base_url=resolved.base_url,
        description=ident.description if ident else "",
        ready=ready, availability=availability,
        health_state=snap.get("state", ""), health_reason=snap.get("reason", ""),
        gpu_visible=snap.get("gpu_visible"), last_flip=snap.get("last_flip", ""),
        source_options=llm_registry.slot_source_options(slot),
        channel_options=llm_registry.slot_channel_options(slot),
        options=[
            {"value": i.name, "label": i.display_label, "description": i.description}
            for i in model_options
        ],
        notes=resolved.notes, error=resolved.error,
    )


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="qed-engine-config", version=__version__)


@router.get("/config/models", response_model=ModelsResponse)
def models(request: Request) -> ModelsResponse:
    """模型路由表：按 QED_API_PROVIDER 路由，返回解析后生效模型（厂商默认兜底）。"""
    resolved: Settings = request.app.state.settings
    provider = resolved.qed_api_provider
    text_model = llm_clients.resolve_text(provider, resolved.qed_model)[1]
    vision = llm_clients.resolve_vision(provider, resolved.qed_ocr_model)
    return ModelsResponse(
        default=ModelRoute(
            model=text_model,
            provider=provider,
            configured=resolved.api_configured,
        ),
        ocr=ModelRoute(
            model=vision[1] if vision else "（无视觉）",
            provider=provider,
            configured=resolved.api_configured,
        ),
        embedding=ModelRoute(
            model=resolved.qed_embedding_model,
            provider=provider,
            configured=resolved.api_configured,
        ),
    )


@router.get("/config/keys", response_model=KeysResponse)
def keys(request: Request) -> KeysResponse:
    """供应商配置状态（管理界面用）：单 key 布尔 + 当前厂商 + 运行模式，不含密钥值。"""
    resolved: Settings = request.app.state.settings
    return KeysResponse(
        provider=resolved.qed_api_provider,
        configured=resolved.api_configured,
        mode=resolved.qed_api_select,
        resource_guard=resolved.qed_resource_guard,
    )


@router.get("/config/database", response_model=DatabaseResponse)
def database(request: Request) -> DatabaseResponse:
    """统一数据库配置与连接状态（qed 库）：只含非敏感信息；密码绝不下发。

    8900 启动时真实连接探测一次（create_app → app.state.db_status 启动快照，ARCH-014），
    本端点只读快照，不再按需探测；未配置密码不探测（reachable=false, reason=未配置）。
    """
    resolved: Settings = request.app.state.settings
    snapshot = request.app.state.db_status
    return DatabaseResponse(
        host=resolved.qed_db_host,
        port=resolved.qed_db_port,
        name=resolved.qed_db_name,
        user=resolved.qed_db_user,
        configured=snapshot["configured"],
        reachable=snapshot["reachable"],
        reason=snapshot["reason"],
    )


def gateway_call_text(settings, **kwargs):
    return llm_gateway.call_text(settings, **kwargs)


def gateway_call_vision(settings, **kwargs):
    return llm_gateway.call_vision(settings, **kwargs)


def gateway_call_embedding(settings, **kwargs):
    return llm_gateway.call_embedding(settings, **kwargs)


def gateway_search_calls(settings, **kwargs):
    return llm_call_log.search_calls(settings, **kwargs)


def gateway_review_call(settings, **kwargs):
    return llm_call_log.review_call(settings, **kwargs)


@router.post("/llm/text", response_model=LlmCallResponse)
def llm_text(request: Request, payload: LlmTextRequest) -> LlmCallResponse:
    """文字模型调用（api/local 路由由网关处理，调用记录落 qed_llm_calls）。

    归因三键由调用方上送（子仓库经此调用时账只在本服务落一行）；缺席即按本服务自有调用记账。
    """
    resolved: Settings = request.app.state.settings
    return LlmCallResponse(**gateway_call_text(
        resolved, prompt=payload.prompt, system=payload.system,
        prompt_template=payload.prompt_template, max_tokens=payload.max_tokens,
        **{key: value for key, value in {
            "service": payload.service, "task": payload.task,
            "step": payload.step, "meta": payload.meta,
        }.items() if value is not None},
    ))


@router.post("/llm/vision", response_model=LlmCallResponse)
def llm_vision(request: Request, payload: LlmVisionRequest) -> LlmCallResponse:
    """视觉模型调用：api 模式收 image_base64；local 模式收 pdf_base64（MinerU）。"""
    if not payload.image_base64 and not payload.pdf_base64:
        raise HTTPException(status_code=422, detail="image_base64 与 pdf_base64 至少提供一个")
    resolved: Settings = request.app.state.settings
    pdf_bytes = None
    if payload.pdf_base64:
        try:
            pdf_bytes = base64.b64decode(payload.pdf_base64, validate=True)
        except binascii.Error:
            raise HTTPException(status_code=422, detail="pdf_base64 不是合法的 Base64 数据") from None
        if not pdf_bytes:
            raise HTTPException(status_code=422, detail="pdf_base64 不是合法的 Base64 数据")
    return LlmCallResponse(**gateway_call_vision(
        resolved, image_base64=payload.image_base64, pdf_bytes=pdf_bytes,
        pdf_filename=payload.pdf_filename, prompt=payload.prompt,
        prompt_template=payload.prompt_template, max_tokens=payload.max_tokens,
    ))


# 验证调用的请求层限长（DEFECT-008 ③）：连通性验证只需模型出一段可观测输出。
# 思考模型该 prompt 的 reasoning 段实测 170~260+ token：限 256 时 5 次里 2 次整段被
# 截在思考里（finish=length、正文为空）；限 512 时实测 12~17s 且 finish=stop 出正文。
# 上限不决定耗时（模型出完即停），所以取「覆盖思考段 + 留余量」的 512。
LLM_TEST_MAX_TOKENS = 512


@router.post("/llm/test/text", response_model=LlmTestResponse)
def llm_test_text(request: Request) -> LlmTestResponse:
    """文字模型测试（控制台测试按钮）：小 prompt 真实调用（限长），成功/失败 + 原因。"""
    resolved: Settings = request.app.state.settings
    result = gateway_call_text(resolved, prompt="请回复「OK」两个字。", prompt_template="test",
                               max_tokens=LLM_TEST_MAX_TOKENS)
    return LlmTestResponse(ok=result["success"], detail=(result["error"] or "")[:200] or result["reply"][:200],
                           call_id=result["call_id"])


@router.post("/llm/test/vision", response_model=LlmTestResponse)
def llm_test_vision(request: Request) -> LlmTestResponse:
    """图像模型测试：api 模式用小图调 qwen-vl；local 模式做 MinerU 健康探测。"""
    resolved: Settings = request.app.state.settings
    if resolved.qed_api_select == "local":
        status = probe_mineru()
        return LlmTestResponse(ok=status["reachable"], detail=status["reason"] or "MinerU 可达")
    # api 模式：1x1 像素透明 PNG
    tiny_png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    )
    result = gateway_call_vision(resolved, image_base64=base64.b64encode(tiny_png).decode(), prompt="识别图片")
    return LlmTestResponse(ok=result["success"], detail=(result["error"] or "")[:200] or result["reply"][:200],
                           call_id=result["call_id"])


@router.post("/llm/embedding", response_model=LlmEmbeddingResponse)
def llm_embedding(request: Request, payload: LlmEmbeddingRequest) -> LlmEmbeddingResponse:
    """向量模型调用（PLAN-046 新增）：input 文本列表 → embeddings（顺序一致），记录落 qed_llm_calls。"""
    if not payload.input:
        raise HTTPException(status_code=422, detail="input 不能为空")
    resolved: Settings = request.app.state.settings
    return LlmEmbeddingResponse(**gateway_call_embedding(resolved, input_texts=payload.input))


@router.post("/llm/test/embedding", response_model=LlmTestResponse)
def llm_test_embedding(request: Request) -> LlmTestResponse:
    """向量模型测试（控制台测试按钮）：小 input 真实调用，成功/失败 + 原因。"""
    resolved: Settings = request.app.state.settings
    result = gateway_call_embedding(resolved, input_texts=["测试"])
    detail = result["error"] or f"ok：{len(result['embeddings'])} vectors"
    return LlmTestResponse(ok=result["success"], detail=detail[:200], call_id=result["call_id"])


@router.get("/llm/calls", response_model=CallsResponse)
def llm_calls(
    request: Request,
    service: str | None = None,
    mode: str | None = None,
    model: str | None = None,
    status: str | None = None,
    start: str | None = None,
    end: str | None = None,
    task: str | None = None,
    step: str | None = None,
    prompt_template: str | None = None,
    review_status: str | None = None,
    page: int = 1,
    size: int = 20,
) -> CallsResponse:
    """调用记录检索（qed_llm_calls，按多维度过滤，倒序分页）。"""
    resolved: Settings = request.app.state.settings
    result = gateway_search_calls(
        resolved, service=service, mode=mode, model=model, status=status,
        start=start, end=end, task=task, step=step,
        prompt_template=prompt_template, review_status=review_status,
        page=page, size=size,
    )
    return CallsResponse(
        items=[CallLogItem(
            id=item["id"], service=item["service"], mode=item["mode"], provider=item["provider"],
            model=item["model"], endpoint=item["endpoint"], prompt_template=item.get("prompt_template"),
            prompt=item.get("prompt") or "", response=item.get("response") or "",
            duration_ms=item.get("duration_ms"),
            status=item["status"], error=item.get("error"),
            created_at=str(item["created_at"]),
            task=item.get("task"), step=item.get("step"),
            review_status=item.get("review_status") or "unreviewed",
            review_note=item.get("review_note") or "",
        ) for item in result["items"]],
        total=result["total"], page=result["page"], size=result["size"],
    )


@router.patch("/llm/calls/{call_id}/review", response_model=ReviewCallResponse)
def llm_calls_review(
    call_id: int,
    payload: ReviewCallRequest,
    request: Request,
) -> ReviewCallResponse:
    """审核标注（REQ-060）：更新 review_status/review_note；不存在返回 404。"""
    resolved: Settings = request.app.state.settings
    ok = gateway_review_call(
        resolved, call_id=call_id,
        review_status=payload.review_status, review_note=payload.review_note,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="记录不存在")
    return ReviewCallResponse(ok=True, call_id=call_id)


@router.post("/database/test", response_model=DatabaseResponse)
def database_test(request: Request) -> DatabaseResponse:
    """MySQL 即时连接探测（控制台测试按钮；/config/database 仍为启动快照）。"""
    resolved: Settings = request.app.state.settings
    reachable, reason = _probe_mysql(resolved)
    return DatabaseResponse(
        host=resolved.qed_db_host, port=resolved.qed_db_port, name=resolved.qed_db_name,
        user=resolved.qed_db_user, configured=resolved.qed_db_password.get_secret_value() != "",
        reachable=reachable, reason=reason,
    )


def _probe_mysql(settings: Settings) -> tuple[bool, str]:
    """真实连接 qed 数据库：认证成功为可达；异常映射为简短原因（不含密码与主机细节）。"""
    import pymysql
    from pymysql import err

    password = settings.qed_db_password.get_secret_value()
    if not password:
        return False, "未配置"
    try:
        connection = pymysql.connect(
            host=settings.qed_db_host,
            port=settings.qed_db_port,
            user=settings.qed_db_user,
            password=password,
            database=settings.qed_db_name,
            connect_timeout=DB_PROBE_TIMEOUT_SECONDS,
        )
    except err.OperationalError as exc:
        code = exc.args[0] if exc.args else None
        if code == 1045:
            return False, "认证失败"
        if code == 2003:
            return False, "连接失败"
        if code == 2013:
            return False, "超时"
        return False, "连接失败"
    except Exception:
        return False, "连接失败"
    connection.close()
    return True, ""


def _probe_llm(provider: str, api_key: str, url: str) -> tuple[bool, str]:
    """真实探测供应商 models 接口：200 为可达；网络/HTTP 异常一律不可达（附原因）。

    密钥只出现在请求头，绝不进入返回值与任何响应体。
    """
    try:
        with httpx.Client() as client:
            response = client.get(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=PROBE_TIMEOUT_SECONDS,
                follow_redirects=True,
            )
        if response.status_code == 200:
            return True, ""
        return False, f"HTTP {response.status_code}"
    except httpx.TimeoutException:
        return False, "超时"
    except httpx.HTTPError as exc:
        return False, type(exc).__name__


@router.get("/logs/{service}", response_model=LogsResponse)
def logs(service: str, tail: int = 200, keyword: str | None = None) -> LogsResponse:
    """服务日志查看（控制台诊断）：白名单 tail/keyword；未知服务 404。"""
    try:
        return LogsResponse(**read_log(service, tail, keyword))
    except LogError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


_gpu_probe_cache: tuple[float, dict] | None = None  # (time.monotonic 时刻, probe_gpu payload)
_gpu_probe_lock = threading.Lock()
_gpu_probe_refreshing = False  # 后台单飞刷新在飞标记（锁内翻转）
GPU_PROBE_CACHE_TTL_S = 10.0


def _gpu_probe_refresh_async() -> None:
    """SWR 后台重采：完成后带新时间戳写缓存；失败吞异常保旧值（尽力降级，线程不外抛）。"""
    global _gpu_probe_cache, _gpu_probe_refreshing
    try:
        payload = probe_gpu(memory_fn=probe_memory)
        _gpu_probe_cache = (time.monotonic(), payload)
    except Exception:  # noqa: BLE001 - 后台线程任何失败都保旧缓存，绝不让请求侧感知
        logging.getLogger(__name__).warning("GPU 后台探针失败，沿用旧缓存", exc_info=True)
    finally:
        _gpu_probe_refreshing = False


def _gpu_probe_cached() -> dict:
    """REQ-033 性能 SWR（stale-while-revalidate）：TTL 内直接返回；过期**立即回旧值**
    并派生后台单飞重采（PDH 单次 Get-Counter 采样下限 ≈2.4s，不让用户请求路径买单）；
    仅进程首个请求同步探针（锁内合流，并发只跑一次）。多轮询源（Console 60s /
    Dashboard 30s / ResourceWatch 10s）天然合流。"""
    global _gpu_probe_cache, _gpu_probe_refreshing
    now = time.monotonic()
    cache = _gpu_probe_cache
    if cache is None:
        with _gpu_probe_lock:
            cache = _gpu_probe_cache
            if cache is None:
                payload = probe_gpu(memory_fn=probe_memory)
                cache = (time.monotonic(), payload)
                _gpu_probe_cache = cache
            return cache[1]
    if now - cache[0] < GPU_PROBE_CACHE_TTL_S:
        return cache[1]
    with _gpu_probe_lock:
        if not _gpu_probe_refreshing:
            _gpu_probe_refreshing = True
            threading.Thread(target=_gpu_probe_refresh_async, daemon=True,
                             name="gpu-probe-refresh").start()
    return cache[1]


@router.get("/monitor/gpu", response_model=GpuStatus)
def monitor_gpu() -> GpuStatus:
    """GPU 状态（nvidia-smi + PDH）+ 系统内存；不可用也 200 + reason。

    探针结果带 10s TTL + SWR 缓存（REQ-033 性能：PDH 单次 Get-Counter 采样下限 ≈2.4s，
    过期回旧值后台重采，用户路径不等探针）。
    """
    return GpuStatus(**_gpu_probe_cached())


@router.get("/monitor/qwen", response_model=QwenStatus)
def monitor_qwen(request: Request) -> QwenStatus:
    """本地 LLM（Qwen）探测：可达性 + 已加载模型。"""
    return QwenStatus(**probe_qwen(request.app.state.settings))


@router.get("/monitor/mineru", response_model=MineruStatus)
def monitor_mineru() -> MineruStatus:
    """mineru 解析服务（5002）健康探测（旧名，deprecated → /monitor/vision）。"""
    return MineruStatus(**probe_mineru())


@router.get("/monitor/{slot}", response_model=SlotMonitorResponse)
def monitor_slot(slot: str, request: Request) -> SlotMonitorResponse:
    """槽位泛化探针（PLAN-046）：text 按当前 runtime 探 OpenAI 兼容端点（LM Studio /
    llama-server），vision 探 MinerU，embedding 无本地 runtime。未知槽位 → 404。"""
    if slot not in ("text", "vision", "embedding"):
        raise HTTPException(status_code=404, detail=f"未知模型槽位：{slot}（支持 text / vision / embedding）")
    return SlotMonitorResponse(**probe_slot(request.app.state.settings, slot))


@router.post("/self-restart")
def self_restart() -> dict:
    """8900 自身重启（控制台「重启」按钮）：spawn 新进程 → 后台旧进程退出。

    config 单元不可经 /services 启停的既有限制保持；失败返回明确错误提示人工重启。
    """
    try:
        return restart_self()
    except ServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
