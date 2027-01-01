#!/usr/bin/env python3
"""二进制 .pptx 原位精修（PPT Editor 模式）——跳过 Story，直接改现成文件。

安全铁律（代码层强制，不靠口头约定）：
1. 绝不覆盖用户原文件：默认另存 <原名>_revised.pptx；若 -o 指向与输入相同绝对路径，直接报错退出（exit 2）。
2. 改字只动文本节点，保留原段落 pPr 与 run 的 rPr（字体 / 字号 / 颜色 / 加粗 / 字距不变）。
3. 换图保持原图框的位置、尺寸（contain 模式除外，内缩居中绝不拉伸）与 z 轴层叠顺序，
   cover 模式只重算 crop_left/right/top/bottom（可用 focus 指定主体三分点，默认居中）。

用法：
    # 方式一：JSON 规格文件（批量修改推荐）
    python scripts/edit_inplace.py input.pptx --spec edits.json

    # 方式二：命令行快速替换文字（可多次）
    python scripts/edit_inplace.py input.pptx --replace 2025=2026 --replace "项目概况"="设计判断"

edits.json 结构（images 相对路径相对于 edits.json 所在目录解析）：
{
  "edits": [
    {"slide": 2, "shape": "文本框 3", "text": "第一行\n第二行"},
    {"slide": 3, "shape_index": 2, "text": "按形状序号改字（0 起，仅当页）"},
    {"slide": 4, "match": "旧标题里的关键词", "text": "改写后的判断句标题"},
    {"slide": 2, "find": "1800", "replace": "1500"},
    {"slide": "all", "find": "2025 年", "replace": "2027 年"},
    {"slide": 5, "shape": "图片 7", "image": "new_photo.jpg", "fit": "cover", "focus": [0.35, 0.4]},
    {"slide": 6, "notes": "本页汇报口径：先讲结论再讲测算边界。"}
  ]
}
"""

import argparse
import copy
import json
import os
import sys

from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn


def set_paras_keep_format(shape, lines):
    """整框替换为多行文本，逐段保留原段落格式与首 run 字符格式。"""
    tf = shape.text_frame
    lines = list(lines) or [""]
    ps = list(tf.paragraphs)
    if not ps:
        ps = [tf.paragraphs[0]]
    while len(ps) < len(lines):
        last = ps[-1]._p
        last.addnext(copy.deepcopy(last))
        ps = list(tf.paragraphs)
    for p, line in zip(ps, lines):
        el = p._p
        runs = el.findall(qn("a:r"))
        flds = el.findall(qn("a:fld"))
        for extra in runs[1:]:
            el.remove(extra)
        for f in flds:
            el.remove(f)
        for br in el.findall(qn("a:br")):
            el.remove(br)
        if runs:
            r = runs[0]
        else:
            r = el.makeelement(qn("a:r"), {})
            pPr = el.find(qn("a:pPr"))
            if pPr is not None:
                pPr.addnext(r)
            else:
                el.insert(0, r)
        for t in r.findall(qn("a:t")):
            r.remove(t)
        t = r.makeelement(qn("a:t"), {})
        t.text = line
        r.append(t)
    for p in ps[len(lines):]:
        p._p.getparent().remove(p._p)


def replace_in_paragraph(p_el, old, new):
    """跨 run 安全替换子串：把替换结果放进首个重叠 run，保留其余 run 格式。"""
    runs = p_el.findall(qn("a:r"))
    texts = []
    for r in runs:
        t = "".join(x.text or "" for x in r.findall(qn("a:t")))
        texts.append(t)
    full = "".join(texts)
    if not old or old not in full:
        return 0
    count = full.count(old)
    # 逐次替换首次出现，维护每个 run 的字符串内容，最后一次性写回 XML
    cur = list(texts)
    while True:
        joined = "".join(cur)
        pos = joined.find(old)
        if pos == -1:
            break
        end = pos + len(old)
        acc, start_i, end_i = 0, None, None
        for i, s in enumerate(cur):
            nxt = acc + len(s)
            if start_i is None and pos < nxt:
                start_i = i
            if end_i is None and end <= nxt and len(s) > 0:
                end_i = i
                break
            if end_i is None and end == nxt and len(cur) > 1 and i < len(cur) - 1 and len(cur[i + 1]) == 0:
                pass
            acc = nxt
        if start_i is None:
            break
        if end_i is None:
            end_i = len(cur) - 1
        # 计算 start_i 与 end_i 内的偏移
        before_s = sum(len(x) for x in cur[:start_i])
        after_s = sum(len(x) for x in cur[:end_i + 1]) - end
        left = cur[start_i][:pos - before_s]
        right = cur[end_i][len(cur[end_i]) - after_s:]
        cur[start_i] = left + new + (right if start_i == end_i else "")
        if end_i != start_i:
            for k in range(start_i + 1, end_i):
                cur[k] = ""
            cur[end_i] = right
    for r, s in zip(runs, cur):
        ts = r.findall(qn("a:t"))
        for extra in ts[1:]:
            r.remove(extra)
        if ts:
            ts[0].text = s
        elif s:
            t = r.makeelement(qn("a:t"), {})
            t.text = s
            r.append(t)
    return count


def replace_text_in_shape(shape, old, new):
    n = 0
    if shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            n += replace_in_paragraph(p._p, old, new)
    if getattr(shape, "has_table", False) and shape.has_table:
        for row in shape.table.rows:
            for cell in row.cells:
                for p in cell.text_frame.paragraphs:
                    n += replace_in_paragraph(p._p, old, new)
    return n


def apply_image(pic, img_path, fit="cover", focus=None):
    """原位替换图片：保持图框几何与 z 序，重算非拉伸裁切。"""
    slide_shapes = pic._parent
    old_el = pic._element
    spTree = old_el.getparent()
    idx = list(spTree).index(old_el)
    name, rot = pic.name, pic.rotation
    x, y, w, h = pic.left, pic.top, pic.width, pic.height

    iw, ih = Image.open(img_path).size
    source = iw / ih
    target = w / h
    if fit == "contain":
        # contain：内缩图框居中，保证完整可见且不拉伸
        if source > target:
            nw, nh = w, int(round(w / source))
        else:
            nh, nw = h, int(round(h * source))
        nx = x + (w - nw) // 2
        ny = y + (h - nh) // 2
        new_pic = slide_shapes.add_picture(img_path, nx, ny, nw, nh)
    else:
        new_pic = slide_shapes.add_picture(img_path, x, y, w, h)
        fx, fy = (focus if focus and len(focus) >= 2 else (0.5, 0.5))
        if source > target:
            keep = target / source
            u0 = min(max(fx - keep / 2, 0.0), 1.0 - keep)
            new_pic.crop_left = u0
            new_pic.crop_right = (1.0 - keep) - u0
        elif source < target:
            keep = source / target
            v0 = min(max(fy - keep / 2, 0.0), 1.0 - keep)
            new_pic.crop_top = v0
            new_pic.crop_bottom = (1.0 - keep) - v0

    new_pic.name = name
    try:
        new_pic.rotation = rot
    except Exception:
        pass
    # 删掉旧图元素，并把新图插回原 XML 位置，保证 z 轴层叠顺序不变且不残留旧图
    spTree.remove(old_el)
    spTree.remove(new_pic._element)
    spTree.insert(idx, new_pic._element)
    return new_pic


def find_shapes(slide, op):
    shapes = list(slide.shapes)
    if "shape_index" in op and op["shape_index"] is not None:
        i = int(op["shape_index"])
        if 0 <= i < len(shapes):
            return [shapes[i]]
        raise ValueError(f"shape_index {i} 超出范围（本页共 {len(shapes)} 个形状）")
    if op.get("shape"):
        name = op["shape"]
        hits = [s for s in shapes if s.name == name]
        if not hits:
            raise ValueError(f"找不到名为「{name}」的形状")
        occ = int(op.get("occurrence", 0))
        return [hits[occ]] if len(hits) > occ else [hits[-1]]
    if op.get("match"):
        m = str(op["match"])
        hits = [s for s in shapes if s.has_text_frame and m in s.text_frame.text]
        if not hits:
            raise ValueError(f"找不到包含「{m}」的文字形状")
        occ = int(op.get("occurrence", 0))
        return [hits[occ]] if len(hits) > occ else [hits[0]]
    raise ValueError("文字/换图操作必须提供 shape、shape_index 或 match 之一")


def apply_edits(src_path, ops, spec_dir=""):
    prs = Presentation(src_path)
    report = []
    for n_op, op in enumerate(ops, 1):
        slides_spec = op.get("slide", "all" if "find" in op else None)
        if slides_spec is None:
            raise ValueError(f"第 {n_op} 条操作缺少 slide")
        idxs = range(1, len(prs.slides) + 1) if slides_spec == "all" else (
            slides_spec if isinstance(slides_spec, list) else [slides_spec])
        done = 0
        for sidx in idxs:
            if int(sidx) < 1 or int(sidx) > len(prs.slides):
                raise ValueError(f"页码 {sidx} 超出范围（共 {len(prs.slides)} 页）")
            s = prs.slides[int(sidx) - 1]
            if "notes" in op:
                ns = s.notes_slide
                tf = ns.notes_text_frame
                if tf is not None:
                    tf.text = str(op["notes"])
                done += 1
            if "image" in op:
                p = op["image"]
                img_path = p if os.path.isabs(p) else os.path.join(spec_dir, p)
                if not os.path.exists(img_path):
                    raise ValueError(f"换图文件不存在：{img_path}")
                targets = find_shapes(s, op)
                for sh in targets:
                    if sh.shape_type != 13:
                        # 兼容占位图片（PicturePlaceholder）
                        if not getattr(sh, "image", None) and sh.shape_type != 18:
                            raise ValueError(f"目标形状「{sh.name}」不是图片形状")
                    apply_image(sh, img_path, op.get("fit", "cover"), op.get("focus"))
                    done += 1
            elif "text" in op:
                targets = find_shapes(s, op)
                lines = str(op["text"]).split("\n")
                for sh in targets:
                    if not sh.has_text_frame:
                        raise ValueError(f"目标形状「{sh.name}」没有文本框")
                    set_paras_keep_format(sh, lines)
                    done += 1
            elif "find" in op and "replace" in op:
                for sh in s.shapes:
                    done += replace_text_in_shape(sh, str(op["find"]), str(op["replace"]))
        report.append({"op_index": n_op, "changes": done,
                       "summary": {k: op[k] for k in ("slide", "shape", "shape_index", "match", "find", "image") if k in op}})
    return prs, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx", help="原始 .pptx 路径（只读，绝不覆盖）")
    ap.add_argument("--spec", help="edits.json 文件路径")
    ap.add_argument("--replace", action="append", default=[],
                    help='快速全局替换，格式 OLD=NEW（可多次使用）')
    ap.add_argument("-o", "--out", default=None,
                    help="输出路径，默认与原文件同目录的 <原名>_revised.pptx")
    a = ap.parse_args()

    src = os.path.abspath(a.pptx)
    if not os.path.exists(src):
        sys.exit(f"文件不存在：{src}")
    default_out = os.path.join(os.path.dirname(src),
                               os.path.splitext(os.path.basename(src))[0] + "_revised.pptx")
    out = os.path.abspath(a.out or default_out)
    if os.path.normcase(out) == os.path.normcase(src):
        sys.exit("拒绝执行：输出路径与原文件相同。原位精修只允许另存副本，绝不覆盖用户原文件。")

    ops, spec_dir = [], os.getcwd()
    if a.spec:
        spec_path = os.path.abspath(a.spec)
        spec_dir = os.path.dirname(spec_path)
        with open(spec_path, encoding="utf-8") as f:
            data = json.load(f)
        ops.extend(data if isinstance(data, list) else data.get("edits", []))
    for item in a.replace:
        if "=" not in item:
            sys.exit(f"--replace 格式应为 OLD=NEW：{item}")
        old, new = item.split("=", 1)
        ops.append({"slide": "all", "find": old, "replace": new})
    if not ops:
        sys.exit("未提供任何修改（请给 --spec 或 --replace）")

    try:
        prs, report = apply_edits(src, ops, spec_dir)
    except Exception as e:
        sys.exit(f"修改失败，未写出文件：{type(e).__name__}: {e}")

    os.makedirs(os.path.dirname(out), exist_ok=True)
    prs.save(out)
    rec = {"input": src, "output": out, "operations": len(ops),
           "total_changes": sum(r["changes"] for r in report), "details": report}
    print(json.dumps(rec, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
