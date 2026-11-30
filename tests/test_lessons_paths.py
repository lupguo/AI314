"""项目根识别：git 仓库内取 toplevel；非 git 目录按子仓库/自身兜底；家目录及其上级不采集。"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401  注入 sys.path

from lessons import paths


def git_init(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


class ProjectRootTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ai314-root-")).resolve()
        self.env = {"HOME": str(self.tmp / "home")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_git_subdir_uses_toplevel(self):
        repo = git_init(self.tmp / "repo")
        (repo / "src").mkdir()
        self.assertEqual(paths.project_root(str(repo / "src"), self.env).resolve(), repo)

    def test_non_git_with_single_git_child(self):
        # agy 工作区常开在仓库的上一级目录：唯一子仓库即项目
        ws = self.tmp / "ws"
        child = git_init(ws / "app")
        (ws / "notes").mkdir()
        self.assertEqual(paths.project_root(str(ws), self.env).resolve(), child)

    def test_non_git_without_git_child_uses_cwd(self):
        ws = self.tmp / "ws"
        (ws / "notes").mkdir(parents=True)
        self.assertEqual(paths.project_root(str(ws), self.env), ws)

    def test_non_git_with_many_git_children_uses_cwd(self):
        ws = self.tmp / "ws"
        git_init(ws / "a")
        git_init(ws / "b")
        self.assertEqual(paths.project_root(str(ws), self.env), ws)

    def test_home_and_ancestors_skipped(self):
        home = self.tmp / "home"
        git_init(home / "only-repo")
        self.assertIsNone(paths.project_root(str(home), self.env))
        self.assertIsNone(paths.project_root(str(self.tmp), self.env))
        self.assertIsNone(paths.project_root("/", self.env))

    def test_missing_dir(self):
        self.assertIsNone(paths.project_root(str(self.tmp / "nope"), self.env))
        self.assertIsNone(paths.project_root("", self.env))


if __name__ == "__main__":
    unittest.main()
