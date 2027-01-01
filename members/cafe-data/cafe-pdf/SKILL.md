---
name: "cafe-pdf"
description: "PDF 文件的全部操作：解析取数（文字版/扫描版/混合版、表格与图表提取）、创建与排版、合并拆分旋转水印加密、表单填写、渲染成图目检。当用户提到 .pdf、要求从 PDF 抽内容/转表格、生成或修改 PDF、填表单、拆合页面时主动使用。不用于 Word（用 cafe-word）、PPT（用 cafe-ppt）、Excel（用 cafe-excel）。"
---

# cafe-pdf — PDF 解析、创建与操作

> **速览**：先按任务选一条线，不要混着做。
>
> | 任务 | 去哪 |
> |---|---|
> | **读**：抽文本、抽表格、扫描件识别、图表取数 | `references/pdf-reading.md`（fitz + pdfplumber + 视觉兜底） |
> | **写**：生成 PDF、排版 | 本文「创建」节（reportlab） |
> | **改**：合并、拆分、旋转、水印、加密、抽图 | `references/pdf-ops.zh.md`（pypdf / qpdf / pdfimages 对照表） |
> | **填表单** | `references/pdf-ops.zh.md` 的 FORMS 要点（抽结构 → 分类 → 填充 → 校验图目检） |
> | **目检**：交付前看渲染结果 | 本文「渲染与目检」节（pdftoppm） |
>
> **铁律**：PDF 先判类型再解析——前 3 页平均字符数 >50 才算文字版，否则按扫描件走 OCR。用错解析器只会得到空结果。

## When to use

- Read or review PDF content where layout and visuals matter.
- Create PDFs programmatically with reliable formatting.
- Validate final rendering before delivery.

## 创建：用 reportlab 生成 PDF

| 模式 | 适用 |
|---|---|
| Canvas | 精确坐标的固定版式、证书、标签 |
| Platypus | 段落流式文档：`SimpleDocTemplate` + `Paragraph`/`Spacer`/`PageBreak` + styles |

**红线**：绝不用 Unicode 上下标字符（`₀₁₂`、`⁰¹²`）——内置字体没有这些字形，会渲染成实心黑方块。用 Paragraph 的标签写 `H<sub>2</sub>O`、`x<super>2</super>`；Canvas 直绘则手动调字号与位置。

`reportlab` 只管生成，不做布局校验——生成后必须走下面的渲染目检。

## 渲染与目检

```bash
pdftoppm -png input.pdf out_prefix        # Poppler；按总页数补零命名
```

交付前逐页看图，确认：文字不被裁切、表格不错位、无重叠元素、无黑方块、页眉页脚页码连续。任何一页有问题就回到生成侧改，不要靠口头说明带过。

## Temp and output conventions

- Use `tmp/pdfs/` for intermediate files; delete when done.
- Write final artifacts under `output/pdf/` when working in this repo.
- Keep filenames stable and descriptive.

## Dependencies (install if missing)

Prefer `uv` for dependency management.

Python packages:

```
uv pip install reportlab pdfplumber pypdf
```

If `uv` is unavailable:

```
python3 -m pip install reportlab pdfplumber pypdf
```

System tools (for rendering):

```
# macOS (Homebrew)
brew install poppler

# Ubuntu/Debian
sudo apt-get install -y poppler-utils
```

Windows：用 "Poppler for Windows" 发行包解压后把 `bin/` 加入 PATH；`pdftoppm` 检测不到时先确认这一条。

If installation isn't possible in this environment, tell the user which dependency is missing and how to install it locally.

## Environment

无必需环境变量。`CAFE_DATA` 可选，用于定位同大类的视觉兜底脚本（默认取本 SKILL.md 所在大类目录）。

## Quality expectations

- Maintain polished visual design: consistent typography, spacing, margins, and section hierarchy.
- Avoid rendering issues: clipped text, overlapping elements, broken tables, black squares, or unreadable glyphs.
- Charts, tables, and images must be sharp, aligned, and clearly labeled.
- Use ASCII hyphens only. Avoid U+2011 (non-breaking hyphen) and other Unicode dashes.
- Citations and references must be human-readable; never leave tool tokens or placeholder strings.

## Final checks

- Do not deliver until the latest PNG inspection shows zero visual or formatting defects.
- Confirm headers/footers, page numbering, and section transitions look polished.
- Keep intermediate files organized or remove them after final approval.
