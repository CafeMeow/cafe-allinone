#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cafe-skill-barista orchestration helper (zero model calls, stdlib only).

Subcommands:
  init      Create a unique run_dir and task_pack.json (never overwrites existing dirs).
  set-stage Update task_pack.json stage / artifacts / verdict fields.
  status    Inspect run_dir and verify artifacts against real files on disk.
  snapshot  Copy a target skill directory into <run_dir>/backups/ before editing.
  check     Run cafe-check.py AND darwin.py check, parse darwin [错误] lines for exit verdict.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent.parent
CAFE_CHECK = PKG_ROOT / "modules" / "generate" / "scripts" / "cafe-check.py"
DARWIN_PY = PKG_ROOT / "modules" / "evolve" / "scripts" / "darwin.py"
SCHEMA_VERSION = "barista_task_v1"


def now_iso() -> str:
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def load_pack(run_dir: Path) -> dict:
    p = run_dir / "task_pack.json"
    if not p.is_file():
        raise SystemExit(f"ERROR: task_pack.json not found in {run_dir}")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def save_pack(run_dir: Path, pack: dict) -> None:
    pack["updated_at"] = now_iso()
    p = run_dir / "task_pack.json"
    tmp = run_dir / "task_pack.json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def cmd_init(args) -> int:
    base = Path(args.base or os.getcwd()).resolve()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = "".join(c if (c.isalnum() or c in "-_") else "-" for c in args.slug)[:48].strip("-") or "run"
    run_dir = base / "skill-runs" / f"{stamp}-{slug}"
    idx = 1
    while run_dir.exists():
        run_dir = base / "skill-runs" / f"{stamp}-{slug}-{idx}"
        idx += 1
    (run_dir / "output").mkdir(parents=True)
    (run_dir / "backups").mkdir(parents=True)
    run_dir = Path(os.path.realpath(run_dir))
    pack = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_dir.name,
        "run_dir": str(run_dir),
        "route": args.route,
        "target_skill": str(Path(args.target).resolve()) if args.target else "",
        "stage": "init",
        "modules_invoked": [],
        "artifacts": {},
        "verdict": {},
        "evidence_level": "E0",
        "status": "running",
        "updated_at": now_iso(),
    }
    save_pack(run_dir, pack)
    print(f"RUN_DIR: {run_dir}")
    print(f"OUTPUT_DIR: {run_dir / 'output'}")
    print("TASK_PACK: initialized (schema barista_task_v1)")
    return 0


def cmd_set_stage(args) -> int:
    run_dir = Path(args.run).resolve()
    pack = load_pack(run_dir)
    pack["stage"] = args.stage
    if args.target:
        pack["target_skill"] = str(Path(args.target).resolve())
    if args.evidence:
        pack["evidence_level"] = args.evidence
    if args.status:
        pack["status"] = args.status
    if args.module:
        mods = set(pack.get("modules_invoked", []))
        mods.update(args.module)
        pack["modules_invoked"] = sorted(mods)
    for kv in args.artifact or []:
        if "=" not in kv:
            raise SystemExit(f"ERROR: --artifact expects key=path, got {kv}")
        k, v = kv.split("=", 1)
        pack["artifacts"][k] = v
    for kv in args.verdict or []:
        if "=" not in kv:
            raise SystemExit(f"ERROR: --verdict expects key=value, got {kv}")
        k, v = kv.split("=", 1)
        pack["verdict"][k] = v
    save_pack(run_dir, pack)
    print(f"OK: stage={pack['stage']} status={pack['status']} evidence={pack['evidence_level']}")
    return 0


def artifact_state(path_str: str) -> tuple[str, str]:
    p = Path(path_str)
    if p.is_file():
        sz = p.stat().st_size
        return ("OK" if sz > 0 else "EMPTY"), f"file, {sz} bytes"
    if p.is_dir():
        files = sum(len(fn) for _, _, fn in os.walk(p))
        has_md = (p / "SKILL.md").is_file()
        return "OK", f"dir, {files} files, SKILL.md={'yes' if has_md else 'no'}"
    return "MISSING", "not on disk"


def cmd_status(args) -> int:
    run_dir = Path(args.run).resolve()
    pack = load_pack(run_dir)
    print(f"run_id={pack['run_id']} route={pack['route']} stage={pack['stage']} status={pack['status']} evidence={pack['evidence_level']}")
    print(f"target_skill={pack['target_skill'] or '(none yet)'}")
    arts = pack.get("artifacts", {})
    if not arts:
        print("artifacts: (none registered yet)")
    else:
        print("artifacts (disk truth):")
        for k, v in arts.items():
            st, info = artifact_state(v)
            print(f"  [{st}] {k}: {v} ({info})")
    return 0


def cmd_snapshot(args) -> int:
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"ERROR: target skill dir not found: {target}")
        return 1
    run_dir = Path(args.run).resolve()
    load_pack(run_dir)
    stamp = dt.datetime.now().strftime("%H%M%S")
    dst = run_dir / "backups" / f"{target.name}-{stamp}"
    idx = 1
    while dst.exists():
        dst = run_dir / "backups" / f"{target.name}-{stamp}-{idx}"
        idx += 1
    shutil.copytree(target, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    pack = load_pack(run_dir)
    pack["artifacts"][f"snapshot_{dst.name}"] = str(dst)
    save_pack(run_dir, pack)
    print(f"SNAPSHOT_DIR: {dst}")
    return 0


def run_sub(cmd: list[str]) -> tuple[int, str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def cmd_check(args) -> int:
    target = Path(args.target).resolve()
    if not (target / "SKILL.md").is_file():
        print(f"BARISTA CHECK: FAIL (SKILL.md not found in {target})")
        return 1
    print(f"== 1/2 cafe-check.py (Cafe contract 8 items) -> {target} ==")
    cafe_ok = False
    if CAFE_CHECK.is_file():
        rc, out = run_sub([sys.executable, str(CAFE_CHECK), str(target)])
        print(out.strip())
        cafe_ok = (rc == 0 and "RESULT: PASS" in out)
    else:
        print(f"MISSING checker: {CAFE_CHECK}")

    print(f"\n== 2/2 darwin.py check (general static E0) -> {target} ==")
    darwin_err = -1
    if DARWIN_PY.is_file():
        rc, out = run_sub([sys.executable, str(DARWIN_PY), "check", str(target)])
        print(out.strip())
        # darwin.py check returns exit 0 even with errors; count literal [错误] detail lines.
        darwin_err = sum(1 for line in out.splitlines() if line.lstrip().startswith("[错误]"))
    else:
        print(f"MISSING script: {DARWIN_PY}")

    ok = cafe_ok and darwin_err == 0
    print(f"\nBARISTA CHECK: {'PASS' if ok else 'FAIL'} (cafe-check={'PASS' if cafe_ok else 'FAIL'}, darwin_errors={darwin_err})")
    return 0 if ok else 1


def cmd_export_tests(args) -> int:
    src = Path(args.exam_json).resolve()
    if not src.is_file():
        print(f"ERROR: exam json not found: {src}")
        return 1
    data = json.loads(src.read_text(encoding="utf-8"))
    items = data.get("tasks", []) if isinstance(data, dict) else data
    if not isinstance(items, list) or not items:
        print("ERROR: no tasks found in exam json")
        return 1
    out_items = []
    n = len(items)
    for i, it in enumerate(items, 1):
        if not isinstance(it, dict) or not str(it.get("task", "")).strip():
            print(f"ERROR: task #{i} missing non-empty 'task' field")
            return 1
        # Last 2 items become holdout when we have at least 4 tasks (darwin default dev>=2, holdout>=2)
        split = "holdout" if (n >= 4 and i > n - 2) else "dev"
        checks = [str(c) for c in (it.get("rubrics") or it.get("checks") or []) if str(c).strip()]
        out_items.append({"id": f"t{i}", "prompt": str(it["task"]).strip(), "checks": checks, "files": [], "split": split})
    run_dir = Path(args.run).resolve()
    pack = load_pack(run_dir)
    tdir = run_dir / "tests"
    tdir.mkdir(exist_ok=True)
    dst = tdir / "test-prompts.json"
    dst.write_text(json.dumps(out_items, ensure_ascii=False, indent=2), encoding="utf-8")
    ndev = sum(1 for t in out_items if t["split"] == "dev")
    nhold = n - ndev
    pack["artifacts"]["darwin_test_prompts"] = str(dst)
    save_pack(run_dir, pack)
    print(f"TESTS_JSON: {dst}")
    print(f"converted {n} tasks -> darwin format (dev={ndev}, holdout={nhold})")
    if ndev < 2 or nhold < 2:
        print("WARN: fewer than 2 dev or holdout items; darwin expects dev 2 + holdout 2 for full protocol")
    return 0


def cmd_blind_prep(args) -> int:
    import random
    ga, gb = Path(args.group_a).resolve(), Path(args.group_b).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("t*_*.md"):
        f.unlink()

    def read_group(d: Path) -> dict[int, str]:
        pairs = []
        for f in d.iterdir():
            m = re.fullmatch(r"task_(\d+)\.(?:md|txt)", f.name) if f.is_file() else None
            if m:
                pairs.append((int(m.group(1)), f))
        if not pairs:
            raise SystemExit(f"ERROR: no task_<N>.md files in {d}")
        return {i: p.read_text(encoding="utf-8") for i, p in sorted(pairs)}

    a_map, b_map = read_group(ga), read_group(gb)
    common = sorted(set(a_map) & set(b_map))
    only_a = sorted(set(a_map) - set(b_map))
    only_b = sorted(set(b_map) - set(a_map))
    if not common:
        raise SystemExit("ERROR: group A and group B have no matching task_<N> ids")
    if only_a or only_b:
        print(f"WARN: unmatched task ids ignored -> only in A: {only_a}, only in B: {only_b}")

    rng = random.Random(args.seed if args.seed is not None else None)
    key = {"seed": args.seed, "pairs": {}}
    for idx, tid_num in enumerate(common, 1):
        pid = f"t{idx}"
        first_is_a = rng.random() < 0.5
        for slot, is_a in [(1, first_is_a), (2, not first_is_a)]:
            content = (a_map if is_a else b_map)[tid_num]
            (out / f"{pid}_{slot}.md").write_text(content, encoding="utf-8")
            key["pairs"][f"{pid}_{slot}"] = "A" if is_a else "B"
    key["source_group_a"] = str(ga)
    key["source_group_b"] = str(gb)
    key["count"] = len(common)
    (out / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BLIND_DIR: {out}")
    print(f"prepared {len(common)} pairs -> {len(common)*2} anonymous answer files (t1_1.md ...). Keep key.json away from Judge.")
    return 0


def cmd_blind_score(args) -> int:
    import statistics
    bdir = Path(args.blind_dir).resolve()
    key_p = bdir / "key.json"
    if not key_p.is_file():
        raise SystemExit(f"ERROR: key.json not found in {bdir}")
    key = json.loads(key_p.read_text(encoding="utf-8"))
    kmap = key["pairs"]
    raw = json.loads(Path(args.verdicts).resolve().read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        verdicts = raw.get("verdicts") or raw.get("results")
    else:
        verdicts = raw
    if not isinstance(verdicts, list):
        raise SystemExit("ERROR: verdicts JSON must be a list of {task, checks_1, checks_2}")

    by_task = {}
    for v in verdicts:
        t = str(v.get("task", "")).strip()
        by_task[t] = v

    pids = sorted({m.group(1) for m in (re.fullmatch(r"(t\d+)_[12]", k) for k in kmap) if m}, key=lambda s: int(s[1:]))
    rows = []
    a_rates, b_rates = [], []
    for pid in pids:
        v = by_task.get(pid)
        if not v:
            print(f"WARN: missing verdict for {pid}, skipped")
            continue
        c1 = [bool(x) for x in (v.get("checks_1") or [])]
        c2 = [bool(x) for x in (v.get("checks_2") or [])]
        r1 = sum(c1) / len(c1) if c1 else 0.0
        r2 = sum(c2) / len(c2) if c2 else 0.0
        k1 = key["pairs"][f"{pid}_1"]
        k2 = key["pairs"][f"{pid}_2"]
        a_rate, b_rate = (r1, r2) if k1 == "A" else (r2, r1)
        winner = "A" if a_rate > b_rate + 1e-9 else ("B" if b_rate > a_rate + 1e-9 else "tie")
        a_rates.append(a_rate)
        b_rates.append(b_rate)
        rows.append({"task": pid, "A_rate": round(a_rate, 4), "B_rate": round(b_rate, 4), "winner": winner})

    if not rows:
        raise SystemExit("ERROR: no matched verdicts to score")
    a_mean = round(statistics.mean(a_rates), 4)
    b_mean = round(statistics.mean(b_rates), 4)
    summary = {
        "n_tasks": len(rows),
        "group_A_mean": a_mean,
        "group_B_mean": b_mean,
        "delta_pp": round((a_mean - b_mean) * 100, 2),
        "A_wins": sum(1 for r in rows if r["winner"] == "A"),
        "B_wins": sum(1 for r in rows if r["winner"] == "B"),
        "ties": sum(1 for r in rows if r["winner"] == "tie"),
        "per_task": rows,
        "source_group_a": key.get("source_group_a", ""),
        "source_group_b": key.get("source_group_b", ""),
    }
    out_json = bdir / "score_summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SCORE_JSON: {out_json}")
    print(f"A 均分={a_mean:.1%}  B 均分={b_mean:.1%}  净增益={summary['delta_pp']:+.1f} 个百分点 | 胜/负/平 = {summary['A_wins']}/{summary['B_wins']}/{summary['ties']}")
    print("| 题号 | A组通过率 | B组通过率 | 胜方 |")
    print("|---|---|---|---|")
    for r in rows:
        print(f"| {r['task']} | {r['A_rate']:.0%} | {r['B_rate']:.0%} | {r['winner']} |")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="cafe-skill-barista orchestration helper")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="create unique run_dir and task_pack.json")
    p_init.add_argument("--route", required=True, help="P1..P7")
    p_init.add_argument("--slug", required=True, help="short slug for directory name")
    p_init.add_argument("--base", default="", help="base dir containing skill-runs/ (default: cwd)")
    p_init.add_argument("--target", default="", help="optional existing target skill path")
    p_init.set_defaults(func=cmd_init)

    p_ss = sub.add_parser("set-stage", help="update stage and artifacts in task_pack.json")
    p_ss.add_argument("--run", required=True)
    p_ss.add_argument("--stage", required=True)
    p_ss.add_argument("--target", default="")
    p_ss.add_argument("--module", action="append", default=[])
    p_ss.add_argument("--artifact", action="append", default=[])
    p_ss.add_argument("--verdict", action="append", default=[])
    p_ss.add_argument("--evidence", choices=["E0", "E1", "E2", "E3"], default="")
    p_ss.add_argument("--status", choices=["running", "done", "partial", "stopped"], default="")
    p_ss.set_defaults(func=cmd_set_stage)

    p_st = sub.add_parser("status", help="show task_pack vs disk truth")
    p_st.add_argument("--run", required=True)
    p_st.set_defaults(func=cmd_status)

    p_sn = sub.add_parser("snapshot", help="backup target skill into run_dir/backups/")
    p_sn.add_argument("--target", required=True)
    p_sn.add_argument("--run", required=True)
    p_sn.set_defaults(func=cmd_snapshot)

    p_ck = sub.add_parser("check", help="run cafe-check + darwin check and aggregate verdict")
    p_ck.add_argument("--target", required=True)
    p_ck.set_defaults(func=cmd_check)

    p_ex = sub.add_parser("export-tests", help="convert exam tasks.json to darwin --tests test-prompts.json")
    p_ex.add_argument("--exam-json", required=True)
    p_ex.add_argument("--run", required=True)
    p_ex.set_defaults(func=cmd_export_tests)

    p_bp = sub.add_parser("blind-prep", help="anonymize task_<N>.md answers from two groups for blind judging")
    p_bp.add_argument("--group-a", required=True, help="group A answer dir (e.g. with_skill_answers)")
    p_bp.add_argument("--group-b", required=True, help="group B answer dir (e.g. baseline_answers)")
    p_bp.add_argument("--out", required=True, help="output blind dir (contains key.json, never send key to Judge)")
    p_bp.add_argument("--seed", type=int, default=None)
    p_bp.set_defaults(func=cmd_blind_prep)

    p_bs = sub.add_parser("blind-score", help="unblind judge rubric booleans and compute pass rates / wins")
    p_bs.add_argument("--blind-dir", required=True, help="dir containing key.json from blind-prep")
    p_bs.add_argument("--verdicts", required=True, help="Judge JSON: [{task, checks_1, checks_2}]")
    p_bs.set_defaults(func=cmd_blind_score)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
