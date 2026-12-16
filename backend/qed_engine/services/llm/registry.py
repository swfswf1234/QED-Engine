"""模型身份注册表：身份目录（身份 → api 引用 / 本地引用 / 备注）+ 槽位解析（PLAN-046 唯一事实源）。

2026-09-16（PLAN-046 v3）：模型身份不分 api/local（用户裁决）——.env 每槽位一个身份变量
（QED_MODEL / QED_OCR_MODEL / QED_EMBEDDING_MODEL），身份经本表解析为 api 引用（厂商+模型名）
或本地引用（runtime: 模型标识）；**来源（source）与本地渠道（runtime）为槽位级运行态**
（控制台 /models/{slot}/select 写入 model/<槽位>/manifest.json 的 source / runtime 字段），
全局 QED_API_SELECT / QED_LOCAL_RUNTIME 仅为槽位未选择时的默认值。解析入口 resolve(settings)：
gateway / model_manager / 端点层统一消费，不抛异常（槽位失败写 Resolved.error）。

解析优先级：来源 = manifest.source > QED_API_SELECT；渠道 = manifest.runtime > 槽位默认
（text = QED_LOCAL_RUNTIME，vision = docker）；身份 = manifest.active > .env 身份变量 > 槽位默认。

A-6 继承兜底（M3，2026-10-18 用户裁决形态 A）：文字槽位在生效 runtime 取不到本地引用时
不判失败——`Resolved.model` 留空，由调用侧经 OpenAI 兼容端点发现式继承单活 runtime 已加载
模型（本模块纯解析不发网络请求）；`QED_LLM_LOCAL_ADAPT=false` 回退严格报错口径。

设计关联（DesignRef）：docs/design/llm-gateway.md
实现状态：Current
关联测试：tests/test_llm_registry.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from qed_engine.config import Settings
from qed_engine.services.llm import clients

# 仓库根（backend/qed_engine/services/llm/registry.py → parents[4]），与 model_manager 一致
ROOT = Path(__file__).resolve().parents[4]
# 运行态 manifest 根（model/<槽位目录>/manifest.json）；测试经参数注入临时目录
MANIFEST_ROOT = ROOT / "model"

SLOTS = ("text", "vision", "embedding")
# 可写进 manifest.runtime 的本地渠道（= 有 runtime 适配器的形态）。
# 2026-12-15 上线 strata：生命周期脚本 + runtimes/strata.py + 身份 local["strata"] 三件套齐备
# （引擎侧实测 64K 档 51.8 冷 / 144.7 热 t/s，优于 llamacpp 59.5–63.3）。
LOCAL_RUNTIMES = ("lmstudio", "llamacpp", "strata", "docker")
SOURCES = ("api", "local")

# 渠道显示名（控制台下拉文案唯一来源）
CHANNEL_LABELS = {
    "llamacpp": "llama.cpp",
    "lmstudio": "LM Studio",
    "strata": "strata",
    "docker": "Docker",
}
# 槽位 → 渠道下拉顺序（2026-12-07 用户裁决：文字槽位取消 Docker 选项、新增 strata；
# 图像槽位取消 llama.cpp 与 LM Studio 选项，只留 Docker）。未列出的渠道不出现，
# 列表中的渠道是否可选仍由「该 runtime 在本槽位有身份引用」派生（无引用 = 待上线置灰）。
SLOT_CHANNELS = {
    "text": ("llamacpp", "lmstudio", "strata"),
    "vision": ("docker",),
}
# strata 上线三件套（2026-12-15 **已全部落地**）：
#   ① 生命周期脚本 scripts/text-model/qed_strata_service.py（start/stop/restart/status；
#      直调 serve/server.py --config，**不调 strata launch**——后者会重跑 setup 并覆盖微调权重）；
#   ② runtime 适配器 runtimes/strata.py（ScriptRuntime 子类，健康端点校验 service=strata）；
#   ③ 身份表补 local["strata"]（2026-12-16 起独占 Heretic 微调版，与 llamacpp 官方 GGUF 分工）。
# 现状：渠道 available，可选、可写 manifest.runtime、可经 8900 启停。
STRATA_ONLINE_CHECKLIST = ("qed_strata_service.py", "runtimes/strata.py", 'IDENTITIES["qwen4-35b-a3b-64k"].local["strata"]')

# 旧身份名 → 现身份名（2026-12-08 REQ-207 双档改名：64K 身份 qwen4-35b-a3b → qwen4-35b-a3b-64k，
# 下拉与显示直接用带档位后缀的身份名）。旧 `.env` 身份变量与 manifest.active 兼容映射，
# 避免 configured_identity 对未知旧名静默回退槽位默认（qwen-plus）造成「改个名模型就换」。
LEGACY_IDENTITY_ALIASES = {"qwen4-35b-a3b": "qwen4-35b-a3b-64k"}
# 槽位 → 默认本地渠道（text 用 settings.qed_local_runtime；vision 固定 docker）
SLOT_FIXED_RUNTIME = {"vision": "docker"}

# 槽位 → manifest 目录名（沿用 v1 model/ 目录约定）
SLOT_MANIFEST_DIRS = {"text": "qwen", "vision": "mineru"}
# 槽位 → .env 身份变量（Settings 字段名）
SLOT_ENV_FIELDS = {
    "text": "qed_model",
    "vision": "qed_ocr_model",
    "embedding": "qed_embedding_model",
}


@dataclass(frozen=True)
class Identity:
    """模型身份：一个可被用户指名选择的模型（不分 api/local）。

    ARCH-033：params 为加载层启动参数（runtime → 参数组，键取 runtime 原生名），
    改参数=改本表+重启 8900，无 json 配置子系统与 UI 编辑（裁决 R1）。
    """

    name: str
    slot: str
    description: str = ""  # 一句话备注（控制台「备注」行）
    api: tuple[str, str] | None = None  # api 引用（provider, model）
    local: dict[str, str] | None = None  # 本地引用（runtime → 模型标识）
    params: dict[str, dict] = field(default_factory=dict)  # runtime → 加载参数（ARCH-033）
    label: str = ""  # 控制台模型下拉显示文案（空 = 与 name 相同；2026-12-07 加，供「（64K）」这类档位标注）

    @property
    def display_label(self) -> str:
        """模型下拉的显示文案：显式 label 优先，否则回退身份名。"""
        return self.label or self.name


# Qwen4 llamacpp 参数公共底座（2026-12-06 W3/W4 真机定稿；64K/128K 双档仅 ctx/ncmoe 不同，
# REQ-207 2026-12-08 用户裁决）。ctk/ctv q8_0 是显存预算成立的前提；MTP 受 #33673 约束
# 必须配合 parallel 1（单 slot）。
_QWEN4_LLAMACPP_BASE = {
    "ngl": -1, "fa": True,
    "lazy_mode": "off",
    "override_tensor": "per_layer_token_embd=CPU",
    "ctk": "q8_0", "ctv": "q8_0",
    "load_mode": "none", "ub": 2048,
    "ple": "model/qwen/qwen4-35b-a3b/engram_Qwen4-35B-A3B-engram-IQ4_NL.gguf_file",
    "parallel": 1, "threads": 24,
    "mtp": True, "mtp_depth": 2,
}

# Qwen4 strata 参数（2026-12-15 W8 真机定谳，见 docs/plans/2026-12-05-qwen4-deployment-tuning.md）。
# 与 llamacpp 底座语义不同：strata 是自带引擎 + 预处理 pack，参数只有上下文档位；
# `--ple-io ram` 与 `--kv-resident` 由生命周期脚本硬编码（前者是本机能用的前提：
# 默认 direct 只有 291 行/s ≈ 1 MB/s，是历史个位数 TPS 的真瓶颈）。
#
# BUGFIX-070（2026-12-16）：此处曾有 "threads": 24——照抄 llamacpp 参数组的残留。strata 脚本
# 与引擎都没有 --threads（引擎的并行度由 --pool-workers/--host-core 决定，默认即「每物理核
# 一个 worker」，本机 15 workers 自动最优）。该键经 runtimes/strata.py 的 _PARAM_FLAGS 变成
# argv 后，argparse 直接 rc=2 退出，8900 每次点「启动」都在参数解析阶段失败、引擎从未被拉起。
# **strata 参数只留脚本 CLI 真正声明过的键**，新增前先看 build_parser()。
_QWEN4_STRATA_BASE = {"profile": "64k"}


# 身份目录（首版静态表；新增部署形态=补 local 引用，新增模型=补条目）
IDENTITIES: dict[str, Identity] = {
    i.name: i
    for i in (
        Identity("qwen-plus", "text", "通义千问 Plus，云端通用文本模型", api=("qwen", "qwen-plus")),
        Identity(
            "deepseek-v4-flash-0731",
            "text",
            "DeepSeek V4 Flash（0731），DashScope 兼容模式托管（本机 key 实际开通）",
            api=("qwen", "deepseek-v4-flash-0731"),
        ),
        Identity(
            "qwen3.5-9b",
            "text",
            "Qwen3.5 9B Q8模型，简单部署",
            # 2026-12-06 用户裁决：llama.cpp 渠道只保留 Qwen4-35B-A3B，9B 仅走 LM Studio
            local={"lmstudio": "qwen/qwen3.5-9b"},
            # 9B@40960 实占 12879 MiB（4080 16GB，2026-10-01 逐档实测见 REQ-100 壳）：
            # 16384 档容不下长文 + 思考链，定档 40960
            params={"lmstudio": {"context": 40960, "gpu": "max"}},
        ),
        Identity(
            "qwen4-35b-a3b-64k",
            "text",
            "Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）",
            # 2026-12-08 用户裁决（REQ-207）：64K 身份由 qwen4-35b-a3b 改名 qwen4-35b-a3b-64k
            # ——下拉/显示直接用带档位后缀的身份名（原长 label 在窄下拉里被截断成两档难分），
            # 不再声明 label，display_label 回退身份名；备注仍为能力描述
            local={
                "llamacpp": "model/qwen/qwen4-35b-a3b/UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
                # 2026-12-16 修正：strata 独占 Heretic 微调版（不再与 llamacpp 共用官方 GGUF）。
                # strata 的预处理数据（trunk40 / pack / PLE shard2）全部从 Heretic 分片生成，
                # 官方 GGUF 只在 llamacpp 渠道使用（BUGFIX-072，排除混用）。
                "strata": "model/qwen/qwen4-35b-a3b/Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf",
            },
            # Qwen4 调优定稿（2026-12-06 真机扫描，4080 16GB / DDR4 29 GB/s 平台）：
            # W3 专家分层 ncmoe 24 + lazy_mode off + override_tensor per_layer_token_embd=CPU
            #   → engram 常驻 RAM，冷页 6.5 t/s → 59.8 t/s；显存 13143 MiB
            # W4 单 slot MTP 投机解码（#33673：depth≥2 仅多 slot 崩溃）→ 再 +36%
            # ctk/ctv q8_0 是 13.1 GB 预算成立的前提（缺则 64K KV 涨 ~2.4 GB 并解码崩溃）
            # strata 侧（2026-12-15 W8）：同一 GGUF，PLE 驻留 RAM 后 51.8 冷 / 144.7 热 t/s
            params={
                "llamacpp": {**_QWEN4_LLAMACPP_BASE, "ctx": 65536, "ncmoe": 20},
                "strata": {**_QWEN4_STRATA_BASE, "ctx": 65536, "profile": "64k"},
            },
        ),
        Identity(
            "qwen4-35b-a3b-128k",
            "text",
            "Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（128K 长上下文档）",
            # 2026-12-08 用户裁决（REQ-207）：Qwen4 双档部署，同一 GGUF。
            # 2026-12-16 用户裁决改档：两档 ncmoe 20（追求更高 TPS；64K 实测 62、128K 55 t/s
            # 后继续下调）；64K MTP on、128K MTP off。两档差异仅 ctx/mtp，ncmoe 同为 20。
            # 显示名=身份名，不声明 label。
            # 2026-12-15 strata 上线：**strata 只有 64K 档**（用户裁决）——128K 档仅走 llamacpp，
            # 故本身份不登记 local["strata"]，strata 渠道下拉里也不会出现 128K 选项。
            local={"llamacpp": "model/qwen/qwen4-35b-a3b/UD-IQ4_XS_Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"},
            params={"llamacpp": {**_QWEN4_LLAMACPP_BASE, "ctx": 131072, "ncmoe": 20, "mtp": False}},
        ),
        Identity(
            "qwen-vl-plus", "vision", "通义千问 VL Plus，云端视觉模型", api=("qwen", "qwen-vl-plus")
        ),
        Identity("mineru", "vision", "MinerU 文档解析模型，支持Docker部署", local={"docker": "mineru"}),
        Identity(
            "text-embedding-v4",
            "embedding",
            "通义文本向量模型 v4",
            api=("qwen", "text-embedding-v4"),
        ),
    )
}

# 槽位默认身份（.env 未配置且无运行态时的兜底）
SLOT_DEFAULTS = {"text": "qwen-plus", "vision": "qwen-vl-plus", "embedding": "text-embedding-v4"}
# 身份缺本地引用时的槽位回退身份（解析时告警一次；api 缺引用回退 QED_API_PROVIDER 厂商默认）
# 2026-12-06：text 回退身份由退役的 qwen3.8-27b 改为 qwen4-35b-a3b（本地唯一默认文字模型）。
# 2026-12-08（REQ-207）：Qwen4 扩为 64K/128K 双档身份并改名（qwen4-35b-a3b → qwen4-35b-a3b-64k），
# 默认/回退仍指 64K 档（显存余量最大）。
SLOT_LOCAL_FALLBACKS = {"text": "qwen4-35b-a3b-64k", "vision": "mineru"}


@dataclass
class Resolved:
    """槽位解析结果（call_log 与端点层统一消费；error 非空 = 该槽位不可用）。"""

    slot: str
    channel: str  # api | local
    identity: str  # 生效身份（回退后为实际生效者）
    provider: str  # api: 厂商；local: runtime（call_log.provider 取值）
    model: str  # api: 实际模型名；local: runtime 模型标识
    base_url: str = ""  # 调用端点
    error: str = ""  # 非空 = 解析失败原因（中文）
    notes: list[str] = field(default_factory=list)  # 回退/告警说明


# --- manifest 运行态（source / runtime / active）---


def _manifest_path(slot: str, manifest_root: Path | None = None) -> Path | None:
    dir_name = SLOT_MANIFEST_DIRS.get(slot)
    if not dir_name:
        return None
    return (manifest_root or MANIFEST_ROOT) / dir_name / "manifest.json"


def manifest_data(slot: str, manifest_root: Path | None = None) -> dict:
    """读 model/<槽位目录>/manifest.json；缺失/解析失败返回 {}（不抛异常）。"""
    path = _manifest_path(slot, manifest_root)
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def manifest_active(slot: str, manifest_root: Path | None = None) -> str:
    """读 manifest.active；缺失/空/解析失败返回 ""。"""
    return str(manifest_data(slot, manifest_root).get("active", "") or "")


def manifest_source(slot: str, manifest_root: Path | None = None) -> str:
    """读 manifest.source（槽位来源运行态）；非法/缺失返回 ""。"""
    value = str(manifest_data(slot, manifest_root).get("source", "") or "")
    return value if value in SOURCES else ""


def manifest_runtime(slot: str, manifest_root: Path | None = None) -> str:
    """读 manifest.runtime（槽位本地渠道运行态）；非法/缺失返回 ""。"""
    value = str(manifest_data(slot, manifest_root).get("runtime", "") or "")
    return value if value in LOCAL_RUNTIMES else ""


def configured_identity(settings: Settings, slot: str, manifest_root: Path | None = None) -> str:
    """生效身份：manifest.active（运行态）> .env 身份变量 > 槽位默认；未知身份回退槽位默认。

    manifest/.env 取值先过 `LEGACY_IDENTITY_ALIASES` 兼容映射（2026-12-08 双档改名），
    旧名 qwen4-35b-a3b 不会因改名而静默跳到槽位默认的 api 身份。
    """
    def _canon(name: str) -> str:
        return LEGACY_IDENTITY_ALIASES.get(name, name)

    active = _canon(manifest_active(slot, manifest_root))
    if active in IDENTITIES and IDENTITIES[active].slot == slot:
        return active
    env_value = _canon(str(getattr(settings, SLOT_ENV_FIELDS[slot], "") or ""))
    if env_value in IDENTITIES and IDENTITIES[env_value].slot == slot:
        return env_value
    return SLOT_DEFAULTS[slot]


def configured_source(settings: Settings, slot: str, manifest_root: Path | None = None) -> str:
    """生效来源：manifest.source（运行态）> 全局 QED_API_SELECT 默认（非 local 视为 api）。

    槽位无本地候选（embedding）时固定 api——全局默认 local 不适用该槽位（否则解析必失败）。

    2026-12-06 用户裁决后 API 模式「先空着」：控制台不再提供 API 选项
    （`slot_source_options` 对有本地候选的槽位只回「本地部署」），`.env` 默认
    `QED_API_SELECT=local`，因此本函数在正常配置下恒返回 local；api 代码路径保留不删，
    便于将来恢复。判定逻辑本身不动，避免既有调用链与调用账口径失效。
    """
    source = manifest_source(slot, manifest_root)
    if not source:
        source = "local" if settings.qed_api_select == "local" else "api"
    if source == "local" and slot not in SLOT_MANIFEST_DIRS:
        return "api"
    return source


def slot_runtime(settings: Settings, slot: str, manifest_root: Path | None = None) -> str:
    """生效本地渠道：manifest.runtime > 槽位默认（vision 固定 docker；text 用全局默认）。"""
    if slot not in SLOT_MANIFEST_DIRS:
        return ""
    runtime = manifest_runtime(slot, manifest_root)
    if runtime:
        return runtime
    return SLOT_FIXED_RUNTIME.get(slot) or settings.qed_local_runtime


def _write_manifest(slot: str, data: dict, manifest_root: Path | None = None) -> None:
    path = _manifest_path(slot, manifest_root)
    if path is None:
        raise ValueError(f"槽位 {slot} 无运行态 manifest（仅 text / vision 支持）")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def set_manifest_state(slot: str, manifest_root: Path | None = None, *,
                       source: str | None = None, runtime: str | None = None,
                       active: str | None = None) -> None:
    """写槽位运行态（控制台 /models/{slot}/select）：合并已有字段，非法取值抛 ValueError。

    - source：`api` | `local`；runtime：`lmstudio` | `llamacpp` | `docker` | `default`
      （`default` = 清空，回退全局默认）；active：注册表身份名。
    - 无 manifest 目录映射的槽位（embedding）→ ValueError（端点层 404）。
    """
    if slot not in SLOT_MANIFEST_DIRS:
        raise ValueError(f"槽位 {slot} 无运行态 manifest（仅 text / vision 支持）")
    data = manifest_data(slot, manifest_root)
    if source is not None:
        if source not in SOURCES:
            raise ValueError(f"未知来源：{source}（仅支持 {' / '.join(SOURCES)}）")
        data["source"] = source
    if runtime is not None:
        if runtime == "default":
            data.pop("runtime", None)
        elif runtime in LOCAL_RUNTIMES:
            data["runtime"] = runtime
        else:
            raise ValueError(f"未知本地渠道：{runtime}（仅支持 {' / '.join(LOCAL_RUNTIMES)} / default）")
    if active is not None:
        if active not in IDENTITIES or IDENTITIES[active].slot != slot:
            raise ValueError(f"未知身份：{active}（槽位 {slot}）")
        data["active"] = active
    _write_manifest(slot, data, manifest_root)


def set_manifest_active(slot: str, identity: str, manifest_root: Path | None = None) -> None:
    """写运行态 manifest.active（v2 兼容包装，等价 set_manifest_state(active=identity)）。"""
    set_manifest_state(slot, manifest_root, active=identity)


def slot_identities(slot: str) -> list[Identity]:
    """槽位全部身份（目录顺序）。"""
    return [i for i in IDENTITIES.values() if i.slot == slot]


def slot_source_options(slot: str) -> list[dict]:
    """槽位来源下拉选项。

    2026-12-06 用户裁决（不再使用 API 模式）后只剩一项：
    - 有本地候选的槽位（text / vision）→ 只有「本地部署」，不可再切 API；
    - 无本地候选的槽位（embedding）→ 只有「API 调用」（占位，暂空着）。
    保留列表形状（而非删字段）让控制台 Select 与 store 契约不变。
    """
    if slot in SLOT_MANIFEST_DIRS:
        return [{"value": "local", "label": "本地部署", "status": "available"}]
    return [{"value": "api", "label": "API 调用", "status": "pending"}]


def slot_channel_options(slot: str) -> list[dict]:
    """槽位渠道下拉选项（从注册表派生）：该 runtime 有身份引用 = available，否则 pending。

    2026-12-07 用户裁决后每槽位的渠道集合由 `SLOT_CHANNELS` 决定（文字：llama.cpp /
    LM Studio / strata；图像：只有 Docker），不再对所有槽位铺全部 `CHANNEL_CHOICES`：
    - 文字槽位取消 Docker 选项（Docker 只服务图像槽位）；
    - 图像槽位取消 llama.cpp 与 LM Studio 选项（从未有图像身份引用，纯噪声）；
    - 文字槽位新增 strata，暂为 pending——注册表还没有任何身份声明 `local["strata"]`，
      补上引用即自动转为 available，前端与端点无需改动。
    """
    allowed = SLOT_CHANNELS.get(slot)
    if not allowed:
        return []
    identities = slot_identities(slot)
    has_local = any(i.local for i in identities)
    options = [{"value": "default", "label": "默认", "status": "available" if has_local else "pending"}]
    for value in allowed:
        available = any((i.local or {}).get(value) for i in identities)
        options.append({"value": value, "label": CHANNEL_LABELS.get(value, value),
                        "status": "available" if available else "pending"})
    return options


def slot_model_options(slot: str, source: str, runtime: str = "") -> list[Identity]:
    """槽位模型下拉选项（按来源 × 渠道过滤）：api → 有 api 引用的身份；local → 有该 runtime 引用的身份。"""
    if source == "api":
        return [i for i in slot_identities(slot) if i.api]
    if not runtime:
        return []
    return [i for i in slot_identities(slot) if (i.local or {}).get(runtime)]


def _api_base_url(provider: str, slot: str) -> str | None:
    """api 引用端点：vision 走厂商视觉端点（deepseek 无视觉返回 None）。"""
    spec = clients.PROVIDERS[provider]
    return spec.get("vision_base_url" if slot == "vision" else "text_base_url")


def _resolve_api(slot: str, ident: Identity, settings: Settings) -> Resolved:
    """api 渠道解析：身份 api 引用（厂商+模型）优先；缺引用回退 .env 已注册 api 身份 > 厂商默认模型。

    回退时 identity 同步回退到「该厂商默认模型的 api 身份」（若目录中存在），使控制台模型下拉
    选中值与 options 一致、备注与生效模型一致（如 qwen3.5-9b → qwen-plus）。
    """
    if ident.api is None:
        provider = settings.qed_api_provider
        spec = clients.PROVIDERS[provider]
        base_url = spec.get("vision_base_url") if slot == "vision" else spec.get("text_base_url")
        if base_url is None:
            return Resolved(slot, "api", ident.name, provider, "",
                            error=f"厂商 {provider} 无该槽位（{slot}）api 端点")
        # 回退链第一段（2026-09-21 冒烟裁决）：.env 身份变量为已注册 api 身份时优先其引用
        env_value = str(getattr(settings, SLOT_ENV_FIELDS[slot], "") or "")
        env_ident = IDENTITIES.get(env_value)
        if env_ident and env_ident.slot == slot and env_ident.api and env_ident.name != ident.name:
            e_provider, e_model = env_ident.api
            e_base_url = _api_base_url(e_provider, slot)
            if e_base_url is not None:
                return Resolved(slot, "api", env_ident.name, e_provider, e_model, e_base_url,
                                notes=[f"身份 {ident.name} 无 api 引用，回退 .env 配置 {e_model}"])
        model = spec.get("vision_default_model" if slot == "vision" else "text_default_model") or ""
        fallback = next((i for i in slot_identities(slot) if i.api == (provider, model)), ident)
        return Resolved(slot, "api", fallback.name, provider, model, base_url,
                        notes=[f"身份 {ident.name} 无 api 引用，回退厂商默认 {model}"])
    provider, model = ident.api
    base_url = _api_base_url(provider, slot)
    if base_url is None:
        return Resolved(slot, "api", ident.name, provider, model,
                        error=f"厂商 {provider} 无该槽位（{slot}）api 端点")
    return Resolved(slot, "api", ident.name, provider, model, base_url)


def _local_base_url(settings: Settings, slot: str, runtime: str) -> str:
    """本地端点：vision 走 MinerU（QED_OCR_MODEL_URL）；text 走文字模型（QED_MODEL_URL，两种 runtime 共用）。"""
    if slot == "vision":
        return settings.qed_ocr_model_url
    return settings.qed_model_url


def local_binding(settings: Settings, slot: str,
                  manifest_root: Path | None = None) -> tuple[str, str, str, list[str]] | None:
    """槽位本地绑定（runtime, 模型标识, 生效身份, notes）；无可用本地引用返回 None。

    与渠道无关：启停与探测（model_manager/runtimes）也消费本函数——api 来源下 stop
    仍需知道本地绑定才能释放显存。runtime 选择：manifest.runtime > 槽位默认
    （text 用 QED_LOCAL_RUNTIME，vision 固定 docker）；embedding 无本地候选恒 None。

    回退链（2026-12-06 用户裁决后收窄）：生效身份在该 runtime 无引用时，依次尝试
    ① 槽位回退身份（`SLOT_LOCAL_FALLBACKS`）；② **该 runtime 下唯一有引用的身份**。
    第 ② 段是本轮新增：文字槽位 llama.cpp 渠道只挂 Qwen4 双档（64K 回退身份必命中第①段）、
    LM Studio 渠道只挂 9B，故各 runtime 的第②段仍唯一确定模型（2026-12-08 双档化后核对），
    即使 `.env`/manifest 身份是另一渠道的模型（如 QED_MODEL=qwen3.5-9b 但 runtime=llamacpp），
    也应绑定到该 runtime 的唯一候选，而不是判定「无可用本地模型」——后者会让 8900 托管
    启停直接失效。多个候选时不猜（返回 None），保持原严格口径。
    """
    if slot not in SLOT_MANIFEST_DIRS:
        return None
    runtime = slot_runtime(settings, slot, manifest_root)
    ident_name = configured_identity(settings, slot, manifest_root)
    notes: list[str] = []
    local_ref = (IDENTITIES[ident_name].local or {}).get(runtime)
    if local_ref is None:
        fb = SLOT_LOCAL_FALLBACKS.get(slot)
        local_ref = (IDENTITIES[fb].local or {}).get(runtime) if fb else None
        if local_ref is not None:
            notes.append(f"身份 {ident_name} 在 runtime {runtime} 无本地引用，回退槽位默认 {fb}")
            ident_name = fb
    if local_ref is None:
        candidates = [i for i in slot_identities(slot) if (i.local or {}).get(runtime)]
        if len(candidates) == 1:
            ident_name = candidates[0].name
            local_ref = candidates[0].local[runtime]
            notes.append(f"身份在 runtime {runtime} 无本地引用，"
                         f"绑定该 runtime 唯一候选 {ident_name}")
    if local_ref is None:
        return None
    return runtime, local_ref, ident_name, notes


def binding_params(settings: Settings, slot: str,
                   manifest_root: Path | None = None) -> dict:
    """生效绑定的加载层参数（runtime × 身份，ARCH-033）；无绑定或未声明返回 {}。"""
    binding = local_binding(settings, slot, manifest_root)
    if binding is None:
        return {}
    runtime, _ref, ident_name, _notes = binding
    return dict(IDENTITIES[ident_name].params.get(runtime, {}))


def _resolve_local(slot: str, ident_name: str, settings: Settings,
                   manifest_root: Path | None = None) -> Resolved:
    """local 渠道解析：身份本地引用 → runtime + 模型标识 + 端点（复用 local_binding）。

    manifest_root 必须贯穿（BUGFIX-003）：local_binding 内部会按 manifest.active
    重算生效身份，丢失注入根会回读真实仓库运行态、覆盖外层解析结果。

    A-6 继承兜底（2026-10-18 用户裁决形态 A）：文字槽位取不到本地绑定时不再判失败，
    `model` 留空由调用侧经 OpenAI 兼容端点发现式继承单活 runtime 已加载模型（本函数
    纯解析不发网络请求，探测归 `clients.qwen_chat` 的空 model 分支）；`QED_LLM_LOCAL_ADAPT=false`
    回到严格口径。图像槽位不适用——MinerU 是一脚本一模型的固定部署，无「已加载模型」可继承。
    """
    if slot == "embedding":
        return Resolved(slot, "local", ident_name, "", "",
                        error="向量槽位暂无本地候选（embedding 仅 api，本地预留）")
    binding = local_binding(settings, slot, manifest_root)
    if binding is None:
        runtime = slot_runtime(settings, slot, manifest_root)
        if slot == "text" and settings.qed_llm_local_adapt:
            return Resolved(
                slot, "local", ident_name, runtime, "", _local_base_url(settings, slot, runtime),
                notes=[f"身份 {ident_name} 在 runtime {runtime} 无本地引用，"
                       "继承单活 runtime 已加载模型（A-6）"])
        return Resolved(slot, "local", ident_name, "", "",
                        error=f"runtime {runtime} 无可用本地身份（槽位 {slot}）")
    rt, model_ref, eff_ident, notes = binding
    base_url = _local_base_url(settings, slot, rt)
    provider = "mineru" if slot == "vision" else rt
    return Resolved(slot, "local", eff_ident, provider, model_ref, base_url, notes=notes)


def resolve(settings: Settings, manifest_root: Path | None = None) -> dict[str, Resolved]:
    """三槽位统一解析（不抛异常；失败槽位写 Resolved.error，调用方记录失败调用）。"""
    results: dict[str, Resolved] = {}
    for slot in SLOTS:
        ident_name = configured_identity(settings, slot, manifest_root)
        if configured_source(settings, slot, manifest_root) == "api":
            results[slot] = _resolve_api(slot, IDENTITIES[ident_name], settings)
        else:
            results[slot] = _resolve_local(slot, ident_name, settings, manifest_root)
    return results
