"""校验 .dsh/skills 技能正本的有效性。

`.dsh/skills/` 是 DSH 端技能的**唯一正本**，随仓库版本控制；本脚本只校验它自身，
不做任何镜像比对（原 `.qoder/skills/dsh` 镜像通道已取消）。

本脚本供人工与门禁调用，只读、不写文件。退出码 0 表示全部技能有效，1 表示有无效技能。
设计关联（DesignRef）：docs/standards/doc-governance.md
实现状态：Current
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = REPO_ROOT / ".dsh" / "skills"


def check_skill(skill_dir: Path) -> tuple[str, list[str]]:
    name = skill_dir.name
    problems: list[str] = []
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        return name, ["缺少 SKILL.md"]

    text = skill_file.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if len(parts) < 3:
        problems.append("frontmatter 未闭合")
        return name, problems

    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        problems.append(f"frontmatter YAML 无效: {exc.__class__.__name__}")
        return name, problems

    if not isinstance(meta, dict):
        return name, ["frontmatter 不是映射"]
    if meta.get("name") != name:
        problems.append(f"name={meta.get('name')!r} 与目录名不一致")
    if not meta.get("description"):
        problems.append("缺少 description")
    return name, problems


def main() -> int:
    if not SKILLS_ROOT.is_dir():
        print(f"技能目录不存在: {SKILLS_ROOT}")
        return 1

    total_files = 0
    skill_problems: list[list[str]] = []
    rows: list[tuple[str, int]] = []

    for skill_dir in sorted(p for p in SKILLS_ROOT.iterdir() if p.is_dir()):
        name, problems = check_skill(skill_dir)
        if problems:
            skill_problems.append([name, *problems])

        files = [f for f in skill_dir.rglob("*") if f.is_file()]
        total_files += len(files)
        rows.append((name, len(files)))

    print(f"{'技能':<34}{'文件数':>6}")
    for name, count in rows:
        print(f"{name:<34}{count:>6}")

    print(f"\n技能 {len(rows)} 个，文件 {total_files} 个")
    print(f"无效技能 {len(skill_problems)} 个")
    for entry in skill_problems:
        print(f"  无效 {entry[0]}: {'; '.join(entry[1:])}")

    if not rows:
        print("\n结论：不通过——技能目录下没有任何技能")
        return 1
    if skill_problems:
        print("\n结论：不通过")
        return 1
    print("\n结论：通过——全部技能有效")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
