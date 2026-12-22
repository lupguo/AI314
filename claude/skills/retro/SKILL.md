---
name: retro
description: 仅显式 /ai314:retro：复盘会话信号并沉淀lessons
disable-model-invocation: true
---
# retro: Signal Retro & Lessons

GATE: Explicit `/ai314:retro` only. Lock `<repo_root>` (`L0#repo`; multi-repo unclear -> run `ai314-lessons status` & confirm child first).

FLOW:
1. Fetch: run `ai314-lessons digest --project "<repo_root>"` (locate plugin `hooks/ai314-lessons`, fallback `.ai314/{inbox.jsonl,state.json}`); read `docs/ai314/lessons.md`. Empty -> report & exit.
2. Classify (drop noise) into 3 buckets:
   - Project `lessons.md`: anti-patterns (scene+symptom+1-line rule) & default-approved asks (frequent `ok`).
   - AI314 skill/blueprint: target file + minimal diff.
   - L0 candidate: ultra-high bar (cross-project, compressible).
3. Confirm: present table w/ evidence counts; wait for item-by-item user approval.
4. Apply & clear: update `lessons.md` (`≤150L`; archive old to `lessons-archive.md`); edit AI314 files only if asked; run `ai314-lessons clear --project "<repo_root>" --count <shown>`. Report counts.
