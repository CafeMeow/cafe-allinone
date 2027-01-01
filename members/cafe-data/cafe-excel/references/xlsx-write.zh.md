# xlsx（电子表格创建、编辑与分析）中文版

> 原文：`skills/xlsx/SKILL.md`（104 行）+ `scripts/recalc.py` + `scripts/office/`。含完整金融建模规范，是四件套里"输出纪律"最严的一个。

frontmatter 描述：**任何时候电子表格文件是主要输入或输出**都使用。包括：打开/读取/编辑/修复已有 .xlsx、.xlsm、.xltx、.csv、.tsv（加列、算公式、格式化、图表、清洗脏数据）；从零或从其他数据源建新表；表格式互转。用户随口提到表格文件名或路径（"我下载里那个 xlsx"）并要求对其做或产出什么时也要触发。也用于把脏表数据（错行、错位表头）清洗重构为规范表格。**交付物必须是表格文件**。不要触发：主要交付物是 Word、HTML 报告、独立 Python 脚本、数据库管线或 Google Sheets API，即使涉及表格数据。

# XLSX 创建、编辑与分析

| 任务 | 路线 |
|---|---|
| **创建/编辑**（含公式与格式） | `openpyxl`——见坑位表 |
| **批量数据**进出 | `pandas`（`read_excel`、`to_excel`） |
| **快速查看**某表 | `markitdown file.xlsx`——每表输出 `## SheetName`，也支持 .xlsm；无单元格坐标，别基于它计划编辑 |
| **读取模型**（公式**和**值） | `load_workbook` 读两遍——见坑位表 |

> `openpyxl`、`pandas`、`markitdown` 预装；import 失败才 pip install。

## 对每份产出的要求

- 全表用**专业字体**（Arial、Times New Roman），除非用户另有指定。
- **公式零错误**。`recalc.py` 报 `errors_found` 就不许交付，唯一例外见 `not_computed`。你怀疑错误是历史遗留？证明它：用 `data_only=True` 载入**原始文件**看那个单元格。你引入的错误和历史错误的长相一模一样。
- **用公式，绝不硬编码结果**。写 `sheet['B10'] = '=SUM(B2:B9)'`，不是 Python 算好的数。输入变化时表格必须能重算。
- **字面遵循用户规格**。表名、列头、用户写出的公式，一个字都不能改。再优雅的"重新设计"只要算的不是同一个东西就是失败。
- **每条假设和硬编码数字都要在使用者看得见的地方注明**——单元格批注，或表尾相邻单元格。有真实来源就引用（`来源：公司 10-K，FY2024，第 45 页，营收附注，[SEC EDGAR 链接]`）；数字来自用户就直说。
- **你创建给别人填的表**要带简短图例（标注哪些单元格可编辑）和一行展示期望格式的示例数据。**被要求编辑的文件里绝不要加这种示例行**。
- **编辑既有文件：严格匹配其既有惯例**——它们优先于本技能一切准则。先找到设计好的输入单元格（通常用特殊字色/填充/底纹标出），只写那里，已有公式一个都不动。

## 重算（只要文件含公式就强制执行）

openpyxl 写公式是不带缓存值的字符串。不重算的话，所有读缓存值的工具（pandas、`load_workbook(data_only=True)`、大多数预览器）读到的公式单元格都是 `None`。

```bash
python scripts/recalc.py output.xlsx [timeout_seconds]   # 默认 30
```

LibreOffice **在副本上**算公式，只把值写回你的文件，返回 JSON：`status`（`success` | `errors_found`）、`total_formulas`、`total_errors`、`error_summary`（每类错误最多列 100 个单元格，`locations_truncated` 表示还截掉了多少——以 `total_errors` 为准）。照着它指名的修，修完重跑。**返回 JSON 带 `error` 键而非 `status` 意味着什么都没算**——只有这种情形退出码非零；`errors_found` 退出码是 0，**永远别把干净退出当干净表格**。

**绿色重算只证明公式"能算"，不证明"算得对"。** 差一个格的区间、引用错一行，照样输出干净无错的错误数字。先写 2-3 个公式核对取值符合预期，再铺开全表。

**`not_computed`** 列出即使 `success` 时 LibreOffice 也算不了的公式：它没有的函数（`_xlfn.XLOOKUP`、`_xlfn.LET`…）或跨工作簿链接（`='[1]Returns Analysis'!$B$2`）。它们保留原值：openpyxl 保存后无值，直到 Excel 打开。要早点看到数：用 `data_only=True` 读原文件；公式保留。依赖 listed 公式的公式也会报 `#NAME?`：留着并告知用户。被 `IFERROR(B1,0)` 包住的单个公式会拿到 LibreOffice 的兜底值，保留值可能过期：要说明。改过表 XML 后，把改过的每个公式的 `<v>` 删掉：留值的错误会被列出而不上报。

## 选能通过验证的公式

LibreOffice 实现的函数比 Excel 少，算不了的公式在 Excel 打开前无值。

- **优先 2007 时代函数**——`SUMIFS`、`INDEX`、`MATCH`、`IFERROR`、`SUMPRODUCT`，无需前缀。
- **六个 2007 后函数可用但必须加 `_xlfn.` 前缀**（openpyxl 原样写入 XML，Excel 存储时带前缀、UI 隐藏）：`_xlfn.TEXTJOIN`、`_xlfn.CONCAT`、`_xlfn.IFS`、`_xlfn.SWITCH`、`_xlfn.MAXIFS`、`_xlfn.MINIFS`。裸写必得 `#NAME?`。
- **绝不用 `XLOOKUP`、`XMATCH`、`SORT`、`FILTER`、`UNIQUE`、`SEQUENCE`**——沙盒里的 LibreOffice 算不了；能算的也只填结果区左上角一格（openpyxl 写的文件没有溢出元数据）。查找用 `INDEX`/`MATCH`；排序、筛选、去重在 Python 里做完再写单元格。
- 缺 `)` 报 `unbalanced brackets`；参数不足（`=ROUND(A1)`）不报——LibreOffice 返回值，Excel 可能弹修复。

## openpyxl 坑位表

- **读模型要载两遍**：`data_only=True` 只有缓存值没公式；默认只有公式串没值。一遍给不了两者。
- **`data_only=True` 载入后保存是破坏性的**：公式全没了，保存会把每个公式替换为字面量——永久。
- **对 openpyxl 刚写的文件用 `data_only=True` 处处返回 `None`**——先跑 `recalc.py`。（结果为空串 `""` 的公式读回来也是 `None`。）
- **合并单元格只写左上角锚点**：范围内其他格是 `MergedCell`，`.value` 只读。
- **`.xlsm` 不传 `keep_vba=True` 就丢宏**。
- **表名带空格时跨表引用必须加引号**：`='Assumptions Inputs'!$B$5`。不加引号得 `#VALUE!`。
- **保存上传的文件会丢文本框、形状和切片器**：先在 `xl/drawings/` 里搜 `<xdr:sp `（带空格），并查 `xl/slicers/`；发现就告知用户或直接改表 XML。
- **坏表格救不了**：数字格式里未闭合引号（`'0.00 "USD'`）、以 `=` 开头的定义名称、重复或空表头，都原样保存，Excel 可能弹修复。
- **局部加粗/斜体被拍平**，除非 `load_workbook(rich_text=True)`；此时 `.value` 是 `CellRichText` 不是 str。
- **每个新公式都要自己设 `number_format`**（日期、百分比、货币）：没人替你推断，日期会显示成 `45337`，30% 显示成 `0.3`。
- **每个新图表都要设**：`chart.roundedCorners = False`；图例（`chart.legend`）和每个标题（`chart.title`、`chart.x_axis.title`…）设 `.overlay = False`；有坐标轴（饼图/环形图除外）设 `chart.x_axis.delete = False`、`chart.y_axis.delete = False`——否则 Excel 可能标题压图、圆角外框或不画坐标轴。
- **用 `DateAxis` 要设 `chart.y_axis.crossAx = 500`**，否则 Excel 可能弹修复。

## 金融建模规范

除非用户另有要求或既有文件另有惯例。

**颜色**：蓝色字（0,0,255）= 硬编码输入与情景开关 · 黑色 = 公式 · 绿色（0,128,0）= 链到本工作簿其他表 · 红色（255,0,0）= 链到其他文件 · 黄色填充（255,255,0）= 关键假设与待用户填写的格子。

**数字**：货币 `$#,##0`，单位写进表头（`Revenue ($mm)`）· 零显示为 `-`，百分比同（`$#,##0;($#,##0);-`）· 负数带括号 · 百分比 `0.0%`，**存小数**（0.15 显示 15.0%；存 15 会显示 1500.0%）· 估值倍数 `0.0x` · 年份存文本（"2024"，绝不 2,024）。

**结构**：每条假设放独立带标签的单元格，公式引用它（`=B5*(1+$B$6)`，绝不 `=B5*1.05`）· 各预测期公式保持完全一致——行中间被单独改过的格子是最常见的静默错误 · 为可能为零的分母设防。

## 依赖

`openpyxl`、`pandas`、`markitdown`（pip，预装）· LibreOffice（soffice，经 `scripts/office/soffice.py` 自动配置）

---

## 学习要点（译者注）

1. **"要求 → 重算 → 选公式 → 坑位 → 金融规范"五段结构**，前两段是纪律（不许带错交付、不许硬编码结果），中间是兼容性知识（LibreOffice 函数子集），最后是行业惯例。任何"出表类"技能都可以照这个骨架长。
2. **"绿色重算≠正确" + "先写 2-3 个公式验证再铺开"**：把验证从"跑通"提升到"对"，这是与 sn-da-excel-workflow 最值得互补的一条。
3. **字面遵循用户规格**（"再优雅的重新设计也算失败"）应写进 sn-da-* 系列的自检清单。
