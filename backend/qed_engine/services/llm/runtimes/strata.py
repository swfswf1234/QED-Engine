"""strata runtime：Strata 引擎（Qwen4-35B-A3B GGUF）+ 端口互斥自动让位。

第二条本地文字模型路线，与 llamacpp（`qed_qwen_service.py`）并列、共用 5001 端口。
生命周期复用 `scripts/text-model/qed_strata_service.py`；加载参数由 8900 经 registry
身份表注入脚本 CLI 旗标（--ctx/--gguf/--profile/--data-dir）。

**与 llamacpp 的差异**：strata 不调 `strata launch`（会重跑 setup 并覆盖微调权重），
而是直调 `serve/server.py --config <生成的配置>`；健康端点须校验 `service == "strata"`，
因为 llama-server 同样有 `/health`。

设计关联（DesignRef）：docs/design/local-model-management.md
实现状态：Current
关联测试：tests/test_llm_model_manager.py
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from qed_engine.config import Settings
from qed_engine.services.llm.runtimes import lmstudio
from qed_engine.services.llm.runtimes.base import RuntimeResult, ScriptRuntime

_sleep = time.sleep

# 让位轮询（与 llamacpp 同纪律：先停另一端并等端口释放）
YIELD_TIMEOUT_S = 30.0
YIELD_POLL_INTERVAL_S = 1.0

ROOT = Path(__file__).resolve().parents[5]  # services/llm/runtimes/ → 仓库根
STRATA_SCRIPT = ROOT / "scripts" / "text-model" / "qed_strata_service.py"

# registry 身份表参数键 → 脚本 CLI 旗标。
#
# **只列 qed_strata_service.py 真正声明过的旗标**（BUGFIX-070）：本映射曾照抄 llamacpp
# 的七项（ple/threads/ncmoe/ctk/ctv），而 strata 脚本只接受 --gguf/--ctx/--profile/
# --port/--model-dir/--data-dir/--ram-keep-gib。argparse 对未知参数直接 rc=2 退出，
# 于是 8900 每次点「启动」都在子进程参数解析阶段失败（日志只留「rc=2」，引擎从未被拉起）。
# 新增键前先确认脚本 build_parser() 声明了同名旗标，并由 tests/test_qed_strata_service.py
# 的契约用例（身份表参数键 / 适配器输出 ⊆ 脚本 CLI）兜底。
_PARAM_FLAGS = (
    ("ctx", "--ctx"),
    ("profile", "--profile"),
)


def _health_url(settings: Settings) -> str:
    """strata 健康端点：QED_MODEL_URL 形如 http://127.0.0.1:5001/v1，去掉 /v1 后拼 /health。"""
    base = settings.qed_model_url.rstrip("/")
    if base.endswith("/v1"):
        base = base[: -len("/v1")]
    return base + "/health"


class StrataRuntime(ScriptRuntime):
    """脚本型 strata runtime + 端口占用让位前置。"""

    # 冷启动实测 213s 才载入专家、再加 GPU 缓存填充与 12 窗口预热，脚本内部等 900s。
    # 父进程上限必须更大：否则脚本还在等健康端点就被 run_script 杀掉，8900 记「rc=1 失败」，
    # 而引擎其实正在加载（真机日志「experts loaded: 16.25 GiB ... (213 s so far)」）。
    script_timeout = 960

    # 监督器启动宽限预算（W7）：全局默认 180s < 本机冷启动 ~300s。不申请更长窗口时，
    # 宽限期满仍拒连即判掉线，恢复派发会 stop 掉正在加载的引擎重来（永远起不来的循环）。
    startup_budget = 900

    def extra_start_args(self, model: str, params: dict) -> list[str]:
        args = ["--gguf", model] if model else []
        for key, flag in _PARAM_FLAGS:
            if params.get(key) is not None:
                args += [flag, str(params[key])]
        return args

    def start(self, settings: Settings, model: str = "",
              log: Callable[[str], None] | None = None,
              script_runner: Callable | None = None,
              params: dict | None = None) -> RuntimeResult:
        log = log or (lambda _m: None)
        # 端口被 LM Studio 常驻 server 占用时先让位（与 llamacpp 同纪律）
        if lmstudio._loaded_ids(settings) is not None:
            log("LM Studio server 常驻占用端口，先 lms unload --all + lms server stop 让位")
            if lmstudio._run_lms(["unload", "--all"]) != 0:
                return RuntimeResult(False, "LM Studio 模型卸载让位失败（lms unload --all rc≠0）")
            if lmstudio._run_lms(["server", "stop"]) != 0:
                return RuntimeResult(False, "LM Studio server 让位失败（lms server stop rc≠0）")
            deadline = time.monotonic() + YIELD_TIMEOUT_S
            while time.monotonic() < deadline:
                if lmstudio._loaded_ids(settings) is None:
                    break
                _sleep(YIELD_POLL_INTERVAL_S)
            else:
                return RuntimeResult(False, "LM Studio server 让位后端口仍未释放（超时）")
        return super().start(settings, model=model, log=log,
                             script_runner=script_runner, params=params)


runtime = StrataRuntime(
    script=STRATA_SCRIPT,
    label="text-model/qed_strata_service.py",
    health_url=_health_url,
)
