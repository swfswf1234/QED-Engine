import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act, render, screen, waitFor, within, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { App as AntApp, ConfigProvider } from 'antd';
import Console from './Console';
import { theme } from '../theme';
import { mockFetch } from '../test/setup';
import { useRuntimeStore } from '../stores/runtime';

// ECharts 依赖 canvas，jsdom 不可用；以占位组件透出 option.series 供断言（同 Dashboard.test）
vi.mock('../components/EChart', () => ({
  default: ({ option }: { option: { series?: { data?: unknown[] }[] } }) => (
    <div data-testid="echart" data-series={JSON.stringify(option.series ?? [])} />
  ),
}));

/** App.useApp().message spy（message 提示断言用） */
const messageSpies = { success: vi.fn(), warning: vi.fn(), error: vi.fn() };
vi.mock('antd', async (importOriginal) => {
  const actual = await importOriginal<typeof import('antd')>();
  // Object.assign 保留 App 组件函数本身，仅覆盖 useApp（spread 会毁掉组件）
  return {
    ...actual,
    App: Object.assign(actual.App, { useApp: () => ({ message: messageSpies }) }),
  };
});

function mockApi(routes: Record<string, unknown>) {
  mockFetch.mockImplementation((url: string) => {
    const hit = Object.keys(routes).find((k) => url.includes(k));
    if (!hit) return Promise.reject(new TypeError(`no route: ${url}`));
    return Promise.resolve(
      new Response(JSON.stringify(routes[hit]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
  });
}

const servicesFixture = {
  services: [
    { name: 'config', label: 'QED 管理服务（配置中心）', port: 8900, log_path: 'logs/config.log', status: 'online', pid: null, started_at: null, reason: '' },
    { name: 'tracker', label: 'QED-Tracker 文档下载服务', port: 8901, log_path: 'logs/tracker.log', status: 'offline', pid: null, started_at: null, reason: '未启动' },
    { name: 'axiom', label: 'Axiom-Flow 文档解析服务', port: 8902, log_path: 'logs/axiom.log', status: 'online', pid: 100, started_at: '2026-08-16T10:00:00', reason: '' },
    { name: 'web', label: 'QED 前端服务', port: 8903, log_path: 'logs/web.log', status: 'online', pid: 200, started_at: '2026-08-16T10:00:00', reason: '' },
  ],
};

const dbFixture = { reachable: true, reason: '', checked_at: '2026-08-16T10:00:00' };

// 槽位状态 fixtures（PLAN-046 v3 五字段卡：GET /models/{slot}；select 键须排在槽位键前——mockApi 按 includes 先命中先匹配）
// 2026-12-06 用户裁决：API 模式停用 → 来源只剩「本地部署」；文字模型只剩 Qwen4（llama.cpp）与 9B（LM Studio）
// 2026-12-08 用户裁决（REQ-207）：Qwen4 扩为 64K/128K 双档部署身份，下拉两档可选
const SOURCE_OPTIONS = [
  { value: 'local', label: '本地部署', status: 'available' },
];
const EMBEDDING_SOURCE_OPTIONS = [
  { value: 'api', label: 'API 调用', status: 'pending' },
];
const slotTextLocal = {
  slot: 'text', source: 'local', channel: 'llamacpp', runtime: 'llamacpp',
  identity: 'qwen4-35b-a3b-64k', model: 'qwen4-35b-a3b-64k', provider: 'llamacpp',
  base_url: 'http://127.0.0.1:5001/v1',
  description: 'Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）',
  ready: false, availability: '未就绪',
  source_options: SOURCE_OPTIONS,
  // 2026-12-07 用户裁决：文字槽位取消 Docker 选项、新增 strata
  // （2026-12-15 strata 上线：status 由后端派生为 available）
  channel_options: [
    { value: 'default', label: '默认', status: 'available' },
    { value: 'llamacpp', label: 'llama.cpp', status: 'available' },
    { value: 'lmstudio', label: 'LM Studio', status: 'available' },
    { value: 'strata', label: 'strata', status: 'available' },
  ],
  options: [
    { value: 'qwen4-35b-a3b-64k', label: 'qwen4-35b-a3b-64k', description: 'Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）' },
    { value: 'qwen4-35b-a3b-128k', label: 'qwen4-35b-a3b-128k', description: 'Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（128K 长上下文档）' },
  ],
  notes: [], error: '',
};
const slotVisionLocal = {
  slot: 'vision', source: 'local', channel: 'docker', runtime: 'docker',
  identity: 'mineru', model: 'mineru', provider: 'mineru', base_url: 'http://127.0.0.1:5002',
  description: 'MinerU 文档解析模型，支持Docker部署',
  ready: false, availability: '未就绪',
  source_options: SOURCE_OPTIONS,
  // 2026-12-07 用户裁决：图像槽位取消 llama.cpp 与 LM Studio 选项，只留 Docker
  channel_options: [
    { value: 'default', label: '默认', status: 'available' },
    { value: 'docker', label: 'Docker', status: 'available' },
  ],
  options: [{ value: 'mineru', label: 'mineru', description: 'MinerU 文档解析模型，支持Docker部署' }],
  notes: [], error: '',
};
const slotEmbeddingApi = {
  slot: 'embedding', source: 'api', channel: 'direct', runtime: '',
  identity: 'text-embedding-v4', model: 'text-embedding-v4', provider: 'qwen',
  description: '通义文本向量模型 v4', ready: true, availability: '可用',
  source_options: EMBEDDING_SOURCE_OPTIONS, channel_options: [],
  options: [{ value: 'text-embedding-v4', label: 'text-embedding-v4', description: '通义文本向量模型 v4' }],
  notes: [], error: '',
};
const slotRoutes = {
  '/models/text/select': { name: 'text', status: 'selected' },
  '/models/vision/select': { name: 'vision', status: 'selected' },
  '/models/text': slotTextLocal,
  '/models/vision': slotVisionLocal,
  '/models/embedding': slotEmbeddingApi,
};

const baseRoutes = {
  '/services': servicesFixture,
  '/config/database': dbFixture,
  ...slotRoutes,
};

function renderConsole() {
  return render(
    <MemoryRouter>
      <ConfigProvider theme={theme}>
        <AntApp>
          <Console />
        </AntApp>
      </ConfigProvider>
    </MemoryRouter>,
  );
}

/** 依赖组件卡定位：按标题 span 作用域查询（避免命中类型字段与标题同文的单元格） */
function getDepCard(title: string): HTMLElement {
  return screen.getByText(title, { selector: '.ant-card-head-title span' }).closest('.ant-card') as HTMLElement;
}

/** 点击 antd Select 下拉选项（下拉 portal 中选项内容节点可能与其他节点同文，优先取 option-content） */
async function pickSelectOption(text: string) {
  const matches = await screen.findAllByText(text);
  const target = matches.find((el) => el.className.includes('ant-select-item-option-content')) ?? matches[matches.length - 1];
  await userEvent.setup().click(target);
}

describe('控制台 Console（Phase 2）', () => {
  beforeEach(() => {
    useRuntimeStore.setState({
      services: [], dbStatus: null, loading: false, error: null, dbError: null,
      gpu: null, gpuError: null,
      slots: { text: null, vision: null, embedding: null },
      slotErrors: { text: null, vision: null, embedding: null },
      keys: null, modelsConfig: null, testing: null, pendingOps: [],
    });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
    messageSpies.success.mockClear();
    messageSpies.warning.mockClear();
    messageSpies.error.mockClear();
  });

  it('渲染四服务卡 + 基础设施/资源监控区（三区结构）；副标题、命名去括号', async () => {
    const routes = {
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/monitor/qwen': { reachable: false, reason: '未启动' },
      '/monitor/mineru': { reachable: false, reason: '未启动' },
    };
    mockApi(routes);
    renderConsole();
    // 副标题
    expect(screen.getByText('QED 服务管理 + 资源监控')).toBeInTheDocument();
    // 蓝图/档案蓝视觉根节点
    expect(document.querySelector('.qed-admin-console')).not.toBeNull();
    // 命名：8900/8903 无括号，8901/8902 沿用后端 label
    expect(await screen.findByText('QED 管理服务')).toBeInTheDocument();
    expect(screen.getByText('QED-Tracker')).toBeInTheDocument();
    expect(screen.getByText('Axiom-Flow')).toBeInTheDocument();
    expect(screen.getByText('QED 前端服务')).toBeInTheDocument();
    // 端口在卡内（标题不带 :port；PORT 行只写数字，不带「端口」二字）
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    expect(screen.getAllByText('8900').length).toBeGreaterThan(0);
    expect(screen.getAllByText('8903').length).toBeGreaterThan(0);
    expect(screen.queryByText(/端口 8900/)).not.toBeInTheDocument();
    expect(screen.queryByText(/端口 8903/)).not.toBeInTheDocument();
    // 三区节标题：服务管理 / 基础设施 / 资源监控
    expect(screen.getByText('服务管理')).toBeInTheDocument();
    expect(screen.getByText('基础设施')).toBeInTheDocument();
    expect(screen.getByText('资源监控')).toBeInTheDocument();
    expect(screen.queryByText('服务监控')).not.toBeInTheDocument();
    expect(screen.queryByText('本地模型')).not.toBeInTheDocument();
    // 基础设施区：元数据库卡；资源监控区：文字/图像模型卡（向量卡按 2026-10-03 裁决不显示）
    expect(getDepCard('元数据库')).toBeInTheDocument();
    expect(getDepCard('文字模型')).toBeInTheDocument();
    expect(getDepCard('图像模型')).toBeInTheDocument();
    expect(screen.queryByText('向量模型')).not.toBeInTheDocument();
    // 「当前在跑（API/本地）」标注行已删（占用视角取代，ARCH-037）
    expect(screen.queryByText(/当前在跑/)).not.toBeInTheDocument();
    // 状态与原因
    await waitFor(() => {
      expect(screen.getByText(/离线（未启动）/)).toBeInTheDocument();
    });
  });

  it('离线服务提供启动按钮；停止/重启需受控确认框（破坏性操作）', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    // tracker 离线 → 启动按钮（8901 卡内）
    const trackerCard = screen.getByText('QED-Tracker').closest('.ant-card')!;
    const startBtn = within(trackerCard as HTMLElement).getByRole('button', { name: /启动/ });
    expect(startBtn).toBeInTheDocument();
    // axiom 在线 → 停止/重启按钮；点击停止触发受控确认框（非静态 Modal.confirm）
    const axiomCard = screen.getByText('Axiom-Flow').closest('.ant-card')!;
    const stopBtns = within(axiomCard as HTMLElement).getAllByRole('button', { name: /停止/ });
    expect(stopBtns.length).toBeGreaterThan(0);
    await userEvent.setup().click(stopBtns[0]);
    expect(await screen.findByText(/确认停止「Axiom-Flow」/)).toBeInTheDocument();
    // 取消 → 确认框关闭，不触发操作（antd 5.29 两字按钮自动加空格：取 消）
    // 注：Modal 关闭动画在 jsdom 中不结束（rc-motion 依赖 transitionend），
    // 故以「无操作请求发出」验证取消语义，而非等待弹窗从 DOM 消失。
    const callsBeforeCancel = mockFetch.mock.calls.length;
    await userEvent.setup().click(screen.getByRole('button', { name: /取\s*消/ }));
    await new Promise((r) => setTimeout(r, 50));
    expect(mockFetch.mock.calls.length).toBe(callsBeforeCancel);
  });

  it('启动确认框正文给启动语义（DEFECT-006：启动不得回落「重启」文案）', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    const trackerCard = screen.getByText('QED-Tracker').closest('.ant-card')!;
    await userEvent.setup().click(within(trackerCard as HTMLElement).getByRole('button', { name: /启动/ }));
    expect(await screen.findByText(/确认启动「QED-Tracker」/)).toBeInTheDocument();
    expect(screen.getByText(/启动该服务，将拉起对应端口进程/)).toBeInTheDocument();
    expect(screen.queryByText(/重启会中断当前运行中的任务/)).not.toBeInTheDocument();
  });

  it('重启确认框正文给重启语义（在线服务重启仍提示中断在跑任务）', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    const axiomCard = screen.getByText('Axiom-Flow').closest('.ant-card')!;
    await userEvent.setup().click(within(axiomCard as HTMLElement).getByRole('button', { name: /重启/ }));
    expect(await screen.findByText(/确认重启「Axiom-Flow」/)).toBeInTheDocument();
    expect(screen.getByText(/重启会中断当前运行中的任务/)).toBeInTheDocument();
    expect(screen.queryByText(/启动该服务，将拉起对应端口进程/)).not.toBeInTheDocument();
  });

  it('确认框「确认停止」→ 调用 operate；8900 重启经 /self-restart（确认后调 API）；8903 在线仅重启、无停止', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/self-restart': { status: 'restarting' },
      '/services/axiom/stop': { name: 'axiom', status: 'stopping', pid: null },
    };
    mockApi(routes);
    // 成功分支会延迟 3s 自动刷新，stub reload 防止 jsdom 抛"导航未实现"
    const reloadSpy = vi.fn();
    Object.defineProperty(window, 'location', {
      configurable: true,
      value: { ...window.location, reload: reloadSpy },
    });
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    // —— 场景 A：axiom 在线 → 停止 → 确认框 → 确认 → POST /services/axiom/stop ——
    const axiomCard = screen.getByText('Axiom-Flow').closest('.ant-card')!;
    const callsBefore = mockFetch.mock.calls.length;
    const stopBtns = within(axiomCard as HTMLElement).getAllByRole('button', { name: /停止/ });
    await userEvent.setup().click(stopBtns[0]);
    await userEvent.setup().click(screen.getByRole('button', { name: '确认停止' }));
    await waitFor(() => {
      expect(mockFetch.mock.calls.length).toBe(callsBefore + 1);
    });
    expect(String(mockFetch.mock.calls[callsBefore][0])).toContain('/services/axiom/stop');
    // —— 场景 B：8900 卡只有重启按钮；无启动/停止 ——
    const configCard = screen.getByText('QED 管理服务').closest('.ant-card')!;
    const configButtons = within(configCard as HTMLElement).getAllByRole('button');
    expect(configButtons.map((b) => b.textContent).join(',')).toContain('重启');
    expect(configButtons.map((b) => b.textContent).join(',')).not.toMatch(/启动|停止/);
    // 点击重启 → 确认框 → 确认后调 POST /self-restart
    const callsBeforeRestart = mockFetch.mock.calls.length;
    await userEvent.setup().click(configButtons[configButtons.length - 1]);
    expect(await screen.findByText(/确认重启「QED 管理服务」/)).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole('button', { name: '确认重启' }));
    await waitFor(() => {
      expect(messageSpies.success).toHaveBeenCalledWith(expect.stringContaining('8900 重启中'));
    });
    expect(mockFetch.mock.calls.length).toBe(callsBeforeRestart + 1);
    expect(String(mockFetch.mock.calls[callsBeforeRestart][0])).toContain('/self-restart');
    // —— 场景 C：8903 web 在线 → 卡内有重启按钮，无停止按钮 ——
    const webCard = screen.getByText('QED 前端服务').closest('.ant-card')!;
    const webButtons = within(webCard as HTMLElement).getAllByRole('button');
    expect(webButtons.map((b) => b.textContent).join(',')).toContain('重启');
    expect(webButtons.map((b) => b.textContent).join(',')).not.toMatch(/停止/);
  });

  it('8903 web 离线 → 仅重启（2026-09-06 用户裁决：web 无启动，前端不可达时启动无意义）', async () => {
    const webOffline = {
      services: [
        servicesFixture.services[0],
        servicesFixture.services[1],
        servicesFixture.services[2],
        { ...servicesFixture.services[3], status: 'offline', reason: '未启动' },
      ],
    };
    mockApi({ '/services': webOffline, '/config/database': dbFixture });
    renderConsole();
    await waitFor(() => {
      expect(screen.getByText('QED 前端服务')).toBeInTheDocument();
    });
    const webCard = screen.getByText('QED 前端服务').closest('.ant-card')!;
    const texts = within(webCard as HTMLElement).getAllByRole('button').map((b) => b.textContent).join(',');
    // web 仅重启：无启动、无停止；离线态重启按钮仍在（重启即重新拉起）
    expect(texts).not.toMatch(/启动|停止/);
    expect(texts).toContain('重启');
  });

  it('无「重新加载页面」按钮（2026-08-24 裁决：与浏览器刷新等价，删除）；保留「刷新」', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await screen.findByText('QED 管理服务');
    expect(screen.queryByRole('button', { name: /重新加载页面/ })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /刷新/ })).toBeInTheDocument();
  });

  it('8900 离线 → 错误横幅降级（不白屏）', async () => {
    mockFetch.mockRejectedValue(new TypeError('fetch failed'));
    renderConsole();
    expect(await screen.findByText('控制台数据获取失败')).toBeInTheDocument();
    expect(screen.getByText(/请确认 8900 管理服务已启动/)).toBeInTheDocument();
  });

  it('8900 在线但 database 失败 → 仅元数据库卡降级，服务卡正常展示', async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/services')) {
        return Promise.resolve(
          new Response(JSON.stringify(servicesFixture), { status: 200, headers: { 'Content-Type': 'application/json' } }),
        );
      }
      if (url.includes('/config/database')) return Promise.reject(new TypeError('db probe failed'));
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    renderConsole();
    // 服务卡正常
    expect(await screen.findByText('QED 管理服务')).toBeInTheDocument();
    expect(screen.getByText('QED-Tracker')).toBeInTheDocument();
    // 无整体错误横幅
    expect(screen.queryByText('控制台数据获取失败')).not.toBeInTheDocument();
    // 仅元数据库卡降级文案
    const dbCard = getDepCard('元数据库');
    expect(await within(dbCard).findByText('探测失败')).toBeInTheDocument();
  });

  it('刷新按钮触发重新拉取', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await screen.findByText('QED 管理服务');
    const callsBefore = mockFetch.mock.calls.length;
    await userEvent.setup().click(screen.getByRole('button', { name: /刷新/ }));
    await waitFor(() => {
      expect(mockFetch.mock.calls.length).toBeGreaterThan(callsBefore);
    });
  });

  it('操作后轮询 /services 收敛过渡态（starting → online）→ message 成功提示', async () => {
    // 先以真实计时器渲染并等待数据就绪
    const startResp = { name: 'tracker', status: 'starting', pid: 12 };
    const servicesOffline = {
      services: servicesFixture.services.map((s) => (s.name === 'tracker' ? { ...s, status: 'offline', pid: null, reason: '未启动' } : s)),
    };
    const servicesOnline = {
      services: servicesFixture.services.map((s) => (s.name === 'tracker' ? { ...s, status: 'online', pid: 12 } : s)),
    };
    const ok = (data: unknown) =>
      Promise.resolve(new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    let servicesCalls = 0;
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/services/tracker/start')) return ok(startResp);
      if (url.includes('/services')) {
        servicesCalls += 1;
        // 首次（fetchAll）返回 offline；后续轮询返回 online（已收敛）
        return ok(servicesCalls === 1 ? servicesOffline : servicesOnline);
      }
      if (url.includes('/config/database')) return ok(dbFixture);
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    renderConsole();
    // 直接等待目标状态（findByText 后立即读 store 存在跨拉取竞态窗口，曾致 flaky）
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.find((s) => s.name === 'tracker')?.status).toBe('offline');
    });

    // 再开启 fake timers，直调 store.operate（内部 setTimeout 轮询由 fake timers 推进）
    vi.useFakeTimers();
    const opPromise = useRuntimeStore.getState().operate('tracker', 'start');
    await vi.advanceTimersByTimeAsync(1100);
    const result = await opPromise;
    expect(result).toMatchObject({ name: 'tracker', op: 'start', success: true, status: 'online' });
    expect(useRuntimeStore.getState().services.find((s) => s.name === 'tracker')?.status).toBe('online');
    expect(useRuntimeStore.getState().pendingOps).toEqual([]);
  });

  it('操作请求失败（409）→ message.warning 提示未生效', async () => {
    mockApi(baseRoutes);
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    // 请求失败：/services/tracker/start 返回 409
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/services/tracker/start')) {
        return Promise.resolve(
          new Response(JSON.stringify({ detail: '服务已在线（端口 8901 探测通过），不可重复启动' }), { status: 409, headers: { 'Content-Type': 'application/json' } }),
        );
      }
      if (url.includes('/services')) return Promise.resolve(new Response(JSON.stringify(servicesFixture), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      if (url.includes('/config/database')) return Promise.resolve(new Response(JSON.stringify(dbFixture), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    const result = await useRuntimeStore.getState().operate('tracker', 'start');
    expect(result).toMatchObject({ name: 'tracker', op: 'start', success: false, status: 'error' });
    expect(result.reason).toContain('服务已在线');
    expect(useRuntimeStore.getState().pendingOps).toEqual([]);
  });

  it('四服务互不受限（ARCH-041）：axiom 操作在飞时 tracker 启停照常发出而非 busy', async () => {
    const withAxiomStopping = {
      services: servicesFixture.services.map((x) => (x.name === 'axiom' ? { ...x, status: 'stopping' } : x)),
    };
    mockApi({ '/services': withAxiomStopping, '/config/database': dbFixture, ...slotRoutes });
    renderConsole();
    await waitFor(() => {
      expect(useRuntimeStore.getState().services.length).toBe(4);
    });
    // 此后统一用 fake timers：先让 axiom 操作真地在飞（恒 stopping 不收敛）
    // —— 旧逻辑在此把其它单元的启停全挡成 busy，一条请求都不发
    vi.useFakeTimers();
    const pAxiom = useRuntimeStore.getState().operate('axiom', 'restart');
    await vi.advanceTimersByTimeAsync(0);
    expect(useRuntimeStore.getState().pendingOps).toEqual(['svc:axiom']);

    const trackerCard = screen.getByText('QED-Tracker').closest('.ant-card') as HTMLElement;
    await act(async () => {
      fireEvent.click(within(trackerCard).getAllByRole('button', { name: /启动/ })[0]);
    });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '确认启动' }));
    });
    expect(mockFetch.mock.calls.some((c) => String(c[0]).includes('/services/tracker/start'))).toBe(true);
    expect(messageSpies.warning).not.toHaveBeenCalledWith(expect.stringContaining('操作进行中'));
    expect(useRuntimeStore.getState().pendingOps.sort()).toEqual(['svc:axiom', 'svc:tracker']);

    // 收尾：两路各自轮询收敛（tracker 首轮即定态，axiom 到 15s 窗口上限超时）
    await vi.advanceTimersByTimeAsync(16000);
    expect(await pAxiom).toMatchObject({ name: 'axiom', success: false, status: 'timeout' });
    expect(useRuntimeStore.getState().pendingOps).toEqual([]);
    vi.useRealTimers();
  });

  it('槽位启动受限预检（ARCH-040）：对方本地槽位在跑 → 弹确认框说明需先停止，取消则一条请求不发', async () => {
    mockApi({
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/vision': { ...slotVisionLocal, ready: true, availability: '可用' },
    });
    renderConsole();
    const textCard = getDepCard('文字模型');
    await within(textCard as HTMLElement).findByText('qwen4-35b-a3b-64k');
    const before = mockFetch.mock.calls.length;
    await userEvent.setup().click(within(textCard as HTMLElement).getByRole('button', { name: /启\s*动/ }));
    // 受限确认框：说明单活与「先停对方」的代价，并点名对方槽位
    expect(await screen.findByText(/受限：本地模型单活/)).toBeInTheDocument();
    expect(screen.getByText(/需先停止「图像模型」/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '确认启动' })).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole('button', { name: /取\s*消/ }));
    const ops = mockFetch.mock.calls.slice(before).filter(
      (c) => /\/models\/(text|vision)\/(start|stop)/.test(String(c[0])),
    );
    expect(ops).toEqual([]);
    // 不断言「弹框已关」：antd Modal 在 jsdom 真计时器下保留 leave 态 DOM（既有已知坑），
    // 取消语义的正证是上面「一条启停请求都没发」。
  });

  it('槽位启动受限双向（ARCH-040 S4）：反向＝图像卡启动被在跑的文字槽位拦下并点名「文字模型」', async () => {
    mockApi({
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/text': { ...slotTextLocal, ready: true, availability: '可用' },
    });
    renderConsole();
    const visionCard = getDepCard('图像模型');
    await within(visionCard as HTMLElement).findByText('mineru');
    const before = mockFetch.mock.calls.length;
    await userEvent.setup().click(within(visionCard as HTMLElement).getByRole('button', { name: /启\s*动/ }));
    expect(await screen.findByText(/受限：本地模型单活/)).toBeInTheDocument();
    expect(screen.getByText(/启动「图像模型」需先停止「文字模型」/)).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole('button', { name: /取\s*消/ }));
    const ops = mockFetch.mock.calls.slice(before).filter(
      (c) => /\/models\/(text|vision)\/(start|stop)/.test(String(c[0])),
    );
    expect(ops).toEqual([]);
  });

  it('槽位启动非受限（ARCH-040）：对方未在跑 → 单击直发启动、不弹确认框', async () => {
    mockApi({
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/text': { ...slotTextLocal, ready: true, availability: '可用' },
    });
    renderConsole();
    const textCard = getDepCard('文字模型');
    await within(textCard as HTMLElement).findByText('qwen4-35b-a3b-64k');
    // fake timers 并在用例内走完收敛轮询：悬挂的 1s 定时器会漏到别的用例（那里按条数断言）
    vi.useFakeTimers();
    await act(async () => {
      fireEvent.click(within(textCard as HTMLElement).getByRole('button', { name: /启\s*动/ }));
    });
    expect(mockFetch.mock.calls.some((c) => String(c[0]).includes('/models/text/start'))).toBe(true);
    expect(screen.queryByText(/受限：本地模型单活/)).not.toBeInTheDocument();
    await vi.advanceTimersByTimeAsync(1100);
    expect(useRuntimeStore.getState().pendingOps).toEqual([]);
    vi.useRealTimers();
  });

  it('槽位启动受限：确认后按 stop(对方) → start(本槽) 顺序两段派发，前段未落定不抢跑', async () => {
    // 载入态：对方（图像）本地槽位在跑 → 预检才会拦
    mockApi({
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/vision': { ...slotVisionLocal, ready: true, availability: '可用' },
    });
    renderConsole();
    const textCard = getDepCard('文字模型');
    await within(textCard as HTMLElement).findByText('qwen4-35b-a3b-64k');
    // 可编程 mock：vision 停止派发后回落未就绪，text 启动派发后才就绪
    const visionRunning = { ...slotVisionLocal, ready: true, availability: '可用' };
    const respond = (payload: unknown) => Promise.resolve(
      new Response(JSON.stringify(payload), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
    const posts: string[] = [];
    let visionStopped = false;
    let textStarted = false;
    mockFetch.mockImplementation((url: string, init?: RequestInit) => {
      const u = String(url);
      if (init?.method === 'POST' && u.includes('/models/vision/stop')) {
        posts.push('stop:vision'); visionStopped = true; return respond({ ok: true });
      }
      if (init?.method === 'POST' && u.includes('/models/text/start')) {
        posts.push('start:text'); textStarted = true; return respond({ ok: true });
      }
      if (init?.method === 'POST') return respond({ ok: true });
      if (u.includes('/models/text')) return respond({ ...slotTextLocal, ready: textStarted });
      if (u.includes('/models/vision')) return respond({ ...visionRunning, ready: !visionStopped });
      if (u.includes('/models/embedding')) return respond(slotEmbeddingApi);
      if (u.includes('/services')) return respond(servicesFixture);
      if (u.includes('/config/database')) return respond(dbFixture);
      return Promise.reject(new TypeError(`no route: ${u}`));
    });

    vi.useFakeTimers();
    await act(async () => {
      fireEvent.click(within(textCard as HTMLElement).getByRole('button', { name: /启\s*动/ }));
    });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '确认启动' }));
    });
    expect(posts).toEqual(['stop:vision']);
    expect(useRuntimeStore.getState().pendingOps).toEqual(['model:vision']);

    await vi.advanceTimersByTimeAsync(1100); // 停止收敛 → 第二派发
    expect(posts).toEqual(['stop:vision', 'start:text']);
    expect(useRuntimeStore.getState().pendingOps).toEqual(['model:text']);

    await vi.advanceTimersByTimeAsync(1100); // 启动收敛 → 提示标签取本槽位
    expect(messageSpies.success).toHaveBeenCalledWith(expect.stringContaining('文字模型'));
    expect(useRuntimeStore.getState().pendingOps).toEqual([]);
    vi.useRealTimers();
  });

  it('三区结构（2026-09-06）：服务管理在前，资源监控（本机状态 + 模型卡）殿后', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/monitor/gpu': {
        available: true,
        name: 'RTX 4080',
        memory_total_mb: 16376,
        memory_used_mb: 4096,
        utilization_percent: 65,
        processes: [{ pid: 100, name: 'python.exe', memory_mb: 2048 }],
        sys_memory_total_mb: 32768,
        sys_memory_used_mb: 14745,
        sys_memory_percent: 45,
        reason: '',
      },
      ...slotRoutes,
    };
    mockApi(routes);
    renderConsole();
    expect(await screen.findByText('本机状态')).toBeInTheDocument();
    expect(screen.queryByText(/资源总览/)).not.toBeInTheDocument();
    expect(screen.queryByText(/服务监控/)).not.toBeInTheDocument();
    // GB 格式
    expect(screen.getByText(/4\.0 GB \/ 16\.0 GB/)).toBeInTheDocument();
    expect(screen.getByText(/65%/)).toBeInTheDocument();
    // 顺序：服务管理在前，资源监控其后
    const svcCards = ['QED 管理服务', 'QED-Tracker', 'Axiom-Flow', 'QED 前端服务']
      .map((name) => screen.getByText(name).closest('.ant-card')!);
    const gpuCard = screen.getByText(/RTX 4080/).closest('.ant-card')!;
    svcCards.forEach((card) => {
      expect(card.compareDocumentPosition(gpuCard)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    });
    // 分节标题：服务管理 / 基础设施 / 资源监控 齐备
    expect(screen.getByText('服务管理')).toBeInTheDocument();
    expect(screen.getByText('基础设施')).toBeInTheDocument();
    expect(screen.getByText('资源监控')).toBeInTheDocument();
    expect(screen.queryByText('本地模型')).not.toBeInTheDocument();
  });

  it('GPU 全量内存占比饼图：模型占用/其他/空闲 三色切片', async () => {
    const gpuRoutes = {
      ...baseRoutes,
      '/monitor/gpu': {
        available: true,
        name: 'RTX 4080',
        memory_total_mb: 16376,
        memory_used_mb: 4096,
        utilization_percent: 30,
        processes: [
          { pid: 100, name: 'LM Studio', memory_mb: 3000, kind: 'model' },
          { pid: 200, name: 'chrome.exe', memory_mb: 500, kind: 'other' },
        ],
        sys_memory_total_mb: 32768,
        sys_memory_used_mb: 14745,
        sys_memory_percent: 45,
        reason: '',
      },
    };
    mockApi(gpuRoutes);
    renderConsole();
    // 饼图：模型占用(3000) + 其他(500) + 空闲(16376-3500=12876)
    const chart = await screen.findByTestId('echart');
    const series = JSON.parse(chart.getAttribute('data-series') ?? '[]');
    expect(series).toHaveLength(1);
    const sliceNames = (series[0].data as Array<{ name: string; value: number }>).map((d) => d.name);
    expect(sliceNames).toEqual(['模型占用', '其他', '空闲']);
    // 图例
    expect(screen.getByText('模型占用')).toBeInTheDocument();
    expect(screen.getByText('其他')).toBeInTheDocument();
    expect(screen.getByText('空闲')).toBeInTheDocument();
    // 无进程清单、无警告
    expect(screen.queryByText('模型进程')).not.toBeInTheDocument();
    expect(screen.queryByText('非模型任务')).not.toBeInTheDocument();
    expect(screen.queryByText(/已接近满载/)).not.toBeInTheDocument();
  });

  it('显存占用 ≥95%：出高位提示 Alert（只提示不处置），仍无逐任务警告', async () => {
    const gpuRoutes = {
      ...baseRoutes,
      '/monitor/gpu': {
        available: true,
        name: 'RTX 4080',
        memory_total_mb: 10000,
        memory_used_mb: 9700,
        utilization_percent: 98,
        processes: [
          { pid: 100, name: 'llama-server.exe', memory_mb: 8000, kind: 'model' },
          { pid: 201, name: 'some_game.exe', memory_mb: 1200, kind: 'other' },
        ],
        sys_memory_total_mb: 32768,
        sys_memory_used_mb: 20000,
        sys_memory_percent: 61,
        reason: '',
      },
    };
    mockApi(gpuRoutes);
    renderConsole();
    await screen.findByTestId('echart');
    // 高位提示只报占比、不做处置；旧形态（自动告警/逐任务警告）不再出现
    expect(await screen.findByText(/显存已用 97%/)).toBeInTheDocument();
    expect(screen.getByText(/仅提示，不做任何自动处置/)).toBeInTheDocument();
    expect(screen.queryByText(/检测到非模型任务占用显存/)).not.toBeInTheDocument();
  });

  it('fetchGpu 独立刷新：仅重拉 /monitor/gpu 并更新 store（60s 定时器数据源）', async () => {
    let gpuCalls = 0;
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/monitor/gpu')) {
        gpuCalls += 1;
        return Promise.resolve(
          new Response(
            JSON.stringify({
              available: true, name: 'RTX 4080', memory_total_mb: 16376,
              memory_used_mb: gpuCalls === 1 ? 1000 : 9000, utilization_percent: 10,
              processes: [], sys_memory_total_mb: 32768, sys_memory_used_mb: 14745,
              sys_memory_percent: 45, reason: '',
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.reject(new TypeError(`no route: ${url}`));
    });
    await useRuntimeStore.getState().fetchGpu();
    expect(useRuntimeStore.getState().gpu?.memory_used_mb).toBe(1000);
    await useRuntimeStore.getState().fetchGpu();
    expect(gpuCalls).toBe(2);
    expect(useRuntimeStore.getState().gpu?.memory_used_mb).toBe(9000);
    expect(useRuntimeStore.getState().gpuError).toBeNull();
  });

  it('WDDM 模式（每进程显存 [N/A]=null）：饼图退化为模型占用/空闲两片', async () => {
    const gpuRoutes = {
      ...baseRoutes,
      '/monitor/gpu': {
        available: true,
        name: 'NVIDIA GeForce RTX 4080',
        memory_total_mb: 16376,
        memory_used_mb: 4635,
        utilization_percent: 62,
        processes: [
          { pid: 28252, name: 'C:\\Program Files\\LM Studio\\LM Studio.exe', memory_mb: null, kind: 'model' },
          { pid: 12136, name: 'C:\\Program Files\\LM Studio\\LM Studio.exe', memory_mb: null, kind: 'model' },
          { pid: 20216, name: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', memory_mb: null, kind: 'other' },
          { pid: 20828, name: 'C:\\Windows\\explorer.exe', memory_mb: null, kind: 'other' },
        ],
        sys_memory_total_mb: 32452,
        sys_memory_used_mb: 20168,
        sys_memory_percent: 62,
        reason: '',
      },
    };
    mockApi(gpuRoutes);
    renderConsole();
    // 饼图退化为 模型占用/空闲 两片（无任何有效每进程 MB）
    const chart = await screen.findByTestId('echart');
    const series = JSON.parse(chart.getAttribute('data-series') ?? '[]');
    const slices = series[0].data as Array<{ name: string; value: number; itemStyle: { color: string } }>;
    expect(slices.map((d) => d.name)).toEqual(['模型占用', '空闲']);
    expect(slices[0].itemStyle.color).toBe('#5b8ff9');
    expect(slices[1].itemStyle.color).toBe('#52c41a');
    // 无进程清单
    expect(screen.queryByText('模型进程')).not.toBeInTheDocument();
    expect(screen.queryByText('非模型任务')).not.toBeInTheDocument();
  });

  it('槽位卡五字段（PLAN-046 v3）：来源/模型/渠道/可用/备注；验证按钮点亮；local 模式启停', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      ...slotRoutes,
      '/database/test': { reachable: true, reason: '' },
      '/llm/test/text': { ok: true, detail: '模型响应正常' },
      '/llm/test/vision': { ok: true, detail: '识别成功' },
      '/llm/test/embedding': { ok: true, detail: 'ok：2 vectors' },
    };
    mockApi(routes);
    renderConsole();
    // 三卡齐备（向量槽位仍拉状态、不出卡）
    expect(await getDepCard('元数据库')).toBeInTheDocument();
    const dbCard = getDepCard('元数据库');
    const textCard = getDepCard('文字模型');
    const visionCard = getDepCard('图像模型');
    // 等四路数据落库
    await waitFor(() => {
      const s = useRuntimeStore.getState();
      expect(s.dbStatus).not.toBeNull();
      expect(s.slots.text).not.toBeNull();
      expect(s.slots.vision).not.toBeNull();
      expect(s.slots.embedding).not.toBeNull();
    });
    expect(screen.queryByText('向量模型')).not.toBeInTheDocument();
    // 字段行·来源：local 卡显示「本地部署」
    expect(within(textCard).getByText('本地部署')).toBeInTheDocument();
    // 字段行·渠道：local=渠道下拉（当前 runtime）
    expect(within(dbCard).getByText('在线 · 未验证')).toBeInTheDocument();
    expect(within(textCard).getByText('llama.cpp')).toBeInTheDocument();
    expect(within(visionCard).getByText('Docker')).toBeInTheDocument();
    // 字段行·模型：身份（下拉选中值 / 只读显示）
    expect(within(textCard).getByText('qwen4-35b-a3b-64k')).toBeInTheDocument();
    expect(within(visionCard).getByText('mineru')).toBeInTheDocument();
    // 字段行·可用：local 未就绪（探针未通过）（选择器避开同文案字段标签）
    expect(within(textCard).getByText('未就绪', { selector: '.ant-typography' })).toBeInTheDocument();
    expect(within(visionCard).getByText('未就绪', { selector: '.ant-typography' })).toBeInTheDocument();
    // 备注：身份一句话介绍
    expect(within(textCard).getByText('Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）')).toBeInTheDocument();
    // 启停按钮仅 local 来源渲染
    expect(within(textCard as HTMLElement).getByRole('button', { name: /启\s*动/ })).toBeInTheDocument();
    expect(within(visionCard as HTMLElement).getByRole('button', { name: /启\s*动/ })).toBeInTheDocument();
    // 元数据库「测试」→ POST /database/test → 已验证在线
    await userEvent.setup().click(within(dbCard as HTMLElement).getByRole('button', { name: /测\s*试/ }));
    expect(await within(dbCard as HTMLElement).findByText('已验证在线')).toBeInTheDocument();
    expect(within(dbCard as HTMLElement).getByText('连接正常')).toBeInTheDocument();
    // 文字模型「验证」→ POST /llm/test/text → 可用行转「可用」
    const callsBeforeText = mockFetch.mock.calls.length;
    await userEvent.setup().click(within(textCard as HTMLElement).getByRole('button', { name: /验\s*证/ }));
    expect(String(mockFetch.mock.calls[callsBeforeText][0])).toContain('/llm/test/text');
    await waitFor(() => {
      expect(within(textCard as HTMLElement).getByText('可用', { selector: '.ant-typography' })).toBeInTheDocument();
    });
  });

  it('槽位级选择·渠道：下拉选择 → POST /models/{slot}/select {runtime} → 重拉槽位状态', async () => {
    mockApi(baseRoutes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    // 等槽位状态落库（渠道下拉渲染当前 runtime llama.cpp）
    await within(textCard as HTMLElement).findByText('qwen4-35b-a3b-64k');
    // 打开渠道下拉（antd v5 在 jsdom 下需 mousedown .ant-select-selector 才展开）
    fireEvent.mouseDown(within(textCard as HTMLElement).getByText('llama.cpp').closest('.ant-select-selector')!);
    await pickSelectOption('LM Studio');
    // POST select 后重拉 GET /models/text（fetchSlots）
    await waitFor(() => {
      const selectCalls = mockFetch.mock.calls.filter((c) => String(c[0]).includes('/models/text/select'));
      expect(selectCalls.length).toBeGreaterThan(0);
    });
    const selectCall = mockFetch.mock.calls.find((c) => String(c[0]).includes('/models/text/select'))!;
    expect(String(selectCall[1]?.body ?? '')).toContain('lmstudio');
    await waitFor(() => {
      const getCalls = mockFetch.mock.calls.filter(
        (c) => String(c[0]).includes('/models/text') && !String(c[0]).includes('select'),
      );
      expect(getCalls.length).toBeGreaterThan(1); // fetchAll 一次 + fetchSlots 一次
    });
  });

  it('槽位级选择·模型（REQ-207）：Qwen4 下拉两档可选，选 128K → POST select {model} → 重拉槽位状态', async () => {
    mockApi(baseRoutes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    // 等槽位状态落库（模型下拉当前渲染 64K 档 label）
    await within(textCard as HTMLElement).findByText('qwen4-35b-a3b-64k');
    // 打开模型下拉，两档并存；选 128K 档
    fireEvent.mouseDown(within(textCard as HTMLElement).getByText('qwen4-35b-a3b-64k').closest('.ant-select-selector')!);
    // 128K 选项出现在展开的下拉里（antd 渲染多份同文案节点，用 findAll 断言存在）
    expect((await screen.findAllByText('qwen4-35b-a3b-128k')).length).toBeGreaterThan(0);
    await pickSelectOption('qwen4-35b-a3b-128k');
    // POST select 后重拉 GET /models/text（fetchSlots）
    await waitFor(() => {
      const selectCalls = mockFetch.mock.calls.filter((c) => String(c[0]).includes('/models/text/select'));
      expect(selectCalls.length).toBeGreaterThan(0);
    });
    const selectCall = mockFetch.mock.calls.find((c) => String(c[0]).includes('/models/text/select'))!;
    expect(String(selectCall[1]?.body ?? '')).toContain('qwen4-35b-a3b-128k');
  });

  it('槽位级选择·来源：API 模式停用后来源只剩「本地部署」，渲染纯文本不出现下拉', async () => {
    mockApi(baseRoutes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    // 来源单选 → 纯文本（不是 Select，没有 .ant-select-selector）
    const sourceRow = await within(textCard as HTMLElement).findByText('本地部署');
    expect(sourceRow.closest('.ant-select')).toBeNull();
    // 「API 调用」不再出现在文字槽位卡上
    expect(within(textCard as HTMLElement).queryByText('API 调用')).toBeNull();
  });

  it('槽位卡·验证失败：可用行转「不可用」；备注仍为模型介绍', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/text/select': { name: 'text', status: 'selected' },
      '/models/text': { ...slotTextLocal, ready: true, availability: '可用' },
      '/models/vision': slotVisionLocal,
      '/models/embedding': slotEmbeddingApi,
      '/llm/test/text': { ok: false, detail: '鉴权失败' },
    };
    mockApi(routes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    expect(await within(textCard as HTMLElement).findByText('可用', { selector: '.ant-typography' })).toBeInTheDocument();
    await userEvent.setup().click(within(textCard as HTMLElement).getByRole('button', { name: /验\s*证/ }));
    await waitFor(() => {
      expect(within(textCard as HTMLElement).getByText('不可用', { selector: '.ant-typography' })).toBeInTheDocument();
    });
    // 备注保持模型介绍（不被测试结论覆盖）
    expect(within(textCard as HTMLElement).getByText('Qwen4-35B-A3B IQ4_XS模型 性能强大速率快（推荐，64K 默认档）')).toBeInTheDocument();
  });

  it('api 来源：槽位卡显示「直连」与 api 模型名（无本地启停按钮）', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/text': { ...slotTextLocal, source: 'api', channel: 'direct', runtime: '', provider: 'qwen',
        identity: 'qwen-plus', model: 'qwen-plus', description: '通义千问 Plus，云端通用文本模型',
        ready: true, availability: '可用',
        options: [{ value: 'qwen-plus', label: 'qwen-plus', description: '通义千问 Plus，云端通用文本模型' }] },
      '/models/vision': { ...slotVisionLocal, source: 'api', channel: 'direct', runtime: '', provider: 'qwen',
        identity: 'qwen-vl-plus', model: 'qwen-vl-plus', description: '通义千问 VL Plus，云端视觉模型',
        ready: true, availability: '可用' },
      '/models/embedding': slotEmbeddingApi,
    };
    mockApi(routes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    const visionCard = getDepCard('图像模型');
    // 渠道=直连；模型名=api 模型
    expect(await within(textCard as HTMLElement).findByText('直连')).toBeInTheDocument();
    expect(within(visionCard as HTMLElement).getByText('直连')).toBeInTheDocument();
    expect(within(textCard as HTMLElement).getByText('qwen-plus')).toBeInTheDocument();
    expect(within(visionCard as HTMLElement).getByText('qwen-vl-plus')).toBeInTheDocument();
    // 可用：API_KEY 已配置（fixture ready=true）→ 可用
    expect(within(textCard as HTMLElement).getByText('可用', { selector: '.ant-typography' })).toBeInTheDocument();
    // api 来源无启停按钮（仅验证）
    expect(within(textCard as HTMLElement).queryByRole('button', { name: /启\s*动/ })).not.toBeInTheDocument();
    expect(within(visionCard as HTMLElement).queryByRole('button', { name: /停\s*止/ })).not.toBeInTheDocument();
  });

  it('验证结论在槽位状态刷新后清空：可用行回落探针判定（防陈旧结论残留）', async () => {
    const routes = {
      '/services': servicesFixture,
      '/config/database': dbFixture,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
      '/models/text/select': { name: 'text', status: 'selected' },
      '/models/text': { ...slotTextLocal, ready: true, availability: '可用' },
      '/models/vision': slotVisionLocal,
      '/models/embedding': slotEmbeddingApi,
      '/llm/test/text': { ok: true, detail: 'OK' },
    };
    mockApi(routes);
    renderConsole();
    const textCard = getDepCard('文字模型');
    // 等槽位状态落库再交互（避免落库重渲染吞掉点击）
    await waitFor(() => {
      expect(useRuntimeStore.getState().slots.text).not.toBeNull();
    });
    // 验证通过 → 可用
    await userEvent.setup().click(within(textCard as HTMLElement).getByRole('button', { name: /验\s*证/ }));
    await waitFor(() => {
      expect(within(textCard as HTMLElement).getByText('可用', { selector: '.ant-typography' })).toBeInTheDocument();
    });
    // 模型探针转未就绪（模拟服务停止后刷新）→ 验证结论清空 → 未就绪
    mockFetch.mockImplementation((url: string) => {
      const payload = url.includes('/models/text') ? { ...slotTextLocal, ready: false }
        : url.includes('/models/vision') ? slotVisionLocal
        : url.includes('/models/embedding') ? slotEmbeddingApi
        : url.includes('/services') ? servicesFixture
        : url.includes('/config/database') ? dbFixture
        : null;
      if (payload === null) return Promise.reject(new TypeError(`no route: ${url}`));
      return Promise.resolve(
        new Response(JSON.stringify(payload), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    await useRuntimeStore.getState().fetchAll();
    await waitFor(() => {
      const card = getDepCard('文字模型');
      expect(within(card).getByText('未就绪', { selector: '.ant-typography' })).toBeInTheDocument();
    });
  });

  it('分批刷新（ARCH-038）：慢路只让自己分区转圈，「刷新」不等最慢路', async () => {
    let resolveVision: ((r: Response) => void) | undefined;
    const visionPending = new Promise<Response>((res) => { resolveVision = res; });
    const json = (body: unknown) => Promise.resolve(
      new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
    mockFetch.mockImplementation((url: string) => {
      const u = String(url);
      if (u.includes('/models/vision')) return visionPending;
      if (u.includes('/monitor/gpu')) return json({ available: false, reason: '未检测到显卡' });
      if (u.includes('/services')) return json(servicesFixture);
      if (u.includes('/config/database')) return json(dbFixture);
      if (u.includes('/models/text')) return json(slotTextLocal);
      return Promise.reject(new TypeError(`no route: ${u}`));
    });
    const zoneTitle = (t: string) => screen.getByText(t).closest('h4') as HTMLElement;
    renderConsole();
    // 快路分区（服务管理／基础设施）落定即静，慢路分区（资源监控＝槽位）仍转圈
    await waitFor(() => expect(useRuntimeStore.getState().services).toHaveLength(4));
    expect(useRuntimeStore.getState().pendingRoutes).toContain('slot:vision');
    expect(zoneTitle('服务管理').querySelector('.ant-spin')).toBeNull();
    expect(zoneTitle('基础设施').querySelector('.ant-spin')).toBeNull();
    expect(zoneTitle('资源监控').querySelector('.ant-spin')).not.toBeNull();
    // 「刷新」按钮不背全局 loading：路还在飞也不置 loading
    const refreshBtn = screen.getByRole('button', { name: /刷\s*新/ });
    expect(refreshBtn.className).not.toContain('ant-btn-loading');
    const callsBefore = mockFetch.mock.calls.length;
    await userEvent.setup().click(refreshBtn);
    expect(mockFetch.mock.calls.length).toBe(callsBefore); // 防重入语义保留（store 侧挡住叠加拉取）
    resolveVision!(new Response(JSON.stringify(slotVisionLocal), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    await waitFor(() => {
      expect(useRuntimeStore.getState().pendingRoutes).not.toContain('slot:vision');
      expect(zoneTitle('资源监控').querySelector('.ant-spin')).toBeNull();
    });
  });

  it('页面区视觉对齐原型（REQ-193 步 2）：页头 eyebrow / 分区编号 / 卡片代号 / 虚线键值行', async () => {
    const routes = {
      ...baseRoutes,
      '/monitor/gpu': { available: false, reason: '未检测到显卡' },
    };
    mockApi(routes);
    const { container } = renderConsole();
    await screen.findByText('QED 管理服务');
    // 页头 eyebrow + LAST SYNC（保留原副标题与刷新按钮）
    expect(container.querySelector('.qed-page-eyebrow')?.textContent).toContain('CONTROL OVERVIEW');
    expect(container.querySelector('.qed-last-sync')?.textContent).toContain('LAST SYNC');
    expect(screen.getByText('QED 服务管理 + 资源监控')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /刷\s*新/ })).toBeInTheDocument();
    // 三区编号 01/02/03
    const idx = [...container.querySelectorAll('.qed-zone-idx')].map((e) => e.textContent);
    expect(idx).toEqual(['01', '02', '03']);
    // 服务卡代号 SVC-01..04（文案仍在，代号为附加元素）
    const codes = [...container.querySelectorAll('.qed-card-code')].map((e) => e.textContent);
    expect(codes).toContain('SVC-01');
    expect(codes).toContain('SVC-02');
    expect(codes).toContain('SVC-03');
    expect(codes).toContain('SVC-04');
    // 虚线键值行：PORT 行只写数字，不带「端口」二字
    expect(container.querySelectorAll('.qed-kv-row').length).toBeGreaterThan(0);
    expect(screen.getAllByText('8900').length).toBeGreaterThan(0);
    expect(screen.queryByText(/端口 8900/)).not.toBeInTheDocument();
  });

  it('真机对齐（2026-12-07 第 5 点）：基础设施半宽、资源监控同宽、两个 SLOT 与服务卡同宽且 GPU/SLOT 并排', async () => {
    mockApi({ ...baseRoutes, '/monitor/gpu': { available: false, reason: '未检测到显卡' } });
    const { container } = renderConsole();
    await screen.findByText('QED 管理服务');
    // 四张服务卡各占 1/4（xl=6）
    const svcCols = [...container.querySelectorAll('.ant-col-xl-6')];
    expect(svcCols.length).toBeGreaterThanOrEqual(4);
    // 基础设施卡与 GPU 卡同为半宽（xl=12），各等于 2 个服务卡
    expect(container.querySelectorAll('.ant-col-xl-12').length).toBe(2);
    // GPU 卡与两个 SLOT 卡同处一行：同一 Row 下依次 GPU(12) + SLOT(6) + SLOT(6)
    const rows = [...container.querySelectorAll('.ant-row')];
    const resRow = rows.find((r) => [...r.querySelectorAll('.qed-card-code')]
      .some((e) => e.textContent === 'SLOT · TEXT'));
    expect(resRow).toBeDefined();
    const codes = [...(resRow as Element).querySelectorAll('.qed-card-code')].map((e) => e.textContent);
    expect(codes).toContain('SLOT · TEXT');
    expect(codes).toContain('SLOT · VISION');
  });

  it('真机对齐（2026-12-08 更正）：各卡头右上角同一位置统一展示状态标识', async () => {
    mockApi({ ...baseRoutes, '/monitor/gpu': { available: false, reason: '未检测到显卡' } });
    const { container } = renderConsole();
    await screen.findByText('QED 管理服务');
    const chips = [...container.querySelectorAll('.qed-head-status')].map((e) => e.textContent?.trim());
    expect(chips.length).toBe(8);
    expect(chips).toContain('在线');
    expect(chips).toContain('未就绪');
    // 色调类齐全（原型状态色：绿/灰/蓝/红）
    expect(container.querySelector('.qed-head-status-online')).not.toBeNull();
    expect(container.querySelector('.qed-head-status-offline')).not.toBeNull();
    expect(container.querySelector('.qed-head-status-busy')).not.toBeNull();
    // 原型卡头：普通流内 flex 行，徽章为末项（贴右且与标题垂直居中）
    const heads = [...container.querySelectorAll('.qed-admin-console .ant-card-head-title')];
    expect(heads.length).toBe(8);
    for (const head of heads) {
      const row = head.querySelector('.qed-card-head');
      expect(row).not.toBeNull();
      expect((row as Element).lastElementChild?.classList.contains('qed-head-status')).toBe(true);
    }
  });
});
