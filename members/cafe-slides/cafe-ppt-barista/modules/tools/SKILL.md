---
name: cafe-ppt-barista-internal-tools
description: Internal module (tools) of Cafe-PPT-Barista. Do not trigger standalone; load via the cafe-ppt-barista root SKILL.md.
---

> **【Cafe-PPT-Barista 内部模块运行契约 — 优先级高于本文其他入口 / 触发说明】**
>
> 本文件是开源 Skill **Cafe-PPT-Barista**（中文名：PPT 工作台）的内部执行模块，9 个模块已合并为一个独立 Skill 包，**不对外单独注册**。
>
> 1. **路径根定义（执行时必须换算为当前真实绝对路径，禁止照抄尖括号占位符）**：
>    - `<PKG_ROOT>`：本 Skill 包根目录，即包含主 `SKILL.md` 与 `modules/` 文件夹的绝对路径（本文件位于 `<PKG_ROOT>/modules/tools/SKILL.md`，由此向上三级即为包根）。
>    - 本文出现的 `SKILL_ROOT` / `SKILL_DIR` / `ENTRY_SKILL_ROOT` 未特别说明时，指**当前模块目录** `<PKG_ROOT>/modules/tools`（若上下文明确指其他模块，则指对应模块目录）。调用脚本必须使用其绝对路径。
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

# cafe-ppt-tools

这是 PPT Skill 整包自带的备用工具，不是独立内容生产流程。调用前先读
`references/capability-policy.md`。宿主 Agent 的等价原生工具始终优先；只有原生能力
不存在或一次实际调用确认不可用时，才调用这里的脚本。

## 持久配置

四个脚本每次启动都会自动加载一个用户级 `.env`：

1. 设置了 `CAFE_PPT_ENV_FILE` 时读取该文件；
2. 未设置时默认读取 `~/.cafe-ppt/.env`。

已有进程环境变量优先，`.env` 只补充缺失项。不要把 secret 写进 Skill 目录、workspace、
命令行、prompt 或 task pack。完整模板和缺失项检查通过 `cafe-ppt-doctor` 查看。

## 普通搜索

```bash
python3 "$PPT_TOOLS_DIR/scripts/web_search.py" "QUERY" --num 10
```

配置：

- URL：`CAFE_PPT_WEB_SEARCH_URL`；否则
  `CAFE_PPT_SEARCH_BASE_URL` / `SERPER_BASE_URL` 加 `/search`。
- Key：`CAFE_PPT_WEB_SEARCH_API_KEY` -> `CAFE_PPT_SEARCH_API_KEY` ->
  `SERPER_API_KEY`。

## 图片搜索与下载

```bash
python3 "$PPT_TOOLS_DIR/scripts/image_search.py" "QUERY" --num 10

python3 "$PPT_TOOLS_DIR/scripts/fetch_image.py" \
  "https://example.com/image.png" \
  --deck-dir "$DECK_DIR" \
  --output "assets/image.png" \
  --referer "https://example.com/source-page"
```

图片搜索配置：

- URL：`CAFE_PPT_IMAGE_SEARCH_URL`；否则
  `CAFE_PPT_SEARCH_BASE_URL` / `SERPER_BASE_URL` 加 `/images`。
- Key：`CAFE_PPT_IMAGE_SEARCH_API_KEY` -> `CAFE_PPT_SEARCH_API_KEY` ->
  `SERPER_API_KEY`。

先根据搜索元数据选择候选，再下载选中的图片。不得把远程 URL 直接留在最终 deck。

## 图片生成

```bash
python3 "$PPT_TOOLS_DIR/scripts/image_generate.py" \
  --prompt-file "$DECK_DIR/pages/page_001.prompt.txt" \
  --deck-dir "$DECK_DIR" \
  --output "pages/page_001.png" \
  --size "2752x1536"
```

配置：

- URL：`CAFE_PPT_IMAGE_GEN_URL`；否则
  `CAFE_PPT_IMAGE_GEN_BASE_URL` / `CAFE_PPT_BASE_URL` 加 `/images/generations`。
- Key：`CAFE_PPT_IMAGE_GEN_API_KEY` -> `CAFE_PPT_API_KEY`。
- Model：`CAFE_PPT_IMAGE_GEN_MODEL`。

只支持 OpenAI 兼容的同步 `POST /images/generations` 协议，响应可以是
`data[].url` 或 `data[].b64_json`。不在这里扩展其他 provider。

## 输出与失败

- 成功输出单行 JSON，`status` 为 `ok`。
- 缺少配置输出 `status=unavailable`，退出码为 2。
- 请求或落盘失败输出 `status=failed`，退出码为 1。
- 所有图片只能写入调用方给定的绝对 `DECK_DIR` 内。
- Key 不通过命令行传递，不写入输出、日志、task pack 或 deck 文件。
- 同一能力调用失败后不循环重试；由调用 Skill 按 policy 继续无工具路径。
