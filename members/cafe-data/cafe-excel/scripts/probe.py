#!/usr/bin/env python3
"""probe.py — 表格文件探针：不加载数据，先量清规模再决定读法。

为什么需要它
    同一份 Excel 该用 pandas 直读、Parquet 中转、流式读取还是拆表，只由行数决定。
    这个判断以前散在多个 SKILL.md 里手抄，现在只留这一处。

用法
    python probe.py <文件路径> [--json] [--max-sheets N]

输出
    默认人类可读；--json 输出机器可读（供上游路由直接消费）。
    关键字段：kind / total_rows / strategy / reason / per_sheet

读法档位（与 cafe-large-file 的门槛表一致）
    < 10,000            direct     pandas 直读
    10,000 – 100,000    parquet    读一次转 Parquet，后续读 Parquet
    100,000 – 1,048,576 stream     openpyxl read_only 流式 + 分块落 Parquet
    > 1,048,576         split      Excel 单表上限，必须拆表或改 CSV

退出码
    0  正常
    2  不支持的格式（不是表格文件）
    3  文件不存在或无法打开
    4  文件为空（0 行或 0 sheet）

示例
    python probe.py big.xlsx --json
    python probe.py data.csv
"""

from __future__ import annotations

import argparse
import json
import os
import sys

EXIT_OK = 0
EXIT_UNSUPPORTED = 2
EXIT_UNREADABLE = 3
EXIT_EMPTY = 4

THRESHOLDS = (10_000, 100_000, 1_048_576)

EXCEL_EXT = {".xlsx", ".xlsm", ".xltx", ".xltm"}
CSV_EXT = {".csv", ".tsv", ".txt"}
PARQUET_EXT = {".parquet", ".pq"}


def decide(total_rows: int) -> tuple[str, str]:
    """按行数给出读法与理由。"""
    lo, mid, hard = THRESHOLDS
    if total_rows > hard:
        return "split", f"超过 Excel 单表上限 {hard} 行，必须拆表或改 CSV"
    if total_rows >= mid:
        return "stream", f"≥{mid} 行，pd.read_excel 会 OOM/超时，用 openpyxl read_only 流式"
    if total_rows >= lo:
        return "parquet", f"≥{lo} 行，读一次转 Parquet，后续全读 Parquet"
    return "direct", f"<{lo} 行，pandas 直读即可"


def probe_excel(path: str, max_sheets: int | None) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheets = []
    try:
        for idx, name in enumerate(wb.sheetnames):
            if max_sheets is not None and idx >= max_sheets:
                break
            ws = wb[name]
            rows = 0
            cols = 0
            for row in ws.iter_rows(values_only=True):
                if any(c is not None and str(c).strip() != "" for c in row):
                    rows += 1
                    cols = max(cols, len(row))
            sheets.append({"name": name, "rows": rows, "cols": cols})
    finally:
        wb.close()

    total = sum(s["rows"] for s in sheets)
    return {"kind": "excel", "per_sheet": sheets, "total_rows": total}


def probe_csv(path: str) -> dict:
    rows = 0
    cols = 0
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        header = fh.readline()
        cols = max(len(header.rstrip("\n").split(",")), 0)
        for _ in fh:
            rows += 1
    return {
        "kind": "csv",
        "per_sheet": [{"name": os.path.basename(path), "rows": rows, "cols": cols}],
        "total_rows": rows,
    }


def probe_parquet(path: str) -> dict:
    import pyarrow.parquet as pq

    meta = pq.ParquetFile(path).metadata
    return {
        "kind": "parquet",
        "per_sheet": [{"name": os.path.basename(path), "rows": meta.num_rows, "cols": meta.num_columns}],
        "total_rows": meta.num_rows,
    }


def probe(path: str, max_sheets: int | None = None) -> dict:
    ext = os.path.splitext(path)[1].lower()
    if ext in EXCEL_EXT:
        info = probe_excel(path, max_sheets)
    elif ext in CSV_EXT:
        info = probe_csv(path)
    elif ext in PARQUET_EXT:
        info = probe_parquet(path)
    else:
        raise ValueError(f"不支持的扩展名：{ext or '（无）'}")

    strategy, reason = decide(info["total_rows"])
    info.update(
        {
            "path": os.path.abspath(path),
            "bytes": os.path.getsize(path),
            "strategy": strategy,
            "reason": reason,
            "thresholds": {"direct": THRESHOLDS[0], "parquet": THRESHOLDS[1], "hard_limit": THRESHOLDS[2]},
        }
    )
    return info


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="表格文件探针：量清规模，给出读法建议")
    ap.add_argument("path", help="文件路径（.xlsx/.xlsm/.csv/.tsv/.parquet）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--max-sheets", type=int, default=None, help="最多探测多少个 sheet（默认全部）")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.path):
        print(f"[probe] 文件不存在：{args.path}", file=sys.stderr)
        return EXIT_UNREADABLE

    try:
        info = probe(args.path, args.max_sheets)
    except ValueError as exc:
        print(f"[probe] {exc}", file=sys.stderr)
        return EXIT_UNSUPPORTED
    except Exception as exc:  # 打不开、损坏、缺依赖
        print(f"[probe] 无法读取：{type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_UNREADABLE

    if info["total_rows"] == 0:
        info["strategy"] = "empty"
        info["reason"] = "文件没有任何有效数据行"
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(f"[probe] 空文件：{args.path}")
        return EXIT_EMPTY

    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print(f"文件      {info['path']}")
        print(f"类型      {info['kind']}   {info['bytes']/1024:.1f} KB")
        for s in info["per_sheet"]:
            print(f"  - {s['name']}: {s['rows']} 行 × {s['cols']} 列")
        print(f"总行数    {info['total_rows']}")
        print(f"建议读法  {info['strategy']}  ({info['reason']})")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
