#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cafe-style 8-item static checker for generated skills (L0, zero model calls).

Usage: python cafe-check.py <skill_dir>
Exit code: 0 when no FAIL (WARN allowed), 1 when any FAIL or bad usage.
"""
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SOFT_RE = re.compile(r"灵活把握|灵活处理|视情况而定|酌情|适当调整|可以考虑|根据情况")
LINK_RE = re.compile(r"`((?:references|scripts|templates|assets|agents)/[^`<>*\s]+)`")


def strip_code_fences(text):
    out, in_fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def check(skill_dir):
    skill_path = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_path):
        return [(1, "Frontmatter", "FAIL", "SKILL.md not found")]
    raw_bytes = open(skill_path, "rb").read()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    text = raw_bytes.decode("utf-8-sig").replace("\r\n", "\n")

    results = []

    # 1 Frontmatter
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm = m.group(1) if m else ""
    body = text[m.end():] if m else text
    name_m = re.search(r"^name:\s*['\"]?([^'\"\n]+)['\"]?\s*$", fm, re.M)
    name = name_m.group(1).strip() if name_m else ""
    desc_m = re.search(r"^description:[ \t]*(.*)$", fm, re.M)
    desc = ""
    if desc_m:
        first = desc_m.group(1).strip()
        if first in (">", ">-", "|", "|-"):
            parts = []
            for line in fm[desc_m.end():].splitlines()[1:]:
                if line.startswith((" ", "\t")):
                    parts.append(line.strip())
                else:
                    break
            desc = " ".join(parts)
        else:
            desc = first.strip("'\"")
    p1 = []
    if has_bom or not text.startswith("---\n"):
        p1.append("must start with --- at byte 0 without BOM")
    if not name or not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", name) or len(name) > 64:
        p1.append("invalid name")
    if not desc or len(desc) > 1024:
        p1.append(f"description len={len(desc)} invalid")
    if not re.search(r"(trigger|触发|use when|当用户)", desc, re.I):
        p1.append("description lacks trigger cue")
    results.append((1, "Frontmatter", "FAIL" if p1 else "PASS", "; ".join(p1) or f"name={name}, desc={len(desc)} chars"))

    prose = strip_code_fences(body)
    prose_lines = [l for l in prose.splitlines() if not re.search(r"禁写|禁用|反模式|不要写|❌", l)]
    prose_clean = "\n".join(prose_lines)

    # 2 Input contract & rejection
    has_input_head = bool(re.search(r"^#{2,4}\s+.*(输入契约|输入边界|输入|输入与前提)", body, re.M))
    has_input_word = ("输入契约" in prose or "输入" in prose)
    has_reject = bool(re.search(r"(不接受|不接收|返回|停止|不得.*自行|拒绝|缺.*报告)", prose))
    ok2 = (has_input_head or has_input_word) and has_reject
    results.append((2, "输入契约与前置拒绝", "PASS" if ok2 else "FAIL",
                    "present" if ok2 else "need input contract + what to do when precondition missing"))

    # 3 Executable steps + failure handling
    n_steps = len(re.findall(r"^\d+[\.、]\s*\S", body, re.M)) + len(re.findall(r"^#{2,4}\s+(Step|Phase|第)\s*\d", body, re.M | re.I))
    has_fail = bool(re.search(r"(失败|异常|fallback|兜底|降级|未找到|超时)", prose))
    ok3 = n_steps >= 3 and has_fail
    results.append((3, "流程步骤与失败处理", "PASS" if ok3 else "FAIL",
                    f"steps={n_steps}, failure_handling={has_fail}"))

    # 4 Specificity (soft words)
    n_soft = len(SOFT_RE.findall(prose_clean))
    results.append((4, "具体性(软化词<=2)", "PASS" if n_soft <= 2 else "FAIL", f"soft_words={n_soft}"))

    # 5 Minimal checkpoints
    n_cp = prose.count("🔴") + len(re.findall(r"CHECKPOINT", prose, re.I))
    st5 = "FAIL" if n_cp > 5 else ("WARN" if n_cp >= 3 else "PASS")
    msg5 = f"checkpoints={n_cp}" + (" (confirm only irreversible actions)" if n_cp >= 3 else "")
    results.append((5, "最小检查点(<=2为宜,<=5上限)", st5, msg5))

    # 6 Degradation / partial honesty
    has_degrade = bool(re.search(r"(降级|fallback|兜底|失败)", prose))
    has_honest = bool(re.search(r"(partial|不伪造|不编造|不可用|缺失|跳过|跳过原因|skipped_reason)", prose))
    results.append((6, "降级与诚实交付", "PASS" if (has_degrade and has_honest) else ("WARN" if has_degrade or has_honest else "FAIL"),
                    f"degradation={has_degrade}, no_fake_or_partial={has_honest}"))

    # 7 Deliverable artifact criteria
    has_out = bool(re.search(r"(输出|交付|产物|Output|Deliverable)", body, re.I))
    has_checkable = bool(re.search(r"(存在|非空|字段|校验|格式|schema|JSON|表格|模板|标题)", prose, re.I))
    has_fake_ceremony = bool(re.search(r"^(?!.*(不|禁)).*生成.*(自检|审查)报告", prose, re.M))
    st7 = "PASS" if (has_out and has_checkable and not has_fake_ceremony) else "FAIL"
    results.append((7, "产物判据(非汇报仪式)", st7, f"output={has_out}, checkable={has_checkable}, ceremony_bad={has_fake_ceremony}"))

    # 8 Layering + referenced files exist
    n_lines = text.count("\n") + 1
    refs = {p for p in LINK_RE.findall(text) if "." in os.path.basename(p)}
    missing = sorted(p for p in refs if not os.path.exists(os.path.join(skill_dir, p)))
    st8 = "FAIL" if (n_lines > 400 or missing) else ("WARN" if n_lines > 300 else "PASS")
    results.append((8, "分层与引用可达", st8, f"lines={n_lines}, missing_refs={missing[:5]}"))

    return results


def main():
    if len(sys.argv) != 2:
        print("Usage: python cafe-check.py <skill_dir>")
        return 1
    skill_dir = sys.argv[1]
    res = check(skill_dir)
    for num, title, status, detail in res:
        print(f"[{status}] #{num} {title} - {detail}")
    fails = [r for r in res if r[2] == "FAIL"]
    print("RESULT:", "FAIL" if fails else "PASS", f"({len(fails)} fail)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
