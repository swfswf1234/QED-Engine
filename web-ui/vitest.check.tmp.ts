import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// 临时 vitest 配置：绕开 vite.config.ts 在受限执行下的 spawn EPERM（不落产物、仅本会话用）
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
  },
});
