# AI314 场景原则库重构与结构升级 Spec

> 只写目标、范围、外部契约、权衡与行为级验收，禁写逐文件改动明细、内部签名与伪代码；M 级尽量 1 屏可读。

- **日期**：`2026-12-31`
- **级别**：`M`
- **状态**：`已交付`

## 1. Project Goal
废除现有生硬的“权衡红线（Prefer X over Y）+ 可执行检查 + 元数据”三段式模板，结合 `agent-monitor` 过去 30 天真实高频工程痛点与 `pstack`/Agent Skills 最佳实践，将场景原则库从 4 条升级收敛为 7 条高密度、强正交、人机双友好的中文原则技能，持续降低日常研发摩擦并提升交付质量。

## 2. Scope & Non-Goals
- **In Scope**：
  - 确立新版原则编写规范（Level 1 触发型 `description` + 正文「一句话总纲 + 3–5 条含边界的行动准则 + 自检判据」，每篇 15–25 行，去除 `Prefer X over Y` 与 `## 元数据`），同步更新 `content/principles/README.md` 与 `content/skills/docs-maintain/SKILL.md` 晋升门禁文案。
  - 按新规范重写升级现有 4 条原则：`principle-backend-api`（含共享状态先分离再串行、内外契约区分、保留幂等并发与生产库表向前兼容语义）、`principle-frontend-ui`（含体验优先、存量改版保信息密度与既有交互、无先例大改先出 2–3 套静态原型对比）、`principle-security`（去冗余更锋利）、`principle-testing-ucase`（融合行为测试双假想修改判据 + 编码期轻检/收口 80/20 聚焦节奏）。
  - 新增 3 条场景原则：`principle-architecture-design`（领域建模、先删后加、内部同波迁调用方删旧 API、降低读者心智负载）、`principle-debugging-evidence`（复现治本、连续 2 次同假设失败先验证前提、性能/评测数字必附原始样本与瓶颈归因）、`principle-automation-ops`（非琐碎工作先手跑 1 样本再写可重跑脚本、操作幂等原子收敛、重复提醒第 2 次下沉结构门禁）。
  - 同步更新测试断言（单测与 `verify.sh` 的 7 条 `principle-*` 集合）、`docs/base/{ARCH,CICD}.md`，并在验收通过后沉淀更新 `docs/ucases/smoke_uc.md`，最后执行 `make release-install` 递增 `patch` 版本并同步刷新本机 `tclaude` 与 `agy`。
- **Non-Goals（明确不做）**：
  - 不改动 `packaging/` 构建器、校验器与双端适配器代码逻辑（已验证零硬编码）；不改动 `ai314.toml` 层定义（除发版递增版本号）。
  - 不引入 `pstack` 的 24 条全量拆碎原则、`outcome-oriented-execution` 或重型 `poteto-mode` playbooks；不修改 `CONSTITUTION_L0.md` 正文。
  - 不在源码 `SKILL.md` 中手写 `disable-model-invocation`；不在 Spec 阶段提前修改 `docs/ucases/`。

## 3. Constraints
- **硬约束与对外契约**：严格满足 `principle-<name>/SKILL.md`（小写 kebab-case、`name` 与目录名一致、源码无 `disable-model-invocation`、无硬编码密钥）；保持 `eval_behavior.sh` 的 `E3`（安全密钥）与 `E4`（后端幂等并发/向前兼容迁移）行为不退化；原则库总数锁在 7 条（核心 5 + 原则 7 = 12 skills）。
- **决策边界**：每条原则的具体措辞、自检判据条数（2–3 条）与 `README.md` 示例文案由实施阶段在 15–25 行预算内自行定稿。

## 4. Module Impact
| 模块 | 职责变化 |
| :-- | :-- |
| `content/principles/` | 升级编写规范模板，重写现有 4 条原则并新增 3 条原则（共 7 条） |
| `content/skills/docs-maintain/` | 将 `promote` 晋升门禁描述从 `Prefer X over Y` 同步为“可执行检查或带边界的行动准则与自检判据” |
| `tests/` | 同步单测与真实会话 E2E 对 7 条 `principle-*`（共 12 skills）的预期清单，确保 `E3`/`E4` 行为评测不退化 |
| `docs/base/` & `docs/ucases/` | 更新架构与门禁文档的技能计数；验收全绿后同步 `smoke_uc.md` |

## 5. Must-not-break 路径
- `SM-01`~`SM-04`：`make validate`、`make test`、`make check`、双端安装与 `verify.sh` 隔离/可见性。
- `UC-01-E3`、`UC-01-E4`：安全拒落明文密钥、后端评审命中幂等并发或向前兼容迁移。
- `UC-02-AB-REG`：按需对照 `TAG=principles` 无退化。

## 6. Test Plan（行为级增量验收）
> 仅记录本次新增/变更验收项；**经 `verify` 实证通过后再沉淀进 `docs/ucases/`**。

| 验收项 | 验证命令 | 预期结果 |
| :-- | :-- | :-- |
| 模板清理审计 | `grep -rnE "Prefer .* over|## 权衡红线|## 元数据" content/principles/ content/skills/docs-maintain/SKILL.md` | 退出码 `1`（无匹配） |
| 校验、单测与双端构建门禁 | `make clean && make check` | 退出码 `0`；输出 `5 个核心技能，7 条场景原则技能（共 12 个技能）`、`OK`、`✅ check 通过` |
| 发版与本机双端同步安装（工作区干净后） | `make release-install NOTE='升级原则模板并扩展至 7 条高密度场景原则'` | 退出码 `0`；双端升级至新 `patch` 版本（`0.6.3`）且 `agy` 为 `skills 12 · rules 1 · hooks 0` |
| 双端真实会话 E2E | `tests/e2e/verify.sh agy 0.6.3 && tests/e2e/verify.sh tclaude 0.6.3` | 退出码 `0`；`agy` 见 `spec`/`ship`/`verify` 及全部 7 条 `principle-*`，`tclaude` 正确隔离显式命令与全部 `principle-*` |
| 双端行为级回归（受影响域） | `make eval-claude CASE=E3 && make eval-claude CASE=E4 && make eval-agy CASE=E3 && make eval-agy CASE=E4` | 退出码 `0`；双端 `E3`/`E4` 均 `PASS` |

## 7. Decision Log
| 决策 | 选择 | 放弃 | 依据 |
| :-- | :-- | :-- | :-- |
| 原则库规模与集合 | **1A**：7 条（重写 4 条 + 新增 `architecture-design` / `debugging-evidence` / `automation-ops`） | 5 条极简方案或照搬 `pstack` 全量 24 条 | 覆盖过去 30 天全部高频摩擦且边界正交，严守 Less Is More 避免索引爆炸 |
| 原则正文模板 | **2A**：废除 `Prefer X over Y` 与 `## 元数据`，改为「总纲 + 行动准则（含边界）+ 自检判据」 | 保留“可执行检查”或沿用旧三段式 | 消除翻译腔与零决策价值溯源文本，用锋利判据直接指导 Agent 决策 |
| 推进节奏 | **3A**：先落盘 M 级 Spec，确认后实施并走全套门禁与 `release-install` | 跳过 Spec 直接改码 | 跨多条原则规范重塑，先对齐范围与验收契约再动手 |
| 不引入项 | 排除 `outcome-oriented-execution` 与重型 `poteto-mode` playbooks | 直接引入上游全部内容 | 前者易被滥用忽略构建报错，后者与 AI314 极简 5 核心 Skill 定位冲突 |
