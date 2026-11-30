# API 接口文档对齐与优化（req046-api-documentation-alignment）
<!-- HIST-SUMMARY
任务ID：REQ-046
主题：API 接口文档对齐与优化
结论：Achieved
关闭日期：2026-12-01
承接文档：api-contracts.md
-->

状态：Completed
关闭结果：Achieved
任务类型：A
最后更新：2026-12-01
关联 ADR：ADR 0007、0014、0032、0036、0042
关联设计：docs/architecture/api-contracts.md、docs/architecture/frontend-architecture.md、docs/design/cross-project-contracts.md、docs/design/service-hosting.md、docs/design/llm-gateway.md
关联 Tracker：`docs/trackers/completed.md` REQ-046（父任务：REQ-050）
归档判定：Retain

## 目标与成功标准

目标：以 8900 实际路由和前端消费为依据，完成一次有边界的 API 文档审查与对齐，使接口说明准确、可检索、可维护，并明确文档与实现不一致项的处置去向。

验收判据正本见 [completed.md](../../../trackers/completed.md) 的 REQ-046 行（关闭后 S 条目随行承接）；本壳不复制 S 条目。

## 范围与非目标

- 范围：8900 对外 API 的目录、方法、路径、请求与响应形状、错误语义、状态码、示例、认证与密钥边界、前端调用入口和跨服务契约指针。
- 只处理 QED-Engine 端文档与契约；QED-Tracker／Axiom-Flow 的接口正文由对应仓库维护，根侧只保留消费契约与引用。
- 发现的行为缺陷登记为修复任务或移交，不在文档任务中顺手改业务代码。
- 非目标：重写全部历史接口、改变现有 API 行为、开放前端直连 8901／8902、在文档中写入密钥或运行数据。

## 前置条件

- 用户已裁定 API 接口优化进入普通任务轮，作为长期任务 REQ-050 下的普通任务，登记在普通任务轮。
- 本任务有明确结束目标，不随 REQ-050 长期滚动。
- 8900 是前端唯一入口；接口契约正本见 `docs/architecture/api-contracts.md`。
- 与 REQ-050 W39 共用端点台账与实证模板；W39.0 单端点 demo 经用户验收后，才展开本任务的全量核验。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 枚举 8900 实际路由与现有 API 文档条目，建立差异清单并冻结本次审查范围 | 完成（W39.4 实证 142 端点与文档双向一致） |
| W2 | 对齐请求／响应、错误、状态码、示例和调用边界，补充导航与检索入口 | 完成（W39.5 正文对齐与语义守护） |
| W3 | 复核前端消费和跨项目引用，标记需另立缺陷或移交的项 | 完成（W39.9 移交清单 T-01~T-09／A-01~A-10；S3 按用户裁定「登记即可跟踪」达成） |
| W4 | 运行文档契约、定向 API 测试与差异复核，形成关闭证据 | 完成（2026-12-01 全量 1069 passed／契约 141 passed／ruff 净） |

### W1～W4 实证规则（2026-11-28 补强）

- **机器真源**：从实际 FastAPI app routes 与 `/openapi.json` 提取端点，再用源码定位；不采用现有文档总数或装饰器正则作为唯一真源。根仓库现有 142 条作为审查基线，最终数量以运行清单为准。
- **逐端点台账**：每条记录 `method, path, source, operation_id, purpose, consumer, request_schema, response_schema, errors, read_write, lifecycle, source_check, openapi_check, http_check, conclusion`，确保总数、分类计数与文档条目三者相等。
- **存在性证明**：GET／HEAD／OPTIONS 可对已启动服务安全实调；POST／PUT／PATCH／DELETE 仅以 OpenAPI、非法参数 422、TestClient 或隔离临时环境证明，不在正式库执行写操作。
- **意义判定**：职责明确、方法路径正确、响应与错误契约可验证，并有当前消费方或明确兼容保留理由；无消费方端点标为兼容保留、过渡或待裁移除，不伪装成主链能力。
- **边界**：规划端点与历史过程移出稳定正文；行为差异另立修复或移交，本任务不改业务代码、不调用模型、不访问 `dataset/`、不输出密钥。

## 过程与证据

- **2026-11-26**：由原长期描述调整为 REQ-050 下的有限子任务 REQ-046；成功标准逐字保留。当前仅建立承载，尚未开始接口审查。
- **2026-11-27（ADR 0036）**：REQ-046 当前为长期任务 REQ-050 下的普通任务；2026-11-26 记录中的“有限子任务”保留为历史表述。
- **2026-11-28（W39.4 根 8900 台账）**：运行 OpenAPI 与 AST 源码均为 142 条，端点总表集合完全一致；逐端点必填字段与唯一性校验通过。61 条 GET 安全实调，81 条写端点未调用。根正文总数与分类已对齐为 142 与 6／3／46／28／20／39，端点契约先 `4 passed`；无独立前端消费的端点已区分为兼容保留、过渡与待裁移除。字段级请求核验发现教程确认端点误写“无 body”，新增回归先红后绿，补齐四个可选字段后端点契约 `5 passed`。两条稳定 500 已归因为正式库 `qed_knowledge_point.meta` 缺列；书级与教程级 `fetch` 的正文及 8901 为 202、8900 OpenAPI 实际为 200，均已登记 W39.6／修复移交，不在本任务改码或改库。
- **2026-11-29（W39.4／W39.5 证据回写）**：三服务台账与统一核验完成。根 142、Tracker 50、AF 35（34 公共＋1 条件管理）均通过 16 必填字段、唯一性与 source/live/document 集合校验；根与 Tracker 差集为空，AF 唯一差集为默认未挂载的 `POST /api/v1/admin/purge`。131 条写端点实调数为 0。根端点契约 `5 passed in 0.03s`，Tracker 正文对齐 `13/13`，统一验证 `status=PASS`。根正文已对齐总数、分类、教程确认请求体和无消费方生命周期；两条缺列 500 与两个 fetch 200/202 漂移仍只登记移交。architecture 相关四门禁 `31 passed, 4 failed`，AF 旧契约组合 `32 passed, 16 failed`，Tracker 文档门禁 `12 passed, 3 failed`；失败分别归 W39.3 受保护 DDL、W39.7 code-map、W39.8 旧形式／语义契约及跨仓链接测试假设，不以改子项目测试凑绿。三服务证据在 `tmp/w39.4-root/`、`tmp/w39.4-tracker/`、`tmp/w39.4-af/`；Tracker／AF 正文修正属于 W39 明确授权范围，不扩大 REQ-046 的根仓库交付边界。
- **2026-11-29（W39.4／W39.5 审查回修复核）**：独立审查指出根正文与台账仍复制旧 `status` 下载迁移，且 AF pages／manifest 语义未完全对齐。按 Tracker 与 AF 源码回修 `download_state` 四迁移、可见读面版本与 manifest 写回，根台账旧状态语义复扫 0 行；新增两条语义守护先红后绿，根端点契约最终 `7 passed in 0.03s`，live 统一核验 PASS。第二次独立复核无阻断；W39.4／W39.5 已完成，REQ-046 的 W1～W4 与整体状态不变。
- **2026-11-28（ADR 0042 / REQ-050 W39）**：补强逐端点实证规则，机器真源统一为 FastAPI routes／OpenAPI＋源码；写接口只做非破坏性存在性证明；新增用途、消费方、响应形状、错误语义、读写属性与生命周期结论。API 全量核验在 W39.0 demo 验收后展开；该规划轮只改计划，未开始接口审查或业务改动。
- **2026-12-01（REQ-046 现状复核）**：只读核对在载代码/文档与契约门禁——S1 已由 W39.4/5 实证对齐：根 `api-contracts.md` 六类共 142 端点（6/3/46/28/20/39），端点总表与 FastAPI routes／OpenAPI 双向一致，本轮实跑 `test_api_endpoint_inventory.py` **10 passed**；无遗漏项和未实现条目（退役/过渡/兼容保留单列）。S2 已成立：根侧只维护 8900 适配面与错误映射；`api-contracts.md` §④ 与 `cross-project-contracts.md` §5/§6 均把 8901/8902 字段级契约事实源明确指向子项目仓库 `docs/architecture/api-contracts.md`，本仓不维护其端点表。S3 待判定：子项目 API 文档补充的回执证据已在 W39.9 移交清单（Tracker T-01~T-09、AF A-01~A-10，2026-11-30 登记为「待回执」），而 todo S3 要求「经请求由对方执行并可跟踪回执」——当前回执状态是否满足需用户裁定；不擅自把待回执冒充已回执。工作区在途文件（cross-project-contracts、test_api_endpoint_inventory、todo）保持不动，未做写操作。
- **2026-12-01（用户裁决 S3 判据解释）**：用户裁定 S3「可跟踪回执」按「登记即可跟踪」解释——W39.9 已登记 Tracker T-01~T-09／AF A-01~A-10 精确移交清单与「待回执」状态，构成可跟踪回执，符合跨项目本地收口「不把对方排期写成本地关闭前置」；不要求对方正式完成回执。故 S1/S2/S3 全达成，按 Achieved 推进收尾。此解释仅适用于本任务的 S3 判据，不改 todo S 列正文（写定不改）。
- **2026-12-01（收尾·逐条对照 S 条目 / Achieved）**：用户确认按判定推进后，全量门禁实跑 `pytest tests -q` **1069 passed**、`pytest tests/contract -q` **141 passed**、`ruff check backend tests` All checks passed。逐条——**S1** 根 `api-contracts.md` 六类 142 端点（6/3/46/28/20/39）与运行路由/OpenAPI 双向一致，端点契约本轮 **10 passed**，无遗漏/无未实现条目；**S2** 8901/8902 字段级契约事实源在子项目仓库，根侧 `api-contracts.md` §④ 与 `cross-project-contracts.md` §5/§6 只留适配面/能力面指针；**S3** W39.9 移交清单 T-01~T-09／A-01~A-10 登记为可跟踪回执，用户裁定「登记即可跟踪」达成，对方剩余排期不写成本地前置。壳转 `Completed`、关闭结果 `Achieved`、todo 行原子移入 `completed.md`、壳 Retain 归档；零业务代码改动、零子项目改动、零 git 写操作。

## 验证与验收

- 路由与文档条目采用集合或逐项对照，遗漏和多余项均有说明。
- 示例不包含真实密钥、用户数据或运行数据库内容；认证、错误与前端唯一入口表述一致。
- 文档契约、相关 API 测试和本地链接检查通过；跨仓库差异只登记移交，不冒充对方已修复。

## 回滚

当前仅新增计划壳，无代码或数据风险。文档修改按文件独立回滚，不使用会覆盖并行工作的 git 恢复命令。

## 关闭与归档

REQ-046 行内 S 条目全部达成后，按 Achieved 关闭并移出 todo；壳 Retain 归档。未处置的行为差异若阻碍判据达成，应明确列为未完成或移交，不靠长期挂起规避结束目标。
