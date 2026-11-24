"""静态核验 v4：新状态模型（2026-11-22 用户令）。

修正 v3 的误报：测试里对旧空态话术的断言是 `not.toBeInTheDocument()`（守护其不出现），
属正确写法，不能按「文本出现即失败」判。
"""
import io
import re

SRC = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.tsx"
TEST = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.test.tsx"
PROTO = r"D:\coding\QED-Engine\web-ui\prototype\practice\index.html"

raw = io.open(SRC, encoding="utf-8").read()
test = io.open(TEST, encoding="utf-8").read()
proto = io.open(PROTO, encoding="utf-8").read()

code = re.sub(r"/\*.*?\*/", "", raw, flags=re.S)
code = re.sub(r"^\s*//.*$", "", code, flags=re.M)

checks = []
def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))

# A. 四类业务空态彻底消失（源码真实代码内）
for token in ["还没有可练的领域", "这个领域还没有可练的题",
              "这些课程还没学到", "这些题还没配齐解答"]:
    check(f"源码已无业务空态「{token}」", token not in code)
check("源码不再引用 Empty 组件", "Empty" not in code)

# B. 系统异常直报
check("练习数据读取失败已直报", "练习数据读取失败" in code)
check("解答读取失败已直报", "解答读取失败" in code)
check("课程目录不可达已直报", "课程目录不可达" in code)
check("源码无「重试」按钮", "重试" not in code)
check("空题列走 practice-error", "practice-error" in code)

# C. 测试同口径：凡出现旧空态话术的行，必须是 not.toBeInTheDocument() 反向断言
bad = []
for token in ["这个领域还没有可练的题", "这些课程还没学到", "这些题还没配齐解答",
              "还没有可练的领域"]:
    for line in test.splitlines():
        if token in line and "not.toBeInTheDocument" not in line:
            bad.append((token, line.strip()[:60]))
check("测试中旧空态话术只作反向断言", not bad, str(bad))
check("测试含「空题列不再有业务空态」用例", "空题列不再有业务空态" in test)

# D. 原型状态
old = [i for i in ["s-empty-nodomain", "s-empty-notopic", "s-empty-gated",
                   "s-empty-unsolved", "s-empty-practice", "s-sol-failed"]
       if i in proto]
check("原型已无旧空态元素", not old, str(old))
for i in ["s-normal", "s-loading", "s-error-plan", "s-error-solution"]:
    check(f"原型含 {i}", i in proto)

# E. 按钮顺序与位置
i_prev = code.find("上一题")
i_toggle = code.find("'收起解答' : '查看解答'")
i_next = code.find("下一题")
check("按钮顺序 上一题→查看解答→下一题", -1 < i_prev < i_toggle < i_next)
i_solbox = code.find('data-testid="solution-box"')
check("解答框在动作行之前", -1 < i_solbox < i_prev)

ok = 0
for name, passed, detail in checks:
    print(("  PASS  " if passed else "  FAIL  ") + name + (f"  [{detail}]" if detail and not passed else ""))
    ok += passed
print(f"\n{ok}/{len(checks)} 项通过")
raise SystemExit(0 if ok == len(checks) else 1)
