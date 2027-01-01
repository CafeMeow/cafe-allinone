#!/usr/bin/env python3
"""preflight.py — 跑任何成员之前，先确认它的依赖到底在不在。

为什么需要
    SKILL.md 里写的库不等于机器上装了。缺 python-docx 时，只有运行到中途才会
    ImportError；缺 soffice 时，公式重算与渲染目检会静默失败。这个脚本把"缺什么"
    在开工前一次性报出来。

用法
    python scripts/preflight.py                 # 检查全部有 requires 的成员
    python scripts/preflight.py --member cafe-excel
    python scripts/preflight.py --json          # 机器可读
    python scripts/preflight.py --strict        # 环境变量缺失也算失败
    python scripts/preflight.py --only-missing  # 只打印有缺失的成员

判定口径
    python  按"导入名"用 importlib.util.find_spec 探测（包名→导入名有映射表）
    bin     先查 PATH，再查本机已知安装路径（AutoCAD / poppler / Anaconda 等）
    env     默认只告警（缺失即该项能力降级），--strict 时计为失败

退出码
    0  全部满足
    1  存在缺失
    2  registry.yaml 读不到或解析失败
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_BAD_REGISTRY = 2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "registry.yaml")

# 发布名 -> 导入名
MODULE_OF = {
    "python-docx": "docx", "python-pptx": "pptx", "PyMuPDF": "fitz", "Pillow": "PIL",
    "opencv-python": "cv2", "opencv-python-headless": "cv2", "PyYAML": "yaml",
    "beautifulsoup4": "bs4", "scikit-learn": "sklearn", "python-dotenv": "dotenv",
    "XlsxWriter": "xlsxwriter", "fonttools": "fontTools", "pdfminer.six": "pdfminer",
    "edge-tts": "edge_tts", "CairoSVG": "cairosvg", "PyMuPDFb": "fitz",
    "agent-client-protocol": "acp", "skia-pathops": "pathops", "deepxiv-sdk": "deepxiv_sdk",
}

# 本机常见但不在 PATH 的可执行文件
BIN_HINTS = {
    "accoreconsole": [r"C:\Program Files\Autodesk\AutoCAD 2022\accoreconsole.exe"],
    "ODAFileConverter": [r"C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe"],
    "pdftoppm": [r"C:\Program Files (x86)\poppler-25.12.0\Library\bin\pdftoppm.exe"],
    "pdftotext": [r"C:\Program Files (x86)\poppler-25.12.0\Library\bin\pdftotext.exe"],
    "pdfimages": [r"C:\Program Files (x86)\poppler-25.12.0\Library\bin\pdfimages.exe"],
    "pandoc": [r"C:\ProgramData\anaconda3\Library\bin\pandoc.exe"],
    "node": [r"C:\Program Files\nodejs\node.exe"],
    "npm": [r"C:\Program Files\nodejs\npm.cmd"],
    "soffice": [r"C:\Program Files\LibreOffice\program\soffice.exe", r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"],
    "libreoffice": [r"C:\Program Files\LibreOffice\program\soffice.exe", r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"],
    "qpdf": [r"C:\Program Files\qpdf\bin\qpdf.exe", r"C:\ProgramData\chocolatey\bin\qpdf.exe"],
    "ffmpeg": [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe")],
    "ffprobe": [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffprobe.exe")],
}


def has_module(dist_name: str) -> bool:
    mod = MODULE_OF.get(dist_name, dist_name.replace("-", "_"))
    try:
        return importlib.util.find_spec(mod) is not None
    except (ModuleNotFoundError, ValueError):
        return False


def has_bin(name: str) -> bool:
    if shutil.which(name):
        return True
    for cand in BIN_HINTS.get(name, []):
        if cand and os.path.isfile(cand):
            return True
    return False


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="成员依赖前置自检")
    ap.add_argument("--member", help="只检查某个成员 id")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="环境变量缺失也算失败")
    ap.add_argument("--only-missing", action="store_true", help="只输出有缺失的成员")
    args = ap.parse_args(argv)

    try:
        import yaml
    except ImportError:
        print("[preflight] 需要 PyYAML：pip install pyyaml", file=sys.stderr)
        return EXIT_BAD_REGISTRY
    try:
        data = yaml.safe_load(open(REG, encoding="utf-8"))
    except Exception as exc:
        print(f"[preflight] 读不到 registry.yaml：{exc}", file=sys.stderr)
        return EXIT_BAD_REGISTRY

    report, failed = [], 0
    for member in data.get("members", []):
        if args.member and member["id"] != args.member:
            continue
        req = member.get("requires") or {}
        miss_py = [p for p in req.get("python", []) if not has_module(p)]
        miss_bin = [b for b in req.get("bin", []) if not has_bin(b)]
        miss_env = [e for e in req.get("env_optional", []) if not os.environ.get(e)]
        hard = bool(miss_py or miss_bin or (args.strict and miss_env))
        if not req:
            continue
        failed += 1 if hard else 0
        report.append({
            "id": member["id"], "ok": not hard,
            "missing_python": miss_py, "missing_bin": miss_bin, "missing_env": miss_env,
        })

    if args.json:
        print(json.dumps({"total": len(report), "failed": failed, "members": report},
                         ensure_ascii=False, indent=2))
    else:
        shown = [r for r in report if (not r["ok"] or not args.only_missing)]
        for r in shown:
            mark = "OK  " if r["ok"] else "MISS"
            bits = []
            if r["missing_python"]:
                bits.append("python: " + ", ".join(r["missing_python"]))
            if r["missing_bin"]:
                bits.append("bin: " + ", ".join(r["missing_bin"]))
            if r["missing_env"]:
                bits.append("env(可选缺失): " + ", ".join(r["missing_env"]))
            print(f"{mark}  {r['id']:<34} {'｜'.join(bits)}")
        print(f"\n共 {len(report)} 个声明了 requires 的成员，{failed} 个存在硬缺失")

    return EXIT_OK if failed == 0 else EXIT_MISSING


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
