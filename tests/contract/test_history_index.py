"""
模块职责：验证 history/ 归档索引覆盖率与摘要卡契约（W40）。
设计关联（DesignRef）：docs/standards/doc-governance.md
实现状态：Current
被测代码：docs/history/
守护面：文档结构与导航
失效后果：归档文档不可查、查不准，agent 被迫读全文，上下文支出失控
说明：W40 约定只落在索引与契约守护，不写 standards、不立 ADR。
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HIST = ROOT / "docs" / "history"
PLAN_HIST = HIST / "plans"
MONTHS = ("2026-08", "2026-09", "2026-10", "2026-11")
CARD_RE = re.compile(
    r"<!--\s*HIST-SUMMARY\s*\n"
    r"任务ID：(?P<tid>[^\n]+)\n"
    r"主题：(?P<subject>[^\n]+)\n"
    r"结论：(?P<conclusion>[^\n]+)\n"
    r"关闭日期：(?P<date>[^\n]+)\n"
    r"承接文档：(?P<carry>[^\n]+)\n"
    r"\s*-->"
)
ALLOWED_CONCLUSIONS = {"Achieved", "Partial", "Not Applicable", "Superseded", "Historical", "Archived"}


def plan_files(month):
    return sorted(
        p for p in (PLAN_HIST / month).glob("*.md")
        if p.name != "index.md" and not p.name.endswith(".summary.md")
    )


def test_l2_month_indexes_exist_and_cover_every_archived_plan():
    for month in MONTHS:
        index = PLAN_HIST / month / "index.md"
        assert index.is_file(), month
        content = index.read_text(encoding="utf-8")
        for path in plan_files(month):
            assert path.name in content, f"{month} 索引缺登记：{path.name}"
        # 索引行数 = 归档 md 数，防止登记后删正文留下死链
        registrations = [ln for ln in content.splitlines() if ln.startswith("| ") and ".md](" in ln]
        assert len(registrations) == len(plan_files(month)), (month, len(registrations), len(plan_files(month)))


def test_every_archived_plan_carries_summary_card():
    for month in MONTHS:
        for path in plan_files(month):
            match = CARD_RE.search(path.read_text(encoding="utf-8"))
            assert match, f"缺摘要卡：{path}"
            conclusion = match.group("conclusion").strip()
            assert conclusion in ALLOWED_CONCLUSIONS, (path, conclusion)
            assert match.group("tid").strip(), path
            assert match.group("subject").strip(), path
            assert match.group("date").strip(), path


def test_archived_plan_summary_cards_match_index_rows():
    for month in MONTHS:
        content = (PLAN_HIST / month / "index.md").read_text(encoding="utf-8")
        for path in plan_files(month):
            card = CARD_RE.search(path.read_text(encoding="utf-8"))
            assert card, path
            row = next(ln for ln in content.splitlines() if f"]({path.name})" in ln)
            assert card.group("tid").strip() in row, (path, "任务ID 与索引不符")
            assert card.group("conclusion").strip() in row, (path, "结论与索引不符")


def test_l1_index_navigates_all_l2_indexes_and_non_plan_archives():
    content = (HIST / "index.md").read_text(encoding="utf-8")
    for month in MONTHS:
        assert f"plans/{month}/index.md" in content, month
    for required in ("adr/v0.1/index.md", "adr/v1.1/index.md", "standards/governance-contract.md"):
        assert required in content, required


def test_index_rows_are_short_enough_for_cheap_scanning():
    for month in MONTHS:
        content = (PLAN_HIST / month / "index.md").read_text(encoding="utf-8")
        for ln in content.splitlines():
            if ".md)" in ln and ln.startswith("| "):
                assert len(ln) <= 300, (month, len(ln))
