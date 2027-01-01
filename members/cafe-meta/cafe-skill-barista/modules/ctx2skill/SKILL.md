---
name: cafe-skill-barista-ctx2skill
description: >-
  [包内模块，由 cafe-skill-barista 统一路由调用，不独立对外触发] 上下文/长文档萃取 Skill 模块：主会话直萃标准目录 + 缓存基线匿名盲评 + 可选单 Red Team 深挖（3–5 子代理）。
metadata:
  module_id: "ctx2skill"
  origin: "cafe-ctx2skill"
  bundled_in: "cafe-skill-barista"
  user_visible: false
---

> **包内模块契约（Barista Module · ctx2skill）**：本文件是 `cafe-skill-barista` 的内置模块（源自 `cafe-ctx2skill` 精简重构），不独立对外触发。
> 1. 本文件所在目录即模块根目录（记为 `<MOD_DIR>`），Cafe 机检脚本在 `<MOD_DIR>/../generate/scripts/cafe-check.py`，编排脚本在 `<PKG_ROOT>/scripts/barista.py`。
> 2. 主控派单下发的 `workdir` / `target_root` 参数优先于默认目录；子代理与文件工具名按主控 `SKILL.md` §3 的宿主工具映射表执行。禁止调用外部同名独立 Skill。

# Ctx2Skill · 上下文直萃与缓存基线验证（Fast Lane 单流程）

从长文档、复盘或上下文里提炼自然语言 Skill。核心原则：**主会话直接吃原文写初稿、裸模型基线只考一次、每轮改版只测新版 A 组、达到阈值立即早停**。

## 1. 输入参数与前置拒绝

| 参数 | 默认值 | 说明 |
|---|---|---|
| 上下文来源 | 必传（文件路径 / 目录 / 粘贴文本） | 低于 500 字且缺乏具体规则时拒绝硬萃，报告「上下文太短」并建议补材料或走 P1 |
| `workdir` | 主控下发值（未下发时 `<当前目录>/ctx2skill-run/`） | 中间测试目录，不写无关文件 |
| `target_root` | 主控下发值（未下发时 `<workdir>/final/`） | 最终直接产标准目录 `<target_root>/<skill_name>/SKILL.md` |
| `skill_name` | 主控下发 kebab-case 名（缺省由主会话起规范名） | frontmatter `name` 与目录名一致 |
| `max_versions` | `2`（初稿 v1 + 最多一次大改 v2） | 触发早停时 v1 直接交付，改 0 次 |
| `red_team` | `false`（用户说「深挖盲区/再严格一点」时传 true） | 额外派 1 个独立找茬子代理专挑隐性反例 |

## 2. 执行流程

### Stage 0：主会话直读原文写 v1（0 子代理）

1. **读原文不做摘要接力**：上下文总量 ≤20 万字时，主会话用 Read 直接读原文，**禁止派子代理写自由摘要再汇总**（多一层转述丢一层硬参数与边界）。
   - 仅当 >20 万字或超主会话剩余上下文时，并行派最多 4 个抽取子代理按章节抽「硬规则 / 数值阈值 / 适用前提与排除条件 / 禁用项与反例 + 原文章节或页码」，各写 `<workdir>/facts_part_<k>.md`；主会话只读这 4 份结构化事实表。
2. **直接按成品规范写 v1** 到 `<target_root>/<skill_name>/SKILL.md`：
   - frontmatter：`name: <skill_name>`、`description`（`>-` 折叠，含触发词线索、长度 ≤1024）；`---` 在首字节、无 BOM。
   - 正文按 Cafe 契约写：输入契约与前置拒绝、编号执行步骤（≥3 步）、原文硬规则与具体数值（保留原文术语，不写空泛口号）、失败/降级处理与产物判据；软化词（酌情、视情况而定、可以考虑等）≤2 处；正文 80–220 行；引用不存在的相对文件不要写进反引号。
3. 用文件复制命令把 v1 备份到 `<workdir>/v1_backup/SKILL.md`（供回滚），并把关键规则对应的原文位置简记到 `<workdir>/source_notes.md`。

### Stage 1：出验证题 + 对照测 v1（出题 0 子代理；答题与判分见下）

1. **主会话出题**：出 5 题（可指定 4–6 题），**每题必须依赖原文具体规则、数值或边界才能答对**（禁出模型裸考就会的常识题）；每题 6–10 条二元可判 rubric，尽量从原文硬约束转化。写 `<workdir>/tasks.json`（`{"tasks":[{"task":...,"rubrics":[...]}]}`）与纯题干 `<workdir>/questions_only.txt`（不含 rubrics）。
2. **同批并行派 2 个答题子代理**：
   - Agent A：Read `<target_root>/<skill_name>/SKILL.md` + `questions_only.txt`，逐题独立作答全部题，分别写 `<workdir>/v1_answers/task_1.md` … `task_N.md`。
   - Agent B（裸模型基线）：**只给** `questions_only.txt`（严禁给 Skill 路径与内容），一次答完全部题写 `<workdir>/baseline_answers/task_1.md` … `task_N.md`。
   - 长产物题（单题预期 >1500 字或生成代码文件）可将 A、B 两组按相同题段各拆为最多 3 个同批并行代理，保持组间条件对等。
   - **基线缓存铁律**：`<workdir>/baseline_answers/` 全流程只考这一次，后续所有版本直接复用，绝不重考 Agent B。
3. **匿名盲评与算分**：
   - 运行 `barista.py blind-prep --group-a "<workdir>/v1_answers" --group-b "<workdir>/baseline_answers" --out "<workdir>/blind1"`；
   - 派 **1 个 Judge 子代理**（只给 `tasks.json` 与 `<workdir>/blind1/`，严禁读 `key.json`），对每题 `tN` 逐条 rubric 判选项 1、2 的 `true`/`false`，直接写 `<workdir>/judge_verdicts_1.json`（格式 `[{"task":"t1","checks_1":[...],"checks_2":[...]}]`，只写 JSON 不写评语）；
   - 运行 `barista.py blind-score --blind-dir "<workdir>/blind1" --verdicts "<workdir>/judge_verdicts_1.json"` 得到 v1 均分、基线均分与净增益百分点。Judge 文件缺失或非合法 JSON 时重派 1 次，仍失败走主会话只看匿名文件补判并记 `skipped_reason`。

### 早停判据（Stage 1 后满足任一立即跳 Stage 3 交付）

- **条件①（效果已达标）**：`v1 均分 ≥ 85%` 且相对基线 `净增益 ≥ 15 个百分点`。
- **条件②（模型本已会）**：`基线均分 ≥ 85%` 且 `v1 均分 ≥ 基线`（说明裸模型就会答这类题，Skill 增量主要在格式契约；确认 SKILL.md 硬性格式约束已写清即可交付，并在汇报注明此结论）。

### Stage 2（未早停时）：主会话一次大改 v2 + 只测 A 组（1 答题 + 1 判分）

1. **主会话直接改稿（不派 Proposer / Generator 子代理）**：对照失分 rubric 与 `source_notes.md`（必要时回查原文段落），一次性重写 `<target_root>/<skill_name>/SKILL.md`：补缺失硬规则与决策阈值、删掉误导性表述、把抽象原则改成可判断条件；保持行数不膨胀，不靠堆同义段落刷分。
2. **只派 1 个答题子代理**（长产物时最多 3 个同批并行）带 v2 作答同一套 `questions_only.txt`，写 `<workdir>/v2_answers/task_i.md`。
3. **复用缓存基线盲评**：`barista.py blind-prep` 的 `--group-a` 指向 `<workdir>/v2_answers`，`--group-b` 仍指向 Stage 1 已有的 `<workdir>/baseline_answers`；1 个 Judge 写 `<workdir>/judge_verdicts_2.json` 后跑 `blind-score`。
4. **裁决**：若 `v2 均分 < v1 均分`（改坏了），把 `<workdir>/v1_backup/SKILL.md` 复制回成品路径恢复 v1；否则保留 v2。默认到此为止，不开第 3 版。

### Stage 2.5（仅 `red_team: true` 且基础早停已过后执行）：单 Red Team 深挖盲区

- 只派 **1 个独立 Red Team 子代理**：给它原文路径（或事实卡）与当前 `SKILL.md`，指令是「专找 SKILL.md 没覆盖或写错的原文边界条件、隐含例外、相互矛盾场景，出 2–3 道杀手级反例题并说明原文依据」，写入 `<workdir>/red_team_review.md`。
- 主会话核实其指出的问题是否真实（对照原文，Red Team 说的不盲信）→ 若确有漏洞则补进 `SKILL.md` 并只针对这 2–3 道补题做一次快速带 Skill 自测（1 个子代理或主会话模拟验证）。全程**最多再加 2 个子代理**。

### Stage 3：成品过检与交付

1. 运行 `python "<MOD_DIR>/../generate/scripts/cafe-check.py" "<target_root>/<skill_name>"`，确保 RESULT: PASS（FAIL 项当场修正后复检）。
2. 确认成品目录 `<target_root>/<skill_name>/SKILL.md` 非空、磁盘真实存在，直接交付该标准目录路径。
3. 汇报只写：成品目录路径、v1/v2 与裸模型基线的通过率对比、早停/回滚原因、是否启用 red_team 及其修正点。

## 3. 本流程明确不做的事（反模式）

- 不进化出题器（Challenger）自身的 Skill——交付物只有目标 Skill，养出题器纯属浪费算力。
- 不做 Proposer → Generator 多代理接力改稿，也不做历史全版本 × 题集的跨时重跑回放。
- 不让裸模型基线看到 Skill 或 rubric，不让 Judge 看到 `key.json`，不让 LLM 手算通过率。
- 不为了显得迭代多轮而改写已经达标的 v1。
