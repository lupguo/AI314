# AI314

AI314 = AI31415926…：一套遵循 **Less Is More** 原则的 AI 工程实践插件，面向 Claude Code（含 tclaude）与 Google Antigravity（agy）。

核心理念：**插件侧极薄，项目侧收敛。** 插件只提供极短常驻底线、2 个可自动推导工作流、8 个纯显式命令与可扩展栈蓝图；每个业务项目的架构、产品、接口、UI 与踩坑经验统一落盘在项目自己的 `docs/ai314/` 中，不再靠全局重提示词反复猜。

## 插件架构（v2）

| 层次 | 目录 | 触发方式 | 内容 |
| :-- | :-- | :-- | :-- |
| L0 常驻底线 | `content/constitution/CONSTITUTION_L0.md` | 每次会话常驻（无自动技能索引表） | 6 条核心原则：项目真相优先、Think Before Coding、Simplicity First、Surgical Changes & Root-Cause Fix、DoD、安全底线 |
| 工作流（可自动推导） | `content/workflows/` | 按意图自动触发或 `/ai314:<name>` | `spec`（需求对齐→SPEC，融合 brainstorming / grill-me）、`debug`（根因排查→回归修复） |
| 显式命令 | `content/commands/` | 仅显式调用（Claude 注入 `disable-model-invocation: true`） | `init`、`docs`、`tasks`、`execute`、`review`、`worktree`、`retro`、`stats` |
| 栈蓝图库 | `content/stacks/<name>/` | 仅打包进 `skills/init/stacks/`，日常不可见 | `go-microservice`、`web-admin`、`ios-app`、`macos-menubar`、`crawler-script` |

扩展新项目技术栈只需新增 `content/stacks/<name>/BLUEPRINT.md`（含 `## 1.`~`## 4.` 四章）与可选模板文件，构建器自动发现并打包进 `/ai314:init`，零代码改动。

## 命令速查

- `/ai314:init`：0→1 新项目起手，选择栈蓝图生成骨架、安全 `.gitignore` 与初始 `docs/ai314/base/`。
- `/ai314:docs`：全量提炼存量项目导航导图（`PRODUCT` / `ARCH` / 可选 `API` / 可选 `UI`）或按 `docs/ai314/base/` 上次提交基线增量校准漂移（防文档爆炸）。
- `/ai314:spec`：需求对齐（事实/决策分离、导图+Git 增量探针、Tradeoff 默认最优解、复杂 UI 出原型草稿）→ 高复杂度 SPEC 确认前单轮无上下文盲审。
- `/ai314:tasks`：基于分治思想把 SPEC 拆解为含并行波次（Wave）、接口契约与 DoD 命令的任务计划。
- `/ai314:execute`：按任务规模选择当前会话或按波次派发 subagent 执行，完成 SPEC 终验、自动决策是否按导图原则增量更新 `docs/ai314/base/`，并在终验绿灯后自动完成本地 git commit。
- `/ai314:review`：对照 L0、`docs/ai314/base/` 与关联 SPEC 审查改动/Diff/PR，或对 SPEC/RFC/技术方案/复杂 Prompt 做无上下文 Builder Check 盲审。
- `/ai314:worktree`：启动隔离开发 worktree（start）或在 DoD 绿灯后收口清理（close）。
- `/ai314:retro`：基于近期会话捕获的纠偏与高频 OK 信号，在强模型会话中复盘并沉淀 `lessons.md`（方案 A）。
- `/ai314:stats`：只读查看当前项目效果统计（可选 `N` / `--days N`、`--json`），或 `/ai314:stats status` 查看采集配置与运行状态。

## 项目侧统一目录

```text
docs/ai314/
├── base/        # PRODUCT.md（必选）、ARCH.md（必选）、API.md（可选）、UI.md（可选）
├── specs/       # 特性级 SPEC：YYYY-MM-DD-<slug>.md
├── plans/       # 任务拆解计划：YYYY-MM-DD-<slug>.md
└── lessons.md   # 本项目避坑经验 + 可默认放行的决策（减少人工干预）
```

## 经验采集与复盘（方案 A）

默认 `lessons.mode = "capture-only"`：Stop hook 以 0-token 静默方式将纠偏、返工、测试翻转、连续失败与直接 OK 信号记录到项目 `.ai314/inbox.jsonl`（自带 gitignore）。无需配置外部 LLM API Key，按需运行 `/ai314:retro` 即可在当前强模型会话完成复盘、确认落盘并清理 inbox；会话内查看统计与运行状态可直接运行 `/ai314:stats` 或 `/ai314:stats status`。

常用排障命令：

```sh
<插件目录>/hooks/ai314-lessons status
<插件目录>/hooks/ai314-lessons digest --project <项目根> [--json]
<插件目录>/hooks/ai314-lessons clear --project <项目根> [--count N]
<插件目录>/hooks/ai314-lessons stats --project <项目根> [--days 14] [--json]
```

## 仓库结构

```text
ai314.toml        # 插件元数据、版本（唯一来源）、[stacks] 与 [[layers]] 定义
content/          # ① 规范内容（L0 / workflows / commands / stacks），平台无关
platforms/        # ② 平台适配器：claude / antigravity / _common
build/ai314build/ # ③ 构建器（Python 3.11+ 标准库）
dist/             # ④ 构建产物（gitignore，勿手改）
scripts/          # release.py
tests/            # 单测 + e2e 验收
```

## 使用与发布

```sh
make check                              # 校验 + 单测 + 构建 + 两端 plugin validate
make install                            # 构建并安装到 tclaude 与 agy（新会话生效）
make install-claude CLAUDE_BIN=claude   # 安装到官方 Claude Code
make install-agy AGY_ENV="https_proxy=http://127.0.0.1:8118"
make release NEW=0.5.0 NOTE="变更说明"   # 改版本 + CHANGELOG + check + commit + tag
tests/e2e/verify.sh agy 0.5.0
tests/e2e/verify.sh tclaude 0.5.0
```

## 文档地图

- [产品真相（PRODUCT.md）](docs/ai314/base/PRODUCT.md)：定位、核心功能、流程、边界与术语
- [架构真相（ARCH.md）](docs/ai314/base/ARCH.md)：技术选型、架构图、目录职责、双平台适配与流水线
- [接口与契约（API.md）](docs/ai314/base/API.md)：`ai314.toml`、CLI、配置、Hook I/O 与环境变量
- `docs/ai314/specs/`：特性级设计文档（SPEC）
- [项目经验（lessons.md）](docs/ai314/lessons.md)：沉淀的避坑经验与默认放行决策
