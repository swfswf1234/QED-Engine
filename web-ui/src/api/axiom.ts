/**
 * 数据域·Axiom 端点封装（8900 唯一入口，ADR 0007）
 * 契约来源：backend/qed_engine/api/axiom.py（透传 8902 v2 契约，
 * Axiom-Flow docs/architecture/api.md + REQ-001；书目同步 af-books-sync.md，REQ-042）
 * - /books：书目列表（af_books：含课程归属 + 解析进度）
 * - /books/{id}：单本详情；/books/{id}/file：源 PDF inline 流（未解析时原始文件直显）
 * - /books/sync：同步已验证书目（前端触发，8900 聚合 8901 → 8902 upsert）
 * - /books/{id}/pages/{no}：单页完整数据（原页图 URL + markdown + blocks）
 * - /books/{id}/pages/{no}/blocks/{index}/review：块判定（PUT 写入 / GET 回显）
 * - /books/{id}/manifest：产物清单
 * - /parse-jobs：任务提交与状态查询
 * - /parsing/tree：左侧树聚合（8900 共享表领域课程 + 8902 书目，ARCH-020）
 */
import { api, API_BASE, type ApiRequestOptions } from './client';

export interface BookMeta {
  book_id: string;
  title: string;
  author: string;
  /** 总页数（af_books.page_count，ingest 后回填；未 ingest 可为空） */
  page_count: number | null;
  sha256: string;
  /** 解析策略（local / hybrid） */
  strategy: string;
  /** 源 PDF 数据根相对路径（af_books.file_path，同源 qt_books；空=未登记，PDF 直显判定） */
  file_path?: string;
  /** ingest 状态（none / ingested） */
  ingest_status?: string;
  /** 课程归属（af_books 冗余，REQ-042） */
  domain_id?: string;
  course_id?: string;
  course_name?: string;
  knowledge_id?: string;
  /** 展示名 = title + part（qt_books 同源；当前恒空，空时前端按 title+part 组合） */
  display_title?: string;
  /** 卷标识（空=单卷本；上册/下册；Vol.1/2/3；同名多卷的区分依据） */
  part?: string;
  /** 解析进度（af_books 自持字段，REQ-042；ADR 0007 起仅进度 pending/parsing） */
  parse_status?: string;
  pages_done?: number;
  /** 最近一次任务结局（ADR 0007 与进度分列：''/completed/partial/failed/interrupted） */
  last_parse_result?: string;
  /** 生效解析版本（af_books.active_job_id，「哪一版可读」唯一事实源；null=未激活） */
  active_job_id?: string | null;
  /** 书种（AF `af_books.doc_kind`）：`textbook`／`exercise`；空串=未声明，选书行两框都不列 */
  doc_kind?: string;
  /** 最近一次梳理批次的结局回包（AF 原样；本屏只作书目行的附加值，不解释） */
  last_curation_result?: Record<string, unknown> | null;
  [key: string]: unknown;
}

export interface ParseJobProgress {
  parsed: number;
  total: number;
  /** 失败页数（真机响应恒有；partial 判定与仪表盘块三 KPI 消费） */
  failed?: number;
  error?: string;
}

export interface ParseJob {
  id: string;
  book_id?: string;
  /** 目标页；**null/缺省＝全本任务**（AF 全本回包为 null，非空数组才是页子集） */
  pages?: number[] | null;
  engine?: string;
  /** AF 六态原值透传（ADR 0007 决定 1：completed/partial/failed/interrupted 四终态） */
  status: 'queued' | 'running' | 'completed' | 'partial' | 'failed' | 'interrupted';
  progress: ParseJobProgress;
  error?: string;
  /** 失败页清单（AF 原生，不截断）：未完成页只补失败页时直接复用 */
  failed_pages?: number[];
  [key: string]: unknown;
}

/** 逐页状态（AF PageStateOut：作用域随 active_job_id；无页行＝pending） */
export interface PageState {
  page_no: number;
  status: 'parsed' | 'failed' | 'pending' | string;
  /** 产物是否在生效目录内；status=parsed 而此值为 false 只可能是产物被外部删除 */
  has_artifact: boolean;
  error?: string;
  edit_count?: number;
}

export interface PageStatesOut {
  book_id: string;
  job_id?: string;
  scope?: 'active' | 'legacy' | string;
  total: number;
  pages: PageState[];
}

/** 结构化块（Axiom-Flow schemas.py Block，type 判别 + 必需字段） */
export interface Block {
  type: string; // heading / paragraph / formula / table / image / list / caption / header / footer / page_number
  bbox: [number, number, number, number];
  text?: string;
  level?: number;
  latex?: string;
  display?: boolean;
  confidence?: number;
  html?: string;
  path?: string;
  caption?: string;
  items?: string[];
  [key: string]: unknown;
}

/** 单页块数据（BlocksPage：page + source + blocks；`image_size`＝页图像素尺寸，[w,h]） */
export interface BlocksPage {
  page: number;
  source?: string; // mineru / qwen-vl-plus
  image_size?: [number, number];
  blocks: Block[];
  quality?: Record<string, unknown> | null;
}

export interface PageData {
  page_no: number;
  image_url: string;
  markdown: string;
  blocks: BlocksPage | Block[] | null;
  [key: string]: unknown;
}

export interface ManifestEntry {
  path: string;
  size: number;
  sha256: string;
  [key: string]: unknown;
}

/** 块判定记录（af_block_reviews，旧 /review 门面，随 /edit 切换退役） */
export interface BlockReview {
  review_id?: string;
  book_id: string;
  page_no: number;
  block_index: number;
  block_type: string;
  verdict: 'ok' | 'bad';
  note: string;
  reviewed_at?: string;
  [key: string]: unknown;
}

/** 块编辑记录（af_block_edits，8902 EditRecord） */
export interface BlockEdit {
  edit_id?: string;
  book_id: string;
  page_no: number;
  block_index: number;
  block_type?: string;
  verdict?: '' | 'ok' | 'bad';
  note?: string;
  corrected_text?: string | null;
  corrected_bbox?: [number, number, number, number] | null;
  corrected_type?: string | null;
  edited_at?: string;
  updated_at?: string;
  [key: string]: unknown;
}

/** 块编辑提交体（字段均可选；verdict 空串视为不提交；corrected_type 受 8902 BlockType 十枚闭集） */
export interface BlockEditInput {
  verdict?: 'ok' | 'bad' | '';
  note?: string;
  corrected_text?: string;
  corrected_bbox?: [number, number, number, number];
  corrected_type?: string;
}

/** ingest 结果（af_books 进度回填） */
export interface IngestResult {
  book_id: string;
  page_count: number;
  sha256: string;
  ingest_status: string;
  [key: string]: unknown;
}

export interface SyncResult {
  synced: number;
  updated: number;
  books: BookMeta[];
  [key: string]: unknown;
}

/** GET /api/v1/books：书目列表（af_books：课程归属 + 解析进度；8902 离线 → 503） */
export function listBooks(opts?: ApiRequestOptions): Promise<BookMeta[]> {
  return api.get<BookMeta[]>('/books', opts);
}

/** POST /api/v1/books/sync：同步已验证书目（8900 聚合 8901 verified → 8902 upsert） */
export function syncBooks(opts?: ApiRequestOptions): Promise<SyncResult> {
  return api.post<SyncResult>('/books/sync', undefined, opts);
}

/** GET /api/v1/books/{id}：单本详情（file_path/ingest_status/page_count，PDF 直显判定源） */
export function getBook(bookId: string, opts?: ApiRequestOptions): Promise<BookMeta> {
  return api.get<BookMeta>(`/books/${bookId}`, opts);
}

/** 8900 页图代理端点绝对地址（不依赖页数据请求成功即可构造——解析页原图直接渲染） */
export function bookPageImageUrl(bookId: string, pageNo: number): string {
  return `${API_BASE}/books/${encodeURIComponent(bookId)}/pages/${pageNo}/image`;
}

/** 8900 源 PDF 流端点地址（未解析时原始文件 iframe 直显） */
export function bookFileUrl(bookId: string): string {
  return `${API_BASE}/books/${encodeURIComponent(bookId)}/file`;
}

/** GET /api/v1/books/{id}/pages/{no}：单页完整数据 */
export function getBookPage(bookId: string, pageNo: number, opts?: ApiRequestOptions): Promise<PageData> {
  return api.get<PageData>(`/books/${bookId}/pages/${pageNo}`, opts);
}

/** PUT /api/v1/books/{id}/pages/{no}/blocks/{index}/review：块判定（一致/不一致 + 备注） */
export function putBlockReview(
  bookId: string,
  pageNo: number,
  blockIndex: number,
  verdict: 'ok' | 'bad',
  note = '',
  opts?: ApiRequestOptions,
): Promise<BlockReview> {
  return api.put<BlockReview>(`/books/${bookId}/pages/${pageNo}/blocks/${blockIndex}/review`, { verdict, note }, opts);
}

/** GET /api/v1/books/{id}/pages/{no}/blocks/{index}/review：查询块判定（无判定 → 404 透传） */
export function getBlockReview(bookId: string, pageNo: number, blockIndex: number, opts?: ApiRequestOptions): Promise<BlockReview> {
  return api.get<BlockReview>(`/books/${bookId}/pages/${pageNo}/blocks/${blockIndex}/review`, opts);
}

/** GET /api/v1/books/{id}/manifest：产物清单 */
export function getBookManifest(bookId: string, opts?: ApiRequestOptions): Promise<ManifestEntry[]> {
  return api.get<ManifestEntry[]>(`/books/${bookId}/manifest`, opts);
}

/** ingest 请求超时：PDF→页图渲染分钟级（8900→8902 同层放宽到 300s，见 axiom_client）。 */
export const INGEST_TIMEOUT_MS = 300_000;

/** POST /api/v1/books/{id}/ingest：ingest 透传（PDF→页图渲染，不调模型；工作台/列表 ingest 按钮） */
export function ingestBook(bookId: string, opts?: ApiRequestOptions): Promise<IngestResult> {
  return api.post<IngestResult>(`/books/${bookId}/ingest`, undefined, { timeoutMs: INGEST_TIMEOUT_MS, ...opts });
}

/** PUT /api/v1/books/{id}/pages/{no}/blocks/{i}/edit：块编辑门面（判定/备注/文字修正/范围修正/类型改判） */
export function putBlockEdit(
  bookId: string,
  pageNo: number,
  blockIndex: number,
  input: BlockEditInput,
  opts?: ApiRequestOptions,
): Promise<BlockEdit> {
  const body: Record<string, unknown> = {};
  if (input.verdict) body.verdict = input.verdict;
  if (input.note !== undefined) body.note = input.note;
  if (input.corrected_text !== undefined) body.corrected_text = input.corrected_text;
  if (input.corrected_bbox !== undefined) body.corrected_bbox = input.corrected_bbox;
  if (input.corrected_type !== undefined) body.corrected_type = input.corrected_type;
  return api.put<BlockEdit>(`/books/${bookId}/pages/${pageNo}/blocks/${blockIndex}/edit`, body, opts);
}

/** GET /api/v1/books/{id}/pages/{no}/edits：页级块编辑记录列表 */
export function getPageEdits(bookId: string, pageNo: number, opts?: ApiRequestOptions): Promise<BlockEdit[]> {
  return api.get<BlockEdit[]>(`/books/${bookId}/pages/${pageNo}/edits`, opts);
}

/** 结构意图定位入参：三选一（block_index / region_id / bbox），与 8902 BlockLocator 同形 */
export type RegionLocator =
  | { block_index: number }
  | { region_id: string }
  | { bbox: [number, number, number, number] };

/** 页结构意图全量声明请求体（8902 StructureRequest：缺席即撤销） */
export interface StructureRequest {
  adds: [number, number, number, number][];
  deletes: RegionLocator[];
  merges: { targets: RegionLocator[] }[];
}

/** 结构意图落库回执（8902 RegionRecord，页级、不绑版本） */
export interface RegionRecord {
  region_id: string;
  op: 'add' | 'delete' | 'merge';
  page_no: number;
  bbox: [number, number, number, number] | null;
  anchor_bbox: [number, number, number, number] | null;
  members: [number, number, number, number][];
  kind: string;
  note: string;
}

/** PUT /api/v1/books/{id}/pages/{no}/structure：页结构意图全量声明（不调模型，先画框后解析） */
export function putStructure(
  bookId: string,
  pageNo: number,
  body: StructureRequest,
  opts?: ApiRequestOptions,
): Promise<RegionRecord[]> {
  return api.put<RegionRecord[]>(`/books/${bookId}/pages/${pageNo}/structure`, body, opts);
}

/** GET /api/v1/books/{id}/pages：逐页状态清单（未解析/失败页集合，不分页） */
export function listPageStates(bookId: string, opts?: ApiRequestOptions): Promise<PageStatesOut> {
  return api.get<PageStatesOut>(`/books/${bookId}/pages`, opts);
}

/** POST /api/v1/parse-jobs：提交解析任务（engine 默认 mineru；缺省 pages 由上游生成） */
export function createParseJob(
  bookId: string,
  pages?: number[],
  opts?: ApiRequestOptions,
): Promise<ParseJob> {
  // engine 省略 = 服务端默认（G 轮裁决：前端不选模型）
  return api.post<ParseJob>('/parse-jobs', { book_id: bookId, pages }, opts);
}

/** GET /api/v1/parse-jobs/{id}：任务状态与进度 */
export function getParseJob(jobId: string, opts?: ApiRequestOptions): Promise<ParseJob> {
  return api.get<ParseJob>(`/parse-jobs/${jobId}`, opts);
}

export interface ParseJobListOut {
  jobs: ParseJob[];
  total: number;
  limit: number;
  offset: number;
}

/** GET /api/v1/parse-jobs 列表：book_id/status 过滤（8s 默认超时；打开工作台恢复在飞任务用） */
export function listParseJobs(
  bookId?: string,
  status?: string[],
  opts?: ApiRequestOptions,
): Promise<ParseJobListOut> {
  return api.get<ParseJobListOut>('/parse-jobs', {
    ...opts,
    params: { book_id: bookId, status: status?.length ? status : undefined, limit: '50' },
  });
}

// --- 左侧树聚合（ARCH-020） ---

/** 左侧树节点（领域→课程→书目） */
export interface ParsingTreeNode {
  key: string;
  type: 'domain' | 'course' | 'book';
  title: string;
  domainId?: string;
  courseId?: string;
  book?: BookMeta;
  children?: ParsingTreeNode[];
}

/** 左树两种降级的来源标记（DEFECT-015 S3）：共享表登记为空 vs 8902 不可达 */
export interface ParsingTreeSources {
  shared_tables: 'ok' | 'empty';
  axiom_flow: 'ok' | 'offline';
}

/** GET /api/v1/parsing/tree 响应信封 */
export interface ParsingTreeEnvelope {
  nodes: ParsingTreeNode[];
  sources: ParsingTreeSources;
}

/** GET /api/v1/parsing/tree：左侧树聚合（8900 共享表领域课程 + 8902 书目）＋降级来源信封 */
export function getParsingTree(opts?: ApiRequestOptions): Promise<ParsingTreeEnvelope> {
  return api.get<ParsingTreeEnvelope>('/parsing/tree', opts);
}