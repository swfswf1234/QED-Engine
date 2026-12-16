# ADR 0044：探索资产池 tmp/local_source/ 固定保留例外

状态：Accepted
日期：2026-12-02
领域：工程治理
决策阶段：v1.1
取代：—
被取代：—

## 背景

[ADR 0019](../history/adr/v1.1/0019-runtime-artifact-placement-and-no-long-term-backups.md) 与[存储规范](../standards/storage-conventions.md)规定：仓库根 `tmp/` 是一次性/临时产物区，整目录可清、终态不保留；用户资产不进 `tmp/`（唯一既有例外是数据根 `dataset/tmp/exploration/`）。`.gitignore` 以 `/tmp/*` 忽略整个目录，仅 `tmp/tool/`（ADR 0031 通用工具脚本例外）纳入版本控制。

REQ-190「资料格式统一」的探索阶段需要从 `D:\My Tale\书籍与教材` 批量导入未确认资源：先做只读盘点、格式分档（纯文本 / 扫描 / 混合）与文本层抽取，再逐件确认后才提升为正式 `dataset/raw/` 文档。探索阶段的资产**尚未确认为正确结果**，不能进入 `dataset/raw/`（该区是不可变的正式结果区、元数据事实源在 DB）。

用户 2026-12-02 明确裁决：在**仓库根 `tmp/local_source/` 固定保留**探索资产池（索引路径 + 全部抽取文本 + 解析结果），先走这条临时链路完成 37 份 DjVu 解析与 REQ-190 W1 demo 门；子项目改码与 dataset 整合留到后续前置任务完成后再做。该裁决与现行「用户资产不进 tmp」直接冲突，须以 ADR 显式扩出例外位。

## 决定

1. 在仓库根新增固定保留位 `tmp/local_source/`，作为**探索阶段未确认资源**的资产池：存放导入索引（Markdown）、逐件抽取文本（Markdown/纯文本）、格式分档结果与解析中间产物。该目录是**临时链路的合法例外**，不被 `tmp/` 的「整目录可清、终态不保留」清理覆盖。
2. 该位只承载**未确认的探索资产与派生文本**，与 `dataset/raw/`（确认后的正式结果，不可变、`<slug>_<sha8>`、DB 为事实源）严格分离：探索结果经人工/门禁确认后才提升进 `raw/`，提升前不进 DB 正式登记、不触发生产链路。
3. 版本控制：`.gitignore` 为 `tmp/local_source/` 开例外（与 `tmp/tool/` 同形态），使索引与文本产物可入库追溯；原始 DjVu 大文件不入库（沿用二进制/大文件忽略策略），只保留可重建的索引与文本。
4. 契约同步：[存储规范](../standards/storage-conventions.md)「tmp 生命周期」增列本例外位；`tests/contract/test_storage_conventions_governance.py` 的例外清单同步登记，守护「例外只此一处、不扩散」。
5. 本例外**不授权**扫描/移动/删除用户原始资料根，不授权写 `dataset/raw/` 或运行数据库，不授权子项目改码；这些仍按各自门禁与委派规则办理。
6. 生命周期终止条件：当对应资源完成确认并提升进 `dataset/raw/`、且子项目正式接入解析链后，本目录中的对应条目可清理；目录整体退役须新增 ADR（不得静默删除例外）。

## 后果

- `tmp/` 不再是「全部可清」：`tmp/local_source/` 成为需长期保留的显式例外，清理脚本与人工清理须跳过该子目录。
- 探索阶段的文本产物可入库追溯，避免「未确认结果假装正式」——正式事实源仍唯一在 DB + `dataset/raw/`。
- 契约测试与规范正文需同步改，ADR 0019 的「tmp 整目录可清」对子目录 `local_source/` 不再适用（本 ADR 为局部补充，不取代 0019 的其余规则）。
- 后续若资源确认并迁移，需逐件登记提升记录；未确认资产不得绕过确认直接入 `raw/`。

## 关联

- [ADR 0019：运行时产物落点与备份面](../history/adr/v1.1/0019-runtime-artifact-placement-and-no-long-term-backups.md)
- [ADR 0031：DSH 工具约定与审核姿态](../history/adr/v1.1/0031-dsh-agent-tooling-and-approval-conventions.md)（`tmp/tool/` 例外先例）
- [存储与临时目录规范](../standards/storage-conventions.md)
- [REQ-190 资料格式统一承载计划（已 Partial 关闭归档）](../history/plans/2026-11/2026-11-26-req190-resource-format-unification.md)
- [契约测试：存储规范治理](../../tests/contract/test_storage_conventions_governance.py)
