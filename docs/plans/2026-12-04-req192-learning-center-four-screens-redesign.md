# REQ-192 学习中心四面按原型统一重做（设计系统 + 首页 → 书架 / 工作台 / 练习）

状态：In Progress
任务类型：B
最后更新：2026-12-04
关联 ADR：ADR 0007、ADR 0027、ADR 0030、ADR 0039
关联设计：docs/design/frontend/frontend-overview.md、docs/design/frontend/learning-course-ui.md、docs/design/frontend/learning-practice-ui.md、docs/design/frontend/knowledge-point-exploration-ui.md
关联 Tracker：`docs/trackers/todo.md` REQ-192
归档判定：Retain
父计划：[2026-11-25-v11-frontend-ui-round.md](2026-11-25-v11-frontend-ui-round.md)
姊妹壳：[2026-12-04-req192-knowledge-graph-prototype-implement.md](2026-12-04-req192-knowledge-graph-prototype-implement.md)（知识探索一面，本壳承接四面统一）

## 目标与成功标准

目标：把学习中心四面（首页、知识探索、课程学习·书架、课程学习·工作台、课后练习）
统一到原型 `web-ui/prototype/ui-round/index-v2.html` 的莱茵生命视觉语言，
做到美观大气、动作流畅、流程清晰；抽出全站设计 token，结束两种视觉语言并存的现状。

验收判据正本见 [todo.md](../trackers/todo.md) 的 REQ-192 行；本壳不复制 S 条目。

## 用户裁决（2026-12-04，写定不改）

| 项 | 裁决 |
| --- | --- |
| 范围 | 学习中心四面 + 统一主题层；后台管理面本轮不动，只保证不被新主题弄坏 |
| 方式 | 保留业务逻辑（store / api 契约 / 路由 / 测试判据），重写表现层（JSX 结构 + 样式） |
| 顺序 | 先出设计系统 + 首页，用户确认视觉方向后再批量推到其余三面 |
| 起因 | 用户指出「你只做了知识探索的部分前端和 UI 工作，和我的预期不符」——四面须统一到原型 |

## 范围与非目标

- 范围：`web-ui/src/` 的设计 token 层、首页、书架、工作台、课后练习、知识探索（已做，需并入 token）。
- 非目标：
  - 后台管理面（控制台 / 仪表盘 / 文档下载 / 解析 / 知识点梳理 / 模型调用）本轮不改版式。
  - 后端契约不动：只改前端表现层。
  - **星图是最高目标，本轮不做**（用户裁决：先按图谱/树状态实现，须在设计档标注）。
  - 不引入新 UI 框架依赖（用户裁决：保留业务逻辑重写表现层）。

## 前置条件

- 原型 `index-v2.html` 已确认（2026-12-04）。
- 用户授权修改 `web-ui/src/`（2026-12-04）。
- 知识探索一面已按原型实现（姊妹壳），本壳把它并入统一 token。

## 视觉口径（原型确认值）

| token | 值 | 用途 |
| --- | --- | --- |
| 纸底 | `#f2f1ec` / 浅 `#faf9f6` / 深 `#e9e7e0` | 页面底、卡面、禁用卡 |
| 墨黑 | `#141414` / `#3a3a3a` / `#8a877e` | 主字 / 次字 / 弱字 |
| 细线 | `#dddad0` | 分隔线、卡边 |
| 信号橙 | `#e8711f` | 卡住 / 空档 / 当前焦点 |
| 荧光绿 | `#b8d43c` | 通过 / 已整理 |
| 等宽 | JetBrains Mono → SFMono → Consolas | 编号、微文案、面包屑 |
| 网格 | 24px 细网格（透明度 3.5%） | 纸底纹理 |
| 版式 | 左竖栏 lockup + 黑反白标签卡 + 大留白 | 莱茵生命式 |

动效口径：切换 160–220ms ease；入场自下而上 6px 淡入；不给无意义动效；
`prefers-reduced-motion` 下全部关闭。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 抽出设计 token 层 `web-ui/src/design/tokens.ts` + `tokens.css`，全站共用 | 未开始 |
| W2 | 首页按原型重做：左竖栏 lockup + hero + 三入口卡 + 网格纸底 | 未开始 |
| W3 | **视觉方向验收门**：首页真机截图交用户确认，确认后才推其余三面 | 未开始 |
| W4 | 书架按原型重做：阶段分组 + 灰卡（`stage none/curating` 禁用、无进度条）+ 上次研读位置 | 未开始 |
| W5 | 工作台按原型重做：四栏（导轨 / 两级目录 / 正文 / 批注）+ 底部居中三按钮 + 批注四段 | 未开始 |
| W6 | 课后练习按原型重做：浅色纸卡 + 一屏一题 + 同屏内联解答 + 三态（在途 / 正常 / 系统异常） | 未开始 |
| W7 | 知识探索并入 token 层（样式从 `knowledge.css` 迁到共用 token） | 未开始 |
| W8 | 全站动效：切面过渡、入场、悬停反馈；`prefers-reduced-motion` 关闭 | 未开始 |
| W9 | 门禁：vitest / `tsc -b` / build / `tests/test_web.py` | 未开始 |
| W10 | 真机验证四面核心路径与边界状态 | 未开始 |
| W11 | 收口时改设计档（`frontend-overview.md` 等）并标注「星图为最高目标、本轮按图谱实现」 | 未开始 |

## 过程与证据

- **2026-12-04 用户指出预期不符**：只做了知识探索一面；要求整个主界面优化到原型模样，
  目标是美观大气、动作流畅、流程清晰，参照优秀前端项目重新设计，保留有用部分。
- **2026-12-04 三项裁决**：范围＝四面 + 统一主题层；方式＝保留业务逻辑重写表现层；
  顺序＝先出设计系统 + 首页，确认后再推其余三面。
- **2026-12-04 课程层真实数据与原型不符（姊妹壳已收尾）**：8900 返回 95 个 outline
  （9 章 depth=1 + 86 节 depth=2）、1 个 point，全部无 `meta.unit_id`；原型是 12 章（U1–U12）+ 102 知识点。
  用户裁决：按真实两级目录实现——9 章横排成链、节收在章内、按 `order_hint` 排序。
  `courseChainLayout` 已按此重写，20 项测试全绿；章号有 `unit_id` 时优先取之，否则取 `order_hint`，
  两类序号空间不交叉比较。
- **2026-12-04 门禁环境**：vitest 在 workspace-write 沙箱下因 vite 加载配置需 spawn 子进程报 EPERM，
  须在 danger-full-access 下运行（`node node_modules/vitest/vitest.mjs run`；vitest 4 无 `--reporter=basic`）。
- **2026-12-04 实施完成（W1–W10）**：
  - W1：`web-ui/src/design/tokens.css`（暖白 token + 细网格 + 页头 + 通用图元 + 动效，
    `prefers-reduced-motion` 全关）；新增 `QedHeader.tsx` 四面共用统一页头。
  - W2/W3：首页按原型重做（左竖栏 lockup + hero + 三入口卡），真机截图经用户确认视觉方向。
  - W4：书架按原型重做（标题行 / 领域段选 / 教材卡网格 / 灰卡禁用态），14 项测试全绿。
  - W5：工作台按原型重做（四区 / 两级目录 / 正文流 / 批注四段 / 底部居中三枚），36 项测试全绿。
  - W6：课后练习按原型重做（浅色纸卡 / 一屏一题 / 同屏内联解答），20 项测试全绿。
  - W7：知识探索页头换 QedHeader（⊕ 字形），`knowledge.css` 局部变量全部改指统一 token，24 项测试全绿。
  - 使用手册：知识探索册整册按图谱版式重写（横向深度 / 方向泳道 / 直角连线 / 悬停卡 /
    章链点开展开），删净旧星图话术；总册与课程学习册同步对齐四区口径；17 项测试全绿。
  - 修订过程中修复一个真实缺陷：`AdminEntryButton` 原写死白字白边（为蓝页头设计），
    在暖白页头下不可见；改为继承主题并加测试守护。
  - 门禁输出（2026-12-04）：`vitest` 72 文件 / 1296 测试全绿；`tsc -b` exit 0；
    `vite build` 成功；`pytest tests/test_web.py` 16 passed。
  - 真机：四面均确认 `.qed-header` 统一页头、无旧 `.ant-layout-header`、`.qed-paper` 纸底；
    图谱 4 泳道 / 12 课程 / 12 连线；章节链 9 章；工作台四区。构建后强制刷新（缓存破坏参数）可见新产物。
- **2026-12-04 待办（W11）已执行**：设计档大改经用户确认后完成——
  `docs/design/frontend/knowledge-point-exploration-ui.md` 整篇按横向图谱 + 章节链 + 暖白纸底
  重写（森林星图/暗色星空/ECharts 旧口径全删），开篇标注「星图为最高目标，本轮以图谱／树状态
  先行实现」；`docs/design/frontend/frontend-overview.md` 同步撤销「暗色星图唯一例外」、改四面
  共享 token 与统一页头口径；后端管理面按用户裁决留待后续。
  门禁：`test_design_documents.py` + `test_web.py` 共 18 项全绿；四面相关单测全绿。
  全量 vitest 偶发的 Console/KpReview/Parsing 5000ms 超时经单跑 152 项全绿证实为并发环境抖动，
  与本轮改动无关。
- **2026-12-04 阶段性完成**：学习中心四面 + 手册 + 设计档收口；后台管理面本轮不动，后续另立任务。

## 验证与验收

- 每一面改完即跑该面测试；全量 vitest 须全绿。
- 门禁：`tsc -b` exit 0、build 成功、`tests/test_web.py` 通过。
- 真机：四面核心路径 + 边界状态（空态、降级、加载中、禁用卡、练习三态）。
- W3 视觉验收门：首页截图经用户确认后才进入 W4–W6。
- 请求全部经 8900；构建通过不等于核心路径已真机验收。

## 回滚

按文件独立回滚；设计 token 层新增，不影响既有样式（首页/书架/工作台/练习的原样式在
各自文件内，改写前保留在 git 历史）。文档回滚须先获用户授权。

## 关闭与归档

本壳工作项全部达成且用户确认四面真机验收后，按 Achieved 关闭；壳 Retain 归档。
REQ-192 整行的 S 条目不随本壳提前收口。
