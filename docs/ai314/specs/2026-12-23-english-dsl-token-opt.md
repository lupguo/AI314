# AI314 英文极简 DSL 与运行时 50%+ 降本重构设计规格

- 日期：`2026-12-23`
- 状态：`已确认`
- Scale：`L`

## 1. 目标、非目标与反目标

### 目标
1. **静态体积压至 ≤35%**：将 `CONSTITUTION_L0.md` + 2 工作流 + 8 显式命令共 11 篇核心文档改写为英文极简 DSL，静态估算总 token 从 **~12,673 → ≤3,680（≤原 30%）**，每轮常驻开销（L0 + 10 个 `description`）从 **~2.05k → ≤0.82k tok/turn（-60%）**。
2. **运行时任务 Token 省 50%+ 与资深专家体验**：保留全部现有命令与单/多仓能力，心智对齐 Superpowers；通过 S/M/L 分级直通、单轮打包不可逆决策、`debug` 根因+同类型隐患扫描（Sibling Sweep）及 20/80 生成文档硬预算，减少多轮返工与无效 Subagent 冷启动。
3. **构建期防膨胀护栏**：在 `build/ai314build/validate.py` 与 `cli.py` 新增行数/估算 token 预算告警与统计输出，防止后续迭代规范反弹。

### 非目标
- 不改 `ai314.toml` 版本号（`0.5.0`）、不手改 `dist/`、不引入第三方 Python 依赖（严格 3.11+ 标准库）。
- 不改 `content/stacks/*/BLUEPRINT.md` 及模板（仅 `/ai314:init` 加载，日常零 token 成本）。
- 不改 `platforms/` 适配器、hooks、`platforms/_common/lessons/` 与 `build/ai314build/build.py`（保留 `> AI314 宪法版本：vX.Y.Z` 与 `disable-model-invocation: true`）。
- 不增删或重命名任何技能/命令名，不改变 `docs/ai314/{base,specs,plans,lessons.md}` 与多仓 `<repo_root>` 语义。

### 反目标（做成了但算失败）
- 过度缩写成晦涩符号，导致模型遵循率下降或工程师难读。
- 破坏 Antigravity 8 个显式命令的防误触发约束，或丢失现有安全/工程红线（密钥禁硬编码、多仓不落非 Git 父目录、SPEC 确认硬门禁、DoD 实测证据、禁 `git add -A`/`.` 与 `--no-verify`、不自动 push/merge）。
- `make check`（`validate` + `unittest` + `build` + 双端 `plugin validate`）失败。

## 2. 核心架构与运行时协议（方案 A）

### 方案对比与选型
- **方案 A（已选）**：英文极简 DSL + 专家级运行时降本协议 + 构建期预算护栏（`validate.py`/`cli.py`）。兼顾静态极致压缩、运行时 50%+ 降本与长期防退化。
- 方案 B（弃选）：纯内容层 DSL 重构，不动构建器。缺少自动化防膨胀护栏，易反弹。
- 方案 C（排除）：Hook 侧动态注入仓库上下文。AGY `SessionStart` hook stdout 只能输出 `{}` 无法注入动态上下文，破坏双端对称性，且多仓场景下 Hook 无法预知目标子仓。

### 关键设计决策
1. **语言解耦与双端安全描述**：
   - L0 顶部声明 `Language: reply & write docs in user language (default zh-CN).`，保留 `# ...` 一级标题及 `## 0.`~`## 5.` 编号章节以兼容 `build.py` 与 `tests/e2e/verify.sh`。
   - 正文全用英文祈使 DSL（统一区块标签：`GATE:` / `SCALE:` / `FLOW:` / `BUDGET:` / `NEVER:` / `OUT:`）。
   - `frontmatter.description` 保留精简中文（**10–36 字**）：8 个显式命令保留前缀 `仅显式 /ai314:<name>：` 守住 Antigravity 防误触发；`spec` 保留小改动负触发 `（小改直接做）`。
2. **L0 单点定义（SSOT），技能零重复**：
   - 共用规则仅在 `CONSTITUTION_L0.md` 定义一次并标记短锚点：`L0#repo`（单/多仓根锚定）、`L0#map`（`docs/ai314/base/` 导图+代码优先+默认放行）、`L0#think`（查事实/决策归人/默认值）、`L0#code`（KISS/YAGNI/Minimal Diff）、`L0#verify`（定向精简输出验证）、`L0#doc2080`（20/80 文档预算）、`L0#review-gate`（单轮审查，仅修 Critical/Important）、`L0#commit`（SPEC 绿灯+导图同步后逐仓精准本地 commit）、`L0#sec`（密钥环境变量）。
   - 各 `SKILL.md` 仅引用 `L0#<anchor>`，不重复复述。
3. **S / M / L 三级直通与 `/ai314:execute` 路由**：

| 级别 | 判定条件 | 执行路径 | 省 Token 点 |
| :--: | :-- | :-- | :-- |
| **S** | 单文件 / 明确 Bug / 清晰 CRUD | 主会话直接落地（不拉 `spec`/`tasks`/subagent/自动 commit） | 零流程开销 |
| **M** | 2–4 文件、单仓、中等取舍 | `spec`（`Scale: M`，≤60L）→ 确认 → 直接 `/ai314:execute` 主会话顺序执行并 4 步收尾 | 跳过 `tasks` Plan 与全部 Subagent 冷启动 |
| **L** | 跨模块/跨仓、破坏性契约、状态机/并发/安全、并行 Wave | `spec`（`Scale: L`，≤100L，按需 1 轮盲审）→ `/ai314:tasks`（≤80L）→ `/ai314:execute`（Wave + 按需独立终审） | 仅高复杂任务付出多 Agent 成本 |

   - `/ai314:execute` 路由：传 `plans/*.md` 走 L 模式；传 `Scale: M` 的 `specs/*.md` 直接走 M 主会话执行；传 `Scale: L` 的 `specs/*.md` 无 Plan 时提示先跑 `/ai314:tasks`（用户坚持才直行）；无参优先取最新未完 `plans/*.md`，否则取最新已确认 `Scale: M` SPEC，多候选则询问。
4. **专家级“一次过” SPEC（`spec`）**：先读导图 + 只读 Git 增量探针 + 定点看源码，再**打包 1 轮**抛 1–3 个不可逆决策（推荐最优解置顶 + 2–3 方案 Tradeoff + 影响面；L 级仅当首轮答案打开新不可逆分支时最多追加 1 轮）；保留自动触发 1 行退出出口、复杂 UI 的 Mermaid/HTML 草稿（`.ai314/drafts/` 或 `docs/_drafts/`）及 L 级单轮无上下文 Builder Check。
5. **根因 + 同类型隐患扫描（`debug`）**：保留根因铁律与 2 次失败熔断；在根因证实后、改代码前新增 **Sibling Sweep**——定向 grep/扫描同模式隐患，同根因且微小的顺手同修并补测，超范围不扩 diff（守 `L0#code`），按 `file:line` 列隐患清单供用户决策。
6. **20/80 生成文档硬预算（`L0#doc2080`）**：表格/Mermaid/短条目优先，禁实现细节与流水账；`base/*.md` ≤120 行（超限按 `<名>-<模块>.md` 拆篇）、`specs/*.md` M≤60 / L≤100 行（固定 4 段：Goal & Non/Anti-Goals、Decisions & Defaults、Arch/Contract Impact、Executable DoD）、`plans/*.md` ≤80 行（保留 `Review Focus`、单任务 `Review`、`Overall Review`、`Demand Regression`，零代码块）、`lessons.md` ≤150 行。
7. **全量命令边界保留**：`init`、`docs`、`tasks`、`execute`、`review`（代码 Diff + 文档 Builder Check 双模式）、`worktree`、`retro`、`stats` 保留全部既有参数、路径查找、多仓回退、安全确认与只读约束。

## 3. 体积预算与构建器护栏

### 3.1 11 篇核心文档预算目标
| 文件 | 现状（行 / 估tok） | 目标上限（行 / 估tok） |
| :-- | :--: | :--: |
| `content/constitution/CONSTITUTION_L0.md` | 29 / ~1,281 | ≤26 / ≤450 |
| `content/workflows/spec/SKILL.md` | 62 / ~1,903 | ≤30 / ≤450 |
| `content/workflows/debug/SKILL.md` | 40 / ~747 | ≤22 / ≤260 |
| `content/commands/docs/SKILL.md` | 40 / ~1,212 | ≤26 / ≤340 |
| `content/commands/execute/SKILL.md` | 35 / ~1,555 | ≤26 / ≤380 |
| `content/commands/tasks/SKILL.md` | 45 / ~1,448 | ≤28 / ≤380 |
| `content/commands/review/SKILL.md` | 47 / ~1,254 | ≤26 / ≤350 |
| `content/commands/init/SKILL.md` | 41 / ~783 | ≤22 / ≤260 |
| `content/commands/retro/SKILL.md` | 44 / ~990 | ≤24 / ≤300 |
| `content/commands/worktree/SKILL.md` | 38 / ~792 | ≤22 / ≤260 |
| `content/commands/stats/SKILL.md` | 42 / ~704 | ≤22 / ≤250 |
| **合计（11 篇）** | **463 / ~12,673** | **≤274 / ≤3,680（≤原 30%）** |

### 3.2 构建器契约（`validate.py` & `cli.py`）
- `CJK_RE = re.compile(r"[\u4e00-\u9fff]")`；`estimate_tokens(text: str) -> int`：`round(cjk * 1.1 + (len(text) - cjk) * 0.28)`；行数沿用 `text.count("\n") + 1`。
- 分级告警阈值（均为 `warn` 不阻断构建）：`MAX_RULE_LINES_WARN = 35`、`MAX_RULE_TOKENS_WARN = 600`、`MAX_SKILL_LINES_WARN = 45`、`MAX_SKILL_TOKENS_WARN = 600`、`MAX_BLUEPRINT_LINES_WARN = 60`（蓝图仅查行数、不查 token；保留 `MAX_LINES_WARN = MAX_BLUEPRINT_LINES_WARN` 兼容）。
- 新增只读 dataclass `BudgetSummary(rule_lines, rule_tokens, skills_lines, skills_tokens, total_lines, total_tokens)` 与 `budget_summary(project: Project) -> BudgetSummary`。
- `cli.py` 在 `validate` 与 `build` 成功输出行附带：`L0 ~{s.rule_tokens} tok, {len(project.skills)} skills ~{s.skills_tokens} tok, core ~{s.total_tokens} tok`。

## 4. 验收标准（DoD）

1. **TDD 单测**：`tests/test_validate.py` 覆盖 `estimate_tokens`、L0/SKILL 行数与 token 超限 `warn`（非 `error`）、BLUEPRINT 仅查行数、`budget_summary`（含缺失文件）及 CLI 摘要输出，先红后绿。
2. **体积达标**：11 篇核心文档全部满足 §3.1 行数与估算 token 上限，`make validate` 零 `error`、零 `warn`。
3. **全量门禁**：`make check` 全绿，核对 `dist/{claude,antigravity}/` 产物符合双端规范（`tests/e2e/verify.sh` 需改本机安装态，留作可选安装后冒烟，不纳入提交前强门禁）。
4. **导图回写**：同步更新并精炼 `docs/ai314/base/{PRODUCT,ARCH,API}.md`，每篇 ≤120 行。
