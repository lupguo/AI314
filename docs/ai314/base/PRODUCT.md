# AI314 产品真相（PRODUCT）

> 文档版本基线：AI314 v0.4.0｜描述当前真实状态，特性设计见 `docs/ai314/specs/`。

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

### 3.1 L0 常驻工程底线

源文件：`content/constitution/CONSTITUTION_L0.md`（不渲染技能索引表，每次会话常驻）。共 6 条原则：

| 编号 | 原则 | 核心约束 |
| :-- | :-- | :-- |
| 0 | 项目真相优先 | 锚定目标 Git 仓根 `<repo_root>`（多仓父目录按子仓定位、跨仓指定主仓放 SPEC/Plan，不默认落非 Git 父目录）；`docs/ai314/base/` 作导航导图（Map）快速建立全局心智，代码与配置为最终事实；改动前定点核实受影响模块，文档冲突显式标出漂移点；已默认放行的提问不再打断 |
| 1 | 编码前先思考（Think Before Coding） | 查明事实是 AI 的职责，做决策归用户（Finding facts is your job; decisions are the user's）；区分不可逆决策与可逆细节，模糊且非微小改动先对齐 SPEC |
| 2 | 简单与可维护优先（Simplicity First） | KISS / YAGNI，优先复用标准库与既有依赖，拒绝推测性抽象 |
| 3 | 外科手术变更 & 拦截治标修复 | 严格 Minimal Diff；修 Bug 先定位根因，严禁吞异常、硬编码特判或绕过报错 |
| 4 | 完成定义（DoD） | 明确可验证标准，宣称完成前亲手运行精简验证并附实际输出证据；SPEC/特性完成后自动决策是否按导图原则增量同步 `docs/ai314/base/`；SPEC 特性任务验收并同步文档后在 `<repo_root>` 内自动完成本地 Git 提交（跨多仓按受影响子仓分别精准提交，不自动 push/merge） |
| 5 | 安全底线（不可豁免） | 密钥/Token/凭证走环境变量，`.env*` 加入 `.gitignore`，严禁硬编码 |

### 3.2 可自动推导工作流（2 个）

位于 `content/workflows/`，按用户意图自动触发或通过 `/ai314:<name>` 显式调用：

| 名称 | 用途 |
| :-- | :-- |
| `spec` | 需求对齐（事实/决策分离、导图+Git 增量探针定点核实、Tradeoff 默认最优解、复杂 UI 出原型草稿），落盘后对高复杂度 SPEC 确认前触发单轮无上下文 Builder Check 盲审 |
| `debug` | 根因排查与回归修复，拦截治标补丁 |

### 3.3 纯显式命令（8 个）

位于 `content/commands/`，仅在用户显式调用时触发（Claude 构建产物自动注入 `disable-model-invocation: true`）：

| 命令 | 用途 |
| :-- | :-- |
| `/ai314:init` | 0→1 新项目起手，选择栈蓝图生成骨架、安全 `.gitignore` 与初始 `docs/ai314/base/` |
| `/ai314:docs` | 维护 `docs/ai314/base/` 现状导航导图（防文档爆炸）：模式 A 全量提炼，模式 B 以 `docs/ai314/base/` 上次提交为基线增量校准漂移 |
| `/ai314:tasks` | 基于分治思想将已确认 SPEC 拆解为含并行波次（Wave）、接口契约与 DoD 命令的任务计划 |
| `/ai314:execute` | 按任务规模在当前会话或按波次派发 subagent 执行，完成 SPEC 终验、自动决策是否按导图原则增量更新 `docs/ai314/base/`，并在绿灯后自动完成本地 Git 提交 |
| `/ai314:review` | 对照 L0、`docs/ai314/base/` 与关联 SPEC 审查代码改动、分支 Diff/PR，或对 SPEC/RFC/技术方案/复杂 Prompt 做无上下文 Builder Check 盲审 |
| `/ai314:worktree` | 启动隔离开发 worktree（`start`）或在 DoD 绿灯后收口清理（`close`） |
| `/ai314:retro` | 基于近期会话捕获的纠偏与高频 OK 信号，在当前强模型会话中复盘并沉淀 `lessons.md`（方案 A） |
| `/ai314:stats` | 只读查看当前项目效果统计（`N` / `--days N`、`--json`），或 `/ai314:stats status` 查看采集状态 |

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
3. **中大型特性闭环**：`/ai314:spec`（导图+Git 增量探针、对齐并按复杂度盲审后确认 SPEC）→ `/ai314:tasks`（拆解波次计划）→ `/ai314:execute`（可选 `/ai314:worktree` 隔离执行，收尾自动决策是否增量同步 `docs/ai314/base/` 导图并自动本地 commit）→ `/ai314:review`（审查 Diff/SPEC 或方案盲审）；需全量建档或人工校准历史漂移时显式调用 `/ai314:docs`。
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
