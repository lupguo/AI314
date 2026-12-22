# AI314 架构真相（ARCH）

> 文档版本基线：AI314 v0.5.0｜描述当前真实状态。

## 1. 技术选型与工程约束

| 维度 | 选型与约束 |
| :-- | :-- |
| 构建器与运行时脚本 | Python 3.11+，**仅使用标准库**（如 `tomllib`、`argparse`、`json`、`unittest`），零第三方依赖 |
| Hook 与运维脚本 | Bash（`session-start`、`auto-update`、`tests/e2e/verify.sh`） |
| 配置与清单格式 | TOML（`ai314.toml`、`~/.ai314/config.toml`）、JSON（插件清单、Hook 配置、JSONL 日志）、Markdown（规范与技能） |
| 构建编排与 CI | GNU `Makefile`、GitHub Actions（`ci.yml` / `release.yml`，运行环境 `ubuntu-latest` + Python 3.12） |
| 产物原则 | `dist/` 为构建产物（已 gitignore），禁止手改；规范内容只改 `content/`，平台差异只写在 `platforms/<平台>/adapter.py` |

## 2. 系统架构图

### 2.1 构建与分发架构

```mermaid
flowchart LR
    cfg["ai314.toml"] --> model["ai314build.model"]
    content["content/ (constitution, workflows, commands, stacks)"] --> model
    model --> validate["ai314build.validate"]
    validate --> build["ai314build.build"]
    common["platforms/_common (lessons, auto-update)"] --> build
    build --> claudeAdapter["platforms/claude/adapter.py"]
    build --> agyAdapter["platforms/antigravity/adapter.py"]
    claudeAdapter --> distClaude["dist/claude + dist/.claude-plugin"]
    agyAdapter --> distAgy["dist/antigravity"]
    distClaude --> install["make install / dist 分支"]
    distAgy --> install
```

### 2.2 运行时 Hook 与经验闭环

```mermaid
flowchart TD
    ss["SessionStart Hook"] --> claudeCtx["Claude: session-start 注入 AGENTS.md 上下文"]
    ss --> upd["auto-update (后台, 仅 ~/.ai314 dist clone)"]
    stop["Stop Hook (stdin JSON)"] --> cap["ai314-lessons capture (后台 fork)"]
    cap --> lock["PID 文件锁 / pending.jsonl 延迟队列"]
    lock --> tr["transcript.read (按 byte offset 增量解析)"]
    tr --> sig["signals.extract (纯规则 0 token)"]
    sig --> inbox[".ai314/inbox.jsonl"]
    sig --> metrics[".ai314/metrics.jsonl"]
    sig --> state[".ai314/state.json (最多 20 会话)"]
    inbox --> retro["/ai314:retro -> digest / clear -> docs/ai314/lessons.md"]
    metrics --> stats["/ai314:stats -> stats 统计表"]
```

## 3. 目录分层与模块职责

| 路径 | 职责 |
| :-- | :-- |
| `ai314.toml` | 插件元数据、唯一版本号来源、`[rule]`、`[stacks]` 与 `[[layers]]` 定义 |
| `content/constitution/CONSTITUTION_L0.md` | L0 常驻底线（英文极简 DSL，9 个 `L0#*` SSOT 锚点，无技能索引表） |
| `content/workflows/` | 可自动推导工作流（`spec`、`debug`，短中文 `description` + 英文 DSL 正文） |
| `content/commands/` | 8 个纯显式命令（`init`、`docs`、`tasks`、`execute`、`review`、`worktree`、`retro`、`stats`；英文 DSL 正文） |
| `content/stacks/<name>/` | 可扩展技术栈蓝图（`BLUEPRINT.md` 及可选模板），仅打包进 `skills/init/stacks/` |
| `build/ai314build/model.py` | 解析 `ai314.toml`、`SKILL.md` frontmatter 与栈目录，构建平台无关 `Project` 对象 |
| `build/ai314build/validate.py` | 校验版本号、命名、描述长度、栈蓝图四章结构、密钥正则，并提供 `estimate_tokens`、分级行/token 预算告警与 `budget_summary` |
| `build/ai314build/build.py` | 渲染宪法（插入版本行）、拷贝技能/栈蓝图/经验运行时并调用平台适配器 |
| `build/ai314build/cli.py` | `python3 -m ai314build {validate,build}` 入口，成功输出附带 L0/skills/core 估算 token 摘要 |
| `platforms/claude/adapter.py` | 生成 Claude Code 插件清单、marketplace、Hooks 与注入 `disable-model-invocation` 的技能 |
| `platforms/antigravity/adapter.py` | 生成 Antigravity 插件清单、根目录 `rules/AGENTS.md`、插件根 `hooks.json` 与技能 |
| `platforms/claude/hooks/session-start` | Claude SessionStart 入口：后台触发 `auto-update` 并 JSON 转义注入 `rules/AGENTS.md` |
| `platforms/_common/auto-update` | 两端共用远程自动更新脚本（基于 `~/.ai314` 的 `dist` 分支 `pull --ff-only`） |
| `platforms/_common/ai314-lessons` | 两端共用经验闭环 CLI 可执行入口 |
| `platforms/_common/config.example.toml` | `~/.ai314/config.toml` 配置示例 |
| `platforms/_common/lessons/` | 经验闭环 Python 包（见第 5 节） |
| `scripts/release.py` | 校验并同步更新 `ai314.toml` 版本号与 `CHANGELOG.md` |
| `tests/` | 单元测试（`test_*.py`）、测试夹具（`fixtures/lessons/`）与 e2e 脚本（`e2e/verify.sh`） |
| `dist/` | 构建输出目录（gitignore，禁止手改） |

## 4. 双平台适配差异对照

| 维度 | Claude Code（含 `tclaude`） | Google Antigravity（`agy`） |
| :-- | :-- | :-- |
| 插件清单路径 | `dist/claude/.claude-plugin/plugin.json` + 产物根 `dist/.claude-plugin/marketplace.json` | `dist/antigravity/.antigravity-plugin/plugin.json` |
| L0 规则加载机制 | `hooks/session-start` 读取 `rules/AGENTS.md`，输出 `hookSpecificOutput.additionalContext` | 原生加载插件根目录 `rules/AGENTS.md` |
| 显式命令防误触发 | 对 `manual_only = true` 层的 `SKILL.md` frontmatter 注入 `disable-model-invocation: true` | 不注入该字段 |
| Hook 配置路径与格式 | `hooks/hooks.json`（使用 `${CLAUDE_PLUGIN_ROOT}`） | 插件根 `hooks.json`（按插件名分组，绝对引用 `$HOME/.gemini/config/plugins/ai314/hooks/...`） |
| Hook stdout 要求 | SessionStart 输出 JSON `hookSpecificOutput` | stdout 仅输出 `{}`（后台静默运行） |
| 本地安装与更新 | 目录型 marketplace（`marketplace add/update` + `plugin install/update`） | 无 update 命令，先 `uninstall` 再 `install`；`auto-update` 用 `.installed-rev` 做状态驱动重试 |

## 5. 经验闭环子系统（`platforms/_common/lessons/`）

| 模块 | 职责 |
| :-- | :-- |
| `cli.py` | 命令分发与 `capture` 热路径（校验 `AI314_HEADLESS`、`os.fork()` 脱离 stdio 后台执行、多仓工作区按 transcript 编辑路径归属目标子仓与 `preferred` 粘性、`status` 多仓列子仓及遗留目录告警） |
| `commands.py` | 按需懒加载执行 `digest`、`clear`、`stats`、`distill`、`contribute`、`doctor`；多仓父目录未指定子仓时输出候选清单并返回退出码 `1` |
| `config.py` | 读取 `~/.ai314/config.toml`，合并默认值与环境变量覆盖，忽略未知键并记录告警 |
| `paths.py` | 解析 `AI314_HOME`（默认 `~/.ai314`）、`data/logs/lessons.log`、项目根与多仓工作区（`resolve_project` / `resolve_workspaces` / `child_git_repos` / `match_repo` / `infer_project_from_paths`，多仓不回退父目录、跳过家目录及上级）与匿名 `project_id`（SHA-1 前 8 位） |
| `hookio.py` | 归一化两端 Stop Hook stdin JSON（Claude snake_case vs Antigravity camelCase，保留并过滤多根 `workspacePaths`） |
| `transcript.py` | 按 byte offset 增量解析两端会话 JSONL transcript |
| `signals.py` | 0-token 规则抽取 5 类信号（`correction`/`ok`/`rework`/`test_flip`/`tool_fail`），维护跨轮 `_Turn` 状态 |
| `inbox.py` | 管理项目内 `.ai314/` 文件读写、PID 活性检查文件锁（`STALE_LOCK = 1800s`）与并发 `pending.jsonl` 延迟队列 |
| `digest.py` | 聚合与格式化 `inbox.jsonl` 待复盘信号，支持安全 `clear` |
| `stats.py` | 读取 `metrics.jsonl` 与 `docs/ai314/` 现状，生成按周统计表与趋势 |
| `netcheck.py` / `runner.py` / `backoff.py` | 代理环境注入与连通性预检、无头 Agent 调用与失败退避（供 `distill`/`contribute`/`doctor` 使用） |
| `distill.py` / `contribute.py` / `sampler.py` / `store.py` | 可选的无头提炼、采样、全局存储与上游 PR 回流模块（默认不启用） |

## 6. 构建、测试、安装与发布流水线

- **本地开发与验证（`Makefile`）**：
  - `make validate`：内容与蓝图校验。
  - `make test`：运行 `tests/` 下全部 `unittest -q`。
  - `make build`：构建 `dist/claude` 与 `dist/antigravity` 并生成 `dist/.gitignore`（忽略 `config.toml` 与 `data/`）。
  - `make verify-dist`：调用 `tclaude plugin validate` 与 `agy plugin validate --strict`（CLI 缺失时自动跳过）。
  - `make check`：串联 `validate` + `test` + `verify-dist`（提交前必过）。
  - `make install` / `install-claude` / `install-agy` / `uninstall`：本机两端安装与卸载。
  - `make release NEW=x.y.z NOTE='...'`：校验工作区干净与 tag 未存在 → 调 `scripts/release.py` → 跑 `make check`（失败自动回滚）→ 提交并打 `v<NEW>` tag。
- **端到端验收**：`tests/e2e/verify.sh <agy|tclaude|claude> <期望版本> [期望短语]` 在临时 git 仓库中实测真实 Agent 是否加载目标版本底线与 `spec` 技能。
- **CI（`.github/workflows/ci.yml`）**：PR 与 push `main` 时，在 `ubuntu-latest`（Python 3.12）运行 `make check CLAUDE_BIN=__none__ AGY_BIN=__none__`。
- **Release（`.github/workflows/release.yml`）**：push `v*` tag 时运行 `make check`，通过 git worktree 将 `dist/` 追加提交至 `origin/dist` 分支（严禁重写历史，保证客户端 `pull --ff-only` 兼容）。
