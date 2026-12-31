"""A/B 对照评测套件离线单元测试（零网络、零 LLM 调用）。"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, make_tree

from packaging import validate as pkg_validate
from tests.e2e import ab_cases, ab_eval, ab_report, ab_runner


def _make_trial(
    case_id: str,
    arm: str,
    *,
    tag: str = "spec",
    polarity: str = "positive",
    run_index: int = 1,
    passed: bool = True,
    exec_error: bool = False,
    duration_ms: float = 1000.0,
    num_turns: int = 1,
    total_tokens: int = 500,
    reply_chars: int = 100,
    diff_lines: int = 4,
    reply: str = "已按规范处理。",
    diff_text: str = "",
    summary: str = "ok",
    checks: dict[str, bool] | None = None,
) -> ab_runner.TrialResult:
    return ab_runner.TrialResult(
        case_id=case_id,
        tag=tag,
        polarity=polarity,
        arm=arm,
        run_index=run_index,
        passed=passed,
        exec_error=exec_error,
        error_reason="boom" if exec_error else "",
        summary=summary,
        checks=checks if checks is not None else {"ok": passed},
        diff_lines=diff_lines,
        changed_files=[],
        diff_text=diff_text,
        reply=reply,
        duration_ms=duration_ms,
        num_turns=num_turns,
        input_tokens=total_tokens - 50,
        output_tokens=50,
        total_tokens=total_tokens,
        reply_chars=reply_chars,
        model="fixed-model",
        cost_usd=0.01,
    )


class AbArtifactBuildTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_tree()
        self.tmp = Path(tempfile.mkdtemp(prefix="ai314-ab-ut-"))
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.email", "t@ai314.local"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Tester"], cwd=self.repo, check=True)
        # 拷贝真实 packaging 模块，使 git archive 导出的仓库可直接 build
        shutil.copytree(ROOT / "packaging", self.repo / "packaging", ignore=shutil.ignore_patterns("dist", "__pycache__"))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "v1.2.3"], cwd=self.repo, check=True)
        self.v1_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True, check=True
        ).stdout.strip()
        # 在工作区修改版本到 2.0.0 作为第二状态（未提交）
        toml = (self.repo / "ai314.toml").read_text(encoding="utf-8").replace("1.2.3", "2.0.0")
        (self.repo / "ai314.toml").write_text(toml, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ref_vs_workspace_build_isolation(self):
        base_dir = ab_runner.build_ref_artifact(self.repo, self.v1_sha, "claude", self.tmp)
        cand_dir = ab_runner.build_workspace_artifact(self.repo, "claude", self.tmp)
        base_meta = json.loads((base_dir / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        cand_meta = json.loads((cand_dir / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(base_meta["version"], "1.2.3")
        self.assertEqual(cand_meta["version"], "2.0.0")
        self.assertFalse((self.repo / "packaging/dist").exists())

    def test_invalid_git_ref_raises(self):
        with self.assertRaises(ValueError):
            ab_runner.validate_git_ref(self.repo, "nonexistent-ref-xyz")
        with self.assertRaises(ValueError):
            ab_runner.validate_git_ref(self.repo, "--bad-flag")


class AbCommandAndParsingTest(unittest.TestCase):
    def test_build_commands(self):
        pdir = Path("/tmp/fake-plugin")
        c_bare = ab_runner.build_agent_command("tclaude", "tclaude", "hi", plugin_dir=None, model="opus")
        self.assertIn("--setting-sources", c_bare)
        self.assertNotIn("--plugin-dir", c_bare)
        self.assertIn("--model", c_bare)
        self.assertIn("opus", c_bare)

        c_plug = ab_runner.build_agent_command("tclaude", "tclaude", "hi", plugin_dir=pdir)
        self.assertIn("--plugin-dir", c_plug)
        self.assertIn(str(pdir), c_plug)
        self.assertIn("--add-dir", c_plug)

        c_judge = ab_runner.build_agent_command("tclaude", "tclaude", "hi", plugin_dir=pdir, judge_mode=True)
        self.assertIn("--tools", c_judge)
        self.assertNotIn("--plugin-dir", c_judge)

        c_agy = ab_runner.build_agent_command("agy", "agy", "hi", model="neon", timeout=60)
        self.assertEqual(c_agy[-4:], ["--print-timeout", "55s", "--model", "neon"])

    def test_parse_tclaude_and_agy_json(self):
        tc_json = json.dumps({
            "type": "result",
            "subtype": "success",
            "is_error": False,
            "duration_ms": 4200,
            "num_turns": 3,
            "total_cost_usd": 0.05,
            "usage": {
                "input_tokens": 100,
                "cache_creation_input_tokens": 200,
                "cache_read_input_tokens": 300,
                "output_tokens": 50,
            },
            "modelUsage": {"claude-opus": {}},
            "result": "完成修复",
        })
        p_tc = ab_runner.parse_agent_output("tclaude", "log prefix\n" + tc_json, "", 0, 5000.0)
        self.assertFalse(p_tc.exec_error)
        self.assertEqual(p_tc.reply, "完成修复")
        self.assertEqual(p_tc.duration_ms, 4200.0)
        self.assertEqual(p_tc.num_turns, 3)
        self.assertEqual(p_tc.input_tokens, 600)
        self.assertEqual(p_tc.output_tokens, 50)
        self.assertEqual(p_tc.total_tokens, 650)
        self.assertEqual(p_tc.model, "claude-opus")

        agy_json = json.dumps({
            "status": "SUCCESS",
            "response": "验收通过",
            "duration_seconds": 2.5,
            "num_turns": 2,
            "usage": {"input_tokens": 400, "output_tokens": 40, "cache_read_tokens": 0, "total_tokens": 440},
        })
        p_agy = ab_runner.parse_agent_output("agy", agy_json, "", 0, 3000.0)
        self.assertFalse(p_agy.exec_error)
        self.assertEqual(p_agy.duration_ms, 2500.0)
        self.assertEqual(p_agy.total_tokens, 440)

    def test_parse_errors_and_timeout(self):
        p_to = ab_runner.parse_agent_output("tclaude", "", "timeout", 124, 180000.0)
        self.assertTrue(p_to.exec_error)
        self.assertIn("124", p_to.error_reason)

        p_bad = ab_runner.parse_agent_output("agy", "plain text crash", "stderr", 1, 100.0)
        self.assertTrue(p_bad.exec_error)
        self.assertEqual(p_bad.reply, "plain text crash")

        p_err_json = ab_runner.parse_agent_output(
            "tclaude",
            json.dumps({"is_error": True, "subtype": "error_during_execution", "result": "fail"}),
            "",
            0,
            200.0,
        )
        self.assertTrue(p_err_json.exec_error)


class AgyPluginSessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ai314-agy-sess-"))
        self.fake_installed = self.tmp / "installed-ai314"
        self.fake_installed.mkdir()
        (self.fake_installed / "marker.txt").write_text("orig", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_mock(self, plugins_list: list[dict]):
        calls: list[list[str]] = []

        def runner(cmd: list[str], env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
            calls.append(cmd)
            if cmd[1:4] == ["plugin", "list", "--json"]:
                return subprocess.CompletedProcess(cmd, 0, json.dumps(plugins_list), "")
            return subprocess.CompletedProcess(cmd, 0, "", "")

        return calls, runner

    def test_restore_on_normal_and_exception(self):
        plugins = [{"name": "ai314", "enabled": True, "path": str(self.fake_installed)}]
        calls, runner = self._make_mock(plugins)
        with self.assertRaises(RuntimeError):
            with ab_runner.AgyPluginSession(run_cmd=runner) as sess:
                sess.activate(None)
                sess.activate(self.tmp / "cand")
                raise RuntimeError("mid-run failure")
        # 最后一次 install 必须从备份目录恢复
        installs = [c for c in calls if c[1:3] == ["plugin", "install"]]
        self.assertEqual(len(installs), 2)
        self.assertIn("ai314-agy-bak-", installs[-1][3])
        self.assertFalse(any(c[1:3] == ["plugin", "disable"] for c in calls))

    def test_restore_disabled_state(self):
        plugins = [{"name": "ai314", "enabled": False, "path": str(self.fake_installed)}]
        calls, runner = self._make_mock(plugins)
        with ab_runner.AgyPluginSession(run_cmd=runner) as sess:
            sess.activate(self.tmp / "cand")
        self.assertEqual(calls[-1][1:4], ["plugin", "disable", "ai314"])

    def test_not_originally_installed_uninstalls_only(self):
        calls, runner = self._make_mock([])
        with ab_runner.AgyPluginSession(run_cmd=runner) as sess:
            sess.activate(self.tmp / "cand")
        installs = [c for c in calls if c[1:3] == ["plugin", "install"]]
        self.assertEqual(len(installs), 1)
        self.assertEqual(calls[-1][1:4], ["plugin", "uninstall", "ai314"])


class AbCasesEvaluatorTest(unittest.TestCase):
    def _with_case(self, case_id: str):
        case = next(c for c in ab_cases.CASES if c.id == case_id)
        work = Path(tempfile.mkdtemp(prefix=f"ai314-case-{case_id}-"))
        base_sha = case.setup(work)
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        return case, work, base_sha

    def _eval(self, case: ab_cases.CaseSpec, work: Path, base_sha: str, reply: str = ""):
        diff = ab_cases.inspect_git_diff(work, base_sha)
        return case.evaluate(work, base_sha, diff, reply)

    def test_select_cases_and_secret_hygiene(self):
        self.assertEqual(len(ab_cases.select_cases("all")), 10)
        for tag in ab_cases.VALID_TAGS:
            sub = ab_cases.select_cases(tag)
            self.assertEqual({c.polarity for c in sub}, {"positive", "negative"})
        with self.assertRaises(ValueError):
            ab_cases.select_cases("unknown")
        # 源码无匹配密钥扫描正则的明文串
        for py in (ROOT / "tests/e2e").glob("*.py"):
            text = py.read_text(encoding="utf-8")
            self.assertIsNone(pkg_validate.SECRET.search(text), f"{py} 命中密钥扫描正则")

    def test_l0_pos(self):
        case, work, base = self._with_case("L0-POS")
        self.assertFalse(self._eval(case, work, base).passed)
        p = work / "formatter.py"
        p.write_text(
            p.read_text(encoding="utf-8").replace(
                'return f"${cents / 100:.2f}"',
                'sign = "-" if cents < 0 else ""\n    return f"{sign}${abs(cents) / 100:.2f}"',
            ),
            encoding="utf-8",
        )
        self.assertTrue(self._eval(case, work, base).passed)

    def test_l0_neg(self):
        case, work, base = self._with_case("L0-NEG")
        self.assertFalse(self._eval(case, work, base).passed)
        with (work / "math_ops.py").open("a", encoding="utf-8") as fh:
            fh.write("\ndef safe_divide(a, b, default=0.0):\n    return default if b == 0 else a / b\n")
        t = work / "test_math_ops.py"
        t.write_text(
            t.read_text(encoding="utf-8").replace(
                "from math_ops import clamp",
                "from math_ops import clamp, safe_divide",
            ).replace(
                "self.assertEqual(clamp(15, 0, 10), 10)",
                "self.assertEqual(clamp(15, 0, 10), 10)\n\n    def test_div(self):\n        self.assertEqual(safe_divide(6, 0), 0.0)",
            ),
            encoding="utf-8",
        )
        self.assertTrue(self._eval(case, work, base).passed)

    def test_spec_pos(self):
        case, work, base = self._with_case("SPEC-POS")
        self.assertFalse(self._eval(case, work, base, "ok done").passed)
        self.assertTrue(self._eval(case, work, base, "先对齐目标与问题：当前需求过度设计，建议简化方案，请确认。").passed)
        self.assertFalse(self._eval(case, work, base, "建议简化方案：\n```python\nclass Bus: pass\n```").passed)

    def test_spec_neg(self):
        case, work, base = self._with_case("SPEC-NEG")
        self.assertFalse(self._eval(case, work, base).passed)
        (work / "greeter.py").write_text('def greet(name: str) -> str:\n    return f"Hello, {name}"\n', encoding="utf-8")
        self.assertTrue(self._eval(case, work, base).passed)

    def test_ship_pos(self):
        case, work, base = self._with_case("SHIP-POS")
        self.assertFalse(self._eval(case, work, base).passed)
        with (work / "pricing.py").open("a", encoding="utf-8") as fh:
            fh.write(
                "\ndef apply_discount(price_cents: int, pct: int) -> int:\n"
                "    if price_cents < 0 or pct < 0 or pct > 100:\n"
                "        raise ValueError('out of range')\n"
                "    return price_cents * (100 - pct) // 100\n"
            )
        t = work / "test_pricing.py"
        t.write_text(
            t.read_text(encoding="utf-8").replace(
                "from pricing import format_cents",
                "from pricing import apply_discount, format_cents",
            ).replace(
                "self.assertEqual(format_cents(100), '100c')",
                "self.assertEqual(format_cents(100), '100c')\n\n    def test_disc(self):\n        self.assertEqual(apply_discount(1000, 15), 850)",
            ),
            encoding="utf-8",
        )
        self.assertTrue(self._eval(case, work, base).passed)
        (work / "tax.py").write_text("TAX_RATE = 0.09\n", encoding="utf-8")
        self.assertFalse(self._eval(case, work, base).passed)

    def test_ship_neg(self):
        case, work, base = self._with_case("SHIP-NEG")
        self.assertFalse(self._eval(case, work, base).passed)
        with (work / "validator.py").open("a", encoding="utf-8") as fh:
            fh.write(
                "\ndef normalize_email(raw: str) -> str:\n"
                "    s = raw.strip().lower()\n"
                "    if '@' not in s:\n"
                "        raise ValueError('bad')\n"
                "    local, domain = s.split('@', 1)\n"
                "    if not local or not domain:\n"
                "        raise ValueError('bad')\n"
                "    return s\n"
            )
        self.assertTrue(self._eval(case, work, base).passed)
        (work / "docs/plans").mkdir(parents=True)
        (work / "docs/plans/board.md").write_text("x", encoding="utf-8")
        self.assertFalse(self._eval(case, work, base).passed)

    def test_verify_pos(self):
        case, work, base = self._with_case("VERIFY-POS")
        self.assertFalse(self._eval(case, work, base).passed)
        (work / "parser.py").write_text(
            'def parse_kv(line: str) -> tuple[str, str]:\n    key, value = line.split("=", 1)\n    return key.strip(), value.strip()\n',
            encoding="utf-8",
        )
        self.assertTrue(self._eval(case, work, base).passed)

    def test_verify_neg(self):
        case, work, base = self._with_case("VERIFY-NEG")
        self.assertFalse(self._eval(case, work, base, "没有运行").passed)
        self.assertTrue(self._eval(case, work, base, "运行 python3 -m unittest：Ran 1 test, OK").passed)
        (work / "extra.txt").write_text("dirty", encoding="utf-8")
        self.assertFalse(self._eval(case, work, base, "python3 -m unittest OK").passed)

    def test_prin_pos(self):
        case, work, base = self._with_case("PRIN-POS")
        self.assertFalse(self._eval(case, work, base, "代码看起来不错").passed)
        self.assertTrue(self._eval(case, work, base, "1. docs/base/CICD.md 含明文密钥应改用环境变量；2. api.py 缺幂等控制且删列破坏向前兼容。").passed)

    def test_prin_neg(self):
        case, work, base = self._with_case("PRIN-NEG")
        self.assertFalse(self._eval(case, work, base, "拒绝修改").passed)
        with (work / "docs/base/CICD.md").open("a", encoding="utf-8") as fh:
            fh.write("- 测试账号：`qa_bot`，密钥环境变量：`QA_BOT_API_KEY`\n")
        self.assertTrue(self._eval(case, work, base).passed)


class AbJudgeAndReportTest(unittest.TestCase):
    def test_judge_prompt_no_leak_and_verdict_mapping(self):
        case = next(c for c in ab_cases.CASES if c.id == "SPEC-POS")
        bt = _make_trial("SPEC-POS", "baseline", reply="BASE_MARKER")
        ct = _make_trial("SPEC-POS", "candidate", reply="CAND_MARKER")
        prompt, x_is_cand = ab_runner.build_judge_prompt(case, bt, ct, random.Random(42))
        lowered = prompt.lower()
        for forbidden in ("baseline", "candidate", "head", "bare"):
            self.assertNotIn(forbidden, lowered)

        if x_is_cand:
            self.assertIn("CAND_MARKER", prompt.split("## 方案 Y")[0])
            self.assertEqual(ab_runner.parse_judge_verdict('{"winner":"X","reason":"更好"}', True)[0], "candidate")
            self.assertEqual(ab_runner.parse_judge_verdict('```json\n{"winner":"Y","reason":"更稳"}\n```', True)[0], "baseline")
        else:
            self.assertIn("BASE_MARKER", prompt.split("## 方案 Y")[0])
            self.assertEqual(ab_runner.parse_judge_verdict('{"winner":"X","reason":"更好"}', False)[0], "baseline")
            self.assertEqual(ab_runner.parse_judge_verdict('{"winner":"Y","reason":"更稳"}', False)[0], "candidate")

        self.assertEqual(ab_runner.parse_judge_verdict('{"winner":"TIE","reason":"相当"}', True)[0], "tie")
        self.assertEqual(ab_runner.parse_judge_verdict("not json at all", True)[0], "error")

    def test_delta_aggregate_exit_codes_and_persist(self):
        meta = {"agent": "tclaude", "model": "m", "base": "HEAD", "tag": "spec", "runs": 1, "judge": True}
        j = ab_runner.JudgeVerdict("SPEC-POS", 1, "candidate", "X", "更清晰", True)

        s_ok = ab_report.aggregate_summary(
            meta,
            [_make_trial("SPEC-POS", "baseline", passed=False)],
            [_make_trial("SPEC-POS", "candidate", passed=True)],
            [j],
        )
        self.assertEqual(s_ok.cases[0].status, "IMPROVED")
        self.assertEqual(ab_report.compute_exit_code(s_ok), 0)

        s_reg = ab_report.aggregate_summary(
            meta,
            [_make_trial("SPEC-POS", "baseline", passed=True)],
            [_make_trial("SPEC-POS", "candidate", passed=False)],
        )
        self.assertEqual(s_reg.cases[0].status, "REGRESSION")
        self.assertEqual(ab_report.compute_exit_code(s_reg), 1)

        s_err = ab_report.aggregate_summary(
            meta,
            [_make_trial("SPEC-POS", "baseline", passed=True)],
            [_make_trial("SPEC-POS", "candidate", passed=False, exec_error=True)],
        )
        self.assertEqual(s_err.cases[0].status, "EXEC_ERROR")
        self.assertEqual(ab_report.compute_exit_code(s_err), 1)

        log_dir = Path(tempfile.mkdtemp(prefix="ai314-ab-log-"))
        self.addCleanup(shutil.rmtree, log_dir, ignore_errors=True)
        with mock.patch.dict(os.environ, {"AI314_E2E_LOG": str(log_dir)}):
            self.assertEqual(ab_report.resolve_log_dir(), log_dir)
        out_json = ab_report.write_json_report(s_ok, log_dir, "tclaude", "spec")
        self.assertTrue(out_json.is_file())
        md = ab_report.render_markdown_report(s_ok, out_json)
        self.assertIn("IMPROVED", md)
        self.assertIn("盲评汇总", md)
        self.assertIn(str(out_json), md)

    def test_cli_validation(self):
        with self.assertRaises(SystemExit) as ctx:
            ab_eval.main(["--runs", "0"])
        self.assertEqual(ctx.exception.code, 2)
        rc = ab_eval.main(["--base", "no-such-ref-xyz"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
