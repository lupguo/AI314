# AI314 仓库架构真相（`ARCH.md`）

## 模块图

```mermaid
flowchart LR
  C["content/\n(L0 + principles + 5 skills)"] --> M["ai314build.model"]
  T["ai314.toml"] --> M
  M --> V["ai314build.validate\n(结构/命名/密钥扫描)"]
  V --> B["ai314build.build\n(规则渲染 + 原则索引)"]
  B --> CA["platforms/claude/adapter.py"]
  B --> AA["platforms/antigravity/adapter.py"]
  CA --> DC["dist/claude/"]
  AA --> DA["dist/antigravity/"]
```

## 分层红线与边界契约
- **构建器仅用 Python 3.11+ 标准库**，不引入第三方依赖，无后台守护进程，无行数/Token 预算告警卡控。
- **双端差异隔离在 `platforms/<平台>/adapter.py`**：
  - Claude：`SessionStart` Hook（`session-start` 动态展开 `${CLAUDE_PLUGIN_ROOT}` 注入宪法与原则路径）；仅对 `manual_only` 命令注入 `disable-model-invocation: true`；生成 `marketplace.json`。
  - Antigravity：`rules/AGENTS.md` 常驻规则（索引路径指向 `$HOME/.gemini/config/plugins/ai314/principles`）；`hooks.json` 仅保留 `SessionStart`（stdout 仅输出 `{}`）；不注入 `disable-model-invocation`。
- **老用户更新兼容**：`dist/.gitignore` 固定包含 `config.toml` 与 `data/`，保证 `platforms/_common/auto-update` 正常 `pull --ff-only`。
- **密钥扫描**：`validate.py` 扫描 `.md/.tpl/.html/.sh/.txt/.toml/.json/.yaml/.yml/.py/.js` 等文件，覆盖宪法、Skills、Principles 与可选 Stacks。
- **栈蓝图归档**：原 `content/stacks/` 已原样移至 `backup/stacks/`，构建器保留可选 `[stacks]` 兼容解析以备未来重新接入。

## Feature Map
| 能力 | 入口 | 实现 | 已知边界 |
| :-- | :-- | :-- | :-- |
| 内容校验 | `make validate` | `build/ai314build/validate.py` | 不做行数/Token 预算卡控 |
| 双端构建 | `make build` | `build/ai314build/build.py` + `platforms/*/adapter.py` | 每次全量重建 `dist/<plat>/` |
| 远程更新 | `SessionStart` Hook | `platforms/_common/auto-update` | 仅当 `~/.ai314` 为 `dist` 分支克隆时运行 |
| 版本发布 | `make release NEW=x.y.z NOTE=...` | `scripts/release.py` + `Makefile` | 要求工作区干净且 `make check` 全绿 |
