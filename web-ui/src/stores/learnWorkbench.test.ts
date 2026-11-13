/**
 * 学习工作台 store 用例（v1.0 三张化：章 → 知识点两级、逐条推进、批注只读）
 * 守护四件事：推进序列一次进面一次读（`knowledge-points` 的 `sequence`，零写入）、
 * 落笔只写 `kp_id`＋状态（covered 列随 qe_unit 退出，「已学」＝kp 行终态位）、
 * 批注四段零生成（本面不发一次 `/annotations/generate`，章级成品随目录直读）、
 * 记录＝kp 行 `learner_note`（随当前终态位整笔提交，写后重取即回显）；页头「刷新」＝同步＋重取。
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { mockFetch } from '../test/setup';
import {
  PAGE_BATCH, POINT_KEY_PREFIX, chapterOf, chapterOfUnit, flowPages, isCovered,
  pointsOfChapter, rangeOfRef, useLearnWorkbenchStore,
} from './learnWorkbench';
import type { FlowPage } from './learnWorkbench';
import type {
  LearnBookProgress, LearnProgress, LearnerKpStatus, OutlineRow, PointChapter, PointUnit,
} from '../api/learn';

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
}

const STAR = {
  domains: [{
    domain_id: 'math', name: '数学', level: 'undergrad',
    tracks: [{
      track: '分析学', kind: 'main', summary: '',
      courses: [{ course_id: 'ma', name: '数学分析', track: '分析学', stage: '', sort_order: 1, kp_confirmed: 0 }],
    }],
  }],
  edges: [],
};

/** 教材注册顺序＝b07 在前、b05 其次；b01 未激活解析版本 */
const BOOKS = [
  { book_id: 'b05', title: '数学分析原理', page_count: 317, course_id: 'ma', active_job_id: 'job-1' },
  { book_id: 'b07', title: '高等数学引论', page_count: 260, course_id: 'ma', active_job_id: 'job-7' },
  { book_id: 'b01', title: '同课未激活', page_count: 100, course_id: 'ma', active_job_id: null },
];

const CHAPTERS: PointChapter[] = [
  {
    node_kind: 'outline', unit_id: 'kp:c1', kp_id: 'c1', name: '第1章 实数', point_count: 2, book_ref: 'b07',
    source_ref: { ref_id: 'b07', page_start: 5, page_end: 20 }, summary: '', key_points: [],
  },
  {
    node_kind: 'outline', unit_id: 'kp:c2', kp_id: 'c2', name: '第2章 完备性', point_count: 1, book_ref: 'b07',
    source_ref: { ref_id: 'b07', page_start: 21, page_end: 40 }, summary: '已有本章总结',
    key_points: ['确界原理', '单调有界'],
  },
];

const UNITS: PointUnit[] = [
  {
    node_kind: 'point', unit_id: 'kp:p1', parent_id: 'kp:c1', chapter_kp_id: 'c1', kp_id: 'p1',
    name: '实数的运算', title: '实数的运算', sort_order: 0, type: 'concept', book_ref: 'b07',
    source_ref: { ref_id: 'b07', page_start: 5, page_end: 9 }, window_source: 'point',
    summary: '有序域的三条运算律', angles: [], learner: null,
  },
  {
    node_kind: 'point', unit_id: 'kp:p2', parent_id: 'kp:c1', chapter_kp_id: 'c1', kp_id: 'p2',
    name: '绝对值', title: '绝对值', sort_order: 1, type: 'concept', book_ref: 'b07',
    source_ref: { ref_id: 'b07', page_start: 10, page_end: 14 }, window_source: 'anchor',
    summary: '', angles: [], learner: null,
  },
  {
    node_kind: 'point', unit_id: 'kp:p3', parent_id: 'kp:c2', chapter_kp_id: 'c2', kp_id: 'p3',
    name: '确界原理', title: '确界原理', sort_order: 2, type: 'concept', book_ref: 'b07',
    source_ref: { ref_id: 'b07', page_start: 21, page_end: 30 }, window_source: 'chapter',
    summary: '非空有上界的实数集必有上确界', angles: [{ angle: 'summary', note: '已有的一条本条总结' }],
    learner: null,
  },
];

/** b07 的 outline 行（章层，节层不显形） */
function outlineRows(bookId: string): OutlineRow[] {
  return CHAPTERS.map((chapter) => ({
    kp_id: chapter.kp_id, course_id: 'ma', node_kind: 'outline', name: chapter.name, depth: 1,
    parent_kp_id: null, book_ref: bookId, point_count: chapter.point_count,
    source_ref: { kind: 'book', ...chapter.source_ref },
    type: null, order_hint: null, summary: chapter.summary, anchors: [],
    meta: { chapter_key_points: chapter.key_points },
  } as OutlineRow));
}

/** b05 的章与条（现网两本混排＝服务端按 sort_order 交错给出，每行自带归本位 book_ref） */
const CHAPTER_B05: PointChapter = {
  node_kind: 'outline', unit_id: 'kp:c5', kp_id: 'c5', name: '第5章 级数', point_count: 1,
  book_ref: 'b05', source_ref: { ref_id: 'b05', page_start: 101, page_end: 120 },
  summary: '', key_points: [],
};

const UNIT_B05: PointUnit = {
  node_kind: 'point', unit_id: 'kp:p5', parent_id: 'kp:c5', chapter_kp_id: 'c5', kp_id: 'p5',
  name: '级数收敛', title: '级数收敛', sort_order: 3, type: 'concept', book_ref: 'b05',
  source_ref: { ref_id: 'b05', page_start: 101, page_end: 103 }, window_source: 'point',
  summary: '级数收敛的定义', angles: [], learner: null,
};

/** 把 b05 的两行插进混排序（章序 c1 → c5 → c2，条序 p1 → p5 → p2 → p3） */
function interleaveB05() {
  hub.chapters = [hub.chapters[0], CHAPTER_B05, ...hub.chapters.slice(1)];
  hub.units = [hub.units[0], UNIT_B05, ...hub.units.slice(1)];
}

interface Hub {
  units: PointUnit[];
  chapters: PointChapter[];
  /** kp 行（qe_learning 的知识点行）：落笔态与记录的唯一落点 */
  kpRows: Record<string, { status: LearnerKpStatus; learner_note: string }>;
  progress: Array<{ kp_id: string; status: string; note: string | null }>;
  pageTexts: Record<string, string>;
  registered: boolean;
  /** `derived.books`（教材级进度＋服务端角色位）：默认空＝角色未知，不过滤 */
  bookMeta: LearnBookProgress[];
}

const hub = {} as Hub;

function resetHub() {
  hub.units = UNITS.map((unit) => ({ ...unit, angles: [...(unit.angles ?? [])], learner: null }));
  hub.chapters = CHAPTERS.map((chapter) => ({ ...chapter, key_points: [...chapter.key_points] }));
  hub.kpRows = {};
  hub.progress = [];
  hub.pageTexts = {};
  hub.registered = true;
  hub.bookMeta = [];
}

/** 门游标与计数一律按 kp 行现算（服务端同口径：读时派生，不落列） */
function progressOut(): LearnProgress {
  const total = hub.units.length;
  const statusOf = (kpId: string) => hub.kpRows[kpId]?.status;
  const done = hub.units.filter((unit) => statusOf(unit.kp_id) === 'done').length;
  const skipped = hub.units.filter((unit) => statusOf(unit.kp_id) === 'skipped').length;
  const gate = hub.units.find((unit) => statusOf(unit.kp_id) !== 'done' && statusOf(unit.kp_id) !== 'skipped');
  const current = gate ? `${POINT_KEY_PREFIX}${gate.kp_id}` : null;
  return {
    total, done, skipped, percent: total === 0 ? 0 : Math.round(((done + skipped) / total) * 100),
    current_unit_id: current, completed: total > 0 && done + skipped === total,
    mastered: done, next_unit_id: current, provenance: { system: 0, learner: done + skipped },
  };
}

function learnerRow(kpId: string) {
  const row = hub.kpRows[kpId];
  if (!row) return null;
  return {
    kp_id: kpId, status: row.status, qualitative_passed: null, qualitative_note: '',
    assessed_by: '', assessed_at: null, learner_note: row.learner_note, updated_at: '2026-10-21T00:00:00',
  };
}

const calls: string[] = [];

function routes() {
  calls.length = 0;
  resetHub();
  mockFetch.mockImplementation((url: string, init?: { method?: string; body?: string }) => {
    calls.push(`${init?.method ?? 'GET'} ${url}`);
    const body = init?.body ? JSON.parse(String(init.body)) : null;
    if (url.includes('/learn/star-map')) return jsonResponse(STAR);
    if (url.includes('/outline')) {
      const book = String(url.match(/[?&]book=([^&]+)/)?.[1] ?? 'b07');
      // b07 有目录、b05 零目录：本面只读，零目录不补写（生成与修正归知识点梳理屏）
      return jsonResponse({ course_id: 'ma', book_ref: book, outline: book === 'b07' ? outlineRows(book) : [] });
    }
    if (url.endsWith('/learn/courses/ma/knowledge-points/sync')) {
      return jsonResponse({
        course_id: 'ma',
        books: [{
          book_ref: 'b07', ok: true, skipped_empty: false,
          chapters: { hit: 2, aliased: 0, anchored: 0, created: 0, dropped: 0, orphaned_points: 0 },
          points: { hit: 3, aliased: 0, anchored: 0, created: 0, reused: 0, skipped: 0, unmatched_outline: 0 },
          detached: 0, excluded: { rejected: 0, reference: 0, exercise: 0, point_rows: 0 },
          source: {
            total: 7, live: 7,
            by_type: { chapter: 2, point: 3, exercise: 1, other: 1 },
          },
          last_promoted_at: '2026-11-05T09:30:00',
          page_window_mismatch: { chapters: 0, points: 1 },
        }],
        totals: {
          chapters: { hit: 2, aliased: 0, anchored: 0, created: 0, dropped: 0, orphaned_points: 0 },
          points: { hit: 3, aliased: 0, anchored: 0, created: 0, reused: 0, skipped: 0, unmatched_outline: 0 },
        },
      });
    }
    if (url.includes('/learn/courses/ma/knowledge-points')) {
      return jsonResponse({
        course: { course_id: 'ma', name: '数学分析', track: '分析学', domain_id: 'math', description: '' },
        points: hub.units,
        total: hub.units.length,
        sequence: {
          enrolled: hub.registered,
          units: hub.units.map((unit) => ({ ...unit, learner: learnerRow(unit.kp_id) })),
          chapters: hub.chapters,
          kp_path: [],
        },
      });
    }
    if (url.includes('/learn/courses/ma/progress')) {
      if (init?.method === 'POST') {
        const kpId = String(body.kp_id);
        const status = String(body.status) as LearnerKpStatus;
        hub.progress.push({ kp_id: kpId, status, note: body.note === undefined ? null : String(body.note) });
        if (status === 'pending') {
          // 服务端不为撤销起新行：无行即整笔作废
          if (hub.kpRows[kpId]) delete hub.kpRows[kpId];
        } else {
          hub.kpRows[kpId] = {
            status,
            learner_note: body.note === undefined ? (hub.kpRows[kpId]?.learner_note ?? '') : String(body.note),
          };
        }
        return jsonResponse({ kp_id: kpId, status, derived: progressOut() });
      }
      return jsonResponse(progressOut());
    }
    if (url.includes('/learn/courses')) {
      if (!hub.registered) return jsonResponse({ courses: [] });
      return jsonResponse({
        courses: [{
          learn_course_id: 'ma', course_id: 'ma', name: '数学分析', status: 'active',
          domain_id: 'math', track: '分析学', description: '', learner_note: '',
          kp_path: [], created_at: '', updated_at: '',
          resources: [
            { kind: 'book', ref_id: 'b07', label: '高等数学引论' },
            { kind: 'book', ref_id: 'b05', label: '数学分析原理' },
            { kind: 'book', ref_id: 'b01', label: '同课未激活' },
          ],
          derived: { ...progressOut(), books: hub.bookMeta }, unit_count: hub.units.length,
        }],
      });
    }
    if (url.includes('/api/v1/books')) {
      if (url.includes('/pages/')) {
        const book = String(url.match(/\/books\/([^/]+)\/pages\/(\d+)/)?.[1]);
        const pageNo = Number(url.match(/\/books\/[^/]+\/pages\/(\d+)/)?.[1]);
        return jsonResponse({
          page_no: pageNo, image_url: '', markdown: '',
          blocks: {
            page: pageNo,
            blocks: [{ type: 'paragraph', bbox: [0, 0, 10, 10], text: hub.pageTexts[`${book}:${pageNo}`] ?? `第 ${pageNo} 页正文` }],
          },
        });
      }
      return jsonResponse(BOOKS);
    }
    return Promise.reject(new TypeError(`no route: ${url}`));
  });
}

const store = () => useLearnWorkbenchStore.getState();

async function openWorkbench() {
  await store().fetchCourse('ma');
}

describe('学习工作台 store（v1.0：sequence 读源＋kp 行落笔＋批注只读）', () => {
  beforeEach(() => {
    useLearnWorkbenchStore.setState(useLearnWorkbenchStore.getInitialState(), true);
    mockFetch.mockReset();
    routes();
  });

  it('进面一次读：sequence 的知识点与章行落定，落点＝第一条知识点并首批取正文', async () => {
    await openWorkbench();
    expect(calls.filter((c) => c.startsWith('GET') && c.includes('/knowledge-points'))).toHaveLength(1);
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p1', 'p2', 'p3']);
    expect(store().chapters.map((row) => row.kp_id)).toEqual(['c1', 'c2']);
    expect(store().selected).toEqual({ kind: 'point', kpId: 'p1' });
    expect(store().range).toEqual({ start: 5, end: 9 });
    expect(store().bookId).toBe('b07');
    expect(store().windowSource).toBe('point');
    expect(store().loadedThrough).toBe(9);
  });

  it('序列按书切（T4）：?book= 只留这本的章与条，推进与刷新都在这本内走', async () => {
    interleaveB05();
    await store().fetchCourse('ma', 'b05');
    expect(store().bookId).toBe('b05');
    expect(store().chapters.map((row) => row.kp_id)).toEqual(['c5']);
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p5']);
    expect(store().selected).toEqual({ kind: 'point', kpId: 'p5' });
    expect(store().range).toEqual({ start: 101, end: 103 });
    await store().step(1);
    expect(store().notice).toContain('已经到这本最后一条');
    await store().refresh();
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p5']);
  });

  it('断点落在别本＝不用它：落这本第一条（进度计数仍课程级）', async () => {
    interleaveB05();
    hub.kpRows.p1 = { status: 'done', learner_note: '' };
    hub.kpRows.p5 = { status: 'done', learner_note: '' };
    await store().fetchCourse('ma', 'b05');
    expect(store().progress?.current_unit_id).toBe('kp:p2'); // 课程级游标在 b07
    expect(store().progress?.total).toBe(4);
    expect(store().selected).toEqual({ kind: 'point', kpId: 'p5' });
  });

  it('?book= 缺席＝落首本教材，序列按那一本切', async () => {
    interleaveB05();
    hub.bookMeta = [
      { ref_id: 'b07', label: '高等数学引论', total: 3, done: 0, percent: 0, textbook: true },
      { ref_id: 'b05', label: '数学分析原理', total: 1, done: 0, percent: 0, textbook: true },
    ];
    await store().fetchCourse('ma');
    expect(store().bookId).toBe('b07');
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p1', 'p2', 'p3']);
    expect(store().chapters.map((row) => row.kp_id)).toEqual(['c1', 'c2']);
  });

  it('习题集不做首本、也不进教材清单（T5：只读服务端 textbook 位）', async () => {
    interleaveB05();
    hub.bookMeta = [
      { ref_id: 'b07', label: '数分习题集', total: 3, done: 0, percent: 0, textbook: false },
      { ref_id: 'b05', label: '数学分析原理', total: 1, done: 0, percent: 0, textbook: true },
      { ref_id: 'b01', label: '同课未激活', total: 0, done: 0, percent: 0 },
    ];
    await store().fetchCourse('ma');
    expect(store().texts.map((text) => text.bookId)).toEqual(['b05', 'b01']);
    expect(store().bookId).toBe('b05');
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p5']);
  });

  it('章行没有章级成品位时补齐空值：旧返回不缺字段也不崩右栏', async () => {
    hub.chapters = hub.chapters.map(
      (row) => ({ ...row, summary: undefined, key_points: undefined }) as unknown as PointChapter,
    );
    await openWorkbench();
    expect(store().chapters[0].summary).toBe('');
    expect(store().chapters[0].key_points).toEqual([]);
  });

  it('教材按注册顺序并标注可读态；零目录者只出空目录、不补写，未激活者不贡献', async () => {
    hub.pageTexts = {
      'b05:2': '目录\n第1章 实数 1\n第2章 完备性 17',
      'b05:3': '第1章 实数\n1.1 有理数与无理数',
    };
    await openWorkbench();
    expect(store().texts.map((t) => [t.bookId, t.active])).toEqual([['b07', true], ['b05', true], ['b01', false]]);
    expect(calls.filter((c) => c.startsWith('PUT'))).toEqual([]);
    expect(store().outline.map((row) => row.book_ref)).toEqual(['b07', 'b07']);
  });

  it('选条即读：正文范围与书切到那一条，页请求从该条起页开始', async () => {
    await openWorkbench();
    const before = calls.length;
    await store().selectPoint('p3');
    expect(store().range).toEqual({ start: 21, end: 30 });
    expect(store().windowSource).toBe('chapter');
    expect(store().selectedPoint?.summary).toBe('非空有上界的实数集必有上确界');
    const pageCalls = calls.slice(before).filter((c) => c.includes('/books/b07/pages/'));
    expect(pageCalls).toHaveLength(Math.min(PAGE_BATCH, 10));
    expect(pageCalls[0]).toContain('/pages/21');
  });

  it('整章阅读：选中章行取整章范围，归属仍指向这一章', async () => {
    await openWorkbench();
    await store().selectChapter('c2');
    expect(store().range).toEqual({ start: 21, end: 40 });
    expect(store().windowSource).toBe('chapter');
    expect(store().selectedPoint).toBeNull();
    expect(chapterOf(store().chapters, store().selectedKpId)?.kp_id).toBe('c2');
  });

  it('勾选推进只写 kp_id＋状态，写后重取不乐观更新', async () => {
    await openWorkbench();
    await store().markSelected('done');
    expect(hub.progress).toEqual([{ kp_id: 'p1', status: 'done', note: null }]);
    expect(calls.some((c) => c.includes('/learn/units/'))).toBe(false);
    expect(isCovered(store().pointUnits.find((unit) => unit.kp_id === 'p1'))).toBe(true);
    expect(store().progress?.done).toBe(1);
  });

  it('整章阅读记不进进度：给归属话术且零 progress 写入', async () => {
    await openWorkbench();
    await store().selectChapter('c1');
    await store().markSelected('done');
    expect(hub.progress).toHaveLength(0);
    expect(store().notice).toContain('整章阅读记不进进度');
  });

  it('上一条／下一条顺着左栏序走，章内读完自动跨章续走', async () => {
    await openWorkbench();
    await store().step(1);
    expect(store().selectedKpId).toBe('p2');
    await store().step(1);
    expect(store().selectedKpId).toBe('p3');
    await store().step(1);
    expect(store().notice).toContain('已经到这本最后一条');
    await store().step(-1);
    expect(store().selectedKpId).toBe('p2');
  });

  it('已掌握并下一条：写 done 后自动前进一条；已掌握的那条再点＝撤销回 pending 且不动位置', async () => {
    await openWorkbench();
    await store().masterAndNext();
    expect(hub.progress).toEqual([{ kp_id: 'p1', status: 'done', note: null }]);
    expect(store().selectedKpId).toBe('p2');
    await store().masterAndNext();
    expect(hub.progress.map((row) => row.status)).toEqual(['done', 'done']);
    expect(store().selectedKpId).toBe('p3');
    await store().selectPoint('p1');
    await store().masterAndNext();
    expect(hub.progress.at(-1)).toEqual({ kp_id: 'p1', status: 'pending', note: null });
    expect(store().selectedKpId).toBe('p1');
    expect(store().pointUnits.find((unit) => unit.kp_id === 'p1')?.learner).toBeNull();
  });

  it('整章阅读时「已掌握并下一条」记不上进度也不前进：给归属话术', async () => {
    await openWorkbench();
    await store().selectChapter('c1');
    await store().masterAndNext();
    expect(hub.progress).toHaveLength(0);
    expect(store().selectedKpId).toBe('c1');
    expect(store().notice).toContain('整章阅读记不进进度');
  });

  it('批注四段零生成：章级成品随目录直读，本面不发一次生成请求', async () => {
    await openWorkbench();
    await store().selectPoint('p3');
    expect(chapterOfUnit(store().chapters, store().selectedPoint)?.summary).toBe('已有本章总结');
    expect(store().selectedPoint?.summary).toBe('非空有上界的实数集必有上确界');
    await store().selectPoint('p1');
    expect(chapterOfUnit(store().chapters, store().selectedPoint)?.summary).toBe('');
    expect(calls.filter((c) => c.includes('/annotations/generate'))).toEqual([]);
  });

  it('页头「刷新」＝同步＋重取：先把在册成品提升到本课目录，再保留当前条重读三态', async () => {
    await openWorkbench();
    await store().selectPoint('p2');
    expect(calls.filter((c) => c.includes('/knowledge-points/sync'))).toEqual([]);
    await store().refresh();
    expect(store().selectedKpId).toBe('p2');
    expect(calls.filter((c) => c.startsWith('POST') && c.includes('/knowledge-points/sync'))).toHaveLength(1);
    expect(calls.filter((c) => c.startsWith('GET') && c.includes('/knowledge-points'))).toHaveLength(2);
    expect(calls.filter((c) => c.includes('/annotations/generate'))).toEqual([]);
    expect(store().syncError).toBeNull();
    expect(store().syncReport?.books[0].source?.by_type).toEqual({
      chapter: 2, point: 3, exercise: 1, other: 1,
    });
    expect(store().syncReport?.books[0].page_window_mismatch).toEqual({ chapters: 0, points: 1 });
  });

  it('同步腿不可达：只留一条 syncError，目录与正文仍按上一次的结果在位', async () => {
    await openWorkbench();
    await store().selectPoint('p2');
    await store().refresh();
    expect(store().syncReport).not.toBeNull();
    const base = mockFetch.getMockImplementation();
    mockFetch.mockImplementation((url: string, init?: { method?: string; body?: string }) => (
      url.endsWith('/knowledge-points/sync') ? jsonResponse({ detail: '无法连接' }, 503) : base!(url, init)
    ));
    await store().refresh();
    expect(store().syncError).toContain('无法连接');
    expect(store().syncReport).toBeNull();
    expect(store().pointUnits.map((unit) => unit.kp_id)).toEqual(['p1', 'p2', 'p3']);
    expect(store().selectedKpId).toBe('p2');
  });

  it('未登记学习课程：推进区降级话术且零 progress 写入', async () => {
    hub.registered = false;
    await store().fetchCourse('ma');
    expect(store().progressError).toContain('不在您的书架上');
    expect(store().pointUnits).toEqual([]);
    await store().markSelected('done');
    expect(hub.progress).toHaveLength(0);
  });

  it('记录写 kp 行 learner_note：随当前终态位整笔提交，写后重取即回显', async () => {
    await openWorkbench();
    await store().selectPoint('p3');
    await store().markSelected('done');
    const ok = await store().saveNote('上确界是最小的那个上界');
    expect(ok).toBe(true);
    expect(hub.progress.at(-1)).toEqual({ kp_id: 'p3', status: 'done', note: '上确界是最小的那个上界' });
    expect(store().selectedPoint?.learner?.learner_note).toBe('上确界是最小的那个上界');
    expect(calls.some((c) => c.includes('/kp-details'))).toBe(false);
  });

  it('记录遇不上 kp 行时静默拒绝：零 progress 写入，也不给下一步话术（§6／§10）', async () => {
    await openWorkbench();
    await store().selectPoint('p1');
    const ok = await store().saveNote('想先记一句');
    expect(ok).toBe(false);
    expect(hub.progress).toHaveLength(0);
    expect(store().notice).toBeNull();
  });

  it('chapterOfUnit：章内按派生 parent 归组；无所属章给 null', () => {
    expect(chapterOfUnit([CHAPTERS[0]], UNITS[1])?.kp_id).toBe('c1');
    expect(chapterOfUnit([CHAPTERS[0]], null)).toBeNull();
    expect(chapterOfUnit([], UNITS[0])).toBeNull();
  });

  it('pointsOfChapter：按 parent_id 归组并沿 sort_order 排', () => {
    expect(pointsOfChapter(hub.units, 'kp:c1').map((unit) => unit.kp_id)).toEqual(['p1', 'p2']);
    expect(pointsOfChapter(hub.units, 'kp:c2').map((unit) => unit.kp_id)).toEqual(['p3']);
  });

  it('rangeOfRef：缺 source_ref 或起止倒挂＝中栏空态', () => {
    expect(rangeOfRef({ page_start: 5, page_end: 9 })).toEqual({ start: 5, end: 9 });
    expect(rangeOfRef(null)).toBeNull();
    expect(rangeOfRef({ page_start: 9, page_end: 8 })).toBeNull();
    expect(rangeOfRef({ page_start: 0, page_end: 9 })).toBeNull();
  });

  it('flowPages 缝合跨页断句：未收尾段接下一页首块，收尾段不接', () => {
    const pages: FlowPage[] = [
      { page: 5, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '这一节说明确' }] },
      { page: 6, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '界原理是完备性的表述。' }] },
      { page: 7, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '单调有界必收敛。' }] },
      { page: 8, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '接着上一页的半句' }] },
    ];
    const flow = flowPages(pages);
    expect(flow.map((entry) => [entry.page, entry.blocks.map((block) => block.text)])).toEqual([
      [5, ['这一节说明确界原理是完备性的表述。']],
      [7, ['单调有界必收敛。']],
      [8, ['接着上一页的半句']],
    ]);
  });

  it('flowPages 去掉跨页重印的同一标题，公式与图表块原样保留', () => {
    const flow = flowPages([
      { page: 5, blocks: [{ type: 'heading', bbox: [0, 0, 1, 1], text: '1.2 数域', level: 2 }] },
      {
        page: 6,
        blocks: [
          { type: 'heading', bbox: [0, 0, 1, 1], text: '1.2 数 域', level: 2 },
          { type: 'formula', bbox: [0, 0, 1, 1], latex: 'x^2' },
        ],
      },
    ]);
    expect(flow.map((entry) => entry.blocks.length)).toEqual([1, 1]);
    expect(flow[1].blocks[0].type).toBe('formula');
  });

  it('flowPages 全部并入前页时不留空栏：只剩续句的一页整组消失', () => {
    const flow = flowPages([
      { page: 5, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '半句在前' }] },
      { page: 6, blocks: [{ type: 'paragraph', bbox: [0, 0, 1, 1], text: '半句在后。' }] },
    ]);
    expect(flow.map((entry) => entry.page)).toEqual([5]);
  });
});
