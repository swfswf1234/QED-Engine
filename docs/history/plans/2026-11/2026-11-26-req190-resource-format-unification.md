# 资料格式统一（已有资料类型清单·PDF 归一·双文档类型）

<!-- HIST-SUMMARY
任务ID：REQ-190
主题：资料格式统一（清单·PDF 归一·双文档类型）
结论：Partial
关闭日期：2026-12-13
承接文档：dataset-conventions.md
-->

状态：Completed
关闭结果：Partial
任务类型：B
最后更新：2026-12-13
关联 ADR：ADR 0014、0018、0024、0032、0036（Accepted）
关联设计：docs/goals/8901-qed-tracker.md、docs/design/dataset-conventions.md、docs/design/downloads-flow.md、docs/standards/storage-conventions.md
关联 Tracker：`docs/trackers/todo.md` REQ-190
归档判定：Retain

## 目标与成功标准

目标：把已有书籍、论文和其他知识资料的异构格式统一为下游可稳定消费的文档类型。先清点格式与解析能力，优先保留无需 OCR 且可稳定解析的原生文本格式，其余统一为 PDF，并让目录和元数据明确区分需要 OCR 与无需 OCR 两类文档。

验收判据正本见 [todo.md](../../../trackers/todo.md) 的 REQ-190 行；本壳不复制 S 条目。

## 范围与非目标

- 范围：只读格式清单、真实格式识别、解析/OCR 需求分类、保留或转换判据、转换流水线、校验与溯源登记、双文档类型在 8900/8903 的消费契约，以及真实资料批量转换的数据操作方案。
- PDF 作为需要页面渲染或 OCR 的资料的统一格式；原生文本格式是否保留，以实际解析验证和下游消费能力为准。
- 最终文档分为两类：**需要 OCR 的文档**与**无需 OCR 的文本格式文档**。分类必须可由目录、元数据库和下游服务读取，不能只靠人工记忆。
- 转换只改变载体格式，不改变资料正文含义；验证完成前不覆盖原件。
- 非目标：在 Tracker 内实现 OCR 模型、知识点解析或正文改写；把 DjVu 做成孤立补丁；未经授权扫描、移动、删除或转换真实资料；改变三仓代码、服务、表族和 git 边界。

## 前置条件

- 用户 2026-11-26 确认资料格式统一为独立核心任务，范围覆盖现有格式汇总、PDF 归一、无需 OCR 原生格式优先保留和双文档类型。
- 当前 Tracker 的机器验收只接受 PDF 魔数，Axiom-Flow ingest 直接按 PDF 打开；DjVu 不能作为现有 PDF 路径直接输入。
- 本机只读样本已完成格式清点和一个 DjVu 样本探针，未执行转换或写入。
- 子项目实现由 QED-Tracker／Axiom-Flow 仓库会话承担；根侧先冻结需求、样本和消费契约。
- ADR 0036 已 Accepted；REQ-190 保持稳定 ID 并为核心任务，不再迁移为 REQ-198。REQ-198 已用于解析后的文档渲染，与本任务独立。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0039）**：在临时目录用文本 PDF、扫描 PDF、DjVu 和一种原生文本格式跑通格式识别、OCR 需求分类、保留/转换、打开验证、哈希与溯源登记；到门请用户验收后再扩展 | 本轮完成（到门待用户验收；见 2026-12-02 执行批） |
| W2 | 现有格式清单与能力矩阵：扩展名/魔数、可用解析器、是否需要 OCR、保留或转换建议、样本覆盖与失败原因 | **执行批（本轮 W7）**：复用 W1 全量实测分类，清单固化见 `tmp/tool/curriculum/import-manifest.json` |
| W3 | 转换流水线设计：暂存、原子落盘、PDF 完整性/页数/文本层验证、哈希去重、原件保护、失败回执和转换溯源 | **执行批（本轮 W7）**：34 本复用已有 Markdown、1 本复用已有扫描 PDF、128 本 PDF 原样复制；不重抽、不改原件 |
| W4 | 双文档类型契约：目录与元数据如何表达源格式、统一格式、OCR 需求和处理状态，8900/8903 如何展示，8902 如何消费 | 未开始 |
| W5 | 形成 QED-Tracker 与 Axiom-Flow 跨项目请求，由对应仓库评审计划、实施代码并返回逐条回执 | 未开始 |
| W6 | 真实资料批量转换方案：样本授权、写前快照、备份/回滚、分批执行和人工复核；属 D 类数据操作，单独取得用户授权 | 未开始 |

## 过程与证据

- **2026-11-26 用户裁决**：DjVu 不作为单格式补丁，而是汇总现有格式并统一为 PDF；如果有更合适、无需 OCR 即可解析的格式则优先保留；最终保存需要 OCR 与无需 OCR 两类文档。该工作独立成功能主任务。
- **2026-11-26 只读清点**：`D:\My Tale\书籍与教材` 共 398 个文件，其中 PDF 313、DjVu 37，其余 48 个；扩展名分布为 `.pdf` 313、`.djvu` 37、`.ipynb` 30、`.jpg` 6、`.zip` 6、`.md` 2、`.txt` 2、`.pptx` 1、`.rar` 1。未移动、删除、转换或写入该目录。
- **2026-11-26 环境探针**：QED_env 已有 `pymupdf`／`fitz`、`pypdfium2`、`PIL`；未安装 Python `djvu` 模块，PATH 未见 `djvutxt`、`ddjvu`、`djvumake`、`magick`、`mutool`。
- **2026-11-26 DjVu 样本实测**：`I. M. Gelfand—Lectures on Linear Algebra.djvu` 文件头为 `AT&TFORM`；PyMuPDF 抛 `FileDataError`，Pillow 抛 `UnidentifiedImageError`。当前环境直接解析该样本不方便，本批优先转 PDF。
- **2026-11-26 代码取证**：Tracker 的 `accept_pdf` 以 `%PDF-` 魔数为硬门槛，当前导入端点是单文件 `file_path`；Axiom-Flow ingest 调用 `pymupdf.open(source_pdf)`，没有 DjVu 分支。格式统一需要 Tracker 转换/登记与 AF 消费契约协同，不是在单一解析器内增加一个后缀判断。
- **2026-11-26 任务承载改判**：REQ-190 保持稳定 ID，原 S 判据逐字保留；FEAT-007 已分配给解析后的文档渲染，因此取消原“REQ-190 未来迁为 FEAT-007”的预留。格式统一按 REQ-190 独立推进、独立关闭。

- **2026-11-26**：定向治理门禁 32 passed、1 failed；全量文档契约 92 passed、2 failed。失败均为并行归档移动造成的存量 Markdown 断链，以及 `test_retrieval.py` 未入根测试白名单；本轮 7 个文件独立检查 235 条本地链接、缺失 0，`git diff --check` 无输出。

- **2026-11-27 任务身份迁移（[ADR 0036](../../../adr/0036-five-task-categories-and-local-cross-project-closeout.md)）**：当前指针中的 FEAT-007 已迁移为 REQ-198 核心任务；REQ-190 保持稳定 ID 与核心任务身份。仅同步当前身份，2026-11-27 前过程记录保留旧编号，成功标准不改。

- **2026-12-02 W1 demo 前置实测（用户授权装 DjVuLibre、拿代数目录测试；只读原件、产物落 `%TEMP%`）**：
  - 安装：SourceForge 官方 `DjVuLibre-3.5.29_DjView-4.12_Setup.exe`（23.6MB，NotSigned）静默装到 `C:\Program Files (x86)\DjVuLibre`（`/DIR` 被忽略）；`djvutxt`/`ddjvu`/`djvups`/`djvutoxml`/`bzz` 等齐全。conda-forge 无包、pip `bzz` 构建卡住、PyPI 仅 `python-djvulibre` sdist（需 libdjvu 开发库编译）⇒ 走命令行软件而非 Python 绑定。
  - **全量 37 份 DjVu 文本层抽取**：总耗时 **13.772 秒**，成功 36（97.3%），总 2834 万字符；单文件 0.02–0.88 秒。中文路径正常；1 份含 Latin `ö` 文件名 rc=10、ASCII 副本重试成功。异常：Rudin《Functional Analysis》443 页**无 TXT chunk（纯扫描、0 字符，需 OCR 回落）**；Sweedler / Apostol 各含零星版权页字符缺失（0.62% / 0.08%）。**修正假设：文本层非 100% 正确**，必须保留 OCR 回落与人工确认。
  - PDF 形态：`ddjvu -format=pdf` 出图像 PDF（190 页/9.7MB/15s）但无文本层；`djvups` PS 同样图像。PoC：PyMuPDF `insert_text(render_mode=3)` 把 `djvutxt` 文本按页回嵌 → 可搜索 PDF 成功。
  - 链路调研（只读、带文件:行号证据在 QED-Tracker `docs/knowledge/local-resource-inventory.md` 与本壳「方案讨论」节）：8900 `api/tracker.py:489-491` 后缀 `.pdf` 门槛、8901 `api/main.py:1503-1511` `%PDF-` 魔数门槛 ⇒ DjVu 双重被拒；8902 `ingest/importer.py:92-115` 只 `pymupdf.open`、无文本层直提路径；前端 `CompareView.tsx:80-203` 三态分流；`af_books`/`af_pages` 读写面明确。REQ-190 W1~W6 现状不变，本批是 W1 的输入证据，不冒充 W1 已过门。
  - 边界：未改代码/表/契约、未动真实数据根、未执行子项目 git；测试产物仅 `%TEMP%`（`all_djvu_summary.json` 等）。

- **2026-12-02 执行批（用户授权「先立 ADR 扩 tmp 例外位并同步契约测试…授权做好 W1 demo 门，完成全部 37 份 djvu 文档解析，验证后就属于阶段性完成」）**：
  - **授权原话与范围**：用户裁决 Q1~Q4 后明确：① 立 ADR 扩 `tmp/local_source/` 例外位并同步契约测试；② 把计划完整写入 REQ-190（索引路径＋全部文本＋解析结果都放 `tmp/local_source/`）；③ 先走临时链路，授权完成 W1 demo 门与全部 37 份 DjVu 解析、验证后阶段性完成；④ 子项目改码与 dataset 整合留待用户后续前置任务完成后再做。本批**只做根仓文档 + `tmp/local_source/` 资产池**，未改任何子项目代码、未写运行库、未执行子项目 git。
  - **混合格式查验**：全库 `D:\My Tale\书籍与教材` 下 DjVu 仅 `数学资料/` 37 份（glob 全库复核）。逐页覆盖率（阈值 50 字符/页，10/50/200/500 四档敏感性）：**纯文本 36、纯扫描 1（Rudin Functional Analysis）、混合 0**。分类在四档阈值下稳定（`cov@10−cov@200>0.05` 者为 0）。证据 `%TEMP%\dsh-PK2vUq\djvu_classify\summary.json`。
  - **ADR 与契约同步**：新增 [ADR 0044](../../../adr/0044-local-source-exploration-exception.md)（Accepted，探索资产池 `tmp/local_source/` 固定保留例外，不取代 0019 其余规则）；同步 `.gitignore`（`!/tmp/local_source/`）、[存储规范](../../../standards/storage-conventions.md)「用户资产不进 tmp」例外、`tests/contract/test_storage_conventions_governance.py::test_local_source_exception_is_declared_once`；ADR index 登记 0044、下一编号 0045。定向契约 19 passed。
  - **W1 demo 门产物（`tmp/local_source/`，ADR 0044 例外位）**：`README.md`（边界/结构）、`index.md`（37 行总索引：名称/分类/页数/覆盖率/字符数/产物/原始目录）、`manifest.json`（37 条逐件机器清单，含 sha256、转换 rc、产物路径）、`texts/`（36 份 Markdown，按 `\x0c` 逐页切分，29,391,455 字节）、`pdfs/`（1 份扫描件图像 PDF，443 页/24.6MB）。生成耗时 42.3 秒。
  - **验证结果**：37/37 产物齐全、页数与 source 吻合、索引 37 行；Pólya 含 Latin `ö` 文件名经 ASCII 副本重试成功；Rudin 扫描件 `ddjvu -format=pdf` rc=0、443 页。**到 demo 门暂停待用户验收**（ADR 0039）；本批为**阶段性完成**，不等于 REQ-190 整行关闭——W2~W6 与子项目改码/数据集整合仍待后续。
  - **边界复核**：全程只读用户原始资料根；未移动/删除/改写原件；未写 `dataset/` 与运行库；未触发模型/公网检索（仅安装工具时下载官方包）；未执行子项目 git。

- **2026-12-10 W2/W3 转执行批（REQ-196 W7 承接）**：用户裁定 W1 产物进入正式落盘批——34 份纯文本 DjVu 复用已抽取 Markdown（不重新抽）、1 份扫描件复用已有图像 PDF、128 份 PDF 原样复制；本批转换只覆盖 DjVu，其他格式预留扩展位。清单 `tmp/tool/curriculum/import-manifest.json` 已生成并核对（163/163 ready、missing 0）。落点 `dataset/raw/math-research/<course_id>/<slug>_<sha8>.<ext>`，Markdown 与 PDF 同级。REQ-190 的 W4/W5/W6 不随本批推进，仍按自身判据独立关闭。用户同日补充**格式分流总规则**：本批转换只处理 DjVu，PDF 原样复制；后续若接入其他格式，可解析格式统一转 `.md`，类扫描件格式统一转 PDF。

- **2026-12-13 跨项目改码授权与范围收敛（ADR 0043，用户明确委派根侧执行）**：用户裁决「一次性脚本先不用，重点是路径 A（8901 下载/导入/登记）和路径 B（8900 上传→8901）的优化」「具体实现逻辑没有问题」「基于 REQ-190 收尾即可，不需要大变，核心改造落 design/ 文档即可结束」。
  - **授权范围**：根侧 agent 可在 QED-Tracker 仓库修改「格式识别/接受/落盘/登记」相关源码与测试（`downloader.py`、`api/main.py` 及对应 tests），可在根仓库修改 `backend/qed_engine/api/tracker.py` 上传端点与必要测试；范围外源码不动。**子项目 git 绝对禁止**（含只读 status/log/diff）。
  - **范围收敛**：仅下载/上传两链路接受 `md`/`txt`/`pdf`/`djvu` 四格式（输入白名单 + 分流 + 原件保护 + 哈希/去重/原子落盘经通用服务）；8902 ingest 与前端消费态（原 W4/W5）不纳入本批，保持 W4/W5 未开始，不冒充 S3 消费面已完成。
  - **文档落点**：格式清单表格与双链路接受面写入 `docs/design/dataset-conventions.md`（用户指定，数据根/收录文档事实源）；核心改造结论回填本壳「过程与证据」。不新增独立 design 文档。
  - **门禁**：子项目定向 pytest + 根侧 pytest/ruff + 根契约测试；子项目门禁由对应仓库自身执行，本批根侧只跑可跑的定向测试并记录。

## 方案讨论（2026-12-02，用户已裁决 Q1~Q4；非成功标准）

用户 2026-12-02 对 Q1~Q4 的明确裁决：
- **Q1**：djvu 分纯文本/扫描件两类（已查验：**36 纯文本、1 纯扫描、0 混合**，见下「混合格式查验」）。纯文本走 `djvutxt` 抽文本、统一成 Markdown 展示，**不存 djvu 原件**；扫描/混合件转 PDF 后套现有图像识别链路。
- **Q2**：展示用纯文本富文本态或转换后 PDF；块标注不在解析阶段做（不划算），延后到知识点梳理侧由小预算本地模型统一分析。
- **Q3**：用户确认在仓库根 `tmp/local_source/` 固定保留探索资产池；`dataset/raw` 只存**确认后的解析结果**（探索阶段未确认，不能入 raw）。
- **Q4**：富文本直显可行。

流程图：[req190-djvu-flow.png](../../../plans/req190-djvu-flow.png)

### 混合格式查验（2026-12-02，逐页覆盖率）
对 37 份 `.djvu` 逐页分析（`djvutxt` 输出按 `\x0c` 切页 + `djvused -e n` 核对页数；阈值 50 非空白字符/页；四档阈值 10/50/200/500 敏感性分析）：
- **纯文本 36 份**（覆盖率 0.89~1.00；低于 1 的个别页为版权页/空白页，非混合）；
- **纯扫描 1 份**：Walter Rudin《Functional Analysis》443 页，无 TXT chunk、0 字符；
- **混合 0 份**：`cov@10 − cov@200 > 0.05` 的疑似混合文件数为 0，分类在四档阈值下稳定。
- 结论：本机样本中**不存在纯文本+扫描混合格式**，但链路设计仍保留混合分支（0.1<cov<0.9 → 转 PDF），以覆盖未来资料。逐件数据：`%TEMP%\dsh-PK2vUq\djvu_classify\summary.json`。

### 细化链路（用户裁决后）
1. **入口/分流**：探索资产 `tmp/local_source/` → 魔数识别（`AT&TFORM`）→ `djvutxt` 试抽 → 逐页覆盖率分档 → 三路判定的确定性规则（≥0.9 纯文本 / ≤0.1 扫描 / 中间混合）。
2. **路线 A（纯文本 36 份）**：`djvutxt` 抽文本 → 按 `\x0c` 切页 → **Markdown**（纯文本统一格式）；ingest 一次完成 `af_pages(status=parsed, source=native)` + `active_job_id`，不建 parse-job；前端富文本直显；块标注延后到梳理侧。**不存 djvu 原件、不生成中间 PDF**。
3. **路线 B（扫描/混合 1 份+预留）**：`ddjvu -format=pdf`（可选文本回嵌）→ PDF 落正式 `dataset/raw/...` → 既有 ingest 150DPI 页图 → MinerU parse-job → blocks+md；前端走既有页图对照态。
4. **存储边界**：`tmp/local_source/` = 探索/未确认资产（用户裁决固定保留）；`dataset/raw/` = 确认后的正式结果（不可变、`<slug>_<sha8>`、DB 元数据事实源）。该例外已由 [ADR 0044](../../../adr/0044-local-source-exploration-exception.md)（Accepted）显式扩出，并同步 `.gitignore`、存储规范与契约测试（本批完成，定向契约 19 passed）。
5. **标注延后**：解析阶段只保证「文本可读 + 切页 + Markdown」，块类型（标题/正文/页眉页脚）交由知识点梳理侧的小预算本地模型统一分析，不在 ingest 阶段耗时。
6. **前端**：`CompareView` 第四态富文本直显（用户 Q4 确认）；扫描件继续页图+bbox；块编辑沿用十枚闭集。

### 风险与后续（本批状态）
- **tmp/local_source 合规**：已解决——ADR 0044 Accepted + 规范/`.gitignore`/契约同步（第 4 条）。
- 纯文本非 100%：1/37 无文本层、2/37 零星噪声；路线 A 仍需 OCR 回落兜底与人工抽查（后续正式接入时处理）。
- 文件名 Latin 字符（ö）需 ASCII 临时副本：本批已用该方式成功抽取 Pólya 卷 II；中文路径正常。
- **后续（用户明确留待）**：`af_books` 加列属架构大修改 + ALTER 窗口；跨项目改码（8900/8901/8902/8903）需逐仓委派（ADR 0043）、子项目 git 绝对禁止；dataset 整合待用户前置任务完成后再做。本批不触碰。

---

## 方案讨论存档（2026-12-02 初版，已被上面裁决版取代；供追溯）

> 本节是探索结论，不冻结判据；正式方案须经用户裁决后落 ADR / 各仓设计，并按 ADR 0043 明确委派才改子项目代码。

1. **上传分流（对应 Q1）**：不采用「djvu 直接当 raw 文档长期存」也不采用「上传即转 PDF 覆盖原件」；推荐**源格式分流**——djvu 原件落 `raw/<domain>/<course>/<slug>_<sha8>.djvu`（不可变）、DB 记 `source_format=djvu / needs_ocr=false`，解析时直接 `djvutxt` 抽文本，**不生成中间 PDF**。理由：djvu 的终点是 blocks/markdown 而非 PDF；PDF 是图像类中间载体，对有文本层的 djvu 是纯损耗（丢文本层、15s/本）。
2. **入库即解析（对应 Q2）**：djvu 在 ingest 内一次完成「djvutxt 抽文本 → 按 `\x0c` 切页 → blocks(标题/段落，bbox 可缺) + markdown → 写 `af_pages(status=parsed, source=native)` → 置 `active_job_id`」，不调 MinerU、不建 parse-job，耗时从分钟级降到秒级。左栏展示可从 djvu 渲染的页图（与现有 `PageImagePane` 兼容），或纯文本富文本态；块标注先用轻量启发式/小预算本地模型，不对 2834 万字符全量 LLM 标注。
3. **旁路资产池（对应 Q3）**：用户提议的根仓 `tmp/local_source/`「固定保留」与 [存储规范](../../../standards/storage-conventions.md) `:45-53`（tmp 终态不保留、用户资产不进 tmp）、`.gitignore:52`（`/tmp/*` 整目录可清）、ADR 0019 冲突。**合规替代**：`dataset/raw/<domain>/_general/local_source/`（白名单内、既有通用桶，无需新 ADR）；若坚持仓库根固定位，须先立 ADR 扩例外并改契约测试。清单 md 为候选基准，逐件经 8901 `/books/{id}/register` 原地登记 + 入库即解析；批量真实操作属 D 类另取授权。
4. **双类型解析（对应 Q4）**：解析管理按 `pipeline_kind` 分流——`image`（PDF/扫描 → MinerU → bbox 块 → 页图对照）与 `richtext`（DjVu/原生文本 → 文本层直提 → 无 bbox 流式块 → 富文本直显）。`CompareView` 增第四态；块类型沿用十枚闭集（h→heading、p→paragraph 等映射），`typography.ts` 对无 bbox 块走流式兜底。分类三元组 `source_format / needs_ocr / pipeline_kind` 落 DB（af_books）与目录约定；architecture 变更属大修改需先立 ADR。
5. **风险**：R1 文本层非 100%（1/37 无文本层、2/37 噪声）⇒ 保留 OCR 回落与人工确认；R2 文件名 Latin 字符需 ASCII 临时名；R3 `tmp/local_source/` 合规冲突；R4 `af_books` 加列属大修改 + ALTER 窗口；R5 跨项目改码需逐仓委派并在承载壳记授权（ADR 0043），子项目 git 绝对禁止。
6. **未决（待裁决）**：① 资产池落点选 `dataset/raw/.../_general/` 还是坚持 `tmp/local_source/` 并立 ADR；② 块标注用启发式还是小预算本地模型；③ 是否统一把 djvu 转可搜索 PDF（文本回嵌）还是只保留原件+blocks；④ 何时授权 W1 demo 门与各子项目改码。

- **2026-12-13 基本实现完成确认（用户裁决）**：用户确认「REQ-190 已完成基本实现」。据此本壳标注阶段＝基本实现完成（状态字段仍为 In Progress）——S1/S2/S3 的格式清单、PDF 归一与双文档类型分流已落地并有真机证据，但整行不关闭（S4 消费面 W4/W5/W6 仍待跨项目委派后独立收口）。证据：
  - **S1 格式清单与样本证据**：只读清点 398 文件（PDF 313 / DjVu 37 / 其他 48）；37 份 DjVu 逐页覆盖率分档＝纯文本 36、纯扫描 1（Rudin 443 页）、混合 0；清单固化于 `tmp/tool/curriculum/import-manifest.json`（163/163 ready）。
  - **S2 归一与原件保护**：本批只处理 DjVu——34 复用已抽 Markdown、1 复用扫描 PDF、128 PDF 原样复制；原件不覆盖、内容可追溯；格式分流总规则成文（可解析→`.md`、类扫描件→PDF，其他格式预留扩展位）。
  - **S3 双类型可识别可消费**：落盘 163 文件（34 md + 129 pdf）+ 165 教程 + 163 书行；`holding=owned`、内容身份三列齐全；8900/8903 已有目录/三态消费面，8902 经共享数据根交付链消费（axiom 上传腿修复见根 BUGFIX-066）。
  - **边界**：核心实现不等于整行 Achieved；W4（跨项目消费契约）、W5（跨项目回执）、W6（真实批量转换 D 类授权）未随本确认推进，REQ-190 保持稳定 ID 独立关闭。

- **2026-12-13 路径 A/B 四格式改造完成（用户委派根侧执行，ADR 0043 授权已记）**：按用户裁决「一次性脚本先不用，重点是路径 A 和路径 B 的优化」完成代码改造，核心改造已落 `docs/design/dataset-conventions.md`「收录文档格式」表格。
  - **识别层（QED-Tracker `downloader.py`）**：新增 `FormatKind` 四格式白名单、`detect_format`（魔数优先：PDF `%PDF-`/DjVu `AT&TFORM`，后缀辅助 md/txt）、`accept_resource` 泛化验收、`inspect_resource` 内容身份、`normalize_djvu`（逐页非空白字符覆盖率 ≥0.9 走 md、≤0.1/中间走 PDF，调 DjVuLibre `djvutxt`/`djvused`/`ddjvu`，工具链缺失明确拒收）；`accept_pdf` 原签名保留兼容。TDD：`tests/test_resource_format.py` 12 用例先红后绿。
  - **路径 B（8900 `api/tracker.py`）**：`/books/{id}/import` 上传后缀白名单从仅 `.pdf` 扩为 pdf/md/txt/djvu，临时文件保留原后缀供 8901 识别；TDD：`tests/test_api.py::test_book_import_accepts_four_formats` 等先红后绿。
  - **路径 A（QED-Tracker `api/main.py`）**：`/books/{id}/import` 用 `_prepare_import_artifact` 归一四格式（md 原生直存、txt 包装为 md、pdf 原样复制、djvu 转 md/pdf 原件不落 dataset），目标名 `<slug>_<sha8>.<ext>` 动态后缀；`/books/{id}/register` 接受 md/txt/pdf 原地登记、djvu 引导走 import；sha256/大小/页数经 `qt_books` 三列、按 sha 去重、冲突 409 不覆盖原件；目标存在同 sha 复用。TDD：`tests/test_book_api.py` / `tests/test_knowledge_api.py` 相关用例先红后绿。
  - **文档同步**：`docs/design/dataset-conventions.md` 新增「收录文档格式」四格式表格（识别依据/归一去向/存储格式/OCR 需求/写入链路），`docs/architecture/code-map.md` 双仓同步模块职责与测试映射。
  - **门禁**：QED-Tracker 全量 **899 passed, 1 skipped** + ruff clean（文档守护 24 passed）；根侧 `tests/test_api.py` 全绿、根 `ruff check backend tests` clean；根侧全量 1176 passed，4 个契约失败经核为我未触及文件（code-map 存量 REQ 编号、历史断链 `0039`、两份 12-04 plan 无 todo 镜像）的并行在途基线，与本次改造无关。
  - **边界**：8902 ingest 与前端富文本直显（原 W4/W5）不在本批，保持未开始；真实批量转换（W6，D 类）未执行；本批只完成下载/上传两链路的**接受面**，不冒充消费链已改造。

## 验证与验收

- 临时样本测试不访问公网、不调用外部模型、不写运行数据库、不触碰真实数据根。
- demo 必须记录每个样本的源格式、统一格式、OCR 需求、打开/页数/文本层结果、哈希和转换溯源；失败项如实保留，不用“转换成功”替代可消费验证。
- 文件写入、校验、哈希与去重经过通用服务；原件在验证完成前不被覆盖。
- 子项目门禁分别在 QED-Tracker／Axiom-Flow 仓库执行；根侧只验 8900/8903 消费契约，不冒充子项目门禁。
- 真实资料批量转换须另取 D 类授权，具备写前快照、备份/回滚和人工复核后才可执行。

## 回滚

当前只进行了只读清点和文档登记，没有资料数据可回滚。后续转换必须先暂存并验证，再原子提升；失败时删除本次暂存产物并保留原件。真实批量操作若需回退，按转换清单和写前快照逐项恢复，不使用会覆盖原件或并行工作的清理命令。

## 关闭与归档

**2026-12-13 关闭（Partial，用户裁决「确认整行关闭为 Partial」）**：逐条核对 S 判据——

- **S1 达成**：398 文件只读清单、37 份 DjVu 逐页覆盖率分档（纯文本 36／纯扫描 1／混合 0）、163 条清单固化（2026-12-02/12-10 证据）。
- **S2 达成**：可解析原生文本保留为 `.md`、扫描件/混合件统一 PDF、原件不覆盖、内容可追溯（2026-12-10 执行批 + 2026-12-13 路径 A/B 代码）。
- **S3 部分达成**：两类文档分流与 8900/8902 消费链已具备（共享数据根交付、四格式写入）；**8903 富文本直显第四态未实现**（原 W4/W5 消费面未开工）。
- **S4 部分达成**：写入/校验/哈希/去重经通用服务已落地（本批泛化 8900 上传端点、8901 import/register/downloader）；**「根侧零子项目代码改动」被本批 ADR 0043 用户明确委派授权覆盖**（授权已记 2026-12-13 条）；**真实资料批量转换 D 类授权未执行**（W6 未开工）。

按「有未做核心项记 Partial」取值，不因工作量小而拔高为 Achieved，也不 keep open。壳 Retain 归档（保留格式清单、DjVu 实测、ADR 0044 探索资产与本次跨项目改码授权证据）。REQ-190 保持稳定 ID，不改为 REQ-198。**未达成项去向**：8903 消费面与富文本直显归后续独立任务；真实批量转换需另取 D 类授权后执行；本行关闭不代表这些项已交付。
