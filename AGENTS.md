# AI314 仓库开发约定

本文件约束的是 **AI314 仓库自身** 的开发，不是分发给业务项目的全局工程原则（全局原则在 `content/constitution/CONSTITUTION_L0.md`）。

- **SSOT**：规范正文只改 `content/`；校验、构建、平台适配与发布逻辑统一收敛在 `packaging/`（平台差异只写在 `packaging/platforms/<平台>/adapter.py`）；`packaging/dist/` 是构建产物，禁止手改。
- **零第三方依赖**：`packaging/` 仅使用 Python 3.11+ 标准库，不引入第三方包，不新增后台守护进程或远程自动更新逻辑。
- **内容分层**：
  - `content/constitution/CONSTITUTION_L0.md`：极薄中文常驻底线（`## 0. 语言约束（最高优先级）` 置顶，严禁硬编码项目命令如 `make dev`）。
  - `content/skills/`：5 个核心技能（`spec`、`verify`、`ship`、`init`、`docs-maintain`）；在 `ai314.toml` 中通过 `manual_only = ["ship", "init", "docs-maintain"]` 标记纯显式命令（Claude 自动注入 `disable-model-invocation: true`）。
  - `content/principles/`：跨项目按需加载的场景原则技能库（`principle-<name>/SKILL.md`，对标 `pstack` 规范，`README.md` 被构建器忽略；整层设 `manual_only = true`、`index_in_rule = true`，新增目录自动纳入 `skills/` 与规则索引）。
- **命名与安全**：技能与原则均满足 `name == 目录名`；原则必须以 `principle-` 开头；源码 `SKILL.md` 严禁手写 `disable-model-invocation`；禁止任何硬编码密钥。
- **版本、插件同步与提交**：版本号只在 `ai314.toml`；提交功能改动前必须 `make check` 全绿，使用 Conventional Commits 逐文件 `git add`（禁 `-A`/`.` 与 `push`）。**每次 AI314 仓库更新并提交完成后，必须执行 `make release-install NOTE='...'`**（默认递增小版本号 `patch`，跑全量门禁、提交 + tag 并同步安装刷新本机 `tclaude` 与 `agy` 插件）。
- 软件目标：构建一套低摩擦、高质量、可扩展、可沉淀的 AI 驱动软件工程流程。人只负责意图对齐与最终签字，Agent 负责拆解、执行、自证与原则沉淀。
