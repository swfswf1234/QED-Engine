/**
 * 学习中心·课后练习核心屏单测（REQ-130 §A 单题流）
 * - 一屏一题：进入即取该领域选题计划（`GET /learn/practice/plan?domain=`），首屏＝计划第一题
 * - 领域选择器与书架同源同序（`GET /learn/star-map` 的 `domains`），默认第一个；层级唯一事实源＝URL（`?domain=`）
 * - 位次只存前端本地位（随停随进、刷新回首位），不写进 URL、不写任何表
 * - `查看解答`＝单题按需读（`GET /learn/questions/{id}/solution`），解答开在**题卡下方同屏**那一格（不弹窗），换题／换领域／刷新即清空
 * - 显示门在服务端（§6）：能出列的题必带题解，本屏因此没有「该题暂无解答」禁用态、也不复制该判据
 * - §4 序 1／序 3：卡头只写 `课程归属：〈课程名〉`（不带领域名），来源行整行不渲染
 * - §6／§10 状态模型（2026-11-22 用户令；2026-11-24 修正）：只剩**正常**与**系统异常**两类——筛选全在后端
 *   （领域只列有题的、计划只出已学到且配齐解答的题），前端**没有**「没题／还没学到／没配齐解答」
 *   三类空态；读取失败一律直报异常（带请求路径），不设 `重试`；**请求在途＝转圈待进行**，
 *   不把「还没回来」渲染成异常（2026-11-24 用户令）。
 *   §A1 排版与书架一致（页头三枚、level 4 标题）。
 * - 本轮零写面：核心屏不发任何入库／作答／题源请求，旧四区（今日面板／题源工作区／已梳习题／错题本）不在屏上
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import Practice from './Practice';
import { theme } from '../theme';
import { mockFetch } from '../test/setup';
import type { PracticePlanItem } from '../api/learn';

function LocationProbe() {
  const { pathname, search } = useLocation();
  return <span data-testid="location">{pathname}{search}</span>;
}

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
}

const STAR = {
  domains: [
    { domain_id: 'math', name: '数学', level: 'undergrad', tracks: [] },
    { domain_id: 'cs', name: '计算机科学', level: 'undergrad', tracks: [] },
  ],
  edges: [],
};

function planItem(overrides: Partial<PracticePlanItem> = {}): PracticePlanItem {
  return {
    question_id: 'q-aaaa00000001',
    index: 0,
    course_id: 'ma',
    course_label: '数学分析',
    domain_id: 'math',
    kp_id: 'kp-000000000001',
    kp_title: '开集',
    source_book: '数学分析（b05）',
    page_start: 21,
    has_solution: true,
    stem: '第一题：叙述开集的邻域刻画。',
    kind: 'quiz',
    question_type: 'short',
    options: [],
    ...overrides,
  };
}

function planBody(
  items: PracticePlanItem[],
  gate: Partial<{
    courses_total: number; courses_unlocked: number; questions_total: number;
    questions_gated: number; questions_unsolved: number;
  }> = {},
) {
  return {
    domain_id: 'math',
    items,
    total: items.length,
    gate: {
      courses_total: 1,
      courses_unlocked: 1,
      questions_total: items.length,
      questions_gated: 0,
      questions_unsolved: 0,
      ...gate,
    },
  };
}

const calls: string[] = [];

interface Routes {
  star?: unknown;
  starStatus?: number;
  plan?: unknown;
  planStatus?: number;
  solution?: unknown;
  solutionStatus?: number;
}

function route(spec: Routes = {}) {
  calls.length = 0;
  mockFetch.mockImplementation((url: string, init?: { method?: string }) => {
    const path = String(url);
    calls.push(`${init?.method ?? 'GET'} ${path}`);
    if (path.includes('/learn/star-map')) return jsonResponse(spec.star ?? STAR, spec.starStatus ?? 200);
    if (path.includes('/learn/practice/plan')) return jsonResponse(spec.plan ?? planBody([]), spec.planStatus ?? 200);
    if (path.includes('/solution')) {
      return jsonResponse(
        spec.solution ?? {
          question_id: 'q-aaaa00000001',
          answer_back: '邻域刻画：对每一点存在开区间-contained。',
          explanation: '',
          expected_answer: '存在ε邻域',
          keywords: [],
          source: 'same_page',
        },
        spec.solutionStatus ?? 200,
      );
    }
    return jsonResponse({ detail: `no route: ${path}` }, 500);
  });
}

function renderPage(path = '/practice') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ConfigProvider theme={theme}>
        <Practice />
        <LocationProbe />
      </ConfigProvider>
    </MemoryRouter>,
  );
}

const TWO_ITEMS = planBody([
  planItem({}),
  planItem({
    question_id: 'q-bbbb00000002',
    index: 1,
    kp_id: 'kp-000000000002',
    kp_title: '闭包',
    stem: '第二题：证明闭包等于全部聚点的并。',
  }),
]);

describe('学习中心·课后练习 核心屏（一屏一题）', { timeout: 20000 }, () => {
  beforeEach(() => {
    mockFetch.mockReset();
    route({ plan: TWO_ITEMS });
  });

  it('页头三枚＝使用手册／刷新／返回（统一暖白页头），大标题无图标', async () => {
    renderPage();
    const manual = await screen.findByRole('button', { name: /使用手册/ });
    expect(screen.getByRole('button', { name: /刷\s*新/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /返\s*回/ })).toBeInTheDocument();
    // 统一暖白页头：按钮不再写死白字（白字配暖白底会看不见）
    expect(manual.getAttribute('style') ?? '').not.toContain('rgb(255, 255, 255)');
    expect(document.querySelector('.qed-header')).not.toBeNull();
    const title = await screen.findByRole('heading', { name: /学习中心·课后练习/ });
    expect(title.tagName).toBe('H1');
    expect(title.querySelector('span.anticon')).toBeNull();
  });

  it('领域选择器与标题同一行，默认第一个领域即发选题请求（URL 不写也发）', async () => {
    renderPage();
    expect(await screen.findByRole('combobox', { name: '领域' })).toBeInTheDocument();
    await waitFor(() => expect(calls.find((c) => c.includes('/learn/practice/plan'))).toBeTruthy());
    expect(calls.find((c) => c.includes('/learn/practice/plan'))).toContain('domain=math');
  });

  it('首屏＝计划第一题：卡头只写课程名（不带领域名）＋知识点，题面出正文，不显示「第 N / M 题」位次', async () => {
    renderPage();
    expect(await screen.findByText('课程归属：数学分析')).toBeInTheDocument();
    expect(screen.queryByText(/课程归属：.*·/)).not.toBeInTheDocument();
    expect(screen.getByText(/知识点：开集/)).toBeInTheDocument();
    expect(screen.getByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
    expect(screen.queryByText(/第\s*\d+\s*\/\s*\d+\s*题/)).not.toBeInTheDocument();
    expect(screen.queryByText(/第 1 /)).not.toBeInTheDocument();
  });

  it('上一题／下一题＝本地位次推进：首题禁用上一题，推进到末题禁用下一题，位次不进 URL', async () => {
    renderPage();
    const next = await screen.findByRole('button', { name: /下一题/ });
    const prev = screen.getByRole('button', { name: /上一题/ });
    expect(prev).toBeDisabled();
    fireEvent.click(next);
    expect(await screen.findByText(/第二题：证明闭包/)).toBeInTheDocument();
    expect(screen.getByText(/知识点：闭包/)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole('button', { name: /下一题/ })).toBeDisabled());
    expect(screen.getByTestId('location').textContent).toBe('/practice');
  });

  it('查看解答＝题卡下方同屏展开解答框（不弹窗），收起后位次不自动推进', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /查\s看\s解\s答|查看解答/ }));
    const box = await screen.findByTestId('solution-box');
    expect(within(box).getByText(/邻域刻画/)).toBeInTheDocument();
    expect(within(box).getByText('参考答案')).toBeInTheDocument();
    expect(within(box).getByText('题解出处：本题所在页')).toBeInTheDocument();
    expect(calls.filter((c) => c.includes('/questions/q-aaaa00000001/solution'))).toHaveLength(1);
    // 解答框不是浮层：整屏没有「习题解答」标题的 dialog
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /收起解答/ }));
    await waitFor(() => expect(screen.queryByTestId('solution-box')).not.toBeInTheDocument());
    // 收起不推进位次：「上一题」仍禁用（还在第一题），解答请求也只发过一次
    expect(screen.getByRole('button', { name: /上一题/ })).toBeDisabled();
    expect(screen.getByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
    expect(calls.filter((c) => c.includes('/solution'))).toHaveLength(1);
  });

  it('换题即清空解答框：解答永远属于当前这一题，不跨题残留（§5）', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /查看解答/ }));
    expect(await screen.findByTestId('solution-box')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /下一题/ }));
    expect(await screen.findByText(/第二题：证明闭包/)).toBeInTheDocument();
    expect(screen.queryByTestId('solution-box')).not.toBeInTheDocument();
    expect(screen.queryByText(/邻域刻画/)).not.toBeInTheDocument();
    // 按钮回到「查看解答」，再点为第二题另取一次
    fireEvent.click(screen.getByRole('button', { name: /查看解答/ }));
    await waitFor(() => expect(screen.getByTestId('solution-box')).toBeInTheDocument());
    expect(calls.filter((c) => c.includes('/questions/q-bbbb00000002/solution'))).toHaveLength(1);
  });

  it('显示门在服务端：本屏不复制 `has_solution` 判据，没有「该题暂无解答」禁用态（§6）', async () => {
    route({
      plan: planBody([planItem({ has_solution: false, kind: 'quiz' })]),
    });
    renderPage();
    const button = await screen.findByRole('button', { name: /查看解答/ });
    expect(button).not.toBeDisabled();
    expect(screen.queryByText('该题暂无解答')).not.toBeInTheDocument();
    fireEvent.click(button);
    expect(await screen.findByTestId('solution-box')).toBeInTheDocument();
  });

  it('解答请求失败：解答框内直接报异常（不带重试按钮），题卡位次不动', async () => {
    route({ plan: TWO_ITEMS, solution: null, solutionStatus: 500 });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /查看解答/ }));
    const box = await screen.findByTestId('solution-box');
    // 2026-11-22 用户令：失败直接报异常、不设重试，异常带可定位信息
    expect(await within(box).findByTestId('solution-error')).toBeInTheDocument();
    expect(within(box).getByText(/解答读取失败/)).toBeInTheDocument();
    expect(within(box).queryByRole('button', { name: /重\s*试/ })).not.toBeInTheDocument();
    expect(screen.getByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
  });

  it('解答失败后收起再展开可重新取一次（本面无独立重试入口）', async () => {
    route({ plan: TWO_ITEMS, solution: null, solutionStatus: 500 });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /查看解答/ }));
    expect(await screen.findByTestId('solution-error')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /收起解答/ }));
    route({ plan: TWO_ITEMS, solution: { question_id: 'q-aaaa00000001', answer_back: '恢复后的解答正文', explanation: '', expected_answer: '', keywords: [], source: 'same_page' }, solutionStatus: 200 });
    fireEvent.click(screen.getByRole('button', { name: /查看解答/ }));
    const box = await screen.findByTestId('solution-box');
    expect(await within(box).findByText(/恢复后的解答正文/)).toBeInTheDocument();
  });

  it('空题列不再有业务空态：一律按系统异常直报，不解释「为什么没题」', async () => {
    // 2026-11-22 用户令：筛选全在后端（领域只列有题的、计划只出已学到且配齐解答的题），
    // 前端因此没有「没题／还没学到／没配齐解答」三类空态，空题列按异常直报。
    route({ plan: planBody([], { questions_total: 0, questions_gated: 0, questions_unsolved: 0, courses_unlocked: 1 }) });
    const first = renderPage();
    const box = await screen.findByTestId('practice-error');
    expect(within(box).getByText(/练习数据读取失败/)).toBeInTheDocument();
    expect(screen.queryByText('这个领域还没有可练的题')).not.toBeInTheDocument();
    expect(screen.queryByText(/还没学到/)).not.toBeInTheDocument();
    expect(screen.queryByText(/还没配齐解答/)).not.toBeInTheDocument();
    first.unmount();

    route({ plan: planBody([], { courses_total: 2, courses_unlocked: 0, questions_total: 9, questions_gated: 9 }) });
    const second = renderPage('/practice?domain=cs');
    expect(await screen.findByTestId('practice-error')).toBeInTheDocument();
    expect(screen.queryByText(/这些课程还没学到/)).not.toBeInTheDocument();
    second.unmount();

    route({ plan: planBody([], { courses_total: 1, courses_unlocked: 1, questions_total: 6, questions_gated: 0, questions_unsolved: 6 }) });
    renderPage('/practice?domain=cs');
    expect(await screen.findByTestId('practice-error')).toBeInTheDocument();
    expect(screen.queryByText(/这些题还没配齐解答/)).not.toBeInTheDocument();
  });

  it('请求在途＝转圈待进行（2026-11-24 用户令）：响应未回不渲染「未返回可练的题」异常', async () => {
    // 换领域重取的那一趟：请求挂起期间只出转圈，不冒出空结果异常；响应回来即出题
    const gate: { release: ((body: unknown) => void) | null } = { release: null };
    mockFetch.mockImplementation((url: string) => {
      const path = String(url);
      calls.push(`GET ${path}`);
      if (path.includes('/learn/star-map')) return jsonResponse(STAR);
      if (path.includes('/learn/practice/plan')) {
        return new Promise((resolve) => {
          gate.release = (body: unknown) => resolve(jsonResponse(body));
        });
      }
      return jsonResponse({ detail: `no route: ${path}` }, 500);
    });
    renderPage();
    // 首屏请求在途：转圈在场、异常缺席
    await waitFor(() => expect(calls.some((c) => c.includes('/learn/practice/plan'))).toBe(true));
    expect(document.querySelector('.ant-spin')).not.toBeNull();
    expect(screen.queryByTestId('practice-error')).not.toBeInTheDocument();
    // 放行响应：异常退场、题目进场
    gate.release?.(TWO_ITEMS);
    expect(await screen.findByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
    expect(screen.queryByTestId('practice-error')).not.toBeInTheDocument();
  });

  it('课程目录不可达：直接报异常（带请求路径），不设重试按钮', async () => {
    route({ plan: { detail: '课程目录不可达：ConnectionError' }, planStatus: 503 });
    renderPage();
    expect(await screen.findByText('课程目录不可达')).toBeInTheDocument();
    const alert = screen.getByText('课程目录不可达').closest('.ant-alert') as HTMLElement;
    // 2026-11-22 用户令：异常可带请求与状态信息，但不得漏端口号与内部裸错误串
    expect(alert.textContent).toMatch(/GET \/learn\/courses/);
    expect(alert.textContent).not.toMatch(/ConnectionError|8900/);
    expect(within(alert).queryByRole('button', { name: /重\s*试/ })).not.toBeInTheDocument();
  });

  it('练习数据不可达：直接报异常，不设重试按钮', async () => {
    route({ plan: null, planStatus: 503 });
    renderPage();
    const box = await screen.findByTestId('practice-error');
    expect(within(box).getByText(/练习数据读取失败/)).toBeInTheDocument();
    expect(within(box).queryByRole('button', { name: /重\s*试/ })).not.toBeInTheDocument();
  });

  it('没有领域可选：不出现业务空态，且不发选题请求', async () => {
    // 2026-11-22 用户令：领域下拉只列已有题的领域；空清单不再渲染「还没有可练的领域」话术
    route({ star: { domains: [], edges: [] } });
    renderPage();
    await waitFor(() => expect(calls.some((c) => c.includes('/learn/star-map'))).toBe(true));
    expect(screen.queryByText(/还没有可练的领域/)).not.toBeInTheDocument();
    expect(calls.some((c) => c.includes('/learn/practice/plan'))).toBe(false);
  });

  it('切换领域＝写 ?domain= 并按该领域重取计划；?domain= 深链直达', async () => {
    renderPage();
    fireEvent.mouseDown(await screen.findByRole('combobox', { name: '领域' }));
    fireEvent.click(await screen.findByText('计算机科学'));
    await waitFor(() => expect(screen.getByTestId('location').textContent).toBe('/practice?domain=cs'));
    await waitFor(() => expect(calls.filter((c) => c.includes('/learn/practice/plan')).at(-1)).toContain('domain=cs'));
  });

  it('「刷新」＝重取选题计划并回到第一题（不重挂整块、位次不落库）', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /下一题/ }));
    expect(await screen.findByText(/第二题：证明闭包/)).toBeInTheDocument();
    const before = calls.filter((c) => c.includes('/learn/practice/plan')).length;
    fireEvent.click(screen.getByRole('button', { name: /刷\s*新/ }));
    await waitFor(() => expect(calls.filter((c) => c.includes('/learn/practice/plan')).length).toBeGreaterThan(before));
    expect(await screen.findByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
  });

  it('知识点标记的两种回落：`kp_id` 空＝课程级题，标题解不出＝退回标 `kp_id` 原值', async () => {
    route({
      plan: planBody([
        planItem({ kp_id: '', kp_title: '' }),
        planItem({ question_id: 'q-bbbb00000002', kp_id: 'kp-cccc', kp_title: '' }),
      ]),
    });
    renderPage();
    expect(await screen.findByText('课程级题')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /下一题/ }));
    expect(await screen.findByText(/知识点：kp-cccc/)).toBeInTheDocument();
  });

  it('来源行整行不渲染：书名与页码都在也不出「来源：」（§4 序 3，用户 2026-11-18 裁「人读不懂」）', async () => {
    route({
      plan: planBody([
        planItem({}),
        planItem({
          question_id: 'q-bbbb00000002',
          index: 1,
          kp_id: 'kp-000000000002',
          kp_title: '闭包',
          stem: '第二题：证明闭包等于全部聚点的并。',
          source_book: '',
          page_start: null,
        }),
      ]),
    });
    renderPage();
    expect(await screen.findByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
    expect(screen.queryByText(/^来源：/)).not.toBeInTheDocument();
    expect(screen.queryByText(/数学分析（b05）/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /下一题/ }));
    await waitFor(() => expect(screen.getByText(/第二题：证明闭包/)).toBeInTheDocument());
    expect(screen.queryByText(/^来源：/)).not.toBeInTheDocument();
  });

  it('本轮零写面、零旧四区：不发题源／入库／作答／到期／错题请求，屏上无今日面板与题源工作区', async () => {
    renderPage('/practice?domain=math');
    expect(await screen.findByText(/第一题：叙述开集的邻域刻画/)).toBeInTheDocument();
    expect(calls.some((c) => /question-books|\/learn\/questions\?|review\/due|mistakes|attempts/.test(c))).toBe(false);
    expect(calls.filter((c) => c.startsWith('POST'))).toHaveLength(0);
    expect(screen.queryByText('今日面板')).not.toBeInTheDocument();
    expect(screen.queryByText('题源工作区')).not.toBeInTheDocument();
    expect(screen.queryByText('错题本')).not.toBeInTheDocument();
  });

  it('面间零跳转：无「去学正文／去工作台」类入口；使用手册直落课后练习册', async () => {
    renderPage();
    await screen.findByText(/第一题：叙述开集的邻域刻画/);
    expect(screen.queryByRole('link', { name: /正文|工作台|书架/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /使用手册/ }));
    const dialog = await screen.findByRole('dialog');
    expect(await within(dialog).findByText(/课后练习/)).toBeInTheDocument();
  });
});
