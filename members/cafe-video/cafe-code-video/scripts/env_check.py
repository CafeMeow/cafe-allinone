#!/usr/bin/env python3
"""env_check.py — 开工前一次进程完成的环境自检（本机约 0.3 s）。

为什么不逐个探测
    逐个跑 `pip install -r requirements.txt`（分钟级）、`npx playwright --version`（慢且可能联网下载）、
    `npm ls -g`（本机约 7.5 s）、`fc-list`（Windows 无此命令）、`python3 -c ...`（Microsoft Store 存根，
    无输出退出 0）、`import scipy/librosa/edge_tts`（单次 1–3 s）——开工前的时间几乎都耗在这些上面。
    这里只用一个进程：模块用 importlib.util.find_spec（不真正导入），可执行文件查 PATH + 已知安装路径，
    node 包与 Chromium 直接看文件系统，不调用 npm/npx/pip。

用法
    python "$SKILL_DIR/scripts/env_check.py"                      # 全量体检，只对核心项判失败
    python "$SKILL_DIR/scripts/env_check.py" --need browser,tts   # 把选定技术栈的依赖也判为必须
    python "$SKILL_DIR/scripts/env_check.py" --project . --json   # 从项目目录解析 playwright/puppeteer
    --need 可选值：browser（playwright/puppeteer + Chromium）、tts（edge-tts）、music（librosa/soundfile/scipy）、
                  whisper（faster-whisper）、node-canvas（@napi-rs/canvas）

退出码
    0  核心项与 --need 指定项齐全
    1  有缺失（看 MISS 行的提示）
    2  参数错误
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys

EXIT_OK, EXIT_MISSING, EXIT_USAGE = 0, 1, 2

# 可执行文件：PATH 找不到时再看本机常见安装路径
BIN_HINTS = {
    "ffmpeg": [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe")],
    "ffprobe": [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffprobe.exe")],
    "node": [r"C:\Program Files\nodejs\node.exe"],
    "npm": [r"C:\Program Files\nodejs\npm.cmd"],
}
CJK_FONTS = ("msyh.ttc", "msyhbd.ttc", "simsun.ttc", "simhei.ttf", "Deng.ttf",
             "SourceHanSansSC-Regular.otf", "NotoSansCJK-Regular.ttc")


def find_bin(name: str) -> str | None:
    p = shutil.which(name)
    if p:
        return p
    for cand in BIN_HINTS.get(name, []):
        if cand and os.path.isfile(cand):
            return cand
    return None


def version_of(exe: str, flag: str = "--version") -> str:
    try:
        out = subprocess.run([exe, flag], capture_output=True, text=True, timeout=3).stdout
        return out.strip().splitlines()[0] if out.strip() else ""
    except Exception:
        return ""


def has_module(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except (ModuleNotFoundError, ValueError):
        return False


def node_pkg(name: str, project: str | None) -> str | None:
    """Resolve an npm package by filesystem only: project dir -> ancestors -> global npm root."""
    roots = []
    if project:
        d = os.path.abspath(project)
        while True:
            roots.append(d)
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    roots.append(os.path.join(os.environ.get("APPDATA", ""), "npm", "node_modules"))
    roots.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "npm", "node_modules"))
    for r in roots:
        p = os.path.join(r, "node_modules", name, "package.json")
        if os.path.isfile(p):
            return os.path.dirname(p)
    return None


def chromium_dir() -> str | None:
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright")
    for d in sorted(glob.glob(os.path.join(base, "chromium-*"))):
        if os.path.isdir(d):
            return d
    return None


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="cafe-code-video 开工环境自检（单进程、<1 s）")
    ap.add_argument("--project", help="视频项目目录（用于解析项目内 node_modules 的 playwright/puppeteer）")
    ap.add_argument("--need", default="", help="额外必须项：browser,tts,music,whisper,node-canvas")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args(argv)
    need = [x.strip() for x in args.need.split(",") if x.strip()]
    valid = {"browser", "tts", "music", "whisper", "node-canvas"}
    bad = [x for x in need if x not in valid]
    if bad:
        print(f"[env_check] 未知 --need 项：{', '.join(bad)}（可选：{', '.join(sorted(valid))}）", file=sys.stderr)
        return EXIT_USAGE

    rows = []  # (status, name, detail, hint, required)

    def add(ok, name, detail="", hint="", required=False):
        rows.append({"status": "OK" if ok else "MISS", "name": name, "detail": detail,
                     "hint": "" if ok else hint, "required": required})

    # --- core: 渲染与编码的最小集合 ---
    for b in ("ffmpeg", "ffprobe"):
        exe = find_bin(b)
        add(bool(exe), b, f"{version_of(exe).split(' Copyright')[0]}  {exe}" if exe else "",
            "装 FFmpeg（含 libx264/aac），或把 ffmpeg.exe 所在目录加入 PATH", True)
    node = find_bin("node")
    add(bool(node), "node", f"{version_of(node)}  {node}" if node else "",
        "装 Node.js 18+（https://nodejs.org）", True)
    for mod, pkg, hint in (("PIL", "Pillow", "pip install Pillow"), ("numpy", "numpy", "pip install numpy")):
        ok = has_module(mod)
        add(ok, pkg, "" if ok else "", hint, True)

    # --- browser: node 包 + Chromium ---
    pw = node_pkg("playwright", args.project or os.getcwd())
    pup = node_pkg("puppeteer", args.project or os.getcwd())
    browser_req = "browser" in need
    add(bool(pw or pup), "playwright|puppeteer", pw or pup or "",
        "在视频项目里 `npm i playwright`（或父目录/全局装一份，capture.mjs 会向上找）", browser_req)
    if pw or pup:
        cd = chromium_dir()
        add(bool(cd), "chromium", cd or "",
            "npx playwright install chromium（CDN 不通时先设 PLAYWRIGHT_DOWNLOAD_HOST=https://cdn.npmmirror.com/binaries/playwright）",
            browser_req)
    if "node-canvas" in need:
        nc = node_pkg("@napi-rs/canvas", args.project or os.getcwd())
        add(bool(nc), "@napi-rs/canvas", nc or "", "在视频项目里 `npm i @napi-rs/canvas`", True)

    # --- audio 相关（按需） ---
    for mod, pkg, hint, tag in (
        ("edge_tts", "edge-tts", "pip install edge-tts（需能访问 speech.platform.bing.com）", "tts"),
        ("scipy", "scipy", "pip install scipy", "music"),
        ("soundfile", "soundfile", "pip install soundfile", "music"),
        ("librosa", "librosa", "pip install librosa（节拍/特征分析才需要）", "music"),
        ("faster_whisper", "faster-whisper", "pip install faster-whisper（旁白核对才需要，首次会下载模型权重）", "whisper"),
    ):
        ok = has_module(mod)
        add(ok, pkg, "" if ok else "", hint, tag in need)

    # --- 字体（仅提示，不判失败） ---
    font_hits = []
    if os.name == "nt":
        fdir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        font_hits = [f for f in CJK_FONTS if os.path.isfile(os.path.join(fdir, f))]
        add(bool(font_hits), "CJK fonts", ", ".join(font_hits) if font_hits else "",
            "需要中文字幕时确认系统有微软雅黑/宋体，或在项目 assets/ 放字体", False)

    # --- 门禁用的 Git Bash（win_gate.ps1 需要；仅提示） ---
    bash = r"C:\Program Files\Git\bin\bash.exe"
    if os.name == "nt":
        add(os.path.isfile(bash), "git-bash", bash if os.path.isfile(bash) else "",
            "装 Git for Windows（win_gate.ps1 / .sh 门禁需要）", False)

    missing_required = [r for r in rows if r["required"] and r["status"] != "OK"]
    ok = not missing_required

    if args.json:
        print(json.dumps({"ok": ok, "python": sys.version.split()[0], "need": need,
                          "missing_required": [r["name"] for r in missing_required], "checks": rows},
                         ensure_ascii=False, indent=2))
    else:
        print(f"python  {sys.version.split()[0]}  {sys.executable}")
        for r in rows:
            tag = "" if r["required"] else "  (可选)"
            line = f"{r['status']:<4}  {r['name']:<20} {r['detail']}{tag}"
            print(line.rstrip())
            if r["hint"]:
                print(f"      -> {r['hint']}")
        if ok:
            print("READY  核心项" + (f" + {', '.join(need)}" if need else "") + "齐全")
        else:
            print("MISSING  " + ", ".join(r["name"] for r in missing_required))
    return EXIT_OK if ok else EXIT_MISSING


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
