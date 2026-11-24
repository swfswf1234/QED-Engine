/**
 * 解析 store 框图编辑态与版式偏好单测（REQ-098 W4，parsing-ui §5）
 * api/axiom 全 mock：不触网、不依赖 8900。
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';

vi.mock('../api/axiom', () => ({
  createParseJob: vi.fn(async () => ({ id: 'j1', status: 'queued', progress: { parsed: 0, total: 1 } })),
  getBook: vi.fn(async () => ({ book_id: 'b1', page_count: 10 })),
  getBookPage: vi.fn(async () => ({ page_no: 1, image_url: '', markdown: '', blocks: { page: 1, blocks: [] } })),
  getPageEdits: vi.fn(async () => []),
  listPageStates: vi.fn(async () => ({ book_id: 'b1', total: 0, pages: [] })),
  getParsingTree: vi.fn(async () => ({ nodes: [], sources: { shared_tables: 'ok', axiom_flow: 'ok' } })),
  getParseJob: vi.fn(async () => null),
  ingestBook: vi.fn(async () => ({})),
  listBooks: vi.fn(async () => []),
  listParseJobs: vi.fn(async () => ({ jobs: [], total: 0, limit: 50, offset: 0 })),
  putBlockEdit: vi.fn(async (_b: string, _p: number, i: number, input: Record<string, unknown>) =>
    ({ book_id: 'b1', page_no: 1, block_index: i, ...input })),
  putStructure: vi.fn(async (_b: string, _p: number, _body: unknown) => []),
  syncBooks: vi.fn(async () => ({ synced: 0, updated: 0, books: [] })),
}));

import { useParsingStore } from './parsing';
import {
  createParseJob as apiCreateParseJob,
  getParseJob as apiGetParseJob,
  listParseJobs as apiListParseJobs,
  putStructure as apiPutStructure,
} from '../api/axiom';
import type { ParseJob } from '../api/axiom';
import { DEFAULT_TYPOGRAPHY, loadTypographyPrefs, TYPOGRAPHY_STORAGE_KEY } from '../components/parsing/typography';

const reset = () =>
  useParsingStore.setState({
    compareBookId: 'b1',
    comparePageNo: 1,
    pages: {},
    selectedBlock: -1,
    editMode: false,
    editPane: 'box',
    boxSelection: [],
    regionDraft: { added: [], deleted: [], merged: [] },
    drawMode: false,
    typography: { ...DEFAULT_TYPOGRAPHY },
    edits: {},
    tree: [],
    treeLoading: false,
    treeSources: null,
    activeJob: null,
    lastFullJob: null,
    jobError: null,
    jobSubmitting: false,
  });

describe('版式偏好接线（§5：store 状态 + localStorage 持久）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
  });

  it('默认正文宋体五号、页眉页脚隐藏', () => {
    expect(useParsingStore.getState().typography).toEqual(DEFAULT_TYPOGRAPHY);
  });

  it('偏好只从盘上读回，store 不再暴露写腿（「排版」面板与写腿一并撤除）', () => {
    localStorage.setItem(TYPOGRAPHY_STORAGE_KEY, JSON.stringify({ ...DEFAULT_TYPOGRAPHY, bodyLevel: 3 }));
    expect(loadTypographyPrefs().bodyLevel).toBe(3);
    expect((useParsingStore.getState() as unknown as Record<string, unknown>).setTypography).toBeUndefined();
  });
});

describe('编辑口径与框图多选（§5：editPane / boxSelection）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
  });

  it('默认口径=框图；setEditPane 切换', () => {
    expect(useParsingStore.getState().editPane).toBe('box');
    useParsingStore.getState().setEditPane('content');
    expect(useParsingStore.getState().editPane).toBe('content');
  });

  it('toggleBoxSelect 增删多选', () => {
    const s = () => useParsingStore.getState();
    s().toggleBoxSelect(2);
    expect(s().boxSelection).toEqual([2]);
    s().toggleBoxSelect(0);
    expect(s().boxSelection).toEqual([2, 0]);
    s().toggleBoxSelect(2);
    expect(s().boxSelection).toEqual([0]);
  });

  it('selectBlock 与多选无关（单选联动不污染 boxSelection）', () => {
    useParsingStore.getState().toggleBoxSelect(1);
    useParsingStore.getState().selectBlock(5);
    expect(useParsingStore.getState().selectedBlock).toBe(5);
    expect(useParsingStore.getState().boxSelection).toEqual([1]);
  });
});

describe('regionDraft 本地预览态（§10：删除/合并/新框，落库禁用）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
  });

  it('addRegionDraft 追加新框', () => {
    useParsingStore.getState().addRegionDraft([10, 20, 30, 40]);
    expect(useParsingStore.getState().regionDraft.added).toEqual([[10, 20, 30, 40]]);
  });

  it('deleteRegion：逐框进 deleted（去重）、并从多选与选中剔除', () => {
    const s = () => useParsingStore.getState();
    s().toggleBoxSelect(1);
    s().toggleBoxSelect(3);
    s().deleteRegion(1);
    s().deleteRegion(3);
    s().deleteRegion(3);
    expect(s().regionDraft.deleted).toEqual([1, 3]);
    expect(s().boxSelection).toEqual([]);
  });

  it('restoreDeletedRegion 撤回复活', () => {
    const s = () => useParsingStore.getState();
    s().deleteRegion(2);
    s().restoreDeletedRegion(2);
    expect(s().regionDraft.deleted).toEqual([]);
  });

  it('mergeSelectedBlocks：<2 不组；≥2 记录组并清空选择', () => {
    const s = () => useParsingStore.getState();
    s().toggleBoxSelect(1);
    s().mergeSelectedBlocks();
    expect(s().regionDraft.merged).toEqual([]);
    s().toggleBoxSelect(4);
    s().mergeSelectedBlocks();
    expect(s().regionDraft.merged).toEqual([[1, 4]]);
    expect(s().boxSelection).toEqual([]);
  });

  it('resetRegionDraft 一键清空草稿', () => {
    const st = useParsingStore.getState();
    st.addRegionDraft([0, 0, 50, 50]);
    st.toggleBoxSelect(2);
    st.deleteRegion(2);
    useParsingStore.getState().resetRegionDraft();
    expect(useParsingStore.getState().regionDraft).toEqual({ added: [], deleted: [], merged: [] });
  });

  it('退出编辑模式清空多选与草稿（本地预览不落库）', () => {
    const st = useParsingStore.getState();
    st.setEditMode(true);
    st.addRegionDraft([0, 0, 50, 50]);
    st.toggleBoxSelect(1);
    useParsingStore.getState().setEditMode(false);
    const s = useParsingStore.getState();
    expect(s.boxSelection).toEqual([]);
    expect(s.regionDraft).toEqual({ added: [], deleted: [], merged: [] });
    expect(s.selectedBlock).toBe(-1);
  });
});

describe('submitStructure（解析前把 regionDraft 提交到 PUT structure）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
    vi.mocked(apiPutStructure).mockClear();
  });

  it('草稿为空→不发请求、直接成功（无框退化路径）', async () => {
    const ok = await useParsingStore.getState().submitStructure();
    expect(ok).toBe(true);
    expect(apiPutStructure).not.toHaveBeenCalled();
  });

  it('三类草稿按 8902 StructureRequest 形状转换后提交，成功后清空草稿', async () => {
    const st = useParsingStore.getState();
    st.addRegionDraft([10, 20, 30, 40]);
    st.deleteRegion(2);
    st.toggleBoxSelect(0);
    st.toggleBoxSelect(1);
    st.mergeSelectedBlocks();
    const ok = await useParsingStore.getState().submitStructure();
    expect(ok).toBe(true);
    expect(apiPutStructure).toHaveBeenCalledWith('b1', 1, {
      adds: [[10, 20, 30, 40]],
      deletes: [{ block_index: 2 }],
      merges: [{ targets: [{ block_index: 0 }, { block_index: 1 }] }],
    });
    expect(useParsingStore.getState().regionDraft).toEqual({ added: [], deleted: [], merged: [] });
  });

  it('提交失败→返回 false 并写 jobError，草稿保留供重试', async () => {
    vi.mocked(apiPutStructure).mockRejectedValueOnce(new Error('无生效版本'));
    const st = useParsingStore.getState();
    st.addRegionDraft([0, 0, 5, 5]);
    const ok = await useParsingStore.getState().submitStructure();
    expect(ok).toBe(false);
    expect(useParsingStore.getState().jobError).toMatch(/结构意图提交失败/);
    expect(useParsingStore.getState().regionDraft.added).toEqual([[0, 0, 5, 5]]);
  });

  it('切页清空多选与草稿、保留版式偏好', async () => {
    useParsingStore.setState({ typography: { ...DEFAULT_TYPOGRAPHY, bodyFont: 'KaiTi' } });
    const st = useParsingStore.getState();
    st.addRegionDraft([0, 0, 50, 50]);
    st.toggleBoxSelect(1);
    await useParsingStore.getState().loadPage(2);
    const s = useParsingStore.getState();
    expect(s.boxSelection).toEqual([]);
    expect(s.regionDraft).toEqual({ added: [], deleted: [], merged: [] });
    expect(s.typography.bodyFont).toBe('KaiTi');
  });
});

describe('画框模式与右键删除（REQ-098 W8：drawMode / deleteRegion）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
  });

  it('setDrawMode 开合；切页与退出编辑模式自动关', async () => {
    useParsingStore.getState().setEditMode(true);
    useParsingStore.getState().setDrawMode(true);
    expect(useParsingStore.getState().drawMode).toBe(true);
    await useParsingStore.getState().loadPage(2);
    expect(useParsingStore.getState().drawMode).toBe(false);
    useParsingStore.getState().setDrawMode(true);
    useParsingStore.getState().setEditMode(false);
    expect(useParsingStore.getState().drawMode).toBe(false);
  });
});

describe('整页确认（REQ-098 W8：confirmPageBlocks 批量落 verdict=ok）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
    useParsingStore.setState({
      edits: {
        'b1:1:0': {
          edit_id: 'e0', book_id: 'b1', page_no: 1, block_index: 0, block_type: 'paragraph',
          verdict: 'bad', note: '备注', corrected_text: '旧文', corrected_bbox: null,
        },
      },
    });
  });

  it('未确认块批量 ok（保留既有修正字段）；编辑中块跳过；已 ok 块不重复提交', async () => {
    const { putBlockEdit } = await import('../api/axiom');
    const r = await useParsingStore.getState().confirmPageBlocks(3, 1);
    const calls = vi.mocked(putBlockEdit).mock.calls;
    expect(calls.map((c) => c[2])).toEqual([0, 2]);
    expect(calls[0][3]).toEqual({ corrected_text: '旧文', note: '备注', verdict: 'ok' });
    expect(calls[1][3]).toEqual({ verdict: 'ok' });
    expect(r).toEqual({ confirmed: 2, skipped: 1 });
    expect(useParsingStore.getState().edits['b1:1:2']?.verdict).toBe('ok');
  });

  it('skipIndex=-1：全部未确认块提交', async () => {
    const { putBlockEdit } = await import('../api/axiom');
    vi.mocked(putBlockEdit).mockClear();
    const r = await useParsingStore.getState().confirmPageBlocks(2, -1);
    expect(r.confirmed).toBe(2);
    expect(r.skipped).toBe(0);
  });
});

/** 生效类型的唯一源在 8902 读侧（PM-5 覆盖层）：改判保存后重取页数据，本地不自建类型合并腿 */
describe('块类型改判后的页读数刷新（REQ-142 W5）', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
  });

  it('带 corrected_type 的保存成功 → 重取当前页并把改判行入账', async () => {
    const { getBookPage, putBlockEdit } = await import('../api/axiom');
    vi.mocked(putBlockEdit).mockClear();
    vi.mocked(getBookPage).mockClear();
    const ok = await useParsingStore.getState().submitEdit(1, { corrected_type: 'header' });
    expect(ok).toBe(true);
    expect(useParsingStore.getState().edits['b1:1:1']?.corrected_type).toBe('header');
    await new Promise((r) => { setTimeout(r, 0); });
    expect(getBookPage).toHaveBeenCalledWith('b1', 1);
  });

  it('普通文字修正不触发整页重取（既有编辑态回显腿不变）', async () => {
    const { getBookPage, putBlockEdit } = await import('../api/axiom');
    vi.mocked(putBlockEdit).mockClear();
    vi.mocked(getBookPage).mockClear();
    await useParsingStore.getState().submitEdit(0, { corrected_text: '新文' });
    await new Promise((r) => { setTimeout(r, 0); });
    expect(getBookPage).not.toHaveBeenCalled();
  });
});


describe('fetchTree 降级来源（DEFECT-015 S3：两种空态可区分）', () => {
  beforeEach(() => {
    reset();
  });

  it('共享表为空：tree 为空数组，treeSources 标 empty 且 8902 在线', async () => {
    const { getParsingTree } = await import('../api/axiom');
    vi.mocked(getParsingTree).mockResolvedValueOnce({
      nodes: [],
      sources: { shared_tables: 'empty', axiom_flow: 'ok' },
    } as never);

    await useParsingStore.getState().fetchTree();

    const s = useParsingStore.getState();
    expect(s.tree).toEqual([]);
    expect(s.treeSources).toEqual({ shared_tables: 'empty', axiom_flow: 'ok' });
  });

  it('8902 离线：领域→课程节点照常出，treeSources 标 offline', async () => {
    const { getParsingTree } = await import('../api/axiom');
    vi.mocked(getParsingTree).mockResolvedValueOnce({
      nodes: [{ key: 'domain:math', type: 'domain', title: '数学', children: [] }],
      sources: { shared_tables: 'ok', axiom_flow: 'offline' },
    } as never);

    await useParsingStore.getState().fetchTree();

    const s = useParsingStore.getState();
    expect(s.tree.map((n) => n.title)).toEqual(['数学']);
    expect(s.treeSources?.axiom_flow).toBe('offline');
  });
});

/**
 * 任务回填与终态（2026-11-07：行2 三色进度条的数据源）
 * - 最近一次「全本任务」（pages 缺省）供条展示，终态也回填，重开不漏；
 * - partial／interrupted 是 AF 终态（ADR 0007 决定 1），轮询必须停，否则每 2s 空转。
 */
describe('解析任务回填与终态', () => {
  beforeEach(() => {
    localStorage.clear();
    reset();
    vi.clearAllMocks();
  });

  it('openWorkbench 回填最近一次全本任务（终态也回填），且不续轮询', async () => {
    vi.mocked(apiListParseJobs).mockResolvedValueOnce({
      jobs: [
        { id: 'js', book_id: 'b1', pages: [3], status: 'completed', progress: { parsed: 1, total: 1 } },
        { id: 'jf', book_id: 'b1', pages: null, status: 'partial', progress: { parsed: 12, total: 20, failed: 5 } },
      ] as ParseJob[],
      total: 2, limit: 50, offset: 0,
    });

    await useParsingStore.getState().openWorkbench('b1', 1);

    const s = useParsingStore.getState();
    expect(s.lastFullJob?.id).toBe('jf');
    expect(s.activeJob).toBeNull();
    expect(apiGetParseJob).not.toHaveBeenCalled();
  });

  it('openWorkbench 见到在飞任务 → activeJob 回填并续轮询（防重复建任务不变）', async () => {
    vi.mocked(apiListParseJobs).mockResolvedValueOnce({
      jobs: [{ id: 'j5', book_id: 'b1', pages: null, status: 'running', progress: { parsed: 2, total: 20 } }] as ParseJob[],
      total: 1, limit: 50, offset: 0,
    });
    vi.mocked(apiGetParseJob).mockResolvedValueOnce({
      id: 'j5', book_id: 'b1', status: 'running', progress: { parsed: 3, total: 20 },
    } as ParseJob);

    await useParsingStore.getState().openWorkbench('b1', 1);

    const s = useParsingStore.getState();
    expect(s.activeJob?.id).toBe('j5');
    expect(s.lastFullJob?.id).toBe('j5');
    useParsingStore.getState().clearCompare(); // 作废轮询令牌，收掉 2s 定时器
  });

  it.each(['partial', 'interrupted'] as const)('pollJob：%s 是终态，停止轮询并回写任务', async (status) => {
    vi.useFakeTimers();
    try {
      vi.mocked(apiCreateParseJob).mockResolvedValueOnce({
        id: 'j2', book_id: 'b1', status: 'running', progress: { parsed: 1, total: 20 },
      } as ParseJob);
      vi.mocked(apiGetParseJob).mockResolvedValueOnce({
        id: 'j2', book_id: 'b1', pages: null, status, progress: { parsed: 1, total: 20, failed: 19 },
      } as ParseJob);

      await useParsingStore.getState().createParseJob(undefined, 'b1');
      await vi.advanceTimersByTimeAsync(10);
      expect(useParsingStore.getState().activeJob?.status).toBe(status);

      await vi.advanceTimersByTimeAsync(2500);
      expect(apiGetParseJob).toHaveBeenCalledTimes(1);
    } finally {
      vi.useRealTimers();
    }
  });
});
