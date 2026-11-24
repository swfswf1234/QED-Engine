/**
 * 学习域契约层（8900 唯一入口，ADR 0007）
 * 契约来源：backend/qed_engine/api/learn.py；正文：docs/architecture/api-contracts.md §⑥
 * v1.0 三张化（ADR 0026）后的读源改道：
 * - `qe_unit` 退出 → 推进序列改读 `GET …/knowledge-points` 的 `sequence`（主表 point 行 × 章 outline × kp 行）
 * - `qe_kp_detail` 退出 → 条级注解写主表 `angles`，长文按 `narrative_ref` 走文件读腿
 * - `qe_review_task` 退出 → 到期队列由 `qe_attempt` 流水重放派生（`/review/due` 字段名不变）
 * - `owner` 不收不回显（D7）：前端不传、不显、不据此分支；学习课程 ID 即共享课程 ID（D4）
 */
import { api, type ApiRequestOptions } from './client';
import type { Block, BlocksPage } from './axiom';

/* ---------- 知识探索·星图与知识点主表 ---------- */

/** 星图课程节点（后端已按 sort_order 排序；description＝qed_course 叙述，悬停提示用） */
export interface StarCourseNode {
  course_id: string;
  name: string;
  track: string;
  stage: string;
  sort_order: number | null;
  description?: string;
  /** 该课整理出来的知识点数（排除驳回行）——整理度图元读这一枚 */
  kp_total?: number;
  /** 人已背书的知识点数（`confirm_state='confirmed'`）；8900 未重载时仍出旧义＝point 行数 */
  kp_confirmed: number;
}

/** track 星云（kind：main=主轨 / 其余=支轨） */
export interface TrackCluster {
  track: string;
  kind: string;
  summary: string;
  courses: StarCourseNode[];
}

export interface StarMapDomain {
  domain_id: string;
  name: string;
  level: string;
  tracks: TrackCluster[];
}

/** 先修边（跨 track 边由布局降为星云质心软链） */
export interface StarMapEdge {
  from: string;
  to: string;
  domain_id: string;
  cross_track: boolean;
}

export interface StarMapResponse {
  domains: StarMapDomain[];
  edges: StarMapEdge[];
}

export type KnowledgePointType = 'memory' | 'procedure' | 'concept' | 'design';

/** 主表节点形态：outline＝目录节点（章节），point＝知识点 */
export type NodeKind = 'outline' | 'point';

/** 多角度叙述闭集（主表 `angles` 元素；数组序＝权威排序） */
export type AngleKind = 'summary' | 'explanation' | 'definition' | 'theorem' | 'proof' | 'example';

export interface KpAngle {
  angle: AngleKind;
  note?: string;
  [key: string]: unknown;
}

/** 来源锚（anchors JSON 元素） */
export interface KpAnchor {
  kind: string;
  ref_id: string;
  page?: number;
  /** 页内块序（页码＋块序精确命中某一块；旧行缺位时按页回落） */
  block_index?: number;
  snippet?: string;
  [key: string]: unknown;
}

/** 正文位置（outline 行承载章/节页窗；point 行可空） */
export interface KpSourceRef {
  kind?: string;
  ref_id?: string;
  page_start?: number;
  page_end?: number;
  /** 块级区间（原页块号空间，REQ-167）：起块 0＝页首不切，止块 -1／缺＝整页止 */
  start_block?: number;
  end_block?: number;
  /** 解析批次号（数据根 `versions/<job>/pages/` 的寻址键） */
  job_id?: string;
}

/**
 * 知识点主表行的**前端投影**：只声明界面上真读的列（25 列全口径见
 * docs/architecture/database-design.md 与 api-contracts.md §⑥，其余列经索引签名原样透传，不认领）。
 */
export interface KnowledgePoint {
  kp_id: string;
  name: string;
  node_kind: NodeKind;
  parent_kp_id?: string | null;
  depth?: number | null;
  book_ref?: string | null;
  domain_id?: string;
  course_id?: string;
  type?: KnowledgePointType | null;
  order_hint?: number | null;
  summary?: string;
  /** 同物异名（权威名恒为 `name`，本列不表权威） */
  aliases?: string[];
  /** 长文正文的数据根相对指针（空／缺＝无正文；正文不落库） */
  narrative_ref?: string;
  angles?: KpAngle[];
  source_ref?: KpSourceRef | null;
  anchors?: KpAnchor[] | null;
  meta?: Record<string, unknown>;
  [key: string]: unknown;
}

/** outline 行（目录节点）：课程总览与章树里带每节点知识点计数 */
export interface OutlineRow extends KnowledgePoint {
  node_kind: 'outline';
  point_count?: number;
}

/** GET /api/v1/learn/star-map：星图一次取全 */
export function getStarMap(domain?: string, opts?: ApiRequestOptions): Promise<StarMapResponse> {
  return api.get<StarMapResponse>('/learn/star-map', { ...opts, params: { domain } });
}

/** 学习序列里的一条知识点（投影行＝主表 point 行 + 归属/取材/落笔态） */
export interface PointUnit extends KnowledgePoint {
  node_kind: 'point';
  /** 派生键 `kp:{kp_id}`（门游标与进度游标同形） */
  unit_id: string;
  parent_id: string;
  chapter_kp_id: string;
  title: string;
  sort_order: number;
  source_ref: KpSourceRef | null;
  /** 这一条的正文范围来自哪里（point／anchor／chapter／空＝还没定位到） */
  window_source?: 'point' | 'anchor' | 'chapter' | '';
  /** 学习者落笔态；没落笔过＝null */
  learner?: KpLearnerRow | null;
}

/** 学习序列里的章行（outline 根节点 + 章级注解成品位） */
export interface PointChapter extends KnowledgePoint {
  node_kind: 'outline';
  unit_id: string;
  point_count: number;
  /** 章级注解成品位：进场随目录直读，缺失＝批注段①整段不渲染 */
  key_points: string[];
  /** 提升锚（页头「刷新」的提升腿写）＝段②「本章学习导读」的门与取数键；空＝该章不是提升成品 */
  from_detail_id?: string;
}

/** 课程在工作台里的推进序列（未加入学习面＝enrolled false 且序列空） */
export interface CourseSequence {
  enrolled: boolean;
  units: PointUnit[];
  chapters: PointChapter[];
  kp_path: string[];
}

export interface CourseKnowledgeResponse {
  course: { course_id: string; name: string; track: string; domain_id: string; description: string };
  points: KnowledgePoint[];
  /** 该课主表全量行数（与 `points` 的取回数分得开，才谈得上「全解」） */
  total: number;
  /** 取回数被服务端封顶（`KP_COURSE_READ_LIMIT`）裁掉过：true 时图上的行数不是全量 */
  truncated: boolean;
  sequence: CourseSequence;
}

/**
 * GET /api/v1/learn/courses/{course_id}/knowledge-points：知识点总览 + 学习序列。
 * `book` 给定时 `points`／`total` 读该书的书目层（合并弹窗「选标准本看目录」腿，REQ-166）；
 * 缺省读课程层（探索面与课程内展示）。
 */
export function getCourseKnowledge(
  courseId: string,
  includeOutline = false,
  opts?: ApiRequestOptions,
  book?: string,
): Promise<CourseKnowledgeResponse> {
  return api.get<CourseKnowledgeResponse>(`/learn/courses/${courseId}/knowledge-points`, {
    ...opts,
    params: { include_outline: includeOutline ? 'true' : undefined, book: book || undefined },
  });
}

/* ---------- 课程级知识点合并（REQ-162 W2~W4：标准本 → LLM 提案 → 自动应用） ---------- */

export interface MergeBookOption {
  book_ref: string;
  label: string;
  /** 教材判据（8901 `qt_books.roles`）；非教材不可选标准本 */
  textbook: boolean;
}

/** GET …/merge：合并屏开场读数（只读，零写入） */
export interface MergeOverview {
  course_id: string;
  standard_book_id: string;
  books: MergeBookOption[];
  chapters: number;
  points: number;
  aliased: number;
  multi_source: number;
  ready: boolean;
}

export interface MergeRejected {
  index: number;
  reason: string;
}

export interface MergeAppliedOp {
  op: string;
  scope: string;
  ok: boolean;
  target_kp_id?: string | null;
  name?: string | null;
  chapter?: string;
  reason?: string;
}

export interface MergeScopeStats {
  added: number;
  modified: number;
  merged: number;
  rejected: number;
  noop: number;
}

export interface MergeApplyResponse {
  course_id: string;
  standard_book_id: string;
  standard_rows_updated: number;
  snapshot: { rows: number; path: string };
  proposal: {
    model_ref: string;
    llm_called: boolean;
    ops: Record<string, unknown>[];
    rejected: MergeRejected[];
  };
  result: {
    chapters: MergeScopeStats;
    points: MergeScopeStats;
    books: Record<string, { ops: number }>;
    applied: MergeAppliedOp[];
  };
}

/** 合并一步的等待上限：一次模型判定＋逐条落笔（真机按多本教材的量级放宽到 5 分钟）。 */
export const KP_MERGE_TIMEOUT_MS = 300_000;

export function getCourseMerge(courseId: string, opts?: ApiRequestOptions): Promise<MergeOverview> {
  return api.get<MergeOverview>(`/learn/courses/${courseId}/merge`, opts);
}

export function setCourseMergeStandard(
  courseId: string, bookRef: string, opts?: ApiRequestOptions,
): Promise<{ standard_book_id: string; rows_updated: number; persisted: boolean }> {
  return api.put(`/learn/courses/${courseId}/merge/standard`, { book_ref: bookRef }, opts);
}

/**
 * POST …/merge/apply：写前快照 → 提案 → 校验 → 自动落笔（R3 甲；人工只做备份）。
 * `requirement`＝本轮人工要求，入提示词「本轮人工要求」节（≤800 字；空串视同未填，REQ-166）。
 */
export function applyCourseMerge(
  courseId: string,
  standardBookId?: string,
  opts?: ApiRequestOptions,
  requirement?: string,
): Promise<MergeApplyResponse> {
  const body: Record<string, string> = {};
  if (standardBookId) body.standard_book_id = standardBookId;
  const wanted = (requirement ?? '').trim();
  if (wanted) body.requirement = wanted;
  return api.post<MergeApplyResponse>(
    `/learn/courses/${courseId}/merge/apply`, body, { timeoutMs: KP_MERGE_TIMEOUT_MS, ...opts },
  );
}

/** 长文正文读腿响应：指针缺失/悬空都明示（available=false + 中文 reason），不静默回落空串 */
export interface NarrativeResponse {
  kp_id: string;
  narrative_ref: string;
  available: boolean;
  content: string;
  reason: string;
  bytes?: number;
  truncated?: boolean;
}

/** GET /api/v1/learn/knowledge-points/{kp_id}/narrative：按 `narrative_ref` 取长文正文 */
export function getPointNarrative(kpId: string, opts?: ApiRequestOptions): Promise<NarrativeResponse> {
  return api.get<NarrativeResponse>(`/learn/knowledge-points/${kpId}/narrative`, opts);
}

/* ---------- 知识点主表的列／登记／改（根侧自有面，梳理屏的阶段一写腿） ---------- */

/**
 * 跨课检索的过滤位。主表无书过滤参数（`GET /learn/knowledge-points` 只吃
 * domain／course／type／q），按书列点只能在客户端沿父 outline 归组。
 */
export interface KnowledgePointQuery {
  domain?: string;
  course?: string;
  type?: KnowledgePointType;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface KnowledgePointListResponse {
  points: KnowledgePoint[];
  total: number;
}

/** GET /api/v1/learn/knowledge-points：知识点跨课程检索（学习面判据＝排除驳回行，其余照画） */
export function listKnowledgePoints(
  query: KnowledgePointQuery = {},
  opts?: ApiRequestOptions,
): Promise<KnowledgePointListResponse> {
  return api.get<KnowledgePointListResponse>('/learn/knowledge-points', {
    ...opts,
    params: {
      domain: query.domain,
      course: query.course,
      type: query.type,
      q: query.q,
      limit: query.limit === undefined ? undefined : String(query.limit),
      offset: query.offset === undefined ? undefined : String(query.offset),
    },
  });
}

/**
 * 直登记入参＝主表 `PointCreateBody` 的前端镜像：缺席的键不出现，服务端按入参快照补齐坐标标签。
 * `narrative_ref` 只接受数据根 `parsed/` 下的相对路径（服务端双闸，越界 422）。
 */
export interface KpCreateInput {
  course_id: string;
  name: string;
  domain_id?: string;
  domain_label?: string;
  course_label?: string;
  /** 显式 null／缺席＝未归档池；父级非 outline 或跨课程 409，父不存在 404 */
  parent_kp_id?: string | null;
  type?: KnowledgePointType | null;
  summary?: string;
  aliases?: string[];
  narrative_ref?: string;
  anchors?: KpAnchor[];
  order_hint?: number | null;
  /** 梳理侧节点稳定身份（提升幂等锚），一经发放不可变 */
  from_detail_id?: string;
}

/** POST /api/v1/learn/knowledge-points：point 行直登记（写入本表这一动作即承载确认） */
export function createKnowledgePoint(
  body: KpCreateInput,
  opts?: ApiRequestOptions,
): Promise<KnowledgePoint> {
  return api.post<KnowledgePoint>('/learn/knowledge-points', body, opts);
}

/** 改列白名单（服务端 `extra="forbid"`）：确认位与四分类不走本面 */
export interface KpPatchInput {
  parent_kp_id?: string | null;
  name?: string;
  order_hint?: number | null;
  summary?: string;
}

/** PATCH /api/v1/learn/knowledge-points/{kp_id}：只写被点名的键（缺席与显式 null 是两件事） */
export function patchKnowledgePoint(
  kpId: string,
  body: KpPatchInput,
  opts?: ApiRequestOptions,
): Promise<KnowledgePoint> {
  return api.patch<KnowledgePoint>(`/learn/knowledge-points/${kpId}`, body, opts);
}

/** GET /api/v1/learn/courses/{id}/outline：章节树一次取全（前序平铺 + 每节点知识点计数） */
export function getOutline(
  courseId: string,
  bookRef?: string,
  opts?: ApiRequestOptions,
): Promise<OutlineResponse> {
  return api.get<OutlineResponse>(`/learn/courses/${courseId}/outline`, {
    ...opts,
    params: { book: bookRef || undefined },
  });
}

export interface OutlineResponse {
  course_id: string;
  book_ref: string;
  outline: OutlineRow[];
}

/** PUT /api/v1/learn/courses/{id}/outline：目录确认后整树幂等替换（页范围＝PDF 页序） */
export function putOutline(
  courseId: string,
  body: { book_ref: string; tree: unknown[] },
  opts?: ApiRequestOptions,
): Promise<OutlineResponse & { reused?: number }> {
  return api.put<OutlineResponse & { reused?: number }>(`/learn/courses/${courseId}/outline`, body, opts);
}

/* ---------- 注解按需生成（章＝写章行，条＝追加主表 angles） ---------- */

/** 注解用途：章＝章节总结／学习要点，条＝总结与注解（part 与目标层不匹配＝422） */
export type AnnotationPart = 'summary' | 'key_points' | 'annotation';

/** 按需生成一次的同步等待上限：全链同档 600s（网关 `QED_LLM_TIMEOUT`、8900→8902 透传、客户腿四处同值） */
export const ANNOTATION_TIMEOUT_MS = 600_000;

export interface AnnotationGenerateBody {
  course_id: string;
  target_kind: 'chapter' | 'point';
  kp_id: string;
  part: AnnotationPart;
}

export interface AnnotationGenerateResult {
  ok: boolean;
  target: { kind: string; kp_id: string; name: string };
  /** target_kind=chapter：写回章行后的成品位 */
  chapter?: { kp_id: string; summary: string; key_points: string[] };
  /** target_kind=point：追加 angles 后的主表整行 */
  point?: KnowledgePoint;
}

/**
 * POST /api/v1/learn/annotations/generate：按需生成注解（`part × target` 闭集外的组合 422）。
 * 章级覆写章行 `summary`／`meta.chapter_key_points` 并服务端 60s 节流；
 * 条级 `summary` 覆写主表 `summary`（与人工「保存结果」同一列），条级 `annotation` 追加主表 `angles` 一元素
 * （同角不堆叠，只更新 note）；长文仍只由 `narrative_ref` 指，本端点不写正文。
 */
export function generateAnnotation(
  body: AnnotationGenerateBody,
  opts?: ApiRequestOptions,
): Promise<AnnotationGenerateResult> {
  return api.post<AnnotationGenerateResult>('/learn/annotations/generate', body, {
    timeoutMs: ANNOTATION_TIMEOUT_MS,
    ...opts,
  });
}

/* ---------- M2 练习与复习 ---------- */

/** 题源书目行（`qt_books.roles` 过滤 + 8902 解析态联查；课程归属空则回退解析表） */
export interface QuestionBook {
  book_id: string;
  title: string;
  roles: string[];
  course_id: string;
  parse_status: string;
  page_count: number;
  /** 已有解析产物的页数——0＝该页范围必然全 404，不可作题源 */
  parsed_pages: number;
}

/** 题面投影（缝 2：不含 expected_answer/keywords/explanation） */
export interface QuestionRow {
  question_id: string;
  course_id: string;
  kp_id: string | null;
  kind: 'quiz' | 'flashcard';
  question_type: 'choice' | 'short' | 'open' | null;
  stem: string;
  options: Array<{ label: string; body: string }> | null;
  answer_back: string;
  difficulty: string;
  kp_type: KnowledgePointType | null;
  source_kind: string;
  book_ref: string;
  source_ref: Record<string, unknown> | null;
  answer_source: string;
  gen_batch: string;
  model_ref: string;
  meta: Record<string, unknown>;
  retired: boolean;
  created_at: string;
  updated_at: string;
  [key: string]: unknown;
}

/** 判分趋势（D9 C1 退列后仍按原字段名回传；只出现在响应，不在作答行上） */
export type ScoreTrend = 'new' | 'improved' | 'declined' | 'unchanged';

/** 作答行（`qe_attempt` 投影；趋势/调度态一律读时派生，不落列） */
export interface AttemptRow {
  attempt_id: number;
  question_id: string;
  course_id: string;
  kp_id: string | null;
  user_answer: string;
  is_correct: boolean;
  method: string;
  judge_note: string;
  resolved: boolean;
  bookmarked: boolean;
  origin: 'new' | 'review' | 'manual';
  review_date: string | null;
  answered_at: string;
  [key: string]: unknown;
}

/** 判分响应里的复习回写位（重放派生的下一到期） */
export interface ReviewWriteBack {
  target_kind: string;
  target_id: string;
  kp_type: KnowledgePointType | null;
  interval_index: number;
  due_at: string;
  next_due_at: string;
}

export interface AttemptResponse {
  attempt_id: number;
  question_id: string;
  is_correct: boolean;
  method: string;
  judge_note: string;
  score_trend: ScoreTrend;
  resolved: boolean;
  answered_at: string;
  expected_answer: string | null;
  explanation: string | null;
  review: ReviewWriteBack;
}

/** 到期队列行（D3 重放派生，只有题粒度一种形态） */
export interface ReviewDueTask {
  target_kind: 'question';
  target_id: string;
  course_id: string;
  kp_id: string | null;
  kp_type: KnowledgePointType | null;
  interval_index: number;
  due_at: string;
  priority: number;
  reason: 'wrong' | 'type';
  overdue_days: number;
  question: QuestionRow | null;
}

/** 错题本行（派生，一题一行取最近作答） */
export interface MistakeItem {
  question: QuestionRow;
  last_attempt: AttemptRow;
  attempt_count: number;
  wrong_count: number;
  is_correct: boolean;
  resolved: boolean;
  bookmarked: boolean;
  score_trend: ScoreTrend;
  due_today: boolean;
}

export interface MistakeStats {
  total: number;
  wrong: number;
  unresolved: number;
  bookmarked: number;
  due_today: number;
}

/** GET /api/v1/learn/question-books：题源书目（R-10 根侧透传 + roles 过滤） */
export function getQuestionBooks(
  courseId?: string,
  role?: string,
  opts?: ApiRequestOptions,
): Promise<{ course_id: string; books: QuestionBook[] }> {
  return api.get<{ course_id: string; books: QuestionBook[] }>('/learn/question-books', {
    ...opts,
    params: { course: courseId, role },
  });
}

/** POST /api/v1/learn/questions：人工确认后批量入库（`stem_hash` 幂等跳重） */
export function addQuestions(
  body: {
    course_id: string;
    gen_batch?: string;
    model_ref?: string;
    questions: Array<Record<string, unknown>>;
  },
  opts?: ApiRequestOptions,
): Promise<{
  created: number;
  skipped_duplicates: number;
  gen_batch: string;
  model_ref: string;
  questions: QuestionRow[];
}> {
  return api.post('/learn/questions', body, opts);
}

/** GET /api/v1/learn/questions：题库浏览（题面投影） */
export function listQuestions(
  params: Record<string, string | undefined> = {},
  opts?: ApiRequestOptions,
): Promise<{ questions: QuestionRow[]; total: number }> {
  return api.get<{ questions: QuestionRow[]; total: number }>('/learn/questions', { ...opts, params });
}

/** 选题计划行（REQ-130 §B3：后端按进度门＋简单可用序算出的有序题列，题面投影不含判分三列） */
export interface PracticePlanItem {
  question_id: string;
  /** 计划内 1 起全局连续位（服务端按排序赋值；前端位次只作显示与推进，不回传） */
  index: number;
  course_id: string;
  course_label: string;
  domain_id: string;
  /** 归属知识点；空串＝课程级题（不猜归属） */
  kp_id: string;
  kp_title: string;
  /** 溯源字段：§7 同步腿落的原书与页键，核心屏当前不渲染（§4 序 3，用户 2026-11-18 裁「人读不懂」） */
  source_book: string;
  page_start: number | null;
  /** 题解正文（`answer_back`／`explanation`）给不给得出。显示门（§6）后能出列的行恒为 `true`，本字段只作服务端自证，前端不复制该判据 */
  has_solution: boolean;
  stem: string;
  kind: string;
  question_type: string;
  options: Array<{ label: string; text?: string } | string>;
}

/** 选题计划门计数：服务端自证与排障读数。2026-11-22 用户令＝筛选全在后端，前端不据此渲染任何空态分支。 */
export interface PracticePlanGate {
  courses_total: number;
  courses_unlocked: number;
  questions_total: number;
  questions_gated: number;
  /** 已解锁课程里被显示门滤掉的行数（服务端 `has_solution()` 不过＝不出列，§6） */
  questions_unsolved: number;
}

/** GET /api/v1/learn/practice/plan：领域选题计划（只读、零写；`total` 是截断前全池长度） */
export function getPracticePlan(
  domain: string,
  maxItems?: number,
  opts?: ApiRequestOptions,
): Promise<{ domain_id: string; items: PracticePlanItem[]; total: number; gate: PracticePlanGate }> {
  return api.get<{ domain_id: string; items: PracticePlanItem[]; total: number; gate: PracticePlanGate }>(
    '/learn/practice/plan',
    { ...opts, params: { domain, max_items: maxItems === undefined ? undefined : String(maxItems) } },
  );
}

/** 单题按需解答（§B4 练习域唯一白名单式放行点：学习者显式点开才下发判分依据） */
export interface QuestionSolution {
  question_id: string;
  answer_back: string;
  explanation: string;
  expected_answer: string;
  keywords: string[];
  /** 题解来源闭集：same_page／solution_section／sibling_book／manual／llm／none */
  source: string;
}

/** GET /api/v1/learn/questions/{id}/solution：单题按需解答（无题解可给＝404） */
export function getQuestionSolution(
  questionId: string,
  opts?: ApiRequestOptions,
): Promise<QuestionSolution> {
  return api.get<QuestionSolution>(`/learn/questions/${encodeURIComponent(questionId)}/solution`, opts);
}

/** PATCH /api/v1/learn/questions/{id}：人工面白名单 */
export function patchQuestion(
  questionId: string,
  body: Record<string, unknown>,
  opts?: ApiRequestOptions,
): Promise<QuestionRow> {
  return api.patch<QuestionRow>(`/learn/questions/${questionId}`, body, opts);
}

/** POST /api/v1/learn/attempts：提交作答（同事务判分，判分依据只在此回传） */
export function addAttempt(
  body: {
    question_id: string;
    user_answer: string;
    origin?: 'new' | 'review' | 'manual';
    review_date?: string | null;
    self_result?: 'correct' | 'again';
  },
  opts?: ApiRequestOptions,
): Promise<AttemptResponse> {
  return api.post<AttemptResponse>('/learn/attempts', body, opts);
}

/** GET /api/v1/learn/review/due：到期复习队列（`qe_attempt` 流水重放派生） */
export function getReviewDue(
  courseId?: string,
  maxTasks?: number,
  opts?: ApiRequestOptions,
): Promise<{ course_id: string; tasks: ReviewDueTask[]; total_due: number }> {
  return api.get<{ course_id: string; tasks: ReviewDueTask[]; total_due: number }>('/learn/review/due', {
    ...opts,
    params: { course: courseId, max_tasks: maxTasks === undefined ? undefined : String(maxTasks) },
  });
}

/** GET /api/v1/learn/mistakes：错题本（读时派生） */
export function listMistakes(
  params: Record<string, string | undefined> = {},
  opts?: ApiRequestOptions,
): Promise<{ items: MistakeItem[]; total: number; stats: MistakeStats }> {
  return api.get<{ items: MistakeItem[]; total: number; stats: MistakeStats }>('/learn/mistakes', {
    ...opts,
    params,
  });
}

/** PATCH /api/v1/learn/attempts/{id}：错题本人工位（收藏 / 已解决，R6 纯人工） */
export function patchAttempt(
  attemptId: number,
  body: { bookmarked?: boolean; resolved?: boolean },
  opts?: ApiRequestOptions,
): Promise<AttemptRow> {
  return api.patch<AttemptRow>(`/learn/attempts/${attemptId}`, body, opts);
}

/* ---------- M1 学习面（qe_learning：course 行 + kp 行，单表继承） ---------- */

/** 派生课程态（`derived.status` 闭集；编译态随链路退役） */
export type LearnCourseStatus = 'draft' | 'learning' | 'completed';

/** 选课态（course 行 `status` 列闭集，与派生态两口径） */
export type LearnEnrollStatus = 'active' | 'paused' | 'done';

/** 知识点落笔态（kp 行 `status` 闭集） */
export type LearnerKpStatus = 'done' | 'skipped' | 'pending';

export interface CourseResource {
  kind: 'book' | 'af_version' | 'knowledge';
  ref_id: string;
  label: string;
  /** 书架清单的教材级忽略位（落 resources JSON 键，零 DDL；缺省＝未忽略） */
  dismissed?: boolean;
}

/** 教材级进度（`derived.books`）：计数单位行按取材 `source_ref.ref_id` 归集 */
export interface LearnBookProgress {
  ref_id: string;
  label: string;
  total: number;
  done: number;
  skipped?: number;
  percent: number;
  /** 8901 书目腿 `qt_books.roles` 原样数组（取不到＝空）；判据不在前端重算 */
  roles?: string[];
  /** 服务端单一判据的派生位：`false`＝习题集／答案本，退出课程学习面（REQ-144 T5）；缺失＝未知，按教材走 */
  textbook?: boolean;
  /** 书级四态（REQ-167）：none 未开始／curating 梳理中／machine 机器梳理完成／done 人工确认完成 */
  stage?: BookStage;
  intro?: string;
  position?: string;
  position_label?: string;
  page_count?: number;
}

/** 书级四态（书目层统计在根侧派生，AF 停机也可读）：浅绿＝machine，深绿＝done */
export type BookStage = 'none' | 'curating' | 'machine' | 'done';

/** 本地页正文（8900 直读数据根，形状同 8902 页接口；`markdown` 只在本地腿缺席） */
export interface LearnPageData {
  page_no: number;
  image_url: string;
  blocks: BlocksPage | Block[] | null;
  [key: string]: unknown;
}

/** GET /api/v1/learn/courses/{course_id}/books/{book_id}/pages/{page_no}：正文与页图直读数据根 */
export function getLearnBookPage(
  courseId: string,
  bookId: string,
  pageNo: number,
  opts?: ApiRequestOptions,
): Promise<LearnPageData> {
  return api.get<LearnPageData>(
    `/learn/courses/${courseId}/books/${bookId}/pages/${pageNo}`,
    opts,
  );
}

/** 进度响应（`GET …/progress` 与 `derived` 的共同底座；游标＝门游标） */
export interface LearnProgress {
  total: number;
  done: number;
  skipped: number;
  percent: number;
  /** 门游标：第一个未掌握且未被显式让位的知识点行派生键 */
  current_unit_id: string | null;
  completed: boolean;
  mastered: number;
  /** 下一步建议（三态优先：到期复习 → 第一个未掌握 → 结课） */
  next_unit_id: string | null;
  provenance: { system: number; learner: number };
}

export interface LearnDerived extends LearnProgress {
  status: LearnCourseStatus;
  books: LearnBookProgress[];
}

/** 学习课程行＝qe_learning course 行 + 共享目录名称（R5 引用不复制：名称/领域/track 只来自 qed_course） */
export interface LearnCourse {
  /** ＝共享 `qed_course.course_id`（D4：不再有两套课程 ID） */
  learn_course_id: string;
  status: LearnEnrollStatus;
  name: string;
  domain_id: string;
  track: string;
  description: string;
  resources: CourseResource[];
  /** 学习者给定的推进顺序（空＝按默认序） */
  kp_path: string[];
  learner_note: string;
  created_at: string;
  updated_at: string;
  /** 序列里的知识点条数（＝门与游标的计数单位） */
  unit_count?: number;
  derived: LearnDerived;
}

/** kp 行投影（学习者对某条知识点的独立记录，跨课程共享，不随退课删除） */
export interface KpLearnerRow {
  kp_id: string;
  status: LearnerKpStatus;
  /** 质性门判定（未判定＝null） */
  qualitative_passed: boolean | null;
  qualitative_note: string;
  assessed_by: string;
  assessed_at: string | null;
  learner_note: string;
  updated_at: string;
  /** 撤销终态位且无质性痕迹时整行删除 */
  removed?: boolean;
}

export interface CreateLearnCourseBody {
  course_id: string;
  resources: CourseResource[];
  kp_path?: string[];
  learner_note?: string;
}

export type PatchLearnCourseBody = Partial<CreateLearnCourseBody> & { status?: LearnEnrollStatus };

/** GET /api/v1/learn/courses：学习课程列表（含派生进度） */
export function listLearnCourses(opts?: ApiRequestOptions): Promise<{ courses: LearnCourse[] }> {
  return api.get<{ courses: LearnCourse[] }>('/learn/courses', opts);
}

/** POST /api/v1/learn/courses：把一门共享课程加入学习面（已在学习面 409、素材为空 409） */
export function createLearnCourse(
  body: CreateLearnCourseBody,
  opts?: ApiRequestOptions,
): Promise<LearnCourse> {
  return api.post<LearnCourse>('/learn/courses', body, opts);
}

/** GET /api/v1/learn/courses/{learn_course_id}：详情聚合（含 derived 与 unit_count） */
export function getLearnCourse(courseId: string, opts?: ApiRequestOptions): Promise<LearnCourse> {
  return api.get<LearnCourse>(`/learn/courses/${courseId}`, opts);
}

/** PATCH /api/v1/learn/courses/{id}：改选课态/备注/顺序或整列提交 resources（教材忽略位走此通道） */
export function patchLearnCourse(
  courseId: string,
  body: PatchLearnCourseBody,
  opts?: ApiRequestOptions,
): Promise<LearnCourse> {
  return api.patch<LearnCourse>(`/learn/courses/${courseId}`, body, opts);
}

/** DELETE /api/v1/learn/courses/{id}：退课只删 course 行，kp 行不随课程删除（D4） */
export function deleteLearnCourse(courseId: string, opts?: ApiRequestOptions): Promise<{ deleted: string }> {
  return api.del<{ deleted: string }>(`/learn/courses/${courseId}`, opts);
}

/** GET /api/v1/learn/courses/{id}/progress：派生进度 + 门态（只读，看板数据源） */
export function getLearnProgress(courseId: string, opts?: ApiRequestOptions): Promise<LearnProgress> {
  return api.get<LearnProgress>(`/learn/courses/${courseId}/progress`, opts);
}

/**
 * POST /api/v1/learn/courses/{id}/progress：勾选落笔（done/skipped/pending）。
 * `note` 走同一请求：kp 行不存在时备注不生效（整行被撤销删除时随行作废）。
 */
export function setLearnProgress(
  courseId: string,
  body: { kp_id: string; status: LearnerKpStatus; note?: string },
  opts?: ApiRequestOptions,
): Promise<KpLearnerRow & { derived: LearnProgress }> {
  return api.post(`/learn/courses/${courseId}/progress`, body, opts);
}

/** 逐知识点门态行（分数与结论一律读时派生） */
export interface MasteryItem {
  unit_id: string;
  kp_id: string;
  kp_type: string;
  gate: 'qualitative' | 'quantitative';
  mastery: number;
  threshold: number;
  attempt_count: number;
  /** 过门来源：system=判分算出来的，learner=自己勾的/质性自评过的，''=还没过 */
  provenance: '' | 'system' | 'learner';
  status: 'mastered' | 'learning' | 'new';
  qualitative_passed: boolean | null;
  due_reviews: number;
}

export interface MasteryNextStep {
  action: 'review' | 'probe' | 'assess' | 'practice' | 'complete';
  unit_id: string;
  kp_id: string;
  reason: string;
}

export interface CourseMasteryResponse {
  items: MasteryItem[];
  next_step: MasteryNextStep;
  summary: { total: number; mastered: number; learning: number; new: number };
}

/** GET /api/v1/learn/courses/{id}/mastery：逐知识点门态（主链 M-3） */
export function getCourseMastery(courseId: string, opts?: ApiRequestOptions): Promise<CourseMasteryResponse> {
  return api.get<CourseMasteryResponse>(`/learn/courses/${courseId}/mastery`, opts);
}

/** POST /api/v1/learn/courses/{id}/mastery/assess：质性门判定（量化型 409 拒绝） */
export function assessCourseMastery(
  courseId: string,
  body: { kp_id: string; passed: boolean; note?: string; by?: 'learner' },
  opts?: ApiRequestOptions,
): Promise<{ item: MasteryItem; kp_row: KpLearnerRow; next_step: MasteryNextStep }> {
  return api.post(`/learn/courses/${courseId}/mastery/assess`, body, opts);
}

/** 习题同步状态四数（8900 现算，零 DDL）：供梳理屏第三行「同步状态」弹窗展示 */
export interface ExerciseSyncStatus {
  course_id: string;
  book_ref: string;
  /** 在册题行（rejected 不计） */
  exercise_rows: number;
  /** 已确认且有题包＝供给门会投影的规模 */
  confirmed_with_pack: number;
  /** 题库里 source_ref.node_id 非空的已梳行 */
  synced: number;
  /** 还差多少题没投影 */
  gap: number;
  /** 这些题的解题上游 node_id（「只补未同步」的处理集合） */
  pending_node_ids: string[];
}

/** GET /api/v1/learn/courses/{id}/exercises/sync/status?book= */
export function getExerciseSyncStatus(
  courseId: string,
  book: string,
  opts?: ApiRequestOptions,
): Promise<ExerciseSyncStatus> {
  return api.get<ExerciseSyncStatus>(`/learn/courses/${courseId}/exercises/sync/status`, {
    ...opts,
    params: { book },
  });
}

/** 一次同步的逐本报数（与 8900 同步腿返回同形） */
export interface ExerciseSyncBookResult {
  book_ref: string;
  ok: boolean;
  status?: number;
  exercise_rows?: number;
  skipped_rejected?: number;
  skipped_no_pack?: number;
  skipped_unconfirmed?: number;
  skipped_no_problem?: number;
  skipped_no_solution?: number;
  created?: number;
  updated?: number;
  unchanged?: number;
  skipped_duplicates?: number;
}

/** POST /api/v1/learn/courses/{id}/exercises/sync?book=：把已确认题包投影进题库 */
export function syncCourseExercises(
  courseId: string,
  book: string,
  opts?: ApiRequestOptions,
): Promise<{
  course_id: string;
  books: ExerciseSyncBookResult[];
  totals: Record<string, number>;
}> {
  return api.post(`/learn/courses/${courseId}/exercises/sync`, undefined, {
    ...opts,
    params: { book },
  });
}

/** POST /api/v1/learn/courses/{id}/exercises/sync/pending?book=：只补未同步成功的题 */
export function syncPendingExercises(
  courseId: string,
  book: string,
  opts?: ApiRequestOptions,
): Promise<ExerciseSyncBookResult & { course_id: string; book_ref: string; pending: number }> {
  return api.post(`/learn/courses/${courseId}/exercises/sync/pending`, undefined, {
    ...opts,
    params: { book },
  });
}
