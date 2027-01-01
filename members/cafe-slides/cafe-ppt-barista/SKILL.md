---
name: cafe-ppt-barista
description: >-
  Cafe-PPT-Barista (PPT 工作台) — All-in-one PowerPoint presentation skill & workbench for AI agents.
  Use when the user asks to create, generate, design, edit, preview, or fix a PPT, PPTX, PowerPoint,
  slide deck, slides, or presentation (生成PPT / 做PPT / 幻灯片 / 演示文稿 / 动态HTML演示 / 炫彩deck /
  演讲大纲 / PPT美化排版 / 打开PPT工作台 / 可视化改PPT / PPT体检修复 / 改PPT / 原位精修 / 替换PPT图片 /
  套模板 / 套院标模板 / 用红线母版 / 建筑方案汇报 / 投标稿 / 政府报审稿 / 内部专业评审 / native PPTX master template /
  editable PPT editing). Full pipeline: parse materials & web research -> storyline outline -> four slide
  flavors (Latte static HTML + native PPTX export, Mocha animated single-file HTML deck, Pour-over full-slide
  AI image PPTX, or Americano native master PPTX via python-pptx), plus direct native PPTX in-place editing
  (PPT Editor) and generic PPTX lint/audit -> built-in Web Workbench for HTML decks -> Doctor.
metadata:
  version: "1.1.0"
  category: presentation
  tags: [ppt, pptx, powerpoint, slides, presentation, slide-deck, ai-ppt, html-slides]
---

# Cafe-PPT-Barista · PPT 工作台

> 像咖啡师做一杯好咖啡一样做 PPT：**研磨（Entry 解析材料）→ 萃取（Story 浓缩大纲）→ 拉花（四选一咖啡口味出口：拿铁 / 摩卡 / 手冲 / 美式）→ 出餐（交付 PPTX / HTML）→ 续杯（Web 工作台可视化微调或原生 PPTX 原位精修）**。

本 Skill 是一个**自包含的 9 合 1 工作台**。所有子能力、脚本、样式参考库、原生母版和网页编辑器运行时都已打包在 `modules/` 下，不依赖外部同名 Skill。

## 0. 最高优先级路径与调用铁律（先读这段再动手）

1. **包根绝对路径**：把当前主 `SKILL.md` 所在的绝对目录记为 `PKG_ROOT`（必须先用宿主路径信息或 `pwd`/文件工具确认为绝对路径，禁止照抄 `<PKG_ROOT>` 占位符，禁止用相对路径猜测）。
   - `MODULES_DIR = <PKG_ROOT>/modules`
   - `PPT_TOOLS_DIR = <PKG_ROOT>/modules/tools`
   - **Skill 包目录只读**：所有任务产物只能写入工作区下的 `$DECK_DIR`，绝不写进 `<PKG_ROOT>` 内（也不要把 `.env` 密钥放进 Skill 目录）。
2. **模块跳转方式（极其重要）**：
   下文提到的 `cafe-ppt-entry` / `cafe-ppt-story` / `cafe-ppt-standard` / `cafe-ppt-dazzle` / `cafe-ppt-creative` / `cafe-ppt-native` / `cafe-ppt-tools` / `cafe-ppt-doctor` / `cafe-ppt-workbench` **只是本包内部的模块代号（对应 `modules/` 下子目录），不再是外部注册的独立 Skill**。
   - 进入某模块 = **用宿主的 Read / 读文件工具，完整读取下表中对应的 `modules/<目录>/SKILL.md` 并严格遵循其指令继续执行**（模块文件顶部都带有「内部模块运行契约」，内含工具映射与外部依赖降级规则，必须先读它）。
   - **严禁**调用宿主的 `Skill` 工具或斜杠命令去触发 `cafe-ppt-*`。
3. **通用宿主能力适配**（无论 Claude Code、WorkBuddy、Codex、Hermes、OpenClaw 或 Box-Agent）：
   - 脚本运行用宿主终端工具（无 `python3` 时用 `python`）；文本/视觉推理用宿主模型自身能力。
   - 网页搜索、搜图、生图**优先用宿主原生工具**；宿主没有或实际调用失败时，才回退到 `modules/tools` 内置脚本（策略详见 `modules/tools/references/capability-policy.md`）。
   - 子代理委派（`sub_agent` 等）在宿主不支持时，由主 Agent 按角色顺序串行执行，不放宽任何自检标准。

### 模块地图

| 内部代号 | 咖啡工序 | 模块指令入口（绝对路径 = `<PKG_ROOT>` + 相对路径） | 职责 |
|---|---|---|---|
| `cafe-ppt-entry` | 研磨 | `modules/entry/SKILL.md` | 统一入口、档位选择、建唯一 `DECK_DIR`、解析附件、外部证据搜索 |
| `cafe-ppt-story` | 萃取 | `modules/story/SKILL.md` | 生成唯一叙事大纲 `outline.md`（生成流水线强制中间环节） |
| `cafe-ppt-standard` | 拿铁 Latte | `modules/standard/SKILL.md` | 1600×900 逐页 HTML + PNG 渲染 + 讲稿 + `present.html` + 自有 exporter 导出 PPTX |
| `cafe-ppt-dazzle` | 摩卡 Mocha | `modules/dazzle/SKILL.md` | 1280×720 单文件动态 `deck.html`（动效背景、过渡、3D/Shader 可选） |
| `cafe-ppt-creative` | 手冲 Pour-over | `modules/creative/SKILL.md` | 每页一张 16:9 AI 整图 PNG + 打包 PPTX |
| `cafe-ppt-native` | 美式 Americano / 精修 | `modules/native-template/SKILL.md` | 原生母版红线 PPTX 生成（python-pptx）+ 外来二进制 PPTX 原位精修、换图与 `--generic` 体检整形 |
| `cafe-ppt-tools` | 后厨工具 | `modules/tools/SKILL.md` | 网页搜索 / 图片搜索下载 / 生图的备用脚本（OpenAI 兼容接口、Serper 兼容搜索） |
| `cafe-ppt-doctor` | 设备检修 | `modules/doctor/SKILL.md` | 环境依赖、Chromium、导出器、API 配置一键体检 |
| `cafe-ppt-workbench` | 出餐吧台 | `modules/workbench/SKILL.md` | 网页版可视化编辑器（`/editor`，编辑 HTML deck）与生成进度台（`/progress`） |

---

## 1. 意图路由（先判断走哪条路，不要所有请求都从零生成）

| 用户请求类型 | 正确路由 |
|---|---|
| **从零生成** PPT / PPTX / 幻灯片 / 演示文稿 / 动态 HTML deck | 走下方「§2 主生成流水线」（Entry → Story → 四选一咖啡口味出口） |
| **指定原生母版 / 院标模板 / 红线母版 / 建筑方案汇报 / 投标稿 / 政府报审 / 内部专业评审**，或点名「美式 Americano / `native_template`」 | 走主生成流水线（Entry → Story），`choices.output = "native_template"`（美式出口，`modules/native-template/SKILL.md` 模式 A） |
| **修改已生成的 HTML deck**（改某页文字/配色/版式、按新大纲局部重做） | 先读 `modules/entry/SKILL.md` 的「恢复规则」复用原 `DECK_DIR` 和 `task_pack.json`；改大纲走 `modules/story/SKILL.md`；改 HTML 页面读 `modules/standard/references/editing-contract.md`（或对应出口恢复规则） |
| **原位精修 / 换图 / 改字外部二进制 `.pptx` 文件**（用户拿来一个现成 PPTX 让改几页字、换张图、批量改年份） | **直接读 `modules/native-template/SKILL.md` 走模式 B（PPT Editor）**，跳过 Story，用 `edit_inplace.py` 只另存 `<原名>_revised.pptx`（绝不覆盖原文件），修完用 `render.py` 看图 + `lint.py --generic` 复检；**不要**强行从零重画一套 |
| **体检已有 `.pptx` 文件内容**（查图片拉伸、文字溢出、AI 套话、页码） | 读 `modules/native-template/SKILL.md` 走模式 C（`lint.py --generic`），先出体检报告再经用户确认修哪些项 |
| **打开编辑器 / 在线改稿 / 可视化预览已有 HTML deck**（“打开 PPT 工作台”“我要自己在网页里改两页”） | 直接读 `modules/workbench/SKILL.md` 并执行 `open_workbench.py`，把返回的 `editor_url` 给用户；**不要重跑生成**。注意：网页 Workbench 只编辑 HTML deck，不编辑二进制 `.pptx`（二进制改稿走上面模式 B） |
| **PPT 环境体检 / 环境诊断 / 报错排查**（渲染失败、缺 Chromium、PPTX 导不出、生图搜图报未配置） | 直接读 `modules/doctor/SKILL.md` 并运行 `modules/doctor/ppt_doctor/check_environment.py` |

---

## 2. 主生成流水线（五步法）

### Step 1 — 研磨：Entry（材料与任务初始化）
读取并遵循 `modules/entry/SKILL.md`。核心要点：
1. **三个独立选择**（用户已指定的直接采用，未指定的给推荐并展示，除输出格式完全无法判断外不增加阻塞问答）：
   - **执行深度 `execution_depth`**：`draft`（直接出方向稿，不联网研究）/ `standard`（默认，Story 前做定向联网核查）/ `deep`（深度研究后出正式大纲，需用户确认大纲）。`deep` 外部研究 Skill 查找顺序：优先 `cafe-deep-research`（兼容显示名 `Cafe-Deep-Research`）→ 未安装则自动降级为当前 Agent 多轮深度联网检索并写 `research/report.md`。
   - **输出格式 `output`**（括号内为咖啡口味名，用户也可直接说口味名）：
     - `static_html` → **拿铁 Latte** / Standard 出口（默认，`static_postprocess: ["pptx"]` 同时交付 `present.html` 和 PPTX；只有用户明确说“只要 HTML / 不要 PPTX”才写 `[]`）
     - `dynamic_html` → **摩卡 Mocha** / Dazzle 出口（单文件动态 HTML，不导 PPTX）
     - `creative` → **手冲 Pour-over** / Creative 出口（每页整图 PNG + PPTX）
     - `native_template`（兼容别名 `americano`）→ **美式 Americano** / 原生母版出口（原生可编辑红线母版 `.pptx`，`static_postprocess: []`，**不生成也不要求 `present.html`**）
   - **设计丰富度 `design_richness`**：`restrained`（政企/学术/法务克制风）/ `rich`（默认）/ `high_creative`（发布会/品牌强视觉）。
2. **唯一目录规则**：严格按 Entry 规则执行 `pwd -P` 取 `workspace_root`，目录建在 `<workspace_root>/ppt_decks/<topic>_<YYYYMMDD_HHMMSS>`，绝对路径记为 `DECK_DIR` 并写入 `task_pack.json`，全链路逐字复用，绝不另起目录。
3. **附件解析与理解**：运行 `modules/entry/scripts/parse_user_docs.py` 解析 PDF/DOCX/MD/TXT 等，用宿主视觉能力理解图片并缓存说明，写 `document_digest` 到 `info_pack.json`。
4. **非阻塞启动进度工作台**：调用 `modules/workbench/scripts/open_workbench.py --deck-dir "$DECK_DIR"` 拿 `generation_url`（`/progress`）发给用户；启动失败只说明原因，**绝不阻塞后续生成**。
5. **外部证据补充**：Standard 做定向普通搜索写 `<DECK_DIR>/research/report.md`；Deep 做完整研究；用户禁网或搜索不可用则如实标注并继续。

### Step 2 — 萃取：Story（强制大纲）
读取并遵循 `modules/story/SKILL.md`：
- 生成唯一 `<DECK_DIR>/outline.md`（含“整体思路”和连续的 `## 第 N 页`），做证据/逻辑/演示三轮自审。
- **严禁**跳过 Story 让出口直接拿原始 query 即兴写大纲；**严禁**出口改写大纲核心结论或页序。
- Draft 默认直接继续；Standard / Deep **必须先把 `outline.md` 弹出展示给用户**（用宿主的文件展示/预览能力，如 present_files、预览面板；宿主无展示能力时给出绝对路径并明确提示用户打开），同时给出一行叙事摘要与 `outline.md` 路径，按 Entry 规则等待确认或修改（若用户已说“一口气直接做完不用问我”则尊重用户意愿直接继续，并告知大纲路径）。确认前重新读磁盘上的最新 `outline.md`。

### Step 3 — 拉花：四选一咖啡口味出口

| 咖啡口味 | 触发条件 (`choices.output`) | 模块入口 | 交付物（全在 `$DECK_DIR`） | 适合场景 | 关键依赖 |
|---|---|---|---|---|---|
| **拿铁 Latte · Standard**（默认首选） | `static_html` | `modules/standard/SKILL.md` | `slides/slide_NN.html`、`renders/slide_NN.png`、`speech.md` 讲稿、`present.html`（必交）、`<DECK_ID>.pptx`（默认必交） | 工作汇报、政企评审、学术答辩、商业方案；需要可投影也可导出 PPTX 的正式场合 | Python Playwright + Chromium；导 PPTX 需 Node + `export_pptx` 已 `npm install` |
| **摩卡 Mocha · Dazzle** | `dynamic_html` | `modules/dazzle/SKILL.md` | `plan.md`、单文件 `deck.html`、`shots/` 逐页截图与 `contact_sheet.png` | 发布会、品牌路演、科技分享、需要强烈动效与交互的现场演示 | Python Playwright + Chromium（截图自检） |
| **手冲 Pour-over · Creative** | `creative` | `modules/creative/SKILL.md` | `style_spec.md`、`pages/page_NNN.png`（每页 16:9 整图）、`<deck_id>.pptx` | 视觉大片感提案、海报风叙事、对可编辑文字要求不高的强氛围演示 | 可用生图工具（宿主原生或内置 `image_generate.py`）+ `python-pptx` |
| **美式 Americano · Native** | `native_template`（别名 `americano`） | `modules/native-template/SKILL.md` | 原生母版 `<deck_id>.pptx` + `.manifest.json` + `.lint.json` + `preview/`（PNG 预览） | 建筑方案汇报、投标稿、政府报审稿、内部专业评审；套院标模板/红线母版、严格继承 PPT 母版、汇报不要 AI 味且要求文字原生可改 | Python `python-pptx` + `Pillow`；Windows 预览走 PowerPoint/WPS COM 直出 PNG（非 Windows 用 LibreOffice + PyMuPDF），无需 Node/Chromium |

**出口共同纪律**：
- 所有出口都必须**先渲染看图自检**（Standard/Dazzle 用 Playwright 渲染 PNG，Native 用 `render.py` 渲染 PNG + `contact_sheet.png`），逐页修掉溢出、遮挡、拉伸、豆腐块字后才能交付；宿主不支持子代理时主 Agent 串行扮演各角色即可。
- **绝不伪造产物，且技术路线严格隔离**：Standard 的 PPTX **只能**由它自带的 `modules/standard/scripts/export_pptx/html_to_pptx.mjs` 导出，禁止用 python-pptx 或手写脚本冒充（**这条禁令只针对 Standard 出口**；美式 Native 出口本身就是用 `python-pptx` 直接读写原生 `.pptx`，属于正路）。Standard 导出失败时保留 HTML/PNG/讲稿，状态记 `partial` 并如实报告原因。Creative 缺页绝不塞空白图冒充。Native 出口的母版七档字号与 `#C00000` 红线纪律只在本模块内部生效，不污染其他出口的风格库。

### Step 4 — 出餐：验收与交付汇报
- 对照所选出口检查磁盘上的真实文件是否存在、非空，核对 `task_pack.json` 的 `state.artifacts` 已登记真实绝对路径。
- 给用户简洁清晰的交付摘要：主题、页数、出口风格、**所有核心交付物的绝对路径**（`present.html` / `deck.html` / `.pptx` / 截图或 `preview` 目录）、未修复或降级项（如有，如实说）。
- 提供下一步选项：改大纲局部重做、打开网页工作台自行微调（仅 HTML deck）、原生 PPTX 原位精修（模式 B）或导出/重试 PPTX。

### Step 5 — 续杯：Web Workbench 可视化微调 / 原生 PPTX 原位精修
当用户想自己在网页里改字、调布局、看效果（**仅针对 HTML deck**，网页 Workbench 不能编辑原生二进制 `.pptx`）：
- 读 `modules/workbench/SKILL.md`，运行：
  ```bash
  python "<PKG_ROOT>/modules/workbench/scripts/open_workbench.py" --deck-dir "<DECK_DIR>"
  ```
  （已有多个 deck 且用户未指定路径时，可不传 `--deck-dir` 让它在 `$(pwd)/ppt_decks` 下自动找最新的。）
- 把返回 JSON 中的 `editor_url` 发给用户（形如 `PPT 编辑工作台已启动：<editor_url>`）；若 `reused == true` 说明复用了已开服务。
- Workbench 运行需要本机 Node.js（建议 ≥ 20），前端与后端运行时均已预构建，无需现场 build。

---

## 3. 首次使用与依赖自检（Quick Setup）

给开源用户或首次在陌生环境跑本 Skill 时，先做最小自检（也可直接运行 Doctor）：

```bash
# 1. 一键环境体检（默认不联网、不花钱）
python "<PKG_ROOT>/modules/doctor/ppt_doctor/check_environment.py"

# 2. 基础 Python 依赖（按缺失项安装）
python -m pip install -r "<PKG_ROOT>/requirements.txt"

# 3. Standard / Dazzle 渲染截图所需的 Chromium
python -m playwright install chromium

# 4. Standard 导出原生 PPTX 所需的 Node 包（首次导出 PPTX 前执行一次）
cd "<PKG_ROOT>/modules/standard/scripts/export_pptx" && npm install
```

> 备用搜索 / 生图 API（可选，不配则用宿主原生工具）：环境变量支持 Serper 兼容搜索（`CAFE_PPT_SEARCH_API_KEY`）与 OpenAI 兼容生图接口（`CAFE_PPT_IMAGE_GEN_URL`、`CAFE_PPT_IMAGE_GEN_API_KEY`、`CAFE_PPT_IMAGE_GEN_MODEL`）。具体配置模板见 `modules/tools/SKILL.md` 与 `modules/doctor/SKILL.md`；**严禁把 API Key 打印到日志或写入 `task_pack.json`**。
