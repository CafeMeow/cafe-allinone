# 阶段库完整定义（references/stage-library.md）

> 本文件由 `SKILL.md` 的 §5 拆出（渐进式披露）。控制器派发任何角色前，必须先读取本文件对应的 `### 5.x` 小节，严格按其中的 payload 模板与门控执行，不得只凭索引摘要拼 payload。
> 文中出现的 `§1`–`§4`、`§6` 编号章节引用均指主文件 `../SKILL.md` 的对应章节；payload 内的 `{plugin_skills_dir}` 等绝对路径占位符用法不变。

### 5.1 scout

**作用**：仅在 heavy 中预检领域地形并产出 briefing。

```text
先读取 {plugin_role_dir}/scout.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}
report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
schema_path:{plugin_skills_dir}/cafe-deep-research/schemas/briefing.schema.md
validator_path:{plugin_skills_dir}/cafe-deep-research/scripts/validate_briefing.py
mode:heavy

请按 scout agent 契约写入：
- {report_dir}/briefing.json
```

**门控**：Scout 必须汇报 `validation_ok:true`。之后你只读取 `briefing.json` 的调度所需字段。研究范围和口径已在启动时确认；只有 scout 新发现的问题确实无法合理默认且会改变研究范围时，才追加询问。

### 5.2 plan

**作用**：使用请求级 `format` 理解交付方向，把研究范围划分为边界清晰、可独立执行且检索范围尽量不重合的 work packages，并写回 `plan.json.mode`。

```text
先读取 {plugin_role_dir}/plan.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}
report_dir:{report_dir 绝对路径}
plan_schema_path:{plugin_skills_dir}/cafe-deep-research/schemas/plan.schema.md
plan_validator_path:{plugin_skills_dir}/cafe-deep-research/scripts/validate_plan.py
mode:{最终确定的 mode}
confirmed_scope:{用户确认后的实际研究范围和口径}  # 有额外确认时加入，否则省略

请按 plan agent 契约划分可独立执行的搜索空间，合并高度重合的取证范围并明确 scope owner；完成 lenses 规划，只输出：
- {report_dir}/plan.json
```

heavy 追加 `briefing_path:{report_dir}/briefing.json`。

**调度读取**：角色完成后，你从 `plan.json.dimensions[]` 只读取各维度的 `id`；heavy 另读各维度的 lens 数量和顺序用于调度 perspective。`dimension_id` 必须直接来自 plan，不得自行分配、改写或重编号。不要读取或转抄 dimension 的其他内容字段。

### 5.3 research

**作用**：按维度取证，产出 `sub_reports/d{N}.evidence.json`——后续一切的事实底座。

**payload `mode`**：`initial`（normal/heavy 初始研究）/ `supplement`（补研）/ `quick`。initial/supplement 只传 `plan_path + dimension_id`，其中 `dimension_id` 必须来自 `plan.json.dimensions[].id`；Research 再从 plan 读取对应完整 work package。quick 没有 plan，由 Research 根据原始需求、确认口径和 format 自行确定研究问题与证据标准。normal/heavy 的全部 dimensions 均可同批启动。

```text
先读取 {plugin_role_dir}/research.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}
mode:{initial|supplement|quick}

report_dir:{report_dir 绝对路径}
dimension_id:{dimension_id}
plugin_skills_dir:{plugin_skills_dir}
plan_path:{report_dir}/plan.json                 # initial/supplement；quick 省略
confirmed_scope:{用户确认后的实际研究范围和口径}  # quick 有额外确认时加入，否则省略

来源纪律:搜索入口按 sources category 选择对应相关的 skill；source.url 写原始 URL。可并行调用本技能内置免凭据直连脚本 python3 {plugin_skills_dir}/cafe-deep-research/scripts/open_sources_query.py（--preset 或 --sources 指定，--output 落盘到 {report_dir}/sub_reports/ 下，单源失败单次跳过；返回线索须 Fetch 原文核对后方可写入 evidence）。

schema_path:{plugin_skills_dir}/cafe-deep-research/schemas/evidence.schema.md
output_path:{report_dir}/sub_reports/{dimension_id}.evidence.json
```

initial/supplement 下，Research 按 `dimension_id` 从 plan 读取 `name/description/key_questions/focus/sources/depth/time_sensitivity/scope_ownership`。你不展开这些字段。

**supplement 模式差异**：`mode: supplement`，并追加 `existing_evidence_path:{report_dir}/sub_reports/{dimension_id}.evidence.json` 与 `supplement_plan_path:{report_dir}/sub_reports/{dimension_id}.supplement_plan.json`。维度级来源、depth 和时效要求从 `plan.json` 读取，逐条更细来源以 `supplement_plan.json` 的 `suggested_sources` 为准。

**quick 派发纪律**：quick 省略 `plan_path`，固定 `dimension_id=d1`。Research 自行拆解研究问题并生成内部 `kq1/kq2/…`，自行选择 sources、depth、时效窗口与 scope。不得把 quick 改写成单来源、单轮搜索、固定 query 数或 skim；证据要求按问题本身确定。

**门控**：失败处理见 §4.4。

### 5.4 review（子报告 / 终稿 共用此角色）

**作用（仅 heavy）**：审 evidence 与终稿的口径、缺口与引用纪律。`审查类型=子报告 evidence 审查` → 产出 `d{N}.review.md` 供 supplement-planner 聚合；`审查类型=终稿 review` → 检查整体逻辑、引用纪律、冲突/gap surface 与 evidence 边界。

**子报告审查 payload**：

```text
先读取 {plugin_role_dir}/review.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}
审查类型:子报告 evidence 审查

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
dimension_id:{dimension_id}
plan_path:{report_dir}/plan.json
evidence_path:{report_dir}/sub_reports/{dimension_id}.evidence.json
output_path:{report_dir}/sub_reports/{dimension_id}.review.md
```

**终稿审查 payload**：

```text
先读取 {plugin_role_dir}/review.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}
审查类型:终稿 review

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
stitched_path:{report_dir}/stitched.md
outline_path:{report_dir}/outline.json
evidence_paths:
- {report_dir}/sub_reports/d1.evidence.json
- ...
review_paths:
- {report_dir}/sub_reports/d1.review.md
- ...
perspective_glob:{report_dir}/sub_reports/d*.perspectives/*.md   # 仅 heavy；normal 省略

请按 review agent 的终稿审查契约检查整体逻辑、引用纪律、冲突/gap surface 与 evidence 边界。
```

**门控**：见 §4.4。

### 5.5 perspective

**作用**：按维度 `lenses[]` 做覆盖检查，surface evidence 未覆盖的视角。`lenses[]` 为空则跳过。

```text
先读取 {plugin_role_dir}/perspective.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
dimension_id:{dimension_id}
plan_path:{report_dir}/plan.json
lens_id:l{该 dimension 内 1-based 顺序号}

evidence_path:{report_dir}/sub_reports/{dimension_id}.evidence.json
output_path:{report_dir}/sub_reports/{dimension_id}.perspectives/l{同一顺序号}.md
```

### 5.6 supplement-planner

**作用（仅 heavy）**：按维度聚合 review/perspective 的缺口，产出补研计划。

```text
先读取 {plugin_role_dir}/supplement-planner.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
plan_path:{report_dir}/plan.json
target_dimensions:["{dimension_id}"]
schema_path:{plugin_skills_dir}/cafe-deep-research/schemas/supplement_plan.schema.md
validator_path:{plugin_skills_dir}/cafe-deep-research/scripts/validate_supplement_plan.py
output_path:{report_dir}/sub_reports/{dimension_id}.supplement_plan.json
```

**门控**：Supplement Planner 必须在生成工作单后运行 `validate_supplement_plan.py` 并汇报 `validation_ok:true`。你只读该 JSON 的 `dimension_id`、`supplement_items[].id/status` 与 `deferred_items` 数量，并与角色回复的 counts 对照。`supplement_items[]` 为空 → 本维度 evidence 可 finalized；非空且全部为 `pending` → 派 §5.3 research(`mode=supplement`)。补研后 Research 只校验更新后的 evidence，不再调用补研计划 validator；随后你重读工作单 status 并重派 §5.4 子报告 review。完成时不得残留 `pending`；`partial|no_data|out_of_scope` 必须由 research 写入 evidence 的 `writing_context`，且子报告 review 不再要求补研后才可 finalized。

### 5.7 report-planner（仅 heavy）

**作用**：消费请求级 `format` 与各维 evidence 边界；内容范式决定信息如何推进，用户要求与 evidence shape 决定主信息载体，输出 content-unit outline 与 per-unit evidence subsets。不得使用固定范式到载体的配对表。

```text
先读取 {plugin_role_dir}/report-planner.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
briefing_path:{report_dir}/briefing.json          # 仅 heavy；normal 省略
plan_path:{report_dir}/plan.json
evidence_paths:
- {report_dir}/sub_reports/d1.evidence.json
- {report_dir}/sub_reports/d2.evidence.json
- ...
schema_path:{plugin_skills_dir}/cafe-deep-research/schemas/outline.schema.md

output_outline:{report_dir}/outline.json
output_subsets_dir:{report_dir}/content_units/
```

**调度读取**：该角色完成后，你只取 `content_units[].id`、`organization_decision.opening_summary` 与 `organization_decision.toc`，用于调度 writer/render。

### 5.8 report-writer

**作用**：在 quick / normal 下一次综合全部 evidence，或在 heavy 下执行单个 content unit。`write_mode`：

- `write_unit`（heavy）：只读取指定 unit 与自己的 evidence subset。
- `revise_unit`（heavy）：按 stitcher 或 heavy review 的局部反馈覆盖指定 unit。
- `quick_synthesis`（quick / normal）：读取 payload 中全部 `evidence_paths`，按用户需求和已确认 format 输出完整独立成品；不默认压缩成简短回答。

```text
先读取 {plugin_role_dir}/report-writer.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
write_mode:{write_unit|revise_unit|quick_synthesis}

# heavy
content_unit_id:{unit_id}
outline_path:{report_dir}/outline.json
subset_path:{report_dir}/content_units/{unit_id}.evidence_subset.json
output_path:{report_dir}/content_units/{unit_id}.md

# 仅 revise_unit
draft_path:{report_dir}/content_units/{unit_id}.md
revision_instructions:{review/stitcher 的局部修订要求}

# quick / normal（省略 content unit 四项；normal 传全部维度）
evidence_paths:[{report_dir}/sub_reports/d1.evidence.json, ...]
output_path:{report_dir}/sections/s_full.md
```

**门控**：越界引用反馈处理见 §4.4。

### 5.9 report-stitcher（仅 heavy）

**作用**：按 `organization_decision` 组装 content units，并校准可选 L0、术语和结构合同。主结构可以是矩阵、时间线、清单、问答或其他 unit，不强制文章化。

```text
先读取 {plugin_role_dir}/report-stitcher.md 并严格遵守。

原始需求:{query}
language:{language}
format:{format}

report_dir:{report_dir 绝对路径}
plugin_skills_dir:{plugin_skills_dir}
outline_path:{report_dir}/outline.json
content_units_dir:{report_dir}/content_units/
output_path:{report_dir}/stitched.md
```

**门控**：blocker 按 `problem_type`/`location`/`required_fix` 回 planner 或 writer（见 §4.4）。

### 5.10 render（cafe-prepare-citations 脚本）

**作用**：去重脚注、生成编号引用，产出 `report.md` 与 `citations.json`。

```bash
python3 {plugin_skills_dir}/cafe-prepare-citations/scripts/prepare_citations.py \
  --report {输入正文} \
  --evidence {report_dir}/sub_reports/d*.evidence.json \
  [--outline {report_dir}/outline.json] \
  [--no-l0] [--no-toc] \
  --output {report_dir}/report.md
```

| mode | `--report` 输入 | `--outline` |
|---|---|---|
| heavy | `{report_dir}/stitched.md` | 带 |
| normal | `{report_dir}/sections/s_full.md` | 省略 |
| quick | `{report_dir}/sections/s_full.md` | 省略（无 outline.json） |

heavy 的 L0 已由 stitcher 按 `organization_decision.opening_summary` 写入，因此 render 固定传 `--no-l0`，避免再次生成通用摘要。`organization_decision.toc=false` 时同时传 `--no-toc`；为 true 时不传 `--no-toc`，让脚本替换 stitcher 放置的 TOC placeholder。quick / normal 无 outline，由一次成文 writer 自行按 query 与 `format` 确定标题和主体结构；render 不另套摘要或目录默认值。

**门控**（检查 stdout JSON）：

- `orphan_citations` 非空 → 不交付，回 writer/stitcher 修正。
- `claim_id_leakage.unresolved` 非空 → 不交付，回 writer 修正 `[^dN.cM]`。
- `claim_id_leakage.resolved` 非空但 `unresolved` 为空 → 可继续，记录警告。
- 无 orphan / unresolved → 完成。
