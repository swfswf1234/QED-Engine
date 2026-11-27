---
name: qed-implement
description: Use when implementing code in the QED repos — locates the module via the repo's standard mapping (code-map), enforces TDD and the test isolation rules. Trigger on 实现, 编码, 写代码, 修改代码.
---

# QED 编码实现（code-map 定位 + TDD）

## 步骤

1. **定位模块**：在 `docs/architecture/code-map.md` 找到模块职责、状态、DesignRef 与关联测试；实现前对照 `design/` 与已批计划壳范围，缺失功能先回文档面补设计再裁决。
2. **先写测试**：涉及契约、状态机、迁移或行为变化时，先调用 `test-driven-development` 写失败测试，再写最小实现。
3. **遵守约束**：实现前读取 `docs/standards/code-standards.md`、`docs/standards/testing.md`、`docs/standards/storage-conventions.md`；测试隔离、数据根、TLS、密钥与来源适配器边界以这三份标准为准。
4. **同步映射**：模块新增、移动、删除或改变职责时，在同一变更内同步 code-map、文件头与关联测试；先用 `rg "旧路径"` 确认无残余引用。
5. **记录与验证**：把实现与取证写入承载壳的 `## 过程与证据` 节，再按 `qed-closeout` 执行门禁。

## 调试

遇到 bug 或测试失败，先调用 `systematic-debugging` 定位根因；可复现缺陷先补回归测试再修复。
