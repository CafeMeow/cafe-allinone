---
name: cafe-skill-barista
description: >-
  Skill 全生命周期分布式总控（生成、萃取、人物蒸馏、批量造系列、多源融合、体检、考试、盲评进化统一入口）。当用户说「造skill」「写个skill」「生成skill」「从文档/上下文提炼skill」「ctx2skill」「女娲/造人/蒸馏XX的思维方式」「批量造skill」「融合这几个skill」「考skill/考试/测验」「skill体检/评分/打分」「优化/自动优化/进化skill」「达尔文/darwin」「cafe-skill-barista」时使用；也当用户提到多个 skill 相关的生成/评测/修改需求需要统一调度时使用。不用于：搜索或安装外部现成 skill（用 find-skills）、与创建/评测 skill 无关的普通业务任务本身、微调训练模型参数。
metadata:
  author: cafemeow
  version: "1.0.0"
  style: cafe-engineering
  module_count: 5
triggers:
  - "造skill"
  - "写skill"
  - "生成skill"
  - "从文档提炼skill"
  - "ctx2skill"
  - "蒸馏XX"
  - "批量造skill"
  - "融合skill"
  - "考skill"
  - "测skill"
  - "skill体检"
  - "优化skill"
  - "进化skill"
  - "cafe-skill-barista"
  - "造个skill"
  - "写个skill"
  - "做个skill"
  - "从上下文生成skill"
  - "自博弈生成skill"
  - "自动发现skill"
  - "对抗生成skill"
  - "女娲"
  - "造人"
  - "做个XX视角"
  - "思维顾问"
  - "skill考试"
  - "skill测验"
  - "skill exam"
  - "skill打分"
  - "自动优化"
  - "达尔文"
  - "darwin"
---

# Cafe Skill Barista · Skill 全生命周期分布式总控

所有与 Skill 生成、萃取、蒸馏、融合、考试、进化相关的工作都在本包内闭环完成。
主控只做四件事：**判路由、发状态契约、派子代理、按磁盘产物验收**。具体方法论与执行细节在各 `modules/` 子模块中，按需读取，不一次性吃进主上下文。

- `<PKG_ROOT>`：本 `SKILL.md` 所在目录的绝对真实路径（用终端 `os.path.realpath` 或 `cd ... && pwd` 解析一次，全程逐字复用，不改写相对形式）。
- **自身保护边界**：测试、考试与进化流程只针对用户指定的目标 Skill 执行，默认不修改本包自身（`<PKG_ROOT>` 下的 `SKILL.md`、`scripts/`、`modules/`）；用户明确要求改主控自身时才修改并先备份。新生成的 Skill 默认交付到 `run_dir/output/` 或用户指定目录；用户明确要求进化/修补 OneDrive 技能库中的现有业务 Skill 时，经确认点并快照后正常执行。

## 0. 包内模块铁律与代号映射

| 模块代号 | 包内入口（相对 `<PKG_ROOT>`） | 对应的源包旧名 | 负责环节 |
|---|---|---|---|
| `generate` | `modules/generate/SKILL.md` | cafe-skill | L1/L2/L3 分档生成与规范化重构、8 项静态机检 |
| `ctx2skill` | `modules/ctx2skill/SKILL.md` | cafe-ctx2skill | 长文档/上下文直萃 + 缓存基线匿名盲评（可选 red_team 深挖） |
| `persona` | `modules/persona/SKILL.md` | huashu-nuwa | 人物/专家/思维模型多源调研蒸馏（含精炼） |
| `exam` | `modules/exam/SKILL.md` | cafe-skill-exam | 动态出卷考试、with/without 对照与错题诊断（不改稿） |
| `evolve` | `modules/evolve/SKILL.md` | darwin-skill | darwin v3.1 盲评进化、holdout 防过拟合、keep/revert 裁决 |

铁律（保证将来删掉外部旧 Skill 后行为完全不变）：

1. **只用包内模块**：凡是进入本主控的任务，一律读取上表 `modules/` 下的 `SKILL.md` 执行。严禁改道去触发外部同名的 `cafe-skill`、`darwin-skill` 等独立 Skill，即使它们仍装在系统里。
2. **禁止宿主 Skill 工具触发模块**：上表 5 个模块是包内文件，不是独立注册 Skill。调用模块 = 读取该路径的 `SKILL.md` 并按其指令执行，或派子代理时把该绝对路径作为模块规范传入。严禁用宿主 `Skill` 工具或斜杠命令触发它们。
3. **旧名重定向**：模块正文里提到「用 cafe-skill 规范化 / 用 darwin-skill 优化 / 考一轮」等协作表述时，自动重定向到对应的包内兄弟模块。
4. **分层读取**：进入哪个模块才读哪个模块的 `SKILL.md`；模块里的 `references/` 只在对应 Phase 要求时读。需要查产物路径与衔接细节时读 `references/module-contracts.md`。

## 1. 输入契约与路由

### 1.1 接收、前置与拒绝边界

- **接收**：从零写 Skill、从资料萃取 Skill、人物视角蒸馏、批量造系列、多 Skill 融合或拆分、Skill 静态/动态体检、按盲评进化 Skill。
- **前置不足处理**：优化/考试/进化已有 Skill 但用户没给路径时，先在当前工作区或用户提到的目录搜同名 `<name>/SKILL.md`；找到唯一目标直接继续，找到多个时列出最多 5 个候选请用户指认（停止执行盲改）。拒绝凭空编造目标目录路径。
- **拒绝与转交**：搜索或安装别人发布的现成 Skill → 转交 `find-skills`；要求微调模型权重 → 拒绝并说明本包只产自然语言 Skill；与 Skill 工程无关的普通任务 → 不接收，说明边界后交回普通对话。

### 1.2 路由总表（非阻塞默认推荐）

先给用户一句推荐结果（选了哪条产线、预计多少子代理），随后直接按默认方案执行，不为选产线增加一轮问答。

| 产线 | 典型输入特征 | 执行链路（包内模块） | 默认交付停点与成本 |
|---|---|---|---|
| **P1 需求造技能** | 明确业务/流程需求，无长文档 | `generate`（默认 L1 轻档）→ `barista.py check` | 静态双检通过即交付，子代理 0 个（可选另加进化） |
| **P2 文档萃技能** | 给了长文档、规范、复盘或上下文文件 | `ctx2skill` Fast Lane（默认直萃 + 缓存基线验证）→ 模块直产标准目录 → `barista.py check`（未过检才用 `generate` 修补） | 交付标准目录 + 基线对照通过率；默认 **3–5 个子代理**、约 3–6 分钟（早停更快；可选 red_team 深挖盲区） |
| **P3 人物/思维蒸馏** | 人名、专家视角、某种思维顾问、主题方法论 | `persona`（target_root 指向 run_dir/output） | 复用其自带 Phase 4 测试与 Phase 5 精炼后交付 |
| **P4 批量/融合/拆分** | N 个文件夹或章节各造一个并加总入口；或把多个 Skill 合并；或把超大 Skill 拆开 | 读 `references/batch-and-fusion.md` → 子代理并行（每批 3 个）→ 逐个 `barista.py check` | N+1 路由树全部通过机检后交付 |
| **P5 体检/考试** | 「体检一下」「给 skill 打分」「考考这个 skill」，未授权改稿 | 静态：`barista.py check`（零 token，E0）；动态效果：`exam` Fast Lane（workdir 指向 run_dir/exam-work） | 只出体检排序表或 `exam_report.md`，**不改目标文件**；Fast Lane 固定 **3 个子代理**、2 个等待波次，约 1–3 分钟（长产物自动分题并行，不串行分批） |
| **P6 进化/优化** | 「优化/进化这个 skill」「按实测效果改到更好」 | 需要找薄弱点时可选先跑 `exam` 并 `export-tests` → `evolve`（`darwin.py new --work` + 盲评 tally keep/revert） | 默认 1 轮进化裁决（约 16–20 个子代理），复测后按裁决交付 |
| **P7 改稿/维护已有** | 更新某 Skill 的局部规则、精简超长文件、改描述 | `barista.py snapshot` 备份 → 直接修补或 `generate` 重构 → `barista.py check` | 局部小改 0 子代理直接过机检；要求实测效果时转 P6 |

## 2. 统一工作目录与状态契约

1. **唯一 `run_dir`**：统一用脚本初始化，禁止手写 `*_v2` 目录：
   ```bash
   python "<PKG_ROOT>/scripts/barista.py" init --route <P1-P7> --slug <短名> --base <当前项目目录>
   ```
   脚本 stdout 第一行 `RUN_DIR: ...` 是 `realpath` 绝对路径，全程原样复用。若用户指定了 `--base` 则遵从用户目录。
2. **禁放 `skills` 目录下**：`run_dir` 绝不能建在名为 `skills` 的文件夹内（darwin.py 会拒绝且宿主可能把中间产物扫成新 Skill）。默认落 `<当前项目目录>/skill-runs/<时间戳>-<短名>/`。
3. **`task_pack.json` 只记状态与路径**：由 `barista.py set-stage` 更新（字段含 `schema_version`、`run_id`、`run_dir`、`route`、`target_skill`、`stage`、`modules_invoked`、`artifacts`、`verdict`、`evidence_level`、`status`、`updated_at`，固定 12 个字段）。文件内容（报告、大纲、SKILL.md 正文）一律存磁盘文件，通过 `artifacts` 传路径，不塞进 JSON。
4. **磁盘真实产物优先于状态字段**：每次进入下一阶段或汇报前运行 `barista.py status --run "<run_dir>"`，以 `SKILL.md` 真实存在且非空为准；状态字段与磁盘冲突时以磁盘为准并回写修正 `task_pack.json`。
5. **默认目录覆盖**：`ctx2skill` 默认写死 `~/ctx2skill-work/`、`exam` 默认 `~/skill-exam-work/`、`evolve` 默认建 `.darwin-work/`，统一由主控下发 `workdir` / `--work` 参数覆盖到 `run_dir` 子目录下；`persona` 的默认 `.claude/skills/` 由下发 `target_root` 覆盖。

## 3. 子代理派单、宿主工具映射与降级梯子

### 3.1 派单 payload 契约（传路径不传正文，写入范围互斥）

凡派子 Agent（或串行扮演角色）执行模块任务，派单信息必须包含以下字段，子代理返回时**只回磁盘产物绝对路径 + 3 行内摘要 + 是否 partial**：

```text
role: <本任务角色名，写在角色说明第一行>
module_skill_path: <PKG_ROOT>/modules/<模块>/SKILL.md（执行前必读该文件及模块适配头）
run_dir: <绝对路径 run_dir>
workdir: <本角色独占工作目录，用于 ctx2skill / exam>
target_root: <目标技能输出根目录，用于 persona 或落盘新技能>
write_scope: [<允许写入的精确目录/文件列表，多个并行角色之间绝不重叠>]
input_paths: [<输入文件绝对路径列表，由执行者自行读取，主控不粘贴大段正文>]
deliverables: [<必须落盘的产物文件绝对路径>]
report_back: 只返回产物路径清单、非空确认结果与 skipped_reason（如有）
```

并行规则：互不依赖的子代理在**同一条消息里一次性全部派出**；批量造系列或调研分批时每批 3 个，避免上下文挤爆与限流。任一子代理返回空或目标文件不存在/为空时，重派 1 次（修正派单指令）；第二次仍失败则触发降级，不无限重试。

### 3.2 宿主工具映射表（兼容源模块里的 Hermes / Claude 写法）

| 源模块原文写法 | 本主控执行时的真实动作 |
|---|---|
| `delegate_task(...)` / `spawn subagent` / `Task(...)` | 用宿主真实子代理工具（WorkBuddy：`Agent` 工具；Hermes：`delegate_task`），goal 中包含 3.1 的 payload |
| `write_file` / `read_file` / `skill_view` | 当前宿主文件工具（Write / Edit / Read）或 Python 文件读写，UTF-8 编码 |
| `skill_manage create` | 直接在目标路径创建目录并写 `SKILL.md`，不调用外部 skill 管理命令 |
| `python3 ...` | Windows 下统一用 `python`；其他平台用环境可用的 `python3` |
| `lark-cli im ...` 飞书推送、子模块末尾「展示后等用户确认」的交付确认点 | 默认跳过并在汇报注明 `skipped_reason: 主控统一收口汇报`（用户明确要求发飞书或分段确认时才执行） |

### 3.3 能力降级梯子（native → bundled → none）

| 能力点 | native（原生首选） | bundled（包内降级） | none（不可用时的诚实交付） |
|---|---|---|---|
| 多子代理并行 | 宿主 Agent 工具同批派出 | 无子代理工具时，主会话按角色卡顺序串行扮演各角色，记录「串行降级」 | 角色串行也失败 → 停止并标 `partial`，不伪造自博弈记录 |
| 联网调研（persona 等） | WebSearch / WebFetch + 本地语料 | 仅用本地文件与已有知识库检索 | 联网完全不可用时只用本地材料，交付标 `partial` 并写 `skipped_reason` |
| 成果卡片截图（evolve 可选） | `screenshot.mjs` 正常出图 | 跳过截图，只交 HTML 报告与 `results.tsv` | 无 HTML 渲染依赖时在 `skipped_reason` 注明截图未生成 |

任何降级都必须写进最终汇报与 `task_pack.json.verdict`，**不伪造产物、不编造盲评分数**。darwin 进化留/不留至少要 E2 级证据（独立子代理实跑 + 盲评）；只有静态机检结果时证据等级只能标 E0/E1。

## 4. 主控执行流程

### Step 1：判产线与最小确认点

按 §1.2 选定产线，一句话告知用户方案与成本后直接执行。全流程只有两类动作设确认点（其余一律不阻塞）：

1. **覆盖正式技能原件前**：当用户要求直接改某个已存在且非本次 run_dir 产出的正式 Skill 目录时，先说明将修改的目录，经用户点头再覆盖（覆盖前必须先跑 `barista.py snapshot`）。
2. **批量退役/删除/覆盖系统技能库中的现有 Skill 前**：列出受影响的完整目录、移入的备份目录位置与影响面，经用户明确确认后再移动或覆盖；单次覆盖用户已明确点名的目标 Skill 按第 1 条执行快照即可。

### Step 2：初始化 run_dir 与快照

运行 §2 的 `barista.py init` 拿到 `RUN_DIR`。若任务涉及修改已有 Skill（P5 改稿建议、P6、P7 且落盘目标为正式目录），先执行：
```bash
python "<PKG_ROOT>/scripts/barista.py" snapshot --target "<目标技能目录>" --run "<RUN_DIR>"
```
P5 默认不改稿，无需 snapshot；P6 由 darwin.py 在 `W/s0` 自带快照，snapshot 作为额外双保险。

### Step 3：按模块契约执行并逐阶段落盘

1. 用 Read 读取对应 `modules/<模块>/SKILL.md`（含文件顶部的「包内模块契约」适配头），按 §3.1 组装派单参数，下发覆盖默认 workdir 的参数。
2. 遇到跨模块衔接（P2 归一化、P5 转 P6 复用考题、批量/融合）时，先读 `references/module-contracts.md` 对应条目再传路径。
3. 子模块要求的内部质量检查照跑（如 persona 模块的 `modules/persona/scripts/quality_check.py`），完成后用 `barista.py set-stage --run "<RUN_DIR>" --stage <阶段名> --module <模块代号> --artifact key=<磁盘路径> ...` 登记产物。
4. 模块内部单步失败按模块自带的重试表处理；模块整体未产出约定文件时，检查 `workdir` 下真实文件名（防止模块换了目录名），确认缺失后重派 1 次或走 §3.3 降级。

### Step 4：磁盘验收与汇报

1. 对最终交付的 Skill 目录运行双静态体检：
   ```bash
   python "<PKG_ROOT>/scripts/barista.py" check --target "<最终技能目录>"
   ```
   若产线流程中仍需让 `generate` 模块做格式修补（如 P2），先修补再复检至 `BARISTA CHECK: PASS`。`darwin.py check` 只给提示（test-prompts.json 缺失的提示在静态交付阶段属预期，说明后列出）不算 FAIL，但出现 `[错误]` 必须清零。
2. 核对 `SKILL.md` 非空、frontmatter `name` 与目录名一致、磁盘文件真实存在（不以自检报告或口头总结代替磁盘产物）。
3. 调用 `barista.py set-stage ... --status done --evidence <E0-E3>`（部分能力降级未齐时标 `--status partial`）收口。
4. 汇报只讲四件事：最终技能目录绝对路径、证据等级与是否经过盲评、子代理消耗与降级/partial 情况、下一步可选动作（如「想继续按实测盲评打磨可接着走 P6」）。生成完成后**不自动**安装到 `~/.workbuddy/skills`，由用户决定部署时机。

## 5. 部署位置与旧包归档记录

本包为 OneDrive `SkillSync/skills` 技能库中**唯一的 Skill 生成与进化入口**（系统技能根目录 `<PKG_ROOT>` 下，5 个模块全部自包含）。`modules/evolve` 保留原作者花叔的 `LICENSE` 与版本标识。

- 原 5 个分散源包 `cafe-skill`、`cafe-ctx2skill`、`cafe-skill-exam`、`huashu-nuwa`、`darwin-skill` 已于部署时统一**移入技能库同级备份目录** `SkillSync/skills-backup/`（不在 `skills/` 内，不会被宿主加载）。任何对它们的考古或回滚都到该备份目录取，不在日常路由里调用。
- 具体归档文件夹为 `skills-backup/` 下以 `retired-skill-generators-` 开头的目录（完整保留、未删改）。工作区开发副本同步保留在本项目目录的 `cafe-skill-barista/` 下。
- 原 5 个分散源包的归档位置：技能库根目录的同级目录 `skills-backup/` 下以 `retired-skill-generators-` 开头的归档文件夹（完整保留、未删改）。如需回滚或查阅原版实现，从该目录恢复或读取。
- `find-skills`（找外部现成 Skill）与宿主内置 `skill-creator` 与本包不冲突，保留不动。