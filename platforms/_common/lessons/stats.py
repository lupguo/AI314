"""持久化指标统计：按 ISO 周汇总纠偏率、无效 OK 率、返工率与卡壳率（仅标准库）。"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from . import inbox

KINDS = ("correction", "ok", "rework", "test_flip", "tool_fail")


def _parse_ts(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _summarize(rows: list[dict]) -> dict:
    sessions = len({r.get("session") for r in rows if r.get("session")})
    counts = {k: 0 for k in KINDS}
    for r in rows:
        for k, v in (r.get("counts") or {}).items():
            if isinstance(v, (int, float)):
                counts[k] = counts.get(k, 0) + int(v)
    def rate(val: int) -> float:
        return round(val / sessions, 2) if sessions else 0.0
    return {
        "sessions": sessions,
        "counts": counts,
        "correction_per_session": rate(counts["correction"]),
        "ok_per_session": rate(counts["ok"]),
        "rework_per_session": rate(counts["rework"]),
        "friction_per_session": rate(counts["tool_fail"] + counts["test_flip"]),
    }


def _load_rows(proj: inbox.Project) -> tuple[str, list[dict]]:
    rows = proj.metrics()
    if rows:
        return "metrics", rows
    items = proj.items()
    sessions = proj.state().get("sessions") or {}
    if not items and not sessions:
        return "empty", []
    fallback: list[dict] = []
    seen: set[str] = set()
    for it in items:
        sid = it.get("session", "")
        if sid:
            seen.add(sid)
        k = it.get("kind", "")
        fallback.append({
            "ts": it.get("ts", ""),
            "session": sid,
            "platform": it.get("platform", ""),
            "counts": {k: 1} if k else {},
        })
    for sid in sessions:
        if sid and sid not in seen:
            fallback.append({"ts": "", "session": sid, "platform": "", "counts": {}})
    return "inbox_fallback", fallback


def collect(proj: inbox.Project, days: int | None = None, now: datetime | None = None) -> dict:
    """汇总项目指标，支持按最近 days 天过滤与 ISO 周分组。"""
    source, rows = _load_rows(proj)
    cutoff = (now or datetime.now()) - timedelta(days=days) if (days is not None and days > 0) else None
    filtered: list[dict] = []
    buckets: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        dt = _parse_ts(r.get("ts"))
        if cutoff is not None and (dt is None or dt < cutoff):
            continue
        filtered.append(r)
        if dt is not None:
            iso = dt.isocalendar()
            buckets[f"{iso.year}-W{iso.week:02d}"].append(r)
        else:
            buckets["unknown"].append(r)
    weeks = [{"week": wk, **_summarize(buckets[wk])} for wk in sorted(buckets)]
    base_dir = Path(proj.root) / "docs/ai314/base"
    base_docs = len(list(base_dir.glob("*.md"))) if base_dir.is_dir() else 0
    lessons_path = Path(proj.root) / "docs/ai314/lessons.md"
    lessons_exists = lessons_path.is_file()
    lessons_lines = len(lessons_path.read_text(encoding="utf-8").splitlines()) if lessons_exists else 0
    return {
        "project": str(proj.root),
        "source": source,
        "days": days,
        "weeks": weeks,
        "total": _summarize(filtered),
        "docs": {"base_count": base_docs, "lessons_exists": lessons_exists, "lessons_lines": lessons_lines},
    }


def format_markdown(data: dict) -> str:
    """将 collect() 结果渲染为简洁 Markdown 统计表。"""
    if data["source"] == "empty" or data["total"]["sessions"] == 0:
        return f"项目 `{data['project']}` 暂无统计数据。\n"
    docs = data["docs"]
    lessons_txt = f"{docs['lessons_lines']} 行" if docs["lessons_exists"] else "未创建"
    period = f"近 {data['days']} 天" if data["days"] else "全部历史"
    out = [
        "# AI314 效果统计",
        "",
        f"- 项目：`{data['project']}`｜范围：{period}｜来源：`{data['source']}`",
        f"- 文档底座：`docs/ai314/base/` {docs['base_count']} 篇｜`lessons.md`：{lessons_txt}",
        "",
        "| 周期 | 会话 | 纠偏/会话 | OK/会话 | 返工/会话 | 卡壳/会话 |",
        "| :-- | --: | --: | --: | --: | --: |",
    ]
    for w in data["weeks"]:
        out.append(
            f"| {w['week']} | {w['sessions']} | {w['correction_per_session']:.2f} "
            f"| {w['ok_per_session']:.2f} | {w['rework_per_session']:.2f} | {w['friction_per_session']:.2f} |"
        )
    t = data["total"]
    out.append(
        f"| **汇总** | {t['sessions']} | {t['correction_per_session']:.2f} "
        f"| {t['ok_per_session']:.2f} | {t['rework_per_session']:.2f} | {t['friction_per_session']:.2f} |"
    )
    dated = [w for w in data["weeks"] if w["week"] != "unknown"]
    if len(dated) >= 2:
        prev, cur = dated[-2], dated[-1]
        dc = cur["correction_per_session"] - prev["correction_per_session"]
        do = cur["ok_per_session"] - prev["ok_per_session"]
        out += ["", f"趋势（{prev['week']} → {cur['week']}）：纠偏/会话 {dc:+.2f}，OK/会话 {do:+.2f}。"]
    else:
        out += ["", "趋势：仅 1 个有效周期，建议连续积累 2 周后观察变化曲线。"]
    return "\n".join(out) + "\n"
