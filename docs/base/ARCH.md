# AI314 仓库架构真相（`ARCH.md`）

## 模块图

```mermaid
flowchart LR
  C["content/\n(L0 + principles + 5 skills)"] --> M["packaging.model"]
  T["ai314.toml"] --> M
  M --> V["packaging.validate\n(结构/命名/密钥扫描)"]
  V --> B["packaging.builder\n(规则渲染 + 原则索引 + 自动发现平台)"]
  B --> CA["packaging/platforms/claude/adapter.py"]
  B --> AA["packaging/platforms/antigravity/adapter.py"]
  CA --> DC["packaging/dist/claude/"]
  AA --> DA["packaging/dist/antigravity/"]
  R["packaging.release"] --> T
```

## 分层红线与边界契约
- **全收敛于 `packaging/`**：统一入口 `python3 -m packaging {validate,build,release}`，仅使用 Python 3.11+ 标准库，不引入第三方依赖，无后台守护进程，无远程自动更新，无行数/Token 预算告警卡控。
- **双端差异隔离在 `packaging/platforms/<平台>/adapter.py`**：按子目录自动发现平台（忽略 `_`/`.` 开头目录）。
  - Claude：`SessionStart` Hook（`session-start` 动态展开 `${CLAUDE_PLUGIN_ROOT}` 注入宪法与原则路径）；仅对 `manual_only` 命令注入 `disable-model-invocation: true`；在 `packaging/dist/.claude-plugin/` 生成 `marketplace.json`。
  - Antigravity：`rules/AGENTS.md` 常驻规则（索引路径指向 `$HOME/.gemini/config/plugins/ai314/principles`）；不注入 `disable-model-invocation`；**零 hooks / 零 `hooks.json`**。
- **密钥扫描**：`packaging/validate.py` 扫描 `.md/.tpl/.html/.sh/.txt/.toml/.json/.yaml/.yml/.py/.js` 等文件，覆盖宪法、Skills 与 Principles。

## Feature Map
| 能力 | 入口 | 实现 | 已知边界 |
| :-- | :-- | :-- | :-- |
| 内容校验 | `make validate` | `packaging/validate.py` | 不做行数/Token 预算卡控 |
| 双端构建 | `make build` | `packaging/builder.py` + `packaging/platforms/*/adapter.py` | 自动发现平台，每次全量重建 `packaging/dist/<plat>/` |
| 版本发布 | `make release NEW=x.y.z NOTE=...` | `packaging/release.py` + `Makefile` | 要求工作区干净且 `make check` 全绿 |
