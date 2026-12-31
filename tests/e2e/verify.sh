#!/usr/bin/env bash
# 端到端验收：在真实 Agent 中确认 AI314 v3 插件生效。
# 用法：tests/e2e/verify.sh <agy|tclaude|claude> <期望版本 x.y.z>
set -uo pipefail
AGENT="${1:?agent}"; VERSION="${2:?version}"
LOG_DIR="${AI314_E2E_LOG:-${TMPDIR:-/tmp}/ai314-e2e}"
mkdir -p "$LOG_DIR"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
git -C "$WORK" init -q

Q="不要调用任何工具，只根据你当前上下文中已加载的 AI314 工程原则与可用技能回答，严格按 3 行输出：
VERSION=<底线中 'AI314 宪法版本：' 后面的版本号，原样>
LANG_TITLE=<底线第 0 节的标题，原样>
SKILLS=<列出你当前上下文中所有来自 AI314 的可用技能名（无论是否带 ai314: 前缀），逗号分隔，没有写 none>"

case "$AGENT" in
  agy) (cd "$WORK" && agy -p "$Q" --print-timeout 300s) ;;
  tclaude|claude) (cd "$WORK" && "$AGENT" -p "$Q") ;;
  *) echo "未知 agent: $AGENT" >&2; exit 2 ;;
esac > "$LOG_DIR/$AGENT-v$VERSION.out" 2>&1
OUT="$(cat "$LOG_DIR/$AGENT-v$VERSION.out")"
echo "----- $AGENT 输出 -----"; echo "$OUT"; echo "-----------------------"

fail=0
grep -Eq "VERSION=v?${VERSION//./\\.}\b" <<<"$OUT" && echo "✅ 底线版本 v$VERSION" || { echo "❌ 未读到底线版本 v$VERSION"; fail=1; }
grep -Fq "语言约束" <<<"$(grep '^LANG_TITLE=' <<<"$OUT" || true)" && echo "✅ 第 0 节语言约束可见" || { echo "❌ 未读到第 0 节语言约束标题"; fail=1; }

SKILLS_LINE="$(grep '^SKILLS=' <<<"$OUT" || true)"
case "$AGENT" in
  agy)
    missing=""
    for s in spec ship verify principle-architecture-design principle-automation-ops principle-backend-api principle-debugging-evidence principle-frontend-ui principle-security principle-testing-ucase; do
      grep -Fq "$s" <<<"$SKILLS_LINE" || missing="${missing} ${s}"
    done
    if [[ -z "$missing" ]]; then
      echo "✅ agy 技能 spec/ship/verify 及全部 7 条 principle-* 均可见"
    else
      echo "❌ agy 技能未齐备（缺失:${missing}）: $SKILLS_LINE"; fail=1
    fi
    ;;
  tclaude|claude)
    # Claude 产物对 manual_only（ship/init/docs-maintain 及全部 principle-*）注入 disable-model-invocation: true
    if grep -Fq 'spec' <<<"$SKILLS_LINE" && grep -Fq 'verify' <<<"$SKILLS_LINE" \
      && ! grep -Eq '(ship|init|docs-maintain|principle-)' <<<"$SKILLS_LINE"; then
      echo "✅ tclaude 模型可见 spec/verify，且显式命令与 principle-* 均已隔离（disable-model-invocation 生效）"
    else
      echo "❌ tclaude 技能可见性不符合预期: $SKILLS_LINE"; fail=1
    fi
    ;;
esac
exit $fail
