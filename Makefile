# AI314 构建入口。规范真相在 content/，构建/平台适配/发布与产物收敛在 packaging/（packaging/dist/ 勿手改）。
SHELL := /bin/bash
PY ?= python3
BUILD := $(PY) -m packaging
DIST ?= packaging/dist
PLATFORMS ?= claude,antigravity
CLAUDE_BIN ?= tclaude
AGY_BIN ?= agy
# agy 访问网络需要代理时：make install-agy AGY_ENV="https_proxy=http://127.0.0.1:8118"
AGY_ENV ?=
AGY := env $(AGY_ENV) $(AGY_BIN)
NAME := $(shell sed -n 's/^name *= *"\(.*\)"/\1/p' ai314.toml | head -1)
VERSION := $(shell sed -n 's/^version *= *"\(.*\)"/\1/p' ai314.toml | head -1)

NEW ?= patch
CASE ?= all
AGENT ?= tclaude
BASE ?= HEAD
TAG ?= all
RUNS ?= 1
JUDGE ?= 0
MODEL ?=

.PHONY: help build validate test check verify-dist install install-claude install-agy _install _install-claude _install-agy uninstall release release-install clean eval-claude eval-agy eval-ab

help:
	@echo "make build | check | install | install-claude | install-agy | eval-claude | eval-agy | eval-ab | release NOTE='...' [NEW=patch|minor|major|x.y.z] | release-install NOTE='...' | clean"

validate:
	@$(BUILD) validate

build:
	@$(BUILD) build --out $(DIST) --platforms $(PLATFORMS)

test:
	@cd tests && PYTHONPATH=.. $(PY) -m unittest -q

# 产物校验：对应 CLI 不存在时跳过
verify-dist: build
	@if command -v $(CLAUDE_BIN) >/dev/null; then $(CLAUDE_BIN) plugin validate $(DIST) && $(CLAUDE_BIN) plugin validate $(DIST)/claude; else echo "跳过: 未找到 $(CLAUDE_BIN)"; fi
	@if command -v $(AGY_BIN) >/dev/null; then $(AGY) plugin validate --strict $(DIST)/antigravity; else echo "跳过: 未找到 $(AGY_BIN)"; fi

check: validate test verify-dist
	@echo "✅ check 通过 (v$(VERSION))"

# CC 系客户端：目录型 marketplace 原地加载 packaging/dist/claude；若旧绑定指向其他路径则先卸载重绑
# 内部安装目标（假定已完成 validate/test/build，供 install 与 release-install 复用，避免重复跑校验构建）
_install-claude:
	@DIST_ABS="$(abspath $(DIST))"; \
	MP_OUT="$$( $(CLAUDE_BIN) plugin marketplace list 2>/dev/null || true )"; \
	if printf '%s\n' "$$MP_OUT" | grep -q "$(NAME)"; then \
	  if printf '%s\n' "$$MP_OUT" | grep -Fq "$$DIST_ABS"; then \
	    $(CLAUDE_BIN) plugin marketplace update $(NAME); \
	  else \
	    echo "检测到 $(NAME) marketplace 路径已变更，正在重绑至 $$DIST_ABS"; \
	    $(CLAUDE_BIN) plugin uninstall $(NAME)@$(NAME) >/dev/null 2>&1 || true; \
	    $(CLAUDE_BIN) plugin marketplace remove $(NAME); \
	    $(CLAUDE_BIN) plugin marketplace add "$$DIST_ABS"; \
	  fi; \
	else \
	  $(CLAUDE_BIN) plugin marketplace add "$$DIST_ABS"; \
	fi
	@if $(CLAUDE_BIN) plugin list 2>/dev/null | grep -q "$(NAME)@$(NAME)"; then \
	  $(CLAUDE_BIN) plugin update $(NAME)@$(NAME); \
	else \
	  $(CLAUDE_BIN) plugin install $(NAME)@$(NAME); \
	fi
	@echo "✅ $(CLAUDE_BIN) 已安装 $(NAME) v$(VERSION)（新会话生效）"

# AGY 无 update 命令：卸载后重装
_install-agy:
	@$(AGY) plugin uninstall $(NAME) >/dev/null 2>&1 || true
	@$(AGY) plugin install "$(abspath $(DIST))/antigravity"
	@echo "✅ $(AGY_BIN) 已安装 $(NAME) v$(VERSION)"

_install: _install-claude _install-agy

install-claude: validate test build
	@$(MAKE) --no-print-directory _install-claude

install-agy: validate test build
	@$(MAKE) --no-print-directory _install-agy

install: validate test build
	@$(MAKE) --no-print-directory _install

uninstall:
	-@$(CLAUDE_BIN) plugin uninstall $(NAME)@$(NAME)
	-@$(CLAUDE_BIN) plugin marketplace remove $(NAME)
	-@$(AGY) plugin uninstall $(NAME)

# 发布：默认递增小版本号（patch）并更新 CHANGELOG → 全量校验 → 提交并打 tag
release: export AI314_RELEASE_NOTE := $(value NOTE)
release:
	@test -n "$$AI314_RELEASE_NOTE" || { echo "用法: make release NOTE='变更说明' [NEW=patch|minor|major|x.y.z]"; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "❌ 工作区不干净：请先提交内容改动，再发布版本"; exit 1; }
	@TARGET_VER="$$( $(BUILD) release "$(NEW)" "" --dry-run )" || exit 1; \
	! git rev-parse -q --verify "refs/tags/v$$TARGET_VER" >/dev/null || { echo "❌ tag v$$TARGET_VER 已存在"; exit 1; }; \
	$(BUILD) release "$(NEW)" "$$AI314_RELEASE_NOTE"
	@$(MAKE) --no-print-directory check || { \
	  git checkout -- ai314.toml; \
	  if git ls-files --error-unmatch CHANGELOG.md >/dev/null 2>&1; then git checkout -- CHANGELOG.md; else rm -f CHANGELOG.md; fi; \
	  echo "❌ check 失败，已回滚版本号与 CHANGELOG"; exit 1; }
	@TARGET_VER="$$(sed -n 's/^version *= *"\(.*\)"/\1/p' ai314.toml | head -1)"; \
	git add ai314.toml CHANGELOG.md && git commit -qm "chore(release): v$$TARGET_VER" && git tag "v$$TARGET_VER" && \
	echo "✅ 已发布 v$$TARGET_VER（commit + tag）。运行 make install 让本机两端加载新版本"

# 发布并同步安装本机双端：经子 make 调用 _install 重读新 $(VERSION) 并复用 release 已通过的 check/build 产物
release-install: release
	@$(MAKE) --no-print-directory _install || { echo "⚠️ release commit/tag 已完成，请单独重跑 make install"; exit 1; }

eval-claude:
	@CLAUDE_BIN="$(CLAUDE_BIN)" ./tests/e2e/eval_behavior.sh tclaude $(CASE)

eval-agy:
	@AGY_BIN="$(AGY_BIN)" AGY_ENV="$(AGY_ENV)" ./tests/e2e/eval_behavior.sh agy $(CASE)

eval-ab:
	@test "$(JUDGE)" = "0" -o "$(JUDGE)" = "1" || { echo "JUDGE 仅支持 0 或 1，当前值: $(JUDGE)" >&2; exit 2; }
	@JUDGE_FLAG=""; if [ "$(JUDGE)" = "1" ]; then JUDGE_FLAG="--judge"; fi; \
	MODEL_FLAG=""; if [ -n "$(MODEL)" ]; then MODEL_FLAG="--model"; fi; \
	CLAUDE_BIN="$(CLAUDE_BIN)" AGY_BIN="$(AGY_BIN)" AGY_ENV="$(AGY_ENV)" \
	  $(PY) tests/e2e/ab_eval.py --agent "$(AGENT)" --base "$(BASE)" --tag "$(TAG)" --runs "$(RUNS)" $$JUDGE_FLAG $$MODEL_FLAG $(if $(MODEL),"$(MODEL)",)

clean:
	rm -rf $(DIST)
