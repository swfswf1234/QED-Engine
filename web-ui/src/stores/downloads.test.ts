import { describe, it, expect, beforeEach } from 'vitest';
import { mockFetch } from '../test/setup';
import {
  buildTreeNodes, tutorialLabel,
  sortBooks, bookInStage, bookStage, bookStageBadge, STAGE_OPTIONS, groupPaperBooks, listDomainPapers, useDownloadsStore,
} from './downloads';
import type { BookRecord, CourseRecord, DomainSystem, KnowledgeDetail, KnowledgeRecord } from './index';

function course(partial: Partial<CourseRecord> & { course_id: string; name: string }): CourseRecord {
  return {
    aliases: [], stage: '', prerequisites: [],
    ...partial,
  };
}

function domain(partial: Partial<DomainSystem> & { domain_id: string; name: string }): DomainSystem {
  return {
    description: '', stages: [], courses: [],
    ...partial,
  };
}

function kn(partial: Partial<KnowledgeRecord> & { knowledge_id: string; course_id: string }): KnowledgeRecord {
  return {
    domain_id: 'math',
    kind: 'tutorial',
    set_no: '',
    name: '',
    textbook_ref: null,
    exercise_ref: null,
    intro: '',
    status: 'confirmed',
    reject_reason: '',
    supersede_reason: '',
    created_at: '',
    confirmed_at: null,
    completed_at: null,
    ...partial,
  };
}

function book(partial: Partial<BookRecord> & { book_id: string }): BookRecord {
  return {
    title: 't',
    original_title: null,
    part: '',
    authors: [],
    publisher: '',
    edition: '',
    year: null,
    language: '',
    roles: ['textbook'],
    status: 'candidate',
    retire_reason: '',
    holding: 'missing',
    file_path: null,
    priority: null,
    notes: null,
    domain_id: '',
    created_at: '',
    updated_at: '',
    ...partial,
  };
}

function detail(k: KnowledgeRecord, books: BookRecord[]): KnowledgeDetail {
  return { ...k, books };
}

describe('教程节点标签 tutorialLabel（五层）', () => {
  it('name 优先，其次套标记，最后 knowledge_id 兜底', () => {
    expect(tutorialLabel(kn({ knowledge_id: 'k1', course_id: 'c', name: '教程1：数学分析原理（Rudin）' }))).toBe('教程1：数学分析原理（Rudin）');
    expect(tutorialLabel(kn({ knowledge_id: 'k1', course_id: 'c', set_no: '2' }))).toBe('教程2');
    expect(tutorialLabel(kn({ knowledge_id: 'k1', course_id: 'c' }))).toBe('k1');
  });
});

describe('文档下载管理左树构建 v2（真实领域课程体系，2026-08-24 REQ-059 交互改版）', () => {
  it('领域 → 课程 → 教程三层结构：数据源为 GET /courses 领域体系，保持服务端排序', () => {
    const systems = [
      domain({
        domain_id: 'dm_math', name: '高等数学',
        courses: [course({ course_id: '01_math_analysis', name: '数学分析' }), course({ course_id: '02_linear_algebra', name: '线性代数' })],
      }),
      domain({ domain_id: 'dm_cs', name: '计算机科学', courses: [course({ course_id: '10_ml', name: '机器学习' })] }),
    ];
    const k1 = kn({ knowledge_id: 'k1', domain_id: 'dm_math', course_id: '01_math_analysis', set_no: '1', name: '教程1：数学分析原理（Rudin）' });
    const k2 = kn({ knowledge_id: 'k2', domain_id: 'dm_math', course_id: '01_math_analysis', set_no: '2', name: '教程2：微积分学教程（菲赫金哥尔茨）' });
    const k3 = kn({ knowledge_id: 'k3', domain_id: 'dm_math', course_id: '02_linear_algebra', kind: 'other_material', name: '线性代数延展资料' });
    const tree = buildTreeNodes(systems, [k1, k2, k3]);
    // 多领域并列，顺序 = 服务端返回序
    expect(tree.map((d) => d.name)).toEqual(['高等数学', '计算机科学']);
    expect(tree[0].domainId).toBe('dm_math');
    expect(tree[0].key).toBe('d:dm_math');
    // 课程按体系内顺序
    expect(tree[0].courses.map((c) => c.name)).toEqual(['数学分析', '线性代数']);
    const analysis = tree[0].courses[0];
    expect(analysis.id).toBe('01_math_analysis');
    expect(analysis.domainId).toBe('dm_math');
    // 套号数值升序：套1 → 套2；教程名 = 教程 name
    expect(analysis.tutorials.map((t) => t.label)).toEqual(['教程1：数学分析原理（Rudin）', '教程2：微积分学教程（菲赫金哥尔茨）']);
    expect(analysis.tutorials[0].items).toEqual([]);
    expect(analysis.tutorials[0].isSet).toBe(true);
    // other_material 为叶子（isSet=false）
    expect(tree[0].courses[1].tutorials[0]).toMatchObject({ label: '线性代数延展资料', isSet: false });
  });

  it('教程叶子进度：已取到书（两列口径 completed）数/总数（来自详情缓存）', () => {
    const systems = [domain({ domain_id: 'd1', name: '高等数学', courses: [course({ course_id: 'c1', name: '数学分析' })] })];
    const k1 = kn({ knowledge_id: 'k1', domain_id: 'd1', course_id: 'c1', set_no: '1', name: '教程1' });
    const b1 = book({ book_id: 'b1', knowledge_id: 'k1', status: 'decided', download_state: 'downloaded', holding: 'owned', display_title: 'Rudin 中译' });
    const b2 = book({ book_id: 'b2', knowledge_id: 'k1', status: 'decided', download_state: 'downloading', display_title: '吉米多维奇' });
    const b3 = book({ book_id: 'b3', knowledge_id: 'k1', status: 'candidate', download_state: 'none', display_title: '题解' });
    const tree = buildTreeNodes(systems, [k1], { k1: detail(k1, [b1, b2, b3]) });
    const t = tree[0].courses[0].tutorials[0];
    expect(t.items.map((b) => b.book_id)).toEqual(['b1', 'b2', 'b3']);
    expect(t.verified).toBe(1);
    expect(t.total).toBe(3);
  });

  it('教程叶子进度：无详情缓存时 0/0', () => {
    const systems = [domain({ domain_id: 'd1', name: '高等数学', courses: [course({ course_id: 'c1', name: '数学分析' })] })];
    const k1 = kn({ knowledge_id: 'k1', domain_id: 'd1', course_id: 'c1', set_no: '1', name: '教程1' });
    const tree = buildTreeNodes(systems, [k1], {});
    const t = tree[0].courses[0].tutorials[0];
    expect(t.verified).toBe(0);
    expect(t.total).toBe(0);
  });

  it('教程所属课程不在课程体系中 → 不进树（不再虚构兜底节点）', () => {
    const k1 = kn({ knowledge_id: 'k1', domain_id: 'ghost', course_id: '99_unknown', name: '孤儿教程' });
    const tree = buildTreeNodes([], [k1]);
    expect(tree).toEqual([]);
  });

  it('空课程体系 → 空树（即使有教程）', () => {
    const k1 = kn({ knowledge_id: 'k1', course_id: 'c1', name: 'x' });
    expect(buildTreeNodes([], [k1])).toEqual([]);
    expect(buildTreeNodes([], [])).toEqual([]);
  });
});

describe('书籍排序 sortBooks（中文教材 → 中文习题集 → 其余，组内册数递增）', () => {
  const knowledgeId = 'k1';

  it('中文教材优先、中文习题集次之、英文教材及其他最末', () => {
    const enTextbook = book({ book_id: 'b1', knowledge_id: knowledgeId, language: 'en', kind: 'textbook', title: 'PMA' });
    const zhExercise = book({ book_id: 'b2', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', title: '吉米多维奇' });
    const zhTextbook = book({ book_id: 'b3', knowledge_id: knowledgeId, language: 'zh', kind: 'textbook', title: '数学分析原理' });
    const supplement = book({ book_id: 'b4', knowledge_id: knowledgeId, language: 'zh', kind: 'supplement', title: '配套资料' });
    const sorted = sortBooks([enTextbook, zhExercise, zhTextbook, supplement]);
    // 组序：①中文教材(b3) → ②中文习题集(b2) → ③英文教材(b1) → ④其余(b4)
    expect(sorted.map((b) => b.book_id)).toEqual(['b3', 'b2', 'b1', 'b4']);
  });

  it('组内按册数递增：第一册<第二册<第三册；单册（空 part）排组首', () => {
    const v2 = book({ book_id: 'b1', knowledge_id: knowledgeId, language: 'zh', kind: 'textbook', part: '第二册', title: '微积分学教程' });
    const v1 = book({ book_id: 'b2', knowledge_id: knowledgeId, language: 'zh', kind: 'textbook', part: '第一册', title: '微积分学教程' });
    const single = book({ book_id: 'b3', knowledge_id: knowledgeId, language: 'zh', kind: 'textbook', part: '', title: '数学分析原理' });
    const sorted = sortBooks([v2, v1, single]);
    expect(sorted.map((b) => b.book_id)).toEqual(['b3', 'b2', 'b1']);
  });

  it('上/中/下册 = 1/2/3；答案册排组尾', () => {
    const lower = book({ book_id: 'b1', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', part: '下册', title: '习题课讲义' });
    const upper = book({ book_id: 'b2', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', part: '上册', title: '习题课讲义' });
    const answers = book({ book_id: 'b3', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', part: '答案册', title: '习题答案' });
    const sorted = sortBooks([lower, upper, answers]);
    expect(sorted.map((b) => b.book_id)).toEqual(['b2', 'b1', 'b3']);
  });

  it('同册数按 title 稳定序', () => {
    const a = book({ book_id: 'b1', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', title: '吉米多维奇' });
    const b = book({ book_id: 'b2', knowledge_id: knowledgeId, language: 'zh', kind: 'exercise', title: '题解' });
    const sorted = sortBooks([b, a]);
    expect(sorted.map((x) => x.book_id)).toEqual(['b1', 'b2']);
  });
});

describe('书籍展示五档 bookStage / bookInStage（QED-076 拆列两列口径，2026-12-13 用户裁决）', () => {
  const mk = (partial: Partial<BookRecord>) => book({ book_id: 'b', knowledge_id: 'k1', ...partial });

  it('新口径：holding=owned 且 download_state=downloaded → 已完成（downloaded 即已完成）', () => {
    const b = mk({ status: 'decided', download_state: 'downloaded', holding: 'owned' });
    expect(bookStage(b)).toBe('completed');
    expect(bookStageBadge(b)).toEqual({ label: '已完成', color: 'green' });
    expect(bookInStage(b, 'completed')).toBe(true);
    expect(bookInStage(b, 'to_download')).toBe(false);
  });

  it('新口径：downloading=下载中；failed=失败；verified 未持有=待验证；未取书行=待下载', () => {
    expect(bookStage(mk({ status: 'decided', download_state: 'downloading' }))).toBe('downloading');
    expect(bookStage(mk({ status: 'decided', download_state: 'failed' }))).toBe('failed');
    expect(bookStage(mk({ status: 'decided', download_state: 'verified' }))).toBe('to_verify');
    expect(bookStage(mk({ status: 'candidate', download_state: 'none' }))).toBe('to_download');
    expect(bookStage(mk({ status: 'decided', download_state: 'none', holding: 'missing' }))).toBe('to_download');
    expect(bookInStage(mk({ status: 'decided', download_state: 'downloading' }), 'downloading')).toBe(true);
  });

  it('遗留回退：download_state 空串 → 旧 status 口径（verified→已完成、failed→失败、owned+downloaded→已完成、downloading→下载中）', () => {
    expect(bookStage(mk({ status: 'verified', download_state: '' }))).toBe('completed');
    expect(bookStage(mk({ status: 'failed', download_state: '' }))).toBe('failed');
    expect(bookStage(mk({ status: 'downloaded', download_state: '', holding: 'owned' }))).toBe('completed');
    expect(bookStage(mk({ status: 'downloaded', download_state: '', holding: 'missing' }))).toBe('to_verify');
    expect(bookStage(mk({ status: 'downloading', download_state: '' }))).toBe('downloading');
    expect(bookStage(mk({ status: 'decided', download_state: '' }))).toBe('to_download');
    // owned 旧书（status=verified/downloaded 无 download_state 列值）不误显示待下载
    expect(bookStageBadge(mk({ status: 'verified', download_state: '', holding: 'owned' })).label).toBe('已完成');
    expect(bookStageBadge(mk({ status: 'downloaded', download_state: '', holding: 'owned' })).label).toBe('已完成');
  });

  it('空阶段（全部）不过滤；STAGE_OPTIONS 五选项值与标签', () => {
    const b = book({ book_id: 'b1', knowledge_id: 'k1', status: 'candidate', download_state: 'none' });
    expect(bookInStage(b, '')).toBe(true);
    expect(STAGE_OPTIONS.map((o) => o.label)).toEqual(['待下载', '下载中', '待验证', '已完成', '失败']);
    expect(STAGE_OPTIONS.map((o) => o.value)).toEqual(['to_download', 'downloading', 'to_verify', 'completed', 'failed']);
  });
});

describe('发现论文分组 groupPaperBooks（REQ-102 W3，downloads-ui §4.4）', () => {
  const paper = (id: string, overrides?: Partial<BookRecord>) =>
    book({ book_id: id, kind: 'paper', domain_id: 'math', status: 'verified', year: 2024, ...overrides });

  it('仅发现论文入组：kind=paper 且无 knowledge_id；非论文/教程附属/retired 排除', () => {
    const groups = groupPaperBooks([
      paper('p1'),
      book({ book_id: 't1', kind: 'textbook', domain_id: 'math' }),           // 非论文
      paper('p2', { knowledge_id: 'k1' }),                                     // 教程附属论文（refs=knowledge）
      paper('p3', { status: 'retired' }),                                      // 已退役
    ]);
    expect(groups.byDomain['math'].map((b) => b.book_id)).toEqual(['p1']);
    expect(groups.byCourse).toEqual({});
  });

  it('落位分桶：course_id 非空进 byCourse，否则 domain_id 进 byDomain', () => {
    const groups = groupPaperBooks([
      paper('p1', { course_id: 'c_real' }),
      paper('p2', { course_id: '' }),
      paper('p3', { course_id: 'c_real' }),
    ]);
    expect(Object.keys(groups.byCourse)).toEqual(['c_real']);
    expect(groups.byCourse['c_real'].map((b) => b.book_id)).toEqual(['p1', 'p3']);
    expect(groups.byDomain['math'].map((b) => b.book_id)).toEqual(['p2']);
  });

  it('组内出版年倒序、同年按 book_id 稳定序；空年排尾', () => {
    const groups = groupPaperBooks([
      paper('a', { year: 2023 }),
      paper('b', { year: 2025 }),
      paper('c', { year: 2023 }),
      paper('d', { year: null }),
    ]);
    expect(groups.byDomain['math'].map((x) => x.book_id)).toEqual(['b', 'a', 'c', 'd']);
  });

  it('空输入返回空对象（不虚构键）', () => {
    expect(groupPaperBooks([])).toEqual({ byDomain: {}, byCourse: {} });
  });
});

describe('领域论文全量视图 listDomainPapers（REQ-108 I6，壳 §8）', () => {
  const paper = (id: string, overrides?: Partial<BookRecord>) =>
    book({ book_id: id, kind: 'paper', domain_id: 'math', status: 'verified', year: 2024, ...overrides });

  it('栏＝领域全量：落位到该领域课程的论文照常计入，其他领域/教程附属/retired 排除', () => {
    const list = listDomainPapers([
      paper('p1'),
      paper('p2', { course_id: '01_analysis' }),
      paper('p3', { domain_id: 'cs', course_id: 'c_cs' }),
      paper('p4', { knowledge_id: 'k1' }),
      paper('p5', { status: 'retired' }),
      book({ book_id: 't1', kind: 'textbook', domain_id: 'math' }),
    ], 'math');
    expect(list.map((b) => b.book_id)).toEqual(['p1', 'p2']);
  });

  it('出版年倒序、同年按 book_id 稳定序；空年排尾', () => {
    const list = listDomainPapers([
      paper('a', { year: 2023 }),
      paper('b', { year: 2025 }),
      paper('c', { year: 2023 }),
      paper('d', { year: null }),
    ], 'math');
    expect(list.map((b) => b.book_id)).toEqual(['b', 'a', 'c', 'd']);
  });
});

describe('左树「论文」节点选择（REQ-108 I6）', () => {
  it('papers 节点选中 → selected 落 papers，领域筛选取该领域、课程筛选清空', () => {
    useDownloadsStore.setState({
      domains: [domain({ domain_id: 'dm1', name: '高等数学', courses: [course({ course_id: 'c1', name: '数学分析' })] })],
      selected: { kind: 'course', id: 'c1' },
      filters: { domain: 'dm1', course: 'c1', stage: 'to_download' },
    });
    useDownloadsStore.getState().selectNode({ kind: 'papers', id: 'dm1' });
    const { selected, filters } = useDownloadsStore.getState();
    expect(selected).toEqual({ kind: 'papers', id: 'dm1' });
    expect(filters).toEqual({ domain: 'dm1', course: '', stage: 'to_download' });
  });

  it('papers 节点不读 exploration_stage：课程态与领域态都不影响选中', () => {
    useDownloadsStore.setState({
      domains: [domain({ domain_id: 'dm1', name: '高等数学', exploration_stage: '探索中', courses: [] })],
      selected: null,
      filters: { domain: '', course: '', stage: '' },
    });
    useDownloadsStore.getState().selectNode({ kind: 'papers', id: 'dm1' });
    expect(useDownloadsStore.getState().selected).toEqual({ kind: 'papers', id: 'dm1' });
  });
});

describe('领域级字段补齐（DEFECT-024：GET /courses 领域层不返 scope，由 GET /domains 同步腿补齐）', () => {
  const realCoursesRowWithoutScope = {
    domain_id: 'math-advanced',
    name: '数学（高等数学）',
    description: '领域描述',
    level: '本科-硕士',
    stages: ['基础', '主干'],
    classic_tracks: [],
    exploration_stage: '已完成',
    path_results: null,
    courses: [],
  };
  const domainsRow = {
    domain_id: 'math-advanced',
    name: '数学（高等数学）',
    description: '领域描述',
    level: '本科-硕士',
    stages: ['基础', '主干'],
    classic_tracks: [],
    exploration_stage: '已完成',
    path_results: null,
    scope: '以数学系本科至硕士阶段的研究水平为基准。',
  };

  function route(overrides?: (url: string) => Response | null) {
    mockFetch.mockImplementation((url: string) => {
      if (overrides) {
        const handled = overrides(String(url));
        if (handled) return Promise.resolve(handled);
      }
      if (String(url).endsWith('/courses')) return Promise.resolve(json([realCoursesRowWithoutScope]));
      if (String(url).endsWith('/domains')) return Promise.resolve(json([domainsRow]));
      return Promise.resolve(json([]));
    });
  }

  function json(data: unknown, status = 200) {
    return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  }

  beforeEach(() => {
    useDownloadsStore.setState({
      domains: [], knowledge: [], details: {}, paperBooks: [], domainFields: {},
      systemError: null, knowledgeError: null, error: null, selected: null, loading: false,
    });
  });

  it('读面补齐：/courses 领域层无 scope 时取 /domains 同步行，弹窗初值拿得到正文', async () => {
    route();
    await useDownloadsStore.getState().fetchAll();
    const row = useDownloadsStore.getState().domains[0];
    expect(row.scope).toBe('以数学系本科至硕士阶段的研究水平为基准。');
    expect('scope' in row).toBe(true);
  });

  it('不越权覆盖：/courses 领域层已带 scope（键存在）时以体系腿为准，不被同步腿改写', async () => {
    route((url) =>
      String(url).endsWith('/courses')
        ? json([{ ...realCoursesRowWithoutScope, scope: '体系腿自己的值' }])
        : null,
    );
    await useDownloadsStore.getState().fetchAll();
    expect(useDownloadsStore.getState().domains[0].scope).toBe('体系腿自己的值');
  });

  it('同步腿离线：/domains 失败不阻断左树、不改错误口径，scope 保持取不到（undefined 而非空串）', async () => {
    route((url) => (String(url).endsWith('/domains') ? json({ detail: 'boom' }, 503) : null));
    await useDownloadsStore.getState().fetchAll();
    const state = useDownloadsStore.getState();
    expect(state.domains).toHaveLength(1);
    expect(state.domains[0].scope).toBeUndefined();
    expect(state.systemError).toBeNull();
    expect(state.error).toBeNull();
  });

  it('同步腿只补已知领域：/domains 里没有的领域不得凭空获得 scope 键', async () => {
    route((url) =>
      String(url).endsWith('/domains') ? json([{ domain_id: 'other-domain', scope: '别人的' }]) : null,
    );
    await useDownloadsStore.getState().fetchAll();
    expect('scope' in useDownloadsStore.getState().domains[0]).toBe(false);
  });
});
