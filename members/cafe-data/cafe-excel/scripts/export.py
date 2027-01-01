#!/usr/bin/env python3
"""export.py — 表格导出：全包唯一出口，别再每个能力叶各写一份 ExcelWriter。

为什么需要它
    `pd.ExcelWriter(engine='openpyxl')` + 表头样式 + 列宽 + 冻结 + 数字格式，
    这套样板以前在 10 个文件里各有一份，样式还互不一致。

用法
    python export.py --in result.parquet --out result.xlsx
    python export.py --in data.csv --out 报表.xlsx --style financial --freeze B2
    python export.py --in data.parquet --out out.xlsx --json

样式档位
    plain         只写数据，不动格式（默认以外的原样交付）
    professional  表头加粗＋底色、自动列宽、冻结首行、加自动筛选、外框细边（默认）
    financial     在 professional 基础上加数字格式：金额 #,##0、百分比 0.0%、负数括号、零显示 -

退出码
    0  正常
    2  不支持的输入格式
    3  读取失败
    4  数据为空
    5  写出失败

交付纪律（与 SKILL.md 的「写入纪律」一致）
    - 本脚本只负责"把算好的表写出去"，不做计算，也不硬编码结果。
    - 若表里含公式，写出后必须用 LibreOffice 重算一遍再交付；
      否则所有读缓存值的工具（pandas / data_only=True）读到的公式单元格都是 None。
"""

from __future__ import annotations

import argparse
import json
import os
import sys

EXIT_OK = 0
EXIT_UNSUPPORTED = 2
EXIT_READ_FAIL = 3
EXIT_EMPTY = 4
EXIT_WRITE_FAIL = 5

READERS = {
    ".csv": lambda p: __import__("pandas").read_csv(p),
    ".tsv": lambda p: __import__("pandas").read_csv(p, sep="\t"),
    ".parquet": lambda p: __import__("pandas").read_parquet(p),
    ".pq": lambda p: __import__("pandas").read_parquet(p),
    ".json": lambda p: __import__("pandas").read_json(p),
    ".xlsx": lambda p: __import__("pandas").read_excel(p),
    ".xlsm": lambda p: __import__("pandas").read_excel(p),
}

HEADER_FILL = "D9D2C9"
BORDER_COLOR = "BFB7AC"


def load_frame(path: str):
    import pandas as pd

    ext = os.path.splitext(path)[1].lower()
    reader = READERS.get(ext)
    if reader is None:
        raise ValueError(f"不支持的输入格式：{ext or '（无）'}")
    df = reader(path)
    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(df)
    if df.empty:
        raise EOFError("数据为空")
    return df


def _autofit(ws, df) -> None:
    for idx, col in enumerate(df.columns, start=1):
        width = max(len(str(col)), *(len(str(v)) for v in df[col].head(200)))
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = min(max(width + 4, 10), 42)


def _style(ws, df, style: str, freeze: str | None, autofit: bool) -> None:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color=BORDER_COLOR)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for cell in ws[1]:
        cell.font = Font(bold=True, color="33312E")
        cell.fill = PatternFill("solid", fgColor=HEADER_FILL)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    if style in ("professional", "financial"):
        ws.freeze_panes = freeze or "A2"
        ws.auto_filter.ref = ws.dimensions
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                cell.border = border

    if style == "financial":
        import pandas as pd

        for idx, col in enumerate(df.columns, start=1):
            name = str(col)
            letter = get_column_letter(idx)
            if pd.api.types.is_float_dtype(df[col]):
                fmt = "0.0%" if any(k in name for k in ("比", "率", "占比", "%")) else "#,##0;(#,##0);-"
                for cell in ws[letter][1:]:
                    cell.number_format = fmt

    if autofit:
        _autofit(ws, df)


def write_xlsx(df, out: str, sheet: str = "Sheet1", style: str = "professional",
               freeze: str | None = None, autofit: bool = True) -> str:
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with __import__("pandas").ExcelWriter(out, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet[:31] or "Sheet1", index=False)
        _style(writer.sheets[sheet[:31] or "Sheet1"], df, style, freeze, autofit)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="把 DataFrame 写成带格式的 xlsx")
    ap.add_argument("--in", dest="src", required=True, help="输入文件（csv/tsv/parquet/json/xlsx）")
    ap.add_argument("--out", dest="dst", required=True, help="输出 xlsx 路径")
    ap.add_argument("--sheet", default="Sheet1", help="工作表名（超过 31 字符会截断）")
    ap.add_argument("--style", choices=["plain", "professional", "financial"], default="professional")
    ap.add_argument("--freeze", default=None, help="冻结窗格坐标，如 B2；默认首行")
    ap.add_argument("--no-autofit", action="store_true", help="不自动列宽")
    ap.add_argument("--json", action="store_true", help="输出 JSON 结果")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.src):
        print(f"[export] 输入不存在：{args.src}", file=sys.stderr)
        return EXIT_READ_FAIL
    if os.path.splitext(args.dst)[1].lower() not in (".xlsx", ".xlsm"):
        print("[export] 输出必须是 .xlsx 或 .xlsm", file=sys.stderr)
        return EXIT_UNSUPPORTED

    try:
        df = load_frame(args.src)
    except ValueError as exc:
        print(f"[export] {exc}", file=sys.stderr)
        return EXIT_UNSUPPORTED
    except EOFError as exc:
        print(f"[export] {exc}", file=sys.stderr)
        return EXIT_EMPTY
    except Exception as exc:
        print(f"[export] 读取失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_READ_FAIL

    try:
        out = write_xlsx(df, args.dst, args.sheet, args.style, args.freeze, not args.no_autofit)
    except Exception as exc:
        print(f"[export] 写出失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_WRITE_FAIL

    info = {"out": out, "rows": int(df.shape[0]), "cols": int(df.shape[1]),
            "bytes": os.path.getsize(out), "style": args.style}
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print(f"[export] {info['rows']} 行 × {info['cols']} 列 → {out}（{info['bytes']/1024:.1f} KB，{args.style}）")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
