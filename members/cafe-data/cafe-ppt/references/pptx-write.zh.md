# pptx（演示文稿创建、编辑与分析）中文版

> 原文：`skills/pptx/SKILL.md`（271 行）+ `scripts/`（slide_text.py、thumbnail.py、add_slide.py、clean.py、apply_theme.js、office/validate.py、office/soffice.py）。四件套里最长、设计规范最细的一个。

frontmatter 描述：**只要 .pptx 或 .potx 文件以任何方式被涉及——输入、输出或两者**就使用。包括：创建幻灯片组/pitch deck/演示；读取/解析/抽取任何 .pptx/.potx 的文本（即使抽出的内容另作他用，如写邮件或摘要）；编辑/修改/更新既有演示；合并或拆分幻灯片文件；处理模板（.potx）、版式、演讲者备注、批注。用户提到"deck""slides""演示"，或引用 .pptx/.potx 文件名时一律触发，无论后续用途。**只要一个 pptx 文件需要被打开、创建或碰一下，就用本技能。**

# PPTX 创建、编辑与分析

`.pptx` 是 ZIP+XML。按任务选路线：

| 任务 | 路线 |
|---|---|
| **创建**新 deck | 写 `pptxgenjs` 脚本——见坑位表——并按「结构化 deck」方式搭，除非用户要一次性快丢 |
| **编辑**既有 deck，或从模板搭 | 解包 → 改 `ppt/slides/slideN.xml` → zip |
| **读取**内容 | `python scripts/slide_text.py deck.pptx`（每页一块，`<!-- Slide number: N -->` 分隔）；视觉网格：`python scripts/thumbnail.py deck.pptx` |

## 脚本清单

| 脚本 | 作用 |
|---|---|
| `slide_text.py deck.pptx` | 每页标题、文本、表格、图表数据（散点/气泡只给系列名）、图片 alt、备注，输出 markdown；支持 .potx |
| `thumbnail.py deck.pptx [前缀]` | 带标签的全页网格，用于挑模板版式；仅 .pptx；**必须传前缀**，默认值会覆盖同目录其他 deck 的网格 |
| `add_slide.py unpacked/ slide2.xml [--after slideN.xml]` | 复制一页（或 slideLayoutN.xml）并处理全部包内登记；也支持直接对 .pptx 加 `-o out.pptx` |
| `clean.py unpacked/` | 删不再被引用的页、媒体、关系。**在 `<p:sldIdLst>` 定稿后运行** |
| `apply_theme.js` | Node 模块：`pres.writeFile()` 后 `await applyTheme("deck.pptx", THEME)` 把主题色与名称写进 deck 主题；也有 CLI 形式 |
| `office/validate.py deck.pptx [--original src.pptx]` | Schema、关系、content-type、图表与页面检查，每个失败都指名修法；模板衍生 deck 必传 `--original`，把模板自身的 XSD 错误基线化 |
| `office/soffice.py --headless --convert-to pdf` | LibreOffice 包装——裸 soffice 在沙盒里会挂 |

## 用 pptxgenjs 创建——坑位表

`pptxgenjs` 预装，require 失败才 install。模型懂 API，要记脚枪：

- **加页之前先设 `pres.layout`**。默认画布 `LAYOUT_16x9` = 10″×5.625″，不是 13.3″ 宽；越界坐标照样写入不裁剪，形状直接不在页上（`LAYOUT_WIDE` 是 13.3″×7.5″）。
- **十六进制色：永远不带 `#`、永远不超 6 位**。`color: "FF0000"`。`"#FF0000"` 或把 alpha 揉进色值（"00000020"）都会**损坏文件**。透明度：填充与图片用 `transparency: 0-100`，阴影用 `opacity: 0.0-1.0`——写在对方身上会被静默忽略。
- **pptxgenjs 会原地变异 option 对象**（首次使用时转 EMU）。绝不两个 `add*` 调用共享同一个 shadow/options 对象——每次新建。
- **阴影 `offset` 必须 ≥0**——负值损坏文件。想往上投影用 `angle: 270` 加正 offset。
- **`letterSpacing` 被静默忽略**——真选项叫 `charSpacing`。
- **列表**：每项设 `bullet: true`，绝不字面 `•`（会出双圆点）。数组项除最后一个外都设 `breakLine: true`。段间距用 `paraSpaceAfter`，别用 `lineSpacing`（间隙巨大）。
- **每个输出文件一个 `new pptxgen()`**——绝不复用实例。
- **`rectRadius` 只对 `ROUNDED_RECTANGLE` 生效**。
- **不支持渐变填充**——用渐变图片当背景。
- **每个不带 `placeholder` 的 `addText` 都要 `isTextBox: true`**——否则形状缺 `txBox="1"`，读屏器会把文本当"图形"播报。视觉无差异。
- **文本框自带内边距**——文本要与形状/线/图标同 x 对齐时设 `margin: 0`。
- **演讲备注放 `slide.addNotes("...")`**（纯文本，每页一次），绝不放页面文本框。
- **图表保持原生**：PowerPoint 能画的都用 `addChart()`（组合图传 `{type,data,options}` 数组）。库没暴露的原生特性（趋势线、误差线）自己算系列或后处理 OOXML——**不要退回贴图**。只有 PowerPoint 无原生形态的图（桑基、网络、弦图）才用图片。
- **默认图表很裸**——无标题无数据标签、配色老气。设 `showTitle`+`title`、`showValue: true`+`dataLabelPosition`、自配 `chartColors`，并收敛边框（`catAxisLabelColor`/`valAxisLabelColor`、`valGridLine: {color,size}`、`catGridLine: {style:"none"}`，单系列 `showLegend: false`）。
- **堆叠柱/条形图的 `dataLabelPosition` 只能 `ctr`/`inEnd`/`inBase`**——`outEnd` **损坏文件**。
- **用 `secondaryValAxis`/`secondaryCatAxis` 的组合系列必须在图表选项里同时给 `valAxes` 和 `catAxes` 各两项**——缺了 pptxgenjs 写出未声明的轴 id，PowerPoint **丢弃该图表**并报文件损坏。只给 `valAxes` 不够。
- **`writeFile()` 之后跑 `validate.py`**——它会抓出 PowerPoint 拒开而其他工具都放行的图表/页面 XML 错误（包括上述两条），每条指名修法。**在生成器里修，别手改打包后的 XML**。
- **绝不重排 `<p:presentation>` 的子元素**。pptxgenjs 把 `<p:notesMasterIdLst>` 紧跟 `<p:sldIdLst>` 写、两个 master 指同一主题部件，PowerPoint 能读——挪动元素同一文件就打不开。
- **图标**：`react-icons` 渲染成 SVG → `sharp` 栅格化 ≥256px → `addImage({ data: "image/png;base64," + buf.toString("base64") })`——前缀必须带。
- **`defineSlideMaster()` 建的是"版式"不是 master**——每次调用产出一个 slideLayoutN.xml，挂在唯一一个不可更改的 master 下。跟用户说的时候叫"版式"。
- **`pres.company` 与 `defineSlideMaster()` 的 `title` 写入 XML 时不转义**——含 `&`（"Harrow & Sons"）会让 docProps/app.xml 或版式无法解析、validate.py 失败。这两处手写 `&amp;`（`masterName` 同理）。`title`、`subject`、`author`、节标题、`objectName`、备注、页面文本均已自动转义。

### 结构化 deck（Structured Decks）

基于主题、版式、占位符与分节搭的 deck，可以一处换肤、在 PowerPoint 里顺手编辑。**所有新 deck 默认都这样搭**，除非用户要一次性快丢。

1. **主题先行**：`THEME = { name, headFontFace, bodyFontFace, colors: { dk1, lt1, dk2, lt2, accent1…accent6, hlink, folHlink } }`，色值 hex。`pres.theme` 只吃两个字体。之后不再指名字体——标题走标题字体、其他走正文字体——唯一例外图表文本硬编码 Arial：给它的 `*FontFace` 传 `"+mn-lt"`（主题正文字体；`"+mj-lt"` 为标题字体）。
2. **颜色一律 `pres.SchemeColor`**：`C.text1/text2` = dk1/dk2，`C.background1/background2` = lt1/lt2。**注意**：`valGridLine.color`、`catGridLine.color`、`shadow.color`、单系列柱图的 `invertedColors` 及多于一个的 `chartColors` 只收 hex——这些位置传 scheme 色会静默写成 `<a:srgbClr val="bg2"/>`，之后换主题也不会跟随。
3. **分节**：在节的首页前 `pres.addSection({ title })`，然后每个 `addSlide` 带 `sectionTitle`。没带节的页（或节都前置声明时表格自动分页产生的续页）会掉进流浪的 "Default-N" 节。
4. **每种页框一个版式**（`defineSlideMaster()`）：标题页、节分隔页、仅标题页、图表+点评页、表格页；深浅变体按需。文本区域是命名的占位符，带位置/尺寸/字重/`color`——图表、图片、表格占位符也要 `color`，否则提示文本和 run 数组会写死 `000000`。页脚、logo、页码放版式上，永不放页上。
5. **按名字填充**：`addSlide({ masterName, sectionTitle })` 后 `addText("…", { placeholder: "title" })`，不传位置/尺寸/颜色——占位符自身选项优先，未覆盖的属性（斜体、对齐、字体）依然生效；可用 `[{ text, options }]` 给单个 run 定样式。**`placeholder` 或 `masterName` 拼错会静默失败**（流浪文本框落在 0,0；页面是空白版式）。只有 `title`/`body`/`chart` 占位符能纯按名填充：`addImage({ placeholder })` 只取占位符的 x/y 不取尺寸（会成 1″×1″）——要补传 `w`/`h`；`addTable({ placeholder })` 只取 x/y——永远补 `w`；表格自动分页时无视占位符直接跑出页面，还要传 `x`、`y`、`autoPageSlideStartY`（等于 y，否则续页从上边距起排）、给版式留出避开页脚的底部 `margin`，续页标题经 `slide.newAutoPagedSlides` 填。
6. **版式是页框，不是"设计灵感"里那个 layout**。卡片、图标、数字标注、图片仍在页框之上逐页组装，用 scheme 色，每个元素带 `objectName`；多数内容页落在"仅标题"版式上。
7. **写完再套主题**：`await pres.writeFile(...)` 后 `await applyTheme("deck.pptx", THEME)`。pptxgenjs 写不了主题色：跑之前 scheme 色都解析为 Office 出厂色。若在只收 hex 的选项里传了 scheme 色它会抛错且不改任何东西——照报错修，重建。

## 编辑既有 deck 与模板

先挑版式：`python scripts/thumbnail.py template.pptx template-thumbs`——**第二个参数必须传、按 deck 命名**，默认 `thumbnails` 会让同目录两个 deck 的网格互相覆盖且无声（仅模板分析用；视觉 QA 要走"转图片"的全分辨率渲染，且只收 .pptx——.potx 先复制成 .pptx 名）。配合 slide_text.py 把各内容节映射到模板页，**版式要换着用**——别每节都塞同一页"标题+列表"。

```bash
python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall('unpacked')" deck.pptx
python scripts/add_slide.py unpacked/ slide2.xml --after slide2.xml   # 复制页（或版式）；打印新页路径
# 重排/删页 = 编辑 ppt/presentation.xml 的 <p:sldIdLst>
python scripts/clean.py unpacked/                                     # 删除后：清孤儿页、媒体、关系
# 在 ppt/slides/slideN.xml 里改内容
(cd unpacked && rm -f ../out.pptx && zip -XrDy ../out.pptx .)         # 从目录内部打包；先 rm 否则已删部件残留
python scripts/office/validate.py out.pptx --original deck.pptx
```

- **一切结构操作（加、删、重排）都在编辑任何页面内容之前做**。add_slide.py 逐字节复制页面文件——先编辑后复制会克隆你的编辑；clean.py 删任何不在 `<p:sldIdLst>` 里的页，包括你刚写的那页。
- **绝不手工复制页面文件**——add_slide.py 完成新页所需的全部登记并汇报（`Created ppt/slides/slide17.xml from slide2.xml`）。直接对文件用时**必须传 `-o`，否则原地改写输入 deck**。复制的页仍**引用**源页的图表/SmartArt/内嵌对象部件而非克隆——改一页的图表会连带另一页。
- **用 python-pptx 注意**三件事：不能复制页（唯一入口 `add_slide(layout)`）；`text_frame.text = "..."` 会把段落塌缩成单个无格式 run（改赋 `run.text`）；多数模板美术用的 SVG/EMF 读不了（`add_picture` 抛 UnidentifiedImageError）。
- 旧版 `.ppt` 先转 pptx；`.potx` 解包打包流程相同——输出保留 .potx 扩展名。
- 复用模板图标/图片：复制已含它的页或版式。

填模板时：
- 写 XML 变换用 `defusedxml.minidom` 解析——用 `xml.etree.ElementTree` 回写 OOXML 会改写命名空间前缀、损坏 deck。
- **模板槽位 ≠ 源条目数**。模板画 4 个团队成员你有 3 个，就删第 4 人的整个组（图+文本框），不是只删文字——QA 时再查孤儿视觉元素。
- 每个列表项一个 `<a:p>`——绝不拼成一段。复制同级 `<a:pPr>` 保间距；标题、节头、内联标签（`状态：`、`负责人：`）的 `<a:rPr>` 加 `b="1"`。
- 圆点从版式继承；只在覆盖时加 `<a:buChar>`、`<a:buAutoNum>`（编号）或 `<a:buNone>`——文本里绝不写字面 `•`。
- 带首尾空格的文本要在 `<a:t>` 上加 `xml:space="preserve"`。

## 内容与叙事

- **一页一个信息**。deck 按主题推进、逐条信息推进。
- **常用金字塔结构**：主张先行 → 预览各节的执行摘要 → 各节 → 结论（通常带落地的下一步）。
- **结构匹配篇幅**：短 deck 可不要首尾；长 deck 需要分节页。
- **为 deck 的目的而建**：决策、共识、庆祝、化解分歧、开启讨论。
- **为使用方式而建**：现场讲要有叙述与讨论空间；预读件必须自己扛完整叙事；高管现场会要字少图强；字多的详版适合专家或离线阅读；分析型报告靠图表。
- **现场 deck 按时长配页**：每页约 1.5-2 分钟，留问答时间。

## 设计指南

**别做无聊的页**。白底纯列表打动不了任何人。

### 动手前
- **选大胆的、由内容决定的配色**：色板要"为这个主题而设计"。把你的颜色换到另一份完全不同的演示里仍然成立，说明选择还不够具体。
- **主次分明**：一个主色占 60-70% 视觉权重，配 1-2 个辅助色 + 一个锐利强调色。绝不让所有颜色均分。
- **深浅对比**：标题页+结论页深底、内容页浅底（"三明治"结构）；或全程深底走高级感。
- **确立一个视觉母题**：选**一个**独特元素反复出现——圆角图框、色圈里的图标。贯穿每一页。**不要用色条或强调条纹当母题**（见"避免"清单）。

### 参考色板（原文 10 组，节选）
| 主题 | 主色 | 辅色 | 强调 |
|---|---|---|---|
| Midnight Executive | `1E2761` 藏青 | `CADCFC` 冰蓝 | `FFFFFF` 白 |
| Forest & Moss | `2C5F2D` 森林绿 | `97BC62` 苔绿 | `F5F5F5` 奶白 |
| Coral Energy | `F96167` 珊瑚 | `F9E795` 金 | `2F3C7E` 藏青 |
| Warm Terracotta | `B85042` 陶土 | `E7E8D1` 沙 | `A7BEAE` 鼠尾草绿 |
| Charcoal Minimal | `36454F` 炭 | `F2F2F2` 灰白 | `212121` 黑 |
| Cherry Bold | `990011` 樱桃红 | `FCF6F5` 灰白 | `2F3C7E` 藏青 |

### 每一页
**每页都要有视觉元素**——图、表、图标或形状。纯文字页留不住记忆。

- 布局：双栏（左文右图）、图标+文字行（色圈图标、粗标题、下方说明）、2×2 或 2×3 网格、半出血图片+内容叠加。
- 数据呈现：大数字标注（60-72pt 大数+小标签）、对比双栏（前后、优劣、并排方案）、时间线或流程（编号+箭头）。
- 打磨：节标题旁色圈小图标；关键数字或 tagline 用斜体强调。

### 字体（QA 可信度是核心考量）
**写进 .pptx 的字体名由用户的 PowerPoint 渲染，不由本环境渲染。** 视觉 QA 经 LibreOffice 渲染，缺的字体用替代——某些替代宽度不同，QA 预览的溢出/不溢出可能与真实 deck 不符。保 QA 可信：
- **安全字体**（QA 宽度保真且 Office 自带）：Arial、Calibri、Cambria、Times New Roman、Courier New、Bookman Old Style、Century Schoolbook。正文与一切"宽度要紧"的地方用这些。
- **零风险个性标题**：安全清单衬线标题（Cambria/Bookman/Century Schoolbook）配安全清单无衬线正文（Calibri/Arial）。
- 用户点名清单外字体（Georgia、Trebuchet MS 等）：照用，但容器留 ~10% 余量，且别信该元素的 QA 文字贴合度。
- **QA 不可信字体**：Georgia、Trebuchet MS、Impact、Arial Black、Garamond、Consolas、Palatino Linotype、Calibri Light。标题/点缀可留余量用；别信其 QA 贴合度。
- **绝不默认 Aptos**——2023 后 Office 默认字体，此处无等宽度替代且老版 Office 没有它，两头不可靠。

| 元素 | 字号 |
|---|---|
| 页标题 | 36-44pt 粗体 |
| 节标题 | 20-24pt 粗体 |
| 正文 | 14-16pt |
| 说明文字 | 10-12pt 弱化 |

### 间距
边距 ≥0.5″；内容块间距 0.3-0.5″；留呼吸感，别填满每一寸。

### 避免（常见错误）
- 别每页同版式——栏、卡片、标注要变着来
- 页标题结尾不加句号
- 同类页的标题位置/字体/字号/对齐要一致（分节页可以不同）
- 图表轴标签与数据标签全 deck 一致（第二轴、高亮系列、深色柱上的标签除外）
- 正文不居中——段落与列表左对齐；只有标题可居中
- 字号对比要够——标题 36pt+ 才压得住 14-16pt 正文
- 别默认蓝色——用贴合主题的颜色
- 间距统一——0.3″ 或 0.5″ 选一个贯穿
- 别只美化一页其余素着——要么全做要么全简
- 别做纯文字页
- 别忘文本框内边距——对齐文本边时设 `margin: 0`
- 图标和文字都要与背景强对比
- **绝不在标题下加强调线**——这是 AI 生成页的标志；用留白或底色代替
- **绝不加装饰色条/强调条纹**——横贯页面的页眉/页脚条、边缘竖条、卡片单侧细条、矩形"单边框"都算。它们读起来像 AI 填充物。想让卡片突出：微弱底色、投影或图标，不是边条
- 别默认米黄底——未指定就用白（`FFFFFF`）或品牌色；避开 `F5F5DC`、`FAF0E6`、`FAEBD7`、`FFF8E1` 这类暖中性默认
- 别让文字溢出形状——缩小字号、拆页或加大容器；**别低于字号表下限**（正文 14pt、说明 10pt）——到下限就去砍字、扩容器或拆页。编辑既有 deck 时匹配它的字号

## QA（强制）

第一版渲染通常有几个真问题——重叠、溢出、错位。找到、修掉、只重渲染改过的页，然后停。

### 内容 QA（必做）
```bash
python scripts/slide_text.py output.pptx
```
查缺内容、错字、顺序错误。用模板时查占位残留：
```bash
python scripts/slide_text.py output.pptx | grep -iE "\bx{3,}\b|lorem|ipsum|\bTODO|\[insert|this.*(page|slide).*layout"
```
grep 有结果就先修再宣布完成。

### 文件 QA（必做）
```bash
python scripts/office/validate.py output.pptx                      # 从零建的
python scripts/office/validate.py output.pptx --original src.pptx  # 模板衍生必传 --original
```
模板自身可能含 XSD 拒绝的部件——不传 `--original` 会报一堆不是你造成的失败，真回归也混在里面。关系/content-type/图表的结构检查不受 `--original` 影响，要单独读。
**通过不等于文件有效**：validate.py 抓不全 PowerPoint 会修复的问题（超限重复的图表元素能通过）；从模板页删掉带动画的形状时，把该页的 `<p:timing>` 元素一起删（动画随之消失），否则 PowerPoint 弹修复。

### 视觉 QA（必做）
转图片逐页看。盯着生成代码看久了容易"看见预期而非渲染结果"，要带着新鲜眼看图（有子代理就派它看）。要抓的用户可见缺陷：
- **文字溢出/在框或页边界被截断——先查这个**，最常见且必然可见（QA 不可信字体以 ~10% 余量为准，不信预览的贴合）
- 元素重叠（文字穿形状、线压字、元素叠放）
- 引用/页脚与上方内容相撞
- 间距过近（<0.3″）或卡片几乎贴上
- 间距不均（一处大片空白另一处拥挤）
- 页边距不足（<0.5″）
- 栏位不对齐
- 低对比文字（浅灰字配米色底）
- 替换文本后模板装饰错位——如标题下划线原为单行设计，新标题折成两行
- 低对比图标（深底深图标无对比圈）
- 文本框太窄导致过度折行
- 同类页标题高度不一、图表标签页页不同——**页与页互相比**，不只看单页自身
- 词或数字跨两行断开——词中断裂、"26"与单位"M"分行
- 占位内容残留

## 转图片

```bash
python scripts/office/soffice.py --headless --convert-to pdf output.pptx
rm -f slide-*.jpg
pdftoppm -jpeg -r 150 output.pdf slide
ls -1 "$PWD"/slide-*.jpg
```
把打印出的绝对路径直接交给看图工具。修复后**四条命令全部重跑**——PDF 必须从改后的 .pptx 重新生成，pdftoppm 才能反映修改。

## 依赖

`pptxgenjs`（npm 预装）· `python-pptx`、`Pillow`、`defusedxml`、`lxml`（pip）· LibreOffice（soffice）· `pdftoppm`（Poppler）

---

## 学习要点（译者注）

1. **坑位表写法值得整套学**：每条=「现象 → 错误后果 → 正确姿势」，坏的很具体（"损坏文件""弹修复""静默忽略"），且区分了三个severity层级（损坏文件 > 静默失效 > 视觉瑕疵）。sn-* 技能里的坑位清单应按此severity分级。
2. **三道 QA 缺一不可**：内容（slide_text）→ 文件（XSD）→ 视觉（转图亲眼看）。"盯着代码看久了看见的是预期"——派独立子代理看图是硬要求。
3. **设计反 AI 味清单**（标题下不加线、无装饰色条、无米黄默认底）与 sn-ppt-* 的设计原则同源，可直接对照合并。
4. **模板编辑的时序纪律**："先结构后内容"和"先删后建"是大多数翻车根源。
