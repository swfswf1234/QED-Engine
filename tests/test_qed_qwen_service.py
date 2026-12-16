"""
模块职责：守护 scripts/text-model/qed_qwen_service.py（本地文字模型生命周期）契约——
llama-server 启停、健康探测（QED_MODEL_URL / 默认 5001/v1）、manifest 读取、子命令结构。
设计关联（DesignRef）：docs/design/llm-gateway.md
实现状态：Current
被测代码：scripts/text-model/qed_qwen_service.py
"""

import json
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "text-model" / "qed_qwen_service.py"
MANIFEST = ROOT / "model" / "qwen" / "manifest.json"


@pytest.fixture(autouse=True)
def _isolate_guard_state(tmp_path, monkeypatch):
    """看门狗状态文件默认落 logs/（真实目录）：测试一律隔离，绝不读写真实运行态。"""
    monkeypatch.setenv("QED_QWEN_STATE_DIR", str(tmp_path / "state"))


def test_qwen_script_exists():
    assert SCRIPT.is_file(), "scripts/text-model/qed_qwen_service.py 不存在"


def test_qwen_script_contract():
    """llama-server 命令 + 健康端点 + manifest 读取 + 子命令齐全。"""
    src = SCRIPT.read_text(encoding="utf-8")
    assert "llama-server" in src, "应使用 llama-server"
    assert "/v1/models" in src, "健康探测应检查 /v1/models"
    assert "QED_MODEL_URL" in src, "应读取 QED_MODEL_URL 环境变量"
    assert "manifest" in src, "应读取 manifest.json"
    assert "5001" in src, "默认端口应为 5001"
    for cmd in ("start", "stop", "restart", "status"):
        assert cmd in src, f"脚本缺少子命令 {cmd}"


def test_qwen_manifest_exists():
    """model/qwen/manifest.json 应存在（W2 骨架）。"""
    assert MANIFEST.is_file(), "model/qwen/manifest.json 不存在"
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert "active" in data, "manifest 缺少 active 字段"
    assert "serve" in data, "manifest 缺少 serve 字段"


def test_manifest_serve_matches_64k_profile_no_drift():
    """裸启（不带 --profile/--ncmoe）读 manifest.serve，必须与 64K 档位预设一致——
    否则用户裸启会拿到旧 ncmoe（2026-12-16 实测踩坑：manifest 24 / 预设 20）。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("qed_qwen_service_mod", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    serve = data.get("serve", {})
    assert data.get("active") == "qwen4-35b-a3b-64k"
    assert serve.get("ncmoe") == mod._profile_ncmoe("64k") == 20, \
        "manifest.serve.ncmoe 必须与 64K 档位预设同为 20（裸启不漂移）"
    assert serve.get("ctx") == mod._profile_ctx("64k") == 65536
    assert serve.get("mtp") is True, "64K 档 MTP on"


def test_qwen_health_probe(monkeypatch):
    """_health_ok：/v1/models 200 即就绪（默认 5001 尊重 QED_MODEL_URL）。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("qed_qwen_service_mod", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    import urllib.request

    class FakeResp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    calls: dict = {}

    def fake_urlopen(url, timeout=1.0):
        calls["url"] = url
        return FakeResp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    assert mod._health_ok(5001) is True
    assert "5001" in calls["url"] and "/v1/models" in calls["url"]


def test_qwen_start_without_llama_server(monkeypatch, capsys):
    """llama-server 未安装：cmd_start 返回 1 并给出明确提示。

    显式指定 llamacpp 后端并隔离 manifest：运行态 manifest.runtime 会随控制台切渠道变化，
    不隔离则该用例随本机状态时红时绿（BUGFIX-004 同型）。
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("qed_qwen_service_mod", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_find_llama_server", lambda: None)
    monkeypatch.setattr(mod, "_load_manifest", lambda: {"runtime": "llamacpp", "active": "x"})
    args = type("A", (), {"port": 5001, "model": None, "wait": 0.0, "backend": "llamacpp",
                          "no_watchdog": True})()
    assert mod.cmd_start(args) == 1
    out = capsys.readouterr().out
    assert "llama-server 未安装" in out


def test_qwen_stop_no_process(capsys, monkeypatch):
    """stop 未找到进程：返回 0 并提示。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("qed_qwen_service_mod", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # monkeypatch netstat to return empty
    import subprocess
    orig_run = subprocess.run

    def fake_run(cmd, **kwargs):
        class R:
            returncode = 0
            stdout = ""
        return R()

    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)  # 隔离真实 LM Studio
    subprocess.run = fake_run
    try:
        args = type("A", (), {"port": 5001})()
        assert mod.cmd_stop(args) == 0
    finally:
        subprocess.run = orig_run


# ---------- llama-server 回退与参数构建（ARCH-033 W3） ----------


def _load_script_mod():
    import importlib.util

    spec = importlib.util.spec_from_file_location("qed_qwen_service_w3", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_find_llama_server_prefers_cuda_and_numeric_version(tmp_path, monkeypatch):
    """PATH 无 llama-server 且仓库无内置 b12977 时回退 LM Studio backends：CUDA 优先、版本按数值比较。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod.shutil, "which", lambda _n: None)
    monkeypatch.setattr(mod, "PINNED_LLAMACPP_DIR", tmp_path / "no-pinned")  # 隔离仓库内置运行时
    base = tmp_path / "backends"
    for name in ("llama.cpp-win-x86_64-avx2-2.5.0",
                 "llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.44.0",
                 "llama.cpp-win-x86_64-avx2-2.41.0"):
        d = base / name
        d.mkdir(parents=True)
        (d / "llama-server.exe").write_text("")
    monkeypatch.setattr(mod, "_lmstudio_backends_dir", lambda: base)
    assert mod._find_llama_server() == str(
        base / "llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.44.0" / "llama-server.exe")
    (base / "llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.44.0" / "llama-server.exe").unlink()
    assert mod._find_llama_server() == str(
        base / "llama.cpp-win-x86_64-avx2-2.41.0" / "llama-server.exe")
    monkeypatch.setattr(mod, "_lmstudio_backends_dir", lambda: tmp_path / "missing")
    assert mod._find_llama_server() is None


def test_build_server_cmd_cli_params_beat_manifest(tmp_path):
    """CLI 参数 > manifest serve 兼容回退；fa/parallel/mmproj 兄弟文件入令。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    (tmp_path / "mmproj-F16.gguf").write_text("")
    manifest = {"serve": {"ctx": 8192, "n_gpu_layers": -1}}
    cmd = mod._build_server_cmd(manifest, 5001, model,
                                cli={"ctx": 16384, "ngl": -1, "fa": True, "parallel": 2})
    assert cmd[cmd.index("--ctx-size") + 1] == "16384"
    assert cmd[cmd.index("--n-gpu-layers") + 1] == "-1"
    assert cmd[cmd.index("--flash-attn") + 1] == "on"  # 真机 llama-server 需取值（裸旗标吞后续参数）
    assert cmd[cmd.index("--parallel") + 1] == "2"
    assert cmd[cmd.index("--mmproj") + 1] == str(tmp_path / "mmproj-F16.gguf")


def test_build_server_cmd_manifest_fallback_without_cli(tmp_path):
    """无 CLI 参数时保持旧行为：manifest serve 兼容读取，无 fa/parallel/mmproj。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    cmd = mod._build_server_cmd({"serve": {"ctx": 8192, "n_gpu_layers": -1}}, 5001, model)
    assert cmd[cmd.index("--ctx-size") + 1] == "8192"
    assert "--flash-attn" not in cmd and "--parallel" not in cmd and "--mmproj" not in cmd


def test_resolve_gguf_ref_under_lmstudio_models(tmp_path, monkeypatch):
    """GGUF 引用解析：绝对路径直用；仓库相对 model/… 挂仓库根；其余相对路径挂 ~/.lmstudio/models。"""
    mod = _load_script_mod()
    models = tmp_path / "models"
    (models / "pub").mkdir(parents=True)
    (models / "pub" / "q.gguf").write_text("")
    monkeypatch.setattr(mod, "_lmstudio_models_dir", lambda: models)
    assert mod._resolve_gguf_path("pub/q.gguf") == models / "pub" / "q.gguf"
    assert mod._resolve_gguf_path(str(models / "pub" / "q.gguf")) == models / "pub" / "q.gguf"
    try:
        mod._resolve_gguf_path("pub/none.gguf")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("缺失 GGUF 应抛 FileNotFoundError")


def test_resolve_gguf_ref_repo_model_dir(tmp_path):
    """Qwen4 分片引用：model/qwen/… 相对路径挂仓库根（不受 ~/.lmstudio 影响）。"""
    mod = _load_script_mod()
    ref = "model/qwen/qwen4-35b-a3b/UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    assert mod._resolve_gguf_path(ref) == mod.ROOT / "model" / "qwen" / "qwen4-35b-a3b" / \
        "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"


def test_resolve_model_path_profile_suffixed_identity(tmp_path, monkeypatch):
    """manifest.active 为带档位后缀的身份名（qwen4-35b-a3b-128k/-64k）时应回落到
    规范模型目录 qwen4-35b-a3b 取第 1 分片——否则 CLI 直起 128K 档报目录不存在。"""
    mod = _load_script_mod()
    model_dir = tmp_path / "qwen" / "qwen4-35b-a3b"
    model_dir.mkdir(parents=True)
    shard = model_dir / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    shard.write_text("")
    monkeypatch.setattr(mod, "QWEN_MODEL_DIR", tmp_path / "qwen")
    for active in ("qwen4-35b-a3b-128k", "qwen4-35b-a3b-64k", "qwen4-35b-a3b"):
        assert mod._resolve_model_path({"active": active}) == shard


def test_resolve_model_path_prefers_manifest_llamacpp_ref(tmp_path, monkeypatch):
    """多模型同居一个目录时：manifest 登记了 llamacpp 模型引用就优先用它，
    不能按字母序误选到同目录另一套模型的 shard（2026-12-15 清理后复现的 bug）。"""
    mod = _load_script_mod()
    model_dir = tmp_path / "model" / "qwen" / "qwen4-35b-a3b"
    model_dir.mkdir(parents=True)
    wanted = model_dir / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    wanted.write_text("")
    other = model_dir / "A-Uncensored-Heretic-UD-IQ4_XS-00001-of-00002.gguf"
    other.write_text("")
    monkeypatch.setattr(mod, "QWEN_MODEL_DIR", tmp_path / "model" / "qwen")
    manifest = {
        "active": "qwen4-35b-a3b-64k",
        "backends": {"llamacpp": {"model": "model/qwen/qwen4-35b-a3b/" + wanted.name}},
    }
    # 相对路径以仓库根解析；把 ROOT 指到 tmp_path 让引用落在临时目录
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    assert mod._resolve_model_path(manifest) == wanted


def test_pick_first_shard_never_selects_heretic(tmp_path):
    """目录里同时有 Heretic 与正式 UD-IQ4_XS 时，字母序回退也不得选中 Heretic
    （2026-12-16 终审：fallback 字母序首个恰好是 Heretic，构成误加载风险）。"""
    mod = _load_script_mod()
    model_dir = tmp_path / "qwen4-35b-a3b"
    model_dir.mkdir()
    heretic = model_dir / "Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf"
    heretic.write_text("")
    canonical = model_dir / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    canonical.write_text("")
    assert mod._pick_first_shard(model_dir) == canonical


def test_resolve_model_path_missing_dir_still_raises(tmp_path, monkeypatch):
    """非档位后缀的缺失模型目录仍应抛 FileNotFoundError（回落不能无边界吞错）。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "QWEN_MODEL_DIR", tmp_path / "qwen")
    with pytest.raises(FileNotFoundError):
        mod._resolve_model_path({"active": "no-such-model"})


def test_cmd_start_uses_gguf_ref_and_param_flags(tmp_path, monkeypatch):
    """cmd_start：--gguf 引用 + 参数旗标进 llama-server 命令；manifest 缺失不阻塞。"""
    import types as _types

    mod = _load_script_mod()
    models = tmp_path / "models"
    (models / "pub").mkdir(parents=True)
    gguf = models / "pub" / "q.gguf"
    gguf.write_text("")
    logs = tmp_path / "logs"
    logs.mkdir()
    monkeypatch.setattr(mod, "_lmstudio_models_dir", lambda: models)
    monkeypatch.setattr(mod, "LOG_DIR", logs)  # 日志落临时目录（真实 logs/ 受沙箱保护）
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_find_llama_server", lambda: str(tmp_path / "llama-server.exe"))
    monkeypatch.setattr(mod, "_yield_port", lambda port, force=False, keep="": True)
    captured = {}

    class _P:
        pid = 42

    def fake_popen(cmd, **_kw):
        captured["cmd"] = cmd
        return _P()

    monkeypatch.setattr(mod.subprocess, "Popen", fake_popen)
    args = _types.SimpleNamespace(port=5001, wait=0.0, gguf="pub/q.gguf", backend="llamacpp",
                                  profile=None, ctx=16384, ngl=-1, fa=True, parallel=None,
                                  warmup=False, keepalive=0.0, watchdog=0.0,
                                  no_watchdog=True)  # 关掉自动挂守护，只断言 llama-server 命令
    assert mod.cmd_start(args) == 0
    cmd = captured["cmd"]
    assert cmd[0] == str(tmp_path / "llama-server.exe")
    assert cmd[cmd.index("--model") + 1] == str(gguf)
    assert cmd[cmd.index("--ctx-size") + 1] == "16384"
    assert cmd[cmd.index("--flash-attn") + 1] == "on"


# ---------- Qwen4 参数旗标（2026-12-05，Qwen4 调优计划 W7） ----------


def test_build_server_cmd_qwen4_flags(tmp_path):
    """Qwen4 新旗标：cpu-moe/load-mode/ub/ple/threads/np 进 llama-server 命令。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    engram = tmp_path / "engram.gguf_file"
    engram.write_text("")
    cmd = mod._build_server_cmd({}, 5001, model, cli={
        "ctx": 24576, "ngl": -1, "fa": True,
        "cpu_moe": True, "load_mode": "none", "ub": 2048,
        "ple": str(engram), "parallel": 1, "threads": 24})
    assert "--cpu-moe" in cmd
    assert cmd[cmd.index("--load-mode") + 1] == "none"
    assert cmd[cmd.index("--batch-size") + 1] == "2048"
    assert cmd[cmd.index("--ple") + 1] == str(engram)
    assert cmd[cmd.index("--threads") + 1] == "24"
    assert cmd[cmd.index("--parallel") + 1] == "1"


def test_build_server_cmd_qwen4_no_mmproj_suppresses_brother_file(tmp_path):
    """Qwen4 无 mmproj：no_mmproj=True 时兄弟 mmproj 文件不入令（纯文字实例）。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    (tmp_path / "mmproj-F16.gguf").write_text("")
    cmd = mod._build_server_cmd({}, 5001, model, cli={"no_mmproj": True})
    assert "--mmproj" not in cmd
    assert "--no-mmproj" in cmd


def test_cli_argparse_carries_qwen4_flags():
    """argparse start/restart 携带 Qwen4 旗标（8900 经 registry 注入）。"""
    mod = _load_script_mod()
    parser = mod.build_parser()
    args = parser.parse_args([
        "start", "--gguf", "a.gguf", "--cpu-moe", "--load-mode", "none",
        "--ub", "2048", "--ple", "e.gguf", "--threads", "24", "--parallel", "1",
        "--no-mmproj"])
    assert args.cpu_moe is True and args.load_mode == "none"
    assert args.ub == 2048 and args.ple == "e.gguf"
    assert args.threads == 24 and args.parallel == 1 and args.no_mmproj is True


# ---------- DEFECT-019：netstat 输出容错解码（GBK 表头击穿 text=True → stdout=None） ----------


def test_qwen_stop_declares_tolerant_decode_and_survives_none_stdout(monkeypatch, capsys):
    """DEFECT-019 S1：`netstat -ano` 调用带 errors="replace"，输出不可用时降级为「无进程」。"""
    mod = _load_script_mod()
    captured: dict = {}

    class _R:
        returncode = 0
        stdout = None

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured.update(kwargs)
        return _R()

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)  # 隔离真实 LM Studio
    args = type("A", (), {"port": 5001})()

    assert mod.cmd_stop(args) == 0
    assert captured.get("errors") == "replace", "subprocess.run 应带 errors='replace' 容忍 GBK 输出"
    assert "no llama-server process found" in capsys.readouterr().out


# ---------- W9：三后端互斥 / W3 专家分层 / W4 投机解码 / W5 看门狗 ----------


def test_find_llama_server_prefers_pinned_build_over_lmstudio_backends(tmp_path, monkeypatch):
    """W9 根因回归：仓库内置 b12977 必须排在 LM Studio 自带后端之前。

    LM Studio 2.71.0 后端不认识 --ple，回退过去会 `error: invalid argument: --ple` 启动即死。
    """
    mod = _load_script_mod()
    monkeypatch.setattr(mod.shutil, "which", lambda _n: None)
    pinned_dir = tmp_path / "llamacpp-b12977"
    pinned_dir.mkdir()
    pinned = pinned_dir / "llama-server.exe"
    pinned.write_text("")
    monkeypatch.setattr(mod, "PINNED_LLAMACPP_DIR", pinned_dir)
    backends = tmp_path / "backends"
    (backends / "llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.84.0").mkdir(parents=True)
    (backends / "llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.84.0" / "llama-server.exe").write_text("")
    monkeypatch.setattr(mod, "_lmstudio_backends_dir", lambda: backends)
    monkeypatch.delenv("LLAMA_SERVER_PATH", raising=False)
    assert mod._find_llama_server() == str(pinned)


def test_resolve_backend_three_choices_only():
    """后端收敛为三种：default 跟随 manifest.runtime，llamacpp/lmstudio 强制；非法值报错。"""
    mod = _load_script_mod()
    assert mod.BACKEND_CHOICES == ("default", "llamacpp", "lmstudio")
    assert mod.resolve_backend({"runtime": "llamacpp"}, None) == "llamacpp"
    assert mod.resolve_backend({"runtime": "lmstudio"}, "default") == "lmstudio"
    assert mod.resolve_backend({"runtime": "llamacpp"}, "lmstudio") == "lmstudio"
    assert mod.resolve_backend({}, "default") == "llamacpp"  # 缺 runtime 缺省 llamacpp
    for bad in ("docker", "ollama", "vllm"):
        try:
            mod.resolve_backend({"runtime": "llamacpp"}, bad)
        except ValueError:
            continue
        raise AssertionError(f"后端 {bad} 应被拒绝")


def test_build_server_cmd_w3_expert_split(tmp_path):
    """W3：ncmoe 分层 + lazy-mode off + override-tensor 进命令，且不再给 --cpu-moe。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    cmd = mod._build_server_cmd({}, 5001, model, cli={
        "ncmoe": 12, "lazy_mode": "off", "override_tensor": "per_layer_token_embd=CPU",
        "cpu_moe": True, "parallel": 1})
    assert cmd[cmd.index("--n-cpu-moe") + 1] == "12"
    assert cmd[cmd.index("--lazy-mode") + 1] == "off"
    assert cmd[cmd.index("--override-tensor") + 1] == "per_layer_token_embd=CPU"
    assert "--cpu-moe" not in cmd, "ncmoe 分层在场时不应再全留 CPU"


def test_build_server_cmd_w4_mtp_speculative(tmp_path):
    """W4：--spec-type draft-mtp + --spec-draft-n-max N；多 slot 时拒绝（#33673）。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    cmd = mod._build_server_cmd({}, 5001, model, cli={"mtp": True, "mtp_depth": 2, "parallel": 1})
    assert cmd[cmd.index("--spec-type") + 1] == "draft-mtp"
    assert cmd[cmd.index("--spec-draft-n-max") + 1] == "2"
    try:
        mod._build_server_cmd({}, 5001, model, cli={"mtp": True, "parallel": 2})
    except ValueError:
        pass
    else:
        raise AssertionError("MTP + --parallel 2 应被拒绝（#33673）")


def test_build_server_cmd_no_mtp_overrides_manifest(tmp_path):
    """显式 --no-mtp 必须压过 manifest.serve.mtp=true：否则 128K 档关不掉投机解码。"""
    mod = _load_script_mod()
    model = tmp_path / "q.gguf"
    model.write_text("")
    manifest = {"serve": {"mtp": True, "mtp_depth": 2}}
    cmd = mod._build_server_cmd(manifest, 5001, model,
                                cli={"no_mtp": True, "parallel": 1})
    assert "--spec-type" not in cmd, "--no-mtp 在场时不应生成 draft-mtp"
    assert "--spec-draft-n-max" not in cmd


def test_cli_no_mtp_flag_and_serve_argv_roundtrip():
    """--no-mtp 旗标可解析且被 _serve_argv 序列化（看门狗重启沿用同一关闭状态）。"""
    mod = _load_script_mod()
    args = mod.build_parser().parse_args([
        "start", "--backend", "llamacpp", "--ctx", "131072", "--ncmoe", "24",
        "--no-mtp", "--mtp-depth", "2", "--parallel", "1"])
    assert args.no_mtp is True and args.mtp is None
    argv = mod._serve_argv(args)
    assert "--no-mtp" in argv, "看门狗重启必须保留 --no-mtp"
    again = mod.build_parser().parse_args(["watchdog", *argv])
    assert again.no_mtp is True


def test_ctx_profiles_map_to_resource_budget():
    """上下文档位：64k/128k 对应资源预算档（显存 13.1 / 13.5 GB），且各带 ncmoe 预设。"""
    mod = _load_script_mod()
    assert mod._profile_ctx("64k") == 65536
    assert mod._profile_ctx("128k") == 131072
    assert mod._profile_ctx("24k") == 24576
    assert mod._profile_ctx(None) is None
    assert mod._profile_ncmoe("64k") == 20
    assert mod._profile_ncmoe("128k") == 20, "2026-12-16 用户裁决：两档同为 ncmoe 20（与 8900 身份参数一致）"
    assert mod._profile_ncmoe(None) is None
    for bad in ("256k",):
        for fn in (mod._profile_ctx, mod._profile_ncmoe):
            try:
                fn(bad)
            except ValueError:
                continue
            raise AssertionError(f"未知档位 {bad} 应报错")


def test_cli_carries_backend_profile_and_watchdog():
    """CLI：--backend / --profile / --ncmoe / --watchdog 可解析。"""
    mod = _load_script_mod()
    args = mod.build_parser().parse_args([
        "start", "--backend", "lmstudio", "--profile", "64k", "--ncmoe", "12",
        "--lazy-mode", "off", "--override-tensor", "per_layer_token_embd=CPU",
        "--mtp", "--mtp-depth", "2", "--watchdog"])
    assert args.backend == "lmstudio" and args.profile == "64k"
    assert args.ncmoe == 12 and args.lazy_mode == "off"
    assert args.override_tensor == "per_layer_token_embd=CPU"
    assert args.mtp is True and args.mtp_depth == 2
    assert args.watchdog == mod.DEFAULT_WATCHDOG_SECONDS


def test_watchdog_restarts_after_consecutive_failures(monkeypatch, capsys):
    """W5 看门狗：连续 3 次心跳失败触发自动重启，重启成功后继续心跳。"""
    mod = _load_script_mod()
    calls = {"chat": 0, "restart": 0}

    def fake_chat(port, prompt, max_tokens, timeout=900.0):
        calls["chat"] += 1
        if calls["chat"] <= 3:
            raise OSError("connection refused")
        if calls["chat"] >= 6:
            raise KeyboardInterrupt  # 第 2 轮心跳后退出循环
        return {"timings": {"predicted_per_second": 50.0}}

    monkeypatch.setattr(mod, "_chat", fake_chat)
    monkeypatch.setattr(mod, "_health_ok", lambda port: True)  # 跳过首载宽限轮询
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    monkeypatch.setattr(mod, "_restart_backend",
                        lambda port, args: calls.__setitem__("restart", calls["restart"] + 1) or 0)
    args = type("A", (), {"watchdog": 0.01, "port": 5001})()
    assert mod._watchdog(5001, args) == 0
    assert calls["restart"] == 1, "连续 3 次失败应触发 1 次自动重启"
    out = capsys.readouterr().out
    assert "心跳失败" in out and "自动重启" in out


def test_watchdog_returns_nonzero_when_restart_fails(monkeypatch, capsys):
    """W5 看门狗：自动重启失败时退出码 1（不静默吞掉）。"""
    mod = _load_script_mod()

    def fake_chat(*_a, **_kw):
        raise OSError("dead")

    monkeypatch.setattr(mod, "_chat", fake_chat)
    monkeypatch.setattr(mod, "_health_ok", lambda port: True)  # 跳过首载宽限轮询
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    monkeypatch.setattr(mod, "_restart_backend", lambda port, args: 1)
    args = type("A", (), {"watchdog": 0.01, "port": 5001})()
    assert mod._watchdog(5001, args) == 1
    assert "自动重启失败" in capsys.readouterr().out


def test_watchdog_subcommand_attaches_to_running_instance(monkeypatch, capsys):
    """W5：`watchdog` 子命令可给**已运行**实例挂守护（start --watchdog 在已运行时会直接退出）。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_health_ok", lambda port: True)
    seen: dict = {}

    def fake_watchdog(port, args):
        seen["port"] = port
        seen["interval"] = args.watchdog
        return 0

    monkeypatch.setattr(mod, "_watchdog", fake_watchdog)
    args = mod.build_parser().parse_args(["watchdog", "--interval", "45"])
    args.port = 5001
    assert mod.cmd_watchdog(args) == 0
    assert seen == {"port": 5001, "interval": 45.0}


def test_watchdog_subcommand_requires_running_instance(monkeypatch, capsys):
    """W5：端口无就绪实例时 watchdog 子命令返回 1 并提示先 start。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    args = mod.build_parser().parse_args(["watchdog"])
    args.port = 5001
    assert mod.cmd_watchdog(args) == 1
    assert "先 start 再挂看门狗" in capsys.readouterr().out


def test_yield_port_stops_lmstudio_then_llamacpp(monkeypatch, capsys):
    """互斥让位：端口被占时先停 LM Studio（若可达）再按端口停 llama-server，直至端口空闲。"""
    mod = _load_script_mod()
    seq = {"listen": [True, False]}
    stopped: dict = {}

    def fake_listen(port):
        return {1234} if (seq["listen"] and seq["listen"].pop(0)) else set()

    monkeypatch.setattr(mod, "_listening_pids", fake_listen)
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: True)
    monkeypatch.setattr(mod, "_stop_lmstudio", lambda: stopped.__setitem__("lmstudio", True))
    monkeypatch.setattr(mod, "_process_name", lambda pid: "llama-server.exe")
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: type("R", (), {"returncode": 0})())
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    assert mod._yield_port(5001) is True
    assert stopped.get("lmstudio") is True, "占位者是 LM Studio 时应先卸载并停 server"
    assert "先让位" in capsys.readouterr().out


def test_yield_port_keeps_same_backend(monkeypatch, capsys):
    """让位不误停同一后端：keep='lmstudio' 且 LM Studio 已在位时直接放行（不停自己）。"""
    mod = _load_script_mod()
    stopped: dict = {}
    monkeypatch.setattr(mod, "_listening_pids", lambda port: {14172})
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: True)
    monkeypatch.setattr(mod, "_stop_lmstudio", lambda: stopped.__setitem__("lmstudio", True))
    assert mod._yield_port(5001, keep="lmstudio") is True
    assert "lmstudio" not in stopped, "目标后端已在位时不应把它停掉"
    assert "先让位" not in capsys.readouterr().out


def test_yield_port_keeps_llamacpp_when_present(monkeypatch):
    """keep='llamacpp' 且 llama-server 在位时直接放行（不重复停启）。"""
    mod = _load_script_mod()
    called: dict = {}
    monkeypatch.setattr(mod, "_listening_pids", lambda port: {999})
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)
    monkeypatch.setattr(mod, "cmd_stop", lambda args: called.__setitem__("stop", True))
    assert mod._yield_port(5001, keep="llamacpp") is True
    assert "stop" not in called


# ---------- W10：停止须同步停看门狗（用户实报：点停止后 Qwen4 又被重启） ----------


def _stop_args(mod, **over):
    base = {"port": 5001, "force": False, "guard": "stop"}
    base.update(over)
    return type("A", (), base)()


def test_stop_sets_intent_and_kills_guard(monkeypatch, capsys):
    """W10 根因回归：stop 必须置停止意图并终止看门狗，否则守护 3 次心跳失败后会把模型拉回来。"""
    mod = _load_script_mod()
    calls: dict = {}
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)
    monkeypatch.setattr(mod, "_listening_pids", lambda port: set())
    monkeypatch.setattr(mod, "_write_guard_state",
                        lambda port, **kw: calls.setdefault("writes", []).append(kw))
    monkeypatch.setattr(mod, "_stop_guard", lambda port: calls.__setitem__("guard", port))

    assert mod.cmd_stop(_stop_args(mod)) == 0
    assert calls["writes"][0].get("stopped") is True, "stop 必须先置停止意图"
    assert calls["guard"] == 5001, "stop 必须同步终止看门狗"
    assert "no llama-server process found" in capsys.readouterr().out


def test_stop_guard_keep_keeps_watchdog_running(monkeypatch):
    """restart 路径（guard=keep）：只停后端，不置停止意图、不杀守护（靠维护窗口防抢跑）。"""
    mod = _load_script_mod()
    calls: dict = {}
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)
    monkeypatch.setattr(mod, "_listening_pids", lambda port: set())
    monkeypatch.setattr(mod, "_write_guard_state",
                        lambda port, **kw: calls.setdefault("writes", []).append(kw))
    monkeypatch.setattr(mod, "_stop_guard", lambda port: calls.__setitem__("guard", port))

    assert mod.cmd_stop(_stop_args(mod, guard="keep")) == 0
    assert "writes" not in calls and "guard" not in calls


def test_stop_guard_detach_kills_guard_without_stop_intent(monkeypatch):
    """后端让位（guard=detach）：摘掉旧守护但不留停止意图，新后端才能被守护接管。"""
    mod = _load_script_mod()
    calls: dict = {}
    monkeypatch.setattr(mod, "_lmstudio_reachable", lambda port: False)
    monkeypatch.setattr(mod, "_listening_pids", lambda port: set())
    monkeypatch.setattr(mod, "_write_guard_state",
                        lambda port, **kw: calls.setdefault("writes", []).append(kw))
    monkeypatch.setattr(mod, "_stop_guard", lambda port: calls.__setitem__("guard", port))

    assert mod.cmd_stop(_stop_args(mod, guard="detach")) == 0
    assert "writes" not in calls, "让位不得置停止意图"
    assert calls["guard"] == 5001


def test_watchdog_exits_on_stop_intent_instead_of_restarting(monkeypatch, capsys):
    """W10 关键语义：心跳失败已累计到阈值，但停止意图置位 → 不重启，直接退出。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_health_ok", lambda port: True)
    monkeypatch.setattr(mod, "_chat", lambda *a, **k: (_ for _ in ()).throw(OSError("dead")))
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    monkeypatch.setattr(mod, "_restart_backend",
                        lambda port, args: pytest.fail("停止意图置位后不得重启"))
    mod._write_guard_state(5001, stopped=True)

    args = type("A", (), {"watchdog": 0.01, "port": 5001})()
    assert mod._watchdog(5001, args) == 0
    assert "人工停止标记" in capsys.readouterr().out


def test_watchdog_skips_restart_during_maintenance_window(monkeypatch, capsys):
    """restart 维护窗口内失活只记日志不抢跑，窗口过后才允许自动重启。"""
    mod = _load_script_mod()
    mod._write_guard_state(5001, maintenance_until=time.time() + 600)
    seen = {"restart": 0}

    def fake_chat(*_a, **_kw):
        seen["restart"] += 1
        if seen["restart"] >= 4:  # 窗口内 3 次失败后退出
            raise KeyboardInterrupt
        raise OSError("dead")

    monkeypatch.setattr(mod, "_health_ok", lambda port: True)
    monkeypatch.setattr(mod, "_chat", fake_chat)
    monkeypatch.setattr(mod.time, "sleep", lambda _s: None)
    monkeypatch.setattr(mod, "_restart_backend",
                        lambda port, args: pytest.fail("维护窗口内不得重启"))
    args = type("A", (), {"watchdog": 0.01, "port": 5001})()
    assert mod._watchdog(5001, args) == 0
    assert "维护窗口" in capsys.readouterr().out


def test_watchdog_subcommand_refuses_when_stop_intent_set(monkeypatch, capsys):
    """用户停掉的模型不得被守护拉起：有停止意图时 watchdog 拒绝挂载。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_health_ok", lambda port: True)
    mod._write_guard_state(5001, stopped=True)
    args = mod.build_parser().parse_args(["watchdog"])
    args.port = 5001
    assert mod.cmd_watchdog(args) == 1
    assert "人工停止状态" in capsys.readouterr().out


def test_explicit_start_clears_stop_intent(monkeypatch):
    """显式 start 视为重新启用：清掉停止意图后正常启动。"""
    mod = _load_script_mod()
    mod._write_guard_state(5001, stopped=True)
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_load_manifest", lambda: {"runtime": "llamacpp"})
    monkeypatch.setattr(mod, "_start_llamacpp", lambda *a: 0)
    args = type("A", (), {"port": 5001, "backend": None})()
    assert mod.cmd_start(args) == 0
    assert mod._stopped_intent(5001) is False


def test_watchdog_start_aborts_start_when_stop_intent_appears(monkeypatch, capsys):
    """看门狗发起的重启途中出现停止意图：放弃启动，模型保持停止。"""
    mod = _load_script_mod()
    mod._write_guard_state(5001, stopped=True)
    monkeypatch.setattr(mod, "_start_llamacpp", lambda *a: pytest.fail("不得启动"))
    args = type("A", (), {"port": 5001, "backend": None, "from_watchdog": True})()
    assert mod.cmd_start(args) == 1
    assert "放弃本次重启" in capsys.readouterr().out


def test_stop_guard_ignores_recycled_pid(monkeypatch, capsys):
    """pid 复用防线：目标进程命令行不含本脚本时不终止（停止意图已置位，仍不会重启）。"""
    mod = _load_script_mod()
    mod._write_guard_state(5001, pid=4321)
    monkeypatch.setattr(mod, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(mod, "_is_guard_process", lambda pid: False)
    monkeypatch.setattr(mod.subprocess, "run",
                        lambda *a, **k: pytest.fail("非守护进程不得 taskkill"))
    assert mod._stop_guard(5001) is False
    assert "跳过终止" in capsys.readouterr().out


# ---------- W10 链路：start 末尾自动挂守护 / stop 先摘守护 ----------


def test_start_spawns_background_guard_after_launch(monkeypatch, capsys):
    """链路契约①：start 收尾必须自动拉起后台看门狗（调用方是 8900 还是终端都一样）。"""
    mod = _load_script_mod()
    spawned: dict = {}
    monkeypatch.setattr(mod, "_health_ok", lambda port: False)
    monkeypatch.setattr(mod, "_load_manifest", lambda: {"runtime": "llamacpp"})
    monkeypatch.setattr(mod, "_start_llamacpp", lambda *a: 0)
    monkeypatch.setattr(mod, "_ensure_guard",
                        lambda port, args: spawned.update(port=port, args=args) or True)
    args = type("A", (), {"port": 5001, "backend": None, "wait": 0.0, "warmup": False,
                          "keepalive": 0.0, "watchdog": 0.0, "no_watchdog": False})()
    assert mod.cmd_start(args) == 0
    assert spawned.get("port") == 5001, "start 成功后必须挂守护"


def test_start_ensure_guard_is_idempotent(monkeypatch):
    """已在守护时不重复挂：_ensure_guard 见存活守护直接返回 True。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_guard_alive", lambda port: True)
    monkeypatch.setattr(mod, "_spawn_guard",
                        lambda *a: pytest.fail("已有守护时不得重复拉起"))
    args = type("A", (), {"no_watchdog": False, "from_watchdog": False,
                          "watchdog_interval": 30.0})()
    assert mod._ensure_guard(5001, args) is True


def test_start_no_watchdog_flag_skips_guard(monkeypatch):
    """--no-watchdog：只起后端不挂守护（排障/前台调试用）。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_spawn_guard", lambda *a: pytest.fail("--no-watchdog 不得拉起守护"))
    args = type("A", (), {"no_watchdog": True, "from_watchdog": False,
                          "watchdog_interval": 30.0})()
    assert mod._ensure_guard(5001, args) is False


def test_watchdog_restart_does_not_respawn_itself(monkeypatch):
    """看门狗自身发起的重启不重复挂守护（它本身就是守护）。"""
    mod = _load_script_mod()
    monkeypatch.setattr(mod, "_spawn_guard", lambda *a: pytest.fail("守护内重启不得再挂守护"))
    args = type("A", (), {"no_watchdog": False, "from_watchdog": True,
                          "watchdog_interval": 30.0})()
    assert mod._ensure_guard(5001, args) is False


def test_spawn_guard_passes_serve_args(monkeypatch):
    """重挂的守护须沿用本次启动的后端/档位参数，自动重启才不会换成默认配置。"""
    mod = _load_script_mod()
    captured: dict = {}

    class _P:
        pid = 7

    monkeypatch.setattr(mod.subprocess, "Popen",
                        lambda cmd, **kw: captured.update(cmd=cmd, kwargs=kw) or _P())
    monkeypatch.setattr(mod, "_guard_alive", lambda port: True)
    args = type("A", (), {"backend": "llamacpp", "profile": "64k", "ncmoe": 24, "ctx": None,
                          "gguf": None, "mtp": True, "fa": None, "no_mmproj": None})()
    assert mod._spawn_guard(5001, args, 30.0) is True
    cmd = captured["cmd"]
    assert cmd[1].endswith("qed_qwen_service.py")
    # --port 是顶层参数，必须在子命令之前（真机踩过：放后面报 unrecognized arguments）
    assert cmd[2] == "--port" and cmd[3] == "5001" and cmd[4] == "watchdog"
    assert cmd[cmd.index("--backend") + 1] == "llamacpp"
    assert cmd[cmd.index("--profile") + 1] == "64k"
    assert cmd[cmd.index("--ncmoe") + 1] == "24"
    assert "--mtp" in cmd
    assert captured["kwargs"].get("creationflags"), "须脱离父进程（8900 run_script 退出不影响守护）"


def test_serve_argv_round_trips_through_parser(monkeypatch):
    """_serve_argv 产出的旗标必须能被 CLI 再解析（否则守护重启即参数丢失）。"""
    mod = _load_script_mod()
    args = mod.build_parser().parse_args([
        "start", "--backend", "llamacpp", "--profile", "64k", "--ncmoe", "24",
        "--lazy-mode", "off", "--override-tensor", "per_layer_token_embd=CPU",
        "--ctk", "q8_0", "--ctv", "q8_0", "--mtp", "--mtp-depth", "2", "--threads", "24"])
    argv = mod._serve_argv(args)
    again = mod.build_parser().parse_args(["watchdog", *argv])
    assert again.backend == "llamacpp" and again.profile == "64k" and again.ncmoe == 24
    assert again.lazy_mode == "off" and again.override_tensor == "per_layer_token_embd=CPU"
    assert again.ctk == "q8_0" and again.ctv == "q8_0"
    assert again.mtp is True and again.mtp_depth == 2 and again.threads == 24
