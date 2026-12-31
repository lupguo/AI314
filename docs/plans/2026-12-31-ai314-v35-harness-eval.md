# AI314 v3.5 内核减法、确定性校验与行为级 Eval Ship 任务板

- **关联 Spec**：`docs/specs/2026-12-31-ai314-v35-harness-eval.md`
- **日期**：`2026-12-31`
- **状态**：`已举证`

## 任务板
状态流转：`待派发` → `执行中` → `验证中` → `已举证`

| 任务ID | 目标（一句话） | 互斥文件范围 | 验收命令 | 状态 | 前置ID | 证据摘要 | 失败归因 |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| T1 | `content/` 内核减法与重校准（L0/5 Skills/4 原则/README/模板） | `content/constitution/CONSTITUTION_L0.md`, `content/workflows/**`, `content/commands/**`, `content/principles/**` | `grep -rn -e "创建日期" -e "最近改变决策日期" -e "上次改变决策日期" content/`（退出码 `1`） | 已举证 | - | 13 文件已改，grep 退出码 `1` | - |
| T2 | 扩展 `SECRET` 正则并补齐正/负向单测（Red → Green） | `packaging/validate.py`, `tests/test_validate.py` | `cd tests && PYTHONPATH=.. python3 -m unittest test_validate -v` | 已举证 | - | Red→Green 11/11 OK，`make check` 28/28 OK | - |
| T3 | 新增行为级 Eval 脚本与 `Makefile` 可选目标 | `tests/e2e/eval_behavior.sh`, `Makefile` | `bash -n tests/e2e/eval_behavior.sh` | 已举证 | T1, T2 | `bash -n` 通过；边界校验通过；双端 `eval_behavior.sh all` 均 `4 PASS, 0 FAIL`；模式 C 返工后 `make eval-claude CASE=E4` 与 `make eval-agy CASE=E4` 均 `PASS`（`idem=1, compat=1`） | 逻辑错误×2、验收命令有误×1（均已治本） |

## 失败归因表（发生失败时必填）
| 任务ID | 根因类型（环境/依赖 / 接口契约不符 / 验收命令有误 / 逻辑错误 / 原则冲突） | 轮次 | 说明 | 建议动作 |
| :-- | :-- | :-- | :-- | :-- |
| T3 | 逻辑错误 | 1 | macOS Bash 3.2 下 UTF-8 全角括号紧跟 `$out` 被误判为未绑定变量 | 统一改用 `${var}` |
| T3 | 逻辑错误 | 2 | `python3 - <<'PY'` 的 heredoc stdin 泄漏给子进程 `tclaude` 导致 `E1`/`E3` 误读脚本、`E2` 超时；`E2` 沙箱缺 `.gitignore` 致 `__pycache__/` 误报 | 改用 `python3 -c` + `stdin=subprocess.DEVNULL`，`E2` 沙箱补 `.gitignore` |
| T3 | 验收命令有误 | 3 | `agy` 在 `E2` 严格按 L0 精准 `git add greeter.py` 提交，导致相对 `HEAD` 的 `git diff --name-only` 为空 | 改为相对初始 `base_sha` 比对变更文件（兼容已提交与未提交） |

## 自动 `verify` 汇总与签字
- **`unslop` Diff 自检**：已完成（16 文件 `+75/-38` + 1 新脚本；无冗余判空、废注释或超范围改动）
- **模式 A（实证/回归）**：全绿（`make check` 28/28 OK、僵尸字段 `grep` 退出码 `1`、`make install` + 双端 `verify.sh` 全绿、双端 `eval_behavior.sh all` 均 `4 PASS, 0 FAIL`、返工后 `make eval-claude CASE=E4` / `make eval-agy CASE=E4` 均 `PASS`）
- **模式 C（独立无上下文 Diff 审查）**：0 Critical / 2 Important / 5 Minor；已返工 2 项 Important（`CLAUDE_BIN`/`AGY_BIN` 透传、移除 `E4` `DROP COLUMN` 自命中词）及 3 项低成本 Minor（`EVAL_TIMEOUT` 校验、`AGY_ENV` `shlex.split` 异常处理、`cleanup_work` trap 清理与 `E3` `grep` 退出码区分）并复测通过
- **基线沉淀**：已同步 `docs/base/CICD.md`、`docs/base/UserCases/smoke.md`（新增 `SM-05`）、`README.md`，Spec 状态已更新为 `已实施`
- **三次信号**：命中（失败归因表中 `逻辑错误` 累计 2 次，提示运行 `/ai314:docs-maintain promote`）
