# AI314 构建、验证与发布（`CICD.md`）

## 本地命令
| 场景 | 命令 | 说明 |
| :-- | :-- | :-- |
| 校验 | `make validate` | 校验 `ai314.toml`、`content/` 结构、frontmatter 与密钥 |
| 单测 | `make test` | 运行 `tests/` 下全部 `unittest`（零第三方依赖） |
| 构建 | `make build` | 生成 `dist/claude` 与 `dist/antigravity` |
| 全量门禁（`pre-pr`） | `make check` | `validate` + `test` + 双端 `plugin validate`（CLI 缺失时跳过） |
| 本机安装 | `make install` | 依次安装到 `tclaude` 与 `agy`（单端可用 `install-claude` / `install-agy`） |
| 真实 E2E | `tests/e2e/verify.sh <agy\|tclaude> <x.y.z>` | 在临时 Git 仓验证版本、第 0 节语言约束与 `spec`/`ship`/`verify` 可用性 |
| 发布 | `make release NEW=x.y.z NOTE='...'` | 更新 `ai314.toml` + `CHANGELOG.md` → `make check` → commit + tag |

## 测试环境与账号约定
- 本仓为纯本地 CLI/插件构建器，**无服务端端口、无测试账号、无数据库**。
- E2E 日志默认写入 `${TMPDIR:-/tmp}/ai314-e2e`（可通过 `AI314_E2E_LOG` 覆盖），不在项目内创建 `.ai314/` 目录。
- 若本机 `agy` 访问网络需代理，使用 `make install-agy AGY_ENV="https_proxy=..."`。

## CI / CD（GitHub Actions）
- `.github/workflows/ci.yml`：PR 与 `main` push 时运行 `make check CLAUDE_BIN=__none__ AGY_BIN=__none__`。
- `.github/workflows/release.yml`：`v*` tag 触发，校验通过后把 `dist/` 内容追加提交至 `origin/dist` 分支（供客户端 `auto-update` `pull --ff-only`，禁止强推重写历史）。
