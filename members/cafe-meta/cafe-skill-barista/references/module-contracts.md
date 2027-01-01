# 包内模块接口与衔接契约（L2/L3 跨阶段时按需读取）

本文件供 `cafe-skill-barista` 主控在进入跨模块流水线时查阅。`<PKG_ROOT>` 为主控目录绝对路径，`<MOD_DIR>` 为对应 `modules/<模块>/` 绝对路径。

## 1. 五个模块的输入/产物速查表

| 模块 | 进入前必读 | 主控必传参数 | 主要磁盘产物（验收时检查） | 默认成本 |
|---|---|---|---|---|
| `generate` | `<PKG_ROOT>/modules/generate/SKILL.md`（L3 时另读其 `references/cafe-style-contracts.md`） | 需求或待规范化的源 `SKILL.md` 路径、目标输出目录 `<RUN_DIR>/output/<skill-name>` | `<目标目录>/SKILL.md`（frontmatter `name` 与目录名一致） | 主会话直写或 1 个子代理 |
| `ctx2skill` | `<PKG_ROOT>/modules/ctx2skill/SKILL.md` | `workdir`（如 `<RUN_DIR>/ctx2skill-work`）、`target_root`（如 `<RUN_DIR>/output`）、`skill_name`（kebab-case）、上下文原文件路径、`max_versions`（默认 2）、可选 `red_team` | 标准目录 `<target_root>/<skill_name>/SKILL.md`；验证记录 `<workdir>/baseline_answers/` 与 `<workdir>/blind*/score_summary.json` | 默认 **3–5 个子代理**（v1 测 2+1；v2 只测 1+1 复用缓存基线）；开 red_team 再加 ≤2 个 |
| `persona` | `<PKG_ROOT>/modules/persona/SKILL.md` | `target_root`（如 `<RUN_DIR>/output`）、人物名或主题、模式（人物/主题） | `<target_root>/<person>-perspective/SKILL.md`（人物）或 `<target_root>/<topic>/SKILL.md`（主题，带 `templates/`） | Phase 1 六路调研子代理 + Phase 5 双 Agent 精炼 |
| `exam` | `<PKG_ROOT>/modules/exam/SKILL.md` | 目标技能目录或 SKILL.md 路径、`workdir`（如 `<RUN_DIR>/exam-work`）、`num_tasks`（默认 5）、可选 `reuse_baseline` | `<workdir>/exam_report.md`、`tasks.json`、`with_skill_answers/task_<i>.md`、`baseline_answers/task_<i>.md`、`judge_verdicts.json`、`blind/score_summary.json` | 常规 **3 个子代理**（2 答题并行 + 1 盲评；长产物拆题段并行最多各 3 个答题代理），主会话出题/写报告 0 子代理 |
| `evolve` | `<PKG_ROOT>/modules/evolve/SKILL.md` | 目标技能目录绝对路径、`--work <RUN_DIR>/evolve-W`、可选 `--tests <测试集>` | `<RUN_DIR>/evolve-W/plan.json`、快照 `s0/`、投票与盲评裁决记录、`<RUN_DIR>/evolve-W/results.tsv`（或 darwin 当前工作目录台账）、改后 `<目标目录>/SKILL.md` | `check` 0 个子代理；评估 6 个；优化每轮 16–20 个 |

## 2. 跨模块衔接的五条硬规则

### 规则 A：P2 成品目录验收（模块直产标准目录）

`ctx2skill` 模块默认直接写出 `<target_root>/<skill_name>/SKILL.md` 标准目录并按 Cafe 契约写好 frontmatter。**不要复制到别的目录，也不要默认再走一轮 generate 重写**。主控直接运行 `barista.py check --target <目录>` 验收；只有机检出 FAIL（如软化词超限、缺输入契约）时，才让 `generate` 模块按 FAIL 问题清单做局部修补。

### 规则 B：ctx2skill 参数与基线防重考核对

- 主控下发 `target_root`、`workdir`、`skill_name`、`max_versions`（默认 2），上下文直接传**原文件路径列表**，主控不先把长文档摘要一遍再传过去（避免双重信息损耗）。
- 原文 ≤20 万字由模块内主会话直接 Read 原文；超过才走最多 4 个并行抽取子代理抽硬规则事实卡。
- `baseline_answers/` 在 `workdir` 下只生成一次，v2 盲评必须复用该目录。主控在 Stage 2 验收时可核对 `<workdir>/baseline_answers/task_*.md` 的修改时间早于 v2 生成时间，防止模块误重考基线。
- `red_team` 默认关闭；只有用户说「深挖盲区 / 再严格一点 / 多挑挑刺」时主控才传 `red_team: true`。

### 规则 C：exam 的考题无损喂给 evolve（复用考题，不重复出题）

`exam` 的 `tasks.json` 结构是 `{"tasks": [{"task": "...", "rubrics": [...]}]}`，而 `evolve` 的 `darwin.py new --tests` 要求顶层为 **JSON 数组**，字段为 `{id, prompt, checks, files, split}`。主控统一用脚本转换，不要手改：

```bash
python "<PKG_ROOT>/scripts/barista.py" export-tests --exam-json "<RUN_DIR>/exam-work/tasks.json" --run "<RUN_DIR>"
```

- 转换后产物：`<RUN_DIR>/tests/test-prompts.json`（自动前 N-2 题为 `dev`、末 2 题为 `holdout`，`rubrics` 映射为 darwin 的 `checks`）。
- 随后启动 `evolve` 时传：
  ```bash
  python "<PKG_ROOT>/modules/evolve/scripts/darwin.py" new "<目标技能目录>" --work "<RUN_DIR>/evolve-W" --tests "<RUN_DIR>/tests/test-prompts.json"
  ```
- 注意：`darwin.py new` 要求 `--work` 目录下**不存在 `plan.json`**（已用过的 W 目录不能重复 new）。如需重开新轮次，换 `<RUN_DIR>/evolve-W2` 或读模块原文规定的续跑命令。
- 若题目少于 4 题导致 holdout 不足 2 题，`export-tests` 会打 WARN；此时由 `generate` 或子代理补 2 道高难度留出题（写入该 JSON 并把 `split` 设为 `holdout`）后再开跑。

### 规则 D：exam 与 evolve 不双重实跑

`exam`（with vs baseline 对照答题判分）和 `evolve`（with vs 基线快照实跑盲评）底层都是「对照实跑」。因此：

- 用户只说「考试/测一下效果」→ 只跑 `exam`，停在诊断报告，不自动进 `evolve`。
- 用户只说「优化/进化」→ 直接进 `evolve`（它自己会产测试集/检查 `test-prompts.json`），**不先跑 exam**。
- 只有当用户明确说「先考出薄弱点再针对性改」或目标 Skill 领域高度专业、盲评前必须先定位错因时，才串 `exam → export-tests → evolve`，并且串接后**不再额外跑一遍 exam 复测**（复测交给 evolve 的 holdout 验收）。

### 规则 E：改稿目标目录与 `write_scope` 边界

- P5（体检/考试）和 P1–P4（新生成）默认**绝不写外部已存在的正式 Skill 目录**，只写 `RUN_DIR` 内部。
- P6（evolve）的语义是原地优化目标 Skill（darwin 自带 `s0` 快照与 revert），所以运行 `evolve` 前必须向用户明确目标目录路径并经过主控确认点 1，同时确认已完成 `barista.py snapshot`。
- P7 若只是改一处描述或错别字，主会话直接 Edit 目标文件并跑 `barista.py check` 即可，不派子代理。

## 3. 各模块内置脚本直接调用参考

以下脚本均为零模型调用或本地工具，主控/子代理可直接用终端运行（路径用双引号包住）：

- `python "<PKG_ROOT>/modules/generate/scripts/cafe-check.py" "<skill_dir>"`：单跑 Cafe 契约 8 项（exit 0 为 PASS，WARN 允许）。日常统一用 `barista.py check` 一次跑两套。
- `python "<PKG_ROOT>/modules/evolve/scripts/darwin.py" check "<skill_dir>"`：只读体检（E0）。**注意它发现 `[错误]` 时退出码仍为 0**，以输出里的 `[错误]` 行为准（`barista.py check` 已处理）。
- `python "<PKG_ROOT>/modules/persona/scripts/quality_check.py" "<目标skill目录>"`：`persona` 自带产物质量检查（用法以 `persona/SKILL.md` Phase 4 为准）。
- `python "<PKG_ROOT>/modules/persona/scripts/merge_research.py" ...`：`persona` 6 路调研汇总合并（参数见模块 Phase 1/2）。
