# AI314 仓库开发约定

本文件约束的是 **AI314 仓库自身** 的开发，不是分发给业务项目的工程底线（底线在 `content/constitution/CONSTITUTION_L0.md`）。

- 规范内容只改 `content/`；平台差异只写在 `platforms/<平台>/adapter.py`；`dist/` 是产物，禁止手改。
- 构建器只用 Python 标准库（3.11+），不引入第三方依赖。
- 内容结构：`content/constitution/CONSTITUTION_L0.md` 为极薄常驻底线（不渲染技能索引表）；`content/workflows/` 放可自动推导工作流；`content/commands/` 放纯显式命令（Claude 产物自动注入 `disable-model-invocation: true`）；`content/stacks/<name>/BLUEPRINT.md` 放可扩展栈蓝图（仅打包进 `init` 技能，不暴露为独立顶层技能）。
- 技能 frontmatter `name` 必须等于目录名（kebab-case ≤64）；栈蓝图必须为 `BLUEPRINT.md` 且含 `## 1.`~`## 4.` 四章。
- 版本号只在 `ai314.toml`，通过 `make release NEW=x.y.z NOTE=...` 修改。
- 提交前必须 `make check` 全绿；改构建器/适配器/脚本先写失败测试（`tests/`）。
- 提交信息使用 Conventional Commits。
