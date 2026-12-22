# AI314 多仓文档与经验闭环适配设计规格

日期：2026-12-22
状态：已实施

## 1. 背景、目标与非目标 / 反目标

### 1.1 背景

当工作区为多仓父目录（例如 `app/{proj1, proj2}`，`app/` 本身非 Git 仓库，子目录为独立 Git 仓）且 Agent 默认启动在 `app/` 时，存在两处根因问题：

1. **规范与技能层未锚定目标仓库根**：`content/constitution/CONSTITUTION_L0.md` 与各技能（`spec`、`docs`、`init`、`tasks`、`execute`、`review`、`worktree`、`retro`、`stats`）直接使用相对路径 `docs/ai314/...` 及裸 `git` 命令，导致文档/SPEC/Plan 落盘到非 Git 的 `app/docs/ai314/`，无法随子仓进行 Git 版本管理、增量探针与自动本地提交。
2. **经验闭环脚本层在多子仓下静默回退到父目录**：`platforms/_common/lessons/paths.py:project_root()` 在非 Git 父目录存在 ≥2 个 Git 子仓时回退返回 `cwd`（`app/`），导致 Stop Hook 将 `.ai314/{inbox,metrics}.jsonl` 写入 `app/.ai314/`；且 `platforms/_common/lessons/hookio.py` 对 Antigravity 多根 `workspacePaths` 仅取首项 `ws[0]`，造成采集数据与子仓 `docs/ai314/` 割裂。

### 1.2 目标

确立 **Repo-Rooted Docs（文档随 Git 仓库走）** 原则：

1. 所有 `docs/ai314/`（`base/`、`specs/`、`plans/`、`lessons.md`）、`.ai314/` 与 Git 操作统一锚定目标 Git 仓库根 `<repo_root>`。
2. 单仓场景（`cwd` 在 Git 仓内，或非 Git 父目录仅含 1 个 Git 子仓）保持 100% 无感自动解析，零额外打断；纯非 Git 目录（自身及直接非隐藏子目录均无 `.git`）继续回退自身兼容。
3. 多仓父目录与 Antigravity 多根工作区下，规范层与 `platforms/_common/lessons/` 运行时口径一致，彻底杜绝默认写入非 Git 父目录。

### 1.3 非目标 / 反目标

- **非目标**：
  - 不修改 `ai314.toml` 版本号（版本仅通过 `make release` 修改）；不手改 `dist/`；不引入第三方 Python 依赖（严格 Python 3.11+ 标准库）。
  - 不递归深搜多层子目录（仅扫描直接非隐藏子目录，避免把家目录或大型工作空间扫慢/误判）。
  - 不自动移动、合并或删除用户已存在的旧 `app/docs/ai314/` 或 `app/.ai314/`（仅检测并提示用户）。
- **反目标（做成了但算失败）**：
  - 在多仓父目录 `app/{proj1, proj2}` 下执行任何技能或 `ai314-lessons` 命令时，仍静默创建 `app/docs/ai314/` 或 `app/.ai314/`。
  - `capture` 在多仓会话中跨轮切换归属子仓，导致同一会话重复采集或丢信号。
  - L0 宪法（`CONSTITUTION_L0.md`）因本次改动大幅膨胀（新增应控制在 ≤3 行）。

## 2. 关键决策与默认项

### 2.1 已确认核心决策（方案 A）

1. **跨多仓需求归属**：
   - 单仓需求：AI 按用户提及或触及文件路径自动锁定目标子仓 `<repo_root>`；意图模糊时简短询问目标子仓。
   - 跨多仓需求：由用户指定一个**主变更 Git 仓库（`<primary_repo>`）**，SPEC 与 Plan 落盘到 `<primary_repo>/docs/ai314/{specs,plans}/` 并在正文列出受影响的关联仓库；各受影响子仓独立维护自身 `docs/ai314/base/` 并分别执行精准 `git commit`。
2. **规范层改造粒度**：
   - `content/constitution/CONSTITUTION_L0.md` §0 仅新增 1 条极简 `<repo_root>` 定位规则（增量 ≤3 行，保持 L0 极薄），§4 明确在目标 Git 仓库内提交（跨仓按子仓分别提交）。
   - 受影响的 9 个技能（`spec`、`docs`、`init`、`tasks`、`execute`、`review`、`worktree`、`retro`、`stats`）显式统一为 `<repo_root>` 与 `git -C <repo_root>` / `--project <repo_root>`。
3. **经验闭环脚本层多仓适配**：
   - Stop Hook `capture` 在多仓父目录或 Antigravity 多根 `workspacePaths` 下，延迟到后台子进程（`_detach()` 之后，不阻塞会话热路径）按 transcript 中已编辑文件路径（`Event.path`）归属目标 Git 子仓。
   - CLI 命令（`digest` / `clear` / `stats` / `distill`）遇到多仓父目录且未指定具体子仓时，输出明确告警与候选子仓列表并返回非零退出码 `1`（遵循 `docs/ai314/lessons.md` L-009）；`status` 列出所有检测到的子仓及各自 `inbox` 条数（非项目目录时也显式打印提示而非静默留空）。

### 2.2 默认决策（可调整）

  - **子仓扫描规则**：仅检查直接**非隐藏**子目录（跳过 `.` 开头目录，如 `.worktrees`、`.cache`），判据为 `(c / ".git").exists()`（同时兼容普通仓库 `.git/` 目录与 worktree/submodule `.git` 文件），对 `resolve()` 后的路径去重再按 `str(path)` 排序，避免 symlink 与原目录重复导致单仓误判为多仓。
- **`capture` 多仓归属规则**：从 transcript（`offset=0`）提取全部编辑文件路径匹配候选子仓：
  1. 命中 0 个子仓 → `paths.log()` 记录多仓无法归属告警并跳过（不创建 `app/.ai314/`，后续轮次一旦产生编辑可从 `offset=0` 完整补采）；
  2. 命中 1 个子仓 → 归属该子仓；
  3. 命中 ≥2 个子仓（跨仓编辑会话）→ 若其中已有子仓在 `.ai314/state.json` 中记录了当前 `session`（复用 `inbox.Project(c).state().get("sessions", {})`），固定沿用该子仓（`preferred` 粘性；已知限制：受 `MAX_SESSIONS = 20` 活跃淘汰上限约束，若长会话在原主仓被淘汰则退回按编辑次数重选并记录日志），否则按编辑次数最多者归属（平局取 `file_paths` 中最先出现的子仓）并记录跨仓日志。
- **编辑工具口径**：`capture` 仅使用现有编辑工具产生的 `Event.path`（Claude `CLAUDE_EDIT` / Antigravity `AGY_EDIT`）做归属，不把只读工具（`Read`/`read_file`）混入 `Event.path`，避免污染 `signals.py` 的 `rework` 计数逻辑。

### 2.3 待用户决策项（已确认全部采用默认推荐解）

1. **跨多仓会话中 `capture` 归属仓与 `<primary_repo>` 的一致性**：§2.1 由用户指定 `<primary_repo>` 落盘 SPEC/Plan，但后台 `capture` 无法得知 `<primary_repo>`，仅按编辑次数最多者（平局首次出现）归属，可能出现“SPEC 在 `repo-a`，信号进 `repo-b/.ai314/inbox.jsonl`”。已确认采用：接受为已知近似并仅记跨仓日志（保持 Hook 无感零配置）。
2. **Antigravity 多根 `workspacePaths` 混入纯非 Git 目录时的策略**：如 `["/ws/notes", "/ws/repo-a"]`。已确认采用：仅将 Git 仓纳入候选（唯一归属 `/ws/repo-a`，避免把 `.ai314/` 建进普通目录 `/ws/notes`）；全为非 Git 目录时再回退处理。
3. **`preferred` 粘性命中已禁用仓（`.ai314/disabled`）时的行为**：跨仓会话中若原主仓已禁用而本轮同时编辑了另一未禁用子仓。已确认采用：尊重 `preferred` 直接跳过本次采集（避免违背用户禁用意图并防止全量重采）。

## 3. 架构 / 接口 / CLI 影响与详细设计

### 3.1 `<repo_root>` 统一解析规则

| 序号 | 目录 / 工作区形态 | 解析结果 |
| :-- | :-- | :-- |
| 1 | `cwd` 为空或路径不存在 | `None`（跳过，沿用既有前置校验顺序） |
| 2 | `cwd` 在 Git 仓内（含子目录 / worktree / submodule） | `git -C <cwd> rev-parse --show-toplevel` |
| 3 | `cwd` 为 `HOME` 或其任意祖先目录 | `None`（跳过） |
| 4 | `cwd` 非 Git，直接非隐藏子目录中恰有 **1** 个含 `.git`（`resolve()` 去重后） | 该子仓根 |
| 5 | `cwd` 非 Git，直接非隐藏子目录中含 **≥2** 个 `.git`（`resolve()` 去重后；或 AGY `workspacePaths` 解析出 ≥2 个不同 Git 仓） | **多仓工作区**：返回候选子仓列表，`project_root` 为 `None`（不回退到 `cwd`） |
| 6 | `cwd` 非 Git 且直接非隐藏子目录无 `.git` | 回退 `cwd.resolve()`（纯非 Git 目录兼容） |

### 3.2 规范与技能层触及文件清单（`content/`）

单篇改动后均须控制在 ≤220 行（`validate.py` `MAX_LINES_WARN`）：

| 文件 | 改动范围 |
| :-- | :-- |
| `content/constitution/CONSTITUTION_L0.md` | §0 新增 `<repo_root>` 定位规则（≤3 行）；§4 明确在目标 Git 仓库提交，跨仓按受影响子仓分别提交 |
| `content/workflows/spec/SKILL.md` | §1 先锁定 `<repo_root>`（多仓模糊先确认，跨仓确认主仓）并用 `git -C <repo_root>` 跑增量探针；§4 草稿与 §5 SPEC 落盘路径以 `<repo_root>` 为基准，跨仓在正文注明关联仓库 |
| `content/commands/docs/SKILL.md` | 多仓未指定子仓时列清单请用户选择；模式 B 使用 `git -C <repo_root>`；旧目录检测同时提示父目录遗留的 `<workspace>/docs/ai314/`（不自动移动/删除） |
| `content/commands/init/SKILL.md` | 多仓父目录建新项目时先确认新子目录 `<repo_root>`，不在父目录根生成骨架或 `docs/ai314/` |
| `content/commands/tasks/SKILL.md` | Plan 路径相对 `<repo_root>`；跨仓计划增加 `Repos` 元信息、明确文件归属仓；收尾任务按受影响子仓分别评估 `docs/ai314/base/` 回写与精准 `git commit` |
| `content/commands/execute/SKILL.md` | Git 命令与终验面向 `<repo_root>`；跨仓按受影响子仓分别回写 `docs/ai314/base/` 与精准本地提交 |
| `content/commands/review/SKILL.md` | Diff 与文档基线面向 `<repo_root>`（`git -C <repo_root>`） |
| `content/commands/worktree/SKILL.md` | Worktree 操作面向 `<repo_root>`（`git -C <repo_root>`），在目标 Git 仓内建 `.worktrees/<slug>` |
| `content/commands/retro/SKILL.md` | 传 `--project <repo_root>`；多仓模糊时先调 `ai314-lessons status` 列出子仓并与用户确认目标仓 |
| `content/commands/stats/SKILL.md` | 多仓未指定子仓时优先执行 `status` 展示各子仓概览或询问目标子仓，指定后传 `--project <repo_root>` |

### 3.3 运行时脚本层接口与模块变更（`platforms/_common/lessons/`）

#### `platforms/_common/lessons/paths.py`
- 新增 `child_git_repos(d: Path) -> list[Path]`：扫描 `d` 下直接非隐藏子目录，按 `(c / ".git").exists()` 过滤，对 `resolve()` 后路径**去重**并按 `str(path)` 排序返回（遇 `OSError` 安全返回空列表）。
- 新增 `resolve_project(cwd: str, env=os.environ) -> tuple[Path | None, list[Path]]`：严格实现 §3.1 的 6 条规则；单仓/纯非 Git 返回 `(root, [])`，多仓返回 `(None, candidates)`，路径为空/不存在或家目录及其祖先返回 `(None, [])`。
- 保留 `project_root(cwd: str, env=os.environ) -> Path | None`：等价 `resolve_project(cwd, env)[0]`。**行为变更**：多子仓目录由原先返回 `cwd` 改为返回 `None`。
- 新增 `resolve_workspaces(workspaces: tuple[str, ...] | list[str], cwd: str, env=os.environ) -> tuple[Path | None, list[Path]]`：
  - 若 `workspaces` 非空，逐项判定是否为 Git 仓或含子 Git 仓的父目录（**仅将 Git 仓纳入候选**，不把纯非 Git 普通目录混入多仓候选，避免 `["/ws/notes", "/ws/repo-a"]` 误判为多仓或向 `/ws/notes` 建 `.ai314/`）；对合并后的 Git 仓 `resolve()` 去重并按 `str(path)` 排序：恰有 1 个返回 `(root, [])`，≥2 个返回 `(None, sorted_unique_candidates)`，0 个时按 `cwd` 走 `resolve_project(cwd, env)`（仍按待用户决策项 2 确认）。
  - 若 `workspaces` 为空，直接调用 `resolve_project(cwd, env)`。
- 新增 `match_repo(file_path: str, candidates: list[Path], base_dir: Path | None = None) -> Path | None`：相对路径且 `base_dir is None` 时返回 `None`；否则将 `file_path` 转为绝对路径并 `resolve()`，**使用 `Path.is_relative_to(repo)`**（禁止字符串前缀匹配，防 `/ws/app` 误命中 `/ws/app2/foo.py`）判定归属；嵌套时按 `len(repo.parts)` 取最深匹配。
- 新增 `infer_project_from_paths(file_paths: list[str], candidates: list[Path], base_dir: Path | None = None, preferred: set[Path] | None = None) -> Path | None`：
  - 统计各候选仓命中次数；0 命中返回 `None`；1 个仓命中直接返回。
  - ≥2 个仓命中时：若 `preferred` 与命中集合有交集，优先取交集（按命中次数降序、再按 `file_paths` 首次出现顺序）；否则按命中次数降序、首次出现顺序取唯一归属。

#### `platforms/_common/lessons/hookio.py`
- `HookInput` 新增可选字段 `workspaces: tuple[str, ...] = ()`（置于末尾，保持既有位置参数与调用向后兼容）。
- `parse("antigravity", raw)` 先过滤 `workspacePaths` 中的非字符串与空白项，保留全部有效项为 `tuple[str, ...]`；`cwd` 取过滤后首项（为空则回退 `d.get("cwd", "")`）。

#### `platforms/_common/lessons/cli.py`
- `capture()`：改用 `paths.resolve_workspaces(hi.workspaces, hi.cwd, env)`：
  - 命中唯一 `root`：保持既有快速路径（先检查 `proj.disabled()` 再 `_detach()`，随后 `_capture_work()`）。
  - 命中多仓 `candidates`（`root is None and candidates`）：先 `_detach()`（`foreground=False` 时），然后在统一的 `try ... except Exception` 与退出控制流中处理（`foreground=False` 时**所有退出路径——含 0 命中、禁用跳过与异常——统一走 `os._exit(0)`**，严禁 `return 0` 回到调用栈）：读取 transcript（`offset=0`）并提取 `e.path`；收集 `preferred`（复用 `inbox.Project(c).state().get("sessions", {})` 命中 `hi.session` 的候选仓）；调用 `paths.infer_project_from_paths(edit_paths, candidates, base_dir=Path(hi.cwd).resolve() if hi.cwd else None, preferred=preferred)`：
    - 返回 `None` → `paths.log(f"[capture] multi-repo ambiguous for session={hi.session} cwd={hi.cwd} candidates={len(candidates)}", env)` 后走统一退出（不创建任何父目录 `.ai314/`）。
    - 返回目标 `root` → 若涉及跨仓编辑写一条日志（若 `preferred` 已受 `MAX_SESSIONS = 20` 淘汰导致重选也在日志注明）；检查 `proj.disabled()`（禁用仓处理见待用户决策项 3），未禁用则执行 `_capture_work(proj, hi, platform, cfg, env)`。
  - 既无 `root` 也无 `candidates`：直接返回 `0`（与现有 `HOME`/无效目录一致）。
- `status()`：改用 `paths.resolve_project(cwd, env)`，全部输出到 **stdout**，并保留后续通用行（`backoff:`、`projects.json` 映射、`warning:`）：
  - 唯一 `root`：保持既有输出 `project: <root> (<id>)  inbox: <n>`。
  - 多仓 `candidates`：输出 `workspace (multi-repo): <cwd>`，逐行输出 `  - <repo> (<id>)  inbox: <n>`；若检测到 `<cwd>/.ai314/` 或 `<cwd>/docs/ai314/` 遗留目录，追加一行 `warning: legacy dir detected under multi-repo workspace: <path> (not auto-migrated)`。
  - 非项目目录：显式输出 `project: none (<cwd>)`（不再静默留空）。

#### `platforms/_common/lessons/commands.py`
- 抽出公共辅助 `_require_project(project: str, env) -> Path | None`，供 `_digest` / `_clear` / `_stats` / `_distill` 共用（与现有 `commands.py` 一致，全部 `print` 到 **stdout**）：
  - 调用 `paths.resolve_project(project, env)`。
  - 多仓时打印 `multi-repo workspace detected under <project>; specify --project <repo>:` 及逐行 `- <repo>` 候选清单，返回 `None`（调用方返回退出码 `1`）。
  - 非项目目录时打印 `not a project dir: <project>`，返回 `None`（调用方返回退出码 `1`）。

### 3.4 `docs/ai314/base/` 需回写的导图级段落（实施收尾同步）

- `docs/ai314/base/PRODUCT.md`：§3.1 原则 0 与原则 4 补充多仓 `<repo_root>` 定位口径。
- `docs/ai314/base/ARCH.md`：§5 经验闭环模块表更新 `paths.py`、`hookio.py`、`cli.py`、`commands.py` 的多仓解析与路由职责。
- `docs/ai314/base/API.md`：§3 `ai314-lessons` 补充多仓工作区 CLI 行为与退出码；§4.3 补充 Antigravity 多根 `workspacePaths` 处理说明。

## 4. 验收标准（DoD）

1. **单元测试覆盖（TDD 先红后绿）**：
   - `tests/test_lessons_paths.py`：
     - 更新多子仓用例：`project_root()` 返回 `None`，`resolve_project()` 返回 `(None, [a, b])`。
     - 新增：隐藏子目录（如 `.worktrees`）被忽略、`.git` 文件（worktree/submodule）被识别、symlink 与原目录去重、排序确定性、`resolve_workspaces()` 多根去重与混合非 Git 目录过滤、`match_repo()` 绝对/相对（含 `base_dir=None`）/前缀重叠（`/ws/app` vs `/ws/app2`）/嵌套路径、`infer_project_from_paths()`（0/1/多仓、preferred 粘性会话、平局按首次出现）。
   - `tests/test_lessons_core.py`：
     - 新增：`HookInput.workspaces` 解析（含空白/非字符串过滤）、多仓父目录 `capture` 归属正确子仓且不创建 `app/.ai314/`、纯问答无编辑跳过且写日志告警（含后台 `foreground=False` 正常退出不挂起）、跨仓编辑会话跨轮保持原主仓（preferred 粘性）不重复采集、Antigravity 多根 `workspacePaths` 归属。
   - `tests/test_lessons_digest.py` / `tests/test_lessons_stats.py`（及 `distill` 对应测试）：
     - 新增：多仓父目录执行 `digest` / `clear` / `stats` / `distill` 返回退出码 `1` 并向 stdout 输出候选子仓清单；执行 `status` 列出所有子仓及各自 `inbox` 计数、遗留 `.ai314/` 或 `docs/ai314/` 告警（非项目目录显式输出 `project: none`）。
2. **全量校验**：`make check` 全绿（`validate`、`unittest`、`build`、`verify-dist` 均通过，且所有 `SKILL.md` 无超 220 行告警）。
3. **规范与产物核对**：构建后执行以下命令核对 L0 行数及两端 9 个技能均包含 `<repo_root>` 约束：
   ```sh
   wc -l dist/claude/rules/AGENTS.md dist/antigravity/rules/AGENTS.md
   for p in dist/claude dist/antigravity; do
     for s in spec docs init tasks execute review worktree retro stats; do
       grep -q '<repo_root>' "$p/skills/$s/SKILL.md" || echo "MISSING: $p/$s"
     done
   done
   ```
   预期 L0 ≤ 35 行且无 `MISSING:` 输出。
