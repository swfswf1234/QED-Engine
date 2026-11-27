# 架构文档索引

状态：Current
最后更新：2026-11-27

本目录只放**确定文档**（[ADR 0010](../history/adr/v0.1/0010-documentation-versioning.md)，[文档治理规范](../standards/doc-governance.md)）：总体架构、
每个服务的服务架构文档、固定 API 接口文档、数据库设计文档与代码映射表。实时状态快照
[项目状态快照](../trackers/project-status.md) 移入 `trackers/`；设计契约见 `../design/`；
版本末期本目录文档随版本更新、前版本进 `history/`。

## 当前文档

| 文档 | 设计状态 | 实现状态 | 内容 |
| --- | --- | --- | --- |
| [三项目四服务总体架构](four-service-architecture.md) | Accepted | In Progress | 三项目四服务总览、端口、三中心形态、独立性铁律、改动归属判定表与跨服务交互拓扑（服务间联系与交互由此确定） |
| [QED-Engine 前端架构](frontend-architecture.md) | Accepted | Implemented | 8903 前端：web-ui/React 组织、信息架构（hash 路由）、唯一入口 8900 与独立性 |
| [QED-Engine 后端架构](backend-architecture.md) | Accepted | Implemented | 8900 后端：三域组织（控制域 / 数据域·Tracker / 数据域·Axiom）、分层与生命周期脚本 |
| [8900 API 接口文档](api-contracts.md) | Accepted | Implemented | 8900 固定 API 契约（按 QED-Tracker 范本逐端点展开）：服务管理 / 配置语义 / 数据透传·Tracker / 数据透传·Axiom / 监控诊断与 LLM 网关 + 统一错误码表；前端无 API 声明 |
| [数据库总设计（三项目共享 `qed` 库）](database-design.md) | Accepted | In Progress | 全库 16 表唯一列级设计正本：前言与 12 条规则、全库总览、访问拓扑与关系/读写/角色视图、16 表逐列定义与建表语句、表族实施与同步契约、变更与运维、守护与验证；子项目数据库文档只承载建表面说明与实现镜像 |
| [代码与设计映射表](code-map.md) | Accepted | Implemented | 受管代码、DesignRef 与测试的双向映射唯一事实源 |

> Axiom-Flow、QED-Tracker 的服务架构与 API 以各自仓库 `docs/architecture/` 为准；数据库列级设计统一以本篇 `database-design.md` 为正本，子项目数据库文档只说明实施与迁移。
