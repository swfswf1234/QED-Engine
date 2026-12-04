/**
 * 课程层视图单测（章节链口径，用户 2026-12-04 裁决）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * - 章从左到右成一条链；章内知识点按学习顺序从上到下；默认折叠，点章头展开
 * - 不画连线：知识点关系只进悬停卡，图上无图例行、无边图元
 * - 本视图只承载主体（《课程名》行＋介绍＋章节链/空态/降级提示）；页头与面包屑归 Knowledge.tsx
 * - 无父／悬空父的 point 不进图，也不出现「未归档」
 */
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ConfigProvider } from 'antd';
import CourseKnowledge from './CourseKnowledge';
import { theme } from '../theme';
import { mockFetch } from '../test/setup';
import { useCourseKnowledgeStore } from '../stores/courseKnowledge';

const OUTLINE_ROWS = [
  { kp_id: 'k1', course_id: 'ma', name: '第1章 函数', norm_key: '第1章 函数', node_kind: 'outline', parent_kp_id: null, depth: 1, order_hint: 1, type: null, summary: '', anchors: [], book_ref: 'b05' },
  { kp_id: 'k2', course_id: 'ma', name: '第2章 极限', norm_key: '第2章 极限', node_kind: 'outline', parent_kp_id: null, depth: 1, order_hint: 10, type: null, summary: '', anchors: [], book_ref: 'b05' },
  { kp_id: 'k11', course_id: 'ma', name: '1.1 映射', norm_key: '1.1 映射', node_kind: 'outline', parent_kp_id: 'k1', depth: 2, order_hint: 2, type: null, summary: '', anchors: [], book_ref: 'b05' },
  { kp_id: 'k21', course_id: 'ma', name: '2.1 数列极限', norm_key: '2.1 数列极限', node_kind: 'outline', parent_kp_id: 'k2', depth: 2, order_hint: 11, type: null, summary: '', anchors: [], book_ref: 'b05' },
  { kp_id: 'p1', course_id: 'ma', name: '确界原理', norm_key: '确界原理', node_kind: 'point', parent_kp_id: 'k1', depth: null, order_hint: 3, type: 'concept', summary: '有上界数集必有上确界', anchors: [{ kind: 'page', page: 5 }], book_ref: null },
  { kp_id: 'p2', course_id: 'ma', name: '散落的知识点', norm_key: '散落的知识点', node_kind: 'point', parent_kp_id: null, depth: null, order_hint: null, type: null, summary: '', anchors: [], book_ref: null },
];

function overviewOf(courseExtra: Record<string, unknown>, points: unknown[]) {
  return {
    course: { course_id: 'ma', name: '数学分析', track: '分析学', domain_id: 'math', description: '极限、连续与一元微积分', ...courseExtra },
    points,
    total: points.length,
    truncated: false,
    candidate_total: 0,
  };
}

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }));
}

function routeReads(body: unknown = overviewOf({}, OUTLINE_ROWS)) {
  mockFetch.mockImplementation(() => jsonResponse(body));
}

function renderView(courseId = 'ma') {
  return render(
    <ConfigProvider theme={theme}>
      <CourseKnowledge courseId={courseId} />
    </ConfigProvider>,
  );
}

describe('课程层章节链视图 CourseKnowledge', { timeout: 15000 }, () => {
  beforeEach(() => {
    useCourseKnowledgeStore.setState({ courseId: null, course: null, rows: [], loading: false, error: null, notFound: false });
    mockFetch.mockReset();
  });

  it('《课程名》＋介绍 + 章节链（章从左到右，按 unit_id 升序）', async () => {
    routeReads();
    renderView();
    expect(await screen.findByText('《数学分析》')).toBeInTheDocument();
    expect(screen.getByText('极限、连续与一元微积分')).toBeInTheDocument();
    const chapters = [...document.querySelectorAll('.kc-chapter')];
    expect(chapters).toHaveLength(2);
    const xs = chapters.map((el) => Number((el as HTMLElement).style.left.replace('px', '')));
    expect(xs[0]).toBeLessThan(xs[1]);
    expect(chapters[0].textContent).toContain('第1章 函数');
    expect(chapters[1].textContent).toContain('第2章 极限');
  });

  it('默认折叠：章头可点，知识点不显示', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    expect(document.querySelectorAll('.kc-chapter.is-folded')).toHaveLength(2);
    expect(document.querySelectorAll('.kc-node')).toHaveLength(0);
  });

  it('点章头展开：该章知识点按学习顺序从上到下', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /第1章 函数/ }));
    const nodes = [...document.querySelectorAll('.kc-node')];
    expect(nodes).toHaveLength(2);
    expect(nodes[0].textContent).toContain('1.1 映射');
    expect(nodes[1].textContent).toContain('确界原理');
    const ys = nodes.map((el) => Number((el as HTMLElement).style.top.replace('px', '')));
    expect(ys[0]).toBeLessThan(ys[1]);
  });

  it('再点章头收起', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    const user = userEvent.setup();
    const head = screen.getByRole('button', { name: /第1章 函数/ });
    await user.click(head);
    expect(document.querySelectorAll('.kc-node')).toHaveLength(2);
    await user.click(head);
    expect(document.querySelectorAll('.kc-node')).toHaveLength(0);
  });

  it('不画连线：无边图元、无图例行；关系只进悬停卡', async () => {
    const withRel = OUTLINE_ROWS.map((row) =>
      row.kp_id === 'p1' ? { ...row, meta: { relations: [{ target: '1.1 映射', kind: 'prerequisite' }] } } : row,
    );
    routeReads(overviewOf({}, withRel));
    renderView();
    await screen.findByText('《数学分析》');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /第1章 函数/ }));
    expect(document.querySelectorAll('svg path')).toHaveLength(0);
    expect(screen.queryByText(/实线＝先修/)).not.toBeInTheDocument();
    await user.hover(screen.getByText('确界原理'));
    expect(await screen.findByRole('tooltip')).toHaveTextContent('先修');
    expect(screen.getByRole('tooltip')).toHaveTextContent('映射');
  });

  it('无父的 point 不进学习面，也不出现「未归档」', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /第1章 函数/ }));
    await user.click(screen.getByRole('button', { name: /第2章 极限/ }));
    expect(screen.queryByText('散落的知识点')).not.toBeInTheDocument();
    expect(screen.queryByText('未归档')).not.toBeInTheDocument();
  });

  it('视图内不挂领域下拉（回领域层只经面包屑）', async () => {
    routeReads();
    const { container } = renderView();
    await screen.findByText('《数学分析》');
    expect(container.querySelector('.kn-course')).not.toBeNull();
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
  });

  it('只留知识点结构：无统计行/轨迹 Tag/待选池/手工登记/候选抽屉，且不请求候选池', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    expect(screen.queryByText(/已确认 \d/)).not.toBeInTheDocument();
    expect(screen.queryByText(/待选/)).not.toBeInTheDocument();
    expect(screen.queryByText(/轨迹/)).not.toBeInTheDocument();
    expect(screen.queryByText(/待选池/)).not.toBeInTheDocument();
    expect(screen.queryByText(/手工登记/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /登记候选|确认|驳回|改用此版/ })).not.toBeInTheDocument();
    expect(mockFetch.mock.calls.every((c) => !String(c[0]).includes('/kp-details'))).toBe(true);
  });

  it('单次取数：只发一次 knowledge-points?include_outline=true', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    expect(mockFetch.mock.calls).toHaveLength(1);
    expect(String(mockFetch.mock.calls[0][0])).toContain('include_outline=true');
  });

  // REQ-147 W2：读量封顶必须显式说出来——图上的行数是「载入数」，不是「该课全量」
  it('触顶才出「本次只载入 N 条（该课共 M 条）」一行；未触顶一个字不出', async () => {
    routeReads({ ...overviewOf({}, OUTLINE_ROWS.slice(0, 2)), total: 3001, truncated: true });
    const first = renderView();
    await screen.findByText('《数学分析》');
    const notice = screen.getByText(/本次只载入/);
    expect(notice.textContent).toContain('2');
    expect(notice.textContent).toContain('3001');
    expect(notice).not.toHaveTextContent(/未整理|已确认 \d|轨迹|复习/);
    first.unmount();

    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    expect(screen.queryByText(/本次只载入/)).not.toBeInTheDocument();
  });

  it('无已整理知识点 → 空态「该课程暂无已整理知识点」，课程名与介绍照常显示', async () => {
    routeReads(overviewOf({}, []));
    renderView('complex_analysis');
    expect(await screen.findByText('该课程暂无已整理知识点')).toBeInTheDocument();
    expect(screen.getByText('《数学分析》')).toBeInTheDocument();
    expect(screen.getByText('极限、连续与一元微积分')).toBeInTheDocument();
  });

  it('只有章节（outline 行，无 point）也出章节链；全是无父 point → 走空态', async () => {
    routeReads(overviewOf({}, [OUTLINE_ROWS[0], OUTLINE_ROWS[1]]));
    const first = renderView();
    await screen.findByText('《数学分析》');
    expect(document.querySelectorAll('.kc-chapter')).toHaveLength(2);
    expect(screen.queryByText('该课程暂无已整理知识点')).not.toBeInTheDocument();
    first.unmount();

    routeReads(overviewOf({}, [OUTLINE_ROWS[5]]));
    renderView('complex_analysis');
    expect(await screen.findByText('该课程暂无已整理知识点')).toBeInTheDocument();
  });

  it('介绍缺失 → 只显示《课程名》，不留占位', async () => {
    routeReads(overviewOf({ description: '' }, OUTLINE_ROWS));
    renderView();
    expect(await screen.findByText('《数学分析》')).toBeInTheDocument();
    expect(screen.queryByText('极限、连续与一元微积分')).not.toBeInTheDocument();
  });

  it('视图内零导航按钮（回退归面包屑）、无跨界出口、不发复习聚合', async () => {
    routeReads();
    renderView();
    await screen.findByText('《数学分析》');
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
    expect(screen.queryByText('学习中心·知识探索')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /进入学习工作台|今日复习|返回/ })).not.toBeInTheDocument();
    expect(mockFetch.mock.calls.every((c) => !String(c[0]).includes('/learn/review/due'))).toBe(true);
  });

  it('知识点存储未接入（503）→ 明确提示 + 重试，不白屏也不误报空态', async () => {
    mockFetch.mockImplementation(() => jsonResponse({ detail: '知识点存储未接入（数据库不可达或未配置）' }, 503));
    renderView();
    expect(await screen.findByText('知识点数据不可达')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /重\s*试/ })).toBeInTheDocument();
    expect(screen.queryByText('该课程暂无已整理知识点')).not.toBeInTheDocument();
  });

  it('课程不存在（404）→ 「课程不存在或已下线」，不显示重试也不误报空态', async () => {
    mockFetch.mockImplementation(() =>
      jsonResponse({ detail: { code: 'COURSE_NOT_FOUND', message: '课程不存在：ghost' } }, 404),
    );
    renderView('ghost');
    expect(await screen.findByText('课程不存在或已下线')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /重\s*试/ })).not.toBeInTheDocument();
    expect(screen.queryByText('该课程暂无已整理知识点')).not.toBeInTheDocument();
  });

  it('切换 courseId 只重取该课数据：旧课程名不残留', async () => {
    mockFetch.mockImplementation((url: string) => {
      const matched = /courses\/([^/]+)\/knowledge-points/.exec(String(url));
      return jsonResponse(overviewOf({ course_id: matched?.[1], name: matched?.[1] === 'ra' ? '实变函数' : '数学分析' }, OUTLINE_ROWS));
    });
    const { rerender } = renderView('ma');
    expect(await screen.findByText('《数学分析》')).toBeInTheDocument();
    rerender(
      <ConfigProvider theme={theme}>
        <CourseKnowledge courseId="ra" />
      </ConfigProvider>,
    );
    expect(await screen.findByText('《实变函数》')).toBeInTheDocument();
    expect(screen.queryByText('《数学分析》')).not.toBeInTheDocument();
  });

  it('数据不可达后点「重试」＝只重取该课数据并出章节链', async () => {
    let failed = true;
    mockFetch.mockImplementation(() => {
      const status = failed ? 503 : 200;
      const body = failed ? { detail: '知识点存储未接入' } : overviewOf({}, OUTLINE_ROWS);
      failed = false;
      return jsonResponse(body, status);
    });
    renderView();
    await screen.findByText('知识点数据不可达');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /重\s*试/ }));
    await screen.findByText('《数学分析》');
    expect(document.querySelectorAll('.kc-chapter')).toHaveLength(2);
    expect(mockFetch.mock.calls.every((c) => String(c[0]).includes('/knowledge-points'))).toBe(true);
  });
});
