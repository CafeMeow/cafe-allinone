# 批量造系列（N+1）、多源融合与 Skill 拆分合并 SOP

供 `cafe-skill-barista` 主控在 **P4（批量造系列 / 多源融合）** 与 **P7（超大 Skill 拆分）** 时使用。全文工具名按主控 `SKILL.md` §3.2 映射执行，不硬编码 Hermes `skill_manage` / `delegate_task`。

完整实战背景原文保存在包内（需要深读时按需读取，不必默认全读）：

- `modules/generate/references/batch-skill-creation.md`：22 个子文件夹 → 23 个 Skill 的原始实战复盘（含原文复制与 patch 截断陷阱）。
- `modules/generate/references/fusion-methodology.md`：cafe-design 融合三家控制哲学的完整复盘与 nvwa 缺陷分析。
- `modules/generate/references/darwin-optimization-playbook.md`：融合/批量完成后接 darwin 优化的口径。

## 1. 先判断：该「融合成一个」，还是「N+1 分布式」？

| 用户诉求特征 | 选哪种结构 | 理由 |
|---|---|---|
| 给 N 个并列专题/章节/文件夹，希望各成体系再统一调用 | **N+1**：1 个统领路由 Skill + N 个独立子 Skill | 用户期待看到 N+1 个成果；单包塞 N 份原文会稀释主文件且难维护 |
| 3 个左右 Skill 覆盖同一任务的不同阶段（如选风格 → 实现 → 审查） | **单包分 Phase 融合**：1 个主 `SKILL.md` + 按需 `references/` | 天然流水线，可按 Phase 隔离冲突的控制哲学 |
| 多个 Skill 只是功能简单重叠、没有阶段分工 | **不硬融合** | 直接保留一个最强版本，或走 P6 进化，避免为合并而合并 |
| 单个 Skill 超过 400 行、包含多个互斥职责且路由混乱 | **拆分为路由器 + 子 Skill** | 主文件回归 ≤200 行纯路由与交接，细节下沉子模块 |

## 2. N+1 批量架构标准产物

```text
<run_dir>/output/<suite-name>/
├── SKILL.md                        # 统领路由 Skill（80–150 行）：TL;DR 场景路由表 + 子 Skill 调用方式
├── references/                     # 仅放跨子 Skill 共享的索引/总览（可选，非必须）
└── modules/  （或同级平铺为独立子 skill 目录，按用户指定用途二选一）
    ├── <sub-1>/SKILL.md            # 每个子 Skill 浓缩至 100–200 行 + references/original-text.md 存原文
    └── <sub-2>/...
```

落盘形态二选一规则（非阻塞默认）：
- 用户说「做成一组能各自单独调用的 skill」→ 平铺成同级独立目录 `<run_dir>/output/<sub-1>/`、`.../<sub-2>/`，另加一个 `<run_dir>/output/<suite-name>/SKILL.md` 统领包（统领包正文写明各子目录路径）。
- 用户明确要「收在一个大包里」→ 用上面 `modules/<sub-k>/SKILL.md` 结构，统领 `SKILL.md` 声明子模块按路径读取、不走宿主 Skill 工具（与 `cafe-skill-barista` 自身同款机制）。

## 3. N+1 批量执行步骤

1. **盘点与清单**：用 Glob/终端列出全部源文件夹或章节，生成 `<run_dir>/batch_plan.json`（字段：`suite_name`、`items: [{id, title, source_paths, target_dir}]`）。若某项源内容为空，先记录并跳过，在汇报里列 `skipped_reason`。
2. **先造统领路由**：主会话先写统领 `SKILL.md`（包含触发 description、场景 → 子 Skill 路由表、组合调用顺序），确定每个子 Skill 的准确 `name` 与目录名，避免子代理各起各的名字。
3. **分批派子代理生成子 Skill**：
   - 每批 **3 个**子代理在同一条消息派出；`write_scope` 严格限定为各自的目标子目录，互不重叠。
   - 派单 `input_paths` 给该子 Skill 对应的原始文件绝对路径列表，子代理自行 Read 原文。
   - 要求子代理产出：
     - `SKILL.md`：100–200 行浓缩版，面向 AI 执行（规则、判断标准、检查清单、表格），不抄大段原文叙述；
     - `references/original-text.md`：源文全文或关键章节原样归档（用 Python `shutil.copyfile` 复制大文本比让模型重写更可靠，不丢字、防 patch 截断）；
     - `SKILL.md` 末尾 `## References` 段落用相对路径写明 `references/original-text.md`（触发主控 `barista.py check` 的引用存在性校验）。
4. **回收与机检**：子代理只回产物路径；主控核对磁盘文件存在且非空后，逐个运行 `barista.py check --target <子目录>`。未过检的子项用 `generate` 模块契约修补（软化词、输入契约、行数超限等）。
5. **回写统领路由表**：确认所有子 Skill 的实际 `name` 与目录路径后，核对统领 `SKILL.md` 的路由表与实际目录一致，再对统领包本身跑 `barista.py check`。
6. **更新 task_pack**：`set-stage` 把统领目录与全部子目录登记进 `artifacts`，证据等级标 `E0`（仅静态验收；用户若要实测效果再转 P5/P6 抽测，不要对几十个子 Skill 挨个全量实跑）。

## 4. 多源融合（单包 Phase 分离）步骤

当确认采用「融合成一个 Skill」时：

1. **提炼控制哲学矩阵**：读入各源 Skill 后，先填一张小表（源 Skill → 控制哲学类型：禁止型 / 传授型 / 推荐型 / 评分型 → 擅长阶段 → 与其他源的冲突点）。
2. **按 Phase 切分职责（核心解法）**：
   - 把冲突规则放进**不同 Phase** 而不是混在一节：例如推荐型管前期方案发散、禁止型管实现红线、检查表型管交付验收。
   - 每个 Phase 只引用对应源方法论的精简规则，删除各源的开场白、人格署名与重复寒暄，统一中性口吻。
3. **控制主文件体积**：主 `SKILL.md` 控制在 150–250 行，只放路由、各 Phase 关键数值/硬约束与交接契约；某源的大段细则放入 `<目标>/references/<source-a>.md` 由对应 Phase 指针按需加载。源文若有脚本工具且许可证允许，放进 `<目标>/scripts/` 并写明调用方式（自包含优先，不写死外部源包绝对路径）。
4. **接 generate 规范化与过检**：按 `generate` 模块 L1/L2/L3 契约补齐输入契约与降级条款，跑 `barista.py check` 通过。
5. **交付后可选进化**：融合 Skill 最容易出现「规则都堆进去了但实战不如原版」，交付时向用户说明当前证据为 E0 静态验收，如需验证提升可走 P6 `evolve` 跑基线盲评（对比原 Skill A/B）。

## 5. 反模式速查（遇到即纠正）

- 只产 1 个大 SKILL.md 塞下全部 N 份原文，却宣称完成了「N+1 架构」——违背预期，必须拆出子目录。
- 统领路由表写的子路径与实际生成的文件夹名不一致（如 `ppt` vs `pptx`）——回写前以磁盘真实目录名逐个核对。
- 让子代理凭记忆复述 100KB 原文充当 `original-text.md`——原文必须用文件复制命令归档。
- 融合后保留多个源的人格开场白与互相矛盾的「绝对禁止」在同一环节——按 Phase 分离并删开场白。
- 为批量系列直接删除用户原文件夹——本 SOP 所有输入目录一律只读。
