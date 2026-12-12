/**
 * 文档解析管理 store（G 轮单屏：左书目树纯选择 + 右对照工作台）
 * 设计：docs/design/parsing-ui.md §4（2026-09-20 单屏回调定稿）
 * - 数据源：/parsing/tree（左树）、/books + /books/sync（顶部单一「刷新」含同步书目）、
 *   /books/{id}/ingest、/books/{id}/pages/{no}、/edit（块编辑门面）、
 *   /parse-jobs（单页/全本 + 轮询）
 * - 独立降级：8900 不可达 → error（整体）；8902 离线（503）→ dataError（视图级），互不拖累
 */
import { create } from 'zustand';
import {
  createParseJob, getBook, getBookPage, getPageEdits, getParsingTree, getParseJob,
  ingestBook as apiIngestBook, listBooks, listPageStates, listParseJobs, putBlockEdit, putStructure as apiPutStructure, syncBooks,
} from '../api/axiom';
import { ApiError } from '../api/client';
import type { BlockEdit, BlockEditInput, BookMeta, PageData, ParseJob, ParsingTreeNode, ParsingTreeSources, RegionRecord, StructureRequest } from '../api/axiom';
import {
  loadTypographyPrefs,
  type TypographyPrefs,
} from '../components/parsing/typography';
import { confirmInput } from '../components/parsing/blocks';
import type { BBox } from '../components/parsing/regions';

export type { ParsingTreeNode, ParsingTreeSources } from '../api/axiom';

export type ScrollMode = 'single' | 'continuous';
export type RenderMode = 'stream' | 'layout';
/** 编辑口径：左=框图几何（拉伸/移动/新框/删/合），右=内容替换（parsing-ui §5/§10） */
export type EditPane = 'box' | 'content';
/** 框图本地预览草稿（REQ-181 起经 PUT structure 落库；`redeclared`＝按框重标过的块下标，用于成对撤稿） */
export interface RegionDraft {
  added: BBox[];
  deleted: number[];
  merged: number[][];
  /** 「按框重标」生成的 added 新框对应的旧块下标（restore 时成对撤出；普通 add 不入此列） */
  redeclared?: number[];
}

/** 单页加载态（连续滚动模式多页缓存） */
export interface PageEntry {
  data: PageData | null;
  /** 该页已有解析产物（页数据 200；404=未解析，非错误） */
  parsed: boolean;
  loading: boolean;
  error: string | null;
}

export const editKey = (bookId: string, pageNo: number, blockIndex: number) =>
  `${bookId}:${pageNo}:${blockIndex}`;

const EMPTY_PAGE: PageEntry = { data: null, parsed: false, loading: false, error: null };

function errText(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}

/** 错误归类：offline=8900 不可达（整体错误）；503=8902/上游不可用（数据降级）；其余=普通错误 */
function classifyError(e: unknown): { error: string | null; dataError: string | null } {
  if (e instanceof ApiError && e.status === 503) return { error: null, dataError: errText(e) };
  return { error: errText(e), dataError: null };
}

export interface ParsingStore {
  // 书目数据（标题行同步/刷新；树数据经 fetchTree 单拉）
  books: BookMeta[];
  booksLoading: boolean;
  tree: ParsingTreeNode[];
  /** 左树降级来源（8900 信封 sources）；未取到或请求失败时为 null */
  treeSources: ParsingTreeSources | null;
  treeLoading: boolean;
  treeError: string | null;
  // 全局降级
  error: string | null;
  dataError: string | null;
  syncing: boolean;
  syncMessage: string | null;
  syncError: string | null;
  // 对照工作台选中（右栏；树点击/URL 恢复写入）
  compareBookId: string | null;
  compareBook: BookMeta | null;
  comparePageNo: number;
  pages: Record<number, PageEntry>;
  selectedBlock: number;
  editMode: boolean;
  // 编辑工作台（§5：口径 / 框图多选 / 本地草稿 / 版式偏好）
  editPane: EditPane;
  boxSelection: number[];
  regionDraft: RegionDraft;
  /** 已声明结构意图的会话内回执（REQ-181 W3 降级形态：GET 读回端点落地前以 PUT 响应持有；键＝页码） */
  declaredRegions: Record<number, RegionRecord[]>;
  /** 画框模式（§4.6 框图修改「新增」开关）：开启时空白拖拽才画新框 */
  drawMode: boolean;
  typography: TypographyPrefs;
  // 工作台视图选项（§7 顶栏；engine 不设选择，走服务端默认；G 轮裁决无视图模式切换）
  scrollMode: ScrollMode;
  renderMode: RenderMode;
  syncScroll: boolean;
  // 解析任务
  activeJob: ParseJob | null;
  /** 最近一次全本任务（pages 缺省；终态也保留）：行2 三色进度条的读数源 */
  lastFullJob: ParseJob | null;
  jobError: string | null;
  /** 提交闸门：POST /parse-jobs 在途即 true，按钮禁用防连点重复建任务（与 ingestBusy 同口径） */
  jobSubmitting: boolean;
  ingestBusy: Record<string, boolean>;
  // 编辑
  edits: Record<string, BlockEdit>;
  editSubmitting: boolean;
  // 动作
  fetchBooks: (syncFirst?: boolean) => Promise<void>;
  fetchTree: () => Promise<void>;
  openWorkbench: (bookId: string, pageNo?: number, seed?: BookMeta) => Promise<void>;
  loadPage: (pageNo: number) => Promise<void>;
  ensurePage: (pageNo: number) => Promise<void>;
  gotoPage: (delta: number) => void;
  setScrollMode: (m: ScrollMode) => void;
  setRenderMode: (m: RenderMode) => void;
  setSyncScroll: (on: boolean) => void;
  selectBlock: (index: number) => void;
  setEditMode: (on: boolean) => void;
  setEditPane: (pane: EditPane) => void;
  setDrawMode: (on: boolean) => void;
  toggleBoxSelect: (index: number) => void;
  addRegionDraft: (bbox: BBox) => void;
  deleteRegion: (blockIndex: number) => void;
  restoreDeletedRegion: (blockIndex: number) => void;
  /** 按框重标（REQ-181 裁决①）：有 bbox 的块 → delete 旧块草稿 + 同几何 add 新框草稿 */
  redeclareRegion: (blockIndex: number, bbox: BBox) => void;
  mergeSelectedBlocks: () => void;
  resetRegionDraft: () => void;
  ingestBook: (bookId: string) => Promise<void>;
  createParseJob: (pages?: number[], bookId?: string) => Promise<void>;
  /** 未解析/失败页清单（可读作用域内无可读产物的页；8902 不可达时退回最近全本 failed_pages） */
  fetchPendingPages: (bookId?: string) => Promise<number[]>;
  submitEdit: (blockIndex: number, input: BlockEditInput) => Promise<boolean>;
  /** 解析前把本地 regionDraft 提交到 PUT structure（页级意图全量声明）；空草稿直返 true 不发请求 */
  submitStructure: () => Promise<boolean>;
  confirmPageBlocks: (blockCount: number, skipIndex: number) => Promise<{ confirmed: number; skipped: number }>;
  clearCompare: () => void;
}

/** 任务轮询令牌（新任务/退出工作台即作废） */
let pollToken = 0;

/** 全本任务（pages 缺省）：只有它才代表书级解析进度；单页任务的 total 只是页子集大小 */
const isFullBookJob = (job: ParseJob) => !job.pages || job.pages.length === 0;

/** AF 四终态（ADR 0007 决定 1）：partial/interrupted 同样不会再有进展，必须停轮询 */
const isTerminalJob = (job: ParseJob) =>
  job.status === 'completed' || job.status === 'partial' || job.status === 'failed' || job.status === 'interrupted';

export const useParsingStore = create<ParsingStore>((set, get) => {
  const setPage = (pageNo: number, patch: Partial<PageEntry>) =>
    set((s) => ({ pages: { ...s.pages, [pageNo]: { ...EMPTY_PAGE, ...s.pages[pageNo], ...patch } } }));

  /** 拉取一页（404=未解析不算错误）；连续模式预取与单页共用 */
  const fetchPage = async (bookId: string, pageNo: number) => {
    setPage(pageNo, { loading: true, error: null });
    const [data, err] = await getBookPage(bookId, pageNo)
      .then((d) => [d, null] as const)
      .catch((e) => [null, e] as const);
    const unparsed = err instanceof ApiError && err.status === 404;
    setPage(pageNo, {
      data: data ?? null,
      parsed: Boolean(data),
      loading: false,
      error: err && !unparsed ? errText(err) : null,
    });
  };

  /** 轮询至任务终态：完成即刷新当前页 + 回写行进度 */
  const pollJob = async (jobId: string) => {
    const token = ++pollToken;
    for (;;) {
      const job = await getParseJob(jobId).catch(() => null);
      if (token !== pollToken || !job) return;
      set({ activeJob: job, ...(isFullBookJob(job) ? { lastFullJob: job } : {}) });
      if (isTerminalJob(job)) {
        if (job.status === 'failed') set({ jobError: job.error ?? job.progress?.error ?? '解析任务失败' });
        const s = get();
        if (s.compareBookId) {
          const detail = await getBook(s.compareBookId).catch(() => null);
          if (token !== pollToken) return;
          if (detail) set({ compareBook: detail, books: s.books.map((b) => (b.book_id === s.compareBookId ? { ...b, ...detail } : b)) });
          void fetchPage(s.compareBookId, s.comparePageNo);
        }
        return;
      }
      await new Promise((r) => setTimeout(r, 2000));
      if (token !== pollToken) return;
    }
  };

  return {
    books: [],
    booksLoading: false,
    tree: [],
    treeSources: null,
    treeLoading: false,
    treeError: null,
    error: null,
    dataError: null,
    syncing: false,
    syncMessage: null,
    syncError: null,
    compareBookId: null,
    compareBook: null,
    comparePageNo: 1,
    pages: {},
    selectedBlock: -1,
    editMode: false,
    editPane: 'box',
    boxSelection: [],
    regionDraft: { added: [], deleted: [], merged: [] },
    declaredRegions: {},
    drawMode: false,
    typography: loadTypographyPrefs(),
    scrollMode: 'single',
    renderMode: 'stream',
    syncScroll: true,
    activeJob: null,
    lastFullJob: null,
    jobError: null,
    jobSubmitting: false,
    ingestBusy: {},
    edits: {},
    editSubmitting: false,

    fetchBooks: async (syncFirst = false) => {
      if (get().booksLoading) return;
      set({ booksLoading: true });
      if (syncFirst) {
        set({ syncing: true, syncError: null, syncMessage: null });
        const [sync, syncErr] = await syncBooks().then((r) => [r, null] as const).catch((e) => [null, e] as const);
        set({
          syncing: false,
          syncMessage: sync ? `已同步 ${sync.synced} 本新书目（更新 ${sync.updated}）` : null,
          syncError: syncErr ? errText(syncErr) : null,
        });
      }
      const [rows, err] = await listBooks().then((r) => [r, null] as const).catch((e) => [null, e] as const);
      set({
        books: rows ?? get().books,
        ...(err ? classifyError(err) : { error: null, dataError: null }),
        booksLoading: false,
      });
    },

    fetchTree: async () => {
      if (get().treeLoading) return;
      set({ treeLoading: true, treeError: null });
      const [env, err] = await getParsingTree().then((t) => [t, null] as const).catch((e) => [null, e] as const);
      set({
        tree: env?.nodes ?? [],
        treeSources: env?.sources ?? null,
        ...(err ? { treeError: errText(err), ...classifyError(err) } : {}),
        treeLoading: false,
      });
    },

    openWorkbench: async (bookId, pageNo = 1, seed) => {
      ++pollToken; // 作废旧任务轮询
      set({
        compareBookId: bookId,
        compareBook: seed ?? get().books.find((b) => b.book_id === bookId) ?? null,
        comparePageNo: pageNo,
        pages: {},
        selectedBlock: -1,
        boxSelection: [],
        regionDraft: { added: [], deleted: [], merged: [] },
        declaredRegions: {},
        drawMode: false,
        activeJob: null,
        lastFullJob: null,
        jobError: null,
        edits: {},
      });
      const detail = await getBook(bookId).catch(() => null);
      if (detail && get().compareBookId === bookId) set({ compareBook: detail });
      // 一次全量列表兼顾两件事：① 防重闸门·重开恢复（有非终态任务即回填并续轮询，
      // 否则重开后 activeJob=null，可重复建任务压垮本地模型）；② 行2 三色条的读数源
      // ＝最近一次全本任务（终态也回填，重开仍看得见上次解析的成败构成）。
      const list = await listParseJobs(bookId).catch(() => null);
      const jobs = list?.jobs ?? [];
      const runningJob = jobs.find((j) => j.status === 'queued' || j.status === 'running') ?? null;
      const lastFull = jobs.find(isFullBookJob) ?? null;
      if (get().compareBookId === bookId) set({ lastFullJob: lastFull });
      if (runningJob && get().compareBookId === bookId) {
        set({ activeJob: runningJob });
        void pollJob(String(runningJob.id));
      }
      await get().loadPage(pageNo);
    },

    loadPage: async (pageNo) => {
      const { compareBookId, pages } = get();
      if (!compareBookId) return;
      const entry = pages[pageNo];
      if (entry?.loading) return;
      const prevPageNo = get().comparePageNo; // 先取旧页码：下方 set 已换页，再读 get() 就错位了
      set({ comparePageNo: pageNo, selectedBlock: -1, boxSelection: [], drawMode: false, regionDraft: { added: [], deleted: [], merged: [] } });
      // REQ-181：声明回执按页隔离——离开旧页即清其声明（会话内降级口径，GET 端点落地前不跨页保留）
      set((s) => {
        if (s.declaredRegions[prevPageNo] === undefined) return {};
        const declared = { ...s.declaredRegions };
        delete declared[prevPageNo];
        return { declaredRegions: declared };
      });
      await fetchPage(compareBookId, pageNo);
      if (get().compareBookId === compareBookId) {
        const list = await getPageEdits(compareBookId, pageNo).catch(() => null);
        if (list && get().compareBookId === compareBookId && get().comparePageNo === pageNo) {
          set((s) => {
            const edits = { ...s.edits };
            for (const e of list) edits[editKey(compareBookId, pageNo, e.block_index)] = e;
            return { edits };
          });
        }
      }
    },

    ensurePage: async (pageNo) => {
      const { compareBookId, pages } = get();
      if (!compareBookId) return;
      if (pages[pageNo]) return;
      setPage(pageNo, EMPTY_PAGE); // 占位防并发重复拉取
      await fetchPage(compareBookId, pageNo);
    },

    gotoPage: (delta) => {
      const s = get();
      const total = s.compareBook?.page_count ?? 1;
      const next = Math.min(Math.max(s.comparePageNo + delta, 1), Math.max(total, 1));
      if (next !== s.comparePageNo) void s.loadPage(next);
    },

    setScrollMode: (m) => set({ scrollMode: m }),
    setRenderMode: (m) => set({ renderMode: m }),
    setSyncScroll: (on) => set({ syncScroll: on }),
    selectBlock: (index) => set({ selectedBlock: index }),
    setEditMode: (on) => set(on
      ? { editMode: true }
      : {
        editMode: false,
        selectedBlock: -1,
        boxSelection: [],
        regionDraft: { added: [], deleted: [], merged: [] },
        drawMode: false,
      }),
    setEditPane: (pane) => set((s) => ({ editPane: pane, drawMode: pane === 'box' ? s.drawMode : false })),
    setDrawMode: (on) => set({ drawMode: on }),
    toggleBoxSelect: (index) => set((s) => ({
      boxSelection: s.boxSelection.includes(index)
        ? s.boxSelection.filter((i) => i !== index)
        : [...s.boxSelection, index],
    })),
    addRegionDraft: (bbox) => set((s) => ({ regionDraft: { ...s.regionDraft, added: [...s.regionDraft.added, bbox] } })),
    deleteRegion: (blockIndex) => set((s) => ({
      regionDraft: { ...s.regionDraft, deleted: Array.from(new Set([...s.regionDraft.deleted, blockIndex])) },
      boxSelection: s.boxSelection.filter((i) => i !== blockIndex),
      selectedBlock: s.selectedBlock === blockIndex ? -1 : s.selectedBlock,
    })),
    restoreDeletedRegion: (blockIndex) => set((s) => ({
      regionDraft: {
        ...s.regionDraft,
        deleted: s.regionDraft.deleted.filter((i) => i !== blockIndex),
        // 恢复＝同时撤出「按框重标」放在同位的新框（REQ-181 裁决①：重标＝delete+add 成对意图）
        added: s.regionDraft.redeclared?.includes(blockIndex)
          ? s.regionDraft.added.filter((_, i) => i !== (s.regionDraft.redeclared ?? []).indexOf(blockIndex))
          : s.regionDraft.added,
        redeclared: (s.regionDraft.redeclared ?? []).filter((i) => i !== blockIndex),
      },
    })),
    redeclareRegion: (blockIndex, bbox) => set((s) => {
      if (s.regionDraft.redeclared?.includes(blockIndex)) return {}; // 同框重复重标不重复入草稿
      return {
        regionDraft: {
          ...s.regionDraft,
          deleted: Array.from(new Set([...s.regionDraft.deleted, blockIndex])),
          added: [...s.regionDraft.added, bbox],
          redeclared: [...(s.regionDraft.redeclared ?? []), blockIndex],
        },
      };
    }),
    mergeSelectedBlocks: () => set((s) => (s.boxSelection.length >= 2
      ? {
        regionDraft: { ...s.regionDraft, merged: [...s.regionDraft.merged, [...s.boxSelection]] },
        boxSelection: [],
        selectedBlock: -1,
      }
      : {})),
    resetRegionDraft: () => set({ regionDraft: { added: [], deleted: [], merged: [] } }),

    ingestBook: async (bookId) => {
      if (get().ingestBusy[bookId]) return;
      set((s) => ({ ingestBusy: { ...s.ingestBusy, [bookId]: true }, jobError: null }));
      const [res, err] = await apiIngestBook(bookId).then((r) => [r, null] as const).catch((e) => [null, e] as const);
      set((s) => ({ ingestBusy: { ...s.ingestBusy, [bookId]: false } }));
      if (err) {
        set({ jobError: `书页入库失败：${errText(err)}` });
        return;
      }
      set((s) => ({
        books: s.books.map((b) => (b.book_id === bookId ? { ...b, ...(res as object) } : b)),
        compareBook: s.compareBook?.book_id === bookId ? { ...s.compareBook, ...(res as object) } : s.compareBook,
      }));
      if (get().compareBookId === bookId) {
        set({ pages: {} });
        await get().loadPage(get().comparePageNo);
      }
    },

    createParseJob: async (pages, bookIdArg) => {
      const s = get();
      const bookId = bookIdArg ?? s.compareBookId;
      if (!bookId) return;
      if (s.jobSubmitting) return;
      if (s.activeJob && (s.activeJob.status === 'queued' || s.activeJob.status === 'running')) return;
      set({ jobError: null, jobSubmitting: true });
      const [job, err] = await createParseJob(bookId, pages)
        .then((r) => [r, null] as const)
        .catch((e) => [null, e] as const);
      set({ jobSubmitting: false });
      if (err || !job) {
        set({ jobError: `解析任务提交失败：${errText(err)}` });
        return;
      }
      set({ activeJob: job, ...(isFullBookJob(job) ? { lastFullJob: job } : {}) });
      void pollJob(String(job.id));
    },

    fetchPendingPages: async (bookIdArg) => {
      const bookId = bookIdArg ?? get().compareBookId;
      if (!bookId) return [];
      let pending: number[] | null = null;
      const states = await listPageStates(bookId).catch(() => null);
      if (states) {
        pending = states.pages
          .filter((p) => !(p.status === 'parsed' && p.has_artifact))
          .map((p) => p.page_no);
      }
      const failedPages = get().lastFullJob?.failed_pages ?? [];
      if (pending === null) return [...new Set(failedPages)].sort((a, b) => a - b);
      if (!failedPages.length) return pending;
      // 已由后续页子集任务补齐的失败页不再重解析；交不出交集时按现状缺页处理
      const missing = new Set(pending);
      const retry = failedPages.filter((pageNo) => missing.has(pageNo));
      return retry.length ? retry.sort((a, b) => a - b) : pending;
    },

    submitEdit: async (blockIndex, input) => {
      const s = get();
      const bookId = s.compareBookId;
      const pageNo = s.comparePageNo;
      if (!bookId || s.editSubmitting) return false;
      set({ editSubmitting: true });
      const [record, err] = await putBlockEdit(bookId, pageNo, blockIndex, input)
        .then((r) => [r, null] as const)
        .catch((e) => [null, e] as const);
      set({ editSubmitting: false });
      if (err) {
        set({ jobError: `编辑保存失败：${errText(err)}` });
        return false;
      }
      set((st) => ({ edits: { ...st.edits, [editKey(bookId, pageNo, blockIndex)]: record! } }));
      // 类型改判的生效值由 8902 读侧叠加进块序列：重取本页让版式/流式两态按新类型重排
      if (input.corrected_type !== undefined) void fetchPage(bookId, pageNo);
      return true;
    },

    submitStructure: async () => {
      const s = get();
      const bookId = s.compareBookId;
      const pageNo = s.comparePageNo;
      const draft = s.regionDraft;
      const dirty = draft.added.length + draft.deleted.length + draft.merged.length > 0;
      if (!dirty) return true; // 无框退化路径：不发请求，行为与现状一致
      if (!bookId) {
        set({ jobError: '结构意图提交失败：未选中书目' });
        return false;
      }
      // 前端草稿 → 8902 StructureRequest：删/合用块下标定位，服务端受理时换算几何锚（Q4 归本仓）
      const body: StructureRequest = {
        adds: draft.added,
        deletes: draft.deleted.map((block_index) => ({ block_index })),
        merges: draft.merged.map((group) => ({ targets: group.map((block_index) => ({ block_index })) })),
      };
      const [rows, err] = await apiPutStructure(bookId, pageNo, body)
        .then((r) => [r, null] as const)
        .catch((e) => [null, e] as const);
      if (err || !rows) {
        set({ jobError: `结构意图提交失败：${errText(err)}` });
        return false;
      }
      // REQ-181 W3 降级形态：GET 读回端点落地前，声明回执会话内按页持有（切页/解析完成即清）
      set({
        regionDraft: { added: [], deleted: [], merged: [] }, // 落库成功即撤草稿，避免重复声明叠加
        declaredRegions: { ...get().declaredRegions, [pageNo]: rows },
      });
      return true;
    },

    /**
     * 整页确认（§4.6 解析修正）：本页未判定一致的块逐个落 verdict=ok，
     * 保留该块已有的修正文本/备注/bbox（PUT /edit 为整条替换，须自行合并）。
     * skipIndex = 编辑弹层打开中的块（其未保存编辑不入账），已 ok 块静默跳过。
     */
    confirmPageBlocks: async (blockCount, skipIndex) => {
      const s = get();
      const bookId = s.compareBookId;
      const pageNo = s.comparePageNo;
      if (!bookId) return { confirmed: 0, skipped: blockCount };
      let confirmed = 0;
      let skipped = 0;
      for (let i = 0; i < blockCount; i += 1) {
        if (i === skipIndex) {
          skipped += 1;
          continue;
        }
        const prev = get().edits[editKey(bookId, pageNo, i)];
        if (prev?.verdict === 'ok') continue;
        if (await get().submitEdit(i, confirmInput(prev))) confirmed += 1;
        else skipped += 1;
      }
      return { confirmed, skipped };
    },

    clearCompare: () => {
      ++pollToken;
      set({
        compareBookId: null,
        compareBook: null,
        pages: {},
        selectedBlock: -1,
        boxSelection: [],
        regionDraft: { added: [], deleted: [], merged: [] },
        drawMode: false,
        activeJob: null,
        lastFullJob: null,
        comparePageNo: 1,
      });
    },
  };
});
