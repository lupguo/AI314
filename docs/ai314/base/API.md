# AI314 接口与契约真相（API）

> 文档版本基线：AI314 v0.5.0｜覆盖配置文件、CLI、Hook I/O、脚本契约与环境变量。

## 1. `ai314.toml` Schema 与内容校验契约

### 1.1 `ai314.toml` 字段

| 表 / 字段 | 必填 | 说明 |
| :-- | :-- | :-- |
| `[plugin].name` | 是 | 插件名（当前 `ai314`） |
| `[plugin].version` | 是 | 唯一版本号来源，必须符合 semver `x.y.z` |
| `[plugin].description` | 否 | 插件描述，写入两端 manifest 与 marketplace |
| `[plugin].author` | 否 | 作者名（写入 `author.name`） |
| `[plugin].repository` | 否 | 仓库 URL |
| `[rule].source` | 是 | L0 常驻底线相对路径（`content/constitution/CONSTITUTION_L0.md`） |
| `[stacks].dir` | 否 | 栈蓝图根目录（`content/stacks`） |
| `[stacks].target_skill` | 含栈时必填 | 蓝图打包目标技能名（`init`），必须存在于已加载技能中 |
| `[[layers]].id` | 是 | 层标识（如 `workflows`、`commands`） |
| `[[layers]].skills_dir` | 是 | 该层技能目录相对路径 |
| `[[layers]].prefix` | 否 | 该层技能名强制前缀（当前均为空） |
| `[[layers]].manual_only` | 否 | 默认 `false`；为 `true` 时 Claude 产物注入 `disable-model-invocation: true` |

### 1.2 `validate.py` 校验规则

- **error（退出码 1）**：
  - `version` 不符合 `^\d+\.\d+\.\d+$`；`rule.source` 文件不存在。
  - 技能 `SKILL.md` frontmatter 缺少 `name`、`name != dir_name`、`name` 不是 ≤64 字符小写 kebab-case、`description` 长度 <10、违反层 `prefix` 或技能重名。
  - `stacks.target_skill` 不存在；栈目录名不是 ≤64 字符小写 kebab-case；缺少 `BLUEPRINT.md` 或缺少 `## 1.`、`## 2.`、`## 3.`、`## 4.` 任一章节。
  - 文本文件（`.md`/`.tpl`/`.html`/`.sh`/`.txt`/`.toml`/`.json`/`.yaml`/`.yml`/无后缀）命中硬编码密钥正则（常见 `sk-`、`ghp_`、`AKIA`、`password=...` 模式）。
- **warn（不阻塞构建）**：
  - L0 规则：`>35` 行（`MAX_RULE_LINES_WARN`）或估算 `>600` token（`MAX_RULE_TOKENS_WARN`）。
  - 技能 `SKILL.md`：`>45` 行（`MAX_SKILL_LINES_WARN`）或估算 `>600` token（`MAX_SKILL_TOKENS_WARN`）。
  - 栈蓝图 `BLUEPRINT.md`：仅校验行数 `>60`（`MAX_BLUEPRINT_LINES_WARN`；保留 `MAX_LINES_WARN` 别名），不校验 token。
- **预算估算契约**：`estimate_tokens(text)` 按 `round(cjk * 1.1 + (len(text) - cjk) * 0.28)`（`CJK_RE = [\u4e00-\u9fff]`）计算；`budget_summary(project)` 返回只读 `BudgetSummary`（缺失文件记 `0`）。

## 2. 构建器 CLI（`ai314build`）

调用方式：`PYTHONPATH=build python3 -m ai314build <command> [options]`

| 子命令 | 参数 | 说明与退出码 |
| :-- | :-- | :-- |
| `validate` | `--root .` | 校验内容与配置；通过打印技能数、版本与预算摘要（`L0 ~X tok, N skills ~Y tok, core ~Z tok`）并返回 `0`，有 `error` 返回 `1` |
| `build` | `--root .` `--out dist` `--platforms claude,antigravity` | 先校验后全量重建指定平台产物（先删后建防残留），成功同样附带预算摘要；未知平台退出，成功返回 `0` |

## 3. 经验闭环 CLI（`ai314-lessons`）

位于插件 `<插件目录>/hooks/ai314-lessons`。

| 子命令 | 参数与默认值 | 说明 |
| :-- | :-- | :-- |
| `capture` | `--platform {claude,antigravity}`（默认 `claude`）、`--foreground` | 从 stdin 读取 Hook JSON；默认后台 fork 立即返回 `0`，`--foreground` 用于同步调试 |
| `digest` | `--project <cwd>` `--limit 50` `--json` | 输出项目 `.ai314/inbox.jsonl` 待复盘信号（默认 Markdown，可选 JSON） |
| `clear` | `--project <cwd>` `--count N` | 清理前 `N` 条 inbox 信号（省略时按实现清理） |
| `stats` | `--project <cwd>` `--days N` `--json` | 输出各周期纠偏/OK/返工/卡壳统计表（默认 Markdown，可选 JSON） |
| `distill` | `--project <cwd>` | 加锁后手动触发无头提炼（非空时执行） |
| `contribute` | 无 | 手动触发上游 PR 回流检查 |
| `status` | 无 | 打印 `home`、`mode`、`contribute`、`runner`、脱敏代理地址、当前项目与 inbox 条数（多仓父目录列出各子仓并检测遗留 `.ai314/` 与 `docs/ai314/`；非项目目录显式输出 `project: none`）、`backoff`、项目映射及配置告警 |
| `doctor` | 无 | 依次预检网络连通性与无头 Runner 输出（期望 JSON `{"ok":1}`） |

多仓工作区约定：`digest`、`clear`、`stats`、`distill` 在多仓父目录（非 Git 且直接非隐藏子目录含 ≥2 个 Git 仓）下不回退到父目录，改为向 stdout 输出候选子仓清单并返回退出码 `1`。

## 4. 配置文件、项目侧数据与 Hook I/O 契约

### 4.1 用户配置 `~/.ai314/config.toml`（可选）

参考模板：`platforms/_common/config.example.toml`。文件不存在时全部取默认值；未知键告警忽略；**禁止存放任何 Token 或密钥**。

| 配置段 | 键 | 默认值 | 说明 |
| :-- | :-- | :-- | :-- |
| `[lessons]` | `mode` | `"capture-only"` | `capture-only`（默认）/ `on` / `off` |
| `[lessons]` | `contribute` | `false` | 是否允许自动向 upstream 提 PR |
| `[lessons]` | `upstream` | `"lupguo/AI314"` | 上游仓库 |
| `[lessons]` | `src` | `"~/.ai314-src"` | 上游源码本地 clone 路径 |
| `[lessons]` | `distill_min` | `10` | 触发无头提炼的未处理反面信号阈值 |
| `[lessons]` | `contrib_min` | `3` | 触发回流的待回流条目阈值 |
| `[agent]` | `runner` / `bin` / `model` / `extra_args` / `timeout` | `"auto"` / `""` / `""` / `[]` / `300` | 无头 Agent 配置（`[agent.contribute]` 默认覆盖 `timeout = 900`） |
| `[network]` | `https_proxy` / `http_proxy` / `all_proxy` / `no_proxy` / `probe_url` | 均为空字符串 | 仅注入无头子进程，不影响当前会话 |

### 4.2 业务项目侧 `.ai314/` 数据文件

| 文件 | 格式与契约 |
| :-- | :-- |
| `.gitignore` | 自动创建，内容为 `*`，避免业务项目误提交采集数据 |
| `inbox.jsonl` | 每行一条 JSON 信号，含 `ts`、`platform`、`session`、`kind`（`correction`/`ok`/`rework`/`test_flip`/`tool_fail`）、`user`、`prev`、`files`、`cmd`、`tail` |
| `metrics.jsonl` | 每行一条 JSON 指标，含 `ts`、`session`、`platform`、`counts`（按 `kind` 计数） |
| `state.json` | 增量读取偏移（`offsets`）与近期会话状态（`sessions`，按活跃度最多保留 `20` 个） |
| `pending.jsonl` | 锁竞争时暂存的延迟采集队列，由当前持锁进程原子改名后补处理 |
| `lock` | PID 锁文件；持有者进程退出时自动接管残留锁（无法识别 PID 时按 `1800s` 判定） |
| `disabled` | 存在该标记文件时跳过对应项目的 `capture` |

### 4.3 Hook I/O 契约

- **Stop Hook stdin JSON**：
  - Claude：`transcript_path`、`cwd`、`session_id`
  - Antigravity：`transcriptPath`、`workspacePaths`（过滤非字符串/空白项后保留全部有效路径用于多根 Git 仓归属，仅将 Git 仓纳入候选；`cwd` 取过滤后首项，缺省回退 `cwd`）、`conversationId`
- **SessionStart Hook stdout**：
  - Claude：`{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<AI314_CONSTITUTION>...</AI314_CONSTITUTION>"}}`
  - Antigravity：固定输出 `{}`（后台静默运行 `auto-update` / `capture`）

## 5. 发布、验收与 Makefile 契约

- **`scripts/release.py`**：`python3 scripts/release.py <x.y.z> "<变更说明>" [--root .]`。严格校验新版本为 semver、大于当前版本且变更说明非空；校验失败不修改文件。
- **`tests/e2e/verify.sh`**：`tests/e2e/verify.sh <agy|tclaude|claude> <期望版本 x.y.z> [期望短语]`。在临时 git 仓库中实测目标 Agent 上下文中的 `VERSION=`、`SKILL=` 与可选短语。
- **`Makefile` 常用可覆写变量**：`PY`（`python3`）、`DIST`（`dist`）、`PLATFORMS`（`claude,antigravity`）、`CLAUDE_BIN`（`tclaude`）、`AGY_BIN`（`agy`）、`AGY_ENV`（空）、`NEW`、`NOTE`。

## 6. 环境变量清单

| 变量名 | 作用域 | 说明 |
| :-- | :-- | :-- |
| `AI314_HOME` | `ai314-lessons` / `auto-update` | 覆写全局数据与配置目录（默认 `~/.ai314`） |
| `AI314_HEADLESS` | `ai314-lessons` | 设为 `1` 时直接退出，防止无头子进程递归触发采集 |
| `AI314_LESSONS` | `ai314-lessons` | 覆盖 `config.toml` 中 `[lessons].mode` |
| `AI314_CONTRIBUTE` | `ai314-lessons` | 覆盖 `config.toml` 中 `[lessons].contribute`（`on`/`1`/`true`/`yes`） |
| `AI314_UPDATE_INTERVAL` | `auto-update` | 覆写远程检查间隔秒数（默认 `21600`，即 6 小时） |
| `AI314_AGY_BIN` | `auto-update` | 覆写 AGY CLI 可执行文件名（默认 `agy`） |
| `AI314_E2E_LOG` | `tests/e2e/verify.sh` | 覆写 e2e 输出日志目录（默认 `.ai314/e2e`） |
| `CLAUDE_PLUGIN_ROOT` | Claude Hook | Claude Code 注入的插件根目录路径 |
