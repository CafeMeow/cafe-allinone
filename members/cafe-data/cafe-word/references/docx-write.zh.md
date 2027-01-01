# docx（Word 文档创建、编辑与分析）中文版

> 原文：`skills/docx/SKILL.md`（92 行）+ `scripts/`（merge_runs.py、accept_changes.py、comment.py、office/ 共享库）。61 个文件，是四件套里最精炼的一个。

frontmatter 描述：用户要创建、读取、编辑或操作 Word 文档（.docx）或模板（.dotx）时使用。触发：提到"Word 文档""word 文档"" .docx"".dotx"，或要求带目录、标题、页码、信头的正式文档；也用于从 .docx 抽取/重组内容、插换图片、查找替换、处理修订与批注、把内容转成 Word 交付物；用户要"报告、备忘录、信函、模板"且要 Word 文件时。**不要用于** PDF、电子表格、Google Docs、或与文档生成无关的编码任务。

# DOCX 创建、编辑与分析

`.docx` 就是一个装着 XML 的 ZIP 包。按任务选路线：

| 任务 | 路线 |
|---|---|
| **创建**新文档 | 写 `docx`（npm 包）脚本——见下方坑位表 |
| **编辑**既有文档 | 解包 → 改 `word/document.xml` → 重新 zip（docx-js 打不开已有文件） |
| **读取**内容 | `pandoc -t markdown file.docx` |

> 下列脚本路径相对本技能目录。

## 用 docx-js 创建——坑位表

`docx` 已预装，不要先 `npm install`；直接写脚本 `require('docx')`，仅当 require 失败才装。模型本身懂 API，要记的是这些脚枪：

- **页面默认 A4**。要 US Letter 需设 `page: { size: { width: 12240, height: 15840 } }`（DXA 单位，1440 = 1 英寸）。
- **横向**：传纵向尺寸加 `orientation: PageOrientation.LANDSCAPE`，docx-js 内部自动交换宽高。
- **表格要双份宽度**：表上设 `columnWidths` **且**每个单元格设 `width`，都用 `WidthType.DXA`（PERCENTAGE 在 Google Docs 里会坏）。列宽之和必须等于表宽。
- **表格底纹**用 `ShadingType.CLEAR`，绝不用 `SOLID`（会渲染成黑色）。
- **列表**：绝不手写 `•` 字符；用 `numbering` 配置加 `LevelFormat.BULLET`。
- **`ImageRun` 必须带 `type:`**（"png"、"jpg" 等）。
- **`PageBreak` 必须放在 `Paragraph` 里**。
- **绝不用 `\n`**——用独立的 `Paragraph` 元素。
- **标题**：在 `styles.default` 里为用到的每一级都定义样式（`title`、`heading1`、`heading2`…）：每级都要自己的字体（即使有文档默认字体）、`before`/`after` 段距（0 也要显式写）和 `keepNext`——内置样式一个都不给。
- **目录（TOC）**：标题必须用内置 `HeadingLevel.*`；自定义标题样式要设 `outlineLevel`，否则不出现在目录里。
- **别用表格当水平分隔线**——用段落底边框。
- **点线引导/同行右对齐**：在 `TextRun` 里用 `PositionalTab`（`alignment: PositionalTabAlignment.RIGHT`，`leader: PositionalTabLeader.DOT`），不要用字面 `.` 或空格填充。

## 验证产出

写完 `.docx` 必须渲染出来亲眼看：

```bash
zip -d output.docx '*/' >/dev/null || true   # 删掉 ZIP 的目录条目：Word 曾拒绝含它们的文件（云端协同打开场景）
python scripts/office/soffice.py --headless --convert-to pdf output.docx
pdftoppm -jpeg -r 100 output.pdf page
ls page-*.jpg   # 然后逐张查看图片
```

`pdftoppm` 会按总页数宽度补零（page-01.jpg…page-12.jpg）。

## 编辑既有文档

旧版 `.doc` 先转：`python scripts/office/soffice.py --headless --convert-to docx file.doc`。

```bash
python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall('unpacked')" doc.docx
# ↑ 别用 unzip：它会恢复符号链接——外来 docx 不可信
python scripts/merge_runs.py unpacked/   # 合并碎片化 run，让文本可查找
# 就地编辑 unpacked/word/document.xml —— 不要重新格式化或美化打印
(cd unpacked && rm -f ../out.docx && zip -XrDy ../out.docx .)
python scripts/office/validate.py out.docx --original doc.docx   # XSD 校验；--auto-repair 可修常见问题
# 做修订留痕？加 --author "<你的修订署名>" 检查每处修改都带修订标记
```

Word 会把文本拆进许多 `<w:r>` run（修订 id、拼写检查标记），所以你在文档里看到的完整句子在 XML 里往往不存在连续字符串。`merge_runs.py` 合并相邻同格式 run，不改内容不改渲染；也支持直接对 `.docx`（`python scripts/merge_runs.py doc.docx -o merged.docx`）。

**修订（tracked changes）**：做修订时用 `--author "<署名>"` 校验（需 `--original`）——它会报告你改了却没包 `<w:ins>`/`<w:del>` 的文本，这种事故极易发生且在"接受修订视图"里不可见。run 要包在 `<w:ins>`/`<w:del>` 里，带 `w:id`、`w:author`、`w:date` 属性。`<w:del>` 里的文本元素是 `<w:delText>` 而非 `<w:t>`。**删除段落标记**（`<w:pPr><w:rPr><w:del .../></w:rPr></w:pPr>`）表示"把本段并入下一段"——所以删整段=这个标记+给每个 run 都包 `<w:del>`。`<w:del/>` 必须在 rPr 其他子元素之前，顺序是 schema 强制的。

生成接受全部修订的干净版：`python scripts/accept_changes.py in.docx out.docx`。

**接受"删除段落标记"应把该段并入下段**——runs 全被删的段落应消失。Word 是这么做的，但 `accept_changes.py` 和 `pandoc --track-changes=accept` 不总是：两者同样失败——删掉文字却留下空段落，若原是自动编号就会显示为孤儿空圆点。两个工具的差异：pandoc 从不并段；accept_changes.py（LibreOffice）正确并段，但当被删段后跟着空间隔段时也失败。任一视图里的空圆点都是该视图的伪影，不是文档缺陷；段落在 XML 里查。

## 批注

批注需要六个互相链接的文件。用助手脚本——已解包目录模式（同时还要改 document.xml 时省一次解包/打包）或直接 `.docx` 模式：

```bash
python scripts/comment.py unpacked/ "费用上限太低"
python scripts/comment.py unpacked/ "同意" --parent 0        # 回复某条批注
python scripts/comment.py contract.docx "上限太低" -o annotated.docx   # 直接对 docx
```

脚本写 `comments.xml`、`commentsExtended.xml`、`commentsIds.xml`、`commentsExtensible.xml`、关系文件和 content-type 覆盖，批注 ID 自动分配；然后打印应加到 `word/document.xml` 的 `<w:commentRangeStart/>`/`<w:commentRangeEnd/>`/`<w:commentReference/>` 片段，让批注锚定到具体文本——**没放锚点标记前，批注存在但不可见**。

## 依赖

`docx`（npm，预装）· `pandoc` · LibreOffice（soffice）· `pdftoppm`（Poppler）

---

## 学习要点（译者注）

1. **92 行干了三件完整的事**：三路线决策表（开头就给）、创建坑位清单（每条都是"错误后果+正确写法"）、编辑验证闭环（合并 run → 改 XML → 重打包 → XSD 校验 → 渲染成图亲眼验证）。"验证=转 PDF 转 JPEG 再看图"是所有文档技能共享的 QA 模式。
2. **安全细节**：解包用 `zipfile` 不用 unzip（防符号链接攻击）；外来文件不可信的前提贯穿始终。
3. **面向中文环境迁移**：soffice 转换、pdftoppm 渲染链路可直接搬到院内 Windows；docx-js 坑位表里 A4 默认反而是我们的默认，要补的是中文字体（宋体/黑体）与页码域的写法。
