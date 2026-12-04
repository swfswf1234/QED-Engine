/**
 * 知识探索·课程层章节链渲染（DOM，无图表库依赖）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * - 章从左到右成一条链；章内知识点按学习顺序从上到下；默认折叠，点章头展开
 * - 不画连线（用户 2026-12-04 裁决）：知识点关系只进悬停卡
 * - 滚轮横向平移（不缩放）；几何全部来自 courseChainLayout 纯函数
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { courseChainLayout, type ChainNode } from './courseChainLayout';
import type { KnowledgePoint } from '../api/learn';

interface CourseChainProps {
  rows: KnowledgePoint[];
}

interface TipState {
  node: ChainNode;
  x: number;
  y: number;
}

const RELATION_LABEL: Record<string, string> = {
  prerequisite: '先修',
  feedback: '回馈',
  parallel: '并列',
  application: '应用',
};

export default function CourseChain({ rows }: CourseChainProps) {
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [offsetX, setOffsetX] = useState(0);
  const [tip, setTip] = useState<TipState | null>(null);
  const fieldRef = useRef<HTMLDivElement>(null);

  const layout = useMemo(() => courseChainLayout(rows, open), [rows, open]);

  // 滚轮横向平移：章链很长，纵向滚动仍交给页面
  useEffect(() => {
    const el = fieldRef.current;
    if (!el) return undefined;
    const onWheel = (e: WheelEvent) => {
      const dx = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      if (!dx) return;
      e.preventDefault();
      setOffsetX((prev) => prev - dx);
    };
    el.addEventListener('wheel', onWheel, { passive: false });
    return () => el.removeEventListener('wheel', onWheel);
  }, []);

  const toggle = (chapterId: string) => {
    setOpen((prev) => ({ ...prev, [chapterId]: !prev[chapterId] }));
  };

  const grouped = useMemo(() => {
    const byKind = new Map<string, string[]>();
    for (const rel of tip?.node.relations ?? []) {
      const list = byKind.get(rel.kind);
      if (list) list.push(rel.target);
      else byKind.set(rel.kind, [rel.target]);
    }
    return [...byKind.entries()];
  }, [tip]);

  if (layout.chapters.length === 0) return null;

  return (
    <div className="kc-field" ref={fieldRef} data-testid="kc-field">
      <div
        className="kc-stage"
        style={{ width: layout.width, height: layout.height, transform: `translateX(${offsetX}px)` }}
      >
        {layout.chapters.map((ch) => (
          <div
            key={ch.id}
            className={`kc-chapter${ch.folded ? ' is-folded' : ''}`}
            style={{ left: ch.x, top: ch.y, width: ch.w, height: ch.h }}
          >
            <button type="button" className="kc-head" onClick={() => toggle(ch.id)} aria-expanded={!ch.folded}>
              {ch.unit && <span className="kc-unit">{ch.unit}</span>}
              <span className="kc-name">{ch.name}</span>
              <span className="kc-fold">{ch.folded ? `+${ch.count}` : '−'}</span>
            </button>
          </div>
        ))}

        {layout.nodes.map((node) => (
          <div
            key={node.id}
            className="kc-node"
            style={{ left: node.x, top: node.y, width: node.w, height: node.h }}
            onMouseEnter={(e) => setTip({ node, x: e.clientX + 16, y: e.clientY + 16 })}
            onMouseMove={(e) => setTip((prev) => (prev ? { ...prev, x: e.clientX + 16, y: e.clientY + 16 } : null))}
            onMouseLeave={() => setTip(null)}
          >
            <span className="kc-dot" />
            <span className="kc-node-name">{node.name}</span>
          </div>
        ))}
      </div>

      {tip && (
        <div
          className="kg-tip"
          style={{ left: Math.min(tip.x, window.innerWidth - 320), top: Math.min(tip.y, window.innerHeight - 220) }}
          role="tooltip"
        >
          {tip.node.unit && <span className="kg-tip-tag">{tip.node.unit}</span>}
          <div className="kg-tip-title">{tip.node.name}</div>
          {tip.node.summary && <div className="kg-tip-desc">{tip.node.summary}</div>}
          {grouped.length > 0 && (
            <div className="kg-tip-rel">
              {grouped.map(([kind, targets]) => (
                <div key={kind}>
                  <b>{RELATION_LABEL[kind] ?? kind}</b>：{targets.join('、')}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
