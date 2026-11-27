# QED-Engine 前端架构（8903）

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-27
确认状态：暂定
关联代码：`web-ui/`（React 19 + TypeScript + Vite）、`web-ui/dist/`（构建产物）、`scripts/serve_web.py`（8903 静态托管）、`web-ui/.env.production`（API 基址）；模块清单见 [code-map.md](code-map.md)
关联测试：`tests/test_web.py`、`web-ui/src/**/*.test.ts`、`web-ui/src/**/*.test.tsx`
关联 ADR：[ADR 0002](../history/adr/v0.1/0002-frontend-and-port-centralization.md)（端口规划）、[ADR 0007](../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（前端唯一入口 8900）、[ADR 0008](../history/adr/v0.1/0008-frontend-react-refactor.md)（React 前端独立演进）、[ADR 0014](../adr/0014-parsing-ownership-and-model-boundary.md)（解析能力归属）、[ADR 0030](../adr/0030-kp-book-and-course-planes.md)（学习与探索读面）

## 定位与边界

8903 是 QED-Engine 的单页应用（SPA），当前范围包括建设中的学习中心与管理后台。学习中心提供
知识探索、课程书架、课程学习工作台与课后练习；管理后台提供控制台、仪表盘、文档下载管理、
文档解析管理、知识点梳理与模型调用记录。

QED-Engine 根仓库负责总体设计、任务编排、跨仓契约、联调与验收，并拥有 `web-ui/` 的前端
代码、构建与门禁；前端不接管 QED-Tracker、Axiom-Flow 或后端的实现。浏览器唯一业务入口是 8900：
所有业务请求、服务状态、模型状态与文件访问都经 8900，不直连 8901、8902 或 MySQL。8903 自身
不提供业务 API，只提供静态资源与独立健康探测。

## 运行时结构

### 构建与托管

开发态由 Vite 提供页面与热更新，`/api/v1` 代理到 8900。生产态执行 Vite 构建，产物落在
`web-ui/dist/`，由 `scripts/serve_web.py` 托管到 8903。静态响应设置 `Cache-Control: no-store`，
改版后普通刷新即可取得新资源；托管服务额外提供 `/api/v1/health`，不代理业务端点。

统一 API 基址由 `VITE_API_BASE` 注入，缺省为 `/api/v1`；生产配置指向本机 8900。浏览器不读取
子项目地址或数据库凭据。

### 应用装配

`main.tsx` 以 StrictMode、AntD ConfigProvider 与 AntApp 装配全局主题和消息容器；`App.tsx` 在
HashRouter 外层设置 ErrorBoundary。路由负责页面级布局与挂载，管理页共享 AdminLayout。

| 路由 | 页面 | 当前职责 |
| --- | --- | --- |
| `#/` | Home | 学习中心入口与使用帮助 |
| `#/knowledge` | Knowledge | 领域到课程的知识探索与课程脉络展示 |
| `#/learn` | LearnShelf | 服务端同步后的课程书架与教材入口 |
| `#/learn/c/:courseId` | LearnWorkbench | 目录、正文、学习记录与按需交流内容 |
| `#/practice` | Practice | 领域级单题流、按需题解与作答 |
| `#/admin` | Console | 服务、数据库、GPU 与模型状态及控制 |
| `#/admin/dashboard` | Dashboard | 服务、下载与解析进度汇总 |
| `#/admin/downloads` | Downloads | 目录树、书籍、教程与任务管理 |
| `#/admin/parsing` | Parsing | 书目、解析进度、原页与块级对照编辑 |
| `#/admin/kp-review` | KpReview | 知识点梳理与复核 |
| `#/admin/llm-calls` | LlmCalls | 模型调用记录检索与诊断 |

### 独立运行与降级

8901/8902 离线时，依赖它们的页面分区显示离线或错误状态，已缓存内容与无关分区继续可用；
8900 离线时显示全局错误横幅，管理页保留可见的本地兜底状态。任何单区失败不得升级为整页白屏。

## 程序设计架构

### 组件与模块组织

- `pages/`：按用户任务组织页面，持有页面布局与流程组合。
- `components/`：通用组件、学习/练习组件、解析对照组件与后台组件；跨页复用不反向依赖页面。
- `api/`：按业务域封装的 API 函数，统一经 `api/client.ts` 发请求。
- `stores/`：Zustand 模块级单例，承载跨页或长生命周期状态。
- `theme.ts`：AntD 设计令牌与共享页头动作样式；视觉与文案正本见
  [frontend-overview.md](../design/frontend/frontend-overview.md)。

技术栈为 React 19、TypeScript、Vite、React Router HashRouter、AntD 5、Zustand、ECharts 与
KaTeX。图表与公式按功能引入，不把渲染库作为状态或 API 层。

### 状态所有权

| 状态类型 | 承载位置 | 示例 |
| --- | --- | --- |
| 跨页长生命周期状态 | Zustand store | 服务/资源状态、下载树、解析快照、星图、学习工作台、模型调用 |
| 页面临时交互 | `useState` 等局部状态 | 当前题目、位次、弹窗开关、题解展开 |
| 可分享选择 | URL query | 领域、课程、教材 |
| 界面偏好与恢复快照 | localStorage | 树宽、排版偏好、探索会话恢复快照；仅作可重建缓存，不成为业务正本 |

状态写入后以服务端结果为准。练习与学习写入不采用乐观更新；同一操作通过独立 pending 状态
防止重复提交，长任务以轮询或状态快照收敛。

### 请求与数据流

统一数据流为 **页面触发 → API 模块 → `api/client.ts` → 8900 → 页面/store 更新**。客户端拼接
`API_BASE` 与业务路径，以 AbortController 同时支持超时和调用方取消；网络失败、超时与 HTTP
错误统一映射为 ApiError，409/422/503 使用统一文案。页面不直接解释原始 fetch 异常。

学习与练习的课程、知识点、计划、判分和进度均由 8900 裁定。前端不选题源、不判分、不回写
服务端进度；星图与课程读取使用 8900 返回的对应平面，不在浏览器重建知识结构。

### 加载、空态、错误与缓冲

- 管理后台按服务、基础设施与资源分区加载；单请求失败只降级对应卡片或面板。
- 学习正文分批读取，滚动接近底部时续取，窄屏用 Drawer 收纳目录与批注。
- 练习同步、加载与空结果分别建模；在途状态显示 Spin，不渲染为“暂无内容”。
- 根级与弹窗级 ErrorBoundary 提供异常兜底；真实失败使用 Alert/Result，真实空结果使用空态。
- 仪表盘、解析资源与模型槽位按各自节奏轮询；失败由所属分区承接，不无限叠加请求。

### 响应式与设计系统

学习工作台按视口宽度使用三栏、目录加正文、单栏三档；组件通过布局与 Drawer 适配窄屏，
不改变业务状态所有权。AntD token 统一颜色、字体、圆角与对比度，共享组件承载状态点、卡片、
筛选器、空态与离线态，避免页面各自复制视觉规则。

## 数据与资源边界

浏览器不拥有业务正本，也不是数据库或文件正本；localStorage 只保存界面偏好与可重建的会话
恢复快照。数据设计、API 契约、模块映射与服务拓扑分别以
[database-design.md](database-design.md)、[api-contracts.md](api-contracts.md)、
[code-map.md](code-map.md)、[four-service-architecture.md](four-service-architecture.md) 为正本。

| 资源 | 生产者与所有者 | 前端访问路径 |
| --- | --- | --- |
| 共享 `qed_*` | 对应业务生产者；跨项目共享 | 仅经 8900 API，不直连 MySQL |
| 根私有 `qe_*` | 8900 学习与练习服务 | 仅经 8900 API，不在浏览器持久化业务事实 |
| QED-Tracker `qt_*` | QED-Tracker | 仅经 8900 适配，不直连 8901 或数据库 |
| Axiom-Flow `af_*` | Axiom-Flow | 仅经 8900 适配，不直连 8902 或数据库 |
| `dataset/raw/`、`dataset/parsed/` | Tracker 与 AF 各自拥有 | 仅经 8900 的授权文件/图片端点，不访问文件系统 |
| `web-ui/dist/` | 前端构建产物 | 8903 静态托管 |
| 模型与数据库密钥 | 部署者与 8900 运行时 | 前端只读布尔状态，不获取、不存储密钥 |

向量数据库与 RAG 是后续能力，当前前端不包含其存储、检索或问答链路。

## 验证与维护

### 自动门禁

在 `web-ui/` 执行：

```bash
npm run build
npm test
npx tsc -b
```

在根仓库执行静态托管与契约检查：

```bash
conda run -n QED_env python -m pytest tests/test_web.py -q
conda run -n QED_env python -m pytest tests/contract -q
```

默认单元测试使用 mock 或注入 transport，不访问公网、不要求 API key、不调用外部模型、不写
运行数据库或 `dataset/`。构建、单测与类型检查不能替代真实浏览器验收。

### 浏览器验收要求

- 从 8903 逐一打开当前路由，验证页面语义、空态、错误态、加载态与窄屏布局。
- 检查浏览器 Network：业务请求只指向 8900；不得直连 8901/8902/MySQL，不得出现密钥响应。
- 验证服务启停、模型操作、数据库探测、下载树、解析对照与模型调用记录的真实反馈。
- 验证 8901/8902 离线时的分区降级，以及 8900 离线时的错误横幅与本地兜底。
- 验证学习正文滚动续取、练习在途态与单题流、URL 深链和可分享选择。
- 验证根级与弹窗级渲染异常兜底，失败区可重试且不拖垮无关分区。

### 维护约束

路由、状态与新端点变更须同步 API 封装、测试、[code-map.md](code-map.md) 和
[api-contracts.md](api-contracts.md)。界面细节遵循
[frontend-overview.md](../design/frontend/frontend-overview.md)，跨仓职责遵循
[four-service-architecture.md](four-service-architecture.md)；前端门禁与浏览器证据在各自任务
承载面记录，不在架构文档声称已通过。
