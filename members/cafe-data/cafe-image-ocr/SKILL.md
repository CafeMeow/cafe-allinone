---
name: cafe-image-ocr
description: 图片取数的脚本化通道与视觉兜底。仅当出现以下情形才用本技能：一次要处理多张图、图片是 Word/PPT/PDF/Excel 里的嵌入对象、需要结构化 JSON/DataFrame 供下游消费、需要在无交互环境（子代理/定时任务/流水线）里跑、或需要可复现可审计的固定口径。单张图、用户就在对话里贴图、只要一段主观描述——直接用宿主模型自身读图，不要调本技能。不用于图片编辑、AI 生图。
---
# cafe-image-ocr — 图片取数的脚本通道与视觉兜底

> **它现在不是"图片模态的首选入口"，而是"批量与非交互场景的兜底"。**

## 分流：先判断走哪条通道

| 情形 | 走哪 | 为什么 |
|---|---|---|
| 用户在对话里贴了 1 张图，问"这是什么/读一下这张表" | **宿主模型直接读图**，不调脚本 | 零配置、零延迟、不落盘 |
| 只要一段主观描述（画面内容、风格、构图） | **宿主模型直接读图** | 脚本没有额外价值 |
| 一次要处理多张（目录、批量截图、扫描件逐页） | **本技能 `caption.py`** | 上下文塞不下；脚本可并发 + MD5 缓存去重 |
| 图在文件内部（docx/pptx/pdf/xlsx 的嵌入图） | **本技能 `caption.py`** | 那些是文件内字节流，宿主看不到；必须先落盘成 PNG |
| 要 JSON/DataFrame 给下游程序消费 | **本技能 `caption.py --json`** | 自然语言输出格式每次都不同，程序无法解析 |
| 无交互环境（子代理派单、定时任务、pipeline） | **本技能 `caption.py`** | 没有"用户贴图"这个动作可依赖 |
| 需要同批判定可复现、可审计、可比对 | **本技能 `caption.py`** | 固定模型 + 固定 prompt + 固定压缩参数 |
| 需要压缩大图省 token（>5 MB / >2048px） | **本技能 `caption.py`** | 宿主侧没有这层 |

## 铁律

1. **结构化取数一律走脚本**（可缓存、可复现、可审计）；**主观描述与单图问答走宿主**。同一张图两条通道给出不一致结果时，下游无法追责。
2. **脚本不绑定任何一家厂商**：走 OpenAI 兼容协议，按下表回退；把院内或自建端点填进 `OPENAI_BASE_URL` 即可完全脱离外部服务。
3. **禁止**用 `pytesseract` / `easyocr` 兜底（环境未装），**禁止**用像素推断图表数值。
4. 大批量先小样试 3–5 张，确认 prompt 与输出结构对得上再全量跑。

## 模型与凭据（回退链）

| 项 | 读取顺序（先命中先用） |
|---|---|
| Key | `SN_VISION_API_KEY` → `SN_CHAT_API_KEY` → `SN_API_KEY` → `VISION_API_KEY` → `OPENAI_API_KEY` |
| Base URL | `SN_VISION_BASE_URL` → `SN_CHAT_BASE_URL` → `SN_BASE_URL` → `VISION_BASE_URL` → `OPENAI_BASE_URL` |
| 模型 | `SN_VISION_MODEL` → `SN_CHAT_MODEL` → `VISION_MODEL` → `OPENAI_VISION_MODEL` |

只要 `OPENAI_API_KEY` + `OPENAI_BASE_URL` + `OPENAI_VISION_MODEL` 三项齐全，就能接任意 OpenAI 兼容的多模态端点。

## 两条通道怎么协作（嵌入图的典型路径）

```text
cafe-word / cafe-ppt / cafe-pdf / cafe-excel
        │  抽不到文字的页 / 内嵌图
        ▼
导出 PNG 落盘  →  caption.py --json  →  DataFrame / JSON
        │
        └─ 需要人看一眼判断（这张图像不像扫描件、排版是否错位）→ 宿主模型看图
```

## scripts/caption.py — Image Caption

脚本把图片交给多模态模型，取回文本后由本技能解析成结构化数据。

**前置条件（缺一即跑不起来）**：

1. **必配环境变量**——脚本内置默认值为空，必须显式给 `Base URL` 与 `模型`（Key 视端点而定）。
2. **依赖**——需要 `openai` SDK 与 `Pillow`；当前环境未装时先 `pip install openai pillow`。（后续可改为纯 `requests` 实现以去掉 SDK 依赖。）
3. **只支持 OpenAI 兼容的多模态端点**——不兼容原生 Gemini/Anthropic 私有协议；要接它们请走各自的兼容层或改用宿主读图。


### Usage

```bash
# Basic — get text description
python3 scripts/caption.py /mnt/data/image.png

# Custom prompt — guide what to extract
python3 scripts/caption.py /mnt/data/chart.png --prompt "提取所有数值，Markdown 表格格式"

# JSON output — includes detected type, usage stats, cache info
python3 scripts/caption.py /mnt/data/image.png --json

# Batch — process all images in a directory
python3 scripts/caption.py /mnt/data/images/ --batch --output /mnt/data/captions.json

# Override model (optional)
python3 scripts/caption.py /mnt/data/image.png --model gemini-3.1-flash-lite-preview
```

### Options

| Option | Description |
|--------|------------|
| `--prompt, -p` | Custom prompt (overrides auto-detection) |
| `--model, -m` | 覆盖模型；不传则按上面的环境变量回退链取值 |
| `--json` | Output structured JSON instead of plain text |
| `--batch` | Process all images in a directory |
| `--output, -o` | Output file for batch results |
| `--no-cache` | Skip MD5 cache |

### What it does automatically

- **Type detection**: Detects image type from filename (chart/table/UI/diagram/general) and picks the best prompt
- **Compression**: Images >5MB or >2048px are compressed before sending
- **Caching**: Same image + same prompt → instant cached result, no API cost
- **Error handling**: Retries on failure, returns error message on permanent failure

### JSON output format

```json
{
  "file": "/mnt/data/image.png",
  "type": "chart",
  "description": "这是一张柱状图...",
  "usage": {"prompt_tokens": 1100, "completion_tokens": 400},
  "cached": false
}
```

## Calling from Python

```python
import subprocess, json

CAPTION = "/path/to/skills/cafe-image-ocr/scripts/caption.py"

# Single image
result = subprocess.run(
    ["python3", CAPTION, "/mnt/data/chart.png", "--json",
     "--prompt", "提取图表数据，Markdown 表格输出"],
    capture_output=True, text=True, timeout=60
)
data = json.loads(result.stdout)
description = data["description"]

# Batch
result = subprocess.run(
    ["python3", CAPTION, "/mnt/data/images/", "--batch",
     "--output", "/mnt/data/captions.json"],
    capture_output=True, text=True, timeout=300
)
with open("/mnt/data/captions.json") as f:
    all_captions = json.load(f)
```

## Prompt Strategy

Different image types need different prompts. The script auto-detects, but specifying `--prompt` gives better results.

| Image Type | When | Recommended --prompt |
|-----------|------|---------------------|
| Data chart | 柱状图/折线图/饼图 | `"提取图表标题、坐标轴、每个数据点数值、图例。Markdown 表格输出。"` |
| Table screenshot | 表格截图 | `"提取表格所有内容，Markdown 表格格式，保持行列结构，数值不四舍五入。"` |
| UI screenshot | 界面截图 | `"以前端开发者视角描述：布局、组件、文字、颜色。"` |
| Diagram | 流程图/架构图 | `"描述所有节点、连接关系（A→B）、分支条件。"` |
| General | 照片、其他 | 不传 --prompt，用默认 |

## Parsing Caption Results

Caption 通常返回 Markdown 表格，解析为 DataFrame：

```python
import pandas as pd

def parse_markdown_table(text):
    lines = text.strip().split('\n')
    table_lines = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        if '|' in stripped:
            in_table = True
            table_lines.append(stripped)
        elif in_table:
            break

    data_lines = []
    for l in table_lines:
        cells = [c.strip() for c in l.split('|') if c.strip()]
        if cells and not all(set(c) <= set('-: ') for c in cells):
            data_lines.append(cells)

    if len(data_lines) < 2:
        return None

    header = data_lines[0]
    rows = [r for r in data_lines[1:] if len(r) == len(header)]
    df = pd.DataFrame(rows, columns=header)

    # Auto numeric conversion
    for col in df.columns:
        try:
            cleaned = df[col].str.replace(',', '').str.strip()
            if cleaned.str.endswith('%').any():
                df[col] = pd.to_numeric(cleaned.str.rstrip('%'), errors='coerce')
            else:
                converted = pd.to_numeric(cleaned, errors='coerce')
                if converted.notna().sum() > len(df) * 0.5:
                    df[col] = converted
        except Exception:
            pass
    return df
```

## Visualization

### Chinese Font Setup (MANDATORY)

```python
import matplotlib.pyplot as plt
import matplotlib
import os

font_path = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
if os.path.exists(font_path):
    matplotlib.rcParams['font.family'] = 'WenQuanYi Zen Hei'
matplotlib.rcParams['axes.unicode_minus'] = False
```

### Color Palette

```python
COLORS = ['#4C72B0', '#55A868', '#C44E52', '#8172B2', '#CCB974', '#64B5CD']
```

### Save & Display

```python
plt.savefig('/mnt/data/chart.png', dpi=150, bbox_inches='tight')
plt.show()
print("![图表](sandbox:/mnt/data/chart.png)")
```

## Export to Excel

```python
from openpyxl.styles import Font, PatternFill, Alignment

output_path = "/mnt/data/result.xlsx"
with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
    df.to_excel(writer, index=False, sheet_name='提取数据')
    ws = writer.sheets['提取数据']
    fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = fill
        cell.alignment = Alignment(horizontal='center')
    for i, col in enumerate(df.columns, 1):
        w = max(df[col].astype(str).str.len().max(), len(str(col))) + 2
        ws.column_dimensions[chr(64 + i)].width = min(w * 1.2, 40)

print(f"[下载](sandbox:{output_path})")
```

## Multi-Image Processing

```python
import glob

image_files = sorted(glob.glob("/mnt/data/*.png"))
all_dfs = []

for img in image_files:
    r = subprocess.run(
        ["python3", CAPTION, img, "--json", "--prompt", "提取数据，Markdown 表格"],
        capture_output=True, text=True, timeout=60
    )
    desc = json.loads(r.stdout)["description"]
    df = parse_markdown_table(desc)
    if df is not None:
        all_dfs.append(df)

combined = pd.concat(all_dfs, ignore_index=True) if all_dfs else None
```

Or batch mode:

```bash
python3 scripts/caption.py /mnt/data/images/ --batch --output /mnt/data/captions.json
```

## Common Pitfalls

- **Always caption first** — don't guess image content from filenames
- **Use --prompt for precision** — auto-detect is OK, explicit prompt is better
- **Verify extracted data** — check sums, percentages, row counts after parsing
- **Large tables truncate** — caption in two passes: `"提取前半部分"` + `"提取后半部分"`
- **Chinese font** — must set before any matplotlib call, or output is garbled
- **Timeout** — single image ~10-30s, batch set timeout accordingly

---

## 在大类里的位置：脚本通道，不是首选入口

`cafe-image-ocr` 是 `cafe-data` 内部四个格式成员的**共享脚本通道**——因为那些图对宿主不可见：

| 上游 | 触发场景 | 调用方式 |
|---|---|---|
| `cafe-word` | 文档内嵌图表/截图 | 从 `.docx` 的 `word/media/` 导出后调 `caption.py` |
| `cafe-ppt` | 纯图片幻灯片 | 先转 PDF 再渲染 PNG，然后调 `caption.py` |
| `cafe-pdf` | 扫描页、混合页、嵌入图 | 逐页 150dpi 渲染后调 `caption.py` |
| `cafe-excel` | 表格内嵌图片 | 导出后调 `caption.py` |

调用契约只有一条：`python3 scripts/caption.py <图片路径> --json [--prompt "..."]`，返回 `description` 字段。

分工再强调一次：

- **单张 + 交互 + 主观描述** → 宿主模型直接读图，**不经过本技能**
- **批量 / 嵌入图 / 结构化 / 非交互 / 需可复现** → 本技能

## 边界

- **只读不写**：生成图片、改图、仿风格、拆图层、简历图 → `cafe-image` 大类（`cafe-image-studio` / `cafe-image-base` / `cafe-image-imitate` / `cafe-image-resume` / `cafe-image-to-layers`）。
- **不做 OCR 引擎替换**：环境没有 `pytesseract` / `easyocr`，多模态模型就是唯一识别路径。
- **不做单图闲聊式描述**：那属于宿主读图的活，调脚本只会多花一次额度。
- **不解析非图片格式**：PDF/PPT/Word 的抽文本走各自成员，本技能只处理已落盘的位图。
