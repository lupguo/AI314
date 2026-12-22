"""路径约定：AI314_HOME（默认 ~/.ai314）下 config.toml 与 data/；项目根与匿名项目 id。"""
from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path


def home(env=os.environ) -> Path:
    h = env.get("AI314_HOME")
    if h:
        return Path(h).expanduser()
    return Path(env.get("HOME", str(Path.home()))) / ".ai314"


def data_dir(env=os.environ) -> Path:
    return home(env) / "data"


def log(msg: str, env=os.environ) -> None:
    p = data_dir(env) / "logs/lessons.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%F %T')} {msg}\n")


def _git_toplevel(d: Path) -> Path | None:
    r = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    return Path(r.stdout.strip()).resolve() if r.returncode == 0 and r.stdout.strip() else None


def _is_home_or_ancestor(d: Path, env=os.environ) -> bool:
    # 家目录及其上级不当项目：既会把 inbox 撒到 ~ 下，也与 AI314_HOME 默认位置冲突
    h = Path(env.get("HOME", str(Path.home()))).resolve()
    return d == h or d in h.parents


def child_git_repos(d: Path) -> list[Path]:
    """扫描直接非隐藏子目录，识别含 .git 的目录或文件（worktree/submodule），按 resolve() 后路径去重排序。"""
    seen: dict[str, Path] = {}
    try:
        entries = list(d.iterdir())
    except OSError:
        return []
    for c in entries:
        if c.name.startswith("."):
            continue
        try:
            if c.is_dir() and (c / ".git").exists():
                resolved = c.resolve()
                seen[str(resolved)] = resolved
        except OSError:
            continue
    return [seen[k] for k in sorted(seen)]


def resolve_project(cwd: str, env=os.environ) -> tuple[Path | None, list[Path]]:
    """返回 (唯一项目根, 多仓候选列表)。多仓父目录返回 (None, candidates)，不回退到 cwd。"""
    if not cwd or not Path(cwd).is_dir():
        return None, []
    d = Path(cwd).resolve()
    top = _git_toplevel(d)
    if top:
        return top, []
    if _is_home_or_ancestor(d, env):
        return None, []
    subs = child_git_repos(d)
    if len(subs) == 1:
        return subs[0], []
    if len(subs) >= 2:
        return None, subs
    return d, []


def project_root(cwd: str, env=os.environ) -> Path | None:
    """git 仓库取 toplevel；非 git 目录取唯一子仓库或自身（纯非 git）；多仓父目录返回 None。"""
    return resolve_project(cwd, env)[0]


def resolve_workspaces(
    workspaces: tuple[str, ...] | list[str], cwd: str, env=os.environ
) -> tuple[Path | None, list[Path]]:
    """合并多根工作区路径（仅将 Git 仓纳入候选，过滤纯非 Git 普通目录）；无 Git 仓时回退 cwd。"""
    cleaned = [w.strip() for w in (workspaces or ()) if isinstance(w, str) and w.strip()]
    if not cleaned:
        return resolve_project(cwd, env)
    repos: dict[str, Path] = {}
    for ws in cleaned:
        p = Path(ws)
        if not p.is_dir():
            continue
        d = p.resolve()
        top = _git_toplevel(d)
        if top:
            repos[str(top)] = top
            continue
        if _is_home_or_ancestor(d, env):
            continue
        for sub in child_git_repos(d):
            repos[str(sub)] = sub
    if len(repos) == 1:
        return next(iter(repos.values())), []
    if len(repos) >= 2:
        return None, [repos[k] for k in sorted(repos)]
    return resolve_project(cwd, env)


def match_repo(file_path: str, candidates: list[Path], base_dir: Path | None = None) -> Path | None:
    """用 Path.is_relative_to 判断 file_path 归属的候选仓；嵌套时取最深匹配。"""
    if not file_path or not candidates:
        return None
    raw = Path(file_path)
    if not raw.is_absolute():
        if base_dir is None:
            return None
        target = (base_dir / raw).resolve()
    else:
        target = raw.resolve()
    best: Path | None = None
    best_depth = -1
    for repo in candidates:
        rc = repo.resolve()
        if target == rc or target.is_relative_to(rc):
            depth = len(rc.parts)
            if depth > best_depth:
                best = rc
                best_depth = depth
    return best


def infer_project_from_paths(
    file_paths: list[str],
    candidates: list[Path],
    base_dir: Path | None = None,
    preferred: set[Path] | None = None,
) -> Path | None:
    """根据编辑文件路径列表推断归属子仓：preferred 粘性 > 编辑次数 > 首次出现。"""
    counts: dict[Path, int] = {}
    first_idx: dict[Path, int] = {}
    for idx, fp in enumerate(file_paths):
        repo = match_repo(fp, candidates, base_dir=base_dir)
        if repo is None:
            continue
        counts[repo] = counts.get(repo, 0) + 1
        first_idx.setdefault(repo, idx)
    if not counts:
        return None
    if len(counts) == 1:
        return next(iter(counts))
    pool = list(counts)
    if preferred:
        pref_resolved = {p.resolve() for p in preferred}
        pref_hits = [r for r in pool if r in pref_resolved]
        if pref_hits:
            pool = pref_hits
    return min(pool, key=lambda r: (-counts[r], first_idx[r]))


def project_id(root: Path) -> str:
    # PR 与全局库只出现匿名 id，避免业务项目名外泄
    return "p-" + hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:8]
