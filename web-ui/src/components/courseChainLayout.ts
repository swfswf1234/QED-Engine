/**
 * 知识探索·课程层章节链布局纯函数
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md「口径」表
 * （用户 2026-12-04 逐条裁决）
 *
 * 版式＝「章从左到右成一条链 × 章内知识点从上到下」：
 * - 章链：按 `meta.unit_id` 序号（U1→U12）升序排成一条线，当前梳理是线性关系；缺 unit_id 的章排在末尾
 * - 章内：知识点按学习顺序（`order_hint` 升序 → 名称码点）自上而下堆叠
 * - 默认折叠：未展开的章只有章头高度，不产出知识点节点；展开态高度＝章头＋行数×行高
 * - 不画连线（用户裁决）：知识点关系只进悬停卡
 * - 确定性：同输入同坐标
 *
 * 渲染层不做几何决策：坐标、尺寸全部由本函数给出。
 */
import type { KnowledgePoint } from '../api/learn';

/** 章头高度（章名带） */
export const CHAIN_HEAD_H = 44;
/** 知识点行高（节点高＋行间隙） */
export const CHAIN_ROW_H = 44;
/** 知识点节点高度 */
export const CHAIN_NODE_H = 34;
/** 章框内边距 */
const CHAIN_PAD = 14;
/** 章框内知识点左右留白 */
const NODE_INSET = 16;
/** 相邻章框的净间隙 */
const CHAIN_GAP = 56;
/** 画布边距 */
const MARGIN = 44;
/** 章框宽度上下限 */
const CH_W_MIN = 216;
const CH_W_MAX = 320;
/** 拉丁字母/数字按半宽计 */
const NARROW_CHAR_RATIO = 0.56;

export interface ChainChapter {
  id: string;
  name: string;
  /** 单元编号（`meta.unit_id`，如 `U1`） */
  unit: string;
  summary: string;
  x: number;
  y: number;
  w: number;
  h: number;
  folded: boolean;
  /** 该章知识点数（章头显示用） */
  count: number;
}

export interface ChainNode {
  id: string;
  name: string;
  unit: string;
  chapter: string;
  x: number;
  y: number;
  w: number;
  h: number;
  summary: string;
  /** 关系（悬停卡用；本层不画线） */
  relations: { kind: string; target: string }[];
}

export interface ChainLayout {
  width: number;
  height: number;
  chapters: ChainChapter[];
  nodes: ChainNode[];
  /** 恒为空：本层不画连线（保留键以与领域层同形） */
  edges: never[];
}

/** 文本估宽：CJK 满宽、拉丁窄宽 */
function textWidth(text: string, fontSize: number): number {
  let width = 0;
  for (const ch of text ?? '') {
    width += ch.charCodeAt(0) > 0x2e80 ? fontSize : fontSize * NARROW_CHAR_RATIO;
  }
  return Math.ceil(width);
}

/** `unit_id` 序号：U1→1；缺位或非 U 开头→排末尾（999） */
function unitOrder(unit: string): number {
  const matched = /^U(\d+)$/i.exec(String(unit ?? '').trim());
  return matched ? parseInt(matched[1], 10) : 999;
}

function metaUnit(row: KnowledgePoint): string {
  const meta = row.meta as Record<string, unknown> | undefined;
  const unit = meta?.unit_id;
  return typeof unit === 'string' ? unit : '';
}

function metaRelations(row: KnowledgePoint): { kind: string; target: string }[] {
  const meta = row.meta as Record<string, unknown> | undefined;
  const raw = meta?.relations;
  if (!Array.isArray(raw)) return [];
  const out: { kind: string; target: string }[] = [];
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue;
    const kind = (item as Record<string, unknown>).kind;
    const target = (item as Record<string, unknown>).target;
    if (typeof kind === 'string' && typeof target === 'string') out.push({ kind, target });
  }
  return out;
}

function emptyLayout(): ChainLayout {
  return { width: 0, height: 0, chapters: [], nodes: [], edges: [] };
}

/** 学习顺序键：order_hint 升序；缺位排到末尾 */
function orderKey(row: KnowledgePoint): number {
  return row.order_hint ?? Number.MAX_SAFE_INTEGER;
}

/**
 * @param rows 主表行（outline＝目录节点，point＝知识点）
 * @param open 已展开的章 id 集合（未在集合内的章默认折叠）
 *
 * 章＝depth=1（无父）的 outline；章内条目＝depth=2 的节 + 直接挂在章下的 point。
 * 挂在节下的 point 不进图（节不再下钻）。
 */
export function courseChainLayout(
  rows: KnowledgePoint[],
  open: Record<string, boolean>,
): ChainLayout {
  const outlines = rows.filter((r) => r.node_kind === 'outline');
  const points = rows.filter((r) => r.node_kind === 'point');
  // 章＝无父的目录节点（depth=1）；节＝有父的目录节点（depth=2），收进所属章
  const chapterRows = outlines.filter((r) => !r.parent_kp_id);
  const sectionRows = outlines.filter((r) => Boolean(r.parent_kp_id));
  if (chapterRows.length === 0) return emptyLayout();

  // 章链：有 unit_id 的按 unit_id 序号升序，其余按 order_hint；两类不交叉比较（避免序号空间混用错排）
  const ordered = [...chapterRows].sort((a, b) => {
    const ua = unitOrder(metaUnit(a));
    const ub = unitOrder(metaUnit(b));
    if (ua !== ub) {
      if (ua === 999 || ub === 999) return ua === 999 ? 1 : -1;
      return ua - ub;
    }
    return orderKey(a) - orderKey(b) || a.name.localeCompare(b.name, 'zh');
  });

  const chapters: ChainChapter[] = [];
  const nodes: ChainNode[] = [];
  let cursorX = MARGIN;
  let maxBottom = 0;

  for (const outline of ordered) {
    // 章内条目＝节 + 直接挂在章下的知识点，统一按学习顺序排
    const kids = [...sectionRows, ...points]
      .filter((k) => k.parent_kp_id === outline.kp_id)
      .sort((a, b) => orderKey(a) - orderKey(b) || a.name.localeCompare(b.name, 'zh'));
    const unit = metaUnit(outline) || String(outline.order_hint ?? '');
    const nameW = textWidth(outline.name, 13) + textWidth(unit, 9) + 60;
    const kidW = kids.length > 0
      ? Math.max(...kids.map((k) => textWidth(k.name, 12) + 44))
      : 0;
    const w = Math.max(CH_W_MIN, Math.min(CH_W_MAX, Math.max(nameW, kidW) + NODE_INSET * 2));
    const folded = !open[outline.kp_id];
    const h = folded ? CHAIN_HEAD_H : CHAIN_HEAD_H + kids.length * CHAIN_ROW_H + CHAIN_PAD;
    chapters.push({
      id: outline.kp_id,
      name: outline.name,
      unit,
      summary: outline.summary ?? '',
      x: cursorX,
      y: MARGIN,
      w,
      h,
      folded,
      count: kids.length,
    });
    maxBottom = Math.max(maxBottom, MARGIN + h);
    if (!folded) {
      kids.forEach((kid, i) => {
        nodes.push({
          id: kid.kp_id,
          name: kid.name,
          unit: metaUnit(kid) || unit,
          chapter: outline.kp_id,
          x: cursorX + NODE_INSET,
          y: MARGIN + CHAIN_HEAD_H + i * CHAIN_ROW_H,
          w: w - NODE_INSET * 2,
          h: CHAIN_NODE_H,
          summary: kid.summary ?? '',
          relations: metaRelations(kid),
        });
      });
    }
    cursorX += w + CHAIN_GAP;
  }

  return {
    width: cursorX - CHAIN_GAP + MARGIN,
    height: maxBottom + MARGIN,
    chapters,
    nodes,
    edges: [],
  };
}
