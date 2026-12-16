"""模块职责：模型身份注册表测试——身份目录、槽位解析（api/local）、运行态 manifest.active 覆盖、回退与错误路径。

设计关联（DesignRef）：docs/design/llm-gateway.md
实现状态：Current
被测代码：backend/qed_engine/services/llm/registry.py
"""

import json

from qed_engine.config import Settings
from qed_engine.services.llm import registry


def _settings(**kw) -> Settings:
    """测试专用 Settings：隔离 .env，显式传参（init kwargs 优先于环境变量）。"""
    base = dict(
        qed_api_select="api",
        qed_model="",
        qed_ocr_model="",
        qed_embedding_model="",
        qed_local_runtime="lmstudio",
        qed_model_url="http://127.0.0.1:5001/v1",
        qed_ocr_model_url="http://127.0.0.1:5002",
    )
    base.update(kw)
    return Settings(_env_file=None, **base)


def _write_manifest(tmp_path, slot_dir: str, payload: dict) -> None:
    """向临时 manifest 根写入 model/<槽位目录>/manifest.json。"""
    dir_path = tmp_path / slot_dir
    dir_path.mkdir(parents=True)
    (dir_path / "manifest.json").write_text(json.dumps(payload), encoding="utf-8")


# ---------- 身份目录 ----------


def test_identity_catalog_covers_all_slots():
    """身份目录覆盖三槽位；向量槽位无本地候选；槽位默认身份均可解析。"""
    for slot, default in registry.SLOT_DEFAULTS.items():
        assert default in registry.IDENTITIES
        assert registry.IDENTITIES[default].slot == slot
    assert registry.slot_identities("text") and len(registry.slot_identities("text")) >= 3
    assert registry.slot_identities("vision")
    embedding_locals = [
        i for i in registry.slot_identities("embedding") if i.local
    ]
    assert embedding_locals == [], "embedding 槽位本地预留，不应有本地引用"


def test_slot_identities_carry_metadata():
    """身份条目含 api 引用或本地引用与一句话备注（控制台下拉/备注数据源）。

    2026-12-06 用户裁决：本地文字模型只保留 Qwen4-35B-A3B（llamacpp）与 qwen3.5 9B
    （lmstudio）；qwen3.8-27b 已退役并从注册表移除。
    """
    qwen9b = registry.IDENTITIES["qwen3.5-9b"]
    assert qwen9b.local == {"lmstudio": "qwen/qwen3.5-9b"}, "9B 只走 LM Studio 渠道"
    assert qwen9b.api is None
    assert qwen9b.description == "Qwen3.5 9B Q8模型，简单部署"
    assert "qwen3.8-27b" not in registry.IDENTITIES, "27B 已退役，不应留在身份目录"
    assert registry.IDENTITIES["qwen-plus"].api == ("qwen", "qwen-plus")


def test_local_model_remarks_match_console_copy():
    """控制台备注口径（2026-12-07 用户裁决）：三条本地身份备注按用户给定文案展示。"""
    assert registry.IDENTITIES["qwen4-35b-a3b-64k"].description == "Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）"
    assert registry.IDENTITIES["qwen3.5-9b"].description == "Qwen3.5 9B Q8模型，简单部署"
    assert registry.IDENTITIES["mineru"].description == "MinerU 文档解析模型，支持Docker部署"


def test_identity_deepseek_v4_flash_registered():
    """2026-09-20 冒烟裁决：dashscope 兼容模式托管的 deepseek-v4-flash-0731 为正式 api 身份。"""
    ident = registry.IDENTITIES["deepseek-v4-flash-0731"]
    assert ident.slot == "text"
    assert ident.api == ("qwen", "deepseek-v4-flash-0731")
    assert ident.local is None or "lmstudio" not in (ident.local or {})
    assert ident.description


# ---------- manifest.active 运行态 ----------


def test_manifest_active_reads_active_field(tmp_path):
    """manifest.active 有值时返回；缺失目录/缺失文件返回空。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen3.5-9b"})
    assert registry.manifest_active("text", tmp_path) == "qwen3.5-9b"
    assert registry.manifest_active("text", tmp_path / "none") == ""
    assert registry.manifest_active("embedding", tmp_path) == ""  # 无 manifest 目录映射


def test_manifest_active_broken_json_returns_empty(tmp_path):
    """manifest.json 非法 JSON → 返回空（不抛异常）。"""
    dir_path = tmp_path / "qwen"
    dir_path.mkdir(parents=True)
    (dir_path / "manifest.json").write_text("{broken", encoding="utf-8")
    assert registry.manifest_active("text", tmp_path) == ""


# ---------- set_manifest_active（控制台 select 写运行态）----------


def test_set_manifest_active_writes_and_merges(tmp_path):
    """select 写 active 并保留 manifest 其他字段。"""
    _write_manifest(tmp_path, "qwen", {"model": "old", "active": "qwen-plus"})
    registry.set_manifest_active("text", "qwen3.5-9b", tmp_path)
    data = json.loads((tmp_path / "qwen" / "manifest.json").read_text(encoding="utf-8"))
    assert data == {"model": "old", "active": "qwen3.5-9b"}


def test_set_manifest_active_creates_file(tmp_path):
    """manifest 缺失时创建目录与文件。"""
    registry.set_manifest_active("vision", "mineru", tmp_path)
    data = json.loads((tmp_path / "mineru" / "manifest.json").read_text(encoding="utf-8"))
    assert data["active"] == "mineru"


def test_set_manifest_active_rejects_unknown(tmp_path):
    """未知身份/槽位不匹配/无 manifest 槽位 → ValueError（端点层 404）。"""
    import pytest

    with pytest.raises(ValueError, match="未知身份"):
        registry.set_manifest_active("text", "bogus", tmp_path)
    with pytest.raises(ValueError, match="无运行态 manifest"):
        registry.set_manifest_active("embedding", "text-embedding-v4", tmp_path)
    with pytest.raises(ValueError, match="未知身份"):
        registry.set_manifest_active("vision", "qwen3.5-9b", tmp_path)  # 身份属 text 槽位


# ---------- configured_identity 优先级 ----------


def test_configured_identity_manifest_beats_env(tmp_path):
    """优先级：manifest.active（运行态）> .env 身份变量。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen3.5-9b"})
    settings = _settings(qed_model="qwen4-35b-a3b-64k")
    assert registry.configured_identity(settings, "text", tmp_path) == "qwen3.5-9b"


def test_configured_identity_env_beats_default(tmp_path):
    """无运行态时 .env 身份变量生效。"""
    settings = _settings(qed_model="qwen4-35b-a3b-64k")
    assert registry.configured_identity(settings, "text", tmp_path) == "qwen4-35b-a3b-64k"


def test_configured_identity_unknown_falls_back_to_default(tmp_path):
    """manifest.active / env 值为未知身份 → 回退槽位默认（deepseek-v4-flash-0731 已转正为身份）。"""
    _write_manifest(tmp_path, "qwen", {"active": "not-a-known-identity"})
    settings = _settings(qed_model="deepseek-v4-flash-0731")
    assert registry.configured_identity(settings, "text", tmp_path) == "deepseek-v4-flash-0731"
    (tmp_path / "qwen" / "manifest.json").write_text(
        json.dumps({"active": "still-unknown"}), encoding="utf-8")
    settings = _settings(qed_model="also-not-a-known-identity")
    assert registry.configured_identity(settings, "text", tmp_path) == "qwen-plus"


# ---------- resolve：api 渠道 ----------


def test_resolve_api_text_default(tmp_path):
    """api 模式默认：文字槽位 → qwen 厂商 qwen-plus，dashscope 端点。"""
    results = registry.resolve(_settings(), tmp_path)
    text = results["text"]
    assert (text.channel, text.identity, text.provider, text.model) == (
        "api", "qwen-plus", "qwen", "qwen-plus")
    assert text.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert text.error == ""


def test_resolve_api_local_identity_falls_back_with_note(tmp_path):
    """api 来源选本地身份（qwen4-35b-a3b-64k 无 api 引用）→ 回退厂商默认模型并告警；
    identity 同步回退到 api 身份 qwen-plus（控制台下拉选中值与 options 一致）。"""
    results = registry.resolve(_settings(qed_model="qwen4-35b-a3b-64k"), tmp_path)
    text = results["text"]
    assert (text.identity, text.provider, text.model) == ("qwen-plus", "qwen", "qwen-plus")
    assert text.notes and "回退" in text.notes[0]


def test_resolve_api_fallback_prefers_env_identity(tmp_path):
    """身份无 api 引用时的回退链第一段：.env 身份变量为已注册 api 身份 → 用其引用（2026-09-20 裁决）。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen3.5-9b", "source": "api"})
    results = registry.resolve(_settings(qed_model="deepseek-v4-flash-0731"), tmp_path)
    text = results["text"]
    assert (text.identity, text.provider, text.model) == (
        "deepseek-v4-flash-0731", "qwen", "deepseek-v4-flash-0731")
    assert text.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert text.error == ""
    assert text.notes and "回退" in text.notes[0]


def test_resolve_api_provider_fallback_uses_global_provider(tmp_path):
    """身份无 api 引用且 QED_API_PROVIDER=deepseek → 回退 deepseek 默认模型与端点。"""
    results = registry.resolve(
        _settings(qed_model="qwen4-35b-a3b-64k", qed_api_provider="deepseek"), tmp_path)
    text = results["text"]
    assert (text.provider, text.model) == ("deepseek", "deepseek-chat")
    assert text.base_url == "https://api.deepseek.com/v1"


def test_resolve_api_vision_and_embedding(tmp_path):
    """api 模式：图像槽位 → qwen-vl-plus；向量槽位 → text-embedding-v4。"""
    results = registry.resolve(_settings(), tmp_path)
    assert results["vision"].model == "qwen-vl-plus"
    assert results["vision"].channel == "api"
    assert results["embedding"].model == "text-embedding-v4"
    assert results["embedding"].channel == "api"


# ---------- resolve：local 渠道 ----------


def test_resolve_local_text_lmstudio(tmp_path):
    """local 模式 + lmstudio runtime + 运行态选 qwen3.5-9b → provider=lmstudio，
    模型标识为 LM Studio 实际模型 id（REST v0/JIT 加载键），端点为 QED_MODEL_URL。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen3.5-9b"})
    results = registry.resolve(_settings(qed_api_select="local"), tmp_path)
    text = results["text"]
    assert (text.channel, text.identity, text.provider) == ("local", "qwen3.5-9b", "lmstudio")
    assert text.model == "qwen/qwen3.5-9b"
    assert text.base_url == "http://127.0.0.1:5001/v1"
    assert text.error == ""


def test_resolve_local_text_env_identity_no_runtime_state(tmp_path):
    """local 模式无运行态：.env 身份 qwen3.5-9b 生效。"""
    results = registry.resolve(_settings(qed_api_select="local", qed_model="qwen3.5-9b"), tmp_path)
    text = results["text"]
    assert (text.identity, text.provider) == ("qwen3.5-9b", "lmstudio")
    assert text.model == "qwen/qwen3.5-9b"


def test_resolve_local_manifest_root_threaded_through(tmp_path):
    """BUGFIX-003 回归：resolve 注入的 manifest_root 必须贯穿到 _resolve_local/local_binding，
    运行态 active 优先于 .env 身份（W7 冒烟发现：原实现回读真实仓库 manifest 覆盖解析结果）。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen3.5-9b"})
    results = registry.resolve(_settings(qed_api_select="local", qed_model="qwen4-35b-a3b-64k"), tmp_path)
    text = results["text"]
    assert (text.identity, text.model) == ("qwen3.5-9b", "qwen/qwen3.5-9b")


def test_resolve_local_text_llamacpp(tmp_path):
    """local 模式 + llamacpp runtime（ARCH-033 W3 真做）：解析到 GGUF 引用与共用端点。"""
    results = registry.resolve(
        _settings(qed_api_select="local", qed_local_runtime="llamacpp"), tmp_path)
    text = results["text"]
    assert text.error == ""
    assert text.provider == "llamacpp"
    assert text.model == ("model/qwen/qwen4-35b-a3b/"
                          "UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf")
    assert text.base_url == "http://127.0.0.1:5001/v1"


def test_resolve_local_text_docker_runtime_error_when_adapt_off(tmp_path):
    """local 模式 + docker runtime（文字无引用）：适配开关关闭时维持严格口径＝明确错误不抛异常。

    2026-10-18 A-6 改判：本例的「解析即失败」降级为 `QED_LLM_LOCAL_ADAPT=false` 的回退面，
    开关默认开启时改走继承兜底（见下方 A-6 节）。
    """
    results = registry.resolve(
        _settings(qed_api_select="local", qed_local_runtime="docker",
                  qed_llm_local_adapt=False), tmp_path)
    text = results["text"]
    assert text.error != ""
    assert "docker" in text.error
    assert text.model == ""


def test_resolve_local_vision_mineru(tmp_path):
    """local 模式：图像槽位 → mineru（docker），端点 QED_OCR_MODEL_URL（5002）。"""
    results = registry.resolve(_settings(qed_api_select="local"), tmp_path)
    vision = results["vision"]
    assert (vision.channel, vision.identity, vision.provider) == ("local", "mineru", "mineru")
    assert vision.model == "mineru"
    assert vision.base_url == "http://127.0.0.1:5002"


def test_resolve_local_vision_api_identity_falls_back(tmp_path):
    """local 模式选 api 身份（qwen-vl-plus 无本地引用）→ 回退 mineru 并告警。"""
    results = registry.resolve(_settings(qed_api_select="local", qed_ocr_model="qwen-vl-plus"),
                               tmp_path)
    vision = results["vision"]
    assert vision.identity == "mineru"
    assert vision.notes and "回退" in vision.notes[0]


def test_resolve_local_vision_runtime_fixed_docker(tmp_path):
    """图像槽位默认固定 docker（MinerU），不受全局 QED_LOCAL_RUNTIME 影响（local 即走 MinerU）。"""
    for runtime in ("lmstudio", "llamacpp", "docker"):
        results = registry.resolve(
            _settings(qed_api_select="local", qed_local_runtime=runtime), tmp_path)
        vision = results["vision"]
        assert (vision.identity, vision.provider) == ("mineru", "mineru")
        assert vision.base_url == "http://127.0.0.1:5002"
        assert vision.error == ""


def test_resolve_embedding_stays_api_in_local_mode(tmp_path):
    """全局 local 时向量槽位仍走 api（无本地候选，来源固定 api，不报错）。"""
    results = registry.resolve(_settings(qed_api_select="local"), tmp_path)
    embedding = results["embedding"]
    assert embedding.channel == "api"
    assert embedding.error == ""
    assert embedding.model == "text-embedding-v4"


# ---------- A-6：文字槽位本地继承兜底（M3，2026-10-18 用户裁决形态 A）----------


def test_resolve_local_text_inherits_loaded_model_when_runtime_unbound(tmp_path):
    """J-A6a：文字槽位在生效 runtime 无本地身份引用时不再判失败——model 留空（＝由调用侧
    经 OpenAI 兼容端点发现式继承单活 runtime 已加载模型），notes 带来源标注。"""
    results = registry.resolve(
        _settings(qed_api_select="local", qed_local_runtime="docker",
                  qed_model="qwen3.5-9b"), tmp_path)
    text = results["text"]
    assert text.error == ""
    assert (text.channel, text.identity, text.provider) == ("local", "qwen3.5-9b", "docker")
    assert text.model == ""
    assert text.base_url == "http://127.0.0.1:5001/v1"
    assert text.notes and "继承" in text.notes[0]


def test_resolve_local_text_inheritance_also_covers_unregistered_identity(tmp_path):
    """J-A6b：运行态选了注册表里根本没有本地引用的身份（同 runtime 无一人有引用）同样继承，
    且不影响其他槽位解析（embedding 仍 api）。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b-64k", "source": "local",
                                       "runtime": "docker"})
    results = registry.resolve(_settings(qed_api_select="local"), tmp_path)
    text = results["text"]
    assert text.error == "" and text.model == ""
    assert text.identity == "qwen4-35b-a3b-64k"
    assert results["embedding"].channel == "api"


def test_resolve_local_inheritance_is_text_slot_only(tmp_path):
    """J-A6c：继承兜底只覆盖文字槽位——MinerU 是一脚本一模型的固定部署，没有「已加载模型」
    可继承，图像槽位仍按绑定缺失报错。"""
    _write_manifest(tmp_path, "mineru", {"runtime": "lmstudio"})
    results = registry.resolve(_settings(qed_api_select="local"), tmp_path)
    vision = results["vision"]
    assert vision.error != "" and "lmstudio" in vision.error
    assert vision.model == ""


# ---------- v3：槽位级来源 / 渠道运行态 ----------


def test_configured_source_manifest_beats_env(tmp_path):
    """来源优先级：manifest.source（运行态）> 全局 QED_API_SELECT 默认。"""
    _write_manifest(tmp_path, "qwen", {"source": "local"})
    assert registry.configured_source(_settings(qed_api_select="api"), "text", tmp_path) == "local"
    assert registry.configured_source(_settings(qed_api_select="api"), "vision", tmp_path) == "api"


def test_configured_source_non_local_global_is_api(tmp_path):
    """全局非 local（api / qed-engine）→ 槽位默认 api。"""
    assert registry.configured_source(_settings(qed_api_select="qed-engine"), "text", tmp_path) == "api"


def test_configured_source_embedding_stays_api(tmp_path):
    """embedding 无本地候选：全局 local 也固定 api（否则解析必失败）。"""
    assert registry.configured_source(_settings(qed_api_select="local"), "embedding", tmp_path) == "api"


def test_slot_runtime_manifest_beats_default(tmp_path):
    """渠道优先级：manifest.runtime > 槽位默认（text 用全局；vision 固定 docker）。"""
    _write_manifest(tmp_path, "qwen", {"runtime": "docker"})
    empty = tmp_path / "empty"
    assert registry.slot_runtime(_settings(qed_local_runtime="lmstudio"), "text", tmp_path) == "docker"
    assert registry.slot_runtime(_settings(qed_local_runtime="llamacpp"), "text", empty) == "llamacpp"
    assert registry.slot_runtime(_settings(qed_local_runtime="llamacpp"), "vision", empty) == "docker"
    assert registry.slot_runtime(_settings(), "embedding", empty) == ""


def test_set_manifest_state_writes_and_merges(tmp_path):
    """select 写 source / runtime / active 并保留其他字段。"""
    _write_manifest(tmp_path, "qwen", {"serve": {"port": 5001}, "active": "qwen-plus"})
    registry.set_manifest_state("text", tmp_path, source="local", runtime="lmstudio",
                                active="qwen3.5-9b")
    data = json.loads((tmp_path / "qwen" / "manifest.json").read_text(encoding="utf-8"))
    assert data == {
        "serve": {"port": 5001},
        "active": "qwen3.5-9b",
        "source": "local",
        "runtime": "lmstudio",
    }


def test_set_manifest_state_default_runtime_clears(tmp_path):
    """runtime=default → 清空 manifest.runtime（回退全局默认）。"""
    _write_manifest(tmp_path, "qwen", {"runtime": "docker"})
    registry.set_manifest_state("text", tmp_path, runtime="default")
    data = json.loads((tmp_path / "qwen" / "manifest.json").read_text(encoding="utf-8"))
    assert "runtime" not in data


def test_set_manifest_state_rejects_invalid(tmp_path):
    """非法来源/渠道/身份/无 manifest 槽位 → ValueError（端点层 422/404）。"""
    import pytest

    with pytest.raises(ValueError, match="未知来源"):
        registry.set_manifest_state("text", tmp_path, source="bogus")
    with pytest.raises(ValueError, match="未知本地渠道"):
        registry.set_manifest_state("text", tmp_path, runtime="bogus")
    with pytest.raises(ValueError, match="未知身份"):
        registry.set_manifest_state("text", tmp_path, active="mineru")
    with pytest.raises(ValueError, match="无运行态 manifest"):
        registry.set_manifest_state("embedding", tmp_path, source="local")


def test_slot_source_options_local_only_after_api_retirement():
    """来源选项（2026-12-06 用户裁决：不再使用 API 模式）：
    text/vision 只有「本地部署」一项；embedding 无本地候选 → 只有「API 调用」（占位待定）。"""
    text = registry.slot_source_options("text")
    assert [o["value"] for o in text] == ["local"], "API 调用选项应已移除"
    assert text[0]["status"] == "available"
    vision = registry.slot_source_options("vision")
    assert [o["value"] for o in vision] == ["local"]
    embedding = registry.slot_source_options("embedding")
    assert [o["value"] for o in embedding] == ["api"]
    assert embedding[0]["status"] == "pending"


def test_slot_channel_options_derived_from_registry():
    """渠道选项按槽位收敛（2026-12-07 用户裁决）：文字取消 Docker、新增 strata（待上线）；图像只留 Docker。

    - 文字：默认 / llama.cpp / LM Studio / strata **全部可用**（2026-12-15 上线 strata），
      **不再出现 Docker**（Docker 只服务图像槽位）；
    - 图像：默认 / Docker 可用，**不再出现 llama.cpp 与 LM Studio**（从来没有图像身份引用）；
    - embedding 无运行态渠道，恒空。
    """
    text_opts = registry.slot_channel_options("text")
    text = {o["value"]: o["status"] for o in text_opts}
    assert text["llamacpp"] == "available"
    assert text["lmstudio"] == "available"
    assert text["strata"] == "available", "2026-12-15 上线：三件套齐备，strata 可选"
    assert text["default"] == "available"
    assert "docker" not in text, "文字槽位不再提供 Docker 选项"
    assert [o["value"] for o in text_opts] == ["default", "llamacpp", "lmstudio", "strata"]
    assert [o["label"] for o in text_opts] == ["默认", "llama.cpp", "LM Studio", "strata"]

    vision_opts = registry.slot_channel_options("vision")
    vision = {o["value"]: o["status"] for o in vision_opts}
    assert vision["docker"] == "available"
    assert "llamacpp" not in vision and "lmstudio" not in vision, "图像槽位不再提供这两个选项"
    assert [o["value"] for o in vision_opts] == ["default", "docker"]
    assert registry.slot_channel_options("embedding") == []


def test_text_model_option_label_carries_context_tier():
    """2026-12-08 用户裁决（REQ-207 改名）：下拉/显示直接用带档位后缀的身份名。

    原 2026-12-07 的长 label「Qwen4-35B-A3B IQ4_XS模型（64K）」在窄下拉里被截断成
    两档难分（用户实报「只能看到 Qwen4-35B-A3B IQ4_XS模型」），故双档均不声明 label，
    display_label 回退身份名 qwen4-35b-a3b-64k / qwen4-35b-a3b-128k。
    """
    ident = registry.IDENTITIES["qwen4-35b-a3b-64k"]
    assert ident.label == ""
    assert ident.display_label == "qwen4-35b-a3b-64k"
    assert ident.description == "Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）"
    ident128 = registry.IDENTITIES["qwen4-35b-a3b-128k"]
    assert ident128.label == ""
    assert ident128.display_label == "qwen4-35b-a3b-128k"
    assert registry.IDENTITIES["qwen3.5-9b"].display_label == "qwen3.5-9b"
    assert registry.IDENTITIES["mineru"].display_label == "mineru"


def test_legacy_identity_name_maps_to_64k(tmp_path):
    """2026-12-08 改名兼容：旧名 qwen4-35b-a3b（.env/manifest 残留值）映射到 64K 身份，
    不得静默回退槽位默认 qwen-plus。"""
    settings = _settings(qed_model="qwen4-35b-a3b")
    assert registry.configured_identity(settings, "text", tmp_path) == "qwen4-35b-a3b-64k"
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b", "source": "local"})
    assert registry.configured_identity(settings, "text", tmp_path) == "qwen4-35b-a3b-64k"


def test_strata_channel_is_registered_and_writable(tmp_path):
    """strata 已上线（2026-12-15）：三件套齐备，渠道可选且运行态可写。

    原 2026-12-07 的「只登记待上线」契约已由本用例取代（上线即改判）。契约：
    ① 出现在文字槽位渠道下拉且为 available；
    ② 在 LOCAL_RUNTIMES（manifest.runtime 可写，operate_model 取得到适配器）；
    ③ 身份表有 local["strata"] 引用（Qwen4 单档，独占 Heretic 微调版 GGUF，
       与 llamacpp 的官方 GGUF 分工——2026-12-16 BUGFIX-072）；
    ④ 上线清单三项仍可见，供追溯。
    """
    text = {o["value"]: o["status"] for o in registry.slot_channel_options("text")}
    assert text["strata"] == "available", "2026-12-15 上线后必须可选"
    assert "strata" in registry.LOCAL_RUNTIMES, "适配器与脚本已落地，允许写入 runtime"
    strata_ref = (registry.IDENTITIES["qwen4-35b-a3b-64k"].local or {}).get("strata", "")
    assert strata_ref, "64K 身份应登记 strata 引用"
    assert "Heretic" in strata_ref and "Uncensored" in strata_ref, (
        f"strata 引用必须独占 Heretic 微调版（BUGFIX-072），实际={strata_ref}"
    )
    # 2026-12-15 用户裁决：strata 只有 64K 档，128K 身份不登记 strata 引用
    assert "strata" not in (registry.IDENTITIES["qwen4-35b-a3b-128k"].local or {}), \
        "128K 档只走 llamacpp，strata 仅 64K"
    strata_models = [i.name for i in registry.slot_model_options("text", "local", "strata")]
    assert strata_models == ["qwen4-35b-a3b-64k"], "strata 渠道只能选 64K 一档"
    registry.set_manifest_state("text", tmp_path, runtime="strata")
    manifest = json.loads((tmp_path / "qwen" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["runtime"] == "strata"
    assert len(registry.STRATA_ONLINE_CHECKLIST) == 3


def test_vision_slot_offers_only_docker_channel():
    """2026-12-07 用户裁决：图像槽位取消 llama.cpp 与 LM Studio 选项，只留 Docker。"""
    values = [o["value"] for o in registry.slot_channel_options("vision")]
    assert values == ["default", "docker"]
    assert "llamacpp" not in values and "lmstudio" not in values


def test_slot_model_options_filtered_by_source_and_runtime():
    """模型下拉按来源 × 渠道过滤：api → api 身份；local → 该 runtime 本地身份。

    2026-12-08 用户裁决（REQ-207）：Qwen4 扩为 64K/128K 双档身份，llama.cpp 渠道
    两档可选；本地文字身份＝Qwen4 两枚（llamacpp）+ qwen3.5-9b（lmstudio）。
    """
    api_names = [i.name for i in registry.slot_model_options("text", "api")]
    assert api_names == ["qwen-plus", "deepseek-v4-flash-0731"]
    assert [i.name for i in registry.slot_model_options("text", "local", "llamacpp")] == [
        "qwen4-35b-a3b-64k", "qwen4-35b-a3b-128k"]
    assert [i.name for i in registry.slot_model_options("text", "local", "lmstudio")] == [
        "qwen3.5-9b"]
    assert registry.slot_model_options("text", "local", "docker") == []
    assert [i.name for i in registry.slot_model_options("vision", "local", "docker")] == ["mineru"]


# ---------- 本地模型启动参数（ARCH-033） ----------


def test_local_text_identities_declare_lmstudio_params():
    """text 本地身份 lmstudio 参数：qwen3.5 9B context=40960（DEFECT-008 实测定档）、gpu=max。

    2026-12-08 用户裁决后本地文字身份＝Qwen4 双档（llamacpp）与 qwen3.5-9b（lmstudio）；
    qwen3.8-27b 已退役。Qwen4 双档均仅 llamacpp 渠道。
    """
    assert registry.IDENTITIES["qwen3.5-9b"].params["lmstudio"] == {"context": 40960, "gpu": "max"}
    assert "lmstudio" not in registry.IDENTITIES["qwen4-35b-a3b-64k"].params, \
        "Qwen4 仅 llamacpp 渠道（LM Studio runtime 早于 llama.cpp qwen4 合入）"
    assert "lmstudio" not in registry.IDENTITIES["qwen4-35b-a3b-128k"].params


def test_identity_without_params_defaults_empty():
    """未声明参数的身份（api 身份、mineru）params 为空 dict，不影响既有解析。"""
    assert registry.IDENTITIES["qwen-plus"].params == {}
    assert registry.IDENTITIES["mineru"].params == {}


def test_binding_params_follows_bound_runtime_and_identity(tmp_path):
    """binding_params：按生效绑定（runtime × 身份）返回参数组；manifest 覆盖生效。"""
    s = _settings(qed_api_select="local", qed_model="qwen3.5-9b")
    assert registry.binding_params(s, "text", tmp_path) == {"context": 40960, "gpu": "max"}
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b-64k", "source": "local",
                                       "runtime": "llamacpp"})
    assert registry.binding_params(s, "text", tmp_path)["ctx"] == 65536


def test_binding_params_empty_for_api_only_and_unknown_binding(tmp_path):
    """embedding（无本地绑定）与 vision-docker（身份未声明 docker 参数）返回 {}。"""
    s = _settings(qed_api_select="local")
    assert registry.binding_params(s, "embedding", tmp_path) == {}
    assert registry.binding_params(s, "vision", tmp_path) == {}


def test_text_identities_carry_llamacpp_params():
    """llamacpp 参数：llama.cpp 渠道 = Qwen4 双档（64K/128K）；9B 仅 LM Studio。"""
    assert registry.IDENTITIES["qwen4-35b-a3b-64k"].params["llamacpp"]["ctx"] == 65536
    assert registry.IDENTITIES["qwen4-35b-a3b-128k"].params["llamacpp"]["ctx"] == 131072
    assert "llamacpp" not in registry.IDENTITIES["qwen3.5-9b"].params, \
        "9B 只走 LM Studio，llama.cpp 渠道只保留 Qwen4 双档"
    lp = registry.IDENTITIES["qwen4-35b-a3b-64k"].params["llamacpp"]
    assert lp["ngl"] == -1 and lp["fa"] is True
    lp128 = registry.IDENTITIES["qwen4-35b-a3b-128k"].params["llamacpp"]
    assert lp128["ngl"] == -1 and lp128["fa"] is True


# ---------- Qwen4-35B-A3B 注册（2026-12-05，Qwen4 调优计划 W7） ----------


def test_qwen4_identity_registered_with_llamacpp_params():
    """qwen4-35b-a3b-64k 身份：仅 llamacpp 引用 + W3/W4 调优参数组（2026-12-06 真机扫描定稿；
    2026-12-08 由 qwen4-35b-a3b 改名，显示名=身份名）。"""
    ident = registry.IDENTITIES.get("qwen4-35b-a3b-64k")
    assert ident is not None and ident.slot == "text"
    assert ident.api is None
    assert "qwen3.5-9b" in ident.local.get("llamacpp", "") or \
        "Qwen4-35B" in ident.local.get("llamacpp", "")
    lp = ident.params.get("llamacpp", {})
    assert lp["ctx"] == 65536  # 64K 档：显存 13143 MiB（W3 扫描实测）
    assert lp["ngl"] == -1 and lp["fa"] is True
    # W3：专家分层 + engram 常驻（取代 cpu_moe 全留 CPU）
    assert lp["ncmoe"] == 20, "2026-12-16 用户裁决：两档 ncmoe 20（追求更高 TPS）"
    assert lp["lazy_mode"] == "off"
    assert lp["override_tensor"] == "per_layer_token_embd=CPU"
    assert lp["ctk"] == "q8_0" and lp["ctv"] == "q8_0"
    assert lp["load_mode"] == "none"
    assert lp["ub"] == 2048
    assert lp["parallel"] == 1
    # W4：单 slot MTP 投机解码
    assert lp["mtp"] is True and lp["mtp_depth"] == 2
    assert "engram" in lp.get("ple", "")


def test_qwen4_128k_identity_registered_with_llamacpp_params():
    """qwen4-35b-a3b-128k 身份（REQ-207，2026-12-08 用户裁决）：同一 GGUF，128K 参数档。

    128K 档定稿读数（W3/W4 扫描）：ncmoe 28 + draft-mtp/2 → 13520 MiB / 64.2 t/s，
    均在 14.5 GB 预算内；默认/回退仍指 64K 档（SLOT_LOCAL_FALLBACKS 不动）。
    """
    ident = registry.IDENTITIES.get("qwen4-35b-a3b-128k")
    assert ident is not None and ident.slot == "text"
    assert ident.api is None
    assert ident.label == ""
    assert ident.display_label == "qwen4-35b-a3b-128k"
    assert ident.description == "Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（128K 长上下文档）"
    # 同一份 GGUF：llamacpp 引用与 64K 档一致（部署形态同一份模型文件，仅加载参数不同）。
    # 2026-12-15 用户裁决：strata 只有 64K 档，128K 身份不登记 strata 引用，故只核 llamacpp 一项。
    assert ident.local["llamacpp"] == registry.IDENTITIES["qwen4-35b-a3b-64k"].local["llamacpp"]
    lp = ident.params.get("llamacpp", {})
    assert lp["ctx"] == 131072
    assert lp["ncmoe"] == 20, "2026-12-16 用户裁决：两档 ncmoe 20（追求更高 TPS）"
    assert lp["mtp"] is False, "2026-12-16 用户裁决：128K 档关 MTP（64K 保持 on）"
    # 公共底座与 64K 档一致（仅 ctx/mtp 不同；ncmoe 两档同为 20）
    lp64 = registry.IDENTITIES["qwen4-35b-a3b-64k"].params["llamacpp"]
    differing = {k for k in set(lp) | set(lp64) if lp.get(k) != lp64.get(k)}
    assert differing == {"ctx", "mtp"}, f"双档参数差异必须仅 ctx/mtp，实际 {differing}"
    # 2026-12-15 用户裁决：strata 只有 64K 档，128K 身份不登记 strata 引用与参数
    assert "strata" not in (ident.local or {})
    assert "strata" not in ident.params
    sp64 = registry.IDENTITIES["qwen4-35b-a3b-64k"].params["strata"]
    assert sp64["ctx"] == 65536 and sp64["profile"] == "64k"


def test_qwen4_default_and_fallback_stay_64k():
    """REQ-207 用户裁决：默认/回退档位保持 64K 档（qwen4-35b-a3b-64k，原名身份改名而来）。"""
    assert registry.SLOT_LOCAL_FALLBACKS["text"] == "qwen4-35b-a3b-64k"
    assert registry.SLOT_DEFAULTS["text"] == "qwen-plus"


def test_qwen4_binding_params_resolves_via_manifest(tmp_path):
    """manifest runtime=llamacpp + active=qwen4-35b-a3b-64k → binding_params 返回完整参数组。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b-64k", "source": "local",
                                       "runtime": "llamacpp"})
    s = _settings(qed_api_select="local")
    bp = registry.binding_params(s, "text", tmp_path)
    assert bp["ctx"] == 65536 and bp["ncmoe"] == 20 and bp["load_mode"] == "none"
    assert bp["lazy_mode"] == "off" and bp["mtp"] is True
    binding = registry.local_binding(s, "text", tmp_path)
    assert binding is not None
    _rt, model_ref, eff_ident, _notes = binding
    assert eff_ident == "qwen4-35b-a3b-64k"
    assert "Qwen4-35B" in model_ref


def test_qwen4_local_binding_prefers_repo_model_dir(tmp_path):
    """qwen4 本地引用解析到仓库 model/qwen/ 下分片 GGUF（local_binding 返回注册表引用）。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b-64k", "source": "local",
                                       "runtime": "llamacpp"})
    s = _settings(qed_api_select="local")
    binding = registry.local_binding(s, "text", tmp_path)
    assert binding is not None
    _rt, model_ref, _ident, _notes = binding
    assert model_ref.startswith("model/qwen/") or "Qwen4-35B" in model_ref


def test_binding_params_llamacpp_runtime(tmp_path):
    """manifest runtime=llamacpp 时 binding_params 返回 llamacpp 参数组（Qwen4 定稿档）。"""
    _write_manifest(tmp_path, "qwen", {"active": "qwen4-35b-a3b-64k", "source": "local",
                                       "runtime": "llamacpp"})
    s = _settings(qed_api_select="local")
    bp = registry.binding_params(s, "text", tmp_path)
    assert bp["ctx"] == 65536 and bp["ngl"] == -1 and bp["fa"] is True
