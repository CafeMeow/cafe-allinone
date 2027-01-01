---
name: cafe-excel
description: Excel 表格的读取、分析与写入（.xlsx/.xls/.xlsm/.csv/.tsv）。读：多 Sheet 读取、数据清洗、统计、筛选、透视、可视化。写：建表、加列、算公式、重算校验、格式化、图表、脏表重构、按金融建模惯例出表。当用户上传或指定表格文件并要求分析、清洗、统计、可视化、导出 Excel/CSV，或要新建/修改表格时主动使用。不用于纯文本处理、单张图片取数（用 cafe-image-ocr）、≥10 万行的流式读取（用 cafe-large-file）、单个公式问答。
---
# cafe-excel — Excel 表格读取、分析与写入

> **速览（Quick Reference）**
> - **输入**：.xlsx/.xls/.csv 文件路径 + 分析/清洗/统计诉求
> - **输出**：清洗与统计结果、图表、带格式 Excel/CSV 及文件下载路径
> - **不适用**：纯文本处理、单张图片理解（用 cafe-image-ocr）、单公式问答、≥10 万行的流式读取（用 cafe-large-file）
> - **模型 API 依赖**：主流程纯本地 pandas/openpyxl，不调 Cafe API；仅当表格内嵌图片需理解并委派 cafe-image-ocr 时才间接用到视觉 API
> - **写产出**：见下方「写入纪律」，完整坑位表在 `references/xlsx-write.zh.md`

## 写入纪律（只要交出表格文件就必须遵守）

1. **用公式，不硬编码结果**——写 `=SUM(B2:B9)`，不写 Python 算好的数。输入变化时必须能重算。
2. **含公式就必须重算**——openpyxl 写的公式是不带值的字符串，不重算则所有读缓存值的工具（pandas、`data_only=True`）读到的都是 `None`。
3. **重算通过 ≠ 算得对**——先写 2–3 个公式核对取值，再铺开全表；绿色成功只证明"能算"。
4. **字面遵循用户规格**——表名、列头、用户写的公式一个字都不能改，再优雅的重新设计也算失败。
5. **每个新公式自己设 `number_format`**（日期、百分比、货币），否则日期显示成 `45337`、30% 显示成 `0.3`。
6. **读模型要载两遍**——`data_only=True` 只有值没公式，默认只有公式串没值；`data_only=True` 载入后保存会把公式永久替换成字面量。
7. **编辑既有文件严格匹配其既有惯例**——先找设计好的输入单元格（特殊字色/填充标出），只写那里，已有公式一个都不动。

金融建模配色（蓝=硬编码输入、黑=公式、绿=链本簿其他表、红=链外部文件、黄填充=关键假设）与全部 openpyxl 坑位（合并单元格只写锚点、`.xlsm` 要 `keep_vba=True`、表名带空格需引号、保存会丢文本框与切片器、图表必设 `overlay=False`）见 `references/xlsx-write.zh.md`。


End-to-end workflow for structured Excel analysis. Each step maps to a
capability sub-skill that can be loaded for detailed patterns.

## Workflow

### Step 1 — 先探针，不要手写数行逻辑

**这一步不要自己写 openpyxl 循环**，直接调共享脚本：

```bash
python scripts/probe.py <file> --json
```

返回 `total_rows` / `strategy` / `reason`，`strategy` 四档与 Step 2 的门槛表一一对应。

> 曾经这段探针在 excel 与 large-file 两个技能里各抄一份、措辞还不一致；现在只有 `scripts/probe.py` 一处。禁止复制它的实现，缺能力就改脚本。

→ capability: `read/multi-sheet-reading`

### Step 2 — 大文件门控（按 probe 给的 strategy 走，不要自己再判）

| strategy | total_rows | 做什么 |
|-----------|----------|------------|
| `direct` | < 10k | `df = pd.read_excel(file_path, sheet_name=target_sheet)` |
| `parquet` | 10k – 100k | `pd.read_excel()` 一次 → `df.to_parquet()` → 之后全读 Parquet |
| `stream` | ≥ 100k | **停手，转 `cafe-large-file`**：读它的 SKILL.md，用 openpyxl `read_only` + 50k 分块流式。此时**禁止** `pd.read_excel()` 全量读 |
| `split` | > 1,048,576 | 超 Excel 单表上限，必须拆表或改 CSV |

**For 10k – 100k rows (only):**
```python
import pandas as pd
parquet_path = "/tmp/_auto_parquet.parquet"
df = pd.read_excel(file_path, sheet_name=target_sheet)
df.to_parquet(parquet_path, engine="pyarrow")
del df; gc.collect()
df = pd.read_parquet(parquet_path)
```

→ capability: `read/large-excel-reading`

### Step 3 — Inspect schema & data types

Preview target sheet structure. **For large files (>= 10k rows), only read
a small sample — never full load just to inspect.**

```python
# For any file size — read only first N rows for inspection
df_head = pd.read_excel(file_path, sheet_name=target_sheet, nrows=20)
print(f"Columns: {df_head.columns.tolist()}")
print(f"Dtypes:\n{df_head.dtypes}")
print(df_head.head(10))
```

→ capability: `read/range-reading`

### Step 4 — Data cleaning

Handle missing values, normalize text, clean invalid characters.

```python
# Missing values
null_count = df[col].isna().sum()

# Text cleaning: keep only Chinese characters
import re
def clean_text(val):
    if pd.isna(val): return val
    return "".join(re.findall(r"[\u4e00-\u9fff]", str(val))) or ""

df[col] = df[col].apply(clean_text)
```

⚠️ **Large file rule**: When `total_rows >= 100k`, do NOT use `df.apply(lambda...)`.
Use vectorized operations or `np.where()` instead. See `cafe-large-file` skill
for the vectorized cheat sheet.

→ capabilities:
  - `clean/missing-value-handling`
  - `clean/invalid-data-cleaning`
  - `clean/text-normalization`

### Step 5 — Filter & extract

Apply condition or category filters, aggregate results.

```python
# Condition filter
mask = df[col].astype(str).str.strip() == target_value
filtered = df[mask]

# Category extraction (for headerless layouts)
df_raw = pd.read_excel(file_path, sheet_name=sheet, header=None)
# Walk rows to find category markers, collect items until next marker
```

→ capabilities:
  - `filter/condition-filtering`
  - `filter/category-filtering`
  - `filter/threshold-filtering`

### Step 6 — Export results

**不要自己拼 `ExcelWriter` + 样式**，调共享脚本：

```bash
python scripts/export.py --in result.parquet --out result.xlsx --style professional
```

`--style` 三档：`plain`（只写数据）、`professional`（表头样式＋自动列宽＋冻结＋筛选）、`financial`（再加金额/百分比数字格式与负数括号）。

→ capabilities:
  - `export/single-sheet-export`
  - `export/formatted-export`

## Key rules

- **先探针再读**：`scripts/probe.py` 给出 `strategy`，按它走，不要自己数行、不要自己判阈值。
- **`strategy=stream`（≥10 万行）→ 转 `cafe-large-file`**，禁止 `pd.read_excel()` 全量读。
- **列名可能带空格**（如 `'是否通 过'`）——用精确字符串索引。
- **无表头表**用 `header=None` 加位置索引。
- **大文件禁止**：`pd.read_excel()` 全量读、`df.apply(lambda...)`、`df.iterrows()`、打印全部唯一值或整个 DataFrame。
- **禁止复制样板**：字体块用 `scripts/viz.py`，导出用 `scripts/export.py`，探针用 `scripts/probe.py`。要改行为就改脚本，不要在 md 里另抄一份。

## 共享脚本（全类唯一实现）

| 脚本 | 用法 | 退出码 |
|---|---|---|
| `scripts/probe.py` | `python scripts/probe.py <文件> --json` | 0 正常 / 2 格式不支持 / 3 打不开 / 4 空文件 |
| `scripts/viz.py` | `python scripts/viz.py --selftest [--plot x.png]`；库调用 `setup_cjk()` / `style_axes()` / `save_fig()` | 0 正常 / 5 无中文字体 / 6 matplotlib 不可用 |
| `scripts/export.py` | `python scripts/export.py --in <csv/parquet> --out <xlsx> [--style plain\|professional\|financial] [--freeze B2]` | 0 正常 / 2 输入格式不支持 / 3 读取失败 / 4 数据为空 / 5 写出失败 |

## CJK Font Setup (mandatory for charts)

**不要复制字体块**，用 `scripts/viz.py`：

```python
import sys; sys.path.insert(0, "<本技能目录>/scripts")
from viz import setup_cjk, style_axes, save_fig

setup_cjk()                       # 自动按 Windows/macOS/Linux 顺序找字体，找不到直接报错
fig, ax = plt.subplots(figsize=(8, 4.5))
style_axes(ax)                    # 浅网格 + 去上右边框
save_fig(fig, "chart.png")        # 200 dpi、去白边
```

字体查找顺序：`CAFE_CJK_FONT` 环境变量 → Windows（微软雅黑/黑体/宋体）→ macOS（苹方）→ Linux（文泉驿/Noto）→ 已注册中文字体。**禁止** `fc-list`、`find`、`subprocess` 搜字体，**禁止** `pip install` 字体包；找不到就让脚本以退出码 5 报错，由上游决定是否降级成英文标签。

## How to load sub-skills

Each workflow step references one or more capability sub-skills. When you
need the detailed code pattern for a step, load the sub-skill on demand:

```
read_file(path="<base_path>/<action>/<sub-skill-name>/SKILL.md")
```

**Rules:**
- Only load the sub-skill(s) needed for your current step.
- Do NOT load all sub-skills at once — it wastes context.
- The top-level workflow (this file) is your guide; sub-skills provide
  detailed implementation patterns.
- 8 个动作组按流水线顺序排列：read → clean → filter → statistics → analyze → visualize → format → export。

## Available capability sub-skills（8 组动作，44 叶）

Base path: `<skills_root>/cafe-excel/capability/<action>/<sub-skill>/SKILL.md`

### ① read — 读取与探针（7）

| Sub-skill | 功能 |
|---|---|
| single-sheet-reading | 读取单个工作表，支持合并单元格处理、交叉分析及多维度可视化 |
| multi-sheet-reading | 读取多工作表，动态评估数据量启用Parquet优化，支持正则清洗、分类汇总与线性拟合 |
| range-reading | 特定区域数据提取，根据数据量动态选择处理策略 |
| large-excel-reading | 大型Excel文件处理，支持Parquet转换提速，生成带条件高亮的格式化报告 |
| multi-file-reading | 多文件读取与统计，支持大文件Parquet转换与可视化报告 |
| specific-sheet-reading | 跨Sheet特定字段统计、数据清洗与交叉分析，生成带下载链接的汇总报告 |
| structured-header-reading | 动态识别目标列进行统计，正则清洗文本字段提取中文字符 |

### ② clean — 清洗与规整（6）

| Sub-skill | 功能 |
|---|---|
| missing-value-handling | 多Sheet智能清洗、跨表核对与可视化分析 |
| duplicate-removal | 多Sheet去重统计，生成摘要与明细报表 |
| invalid-data-cleaning | 正则清洗指定文本列（如保留中文字符），大文件自动Parquet加速 |
| text-normalization | 文本标准化清洗（去除异常前缀、提取纯中文字符等） |
| numeric-format-normalization | 数值格式标准化，支持关键指标合计核对与结果文件导出 |
| outlier-detection | IQR异常值检测，结合偏度/峰度分析数据分布，适用于非正态数据预处理 |

### ③ filter — 筛选与提取（4）

| Sub-skill | 功能 |
|---|---|
| condition-filtering | 根据数据规模动态选择处理策略进行条件筛选 |
| category-filtering | 自定义分类统计、交叉分析，支持文本长度/术语密度/正则匹配等综合评分与分级 |
| range-filtering | 根据多维数值条件筛选并导出，支持大规模数据自动性能优化 |
| threshold-filtering | 数值列清洗、条件过滤，使用openpyxl对符合条件的单元格进行样式标记 |

### ④ statistics — 统计计算（4）

| Sub-skill | 功能 |
|---|---|
| basic-statistics | 基础统计，支持按条件筛选计算均值，指定行区间提取数据去重求和 |
| category-statistics | 各类别数量与占比统计，生成柱状图/饼图等组合可视化报告 |
| grouped-statistics | 多Sheet数据合并与前向填充，分组统计 |
| percentage-calculation | 逐行扫描或列匹配提取关键指标并计算占比/均值，输出结构化报告及图表 |

### ⑤ analyze — 分析与建模（6）

| Sub-skill | 功能 |
|---|---|
| comparison-analysis | 两类分类数据对比分析，统计数量差异与比例关系并生成可视化 |
| group-by-analysis | 多Sheet数据清洗及分组聚合分析，生成带样式标记的统计表与图表 |
| kpi-metric-analysis | 提取关键指标进行单位一致性验证与排序分析 |
| pivot-table-analysis | 交叉表与热力图进行多维度占比分析，适用于奖项分布/绩效评估/市场占有率 |
| time-series-analysis | 时间序列趋势分析、百分比清洗、绩效分级建模与预测，生成高分辨率可视化报告 |
| trend-analysis | 多维度分级评估与趋势预测，差异化增长率计算，适用于绩效评估/目标设定 |

### ⑥ visualize — 可视化（6）

> 出图一律先 `from viz import setup_cjk, style_axes, save_fig`，不要抄字体块。

| Sub-skill | 功能 |
|---|---|
| bar-chart-visualization | 处理合并单元格，交叉分组统计，生成支持中英文字体的美化柱状图 |
| histogram-visualization | 数值型分布分析与异常值检测，支持正则提取误差项，生成箱线图与直方图 |
| line-chart-visualization | 特征清洗与聚类分析，生成趋势对比/分布特征/参数敏感性多维度图表 |
| pie-chart-visualization | 分类汇总统计，自动识别关键字段生成包含占比/数值的美化饼图 |
| scatter-plot-visualization | 多维度统计分析与散点图可视化 |
| stacked-chart-visualization | 百分比字符串数据处理，补全缺失维度，生成堆叠柱状图展示构成变化趋势 |

### ⑦ format — 格式与着色（7）

> 由原 `excel-cell-coloring`（5）+ `excel-conditional-formatting`（1）+ `excel-table-styling`（1）合并而来：都是"给单元格上样式"，按效果分组。

| Sub-skill | 功能 |
|---|---|
| category-coloring | 提取目标指标计算最大值，对特定行进行高亮标注 |
| duplicate-value-coloring | 对比多表中的特定系数并对异常值进行颜色标记 |
| outlier-coloring | 识别超限数值与错误单元格并进行高亮标注 |
| threshold-cell-coloring | 计算时间序列平均值，使用openpyxl输出带条件格式（如低于均值标绿）的报告 |
| top-value-coloring | 根据数据规模动态选择策略，多表合并、统计筛选，关键指标自动化样式高亮 |
| data-bar-formatting | 从带单位字符串列提取数值并清洗，生成直方图/饼图/条形图/累积分布图 |
| table-theme-styling | 大文件Parquet加速读取，条件筛选/分类汇总与结果导出 |

### ⑧ export — 导出与报表（4）

> 交付前先看 `scripts/export.py`：多数场景直接调脚本即可，不必读能力叶。

| Sub-skill | 功能 |
|---|---|
| single-sheet-export | 多Sheet数据探查与条件过滤导出，重命名字段后生成带下载链接的Excel |
| formatted-export | 条件筛选记录并以整行标红格式导出Excel |
| chart-embedded-export | 分类分布清洗与统计，生成多维度交叉分析与高分辨率嵌入式图表报告 |
| report-generation-export | 从Excel提取多类型数据，生成包含可视化图表与下载链接的综合分析报告 |
