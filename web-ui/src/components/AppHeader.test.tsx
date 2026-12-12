import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AppHeader from './AppHeader';

/**
 * REQ-193 2026-12-07：顶栏回退 Git HEAD 原版——单一品牌形态（深蓝渐变 + 白字 +
 * 「从公理到证明」），不再有 v4 的 tone="admin" 浅蓝纸带与 AdminHeaderStatus 读数。
 */
describe('AppHeader 顶栏（HEAD 原版单形态）', () => {
  it('保持深蓝渐变与「从公理到证明」，无管理台副标题/状态读数', () => {
    const { container } = render(<MemoryRouter><AppHeader /></MemoryRouter>);
    const header = container.querySelector('.ant-layout-header') as HTMLElement;
    expect(header.style.background).toContain('linear-gradient');
    expect(header.classList.contains('qed-admin-header')).toBe(false);
    expect(screen.getByText('QED-Engine')).toBeInTheDocument();
    expect(screen.getByText('从公理到证明')).toBeInTheDocument();
    expect(screen.queryByText('后台管理 / 控制台')).not.toBeInTheDocument();
    expect(screen.queryByText('GATEWAY')).not.toBeInTheDocument();
  });
});
