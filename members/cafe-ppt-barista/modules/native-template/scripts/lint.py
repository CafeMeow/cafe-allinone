#!/usr/bin/env python3
"""汇报稿体检。只读 pptx，不改文件，输出 JSON 收据。

用法：
    python3 scripts/lint.py deck.pptx
    python3 scripts/lint.py deck.pptx --manifest deck.manifest.json --json out.json

退出码：0 全过；1 有 error；2 文件读不了。
判据全部来自 references/template.md 与 SKILL.md 的八条底线。
"""

import argparse
import json
import os
import re
import sys
import unicodedata

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.util import Emu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deckkit import metrics as M          # noqa: E402
from deckkit import tokens as T          # noqa: E402

# ---- 判据 ----------------------------------------------------------------
SIZES = set(T.SIZES)
# 字号只能出现在指定角色上，防止「用 32pt 冒充标题」
SIZE_ROLE = {
    40: {"cap:cover_title"},
    33.25: {"cap:toc_title"},
    32: {"cap:chapter", "cap:statement", "cap:chapter_big"},
    20: {"cap:title", "cap:toc_no", "cap:toc_item", "cap:cover_info", "cap:label"},
    18: {"cap:subtitle", "cap:lead", "cap:label"},
    16: {"cap:conclusion", "cap:body", "cap:statement"},
    14: {"cap:caption", "cap:page", "cap:table"},
}
CHAR_MAX = {
    "cap:conclusion": 26, "cap:title": 19, "cap:subtitle": 12,
    "cap:lead": 60, "cap:body": 60, "cap:caption": 42,
    "cap:statement": 24, "cap:cover_title": 14,
}
PAGE_CHAR_MAX = 400
BANNED = ["打造", "赋能", "抓手", "闭环", "生态", "一站式", "全方位", "深度融合",
          "助力", "引领", "全面提升", "进一步", "具有重要意义", "新高度",
          "新篇章", "矩阵式", "组合拳",
          # 起跑套话 / 总结腔 / 无判断填充（machine-checkable 低误伤）
          "综上所述", "总而言之", "归根结底", "值得注意的是", "众所周知",
          "毋庸置疑", "不可否认", "底层逻辑", "颗粒度"]
# 路线图与 AI 句式口气：词义不空或空在结构，删掉不丢信息就该删。
BANNED_SEQ = [
    ("下一步", r"下一步"),                  # selfcheck:ok
    ("接下来", r"接下来"),                  # selfcheck:ok
    ("后续我们将", r"后续\s*(?:我们|将|会|工作|计划|安排)"),  # selfcheck:ok
    # 分点腔：句首或标点后的序数词；「最后一道工序」这类真序数放行
    ("首先／其次／最后分点", r"(?:^|[。；！？，、\n])\s*(?:首先|其次|再者|最后(?!一|二|三|两|几|这|那|的))"),  # selfcheck:ok
    ("最后我想说", r"最后\s*(?:我|我们)?\s*(?:还)?\s*想?\s*说"),  # selfcheck:ok
    # 排比顺口溜腔：先××，再××（，最后××）——排除「优先选用再生…」「预先设计再…」等正常词
    ("先…再… 顺口溜", r"(?<!优)(?<!预)先[^。；！？，\n]{1,20}?[，,\s]+(?:然后\s*)?再[^。；！？\n]{1,24}", "AI 句式腔", "删掉先后顺序词，直接写一条判断或并列动作；确有工序先后就写约束条件或画工序箭头"),  # selfcheck:ok
    # 伪条件金句腔：XX定(了)，XX才…（排除「固定／稳定／确定／锁定／约定／决定」等技术搭配）
    ("X定，X才… 警句", r"(?<!固)(?<!稳)(?<!确)(?<!锁)(?<!约)(?<!决)(?<!协)定了?[，,]\s*[^。；！？，\n]{1,8}?才[^。；！？\n]{1,16}", "AI 金句腔", "删掉短对仗伪条件句，直接写具体参数、数量或明确阈值条件"),  # selfcheck:ok
    # 时代背景起跑铺垫：随着…的发展／在…背景下
    ("背景铺垫开场", r"(?:^|[。；！？\n])\s*(?:在[^。；，\n]{0,20}背景下|随着[^。；，\n]{1,20}(?:发展|推进|普及|深化)[，,])", "AI 开场腔", "删掉时代背景绕圈句，第一句直接写这页的具体判断或参数"),  # selfcheck:ok
    # 名词化空动词：进行了深入的分析／进行了全面研究
    ("名词化空动词", r"进行了?(?:深入|全面|系统|详细|有效)的(?:分析|研究|论证|探讨|评估)", "AI 名词化", "还原成动词句：直接写「分析了什么、得出什么结果」"),  # selfcheck:ok
    # 对话残留 / 谄媚与屏幕元话语
    ("对话残留套话", r"(?:^|[。；！？\n])\s*(?:问得好|这是一个非常好的问题|你说得对|好的[，,]\s*下面|下面(?:我将|为大家|让我们来)|让我们(?:一起)?(?:来)?(?:深入|看看|探讨|了解))", "AI 对话腔", "删掉聊天或演讲起手式，直接给页面信息"),  # selfcheck:ok
]
TITLE_BAD_TAIL = ("概述", "简介", "分析", "研究", "设计", "方案", "介绍", "总结",
                  "情况", "说明", "探讨", "汇报", "思考", "梳理", "复盘", "的")
TITLE_VERB = ("是", "应", "需", "须", "宜", "要", "不", "无", "让", "把", "由",
              "决定", "取决", "反推", "避开", "收敛", "拆", "压", "救", "写",
              "说清", "统一", "控制", "降低", "提高", "减少", "保证", "避免",
              "取消", "移到", "上移", "下移", "留", "落", "对齐", "错开", "归零",
              "定", "谈", "做", "分", "排", "算", "改", "换", "减", "增",
              "只", "越", "先", "再", "才", "就", "从", "到", "守", "放")
TOL = 0.03          # cm


def emoji(ch):
    o = ord(ch)
    return (0x1F300 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF
            or o in (0xFE0F, 0x2B50, 0x2705))


def c(v):
    return round(Emu(v).cm, 3)


def issue(code, msg, shape=None):
    return {"code": code, "msg": msg, **({"shape": shape} if shape else {})}


# ---- 页级检查 ------------------------------------------------------------

def check_canvas(page, ctx):
    prs = ctx["prs"]
    out = []
    if abs(c(prs.slide_width) - T.CANVAS_W) > TOL or \
       abs(c(prs.slide_height) - T.CANVAS_H) > TOL:
        out.append(issue("canvas", f"画幅 {c(prs.slide_width)}×{c(prs.slide_height)}cm，"
                                   f"应为 {T.CANVAS_W}×{T.CANVAS_H}cm（16:9）"))
    return out


def check_sizes(page, ctx):
    out = []
    for r in page["runs"]:
        if not r["text"].strip():
            continue
        if r["size"] is None:
            out.append(issue("size-missing",
                             f"「{r['text'][:12]}」没有显式字号，禁止继承", r["shape"]))
            continue
        if r["size"] not in SIZES:
            out.append(issue("size-whitelist",
                             f"「{r['text'][:12]}」用了 {r['size']}pt，"
                             f"白名单只有 {T.SIZES}", r["shape"]))
        elif r["shape"] not in SIZE_ROLE.get(r["size"], set()):
            out.append(issue("size-role",
                             f"{r['shape']} 不该用 {r['size']}pt"
                             f"（限 {sorted(SIZE_ROLE.get(r['size'], []))}）",
                             r["shape"]))
    return out


def check_fonts(page, ctx):
    out = []
    for r in page["runs"]:
        if not r["text"].strip():
            continue
        if r["latin"] and r["latin"] != T.FONT_LATIN and not r["latin"].startswith("+"):
            if r["latin"] != r["ea"]:      # 数字随中文走（模板本就这样），不算混排
                out.append(issue("font-latin", f"西文字体 {r['latin']}，应为 Arial",
                                 r["shape"]))
        if r["ea"] and r["ea"] != T.FONT_EA and not r["ea"].startswith("+"):
            out.append(issue("font-ea", f"中文字体 {r['ea']}，应为 {T.FONT_EA}", r["shape"]))
        if not r["ea"]:
            out.append(issue("font-ea-missing",
                             "没写中文字体，导出可能回落宋体", r["shape"]))
    return out


def check_redline(page, ctx):
    """红线可以画在页上，也可以由版式带下来；两种情况都核几何。"""
    out = []
    lines = [s for s in page["shapes"] if s["name"] == "cap:redline"]
    ll = page.get("layout_line")
    need = ctx["line"]
    if need and not lines and not ll:
        out.append(issue("redline-missing", "正文页缺红线（页上没有，版式也没带）"))
    if not need and lines:
        out.append(issue("redline-extra", "此页型不应有红线（封面/目录/满幅/章节/结尾）"))
    if not need and ll and page.get("type") not in ("cover", "toc"):
        pass                                    # 满幅页用「空白」版式，不会带线
    for ln in lines:
        if abs(ln["box"][1] - T.LINE_Y) > TOL:
            out.append(issue("redline-y", f"红线 y={ln['box'][1]}cm，应为 {T.LINE_Y}",
                             "cap:redline"))
        if abs(ln["w_pt"] - T.LINE_W_PT) > 0.2:
            out.append(issue("redline-w", f"红线 {ln['w_pt']}pt，应为 3pt", "cap:redline"))
        if (ln["color"] or "").upper() != T.RED:
            out.append(issue("redline-color", f"红线颜色 {ln['color']}，应为 #C00000",
                             "cap:redline"))
        if ln["box"][0] > TOL or abs(ln["box"][2] - T.CANVAS_W) > 0.1:
            out.append(issue("redline-span", "红线未通栏（0 → 33.867cm）", "cap:redline"))
    if need and not lines and ll:
        # 版式带下来的红线，同样要合模板：y / 粗细 / 颜色 / 通栏
        if abs(ll["y"] - T.LINE_Y) > TOL:
            out.append(issue("redline-y", f"版式红线 y={ll['y']}cm，应为 {T.LINE_Y}",
                             f"layout:{page.get('layout')}"))
        if abs(ll["pt"] - T.LINE_W_PT) > 0.2:
            out.append(issue("redline-w", f"版式红线 {ll['pt']}pt，应为 3pt",
                             f"layout:{page.get('layout')}"))
        if (ll["color"] or "").upper() != T.RED:
            out.append(issue("redline-color", f"版式红线颜色 {ll['color']}，应为 #C00000",
                             f"layout:{page.get('layout')}"))
        if ll["x"] > TOL or abs(ll["w"] - T.CANVAS_W) > 0.1:
            out.append(issue("redline-span", "版式红线未通栏", f"layout:{page.get('layout')}"))
    return out


def check_images(page, ctx):
    out = []
    for p in page["pics"]:
        top = p["box"][1]
        if ctx["line"] and top < T.IMG_TOP - TOL:
            if top > T.LINE_Y - 0.06:
                out.append(issue("image-cross-line",
                                 f"图片顶边 {top}cm 与红线相交（下限 {T.IMG_TOP}）",
                                 p["name"]))
            else:
                out.append(issue("image-over-line",
                                 f"图片顶边 {top}cm 越到红线以上（下限 {T.IMG_TOP}）",
                                 p["name"]))
        w, h = p["box"][2], p["box"][3]
        cl, ct, cr, cb = p["crop"]          # crop 顺序：左 上 右 下
        keep = (1 - cl - cr) * (1 - ct - cb)
        if (1 - cl - cr) <= 0 or (1 - ct - cb) <= 0:
            out.append(issue("image-crop", "裁切比例异常", p["name"]))
            continue
        # 判定不拉伸：框的宽高比 == 被保留的那块原图的宽高比
        shown = w / h
        real = (p["px"][0] * (1 - cl - cr)) / (p["px"][1] * (1 - ct - cb))
        if abs(shown / real - 1) > 0.01:
            out.append(issue("image-stretch",
                             f"图片被拉伸：框比 {shown:.2f}，原图可见区比 {real:.2f}"
                             f"（裁切保留 {keep:.0%}）", p["name"]))
    return out


def scan_seq(low, shape):
    """路线图/句式口气扫描；同一句只报一次，避免被两条正则重复命中。"""
    out, spans = [], []
    for item in BANNED_SEQ:
        label, pat = item[0], item[1]
        kind = item[2] if len(item) > 2 else "路线图口气"
        advice = item[3] if len(item) > 3 else "改写为动作＋负责人＋时间，或删"
        for m in re.finditer(pat, low):
            s, e = m.span()
            if any(s >= a and e <= b for a, b in spans):
                continue
            spans.append((s, e))
            out.append(issue("banned-word",
                             f"{kind}「{low[s:e].strip('，、：。； ')}」（{label}）："
                             f"{advice}", shape))
    return out


STYLE_VOCAB_WARN = ["一定程度上", "某种意义上", "可以说", "本质上", "拉通",
                    "底层代码", "范式"]  # 注：生态位已被 BANNED 的「生态」硬拦截，不重复列


def check_ai_style(page, ctx):
    """中文 AI 味细检：1 类硬 error（机器残留 token）+ 6 类软 warn（code 以 ai-style- 开头）。

    软提示依据网上编辑与写作社区的共识：单处「不是…而是…」「破折号」不是铁证，
    密集出现时才是机器手笔。因此单独命中记 warn 供复核，同一页命中 >=3 条 ai-style-* 时由 SKILL.md 要求改写。
    """
    out = []
    body_texts = []
    for sh in page["shapes"]:
        txt = (sh.get("text") or "").strip()
        if not txt:
            continue
        # 排除页码、封面目录、带编号前缀的条目（如「01 项目概况」「1. 建筑…」），避免误伤正常编号列表
        is_numbered = bool(re.match(r"^\d{1,2}(?:\s+|[\.、）)]\s*)", txt))
        if (sh["name"] != "cap:page" and page.get("type") not in ("cover", "toc")
                and len(txt) >= 8 and not txt.isdigit() and not is_numbered):
            body_texts.append(txt)
        if sh["name"] == "cap:page":
            continue

        # 硬 error：模型对话/引用脚手架残留 token，真人正式稿绝不该出现
        m = re.search(r"oaicite|turn\d+search\d*|\[cite:|grok_card|ppl-ai-", txt, re.I)
        if m:
            out.append(issue("banned-word", f"机器残留 token「{m.group(0)}」（引用/模型标记未清）", sh["name"]))

        if re.search(r"不是[^。；！？\n]{1,24}而是|并非[^。；！？\n]{1,24}而是|不仅[^。；！？\n]{1,24}(?:更|而且|还)", txt):
            out.append(warn_issue("ai-style-contrast", "含否定式对举（不是…而是…／不仅…更…）：能直接正面写判断就删掉否定半截，一页最多一处", sh["name"]))

        euro_msgs = []
        if re.search(r"(?:^|\n)\s*在[^。；，\n]{1,12}方面[，,]?", txt):
            euro_msgs.append("「在…方面」起手（改直接写对象和结果）")
        if re.search(r"通过[^。；\n]{1,25}[，,]?从而", txt):
            euro_msgs.append("「通过…从而…」空架（删掉从而直接写结果）")
        if re.search(r"使[^。；，\n]{1,12}得到了?", txt):
            euro_msgs.append("「使…得到…」名词化（删「得到」还原动词）")
        if re.search(r"作为一?个[^。；\n]{1,14}[，,]", txt):
            euro_msgs.append("「作为（一个）…」直译开头（若非结构角色含义则删）")
        if re.search(r"堪称|可谓|称得上", txt):
            euro_msgs.append("用「堪称/可谓/称得上」抬调子（能写「是」就写「是」）")
        if euro_msgs:
            out.append(warn_issue("ai-style-euro", "；".join(euro_msgs), sh["name"]))

        for w in STYLE_VOCAB_WARN:
            if w in txt:
                out.append(warn_issue("ai-style-vocab", f"缓冲词/黑话「{w}」：删掉不丢信息就删，或换成具体动作", sh["name"]))

        if txt.count("——") >= 2 or "--" in txt:
            out.append(warn_issue("ai-style-punct", "破折号过密（≥2 处或用了 --）：补充说明改括号、引出结论改冒号或句号", sh["name"]))
        if "..." in txt:
            out.append(warn_issue("ai-style-punct", "中文省略号勿写成三个英文点「...」（尽量少用省略号）", sh["name"]))

        for seg in re.split(r"[。；！？，、\n]", txt):
            if len(seg) >= 16 and seg.count("的") >= 3:
                out.append(warn_issue("ai-style-nounchain", f"定语套娃（一句分句里 3 个「的」）：「{seg[:20]}…」改写成动词短句", sh["name"]))
                break

    # 机械等长排比：>=3 条正文要点长度差 <=2 字且都以同一个字开头（如「更智能/更高效/更人性」）
    if len(body_texts) >= 3:
        lens = [len(t) for t in body_texts]
        if max(lens) - min(lens) <= 2:
            from collections import Counter
            top_char, cnt = Counter(t[0] for t in body_texts).most_common(1)[0]
            if cnt >= 3:
                out.append(warn_issue("ai-style-parallel",
                                      f"{len(body_texts)} 条文本字数几乎相同（{lens}）且都以「{top_char}」开头：典型机械三连排比，合并无信息项或按信息量长短错落"))
    # 表格单元格里的机器 token（表格文字不进入 shapes[].text）
    for r in page["runs"]:
        m = re.search(r"oaicite|turn\d+search\d*|\[cite:|grok_card|ppl-ai-", r["text"], re.I)
        if m:
            out.append(issue("banned-word", f"机器残留 token「{m.group(0)}」（引用/模型标记未清）", r["shape"]))
    return out


def check_ai_label(page, ctx):
    """「含 AI 生成」标识：提示级，不算 error。要保留就保留，只是别用 SimSun 14pt。"""
    out = []
    for sh in page["shapes"]:
        name = (sh.get("name") or "")
        txt = sh.get("text") or ""
        if name.strip() == "AILabel" or "含 AI 生成" in txt:
            out.append({"code": "ai-label", "level": "warn",
                        "msg": "存在「含 AI 生成」标识（build.py 会清掉；如确需保留，"
                               "改用微软雅黑、按页码字号）",
                        "shape": name})
    return out


def check_text(page, ctx):
    out = []
    total = 0
    for sh in page["shapes"]:
        txt = sh["text"].strip()
        if not txt:
            continue
        total += len(txt)
        cap = CHAR_MAX.get(sh["name"])
        if cap and len(txt) > cap:
            out.append(issue("char-budget",
                             f"{sh['name']} {len(txt)} 字 > 上限 {cap}，请退回改写",
                             sh["name"]))
        runs = [r for r in page["runs"] if r["shape"] == sh["name"]]
        if runs:
            size = runs[0]["size"] or 16
            ls = sh["ls"]
            if isinstance(ls, tuple):               # 绝对行距（Pt）换算成倍数
                ls = ls[1] / size
            # 占位符没写行距时，按母版默认 100%（不是脚本正文的 1.5 倍）
            ls = ls or (1.0 if sh.get("ph") is not None else T.LS_BODY)
            need = 0
            avail = sh["box"][3]
            per = size * 0.03528 * ls * 1.02
            for line in txt.split("\n"):            # 逐段估算，高度依次扣减
                h = max(1, M.lines(line, sh["box"][2], size)) * per
                if h > avail + 0.03:
                    need += max(1, round((h - avail) / per))
                avail -= h
            if need:
                out.append(issue("overflow",
                                 f"{sh['name']} 约溢出 {need} 行（{size}pt，"
                                 f"行距 {round(ls, 2)}）", sh["name"]))
        low = unicodedata.normalize("NFKC", txt)
        for w in BANNED:
            if w in low:
                out.append(issue("banned-word", f"禁用词「{w}」", sh["name"]))
        out.extend(scan_seq(low, sh["name"]))
    # 禁用词与 emoji 扫到 run 级，表格单元格也算
    for r in page["runs"]:
        t = r["text"].strip()
        if not t:
            continue
        low = unicodedata.normalize("NFKC", t)
        for w in BANNED:
            if w in low:
                out.append(issue("banned-word", f"禁用词「{w}」", r["shape"]))
        out.extend(scan_seq(low, r["shape"]))
        for ch in t:
            if emoji(ch):
                out.append(issue("emoji", f"emoji {ch} 不要出现在汇报稿", r["shape"]))
                break
    if total > PAGE_CHAR_MAX:
        out.append(issue("page-char", f"本页 {total} 字 > {PAGE_CHAR_MAX}，拆页"))
    return out


def check_title(page, ctx):
    out = []
    for sh in page["shapes"]:
        if sh["name"] not in ("cap:title", "cap:statement", "cap:cover_title"):
            continue
        t = sh["text"].strip().rstrip("。")
        if not t:
            continue
        if sh["name"] != "cap:cover_title":
            if len(t) < 6:
                out.append(issue("title-short", f"「{t}」太短，写不成判断", sh["name"]))
            if t.endswith(TITLE_BAD_TAIL):
                out.append(issue("title-noun",
                                 f"「{t}」是名词短语，改写成带判断的句子", sh["name"]))
            if not any(v in t for v in TITLE_VERB):
                out.append(issue("title-no-claim",
                                 f"「{t}」读不出结论，缺少判断动词", sh["name"]))
    return out


def check_conclusion_style(page, ctx):
    out = []
    for sh in page["shapes"]:
        if sh["name"] != "cap:conclusion":
            continue
        if not (sh.get("text") or "").strip():
            continue
        runs = [r for r in page["runs"] if r["shape"] == sh["name"]]
        if not runs:
            continue
        r = runs[0]
        if r["size"] != T.SZ_CONC:
            out.append(issue("conc-size", f"结论 {r['size']}pt，应为 16pt", sh["name"]))
        if not r["bold"]:
            out.append(issue("conc-bold", "结论未加粗", sh["name"]))
        if (r["color"] or "").upper() != T.RED:
            out.append(issue("conc-color", "结论不是 #C00000", sh["name"]))
        if abs((r["track"] or 0) - T.TRACK_WIDE) > 0.11:
            out.append(issue("conc-track", f"结论字距 {r['track']}，应为 1.5 字距",
                             sh["name"]))
        if sh["alpha"] is None or sh["alpha"] < T.CONC_ALPHA - 0.02:
            out.append(issue("conc-plate",
                             f"结论白底 {sh['alpha']}，低于 45%，压图会读不清",
                             sh["name"]))
    return out


# ---- 跨页检查 ------------------------------------------------------------

def check_page_numbers(pages, ctx):
    """封面不编号；自首个编号页起逐页 +1，且页码 = 物理页序。"""
    out = []
    first = None
    for p in pages:
        n = [s["text"].strip() for s in p["shapes"] if s["name"] == "cap:page"]
        if p["type"] == "cover":
            if n:
                out.append(issue("page-on-cover", "封面不编号", "cap:page"))
            continue
        val = int(n[0]) if n and n[0].isdigit() else None
        if first is None:
            if val is None:
                continue                    # 目录可以不编号，允许
            first = (p["index"], val)
            if val != p["index"]:
                out.append(issue("page-offset",
                                 f"首页码 {val} ≠ 物理页序 {p['index']}"))
        elif val is None:
            out.append(issue("page-missing", f"第 {p['index']} 页缺页码", "cap:page"))
        elif val != p["index"]:
            out.append(issue("page-seq",
                             f"第 {p['index']} 页页码为 {val}，应等于页序"))
    if first is None and len(pages) > 1:
        out.append(issue("page-none", "全文没有页码，无法编号连续"))
    return out


def check_layouts(pages, ctx):
    out = []
    seq = [p["type"] for p in pages]
    run = 1
    for i in range(1, len(seq)):
        if seq[i] == seq[i - 1] and seq[i] not in ("cover", "toc", "layout"):
            run += 1
            if run >= 3:
                out.append(issue("layout-repeat",
                                 f"第 {i-1}–{i+1} 页连续用「{seq[i]}」，请换版式",
                                 seq[i]))
        else:
            run = 1
    return out


def check_manifest(pages, ctx):
    man = ctx.get("manifest")
    if not man:
        return [{"code": "manifest-missing", "level": "warn",
                 "msg": "没有 manifest，版式名与页型只能按形状推断"}]
    out = []
    if len(man["pages"]) != len(pages):
        out.append(issue("manifest-pages",
                         f"manifest {len(man['pages'])} 页，文件 {len(pages)} 页"))
    for m, p in zip(man["pages"], pages):
        if m["type"] != p["type"]:
            out.append(issue("manifest-type",
                             f"第 {p['index']} 页版式 {p['type']} ≠ manifest {m['type']}"))
    return out


# ---- 读文件 --------------------------------------------------------------

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def theme_fonts(prs):
    """主题的次要 / 主要字体，用于把 +mn-ea 这类引用解成真实字体名。"""
    out = {"+mn-lt": "Arial", "+mn-ea": "微软雅黑",
           "+mj-lt": "Arial", "+mj-ea": "微软雅黑"}
    try:
        m = prs.slide_masters[0]
        th = m.part.part_related_by(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme")
        x = th.blob.decode("utf-8")
        for tag, key in (("a:minorFont", "mn"), ("a:majorFont", "mj")):
            seg = x[x.find("<%s>" % tag):]
            seg = seg[:seg.find("</%s>" % tag)]
            for attr, kind in (("latin", "lt"), ("ea", "ea")):
                v = re.search(r'<a:%s typeface="([^"]*)"' % attr, seg)
                if v and v.group(1):
                    out["+%s-%s" % (key, kind)] = v.group(1)
    except Exception:
        pass
    return out


SCHEME_HEX = {"TEXT_1": "000000", "BACKGROUND_1": "FFFFFF",
              "DARK_1": "000000", "LIGHT_1": "FFFFFF",
              "TEXT_2": "44546A", "BACKGROUND_2": "E7E6E6"}


def run_color(font):
    """取颜色；主题色（tx1 / bg1）按主题映射成十六进制，取不到就返回 None。"""
    try:
        c = font.color
        if c is None or c.type is None:
            return None
        try:
            return str(c.rgb).upper()
        except Exception:
            pass
        name = str(c.theme_color).split(".")[-1].upper()
        return SCHEME_HEX.get(name)
    except Exception:
        return None


def master_body_size(prs):
    """母版 bodyStyle 第 1 级的字号：占位符没写字号时的最终依据。"""
    try:
        x = prs.slide_masters[0]._element.xml
        seg = x[x.find("<p:bodyStyle>"):]
        lvl = seg[seg.find("<a:lvl1pPr"):]
        lvl = lvl[:lvl.find("</a:lvl1pPr>")]
        m = re.search(r'sz="(\d+)"', lvl)
        return int(m.group(1)) / 100 if m else None
    except Exception:
        return None


def layout_props(lay, idx, fonts):
    """版式里同 idx 占位符的第 1 级默认字符格式；没有的都返回 None。"""
    if lay is None or idx is None:
        return {}
    for p in lay.placeholders:
        if p.placeholder_format.idx != idx:
            continue
        lst = p._element.find(qn("p:txBody"))
        if lst is None:
            return {}
        lvl = lst.find(".//" + A + "lvl1pPr/" + A + "defRPr")
        if lvl is None:
            lvl = p._element.find(".//" + A + "defRPr")
        if lvl is None:
            return {}
        props = {"size": int(lvl.get("sz")) / 100 if lvl.get("sz") else None,
                 "bold": lvl.get("b") == "1" if lvl.get("b") is not None else None,
                 "track": int(lvl.get("spc")) / 100 if lvl.get("spc") else None,
                 "color": None, "latin": None, "ea": None}
        clr = lvl.find(".//" + A + "srgbClr")
        if clr is not None:
            props["color"] = clr.get("val").upper()
        for tag in ("latin", "ea"):
            f = lvl.find(A + tag)
            if f is not None:
                v = f.get("typeface") or ""
                props[tag] = fonts.get(v, v) or None
        return props
    return {}


def layout_alpha(lay, idx):
    if lay is None or idx is None:
        return None
    for p in lay.placeholders:
        if p.placeholder_format.idx == idx:
            xml = p._element.xml
            if "<a:alpha" in xml:
                return int(xml.split('<a:alpha val="')[1].split('"')[0]) / 100000
    return None


def layout_line(lay):
    """版式自带的红线：y / 粗细 / 颜色 / 通栏，全部按模板实测核对。"""
    if lay is None:
        return None
    for sh in lay.shapes:
        if sh.shape_type != MSO_SHAPE_TYPE.LINE:
            continue
        try:
            return {"y": c(sh.top), "x": c(sh.left), "w": c(sh.width),
                    "pt": round(sh.line.width.pt, 2),
                    "color": str(sh.line.color.rgb).upper()}
        except Exception:
            return None
    return None


def read_deck(path, manifest_path):
    prs = Presentation(path)
    man = None
    if manifest_path and os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            man = json.load(f)
    types = {p["index"]: p for p in (man["pages"] if man else [])}

    pages = []
    fonts = theme_fonts(prs)
    body_sz = master_body_size(prs)
    for i, s in enumerate(prs.slides, 1):
        shapes, runs, pics = [], [], []
        lay = s.slide_layout
        for sh in s.shapes:
            idx = None
            try:
                if sh.is_placeholder:
                    idx = sh.placeholder_format.idx
            except Exception:
                idx = None
            inh = layout_props(lay, idx, fonts) if idx is not None else {}
            box = [c(sh.left), c(sh.top), c(sh.width), c(sh.height)]
            alpha = None
            try:
                if sh.fill.type is not None and sh.fill.type == 1:
                    xml = sh.fill.fore_color._xFill.xml
                    if "<a:alpha" in xml:
                        alpha = int(xml.split('<a:alpha val="')[1].split('"')[0]) / 100000
            except Exception:
                pass
            if alpha is None and idx is not None:
                alpha = layout_alpha(lay, idx)          # 白底来自版式占位符
            ls = None
            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    if para.line_spacing:
                        v = para.line_spacing
                        ls = ("pt", v.pt) if hasattr(v, "pt") else float(v)
                        break
            autofit = False
            if sh.has_text_frame:
                bodyPr = sh.text_frame._txBody.find(qn("a:bodyPr"))
                if bodyPr is not None and (bodyPr.find(qn("a:normAutofit")) is not None
                                          or bodyPr.find(qn("a:spAutoFit")) is not None):
                    autofit = True
            item = {"name": sh.name, "box": box,
                    "text": sh.text_frame.text if sh.has_text_frame else "",
                    "alpha": alpha, "w_pt": 0.0, "color": None, "ls": ls,
                    "ph": idx, "inherited": bool(inh), "autofit": autofit}
            if sh.shape_type == MSO_SHAPE_TYPE.LINE:
                try:
                    item["w_pt"] = round(sh.line.width.pt, 2)
                    item["color"] = str(sh.line.color.rgb)
                except Exception:
                    pass
            shapes.append(item)

            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    for r in para.runs:
                        rPr = r.font._rPr
                        ea = rPr.find(
                            "{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
                        size = round(r.font.size.pt, 2) if r.font.size else None
                        bold = r.font.bold
                        color = run_color(r.font)
                        latin = r.font.name
                        ea_name = ea.get("typeface") if ea is not None else None
                        src = "run"
                        if size is None or ea_name is None:
                            # 占位符没写字号 / 字体：按版式 → 母版 → 主题继承链取值
                            if inh:
                                src = "layout:%s#%s" % (lay.name, idx)
                                if size is None:
                                    size = inh.get("size") or body_sz
                                if bold is None:
                                    bold = inh.get("bold")
                                if color is None:
                                    color = inh.get("color")
                                if latin is None:
                                    latin = inh.get("latin")
                                if ea_name is None:
                                    ea_name = inh.get("ea")
                            if ea_name is None:
                                ea_name = fonts.get("+mn-ea")
                                src = src if src != "run" else "theme"
                            if latin is None:
                                latin = fonts.get("+mn-lt")
                        runs.append({
                            "shape": sh.name, "text": r.text,
                            "size": size,
                            "bold": bool(bold),
                            "color": color,
                            "latin": latin,
                            "ea": ea_name,
                            "track": int(rPr.get("spc", "0")) / 100
                            if rPr.get("spc") else (inh.get("track") or 0),
                            "src": src,
                        })
            if getattr(sh, "has_table", False):
                for row in sh.table.rows:
                    for cell in row.cells:
                        for para in cell.text_frame.paragraphs:
                            for r in para.runs:
                                runs.append({"shape": "cap:table", "text": r.text,
                                             "size": round(r.font.size.pt, 2)
                                             if r.font.size else None,
                                             "bold": bool(r.font.bold),
                                             "color": None, "latin": T.FONT_LATIN,
                                             "ea": T.FONT_EA, "track": 0})

            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                img = sh.image
                pics.append({"name": sh.name, "box": box, "px": img.size,
                             "crop": [sh.crop_left, sh.crop_top,
                                      sh.crop_right, sh.crop_bottom]})

        meta = types.get(i, {})
        ptype = meta.get("type")
        if ptype is None:                       # 无 manifest 时按形状推断
            names = {x["name"] for x in shapes}
            ptype = ("toc" if "cap:toc_item" in names else
                     "cover" if ("cap:cover_band" in names or
                                 "cap:cover_title" in names) else
                     "layout")
        pages.append({"index": i, "type": ptype,
                      "layout": lay.name, "layout_line": layout_line(lay),
                      "line": bool(meta.get("line",
                                            any(x["name"] == "cap:redline" for x in shapes))),
                      "shapes": shapes, "runs": runs, "pics": pics})
    return prs, pages, man


# ---- 通用模式（--generic：用于外部任意母版 PPT 的原位精修复检）-----------
# 不查七档字号、不查微软雅黑绑定、不查 #C00000 红线、不强制 16:9 特定尺寸；
# 只查：图片拉伸、文字溢出、页码连续性、AI 套话/路线图禁用词、空泛标题。
def warn_issue(code, msg, shape=None):
    d = issue(code, msg, shape)
    d["level"] = "warn"
    return d


def check_text_generic(page, ctx):
    out = []
    total = 0
    for sh in page["shapes"]:
        txt = sh["text"].strip()
        if not txt:
            continue
        total += len(txt)
        runs = [r for r in page["runs"] if r["shape"] == sh["name"]]
        if runs and sh["box"][2] > 0.5 and sh["box"][3] > 0.2:
            size = runs[0]["size"] or 18
            ls = sh["ls"]
            if isinstance(ls, tuple):
                ls = ls[1] / size
            ls = ls or (1.0 if sh.get("ph") is not None else T.LS_BODY)
            need = 0
            avail = sh["box"][3]
            per = size * 0.03528 * ls * 1.02
            for line in txt.split("\n"):
                h = max(1, M.lines(line, sh["box"][2], size)) * per
                if h > avail + 0.05:
                    need += max(1, round((h - avail) / per))
                avail -= h
            if need:
                if sh.get("autofit"):
                    out.append(warn_issue("overflow", f"{sh['name']} 估算超出 {need} 行（已开自动适应字号/文本框）", sh["name"]))
                else:
                    out.append(issue("overflow", f"{sh['name']} 约溢出 {need} 行（{size}pt）", sh["name"]))
    for r in page["runs"]:
        t = r["text"].strip()
        if not t:
            continue
        low = unicodedata.normalize("NFKC", t)
        for w in BANNED:
            if w in low:
                out.append(issue("banned-word", f"AI 套话禁用词「{w}」", r["shape"]))
        out.extend(scan_seq(low, r["shape"]))
        for ch in t:
            if emoji(ch):
                out.append(warn_issue("emoji", f"emoji {ch} 在正式汇报中慎用", r["shape"]))
                break
    if total > 450:
        out.append(warn_issue("page-char", f"本页 {total} 字，信息密度偏高，建议拆页或删修饰词"))
    return out


def check_title_generic(page, ctx):
    if page["index"] == 1:          # 封面允许名词短语
        return []
    all_txt = " ".join(sh["text"].strip() for sh in page["shapes"])
    if "目录" in all_txt or "CONTENTS" in all_txt.upper():
        return []
    cands = [sh for sh in page["shapes"] if sh["text"].strip() and sh["name"] in ("cap:title", "cap:statement")]
    if not cands:
        page_h = page.get("page_h", T.CANVAS_H)
        top = [sh for sh in page["shapes"] if sh["text"].strip()
               and len(sh["text"].strip()) >= 4 and sh["box"][1] < page_h * 0.30]
        if not top:
            return []
        def best_size(sh):
            rs = [r["size"] or 0 for r in page["runs"] if r["shape"] == sh["name"]]
            return max(rs) if rs else 0
        cands = [max(top, key=best_size)]
    out = []
    for sh in cands:
        t = sh["text"].strip().rstrip("。")
        if not t:
            continue
        if len(t) < 4:
            out.append(warn_issue("title-short", f"「{t}」偏短，若作正文标题可补成判断句", sh["name"]))
        if t.endswith(TITLE_BAD_TAIL):
            out.append(warn_issue("title-noun", f"「{t}」是名词短语，可改写为带判断的结论句", sh["name"]))
        elif not any(v in t for v in TITLE_VERB):
            out.append(warn_issue("title-no-claim", f"「{t}」读不出判断，可补判断动词", sh["name"]))
    return out


def page_num_val(p):
    for s in p["shapes"]:
        if s["name"] == "cap:page" and s["text"].strip().isdigit():
            return int(s["text"].strip())
    bottom = [s for s in p["shapes"] if s["box"][1] > p.get("page_h", T.CANVAS_H) - 2.8
              and s["text"].strip().isdigit() and int(s["text"].strip()) < 2000]
    return int(bottom[-1]["text"].strip()) if bottom else None


def check_page_numbers_generic(pages, ctx):
    out = []
    vals = [(p, page_num_val(p)) for p in pages]
    if all(v is None for _, v in vals):
        if len(pages) > 2:
            out.append(warn_issue("page-none", "全文未检测到页码（如属正式汇报可补页码）"))
        return out
    for p, v in vals:
        if p["index"] == 1:
            continue                # 封面是否编号由外来模板自己定
        if v is None:
            out.append(warn_issue("page-missing", f"第 {p['index']} 页未检测到页码"))
        elif v != p["index"]:
            out.append(warn_issue("page-seq", f"第 {p['index']} 页页码为 {v}，与物理页序不一致"))
    return out


GENERIC_PAGE_CHECKS = [check_images, check_text_generic, check_title_generic, check_ai_style, check_ai_label]
GENERIC_DECK_CHECKS = [check_page_numbers_generic, check_layouts, check_manifest]

PAGE_CHECKS = [check_canvas, check_sizes, check_fonts, check_redline,
               check_images, check_text, check_title, check_conclusion_style,
               check_ai_style, check_ai_label]
DECK_CHECKS = [check_page_numbers, check_layouts, check_manifest]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--json", default=None, help="收据输出路径")
    ap.add_argument("--generic", action="store_true",
                    help="通用模式：跳过红线/七档字号/指定字体，只查拉伸、溢出、页码、禁用词与标题空泛")
    a = ap.parse_args()
    if not os.path.exists(a.pptx):
        sys.exit(2)
    man_path = a.manifest or os.path.splitext(a.pptx)[0] + ".manifest.json"

    try:
        prs, pages, man = read_deck(a.pptx, man_path)
    except Exception as e:                      # 损坏文件
        print(json.dumps({"file": a.pptx, "pass": False,
                          "error": f"{type(e).__name__}: {e}"},
                         ensure_ascii=False, indent=1))
        sys.exit(2)

    page_h_cm = round(prs.slide_height / 360000, 3)
    for p in pages:
        p["page_h"] = page_h_cm
    receipt = {"file": os.path.basename(a.pptx), "mode": "generic" if a.generic else "strict",
               "canvas": [round(prs.slide_width / 360000, 3), page_h_cm],
               "pages": [], "errors": 0, "warnings": 0, "pass": True}
    page_checks = GENERIC_PAGE_CHECKS if a.generic else PAGE_CHECKS
    deck_checks = GENERIC_DECK_CHECKS if a.generic else DECK_CHECKS
    for p in pages:
        ctx = {"line": p["line"], "manifest": man, "prs": prs}
        found = []
        for fn in page_checks:
            found += fn(p, ctx)
        # 同一问题只报一次（同一形状同一 code）
        seen, uniq = set(), []
        for it in found:
            key = (it["code"], it.get("shape"), it["msg"])
            if key not in seen:
                seen.add(key)
                uniq.append(it)
        receipt["pages"].append({"index": p["index"], "type": p["type"],
                                 "line": p["line"], "issues": uniq})
        for it in uniq:
            if it.get("level") == "warn":
                receipt["warnings"] += 1
            else:
                receipt["errors"] += 1

    # 风格软提示密度统计：同一页 ai-style-* 命中 >=3 条记为聚集页（门禁规则要求改写，不直接改 exit code）
    dense_pages = []
    for p in receipt["pages"]:
        n = sum(1 for it in p["issues"] if it["code"].startswith("ai-style-"))
        if n >= 3:
            dense_pages.append({"index": p["index"], "count": n})
    receipt["ai_style_dense_pages"] = dense_pages
    receipt["issues"] = []

    for fn in deck_checks:
        for it in fn(pages, {"manifest": man}):
            receipt["issues"].append(it)
            if it.get("level") == "warn":
                receipt["warnings"] += 1
            else:
                receipt["errors"] += 1

    receipt["pass"] = receipt["errors"] == 0
    text = json.dumps(receipt, ensure_ascii=False, indent=1)
    out = a.json or os.path.splitext(a.pptx)[0] + ".lint.json"
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    if not a.json:
        print(text)
    print(f"\n{receipt['errors']} error / {receipt['warnings']} warning  "
          f"→ {'PASS' if receipt['pass'] else 'FAIL'}  收据：{out}", file=sys.stderr)
    if dense_pages:
        dp = "、".join(f"第{x['index']}页({x['count']}条)" for x in dense_pages)
        print(f"风格门禁提醒：{dp} 同页 ai-style-* 软提示 >=3 条，文案须改写后重跑 lint。", file=sys.stderr)
    sys.exit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
