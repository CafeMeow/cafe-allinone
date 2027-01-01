#!/usr/bin/env python3
"""检测成员间的重复文件是否发生漂移（零依赖）。

设计前提：卫星技能保持"零依赖、可单独安装"，因此接受副本存在，但不接受副本悄悄分叉。
本脚本按内容哈希分组，与基线 shared/duplicate-baseline.json 比对：

  新增重复组 / 消失的重复组 / 组成变化的重复组  -> 判定为漂移，退出码 1

用法：
  python scripts/check_duplicates.py              # 与基线比对
  python scripts/check_duplicates.py --update     # 重新生成基线
  python scripts/check_duplicates.py --min-size 512 --quiet

退出码：
  0  与基线一致（或基线已更新）
  1  检测到漂移
  2  运行失败（根目录或基线异常）
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "__pycache__", ".git", ".pytest_cache", ".cache", "fonts"}
BASELINE_REL = Path("shared") / "duplicate-baseline.json"


def is_skipped(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def collect(root: Path, min_size: int) -> dict[str, dict]:
    buckets: dict[str, list[str]] = {}
    members = root / "members"
    if not members.is_dir():
        return {}
    for file in members.rglob("*"):
        if not file.is_file() or is_skipped(file):
            continue
        try:
            if file.stat().st_size < min_size:
                continue
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
        except OSError:
            continue
        buckets.setdefault(digest, []).append(file.relative_to(root).as_posix())
    return {
        digest: {"size": (root / paths[0]).stat().st_size, "paths": sorted(paths)}
        for digest, paths in buckets.items()
        if len(paths) > 1
    }


def load_baseline(path: Path) -> dict[str, dict]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise SystemExit(f"baseline unreadable: {exc}")
    groups = payload.get("groups")
    if not isinstance(groups, list):
        return {}
    return {
        item["sha256"]: {"size": item.get("size"), "paths": sorted(item.get("paths", []))}
        for item in groups
        if isinstance(item, dict) and item.get("sha256")
    }


def write_baseline(path: Path, groups: dict[str, dict]) -> None:
    payload = {
        "note": "由 scripts/check_duplicates.py --update 生成；副本允许存在，但不允许悄悄分叉。",
        "groups": [
            {"sha256": digest, "size": info["size"], "paths": info["paths"]}
            for digest, info in sorted(groups.items(), key=lambda kv: (-kv[1]["size"], kv[0]))
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="检测成员间重复文件是否漂移")
    parser.add_argument("--root", default=None, help="包根目录，默认取本脚本的上两级")
    parser.add_argument("--min-size", type=int, default=256, help="参与比对的最小字节数，默认 256")
    parser.add_argument("--update", action="store_true", help="重写基线")
    parser.add_argument("--quiet", action="store_true", help="只输出汇总")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    if not root.is_dir():
        print(f"root not found: {root}", file=sys.stderr)
        return 2

    baseline_path = root / BASELINE_REL
    current = collect(root, args.min_size)

    if args.update:
        write_baseline(baseline_path, current)
        print(f"baseline_written={baseline_path} groups={len(current)}")
        return 0

    baseline = load_baseline(baseline_path)
    if not baseline:
        print(f"baseline_missing_or_empty={baseline_path}", file=sys.stderr)
        return 2

    added = sorted(set(current) - set(baseline))
    removed = sorted(set(baseline) - set(current))
    changed = sorted(
        digest
        for digest in set(current) & set(baseline)
        if current[digest]["paths"] != baseline[digest]["paths"]
    )

    if not args.quiet:
        for digest in added:
            print(f"[新增重复组] {current[digest]['size']}B  {digest[:12]}")
            for path in current[digest]["paths"]:
                print(f"    + {path}")
        for digest in removed:
            print(f"[重复组消失] {digest[:12]}")
            for path in baseline[digest]["paths"]:
                print(f"    - {path}")
        for digest in changed:
            print(f"[重复组组成变化] {digest[:12]}")
            before = set(baseline[digest]["paths"])
            after = set(current[digest]["paths"])
            for path in sorted(after - before):
                print(f"    + {path}")
            for path in sorted(before - after):
                print(f"    - {path}")

    drift = len(added) + len(removed) + len(changed)
    print(f"baseline_groups={len(baseline)} current_groups={len(current)} drift={drift}")
    return 1 if drift else 0


if __name__ == "__main__":
    raise SystemExit(main())
