import { useEffect, useMemo, useState } from 'react';
import {
  Alert, App, Button, Card, Col, Descriptions, Layout, Modal, Row, Select, Space, Spin, Typography,
} from 'antd';
import {
  ReloadOutlined, PoweroffOutlined, SyncOutlined, DatabaseOutlined, RobotOutlined, PictureOutlined,
} from '@ant-design/icons';
import GpuOverview from '../components/GpuOverview';
import {
  useRuntimeStore, withWebServiceFallback, GPU_REFRESH_INTERVAL_MS, isZonePending,
  isOpBusy, svcOpUnit, slotOpUnit,
  type OperateResult, type LlmTestOutcome, type PendingZone,
} from '../stores/runtime';
import { statusBadge } from '../components/StatusBadge';
import { describeError } from '../api/client';
import { selfRestart, type ServiceOp } from '../api/services';
import type { ModelSlot, ModelOp, ServiceStatus, SlotName, SlotSelectPatch, SlotStatus } from '../stores';

const { Title, Text } = Typography;

/** 操作中文名映射（message 提示用） */
const OP_LABELS: Record<ServiceOp | ModelOp, string> = {
  start: '启动',
  stop: '停止',
  restart: '重启',
};

/** 前端显示名映射（REQ-193 原型短名口径：不带「文档下载服务 / 文档解析服务」长后缀） */
const DISPLAY_NAMES: Record<string, string> = {
  config: 'QED 管理服务',
  web: 'QED 前端服务',
  tracker: 'QED-Tracker',
  axiom: 'Axiom-Flow',
};

/** 卡头状态徽章色调（对齐原型状态色：绿=在线 / 灰=离线 / 蓝=进行中 / 红=故障 / 中性） */
function statusTone(s: string): string {
  if (s === 'online') return 'online';
  if (s === 'offline') return 'offline';
  if (s === 'starting' || s === 'stopping') return 'busy';
  return 'bad';
}

/** 服务卡代号（REQ-193 步 2 原型仪器语汇，按 service name 定序，与卡序无关） */
const SERVICE_CODES: Record<string, string> = {
  config: 'SVC-01',
  web: 'SVC-02',
  tracker: 'SVC-03',
  axiom: 'SVC-04',
};

function displayName(svc: ServiceStatus): string {
  return DISPLAY_NAMES[svc.name] ?? svc.label;
}

/**
 * 服务卡操作规则（2026-08-17 用户裁决）：
 * - config：仅重启（经 /self-restart；8900 不可经 /services 启停）
 * - web：在线→重启、离线→启动，不提供停止（避免自掘断界面）
 * - tracker/axiom：在线→停止+重启、离线→启动
 * 确认框为受控 <Modal>（2026-08-18：Modal.confirm 静态方法在 React 19 下不可靠，
 * 点击无反应——根因见会话记录；改用 useState 驱动，彻底脱离静态方法）。
 */
function ServiceCard({
  svc, operating, onConfirm, onRestartConfig,
}: {
  svc: ServiceStatus;
  operating: boolean;
  onConfirm: (op: ServiceOp) => void;
  onRestartConfig: () => void;
}) {
  const isTransition = svc.status === 'starting' || svc.status === 'stopping';
  const controllable = svc.name !== 'config' && svc.name !== 'web' && !operating && !isTransition;
  const canStop = svc.name === 'tracker' || svc.name === 'axiom';
  /** web 仅重启（2026-09-06 用户裁决）：web 未启动时前端页面不可达，启动无意义；恒仅重启。 */
  const restartOnly = svc.name === 'config' || svc.name === 'web';

  return (
    <Card size="small" title={
      <div className="qed-card-head">
        <span className="qed-card-code">{SERVICE_CODES[svc.name] ?? 'SVC—'}</span>
        <span>{displayName(svc)}</span>
        <span className={`qed-head-status qed-head-status-${statusTone(svc.status)}`}>{statusBadge(svc.status, svc.reason)}</span>
      </div>
    }>
      <Space direction="vertical" size={8} style={{ width: '100%' }}>
        <div className="qed-kv">
          <div className="qed-kv-row"><span className="qed-kv-k">PORT</span><b>{svc.port}</b></div>
          {svc.status !== 'online' && svc.pid != null && (
            <div className="qed-kv-row"><span className="qed-kv-k">PID</span><b>{svc.pid}</b></div>
          )}
          {svc.status !== 'online' && svc.started_at && (
            <div className="qed-kv-row"><span className="qed-kv-k">启动于</span><b>{svc.started_at}</b></div>
          )}
        </div>
        <Space wrap>
          {controllable && svc.status === 'offline' && (
            <Button size="small" type="primary" icon={<PoweroffOutlined />} onClick={() => onConfirm('start')}>
              启动
            </Button>
          )}
          {controllable && svc.status === 'online' && (
            <>
              {canStop && (
                <Button size="small" icon={<PoweroffOutlined />} onClick={() => onConfirm('stop')}>
                  停止
                </Button>
              )}
              <Button size="small" icon={<SyncOutlined />} onClick={() => onConfirm('restart')}>
                重启
              </Button>
            </>
          )}
          {restartOnly && (
            <Button size="small" icon={<SyncOutlined />}
              onClick={svc.name === 'config' ? onRestartConfig : () => onConfirm('restart')}>
              重启
            </Button>
          )}
          {isTransition && <Spin size="small" />}
        </Space>
      </Space>
    </Card>
  );
}

/**
 * 依赖组件卡（元数据库，2026-08-24 结构化重构 + 模式感知）：
 * - 字段行：来源（静态 prop，本地/云端）/ 类型（服务标识，api 模式模型卡显示云端厂商）/
 *   可达 / 备注（单行省略，悬停看全文）
 * - 可达判定（模式感知，修复「Qwen 未启动却显示已验证在线」错位 bug）：
 *   云端卡（api 模式模型卡）：验证对象即云端厂商 → 测试结果直接决定可达；
 *   本地探测卡：探测优先——探测离线时陈旧「已验证在线」不得残留，测试结论只并入备注；
 *   mode 未加载（null）按本地语义渲染兜底。
 */
function DependencyCard({
  name, icon, code, origin, svcType, cloud, probe, probeError, testing, onTest,
}: {
  name: string;
  icon: React.ReactNode;
  code?: string;
  /** 部署来源：本地 / 云端 */
  origin: string;
  /** 服务类型标识：MySQL / Qwen / MinerU / 云端 · {provider} */
  svcType: string;
  /** 云端卡：api 模式下的文字/图像模型（验证对象=云端厂商，无本地探测语义） */
  cloud: boolean;
  probe: { reachable: boolean; reason?: string } | null;
  probeError: string | null;
  testing: boolean;
  onTest: () => Promise<LlmTestOutcome>;
}) {
  const { message } = App.useApp();
  const [outcome, setOutcome] = useState<LlmTestOutcome | null>(null);

  const run = async () => {
    const res = await onTest();
    setOutcome(res);
    if (res.ok) {
      message.success(`「${name}」测试通过`);
    } else {
      message.warning(`「${name}」测试失败：${res.detail || '未知原因'}`);
    }
  };

  /** 可达 + 备注：见组件 JSDoc 判定规则 */
  let reach: React.ReactNode;
  let remark: string;
  const probeOffline = probeError != null || (probe != null && !probe.reachable);
  if (!cloud && probeOffline) {
    // 探测失败/离线优先：陈旧测试结论不冒充可达，仅并入备注留痕
    reach = probeError ? <Text type="secondary">探测失败</Text> : <Text type="secondary">离线</Text>;
    remark = outcome
      ? `最近测试${outcome.ok ? '通过' : '失败'}：${outcome.detail || ''}`
      : (probeError || probe?.reason || '—');
  } else if (outcome) {
    // 测试结果有效（云端卡恒有效；本地卡在探测可达时有效）
    reach = outcome.ok ? <Text type="success">已验证在线</Text> : <Text type="danger">验证失败</Text>;
    remark = outcome.detail || '—';
  } else if (cloud) {
    reach = <Text type="secondary">云端 · 未验证</Text>;
    remark = '—';
  } else if (!probe) {
    reach = <Text type="secondary">探测中…</Text>;
    remark = '—';
  } else {
    reach = <Text type="secondary">在线 · 未验证</Text>;
    remark = probe.reason || '—';
  }

  /** 卡头左上角状态标识（对齐原型卡头：代号 + 名称 + 状态；正文「可达」行文案保持不变） */
  const headStatus = !cloud && probeOffline
    ? (probeError ? '不可达' : '离线')
    : outcome
      ? (outcome.ok ? '已验证' : '验证失败')
      : cloud ? '云端' : !probe ? '探测中' : '在线';
  const headTone = !cloud && probeOffline
    ? (probeError ? 'bad' : 'offline')
    : outcome
      ? (outcome.ok ? 'online' : 'bad')
      : cloud ? 'idle' : !probe ? 'busy' : 'online';

  return (
    <Card size="small" title={<div className="qed-card-head">{icon}{code && <span className="qed-card-code">{code}</span>}<span>{name}</span><span className={`qed-head-status qed-head-status-${headTone}`}>{headStatus}</span></div>}>
      <Descriptions size="small" column={1} colon={false}>
        <Descriptions.Item label="来源">{origin}</Descriptions.Item>
        <Descriptions.Item label="类型">{svcType}</Descriptions.Item>
        <Descriptions.Item label="可达">{reach}</Descriptions.Item>
        <Descriptions.Item label="备注">
          <Text
            type="secondary"
            style={{
              display: 'inline-block', maxWidth: '100%', overflow: 'hidden',
              textOverflow: 'ellipsis', whiteSpace: 'nowrap', verticalAlign: 'bottom',
            }}
            title={remark}
          >
            {remark}
          </Text>
        </Descriptions.Item>
      </Descriptions>
      <Button size="small" loading={testing} onClick={() => void run()} style={{ marginTop: 8 }}>
        测试
      </Button>
    </Card>
  );
}

/**
 * 槽位卡（PLAN-046 v3 五字段：来源 / 模型 / 渠道 / 可用 / 备注）
 * - 数据源 GET /models/{slot}；选择经 onSelect(patch) → POST /models/{slot}/select 写运行态
 * - 来源（2026-12-06 用户裁决：API 模式停用「先空着」）：只剩「本地部署」一项，
 *   单选时渲染纯文本而非 Select；模型 Select 按来源 × 渠道过滤（带备注）
 * - 渠道：local 可选（待上线置灰）、api 显示「直连」；选项集合由后端 SLOT_CHANNELS 决定
 *   （2026-12-07 用户裁决：文字 = llama.cpp / LM Studio / strata；2026-12-15 strata 上线，
 *   状态由后端派生为 available，本页无需按渠道特判；图像 = 只有 Docker）
 * - 可用行：探针判定 + 「验证」按钮真实调用（POST /llm/test/{slot}）；备注为身份一句话介绍
 * - local 来源渲染启停/重启；api 来源仅验证
 */
const RUNTIME_LABELS: Record<string, string> = {
  lmstudio: 'LM Studio',
  llamacpp: 'llama.cpp',
  strata: 'strata',
  docker: 'Docker',
};

function SlotCard({
  label, icon, code, status, statusError, testing, operating, onTest, onOperate, onSelect,
}: {
  label: string;
  icon: React.ReactNode;
  code?: string;
  /** 槽位状态（null=尚未加载） */
  status: SlotStatus | null;
  statusError: string | null;
  testing: boolean;
  operating: boolean;
  onTest: () => Promise<LlmTestOutcome>;
  /** 传入即启用启停按钮（来源 = local 时渲染） */
  onOperate?: (op: ModelOp) => void;
  /** 传入即启用来源/模型/渠道三个下拉（写运行态 manifest） */
  onSelect?: (patch: SlotSelectPatch) => Promise<boolean>;
}) {
  const { message } = App.useApp();
  const [outcome, setOutcome] = useState<LlmTestOutcome | null>(null);
  const [selecting, setSelecting] = useState(false);

  /** 槽位状态刷新（选择/轮询/重拉）后清空验证结论，可用行回落探针判定（防陈旧结论残留） */
  useEffect(() => {
    setOutcome(null);
  }, [status]);

  const run = async () => {
    const res = await onTest();
    setOutcome(res);
    if (res.ok) message.success(`「${label}」验证通过`);
    else message.warning(`「${label}」验证失败：${res.detail || '未知原因'}`);
  };

  const apply = async (patch: SlotSelectPatch, okText: string) => {
    if (!onSelect) return;
    setSelecting(true);
    const ok = await onSelect(patch);
    setSelecting(false);
    if (ok) message.success(`「${label}」${okText}`);
    else message.warning(`「${label}」切换失败`);
  };

  const isLocal = status?.source === 'local' && !status.error;
  const sourceOptions = status?.source_options ?? [];
  const channelOptions = status?.channel_options ?? [];
  const modelOptions = status?.options ?? [];

  /** 来源行：API 模式停用后只剩「本地部署」一项 → 单选时渲染纯文本，多选才出 Select */
  let sourceNode: React.ReactNode;
  if (statusError) sourceNode = <Text type="secondary">状态获取失败</Text>;
  else if (!status) sourceNode = <Text type="secondary">加载中…</Text>;
  else if (status.error) sourceNode = <Text type="danger">解析失败</Text>;
  else if (onSelect && sourceOptions.length > 1) {
    sourceNode = (
      <Select
        size="small"
        value={status.source}
        loading={selecting}
        style={{ width: '100%' }}
        onChange={(v) => void apply({ source: v }, `来源已切换为${v === 'local' ? '本地部署' : 'API 调用'}`)}
        options={sourceOptions.map((o) => ({
          value: o.value,
          label: o.status === 'pending' ? `${o.label}（待上线）` : o.label,
          disabled: o.status === 'pending',
        }))}
      />
    );
  } else if (sourceOptions.length === 1) {
    // 单选（当前 = 本地部署）：纯文本展示，避免给出无意义的单选项下拉
    sourceNode = <Text>{sourceOptions[0].label}</Text>;
  } else {
    sourceNode = <Text>{status.source === 'local' ? '本地部署' : 'API 调用'}</Text>;
  }

  /** 模型行：按来源 × 渠道过滤的身份下拉（带一句话备注）；无下拉时显示当前身份 */
  let modelNode: React.ReactNode;
  if (statusError || !status) modelNode = <Text type="secondary">—</Text>;
  else if (status.error) modelNode = <Text type="danger">解析失败</Text>;
  else if (onSelect && modelOptions.length > 0) {
    modelNode = (
      <Select
        size="small"
        value={status.identity}
        loading={selecting}
        style={{ width: '100%' }}
        onChange={(v) => void apply({ model: v }, `已切换为 ${v}`)}
        options={modelOptions.map((o) => ({ value: o.value, label: o.label, title: o.description }))}
      />
    );
  } else {
    modelNode = <Text>{status.identity || status.model || '未配置'}</Text>;
  }

  /** 渠道行：api → 直连；local → 按槽位渲染（文字 默认/llama.cpp/LM Studio/strata，图像 默认/Docker；待上线置灰） */
  let channelNode: React.ReactNode;
  if (statusError || !status) channelNode = <Text type="secondary">—</Text>;
  else if (status.error) channelNode = <Text type="danger">解析失败</Text>;
  else if (status.source === 'api') channelNode = <Text>直连</Text>;
  else if (onSelect && channelOptions.length > 0) {
    channelNode = (
      <Select
        size="small"
        value={status.runtime || 'default'}
        loading={selecting}
        style={{ width: '100%' }}
        onChange={(v) => void apply({ runtime: v }, `渠道已切换为${RUNTIME_LABELS[v] ?? '默认'}`)}
        options={channelOptions.map((o) => ({
          value: o.value,
          label: o.status === 'pending' ? `${o.label}（待上线）` : o.label,
          disabled: o.status === 'pending',
        }))}
      />
    );
  } else {
    channelNode = <Text>{RUNTIME_LABELS[status.runtime ?? ''] ?? status.runtime ?? '—'}</Text>;
  }

  /** 可用行：验证结论 > 解析失败 > 探针判定 */
  let avail: React.ReactNode;
  if (statusError || !status) avail = <Text type="secondary">—</Text>;
  else if (status.error) avail = <Text type="danger">不可用</Text>;
  else if (outcome) avail = outcome.ok ? <Text type="success">可用</Text> : <Text type="danger">不可用</Text>;
  else if (status.ready) avail = <Text type="success">可用</Text>;
  else avail = <Text type="warning">{status.availability || '未就绪'}</Text>;

  /** 备注：身份一句话介绍 > 解析错误 > 回退备注 */
  const remark = status?.description || status?.error || status?.notes?.join('；') || '—';

  /** 卡头左上角状态标识（对齐原型卡头；正文「可用」行与验证按钮保持不变） */
  const headStatus = statusError || !status
    ? '—'
    : status.error ? '不可用'
      : outcome ? (outcome.ok ? '可用' : '不可用')
        : status.ready ? '可用' : (status.availability || '未就绪');
  const headTone = statusError || !status ? 'idle'
    : status.error ? 'bad'
      : outcome ? (outcome.ok ? 'online' : 'bad')
        : status.ready ? 'online' : 'busy';

  return (
    <Card size="small" title={<div className="qed-card-head">{icon}{code && <span className="qed-card-code">{code}</span>}<span>{label}</span><span className={`qed-head-status qed-head-status-${headTone}`}>{headStatus}</span></div>}>
      <Descriptions size="small" column={1} colon={false}>
        <Descriptions.Item label="来源">{sourceNode}</Descriptions.Item>
        <Descriptions.Item label="模型">{modelNode}</Descriptions.Item>
        <Descriptions.Item label="渠道">{channelNode}</Descriptions.Item>
        <Descriptions.Item label="可用">
          <Space>
            {avail}
            <Button size="small" loading={testing} onClick={() => void run()}>
              验证
            </Button>
          </Space>
        </Descriptions.Item>
        <Descriptions.Item label="备注">
          <Text
            type="secondary"
            style={{
              display: 'inline-block', maxWidth: '100%', overflow: 'hidden',
              textOverflow: 'ellipsis', whiteSpace: 'nowrap', verticalAlign: 'bottom',
            }}
            title={remark}
          >
            {remark}
          </Text>
        </Descriptions.Item>
      </Descriptions>
      {isLocal && onOperate && (
        <Space wrap style={{ marginTop: 8 }}>
          <Button size="small" type="primary" icon={<PoweroffOutlined />} loading={operating} onClick={() => onOperate('start')}>
            启动
          </Button>
          <Button size="small" icon={<PoweroffOutlined />} loading={operating} onClick={() => onOperate('stop')}>
            停止
          </Button>
          <Button size="small" icon={<SyncOutlined />} loading={operating} onClick={() => onOperate('restart')}>
            重启
          </Button>
        </Space>
      )}
    </Card>
  );
}

/**
 * 控制台（`#/admin`）
 * - 数据源：全局 runtime store（AdminLayout 进入管理台拉取一次，本页挂载补拉保新鲜；
 *   GPU 显存构成 60s 定时刷新）
 * - 操作区：「刷新」（fetchAll 数据重拉）置于标题行右侧——全局顶栏已提升至 AdminLayout，
 *   页面按钮动作下沉（方案 A，2026-08-24）；「重新加载页面」已删（与浏览器刷新等价）
 * - 四服务卡：8900 恒在线（重启经 /self-restart，成功后自动刷新）/ 8901·8902 启停重启（确认框 +
 *   操作后轮询收敛）/ 8903 前端服务（在线重启、离线启动，无停止；web 兜底合并见 runtime store）
 *   四服务启停互不受限（ARCH-041）：任一单元在飞只挡自己（按钮 loading / busy），跨单元照常派发
 * - 区块顺序：服务管理 → 基础设施 → 资源监控（GPU 状态 + 模型槽位卡）
 * - GPU 状态卡：/monitor/gpu（组件独立模块 components/GpuOverview）
 * - 槽位卡（PLAN-046 v3）：文字/图像两槽位（/models/{slot}）五字段——来源 / 模型 /
 *   渠道 / 可用 / 备注；来源与渠道槽位级可切换（/models/{slot}/select 写 manifest），
 *   可用行探针判定 + 验证按钮；local 来源渲染启停；向量槽位暂不显示（2026-10-03 用户
 *   裁决：无必要），状态仍随 /models 轮询入 store
 * - 受限启动（ARCH-040）：点「启动」时若对方本地槽位在跑（source=local 且 ready），先弹确认框
 *   说明「需先停止 <对方槽位>」，确认＝store 两段派发 stop(对方)→start(本槽)、取消＝零请求；
 *   对方未在跑维持单击直发（后端单活仲裁不改，仍作自动链路与竞态兜底）
 * - 离线降级：8900 不可达显示错误横幅，不白屏
 * - 分批刷新（ARCH-038）：三分区标题各挂分区级 Spin（store 的 pendingRoutes 按 ZONE_ROUTES
 *   聚合），慢路只让自己分区转圈；「刷新」按钮不背全局 loading，不再等最慢路
 */
/** 槽位显示名与对位（受限启动预检用，ARCH-040：本地模型单活只发生在 text↔vision 两槽之间） */
const SLOT_DISPLAY: Record<ModelSlot, string> = { text: '文字模型', vision: '图像模型' };
const otherSlot = (slot: ModelSlot): ModelSlot => (slot === 'text' ? 'vision' : 'text');

/** 本地槽位是否正在占显存（预检判据＝来源 local 且探针就绪；只读 store 现值，不发额外请求） */
function isLocalRunning(status: SlotStatus | null): boolean {
  return !!status && status.source === 'local' && status.ready;
}

/**
 * 受控确认框载荷（ARCH-040 扩展 slot 分支）：服务卡与受限启动共用一个 Modal，
 * 按 kind 取文案与派发路径。
 */
type ConfirmTarget =
  | { kind: 'service'; name: string; op: ServiceOp; display: string }
  | { kind: 'slot'; slot: ModelSlot; other: ModelSlot };

export default function Console() {
  const {
    services, dbStatus, gpu, gpuError, slots, slotErrors,
    error, dbError, pendingOps, testing, pendingRoutes, fetchAll, fetchGpu, operate,
    operateModel, startLocalModel, selectModel, testDatabase, testText, testVision,
  } = useRuntimeStore();
  const { message } = App.useApp();

  useEffect(() => {
    void fetchAll();
  }, [fetchAll]);

  /** GPU 显存构成 60s 静默自动刷新（REQ-038）：操作收敛轮询期间跳过，卸载清理 */
  useEffect(() => {
    const timer = setInterval(() => {
      if (!useRuntimeStore.getState().pendingOps.length) void fetchGpu();
    }, GPU_REFRESH_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [fetchGpu]);

  const cards = useMemo(() => withWebServiceFallback(services), [services]);

  /** 分区级转圈（ARCH-038）：本区任一路在飞即转，慢路不拖累已落定的分区 */
  const zoneSpin = (zone: PendingZone) => (isZonePending(pendingRoutes, zone)
    ? <Spin size="small" style={{ marginLeft: 8 }} />
    : null);

  /** 槽位操作结果提示（两段式失败段按所属槽位取标签） */
  const notifySlot = (result: OperateResult, slot: ModelSlot, opLabel: string) => {
    const label = SLOT_DISPLAY[slot];
    if (result.success) {
      message.success(`「${label}」${opLabel}成功（${result.status}）`);
    } else {
      message.warning(`「${label}」${opLabel}未生效：${result.reason ?? '状态未收敛'}`);
    }
  };

  /** 槽位操作（/models/{slot}/{op}，消息提示；停止/重启直发） */
  const onModelOperate = async (slot: ModelSlot, op: ModelOp) => {
    const result = await operateModel(slot, op);
    notifySlot(result, slot, OP_LABELS[op]);
  };

  /** 受限启动两段式（ARCH-040）：确认框「确认启动」后派发 stop(对方) → start(本槽) */
  const onStartAfterStop = async (slot: ModelSlot, other: ModelSlot) => {
    const result = await startLocalModel(slot, other);
    const failedAtOther = !result.success && result.name === other;
    notifySlot(result, failedAtOther ? other : slot, failedAtOther ? '停止' : '启动');
  };

  /** 点「启动」的入口：对方本地槽位在跑 → 先出受限确认框；未在跑维持单击直发 */
  const requestModelOperate = (slot: ModelSlot, op: ModelOp) => {
    if (op === 'start') {
      const other = otherSlot(slot);
      if (isLocalRunning(slots[other])) {
        setConfirmTarget({ kind: 'slot', slot, other });
        return;
      }
    }
    void onModelOperate(slot, op);
  };

  /** 槽位运行态选择（来源/渠道/身份，POST /models/{slot}/select 写 manifest） */
  const onSelectModel = (slot: SlotName, patch: SlotSelectPatch) => selectModel(slot, patch);

  /** 统一成功/失败提示（2026-08-17 用户裁决：只提示收敛结果；失败统一用 message） */
  const notifyResult = (result: OperateResult) => {
    const svc = services.find((s) => s.name === result.name);
    const label = displayName(svc ?? { name: result.name, label: result.name } as ServiceStatus);
    const opLabel = OP_LABELS[result.op];
    if (result.success) {
      message.success(`「${label}」${opLabel}成功（${result.status}）`);
    } else {
      message.warning(`「${label}」${opLabel}未生效：${result.reason ?? '状态未收敛'}`);
    }
  };

  const onOperate = async (name: string, op: ServiceOp) => {
    const result = await operate(name, op);
    notifyResult(result);
  };

  /** 8900 自重启（/self-restart，成功后 3s 自动刷新；确认由受控 Modal 负责） */
  const doRestartConfig = async () => {
    try {
      await selfRestart({ timeoutMs: 15000 });
      message.success('8900 重启中，约 3 秒后页面自动刷新');
      setTimeout(() => window.location.reload(), 3000);
    } catch (err) {
      message.warning(`8900 重启失败：${describeError(err)}`);
    }
  };

  /** 受控确认框状态（服务卡 + 受限启动共用，ARCH-040）；null 表示未打开 */
  const [confirmTarget, setConfirmTarget] = useState<ConfirmTarget | null>(null);

  const executeConfirm = (target: ConfirmTarget) => {
    setConfirmTarget(null);
    if (target.kind === 'slot') {
      void onStartAfterStop(target.slot, target.other);
    } else if (target.name === 'config') {
      void doRestartConfig();
    } else {
      void onOperate(target.name, target.op);
    }
  };

  /** 确认框文案（受限启动给「先停对方」的代价说明，服务卡按操作给语义） */
  const confirmTitle = (target: ConfirmTarget): string => (
    target.kind === 'slot'
      ? `确认启动「${SLOT_DISPLAY[target.slot]}」？`
      : `确认${OP_LABELS[target.op]}「${target.display}」？`
  );

  const confirmBody = (target: ConfirmTarget): string => {
    if (target.kind === 'slot') {
      return `受限：本地模型单活，启动「${SLOT_DISPLAY[target.slot]}」需先停止「${SLOT_DISPLAY[target.other]}」`
        + '——对方卸载完成后才开始加载本槽位模型。';
    }
    if (target.op === 'start') return '启动该服务，将拉起对应端口进程，就绪后状态自动转为在线。';
    if (target.op === 'stop') return '停止后该服务将不可用，可随时重新启动。';
    if (target.name === 'config') return '8900 重启将短暂中断所有管理接口，约 3 秒后页面自动刷新恢复。';
    return '重启会中断当前运行中的任务。';
  };

  return (
    <Layout.Content className="qed-admin-console" style={{ padding: 32, maxWidth: 1280, width: '92%', margin: '0 auto' }}>
      <div className="qed-page-head">
        <div className="qed-page-head-title">
          <Title level={2} style={{ marginTop: 0, marginBottom: 0 }}>
            控制台
          </Title>
          <span className="qed-page-eyebrow">/ CONTROL OVERVIEW</span>
        </div>
        <div className="qed-page-actions">
          <span className="qed-last-sync">LAST SYNC · LIVE</span>
          <Button icon={<ReloadOutlined />} onClick={() => void fetchAll()}>
            刷新
          </Button>
        </div>
      </div>
      <Text type="secondary" style={{ display: 'block', marginBottom: 16, marginTop: 8 }}>
        QED 服务管理 + 资源监控
      </Text>

      {error && (
        <Alert
          type="error" showIcon style={{ marginBottom: 16 }}
          message="控制台数据获取失败"
          description={`${error}。请确认 8900 管理服务已启动后点「刷新」。`}
        />
      )}

      {/* ①服务管理（四服务卡；web仅重启，config仅重启） */}
      <div className="qed-zone-head">
        <span className="qed-zone-idx">01</span>
        <Title level={4} style={{ marginTop: 24, marginBottom: 0 }}>服务管理{zoneSpin('services')}</Title>
      </div>
      <Row gutter={[16, 16]}>
        {cards.map((svc) => (
          <Col xs={24} md={12} xl={6} key={svc.name}>
            <ServiceCard
              svc={svc}
              operating={isOpBusy(pendingOps, svcOpUnit(svc.name))}
              onConfirm={(op) => setConfirmTarget({ kind: 'service', name: svc.name, op, display: displayName(svc) })}
              onRestartConfig={() => setConfirmTarget({ kind: 'service', name: svc.name, op: 'restart', display: displayName(svc) })}
            />
          </Col>
          ))}
        </Row>

      {/* 受控确认框（2026-08-18：替代 Modal.confirm 静态方法——React 19 下静态方法点击无反应；
          ARCH-040 起兼承载槽位受限启动的「先停对方」确认） */}
      <Modal
          open={confirmTarget !== null}
          title={confirmTarget ? confirmTitle(confirmTarget) : ''}
          okText={confirmTarget ? (confirmTarget.kind === 'slot' ? '确认启动' : `确认${OP_LABELS[confirmTarget.op]}`) : ''}
          cancelText="取消"
          onOk={() => confirmTarget && executeConfirm(confirmTarget)}
          onCancel={() => setConfirmTarget(null)}
        >
          {confirmTarget ? confirmBody(confirmTarget) : ''}
        </Modal>

      {/* ②基础设施（元数据库：只读探测 + 测试，本期不做启停） */}
      <div className="qed-zone-head">
        <span className="qed-zone-idx">02</span>
        <Title level={4} style={{ marginTop: 24, marginBottom: 0 }}>基础设施{zoneSpin('infra')}</Title>
      </div>
      <Row gutter={[16, 16]}>
        <Col xs={24} md={12} xl={12}>
          <DependencyCard
            name="元数据库"
            icon={<DatabaseOutlined />}
            code="DB-01"
            origin="本地"
            svcType="MySQL"
            cloud={false}
            probe={dbStatus}
            probeError={dbError}
            testing={testing === 'db'}
            onTest={testDatabase}
          />
        </Col>
      </Row>

      {/* ③资源监控（本机状态 + 本地模型）——GPU 半宽、两枚 SLOT 各 1/4，同排铺满整行；
          向量槽位按 2026-10-03 用户裁决暂不显示（状态仍随 /models 轮询落 store，不渲染卡片） */}
      <div className="qed-zone-head">
        <span className="qed-zone-idx">03</span>
        <Title level={4} style={{ marginTop: 24, marginBottom: 0 }}>资源监控{zoneSpin('resources')}</Title>
      </div>
      <Row gutter={[16, 16]}>
        <Col xs={24} md={24} xl={12}>
          <GpuOverview gpu={gpu} gpuError={gpuError} slots={slots} />
        </Col>
        <Col xs={24} md={12} xl={6}>
          <SlotCard
            label="文字模型"
            icon={<RobotOutlined />}
            code="SLOT · TEXT"
            status={slots.text}
            statusError={slotErrors.text}
            testing={testing === 'text'}
            operating={isOpBusy(pendingOps, slotOpUnit('text'))}
            onTest={testText}
            onOperate={(op) => requestModelOperate('text', op)}
            onSelect={(patch) => onSelectModel('text', patch)}
          />
        </Col>
        <Col xs={24} md={12} xl={6}>
          <SlotCard
            label="图像模型"
            icon={<PictureOutlined />}
            code="SLOT · VISION"
            status={slots.vision}
            statusError={slotErrors.vision}
            testing={testing === 'vision'}
            operating={isOpBusy(pendingOps, slotOpUnit('vision'))}
            onTest={testVision}
            onOperate={(op) => requestModelOperate('vision', op)}
            onSelect={(patch) => onSelectModel('vision', patch)}
          />
        </Col>
      </Row>
    </Layout.Content>
  );
}
