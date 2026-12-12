import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { statusBadge, reachableBadge } from './StatusBadge';

/** 取状态点 DOM（AntD Badge 的 status dot  carry inline background-color） */
function dot(container: HTMLElement): HTMLElement {
  return container.querySelector('.ant-badge-status-dot') as HTMLElement;
}

describe('statusBadge 状态色（REQ-193 后台蓝图/档案蓝）', () => {
  it('离线态为灰 #94a3b8，不再使用红色', () => {
    const { container } = render(statusBadge('offline'));
    expect(dot(container).style.backgroundColor).toBe('rgb(148, 163, 184)');
    expect(screen.getByText('离线')).toBeInTheDocument();
  });

  it('在线态保持绿；可达性布尔离线同样为灰', () => {
    const online = render(statusBadge('online'));
    expect(dot(online.container).style.backgroundColor).toBe('rgb(82, 196, 26)');
    online.unmount();
    const unreachable = render(reachableBadge(false, '未启动'));
    expect(dot(unreachable.container).style.backgroundColor).toBe('rgb(148, 163, 184)');
    expect(screen.getByText(/离线（未启动）/)).toBeInTheDocument();
  });
});
