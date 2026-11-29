# 架构文档索引

本目录承载三项目四服务的总体架构、各服务架构、API 契约、数据库设计与代码映射。
设计契约见 `../design/`；工程规范见 `../standards/`；项目状态与任务过程由
`../trackers/` 与 `../plans/` 承载。

## 文档导航

| 文档 | 内容 |
| --- | --- |
| [三项目四服务总体架构](four-service-architecture.md) | 三项目四服务总览、端口、三中心形态、独立性铁律、改动归属与跨服务交互拓扑 |
| [QED-Engine 前端架构](frontend-architecture.md) | 8903 前端的 React 组织、hash 路由、8900 唯一入口与独立性 |
| [QED-Engine 后端架构](backend-architecture.md) | 8900 后端的三域组织、分层、服务生命周期与数据访问边界 |
| [8900 API 接口文档](api-contracts.md) | 8900 端点契约、统一错误码与前端无业务 API 声明 |
| [数据库总设计](database-design.md) | 三项目共享 `qed` 库的 16 表设计、访问边界、DDL 与守护契约 |
| [代码与设计映射表](code-map.md) | 受管代码、DesignRef 与测试的双向映射 |

> Axiom-Flow、QED-Tracker 的服务架构与 API 以各自仓库 `docs/architecture/` 为准；
> 数据库列级设计以本篇 `database-design.md` 为正本，子项目数据库文档说明实施与镜像。
