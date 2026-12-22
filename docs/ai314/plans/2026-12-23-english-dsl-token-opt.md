# AI314 English Minimal DSL & Runtime Token Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rewrite AI314's L0 constitution, 2 workflows, and 8 explicit commands into concise English minimal DSL with SSOT anchors, S/M/L routing, debug Sibling Sweep, 20/80 doc caps, and build-time token/line budget guardrails.

**Architecture:** `CONSTITUTION_L0.md` defines shared rules once with short anchors (`L0#*`); all 10 `SKILL.md` files keep short Chinese `frontmatter.description` (preserving Antigravity's explicit-only guard) while switching bodies to English imperative DSL referencing `L0#*`. `ai314build/validate.py` adds pure-stdlib token estimation, warn-only tiered thresholds, and `budget_summary()`, surfaced by `ai314build/cli.py`.

**Tech Stack:** Python 3.11+ stdlib only, `unittest`, Markdown

**Spec:** `docs/ai314/specs/2026-12-23-english-dsl-token-opt.md`

## Global Constraints

- Do not modify `ai314.toml` version (`0.5.0`), never hand-edit `dist/`, and add zero third-party Python dependencies.
- Do not modify `content/stacks/*/BLUEPRINT.md`, `platforms/`, or `build/ai314build/build.py`.
- Preserve `CONSTITUTION_L0.md` `# ...` H1 and `## 0.`~`## 5.` numbered sections for `build.py` version injection and `tests/e2e/verify.sh` compatibility.
- All 8 explicit commands keep `仅显式 /ai314:<name>：` prefix and 10–36 char Chinese `frontmatter.description`; `spec` keeps `（小改直接做）`.
- Keep commits in Conventional Commits style with explicit `git add <files>` (never `git add -A`/`.`); `make check` must pass before completion.

## Review Focus

1. `budget_summary(project)` when `rule_path` or a skill `SKILL.md` is missing -> returns `0` for missing file without raising `FileNotFoundError` (pinned in Task 1).
2. `BLUEPRINT.md` with >600 estimated tokens and ≤60 lines -> emits zero warnings because blueprints check line count only (pinned in Task 1).
3. `estimate_tokens("")` and mixed CJK/ASCII text -> deterministic `round(cjk * 1.1 + other * 0.28)` with `CJK_RE = re.compile(r"[\u4e00-\u9fff]")` (pinned in Task 1).
4. Antigravity `manual_only` guard & `spec` negative trigger -> all 8 commands start with `仅显式 /ai314:<name>：` and len 10–36; `spec` includes `小改直接做` (pinned in Tasks 3–5, audited in Task 6).
5. `tests/e2e/verify.sh` & `build.py` compatibility -> `CONSTITUTION_L0.md` keeps `# ` H1 + `## 0.`~`## 5.` so `> AI314 宪法版本：vX.Y.Z` injects right after H1 (pinned in Task 2, audited in Task 6).

## File Responsibility Map

| File | Action | Responsibility |
| :-- | :--: | :-- |
| `build/ai314build/validate.py` | Modify | `CJK_RE`, `estimate_tokens`, tiered warn thresholds, `BudgetSummary`, `budget_summary` |
| `build/ai314build/cli.py` | Modify | Append budget summary stats to `validate` and `build` success output |
| `tests/test_validate.py` | Test | Unit tests for token estimation, tiered warnings, blueprints, `budget_summary`, CLI summary |
| `content/constitution/CONSTITUTION_L0.md` | Modify | SSOT English minimal DSL constitution with 9 `L0#*` anchors (≤26L / ≤450t) |
| `content/workflows/{spec,debug}/SKILL.md` | Modify | Auto-triggered workflows in English DSL with S/M/L, 1-round SPEC, Sibling Sweep |
| `content/commands/{tasks,execute,review,docs}/SKILL.md` | Modify | Core delivery commands in English DSL with `Scale: M|L` execute routing |
| `content/commands/{init,worktree,retro,stats}/SKILL.md` | Modify | Support/ops commands in English DSL preserving all existing safety/read-only rules |
| `docs/ai314/base/{PRODUCT,ARCH,API}.md` | Modify | Sync and condense living map docs to ≤120 lines each |

---

### Task 1 (Wave 1): Build-Time Budget Guardrails & CLI Summary (TDD)

**Files:**
- Modify: `build/ai314build/validate.py`
- Modify: `build/ai314build/cli.py`
- Test: `tests/test_validate.py`

**Interfaces:**
- Consumes: `ai314build.model.Project`, `validate.validate(project) -> list[Issue]`
- Produces:
  - `validate.CJK_RE = re.compile(r"[\u4e00-\u9fff]")`
  - `validate.MAX_RULE_LINES_WARN = 35`, `MAX_RULE_TOKENS_WARN = 600`
  - `validate.MAX_SKILL_LINES_WARN = 45`, `MAX_SKILL_TOKENS_WARN = 600`
  - `validate.MAX_BLUEPRINT_LINES_WARN = 60`, `MAX_LINES_WARN = MAX_BLUEPRINT_LINES_WARN`
  - `validate.estimate_tokens(text: str) -> int`
  - `validate.BudgetSummary` (frozen dataclass: `rule_lines`, `rule_tokens`, `skills_lines`, `skills_tokens`, `total_lines`, `total_tokens`: `int`)
  - `validate.budget_summary(project: Project) -> BudgetSummary`

- [ ] **Step 1: Write failing tests in `tests/test_validate.py`**
  Add:
  - `test_estimate_tokens_empty_and_mixed`: assert `estimate_tokens("") == 0`, `estimate_tokens("中文测试") == round(4 * 1.1)`, `estimate_tokens("abc 中文") == round(2 * 1.1 + 4 * 0.28)`.
  - `test_validate_warns_rule_lines_and_tokens_not_error`: write rule >35 lines and >600 tokens; assert 0 errors and warns include line and token messages for `CONSTITUTION_L0.md`.
  - `test_validate_warns_skill_lines_and_tokens_not_error`: write skill >45 lines and >600 tokens; assert 0 errors and warns include line and token messages for that `SKILL.md`.
  - `test_validate_blueprint_checks_lines_not_tokens`: write blueprint ≤60 lines with >600 est_tok (e.g., 700 CJK chars on few lines); assert 0 blueprint warnings; then write >60 lines; assert 1 line warning.
  - `test_budget_summary_counts_and_handles_missing_files`: verify exact sums match `rule + skills`; delete `rule_path` and assert `rule_lines == 0`, `rule_tokens == 0`, no exception.
  - `test_cli_validate_prints_budget_summary`: call `cli.main(["validate", "--root", str(self.root)])` capturing stdout; assert rc `0` and output matches `L0 ~\d+ tok, 2 skills ~\d+ tok, core ~\d+ tok`.

- [ ] **Step 2: Run tests to verify failure**
  Run: `PYTHONPATH=build python3 -m unittest tests/test_validate.py -q`
  Expected: FAIL (`AttributeError: module 'ai314build.validate' has no attribute ...`).

- [ ] **Step 3: Implement guardrails in `build/ai314build/validate.py` and stats output in `build/ai314build/cli.py`**
  In `validate.py`: add `CJK_RE`, thresholds, `estimate_tokens`, `BudgetSummary`, `budget_summary` (missing files contribute 0), and emit `warn` for rule/skill line+token overruns and blueprint line overruns (`text.count("\n") + 1`). In `cli.py`: compute `s = validate.budget_summary(project)` and append `（L0 ~{s.rule_tokens} tok, {len(project.skills)} skills ~{s.skills_tokens} tok, core ~{s.total_tokens} tok）` to both `validate` and `build` success lines.

- [ ] **Step 4: Run targeted unit tests to verify pass**
  Run: `PYTHONPATH=build python3 -m unittest tests/test_validate.py tests/test_build.py tests/test_adapters.py -q`
  Expected: PASS (`OK`).

- [ ] **Step 5: Commit Wave 1**
  ```bash
  git add build/ai314build/validate.py build/ai314build/cli.py tests/test_validate.py
  git commit -m "feat(build): add token/line budget guardrails and CLI stats"
  ```

---

### Task 2 (Wave 2): Rewrite `content/constitution/CONSTITUTION_L0.md` (SSOT English DSL)

**Files:**
- Modify: `content/constitution/CONSTITUTION_L0.md`

**Interfaces:**
- Produces anchors referenced by all skills: `L0#repo`, `L0#map`, `L0#think`, `L0#code`, `L0#verify`, `L0#doc2080`, `L0#review-gate`, `L0#commit`, `L0#sec`.

- [ ] **Step 1: Rewrite `CONSTITUTION_L0.md` (≤26 lines, ≤450 est_tok)**
  Keep H1 `# AI314 Engineering Constitution`, `Language: reply & write docs in user language (default zh-CN).`, and sections `## 0.` through `## 5.`. Define each anchor once with zero loss of safety invariants:
  - `L0#repo`: `<repo_root>` = `git rev-parse --show-toplevel` (single child git repo if non-Git parent, else cwd); multi-repo parent resolves by touched child (ask if ambiguous; cross-repo picks `<primary_repo>` for SPEC/Plan, per-repo `base/` & commit; never write non-Git parent).
  - `L0#map`: read `docs/ai314/base/{PRODUCT,ARCH,API,UI}.md` & `lessons.md` as map; verify touched modules against real code (code wins; flag drift); apply `lessons.md` default-approved asks without re-asking.
  - `L0#think`: AI finds facts, user decides; separate irreversible (confirm first) vs reversible (default + 1-line note); unclear non-trivial work -> `ai314:spec`, small/clear edits run directly.
  - `L0#code`: KISS/YAGNI, reuse stdlib & existing deps, strict Minimal Diff, root-cause bug fixes (`ai314:debug`); no swallowing errors, hacks, or unrelated refactors.
  - `L0#verify`: define verifiable DoD; run targeted quiet tests (`pytest -q --tb=short`, no `-v`) and cite actual output; expand logs only on failure; never weaken assertions or fake results.
  - `L0#doc2080`: tables/Mermaid/bullets, no code details/changelogs; caps: `base/*.md ≤120L` (split `<name>-<module>.md`), `SPEC M≤60L / L≤100L`, `Plan ≤80L`, `lessons.md ≤150L`; after SPEC work, sync `base/` only if boundary/arch/contract/UI changed.
  - `L0#review-gate`: single-round review; rework ONLY `Critical`/`Important` (security, bugs, missing requirements); log `Minor` without rework loops.
  - `L0#commit`: after SPEC green DoD + doc sync, per-repo local `git commit` with explicit `git add <files>` (no `git add -A`/`.`, no `--no-verify`, never auto `push`/`merge`); skip auto-commit on non-SPEC small edits.
  - `L0#sec`: secrets/tokens/credentials via env vars only; `.env*` in `.gitignore`; never hardcode in code/docs/logs.

- [ ] **Step 2: Verify L0 budget, sections, and anchors**
  Run python inline check verifying `lines <= 26`, `estimate_tokens <= 450`, `## 0.`..`## 5.` present, and all 9 `L0#*` anchors present.

---

### Task 3 (Wave 2): Rewrite Auto-Triggered Workflows (`spec`, `debug`)

**Files:**
- Modify: `content/workflows/spec/SKILL.md`
- Modify: `content/workflows/debug/SKILL.md`

**Interfaces:**
- Consumes: Task 2 `L0#*` anchors.
- Produces: `Scale: M | L` SPEC header field consumed by `tasks` and `execute`.

- [ ] **Step 1: Rewrite `content/workflows/spec/SKILL.md` (≤30 lines, ≤450 est_tok)**
  Exact frontmatter `description: 新功能/架构/模糊需求对齐与SPEC（小改直接做）` (25 chars). Use DSL tags (`GATE:`, `SCALE:`, `FLOW:`, `BUDGET:`, `NEVER:`, `OUT:`):
  - `L0#repo` lock + `L0#map` + read-only Git delta probe (`git -C "<repo_root>" log -n 1 --format=%h -- docs/ai314/base/` + `diff --stat <sha>..HEAD -- ':!docs/'` + `status --short`).
  - `SCALE`: S (1 file / clear bug / CRUD) -> execute directly; M (2–4 files, single repo, moderate tradeoffs) -> `Scale: M`, ≤60L SPEC, direct `/ai314:execute`; L (cross-module/cross-repo, breaking contract, state machine/concurrency/security, parallel Waves) -> `Scale: L`, ≤100L SPEC, optional 1-round Builder Check before approval.
  - Auto-trigger 1-line opt-out letting user proceed with recommended defaults.
  - 1-round packed decision prompt: 1–3 irreversible choices, top recommendation + 2–3 tradeoffs + blast radius; L-scale max 1 follow-up ONLY if round-1 answers open new irreversible branches.
  - Complex UI/flow: Mermaid or HTML draft in `.ai314/drafts/` or `docs/_drafts/` (gitignored).
  - Write `<repo_root>/docs/ai314/specs/YYYY-MM-DD-<slug>.md` with `Scale: M | L`, cross-repo list if applicable, and 4 sections (Goal & Non/Anti-Goals, Decisions & Defaults, Arch/Contract Impact, Executable DoD); `L0#doc2080`.
  - L-only context-free Builder Check subagent (SPEC + `base/` only, targeted read-only path checks, `L0#review-gate`, do not invent unaligned business decisions).
  - Hard `GATE`: wait for explicit user approval before `/ai314:tasks` or coding.

- [ ] **Step 2: Rewrite `content/workflows/debug/SKILL.md` (≤22 lines, ≤260 est_tok)**
  Exact frontmatter `description: Bug/测试失败/报错排查：先根因并扫同类型隐患` (24 chars).
  - `GATE`: never edit product code before root cause is proven. `NEVER`: swallow errors, add sleep/retry hacks, special-case bypass, weaken assertions/lint.
  - 4-step `FLOW`: (1) repro & boundary evidence (full error/trace + recent diff; isolate failing layer in multi-component systems); (2) upstream trace & 1 falsifiable hypothesis (1 variable at a time); (3) **Sibling Sweep** (after root cause confirmed, before editing: grep/scan same bug class/anti-pattern across affected modules; fix tiny same-cause hits + test in scope, report out-of-scope `file:line` list without expanding diff per `L0#code`); (4) red-to-green minimal regression test -> minimal root-cause fix -> `L0#verify`.
  - Circuit breaker: 2 failed fix attempts -> STOP, re-check assumptions, report verified facts + 2 options.

- [ ] **Step 3: Verify Wave 2 budgets and commit**
  Verify line/token caps + frontmatter descriptions for L0, `spec`, and `debug`, then commit:
  ```bash
  git add content/constitution/CONSTITUTION_L0.md content/workflows/spec/SKILL.md content/workflows/debug/SKILL.md
  git commit -m "feat(content): rewrite L0, spec and debug in English minimal DSL"
  ```

---

### Task 4 (Wave 3): Rewrite Core Delivery Commands (`tasks`, `execute`, `review`, `docs`)

**Files:**
- Modify: `content/commands/tasks/SKILL.md`
- Modify: `content/commands/execute/SKILL.md`
- Modify: `content/commands/review/SKILL.md`
- Modify: `content/commands/docs/SKILL.md`

**Interfaces:**
- Consumes: `L0#*` anchors and `Scale: M | L` SPEC header.

- [ ] **Step 1: Rewrite `content/commands/tasks/SKILL.md` (≤28 lines, ≤380 est_tok)**
  `description: 仅显式 /ai314:tasks：将确认SPEC拆解为Wave计划` (33 chars). Require confirmed SPEC at `<repo_root>` (`L0#repo`, primary repo). Vertical slices, contracts only (zero full code blocks), non-overlapping files per Wave, `Plan ≤80L` (`L0#doc2080`). Keep structure: Header (`Goal/Spec/Repos/Global Constraints/Execution Mode`), File Map, `Review Focus` (3–5 failure modes wired to tests), Waves (`Files/Interfaces/Steps/DoD/Review: none|subagent`), Closing Wave (`Overall Review: main-session|independent-agent`, `Demand Regression: targeted-only|add-e2e-regression`, `L0#doc2080` `base/` sync, `L0#commit`). Confirm plan before `/ai314:execute`.

- [ ] **Step 2: Rewrite `content/commands/execute/SKILL.md` (≤26 lines, ≤380 est_tok)**
  `description: 仅显式 /ai314:execute：执行计划或M级SPEC并终验` (33 chars). `L0#repo`. Input dispatch: `plans/*.md` -> L mode; `specs/*.md` with `Scale: M` -> M main-session direct mode (skip plan & subagents); `Scale: L` SPEC without plan -> warn & suggest `/ai314:tasks` unless user insists; no arg -> newest open `plans/*.md`, else newest confirmed `Scale: M` SPEC, else ask. Execution modes: main-session sequential vs Wave subagents (feed ONLY single Task + interface signatures + Global Constraints). Per-task `Review: subagent` uses `L0#review-gate`; 2-fail or SPEC gap -> STOP (`ai314:debug`). 4-step closing gate: (1) `Overall Review` / main-session check (`L0#review-gate`); (2) `Demand Regression` + `L0#verify`; (3) conditional `base/` sync (`L0#doc2080`); (4) `L0#commit` + worktree close hint.

- [ ] **Step 3: Rewrite `content/commands/review/SKILL.md` (≤26 lines, ≤350 est_tok)**
  `description: 仅显式 /ai314:review：代码Diff单轮审查或SPEC盲审` (35 chars). `L0#repo`. Mode A (Code Diff/PR): baseline `base/` + linked SPEC; 7-dim checklist (security `L0#sec`, SPEC fidelity, minimal diff/contract, complexity/layering, root-cause/robustness, test honesty, doc sync); table `Severity | File:Line | Dim | Issue | Fix`; `L0#review-gate`; report verified lint/test summary or "no issues found". Mode B (SPEC/RFC/Prompt Builder Check): context-free subagent (no prior chat; doc + `base/` only, targeted read-only path checks); 4 checks (executability, boundaries/consistency, code reality, objective DoD); mark unaligned business gaps as user decisions.

- [ ] **Step 4: Rewrite `content/commands/docs/SKILL.md` (≤26 lines, ≤340 est_tok)**
  `description: 仅显式 /ai314:docs：提取或增量校准base导图` (29 chars). `L0#repo` (multi-repo list children & confirm). `base/{PRODUCT,ARCH,[API],[UI]}.md` map table; `L0#doc2080` (`≤120L`, split `<name>-<module>.md`, no code details/changelogs); legacy dir check (`docs/base/`, `docs/00-plans/`, `docs/0x-*/`, parent `<workspace>/docs/ai314/` — list & ask, never auto-move/delete). Mode A full extract: scan repo, only real facts (`> 待确认` for gaps, env var names only), confirm outline before writing, optional README map update. Mode B git delta sync: `git -C "<repo_root>" log -n 1 --format=%h -- docs/ai314/base/` + `diff --stat` + `status --short`, never re-read whole repo, update map-level sections only.

- [ ] **Step 5: Verify budgets and descriptions for Task 4**
  Run python inline check verifying lines, tokens, exact prefix `仅显式 /ai314:<name>：`, and length 10–36 for all 4 commands.

---

### Task 5 (Wave 3): Rewrite Support & Ops Commands (`init`, `worktree`, `retro`, `stats`)

**Files:**
- Modify: `content/commands/init/SKILL.md`
- Modify: `content/commands/worktree/SKILL.md`
- Modify: `content/commands/retro/SKILL.md`
- Modify: `content/commands/stats/SKILL.md`

**Interfaces:**
- Consumes: `L0#*` anchors.

- [ ] **Step 1: Rewrite `content/commands/init/SKILL.md` (≤22 lines, ≤260 est_tok)**
  `description: 仅显式 /ai314:init：按栈蓝图0→1初始化项目` (28 chars). Dynamically list `<skill>/stacks/*/BLUEPRINT.md` titles & `## 1.` summaries. Confirm `<repo_root>` (if multi-repo parent, confirm child dir), blueprint/tweaks, 1–2 line product goal, scaffold choice. NEVER overwrite existing code or `docs/ai314/base/` (redirect to `/ai314:docs`). Write scaffold/templates, append `.gitignore` (`.env`, `.env.*`, `.ai314/`, `docs/_drafts/`), create `docs/ai314/{base,specs,plans}` (no empty placeholders), write initial `base/{PRODUCT,ARCH,[API],[UI]}.md` (`L0#doc2080`).

- [ ] **Step 2: Rewrite `content/commands/worktree/SKILL.md` (≤22 lines, ≤260 est_tok)**
  `description: 仅显式 /ai314:worktree：worktree启动与收口清理` (35 chars). `L0#repo` (never create `.worktrees/` in non-Git parent). Mode A `start <slug/branch>`: default `.worktrees/<slug>`, `git -C "<repo_root>" check-ignore -q .worktrees` else append `.worktrees/` to `.gitignore`, `worktree add -b <branch>` (or checkout existing), minimal deps + quiet baseline verify (`L0#verify`). Mode B `close`/`finish`: clean `status` + DoD green gate (`L0#verify`); confirm 1 of 3 (local merge / push+PR / discard); `worktree remove` (`--force` ONLY on confirmed discard), optional branch delete, `worktree list`.

- [ ] **Step 3: Rewrite `content/commands/retro/SKILL.md` (≤24 lines, ≤300 est_tok)**
  `description: 仅显式 /ai314:retro：复盘会话信号并沉淀lessons` (33 chars). `L0#repo` (multi-repo ambiguous -> run `ai314-lessons status` and confirm child first). Locate `ai314-lessons` (fallback `.ai314/{inbox.jsonl,state.json}`); run `digest --project "<repo_root>"`; read existing `lessons.md`; if empty report & exit. Classify into 3 buckets: (1) project `lessons.md` (anti-patterns + default-approved asks); (2) AI314 skill/blueprint suggestion (file + minimal patch); (3) L0 candidate (ultra-high bar). Wait for item-by-item user confirm; write `lessons.md` (`≤150L`, archive old to `lessons-archive.md`); run `clear --project "<repo_root>" --count <shown>`.

- [ ] **Step 4: Rewrite `content/commands/stats/SKILL.md` (≤22 lines, ≤250 est_tok)**
  `description: 仅显式 /ai314:stats：只读查看AI314统计与采集状态` (33 chars). Strictly read-only (no edits, no retro/clear). 3-step `ai314-lessons` lookup (`<skill>/../../hooks/ai314-lessons`, `~/.gemini/config/plugins/ai314/hooks/ai314-lessons`, active plugin `hooks/ai314-lessons`); if missing, prompt `make install` and exit. `L0#repo` (multi-repo without target -> `status`). Route `status` vs `stats --project "<repo_root>" [--days N] [--json]`. Output verbatim (1-line `status` hint if empty; verbatim error + exit code on non-zero).

- [ ] **Step 5: Verify Wave 3 budgets/descriptions and commit all 8 commands**
  ```bash
  git add content/commands/tasks/SKILL.md content/commands/execute/SKILL.md content/commands/review/SKILL.md content/commands/docs/SKILL.md content/commands/init/SKILL.md content/commands/worktree/SKILL.md content/commands/retro/SKILL.md content/commands/stats/SKILL.md
  git commit -m "feat(content): rewrite 8 explicit commands in English minimal DSL"
  ```

---

### Task 6 (Wave 4): Full Verification, Dist Audit & 20/80 `docs/ai314/base/` Sync

**Files:**
- Modify: `docs/ai314/base/PRODUCT.md`
- Modify: `docs/ai314/base/ARCH.md`
- Modify: `docs/ai314/base/API.md`

- [ ] **Step 1: Run `make check` and confirm 0 errors, 0 warnings**
  Run: `make check`
  Expected: `validate` reports 0 errors and 0 warnings, core tokens ≤3,680, all tests pass, both plugin validates pass.

- [ ] **Step 2: Run inline audit script for all spec invariants**
  Verify:
  - All 11 files meet §3.1 line and token caps (`total_lines <= 274`, `total_tokens <= 3680`).
  - All 8 commands start with `仅显式 /ai314:<name>：` and len 10–36; `spec` contains `小改直接做`.
  - `dist/claude/skills/*/SKILL.md` has `disable-model-invocation: true` on the 8 commands only; `dist/antigravity/skills/*/SKILL.md` has none.
  - Both `dist/{claude,antigravity}/rules/AGENTS.md` contain `> AI314 宪法版本：v0.5.0` and do NOT contain `AI314:SKILL-INDEX`.
  - All 9 repo-aware skills reference `L0#repo` or `<repo_root>`.

- [ ] **Step 3: Sync & condense `docs/ai314/base/{PRODUCT,ARCH,API}.md` (each ≤120 lines)**
  Update for English minimal DSL, S/M/L routing, `/ai314:execute` M-scale SPEC dispatch, `debug` Sibling Sweep, 20/80 doc caps (`base ≤120L`, `SPEC M≤60L / L≤100L`, `Plan ≤80L`), and `validate.py` budget guardrails + CLI summary. Verify `wc -l docs/ai314/base/*.md` shows each file ≤120 lines.

- [ ] **Step 4: Re-run `make check`**
  Expected: 100% green.

- [ ] **Step 5: Commit docs & spec/plan**
  ```bash
  git add docs/ai314/base/PRODUCT.md docs/ai314/base/ARCH.md docs/ai314/base/API.md docs/ai314/specs/2026-12-23-english-dsl-token-opt.md docs/ai314/plans/2026-12-23-english-dsl-token-opt.md
  git commit -m "docs: sync base map docs to ≤120L and record English DSL spec/plan"
  ```
