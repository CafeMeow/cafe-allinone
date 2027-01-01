#!/usr/bin/env python3
"""pixel_audit.py — 视觉模型不可用时的像素级验收（numpy + PIL，秒级）。

什么时候用
    宿主图像工具报错（例如 400 "The supported API model names are ..., but you passed <model>"）
    或没有可用的视觉模型读静帧时，按 SKILL.md §5 的硬规则：不再探测/修复宿主，直接改用本脚本对
    静帧或成片抽帧做「调色板掩码 + 几何 / 覆盖率 / 字幕带」断言，把实测值写进 VERIFY.md。

用法
    python "$SKILL_DIR/scripts/pixel_audit.py" checks.json --project . --json build/pixel_audit.json
    python "$SKILL_DIR/scripts/pixel_audit.py" --self-test        # 自检脚本本身（含 ffmpeg 抽帧）

checks.json
    {
      "tolerance": 36,
      "palette": {"stair": "#E58A54", "copy": "#F3EAD9"},
      "frames": [
        {"label": "t=3.5s", "image": "build/still_105.jpg", "checks": [
          {"type": "color_present", "color": "stair", "min_pixels": 8000},
          {"type": "color_absent",  "color": "copy",  "max_pixels": 200},
          {"type": "bbox", "color": "stair", "min_height_frac": 0.33, "safe_margin": 0.05},
          {"type": "region_coverage", "rect": [560, 60, 1340, 960], "color": "stair", "min": 0.4, "max": 0.6},
          {"type": "band_bright", "rect": [0, 960, 1920, 1080], "min": 200}
        ]},
        {"label": "t=8.6s", "video": "out/final.mp4", "time": 8.6, "checks": [...]}
      ]
    }

    颜色掩码：|ΔR|+|ΔG|+|ΔB| < tolerance（默认 36，可用单条检查的 "tolerance" 覆盖）。
    rect = [x0, y0, x1, y1] 像素，右/下开区间，必须落在画面内。
    color_present：该颜色像素数 >= min_pixels；color_absent：<= max_pixels（查残影/鬼影）。
    bbox：该颜色掩码的包围盒；min_height_frac / min_width_frac 按画面占比判下限；
          safe_margin 判四周安全边距（如 0.05）；inside 判包围盒必须落在给定 rect 内。
    region_coverage：rect 内该颜色像素占比，给 min / max（0–1）。
    band_bright：亮度 0.299R+0.587G+0.114B >= luma（默认 128）的像素数；min 判「有」，max 判「残留」。
    "video" + "time"：用 ffmpeg 在 t 秒抽 1 帧再查（成片像素验收；ffmpeg 取 PATH 或 WinGet Links）。

退出码
    0  全部通过
    1  有检查失败（逐条打印 FAIL 与实测值）
    2  参数 / 规格 / 依赖错误
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2

BIN_HINTS = {
    "ffmpeg": [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe")],
}


class SpecError(Exception):
    """规格 / 参数 / 依赖错误（退出码 2）。"""


def find_bin(name: str) -> str | None:
    p = shutil.which(name)
    if p:
        return p
    for cand in BIN_HINTS.get(name, []):
        if cand and os.path.isfile(cand):
            return cand
    return None


def parse_hex(s: str) -> tuple[int, int, int]:
    h = str(s).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise SpecError(f"颜色格式不对（要 #RRGGBB）：{s!r}")
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        raise SpecError(f"颜色格式不对（要 #RRGGBB）：{s!r}")


class Frame:
    """一张待检图像：RGB 数组 + 尺寸 + 惰性缓存的亮度图。"""

    def __init__(self, path: Path):
        try:
            import numpy as np
            from PIL import Image
        except ImportError as e:  # 依赖缺失按用法错误处理
            raise SpecError(f"需要 numpy 与 Pillow（{e}）；请用装了它们的 Python 运行本脚本")
        im = Image.open(path).convert("RGB")
        self.path = path
        self.w, self.h = im.size
        self.arr = np.asarray(im, dtype=np.int16)
        self._luma = None

    def mask(self, rgb: tuple[int, int, int], tol: int):
        import numpy as np
        return np.abs(self.arr - np.array(rgb, dtype=np.int16)).sum(axis=2) < tol

    def luma(self):
        if self._luma is None:
            a = self.arr.astype("float32")
            self._luma = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
        return self._luma


def check_rect(img: Frame, rect, name: str) -> tuple[int, int, int, int]:
    if not (isinstance(rect, (list, tuple)) and len(rect) == 4):
        raise SpecError(f"{name} 的 rect 必须是 [x0,y0,x1,y1]：{rect!r}")
    x0, y0, x1, y1 = (int(v) for v in rect)
    if not (0 <= x0 < x1 <= img.w and 0 <= y0 < y1 <= img.h):
        raise SpecError(f"{name} 的 rect {rect} 超出画面 {img.w}x{img.h}")
    return x0, y0, x1, y1


def run_check(img: Frame, palette: dict[str, tuple[int, int, int]], chk: dict, default_tol: int):
    """执行单条检查，返回 (ok, detail, measured)。"""
    t = chk.get("type")
    tol = int(chk.get("tolerance", default_tol))

    def color_of() -> tuple[str, tuple[int, int, int]]:
        name = chk.get("color")
        if name not in palette:
            raise SpecError(f"检查引用了未在 palette 定义的颜色：{name!r}")
        return name, palette[name]

    if t in ("color_present", "color_absent"):
        name, rgb = color_of()
        n = int(img.mask(rgb, tol).sum())
        if t == "color_present":
            need = int(chk.get("min_pixels", 1))
            ok = n >= need
            detail = f"{t} {name}: {n} px (需 >= {need})"
        else:
            lim = int(chk.get("max_pixels", 0))
            ok = n <= lim
            detail = f"{t} {name}: {n} px (需 <= {lim})"
        return ok, detail, {"pixels": n}

    if t == "bbox":
        name, rgb = color_of()
        m = img.mask(rgb, tol)
        import numpy as np
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            return False, f"bbox {name}: 该颜色像素为 0，无包围盒", {"pixels": 0}
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        w, h = x1 - x0, y1 - y0
        parts, ok = [], True
        if "min_height_frac" in chk:
            v, need = h / img.h, float(chk["min_height_frac"])
            ok = ok and v >= need
            parts.append(f"高 {v:.1%} (需 >= {need:.1%})")
        if "min_width_frac" in chk:
            v, need = w / img.w, float(chk["min_width_frac"])
            ok = ok and v >= need
            parts.append(f"宽 {v:.1%} (需 >= {need:.1%})")
        if "safe_margin" in chk:
            mg = float(chk["safe_margin"])
            mx, my = mg * img.w, mg * img.h
            ok = ok and x0 >= mx and y0 >= my and x1 <= img.w - mx and y1 <= img.h - my
            parts.append(f"安全边距 {mg:.1%} (x0={x0} y0={y0} x1={x1} y1={y1})")
        if "inside" in chk:
            rx0, ry0, rx1, ry1 = (int(v) for v in chk["inside"])
            ok = ok and x0 >= rx0 and y0 >= ry0 and x1 <= rx1 and y1 <= ry1
            parts.append(f"须在 {chk['inside']} 内")
        detail = f"bbox {name}: x[{x0},{x1}) y[{y0},{y1}) {w}x{h} px; " + ("; ".join(parts) or "无附加约束")
        return ok, detail, {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "w": w, "h": h}

    if t == "region_coverage":
        name, rgb = color_of()
        x0, y0, x1, y1 = check_rect(img, chk.get("rect"), "region_coverage")
        m = img.mask(rgb, tol)[y0:y1, x0:x1]
        frac = float(m.mean()) if m.size else 0.0
        lo, hi = float(chk.get("min", 0.0)), float(chk.get("max", 1.0))
        ok = lo <= frac <= hi
        detail = f"region_coverage {name} in {[x0, y0, x1, y1]}: {frac:.3f} (需 {lo:.2f}–{hi:.2f})"
        return ok, detail, {"coverage": round(frac, 4)}

    if t == "band_bright":
        x0, y0, x1, y1 = check_rect(img, chk.get("rect"), "band_bright")
        thr = float(chk.get("luma", 128))
        n = int((img.luma()[y0:y1, x0:x1] >= thr).sum())
        ok = True
        bounds = []
        if "min" in chk:
            ok = ok and n >= int(chk["min"])
            bounds.append(f">= {int(chk['min'])}")
        if "max" in chk:
            ok = ok and n <= int(chk["max"])
            bounds.append(f"<= {int(chk['max'])}")
        detail = f"band_bright {[x0, y0, x1, y1]}: {n} px (亮度>={thr:g}; 需 {' 且 '.join(bounds) or '无界'})"
        return ok, detail, {"pixels": n}

    raise SpecError(f"未知检查类型：{t!r}（支持 color_present / color_absent / bbox / region_coverage / band_bright）")


def extract_frame(video: Path, t: float, tmpdir: Path) -> Path:
    ff = find_bin("ffmpeg")
    if not ff:
        raise SpecError("需要 ffmpeg 抽帧，但 PATH 与 WinGet Links 里都没找到 ffmpeg")
    out = tmpdir / f"frame_{abs(hash((str(video), round(t, 3)))) % 10**8}.png"
    cmd = [ff, "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-y", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not out.is_file() or out.stat().st_size == 0:
        raise SpecError(f"ffmpeg 在 {t:.3f}s 抽帧失败：{(r.stderr or '').strip()[:300]}")
    return out


def audit(spec: dict, project: Path, quiet: bool = False) -> dict:
    palette = {k: parse_hex(v) for k, v in (spec.get("palette") or {}).items()}
    default_tol = int(spec.get("tolerance", 36))
    frames = spec.get("frames") or []
    if not frames:
        raise SpecError("checks.json 里没有 frames")
    results, failed, total = [], 0, 0
    tmpdir = Path(tempfile.mkdtemp(prefix="pixel_audit_"))
    try:
        for fr in frames:
            label = fr.get("label") or fr.get("image") or fr.get("video") or "frame"
            if "video" in fr:
                if "time" not in fr:
                    raise SpecError(f"{label}: 用 video 时必须给 time（秒）")
                video = (project / fr["video"]).resolve() if not Path(fr["video"]).is_absolute() else Path(fr["video"])
                if not video.is_file():
                    raise SpecError(f"{label}: 找不到视频 {video}")
                img = Frame(extract_frame(video, float(fr["time"]), tmpdir))
                src = f"{fr['video']}@{float(fr['time']):.2f}s"
            elif "image" in fr:
                p = (project / fr["image"]).resolve() if not Path(fr["image"]).is_absolute() else Path(fr["image"])
                if not p.is_file():
                    raise SpecError(f"{label}: 找不到图片 {p}")
                img = Frame(p)
                src = fr["image"]
            else:
                raise SpecError(f"{label}: 需要 image 或 video")
            checks = fr.get("checks") or []
            rows = []
            for chk in checks:
                ok, detail, measured = run_check(img, palette, chk, default_tol)
                total += 1
                if not ok:
                    failed += 1
                rows.append({"type": chk.get("type"), "ok": bool(ok), "detail": detail, "measured": measured})
                if not ok or not quiet:
                    print(f"{'PASS' if ok else 'FAIL'} [{label}] {detail}")
            results.append({"label": label, "source": src, "size": [img.w, img.h], "checks": rows})
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    print(f"pixel_audit: {total} checks on {len(frames)} frames, {failed} failed")
    return {"frames": results, "total": total, "failed": failed, "passed": failed == 0}


def self_test() -> int:
    """用一张合成图 + 一段 1 秒合成视频验证全部检查类型与 ffmpeg 抽帧。"""
    from PIL import Image, ImageDraw

    tmp = Path(tempfile.mkdtemp(prefix="pixel_audit_selftest_"))
    try:
        img_path = tmp / "synthetic.png"
        im = Image.new("RGB", (320, 180), (20, 20, 20))
        d = ImageDraw.Draw(im)
        d.rectangle([100, 40, 159, 99], fill=(229, 138, 84))   # 60x60 橙色块
        d.rectangle([140, 120, 179, 139], fill=(243, 234, 217))  # 底部"字幕带"亮块 40x20
        im.save(img_path)

        base = {
            "tolerance": 36,
            "palette": {"orange": "#E58A54", "cream": "#F3EAD9"},
            "frames": [{
                "label": "synthetic",
                "image": str(img_path),
                "checks": [
                    {"type": "color_present", "color": "orange", "min_pixels": 3000},
                    {"type": "color_absent", "color": "orange", "max_pixels": 100},   # 应失败（期望 0）
                    {"type": "bbox", "color": "orange", "min_height_frac": 0.30, "min_width_frac": 0.15, "safe_margin": 0.05},
                    {"type": "region_coverage", "rect": [100, 40, 160, 100], "color": "orange", "min": 0.95, "max": 1.0},
                    {"type": "band_bright", "rect": [0, 110, 320, 180], "min": 500},
                    {"type": "band_bright", "rect": [0, 0, 320, 30], "max": 10},
                ],
            }],
        }
        res = audit(base, tmp, quiet=True)
        want_failed = 1
        if res["failed"] != want_failed:
            print(f"SELFTEST FAIL: 期望 {want_failed} 条失败，实际 {res['failed']}")
            return EXIT_FAIL

        # ffmpeg 抽帧路径：把合成图编码成 1 秒视频再按 time 抽帧
        ff = find_bin("ffmpeg")
        if ff:
            mp4 = tmp / "synthetic.mp4"
            r = subprocess.run([ff, "-v", "error", "-loop", "1", "-i", str(img_path), "-t", "1", "-r", "30",
                                "-pix_fmt", "yuv420p", "-c:v", "libx264", "-y", str(mp4)], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"SELFTEST SKIP video: ffmpeg 编码失败 {r.stderr[:200]}")
            else:
                vspec = {"tolerance": 60, "palette": {"orange": "#E58A54"},
                         "frames": [{"label": "v", "video": str(mp4), "time": 0.5, "checks": [
                             {"type": "color_present", "color": "orange", "min_pixels": 2000}]}]}
                vres = audit(vspec, tmp, quiet=True)
                if vres["failed"] != 0:
                    print("SELFTEST FAIL: 视频抽帧检查未通过")
                    return EXIT_FAIL
        else:
            print("SELFTEST NOTE: 未找到 ffmpeg，跳过视频抽帧自检")
        print("SELFTEST OK")
        return EXIT_OK
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="像素级验收：调色板掩码 + 几何/覆盖率/字幕带断言（numpy + PIL）")
    ap.add_argument("spec", nargs="?", help="checks.json 路径")
    ap.add_argument("--project", default=None, help="工程目录（解析 spec 里的相对路径；默认取 spec 所在目录）")
    ap.add_argument("--json", dest="json_out", default=None, help="把结构化结果写到该路径")
    ap.add_argument("--quiet", action="store_true", help="只打印 FAIL 与汇总")
    ap.add_argument("--self-test", action="store_true", help="自检脚本本身（合成图 + 合成视频）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if not args.spec:
        ap.print_usage(sys.stderr)
        print("pixel_audit: 需要 checks.json 或 --self-test", file=sys.stderr)
        return EXIT_USAGE
    spec_path = Path(args.spec).resolve()
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        project = Path(args.project).resolve() if args.project else spec_path.parent
        res = audit(spec, project, quiet=args.quiet)
    except SpecError as e:
        print(f"pixel_audit: {e}", file=sys.stderr)
        return EXIT_USAGE
    except FileNotFoundError as e:
        print(f"pixel_audit: 找不到文件 {e}", file=sys.stderr)
        return EXIT_USAGE
    except json.JSONDecodeError as e:
        print(f"pixel_audit: checks.json 不是合法 JSON：{e}", file=sys.stderr)
        return EXIT_USAGE
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"pixel_audit: 结果写入 {out}")
    return EXIT_OK if res["passed"] else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
