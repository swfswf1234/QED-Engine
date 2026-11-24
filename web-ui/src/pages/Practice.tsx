/**
 * 学习中心 · 课后练习核心屏（`#/practice`，REQ-130 单题流）
 * 设计：docs/design/frontend/learning-practice-ui.md（本面口径与降级矩阵正本）＋
 *       docs/plans/2026-10-18-practice-by-domain-and-progress.md §A/§B（形态与选题口径）
 * - 一屏一题：进场即取该领域的选题计划（`GET /learn/practice/plan?domain=`），首屏＝计划第一题；
 *   出什么题由后端按进度门与简单可用序判定（§B1／§B2），本屏不选题、不造题
 * - 领域框与书架清单同源同序（星图 `domains`），默认第一个；层级唯一事实源＝URL（`?domain=`）
 * - 位次只存本地位（随停随进、刷新回首位）：不进 URL、不落任何表
 * - 显示门在服务端（§6）：能出列的题必带题解，本屏因此没有「该题暂无解答」禁用态、也不复制该判据
 * - `查看解答`＝题卡**下方同屏**展开解答框（不是弹窗，用户 2026-11-18 裁），再点 `收起解答` 折回；
 *   换题／换领域／刷新自动清空（§5）。取数＝`GET /learn/questions/{id}/solution`，只读不留痕
 * - 卡头只写 `课程归属：〈课程名〉`（不带领域名）、不显示来源行（§4 序 1／序 3）
 * - 排版与书架清单对齐（§A1 七条）；面间零跳转；数据一律经 8900（ADR 0007）
 * - 旧四区（今日面板／题源工作区／已梳习题／错题本）本轮从核心屏下线、实现不下架（组件与 store 原样在册）
 */
import { useCallback, useEffect, useState } from 'react';
import {
  Alert, Button, Card, Select, Space, Spin, Typography,
} from 'antd';
import {
  LeftOutlined, QuestionCircleOutlined, ReloadOutlined,
} from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import HelpModal from '../components/HelpModal';
import MarkdownView from '../components/MarkdownView';
import { ApiError } from '../api/client';
import {
  getPracticePlan, getQuestionSolution, getStarMap,
  type PracticePlanItem, type QuestionSolution, type StarMapDomain,
} from '../api/learn';
import { headerButtonStyle } from '../theme';

const { Text, Title } = Typography;

/** 单次取回的计划题数上限（服务端封顶 500）：一屏一题不必分页，取满一趟即可推进 */
const PLAN_REQUEST_ITEMS = 500;

/** 题解来源闭集的人读说法（后端回 `answer_source` 原值，界面不出现英文码） */
const ANSWER_SOURCE_LABELS: Record<string, string> = {
  same_page: '本题所在页',
  solution_section: '书后解答',
  sibling_book: '配套解答书',
  manual: '人工录入',
  llm: '整理补充',
};

/** §A5 两类不可达分开说：目录不可达（拿不到课程与领域） vs 练习数据不可达 */
type FailureKind = 'catalog' | 'practice' | null;

/**
 * 读取失败的异常样式（2026-11-22 用户令）：失败直接报异常，不做友好降级、不设 `重试`。
 * 异常要带可定位信息（请求与状态），不吞错、不改写成「暂无内容」这类会被误读的话术。
 */
const errorBoxStyle: React.CSSProperties = {
  border: '1px solid #ffccc7',
  background: '#fff2f0',
  borderRadius: 4,
  padding: '10px 12px',
  color: '#a8071a',
  lineHeight: 1.7,
  fontSize: 13,
};

/** 解答框状态：`open` 只描述题卡下方那一格在不在，浮层语义已废（§5） */
interface SolutionState {
  open: boolean;
  loading: boolean;
  failed: boolean;
  data: QuestionSolution | null;
}

const CLOSED_SOLUTION: SolutionState = { open: false, loading: false, failed: false, data: null };

/** 目录不可达由服务端以纯文本 detail 报出（`ApiError.message` 即该文案），本屏据此只换话术、不拼裸错误串 */
function classifyFailure(err: unknown): FailureKind {
  if (err instanceof ApiError && err.message.includes('课程目录不可达')) return 'catalog';
  return 'practice';
}

/** 知识点标记（§A3 第 2 款）：`kp_id` 空＝课程级题；标题解不出时退回标 `kp_id` 原值，不留空 */
export function knowledgePointCopy(item: PracticePlanItem): string {
  if (!item.kp_id) return '课程级题';
  return `知识点：${item.kp_title || item.kp_id}`;
}

export default function Practice() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [domains, setDomains] = useState<StarMapDomain[]>([]);
  const [items, setItems] = useState<PracticePlanItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [failure, setFailure] = useState<FailureKind>(null);
  const [position, setPosition] = useState(0);
  const [helpOpen, setHelpOpen] = useState(false);
  const [solution, setSolution] = useState<SolutionState>(CLOSED_SOLUTION);

  const domain = searchParams.get('domain') ?? domains[0]?.domain_id ?? '';
  const current = items[position] ?? null;

  /** 领域列表与书架同源（星图 `domains`）；取不到不挡本屏，只是没领域可选 */
  const loadDomains = useCallback(async () => {
    try {
      setDomains((await getStarMap()).domains);
    } catch {
      setDomains([]);
    }
  }, []);

  /** 选题计划＝该领域当前可练的有序题列（只读；位次与进度都不回写） */
  const loadPlan = useCallback(async (target: string) => {
    if (!target) {
      setItems([]);
      setLoading(false);
      return;
    }
    setSyncing(true);
    setPosition(0);
    setSolution(CLOSED_SOLUTION);
    try {
      const result = await getPracticePlan(target, PLAN_REQUEST_ITEMS);
      setItems(result.items);
      setFailure(null);
    } catch (err) {
      // 2026-11-22 用户令：读取失败一律直报异常，不按 404/503 分支降级成「空池」话术
      setItems([]);
      setFailure(classifyFailure(err));
    } finally {
      setSyncing(false);
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDomains();
  }, [loadDomains]);

  useEffect(() => {
    void loadPlan(domain);
  }, [domain, loadPlan]);

  /** 选课＝写查询参数，回退／分享都跟着 URL 走（判例 `#/knowledge`） */
  const selectDomain = (value: string) => {
    const next = new URLSearchParams(searchParams);
    next.set('domain', value);
    setSearchParams(next);
  };

  /** 刷新＝重取选题计划与进度上下文，不重挂整块 effect */
  const refresh = () => {
    if (domains.length === 0) void loadDomains();
    void loadPlan(domain);
  };

  const openSolution = (item: PracticePlanItem) => {
    setSolution({ open: true, loading: true, failed: false, data: null });
    getQuestionSolution(item.question_id)
      .then((data) => setSolution({ open: true, loading: false, failed: false, data }))
      .catch(() => setSolution({ open: true, loading: false, failed: true, data: null }));
  };

  /** 收起＝只折回题卡下方那一格，位次不推进（§5：跳题是干扰） */
  const closeSolution = () => setSolution(CLOSED_SOLUTION);

  const toggleSolution = (item: PracticePlanItem) => {
    if (solution.open) closeSolution();
    else openSolution(item);
  };

  /** 换题即清空解答框：解答永远属于当前这一题，不跨题残留（§5） */
  const goTo = (next: number) => {
    setSolution(CLOSED_SOLUTION);
    setPosition(next);
  };

  const renderQuestion = () => {
    // 2026-11-24 用户令：请求在途（含换领域／刷新的重取）＝转圈待进行，
    // 不得把「还没回来」渲染成「未返回可练的题」的异常——异常只属于真实失败或真实空结果。
    if (loading || syncing) return <Spin style={{ display: 'block', margin: '24px auto' }} />;
    if (failure === 'practice') {
      return (
        <div className="practice-error" data-testid="practice-error" style={errorBoxStyle}>
          <Text strong>练习数据读取失败</Text>
          <div>
            请求 <Text code>GET /learn/practice/plan</Text> 未能完成：练习数据暂时不可用。
          </div>
        </div>
      );
    }
    // 2026-11-22 用户令：筛选全在后端（领域只列有题的、计划只出已学到且配齐解答的题），
    // 前端因此没有「没题型」空态——响应已回且确实零题时才按系统异常直报，不解释成「为什么没题」。
    if (!current) {
      return (
        <div className="practice-error" data-testid="practice-error" style={errorBoxStyle}>
          <Text strong>练习数据读取失败</Text>
          <div>
            请求 <Text code>GET /learn/practice/plan</Text> 未返回可练的题：后端筛选结果为空。
          </div>
        </div>
      );
    }
    return (
      <Space direction="vertical" size={12} style={{ width: '100%' }}>
        <Card
          size="small"
          title={
            <Space direction="vertical" size={2}>
              <Text>{`课程归属：${current.course_label || current.course_id}`}</Text>
              <Text type="secondary" style={{ fontSize: 12 }}>{knowledgePointCopy(current)}</Text>
            </Space>
          }
        >
          <div className="stem" style={{ lineHeight: 1.9 }}>
            <MarkdownView markdown={current.stem} />
          </div>
        </Card>
        {solution.open && (
          <Card size="small" title="习题解答" data-testid="solution-box">
            {renderSolutionBody()}
          </Card>
        )}
        {/* 动作行恒在题面（及展开后的解答）下方：上一题 / 查看解答 / 下一题（2026-11-22 用户令） */}
        <Space size={8} wrap align="center">
          <Button
            icon={<LeftOutlined />}
            disabled={position === 0}
            onClick={() => goTo(Math.max(0, position - 1))}
          >
            上一题
          </Button>
          <Button onClick={() => toggleSolution(current)}>
            {solution.open ? '收起解答' : '查看解答'}
          </Button>
          <Button
            disabled={position >= items.length - 1}
            onClick={() => goTo(Math.min(items.length - 1, position + 1))}
          >
            下一题
          </Button>
        </Space>
      </Space>
    );
  };

  const renderSolutionBody = () => {
    if (solution.loading) return <Spin style={{ display: 'block', margin: '16px auto' }} />;
    if (solution.failed || !solution.data) {
      return (
        <div className="practice-error" data-testid="solution-error" style={errorBoxStyle}>
          <Text strong>解答读取失败</Text>
          <div>
            请求 <Text code>GET /learn/questions/&#123;id&#125;/solution</Text> 未能完成：
            解答数据暂时不可用。
          </div>
        </div>
      );
    }
    const body = solution.data;
    return (
      <Space direction="vertical" size={8} style={{ width: '100%' }}>
        {body.answer_back && (
          <div>
            <Text strong>解答</Text>
            <MarkdownView markdown={body.answer_back} />
          </div>
        )}
        {body.explanation && (
          <div>
            <Text strong>讲解</Text>
            <MarkdownView markdown={body.explanation} />
          </div>
        )}
        {body.expected_answer && (
          <div>
            <Text strong>参考答案</Text>
            <MarkdownView markdown={body.expected_answer} />
          </div>
        )}
        {ANSWER_SOURCE_LABELS[body.source] && (
          <Text type="secondary" style={{ fontSize: 12 }}>
            {`题解出处：${ANSWER_SOURCE_LABELS[body.source]}`}
          </Text>
        )}
      </Space>
    );
  };

  return (
    <div style={{ minHeight: '100vh', background: '#f5f7fa' }}>
      <AppHeader
        actions={
          <Space>
            <Button icon={<QuestionCircleOutlined />} style={headerButtonStyle} onClick={() => setHelpOpen(true)}>
              使用手册
            </Button>
            <Button icon={<ReloadOutlined />} style={headerButtonStyle} loading={syncing} onClick={refresh}>
              刷新
            </Button>
            <Button icon={<LeftOutlined />} style={headerButtonStyle} onClick={() => navigate('/')}>
              返回
            </Button>
          </Space>
        }
      />
      <div style={{ padding: '16px 24px', maxWidth: 1280 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
          <Title level={4} style={{ margin: 0 }}>学习中心·课后练习</Title>
          <Space size={8}>
            <Text type="secondary">领域</Text>
            <Select
              aria-label="领域"
              value={domain || undefined}
              onChange={selectDomain}
              style={{ width: 200 }}
              options={domains.map((row) => ({ value: row.domain_id, label: row.name }))}
            />
          </Space>
        </div>
        <Text type="secondary">
          课后练习跟着您的学习进度走：学到哪儿，就练到哪儿；这一领域的基础课随时可练。
        </Text>

        {failure === 'catalog' && (
          <Alert
            style={{ margin: '12px 0' }}
            type="error"
            showIcon
            message="课程目录不可达"
            description="请求 GET /learn/courses 未能完成：暂时读不到课程与领域清单。"
          />
        )}

        <div style={{ marginTop: 12 }}>{renderQuestion()}</div>
      </div>
      <HelpModal open={helpOpen} onClose={() => setHelpOpen(false)} page="practice" />
    </div>
  );
}
