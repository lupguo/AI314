# AI314 仓库开发约定

本文件约束的是 **AI314 仓库自身** 的开发，不是分发给业务项目的全局工程原则（全局原则在 `content/constitution/CONSTITUTION_L0.md`）。

- **SSOT**：规范正文只改 `content/`；平台差异只写在 `platforms/<平台>/adapter.py`；构建逻辑在 `build/ai314build/`；`dist/` 是构建产物，禁止手改。
- **零第三方依赖**：构建器与脚本仅使用 Python 3.11+ 标准库，不引入第三方包，不新增后台守护进程。
- **内容分层**：
  - `content/constitution/CONSTITUTION_L0.md`：极薄中文常驻底线（`## 0. 语言约束（最高优先级）` 置顶，严禁硬编码项目命令如 `make dev`）。
  - `content/principles/*.md`：跨项目按需加载的场景原则库（`README.md` 被构建器忽略；新增文件自动生成索引，无需改构建器或 Skill）。
  - `content/workflows/`：可推导工作流（`spec`、`verify`）；`content/commands/`：纯显式命令（`ship`、`init`、`docs-maintain`，Claude 自动注入 `disable-model-invocation: true`）。
  - `backup/stacks/`：归档的旧栈蓝图，当前不参与构建。
- **命名与安全**：技能 `name == 目录名`；场景原则 `scenario == 文件名（不含 .md）`；禁止任何硬编码密钥；`dist/.gitignore` 须保留 `config.toml` 与 `data/`。
- **版本与提交**：版本号只在 `ai314.toml`，统一经 `make release NEW=x.y.z NOTE='...'` 修改；提交前必须 `make check` 全绿；使用 Conventional Commits，逐文件 `git add`（禁 `-A`/`.` 与 `push`）。
