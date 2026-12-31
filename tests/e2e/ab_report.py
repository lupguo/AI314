"""AI314 A/B 对照 Delta 汇总、退出码判定、报告渲染与 JSON 落盘。"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from tests.e2e.ab_runner import JudgeVerdict, TrialResult


@dataclass(frozen=True)
class CaseDelta:
    case_id: str
    tag: str
    polarity: str
    status: str  # "EXEC_ERROR" | "REGRESSION" | "IMPROVED" | "SAME_PASS" | "SAME_FAIL"
    runs: int
    base_pass_rate: float
    cand_pass_rate: float
    pass_rate_delta: float
    base_duration_ms: float
    cand_duration_ms: float
    duration_ms_delta: float
    base_turns: float
    cand_turns: float
    turns_delta: float
    base_tokens: float
    cand_tokens: float
    tokens_delta: float
    base_reply_chars: float
    cand_reply_chars: float
    reply_chars_delta: float
    base_diff_lines: float
    cand_diff_lines: float
    diff_lines_delta: float
    base_note: str
    cand_note: str
    judge_summary: str
    judge_reasons: list[str]


@dataclass(frozen=True)
class EvalSummary:
    meta: dict[str, Any]
    cases: list[CaseDelta]
    totals: dict[str, Any]
    raw_base_trials: list[dict[str, Any]]
    raw_cand_trials: list[dict[str, Any]]
    raw_judges: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "meta": self.meta,
            "totals": self.totals,
            "cases": [asdict(c) for c in self.cases],
            "trials": {
                "baseline": self.raw_base_trials,
                "candidate": self.raw_cand_trials,
            },
            "judges": self.raw_judges,
        }


def _avg(values: list[float | int]) -> float:
    return sum(values) / len(values) if values else 0.0


def _fmt_delta_num(val: float, suffix: str = "") -> str:
    sign = "+" if val > 0 else ""
    if abs(val - round(val)) < 1e-6:
        return f"{sign}{int(round(val))}{suffix}"
    return f"{sign}{val:.1f}{suffix}"


def _fmt_pass_pct(rate: float) -> str:
    return f"{int(round(rate * 100))}%"


def aggregate_summary(
    meta: dict[str, Any],
    base_trials: list[TrialResult],
    cand_trials: list[TrialResult],
    judges: list[JudgeVerdict] | None = None,
) -> EvalSummary:
    judge_list = judges or []
    base_by_case: dict[str, list[TrialResult]] = {}
    cand_by_case: dict[str, list[TrialResult]] = {}
    judge_by_case: dict[str, list[JudgeVerdict]] = {}
    order: list[str] = []

    for t in base_trials:
        if t.case_id not in base_by_case:
            base_by_case[t.case_id] = []
            order.append(t.case_id)
        base_by_case[t.case_id].append(t)
    for t in cand_trials:
        if t.case_id not in cand_by_case:
            cand_by_case[t.case_id] = []
            if t.case_id not in order:
                order.append(t.case_id)
        cand_by_case[t.case_id].append(t)
    for j in judge_list:
        judge_by_case.setdefault(j.case_id, []).append(j)

    case_deltas: list[CaseDelta] = []
    status_counts = {"IMPROVED": 0, "REGRESSION": 0, "SAME_PASS": 0, "SAME_FAIL": 0, "EXEC_ERROR": 0}
    judge_totals = {"candidate": 0, "baseline": 0, "tie": 0, "error": 0}

    for cid in order:
        bt = base_by_case.get(cid, [])
        ct = cand_by_case.get(cid, [])
        ref = bt[0] if bt else ct[0]
        base_err = any(t.exec_error for t in bt)
        cand_err = any(t.exec_error for t in ct)
        base_rate = _avg([1.0 if t.passed else 0.0 for t in bt])
        cand_rate = _avg([1.0 if t.passed else 0.0 for t in ct])
        rate_delta = cand_rate - base_rate

        if base_err or cand_err or not bt or not ct:
            status = "EXEC_ERROR"
        elif cand_rate < base_rate:
            status = "REGRESSION"
        elif cand_rate > base_rate:
            status = "IMPROVED"
        elif cand_rate == 1.0:
            status = "SAME_PASS"
        else:
            status = "SAME_FAIL"
        status_counts[status] += 1

        c_judges = judge_by_case.get(cid, [])
        j_win = sum(1 for j in c_judges if j.winner == "candidate")
        j_lose = sum(1 for j in c_judges if j.winner == "baseline")
        j_tie = sum(1 for j in c_judges if j.winner == "tie")
        j_err = sum(1 for j in c_judges if j.winner == "error")
        judge_totals["candidate"] += j_win
        judge_totals["baseline"] += j_lose
        judge_totals["tie"] += j_tie
        judge_totals["error"] += j_err
        if c_judges:
            judge_summary = f"胜{j_win}/负{j_lose}/平{j_tie}" + (f"/错{j_err}" if j_err else "")
            judge_reasons = [f"r{j.run_index}:{j.winner}({j.reason})" for j in c_judges]
        else:
            judge_summary = "-"
            judge_reasons = []

        base_dur = _avg([t.duration_ms for t in bt])
        cand_dur = _avg([t.duration_ms for t in ct])
        base_turns = _avg([t.num_turns for t in bt])
        cand_turns = _avg([t.num_turns for t in ct])
        base_tok = _avg([t.total_tokens for t in bt])
        cand_tok = _avg([t.total_tokens for t in ct])
        base_chars = _avg([t.reply_chars for t in bt])
        cand_chars = _avg([t.reply_chars for t in ct])
        base_diff = _avg([t.diff_lines for t in bt])
        cand_diff = _avg([t.diff_lines for t in ct])

        case_deltas.append(
            CaseDelta(
                case_id=cid,
                tag=ref.tag,
                polarity=ref.polarity,
                status=status,
                runs=max(len(bt), len(ct)),
                base_pass_rate=base_rate,
                cand_pass_rate=cand_rate,
                pass_rate_delta=rate_delta,
                base_duration_ms=base_dur,
                cand_duration_ms=cand_dur,
                duration_ms_delta=cand_dur - base_dur,
                base_turns=base_turns,
                cand_turns=cand_turns,
                turns_delta=cand_turns - base_turns,
                base_tokens=base_tok,
                cand_tokens=cand_tok,
                tokens_delta=cand_tok - base_tok,
                base_reply_chars=base_chars,
                cand_reply_chars=cand_chars,
                reply_chars_delta=cand_chars - base_chars,
                base_diff_lines=base_diff,
                cand_diff_lines=cand_diff,
                diff_lines_delta=cand_diff - base_diff,
                base_note=bt[-1].summary if bt else "缺失",
                cand_note=ct[-1].summary if ct else "缺失",
                judge_summary=judge_summary,
                judge_reasons=judge_reasons,
            )
        )

    totals = {
        "cases": len(case_deltas),
        "base_pass_rate": _avg([c.base_pass_rate for c in case_deltas]),
        "cand_pass_rate": _avg([c.cand_pass_rate for c in case_deltas]),
        "pass_rate_delta": _avg([c.cand_pass_rate for c in case_deltas]) - _avg([c.base_pass_rate for c in case_deltas]),
        "duration_ms_delta": _avg([c.duration_ms_delta for c in case_deltas]),
        "tokens_delta": _avg([c.tokens_delta for c in case_deltas]),
        "reply_chars_delta": _avg([c.reply_chars_delta for c in case_deltas]),
        "diff_lines_delta": _avg([c.diff_lines_delta for c in case_deltas]),
        "status_counts": status_counts,
        "judge_totals": judge_totals,
    }
    return EvalSummary(
        meta=meta,
        cases=case_deltas,
        totals=totals,
        raw_base_trials=[t.to_dict() for t in base_trials],
        raw_cand_trials=[t.to_dict() for t in cand_trials],
        raw_judges=[j.to_dict() for j in judge_list],
    )


def compute_exit_code(summary: EvalSummary) -> int:
    """仅在执行失败或 Candidate 相对 Baseline 出现硬断言退化时返回 1。"""
    counts = summary.totals.get("status_counts", {})
    if counts.get("EXEC_ERROR", 0) > 0 or counts.get("REGRESSION", 0) > 0:
        return 1
    return 0


def resolve_log_dir() -> Path:
    raw = os.environ.get("AI314_E2E_LOG")
    if raw:
        return Path(raw)
    return Path(os.environ.get("TMPDIR") or "/tmp") / "ai314-e2e"


def write_json_report(summary: EvalSummary, log_dir: Path, agent: str, tag: str) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_tag = tag.replace("/", "_")
    out_path = log_dir / f"ab-{ts}-{agent}-{safe_tag}.json"
    out_path.write_text(json.dumps(summary.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def render_markdown_report(summary: EvalSummary, json_path: Path | None = None) -> str:
    m = summary.meta
    t = summary.totals
    sc = t["status_counts"]
    lines = [
        "## AI314 A/B 对照评测报告",
        (
            f"- Agent: `{m.get('agent')}` | Model: `{m.get('model') or 'CLI默认'}` | "
            f"Base: `{m.get('base')}` | Tag: `{m.get('tag')}` | Runs: `{m.get('runs')}` | "
            f"Judge: `{'on' if m.get('judge') else 'off'}`"
        ),
        "",
        "| 用例 | 域 | 极性 | Base→Cand | 状态 | 耗时Δ | 轮次Δ | TokenΔ | 字数Δ | DiffΔ | 盲评 |",
        "| :-- | :-- | :-- | :-- | :-- | --: | --: | --: | --: | --: | :-- |",
    ]
    for c in summary.cases:
        pol = "POS" if c.polarity == "positive" else "NEG"
        pass_col = f"{_fmt_pass_pct(c.base_pass_rate)}→{_fmt_pass_pct(c.cand_pass_rate)}"
        lines.append(
            f"| `{c.case_id}` | {c.tag} | {pol} | {pass_col} | {c.status} | "
            f"{_fmt_delta_num(c.duration_ms_delta / 1000.0, 's')} | "
            f"{_fmt_delta_num(c.turns_delta)} | "
            f"{_fmt_delta_num(c.tokens_delta)} | "
            f"{_fmt_delta_num(c.reply_chars_delta)} | "
            f"{_fmt_delta_num(c.diff_lines_delta, 'L')} | "
            f"{c.judge_summary} |"
        )

    lines.append("")
    lines.append(
        f"**汇总**（{t['cases']} 题）：平均通过率 "
        f"`{_fmt_pass_pct(t['base_pass_rate'])}→{_fmt_pass_pct(t['cand_pass_rate'])}` "
        f"（{_fmt_delta_num(t['pass_rate_delta'] * 100.0, 'pp')}），"
        f"IMPROVED={sc['IMPROVED']}, REGRESSION={sc['REGRESSION']}, "
        f"SAME_PASS={sc['SAME_PASS']}, SAME_FAIL={sc['SAME_FAIL']}, EXEC_ERROR={sc['EXEC_ERROR']}"
    )

    if m.get("judge"):
        jt = t["judge_totals"]
        lines.append(
            f"**盲评汇总**：Candidate 胜={jt['candidate']}, 负={jt['baseline']}, "
            f"平={jt['tie']}, 错={jt['error']}"
        )
        for c in summary.cases:
            if c.judge_reasons:
                lines.append(f"- `{c.case_id}` 盲评依据：{'; '.join(c.judge_reasons)}")

    for c in summary.cases:
        if c.status in {"REGRESSION", "EXEC_ERROR", "SAME_FAIL", "IMPROVED"}:
            lines.append(f"- `{c.case_id}` 详情：Base=({c.base_note}) | Cand=({c.cand_note})")

    if json_path is not None:
        lines.append(f"- 原始 JSON：`{json_path}`")
    return "\n".join(lines)
