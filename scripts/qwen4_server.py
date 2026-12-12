"""Qwen4-35B-A3B 本地 llama-server 启停脚本（REQ-174 部署，2026-12-05）。

用法：
    python scripts/qwen4_server.py start   # 启动 llama-server（后台），等待 /health 就绪
    python scripts/qwen4_server.py stop    # 停止服务进程
    python scripts/qwen4_server.py status  # 查询运行状态与显存占用

固定参数（REQ-174 部署定稿，2026-12-05 诊断定谳）：
    模型  = model/qwen/UD-IQ4_XS 两分片（llama.cpp 自动读分片）
    engram = model/qwen/engram IQ4_NL（--ple，20B n-gram 嵌入查表；冷页首跑慢是已知行为，
             业务侧批量任务先跑一轮热身再计吞吐）
    上下文 = 8192（首轮探路档，稳定后可经 --ctx 升）
    --cpu-moe：专家层全部留 CPU（--n-cpu-moe 数字形式触发 GGML 断言崩溃，勿用）
    --load-mode none：禁 mmap，模型 17GB 一次性入 RAM（防工作集换页，TPS 2.89→43 的关键）
    -ub 2048：prefill 物理批（短 prompt 预填充提速明显）
    实测：热身稳态 41.65 TPS（2048 输出），首跑仅 6-8 TPS（engram 冷页换入）
    端口 8905；推理温度等采样参数由请求侧控制，不在服务端固定。

退出码：start 成功 0；已启动 0；超时/失败 1。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "tmp" / "lm-bench-1204" / "llamacpp" / "llama-server.exe"
MODEL = ROOT / "model" / "qwen" / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
ENGRAM = ROOT / "model" / "qwen" / "engram_Qwen4-35B-A3B-engram-IQ4_NL.gguf_file"
PID_FILE = ROOT / "tmp" / "lm-bench-1204" / "llama-server.pid"
LOG_FILE = ROOT / "tmp" / "lm-bench-1204" / "llama-server.log"
PORT = 8905  # 8901 已被 QED-Tracker 占用；8905 为本实验专用端口
CTX = 24576  # 生产 DomainPipeline/CoursePipeline 强制 max_tokens>=16384，输入约 2-5K，
             # 8192 档装不下（12-03 双模型配置档同 24576 基线）


def server_args() -> list[str]:
    return [
        "-m", str(MODEL),
        "--ple", str(ENGRAM),
        "-fa", "on",
        "-ctk", "q8_0", "-ctv", "q8_0",
        "-c", str(CTX),
        "--cpu-moe",
        "--load-mode", "none",
        "-ub", "2048",
        "-ngl", "999999",
        "--no-mmproj",
        "--host", "127.0.0.1", "--port", str(PORT),
        "--threads", str(os.cpu_count() or 8),
        "--no-webui",
    ]


def pid() -> int | None:
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            if pid > 0:
                return pid
        except ValueError:
            pass
    return None


def alive(pid: int | None) -> bool:
    if pid is None:
        return False
    try:
        subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True,
                       check=False, timeout=15)
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                             capture_output=True, text=True, timeout=15).stdout
        return str(pid) in out
    except Exception:  # noqa: BLE001
        return False


def health(timeout: float = 5.0) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=timeout) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def start() -> int:
    if health():
        print(f"already running (port {PORT} healthy)")
        return 0
    if PID_FILE.exists():
        PID_FILE.unlink()
    if not BIN.exists() or not MODEL.exists() or not ENGRAM.exists():
        print("missing binary or model file:", BIN if not BIN.exists() else
              (MODEL if not MODEL.exists() else ENGRAM))
        return 1
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_fh = open(LOG_FILE, "ab")
    proc = subprocess.Popen(
        [str(BIN), *server_args()],
        stdout=log_fh, stderr=subprocess.STDOUT,
        cwd=str(BIN.parent), creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    PID_FILE.write_text(str(proc.pid))
    print(f"llama-server starting pid={proc.pid} port={PORT} ctx={CTX} (log: {LOG_FILE.name})")
    deadline = time.monotonic() + 900  # 30B 首次加载给 15 分钟
    while time.monotonic() < deadline:
        time.sleep(5)
        if health():
            print(f"READY after {int(time.monotonic() - (deadline - 900))}s "
                  f"— http://127.0.0.1:{PORT}")
            return 0
        if not alive(proc.pid):
            print("process died during startup — last log lines:")
            print("".join(LOG_FILE.read_bytes().decode("utf-8", errors="replace")
                          .splitlines(keepends=True)[-25:]))
            return 1
    print("TIMEOUT waiting /health — last log lines:")
    print("".join(LOG_FILE.read_bytes().decode("utf-8", errors="replace")
                  .splitlines(keepends=True)[-25:]))
    return 1


def stop() -> int:
    p = pid()
    if p and alive(p):
        subprocess.run(["taskkill", "/PID", str(p), "/T", "/F"],
                       capture_output=True, check=False, timeout=30)
        print(f"killed pid {p}")
    else:
        print("no live pid record")
    # 兜底：按映像名清扫（防孤儿）
    subprocess.run(["taskkill", "/IM", "llama-server.exe", "/F"],
                   capture_output=True, check=False, timeout=30)
    PID_FILE.unlink(missing_ok=True)
    time.sleep(2)
    print("stopped" if not health(2.0) else "WARNING: port still responding")
    return 0


def status() -> int:
    p = pid()
    live = alive(p)
    print(f"pid_record={p} alive={live} health={health(2.0)} port={PORT}")
    try:
        subprocess.run(["nvidia-smi",
                        "--query-gpu=memory.used,memory.total,utilization.gpu",
                        "--format=csv,noheader"], timeout=15)
    except Exception as exc:  # noqa: BLE001
        print("nvidia-smi fail:", exc)
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "start":
        return start()
    if cmd == "stop":
        return stop()
    if cmd == "status":
        return status()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
