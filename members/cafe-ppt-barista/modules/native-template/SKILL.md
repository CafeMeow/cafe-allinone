---
name: cafe-ppt-barista-internal-native-template
description: Internal module (native-template / 美式 Americano 出口与 PPT 原位精修) of Cafe-PPT-Barista. Do not trigger standalone; load via the cafe-ppt-barista root SKILL.md.
---

> **【Cafe-PPT-Barista 内部模块运行契约 — 优先级高于本文其他入口 / 触发说明】**
>
> 本文件是开源 Skill **Cafe-PPT-Barista**（中文名：PPT 工作台）的内部执行模块，9 个模块已合并为一个独立 Skill 包，**不对外单独注册**。
>
> 1. **路径根定义（执行时必须换算为当前真实绝对路径，禁止照抄尖括号占位符）**：
>    - `<PKG_ROOT>`：本 Skill 包根目录，即包含主 `SKILL.md` 与 `modules/` 文件夹的绝对路径（本文件位于 `<PKG_ROOT>/modules/native-template/SKILL.md`，由此向上三级即为包根）。
>    - 本文出现的 `SKILL_ROOT` / `SKILL_DIR` 指**本模块目录** `<PKG_ROOT>/modules/native-template`。调用脚本必须使用其绝对路径。
> 2. **内部角色代号映射（文中所有 `cafe-ppt-*` 均指本包内模块）**：
>
>    | 文中代号 | 实际模块指令文件（用宿主的 Read / 读文件工具加载） |
>    |---|---|
>    | `cafe-ppt-entry` | `<PKG_ROOT>/modules/entry/SKILL.md`（研磨 · 任务入口与材料准备） |
>    | `cafe-ppt-story` | `<PKG_ROOT>/modules/story/SKILL.md`（萃取 · 叙事大纲） |
>    | `cafe-ppt-standard` | `<PKG_ROOT>/modules/standard/SKILL.md`（拿铁 Latte · 静态 HTML + 导出 PPTX） |
>    | `cafe-ppt-dazzle` | `<PKG_ROOT>/modules/dazzle/SKILL.md`（摩卡 Mocha · 单文件动态 HTML） |
>    | `cafe-ppt-creative` | `<PKG_ROOT>/modules/creative/SKILL.md`（手冲 Pour-over · 整页 AI 视觉生图） |
>    | `cafe-ppt-native` | `<PKG_ROOT>/modules/native-template/SKILL.md`（美式 Americano · 原生母版 + PPT 原位精修/体检） |
>    | `cafe-ppt-tools` | `<PKG_ROOT>/modules/tools/SKILL.md`（后厨工具 · 搜索/搜图/生图备用脚本） |
>    | `cafe-ppt-doctor` | `<PKG_ROOT>/modules/doctor/SKILL.md`（设备检修 · 环境体检） |
>    | `cafe-ppt-workbench` | `<PKG_ROOT>/modules/workbench/SKILL.md`（出餐吧台 · 网页可视化微调与进度台） |
>
>    凡正文出现“调用 / 交给 / 返回 / 进入 / 分发到 `cafe-ppt-xxx`”，一律表示：**用文件读取工具读取上表对应的 `SKILL.md`，并在当前会话中继续按其指令执行**（或直接运行其脚本）。**严禁通过宿主的 `Skill` / 斜杠命令工具去触发 `cafe-ppt-*`**——合并后它们不再是独立注册的 Skill。
> 3. **共享工具与根变量覆盖**：
>    - `PPT_TOOLS_DIR` 固定解析为 `<PKG_ROOT>/modules/tools`。
>    - 文中出现的 `skills root` / `<skills root>` 一律指 `<PKG_ROOT>/modules`。
>    - 各模块 `references/...`、脚本子路径均相对于**该模块自己的目录**解析（本模块例外引用的共享文案纪律在 `<PKG_ROOT>/modules/story/references/copy-craft.md`）。
> 4. **通用宿主工具适配**：
>    - `bash` / `terminal` / `execute_command` → 宿主当前的终端 / 命令执行工具；Windows 无 `python3` 时用 `python`。本模块渲染内部通过 Python `subprocess` 调 PowerShell COM，宿主若直接执行 PowerShell 脚本请使用宿主自己的 PowerShell 工具而非在 bash 中嵌套 `powershell -Command`。
>    - `read_file` / `write_file` / `edit` → 宿主当前的读文件 / 写文件 / 编辑文件工具。
>    - `inspect_images` → 宿主原生视觉看图工具（Read 读图、ViewImage 等）。若宿主确实无看图工具，仍需完成渲染与 `lint.py` 检查，并在交付说明中如实注明“未做视觉看图复核”，不得谎报。
> 5. **外部可选依赖的自动降级**：
>    - Deep 模式外部研究 Skill 查找顺序：优先已安装的 `cafe-deep-research`（兼容显示名 `Cafe-Deep-Research`）→ 未安装时自动降级为由当前 Agent 执行多轮深度联网检索，将研究报告写入 `<DECK_DIR>/research/report.md` 并登记到 `info_pack.research_report` 与 `task_pack.state.artifacts.research_report`，不得因此中止。
>    - 二进制 `.pptx` 修改与体检**不再依赖任何外部编辑 Skill**，直接由本模块模式 B / C 承担。
> 6. **安全与私有环境**：Skill 包目录只读，所有产物写入 `$DECK_DIR` 或用户指定工作目录；密钥绝不写入 `task_pack.json`、日志或产物。

# native-template · 美式 Americano（原生母版 + PPT 原位精修）

> 口味名：**美式 · Americano**。咖啡里的美式不加奶泡和糖浆，黑咖本味；
> 对应到 PPT：**原生 `.pptx`、严格继承母版、每页一个判断句、去掉 AI 味**。
> 触发关键词：`native_template` / `americano` / 美式（咖啡档位语境）/ 套院标模板 / 用红线母版 /
> 严格继承 PPT 母版 / 建筑方案汇报 / 投标稿 / 政府报审稿 / 内部专业评审 / 汇报稿不要 AI 味 / 改 PPT / PPT 体检。

本模块用 `python-pptx` 直接读写原生 `.pptx` 文件，**不生成 HTML，不经过 PptxGenJS exporter**。
依赖 Python 包：`python-pptx`、`Pillow`（必需）；`PyMuPDF`（仅 LibreOffice 预览分支需要，Windows COM 直出 PNG 不需要）。

## 0. 三种工作模式（先判模式再动手，绝不能串台）

| 模式 | 适用用户请求 | 是否走 Story | 核心脚本 |
|---|---|---|---|
| **A. 按母版从零生成**（美式生成出口） | 从零做汇报 PPT、按母版/红线母版出一整册新稿 | **走**（`Entry → Story(outline.md) → 本模块`） | `scripts/build.py` → `scripts/lint.py` → `scripts/render.py` |
| **B. 原位精修（PPT Editor）** | 用户拿来现成 `.pptx`：改某几页文字、批量替换词/日期、原位换图、改备注 | **跳过** Story，不重做大纲、不重排页面 | `scripts/edit_inplace.py` → `scripts/lint.py --generic`（或严格模式） |
| **C. 体检诊断 / 按版式整形** | 「帮我检查这份 PPT 有没有问题」「这页字溢出了/图拉伸了，修一下」 | **跳过** Story；先出体检报告 | `scripts/lint.py`（外部稿加 `--generic`） |

**模式 B / C 铁律**：
1. **绝不覆盖用户的原文件**：所有修改输出到 `<原名>_revised.pptx` 或用户明确指定的新路径；脚本内部有硬保护，目标路径 == 输入路径会直接拒绝执行。
2. **精修 = 最小干预**：用户没让改的页、没让改的色块、母版与字体保持原样；不用「重新生成一套」冒充精修。只有当用户明确说「按院标模板重做整册」时，才经用户确认后转入模式 A。

## 1. 母版与规则隔离（重要）

- 默认底稿：`<PKG_ROOT>/modules/native-template/assets/master.pptx`（仅 26KB，含封面、目录 2 张脱敏样板页 + 「通用」「空白」两个版式，无媒体冗余）。
- 用户自带母版时传 `--base "<用户母版.pptx>"`：要求母版里存在名为 **`通用`** 和 **`空白`** 的两个 `slide_layout`。若用户母版没有这两个版式名，先用 python-pptx 打开用户母版检查现有版式名并向用户说明，或复制用户母版后用其真实版式名适配；缺封面/目录样板页时 `build.py` 会自动画标准红带封面和灰栏目录兜底。
- **输出绝不写进 `<PKG_ROOT>`**：`-o` 和 `content.json` 的 `output` 字段一律落在 `$DECK_DIR`（或用户指定目录）下。
- **红线 / 七档字号规则只在模式 A 严格模式下生效**：`tokens.py` 的 `#C00000`、y=1.550cm 红线、`40/33.25/32/20/18/16/14` 七档字号，**只约束本模块模式 A 生成的原生稿**，严禁拿去要求 Standard / Dazzle / Creative，也严禁在对外来稿 `--generic` 体检时误报这些规则。
- **不要篡改内置母版的 `tokens.py`** 来迎合单页难排的文案——改文案或换版式，不改设计纪律（`references/review.md`）。

## 2. 模式 A：按母版从零生成（第 4 生成出口 `native_template`）

### 输入契约：`outline.md` → `<DECK_DIR>/content.json`

先读磁盘最新 `$DECK_DIR/outline.md`（必须包含 `## 整体思路` 和连续的 `## 第 N 页`）。**页序严格等于 `outline.md` 的 `## 第 N 页` 顺序**，不得因模板习惯自行插入目录页（`toc`）或章节过渡页（`section`）：
- `toc` **仅当**大纲第 2 页本身是目录时才写；`section` **仅当**大纲中存在明确的章节过渡页时才写。
- 封面 `cover` 仅放第 1 页（且大纲第 1 页是封面时）；否则第 1 页按大纲角色写正文版式。

将大纲映射为 `$DECK_DIR/content.json`（UTF-8，图片路径**相对于 `content.json` 所在目录**，也可写绝对路径）：

```json
{
  "output": "deck_name.pptx",
  "audience": "内部专业评审 / 投标评审 / 政府报审",
  "mainline": "一句话写清整套汇报的判断主线（照抄/浓缩 outline 整体思路）",
  "pages": [
    {"type": "cover", "title": "项目或课题名称", "info": ["汇报阶段｜受众", "编制：团队名", "2027 年 01 月"]},
    {"type": "toc", "title": "目录", "items": ["≤4~9 个判断短语"]},
    {"type": "hero-full", "conclusion": "≤26字判断句", "caption": "概念效果图｜方案阶段", "image": "images/aerial.png", "focus": [0.5, 0.42]},
    {"type": "split-1-3", "chapter": "01", "title": "≤19字判断句标题", "subtitle": "≤12字右侧限定", "conclusion": "≤26字结论", "lead": "≤60字导语", "points": ["要点1 ≤60字", "要点2 ≤60字", "要点3 ≤60字"], "image": "images/diagram.png", "fit": "contain"}
  ]
}
```

字段速查（详细字段示例可参考本模块 `examples/curtain-wall/content.json` 与 `references/layouts.md`）：

| 字段 | 适用版式 | 约束（严格 lint 会卡） |
|---|---|---|
| `type` | 全部 | 21 种版式 id + `cover` / `toc`（见下表）；**不得连续 3 页同 `type`** |
| `title` / `subtitle` | 有红线正文页、section | `title` 是判断句（非「概况/分析/方案」名词尾，含判断动词），**≤19 字**；`subtitle` ≤12 字 |
| `conclusion` | 多数正文页、hero-full | **≤26 字**，16pt 粗红；封面/目录/section/closing 不写 |
| `chapter` | 有红线正文页、section | `"01"`~`"09"` 两位数字字符串；section 页放章号 |
| `lead` / `points` | split / columns / table-side / bullets-3 / list-6 / section / closing | `lead` ≤60 字；`points` 每条 ≤60 字、每页字数总量 ≤400 字 |
| `statement` | `statement`、`closing` | ≤24 字，32pt |
| `image` / `images` | 图类版式 | 注意 `grid-1-2` 主图读 `image`、两小图读 `images`（见 `composition-craft.md` 注） |
| `images` + `captions` | `grid-2`（2张）/ `grid-3`（3张）/ `grid-4`（4张） | 图注每张 ≤42 字 |
| `fit` / `focus` | 图类版式 | `fit`: `cover`（照片）或 `contain`（收边框内的图纸）；`focus`: `[fx, fy]` 主体非居中裁切 |
| `cards` | `columns-3` | 最多 3 项：`{"k":"红标签 ≤10字","t":"小标题","b":"一两句正文"}` |
| `heads` | `columns-2` | 2 个对立栏小标题（如「现状」「目标」），`points` 偶数条对半分栏 |
| `table` | `table-full`、`table-side` | `{"head":[...], "widths":[...], "rows":[[...]]}`，≤6 列 ≤8 行，单元格写短语不写长句 |
| `nodes` | `timeline` | 3~5 个 `{"t":"阶段","d":"真实时间刻度","b":"一句任务"}`，刻度等距（不造假比例） |

**21 种版式 + 特殊页**（选择前读 `references/layouts.md` 的禁忌列 + `references/composition-craft.md` 审美规则）：
- 图为主 6：`hero-full`（无红线） `hero-caption`（无红线） `split-1-3` `split-2-3` `half-top` `half-bottom`
- 图组 4：`grid-2` `grid-3` `grid-4` `grid-1-2`
- 文为主 5：`statement` `columns-2` `columns-3` `bullets-3` `list-6`
- 图表结构 5：`table-full` `table-side` `diagram-center` `timeline` `section`（无红线）
- 收尾 1：`closing`（无红线，不写「谢谢聆听」）
- 特殊页：`cover` `toc`

### 模式 A 执行步骤

以下 `<NT_DIR>` = `<PKG_ROOT>/modules/native-template`（执行前展开成真实绝对路径）。

1. **建 content.json 并准备素材**：把大纲内容写进 `$DECK_DIR/content.json`；引用文档继承图、搜图或生成图时保存到 `$DECK_DIR/assets/` 或 `$DECK_DIR/images/`，在 `content.json` 写相对路径。文案纪律同时参考 `<PKG_ROOT>/modules/story/references/copy-craft.md`。
2. **构建 PPTX**：
   ```bash
   python "<NT_DIR>/scripts/build.py" "$DECK_DIR/content.json" -o "$DECK_DIR/<deck_id>.pptx"
   ```
   会同时生成同名 `<deck_id>.manifest.json`（版式记录，供严格 lint 核对）。
3. **严格 lint 门禁（0 error + 文案软提示密度门禁）**：
   ```bash
   python "<NT_DIR>/scripts/lint.py" "$DECK_DIR/<deck_id>.pptx" --manifest "$DECK_DIR/<deck_id>.manifest.json" --json "$DECK_DIR/<deck_id>.lint.json"
   ```
   - 退出码 `0` = 无 error；`1` = 有 error；`2` = 文件损坏。
   - 有 error 时：读取 `--json` 收据，逐条按 `code` 修复（`char-budget`/`overflow` → 精简 `content.json` 文案；`title-noun`/`title-no-claim` → 改判断句；`layout-repeat` → 换相邻版式；`image-stretch` → 检查 `fit` 或换图；`banned-word` → 按 `copy-craft.md` 替换套话、口诀句或机器残留 token），改的是 `content.json` 后**重跑第 2 步**，不手改 PPTX 凑数。最多 3 轮收敛；仍有无法消除的非主观 error 时如实报告。
   - **去 AI 味风格密度门禁（软提示聚集必须改写）**：`ai-style-*` 开头的 code 为 warn 软提示（否定对举、翻译腔、缓冲词、破折号、`的` 字套娃、等长三连排比）。收据里的 `ai_style_dense_pages` 列出同一页命中 **≥3 条** 的页码与条数；该列表**非空即视为文案未过关**，须按 `copy-craft.md` 第 8 节「两遍法」只改命中句、保留全部数字/术语/限定/出处，改完重跑 `build.py` 与 `lint.py` 直至列表为空。少于 3 条的个别 warn 逐条判断，属专业术语本义可保留并在交付说明简述依据。严禁靠加语气词、故意写错别字或删限定词凑过门禁。
4. **渲染逐页 PNG 预览**：
   ```bash
   python "<NT_DIR>/scripts/render.py" "$DECK_DIR/<deck_id>.pptx" --out "$DECK_DIR/preview"
   ```
   - 默认 `auto`：Windows 上优先用本机 PowerPoint / WPS 的 COM `Slide.Export` 逐页直出 PNG（自动绕开部分 WPS 环境 `SaveAs PDF` 输出文字流页的问题），失败回退 LibreOffice `soffice` + PyMuPDF。成功退出码 `0`，输出 JSON 含 `images` 列表与 `contact_sheet`。
   - **若退出码为 `3`**（本机既无 COM 也无 LibreOffice）：预览不可用**不阻塞交付**，但必须照常完成 lint，并在交付说明中如实写明「环境无可用渲染器，未做视觉看图复核」。
5. **看图自检（不可省略）**：用宿主看图工具打开 `preview/contact_sheet.png` 和疑似问题页单图 `pNN.png`，检查：封面/目录非空、红线无压图、图片不变形不遮主体、结论条可读、无溢出与豆腐块字。发现问题回到 `content.json` 修改重跑 2–5（也可在渲染脚本 `-o` 指定目录下迭代）。
6. **更新 `task_pack.json` 并交付**：
   - `ppt_mode` 写 `"native_template"`，`choices.output` 写 `"native_template"`，`choices.static_postprocess` 写 `[]`；
   - 在 `state.artifacts` 写入真实绝对路径：`pptx`（主交付物）、`native_manifest`、`lint_receipt`、`preview_sheet`（有则写）；
   - `state.status` 写 `"completed"`（若预览未生成或未通过非阻塞项写清 `last_error` 说明），`state.current_stage` 写 `"native_template"`。
   - 向用户交付：说明本出口是**纯原生可编辑 `.pptx`**（没有 `present.html`，不要强行补 HTML 播放器），给出 `.pptx` 绝对路径、lint 结果与预览目录路径。

## 3. 模式 B：二进制 PPTX 原位精修（PPT Editor）

**适用**：改用户现成 `.pptx` 的几页字、全局替换年份/术语、原位替换某张图片、改讲者备注。

1. **先读再改（定位形状）**：用一小段 python-pptx 脚本打印目标页的形状清单（序号 `i`、名字 `sh.name`、类型、位置、现有文字前 30 字），确定用 `shape`（按名字）还是 `shape_index`（页内序号，最稳）定位。不要盲猜形状名。
2. **写 `edits.json` 放在用户工作目录（或 `$DECK_DIR`）**，运行：

   ```bash
   python "<NT_DIR>/scripts/edit_inplace.py" "<原文件.pptx>" --spec "edits.json" -o "<原目录>/<原名>_revised.pptx"
   ```

   支持的操作（`edits` 数组可任意混用）：
   - 整框改字（保留原段落格式与字体）：`{"slide": 2, "shape": "文本框 3", "text": "第一行\n第二行"}` 或 `"shape_index": 1` 或 `"match": "旧文字片段"`；
   - 局部替换子串（跨 run 安全合并、保留其余 run 样式）：`{"slide": 2, "find": "1800", "replace": "1500"}`；`"slide": "all"` 全文替换；
   - 原位换图（保持图框位置、尺寸、z 轴顺序，绝不拉伸）：`{"slide": 4, "shape_index": 0, "image": "new.jpg", "fit": "cover", "focus": [0.35, 0.5]}`（`image` 相对路径相对于 `edits.json` 目录；`fit` 可写 `contain` 内缩居中保整图）；
   - 改备注：`{"slide": 6, "notes": "本页汇报口径..."}`。
   - 一次性简单替换也可直接 CLI：`python "<NT_DIR>/scripts/edit_inplace.py" in.pptx --replace 2025=2026 --replace "项目概况"="设计判断"`。
3. **复检**：
   - 若改的是**本模块产出的红线母版稿** → 用严格 `lint.py`（带原 `.manifest.json`，页序未变时）。
   - 若是**外来普通 PPT** → 用 `lint.py --generic`（见模式 C）。溢出或新增禁用词若由本次修改引起，继续调整 `edits.json` 重跑；外来稿原有的 warning 如实告知用户，不强行重排别人的版式。
   - 用 `render.py` 渲染修改页所在文件（或全稿）并用看图工具对比修改页，确认文字格式未丢、换图未变形。
4. **交付**：给出 `<原名>_revised.pptx` 绝对路径，明确告知「原文件未改动」，列出实际修改的页码与项数（脚本 stdout JSON 的 `total_changes`）。

## 4. 模式 C：体检诊断 / 按版式整形

1. **先体检，只读不改**：
   - 外来 `.pptx`（非本模块红线母版产出）：
     ```bash
     python "<NT_DIR>/scripts/lint.py" "<外部.pptx>" --generic --json "<工作目录>/check.lint.json"
     ```
     `--generic` 只把以下问题计为 **error**：**图片拉伸**（框宽高比 vs 原图可见区宽高比差 >1%）、**文字溢出**（未开自动适应文本框的形状估算超行；开了自动适应的降级为 warning）、**AI 套话禁用词、路线图/口诀句式正则与机器残留 token**；以下计为 **warning**：`ai-style-*` 风格软提示、空泛/名词短语标题、emoji、页码缺失或不连续、缺 manifest。不查七档字号、不查微软雅黑、不查 `#C00000` 红线。
   - 本模块红线母版产出的 `.pptx` → 不加 `--generic`（可加 `--manifest`）做全量严格体检。
2. **向用户报告**：先给一句总结（总页数、error 数、warning 数、最集中的三类问题），再用紧凑表格列出「页码 → 问题 → 建议修法」，附体检收据 JSON 路径。若收据 `ai_style_dense_pages` 非空，单独指出「第 X 页同页风格软提示 ≥3 条，文案 AI 腔聚集」，并说明这属于风格建议，用户授权改文案时按 `copy-craft.md` 两遍法处理；模式 B 本次改过文案的页若新增 `ai-style-` 聚集，应改到 `<3` 条再交付。
3. **整形修复**：用户确认修哪些项后，调用模式 B 的 `edit_inplace.py` 生成 `_revised.pptx`，再次 `lint.py` 复检对比 error 是否归零（至少确保不新增 error）。
   - 用户若要求「全部按红线母版整形」但外来稿结构差异极大（版式根本不是 21 种几何、母版无「通用/空白」版式），**不硬套形状名乱改**：向用户说明并给出「转入模式 A 按内容重排进母版」的选项，由用户决定。

## 5. 参考文件索引（按需读取）

- `references/layouts.md`：21 种版式结构、适用与禁忌（选 `type` 前必读）
- `references/composition-craft.md`：主图体量、4:2:1 面积节奏、`focus` 非居中裁切、文字落安静区禁灰蒙版、空间感开场、原生图表一秒结论
- `references/writing.md`、`references/narrative.md`、`references/audience.md`：判断句写法与汇报叙事
- `references/template.md`、`references/review.md`、`references/imagery.md`：母版几何细节、复核清单与图片规则
- `<PKG_ROOT>/modules/story/references/copy-craft.md`：去 AI 味文案与数据图通用纪律

## 6. 不得做（硬红线）

1. 不产出 `present.html` 或伪装 Standard 导出器产物；本出口只交付原生 `.pptx`（及 JSON 收据/预览 PNG）。
2. 不修改用户原始二进制 `.pptx` 文件（模式 B/C 只另存副本）。
3. 不在模式 A 跳过 Story 直接拿用户一句话即兴排整册（除非用户明确只要单页/几页极简测试稿且知悉）；不在模式 A 强插大纲没有的 `toc` 或 `section`。
4. 不为了通过 lint 把七档字号改成八档、放宽 `#C00000` 红线或删掉 `check_*` 函数。
5. 不用整图灰蒙版压效果图；不用 AI 生图伪造数据图表；不编造精确假数据。
