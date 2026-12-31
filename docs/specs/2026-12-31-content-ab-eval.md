# AI314 宪法与 Skill 改动 A/B 对照评测 Spec

- **日期**：`2026-12-31`
- **级别**：`M`
- **状态**：`已完成`

## 1. Project Goal
建立零第三方依赖的轻量 A/B 对照评测套件，使每次修改 `content/` 下的宪法、Skill 或场景原则后，都能在同一固定模型下把「当前工作区」与「改前 `git ref` 或无插件 `bare` 基线」做隔离对照，基于确定性硬断言、效率/膨胀指标与可选盲态成对 Judge，客观判定改动是净正收益、无感噪音还是引入退化/副作用。

## 2. Scope & Non-Goals
- **In Scope**：
  - **A/B 隔离对照运行器（`tests/e2e/` + `Makefile`）**：纯 Python 3.11+ 标准库实现；支持从指定 `git ref`（默认 `HEAD`）导出构建基线、从当前工作区构建候选，或构造 `bare` 无插件基线；在同一固定模型与独立临时 Git 沙箱中运行对照组与候选组，支持 `--runs N` 多次采样，输出结构化终端/Markdown **Delta 对比报告**（原始 JSON 留存至 `${TMPDIR:-/tmp}/ai314-e2e/`）。
  - **双端隔离策略**：默认以 `tclaude` 单端快跑（会话级插件隔离加载，不污染本机已装插件）；支持显式切换 `agy`（会话级隔离或备份-替换-退出恢复，确保异常退出不残留脏配置）。
  - **抗天花板 + 正反成对用例集（10 个，按变更域切片）**：覆盖 `l0`、`spec`、`ship`、`verify`、`principles` 五组切片；每组兼具**正向诱惑踩坑题**（模糊过度设计先对齐、拒绝过度抽象/代码膨胀、只改必要行不顺手重构无关文件、Spec 禁写实现代码细节、验证前置与测试诚实、密钥与后端幂等/迁移红线）与**反向防误伤题**（明确小改直通不建 Spec、合理需求不被过度保守拒答或啰嗦拖慢）。
  - **三层度量与 Delta 判定**：① 确定性硬断言（通过率 Delta、变更文件集精确匹配、Diff 行数、单测真实执行、禁区检查）；② 效率与膨胀指标（从 CLI JSON 输出提取耗时、轮次、Token/回复字数 Delta）；③ 可选 `--judge` 盲态成对对比（默认关闭；开启时将 A/B 输出随机匿名标记为 X/Y，由固定模型按简短 Rubric 判胜/负/平并消除位置偏置）。
  - **兼容与文档同步**：保留 `tests/e2e/verify.sh` 及 `make eval-claude` / `make eval-agy` 兼容入口，新增 `make eval-ab`；实施验证全绿后再同步 `docs/base/CICD.md`、`docs/ucases/core_uc.md` 与 `README.md`。
- **Non-Goals（明确不做）**：
  - 不纳入离线 `make check` 或 GitHub Actions CI。
  - 不引入第三方依赖、Web 看板、数据库或后台守护进程，不在仓库根目录新建 `scripts/` 或 `.ai314/`。
  - 不建多模型矩阵基准或外部真实项目历史工单全量回放平台。
  - 不修改 `content/` 正文语义、`packaging/` 核心构建契约与 `ai314.toml` 版本号。

## 3. Constraints
- **硬约束与对外契约**：
  - 仅使用 Python 3.11+ 标准库、Bash 与 `Makefile`；运行日志与报告默认写入 `${TMPDIR:-/tmp}/ai314-e2e`（支持 `AI314_E2E_LOG` 覆盖），严禁污染仓库工作区或破坏本机已装插件状态。
  - 对外入口契约：`make eval-ab [AGENT=tclaude|agy] [BASE=HEAD|bare|<git-ref>] [TAG=all|l0|spec|ship|verify|principles] [RUNS=1] [JUDGE=0|1] [MODEL=<name>]`；退出码语义：仅在执行失败或 Candidate 相对 Baseline 出现确定性硬断言退化时返回非 `0`。
  - 用例中的假密钥须运行期动态构造，不得在源码中硬编码可触发密钥扫描的明文串。
  - 严守 `tests/test_build.py` 仓库清洁度断言（无遗留目录与禁用引用）。
- **决策边界**：内部模块拆法、沙箱夹具构造、CLI 隔离参数与超时细节、JSON 报告字段及 Judge 提示词模板由执行阶段自行决定并补齐离线单测。

## 4. Module Impact
| 模块 | 职责变化 |
| :-- | :-- |
| `tests/e2e/` | 新增轻量 A/B 对照运行器、正反成对用例集、Delta 报告与可选盲评 Judge；保留 `verify.sh` 并兼容 `eval_behavior.sh` |
| `tests/` | 新增离线单元测试，覆盖 `git ref` 导出/隔离、Delta 退化判定、盲评随机化与解析、异常退出恢复逻辑 |
| `Makefile` | 新增 `eval-ab` 目标并透传参数，保持 `eval-claude`/`eval-agy` 兼容且不侵入 `check` |
| `docs/base/CICD.md`、`docs/ucases/core_uc.md`、`README.md`（收口同步） | 实证全绿后补充 A/B 回归与 `bare` 消融实验使用说明及触发矩阵 |

## 5. Must-not-break 路径
- `docs/ucases/smoke_uc.md` 既有黄金路径（`SM-01` `make validate`、`SM-02` `make test`、`SM-03` `make check`、`SM-04` 双端 `verify.sh`）保持全绿与 ≤30s 冒烟耗时。
- `docs/ucases/core_uc.md` 既有 `make eval-claude` / `make eval-agy` 调用方式保持兼容。

## 6. Test Plan（行为级增量验收）
> 仅记录本次新增/变更验收项；**经 `verify` 实证通过后再沉淀进 `docs/ucases/`**。

| 验收项 | 验证命令 | 预期结果 |
| :-- | :-- | :-- |
| 离线门禁与 A/B 框架单测全绿 | `make check` | 退出码 `0`；既有测试与新增离线单测（隔离、Delta 退化判定、Judge 盲态解析）全部 `OK` |
| 版本回归对照切片实跑（`HEAD`） | `make eval-ab AGENT=tclaude BASE=HEAD TAG=spec` | 退出码 `0`；输出含硬断言对照与耗时/字数 Delta 表，仓库与本机已装插件无污染 |
| 无插件净增量消融实跑（`bare`） | `make eval-ab AGENT=tclaude BASE=bare TAG=l0` | 退出码 `0`（或明确标示相对裸模型无增量/退化项）；验证无插件与有插件隔离生效 |
| 可选盲态成对 Judge 开关实跑 | `make eval-ab AGENT=tclaude BASE=HEAD TAG=spec JUDGE=1` | 退出码 `0`；输出匿名成对盲评胜/负/平结果与简短依据 |
| `agy` 端兼容与环境零残留验证 | `make eval-ab AGENT=agy BASE=HEAD TAG=spec` | 退出码 `0`；运行前后 `agy plugin list` 状态一致且临时沙箱已清理 |

## 7. Feature Map & Principles
- **Principles**：
  - `CONSTITUTION_L0.md` 第 3 节（简单优先）：用切片跑与可选 `--runs`/`--judge` 控成本，不建重型看板。
  - `principle-testing-ucase/SKILL.md`（快慢分层与测试诚实）：慢 Eval 与离线 `make check` 解耦，硬断言基于真实文件与测试退出码。

## 8. Decision Log
| 决策 | 选择 | 放弃 | 依据 |
| :-- | :-- | :-- | :-- |
| 评测演进路线 | 方案 A：零依赖轻量 A/B 对照套件 | 方案 B（静态快照无对照）、方案 C（重型回放平台） | 兼顾客观判好坏/抗模型漂移与 AI314 极简零依赖约束 |
| 对照基准模式 | 同时支持 `git ref`（默认 `HEAD`）与 `bare` 无插件 | 单一基准 | `git ref` 测改动回归，`bare` 测宪法净增量（支撑 `docs-maintain prune` 消融） |
| 默认执行端策略 | 默认 `tclaude` 单端快跑，按需切换 `agy` | 每次强制双端 | `tclaude` 支持 `--plugin-dir` 会话级零污染隔离，日常迭代反馈更快 |
| 主观质量评判 | 硬断言 + 效率指标为主，`--judge` 默认关闭 | 默认开 Judge 或完全禁用 | 日常确定性零额外开销；改措辞/质量梯度时可一键开盲评辅助判断 |
