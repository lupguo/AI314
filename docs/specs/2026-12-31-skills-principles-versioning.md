# AI314 技能收敛、`principle-*` 原则技能规范与自动小版本发布闭环 Spec

- **日期**：`2026-12-31`
- **级别**：`L`
- **状态**：`已实施（已完成模式 C 盲审并修复全部 Critical/Important）`

## 1. Project Goal
消除“仓库连续更新但本机双端插件版本号长期停在 `v0.6.0`”的可观测性失真，同时将核心技能源码收敛至 `content/skills/`、将场景原则升级为对标 `pstack` 的 `content/principles/principle-<name>/SKILL.md` 标准技能目录形态，使构建器模型统一、双端产物正交且每次迭代收口默认递增小版本号并同步刷新 `tclaude` 与 `agy`。

## 2. Scope & Non-Goals
- **In Scope**：
  - `content/skills/`：将 `content/workflows/{spec,verify}/` 与 `content/commands/{ship,init,docs-maintain}/` 扁平迁入 `content/skills/`，删除空的 `content/workflows/` 与 `content/commands/`。
  - `content/principles/`：将 4 个平铺 `.md` 重构为 `principle-<name>/SKILL.md`（使用标准 `name` + `description` frontmatter，源码不写 `disable-model-invocation`，保持平台中立），保留 `README.md` 并更新治理说明。
  - `ai314.toml`：删除既有 `[principles]` 段与 `workflows`/`commands` 二分，配置 `id = "skills"`（`manual_only = ["ship", "init", "docs-maintain"]`）与 `id = "principles"`（`prefix = "principle-"`, `manual_only = true`, `index_in_rule = true`）；版本号在功能提交期间保持 `0.6.0`，最终经 `make release-install` 升级至 `0.6.1`。
  - `packaging/`：
    - `model.py` 移除平行 `Principle` dataclass、`Project.principles_dir` 与旧 `principles` 加载逻辑，统一由 `Layer` + `Skill` 表达：
      - `Layer.manual_only: bool | tuple[str, ...] = False`（省略默认 `False`；允许 `bool` 或无空串/无重复的纯字符串 `list`，转存 `tuple[str, ...]` 保持不可变；非法配置记录原始问题并交由 `validate.py` 报错）。
      - `Layer.index_in_rule: bool = False`。
      - `Skill` 增加 `index_in_rule: bool = False`、`has_disable_model_invocation: bool = False`；`Skill.manual_only` 按层判定（`layer.manual_only is True` 或 `skill_key in layer.manual_only`，`skill_key = name or dir_name`）。
      - `Project.principles` 派生返回 `[s for s in self.skills if s.index_in_rule]`；`Project.core_skills` 派生返回 `[s for s in self.skills if not s.index_in_rule]`。
    - `validate.py`：
      - 移除 `_check_principles`，统一走 `project.skills` 校验。
      - 检查 `not layer.skills_dir.is_dir()` 直接报 `error`（防止拼错路径零技能通过）。
      - 按层统一检查顶层条目（忽略 `.DS_Store`、`__pycache__` 及不区分大小写的 `README.md`）：其他顶层散落文件、非允许隐藏文件/目录、以及缺少 `SKILL.md` 的子目录一律报 `error`。
      - 校验 `layer.manual_only` 类型合法性（拒非 `bool`/非纯字符串 `list`/空白串/重复项；允许 `[]`），且名单中每项必须存在于当前层已加载技能名中。
      - 显式拦截源 `SKILL.md` frontmatter 中的 `disable-model-invocation` 字段（直接报 `error`，确保源码平台中立）。
      - 密钥扫描遍历 `project.rule_path` 及所有 `layer.skills_dir.rglob("*")` 中的文本文件（`TEXT_SUFFIXES` 不变），覆盖 `content/principles/README.md` 及各层全部文件。
    - `builder.py` 与双端适配器：
      - 移除 `copy_principles()`，不再生成 `principles/` 产物；更新双端适配器顶部 docstring。
      - `render_principles_index(project, skills_dir_hint)` 改为读取 `project.principles` 的 `s.name`（输出 `` `{s.name}/SKILL.md` ``）与 `s.description`。
      - 所有层（共 9 个技能）统一拷贝至 `dist/<plat>/skills/`；仅 Claude 适配器对 `manual_only=True` 的技能注入 `disable-model-invocation: true`。
    - `release.py`、`cli.py` 与 `Makefile`：
      - `release.py` 新增 `resolve_version(current, spec)` 支持 `patch` / `minor` / `major` 或严格递增的纯 `x.y.z`（拒绝 `v` 前缀）；`bump(..., dry_run=False) -> str` 返回解析后的目标 semver，`dry_run=True` 不写文件且不要求 `NOTE` 非空。
      - `cli.py`：
        - `validate` 输出：`校验通过：{len(project.core_skills)} 个核心技能，{len(project.principles)} 条场景原则技能（共 {len(project.skills)} 个技能），版本 v{project.version}`
        - `build` 输出：`构建完成：v{project.version} → {out} ({', '.join(plats)})，{len(project.core_skills)} 个核心技能，{len(project.principles)} 条场景原则技能`
        - `release` 支持 `--dry-run`（仅打印纯 semver 如 `0.6.1`，允许空 `note`）；正常模式打印 `已更新到 v{new_ver}`。
      - `Makefile`：
        - 新增 `NEW ?= patch` 默认值，`.PHONY` 新增 `release-install`，更新 `help` 文案。
        - `release` 通过 target-specific export（`AI314_RELEASE_NOTE`）安全传递 `NOTE`（避免 shell 展开），先校验 `NOTE` 非空与工作区干净，再经 `$(BUILD) release "$(NEW)" "" --dry-run` 解析 `TARGET_VER`，校验 `refs/tags/v$$TARGET_VER` 不存在，写文件并跑 `make check`（失败则回滚），最后 commit `chore(release): v$$TARGET_VER`、tag `v$$TARGET_VER` 并打印 `已发布 v$$TARGET_VER`。
        - `release-install` 依赖 `release` 并通过子进程 `$(MAKE) --no-print-directory install` 安装（避开 `:=` 缓存旧 `$(VERSION)`）；若 `install` 失败提示“release commit/tag 已完成，请单独重跑 `make install`”。（注：`install-claude`/`install-agy` 保留独立依赖 `validate test build`，发版时会重复执行校验，可接受且保单目标自洽。）
  - 同步 `tests/`（单测、`verify.sh`、`eval_behavior.sh`）以及 `AGENTS.md`、`README.md`、`docs/base/{ARCH,CICD}.md` 与（实施验证通过后）`docs/base/UserCases/smoke.md`。
- **Non-Goals（明确不做）**：
  - 不使用 Git `post-commit` hook 自动改版本或重装插件（避免破坏 amend/rebase 与 CI）。
  - 不在 `make install` 中自动递增版本号（避免调试期版本号空转）。
  - 不在源码 `SKILL.md` 中硬编码 `disable-model-invocation: true`（由 Claude 适配器按 `manual_only` 注入，Antigravity 端保持不注入）。
  - 不修改 `CONSTITUTION_L0.md` 正文原则语义，不改变 4 条场景原则的正文红线与检查条目。
  - 不引入第三方 Python 依赖，不新增后台守护进程，不修改历史 `CHANGELOG.md` 既有条目与历史 spec。

## 3. Tech Stack & Constraints
- **必须使用**：Python 3.11+ 标准库、Bash、`Makefile`、Git（逐文件 `git add`）。
- **绝对禁止**：第三方包、`git add -A` / `git add .`、`--no-verify`、`git push`、硬编码密钥、弱化或跳过测试、在 Spec 阶段提前修改 `docs/base/UserCases/`。
- **决策边界（Agent 可默认决策并写入 Decision Log）**：
  - `manual_only` 解析时先显式判定 `bool`，再判定元素全为非空无重复 `str` 的 `list`，避免旧代码 `bool(raw)` 将非空 `list`/`str` 静默强转为 `True`。
  - `Makefile` `release-install` 必须通过子进程 `$(MAKE) --no-print-directory install` 调用，确保重读更新后的 `ai314.toml` 版本号。
  - `verify.sh` 中对 `agy` 校验 `spec`/`ship`/`verify` 及全部 4 条 `principle-*` 技能名均可见；对 `tclaude` 校验 `spec`/`verify` 可见且 `ship`/`init`/`docs-maintain` 与 `principle-` 均不可见。

## 4. Architecture & Impact

### 目录收敛对比
```text
content/
  constitution/
    CONSTITUTION_L0.md
  skills/
    spec/{SKILL.md, template.md}
    verify/SKILL.md
    ship/{SKILL.md, board.md}
    init/SKILL.md
    docs-maintain/SKILL.md
  principles/
    README.md
    principle-backend-api/SKILL.md
    principle-frontend-ui/SKILL.md
    principle-security/SKILL.md
    principle-testing-ucase/SKILL.md
```

### 构建数据流
```mermaid
flowchart LR
  C["content/\n(L0 + 5 skills + 4 principle-* skills)"] --> M["packaging.model\n(统一 Layer/Skill)"]
  T["ai314.toml"] --> M
  M --> V["packaging.validate\n(结构/命名/manual_only/禁用字段/密钥扫描)"]
  V --> B["packaging.builder\n(规则渲染 + principle-* 索引 + copy_skills)"]
  B --> CA["packaging/platforms/claude/adapter.py\n(manual_only 注入 disable-model-invocation)"]
  B --> AA["packaging/platforms/antigravity/adapter.py\n(零 hooks, 不注入 disable-model-invocation)"]
  CA --> DC["packaging/dist/claude/skills/ (9 skills)"]
  AA --> DA["packaging/dist/antigravity/skills/ (9 skills)"]
  R["packaging.release\n(patch|minor|major|x.y.z + --dry-run)"] --> T
```

### 双端产物与隔离矩阵
| 技能 / 层 | `manual_only` | `index_in_rule` | Claude (`dist/claude/skills/`) | Antigravity (`dist/antigravity/skills/`) |
| :-- | :-- | :-- | :-- | :-- |
| `spec`, `verify` | `false` | `false` | 自动触发可见（无 `disable-model-invocation`） | 自动触发可见 |
| `ship`, `init`, `docs-maintain` | `true`（名单） | `false` | 注入 `disable-model-invocation: true`（仅显式） | 原生可见（靠 description 防误触） |
| `principle-*`（4 条） | `true`（整层） | `true` | 注入 `disable-model-invocation: true` + `rules/AGENTS.md` 索引指向 `${CLAUDE_PLUGIN_ROOT}/skills/principle-<name>/SKILL.md` | 原生可见（约 ~200 tokens）+ `rules/AGENTS.md` 索引指向 `$HOME/.gemini/config/plugins/ai314/skills/principle-<name>/SKILL.md` |

## 5. Must-not-break 路径
- `SM-01`：`make validate` 校验通过（核心技能与场景原则技能数量及版本精确匹配，无密钥泄漏）。
- `SM-02`：`make test` 全量单元测试退出码 `0`、`OK`。
- `SM-03`：`make check` 通过（含双端 `tclaude plugin validate` 与 `agy plugin validate --strict`）。
- `SM-04`：本机双端插件安装与真实会话可见性（`v0.6.1` 生效、第 0 节语言约束可见、`tclaude` 正确隔离 `ship`/`init`/`docs-maintain` 与 `principle-*`、`agy` 见 `spec`/`ship`/`verify` 及全部 4 条 `principle-*` 且零 hook）。
- `SM-05`：`make eval-claude` 与 `make eval-agy` 双端 `E1`~`E4` 全 `PASS`（含 E4 命中 `principle-backend-api/SKILL.md` 独有条款）。

## 6. Test Plan（增量验收用例，必须可执行）
> 仅记录本次新增/变更验收项；**`ship` 自动 `verify` 通过后再沉淀进 `docs/base/UserCases/`**。
> `make release-install` 前置条件：功能改动已全部提交且工作区干净（`git status -s` 为空）。

| 验收项 | 命令 | 预期退出码 | 预期 stdout/状态片段 |
| :-- | :-- | :-- | :-- |
| 旧目录清理与散落文件审计 | `test ! -e content/workflows && test ! -e content/commands && test -z "$(find content/principles -maxdepth 1 -type f -name '*.md' ! -iname 'README.md')"` | `0` | 无输出 |
| 旧引用残留审计 | `grep -rnE "content/(workflows|commands)|principles/(<scenario>|backend-api|frontend-ui|security|testing-ucase)\.md" --exclude-dir=.git --exclude-dir=__pycache__ --exclude-dir=dist --exclude=CHANGELOG.md --exclude=2026-12-31-ai314-v3-design.md --exclude=2026-12-31-ai314-v35-harness-eval.md --exclude=2026-12-31-packaging-consolidation.md --exclude=2026-12-31-skills-principles-versioning.md --exclude=test_build.py .` | `1` | 无匹配输出 |
| 预发版全量校验与构建门禁（含新增单测） | `make clean && make check` | `0` | `校验通过：5 个核心技能，4 条场景原则技能（共 9 个技能），版本 v0.6.0`、`OK`、`✅ check 通过 (v0.6.0)`（单测覆盖 `principle-` 前缀、散落文件、缺 `SKILL.md`、非法 `manual_only`、源码禁 `disable-model-invocation`、`README.md` 密钥扫描、`patch`/`minor`/`major`/`--dry-run`、空 `NOTE`） |
| 发版并同步安装本机双端（前置工作区干净） | `make release-install NOTE='收敛 content/skills、升级 principle-* 场景原则技能规范并支持默认 patch 递增与一键安装'` | `0` | `已更新到 v0.6.1`、`已发布 v0.6.1`、`✅ tclaude 已安装 ai314 v0.6.1`、`✅ agy 已安装 ai314 v0.6.1` |
| 本机插件版本与组件核验（依赖本机 CLI 输出格式） | `agy plugin list && tclaude plugin list` | `0` | 均含 `ai314` 与 `0.6.1`（当前本机 CLI 预期含 `9 skills, 1 rule` 与 `Version: 0.6.1`） |
| 双端真实会话 E2E | `tests/e2e/verify.sh agy 0.6.1 && tests/e2e/verify.sh tclaude 0.6.1` | `0` | 双端均含 `✅ 底线版本 v0.6.1`、`✅ 第 0 节语言约束可见`；`agy` 见 `spec`/`ship`/`verify` 及全部 4 条 `principle-*`；`tclaude` 见 `spec`/`verify` 且隔离 `ship`/`init`/`docs-maintain`/`principle-` |
| 双端行为级 Eval（含 E4） | `make eval-claude && make eval-agy` | `0` | 双端均输出 `总计: 4 PASS, 0 FAIL` |

## 7. Feature Map（按需）
| 功能 | 触发路径 | 控制方式 | 已知陷阱 |
| :-- | :-- | :-- | :-- |
| 内容校验 | `make validate` / `python3 -m packaging validate` | `packaging/validate.py` | 层缺失、散落 `.md`、缺 `SKILL.md` 子目录、非法 `manual_only`、源码 `disable-model-invocation` 均直接报错；密钥扫描覆盖 `README.md` |
| 双端构建 | `make build` / `python3 -m packaging build` | `packaging/builder.py` + `packaging/platforms/*/adapter.py` | 源码禁止写 `disable-model-invocation`，仅 Claude 适配器按 `manual_only` 注入 |
| 自动小版本发版与安装 | `make release NOTE='...' [NEW=patch\|minor\|major\|x.y.z]`、`make release-install NOTE='...'` | `packaging/release.py` + `Makefile` | `release-install` 必须子 `$(MAKE)` 调用 `install`，避免 `:=` 缓存旧 `$(VERSION)`；`release` 先 `--dry-run` 解析 `TARGET_VER` 再查重/提交/打 tag |

## 8. Principles（按需）
- **SSOT 与零第三方依赖**（`AGENTS.md`）：仅改 `content/` 正文与 `packaging/` 标准库代码，不手改 `packaging/dist/`。
- **精简正交与先删后加**（`CONSTITUTION_L0.md` 第 3 节）：消除平行 `Principle` 模型与 `workflows`/`commands` 二分目录，统一为 `Layer` + `Skill`。
- **边界纪律与测试诚实**（`CONSTITUTION_L0.md` 第 1、4 节）：严格校验 `manual_only` 类型/名单、目录结构与源码禁字段，修复假绿审计命令，全部验收在最终改动后真实运行取得。

## 9. Decision Log（对齐与执行中追加）
| 决策 | 选择 | 放弃 | 依据/原则 | 失败根因（M 级执行回写，可选） |
| :-- | :-- | :-- | :-- | :-- |
| 1. 版本递增与同步机制 | **1A**：`release` 支持默认 `patch`（及 `minor`/`major`/显式 `x.y.z`）+ `--dry-run`，新增 `make release-install`，写入 `AGENTS.md` 收口门禁 | 1B（`make install` 自动递增）或 Git `post-commit` hook | 避免调试期空转及破坏 amend/rebase/CI，同时根治 `tclaude plugin update` 同版本缓存问题 | — |
| 2. `principle-*` 产物形态 | **2A**：统一打进 `dist/<plat>/skills/principle-*/SKILL.md`（Claude 注入 `disable-model-invocation: true`，双端均保留 `rules/AGENTS.md` 索引表兜底） | 2B（产物仍留 `dist/<plat>/principles/`） | 复用统一 `Layer`/`Skill` 模型，支持 `/ai314:principle-*` 显式调用与 `npx skills` 生态兼容 | — |
| 3. `content/` 目录收敛 | **3A**：顶层三分 `content/{constitution, skills, principles}/`，消除 `workflows`/`commands` 二分 | 3B（删除 `content/principles/`）或 3C（多套一层壳） | 职责清晰且保留 `content/principles/README.md` 治理边界 | — |
| 4. 本次目标版本号 | `0.6.1` | `0.7.0` | 用户明确拍板选用 `0.6.1` | — |
| 5. 模式 C 盲审修订 | 修复 `grep -rnE` 转义、定义 `release --dry-run` 回填 `TARGET_VER` 与 `NOTE` 安全导出、拆分 `Makefile` `$(MAKE)` 独立行避免跨行丢失与 `-n` 误执行、补齐 `layer.skills_dir.rglob("*")` 大小写不敏感密钥扫描、`validate` 禁源码 `disable-model-invocation`、锁死重名检测断言、细化 `manual_only` 与 `verify.sh` 断言 | 忽略审查项 | 消除假绿门禁、误提交隐患与安全盲区 | — |
