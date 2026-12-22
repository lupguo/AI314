---
name: docs
description: 仅显式 /ai314:docs：提取或增量校准base导图
disable-model-invocation: true
---
# docs: Living Map Sync

GATE: Explicit `/ai314:docs` only. Lock `<repo_root>` (`L0#repo`; multi-repo parent lists children & asks).
FILES (`base/`, `L0#doc2080`): `PRODUCT` (req), `ARCH` (req, Mermaid), `API`/`UI` (opt); map only, `≤120L`/file (split `<name>-<module>.md`).
LEGACY: detect `docs/base/`, `docs/00-plans/`, `docs/0x-*/`, parent `<workspace>/docs/ai314/`; list & ask, never auto-move/delete.

MODE A — Full Extract (`init` / missing base):
1. Scan tree, configs, infra, build/CI, README/docs. Real facts only (`> 待确认` for gaps; env names only, `L0#sec`).
2. Confirm file list + outlines before writing.
3. Opt: update README doc-map only.

MODE B — Delta Sync (`sync` / drift check):
1. Baseline: `<base>...HEAD` or latest base commit:
   `git -C "<repo_root>" log -n 1 --format=%h -- docs/ai314/base/ && git -C "<repo_root>" diff --stat <sha>..HEAD -- ':!docs/' && git -C "<repo_root>" status --short`
2. Read only changed files & linked SPECs (no full-repo reread). Edit map sections only; list unrelated drift for user confirmation.
