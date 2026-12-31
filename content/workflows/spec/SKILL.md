---
name: spec
description: 新功能/架构/模糊需求对齐与SPEC（小改直接做）
---
# spec: One-Shot SPEC

GATE: No product code before user approves SPEC.

SCALE:
- **S** (1 file/clear bug/CRUD): direct; skip spec/tasks/subagents.
- **M** (2–4 files, 1 repo): `Scale: M`, ≤60L -> `/ai314:execute`.
- **L** (multi-module/repo, breaking, state/sec, Waves): `Scale: L`, ≤100L -> Builder Check -> `/ai314:tasks` -> `/ai314:execute`.

FLOW:
1. Context (`L0#repo`,`L0#map`): lock `<repo_root>` (cross-repo confirms `<primary_repo>`). Read `base/`+`lessons.md`. Delta probe:
   `git -C "<repo_root>" log -n 1 --format=%h -- docs/ai314/base/ && git -C "<repo_root>" diff --stat <sha>..HEAD -- ':!docs/' && git -C "<repo_root>" status --short`
   Read only touched files & overlaps; flag drift.
2. Decisions (`L0#think`): 1 round, 1–3 irreversible choices (rec first + tradeoffs + impact); default reversible. L: max 1 follow-up if new branch opens. Auto-trigger adds 1-line opt-out.
3. Complex UI/flow: Mermaid or HTML draft in `.ai314/drafts/` or `docs/_drafts/` (gitignored); confirm first.
4. Write `<repo_root>/docs/ai314/specs/YYYY-MM-DD-<slug>.md` (`L0#doc2080`): meta (`Date`,`Status`,`Scale: M|L`, repos) + Goal/Non/Anti, Decisions/Defaults, Arch/Contract Impact, DoD.
5. L Builder Check (skip S/M): fresh subagent at `Tier: high` (`~/.ai314/config.toml` `[models.<platform>].high`, else platform strong alias), NO chat (SPEC+`base/`, read-only path checks); audit executability, boundaries, reality, DoD (`L0#review-gate`; flag gaps).

OUT: SPEC path + summary + findings/pending choices. Await explicit approval.
