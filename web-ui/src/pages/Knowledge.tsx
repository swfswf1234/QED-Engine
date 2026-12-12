/**
 * 学习中心·知识探索（`#/knowledge`，单页两级视图）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * （用户 2026-12-04 逐条裁决；星图为最高目标，本轮按图谱状态实现）
 *
 * - 一个页面承载「领域知识图谱」与「课程章节链」两级：点课程节点就地下钻（`?course={id}`），
 *   回退只走面包屑；层级状态的唯一事实源＝URL，组件内不存私有层级态
 * - 领域层：X 轴＝先修拓扑深度（从左到右由浅到深）、Y 轴＝学习方向泳道、直角连线占独立通道
 * - 课程层：章从左到右成一条链，章内知识点按学习顺序从上到下，默认折叠，不画连线
 * - 信息面收窄：大标题 + 面包屑 + 领域下拉（只属领域层）；统计数与图例不进画面
 * - 交互：拖拽平移（领域层）／滚轮横向平移（课程层）；**不缩放**（用户裁决：默认大小）
 * - 数据＝GET /learn/star-map；课程层＝GET /learn/courses/{id}/knowledge-points
 * - 降级：8900 或课程目录不可达 → 提示 + 重试，不白屏；刷新只重取当前视图数据
 */
import { useEffect, useState } from 'react';
import { Alert, Breadcrumb, Button, Select, Typography } from 'antd';
import { LeftOutlined, QuestionCircleOutlined, ReloadOutlined } from '@ant-design/icons';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import QedHeader from '../components/QedHeader';
import HelpModal from '../components/HelpModal';
import KnowledgeGraph from '../components/KnowledgeGraph';
import CourseKnowledge from './CourseKnowledge';
import { useStarMapStore } from '../stores/starMap';
import { useCourseKnowledgeStore } from '../stores/courseKnowledge';
import { describeError } from '../api/client';
import '../design/tokens.css';
import '../knowledge.css';

const { Title } = Typography;

export default function Knowledge() {
  const domains = useStarMapStore((s) => s.domains);
  const edges = useStarMapStore((s) => s.edges);
  const domainId = useStarMapStore((s) => s.domainId);
  const loading = useStarMapStore((s) => s.loading);
  const error = useStarMapStore((s) => s.error);
  const fetchStarMap = useStarMapStore((s) => s.fetchStarMap);
  const selectDomain = useStarMapStore((s) => s.selectDomain);
  const course = useCourseKnowledgeStore((s) => s.course);
  const courseLoading = useCourseKnowledgeStore((s) => s.loading);
  const fetchCourse = useCourseKnowledgeStore((s) => s.fetchCourse);
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const courseId = searchParams.get('course') ?? '';
  const [helpOpen, setHelpOpen] = useState(false);

  useEffect(() => {
    void fetchStarMap();
  }, [fetchStarMap]);

  const domain = domains.find((d) => d.domain_id === domainId) ?? domains[0] ?? null;

  /** 层级只由查询参数承载：进课程层写 ?course=，回领域层清该参数 */
  const setCourseParam = (id: string | null) => {
    const next = new URLSearchParams(searchParams);
    if (id) next.set('course', id);
    else next.delete('course');
    setSearchParams(next);
  };

  const refresh = () => {
    if (courseId) void fetchCourse(courseId);
    else void fetchStarMap();
  };

  const breadcrumbItems = courseId
    ? [{ title: <Link to="/knowledge">知识探索</Link> }, { title: course?.name ?? courseId }]
    : [{ title: '知识探索' }];

  return (
    <div className="qed-paper kn-page">
      <QedHeader
        glyph="⊕"
        status={<>EXPLORE / <span className="qed-sq is-live" aria-hidden="true" /> GRAPH</>}
        actions={
          <>
            <Button icon={<QuestionCircleOutlined />} onClick={() => setHelpOpen(true)}>使用手册</Button>
            <Button
              icon={<ReloadOutlined />}
              loading={courseId ? courseLoading : loading}
              onClick={refresh}
            >
              刷新
            </Button>
            <Button icon={<LeftOutlined />} onClick={() => navigate('/')}>返回</Button>
          </>
        }
      />
      <main className="kn-body">
        <div className="kn-head">
          <div className="kn-title-row">
            <Title level={2} className="kn-title">学习中心·知识探索</Title>
            {/* 领域下拉只属领域层：课程层不配置，但占位由弹性空白承担，排版与书架一致 */}
            <div className="kn-domain">
              {!courseId && (
                <>
                  <span className="qed-mono">DOMAIN</span>
                  <Select
                    aria-label="领域"
                    className="kn-domain-select"
                    value={domain?.domain_id}
                    placeholder="暂无领域"
                    onChange={selectDomain}
                    options={domains.map((d) => ({ value: d.domain_id, label: d.name }))}
                  />
                </>
              )}
            </div>
          </div>
          <Breadcrumb aria-label="面包屑" className="kn-breadcrumb" items={breadcrumbItems} />
        </div>

        {!courseId && error && (
          <Alert
            type="warning"
            showIcon
            className="kn-alert"
            message="知识图谱数据不可达"
            description={`${describeError(error)}。8900 / 课程目录离线时降级展示，不阻塞其他界面。`}
            action={<Button size="small" onClick={() => void fetchStarMap()}>重试</Button>}
          />
        )}

        {courseId ? (
          <CourseKnowledge courseId={courseId} />
        ) : (
          <div className="kn-field">
            {domain && domain.tracks.some((t) => t.courses.length > 0) ? (
              <KnowledgeGraph domain={domain} edges={edges} onSelectCourse={setCourseParam} />
            ) : (
              !loading && (
                <div className="kn-empty">
                  {error ? '课程目录暂不可达，知识图谱无课程可展示' : '课程体系为空：请先在文档下载管理中登记领域与课程'}
                </div>
              )
            )}
          </div>
        )}
      </main>
      <HelpModal open={helpOpen} onClose={() => setHelpOpen(false)} page="knowledge" />
    </div>
  );
}
