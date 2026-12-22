---
name: debug
description: Bug/测试失败/报错排查：先根因并扫同类型隐患
---
# debug: Root-Cause & Sibling Sweep

GATE: Prove root cause before editing code.
NEVER: swallow errors, sleep/retry hacks, bypasses, weaker lint/tests.

FLOW:
1. Repro: read full error/trace + recent diff; isolate failing boundary/layer w/ minimal cmd.
2. Trace: walk backward to bad-value origin; test 1 falsifiable hypothesis/variable at a time.
3. Sibling Sweep: before editing, grep same bug class in affected modules. Fix tiny same-cause hits+tests in scope; list out-of-scope `file:line` follow-ups (`L0#code`).
4. Fix: failing regression test -> minimal root-cause fix -> quiet verify (`L0#verify`).

BREAKER: 2 failed fixes -> STOP; re-check evidence, report facts + 2 options.
