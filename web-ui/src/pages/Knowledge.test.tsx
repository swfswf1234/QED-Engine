/**
 * 学习中心·知识探索页面单测（横向知识图谱 + 课程章节链口径，用户 2026-12-04 裁决）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * - 领域知识图谱与课程章节链在 `#/knowledge` 同页内替换，层级唯一事实源＝URL（`?course=`）
 * - 回退只走面包屑（两级「知识探索 / {课程名}」，不含领域名）
 * - 图元是 DOM + SVG（无 canvas 依赖），jsdom 可直接渲染真实组件，不需替身
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import Knowledge from './Knowledge';
import { theme } from '../theme';
import { mockFetch } from '../test/setup';
import { useStarMapStore } from '../stores/starMap';
import { useCourseKnowledgeStore } from '../stores/courseKnowledge';
import type { StarMapResponse } from '../api/learn';

function LocationProbe() {
  const { pathname, search } = useLocation();
  return <span data-testid="location">{pathname}{search}</span>;
}

const STAR_MAP: StarMapResponse = {
  domains: [
    {
      domain_id: 'math',
      name: '数学',
      level: '本科',
      tracks: [
        {
          track: '分析学',
          kind: 'main',
          summary: '',
          courses: [
            { course_id: 'ma', name: '数学分析', track: '分析学', stage: '', sort_order: 1, description: '极限、连续与一元微积分', kp_confirmed: 2 },
            { course_id: 'ra', name: '实变函数', track: '分析学', stage: '', sort_order: 2, kp_confirmed: 0 },
          ],
        },
        {
          track: '代数学',
          kind: 'main',
          summary: '',
          courses: [{ course_id: 'la', name: '线性代数', track: '代数学', stage: '', sort_order: 1, kp_confirmed: 0 }],
        },
      ],
    },
    {
      domain_id: 'cs',
      name: '计算机科学',
      level: '本科',
      tracks: [
        {
          track: 'AI',
          kind: 'other',
          summary: '',
          courses: [{ course_id: 'ml', name: '机器学习', track: 'AI', stage: '', sort_order: 1, kp_confirmed: 0 }],
        },
      ],
    },
  ],
  edges: [
    { from: 'ma', to: 'ra', domain_id: 'math', cross_track: false },
    { from: 'la', to: 'ra', domain_id: 'math', cross_track: true },
  ],
};

const ROWS = [
  { kp_id: 'k1', name: '第1章 函数', node_kind: 'outline', parent_kp_id: null, depth: 1, order_hint: 1, meta: { unit_id: 'U1' } },
  { kp_id: 'k2', name: '第2章 极限', node_kind: 'outline', parent_kp_id: null, depth: 1, order_hint: 2, meta: { unit_id: 'U2' } },
  { kp_id: 'p1', name: '确界原理', node_kind: 'point', parent_kp_id: 'k1', depth: null, order_hint: 1 },
];

function overviewFor(courseId: string) {
  return {
    course: {
      course_id: courseId,
      name: courseId === 'ra' ? '实变函数' : '数学分析',
      track: '分析学',
      domain_id: 'math',
      description: '极限、连续与一元微积分',
    },
    points: ROWS,
    total: ROWS.length,
    candidate_total: 0,
  };
}

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }));
}

/** 端点分发：课程层端点按 course_id 回该课数据，其余回知识图谱 */
function routeEndpoints() {
  mockFetch.mockImplementation((url: string) => {
    const matched = /courses\/([^/]+)\/knowledge-points/.exec(String(url));
    return jsonResponse(matched ? overviewFor(matched[1]) : STAR_MAP);
  });
}

function starMapCalls() {
  return mockFetch.mock.calls.filter((c) => String(c[0]).includes('/learn/star-map')).length;
}

function renderPage(path = '/knowledge') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ConfigProvider theme={theme}>
        <Knowledge />
        <LocationProbe />
      </ConfigProvider>
    </MemoryRouter>,
  );
}

/** 领域层课程节点（新图元：.kg-node 按钮，按课程名定位；首次渲染图谱数据未到，须异步等） */
async function courseNode(name: string): Promise<HTMLElement> {
  return screen.findByRole('button', { name: new RegExp(name) });
}

describe('学习中心·知识探索 Knowledge（单页两级视图）', { timeout: 15000 }, () => {
  beforeEach(() => {
    useStarMapStore.setState({ domains: [], edges: [], domainId: '', loading: false, error: null });
    useCourseKnowledgeStore.setState({ courseId: null, course: null, rows: [], loading: false, error: null, notFound: false });
    mockFetch.mockReset();
  });

  it('领域层：大标题 + 单级面包屑 + 领域下拉 + 方向泳道 + 课程节点；无统计与图例；不发复习聚合请求', async () => {
    routeEndpoints();
    renderPage();
    expect(await screen.findByText('学习中心·知识探索')).toBeInTheDocument();
    expect(screen.getByText('知识探索')).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: '领域' })).toBeInTheDocument();
    expect(await courseNode('数学分析')).toBeInTheDocument();
    expect(await courseNode('线性代数')).toBeInTheDocument();
    // 只画当前领域：另一领域的课程不出
    expect(screen.queryByRole('button', { name: /机器学习/ })).not.toBeInTheDocument();
    // 每个学习方向一条泳道
    expect(document.querySelectorAll('.kg-lane')).toHaveLength(2);
    expect(screen.getByText('分析学')).toBeInTheDocument();
    expect(screen.getByText('代数学')).toBeInTheDocument();
    // 图上可直读的信息不写成文字（统计行 / 页面内图例 / 界面注解）
    expect(screen.queryByText(/条轨迹/)).not.toBeInTheDocument();
    expect(screen.queryByText(/已确认知识点/)).not.toBeInTheDocument();
    expect(screen.queryByText(/竖虚线框＝学习轨迹/)).not.toBeInTheDocument();
    // 裁决 ④：独立面不消费复习域——GET /learn/review/due 聚合调用整体移除
    expect(mockFetch.mock.calls.every((c) => !String(c[0]).includes('/learn/review/due'))).toBe(true);
  });

  it('先修关系画成直角连线：同向实线、跨向虚线', async () => {
    routeEndpoints();
    renderPage();
    await courseNode('数学分析');
    const paths = [...document.querySelectorAll('svg.kg-links path')];    expect(paths).toHaveLength(2);
    expect(paths.filter((p) => p.classList.contains('kg-edge-cross'))).toHaveLength(1);
    expect(paths.filter((p) => !p.classList.contains('kg-edge-cross'))).toHaveLength(1);
    // 直角：每条路径三段折线（四个坐标）
    for (const path of paths) {
      expect((path.getAttribute('d') ?? '').match(/L /g) ?? []).toHaveLength(3);
    }
  });

  it('由浅入深：无先修的课在最左列，有先修的课在更右的列', async () => {
    routeEndpoints();
    renderPage();
    await courseNode('数学分析');
    const left = async (name: string) => Number((await courseNode(name)).style.left.replace('px', ''));
    // 数学分析、线性代数无先修 → 同列；实变函数有先修 → 更右
    expect(await left('数学分析')).toBe(await left('线性代数'));
    expect(await left('实变函数')).toBeGreaterThan(await left('数学分析'));
  });

  it('课程介绍、方向、阶段、先修都在悬停卡，节点上只留编号＋名称', async () => {
    routeEndpoints();
    renderPage();
    const node = await courseNode('数学分析');
    expect(node.textContent).toContain('数学分析');
    expect(node.textContent).not.toContain('极限、连续与一元微积分');
    fireEvent.mouseEnter(node);
    const tip = await screen.findByRole('tooltip');
    expect(tip).toHaveTextContent('极限、连续与一元微积分');
    expect(tip).toHaveTextContent('分析学');
  });

  it('页头是学习中心统一暖白版式（不是蓝白渐变），字形为 ⊕', async () => {
    routeEndpoints();
    renderPage();
    await screen.findByText('学习中心·知识探索');
    const header = document.querySelector('.qed-header');
    expect(header).not.toBeNull();
    // 旧蓝白页头（AntD Layout.Header）不再出现
    expect(document.querySelector('.ant-layout-header')).toBeNull();
    expect(header?.querySelector('.qed-brand-glyph')?.textContent).toBe('⊕');
    expect(header?.querySelector('.qed-brand-txt')?.textContent).toContain('QED-ENGINE');
    expect(header?.textContent).toContain('EXPLORE');
  });

  it('页头右上角固定三枚按钮（两视图共用），「使用手册」直落知识探索册', async () => {
    routeEndpoints();
    renderPage();
    await screen.findByText('学习中心·知识探索');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /使用手册/ }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByRole('button', { name: /学习中心总手册/ })).toBeInTheDocument();
    // 打开即子册，不先落总册（总册入口另有点选）
    expect(within(dialog).queryByText(/整理成一条独自也走得完的路/)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /刷新/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /返回/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /返回主界面|刷新星图|返回知识探索/ })).not.toBeInTheDocument();
  });

  it('头部排版：标题与 DOMAIN 同一行（与书架一致），面包屑在其下方', async () => {
    routeEndpoints();
    renderPage();
    await screen.findByText('学习中心·知识探索');
    const head = document.querySelector('.kn-head') as HTMLElement;
    const titleRow = head.querySelector('.kn-title-row') as HTMLElement;
    expect(titleRow).not.toBeNull();
    // 标题与领域框在同一 flex 行内
    expect(titleRow.contains(screen.getByRole('heading', { name: '学习中心·知识探索' }))).toBe(true);
    expect(titleRow.contains(screen.getByRole('combobox', { name: '领域' }))).toBe(true);
    // 面包屑独占下一行，不与标题/领域框同行
    const crumb = head.querySelector('.kn-breadcrumb') as HTMLElement;
    expect(crumb).not.toBeNull();
    expect(titleRow.contains(crumb)).toBe(false);
  });

  it('切换领域 → 课程节点换为该领域课程', async () => {
    routeEndpoints();
    renderPage();
    await courseNode('数学分析');
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '领域' }));
    fireEvent.click(await screen.findByText('计算机科学'));
    expect(await courseNode('机器学习')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /数学分析/ })).not.toBeInTheDocument();
  });

  it('点课程节点 → 同页替换为章节链并写 ?course=，面包屑两级不含领域名，知识图谱数据不重取', async () => {
    routeEndpoints();
    renderPage();
    fireEvent.click(await courseNode('实变函数'));
    expect(await screen.findByTestId('kc-field')).toBeInTheDocument();
    expect(screen.getByTestId('location')).toHaveTextContent('/knowledge?course=ra');
    // 同页替换：领域层图元不再是可交互图元（主体已让位给章节链）
    expect(screen.queryByRole('button', { name: /实变函数/ })).not.toBeInTheDocument();
    // 大标题仍是页面唯一标题
    expect(screen.getByText('学习中心·知识探索')).toBeInTheDocument();
    // 面包屑两级＝知识探索 / 课程名，不含领域名（四审裁决）
    const crumbs = within(screen.getByRole('navigation', { name: '面包屑' }));
    expect(crumbs.getByText('知识探索')).toBeInTheDocument();
    expect(crumbs.getByText('实变函数')).toBeInTheDocument();
    expect(crumbs.queryByText('数学')).not.toBeInTheDocument();
    // 层级唯一事实源＝URL：知识图谱数据沿用 store，不重取
    expect(starMapCalls()).toBe(1);
  });

  it('点面包屑「知识探索」→ 清参数回领域层，图谱回来且不重取数据', async () => {
    routeEndpoints();
    renderPage();
    fireEvent.click(await courseNode('数学分析'));
    expect(await screen.findByTestId('kc-field')).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole('link', { name: '知识探索' }));
    expect(await courseNode('数学分析')).toBeInTheDocument();
    expect(screen.queryByTestId('kc-field')).not.toBeInTheDocument();
    expect(screen.getByTestId('location')).toHaveTextContent('/knowledge');
    expect(starMapCalls()).toBe(1);
  });

  it('深链 #/knowledge?course=ma 直接落课程层（刷新/收藏都落在对应层级）', async () => {
    routeEndpoints();
    renderPage('/knowledge?course=ma');
    expect(await screen.findByTestId('kc-field')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '知识探索' })).toBeInTheDocument();
    // 课程名行＝该视图唯一标题，只显一处（五审：不与图区重复）
    expect(screen.getAllByText('《数学分析》')).toHaveLength(1);
  });

  it('课程层：章从左到右成链，默认折叠，点章头展开出知识点且不画连线', async () => {
    routeEndpoints();
    renderPage('/knowledge?course=ma');
    await screen.findByTestId('kc-field');
    const chapters = [...document.querySelectorAll('.kc-chapter')];
    expect(chapters).toHaveLength(2);
    const xs = chapters.map((el) => Number((el as HTMLElement).style.left.replace('px', '')));
    expect(xs[0]).toBeLessThan(xs[1]);
    expect(document.querySelectorAll('.kc-chapter.is-folded')).toHaveLength(2);
    expect(document.querySelectorAll('.kc-node')).toHaveLength(0);
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /第1章 函数/ }));
    expect(document.querySelectorAll('.kc-node')).toHaveLength(1);
    expect(screen.getByText('确界原理')).toBeInTheDocument();
    // 用户裁决：章内不画连线（限定在章节链容器内，避开页头按钮图标里的 svg path）
    expect(document.querySelectorAll('.kc-field svg path')).toHaveLength(0);
  });

  it('课程层不挂领域下拉但排版对齐：标题仍在同一行容器，面包屑在其下方', async () => {
    routeEndpoints();
    renderPage('/knowledge?course=ma');
    await screen.findByTestId('kc-field');
    expect(screen.queryByRole('combobox', { name: '领域' })).not.toBeInTheDocument();
    const head = document.querySelector('.kn-head') as HTMLElement;
    const titleRow = head.querySelector('.kn-title-row') as HTMLElement;
    expect(titleRow).not.toBeNull();
    expect(titleRow.contains(screen.getByText('学习中心·知识探索'))).toBe(true);
    expect(head.querySelector('.kn-breadcrumb')).not.toBeNull();
    const user = userEvent.setup();
    await user.click(screen.getByRole('link', { name: '知识探索' }));
    expect(await screen.findByRole('combobox', { name: '领域' })).toBeInTheDocument();
    expect(screen.queryByTestId('kc-field')).not.toBeInTheDocument();
    expect(screen.getByTestId('location')).toHaveTextContent('/knowledge');
  });

  it('刷新按钮只重取当前视图数据（课程层不重取知识图谱）', async () => {
    routeEndpoints();
    renderPage('/knowledge?course=ma');
    await screen.findByTestId('kc-field');
    const user = userEvent.setup();
    const before = starMapCalls();
    await user.click(screen.getByRole('button', { name: /刷新/ }));
    await vi.waitFor(() => expect(mockFetch.mock.calls.length).toBeGreaterThan(1));
    expect(starMapCalls()).toBe(before);
  });

  it('?course= 指向不存在的课程（404）→ 提示「课程不存在或已下线」，面包屑仍可回退', async () => {
    mockFetch.mockImplementation((url: string) =>
      String(url).includes('/knowledge-points')
        ? jsonResponse({ detail: { code: 'COURSE_NOT_FOUND', message: '课程不存在：ghost' } }, 404)
        : jsonResponse(STAR_MAP),
    );
    renderPage('/knowledge?course=ghost');
    expect(await screen.findByText('课程不存在或已下线')).toBeInTheDocument();
    expect(screen.queryByText('该课程暂无已整理知识点')).not.toBeInTheDocument();
    expect(screen.queryByTestId('kc-field')).not.toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole('link', { name: '知识探索' }));
    expect(await courseNode('数学分析')).toBeInTheDocument();
  });

  it('知识图谱数据不可达 → 降级提示 + 空态，不白屏', async () => {
    mockFetch.mockResolvedValue(
      jsonResponse({ detail: '课程目录不可达：8901 未启动' }, 503),
    );
    renderPage();
    expect(await screen.findByText('知识图谱数据不可达')).toBeInTheDocument();
    expect(screen.getByText('课程目录暂不可达，知识图谱无课程可展示')).toBeInTheDocument();
  });
});
