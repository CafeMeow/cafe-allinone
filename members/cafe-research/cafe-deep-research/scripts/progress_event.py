#!/usr/bin/env python3
"""写入 Deep Research 进度事件（零依赖）。

产物：{deck_dir}/.workbench/progress.json，供 Research Workbench 进度页读取。
字段与 workbench 运行时约定一致：stage 与 status 必填，其余为可选补充。

退出码：
  0  写入成功
  2  参数非法
  3  写盘失败
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "agent_generation_progress_v1"
STATUSES = ("idle", "running", "ok", "failed", "skipped")
HISTORY_LIMIT = 50


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="progress_event.py",
        description="Append a progress event to {deck_dir}/.workbench/progress.json.",
    )
    parser.add_argument("--deck-dir", required=True, help="报告目录（绝对路径）")
    parser.add_argument("--stage", required=True, help="阶段标识，如 scout / plan / research / done")
    parser.add_argument("--status", required=True, choices=STATUSES, help="阶段状态")
    parser.add_argument("--workflow", default="deep-research", help="工作流标识，默认 deep-research")
    parser.add_argument("--artifact", default="", help="当前主要产物路径（相对或绝对）")
    parser.add_argument("--label", default="", help="面向用户的简短状态文案")
    parser.add_argument("--page-no", type=int, default=None, help="可选页码")
    return parser


def load_existing(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    deck_dir = Path(args.deck_dir).expanduser()
    if not deck_dir.is_dir():
        print(f"deck dir does not exist: {deck_dir}", file=sys.stderr)
        return 2

    target = deck_dir / ".workbench" / "progress.json"
    previous = load_existing(target)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    artifact = args.artifact or str(previous.get("artifact") or "")
    label = args.label or str(previous.get("label") or "")

    event = {"stage": args.stage, "status": args.status, "updatedAt": now}
    history = previous.get("history")
    history = history if isinstance(history, list) else []
    history.append(event)
    history = history[-HISTORY_LIMIT:]

    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "workflow": args.workflow,
        "stage": args.stage,
        "status": args.status,
        "artifact": artifact,
        "label": label,
        "currentLabel": label,
        "updatedAt": now,
        "history": history,
    }
    if args.page_no is not None:
        payload["pageNo"] = args.page_no

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        print(f"failed to write {target}: {exc}", file=sys.stderr)
        return 3

    print(str(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
