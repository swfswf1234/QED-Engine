"""静态核验 v2：只扫「真实代码」，排除注释与 docstring，避免误报。

vitest 在本会话受限执行下无法加载配置（spawn EPERM，REQ-177 壳已记录该边界），
故用文本核验覆盖结构性改动。
"""
import io
import re

SRC = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.tsx"
TEST = r"D:\coding\QED-Engine\web-ui\src\pages\Practice.test.tsx"

raw = io.open(SRC, encoding="utf-8").read()
test = io.open(TEST, encoding="utf-8").read()

# 去掉 /* ... */ 块注释与 // 行注释，只留真实代码
code = re.sub(r"/\*.*?\*/", "", raw, flags=re.S)
code = re.sub(r"^\s*//.*$", "", code, flags=re.M)

checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))


# 1) 异常口径
check("源码含「解答读取失败」", "解答读取失败" in code)
check("源码含「练习数据读取失败」", "练习数据读取失败" in code)
check("源码含「课程目录不可达」", "课程目录不可达" in code)
check("源码不含旧话术「可点「重试」再取一次」", "可点「重试」再取一次" not in code)
check("源码不含「课程目录暂时不可用」", "课程目录暂时不可用" not in code)
check("retrySolution 死代码已删", "retrySolution" not in code)

# 2) 测试断言同口径
check("测试含 solution-error 断言", "solution-error" in test)
check("测试含 practice-error 断言", "practice-error" in test)
check("测试断言不设重试按钮", "queryByRole('button', { name: /重\\s*试/ })" in test)
check("测试不再断言「暂时取不到解答」", "暂时取不到解答" not in test)

# 3) 动作行顺序（真实代码内的三处按钮文案）
i_prev = code.find("上一题")
i_toggle = code.find("'收起解答' : '查看解答'")
i_next = code.find("下一题")
check(
    "动作行顺序＝上一题 → 查看解答 → 下一题",
    -1 < i_prev < i_toggle < i_next,
    f"prev={i_prev} toggle={i_toggle} next={i_next}",
)

# 4) 动作行在解答框之后（按钮在题面/解答下方）
i_solbox = code.find('data-testid="solution-box"')
check("解答框在动作行之前", -1 < i_solbox < i_prev, f"solbox={i_solbox} prev={i_prev}")

# 5) 卡头口径
check("真实代码无「来源：」", "来源：" not in code)
check("无「第 N / M 题」", "第 N / M 题" not in code)

# 6) 禁词（只扫真实代码；注释里说明旧四区下线不算违规）
banned_hit = [
    token for token in
    ["今日面板", "题源工作区", "已梳习题", "错题本", "抽取", "确认入库",
     "提交作答", "复习队列", "该题暂无解答", "来源：", "弹窗"]
    if token in code
]
check("真实代码无课后练习旧四区禁词", not banned_hit, str(banned_hit))

ok = 0
for name, passed, detail in checks:
    print(("  PASS  " if passed else "  FAIL  ") + name + (f"  [{detail}]" if detail and not passed else ""))
    ok += passed
print(f"\n{ok}/{len(checks)} 项通过")
raise SystemExit(0 if ok == len(checks) else 1)
