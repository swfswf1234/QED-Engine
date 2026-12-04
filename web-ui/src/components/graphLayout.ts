/**
 * 知识探索·领域层横向知识图谱布局纯函数
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md「口径」表
 * （用户 2026-12-04 逐条裁决；设计档 knowledge-point-exploration-ui.md 的森林版式已弃用，待收口时大改）
 *
 * 版式＝「X 轴＝先修拓扑深度 × Y 轴＝学习方向泳道」：
 * - 列＝深度：无先修＝0，否则 1＋先修最大深度；从左到右由浅入深，每条先修边必从左列指向右列
 * - 泳道＝学习方向：一条方向一条水平带，方向之间互不压叠；节点只落在自己方向的泳道内
 * - 连线＝直角折线：每条边在「源列右缘 → 目标列左缘」的列间隙里占一条独立垂直通道，同间隙通道互不重叠
 * - 确定性：同输入同坐标（无随机源、无时间因子）
 *
 * 渲染层不做几何决策：坐标、尺寸、通道位置全部由本函数给出。
 */
import type { StarCourseNode, StarMapDomain, StarMapEdge } from '../api/learn';

/** 学习方向色板：同一明度/饱和度、相邻色相，暖白底上可读（用户定：相似但不同） */
export const GRAPH_LANES = ['#4a7c9b', '#9b6b4a', '#5b8c5a', '#8a5b9b', '#9b8a4a'] as const;

/** 节点高度（恒定，行距由泳道内堆叠拉开） */
export const GRAPH_NODE_H = 34;
/** 同一泳道内相邻节点的净间隙 */
const NODE_GAP = 14;
/** 泳道上下内边距 */
const LANE_PAD = 20;
/** 泳道顶部名称带占位高 */
const LANE_HEAD = 26;
/** 相邻泳道的净间隙 */
const LANE_GAP = 22;
/** 一条连线通道的宽度（列间隙按通道数撑开） */
const CHANNEL_W = 11;
/** 列间隙两侧的留白 */
const CHANNEL_PAD = 18;
/** 画布左右边距 */
const MARGIN_X = 44;
/** 画布上下边距 */
const MARGIN_Y = 34;
/** 节点宽度上下限（按编号＋名称估宽后夹取） */
const NODE_W_MIN = 132;
const NODE_W_MAX = 214;
/** 拉丁字母/数字按半宽计（课名以中文为主，混排时不必精确） */
const NARROW_CHAR_RATIO = 0.56;

export interface GraphNode {
  id: string;
  name: string;
  /** 编号（课程 id 前缀＋序号，渲染层显示用） */
  tag: string;
  track: string;
  /** 左上角坐标（画布坐标系） */
  x: number;
  y: number;
  w: number;
  h: number;
  /** 所在深度列（0 起） */
  col: number;
  /** 先修拓扑深度 */
  depth: number;
  stage: string;
  /** 先修课程名（悬停卡用，几何无关） */
  prerequisites: string[];
  /** 课程叙述（悬停卡用，几何无关） */
  description: string;
  /** 整理度：已整理知识点数 */
  kpTotal: number;
  /** 方向色（渲染层画节点左色条） */
  color: string;
}

export interface GraphLane {
  name: string;
  kind: string;
  summary: string;
  x: number;
  y: number;
  w: number;
  h: number;
  color: string;
}

export interface GraphEdge {
  from: string;
  to: string;
  /** 源节点所在列（通道落在该列右侧的间隙里） */
  fromCol: number;
  toCol: number;
  /** 通道 x（列间隙内的独立垂直通道） */
  cx: number;
  /** 跨方向边：渲染层画虚线且更淡 */
  cross: boolean;
  color: string;
}

export interface GraphLayout {
  width: number;
  height: number;
  /** 各深度列的左缘 x */
  colX: number[];
  /** 各深度列的宽度 */
  colW: number[];
  lanes: GraphLane[];
  nodes: GraphNode[];
  edges: GraphEdge[];
}

/** 文本估宽：CJK 满宽、拉丁窄宽 */
function textWidth(text: string, fontSize: number): number {
  let width = 0;
  for (const ch of text ?? '') {
    width += ch.charCodeAt(0) > 0x2e80 ? fontSize : fontSize * NARROW_CHAR_RATIO;
  }
  return Math.ceil(width);
}

/** 节点宽度＝编号宽＋名称宽＋固定占位，夹在上下限内 */
export function graphNodeWidth(tag: string, name: string): number {
  return Math.max(NODE_W_MIN, Math.min(NODE_W_MAX, textWidth(tag, 9) + textWidth(name, 12.5) + 54));
}

/** 课程编号：course_id 首段大写前两位＋序号（`math_analysis` + 0 → `MA-00`） */
export function courseTag(course: StarCourseNode): string {
  const head = course.course_id.split('_')[0].toUpperCase().slice(0, 2);
  const order = course.sort_order ?? 0;
  return `${head}-${String(order).padStart(2, '0')}`;
}

/**
 * 先修拓扑深度：无先修＝0，否则 1＋先修最大深度。
 * 环按断环处理（回访中的节点记 0 层），保证纯函数一定收敛。
 */
function depthsOf(ids: string[], prereqs: Map<string, string[]>): Map<string, number> {
  const memo = new Map<string, number>();
  const walking = new Set<string>();
  const resolve = (id: string): number => {
    const cached = memo.get(id);
    if (cached !== undefined) return cached;
    if (walking.has(id)) return 0;
    walking.add(id);
    let depth = 0;
    for (const pre of prereqs.get(id) ?? []) depth = Math.max(depth, resolve(pre) + 1);
    walking.delete(id);
    memo.set(id, depth);
    return depth;
  };
  for (const id of ids) resolve(id);
  return memo;
}

function emptyLayout(): GraphLayout {
  return { width: 0, height: 0, colX: [], colW: [], lanes: [], nodes: [], edges: [] };
}

export function graphLayout(
  domain: StarMapDomain | null | undefined,
  edges: StarMapEdge[],
): GraphLayout {
  const tracks = (domain?.tracks ?? []).filter((t) => t.courses.length > 0);
  if (tracks.length === 0) return emptyLayout();

  // 课程索引与先修表（只认两端都在本领域内的边；自指丢弃）
  const courseById = new Map<string, StarCourseNode>();
  const trackOfCourse = new Map<string, string>();
  for (const t of tracks) {
    for (const c of t.courses) {
      courseById.set(c.course_id, c);
      trackOfCourse.set(c.course_id, t.track);
    }
  }
  const prereqs = new Map<string, string[]>();
  for (const id of courseById.keys()) prereqs.set(id, []);
  const pairs: { from: string; to: string }[] = [];
  for (const e of edges) {
    if (e.from === e.to) continue;
    if (!prereqs.has(e.from) || !prereqs.has(e.to)) continue;
    pairs.push({ from: e.from, to: e.to });
    prereqs.get(e.to)!.push(e.from);
  }

  // 深度列：稠密化后从 0 起
  const depths = depthsOf([...courseById.keys()], prereqs);
  const depthValues = [...new Set([...depths.values()])].sort((a, b) => a - b);
  const colOfDepth = new Map(depthValues.map((d, i) => [d, i]));
  const colOfCourse = (id: string) => colOfDepth.get(depths.get(id) ?? 0) ?? 0;

  // 泳道序：main 优先 → 课程数降序 → 名字典序（与原型一致）
  const ordered = [...tracks].sort((a, b) => {
    const aMain = a.kind === 'main' ? 0 : 1;
    const bMain = b.kind === 'main' ? 0 : 1;
    return aMain - bMain || b.courses.length - a.courses.length || a.track.localeCompare(b.track, 'zh');
  });
  const colorOfTrack = new Map(ordered.map((t, i) => [t.track, GRAPH_LANES[i % GRAPH_LANES.length]]));

  // 泳道高度＝该方向在任一深度列里的最多节点数
  const perLaneCol = new Map<string, Map<number, StarCourseNode[]>>();
  for (const t of ordered) {
    const per = new Map<number, StarCourseNode[]>();
    for (const c of t.courses) {
      const col = colOfCourse(c.course_id);
      const list = per.get(col);
      if (list) list.push(c);
      else per.set(col, [c]);
    }
    perLaneCol.set(t.track, per);
  }

  // 列宽＝该列最宽节点；列间隙＝该间隙的边数 × 通道宽
  const colW = depthValues.map((_, col) => {
    const inCol = [...courseById.values()].filter((c) => colOfCourse(c.course_id) === col);
    return Math.max(...inCol.map((c) => graphNodeWidth(courseTag(c), c.name)));
  });
  const gapEdges = new Map<number, { from: string; to: string }[]>();
  for (const p of pairs) {
    const gap = colOfCourse(p.from);
    const list = gapEdges.get(gap);
    if (list) list.push(p);
    else gapEdges.set(gap, [p]);
  }
  const colX: number[] = [];
  let cursorX = MARGIN_X;
  depthValues.forEach((_, col) => {
    colX.push(cursorX);
    const gapCount = gapEdges.get(col)?.length ?? 0;
    const gapW = Math.max(1, gapCount) * CHANNEL_W + CHANNEL_PAD * 2;
    cursorX += colW[col] + gapW;
  });
  const width = cursorX - (gapEdges.get(depthValues.length - 1) ? 0 : 0) + MARGIN_X;

  // 节点落位：泳道自上而下，泳道内按深度列自左向右、同列自上而下
  const nodes: GraphNode[] = [];
  const lanes: GraphLane[] = [];
  let cursorY = MARGIN_Y;
  for (const t of ordered) {
    const per = perLaneCol.get(t.track)!;
    const maxRows = Math.max(1, ...[...per.values()].map((list) => list.length));
    const laneH = LANE_HEAD + LANE_PAD * 2 + maxRows * (GRAPH_NODE_H + NODE_GAP) - NODE_GAP;
    const color = colorOfTrack.get(t.track)!;
    lanes.push({
      name: t.track, kind: t.kind, summary: t.summary ?? '',
      x: MARGIN_X - 24, y: cursorY, w: width - (MARGIN_X - 24) * 2, h: laneH, color,
    });
    for (const [col, list] of per) {
      const sorted = [...list].sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0)
        || a.course_id.localeCompare(b.course_id));
      sorted.forEach((c, row) => {
        const tag = courseTag(c);
        const w = graphNodeWidth(tag, c.name);
        nodes.push({
          id: c.course_id,
          name: c.name,
          tag,
          track: t.track,
          x: colX[col] + (colW[col] - w) / 2,
          y: cursorY + LANE_HEAD + LANE_PAD + row * (GRAPH_NODE_H + NODE_GAP),
          w,
          h: GRAPH_NODE_H,
          col,
          depth: depths.get(c.course_id) ?? 0,
          stage: c.stage ?? '',
          prerequisites: (prereqs.get(c.course_id) ?? [])
            .map((id) => courseById.get(id)?.name ?? id),
          description: c.description ?? '',
          kpTotal: c.kp_total ?? c.kp_confirmed ?? 0,
          color,
        });
      });
    }
    cursorY += laneH + LANE_GAP;
  }
  const height = cursorY - LANE_GAP + MARGIN_Y;

  // 通道分配：同一间隙内，同向边占内侧（靠左）、跨向边占外侧（靠右）；组内按源 y → 目标 y
  const nodeById = new Map(nodes.map((n) => [n.id, n]));
  const routed: GraphEdge[] = [];
  for (const [gap, list] of gapEdges) {
    const items = list
      .map((p) => ({ p, src: nodeById.get(p.from), dst: nodeById.get(p.to) }))
      .filter((o): o is { p: { from: string; to: string }; src: GraphNode; dst: GraphNode } =>
        Boolean(o.src && o.dst));
    items.sort((a, b) => {
      const ca = a.src.track !== a.dst.track ? 1 : 0;
      const cb = b.src.track !== b.dst.track ? 1 : 0;
      if (ca !== cb) return ca - cb;
      return a.src.y - b.src.y || a.dst.y - b.dst.y;
    });
    const gapStart = colX[gap] + colW[gap] + CHANNEL_PAD;
    items.forEach((o, i) => {
      routed.push({
        from: o.p.from,
        to: o.p.to,
        fromCol: o.src.col,
        toCol: o.dst.col,
        cx: gapStart + i * CHANNEL_W + CHANNEL_W / 2,
        cross: o.src.track !== o.dst.track,
        color: o.dst.color,
      });
    });
  }

  return { width, height, colX, colW, lanes, nodes, edges: routed };
}
