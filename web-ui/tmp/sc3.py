"""静态核验 v3：新状态模型（2026-11-22 用户令）——只剩正常 + 系统异常两类。"""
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

# B. 系统异常直报（三处）
check("练习数据读取失败已直报", "练习数据读取失败" in code)
check("解答读取失败已直报", "解答读取失败" in code)
check("课程目录不可达已直报", "课程目录不可达" in code)
check("无「重试」按钮文案", "重\\s*试" not in code and ">重试<" not in code)

# C. 空题列按异常处理（不再分支成业务空态）
check("空题列走 practice-error", "practice-error" in code)

# D. 测试同口径
check("测试断言空题列＝异常", "空题列不再有业务空态" in test)
check("测试不再断言旧空态话术", "这个领域还没有可练的题" not in test)
check("测试不再断言「还没学到」", "这些课程还没学到" not in test)
check("测试不再断言「没配齐解答」", "这些题还没配齐解答" not in test)

# E. 原型只留四态 + 两叠加
old = [i for i in ["s-empty-nodomain", "s-empty-notopic", "s-empty-gated",
                   "s-empty-unsolved", "s-empty-practice", "s-sol-failed"]
       if i in proto]
check("原型已无旧空态元素", not old, str(old))
for i in ["s-normal", "s-loading", "s-error-plan", "s-error-solution"]:
    check(f"原型含 {i}", i in proto)

# F. 按钮顺序与位置（真实代码）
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
