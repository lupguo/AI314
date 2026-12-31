---
name: verify
description: 实证验收门禁、根因排障与独立盲审（正常流程由 ship 自动触发；脱离 ship 的独立 Debug/PR 审查可触发）。
---

# `verify` — 实证验收、根因排障与独立盲审

> 正常功能开发由 `/ai314:ship` 完成后**自动调用**本 Skill（无需用户手动触发）；脱离 `spec → ship` 的独立排障、PR 审查或单独回归时可直接/自动触发。

## 模式 A — 实证门禁 / 回归验收（E2E）
1. **依据真源执行**：依次跑通本次 Spec `Test Plan`（如有）、`docs/base/UserCases/smoke.md` 及受影响的 `docs/base/UserCases/core_ucase.md`；环境/启动命令/端口/测试账号约定（仅非敏感账号名+环境变量名）以 `docs/base/CICD.md` 为准。
2. **测试诚实与验证前置核查**：所有证据必须来自**最后一次改动后的真实执行**，并核查新增行为/修复是否具备独立可证伪断言（非事后按实现画靶子）与 `unslop` Diff 整洁度；严禁弱化/跳过测试、mock 掉被测核心或复用改代码前的旧输出。
3. **Web / UI 实查底线**：涉及 UI/前端改动时，严禁仅凭单测或构建通过交活；必须按 `docs/base/CICD.md` 启动真实服务并用浏览器/Playwright/Orca browser 实查（`0 console error`、`0 异常 5xx`、关键界面断言或截图证据），验毕清理临时进程。
4. **PR 门禁**：若 `docs/base/CICD.md` 定义了本地 `pre-pr` 门禁（Lint/安全/测试/构建），必须本地跑通并留痕。
5. **输出格式**：生成「验收项 → 命令 → 退出码 → 关键输出/证据」表格；任一必过项失败即判未通过并给出结构化根因。

## 模式 B — 根因 Debug
1. **先复现再治本**：用最小命令或用例稳定复现问题；严禁吞错、静默兜底或治标补丁。
2. **Sibling Sweep**：定位根因后、改代码前，定向搜索同模式隐患；同根因且微小的顺手同修并补测，超出当前范围的按 `file:line` 列出清单交用户决策（守最小 Diff）。
3. **3 次熔断**：同一根因连续修复 3 次未果，立即停机上报已排除路径、根因判断与日志现场。

## 模式 C — 审查 / Builder Check
- **Diff / PR 单轮审查**（L 级 `ship` 收口须由**独立无上下文 Subagent** 执行，只读 Spec + Diff + 命令输出）：
  逐项检查：① **边界输入校验**（外部数据进域前验证）；② **安全与秘密**（含检查 `docs/base/CICD.md` 与测试账号无明文密码/密钥泄漏）；③ Spec 保真与 `Non-Goals`；④ 最小 Diff 与分层红线；⑤ 根因与错误处理；⑥ **测试诚实**；⑦ `docs/base/UserCases/` 与 `docs/base/{ARCH,UI,CICD}.md` 同步状态。
- **L 级 Spec 无上下文盲审**：检查可执行性、边界清晰度、代码现实一致性与 DoD 是否客观可证。
- **输出分级**：按 `Critical` / `Important` / `Minor` 表格输出；单轮收敛，仅返工 `Critical` 与 `Important`，`Minor` 记录不阻塞。
