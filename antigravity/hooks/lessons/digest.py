"""方案 A 复盘底座：读取项目 .ai314/inbox.jsonl 与会话状态，生成紧凑复盘摘要并支持清理。"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from . import inbox

KIND_ORDER = ("correction", "rework", "test_flip", "tool_fail", "ok")
KIND_LABELS = {
    "correction": "人工纠偏 (correction)",
    "rework": "反复返工 (rework)",
    "test_flip": "测试先挂后过 (test_flip)",
    "tool_fail": "命令连续失败 (tool_fail)",
    "ok": "直接 OK 的提问 (ok)",
}


def collect(proj: inbox.Project, limit: int = 50) -> dict:
    """汇总项目 inbox 信号、最近会话列表及 docs/ai314/lessons.md 状态。"""
    all_items = proj.items()
    items = all_items[: max(0, limit)]
    by_kind = dict(Counter(it.get("kind", "unknown") for it in items))
    grouped: dict[str, list[dict]] = {k: [] for k in KIND_ORDER}
    for it in items:
        k = it.get("kind", "unknown")
        grouped.setdefault(k, []).append(it)
    sessions_raw = proj.state().get("sessions") or {}
    sessions = [
        {"id": sid, "transcript": info.get("transcript", "")}
        for sid, info in sessions_raw.items()
        if isinstance(info, dict)
    ]
    lessons_path = Path(proj.root) / "docs/ai314/lessons.md"
    lessons_lines = len(lessons_path.read_text(encoding="utf-8").splitlines()) if lessons_path.is_file() else 0
    return {
        "project": str(proj.root),
        "total": len(all_items),
        "shown": len(items),
        "by_kind": by_kind,
        "items": grouped,
        "sessions": sessions,
        "lessons_path": str(lessons_path),
        "lessons_exists": lessons_path.is_file(),
        "lessons_lines": lessons_lines,
    }


def _one_line(s: str, n: int = 160) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n] + "…"


def format_markdown(data: dict) -> str:
    """将 collect() 结果渲染为高信噪比 Markdown 复盘摘要。"""
    if data["total"] == 0:
        return f"项目 `{data['project']}` 的 `.ai314/inbox.jsonl` 为空，暂无待复盘信号。\n"
    out = [
        "# AI314 经验复盘摘要",
        "",
        f"- 项目：`{data['project']}`",
        f"- 待复盘信号：{data['total']} 条（本次展示 {data['shown']} 条）",
        f"- 现有经验文件：`{data['lessons_path']}`"
        + (f"（{data['lessons_lines']} 行）" if data["lessons_exists"] else "（尚未创建）"),
        f"- 最近记录会话：{len(data['sessions'])} 个",
        "",
    ]
    summary = " / ".join(f"{k}: {data['by_kind'][k]}" for k in data["by_kind"])
    out += [f"分布：{summary}", ""]
    for k in (*KIND_ORDER, *(x for x in data["items"] if x not in KIND_ORDER)):
        rows = data["items"].get(k) or []
        if not rows:
            continue
        out += [f"## {KIND_LABELS.get(k, k)}（{len(rows)}）", ""]
        for r in rows:
            if k == "ok":
                line = f"- 提问：{_one_line(r.get('prev', ''))}（回复：{r.get('user', '')}）"
            elif k in ("test_flip", "tool_fail"):
                line = f"- 命令：`{_one_line(r.get('cmd', ''), 100)}`｜证据：{_one_line(r.get('tail', ''), 120)}"
            else:
                files = ", ".join(r.get("files") or [])
                parts = [f"用户：{_one_line(r.get('user', ''))}"]
                if r.get("prev"):
                    parts.append(f"AI：{_one_line(r['prev'], 120)}")
                if files:
                    parts.append(f"文件：`{files}`")
                if r.get("tail"):
                    parts.append(f"备注：{_one_line(r['tail'], 80)}")
                line = "- " + "｜".join(parts)
            out.append(line)
        out.append("")
    return "\n".join(out)


def clear_inbox(proj: inbox.Project, count: int | None = None) -> int:
    """在项目锁下清理前 count 条（或全部）已复盘 inbox 条目，返回实际清理数。"""
    with proj.lock() as got:
        if not got:
            raise RuntimeError("busy: another capture/distill is running")
        total = len(proj.items())
        n = total if count is None else max(0, min(count, total))
        if n > 0:
            proj.drop(n)
        return n
