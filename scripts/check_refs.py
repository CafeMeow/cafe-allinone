#!/usr/bin/env python3
"""校验技能文档中的占位符路径引用是否悬空（零依赖）。

扫描 members/<group>/<skill>/ 下所有 .md，解析四类占位符引用并验证目标存在：
  {plugin_skills_dir}/<成员目录名>/<相对路径>
  {SKILL_DIR}/<相对路径>
  {HERMES_SKILL_DIR}/<相对路径>
  {baseDir}/<相对路径>

用法：
  python scripts/check_refs.py [--root <包根目录>] [--quiet]

退出码：
  0  无悬空引用
  1  存在悬空引用
  2  扫描失败（根目录不存在等）
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PLACEHOLDER_RE = re.compile(
    r"\{(plugin_skills_dir|SKILL_DIR|HERMES_SKILL_DIR|baseDir)\}([^\s\"'`)\]},;|]*)"
)
SELF_PLACEHOLDERS = {"SKILL_DIR", "HERMES_SKILL_DIR", "baseDir"}
TRAILING = ".,:;)]}\"'`"
CUT_CHARS = "（），。；：、！？《》【】〈〉「」"


def index_members(root: Path) -> dict[str, Path]:
    members: dict[str, Path] = {}
    members_dir = root / "members"
    if not members_dir.is_dir():
        return members
    for group in members_dir.iterdir():
        if not group.is_dir():
            continue
        for skill in group.iterdir():
            if skill.is_dir() and (skill / "SKILL.md").is_file():
                members[skill.name] = skill
    return members


def normalize(remainder: str) -> str:
    value = remainder.strip()
    cut = min((value.find(ch) for ch in CUT_CHARS if ch in value), default=-1)
    if cut >= 0:
        value = value[:cut]
    while value and value[-1] in TRAILING:
        value = value[:-1]
    return value.strip("/")


def check_file(path: Path, skill_root: Path, members: dict[str, Path]) -> list[tuple[int, str]]:
    problems: list[tuple[int, str]] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return problems
    for lineno, line in enumerate(lines, start=1):
        for match in PLACEHOLDER_RE.finditer(line):
            kind, remainder = match.group(1), normalize(match.group(2))
            if not remainder:
                continue
            if kind == "plugin_skills_dir":
                head, _, tail = remainder.partition("/")
                target_root = members.get(head)
                if target_root is None:
                    problems.append((lineno, f"{{{kind}}}/{remainder} -> 成员目录 {head} 不存在"))
                    continue
                target = target_root / tail if tail else target_root
            else:
                target = skill_root / remainder
            if "*" in remainder or "$" in remainder or "{" in remainder:
                continue
            if not target.exists():
                problems.append((lineno, f"{{{kind}}}/{remainder} -> {target} 不存在"))
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验技能文档中的占位符路径引用")
    parser.add_argument("--root", default=None, help="包根目录，默认取本脚本的上两级")
    parser.add_argument("--quiet", action="store_true", help="只输出汇总")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    if not root.is_dir():
        print(f"root not found: {root}", file=sys.stderr)
        return 2

    members = index_members(root)
    if not members:
        print(f"no members found under {root / 'members'}", file=sys.stderr)
        return 2

    total_files = 0
    dangling = 0
    for md in sorted(root.glob("members/*/*/**/*.md")):
        rel = md.relative_to(root)
        parts = rel.parts
        if len(parts) < 4:
            continue
        skill_root = root.joinpath(*parts[:3])
        if not (skill_root / "SKILL.md").is_file():
            continue
        total_files += 1
        for lineno, message in check_file(md, skill_root, members):
            dangling += 1
            if not args.quiet:
                print(f"{rel}:{lineno}: {message}")

    print(f"scanned_markdown={total_files} dangling_refs={dangling}")
    return 1 if dangling else 0


if __name__ == "__main__":
    raise SystemExit(main())
