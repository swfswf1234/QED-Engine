/**
 * 学习中心 · 课程学习单屏（`#/learn/c/:courseId`）
 * 设计关联：docs/design/frontend/learning-course-ui.md（形态口径以设计正本为准）
 * 口径正本：docs/plans/2026-12-04-req192-learning-center-four-screens-redesign.md
 * 版式（原型确认）：页头统一 + 四栏（章导轨 / 两级目录 / 正文 / 批注）
 * - 左＝章 → 知识点两级（节层不显形）：点知识点读那一条，点零知识点的章行走整章阅读；
 *   栏内只列名称与自己的「已学」标记，行左缘两档对齐
 * - 中＝选中那一条的连续正文流（无页码口径、无续取按钮，滚动即续）；标题之下只排书页内容
 * - 右＝批注四段闭集（本章总结／本章学习导读／知识点总结／记录）：只读段缺位整段不渲染
 * - 推进三枚固定在中栏底部居中（上一条／下一条／已掌握并下一条），不在正文滚动容器内
 * - 数据一律经 8900；服务离线时逐栏降级，不白屏
 */
import { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Drawer, Spin } from 'antd';
import { LeftOutlined, QuestionCircleOutlined, ReloadOutlined } from '@ant-design/icons';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import QedHeader from '../components/QedHeader';
import HelpModal from '../components/HelpModal';
import BlockList from '../components/parsing/BlockList';
import { blocksOf, imageSizeOf } from '../components/parsing/CompareView';
import { loadTypographyPrefs } from '../components/parsing/typography';
import { blockText } from '../components/parsing/blocks';
import ChapterNotePane from '../components/learning/ChapterNotePane';
import AnnotationPane from '../components/learning/AnnotationPane';
import AdvancePane from '../components/learning/AdvancePane';
import AnnotationForm from '../components/learning/AnnotationForm';
import type {
  LearnCourse, OutlineRow, PointChapter, PointUnit,
} from '../api/learn';
import { cutBody } from '../stores/kpReview';
import {
  POINT_KEY_PREFIX, flowPages, isCovered, pointsOfChapter, useLearnWorkbenchStore, withinBook,
} from '../stores/learnWorkbench';
import '../design/tokens.css';
import './workbench.css';

/** 滚动续取判定：距底不足这些像素就取下一批 */
const SCROLL_AHEAD_PX = 80;

/** 目录知识点行相对章行的缩进量（两档左缘的单一常量来源） */
export const OUTLINE_INDENT_PX = 14;

/** 目录行左缘基准（章行） */
const OUTLINE_EDGE_PX = 8;

/** 目录行的左对齐出口：缩进由左内边距表达，不靠外层容器 margin */
export function outlineRowStyle(level: 'chapter' | 'point'): React.CSSProperties {
  return {
    textAlign: 'left',
    justifyContent: 'flex-start',
    paddingLeft: OUTLINE_EDGE_PX + (level === 'point' ? OUTLINE_INDENT_PX : 0),
    fontWeight: level === 'chapter' ? 600 : undefined,
  };
}

/** 一栏的定宽／弹宽样式（梳理屏复用同一套栏宽口径） */
export const paneStyle = (width: number | string): React.CSSProperties => ({
  width,
  flex: typeof width === 'string' ? 1 : undefined,
  minWidth: typeof width === 'string' ? 560 : undefined,
  height: 'calc(100dvh - 60px)',
  overflowY: 'auto',
  padding: 12,
});

export type WorkbenchMode = 'three' | 'side' | 'single';

/** 版式断点：窄屏让目录／批注走侧滑，正文始终独占可用宽度 */
export function workbenchModeFor(width: number): WorkbenchMode {
  if (width >= 1400) return 'three';
  return width >= 1000 ? 'side' : 'single';
}

/** 页头标题＝课程正式名称（名称只在共享 `qed_course`，读不到课程行为空串） */
export function workbenchTitleOf(course: LearnCourse | null): string {
  return course?.name ?? '';
}

/** 左栏两级行：一章 + 章下已整理好的知识点 */
interface TreeChapter {
  kpId: string;
  name: string;
  unitId: string;
  points: PointUnit[];
}

/**
 * 章行优先取推进投影（服务端按目录深度 1 给出，带章级注解成品位）；
 * 学习课程没登记时回落目录行，保证章节名与整章阅读仍可读。
 * `bookId`＝当前这本：回落行也按归本位过滤，别本的章不进左栏。
 */
export function treeOf(
  chapters: readonly PointChapter[],
  outline: readonly OutlineRow[],
  units: readonly PointUnit[],
  bookId: string | null = null,
): TreeChapter[] {
  const rows = chapters.length > 0
    ? chapters.map((row) => ({ kpId: row.kp_id, name: row.name, unitId: row.unit_id }))
    : withinBook(
      outline.filter((row) => (row.depth ?? 1) === 1),
      bookId,
    ).map((row) => ({ kpId: row.kp_id, name: row.name, unitId: `${POINT_KEY_PREFIX}${row.kp_id}` }));
  return rows.map((row) => ({ ...row, points: pointsOfChapter(units, row.unitId) }));
}

/** 视口宽（断点函数的读数来源） */
export function useViewportWidth(): number {
  const [width, setWidth] = useState(() => window.innerWidth);
  useEffect(() => {
    const onResize = () => setWidth(window.innerWidth);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);
  return width;
}

interface PaneProps {
  inline: boolean;
  open: boolean;
  onClose: () => void;
  placement: 'left' | 'right';
  title: string;
  width: number | string;
  children: React.ReactNode;
}

/** 一栏的两种形态：宽屏＝页面内定宽栏，窄屏＝点标题栏按钮唤出的侧滑面板 */
export function Pane({
  inline, open, onClose, placement, title, width, children,
}: PaneProps) {
  if (inline) {
    return (
      <section className="wb-pane" style={paneStyle(width)} aria-label={title}>
        <div className="wb-pane-head">{title}</div>
        {children}
      </section>
    );
  }
  return (
    <Drawer
      open={open}
      onClose={onClose}
      placement={placement}
      title={title}
      width={Math.min(420, Math.max(300, window.innerWidth * 0.82))}
      styles={{ body: { padding: 12, overflowY: 'auto', background: '#f2f1ec' } }}
    >
      {children}
    </Drawer>
  );
}

export default function LearnWorkbench() {
  const { courseId = '' } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const learnCourse = useLearnWorkbenchStore((s) => s.learnCourse);
  const outline = useLearnWorkbenchStore((s) => s.outline);
  const bookId = useLearnWorkbenchStore((s) => s.bookId);
  const pointUnits = useLearnWorkbenchStore((s) => s.pointUnits);
  const chapters = useLearnWorkbenchStore((s) => s.chapters);
  const selected = useLearnWorkbenchStore((s) => s.selected);
  const selectedPoint = useLearnWorkbenchStore((s) => s.selectedPoint);
  const range = useLearnWorkbenchStore((s) => s.range);
  const loadedThrough = useLearnWorkbenchStore((s) => s.loadedThrough);
  const pages = useLearnWorkbenchStore((s) => s.pages);
  const selectedBlock = useLearnWorkbenchStore((s) => s.selectedBlock);
  const loading = useLearnWorkbenchStore((s) => s.loading);
  const error = useLearnWorkbenchStore((s) => s.error);
  const cut = useLearnWorkbenchStore((s) => s.cut);
  const tail = useLearnWorkbenchStore((s) => s.tail);
  const fetchCourse = useLearnWorkbenchStore((s) => s.fetchCourse);
  const refresh = useLearnWorkbenchStore((s) => s.refresh);
  const selectPoint = useLearnWorkbenchStore((s) => s.selectPoint);
  const selectChapter = useLearnWorkbenchStore((s) => s.selectChapter);
  const loadMorePages = useLearnWorkbenchStore((s) => s.loadMorePages);
  const selectBlock = useLearnWorkbenchStore((s) => s.selectBlock);

  // 阅读面只借解析面的字号/字体偏好：页眉页脚与页码恒不渲染
  const typography = useMemo(() => ({ ...loadTypographyPrefs(), showFurniture: false }), []);
  const [helpOpen, setHelpOpen] = useState(false);
  const [outlineOpen, setOutlineOpen] = useState(false);
  const [annotationOpen, setAnnotationOpen] = useState(false);
  const mode = workbenchModeFor(useViewportWidth());
  const inlineOutline = mode !== 'single';
  const inlineAnnotation = mode === 'three';

  useEffect(() => {
    // ?book= 由书架的教材卡带入：进场直接落在那一本，无参则取首本可读
    if (courseId) void fetchCourse(courseId, searchParams.get('book') ?? undefined);
  }, [courseId, searchParams, fetchCourse]);

  const title = workbenchTitleOf(learnCourse) || courseId;
  const tree = useMemo(
    () => treeOf(chapters, outline, pointUnits, bookId),
    [chapters, outline, pointUnits, bookId],
  );

  const pageNumbers = useMemo(
    () => Object.keys(pages).map(Number).sort((a, b) => a - b),
    [pages],
  );

  /** 跨页缝合后的逐页渲染单元（页只作归属，不作界面上的口径）；起止两刀按选中那条的块序切 */
  const flowByPage = useMemo(() => {
    const parsed = pageNumbers
      .map((pageNo) => ({ pageNo, entry: pages[pageNo] }))
      .filter((item) => item.entry?.parsed && item.entry.data)
      .map((item) => ({
        page: item.pageNo,
        blocks: cutBody(blocksOf(item.entry?.data ?? null), item.pageNo, cut, tail),
      }));
    return new Map(flowPages(parsed).map((group) => [group.page, group.blocks]));
  }, [pages, pageNumbers, cut, tail]);

  /** 页图像素尺寸：图块按 bbox 占页宽比例出图，不铺满栏宽 */
  const pageSizeByPage = useMemo(() => {
    const out = new Map<number, { w: number; h: number }>();
    for (const pageNo of pageNumbers) {
      const size = imageSizeOf(pages[pageNo]?.data ?? null);
      if (size) out.set(pageNo, size);
    }
    return out;
  }, [pages, pageNumbers]);

  const bodyLabel = selected?.kind === 'chapter'
    ? tree.find((row) => row.kpId === selected.kpId)?.name ?? ''
    : selectedPoint?.title ?? '';

  const onBodyScroll = (event: React.UIEvent<HTMLDivElement>) => {
    const el = event.currentTarget;
    if (!range || loadedThrough >= range.end) return;
    if (el.scrollHeight - el.clientHeight - el.scrollTop < SCROLL_AHEAD_PX) void loadMorePages();
  };

  return (
    <div className="qed-paper wb">
      <QedHeader
        status="READ / UNIT 01"
        actions={
          <>
            <Button icon={<QuestionCircleOutlined />} onClick={() => setHelpOpen(true)}>使用手册</Button>
            <Button icon={<ReloadOutlined />} loading={loading} onClick={() => void refresh()}>刷新</Button>
            <Button icon={<LeftOutlined />} onClick={() => navigate('/')}>返回</Button>
          </>
        }
      />

      <main className="wb-main">
        <div className="wb-head" data-testid="workbench-heading">
          <h1 className="wb-title"><span data-testid="workbench-title">{title}</span></h1>
          <Button icon={<LeftOutlined />} onClick={() => navigate('/learn')}>返回书架</Button>
        </div>

        {(!inlineOutline || !inlineAnnotation) && (
          <div className="wb-drawer-bar">
            {!inlineOutline && <Button size="small" onClick={() => setOutlineOpen(true)}>打开目录</Button>}
            {!inlineAnnotation && <Button size="small" onClick={() => setAnnotationOpen(true)}>打开批注</Button>}
          </div>
        )}

        {error && (
          <Alert
            className="wb-alert"
            type="warning"
            showIcon
            message="工作台数据不可达"
            description="暂未能读到本课的学习数据。其他界面不受影响，稍后点右上「刷新」即可。"
          />
        )}

        <div className="wb-grid">
          <Pane
            inline={inlineOutline}
            open={outlineOpen}
            onClose={() => setOutlineOpen(false)}
            placement="left"
            title="TOC / 2 LEVEL"
            width={300}
          >
            <div data-testid="outline-tree" className="wb-toc">
              {loading && <Spin size="small" />}
              {tree.map((chapter) => (
                <div key={chapter.kpId} className="wb-toc-group">
                  <button
                    type="button"
                    className={`wb-toc-row is-chapter${selected?.kind === 'chapter' && selected.kpId === chapter.kpId ? ' is-on' : ''}`}
                    data-outline-name={chapter.name}
                    data-outline-level="chapter"
                    style={outlineRowStyle('chapter')}
                    onClick={() => {
                      void selectChapter(chapter.kpId);
                      if (!inlineOutline) setOutlineOpen(false);
                    }}
                  >
                    <span className="wb-toc-mk" aria-hidden="true">◆</span>
                    <span className="wb-toc-name">{chapter.name}</span>
                  </button>
                  {chapter.points.map((point) => (
                    <button
                      key={point.unit_id}
                      type="button"
                      className={`wb-toc-row is-point${selected?.kind === 'point' && selected.kpId === point.kp_id ? ' is-on' : ''}`}
                      data-outline-name={point.title}
                      data-outline-level="point"
                      style={outlineRowStyle('point')}
                      onClick={() => {
                        void selectPoint(point.kp_id);
                        if (!inlineOutline) setOutlineOpen(false);
                      }}
                    >
                      <span className={`wb-toc-mk${isCovered(point) ? ' is-done' : ''}`} aria-hidden="true">
                        {isCovered(point) ? '✓' : '○'}
                      </span>
                      <span className="wb-toc-name">{point.title}</span>
                      {isCovered(point) && <span className="wb-toc-done">已学</span>}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </Pane>

          <article className="wb-body" data-testid="body-pane">
            <div className="wb-body-top">
              <span className="wb-body-title" data-testid="body-title">{bodyLabel}</span>
              <span className="qed-tag wb-body-tag">READING / NO PAGE NO.</span>
            </div>
            <div className="wb-body-scroll" data-testid="body-scroll" onScroll={onBodyScroll}>
              {pageNumbers.map((pageNo) => {
                const entry = pages[pageNo];
                if (!entry) return null;
                if (entry.loading) return <Spin key={pageNo} size="small" />;
                if (!entry.parsed) {
                  return (
                    <p key={pageNo} className="wb-body-pending">
                      {`第 ${pageNo} 页：正文还没准备好`}
                    </p>
                  );
                }
                const blocks = flowByPage.get(pageNo);
                if (!blocks || blocks.length === 0) return null;
                return (
                  <BlockList
                    key={pageNo}
                    bookId={bookId ?? ''}
                    pageNo={pageNo}
                    blocks={blocks}
                    edits={{}}
                    renderMode="layout"
                    imageSize={pageSizeByPage.get(pageNo) ?? null}
                    pageImageUrl={entry.data?.image_url ?? null}
                    typography={typography}
                    selectedIndex={selectedBlock?.page === pageNo ? selectedBlock.index : -1}
                    editMode={false}
                    onSelect={(index) => selectBlock(index < 0 ? null : {
                      page: pageNo,
                      index,
                      snippet: blockText(blocks[index] ?? { type: 'paragraph', bbox: [0, 0, 0, 0] }),
                    })}
                    onSubmit={async () => false}
                  />
                );
              })}
            </div>
            <div className="wb-advance" data-testid="body-advance">
              <AdvancePane />
            </div>
          </article>

          <Pane
            inline={inlineAnnotation}
            open={annotationOpen}
            onClose={() => setAnnotationOpen(false)}
            placement="right"
            title="ANNOTATION / ≤4"
            width={340}
          >
            <div data-testid="annotation-pane" className="wb-note">
              <ChapterNotePane />
              <AnnotationPane />
              <AnnotationForm />
            </div>
          </Pane>
        </div>
      </main>

      <HelpModal open={helpOpen} onClose={() => setHelpOpen(false)} page="course" />
    </div>
  );
}
