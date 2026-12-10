# 经验复盘与入库预审（lessons review）设计

日期：2026-12-10
状态：待审
前置：`2026-11-27-lessons-loop-design.md`（本设计替换其中 ② 提炼、③ 聚合、④ 回流三段，① 捕获保留并改造）
后续：spec B「AI314 可视化与管控」另行设计，本设计只负责把它需要的溯源数据存好

## 1. 意图与背景

lessons loop 上线两周后的真实数据（2026-12-10 盘点）：

- 最近两周约 10 个项目、60+ 个 Claude Code 会话，外加 133 个 Antigravity 会话；进入全局库的只有 5 个项目、21 条，全部 `pending`、`count=1`，**没有一条回流到 AI314**。
- 质量问题：L0（宪法）成了兜底桶，混进了技术小贴士（"向依赖扩展名的 CLI 传 stdin 要显式指定格式"）和项目特有描述（"UI 检查器多实体属性归属"）。现有"成熟度"只数次数和项目数，不判断是否重复、冲突、归属层是否合理、是否足够通用。
- 召回问题：捕获靠关键词（`signals.py`），"应该怎么做？"会被误判为纠正，客气的纠正、AI 自己绕了很久才解决的坑抓不到；信号不够阈值的会话永远不会被提炼。
- 人工审查不现实：用户精力和跨项目视野有限，需要由强模型把经验**提炼抽象并与现有规范融合**，直接产出可合入的改动，人只做最终确认与反馈。

本设计把链路改为：

```
① 登记(Stop, 0 token)
  → ② 会话结束复盘(SessionEnd, 强模型, 静默)        —— 召回：宁多勿漏
  → ③ 观察池(本机 SQLite, 打分/累计/过期)
  → ④ 审查融合(强模型, 对照全部 content/ 与审查口径) —— 精度：只推荐好的
  → ⑤ 人确认(ai314:lessons-review 技能, 对话内反馈, 反馈沉淀为审查口径)
  → ⑥ 合入(本机直接合 main；其他机器 push 分支提 PR)
```

## 2. 目标 / 非目标 / 反目标

**目标**
- 会话结束时就复盘，避免事后遗忘；复盘全程静默，不在会话里提示。
- 入库前由强模型完成聚类、抽象、去重、定层、改写，直接产出改好的 `content/` diff 与审查报告；人只做"同意 / 不同意 / 修改意见"。
- 用户的不同意与修改意见全部留存，作为后续审查的口径输入，越审越贴近用户标准。
- 完整溯源：会话 → 候选经验 → 审查结论 → 合入 commit 与目标条款，供 spec B 可视化直接查询。
- 用最近两周的会话建立一份人工确认的"标准答案"，校准召回与精度后再开启自动推荐。
- 多机器：每台机器各自本地运行；跨机器只通过 AI314 Git 仓库（PR → main）汇合。

**非目标**
- 不做可视化页面（spec B）。
- 不做常驻服务 / HTTP 上报；不做云端 GitHub Actions 审查。
- 不做跨机器的原始经验或审查口径同步（只同步最终规范）。
- 不自动合并到 main，合入永远由用户明确指令触发。

**反目标（技术上完成但算失败）**
- hook 拖慢会话、在会话中输出任何提示，或无头调用触发自身 hook。
- 原始会话片段、项目名、审查口径进入公开仓库。
- 推荐出明显的次品（项目特有、无证据、空泛、与现有条款重复）却没有在报告里说明；或者有证据的高价值经验被静默丢弃（被驳回必须出现在报告里）。
- 同一会话被重复复盘，或网络失败被当成"0 条经验"吞掉。
- 宪法被一条条小经验不断加长；`lessons.md` 无限膨胀。

## 3. 已定决策（用户确认）

- 人是最终关口；审查器不只是整理材料，而是用强模型完成提炼抽象与融合，产出最终改动。
- 在本地审批：用户在编辑器看 diff，在对话里反馈，由 Agent 在同一分支修改；不用 GitHub Actions。
- 数据用 SQLite 管理（本机 `~/.ai314/data/ai314.db`，不进仓库）；Markdown 规范与项目 `lessons.md` 只作为产物。
- 不需要常驻服务，hook 直接写本机 DB。
- 其他机器（如 Linux）clone AI314 后 `make install` 初始化本机 DB 与 hook；该机器的经验通过 PR 进入公开仓库 main，其他环境拉取 main 获得。
- 复盘与审查都用强模型（质量优先，频次低），**直接调用模型 API，不走 Agent 客户端 CLI**；厂商端点、模型、密钥均通过环境变量 / 配置切换。调试期先用 OpenRouter + DeepSeek Flash。
- 合入严格度分层：宪法最严，其次 stack / mode，项目级不入库（见 4.4 分层门槛）。
- 召回与精度分离：会话复盘求全，推荐求精，中间用观察池缓冲。
- 会话结束即复盘，在明确结束（退出、`/clear`）时触发；复盘完全静默。
- 用户的"不同意 / 修改意见"要存下来作为审查口径。
- 两周回顾产出的标准答案清单由用户确认一次；之后的审查分支照常审，报告中标出与标准答案不一致之处。

## 4. 设计

### 4.1 运行时与目录

沿用 `platforms/_common/lessons/`（随插件分发，两端 hook 共用）。新增 / 改造模块（每个 ≤300 行，§3）：

| 模块 | 职责 |
|---|---|
| `db.py`（新） | SQLite 连接（WAL、`busy_timeout`）、建表与版本迁移、JSONL 一次性导入 |
| `cli.py`（改） | `capture` 改为登记会话；新增 `reflect`、`review`、`feedback`、`backfill` 子命令 |
| `reflect.py`（新，替代 `distill.py`） | 单会话复盘：取会话、判断是否值得复盘、拼 prompt、解析结果、入库、更新项目 `lessons.md` |
| `llm.py`（新） | 模型 API 客户端（`urllib`）：OpenAI 兼容 `/chat/completions` 与 Anthropic `/v1/messages` 两种协议，JSON 输出、超时、代理、错误分类；替代 `runner.py` 在复盘 / 审查中的角色 |
| `pool.py`（新） | 观察池：同义合并累计、打分阈值判定、晋级 / 过期 / 快速通道 |
| `review.py`（新，替代 `contribute.py`） | 建 worktree 与审查分支、拼审查 prompt、校验并写入 `content/`、`make check`、生成报告 |
| `store.py`（改） | 只保留项目 `lessons.md` 的读写；全局 JSONL 相关函数删除 |
| `signals.py`（保留） | 关键词信号降级为"摩擦特征"，只用于判断是否值得复盘和作为复盘提示，不再直接产生经验 |

### 4.2 数据模型（SQLite）

表与关键字段（类型与索引由实现者定，字段名为契约，spec B 依赖）：

- `projects(id, path, name, first_seen)`：`id` 沿用 `paths.project_id` 匿名 id。
- `sessions(id, platform, project_id, transcript, started_at, last_active, ended_at, end_reason, friction_json, reflect_status, reflect_error, reflected_at)`：`reflect_status ∈ pending | skipped | done | failed`。
- `candidates(id, project_id, session_id, title, scene, symptom, fix, rule, owner, scores_json, severity, status, count, first_seen, last_seen, merged_into)`：`status ∈ observing | recommended | in_review | adopted | rejected | expired | merged`；`count` 为跨会话累计次数。
- `evidence(id, candidate_id, session_id, project_id, turn_ref, excerpt)`：`excerpt` 为去业务化后的短摘要（≤300 字），不存原始对话。
- `reviews(id, branch, base_sha, created_at, status, report_path, merged_sha, machine)`：`status ∈ open | merged | abandoned`。
- `review_items(id, review_id, cluster_title, decision, final_decision, target_path, target_anchor, rationale, candidate_ids_json)`：`decision ∈ add | merge | relayer | reject | defer` 为审查器原始结论；`final_decision` 为用户反馈后的最终结论（初值同 `decision`，`revise/disagree` 时由技能更新），合入时按 `final_decision` 回写候选状态，两者不同即为一条可度量的"审查器误判"（我的决定）。
- `feedback(id, review_item_id, created_at, verdict, comment, principle)`：`verdict ∈ agree | disagree | revise`；`principle` 为从本次意见抽象出的一句审查口径（由技能内 Agent 写，供后续审查注入）。
- `ok_defaults(id, question_type, suggest, count, projects_json, status)`：沿用"可默认放行的提问"，同样走观察池与审查。

迁移：首次打开 DB 时导入 `data/lessons/*.jsonl`（→ `candidates`，`status=observing`）、`ok-defaults.jsonl`、`projects.json`；原文件改名 `.bak` 保留。项目内 `.ai314/inbox.jsonl` 剩余条目丢弃（会话本身会被 backfill 覆盖）。

### 4.3 ① 登记与 ② 会话结束复盘

**登记（`Stop`，两端，0 token）**：沿用现有后台 fork 机制，把 `session_id / transcript / project / last_active` 写入 `sessions`，并用 `signals.py` 增量累加摩擦特征（纠正、返工、失败、编辑轮数、用户轮数）。不再写 inbox、不再触发提炼。

**复盘触发（只在明确结束时）**
- Claude Code：新增 `SessionEnd` hook（stdin 含 `session_id`、`transcript_path`、`cwd`、`reason`），后台 fork 后对该会话执行 `reflect`。
- Antigravity：官方 hooks 只有 `SessionStart/PreToolUse/PostToolUse/PreInvocation/PostInvocation/Stop`，**没有会话结束事件**（已核实 https://antigravity.google/docs/hooks ）。补漏规则（我的决定）：任一端 `SessionStart` 时，对同一项目中 `reflect_status=pending` 且 `last_active` 早于 30 分钟、不是当前会话的会话执行复盘。也覆盖 Claude Code 直接关终端未触发 `SessionEnd` 的情况。
- 同一会话复盘幂等：以 `reflect_status` + 行级加锁（`UPDATE ... WHERE reflect_status='pending'` 抢占）保证只跑一次。

**是否值得复盘（我的决定）**：有任一代码编辑，或任一纠正 / 失败 / 返工特征 → 复盘；纯问答且用户轮数 <3 → `skipped`。

**复盘内容**：强模型，经 `llm.py` 直接调 API（纯文本进 / JSON 出，天然无工具、不会触发 hook 递归）。输入为该会话按轮压缩后的记录（用户消息全文；AI 回复截断；工具调用只保留名称、参数摘要与失败输出）＋摩擦特征提示＋该项目当前 `lessons.md`＋AI314 宪法与该项目已启用 stack 的条款标题（用于初判重复）。已启用 stack 从项目根 `AGENTS.md` 的 `<!-- AI314:BEGIN -->` 声明块解析；没有声明块时退化为全部 stack 的标题（我的决定）。prompt 总量受 `max_prompt_kb` 约束（见 4.8）。超长会话的压缩策略见第 9 节。输出 0..N 条候选，每条含 `title/scene/symptom/fix/rule/owner/severity/scores/evidence[]`，以及 `ok_patterns`。prompt 明确要求"没有值得记的就输出空数组，不硬凑"，并给出 3 条正例、3 条反例（取自标准答案与本次盘点发现的次品）。

**写入**：候选进入 `candidates`（见 4.4 合并规则），`owner` 按 4.4 定层规则给出。项目 `docs/ai314/lessons.md` 同步追加 / 累加（格式不变，沿用 `store.py` 的 150 行上限与 30 天归档）。

**失败处理**：网络 / API 错误（含 401/403 鉴权、429 限流、5xx）记为 `failed` 与错误类型，沿用 `backoff.py` 退避，下次 `SessionStart` 补漏时重试；不得记为 `done`。

### 4.4 ③ 观察池与打分

**定层（`owner`）规则**（我的决定）：通用性 =2 且与具体技术栈无关 → `L0`；依赖某技术栈 / 工具 → 对应 `stack-*` 或 `mode-*`；依赖某技术栈但 AI314 尚无对应 stack → `new-stack:<特征>`；通用性 =0（只适用本项目）→ `project`。`project` 候选只写项目 `lessons.md` 并入库留痕（供 spec B 展示），永不晋级。L0 由审查阶段再次把关（4.5）。

每条候选由复盘模型给出 5 维打分（各 0–2 分，附一句依据）：

| 维度 | 2 分标准 |
|---|---|
| 证据 | 有具体的失败 → 纠正过程，可定位到会话轮次 |
| 通用性 | 能举出另一个不同类型项目中同样适用的场景 |
| 可执行 | 能写成"在 X 情况下必须 / 禁止 Y"，且可检查 |
| 不重复 | 与 AI314 现有条款不重复，或是其有价值的细化 |
| 代价 | 漏掉会导致返工 / 线上问题 / 安全事故 |

- **同义合并**：新候选写入前，与同 `owner` 的 `observing/recommended` 候选做相似判断（实现者定：标题与规则的规范化文本相似度，或在复盘 prompt 中附上已有候选标题让模型给出 `same_as`）；命中则 `count+1`、追加 `evidence`、分数取最高，不新建。
**分层门槛：宪法最严，其次 stack / mode**（用户确认方向，数值为默认值，4.7 校准后定稿）：

| 归属 | 晋级为 `recommended` | 快速通道（`severity=critical` 且证据 =2） | 审查与确认 |
|---|---|---|---|
| `L0` 宪法 | 总分 ≥9 且证据、通用性、可执行均 =2；来源项目 ≥3，且覆盖 ≥2 种不同技术栈 | 不适用：严重问题先落对应 stack / mode，在报告中标为"宪法候选" | 优先合并进已有条款而非新增；每次审查净增 ≤5 行；**用户必须逐条单独确认**，不接受"全部合入" |
| `stack-*` / `mode-*` | 总分 ≥7；`count ≥3` 或来源项目 ≥2 | 单次即晋级 | 可整批确认 |
| `new-stack:<特征>` | 来源项目 ≥2 且累计 ≥5 条 | 不适用 | 产出 stack 骨架，依据不足处写 `[待补充]`，单独一个审查分支 |
| `project` | 永不晋级 | — | — |
- **过期**：`observing` 超过 60 天无新证据 → `expired`。
- 阈值初值在第 4.7 节校准后定稿。
- **`ok_defaults`** 不走 5 维打分，沿用原规则：同一提问类型 ≥2 个项目、累计 ≥5 次 → `recommended`，审查时固定落到 `content/L0-constitution/skills/planning/SKILL.md` 的"默认不再询问的决策"小节。

### 4.5 ④ 审查融合

**触发**：`recommended` 候选 ≥3 条（或存在快速通道候选），且本机没有 `open` 状态的审查；由 `reflect` 结束时后台检查拉起。也可手动 `ai314-lessons review` 或通过技能触发。开关 `lessons.review = auto | manual | off`，默认 `manual`，校准完成后由用户改为 `auto`（我的决定）。

**前置**：`lessons.src`（默认 `~/.ai314-src`，可指向用户的 AI314 检出）存在且是 AI314 仓库；不满足就跳过并记日志。

**流程**（git 由脚本执行，模型只产出文件内容）：
1. `git fetch origin main`，在 `data/worktrees/` 下基于 `origin/main` 建分支 `lessons/review-YYYYMMDD[-n]`，不切换用户当前分支。
2. 强模型（`llm.py`，`review` 阶段配置）。输入：`content/` 全部文件全文（当前约 37KB，全量放入）、全部 `recommended` 候选及证据摘要、`feedback.principle` 审查口径（最近 50 条，按时间倒序）。要求：
   - 先聚类、抽象成通用规则，再逐簇给出 `decision`（add / merge / relayer / reject / defer）、目标文件与位置、理由；
   - L0 只接收跨技术栈、跨项目类型都成立的原则；技术小贴士下沉到对应 stack，没有对应 stack 的标为 `defer` 并说明；
   - 改写遵守各层格式红线（L1 四章结构、宪法条款编号连续、技能 frontmatter 不变）。
   - 宪法防膨胀（我的决定）：脚本硬校验 `AGENTS.base.md` 每次审查净增 ≤5 行；报告展示相对 v0.4.0 的累计增长，便于用户判断是否需要一次宪法精简。
   输出 JSON：`{items: [...], files: [{path, content}]}`，`files` 只含被改动的文件。prompt 超过 `max_prompt_kb` 时按 `owner` 分批调用（我的决定）。
3. 脚本校验：`path` 只能落在 `content/` 下；写入 worktree；`make check`。失败则把错误回喂模型重试 1 次，仍失败则放弃分支并记日志。
4. 成功则 commit（`feat(lessons): review YYYYMMDD`）；生成审查报告写到 `data/reviews/<branch>.md`（**不进仓库**）；写 `reviews` / `review_items`，相关候选置 `in_review`。
5. 报告结构：概要（改动文件、采纳 / 合并 / 改层 / 驳回 / 暂缓数量）→ 每簇一节（结论、理由、目标位置、diff 摘要、证据：匿名项目 id + 次数 + 摘要）→ 驳回与暂缓清单 → 与标准答案不一致项 → 宪法改动单独置顶并醒目标注。

### 4.6 ⑤ 人确认与 ⑥ 合入（技能 `ai314:lessons-review`）

新增 `content/tools/lessons-review/SKILL.md`。在 AI314 仓库中调用，交互式 Agent（即用户当前会话的模型）执行：
1. 列出本机 `open` 审查（`ai314-lessons review --list`），无则询问是否立即生成。
2. 展示报告概要与宪法改动，引导用户在编辑器查看分支 diff。
3. 用户在对话中逐条给意见（宪法条目必须逐条得到明确的同意 / 不同意，技能不得代为整批通过）（同意 / 不同意 / 修改）：Agent 直接在审查分支 worktree 上修改并提交，再跑 `make check`；每条意见调用 `ai314-lessons feedback add --item <id> --verdict ... --comment ... --principle ...` 入库。`principle` 由 Agent 从意见中抽象成一句可复用的审查口径，并向用户复述。
4. 用户明确说"合入"后：
   - `lessons.publish = merge`：在审查 worktree 中 `git fetch` 后把分支 rebase 到最新 `origin/main`，重跑 `make check`，再 `git push origin HEAD:main`（fast-forward）。全程不触碰用户的开发检出与当前分支；用户自行 `git pull`（我的决定）。
   - `lessons.publish = pr`：push 分支并 `gh pr create`，正文只含匿名证据与条款摘要。
   - 默认值为 `auto`：`gh` 账号对 upstream 有 push 权限 → `merge`，否则 → `pr`。其他机器用同一账号也会走 `merge`，需要时在该机器 config 里显式写 `pr`（我的决定）。
   回写 `reviews.merged_sha`，被采纳 / 合并 / 改层的候选置 `adopted`，驳回置 `rejected`，`defer` 退回 `observing`。
5. 用户放弃整个审查：`review --abandon`，候选退回 `recommended`，分支删除。

版本号仍只由 `make release` 修改，合入不发版。

### 4.7 两周回顾与校准（首次运行）

1. **建标准答案（人工，一次性）**：实现阶段由执行 Agent 直接阅读最近 14 天的原始会话（Claude Code：`~/.tclaude/projects`、`~/.claude/projects`；Antigravity：`~/.gemini/antigravity-cli/brain`），结合现有 21 条，整理"应该入库"清单（每条含规则、归属层、证据会话），写到 `data/calibration/gold-20261210.md`，**交用户确认一次**。
2. **自动流程回放**：`ai314-lessons backfill --since 14d` 对同一批会话登记并复盘（强模型）。
3. **对比**：执行 Agent 对比回放结果与标准答案，列出漏报与误报，调整复盘 prompt 的正反例与 4.4 阈值，最多迭代 2 轮；结果记入 `data/calibration/report-*.md`。
4. 达标后（漏报与误报都只剩用户认可的少数）以回放数据跑第一次审查，进入 4.6。之后用户把 `lessons.review` 改为 `auto`。

### 4.8 配置

`~/.ai314/config.toml` 变更：
- `[lessons]`：删除 `distill_min`、`contrib_min`、`contribute`；新增 `review = "manual"`、`publish = "auto"`、`observe_days = 60`、`review_min = 3`、`backfill_dirs = [...]`（默认包含上述三个目录）。旧键出现时告警并忽略。
- 新增 `[lessons.promote.L0]`、`[lessons.promote.stack]`、`[lessons.promote.new_stack]` 三组门槛，默认值同 4.4 表。
- `[agent]` 段（CLI runner）整体废弃，替换为 `[llm]` 与阶段覆盖 `[llm.reflect]`、`[llm.review]`：

  | 键 | 环境变量（优先于文件） | 说明 |
  |---|---|---|
  | `protocol` | `AI314_LLM_PROTOCOL` | `openai`（OpenAI 兼容，默认，覆盖 OpenRouter / DeepSeek / OpenAI / 混元等）或 `anthropic` |
  | `base_url` | `AI314_LLM_BASE_URL` | 默认 `https://openrouter.ai/api/v1` |
  | `model` | `AI314_LLM_MODEL`；阶段覆盖 `AI314_REFLECT_MODEL` / `AI314_REVIEW_MODEL` | 调试默认 `deepseek/deepseek-v4-flash`（OpenRouter 上 1M 上下文），正式使用建议审查换 pro 档 |
  | `api_key_env` | `AI314_LLM_API_KEY_ENV` | **只存密钥所在的环境变量名**（默认 `OPENROUTER_API_KEY`），配置文件里永不出现密钥 |
  | `env_file` | `AI314_LLM_ENV_FILE` | 可选，如 `~/.env`：hook 进程不一定继承用户 shell 环境，运行时只从该文件解析 `api_key_env` 指定的那一个变量，不加载其他内容 |
  | `timeout` / `max_prompt_kb` / `max_output_tokens` | — | 默认 600s（review 1200s）/ 400 / 16000 |
  | `extra_headers` | — | 可选，如 OpenRouter 的 `HTTP-Referer` / `X-Title` |

  `[network]` 代理配置沿用，作用于 API 请求。`doctor` 改为：探测 `base_url` 连通 → 用最小 prompt 真实调用一次并校验 JSON。
- `runner.py` 与 CLI runner 相关配置、`AI314_CONTRIBUTE` 环境变量废弃；`AI314_LESSONS`、`AI314_HEADLESS` 保留。

## 5. 约束

- §3：每个模块 ≤300 行、函数 ≤50 行；`review.py` 若超限按"worktree/git"与"prompt/校验"拆分。
- 仓库约定：只用 Python 标准库（`sqlite3`、`tomllib`）；平台差异只写在 `platforms/<平台>/adapter.py`；`dist/` 不手改。
- §14 与反目标：DB 与报告只在 `~/.ai314/data/`；`evidence.excerpt` 去业务化；模型调用只经 API（无工具）；密钥只从环境变量 / `env_file` 读取，不写日志、不进 DB；提交到仓库的只有 `content/` 改动。
- hook 必须立即返回（fork 后台），后台异常只记日志。
- 并发：多个会话同时结束 → SQLite WAL + 抢占式状态更新；审查同时只允许一个 `open`。

## 6. 公开接口变更清单（待用户确认）

| 接口 | 变更 |
|---|---|
| CLI `ai314-lessons` | 新增 `reflect [--session ID]`、`review [--list\|--abandon ID]`、`feedback add`、`backfill --since`；删除 `distill`、`contribute`；`status` / `doctor` 输出改为基于 DB |
| Claude hooks | 新增 `SessionEnd`（复盘）；`SessionStart` 增加补漏复盘；`Stop` 改为只登记 |
| Antigravity hooks | `SessionStart` 增加补漏复盘；`Stop` 改为只登记 |
| 配置 `config.toml` | 见 4.8：`[agent]` 废弃 → `[llm]`；`[lessons]` 键调整 |
| 环境变量 | 新增 `AI314_LLM_PROTOCOL/BASE_URL/MODEL/API_KEY_ENV/ENV_FILE`、`AI314_REFLECT_MODEL`、`AI314_REVIEW_MODEL`；废弃 `AI314_CONTRIBUTE` |
| 数据文件 | `data/lessons/*.jsonl`、`projects.json`、项目 `.ai314/inbox.jsonl` 废弃 → `data/ai314.db`、`data/reviews/`、`data/calibration/` |
| 技能 | 新增 `ai314:lessons-review`；`ai314:contribute`、`ai314:extract-stack` 中"读全局库 JSONL"改为读 DB（`ai314-lessons status --json`） |
| 宪法"项目经验"段 | 不变（项目 `lessons.md` 格式与位置不变） |

## 7. docs/base 影响清单

无（AI314 仓库未建 `docs/base/`）。README 的 lessons 段落与 CHANGELOG 需同步更新。

## 8. 测试策略（TDD 2/8，`tests/`）

- DB：建表、JSONL 迁移（含 `.bak`）、两个进程并发写 `sessions` 不丢不重。
- 登记：Claude / Antigravity 夹具 transcript → `sessions` 与摩擦特征正确；`AI314_HEADLESS=1` 时不登记。
- 复盘：值得复盘判定（编辑 / 纠正 / 短问答）；`llm` 用桩返回合法 JSON / 空数组 / 非法 JSON / 网络错误 → 分别 `done` / `done(0 条)` / `failed` / `failed` 且可重试；同一会话不重复复盘；补漏只挑超过 30 分钟的非当前会话。
- 观察池：同义合并累计、各层晋级门槛（L0 门槛与"L0 无快速通道"必须覆盖）、快速通道、过期。
- API 客户端：OpenAI 兼容与 Anthropic 两种协议用本地 HTTP 桩验证请求体、鉴权头、代理生效、超时与 401/429/5xx 分类；密钥不出现在日志。
- 审查：写入路径越界被拒；`make check` 失败重试 1 次后放弃并清理 worktree；成功后报告与 `review_items` 落库；用户当前分支不被切换。
- 反馈与合入：`feedback add` 落库；`publish=merge` 与 `pr` 两条路径（git / gh 用临时仓库与桩）。
- 适配器：两端 hooks.json 包含正确事件与命令。

## 9. 留给实现者的判断

- 超长会话压缩：建议按轮保留用户消息全文，AI 回复与工具输出截断，总量上限约 150KB；超限时保留首尾与摩擦特征集中的轮次。
- 同义合并的具体算法（文本相似度阈值 vs. 让模型给 `same_as`）。
- `principle` 注入审查 prompt 的条数与去重方式。
- `status` 输出的具体排版。

## 10. 执行方式

规模较大（DB、复盘、观察池、审查、技能、迁移、校准），推荐子代理驱动执行；4.7 的"建标准答案"与"对比校准"需要用户参与，放在当前会话执行。建议顺序：DB 与迁移 → 登记与复盘 → 观察池 → 标准答案（用户确认）→ 回放与校准 → 审查融合 → 技能与反馈 → 首次审查。
