# AI314 v3

一套遵循 **Less Is More** 的 AI 软件工程插件，统一适配 **Claude Code（`tclaude`）** 与 **Google Antigravity（`agy`）**。

核心理念：**人只负责意图对齐与最终签字，Agent 负责拆解、执行、自动验收与原则沉淀。**

## 核心工作流

日常功能开发只需两个主入口，**`ship` 完成后会自动触发 `verify`**（无需手动调用）：

```text
/ai314:spec  ──▶  /ai314:ship  ──(自动)──▶  verify（实证报告 + 基线沉淀 + 本地提交）
```

| 层 | Skill | 触发方式 | 作用 |
| :-- | :-- | :-- | :-- |
| `workflows` | `spec` | 自动推导 / `/ai314:spec` | 意图对齐、旧仓调研、静态 HTML 原型对比与增量 `Test Plan`（琐碎小改不触发） |
| `commands` | `ship` | 仅显式 `/ai314:ship` | 路由定位、复杂度自检、执行、自动触发 `verify`、沉淀 `UserCases/` 与签字提交 |
| `workflows` | `verify` | 正常由 `ship` 自动调用 | 模式 A 实证门禁/E2E、模式 B 根因 Debug（含 Sibling Sweep）、模式 C 独立盲审 |
| `commands` | `init` | 仅显式 `/ai314:init` | 0→1 初始化新项目（`AGENTS.md`、`Makefile`、`docs/base/`） |
| `commands` | `docs-maintain` | 仅显式 `/ai314:docs-maintain` | 同步 `docs/base/` 真源，或 `promote` 晋升/代码下沉/淘汰（`prune`）原则 |

## 三层可扩展原则体系

1. **全局底线层**：`content/constitution/CONSTITUTION_L0.md`（常驻中文底线，第 0 节默认中文）。
2. **插件场景原则库**：`content/principles/*.md`（按需读取，构建器自动在规则末尾生成轻量索引表，零正文常驻）。
3. **项目原则与代码下沉层**：业务项目 `AGENTS.md` + `docs/base/CICD.md` + Lint/测试/CI。

新增跨项目场景原则：在 `content/principles/<scenario>.md` 添加带 `scenario`/`triggers` frontmatter 的文件，运行 `make check && make install` 即可生效，无需修改构建器或任何 Skill。

## 常用命令

```bash
make validate      # 结构、frontmatter 与密钥扫描校验
make test          # 运行 unittest 单测
make build         # 构建至 packaging/dist/（claude 与 antigravity）
make check         # validate + test + 双端 plugin validate
make install       # 安装到本机 tclaude 与 agy（自动重绑旧 marketplace 路径）
make eval-claude   # 显式运行 tclaude 行为级 Eval（E1~E4，支持 CASE=，不入 make check）
make eval-agy      # 显式运行 agy 行为级 Eval（E1~E4，支持 CASE= 与 AGY_ENV=）
make release NEW=x.y.z NOTE='变更说明'
```
