/**
 * 知识点梳理屏页面用例（REQ-141 门 F・换源后的 v6 判据）
 * 守护六件事：① 三行骨架与三栏栏序——第三行＝重新解析目录／内容解析（两枚解析钮各自独立点亮，第五令＋第九令⑤）；
 * 「解析目录」只在目录零行时出、生成后撤下（2026-11-06 用户令）
 * ＋知识点合并梳理（弹窗＝标准本选择＋一键自动应用＋一句回执，REQ-162）＋本课程梳理完成教材读数＋刷新（第三令的按钮清单）；
 * ② 教材入选项一律＝文档解析管理「已完成」；
 * ③ 左栏纯净目录与编辑四操作（缓冲只在本地，PUT 零出网；第五令撤了入口钮，编辑态只由 store 置位驱动）；④ 中栏拼节读数与逐页直读对账；
 * ⑤ 右栏按四值类型三形（W27）：章节＝可改总结＋「生成本章总结」＋只读导读＋「生成本章学习导读」＋末尾
 *    「保存并确认／撤销确认」＋页脚两钮；知识点＝所属章的总结与导读只读＋本点总结可改＋「重新生成总结」
 *    （无导读生成钮）；习题／其他＝只名称与类型标注，页脚两钮照常可点（翻页是阅读动作、不参与梳理；
 *    2026-11-06 用户令）；「本章知识点」与两枚「一键」已撤。
 *    2026-11-05 用户令：总结与导读先行，「所属页（PDF 页序）」整条撤出（修锚只走重新解析）。
 *    在册写腿五枚＝确认 `POST /kp/nodes/{node_id}/confirm`、总结 `PATCH /kp/nodes/{node_id}`、批次 `POST /kp-jobs`、
 *    单点总结 `POST /kp/nodes/{node_id}/summary`、章导读 `POST /kp/nodes/{node_id}/narrative/generate`；
 *    批次三态的反馈只走弹窗那一句（第七令），第三行下方只剩「目录解析进行中」一句灰字，零数字零批次号；
 * ⑥ 唯一事实源＝屏上不發一条 `/learn/` 或 `/llm/` 请求（改判②换源的界面侧取证，判 URL 不判返回值）；
 *    例外＝合并弹窗开窗后才发的四条腿（REQ-162 三条课程级合并腿：开场读数／标准本切换／一键应用；
 *    REQ-166 主框读腿：`knowledge-points` 带 `book` 读标准本目录、不带读课程层）＋习题集面的两条同步腿
 *    （`exercises/sync/status` 读数与 `exercises/sync`／`exercises/sync/pending` 发令：显式人工发令的
 *    「数据搬运」，只在点「同步状态」弹窗时才发，进场零发）。
 * 数据源全部换成 `af_kp` 工作区读腿（`GET /books/{book_id}/kp`）：目录行身份是 `node_id`，
 * 行区间读派生两键（`KA-42`；夹具不带给的两枚时退回 anchors 最小／最大页），`rejected` 行屏侧不吃。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { message } from 'antd';
import { act } from 'react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { _rs } from 'rc-resize-observer';
import KpReview from './KpReview';
import { mockFetch } from '../test/setup';
import { API_BASE } from '../api/client';
import {
  DISABLED_LEGS, KP_JOB_MAX_POLLS, KP_JOB_STOP_MESSAGE, KP_REVIEW_NOTE_MAX_LEN,
  KP_REVISION_NOTE_DEFAULT, useKpReviewStore,
} from '../stores/kpReview';
import { PAGE_BATCH } from '../stores/learnWorkbench';
import type { Block, BookMeta, ParsingTreeNode } from '../api/axiom';
import type { KpBookStage, KpExercise, KpJobProgress, KpNode, KpNodeKind } from '../api/kp';

// ECharts 依赖 canvas，jsdom 不可用：合并弹窗主框的层级星图以框／条目名单替身透出（同 CourseKnowledge.test）
vi.mock('../components/KpTreeGraph', () => ({
  default: ({ layout, theme }: {
    layout: { width: number; boxes: Array<{ id: string; name: string }>; items: Array<{ id: string; name: string }> };
    theme?: string;
  }) => (
    <div aria-label="层级星图" data-theme={theme} data-width={layout.width}>
      {layout.boxes.map((b) => <span key={b.id} className="kp-box">{b.name}</span>)}
      {layout.items.map((n) => <span key={n.id} className="kp-item">{n.name}</span>)}
    </div>
  ),
}));

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
}

let calls: string[] = [];
let patchBodies: Record<string, unknown>[] = [];
let jobBodies: Record<string, unknown>[] = [];
let regenerateBodies: Record<string, unknown>[] = [];
let narrativeBodies: Record<string, unknown>[] = [];
let confirmBodies: Record<string, unknown>[] = [];
let applyBodies: Record<string, unknown>[] = [];

/** `af_kp` 一行的响应投影（`_kp_node_out` 形状：无 `norm_key`／`meta`） */
function kpNode(over: Partial<KpNode> & { node_id: string; name: string; node_kind: KpNodeKind }): KpNode {
  return {
    book_id: 'b07', job_id: 'afkp-job-1', parent_id: null, depth: 1, order_hint: 1,
    role: '', type: '', summary: '', links: [], narrative_ref: '',
    gen_status: 'candidate', gen_batch: 'afkp-b1', model_ref: 'local:mimo-v2-flash',
    confirmed: 0, rev: 3,
    anchors: [],
    ...over,
  };
}

/** 目录行锚＝起止两页（行区间由 anchors 的最小／最大页派生，不是列） */
function anchorPages(start: number, end: number) {
  return [{ kind: 'page', ref_id: 'b07', page: start, block_indexes: [0] }, { kind: 'page', ref_id: 'b07', page: end, block_indexes: [4] }];
}

function kpNodes(bookId: string = 'b07'): KpNode[] {
  return [
    kpNode({ node_id: 'afkp-c1', name: '第1章 实数', node_kind: 'outline', node_type: 'chapter', depth: 1, parent_id: null, order_hint: 1, anchors: anchorPages(5, 20), book_id: bookId }),
    kpNode({ node_id: 'afkp-c1s1', name: '实数的有序性', node_kind: 'outline', node_type: 'point', depth: 2, parent_id: 'afkp-c1', order_hint: 2, anchors: anchorPages(6, 12), book_id: bookId }),
    kpNode({ node_id: 'afkp-c1s2', name: '实数的完备性', node_kind: 'outline', node_type: 'point', depth: 2, parent_id: 'afkp-c1', order_hint: 3, anchors: anchorPages(13, 20), book_id: bookId }),
    kpNode({ node_id: 'afkp-c2', name: '第2章 数列极限', node_kind: 'outline', node_type: 'chapter', depth: 1, parent_id: null, order_hint: 4, anchors: anchorPages(21, 40), book_id: bookId }),
    // 让位的行（`rejected`）：对方读腿照发不藏行，屏侧必须过滤——目录与详情都不出现
    kpNode({ node_id: 'afkp-c9', name: '让位的一行', node_kind: 'outline', node_type: 'other', parent_id: null, order_hint: 5, gen_status: 'rejected', anchors: anchorPages(41, 44), book_id: bookId }),
    // T14 后现网点行已删净；这三枚遗留行留在夹具里守「旧书不因点行退役被误判完成、点行也不误入目录」
    kpNode({ node_id: 'afkp-p1', name: '确界原理', node_kind: 'point', parent_id: 'afkp-c1s1', depth: 3, order_hint: 1, type: 'concept', summary: '确界原理的总结', book_id: bookId }),
    kpNode({ node_id: 'afkp-p2', name: '单调有界原理', node_kind: 'point', parent_id: 'afkp-c1s2', depth: 3, order_hint: 1, type: 'concept', summary: '', book_id: bookId }),
    kpNode({ node_id: 'afkp-p3', name: '未归档的一条', node_kind: 'point', parent_id: null, depth: null, order_hint: 2, summary: '', book_id: bookId }),
    kpNode({ node_id: 'afkp-p9', name: '让位的一条', node_kind: 'point', parent_id: 'afkp-c1s2', depth: 3, order_hint: 2, gen_status: 'rejected', summary: '', book_id: bookId }),
  ];
}

/** 「总结齐」样本＝章节／知识点行自身总结齐（习题／其他按令不入账）；遗留点行的总结也齐——是否呈绿仍只认 AF 派生位 */
function kpNodesAllDone(bookId: string = 'b07'): KpNode[] {
  return kpNodes(bookId).map((row) => {
    if (row.node_id === 'afkp-p2') return { ...row, summary: '单调有界原理的总结' };
    if (row.node_kind === 'outline' && row.gen_status !== 'rejected') return { ...row, summary: `${row.name} 的总结` };
    return row;
  });
}

function blocksOfPage(page: number): Block[] {
  return [
    { type: 'heading', bbox: [10, 10, 300, 24], text: `第 ${page} 页标题`, level: 2 },
    { type: 'paragraph', bbox: [10, 30, 300, 120], text: `第 ${page} 页正文，含确界原理的叙述。` },
    { type: 'formula', bbox: [10, 130, 300, 150], latex: `\\sup_{x\\in S} x = a \\tag{${page}}` },
  ];
}

function charsOfRange(from: number, to: number): number {
  let sum = 0;
  for (let page = from; page <= to; page += 1) {
    sum += blocksOfPage(page).reduce((acc, block) => acc + String(block.text ?? block.latex ?? '').length, 0);
  }
  return sum;
}

function bookMeta(bookId: string, over: Partial<BookMeta> = {}): BookMeta {
  return {
    book_id: bookId, title: bookId, author: '', page_count: 439, sha256: '', strategy: 'hybrid',
    parse_status: 'pending', pages_done: 439, last_parse_result: 'completed', doc_kind: 'textbook',
    ingest_status: 'ingested', active_job_id: `job-${bookId}`, ...over,
  } as BookMeta;
}

/** 选书行的数据源＝解析管理同一棵树：b07 已完成、b05 部分生效（补充令下不入选） */
function treeNodes(): ParsingTreeNode[] {
  return [
    {
      key: 'domain:math', type: 'domain', title: '数学', domainId: 'math',
      children: [{
        key: 'course:math:ma', type: 'course', title: '数学分析', courseId: 'ma', domainId: 'math',
        children: [
          { key: 'book:b07', type: 'book', title: '数学分析（上）', book: bookMeta('b07') },
          { key: 'book:b05', type: 'book', title: '数学分析（下）', book: bookMeta('b05', { pages_done: 300 }) },
        ],
      }],
    },
  ];
}

/** 两框样本：b07／b05＝教材，b08＝习题集，b09＝已解析但没声明种类（两框都不列） */
function exerciseTree(): ParsingTreeNode[] {
  return [
    {
      key: 'domain:math', type: 'domain', title: '数学', domainId: 'math',
      children: [{
        key: 'course:math:ma', type: 'course', title: '数学分析', courseId: 'ma', domainId: 'math',
        children: [
          { key: 'book:b07', type: 'book', title: '数学分析（上）', book: bookMeta('b07') },
          { key: 'book:b05', type: 'book', title: '数学分析（下）', book: bookMeta('b05') },
          { key: 'book:b08', type: 'book', title: '数学分析习题集', book: bookMeta('b08', { doc_kind: 'exercise' }) },
          { key: 'book:b09', type: 'book', title: '未声明种类', book: bookMeta('b09', { doc_kind: '' }) },
        ],
      }],
    },
  ];
}

/** 题包正文（与 AF 盘上格式同形：`# 题号` 行不进任何一段） */
const EXERCISE_PACK = '# 1\n\n## 题目\n证明 $\\sqrt{2}$ 不是有理数。\n\n## 解答\n反设 $\\sqrt{2}=p/q$，奇偶性矛盾。\n\n## 来源\n第 2 页 习题 1\n';

/** 习题集读面样本：三值各一行＋一枚已确认行 */
const EXERCISE_READING: KpExercise = {
  kind: 'standalone',
  target_book_id: null,
  items: [
    { node_id: 'afx-q1', item_no: '1', parent_id: 'afkp-c1', page_start: 2, page_end: 2, status: 'complete', pack: true, confirmed: 0 },
    { node_id: 'afx-q2', item_no: '2', parent_id: 'afkp-c1', page_start: 3, page_end: 3, status: 'problem_only', pack: true, confirmed: 0 },
    { node_id: 'afx-q3', item_no: '3', parent_id: 'afkp-c1', page_start: 4, page_end: 4, status: 'source_missing', pack: false, confirmed: 0 },
    { node_id: 'afx-q4', item_no: '4', parent_id: 'afkp-c2', page_start: 9, page_end: 9, status: 'complete', pack: true, confirmed: 1 },
  ],
  packs: 3,
  pending_reparse: 1,
  unmatched: [{ item_no: '7', source_pages: [12], reason: '没有对应的题面' }],
  done: false,
};

/** 配套模式样本：目标教材人工指定为 b05 */
const EXERCISE_READING_COMPANION: KpExercise = {
  ...EXERCISE_READING,
  kind: 'companion',
  target_book_id: 'b05',
};

const PROGRESS_RUNNING: KpJobProgress = {
  book_id: 'b07', gen_batch: 'afkp-new', in_flight: true,
  counts: { draft: 4, candidate: 0, rejected: 0, outline: 4, point: 3 }, ledger: null,
};
const PROGRESS_OK: KpJobProgress = {
  book_id: 'b07', gen_batch: 'afkp-new', in_flight: false,
  counts: { draft: 0, candidate: 9, rejected: 1, outline: 4, point: 6 },
  ledger: {
    gen_batch: 'afkp-new', book_id: 'b07', job_id: 'afkp-job-2', status: 'ok',
    page_start: 5, page_end: 20, review_note: '第 3 节的页区间切错了', result: { outline_rows: 4, reference_rows: 1 }, error: '',
  },
};
const PROGRESS_FAILED: KpJobProgress = {
  ...PROGRESS_OK,
  ledger: { ...PROGRESS_OK.ledger as NonNullable<KpJobProgress['ledger']>, status: 'failed', error: '模型调用失败：文本槽位未配置' },
};
const PROGRESS_NO_LEDGER: KpJobProgress = { ...PROGRESS_OK, ledger: null };

/** AF 回包的派生读数：`done` 三条件齐（绿）／未达（金） */
const STAGE_DONE: KpBookStage = { rows: 4, endorsed_rows: 4, blank_summaries: 0, unlocated_rows: 0, done: true };
const STAGE_OPEN: KpBookStage = { rows: 4, endorsed_rows: 0, blank_summaries: 4, unlocated_rows: 0, done: false };
/** 机器梳理完成＝目录／正文／总结齐但人工确认未满（浅绿） */
const STAGE_MACHINE: KpBookStage = { rows: 4, endorsed_rows: 1, blank_summaries: 0, unlocated_rows: 0, done: false };

interface Hub {
  nodes?: KpNode[];
  tree?: ParsingTreeNode[];
  /** 工作区回显的在飞批次号（`find_draft_batch`）：非空即屏侧不叠批 */
  inFlight?: string | null;
  /** 书级派生读数（乙案 `stage`）：给了就随工作区回包；缺席＝旧 AF（不为绿） */
  stage?: KpBookStage;
  /** 逐本派生读数：同屏两本书各自不同态时用；优先于 `stage` */
  stageOf?: Record<string, KpBookStage>;
  /** 进度腿脚本：按轮次取，取完沿用最后一枚（页面用例直接调 `pollKpJobOnce`，不靠假定时器） */
  progress?: KpJobProgress[];
  submit?: { status: number; detail: string };
  patch?: { status: number; detail: string };
  /** 单点重生成（`KA-45`）的拒绝脚本 */
  regenerate?: { status: number; detail: string };
  /** 章导读生成（`KA-47`）的拒绝脚本 */
  narrativeGenerate?: { status: number; detail: string };
  /** 确认位（W8）的拒绝脚本：422 与 200 同形，正文是 `KpConfirmOut` */
  confirm?: { status: number; body: Record<string, unknown> };
  /** 导读正文不在盘上（`exists=false` 的矛盾态） */
  missingNarrative?: boolean;
  /** 习题集（b08）的目录行；缺省＝与 b07 同形 */
  b08?: KpNode[];
  /** 习题读面（`exercise` 键）：给了就随工作区回包；缺席＝教材 */
  exerciseOf?: Record<string, KpExercise>;
  /** 题包正文：题行 → 盘上正文 */
  packs?: Record<string, string>;
  /** 题包不在盘上的题行（`exists=false`） */
  missingPacks?: string[];
  /** 逐页正文夹具替换（W24 用例要往页里放 header／footer／page_number 三类块） */
  pageBlocks?: (page: number) => Block[];
  /** 合并弹窗开场读数（`GET …/merge`）；缺席＝默认两本教材、骨架就绪 */
  merge?: Record<string, unknown>;
  /** 合并一键应用的回包（`POST …/merge/apply`） */
  mergeApply?: Record<string, unknown>;
  /** 合并弹窗主框的标准本目录（`knowledge-points?book=`，书目层） */
  mergeBook?: Record<string, unknown>;
  /** 合并弹窗主框的课程级结果（`knowledge-points` 不带 `book`，课程层） */
  mergeResult?: Record<string, unknown>;
  /** 习题同步状态四数（`GET …/exercises/sync/status`）；缺席＝默认读数 */
  syncStatus?: Record<string, unknown>;
  /** 开始同步的回包（`POST …/exercises/sync`） */
  syncResult?: Record<string, unknown>;
}

/** 合并屏开场：两本教材＋现有骨架读数（默认标准本＝b07） */
const MERGE_OVERVIEW = {
  course_id: 'ma',
  standard_book_id: 'b07',
  books: [
    { book_ref: 'b07', label: '数学分析（下）', textbook: true },
    { book_ref: 'b05', label: '数学分析原理', textbook: true },
  ],
  chapters: 2,
  points: 5,
  aliased: 1,
  multi_source: 0,
  ready: true,
};

/** 主框·标准本视图（书目层）：合并前先看这本教材梳理出的目录 */
const MERGE_BOOK_VIEW = {
  course: { course_id: 'ma', name: '数学分析', track: '分析学', domain_id: 'math', description: '' },
  points: [
    { kp_id: 'bk-c1', name: '第1章 实数', node_kind: 'outline', depth: 1, parent_kp_id: null, order_hint: 1 },
    { kp_id: 'bk-p1', name: '确界原理', node_kind: 'point', parent_kp_id: 'bk-c1', order_hint: 1 },
  ],
  total: 2,
  truncated: false,
  sequence: { enrolled: false, units: [], chapters: [], kp_path: [] },
};

/** 主框·合并结果视图（课程层）：合并后看课程脉络，带一条关系边（图例随之出现） */
const MERGE_RESULT_VIEW = {
  course: { course_id: 'ma', name: '数学分析', track: '分析学', domain_id: 'math', description: '' },
  points: [
    {
      kp_id: 'cc-u1', name: '实数系与完备性', norm_key: '实数系与完备性', node_kind: 'outline',
      depth: 1, parent_kp_id: null, order_hint: 1, meta: { unit_id: 'U1' },
    },
    {
      kp_id: 'cc-p1', name: '确界原理', norm_key: '确界原理', node_kind: 'point',
      parent_kp_id: 'cc-u1', order_hint: 1,
      meta: { relations: [{ target: '实数系与完备性', kind: 'feedback' }] },
    },
  ],
  total: 2,
  truncated: false,
  sequence: { enrolled: false, units: [], chapters: [], kp_path: [] },
};

/** 一键应用回执：章／点三动作计数与写前快照行数（屏上只呈现这三样） */
const MERGE_APPLY = {
  course_id: 'ma',
  standard_book_id: 'b07',
  standard_rows_updated: 2,
  snapshot: { rows: 93, path: 'tmp/req162_kp_backup.json' },
  proposal: { model_ref: 'call-1', llm_called: true, ops: [], rejected: [] },
  result: {
    chapters: { added: 1, modified: 0, merged: 0, rejected: 0, noop: 0 },
    points: { added: 4, modified: 1, merged: 2, rejected: 0, noop: 0 },
    books: {},
    applied: [],
  },
};

function wire(hub: Hub = {}) {
  calls = [];
  patchBodies = [];
  jobBodies = [];
  regenerateBodies = [];
  narrativeBodies = [];
  confirmBodies = [];
  applyBodies = [];
  let pollIndex = 0;
  /** 写腿的落库面：现网服务端持久，读回必须带上新值（屏上回显靠这条取证） */
  const stored: Record<string, Record<string, unknown>> = {};
  /** 导读生成后的落库面：随后的读腿要能读回新文，屏上才不是「生成完又被旧文盖掉」 */
  const narratives: Record<string, string> = {};
  mockFetch.mockImplementation((url: string, init?: { method?: string; body?: string }) => {
    const method = init?.method ?? 'GET';
    calls.push(`${method} ${url}`);
    const body = () => JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
    if (method === 'POST' && url === `${API_BASE}/kp-jobs`) {
      const sent = body();
      jobBodies.push(sent);
      if (hub.submit) return jsonResponse({ detail: hub.submit.detail }, hub.submit.status);
      return jsonResponse({
        book_id: String(sent.book_id), gen_batch: 'afkp-new', evidence_job_id: 'afkp-job-2',
        page_start: sent.page_start ?? 1, page_end: sent.page_end ?? 439, status: 'queued',
      }, 202);
    }
    if (url.match(/\/books\/([^/]+)\/kp-jobs\/([^/?]+)$/)) {
      const script = hub.progress ?? [PROGRESS_RUNNING];
      const out = script[Math.min(pollIndex, script.length - 1)];
      pollIndex += 1;
      return jsonResponse(out);
    }
    // 课程级合并三腿（REQ-162）：开场读数／标准本切换／一键应用
    if (method === 'GET' && url.match(/\/learn\/courses\/([^/]+)\/merge$/)) {
      return jsonResponse(hub.merge ?? MERGE_OVERVIEW);
    }
    // 合并弹窗主框读腿（REQ-166）：带 book 读该书书目层，不带读课程层
    if (method === 'GET' && url.match(/\/learn\/courses\/([^/]+)\/knowledge-points(\?|$)/)) {
      const book = /[?&]book=([^&]+)/.exec(url)?.[1] ?? '';
      return jsonResponse(book ? (hub.mergeBook ?? MERGE_BOOK_VIEW) : (hub.mergeResult ?? MERGE_RESULT_VIEW));
    }
    if (method === 'PUT' && url.match(/\/learn\/courses\/([^/]+)\/merge\/standard$/)) {
      return jsonResponse({ standard_book_id: body().book_ref, rows_updated: 1, persisted: true });
    }
    if (method === 'POST' && url.match(/\/learn\/courses\/([^/]+)\/merge\/apply$/)) {
      applyBodies.push(body());
      return jsonResponse(hub.mergeApply ?? MERGE_APPLY);
    }
    // 习题同步状态（梳理屏第三行弹窗的白名单 /learn/* 两腿）
    if (method === 'GET' && url.match(/\/learn\/courses\/([^/]+)\/exercises\/sync\/status/)) {
      const book = /[?&]book=([^&]+)/.exec(url)?.[1] ?? '';
      return jsonResponse(hub.syncStatus ?? {
        course_id: 'ma', book_ref: book, exercise_rows: 895,
        confirmed_with_pack: 521, synced: 100, gap: 421,
      });
    }
    if (method === 'POST' && url.match(/\/learn\/courses\/([^/]+)\/exercises\/sync/)) {
      return jsonResponse(hub.syncResult ?? {
        course_id: 'ma',
        books: [{ book_ref: 'b08', ok: true, created: 20, updated: 0, unchanged: 80,
          skipped_unconfirmed: 5, skipped_no_pack: 0, skipped_no_solution: 2 }],
        totals: { created: 20 },
      });
    }
    const summaryMatch = method === 'POST' ? url.match(/\/kp\/nodes\/([^/]+)\/summary$/) : null;
    if (summaryMatch) {
      const sent = body();
      regenerateBodies.push(sent);
      if (hub.regenerate) return jsonResponse({ detail: hub.regenerate.detail }, hub.regenerate.status);
      const id = summaryMatch[1];
      const base = (hub.nodes ?? kpNodes()).find((row) => row.node_id === id)
        ?? kpNode({ node_id: id, name: id, node_kind: 'outline' });
      const out = { ...base, summary: `${base.name} 重新生成的总结`, rev: (base.rev ?? 0) + 1 } as unknown as KpNode;
      stored[id] = { summary: out.summary, rev: out.rev };
      return jsonResponse(out);
    }
    // 确认位（W8）：422 与 200 同形，拒收正文也是 `KpConfirmOut`（缺项在 `missing`）
    const confirmMatch = method === 'POST' ? url.match(/\/kp\/nodes\/([^/]+)\/confirm$/) : null;
    if (confirmMatch) {
      const sent = body();
      confirmBodies.push(sent);
      if (hub.confirm) return jsonResponse(hub.confirm.body, hub.confirm.status);
      const id = confirmMatch[1];
      const base = (hub.nodes ?? kpNodes()).find((row) => row.node_id === id)
        ?? kpNode({ node_id: id, name: id, node_kind: 'outline' });
      const rev = Number(stored[id]?.rev ?? base.rev ?? 0) + 1;
      const out = { node_id: id, confirmed: sent.confirmed ? 1 : 0, rev, missing: [] };
      stored[id] = { ...(stored[id] ?? {}), confirmed: out.confirmed, rev };
      return jsonResponse(out);
    }
    if (method === 'PATCH' && url.startsWith(`${API_BASE}/kp/nodes/`)) {
      const sent = body();
      patchBodies.push(sent);
      if (hub.patch) return jsonResponse({ detail: hub.patch.detail }, hub.patch.status);
      const id = url.slice(`${API_BASE}/kp/nodes/`.length);
      const base = (hub.nodes ?? kpNodes()).find((row) => row.node_id === id)
        ?? kpNode({ node_id: id, name: id, node_kind: 'point' });
      const rev = Number(stored[id]?.rev ?? base.rev ?? 0) + 1;
      const out = { ...base, ...(stored[id] ?? {}), ...sent, node_id: id, rev } as unknown as KpNode;
      delete (out as Record<string, unknown>).if_rev;
      const written = { ...(stored[id] ?? {}), ...sent, rev };
      delete (written as Record<string, unknown>).if_rev;
      stored[id] = written;
      return jsonResponse(out);
    }
    const narrativeGenerateMatch = method === 'POST' ? url.match(/\/kp\/nodes\/([^/]+)\/narrative\/generate$/) : null;
    if (narrativeGenerateMatch) {
      narrativeBodies.push(body());
      if (hub.narrativeGenerate) {
        return jsonResponse({ detail: hub.narrativeGenerate.detail }, hub.narrativeGenerate.status);
      }
      const id = narrativeGenerateMatch[1];
      const content = `${id} 重新生成的导读：先看总问题，再逐点推进。`;
      narratives[id] = content;
      return jsonResponse({
        node_id: id, narrative_ref: `kp/${id}.md`, exists: true,
        content, bytes: content.length, rev: 9,
      });
    }
    const narrativeMatch = url.match(/\/kp\/nodes\/([^/]+)\/narrative$/);
    if (narrativeMatch) {
      const id = narrativeMatch[1];
      // 题包正文与章导读共用这条读腿：题行按 `hub.packs` 给，缺档按 `missingPacks` 造矛盾态
      const pack = hub.packs?.[id];
      if (pack !== undefined) {
        return jsonResponse({
          node_id: id, narrative_ref: `kp/${id}.md`, exists: true,
          content: pack, bytes: pack.length, rev: 1,
        });
      }
      if (hub.missingPacks?.includes(id)) {
        return jsonResponse({ node_id: id, narrative_ref: '', exists: false, content: '', bytes: 0, rev: 1 });
      }
      const generated = narratives[id];
      return jsonResponse({
        node_id: id, narrative_ref: hub.missingNarrative && !generated ? '' : `kp/${id}.md`,
        exists: Boolean(generated) || !hub.missingNarrative,
        content: generated ?? (hub.missingNarrative ? '' : `${id} 的导读正文：先讲这一节做什么。`),
        bytes: generated ? generated.length : (hub.missingNarrative ? 0 : 30), rev: generated ? 9 : 1,
      });
    }
    const workspaceMatch = url.match(/\/books\/([^/]+)\/kp$/);
    if (workspaceMatch) {
      const bookId = workspaceMatch[1];
      const rows = bookId === 'b08' ? hub.b08 ?? kpNodes('b08') : hub.nodes ?? kpNodes();
      const nodes = rows.map((row) => ({ ...row, ...(stored[row.node_id] ?? {}) }));
      const exercise = hub.exerciseOf?.[bookId];
      const stage = hub.stageOf?.[bookId] ?? hub.stage;
      return jsonResponse({
        book_id: bookId, in_flight_batch: hub.inFlight ?? null, nodes, review_flags: [],
        ...(stage ? { stage } : {}),
        ...(exercise ? { exercise } : {}),
      });
    }
    if (url.includes('/parsing/tree')) {
      return jsonResponse({ nodes: hub.tree ?? treeNodes(), sources: { shared_tables: 'ok', axiom_flow: 'ok' } });
    }
    const page = Number(url.match(/\/pages\/(\d+)/)?.[1] ?? 0);
    if (page) return jsonResponse({ page, source: 'mineru', blocks: (hub.pageBlocks ?? blocksOfPage)(page), image_url: null });
    return jsonResponse({});
  });
}

const writeCalls = () => calls.filter((c) => /^(POST|PUT|PATCH|DELETE) /.test(c));
/** 结构读腿（不含逐页正文）＝数据源换没换干净，看这一串 URL 就够 */
const structuralReads = () => calls.filter((c) => c.startsWith('GET ') && !/\/pages\//.test(c));
/** 换源前的两条旧腿（§⑥ 学习与 §模型）：本屏一条都不该再发 */
const learnLegs = () => calls.filter((c) => /\/learn\/|\/llm/.test(c));

function renderPage(width: number, route = '/admin/kp-review?course=ma&book=b07') {
  Object.defineProperty(window, 'innerWidth', { configurable: true, writable: true, value: width });
  return render(
    <MemoryRouter initialEntries={[route]}>
      <Routes>
        <Route path="/admin/kp-review" element={<KpReview />} />
      </Routes>
    </MemoryRouter>,
  );
}

/**
 * 编辑态＝直接置 store（第五令撤了栏底入口钮：目录只由「一键解析」生成，编辑态代码与用例按令保留、
 * 屏上不可达）；随后选中一行（编辑器只展开在选中行上）
 */
async function enterEditMode(key: string) {
  // 先等页面把目录读回来再置位：进场装载会重置屏态，置早了会被读腿覆盖掉
  await focusRow(key);
  act(() => {
    useKpReviewStore.setState({ editMode: true });
  });
}

/** 选中一行，并等中栏那一节的正文到位 */
async function focusRow(key: string) {
  fireEvent.click(await screen.findByTestId(`outline-row-${key}`));
  await screen.findByTestId('section-stats');
}

/** 当前行序（同步 query，供 waitFor 内的顺序断言用；async query 返 Promise 不能直接 map） */
const rowOrder = () => screen.queryAllByTestId(/outline-row-/).map((row) => row.getAttribute('data-key'));

const rowNode = (key: string) => useKpReviewStore.getState().draft.find((r) => r.key === key);

/** 在弹窗里选一枚目录行（W21＝队头／队尾两框；antd Select＝mouseDown 展开，再按 option 文本前缀点） */
async function pickReparseRow(ariaName: string, labelStart: string) {
  fireEvent.mouseDown(screen.getByRole('combobox', { name: ariaName }));
  const option = await waitFor(() => {
    // 两枚下拉共用 body 挂载点：前一枚关窗时只挂 leave 动画、没有 hidden 类，
    // 取「非 leave 的最后那一枚」才是刚点开的这一枚，否则会选进上一枚的副本
    const open = [...document.querySelectorAll('.ant-select-dropdown')]
      .filter((el) => !el.classList.contains('ant-select-dropdown-hidden') && !el.className.includes('leave'));
    const dropdown = open[open.length - 1];
    expect(dropdown).toBeDefined();
    const el = [...(dropdown as HTMLElement).querySelectorAll('.ant-select-item-option-content')]
      .find((n) => (n.textContent ?? '').startsWith(labelStart));
    expect(el).toBeDefined();
    return el as HTMLElement;
  });
  fireEvent.click(option);
}

const pickReparseStart = (labelStart: string) => pickReparseRow('起始目录行', labelStart);
const pickReparseEnd = (labelStart: string) => pickReparseRow('结束目录行', labelStart);

/** 后随＝DOM 文档序在后者之后（栏序断言用；jsdom 支持 compareDocumentPosition） */
function follows(a: HTMLElement, b: HTMLElement) {
  return (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) === Node.DOCUMENT_POSITION_FOLLOWING;
}

/** 页面用例只驱动界面；轮询由 store 的那一枚动作手动推进（间隔 3s 的真实定时器不进用例） */
const poll = async () => useKpReviewStore.getState().pollKpJobOnce();

beforeEach(() => {
  useKpReviewStore.setState(useKpReviewStore.getInitialState());
  mockFetch.mockReset();
});

afterEach(() => {
  // 停表＋清在途记账：提交过的用例把模块定时器留在下一个用例里就是脏计数
  useKpReviewStore.getState().dismissJob();
});

describe('三行骨架与第三行控件（F1・v6 按钮清单）', () => {
  it('第一行只有标题；第二行＝三框；第三行＝重新解析目录＋内容解析＋合并梳理＋读数＋刷新，解析钮不在第三行（W17）', async () => {
    wire();
    renderPage(1440);
    const titleRow = await screen.findByTestId('title-row');
    expect(titleRow.textContent).toBe('知识点梳理');
    expect(titleRow.querySelectorAll('button, .ant-select, input').length).toBe(0);
    const picker = screen.getByTestId('picker-row');
    expect(picker.querySelector('[data-testid="domain-picker"]')).toBeInTheDocument();
    expect(picker.querySelector('[data-testid="course-picker"]')).toBeInTheDocument();
    expect(picker.querySelector('[data-testid="book-picker"]')).toBeInTheDocument();

    const action = screen.getByTestId('action-row');
    // W17＝整本解析那枚钮从第三行撤下、挪进左栏目录下方
    expect(screen.queryByTestId('parse-all')).not.toBeInTheDocument();
    expect(action.querySelector('[data-testid="parse-outline"]')).toBeNull();
    expect(action.textContent).not.toContain('一键解析');
    const reparse = screen.getByTestId('reparse');
    expect(reparse).toBeInTheDocument();
    expect(reparse).toBeEnabled();
    // 词面（第五令）＝「重新解析目录」；data-testid 保持 reparse 不变
    expect(reparse.textContent).toBe('重新解析目录');
    expect(screen.queryByRole('button', { name: '重新解析' })).not.toBeInTheDocument();
    // 第九令⑤＝内容解析接上 8902 的 stage:'content'：目录非空即亮（同一枚弹窗、换 stage）
    const content = screen.getByTestId('parse-content');
    expect(content).toBeEnabled();
    expect(content).toHaveAttribute('data-lit', 'true');
    // 第三行零常驻备注框、零范围读数（两者都搬进「重新解析目录」弹窗）
    expect(action.querySelector('[data-testid="review-note"]')).toBeNull();
    expect(action.querySelector('[data-testid="reparse-modal"]')).toBeNull();
    expect(screen.getByTestId('merge-button')).toBeDisabled();
    expect(screen.getByTestId('done-books').textContent).toBe('本课程梳理完成教材 0 本');
    const refresh = screen.getByRole('button', { name: /刷新/ });
    expect(action.contains(refresh)).toBe(true);
    expect(picker.contains(refresh)).toBe(false);
    // 视觉分行守护＝两枚行各占一行（antd Space 默认 inline-flex 会在宽视口黏成一行）
    expect(picker).toHaveStyle({ display: 'flex' });
    expect(action).toHaveStyle({ display: 'flex' });
    // 左侧目录栏底＝第五令撤下的「编辑」入口钮：初始条件下没有编辑钮可点
    expect(screen.queryByTestId('edit-toggle')).not.toBeInTheDocument();
    expect(document.querySelectorAll('[data-testid^="editor-"]')).toHaveLength(0);
    // 不点击＝零写入
    expect(writeCalls()).toEqual([]);
  });

  it('解析目录＝只在目录零行时出现在左栏；目录生成后撤下、只留第三行「重新解析目录」（2026-11-06 用户令）', async () => {
    const hub: Hub = { nodes: [], progress: [PROGRESS_OK] };
    wire(hub);
    renderPage(1440);
    const pane = await screen.findByTestId('outline-pane');
    await screen.findByTestId('outline-empty');
    const parse = screen.getByTestId('parse-outline');
    expect(parse.textContent).toBe('解析目录');
    expect(pane.contains(parse)).toBe(true);
    expect(screen.queryByRole('button', { name: '一键解析' })).not.toBeInTheDocument();
    // 生成目录之前＝第三行「重新解析目录」置灰（没有目录行就没有可选的区间）
    expect(screen.getByTestId('reparse')).toHaveAttribute('data-lit', 'false');
    fireEvent.click(parse);
    await waitFor(() => expect(jobBodies).toEqual([{ book_id: 'b07', stage: 'outline' }]));
    // 批次收口后工作区回读到目录行：左栏那枚撤下，第三行「重新解析目录」亮起
    hub.nodes = kpNodes();
    await poll();
    await waitFor(() => expect(screen.queryByTestId('parse-outline')).not.toBeInTheDocument());
    expect(screen.getByTestId('reparse')).toHaveAttribute('data-lit', 'true');
    expect(screen.getByTestId('reparse')).toBeEnabled();
  });

  it('目录零行＝左栏「解析目录」亮、第三行「重新解析目录」与「内容解析」灰（灰掉的点了不出弹窗、不出网）', async () => {
    wire({ nodes: [] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    expect(screen.getByTestId('parse-outline')).toHaveAttribute('data-lit', 'true');
    expect(screen.getByTestId('reparse')).toHaveAttribute('data-lit', 'false');
    expect(screen.getByTestId('parse-content')).toHaveAttribute('data-lit', 'false');
    expect(screen.getByTestId('parse-content')).toBeDisabled();
    fireEvent.click(screen.getByTestId('reparse'));
    fireEvent.click(screen.getByTestId('parse-content'));
    expect(screen.queryByTestId('reparse-modal')).not.toBeInTheDocument();
    expect(writeCalls()).toEqual([]);
  });

  it('目录非空＝左栏「解析目录」撤下，只留第三行「重新解析目录」（亮）', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    expect(screen.queryByTestId('parse-outline')).not.toBeInTheDocument();
    expect(screen.getByTestId('reparse')).toHaveAttribute('data-lit', 'true');
    expect(screen.getByTestId('reparse')).toBeEnabled();
  });

  it('弹窗＝按下「重新解析目录」才出，里面才是起止两枚下拉与备注；出弹窗本身零写入', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    const modal = await screen.findByTestId('reparse-modal');
    expect(modal.querySelector('[data-testid="reparse-start"]')).toBeInTheDocument();
    expect(modal.querySelector('[data-testid="reparse-end"]')).toBeInTheDocument();
    expect(modal.querySelector('[data-testid="reparse-note"]')).toBeInTheDocument();
    expect(modal.querySelector('[data-testid="reparse-target"]')).toBeNull();
    // 弹窗标题同改词面（第五令：两处同改）
    expect(screen.getByText('重新解析目录', { selector: '.ant-modal-title' })).toBeInTheDocument();
    expect(writeCalls()).toEqual([]);
  });

  it('弹窗没选全起止两行就提交＝一枚「不能解析」弹窗、零 POST，弹窗不关（不替你猜整本）', async () => {
    const error = vi.spyOn(message, 'error');
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(error).toHaveBeenCalledWith('不能解析：还没有选全重新解析的起止两行。'));
    // 第七令＝界面不常驻拒绝条：原因只走弹窗那一句
    expect(screen.queryByTestId('job-error')).not.toBeInTheDocument();
    expect(jobBodies).toEqual([]);
    expect(screen.getByTestId('reparse-modal')).toBeInTheDocument();
  });

  it('队头在队尾之后＝一枚「不能解析」弹窗、零 POST（屏侧不替你换序）', async () => {
    const error = vi.spyOn(message, 'error');
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    await pickReparseStart('第2章 数列极限');
    await pickReparseEnd('实数的有序性');
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(expect.stringContaining('倒挂')));
    expect(jobBodies).toEqual([]);
    expect(writeCalls()).toEqual([]);
    expect(screen.getByTestId('reparse-modal')).toBeInTheDocument();
  });

  it('教材入选项一律＝解析已完成：部分生效的书不出现在候选里（用户补充令）', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    const options = await waitFor(() => {
      const labels = [...document.querySelectorAll('.ant-select-item-option-content')]
        .map((el) => el.textContent ?? '');
      expect(labels.length).toBeGreaterThan(0);
      return labels;
    });
    expect(options.some((label) => label.includes('数学分析（上）'))).toBe(true);
    expect(options.some((label) => label.includes('数学分析（下）'))).toBe(false);
    expect(useKpReviewStore.getState().bookId).toBe('b07');
  });

  it('选书行状态只按颜色承载：有在册行＝金边金字；下拉内与选中后同一枚节点同色（用户 2026-11-06 裁）', async () => {
    wire({ stage: STAGE_OPEN });
    renderPage(1440);
    const selected = await screen.findByTestId('book-stage-b07');
    expect(selected).toHaveAttribute('data-stage', 'curating');
    expect(selected).toHaveStyle({ color: 'rgb(250, 173, 20)', 'border-color': 'rgb(250, 173, 20)' });
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    await waitFor(() => expect(document.querySelectorAll('.ant-select-item-option-content').length).toBeGreaterThan(0));
    const inDropdown = screen.getAllByTestId('book-stage-b07');
    expect(inDropdown.length).toBeGreaterThanOrEqual(2);
    for (const node of inDropdown) expect(node).toHaveStyle({ color: 'rgb(250, 173, 20)' });
  });

  it('屏上零「未梳理／梳理中／已梳理」词条：状态只走颜色（用户裁「不得出现词条」）', async () => {
    wire({ nodes: kpNodesAllDone(), stage: STAGE_DONE });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    const text = document.body.textContent ?? '';
    for (const word of ['未梳理', '梳理中', '已梳理']) expect(text).not.toContain(word);
  });

  it('AF 回包 stage.done＝绿边绿字，读数跟着到 1 本', async () => {
    wire({ nodes: kpNodesAllDone(), stage: STAGE_DONE });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(screen.getByTestId('done-books').textContent).toBe('本课程梳理完成教材 1 本');
    expect(screen.getByTestId('merge-button').getAttribute('data-lit')).toBe('false');
    const selected = screen.getByTestId('book-stage-b07');
    expect(selected).toHaveAttribute('data-stage', 'done');
    expect(selected).toHaveStyle({ color: 'rgb(82, 196, 26)', 'border-color': 'rgb(82, 196, 26)' });
  });

  it('旧 AF（stage 缺席）即总结齐也不为绿：仍按梳理中呈现（弱口径不凑假绿）', async () => {
    wire({ nodes: kpNodesAllDone() });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(screen.getByTestId('done-books').textContent).toBe('本课程梳理完成教材 0 本');
    expect(screen.getByTestId('book-stage-b07')).toHaveAttribute('data-stage', 'curating');
  });

  it('机器梳理完成＝浅绿；单本够读数但不到阈值，合并钮仍灰', async () => {
    wire({ nodes: kpNodesAllDone(), stage: STAGE_MACHINE });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(screen.getByTestId('done-books').textContent).toBe('本课程梳理完成教材 1 本');
    expect(screen.getByTestId('merge-button')).toBeDisabled();
    const selected = screen.getByTestId('book-stage-b07');
    expect(selected).toHaveAttribute('data-stage', 'machine');
    expect(selected).toHaveStyle({ color: 'rgb(115, 209, 61)', 'border-color': 'rgb(115, 209, 61)' });
  });

  it('两本教材浅绿＋深绿＝合并钮点亮；开窗读课程骨架与标准本，关闭即撤，开窗不发写腿', async () => {
    wire({
      tree: exerciseTree(),
      nodes: kpNodesAllDone(),
      stageOf: { b07: STAGE_DONE, b05: STAGE_MACHINE },
    });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(screen.getByTestId('done-books').textContent).toBe('本课程梳理完成教材 2 本');
    const button = screen.getByTestId('merge-button');
    expect(button).not.toBeDisabled();
    expect(button.getAttribute('data-lit')).toBe('true');
    const writesBefore = writeCalls().length;
    fireEvent.click(button);
    const modal = await screen.findByTestId('merge-modal');
    expect(modal).toBeInTheDocument();
    expect((await screen.findByTestId('merge-summary')).textContent).toBe('现有 章 2／知识点 5');
    expect(screen.getByTestId('merge-standard')).toBeInTheDocument();
    expect(screen.getByTestId('merge-requirement')).toBeInTheDocument();
    expect(screen.getByTestId('merge-run')).not.toBeDisabled();
    // 主框先呈标准本目录（书目层读腿带 book=b07），浅色主题的层级星图落在白底蓝框里
    const panel = screen.getByTestId('merge-graph');
    expect(panel.getAttribute('data-view')).toBe('standard');
    const graph = await screen.findByLabelText('层级星图');
    expect(graph.getAttribute('data-theme')).toBe('light');
    expect(graph.textContent).toContain('第1章 实数');
    expect(calls).toContain(
      `GET ${API_BASE}/learn/courses/ma/knowledge-points?include_outline=true&book=b07`,
    );
    expect(writeCalls().length).toBe(writesBefore);
    fireEvent.click(screen.getByTestId('merge-close'));
    await waitFor(() => expect(screen.queryByTestId('merge-modal')).not.toBeInTheDocument());
  });

  it('按一次「开始合并」＝自动应用并只回一句回执（章／点三动作＋写前快照行数）', async () => {
    wire({
      tree: exerciseTree(),
      nodes: kpNodesAllDone(),
      stageOf: { b07: STAGE_DONE, b05: STAGE_MACHINE },
    });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    fireEvent.click(screen.getByTestId('merge-button'));
    await screen.findByTestId('merge-summary');
    fireEvent.click(screen.getByTestId('merge-run'));
    const receipt = await screen.findByTestId('merge-receipt');
    expect(receipt.textContent).toContain('知识点 新增 4／修改 1／并入 2');
    expect(receipt.textContent).toContain('写前快照 93 行已存');
    expect(calls).toContain(`POST ${API_BASE}/learn/courses/ma/merge/apply`);
    // 生成完即翻到结果面：主框改读课程层，图上有关系边故出图例
    await waitFor(() => expect(screen.getByTestId('merge-graph').getAttribute('data-view')).toBe('result'));
    expect(calls).toContain(`GET ${API_BASE}/learn/courses/ma/knowledge-points?include_outline=true`);
    const graph = await screen.findByLabelText('层级星图');
    expect(graph.textContent).toContain('实数系与完备性');
    expect(screen.getByTestId('merge-graph').textContent).toContain('实线＝先修');
  });

  it('人工要求随合并腿一同上送（可留空＝不发该键），空白串也不送', async () => {
    wire({
      tree: exerciseTree(),
      nodes: kpNodesAllDone(),
      stageOf: { b07: STAGE_DONE, b05: STAGE_MACHINE },
    });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    fireEvent.click(screen.getByTestId('merge-button'));
    await screen.findByTestId('merge-summary');
    // 先留空按一次：请求体不带 requirement
    fireEvent.click(screen.getByTestId('merge-run'));
    await screen.findByTestId('merge-receipt');
    const first = applyBodies[0];
    expect(first).toEqual({ standard_book_id: 'b07' });
    // 填一句再按一次：trim 后随请求上送
    fireEvent.change(screen.getByTestId('merge-requirement'), { target: { value: '  按数学对象归并 ' } });
    fireEvent.click(screen.getByTestId('merge-run'));
    await waitFor(() => expect(applyBodies).toHaveLength(2));
    expect(applyBodies[1]).toEqual({ standard_book_id: 'b07', requirement: '按数学对象归并' });
  });

  it('本课无入选项教材＝教材框出可见空态，两枚解析钮都不亮、点了不出弹窗也不出网', async () => {
    wire({
      tree: [{
        key: 'domain:math', type: 'domain', title: '数学', domainId: 'math',
        children: [{
          key: 'course:math:ma', type: 'course', title: '数学分析', courseId: 'ma', domainId: 'math',
          children: [{ key: 'book:b05', type: 'book', title: '数学分析（下）', book: bookMeta('b05', { pages_done: 300 }) }],
        }],
      }],
      nodes: [],
    });
    renderPage(1440);
    expect((await screen.findByTestId('book-empty-hint')).textContent).toBe('本课没有解析完成的书籍');
    expect(useKpReviewStore.getState().bookId).toBeNull();
    expect(screen.getByTestId('body-no-book')).toBeInTheDocument();
    expect(screen.getByTestId('parse-outline')).toHaveAttribute('data-lit', 'false');
    expect(screen.getByTestId('reparse')).toHaveAttribute('data-lit', 'false');
    fireEvent.click(screen.getByTestId('parse-outline'));
    fireEvent.click(screen.getByTestId('reparse'));
    expect(screen.queryByTestId('reparse-modal')).not.toBeInTheDocument();
    // 没有 book_id 就没有提交目标（这一句的可见拒绝归 store 用例，屏上灰到点不动是更前的那道闸）
    expect(jobBodies).toEqual([]);
    expect(writeCalls()).toEqual([]);
  });
});

describe('数据源换净（F6・唯一事实源）', () => {
  it('进场只走 af_kp 透传读腿：解析树＋完成态扫描＋本书工作区＋首行导读，learn／llm 一条都不发', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    await waitFor(() => expect(calls.filter((c) => c.includes('/kp/nodes/'))).toHaveLength(1));
    expect(learnLegs()).toEqual([]);
    expect(structuralReads()).toEqual([
      `GET ${API_BASE}/parsing/tree`,
      `GET ${API_BASE}/books/b07/kp`,
      `GET ${API_BASE}/books/b07/kp`,
      `GET ${API_BASE}/kp/nodes/afkp-c1/narrative`,
    ]);
    expect(writeCalls()).toEqual([]);
  });

  it('置灰清单不进 DOM：编辑态与非编辑态都没有 disabled-leg 控件，也没有未接入按钮', async () => {
    wire();
    const { container } = renderPage(1440);
    await focusRow('kp:afkp-c1');
    expect(container.querySelectorAll('[data-disabled-leg]')).toHaveLength(0);
    act(() => {
      useKpReviewStore.setState({ editMode: true });
    });
    await screen.findByTestId('editor-name');
    expect(container.querySelectorAll('[data-disabled-leg]')).toHaveLength(0);
    for (const item of DISABLED_LEGS) {
      expect(screen.queryByTestId(`disabled-leg-${item.leg}`), item.leg).not.toBeInTheDocument();
    }
    for (const label of ['读工作区', '确认', '撤回', '逐条点名', '导出对照', '保存导读', '登记知识点', '提交目录']) {
      expect(screen.queryByRole('button', { name: label }), label).toBeNull();
    }
  });

  it('详情栏零指导话术＝批次／端点／放行范围一类句子都不出现在屏上', async () => {
    wire();
    const { container } = renderPage(1440);
    await focusRow('kp:afkp-c1');
    act(() => {
      useKpReviewStore.setState({ editMode: true });
    });
    const text = container.textContent ?? '';
    for (const needle of ['批次 B', '批次 F', '在册', '放行范围', '须人工发令', '端点', 'T8', 'T9', 'T10',
      '写入这一动作即承载确认', '空目录是合法现状', '非权威完成位', '文档解析管理', '透传']) {
      expect(text, needle).not.toContain(needle);
    }
  });
});

describe('三栏栏序与 Splitter 边栏形态（承 v4／v5 裁，与换源无关）', () => {
  it('三栏 DOM 序＝目录 → 知识展示 → 知识点详情；目录与正文任何宽度都常驻', async () => {
    for (const width of [1440, 1200, 860]) {
      wire();
      const view = renderPage(width);
      const body = await screen.findByTestId('body-pane');
      const outline = screen.getByTestId('outline-pane');
      const detail = screen.getByTestId('detail-pane');
      expect(follows(outline, body)).toBe(true);
      expect(follows(body, detail)).toBe(true);
      expect(document.querySelector('.ant-drawer')).toBeNull();
      expect(screen.queryByRole('button', { name: /^打开/ })).not.toBeInTheDocument();
      view.unmount();
    }
  });

  it('三栏＝antd Splitter：三块面板＋两条 separator，自造拖柄与竖排窄条撤场', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(document.querySelector('.ant-splitter')).toBeTruthy();
    const panels = document.querySelectorAll('.ant-splitter-panel');
    expect(panels).toHaveLength(3);
    expect(panels[0].querySelector('[data-testid="outline-pane"]')).toBeTruthy();
    expect(panels[1].querySelector('[data-testid="body-pane"]')).toBeTruthy();
    expect(panels[2].querySelector('[data-testid="detail-pane"]')).toBeTruthy();
    const bars = Array.from(document.querySelectorAll('.ant-splitter-bar'));
    expect(bars).toHaveLength(2);
    expect(bars.every((bar) => bar.getAttribute('role') === 'separator')).toBe(true);
    expect(bars.every((bar) => bar.querySelector('.ant-splitter-bar-dragger') !== null)).toBe(true);
    expect(screen.queryByTestId('outline-resize')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-collapse')).not.toBeInTheDocument();
    expect(screen.getByTestId('outline-card').style.width).toBe('');
  });

  it('折叠箭头＝量出容器宽才挂载；点它详情栏收到零宽，目录与正文不动', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    const splitterEl = document.querySelector('.ant-splitter') as HTMLElement;
    Object.defineProperty(splitterEl, 'offsetWidth', { configurable: true, value: 1440 });
    _rs([{ target: splitterEl } as unknown as ResizeObserverEntry]);

    const foldOf = (barIndex: number) =>
      Array.from(document.querySelectorAll('.ant-splitter-bar')[barIndex].querySelectorAll('.ant-splitter-bar-collapse-bar'));
    await waitFor(() => expect(foldOf(1).length).toBeGreaterThan(0));
    expect(foldOf(0)).toHaveLength(0);
    expect(foldOf(1).every((el) => el.className.includes('collapse-bar-always-visible'))).toBe(true);

    fireEvent.click(foldOf(1)[0]);
    await waitFor(() =>
      expect(document.querySelectorAll('.ant-splitter-panel')[2].className).toContain('ant-splitter-panel-hidden'));
    const panels = document.querySelectorAll('.ant-splitter-panel');
    expect(panels[0].className).not.toContain('ant-splitter-panel-hidden');
    expect(panels[1].className).not.toContain('ant-splitter-panel-hidden');
    expect(screen.getByTestId('detail-card')).toBeInTheDocument();
  });

  it('窄容器＝三栏按 340｜420｜360 的比例一起缩，正文栏不被挤成缝', async () => {
    wire();
    renderPage(1050);
    await screen.findByTestId('outline-pane');
    const splitterEl = document.querySelector('.ant-splitter') as HTMLElement;
    Object.defineProperty(splitterEl, 'offsetWidth', { configurable: true, value: 811 });
    _rs([{ target: splitterEl } as unknown as ResizeObserverEntry]);
    const basisPx = (index: number) =>
      parseFloat((document.querySelectorAll('.ant-splitter-panel')[index] as HTMLElement).style.flexBasis);
    await waitFor(() => expect(basisPx(1)).toBeGreaterThan(0));
    expect(basisPx(0)).toBeGreaterThanOrEqual(200);
    expect(basisPx(1)).toBeGreaterThanOrEqual(240);
    expect(basisPx(2)).toBeGreaterThanOrEqual(260);
    expect(basisPx(1)).toBeGreaterThan(basisPx(0));
  });
});

describe('左栏目录（纯净态・行瘦身）', () => {
  it('目录行＝缩进＋名称：页区间、点计数与状态 Tag 一律不在行内；rejected 行不出现', async () => {
    wire();
    renderPage(1440);
    const rows = await screen.findAllByTestId(/outline-row-/);
    expect(rows.map((row) => row.getAttribute('data-key')))
      .toEqual(['kp:afkp-c1', 'kp:afkp-c1s1', 'kp:afkp-c1s2', 'kp:afkp-c2']);
    expect(rows[0].getAttribute('data-depth')).toBe('1');
    expect((await screen.findByTestId('outline-name-kp:afkp-c1')).textContent).toBe('第1章 实数');
    expect(rows[1].getAttribute('data-depth')).toBe('2');
    expect(screen.getByTestId('outline-name-kp:afkp-c1s1').textContent).toBe('实数的有序性');
    expect(rows.every((row) => row.querySelectorAll('.ant-tag').length === 0)).toBe(true);
    expect(rows.map((row) => row.textContent).join('')).not.toMatch(/5–20|2 点|缺起止页/);
    expect(screen.queryByTestId('outline-row-kp:afkp-c9')).not.toBeInTheDocument();
  });

  it('中栏未选中目录行＝默认第 1 页（封面）：标题与读数都出真实内容', async () => {
    wire();
    renderPage(1440);
    expect((await screen.findByTestId('body-title')).textContent).toContain('第 1 页（封面）');
    expect(screen.getByTestId('section-stats').textContent).toBe(`1 页 · 3 块 · ${charsOfRange(1, 1)} 字`);
    expect(calls.some((c) => /\/pages\/1$/.test(c))).toBe(true);
    expect(writeCalls()).toEqual([]);
  });

  it('书名带卷册尾缀：书籍框显示「书名＋尾缀」，中栏标题＝书名（含尾缀）・知识点名', async () => {
    const tree: ParsingTreeNode[] = [{
      key: 'domain:math', type: 'domain', title: '数学', domainId: 'math',
      children: [{
        key: 'course:math:ma', type: 'course', title: '数学分析', courseId: 'ma', domainId: 'math',
        children: [
          { key: 'book:b07', type: 'book', title: '数学分析', book: bookMeta('b07', { title: '数学分析', part: '上册' }) },
        ],
      }],
    }];
    wire({ tree });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    const option = await waitFor(() => {
      const el = [...document.querySelectorAll('.ant-select-item-option-content')]
        .find((node) => (node.textContent ?? '').includes('数学分析'));
      expect(el).toBeDefined();
      return el as HTMLElement;
    });
    expect(option.textContent).toContain('数学分析 上册');

    // 未选中目录行＝封面也带书名；选中＝书名（含尾缀）・知识点名
    expect((await screen.findByTestId('body-title')).textContent).toBe('数学分析 上册・第 1 页（封面）');
    await focusRow('kp:afkp-c1');
    expect((await screen.findByTestId('body-title')).textContent).toBe('数学分析 上册・第1章 实数');
    expect(writeCalls()).toEqual([]);
  });

  it('非编辑模式＝纯净目录：不渲染任何编辑控件，且屏上没有编辑入口钮（第五令）', async () => {
    wire();
    const { container } = renderPage(1440);
    await focusRow('kp:afkp-c1');
    expect(container.querySelectorAll('[data-testid^="editor-"]')).toHaveLength(0);
    expect(screen.queryByTestId('footer-add-root')).not.toBeInTheDocument();
    // 第五令撤下的栏底「编辑」入口钮：初始条件下没有编辑钮可点，目录只由「一键解析」生成
    expect(screen.queryByTestId('edit-toggle')).not.toBeInTheDocument();
    expect((await screen.findByTestId('outline-row-kp:afkp-c1')).querySelector('input')).toBeNull();
  });

  it('编辑态（store 置位・屏上不可达）才出四操作控件；「提交目录」界面位仍撤出，复位即回到纯净目录', async () => {
    wire();
    const { container } = renderPage(1440);
    await enterEditMode('kp:afkp-c1');
    expect(screen.getByTestId('editor-name')).toBeInTheDocument();
    expect(screen.getByTestId('footer-add-root')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '提交目录' })).not.toBeInTheDocument();
    expect(container.querySelector('[data-testid="disabled-leg-outline.submit"]')).toBeNull();
    act(() => {
      useKpReviewStore.setState({ editMode: false });
    });
    await waitFor(() => expect(screen.queryByTestId('editor-name')).not.toBeInTheDocument());
  });

  it('零目录行＝显式合法空态：一句读数、不报错、不白屏', async () => {
    wire({ nodes: [] });
    renderPage(1440);
    expect((await screen.findByTestId('outline-empty')).textContent).toBe('这本书还没有目录行');
    expect(screen.queryByText(/不可达/)).not.toBeInTheDocument();
    expect(screen.getByTestId('body-pane')).toBeInTheDocument();
  });

  it('屏上目录套版式面同一枚清洗（丙案・先展示净，零写库）：剥引导点与残留页码、黏行铺成多行', async () => {
    const base = kpNodes();
    const rename = (id: string, name: string) => base.map((row) => (row.node_id === id ? { ...row, name } : row));
    wire({
      nodes: rename('afkp-c1', '第1章 实数系和复数系……1')
        .map((row) => (row.node_id === 'afkp-c1s1' ? { ...row, name: '第4章 连续性 …… 73函数的极限 …… 73' } : row))
        .map((row) => (row.node_id === 'afkp-c1s2' ? { ...row, name: '第11章 $\\mathscr{L}^2$ 类的函数 …… 296' } : row)),
    });
    renderPage(1440);
    await screen.findAllByTestId(/outline-row-/);

    const entriesOf = (key: string) =>
      Array.from(screen.getByTestId(`outline-row-${key}`).querySelectorAll('[data-outline-entry]'));
    expect(entriesOf('kp:afkp-c1').map((el) => el.textContent)).toEqual(['第1章 实数系和复数系']);
    expect(entriesOf('kp:afkp-c1s1').map((el) => el.textContent)).toEqual(['第4章 连续性', '函数的极限']);
    expect(entriesOf('kp:afkp-c1s2')[0].querySelector('.katex')).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/[…·•]{2,}/);
    expect(document.body.textContent).not.toContain('$\\mathscr{L}^2$');

    // 拆出来的两行都指向同一条库里行：点第二行选中的仍是这一行，中栏正文与标题也跟着它
    fireEvent.click(entriesOf('kp:afkp-c1s1')[1]);
    await screen.findByTestId('section-stats');
    expect(screen.getByTestId('outline-row-kp:afkp-c1s1').style.borderLeft).not.toContain('transparent');
    expect((await screen.findByTestId('body-title')).textContent).toBe('数学分析（上）・第4章 连续性');
    expect(writeCalls()).toEqual([]);
  });

  it('编辑态的目录行回到库里原样名（清洗只治屏上展示，不改写数据）', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1s1'
      ? { ...row, name: '第4章 连续性 …… 73函数的极限 …… 73' } : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    act(() => {
      useKpReviewStore.setState({ editMode: true });
    });
    const raw = '第4章 连续性 …… 73函数的极限 …… 73';
    expect((await screen.findByTestId('outline-name-kp:afkp-c1s1')).textContent).toBe(raw);
    expect(screen.getByTestId('editor-name')).toHaveValue(raw);
  });
});

describe('目录四操作与越界三形（缓冲只在本地・PUT 零出网）', () => {
  it('四操作即时生效且只写本地缓冲：一条 PUT／POST 都不发', async () => {
    wire();
    renderPage(1440);
    await enterEditMode('kp:afkp-c2');

    fireEvent.change(screen.getByTestId('editor-name'), { target: { value: '第2章 数列的极限' } });
    fireEvent.blur(screen.getByTestId('editor-name'));
    expect((await screen.findByTestId('outline-row-kp:afkp-c2')).textContent).toContain('数列的极限');
    expect(rowNode('kp:afkp-c2')?.dirty).toBe(true);

    fireEvent.change(screen.getByTestId('editor-end'), { target: { value: '39' } });
    fireEvent.blur(screen.getByTestId('editor-end'));
    await waitFor(() => expect(rowNode('kp:afkp-c2')).toMatchObject({ pageStart: 21, pageEnd: 39 }));

    await focusRow('kp:afkp-c1s1');
    fireEvent.click(screen.getByTestId('editor-down'));
    await waitFor(() => expect(rowOrder())
      .toEqual(['kp:afkp-c1', 'kp:afkp-c1s2', 'kp:afkp-c1s1', 'kp:afkp-c2']));

    await focusRow('kp:afkp-c1s2');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '改挂父级' }));
    fireEvent.click(await screen.findByTitle('第2章 数列的极限'));
    await waitFor(() => expect(rowNode('kp:afkp-c1s2')?.parentKey).toBe('kp:afkp-c2'));

    expect(writeCalls()).toEqual([]);
  });

  it('越界三形各出可见拒绝且缓冲不落（三级／页区间倒挂／同父重名）', async () => {
    wire();
    renderPage(1440);
    await enterEditMode('kp:afkp-c1');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '改挂父级' }));
    fireEvent.click(await screen.findByTitle('第2章 数列极限'));
    expect(await screen.findByTestId('draft-error')).toHaveTextContent('最深两级');
    expect(rowNode('kp:afkp-c1')?.parentKey).toBeNull();

    fireEvent.change(screen.getByTestId('editor-end'), { target: { value: '4' } });
    fireEvent.blur(screen.getByTestId('editor-end'));
    expect(await screen.findByTestId('draft-error')).toHaveTextContent('页范围非法');
    expect(rowNode('kp:afkp-c1')).toMatchObject({ pageStart: 5, pageEnd: 20 });

    await focusRow('kp:afkp-c2');
    fireEvent.change(screen.getByTestId('editor-name'), { target: { value: '第1章 实数' } });
    fireEvent.blur(screen.getByTestId('editor-name'));
    expect(await screen.findByTestId('draft-error')).toHaveTextContent('重名');
    expect(screen.getByTestId('outline-row-kp:afkp-c2').textContent).toContain('第2章 数列极限');
    expect(writeCalls()).toEqual([]);
  });

  it('新增子节进缓冲（继承父级页窗），删除带子目录的章时可见拒绝', async () => {
    wire();
    renderPage(1440);
    await enterEditMode('kp:afkp-c1');
    fireEvent.click(screen.getByTestId('editor-add-child'));
    expect(await screen.findByTestId('outline-row-local:1')).toBeInTheDocument();
    expect(rowOrder()).toHaveLength(5);
    expect(screen.getByTestId('outline-row-local:1').getAttribute('data-depth')).toBe('2');
    expect(screen.getByTestId('outline-name-local:1').textContent).toBe('未命名目录 1');
    expect(rowNode('local:1')).toMatchObject({ pageStart: 5, pageEnd: 20, origin: 'local' });

    await focusRow('kp:afkp-c1');
    fireEvent.click(screen.getByTestId('editor-remove'));
    expect(await screen.findByTestId('draft-error')).toHaveTextContent('还有子目录');
    expect(writeCalls()).toEqual([]);
  });
});

describe('中栏拼节（anchors 派生的页区间）', () => {
  it('按 8 页／批拼节，块数与字符数与逐页直读对账相等；读完后续取置灰', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    expect(screen.getByTestId('section-stats').textContent).toBe(
      `${PAGE_BATCH} 页 · ${PAGE_BATCH * 3} 块 · ${charsOfRange(5, 5 + PAGE_BATCH - 1)} 字`,
    );
    expect(screen.getByTestId('load-more')).toBeEnabled();
    fireEvent.click(screen.getByTestId('load-more'));
    await waitFor(() => expect(screen.getByTestId('section-stats').textContent).toContain('16 页 · 48 块'));
    await waitFor(() => expect(screen.getByTestId('load-more')).toBeDisabled());
  });

  it('渲染走 BlockList 的版式分支（不自造段落流），块文本一条不丢', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s2');
    expect((await screen.findAllByTestId('layout-flow')).length).toBeGreaterThan(0);
    expect(screen.getByText('第 13 页正文，含确界原理的叙述。')).toBeInTheDocument();
    expect(screen.getByText('第 20 页正文，含确界原理的叙述。')).toBeInTheDocument();
  });

  it('眉脚默认隐藏（W24）：解析屏存了 showFurniture=true 也不带到梳理屏，中栏只出正文', async () => {
    localStorage.setItem('qed.parsing.typography', JSON.stringify({ bodyFont: 'SimSun', bodyLevel: 0, showFurniture: true }));
    try {
      wire({
        pageBlocks: (page) => [
          { type: 'header', bbox: [10, 2, 300, 10], text: `第 ${page} 页眉线` },
          { type: 'paragraph', bbox: [10, 30, 300, 120], text: `第 ${page} 页正文，含确界原理的叙述。` },
          { type: 'footer', bbox: [10, 200, 300, 210], text: `第 ${page} 页脚线` },
          { type: 'page_number', bbox: [160, 212, 180, 220], text: `— ${page} —` },
        ],
      });
      renderPage(1440);
      await focusRow('kp:afkp-c1');
      const body = screen.getByTestId('body-pane');
      expect(body.textContent).toContain('第 5 页正文，含确界原理的叙述。');
      expect(body.textContent).not.toContain('页眉线');
      expect(body.textContent).not.toContain('页脚线');
      expect(body.textContent).not.toContain('— 5 —');
    } finally {
      localStorage.removeItem('qed.parsing.typography');
    }
  });

  it('起点块号之前的块不进中栏（W19②・第八令「把之前内容也写进来」的屏侧半边）：起点页切块、后续页整页', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1s1'
      ? { ...row, anchors: [{ kind: 'page', ref_id: 'b07', page: 6, block_indexes: [1] }, { kind: 'page', ref_id: 'b07', page: 12, block_indexes: [4] }] }
      : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(screen.queryAllByText(/第 6 页标题/)).toHaveLength(0);
    expect(screen.getAllByText(/第 6 页正文/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/第 7 页标题/).length).toBeGreaterThan(0);
    // 中栏读数随切后的块数（每页夹具三块・起点页少一块），不报未切的假数
    const stats = screen.getByTestId('section-stats').textContent ?? '';
    const pagesShown = Number(/(\d+) 页/.exec(stats)?.[1] ?? -1);
    const blocksShown = Number(/(\d+) 块/.exec(stats)?.[1] ?? -1);
    expect(pagesShown).toBeGreaterThan(0);
    expect(blocksShown).toBe(pagesShown * 3 - 1);
  });

  it('起点块号＝0 与没有块号都从整页起（夹具那枚 [0] 不是「缺块号」），零行内状态标', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(screen.getAllByText(/第 6 页标题/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/第 6 页正文/).length).toBeGreaterThan(0);
  });

  it('起点块号超出这一页的块数＝回落整页，不把正文清成空屏', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1s1'
      ? { ...row, anchors: [{ kind: 'page', ref_id: 'b07', page: 6, block_indexes: [99] }, { kind: 'page', ref_id: 'b07', page: 12, block_indexes: [4] }] }
      : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(screen.getAllByText(/第 6 页标题/).length).toBeGreaterThan(0);
    const stats = screen.getByTestId('section-stats').textContent ?? '';
    const pagesShown = Number(/(\d+) 页/.exec(stats)?.[1] ?? -1);
    expect(Number(/(\d+) 块/.exec(stats)?.[1] ?? -1)).toBe(pagesShown * 3);
  });

  it('同页两点按派生块段分读（`KA-67`）：上一点止于下一点标题块之前、下一点从自己标题块起，读数各算各的', async () => {
    const page6: Block[] = [
      { type: 'heading', bbox: [10, 10, 300, 24], text: '6.1 有序性', level: 2 },
      { type: 'paragraph', bbox: [10, 30, 300, 120], text: '有序性的正文' },
      { type: 'heading', bbox: [10, 130, 300, 150], text: '6.2 完备性', level: 2 },
      { type: 'paragraph', bbox: [10, 160, 300, 220], text: '完备性的正文' },
      { type: 'formula', bbox: [10, 230, 300, 250], latex: 'a\\le b' },
    ];
    wire({
      nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1s1'
        ? { ...row, page_start: 6, page_end: 6, start_block: 0, end_block: 1 }
        : row.node_id === 'afkp-c1s2'
          ? { ...row, page_start: 6, page_end: 6, start_block: 2, end_block: 4 }
          : row)),
      pageBlocks: (page) => (page === 6 ? page6 : blocksOfPage(page)),
    });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(await screen.findByText('有序性的正文')).toBeInTheDocument();
    expect(screen.queryByText('6.2 完备性')).not.toBeInTheDocument();
    expect(screen.queryByText('完备性的正文')).not.toBeInTheDocument();
    expect(screen.getByTestId('section-stats').textContent).toContain('2 块');
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1s2'));
    await waitFor(() => expect(screen.getByTestId('section-stats').textContent).toContain('3 块'));
    expect(screen.getByText('完备性的正文')).toBeInTheDocument();
    expect(screen.queryByText('有序性的正文')).not.toBeInTheDocument();
    expect(screen.queryByText('6.1 有序性')).not.toBeInTheDocument();
  });

  it('选中块只出高亮不静默吞点击，也不发任何写请求', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    const flow = (await screen.findAllByTestId('layout-flow'))[0];
    const block = (flow.querySelectorAll('[data-block-role]') as NodeListOf<HTMLElement>).item(1) as HTMLElement;
    expect(block.textContent).toContain('第 6 页正文');
    expect(block.style.backgroundColor).toBe('transparent');
    fireEvent.click(block);
    await waitFor(() => expect(block.style.backgroundColor).toBe('rgb(230, 244, 255)'));
    expect(writeCalls()).toEqual([]);
  });

  it('没有锚页的目录行＝一句「发生了什么」，正文栏不报错、行内不打状态标', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c2' ? { ...row, anchors: [] } : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c2'));
    expect(await screen.findByTestId('body-no-range')).toHaveTextContent('这一节还没有页区间');
    expect(screen.getByTestId('body-no-range').textContent).not.toContain('编辑');
    expect(screen.getByTestId('outline-row-kp:afkp-c2').textContent).toBe('第2章 数列极限');
  });
});

describe('右栏＝四值类型与三型详情面（W27：章写总结与导读・点读章并写自家总结・习题其他只标注）', () => {
  it('章节型＝名称／「章节」标／可改总结＋「生成本章总结」／导读＋「生成本章学习导读」／保存并确认／页脚两钮；「本章知识点」与两枚「一键」整块撤出', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    expect((await screen.findByTestId('detail-name')).textContent).toBe('第1章 实数');
    expect(screen.getByTestId('detail-kind').textContent).toBe('章节');
    expect(screen.getByTestId('detail-summary')).toHaveValue('');
    expect(screen.getByTestId('detail-save-confirm')).toHaveTextContent('保存并确认');
    expect(screen.getByTestId('detail-save-confirm')).toBeDisabled();
    expect((await screen.findByTestId('detail-narrative')).textContent).toContain('afkp-c1 的导读正文');
    // 章不列所属章节；「所属页（PDF 页序）」整条撤出（2026-11-05 用户令）
    expect(screen.queryByTestId('detail-chapter')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-anchor')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-page')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-page-save')).not.toBeInTheDocument();
    // 总结与导读先行：人工作业那一行在两者之后
    const summaryBlock = screen.getByTestId('detail-summary');
    const confirmRow = screen.getByTestId('detail-confirm');
    expect(summaryBlock.compareDocumentPosition(confirmRow) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // 单钮（2026-11-05 用户令）：章有导读正文＝已有内容，按钮读「重新生成」；导读不再有独立生成钮
    expect(screen.getByTestId('detail-regenerate')).toHaveTextContent('重新生成');
    expect(screen.queryByTestId('detail-narrative-generate')).not.toBeInTheDocument();
    expect(screen.getByTestId('detail-prev')).toBeEnabled();
    expect(screen.getByTestId('detail-next')).toBeEnabled();
    // 第四批的「本章知识点」列表与两枚「一键」置灰钮按令撤出（撤整块＝不再铺任何点行）
    expect(screen.queryByTestId('chapter-points')).not.toBeInTheDocument();
    expect(screen.queryAllByTestId(/point-row-/)).toHaveLength(0);
    expect(screen.queryByTestId('detail-generate-summary')).not.toBeInTheDocument();
  });

  it('旁路面一律不在 DOM＝未归档池、「另有 N 条」、直登记表单、rejected 目录行', async () => {
    wire();
    const { container } = renderPage(1440);
    await focusRow('kp:afkp-c1');
    await screen.findByTestId('detail-name');
    for (const testid of ['pool-group', 'points-outside', 'register-form', 'register-name']) {
      expect(container.querySelector(`[data-testid="${testid}"]`), testid).toBeNull();
    }
    expect(screen.queryByTestId('point-row-afkp-p3')).not.toBeInTheDocument();
    expect(screen.queryByTestId('outline-row-kp:afkp-c9')).not.toBeInTheDocument();
  });

  it('导读缺文件＝exists:false 出可见空态（上游判 200 不是 404，屏侧不当「正文空着」）', async () => {
    wire({ missingNarrative: true });
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    expect(screen.queryByTestId('detail-narrative')).not.toBeInTheDocument();
    expect((await screen.findByTestId('detail-narrative-empty')).textContent).toContain('还没有导读正文');
  });

  it('同级行页序＝章只与章互跳（第1章→第2章），目录选中线与正文同步，越界出可见拒绝不静默', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    fireEvent.click(screen.getByTestId('detail-next'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('第2章 数列极限'));
    expect(screen.getByTestId('detail-kind').textContent).toBe('章节');
    // 上一个／下一个走三栏共用游标：目录选中线、正文标题随详情同点移动
    await waitFor(() => expect(screen.getByTestId('body-title').textContent).toBe('数学分析（上）・第2章 数列极限'));
    expect(screen.getByTestId('outline-row-kp:afkp-c2').style.borderLeft).not.toContain('transparent');
    expect(screen.getByTestId('outline-row-kp:afkp-c1').style.borderLeft).toContain('transparent');
    fireEvent.click(screen.getByTestId('detail-next'));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('最后一条');
    expect(screen.getByTestId('detail-name').textContent).toBe('第2章 数列极限');
    expect(screen.getByTestId('body-title').textContent).toBe('数学分析（上）・第2章 数列极限');
    fireEvent.click(screen.getByTestId('detail-prev'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('第1章 实数'));
    await waitFor(() => expect(screen.getByTestId('body-title').textContent).toBe('数学分析（上）・第1章 实数'));
    expect(screen.getByTestId('outline-row-kp:afkp-c1').style.borderLeft).not.toContain('transparent');
    fireEvent.click(screen.getByTestId('detail-prev'));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('第一条');
    expect(screen.getByTestId('detail-name').textContent).toBe('第1章 实数');
    expect(writeCalls()).toEqual([]);
  });

  it('知识点型＝读所属章的总结与导读（只读）＋本点总结可改＋「重新生成总结」', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1' ? { ...row, summary: '实数章的总结。' } : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect((await screen.findByTestId('detail-kind')).textContent).toBe('知识点');
    expect(screen.getByTestId('detail-name').textContent).toBe('实数的有序性');
    // 所属章节＝最近一级章行；章总结原样只读呈现，归属行不给任何输入控件
    expect(screen.getByTestId('detail-chapter').textContent).toContain('第1章 实数');
    expect(screen.getByTestId('detail-chapter-summary').textContent).toBe('实数章的总结。');
    expect(screen.getByTestId('detail-chapter').querySelectorAll('textarea, input, button')).toHaveLength(0);
    // 导读＝所属章的正文；本点自己没有导读文件，一条点级读腿都不发
    expect((await screen.findByTestId('detail-narrative')).textContent).toContain('afkp-c1 的导读正文');
    expect(calls.some((c) => c.includes('/afkp-c1s1/narrative'))).toBe(false);
    // 本点总结可改、可重生成；导读生成钮只在章节出现
    expect(screen.getByTestId('detail-summary')).toHaveValue('');
    // 点自己没有成品（章导读是上级的）＝按钮读「一键生成」；导读生成钮只在章节出现
    expect(screen.getByTestId('detail-regenerate')).toHaveTextContent('一键生成');
    expect(screen.queryByTestId('detail-narrative-generate')).not.toBeInTheDocument();
    expect(screen.getByTestId('detail-save-confirm')).toBeDisabled();
  });

  it('章总结空位＝空态话术（不把空串当总结）', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    await waitFor(() => expect(screen.getByTestId('detail-kind').textContent).toBe('知识点'));
    expect(screen.getByTestId('detail-chapter-summary').textContent).toContain('还没有总结');
  });

  it('同级行页序＝点只与同父的点互跳（有序性→完备性），跨不进章也不进遗留点行', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    fireEvent.click(screen.getByTestId('detail-next'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('实数的完备性'));
    await waitFor(() => expect(screen.getByTestId('body-title').textContent).toBe('数学分析（上）・实数的完备性'));
    expect(screen.getByTestId('outline-row-kp:afkp-c1s2').style.borderLeft).not.toContain('transparent');
    fireEvent.click(screen.getByTestId('detail-next'));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('最后一条');
    expect(screen.getByTestId('detail-name').textContent).toBe('实数的完备性');
    fireEvent.click(screen.getByTestId('detail-prev'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('实数的有序性'));
    await waitFor(() => expect(screen.getByTestId('body-title').textContent).toBe('数学分析（上）・实数的有序性'));
    fireEvent.click(screen.getByTestId('detail-prev'));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('第一条');
    expect(writeCalls()).toEqual([]);
  });

  it('保存并确认＝先 PATCH 总结再 POST 确认（两枚在册写腿），目录行原地出「已确认」', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    fireEvent.change(screen.getByTestId('detail-summary'), { target: { value: '实数系的完备性叙述。' } });
    await waitFor(() => expect(screen.getByTestId('detail-save-confirm')).toBeEnabled());
    fireEvent.click(screen.getByTestId('detail-save-confirm'));
    await waitFor(() => expect(writeCalls()).toEqual([
      `PATCH ${API_BASE}/kp/nodes/afkp-c1`,
      `POST ${API_BASE}/kp/nodes/afkp-c1/confirm`,
    ]));
    expect(patchBodies).toEqual([{ summary: '实数系的完备性叙述。', if_rev: 3 }]);
    expect(confirmBodies).toEqual([{ confirmed: true, if_rev: 4 }]);
    expect(await screen.findByTestId('notice')).toHaveTextContent('已保存并确认');
    // 读回＝工作区回显带上新值（完成态就地刷新靠这一条），确认位也随读回落地
    await waitFor(() => expect(screen.getByTestId('detail-summary')).toHaveValue('实数系的完备性叙述。'));
    expect(screen.getByTestId('detail-confirm-state')).toHaveTextContent('已确认');
    expect(screen.getByTestId('detail-save-confirm')).toHaveTextContent('保存修改');
    expect(learnLegs()).toEqual([]);
  });

  it('保存被拒＝409 的原文进界面，不改乐观序号也不静默回落（确认腿不发）', async () => {
    wire({ patch: { status: 409, detail: 'rev 冲突：当前 5，请求 3' } });
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    fireEvent.change(screen.getByTestId('detail-summary'), { target: { value: '改一笔。' } });
    fireEvent.click(screen.getByTestId('detail-save-confirm'));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('rev 冲突');
    expect(screen.getByTestId('detail-summary')).toHaveValue('改一笔。');
    expect(screen.getByTestId('detail-save-confirm')).toBeEnabled();
    expect(confirmBodies).toEqual([]);
    expect(writeCalls()).toEqual([`PATCH ${API_BASE}/kp/nodes/afkp-c1`]);
  });

  it('知识点「一键生成」＝先弹确认框：没有已成品时建议留空，提交后只发总结腿', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    fireEvent.click(screen.getByTestId('detail-regenerate'));
    expect(screen.getByTestId('revision-modal')).toBeInTheDocument();
    expect(screen.getByTestId('revision-note')).toHaveValue('');
    fireEvent.change(screen.getByTestId('revision-note'), { target: { value: '少用术语，多举一个例子' } });
    fireEvent.click(screen.getByTestId('revision-submit'));
    await waitFor(() => expect(regenerateBodies).toEqual([{ if_rev: 3, revision_note: '少用术语，多举一个例子' }]));
    expect(narrativeBodies).toEqual([]);
    expect(writeCalls()).toEqual([`POST ${API_BASE}/kp/nodes/afkp-c1s1/summary`]);
    expect(await screen.findByTestId('notice')).toHaveTextContent('已生成知识点总结');
    await waitFor(() => expect(screen.getByTestId('detail-summary')).toHaveValue('实数的有序性 重新生成的总结'));
    expect(screen.getByTestId('detail-save-confirm')).toBeEnabled();
    expect(patchBodies).toEqual([]);
    expect(learnLegs()).toEqual([]);
  });

  it('章节已有成品＝确认框默认「参照已有内容，做简化和通俗化处理」；取消＝零写入', async () => {
    wire({ nodes: kpNodes().map((row) => (row.node_id === 'afkp-c1' ? { ...row, summary: '旧的章总结' } : row)) });
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    await screen.findByTestId('detail-narrative');
    expect(screen.getByTestId('detail-regenerate')).toHaveTextContent('重新生成');
    fireEvent.click(screen.getByTestId('detail-regenerate'));
    expect(screen.getByTestId('revision-note')).toHaveValue(KP_REVISION_NOTE_DEFAULT);
    fireEvent.click(screen.getByTestId('revision-cancel'));
    expect(screen.queryByTestId('revision-modal')).not.toBeInTheDocument();
    expect(writeCalls()).toEqual([]);
  });

  it('章节「一键生成」＝总结腿后导读腿：同一句建议两腿同发，总结与导读同时回填', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    await screen.findByTestId('detail-narrative');
    fireEvent.click(screen.getByTestId('detail-regenerate'));
    expect(screen.getByTestId('revision-note')).toHaveValue(KP_REVISION_NOTE_DEFAULT);
    fireEvent.click(screen.getByTestId('revision-submit'));
    await waitFor(() => expect(regenerateBodies).toEqual([{ if_rev: 3, revision_note: KP_REVISION_NOTE_DEFAULT }]));
    await waitFor(() => expect(narrativeBodies).toEqual([{ if_rev: 4, revision_note: KP_REVISION_NOTE_DEFAULT }]));
    expect(writeCalls()).toEqual([
      `POST ${API_BASE}/kp/nodes/afkp-c1/summary`,
      `POST ${API_BASE}/kp/nodes/afkp-c1/narrative/generate`,
    ]);
    expect(await screen.findByTestId('notice')).toHaveTextContent('已生成本章总结与导读');
    await waitFor(() => expect(screen.getByTestId('detail-summary')).toHaveValue('第1章 实数 重新生成的总结'));
    await waitFor(() => expect(screen.getByTestId('detail-narrative').textContent).toContain('重新生成的导读'));
    expect(patchBodies).toEqual([]);
    expect(learnLegs()).toEqual([]);
  });

  it('导读腿失败＝总结已落地可见，错误点名「总结已生成；导读生成失败」', async () => {
    wire({ narrativeGenerate: { status: 502, detail: '模型调用失败：上游超时' } });
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    await screen.findByTestId('detail-narrative');
    fireEvent.click(screen.getByTestId('detail-regenerate'));
    fireEvent.click(screen.getByTestId('revision-submit'));
    await waitFor(() => expect(narrativeBodies).toHaveLength(1));
    expect(await screen.findByTestId('detail-error')).toHaveTextContent('总结已生成；导读生成失败');
    await waitFor(() => expect(screen.getByTestId('detail-summary')).toHaveValue('第1章 实数 重新生成的总结'));
  });

  it('习题／其他型＝只名称与类型标注，但页脚两钮照常可点：按同级行页序翻页、写面零出网（2026-11-06 用户令）', async () => {
    const nodes = kpNodes().map((row) => {
      if (row.node_id === 'afkp-c1s2') return { ...row, name: '习题 1.2', node_type: 'exercise' as const };
      if (row.node_id === 'afkp-c2') return { ...row, name: '参考书目', node_type: 'other' as const };
      return row;
    });
    wire({ nodes });
    renderPage(1440);

    await focusRow('kp:afkp-c1s2');
    expect((await screen.findByTestId('detail-kind')).textContent).toBe('习题');
    expect(screen.getByTestId('detail-name').textContent).toBe('习题 1.2');
    expect(screen.queryByTestId('detail-summary')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-regenerate')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-narrative')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-narrative-empty')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-save-confirm')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-withdraw')).not.toBeInTheDocument();
    expect(calls.some((c) => c.includes('/afkp-c1s2/narrative'))).toBe(false);

    // 习题行照书序可翻：上一个＝同父的上一节；翻页只动游标，不动梳理面
    expect(screen.getByTestId('detail-prev')).toBeEnabled();
    fireEvent.click(screen.getByTestId('detail-prev'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('实数的有序性'));
    expect(await screen.findByTestId('detail-summary')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c2'));
    await waitFor(() => expect(screen.getByTestId('detail-kind').textContent).toBe('其他'));
    expect(screen.getByTestId('detail-name').textContent).toBe('参考书目');
    expect(screen.queryByTestId('detail-summary')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-narrative')).not.toBeInTheDocument();
    expect(calls.some((c) => c.includes('/afkp-c2/narrative'))).toBe(false);

    // 其他型同样可翻：上一个＝同级页序的前一行（第1章）
    expect(screen.getByTestId('detail-prev')).toBeEnabled();
    fireEvent.click(screen.getByTestId('detail-prev'));
    await waitFor(() => expect(screen.getByTestId('detail-name').textContent).toBe('第1章 实数'));
    expect(await screen.findByTestId('detail-summary')).toBeInTheDocument();
    expect(writeCalls()).toEqual([]);
  });
});

describe('人工确认位（W8：与保存合成一枚动作；2026-11-05 令撤出「所属页」手工修锚）', () => {
  it('保存并确认＝先 PATCH 总结再 POST confirm 带新 rev，目录行出「已确认」徽章；撤销走同一条腿反向', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(await screen.findByTestId('detail-confirm-state')).toHaveTextContent('未确认');
    expect(screen.queryByTestId('outline-confirmed-kp:afkp-c1s1')).not.toBeInTheDocument();

    fireEvent.change(screen.getByTestId('detail-summary'), { target: { value: '实数的有序性：三歧性。' } });
    fireEvent.click(screen.getByTestId('detail-save-confirm'));
    await waitFor(() => expect(confirmBodies).toEqual([{ confirmed: true, if_rev: 4 }]));
    expect(patchBodies).toEqual([{ summary: '实数的有序性：三歧性。', if_rev: 3 }]);
    expect(writeCalls()).toEqual([
      `PATCH ${API_BASE}/kp/nodes/afkp-c1s1`,
      `POST ${API_BASE}/kp/nodes/afkp-c1s1/confirm`,
    ]);
    expect(await screen.findByTestId('outline-confirmed-kp:afkp-c1s1')).toHaveTextContent('已确认');
    await waitFor(() => expect(screen.getByTestId('detail-confirm-state')).toHaveTextContent('已确认'));
    expect(screen.getByTestId('detail-save-confirm')).toHaveTextContent('保存修改');
    expect(screen.getByTestId('detail-withdraw')).toBeEnabled();
    expect(screen.getByTestId('notice')).toHaveTextContent('已保存并确认');

    fireEvent.click(screen.getByTestId('detail-withdraw'));
    await waitFor(() => expect(confirmBodies[1]).toEqual({ confirmed: false, if_rev: 5 }));
    await waitFor(() => expect(screen.queryByTestId('outline-confirmed-kp:afkp-c1s1')).not.toBeInTheDocument());
    expect(screen.getByTestId('detail-confirm-state')).toHaveTextContent('未确认');
    expect(screen.getByTestId('notice')).toHaveTextContent('已撤回确认');
    expect(learnLegs()).toEqual([]);
  });

  it('已确认的行＝同一钮变「保存修改」：只走 PATCH，确认腿不再发', async () => {
    const nodes = kpNodes().map((row) => (
      row.node_id === 'afkp-c1s1' ? { ...row, confirmed: 1, rev: 5, summary: '旧总结。' } : row
    ));
    wire({ nodes });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    expect(await screen.findByTestId('detail-confirm-state')).toHaveTextContent('已确认');
    fireEvent.change(screen.getByTestId('detail-summary'), { target: { value: '新总结。' } });
    fireEvent.click(screen.getByTestId('detail-save-confirm'));
    await waitFor(() => expect(patchBodies).toEqual([{ summary: '新总结。', if_rev: 5 }]));
    expect(confirmBodies).toEqual([]);
    expect(writeCalls()).toEqual([`PATCH ${API_BASE}/kp/nodes/afkp-c1s1`]);
    expect(await screen.findByTestId('notice')).toHaveTextContent('已保存修改');
  });

  it('确认被拒（422 与 200 同形）＝总结已存，缺项逐条可见、当前 rev 随正文带回', async () => {
    wire({
      confirm: {
        status: 422,
        body: {
          node_id: 'afkp-c1s1', confirmed: 0, rev: 7,
          missing: ['anchors 为空：无锚的点一旦进主表就无人能复核', 'job_id 为空：该行没有取证版本'],
        },
      },
    });
    renderPage(1440);
    await focusRow('kp:afkp-c1s1');
    fireEvent.change(screen.getByTestId('detail-summary'), { target: { value: '实数的有序性：三歧性。' } });
    fireEvent.click(screen.getByTestId('detail-save-confirm'));
    const error = await screen.findByTestId('detail-error');
    expect(error).toHaveTextContent('总结已保存');
    expect(error).toHaveTextContent('anchors 为空');
    expect(error).toHaveTextContent('job_id 为空');
    expect(error.textContent).not.toContain('HTTP');
    expect(screen.getByTestId('detail-confirm-state')).toHaveTextContent('未确认');
    expect(screen.queryByTestId('outline-confirmed-kp:afkp-c1s1')).not.toBeInTheDocument();
    expect(writeCalls()).toEqual([
      `PATCH ${API_BASE}/kp/nodes/afkp-c1s1`,
      `POST ${API_BASE}/kp/nodes/afkp-c1s1/confirm`,
    ]);
  });

  it('所属页（PDF 页序）整条撤出：章与知识点两形都不再渲染补锚控件', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c1');
    await screen.findByTestId('detail-name');
    for (const testid of ['detail-anchor', 'detail-page', 'detail-page-save']) {
      expect(screen.queryByTestId(testid), testid).not.toBeInTheDocument();
    }
    await focusRow('kp:afkp-c1s1');
    await waitFor(() => expect(screen.getByTestId('detail-kind').textContent).toBe('知识点'));
    for (const testid of ['detail-anchor', 'detail-page', 'detail-page-save']) {
      expect(screen.queryByTestId(testid), testid).not.toBeInTheDocument();
    }
    expect(writeCalls()).toEqual([]);
  });

  it('习题／其他不出确认入口：两枚钮整块不渲染', async () => {
    const nodes = kpNodes().map((row) => (row.node_id === 'afkp-c1s2' ? { ...row, node_type: 'exercise' as const } : row));
    wire({ nodes });
    renderPage(1440);
    await focusRow('kp:afkp-c1s2');
    expect((await screen.findByTestId('detail-kind')).textContent).toBe('习题');
    expect(screen.queryByTestId('detail-confirm')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-save-confirm')).not.toBeInTheDocument();
    expect(screen.queryByTestId('detail-withdraw')).not.toBeInTheDocument();
  });
});

describe('解析目录／重新解析目录与批次反馈的弹窗出口（W17・W21・W16 形态）', () => {
  it('解析目录＝整本只目录批次：body 有 book_id＋stage（不发页区间、不发备注）・受理只出一句弹窗', async () => {
    const success = vi.spyOn(message, 'success');
    wire({ nodes: [] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await waitFor(() => expect(jobBodies).toEqual([{ book_id: 'b07', stage: 'outline' }]));
    await waitFor(() => expect(success).toHaveBeenCalledWith('已开始解析（批次 afkp-new）'));
    // 第七令＝批次号与五格计数不再进界面，只余一句灰字（REQ-169 W3 起挂在刷新钮处）
    expect(screen.queryByTestId('job-banner')).not.toBeInTheDocument();
    expect(screen.queryByTestId('job-dismiss')).not.toBeInTheDocument();
    expect(screen.queryByTestId('notice')).not.toBeInTheDocument();
    expect(screen.getByTestId('job-running').textContent).toBe('目录解析进行中');
    // 受理之后才轮询；用例里由 pollKpJobOnce 手动推进
    expect(calls.filter((c) => /\/kp-jobs\//.test(c))).toEqual([]);

    await poll();
    expect(screen.getByTestId('job-running').textContent).toBe('目录解析进行中');
    expect(document.body.textContent).not.toContain('draft 4');
  });

  it('弹窗里选的两枚行给区间（屏上选中行不算）・备注随这一枚上送・成功即关弹窗且只发一次 POST', async () => {
    wire();
    renderPage(1440);
    await focusRow('kp:afkp-c2');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    await pickReparseStart('实数的有序性');
    await pickReparseEnd('实数的完备性');
    fireEvent.change(screen.getByTestId('reparse-note'), { target: { value: '  第 3 节的页区间切错了  ' } });
    fireEvent.click(screen.getByTestId('reparse-submit'));
    // 区间＝弹窗里那两行（c1s1 起点 6 页 → c1s2 终点 20 页），不是屏上选中的 c2（21–40）；两枚钮都只跑目录
    await waitFor(() => expect(jobBodies).toEqual([{
      book_id: 'b07', page_start: 6, page_end: 20, review_note: '第 3 节的页区间切错了', stage: 'outline',
    }]));
    expect(writeCalls()).toEqual([`POST ${API_BASE}/kp-jobs`]);
    await waitFor(() => expect(screen.queryByTestId('reparse-modal')).not.toBeInTheDocument());
    useKpReviewStore.getState().dismissJob();

    // 空白备注＝不发这一键（形状与「留空」同义，不送上空串）
    jobBodies = [];
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    await pickReparseStart('第2章 数列极限');
    await pickReparseEnd('第2章 数列极限');
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(jobBodies).toEqual([{
      book_id: 'b07', page_start: 21, page_end: 40, stage: 'outline',
    }]));
  });

  it('内容解析＝同一枚弹窗换 stage：body 带 stage:\'content\' 与在册区间（只补内容，不重发目录腿）', async () => {
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('parse-content'));
    const modal = await screen.findByTestId('reparse-modal');
    expect(modal).toHaveAttribute('data-stage', 'content');
    expect(screen.getByText('内容解析', { selector: '.ant-modal-title' })).toBeInTheDocument();
    await pickReparseStart('实数的有序性');
    await pickReparseEnd('实数的完备性');
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(jobBodies).toEqual([{
      book_id: 'b07', page_start: 6, page_end: 20, stage: 'content',
    }]));
    await waitFor(() => expect(screen.queryByTestId('reparse-modal')).not.toBeInTheDocument());
    useKpReviewStore.getState().dismissJob();
  });

  it('弹窗两枚下拉按页序排：行序（order_hint）与正文页序相反时，前一段仍排在前面（第九令③）', async () => {
    wire({ nodes: [
      kpNode({ node_id: 'afkp-late', name: '后一段', node_kind: 'outline', order_hint: 1, anchors: anchorPages(30, 40) }),
      kpNode({ node_id: 'afkp-early', name: '前一段', node_kind: 'outline', order_hint: 2, anchors: anchorPages(5, 12) }),
    ] });
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '起始目录行' }));
    const labels = await waitFor(() => {
      const open = [...document.querySelectorAll('.ant-select-dropdown')]
        .filter((el) => !el.classList.contains('ant-select-dropdown-hidden') && !el.className.includes('leave'));
      const dropdown = open[open.length - 1];
      expect(dropdown).toBeDefined();
      const rows = [...(dropdown as HTMLElement).querySelectorAll('.ant-select-item-option-content')]
        .map((el) => el.textContent ?? '');
      expect(rows.length).toBeGreaterThan(0);
      return rows;
    });
    expect(labels[0]).toContain('前一段（第 5–12 页）');
    expect(labels[1]).toContain('后一段（第 30–40 页）');
  });

  it('左栏展示态按书页顺序排：库序把书尾附件页排到第 1 章之前的，按起点页回正；编辑态仍库序（2026-11-06 用户令）', async () => {
    wire({ nodes: [
      kpNode({ node_id: 'afkp-ex1', name: '习题', node_kind: 'outline', node_type: 'exercise', order_hint: 1, anchors: anchorPages(311, 312) }),
      kpNode({ node_id: 'afkp-pre', name: '前言', node_kind: 'outline', node_type: 'other', order_hint: 2, anchors: anchorPages(4, 4) }),
      kpNode({ node_id: 'afkp-c1', name: '第1章 实数', node_kind: 'outline', node_type: 'chapter', order_hint: 3, anchors: anchorPages(9, 100) }),
    ] });
    renderPage(1440);
    await screen.findByTestId('outline-row-kp:afkp-c1');
    expect(rowOrder()).toEqual(['kp:afkp-pre', 'kp:afkp-c1', 'kp:afkp-ex1']);
    // 编辑态：上移／下移换的是 order_hint，屏上必须跟着库序走，否则按钮看不出变化
    act(() => {
      useKpReviewStore.setState({ editMode: true });
    });
    expect(rowOrder()).toEqual(['kp:afkp-ex1', 'kp:afkp-pre', 'kp:afkp-c1']);
  });

  it('弹窗内的备注框上限与 8902 同值；超长出一枚「不能解析」弹窗、一条请求都不发', async () => {
    const error = vi.spyOn(message, 'error');
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    await pickReparseStart('第1章 实数');
    await pickReparseEnd('第1章 实数');
    const note = screen.getByTestId('reparse-note') as HTMLTextAreaElement;
    expect(note.maxLength).toBe(KP_REVIEW_NOTE_MAX_LEN);
    fireEvent.change(note, { target: { value: '长'.repeat(KP_REVIEW_NOTE_MAX_LEN + 1) } });
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(expect.stringMatching(/^不能解析：/)));
    expect(String(error.mock.calls.at(-1)?.[0])).toContain('太长');
    expect(jobBodies).toEqual([]);
    expect(screen.getByTestId('reparse-modal')).toBeInTheDocument();
  });

  it('取消＝关掉弹窗且零写入；重开是空态（不沿用上一轮的选择，整本退路仍不给）', async () => {
    const error = vi.spyOn(message, 'error');
    wire();
    renderPage(1440);
    await screen.findByTestId('detail-name');
    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    fireEvent.click(screen.getByTestId('reparse-cancel'));
    await waitFor(() => expect(screen.queryByTestId('reparse-modal')).not.toBeInTheDocument());
    expect(writeCalls()).toEqual([]);

    fireEvent.click(screen.getByTestId('reparse'));
    await screen.findByTestId('reparse-modal');
    fireEvent.click(screen.getByTestId('reparse-submit'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(expect.stringContaining('选全')));
    expect(jobBodies).toEqual([]);
  });

  it('三态推进＝在飞→已收：收口出一句「解析完成：目录 N 行」，工作区只回读一次', async () => {
    const success = vi.spyOn(message, 'success');
    wire({ nodes: [], progress: [PROGRESS_RUNNING, PROGRESS_OK] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await screen.findByTestId('job-running');
    const workspaceReads = () => calls.filter((c) => c === `GET ${API_BASE}/books/b07/kp`).length;
    const readsBefore = workspaceReads();
    await poll();
    await poll();
    await waitFor(() => expect(success).toHaveBeenLastCalledWith('解析完成：目录 4 行'));
    expect(useKpReviewStore.getState().job?.phase).toBe('ok');
    // 收口后灰字撤下（在飞痕迹只在在飞期间），五格计数与备注回读都不再进界面
    expect(screen.queryByTestId('job-running')).not.toBeInTheDocument();
    expect(document.body.textContent).not.toContain('candidate 9');
    expect(document.body.textContent).not.toContain('第 3 节的页区间切错了');
    // 进度腿只走两轮；终态回读工作区恰好一次（不多发）
    expect(calls.filter((c) => /\/kp-jobs\//.test(c))).toHaveLength(2);
    expect(workspaceReads()).toBe(readsBefore + 1);
  });

  it('停表＝灰字换成带「刷新」那一句且仍零数字，超限只敲一枚 warning（不每轮敲人）', async () => {
    const warning = vi.spyOn(message, 'warning');
    wire({ nodes: [], progress: [PROGRESS_RUNNING] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await screen.findByTestId('job-running');
    useKpReviewStore.setState((state) => ({ job: state.job ? { ...state.job, polls: KP_JOB_MAX_POLLS - 1 } : null }));
    await poll();
    expect(warning).toHaveBeenCalledTimes(1);
    const line = screen.getByTestId('job-running').textContent ?? '';
    expect(line).toContain(KP_JOB_STOP_MESSAGE);
    expect(line).not.toMatch(/[0-9]/);
    // 再点一次轮询腿＝停表后不再重复敲弹窗，也不发请求
    const before = calls.length;
    await poll();
    expect(warning).toHaveBeenCalledTimes(1);
    expect(calls).toHaveLength(before);
    useKpReviewStore.getState().dismissJob();
  });

  it('批次失败＝流水里的原文进弹窗（不吞不改写），账面判 failed 仍回读工作区', async () => {
    const error = vi.spyOn(message, 'error');
    wire({ nodes: [], progress: [PROGRESS_FAILED] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await screen.findByTestId('job-running');
    await poll();
    await waitFor(() => expect(error).toHaveBeenCalledWith('解析失败：模型调用失败：文本槽位未配置'));
    expect(useKpReviewStore.getState().job?.phase).toBe('failed');
    expect(document.body.textContent).not.toContain('rejected 1');
  });

  it('流水缺席≠完成＝draft 行清空但流水还没写出时出一枚 warning，不报「解析完成」', async () => {
    const success = vi.spyOn(message, 'success');
    const warning = vi.spyOn(message, 'warning');
    wire({ nodes: [], progress: [PROGRESS_NO_LEDGER] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await screen.findByTestId('job-running');
    await poll();
    await waitFor(() => expect(warning).toHaveBeenCalledWith(expect.stringContaining('流水未写出')));
    // success 只被受理那一句调用过（终态不得报喜）
    expect(success).toHaveBeenCalledTimes(1);
  });

  it('受理被拒不进轮询＝503 与 422 的原文各出一枚「不能解析」弹窗，一条进度腿都不发', async () => {
    const error = vi.spyOn(message, 'error');
    wire({ nodes: [], submit: { status: 503, detail: 'Axiom-Flow 服务不可达' } });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(expect.stringMatching(/^不能解析：/)));
    expect(String(error.mock.calls.at(-1)?.[0])).toContain('Axiom-Flow 服务不可达');
    expect(screen.queryByTestId('job-running')).not.toBeInTheDocument();
    expect(calls.filter((c) => /\/kp-jobs\//.test(c))).toHaveLength(0);
    expect(jobBodies).toHaveLength(1);

    // 第二枚受理拒绝＝配置缺配那类 4xx：原文进弹窗，同样不产生在飞痕迹与轮询
    wire({ nodes: [], submit: { status: 422, detail: '页范围非法：page_end 超出总页数' } });
    fireEvent.click(screen.getByTestId('parse-outline'));
    await waitFor(() => expect(error).toHaveBeenCalledTimes(2));
    expect(String(error.mock.calls[1][0])).toContain('page_end 超出总页数');
    expect(screen.queryByTestId('job-running')).not.toBeInTheDocument();
    expect(calls.filter((c) => /\/kp-jobs\//.test(c))).toHaveLength(0);
  });

  it('工作区仍有 draft 行＝这本书有在飞批次，屏侧不叠批（一枚「不能解析」弹窗，不发 POST）', async () => {
    const error = vi.spyOn(message, 'error');
    wire({ nodes: [], inFlight: 'afkp-run' });
    renderPage(1440);
    // 第七令＝在飞痕迹只有这一句灰字，批次号不进界面
    expect((await screen.findByTestId('job-running')).textContent).toBe('目录解析进行中');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(expect.stringMatching(/^不能解析：/)));
    expect(String(error.mock.calls.at(-1)?.[0])).toContain('afkp-run');
    expect(jobBodies).toEqual([]);
  });

  it('切教材＝停表并清在途记账、备注与弹窗：上一本书的批次号与选择不得残留', async () => {
    wire({ nodes: [] });
    renderPage(1440);
    await screen.findByTestId('outline-empty');
    fireEvent.click(screen.getByTestId('parse-outline'));
    await screen.findByTestId('job-running');
    expect(useKpReviewStore.getState().job?.genBatch).toBe('afkp-new');
    useKpReviewStore.getState().openReparseModal();
    useKpReviewStore.getState().setReparseTarget('start', 'kp:afkp-c1');
    useKpReviewStore.getState().setReparseTarget('end', 'kp:afkp-c2');
    useKpReviewStore.getState().setReviewNote('这一本的备注');
    await useKpReviewStore.getState().pickBook('b07');
    expect(useKpReviewStore.getState().job).toBeNull();
    expect(useKpReviewStore.getState().reviewNote).toBe('');
    expect(useKpReviewStore.getState().reparseModalOpen).toBe(false);
    expect(useKpReviewStore.getState().reparseStartKey).toBeNull();
    expect(useKpReviewStore.getState().reparseEndKey).toBeNull();
    expect(screen.queryByTestId('job-running')).not.toBeInTheDocument();
  });
});

describe('习题集面（2026-11-16／11-17 用户令：目录｜正文｜详情三部分・方框勾选・待梳理单标题・三枚操作钮）', () => {
  const exerciseHub = (over: Partial<Hub> = {}): Hub => ({
    tree: exerciseTree(),
    exerciseOf: { b08: EXERCISE_READING },
    packs: { 'afx-q1': EXERCISE_PACK, 'afx-q2': '# 2\n\n## 题目\n求 $1+1$。\n' },
    missingPacks: ['afx-q3'],
    ...over,
  });

  it('第三行「同步状态」＝习题集专有钮：教材面不出、点开弹窗读四数并可开始同步', async () => {
    // 教材面：第三行没有同步钮（本样本默认落在 b07 教材）
    wire();
    const textbook = renderPage(1440);
    await screen.findByTestId('action-row');
    expect(screen.queryByTestId('sync-status')).not.toBeInTheDocument();
    textbook.unmount();

    // 习题集面：刷新之前多一枚同步状态钮
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(useKpReviewStore.getState().bookKind).toBe('exercise'));
    const btn = screen.getByTestId('sync-status');
    expect(screen.getByTestId('action-row').contains(btn)).toBe(true);
    expect(btn.textContent).toBe('同步状态');

    fireEvent.click(btn);
    await waitFor(() => expect(screen.getByTestId('sync-counts')).toBeInTheDocument());
    expect(screen.getByTestId('sync-rows').textContent).toContain('895');
    expect(screen.getByTestId('sync-ready').textContent).toContain('521');
    expect(screen.getByTestId('sync-synced').textContent).toContain('100');
    expect(screen.getByTestId('sync-gap').textContent).toContain('421');

    // 开始同步＝调 8900 写腿一次，然后回读四数；回执如实展示
    fireEvent.click(screen.getByTestId('sync-start'));
    await waitFor(() => expect(screen.getByTestId('sync-receipt')).toBeInTheDocument());
    expect(screen.getByTestId('sync-receipt').textContent).toContain('本次新增 20');
    const syncCalls = calls.filter((c) => /\/exercises\/sync/.test(c));
    expect(syncCalls.some((c) => c.startsWith('POST '))).toBe(true);
    expect(syncCalls.some((c) => c.startsWith('GET '))).toBe(true);
    fireEvent.click(screen.getByTestId('sync-close'));
    expect(screen.queryByTestId('sync-modal')).not.toBeInTheDocument();
  });

  /** 待梳理样本：q2 悬空只有题面、q3 悬空只有解答、q4 悬空题+解配对；q1 仍归第 1 章 */
  const PENDING_READING: KpExercise = {
    ...EXERCISE_READING,
    items: [
      EXERCISE_READING.items[0],
      { ...EXERCISE_READING.items[1], parent_id: 'zzz-悬空' },
      { ...EXERCISE_READING.items[2], parent_id: null },
      { ...EXERCISE_READING.items[3], parent_id: 'zzz-悬空' },
    ],
  };

  /** 零题行样本（目录仍就绪） */
  const EMPTY_READING: KpExercise = {
    ...EXERCISE_READING, items: [], packs: 0, pending_reparse: 0, unmatched: [],
  };

  /** 《重新生成目录》按下才出弹窗；返回弹窗面板 */
  const openOutlineDialog = async () => {
    fireEvent.click(await screen.findByTestId('exercise-outline'));
    return screen.findByTestId('exercise-outline-dialog');
  };

  const confirmAutoDialog = () => fireEvent.click(screen.getByRole('button', { name: '自动生成' }));

  it('书籍框一框列两类：教材与习题集同列、未声明种类不列', async () => {
    wire({ tree: exerciseTree() });
    renderPage(1440);
    await screen.findByTestId('outline-pane');
    expect(screen.queryByTestId('exercise-picker')).not.toBeInTheDocument();
    expect(screen.getByTestId('undeclared-kind-hint').textContent).toBe('另有 1 本已解析的书未声明种类，书籍框不列');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    // 选中项与下拉项同源渲染：同一枚书会出现两次，两处徽章同字
    const textbooks = await screen.findAllByTestId('book-kind-b07');
    expect(textbooks.length).toBeGreaterThanOrEqual(2);
    for (const node of textbooks) expect(node.textContent).toBe('教材');
    expect(screen.getAllByTestId('book-kind-b08').every((node) => node.textContent === '习题集')).toBe(true);
    expect(screen.queryByTestId('book-kind-b09')).not.toBeInTheDocument();
  });

  it('书籍框选习题集＝进习题面（一屏只选一本书，教材卡退场）', async () => {
    wire(exerciseHub());
    renderPage(1440);
    await screen.findByTestId('detail-card');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '书籍' }));
    const option = await waitFor(() => {
      const el = [...document.querySelectorAll('.ant-select-item-option-content')]
        .find((n) => (n.textContent ?? '').startsWith('数学分析习题集'));
      expect(el).toBeDefined();
      return el as HTMLElement;
    });
    fireEvent.click(option);
    await screen.findByTestId('exercise-card');
    expect(useKpReviewStore.getState()).toMatchObject({
      bookKind: 'exercise', bookId: 'b08', exerciseBookId: 'b08', textbookId: null,
    });
    expect(screen.queryByTestId('detail-card')).not.toBeInTheDocument();
    expect(screen.getByTestId('exercise-side-card')).toBeInTheDocument();
  });

  it('第三行只剩「刷新」：重解析目录／内容解析／合并／完成读数一律不进习题面', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-card');
    expect(screen.getByTestId('action-row').textContent).toBe('同步状态刷新');
    expect(screen.queryByTestId('reparse')).not.toBeInTheDocument();
    expect(screen.queryByTestId('parse-content')).not.toBeInTheDocument();
    expect(screen.queryByTestId('merge-button')).not.toBeInTheDocument();
    expect(screen.queryByTestId('done-books')).not.toBeInTheDocument();
  });

  it('左栏纯目录：零空态文案、零「已确认」徽章、零按钮；无悬空题时待梳理整块不出', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('outline-row-kp:afkp-c1');
    expect(screen.queryByTestId('outline-empty')).not.toBeInTheDocument();
    expect(screen.queryByTestId('parse-outline')).not.toBeInTheDocument();
    expect(screen.queryByTestId('outline-confirmed-kp:afkp-c1')).not.toBeInTheDocument();
    expect(screen.queryByTestId('match-outline')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-pending')).not.toBeInTheDocument();
    expect(screen.getByTestId('outline-pane').textContent).not.toContain('还没有目录行');
    expect(screen.getByTestId('outline-pane').querySelector('button')).toBeNull();
    expect(screen.getByTestId('exercise-side').contains(screen.getByTestId('exercise-outline'))).toBe(true);
    // 点行只换选中（不取正文页、不点详情）：正文按章筛题
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(useKpReviewStore.getState().selectedKey).toBe('kp:afkp-c1'));
  });

  it('习题面目录只一层章：第二层节行零渲染；挂在节上的题仍按所属章筛得到（2026-11-13 用户令）', async () => {
    wire(exerciseHub({
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: EXERCISE_READING.items.map((item) => (
            item.parent_id === 'afkp-c1' ? { ...item, parent_id: 'afkp-c1s1' } : item
          )),
        },
      },
    }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('outline-row-kp:afkp-c1');
    expect(rowOrder()).toEqual(['kp:afkp-c1', 'kp:afkp-c2']);
    expect(screen.queryByTestId('outline-row-kp:afkp-c1s1')).not.toBeInTheDocument();
    expect(screen.queryByTestId('outline-row-kp:afkp-c1s2')).not.toBeInTheDocument();
    expect(screen.queryAllByTestId(/outline-row-/).every((row) => row.getAttribute('data-depth') === '1')).toBe(true);

    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q2')).toBeInTheDocument();
    expect(screen.queryByTestId('exercise-problem-box-afx-q4')).not.toBeInTheDocument();
  });

  it('三栏标题＝目录｜正文｜详情；正文每题一枚方框，题目在上、习题解在下，配对徽章如实', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: [
            { ...EXERCISE_READING.items[0], pair_state: 'matched' },
            { ...EXERCISE_READING.items[1], pair_state: 'missing', pair_reason: '解答缺失' },
            EXERCISE_READING.items[2],
            EXERCISE_READING.items[3],
          ],
        },
      },
      packs: {
        ...hub.packs,
        'afx-q4': '# 4\n\n## 题目\n题面四。\n\n## 解答\n解答四。\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('证明'));

    const title = (id: string) => screen.getByTestId(id).querySelector('.ant-card-head-title')?.textContent;
    expect(title('outline-card')).toBe('目录');
    expect(title('exercise-card')).toBe('正文');
    expect(title('exercise-side-card')).toBe('详情');

    // 2026-11-17 用户令：《重新生成目录》与三枚操作钮同尺寸档，不再被纵向 flex 拉满整栏
    for (const id of ['exercise-outline', 'exercise-confirm', 'exercise-recurate', 'exercise-recurate-chapter']) {
      expect(screen.getByTestId(id).className).toContain('ant-btn-sm');
    }
    expect(screen.getByTestId('exercise-outline').style.alignSelf).toBe('flex-start');

    const q1 = screen.getByTestId('exercise-problem-box-afx-q1');
    expect(q1.textContent).toContain('题目');
    expect(q1.textContent).toContain('证明');
    // 2026-11-20 用户令：习题解默认收起，标题常显、解答正文点开才进 DOM
    expect(q1.textContent).toContain('习题解');
    expect(screen.queryByTestId('exercise-body-afx-q1-solution')).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q1'));
    expect((await screen.findByTestId('exercise-body-afx-q1-solution')).textContent).toContain('反设');
    expect(screen.getByTestId('exercise-pair-afx-q1')).toHaveAttribute('data-pair', 'matched');
    expect(screen.getByTestId('exercise-pair-afx-q1').textContent).toBe('配上');

    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).toContain('求'));
    expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).toContain('未配到解答');
    expect(screen.getByTestId('exercise-pair-afx-q2')).toHaveAttribute('data-pair', 'missing');
    expect(screen.getByTestId('exercise-pair-afx-q2').textContent).toBe('未配对・解答缺失');

    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q3').textContent).toContain('题面未取到'));
    expect(screen.getByTestId('exercise-problem-box-afx-q3').textContent).toContain('解答未取到');
    expect(screen.queryByTestId('exercise-pair-afx-q3')).not.toBeInTheDocument();

    // 状态键不上屏；统计、未匹配、全选、批量重试都不进这三栏
    const text = screen.getByTestId('exercise-card').textContent ?? '';
    for (const key of ['complete', 'problem_only', 'source_missing']) expect(text).not.toContain(key);
    expect(screen.queryByTestId('exercise-stats')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-unmatched')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-select-all')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-retry-selected')).not.toBeInTheDocument();
  });

  it('题框层级编号＝章序号、章内题序；首行「题目 1、1：」加粗 15px，正文常规，解答前独立「习题解」标题（2026-11-18 用户令·改）', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      packs: {
        ...hub.packs,
        'afx-q4': '# 4\n\n## 题目\n题面四。\n\n## 解答\n解答四。\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('证明'));

    expect(screen.getByTestId('exercise-no-afx-q1').textContent).toBe('1、1');
    expect(screen.getByTestId('exercise-no-afx-q2').textContent).toBe('1、2');
    expect(screen.getByTestId('exercise-no-afx-q4').textContent).toBe('2、1');
    expect(screen.getByTestId('exercise-label-afx-q1-problem').textContent).toBe('题目 1、1：');
    // 2026-11-20 用户令：「习题解」改成可点的折叠标题（原 `exercise-label-*-solution` 随之退役）
    expect(screen.getByTestId('exercise-solution-toggle-afx-q1').textContent).toContain('习题解');
    expect(screen.getByTestId('exercise-label-afx-q4-problem').textContent).toBe('题目 2、1：');
    expect(screen.getByTestId('exercise-label-afx-q1-problem')).toHaveStyle('font-size: 15px; font-weight: 600');
    expect(screen.getByTestId('exercise-solution-toggle-afx-q1')).toHaveStyle('font-size: 15px; font-weight: 600');
    expect(screen.getByTestId('exercise-body-afx-q1-problem')).not.toHaveStyle('font-size: 15px');
    expect(screen.getByTestId('exercise-body-afx-q1-problem')).not.toHaveStyle('font-weight: 600');
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q1'));
    expect((await screen.findByTestId('exercise-body-afx-q1-solution'))).not.toHaveStyle('font-weight: 600');
  });

  it('习题解默认收起、点「习题解」在题框内就地展开，再点收起；点它不改勾选（2026-11-20 用户令）', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('证明'));

    // 题目常显
    expect(screen.getByTestId('exercise-body-afx-q1-problem').textContent).toContain('证明');
    // 习题解默认收起：解答正文不在 DOM 里
    expect(screen.queryByTestId('exercise-body-afx-q1-solution')).not.toBeInTheDocument();

    const toggle = screen.getByTestId('exercise-solution-toggle-afx-q1');
    expect(toggle.textContent).toContain('习题解');

    // 点开＝就地展开，仍在该题框内
    fireEvent.click(toggle);
    const solution = await screen.findByTestId('exercise-body-afx-q1-solution');
    expect(solution.textContent).toContain('反设');
    expect(screen.getByTestId('exercise-problem-box-afx-q1').contains(solution)).toBe(true);

    // 点「习题解」不改勾选（框本身是选择按钮，切换钮须吞掉冒泡）
    expect(useKpReviewStore.getState().exerciseSelected).toEqual([]);

    // 再点收起
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q1'));
    await waitFor(() => expect(screen.queryByTestId('exercise-body-afx-q1-solution')).not.toBeInTheDocument());
    // 题目仍在
    expect(screen.getByTestId('exercise-body-afx-q1-problem').textContent).toContain('证明');
  });

  it('习题解收起态逐题独立：展开一题不连带展开别题', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      packs: {
        ...hub.packs,
        'afx-q4': '# 4\n\n## 题目\n题面四。\n\n## 解答\n解答四。\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('证明'));

    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q1'));
    expect(await screen.findByTestId('exercise-body-afx-q1-solution')).toBeInTheDocument();
    expect(screen.queryByTestId('exercise-body-afx-q2-solution')).not.toBeInTheDocument();
    expect(screen.getByTestId('exercise-solution-toggle-afx-q2')).toHaveAttribute('aria-expanded', 'false');
    expect(screen.getByTestId('exercise-solution-toggle-afx-q1')).toHaveAttribute('aria-expanded', 'true');
  });

  it('缺解答的题：收起态仍如实说「未配到解答」，不因收起而藏掉缺解答事实', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).toContain('求'));
    // 收起时框内已能读到缺解答（不展开也知道这题没有习题解）
    expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).toContain('未配到解答');
  });

  it('审核徽章：题框右上角四态各一枚（确认绿／存疑金／否认红／审核失败灰），未判与域外结论不出徽章，中文 note 只在悬浮', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: [
            { ...EXERCISE_READING.items[0], verify_state: 'done', verify_verdict: 'ok' },
            { ...EXERCISE_READING.items[1], verify_state: 'done', verify_verdict: 'suspect', verify_note: '解答疑似从第 2 题起' },
            { ...EXERCISE_READING.items[2], verify_state: 'done', verify_verdict: 'reject', verify_note: '数学结论不成立' },
            { ...EXERCISE_READING.items[3], verify_state: 'failed' },
            { ...EXERCISE_READING.items[3], node_id: 'afx-q5', item_no: '5', verify_state: 'done', verify_verdict: 'mismatch' },
          ],
        },
      },
      packs: {
        ...hub.packs,
        'afx-q4': '# 4\n\n## 题目\n题面四。\n\n## 解答\n解答四。\n',
        'afx-q5': '# 5\n\n## 题目\n题面五。\n\n## 解答\n解答五。\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q1');

    expect(screen.getByTestId('exercise-verify-afx-q1')).toHaveAttribute('data-verify', 'ok');
    expect(screen.getByTestId('exercise-verify-afx-q1').textContent).toBe('确认');
    expect(screen.getByTestId('exercise-verify-afx-q1')).toHaveClass('ant-tag-success');
    expect(screen.getByTestId('exercise-verify-afx-q1')).not.toHaveAttribute('title');

    expect(screen.getByTestId('exercise-verify-afx-q2')).toHaveAttribute('data-verify', 'suspect');
    expect(screen.getByTestId('exercise-verify-afx-q2').textContent).toBe('存疑');
    expect(screen.getByTestId('exercise-verify-afx-q2')).toHaveClass('ant-tag-warning');
    expect(screen.getByTestId('exercise-verify-afx-q2')).toHaveAttribute('title', '解答疑似从第 2 题起');

    expect(screen.getByTestId('exercise-verify-afx-q3')).toHaveAttribute('data-verify', 'reject');
    expect(screen.getByTestId('exercise-verify-afx-q3').textContent).toBe('否认');
    expect(screen.getByTestId('exercise-verify-afx-q3')).toHaveClass('ant-tag-error');
    expect(screen.getByTestId('exercise-verify-afx-q3')).toHaveAttribute('title', '数学结论不成立');

    expect(screen.getByTestId('exercise-verify-afx-q4')).toHaveAttribute('data-verify', 'failed');
    expect(screen.getByTestId('exercise-verify-afx-q4').textContent).toBe('审核失败');
    expect(screen.getByTestId('exercise-verify-afx-q4')).not.toHaveClass('ant-tag-success');
    expect(screen.getByTestId('exercise-verify-afx-q4')).not.toHaveClass('ant-tag-warning');
    expect(screen.getByTestId('exercise-verify-afx-q4')).not.toHaveClass('ant-tag-error');
    expect(screen.getByTestId('exercise-verify-afx-q4')).not.toHaveAttribute('title');

    // 域外结论仍不出徽章
    expect(screen.queryByTestId('exercise-verify-afx-q5')).not.toBeInTheDocument();

    // 中文 note 只在悬浮（title），读者原文与状态键都不进正文
    const text = screen.getByTestId('exercise-card').textContent ?? '';
    expect(text).not.toContain('解答疑似从第 2 题起');
    expect(text).not.toContain('数学结论不成立');
    for (const key of ['ok', 'suspect', 'reject', 'failed', 'mismatch']) expect(text).not.toContain(key);
  });

  it('正文渲染：`$$…$$` 公式块（同行与跨行）经 KaTeX 排版，不再留裸 LaTeX', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      packs: {
        ...hub.packs,
        'afx-q1': '# 1\n\n## 题目\n证明 $\\sqrt{2}$ 不是有理数。\n\n## 解答\n$$\\delta = \\frac{\\Delta}{|a|}$$\n',
        'afx-q2': '# 2\n\n## 题目\n求极限。\n\n## 解答\n$$\n\\lim_{n\\to\\infty} \\frac{1}{n} = 0\n$$\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    // 2026-11-20 用户令：习题解默认收起，先展开再验公式（收敛后的解答正文才进 DOM）
    await screen.findByTestId('exercise-problem-box-afx-q1');
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q1'));
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q2'));
    await waitFor(() => expect(
      screen.getByTestId('exercise-problem-box-afx-q1').querySelector('.katex-display'),
    ).not.toBeNull());
    expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).not.toContain('$$');

    await waitFor(() => expect(
      screen.getByTestId('exercise-problem-box-afx-q2').querySelector('.katex-display'),
    ).not.toBeNull());
    expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).not.toContain('$$');
  });

  it('正文渲染：开 `$$` 掉在题目段尾（AF 实况）时解答公式仍成块，框内不留裸 `$$`', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      packs: {
        ...hub.packs,
        'afx-q2': '# 2\n\n## 题目\n\n求极限。\n\n$$\n\n## 解答\n\n\\begin{array}{r l} \\lim_{x\\to 0} & \\frac{x}{x} \\end{array}\n$$\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q2');
    fireEvent.click(screen.getByTestId('exercise-solution-toggle-afx-q2'));
    await waitFor(() => expect(
      screen.getByTestId('exercise-problem-box-afx-q2').querySelector('.katex-display'),
    ).not.toBeNull());
    expect(screen.getByTestId('exercise-problem-box-afx-q2').textContent).not.toContain('$$');
    expect(screen.getByTestId('exercise-problem-box-afx-q2').querySelector('.katex-error')).toBeNull();
  });

  it('快捷勾选：存疑一键选中并一键审核成功（只对存疑题逐题 confirm）；全部／审核失败同样一键替换勾选', async () => {
    const success = vi.spyOn(message, 'success');
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: [
            { ...EXERCISE_READING.items[0], verify_state: 'done', verify_verdict: 'ok' },
            { ...EXERCISE_READING.items[1], verify_state: 'done', verify_verdict: 'suspect', verify_note: '解答疑似从第 2 题起' },
            { ...EXERCISE_READING.items[2], verify_state: 'done', verify_verdict: 'reject' },
            { ...EXERCISE_READING.items[3], verify_state: 'failed' },
          ],
        },
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q2');

    fireEvent.click(screen.getByTestId('exercise-quick-suspect'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q2']));
    expect(useKpReviewStore.getState().exerciseVerifyFilter).toBe('suspect');
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 1 题');

    fireEvent.click(screen.getByTestId('exercise-confirm'));
    await waitFor(() => expect(success).toHaveBeenCalledWith('已确认 1 题：习题+习题解写入数据根。'));
    expect(writeCalls().filter((c) => c.endsWith('/confirm'))).toEqual([`POST ${API_BASE}/kp/nodes/afx-q2/confirm`]);

    fireEvent.click(screen.getByTestId('exercise-quick-failed'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q4']));
    fireEvent.click(screen.getByTestId('exercise-quick-all'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1', 'afx-q2', 'afx-q3', 'afx-q4']));
  });

  it('勾选范围下拉（2026-11-24 用户令）：本章默认只收本章题，切全本收整本；未选章＝整册兜底', async () => {
    const error = vi.spyOn(message, 'error');
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: [
            { ...EXERCISE_READING.items[0], verify_state: 'done', verify_verdict: 'ok' },
            { ...EXERCISE_READING.items[1], verify_state: 'done', verify_verdict: 'suspect' },
            { ...EXERCISE_READING.items[2], verify_state: 'done', verify_verdict: 'reject' },
            { ...EXERCISE_READING.items[3], verify_state: 'done', verify_verdict: 'ok' },
          ],
        },
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q4');

    // 章名旁下拉框在场，默认「本章」
    expect(useKpReviewStore.getState().exerciseSelectScope).toBe('chapter');
    const scopeSelect = screen.getByTestId('exercise-select-scope');
    expect(scopeSelect).toBeInTheDocument();

    // 未选章＋本章＝整册兜底（与旧口径一致）
    fireEvent.click(screen.getByTestId('exercise-quick-ok'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1', 'afx-q4']));
    act(() => useKpReviewStore.getState().dismissJob());
    fireEvent.click(screen.getByTestId('exercise-quick-all'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1', 'afx-q2', 'afx-q3', 'afx-q4']));
    act(() => useKpReviewStore.getState().dismissJob());

    // 选第 1 章＋本章＝只收本章的 q1~q3
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(useKpReviewStore.getState().selectedKey).toBe('kp:afkp-c1'));
    fireEvent.click(screen.getByTestId('exercise-quick-all'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1', 'afx-q2', 'afx-q3']));
    act(() => useKpReviewStore.getState().dismissJob());

    // 切「全本」＝同一次「全部」收整本 q1~q4（q4 属第 2 章）
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '勾选范围' }));
    const option = await waitFor(() => {
      const open = [...document.querySelectorAll('.ant-select-dropdown')]
        .filter((el) => !el.classList.contains('ant-select-dropdown-hidden') && !el.className.includes('leave'));
      const dropdown = open[open.length - 1];
      expect(dropdown).toBeDefined();
      const el = [...(dropdown as HTMLElement).querySelectorAll('.ant-select-item-option-content')]
        .find((n) => (n.textContent ?? '') === '全本');
      expect(el).toBeDefined();
      return el as HTMLElement;
    });
    fireEvent.click(option);
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelectScope).toBe('book'));
    fireEvent.click(screen.getByTestId('exercise-quick-all'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1', 'afx-q2', 'afx-q3', 'afx-q4']));

    // 切回「本章」后存疑组在本章零命中＝可见拒绝
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '勾选范围' }));
    const back = await waitFor(() => {
      const open = [...document.querySelectorAll('.ant-select-dropdown')]
        .filter((el) => !el.classList.contains('ant-select-dropdown-hidden') && !el.className.includes('leave'));
      const dropdown = open[open.length - 1];
      expect(dropdown).toBeDefined();
      const el = [...(dropdown as HTMLElement).querySelectorAll('.ant-select-item-option-content')]
        .find((n) => (n.textContent ?? '') === '本章');
      expect(el).toBeDefined();
      return el as HTMLElement;
    });
    fireEvent.click(back);
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelectScope).toBe('chapter'));
    // 本章四题无一 failed＝「审核失败」组零命中＝可见拒绝（范围尺收窄的直接证据）
    fireEvent.click(screen.getByTestId('exercise-quick-failed'));
    await waitFor(() => expect(error).toHaveBeenCalledWith('不能解析：没有可勾选的「审核失败」题目。'));
  });

  it('快捷筛选（2026-11-18 用户令）：成功／存疑／否认／审核失败只铺对应正文；全部恢复；选章退出筛选', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: {
        b08: {
          ...EXERCISE_READING,
          items: [
            { ...EXERCISE_READING.items[0], verify_state: 'done', verify_verdict: 'ok' },
            { ...EXERCISE_READING.items[1], verify_state: 'done', verify_verdict: 'suspect' },
            { ...EXERCISE_READING.items[2], verify_state: 'done', verify_verdict: 'reject' },
            { ...EXERCISE_READING.items[3], verify_state: 'failed' },
          ],
        },
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q4');

    fireEvent.click(screen.getByTestId('exercise-quick-suspect'));
    await waitFor(() => expect(screen.queryByTestId('exercise-problem-box-afx-q1')).not.toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q2')).toBeInTheDocument();
    expect(screen.queryByTestId('exercise-problem-box-afx-q3')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-problem-box-afx-q4')).not.toBeInTheDocument();

    // 筛选只跟按钮走：取消勾选不把题框从正文里撤掉
    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q2'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual([]));
    expect(screen.getByTestId('exercise-problem-box-afx-q2')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('exercise-quick-ok'));
    await waitFor(() => expect(screen.queryByTestId('exercise-problem-box-afx-q2')).not.toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('exercise-quick-all'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q4')).toBeInTheDocument());

    fireEvent.click(screen.getByTestId('exercise-quick-suspect'));
    await waitFor(() => expect(screen.queryByTestId('exercise-problem-box-afx-q1')).not.toBeInTheDocument());
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument());
    expect(screen.queryByTestId('exercise-problem-box-afx-q4')).not.toBeInTheDocument();
  });

  it('点框＝勾选切换（框高亮、详情计数）：再点取消，点勾选框同样切换', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q1');
    expect(screen.getByTestId('exercise-problem-box-afx-q1')).toHaveAttribute('data-selected', 'false');
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 0 题');

    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q1'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toHaveAttribute('data-selected', 'true'));
    expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1']);
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 1 题');

    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q1'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual([]));
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 0 题');

    fireEvent.click(screen.getByTestId('exercise-select-afx-q1'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q1']));
    expect(screen.getByTestId('exercise-problem-box-afx-q1')).toHaveAttribute('data-selected', 'true');
  });

  it('待梳理只有一个标题：一行「待梳理」带总数、无子标题；点它＝正文只铺全部悬空题，点回取消', async () => {
    const hub = exerciseHub();
    wire({
      ...hub,
      exerciseOf: { b08: PENDING_READING },
      packs: {
        ...hub.packs,
        'afx-q4': '# 4\n\n## 题目\n题面四。\n\n## 解答\n解答四。\n',
      },
    });
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-pending');
    expect(screen.getByTestId('exercise-pending').textContent).toBe('待梳理3');
    expect(screen.queryByTestId('exercise-pending-problem')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-pending-solution')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-pending-pair')).not.toBeInTheDocument();

    // 未点标题＝整册四题
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q4')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('exercise-pending'));
    await waitFor(() => expect(useKpReviewStore.getState().exercisePendingView).toBe(true));
    await waitFor(() => expect(screen.queryByTestId('exercise-problem-box-afx-q1')).not.toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q2')).toBeInTheDocument();
    expect(screen.getByTestId('exercise-problem-box-afx-q3')).toBeInTheDocument();
    expect(screen.getByTestId('exercise-problem-box-afx-q4')).toBeInTheDocument();
    expect(screen.getByTestId('exercise-pending')).toHaveAttribute('data-active', 'true');
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('整册');

    fireEvent.click(screen.getByTestId('exercise-pending'));
    await waitFor(() => expect(useKpReviewStore.getState().exercisePendingView).toBe(false));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument());
  });

  it('《重新生成目录》按下才出弹窗：默认自动生成；自动只发整本目录批，收口不接习题批', async () => {
    const hub = exerciseHub({
      b08: [],
      exerciseOf: { b08: EMPTY_READING },
      progress: [PROGRESS_RUNNING, PROGRESS_OK],
    });
    wire(hub);
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-kind');
    expect(screen.queryByTestId('exercise-outline-dialog')).not.toBeInTheDocument();
    const button = screen.getByTestId('exercise-outline');
    expect(button.textContent).toBe('重新生成目录');
    expect(button).not.toBeDisabled();

    await openOutlineDialog();
    expect((screen.getByTestId('exercise-outline-auto') as HTMLInputElement).checked).toBe(true);
    expect(screen.queryByTestId('exercise-target')).not.toBeInTheDocument();

    confirmAutoDialog();
    await waitFor(() => expect(jobBodies).toEqual([{ book_id: 'b08', stage: 'outline' }]));
    expect(screen.getByTestId('job-running').textContent).toBe('目录解析进行中');

    // 目录批收口即便落下了行，也不自动接习题批（用户令：目录部分先单独确认）
    hub.b08 = kpNodes('b08');
    await poll();
    await poll();
    expect(jobBodies).toEqual([{ book_id: 'b08', stage: 'outline' }]);
    expect(useKpReviewStore.getState().job).toMatchObject({ phase: 'ok', stage: 'outline' });
  });

  it('手动选择生成＝选目标教材即改读其目录；选「不匹配目录」回本书目录', async () => {
    wire(exerciseHub({
      nodes: kpNodes('b05').map((row) => ({ ...row, name: `目标:${row.name}` })),
    }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('outline-name-kp:afkp-c1');
    expect(useKpReviewStore.getState().draft[0].name).toBe('第1章 实数');

    await openOutlineDialog();
    fireEvent.click(screen.getByTestId('exercise-outline-manual'));
    await screen.findByTestId('exercise-target');
    await pickReparseRow('手动选择目录', '数学分析（下）');
    fireEvent.click(screen.getByRole('button', { name: '选定目录' }));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseTargetId).toBe('b05'));
    await waitFor(() => expect(
      screen.getByTestId('outline-name-kp:afkp-c1').textContent,
    ).toContain('目标:第1章 实数'));
    expect(screen.getByTestId('exercise-kind')).toHaveAttribute('data-kind', 'companion');
    expect(screen.getByTestId('exercise-kind').textContent).toBe('习题集解+教材习题');

    await openOutlineDialog();
    fireEvent.click(screen.getByTestId('exercise-outline-manual'));
    await screen.findByTestId('exercise-target');
    await pickReparseRow('手动选择目录', '不匹配目录');
    fireEvent.click(screen.getByRole('button', { name: '选定目录' }));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseTargetId).toBe(''));
    await waitFor(() => expect(
      screen.getByTestId('outline-name-kp:afkp-c1').textContent,
    ).toContain('第1章 实数'));
    expect(screen.getByTestId('outline-name-kp:afkp-c1').textContent).not.toContain('目标:');
    expect(screen.getByTestId('exercise-kind').textContent).toBe('习题集本身');
  });

  it('取消＝零写入；重开回自动模式，不沿用上一轮的手动选择', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await openOutlineDialog();
    fireEvent.click(screen.getByTestId('exercise-outline-manual'));
    await screen.findByTestId('exercise-target');
    // 弹窗脚注钮不带 testid：用文本取（不用 role 查询，jsdom 在 Select 下拉挂载时会崩）；
    // antd 给两字中文钮插空格，实际文本是「取 消」
    fireEvent.click(screen.getByText(/^取\s*消$/));
    await waitFor(() => expect(screen.queryByTestId('exercise-outline-dialog')).not.toBeInTheDocument());
    expect(writeCalls()).toEqual([]);

    await openOutlineDialog();
    expect(screen.queryByTestId('exercise-target')).not.toBeInTheDocument();
    expect((screen.getByTestId('exercise-outline-auto') as HTMLInputElement).checked).toBe(true);
    expect(writeCalls()).toEqual([]);
  });

  it('详情＝类别标签・《重新生成目录》・章名与勾选计数・快捷勾选・三枚操作钮（多一个都不出）', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    const side = await screen.findByTestId('exercise-side');
    await waitFor(() => expect(screen.getByTestId('exercise-kind').textContent).toBe('习题集本身'));
    expect(screen.getByTestId('exercise-kind')).toHaveAttribute('data-kind', 'self_collection');
    expect(side.children).toHaveLength(5);

    const buttons = [...side.querySelectorAll('button')].map((b) => b.textContent);
    // antd 给两字中文钮插空格（「全 部」），三字以上原样
    expect(buttons).toEqual([
      '重新生成目录', '全 部', '成 功', '存 疑', '否 认', '审核失败', '审核成功', '重新梳理', '整章重新梳理',
    ]);
    expect(screen.getByTestId('exercise-outline').textContent).toBe('重新生成目录');
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('整册');
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 0 题');
    expect(screen.getByTestId('exercise-recurate-chapter')).toBeDisabled();

    expect(screen.queryByTestId('exercise-done')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-unmatched')).not.toBeInTheDocument();
    expect(screen.queryByTestId('exercise-target')).not.toBeInTheDocument();
  });

  it('配套模式＝左栏读目标教材，类别报「习题集解+教材习题」', async () => {
    wire(exerciseHub({
      exerciseOf: { b08: EXERCISE_READING_COMPANION },
      nodes: kpNodes('b05').map((row) => ({ ...row, name: `目标:${row.name}` })),
    }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(
      screen.getByTestId('outline-name-kp:afkp-c1').textContent,
    ).toContain('目标:第1章 实数'));
    expect(useKpReviewStore.getState().exerciseTargetId).toBe('b05');
    expect(screen.getByTestId('exercise-kind')).toHaveAttribute('data-kind', 'companion');
    expect(screen.getByTestId('exercise-kind').textContent).toBe('习题集解+教材习题');
  });

  it('目录就绪而零题行＝类别落「其他类别」，重新梳理发整本习题批（独立模式不带目标）', async () => {
    wire(exerciseHub({ exerciseOf: { b08: EMPTY_READING } }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-kind').textContent).toBe('其他类别'));
    expect(screen.getByTestId('exercise-kind')).toHaveAttribute('data-kind', 'other');
    expect(screen.queryByTestId('exercise-pending')).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId('exercise-recurate'));
    await waitFor(() => expect(jobBodies).toEqual([{ book_id: 'b08', stage: 'exercise' }]));
    expect(screen.getByTestId('job-running').textContent).toBe('习题解析进行中');
  });

  it('目录零行＋零题行＝重新梳理可见拒绝并指向《重新生成目录》，零出网', async () => {
    const error = vi.spyOn(message, 'error');
    wire(exerciseHub({ b08: [], exerciseOf: { b08: EMPTY_READING } }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-kind');
    expect(screen.getByTestId('outline-pane').textContent).toBe('');
    expect(screen.getByTestId('exercise-recurate-chapter')).toBeDisabled();
    fireEvent.click(screen.getByTestId('exercise-recurate'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(
      '不能解析：这本书还没有目录：先点《重新生成目录》，目录确认后再重新梳理。',
    ));
    expect(jobBodies).toEqual([]);
    expect(writeCalls()).toEqual([]);
  });

  it('重新梳理＝勾选未确认题优先；零勾选退当前章／整册；整章钮只收当前章', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q1');
    expect(screen.getByTestId('exercise-recurate-chapter')).toBeDisabled();

    // 零勾选、未选章＝整册未确认题
    fireEvent.click(screen.getByTestId('exercise-recurate'));
    await waitFor(() => expect(jobBodies).toEqual([{
      book_id: 'b08', stage: 'exercise', retry_node_ids: ['afx-q1', 'afx-q2', 'afx-q3'],
    }]));
    act(() => useKpReviewStore.getState().dismissJob());

    // 勾选 q2＝只收 q2
    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q2'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual(['afx-q2']));
    fireEvent.click(screen.getByTestId('exercise-recurate'));
    await waitFor(() => expect(jobBodies).toHaveLength(2));
    expect(jobBodies[1]).toEqual({ book_id: 'b08', stage: 'exercise', retry_node_ids: ['afx-q2'] });
    act(() => useKpReviewStore.getState().dismissJob());

    // 撤勾选、选第 1 章＝该章未确认题；整章钮同范围
    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q2'));
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual([]));
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(useKpReviewStore.getState().selectedKey).toBe('kp:afkp-c1'));
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('第1章 实数');
    expect(screen.getByTestId('exercise-recurate-chapter')).not.toBeDisabled();
    fireEvent.click(screen.getByTestId('exercise-recurate-chapter'));
    await waitFor(() => expect(jobBodies).toHaveLength(3));
    expect(jobBodies[2]).toEqual({
      book_id: 'b08', stage: 'exercise', retry_node_ids: ['afx-q1', 'afx-q2', 'afx-q3'],
    });
    act(() => useKpReviewStore.getState().dismissJob());

    // 第 2 章只有一枚已确认题＝可见拒绝且零出网
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c2'));
    await waitFor(() => expect(useKpReviewStore.getState().selectedKey).toBe('kp:afkp-c2'));
    fireEvent.click(screen.getByTestId('exercise-recurate-chapter'));
    await waitFor(() => expect(useKpReviewStore.getState().jobError).toContain('未确认'));
    expect(jobBodies).toHaveLength(3);
  });

  it('审核成功＝零勾选可见拒绝零出网；勾选题逐题确认（已确认跳过），回执一句并清空勾选', async () => {
    const success = vi.spyOn(message, 'success');
    const error = vi.spyOn(message, 'error');
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await screen.findByTestId('exercise-problem-box-afx-q1');

    fireEvent.click(screen.getByTestId('exercise-confirm'));
    await waitFor(() => expect(error).toHaveBeenCalledWith(
      '不能解析：先在正文勾选题目：未勾选时没有确认目标。',
    ));
    expect(writeCalls()).toEqual([]);

    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q1'));
    fireEvent.click(screen.getByTestId('exercise-problem-box-afx-q4'));
    await waitFor(() => expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 2 题'));
    fireEvent.click(screen.getByTestId('exercise-confirm'));
    await waitFor(() => expect(success).toHaveBeenCalledWith('已确认 1 题：习题+习题解写入数据根。'));
    expect(confirmBodies).toEqual([{ confirmed: true }]);
    await waitFor(() => expect(useKpReviewStore.getState().exerciseSelected).toEqual([]));
    expect(screen.getByTestId('exercise-chapter').textContent).toContain('已选 0 题');
  });

  it('在飞批次＝目录入口置灰不叠批；只知批次号不知阶段时报中性「梳理进行中」', async () => {
    wire(exerciseHub({
      b08: [],
      inFlight: 'afkp-live',
      exerciseOf: { b08: EMPTY_READING },
    }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    const button = await screen.findByTestId('exercise-outline');
    await waitFor(() => expect(button).toBeDisabled());
    const line = await screen.findByTestId('job-running');
    expect(line.textContent).toBe('梳理进行中');
    expect(screen.getByTestId('action-row').contains(line)).toBe(true);
    fireEvent.click(button);
    expect(jobBodies).toEqual([]);
    expect(screen.queryByTestId('exercise-outline-dialog')).not.toBeInTheDocument();
  });

  it('进行时落在刷新钮处，且不锁刷新：在飞批次中仍可点刷新重读工作区', async () => {
    wire(exerciseHub({ b08: [], exerciseOf: { b08: EMPTY_READING } }));
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await openOutlineDialog();
    confirmAutoDialog();
    const line = await screen.findByTestId('job-running');
    const action = screen.getByTestId('action-row');
    expect(action.contains(line)).toBe(true);
    expect(follows(screen.getByTestId('refresh'), line)).toBe(true);
    expect(action.textContent).toBe('同步状态刷新目录解析进行中');

    const refresh = screen.getByTestId('refresh');
    expect(refresh).not.toBeDisabled();
    const before = structuralReads().length;
    fireEvent.click(refresh);
    await waitFor(() => expect(structuralReads().length).toBeGreaterThan(before));
    expect(useKpReviewStore.getState().job).toMatchObject({ phase: 'running', stage: 'outline' });
  });

  it('教材面的进行时同样落在刷新钮处（一处口径，两面共用）', async () => {
    wire({ nodes: [] });
    renderPage(1440);
    fireEvent.click(await screen.findByTestId('parse-outline'));
    const line = await screen.findByTestId('job-running');
    expect(screen.getByTestId('action-row').contains(line)).toBe(true);
    expect(follows(screen.getByTestId('refresh'), line)).toBe(true);
    expect(line.textContent).toBe('目录解析进行中');
  });

  it('选中章＝正文只留该章题目（含原先挂在各节上的题）；未选中＝整册', async () => {
    wire(exerciseHub());
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q4')).toBeInTheDocument());
    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c2'));
    await waitFor(() => expect(screen.queryByTestId('exercise-problem-box-afx-q1')).not.toBeInTheDocument());
    expect(screen.getByTestId('exercise-problem-box-afx-q4')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('outline-row-kp:afkp-c1'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1')).toBeInTheDocument());
    expect(screen.queryByTestId('exercise-problem-box-afx-q4')).not.toBeInTheDocument();
  });

  it('习题批次收口＝报题行数并把题包换代重取（屏上题面换成这一批的新正文）', async () => {
    const success = vi.spyOn(message, 'success');
    const hub = exerciseHub({ progress: [PROGRESS_RUNNING, PROGRESS_OK] });
    wire(hub);
    renderPage(1440, '/admin/kp-review?course=ma&book=b08');
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('证明'));

    // 这一批重写了 q1 的题包：代次翻转后题框重取，屏上换新题面
    hub.packs = { 'afx-q1': '# 1\n\n## 题目\n改写后的题面。\n' };
    fireEvent.click(screen.getByTestId('exercise-recurate'));
    await waitFor(() => expect(jobBodies).toHaveLength(1));
    await poll();
    await poll();
    await waitFor(() => expect(success).toHaveBeenLastCalledWith('解析完成：习题 6 行'));
    await waitFor(() => expect(screen.getByTestId('exercise-problem-box-afx-q1').textContent).toContain('改写后的题面'));
  });
});
