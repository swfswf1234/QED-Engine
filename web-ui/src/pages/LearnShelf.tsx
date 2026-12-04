/**
 * 学习中心 · 书架（`#/learn`）
 * 口径正本：docs/plans/2026-12-04-req192-learning-center-four-screens-redesign.md
 * 版式（原型确认）：页头统一 + 标题行（标题 / 领域段选 / 排序）+ 教材卡网格
 * - 教材卡＝白卡：书名 / STAGE 标签 / 简介 / 进度条 / 进入学习；未完成＝灰卡不可进、不显示进度
 * - 清单＝共享表直读：`GET /api/v1/learn/courses`；页头「刷新」即重新列清单
 * - 忽略＝教材级 `dismissed`（resources JSON 键，零 DDL），收起后可在「已忽略」区按回来
 * - 数据一律经 8900（ADR 0007），8900 不可达降级空态、不白屏
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, Button, Select, Spin, Tooltip } from 'antd';
import { LeftOutlined, QuestionCircleOutlined, ReloadOutlined, UndoOutlined, EyeInvisibleOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import QedHeader from '../components/QedHeader';
import HelpModal from '../components/HelpModal';
import { describeError } from '../api/client';
import {
  getStarMap, listLearnCourses, patchLearnCourse,
  type CourseResource, type LearnBookProgress, type LearnCourse, type StarMapDomain,
} from '../api/learn';
import { bookEnterable, nonTextbookRefs } from '../stores/learnWorkbench';
import '../design/tokens.css';
import './shelf.css';

/** 学习阶段层级（与知识探索面同一套 stage 词） */
const STAGE_ORDER = ['基础', '主干', '分支', '前沿'];

const stageRank = (stage: string) => {
  const index = STAGE_ORDER.indexOf(stage);
  return index < 0 ? STAGE_ORDER.length : index;
};
const mainTrackFirst = (kind: string) => (kind === 'main' ? 0 : 1);

/** 领域过滤的「全部」哨兵（默认值不是它——进场落在第一个领域） */
export const ALL_DOMAINS = '__all__';

/** 课程态徽章：词本身承载口径（不出现「链路」「编译」字样） */
export function statusBadge(course: LearnCourse): { label: string; tone: 'live' | 'signal' | 'mute' } {
  const status = course.derived.status;
  if (status === 'completed') return { label: '已结课', tone: 'live' };
  if (status === 'learning') return { label: `学习进度 ${course.derived.percent}%`, tone: 'signal' };
  return (course.unit_count ?? 0) === 0
    ? { label: '知识点未就绪', tone: 'mute' }
    : { label: '未开始', tone: 'signal' };
}

/** 课程行标题＝共享表正式名称（名称只在 qed_course，服务端投影补齐） */
export function courseDisplayName(course: LearnCourse): string {
  return course.name;
}

/** 教材卡列表：按 resources 声明序，忽略位分列；非教材整本退出 */
export function splitBooks(course: LearnCourse): { shown: CourseResource[]; dismissed: CourseResource[] } {
  const hidden = nonTextbookRefs(course);
  const books = course.resources.filter((resource) => resource.kind === 'book' && !hidden.has(resource.ref_id));
  return {
    shown: books.filter((resource) => !resource.dismissed),
    dismissed: books.filter((resource) => resource.dismissed),
  };
}

/** 整列提交 resources 时的忽略位翻转（其余元素原样保留，含非 book 素材） */
export function toggleDismissed(
  resources: CourseResource[],
  refId: string,
  dismissed: boolean,
): CourseResource[] {
  return resources.map((resource) => (
    resource.ref_id === refId ? { ...resource, dismissed } : resource
  ));
}

/**
 * 清单竖排顺序＝领域顺序 → stage 层级 → 主轨在前 → sort_order（与知识图谱同一套坐标，不重排）。
 * 取不到坐标的课程排在所属领域末尾，按课程名稳定序。
 */
export function shelfOrder(domains: StarMapDomain[], courses: LearnCourse[]): LearnCourse[] {
  const domainIndex = new Map(domains.map((domain, index) => [domain.domain_id, index]));
  const rank = new Map<string, number>();
  const flat = domains.flatMap((domain) => domain.tracks.flatMap((track) => track.courses.map(
    (course) => ({ domainId: domain.domain_id, kind: track.kind, courseId: course.course_id, stage: course.stage, sortOrder: course.sort_order }),
  )));
  flat
    .sort((a, b) => stageRank(a.stage) - stageRank(b.stage)
      || mainTrackFirst(a.kind) - mainTrackFirst(b.kind)
      || (a.sortOrder ?? Number.MAX_SAFE_INTEGER) - (b.sortOrder ?? Number.MAX_SAFE_INTEGER))
    .forEach((course, index) => rank.set(`${course.domainId}::${course.courseId}`, index));

  const keyOf = (course: LearnCourse) => {
    const domainId = course.domain_id;
    return {
      domain: domainIndex.get(domainId) ?? domainIndex.size,
      order: rank.get(`${domainId}::${course.learn_course_id}`) ?? Number.MAX_SAFE_INTEGER,
    };
  };
  return [...courses].sort((a, b) => {
    const left = keyOf(a);
    const right = keyOf(b);
    return left.domain - right.domain || left.order - right.order || a.name.localeCompare(b.name);
  });
}

export default function LearnShelf() {
  const navigate = useNavigate();
  const [courses, setCourses] = useState<LearnCourse[]>([]);
  const [domains, setDomains] = useState<StarMapDomain[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [domain, setDomain] = useState<string | null>(null);
  const [helpOpen, setHelpOpen] = useState(false);

  const activeDomain = domain ?? domains[0]?.domain_id ?? ALL_DOMAINS;

  /** 进场与「刷新」＝只读取清单（共享表最新）；知识图谱只贡献领域名与排序坐标，取不到不挡清单 */
  const reload = useCallback(async () => {
    setSyncing(true);
    setError(null);
    try {
      const courseList = await listLearnCourses();
      setCourses(courseList.courses);
    } catch (err) {
      setError(describeError(err));
    }
    try {
      setDomains((await getStarMap()).domains);
    } catch {
      // 排序坐标取不到：清单仍按课程名列，不挡可读教材
    } finally {
      setSyncing(false);
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const ordered = useMemo(() => shelfOrder(domains, courses), [domains, courses]);
  const visible = useMemo(
    () => (activeDomain === ALL_DOMAINS
      ? ordered
      : ordered.filter((course) => course.domain_id === activeDomain || !course.domain_id)),
    [ordered, activeDomain],
  );
  const bookProgress = (course: LearnCourse, refId: string): LearnBookProgress | undefined =>
    course.derived.books.find((book) => book.ref_id === refId);
  const openWorkbench = (course: LearnCourse, refId: string) => {
    navigate(`/learn/c/${course.learn_course_id}?book=${refId}`);
  };

  const dismiss = async (course: LearnCourse, refId: string, dismissed: boolean) => {
    try {
      const updated = await patchLearnCourse(
        course.learn_course_id,
        { resources: toggleDismissed(course.resources, refId, dismissed) },
      );
      setCourses((prev) => prev.map((item) => (
        item.learn_course_id === updated.learn_course_id ? updated : item
      )));
    } catch (err) {
      setError(describeError(err));
    }
  };

  const readyCount = useMemo(
    () => visible.reduce((sum, course) => sum + splitBooks(course).shown.filter((r) => (
      bookEnterable(bookProgress(course, r.ref_id)?.stage)
    )).length, 0),
    [visible],
  );

  return (
    <div className="qed-paper shelf">
      <QedHeader
        status={<>SHELF / <span className="qed-sq is-live" aria-hidden="true" /> {readyCount} READY</>}
        actions={
          <>
            <Button icon={<QuestionCircleOutlined />} onClick={() => setHelpOpen(true)}>使用手册</Button>
            <Button icon={<ReloadOutlined />} loading={syncing} onClick={() => void reload()}>刷新</Button>
            <Button icon={<LeftOutlined />} onClick={() => navigate('/')}>返回</Button>
          </>
        }
      />

      <main className="shelf-main">
        <div className="shelf-title-row">
          <h1 className="shelf-title">学习中心·书架清单</h1>
          <div className="shelf-domain">
            <span className="qed-mono">DOMAIN</span>
            <Select
              aria-label="领域"
              value={activeDomain}
              onChange={(value: string) => setDomain(value)}
              options={[
                ...domains.map((item) => ({ value: item.domain_id, label: item.name })),
                { value: ALL_DOMAINS, label: '全部领域' },
              ]}
            />
          </div>
        </div>
        <p className="shelf-hint">
          书架清单按领域列出您的课程与教材：整理好的可进入学习；还在整理的显示为灰卡，整理完成后可用。
        </p>

        {error && (
          <Alert
            className="shelf-alert"
            type="warning"
            showIcon
            message="清单暂时打不开"
            description="暂未能读取您的书架。其他界面不受影响，可稍后点「重试」。"
            action={<Button size="small" onClick={() => void reload()}>重试</Button>}
          />
        )}

        {loading && <div className="shelf-spin"><Spin /></div>}
        {!loading && !error && visible.length === 0 && (
          <div className="shelf-empty">
            {courses.length === 0
              ? '书架还是空的：教材准备好后点右上「刷新」就会自动列出来'
              : '该领域下还没有可读的教材'}
            {courses.length > 0 && (
              <Button onClick={() => setDomain(ALL_DOMAINS)}>看全部领域</Button>
            )}
          </div>
        )}

        <div className="shelf-courses">
          {!loading && visible.map((course) => {
            const badge = statusBadge(course);
            const { shown, dismissed } = splitBooks(course);
            return (
              <section key={course.learn_course_id} className="shelf-course">
                <div className="shelf-course-head">
                  <h2 className="shelf-course-name">{courseDisplayName(course)}</h2>
                  <span className={`shelf-badge is-${badge.tone}`}>
                    <span className="qed-sq" aria-hidden="true" />
                    {badge.label}
                  </span>
                </div>
                {shown.length === 0 ? (
                  <p className="shelf-course-empty">
                    该课程下的教材都已忽略，可在下方「已忽略」区按回来。
                  </p>
                ) : (
                  <div className="shelf-books">
                    {shown.map((resource) => {
                      const progress = bookProgress(course, resource.ref_id);
                      const enterable = bookEnterable(progress?.stage);
                      const percent = progress?.percent ?? 0;
                      return (
                        <article
                          key={resource.ref_id}
                          className={`shelf-book${enterable ? '' : ' is-grey'}`}
                          data-testid={`shelf-book-${resource.ref_id}`}
                          data-stage={progress?.stage ?? ''}
                        >
                          <div className="shelf-book-title">{resource.label}</div>
                          <div className="shelf-book-meta">
                            STAGE / {enterable ? 'READY' : String(progress?.stage ?? 'NONE').toUpperCase()}
                            <span className="shelf-book-pos">
                              {progress?.position_label ?? '未标面向对象'}
                            </span>
                          </div>
                          <Tooltip title={progress?.intro || '暂无简介'}>
                            <div className="shelf-book-desc">
                              {progress?.intro
                                ? `${progress.intro.slice(0, 60)}${progress.intro.length > 60 ? '…' : ''}`
                                : '暂无简介'}
                            </div>
                          </Tooltip>
                          {enterable && (
                            <div className="shelf-book-progress">
                              <span className="shelf-book-bar"><i style={{ width: `${percent}%` }} /></span>
                              <span className="shelf-book-count">{`${progress?.done ?? 0}/${progress?.total ?? 0} 条`}</span>
                            </div>
                          )}
                          <div className="shelf-book-actions">
                            <Button
                              size="small"
                              type="primary"
                              disabled={!enterable}
                              onClick={() => openWorkbench(course, resource.ref_id)}
                            >
                              进入学习
                            </Button>
                            <Button
                              size="small"
                              icon={<EyeInvisibleOutlined />}
                              onClick={() => void dismiss(course, resource.ref_id, true)}
                            >
                              忽略
                            </Button>
                          </div>
                          {!enterable && (
                            <div className="shelf-book-note">整理完成后可进入学习</div>
                          )}
                        </article>
                      );
                    })}
                  </div>
                )}
                {dismissed.length > 0 && (
                  <div className="shelf-dismissed">
                    <span className="qed-mono">已忽略：</span>
                    {dismissed.map((resource) => (
                      <Button
                        key={resource.ref_id}
                        size="small"
                        icon={<UndoOutlined />}
                        onClick={() => void dismiss(course, resource.ref_id, false)}
                      >
                        {resource.label}
                      </Button>
                    ))}
                  </div>
                )}
              </section>
            );
          })}
        </div>
        <div className="shelf-powered">POWERED BY QED-ENGINE</div>
      </main>

      <HelpModal open={helpOpen} onClose={() => setHelpOpen(false)} page="course" />
    </div>
  );
}
