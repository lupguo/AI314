# AI314 仓库架构真相（`ARCH.md`）

## 模块图

```mermaid
flowchart LR
  C["content/\n(L0 + 5 skills + 7 principle-* skills)"] --> M["packaging.model\n(统一 Layer/Skill)"]
  T["ai314.toml"] --> M
  M --> V["packaging.validate\n(结构/命名/manual_only/禁用字段/密钥扫描)"]
  V --> B["packaging.builder\n(规则渲染 + principle-* 索引 + copy_skills)"]
  B --> CA["packaging/platforms/claude/adapter.py"]
  B --> AA["packaging/platforms/antigravity/adapter.py"]
  CA --> DC["packaging/dist/claude/skills/ (12 skills)"]
  AA --> DA["packaging/dist/antigravity/skills/ (12 skills)"]
  R["packaging.release\n(patch|minor|major|x.y.z + --dry-run)"] --> T
```

## 分层红线与边界契约
- **全收敛于 `packaging/`**：统一入口 `python3 -m packaging {validate,build,release}`，仅使用 Python 3.11+ 标准库，不引入第三方依赖，无后台守护进程，无远程自动更新，无行数/Token 预算告警卡控。
- **统一 `Layer` + `Skill` 模型**：`ai314.toml` 定义 `skills` 层（5 个核心技能，`manual_only = ["ship", "init", "docs-maintain"]`）与 `principles` 层（7 个 `principle-*` 技能，`prefix = "principle-"`，`manual_only = true`，`index_in_rule = true`）。
- **双端差异隔离在 `packaging/platforms/<平台>/adapter.py`**：按子目录自动发现平台（忽略 `_`/`.` 开头目录）。源码 `SKILL.md` 禁止手写 `disable-model-invocation`。
  - Claude：`SessionStart` Hook（`session-start` 动态展开 `${CLAUDE_PLUGIN_ROOT}` 注入宪法与 `${CLAUDE_PLUGIN_ROOT}/skills` 索引路径）；对 `manual_only` 技能注入 `disable-model-invocation: true`；在 `packaging/dist/.claude-plugin/` 生成 `marketplace.json`。
  - Antigravity：`rules/AGENTS.md` 常驻规则（索引路径指向 `$HOME/.gemini/config/plugins/ai314/skills`）；不注入 `disable-model-invocation`；**零 hooks / 零 `hooks.json`**。
- **结构与密钥校验**：`packaging/validate.py` 强制 `<name>/SKILL.md` 独立目录（忽略 `.DS_Store`、`__pycache__` 与顶层 `README.md`），校验 `manual_only` 类型与名单存在性，并遍历 `layer.skills_dir.rglob("*")` 扫描密钥（覆盖 `README.md` 与所有层文本文件）。

## Feature Map
| 能力 | 入口 | 实现 | 已知边界 |
| :-- | :-- | :-- | :-- |
| 内容校验 | `make validate` | `packaging/validate.py` | 拦散落文件、缺 `SKILL.md`、非法 `manual_only` 与源码 `disable-model-invocation` |
| 双端构建 | `make build` | `packaging/builder.py` + `packaging/platforms/*/adapter.py` | 自动发现平台，全量重建 `packaging/dist/<plat>/`，各输出 `skills/`（12 skills） |
| 版本发布与安装 | `make release NOTE='...' [NEW=...]` / `make release-install NOTE='...'` | `packaging/release.py` + `Makefile` | 默认 `patch` 递增；`release-install` 经子 make 调用 `install` 避开 `:=` 旧版本号缓存 |
