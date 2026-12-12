import { describe, it, expect } from 'vitest';
import css from './admin-tokens.css?raw';

/**
 * REQ-193 2026-12-07：页脊/页顶回退 Git HEAD 原版（深蓝渐变顶栏 + 浅色可折叠侧栏，
 * 由 AppHeader 内联样式与 antd light Sider 承担），不再由 admin-tokens.css 提供
 * v4 的 B 中蓝脊竖脊与浅蓝纸带顶栏。本文件只保留页面区 token（step 2 再调整页面样式）。
 */
describe('后台管理面视觉 token（页脊/页顶已回退 HEAD，仅保留页面区）', () => {
  it('不再含 v4 中蓝脊竖脊与浅蓝纸带顶栏规则', () => {
    expect(css).not.toContain('linear-gradient(180deg, #2f60ad 0%, #244c92 100%)');
    expect(css).not.toContain('.qed-admin-rail');
    expect(css).not.toContain('.qed-admin-header');
    expect(css).not.toContain('linear-gradient(90deg, #f8fbff 0%, #ebf3ff 100%)');
  });

  it('保留页面区蓝图网格、白卡蓝角标与等宽读数（step 2 作用域）', () => {
    expect(css).toContain('.qed-admin .ant-layout-content');
    expect(css).toContain('background-size: 24px 24px, 24px 24px, 120px 120px, 120px 120px');
    expect(css).toContain('.qed-admin-console .ant-card::before');
    expect(css).toContain('.qed-admin-console .qed-mono');
    const declarations = css.replace(/\/\*[\s\S]*?\*\//g, '');
    expect(declarations).not.toContain('!important');
  });
});
