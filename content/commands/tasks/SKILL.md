---
name: tasks
description: 仅当用户显式调用 /ai314:tasks 时使用：参考分治思想把已确认的 SPEC 拆解为含并行波次、接口契约与 DoD 回归命令的任务计划。
---

# AI314 任务拆解（分治计划）

仅在用户显式调用 `/ai314:tasks` 时执行。先按 L0 §0 锁定 `<repo_root>`（跨多仓需求取 SPEC 所在的主仓 `<primary_repo>`）。前置要求：必须已有用户确认的 SPEC（`<repo_root>/docs/ai314/specs/YYYY-MM-DD-<slug>.md`）；若尚未对齐，提示先走 `ai314:spec`。SPEC 盲审已在 spec 确认前收口；若 SPEC 已由用户确认，直接拆解计划，不再重复盲审。

## 1. 设计原则

- **粗粒度垂直切片**：将高内聚改动（如数据模型 + 业务逻辑 + 单元测试）合并为一个垂直切片 Task，禁止拆成 2~5 分钟的碎微任务。
- **只写契约不贴实现**：计划中只写接口/数据结构签名、关键步骤与验收标准（DoD），**严禁在计划里贴完整实现代码块**。
- **自包含可执行**：每个 Task 必须写清“改哪些文件、输入输出接口、实现步骤、DoD 验证命令”，让执行者（当前会话或 subagent）无需重新猜设计。
- **分治与并行友好**：把互不依赖、**写入文件互不重叠**的任务归入同一并行波次（Wave），降低单次上下文负担并支持并发执行与独立回归。
- **TDD 聚焦主链路与边界**：每个 Task 绑定自己的最小测试与验证命令。

## 2. 输出文件与结构

写入 `<repo_root>/docs/ai314/plans/YYYY-MM-DD-<slug>.md`，严格包含以下段落：

1. **头部元信息**：
   - `Goal`（一句话目标）
   - `Spec`（对应 `<repo_root>/docs/ai314/specs/...` 路径）
   - `Repos`（跨多仓时必填：标明主仓 `<primary_repo>` 与关联受影响子仓）
   - `Global Constraints`（从 SPEC 提取的关键约束、兼容要求、禁改项）
   - `Execution Mode`（推荐：当前会话顺序执行 / 按波次派发 subagent 并行执行，及一句理由）
2. **文件责任地图**：列出所有 `Create` / `Modify` / `Test` 文件及各自单一职责（跨多仓时显式标明归属仓路径）。
3. **风险边界清单（Review Focus）**：列出 3~5 个 SPEC 未显式展开但最易出错的输入/失败模式，并把对应测试挂到拥有该代码的 Task 中。
4. **分治任务与并行波次（Wave 1, Wave 2 …）**：
   - 标注波次间依赖；同一 Wave 内各 Task 修改的文件集合必须不相交。
   - 每个 Task 格式：
     - `Files`：`Create` / `Modify` / `Test` 精确路径
     - `Interfaces`：`Consumes` / `Produces`（关键函数/API/数据结构签名）
     - `Steps`：TDD 最小动作清单（写失败测试 → 确认失败 → 最小实现 → 通过测试）
     - `DoD`：采用定向、输出精简的可执行验证与回归命令（如不加 `-v`、`pytest -q --tb=short`，预期通过）
     - `Review`：`none`（默认，低/中复杂度仅靠 DoD 自检）或 `subagent`（仅当该 Task 涉及核心接口、跨模块契约、并发/状态机或安全边界等高风险复杂度时启用，完成后派发独立 agent 做单轮审查）
5. **收尾任务（固定放在最后波次）**：
   - `Overall Review`（按整体需求复杂度二选一并写明理由）：`main-session`（改动集中/低中复杂度，主会话单轮精简自检）或 `independent-agent`（跨多模块/核心架构改动/高风险需求，派发 1 个独立 agent 对整个需求 diff 做单轮 SPEC 合规 + 代码质量审查）。
   - `Demand Regression`（针对本次需求的整体回归测试策略）：明确标注 `targeted-only`（仅跑受影响模块既有测试）或 `add-e2e-regression`（为本次需求的关键端到端/跨模块主链路补充并运行整体回归测试），并写明具体回归命令或新增用例路径。
   - `docs/ai314/base/` 导图回写评估（收尾按 SPEC 影响清单与实际 diff 自动决策是否增量更新；跨多仓按受影响子仓分别评估各自 `docs/ai314/base/`，纯内部实现跳过；严守导图原则，不写代码实现细节）。
   - `自动本地提交（Git Commit）`：前 3 项全部绿灯后，在目标 Git 仓库（`<repo_root>`；跨多仓时按受影响子仓分别执行）内仅精准暂存本次 SPEC 任务变更与关联 `docs/ai314/` 文件，遵循仓库提交规范完成本地 `git commit`（严禁 `git add -A`/`.`、`--no-verify` 或自动 `push`/`merge`）。

完成后呈给用户确认计划，再进入 `/ai314:execute`。
