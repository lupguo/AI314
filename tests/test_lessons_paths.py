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

    def test_non_git_with_many_git_children_returns_multi_repo(self):
        ws = self.tmp / "ws"
        a = git_init(ws / "a").resolve()
        b = git_init(ws / "b").resolve()
        self.assertIsNone(paths.project_root(str(ws), self.env))
        root, candidates = paths.resolve_project(str(ws), self.env)
        self.assertIsNone(root)
        self.assertEqual(candidates, sorted([a, b], key=str))

    def test_hidden_children_ignored_and_dotgit_file_detected(self):
        ws = self.tmp / "ws"
        hidden = ws / ".worktrees" / "wt"
        git_init(hidden)
        (ws / ".cache" / ".git").mkdir(parents=True)
        # 模拟 worktree/submodule 的 .git 普通文件
        sub = ws / "proj-wt"
        sub.mkdir(parents=True)
        (sub / ".git").write_text("gitdir: /some/where\n", encoding="utf-8")
        root, candidates = paths.resolve_project(str(ws), self.env)
        self.assertEqual(root, sub.resolve())
        self.assertEqual(candidates, [])

    def test_symlink_duplicate_deduped_as_single_repo(self):
        ws = self.tmp / "ws"
        real = git_init(ws / "real").resolve()
        (ws / "alias").symlink_to(real)
        root, candidates = paths.resolve_project(str(ws), self.env)
        self.assertEqual(root, real)
        self.assertEqual(candidates, [])

    def test_resolve_workspaces_cases(self):
        ws = self.tmp / "ws"
        a = git_init(ws / "a").resolve()
        b = git_init(ws / "b").resolve()
        (a / "pkg").mkdir()
        notes = ws / "notes"
        notes.mkdir()
        # 多 Git 仓去重排序
        root, cands = paths.resolve_workspaces([str(b), str(a), str(a / "pkg")], str(ws), self.env)
        self.assertIsNone(root)
        self.assertEqual(cands, sorted([a, b], key=str))
        # 同仓不同子目录合并为单仓
        root2, cands2 = paths.resolve_workspaces([str(a), str(a / "pkg")], str(ws), self.env)
        self.assertEqual((root2, cands2), (a, []))
        # 混合非 Git 目录过滤掉普通目录，仅归属 Git 仓
        root3, cands3 = paths.resolve_workspaces([str(notes), str(a)], str(notes), self.env)
        self.assertEqual((root3, cands3), (a, []))
        # 全非 Git 目录回退 cwd
        root4, cands4 = paths.resolve_workspaces([str(notes)], str(notes), self.env)
        self.assertEqual((root4, cands4), (notes.resolve(), []))

    def test_match_repo_boundaries(self):
        ws = self.tmp / "ws"
        app = git_init(ws / "app").resolve()
        app2 = git_init(ws / "app2").resolve()
        nested = git_init(app / "sub").resolve()
        cands = [app, app2, nested]
        # 前缀重叠防误判
        self.assertEqual(paths.match_repo(str(app2 / "foo.py"), cands), app2)
        self.assertEqual(paths.match_repo(str(app / "bar.py"), cands), app)
        # 嵌套取最深匹配
        self.assertEqual(paths.match_repo(str(nested / "baz.py"), cands), nested)
        # 相对路径无 base_dir 返回 None，有 base_dir 正确解析
        self.assertIsNone(paths.match_repo("app/bar.py", cands, base_dir=None))
        self.assertEqual(paths.match_repo("app/bar.py", cands, base_dir=ws.resolve()), app)

    def test_infer_project_from_paths(self):
        ws = self.tmp / "ws"
        a = git_init(ws / "a").resolve()
        b = git_init(ws / "b").resolve()
        cands = [a, b]
        # 0 命中
        self.assertIsNone(paths.infer_project_from_paths([str(ws / "other.txt")], cands))
        # 单仓命中
        self.assertEqual(paths.infer_project_from_paths([str(a / "1.py")], cands), a)
        # 多仓按次数最多
        self.assertEqual(paths.infer_project_from_paths([str(a / "1.py"), str(b / "1.py"), str(b / "2.py")], cands), b)
        # 平局按首次出现
        self.assertEqual(paths.infer_project_from_paths([str(b / "1.py"), str(a / "1.py")], cands), b)
        # preferred 粘性优先覆盖编辑次数
        self.assertEqual(
            paths.infer_project_from_paths([str(a / "1.py"), str(b / "1.py"), str(b / "2.py")], cands, preferred={a}),
            a,
        )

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
