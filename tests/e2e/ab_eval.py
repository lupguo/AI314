#!/usr/bin/env python3
"""AI314 宪法与 Skill 改动 A/B 对照评测 CLI 入口（零第三方依赖）。"""
from __future__ import annotations

import argparse
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.e2e.ab_cases import VALID_TAGS, select_cases
from tests.e2e.ab_report import (
    aggregate_summary,
    compute_exit_code,
    render_markdown_report,
    resolve_log_dir,
    write_json_report,
)
from tests.e2e.ab_runner import (
    AgyPluginSession,
    JudgeVerdict,
    TrialResult,
    build_ref_artifact,
    build_workspace_artifact,
    execute_trial,
    parse_env_overrides,
    platform_for_agent,
    run_blind_judge,
    validate_git_ref,
)


def _positive_int(raw: str) -> int:
    try:
        val = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"必须为正整数，当前值: {raw!r}") from exc
    if val <= 0:
        raise argparse.ArgumentTypeError(f"必须为正整数，当前值: {raw!r}")
    return val


def build_parser() -> argparse.ArgumentParser:
    default_timeout = int(os.environ.get("EVAL_TIMEOUT", "180"))
    ap = argparse.ArgumentParser(description="AI314 A/B 对照评测运行器")
    ap.add_argument("--agent", choices=("tclaude", "agy"), default="tclaude", help="执行端（默认 tclaude）")
    ap.add_argument("--base", default="HEAD", help="对照组基线：bare 或任意 git ref（默认 HEAD）")
    ap.add_argument("--tag", choices=("all", *VALID_TAGS), default="all", help="评测切片（默认 all）")
    ap.add_argument("--runs", type=_positive_int, default=1, help="每题重复采样轮次（默认 1）")
    ap.add_argument("--judge", action="store_true", help="开启匿名成对盲评 Judge（默认关闭）")
    ap.add_argument("--model", default="", help="固定模型名（留空使用 CLI 默认）")
    ap.add_argument("--timeout", type=_positive_int, default=default_timeout, help="单次执行超时秒数")
    ap.add_argument("--seed", type=int, default=None, help="Judge X/Y 随机化种子（可选）")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cases = select_cases(args.tag)
        env = parse_env_overrides(os.environ.get("AGY_ENV", "") if args.agent == "agy" else "")
        if args.base != "bare":
            base_resolved = validate_git_ref(REPO_ROOT, args.base)
        else:
            base_resolved = "bare"
    except ValueError as exc:
        print(f"参数校验失败: {exc}", file=sys.stderr)
        return 2

    bin_path = os.environ.get("AGY_BIN", "agy") if args.agent == "agy" else os.environ.get("CLAUDE_BIN", args.agent)
    if not shutil.which(bin_path):
        print(f"未找到执行端 CLI: {bin_path}", file=sys.stderr)
        return 2

    platform = platform_for_agent(args.agent)
    model = args.model.strip() or None
    log_dir = resolve_log_dir()
    rng = random.Random(args.seed)

    tmp_root = Path(tempfile.mkdtemp(prefix="ai314-ab-build-"))
    base_trials: list[TrialResult] = []
    cand_trials: list[TrialResult] = []
    judges: list[JudgeVerdict] = []

    try:
        base_plugin_dir: Path | None = None
        if args.base != "bare":
            print(f"[build] 导出并构建 Baseline ({args.base} -> {platform})...")
            base_plugin_dir = build_ref_artifact(REPO_ROOT, args.base, platform, tmp_root)
        print(f"[build] 构建 Candidate (workspace -> {platform})...")
        cand_plugin_dir = build_workspace_artifact(REPO_ROOT, platform, tmp_root)

        def _run_arm(arm: str, plugin_dir: Path | None, target: list[TrialResult]) -> None:
            for run_idx in range(1, args.runs + 1):
                for case in cases:
                    print(f"[run] {arm} r{run_idx}/{args.runs} {case.id} ({args.agent})...", flush=True)
                    trial = execute_trial(
                        case,
                        arm,
                        run_idx,
                        agent=args.agent,
                        bin_path=bin_path,
                        plugin_dir=plugin_dir,
                        model=model,
                        timeout=args.timeout,
                        env=env,
                    )
                    tag = "PASS" if trial.passed else ("ERR" if trial.exec_error else "FAIL")
                    print(f"      -> {tag} ({trial.duration_ms / 1000.0:.1f}s, {trial.summary})", flush=True)
                    target.append(trial)

        def _run_judges() -> None:
            for run_idx in range(1, args.runs + 1):
                for case in cases:
                    bt = next(t for t in base_trials if t.case_id == case.id and t.run_index == run_idx)
                    ct = next(t for t in cand_trials if t.case_id == case.id and t.run_index == run_idx)
                    print(f"[judge] r{run_idx}/{args.runs} {case.id}...", flush=True)
                    verdict = run_blind_judge(
                        case,
                        bt,
                        ct,
                        agent=args.agent,
                        bin_path=bin_path,
                        model=model,
                        timeout=args.timeout,
                        env=env,
                        rng=rng,
                    )
                    print(f"        -> {verdict.winner} ({verdict.reason})", flush=True)
                    judges.append(verdict)

        if args.agent == "agy":
            with AgyPluginSession(agy_bin=bin_path, agy_env=os.environ.get("AGY_ENV", "")) as session:
                session.activate(base_plugin_dir)
                _run_arm("baseline", base_plugin_dir, base_trials)
                session.activate(cand_plugin_dir)
                _run_arm("candidate", cand_plugin_dir, cand_trials)
                if args.judge:
                    session.activate(None)
                    _run_judges()
        else:
            _run_arm("baseline", base_plugin_dir, base_trials)
            _run_arm("candidate", cand_plugin_dir, cand_trials)
            if args.judge:
                _run_judges()

        used_model = model or next((t.model for t in cand_trials + base_trials if t.model), "")
        meta = {
            "agent": args.agent,
            "model": used_model,
            "base": args.base,
            "base_resolved": base_resolved,
            "tag": args.tag,
            "runs": args.runs,
            "judge": args.judge,
            "timeout_s": args.timeout,
        }
        summary = aggregate_summary(meta, base_trials, cand_trials, judges)
        json_path = write_json_report(summary, log_dir, args.agent, args.tag)
        print()
        print(render_markdown_report(summary, json_path))
        return compute_exit_code(summary)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
