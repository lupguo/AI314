---
name: execute
description: 仅显式 /ai314:execute：执行计划或M级SPEC并终验
---
# execute: Execute & Close

GATE: Explicit `/ai314:execute` only. Lock `<repo_root>` (`L0#repo`, primary repo).

DISPATCH:
- `plans/*.md` -> **L** (Waves).
- `specs/*.md` `Scale: M` -> **M** (main-session, no plan/subagents).
- `specs/*.md` `Scale: L` (no plan) -> suggest `/ai314:tasks` unless user insists.
- No arg -> newest open plan, else confirmed M SPEC, else ask.

EXECUTION:
- Main-session: M, small/coupled, or ≤4 tasks (never split solely for a cheaper model; native dual-model handles these). Wave subagents: independent tasks only (feed Task + signatures + Global Constraints).
- Subagent model: before first dispatch, read `[models.<platform>]` in `~/.ai314/config.toml` if present; pass explicit model by `Tier` (never omit/`inherit`); fallback to platform mid/high alias (`sonnet`/`opus` or `flash`/`pro`), else `inherit`.
- Quiet `DoD` (`L0#verify`) per task; check off plan. `Review: subagent`: 1 round (`L0#review-gate`). 1st task fail -> retry at `Tier: high`; 2 fails / SPEC gap -> STOP (`ai314:debug`).

CLOSING (mandatory 4 steps):
1. Review (`L0#review-gate`): `Overall Review` (`main-session` or 1 `independent-agent` at `Tier: high` on SPEC+diff+`base/`).
2. Regression & verify: run `Demand Regression` (add e2e if `add-e2e-regression`) + quiet checks (`L0#verify`).
3. Docs (`L0#doc2080`): per-repo `diff --stat`; sync `base/` only if boundary/arch/contract/UI changed. Report updated/skipped + defaults.
4. Commit (`L0#commit`): per-repo staged check + SHA summary; if worktree, hint `/ai314:worktree close`.
