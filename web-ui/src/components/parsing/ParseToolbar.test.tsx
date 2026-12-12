/**
 * 顶栏四行重排与动作确认（parsing-ui §8 蓝图 D4，REQ-098 W8，2026-09-28 用户裁决）：
 * 行1 书名独行；行2 动作行（三态文案 + 确认弹窗前置 + 页码导航尾部）；
 * 行3 视图行（编辑模式｜单页/连续｜滚动同步｜流式/版式；**缩放控件已撤销**，W9 追改裁决）；
 * 行4 编辑行（框图修改=新增/合并；解析修正=整页确认+统计）。
 */
import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { App, ConfigProvider } from 'antd';
import ParseToolbar from './ParseToolbar';
import { theme } from '../../theme';
import { mockFetch } from '../../test/setup';
import { useParsingStore } from '../../stores/parsing';
import type { BookMeta, ParseJob } from '../../api/axiom';

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

const mkBook = (extra: Record<string, unknown> = {}): BookMeta =>
  ({
    book_id: 'b1', title: '测试书目甲', display_title: '测试书目甲', author: 'A',
    page_count: 20, sha256: 's', strategy: 'local',
    file_path: 'raw/a.pdf', ingest_status: 'ingested', ...extra,
  }) as BookMeta;

const mkPages = (parsed: boolean) => ({
  1: { data: parsed ? ({ blocks: [] } as never) : null, parsed, loading: false, error: null },
});

const rows = () => Array.from(screen.getByTestId('parse-toolbar').children);

function mount(bk: BookMeta = mkBook(), pageNo = 1, blockCount = 4) {
  return render(
    <ConfigProvider theme={theme}>
      <App><ParseToolbar book={bk} pageNo={pageNo} blockCount={blockCount} /></App>
    </ConfigProvider>,
  );
}

/** 动作确认后的网络链路：POST /parse-jobs 捕获 + 轮询终态 + 页刷新回读 */
function mockJobRoutes(capture: { body?: unknown }, states?: unknown) {
  mockFetch.mockImplementation((url: string, init?: RequestInit) => {
    const m = (init?.method ?? 'GET').toUpperCase();
    if (m === 'POST' && url.includes('/parse-jobs')) {
      capture.body = JSON.parse(String(init?.body));
      return Promise.resolve(json({ id: 'j1', book_id: 'b1', status: 'queued', progress: { parsed: 0, total: 1 } }));
    }
    if (url.includes('/parse-jobs/j1')) return Promise.resolve(json({ id: 'j1', book_id: 'b1', status: 'completed', progress: { parsed: 1, total: 1 } }));
    if (url.includes('/books/b1/ingest')) return Promise.resolve(json({ book_id: 'b1', page_count: 20, ingest_status: 'ingested' }));
    if (/\/books\/b1\/pages(\?|$)/.test(url) && states !== undefined) {
      return Promise.resolve(states instanceof Response ? states : json(states));
    }
    if (url.includes('/pages/1/edits')) return Promise.resolve(json([]));
    if (url.includes('/pages/1')) return Promise.resolve(json({ page_no: 1, blocks: [] }));
    if (/\/books\/b1(\?|$)/.test(url)) return Promise.resolve(json(mkBook()));
    return Promise.reject(new TypeError(`no route: ${m} ${url}`));
  });
}

/** 逐页状态清单的 20 页载荷：前 done 页可读，其余按失败/未解析给定 */
const statesWith = (done: number, failed: number[] = []) => ({
  book_id: 'b1', job_id: 'jv', scope: 'active', total: 20,
  pages: Array.from({ length: 20 }, (_, i) => {
    const pageNo = i + 1;
    return pageNo <= done
      ? { page_no: pageNo, status: 'parsed', has_artifact: true, error: '', edit_count: 0 }
      : { page_no: pageNo, status: failed.includes(pageNo) ? 'failed' : 'pending', has_artifact: false, error: '', edit_count: 0 };
  }),
});

async function clickConfirm(user: ReturnType<typeof userEvent.setup>) {
  const ok = await screen.findByRole('button', { name: /确\s*认/ });
  await user.click(ok);
}

describe('ParseToolbar 四行重排（§8 蓝图 D4）', () => {
  beforeEach(() => {
    useParsingStore.setState({
      compareBookId: 'b1', compareBook: mkBook(), comparePageNo: 1, pages: mkPages(false),
      selectedBlock: -1, editMode: false, editPane: 'box', boxSelection: [],
      regionDraft: { added: [], deleted: [], merged: [] }, drawMode: false,
      scrollMode: 'single', renderMode: 'stream', syncScroll: true,
      activeJob: null, lastFullJob: null, jobError: null, jobSubmitting: false, ingestBusy: {}, edits: {},
    });
  });

  afterEach(() => {
    cleanup();
    mockFetch.mockReset();
  });

  it('行结构：只读=3 行、行1 仅书名、行2 含页码导航（尾部）、行3 无缩放控件（W9 撤销）', () => {
    mount();
    const r = rows();
    expect(r).toHaveLength(3);
    expect(r[0].textContent).toBe('测试书目甲');
    // 页码导航居行2 尾部（antd InputNumber 的「n / 总数」在 input.value，非 textContent）
    const nav = r[1].lastElementChild as HTMLElement;
    expect(nav.querySelector('input')?.value).toContain('/ 20');
    // 行3=编辑模式｜单页/连续｜滚动同步｜流式/版式；缩放滑杆已按追改裁决撤除
    expect(r[2].textContent).toContain('编辑模式');
    expect(r[2].textContent).not.toContain('缩放');
    expect(r[2].querySelector('.ant-slider')).toBeNull();
  });

  it('版式态不出「排版」钮＝样式面板一并撤（用户裁甲・连面板一起撤，行3 只剩流式／版式一枚切换）', async () => {
    mount();
    const user = userEvent.setup();
    await user.click(await screen.findByText('版式'));
    expect(screen.queryByRole('button', { name: '排版' })).toBeNull();
    expect(screen.queryByRole('button', { name: '版式样式面板' })).toBeNull();
    // 面板三控制（正文字体／正文字号／显示页眉页脚）不再有界面入口
    expect(document.querySelector('.ant-popover')).toBeNull();
    expect(screen.queryByText('正文字体')).toBeNull();
  });

  it('开编辑模式=4 行；行4（框图修改）=新增/合并两动作钮，无「删除选中」「保存框图修改」', async () => {
    mount();
    const user = userEvent.setup();
    await user.click(document.querySelector<HTMLElement>('[aria-label="编辑模式开关"]')!);
    expect(rows()).toHaveLength(4);
    const row4 = rows()[3];
    expect(row4.textContent).toContain('框图修改');
    expect(row4.querySelector('button')!.parentElement).toBeTruthy();
    expect(screen.getByRole('button', { name: /新\s*增/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /合\s*并/ })).toBeDisabled();
    expect(screen.queryByRole('button', { name: '删除选中' })).toBeNull();
    expect(screen.queryByRole('button', { name: '保存框图修改' })).toBeNull();
  });

  it('行4（解析修正）=整页确认 + 审阅统计', async () => {
    mount();
    const user = userEvent.setup();
    await user.click(document.querySelector<HTMLElement>('[aria-label="编辑模式开关"]')!);
    await user.click(await screen.findByText('解析修正'));
    expect(screen.getByRole('button', { name: '整页确认' })).toBeInTheDocument();
    expect(screen.getByText(/已判定 \d+ \/ 共 4 块/)).toBeInTheDocument();
  });

  it('未解析页→「解析本页」点击先弹确认，确认后才 POST pages:[1]', async () => {
    const capture: { body?: unknown } = {};
    mockJobRoutes(capture);
    mount();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析本页' }));
    expect(await screen.findByText(/识别第 1 页并生成块/)).toBeInTheDocument();
    expect(capture.body).toBeUndefined(); // 未确认不发任务
    await clickConfirm(user);
    await waitFor(() => expect(capture.body).toEqual({ book_id: 'b1', pages: [1] }));
  });

  it('有框图草稿→点解析本页先提交 structure，失败则中止且不发 parse-jobs', async () => {
    const capture: { body?: unknown } = {};
    mockFetch.mockImplementation((url: string, init?: RequestInit) => {
      const m = (init?.method ?? 'GET').toUpperCase();
      if (m === 'PUT' && url.includes('/structure')) {
        capture.body = JSON.parse(String(init?.body));
        return Promise.resolve(json([]));
      }
      if (m === 'POST' && url.includes('/parse-jobs')) {
        return Promise.resolve(json({ id: 'j1', status: 'queued', progress: { parsed: 0, total: 1 } }));
      }
      if (url.includes('/parse-jobs/j1')) return Promise.resolve(json({ id: 'j1', status: 'completed', progress: { parsed: 1, total: 1 } }));
      if (/\/books\/b1(\?|$)/.test(url)) return Promise.resolve(json(mkBook()));
      if (url.includes('/pages/1')) return Promise.resolve(json({ page_no: 1, blocks: [] }));
      return Promise.reject(new TypeError(`no route: ${m} ${url}`));
    });
    useParsingStore.setState({ regionDraft: { added: [[1, 2, 3, 4]], deleted: [], merged: [] } });
    mount();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析本页' }));
    await clickConfirm(user);
    await waitFor(() => expect(capture.body).toEqual({ adds: [[1, 2, 3, 4]], deletes: [], merges: [] }));
    expect(useParsingStore.getState().regionDraft).toEqual({ added: [], deleted: [], merged: [] });
  });

  it('structure 提交失败→jobError 提示且 parse-jobs 未发', async () => {
    let posted = false;
    mockFetch.mockImplementation((url: string, init?: RequestInit) => {
      const m = (init?.method ?? 'GET').toUpperCase();
      if (m === 'PUT' && url.includes('/structure')) return Promise.resolve(json({ detail: '无生效版本' }, 404));
      if (m === 'POST' && url.includes('/parse-jobs')) { posted = true; return Promise.resolve(json({ id: 'j1' })); }
      return Promise.reject(new TypeError(`no route: ${m} ${url}`));
    });
    useParsingStore.setState({ regionDraft: { added: [[1, 2, 3, 4]], deleted: [], merged: [] } });
    mount();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析本页' }));
    await clickConfirm(user);
    await waitFor(() => expect(useParsingStore.getState().jobError).toMatch(/结构意图提交失败/));
    expect(posted).toBe(false);
  });

  it('REQ-181 确认门：草稿非空→弹窗文案按框图重析分流（N 个框/未框不再成块），确认后先 structure 后 parse-jobs', async () => {
    const capture: { body?: unknown } = {};
    let structureSeen = false;
    mockFetch.mockImplementation((url: string, init?: RequestInit) => {
      const m = (init?.method ?? 'GET').toUpperCase();
      if (m === 'PUT' && url.includes('/structure')) {
        structureSeen = true;
        return Promise.resolve(json([
          { region_id: 'rgn-a', op: 'add', page_no: 1, bbox: [1, 2, 3, 4], anchor_bbox: null, members: [], kind: 'add', note: '' },
        ]));
      }
      if (m === 'POST' && url.includes('/parse-jobs')) {
        capture.body = JSON.parse(String(init?.body));
        return Promise.resolve(json({ id: 'j1', status: 'queued', progress: { parsed: 0, total: 1 } }));
      }
      if (url.includes('/parse-jobs/j1')) return Promise.resolve(json({ id: 'j1', status: 'completed', progress: { parsed: 1, total: 1 } }));
      if (/\/books\/b1(\?|$)/.test(url)) return Promise.resolve(json(mkBook()));
      if (url.includes('/pages/1')) return Promise.resolve(json({ page_no: 1, blocks: [] }));
      return Promise.reject(new TypeError(`no route: ${m} ${url}`));
    });
    useParsingStore.setState({
      regionDraft: { added: [[1, 2, 3, 4]], deleted: [0], merged: [] },
    });
    mount();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析本页' }));
    // 确认门文案：点出框数与「未框不再成块」警示（页级全有全无必须让管理员知情）
    // JSX 插值会把整句拆成多个文本节点，按单节点内的稳定子串匹配
    expect(await screen.findByText(/个确认框重新识别/)).toBeInTheDocument();
    expect(screen.getByText(/未框区域将不再成块/)).toBeInTheDocument();
    expect(screen.getByText(/个删除或并块意图/)).toBeInTheDocument();
    await clickConfirm(user);
    await waitFor(() => expect(structureSeen).toBe(true));
    await waitFor(() => expect(capture.body).toEqual({ book_id: 'b1', pages: [1] }));
  });

  it('REQ-181 确认门：草稿为空→维持原泛化文案（不引入框数噪音）', async () => {
    mockJobRoutes({});
    mount();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析本页' }));
    expect(await screen.findByText(/识别第 1 页并生成块/)).toBeInTheDocument();
    expect(screen.queryByText(/未框区域将不再成块/)).toBeNull();
  });

  it('已解析页→文案「重新解析本页」且确认文案含覆盖警示', async () => {
    useParsingStore.setState({ pages: mkPages(true) });
    mount();
    expect(screen.getByRole('button', { name: '重新解析本页' })).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '重新解析本页' }));
    expect(await screen.findByText(/覆盖第 1 页现有解析结果/)).toBeInTheDocument();
  });

  it('已入库→「重新书页入库」，确认文案含重渲染覆盖警示', async () => {
    mockJobRoutes({});
    mount();
    expect(screen.getByRole('button', { name: '重新书页入库' })).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '重新书页入库' }));
    expect(await screen.findByText(/重渲染并覆盖全部页图/)).toBeInTheDocument();
    await clickConfirm(user);
    await waitFor(() => expect(mockFetch.mock.calls.some((c) => String(c[0]).includes('/ingest'))).toBe(true));
  });

  it('部分完成（0<pages_done<总）→「解析全部未完成页」可点，按逐页状态只提交未解析/失败页', async () => {
    const capture: { body?: unknown } = {};
    mockJobRoutes(capture, statesWith(7, [8, 9]));
    mount(mkBook({ pages_done: 7 }));
    expect(screen.getByRole('button', { name: '重新全部解析' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '全本解析' })).toBeNull();
    const btn = screen.getByRole('button', { name: '解析全部未完成页' });
    expect(btn).toBeEnabled();
    const user = userEvent.setup();
    await user.click(btn);
    expect(await screen.findByText(/将解析 13 个未解析\/失败页（当前可读 7 \/ 共 20 页）/)).toBeInTheDocument();
    expect(capture.body).toBeUndefined(); // 未确认不发任务
    await clickConfirm(user);
    await waitFor(() =>
      expect(capture.body).toEqual({ book_id: 'b1', pages: [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20] }),
    );
  });

  it('最近全本 failed_pages 与现状缺页取交集：已由子集任务补齐的失败页不再提交', async () => {
    const capture: { body?: unknown } = {};
    mockJobRoutes(capture, statesWith(18, [19]));
    useParsingStore.setState({
      lastFullJob: {
        id: 'jf', book_id: 'b1', pages: null, status: 'partial',
        progress: { parsed: 15, total: 20, failed: 5 }, failed_pages: [17, 18, 19, 20],
      } as ParseJob,
    });
    mount(mkBook({ pages_done: 18 }));
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析全部未完成页' }));
    expect(await screen.findByText(/将解析 2 个未解析\/失败页/)).toBeInTheDocument();
    await clickConfirm(user);
    await waitFor(() => expect(capture.body).toEqual({ book_id: 'b1', pages: [19, 20] }));
  });

  it('逐页状态接口不可用（8902 离线）→ 退回最近全本 failed_pages', async () => {
    const capture: { body?: unknown } = {};
    mockJobRoutes(capture, new Response('{"detail":"不可达"}', { status: 503, headers: { 'Content-Type': 'application/json' } }));
    useParsingStore.setState({
      lastFullJob: {
        id: 'jf', book_id: 'b1', pages: null, status: 'partial',
        progress: { parsed: 12, total: 20, failed: 3 }, failed_pages: [18, 19, 20],
      } as ParseJob,
    });
    mount(mkBook({ pages_done: 12 }));
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '解析全部未完成页' }));
    expect(await screen.findByText(/将解析 3 个未解析\/失败页/)).toBeInTheDocument();
    await clickConfirm(user);
    await waitFor(() => expect(capture.body).toEqual({ book_id: 'b1', pages: [18, 19, 20] }));
  });

  it('全部完成（pages_done≥总）→「重新全部解析」确认后才 POST（pages 缺省）', async () => {
    const capture: { body?: unknown } = {};
    mockJobRoutes(capture);
    mount(mkBook({ pages_done: 20 }));
    expect(screen.getByRole('button', { name: '重新全部解析' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '解析全部未完成页' })).toBeNull();
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: '重新全部解析' }));
    expect(await screen.findByText(/覆盖全部 20 页/)).toBeInTheDocument();
    await clickConfirm(user);
    await waitFor(() => expect(capture.body).toEqual({ book_id: 'b1' }));
  });

  it('未入库（ingest_status=none）→「书页入库」可点、「解析本页」禁用', () => {
    mount(mkBook({ ingest_status: 'none', pages_done: undefined }));
    expect(screen.getByRole('button', { name: '书页入库' })).toBeEnabled();
    expect(screen.getByRole('button', { name: '解析本页' })).toBeDisabled();
  });
});

/**
 * 行2 三色进度条（2026-11-07 用户令）：开启解析后常驻展示「已完成 X / 总 Y 页」，
 * 绿＝已解析、黄＝失败、灰＝未完成；宽度与在飞进度条同（140px）。
 * 在飞全本任务按轮询实时读数；终态按已解析覆盖（书级 pages_done 与最近全本 parsed 取大），
 * 补满后不再出黄段——单页任务不冒充全本。
 */
describe('ParseToolbar 三色进度条（已完成/失败/未完成）', () => {
  beforeEach(() => {
    useParsingStore.setState({
      compareBookId: 'b1', compareBook: mkBook(), comparePageNo: 1, pages: mkPages(false),
      selectedBlock: -1, editMode: false, editPane: 'box', boxSelection: [],
      regionDraft: { added: [], deleted: [], merged: [] }, drawMode: false,
      scrollMode: 'single', renderMode: 'stream', syncScroll: true,
      activeJob: null, lastFullJob: null, jobError: null, jobSubmitting: false, ingestBusy: {}, edits: {},
    });
  });

  afterEach(() => {
    cleanup();
    mockFetch.mockReset();
  });

  const fullJob = (extra: Partial<ParseJob>): ParseJob =>
    ({ id: 'jf', book_id: 'b1', pages: null, status: 'completed', progress: { parsed: 0, total: 20 }, ...extra }) as ParseJob;

  const seg = (name: string) =>
    screen.getByTestId('parse-progress-bar').querySelector(`[data-testid="${name}"]`) as HTMLElement;

  it('不全则三色：绿=已解析、黄=失败、灰=未完成，文案「已完成 X / 总 Y 页 · 失败 N」', () => {
    useParsingStore.setState({ lastFullJob: fullJob({ status: 'partial', progress: { parsed: 12, total: 20, failed: 5 } }) });
    mount(mkBook({ pages_done: 12 }));
    expect(screen.getByText('已完成 12 / 总 20 页 · 失败 5')).toBeInTheDocument();
    expect(screen.getByTestId('parse-progress-bar').style.width).toBe('140px');
    expect(seg('parse-progress-done').style.width).toBe('60%');
    expect(seg('parse-progress-failed').style.width).toBe('25%');
  });

  it('完成态全绿且不再出「失败」字样', () => {
    useParsingStore.setState({ lastFullJob: fullJob({ progress: { parsed: 20, total: 20, failed: 0 } }) });
    mount(mkBook({ pages_done: 20 }));
    expect(screen.getByText('已完成 20 / 总 20 页')).toBeInTheDocument();
    expect(seg('parse-progress-done').style.width).toBe('100%');
    expect(seg('parse-progress-failed').style.width).toBe('0%');
  });

  it('在飞全本任务实时跟进度（原蓝条撤除，同一枚三色条刷新）', () => {
    const running = fullJob({ status: 'running', progress: { parsed: 3, total: 20, failed: 1 } });
    useParsingStore.setState({ activeJob: running, lastFullJob: running });
    mount(mkBook({ pages_done: 0 }));
    expect(screen.getByText('已完成 3 / 总 20 页 · 失败 1')).toBeInTheDocument();
    expect(seg('parse-progress-done').style.width).toBe('15%');
    expect(seg('parse-progress-failed').style.width).toBe('5%');
    expect(document.querySelector('.ant-progress')).toBeNull();
  });

  it('页子集任务不冒充全本：总页数仍取全书，绿段按书级覆盖计', () => {
    useParsingStore.setState({
      lastFullJob: fullJob({ status: 'partial', progress: { parsed: 12, total: 20, failed: 5 } }),
      activeJob: { id: 'js', book_id: 'b1', pages: [1], status: 'completed', progress: { parsed: 1, total: 1, failed: 0 } } as ParseJob,
    });
    mount(mkBook({ pages_done: 13 }));
    expect(screen.getByText('已完成 13 / 总 20 页 · 失败 5')).toBeInTheDocument();
  });

  it('旧全本任务残留在 partial、后续子集已补齐（b07 型）→ 全绿、不出黄段与旧错误', () => {
    useParsingStore.setState({
      lastFullJob: fullJob({
        status: 'partial',
        progress: { parsed: 270, total: 439, failed: 169 },
        error: '模型服务不可用：请经 8900 /models/{slot} 启停模型后重试',
      }),
    });
    mount(mkBook({ page_count: 439, pages_done: 439 }));
    expect(screen.getByText('已完成 439 / 总 439 页')).toBeInTheDocument();
    expect(seg('parse-progress-done').style.width).toBe('100%');
    expect(seg('parse-progress-failed').style.width).toBe('0%');
    expect(screen.getByTestId('parse-progress-bar').title).toBe('');
  });

  it('终态刚完成、书级读数尚未回填 → 取任务 parsed 与书级覆盖的较大值', () => {
    useParsingStore.setState({
      lastFullJob: fullJob({ status: 'completed', progress: { parsed: 20, total: 20, failed: 0 } }),
    });
    mount(mkBook({ pages_done: 12 }));
    expect(screen.getByText('已完成 20 / 总 20 页')).toBeInTheDocument();
    expect(seg('parse-progress-done').style.width).toBe('100%');
  });

  it('无全本任务（只做过单页/未跑过）→ 按书级 pages_done 与全书页数展示，无黄段', () => {
    mount(mkBook({ pages_done: 5 }));
    expect(screen.getByText('已完成 5 / 总 20 页')).toBeInTheDocument();
    expect(seg('parse-progress-done').style.width).toBe('25%');
    expect(seg('parse-progress-failed').style.width).toBe('0%');
  });

  it('从未解析（无任务、pages_done=0）→ 不出进度条', () => {
    mount();
    expect(screen.queryByTestId('parse-progress-bar')).toBeNull();
    expect(screen.queryByText(/已完成 \d+ \/ 总 \d+ 页/)).toBeNull();
  });
});
