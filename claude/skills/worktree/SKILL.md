---
name: worktree
description: 仅显式 /ai314:worktree：worktree启动与收口清理
disable-model-invocation: true
---
# worktree: Start & Close

GATE: Explicit `/ai314:worktree` only. Lock `<repo_root>` (`L0#repo`; no `.worktrees/` in non-Git parent).

MODE A — `start <slug/branch>`:
1. Path `.worktrees/<slug>`; run `git -C "<repo_root>" check-ignore -q .worktrees`, else append `.worktrees/` to `.gitignore`.
2. `git -C "<repo_root>" worktree add -b <branch> .worktrees/<slug> <base>` (existing branch: omit `-b`).
3. Minimal deps + quiet baseline verify (`L0#verify`). Report path, branch, health.

MODE B — `close` / `finish`:
1. Gate: clean `git -C "<repo_root>" status` + DoD green (`L0#verify`). Block merge/PR on fail.
2. Confirm 1 option: (1) local merge+retest, (2) push+PR, (3) discard unmerged changes.
3. Clean: `worktree remove <path>` (`--force` ONLY for confirmed discard); optional branch delete; verify w/ `worktree list`.
