---
name: cafe-skill-barista-exam
description: >-
  [包内模块，由 cafe-skill-barista 统一路由调用，不独立对外触发] Skill 动态考试与错题诊断模块：批量对照答题 + 匿名盲评 + rubric 脚本计分，3 子代理起步（只诊断不改稿）。
metadata:
  module_id: "exam"
  origin: "cafe-skill-exam"
  bundled_in: "cafe-skill-barista"
  user_visible: false
---

> **包内模块契约（Barista Module · exam）**：本文件是 `cafe-skill-barista` 的内置模块（源自 `cafe-skill-exam` 精简重构），不独立对外触发。
> 1. 本文件所在目录即模块根目录（记为 `<MOD_DIR>`），主控脚本位于 `<PKG_ROOT>/scripts/barista.py`。
> 2. 主控派单下发的 `workdir` / 参数优先于默认目录；子代理与文件工具名按主控 `SKILL.md` §3 的宿主工具映射表执行。禁止调用外部同名独立 Skill。

# Cafe · Skill 快速考试与诊断（Fast Lane 单流程）

用真实答题对照验证 Skill 好不好使，只诊断不改稿。核心原则：**组间物理隔离、组内一次批量、题干与 rubric 分离、Judge 匿名盲评只判原子项、算分交给脚本**。

## 1. 输入参数与前置拒绝

- 接收：目标 Skill 目录或 `SKILL.md` 路径、`workdir`（默认用主控 `run_dir/exam-work`）、`num_tasks`（默认 5，抽测传 3）、可选 `reuse_baseline`（默认 false）。
- 拒绝：目标路径找不到 `SKILL.md` 时停止并报告缺失路径，不臆造目标内容；用户要求直接改稿时说明本模块只出诊断，建议转主控 P6 产线。

## 2. 执行流程

### Step 1：主会话出题（0 子代理）

1. Read 目标 `SKILL.md`，出 `num_tasks` 道真实用户口吻考题，覆盖 Skill 不同章节与边界判断；每题配 6–10 条二元可判 `rubrics`（只写客观可验证条目，禁写「回答得好」「语气恰当」这类无法判真假的话）。
2. 用文件工具写两份文件：
   - `<workdir>/tasks.json`：严格 `{"tasks":[{"task":"题干...","rubrics":["...","..."]}]}`（供后续 `barista.py export-tests` 直接复用转换）。
   - `<workdir>/questions_only.txt`：**只写编号和题干，不含 rubrics**，防止答题组从评分标准泄题。

### Step 2：组间隔离对照答题（同一条消息并行派出）

1. **Agent A（实验组 · 带 Skill）**：给 `skill_path`（自行 Read）与 `<workdir>/questions_only.txt`。
   - **短产物默认**：单题预期答案 ≤1500 字且无需生成独立代码/工程文件时，只派 **1 个**答题子代理，要求逐题独立作答不串题，把第 `i` 题写入 `<workdir>/with_skill_answers/task_i.md`（共 N 个非空 md）。
   - **长产物自动分流（防止同上下文连写多篇质量塌方）**：若单题预期答案 >1500 字或需生成完整代码文件，把 N 题拆成最多 3 份互斥题段，派 **2–3 个**答题子代理（都在同一条消息并行派出，仍只占 1 个等待波次），每个子代理只答分给自己的题号并写入对应的 `with_skill_answers/task_i.md`。
2. **Agent B（基线组 · 裸模型）**：**只给** `<workdir>/questions_only.txt` 和 `<workdir>/baseline_answers/` 目录路径。**严禁**在 prompt 中出现目标 Skill 的内容、目录路径或文件名。
   - 输出目录拆分方式与 A 组保持一致（若 A 拆了 2–3 个并行代理，B 也按相同题段并行拆 2–3 个，保证组间条件对等），同样写入 `baseline_answers/task_i.md`。
   - 若 `reuse_baseline=true` 且 `<workdir>/baseline_answers/` 已存在且题目未变（核对 `tasks.json` 修改时间早于基线答案或用户确认题目一致），跳过 B 组直接复用缓存。

所有答题子代理回执只回：已写入的文件绝对路径列表 + 题数。回收时主会话检查 `task_1.md` … `task_N.md` 均存在且非空；缺哪个只补派哪个题号的单题代理。

### Step 3：匿名打乱盲评包（脚本执行，零模型调用）

```bash
python "<PKG_ROOT>/scripts/barista.py" blind-prep \
  --group-a "<workdir>/with_skill_answers" \
  --group-b "<workdir>/baseline_answers" \
  --out "<workdir>/blind"
```

生成的 `t1_1.md`、`t1_2.md` 等已逐题随机映射 A/B 位置，映射表存 `<workdir>/blind/key.json`。**严禁把 `key.json` 路径或内容传给 Judge**。

### Step 4：单 Judge 批量盲评（1 个子代理）

派 1 个 Judge 子代理，payload 只给：
- `<workdir>/tasks.json`（含 rubrics）与 `<workdir>/blind/` 目录路径，明确提示**不得打开 `key.json`**，只读 `t*_*.md`。
- 判分指令：对每题 `tN` 读 `tN_1.md` 与 `tN_2.md`，对每条 rubric 分别判断选项 1、选项 2 是否满足（`true`/`false`）。**只输出布尔数组，不算通过率、不写评语、不写报告**。
- 结果直接写入 `<workdir>/judge_verdicts.json`：
  `[{"task":"t1","checks_1":[true,false,...],"checks_2":[true,true,...]}, ...]`
  回执只回文件绝对路径 + 判分题数。
- 失败处理：回执空或文件缺失/JSON 解析失败 → 重派 1 次（指明修复 JSON 格式）；第二次仍失败则由主会话读取匿名文件补判（降级情况写 `skipped_reason`，主会话补判时必须只靠 `t*_*.md` 文件名判分、不先看 `key.json`）。

### Step 5：脚本算分 + 主会话写诊断（0 额外子代理）

1. 脚本还原组别并计算通过率与胜负：
   ```bash
   python "<PKG_ROOT>/scripts/barista.py" blind-score \
     --blind-dir "<workdir>/blind" \
     --verdicts "<workdir>/judge_verdicts.json"
   ```
   结果落盘 `<workdir>/blind/score_summary.json`。输出中 A = `with_skill`，B = `baseline`。
2. 主会话对照失分题的 `with_skill_answers/task_i.md` 与对应 rubric 找根因（主会话不需盲，盲的是 Judge），写 `<workdir>/exam_report.md`：
   - A/B 通过率对比表、净增益百分点、胜/负/平统计；
   - 每道失分题对应的缺失规则或误导性描述与具体修补建议；
   - 结论：当前 Skill 的真实增量体现在哪、是否值得进 P6 盲评进化。
3. 完成即交付报告，**不改目标 Skill 文件**。若主控后续要进 `evolve`，用 `barista.py export-tests --exam-json "<workdir>/tasks.json" --run "<RUN_DIR>"` 复用本考题，不重考出题。

## 3. 反模式（禁写进执行过程）

- 一题派一个答题代理再一题派一个评委，或按 3 个一批串行跑批——禁止退回这种多波次结构（只有 Step 2 长产物分流允许同批并行拆 2–3 个）。
- 把 `rubrics` 发给答题代理，或把 Skill 内容发给基线代理——破坏考试有效性。
- 让 Judge 知道 `with_skill_answers` 路径或 `key.json` 内容——破坏盲评。
- 让 LLM 自行算总分决定胜率——总分一律由 `blind-score` 计算。
