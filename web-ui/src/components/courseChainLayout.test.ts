/**
 * 课程层章节链布局的判据（口径见 docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md）
 * 用户 2026-12-04 裁决：按真实两级目录实现——depth=1 的章横排成链，depth=2 的节收在章内。
 * - 章从左到右排成一条链：按 order_hint 升序，每章一列，列 x 严格递增
 * - 章内条目（depth=2 的节 + 挂在章下的 point）按学习顺序从上到下：order_hint 升序 → 名称码点
 * - 默认折叠：未展开的章只有章头高度，不产出条目节点
 * - 不画连线（用户裁决）：关系只进悬停卡
 * - 确定性：同输入同坐标
 */
import { describe, it, expect } from 'vitest';
import { courseChainLayout, CHAIN_HEAD_H } from './courseChainLayout';
import type { KnowledgePoint } from '../api/learn';

/** 章：depth=1、无父 */
function chapter(id: string, name: string, order: number): KnowledgePoint {
  return { kp_id: id, name, node_kind: 'outline', parent_kp_id: null, depth: 1, order_hint: order };
}

/** 节：depth=2、父为章 */
function section(id: string, name: string, parent: string, order: number | null): KnowledgePoint {
  return { kp_id: id, name, node_kind: 'outline', parent_kp_id: parent, depth: 2, order_hint: order };
}

/** 知识点：挂在章下（真实数据里 point 极少，条级内容多为 depth=2 的节） */
function point(id: string, name: string, parent: string, order: number): KnowledgePoint {
  return { kp_id: id, name, node_kind: 'point', parent_kp_id: parent, order_hint: order, summary: '' };
}

/** 与 8900 真实数据同构：3 章 + 6 节 + 1 个 point；章与节的 order_hint 全局编号 */
function rows(): KnowledgePoint[] {
  return [
    chapter('c1', '第1章 实数系和复数系', 1),
    chapter('c2', '第2章 极限', 10),
    chapter('c3', '第3章 连续', 20),
    section('s1', '实数系', 'c1', 2),
    section('s2', '复数系', 'c1', 3),
    section('s3', '数列极限', 'c2', 11),
    section('s4', '函数极限', 'c2', 12),
    section('s5', '连续函数', 'c3', 21),
    point('p1', '确界原理', 'c1', 4),
  ];
}

describe('courseChainLayout · 章链（两级目录）', () => {
  it('只有 depth=1 的行成为章，depth=2 的节不作章', () => {
    const layout = courseChainLayout(rows(), {});
    expect(layout.chapters).toHaveLength(3);
    expect(layout.chapters.map((c) => c.name)).toEqual([
      '第1章 实数系和复数系', '第2章 极限', '第3章 连续',
    ]);
  });

  it('章按 order_hint 从左到右排成一条链', () => {
    const layout = courseChainLayout(rows(), {});
    const xs = layout.chapters.map((c) => c.x);
    for (let i = 1; i < xs.length; i += 1) expect(xs[i]).toBeGreaterThan(xs[i - 1]);
  });

  it('章乱序输入也按 order_hint 归位', () => {
    const shuffled = [rows()[2], rows()[0], rows()[1], ...rows().slice(3)];
    const layout = courseChainLayout(shuffled, {});
    expect(layout.chapters.map((c) => c.name)).toEqual([
      '第1章 实数系和复数系', '第2章 极限', '第3章 连续',
    ]);
  });

  it('章号取 order_hint（真实数据没有 meta.unit_id）', () => {
    const layout = courseChainLayout(rows(), {});
    expect(layout.chapters[0].unit).toBe('1');
    expect(layout.chapters[1].unit).toBe('10');
  });

  it('有 unit_id 时章号优先取 unit_id', () => {
    const withUnit = [
      { ...rows()[0], meta: { unit_id: 'U1' } },
      { ...rows()[1], meta: { unit_id: 'U2' } },
    ];
    const layout = courseChainLayout(withUnit, {});
    expect(layout.chapters.map((c) => c.unit)).toEqual(['U1', 'U2']);
  });

  it('混用两套章号时，有 unit_id 的章排前、其余按 order_hint 跟在后面', () => {
    const mixed = [rows()[0], { ...rows()[1], meta: { unit_id: 'U2' } }];
    const layout = courseChainLayout(mixed, {});
    expect(layout.chapters.map((c) => c.name)).toEqual(['第2章 极限', '第1章 实数系和复数系']);
  });

  it('缺 order_hint 的章排在有值之后', () => {
    const list = [chapter('x', '附录', null as unknown as number), chapter('c1', '第1章', 1)];
    const layout = courseChainLayout(list, {});
    expect(layout.chapters[0].name).toBe('第1章');
    expect(layout.chapters[1].name).toBe('附录');
  });
});

describe('courseChainLayout · 折叠', () => {
  it('默认全部折叠：章只有章头高度，不产出条目节点', () => {
    const layout = courseChainLayout(rows(), {});
    expect(layout.chapters.every((c) => c.folded)).toBe(true);
    expect(layout.chapters.every((c) => c.h === CHAIN_HEAD_H)).toBe(true);
    expect(layout.nodes).toHaveLength(0);
  });

  it('展开的章高度＝章头＋条目行数×行高，且产出节点', () => {
    const layout = courseChainLayout(rows(), { c1: true });
    const ch1 = layout.chapters.find((c) => c.id === 'c1')!;
    expect(ch1.folded).toBe(false);
    expect(ch1.h).toBeGreaterThan(CHAIN_HEAD_H);
    // c1 下有 2 节 + 1 知识点
    expect(layout.nodes.filter((n) => n.chapter === 'c1')).toHaveLength(3);
  });

  it('只展开一章时其余章仍是折叠态', () => {
    const layout = courseChainLayout(rows(), { c2: true });
    expect(layout.chapters.find((c) => c.id === 'c2')!.folded).toBe(false);
    expect(layout.chapters.find((c) => c.id === 'c1')!.folded).toBe(true);
    expect(layout.chapters.find((c) => c.id === 'c3')!.folded).toBe(true);
  });
});

describe('courseChainLayout · 章内顺序', () => {
  it('节与知识点混排：统一按 order_hint 从上到下', () => {
    const layout = courseChainLayout(rows(), { c1: true });
    const nodes = layout.nodes.filter((n) => n.chapter === 'c1');
    for (let i = 1; i < nodes.length; i += 1) {
      expect(nodes[i].y).toBeGreaterThan(nodes[i - 1].y);
    }
    expect(nodes.map((n) => n.name)).toEqual(['实数系', '复数系', '确界原理']);
  });

  it('order_hint 为空的条目排在有值之后', () => {
    const list = [chapter('c1', '第1章', 1), section('s9', '无序节', 'c1', null), section('s1', '有序节', 'c1', 2)];
    const layout = courseChainLayout(list, { c1: true });
    expect(layout.nodes.map((n) => n.name)).toEqual(['有序节', '无序节']);
  });

  it('条目都落在所属章的框内', () => {
    const layout = courseChainLayout(rows(), { c1: true, c2: true });
    const byId = new Map(layout.chapters.map((c) => [c.id, c]));
    for (const node of layout.nodes) {
      const ch = byId.get(node.chapter)!;
      expect(node.x).toBeGreaterThanOrEqual(ch.x);
      expect(node.x + node.w).toBeLessThanOrEqual(ch.x + ch.w);
      expect(node.y).toBeGreaterThanOrEqual(ch.y);
      expect(node.y + node.h).toBeLessThanOrEqual(ch.y + ch.h);
    }
  });

  it('挂在节下的 point 不进章框（节不再下钻）', () => {
    const list = [chapter('c1', '第1章', 1), section('s1', '实数系', 'c1', 2), point('p1', '深处知识点', 's1', 3)];
    const layout = courseChainLayout(list, { c1: true });
    expect(layout.nodes.map((n) => n.name)).toEqual(['实数系']);
  });
});

describe('courseChainLayout · 确定性与边界', () => {
  it('不产出连线（用户裁决：章内不画线）', () => {
    const layout = courseChainLayout(rows(), { c1: true, c2: true, c3: true });
    expect(layout.edges).toHaveLength(0);
  });

  it('同输入同坐标', () => {
    const a = courseChainLayout(rows(), { c1: true });
    const b = courseChainLayout(rows(), { c1: true });
    expect(a).toEqual(b);
  });

  it('空输入返回空布局且不抛错', () => {
    const layout = courseChainLayout([], {});
    expect(layout.chapters).toHaveLength(0);
    expect(layout.nodes).toHaveLength(0);
  });

  it('只有节（无 depth=1 章）→ 空布局，不把节误当章', () => {
    const layout = courseChainLayout([section('s1', '孤立节', 'ghost', 1)], {});
    expect(layout.chapters).toHaveLength(0);
  });

  it('没有条目的章折叠与展开高度一致（不塌成 0）', () => {
    const list = [chapter('c1', '空章', 1)];
    const folded = courseChainLayout(list, {});
    const opened = courseChainLayout(list, { c1: true });
    expect(folded.chapters[0].h).toBeGreaterThan(0);
    expect(opened.chapters[0].h).toBeGreaterThan(0);
  });

  it('所有章框都在画布范围内', () => {
    const layout = courseChainLayout(rows(), { c1: true });
    for (const ch of layout.chapters) {
      expect(ch.x).toBeGreaterThanOrEqual(0);
      expect(ch.y).toBeGreaterThanOrEqual(0);
      expect(ch.x + ch.w).toBeLessThanOrEqual(layout.width);
      expect(ch.y + ch.h).toBeLessThanOrEqual(layout.height);
    }
  });
});
