---
name: tasks
description: 仅显式 /ai314:tasks：将确认SPEC拆解为Wave计划
---
# tasks: Wave Plan

GATE: Explicit `/ai314:tasks` only. Require confirmed `<repo_root>/docs/ai314/specs/YYYY-MM-DD-<slug>.md` (`L0#repo`, primary repo). No re-running Builder Check.

RULES: Vertical slices (no micro-tasks); contracts only (ZERO full code blocks); non-overlapping files per Wave; `Plan ≤80L` (`L0#doc2080`).

OUT (`<repo_root>/docs/ai314/plans/YYYY-MM-DD-<slug>.md`):
1. Meta: `Goal`, `Spec`, `Repos` (cross-repo: primary + children), `Global Constraints`, `Execution Mode` (main-session | Wave subagents + 1-line reason).
2. File Map: `Create`/`Modify`/`Test` paths + responsibility (tag repo if cross-repo).
3. `Review Focus`: 3–5 likely failure modes wired to owning Task tests.
4. Waves (`Wave 1, 2...`): dependencies; each Task has `Files`, `Interfaces` (`Consumes`/`Produces`), `Steps` (TDD), `DoD` (`L0#verify`), `Tier: mid|high` (default `mid`; `high` only for core/arch/concurrency/sec/cross-module integration), `Review: none|subagent` (subagent only for `high` risk).
5. Closing Wave: `Overall Review: main-session|independent-agent`, `Demand Regression: targeted-only|add-e2e-regression`, `base/` sync (`L0#doc2080`), `L0#commit`.

Present plan for user confirmation before `/ai314:execute`.
