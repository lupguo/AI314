---
name: docs-maintain
description: 仅显式 /ai314:docs-maintain：同步校准 docs/base/ 真源文档，或执行 promote/prune 原则晋升与淘汰。
---

# `docs-maintain` — 真源同步与零守护进程原则演进

## 模式 A — 同步（默认：`/ai314:docs-maintain`）
1. 锚定 `<repo_root>`；若 `docs/base/` 不存在则全量扫描代码提炼初始基线，否则结合最近 Git 变更做增量校准。
2. 同步校准以下真源文档（表格 / Mermaid / 短要点优先，漂移时**以代码为准**）：
   - `docs/base/ARCH.md`：模块图、分层红线、外部边界契约、`Feature Map`；
   - `docs/base/UI.md`（仅含 UI 项目）：Design Token、布局密度、组件与图标基线；
   - `docs/base/CICD.md`：启动/验活命令、端口、构建/部署流程、`pre-pr` 门禁、测试环境与测试账号（**强制核查：仅账号名 + 环境变量名，严禁明文密码/密钥**）；
   - `docs/base/UserCases/{smoke.md, core_ucase.md}`：冒烟与按模块沉淀的核心特性用例（若发现过期或已删除功能的用例，标记清理）。
3. 落盘前向用户列出改动摘要（或有大面积删除/改写时先展示 Diff 确认）。

## 模式 B — `promote`（`/ai314:docs-maintain promote`）
> 零后台守护进程、零额外持久化日志文件；仅读取当前会话、现有 `docs/specs/*.md` 的 `Decision Log`、`docs/plans/*.md` 失败归因表及 `git log` 历史。

执行以下三项审计：
1. **晋升与代码下沉（Promote）**：
   - 识别满足“三次信号”的规则：同类根因 ≥2 次、同一原则引用 ≥3 次、或执行中依赖了尚不存在的原则。
   - 优先考虑**下沉为可执行 Lint / 测试 / CI 检查**（写入代码与 `docs/base/CICD.md`）；无法代码化时再按**三门禁**（可执行或明确 `Prefer X over Y`、≥2 个独立场景或高危、不导致过度保守）提炼候选条款进 `AGENTS.md`。
2. **淘汰审计（Prune & 消融拷问）**：
   - 扫描现有 `AGENTS.md` 与引用的场景原则，逐条做**消融拷问**（删掉该条是否真的引发错误？能否下沉到 `Makefile check` / Linter？），标记长期未改变决策、过于空泛、或已被代码/CI 强制门禁覆盖的僵尸条款，建议精简或删除。
3. **跨项目候选**：
   - 若某条原则具有明显跨项目通用性（不属于单项目业务细节），明确列出并建议沉淀到 AI314 插件的 `content/principles/principle-<name>/SKILL.md`。

**确认门禁**：所有 `promote` / `prune` 变更必须先输出**精确 Diff**，**经用户明确确认后再落盘**。
