/**
 * 课程知识点·层级星图渲染（REQ-113 W3，设计稿 A §9 七审改判 2026-10-15；REQ-165 W6 关系边）
 * - 与领域星图同一套语汇，画在同一暗色星空层上：**章节＝虚框容器**（roundRect＋dashed 描边＋
 *   近透明填充＋框内顶部名称带，画法对齐 §7 轨迹列框），**框内条目＝发光圆点＋常驻名称标签**
 * - 归属由虚框几何承载：**归属不画线**；知识点间关系按 `meta.relations` 画有向边
 *   （先修＝实线带箭头，其余 kind＝虚线），边图元只来自关系数据
 * - 几何决策只在 kpTreeLayout.ts，本组件只按布局画图
 * - 单元编号只写进名称带（`U1 · 名称`），无编号的目录行只显名称
 * - 悬停三类语义：虚框＝章节信息（名称＋摘要＋关系）、条目＝知识点信息（名称＋摘要＋关系）、
 *   关系边＝关系类型；摘要为空只显名称；来源锚计数／四分类／下辖计数都不进提示；点击不跳页
 * - 取景：数据坐标＝像素（两个不可见的角点锚住 ECharts 的 view 套满系数＝1），
 *   两轴套满比若偏离 1 仍由 symbolSize 的 y 分量补偿（KP_CANVAS_PAD 与布局常量同源）
 * - 两套配色：`dark`（缺省，探索面星空层）与 `light`（合并弹窗白底蓝框面板，REQ-166）；
 *   几何与提示语义两套一致，只换色
 */
import { useMemo } from 'react';
import type { EChartsCoreOption } from 'echarts/core';
import EChart from './EChart';
import {
  KP_CANVAS_PAD, KP_NAME_BAND_H, KP_RELATION_KINDS,
  type KpLinkNode, type KpRelationKind, type KpRelationView, type KpTreeLayout,
} from './kpTreeLayout';

/** 取景锚 id：只为把数据坐标钉成像素，不是知识点 */
const FRAME_MIN_ID = 'kp-frame-min';
const FRAME_MAX_ID = 'kp-frame-max';

/** 星图主题：`dark`＝探索面星空层（缺省）；`light`＝合并弹窗的白底蓝框面板（REQ-166） */
export type KpGraphTheme = 'dark' | 'light';

interface KpPalette {
  box: string;
  boxFill: string;
  boxGlow: string;
  itemFill: string;
  itemRing: string;
  itemGlow: string;
  label: string;
  title: string;
  textBorder: string;
  linkSolid: string;
  linkDashed: string;
  emphasis: string;
  tooltipBg: string;
  tooltipBorder: string;
  tooltipText: string;
  tooltipMuted: string;
}

const PALETTES: Record<KpGraphTheme, KpPalette> = {
  dark: {
    box: '#7fd1ff',
    boxFill: 'rgba(255, 255, 255, 0.02)',
    boxGlow: 'rgba(127, 209, 255, 0.35)',
    itemFill: '#6f9bff',
    itemRing: 'rgba(200, 220, 255, 0.6)',
    itemGlow: 'rgba(111, 155, 255, 0.55)',
    label: '#dbe6ff',
    title: '#f4f8ff',
    textBorder: 'rgba(4, 8, 22, 0.9)',
    linkSolid: 'rgba(143, 211, 255, 0.75)',
    linkDashed: 'rgba(169, 189, 227, 0.5)',
    emphasis: '#ffffff',
    tooltipBg: 'rgba(12, 20, 40, 0.92)',
    tooltipBorder: 'rgba(127, 209, 255, 0.5)',
    tooltipText: '#f4f8ff',
    tooltipMuted: '#a9bde3',
  },
  light: {
    box: '#1677ff',
    boxFill: 'rgba(22, 119, 255, 0.04)',
    boxGlow: 'rgba(22, 119, 255, 0.18)',
    itemFill: '#1677ff',
    itemRing: 'rgba(255, 255, 255, 0.95)',
    itemGlow: 'rgba(22, 119, 255, 0.35)',
    label: '#1d3557',
    title: '#0b2b5c',
    textBorder: 'rgba(255, 255, 255, 0.92)',
    linkSolid: 'rgba(22, 119, 255, 0.7)',
    linkDashed: 'rgba(70, 110, 180, 0.45)',
    emphasis: '#0b2b5c',
    tooltipBg: '#ffffff',
    tooltipBorder: '#1677ff',
    tooltipText: '#1d3557',
    tooltipMuted: '#5b6f95',
  },
};

/** 关系类型的中文标签（悬停与关系边提示同源；闭集顺序即提示行顺序） */
export const KP_RELATION_LABELS: Record<KpRelationKind, string> = {
  prerequisite: '先修',
  feedback: '回馈',
  parallel: '并列',
  application: '应用',
};

/** 提示框走 HTML 渲染：名称与摘要有书目原文，转义后再拼 */
const escapeHtml = (value: string) =>
  value.replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch] as string);

interface KpGraphDatum {
  id: string;
  name: string;
  x: number;
  y: number;
  symbol: string;
  symbolSize: [number, number];
  kind: 'frame' | 'box' | 'item';
  summary: string;
  relations: KpRelationView[];
  itemStyle: Record<string, unknown>;
  label: Record<string, unknown>;
  emphasis?: Record<string, unknown>;
}

/** 关系行：按闭集顺序分组，每组一行「先修：A、B」；无关系不出空行 */
function relationLines(relations: KpRelationView[], muted: string): string {
  if (relations.length === 0) return '';
  const groups = new Map<KpRelationKind, string[]>(
    KP_RELATION_KINDS.map((kind) => [kind, []]),
  );
  for (const rel of relations) groups.get(rel.kind)?.push(rel.label);
  const rows = KP_RELATION_KINDS
    .filter((kind) => (groups.get(kind) ?? []).length > 0)
    .map((kind) => `<div>${KP_RELATION_LABELS[kind]}：${groups.get(kind)!.map(escapeHtml).join('、')}</div>`);
  return `<div style="margin-top:4px;color:${muted}">${rows.join('')}</div>`;
}

/** 虚框与条目的悬停都只给学习者：名称＋摘要＋关系（摘要与关系空则只显名称） */
function nodeTooltip(d: KpGraphDatum, mutable: string): string {
  if (d.kind === 'frame') return '';
  const title = `<b>${escapeHtml(d.name)}</b>`;
  const summary = d.summary
    ? `<div style="max-width:420px;white-space:pre-wrap">${escapeHtml(d.summary)}</div>`
    : '';
  return `${title}${summary}${relationLines(d.relations, mutable)}`;
}

function edgeTooltip(link: KpLinkNode): string {
  return KP_RELATION_LABELS[link.kind] ?? '';
}

export interface KpTreeCanvas {
  width: number;
  height: number;
  /**
   * 两轴套满比（ECharts 把节点坐标矩形拉平到画布内框，内框＝画布 − 2×KP_CANVAS_PAD）：
   * 布局按内容区实测宽出图、画布按同一留白外扩，故常态为 1；偏离 1 时圆点与框高都要补偿，
   * 否则发光圆点被拉成椭圆。
   */
  aspect: number;
}

/** 画布尺寸与两轴套满比（内容尺寸外扩留白；几何仍全部取布局原值） */
export function kpTreeCanvas(layout: KpTreeLayout): KpTreeCanvas {
  const width = layout.width + 2 * KP_CANVAS_PAD;
  const height = layout.height + 2 * KP_CANVAS_PAD;
  const scaleX = layout.width > 0 ? (width - 2 * KP_CANVAS_PAD) / layout.width : 1;
  const scaleY = layout.height > 0 ? (height - 2 * KP_CANVAS_PAD) / layout.height : 1;
  return { width, height, aspect: scaleY > 0 ? scaleX / scaleY : 1 };
}

export function buildKpTreeOption(
  layout: KpTreeLayout,
  aspect: number = 1,
  theme: KpGraphTheme = 'dark',
): EChartsCoreOption {
  const palette = PALETTES[theme];
  const frames: KpGraphDatum[] = [
    { x: 0, y: 0, id: FRAME_MIN_ID },
    { x: layout.width, y: layout.height, id: FRAME_MAX_ID },
  ].map(({ x, y, id }) => ({
    id,
    name: '',
    x,
    y,
    symbol: 'circle',
    symbolSize: [0, 0],
    kind: 'frame',
    summary: '',
    relations: [],
    itemStyle: { color: 'rgba(0, 0, 0, 0)', opacity: 0 },
    label: { show: false },
    emphasis: { disabled: true },
  }));

  const boxes: KpGraphDatum[] = layout.boxes.map((b) => ({
    id: b.id,
    name: b.name,
    x: b.x,
    y: b.y,
    symbol: 'roundRect',
    symbolSize: [b.w, b.h * aspect],
    kind: 'box',
    summary: b.summary,
    relations: b.relations,
    itemStyle: {
      // 虚框只作容器：不铺不透明白底，也不铺浅色卡
      color: palette.boxFill,
      borderColor: palette.box,
      borderWidth: 1.3,
      borderType: 'dashed',
      opacity: 0.72,
      shadowBlur: 12,
      shadowColor: palette.boxGlow,
    },
    label: {
      show: true,
      position: 'inside',
      // 顶部名称带：由框中心上移到名称带中线
      offset: [0, -(b.h * aspect) / 2 + (KP_NAME_BAND_H * aspect) / 2],
      formatter: b.badge ? `${b.badge} · ${b.name}` : b.name,
      color: palette.title,
      fontSize: 15,
      fontWeight: 700,
      textBorderColor: palette.textBorder,
      textBorderWidth: 5,
      overflow: 'truncate',
      width: Math.max(40, b.w - 24),
    },
  }));

  const items: KpGraphDatum[] = layout.items.map((n) => ({
    id: n.id,
    name: n.name,
    x: n.x,
    y: n.y,
    symbol: 'circle',
    symbolSize: [n.r * 2, n.r * 2 * aspect],
    kind: 'item',
    summary: n.summary,
    relations: n.relations,
    itemStyle: {
      color: palette.itemFill,
      borderColor: palette.itemRing,
      borderWidth: 1.2,
      shadowBlur: 9,
      shadowColor: palette.itemGlow,
    },
    label: {
      show: true,
      position: 'right',
      distance: n.r + 6,
      formatter: n.name,
      color: palette.label,
      fontSize: 12,
      fontWeight: 400,
      textBorderColor: palette.textBorder,
      textBorderWidth: 4,
    },
  }));

  // 关系边：先修实线、其余虚线；箭头一律指向「后修／对端」，无关系数据时不着箭头
  const links = layout.links.map((link) => ({
    source: link.source,
    target: link.target,
    kind: link.kind,
    lineStyle: link.kind === 'prerequisite'
      ? { type: 'solid', color: palette.linkSolid, width: 1.2, opacity: 0.8, curveness: 0.12 }
      : { type: 'dashed', color: palette.linkDashed, width: 1, opacity: 0.55, curveness: 0.12 },
  }));

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      // 浅色面板上提示框走白底蓝框；暗色星图层保持 ECharts 缺省（原样不动）
      ...(theme === 'light'
        ? {
          backgroundColor: palette.tooltipBg,
          borderColor: palette.tooltipBorder,
          borderWidth: 1,
          textStyle: { color: palette.tooltipText, fontSize: 12 },
          extraCssText: 'box-shadow: 0 4px 14px rgba(22, 119, 255, 0.18);',
        }
        : {}),
      formatter: (params: unknown) => {
        const p = params as { dataType?: string; data?: KpGraphDatum | KpLinkNode };
        if (!p.data) return '';
        if (p.dataType === 'edge') return edgeTooltip(p.data as KpLinkNode);
        return nodeTooltip(p.data as KpGraphDatum, palette.tooltipMuted);
      },
    },
    series: [
      {
        type: 'graph',
        layout: 'none',
        roam: true,
        scaleLimit: { min: 0.5, max: 3 },
        edgeSymbol: links.length > 0 ? (['none', 'arrow'] as const) : (['none', 'none'] as const),
        edgeSymbolSize: 7,
        // 归属由虚框承载，边只承载知识点关系
        links,
        left: KP_CANVAS_PAD,
        right: KP_CANVAS_PAD,
        top: KP_CANVAS_PAD,
        bottom: KP_CANVAS_PAD,
        // 锚→虚框→条目：条目画在虚框之上
        data: [...frames, ...boxes, ...items],
        emphasis: {
          scale: false,
          focus: 'none',
          itemStyle: { borderColor: palette.emphasis, borderWidth: 2, shadowBlur: 26 },
          label: { color: palette.emphasis, fontWeight: 700 },
          lineStyle: { width: 2, opacity: 1 },
        },
      },
    ],
  };
}

export default function KpTreeGraph({ layout, theme = 'dark' }: {
  layout: KpTreeLayout;
  theme?: KpGraphTheme;
}) {
  const canvas = useMemo(() => kpTreeCanvas(layout), [layout]);
  const option = useMemo(
    () => buildKpTreeOption(layout, canvas.aspect, theme),
    [layout, canvas.aspect, theme],
  );
  // 内在高度交给外层纵向滚动（框高与行距不随视口压缩）
  return (
    <div className="kn-tree-scroll">
      <EChart option={option} width={canvas.width} height={canvas.height} />
    </div>
  );
}
