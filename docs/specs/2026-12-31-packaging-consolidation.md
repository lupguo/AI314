# 打包体系收敛至 `packaging/` 并移除远程更新 Spec

- **日期**：`2026-12-31`
- **级别**：`L`
- **状态**：`已实施`

## 1. Project Goal
将分散在 `build/`、`platforms/`、`scripts/`、`dist/` 的插件校验、构建、平台适配、版本发布与构建产物全部收敛进单一顶层目录 `packaging/`，同时彻底移除远程自动更新能力与废弃的 `backup/stacks/` 及可选 `[stacks]` 兼容代码，使仓库顶层极简、构建入口统一、双端产物零冗余。

## 2. Scope & Non-Goals
- **In Scope**：
  - 新建统一 Python 包 `packaging/`（含 `__init__.py`、`__main__.py`、`cli.py`、`model.py`、`validate.py`、`builder.py`、`release.py`、`platforms/`），构建产物统一输出至 `packaging/dist/`。
  - `packaging/builder.py` 支持按 `packaging/platforms/<plat>/adapter.py` 自动发现平台，移除 `DIST_GITIGNORE` 与 `copy_stacks()`。
  - 移除远程自动更新能力：删除 `platforms/_common/auto-update`、`tests/test_auto_update.py`、`.github/workflows/release.yml`；从 `session-start` 中移除 `auto-update` 调用；从 Antigravity 适配器中移除 `hooks/`、`hooks.json` 与 `.gitignore` 生成。
  - 彻底清理 `backup/stacks/` 与构建器内可选 `[stacks]` 兼容解析代码（`Stack`、`STACK_SECTIONS`、`_check_stacks()` 等）。
  - 同步更新 `Makefile`（含 `tclaude` 旧 marketplace 路径自动重绑）、`.gitignore`、`.github/workflows/ci.yml`（补 `tags: ["v*"]`）、`tests/` 及 `AGENTS.md`、`README.md`、`docs/base/`。
- **Non-Goals（明确不做）**：
  - 不修改 `content/` 下的规范正文、场景原则与 5 个 Skill 逻辑。
  - 不修改 `ai314.toml` 版本号（保持 `0.6.0`）。
  - 不修改历史记录 `CHANGELOG.md` 与历史设计文档 `docs/specs/2026-12-31-ai314-v3-design.md`。
  - 不引入第三方 Python 依赖，不新增后台守护进程。

## 3. Tech Stack & Constraints
- **必须使用**：Python 3.11+ 标准库、Bash、`Makefile`、Git（逐文件精准 `git add`）。
- **绝对禁止**：第三方包、`git add -A` / `git add .`、`--no-verify`、`git push`、硬编码密钥、弱化或跳过测试。
- **决策边界（Agent 可默认决策并写入 Decision Log）**：
  - `tests/` 沿用 `cd tests && PYTHONPATH=.. $(PY) -m unittest -q` 确保与现有 `from helpers import ...` 零风险兼容。
  - `packaging/builder.py` 按目录自动发现平台并排序（`("antigravity", "claude")`）。
  - `ci.yml` 增加 `tags: ["v*"]` 以承接原 `release.yml` 的 tag 校验职责（不再推送 `origin/dist`）。

## 4. Architecture & Impact

```mermaid
flowchart LR
  C["content/\n(L0 + principles + 5 skills)"] --> M["packaging.model"]
  T["ai314.toml"] --> M
  M --> V["packaging.validate\n(结构/命名/密钥扫描)"]
  V --> B["packaging.builder\n(渲染规则/原则索引/自动发现平台)"]
  B --> CA["packaging/platforms/claude/adapter.py"]
  B --> AA["packaging/platforms/antigravity/adapter.py"]
  CA --> DC["packaging/dist/claude/"]
  AA --> DA["packaging/dist/antigravity/"]
  R["packaging.release"] --> T
```

- **删除目录/文件**：`build/`、`platforms/`、`scripts/`、`dist/`、`backup/`、`tests/test_auto_update.py`、`.github/workflows/release.yml`。
- **统一入口**：`python3 -m packaging {validate,build,release}`，消除 `PYTHONPATH=build` 与 `sys.path.insert` hack。
- **平台差异最小化**：
  - Claude：`plugin.json`、`marketplace.json`、`rules/AGENTS.md`（`${CLAUDE_PLUGIN_ROOT}/principles`）、`hooks/session-start`（仅注入宪法，无 `auto-update`）、`hooks/hooks.json`（仅 `SessionStart`）、`disable-model-invocation: true`（仅 `manual_only` 命令）。
  - Antigravity：`plugin.json`、`rules/AGENTS.md`（`$HOME/.gemini/config/plugins/ai314/principles`）、`principles/`、`skills/`（零 `hooks/`、零 `hooks.json`、零 `.gitignore`）。

## 5. Must-not-break 路径
- `SM-01`：`make validate` 校验通过，输出 `5 个技能，4 条场景原则`。
- `SM-02`：`make test` 全量单元测试通过。
- `SM-03`：`make check` 通过（含双端官方 `plugin validate`）。
- `SM-04`：`make install && tests/e2e/verify.sh tclaude 0.6.0 && tests/e2e/verify.sh agy 0.6.0` 双端均通过，且 `tclaude` 正确隔离 `ship`、`agy` 见 `spec`/`ship`/`verify`。

## 6. Test Plan（增量验收用例，必须可执行）
> 仅记录本次新增/变更验收项；**`ship` 自动 `verify` 通过后再沉淀进 `docs/base/UserCases/`**。

| 验收项 | 命令 | 预期退出码 | 预期 stdout/状态片段 |
| :-- | :-- | :-- | :-- |
| 全量校验与构建门禁 | `make clean && make check` | `0` | `校验通过：5 个技能，4 条场景原则，版本 v0.6.0`、`OK`、`✅ check 通过 (v0.6.0)` |
| 本机双端重装与路径重绑 | `make install && tclaude plugin marketplace list && agy plugin list` | `0` | `tclaude` 中 `ai314` 指向 `packaging/dist`；`agy` 中 `ai314` 为 `5 skills, 1 rule`（无 `hook`） |
| 真实双端 E2E | `tests/e2e/verify.sh tclaude 0.6.0 && tests/e2e/verify.sh agy 0.6.0` | `0` | `✅ 底线版本 v0.6.0`、`✅ 第 0 节语言约束可见` |
| 旧引用残留审计 | `grep -rnE "(ai314build\|auto-update\|DIST_GITIGNORE\|scripts/release\|backup/stacks\|origin/dist\|~/.ai314)" --exclude-dir=.git --exclude-dir=__pycache__ --exclude-dir=dist --exclude=CHANGELOG.md --exclude=2026-12-31-ai314-v3-design.md --exclude=2026-12-31-packaging-consolidation.md .` | `1` | 无匹配输出 |

## 7. Feature Map（按需）
| 功能 | 触发路径 | 控制方式 | 已知陷阱 |
| :-- | :-- | :-- | :-- |
| 内容校验 | `make validate` / `python3 -m packaging validate` | `packaging/validate.py` | 零第三方依赖；不做行数/Token 预算卡控 |
| 双端构建 | `make build` / `python3 -m packaging build` | `packaging/builder.py` + `packaging/platforms/*/adapter.py` | 自动发现平台，全量重建 `packaging/dist/<plat>/` |
| 版本发布 | `make release NEW=x.y.z NOTE='...'` | `packaging/release.py` + `Makefile` | 要求工作区干净且 `make check` 全绿 |
| Claude marketplace 重绑 | `make install-claude` | `Makefile` | 若旧 marketplace 指向根目录 `dist/`，须先卸载并移除再重新 `add` `packaging/dist/` |

## 8. Principles（按需引用）
- 精简正交与先删后加（`AGENTS.md` / `CONSTITUTION_L0.md` 第 3 节）
- 零第三方依赖与 SSOT（`AGENTS.md`）
- 实证交付与测试诚实（`CONSTITUTION_L0.md` 第 4 节）

## 9. Decision Log（对齐与执行中追加）
| 决策 | 选择 | 放弃 | 依据/原则 | 失败根因（M 级执行回写，可选） |
| :-- | :-- | :-- | :-- | :-- |
| 远程更新能力 | 彻底移除（含 `auto-update`、AGY `hooks.json`、`release.yml`、`DIST_GITIGNORE`） | 保留远程 `origin/dist` 自动拉取 | 用户明确确认按推荐方案移除，AGY 端实现零 hook | — |
| 目录收敛方案 | 方案 A：全收敛至 `packaging/`（含 `packaging/dist/`） | 方案 B（`dist/` 留根）、方案 C（扁平 `plugins/`） | 顶层极简、避免 `build/` 被误删、边界正交 | — |
| 废弃项清理 | 合并 `scripts/release.py` 至 `packaging/release.py` 并删 `scripts/`；清理 `backup/stacks/` 与 `[stacks]` 兼容代码 | 保留顶层 `scripts/` 与可选 `[stacks]` 解析 | 用户明确确认；消除死代码与无用顶层目录 | — |
