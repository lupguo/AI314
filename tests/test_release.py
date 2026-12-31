import io
import shutil
import unittest
from contextlib import redirect_stdout

from helpers import make_tree

from packaging import cli, release


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## v1.2.3 - 2026-01-01\n\n- old\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def snapshot(self):
        return {p: p.read_bytes() for p in (self.root / "ai314.toml", self.root / "CHANGELOG.md")}

    def test_resolve_version_keywords(self):
        self.assertEqual(release.resolve_version("1.2.3", "patch"), "1.2.4")
        self.assertEqual(release.resolve_version("1.2.3", "minor"), "1.3.0")
        self.assertEqual(release.resolve_version("1.2.3", "major"), "2.0.0")
        self.assertEqual(release.resolve_version("1.2.3", "1.5.0"), "1.5.0")

    def test_release_updates_toml_and_changelog(self):
        new_ver = release.bump(self.root, "1.3.0", "宪法第 0 节补充说明", today="2026-12-31")
        self.assertEqual(new_ver, "1.3.0")
        self.assertIn('version = "1.3.0"', (self.root / "ai314.toml").read_text())
        log = (self.root / "CHANGELOG.md").read_text()
        self.assertTrue(log.startswith("# Changelog\n\n## v1.3.0 - 2026-12-31\n\n- 宪法第 0 节补充说明\n"))
        self.assertIn("## v1.2.3", log)

    def test_release_patch_and_dry_run_via_cli(self):
        before = self.snapshot()
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["release", "patch", "--dry-run", "--root", str(self.root)])
        self.assertEqual(rc, 0)
        self.assertEqual(buf.getvalue().strip(), "1.2.4")
        self.assertEqual(before, self.snapshot())

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["release", "patch", "自动小版本递增", "--root", str(self.root)])
        self.assertEqual(rc, 0)
        self.assertIn("已更新到 v1.2.4", buf.getvalue())
        self.assertIn('version = "1.2.4"', (self.root / "ai314.toml").read_text())
        self.assertIn("## v1.2.4", (self.root / "CHANGELOG.md").read_text())

    def test_release_rejects_empty_note(self):
        before = self.snapshot()
        with self.assertRaises(SystemExit):
            release.bump(self.root, "patch", "   ")
        self.assertEqual(before, self.snapshot())

    def test_release_rejects_non_increasing(self):
        before = self.snapshot()
        for v in ("1.2.3", "1.2.2", "0.9.9"):
            with self.assertRaises(SystemExit):
                release.bump(self.root, v, "x")
        self.assertEqual(before, self.snapshot())

    def test_release_rejects_non_semver(self):
        before = self.snapshot()
        for v in ("v1.3.0", "1.3", "1.3.0-rc1", ""):
            with self.assertRaises(SystemExit):
                release.bump(self.root, v, "x")
        self.assertEqual(before, self.snapshot())

    def test_release_creates_changelog_if_missing(self):
        (self.root / "CHANGELOG.md").unlink()
        release.bump(self.root, "2.0.0", "breaking", today="2026-12-31")
        self.assertIn("## v2.0.0 - 2026-12-31", (self.root / "CHANGELOG.md").read_text())


if __name__ == "__main__":
    unittest.main()
