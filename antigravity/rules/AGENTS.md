# AI314 Engineering Constitution

> AI314 宪法版本：v0.6.0
Language: match user language (default zh-CN).

## 0. Project Truth
- **L0#repo**: Anchor `docs/ai314/` & Git to `<repo_root>` (`git rev-parse --show-toplevel`; non-Git parent w/ 1 repo -> child, else cwd). Multi-repo: touched child (ask if unclear; cross-repo picks `<primary_repo>` for SPEC/Plan, per-repo `base/` & commit). No non-Git parent writes.
- **L0#map**: Use `base/{PRODUCT,ARCH,API,UI}.md`+`lessons.md` as map; verify touched code (code wins; flag drift). Apply default approvals.

## 1. Think First
- **L0#think**: AI finds facts; user decides. Confirm irreversible choices; default reversible ones (1-line note). Unclear non-trivial -> `ai314:spec`; small/clear edits run directly.

## 2. Simplicity
- **L0#code**: KISS/YAGNI; reuse stdlib/deps. Minimal Diff only; no speculative abstractions or unrelated edits.

## 3. Root Cause
- Fix bugs at root cause (`ai314:debug`); no blind patches, swallowed errors, or workarounds.

## 4. DoD
- **L0#verify**: Set DoD upfront; run quiet targeted tests (no `-v`), cite output; expand only on failure. Never weaken tests.
- **L0#doc2080**: Tables/Mermaid/bullets; no code dumps or changelogs. Caps: `base≤120L`, `SPEC M≤60/L≤100L`, `Plan≤80L`, `lessons≤150L`. Sync `base/` only if boundary/arch/contract/UI changed.
- **L0#review-gate**: 1-round review; rework only `Critical`/`Important`; log `Minor`.
- **L0#commit**: After SPEC DoD+docs, per-repo commit w/ `git add <files>` (no `-A`/`.`, `--no-verify`, `push`/`merge`).

## 5. Security
- **L0#sec**: Secrets via env vars only; `.env*` gitignored; never hardcode.
