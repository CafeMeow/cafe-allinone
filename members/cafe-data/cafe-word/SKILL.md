---
name: cafe-word
description: "Word 文档（.docx/.dotx/.doc）的读取、创建与编辑。读：正文/表格/高亮颜色提取、多文件汇总对比、嵌入图片转视觉描述。写：按模板生成报告/备忘录/信函、改既有文档内容与格式、修订留痕、加批注、产出后渲染成图目检。当用户提到 Word、.docx、.dotx、带目录页码信头的正式文档，或要求从 Word 抽内容/改内容/改样式/加批注时主动使用。不用于 PDF（用 cafe-pdf）、表格数据处理（用 cafe-excel）、演示文稿（用 cafe-ppt）、网页或 Markdown 专题页排版（用 cafe-md-to-html-report）。"
---

# cafe-word — Word 文档读取、创建与编辑

> **速览**
> - **输入**：`.docx` / `.dotx` / `.doc` 文件或目录 + 抽取或改写诉求
> - **输出**：结构化文本与表格 DataFrame、汇总对比结果；或改写后的 `.docx`（含修订与批注）
> - **读的细节**：本文往下第 1–5 节（python-docx 实作）
> - **写的细节**：`references/docx-write.zh.md`（docx-js 坑位表、编辑 XML 流程、修订与批注脚本、渲染目检）
> - **视觉兜底**：文档里的图片/图表交给 `cafe-image-ocr` 的 `scripts/caption.py`
> - **不适用**：PDF、Excel、PPT、网页排版

## 通用铁律（读任何文档都适用）

- **全量遍历**：所有段落、所有表格、所有页，不能只看第一个。
- **目录输入批量处理**：`os.path.isdir()` 为真时处理全部匹配文件再汇总，不能只处理第一个。
- **空块转视觉**：某处抽不到文字（扫描页、纯图段落、图表截图）→ 渲染/导出成图片 → 调 `cafe-image-ocr`。
- **禁止**用 `pytesseract` / `easyocr` 兜底（环境未装），也禁止用像素推断图表数值。
- **禁止**从文件名猜内容；数值类答案必须带单位，并抽查 3–5 条核对。

---

# 读取：.docx / .doc 解析

## Environment

```python
from docx import Document
import os

# python-docx is available; for .doc (old format) convert via libreoffice first
def load_doc(path):
    """Load .docx directly; convert .doc to .docx first if needed."""
    if path.lower().endswith('.doc'):
        import subprocess
        out_dir = os.path.dirname(path)
        subprocess.run(
            ['libreoffice', '--headless', '--convert-to', 'docx', '--outdir', out_dir, path],
            check=True, capture_output=True
        )
        path = path.rsplit('.', 1)[0] + '.docx'
    return Document(path)
```

---

## Core Method 1: Full Text Extraction

```python
def extract_full_text(doc_path):
    """Extract all text: paragraphs + table cells, in document order."""
    doc = load_doc(doc_path)
    lines = []

    # Iterate paragraphs and tables in body order
    from docx.oxml.ns import qn
    for block in doc.element.body:
        tag = block.tag.split('}')[-1]
        if tag == 'p':
            # Paragraph
            from docx.text.paragraph import Paragraph
            para = Paragraph(block, doc)
            text = para.text.strip()
            if text:
                lines.append(text)
        elif tag == 'tbl':
            # Table
            from docx.table import Table
            tbl = Table(block, doc)
            for row in tbl.rows:
                row_text = '\t'.join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    lines.append(row_text)

    return '\n'.join(lines)

# Usage
text = extract_full_text("/mnt/data/doc.docx")
print(text[:2000])  # preview first 2000 chars
```

---

## Core Method 2: Table Extraction (Structured)

```python
import pandas as pd

def extract_all_tables(doc_path):
    """Extract all tables from a Word document as list of DataFrames."""
    doc = load_doc(doc_path)
    tables = []

    for i, tbl in enumerate(doc.tables):
        rows = []
        for row in tbl.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        if not rows:
            continue
        # Use first row as header if it looks like a header
        df = pd.DataFrame(rows[1:], columns=rows[0]) if rows else pd.DataFrame()
        tables.append((i, df))
        print(f"Table {i}: {df.shape[0]} rows × {df.shape[1]} cols")
        print(df.head(3))

    return tables

# Usage
tables = extract_all_tables("/mnt/data/doc.docx")
```

---

## Core Method 3: Format-Aware Extraction (Color / Highlight)

Some questions require reading cell background color or text highlight color
(e.g., "标黄的行", "红色文字"). Use XML-level access:

```python
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

def get_paragraph_highlight(para):
    """Return highlight color name of first run, or None."""
    for run in para.runs:
        rPr = run._r.find(qn('w:rPr'))
        if rPr is not None:
            hl = rPr.find(qn('w:highlight'))
            if hl is not None:
                return hl.get(qn('w:val'))  # e.g. 'yellow', 'cyan', 'red'
    return None

def get_table_cell_shading(cell):
    """Return background color hex of a table cell, or None."""
    tcPr = cell._tc.find(qn('w:tcPr'))
    if tcPr is not None:
        shd = tcPr.find(qn('w:shd'))
        if shd is not None:
            return shd.get(qn('w:fill'))  # hex color, e.g. 'FFFF00'
    return None

# Example: find all highlighted paragraphs
def find_highlighted_rows(doc_path, color='yellow'):
    doc = load_doc(doc_path)
    highlighted = []
    for i, para in enumerate(doc.paragraphs):
        hl = get_paragraph_highlight(para)
        if hl == color or (color == 'yellow' and hl in ('yellow', 'FFFF00')):
            highlighted.append((i, para.text))
    return highlighted

# For table cells with yellow background:
def find_highlighted_table_cells(doc_path, fill_colors=('FFFF00', 'FFD700')):
    doc = load_doc(doc_path)
    results = []
    for t_idx, tbl in enumerate(doc.tables):
        for r_idx, row in enumerate(tbl.rows):
            for c_idx, cell in enumerate(row.cells):
                color = get_table_cell_shading(cell)
                if color and color.upper() in fill_colors:
                    results.append({
                        'table': t_idx, 'row': r_idx, 'col': c_idx,
                        'color': color, 'text': cell.text.strip()
                    })
    return results
```

---

## Core Method 4: Multi-File Aggregation

When the user asks about "these files" or the input is a directory:

```python
def process_all_docs(file_list, extractor_fn):
    """Apply extractor to all files and aggregate results."""
    all_results = []
    for path in file_list:
        print(f"\n=== Processing: {os.path.basename(path)} ===")
        try:
            result = extractor_fn(path)
            all_results.append({'file': os.path.basename(path), 'data': result})
        except Exception as e:
            print(f"  ERROR: {e}")
    return all_results

# Example: extract text from all .docx in a directory
doc_files = [f for f in all_files if f.lower().endswith(('.docx', '.doc'))]
results = process_all_docs(doc_files, extract_full_text)
```

---

## Core Method 5: Embedded Images → Caption

When a Word doc contains embedded images (charts, screenshots):

```python
import zipfile, io, subprocess, json, os

# CAFE_DATA = 本大类目录的绝对路径，例如 <pkg>/members/cafe-data
CAFE_DATA = os.environ.get("CAFE_DATA", ".")
CAPTION = os.path.join(CAFE_DATA, "cafe-image-ocr", "scripts", "caption.py")

def extract_and_caption_images(doc_path, prompt=None):
    """Extract all images from .docx and caption each one."""
    # .docx is a ZIP archive; images are in word/media/
    results = []
    with zipfile.ZipFile(doc_path, 'r') as z:
        media_files = [n for n in z.namelist() if n.startswith('word/media/')]
        for media in media_files:
            ext = os.path.splitext(media)[-1].lower()
            if ext not in ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.wmf', '.emf'):
                continue
            # Save to temp
            tmp_path = f"/tmp/{os.path.basename(media)}"
            with z.open(media) as src, open(tmp_path, 'wb') as dst:
                dst.write(src.read())
            # Caption
            cmd = ["python3", CAPTION, tmp_path, "--json"]
            if prompt:
                cmd += ["--prompt", prompt]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                desc = json.loads(r.stdout).get("description", "")
                results.append({'image': media, 'caption': desc})
                print(f"  {media}: {desc[:100]}...")
            else:
                print(f"  {media}: caption failed — {r.stderr[:80]}")
    return results
```

---

## Common Patterns

### Font/size check (字号检查)
```python
from docx.shared import Pt

def check_font_sizes(doc_path):
    doc = load_doc(doc_path)
    issues = []
    for i, para in enumerate(doc.paragraphs):
        for run in para.runs:
            size = run.font.size
            size_pt = size.pt if size else None
            # Also check style-level font
            if size_pt is None:
                style_size = run.style.font.size if run.style else None
                size_pt = style_size.pt if style_size else None
            issues.append({'para': i, 'text': run.text[:30], 'size_pt': size_pt})
    return issues
```

### Spell/grammar check (错别字)
- Use full-text extraction, then search with string matching or pass to LLM for proofreading
- Do NOT try to install hunspell or other spell-check tools

### Keyword search (全文定位)
```python
def find_keyword(doc_path, keyword):
    text = extract_full_text(doc_path)
    idx = text.find(keyword)
    if idx >= 0:
        context = text[max(0, idx-100):idx+200]
        print(f"Found '{keyword}' at pos {idx}:\n{context}")
    else:
        print(f"'{keyword}' not found. Try broader search.")
        # Try case-insensitive or partial match
        for kw in keyword.split():
            if kw in text:
                print(f"  Partial match for '{kw}'")
```

---

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| Only read `doc.paragraphs`, miss tables | Use the body-order iterator in Method 1 |
| Single file when input is multi-file | Check `os.path.isdir()`, iterate all |
| Highlighted cells not detected | Use XML-level `w:shd` / `w:highlight` (Method 3) |
| `.doc` format fails to open | Convert to `.docx` via libreoffice (Method 0) |
| Embedded charts look empty | Extract images from ZIP, caption each (Method 5) |
| Font size is None | Check both run-level and style-level (Method for font check) |

---

# 写入：创建与编辑 .docx

三条路线，先选路线再动手：

| 任务 | 路线 |
|---|---|
| **从零创建** | 写 `docx`（npm，docx-js）脚本；`require('docx')` 失败才 install |
| **改既有文档** | 解包 → 就地改 `word/document.xml` → 重新 zip（docx-js 打不开已有文件） |
| **只读快速预览** | `pandoc -t markdown file.docx` |

## 创建时最容易踩的六条

- 页面默认 A4；US Letter 要显式给 `page.size`（DXA，1440 = 1 英寸）
- 表格宽度要设两处：表上 `columnWidths` **且**每个单元格 `width`，都用 `WidthType.DXA`
- 表格底纹用 `ShadingType.CLEAR`，用 `SOLID` 会渲染成黑色
- 别手写 `•`，用 `numbering` + `LevelFormat.BULLET`；别用 `\n`，用独立 `Paragraph`
- `ImageRun` 必须带 `type:`；`PageBreak` 必须放在 `Paragraph` 里
- 目录（TOC）依赖内置 `HeadingLevel.*`；自定义标题要设 `outlineLevel` 才进目录

## 编辑既有文档的闭环

```text
解包（用 zipfile，别用 unzip——会恢复符号链接）
  → 合并碎片化 run（否则完整句子在 XML 里不存在连续字符串）
  → 就地改 word/document.xml（不要重新格式化/美化打印）
  → 重新打包
  → XSD 校验（可带 --original 做基线）
  → 渲染成 PDF → 转 JPEG → 逐张看图
```

**修订留痕**：改了内容必须包在 `<w:ins>` / `<w:del>` 里，带 `w:id`/`w:author`/`w:date`；`<w:del>` 内文本元素是 `<w:delText>`。删整段 = 给每个 run 包 `<w:del>` + 在 `pPr/rPr` 里标删除段落标记。

**批注**：批注需要六个互相链接的部件，别手写；用助手脚本生成后，还要把 `<w:commentRangeStart/>`、`<w:commentRangeEnd/>`、`<w:commentReference/>` 加进 `document.xml`——**没加锚点，批注存在但看不见**。

## 交付前必须目检

任何 `.docx` 产出都要渲染成图亲眼看：转 PDF → `pdftoppm -jpeg -r 100` → 逐张检查错位、断表、黑方块、字体缺失。中文环境额外确认宋体/黑体已嵌入或已声明，页码域正常显示。

> 完整的 docx-js 坑位表、修订 XML 顺序规则、accept_changes 的已知差异（删段不并段会留孤儿空圆点）见 `references/docx-write.zh.md`。

---

## 边界

- 做**成套演示文稿**或网页 deck → `cafe-ppt-barista`
- 处理 PDF 表单/合并拆分 → `cafe-pdf`
- 从表格数据出正式文档：数据侧先走 `cafe-excel`，成稿排版再回到本技能

