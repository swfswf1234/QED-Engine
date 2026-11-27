# AI 开发指引优化（ai-agent-knowledge-inbox）

状态：In Progress
最后更新：2026-11-26
关联 Tracker：`docs/trackers/todo.md` REQ-062
长期滚动：无终态

> **定位声明**：本文档是**长期积累收件箱**，不是一次性计划——**不随任务完成归档**
> （plans/ 归档规则的例外，本声明即依据）。承载「agent 利用过程中的有价值信息」
> 从捕获到晋升的全流程；成熟条目经审核后批量迁入正式文档（development.md /
> operations.md / standards 等），迁移记录保留在文末。

## 机制（捕获 → 审核 → 批量晋升 → 体系优化）

1. **捕获**：一个大任务完成后，将该任务中对 agent 的利用情况与有价值信息写入本文档
   条目区（也可随时手动要求补充）；写入前过一遍审核判据。
2. **审核三判据**（逐条过，任一不满足不入池）：
   - **复用价值**：未来任务还会遇到（非一次性巧合）；
   - **非瞬时状态**：不是「某服务此刻离线」等临时现象；
   - **未被覆盖**：现有正式文档没有该知识。
3. **批量晋升触发**（三者先到即触发一次分析优化轮）：
   - 待评审条目 ≥10 条；
   - 单一主题聚集 ≥3 条（如环境类/命令类/联调类/文档缺口类）；
   - 每月例行梳理（无论条数）。
4. **体系优化**：分析轮对条目聚类，产出结构性结论（哪类知识反复探索 = 文档体系哪里
   有洞），按结论修订正式文档乃至开发流程本身；完成后清空已晋升条目并在文末登记。

## 条目结构模板

```
### [日期] [关联任务 ID] 标题
- 场景：什么任务中遇到
- 反复探索点：agent 花了额外轮次才搞清楚的事
- 解法：最终有效的做法/事实
- 建议归类：环境 | 命令 | 联调 | 文档缺口 | 流程
- 状态：待评审 | 已晋升 → <目标文档>
```

## 待评审条目

### [2026-08-26] REQ-061 qwen3.8 系推理模型在结构化长生成上病态慢
- 场景：LLM 网关修复真实验证——同一 courses@v3 探索 prompt 跨模型对比。
- 反复探索点：任务卡超时上限时，先入为主怀疑网关/prompt 构造；实际需跨模型对照才能定性。
- 解法：实证数据——qwen-plus 完成同任务稳定 42~56s（历史 5 例）；qwen3.8-2.4t-a95b >600s、
  qwen3.8-max >300s/>600s/>1200s 均未完成；小输出任务（domain 步骤）qwen3.8-max 仅 62s。
  **2026-08-26 补充**：qwen3.7-plus 三步全链路通过（domain 49.6s / courses 107.0s·13 门 /
  path 58.1s，call 88~90），可用作探索管线模型（较 qwen-plus 慢约一倍但在默认 300s 内宽裕）。
  结论：思考型大参数模型在长结构化 JSON 生成上推理延迟病态，探索类管线应选快速模型
  或为推理型模型单独放宽 QED_LLM_TIMEOUT。另注意：客户端中断请求后服务端仍会跑完落库，
  /llm/calls 可回收「被中断」请求的最终结果（call 83 即此法所得）。
- 建议归类：联调（可考虑向 QED-Tracker 提示模型选型；流式/enable_thinking 支持为网关远期方向）
- 状态：待评审

### [2026-08-26] REQ-061 pydantic-settings env_file 相对 CWD 是启动方式歧义源
- 场景：8900 真实验证准备——手动 `cd backend` 启动后 keys.configured=False、数据库不可达。
- 反复探索点：`SettingsConfigDict(env_file=".env")` 相对 CWD 解析；脚本启动（cwd=仓库根）
  与手动启动（cwd=backend/）读到不同配置，排查需先意识到「配置随 CWD 漂移」这一可能。
- 解法：env_file 绝对定位仓库根（`Path(__file__).resolve().parents[2] / ".env"`），
  已在根仓库实施并修订 project-configuration.md（2026-08-26 根 .env 唯一事实源裁决）。
- 建议归类：环境（已修复，本条留档作模式警示：任何相对路径资源加载都要先问 CWD 是谁）
- 状态：待评审

### [2026-08-26] REQ-061 后端改码后必须重启 8900 才加载新配置
- 场景：LLM 网关缺陷修复（QED_LLM_TIMEOUT 新增）的真实验证准备。
- 反复探索点：改完 backend 代码后直接验证发现行为未变——uvicorn 默认无 `--reload`，
  常驻的 8900 旧进程仍跑旧代码；需先重启再验证（前台 Ctrl+C 或 `POST /self-restart`，
  或后台 Start-Process 方式重新拉起）。
- 解法：凡根仓库 backend 代码/配置改动后的真实验证，第一步固定为重启 8900 并以
  `GET /api/v1/health` 确认新进程存活。
- 建议归类：流程（可考虑固化进 operations.md「重启与诊断」节一句话强调）
- 状态：待评审

### [2026-09-11] REQ-072 测试结果曾随服务在线状态漂移（已修复，留档作模式警示）
- 场景：`guides/development.md`「已知坑清单」分流——原第 4 条（guides 重整时移出）。
- 反复探索点：`test_services_restart_externally_running_script_unit` 因 8901 在线/离线结果
  不同（在线通过、离线失败），排查时容易误判为测试本身不稳定。
- 解法：DEFECT-001 已修复——`control.py` 改用 `sm._probe_http` 模块属性访问，monkeypatch 正常
  生效，测试无论 8901 在线/离线均通过。
- 建议归类：流程（模式警示：测试不得依赖外部服务在线状态；已由 testing.md 隔离规则覆盖，
  审核时可判 Not Applicable）
- 状态：待评审

### [2026-10-18] REQ-117 W6／W10 晋升批：code-map 受管面只扫 `backend/qed_engine` 与 `tests`，前端 DesignRef 无处可挂
- 场景：REQ-117 W6 设计稿晋升要求补 `code-map.md` 的 DesignRef，同批 W10 防复发落点④也提「code-map 补前端行」。
- 反复探索点：按元数据给前端补行时，`tests/contract/test_code_document_mapping.py:15` 的 `MANAGED_DIRECTORIES = ("backend/qed_engine", "tests")`
  只从这两处收 `.py` 且断言映射**集合等值**——`.tsx` 页面根本不在受管面内，加行即打红；两次独立取证（W10 落点④、W6 DesignRef）
  指向同一结论，易误判为门禁坏了或自己放错位置。
- 解法：前端的设计关联不走 code-map，改由 `tests/test_web.py` 两枚互指守护承接（`LEARN_UI_DESIGN` 常量指向详设档 ＋ 源码「设计关联」注释指针）；
  凡计划条目写「code-map 补前端行」的，应在取证后直接判**不适用**并给出替代落点，不留待办行。
- 建议归类：治理（可考虑在 code-map.md「受管面」节或 code-standards.md 补一句「前端不适用，替代＝`tests/test_web.py` 互指」；
  `architecture/`、`standards/` 属实质规则面，本轮未改正文，待评审）
- 状态：待评审

### [2026-11-25] REQ-180 DSH 工具约定被遗忘与无谓提权：技能正文压缩后不重注、批准只有 one-shot
- 场景：REQ-179 收尾后的开发验证中，同一人日反复出现"查询被当危险操作反复提权""shell 与 rg 出错率过半""工作区外写被拒后换姿势重试"。
- 反复探索点：本机可信工具事实只写在项目级 `.dsh/skills/dsh-tooling-conventions`，跨项目不生效；技能正文在上下文压缩后不再注入（只重发目录），长会话中被遗忘；误以为 DSH 有按路径的批准规则与 allow-always，实际只有全会话 `ask|never` + one-shot 批准。
- 解法：机器级 `~/.dsh/AGENTS.md` 约定卡（每轮注入、压缩后重注）+ 全局技能正本承载细节；约定"读/测试零提权、越界与稳定文档改在 justification 写明 WHAT/SCOPE"；ADR 0031 + REQ-180 承接落点。安装版事实源：`dsh-agent-instructions/README.md`、`dsh-user-approval/README.md`、标准预设 `standard.patch.yml` 的 persona 遮蔽全局 personaPrefix。
- 建议归类：流程/环境（已由 ADR 0031 + REQ-180 承接落点为机器级约定与仓库标准，本条留档作模式警示：跨会话必守的约定必须放在每轮注入且压缩后重注的载体，不能只放技能；批准能力要读安装版事实源，不凭印象假设）
- 状态：待评审

## 已晋升记录

| 日期 | 来源任务 | 内容摘要 | 晋升去向 |
| --- | --- | --- | --- |
| 2026-08-26 | REQ-062 首批 | conda 环境名 `QED_env` 权威声明、命令矩阵、conda run 多行限制、PowerShell 无 Unix 工具、服务在线状态影响测试 | [development.md](../guides/development.md)「环境准备（AI 开发速查）」 |
| 2026-09-11 | REQ-072 | guides 重整回退重评：环境事实归 [local-dev.md](../guides/local-dev.md)、命令留 [development.md](../guides/development.md)；原「已知坑清单」环境类（conda 多行/`ModuleNotFoundError`/PowerShell 无 Unix 工具/`conda run` 缓冲崩溃）分流至 local-dev.md「常见环境坑」，非环境类（服务在线状态影响测试）回收入件箱待评审 | [local-dev.md](../guides/local-dev.md)、[development.md](../guides/development.md) |
