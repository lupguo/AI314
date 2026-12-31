---
name: review
description: 仅显式 /ai314:review：代码Diff单轮审查或SPEC盲审
---
# review: Code & SPEC Review

GATE: Explicit `/ai314:review` only. Lock `<repo_root>` (`L0#repo`).

MODE A — Code Diff / PR:
- Read `git -C "<repo_root>" diff` (or `<base>...HEAD`), relevant `base/{ARCH,API}.md`, linked SPEC.
- Check 7 dims: Security (`L0#sec`), SPEC fidelity, Minimal Diff/contracts, Complexity/layering, Root-cause/robustness, Test honesty, `base/` doc sync.
- Output table sorted by severity: `Severity | File:Line | Dim | Issue | Fix` (`Critical` / `Important` / `Minor`).
- Apply `L0#review-gate`. If clean, state "no issues found" + verified lint/test summary.

MODE B — SPEC / RFC / Prompt (Builder Check):
- If written in current session, spawn fresh context-free subagent at `Tier: high` (`~/.ai314/config.toml` `[models.<platform>].high`, else platform strong alias; NO chat history; doc + `base/` only; targeted read-only path checks, no full-repo scan).
- Audit 4 items: (1) executability & hidden assumptions, (2) boundaries/failures/consistency, (3) code reality match, (4) objective DoD.
- Use Mode A table & `L0#review-gate`; flag unaligned business gaps as user decisions (never decide for user).
