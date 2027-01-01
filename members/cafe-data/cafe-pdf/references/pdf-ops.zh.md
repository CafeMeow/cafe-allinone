# pdf（PDF 处理）中文版

> 原文：`skills/pdf/` = SKILL.md（314 行）+ REFERENCE.md（612 行，进阶参考）+ FORMS.md（294 行，表单填写）+ `scripts/`（表单结构抽取、边界框校验、填充、校验图生成等 8 个脚本）。三层渐进披露的标准样本：SKILL.md 速查 → REFERENCE 进阶 → FORMS 专项。

frontmatter 描述：用户想对 PDF 文件做**任何事**都使用：读取/抽取文本表格、合并拆分、旋转页面、加水印、创建新 PDF、填写表单、加解密、抽取图片、对扫描件 OCR 使其可搜索。用户提到 .pdf 或要求产出 PDF 就触发。

# PDF 处理指南

## 概览

本指南覆盖 Python 库与命令行工具的核心 PDF 操作。进阶特性、JavaScript 库、详细示例见 REFERENCE.md；**填 PDF 表单读 FORMS.md 并遵循其指令**。

## 快速开始

```python
from pypdf import PdfReader, PdfWriter
reader = PdfReader("document.pdf")
print(f"Pages: {len(reader.pages)}")
text = "".join(page.extract_text() for page in reader.pages)
```

## Python 库

### pypdf —— 基础操作

**合并**：writer 循环 add_page 后 write。**拆分**：逐页各建 writer 单独存。**元数据**：`reader.metadata`（title/author/subject/creator）。**旋转**：`page.rotate(90)`（顺时针 90 度）后 add_page 写出。

### pdfplumber —— 文本与表格抽取

- `page.extract_text()` 保版面取文本。
- `page.extract_tables()` 取表格（每格为列表行）。
- 进阶：逐页抽表转 `pd.DataFrame` 后 `pd.concat` 汇总导出 xlsx。

### reportlab —— 创建 PDF

- Canvas 模式：`canvas.Canvas("hello.pdf", pagesize=letter)` + `drawString`/`line`/`save`。
- Platypus 模式：`SimpleDocTemplate` + `Paragraph`/`Spacer`/`PageBreak` + `styles` 构建 story 后 `doc.build(story)`。
- **上下标（重要）**：绝不用 Unicode 上下标字符（₀₁₂…、⁰¹²…）——内置字体无这些字形，会渲染成实心黑方块。用 Paragraph 的 XML 标签：`H<sub>2</sub>O`、`x<super>2</super>`。canvas 直绘文本则手动调字号与位置。

## 命令行工具

- **pdftotext**（poppler-utils）：`pdftotext input.pdf output.txt`；`-layout` 保版面；`-f 1 -l 5` 指定页。
- **qpdf**：合并 `qpdf --empty --pages file1.pdf file2.pdf -- merged.pdf`；拆页 `qpdf input.pdf --pages . 1-5 -- pages1-5.pdf`；旋转 `--rotate=+90:1`；解密 `--password=xxx --decrypt`。
- **pdftk**（如有）：合并/`burst` 拆分/`rotate 1east`。

## 常见任务

- **扫描件 OCR**：`pdf2image.convert_from_path` 转图片 + `pytesseract.image_to_string` 逐页识别（需 pip install pytesseract pdf2image）。
- **水印**：读取水印页，逐页 `page.merge_page(watermark)` 后写出。
- **抽图片**：`pdfimages -j input.pdf output_prefix`。
- **加密**：`writer.encrypt("userpassword", "ownerpassword")`。

## 快速对照表

| 任务 | 最佳工具 | 命令/代码 |
|---|---|---|
| 合并 | pypdf | `writer.add_page(page)` |
| 拆分 | pypdf | 每页一文件 |
| 取文本 | pdfplumber | `page.extract_text()` |
| 取表格 | pdfplumber | `page.extract_tables()` |
| 建 PDF | reportlab | Canvas 或 Platypus |
| 命令行合并 | qpdf | `qpdf --empty --pages ...` |
| OCR | pytesseract | 先转图片 |
| 填表单 | pdf-lib 或 pypdf | 见 FORMS.md |

## REFERENCE.md 要点（进阶层，L2）

- **pypdfium2**：PDFium（Chromium 的 PDF 库）的 Python 绑定，PyMuPDF 替代品。快速渲染：`page.render(scale=2.0).to_pil()` 存 PNG/JPEG；文本抽取走 `page.get_textpage().get_text_range()`。
- **pdf-lib**（JS，MIT）：任意 JS 环境创建/修改 PDF——`PDFDocument.load` 载入既有文件加页写字；`create` 从零建（embedFont、drawText/drawRectangle、表格布局）；`copyPages` 跨文件复制页实现合并。
- **pdfjs-dist**（Mozilla）：浏览器端渲染，worker 配置后 `getDocument` → `getPage` → `getViewport` → canvas 渲染。
- 另含排错指南。

## FORMS.md 要点（表单填写专项，L2）

配套脚本（相对技能目录）：`check_bounding_boxes.py`、`check_fillable_fields.py`、`convert_pdf_to_images.py`、`create_validation_image.py`、`extract_form_field_info.py`、`extract_form_structure.py`、`fill_fillable_fields.py`、`fill_pdf_form_with_annotations.py`。

核心方法论：先用 `extract_form_structure.py`/`extract_form_field_info.py` 摸清表单字段与坐标 → 判断是 AcroForm 可填字段还是平 PDF → 可填字段走 `fill_fillable_fields.py`，平 PDF 走注释叠加（annotations）方案 → 填完用 `convert_pdf_to_images.py` + `create_validation_image.py` + `check_bounding_boxes.py` 生成校验图，**目视核对**文字落点是否越界/错位。

---

## 学习要点（译者注）

1. **三层披露的标准落地**：SKILL.md 是"速查手册"（决策表+最常用代码），REFERENCE.md 承接进阶库，FORMS.md 是独立专项入口——SKILL.md 开头一句话就把读者路由过去（"要填表单？读 FORMS.md"）。sn-search-* 六个技能应学这个入口路由写法。
2. **"不可用 Unicode 上下标"这类反直觉红线**要放在显眼位置并给替代方案，因为模型最容易犯且最难自查。
3. **表单填写的数据流**（抽取结构 → 分类可填/平 PDF → 双方案 → 渲染校验图目视核对）可以整体搬到设计院的"报建表格自动填报"场景。
