---
name: cafe-ppt-barista-internal-doctor
description: Internal module (doctor) of Cafe-PPT-Barista. Do not trigger standalone; load via the cafe-ppt-barista root SKILL.md.
---

> **【Cafe-PPT-Barista 内部模块运行契约 — 优先级高于本文其他入口 / 触发说明】**
>
> 本文件是开源 Skill **Cafe-PPT-Barista**（中文名：PPT 工作台）的内部执行模块，9 个模块已合并为一个独立 Skill 包，**不对外单独注册**。
>
> 1. **路径根定义（执行时必须换算为当前真实绝对路径，禁止照抄尖括号占位符）**：
>    - `<PKG_ROOT>`：本 Skill 包根目录，即包含主 `SKILL.md` 与 `modules/` 文件夹的绝对路径（本文件位于 `<PKG_ROOT>/modules/doctor/SKILL.md`，由此向上三级即为包根）。
>    - 本文出现的 `SKILL_ROOT` / `SKILL_DIR` / `ENTRY_SKILL_ROOT` 未特别说明时，指**当前模块目录** `<PKG_ROOT>/modules/doctor`（若上下文明确指其他模块，则指对应模块目录）。调用脚本必须使用其绝对路径。
> 2. **内部角色代号映射（文中所有 `cafe-ppt-*` 均指本包内模块）**：
>
>    | 文中代号 | 实际模块指令文件（用宿主的 Read / 读文件工具加载） |
>    |---|---|
>    | `cafe-ppt-entry` | `<PKG_ROOT>/modules/entry/SKILL.md`（研磨 · 任务入口与材料准备） |
   | `cafe-ppt-story` | `<PKG_ROOT>/modules/story/SKILL.md`（萃取 · 叙事大纲） |
   | `cafe-ppt-standard` | `<PKG_ROOT>/modules/standard/SKILL.md`（经典拉花 · 静态 HTML + 原生导出 PPTX） |
   | `cafe-ppt-dazzle` | `<PKG_ROOT>/modules/dazzle/SKILL.md`（特调炫技 · 单文件动态 HTML） |
   | `cafe-ppt-creative` | `<PKG_ROOT>/modules/creative/SKILL.md`（风味原画 · 整页 AI 视觉生图） |
   >    | `cafe-ppt-native` | `<PKG_ROOT>/modules/native-template/SKILL.md`（美式 Americano · 原生母版生成与二进制 PPTX 原位精修/体检） |
   | `cafe-ppt-tools` | `<PKG_ROOT>/modules/tools/SKILL.md`（后厨工具 · 搜索/搜图/生图备用脚本） |
   | `cafe-ppt-doctor` | `<PKG_ROOT>/modules/doctor/SKILL.md`（设备检修 · 环境体检） |
   | `cafe-ppt-workbench` | `<PKG_ROOT>/modules/workbench/SKILL.md`（出餐吧台 · 网页可视化微调与进度台） |
>
>    凡正文出现“调用 / 交给 / 返回 / 进入 / 分发到 `cafe-ppt-xxx`”，一律表示：**用文件读取工具读取上表对应的 `SKILL.md`，并在当前会话中继续按其指令执行**（或直接运行其脚本）。**严禁通过宿主的 `Skill` / 斜杠命令工具去触发 `cafe-ppt-*`**——合并后它们不再是独立注册的 Skill。
> 3. **共享工具与根变量覆盖**：
>    - `PPT_TOOLS_DIR` 固定解析为 `<PKG_ROOT>/modules/tools`（覆盖文中 `<skills root>/cafe-ppt-tools` 或“同级 `cafe-ppt-tools/`”等写法）。
>    - 文中出现的 `skills root` / `<skills root>` 一律指 `<PKG_ROOT>/modules`。
>    - 各模块 `references/...`、脚本子路径均相对于**该模块自己的目录**解析。
> 4. **通用宿主工具适配（不局限于 Box-Agent / Hermes，任何 AI Agent 均适用）**：
>    - `bash` / `terminal` / `execute_command` → 宿主当前的终端 / 命令执行工具；若系统无 `python3` 命令（如部分 Windows 环境），自动改用 `python`。
>    - `read_file` / `write_file` / `edit` → 宿主当前的读文件 / 写文件 / 编辑文件工具。
>    - `inspect_images` / `vision_analyze` → 宿主原生视觉看图工具（如 Read 读图、ViewImage、analyze_image 等，按工具签名传绝对路径）。若宿主确实无看图工具，仍需完成渲染、lint 和尺寸检查，并在交付说明中如实注明“未做视觉看图复核”，不得谎报。
>    - `generate_image` / `image_generate` → 优先使用宿主原生图片生成工具；无原生工具或调用失败时按 `modules/tools/references/capability-policy.md` 回退到内置脚本。若两者均不可用，非强制生图出口按规则降级为代码绘制，强制生图的 Creative 出口按规则保留产物并报告 `partial` / 阻塞原因，**绝不伪造图片或生成空白占位图**。
>    - `sub_agent` / `delegate_task` → 宿主支持子代理时按原生接口委派（自包含任务说明、绝对路径、`write_scope`、职责卡绝对路径）；**宿主不支持子代理时，由当前主 Agent 依次扮演对应角色串行执行**，严格遵守各角色读写边界与质量门禁，不得因此省略看图自检。
> 5. **外部可选依赖的自动降级**：
>    - `cafe-deep-research`（Deep 模式外部研究 Skill）：查找宿主已安装的 `cafe-deep-research`（兼容显示名 `Cafe-Deep-Research`）；已安装则正常调用，**未安装时自动降级为由当前 Agent 执行多轮深度联网检索**（拆解 4–8 个核心子问题，优先官方/一手来源，交叉核验时效数据，记录标题、URL、日期与支撑结论），将完整研究报告写入 `<DECK_DIR>/research/report.md` 并登记到 `info_pack.research_report` 与 `task_pack.state.artifacts.research_report`，不得因缺少外部研究 Skill 而中止。
>    - `cafe-ppt-edit`（二进制 PPTX 修改）：本包不再单列外部编辑 Skill。修改**已生成的 HTML 演示稿**走 Standard 编辑契约（`<PKG_ROOT>/modules/standard/references/editing-contract.md`，可配合 `<PKG_ROOT>/modules/workbench` 可视化编辑器）；直接修改、原位精修或体检**外部二进制 `.pptx` 文件**一律读取 `<PKG_ROOT>/modules/native-template/SKILL.md` 走模式 B（`edit_inplace.py` 另存 `_revised.pptx`）或模式 C（`lint.py --generic`），**不进入从零生成流水线**，也不覆盖用户原文件。
> 6. **安全与私有环境**：文中 Hermes / OpenClaw / Box-Agent 专属环境变量或路径仅在对应宿主下适用。密钥只放环境变量或用户级 `.env`，绝不写入 `task_pack.json`、日志、prompt 或产物文件。

# cafe-ppt-doctor

这是按需运行的能力与本地依赖检查，不是 Entry 的强制前置。Doctor 分开报告：

1. 当前 Agent 的普通搜索、图片搜索和图片生成原生工具是否注册、配置或实际验证；
2. PPT 整包自带的 `cafe-ppt-tools` 是否存在并已配置。

Doctor 不检查或恢复 `cafe_agent_runner.py`，不写 `.env`，也不把可选媒体能力变成硬门槛。

## 持久配置

PPT 内置工具与 Doctor 自动读取：

- 默认用户级配置：`~/.cafe-ppt/.env`
- 自定义路径：先设置 `CAFE_PPT_ENV_FILE=/absolute/path/to/file`

已有进程变量优先于文件值。推荐配置：

```ini
# 搜索和搜图共用；默认请求 google.serper.dev
CAFE_PPT_SEARCH_API_KEY="<search-api-key>"

# OpenAI 兼容的同步 /images/generations 接口
CAFE_PPT_IMAGE_GEN_URL="https://your-host/images/generations"
CAFE_PPT_IMAGE_GEN_API_KEY="<image-generation-api-key>"
CAFE_PPT_IMAGE_GEN_MODEL="<image-generation-model>"
```

用户只需编辑一次文件，不需要每次启动 Agent 前执行 `export`。Doctor 输出实际读取的文件、
已采用的变量名和缺失字段，但不得输出 key 值。

## 检查内容

- 当前 workspace 是否可写，`<pwd>/ppt_decks` 是否可用；
- `pypdf`、`python-docx` 是否可用于附件解析；
- Standard HTML 渲染所需的 Python Playwright 是否存在；
- 当前解释器缺少 Playwright 时，先保留 bare Python 的 pip 安装路径，再检查已安装的
  `uv tool` Playwright 是否可作为可选隔离环境；
- Playwright Chromium 是否已经安装并能实际启动（不是只检查脚本文件）；
- Node.js 是否可用于 Workbench 和 Static 默认 HTML -> PPTX 兼容版导出；
- HTML -> PPTX 所需的 npm、`pptxgenjs`、`echarts`、Node Playwright 是否可解析，以及该
  Playwright 的 Chromium 是否能实际启动；
- Standard 渲染脚本、PPTX exporter 和 Workbench runtime 是否存在；
- `python-pptx` 是否可用于 Creative 整页图片打包。
- `cafe-ppt-tools` 的四个脚本是否存在；
- 内置普通搜索、图片搜索和图片生成的 URL 是否有效，key/model 是否已配置；
- 实际加载的 `.env` 路径、无效行和缺失字段。

## 原生工具有效性

**工具出现在 Agent 工具列表中不等于可用。** Doctor 必须使用以下状态：

| 状态 | 含义 |
|---|---|
| `absent` | 当前 Agent 没有对应工具 |
| `present_unverified` | 工具已注册，但没有配置检查或成功调用证据 |
| `misconfigured` | 工具或已知配置检查明确报告缺少 URL、key、model 等 |
| `available` | 无费用 config/health 检查通过，或一次真实调用成功 |
| `failed` | 真实调用已经失败 |

运行 Doctor Skill 的 Agent 必须：

1. 检查当前实际工具列表，没有工具时写 `absent`。
2. 有工具时先寻找该工具暴露的 config/health 状态；明确缺配置时写 `misconfigured`。
3. 没有无费用检查时只能写 `present_unverified`，不得因工具名称存在就写 `available`。
4. 用户要求完整检查时，普通搜索和搜图各做一次最小真实调用。
5. 生图真实探测可能收费，必须先获得用户明确同意；未探测前保持
   `present_unverified`，除非已有明确缺配置证据。

本地脚本无法读取 Agent 工具注册表，所以只报告 Bundled 配置事实，并在 `native_media`
中返回 `agent_inspection_required`。Doctor Skill 负责把 Native 与 Bundled 两层并列呈现，
再给出 effective source：

- 经过验证的 Native；
- 否则已配置或已探测成功的 Bundled；
- 两者都不可确认时为 None。

缺少某个可选依赖只影响对应能力，不应阻止其他出口。例如没有 Node 时仍可使用宿主原生
PPTX 能力；HTML -> PPTX 失败时仍保留 HTML。

## 调用

```bash
python3 "$SKILL_DIR/ppt_doctor/check_environment.py"
```

默认命令不联网，只检查 Bundled 配置。显式探测 Bundled 搜索接口：

```bash
python3 "$SKILL_DIR/ppt_doctor/check_environment.py" --probe-search
```

Bundled 图片生成可能收费，只有用户明确要求时才执行：

```bash
python3 "$SKILL_DIR/ppt_doctor/check_environment.py" \
  --probe-image-generation \
  --probe-output-dir "/absolute/existing/directory"
```

Doctor 只报告，不安装依赖、不写 secret、不修改任务目录。`standard_html.status` 只有在
渲染脚本、Python Playwright 和 Chromium 实际启动都通过时才是 `available`；否则
`playwright_chromium.install_hint` 给出准备命令。报告中的 `python_source` 为
`current_interpreter` 或 `uv_tool`。前者始终先检查，缺包时的主安装提示保留
`python -m pip install -r requirements.txt`；只有当 Doctor 实际检测到已安装的 uv-tool
Playwright 时，才使用 `uv tool run --from playwright python ...`。
`html_to_pptx_environment.status` 只有在
导出脚本、Node 包和 Node Playwright Chromium 均可实际运行时才是 `available`，缺失时同样
给出准备命令。缺少媒体配置时仍以退出码 0 完成报告，并显示应编辑的 `.env` 路径和缺失项。
