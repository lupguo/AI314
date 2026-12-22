---
name: init
description: 仅显式 /ai314:init：按栈蓝图0→1初始化项目
disable-model-invocation: true
---
# init: 0→1 Project Bootstrap

GATE: Explicit `/ai314:init` only. NEVER overwrite existing code or `docs/ai314/base/` (redirect to `/ai314:docs`).

FLOW:
1. Discover: list `<skill>/stacks/*/BLUEPRINT.md` titles + `## 1.` summary (or read named stack).
2. Confirm: `<repo_root>` (multi-repo parent -> confirm new child dir), blueprint/tweaks, 1–2 line product goal, scaffold & template copy choice.
3. Scaffold & security: create dirs + blueprint templates; append missing `.gitignore` entries: `.env`, `.env.*`, `.ai314/`, `docs/_drafts/`; mkdir `docs/ai314/{base,specs,plans}` (no empty placeholders).
4. Write initial `base/` (`L0#doc2080`): `PRODUCT.md` (req), `ARCH.md` (req), `API.md`/`UI.md` (if applicable).

OUT: Report created files + default verify command (`L0#verify`).
