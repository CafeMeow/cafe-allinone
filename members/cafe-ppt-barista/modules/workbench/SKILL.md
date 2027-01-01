---
name: cafe-ppt-barista-internal-workbench
description: Internal module (workbench) of Cafe-PPT-Barista. Do not trigger standalone; load via the cafe-ppt-barista root SKILL.md.
---

> **【Cafe-PPT-Barista 内部模块运行契约 — 优先级高于本文其他入口 / 触发说明】**
>
> 本文件是开源 Skill **Cafe-PPT-Barista**（中文名：PPT 工作台）的内部执行模块，9 个模块已合并为一个独立 Skill 包，**不对外单独注册**。
>
> 1. **路径根定义（执行时必须换算为当前真实绝对路径，禁止照抄尖括号占位符）**：
>    - `<PKG_ROOT>`：本 Skill 包根目录，即包含主 `SKILL.md` 与 `modules/` 文件夹的绝对路径（本文件位于 `<PKG_ROOT>/modules/workbench/SKILL.md`，由此向上三级即为包根）。
>    - 本文出现的 `SKILL_ROOT` / `SKILL_DIR` / `ENTRY_SKILL_ROOT` 未特别说明时，指**当前模块目录** `<PKG_ROOT>/modules/workbench`（若上下文明确指其他模块，则指对应模块目录）。调用脚本必须使用其绝对路径。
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

# cafe-ppt-workbench

Start or reuse the AI PPT editing WebUI for an existing HTML slide deck. The
helper prefers Hermes/canvas/port-forward URLs when available. Without a
forwarded URL, native hosts bind to localhost by default, while Docker/WSL bind
to `0.0.0.0` so remote users can reach the WebUI through the host network.

## Use Cases

- The user already generated a deck and asks to open the WebUI/editor/workbench.
- The user provides a `deck_dir` containing `task_pack.json`,
  `slides/slide_NN.html`, `pages/page_NNN.html`, or a root-level HTML deck.
- The user says to inspect or edit previously generated slides without regenerating them.

## Hard Rules

1. Do not run `cafe-ppt-entry`, `cafe-ppt-standard`, `page-html`, `batch-page-html`, or `export`.
2. Do not edit slide files directly. The WebUI handles user-visible editing.
3. If `deck_dir` is missing, auto-detect only under `$(pwd)/ppt_decks`.
   Other roots are considered only when the caller explicitly passes
   `--search-root`; never scan home folders by default.
4. If no usable deck is found, ask the user for the absolute `deck_dir`.
5. Workbench startup is best-effort. If it skips or fails, report the reason and do not attempt generation as a fallback.
6. Prefer a forwarded/canvas URL over localhost when the user may be on SSH, IM, or another remote device.
7. When launched from the unified PPT flow, use the exact absolute
   `task_pack.deck_dir`; opening the Workbench must not create or switch tasks.
8. Treat `task_pack.json` as progress/resume state and `outline.md` as the
   user-editable Story. Existing runtime builds may expose only part of these
   artifacts; report compatibility gaps instead of regenerating the deck.

## Invocation

Use the helper directly:

```bash
python3 $SKILL_DIR/scripts/open_workbench.py --deck-dir "<deck_dir>" --agent-session-id "${HERMES_SESSION_KEY:-}"
```

On native Windows where `python3` is unavailable:

```bash
python $SKILL_DIR/scripts/open_workbench.py --deck-dir "<deck_dir>" --agent-session-id "%HERMES_SESSION_KEY%"
```

If the user did not provide a deck path, let the helper auto-detect:

```bash
python3 $SKILL_DIR/scripts/open_workbench.py --agent-session-id "${HERMES_SESSION_KEY:-}"
```

Pass same-session bridge details when available:

```bash
python3 $SKILL_DIR/scripts/open_workbench.py \
  --deck-dir "<deck_dir>" \
  --agent-session-id "${HERMES_SESSION_KEY:-}" \
  --agent-managed 1 \
  --agent-provider hermes \
  --agent-transport gateway \
  --webui-base-url "${HERMES_WEBUI_BASE_URL:-}" \
  --gateway-base-url "${HERMES_GATEWAY_BASE_URL:-}"
```

`--agent-transport` may be omitted: the helper auto-selects `gateway` when the
Hermes Gateway endpoint and key resolve (environment or Hermes `.env` files),
then `webui` / `acp` / `rest` when only those details exist. Explicit flags and
`WORKBENCH_AGENT_TRANSPORT` always win. With no resolvable bridge the bottom
chat stays read-only by design.

For non-Hermes interactive providers, pass structured bridge details instead of
scraping CLI/TUI output:

```bash
python3 $SKILL_DIR/scripts/open_workbench.py \
  --deck-dir "<deck_dir>" \
  --agent-managed 1 \
  --agent-provider openclaw \
  --agent-transport rest \
  --agent-base-url "${WORKBENCH_AGENT_BASE_URL:-}" \
  --agent-api-key "${WORKBENCH_AGENT_API_KEY:-}"

python3 $SKILL_DIR/scripts/open_workbench.py \
  --deck-dir "<deck_dir>" \
  --agent-managed 1 \
  --agent-provider codex \
  --agent-transport acp \
  --acp-command "${WORKBENCH_ACP_COMMAND:-codex-acp}"

python3 $SKILL_DIR/scripts/open_workbench.py \
  --deck-dir "<deck_dir>" \
  --agent-managed 1 \
  --agent-provider box-agent \
  --agent-transport acp \
  --acp-command "${WORKBENCH_ACP_COMMAND:-${BOX_AGENT_ACP_COMMAND:-box-agent-acp}}"
```

When this helper runs inside Box Agent, the exported `BOX_AGENT_PYTHON` or
`BOX_AGENT_SKILL_TOOLS_ROOT` environment automatically selects `box-agent`,
`acp`, and the installed `box-agent-acp` command. Explicit
`WORKBENCH_AGENT_*` flags or environment variables still take precedence.

For WorkBuddy, pass `--agent-provider workbuddy` only as provider identity. Tell
the user clearly that WorkBuddy currently has no supported API or ACP interface
for the interactive workbench bridge, so the WebUI can show WorkBuddy status but
cannot send bottom-chat modification turns back to WorkBuddy.

## CLI Subcommands (direct launch fallback)

When bypassing `open_workbench.py` and invoking the workbench launcher directly, use subcommands:

```bash
node <launcher> start   --deck-dir "<path>" [--port 0] [--agent-managed]
node <launcher> status  --deck-dir "<path>"
node <launcher> stop    --deck-dir "<path>"
```

The old argument-only form (no subcommand) is **deprecated** — it will print a usage error.

**Restart pitfall:** `start` silently **reuses** an existing server instance for the same `deck-dir` (response contains `"reused": true`). If you updated the workbench code, you MUST run `stop` first, then `start` — otherwise the old process keeps serving stale code:

```bash
node <launcher> stop  --deck-dir "<path>"
node <launcher> start --deck-dir "<path>" --port 0
```

## Bind Host

The workbench resolves its bind address from `--host` CLI flag → `WORKBENCH_HOST` env var → default `127.0.0.1`. When the user needs remote/LAN access, set `WORKBENCH_HOST=0.0.0.0`:

```bash
export WORKBENCH_HOST=0.0.0.0
node <launcher> start --deck-dir "<path>" --port 0
```

The response `url` field will then show the LAN IP instead of `127.0.0.1`.

## Output Handling

Parse the single JSON line from stdout.

When `status == "ok"`, echo the returned `editor_url`, `public_url`, or `workbench.editorUrl` for existing-deck editing requests. The helper may also return `generation_url`; that URL is the generation progress page at `/progress`, while the editor is `/editor`.

```text
PPT 编辑工作台已启动：<editor_url>
```

If `workbench.reused == true`, say it reused the existing server.

If `bind_host` is `0.0.0.0`, the URL is a Docker/WSL LAN fallback. Tell the user it must be reachable from their device/network; if not, ask them to provide a Hermes/canvas/port-forward URL and rerun with `--public-url`, or an explicit bind host with `--host`.

When `status == "skipped"` or `status == "failed"`, echo the `reason` field. If `reason == "nodejs_missing"`, ask whether the user wants NodeJS/dependencies installed; if they decline, do not open the WebUI. Ask for a valid `deck_dir` only if the reason says no deck was found.

## Environment

The helper locates the editor launcher in this order:

1. `PPT_WORKBENCH_CLI`
2. `PPT_WORKBENCH_CLI`
3. The runtime packaged beside this Skill
4. The nearest `src/ppt-editor` source checkout or packaged release in the current worktree
5. Common `~/Repository/ppt-editor` fallbacks

The helper does not build the editor during an end-user launch. Packaged Skills
must include `workbench-runtime`; source checkouts must build `src/ppt-editor`
explicitly before using its launcher. The repository-level `webui/` directory
is a separate product and is not a launcher fallback for this Skill.

Remote URL discovery order:

1. Explicit `--public-url`
2. `WORKBENCH_PUBLIC_URL`, `HERMES_WORKBENCH_PUBLIC_URL`
3. Hermes/canvas/forwarding env vars such as `HERMES_CANVAS_URL`, `HERMES_PORT_FORWARD_URL`, `CANVAS_URL`, `PORT_FORWARD_URL`, `TUNNEL_URL`
4. Codespaces/Gitpod URL patterns
5. Localhost on native hosts, or LAN fallback from the machine's non-loopback IPv4 address on Docker/WSL

## Gateway Auth Setup

For writable interactive agent bridging (chat panel in workbench), Hermes keeps
using the existing WebUI/Gateway protocol. OpenClaw should be exposed through a
Gateway/REST-compatible HTTP endpoint. Codex, Claude Code, and Box Agent should
use ACP JSON-RPC adapters, configured with `--acp-command` or
`WORKBENCH_ACP_COMMAND`. Box Agent defaults to its installed `box-agent-acp`
entry point.
Never parse provider CLI/TUI output for chat synchronization.

For writable Hermes Gateway bridging, the Gateway API server and workbench must
authenticate with matching API keys.

Key env vars:

| Variable | Set By | Value |
|----------|--------|-------|
| `API_SERVER_KEY` | Gateway (.env) | Shared secret |
| `WORKBENCH_GATEWAY_API_KEY` | Workbench env | Same as `API_SERVER_KEY`; preferred explicit bridge key |
| `HERMES_GATEWAY_BASE_URL` | Workbench env | `http://127.0.0.1:8642` |
| `WORKBENCH_AGENT_PROVIDER` | Workbench env | `hermes`, `openclaw`, `codex`, `claude-code`, `box-agent`, or `workbuddy` |
| `WORKBENCH_AGENT_TRANSPORT` | Workbench env | `webui`, `gateway`, `rest`, or `acp` |
| `WORKBENCH_AGENT_BASE_URL` | Workbench env | OpenClaw/Gateway REST endpoint |
| `WORKBENCH_AGENT_API_KEY` | Workbench env | REST provider bearer token |
| `WORKBENCH_ACP_COMMAND` | Workbench env | ACP adapter command, e.g. `codex-acp` |
| `BOX_AGENT_ACP_COMMAND` | Box Agent / Workbench env | Optional override for the default `box-agent-acp` adapter command |

Quick steps:
- Gateway: set `API_SERVER_KEY` in `.env`, restart gateway
- Workbench: set `WORKBENCH_GATEWAY_API_KEY` to same value, set `HERMES_GATEWAY_BASE_URL=http://127.0.0.1:8642`
- If no explicit bridge key is set, the Node relay falls back to `API_SERVER_KEY`, `HERMES_GATEWAY_API_KEY`, then backend-only `AI_GATEWAY_API_KEY` (`ppt-editor-dev` by default). Prefer the explicit bridge key for custom/shared gateways.

## Progress Echo

Always send a short progress message before and after the helper:

| When | Example |
|---|---|
| Before helper | `正在启动 PPT 预览工作台，不会重新生成幻灯片...` |
| Success | `PPT 编辑工作台已启动：http://127.0.0.1:18087` |
| Generation progress URL available | `生成进度工作台：http://127.0.0.1:18087/progress` |
| Skip/failure | `PPT 工作台未启动：<reason>` |
