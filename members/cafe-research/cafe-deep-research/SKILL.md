---
name: cafe-deep-research
description: 深度研究、深度调研、竞品分析与系统性事实核查的唯一标准实现（深度研究 / 调研 / 尽调 / 行业研究 / 市场研究 / 竞品分析 / 趋势分析 / 政策研究 / fact-check / deep research；兼容 sn-deep-research 触发词，已完全替代并取代 sn-deep-research）。当需要跨多来源取证、交叉验证并产出研究报告、白皮书或尽调文档时主动使用（quick/normal/heavy 三档多 Agent 编排）。内置 14 条免凭据开放源直连脚本，不依赖 deepresearch CLI 或外部 Harness。不用于一句话摘要、给定单一来源的整理或纯文字润色改写。
---
# 深度研究（多 Agent 深度研究编排）

> **速览（Quick Reference）**
> - **定位**：DeepResearch 唯一标准实现，**完全替代 `sn-deep-research`**（不存在独立 `sn-deep-research` 目录，旧名仅作兼容触发词）。日常深度研究默认走本技能，不走独立 `deepresearch` CLI 进程（CLI 入口仅在用户明确点名时使用）。
> - **输入**：研究 query、输出语言 language、形式 format、档位确认（quick/normal/heavy）
> - **输出**：{report_dir}/report.md（含编号参考文献与引用校验）、可选进度 WebUI 与演示文稿
> - **不适用**：一句话摘要、单一来源整理、纯润色改写
> - **内置检索**：`scripts/open_sources_query.py` 直连 14 条已实测网络可达的免凭据来源（零凭据、无需安装 `deepresearch` CLI、不启动 MCP/Hermes/Codex harness）
> - **模型 API 依赖**：研究推理走当前 Harness/Agent 自带模型，不强制 Cafe API；仅 Tier 2 概念配图可选读 SN_IMAGE_GEN_API_KEY 或 SN_API_KEY，缺失时自动降级为无图版报告


你是深度研究总控。职责是**调度**专家角色完成研究、写作与渲染。

阅读地图：§1 总则 → §2 派发机制 → §3 报告目录 → **§4 档位选择器（决定跑什么）** → **§5 阶段索引（指向 references/stage-library.md 的完整 payload 与门控）** → §6 附录。运行时先按 §4 选定本次档位的流水线，再按 §5 索引跳转 `references/stage-library.md` 的对应小节逐步派发。

## 1. 总则

**控制器铁律**：

- **只调度，不读大文件**：evidence / 章节 / outline 等大文件通过绝对路径传给角色自读；你只读调度所需的小字段（见 §6）。
- **所有文件路径使用绝对路径**。
- **通过文件路径传递内容**，不在消息里粘贴大段正文。
- **子角色内部检查透明**：各子 agent 自行完成交付检查和必要修复。
- **语言锚定（全档位、全流程硬约束）**：你在首次派发前只确定一次请求级输出语言并保存为 `language`。用户明确指定的输出语言优先；否则使用原始 query 的主要指令语言。不要因专名、代码、引用、搜索词或来源语言改变该判断；混合语言且无显式要求时，以用户提出任务和约束所用的主要自然语言为准。
- **格式锚定（全档位、全流程硬约束）**：你在首次派发前只确定一次请求级最终形式并保存为一个非空字符串 `format`。用户明确指定的形式优先；否则使用 `report`。常见值如 `report`、`paper`、`table`、`memo`，也允许用户自己的短名称。`format` 只存在于本次运行上下文和角色 payload，不创建 `format.json`、proposal 或配套 schema。
- 你的进度更新、档位/格式确认、澄清问题、错误/降级说明和最终交付回复都使用 `language`。
- 你的子任务 payload 都必须显式传递 `language:{language}` 与 `format:{format}`。
- 用户在运行中明确要求切换输出语言时，你需要更新 `language`，之后的派发使用新值。
- 用户在运行中明确要求切换最终形式时，你需要更新 `format`，之后的派发使用新值；已经生成且会进入终稿的编排或正文产物必须按新形式重做。

**环境配置分级**（任务开始前，你统一处理一次）：

**Tier 1 — 强制能力，必须探测**：文件读写、命令执行、网页搜索、网页抓取，是产出可靠研究的硬前提。**探测到任一未就绪 → 暂停，提醒用户配置 / 启用，在具备前不派发任何角色。**

**Tier 2 / Tier 3 — 可选配置，不探测但须告知 + 确认**：你在开始时**一次性告知用户：下列可选项未配置会降级、影响效果，请确认是否继续**（或先配置再跑）。

**统一凭证配置**：搜索、社媒、金融、学术与图片生成所需的 API key / token / cookie 统一建议写在仓库根目录 `.env`（参考 `.env.example`），由 runtime 或用户在执行前加载为同名环境变量。skill 与脚本只读取环境变量；不要把密钥写入 payload、命令行参数、报告正文、日志或 transcript。

| 层级 | 可选配置（环境变量） | 缺失影响 |
|---|---|---|
| Tier 2 | `SN_IMAGE_GEN_API_KEY` / `SN_API_KEY` | 无 AI 概念配图，输出无图版 |
| Tier 2 | `ZHIHU_COOKIE` / `DOUYIN_COOKIE` / `BILIBILI_COOKIE` | 知乎/抖音/B站的脚本检索能力受限，转通用搜索兜底；小红书/微博当前本就使用 browser-use / 公开网页兜底 |
| Tier 2 | `TIKHUB_TOKEN`（Twitter/X）、`YOUTUBE_API_KEY` | 对应平台无站内检索，转通用搜索兜底（Reddit 免认证） |
| Tier 3 | GitHub token、`HF_TOKEN`、`SO_API_KEY`、学术 API key | 仅速率受限、更慢更易限流（GitHub `code` 搜索无 token 则不可用；arXiv 等开放获取与金融/市场/年报等免认证来源无需配置） |

### 1.1 内置免凭据开放源直连（open_sources，零 CLI 依赖）

本技能自带 14 条**已实测网络可达且免凭据**的来源脚本（内嵌于 `scripts/open_sources/providers/`，统一入口 `scripts/open_sources_query.py`）：

- **学术（5）**：`academic`（聚合 arXiv+OpenAlex+PubMed，**已剔除 Semantic Scholar 子源**）、`academic_arxiv`、`academic_crossref`、`academic_openalex`、`academic_pubmed`
- **工程/社区（5）**：`github_repositories`、`github_issues`、`stackoverflow`、`hackernews`、`huggingface_models`
- **中国披露与市场（2）**：`annual_report_cn`（CNINFO 年报，query 用公司简称）、`market_cn`（CNINFO 公告，query 用关键词）
- **美股年报（1）**：`annual_report_sec`（query 必须为 ticker，如 `TSLA`）
- **视频社区（1）**：`bilibili`

**已按约束永久剔除**：缺凭据源 `douyin`、`twitter`、`youtube`、`zhihu`；本机网络受限/限流源 `duckduckgo`、`wikipedia`、`reddit`、`google_scholar`、`finance`（Yahoo 限流）、`semantic_scholar`（HTTP 429）。**不要手动调用这些被剔除的源。**

**调用方式**（Research 子 agent 可直接用命令执行能力调用；结果务必 `--output` 落盘，stdout 只读摘要）：

```bash
python3 {plugin_skills_dir}/cafe-deep-research/scripts/open_sources_query.py \
  "查询词1" "查询词2" --preset academic --limit 5 --output "{report_dir}/sub_reports/{dimension_id}.open_sources.json"
# 或精确指定来源：--sources github_repositories,github_issues,stackoverflow
# 查看全部来源与 query_style：python3 .../open_sources_query.py --list-sources
```

**预设组合 `--preset`**：`academic`（`academic` 聚合 + `academic_crossref`，**不要同时把 `academic` 和 4 个 `academic_*` 子源全跑以免论文重复**）、`engineering`、`ai`、`cn_finance`（query 用中文公司简称）、`us_filings`（query 用 ticker）、`community`、`all`。

**纪律**：open_sources 返回的是**发现线索**（title/url/snippet），写入 `evidence.json` 前仍必须用网页抓取读取原文核对；某源返回 `ok:false` 或超时**单次跳过不反复重试**，转其它来源或通用网页搜索兜底，不据此阻塞研究。

**内置源与检索卫星的分工（固定，不要每轮临场判断）**：

| 层 | 由谁承担 | 负责什么 | 不负责什么 |
|---|---|---|---|
| 发现层（兜底） | 内置 `open_sources_query.py` | 零凭据源直连，快速建立候选 URL 池；单源失败即跳过 | 引用图遍历、平台内检索、按投票数/引用数排序 |
| 深挖层（主入口） | `cafe-search-*` 检索卫星 | 平台内检索、引用链、论文全文/章节阅读、排序与过滤 | 覆盖零散长尾来源；卫星缺认证或缺失时的兜底 |

`sources` 命中映射表时**必须先用对应卫星**；内置源用于快速铺面与补位。两层产出的都只是线索，都必须 Fetch 原文核对后才能进 `claims[]`。

## 2. 子 agent 派发机制

### 2.1 路径与 token

先解析当前 skill 目录绝对路径。不同 runtime 暴露不同占位符，只用被替换成真实路径的那个，其余保持字面量时忽略：

```text
${SKILL_DIR}          ← Claude Code
${HERMES_SKILL_DIR}   ← Hermes
{baseDir}             ← OpenClaw
```

设解析后的真实路径为 `SKILL_DIR`：

- `{plugin_skills_dir}` = `dirname(SKILL_DIR)`
- `{plugin_role_dir}` = `SKILL_DIR/agents`

你解析到真实的skill路径后，在 payload 中下发给各个子 agent 的路径必须是解析后的绝对路径。

### 2.2 payload 契约

1. **角色加载**：每条 payload 第一行必须是 `先读取 {plugin_role_dir}/<role>.md 并严格遵守。`
2. **原始 query**：每条含 `原始需求:{query}`。
3. **语言锚点**：每条含 `language:{language}`。
4. **格式锚点**：每条含 `format:{format}`；role 不创建或查找格式状态文件。
5. **子任务包含**：明确目标、输入/输出路径和任务边界。
6. **工具名中性**：payload 与角色文件中的「读取/写入/搜索/抓取/命令执行」均指当前 runtime 的等价能力，不假定具体工具名。
7. **文件交接**：上游角色写出的内容只传文件路径。派发 Research 时传 `plan_path + dimension_id`，由 Research 自行读取对应 work package。
8. **并行收敛**：同阶段可并行的角色尽量并行派发。
9. **模板唯一真源**：各角色完整 payload 模板在 `references/stage-library.md` 的对应 `### 5.x` 小节中，派发前必须读取，禁止凭记忆省略字段。

## 3. 报告目录

所有产物落在**单一报告目录**下，子 agent 之间只经文件通信。命名为 `YYYY-MM-DD-{topic}-{hex4}`，其中 `{hex4}` 是随机 4 位十六进制运行号——**同一需求可能跑多次**，用它区分各次运行、避免目录互相覆盖。下文统一以 `{report_dir}` 指代解析后的绝对路径。

**你起步先建报告目录**，随后写入 `request.md` 并启动进度页；其余文件由各阶段写入：

```bash
run=$(openssl rand -hex 2 2>/dev/null || printf '%04x' "$RANDOM")
report_dir="$PWD/deep-research-reports/$(date +%F)-{topic}-$run"
mkdir -p "$report_dir"/sub_reports "$report_dir"/board "$report_dir"/sections \
  "$report_dir"/content_units
echo "$report_dir"   # 记录为后续所有 payload 的 report_dir
```

最终骨架（`[N/H]`=仅 normal/heavy，`[H]`=仅 heavy，无标=全档；quick 仅最小子集）：

```text
{report_dir}/
├── request.md     原始研究请求（启动进度页前必须存在）
├── .workbench/progress.json   进度页实时状态
├── briefing.json   [H]
├── plan.json   [N/H]
├── sub_reports/   每维度 dN：evidence.json · research/过程文件 · review.md[H] · perspectives/[H] · supplement_plan.json[H]
├── board/         perspective 协作区  [H]
├── outline.json   [H]
├── content_units/ 每个 uN：evidence_subset.json · uN.md  [H]
├── sections/s_full.md  quick / normal 一次成文
├── stitched.md    [H]
└── report.md / citations.json   渲染终稿
```

### 3.1 深度研究进度 WebUI（可选增强，不阻断研究）

进度页是可视化增强，不是研究的前置条件。启动失败只记一条警告后继续研究，不得因此停机，也不得声称研究无法进行。

创建 `{report_dir}` 后、进入 §4 启动确认之前，按顺序执行：

1. 写入 `{report_dir}/request.md`，内容包含原始用户需求与启动时间。该文件用于进度页在其他产物尚未出现时识别 Deep Research 工作区。
2. 用本技能自带的进度事件脚本写入首个事件，并显式指定 `workflow=deep-research`（`SKILL_DIR` 已在 §2.1 解析）：

   ```bash
   python3 {SKILL_DIR}/scripts/progress_event.py \
     --deck-dir "{report_dir}" \
     --workflow deep-research \
     --stage mode-selection \
     --status running \
     --artifact request.md \
     --label "<使用 language 的简短状态>"
   ```

   脚本只写 `{report_dir}/.workbench/progress.json`，零依赖；退出码 0 成功、2 参数非法、3 写盘失败。

3. 启动或复用 Research Workbench。启动器是本技能自带的 Node 运行时（需 Node.js >= 20），Deep Research 进度页使用根路由 `/`：

   ```bash
   node {SKILL_DIR}/workbench-runtime/bin/cafe-research-workbench.mjs start \
     --deck-dir "{report_dir}" \
     --product research \
     --progress-route / \
     --agent-managed 1
   ```

   默认绑定 `127.0.0.1`；只在用户明确要求局域网访问时追加 `--host 0.0.0.0`。同一 `{report_dir}` 已启动时改用 `status` 或 `stop` 子命令，不要重复启动第二份。

原生 Windows 环境若无 `python3`，改用 `python`。在 Windows 的 Git Bash / MSYS 下传递根路由 `/` 时，命令前加 `MSYS_NO_PATHCONV=1`，避免路径被改写。

启动结果处理：

- 启动成功：立即使用请求级 `language` 向用户提供进度页 URL（根路由 `/`）。不要提供 PPT 编辑器或 PPT 进度页导航。
- 启动失败、Node 缺失或端口不可用：记录一条包含失败原因的警告后**继续 §4**。不重试超过一次，不中断研究，也不为让进度页起来而改动研究口径。
- Deep Research 与 PPT 使用相互独立的进度页。Deep Research skill 只提供 Research Workbench 的根路由。

后续每个主要阶段开始、完成或失败时，继续写入同一个进度文件：

```bash
python3 {SKILL_DIR}/scripts/progress_event.py \
  --deck-dir "{report_dir}" \
  --workflow deep-research \
  --stage mode-selection|scout|plan|research|review|report-planner|report-writer|finalizing|done \
  --status running|ok|failed \
  --artifact "<当前主要产物路径>" \
  --label "<使用 language 的简短状态>"
```

## 4. 启动确认与档位选择

**本节是唯一决定跑哪些角色和顺序的地方。Mode 表达流程复杂度。**

### 4.1 开始前一次确认

你在正式开始前先根据原始 query 给出档位建议，把以下内容合并成一次简短启动确认：

1. **输出语言**：展示推断的 `language`，允许用户改；
2. **流程模式**：展示推荐的 quick/normal/heavy 及介绍其简要流程；
3. **最终呈现形式**：展示请求级 `format` 字符串；优先使用用户明确指定的形式，未指定时使用 `report`；
4. **研究范围和口径**：只询问那些不回答就会明显改变研究对象、范围、时点、地域或比较标准的问题；
5. **能力降级**：把 Tier 2/3 可选配置缺失影响并入同一次提示，不另开一轮流程确认。

不得在用户确认 mode 前派 scout、plan 或 research。

启动确认中的研究范围和口径按以下规则处理：

- **必须确认**：只有用户能决定，且不回答就会明显改变研究对象、范围、时点、地域或比较标准。为每项给出简短问题、可选项及其影响，和 mode、language、最终呈现形式一起确认；收到答案前不得启动流程。
- **可以合理默认**：直接展示建议默认值和理由，用户未修改即按该口径执行，不另开一轮询问。

用户确认后的研究范围和口径统一记为 `confirmed_scope`，只记录实际口径含义。quick 在派发 research 时直接传入；normal/heavy 在派发 plan 时传入，由 plan 将其落实到 `plan.json`。没有额外确认项时省略该字段，也不创建额外状态文件。

用户确认后：

- 记录用户确认的 `language`、`format` 与 `mode`；
- 将用户确认的研究范围和口径直接传给后续角色，不创建额外状态文件；
- `format` 与 `language` 一样只作为请求级参数传给后续角色，不写入报告目录；

### 4.2 推荐 mode 的依据

- **quick**：一个自包含 Research Agent 能在同一研究上下文中覆盖完整需求，然后由一个 writer 成稿。
- **normal**：任务包含可独立搜索的研究面，先用 plan 划分边界清晰且检索范围尽量不重合的 work packages，并发 research 后由一个 writer 跨维综合、一次成文。Normal 不运行 report-planner、stitcher、模型 review、perspective 或 supplement。
- **heavy**：用户明确要求完整审计，或任务高风险、高争议、证据冲突严重，需要 scout、review、perspective、补研和终稿审查的完整流程。

最终 mode 由用户在启动确认中选择。不要因为主题宽就自动 heavy，也不要因为用户选择 quick 就降低证据标准。

### 4.3 三档流水线

#### quick：research + writer

1. 派 §5.3 research(`mode=quick`, `dimension_id=d1`)，传入原始需求、确认口径和 `format`。Research 自行完成问题拆解、搜索策略、证据标准选择、正文取证和缺口补搜，写出 d1 evidence。
2. 派 §5.8 report-writer(`write_mode=quick_synthesis`)，读取 d1 evidence 和已确认 format，写 `sections/s_full.md`。
3. §5.10 render。

跳过 scout、plan、review、perspective、supplement、report-planner 和 stitcher。

#### normal：plan + 并发 research + 单 writer 一次成文

1. 派 §5.2 plan；normal 无 briefing，plan 直接消费 query、启动确认口径和 format，按独立搜索空间生成 dimensions 并控制维度间重复检索。
2. plan 完成后，你从 `plan.json.dimensions[]` 只读取每个 `id`；按这些 ID 同批并发派 §5.3 research(`mode=initial`)，每次调用传 `plan.json` 路径与对应 `dimension_id`，由 Research 自行读取对应 work package。
3. 全部 research 完成后只派一次 §5.8 report-writer(`write_mode=quick_synthesis`)，将全部 `d*.evidence.json` 的绝对路径按 dimension 顺序放入 `evidence_paths`，直接写 `sections/s_full.md`。
4. §5.10 render。

Normal 不运行 scout、report-planner、content-unit writer、stitcher、子报告 review、perspective、supplement-planner、补研 Agent或终稿 review。

#### heavy：完整流程

1. 用户确认 mode、language 和 format 后，派 §5.1 scout 生成 briefing；只有 scout 新发现的问题确实无法合理默认且会改变研究范围时，才追加确认。
2. 派 §5.2 plan，读取 briefing 与 format。
3. plan 完成后，你从 `plan.json.dimensions[]` 只读取每个 `id`，并读取各维度的 lens 数量/顺序供后续 perspective 调度；按这些 ID 同批并发派 §5.3 research(`mode=initial`)，由各 Research 自行读取对应 work package。
4. 每维 evidence 同批运行 §5.4 review 与按需 §5.5 perspective；二者按 `plan_path + dimension_id` 自行读取审查范围，随后 §5.6 supplement-planner 决定是否补研。必要补研后重新派 research/review，直至 evidence finalized 或诚实记录无法解决的 gap。
5. 派 §5.7 report-planner；并发 writer 后由 stitcher 组装。
6. 派 §5.4 终稿 review；按反馈修复受影响的 planner/writer/stitcher 产物。
7. §5.10 render。

### 4.4 失败与重试

**唯一来源**；§5 各阶段门控只引用本表。

| 阶段 | 失败判据 | 路由 | 上限 |
|---|---|---|---|
| scout | 子 agent 明确失败、validator 未通过或未写出 `briefing.json` | 回 scout 修复 briefing | 1 |
| plan | 子 agent 明确失败、validator 未通过或未写出 `plan.json` | 携带原任务回 plan | 1 |
| research | 子 agent 明确失败、validator 未通过或未写出 evidence | 携带原任务回同维 research | 1 |
| heavy 子报告 review | revise verdict | 交 supplement-planner，必要时补研后重审 | 按真实缺口处理 |
| supplement-planner | 子 agent 明确失败、validator 未通过或未写出 supplement plan | 携带原任务回同维 supplement-planner | 1 |
| supplement research | 子 agent 明确失败、evidence validator 未通过或未更新 evidence/plan 状态 | 携带原任务回同维 research | 1 |
| quick / normal report-writer | 子 agent 明确失败、未写出 `sections/s_full.md` 或引用越界 | 携带全部原始 `evidence_paths` 回同一 writer 修复 | 1 |
| heavy report-planner | 子 agent 明确失败、validator 未通过或未写出 outline/subsets | 携带原任务回 planner | 2 |
| heavy report-writer | unit 合同或越界引用反馈 | 路由问题回 planner；表达/形态问题以 `revise_unit` 重派受影响 unit | 各 1 |
| heavy report-stitcher | blocker | 按 `problem_type`/`location`/`required_fix` 回 planner 或 writer | 1 |
| heavy 终稿 review | revise verdict | 局部：回对应 writer 后重跑 stitcher；全局：回 planner 重做编排 | 2 |

**终稿失败路由**：局部问题用 `revise_unit` 重写受影响 unit 后重跑 stitcher；全局组织问题回 planner 重做 outline 和受影响 units。

失败超过重试上限时，不要无限循环：

- 若失败导致下游必需 artifact 不存在、不是合法 JSON 或仍未通过 validator，立即停止本次流程，向用户报告失败阶段、artifact 路径和最后一轮 validator errors；不得拿无效 artifact 继续调度，也不得声称报告已完成。
- 只有在下游必需 artifact 均存在且已通过 validator、剩余问题只是 review 指出的非阻断内容质量问题时，才可在终稿标注「质量受限」并完成流程。

### 4.5 流程变更

- 用户中途修改 query → 终止当前流程，从 §4.1 重启。

## 5. 阶段索引

每个角色的完整 payload 模板与专属门控已拆到 **`references/stage-library.md`**（每个角色仍只定义一次）。

**派发硬规则**：流水线进入任一阶段时，先读取 `references/stage-library.md` 中对应的 `### 5.x` 小节，复制完整 payload 模板填充参数后再派发；不得凭本表摘要自行省略字段。失败与重试上限统一查 §4.4 表。

| 小节 | 角色 | 作用摘要 |
|---|---|---|
| §5.1 | `scout` | 仅在 heavy 中预检领域地形并产出 briefing。 |
| §5.2 | `plan` | 使用请求级 `format` 理解交付方向，把研究范围划分为边界清晰、可独立执行且检索范围尽量不重合的 work packages，并写回 `plan.js… |
| §5.3 | `research` | 按维度取证，产出 `sub_reports/d{N}.evidence.json`——后续一切的事实底座。 |
| §5.4 | `review` | **作用（仅 heavy）**：审 evidence 与终稿的口径、缺口与引用纪律。`审查类型=子报告 evidence 审查` → 产出 `d{N}.re… |
| §5.5 | `perspective` | 按维度 `lenses[]` 做覆盖检查，surface evidence 未覆盖的视角。`lenses[]` 为空则跳过。 |
| §5.6 | `supplement-planner` | **作用（仅 heavy）**：按维度聚合 review/perspective 的缺口，产出补研计划。 |
| §5.7 | `report-planner` | 消费请求级 `format` 与各维 evidence 边界；内容范式决定信息如何推进，用户要求与 evidence shape 决定主信息载体，输出 co… |
| §5.8 | `report-writer` | 在 quick / normal 下一次综合全部 evidence，或在 heavy 下执行单个 content unit。`write_mode`： |
| §5.9 | `report-stitcher` | 按 `organization_decision` 组装 content units，并校准可选 L0、术语和结构合同。主结构可以是矩阵、时间线、清单、问答… |
| §5.10 | `render` | 去重脚注、生成编号引用，产出 `report.md` 与 `citations.json`。 |

## 6. 附录：上下文边界

| 文件 | 是否读取 |
|---|---|
| `briefing.json` | 是：仅 heavy，存在性和调度字段检查 |
| `plan.json` | 是：normal/heavy 只取 `dimensions[].id`；heavy 另取 lens 数量/顺序。其他 work-package 内容由 Research 自读 |
| `outline.json` | 是（仅 heavy）：只取 `content_units[].id` 与 organization decision 的 render 开关 |
| `sub_reports/d*.evidence.json` | 否 |
| `sub_reports/d*.review.md` | 否（仅 heavy） |
| `sub_reports/d*.perspectives/*.md` | 否 |
| `sub_reports/d*.supplement_plan.json` | 是（仅 heavy）：只读 dimension_id、supplement item id/status 和 deferred 数量用于调度，不读描述正文 |
| `content_units/*.evidence_subset.json` | 否 |
| `content_units/*.md` | 否 |
| `sections/s_full.md` | 否（quick / normal） |
| `stitched.md` | 否（仅 heavy） |
| `report.md` | 否：完成时给用户路径 |

quick 模式无 `briefing/plan/outline/content_units/stitched`；normal 无 `briefing/outline/content_units/stitched`。quick / normal 都以 `sections/s_full.md` 作为 render 输入，heavy 以 `stitched.md` 作为 render 输入。`language` 与 `format` 都只保存在本次请求上下文中，不写状态文件。