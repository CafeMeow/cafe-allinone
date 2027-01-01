#!/usr/bin/env python3
"""viz.py — 中文字体与图表样式：全包唯一入口，别再手抄字体块。

为什么需要它
    "五个候选路径 + rcParams" 这段样板以前在 cafe-data 里被抄了 11 次，
    改一次要改十几个文件。现在只留这里一份。

用法（库调用）
    from viz import setup_cjk, save_fig
    setup_cjk()                       # 设好中文字体，失败直接抛错
    fig, ax = plt.subplots(...)
    save_fig(fig, "out.png")          # 统一 200 dpi、去白边保存

用法（命令行自检）
    python viz.py --selftest          # 检查本机能不能出中文图
    python viz.py --selftest --plot demo.png

字体查找顺序
    1. 环境变量 CAFE_CJK_FONT 指向的字体文件
    2. Windows 系统字体：微软雅黑 / 黑体 / 宋体
    3. macOS：苹方 / 冬青黑
    4. Linux：文泉驿 / Noto CJK
    5. matplotlib 已注册字体的中文名兜底

退出码
    0  正常
    5  找不到任何中文字体
    6  matplotlib 不可用

红线
    不要用 fc-list / find / subprocess 去搜索字体，也不要 pip install 字体包。
    找不到就报错退出，让上游决定是否降级成英文标签。
"""

from __future__ import annotations

import argparse
import os
import sys

EXIT_OK = 0
EXIT_NO_FONT = 5
EXIT_NO_MPL = 6

# (路径, 说明)；按平台优先级排列
_FONT_CANDIDATES = [
    # Windows
    (r"C:\Windows\Fonts\msyh.ttc", "微软雅黑"),
    (r"C:\Windows\Fonts\msyhbd.ttc", "微软雅黑 Bold"),
    (r"C:\Windows\Fonts\simhei.ttf", "黑体"),
    (r"C:\Windows\Fonts\simsun.ttc", "宋体"),
    (r"C:\Windows\Fonts\Deng.ttf", "等线"),
    # macOS
    ("/System/Library/Fonts/PingFang.ttc", "苹方"),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", "冬青黑体"),
    # Linux
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "文泉驿正黑"),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "Noto Sans CJK"),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", "Noto Sans CJK"),
    ("/usr/share/fonts/SimHei.ttf", "SimHei"),
]


def find_cjk_font() -> tuple[str, str] | None:
    """返回 (字体文件路径, 说明)；找不到返回 None。"""
    env = os.environ.get("CAFE_CJK_FONT")
    if env:
        if os.path.isfile(env):
            return env, "环境变量 CAFE_CJK_FONT"
        print(f"[viz] CAFE_CJK_FONT 指向的文件不存在：{env}", file=sys.stderr)
    for path, label in _FONT_CANDIDATES:
        if os.path.isfile(path):
            return path, label
    return None


def setup_cjk(verbose: bool = False) -> str:
    """注册中文字体并设为默认。返回字体名；找不到抛 RuntimeError。"""
    try:
        import matplotlib
        import matplotlib.font_manager as fm
        import matplotlib.pyplot as plt  # noqa: F401  确保 backend 初始化
    except ImportError as exc:
        raise RuntimeError(f"matplotlib 不可用：{exc}") from exc

    found = find_cjk_font()
    if not found:
        raise RuntimeError(
            "找不到可用的中文字体。可用 CAFE_CJK_FONT 指定字体文件，"
            "或安装系统字体后重试；也可以降级为英文图表标签。"
        )

    path, label = found
    fm.fontManager.addfont(path)
    name = fm.FontProperties(fname=path).get_name()
    matplotlib.rcParams["font.family"] = name
    matplotlib.rcParams["axes.unicode_minus"] = False
    if verbose:
        print(f"[viz] 使用字体：{name}（{label}）{path}")
    return name


def style_axes(ax, grid: bool = True, despine: bool = True):
    """统一坐标轴外观：浅网格 + 去上右边框。"""
    if grid:
        ax.grid(True, axis="y", linewidth=0.6, alpha=0.35)
        ax.set_axisbelow(True)
    if despine:
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)


def save_fig(fig, path: str, dpi: int = 200, tight: bool = True) -> str:
    """统一保存：200 dpi、去白边。返回绝对路径。"""
    out = os.path.abspath(path)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fig.savefig(out, dpi=dpi, bbox_inches="tight" if tight else None)
    return out


def _selftest(plot: str | None) -> int:
    try:
        name = setup_cjk(verbose=True)
    except RuntimeError as exc:
        print(f"[viz] {exc}", file=sys.stderr)
        return EXIT_NO_MPL if "matplotlib 不可用" in str(exc) else EXIT_NO_FONT

    if plot:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(4, 2.6))
        ax.bar(["一月", "二月", "三月"], [12, 30, 18], color="#8B9A87")
        ax.set_title("中文字体自检 · 负数 -1.5")
        style_axes(ax)
        out = save_fig(fig, plot)
        print(f"[viz] 已出图：{out}（字体 {name}）")
    print("[viz] OK")
    return EXIT_OK


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="中文字体与图表样式工具")
    ap.add_argument("--selftest", action="store_true", help="自检中文字体是否可用")
    ap.add_argument("--plot", help="自检时顺便输出一张示例图")
    args = ap.parse_args(argv)
    if not args.selftest:
        ap.print_help()
        return EXIT_OK
    return _selftest(args.plot)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
