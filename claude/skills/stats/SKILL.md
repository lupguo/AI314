---
name: stats
description: 仅显式 /ai314:stats：只读查看AI314统计与采集状态
disable-model-invocation: true
---
# stats: Read-Only Metrics & Status

GATE: Explicit `/ai314:stats` only. Strictly read-only (no edits, retro, or clear).

SCRIPT (`<S>`): find first executable `ai314-lessons`:
1. `<skill>/../../hooks/ai314-lessons`
2. `~/.gemini/config/plugins/ai314/hooks/ai314-lessons`
3. active ai314 plugin `hooks/ai314-lessons`
Missing -> report & suggest `make install`.

RUN (`L0#repo`; multi-repo w/o target -> `status`):
- `status` / config / running check: `"<S>" status` (`cd "<repo_root>"` if scoped).
- Default: `"<S>" stats --project "<repo_root>" [--days N] [--json]` (`N` or `--days N`, `--json`).

OUT: Print output verbatim (no fluff). Empty -> 1-line hint to run `/ai314:stats status`. Non-zero -> verbatim error + exit code.
