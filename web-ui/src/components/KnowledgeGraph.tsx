/**
 * 知识探索·领域层横向知识图谱渲染（DOM + SVG，无图表库依赖）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * - 几何全部来自 graphLayout 纯函数；本组件只把坐标画出来，不做布局决策
 * - 节点＝白卡＋左方向色条＋编号＋名称＋状态点；介绍／方向／阶段／先修一律在悬停卡
 * - 连线＝直角折线，落在布局给出的独立通道上；跨方向虚线且更淡
 * - 交互：拖拽平移（不缩放）；点课程节点就地下钻（写 ?course=）；悬停出详情卡
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { graphLayout, type GraphNode } from './graphLayout';
import type { StarMapDomain, StarMapEdge } from '../api/learn';

interface KnowledgeGraphProps {
  domain: StarMapDomain | null;
  edges: StarMapEdge[];
  onSelectCourse: (courseId: string) => void;
}

interface TipState {
  node: GraphNode;
  x: number;
  y: number;
}

export default function KnowledgeGraph({ domain, edges, onSelectCourse }: KnowledgeGraphProps) {
  const layout = useMemo(() => graphLayout(domain, edges), [domain, edges]);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [tip, setTip] = useState<TipState | null>(null);
  const dragRef = useRef<{ startX: number; startY: number; originX: number; originY: number } | null>(null);
  const [panning, setPanning] = useState(false);

  // 换领域时回到原点
  useEffect(() => {
    setOffset({ x: 0, y: 0 });
    setTip(null);
  }, [domain?.domain_id]);

  const onMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('.kg-node')) return;
    dragRef.current = { startX: e.clientX, startY: e.clientY, originX: offset.x, originY: offset.y };
    setPanning(true);
  };

  useEffect(() => {
    if (!panning) return undefined;
    const onMove = (e: MouseEvent) => {
      const drag = dragRef.current;
      if (!drag) return;
      setOffset({ x: drag.originX + (e.clientX - drag.startX), y: drag.originY + (e.clientY - drag.startY) });
    };
    const onUp = () => {
      dragRef.current = null;
      setPanning(false);
    };
    document.addEventListener('mousemove', onMove);
    document.addEventListener('mouseup', onUp);
    return () => {
      document.removeEventListener('mousemove', onMove);
      document.removeEventListener('mouseup', onUp);
    };
  }, [panning]);

  const nodeById = useMemo(() => new Map(layout.nodes.map((n) => [n.id, n])), [layout.nodes]);

  const showTip = (node: GraphNode, e: React.MouseEvent) => {
    setTip({ node, x: e.clientX + 16, y: e.clientY + 16 });
  };
  const moveTip = (e: React.MouseEvent) => {
    setTip((prev) => (prev ? { ...prev, x: e.clientX + 16, y: e.clientY + 16 } : null));
  };

  if (layout.nodes.length === 0) return null;

  return (
    <div
      className={`kg-field${panning ? ' is-panning' : ''}`}
      onMouseDown={onMouseDown}
      data-testid="kg-field"
    >
      <div
        className="kg-stage"
        style={{ width: layout.width, height: layout.height, transform: `translate(${offset.x}px, ${offset.y}px)` }}
      >
        {layout.lanes.map((lane) => (
          <div
            key={lane.name}
            className="kg-lane"
            style={{ left: lane.x, top: lane.y, width: lane.w, height: lane.h, borderLeftColor: lane.color }}
          >
            <span className="kg-lane-tag" style={{ color: lane.color }}>
              {lane.kind === 'main' ? 'MAIN' : 'BRANCH'}
            </span>
            <span className="kg-lane-name" style={{ color: lane.color }}>{lane.name}</span>
          </div>
        ))}

        <svg className="kg-links" width={layout.width} height={layout.height} aria-hidden="true">
          {layout.edges.map((edge) => {
            const from = nodeById.get(edge.from);
            const to = nodeById.get(edge.to);
            if (!from || !to) return null;
            const x1 = from.x + from.w;
            const y1 = from.y + from.h / 2;
            const x2 = to.x;
            const y2 = to.y + to.h / 2;
            return (
              <path
                key={`${edge.from}→${edge.to}`}
                d={`M ${x1} ${y1} L ${edge.cx} ${y1} L ${edge.cx} ${y2} L ${x2} ${y2}`}
                className={edge.cross ? 'kg-edge kg-edge-cross' : 'kg-edge'}
                stroke={edge.color}
              />
            );
          })}
        </svg>

        {layout.nodes.map((node) => (
          <button
            key={node.id}
            type="button"
            className={`kg-node${node.kpTotal === 0 ? ' is-empty' : ''}`}
            style={{ left: node.x, top: node.y, width: node.w, height: node.h }}
            onClick={() => onSelectCourse(node.id)}
            onMouseEnter={(e) => showTip(node, e)}
            onMouseMove={moveTip}
            onMouseLeave={() => setTip(null)}
          >
            <span className="kg-node-bar" style={{ background: node.color }} />
            <span className="kg-node-tag">{node.tag}</span>
            <span className="kg-node-name">{node.name}</span>
            <span className="kg-node-dot" />
          </button>
        ))}
      </div>

      {tip && (
        <div
          className="kg-tip"
          style={{ left: Math.min(tip.x, window.innerWidth - 320), top: Math.min(tip.y, window.innerHeight - 200) }}
          role="tooltip"
        >
          <span className="kg-tip-tag">{tip.node.tag}</span>
          <div className="kg-tip-title">{tip.node.name}</div>
          {tip.node.description && <div className="kg-tip-desc">{tip.node.description}</div>}
          <div className="kg-tip-meta">
            <span>方向 <b>{tip.node.track}</b></span>
            <span>阶段 <b>{tip.node.stage}</b></span>
            {tip.node.prerequisites.length > 0 && (
              <span>先修 <b>{tip.node.prerequisites.join('、')}</b></span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
