"""lessons stats 统计命令与持久化指标测试。"""
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import helpers  # noqa: F401  注入 sys.path

from lessons import cli, inbox

FIX = Path(__file__).resolve().parent / "fixtures/lessons"


def _make_project() -> Path:
    d = Path(tempfile.mkdtemp(prefix="ai314-stats-")).resolve()
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


class StatsTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="ai314-home-"))
        self.root = _make_project()
        self.env = {"AI314_HOME": str(self.home), "HOME": str(self.home), "PATH": os.environ["PATH"]}
        self.proj = inbox.Project(self.root)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.root, ignore_errors=True)

    def _run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(argv, env=self.env)
        return rc, buf.getvalue()

    def test_capture_records_metrics_and_survives_clear(self):
        clean_tr = self.home / "clean.jsonl"
        clean_tr.write_text(
            json.dumps({"type": "user", "message": {"role": "user", "content": "解释一下 README"}}) + "\n"
            + json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "好的。"}]}}) + "\n",
            encoding="utf-8",
        )
        noisy_tr = self.home / "noisy.jsonl"
        shutil.copy(FIX / "claude.jsonl", noisy_tr)

        cli.capture("claude", json.dumps({"transcript_path": str(clean_tr), "cwd": str(self.root), "session_id": "s-clean"}),
                    self.env, foreground=True)
        cli.capture("claude", json.dumps({"transcript_path": str(noisy_tr), "cwd": str(self.root), "session_id": "s-noisy"}),
                    self.env, foreground=True)

        self.assertTrue((self.root / ".ai314/metrics.jsonl").is_file())
        rc, out_before = self._run_cli(["stats", "--project", str(self.root), "--json"])
        self.assertEqual(rc, 0)
        before = json.loads(out_before)
        self.assertEqual(before["source"], "metrics")
        self.assertEqual(before["total"]["sessions"], 2)
        self.assertEqual(before["total"]["counts"]["correction"], 1)
        self.assertEqual(before["total"]["counts"]["ok"], 1)
        self.assertEqual(before["total"]["counts"]["rework"], 1)

        rc_cl, _ = self._run_cli(["clear", "--project", str(self.root)])
        self.assertEqual(rc_cl, 0)
        self.assertEqual(self.proj.items(), [])

        rc_after, out_after = self._run_cli(["stats", "--project", str(self.root), "--json"])
        self.assertEqual(rc_after, 0)
        after = json.loads(out_after)
        self.assertEqual(after["total"], before["total"])
        self.assertEqual(after["weeks"], before["weeks"])

    def test_stats_weekly_grouping_and_days_filter(self):
        self.proj.ensure()
        today = dt.datetime.now()
        old = today - dt.timedelta(days=20)
        ts_new = today.strftime("%Y-%m-%dT10:00:00")
        ts_old = old.strftime("%Y-%m-%dT10:00:00")
        self.proj.record_metrics("s-1", "claude", ["correction", "ok", "tool_fail"], ts=ts_new)
        self.proj.record_metrics("s-2", "claude", ["test_flip"], ts=ts_new)
        self.proj.record_metrics("s-old", "antigravity", ["rework", "correction"], ts=ts_old)

        rc, out_all = self._run_cli(["stats", "--project", str(self.root), "--json"])
        self.assertEqual(rc, 0)
        data_all = json.loads(out_all)
        self.assertEqual(len(data_all["weeks"]), 2)
        self.assertEqual(data_all["total"]["sessions"], 3)
        self.assertEqual(data_all["total"]["correction_per_session"], 0.67)
        self.assertEqual(data_all["total"]["ok_per_session"], 0.33)
        self.assertEqual(data_all["total"]["rework_per_session"], 0.33)
        self.assertEqual(data_all["total"]["friction_per_session"], 0.67)

        rc_7, out_7 = self._run_cli(["stats", "--project", str(self.root), "--days", "7", "--json"])
        self.assertEqual(rc_7, 0)
        data_7 = json.loads(out_7)
        self.assertEqual(len(data_7["weeks"]), 1)
        self.assertEqual(data_7["total"]["sessions"], 2)
        self.assertEqual(data_7["total"]["correction_per_session"], 0.5)
        self.assertEqual(data_7["total"]["ok_per_session"], 0.5)
        self.assertEqual(data_7["total"]["rework_per_session"], 0.0)
        self.assertEqual(data_7["total"]["friction_per_session"], 1.0)

    def test_stats_legacy_inbox_fallback_and_empty(self):
        self.proj.ensure()
        rc_empty, out_empty = self._run_cli(["stats", "--project", str(self.root)])
        self.assertEqual(rc_empty, 0)
        self.assertIn("暂无统计数据", out_empty)

        self.proj.append([
            {"kind": "correction", "user": "不对", "prev": "", "files": [], "cmd": "", "tail": ""},
            {"kind": "ok", "user": "ok", "prev": "继续？", "files": [], "cmd": "", "tail": ""},
        ], {"platform": "claude", "session": "s-1"})
        self.proj.save_state({"sessions": {"s-1": {}, "s-clean": {}}})

        rc, out = self._run_cli(["stats", "--project", str(self.root), "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data["source"], "inbox_fallback")
        self.assertEqual(data["total"]["sessions"], 2)
        self.assertEqual(data["total"]["counts"]["correction"], 1)
        self.assertEqual(data["total"]["counts"]["ok"], 1)

    def test_stats_markdown_output_and_docs_status(self):
        self.proj.ensure()
        base = self.root / "docs/ai314/base"
        base.mkdir(parents=True)
        (base / "PRODUCT.md").write_text("# Product\n", encoding="utf-8")
        (base / "ARCH.md").write_text("# Arch\n", encoding="utf-8")
        (self.root / "docs/ai314/lessons.md").write_text("line1\nline2\nline3\n", encoding="utf-8")
        self.proj.record_metrics("s-1", "claude", ["correction", "ok"], ts=dt.datetime.now().strftime("%Y-%m-%dT10:00:00"))

        rc, md = self._run_cli(["stats", "--project", str(self.root)])
        self.assertEqual(rc, 0)
        for token in ("周期", "会话", "汇总", "1.00", "2", "3 行"):
            self.assertIn(token, md)

    def test_multi_repo_stats_returns_1_with_candidates(self):
        ws = Path(tempfile.mkdtemp(prefix="ai314-mstats-")).resolve()
        self.addCleanup(shutil.rmtree, ws, True)
        a, b = ws / "a", ws / "b"
        subprocess.run(["git", "init", "-q", str(a)], check=True)
        subprocess.run(["git", "init", "-q", str(b)], check=True)
        rc, out = self._run_cli(["stats", "--project", str(ws)])
        self.assertEqual(rc, 1)
        self.assertIn("multi-repo workspace detected", out)
        self.assertIn(str(a), out)
        self.assertIn(str(b), out)


if __name__ == "__main__":
    unittest.main()
