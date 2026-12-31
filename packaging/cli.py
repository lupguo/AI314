"""统一命令行入口：python3 -m packaging {validate,build,release} ..."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import builder, model, release, validate


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="packaging")
    sub = ap.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="校验 ai314.toml 与 content/ 内容")
    p_val.add_argument("--root", default=".")

    p_bld = sub.add_parser("build", help="构建各平台插件产物")
    p_bld.add_argument("--root", default=".")
    p_bld.add_argument("--out", default="packaging/dist")
    p_bld.add_argument("--platforms", default=",".join(builder.discover_platforms()))

    p_rel = sub.add_parser("release", help="更新 ai314.toml 版本号与 CHANGELOG.md")
    p_rel.add_argument("version", help="patch | minor | major | x.y.z")
    p_rel.add_argument("note", nargs="?", default="")
    p_rel.add_argument("--dry-run", action="store_true", help="仅解析并输出目标 semver，不修改文件")
    p_rel.add_argument("--root", default=".")
    return ap


def _validate_or_report(project: model.Project) -> bool:
    issues = validate.validate(project)
    for i in issues:
        print(f"[{i.level}] {i.path}: {i.msg}", file=sys.stderr)
    err_count = sum(i.level == "error" for i in issues)
    if err_count:
        print(f"校验失败：{err_count} 个错误", file=sys.stderr)
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    root = Path(args.root).resolve()

    if args.command == "release":
        new_ver = release.bump(root, args.version, args.note, dry_run=args.dry_run)
        if args.dry_run:
            print(new_ver)
        else:
            print(f"已更新到 v{new_ver}")
        return 0

    project = model.load(root)
    if not _validate_or_report(project):
        return 1

    if args.command == "validate":
        print(
            f"校验通过：{len(project.core_skills)} 个核心技能，"
            f"{len(project.principles)} 条场景原则技能（共 {len(project.skills)} 个技能），版本 v{project.version}"
        )
        return 0

    plats = [p for p in args.platforms.split(",") if p]
    out = (root / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    builder.build_all(project, out, plats)
    print(
        f"构建完成：v{project.version} → {out} ({', '.join(plats)})，"
        f"{len(project.core_skills)} 个核心技能，{len(project.principles)} 条场景原则技能"
    )
    return 0
