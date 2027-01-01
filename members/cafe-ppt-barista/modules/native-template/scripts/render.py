#!/usr/bin/env python3
"""pptx -> 逐页 PNG + 联系表（contact_sheet.png），用于目视复核。

渲染优先级（--engine auto 默认）：
  1. Windows 本机 PowerPoint / WPS COM：直接调用每页 Slide.Export(..., "PNG", w, h)
     逐页导出 PNG（不经 PDF 虚拟打印机，避免部分 WPS 环境导出 PDF 变文字流页的问题）。
  2. LibreOffice（soffice）转 PDF，再用 PyMuPDF 拆成 PNG（Linux / macOS / Docker 常用）。
  3. 两者都不可用：输出 JSON 说明并以退出码 3 结束——这只代表「未生成预览图」，
     调用方不得因此阻塞 PPTX 交付（但必须在交付说明中如实注明未做视觉看图复核）。

用法：
    python scripts/render.py deck.pptx
    python scripts/render.py deck.pptx --out preview/ --dpi 144 --engine com
"""

import argparse
import json
import os
import shutil
import subprocess
import sys


def _com_export_png(pptx, outdir, width, height, expect_pages):
    """通过 PowerShell COM 逐页导出 PNG；成功返回 PNG 路径列表，失败返回 None。"""
    if sys.platform != "win32" and os.name != "nt":
        return None
    ps_exe = (shutil.which("powershell") or shutil.which("powershell.exe")
              or os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                              "System32", "WindowsPowerShell", "v1.0", "powershell.exe"))
    if not os.path.exists(ps_exe):
        return None

    def esc(p):
        return os.path.abspath(p).replace("'", "''")

    ps_script = f"""
$ErrorActionPreference = "Stop"
$src = '{esc(pptx)}'
$outDir = '{esc(outdir)}'
$app = New-Object -ComObject PowerPoint.Application
try {{
  $pres = $app.Presentations.Open($src, -1, 0, 0)
  try {{
    $count = $pres.Slides.Count
    for ($i = 1; $i -le $count; $i++) {{
      $p = Join-Path $outDir ("p{{0:D2}}.png" -f $i)
      $pres.Slides.Item($i).Export($p, "PNG", {width}, {height})
    }}
  }} finally {{
    $pres.Close()
  }}
}} finally {{
  try {{ if ($app.Presentations.Count -eq 0) {{ $app.Quit() }} }} catch {{}}
}}
"""
    # 必须写 UTF-8 BOM（utf-8-sig），否则 Windows PowerShell 5.1 会把中文路径按 ANSI 解码
    script_path = os.path.join(outdir, "_render_com.ps1")
    with open(script_path, "w", encoding="utf-8-sig") as f:
        f.write(ps_script)
    try:
        r = subprocess.run(
            [ps_exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script_path],
            capture_output=True, text=True, timeout=300)
    except Exception:
        return None
    finally:
        try:
            os.remove(script_path)
        except OSError:
            pass
    if r.returncode != 0:
        return None

    pages = []
    for i in range(1, expect_pages + 1):
        p = os.path.join(outdir, f"p{i:02d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 0:
            pages.append(p)
    return pages if len(pages) == expect_pages else None


def _soffice_pdf(pptx, outdir):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    r = subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", pptx, "--outdir", outdir],
        capture_output=True, timeout=600)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(pptx))[0] + ".pdf")
    if r.returncode != 0 or not os.path.exists(pdf):
        return None
    return pdf


def _pdf_to_png(pdf, outdir, dpi):
    try:
        import pymupdf as fitz
    except ImportError:
        try:
            import fitz
        except ImportError:
            return None
    doc = fitz.open(pdf)
    pages = []
    for i, page in enumerate(doc, 1):
        p = os.path.join(outdir, f"p{i:02d}.png")
        page.get_pixmap(dpi=dpi).save(p)
        pages.append(p)
    doc.close()
    return pages


def make_contact_sheet(pages, outdir, thumb_w=800, cols=2):
    """把逐页 PNG 拼成一张联系表，方便一次看全册节奏与版式重复。"""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    if not pages:
        return None
    ims = [Image.open(p).convert("RGB") for p in pages]
    ratio = ims[0].height / ims[0].width
    tw, th = thumb_w, int(round(thumb_w * ratio))
    pad, label_h = 16, 30
    rows = (len(ims) + cols - 1) // cols
    W = cols * tw + (cols + 1) * pad
    H = rows * (th + label_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (238, 238, 238))
    draw = ImageDraw.Draw(canvas)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + label_h + pad)
        canvas.paste(im.resize((tw, th), Image.LANCZOS), (x, y + label_h))
        draw.text((x + 4, y + 6), f"P{i + 1:02d}", fill=(40, 40, 40))
    path = os.path.join(outdir, "contact_sheet.png")
    canvas.save(path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--out", default=None, help="图片目录，默认 <pptx 所在目录>/preview")
    ap.add_argument("--dpi", type=int, default=144, help="COM 下换算像素宽高的依据（144dpi≈1920×1080）")
    ap.add_argument("--engine", choices=["auto", "com", "soffice"], default="auto")
    ap.add_argument("--no-sheet", action="store_true", help="不生成 contact_sheet.png")
    a = ap.parse_args()

    if not os.path.exists(a.pptx):
        sys.exit(2)
    pptx = os.path.abspath(a.pptx)
    root = os.path.dirname(pptx)
    out = os.path.abspath(a.out or os.path.join(root, "preview"))
    os.makedirs(out, exist_ok=True)

    from pptx import Presentation
    prs = Presentation(pptx)
    n_pages = len(prs.slides)
    w_px = int(round(prs.slide_width / 914400 * a.dpi))
    h_px = int(round(prs.slide_height / 914400 * a.dpi))

    pages, engine_used, err = None, None, None
    if a.engine in ("auto", "com"):
        pages = _com_export_png(pptx, out, w_px, h_px, n_pages)
        if pages:
            engine_used = "com"
        elif a.engine == "com":
            err = "PowerPoint/WPS COM 逐页导出 PNG 失败或本机不可用"

    if pages is None and a.engine in ("auto", "soffice"):
        pdf = _soffice_pdf(pptx, out)
        if pdf:
            pages = _pdf_to_png(pdf, out, a.dpi)
            if pages:
                engine_used = "soffice"
        if pages is None and not err:
            err = "LibreOffice(soffice) 不可用或未装 PyMuPDF，无法生成预览"

    if not pages:
        info = {"rendered": False, "engine": None, "pages": 0, "reason": err,
                "hint": "预览不可用不阻塞交付；请如实告知用户未做视觉看图复核。"}
        print(json.dumps(info, ensure_ascii=False))
        sys.exit(3)

    sheet = None if a.no_sheet else make_contact_sheet(pages, out)
    info = {"rendered": True, "engine": engine_used, "pages": len(pages),
            "dir": out, "images": pages, "contact_sheet": sheet}
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
