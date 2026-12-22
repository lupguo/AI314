---
name: execute
description: 仅当用户显式调用 /ai314:execute 时使用：按已拆解的任务计划弹性执行（当前会话或按波次派发 subagent），并完成 SPEC 终验与文档回写。
---

# AI314 任务执行与 SPEC 终验

仅在用户显式调用 `/ai314:execute` 时执行。输入为 `docs/ai314/plans/YYYY-MM-DD-<slug>.md` 及其关联的 SPEC 与 `docs/ai314/base/`。

## 1. 选择执行方式（按规模弹性切换）

- **当前会话顺序执行**：单文件改动、明确 Bug 修复、边界清晰的 CRUD，或任务数较少（通常 ≤4）/改动集中/强顺序耦合时，直接在当前会话顺序执行，禁止为小任务派发 subagent；省 Token 且上下文连贯。
- **按波次派发 subagent 并行执行**：计划含多个写入文件互不重叠的独立 Task 或规模较大时使用；按 Wave 推进：
  - 每个 subagent 只投喂：**该单个 Task 全文 + 关联接口签名 + Global Constraints**（不要灌入无关上下文）。
  - 主会话等待本波次全部完成后，检查跨任务接口集成并跑波次回归测试，再进入下一 Wave。

## 2. 执行纪律

- 逐 Task 执行并运行定向、精简输出的 `DoD` 命令确认通过（仅失败时展开详尽日志，不将大段全绿日志灌入上下文）；在 plan 文件中勾选完成项。
- 若某 Task 标注 `Review: subagent`，在其 `DoD` 通过后派发独立 agent 对该 Task 改动做**单轮审查**（SPEC + 代码质量合并）；仅 `Critical / Important` 问题触发返工循环，`Minor` 不返工。
- 严格遵循 L0：Minimal Diff、不擅改公开接口、不吞错、不改断言骗测试。
- 遇测试/运行失败时遵循 `ai314:debug` 先定位根因；连续 2 次失败或发现 SPEC 缺口/假设不成立时，**立即停手**向用户对齐，不擅自硬改偏离设计。

## 3. SPEC 终验闭环（不可跳过）

全部任务完成后，必须按顺序完成以下 3 步再向用户汇报完成：

1. **单轮精简自检 / 独立 Agent 审查**：按计划收尾任务的 `Overall Review` 决策执行：`main-session` 由主会话完成 SPEC 逐条核对 + L0 Diff 单轮自检；`independent-agent` 则派发 1 个独立 agent（仅投喂关联 SPEC + 整体 `git diff` + 关键 `docs/ai314/base/`）做单轮 SPEC 合规与代码质量审查。无论哪种方式，仅 `Critical / Important`（功能缺陷、安全/并发漏洞、遗漏需求）触发返工循环，不对 `Minor` 风格反复返工。
2. **需求整体回归与验证证据**：按计划收尾任务的 `Demand Regression` 决策执行：标注 `add-e2e-regression` 时先补充并运行针对本次需求的端到端/集成整体回归测试，再运行精简输出的验证/lint/构建命令（仅失败时展开详尽日志），附上精简命令与关键输出摘要，不倾倒冗长全绿日志。
3. **活文档回写**：若 SPEC 含 `docs/ai314/base/` 影响清单，按增量原则同步更新受影响段落（保持“现状文档”），并在汇报中列出更新文件与任何 AI 默认采用的可逆细节。
