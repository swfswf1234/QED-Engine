/**
 * 知识点梳理屏 store（`#/admin/kp-review`，REQ-141 批次 F＋REQ-143 W9・数据源换到 8902 `af_kp`）
 * 设计关联：docs/design/frontend/kp-review-ui.md（暂定）、docs/plans/2026-10-26-kp-generation-leg-and-one-click-summary.md
 * - **唯一事实源**（改判②）：目录、总结、导读、批次提交一律走 `api/kp.ts` 的十条 8900→8902 透传腿；
 *   根侧 §⑥（`/learn/*`）与 §模型（`/llm/*`）在本屏一条都不发——同一屏两套事实源会让「屏读 af_kp、写落 qe_*」。
 * - **教材入选项＝文档解析管理已解析完成**（用户 2026-10-25 补充令）：判据复用 `stores/dashboard.ts` 的
 *   `parseBookLabel(book).label === '已完成'`，本屏不另造第二套完成判定。
 * - **类型四值**（`KA-44`）：行上的 `node_type`（章节／知识点／习题／其他）是读面派生键，屏侧只呈现；
 *   旧读面缺键时按层数退「一层＝章节、其余＝知识点」。点行已随 T14 删净，缓冲只吃目录行。
 * - **书级三态判据＝AF 派生位**（用户 2026-11-06 裁乙案）：完成＝工作区回包 `stage.done`（AF 端按
 *   「总结全覆盖 ∧ 全行确认 ∧ 未定位零枚」三条件合取判），屏侧不拿弱口径自凑；在飞批次一律按梳理中呈现。
 *   旧的三数（`progressOfKpNodes`）只作读数素材（行数／空总结），不再单独构成完成判据。
 * - **在册写腿**＝详情总结 `PATCH /kp/nodes/{node_id}`（带 `if_rev`，乐观并发在屏侧收口）＋
 *   梳理批次 `POST /kp-jobs`（W9：整本或选中行的页区间，可附人工评审意见；第九令⑤补 `stage:'content'` 只补内容）＋
 *   知识点单点重生成 `POST /kp/nodes/{node_id}/summary`（W25③，详情面「重新生成总结」）＋
 *   **确认位** `POST /kp/nodes/{node_id}/confirm`（W8：详情面确认／撤回，422 的缺项清单与 200 同形）＋
 *   **人工补锚** `PATCH /kp/nodes/{node_id}` 的 `anchors` 键（W9：详情面「所属页」整组换锚，带 `if_rev`）。
 *   目录整树 `PUT …/outline` 等仍在册但本批不放行；屏侧不绕回根侧。
 * - **详情面按类型三形**（W27）：章节＝总结可改＋「生成本章总结」＋导读只读＋「生成本章学习导读」；知识点＝
 *   所属章的总结与导读只读＋本点总结可改＋「重新生成总结」；习题／其他＝只名称与类型标注，页脚三钮不可用。
 *   三段成品的生成入口全在本面（2026-11-05 用户令），学习面只展示。
 *   上一个／下一个只走**同级行页序**（`siblingRowsOf`），不再铺「本章知识点」列表；
 *   两者与目录点击共用 `selectNode` 一枚游标，目录选中线、正文页区间、详情同点移动。
 * - 页区间不是列：读面派生两键 `page_start`／`page_end`（`KA-42`：目录行＝到下一枚目录行起点前 −1 页，点行＝
 *   自己锚点两端）优先，缺键（在飞 `draft` 行、旧读面）才退回 `anchors` 的最小／最大页（`KA-25`：缺省＝整本，故允许空）。
 *   同页两点按块分读＝派生块段两键 `start_block`／`end_block`（`KA-67`）：中栏与读数共用 `bodyCutOf`／`bodyTailOf`
 *   两刀，一个点只读自己那段，不越界到下一个点的标题与正文。
 * - 在飞判据按 `KA-4`／`KA-9`：只认批次进度面的 `in_flight` 与本批 `draft` 行数；流水缺席不等于完成、
 *   读失败不翻判据（崩掉的批次仍留 draft 行），超限只停表、状态保持 running 并指回「刷新」。
 * - **第七令（W16）＝反馈只走弹窗那一句**：受理／拒绝／收口／失败／未写出／停表六口各出一句 antd `message`，
 *   屏侧不再常驻批次号与五格计数；逐轮读失败只进 `job.message`（不每轮敲人），在飞痕迹只剩界面那一句灰字。
 * - **习题面（2026-11-16 用户令，定版）＝目录｜正文｜详情三部分**：目录＝一层章＋待梳理
 *   （2026-11-17 用户令：只保留一个「待梳理」标题、无子标题，悬空题平铺）；正文＝每题一枚方框
 *   （勾选框＋题号＋配对徽章＋题目／习题解两段，点框即勾选）；详情＝类别三值（习题集解+教材习题／
 *   习题集本身／其他类别）＋《重新生成目录》（弹窗二选一：自动生成／手动选择生成）＋章名与勾选
 *   计数＋三枚操作钮（审核成功／重新梳理／整章重新梳理）。目录零行时不再自动链式接习题批，
 *   先走重新生成目录。
 */
import { create } from 'zustand';
import { message } from 'antd';
import { ApiError, describeError } from '../api/client';
import { getBookPage, getParsingTree } from '../api/axiom';
import type { PageData, ParsingTreeNode } from '../api/axiom';
import { parseBookLabel } from './dashboard';
import {
  confirmKpNode, createKpJob, generateKpNarrative, getKpJobProgress, getKpNarrative, getKpWorkspace,
  patchKpNode, regenerateKpSummary,
} from '../api/kp';
import type {
  KpBookStage, KpExercise, KpExerciseItem, KpGenStatus, KpJobProgress, KpNode, KpNodeKind,
  KpReadNodeType,
} from '../api/kp';
import { blocksOf } from '../components/parsing/CompareView';
import { blockText } from '../components/parsing/blocks';
import { PAGE_BATCH, POINT_KEY_PREFIX, rangeOfRef } from './learnWorkbench';
import type { PageEntry, PageRange } from './learnWorkbench';

/** 目录行的本地键＝推进键同形（服务端行）；新增行用 `local:{n}`，提交腿接通后才换身份 */
export const LOCAL_KEY_PREFIX = 'local:';
/** 中栏未选中目录行时的默认落点＝第 1 页（封面／书名页，用户规划第⑤条） */
export const COVER_PAGE = 1;
/** 「知识点合并梳理」的点亮阈值＝本课程整本确认（绿）教材数 ≥ 2（第四批问答：读数改课程口径） */
export const MERGE_MIN_DONE_BOOKS = 2;
/** 批次进度轮询间隔与上限（上限＝20 分钟：整本轮次可跑很久，超限只停表不判失败） */
export const KP_JOB_POLL_MS = 3000;
export const KP_JOB_MAX_POLLS = 400;
/** 人工评审意见上限＝对方 `KA-31`（超限 422 不截断，屏侧同值只为早点可见拒绝） */
export const KP_REVIEW_NOTE_MAX_LEN = 2000;

/** 一键生成的默认修改建议（`KA-48`）：已有成品时按它做简化与通俗化，人可改可清空 */
export const KP_REVISION_NOTE_DEFAULT = '参照已有内容，做简化和通俗化处理';
/** 弹窗这一轮跑哪条腿：`outline`＝重新解析目录（默认）、`content`＝只补内容（`KA-43`） */
export type KpParseStage = 'outline' | 'content';
/** 没有书号就没有提交目标（两枚按钮共用同一句拒绝，不各写一套话术） */
const NO_BOOK_MESSAGE = '先选一本教材：没有 book_id 就没有提交目标。';
/** 停表那一句（第七令：零数字——批次号与五格计数既不进弹窗也不进灰字；灰字后缀消费同一枚常量） */
export const KP_JOB_STOP_MESSAGE = '本批轮询已停表：批次可能仍在跑，点「刷新」重读工作区与账面。';
/** 流水缺席那一句（`KA-9`：禁拿缺席当完成，报的是「没写出」而不是「已完成」） */
const KP_JOB_NO_LEDGER_MESSAGE = '本批已不在飞，但流水未写出：账面结果以工作区读数为准。';

/**
 * 习题集类别三值（2026-11-16 用户令）：详情只出这三句，AF 的键名不上屏。
 * 有人工或 AF 目标＝「习题集解+教材习题」；无目标有题行＝「习题集本身」；其余＝「其他类别」。
 */
export type ExerciseSolutionKind = 'companion' | 'self_collection' | 'other';

export const EXERCISE_SOLUTION_KIND_LABEL: Record<ExerciseSolutionKind, string> = {
  companion: '习题集解+教材习题',
  self_collection: '习题集本身',
  other: '其他类别',
};

export function exerciseSolutionKindOf(
  exercise: KpExercise | null,
  targetId: string | null,
): ExerciseSolutionKind {
  const target = targetId ?? exercise?.target_book_id ?? '';
  if (target) return 'companion';
  if ((exercise?.items.length ?? 0) > 0) return 'self_collection';
  return 'other';
}

/**
 * 审核读数（`KA-70`）：`ok` 四问都过、`suspect` 拿不准交人看、`reject` 明确错了；
 * `failed` 不是结论——只说明这一题的审核腿没判出来（读失败），与三态同列上屏。
 */
export type ExerciseVerifyVerdict = 'ok' | 'suspect' | 'reject' | 'failed';

/** 快捷勾选组：全部题行 ＋ 四种审核读数（成功＝`ok`；`failed` 单列一组） */
export type ExerciseSelectPreset = 'all' | 'ok' | 'suspect' | 'reject' | 'failed';
/** 快捷勾选的范围（2026-11-24 用户令）：`chapter`＝当前章（默认）、`book`＝全本 */
export type ExerciseSelectScope = 'chapter' | 'book';

/** 审核读数唯一文案表（`kp-review-ui` §11）：键名不上屏，屏上只出这四句 */
export const EXERCISE_VERIFY_LABEL: Record<ExerciseVerifyVerdict, string> = {
  ok: '确认',
  suspect: '存疑',
  reject: '否认',
  failed: '审核失败',
};

/** 色值表：三态结论各一色；`failed` 用默认中性色（不是第四种结论） */
export const EXERCISE_VERIFY_COLOR: Record<ExerciseVerifyVerdict, string | undefined> = {
  ok: 'success',
  suspect: 'warning',
  reject: 'error',
  failed: undefined,
};

/** 题行的审核徽章读值：`failed` 单列；`done` 且结论在闭集内才给三态，旧批次与域外结论不出徽章 */
export function exerciseVerifyOf(item: KpExerciseItem): ExerciseVerifyVerdict | null {
  if (item.verify_state === 'failed') return 'failed';
  if (item.verify_state !== 'done') return null;
  const verdict = item.verify_verdict ?? '';
  return verdict === 'ok' || verdict === 'suspect' || verdict === 'reject' ? verdict : null;
}

/** 题包正文的三段（`## 题目`／`## 解答`／`## 来源`；来源行是文本、不另解析） */
export interface ExercisePackSections {
  problem: string;
  solution: string;
  source: string;
}

/** 题包正文 → 三段：只按二级标题切，标题以外的行（含 `# 题号`）不进任何一段 */
export function exercisePackSections(text: string): ExercisePackSections {
  const names = { 题目: 'problem', 解答: 'solution', 来源: 'source' } as const;
  const buckets: Record<keyof ExercisePackSections, string[]> = { problem: [], solution: [], source: [] };
  let current: keyof ExercisePackSections | null = null;
  for (const line of text.split(/\r?\n/)) {
    if (/^#\s/.test(line)) {
      current = null;
      continue;
    }
    const heading = line.match(/^##\s*(题目|解答|来源)\s*$/);
    if (heading) {
      current = names[heading[1] as keyof typeof names];
      continue;
    }
    if (current) buckets[current].push(line);
  }
  const order: Array<keyof ExercisePackSections> = ['problem', 'solution', 'source'];
  for (let i = 0; i < order.length - 1; i += 1) {
    const lines = buckets[order[i]];
    const markerIdxs: number[] = [];
    lines.forEach((line, idx) => {
      if (line.trim() === '$$') markerIdxs.push(idx);
    });
    // AF 题包实况：开 `$$` 掉在上一节末尾；悬空标记归下一节，公式才配得成对
    if (markerIdxs.length % 2 === 1) {
      const [marker] = lines.splice(markerIdxs[markerIdxs.length - 1], 1);
      buckets[order[i + 1]].unshift(marker);
    }
  }
  return {
    problem: buckets.problem.join('\n').trim(),
    solution: buckets.solution.join('\n').trim(),
    source: buckets.source.join('\n').trim(),
  };
}

/** 目录行的缓冲态（`af_kp` 行的可编辑镜像＋本地新增） */
export interface DraftNode {
  key: string;
  /** 服务端行才带；本地新增为 null，提交腿接通后才发放身份 */
  nodeId: string | null;
  name: string;
  parentKey: string | null;
  /** 由父链推导（改挂父即重算），不是服务端可覆写的列 */
  depth: number;
  pageStart: number | null;
  pageEnd: number | null;
  /** 起点页那枚锚的最小块号；`null`＝该锚没带块号，中栏按整页起 */
  startBlock: number | null;
  /** 终点页上属于本行的最后一块（派生 `end_block`）；`null`＝整页止，同页两点按块切尾 */
  endBlock: number | null;
  summary: string;
  /** 四值展示类型（`node_type` 读键；旧读面缺键按层数退章节／知识点） */
  nodeType: KpReadNodeType;
  orderHint: number;
  origin: 'server' | 'local';
  dirty: boolean;
  /** 乐观并发序号：写腿只发 `if_rev`＝这一枚，服务端不符即 409 */
  rev: number;
  /** 机器三态（`draft`／`candidate`／`rejected`）：只呈现，屏侧改不了 */
  genStatus: KpGenStatus | '';
  confirmed: number;
}

/** 一次梳理批次的屏侧记账（三态：running → ok／failed） */
export interface KpJobState {
  genBatch: string;
  phase: 'running' | 'ok' | 'failed';
  /** 本批跑的腿：决定在飞灰字与收口那句话（目录／内容／习题） */
  stage: KpParseStage | 'exercise';
  /** 本批计数（五键恒发，缺格记 0） */
  counts: Record<string, number>;
  /** 一句账面读数：失败原文、轮询超限提示、流水未写出提示 */
  message: string;
  polls: number;
  /** 这一批的人工评审意见（提交时的值；终态后被流水里的存档值覆写） */
  reviewNote: string;
}

export interface SectionStats {
  pages: number;
  blocks: number;
  chars: number;
}

/** 置灰四项（换源后：`reparse`／`kp.workspace`／生成腿／W8 确认腿均已放行，`kp.detail_write` 换成在册的导读写腿） */
export type DisabledLeg =
  | 'outline.submit' | 'kp.review_flags' | 'kp.export'
  | 'narrative.write';

/** 乙类＝端点在册但本批放行范围外（现网没有丙类：生成腿由 W25③ 补齐、确认腿由 W8 放行） */
export const DISABLED_LEGS: { leg: DisabledLeg; label: string; text: string; kind: 'out-of-scope' }[] = [
  {
    leg: 'outline.submit',
    label: '提交目录',
    text: '端点在册・本批放行范围外（`PUT /books/{book_id}/kp/outline` 一按即改 8902 的目录正本）',
    kind: 'out-of-scope',
  },
  {
    leg: 'kp.review_flags',
    label: '待复核标记处置',
    text: '端点在册・本批放行范围外（标记只读呈现，处置与解除不在本屏写）',
    kind: 'out-of-scope',
  },
  {
    leg: 'kp.export',
    label: '已确认视图导出',
    text: '端点在册・本批放行范围外（`GET …/kp/export` 只给 `confirmed=1`，属提升腿的读面）',
    kind: 'out-of-scope',
  },
  {
    leg: 'narrative.write',
    label: '导读保存',
    text: '端点在册・本批放行范围外（`PUT …/narrative` 一按即覆写 8902 盘上的导读正本）',
    kind: 'out-of-scope',
  },
];

/** 选书行三框的候选（数据源＝`GET /parsing/tree`，顺序与解析管理屏同源） */
export interface CatalogBook {
  book_id: string;
  label: string;
  /** `parseBookLabel` 的书级结局（「已完成」才入选项） */
  parse_label: string;
  /** AF `doc_kind`：`textbook`／`exercise`；空串=未声明（选书行两框都不列，受理必 422） */
  doc_kind: string;
}

export interface CatalogCourse {
  course_id: string;
  name: string;
  domain_id: string;
  /** 入选项教材＝解析已完成的书（用户补充令） */
  books: CatalogBook[];
}

export interface CatalogDomain {
  domain_id: string;
  name: string;
  courses: CatalogCourse[];
}

/**
 * 单本教材的梳理态事实：目录行数、子树里没点的目录行、总结为空的在册点行，
 * 外加「由 AF 回包直接搬来、屏侧不自行判定」的位：
 * `afDone`＝`stage.done`（三条件合取在 AF 端判；键缺席／旧读数一律不为真）、
 * `exerciseDone`＝`exercise.done`（习题书唯一完成读法）、`exerciseRows`＝题行数（判「未开始／梳理中」）、
 * `inFlight`＝`in_flight_batch` 非空（在飞不算绿）。各键都可缺，缺席按 `false`／零。
 */
export interface BookProgress {
  rows: number;
  pending: number;
  emptySummaries: number;
  /** AF／根侧回包的书级派生读数原值：四态的机器口径只从这里取，屏侧不自算空总结与未定位 */
  stage?: KpBookStage;
  afDone?: boolean;
  exerciseDone?: boolean;
  exerciseRows?: number;
  inFlight?: boolean;
}

/** 书级四态（唯一出处）：未开始＝无在册目录行；梳理中＝有行或批次在飞；
 *  机器梳理完成＝阶段读数齐、确认未满（浅绿）；完成＝AF 派生 `done`（深绿）。 */
export type BookStage = 'none' | 'curating' | 'machine' | 'done';

/** 书种分维（2026-11-07 习题集面）：教材认 `stage.done`，习题集只认 `exercise.done`，两维互不冒充 */
export type BookFace = 'textbook' | 'exercise';

/**
 * 逐本判态：在飞优先于绿（重新解析期间即使旧行三条件已齐也是「梳理中」），
 * `afDone` 只认 AF 回包的原值——屏侧不拿总结齐、确认位之类的弱口径凑一代假绿。
 * 浅绿（机器梳理完成）同样只认回包的 `stage` 读数：有行、空总结零、未定位零、确认未满；
 * 任一缺口或旧回包缺 stage 都退回梳理中，不凭屏侧三数自造。
 * 习题集是另一维：`stage.done` 的统计域只有章／点，习题书上恒不构成完成，只认 `exercise.done`。
 */
export function stageOfBook(progress: BookProgress | undefined, kind: BookFace = 'textbook'): BookStage {
  if (!progress) return 'none';
  if (progress.inFlight === true) return 'curating';
  if (kind === 'exercise') {
    if (progress.exerciseDone === true) return 'done';
    return (progress.exerciseRows ?? 0) > 0 ? 'curating' : 'none';
  }
  if (progress.afDone === true) return 'done';
  const stage = progress.stage;
  if (
    stage !== undefined
    && stage.rows > 0
    && stage.blank_summaries === 0
    && stage.unlocated_rows === 0
    && stage.endorsed_rows < stage.rows
  ) {
    return 'machine';
  }
  return progress.rows > 0 ? 'curating' : 'none';
}

/** `rejected`＝让位的行：对方工作区照发（不藏行），屏侧一律不吃 */
function isLive(row: KpNode): boolean {
  return row.gen_status !== 'rejected';
}

/**
 * 四值类型（`KA-44`）：读键 `node_type` 优先；旧读面缺键时按层数退「一层＝章节、其余＝知识点」。
 * 习题／其他只由读键给出——缺键的旧读面没有这两类，屏上不留假想值。
 */
function readNodeType(row: KpNode, depth: number): KpReadNodeType {
  const given = row.node_type;
  if (given === 'chapter' || given === 'point' || given === 'exercise' || given === 'other') return given;
  return depth <= 1 ? 'chapter' : 'point';
}

function outlineRowsOf(rows: readonly KpNode[]): KpNode[] {
  return rows.filter((row) => row.node_kind === 'outline');
}

/** 沿父链上溯到第一枚目录行（穿过点行；`hop` 上限防环）；认不到＝未归档 */
function anchorOf(
  parentId: string | null | undefined,
  parentOf: Map<string, string>,
  kindOf: Map<string, KpNodeKind>,
  outlineIds: Set<string>,
): string | null {
  let cursor = parentId ?? null;
  for (let hop = 0; hop < 16 && cursor; hop += 1) {
    if (outlineIds.has(cursor) && kindOf.get(cursor) === 'outline') return cursor;
    cursor = parentOf.get(cursor) || null;
  }
  return null;
}

/**
 * 整册工作区行 → 按书聚合的完成三数：目录行按 `book_id` 归行，**章节与知识点行自身**的总结为空即计 `pending`
 * （习题／其他按令不写总结、不入账）。遗留 `node_kind='point'` 行（T14 删行前的旧书）仍按旧账计入
 * `emptySummaries`；认不到目录行的点不计入任何一本——它还不算这本书梳理出来的结果。
 */
export function progressOfKpNodes(rows: readonly KpNode[]): Map<string, BookProgress> {
  const live = rows.filter(isLive);
  const outline = outlineRowsOf(live);
  const points = live.filter((row) => row.node_kind === 'point');
  const parentOf = new Map(live.map((row) => [row.node_id, row.parent_id ?? '']));
  const kindOf = new Map(live.map((row) => [row.node_id, row.node_kind]));
  const outlineIds = new Set(outline.map((row) => row.node_id));
  const bookOf = new Map(outline.map((row) => [row.node_id, row.book_id]));
  const out = new Map<string, BookProgress>();
  for (const row of outline) {
    const entry = out.get(row.book_id) ?? { rows: 0, pending: 0, emptySummaries: 0 };
    entry.rows += 1;
    const type = readNodeType(row, depthOf(outline, row));
    if ((type === 'chapter' || type === 'point') && (row.summary ?? '').trim() === '') entry.pending += 1;
    out.set(row.book_id, entry);
  }
  for (const point of points) {
    const anchor = anchorOf(point.parent_id, parentOf, kindOf, outlineIds);
    if (anchor === null) continue;
    const ref = bookOf.get(anchor);
    if (!ref) continue;
    const entry = out.get(ref) ?? { rows: 0, pending: 0, emptySummaries: 0 };
    if ((point.summary ?? '').trim() === '') entry.emptySummaries += 1;
    out.set(ref, entry);
  }
  return out;
}

/** 一次工作区读数（一本书）→ 三数合并：工作区按书面返回，行内的 `book_id` 只是标签 */
export function mergeProgress(byBook: Map<string, BookProgress>): BookProgress {
  const merged = { rows: 0, pending: 0, emptySummaries: 0 };
  for (const entry of byBook.values()) {
    merged.rows += entry.rows;
    merged.pending += entry.pending;
    merged.emptySummaries += entry.emptySummaries;
  }
  return merged;
}

/**
 * 书籍显示名＝树节点标题（后端已按 `display_title or title or book_id` 收口）＋卷册尾缀 `part`：
 * 尾缀已在标题里（`display_title` 自带或书名本身写了「上册」）时不重复拼；空卷＝单卷本，只出书名。
 */
function bookTitleOf(book: ParsingTreeNode): string {
  const base = String(book.title || book.book?.title || book.book?.book_id || '').trim();
  const part = String(book.book?.part ?? '').trim();
  if (!part || !base || base.includes(part)) return base;
  return `${base} ${part}`;
}

/**
 * 解析树 → 三框候选：只保留「解析已完成」的书（补充令），领域与课程的顺序一律保持服务端返回序。
 * 书种随行带出（`doc_kind`）：两枚选框各取一维，未声明种类的书保留在目录里但两框都不列。
 */
export function catalogOf(nodes: readonly ParsingTreeNode[]): CatalogDomain[] {
  const domains: CatalogDomain[] = [];
  for (const domain of nodes) {
    if (domain.type !== 'domain') continue;
    const courses: CatalogCourse[] = [];
    for (const course of domain.children ?? []) {
      if (course.type !== 'course' || !course.courseId) continue;
      const books: CatalogBook[] = [];
      for (const book of course.children ?? []) {
        if (book.type !== 'book' || !book.book?.book_id) continue;
        const meta = book.book;
        if (parseBookLabel(meta).label !== '已完成') continue;
        books.push({
          book_id: meta.book_id,
          label: bookTitleOf(book),
          parse_label: '已完成',
          doc_kind: String(meta.doc_kind ?? ''),
        });
      }
      courses.push({ course_id: course.courseId, name: course.title, domain_id: domain.domainId ?? '', books });
    }
    domains.push({ domain_id: domain.domainId ?? '', name: domain.title, courses });
  }
  return domains;
}

/** 教材框候选：只出 `doc_kind='textbook'`（未声明种类不列；受理必 422，不先放进来再报错） */
export function textbooksOf(course: CatalogCourse | null | undefined): CatalogBook[] {
  return (course?.books ?? []).filter((book) => book.doc_kind === 'textbook');
}

/** 习题集框候选：只出 `doc_kind='exercise'` */
export function exerciseBooksOf(course: CatalogCourse | null | undefined): CatalogBook[] {
  return (course?.books ?? []).filter((book) => book.doc_kind === 'exercise');
}

/** 书籍框候选：教材与习题集同列一框（种类只作行尾徽章），服务端序即显示序 */
export function booksOf(course: CatalogCourse | null | undefined): CatalogBook[] {
  return (course?.books ?? []).filter((book) => book.doc_kind === 'textbook' || book.doc_kind === 'exercise');
}

/** 已解析却未声明种类的书数：两个选框都不列，屏上如实说明（不是「没有已解析的书」） */
export function undeclaredKindCount(course: CatalogCourse | null | undefined): number {
  return (course?.books ?? []).filter((book) => book.doc_kind !== 'textbook' && book.doc_kind !== 'exercise').length;
}

/** 书号 → 显示名（模式徽章与目标教材提示共用；书不在本课程时返回空串，屏上退成 id） */
export function bookLabelOf(domains: readonly CatalogDomain[], bookId: string | null | undefined): string {
  if (!bookId) return '';
  for (const domain of domains) {
    for (const course of domain.courses) {
      const hit = course.books.find((book) => book.book_id === bookId);
      if (hit) return hit.label;
    }
  }
  return '';
}

/** 与对方 `af_kp.norm_key` 同口径：全角→半角、空白折叠、小写 */
export function normKey(name: string): string {
  const chars: string[] = [];
  for (const ch of (name ?? '').trim()) {
    const code = ch.codePointAt(0) ?? 0;
    if (code === 0x3000) chars.push(' ');
    else if (code >= 0xff01 && code <= 0xff5e) chars.push(String.fromCodePoint(code - 0xfee0));
    else chars.push(ch);
  }
  const key = chars.join('').replace(/\s+/g, ' ').toLowerCase();
  return key.length <= 200 ? key : `${key.slice(0, 180)}-${key.length.toString(16)}`;
}

/**
 * 来源锚的最小／最大页＝这一行的页区间（`KA-25`：无锚页即整本，屏上不编造区间）；
 * 起点块号＝起点页那枚锚的最小块号，没带块号即 `null`；终点块号＝终点页上属于本行的最后一块。
 * 三枚派生键（`KA-42`／`KA-67`：目录行到下一枚目录行起点前 −1 页、同页两点按块分读）优先——读面切好的
 * 区间与块段才是正文那一段，锚点只是读面没给派生键时的退路（在飞 `draft` 行、旧读面）。
 */
function anchorRange(row: KpNode): {
  start: number | null;
  end: number | null;
  startBlock: number | null;
  endBlock: number | null;
} {
  const anchors = (row.anchors ?? []).filter((anchor) => typeof anchor.page === 'number' && Number.isInteger(anchor.page));
  const derivedStart = typeof row.page_start === 'number' && Number.isInteger(row.page_start) && row.page_start > 0
    ? row.page_start
    : null;
  const derivedEnd = typeof row.page_end === 'number' && Number.isInteger(row.page_end) && row.page_end > 0
    ? row.page_end
    : null;
  const starts = anchors.map((anchor) => anchor.page);
  const start = derivedStart ?? (starts.length === 0 ? null : Math.min(...starts));
  const end = derivedEnd ?? (starts.length === 0 ? null : Math.max(...starts));
  if (start === null) return { start: null, end: null, startBlock: null, endBlock: null };
  const blocks = anchors
    .filter((anchor) => anchor.page === start)
    .flatMap((anchor) => anchor.block_indexes ?? [])
    .filter((index): index is number => typeof index === 'number' && Number.isInteger(index));
  const anchorBlock = blocks.length === 0 ? null : Math.min(...blocks);
  // 派生键在场就只认它（`null`＝那端整页，不再回落锚点）：起点被游标抬到别的页时块号本就该为空
  const startBlock = row.start_block !== undefined && row.start_block !== null && Number.isInteger(row.start_block) && row.start_block >= 0
    ? row.start_block
    : (row.start_block === undefined ? anchorBlock : null);
  const endBlock = typeof row.end_block === 'number' && Number.isInteger(row.end_block) && row.end_block >= 0
    ? row.end_block
    : null;
  return { start, end, startBlock, endBlock };
}

/** 目录行前序铺平：同父内按 `order_hint` 升序（父不在集合里的行就地按根处理） */
function preorderOutline(rows: readonly KpNode[]): KpNode[] {
  const byParent = new Map<string | null, KpNode[]>();
  const ids = new Set(rows.map((row) => row.node_id));
  for (const row of rows) {
    const parent = row.parent_id && ids.has(row.parent_id) ? row.parent_id : null;
    const bucket = byParent.get(parent) ?? [];
    bucket.push(row);
    byParent.set(parent, bucket);
  }
  const out: KpNode[] = [];
  const walk = (parentKey: string | null) => {
    (byParent.get(parentKey) ?? [])
      .slice()
      .sort((a, b) => (a.order_hint ?? 0) - (b.order_hint ?? 0) || a.node_id.localeCompare(b.node_id))
      .forEach((row) => {
        if (out.includes(row)) return;
        out.push(row);
        walk(row.node_id);
      });
  };
  walk(null);
  return out;
}

/** 服务端行的层数：优先读 `depth` 列，缺列时按父链推导（对方不保证带这一列） */
function depthOf(rows: readonly KpNode[], row: KpNode, seen: Set<string> = new Set()): number {
  if (typeof row.depth === 'number' && row.depth > 0) return row.depth;
  if (!row.parent_id || seen.has(row.node_id)) return 1;
  seen.add(row.node_id);
  const parent = rows.find((item) => item.node_id === row.parent_id);
  return parent ? depthOf(rows, parent, seen) + 1 : 1;
}

/**
 * 整册工作区行 → 左栏缓冲树：只吃在册（非 `rejected`）的目录行，区间取 `anchors` 最小／最大页；
 * 类型取读键 `node_type`（`KA-44`），旧读面缺键按层数退。
 */
export function buildDraft(rows: readonly KpNode[]): DraftNode[] {
  const live = rows.filter(isLive);
  const outline = preorderOutline(outlineRowsOf(live));
  return outline.map((row, index) => {
    const range = anchorRange(row);
    const depth = depthOf(outline, row);
    return {
      key: `${POINT_KEY_PREFIX}${row.node_id}`,
      nodeId: row.node_id,
      name: row.name,
      parentKey: row.parent_id ? `${POINT_KEY_PREFIX}${row.parent_id}` : null,
      depth,
      pageStart: range.start,
      pageEnd: range.end,
      startBlock: range.startBlock,
      endBlock: range.endBlock,
      summary: row.summary ?? '',
      nodeType: readNodeType(row, depth),
      orderHint: row.order_hint ?? index,
      origin: 'server' as const,
      dirty: false,
      rev: row.rev ?? 0,
      genStatus: row.gen_status,
      confirmed: row.confirmed ?? 0,
    };
  });
}

/**
 * 习题面目录＝只一层章节（2026-11-13 用户令）：第二层及更深的行整棵撤下，一层的附件名行
 * （`other`：封面／前言／符号表…）也不进目录——习题集按教材已梳理的章划分习题，节、知识点与
 * 附件都不是划分单位。撤层不丢题：题行沿父链归到留下的那一层，认不到章的题留在整册视图里。
 * 教材面不走这一枚（两层逐字不动）。
 */
export function exerciseChapterView(
  nodes: readonly DraftNode[],
  exercise: KpExercise | null,
): { draft: DraftNode[]; exercise: KpExercise | null } {
  const kept = nodes.filter(
    (node) => node.depth <= 1 && (node.nodeType === 'chapter' || node.nodeType === 'exercise'),
  );
  const draft = kept.map((node) => ({ ...node, parentKey: null, depth: 1 }));
  if (!exercise) return { draft, exercise: null };
  const byKey = new Map(nodes.map((node) => [node.key, node]));
  const keptKeys = new Set(kept.map((node) => node.key));
  const chapterOf = (node: DraftNode): string | null => {
    let cursor: DraftNode | undefined = node;
    for (let hop = 0; hop < 16 && cursor; hop += 1) {
      if (keptKeys.has(cursor.key)) return cursor.nodeId ?? null;
      cursor = cursor.parentKey ? byKey.get(cursor.parentKey) : undefined;
    }
    return null;
  };
  const items = exercise.items.map((item) => {
    const anchor = item.parent_id ? byKey.get(`${POINT_KEY_PREFIX}${item.parent_id}`) : undefined;
    const chapterId = anchor ? chapterOf(anchor) : null;
    return chapterId && chapterId !== item.parent_id ? { ...item, parent_id: chapterId } : item;
  });
  return { draft, exercise: { ...exercise, items } };
}

/**
 * 题库供给判据（2026-11-20 用户令三步链）：③ 确认之后的题才进课后练习。
 * 三步＝① 红灯只判「这本习题集能不能用」（目录这一层）；② 梳理题目＋习题解，归入章或待整理；
 * ③ 逐题确认（切分对、题目对、题解对）。后台**整体展示全部题**（已梳理与待梳理都上屏），
 * 课后练习**只吃确认过且真有题解**的题。
 * 三值语义：`true`＝可进练习；`false`＝已确认但题包缺题解（与服务端 `has_solution()` 同律，不入库）；
 * `null`＝未确认（后台可见、练习不见）。
 */
export function exercisePracticeReady(item: KpExerciseItem): boolean | null {
  if (Number(item.confirmed ?? 0) <= 0) return null;
  return item.status === 'complete' && item.pack === true;
}

/**
 * 待梳理（2026-11-17 用户令：只保留一个标题、无子标题）：一层章投影后题行挂不上任何章
 * （`parent_id` 落不到保留的章行）即为「待梳理」，悬空题平铺不分组。题行不得静默丢弃；
 * 题面／解答的配对状态由方框配对徽章如实呈现。归属判定的三试（题号→教材章号、页区间覆盖、
 * 模型语义）归 Axiom-Flow；本函数只消费其产出结果（悬空题行），不做第二套归属。
 */
export function exercisePendingItems(
  draft: readonly DraftNode[],
  exercise: KpExercise | null,
): KpExerciseItem[] {
  if (!exercise) return [];
  const chapterIds = new Set(
    draft
      .filter((node) => node.nodeType === 'chapter' || node.nodeType === 'exercise')
      .map((node) => node.nodeId)
      .filter((id): id is string => Boolean(id)),
  );
  return exercise.items.filter((item) => !item.parent_id || !chapterIds.has(item.parent_id));
}

/** 章名里的章号：`第一章 分析引论`→1、`第2章 数列极限`→2；读不出按屏上次序兜底 */
function chapterNoOf(name: string, fallback: number): number {
  const match = name.match(/第\s*([0-9]{1,3}|[一二两三四五六七八九十]{1,3})\s*[章讲篇]/);
  if (!match) return fallback;
  const token = match[1];
  if (/^\d+$/.test(token)) return Number(token);
  const digits: Record<string, number> = { 一: 1, 二: 2, 两: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9 };
  if (token === '十') return 10;
  const tenAt = token.indexOf('十');
  if (tenAt >= 0) {
    const tens = tenAt === 0 ? 1 : digits[token.slice(0, tenAt)];
    const ones = tenAt === token.length - 1 ? 0 : digits[token.slice(tenAt + 1)];
    return Number.isInteger(tens) && Number.isInteger(ones) ? tens * 10 + ones : fallback;
  }
  return digits[token] ?? fallback;
}

/**
 * 题框的层级编号（2026-11-18 用户令）：章序号、章内题序，屏上按「1、25」两段呈现；
 * 章内题序与正文同序（页区间升序、同页题号自然序），不重编库内题号。挂不上章的悬空题
 * 没有章号可用，回退原题号。读面今后若带出节层，再在章与题之间补一段。
 */
export function exerciseDisplayNumbers(
  draft: readonly DraftNode[],
  exercise: KpExercise | null,
): Map<string, string> {
  const out = new Map<string, string>();
  if (!exercise) return out;
  const chapters = pageOrderedTree(draft).filter(
    (node) => node.depth === 1 && (node.nodeType === 'chapter' || node.nodeType === 'exercise'),
  );
  const chapterNo = new Map<string, number>();
  chapters.forEach((node, index) => {
    if (node.nodeId) chapterNo.set(node.nodeId, chapterNoOf(node.name, index + 1));
  });
  const counters = new Map<string, number>();
  const ordered = exercise.items
    .filter((item) => Boolean(item.parent_id) && chapterNo.has(item.parent_id as string))
    .slice()
    .sort((a, b) => {
      const page = (a.page_start ?? Number.MAX_SAFE_INTEGER) - (b.page_start ?? Number.MAX_SAFE_INTEGER);
      if (page !== 0) return page;
      return a.item_no.localeCompare(b.item_no, 'zh-Hans-CN', { numeric: true });
    });
  for (const item of ordered) {
    const parent = item.parent_id as string;
    const next = (counters.get(parent) ?? 0) + 1;
    counters.set(parent, next);
    out.set(item.node_id, `${chapterNo.get(parent) ?? 0}、${next}`);
  }
  for (const item of exercise.items) {
    if (!out.has(item.node_id)) out.set(item.node_id, item.item_no || '（未编号）');
  }
  return out;
}

/** 父链推导层数（改挂父后唯一的层数来源，避免缓冲里留下两套 depth） */
export function reindexDepths(nodes: readonly DraftNode[]): DraftNode[] {
  const byKey = new Map(nodes.map((node) => [node.key, node]));
  const depthOfKey = (node: DraftNode): number => {
    if (!node.parentKey) return 1;
    const parent = byKey.get(node.parentKey);
    if (!parent || parent.key === node.key) return 1;
    return depthOfKey(parent) + 1;
  };
  return nodes.map((node) => ({ ...node, depth: depthOfKey(node) }));
}

/** 兄弟序＝同父内按 `order_hint` 升序（与对方目录序同口径） */
export function orderedDraft(nodes: readonly DraftNode[]): DraftNode[] {
  const out: DraftNode[] = [];
  const walk = (parentKey: string | null) => {
    nodes
      .filter((node) => node.parentKey === parentKey)
      .sort((a, b) => a.orderHint - b.orderHint || a.key.localeCompare(b.key))
      .forEach((node) => {
        out.push(node);
        walk(node.key);
      });
  };
  walk(null);
  return out;
}

/**
 * 页序＝起点页升序、同页按 `order_hint` 升序（第九令③）：`order_hint` 是**读到的行序**（`KA-40` 逐页
 * 落行＋目录页里那一行的位置），不等于正文页序；弹窗两枚下拉与区间倒挂判据都走这一枚，不各排一份。
 * 没有起点页的行排在最后（选它出可见拒绝，不从这里悄悄滤掉）。
 */
export function pageOrderedDraft(nodes: readonly DraftNode[]): DraftNode[] {
  const rank = (node: DraftNode) => node.pageStart ?? Number.MAX_SAFE_INTEGER;
  return [...nodes].sort((a, b) => rank(a) - rank(b) || a.orderHint - b.orderHint || a.key.localeCompare(b.key));
}

/**
 * 展示态的整树页序（2026-11-06 用户令「按书页顺序展示全文」）：同一父行内先按起点页升序，
 * 同页退回 `order_hint`。`order_hint` 是读到的行序，附件页（前言／符号表／习题／参考书目）
 * 会被上游整批排在章序之前——那是库序，不是读这本书的顺序。编辑态仍走库序，
 * 否则上移／下移换的是 `order_hint`，屏上看不出变化。
 */
export function pageOrderedTree(nodes: readonly DraftNode[]): DraftNode[] {
  const byParent = new Map<string | null, DraftNode[]>();
  const keys = new Set(nodes.map((node) => node.key));
  for (const node of nodes) {
    const parent = node.parentKey && keys.has(node.parentKey) ? node.parentKey : null;
    const bucket = byParent.get(parent) ?? [];
    bucket.push(node);
    byParent.set(parent, bucket);
  }
  const out: DraftNode[] = [];
  const walk = (parentKey: string | null) => {
    [...(byParent.get(parentKey) ?? [])]
      .sort(
        (a, b) =>
          (a.pageStart ?? Number.MAX_SAFE_INTEGER) - (b.pageStart ?? Number.MAX_SAFE_INTEGER) ||
          a.orderHint - b.orderHint ||
          a.key.localeCompare(b.key),
      )
      .forEach((node) => {
        if (out.includes(node)) return;
        out.push(node);
        walk(node.key);
      });
  };
  walk(null);
  return out;
}

/** 整树的形状校验（对方 `af_kp` 目录判据的同口径镜像）：返回逐条可见拒绝的理由 */
export function validateLocalTree(nodes: readonly DraftNode[]): string[] {
  const errors: string[] = [];
  const reindexed = reindexDepths(nodes);
  if (nodes.some((node) => node.parentKey && !nodes.some((parent) => parent.key === node.parentKey))) {
    errors.push('目录节点的父级不在当前树里');
  }
  for (const node of reindexed) {
    if (node.name.trim() === '') errors.push('目录节点必须含非空 name');
    if (node.depth > 2) errors.push('目录树最深两级（章→节）');
    const start = node.pageStart;
    const end = node.pageEnd;
    if (start === null || end === null) {
      errors.push('目录节点必须含整数 page_start/page_end');
    } else if (start < 1 || end < start) {
      errors.push('页范围非法（page_start≥1 且 page_end≥page_start）');
    }
    if (node.summary.length > KP_REVIEW_NOTE_MAX_LEN) errors.push('summary 必须为不超过 2000 字符的字符串');
  }
  const seen = new Map<string, string>();
  for (const node of reindexed) {
    const pair = `${node.parentKey ?? '\u0000'}\u0001${normKey(node.name)}`;
    if (seen.has(pair)) {
      errors.push('同一父级下目录节点重名（同名节须挂不同章）');
      break;
    }
    seen.set(pair, node.key);
  }
  return [...new Set(errors)];
}

/** 只拒绝本次操作**新引入**的错误（缓冲里已有的缺项不拦住别的编辑） */
export function introducedErrors(before: readonly string[], after: readonly string[]): string[] {
  return after.filter((error) => !before.includes(error));
}

/** 在缓冲里插入一条本地行（供 store 与用例共用；不校验，校验由调用方跑） */
export function addLocalNode(
  nodes: readonly DraftNode[],
  parentKey: string | null,
  name: string,
  range?: { start: number | null; end: number | null; startBlock?: number | null },
): DraftNode[] {
  const siblingMax = nodes
    .filter((node) => node.parentKey === parentKey)
    .reduce((max, node) => Math.max(max, node.orderHint), 0);
  const next: DraftNode = {
    key: `${LOCAL_KEY_PREFIX}${nodes.filter((node) => node.origin === 'local').length + 1}`,
    nodeId: null,
    name,
    parentKey,
    depth: parentKey ? 2 : 1,
    pageStart: range?.start ?? null,
    pageEnd: range?.end ?? null,
    startBlock: range?.startBlock ?? null,
    endBlock: null,
    summary: '',
    nodeType: parentKey ? 'point' : 'chapter',
    orderHint: siblingMax + 1,
    origin: 'local',
    dirty: true,
    rev: 0,
    genStatus: '',
    confirmed: 0,
  };
  return orderedDraft([...nodes, next]);
}

/** 同级行页序＝同父行按页序排（详情面上一个／下一个的唯一序；章只与章互跳、点只与点互跳） */
export function siblingRowsOf(nodes: readonly DraftNode[], parentKey: string | null): DraftNode[] {
  return pageOrderedDraft(nodes.filter((node) => node.parentKey === parentKey));
}

/** 选中目录行及其全部后代键（题框按 `parent_id` 归节：选中章＝其下所有节的题） */
export function keysUnderNode(nodes: readonly DraftNode[], selectedKey: string | null): Set<string> | null {
  if (!selectedKey) return null;
  const keep = new Set<string>([selectedKey]);
  let grew = true;
  while (grew) {
    grew = false;
    for (const node of nodes) {
      if (node.parentKey && keep.has(node.parentKey) && !keep.has(node.key)) {
        keep.add(node.key);
        grew = true;
      }
    }
  }
  return keep;
}

/** 知识点详情「所属章节」＝沿父链上溯到最近的章节行（不含自身；认不到＝null） */
export function chapterAncestorOf(nodes: readonly DraftNode[], key: string): DraftNode | null {
  const byKey = new Map(nodes.map((node) => [node.key, node]));
  const self = byKey.get(key);
  let cursor = self?.parentKey ? byKey.get(self.parentKey) : undefined;
  for (let hop = 0; hop < 16 && cursor; hop += 1) {
    if (cursor.nodeType === 'chapter') return cursor;
    cursor = cursor.parentKey ? byKey.get(cursor.parentKey) : undefined;
  }
  return null;
}

/** 中栏起点页那一刀的载体＝起点页号＋该页的最小块号（渲染与读数共用同一枚判据，不各算一份） */
export interface BodyCut {
  page: number;
  block: number;
}

/** 切点的唯一出处：块号 0／缺失／没有起点页＝不切（返回 `null`，中栏从整页起） */
export function bodyCutOf(row?: DraftNode | null): BodyCut | null {
  if (!row || row.pageStart === null || row.startBlock === null || row.startBlock <= 0) return null;
  return { page: row.pageStart, block: row.startBlock };
}

/**
 * 终点页那一刀的载体＝终点页号＋属于本行的末块（派生 `end_block`，`KA-67`）。
 * 与起点刀不同，块号 0 是真切点（本行只占这一页首块）；缺失／没有终点页＝整页止。
 */
export function bodyTailOf(row?: DraftNode | null): BodyCut | null {
  if (!row || row.pageEnd === null || row.endBlock === null || row.endBlock < 0) return null;
  return { page: row.pageEnd, block: row.endBlock };
}

/**
 * 一页的块段切法（`KA-67` 两刀的唯一判据，渲染与读数共用）：起点刀与终点刀都在**原页块号空间**里取下标，
 * 最后只切一刀——同页两点各占一段，不把起点刀之后的数组下标当终点刀。
 * 起点刀：块号 0／越界＝整页起；终点刀：块号负／越界（含末块）＝整页止；两端都不切＝原样返回。
 */
export function cutBody<T>(rows: T[], pageNo: number, cut: BodyCut | null, tail: BodyCut | null): T[] {
  const start = cut && cut.page === pageNo && cut.block > 0 && cut.block < rows.length ? cut.block : 0;
  const stop = tail && tail.page === pageNo && tail.block >= 0 && tail.block < rows.length - 1
    ? tail.block + 1
    : rows.length;
  if (start <= 0 && stop >= rows.length) return rows;
  const sliced = rows.slice(start, Math.max(stop, start));
  return sliced.length > 0 ? sliced : rows;
}

export function sectionStatsOf(
  pages: Record<number, PageEntry>,
  cut?: BodyCut | null,
  tail?: BodyCut | null,
): SectionStats {
  const numbers = Object.keys(pages).map(Number).sort((a, b) => a - b);
  let blocks = 0;
  let chars = 0;
  let loaded = 0;
  for (const pageNo of numbers) {
    const data = pages[pageNo]?.data;
    if (!data) continue;
    loaded += 1;
    const rows = cutBody(blocksOf(data), pageNo, cut ?? null, tail ?? null);
    blocks += rows.length;
    chars += rows.reduce((sum, block) => sum + blockText(block).length, 0);
  }
  return { pages: loaded, blocks, chars };
}

const emptyPage: PageEntry = { loading: false, parsed: false, data: null, error: null };

/** 详情格的载体：身份一律是 `af_kp` 的 `node_id`，形态由四值 `nodeType` 定 */
export interface DetailTarget {
  nodeId: string;
  name: string;
  nodeType: KpReadNodeType;
  /** 知识点详情「所属章节」指的那一行：最近一级章节；章节／习题／其他不在章下时为 null */
  chapterNodeId: string | null;
  /** 同级行（同父）页序：上一个／下一个只走这一序 */
  siblings: string[];
  index: number;
  summary: string;
  rev: number;
  /** 人工确认位（`af_kp.confirmed`）：0／1，屏侧只经确认腿改写 */
  confirmed: number;
  /** 起点页（`page_start` 派生键或 `anchors` 最小页）：W9「所属页」的屏上现值 */
  pageStart: number | null;
}

export interface NarrativeState {
  loading: boolean;
  available: boolean;
  content: string;
  reason: string;
}

/** 知识点详情的「所属章节」行：按 `chapterNodeId` 回缓冲里认（刷新后同一枚 id 仍可认） */
export function chapterRowOf(
  detail: Pick<DetailTarget, 'chapterNodeId'> | null,
  draft: readonly DraftNode[],
): DraftNode | null {
  if (!detail?.chapterNodeId) return null;
  return draft.find((node) => node.nodeId === detail.chapterNodeId) ?? null;
}

/**
 * 第三行解析钮的点亮律（2026-10-27 用户第五令改判：同屏并列、各自独立判；第九令⑤补「内容解析」）。
 * 「解析目录」＝选了教材即亮（整本重跑随时可用，不再因目录非空而灰）；
 * 「重新解析目录」＝另需本书目录非空（没有目录行就没有可选的区间，弹窗无从现取）；
 * 「内容解析」＝同上再加一层语义前提：没有在册目录行时 8902 的 content 门即 422（`KA-43`），屏上不亮。
 * 没有教材＝三枚都不亮（点了没有提交目标）。
 */
export function parseLitOf(
  bookId: string | null,
  outlineEmpty: boolean,
): { all: boolean; reparse: boolean; content: boolean } {
  if (!bookId) return { all: false, reparse: false, content: false };
  return { all: true, reparse: !outlineEmpty, content: !outlineEmpty };
}

/** 题包正文的屏侧缓存：一题一条读腿，`epoch` 换代后重取 */
export interface ExercisePackState {
  loading: boolean;
  content: string;
  error: string;
}

export interface KpReviewStore {
  domainId: string | null;
  domainName: string;
  courseId: string | null;
  courseName: string;
  bookId: string | null;
  /** 当前屏面：教材面 or 习题集面（两框各自记住选择，切面不改另一框） */
  bookKind: BookFace;
  textbookId: string | null;
  exerciseBookId: string | null;
  /** 习题读面（`exercise` 键原样；教材／读不到为 null） */
  exercise: KpExercise | null;
  /** 题包正文缓存（题行 → 读腿结果） */
  exercisePacks: Record<string, ExercisePackState>;
  /** 缓存代：一次受理后 +1，已挂载的题框随 key 换代重取 */
  exercisePacksEpoch: number;
  /** 人工指定的目录来源：`null`＝跟随 AF 读数；空串＝明确不匹配目录（独立梳理） */
  exerciseTargetId: string | null;
  /** 本书自己的目录是否为零行（配套模式的左栏显示目标教材目录，这道读数只判 AF「先解析目录」门） */
  exerciseOwnOutlineEmpty: boolean;
  /** 本会话跑完一轮习题批次而题行为零：读面「其他类别」的会话佐证 */
  exerciseEmptyRun: boolean;
  /** 正文勾选（题行 `node_id` 列表）：详情三钮与「已选 N 题」的唯一来源，一屏只记本书 */
  exerciseSelected: string[];
  /** 「待梳理」是否选中（单个标题、无分组）；选中时正文只铺全部悬空题 */
  exercisePendingView: boolean;
  /** 快捷钮的正文筛选组：`null`＝不筛；非空时正文只铺该审核读数的题 */
  exerciseVerifyFilter: ExerciseVerifyVerdict | null;
  /** 快捷勾选的范围（2026-11-24 用户令）：`chapter`＝当前章（默认）、`book`＝全本；章名旁下拉框切换 */
  exerciseSelectScope: ExerciseSelectScope;
  domains: CatalogDomain[];
  /** 当前领域的完成态扫描结果（course_id → book_id → 事实） */
  progress: Map<string, Map<string, BookProgress>>;
  /** 第三行读数＝本课程口径（第四批问答改判，不再显领域口径） */
  doneBooksInCourse: number;
  editMode: boolean;
  draft: DraftNode[];
  draftError: string | null;
  outlineEmpty: boolean;
  localSeq: number;
  selectedKey: string | null;
  range: PageRange | null;
  pages: Record<number, PageEntry>;
  loadedThrough: number;
  sectionStats: SectionStats;
  detail: DetailTarget | null;
  detailNarrative: NarrativeState;
  detailSaving: boolean;
  /** 一键生成的两段进度（`null`＝不在生成）：章先 `summary` 后 `narrative`，点只走 `summary` */
  detailGenerating: 'summary' | 'narrative' | null;
  /** 确认腿在途（与总结保存分开：两枚钮各自 loading，不共享灰态） */
  detailConfirming: boolean;
  detailError: string | null;
  /** 工作区回显的在飞批次号（`find_draft_batch`）：非空即屏侧不再叠批 */
  inFlightBatch: string | null;
  /** 人工评审意见（W9・`KA-31`）：随批次上送、由 8902 注入两阶段 prompt 并存档 */
  reviewNote: string;
  /** 「重新解析」弹窗（第四令）＝范围与备注的唯一取值面；弹窗内现选的那枚目录行才算 */
  reparseModalOpen: boolean;
  /** 弹窗这一轮跑哪条腿：`outline`＝重新解析目录、`content`＝内容解析（`KA-43`） */
  reparseStage: KpParseStage;
  reparseStartKey: string | null;
  reparseEndKey: string | null;
  job: KpJobState | null;
  jobError: string | null;
  loading: boolean;
  error: string | null;
  notice: string | null;
  enter: (input?: { domain?: string; course?: string; book?: string }) => Promise<void>;
  pickDomain: (domainId: string) => Promise<void>;
  pickCourse: (courseId: string) => Promise<void>;
  pickBook: (bookId: string) => Promise<void>;
  /** 习题集框：切到习题集面并读该书工作区（题框、模式、未匹配全在这条读腿） */
  pickExerciseBook: (bookId: string) => Promise<void>;
  /** 书籍框的唯一入口：按书的 `doc_kind` 分派到教材面或习题集面（一屏只选一本书） */
  pickAnyBook: (bookId: string) => Promise<void>;
  reload: () => Promise<void>;
  /** 题包正文读腿（按题行取、结果进缓存；同题不重复发） */
  loadExercisePack: (nodeId: string) => Promise<void>;
  /**
   * 人工指定配套目标（null＝独立模式）；落位后立即重读工作区，
   * 左栏当场换成目标教材目录（「匹配目录成功立刻更新目录」）。
   */
  setExerciseTarget: (bookId: string | null) => Promise<void>;
  /** 勾选／取消一枚题框（同一动作退出待梳理视图，正文回到当前章／整册） */
  toggleExerciseItem: (nodeId: string) => void;
  /**
   * 快捷勾选一组：全部／成功／存疑／否认／审核失败，整批**替换**当前勾选、退出待梳理视图，
   * 并让正文只铺这一组（全部＝不筛）；零命中＝可见拒绝、零出网、不动现有勾选与筛选。
   */
  selectExerciseItems: (preset: ExerciseSelectPreset) => number;
  /** 切换快捷勾选的范围：`chapter`＝当前章（默认）、`book`＝全本（2026-11-24 用户令） */
  setExerciseSelectScope: (scope: ExerciseSelectScope) => void;
  /** 点「待梳理」标题＝正文只铺全部悬空题；再点取消 */
  selectExercisePending: () => void;
  /**
   * 审核成功：只对勾选题逐题 `confirm`（已确认跳过），成功后清空勾选并重读；
   * 零勾选＝可见拒绝、零出网。确认后的题包与章索引成为数据根正式内容。
   */
  confirmExerciseSelection: () => Promise<boolean>;
  /**
   * 重新梳理：`selected`＝勾选的未确认题上送 `retry_node_ids`；`chapter`＝当前选中章的全部
   * 未确认题。零勾选时 `selected` 退当前章／整册；全无未确认＝可见拒绝、零出网。
   */
  submitExerciseCuration: (scope: 'selected' | 'chapter') => Promise<boolean>;
  /**
   * 「一键梳理目录」（REQ-169 W3）：只发整本目录批，**不接习题批**——目录部分先单独确认。
   * 与「重新梳理题目」的零行路不同：不预判「缺乏题目」（目录与题行有无无关）。
   */
  submitExerciseOutline: () => Promise<boolean>;
  setEditMode: (on: boolean) => void;
  renameDraft: (key: string, name: string) => boolean;
  setDraftRange: (key: string, start: number, end: number) => boolean;
  setDraftParent: (key: string, parentKey: string | null) => boolean;
  moveDraft: (key: string, delta: -1 | 1) => boolean;
  addDraft: (parentKey: string | null) => string;
  removeDraft: (key: string) => boolean;
  selectNode: (key: string) => Promise<void>;
  showCover: () => Promise<void>;
  loadMorePages: () => Promise<void>;
  openDetail: (nodeId: string) => Promise<void>;
  stepDetail: (delta: -1 | 1) => Promise<void>;
  setDetailSummary: (text: string) => void;
  /**
   * 人工终态的唯一入口（2026-11-05 用户令）：未确认＝存总结再置确认（两枚在册写腿）；
   * 已确认＝只存修改，确认态不动。
   */
  saveAndConfirm: () => Promise<boolean>;
  /**
   * 一键生成（2026-11-05 用户令，`KA-45`／`KA-47`／`KA-48`，同步百秒级调用）：
   * 章＝总结腿后导读腿两段串行，点＝只走总结腿；`guidance` 原样上送 `revision_note`，
   * 空建议不发该键（提示词不多出修改段）。
   */
  generateDetail: (guidance?: string) => Promise<boolean>;
  /** 撤销人工确认（`POST …/confirm` 反向）；确认动作本身并入 `saveAndConfirm` */
  withdrawConfirm: () => Promise<boolean>;
  setReviewNote: (text: string) => void;
  openReparseModal: (stage?: KpParseStage) => void;
  closeReparseModal: () => void;
  setReparseTarget: (which: 'start' | 'end', key: string | null) => void;
  submitParseAll: () => Promise<boolean>;
  submitReparse: () => Promise<boolean>;
  pollKpJobOnce: () => Promise<void>;
  dismissJob: () => void;
  submitOutline: () => string;
  disabledText: (leg: DisabledLeg) => string;
  clearNotice: () => void;
}

/** 领域内「有未完成教材」的第一门课程；都完成则回第一门（规划第②条） */
export function pickDefaultCourse(
  domain: CatalogDomain | undefined,
  progress: Map<string, Map<string, BookProgress>>,
): CatalogCourse | null {
  const courses = (domain?.courses ?? []).filter((course) => course.books.length > 0);
  if (courses.length === 0) return (domain?.courses ?? [])[0] ?? null;
  const pending = courses.find((course) => textbooksOf(course).some(
    (book) => stageOfBook(progress.get(course.course_id)?.get(book.book_id), 'textbook') !== 'done',
  ));
  return pending ?? courses[0];
}

/** 课程内「第一本未完成」的教材；都完成则回第一本；集合为空返回 null（空态） */
export function pickDefaultBook(
  course: CatalogCourse | null,
  progress: Map<string, Map<string, BookProgress>>,
): CatalogBook | null {
  if (!course) return null;
  const books = textbooksOf(course);
  const pending = books.find(
    (book) => stageOfBook(progress.get(course.course_id)?.get(book.book_id), 'textbook') !== 'done',
  );
  // 一屏只选一本书：本课没有教材入选项时落到第一本可选项（通常是习题集），不留空框
  return pending ?? books[0] ?? booksOf(course)[0] ?? null;
}

/** 课程内可合并（浅绿机器完成＋深绿整本确认）教材数＝合并阈值与第三行读数的唯一来源（只数教材，习题集不算） */
export function countDoneBooks(
  course: CatalogCourse | null,
  progress: Map<string, Map<string, BookProgress>>,
): number {
  if (!course) return 0;
  return textbooksOf(course).filter((book) => {
    const stage = stageOfBook(progress.get(course.course_id)?.get(book.book_id), 'textbook');
    return stage === 'machine' || stage === 'done';
  }).length;
}

let kpJobTimer: ReturnType<typeof setInterval> | null = null;

function stopKpJobPolling(): void {
  if (kpJobTimer !== null) {
    clearInterval(kpJobTimer);
    kpJobTimer = null;
  }
}

/** 第七令（W16）＝拒绝的唯一出口：一句「不能解析：＋原因原文」弹窗，界面不再常驻拒绝条；`jobError` 只留作状态记账 */
function notifyReject(reason: string): void {
  useKpReviewStore.setState({ jobError: reason });
  message.error(`不能解析：${reason}`);
}

/** 收口那句的行数取法＝流水 `result.outline_rows` 优先，缺则退回本批计数的 `outline`（拿到什么报什么，不写 0 行） */
function outlineRowsReported(ledger: NonNullable<KpJobProgress['ledger']>, out: KpJobProgress): number {
  const fromLedger = Number(ledger.result?.outline_rows);
  return Number.isFinite(fromLedger) ? fromLedger : Number(out.counts?.outline ?? 0);
}

export const useKpReviewStore = create<KpReviewStore>((set, get) => {
  /** 拉一页并写回 pages（404＝这一页没有可展示的内容，不算错误；口径同工作台） */
  const loadPage = async (bookId: string, pageNo: number) => {
    set((s) => ({ pages: { ...s.pages, [pageNo]: { ...emptyPage, loading: true } } }));
    try {
      const data: PageData = await getBookPage(bookId, pageNo);
      set((s) => ({ pages: { ...s.pages, [pageNo]: { loading: false, parsed: true, data, error: null } } }));
    } catch (err) {
      const missing = err instanceof ApiError && err.status === 404;
      set((s) => ({
        pages: {
          ...s.pages,
          [pageNo]: { loading: false, parsed: false, data: null, error: missing ? null : describeError(err) },
        },
      }));
    }
    set((s) => {
      const row = s.draft.find((node) => node.key === s.selectedKey);
      return { sectionStats: sectionStatsOf(s.pages, bodyCutOf(row), bodyTailOf(row)) };
    });
  };

  const advanceBatch = async () => {
    const { bookId, range, loadedThrough } = get();
    if (!bookId || !range) return;
    const from = Math.max(range.start, loadedThrough + 1);
    if (from > range.end) return;
    const to = Math.min(range.end, from + PAGE_BATCH - 1);
    set({ loadedThrough: to });
    await Promise.all(Array.from({ length: to - from + 1 }, (_, i) => loadPage(bookId, from + i)));
  };

  /** 缓冲写入的唯一出口：先按对方口径校验，只拒新引入的错误；层数一律父链重算 */
  const commitDraft = (nodes: readonly DraftNode[]): boolean => {
    const before = validateLocalTree(get().draft);
    const next = reindexDepths(orderedDraft(nodes));
    const introduced = introducedErrors(before, validateLocalTree(next));
    if (introduced.length > 0) {
      set({ draftError: introduced[0] });
      return false;
    }
    set({ draft: next, draftError: null });
    return true;
  };

  /** 当前领域的完成态扫描＝逐本入选项教材各一次工作区读数（现网每课 1～2 本，成本登记在壳里） */
  const scanDomain = async (domain: CatalogDomain | null): Promise<Map<string, Map<string, BookProgress>>> => {
    const progress = new Map<string, Map<string, BookProgress>>();
    if (!domain) return progress;
    await Promise.all(domain.courses.map(async (course) => {
      const byBook = new Map<string, BookProgress>();
      await Promise.all(course.books.map(async (book) => {
        try {
          const workspace = await getKpWorkspace(book.book_id);
          const merged = mergeProgress(progressOfKpNodes(workspace.nodes));
          if (workspace.stage) merged.stage = workspace.stage;
          if (workspace.stage?.done === true) merged.afDone = true;
          if (workspace.exercise) {
            merged.exerciseDone = workspace.exercise.done;
            merged.exerciseRows = workspace.exercise.items.length;
          }
          if (workspace.in_flight_batch) merged.inFlight = true;
          byBook.set(book.book_id, merged);
        } catch {
          byBook.set(book.book_id, { rows: 0, pending: 0, emptySummaries: 0 });
        }
      }));
      progress.set(course.course_id, byBook);
    }));
    return progress;
  };

  const courseOf = () => {
    const { domains, domainId, courseId } = get();
    return domains.find((row) => row.domain_id === domainId)?.courses.find((row) => row.course_id === courseId) ?? null;
  };

  const recountCourse = () => {
    const course = courseOf();
    set({ doneBooksInCourse: countDoneBooks(course, get().progress) });
  };

  /** 本书工作区读腿＝左栏目录／在飞批次号／习题读面的唯一来源（一次读数，不多发） */
  const loadWorkspace = async () => {
    const { bookId, courseId, bookKind, exerciseTargetId } = get();
    if (!bookId) {
      set({ draft: [], outlineEmpty: true, inFlightBatch: null, exercise: null, exerciseOwnOutlineEmpty: true });
      return;
    }
    try {
      const workspace = await getKpWorkspace(bookId);
      const ownDraft = buildDraft(workspace.nodes);
      let exercise = workspace.exercise ?? null;
      let draft = ownDraft;
      // 配套模式的题行挂在目标教材的目录行上：左栏改读目标教材目录，选中章才筛得到题目。
      // 目标读不到或零行时退回本书目录，不把左栏清空。
      const target = exerciseTargetId !== null ? exerciseTargetId : (exercise?.target_book_id ?? '');
      if (bookKind === 'exercise' && target && target !== bookId) {
        try {
          const targetDraft = buildDraft((await getKpWorkspace(target)).nodes);
          if (targetDraft.length > 0) draft = targetDraft;
        } catch {
          // 目标教材工作区读失败：退回本书目录，换目标或刷新时再读
        }
      }
      // 习题面只按章划分习题：目录压成一层章，题行归章（教材面两层不动）
      if (bookKind === 'exercise') {
        const view = exerciseChapterView(draft, exercise);
        draft = view.draft;
        exercise = view.exercise;
      }
      const keys = new Set(draft.map((row) => row.key));
      const selectedKey = get().selectedKey;
      // 勾选只留读面仍在的题行：批次收口后题行换代，旧选择不得继续驱动三钮
      const liveItemIds = new Set((exercise?.items ?? []).map((item) => item.node_id));
      set({
        draft,
        outlineEmpty: draft.length === 0,
        exerciseOwnOutlineEmpty: ownDraft.length === 0,
        draftError: null,
        inFlightBatch: workspace.in_flight_batch ?? null,
        exercise,
        exerciseSelected: get().exerciseSelected.filter((id) => liveItemIds.has(id)),
        exercisePendingView: false,
        exerciseVerifyFilter: null,
        selectedKey: selectedKey && keys.has(selectedKey) ? selectedKey : null,
        // 题行回来即撤「缺乏题目」的会话读数；零题行留待本轮收口判
        ...(exercise && exercise.items.length > 0 ? { exerciseEmptyRun: false } : {}),
      });
      if (!courseId) return;
      const merged = new Map(get().progress.get(courseId));
      const bookProgress = mergeProgress(progressOfKpNodes(workspace.nodes));
      if (workspace.stage) bookProgress.stage = workspace.stage;
      if (workspace.stage?.done === true) bookProgress.afDone = true;
      if (exercise) {
        bookProgress.exerciseDone = exercise.done;
        bookProgress.exerciseRows = exercise.items.length;
      }
      if (workspace.in_flight_batch) bookProgress.inFlight = true;
      merged.set(bookId, bookProgress);
      const progress = new Map(get().progress);
      progress.set(courseId, merged);
      set({ progress });
      recountCourse();
    } catch (err) {
      set({ error: describeError(err), draft: [], outlineEmpty: false, exercise: null });
    }
  };

  /** 导读正文读腿（`KA-19`：缺文件判 200 带 `exists=false`，不是 404——矛盾态要显示出来） */
  const loadNarrative = async (nodeId: string) => {
    try {
      const out = await getKpNarrative(nodeId);
      const missing = !out.exists || (out.content ?? '').trim() === '';
      set({
        detailNarrative: {
          loading: false,
          available: !missing,
          content: missing ? '' : out.content,
          reason: missing ? '这一条还没有导读正文：正文文件不在盘上，屏上不拿空文件当正文。' : '',
        },
      });
    } catch (err) {
      set({ detailNarrative: { loading: false, available: false, content: '', reason: describeError(err) } });
    }
  };

  /**
   * 详情格的读腿：行按 `node_id` 认；上一个／下一个只走**同级行页序**。
   * 导读只给章节与其下的知识点（知识点读所属章的正文，章级导读正文由内容解析批次写出）；
   * 习题／其他按令不出总结与导读，故一条正文腿都不发。
   */
  const openDetailOf = async (nodeId: string) => {
    const { draft } = get();
    const node = draft.find((row) => row.nodeId === nodeId);
    if (!node) {
      set({ detail: null, detailError: '这一行不在当前目录里（可能刚被对方重跑顶掉），刷新后再看。' });
      return;
    }
    const siblings = siblingRowsOf(draft, node.parentKey)
      .map((row) => row.nodeId)
      .filter((id): id is string => Boolean(id));
    const chapter = chapterAncestorOf(draft, node.key);
    set({
      detail: {
        nodeId,
        name: node.name,
        nodeType: node.nodeType,
        chapterNodeId: chapter?.nodeId ?? null,
        siblings,
        index: siblings.indexOf(nodeId),
        summary: node.summary,
        rev: node.rev,
        confirmed: node.confirmed,
        pageStart: node.pageStart,
      },
      detailError: null,
    });
    const narrativeId = node.nodeType === 'chapter' ? nodeId : node.nodeType === 'point' ? chapter?.nodeId : null;
    if (!narrativeId) {
      set({ detailNarrative: { loading: false, available: false, content: '', reason: '' } });
      return;
    }
    set({ detailNarrative: { loading: true, available: false, content: '', reason: '' } });
    await loadNarrative(narrativeId);
  };

  const resetBody = () => set({
    selectedKey: null,
    pages: {},
    range: null,
    loadedThrough: 0,
    sectionStats: { pages: 0, blocks: 0, chars: 0 },
    // 详情栏与中栏同属一次选书作用域：不清就会把上一本书的章总结留在右栏，其「保存结果」仍指向旧 node_id
    detail: null,
    detailNarrative: { loading: false, available: false, content: '', reason: '' },
    detailGenerating: null,
    detailConfirming: false,
    detailError: null,
    // 习题面同属一次选书作用域：旧书的目标、会话读数与续跑承诺不得带进下一本
    exercise: null,
    exerciseTargetId: null,
    exerciseOwnOutlineEmpty: false,
    exerciseEmptyRun: false,
    exerciseSelected: [],
    exercisePendingView: false,
    exerciseVerifyFilter: null,
    exerciseSelectScope: 'chapter',
  });

  /**
   * 批次提交的唯一出口：整本或弹窗里那一行的页区间，加一枚可选的人工评审意见；各腿各带自己的 `stage`。
   * 习题腿另外带两键：`retry_node_ids`（选中题重解析）与 `target_book_id`（配套目标）；两键都只按实际有值上送。
   */
  const submitJob = async (
    scope: { start: number | null; end: number | null; note: string },
    stage: KpParseStage | 'exercise' = 'outline',
    extras: { target_book_id?: string; retry_node_ids?: string[] } = {},
  ): Promise<boolean> => {
    const { bookId, job, inFlightBatch } = get();
    if (!bookId) {
      notifyReject(NO_BOOK_MESSAGE);
      return false;
    }
    if (job?.phase === 'running') {
      notifyReject(`批次 ${job.genBatch} 还在飞（工作区仍有 draft 行），屏侧不叠批。`);
      return false;
    }
    if (inFlightBatch) {
      notifyReject(`这本书已有在飞批次 ${inFlightBatch}，屏侧不叠批（在飞判据只认工作区的 draft 行）。`);
      return false;
    }
    const note = scope.note.trim();
    // 第五令：两枚目录钮只跑目录腿；内容解析走 `KA-43` 的 content 腿（只补内容、不重发目录）
    const body: {
      book_id: string; page_start?: number; page_end?: number; review_note?: string;
      stage: KpParseStage | 'exercise'; target_book_id?: string; retry_node_ids?: string[];
    } = { book_id: bookId, stage };
    if (scope.start !== null && scope.end !== null) {
      body.page_start = scope.start;
      body.page_end = scope.end;
    }
    if (note !== '') body.review_note = note;
    if (extras.target_book_id) body.target_book_id = extras.target_book_id;
    if (extras.retry_node_ids && extras.retry_node_ids.length > 0) {
      body.retry_node_ids = extras.retry_node_ids;
    }
    set({ jobError: null, job: null, error: null });
    try {
      const accepted = await createKpJob(body);
      set({
        job: {
          genBatch: accepted.gen_batch, phase: 'running', stage, counts: {}, message: '',
          polls: 0, reviewNote: note,
        },
      });
      message.success(stage === 'exercise' ? `已开始解析习题（批次 ${accepted.gen_batch}）` : `已开始解析（批次 ${accepted.gen_batch}）`);
      stopKpJobPolling();
      kpJobTimer = setInterval(() => void useKpReviewStore.getState().pollKpJobOnce(), KP_JOB_POLL_MS);
      return true;
    } catch (err) {
      notifyReject(describeError(err));
      return false;
    }
  };

  return {
    domainId: null,
    domainName: '',
    courseId: null,
    courseName: '',
    bookId: null,
    bookKind: 'textbook',
    textbookId: null,
    exerciseBookId: null,
    exercise: null,
    exercisePacks: {},
    exercisePacksEpoch: 0,
    exerciseTargetId: null,
    exerciseOwnOutlineEmpty: false,
    exerciseEmptyRun: false,
    exerciseSelected: [],
    exercisePendingView: false,
    exerciseVerifyFilter: null,
    exerciseSelectScope: 'chapter',
    domains: [],
    progress: new Map(),
    doneBooksInCourse: 0,
    editMode: false,
    draft: [],
    draftError: null,
    outlineEmpty: false,
    localSeq: 0,
    selectedKey: null,
    range: null,
    pages: {},
    loadedThrough: 0,
    sectionStats: { pages: 0, blocks: 0, chars: 0 },
    detail: null,
    detailNarrative: { loading: false, available: false, content: '', reason: '' },
    detailSaving: false,
    detailGenerating: null,
    detailConfirming: false,
    detailError: null,
    inFlightBatch: null,
    reviewNote: '',
    reparseModalOpen: false,
    reparseStage: 'outline',
    reparseStartKey: null,
    reparseEndKey: null,
    job: null,
    jobError: null,
    loading: false,
    error: null,
    notice: null,

    enter: async (input) => {
      stopKpJobPolling();
      set({ loading: true, error: null, job: null, jobError: null, reviewNote: '', reparseModalOpen: false, reparseStartKey: null, reparseEndKey: null });
      let domains: CatalogDomain[] = [];
      try {
        const tree = await getParsingTree();
        domains = catalogOf(tree.nodes);
      } catch (err) {
        set({ loading: false, error: describeError(err) });
        return;
      }
      const domain = domains.find((row) => row.domain_id === (input?.domain ?? get().domainId)) ?? domains[0] ?? null;
      const progress = await scanDomain(domain);
      const course = (domain?.courses ?? []).find((row) => row.course_id === input?.course)
        ?? pickDefaultCourse(domain ?? undefined, progress);
      // 深链可指名习题集（`?book=b07`）：命中习题集就进习题面；一屏只选一本书，故不另留教材位
      const namedExercise = exerciseBooksOf(course).find((row) => row.book_id === input?.book) ?? null;
      const named = namedExercise
        ?? textbooksOf(course).find((row) => row.book_id === input?.book)
        ?? pickDefaultBook(course ?? null, progress);
      const exerciseBook = namedExercise ?? (named?.doc_kind === 'exercise' ? named : null);
      const textbook = exerciseBook ? null : named;
      const bookKind: BookFace = exerciseBook ? 'exercise' : 'textbook';
      set({
        domains,
        domainId: domain?.domain_id ?? null,
        domainName: domain?.name ?? '',
        courseId: course?.course_id ?? null,
        courseName: course?.name ?? '',
        bookKind,
        textbookId: textbook?.book_id ?? null,
        exerciseBookId: exerciseBook?.book_id ?? null,
        bookId: named?.book_id ?? null,
        progress,
        doneBooksInCourse: countDoneBooks(course ?? null, progress),
        editMode: false,
      });
      resetBody();
      await loadWorkspace();
      if (bookKind === 'exercise') {
        set({ exerciseTargetId: get().exercise?.target_book_id ?? null });
      }
      set({ loading: false });
      if (bookKind === 'exercise') return;
      if (!get().selectedKey) await get().showCover();
      const firstRow = orderedDraft(get().draft).find((node) => node.nodeId);
      if (firstRow && !get().detail) await openDetailOf(firstRow.nodeId as string);
    },

    pickDomain: async (domainId) => {
      stopKpJobPolling();
      const domain = get().domains.find((row) => row.domain_id === domainId) ?? null;
      const progress = await scanDomain(domain);
      const course = pickDefaultCourse(domain ?? undefined, progress);
      const book = pickDefaultBook(course ?? null, progress);
      set({
        domainId: domain?.domain_id ?? null,
        domainName: domain?.name ?? '',
        courseId: course?.course_id ?? null,
        courseName: course?.name ?? '',
        bookKind: book?.doc_kind === 'exercise' ? 'exercise' : 'textbook',
        textbookId: book?.doc_kind === 'exercise' ? null : book?.book_id ?? null,
        exerciseBookId: book?.doc_kind === 'exercise' ? book.book_id : null,
        bookId: book?.book_id ?? null,
        progress,
        doneBooksInCourse: countDoneBooks(course ?? null, progress),
        editMode: false,
        job: null,
        jobError: null,
        reviewNote: '',
        reparseModalOpen: false,
        reparseStartKey: null,
        reparseEndKey: null,
      });
      resetBody();
      await loadWorkspace();
      if (get().bookKind === 'exercise') {
        set({ exerciseTargetId: get().exercise?.target_book_id ?? null });
        return;
      }
      await get().showCover();
    },

    pickCourse: async (courseId) => {
      stopKpJobPolling();
      const domain = get().domains.find((row) => row.domain_id === get().domainId);
      const course = domain?.courses.find((row) => row.course_id === courseId) ?? null;
      const book = pickDefaultBook(course, get().progress);
      set({
        courseId: course?.course_id ?? null,
        courseName: course?.name ?? '',
        bookKind: book?.doc_kind === 'exercise' ? 'exercise' : 'textbook',
        textbookId: book?.doc_kind === 'exercise' ? null : book?.book_id ?? null,
        exerciseBookId: book?.doc_kind === 'exercise' ? book.book_id : null,
        bookId: book?.book_id ?? null,
        editMode: false,
        job: null,
        jobError: null,
        reviewNote: '',
        reparseModalOpen: false,
        reparseStartKey: null,
        reparseEndKey: null,
      });
      resetBody();
      await loadWorkspace();
      if (get().bookKind === 'exercise') {
        set({ exerciseTargetId: get().exercise?.target_book_id ?? null });
        return;
      }
      await get().showCover();
    },

    /** 教材：切回教材面；一屏只选一本书，故清掉习题集位（不再各记各的） */
    pickBook: async (bookId) => {
      stopKpJobPolling();
      set({
        bookKind: 'textbook', textbookId: bookId, exerciseBookId: null, bookId, editMode: false, job: null,
        jobError: null, reviewNote: '', reparseModalOpen: false, reparseStartKey: null, reparseEndKey: null,
      });
      resetBody();
      await loadWorkspace();
      await get().showCover();
    },

    /** 习题集：切到习题面并读该书工作区（左栏目录＋题框＋模式与未匹配都在这一条读腿） */
    pickExerciseBook: async (bookId) => {
      stopKpJobPolling();
      set({
        bookKind: 'exercise', exerciseBookId: bookId, textbookId: null, bookId, editMode: false, job: null,
        jobError: null, reviewNote: '', reparseModalOpen: false, reparseStartKey: null, reparseEndKey: null,
      });
      resetBody();
      await loadWorkspace();
      set({ exerciseTargetId: get().exercise?.target_book_id ?? null });
    },

    /** 书籍框：按种类分派（教材／习题集两面对用户透明，屏上只显示选中的这一本） */
    pickAnyBook: async (bookId) => {
      const course = get().domains
        .find((row) => row.domain_id === get().domainId)
        ?.courses.find((row) => row.course_id === get().courseId) ?? null;
      const book = booksOf(course).find((row) => row.book_id === bookId);
      if (book?.doc_kind === 'exercise') {
        await get().pickExerciseBook(bookId);
        return;
      }
      await get().pickBook(bookId);
    },

    reload: async () => {
      const domain = get().domains.find((row) => row.domain_id === get().domainId) ?? null;
      const progress = await scanDomain(domain);
      set({ progress });
      recountCourse();
      await loadWorkspace();
      if (get().bookKind === 'exercise') {
        if (!get().exerciseTargetId) set({ exerciseTargetId: get().exercise?.target_book_id ?? null });
        return;
      }
      const { selectedKey, range } = get();
      if (selectedKey && range) await advanceBatch();
      else await get().showCover();
    },

    setEditMode: (on) => set({ editMode: on, draftError: null }),

    renameDraft: (key, name) => commitDraft(
      get().draft.map((node) => (node.key === key ? { ...node, name, dirty: true } : node)),
    ),

    setDraftRange: (key, start, end) => commitDraft(
      get().draft.map((node) => (node.key === key
        ? { ...node, pageStart: Number.isInteger(start) ? start : null, pageEnd: Number.isInteger(end) ? end : null, dirty: true }
        : node)),
    ),

    setDraftParent: (key, parentKey) => {
      const node = get().draft.find((row) => row.key === key);
      if (!node) return false;
      if (parentKey === key) {
        set({ draftError: '不能把节点挂到自己下面' });
        return false;
      }
      return commitDraft(get().draft.map((row) => (row.key === key ? { ...row, parentKey, dirty: true } : row)));
    },

    moveDraft: (key, delta) => {
      const draft = get().draft;
      const node = draft.find((row) => row.key === key);
      if (!node) return false;
      const siblings = orderedDraft(draft).filter((row) => row.parentKey === node.parentKey);
      const index = siblings.findIndex((row) => row.key === key);
      const target = siblings[index + delta];
      if (!target) {
        set({ draftError: delta < 0 ? '已经是同层第一条，不能再上移' : '已经是同层最后一条，不能再下移' });
        return false;
      }
      return commitDraft(draft.map((row) => {
        if (row.key === node.key) return { ...row, orderHint: target.orderHint, dirty: true };
        if (row.key === target.key) return { ...row, orderHint: node.orderHint, dirty: true };
        return row;
      }));
    },

    addDraft: (parentKey) => {
      const draft = get().draft;
      const parent = draft.find((row) => row.key === parentKey);
      const seq = get().localSeq + 1;
      const nodes = addLocalNode(
        draft,
        parentKey,
        `未命名目录 ${seq}`,
        { start: parent?.pageStart ?? null, end: parent?.pageEnd ?? null, startBlock: parent?.startBlock ?? null },
      );
      const next = nodes.map((row) => (row.origin === 'local' && row.name === `未命名目录 ${seq}`
        ? { ...row, key: `${LOCAL_KEY_PREFIX}${seq}` }
        : row));
      set({ draft: next, localSeq: seq, draftError: null });
      return `${LOCAL_KEY_PREFIX}${seq}`;
    },

    removeDraft: (key) => {
      const draft = get().draft;
      const node = draft.find((row) => row.key === key);
      if (!node) return false;
      if (draft.some((row) => row.parentKey === key)) {
        set({ draftError: '该目录下还有子目录，先把子目录改挂别处' });
        return false;
      }
      return commitDraft(draft.filter((row) => row.key !== key));
    },

    selectNode: async (key) => {
      const node = get().draft.find((row) => row.key === key);
      // 习题面只拿选中行筛题框：不取正文页、不点详情（题框的正文由题包读腿给）；
      // 选章即退出待梳理视图，正文回到该章全部题
      if (get().bookKind === 'exercise') {
        set({
          selectedKey: key, detail: null, detailError: null,
          exercisePendingView: false, exerciseVerifyFilter: null,
        });
        return;
      }
      const range = rangeOfRef({ page_start: node?.pageStart ?? undefined, page_end: node?.pageEnd ?? undefined });
      set({
        selectedKey: key,
        range,
        pages: {},
        loadedThrough: 0,
        sectionStats: { pages: 0, blocks: 0, chars: 0 },
      });
      if (range) await advanceBatch();
      if (node?.nodeId) await openDetailOf(node.nodeId);
    },

    /** 中栏未选中目录行时的默认落点＝第 1 页（封面／书名页），规划第⑤条 */
    showCover: async () => {
      const { bookId } = get();
      if (!bookId) return;
      set({ selectedKey: null, range: null, loadedThrough: 0 });
      await loadPage(bookId, COVER_PAGE);
    },

    loadMorePages: advanceBatch,

    openDetail: (nodeId) => openDetailOf(nodeId),

    stepDetail: async (delta) => {
      const detail = get().detail;
      if (!detail) return;
      const list = detail.siblings;
      if (list.length <= 1) {
        set({ detailError: '这一级下只有这一行，无上一个／下一个' });
        return;
      }
      const next = detail.index + delta;
      if (next < 0 || next >= list.length) {
        set({ detailError: delta < 0 ? '已经是这一级的第一条，不能再上一个' : '已经是这一级的最后一条，不能再下一个' });
        return;
      }
      set({ detailError: null });
      // 三栏共用一枚游标（selectedKey）：上一个／下一个不能只换右栏，目录选中线与正文页区间
      // 必须同点移动；按钮仍留详情页脚（2026-11-06 用户裁决），联动由 selectNode 一处给出。
      const target = get().draft.find((row) => row.nodeId === list[next]);
      if (target) {
        await get().selectNode(target.key);
        return;
      }
      await openDetailOf(list[next]);
    },

    setDetailSummary: (text) => set((s) => (s.detail ? { detail: { ...s.detail, summary: text } } : {})),

    /**
     * 未确认＝先 PATCH 总结（`if_rev`）再 POST confirm（用 PATCH 回的新序号）；已确认＝只存修改。
     * 两腿都是已在册写腿，422 只可能出在确认那一步，此时总结已落库——措辞如实说出「总结已保存」。
     */
    saveAndConfirm: async () => {
      const detail = get().detail;
      if (!detail) return false;
      if (detail.nodeType !== 'chapter' && detail.nodeType !== 'point') {
        set({ detailError: '习题与其他行只展示名称与类型，不写总结。' });
        return false;
      }
      set({ detailSaving: true, detailError: null });
      let patched: Awaited<ReturnType<typeof patchKpNode>>;
      try {
        patched = await patchKpNode(detail.nodeId, { summary: detail.summary, if_rev: detail.rev });
      } catch (err) {
        set({ detailSaving: false, detailError: describeError(err) });
        return false;
      }
      const summary = patched.summary ?? detail.summary;
      const savedRev = patched.rev ?? detail.rev + 1;
      if (detail.confirmed === 1) {
        set({
          detailSaving: false,
          detail: { ...detail, summary, rev: savedRev },
          notice: `已保存修改：${detail.name}`,
        });
        await loadWorkspace();
        return true;
      }
      set({ detailSaving: false, detailConfirming: true });
      try {
        const out = await confirmKpNode(detail.nodeId, { confirmed: true, if_rev: savedRev });
        set({
          detailConfirming: false,
          detail: { ...detail, summary, confirmed: out.confirmed, rev: out.rev },
          notice: `已保存并确认：${detail.name}`,
        });
        await loadWorkspace();
        return true;
      } catch (err) {
        const body = err instanceof ApiError && err.status === 422
          ? (err.detail as { missing?: unknown; confirmed?: unknown; rev?: unknown } | undefined)
          : undefined;
        const missing = Array.isArray(body?.missing) ? body.missing.map((item) => String(item)) : [];
        if (missing.length > 0) {
          set({
            detailConfirming: false,
            detail: {
              ...detail,
              summary,
              confirmed: typeof body?.confirmed === 'number' ? body.confirmed : detail.confirmed,
              rev: typeof body?.rev === 'number' ? body.rev : savedRev,
            },
            detailError: `总结已保存；确认被拒：${missing.join('；')}`,
          });
          return false;
        }
        set({
          detailConfirming: false,
          detail: { ...detail, summary, rev: savedRev },
          detailError: describeError(err),
        });
        return false;
      }
    },

    /**
     * 一键生成（2026-11-05 用户令）：章＝总结腿→导读腿两段串行（同一句建议两腿同发），
     * 点＝只走总结腿。总结腿失败即止；导读腿失败保留已生成的总结并点名「总结已生成；导读生成失败」。
     */
    generateDetail: async (guidance?: string) => {
      const detail = get().detail;
      if (!detail) return false;
      if (detail.nodeType !== 'chapter' && detail.nodeType !== 'point') {
        set({ detailError: '只有章节与知识点可以一键生成。' });
        return false;
      }
      const note = (guidance ?? '').trim();
      const summaryInput = note ? { if_rev: detail.rev, revision_note: note } : { if_rev: detail.rev };
      set({ detailSaving: true, detailGenerating: 'summary', detailError: null });
      try {
        const out = await regenerateKpSummary(detail.nodeId, summaryInput);
        const summary = out.summary ?? detail.summary;
        const rev = out.rev ?? detail.rev + 1;
        set({ detail: { ...detail, summary, rev } });
        if (detail.nodeType === 'point') {
          set({
            detailSaving: false,
            detailGenerating: null,
            notice: `已生成知识点总结：${detail.name}`,
          });
          await loadWorkspace();
          return true;
        }
        set({
          detailGenerating: 'narrative',
          detailNarrative: { loading: true, available: false, content: '', reason: '' },
        });
        try {
          const narrativeInput = note ? { if_rev: rev, revision_note: note } : { if_rev: rev };
          const narrative = await generateKpNarrative(detail.nodeId, narrativeInput);
          set({
            detailSaving: false,
            detailGenerating: null,
            detail: { ...(get().detail ?? detail), rev: narrative.rev ?? rev + 1 },
            detailNarrative: {
              loading: false,
              available: true,
              content: String(narrative.content ?? ''),
              reason: '',
            },
            notice: `已生成本章总结与导读：${detail.name}`,
          });
          await loadWorkspace();
          return true;
        } catch (err) {
          set({
            detailSaving: false,
            detailGenerating: null,
            detailNarrative: { loading: false, available: false, content: '', reason: describeError(err) },
            detailError: `总结已生成；导读生成失败：${describeError(err)}`,
          });
          await loadWorkspace();
          return false;
        }
      } catch (err) {
        set({ detailSaving: false, detailGenerating: null, detailError: describeError(err) });
        return false;
      }
    },

    /** 撤销确认：同一条 `POST …/confirm` 腿反向；409 仍是全族统一的 `detail` 串 */
    withdrawConfirm: async () => {
      const detail = get().detail;
      if (!detail) return false;
      if (detail.nodeType !== 'chapter' && detail.nodeType !== 'point') {
        set({ detailError: '习题与其他行不参与确认（确认位只对章节与知识点开放）。' });
        return false;
      }
      set({ detailConfirming: true, detailError: null });
      try {
        const out = await confirmKpNode(detail.nodeId, { confirmed: false, if_rev: detail.rev });
        set({
          detailConfirming: false,
          detail: { ...detail, confirmed: out.confirmed, rev: out.rev },
          notice: `已撤回确认：${detail.name}`,
        });
        await loadWorkspace();
        return true;
      } catch (err) {
        set({ detailConfirming: false, detailError: describeError(err) });
        return false;
      }
    },

    setReviewNote: (text) => set({ reviewNote: text }),

    /** 弹窗打开＝空态：屏上选中的那枚行不进弹窗（范围只认弹窗里现选的起止两行）；`stage` 决定这一轮跑哪条腿 */
    openReparseModal: (stage = 'outline') => set({
      reparseModalOpen: true,
      reparseStage: stage,
      reparseStartKey: null,
      reparseEndKey: null,
      jobError: null,
    }),

    /** 取消＝清两枚选择、留备注（打了一半的话不该被一次误点抹掉） */
    closeReparseModal: () => set({ reparseModalOpen: false, reparseStartKey: null, reparseEndKey: null }),

    setReparseTarget: (which, key) => set(which === 'start' ? { reparseStartKey: key } : { reparseEndKey: key }),

    /** 《解析目录》＝整本（不两键页区间＝对方 `KA-25` 的缺省形状）；备注不随这一枚上送 */
    submitParseAll: () => submitJob({ start: null, end: null, note: '' }),

    /**
     * 弹窗提交＝现选起止两行派生的页区间＋备注（队头那行的起点页 → 队尾那行的终点页；不给整本退路）。
     * 队头／队尾的先后按**页序**判（`pageOrderedDraft`）：`order_hint` 是读到的行序，不等于正文页序。
     */
    submitReparse: async () => {
      const { bookId, draft, reparseStage, reparseStartKey, reparseEndKey, reviewNote } = get();
      if (!bookId) {
        notifyReject(NO_BOOK_MESSAGE);
        return false;
      }
      const from = draft.find((node) => node.key === reparseStartKey);
      const to = draft.find((node) => node.key === reparseEndKey);
      if (!from || !to) {
        notifyReject('还没有选全重新解析的起止两行。');
        return false;
      }
      if (from.pageStart === null || to.pageEnd === null) {
        notifyReject('这一行没有锚页，给不出重新解析的范围。');
        return false;
      }
      const byPage = pageOrderedDraft(draft);
      if (byPage.indexOf(from) > byPage.indexOf(to)) {
        notifyReject('重新解析的起始行排在结束行之后（区间倒挂），屏侧不替你换序。');
        return false;
      }
      const note = (reviewNote ?? '').trim();
      if (note.length > KP_REVIEW_NOTE_MAX_LEN) {
        notifyReject('人工评审意见太长了，屏侧不替你截断。');
        return false;
      }
      const ok = await submitJob({ start: from.pageStart, end: to.pageEnd, note }, reparseStage);
      // 受理成功＝这一批已带走备注；取消不抹（人还要接着改）
      if (ok) set({ reparseModalOpen: false, reparseStartKey: null, reparseEndKey: null, reviewNote: '' });
      return ok;
    },

    /** 题包读腿：同题只发一次；`exists=false` 与空文件都按「不在盘上」出中文空态 */
    loadExercisePack: async (nodeId) => {
      const cached = get().exercisePacks[nodeId];
      if (cached && (cached.loading || cached.content !== '' || cached.error !== '')) return;
      set((s) => ({ exercisePacks: { ...s.exercisePacks, [nodeId]: { loading: true, content: '', error: '' } } }));
      try {
        const out = await getKpNarrative(nodeId);
        const missing = !out.exists || (out.content ?? '').trim() === '';
        set((s) => ({
          exercisePacks: {
            ...s.exercisePacks,
            [nodeId]: {
              loading: false,
              content: missing ? '' : out.content,
              error: missing ? '这一题的题包正文不在盘上。' : '',
            },
          },
        }));
      } catch (err) {
        set((s) => ({
          exercisePacks: { ...s.exercisePacks, [nodeId]: { loading: false, content: '', error: describeError(err) } },
        }));
      }
    },

    /** 人工换目标＝当场重读工作区（左栏立即换成目标教材目录）；换目标即撤「缺乏题目」的会话读数与勾选 */
    setExerciseTarget: async (bookId) => {
      set({
        exerciseTargetId: bookId, exerciseEmptyRun: false, selectedKey: null,
        exerciseSelected: [], exercisePendingView: false, exerciseVerifyFilter: null,
      });
      await loadWorkspace();
    },

    toggleExerciseItem: (nodeId) => {
      set((s) => ({
        exerciseSelected: s.exerciseSelected.includes(nodeId)
          ? s.exerciseSelected.filter((id) => id !== nodeId)
          : [...s.exerciseSelected, nodeId],
        exercisePendingView: false,
      }));
    },

    selectExerciseItems: (preset) => {
      const items = get().exercise?.items ?? [];
      // 范围先行（2026-11-24 用户令）：`chapter`＝当前选中章后代内的题（未选章＝整册兜底），
      // `book`＝全本；与正文铺题同一把范围尺，章名与计数不再各说各话。
      const scope = get().exerciseSelectScope;
      const keep = scope === 'chapter' ? keysUnderNode(get().draft, get().selectedKey) : null;
      const inScope = keep === null
        ? items
        : items.filter((item) => keep.has(`${POINT_KEY_PREFIX}${item.parent_id ?? ''}`));
      const ids = inScope
        .filter((item) => (preset === 'all' ? true : exerciseVerifyOf(item) === preset))
        .map((item) => item.node_id);
      if (ids.length === 0) {
        notifyReject(scope === 'book' && preset !== 'all'
          ? `全本没有可勾选的「${preset === 'ok' ? '成功' : EXERCISE_VERIFY_LABEL[preset]}」题目。`
          : preset === 'all'
            ? (scope === 'book' ? '这本书还没有题行：没有可勾选的题目。' : '当前章没有题目：先选章或切「全本」。')
            : `没有可勾选的「${preset === 'ok' ? '成功' : EXERCISE_VERIFY_LABEL[preset]}」题目。`);
        return 0;
      }
      set({
        exerciseSelected: ids,
        exercisePendingView: false,
        exerciseVerifyFilter: preset === 'all' ? null : preset,
      });
      return ids.length;
    },

    setExerciseSelectScope: (scope) => set({ exerciseSelectScope: scope }),

    selectExercisePending: () => {
      const next = !get().exercisePendingView;
      // 选待梳理＝正文只看全部悬空题；同时撤掉章节选中线与审核筛选，避免两个视图口径叠在一起
      set({ exercisePendingView: next, ...(next ? { selectedKey: null, exerciseVerifyFilter: null } : {}) });
    },

    /**
     * 审核成功（2026-11-16 用户令）：只对勾选题逐题 `confirm`，已确认行跳过；成功后清空勾选并重读。
     * 语义＝习题+习题解写入数据根；零勾选／全部已确认＝可见拒绝、零出网。
     */
    confirmExerciseSelection: async () => {
      const { bookId, bookKind, exercise, exerciseSelected } = get();
      if (bookKind !== 'exercise' || !bookId) {
        notifyReject('先选一本习题集：没有 book_id 就没有确认目标。');
        return false;
      }
      if (exerciseSelected.length === 0) {
        notifyReject('先在正文勾选题目：未勾选时没有确认目标。');
        return false;
      }
      const confirmed = new Set(
        (exercise?.items ?? []).filter((item) => (item.confirmed ?? 0) !== 0).map((item) => item.node_id),
      );
      const targets = exerciseSelected.filter((id) => !confirmed.has(id));
      if (targets.length === 0) {
        notifyReject('勾选的题目都已是确认态，无需重复确认。');
        return false;
      }
      try {
        for (const id of targets) await confirmKpNode(id, { confirmed: true });
        message.success(`已确认 ${targets.length} 题：习题+习题解写入数据根。`);
        set({ exerciseSelected: [] });
        await loadWorkspace();
        return true;
      } catch (err) {
        notifyReject(describeError(err));
        return false;
      }
    },

    /**
     * 重新梳理（2026-11-16 用户令）：`selected`＝勾选未确认题（零勾选退当前章／整册）；
     * `chapter`＝当前选中章全部未确认题。全无未确认＝可见拒绝、零出网。
     * 目录零行时不再自动接批：先走《重新生成目录》。
     */
    submitExerciseCuration: async (scope) => {
      const {
        bookId, bookKind, exercise, exerciseTargetId, draft, selectedKey, exerciseOwnOutlineEmpty, exerciseSelected,
      } = get();
      if (bookKind !== 'exercise' || !bookId) {
        notifyReject('先选一本习题集：没有 book_id 就没有提交目标。');
        return false;
      }
      const target = exerciseTargetId !== null ? exerciseTargetId : (exercise?.target_book_id ?? '');
      const items = exercise?.items ?? [];
      if (items.length > 0) {
        const unconfirmed = items.filter((item) => (item.confirmed ?? 0) === 0);
        const chapterRow = selectedKey ? draft.find((row) => row.key === selectedKey) : undefined;
        const chapterId = chapterRow?.nodeId ?? null;
        let retryIds: string[];
        if (scope === 'chapter') {
          if (!chapterRow || !chapterId || (chapterRow.nodeType !== 'chapter' && chapterRow.nodeType !== 'exercise')) {
            notifyReject('先在目录选一章：整章重新梳理以当前章为范围。');
            return false;
          }
          retryIds = unconfirmed.filter((item) => item.parent_id === chapterId).map((item) => item.node_id);
        } else {
          const selectedSet = new Set(exerciseSelected);
          let picked = unconfirmed.filter((item) => selectedSet.has(item.node_id));
          if (picked.length === 0) {
            picked = chapterId ? unconfirmed.filter((item) => item.parent_id === chapterId) : unconfirmed;
          }
          retryIds = picked.map((item) => item.node_id);
        }
        if (retryIds.length === 0) {
          notifyReject('这一范围内没有可重新梳理的未确认题目。');
          return false;
        }
        return submitJob({ start: null, end: null, note: '' }, 'exercise', {
          target_book_id: target || undefined,
          retry_node_ids: retryIds,
        });
      }
      if (scope === 'chapter') {
        notifyReject('这本书还没有题行：先《重新生成目录》并「重新梳理」，再按章重梳理。');
        return false;
      }
      if (exerciseOwnOutlineEmpty) {
        notifyReject('这本书还没有目录：先点《重新生成目录》，目录确认后再重新梳理。');
        return false;
      }
      set({ exerciseEmptyRun: false });
      return submitJob({ start: null, end: null, note: '' }, 'exercise', {
        target_book_id: target || undefined,
      });
    },

    /**
     * 「一键梳理目录」（REQ-169 W3）＝只跑目录腿：整本 `outline` 批，收口**不接**习题批。
     * 目录部分先单独确认（用户令：先完成目录部分再继续下一步），故不预判「缺乏题目」——
     * 目录能不能梳理与本书有没有题行无关。
     */
    submitExerciseOutline: async () => {
      const { bookId, bookKind } = get();
      if (bookKind !== 'exercise' || !bookId) {
        notifyReject('先选一本习题集：没有 book_id 就没有提交目标。');
        return false;
      }
      return submitJob({ start: null, end: null, note: '' }, 'outline');
    },

    /** 进度轮询的一条腿（间隔由模块定时器驱动；用例直接调这一枚，不靠假定时器） */
    pollKpJobOnce: async () => {
      const { job, bookId } = get();
      if (!job || !bookId || job.phase !== 'running') {
        stopKpJobPolling();
        return;
      }
      if (job.polls >= KP_JOB_MAX_POLLS) {
        stopKpJobPolling();
        set({ job: { ...job, message: KP_JOB_STOP_MESSAGE } });
        return;
      }
      let out: KpJobProgress;
      try {
        out = await getKpJobProgress(bookId, job.genBatch);
      } catch (err) {
        // 读失败不翻在飞判据：保持 running，下一轮继续（`KA-4` 的当前态只认 `af_kp` 的 draft 行）
        // 第七令＝逐轮读失败只进读数，不每轮敲人一句弹窗
        set({ job: { ...job, message: describeError(err) } });
        return;
      }
      const polls = job.polls + 1;
      if (out.in_flight) {
        // 到上限只停表不翻判据：崩掉的批次仍留 draft 行，屏侧无权判它失败
        if (polls >= KP_JOB_MAX_POLLS) {
          stopKpJobPolling();
          message.warning(KP_JOB_STOP_MESSAGE);
        }
        set({
          job: {
            ...job,
            polls,
            counts: out.counts ?? {},
            message: polls >= KP_JOB_MAX_POLLS ? KP_JOB_STOP_MESSAGE : '',
          },
        });
        return;
      }
      stopKpJobPolling();
      const ledger = out.ledger;
      const settled: KpJobState = ledger
        ? {
          ...job,
          polls,
          counts: out.counts ?? {},
          phase: ledger.status === 'failed' ? 'failed' : 'ok',
          message: ledger.status === 'failed' ? (ledger.error || '批次失败（流水未记原因）') : '',
          reviewNote: ledger.review_note ?? job.reviewNote,
        }
        : {
          ...job,
          polls,
          counts: out.counts ?? {},
          phase: 'ok',
          message: KP_JOB_NO_LEDGER_MESSAGE,
        };
      set({ job: settled });
      // 第七令＝终态只出这一句：成功报目录行数／题行数，失败报流水原文，流水缺席不报喜
      if (!ledger) message.warning(KP_JOB_NO_LEDGER_MESSAGE);
      else if (ledger.status === 'failed') message.error(`解析失败：${settled.message}`);
      else if (job.stage === 'exercise') message.success(`解析完成：习题 ${Number(out.counts?.point ?? 0)} 行`);
      else message.success(`解析完成：目录 ${outlineRowsReported(ledger, out)} 行`);
      // 习题批次会重写题包：缓存与已挂载题框一起换代，读回来的是这一批的新正文
      if (job.stage === 'exercise') {
        set((s) => ({ exercisePacks: {}, exercisePacksEpoch: s.exercisePacksEpoch + 1 }));
      }
      await loadWorkspace();
      // 跑完一轮仍零题行＝缺乏题目：右栏报第三句并收起「重新梳理题目」
      if (job.stage === 'exercise' && settled.phase !== 'failed' && (get().exercise?.items.length ?? 0) === 0) {
        set({ exerciseEmptyRun: true });
      }
    },

    dismissJob: () => {
      stopKpJobPolling();
      set({ job: null, jobError: null });
    },

    submitOutline: () => {
      const text = get().disabledText('outline.submit');
      set({ notice: text });
      return text;
    },

    disabledText: (leg) => DISABLED_LEGS.find((item) => item.leg === leg)?.text ?? '未接入',

    clearNotice: () => set({ notice: null }),
  };
});
