# AI314 v3.6 宪法去黑话、流程降摩擦与用例分层 Spec

- **日期**：`2026-12-31`
- **级别**：`M`
- **状态**：`已实施`

## 1. Project Goal
消除当前 AI314 流程中的三处高频摩擦——晦涩术语、Spec 过度下钻实现细节、以及小改动被迫跑重型 Eval——并修补“脱离 `ship` 执行时缺少统一验收入口”的漏洞，让 `L0 / spec / ship / verify` 职责单点收敛、人机对齐更快、日常回归秒级。

## 2. Scope & Non-Goals
- **In Scope**：
  - **宪法重塑（`CONSTITUTION_L0.md`）**：全面去除 `unslop`、“外科手术式修改”、“精简正交”等黑话；融入 Karpathy `CLAUDE.md` 四项直白准则（编码前想清/不静默猜、简单优先、只改必要行与只清自己制造的孤儿、目标驱动验证）；保留中文优先、边界/安全底线、所有改码必验、3 次熔断与精准提交；总长控制在 ≤28 行。
  - **用例目录与快慢分层**：所有规范与本仓自举统一迁至 `docs/ucases/smoke_uc.md`（快速冒烟 ≤30s，每次收口必跑）与 `docs/ucases/core_uc.md`（按模块/触发域的核心与重型用例，本仓行为级 Eval `SM-05` 移入此处按变更域触发）。
  - **`spec` 深度边界与模板瘦身**：明确 Spec 只写目标、范围/不做项、外部契约、权衡决策与行为级验收标准；明文禁止写逐文件改动明细、内部函数/字段签名与伪代码；M 级目标 1 屏可读；收紧 L 级升级门槛（仅不可逆契约/迁移/安全鉴权/高并发）。
  - **`ship` 垂直切片拆分法**：固化 4 条拆分规则（默认不拆、共享接口先立轻量契约骨架、按可独立验证的垂直能力切分含单测、小改合并且单 Spec 2–5 切片）；移除规则重复粘贴与顺风局占位噪音。
  - **`verify` 独立化与通用分级验收**：解耦对 `ship` 的依附（`/goal` 与直接对话改码收口同样触发）；重构为「公共基线知识（`CICD.md`、测试账号环境变量、`docs/ucases/`、证据与 UI 实查底线）+ L1/L2/L3 按规模与影响面分级验收矩阵 + Debug 根因法 + 独立审查（Spec 盲审禁倒逼实现细节）」。
  - **构建提速与防回归**：消除 `Makefile` `release-install` 对 `validate`/`test`/`build` 的 3 倍重复执行；同步 `principle-testing-ucase`、本仓 `README.md` 与单测防 `docs/base/UserCases` / `unslop` 残留；实施验证通过后 `make release-install` 发版 `v0.6.2`。
- **Non-Goals（明确不做）**：
  - 不新增任何 Skill、Hook、外部依赖或后台进程。
  - 不修改 `packaging/` 构建架构、`principle-backend-api`/`frontend-ui`/`security` 正文语义。
  - 不篡改历史归档文件（既有 `docs/specs/`、`docs/plans/`、`CHANGELOG.md`）。

## 3. Constraints
- **SSOT 与单点定义**：每条通用规则只在其归属层（L0 / `spec` / `ship` / `verify`）定义一次，其余层仅引用不重复粘贴。
- **兼容性边界**：保留 `CONSTITUTION_L0.md` 一级标题 `# AI314 工程原则` 与 `## 0. 语言约束（最高优先级）`；`principle-testing-ucase` 技能名不变；`make install` 单独运行时仍保持自带校验与构建。
- **决策边界**：`Makefile` 内部目标命名、单测断言组织与文案细节由执行阶段自行决定。

## 4. Module Impact
| 模块 | 职责变化 |
| :-- | :-- |
| `content/constitution/` | L0 宪法去黑话并融入 Karpathy 4 节直白准则 + “所有改码交活必验”底线 |
| `content/skills/{spec,ship,verify,init,docs-maintain}/` | 落实 Spec 禁写实现细节、`ship` 4 条垂直拆分法、`verify` 独立化与 L1/L2/L3 分级矩阵、全局替换 `docs/ucases/*_uc.md` 并清除 `unslop` |
| `content/principles/principle-testing-ucase/` | 同步 `docs/ucases/{smoke_uc.md, core_uc.md}` 与快慢分层、按影响面回归红线 |
| `Makefile` & `tests/` | `release-install` 去重构建校验；单测防旧路径与旧黑话残留 |
| `docs/ucases/` & `README.md`（收口同步） | 迁移 `smoke_uc.md`、拆分 `core_uc.md`（承载行为 Eval 触发矩阵） |

## 5. Must-not-break 路径
- 既有快速门禁（`make validate` / `make test` / `make check`）与双端插件规范校验全绿。
- 发版安装后 `tclaude` 与 `agy` 真实会话可见最新版本号、第 0 节语言约束及正确技能隔离。
- 由于本次改动涉及 `CONSTITUTION_L0.md` 与 `spec`/`verify` 行为描述，收口时需触发行为级 Eval 验证核心行为未退化。

## 6. Test Plan（行为级增量验收）
| 验收项 | 验证命令 | 预期结果 |
| :-- | :-- | :-- |
| 全量校验与单测门禁 | `make check` | 退出码 `0`；含防 `docs/base/UserCases` 与 `unslop` 残留单测通过 |
| 发版无重复冗余构建并同步双端 | `make release-install NOTE='...'` | 退出码 `0`；发版 `v0.6.2` 并同步安装 `tclaude` 与 `agy`，`validate`/`test`/`build` 不再 3 次重复跑 |
| 双端真实会话探针 | `tests/e2e/verify.sh agy 0.6.2 && tests/e2e/verify.sh tclaude 0.6.2` | 退出码 `0`；双端可见 `v0.6.2` 与第 0 节语言约束 |
| 行为级 Eval 回归（因改动 L0 触发） | `make eval-claude && make eval-agy` | 退出码 `0`；双端 `4 PASS, 0 FAIL` |

## 7. Decision Log
| 决策 | 选择 | 放弃 | 依据 |
| :-- | :-- | :-- | :-- |
| 宪法改写范围 | 全面去黑话并融入 Karpathy 4 节核心大白话（≤28 行） | 仅替换个别词 | 直白可操作，降低模型与人的理解摩擦 |
| 用例目录与命名 | `docs/ucases/{smoke_uc.md, core_uc.md}` | `docs/base/UserCases/` 或混用后缀 | 顶层小写无驼峰坑，`_uc.md` 统一且天然支持按模块扩展 |
| 行为级 Eval 归属 | 移出 `smoke_uc.md`，归入 `core_uc.md` 按改动域触发 | 留在 `smoke` 每次必跑 | 实测近两次占 AI 实耗 32%–56%，小改不应承担 4–12 分钟慢测 |
| `verify` 触发边界 | 独立于 `ship`，L0 兜底要求所有改码必验 | 仅由 `ship` 自动触发 | 修复 `spec` + `/goal` 或直接改码时的验收空窗 |
