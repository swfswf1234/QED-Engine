---
name: qed-frontend-check
description: "Use after changing web-ui (8903) frontend code — verifies the change in a real browser before claiming completion. Trigger on 前端验证, 浏览器验证, frontend check, UI 验收."
---

# QED 前端浏览器验证（8903）

UI 改动必须在真实浏览器中验证；具体操作步骤统一见 `docs/guides/development.md`「Qoder 浏览器验证」。
本技能只保留触发与判定，不绑定端专有工具名。

## 前置

1. 确认 8903 前端与 8900 后端在运行；前端改动已先执行 `npm run build`。
2. 比对 8903 实际加载的 `assets/index-*.js` 与 `web-ui/dist/index.html` 的哈希；不一致即仍在查看旧产物。
3. 新开页面或加 `?v=<批次>` 强刷；接口新腿先确认 8900 已重载并在 `openapi.json` 中可见。
4. 前端唯一数据入口是 8900（ADR 0007）；发现直连 8901/8902 的请求即记录为回归。

## 判定

- 按开发指南完成黄金路径、控制台/网络检查、边界态与三档宽度实测，并留存截图或等价读数。
- 任一步失败：转 `systematic-debugging` 定位根因，修复后整条路径重跑。
- 无法启动服务或浏览器不可用时，明确声明「未做浏览器验证」，不得声称 UI 完成；静态类型检查与测试通过不等于功能正确。
