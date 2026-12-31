# 提示词提炼吸收与 `docs/drafts/` 静态原型规范 Spec

> 只写目标、范围、外部契约、权衡与行为级验收，禁写逐文件改动明细、内部签名与伪代码；M 级尽量 1 屏可读。

- **日期**：`2027-01-01`
- **级别**：`M`
- **状态**：`已实施`

## 1. Project Goal
从过往 40 条 VibeCoding 提示词中克制吸收最高杠杆的降摩擦对齐条款、架构腐化体检维度与离线 HTML 原型规范，并将静态原型路径从 `/tmp/ai314-mockups/` 统一迁至项目内 `docs/drafts/{YYYY-MM-DD-<feature>}/`（默认 `.gitignore` 忽略），进一步降低人机对齐与设计决策摩擦。

## 2. Scope & Non-Goals
- **In Scope**：
  - `content/constitution/CONSTITUTION_L0.md` 第 2 节：融入「已知事实自查绝不反问、主动提醒漏提关键盲点与需求矛盾、可逆细节默认按主流最佳实践落地」。
  - `content/skills/spec/SKILL.md` 第 3 节：静态原型目录迁至 `docs/drafts/{YYYY-MM-DD-<feature>}/`（默认本地留档不随代码提交），并融入单文件零外部 CDN 交互式离线 HTML 质量与浏览器自检标准。
  - `content/skills/init/SKILL.md` 第 2 节：`.gitignore` 模板补充 `docs/drafts/`。
  - `content/principles/principle-architecture-design/SKILL.md`：收敛「腐化体检与有序重构」行动准则及对应自检判据。
  - 完成门禁、A/B 对照与行为级回归验收后提交，并执行 `make release-install` 发版 `v0.6.4`。
- **Non-Goals（明确不做）**：
  - 不吸收 Worktree 全生命周期铁律、依赖克制/Why 注释、10x 目标挑战等 P1 项。
  - 不做 Web 可观测看板（另开需求与 `agent-monitor` 融合考虑）。
  - 不修改 `packaging/` 构建代码、现有 10 题 `ab_cases.py` 基线与历史归档文档。

## 3. Constraints
- **硬约束与对外契约**：
  - `CONSTITUTION_L0.md` 总长 ≤ 28 行，保留一级标题与 `## 0. 语言约束（最高优先级）`，零禁用词（见 `tests/test_build.py`）。
  - `principle-architecture-design/SKILL.md` 保持 15–25 行、3–5 条行动准则，`description` 不含 `|`。
  - 源码 `SKILL.md` 禁写 `disable-model-invocation`，无硬编码密钥。
- **决策边界**：具体措辞与排版微调由实施阶段在行数与契约预算内定稿。

## 4. Module Impact
| 模块 | 职责变化 |
| :-- | :-- |
| `content/constitution/` | L0 第 2 节补齐自查已知不反问、主动补盲与默认最佳实践落地准则 |
| `content/skills/spec/` | 原型路径从 `/tmp/ai314-mockups/` 迁至 `docs/drafts/{YYYY-MM-DD-<feature>}/` 并补齐单文件离线 HTML 自检标准 |
| `content/skills/init/` | `.gitignore` 契约模板默认忽略 `docs/drafts/` |
| `content/principles/principle-architecture-design/` | 补齐腐化体检维度与源码证据驱动的分步重构准则 |

## 5. Must-not-break 路径
- `SM-01`~`SM-04`：`make validate`、`make test`、`make check`、双端安装与 `verify.sh` 隔离/可见性。
- `UC-01-E1` / `UC-01-E2`：模糊需求先对齐不改码、琐碎 typo 直通不建 Spec。
- `UC-02-AB-REG`：A/B 对照 `TAG=l0` 与 `TAG=spec` 零退化。

## 6. Test Plan（行为级增量验收）
| 验收项 | 验证命令 | 预期结果 |
| :-- | :-- | :-- |
| 离线校验、单测与双端产物门禁 | `make check` | 退出码 `0`；`5 个核心技能，7 条场景原则技能（共 12 个技能）`、`OK`、`✅ check 通过` |
| A/B 回归对照（提交前对比 `HEAD`） | `make eval-ab AGENT=tclaude BASE=HEAD TAG=l0 && make eval-ab AGENT=tclaude BASE=HEAD TAG=spec` | 退出码 `0`；`REGRESSION=0`、`EXEC_ERROR=0` |
| 发版与本机双端同步安装 | `make release-install NOTE='...'` | 退出码 `0`；升级至 `v0.6.4` 且 `agy` 为 `skills 12 · rules 1 · hooks 0` |
| 双端真实会话探针 | `tests/e2e/verify.sh tclaude 0.6.4 && tests/e2e/verify.sh agy 0.6.4` | 退出码 `0`；双端可见 `v0.6.4`、第 0 节语言约束及预期技能隔离 |
| 受影响域行为级回归 | `make eval-claude CASE=E1 && make eval-claude CASE=E2 && make eval-agy CASE=E1 && make eval-agy CASE=E2` | 退出码 `0`；双端 `E1 PASS`、`E2 PASS` |

## 7. Decision Log
| 决策 | 选择 | 放弃 | 依据 |
| :-- | :-- | :-- | :-- |
| 提示词吸收范围 | 仅 P0（降摩擦对齐/补盲/矛盾提醒）+ P2（`spec` 静态原型规范）+ 架构重构体检 | 同步吸收 Worktree/依赖克制/10x 挑战等 P1 | 克制迭代，避免规则膨胀 |
| 架构重构落点 | 收敛到 `principle-architecture-design` 第 3 条 | 新建独立原则技能 | 现有 19 行/4 条，仍在预算内且强内聚 |
| 静态原型目录与 Git 策略 | `docs/drafts/{YYYY-MM-DD-<feature>}/` + `.gitignore` 默认忽略（选项 A） | `/tmp/ai314-mockups/` 或默认入仓（选项 B） | 兼顾项目内留档回看与仓库清洁 |
| Web 可观测看板 | 延后单开需求（结合 `agent-monitor` 评估） | 仓内新建静态看板 | 属 AI 工程原生成熟度问题，需独立对齐 |
