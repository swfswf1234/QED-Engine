/**
 * 课程知识点层级星图渲染层单测（REQ-113 W3，设计稿 A §9 七审改判 2026-10-15；REQ-165 W6 关系边）
 * 口径：章节＝虚框图元（roundRect＋dashed 描边＋透明填充＋框内顶部名称带），
 * 框内条目＝发光圆点＋常驻名称标签；**归属不画线**（由虚框承载），知识点间关系按
 * `meta.relations` 画有向边（先修实线带箭头、其余虚线）；单元编号写进名称带；
 * 悬停＝名称＋摘要＋关系类型，编辑侧字段一律不进提示；
 * 取景锚（两个不可见的角点）把数据坐标钉成像素，圆点不被拉成椭圆。
 * 两套配色同构：`dark`（缺省）与 `light`（合并弹窗白底蓝框，REQ-166）只换色不换几何。
 * jsdom 无 canvas：只拍 option 纯数据与 formatter（同 StarMapGraph.test 处理）。
 */
import { describe, it, expect } from 'vitest';
import { buildKpTreeOption, kpTreeCanvas } from './KpTreeGraph';
import { KP_CANVAS_PAD, KP_ITEM_R, kpTreeLayout, type KpTreeRow } from './kpTreeLayout';

const ROWS: KpTreeRow[] = [
  { kp_id: 'k1', name: '第1章 函数与极限', node_kind: 'outline', depth: 1, order_hint: 1, summary: '极限是本章的唯一主角' },
  { kp_id: 'k11', name: '1.1 映射', node_kind: 'outline', depth: 2, parent_kp_id: 'k1', order_hint: 1, summary: '集合与对应关系' },
  { kp_id: 'p1', name: '确界原理', node_kind: 'point', parent_kp_id: 'k11', order_hint: 1, summary: '有上界数集必有上确界', anchors: [{ kind: 'book', page: 5 }] },
  { kp_id: 'p2', name: '无介绍知识点', node_kind: 'point', parent_kp_id: 'k11', order_hint: 2 },
  { kp_id: 'p3', name: '散落的知识点', node_kind: 'point', parent_kp_id: null },
];

const REL_ROWS: KpTreeRow[] = [
  {
    kp_id: 'u1', name: '实数系与完备性', norm_key: '实数系与完备性', node_kind: 'outline', depth: 1,
    order_hint: 1, summary: '从有理数到实数', meta: { unit_id: 'U1' },
  },
  {
    kp_id: 'u2', name: '数列极限', norm_key: '数列极限', node_kind: 'outline', depth: 1,
    order_hint: 2, meta: { unit_id: 'U2', relations: [{ target: '实数系与完备性', kind: 'feedback' }] },
  },
  { kp_id: 'a', name: '确界原理', norm_key: '确界原理', node_kind: 'point', parent_kp_id: 'u1', order_hint: 1 },
  {
    kp_id: 'b', name: 'Cauchy 收敛准则', norm_key: 'cauchy 收敛准则', node_kind: 'point',
    parent_kp_id: 'u1', order_hint: 2, summary: '完备性的序列刻画',
    meta: { relations: [{ target: '确界原理', kind: 'prerequisite' }] },
  },
  {
    kp_id: 'c', name: '子列', norm_key: '子列', node_kind: 'point', parent_kp_id: 'u2', order_hint: 1,
    meta: { relations: [{ target: 'cauchy 收敛准则', kind: 'prerequisite' }] },
  },
];

const LAYOUT = kpTreeLayout(ROWS, 1200);
const REL_LAYOUT = kpTreeLayout(REL_ROWS, 1200);

const seriesOf = (option: ReturnType<typeof buildKpTreeOption>) =>
  (option.series as Array<Record<string, unknown>>)[0];

const dataOf = (option: ReturnType<typeof buildKpTreeOption>) =>
  seriesOf(option).data as Array<Record<string, any>>;

const byId = (option: ReturnType<typeof buildKpTreeOption>, id: string) =>
  dataOf(option).find((d) => d.id === id)!;

const tooltipOf = (option: ReturnType<typeof buildKpTreeOption>, params: unknown) =>
  (option.tooltip as { formatter: (p: unknown) => string }).formatter(params);

describe('buildKpTreeOption（课程层级星图：章节虚框＋框内条目，暗底无边）', () => {
  it('图元两层：虚框＝dashed 圆角框＋框内顶部名称带，条目＝发光圆点＋右侧常驻标签', () => {
    const option = buildKpTreeOption(LAYOUT);
    const series = seriesOf(option);
    expect(series.type).toBe('graph');
    expect(series.layout).toBe('none');
    expect(option.backgroundColor).toBe('transparent');

    const box = byId(option, 'k1');
    expect(box.symbol).toBe('roundRect');
    expect(box.itemStyle.borderType).toBe('dashed');
    // 虚框只作容器：填充近透明，不铺不透明白底
    expect(String(box.itemStyle.color)).toContain('0.0');
    expect(box.symbolSize).toEqual([LAYOUT.boxes[0].w, LAYOUT.boxes[0].h]);
    expect(box.label.show).toBe(true);
    expect(box.label.position).toBe('inside');
    // 名称带落在框内顶部那条带里
    expect(box.label.offset[1]).toBeCloseTo(-LAYOUT.boxes[0].h / 2 + 34 / 2);

    const item = byId(option, 'p1');
    expect(item.symbol).toBe('circle');
    expect(item.label.show).toBe(true);
    expect(item.label.position).toBe('right');
    expect(item.label.formatter).toBe('确界原理');
    expect(item.itemStyle.shadowBlur).toBeGreaterThan(0);
    // 层级身份由虚框承载，条目半径一律同值
    expect(item.symbolSize[0]).toBe(KP_ITEM_R * 2);
  });

  it('归属不画线：无关系数据的图 links 为空数组，edgeSymbol 不着箭头', () => {
    const option = buildKpTreeOption(LAYOUT);
    expect(seriesOf(option).links).toEqual([]);
    expect(seriesOf(option).edgeSymbol).toEqual(['none', 'none']);
  });

  it('关系边：先修＝实线带箭头（target→本行），其余 kind＝虚线；边色与类型同源', () => {
    const option = buildKpTreeOption(REL_LAYOUT);
    const series = seriesOf(option);
    expect(series.edgeSymbol).toEqual(['none', 'arrow']);
    const links = series.links as Array<Record<string, any>>;
    expect(links.map((l) => [l.source, l.target, l.kind])).toEqual([
      ['a', 'b', 'prerequisite'],
      ['b', 'c', 'prerequisite'],
      ['u2', 'u1', 'feedback'],
    ]);
    const solid = links.find((l) => l.kind === 'prerequisite')!;
    const dashed = links.find((l) => l.kind === 'feedback')!;
    expect(solid.lineStyle.type).toBe('solid');
    expect(dashed.lineStyle.type).toBe('dashed');
    // 先修边是正序箭头，不得反向成「后修→先修」
    expect(solid.source).toBe('a');
    expect(solid.target).toBe('b');
  });

  it('单元编号写进名称带（U1·名称），无编号的框仍只显名称', () => {
    const withBadge = byId(buildKpTreeOption(REL_LAYOUT), 'u1');
    expect(withBadge.label.formatter).toBe('U1 · 实数系与完备性');
    const plain = byId(buildKpTreeOption(LAYOUT), 'k1');
    expect(plain.label.formatter).toBe('第1章 函数与极限');
  });

  it('取景锚＋画布尺寸：内容尺寸外扩 2×留白，套满比为 1（数据坐标＝像素，正圆不拉伸）', () => {
    const canvas = kpTreeCanvas(LAYOUT);
    expect(canvas.width).toBe(LAYOUT.width + 2 * KP_CANVAS_PAD);
    expect(canvas.height).toBe(LAYOUT.height + 2 * KP_CANVAS_PAD);
    expect(canvas.aspect).toBeCloseTo(1);
    const option = buildKpTreeOption(LAYOUT, canvas.aspect);
    const frames = dataOf(option).filter((d) => d.kind === 'frame');
    expect(frames).toHaveLength(2);
    for (const f of frames) {
      expect(f.symbolSize).toEqual([0, 0]);
      expect(f.label.show).toBe(false);
      expect(f.itemStyle.opacity).toBe(0);
    }
    const series = seriesOf(option);
    expect(series.left).toBe(KP_CANVAS_PAD);
    expect(series.right).toBe(KP_CANVAS_PAD);
    expect(series.top).toBe(KP_CANVAS_PAD);
    expect(series.bottom).toBe(KP_CANVAS_PAD);
    // 九框纵向堆叠高于视口，缩放／平移是可达出口（真机 8903 实测口径）
    expect(series.roam).toBe(true);
    expect(series.scaleLimit).toEqual({ min: 0.5, max: 3 });
  });

  it('两轴套满比不为 1 时按 aspect 补偿 y 分量（REQ-111 正圆补偿保留）', () => {
    const plain = byId(buildKpTreeOption(LAYOUT, 1), 'p1').symbolSize;
    const fixed = byId(buildKpTreeOption(LAYOUT, 1.5), 'p1').symbolSize;
    expect(plain).toEqual([KP_ITEM_R * 2, KP_ITEM_R * 2]);
    expect(fixed[0]).toBe(KP_ITEM_R * 2);
    expect(fixed[1]).toBeCloseTo(KP_ITEM_R * 2 * 1.5);
    // 虚框的纵向同样按 aspect 出图，否则框高被拉伸
    expect(byId(buildKpTreeOption(LAYOUT, 1.5), 'k1').symbolSize[1])
      .toBeCloseTo(LAYOUT.boxes[0].h * 1.5);
  });

  it('悬停＝名称＋摘要（框与条目同口径），空摘要只显名称；编辑侧字段与「未归档」都不出现', () => {
    const option = buildKpTreeOption(LAYOUT);
    const box = tooltipOf(option, { dataType: 'node', data: byId(option, 'k1') });
    expect(box).toContain('第1章 函数与极限');
    expect(box).toContain('极限是本章的唯一主角');
    const item = tooltipOf(option, { dataType: 'node', data: byId(option, 'p1') });
    expect(item).toContain('确界原理');
    expect(item).toContain('有上界数集必有上确界');
    const bare = tooltipOf(option, { dataType: 'node', data: byId(option, 'p2') });
    expect(bare).toBe('<b>无介绍知识点</b>');
    for (const text of [box, item, bare]) {
      expect(text).not.toContain('来源锚');
      expect(text).not.toContain('下辖');
      expect(text).not.toContain('概念性');
      expect(text).not.toContain('层级＝');
      expect(text).not.toContain('未归档');
    }
    // 无父的 point 不进图（学习面不出现该概念）
    expect(dataOf(option).some((d) => d.id === 'p3')).toBe(false);
    // 取景锚不出提示
    expect(tooltipOf(option, { dataType: 'node', data: byId(option, 'kp-frame-min') })).toBe('');
  });

  it('悬停补关系类型：先修／回馈／并列／应用各一行（目标名可读），无关系不多出空行', () => {
    const option = buildKpTreeOption(REL_LAYOUT);
    const b = tooltipOf(option, { dataType: 'node', data: byId(option, 'b') });
    expect(b).toContain('<b>Cauchy 收敛准则</b>');
    expect(b).toContain('完备性的序列刻画');
    expect(b).toContain('先修：确界原理');
    const u2 = tooltipOf(option, { dataType: 'node', data: byId(option, 'u2') });
    expect(u2).toContain('回馈：实数系与完备性');
    const plain = tooltipOf(option, { dataType: 'node', data: byId(option, 'a') });
    expect(plain).toBe('<b>确界原理</b>');
    // 关系提示不带编辑侧字段与书名
    for (const text of [b, u2]) {
      expect(text).not.toMatch(/来源锚|四分类|下辖|book|mathanalysis/);
    }
  });

  it('提示走 HTML 渲染故转义：名称与摘要含标签字符不注入', () => {
    const injected = buildKpTreeOption(kpTreeLayout([
      { kp_id: 'x1', name: '<img src=x>', node_kind: 'outline', depth: 1, summary: '<b>粗</b>' },
    ], 1200));
    const text = tooltipOf(injected, { dataType: 'node', data: byId(injected, 'x1') });
    expect(text).not.toContain('<img');
    expect(text).toContain('&lt;img');
    expect(text).toContain('&lt;b&gt;');
  });

  it('点击口径：层级星图无跳转出口（组件不接 onSelect），数据项 id 与布局一致', () => {
    const option = buildKpTreeOption(LAYOUT);
    const ids = dataOf(option).filter((d) => d.kind !== 'frame').map((d) => d.id);
    expect(ids).toEqual(['k1', 'k11', 'p1', 'p2']);
  });

  it('空布局（课程无已整理知识点）不画任何图元，由页面走空态', () => {
    const option = buildKpTreeOption(kpTreeLayout([], 1200));
    expect(dataOf(option).filter((d) => d.kind !== 'frame')).toEqual([]);
  });

  it('浅色主题（REQ-166 合并弹窗白底蓝框）：几何不变、虚框与圆点换蓝、提示框白底蓝框', () => {
    const dark = buildKpTreeOption(LAYOUT);
    const light = buildKpTreeOption(LAYOUT, 1, 'light');
    // 几何与图元层级两套同构，只换色
    expect(byId(light, 'k1').symbolSize).toEqual(byId(dark, 'k1').symbolSize);
    expect(dataOf(light).map((d) => d.id)).toEqual(dataOf(dark).map((d) => d.id));
    expect(byId(light, 'k1').itemStyle.borderColor).toBe('#1677ff');
    expect(byId(light, 'p1').itemStyle.color).toBe('#1677ff');
    // 浅底上标签配深字＋白描边（暗主题是浅字＋深描边）
    expect(byId(light, 'p1').label.color).toBe('#1d3557');
    expect(byId(light, 'p1').label.textBorderColor).toBe('rgba(255, 255, 255, 0.92)');
    const tip = light.tooltip as Record<string, any>;
    expect(tip.backgroundColor).toBe('#ffffff');
    expect(tip.borderColor).toBe('#1677ff');
    expect(tip.textStyle.color).toBe('#1d3557');
    // 关系边同样换色，悬停仍给关系类型
    const rel = buildKpTreeOption(REL_LAYOUT, 1, 'light');
    const links = seriesOf(rel).links as Array<Record<string, any>>;
    expect(links.find((l) => l.kind === 'prerequisite')!.lineStyle.color).toBe('rgba(22, 119, 255, 0.7)');
    const b = tooltipOf(rel, { dataType: 'node', data: byId(rel, 'b') });
    expect(b).toContain('先修：确界原理');
    // 暗主题缺省不受影响：不铺白底（沿用 ECharts 缺省提示框）
    expect((dark.tooltip as Record<string, any>).backgroundColor).toBeUndefined();
  });
});
