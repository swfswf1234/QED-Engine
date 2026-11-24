"""只读：design 目录各文档的 设计状态／确认状态 总览。"""
import glob
import io
import re

for path in sorted(glob.glob("docs/design/**/*.md", recursive=True)):
    text = io.open(path, encoding="utf-8").read()[:800]
    design = re.search(r"设计状态：(\S+)", text)
    confirm = re.search(r"确认状态：(\S+)", text)
    if confirm:
        print(f"{path:58} {design.group(1) if design else '-':12} {confirm.group(1)}")
