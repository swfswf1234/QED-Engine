"""终验：原型已确认、实现按原型对齐（2026-11-22 用户令）。"""
import io
import re

SRC = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.tsx"
TEST = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.test.tsx"
HELP = r"D:\coding\QED-Engine\web-ui\src\help\sections.ts"
HELPTEST = r"D:\coding\QED-Engine\web-ui\src\help\helpPages.test.ts"
PROTO = r"D:\coding\QED-Engine\web-ui\prototype\practice\index.html"
PROTOREADME = r"D:\coding\QED-Engine\web-ui\prototype\practice\README.md"
DESIGN = r"D:\coding\QED-Engine\docs\design\frontend\learning-practice-ui.md"

src = io.open(SRC, encoding="utf-8").read()
test = io.open(TEST, encoding="utf-8").read()
help_ = io.open(HELP, encoding="utf-8").read()
helptest = io.open(HELPTEST, encoding="utf-8").read()
proto = io.open(PROTO, encoding="utf-8").read()
readme = io.open(PROTOREADME, encoding="utf-8").read()
design = io.open(DESIGN, encoding="utf-8").read()

code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
code = re.sub(r"^\s*//.*$", "", code, flags=re.M)

OLD = ["这个领域还没有可练的题", "这些课程还没学到", "这些题还没配齐解答",
       "还没有可练的领域", "课程目录暂时不可用", "暂时取不到解答"]

checks = []
def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))

# 1) 实现（真实代码）不含任何旧空态/旧重试话术
for t in OLD:
    check(f"实现无旧话术「{t}」", t not in code)
check("实现无「重试」按钮文案", "重试" not in code)
check("实现不再引用 Empty", "Empty" not in code)

# 2) 三处系统异常直报
for t in ["练习数据读取失败", "解答读取失败", "课程目录不可达"]:
    check(f"实现直报「{t}」", t in code)

# 3) 用户手册不再描述旧空态
for t in ["这个领域还没有可练的题", "这些课程还没学到", "这些题还没配齐解答"]:
    check(f"手册无「{t}」", t not in help_)
check("手册已写「只列有题的领域」", "领域下拉里只列有题的领域" in help_)
check("手册已写异常直报口径", "练习数据读取失败" in help_)

# 4) 设计档已改口径
check("设计档写明只剩两类状态", "只有**正常**与**系统异常**" in design or "正常" in design and "系统异常" in design)
check("设计档已删三类空态表述", "三类空态分开说（§6）" not in design)

# 5) 原型 README 已确认
check("README 标记已确认", "已确认" in readme)
check("README 六态表", "六种" in readme or "六态" in readme)

# 6) 原型无旧空态元素
old_el = [i for i in ["s-empty-nodomain", "s-empty-notopic", "s-empty-gated",
                      "s-empty-unsolved", "s-empty-practice", "s-sol-failed"] if i in proto]
check("原型无旧空态元素", not old_el, str(old_el))

# 7) 按钮顺序与位置
i_prev = code.find("上一题"); i_tog = code.find("'收起解答' : '查看解答'"); i_next = code.find("下一题")
check("按钮顺序 上一题→查看解答→下一题", -1 < i_prev < i_tog < i_next)
i_sb = code.find('data-testid="solution-box"')
check("解答框在动作行之前", -1 < i_sb < i_prev)

ok = 0
for name, passed, detail in checks:
    print(("  PASS  " if passed else "  FAIL  ") + name + (f"  [{detail}]" if detail and not passed else ""))
    ok += passed
print(f"\n{ok}/{len(checks)} 项通过")
raise SystemExit(0 if ok == len(checks) else 1)
