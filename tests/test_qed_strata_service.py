"""
模块职责：守护 scripts/text-model/qed_strata_service.py（strata 渠道文字模型生命周期）契约——
Strata 引擎启停、配置生成、健康探测（/health 的 service=strata 判别）、子命令结构、
与 llamacpp 的端口互斥让位、以及「绝不复用 strata launch」的安全约束。
设计关联（DesignRef）：docs/design/local-model-management.md
实现状态：Current
被测代码：scripts/text-model/qed_strata_service.py
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "text-model" / "qed_strata_service.py"

sys.path.insert(0, str(ROOT / "scripts" / "text-model"))


@pytest.fixture(autouse=True)
def _isolate_state(tmp_path, monkeypatch):
    """状态/日志目录一律隔离，绝不读写真实运行态。"""
    monkeypatch.setenv("QED_STRATA_STATE_DIR", str(tmp_path / "state"))


def _load_module():
    import importlib

    if "qed_strata_service" in sys.modules:
        return importlib.reload(sys.modules["qed_strata_service"])
    return importlib.import_module("qed_strata_service")


def test_script_exists():
    assert SCRIPT.is_file(), "scripts/text-model/qed_strata_service.py 不存在"


def test_script_subcommands():
    """四个子命令齐全（与 llamacpp 脚本同形，8900 适配器按名调用）。"""
    src = SCRIPT.read_text(encoding="utf-8")
    for cmd in ("start", "stop", "restart", "status"):
        assert cmd in src, f"脚本缺少子命令 {cmd}"


def test_script_never_calls_strata_launch():
    """安全约束：绝不调 `strata launch`——它会重跑 setup 并用 own_gguf_dir 覆盖微调权重。"""
    src = SCRIPT.read_text(encoding="utf-8")
    assert '"launch"' not in src and "'launch'" not in src, (
        "脚本不得调用 strata launch（会重跑 setup 并覆盖微调权重）"
    )


def test_script_defaults():
    """默认端口 5001、健康端点 /health、QED_MODEL_URL 可覆盖。"""
    src = SCRIPT.read_text(encoding="utf-8")
    assert "5001" in src, "默认端口应为 5001"
    assert "/health" in src, "健康探测应检查 /health"
    assert "QED_MODEL_URL" in src, "应读取 QED_MODEL_URL 环境变量"


def test_health_probe_rejects_llamacpp(monkeypatch):
    """健康判别必须校验 service=strata：llama-server 也有 /health，仅看 200 会误判在位。"""
    mod = _load_module()
    monkeypatch.setattr(
        mod, "_get_json", lambda url, timeout: {"status": "ok", "service": "llama.cpp"}
    )
    assert mod._strata_healthy(5001) is False, "llama-server 在位时不得判 strata 就绪"
    monkeypatch.setattr(
        mod, "_get_json", lambda url, timeout: {"status": "ok", "service": "strata"}
    )
    assert mod._strata_healthy(5001) is True


def test_health_probe_tolerates_unreachable(monkeypatch):
    """探活失败（连接拒绝/超时）返回 False，不抛异常。"""
    mod = _load_module()

    def _boom(url, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(mod, "_get_json", _boom)
    assert mod._strata_healthy(5001) is False


# ---------- Heretic 模型锁定（2026-12-16）----------


def test_registry_strata_reference_points_at_heretic():
    """strata 身份引用必须指向 Heretic 微调版，排除官方 UD-IQ4_XS。

    strata 的预处理数据（trunk40 / pack / PLE shard2）全部从 Heretic 分片生成，
    registry 却把 local["strata"] 指向官方 GGUF——8900 经 extra_start_args 传
    --gguf 时会加载错模型，配置 custom_source / own_gguf_files 也随之错。
    """
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm import registry

    ref = registry.IDENTITIES["qwen4-35b-a3b-64k"].local["strata"]
    assert "Heretic" in ref and "Uncensored" in ref, (
        f"strata 身份引用必须是 Heretic 微调版，实际={ref}"
    )
    assert "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS" not in ref, (
        f"strata 身份引用不得指向官方 GGUF，实际={ref}"
    )


def test_build_config_locked_to_heretic_with_registry_reference():
    """registry 身份引用 → build_config：所有引擎路径与元数据都指向 Heretic。"""
    mod = _load_module()
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm import registry

    ref = registry.IDENTITIES["qwen4-35b-a3b-64k"].local["strata"]
    cfg = mod.build_config(
        port=5001,
        context=65536,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=Path("tmp/strata-heretic-1215/data"),
        gguf=ref,
    )
    assert "Heretic" in cfg["custom_source"], cfg["custom_source"]
    assert "Heretic" in cfg["own_gguf_files"]["shard1"], cfg["own_gguf_files"]
    assert "Heretic" in cfg["own_gguf_files"]["shard2"], cfg["own_gguf_files"]
    ple = cfg["args"][cfg["args"].index("--ple-gguf") + 1]
    assert "Heretic" in ple, f"PLE shard2 必须来自 Heretic，实际={ple}"


def test_resolve_gguf_default_picks_heretic_over_official(tmp_path, monkeypatch):
    """不带 --gguf 时：同目录两套 GGUF，必须选 Heretic，不能按字母序误选官方。"""
    mod = _load_module()
    official = tmp_path / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    heretic = tmp_path / "Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf"
    official.write_bytes(b"x")
    heretic.write_bytes(b"x")
    assert mod._resolve_gguf(tmp_path, None) == heretic


def test_resolve_gguf_rejects_explicit_official(tmp_path):
    """显式传官方 GGUF 时必须拒绝——strata 数据全是 Heretic，不得混用。"""
    mod = _load_module()
    official = tmp_path / "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
    official.write_bytes(b"x")
    try:
        mod._resolve_gguf(tmp_path, str(official))
    except ValueError as exc:
        assert "Heretic" in str(exc)
    else:
        raise AssertionError("显式官方 GGUF 应被拒绝（ValueError）")


def test_build_config_contains_required_engine_args():
    """生成的运行配置必须含 PLE 驻留 RAM、trunk、PLE gguf、expert profile、ctx。"""
    mod = _load_module()
    cfg = mod.build_config(
        port=5001,
        context=65536,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=Path("tmp/strata-heretic-1215/data"),
        gguf="model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
    )
    args = cfg["args"]
    assert cfg["port"] == 5001
    assert cfg["arch"] == "qwen4exp_q4_lite"
    # PLE 必须驻留 RAM：默认 direct 在本机只有 291 行/s，是 8.9 t/s 的真瓶颈
    assert "--ple-io" in args, "必须显式设置 --ple-io"
    assert args[args.index("--ple-io") + 1] == "ram", "PLE 必须走 ram 模式"
    for flag in ("--pack", "--native", "--ple-gguf", "--expert-profile", "--max-context"):
        assert flag in args, f"配置缺少 {flag}"
    assert args[args.index("--max-context") + 1] == "65536"


def test_build_config_derives_shard2_as_ple():
    """PLE 表 = 模型目录下第二个分片（shard2 全部内容就是 per_layer_token_embd）。"""
    mod = _load_module()
    cfg = mod.build_config(
        port=5001,
        context=32768,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=Path("tmp/strata-heretic-1215/data"),
        gguf="model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
    )
    args = cfg["args"]
    ple = args[args.index("--ple-gguf") + 1]
    assert "00002-of-00002" in ple, "PLE 应取 shard2"


def test_build_config_model_name_and_tokenizer():
    """model_name 由 pack 目录名派生，tokenizer 指向同目录 tokenizer。"""
    mod = _load_module()
    cfg = mod.build_config(
        port=5001,
        context=65536,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=Path("tmp/strata-heretic-1215/data"),
        gguf="model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
    )
    assert cfg["model_name"].startswith("qwen4-35b-a3b-custom-")
    assert cfg["tokenizer"].endswith("tokenizer")
    assert cfg["expert_cache"] if "expert_cache" in cfg else True  # 允许缺省


def test_ctx_profiles():
    """上下文档位映射（24k/64k/128k），缺省 64k。"""
    mod = _load_module()
    assert mod.CTX_PROFILES["24k"] == 24576
    assert mod.CTX_PROFILES["64k"] == 65536
    assert mod.CTX_PROFILES["128k"] == 131072
    assert mod.DEFAULT_PROFILE == "64k"


def test_find_engine_prefers_component_dir(tmp_path, monkeypatch):
    """引擎解析：显式 QED_STRATA_ENGINE → components/shapes/q4_lite/engine 下版本最大者。"""
    mod = _load_module()
    eng_root = tmp_path / "components" / "shapes" / "q4_lite" / "engine"
    (eng_root / "0.1.79-windows-x86_64-cuda-cuda13").mkdir(parents=True)
    exe = eng_root / "0.1.79-windows-x86_64-cuda-cuda13" / "strata.exe"
    exe.write_bytes(b"x")
    monkeypatch.setattr(mod, "STRATA_ENGINE_ROOT", eng_root)
    monkeypatch.delenv("QED_STRATA_ENGINE", raising=False)
    assert mod.find_engine() == exe


def test_find_engine_explicit_override(tmp_path, monkeypatch):
    mod = _load_module()
    fake = tmp_path / "strata.exe"
    fake.write_bytes(b"x")
    monkeypatch.setenv("QED_STRATA_ENGINE", str(fake))
    assert mod.find_engine() == fake


def test_find_engine_missing_returns_none(tmp_path, monkeypatch):
    mod = _load_module()
    monkeypatch.setattr(mod, "STRATA_ENGINE_ROOT", tmp_path / "nope")
    monkeypatch.delenv("QED_STRATA_ENGINE", raising=False)
    assert mod.find_engine() is None


def test_state_dir_env_override(tmp_path, monkeypatch):
    """状态目录可用 QED_STRATA_STATE_DIR 覆盖（测试隔离；生产落 logs/）。"""
    mod = _load_module()
    monkeypatch.setenv("QED_STRATA_STATE_DIR", str(tmp_path / "custom"))
    assert mod._state_dir() == tmp_path / "custom"


def test_pidfile_roundtrip(tmp_path, monkeypatch):
    """pidfile 写入/读取/清理；缺失或非法内容一律 None。"""
    mod = _load_module()
    monkeypatch.setenv("QED_STRATA_STATE_DIR", str(tmp_path / "s"))
    mod._write_pidfile(5001, 4321)
    assert mod._read_pidfile(5001) == 4321
    mod._clear_pidfile(5001)
    assert mod._read_pidfile(5001) is None


def test_read_pidfile_garbage_returns_none(tmp_path, monkeypatch):
    mod = _load_module()
    monkeypatch.setenv("QED_STRATA_STATE_DIR", str(tmp_path / "s"))
    path = mod._pidfile(5001)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not-a-pid", encoding="utf-8")
    assert mod._read_pidfile(5001) is None


def test_cli_accepts_gguf_and_profile():
    """CLI 旗标：--gguf / --ctx / --profile / --port / --data-dir。"""
    mod = _load_module()
    parser = mod.build_parser()
    args = parser.parse_args(["start", "--gguf", "x.gguf", "--profile", "64k", "--port", "5001"])
    assert args.gguf == "x.gguf"
    assert args.profile == "64k"
    assert args.port == 5001


def test_extra_start_args_flow():
    """8900 适配器注入的参数（--ctx/--profile/--gguf/--data-dir）被 CLI 接收。"""
    mod = _load_module()
    parser = mod.build_parser()
    args = parser.parse_args(
        ["start", "--ctx", "65536", "--data-dir", "tmp/d", "--ram-keep-gib", "10"]
    )
    assert args.ctx == 65536
    assert args.data_dir == "tmp/d"
    assert args.ram_keep_gib == 10


def test_ram_keep_flag_optional():
    """--ram-keep-gib 缺省 None（由引擎 Windows 规则决定，约 7 GiB）。"""
    mod = _load_module()
    parser = mod.build_parser()
    args = parser.parse_args(["start"])
    assert args.ram_keep_gib is None


def test_build_config_applies_ram_keep():
    """显式 --ram-keep-gib 写入引擎 args。"""
    mod = _load_module()
    cfg = mod.build_config(
        port=5001,
        context=65536,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=Path("tmp/strata-heretic-1215/data"),
        gguf="model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
        ram_keep_gib=10,
    )
    args = cfg["args"]
    assert "--ram-keep-gib" in args
    assert args[args.index("--ram-keep-gib") + 1] == "10"


def test_write_config_persists_json(tmp_path):
    """配置落盘为 UTF-8 JSON，可回读。"""
    mod = _load_module()
    cfg = mod.build_config(
        port=5001,
        context=65536,
        model_dir=Path("model/qwen/qwen4-35b-a3b"),
        data_dir=tmp_path / "data",
        gguf="model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
    )
    path = mod.write_config(cfg, tmp_path / "cfg.json")
    assert path.is_file()
    back = json.loads(path.read_text(encoding="utf-8"))
    assert back["port"] == 5001
    assert back["args"] == cfg["args"]


# ---------- 8900 适配器 ↔ 脚本 CLI 契约（BUGFIX-070）----------


def test_registry_strata_params_are_script_cli_flags():
    """registry 身份表声明的 strata 参数键，必须全部落在脚本 CLI 的已知旗标内。

    BUGFIX-070（2026-12-16）：`params["strata"]` 曾带 "threads": 24（照抄 llamacpp 参数组），
    而脚本与引擎都没有 --threads；argparse 对未知参数直接 rc=2 退出，8900 每次点「启动」
    都在子进程参数解析阶段失败、引擎从未被拉起（控制台只显示「未就绪」，日志仅留 rc=2）。
    本用例把「身份表参数键 ⊆ 脚本 CLI 旗标」钉死，防止再次照抄别的 runtime 参数组。
    """
    mod = _load_module()
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm import registry

    parser = mod.build_parser()
    declared = {
        opt
        for action in parser._subparsers._group_actions[0].choices["start"]._actions
        for opt in action.option_strings
    }
    assert declared, "未能从脚本 CLI 解析出 start 子命令旗标"
    for identity_name, ident in registry.IDENTITIES.items():
        params = (ident.params or {}).get("strata")
        if params is None:
            continue
        for key in params:
            flag = f"--{key.replace('_', '-')}"
            assert flag in declared, (
                f"身份 {identity_name} 的 params['strata'][{key!r}] 会变成 {flag}，"
                f"但脚本 CLI 未声明该旗标（已知：{sorted(declared)}）——"
                "argparse 会 rc=2 退出，8900 启动必然失败"
            )


def test_extra_start_args_from_registry_parse_cleanly():
    """端到端：registry 参数 → 适配器 argv → 脚本 CLI 解析成功（BUGFIX-070 真机失败复现）。"""
    mod = _load_module()
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm import registry
    from qed_engine.services.llm.runtimes.strata import runtime as strata_runtime

    ident = registry.IDENTITIES["qwen4-35b-a3b-64k"]
    params = dict(ident.params["strata"])
    gguf = ident.local["strata"]  # 2026-12-16：Heretic 锁定（BUGFIX-072）
    args = strata_runtime.extra_start_args(gguf, params)
    ns = mod.build_parser().parse_args(["start", *args])
    assert ns.gguf == gguf
    assert ns.ctx == 65536
    assert ns.profile == "64k"


def test_strata_runtime_param_flags_subset_of_script_cli():
    """适配器 _PARAM_FLAGS 的每个旗标都必须被脚本 CLI 接受（同类缺陷的静态防线）。"""
    mod = _load_module()
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm.runtimes.strata import _PARAM_FLAGS

    parser = mod.build_parser()
    declared = {
        opt
        for action in parser._subparsers._group_actions[0].choices["start"]._actions
        for opt in action.option_strings
    }
    for _key, flag in _PARAM_FLAGS:
        assert flag in declared, f"适配器会传 {flag}，但脚本 CLI 未声明（rc=2）"


def test_runtime_script_timeout_exceeds_script_wait():
    """父进程超时必须大于脚本内部等待上限（BUGFIX-070 配套）。

    冷启动实测 213s 载入专家 + GPU 缓存填充 + 12 窗口预热，脚本内部等
    HEALTH_TIMEOUT_SECONDS=900s；父进程 run_script 默认只有 600s。两者倒挂时，
    脚本还在等健康端点就被杀掉，8900 记「rc=1 失败」，而引擎其实正在加载。
    """
    mod = _load_module()
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.services.llm.runtimes.strata import runtime as strata_runtime

    assert strata_runtime.script_timeout > mod.HEALTH_TIMEOUT_SECONDS, (
        f"runtime.script_timeout={strata_runtime.script_timeout} 必须大于脚本内部等待 "
        f"{mod.HEALTH_TIMEOUT_SECONDS}s，否则冷启动必然被父进程截断"
    )


def test_runtime_startup_budget_exceeds_default_grace():
    """strata 必须申请比全局启动宽限更长的窗口（BUGFIX-071）。

    全局宽限 qed_model_start_grace_seconds 默认 180s，而本机 strata 冷启动约 300s。
    不申请更长窗口时，宽限期满仍拒连即判掉线，监督器恢复派发会 stop 掉正在加载的
    引擎重来——形成永远起不来的循环（表现为控制台一直「未就绪」且引擎反复重启）。
    """
    backend = ROOT / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from qed_engine.config import Settings
    from qed_engine.services.llm.runtimes.strata import runtime as strata_runtime

    default_grace = Settings().qed_model_start_grace_seconds
    budget = getattr(strata_runtime, "startup_budget", None)
    assert budget is not None, "strata runtime 未声明 startup_budget"
    assert budget > default_grace, (
        f"startup_budget={budget} 必须大于全局宽限 {default_grace}s，"
        "否则冷启动期间会被判掉线并反复重启"
    )
