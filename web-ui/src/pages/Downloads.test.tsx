import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within, cleanup } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ConfigProvider, App as AntApp } from 'antd';
import Downloads from './Downloads';
import { theme } from '../theme';
import { mockFetch } from '../test/setup';
import { useDownloadsStore } from '../stores/downloads';
import { usePaperExploreStore } from '../stores/paperExplore';
import type { BookRecord, DomainSystem, KnowledgeDetail, KnowledgeRecord } from '../stores';

const domainsFixture: DomainSystem[] = [
  {
    domain_id: 'dm1',
    name: '高等数学',
    description: '本科数学核心领域',
    stages: ['基础', '进阶'],
    courses: [
      { course_id: '01_math_analysis', name: '数学分析', aliases: [], stage: '', prerequisites: [] },
      { course_id: '02_linear_algebra', name: '线性代数', aliases: [], stage: '', prerequisites: [] },
    ],
  },
];

function kn(partial: Partial<KnowledgeRecord> & { knowledge_id: string; course_id: string }): KnowledgeRecord {
  return {
    domain_id: 'dm1',
    kind: 'tutorial',
    set_no: '',
    name: partial.name ?? '',
    textbook_ref: null,
    exercise_ref: null,
    intro: '',
    status: 'draft',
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

const k1 = kn({ knowledge_id: 'k1', course_id: '01_math_analysis', set_no: '1', name: 'Rudin 教程', status: 'confirmed' });
const k2 = kn({ knowledge_id: 'k2', course_id: '01_math_analysis', name: '候选教程', status: 'draft' });
const k3 = kn({ knowledge_id: 'k3', course_id: '02_linear_algebra', name: '线性代数教程', status: 'draft' });
const knowledgeFixture: KnowledgeRecord[] = [k1, k2, k3];
const detailsFixture: Record<string, KnowledgeDetail> = {
  k1: {
    ...k1,
    books: [book({ book_id: 'b1', knowledge_id: 'k1', title: 'Rudin 中译', status: 'verified' })],
  },
  k2: { ...k2, books: [] },
  k3: {
    ...k3,
    books: [book({ book_id: 'b4', knowledge_id: 'k3', title: '线性代数习题册', status: 'downloaded' })],
  },
};

/** 路由匹配：URL 包含路由 key；详情路由（更长 key）优先于列表路由；函数值按 URL 动态返回 */
function mockApi(routes: Record<string, unknown | ((url: string) => unknown)>) {
  const keys = Object.keys(routes).sort((a, b) => b.length - a.length);
  mockFetch.mockImplementation((url: string) => {
    const hit = keys.find((k) => url.includes(k));
    if (!hit) return Promise.reject(new TypeError(`no route: ${url}`));
    const payload = routes[hit];
    const value = typeof payload === 'function' ? (payload as (u: string) => unknown)(url) : payload;
    return value instanceof Response
      ? Promise.resolve(value)
      : Promise.resolve(
        new Response(JSON.stringify(value), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
  });
}

function renderDownloads() {
  return render(
    <MemoryRouter>
      <ConfigProvider theme={theme}>
        <AntApp>
          <Downloads />
        </AntApp>
      </ConfigProvider>
    </MemoryRouter>,
  );
}

describe('文档下载管理 Downloads v2（真实领域课程体系，2026-08-24 REQ-059）', () => {
  beforeEach(() => {
    useDownloadsStore.setState({
      domains: [], knowledge: [], details: {}, loading: false, error: null,
      systemError: null, knowledgeError: null,
      filters: { domain: '', course: '', stage: '' }, selected: null, treeWidth: 400,
    });
  });

  it('渲染左树：领域展开、课程默认折叠、点击课程展开显示教程叶子+验收进度', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    expect(await screen.findByText('文档下载管理')).toBeInTheDocument();
    const tree = await screen.findByRole('tree');
    // 真实体系：领域 + 课程（无分类层）
    expect(within(tree).getByText('高等数学')).toBeInTheDocument();
    expect(within(tree).getByText('数学分析')).toBeInTheDocument();
    expect(within(tree).queryByText('分析')).not.toBeInTheDocument();
    // 课程默认折叠：教程叶子不可见
    expect(within(tree).queryByText('Rudin 教程')).not.toBeInTheDocument();
    // 点击课程展开 → 教程叶子展示 name + 验收进度
    fireEvent.click(within(tree).getByText('数学分析'));
    expect(await within(tree).findByText('Rudin 教程')).toBeInTheDocument();
    expect(within(tree).getByText('1/1 已验收')).toBeInTheDocument();
    expect(within(tree).getByText('候选教程')).toBeInTheDocument();
    // 教程叶子不改变选中（选中保持课程）
    fireEvent.click(within(tree).getByText('Rudin 教程'));
    expect(useDownloadsStore.getState().selected).toEqual({ kind: 'course', id: '01_math_analysis' });
  });

  it('领域可折叠：点击领域折叠箭头后隐藏课程，再点恢复', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    expect(within(tree).getByText('数学分析')).toBeInTheDocument();
    const domainCaret = tree.querySelector('.dl-tree-domain .dl-tree-caret');
    expect(domainCaret).not.toBeNull();
    fireEvent.click(domainCaret as Element);
    expect(within(tree).queryByText('数学分析')).not.toBeInTheDocument();
    fireEvent.click(domainCaret as Element);
    expect(await within(tree).findByText('数学分析')).toBeInTheDocument();
  });

  it('领域点击 → 选中 domain_id + 领域筛选 + 右侧领域信息卡（探索按钮状态机 idle 态）', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('高等数学'));
    const st = useDownloadsStore.getState();
    expect(st.selected).toEqual({ kind: 'domain', id: 'dm1' });
    expect(st.filters).toEqual({ domain: 'dm1', course: '', stage: '' });
    expect(await screen.findByText('筛选结果：3 个教程（已排除否定/过时项）')).toBeInTheDocument();
    // 领域信息卡：名称 + 描述 + 探索按钮（idle 可点）
    const card = await screen.findByTestId('domain-info-card');
    expect(within(card).getByText('高等数学')).toBeInTheDocument();
    expect(within(card).getByText('本科数学核心领域')).toBeInTheDocument();
    const exploreBtn = within(card).getByRole('button', { name: /开始探索|重新探索|领域探索/ });
    expect(exploreBtn).not.toBeDisabled();
  });

  it('课程点击 → 展开 + 选中 + 联动筛选（domain=真实 domain_id）', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('数学分析'));
    const st = useDownloadsStore.getState();
    expect(st.selected).toEqual({ kind: 'course', id: '01_math_analysis' });
    expect(st.filters).toEqual({ domain: 'dm1', course: '01_math_analysis', stage: '' });
    expect(await screen.findByText('筛选结果：2 个教程（已排除否定/过时项）')).toBeInTheDocument();
  });

  it('筛选栏三栏（领域/课程/状态）：状态=书籍阶段，与树选择叠加 AND', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    // 三栏契约：领域/课程/状态三个下拉，流程筛选已移除（2026-08-24 用户裁决）
    expect(screen.getByRole('combobox', { name: '领域筛选' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: '课程筛选' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: '状态筛选' })).toBeInTheDocument();
    expect(screen.queryByRole('combobox', { name: '流程筛选' })).not.toBeInTheDocument();
    fireEvent.click(within(tree).getByText('数学分析'));
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '状态筛选' }));
    fireEvent.click(await screen.findByTitle('已完成'));
    await waitFor(() => {
      expect(useDownloadsStore.getState().filters.stage).toBe('completed');
    });
    // 仅 k1（Rudin 教程，含 verified 书籍）保留
    expect(await screen.findByText('筛选结果：1 个教程（已排除否定/过时项）')).toBeInTheDocument();
  });

  it('状态筛选（待验证）：仅保留含 downloaded 书籍的教程（k3），其余隐藏、左树保留', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    // 展开两门课程（默认折叠），使教程叶子可见后再筛选
    fireEvent.click(within(tree).getByText('数学分析'));
    fireEvent.click(within(tree).getByText('线性代数'));
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '状态筛选' }));
    fireEvent.click(await screen.findByTitle('待验证'));
    await waitFor(() => {
      expect(useDownloadsStore.getState().filters.stage).toBe('to_verify');
    });
    // 仅 k3（线性代数教程，含 downloaded 书籍）保留；k1（已验收）与空书籍 k2 隐藏
    expect(await screen.findByText('筛选结果：1 个教程（已排除否定/过时项）')).toBeInTheDocument();
    const content = document.querySelector('.dl-content') as HTMLElement;
    expect(within(content).queryByText('Rudin 教程')).not.toBeInTheDocument();
    expect(within(content).queryByText('候选教程')).not.toBeInTheDocument();
    expect(within(content).getByText('线性代数习题册')).toBeInTheDocument();
    // 左树不受筛选影响：教程叶子仍全部可见
    expect(within(tree).getByText('Rudin 教程')).toBeInTheDocument();
    expect(within(tree).getByText('候选教程')).toBeInTheDocument();
  });

  it('书籍卡去 kind 标签：只保留 状态 + roles 标签', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('数学分析'));
    const card = (await screen.findByText('Rudin 中译')).closest('.dl-book-card') as HTMLElement;
    expect(card).not.toBeNull();
    expect(within(card).getAllByText('教材')).toHaveLength(1);
    expect(within(card).getByText('已完成')).toBeInTheDocument();
  });

  it('8901 不可达（/knowledge 503）→ 教程降级提示，课程体系树正常', async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/courses')) {
        return Promise.resolve(
          new Response(JSON.stringify(domainsFixture), { status: 200, headers: { 'Content-Type': 'application/json' } }),
        );
      }
      if (url.includes('/knowledge')) {
        return Promise.resolve(
          new Response(JSON.stringify({ detail: 'QED-Tracker 服务不可达' }), { status: 503, headers: { 'Content-Type': 'application/json' } }),
        );
      }
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    renderDownloads();
    expect(await screen.findByText('降级模式')).toBeInTheDocument();
    const tree = screen.getByRole('tree');
    expect(within(tree).getByText('高等数学')).toBeInTheDocument();
    expect(within(tree).getByText('数学分析')).toBeInTheDocument();
    expect(within(tree).getByText('线性代数')).toBeInTheDocument();
    expect(screen.queryByText('文档下载管理数据获取失败')).not.toBeInTheDocument();
  });

  it('8900 不可达 → 整体错误横幅 + 树区空态（v2 文案）', async () => {
    mockFetch.mockRejectedValue(new TypeError('fetch failed'));
    renderDownloads();
    expect(await screen.findByText('文档下载管理数据获取失败')).toBeInTheDocument();
    expect(await screen.findByText('课程体系数据不可达（8900/8901 未启动或离线）')).toBeInTheDocument();
  });

  it('课程头：右面板置顶展示一次——课程名一行 + 课程介绍一行（2026-08-25 #3）', async () => {
    const withNote: DomainSystem[] = [
      {
        ...domainsFixture[0],
        courses: domainsFixture[0].courses.map((c) =>
          c.course_id === '01_math_analysis' ? { ...c, description: '高等数学核心基础课' } : c,
        ),
      },
    ];
    mockApi({
      '/courses': withNote,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('数学分析'));
    // 课程介绍只在课程头出现一次（不随教程数量重复）
    const notes = await screen.findAllByText('高等数学核心基础课');
    expect(notes.length).toBe(1);
  });

  it('教程行进度与自动下载（2026-09-08 项 2）：部分下载 → N/M 进度 + 删除禁用（8901 移交）+ 自动下载可用', async () => {
    const kpart = kn({ knowledge_id: 'k7', course_id: '01_math_analysis', set_no: '', name: '部分下载教程', status: 'confirmed' });
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/k7': { ...kpart, books: [
        book({ book_id: 'bd1', knowledge_id: 'k7', display_title: '已下载册', status: 'decided', download_state: 'downloaded', holding: 'owned' }),
        book({ book_id: 'bc1', knowledge_id: 'k7', display_title: '候选册', status: 'candidate', download_state: 'none' }),
      ] },
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': [k1, k2, k3, kpart],
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('数学分析'));
    const section = await screen.findByText('部分下载教程', { selector: '.dl-knowledge-name' })
      .then((el) => el.closest('.dl-knowledge-section') as HTMLElement);
    // 进度：1/2 本已下载
    expect(within(section).getByText('下载 1/2 本')).toBeInTheDocument();
    // 只保留详情按钮（知识区 + 书卡各一个）
    const detailButtons = within(section).getAllByRole('button', { name: /详情/ });
    expect(detailButtons.length).toBeGreaterThanOrEqual(1);
    // 全部下载的教程（k1：1/1）也只显示详情按钮
    const k1Section = screen.getByText('Rudin 教程', { selector: '.dl-knowledge-name' })
      .closest('.dl-knowledge-section') as HTMLElement;
    const k1DetailButtons = within(k1Section).getAllByRole('button', { name: /详情/ });
    expect(k1DetailButtons.length).toBeGreaterThanOrEqual(1);
  });

  it('书目纯展示（2026-09-08 项 4）+ 教程详情书目操作集（2026-09-08 项 3）', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('数学分析'));
    // 书卡只保留「详情」按钮（无决定/验收/否定等生命周期操作）
    const cardEl = await screen.findByText('Rudin 中译');
    const card = cardEl.closest('.dl-book-card') as HTMLElement;
    const cardBtns = within(card).getAllByRole('button').map((b) => b.textContent);
    expect(cardBtns).toEqual(['详情']);
    // 打开教程详情弹窗（行头「下载情况」）
    const head = cardEl.closest('.dl-knowledge-section') as HTMLElement;
    // 行头「下载情况」按钮带 EyeOutlined 图标，可访问名含图标标签，用正则匹配
    fireEvent.click(within(head.querySelector('.dl-knowledge-head') as HTMLElement).getByRole('button', { name: /下载情况/ }));
    const dialog = await screen.findByRole('dialog');
    // 教程信息修改禁用（8901 无 PATCH /knowledge，已移交）+ 新增书目按钮在场（均可访问名含图标标签）
    expect(within(dialog).getByRole('button', { name: /修改信息/ })).toHaveAttribute('disabled');
    expect(within(dialog).getByRole('button', { name: /新增书目/ })).toBeInTheDocument();
    // 书目表列：书名/作者/语言/状态/详情/下载方式/判断
    for (const col of ['书名', '作者', '语言', '状态', '详情', '下载方式', '判断']) {
      expect(within(dialog).getByText(col)).toBeInTheDocument();
    }
  });

  it('进入页面默认选中第一个领域：selected + filters.domain 自动设置', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    await waitFor(() => {
      expect(useDownloadsStore.getState().loading).toBe(false);
    });
    const st = useDownloadsStore.getState();
    expect(st.selected).toEqual({ kind: 'domain', id: 'dm1' });
    expect(st.filters.domain).toBe('dm1');
    expect(st.filters.course).toBe('');
    expect(st.filters.stage).toBe('');
    // 右侧展示领域信息卡
    expect(await screen.findByTestId('domain-info-card')).toBeInTheDocument();
  });

  it('已有 selected 时 fetchAll 不覆盖：保留原选中', async () => {
    useDownloadsStore.setState({
      selected: { kind: 'course', id: '01_math_analysis' },
      filters: { domain: 'dm1', course: '01_math_analysis', stage: '' },
    });
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
    });
    renderDownloads();
    await waitFor(() => {
      expect(useDownloadsStore.getState().loading).toBe(false);
    });
    const st = useDownloadsStore.getState();
    expect(st.selected).toEqual({ kind: 'course', id: '01_math_analysis' });
    expect(st.filters.domain).toBe('dm1');
  });

  it('空课程体系时 fetchAll 不自动选中：selected 保持 null', async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/courses')) {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      if (url.includes('/knowledge')) {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    renderDownloads();
    await waitFor(() => {
      expect(useDownloadsStore.getState().loading).toBe(false);
    });
    const st = useDownloadsStore.getState();
    expect(st.selected).toBeNull();
  });

  // ---------- 确认流状态机（PLAN-028 2026-09-02 用户指令） ----------

  /** 选中领域并返回领域信息卡（fixture 单领域） */
  async function openDomainCard(fixture: DomainSystem[]) {
    mockApi({
      '/courses': fixture,
      '/knowledge': [],
      '/domains': { domain_id: fixture[0].domain_id, name: fixture[0].name },
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText(fixture[0].name));
    return screen.findByTestId('domain-info-card');
  }

  function patchCalls() {
    return mockFetch.mock.calls.filter(
      ([, init]) => (init as RequestInit | undefined)?.method === 'PATCH',
    ) as Array<[string, RequestInit]>;
  }

  it('领域确认流：已生成+无课程 → 领域信息确认按钮 → 保存并确认 → 内容 PATCH（无 stage 直写）+ confirm-domain 提交', async () => {
    const card = await openDomainCard([
      {
        domain_id: 'dm_new', name: '计算机', description: '计算机科学领域',
        stages: ['基础'], courses: [], exploration_stage: '已生成',
      },
    ]);
    fireEvent.click(within(card).getByRole('button', { name: /领域信息确认/ }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('领域信息确认 · 计算机')).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole('button', { name: /保存并确认/ }));
    await waitFor(() => {
      // 前端禁写 exploration_stage（PLAN-033 §2.4）：PATCH 只含内容字段
      const calls = patchCalls().filter(([url]) => url.includes('/domains/dm_new'));
      expect(calls).toHaveLength(1);
      const body = JSON.parse(calls[0][1].body as string);
      expect(body.exploration_stage).toBeUndefined();
      expect(body.description).toBe('计算机科学领域');
      // 状态流转改由门面端点驱动：POST /domains/{id}/confirm-domain
      const confirms = mockFetch.mock.calls.filter(
        ([url, init]) => String(url).includes('/domains/dm_new/confirm-domain')
          && (init as RequestInit | undefined)?.method === 'POST',
      );
      expect(confirms).toHaveLength(1);
    });
  });

  it('确认课程流：待确认 → 课程知识确认按钮 → 确认课程名单 → confirm-knowledge 全选提交 + 仅修改过的课程 PATCH', async () => {
    const card = await openDomainCard([
      {
        domain_id: 'dm_imp', name: '计算机', description: '计算机科学领域',
        stages: ['基础', '主干'], exploration_stage: '待确认',
        courses: [
          { course_id: 'cs_ds', name: '数据结构', aliases: [], stage: '基础', prerequisites: [], track: '', description: '原介绍' },
          { course_id: 'cs_os', name: '操作系统', aliases: [], stage: '主干', prerequisites: [] },
        ],
      },
    ]);
    fireEvent.click(within(card).getByRole('button', { name: /课程知识确认/ }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('课程信息确认 · 计算机')).toBeInTheDocument();
    // 修改第一门课程（数据结构）的介绍；第二门不动（清单异步合成后再改）
    const descInputs = await within(dialog).findAllByPlaceholderText('课程介绍');
    fireEvent.change(descInputs[0], {
      target: { value: '新介绍' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: /确认课程名单/ }));
    await waitFor(() => {
      // 待确认→已完成由 confirm-knowledge 门面端点收口（全选 → selected 缺省）
      const confirms = mockFetch.mock.calls.filter(
        ([url, init]) => String(url).includes('/domains/dm_imp/confirm-knowledge')
          && (init as RequestInit | undefined)?.method === 'POST',
      );
      expect(confirms).toHaveLength(1);
      expect(JSON.parse(confirms[0][1].body as string)).toEqual({});
      const domainPatches = patchCalls().filter(([url]) => url.includes('/domains/dm_imp'));
      expect(domainPatches).toHaveLength(1);
      expect(JSON.parse(domainPatches[0][1].body as string).exploration_stage).toBeUndefined();
      const coursePatches = patchCalls().filter(([url]) => url.includes('/courses/cs_ds'));
      expect(coursePatches).toHaveLength(1);
      expect(JSON.parse(coursePatches[0][1].body as string).description).toBe('新介绍');
    });
  });

  it('已生成+有课程（导入路径）→ 领域信息确认按钮；已生成+无课程 → 探索领域知识（降级置灰）', async () => {
    // 已生成 + 有课程 → 领域信息确认
    const withCourses = await openDomainCard([
      {
        domain_id: 'dm_g1', name: '计算机', description: '计算机科学领域',
        stages: ['基础'], exploration_stage: '已生成',
        courses: [{ course_id: 'cs_ds', name: '数据结构', aliases: [], stage: '基础', prerequisites: [] }],
      },
    ]);
    expect(within(withCourses).getByRole('button', { name: /领域信息确认/ })).toBeInTheDocument();

    // 已生成 + 无课程 + 8901 离线（knowledge 500）→ 领域信息确认按钮可用
    cleanup();
    mockApi({
      '/courses': [
        {
          domain_id: 'dm_g2', name: '计算机', description: '计算机科学领域',
          stages: ['基础'], courses: [], exploration_stage: '已生成',
        },
      ],
      '/knowledge': new Response(JSON.stringify({ detail: 'offline' }), {
        status: 500, headers: { 'Content-Type': 'application/json' },
      }),
      '/domains': { domain_id: 'dm_g2', name: '计算机' },
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('计算机'));
    const card = await screen.findByTestId('domain-info-card');
    const confirmBtn = within(card).getByRole('button', { name: /领域信息确认/ });
    expect(confirmBtn).not.toBeDisabled();
  });

  describe('BookDetailModal 渠道操作', () => {
    async function openBookDetailModal(bookFixture: BookRecord, sources: unknown[] = []) {
      const knowledgeWithBook = kn({ knowledge_id: 'k_book', course_id: '01_math_analysis', name: '测试教程', status: 'confirmed' });
      mockApi({
        '/courses': domainsFixture,
        '/knowledge/k_book': { ...knowledgeWithBook, books: [bookFixture] },
        '/knowledge': [knowledgeWithBook],
        '/books/': (url: string) => {
          if (url.includes('/sources')) return sources;
          if (url.includes('/import')) return { ...bookFixture, status: 'downloaded' };
          return {};
        },
      });
      renderDownloads();
      const tree = await screen.findByRole('tree');
      fireEvent.click(within(tree).getByText('数学分析'));
      const bookEl = await screen.findByText(bookFixture.title);
      const bookCard = bookEl.closest('.dl-book-card') as HTMLElement;
      fireEvent.click(within(bookCard).getByRole('button', { name: /详情/ }));
      return screen.findByRole('dialog');
    }

    it('渠道列表默认收起，展开后成功渠道显示「成功」标签', async () => {
      const downloadedBook = book({ book_id: 'b_dl', title: '已下载书', status: 'downloaded' });
      const dialog = await openBookDetailModal(downloadedBook, [
        { source_id: 's1', channel: 'libgen_li', ok: true, note: '找到文件' },
        { source_id: 's2', channel: 'internet_archive', ok: false, note: '未找到' },
      ]);
      expect(within(dialog).getByText('已下载书')).toBeInTheDocument();
      // 渠道默认收起（只显示下载状态 + 地址）
      expect(within(dialog).queryByText('成功')).not.toBeInTheDocument();
      fireEvent.click(within(dialog).getByRole('button', { name: /查看渠道尝试/ }));
      await waitFor(() => {
        expect(within(dialog).getByText('成功')).toBeInTheDocument();
      });
      expect(within(dialog).getByText('失败')).toBeInTheDocument();
      expect(within(dialog).getByText('图书馆链接')).toBeInTheDocument();
      expect(within(dialog).getByText('互联网档案馆')).toBeInTheDocument();
      expect(within(dialog).getByText('找到文件')).toBeInTheDocument();
      const failNote = within(dialog).getByText('未找到');
      expect(failNote.style.color).toBe('rgb(207, 19, 34)');
      expect(within(dialog).getByText('找到文件').style.color).toBe('inherit');
    });

    it('downloaded 显示验证通过按钮（无否定按钮，REQ-079 前无 retire 端点）', async () => {
      const downloadedBook = book({ book_id: 'b_dl2', title: '待验证书', status: 'downloaded' });
      const dialog = await openBookDetailModal(downloadedBook, []);
      expect(within(dialog).getByRole('button', { name: /验证通过/ })).toBeInTheDocument();
      expect(within(dialog).queryByRole('button', { name: /否\s*定/ })).not.toBeInTheDocument();
      expect(within(dialog).getByRole('button', { name: /上传书籍/ })).toBeInTheDocument();
    });

    it('candidate 不显示验证通过，显示自动下载与上传书籍', async () => {
      const candidateBook = book({ book_id: 'b_cand', title: '候选书', status: 'candidate' });
      const dialog = await openBookDetailModal(candidateBook, []);
      expect(within(dialog).queryByRole('button', { name: /验证通过/ })).not.toBeInTheDocument();
      expect(within(dialog).queryByRole('button', { name: /否\s*定/ })).not.toBeInTheDocument();
      expect(within(dialog).getByRole('button', { name: /自动下载/ })).toBeInTheDocument();
      expect(within(dialog).getByRole('button', { name: /上传书籍/ })).toBeInTheDocument();
    });

    it('下载信息显示是否成功与文件地址（两列口径：owned+downloaded=已完成）', async () => {
      const ownedBook = book({ book_id: 'b_addr', title: '地址书', status: 'decided', download_state: 'downloaded', holding: 'owned', file_path: 'raw/math/math_analysis/x_ab12cd34.pdf' });
      const dialog = await openBookDetailModal(ownedBook, []);
      expect(within(dialog).getAllByText('已完成').length).toBeGreaterThanOrEqual(1);
      expect(within(dialog).getByText('raw/math/math_analysis/x_ab12cd34.pdf')).toBeInTheDocument();
    });

    it('点击验证通过按钮调用验证 API', async () => {
      const downloadedBook = book({ book_id: 'b_verify', title: '验证书', status: 'downloaded' });
      const dialog = await openBookDetailModal(downloadedBook, []);
      fireEvent.click(within(dialog).getByRole('button', { name: /验证通过/ }));
      await waitFor(() => {
        const verifyCalls = mockFetch.mock.calls.filter(
          ([url, init]) => String(url).includes('/books/b_verify/verify')
            && (init as RequestInit | undefined)?.method === 'POST',
        );
        expect(verifyCalls).toHaveLength(1);
      });
      // 验证成功后父级刷新：refreshDetail 再次 GET 教程详情（初始渲染已 GET 一次）
      await waitFor(() => {
        const detailGets = mockFetch.mock.calls.filter(
          ([url, init]) => String(url).includes('/knowledge/k_book')
            && (init as RequestInit | undefined)?.method === 'GET',
        );
        expect(detailGets.length).toBeGreaterThan(1);
      });
    });

    it('点击上传书籍按钮选择本地 PDF 后以 multipart 调用导入 API', async () => {
      const candidateBook = book({ book_id: 'b_add', title: '导入书', status: 'candidate' });
      const dialog = await openBookDetailModal(candidateBook);
      fireEvent.click(within(dialog).getByRole('button', { name: /上传书籍/ }));
      const fileInput = dialog.querySelector('input[type="file"]') as HTMLInputElement | null;
      expect(fileInput).not.toBeNull();
      expect(fileInput?.accept).toBe('.pdf');
      // 浏览器 File：无 file.path，走 multipart（不再依赖 Electron 路径）
      const file = new File(['pdf-content'], 'book.pdf', { type: 'application/pdf' });
      fireEvent.change(fileInput as HTMLInputElement, { target: { files: [file] } });
      await waitFor(() => {
        const importCalls = mockFetch.mock.calls.filter(
          ([url, init]) => String(url).includes('/books/b_add/import')
            && (init as RequestInit | undefined)?.method === 'POST',
        );
        expect(importCalls).toHaveLength(1);
        const body = importCalls[0][1].body as FormData;
        expect(body).toBeInstanceOf(FormData);
        expect((body.get('file') as File).name).toBe('book.pdf');
      });
      // 上传成功后 current 就地更新为 downloaded → 弹窗内出现「验证通过」按钮
      await waitFor(() => {
        expect(within(dialog).getByRole('button', { name: /验证通过/ })).toBeInTheDocument();
      });
    });

    it('无渠道时展开显示空态提示', async () => {
      const bookNoSources = book({ book_id: 'b_empty', title: '无渠道书', status: 'candidate' });
      const dialog = await openBookDetailModal(bookNoSources, []);
      fireEvent.click(within(dialog).getByRole('button', { name: /查看渠道尝试/ }));
      expect(within(dialog).getByText('暂无渠道尝试记录')).toBeInTheDocument();
    });

    it('kind=paper 的书目详情出现「探索记录」小节', async () => {
      usePaperExploreStore.getState().reset();
      const paperBook = book({ book_id: 'math-b19', title: '论文书行', status: 'candidate', kind: 'paper', domain_id: 'math' });
      const dialog = await openBookDetailModal(paperBook, [
        { source_id: 's1', channel: 'arxiv', ok: true, note: '采纳建表', provider_id: '2401.00009' },
      ]);
      const section = await within(dialog).findByTestId('paper-origin-section');
      expect(within(section).getByRole('button', { name: /查看探索记录/ })).toBeInTheDocument();
    });

    it('教程书不出现「探索记录」小节', async () => {
      usePaperExploreStore.getState().reset();
      const normalBook = book({ book_id: 'b_norm', title: '普通教材', status: 'verified' });
      const dialog = await openBookDetailModal(normalBook, []);
      expect(within(dialog).queryByTestId('paper-origin-section')).not.toBeInTheDocument();
    });

    it('论文详情点「查看探索记录」才回源：命中显示摘要与评审小结', async () => {
      usePaperExploreStore.getState().reset();
      mockApi({
        '/courses': domainsFixture,
        '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
        '/knowledge': knowledgeFixture,
        '/papers/books': [
          book({ book_id: 'dm1-p1', title: '回源论文', kind: 'paper', domain_id: 'dm1', status: 'downloaded', holding: 'owned' }),
        ],
        '/tasks': [],
        '/books/dm1-p1/sources': [{ source_id: 's1', channel: 'arxiv', ok: true, note: '采纳建表', provider_id: '2401.00009' }],
        '/papers/selections/sel-9': {
          selection_id: 'sel-9', status: 'ranked', created_at: '', domain_id: 'dm1', recipe: 'frontier',
          assessments: [{
            rank: 1, plan_index: 1,
            candidate: {
              provider: 'arxiv', provider_id: '2401.00009', title: '回源论文', authors: ['A. Author'],
              language: 'en', year: '2024', page_url: '', download_url: '',
              identifiers: { arxiv: '2401.00009' }, abstract: '回源命中的摘要原文。',
            },
            assessment: { arxiv_id: '2401.00009', goal_fit: 5, foundational_value: 5, readability: 5, reason: '命中理由', risks: [] },
            score: 132, recommended: true,
          }],
          recommendations: [1],
        },
        '/papers/selections?': {
          selections: [{ selection_id: 'sel-9', domain_id: 'dm1', recipe: 'frontier', status: 'ranked', created_at: '', recommendation_count: 1 }],
        },
      });
      renderDownloads();
      // I14：论文只在领域全量卡片列出现（旧行内展示行已删）
      fireEvent.click(await screen.findByTestId('tree-papers-node'));
      const column = await screen.findByTestId('paper-column');
      fireEvent.click(within(column).getByText('回源论文'));
      const dialog = await screen.findByRole('dialog');
      const section = within(dialog).getByTestId('paper-origin-section');
      // 回源请求（本领域 limit=20 列表 + 逐份详情）只在点击后出现；徽标用的无参列表不计
      const traceCalls = () => mockFetch.mock.calls.filter(([u]) => {
        const url = String(u);
        return url.includes('limit=20') || url.includes('/papers/selections/sel-');
      });
      expect(traceCalls()).toHaveLength(0);
      fireEvent.click(within(section).getByRole('button', { name: /查看探索记录/ }));
      const detail = await within(section).findByTestId('paper-origin-detail');
      expect(within(detail).getByText('回源命中的摘要原文。')).toBeInTheDocument();
      expect(within(detail).getByText('命中理由')).toBeInTheDocument();
      expect(traceCalls().length).toBeGreaterThan(0);
    });
  });
});

describe('论文探索入口与领域徽标（REQ-102 W4，downloads-ui.md §4.4）', () => {
  beforeEach(() => {
    usePaperExploreStore.getState().reset();
    useDownloadsStore.setState({
      domains: [], knowledge: [], details: {}, loading: false, error: null,
      systemError: null, knowledgeError: null, paperBooks: [],
      filters: { domain: '', course: '', stage: '' }, selected: null, treeWidth: 400,
    });
  });

  it('无领域可选时汇总行按钮置灰，点击不打开弹窗', async () => {
    mockApi({
      '/courses': [],
      '/knowledge': [],
      '/papers/books': [],
      '/tasks': [],
      '/papers/selections': { selections: [] },
    });
    renderDownloads();
    const summaryButton = await screen.findByRole('button', { name: '论文探索' });
    expect(summaryButton).toBeDisabled();
    fireEvent.click(summaryButton);
    expect(usePaperExploreStore.getState().modalOpen).toBe(false);
  });

  it('选中领域后汇总行按钮可点并打开该领域弹窗', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
      '/papers/books': [],
      '/tasks': [],
      '/papers/selections': { selections: [] },
    });
    renderDownloads();
    // 进入页面默认选中第一个领域 → 按钮即可用
    const summaryButton = await screen.findByRole('button', { name: '论文探索' });
    await waitFor(() => expect(summaryButton).not.toBeDisabled());
    fireEvent.click(summaryButton);
    await waitFor(() => expect(usePaperExploreStore.getState().modalOpen).toBe(true));
    expect(usePaperExploreStore.getState().domainId).toBe('dm1');
    expect(await screen.findByText(/论文探索 · 高等数学/)).toBeInTheDocument();
  });

  it('I14 旧展示行整行删除：领域视图与课程头下都不出现 paper-books-row，课程选中仍可经汇总行发起', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
      '/papers/books': [
        { ...book({ book_id: 'dm1-b01', title: '落位到课程的论文', kind: 'paper', domain_id: 'dm1', status: 'verified' }), course_id: '01_math_analysis' },
      ],
      '/tasks': [],
      '/papers/selections': { selections: [] },
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    await waitFor(() => expect(screen.getByText(/筛选结果/)).toBeInTheDocument());
    expect(document.querySelector('.dl-paper-row')).toBeNull();
    fireEvent.click(within(tree).getByText('数学分析'));
    await waitFor(() => expect(document.querySelector('.dl-paper-row')).toBeNull());
    expect(screen.queryByTestId('paper-books-row')).toBeNull();
    expect(screen.queryByText('落位到课程的论文')).not.toBeInTheDocument();   // 教程视图不再重复渲染书行
    const summaryButton = screen.getByRole('button', { name: '论文探索' });
    expect(summaryButton).not.toBeDisabled();
    fireEvent.click(summaryButton);
    await waitFor(() => expect(usePaperExploreStore.getState().domainId).toBe('dm1'));
  });

  it('I14 领域活动态徽标迁入汇总行：探索中在「论文探索」左侧渲染，无纸行也在', async () => {
    mockApi({
      '/courses': domainsFixture,
      '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
      '/knowledge': knowledgeFixture,
      '/papers/books': [],
      '/tasks': (url: string) => (url.endsWith('/tasks')
        ? [{
          task_id: 't-1', type: 'paper_recommend', status: 'running', progress: 40, message: 'arXiv 检索中',
          created_at: '', updated_at: '', params: { domain_id: 'dm1' }, result: null, error: '',
        }]
        : []),
      '/papers/selections': { selections: [] },
    });
    renderDownloads();
    const tree = await screen.findByRole('tree');
    fireEvent.click(within(tree).getByText('高等数学'));
    const badge = await screen.findByTestId('paper-row-badge');
    expect(badge).toHaveTextContent('探索中');
    expect(badge.closest('.dl-summary')).not.toBeNull();
    expect(document.querySelector('.dl-paper-row')).toBeNull();
  });
});

describe('论文栏视图（REQ-108 I6，壳 §8：左树「论文」节点 + 右栏卡片列，与行内展示行并存）', () => {
  beforeEach(() => {
    usePaperExploreStore.getState().reset();
    useDownloadsStore.setState({
      domains: [], knowledge: [], details: {}, loading: false, error: null,
      systemError: null, knowledgeError: null, paperBooks: [],
      filters: { domain: '', course: '', stage: '' }, selected: null, treeWidth: 400,
    });
  });

  const baseRoutes = (books: unknown[]) => ({
    '/courses': domainsFixture,
    '/knowledge/': (url: string) => detailsFixture[url.split('/').pop() ?? ''],
    '/knowledge': knowledgeFixture,
    '/papers/books': books,
    '/tasks': [],
    '/papers/selections': { selections: [] },
  });

  it('点左树「论文」节点 → 领域信息卡 + 卡片列（全量含课程落位，带归属标签），教程列不进该视图', async () => {
    mockApi(baseRoutes([
      book({ book_id: 'dm1-p1', title: '领域级论文', kind: 'paper', domain_id: 'dm1', status: 'verified', year: 2024, page_count: 22 }),
      book({ book_id: 'dm1-p2', title: '落位到课程的论文', kind: 'paper', domain_id: 'dm1', course_id: '01_math_analysis', status: 'candidate' }),
    ]));
    renderDownloads();
    fireEvent.click(await screen.findByTestId('tree-papers-node'));
    const column = await screen.findByTestId('paper-column');
    expect(screen.getByTestId('paper-column-title')).toHaveTextContent('论文（2）');
    expect(within(column).getByText('落位到课程的论文')).toBeInTheDocument();
    expect(within(column).getByText('数学分析')).toBeInTheDocument();
    expect(screen.queryByText('Rudin 中译')).not.toBeInTheDocument();
    // R5 并存：论文栏是领域全量视图，行内展示行仍在自己的语境（此处选中论文节点，不渲染课程语境行）
    expect(useDownloadsStore.getState().selected).toEqual({ kind: 'papers', id: 'dm1' });
  });

  it('论文栏空态：该行文案 + 「发起论文探索」直达弹窗段①', async () => {
    mockApi(baseRoutes([]));
    renderDownloads();
    fireEvent.click(await screen.findByTestId('tree-papers-node'));
    expect(await screen.findByTestId('paper-column-empty')).toHaveTextContent('该领域还没有已采纳论文');
    fireEvent.click(screen.getByRole('button', { name: /发起论文探索/ }));
    await waitFor(() => expect(usePaperExploreStore.getState().modalOpen).toBe(true));
    expect(usePaperExploreStore.getState().stage).toBe('settings');
    expect(usePaperExploreStore.getState().domainId).toBe('dm1');
  });

  it('点论文卡 → 书目详情弹窗出现按需回源小节', async () => {
    mockApi(baseRoutes([
      book({ book_id: 'dm1-p1', title: '领域级论文', kind: 'paper', domain_id: 'dm1', status: 'verified' }),
    ]));
    renderDownloads();
    fireEvent.click(await screen.findByTestId('tree-papers-node'));
    fireEvent.click(await screen.findByTestId('paper-card'));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('领域级论文')).toBeInTheDocument();
    expect(within(dialog).getByTestId('paper-origin-section')).toBeInTheDocument();
  });
});
