"""lessons 方案 A（capture-only + digest + clear）测试。"""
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

from lessons import cli, config, inbox


def _make_project() -> Path:
    d = Path(tempfile.mkdtemp(prefix="ai314-digest-")).resolve()
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


class DigestTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="ai314-home-"))
        self.root = _make_project()
        self.env = {"AI314_HOME": str(self.home), "HOME": str(self.home), "PATH": os.environ["PATH"]}
        self.proj = inbox.Project(self.root)
        self.proj.ensure()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.root, ignore_errors=True)

    def _seed(self):
        self.proj.append([
            {"kind": "correction", "user": "不对，不要改这个接口", "prev": "我将修改 API", "files": ["api.go"], "cmd": "", "tail": ""},
            {"kind": "rework", "user": "还是不对", "prev": "", "files": ["app.py"], "cmd": "", "tail": "edited in 3 turns"},
            {"kind": "test_flip", "user": "", "prev": "", "files": [], "cmd": "pytest -q", "tail": "AssertionError"},
            {"kind": "tool_fail", "user": "", "prev": "", "files": [], "cmd": "make lint", "tail": "err"},
            {"kind": "ok", "user": "ok", "prev": "是否同时更新文档？", "files": [], "cmd": "", "tail": ""},
        ], {"platform": "claude", "session": "s-1"})
        self.proj.save_state({"sessions": {"s-1": {"transcript": "/tmp/s-1.jsonl"}}})

    def _run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(argv, env=self.env)
        return rc, buf.getvalue()

    def test_default_mode_is_capture_only(self):
        cfg = config.load(self.env)
        self.assertEqual(cfg.lessons["mode"], "capture-only")

    def test_digest_markdown_and_json(self):
        self._seed()
        rc, md = self._run_cli(["digest", "--project", str(self.root)])
        self.assertEqual(rc, 0)
        for token in ("correction", "rework", "test_flip", "tool_fail", "ok", "不对，不要改这个接口", "是否同时更新文档？"):
            self.assertIn(token, md)

        rc_j, out_j = self._run_cli(["digest", "--project", str(self.root), "--json"])
        self.assertEqual(rc_j, 0)
        data = json.loads(out_j)
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["by_kind"]["correction"], 1)
        self.assertEqual(data["by_kind"]["ok"], 1)
        self.assertEqual(len(data["sessions"]), 1)
        self.assertTrue(data["lessons_path"].endswith("docs/ai314/lessons.md"))

    def test_digest_empty_inbox(self):
        rc, out = self._run_cli(["digest", "--project", str(self.root)])
        self.assertEqual(rc, 0)
        self.assertIn("空", out)

    def test_clear_partial_and_all(self):
        self._seed()
        rc, out = self._run_cli(["clear", "--project", str(self.root), "--count", "2"])
        self.assertEqual(rc, 0)
        self.assertIn("2", out)
        self.assertEqual(len(self.proj.items()), 3)

        rc2, out2 = self._run_cli(["clear", "--project", str(self.root)])
        self.assertEqual(rc2, 0)
        self.assertIn("3", out2)
        self.assertEqual(self.proj.items(), [])


if __name__ == "__main__":
    unittest.main()
