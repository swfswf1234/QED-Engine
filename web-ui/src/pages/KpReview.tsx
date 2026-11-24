/**
 * 知识点梳理屏（`#/admin/kp-review`，REQ-141 批次 F・第三令形态）
 * 设计关联：docs/design/frontend/kp-review-ui.md、docs/plans/2026-10-24-kp-review-screen-and-kp-passthrough.md
 * - **唯一事实源＝`af_kp` 工作区读腿**（`GET /books/{book_id}/kp`）：目录、点列表、在飞批次号都从这一条来，
 *   根侧 §⑥ 的 `/learn/*` 与 `/llm/*` 在本屏零出现（改判②换源）。写腿＝`PATCH /kp/nodes/{node_id}`
 *   （`summary`，W9 起同一条腿的 `anchors` 键供人工补锚）＋`POST …/confirm`（W8 确认／撤回）＋
 *   `POST …/summary`（单点重生成）＋`POST /kp-jobs`（批次）；实际写库的点击一律须人工发令
 * - **三行**＝① 只有标题 ② 选书行（领域→课程→教材三框，教材只列入选项＝解析已完成）③ 总体按钮行
 *   （一键解析／重新解析＋知识点合并梳理＋本课程梳理完成教材读数＋刷新；教材选框按书级四态**只上色**，无文字词条）
 *   两行都是块级行（antd `Space` 默认 `inline-flex` 会并行进同一行，故显式 `display: flex`）
 * - **第三行两枚解析钮（第三令第①部分・W9，2026-10-27 第四令改判＝同屏并列、恒只一枚点亮）**：
 *   点亮律单点在 `parseLitOf`（目录零行→亮「一键解析」；非空→亮「重新解析」；无教材→都不亮），
 *   代价如实登记＝目录非空时整本重跑在本屏点不动。「一键解析」＝整本（`page_start`／`page_end` 都不发，
 *   交 8902 取整册缺省，且不带走备注）；「重新解析」按下**才出弹窗**，区间＝弹窗内**现选**的那枚目录行
 *   （屏上选中行不算、弹窗不给整本退路），备注＝人工评审意见只在弹窗里（由 8902 注入该轮两阶段 prompt 并随批次流水存档）。
 *   提交后**只出一句弹窗**（第七令・W16＝受理／拒绝／收口／失败各一句，屏侧不常驻批次号与五格计数），
 *   在飞期间第三行下方只剩一句灰字「目录解析进行中」；在飞判据只认工作区的 `draft` 行，两枚钮都不许再叠批
 * - **三栏＝左「目录」／中「知识展示」／右「知识点详情」**（v5 形态＝antd Splitter 边栏，非抽屉／侧滑）：
 *   目录可拖宽但上限＝容器一半且不给折叠＝常驻；详情栏的收起／展开走分隔条上的箭头；
 *   左栏目录在**非编辑模式下不渲染任何编辑控件**（纯净目录），目录行只由缩进＋名称＋选中左边线承载；
 *   屏上名称走版式面同一枚清洗 `tocEntriesFromLine`（丙案・先展示净，写库另发令），编辑态才回到库里原样名
 * - 中栏未选中目录行时默认显示**第 1 页**（封面／书名页）；点目录行即跳该节页区间（行区间＝锚页最小／最大）；
 *   中栏只消费 `BlockList` 的版式分支（T2 已裁甲・共用同一渲染腿），本屏不自造段落流、不改版式判定
 * - **右栏＝三型详情面**（`KA-44` 四值类型，W27）：章节＝名称／「章节」标注／总结（可编辑＋「生成本章总结」
 *   ＋保存结果）／导读（只读＋「生成本章学习导读」）；知识点＝名称／标注／所属章（只读）／章的导读（只读）／
 *   本点总结（可编辑）＋「重新生成总结」；习题与「其他」＝只名称与类型标注，页脚三钮（上一个／保存结果／下一个）不可用。
 *   三段成品的生成入口全在梳理屏（2026-11-05 用户令），学习面只展示。
 *   上一个／下一个只走**同级行页序**，并与目录点击共用 `selectNode` 一枚游标——目录选中线、
 *   正文页区间、详情同点移动（2026-11-06 用户裁决：按钮统一留详情页脚，联动由动作源给出）；
 *   「本章知识点」列表与两枚「一键」钮已按令撤出（生成归内容解析批次与单点重生成）
 * - **文字取舍**＝界面只出一句最短的「发生了什么」（错误、可见拒绝、空态原因）；「怎么做／属哪批次／哪条端点在册」不进界面，
 *   也不用 Tooltip 承载
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react';
import {
  Alert, Button, Card, Checkbox, Input, InputNumber, Modal, Radio, Select, Space, Splitter, Tag, Typography,
} from 'antd';
import { ArrowDownOutlined, ArrowUpOutlined, DeleteOutlined, PlusOutlined, ReloadOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { useSearchParams } from 'react-router-dom';
import BlockList from '../components/parsing/BlockList';
import MarkdownView from '../components/MarkdownView';
import { blocksOf, imageSizeOf } from '../components/parsing/CompareView';
import { renderInlineMath } from '../components/parsing/blocks';
import { DEFAULT_TYPOGRAPHY, tocEntriesFromLine } from '../components/parsing/typography';
import KpTreeGraph from '../components/KpTreeGraph';
import { kpTreeLayout } from '../components/kpTreeLayout';
import {
  EXERCISE_SOLUTION_KIND_LABEL, EXERCISE_VERIFY_COLOR, EXERCISE_VERIFY_LABEL,
  KP_JOB_MAX_POLLS, KP_JOB_STOP_MESSAGE,
  KP_REVIEW_NOTE_MAX_LEN, KP_REVISION_NOTE_DEFAULT, MERGE_MIN_DONE_BOOKS, bookLabelOf, bodyCutOf, bodyTailOf, booksOf,
  chapterRowOf, cutBody, exerciseDisplayNumbers, exercisePackSections, exercisePendingItems, exerciseSolutionKindOf, exerciseVerifyOf, keysUnderNode,
  pageOrderedDraft, pageOrderedTree, parseLitOf, stageOfBook, textbooksOf, undeclaredKindCount, useKpReviewStore,
} from '../stores/kpReview';
import type { BookStage, DraftNode, ExerciseSelectPreset, ExerciseSelectScope } from '../stores/kpReview';
import type { KpExerciseItem, KpReadNodeType } from '../api/kp';
import {
  applyCourseMerge, getCourseKnowledge, getCourseMerge, getExerciseSyncStatus,
  setCourseMergeStandard, syncCourseExercises, syncPendingExercises,
  type ExerciseSyncBookResult, type ExerciseSyncStatus, type KnowledgePoint,
  type MergeApplyResponse, type MergeOverview,
} from '../api/learn';
import { PAGE_BATCH, POINT_KEY_PREFIX, flowPages } from '../stores/learnWorkbench';
import { outlineRowStyle } from './LearnWorkbench';

const { Text, Title } = Typography;

/** 四值类型的中文标注（`KA-44` 读键 `node_type`；屏侧只呈现） */
const NODE_TYPE_LABEL: Record<KpReadNodeType, string> = {
  chapter: '章节',
  point: '知识点',
  exercise: '习题',
  other: '其他',
};

/** 详情栏快捷勾选＋正文筛选（2026-11-18 用户令）：全部＋四种审核读数；成功组即 `ok` 确认 */
const EXERCISE_QUICK_SELECT: Array<{ preset: ExerciseSelectPreset; label: string }> = [
  { preset: 'all', label: '全部' },
  { preset: 'ok', label: '成功' },
  { preset: 'suspect', label: EXERCISE_VERIFY_LABEL.suspect },
  { preset: 'reject', label: EXERCISE_VERIFY_LABEL.reject },
  { preset: 'failed', label: EXERCISE_VERIFY_LABEL.failed },
];

/** 快捷勾选的范围选项（2026-11-24 用户令）：本章默认、全本全局 */
const EXERCISE_SCOPE_OPTIONS: Array<{ value: ExerciseSelectScope; label: string }> = [
  { value: 'chapter', label: '本章' },
  { value: 'book', label: '全本' },
];

/** 梳理屏自带的版式默认（W24／T15 甲）：不读解析屏的 `qed.parsing.typography`，眉脚页数默认隐藏 */
const BODY_TYPOGRAPHY = { ...DEFAULT_TYPOGRAPHY, showFurniture: false };

/**
 * 书级四态色（用户 2026-11-06 裁：状态只按颜色承载，屏上不出现文字词条；2026-11-10 令加中间态）：
 * 未开始＝不描边不着色；梳理中＝金；机器梳理完成＝浅绿；人工确认完成＝深绿。
 * 四态判据的唯一出处是 `stores/kpReview.stageOfBook`。
 */
const BOOK_STAGE_COLOR: Record<BookStage, string | null> = {
  none: null,
  curating: '#faad14',
  machine: '#73d13d',
  done: '#52c41a',
};

/** 合并回执一句话：只讲用户看得懂的动作与写前快照，端点、批次号与模型编号都不进界面 */
function mergeReceiptText(body: MergeApplyResponse): string {
  const chapter = body.result.chapters;
  const point = body.result.points;
  const head = body.proposal.llm_called ? '已合并' : '没有新候选，未调用模型';
  return `${head}：章 新增 ${chapter.added}／修改 ${chapter.modified}／并入 ${chapter.merged}，`
    + `知识点 新增 ${point.added}／修改 ${point.modified}／并入 ${point.merged}；`
    + `写前快照 ${body.snapshot.rows} 行已存`;
}

/** 本轮人工要求的字数上限（与服务端 `MergeApplyBody.requirement` 同值；超长请求侧 422） */
const MERGE_REQUIREMENT_MAX_LEN = 800;

/**
 * 合并弹窗的主框（REQ-166）：白底＋蓝框，图上大小取默认（虚框宽＝主框实测宽，纵向由框内滚动承担）。
 * `clamp` 让 1600／1200／860 三档都留出上下控件的位置，不把弹窗顶出视口。
 */
const MERGE_PANEL_STYLE: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  height: 'clamp(360px, 56vh, 760px)',
  background: '#ffffff',
  border: '1px solid #1677ff',
  borderRadius: 10,
  boxShadow: 'inset 0 0 0 3px rgba(22, 119, 255, 0.06)',
  padding: 12,
  overflow: 'auto',
};

/**
 * 三栏宽度口径（批次 F v5・antd Splitter，用户 2026-10-25 裁「甲・改用 antd Splitter」）：
 * 目录 defaultSize 340／min 200／max 50%（承 v4 裁「可以拉伸，但不能拉到半屏后」）；
 * 正文 420／min 240，详情 360／min 260 且可折叠，折叠箭头常显在分隔条上（承 v4「详情可收起」，形态换成边栏条）。
 * 三档都给 defaultSize＝容器不够宽时 antd 按 340｜420｜360 的比例整体缩；只给两侧会在窄视口把正文挤成 111px 缝（真机 1050 实测）。
 */
const OUTLINE_DEFAULT_PX = 340;
const OUTLINE_MIN_PX = 200;
const BODY_DEFAULT_PX = 420;
const BODY_MIN_PX = 240;
const DETAIL_DEFAULT_PX = 360;
const DETAIL_MIN_PX = 260;
const PANE_HEIGHT = '100%';

/**
 * 面板内的卡片：宽度与高度都交给 Splitter 面板（面板吃满本页内容区），卡片只留内部滚动。
 * 不能沿用 LearnWorkbench 的 `100dvh - 56px`：本页顶栏之下还有标题/选书/按钮三行（116px），
 * 自算视口高会把三栏底边顶出视口、详情页脚落到折叠线外（2026-11-06 版式复核）。
 */
const paneInPanelStyle: CSSProperties = { height: PANE_HEIGHT, overflowY: 'auto', padding: 12 };

/** 挂父候选＝除自己与自己的后代（防成环）；三级不预先藏掉，交校验 visibly 拒绝 */
function parentOptionsOf(nodes: readonly DraftNode[], key: string) {
  const descendants = new Set<string>();
  const walk = (parent: string) => {
    nodes.forEach((node) => {
      if (node.parentKey === parent && !descendants.has(node.key)) {
        descendants.add(node.key);
        walk(node.key);
      }
    });
  };
  walk(key);
  return nodes
    .filter((node) => node.key !== key && !descendants.has(node.key))
    .map((node) => ({ value: node.key, label: node.name }));
}

/** 编辑态里选中行的编辑器（T1 暂定甲＝改名＋补起止页＋改挂父＋上下移＋新增子节＋删除，一次一条） */
function RowEditor({ node }: { node: DraftNode }) {
  const draft = useKpReviewStore((s) => s.draft);
  const renameDraft = useKpReviewStore((s) => s.renameDraft);
  const setDraftRange = useKpReviewStore((s) => s.setDraftRange);
  const setDraftParent = useKpReviewStore((s) => s.setDraftParent);
  const moveDraft = useKpReviewStore((s) => s.moveDraft);
  const addDraft = useKpReviewStore((s) => s.addDraft);
  const removeDraft = useKpReviewStore((s) => s.removeDraft);
  const selectNode = useKpReviewStore((s) => s.selectNode);

  const [name, setName] = useState(node.name);
  const [start, setStart] = useState<number | null>(node.pageStart);
  const [end, setEnd] = useState<number | null>(node.pageEnd);

  useEffect(() => {
    setName(node.name);
    setStart(node.pageStart);
    setEnd(node.pageEnd);
  }, [node.name, node.pageStart, node.pageEnd]);

  const commitName = () => {
    if (name === node.name) return;
    if (!renameDraft(node.key, name)) setName(node.name);
  };

  const commitRange = () => {
    const nextStart = Number.isInteger(start) ? (start as number) : 0;
    const nextEnd = Number.isInteger(end) ? (end as number) : 0;
    if (nextStart === node.pageStart && nextEnd === node.pageEnd) return;
    if (!setDraftRange(node.key, nextStart, nextEnd)) {
      setStart(node.pageStart);
      setEnd(node.pageEnd);
    }
  };

  const addChild = () => {
    const key = addDraft(node.key);
    void selectNode(key);
  };

  return (
    <div
      data-testid={`editor-${node.key}`}
      onClick={(event) => event.stopPropagation()}
      style={{ display: 'flex', flexDirection: 'column', gap: 6, padding: '6px 8px', background: '#fafafa' }}
    >
      <Space.Compact block>
        <Input
          size="small"
          data-testid="editor-name"
          aria-label="目录名"
          value={name}
          onChange={(event) => setName(event.target.value)}
          onBlur={commitName}
          onPressEnter={commitName}
        />
        <InputNumber
          size="small"
          data-testid="editor-start"
          aria-label="起始页"
          min={1}
          controls={false}
          style={{ width: 64 }}
          value={start}
          onChange={(value) => setStart(value === null ? null : Number(value))}
          onBlur={commitRange}
        />
        <InputNumber
          size="small"
          data-testid="editor-end"
          aria-label="结束页"
          min={1}
          controls={false}
          style={{ width: 64 }}
          value={end}
          onChange={(value) => setEnd(value === null ? null : Number(value))}
          onBlur={commitRange}
        />
      </Space.Compact>
      <Space size={6} wrap>
        <Select
          size="small"
          data-testid="editor-parent"
          aria-label="改挂父级"
          style={{ width: 150 }}
          value={node.parentKey ?? ''}
          onChange={(value: string) => setDraftParent(node.key, value || null)}
          options={[{ value: '', label: '（作为章・无父级）' }, ...parentOptionsOf(draft, node.key)]}
        />
        <Button size="small" data-testid="editor-up" icon={<ArrowUpOutlined />} onClick={() => moveDraft(node.key, -1)}>上移</Button>
        <Button size="small" data-testid="editor-down" icon={<ArrowDownOutlined />} onClick={() => moveDraft(node.key, 1)}>下移</Button>
        <Button size="small" data-testid="editor-add-child" icon={<PlusOutlined />} onClick={addChild}>＋子节</Button>
        <Button size="small" data-testid="editor-remove" danger icon={<DeleteOutlined />} onClick={() => removeDraft(node.key)}>删除</Button>
      </Space>
    </div>
  );
}

/**
 * 屏上目录行的名称清洗（丙案・先展示净，写库另发令）：与版式面共用 `tocEntriesFromLine` 一枚判据，
 * 把库里目录行的引导点与残留页码剥掉；一条库行拆出几条就铺几行，选中与页区间仍归同一条库行。
 * 拆空时（名称只剩点线）交回原样，保证行仍可点、仍可进编辑态改写。
 */
function outlineDisplayTitles(name: string): string[] {
  const titles = tocEntriesFromLine(name).map((entry) => entry.title);
  return titles.length > 0 ? titles : [name];
}

/**
 * 左栏＝目录（非编辑模式＝纯净目录；行＝缩进＋名称）。
 * 「解析目录」只在目录零行时出（2026-11-06 用户令）：目录生成后这枚撤下，重跑只走第三行
 * 「重新解析目录」——两枚不同时在场，避免同一件事两个入口。
 * 习题面左栏是纯目录（一层章），零标题零空态零按钮：两枚目录操作都在右栏（REQ-169）。
 */
function OutlinePane() {
  const draft = useKpReviewStore((s) => s.draft);
  const bookId = useKpReviewStore((s) => s.bookId);
  const bookKind = useKpReviewStore((s) => s.bookKind);
  const selectedKey = useKpReviewStore((s) => s.selectedKey);
  const outlineEmpty = useKpReviewStore((s) => s.outlineEmpty);
  const draftError = useKpReviewStore((s) => s.draftError);
  const editMode = useKpReviewStore((s) => s.editMode);
  const exercise = useKpReviewStore((s) => s.exercise);
  const pendingView = useKpReviewStore((s) => s.exercisePendingView);
  const addDraft = useKpReviewStore((s) => s.addDraft);
  const selectNode = useKpReviewStore((s) => s.selectNode);
  const selectPending = useKpReviewStore((s) => s.selectExercisePending);
  const submitParseAll = useKpReviewStore((s) => s.submitParseAll);

  // 第八令 W17＝整本解析那枚从第三行挪到目录下方常驻；点亮律仍走 `parseLitOf` 那一句判据
  const lit = parseLitOf(bookId, outlineEmpty);
  // 待梳理＝一层章投影后挂不上章的题行（2026-11-17 用户令：单个标题、无子标题）
  const pendingItems = useMemo(
    () => (bookKind === 'exercise' ? exercisePendingItems(draft, exercise) : []),
    [bookKind, draft, exercise],
  );

  const addRoot = () => {
    const key = addDraft(null);
    void selectNode(key);
  };

  return (
    <div data-testid="outline-pane">
      {bookKind !== 'exercise' && (
        <Space size={6} style={{ marginBottom: 8 }}>
          <Text strong style={{ fontSize: 13 }}>目录</Text>
          {editMode && (
            <Button size="small" data-testid="footer-add-root" icon={<PlusOutlined />} onClick={addRoot}>＋新章</Button>
          )}
        </Space>
      )}
      {draftError && <Alert data-testid="draft-error" type="error" showIcon style={{ marginBottom: 8 }} message={draftError} />}
      {bookKind !== 'exercise' && outlineEmpty && draft.length === 0 && (
        <div data-testid="outline-empty">
          <Text type="secondary" style={{ fontSize: 12 }}>这本书还没有目录行</Text>
        </div>
      )}
      {(editMode ? draft : pageOrderedTree(draft)).map((node) => {
        // 非编辑态＝屏上净名（清洗只在展示腿）；编辑态回到库里原样名，交人改写
        const titles = editMode ? [node.name] : outlineDisplayTitles(node.name);
        return (
          <div
            key={node.key}
            data-testid={`outline-row-${node.key}`}
            data-key={node.key}
            data-depth={node.depth}
            onClick={() => {
              if (node.key !== selectedKey) void selectNode(node.key);
            }}
            style={{
              cursor: 'pointer',
              marginBottom: 4,
              borderLeft: node.key === selectedKey ? '2px solid #1677ff' : '2px solid transparent',
            }}
          >
            <span data-testid={`outline-name-${node.key}`} style={outlineRowStyle(node.depth === 1 ? 'chapter' : 'point')}>
              {titles.map((title, i) => (
                <span key={i} data-outline-entry style={{ display: 'block' }}>
                  <Text strong={node.depth === 1} style={{ fontSize: 13 }}>
                    <span dangerouslySetInnerHTML={{ __html: renderInlineMath(title) }} />
                  </Text>
                  {bookKind !== 'exercise' && node.confirmed === 1 && i === titles.length - 1 && (
                    <Tag color="success" data-testid={`outline-confirmed-${node.key}`} style={{ marginLeft: 6 }}>
                      已确认
                    </Tag>
                  )}
                </span>
              ))}
            </span>
            {editMode && node.key === selectedKey && <RowEditor node={node} />}
          </div>
        );
      })}
      {bookKind === 'exercise' && pendingItems.length > 0 && (
        <div
          data-testid="exercise-pending"
          data-active={pendingView}
          onClick={() => selectPending()}
          style={{
            cursor: 'pointer',
            marginTop: 10,
            paddingLeft: 4,
            borderLeft: pendingView ? '2px solid #1677ff' : '2px solid transparent',
          }}
        >
          <Text strong style={{ fontSize: 13 }}>待梳理</Text>
          <Text type="secondary" style={{ fontSize: 12, marginLeft: 6 }}>{pendingItems.length}</Text>
        </div>
      )}
      {bookKind !== 'exercise' && outlineEmpty && (
        <div style={{ marginTop: 8 }}>
          <Button
            size="small"
            type={lit.all ? 'primary' : 'default'}
            disabled={!lit.all}
            data-testid="parse-outline"
            data-lit={lit.all}
            onClick={() => void submitParseAll()}
          >
            解析目录
          </Button>
        </div>
      )}
    </div>
  );
}

/** 中栏＝知识展示行（未选中目录行＝第 1 页封面；选中＝该节连续正文流） */
function BodyPane() {
  const domains = useKpReviewStore((s) => s.domains);
  const bookId = useKpReviewStore((s) => s.bookId);
  const draft = useKpReviewStore((s) => s.draft);
  const selectedKey = useKpReviewStore((s) => s.selectedKey);
  const range = useKpReviewStore((s) => s.range);
  const pages = useKpReviewStore((s) => s.pages);
  const loadedThrough = useKpReviewStore((s) => s.loadedThrough);
  const sectionStats = useKpReviewStore((s) => s.sectionStats);
  const loadMorePages = useKpReviewStore((s) => s.loadMorePages);
  const [selectedBlock, setSelectedBlock] = useState<{ page: number; index: number } | null>(null);

  const pageNumbers = useMemo(() => Object.keys(pages).map(Number).sort((a, b) => a - b), [pages]);

  const selected = draft.find((node) => node.key === selectedKey);
  const cut = useMemo(() => bodyCutOf(selected), [selected]);
  const tail = useMemo(() => bodyTailOf(selected), [selected]);
  const bookLabel = bookLabelOf(domains, bookId);
  const selectedTitle = selected ? outlineDisplayTitles(selected.name)[0] : null;
  const title = selectedTitle !== null
    ? (bookLabel ? `${bookLabel}・${selectedTitle}` : selectedTitle)
    : (bookId
      ? (bookLabel ? `${bookLabel}・第 1 页（封面）` : '知识展示・第 1 页（封面）')
      : '知识展示');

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

  /** 页图像素尺寸（数据根 `image_size`）：图块按 bbox 占页宽比例出图，不铺满栏宽 */
  const pageSizeByPage = useMemo(() => {
    const out = new Map<number, { w: number; h: number }>();
    for (const pageNo of pageNumbers) {
      const size = imageSizeOf(pages[pageNo]?.data ?? null);
      if (size) out.set(pageNo, size);
    }
    return out;
  }, [pages, pageNumbers]);

  const done = !!range && loadedThrough >= range.end;

  return (
    <Card
      size="small"
      data-testid="body-pane"
      style={{ ...paneInPanelStyle, minWidth: 0 }}
      title={(
        <span data-testid="body-title">{title}</span>
      )}
    >
      <div data-testid="section-stats" style={{ fontSize: 12, color: '#666', marginBottom: 8 }}>
        {sectionStats.pages} 页 · {sectionStats.blocks} 块 · {sectionStats.chars} 字
      </div>
      {!bookId && (
        <div data-testid="body-no-book">
          <Text type="secondary" style={{ fontSize: 12 }}>没有可选教材，取不到正文</Text>
        </div>
      )}
      {selected && !range && (
        <div data-testid="body-no-range">
          <Text type="secondary" style={{ fontSize: 12 }}>这一节还没有页区间，取不到正文</Text>
        </div>
      )}
      {pageNumbers.map((pageNo) => {
        const entry = pages[pageNo];
        if (!entry) return null;
        if (entry.loading) return <Text key={pageNo} type="secondary" style={{ fontSize: 12 }}>第 {pageNo} 页取字中…</Text>;
        if (!entry.parsed) {
          return (
            <Text key={pageNo} type="secondary" style={{ display: 'block', fontSize: 12 }}>
              {`第 ${pageNo} 页：${entry.error ?? '正文还没准备好'}`}
            </Text>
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
            typography={BODY_TYPOGRAPHY}
            selectedIndex={selectedBlock?.page === pageNo ? selectedBlock.index : -1}
            editMode={false}
            onSelect={(index) => setSelectedBlock(index < 0 ? null : { page: pageNo, index })}
            onSubmit={async () => false}
          />
        );
      })}
      {range && (
        <div style={{ marginTop: 10 }}>
          <Button
            size="small"
            data-testid="load-more"
            disabled={done}
            onClick={() => void loadMorePages()}
          >
            {done ? '本节点已取完' : `续取下一批（${PAGE_BATCH} 页／批）`}
          </Button>
        </div>
      )}
    </Card>
  );
}

/**
 * 右栏＝知识点详情，按行类型三形（W27）：章节＝总结可改＋「生成本章总结」＋导读只读＋「生成本章学习导读」；
 * 知识点＝所属章的总结与导读只读＋本点总结可改＋「重新生成总结」；习题／其他＝只名称与类型标注，
 * 不参与梳理（零总结框、零导读、零重生成、零确认位），但页脚两钮照常可点——按书序翻过前言／符号表／习题页
 * 是阅读动作，不是梳理动作（2026-11-06 用户令）。
 * 三段成品的生成入口全在本面（2026-11-05 用户令），学习面只展示。
 * 2026-11-05 用户令改判：总结与导读先行；人工作业只在末尾一行——「保存并确认」＝存总结＋置确认，
 * 已确认后同一钮变「保存修改」；「撤销确认」同条腿反向。所属页（PDF 页序）整条撤出（可跨多页、也可能
 * 几个知识点一页），手工修锚不再保留，修锚只走重新解析。上一个／下一个只走同级行页序，
 * 且经 `selectNode` 同点移动目录选中线与正文。
 */
function DetailPane() {
  const detail = useKpReviewStore((s) => s.detail);
  const narrative = useKpReviewStore((s) => s.detailNarrative);
  const saving = useKpReviewStore((s) => s.detailSaving);
  const confirming = useKpReviewStore((s) => s.detailConfirming);
  const detailError = useKpReviewStore((s) => s.detailError);
  const detailGenerating = useKpReviewStore((s) => s.detailGenerating);
  const draft = useKpReviewStore((s) => s.draft);
  const setDetailSummary = useKpReviewStore((s) => s.setDetailSummary);
  const saveAndConfirm = useKpReviewStore((s) => s.saveAndConfirm);
  const generateDetail = useKpReviewStore((s) => s.generateDetail);
  const withdrawConfirm = useKpReviewStore((s) => s.withdrawConfirm);
  const stepDetail = useKpReviewStore((s) => s.stepDetail);
  const [revisionOpen, setRevisionOpen] = useState(false);
  const [revisionNote, setRevisionNote] = useState('');

  const chapterRow = chapterRowOf(detail, draft);
  const summaryEditable = detail?.nodeType === 'chapter' || detail?.nodeType === 'point';
  const narrativeVisible = summaryEditable;
  const hasOwnNarrative = detail?.nodeType === 'chapter' && narrative.available && narrative.content.trim() !== '';
  const hasOwnContent = Boolean(detail && (detail.summary.trim() !== '' || hasOwnNarrative));

  // 换行即关弹窗：建议属于当前这一行，不带到下一行
  useEffect(() => {
    setRevisionOpen(false);
  }, [detail?.nodeId]);

  const openRevision = () => {
    setRevisionNote(hasOwnContent ? KP_REVISION_NOTE_DEFAULT : '');
    setRevisionOpen(true);
  };
  const generatingLabel = detailGenerating === 'summary'
    ? (detail?.nodeType === 'chapter' ? '生成中：本章总结…' : '生成中：知识点总结…')
    : detailGenerating === 'narrative' ? '生成中：本章学习导读…' : '';

  return (
    <div data-testid="detail-pane" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {!detail && (
        <div data-testid="detail-empty">
          <Text type="secondary" style={{ fontSize: 12 }}>还没有选中目录行或知识点</Text>
        </div>
      )}
      {detail && (
        <>
          <Space size={6} wrap>
            <Text strong style={{ fontSize: 13 }} data-testid="detail-name">
              {detail.nodeType === 'chapter' ? outlineDisplayTitles(detail.name)[0] : detail.name}
            </Text>
            <Tag data-testid="detail-kind">{NODE_TYPE_LABEL[detail.nodeType]}</Tag>
          </Space>
          {detail.nodeType === 'point' && chapterRow && (
            <div data-testid="detail-chapter">
              <Text type="secondary" style={{ fontSize: 12 }}>所属章节</Text>
              <div style={{ fontSize: 13 }}>{outlineDisplayTitles(chapterRow.name)[0]}</div>
              <div data-testid="detail-chapter-summary" style={{ fontSize: 12, color: '#666' }}>
                {chapterRow.summary || '这一章还没有总结。'}
              </div>
            </div>
          )}
          {summaryEditable && (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>总结</Text>
                <Button
                  size="small"
                  data-testid="detail-regenerate"
                  icon={<ThunderboltOutlined />}
                  loading={detailGenerating !== null}
                  disabled={saving}
                  onClick={openRevision}
                >
                  {generatingLabel || (hasOwnContent ? '重新生成' : '一键生成')}
                </Button>
              </div>
              <Input.TextArea
                size="small"
                data-testid="detail-summary"
                aria-label="总结"
                autoSize={{ minRows: 3, maxRows: 8 }}
                maxLength={KP_REVIEW_NOTE_MAX_LEN}
                value={detail.summary}
                disabled={saving}
                onChange={(event) => setDetailSummary(event.target.value)}
              />
            </div>
          )}
          {narrativeVisible && (
            <div>
              <div style={{ marginBottom: 4 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>导读</Text>
              </div>
              {narrative.loading && (
                <Text type="secondary" data-testid="detail-narrative-loading" style={{ display: 'block', fontSize: 12 }}>
                  {detailGenerating === 'narrative' ? '导读生成中…' : '导读正文取字中…'}
                </Text>
              )}
              {!narrative.loading && narrative.available && (
                <div
                  data-testid="detail-narrative"
                  style={{ fontSize: 12, lineHeight: 1.7, whiteSpace: 'pre-wrap' }}
                  dangerouslySetInnerHTML={{ __html: renderInlineMath(narrative.content) }}
                />
              )}
              {!narrative.loading && !narrative.available && (
                <Text type="secondary" data-testid="detail-narrative-empty" style={{ display: 'block', fontSize: 12 }}>
                  {narrative.reason || '这一条还没有导读正文。'}
                </Text>
              )}
            </div>
          )}
          {summaryEditable && (
            <div data-testid="detail-confirm" style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
              <Text type="secondary" style={{ fontSize: 12 }}>梳理完成</Text>
              <Tag data-testid="detail-confirm-state" color={detail.confirmed === 1 ? 'success' : 'default'}>
                {detail.confirmed === 1 ? '已确认' : '未确认'}
              </Tag>
              <Button
                size="small"
                type="primary"
                data-testid="detail-save-confirm"
                loading={saving || (confirming && detail.confirmed !== 1)}
                disabled={detail.summary.trim() === '' || saving || confirming}
                onClick={() => void saveAndConfirm()}
              >
                {detail.confirmed === 1 ? '保存修改' : '保存并确认'}
              </Button>
              <Button
                size="small"
                data-testid="detail-withdraw"
                loading={confirming && detail.confirmed === 1}
                disabled={detail.confirmed !== 1 || confirming}
                onClick={() => void withdrawConfirm()}
              >
                撤销确认
              </Button>
            </div>
          )}
          {detailError && <Alert data-testid="detail-error" type="error" showIcon message={detailError} />}
          <Space size={6} wrap data-testid="detail-footer">
            <Button size="small" data-testid="detail-prev" disabled={saving} onClick={() => void stepDetail(-1)}>上一个</Button>
            <Button size="small" data-testid="detail-next" disabled={saving} onClick={() => void stepDetail(1)}>下一个</Button>
          </Space>
          {revisionOpen && (
            <Modal
              open
              title={hasOwnContent ? '重新生成' : '一键生成'}
              onCancel={() => setRevisionOpen(false)}
              footer={[
                <Button key="cancel" data-testid="revision-cancel" onClick={() => setRevisionOpen(false)}>取消</Button>,
                <Button
                  key="submit"
                  type="primary"
                  data-testid="revision-submit"
                  onClick={() => {
                    const note = revisionNote;
                    setRevisionOpen(false);
                    void generateDetail(note);
                  }}
                >
                  开始生成
                </Button>,
              ]}
            >
              <div data-testid="revision-modal" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {hasOwnContent
                    ? '现有内容会作为底稿；这次生成只按下面的建议调整写法与详略。'
                    : '下面这句只决定写法与详略；留空按默认风格生成。'}
                </Text>
                <div>
                  <Text type="secondary" style={{ fontSize: 12 }}>修改建议</Text>
                  <Input.TextArea
                    size="small"
                    data-testid="revision-note"
                    aria-label="修改建议"
                    autoSize={{ minRows: 3, maxRows: 8 }}
                    maxLength={KP_REVIEW_NOTE_MAX_LEN}
                    placeholder="例如：少用术语，多举一个例子（可留空）"
                    value={revisionNote}
                    onChange={(event) => setRevisionNote(event.target.value)}
                  />
                </div>
              </div>
            </Modal>
          )}
        </>
      )}
    </div>
  );
}

/**
 * 第二行＝选书行（2026-11-07 改判：教材与习题集同列一「书籍」框）：种类只作行尾徽章（右对齐），
 * 一屏只选一本书——选教材出教材面、选习题集出习题面，不再出现「教材框选一本＋习题集框选一本」的叠选。
 * 未声明种类的书不列并如实说明；书级三态只上色：教材认 `stage.done`，习题集认 `exercise.done`。
 */
function PickerRow() {
  const domains = useKpReviewStore((s) => s.domains);
  const domainId = useKpReviewStore((s) => s.domainId);
  const courseId = useKpReviewStore((s) => s.courseId);
  const bookId = useKpReviewStore((s) => s.bookId);
  const progress = useKpReviewStore((s) => s.progress);
  const pickDomain = useKpReviewStore((s) => s.pickDomain);
  const pickCourse = useKpReviewStore((s) => s.pickCourse);
  const pickAnyBook = useKpReviewStore((s) => s.pickAnyBook);

  const courses = useMemo(() => domains.find((row) => row.domain_id === domainId)?.courses ?? [], [domains, domainId]);
  const course = useMemo(() => courses.find((row) => row.course_id === courseId) ?? null, [courses, courseId]);
  const books = booksOf(course);
  const undeclared = undeclaredKindCount(course);
  const courseProgress = progress.get(courseId ?? '');

  const bookOptions = books.map((row) => {
    const kind: 'textbook' | 'exercise' = row.doc_kind === 'exercise' ? 'exercise' : 'textbook';
    const stage = stageOfBook(courseProgress?.get(row.book_id), kind);
    const color = BOOK_STAGE_COLOR[stage];
    return {
      value: row.book_id,
      label: (
        <span style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
          <span
            data-testid={`book-stage-${row.book_id}`}
            data-stage={stage}
            style={color
              ? { color, border: `1px solid ${color}`, borderRadius: 4, padding: '0 4px', lineHeight: '18px' }
              : undefined}
          >
            {row.label}
          </span>
          <Tag
            data-testid={`book-kind-${row.book_id}`}
            data-kind={kind}
            color={kind === 'exercise' ? 'blue' : 'default'}
            style={{ marginInlineEnd: 0 }}
          >
            {kind === 'exercise' ? '习题集' : '教材'}
          </Tag>
        </span>
      ),
    };
  });

  return (
    <Space align="center" size={10} wrap data-testid="picker-row" style={{ display: 'flex', marginBottom: 6 }}>
      <span data-testid="domain-picker">
        <Text type="secondary" style={{ fontSize: 12 }}>领域</Text>
        <Select
          size="small"
          aria-label="领域"
          style={{ width: 150, marginLeft: 6 }}
          value={domainId}
          onChange={(value) => void pickDomain(value)}
          options={domains.map((row) => ({ value: row.domain_id, label: row.name }))}
        />
      </span>
      <span data-testid="course-picker">
        <Text type="secondary" style={{ fontSize: 12 }}>课程</Text>
        <Select
          size="small"
          aria-label="课程"
          style={{ width: 180, marginLeft: 6 }}
          value={courseId}
          onChange={(value) => void pickCourse(value)}
          options={courses.map((row) => ({ value: row.course_id, label: row.name }))}
        />
      </span>
      <span data-testid="book-picker">
        <Text type="secondary" style={{ fontSize: 12 }}>书籍</Text>
        <Select
          size="small"
          aria-label="书籍"
          placeholder={books.length === 0 ? '没有解析完成的书籍' : undefined}
          style={{ width: 280, marginLeft: 6 }}
          value={bookId}
          onChange={(value) => void pickAnyBook(value)}
          options={bookOptions}
        />
        {books.length === 0 && (
          <Text data-testid="book-empty-hint" type="secondary" style={{ fontSize: 12, marginLeft: 6 }}>
            本课没有解析完成的书籍
          </Text>
        )}
      </span>
      {undeclared > 0 && (
        <Text data-testid="undeclared-kind-hint" type="secondary" style={{ fontSize: 12 }}>
          {`另有 ${undeclared} 本已解析的书未声明种类，书籍框不列`}
        </Text>
      )}
    </Space>
  );
}

/**
 * 第三行＝总体按钮行（第三令的按钮清单・2026-10-28 第八令改判形态・第九令⑤补内容解析腿）：
 * 整本那枚「解析目录」已挪进左栏目录下方、只在目录零行时出（W17＋2026-11-06 用户令），
 * 这一行留「重新解析目录」＋「内容解析」＋「合并梳理」——「重新解析目录」在目录生成前置灰、生成后亮起；
 * 两枚解析钮共用同一枚弹窗（起止两行 + 备注），只是 `stage` 不同：`outline` 重跑目录、`content` 只补内容（`KA-43`）；
 * 范围与备注不在这一行常驻——按下才出弹窗，区间由弹窗内**现选的起止两行**给（W21）、不给整本退路。
 * 下拉与倒挂判据都走页序（`pageOrderedDraft`）：行序 `order_hint` 不等于正文页序（第九令③）。
 * 解析钮是在册写腿的受理口（`POST /kp-jobs`），一按即向 8902 发批次，实际写库的点击一律须人工发令。
 * 合并钮（2026-11-10 用户令，REQ-162）：课程内机器完成（浅绿）或人工完成（深绿）的教材达 `MERGE_MIN_DONE_BOOKS` 才亮；
 * 开窗即读课程现有骨架与标准本（默认本课第一本教材），用户只按一次「开始合并」＝写前快照＋模型判定＋自动落笔，
 * 回执一句话讲清章／点的新增、修改与并入。
 * 弹窗形态（REQ-166 用户令）：控件只留「标准本」与「本轮人工要求」，主框放大成白底蓝框的梳理图——
 * 合并前看标准本目录（书目层），合并后翻到课程级结果（课程层），两视图同一套 kpTreeLayout 几何。
 */
function ActionRow() {
  const courseId = useKpReviewStore((s) => s.courseId);
  const bookId = useKpReviewStore((s) => s.bookId);
  const bookKind = useKpReviewStore((s) => s.bookKind);
  const draft = useKpReviewStore((s) => s.draft);
  const outlineEmpty = useKpReviewStore((s) => s.outlineEmpty);
  const reviewNote = useKpReviewStore((s) => s.reviewNote);
  const modalOpen = useKpReviewStore((s) => s.reparseModalOpen);
  const modalStage = useKpReviewStore((s) => s.reparseStage);
  const startKey = useKpReviewStore((s) => s.reparseStartKey);
  const endKey = useKpReviewStore((s) => s.reparseEndKey);
  const doneBooksInCourse = useKpReviewStore((s) => s.doneBooksInCourse);
  const loading = useKpReviewStore((s) => s.loading);
  const setReviewNote = useKpReviewStore((s) => s.setReviewNote);
  const openReparseModal = useKpReviewStore((s) => s.openReparseModal);
  const closeReparseModal = useKpReviewStore((s) => s.closeReparseModal);
  const setReparseTarget = useKpReviewStore((s) => s.setReparseTarget);
  const submitReparse = useKpReviewStore((s) => s.submitReparse);
  const reload = useKpReviewStore((s) => s.reload);

  const [mergeOpen, setMergeOpen] = useState(false);
  const [merge, setMerge] = useState<MergeOverview | null>(null);
  const [mergeBusy, setMergeBusy] = useState(false);
  const [mergeError, setMergeError] = useState('');
  const [mergeReceipt, setMergeReceipt] = useState<MergeApplyResponse | null>(null);
  /** 主框的两种视图：合并前看标准本目录（书目层），合并后看课程级结果（课程层） */
  const [mergeView, setMergeView] = useState<'standard' | 'result'>('standard');
  const [mergeTree, setMergeTree] = useState<KnowledgePoint[] | null>(null);
  const [mergeTreeBusy, setMergeTreeBusy] = useState(false);
  const [mergeTreeError, setMergeTreeError] = useState('');
  const [requirement, setRequirement] = useState('');
  const [panelWidth, setPanelWidth] = useState(0);
  const panelRef = useRef<HTMLDivElement>(null);
  /** 习题集专有：同步状态弹窗（第三行刷新钮之后）。教材面永不出现。 */
  const [syncOpen, setSyncOpen] = useState(false);
  const [syncStatus, setSyncStatus] = useState<ExerciseSyncStatus | null>(null);
  const [syncBusy, setSyncBusy] = useState(false);
  const [syncResult, setSyncResult] = useState<ExerciseSyncBookResult | null>(null);
  const [syncError, setSyncError] = useState('');

  /** 开窗即读四数；read 失败如实报错，不假造零读数。 */
  const openSync = () => {
    setSyncOpen(true);
    setSyncStatus(null);
    setSyncResult(null);
    setSyncError('');
    if (!courseId || !bookId) return;
    setSyncBusy(true);
    getExerciseSyncStatus(courseId, bookId)
      .then(setSyncStatus)
      .catch((err: unknown) => setSyncError(err instanceof Error ? err.message : String(err)))
      .finally(() => setSyncBusy(false));
  };

  /** 「开始同步」＝整本跑一次写腿（AF confirm 后也会自动调，这里给人工补救入口）；成功后回读四数。 */
  const runSync = () => {
    if (!courseId || !bookId) return;
    setSyncBusy(true);
    setSyncError('');
    syncCourseExercises(courseId, bookId)
      .then((res) => {
        setSyncResult(res.books.find((b) => b.book_ref === bookId) ?? res.books[0] ?? null);
        return getExerciseSyncStatus(courseId, bookId);
      })
      .then(setSyncStatus)
      .catch((err: unknown) => setSyncError(err instanceof Error ? err.message : String(err)))
      .finally(() => setSyncBusy(false));
  };

  /** 「只补未同步」＝只处理 gap 那批（已入库的行零触碰，重跑幂等）；成功后回读四数。 */
  const runSyncPending = () => {
    if (!courseId || !bookId) return;
    setSyncBusy(true);
    setSyncError('');
    syncPendingExercises(courseId, bookId)
      .then((res) => {
        setSyncResult({
          book_ref: res.book_ref, ok: res.ok ?? true,
          exercise_rows: res.exercise_rows, skipped_no_pack: res.skipped_no_pack,
          skipped_unconfirmed: res.skipped_unconfirmed, skipped_no_problem: res.skipped_no_problem,
          skipped_no_solution: res.skipped_no_solution, created: res.created,
          updated: res.updated, unchanged: res.unchanged,
          skipped_duplicates: res.skipped_duplicates,
        });
        return getExerciseSyncStatus(courseId, bookId);
      })
      .then(setSyncStatus)
      .catch((err: unknown) => setSyncError(err instanceof Error ? err.message : String(err)))
      .finally(() => setSyncBusy(false));
  };
  const lit = parseLitOf(bookId, outlineEmpty);
  const mergeEnabled = doneBooksInCourse >= MERGE_MIN_DONE_BOOKS;

  /** 主框宽＝白底蓝框的实测内容宽（未测得时布局走缺省宽，图仍出） */
  useEffect(() => {
    if (!mergeOpen) return undefined;
    const el = panelRef.current;
    if (!el || typeof ResizeObserver === 'undefined') return undefined;
    const measure = () => {
      const width = el.clientWidth - 26;
      if (width >= 320) setPanelWidth(Math.round(width));
    };
    // 先量一次：图表挂载时就要拿到正确宽度，不能等观察器首帧
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    return () => observer.disconnect();
    // merge 进依赖：主框要等 overview 到手才渲染，首个 effect 时 ref 还是空
  }, [mergeOpen, mergeView, merge]);

  /** 主框读数：标准本视图读书目层（`book` 参数），结果视图读课程层 */
  const loadTree = async (view: 'standard' | 'result', bookRef?: string) => {
    setMergeTreeBusy(true);
    setMergeTreeError('');
    try {
      const overview = await getCourseKnowledge(
        courseId ?? '', true, {}, view === 'standard' ? bookRef : undefined,
      );
      setMergeTree(overview.points ?? []);
    } catch (err) {
      setMergeTree([]);
      setMergeTreeError(err instanceof Error ? err.message : '目录读取失败');
    } finally {
      setMergeTreeBusy(false);
    }
  };

  /** 开窗即读课程现有骨架与标准本：用户只需要按一次「开始合并」（R3 甲：应用全自动） */
  const openMerge = async () => {
    setMergeOpen(true);
    setMergeReceipt(null);
    setMergeError('');
    setMergeTreeError('');
    setMergeTree(null);
    setMergeView('standard');
    setMergeBusy(true);
    try {
      const overview = await getCourseMerge(courseId ?? '');
      setMerge(overview);
      if (overview.ready) void loadTree('standard', overview.standard_book_id);
    } catch (err) {
      setMerge(null);
      setMergeError(err instanceof Error ? err.message : '课程目录读取失败');
    } finally {
      setMergeBusy(false);
    }
  };

  const pickStandard = async (bookRef: string) => {
    setMergeBusy(true);
    setMergeError('');
    try {
      await setCourseMergeStandard(courseId ?? '', bookRef);
      setMerge(await getCourseMerge(courseId ?? ''));
      if (mergeView === 'standard') void loadTree('standard', bookRef);
    } catch (err) {
      setMergeError(err instanceof Error ? err.message : '标准本切换失败');
    } finally {
      setMergeBusy(false);
    }
  };

  const switchMergeView = (view: 'standard' | 'result') => {
    if (view === mergeView) return;
    setMergeView(view);
    void loadTree(view, merge?.standard_book_id);
  };

  const runMerge = async () => {
    if (!merge) return;
    setMergeBusy(true);
    setMergeError('');
    try {
      setMergeReceipt(await applyCourseMerge(
        courseId ?? '', merge.standard_book_id || undefined, {}, requirement,
      ));
      setMerge(await getCourseMerge(courseId ?? ''));
      // 生成完即翻到结果面：用户要看到的是「合并后的课程脉络」，不是又读一遍标准本
      setMergeView('result');
      void loadTree('result');
    } catch (err) {
      setMergeError(err instanceof Error ? err.message : '合并没有完成');
    } finally {
      setMergeBusy(false);
    }
  };
  /** 弹窗候选＝本书全部目录行按页序（起点页升序）；没有锚页的行排在最后，不偷偷滤掉（选了出可见拒绝，比屏上少一行诚实） */
  const targetOptions = pageOrderedDraft(draft).map((node) => {
    const title = outlineDisplayTitles(node.name)[0];
    return {
      value: node.key,
      label: node.pageStart !== null && node.pageEnd !== null
        ? `${title}（第 ${node.pageStart}–${node.pageEnd} 页）`
        : title,
    };
  });

  return (
    <>
      <Space align="center" size={10} wrap data-testid="action-row" style={{ display: 'flex', marginBottom: 6 }}>
        {bookKind !== 'exercise' && (
          <>
            <Button
              size="small"
              type={lit.reparse ? 'primary' : 'default'}
              disabled={!lit.reparse}
              data-testid="reparse"
              data-lit={lit.reparse}
              onClick={() => openReparseModal('outline')}
            >
              重新解析目录
            </Button>
            <Button
              size="small"
              type={lit.content ? 'primary' : 'default'}
              disabled={!lit.content}
              data-testid="parse-content"
              data-lit={lit.content}
              onClick={() => openReparseModal('content')}
            >
              内容解析
            </Button>
            <Button
              size="small"
              type={mergeEnabled ? 'primary' : 'default'}
              disabled={!mergeEnabled}
              data-testid="merge-button"
              data-lit={mergeEnabled}
              onClick={() => void openMerge()}
            >
              知识点合并梳理
            </Button>
          </>
        )}
        {bookKind !== 'exercise' && (
          <Text type="secondary" style={{ fontSize: 12 }} data-testid="done-books">
            {`本课程梳理完成教材 ${doneBooksInCourse} 本`}
          </Text>
        )}
        {bookKind === 'exercise' && (
          <Button
            size="small"
            data-testid="sync-status"
            onClick={openSync}
          >
            同步状态
          </Button>
        )}
        <Button
          size="small"
          icon={<ReloadOutlined />}
          data-testid="refresh"
          loading={loading}
          onClick={() => void reload()}
        >
          刷新
        </Button>
        <JobProgressLine />
      </Space>
      {modalOpen && (
        <Modal
          open
          title={modalStage === 'content' ? '内容解析' : '重新解析目录'}
          onCancel={() => closeReparseModal()}
          footer={[
            <Button key="cancel" data-testid="reparse-cancel" onClick={() => closeReparseModal()}>取消</Button>,
            <Button key="submit" type="primary" data-testid="reparse-submit" onClick={() => void submitReparse()}>提交</Button>,
          ]}
        >
          <div data-testid="reparse-modal" data-stage={modalStage} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div>
              <Text type="secondary" style={{ fontSize: 12 }}>起始目录行</Text>
              <Select
                size="small"
                data-testid="reparse-start"
                aria-label="起始目录行"
                placeholder="从这一行开始"
                style={{ width: '100%' }}
                value={startKey ?? undefined}
                options={targetOptions}
                onChange={(value: string) => setReparseTarget('start', value)}
              />
            </div>
            <div>
              <Text type="secondary" style={{ fontSize: 12 }}>结束目录行</Text>
              <Select
                size="small"
                data-testid="reparse-end"
                aria-label="结束目录行"
                placeholder="到这一行为止"
                style={{ width: '100%' }}
                value={endKey ?? undefined}
                options={targetOptions}
                onChange={(value: string) => setReparseTarget('end', value)}
              />
            </div>
            <div>
              <Text type="secondary" style={{ fontSize: 12 }}>人工评审意见</Text>
              <Input.TextArea
                size="small"
                data-testid="reparse-note"
                aria-label="人工评审意见"
                placeholder="备注・这一轮请优先遵守（可留空）"
                autoSize={{ minRows: 3, maxRows: 8 }}
                maxLength={KP_REVIEW_NOTE_MAX_LEN}
                value={reviewNote}
                onChange={(event) => setReviewNote(event.target.value)}
              />
            </div>
          </div>
        </Modal>
      )}
      {syncOpen && (
        <Modal
          open
          title="习题同步状态"
          data-testid="sync-modal"
          onCancel={() => setSyncOpen(false)}
          footer={[
            <Button key="close" data-testid="sync-close" onClick={() => setSyncOpen(false)}>关闭</Button>,
            <Button
              key="pending"
              data-testid="sync-pending"
              loading={syncBusy}
              disabled={!syncStatus || syncStatus.gap === 0}
              onClick={runSyncPending}
            >
              只补未同步
            </Button>,
            <Button
              key="sync"
              type="primary"
              data-testid="sync-start"
              loading={syncBusy}
              onClick={runSync}
            >
              开始同步
            </Button>,
          ]}
        >
          <div data-testid="sync-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {syncError && <Text type="danger" data-testid="sync-error">{syncError}</Text>}
            {syncBusy && !syncStatus && <Text type="secondary">正在读取同步情况…</Text>}
            {syncStatus && (
              <div data-testid="sync-counts">
                <div data-testid="sync-rows">在册习题行：{syncStatus.exercise_rows}</div>
                <div data-testid="sync-ready">已确认且有题包：{syncStatus.confirmed_with_pack}</div>
                <div data-testid="sync-synced">已同步进练习：{syncStatus.synced}</div>
                <div data-testid="sync-gap">待同步缺口：{syncStatus.gap}</div>
              </div>
            )}
            {syncResult && (
              <div data-testid="sync-receipt" style={{ fontSize: 12 }}>
                {`本次新增 ${syncResult.created ?? 0}／更新 ${syncResult.updated ?? 0}／未变 ${syncResult.unchanged ?? 0}；`
                  + `跳过 未确认 ${syncResult.skipped_unconfirmed ?? 0}、无题包 ${syncResult.skipped_no_pack ?? 0}、无解答 ${syncResult.skipped_no_solution ?? 0}。`}
              </div>
            )}
          </div>
        </Modal>
      )}
      {mergeOpen && (
        <Modal
          open
          title="知识点合并梳理"
          destroyOnHidden
          width="min(1440px, 94vw)"
          onCancel={() => setMergeOpen(false)}
          footer={[
            <Button key="close" data-testid="merge-close" onClick={() => setMergeOpen(false)}>关闭</Button>,
            <Button
              key="run"
              type="primary"
              data-testid="merge-run"
              loading={mergeBusy}
              disabled={!merge || !merge.ready || mergeBusy}
              onClick={() => void runMerge()}
            >
              {mergeReceipt ? '再合并一次' : '开始合并'}
            </Button>,
          ]}
        >
          <div
            data-testid="merge-modal"
            style={{ display: 'flex', flexDirection: 'column', gap: 10, minHeight: 120 }}
          >
            {mergeBusy && !merge && (
              <Text type="secondary" style={{ fontSize: 12 }}>正在读取课程目录…</Text>
            )}
            {mergeError && (
              <Alert data-testid="merge-error" type="error" showIcon message={mergeError} />
            )}
            {merge && (
              <>
                {/* 只留两枚控件：标准本 ＋ 本轮人工要求；其余面积都给主框里的梳理图 */}
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
                  <div style={{ minWidth: 220, flex: '0 0 260px' }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>标准本</Text>
                    <Select
                      size="small"
                      data-testid="merge-standard"
                      aria-label="标准本"
                      style={{ width: '100%' }}
                      value={merge.standard_book_id || undefined}
                      options={merge.books
                        .filter((book) => book.textbook)
                        .map((book) => ({ value: book.book_ref, label: book.label }))}
                      onChange={(value: string) => void pickStandard(value)}
                    />
                    <Text data-testid="merge-summary" type="secondary" style={{ fontSize: 12 }}>
                      {`现有 章 ${merge.chapters}／知识点 ${merge.points}`
                        + (merge.multi_source > 0 ? `（多来源 ${merge.multi_source}）` : '')}
                    </Text>
                  </div>
                  <div style={{ flex: '1 1 320px', minWidth: 240 }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>本轮人工要求（可留空）</Text>
                    <Input.TextArea
                      size="small"
                      data-testid="merge-requirement"
                      aria-label="本轮人工要求"
                      placeholder="例如：按数学对象归并，节标题不成知识点；标准本没有的对象从来源本补进来"
                      autoSize={{ minRows: 1, maxRows: 3 }}
                      maxLength={MERGE_REQUIREMENT_MAX_LEN}
                      value={requirement}
                      onChange={(event) => setRequirement(event.target.value)}
                    />
                  </div>
                </div>
                <Space size={6} data-testid="merge-view-switch">
                  <Button
                    size="small"
                    type={mergeView === 'standard' ? 'primary' : 'default'}
                    data-testid="merge-view-standard"
                    data-active={mergeView === 'standard'}
                    disabled={!merge.ready}
                    onClick={() => switchMergeView('standard')}
                  >
                    标准本目录
                  </Button>
                  <Button
                    size="small"
                    type={mergeView === 'result' ? 'primary' : 'default'}
                    data-testid="merge-view-result"
                    data-active={mergeView === 'result'}
                    onClick={() => switchMergeView('result')}
                  >
                    合并结果
                  </Button>
                  {!merge.ready && (
                    <Text data-testid="merge-empty" type="secondary" style={{ fontSize: 12 }}>
                      本课还没有目录骨架，先完成一本教材的梳理
                    </Text>
                  )}
                </Space>
                {/* 主框：白底＋蓝框，图上大小默认（虚框宽＝主框实测宽），布局几何仍只在 kpTreeLayout */}
                <div ref={panelRef} data-testid="merge-graph" data-view={mergeView} style={MERGE_PANEL_STYLE}>
                  {mergeTreeBusy && mergeTree === null && (
                    <Text type="secondary" style={{ fontSize: 12 }}>正在读取目录…</Text>
                  )}
                  {mergeTreeError && (
                    <Alert data-testid="merge-graph-error" type="error" showIcon message={mergeTreeError} />
                  )}
                  {!mergeTreeError && mergeTree !== null && (() => {
                    const layout = kpTreeLayout(mergeTree, panelWidth);
                    if (layout.boxes.length === 0) {
                      return (
                        <div
                          data-testid="merge-graph-empty"
                          style={{ display: 'flex', flex: 1, alignItems: 'center', justifyContent: 'center' }}
                        >
                          <Text type="secondary">
                            {mergeView === 'standard' ? '这本教材还没有目录行' : '课程级脉络还是空的，先合并一次'}
                          </Text>
                        </div>
                      );
                    }
                    return (
                      <>
                        {mergeView === 'result' && layout.links.length > 0 && (
                          <Text type="secondary" style={{ fontSize: 12, marginBottom: 6 }}>
                            <span style={{ display: 'inline-block', width: 18, height: 0, marginRight: 4, verticalAlign: 'middle', borderTop: '1.5px solid rgba(22, 119, 255, 0.7)' }} />
                            实线＝先修
                            <span style={{ margin: '0 6px' }}>·</span>
                            <span style={{ display: 'inline-block', width: 18, height: 0, marginRight: 4, verticalAlign: 'middle', borderTop: '1.5px dashed rgba(70, 110, 180, 0.45)' }} />
                            虚线＝回馈／并列／应用
                          </Text>
                        )}
                        <KpTreeGraph layout={layout} theme="light" />
                      </>
                    );
                  })()}
                </div>
              </>
            )}
            {mergeReceipt && (
              <Alert
                data-testid="merge-receipt"
                type="success"
                showIcon
                message={mergeReceiptText(mergeReceipt)}
              />
            )}
          </div>
        </Modal>
      )}
    </>
  );
}

/**
 * 在飞痕迹（第七令・W16）＝一句灰字，批次号、五格计数与关闭钮一律不进界面。
 * REQ-169 W3 起挂在第三行「刷新」钮之后（同一行），不再单独占第三行下方一行；
 * 刷新钮不因在飞而置灰——批跑着也要能重读工作区。
 */
function JobProgressLine() {
  const job = useKpReviewStore((s) => s.job);
  const inFlightBatch = useKpReviewStore((s) => s.inFlightBatch);
  const bookKind = useKpReviewStore((s) => s.bookKind);
  if (job?.phase !== 'running' && !inFlightBatch) return null;
  const stopped = job !== null && job.phase === 'running' && job.polls >= KP_JOB_MAX_POLLS;
  // 阶段已知就按阶段报（习题书也跑纯目录批）；只有批次号、不知阶段时不猜腿别：
  // 习题集有目录与习题两条腿，报中性一句；教材沿用既有那句
  const line = job
    ? `${job.stage === 'exercise' ? '习题' : '目录'}解析进行中`
    : (bookKind === 'exercise' ? '梳理进行中' : '目录解析进行中');
  return (
    <span data-testid="job-running" style={{ color: 'rgba(0,0,0,0.45)', fontSize: 12 }}>
      {stopped ? `${line}：${KP_JOB_STOP_MESSAGE}` : line}
    </span>
  );
}

/**
 * 一枚题框（2026-11-16 用户令）：方框本身是选择按钮——框头勾选框＋层级编号＋配对徽章，
 * 框内题目在上、习题解在下（无解答出「未配到解答」占位，读失败出「题面未取到」／「解答未取到」）。
 * 点框或点勾选框都切换勾选态；勾选态整框高亮。
 * 2026-11-18 用户令：编号＝「章序号、章内题序」；首行 `题目 1、25：` 加粗 15px，题面正文
 * 常规字号字重；空一行后独立加粗「习题解」标题，解答正文同为常规格式。
 * 2026-11-20 用户令：**习题解默认收起**，点「习题解」标题在题框内就地展开／收起（逐题独立、不弹层）；
 * 题目恒常显，缺解答与读数失败在收起态也如实可见，不把「没有解答」藏进点开之后。
 */
function ExerciseBox({ item, displayNo }: { item: KpExerciseItem; displayNo: string }) {
  const pack = useKpReviewStore((s) => s.exercisePacks[item.node_id]);
  const epoch = useKpReviewStore((s) => s.exercisePacksEpoch);
  const loadPack = useKpReviewStore((s) => s.loadExercisePack);
  const selected = useKpReviewStore((s) => s.exerciseSelected.includes(item.node_id));
  const toggle = useKpReviewStore((s) => s.toggleExerciseItem);
  const [solutionOpen, setSolutionOpen] = useState(false);

  useEffect(() => {
    void loadPack(item.node_id);
  }, [item.node_id, epoch, loadPack]);

  const sections = useMemo(() => exercisePackSections(pack?.content ?? ''), [pack?.content]);
  const pairTag = item.pair_state === 'matched'
    ? <Tag color="success" data-testid={`exercise-pair-${item.node_id}`} data-pair="matched">配上</Tag>
    : item.pair_state === 'missing'
      ? (
        <Tag color="warning" data-testid={`exercise-pair-${item.node_id}`} data-pair="missing">
          未配对{item.pair_reason ? `・${item.pair_reason}` : ''}
        </Tag>
      )
      : null;
  const verify = exerciseVerifyOf(item);
  const verifyTag = verify === null ? null : (
    <Tag
      color={EXERCISE_VERIFY_COLOR[verify]}
      data-testid={`exercise-verify-${item.node_id}`}
      data-verify={verify}
      title={item.verify_note || undefined}
      style={{ marginLeft: 'auto', marginInlineEnd: 0 }}
    >
      {EXERCISE_VERIFY_LABEL[verify]}
    </Tag>
  );

  const body = (key: 'problem' | 'solution', html: string, missing: string) => (
    <div data-testid={`exercise-body-${item.node_id}-${key}`} style={{ lineHeight: 1.9 }}>
      {missing !== '' ? (
        <Text type="secondary">{missing}</Text>
      ) : (
        <MarkdownView markdown={html} />
      )}
    </div>
  );

  // 解答缺失／读数失败要在**收起态**就如实可见，故先算一次，标题旁的灰字与展开后的占位同源
  const solutionMissing = pack?.error ? '解答未取到' : sections.solution === '' ? '未配到解答' : '';

  return (
    <div
      data-testid={`exercise-problem-box-${item.node_id}`}
      data-selected={selected}
      onClick={() => toggle(item.node_id)}
      style={{
        border: `1px solid ${selected ? '#1677ff' : '#d9d9d9'}`,
        borderRadius: 6,
        padding: '8px 10px',
        marginBottom: 10,
        background: selected ? '#e6f4ff' : '#fff',
        cursor: 'pointer',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <Checkbox
          checked={selected}
          data-testid={`exercise-select-${item.node_id}`}
          onClick={(event) => event.stopPropagation()}
          onChange={() => toggle(item.node_id)}
        />
        {pairTag}
        {verifyTag}
      </div>
      <div
        data-testid={`exercise-label-${item.node_id}-problem`}
        style={{ marginTop: 8, fontSize: 15, fontWeight: 600 }}
      >
        题目{' '}
        <span title={item.item_no ? `原题 ${item.item_no}` : undefined} data-testid={`exercise-no-${item.node_id}`}>
          {displayNo}
        </span>
        ：
      </div>
      {body('problem', sections.problem, pack?.error ? '题面未取到' : '')}
      {/* 「习题解」是可点的折叠标题：吞掉冒泡，否则点它会顺带切换整框勾选 */}
      <div
        role="button"
        tabIndex={0}
        aria-expanded={solutionOpen}
        data-testid={`exercise-solution-toggle-${item.node_id}`}
        data-open={solutionOpen}
        onClick={(event) => {
          event.stopPropagation();
          setSolutionOpen((open) => !open);
        }}
        onKeyDown={(event) => {
          if (event.key !== 'Enter' && event.key !== ' ') return;
          event.preventDefault();
          event.stopPropagation();
          setSolutionOpen((open) => !open);
        }}
        style={{
          marginTop: 16,
          fontSize: 15,
          fontWeight: 600,
          cursor: 'pointer',
          userSelect: 'none',
          display: 'flex',
          alignItems: 'center',
          gap: 6,
        }}
      >
        <span aria-hidden>{solutionOpen ? '▾' : '▸'}</span>
        习题解
        {solutionMissing !== '' ? (
          <Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>
            （{solutionMissing}）
          </Text>
        ) : null}
      </div>
      {solutionOpen ? body('solution', sections.solution, solutionMissing) : null}
    </div>
  );
}

/**
 * 中栏＝正文（2026-11-16 用户令）：每题一枚可勾选方框（题目＋习题解两段）。
 * 点「待梳理」＝只铺全部悬空题；选目录章＝只铺该章全部题；都不选＝整册；
 * 详情栏快捷钮再按审核读数筛一层（2026-11-18 用户令）。
 * 顺序按题行页区间升序、同页按题号自然序；屏上层级编号由 store 派生（不改库内题号）。
 */
function ExercisePane() {
  const draft = useKpReviewStore((s) => s.draft);
  const selectedKey = useKpReviewStore((s) => s.selectedKey);
  const exercise = useKpReviewStore((s) => s.exercise);
  const pendingView = useKpReviewStore((s) => s.exercisePendingView);
  const verifyFilter = useKpReviewStore((s) => s.exerciseVerifyFilter);

  const items = useMemo(() => {
    if (pendingView) return exercisePendingItems(draft, exercise);
    const keep = keysUnderNode(draft, selectedKey);
    return (exercise?.items ?? [])
      .filter((item) => !keep || keep.has(`${POINT_KEY_PREFIX}${item.parent_id ?? ''}`))
      .filter((item) => verifyFilter === null || exerciseVerifyOf(item) === verifyFilter);
  }, [draft, selectedKey, exercise, pendingView, verifyFilter]);

  const ordered = useMemo(() => items.slice().sort((a, b) => {
    const page = (a.page_start ?? Number.MAX_SAFE_INTEGER) - (b.page_start ?? Number.MAX_SAFE_INTEGER);
    if (page !== 0) return page;
    return a.item_no.localeCompare(b.item_no, 'zh-Hans-CN', { numeric: true });
  }), [items]);
  const displayNos = useMemo(() => exerciseDisplayNumbers(draft, exercise), [draft, exercise]);

  return (
    <div data-testid="exercise-pane" style={{ paddingRight: 6 }}>
      {ordered.map((item) => (
        <ExerciseBox key={item.node_id} item={item} displayNo={displayNos.get(item.node_id) ?? item.item_no} />
      ))}
    </div>
  );
}

/**
 * 右栏＝详情（2026-11-16 用户令：就这些按钮）：① 习题集类别标签；② 《重新生成目录》按钮
 * （弹窗二选一：自动生成＝整本目录批；手动选择生成＝选一本本课程教材或「不匹配目录（独立梳理）」）；
 * ③ 章名（未选中＝整册）与勾选计数；④ 三枚操作钮——审核成功／重新梳理／整章重新梳理。
 */
function ExerciseSidePane() {
  const domains = useKpReviewStore((s) => s.domains);
  const domainId = useKpReviewStore((s) => s.domainId);
  const courseId = useKpReviewStore((s) => s.courseId);
  const bookId = useKpReviewStore((s) => s.bookId);
  const draft = useKpReviewStore((s) => s.draft);
  const exercise = useKpReviewStore((s) => s.exercise);
  const selectedKey = useKpReviewStore((s) => s.selectedKey);
  const targetId = useKpReviewStore((s) => s.exerciseTargetId);
  const selectedCount = useKpReviewStore((s) => s.exerciseSelected.length);
  const selectScope = useKpReviewStore((s) => s.exerciseSelectScope);
  const inFlightBatch = useKpReviewStore((s) => s.inFlightBatch);
  const job = useKpReviewStore((s) => s.job);
  const setTarget = useKpReviewStore((s) => s.setExerciseTarget);
  const outline = useKpReviewStore((s) => s.submitExerciseOutline);
  const curate = useKpReviewStore((s) => s.submitExerciseCuration);
  const confirmSelection = useKpReviewStore((s) => s.confirmExerciseSelection);
  const selectItems = useKpReviewStore((s) => s.selectExerciseItems);
  const setSelectScope = useKpReviewStore((s) => s.setExerciseSelectScope);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogMode, setDialogMode] = useState<'auto' | 'manual'>('auto');
  const [dialogTarget, setDialogTarget] = useState('');

  const course = domains.find((row) => row.domain_id === domainId)
    ?.courses.find((row) => row.course_id === courseId) ?? null;
  const textbooks = textbooksOf(course);
  const busy = job?.phase === 'running' || Boolean(inFlightBatch);
  const effectiveTarget = targetId !== null ? targetId : (exercise?.target_book_id ?? '');
  const kind = exerciseSolutionKindOf(exercise, effectiveTarget);

  const chapterRow = selectedKey ? draft.find((row) => row.key === selectedKey) : undefined;
  // 与左栏同一枚清洗：库里目录行带引导点与页尾时，详情也只显示净名
  const chapterName = chapterRow ? outlineDisplayTitles(chapterRow.name).join(' ') : '整册';

  const openDialog = () => {
    setDialogMode('auto');
    setDialogTarget(effectiveTarget);
    setDialogOpen(true);
  };
  const submitDialog = () => {
    setDialogOpen(false);
    if (dialogMode === 'auto') void outline();
    else void setTarget(dialogTarget);
  };

  return (
    <div data-testid="exercise-side" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <Tag
        data-testid="exercise-kind"
        data-kind={kind}
        color={kind === 'companion' ? 'blue' : 'default'}
        style={{ alignSelf: 'flex-start' }}
      >
        {EXERCISE_SOLUTION_KIND_LABEL[kind]}
      </Tag>
      {/* 纵向 flex 默认拉伸子项：显式按内容宽收，尺寸与下方三枚操作钮同档 */}
      <Button
        size="small"
        data-testid="exercise-outline"
        style={{ alignSelf: 'flex-start' }}
        disabled={busy || !bookId}
        onClick={openDialog}
      >
        重新生成目录
      </Button>
      <div data-testid="exercise-chapter" style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 4 }}>
        <Text strong style={{ fontSize: 13 }}>{chapterName}</Text>
        {/* 范围下拉（2026-11-24 用户令）：快捷勾选按本章（默认）或全本取题，章名与计数同一把范围尺 */}
        <Select
          aria-label="勾选范围"
          data-testid="exercise-select-scope"
          value={selectScope}
          size="small"
          style={{ width: 72 }}
          disabled={busy || !bookId}
          onChange={(value: ExerciseSelectScope) => setSelectScope(value)}
          options={EXERCISE_SCOPE_OPTIONS}
        />
        <Text type="secondary" style={{ fontSize: 12 }}>已选 {selectedCount} 题</Text>
      </div>
      <Space size={4} wrap data-testid="exercise-quick-select">
        {EXERCISE_QUICK_SELECT.map(({ preset, label }) => (
          <Button
            key={preset}
            size="small"
            data-testid={`exercise-quick-${preset}`}
            disabled={busy || !bookId}
            onClick={() => selectItems(preset)}
          >
            {label}
          </Button>
        ))}
      </Space>
      <Space size={8} wrap>
        <Button
          size="small"
          type="primary"
          data-testid="exercise-confirm"
          disabled={busy || !bookId}
          onClick={() => void confirmSelection()}
        >
          审核成功
        </Button>
        <Button
          size="small"
          data-testid="exercise-recurate"
          disabled={busy || !bookId}
          onClick={() => void curate('selected')}
        >
          重新梳理
        </Button>
        <Button
          size="small"
          data-testid="exercise-recurate-chapter"
          disabled={busy || !bookId || !chapterRow}
          onClick={() => void curate('chapter')}
        >
          整章重新梳理
        </Button>
      </Space>
      {dialogOpen && (
        <Modal
          open
          title="重新生成目录"
          okText={dialogMode === 'auto' ? '自动生成' : '选定目录'}
          cancelText="取消"
          onOk={submitDialog}
          onCancel={() => setDialogOpen(false)}
          destroyOnHidden
        >
          <div data-testid="exercise-outline-dialog" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <Radio.Group value={dialogMode} onChange={(event) => setDialogMode(event.target.value)}>
              <Radio data-testid="exercise-outline-auto" value="auto">自动生成</Radio>
              <Radio data-testid="exercise-outline-manual" value="manual">手动选择生成</Radio>
            </Radio.Group>
            {dialogMode === 'manual' && (
              <Select
                aria-label="手动选择目录"
                data-testid="exercise-target"
                style={{ width: '100%' }}
                value={dialogTarget}
                onChange={(value: string) => setDialogTarget(value)}
                options={[
                  { value: '', label: '不匹配目录（独立梳理）' },
                  ...textbooks.map((book) => ({ value: book.book_id, label: book.label })),
                ]}
              />
            )}
          </div>
        </Modal>
      )}
    </div>
  );
}

export default function KpReview() {
  const [searchParams] = useSearchParams();
  const error = useKpReviewStore((s) => s.error);
  const notice = useKpReviewStore((s) => s.notice);
  const bookKind = useKpReviewStore((s) => s.bookKind);

  useEffect(() => {
    void useKpReviewStore.getState().enter({
      domain: searchParams.get('domain') ?? undefined,
      course: searchParams.get('course') ?? undefined,
      book: searchParams.get('book') ?? undefined,
    });
    // 离屏即停表：定时器留着会把「解析完成」那句弹窗弹在别的屏上
    return () => useKpReviewStore.getState().dismissJob();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div
      style={{
        padding: '12px 12px 0', height: 'calc(100dvh - 56px)', boxSizing: 'border-box',
        display: 'flex', flexDirection: 'column', minHeight: 0,
      }}
    >
      <div data-testid="title-row" style={{ marginBottom: 6 }}>
        <Title level={2} style={{ margin: 0 }}>知识点梳理</Title>
      </div>
      <PickerRow />
      <ActionRow />
      {error && (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 8 }}
          message="梳理屏数据不可达"
          description={`${error}。其他界面不受影响，稍后点「刷新」再试。`}
        />
      )}
      {notice && <Alert data-testid="notice" type="info" showIcon style={{ marginBottom: 8 }} message={notice} />}
      <Splitter style={{ marginTop: 4, flex: '1 1 0%', minHeight: 0, height: 'auto' }}>
        <Splitter.Panel defaultSize={OUTLINE_DEFAULT_PX} min={OUTLINE_MIN_PX} max="50%">
          <Card size="small" title="目录" data-testid="outline-card" style={paneInPanelStyle}>
            <OutlinePane />
          </Card>
        </Splitter.Panel>
        {bookKind === 'exercise' ? (
          <>
            <Splitter.Panel defaultSize={BODY_DEFAULT_PX} min={BODY_MIN_PX}>
              <Card size="small" title="正文" data-testid="exercise-card" style={{ ...paneInPanelStyle, minWidth: 0 }}>
                <ExercisePane />
              </Card>
            </Splitter.Panel>
            <Splitter.Panel
              defaultSize={DETAIL_DEFAULT_PX}
              min={DETAIL_MIN_PX}
              collapsible={{ start: true, end: true, showCollapsibleIcon: true }}
            >
              <Card size="small" title="详情" data-testid="exercise-side-card" style={paneInPanelStyle}>
                <ExerciseSidePane />
              </Card>
            </Splitter.Panel>
          </>
        ) : (
          <>
            <Splitter.Panel defaultSize={BODY_DEFAULT_PX} min={BODY_MIN_PX}>
              <BodyPane />
            </Splitter.Panel>
            <Splitter.Panel
              defaultSize={DETAIL_DEFAULT_PX}
              min={DETAIL_MIN_PX}
              collapsible={{ start: true, end: true, showCollapsibleIcon: true }}
            >
              <Card size="small" title="知识点详情" data-testid="detail-card" style={paneInPanelStyle}>
                <DetailPane />
              </Card>
            </Splitter.Panel>
          </>
        )}
      </Splitter>
    </div>
  );
}
