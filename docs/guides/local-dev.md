# 本地开发环境

状态：Current
最后更新：2026-11-30

> 本轮同步（2026-11-30）：修正 shell 完整性级别为「随会话策略变化」并接入「被拒→报原文→单次提权」硬触发链；
> 辨析 `browser-cdp` 技能与 `dsh-cdp` 插件；其余机器事实（UUID/版本/路径/端口）未变。

## 目的与边界

本文档标注 QED-Engine 项目本地开发环境的机器标识、依赖版本和构建约定，供开发者快速确认环境一致性。
本文档仅在 UUID 为 `2C6ECD2C-BBEE-11ED-8A95-F0D4154ABBA8` 的机器上生效；其他环境需复制并修改。

本文档是**环境事实的唯一维护位置**（机器标识、版本、路径、端口与端侧工具约束）；通用构建、
门禁和启动命令的唯一维护位置是[开发指南](development.md)「环境速查与命令矩阵」。端侧实测所需的
少量诊断命令随对应事实保留在本节。

## 机器标识

| 项目 | 值 |
|------|-----|
| UUID | `2C6ECD2C-BBEE-11ED-8A95-F0D4154ABBA8` |
| 主机名 | `wenfu` |

## Git 配置

| 项目 | 值 |
|------|-----|
| 版本 | `git version 2.41.0.windows.1` |
| 用户名 | `swfswf1234` |
| 邮箱 | `812146364@qq.com` |

## Python 环境

| 项目 | 值 |
|------|-----|
| Conda 环境 | `QED_env` |
| 环境路径 | `D:\software\anaconda3\envs\QED_env` |
| Python 版本 | `3.12.0`（`pyproject.toml requires-python = ">=3.12"`） |

激活：`conda activate QED_env`（命令矩阵见[开发指南](development.md)）。

## 前端环境

| 项目 | 值 |
|------|-----|
| Node.js | `v24.16.0` |
| npm | `11.13.0` |

## 代码改动后必做

**每次前端代码改动后必须重建 `dist/`，否则 8903 提供的仍是旧产物、浏览器看不到变化；每次
后端代码改动后必须跑全量测试。** 8903 服务从 `web-ui/dist/` 静态文件提供前端，不是 Vite dev
server——跳过构建 = 改动不生效。前端改动也可经生命周期脚本一步完成（构建 + 后台启动），完整
流程见[操作指南](operations.md)冷启动标准流程。

具体命令见[开发指南](development.md)「环境速查与命令矩阵」。

## 构建与验收

前端验收 = 构建（tsc + vite）成功 + 测试（vitest）全绿；后端验收 = `pytest tests` + `ruff`
全绿。命令见[开发指南](development.md)「环境速查与命令矩阵」，分层与门禁规则见
[测试架构与门禁](../standards/testing.md)。

### 服务端口速查

| 服务 | 端口 |
|------|------|
| QED-Engine 前端 | 8903 |
| QED-Engine 后端 | 8900 |
| Axiom-Flow | 8902 |
| QED-Tracker | 8901 |

## 常见环境坑

以下为本机环境类陷阱（原 `guides/development.md`「已知坑清单」分流而来）：

1. **`conda run` 不支持多行 `python -c`**（报 `AssertionError: newlines not implemented`）：
   需要多行脚本时先写入当前端可写的临时文件，再用固定解释器执行；临时路径不写入本规范。
2. **`ModuleNotFoundError: fastapi/uvicorn`**：忘加 `conda run -n QED_env` 前缀或未激活环境；
   排查表见[操作指南](operations.md)故障排查节。
3. **PowerShell 无 Unix 工具**（`tail`/`grep`/`head` 不存在）：管道截断用 PowerShell 原生方式
   或直接依赖工具自身输出控制。
4. **`conda run`（23.3.1）输出缓冲 + 崩溃报错**（2026-09-04 实测）：子进程全部 stdout/stderr
   被缓冲到退出才一次性吐出——长命令期间控制台长时间无输出，像卡死；且子进程退出后 conda
   自身可能崩溃打印 "An unexpected error has occurred" 错误报告（不影响已完成的子进程结果）。
   需要实时输出时改用 `conda run --no-capture-output` 或直接调用解释器全路径
   `D:\software\anaconda3\envs\QED_env\python.exe`。

## Agent 工具层（Qoder 端）

| 项目 | 事实 |
| --- | --- |
| 技能正本 | `.qoder/skills/` 是本仓库 Qoder 端治理技能的唯一样本来源；端专有工具名不得进入技能正文 |
| 浏览器验证 | 8903 真实浏览器步骤统一见[开发指南](development.md)「Qoder 浏览器验证」；技能只保留触发与判据指针 |
| 权限边界 | 文档写入、文件移动/删除与 git 写操作按根 `AGENTS.md` 的审核边界逐次确认 |

## Agent 工具层（DSH 端）

本机同时使用 Qoder 与 DeepSeek Harness（DSH）。两端的技能正本不同，工具层约束也不同，
2026-11-21 实测记录如下；DSH 事实独立保留，不因 Qoder 端整理而删除。

### shell 写入权限的真实边界

**改仓库文件一律优先宿主 `read`/`write`/`edit`/`glob`/`grep`**——它们不经 shell 令牌，
有字面量定位与 diff 可审的优点，与完整性级别无关。

shell 的完整性级别**随会话策略变化，不是固定事实**：Low 会话（`S-1-16-4096`）下既有目录
（`.qoder/`、`tmp/`、`docs/`、`web-ui/`、`scripts/`、`logs/`）为 Medium 标签，shell 写入报
`Access is denied`；danger-full-access 会话实测为 Medium（`S-1-16-8192`），可直接 `Remove-Item`。
**先用 `whoami /groups` 现查，不按记忆假设**（2026-11-22 实测修正，旧版「固定 Low」口径已作废）。

**判据：被拒 = 如实报告原文 → 单次提权或交回用户，中间不插其他动作；禁止先跑 ACL 技能**
（ACL 只解决权限标签/ACL 配置问题；策略性沙箱拒绝不是 ACL 问题）。不做「先试一次看能否过」的探测，
同一操作失败两次即停。判据正文以技能 `dsh-tooling-conventions` 第 4 节为准；需要 shell 落盘时
用 `%TEMP%`（实测可写），不要用 `tmp/`。

### 备份类写入的既定通路（2026-11-29 W39.6A 实测确立）

`dataset/**`（含 `dataset/backups/`）被权限层与项目规则双重拦截，这是**策略性沙箱拒绝，不是 ACL
问题**。停机备份等确需写入 dataset 的操作，既定通路是**单次 `danger-full-access` 提权**执行备份
命令（`justification` 写明做什么 + 边界 + 为什么必须越界），**不走 ACL 推导**——2026-11-29 实测
ACL 技能修复后 `WinError 5` 依旧复现，白耗两轮往返；该判据已并入上方「被拒 → 报原文 → 单次提权」
硬触发链，技能 `dsh-tooling-conventions` 第 4 节为正文。

### shell 与解释器事实

| 项目 | 事实 |
|------|------|
| `pwsh` 实际版本 | PowerShell **5.1.26100**（非 7）：无 `-SkipHttpErrorCheck`；`Start-Process -ArgumentList` 报 Access denied；`ConvertTo-Json` 中文正常 |
| `pwsh` 性能 | 启动与执行在本机明显偏慢，**实际配置导向：命令一律 `cmd /c`，pwsh 仅在宿主工具链强制要求时使用** |
| `curl` | `C:\windows\system32\curl.exe` 可用 |
| 裸 `python` | **3.10.9**，无 `tomllib`（会伪装成项目故障） |
| 固定解释器 | `D:\software\anaconda3\envs\QED_env\python.exe`（3.12.0，pytest 9.0.3 / ruff 0.16.1） |
| Python 中文输出 | 未设 `PYTHONUTF8=1` 时按 **gbk** 编码，显示乱码；一律前置 `set PYTHONUTF8=1&&` |
| `findstr` | 对 UTF-8 中文**返回空**（会假报「没有这段」）；搜内容用宿主 `grep`（ripgrep 15.1.0） |

### DSH 技能正本

`.dsh/skills/<name>/SKILL.md` 是 DSH 端技能的**唯一正本**，随仓库版本控制入库（`.gitignore`
以 `/.dsh/*` + `!.dsh/skills/` 只保留技能目录、忽略其余缓存）；原 `.qoder/skills/dsh/` 镜像
通道与 `scripts/sync_dsh_skills.py` 已取消，`.qoder/skills/` 只服务 Qoder 端。

DSH 扫描优先级（官方 skills 子系统文档，按 rank 升序，rank 小者胜同名冲突）：
100 `<项目根>/.dsh/skills`（本仓正本）→ 200 `<项目根>/.agents/skills` → 300 自定义目录 →
400 `~/.dsh/skills` → 500 `~/.agents/skills` → 600 打包内置。项目根取最近的含 `.git` 祖先。
`.qoder/skills/` **不是** DSH 的扫描根。目录被 chokidar watch，新增/改名/删除会热更新到
下一次模型请求，无需重启会话；模型自身的 `write`/`edit` 命中技能目录时同步失效缓存。

校验命令（只校验正本自身，不做镜像比对；退出码 1 表示存在无效技能）：

```powershell
conda run -n QED_env python scripts\check_dsh_skills.py
```

**frontmatter 陷阱**：`description` 中含 `: `（冒号+空格）时必须加双引号，否则 YAML 解析失败，
该技能被 DSH **静默丢弃**——不报错，只是目录里没有它。校验脚本会拦截这种无效条目。

### 浏览器控制（2026-11-22 实测）

> 名称辨析：下表是 **profile 中已安装的浏览器插件**（2026-11-22 实测）；当前技能目录中的
> `browser-cdp` 是**技能名**（提供本 CDP 路线的操作手法），不是第四套插件。插件清单与路由以
> 实测为准，技能名变化不改下表的插件事实。

本机 profile 装有三套浏览器插件，路线与代价不同，**默认走 `dsh-cdp`**：

| 插件 | 机制 | 新增工具 schema | 对会话的副作用 |
|------|------|---|---|
| `dsh-cdp`（默认） | 宿主常驻一条 CDP WebSocket，挂本机回环路由 `/api/dsh-cdp` | **0**（用已有 shell 调） | 不污染会话 |
| `dsh-browser-agent` | 浏览器扩展 + token WebSocket（`/ext/bridge`） | 30+ 个 `browser_*` | **任何 `browser_*` 结果（含失败）都会污染会话**，写入/联网/委派工具关闭，直到面板 Clear |
| `dsh-browser-control` | CDP + `drive.mjs` 脚本 | 6 个 `browser_*` | 无点击/填表（路线图未实现） |

**让浏览器可被连接**：Chrome/Edge 136+ 禁止对**默认配置目录**开调试端口。可行命令（独立 profile，
无日常登录态）：

```cmd
chrome.exe --remote-debugging-port=9222 --user-data-dir="%TEMP%\cdp-profile"
curl http://127.0.0.1:9222/json/version      :: 返回含 webSocketDebuggerUrl 的 JSON 即成功
```

三个已在实机验证、容易误判的坑：

1. **`chrome://inspect` 不是开调试端口的入口**。该页面是**客户端**：`Target discovery settings`
   里的 `localhost:9222` 是它去连的目标列表，`Port forwarding` 只做转发。打开它不会让浏览器
   监听任何端口，关闭它也不会造成任何状态损失。
2. **`browsers` 命令的 `listening` 字段对「自定义 profile + 显式端口」恒为 `false`**——它只读默认
   配置目录下的 `DevToolsActivePort` 文件，而浏览器用显式非零 `--remote-debugging-port` 启动时
   **故意不写**该文件。判据只有一条：`connect` 是否 `connected:true`（TCP 可连 + WS 握手成功）。
3. **显式端口启动免授权弹窗**（实测 `awaitingApprovalHint: null`）；只有走浏览器自带远程调试
   授权流程时才可能出现 `awaiting-approval`——此时让用户点 Allow 后**重试一次**，不要循环重试。

调用约定：`POST http://127.0.0.1:<DSH_WEB_URL 端口>/api/dsh-cdp?cmd=<命令>`，body 为 `{}` 或参数
JSON；命令有 `status`/`browsers`/`connect`/`tabs`/`open`/`goto`/`eval`/`snapshot`/`click`/`type`/
`shot`/`assert`/`close`。**未自己 `open` 的标签页视为只读**：可 `tabs`/`snapshot`/`shot`，但
`goto`/`click`/`type`/`close` 只能针对自己 `open` 出来的 id，用完即关。

## 变更与取代

环境变更时更新本文档对应字段；机器迁移时复制本文档并修改 UUID 和主机名。
