#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cafe-update: 把 cafe-allinone 源包的成员扁平部署 / 更新到本机技能库。

用法：
    python cafe_update.py [--check] [--force] [--pull] [--json]
                          [--source PATH] [--target PATH]
                          [--member ID ...] [--keep N] [--backup-root PATH]

退出码：0 成功/全部最新；1 有成员安装失败；2 参数或路径错误。
零第三方依赖（仅标准库）。
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".git"}
SKIP_EXT = {".pyc", ".pyo"}
DEFAULT_REPO = "https://github.com/CafeMeow/cafe-allinone.git"
DEFAULT_LOCAL_SOURCE = Path(r"d:\AI\sn-all\cafe-allinone")
EXIT_OK, EXIT_PARTIAL, EXIT_USAGE = 0, 1, 2


def pin_of(path: Path):
    """与源包 scripts/pin.py 相同的树指纹算法。"""
    entries = []
    for cur, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            if os.path.splitext(name)[1].lower() in SKIP_EXT:
                continue
            fp = os.path.join(cur, name)
            rel = os.path.relpath(fp, path).replace("\\", "/")
            with open(fp, "rb") as f:
                entries.append((rel, hashlib.sha256(f.read()).hexdigest(), os.path.getsize(fp)))
    digest = hashlib.sha256()
    for rel, sha, _ in sorted(entries):
        digest.update(f"{rel}|{sha}\n".encode("utf-8"))
    return sum(e[2] for e in entries), len(entries), digest.hexdigest()


def read_frontmatter_name(skill_md: Path):
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    m = re.search(r"(?m)^name:\s*([^\s#]+)\s*$", parts[1])
    return m.group(1).strip("'\"") if m else None


def discover_members(source: Path):
    """扫描 members/<group>/<id>/SKILL.md -> {id: path}；frontmatter name 不一致直接报错。"""
    members = {}
    members_dir = source / "members"
    if not members_dir.is_dir():
        raise RuntimeError(f"源包缺少 members/ 目录: {source}")
    for group in sorted(p for p in members_dir.iterdir() if p.is_dir()):
        for mdir in sorted(p for p in group.iterdir() if p.is_dir()):
            skill_md = mdir / "SKILL.md"
            if not skill_md.is_file():
                continue
            name = read_frontmatter_name(skill_md)
            if name != mdir.name:
                raise RuntimeError(f"frontmatter name={name!r} 与目录名 {mdir.name} 不一致: {skill_md}")
            members[mdir.name] = mdir
    if not members:
        raise RuntimeError(f"源包里没有发现任何成员: {source}")
    return members


def resolve_target(explicit):
    if explicit:
        return Path(os.path.realpath(explicit))
    env = os.environ.get("CAFE_SKILLS_DIR")
    if env:
        return Path(os.path.realpath(env))
    home = Path.home()
    for cand in (home / ".trae-cn" / "skills", home / ".hermes" / "skills"):
        if cand.exists():
            return Path(os.path.realpath(cand))
    return None


def resolve_source(explicit):
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_dir():
            raise RuntimeError(f"--source 不存在: {p}")
        return p.resolve()
    env = os.environ.get("CAFE_ALLINONE_ROOT")
    if env:
        p = Path(env).expanduser()
        if not p.is_dir():
            raise RuntimeError(f"CAFE_ALLINONE_ROOT 不存在: {p}")
        return p.resolve()
    if DEFAULT_LOCAL_SOURCE.is_dir() and (DEFAULT_LOCAL_SOURCE / "members").is_dir():
        return DEFAULT_LOCAL_SOURCE
    cache = Path.home() / ".cache" / "cafe-update" / "repo"
    if cache.is_dir() and (cache / "members").is_dir():
        return cache
    return None


def clone_repo(cache: Path):
    cache.parent.mkdir(parents=True, exist_ok=True)
    print(f"[cafe-update] 本地无源包，克隆 {DEFAULT_REPO} -> {cache}")
    r = subprocess.run(["git", "clone", "--depth", "1", DEFAULT_REPO, str(cache)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"克隆失败: {r.stderr.strip() or r.stdout.strip()}")
    return cache


def git_pull(source: Path):
    r = subprocess.run(["git", "-C", str(source), "pull", "--ff-only"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git pull --ff-only 失败: {r.stderr.strip() or r.stdout.strip()}")
    print(f"[cafe-update] 已拉取源包最新: {source}")


def install_member(src: Path, dst: Path, backup_bucket: Path, dry_check: bool):
    """返回 (action, backup_path or None)。action: install/update。"""
    src_pin = pin_of(src)
    backup_path = None
    if dst.exists():
        backup_path = backup_bucket / dst.name
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dst), str(backup_path))
    try:
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SKIP_DIRS, "*.pyc", "*.pyo"))
    except Exception:
        if dst.exists():
            shutil.rmtree(dst, ignore_errors=True)
        if backup_path and backup_path.exists():
            shutil.move(str(backup_path), str(dst))
        raise
    dst_pin = pin_of(dst)
    if dst_pin != src_pin:
        shutil.rmtree(dst, ignore_errors=True)
        if backup_path and backup_path.exists():
            shutil.move(str(backup_path), str(dst))
        raise RuntimeError(f"复制后指纹不一致（源 {src_pin[1]} 文件 / 落地 {dst_pin[1]} 文件）")
    return ("update" if backup_path else "install"), backup_path


def prune_buckets(backup_root: Path, keep: int):
    if not backup_root.is_dir():
        return
    buckets = sorted((p for p in backup_root.iterdir() if p.is_dir()), key=lambda p: p.name)
    for old in buckets[:-keep] if keep > 0 else []:
        shutil.rmtree(old, ignore_errors=True)
    for b in buckets:
        if b.is_dir() and not any(b.iterdir()):
            b.rmdir()


def main(argv=None):
    ap = argparse.ArgumentParser(description="把 cafe-allinone 源包成员扁平部署/更新到本机技能库")
    ap.add_argument("--source", help="源包根目录（含 registry.yaml 与 members/）")
    ap.add_argument("--target", help="技能库目录（默认 ~/.trae-cn/skills 的真实路径）")
    ap.add_argument("--member", action="append", default=[], help="只更新指定成员 id，可重复或逗号分隔")
    ap.add_argument("--check", action="store_true", help="只体检，不写盘")
    ap.add_argument("--force", action="store_true", help="指纹一致也重装")
    ap.add_argument("--pull", action="store_true", help="更新前先 git pull --ff-only 源包")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--keep", type=int, default=3, help="备份桶保留个数（默认 3）")
    ap.add_argument("--backup-root", help="备份根目录（默认 <技能库父目录>/skills-backup/cafe-update）")
    args = ap.parse_args(argv)

    try:
        source = resolve_source(args.source)
        if source is None:
            cache = Path.home() / ".cache" / "cafe-update" / "repo"
            source = clone_repo(cache)
        if args.pull:
            git_pull(source)
        target = resolve_target(args.target)
        if target is None:
            raise RuntimeError("找不到技能库目录，请用 --target 或 CAFE_SKILLS_DIR 指定")
        if not target.is_dir():
            raise RuntimeError(f"技能库目录不存在: {target}")
        real_src, real_dst = os.path.realpath(source), os.path.realpath(target)
        if real_src == real_dst or real_dst.startswith(real_src + os.sep):
            raise RuntimeError("目标技能库不能位于源包内部，反之亦然")
        members = discover_members(source)
        wanted = []
        for item in args.member:
            wanted.extend(x.strip() for x in item.split(",") if x.strip())
        if wanted:
            unknown = [w for w in wanted if w not in members]
            if unknown:
                raise RuntimeError(f"未知成员: {', '.join(unknown)}（源包共 {len(members)} 个成员）")
            ids = [i for i in members if i in set(wanted)]
        else:
            ids = list(members)
    except RuntimeError as e:
        print(f"[cafe-update] 错误: {e}", file=sys.stderr)
        return EXIT_USAGE

    backup_root = Path(args.backup_root) if args.backup_root else target.parent / "skills-backup" / "cafe-update"
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bucket = backup_root / stamp

    plan = {}
    for mid in ids:
        src = members[mid]
        dst = target / mid
        src_pin = pin_of(src)
        if not dst.is_dir():
            plan[mid] = "install"
        elif pin_of(dst) == src_pin:
            plan[mid] = "force" if args.force else "up-to-date"
        else:
            plan[mid] = "update"

    result = {"updated": [], "installed": [], "up_to_date": [], "errors": [], "backup": None}
    for mid in ids:
        if plan[mid] == "up-to-date":
            result["up_to_date"].append(mid)

    if args.check:
        pending = {k: v for k, v in plan.items() if v != "up-to-date"}
        result["pending"] = pending
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"源包: {source}\n技能库: {target}")
            for action in ("install", "update", "force"):
                names = [k for k, v in pending.items() if v == action]
                if names:
                    print(f"{action} ({len(names)}): {', '.join(names)}")
            print(f"已是最新 ({len(result['up_to_date'])}): {', '.join(result['up_to_date'])}")
        return EXIT_OK

    for mid in ids:
        action = plan[mid]
        if action == "up-to-date":
            continue
        try:
            done, bpath = install_member(members[mid], target / mid, bucket, False)
            result["updated" if done == "update" else "installed"].append(mid)
            if bpath:
                result["backup"] = str(bucket)
        except Exception as e:  # noqa: BLE001
            result["errors"].append(f"{mid}: {e}")

    if bucket.is_dir() and not any(bucket.iterdir()):
        bucket.rmdir()
    prune_buckets(backup_root, max(args.keep, 1))

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if result["updated"]:
            print(f"Updated ({len(result['updated'])}): {', '.join(result['updated'])}")
        if result["installed"]:
            print(f"Installed ({len(result['installed'])}): {', '.join(result['installed'])}")
        if result["up_to_date"]:
            print(f"Already up-to-date ({len(result['up_to_date'])}): {', '.join(result['up_to_date'])}")
        if result["backup"]:
            print(f"Backup: {result['backup']}")
        for err in result["errors"]:
            print(f"ERROR: {err}", file=sys.stderr)
    return EXIT_PARTIAL if result["errors"] else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
