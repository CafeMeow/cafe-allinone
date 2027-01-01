#!/usr/bin/env python3
"""pin.py — 重算 registry.yaml 的成员指纹与汇总。

为什么需要
    members/ 是活的工作区：跑一次脚本会生成 __pycache__，改一个 SKILL.md 就有几个字节变化。
    pin 必须能随时重算，否则"pin 不符"的告警会变成噪音。

用法
    python scripts/pin.py            # 重算全部成员 pin + 分组计数/字节 + package 汇总
    python scripts/pin.py --check    # 只校验（成员 pin、分组计数与字节、package 汇总），不改文件；有不符则退出码 1

指纹算法
    tree_sha256 = sha256( 按相对路径排序后的每行 "<relpath>|<文件 sha256>\n" )
    跳过 __pycache__ / .pytest_cache / .mypy_cache 与 *.pyc / *.pyo（运行产物，不入 pin）

退出码
    0  正常（--check 时表示全部一致）
    1  --check 发现不一致
    2  registry.yaml 读不到或解析失败
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import io
import os
import re
import sys

EXIT_OK = 0
EXIT_MISMATCH = 1
EXIT_BAD_REGISTRY = 2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "registry.yaml")
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache"}
SKIP_EXT = {".pyc", ".pyo"}


def pin_of(path: str) -> tuple[int, int, str]:
    files = []
    for cur, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            if os.path.splitext(name)[1].lower() in SKIP_EXT:
                continue
            fp = os.path.join(cur, name)
            files.append((os.path.relpath(fp, path).replace("\\", "/"), fp))
    digest = hashlib.sha256()
    for rel, fp in sorted(files):
        digest.update(f"{rel}|{hashlib.sha256(open(fp, 'rb').read()).hexdigest()}\n".encode())
    return sum(os.path.getsize(fp) for _, fp in files), len(files), digest.hexdigest()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="重算或校验 registry.yaml 的成员 pin")
    ap.add_argument("--check", action="store_true", help="只校验不写入")
    ap.add_argument("--quiet", action="store_true", help="只输出结论")
    args = ap.parse_args(argv)

    try:
        import yaml
    except ImportError:
        print("[pin] 需要 PyYAML：pip install pyyaml", file=sys.stderr)
        return EXIT_BAD_REGISTRY
    try:
        text = io.open(REG, encoding="utf-8").read()
        data = yaml.safe_load(io.StringIO(text))
    except Exception as exc:
        print(f"[pin] 读不到 registry.yaml：{exc}", file=sys.stderr)
        return EXIT_BAD_REGISTRY

    mismatched = []
    updated = 0
    blocks = list(re.finditer(r"(?m)^  - id: (\S+)\n(?:.*\n)*?(?=^  - id: |^# |^aliases:)", text))
    for mt in reversed(blocks):
        mid, seg = mt.group(1), mt.group(0)
        pm = re.search(r"(?m)^    path: (\S+)$", seg)
        if not pm:
            continue
        member_path = os.path.join(ROOT, pm.group(1).replace("/", os.sep))
        if not os.path.isdir(member_path):
            mismatched.append(f"{mid}: 目录不存在 {pm.group(1)}")
            continue
        b, n, t = pin_of(member_path)
        new_line = f'    pin: {{bytes: {b}, files: {n}, tree_sha256: "{t}"}}'
        new_seg, cnt = re.subn(r"(?m)^    pin: \{.*\}$", new_line, seg)
        if cnt != 1:
            mismatched.append(f"{mid}: 找不到唯一的 pin 行")
            continue
        if new_seg == seg:
            continue
        if args.check:
            mismatched.append(f"{mid}: 磁盘={b}/{n}/{t[:8]} registry 不一致")
        else:
            text = text[: mt.start()] + new_seg + text[mt.end():]
            updated += 1

    # 分组计数/字节与 package 汇总以实际为准
    data = yaml.safe_load(io.StringIO(text))
    counter = collections.Counter(m["group"] for m in data["members"])
    group_bytes = collections.Counter()
    for m in data["members"]:
        group_bytes[m["group"]] += m["pin"]["bytes"]
    total_b = sum(m["pin"]["bytes"] for m in data["members"])
    total_f = sum(m["pin"]["files"] for m in data["members"])

    for g, meta in data["groups"].items():
        if args.check:
            if meta.get("members") != counter[g]:
                mismatched.append(f"group {g}: members={meta.get('members')} 实际={counter[g]}")
            if meta.get("bytes") != group_bytes[g]:
                mismatched.append(f"group {g}: bytes={meta.get('bytes')} 实际={group_bytes[g]}")
            continue
        if meta["members"] != counter[g]:
            text = re.sub(rf"(?m)^(  {g}:\n    label: [^\n]*\n    members: )\d+", rf"\g<1>{counter[g]}", text)
        if meta["bytes"] != group_bytes[g]:
            text = re.sub(
                rf"(?m)^(  {g}:\n    label: [^\n]*\n    members: \d+\n    bytes: )\d+",
                rf"\g<1>{group_bytes[g]}",
                text,
            )

    if args.check:
        if data["package"].get("groups") != len(data["groups"]):
            mismatched.append(f"package.groups={data['package'].get('groups')} 实际={len(data['groups'])}")
        if data["package"].get("members") != len(data["members"]):
            mismatched.append(f"package.members={data['package'].get('members')} 实际={len(data['members'])}")
        if data["package"].get("bytes") != total_b:
            mismatched.append(f"package.bytes={data['package'].get('bytes')} 实际={total_b}")
        if data["package"].get("files") != total_f:
            mismatched.append(f"package.files={data['package'].get('files')} 实际={total_f}")
        if mismatched:
            print(f"[pin] 不一致 {len(mismatched)} 项：")
            for m in mismatched:
                print("  -", m)
            return EXIT_MISMATCH
        print("[pin] 全部一致")
        return EXIT_OK

    text = re.sub(r"(?m)^(  groups: )\d+$", rf"\g<1>{len(data['groups'])}", text)
    text = re.sub(r"(?m)^(  members: )\d+$", rf"\g<1>{len(data['members'])}", text)
    text = re.sub(r"(?m)^(  bytes: )\d+$", rf"\g<1>{total_b}", text)
    text = re.sub(r"(?m)^(  files: )\d+$", rf"\g<1>{total_f}", text)

    io.open(REG, "w", encoding="utf-8", newline="\n").write(text)
    if not args.quiet:
        print(f"[pin] 更新 {updated} 个成员指纹｜members={len(data['members'])} "
              f"bytes={total_b} files={total_f}（{total_b / 1048576:.2f} MB）")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
