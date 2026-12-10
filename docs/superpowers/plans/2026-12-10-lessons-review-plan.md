# Lessons Review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 lessons loop 从"关键词信号 → 便宜模型提炼 → JSONL → 机械回流"改造为"会话结束强模型复盘 → SQLite 观察池（分层门槛）→ 强模型审查融合 → 人确认 → 合入 / PR"。

**Architecture:** 运行时仍在 `platforms/_common/lessons/`（随插件分发、两端 hook 共用）。新增 `db.py`（SQLite）、`llm.py`（直连模型 API）、`reflect.py`（单会话复盘）、`pool.py`（观察池）、`backfill.py`（历史会话回放）、`review.py` + `gitops.py`（审查分支），删除 `distill.py`、`contribute.py`、`runner.py`、`sampler.py` 及全局 JSONL 代码。

**Tech Stack:** Python 3.11+ 标准库（`sqlite3`、`urllib.request`、`tomllib`、`unittest`）；git、gh CLI。

**Spec:** `docs/superpowers/specs/2026-12-10-lessons-review-design.md`

## Global Constraints

- 只用 Python 标准库；单文件 ≤300 行、单函数 ≤50 行（§3）；平台差异只写 `platforms/<平台>/adapter.py`；`dist/` 不手改。
- 先写失败测试（`tests/`，`unittest`），提交前 `make check` 全绿；Conventional Commits，结尾附 `Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>`。
- hook 立即返回（沿用 `cli._detach` fork）；后台异常只 `paths.log`；`AI314_HEADLESS=1` 时所有 hook 子命令直接返回 0。
- 密钥只从 `api_key_env` 指定的环境变量或 `env_file` 中该变量读取；不写日志、不进 DB、不进仓库。
- DB 路径 `paths.data_dir(env) / "ai314.db"`；报告 `data/reviews/<branch>.md`；校准 `data/calibration/`。
- 表名、字段名、状态枚举严格照 spec 4.2（spec B 依赖）。
- 分层门槛默认值照 spec 4.4 表：L0 总分 ≥9 且证据/通用性/可执行 =2、来源项目 ≥3 且技术栈 ≥2、无快速通道；stack/mode 总分 ≥7 且（count ≥3 或项目 ≥2），critical+证据 =2 快速通道；new-stack 项目 ≥2 且累计 ≥5；project 永不晋级；observing 60 天无新证据 → expired。
- LLM 默认：`protocol=openai`、`base_url=https://openrouter.ai/api/v1`、`model=deepseek/deepseek-v4-flash`、`api_key_env=OPENROUTER_API_KEY`、`timeout` reflect 600 / review 1200、`max_prompt_kb=400`、`max_output_tokens=16000`。
- 宪法 `content/L0-constitution/AGENTS.base.md` 每次审查净增 ≤5 行（脚本硬校验）。

## Review Focus

1. Antigravity 历史目录里混有 AI314 自己发起的无头提炼会话（首条用户消息以"你是 AI314 工程规范的经验提炼器"开头）→ backfill / 登记必须跳过，不能把自身 prompt 当经验来源。（Task 6 测试）
2. 模型返回被 ```json 围栏包裹、前后带解释文字、或截断的 JSON → 能剥离围栏解析；截断 / 非法 → `bad_output`，会话记 `failed` 可重试，绝不记 `done`。（Task 2、Task 4 测试）
3. hook 进程拿不到 shell 环境里的 `OPENROUTER_API_KEY` → 从 `env_file` 只解析该一个变量；两处都没有 → `auth` 错误、会话 `failed`，日志不含任何密钥片段。（Task 2 测试）
4. 两个会话同时结束 / 同时补漏同一会话 → 只有一个进程抢到 `pending→running`，另一个跳过。（Task 1、Task 4 测试）
5. 超长会话（>max_prompt_kb）→ 压缩后仍保留全部用户消息开头与失败工具输出，prompt 不超限。（Task 4 测试）

---

### Task 1: SQLite 存储与迁移（`db.py`）

**Files:**
- Create: `platforms/_common/lessons/db.py`
- Test: `tests/test_lessons_db.py`

**Interfaces:**
- Produces:
  - `connect(env=os.environ) -> sqlite3.Connection`：WAL、`busy_timeout=10000`、`row_factory=sqlite3.Row`、首次自动建表并执行 `migrate_legacy`。
  - `upsert_project(conn, pid: str, path: str, name: str) -> None`
  - `touch_session(conn, sid, platform, project_id, transcript, friction: dict, now: str) -> None`：不存在则插入（`reflect_status='pending'`），存在则更新 `last_active`、合并 `friction_json`（数值相加）。
  - `claim_session(conn, sid) -> bool`：`UPDATE sessions SET reflect_status='running' WHERE id=? AND reflect_status IN ('pending','failed')`，返回是否抢到。
  - `finish_session(conn, sid, status: str, error: str = "") -> None`：`done|skipped|failed`，写 `reflected_at`。
  - `migrate_legacy(conn, env) -> int`：导入 `data/lessons/*.jsonl`（`ok-defaults.jsonl` → `ok_defaults`，其余 → `candidates`，`status='observing'`，`owner` 取记录字段）、`data/projects.json` → `projects`；原文件改名为 `*.bak`；返回导入条数；无旧文件返回 0。
  - 表结构：spec 4.2 全部表，另加 `sessions.reflect_status` 允许值 `running`、`projects.stacks_json`（该项目 AGENTS.md 声明的 stack/mode 列表）、`reviews.pr_url`；`candidates.scores_json` 存 `{"evidence":0-2,"generality":0-2,"actionable":0-2,"novel":0-2,"cost":0-2}`。

- [ ] **Step 1: 写失败测试** `test_schema_created`（建表后 `sqlite_master` 含 spec 4.2 全部 9 张表）、`test_migrate_legacy`（夹具：`L0.jsonl` 2 行、`ok-defaults.jsonl` 1 行、`projects.json` 1 项 → candidates 2、ok_defaults 1、projects 1，原文件变 `.bak`，再次 connect 不重复导入）、`test_touch_merges_friction`（两次 touch `{"corrections":1}` → 2）、`test_claim_once_across_processes`（两个 `multiprocessing` 进程同时 claim 同一会话，恰好一个 True）。
- [ ] **Step 2:** `cd tests && PYTHONPATH=../build:.. python3 -m unittest test_lessons_db -v` → FAIL（无模块）
- [ ] **Step 3:** 实现 `db.py`。
- [ ] **Step 4:** 同上命令 → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): sqlite store with legacy jsonl migration"`

约束：§3、§14；自检：`make test`

### Task 2: 模型 API 客户端与配置（`llm.py`、`config.py`）

**Files:**
- Create: `platforms/_common/lessons/llm.py`
- Modify: `platforms/_common/lessons/config.py`（`[agent]` → `[llm]`，`[lessons]` 新键）
- Test: `tests/test_lessons_llm.py`；更新 `tests/test_lessons_paths.py` 等中引用旧配置键的用例

**Interfaces:**
- Produces:
  - `config.Config.llm_for(stage: str) -> dict`（stage ∈ `reflect|review`）：合并 `[llm]`、`[llm.<stage>]`、环境变量 `AI314_LLM_PROTOCOL/BASE_URL/MODEL/API_KEY_ENV/ENV_FILE`、`AI314_REFLECT_MODEL`/`AI314_REVIEW_MODEL`。
  - `config.Config.lessons` 新键：`review="manual"`、`publish="auto"`、`observe_days=60`、`review_min=3`、`backfill_dirs=["~/.tclaude/projects","~/.claude/projects","~/.gemini/antigravity-cli/brain"]`、`src`、`upstream`、`mode`；`promote` 子表 `{"L0":{...},"stack":{...},"new_stack":{...}}` 默认值照 Global Constraints。旧键 `distill_min/contrib_min/contribute` 与 `[agent]` 段出现时 warning。
  - `llm.LLMError(kind, detail)`，kind ∈ `network|auth|rate_limit|server|bad_output|no_key`。
  - `llm.ask_json(prompt: str, cfg, stage: str, env=os.environ, system: str = "") -> dict | list`：按 protocol 组请求（openai：`POST {base}/chat/completions`，`messages`、`max_tokens`、`temperature=0.2`、`response_format={"type":"json_object"}`；anthropic：`POST {base}/v1/messages`，`x-api-key`、`anthropic-version: 2023-06-01`），`[network]` 代理经 `urllib.request.ProxyHandler`；从回复文本剥离 ```json 围栏与首尾非 JSON 字符后 `json.loads`。HTTP 401/403→auth，429→rate_limit，5xx→server，URLError/超时→network。
  - `llm.api_key(conf: dict, env) -> str`：先 `env[api_key_env]`，否则读 `env_file` 中 `export? NAME=value`（去引号）的那一行；都无 → `LLMError("no_key")`。

- [ ] **Step 1: 写失败测试**：本地 `http.server` 桩线程 —— `test_openai_request_shape`（断言路径、`Authorization: Bearer k`、body.model）、`test_anthropic_request_shape`、`test_fenced_json_parsed`（回复 "说明\n```json\n{\"a\":1}\n```" → `{"a":1}`）、`test_truncated_json_bad_output`、`test_status_classification`（401/429/503）、`test_key_from_env_file_only_named_var`（env_file 含两个变量，只取指定的；日志文件不含 key）、`test_no_key`、`test_stage_model_override`（`AI314_REVIEW_MODEL` 只影响 review）、`test_legacy_keys_warn`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** 运行 → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): direct model api client with provider config"`

约束：§5 仅标准库、§14；自检：`make test`

### Task 3: 会话登记与 hooks（`cli.py`、两端 adapter）

**Files:**
- Modify: `platforms/_common/lessons/cli.py`（`capture` 改为登记；新增子命令骨架 `end`、`sweep`、`reflect`、`backfill`、`review`、`feedback`、`sessions`，后几个在各自任务实现，此处只注册并转发到 `commands.py`）
- Modify: `platforms/_common/lessons/hookio.py`（`HookInput` 增加 `reason: str = ""`）
- Modify: `platforms/claude/adapter.py`、`platforms/antigravity/adapter.py`
- Delete: `platforms/_common/lessons/inbox.py` 中 inbox/defer 逻辑（保留 `file_lock`，移入 `paths.py` 或新 `locks.py`）
- Test: `tests/test_lessons_core.py`（改写 capture 用例）、`tests/test_adapters.py`

**Interfaces:**
- Consumes: `db.connect/upsert_project/touch_session`；`signals.extract`；`transcript.read`。
- Produces:
  - `capture`（Stop）：增量读 transcript（偏移存 `sessions.friction_json["_offset"]`，跨读状态存 `["_sess"]`），`signals.extract` 结果按 kind 计数累加进 friction（`corrections/rework/tool_fail/test_flip/ok`），另累加 `edits`（call 事件中带 path 的数量）、`user_turns`。不再写 inbox、不再触发提炼。
  - `end`（Claude `SessionEnd`）：先执行一次 capture 登记，再 `reflect.run_session(sid, env)`（Task 4）。
  - `sweep`（两端 `SessionStart`）：对当前项目 `reflect_status IN ('pending','failed')`、`last_active` 早于 30 分钟、`id != 当前会话` 的会话逐个 `reflect.run_session`；失败会话受 `backoff.blocked("reflect")` 约束。
  - Claude hooks.json：`Stop` → `capture --platform claude`；新增 `SessionEnd` → `end --platform claude`；`SessionStart` 追加一条 `sweep --platform claude`（与原 session-start 并列）。Antigravity：`Stop` 不变；`SessionStart` 追加 `sweep --platform antigravity`（同样 `>/dev/null 2>&1; echo '{}'`，timeout 5）。

- [ ] **Step 1: 写失败测试**：`test_capture_registers_session`（夹具 `claude.jsonl` → sessions 1 行，friction corrections=1、edits≥1，二次调用不重复计数）、`test_capture_headless_noop`、`test_adapter_claude_hooks`（含 SessionEnd/SessionStart sweep）、`test_adapter_agy_sweep`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** `make test` → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): register sessions in sqlite and add SessionEnd/sweep hooks"`

约束：§4 hooks 属公开接口（已在 spec 6 列出）；hook 必须 fork 后台；自检：`make check`

### Task 4: 单会话复盘（`reflect.py`、`condense.py`）

**Files:**
- Create: `platforms/_common/lessons/condense.py`、`platforms/_common/lessons/reflect.py`
- Modify: `platforms/_common/lessons/store.py`（删除全局 JSONL 函数，保留 lessons.md 读写；新增 `upsert(path, archive, cand: dict, today) -> None` 按标题合并累加）
- Delete: `distill.py`、`runner.py`、`sampler.py`、`netcheck.py`（doctor 改用 llm；若仍需代理探测，只保留 `child_env` 等被 llm 复用部分）
- Test: `tests/test_lessons_reflect.py`；删除 `test_lessons_distill.py`、`test_lessons_runner.py`

**Interfaces:**
- Consumes: `db.*`、`llm.ask_json`、`transcript.read`、`pool.add_candidate`（Task 5，本任务先用 Task 5 签名，Task 5 前以简单插入实现并在 Task 5 替换——**执行时 Task 4 与 Task 5 由同一实现者连续完成**）。
- Produces:
  - `condense.render(events: list[Event], limit_kb: int) -> str`：按轮输出 `[U] 用户全文`、`[A] 回复截断 600 字`、`[T] 工具名 参数摘要 80 字`、失败结果末尾 300 字；超限时保留首 30% / 尾 30% 轮次和含失败/纠正的轮次，中间以 `…省略 N 轮…` 代替。
  - `reflect.worth(friction: dict) -> bool`：`edits>0` 或 corrections/rework/tool_fail/test_flip 任一 >0 → True；否则 `user_turns>=3` → True；其余 False。
  - `reflect.run_session(sid: str, env) -> str`：`claim_session` 失败 → `"busy"`；不值得 → `skipped`；读全量 transcript、解析项目启用 stack（`AGENTS.md` `<!-- AI314:BEGIN -->`…`END` 块中的 `ai314:stack-*`/`mode-*`）、拼 prompt、`llm.ask_json(..., "reflect")`；输出 schema `{"candidates":[{title,scene,symptom,fix,rule,owner,severity,scores{5维},score_notes,evidence:[{turn_ref,excerpt}],same_as?}],"ok_patterns":[{question_type,suggest}]}`；校验 owner 合法（`L0|project|stack-*|mode-*|new-stack:*`，stack/mode 必须是已存在目录）后交 `pool.add_candidate`，并把全部候选 `store.upsert` 进项目 `docs/ai314/lessons.md`，同时 `upsert_project` 写入 `stacks_json`；LLMError → `finish_session(failed, kind)` + `backoff.fail("reflect", kind)`；成功 → `done`。
  - prompt 常量 `REFLECT_PROMPT`：含 spec 4.4 定层规则与 5 维打分标准、"没有就输出空数组"、3 正例 3 反例（反例取 spec 第 1 节两条次品 + "把正常提问误当纠正"）。

- [ ] **Step 1: 写失败测试**：`test_worth`（三种）、`test_condense_limit_keeps_user_and_failures`（Review Focus 5）、`test_run_session_done`（llm 桩返回 1 候选 → candidates 1 行、lessons.md 有该条、status done）、`test_run_session_empty_is_done`、`test_run_session_bad_output_failed`（Review Focus 2）、`test_run_session_no_key_failed`、`test_invalid_owner_dropped`、`test_claim_prevents_double`（Review Focus 4）。llm 桩：`unittest.mock.patch("lessons.llm.ask_json")`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** `make test` → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): reflect each ended session with a strong model"`

约束：§3（prompt 常量过长可放 `prompts.py`）、§12 失败不吞；自检：`make check`

### Task 5: 观察池与分层门槛（`pool.py`）

**Files:**
- Create: `platforms/_common/lessons/pool.py`
- Test: `tests/test_lessons_pool.py`

**Interfaces:**
- Consumes: `db.connect`、`config.lessons["promote"]`、`config.lessons["observe_days"]`。
- Produces:
  - `pool.add_candidate(conn, cand: dict, project_id: str, session_id: str, today: str) -> int`：同 owner 中 status ∈ observing/recommended 且（`cand["same_as"]` 等于其 id，或规范化标题+规则的 `difflib.SequenceMatcher` 比值 ≥0.8）→ 合并：`count+1`、追加 evidence、各维取最大、更新 `last_seen`；否则新建 `observing`。返回 candidate id。合并后调用 `promote(conn, cid, cfg)`。
  - `pool.promote(conn, cid, cfg) -> str`：按 Global Constraints 分层门槛判定，返回新状态。L0 "技术栈 ≥2" 以各来源项目 `projects.stacks_json` 的并集计数（无声明的项目各算一种独立栈）。
  - `pool.expire(conn, today: str, days: int) -> int`
  - `pool.add_ok(conn, question_type, suggest, project_id) -> None`：同类累加；项目 ≥2 且累计 ≥5 → recommended。

- [ ] **Step 1: 写失败测试**：`test_merge_by_similarity`、`test_merge_by_same_as`、`test_stack_promote_by_count`、`test_stack_fast_track_critical`、`test_L0_needs_three_projects_two_stacks`、`test_L0_no_fast_track`、`test_project_never_promotes`、`test_new_stack_threshold`、`test_expire_60_days`、`test_ok_defaults_promote`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现（并把 Task 4 中的临时插入替换为 `pool.add_candidate`）。
- [ ] **Step 4:** `make test` → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): observation pool with tiered promotion"`

约束：§3；自检：`make test`

### Task 6: 历史会话回放与会话列表（`backfill.py`）

**Files:**
- Create: `platforms/_common/lessons/backfill.py`
- Modify: `platforms/_common/lessons/commands.py`（`backfill`、`sessions`、`reflect --session` 分发）
- Test: `tests/test_lessons_backfill.py`

**Interfaces:**
- Consumes: `db.*`、`reflect.run_session`、`transcript.read`、`signals.extract`、`paths.project_root/project_id`。
- Produces:
  - `backfill.discover(dirs: list[str], since_days: int, env) -> list[tuple[platform, sid, transcript, cwd]]`：Claude 目录取 `*/*.jsonl`（mtime 在窗口内），cwd 取首个含 `cwd` 字段的记录；Antigravity 取 `brain/*/.system_generated/logs/transcript_full.jsonl`，cwd 依次取：各项目 `.ai314/state.json` 中 offsets 键对应的项目、transcript 中工具调用路径最常见的 git 仓库根；取不到 → 跳过。首条用户消息以"你是 AI314 工程规范的经验提炼器"开头或 cwd 位于临时目录（`/tmp`、`/private/var/folders`）→ 跳过。
  - `backfill.run(since_days: int, env, reflect: bool = True, workers: int = 4) -> dict`：登记全部（同 capture 统计 friction），`reflect=True` 时对 pending 会话并发 `run_session`（`ThreadPoolExecutor`），返回 `{"found","registered","skipped","reflected","failed"}`。
  - CLI：`ai314-lessons backfill --since 14 [--no-reflect] [--workers 4]`；`ai314-lessons sessions [--since 14]`：表格输出 `日期 | 平台 | 项目名 | 用户轮数 | 摩擦 | 复盘状态 | 候选数 | 首条用户消息前 40 字`。

- [ ] **Step 1: 写失败测试**：`test_discover_claude_and_agy`（临时目录造两端夹具 + 一个自身提炼会话 + 一个 /tmp 会话 → 只返回 2 个，Review Focus 1）、`test_run_registers_and_reflects`（llm 桩）、`test_sessions_lists`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** `make test` → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): backfill historical sessions and list sessions"`

约束：§3；自检：`make test`

### Task 7: 审查融合（`review.py`、`gitops.py`）

**Files:**
- Create: `platforms/_common/lessons/gitops.py`（由 `contribute.py` 中 `_run/_gh/_worktree/_cleanup/_push/_upstream_url` 迁移）、`platforms/_common/lessons/review.py`
- Delete: `platforms/_common/lessons/contribute.py`；`tests/test_lessons_contrib.py` 中仍适用的 git/gh 用例迁到 `tests/test_lessons_review.py`
- Test: `tests/test_lessons_review.py`

**Interfaces:**
- Consumes: `db.*`、`llm.ask_json(..., "review")`、`pool` 状态。
- Produces:
  - `gitops.worktree(src: Path, branch: str, cfg, env) -> Path`、`gitops.cleanup(src, wt, branch, env, keep_branch: bool)`、`gitops.push_branch(wt, branch, cfg, env) -> tuple[head, remote]`、`gitops.can_push(cfg, env) -> bool`、`gitops.run(argv, env, cwd=None, timeout=120) -> str`（失败抛 `gitops.GitError`）。
  - `review.create(env, force: bool = False) -> str | None`：前置检查（src 为 AI314 仓库、无 open review、recommended ≥ `review_min` 或存在快速通道；`force` 跳过数量门槛）；分支 `lessons/review-YYYYMMDD[-n]`；worktree 保留到合入 / 放弃（**不同于旧 contribute 的用后即删**），路径 `data/worktrees/<branch 中 / 换 _>`；prompt 含 `content/` 全部 `.md` 全文、recommended 候选（含 evidence 摘要与来源项目匿名 id）、最近 50 条 `feedback.principle`；超 `max_prompt_kb` 按 owner 分批；输出 `{"items":[{cluster_title,decision,target_path,target_anchor,rationale,candidate_ids}],"files":[{path,content}],"title":""}`；校验 path 在 `content/` 下、宪法净增 ≤5 行；`make check CLAUDE_BIN=__none__ AGY_BIN=__none__` 失败回喂一次；commit `feat(lessons): review YYYYMMDD — <title>`；写 `reviews`（status open、machine=hostname）、`review_items`（`final_decision=decision`）、候选置 `in_review`；生成报告（结构照 spec 4.5 第 5 点，宪法改动置顶）。返回分支名。
  - `review.list_open(env) -> list[dict]`、`review.abandon(branch, env) -> None`（候选回 recommended、删 worktree 与分支）。
  - `reflect` 结束后若 `lessons.review == "auto"` 则后台 `review.create`。

- [ ] **Step 1: 写失败测试**（临时 git 仓库模拟 AI314：helpers 造最小 content + Makefile `check:` 目标）：`test_create_branch_and_report`、`test_path_escape_rejected`、`test_constitution_growth_limit`、`test_check_fail_retry_then_abandon`、`test_user_branch_untouched`、`test_no_open_duplicate`、`test_abandon_restores`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** `make test` → PASS
- [ ] **Step 5:** `git commit -m "feat(lessons): strong-model review branch with report"`

约束：§3（review.py 超 300 行则把 prompt/报告拆到 `report.py`）；自检：`make check`

### Task 8: 反馈、合入与技能（`feedback.py`、`content/tools/lessons-review`）

**Files:**
- Create: `platforms/_common/lessons/feedback.py`、`content/tools/lessons-review/SKILL.md`
- Modify: `commands.py`（`review --list|--create|--abandon B|--publish B`、`feedback add`）、`content/tools/contribute/SKILL.md`、`content/tools/extract-stack/SKILL.md`（读全局库改为 `ai314-lessons status`/`sessions`）
- Test: `tests/test_lessons_feedback.py`

**Interfaces:**
- Produces:
  - `feedback.add(item_id: int, verdict: str, comment: str, principle: str, final_decision: str | None, env) -> None`
  - `feedback.publish(branch: str, env, mode: str | None = None) -> str`：mode 取参数或 `lessons.publish`（`auto` → `gitops.can_push` ? merge : pr）。merge：worktree 内 fetch、rebase `origin/main`、`make check`、`git push <upstream> HEAD:main`；pr：`gitops.push_branch` + `gh pr create --base main`，正文含条款摘要、`final_decision` 统计、匿名证据表（项目 id | 次数），含宪法改动时 `--draft`。按 `final_decision` 回写候选：add/merge/relayer → adopted，reject → rejected，defer → observing；`reviews` 置 merged、写 `merged_sha` 或 PR URL（新增列 `pr_url`）；清理 worktree。返回 sha 或 URL。
  - CLI `ai314-lessons review --publish <branch> [--mode merge|pr]`。
  - 技能 `lessons-review`：frontmatter `name: lessons-review`、description "当需要审阅 AI314 经验审查分支、对自动提炼的规范改动给出同意/修改意见并合入时使用。"；正文步骤照 spec 4.6（宪法条目必须逐条明确确认）。

- [ ] **Step 1: 写失败测试**：`test_feedback_updates_final_decision`、`test_publish_pr_path`（gh 桩脚本记录参数，断言 `--draft` 仅在含宪法时出现、正文无项目名）、`test_publish_merge_path`（本地 bare upstream，断言 main 前进、用户检出未动）、`test_status_writeback`。
- [ ] **Step 2:** 运行 → FAIL
- [ ] **Step 3:** 实现。
- [ ] **Step 4:** `make check` → PASS（含新技能 frontmatter 校验）
- [ ] **Step 5:** `git commit -m "feat(lessons): feedback, publish and lessons-review skill"`

约束：§4 CLI 已在 spec 6 列出；自检：`make check`

### Task 9: 收尾清理与文档

**Files:**
- Modify: `cli.py`（`status`、`doctor` 基于 DB 与 llm：doctor 用最小 prompt 真实调用 `llm.ask_json` 校验 `{"ok":1}`）、`README.md` lessons 段、`CHANGELOG.md`（Unreleased）、`content/L0-constitution/AGENTS.base.md` 不改
- Test: 既有测试全绿；`tests/e2e` 如引用旧命令同步更新

- [ ] **Step 1:** 删除残留引用（`grep -rn "distill\|contribute\.\|runner\.\|inbox\." platforms tests` 只剩技能名 `contribute`）。
- [ ] **Step 2:** `make check` → PASS
- [ ] **Step 3:** `git commit -m "chore(lessons): drop legacy pipeline, update status/doctor and docs"`

### Task 10: 真实回放、校准与首次审查 PR（当前会话执行，真实数据）

- [ ] **Step 1:** `make install`；`~/.ai314/config.toml` 写 `[llm] env_file = "~/.env"`（其余用默认 OpenRouter + deepseek-v4-flash），删除旧 `[agent]` 段；`ai314-lessons doctor` → ok。
- [ ] **Step 2:** 标准答案：执行者直接阅读最近 14 天原始会话，写 `~/.ai314/data/calibration/gold-20261210.md`（每条：规则、归属层、证据会话 id、理由），并在汇报中请用户事后确认。
- [ ] **Step 3:** `ai314-lessons backfill --since 14` → 记录统计；`ai314-lessons sessions --since 14` 能列出最近两周会话（验收①）。
- [ ] **Step 4:** 对比回放候选与标准答案，写 `calibration/report-20261210.md`（漏报 / 误报 / 调整）；必要时调 prompt 正反例或门槛（改代码需补测试并提交），对失败 / 关键会话 `reflect --session` 重跑，最多 2 轮。
- [ ] **Step 5:** `ai314-lessons review --create --force`（首次数据量少，允许强制）→ 审查分支与报告；执行者以 lessons-review 技能自审一遍报告。
- [ ] **Step 6:** `ai314-lessons review --publish <branch> --mode pr` → GitHub 上出现 PR（验收②）；记录 URL。不合入。
