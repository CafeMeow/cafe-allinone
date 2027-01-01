# Cafe-PPT-Barista · PPT 工作台 ☕

> **像咖啡师做一杯好咖啡一样，一站式做出你的 PPT。**  
> An all-in-one **PowerPoint / PPTX / Slides Skill** for AI Agents — four coffee-style slide engines (Latte static HTML + native PPTX export, Mocha animated HTML deck, Pour-over AI slide art, and Americano native master PPTX), **direct native `.pptx` in-place editing (PPT Editor) & audit**, live Web Workbench editing for HTML decks, and built-in environment diagnostics.

![Skill Format](https://img.shields.io/badge/format-Agent%20Skill-blue)

![Pipeline](https://img.shields.io/badge/modules-9--in--1-brown)

关键词 / Keywords：`PPT Skill`、`PPTX Generator`、`PowerPoint AI Skill`、`Slides Skill`、`Presentation Agent`、`HTML Slides`、`PPT Editor`、`Native PPTX Template`、`AI PPT 工作台`、`幻灯片制作`、`套母版做PPT`、`改PPT`、`PPT体检`、`Claude Code Skill`、`WorkBuddy Skill`、`Codex Skill`。

---

## 为什么叫 Cafe-PPT-Barista？

Barista 是意大利语里的**咖啡师**。好的 PPT 和一杯好咖啡一样，靠的是工序而不是猛料堆叠；菜单上的四种口味对应四种出稿路线：

```text
 研磨 Grind          萃取 Extract         拉花 Latte Art（四选一）     出餐 & 续杯 Serve & Refine
┌──────────────┐   ┌──────────────┐   ┌──────────────────────┐   ┌──────────────────────────┐
│ Entry        │ → │ Story        │ → │ ① 拿铁 Latte         │ → │ Workbench 网页可视化改稿 │
│ 解析 PDF/Word│   │ 提炼核心观点 │   │ ② 摩卡 Mocha         │   │ （编辑 HTML deck）       │
│ 联网事实核查 │   │ 生成大纲     │   │ ③ 手冲 Pour-over     │   │ 美式原生 PPTX 原位精修   │
└──────────────┘   │ outline.md   │   │ ④ 美式 Americano     │   │ PPTX 换图 / 体检整形     │
                   └──────────────┘   └──────────────────────┘   │ Doctor 设备体检          │
                                                                 └──────────────────────────┘
* 直接修改用户现有的二进制 `.pptx`（改字、换图、体检）**跳过 Story**，直接进美式模块的模式 B / C。
```

## 四种出稿口味 + 原生 PPT 精修能力

| 咖啡口味 / 模式                           | 对应出口或模式                           | 交付物                                                                  | 风格与体验                                                                                                                                      | 最适合                                                                       |
| ----------------------------------- | --------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------- |
| **拿铁 Latte · Standard**（默认首选）       | `static_html`                     | `present.html` + **可导出的 PPTX** + 逐页 HTML + 高清 PNG + `speech.md` 逐页讲稿 | 1600×900 严谨版式、ECharts 数据图、真实配图、风格库锁色；自带专用 HTML→PPTX 导出器（pptxgenjs）                                                                         | 工作汇报、政企评审、毕业答辩、商业咨询                                                       |
| **摩卡 Mocha · Dazzle**               | `dynamic_html`                    | 单文件 `deck.html` + 逐页渲染截图 + 全局缩略图                                     | 1280×720 键盘翻页、动态背景、跨页过渡、可选 Three.js / Shader / 数据动画，**逐页渲染看图自检**                                                                           | 产品发布会、路演、科技分享、视觉炫技                                                        |
| **手冲 Pour-over · Creative**         | `creative`                        | 每页一张 16:9 整幅 PNG + 打包 PPTX                                           | AI 直接生成完整视觉页面，海报级画面表现力                                                                                                                     | 品牌提案、视觉大片、氛围感叙事                                                           |
| **美式 Americano · Native**（新增第 4 出口） | `native_template`（别名 `americano`） | **纯原生可编辑红线母版 `.pptx`** + 版式 manifest + lint 收据 + 逐页 PNG 预览           | 不加 HTML 转译奶泡：`python-pptx` 直接继承母版「通用/空白」版式与红线、七档字号、结论白底；21 种建筑与通用汇报版式；母版纪律严格隔离不污染其他口味                                                      | **建筑方案汇报 / 投标稿 / 政府报审稿 / 内部专业评审**、套院标模板、用红线母版、严格继承 PPT 母版、汇报不要 AI 味每页一个判断 |
| **美式模式 B / C（PPT Editor）**          | 用户给现成二进制 `.pptx` 直改（**跳过 Story**） | `<原名>_revised.pptx` + `check.lint.json`                              | **原位精修**：保留原 run 字体字号改字、跨 run 安全替换词、原位换图保持原框宽高比与 z 序（支持 `focus` 非居中裁切）、绝不覆盖原文件；**`lint.py --generic` 通用体检**：只查拉伸/溢出/禁用词/标题空泛/页码，不强套红线与七档字号 | 已有 PPT 改几页、批量改日期术语、替换图片、检查外来 PPT 毛病                                       |

### 美式口味的三个「好喝秘诀」

1. **去 AI 味文案与数据纪律**：内置共享规则 `modules/story/references/copy-craft.md`（融合公开去 AI 味写作清单并按投标/报审场景校准：3 秒读懂、禁「打造/赋能/抓手/闭环」等大词与「先××，再××」「××定(了)，××才…」等口诀金句、清背景铺垫/对话残留/翻译腔/等长三连排比、保留术语原名与限定出处，并明令禁止「加语气词、故意写错别字、硬插轶事」等伪去 AI 味偏方）。美式口味用 `lint.py` 双层机检：套话与口诀硬拦截（error），否定对举、翻译腔、缓冲词、破折号、「的」字套娃、等长排比记 `ai-style-*` 软提示（warn，同页 ≥3 条列入收据 `ai_style_dense_pages` 必须改写）；图表同时执行直接标值、主序列高亮、纵轴从 0 起纪律。
2. **懂画面的构图审美**：`modules/native-template/references/composition-craft.md` 融合了图像方向与空间感规则——主图占版面 ≥60%、3–6 张图用 4:2:1 面积节奏（`grid-1-2` 主图+特写）、`focus` 三分点非居中裁切保护主体、文字放画面「安静区」+ 局部衬底（禁整图灰蒙版）、空间开场用真实效果图/总平、尊重视平线与尺度。
3. **跨平台预览不卡交付**：Windows 上用本机 PowerPoint / WPS 的 COM `Slide.Export` **逐页直出 PNG**（不经 PDF 打印机，避开部分 WPS 环境导出 PDF 变文字流页的问题）；非 Windows 回退 LibreOffice；两者都没有时只跳过预览图、不阻塞交付（并如实说明）。

---

## 九合一架构

整套工作台由 **1 个统一入口 + 9 个内部协作模块**组成，职责清晰、开箱即一个完整闭环：

| 目录                         | 角色                | 说明                                                                                                                       |
| -------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `SKILL.md`                 | 总吧台               | 统一入口路由、主生成流水线、PPT 精修/体检意图分发                                                                                              |
| `modules/entry/`           | 任务入口              | 深度 / 输出（四种咖啡口味）/ 丰富度选择，附件解析，任务状态包管理，断点恢复                                                                                 |
| `modules/story/`           | 故事线               | 证据-逻辑-演示三轮自审，产出唯一可编辑 `outline.md`；含共享 `modules/story/references/copy-craft.md`                                                         |
| `modules/standard/`        | 拿铁 Latte          | 版式/风格/字体参考库 + Playwright 渲染 + 自有 `export_pptx`（pptxgenjs）导出器                                                             |
| `modules/dazzle/`          | 摩卡 Mocha          | 风格家族库 + fancy 动效配方库 + 单文件 HTML 逐页渲染自检脚本                                                                                  |
| `modules/creative/`        | 手冲 Pour-over      | 视觉规格生成、prompt 清洗、逐页生图断点恢复、PNG→PPTX 打包                                                                                    |
| `modules/native-template/` | 美式 Americano / 精修 | 脱敏瘦身母版 `master.pptx`（26KB）、`build.py`、`lint.py`（严格 + `--generic`）、`edit_inplace.py`、`render.py`（COM 直出 PNG）、21 版式与构图审美参考 |
| `modules/tools/`           | 后厨工具              | 网页搜索 / 搜图下载 / 生图脚本（宿主无原生工具时兜底）                                                                                           |
| `modules/doctor/`          | 环境体检              | 一键检查 Playwright / Chromium / Node / 导出器 / `python-pptx` / 原生母版 / API 配置状态                                                |
| `modules/workbench/`       | 网页工作台             | **已预构建**的 Web 编辑器（可视化改 HTML deck `/editor` + 进度页 `/progress`）                                                            |

---

## 安装

### 1. 下载本 Skill 包

把整个 `cafe-ppt-barista` 文件夹（包含 `SKILL.md` 与 `modules/`）放进你所用 AI Agent 的 Skills 目录，例如：

```bash
# Claude Code 用户级目录示例
cp -r cafe-ppt-barista ~/.claude/skills/

# WorkBuddy 用户级目录示例
cp -r cafe-ppt-barista ~/.workbuddy/skills/

# 或项目级目录 / 其他 Agent 的 skills 根目录（Hermes、OpenClaw、Codex 等按各自文档放置）
```

> 支持任何遵循 Agent Skills 规范、具备「读文件 + 执行终端命令」能力的宿主。无子代理能力的宿主也能用——主 Agent 会串行扮演各角色执行。

### 2. 安装运行依赖

| 依赖                                     | 是否必需                     | 用途与安装命令                                                                                        |
| -------------------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------- |
| Python 3.10+                           | 必需                       | 各流程与脚本运行                                                                                       |
| Python 基础包                             | 强烈推荐                     | `python -m pip install -r requirements.txt`（解析文档、渲染、美式构建与打包 PPTX）                              |
| Chromium (Playwright)                  | 拿铁 / 摩卡必需；美式**不需要**      | `python -m playwright install chromium`（HTML 页面截图渲染与自检）                                        |
| Node.js ≥ 20 + 导出器 npm 包               | 拿铁导出 PPTX / Workbench 必需 | `cd modules/standard/scripts/export_pptx && npm install`（Web 工作台运行本身无需 npm build，已有 Node 即可启动） |
| PowerPoint 或 WPS（Windows）/ LibreOffice | 美式预览图建议安装                | 仅用于生成预览 PNG 供 AI 看图自检；没装也不影响生成原生 `.pptx`（非 Windows 预览需另装 `PyMuPDF`）                            |
| OFL 字体包（39 族 / 44 文件） | 已随包内置（`fonts/`） | `font_bundle.py` 按每套 deck 的实际字符裁剪成 WOFF2 子集内嵌到 `assets/fonts/`，观看端无需安装字体；若换机后 `fonts/` 缺失，可用 `bash modules/standard/scripts/install.sh fonts` 从官方源补齐 |

装完后可随时让 Agent「**给 PPT 环境做个体检**」（或手动运行）验证环境：

```bash
python modules/doctor/ppt_doctor/check_environment.py
```

### 3. 可选：备用搜索与图片生成 API

**不配也能用**：只要宿主自带网页搜索和生图工具，工作台会优先调用宿主原生能力。  
只有在宿主缺这些工具时，才需要在环境变量或用户级 `.env`（默认路径 `~/.cafe-ppt/.env`，或用 `CAFE_PPT_ENV_FILE` 指定自定义路径）配置：

| 能力          | 环境变量                                                                           | 说明                                                                          |
| ----------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| 网页搜索 / 图片搜索 | `CAFE_PPT_SEARCH_API_KEY`                                                        | Serper 兼容接口（默认请求 `google.serper.dev`；也可用 `CAFE_PPT_SEARCH_BASE_URL` 指向自建兼容服务） |
| 图片生成        | `CAFE_PPT_IMAGE_GEN_URL` / `CAFE_PPT_IMAGE_GEN_API_KEY` / `CAFE_PPT_IMAGE_GEN_MODEL` | 兼容 OpenAI 同步 `POST /images/generations` 协议的任意服务（返回 `url` 或 `b64_json` 均可）   |

> 密钥只走环境变量或 `.env`，切勿写进 `task_pack.json`、仓库或对话中。`Doctor` 检查配置时只会显示“已设置/缺失”，不会打印密钥明文。

---

## 怎么用（直接对 AI 说）

- **美式 · 按红线母版做建筑方案汇报**：
  > 用美式（native_template）做一份 12 页的建筑方案汇报 PPT，受众是评审专家，套院标红线母版，每页一个判断，不要 AI 套话，所有文字都要在 PPT 里原生可改。
- **美式 · 直接改我现成的 PPT（原位精修）**：
  > 我把现成汇报 PPT 发你，把第 3 页标题改得更像结论句、第 5 页配图换成这张实景照片（别拉伸），其他地方和母版都别动，另存一份新文件给我。
- **美式 · 体检外来 PPT 的排版毛病**：
  > 帮我体检一下这份 PPT 有没有图片拉伸、文字溢出、套话口号和页码错误，先列个表给我看，我确认了再改。
- **拿铁 · 从零做正式汇报 PPT**：
  > 帮我做一份 12 页的智慧城市项目汇报 PPT，受众是住建局领导，风格克制专业，要同时给我 HTML 预览和 PPTX。
- **摩卡 · 做炫酷发布会动态演示**：
  > 用摩卡（动态 HTML）模式做一套 AI 硬件新品发布会演示文稿，要有科技感动态背景和转场动效。
- **手冲 · 做全图视觉大片风 PPT**：
  > 把这份 PDF 报告做成 10 页整图生成的视觉系 PPT（每页一张完整画面那种），输出 PPTX。
- **打开网页编辑器自己微调 HTML deck**：
  > 打开刚才拿铁那套 PPT 的网页工作台，我要自己在页面上改几个字。

英文触发同样支持：*"Create a 10-slide native editable PowerPoint (PPTX) presentation on the master template (Americano / native_template) about ... using the cafe-ppt-barista skill."*

---

## 常见问题

- **美式（原生 PPTX）生成的 PPT 能放进网页工作台改吗？**  
  不能。网页 Workbench 编辑的是 HTML deck（拿铁/摩卡）。美式生成的是原生 `.pptx` 文件，改它直接用「原位精修」（美式模式 B）：你说改哪页哪句，它用 `edit_inplace.py` 精确定位修改并另存 `_revised.pptx`，原文件不动。
- **自带非红线的公司模板能用美式吗？**  
  内置默认母版是红线母版（版式名需为「通用」「空白」）。若你提供自己的 `.pptx` 母版，只要版式里有「通用」「空白」即可通过 `--base` 继承；若是完全不同的外来 PPT 只想改字换图，直接用模式 B 原位精修，保留原母版原格式。
- **为什么我在网页编辑器里导出 PPTX 按钮没反应？**  
  请确认已在 `modules/standard/scripts/export_pptx` 下执行过 `npm install`，并且本机可启动 Node Playwright 的 Chromium。启动脚本会自动把 `WORKBENCH_CONVERTER_DIR` 指向该内置导出器目录。
- **Deep（深度研究）模式必须要另装别的研究 Skill 吗？**  
  不必须。查找顺序：优先已安装的 `cafe-deep-research`（兼容显示名 `Cafe-Deep-Research`）→ 未安装时，`Cafe-PPT-Barista` 会自动降级为由当前 Agent 做多轮结构化深度联网检索，同样会产出完整的 `research/report.md` 后再进入大纲阶段。
- **远程服务器 / Docker / WSL 里网页编辑器打不开？**  
  默认绑定 `127.0.0.1`，远程访问可设置 `WORKBENCH_HOST=0.0.0.0` 或用 SSH 端口转发 / `--public-url` 指定公网地址（详见 `modules/workbench/SKILL.md`）。
