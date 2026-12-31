# AI314 v3

> 目标：构建一套低摩擦、高质量、可扩展、可沉淀的 AI 驱动软件工程流程。  
> 人只负责意图对齐与最终签字，Agent 负责拆解、执行、自证与原则沉淀。  
> 核心原则：**白猫黑猫，抓到老鼠就是好猫**。只要不越界、达成目标、符合基础原则即可。

一套遵循 **Less Is More** 的 AI 软件工程插件，统一适配 **Claude Code（`tclaude`）** 与 **Google Antigravity（`agy`）**。

## 设计目标

- **高质量**：通过可执行验收命令 + 证据链强制自证，而非人工逐行 Review。
- **低摩擦**：人只做方向选择和门禁确认，技术决策与执行交给 Agent。
- **可沉淀**：原则与决策通过证据驱动晋升，跨项目复用。
- **可扩展**：通用层走插件（AI314），项目层走 `agents.md` + `docs/base`。

适用场景：多项目并行开发、长期迭代、接手旧项目、小改动与大功能统一流程。

**核心理念**：人只负责意图对齐与最终签字，Agent 负责按垂直切片实现、分级自证验收与按需沉淀。

## 核心工作流

日常功能开发只需两个主入口；**`verify` 已解耦 `ship`，无论经由 `ship`、`/goal` 还是直接改码，收口前均按影响面触发分级验收**：

```text
/ai314:spec  ──▶  /ai314:ship（或直接实施 / /goal）  ──▶  verify（分级验收 + 基线沉淀 + 本地提交）
```

| 层 | Skill | 触发方式 | 作用 |
| :-- | :-- | :-- | :-- |
| `skills` | `spec` | 自动推导 / `/ai314:spec` | 意图对齐、旧仓调研、静态原型对比与高信噪比 Spec（禁写实现细节，琐碎小改不触发） |
| `skills` | `ship` | 仅显式 `/ai314:ship` | 路由定位、4 条垂直切片拆分、执行编排、触发 `verify`、沉淀 `docs/ucases/` 与签字提交 |
| `skills` | `verify` | 所有改码收口 / 独立排障 / 审查 | 公共基线知识、L1/L2/L3 分级验收、根因 Debug 与独立审查 |
| `skills` | `init` | 仅显式 `/ai314:init` | 0→1 初始化新项目（`AGENTS.md`、`Makefile`、`docs/base/`、`docs/ucases/`） |
| `skills` | `docs-maintain` | 仅显式 `/ai314:docs-maintain` | 同步 `docs/base/` 与 `docs/ucases/` 真源，或 `promote` 晋升/淘汰原则 |

## 三层可扩展原则体系

1. **全局底线层**：`content/constitution/CONSTITUTION_L0.md`（≤28 行中文直白底线，融入 Karpathy 四项准则，第 0 节默认中文）。
2. **插件场景原则技能库**：`content/principles/principle-<name>/SKILL.md`（对标 `pstack` 规范，统一构建进 `skills/` 并在常驻规则末尾生成轻量索引表，零正文常驻；Claude 端注入 `disable-model-invocation: true`）。
3. **项目原则与代码下沉层**：业务项目 `AGENTS.md` + `docs/base/CICD.md` + `docs/ucases/{smoke_uc.md, core_uc.md}` + Lint/测试/CI。

新增跨项目场景原则：在 `content/principles/principle-<name>/SKILL.md` 添加带标准 `name`/`description` frontmatter 的目录（源码禁写 `disable-model-invocation`），运行 `make check && make release-install NOTE='...'` 即可生效，无需修改构建器或任何核心 Skill。

## 常用命令

```bash
make validate                          # 结构、frontmatter、禁用字段与密钥扫描校验
make test                              # 运行 unittest 单测
make build                             # 构建至 packaging/dist/（claude 与 antigravity，各 12 skills）
make check                             # validate + test + 双端 plugin validate
make install                           # 安装到本机 tclaude 与 agy（自动重绑旧 marketplace 路径）
make eval-claude                       # 按 docs/ucases/core_uc.md 触发域运行 tclaude 行为级 Eval（支持 CASE=）
make eval-agy                          # 按 docs/ucases/core_uc.md 触发域运行 agy 行为级 Eval（支持 CASE= 与 AGY_ENV=）
make eval-ab AGENT=tclaude BASE=HEAD TAG=spec  # 改动前后 A/B 隔离对照评测（支持 BASE=bare、TAG=、RUNS=、JUDGE=1、MODEL=）
make release NOTE='变更说明'            # 默认递增小版本号（patch），亦支持 NEW=minor|major|x.y.z
make release-install NOTE='变更说明'    # 发版 + 复用 check 产物直接刷新本机 tclaude 与 agy 插件
```
