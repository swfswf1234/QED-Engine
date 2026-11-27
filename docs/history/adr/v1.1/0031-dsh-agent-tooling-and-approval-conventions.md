# ADR 0031：DSH 工具约定全局固化、最小审核与任务产物收尾

状态：Superseded
日期：2026-11-25
领域：工程治理
决策阶段：v0.1
取代：—
被取代：[ADR 0037](../../../adr/0037-adr-consolidation-global-identity-and-archive.md)

本决定**补充** [ADR 0019](0019-runtime-artifact-placement-and-no-long-term-backups.md) 第 1/5 条
（`tmp/` 落点与 `scripts/` 必要面）和 [ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md) 的
范围冻结义务，不取代其任何决定。

## 背景

2026-11-24/25 REQ-179 收尾与后续开发验证中，agent 在工具层反复摩擦：同一人日出现
"查询被当危险操作反复提权""shell 命令与 rg 出错率过半""工作区外写被拒后换姿势重试"等现象。
根因有三：

1. **工具事实靠记忆而非正本**：本机 Windows + DSH 0.2.2-rc.5 有确定可用与确定不可用的工具组合
   （宿主 `read`/`write`/`edit`/`glob`/`grep` 走文件后端；`cmd /c` 内建命令直出中文；
   `pwsh` 实为 PowerShell 5.1 带参数缺失；`findstr` 查 UTF-8 中文假报空）。这些事实原只沉淀在
   项目级 `.dsh/skills/dsh-tooling-conventions`，跨项目不生效；技能正文在上下文压缩后**不再注入**
   （只重发目录），导致长会话中被遗忘。
2. **审核姿态无声明**：当前会话为 `workspace-write + ask`，但 agent 对读/测试/工作区内小改也频繁
   以 `sandbox_permissions` 提权，把一次性人工批准当作常规路径。DSH 事实是：读不受批准门控、
   沙箱是物理边界、批准只有 one-shot 且无 allow-always（安装版
   `dsh-user-approval/README.md:165`）。"最小审核 + 说清边界"需要写成 agent 行为约定，而非
   伪造不存在的按路径规则。
3. **任务产物收尾弱**：ADR 0019 已规定 `tmp/` 随时可清、`scripts/` 只留必要面，但多次任务壳把
   "收尾清理 tmp"留作待办，复用脚本没有正当落点（放 `scripts/` 违反必要面、放 `tmp/` 会被
   整批清理且 gitignore）。需要明确"任务产物随任务清 + 通用工具脚本留 `tmp/tool/` 例外"。

## 决定

1. **稳定工具清单与选择约定全局化**：机器级 `~/.dsh/AGENTS.md` 放精简约定卡（每轮注入、压缩后
   重注），`~/.dsh/skills/dsh-tooling-conventions/SKILL.md` 放实测正本（跨项目默认加载）。约定卡
   只写"可用/不可用工具清单 + 选择判据 + 提权纪律"，不复制业务项目规则；项目级
   `.dsh/skills/dsh-tooling-conventions` 保留为本仓库落点，机器级与项目级内容一致时以机器级为
   默认、项目级补充本仓专用事实（Python 解释器路径、本地 UUID 约定）。
2. **抗遗忘靠层级而非靠记忆**：每轮必在上下文的是机器级 AGENTS 指令链；技能正文按需加载，压缩后
   可能消失。因此关键约定必须写入机器级 AGENTS.md（系统提示 persona 会被 preset 的
   `dsh-persona` 遮蔽，不用作承载面），技能只承载展开细节并被 AGENTS 约定卡指名触发。
3. **最小审核姿态**：保持会话沙箱 `workspace-write` + 批准 `ask`。读/检索/查看等非修改任务自动
   通过，不提权、不询问；工作区内代码改动默认与文档对齐 + 测试验证即可通过（框架性改动除外，
   仍按 ADR 0012 走评审）；工作区内 `docs/architecture/`、`docs/design/`、`docs/standards/`
   稳定文档修改需人类审核；工作区外任何文件修改需人类审核。凡需审核，必须在工具调用的
   `justification` 中用人类语言写明"要做什么 + 作用范围/边界围墙 + 为什么需要越界"，一次动作
   一次说明，不重复无谓询问。批准只有 one-shot，不寻求也不假称"问一次永久记住"。
4. **任务目标冻结与剧变更新**：todo 行的目标与成功标准写定不改（ADR 0023 已定），具体细节写进
   `plans/` 壳或设计文档。任务目标发生重大变化、原判据不再成立时，关闭原任务（按原判据对照结果
   写入 completed.md）并按新目标另立新任务行与新壳，不在原行上扩改判据或目标节。
5. **任务产物随任务清、通用工具脚本例外**：任务的备份、`tmp/` 中间产物、`logs/` 一次性日志在任务
   验收通过后清除（备份仍按 ADR 0019 只在回滚窗口存在）。可复用/常用的工具脚本允许保存在
   `<仓库根>/tmp/tool/`，属整目录可清区内的显式例外：目录由 `.gitignore` 例外条款纳入版本控制，
   仅收通用诊断/校验脚本，不收一次性脚本与输出；任务壳关闭前登记留下/清理判定。
6. **任务入口**：本决定由新任务 REQ-180 承接落地（目标冻结、可信工具正本、审核姿态约定卡、
   tmp/tool 例外），REQ-062 只按 S1 把本次经验写入收件箱待评审，不扩其范围。

## 后果

- **正面**：工具摩擦不再依赖单次会话记忆；跨项目新会话默认带上可信清单；审核次数与无谓提权下降；
  任务产物边界可机械判红/判绿。
- **代价**：机器级 AGENTS.md 是用户级文件，不在任何仓库版本控制内，升级/换机需重新安装约定卡；
  `tmp/tool/` 需要 `.gitignore` 例外条款与契约守护同步维护；预设 persona 遮蔽系统提示使全局
  persona 不可用，只能走 AGENTS 指令链。
- **中性**：DSH 无按路径批准与 allow-always；本决定以"约定 + 物理边界 + one-shot 说明"近似，
   不声称实现了 DSH 不存在的规则能力。

## 关联

- 补充：[ADR 0019](0019-runtime-artifact-placement-and-no-long-term-backups.md)（`tmp/` 与
  `scripts/` 必要面）、[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（目标/判据冻结）
- 标准：[任务生命周期](../../../standards/task-lifecycle.md)（范围冻结与剧变另立任务）、
  [临时目录与数据存储规范](../../../standards/storage-conventions.md)（`tmp/tool/` 例外与收尾清理）、
  [文档治理规范](../../../standards/doc-governance.md)（稳定文档审核边界）
- 决定载体：任务行 REQ-180 与承载壳
  [DSH 约定固化与审核姿态](../../../history/plans/2026-11/2026-11-25-dsh-conventions-and-approval-posture.md)
- 经验捕获：[AI Agent 知识收件箱](../../../plans/ai-agent-knowledge-inbox.md)（REQ-062，S1 待评审条目）
- 机器级落点：`~/.dsh/AGENTS.md`、`~/.dsh/skills/dsh-tooling-conventions/SKILL.md`（不在仓库内）
- 安装版事实源（本机）：`D:\software\DeepSeek Harness\resources\app.asar\dsh\node_modules\@deepseek-ai\`
  下 `dsh-agent-instructions/README.md`、`dsh-user-approval/README.md`、
  `dsh-skill-filesystem` 技能发现规则、`dsh-system-prompt` 配置目录。
- 守护：`tests/contract/test_storage_conventions_governance.py`（`tmp/tool/` 例外不破坏备份位退役）、
  `tests/contract/test_tracker_governance.py` 与 `test_plan_governance.py`（任务行/壳治理不漂移）
