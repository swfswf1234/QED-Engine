"""本地文字模型（llama-server / Qwen4-35B-A3B GGUF）生命周期管理：start / stop / restart / status。

启动 llama-server 加载 model/qwen/ 下的 GGUF 模型（OpenAI 兼容端口，默认 5001）；
健康探测：GET {QED_MODEL_URL}/models（QED_MODEL_URL 未设置时默认 http://127.0.0.1:5001/v1）。
由 services/llm/model_manager.py 调用（资源互斥编排），也可手动执行。

退出码：0 成功/幂等；1 运行失败；2 参数错误（argparse）。

设计关联（DesignRef）：docs/design/local-model-management.md
实现状态：Current
关联测试：tests/test_qed_qwen_service.py

W8 修订（2026-12）：
- 分片模型只取 *-00001-of-*.gguf（原 glob 取 [0] 可能拿到第 2 分片导致加载失败）
- --ple 缺省自动发现同目录 engram_*.gguf_file；--no-engram 可关
- 服务日志落 logs/llama-server-<port>.log（原 DEVNULL 导致崩溃无迹可查）
- restart 先等端口释放再启；stop 按端口精确匹配、只终止 llama-server 进程树（--force 放开）
- --wait 缺省 60s → 300s（19 GB 主分片 load-mode none 首载常超 60s）
- 新增 --host（缺省 127.0.0.1）、--mtp/--mtp-depth（#33673 规避：须 -np 1）、--warmup、--keepalive
- LM Studio 后端版本号解析改为正则 b(\\d+)（原按尾段数字解析恒为 0，排序失效）

W9 修订（2026-12，Qwen4 调优计划 W3/W4/W5 落地）：
- 三种后端互斥收敛：--backend default（跟随 manifest.runtime）| llamacpp（Qwen4-35B-A3B）
  | lmstudio（qwen3.5 9B）。三者共用 5001，启动前自动让位（停另一端并等端口释放）。
- 运行时解析优先仓库内置 model/llamacpp-b12977（唯一支持 --ple 的构建）；
  原实现直接回退 LM Studio 自带后端，2.71.0 及更早无 --ple → `error: invalid argument: --ple`
  启动即死（本轮真机复现的「服务起不来」根因）。
- W3 专家分层：--ncmoe N（等价 --n-cpu-moe）+ --lazy-mode off + -ot per_layer_token_embd=CPU，
  取代 --cpu-moe（engram 常驻 RAM，消除冷页 6 t/s）。
- W4 投机解码：--spec-type draft-mtp --spec-draft-n-max N（受 #33673 约束须 --parallel 1）。
- W5 看门狗：--watchdog 前台心跳保活 + 失活自动重启（规避空闲 ucrtbase 崩溃、兼作页缓存保温）。
- 上下文档位 --profile 24k|64k|128k（缺省 64k）。

W10 修订（2026-12，用户实报「点停止后 Qwen4 又被重启」）：
- 根因：stop 只停 llama-server，前台看门狗仍在跑；3 次心跳失败即判失活并自动重启，
  用户的人工停止被守护覆盖。
- 修复：看门狗状态文件 logs/llama-server-<port>.watchdog.json（pid / 停止意图 / 维护窗口），
  stop 先置停止意图再终止守护进程（pid 复用有命令行校验），守护每轮心跳与重启前都检查该标记；
  restart 置维护窗口防抢跑；后端让位用 guard=detach（摘守护但不置停止意图）；
  显式 start 清停止意图（重新启用），看门狗发起的重启途中见停止标记则放弃启动。

W11 修订（2026-12-07，strata 渠道登记）：
- 本脚本仍是**唯一**文字模型生命周期入口；strata 已登记为文字槽位的待上线渠道
  （registry.SLOT_CHANNELS），但**本脚本不负责 strata**：strata 自带运行时与引擎，
  上线需要独立的 scripts/text-model/qed_strata_service.py + runtimes/strata.py 适配器。
- 文字槽位渠道口径（2026-12-07 用户裁决）：llama.cpp（本脚本，Qwen4-35B-A3B 64K 档）/
  LM Studio（9B）/ strata（待上线）；Docker 选项已从文字槽位移除。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # scripts/text-model/ → 仓库根
QWEN_MODEL_DIR = ROOT / "model" / "qwen"
MANIFEST_PATH = QWEN_MODEL_DIR / "manifest.json"
LOG_DIR = ROOT / "logs"
# 仓库内置 llama.cpp 运行时（b12977 是唯一支持 --ple/--ncmoe/--spec-type 的本机构建；
# 原实现直接回退 LM Studio 自带后端，2.71.0 无 --ple → 启动即 error: invalid argument）
PINNED_LLAMACPP_DIR = ROOT / "model" / "llamacpp-b12977"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001
HEALTH_TIMEOUT_SECONDS = 300.0
HEALTH_INTERVAL_SECONDS = 1.0
STOP_TIMEOUT_SECONDS = 15.0
WARMUP_PROMPT = "请用一句话介绍你自己。"

# 三种可选后端（共用 5001，互斥）：default 跟随 manifest.runtime，其余强制指定
BACKEND_CHOICES = ("default", "llamacpp", "lmstudio")
# 上下文档位 → --ctx-size（资源预算实测，2026-12-06 真机扫描）：
#   64k  : ctx 65536  → 显存 13143 MiB / 59.8 t/s（ncmoe 24 + MTP）
#   128k : ctx 131072 → 显存 13520 MiB / 64.2 t/s（旧 ncmoe 28 + MTP 读数）
#   2026-12-16 用户裁决：两档统一 ncmoe 20（追求更高 TPS）；64K 保 MTP on，128K 关 MTP。
#   档位自带 ncmoe 预设仅用于脚本直跑；8900 路径身份 params 直发优先（见 registry）。
CTX_PROFILES = {"24k": 24576, "64k": 65536, "128k": 131072}
PROFILE_NCMOE = {"24k": 20, "64k": 20, "128k": 20}
DEFAULT_PROFILE = "64k"

# W3/W4 调优缺省值（Qwen4 调优计划，2026-12）
DEFAULT_NCMOE = 12          # 前 12 层专家留 CPU，其余 28 层随层进 GPU
DEFAULT_MTP_DEPTH = 2       # #33673：depth≥2 仅在 --parallel≥2 时崩溃，单 slot 安全
DEFAULT_WATCHDOG_SECONDS = 30.0
# 重启维护窗口：restart 期间看门狗不得把 stop 阶段判为失活而抢跑重启
RESTART_WINDOW_SECONDS = 900.0
# stop 时对看门狗的处置（W10）：用户停止＝置停止意图 + 终止守护，守护不得再把模型拉起
GUARD_MODES = ("stop", "keep", "detach")

# 后端让位/看门狗轮询
YIELD_TIMEOUT_SECONDS = 30.0
YIELD_POLL_SECONDS = 1.0

_LISTEN_RE = re.compile(r"^\s*TCP\s+\S+:(\d+)\s+\S+\s+LISTENING\s+(\d+)", re.M)
_BUILD_RE = re.compile(r"b(\d{3,})")
_CLI_KEYS = ("gguf", "ctx", "ngl", "fa", "parallel", "cpu_moe", "ncmoe", "lazy_mode",
             "override_tensor", "load_mode", "batch", "ub", "ple", "no_engram", "threads",
             "no_mmproj", "mtp", "no_mtp", "mtp_depth", "host", "backend", "profile",
             "ctk", "ctv")


# ---------- manifest / URL ----------

def _load_manifest() -> dict:
    """读取 model/qwen/manifest.json，返回 manifest 字典。"""
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"manifest 不存在：{MANIFEST_PATH}")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def default_base_url() -> str:
    """QED_MODEL_URL 环境变量，默认 http://127.0.0.1:5001/v1。"""
    return os.getenv("QED_MODEL_URL", f"http://{DEFAULT_HOST}:{DEFAULT_PORT}/v1").rstrip("/")


def _port_from_url(url: str) -> int:
    """从 URL 提取端口号，默认 5001。"""
    try:
        return int(url.rstrip("/").rsplit(":", 1)[1].split("/")[0])
    except (ValueError, IndexError):
        return DEFAULT_PORT


def _base(port: int) -> str:
    """端口与 QED_MODEL_URL 一致时沿用该 base，否则回退 127.0.0.1:<port>/v1。"""
    url = default_base_url()
    return url if _port_from_url(url) == port else f"http://{DEFAULT_HOST}:{port}/v1"


# ---------- HTTP ----------

def _get_json(url: str, timeout: float) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _health_ok(port: int) -> bool:
    """/v1/models 返回 200 即就绪（加载中 llama-server 返回 503）。

    只看状态码、不要求响应体是合法 JSON：健康探测不该因响应格式细节误判离线。
    """
    try:
        with urllib.request.urlopen(_base(port) + "/models", timeout=1.0) as resp:
            return getattr(resp, "status", 200) == 200
    except (OSError, urllib.error.URLError, ValueError):
        return False


def _chat(port: int, prompt: str, max_tokens: int, timeout: float = 900.0) -> dict:
    """非流式 chat completion，返回含 timings 的原始 JSON。"""
    body = json.dumps({
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0, "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(_base(port) + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fmt(x) -> str:
    return f"{x:.1f}" if isinstance(x, (int, float)) else "?"


def _print_timings(tag: str, data: dict) -> None:
    """打印 llama-server 响应里的 timings：prompt = 预填充，gen = 解码。"""
    t = data.get("timings") or {}
    print(f"{tag}: prompt {t.get('prompt_n', '?')} tok @ {_fmt(t.get('prompt_per_second'))} tok/s"
          f" | gen {t.get('predicted_n', '?')} tok @ {_fmt(t.get('predicted_per_second'))} tok/s")


def _warmup(port: int) -> None:
    """两轮预热：短轮拉起 engram 热页，长轮给出可参考的解码 TPS。"""
    print("warmup 1/2 (16 tok)...")
    _print_timings("warmup", _chat(port, WARMUP_PROMPT, 16))
    print("warmup 2/2 (256 tok)...")
    _print_timings("warmup", _chat(port, "写一段 300 字左右的短文，介绍显存和内存的区别。", 256))


def _keepalive(port: int, interval: float) -> None:
    """前台循环发 1 tok 请求：规避空闲数分钟 ucrtbase 崩溃（连续请求模式实测存活）。Ctrl+C 退出。"""
    print(f"keepalive: 每 {interval:g}s 发 1 tok 请求（仅本脚本存活期间有效，Ctrl+C 退出）")
    n = 0
    try:
        while _health_ok(port):
            n += 1
            data = _chat(port, "1+1=", 1, timeout=60)
            t = (data.get("timings") or {}).get("predicted_per_second")
            print(f"[{time.strftime('%H:%M:%S')}] ping {n} ok  gen {_fmt(t)} tok/s")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("keepalive: stopped")


# ---------- 路径解析 ----------

def _lmstudio_backends_dir() -> Path:
    """LM Studio 后端扩展目录（自带 llama.cpp 构建，ARCH-033 R2 回退来源）。"""
    return Path.home() / ".lmstudio" / "extensions" / "backends"


def _lmstudio_models_dir() -> Path:
    """LM Studio 模型下载目录（llamacpp 通道 GGUF 引用的落点）。"""
    return Path.home() / ".lmstudio" / "models"


def _backend_version(name: str) -> tuple[int, ...]:
    """从目录名提取 llama.cpp build 号（如 ...-windows-x64-b12977 → (12977,)）。"""
    m = _BUILD_RE.search(name)
    return (int(m.group(1)),) if m else (0,)


def _find_llama_server() -> str | None:
    """llama-server 路径：LLAMA_SERVER_PATH → 仓库内置 b12977 → PATH → LM Studio 自带后端。

    仓库内置 b12977 排在 LM Studio 之前：LM Studio 自带后端（本机 2.71.0）不认识 --ple，
    回退到它会以 `error: invalid argument: --ple` 立刻退出（W9 真机复现的启动失败根因）。
    """
    env = os.getenv("LLAMA_SERVER_PATH")
    if env and Path(env).is_file():
        return env
    pinned = PINNED_LLAMACPP_DIR / "llama-server.exe"
    if pinned.is_file():
        return str(pinned)
    found = shutil.which("llama-server")
    if found:
        return found
    base = _lmstudio_backends_dir()
    if not base.is_dir():
        return None
    cands = [d / "llama-server.exe" for d in base.glob("llama.cpp-*")
             if (d / "llama-server.exe").is_file()]
    if not cands:
        return None
    cuda = [c for c in cands if "cuda" in c.parent.name.lower()]
    return str(max(cuda or cands, key=lambda c: (_backend_version(c.parent.name), c.stat().st_mtime)))


def _resolve_gguf_path(value: str) -> Path:
    """GGUF 引用解析：绝对路径直用；model/… 仓库相对路径挂仓库根；其余相对路径挂 ~/.lmstudio/models。"""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = ROOT / path if (path.parts and path.parts[0].lower() == "model") else _lmstudio_models_dir() / path
    if not path.is_file():
        raise FileNotFoundError(f"GGUF 不存在：{path}")
    return path


def _find_engram(model_path: Path) -> Path | None:
    """同目录自动发现 engram 分片（.gguf_file 或 .gguf）。"""
    for pat in ("engram_*.gguf_file", "engram_*.gguf", "*engram*.gguf"):
        hit = sorted(model_path.parent.glob(pat))
        if hit:
            return hit[0]
    return None


def _pick_first_shard(model_dir: Path) -> Path:
    """分片模型取 *-00001-of-*.gguf；单文件模型排除 mmproj-/engram_ 前缀。

    2026-12-16 终审：目录里 Heretic 微调 shard 字母序排在正式 UD-IQ4_XS 之前，
    fallback（manifest ref 缺失时）按字母序会误选 Heretic——显式排除之。
    """
    shards = sorted(p for p in model_dir.glob("*.gguf")
                    if "-00001-of-" in p.name and not _is_off_target(p.name))
    if shards:
        return shards[0]
    singles = sorted(p for p in model_dir.glob("*.gguf")
                     if not p.name.startswith(("mmproj-", "engram_"))
                     and not _is_off_target(p.name))
    if singles:
        return singles[0]
    raise FileNotFoundError(f"模型目录无可用 .gguf 文件（已排除 Heretic/Uncensored）：{model_dir}")


def _is_off_target(name: str) -> bool:
    """Heretic/Uncensored 微调模型不是本渠道部署目标，任何自动选择路径都不得命中。"""
    low = name.lower()
    return "heretic" in low or "uncensored" in low


def _resolve_model_path(manifest: dict, explicit: str | None = None) -> Path:
    """定位主分片：--gguf 显式路径优先；否则 manifest 的 llamacpp 模型引用；
    最后才回退到 manifest.active 子目录下按名取第 1 分片。"""
    if explicit:
        path = _resolve_gguf_path(explicit)
        if "-of-" in path.name and "-00001-of-" not in path.name:
            raise ValueError(f"分片模型必须指定第 1 分片（*-00001-of-*.gguf）：{path.name}")
        return path
    # 2026-12-15：同一模型目录可能并存多套 GGUF（如 Heretic 微调）；manifest 已登记
    # 本渠道的模型引用时以它为准，否则字母序 _pick_first_shard 会误选另一套。
    ref = ((manifest.get("backends") or {}).get("llamacpp") or {}).get("model")
    if ref:
        try:
            path = _resolve_gguf_path(str(ref))
        except FileNotFoundError:
            path = None
        if path is not None:
            if "-of-" in path.name and "-00001-of-" not in path.name:
                raise ValueError(f"分片模型必须指定第 1 分片（*-00001-of-*.gguf）：{path.name}")
            return path
    active = manifest.get("active", "")
    if not active:
        raise ValueError("manifest 缺少 active 字段（模型目录名）")
    model_dir = QWEN_MODEL_DIR / active
    if not model_dir.is_dir():
        # manifest.active 可为带档位后缀的身份名（qwen4-35b-a3b-64k/-128k），
        # 而模型文件仍落在规范目录 qwen4-35b-a3b——去 -\d+k 后缀回落（2026-12-09）。
        canonical = re.sub(r"-\d+k$", "", active)
        if canonical != active and (QWEN_MODEL_DIR / canonical).is_dir():
            model_dir = QWEN_MODEL_DIR / canonical
    if not model_dir.is_dir():
        raise FileNotFoundError(f"模型目录不存在：{model_dir}")
    return _pick_first_shard(model_dir)


# ---------- 后端选择（三种，共用 5001，互斥） ----------

def resolve_backend(manifest: dict, requested: str | None = None) -> str:
    """解析生效后端：default 跟随 manifest.runtime（缺省 llamacpp），其余按旗标强制。

    可选后端只有三种：llamacpp（Qwen4-35B-A3B）、lmstudio（qwen3.5 9B）、default（跟随 manifest）。
    两者共用 5001，因此天然互斥——启动前由 _yield_port 让位。
    """
    want = (requested or "default").lower()
    if want not in BACKEND_CHOICES:
        raise ValueError(f"未知后端：{requested}（可选 {' / '.join(BACKEND_CHOICES)}）")
    if want != "default":
        return want
    runtime = str(manifest.get("runtime") or "llamacpp").lower()
    if runtime not in ("llamacpp", "lmstudio"):
        raise ValueError(f"manifest.runtime={runtime} 不是可启动后端（可选 llamacpp / lmstudio）")
    return runtime


def _profile_ctx(profile: str | None) -> int | None:
    """上下文档位 → ctx；None 表示未指定（沿用 manifest.serve.ctx）。"""
    if not profile:
        return None
    key = profile.lower()
    if key not in CTX_PROFILES:
        raise ValueError(f"未知上下文档位：{profile}（可选 {' / '.join(CTX_PROFILES)}）")
    return CTX_PROFILES[key]


def _profile_ncmoe(profile: str | None) -> int | None:
    """上下文档位 → 显存预算内的专家分层档（128K 需多回收 4 层才不超 13.5 GB）。"""
    if not profile:
        return None
    key = profile.lower()
    if key not in PROFILE_NCMOE:
        raise ValueError(f"未知上下文档位：{profile}（可选 {' / '.join(PROFILE_NCMOE)}）")
    return PROFILE_NCMOE[key]


def _lmstudio_model_key(manifest: dict) -> str:
    """LM Studio 通道的模型 key（manifest.backends.lmstudio.model，缺省 qwen3.5 9B）。"""
    backends = manifest.get("backends") or {}
    entry = backends.get("lmstudio") or {}
    key = str(entry.get("model") or "qwen/qwen3.5-9b")
    return key


# ---------- 启动命令 ----------

def _build_server_cmd(manifest: dict, port: int, model_path: Path, cli: dict | None = None) -> list[str]:
    """构建 llama-server 启动命令：CLI > manifest.serve 回退。旗标名与 b12977 对齐。

    W3 专家分层：ncmoe(+lazy_mode/override_tensor) 取代 cpu_moe——engram 常驻 RAM，消除冷页。
    W4 投机解码：mtp/mtp_depth → --spec-type draft-mtp --spec-draft-n-max N（须 --parallel 1）。
    """
    serve = manifest.get("serve", {})
    cli = cli or {}

    def pick(key: str, serve_key: str | None = None):
        return cli.get(key, serve.get(serve_key or key))

    parallel = pick("parallel")
    mtp_depth = cli.get("mtp_depth") or DEFAULT_MTP_DEPTH
    if cli.get("mtp") and parallel not in (None, 1):
        raise ValueError("MTP 投机解码与多 slot 并发冲突（llama.cpp #33673）：--parallel 须为 1")

    cmd = ["llama-server", "--model", str(model_path), "--port", str(port),
           "--host", str(pick("host") or DEFAULT_HOST)]
    ctx = pick("ctx")
    if ctx is not None:
        cmd += ["--ctx-size", str(ctx)]
    ngl = pick("ngl", "n_gpu_layers")
    if ngl is not None:
        cmd += ["--n-gpu-layers", str(ngl)]
    if cli.get("fa"):
        cmd += ["--flash-attn", "on"]  # 需显式取值；裸旗标会吞后续参数
    if parallel is not None:
        cmd += ["--parallel", str(parallel)]

    # KV cache 量化（b12977 的 -ctk/-ctv）：64K 档 KV 从 f16 的 ~2.4 GB 降到 ~0.7 GB，
    # 是 13.1 GB 显存预算成立的前提；缺它则 ncmoe 12 + 64K 会顶到 16 GB 上限并在解码中崩溃
    ctk = pick("ctk")
    if ctk:
        cmd += ["--cache-type-k", str(ctk)]
    ctv = pick("ctv")
    if ctv:
        cmd += ["--cache-type-v", str(ctv)]

    # 专家层放置：ncmoe 分层（W3 主方案）优先，其次 cpu_moe 全留 CPU（旧基线）
    ncmoe = pick("ncmoe")
    if ncmoe:
        cmd += ["--n-cpu-moe", str(ncmoe)]
    elif pick("cpu_moe"):
        cmd += ["--cpu-moe"]

    # W3：engram（per-layer embedding）常驻，消除冷页 6 t/s
    lazy_mode = pick("lazy_mode")
    if lazy_mode:
        cmd += ["--lazy-mode", str(lazy_mode)]
    override = pick("override_tensor")
    if override:
        cmd += ["--override-tensor", str(override)]

    load_mode = pick("load_mode")
    if load_mode:
        cmd += ["--load-mode", str(load_mode)]
    ub = pick("ub")
    if ub is not None:
        cmd += ["--batch-size", str(pick("batch") or ub), "--ubatch-size", str(ub)]
    ple = pick("ple")
    if ple:
        cmd += ["--ple", str(_resolve_gguf_path(str(ple)))]
    elif not cli.get("no_engram"):
        engram = _find_engram(model_path)
        if engram is not None:
            cmd += ["--ple", str(engram)]
    threads = pick("threads")
    if threads is not None:
        cmd += ["--threads", str(threads)]
    # MTP 开关：显式 --no-mtp 优先于一切（含 manifest.serve.mtp=true 回退），
    # 否则 128K 档关 MTP 会被 manifest 默认值重新打开（2026-12-16 用户裁决）。
    if cli.get("no_mtp"):
        pass
    elif cli.get("mtp") or pick("mtp"):
        cmd += ["--spec-type", "draft-mtp", "--spec-draft-n-max", str(mtp_depth)]
    if cli.get("no_mmproj"):
        cmd += ["--no-mmproj"]
    else:
        mmproj = next(iter(sorted(model_path.parent.glob("mmproj-*.gguf"))), None)
        if mmproj is not None:
            cmd += ["--mmproj", str(mmproj)]
    return cmd


# ---------- 子命令 ----------

def _cli_from_args(args: argparse.Namespace) -> dict:
    return {k: v for k, v in ((k, getattr(args, k, None)) for k in _CLI_KEYS) if v is not None}


def _yield_port(port: int, force: bool = False, keep: str = "") -> bool:
    """端口让位（互斥）：停掉 5001 上的另一端，等端口真正释放。

    llamacpp 与 lmstudio 共用 5001，同一时刻只能有一个后端在位。keep 指定要保留的后端
    （"lmstudio" = 已确认 LM Studio server 在跑，只清 llama-server；"llamacpp" = 反之），
    避免把刚拉起的同一后端又停掉。返回 True = 端口已空闲或已是目标后端。
    """
    lmstudio_present = _lmstudio_reachable(port)
    llamacpp_present = bool(_listening_pids(port)) and not lmstudio_present
    if keep == "lmstudio" and lmstudio_present:
        if not llamacpp_present:
            return True  # LM Studio server 已在位，无需让位
    elif keep == "llamacpp" and llamacpp_present:
        return True
    if not lmstudio_present and not llamacpp_present:
        return True
    print(f"port {port} 被占用（{'LM Studio' if lmstudio_present else 'llama-server'}），先让位")
    if lmstudio_present and keep != "lmstudio":
        _stop_lmstudio()
    if llamacpp_present or (keep != "lmstudio" and not lmstudio_present):
        # detach：终止旧守护但不置停止意图——否则新后端起来后 stop 标记会让守护退出
        cmd_stop(argparse.Namespace(port=port, force=True if force else False, guard="detach"))
    deadline = time.monotonic() + YIELD_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if not _listening_pids(port) and not _health_ok(port):
            return True
        time.sleep(YIELD_POLL_SECONDS)
    print(f"port {port} 让位超时（{YIELD_TIMEOUT_SECONDS:g}s）")
    return False


def cmd_start(args: argparse.Namespace) -> int:
    port = args.port or DEFAULT_PORT
    if _stopped_intent(port):
        if getattr(args, "from_watchdog", False):
            print("watchdog: 检测到人工停止标记，放弃本次重启（模型保持停止）")
            return 1
        _write_guard_state(port, stopped=False)  # 显式 start 视为重新启用
    try:
        manifest = _load_manifest()
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        if not getattr(args, "gguf", None):
            print(f"manifest 错误：{exc}")
            return 1
        manifest = {}  # CLI 显式 --gguf 时 manifest 仅作 serve 回退，不阻塞（ARCH-033）
    cli = _cli_from_args(args)
    try:
        backend = resolve_backend(manifest, cli.get("backend"))
    except ValueError as exc:
        print(f"后端错误：{exc}")
        return 1

    if _health_ok(port):
        current = "LM Studio" if _lmstudio_reachable(port) else "llama-server"
        print(f"already running (port {port}, {current})")
        _ensure_guard(port, args)  # 幂等：让位/切换/手工启动后补齐守护
        return 0

    if backend == "lmstudio":
        rc = _start_lmstudio(port, manifest, args)
    else:
        rc = _start_llamacpp(port, manifest, cli, args)
    if rc == 0:
        _ensure_guard(port, args)  # 启动链最后一步：拉起后台看门狗（--no-watchdog 可关）
    return rc


def _start_llamacpp(port: int, manifest: dict, cli: dict, args: argparse.Namespace) -> int:
    """llamacpp 后端：Qwen4-35B-A3B GGUF + llama-server（W3/W4 调优参数在此生效）。"""
    llama = _find_llama_server()
    if llama is None:
        print("llama-server 未安装：请安装 llama.cpp，或安装 LM Studio（自带后端），"
              "或设置环境变量 LLAMA_BIN_PATH / LLAMA_SERVER_PATH")
        return 1
    try:
        if cli.get("gguf"):
            model_path = _resolve_model_path({}, cli["gguf"])
        else:
            model_path = _resolve_model_path(manifest)
        cli = dict(cli)
        profile = cli.pop("profile", None)
        profile_ctx = _profile_ctx(profile)
        if profile_ctx is not None:
            cli["ctx"] = profile_ctx  # 档位显式覆盖 manifest.serve.ctx
        if "ncmoe" not in cli:  # 未显式给 --ncmoe 时用档位预设（保证落在显存预算内）
            profile_ncmoe = _profile_ncmoe(profile)
            if profile_ncmoe is not None:
                cli["ncmoe"] = profile_ncmoe
        cli.pop("backend", None)
        cmd = _build_server_cmd(manifest, port, model_path, cli)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"manifest/模型错误：{exc}")
        return 1
    cmd[0] = llama
    if not _yield_port(port, keep="llamacpp"):
        return 1

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"llama-server-{port}.log"
    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd)}\n")
        log.flush()
        try:
            proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"llama-server 启动失败：{exc}")
            return 1
    print(f"llama-server started (pid={proc.pid}, port {port}, backend llamacpp)")
    print(f"  cmd : {' '.join(cmd)}")
    print(f"  log : {log_path}")
    print(f"  ui  : http://{DEFAULT_HOST}:{port}/")

    wait = args.wait if args.wait > 0 else (
        HEALTH_TIMEOUT_SECONDS if (args.warmup or args.keepalive or args.watchdog) else 0.0)
    if wait > 0:
        if _wait_healthy(port, wait) != 0:
            return 1
        if args.warmup:
            _warmup(port)
    if args.watchdog:
        return _watchdog(port, args)
    if wait > 0 and args.keepalive:
        _keepalive(port, args.keepalive)
    return 0


def _start_lmstudio(port: int, manifest: dict, args: argparse.Namespace) -> int:
    """lmstudio 后端：qwen3.5 9B（经 lms CLI 加载，与 llamacpp 共用 5001）。"""
    model = _lmstudio_model_key(manifest)
    if shutil.which("lms") is None:
        print("lms CLI 不在 PATH：请先运行 `lms bootstrap` 或安装 LM Studio")
        return 1
    if not _yield_port(port, keep="lmstudio"):
        return 1
    print(f"LM Studio 后端：加载 {model}（端口 {port}）")
    if _lms(["server", "start"]) != 0:
        # server 可能已在跑（rc≠0 但端口可达），以探活结果为准
        if not _wait_lmstudio_server(port):
            print("LM Studio server 启动失败（lms server start rc≠0，且端口无应答）；"
                  "可先手动打开 LM Studio 桌面端再重试")
            return 1
    if not _wait_lmstudio_server(port):
        print("LM Studio server 启动超时")
        return 1
    if _lms(["unload", "--all"]) != 0:
        print("警告：lms unload --all 返回非 0（继续加载目标模型）")
    load_args = ["load", model, "--gpu", "max", "-y"]
    if _lms(load_args, timeout=600.0) != 0:
        print(f"LM Studio 加载模型失败：{model}")
        return 1
    if not _wait_lmstudio_loaded(port, model):
        print(f"LM Studio 模型加载超时：{model}")
        return 1
    print(f"LM Studio started (port {port}, backend lmstudio, model {model})")
    print(f"  ui  : http://{DEFAULT_HOST}:{port}/")
    if args.warmup:
        _warmup(port)
    if args.watchdog:
        return _watchdog(port, args)
    return 0


# ---------- LM Studio CLI ----------

def _lms(args: list[str], timeout: float = 300.0) -> int:
    """执行 lms CLI；输出按 UTF-8 解码（中文提示在 GBK 解码下会吞返回码）。"""
    try:
        result = subprocess.run(["lms", *args], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout)
        return result.returncode
    except (OSError, subprocess.SubprocessError, subprocess.TimeoutExpired):
        return 1


def _lmstudio_token() -> str:
    """LM Studio API token（QED_LMSTUDIO_TOKEN；本机开启 token 认证，空则不带 Authorization）。"""
    return (os.getenv("QED_LMSTUDIO_TOKEN") or "").strip()


def _lmstudio_get_json(url: str, timeout: float) -> dict:
    """带 Bearer 的 GET：LM Studio 本机开启 API token 认证，缺头会返回 invalid_api_key。"""
    headers = {"Content-Type": "application/json"}
    token = _lmstudio_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _lmstudio_reachable(port: int) -> bool:
    """REST v0 有应答 = 端口上是 LM Studio（llama-server 无 v0 端点）。

    invalid_api_key 也算「是 LM Studio」：说明 server 在跑，只是本次请求未带对 token。
    """
    url = f"http://{DEFAULT_HOST}:{port}/api/v0/models"
    try:
        _lmstudio_get_json(url, 1.0)
        return True
    except urllib.error.HTTPError as exc:
        return exc.code in (401, 403)  # 需要鉴权 = LM Studio 在位
    except (OSError, urllib.error.URLError, ValueError):
        return False


def _lmstudio_loaded_ids(port: int) -> list[str] | None:
    """已加载模型 id；服务不可达返回 None（state 字段缺失时退化为全量 id）。"""
    try:
        payload = _lmstudio_get_json(f"http://{DEFAULT_HOST}:{port}/api/v0/models", 2.0)
    except (OSError, urllib.error.URLError, ValueError):
        return None
    data = payload.get("data") or []
    if data and isinstance(data[0], dict) and "state" in data[0]:
        return [str(i.get("id", "")) for i in data if i.get("state") == "loaded"]
    return [str(i.get("id", "")) for i in data]


def _wait_lmstudio_server(port: int) -> bool:
    deadline = time.monotonic() + YIELD_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _lmstudio_loaded_ids(port) is not None:
            return True
        time.sleep(YIELD_POLL_SECONDS)
    return False


def _wait_lmstudio_loaded(port: int, model: str) -> bool:
    deadline = time.monotonic() + HEALTH_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        ids = _lmstudio_loaded_ids(port) or []
        if any(i.lower() == model.lower() for i in ids):
            return True
        time.sleep(YIELD_POLL_SECONDS)
    return False


def _stop_lmstudio() -> None:
    """停 LM Studio 让位：先全量卸载（释放显存）再停 server。"""
    _lms(["unload", "--all"])
    _lms(["server", "stop"])


# ---------- 看门狗状态（W10：停止须同步停看门狗） ----------

def _state_dir() -> Path:
    """看门狗状态文件目录：缺省随服务日志（ADR 0019），测试用 QED_QWEN_STATE_DIR 隔离。"""
    return Path(os.getenv("QED_QWEN_STATE_DIR") or LOG_DIR)


def _guard_state_path(port: int) -> Path:
    return _state_dir() / f"llama-server-{port}.watchdog.json"


def _read_guard_state(port: int) -> dict:
    """读看门狗状态；缺失/损坏一律按空态（状态文件问题不得阻塞启停）。"""
    try:
        data = json.loads(_guard_state_path(port).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_guard_state(port: int, **fields) -> dict:
    """合并写状态（保留未提及字段）：pid / 停止意图 / 维护窗口由不同进程分别维护。"""
    state = _read_guard_state(port)
    state.update(fields)
    path = _guard_state_path(port)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        print(f"watchdog: 状态文件写入失败（{path}）：{exc}")
    return state


def _stopped_intent(port: int) -> bool:
    """人工停止意图：置位即「用户要求停止」，看门狗不得再把模型拉起来。"""
    return bool(_read_guard_state(port).get("stopped"))


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                             capture_output=True, text=True, timeout=5, errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return f'"{pid}"' in (out or "")


def _is_guard_process(pid: int) -> bool:
    """命令行含本脚本名才认定为看门狗（防 pid 复用误杀）；无法取证时返回 False。"""
    try:
        out = subprocess.run(["wmic", "process", "where", f"processid={pid}", "get", "commandline"],
                             capture_output=True, text=True, timeout=5, errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "qed_qwen_service" in (out or "").lower()


def _stop_guard(port: int) -> bool:
    """终止本端口看门狗，返回是否真的杀掉了。

    停止标记已由调用方先写入：即便这里终止失败（取证不到 / 权限不足），守护也会在下一个
    心跳看到标记后自行退出，不会把用户停掉的模型再拉起来。
    """
    pid = int(_read_guard_state(port).get("pid") or 0)
    if pid <= 0:
        return False
    if pid == os.getpid():  # 看门狗自身发起的重启，不自杀
        return False
    if not _pid_alive(pid):
        _write_guard_state(port, pid=0)
        return False
    if not _is_guard_process(pid):
        print(f"watchdog: pid {pid} 非本脚本进程，跳过终止（停止标记已置位，不会重启）")
        _write_guard_state(port, pid=0)
        return False
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10)
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and _pid_alive(pid):
        time.sleep(0.2)
    _write_guard_state(port, pid=0)
    print(f"watchdog: stopped guard (pid={pid})")
    return True


def _guard_alive(port: int) -> bool:
    """本端口看门狗是否真在跑（pid 存活且命令行是本脚本）。"""
    pid = int(_read_guard_state(port).get("pid") or 0)
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    return _pid_alive(pid) and _is_guard_process(pid)


# 启动参数 → 脚本 CLI 旗标：start 重挂看门狗时原样传回，自动重启才沿用同一套配置
_SERVE_FLAG_MAP = (
    ("backend", "--backend"), ("profile", "--profile"), ("gguf", "--gguf"),
    ("ctx", "--ctx"), ("ngl", "--ngl"), ("parallel", "--parallel"),
    ("ncmoe", "--ncmoe"), ("lazy_mode", "--lazy-mode"),
    ("override_tensor", "--override-tensor"), ("load_mode", "--load-mode"),
    ("ctk", "--ctk"), ("ctv", "--ctv"), ("batch", "--batch"), ("ub", "--ub"),
    ("ple", "--ple"), ("threads", "--threads"), ("host", "--host"),
    ("mtp_depth", "--mtp-depth"),
)
_SERVE_BOOL_MAP = (
    ("fa", "--fa"), ("cpu_moe", "--cpu-moe"), ("no_engram", "--no-engram"),
    ("no_mmproj", "--no-mmproj"), ("mtp", "--mtp"), ("no_mtp", "--no-mtp"),
)


def _serve_argv(args: argparse.Namespace) -> list[str]:
    """把本次 start 的加载参数序列化，供看门狗自动重启时沿用（缺省项跟随 manifest）。"""
    argv: list[str] = []
    for key, flag in _SERVE_FLAG_MAP:
        value = getattr(args, key, None)
        if value is not None:
            argv += [flag, str(value)]
    for key, flag in _SERVE_BOOL_MAP:
        if getattr(args, key, None):
            argv.append(flag)
    return argv


def _spawn_guard(port: int, args: argparse.Namespace, interval: float) -> bool:
    """后台拉起看门狗（脱离当前控制台，父进程退出不影响它）。

    输出落 logs/llama-server-<port>.watchdog.log（ADR 0019：日志只写 logs/）。
    """
    # --port 是顶层参数，必须排在子命令之前
    cmd = [sys.executable, str(Path(__file__).resolve()),
           "--port", str(port), "watchdog", "--interval", str(interval), *_serve_argv(args)]
    log_path = _state_dir() / f"llama-server-{port}.watchdog.log"
    # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP：不随调用方（8900 的 run_script / 终端）退出
    flags = 0x00000008 | 0x00000200 | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd)}\n")
            log.flush()
            subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, close_fds=True,
                             creationflags=flags)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"watchdog: 拉起守护失败：{exc}")
        return False
    # 等子进程登记自己的 pid，stop 紧随其后时才能找到它
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if _guard_alive(port):
            print(f"watchdog: 已在后台守护（pid={_read_guard_state(port).get('pid')}，"
                  f"每 {interval:g}s 心跳；stop 会同步停掉它）")
            return True
        time.sleep(0.2)
    print(f"watchdog: 守护进程未在 10s 内登记（详见 {log_path}）")
    return False


def _ensure_guard(port: int, args: argparse.Namespace) -> bool:
    """start 收尾：确保本端口有看门狗在守（已在跑则不重复挂）。

    `--no-watchdog` 关闭；看门狗自己发起的重启（from_watchdog）不重复挂——它本身就是守护。
    """
    if getattr(args, "no_watchdog", False) or getattr(args, "from_watchdog", False):
        return False
    if _guard_alive(port):
        return True
    return _spawn_guard(port, args, getattr(args, "watchdog_interval", DEFAULT_WATCHDOG_SECONDS))


# ---------- 看门狗（W5） ----------

def _watchdog(port: int, args: argparse.Namespace) -> int:
    """心跳保活 + 失活自动重启：规避空闲 ucrtbase 崩溃，兼作 engram 页缓存保温。

    每 interval 秒发 1 tok 请求；连续失败达阈值即判定服务失活，自动重启后端。
    **人工停止优先**：停止标记置位后一律不重启并自行退出（stop 也会直接终止本进程）；
    `restart` 置维护窗口，窗口内不重启以免与重启抢跑。
    Ctrl+C 退出。返回 0 = 主动退出/服从停止意图，1 = 重启失败。
    """
    interval = args.watchdog
    failures = 0
    restarts = 0
    threshold = 3
    _stop_guard(port)  # 单守护：先摘掉同端口旧守护（pid 仍是旧的），避免两个守护互相打架
    _write_guard_state(port, pid=os.getpid(), armed=True)  # 不动 stopped：停止意图优先
    print(f"watchdog: 每 {interval:g}s 心跳探活，连续 {threshold} 次失败自动重启（Ctrl+C 退出）")
    print(f"watchdog: pid={os.getpid()}；stop 会同步终止本守护")
    try:
        # 首载宽限：模型加载期（约 200s）健康端点仍 503，不能计入失败
        deadline = time.monotonic() + HEALTH_TIMEOUT_SECONDS
        while time.monotonic() < deadline and not _health_ok(port):
            if _stopped_intent(port):
                print("watchdog: 检测到人工停止标记，退出（不再重启）")
                return 0
            time.sleep(2.0)
        while True:
            time.sleep(interval)
            if _stopped_intent(port):
                print("watchdog: 检测到人工停止标记，退出（不再重启）")
                return 0
            try:
                data = _chat(port, "1+1=", 1, timeout=max(60.0, interval * 4))
                tps = (data.get("timings") or {}).get("predicted_per_second")
                failures = 0
                print(f"[{time.strftime('%H:%M:%S')}] alive  gen {_fmt(tps)} tok/s"
                      f"（累计重启 {restarts}）")
                continue
            except (OSError, urllib.error.URLError, ValueError) as exc:
                failures += 1
                print(f"[{time.strftime('%H:%M:%S')}] 心跳失败 {failures}/{threshold}：{exc}")
            if failures < threshold:
                continue
            if _stopped_intent(port):  # 重启前的最后一道闸：停止意图可覆盖已累计的失败
                print("watchdog: 检测到人工停止标记，退出（不再重启）")
                return 0
            until = float(_read_guard_state(port).get("maintenance_until") or 0.0)
            if time.time() < until:
                print(f"watchdog: 重启/维护窗口内（剩余 {until - time.time():.0f}s），本次不重启")
                failures = 0
                continue
            restarts += 1
            print(f"watchdog: 服务失活，第 {restarts} 次自动重启")
            if _restart_backend(port, args) != 0:
                print("watchdog: 自动重启失败，退出")
                return 1
            failures = 0
    except KeyboardInterrupt:
        print("watchdog: stopped")
        return 0
    finally:
        if int(_read_guard_state(port).get("pid") or 0) == os.getpid():
            _write_guard_state(port, pid=0)


def _restart_backend(port: int, args: argparse.Namespace) -> int:
    """看门狗用重启：停当前后端（含 LM Studio）再按原参数启动。

    保留看门狗自身（guard="keep"，否则 stop 会把它自己杀掉）并标 from_watchdog：
    重启期间若出现人工停止标记，cmd_start 放弃启动而不是把用户停掉的模型又拉起来。
    """
    args.from_watchdog = True
    _stop_lmstudio()
    cmd_stop(argparse.Namespace(port=port, force=True, guard="keep"))
    return cmd_start(args)


def _wait_healthy(port: int, timeout: float) -> int:
    deadline = time.monotonic() + timeout
    t0, next_note = time.monotonic(), time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if _health_ok(port):
            print(f"healthy: {_base(port)}/models  (load {time.monotonic() - t0:.1f}s)")
            return 0
        if time.monotonic() >= next_note:
            print(f"  ... waiting for model load ({time.monotonic() - t0:.0f}s)")
            next_note += 5.0
        time.sleep(HEALTH_INTERVAL_SECONDS)
    print(f"health not OK within {timeout:g}s（看日志：{LOG_DIR / f'llama-server-{port}.log'}）")
    return 1


def _listening_pids(port: int) -> set[int]:
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, timeout=5,
                             errors="replace").stdout  # DEFECT-019: GBK 表头不得中断读取
    except (OSError, subprocess.SubprocessError):
        return set()
    return {int(m.group(2)) for m in _LISTEN_RE.finditer(out or "") if int(m.group(1)) == port}


def _process_name(pid: int) -> str:
    try:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                             capture_output=True, text=True, timeout=5, errors="replace").stdout
        return (out or "").split(",")[0].strip('" \r\n')
    except (OSError, subprocess.SubprocessError):
        return ""


def cmd_stop(args: argparse.Namespace) -> int:
    port = args.port or DEFAULT_PORT
    # W10：人工停止必须同步停看门狗——否则守护会在 3 次心跳失败后把用户刚停掉的模型
    # 重新拉起（真机复现：点「停止」后 Qwen4 又被自动重启）。guard 三态：
    #   stop（缺省）＝置停止意图 + 终止守护（用户停止）
    #   keep        ＝只停后端、守护保留（restart：靠维护窗口防抢跑）
    #   detach      ＝终止守护但不置停止意图（后端让位切换，新后端随即启动）
    guard = getattr(args, "guard", "stop")
    if guard == "stop":
        _write_guard_state(port, stopped=True, armed=False)
        _stop_guard(port)
    elif guard == "detach":
        _stop_guard(port)
    stopped = False
    if _lmstudio_reachable(port):
        print("stopping LM Studio（unload --all + server stop）")
        _stop_lmstudio()
        stopped = True
    for pid in _listening_pids(port):
        name = _process_name(pid)
        if "llama-server" not in name.lower() and not args.force:
            print(f"skip pid={pid} ({name or 'unknown'})：不是 llama-server（--force 可强制终止）")
            continue
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10)
        print(f"stopped (pid={pid}, {name})")
        stopped = True
    if stopped:  # 等端口真正释放，restart 才不会撞 "already running"
        deadline = time.monotonic() + STOP_TIMEOUT_SECONDS
        while time.monotonic() < deadline and (_listening_pids(port) or _health_ok(port)):
            time.sleep(0.5)
    if not stopped:
        print("no llama-server process found")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    port = args.port or DEFAULT_PORT
    if not _health_ok(port):
        print("stopped")
        return 0
    backend = "lmstudio" if _lmstudio_reachable(port) else "llamacpp"
    try:
        model = (_get_json(_base(port) + "/models", 2.0).get("data") or [{}])[0].get("id", "?")
    except (OSError, ValueError):
        model = "?"
    print(f"running (port {port}, backend {backend}, model {model}, ui http://{DEFAULT_HOST}:{port}/)")
    return 0


def cmd_restart(args: argparse.Namespace) -> int:
    """重启：维护窗口内让看门狗别抢跑（否则它会把 stop 阶段当成失活并自行重启）。"""
    port = args.port or DEFAULT_PORT
    _write_guard_state(port, stopped=False,
                       maintenance_until=time.time() + RESTART_WINDOW_SECONDS)
    try:
        cmd_stop(argparse.Namespace(port=port, force=getattr(args, "force", False),
                                    guard="keep"))
        return cmd_start(args)
    finally:
        _write_guard_state(port, maintenance_until=0.0)


def cmd_watchdog(args: argparse.Namespace) -> int:
    """独立看门狗子命令：给**已在运行**的实例挂守护（start --watchdog 在已运行时直接退出）。

    用法：`python scripts/text-model/qed_qwen_service.py watchdog --interval 30`
    失活时按 args 里的后端/档位参数自动重启（未给则跟随 manifest）。
    已置人工停止标记时拒绝挂载：用户停掉的模型不应被守护拉起。
    """
    port = args.port or DEFAULT_PORT
    if _stopped_intent(port):
        print(f"watchdog: 端口 {port} 处于人工停止状态，先 start 再挂看门狗")
        return 1
    if not _health_ok(port):
        print(f"watchdog: 端口 {port} 无就绪实例，先 start 再挂看门狗")
        return 1
    args.watchdog = args.interval
    return _watchdog(port, args)


# ---------- CLI ----------

def _add_serve_args(parser: argparse.ArgumentParser) -> None:
    """加载层参数旗标（8900 经 registry 身份表注入；缺省回退 manifest.serve）。"""
    g = parser.add_argument_group("serve", "加载层参数（CLI > manifest.serve）")
    g.add_argument("--backend", default=None, choices=list(BACKEND_CHOICES),
                   help="后端：default（跟随 manifest.runtime）| llamacpp（Qwen4-35B-A3B）| "
                        "lmstudio（qwen3.5 9B）；三者共用 5001 互斥")
    g.add_argument("--profile", default=None, choices=list(CTX_PROFILES),
                   help=f"上下文档位（缺省 {DEFAULT_PROFILE}）：24k / 64k / 128k")
    g.add_argument("--gguf", default=None,
                   help="GGUF 路径（绝对 / model/qwen/… 仓库相对 / ~/.lmstudio/models 相对）；分片须给第 1 片")
    g.add_argument("--ctx", type=int, default=None, help="上下文长度（--ctx-size），优先于 --profile")
    g.add_argument("--ngl", type=int, default=None, help="GPU 卸载层数（--n-gpu-layers），Qwen4 建议 -1 全卸")
    g.add_argument("--fa", action="store_true", default=None, help="启用 flash-attn（传 on）")
    g.add_argument("--parallel", type=int, default=None, help="并行槽数（Qwen4 保持 1）")
    g.add_argument("--ncmoe", type=int, default=None,
                   help=f"前 N 层专家留 CPU（--n-cpu-moe，W3 主方案，缺省 {DEFAULT_NCMOE}）；"
                        "取代 --cpu-moe 全留 CPU")
    g.add_argument("--cpu-moe", action="store_true", default=None,
                   help="MoE 专家层全部留 CPU（旧基线；与 --ncmoe 同给时 --ncmoe 优先）")
    g.add_argument("--lazy-mode", default=None, choices=["on", "off", "auto"],
                   help="lazy tensor 按需读取（W3 定稿 off：engram 常驻，消除冷页 6 t/s）")
    g.add_argument("--override-tensor", default=None,
                   help="张量放置覆盖（W3：per_layer_token_embd=CPU，令 engram 常驻 RAM）")
    g.add_argument("--load-mode", default=None, choices=["auto", "none", "mmap", "mlock", "dio"],
                   help="模型加载模式（Qwen4 定稿 none：主分片全入 RAM 防 mmap 换页）")
    g.add_argument("--ctk", default=None, help="K 缓存类型（-ctk，Qwen4 定稿 q8_0：KV 显存降至约 1/3）")
    g.add_argument("--ctv", default=None, help="V 缓存类型（-ctv，Qwen4 定稿 q8_0）")
    g.add_argument("--batch", type=int, default=None, help="逻辑批 -b（缺省同 --ub 成对）")
    g.add_argument("--ub", type=int, default=None, help="物理批 -ub（b12977 建议与 -b 成对）")
    g.add_argument("--ple", default=None, help="engram 分片（--ple）；缺省自动取同目录 engram_*.gguf_file")
    g.add_argument("--no-engram", action="store_true", default=None, help="不自动挂 engram 分片")
    g.add_argument("--threads", type=int, default=None, help="CPU 线程数（--threads，影响专家层 TPS）")
    g.add_argument("--no-mmproj", action="store_true", default=None, help="禁用兄弟 mmproj 文件（纯文字实例）")
    g.add_argument("--mtp", action="store_true", default=None,
                   help="开 MTP 投机解码（draft-mtp，W4，预期 +15~30%%；#33673 规避：须 --parallel 1）")
    g.add_argument("--no-mtp", action="store_true", default=None,
                   help="显式关 MTP（压过 manifest.serve.mtp=true 回退；128K 档 2026-12-16 裁决用）")
    g.add_argument("--mtp-depth", type=int, default=None,
                   help=f"MTP 草稿深度（缺省 {DEFAULT_MTP_DEPTH}；批量数学任务建议关 MTP 保复现）")
    g.add_argument("--host", default=None, help="绑定地址（缺省 127.0.0.1；局域网访问用 0.0.0.0）")


def _add_start_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--wait", nargs="?", const=HEALTH_TIMEOUT_SECONDS, type=float, default=0.0,
                        help="等待 /v1/models 就绪（缺省 300s）")
    parser.add_argument("--warmup", action="store_true",
                        help="就绪后跑 2 轮预热并打印 prompt/gen TPS（engram 冷页首跑偏慢，预热后再计吞吐）")
    parser.add_argument("--keepalive", nargs="?", const=30.0, type=float, default=0.0, metavar="SEC",
                        help="前台循环发 1 tok 探活（默认 30s，规避空闲崩溃）；Ctrl+C 退出")
    parser.add_argument("--watchdog", nargs="?", const=DEFAULT_WATCHDOG_SECONDS, type=float,
                        default=0.0, metavar="SEC",
                        help="前台跑看门狗（W10 起 start 已默认后台挂守护；本旗标仅用于前台调试）")
    parser.add_argument("--no-watchdog", action="store_true", default=False,
                        help="启动后不挂后台看门狗（缺省 start 收尾自动挂，stop 自动摘）")
    parser.add_argument("--watchdog-interval", type=float, default=DEFAULT_WATCHDOG_SECONDS,
                        metavar="SEC",
                        help=f"后台看门狗心跳间隔（缺省 {DEFAULT_WATCHDOG_SECONDS:g}s）")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qed_qwen_service",
        description="本地文字模型（llama-server / Qwen4 GGUF）生命周期管理（start/stop/restart/status）。",
    )
    parser.add_argument("--port", type=int, default=None, help="健康探测端口（默认 QED_MODEL_URL 解析或 5001）")
    sub = parser.add_subparsers(dest="command", required=True)

    start = sub.add_parser("start", help="启动 llama-server（加载 GGUF）")
    _add_serve_args(start)
    _add_start_args(start)
    start.set_defaults(func=cmd_start)

    stop = sub.add_parser("stop", help="停止 llama-server（按端口精确匹配，只终止 llama-server）")
    stop.add_argument("--force", action="store_true", help="端口占用者非 llama-server 时也终止")
    stop.add_argument("--guard", choices=list(GUARD_MODES), default="stop",
                      help="看门狗处置：stop（缺省，置停止意图并终止守护）| keep（保留守护，"
                           "restart 用）| detach（终止守护但不置停止意图，后端让位用）")
    stop.set_defaults(func=cmd_stop)

    restart = sub.add_parser("restart", help="重启服务（先停并等端口释放，再启）")
    _add_serve_args(restart)
    _add_start_args(restart)
    restart.add_argument("--force", action="store_true", help="端口占用者非 llama-server 时也终止")
    restart.set_defaults(func=cmd_restart)

    status = sub.add_parser("status", help="查询服务状态")
    status.set_defaults(func=cmd_status)

    watchdog = sub.add_parser(
        "watchdog", help="给已在运行的实例挂看门狗（心跳保活 + 失活自动重启，W5）")
    _add_serve_args(watchdog)  # 重启时沿用同一套后端/档位参数
    watchdog.add_argument("--interval", type=float, default=DEFAULT_WATCHDOG_SECONDS, metavar="SEC",
                          help=f"心跳间隔秒数（缺省 {DEFAULT_WATCHDOG_SECONDS:g}s）")
    watchdog.add_argument("--wait", type=float, default=0.0, help=argparse.SUPPRESS)
    watchdog.add_argument("--warmup", action="store_true", default=False, help=argparse.SUPPRESS)
    watchdog.add_argument("--keepalive", type=float, default=0.0, help=argparse.SUPPRESS)
    watchdog.set_defaults(func=cmd_watchdog, no_watchdog=True, watchdog_interval=0.0)
    watchdog.set_defaults(func=cmd_watchdog)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.port is None:
        args.port = _port_from_url(default_base_url())
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
