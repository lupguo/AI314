# AI314 产品真相（PRODUCT）

> 文档版本基线：AI314 v0.5.0｜描述当前真实状态，特性设计见 `docs/ai314/specs/`。

## 1. 业务定位与核心理念

AI314（AI31415926…）是一套遵循 **Less Is More** 原则的跨平台 AI 工程实践插件，面向 **Claude Code（含 `tclaude`）** 与 **Google Antigravity（`agy`）**。

核心理念：**插件侧极薄，项目侧收敛。** 插件仅分发极短常驻底线、2 个可自动推导工作流、8 个纯显式命令与可扩展栈蓝图；每个业务项目的产品、架构、接口、UI 与踩坑经验统一落盘在业务项目自身的 `docs/ai314/` 目录中，避免依赖冗长的全局提示词反复猜测上下文。

## 2. 目标用户与使用场景

- **目标用户**：使用 Claude Code 或 Google Antigravity 进行日常软件研发的个人开发者与工程团队。
- **核心场景**：
  - 跨会话丢失项目背景、反复解释架构与约束。
  - 需求模糊时直接编码、过度抽象、引入未经要求的功能。
  - 修 Bug 治标不治本、忽略验证或粘贴大段测试日志浪费上下文。
  - 同类工程决策反复向用户发起确认打断。
  - 跨多技术栈（后端、Web 管理台、iOS、macOS 菜单栏、爬虫脚本）统一工程起手式与规范。

## 3. 核心功能清单

### 3.1 L0 常驻工程底线（SSOT 英文极简 DSL）

源文件：`content/constitution/CONSTITUTION_L0.md`（正文英文极简 DSL，顶部声明 `Language: match user language (default zh-CN)`；不渲染技能索引表，共 ≤26 行 / ~450 tok，按短锚点单点定义供各技能引用）：

| 编号 / 锚点 | 原则 | 核心约束 |
| :-- | :-- | :-- |
| 0 `L0#repo` / `L0#map` | 项目真相优先 | `<repo_root>` 锚定单/多仓根（不写非 Git 父目录）；`base/` 作导图，代码为最终事实；直接沿用默认放行项 |
| 1 `L0#think` | 编码前先思考 | 事实 AI 自查、决策归用户；确认不可逆分歧，默认可逆细节；模糊非微小走 `ai314:spec`，小改直接做 |
| 2 `L0#code` | 简单与根因修复 | KISS/YAGNI + 严格 Minimal Diff；Bug 先根因排查（`ai314:debug`），禁吞错与治标补丁 |
| 3 `L0#verify` / `L0#doc2080` / `L0#review-gate` / `L0#commit` | DoD | 精简验证（禁灌全绿日志）；20/80 硬预算（`base≤120L`、`SPEC M≤60/L≤100L`、`Plan≤80L`、`lessons≤150L`）；单轮审查仅修 `Critical`/`Important`；SPEC 绿灯+导图同步后逐仓精准本地 commit |
| 4 `L0#sec` | 安全底线（不可豁免） | 密钥/Token/凭证走环境变量，`.env*` 加入 `.gitignore`，严禁硬编码 |

### 3.2 可自动推导工作流（2 个）

位于 `content/workflows/`（短中文 `description`，英文极简 DSL 正文），按意图自动触发或 `/ai314:<name>` 显式调用：

| 名称 | 用途 |
| :-- | :-- |
| `spec` | S/M/L 分级直通；导图+Git 探针后 1 轮打包不可逆决策（推荐默认最优解）；产出 20/80 SPEC（`Scale: M\|L`）；L 级按需 1 轮无上下文 Builder Check |
| `debug` | 根因排查 + **Sibling Sweep**（同模式隐患扫描：微小同根因顺手修，超范围列 `file:line` 清单）+ 2 次失败熔断 |

### 3.3 纯显式命令（8 个）

位于 `content/commands/`（`description` 保留 `仅显式 /ai314:<name>：` 前缀防 AGY 误触发；Claude 注入 `disable-model-invocation: true`）：

| 命令 | 用途 |
| :-- | :-- |
| `/ai314:init` | 0→1 新项目起手，按栈蓝图生成骨架、安全 `.gitignore` 与初始 `docs/ai314/base/` |
| `/ai314:docs` | 维护 `docs/ai314/base/` 导图（`≤120L`/篇）：模式 A 全量提炼，模式 B Git 增量校准漂移 |
| `/ai314:tasks` | 将已确认 L 级 SPEC 拆解为 `≤80L` 的 Wave 并行计划（契约+DoD，零代码块） |
| `/ai314:execute` | 按输入自动路由：L 级执行 `plans/*.md`（Wave subagent），M 级直行 `Scale: M` `specs/*.md`（主会话跳过 Plan），4 步终验+回写+精准 commit |
| `/ai314:review` | 对照 L0、`base/` 与 SPEC 单轮审查 Diff/PR，或对 SPEC/RFC/Prompt 做无上下文 Builder Check 盲审 |
| `/ai314:worktree` | 启动隔离开发 worktree（`start`）或在 DoD 绿灯后收口清理（`close`） |
| `/ai314:retro` | 基于捕获的纠偏与高频 OK 信号复盘沉淀 `lessons.md`（方案 A） |
| `/ai314:stats` | 只读查看效果统计（`N` / `--days N`、`--json`），或 `/ai314:stats status` 查采集状态 |

### 3.4 可扩展栈蓝图库（5 套）

位于 `content/stacks/<name>/`，仅打包进 `skills/init/stacks/`，日常会话不可见：

- `go-microservice`（含 `BLUEPRINT.md` 与 `Makefile.tpl`）
- `web-admin`（含 `BLUEPRINT.md`）
- `ios-app`（含 `BLUEPRINT.md`）
- `macos-menubar`（含 `BLUEPRINT.md` 与 `preview_template.html`）
- `crawler-script`（含 `BLUEPRINT.md`）

新增技术栈只需新增 `content/stacks/<name>/BLUEPRINT.md`（含 `## 1.`~`## 4.` 四章）及可选模板文件，构建器自动发现并打包，无需改动代码。

### 3.5 经验采集与复盘（默认方案 A）

- 默认模式 `lessons.mode = "capture-only"`：Stop hook 以 **0 token** 静默方式，按规则从会话增量日志提取 5 类信号：
  - `correction`（用户纠偏）
  - `ok`（高频直接放行确认）
  - `rework`（同一文件跨 ≥3 轮重复编辑）
  - `test_flip`（测试先挂后过）
  - `tool_fail`（同一命令连续失败）
- 信号与指标写入业务项目 `.ai314/inbox.jsonl` 与 `.ai314/metrics.jsonl`（目录自带 `.gitignore` 忽略全部内容）。
- 用户按需执行 `/ai314:retro` 在当前强模型会话复盘、逐条确认落盘 `docs/ai314/lessons.md` 并清理 inbox；无需外部 LLM API Key。
- 可通过 `/ai314:stats` 查看各周期纠偏/OK/返工/卡壳率趋势。
- 仓库同时保留可选的无头提炼（`distill`）与上游回流（`contribute`）能力，默认关闭（`contribute = false`）。

## 4. 关键业务流程

1. **0→1 新项目起手**：调用 `/ai314:init` → 选用匹配栈蓝图 → 生成项目骨架、安全配置与初始 `docs/ai314/base/`。
2. **存量项目接入**：调用 `/ai314:docs`（模式 A）→ 扫描仓库并确认大纲 → 落盘 `docs/ai314/base/` 作为唯一真相源。
3. **S/M/L 特性闭环**：S（小改）直行；M（2–4 文件单仓）`spec`（`Scale: M`，≤60L）→ 确认 → 直接 `/ai314:execute`（主会话跳过 Plan 与 Subagent）；L（跨模块/跨仓/高风险）`spec`（`Scale: L`，≤100L + 盲审）→ `/ai314:tasks`（≤80L Wave）→ `/ai314:execute`（可选 `/ai314:worktree`）。
4. **经验复盘闭环**：日常会话 Stop hook 静默采集 → 积累信号后调用 `/ai314:retro` → 分类呈报并确认写入 `docs/ai314/lessons.md` → `ai314-lessons clear` 清理已复盘信号。
5. **插件远程自动更新**：SessionStart hook 后台触发 `auto-update`（仅当 `~/.ai314` 为 `dist` 分支 git clone 时生效），默认每 6 小时检查一次并通过 `git merge --ff-only` 拉取新版本。

## 5. 非目标与边界

- 不作为业务项目代码的运行时依赖，不向业务项目注入第三方 Python 包。
- 不替用户存储、管理或硬编码任何 API Key、Token 或凭证（认证由各 Agent CLI 自身登录态负责）。
- `/ai314:retro` 不在未经用户逐条确认的情况下擅自修改 `docs/ai314/lessons.md` 或全局规范。
- 仓库本身无独立 GUI / Web 界面，因此不维护 `UI.md`。

## 6. 核心术语

| 术语 | 含义 |
| :-- | :-- |
| L0（常驻底线） | 每次会话均加载的极薄工程原则（`CONSTITUTION_L0.md`），不附带技能索引表 |
| Workflow（工作流） | `content/workflows/` 下可被模型按意图自动推导的技能（`spec`、`debug`） |
| Command（显式命令） | `content/commands/` 下仅允许显式调用的命令（Claude 注入 `disable-model-invocation: true`） |
| Stack Blueprint（栈蓝图） | `content/stacks/<name>/BLUEPRINT.md` 技术栈起手模板，仅随 `init` 技能打包 |
| 方案 A | 默认 `capture-only` 静默采集 + 在当前强模型会话手动运行 `/ai314:retro` 复盘的模式 |
| `dist` 分支 | GitHub Releases（push `v*` tag）发布后的构建产物分支，供客户端 `pull --ff-only` 自动更新 |
