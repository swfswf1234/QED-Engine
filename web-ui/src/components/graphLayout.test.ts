/**
 * 领域层横向知识图谱布局的判据（口径见 docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md）
 * - X 轴＝先修拓扑深度：从左到右由浅到深；每条先修边必须从左列指向右列
 * - Y 轴＝学习方向泳道：方向之间互不压叠，同一泳道内的节点互不重叠
 * - 连线＝直角折线：每条边在列间隙占一条独立垂直通道，同一间隙内通道互不重叠
 * - 确定性：同输入同坐标
 */
import { describe, it, expect } from 'vitest';
import { graphLayout, GRAPH_LANES } from './graphLayout';
import type { StarCourseNode, StarMapDomain, StarMapEdge, TrackCluster } from '../api/learn';

function course(id: string, name: string, track: string, stage = ''): StarCourseNode {
  return { course_id: id, name, track, stage, sort_order: null, kp_confirmed: 0 };
}

function cluster(track: string, courses: StarCourseNode[], kind = 'main', summary = ''): TrackCluster {
  return { track, kind, summary, courses };
}

function domain(tracks: TrackCluster[]): StarMapDomain {
  return { domain_id: 'math-advanced', name: '数学（高等数学）', level: '本科', tracks };
}

const ANALYSIS = '分析学';
const ALGEBRA = '代数学';
const PROBABILITY = '概率与统计';
const TOPOLOGY = '几何与拓扑';

/** 与 qed_test 真实数据同构：基础 3 门，主干 7 门，分支 2 门；含跨方向多先修 */
function realDomain(): StarMapDomain {
  return domain([
    cluster(ANALYSIS, [
      course('math_analysis', '数学分析', ANALYSIS, '基础'),
      course('ode', '常微分方程', ANALYSIS, '主干'),
      course('complex_analysis', '复变函数', ANALYSIS, '主干'),
      course('real_analysis', '实变函数', ANALYSIS, '主干'),
      course('pde', '偏微分方程', ANALYSIS, '分支'),
      course('functional_analysis', '泛函分析', ANALYSIS, '分支'),
    ]),
    cluster(ALGEBRA, [
      course('linear_algebra', '高等代数', ALGEBRA, '基础'),
      course('abstract_algebra', '抽象代数', ALGEBRA, '主干'),
    ]),
    cluster(PROBABILITY, [
      course('probability', '概率论与数理统计', PROBABILITY, '基础'),
      course('stochastic_processes', '随机过程', PROBABILITY, '分支'),
    ]),
    cluster(TOPOLOGY, [
      course('point_set_topology', '点集拓扑', TOPOLOGY, '主干'),
      course('differential_geometry', '微分几何', TOPOLOGY, '分支'),
    ], 'branch'),
  ]);
}

const REAL_EDGES: StarMapEdge[] = [
  { from: 'math_analysis', to: 'ode', domain_id: 'math-advanced', cross_track: false },
  { from: 'math_analysis', to: 'complex_analysis', domain_id: 'math-advanced', cross_track: false },
  { from: 'math_analysis', to: 'real_analysis', domain_id: 'math-advanced', cross_track: false },
  { from: 'math_analysis', to: 'point_set_topology', domain_id: 'math-advanced', cross_track: true },
  { from: 'math_analysis', to: 'differential_geometry', domain_id: 'math-advanced', cross_track: true },
  { from: 'ode', to: 'pde', domain_id: 'math-advanced', cross_track: false },
  { from: 'math_analysis', to: 'pde', domain_id: 'math-advanced', cross_track: false },
  { from: 'real_analysis', to: 'functional_analysis', domain_id: 'math-advanced', cross_track: false },
  { from: 'linear_algebra', to: 'functional_analysis', domain_id: 'math-advanced', cross_track: true },
  { from: 'linear_algebra', to: 'abstract_algebra', domain_id: 'math-advanced', cross_track: false },
  { from: 'linear_algebra', to: 'differential_geometry', domain_id: 'math-advanced', cross_track: true },
  { from: 'probability', to: 'stochastic_processes', domain_id: 'math-advanced', cross_track: false },
];

describe('graphLayout · 深度列', () => {
  it('基础三门课同处最左列（无先修＝深度 0）', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const colOf = (id: string) => layout.nodes.find((n) => n.id === id)!.col;
    expect(colOf('math_analysis')).toBe(0);
    expect(colOf('linear_algebra')).toBe(0);
    expect(colOf('probability')).toBe(0);
  });

  it('每条先修边都从左列指向右列（严格由浅入深）', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const byId = new Map(layout.nodes.map((n) => [n.id, n]));
    for (const edge of REAL_EDGES) {
      const from = byId.get(edge.from)!;
      const to = byId.get(edge.to)!;
      expect(to.col).toBeGreaterThan(from.col);
    }
  });

  it('列坐标随深度单调递增', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const xs = layout.colX;
    for (let i = 1; i < xs.length; i += 1) {
      expect(xs[i]).toBeGreaterThan(xs[i - 1]);
    }
  });
});

describe('graphLayout · 方向泳道', () => {
  it('每个学习方向一条泳道，泳道之间互不压叠', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    expect(layout.lanes).toHaveLength(4);
    const sorted = [...layout.lanes].sort((a, b) => a.y - b.y);
    for (let i = 1; i < sorted.length; i += 1) {
      expect(sorted[i].y).toBeGreaterThanOrEqual(sorted[i - 1].y + sorted[i - 1].h);
    }
  });

  it('每个节点都落在自己方向的泳道内', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const laneOf = new Map(layout.lanes.map((l) => [l.name, l]));
    for (const node of layout.nodes) {
      const lane = laneOf.get(node.track)!;
      expect(node.y).toBeGreaterThanOrEqual(lane.y);
      expect(node.y + node.h).toBeLessThanOrEqual(lane.y + lane.h);
    }
  });

  it('同一泳道内的节点互不重叠', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const nodes = layout.nodes;
    for (let i = 0; i < nodes.length; i += 1) {
      for (let j = i + 1; j < nodes.length; j += 1) {
        const a = nodes[i];
        const b = nodes[j];
        const overlapX = a.x < b.x + b.w && b.x < a.x + a.w;
        const overlapY = a.y < b.y + b.h && b.y < a.y + a.h;
        expect(overlapX && overlapY).toBe(false);
      }
    }
  });

  it('泳道颜色互不相同（方向色）', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const colors = new Set(layout.lanes.map((l) => l.color));
    expect(colors.size).toBe(layout.lanes.length);
  });
});

describe('graphLayout · 直角连线通道', () => {
  it('每条先修边都出一条连线，通道位于列间隙内', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    expect(layout.edges).toHaveLength(REAL_EDGES.length);
    for (const edge of layout.edges) {
      const leftColRight = layout.colX[edge.fromCol] + layout.colW[edge.fromCol];
      expect(edge.cx).toBeGreaterThan(leftColRight);
      expect(edge.cx).toBeLessThan(layout.colX[edge.toCol]);
    }
  });

  it('同一间隙内的通道互不重叠', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const byGap = new Map<number, number[]>();
    for (const edge of layout.edges) {
      const list = byGap.get(edge.fromCol) ?? [];
      list.push(edge.cx);
      byGap.set(edge.fromCol, list);
    }
    for (const cxs of byGap.values()) {
      const sorted = [...cxs].sort((a, b) => a - b);
      for (let i = 1; i < sorted.length; i += 1) {
        expect(sorted[i]).toBeGreaterThan(sorted[i - 1]);
      }
    }
  });

  it('跨方向边标 cross=true，同方向边标 cross=false', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    const crossEdge = layout.edges.find((e) => e.from === 'math_analysis' && e.to === 'point_set_topology')!;
    const sameEdge = layout.edges.find((e) => e.from === 'math_analysis' && e.to === 'ode')!;
    expect(crossEdge.cross).toBe(true);
    expect(sameEdge.cross).toBe(false);
  });
});

describe('graphLayout · 确定性与边界', () => {
  it('同输入同坐标', () => {
    const a = graphLayout(realDomain(), REAL_EDGES);
    const b = graphLayout(realDomain(), REAL_EDGES);
    expect(a).toEqual(b);
  });

  it('空领域返回空布局且不抛错', () => {
    const layout = graphLayout(null, []);
    expect(layout.nodes).toHaveLength(0);
    expect(layout.lanes).toHaveLength(0);
    expect(layout.edges).toHaveLength(0);
  });

  it('所有节点都在画布范围内', () => {
    const layout = graphLayout(realDomain(), REAL_EDGES);
    for (const node of layout.nodes) {
      expect(node.x).toBeGreaterThanOrEqual(0);
      expect(node.y).toBeGreaterThanOrEqual(0);
      expect(node.x + node.w).toBeLessThanOrEqual(layout.width);
      expect(node.y + node.h).toBeLessThanOrEqual(layout.height);
    }
  });

  it('导出方向色板常量供渲染层复用', () => {
    expect(GRAPH_LANES.length).toBeGreaterThanOrEqual(4);
    expect(new Set(GRAPH_LANES).size).toBe(GRAPH_LANES.length);
  });
});
