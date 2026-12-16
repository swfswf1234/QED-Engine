"""本地文字模型（Strata 渠道 / Qwen4-35B-A3B GGUF）生命周期管理：start / stop / restart / status。

与 llamacpp 渠道（`qed_qwen_service.py`）并列的第二条本地文字模型路线，共用 5001 端口互斥。
启动方式：直接调 Strata 自带的 `serve/server.py --engine strata --config <生成的配置>`，
**绝不调 `strata launch`**——它会重跑 setup 并用 `own_gguf_dir` 指向的官方目录覆盖微调权重。

健康探测：`GET {QED_MODEL_URL}/health` 且响应 `service == "strata"`。只判 200 不够：
llama-server 同样有 `/health`，仅看状态码会把 llama.cpp 误判为 strata 在位。

退出码：0 成功/幂等；1 运行失败；2 参数错误（argparse）。

设计关联（DesignRef）：docs/design/local-model-management.md
实现状态：Current
关联测试：tests/test_qed_strata_service.py

模型锁定（2026-12-16，BUGFIX-072）：strata 唯一加载 Heretic 微调版
`Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-*`——预处理数据（trunk40 / pack /
PLE shard2）全部由该分片生成。官方 `UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-*` 只服务
llamacpp 渠道：`_resolve_gguf` 显式传官方则 ValueError、缺省仅筛 Heretic，配置元数据
（custom_source / own_gguf_files / --ple-gguf）全部随 Heretic 分片派生，杜绝混用。

关键约束（2026-12-15 W8 实测定谳，见 docs/plans/2026-12-05-qwen4-deployment-tuning.md）：
- `--ple-io` 必须为 `ram`：默认 `direct` 在本机只有 291 行/s ≈ 1 MB/s 随机读，
  是历史上「个位数 TPS」的真瓶颈；改 `ram` 后 64K 档达 51.8 冷 / 144.7 热 t/s。
- 内存 31.7 GiB 是硬墙：PLE 表 10.73 GiB + 专家 arena 16.25 GiB + 系统，实测占用 97.8%。
  引擎日志会警告 arena 需要 23.25 GiB 但只有约 11 GiB，属预期（`--ram-keep-gib` 只改
  决策门槛、不缩小副本，实测无效）。**加内存条是唯一结构解，已在 2026-12-15 用户裁决确认。**
- 必须以完整权限运行：沙箱拦截 `nvidia-smi` 管道会让 Strata 误报「no NVIDIA GPU found」。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # scripts/text-model/ → 仓库根
QWEN_MODEL_DIR = ROOT / "model" / "qwen"
STRATA_DATA_DIR = ROOT / "tmp" / "strata-heretic-1215" / "data"
LOG_DIR = ROOT / "logs"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001
HEALTH_TIMEOUT_SECONDS = 900.0  # 首次启动：PLE 锁页 ~104s + 专家加载 ~212-303s + 缓存填充
HEALTH_INTERVAL_SECONDS = 2.0
STOP_TIMEOUT_SECONDS = 20.0

# Strata 终端安装根（serve/server.py 与 python 所在）；QED_STRATA_TERMINAL 可覆盖
STRATA_TERMINAL_ROOT = Path(
    os.environ.get("QED_STRATA_TERMINAL", r"C:\Users\86182\AppData\Local\Strata\terminal")
)
# 引擎组件根：<root>/components/shapes/q4_lite/engine/<版本>/strata.exe
STRATA_ENGINE_ROOT = Path(
    os.environ.get(
        "QED_STRATA_COMPONENTS", r"C:\Users\86182\AppData\Local\Strata\components"
    )
) / "shapes" / "q4_lite" / "engine"

# 上下文档位 → --max-context（W8 实测：64K 为生产档，热态 144.7 t/s 优于 32K 的 130.2）
CTX_PROFILES = {"24k": 24576, "32k": 32768, "64k": 65536, "128k": 131072}
DEFAULT_PROFILE = "64k"
# KV 驻留 VRAM 的格数（其余流式进 pinned RAM）；64K 档实测 0.64 GiB pinned RAM
DEFAULT_KV_RESIDENT = 32768
# 系统保留显存：512 是 setup 写的值，1280 才是本机 4080 上的安全值（引擎日志会提示）
DEFAULT_VRAM_RESERVE_MIB = 1280
# 引擎默认架构标识（q4_lite 引擎 + Qwen4 专家模型）
DEFAULT_ARCH = "qwen4exp_q4_lite"

_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)")


# ---------- URL / 探活 ----------

def default_base_url() -> str:
    """QED_MODEL_URL 环境变量，默认 http://127.0.0.1:5001/v1。"""
    return os.environ.get("QED_MODEL_URL", "http://127.0.0.1:5001/v1")


def _port_from_url(url: str) -> int:
    m = re.search(r":(\d+)", url)
    return int(m.group(1)) if m else DEFAULT_PORT


def _base(port: int) -> str:
    return f"http://{DEFAULT_HOST}:{port}"


def _get_json(url: str, timeout: float) -> dict:
    """GET JSON，绕过环境代理（Windows 代理会截走 127.0.0.1）。"""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _strata_healthy(port: int) -> bool:
    """就绪 = /health 200 **且** service == "strata"（llama-server 也有 /health）。"""
    try:
        data = _get_json(_base(port) + "/health", 2.0)
    except (OSError, urllib.error.URLError, ValueError):
        return False
    return isinstance(data, dict) and data.get("service") == "strata"


def _probe_any(port: int) -> str:
    """端口占用方判别：'strata' | 'llamacpp' | 'lmstudio' | ''（空闲）。"""
    try:
        data = _get_json(_base(port) + "/health", 2.0)
    except (OSError, urllib.error.URLError, ValueError):
        data = None
    if isinstance(data, dict) and data.get("service") == "strata":
        return "strata"
    if isinstance(data, dict):
        return "llamacpp"
    try:
        _get_json(_base(port) + "/api/v0/models", 1.5)
        return "lmstudio"
    except (OSError, urllib.error.URLError, ValueError):
        return ""


# ---------- 引擎 / 安装根解析 ----------

def find_engine() -> Path | None:
    """引擎可执行文件：QED_STRATA_ENGINE 显式指定 → 组件目录下版本最大者。"""
    explicit = os.environ.get("QED_STRATA_ENGINE")
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    if not STRATA_ENGINE_ROOT.is_dir():
        return None
    best: tuple[tuple[int, int, int], Path] | None = None
    for child in STRATA_ENGINE_ROOT.iterdir():
        if not child.is_dir():
            continue
        m = _VERSION_RE.match(child.name)
        if not m:
            continue
        exe = child / "strata.exe"
        if not exe.is_file():
            continue
        ver = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if best is None or ver > best[0]:
            best = (ver, exe)
    return best[1] if best else None


def find_terminal_root() -> Path | None:
    """Strata 终端根：须同时有 serve/server.py 与 python/python.exe。"""
    candidates = [STRATA_TERMINAL_ROOT]
    current = STRATA_TERMINAL_ROOT / "current"
    if current.is_dir():
        candidates.insert(0, current)
    if STRATA_TERMINAL_ROOT.is_dir():
        for child in sorted(STRATA_TERMINAL_ROOT.iterdir(), reverse=True):
            if child.is_dir() and (child / "serve" / "server.py").is_file():
                candidates.append(child)
    for cand in candidates:
        if (cand / "serve" / "server.py").is_file() and (cand / "python" / "python.exe").is_file():
            return cand
    return None


# ---------- 状态目录 / pidfile ----------

def _state_dir() -> Path:
    """运行态目录：QED_STRATA_STATE_DIR 覆盖（测试隔离），生产落 logs/。"""
    override = os.environ.get("QED_STRATA_STATE_DIR")
    if override:
        return Path(override)
    return LOG_DIR


def _pidfile(port: int) -> Path:
    return _state_dir() / f"strata-server-{port}.pid"


def _write_pidfile(port: int, pid: int) -> None:
    path = _pidfile(port)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(pid), encoding="utf-8")


def _read_pidfile(port: int) -> int | None:
    path = _pidfile(port)
    if not path.is_file():
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return None


def _clear_pidfile(port: int) -> None:
    try:
        _pidfile(port).unlink()
    except OSError:
        pass


def _pid_alive(pid: int) -> bool:
    """进程存活探测（Windows 用 OpenProcess 语义；tasklist 更稳）。"""
    if pid <= 0:
        return False
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
        ).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return False
    return str(pid) in out


# ---------- 配置生成 ----------

def _is_official_qwen4(name: str) -> bool:
    """官方 Qwen4-35B-A3B GGUF（非 Heretic）——strata 数据由 Heretic 生成，禁止混用。"""
    return "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS" in name


def _is_heretic_qwen4(name: str) -> bool:
    """Heretic 微调版 Qwen4-35B-A3B GGUF——strata 唯一允许的加载体。"""
    return "Heretic" in name and "Uncensored" in name


def _resolve_gguf(model_dir: Path, explicit: str | None) -> Path:
    """第一分片解析：显式 → Heretic 回退；官方 GGUF 一律拒绝。

    2026-12-16 修正：strata 的预处理数据（trunk40 / pack / PLE shard2）全部从
    Heretic 分片生成，官方 UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS 只服务 llamacpp 渠道。
    - 显式路径必须是 Heretic（8900 经 --gguf 注入 registry.local["strata"] 时已对齐）；
    - 缺省时在 model_dir 内按名字筛 Heretic 分片，不再按字母序取第一个（曾靠 Q<U 的
      字母序侥幸选中 Heretic，但目录里多一套 GGUF 时随时会误选官方）。
    """
    if explicit:
        p = Path(explicit)
        if not p.is_absolute():
            p = ROOT / p
        if not p.is_file():
            raise FileNotFoundError(f"GGUF 不存在：{p}")
        if not _is_heretic_qwen4(p.name):
            raise ValueError(
                f"strata 仅允许 Heretic 微调版 GGUF，拒绝官方/其它模型：{p.name}"
            )
        return p
    shards = [p for p in sorted(model_dir.glob("*-00001-of-*.gguf"))
              if _is_heretic_qwen4(p.name) and not _is_official_qwen4(p.name)]
    if not shards:
        raise FileNotFoundError(f"未找到 Heretic 第一分片（*-00001-of-*.gguf）：{model_dir}")
    return shards[0]


def _resolve_shard2(gguf: Path) -> Path:
    """第二分片 = PLE 表（per_layer_token_embd 独占整个 shard2）。"""
    name = gguf.name.replace("-00001-of-", "-00002-of-")
    p = gguf.parent / name
    if p.is_file():
        return p
    candidates = sorted(gguf.parent.glob("*-00002-of-*.gguf"))
    if candidates:
        return candidates[0]
    raise FileNotFoundError(f"未找到第二分片（PLE 表）：{gguf.parent}")


def _pack_dir(data_dir: Path) -> Path:
    """预处理 pack 目录（setup 产出的 packs/<model_name>）。"""
    packs = data_dir / "packs"
    if packs.is_dir():
        subs = [d for d in sorted(packs.iterdir()) if d.is_dir()]
        if subs:
            return subs[0]
    return packs


def _prepared_dir(data_dir: Path) -> Path:
    """预处理模型目录（trunk40 + expert-profile）。"""
    base = data_dir / "models" / "qwen4-35b-a3b" / "prepared"
    if base.is_dir():
        subs = [d for d in sorted(base.iterdir()) if d.is_dir()]
        if subs:
            return subs[0]
    return base


def build_config(
    *,
    port: int,
    context: int,
    model_dir: Path,
    data_dir: Path,
    gguf: str | Path,
    ram_keep_gib: int | None = None,
    kv_resident: int | None = None,
    vram_reserve_mib: int = DEFAULT_VRAM_RESERVE_MIB,
    expert_cache: str = "auto",
) -> dict:
    """生成 Strata 运行配置（serve/server.py --config 直接消费的 JSON）。

    硬编码要点：
    - `--ple-io ram`：默认 direct 在本机只有 291 行/s，是历史个位数 TPS 的真瓶颈。
    - `--kv-resident`：一半 KV 驻 VRAM、一半流式进 pinned RAM（64K 档 0.64 GiB）。
    - PLE 表取 shard2（该分片全部内容就是 per_layer_token_embd）。
    """
    model_dir = Path(model_dir)
    if not model_dir.is_absolute():
        model_dir = ROOT / model_dir
    data_dir = Path(data_dir)
    if not data_dir.is_absolute():
        data_dir = ROOT / data_dir

    gguf_path = _resolve_gguf(model_dir, str(gguf) if gguf else None)
    ple_path = _resolve_shard2(gguf_path)
    pack = _pack_dir(data_dir)
    prepared = _prepared_dir(data_dir)
    trunk = prepared / "trunk40-UD-IQ4_XS.gguf"
    profile = prepared / "expert-profile-40x256.bin"

    args = [
        "--pack", str(pack),
        "--native", str(trunk),
        "--native-dense-gguf", str(trunk),
        "--ple-gguf", str(ple_path),
        "--ple-io", "ram",
        "--expert-profile", str(profile),
        "--expert-cache", expert_cache,
        "--prefill", "4096",
        "--vram-reserve-mib", str(vram_reserve_mib),
        "--kv", "int8",
        "--spec", "2",
        "--max-context", str(context),
        "--kv-resident", str(kv_resident if kv_resident is not None else min(context, DEFAULT_KV_RESIDENT)),
    ]
    if ram_keep_gib is not None:
        args += ["--ram-keep-gib", str(ram_keep_gib)]

    return {
        "exe": "component:strata-q4-lite",
        "args": args,
        "cwd": str(STRATA_TERMINAL_ROOT / "0.1.80"),
        "tokenizer": str(pack / "tokenizer"),
        "model_name": pack.name,
        "arch": DEFAULT_ARCH,
        "log": str(_state_dir() / f"strata-engine-{port}.log"),
        "lib_dirs": [],
        "port": port,
        "drafting": "off",
        "effort": "high",
        "thinking": "on",
        "ui_thinking_written": "on",
        "own_gguf_dir": str(model_dir),
        "own_gguf_files": {"shard1": str(gguf_path), "shard2": str(ple_path)},
        "gpu": 0,
        "gpus_asked": True,
        "shape_title": "Qwen Qwen4-35B-A3B",
        "custom": True,
        "display_name": "Qwen4-35B-A3B-Heretic-v3-UD-IQ4_XS",
        "base_family": "qwen4-35b-a3b",
        "base_model": "UD-IQ4_XS",
        "custom_source": str(gguf_path),
        "mtp": False,
        "state_epoch": 1,
    }


def write_config(cfg: dict, path: Path) -> Path:
    """配置落盘（UTF-8 JSON，缩进 1 与 Strata 自身产出同形）。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


# ---------- 启动 / 停止 ----------

def _wait_healthy(port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _strata_healthy(port):
            return True
        time.sleep(HEALTH_INTERVAL_SECONDS)
    return False


def _stop_by_pid(port: int) -> bool:
    """按 pidfile 终止服务进程树；pid 复用有命令行校验。"""
    pid = _read_pidfile(port)
    if pid is None:
        return True
    if not _pid_alive(pid):
        _clear_pidfile(port)
        return True
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        pass
    deadline = time.monotonic() + STOP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            _clear_pidfile(port)
            return True
        time.sleep(1.0)
    _clear_pidfile(port)
    return not _pid_alive(pid)


def cmd_start(args: argparse.Namespace) -> int:
    port = args.port or _port_from_url(default_base_url())
    if _strata_healthy(port):
        print(f"[strata] 已在运行（{_base(port)}），幂等返回")
        return 0

    occupied = _probe_any(port)
    if occupied and occupied != "strata":
        print(f"[strata] 端口 {port} 被 {occupied} 占用，需先停止该渠道（8900 单活互斥）", file=sys.stderr)
        return 1

    terminal = find_terminal_root()
    if terminal is None:
        print(f"[strata] 未找到 Strata 终端根（需 serve/server.py + python/）：{STRATA_TERMINAL_ROOT}",
              file=sys.stderr)
        return 1
    engine = find_engine()
    if engine is None:
        print(f"[strata] 未找到 Strata 引擎（strata.exe）：{STRATA_ENGINE_ROOT}", file=sys.stderr)
        return 1

    profile = args.profile or DEFAULT_PROFILE
    context = args.ctx or CTX_PROFILES.get(profile, CTX_PROFILES[DEFAULT_PROFILE])
    data_dir = Path(args.data_dir) if args.data_dir else STRATA_DATA_DIR

    try:
        cfg = build_config(
            port=port,
            context=context,
            model_dir=Path(args.model_dir) if args.model_dir else QWEN_MODEL_DIR / "qwen4-35b-a3b",
            data_dir=data_dir,
            gguf=args.gguf or "",
            ram_keep_gib=args.ram_keep_gib,
        )
    except FileNotFoundError as exc:
        print(f"[strata] 配置生成失败：{exc}", file=sys.stderr)
        return 1

    cfg_path = write_config(cfg, _state_dir() / f"strata-{port}.json")
    log_path = _state_dir() / f"strata-server-{port}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    python = terminal / "python" / "python.exe"
    server = terminal / "serve" / "server.py"
    print(f"[strata] 启动引擎：{engine}")
    print(f"[strata] 配置：{cfg_path}")
    print(f"[strata] 日志：{log_path}")
    print(f"[strata] 上下文 {context}（档位 {profile}），首次启动约 5-7 分钟（PLE 锁页 + 专家加载）")

    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    with open(log_path, "ab") as logf:
        proc = subprocess.Popen(
            [str(python), str(server), "--engine", "strata", "--config", str(cfg_path),
             "--port", str(port)],
            cwd=str(terminal),
            stdout=logf, stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )
    _write_pidfile(port, proc.pid)
    print(f"[strata] 进程 pid={proc.pid}，等待就绪（最长 {int(HEALTH_TIMEOUT_SECONDS)}s）...")

    if not _wait_healthy(port, HEALTH_TIMEOUT_SECONDS):
        print("[strata] 启动超时：引擎未在期限内就绪，详见日志", file=sys.stderr)
        _stop_by_pid(port)
        return 1
    print(f"[strata] 就绪：{_base(port)}/v1")
    return 0


def cmd_stop(args: argparse.Namespace) -> int:
    port = args.port or _port_from_url(default_base_url())
    if not _pid_alive(_read_pidfile(port) or 0) and not _strata_healthy(port):
        print(f"[strata] 未在运行（端口 {port}），幂等返回")
        _clear_pidfile(port)
        return 0
    ok = _stop_by_pid(port)
    if not ok:
        print(f"[strata] 停止失败：pid {_read_pidfile(port)} 仍未退出", file=sys.stderr)
        return 1
    print(f"[strata] 已停止（端口 {port}）")
    return 0


def cmd_restart(args: argparse.Namespace) -> int:
    rc = cmd_stop(args)
    if rc != 0:
        return rc
    time.sleep(2.0)
    return cmd_start(args)


def cmd_status(args: argparse.Namespace) -> int:
    port = args.port or _port_from_url(default_base_url())
    pid = _read_pidfile(port)
    alive = _pid_alive(pid or 0)
    healthy = _strata_healthy(port)
    if healthy:
        try:
            data = _get_json(_base(port) + "/health", 3.0)
        except (OSError, urllib.error.URLError, ValueError):
            data = {}
        print(f"[strata] 运行中：{_base(port)}  pid={pid}  "
              f"ctx={data.get('max_context')}  model={data.get('model')}")
        return 0
    if alive:
        print(f"[strata] 进程在但未就绪：pid={pid}（首次加载中？查日志）")
        return 1
    print(f"[strata] 未运行（端口 {port}）")
    return 1


# ---------- CLI ----------

def build_parser() -> argparse.ArgumentParser:
    """子命令与旗标（8900 适配器按名注入 --ctx/--gguf/--profile/--data-dir/--ram-keep-gib）。"""
    parser = argparse.ArgumentParser(
        description="Strata 渠道本地文字模型生命周期（Qwen4-35B-A3B）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def _common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--port", type=int, default=None, help="服务端口（缺省取 QED_MODEL_URL）")
        p.add_argument("--ctx", type=int, default=None, help="上下文长度（覆盖 --profile）")
        p.add_argument("--profile", default=None, help="上下文档位 24k/32k/64k/128k（缺省 64k）")
        p.add_argument("--gguf", default=None, help="第一分片 GGUF 路径（缺省按目录解析）")
        p.add_argument("--model-dir", default=None, help="模型目录（缺省 model/qwen/qwen4-35b-a3b）")
        p.add_argument("--data-dir", default=None, help="Strata 预处理数据目录")
        p.add_argument("--ram-keep-gib", type=int, default=None,
                       help="引擎保留的可用内存 GiB（只改决策门槛，不缩小副本）")

    for name, func in (("start", cmd_start), ("stop", cmd_stop),
                       ("restart", cmd_restart), ("status", cmd_status)):
        p = sub.add_parser(name)
        _common(p)
        p.set_defaults(func=func)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
