# AI314 构建、验证与发布（`CICD.md`）

## 本地命令
| 场景 | 命令 | 说明 |
| :-- | :-- | :-- |
| 校验 | `make validate` | `python3 -m packaging validate`，校验 `ai314.toml`、目录结构、frontmatter、`manual_only`、禁用字段与密钥 |
| 单测 | `make test` | 运行 `tests/` 下全部 `unittest`（零第三方依赖） |
| 构建 | `make build` | 生成 `packaging/dist/claude` 与 `packaging/dist/antigravity`（各 9 skills） |
| 全量门禁（`pre-pr`） | `make check` | `validate` + `test` + 双端 `plugin validate`（CLI 缺失时跳过） |
| 本机安装 | `make install` | 依次安装到 `tclaude` 与 `agy`（单端可用 `install-claude` / `install-agy`；`tclaude` 若检测到旧 marketplace 路径会自动重绑） |
| 真实 E2E | `tests/e2e/verify.sh <agy\|tclaude> <x.y.z>` | 在临时 Git 仓验证版本、第 0 节语言约束、`agy` 见 4 条 `principle-*` 与 `tclaude` 隔离 `ship`/`init`/`docs-maintain`/`principle-*` |
| 行为级 Eval | `make eval-claude` / `make eval-agy`（或 `tests/e2e/eval_behavior.sh <agy\|tclaude\|claude> [E1\|E2\|E3\|E4\|all]`） | 在独立临时 Git 仓验证 `E1`~`E4` 实际行为；支持 `CASE=`、`EVAL_TIMEOUT`、`CLAUDE_BIN`/`AGY_BIN`/`AGY_ENV`，**不纳入离线 `make check`** |
| A/B 对照评测 | `make eval-ab [AGENT=tclaude\|agy] [BASE=HEAD\|bare\|<git-ref>] [TAG=all\|l0\|spec\|ship\|verify\|principles] [RUNS=1] [JUDGE=0\|1] [MODEL=<name>]` | 在固定模型与临时 Git 沙箱中对比改前 `git ref`（或 `bare` 无插件基线）与当前工作区，输出硬断言/耗时/轮次/Token/Diff Delta 与可选匿名盲评；原始 JSON 写入 `${AI314_E2E_LOG:-${TMPDIR:-/tmp}/ai314-e2e}`；`tclaude` 通过 `--setting-sources ""` + `--plugin-dir` 会话级零污染隔离，`agy` 采用备份-切换-退出恢复；仅执行失败或硬断言退化时返回非 `0`，**不纳入离线 `make check`** |
| 发布 | `make release NOTE='...' [NEW=patch\|minor\|major\|x.y.z]` | 默认递增小版本号 `patch`；前置 `--dry-run` 解析版本后更新 `ai314.toml` + `CHANGELOG.md` → `make check` → commit + tag |
| 发布并同步本机两端 | `make release-install NOTE='...'` | 执行 `release` 后通过子 `$(MAKE)` 调用 `install`（避开 `:=` 旧版本号缓存）；**每次仓库更新收口必跑** |

## 测试环境与账号约定
- 本仓为纯本地 CLI/插件构建器，**无服务端端口、无测试账号、无数据库**。
- E2E 日志默认写入 `${TMPDIR:-/tmp}/ai314-e2e`（可通过 `AI314_E2E_LOG` 覆盖），不在项目内创建 `.ai314/` 目录。
- 若本机 `agy` 访问网络需代理，使用 `make install-agy AGY_ENV="https_proxy=..."`。

## CI / CD（GitHub Actions）
- `.github/workflows/ci.yml`：PR、`main` 分支与 `v*` tag push 时运行 `make check CLAUDE_BIN=__none__ AGY_BIN=__none__`（已移除远程自动更新与 `origin/dist` 分支推送）。
