/**
 * 学习中心统一页头（莱茵生命版式，四面共用）
 * 口径正本：docs/plans/2026-12-04-req192-learning-center-four-screens-redesign.md
 * 原型 web-ui/prototype/ui-round/index-v2.html `.header` 确认值：
 * - 左：机构名锁定组合（∑ 圆环字形 + QED-ENGINE + 等宽副标）
 * - 中：状态微字（等宽，如 `EXPLORE / ■ ONLINE`）
 * - 右：动作区（细线钮）
 * 后台管理面不接入本组件（保持既有 AntD 蓝白页头）。
 */
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

interface QedHeaderProps {
  /** 中部状态微字（不含状态方块时传纯文本） */
  status?: ReactNode;
  /** 右侧动作区 */
  actions?: ReactNode;
  /** 左上角字形（默认 ∑；知识探索用 ⊕） */
  glyph?: string;
}

export default function QedHeader({ status, actions, glyph = '∑' }: QedHeaderProps) {
  return (
    <header className="qed-header">
      <Link to="/" className="qed-brand" aria-label="QED-Engine 首页">
        <span className="qed-brand-glyph" aria-hidden="true">{glyph}</span>
        <span className="qed-brand-txt">
          QED-ENGINE
          <small>SYNTHESIZE KNOWLEDGE · LEARNING OS</small>
        </span>
      </Link>
      {status ? <div className="qed-status">{status}</div> : <span />}
      <div className="qed-header-actions">{actions}</div>
    </header>
  );
}
