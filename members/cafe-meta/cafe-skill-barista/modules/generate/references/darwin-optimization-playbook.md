# Darwin 优化实战手册

> cafe-skill 生成的 skill 交付后，用 darwin 持续优化。本文上面是 **v3（现行口径）**；v2 的 9 维打分棘轮与 HL 表已废止，保留作历史参考。

## darwin v3（3.1.0）行为化盲评流程 —— 现行口径

v2 的「读文档打分涨跌」棘轮已废止。v3 的判据是：**独立 agent 带着新旧两版 skill 实跑，评委盲评产出**。9 维 rubric 只用于诊断和排序，不再决定留不留。

**三条铁律**（破一条结论就不可信）：
1. 执行者和评委是互相独立的 agent，评委不知道哪份是新版（A/B 顺序随机）。
2. 留出集（holdout）到验收才跑，之前不看它的产出。
3. 留不留看 tally 的实跑裁决，不看分数涨跌，也不改完再打一次分自证。

**证据等级**：E0 脚本体检 → E1 独立 agent 读评 → E2 独立 agent 实跑+盲评 → E3 在 skill 真正操作的环境里跑过。留或不留至少要 E2，报告里必须标明做到了哪一级。

**用户话术 → 做到哪步**

| 用户说 | 做什么 |
|---|---|
| 体检/看看哪些 skill 有问题 | 只跑 check，出排序表，不动手 |
| 评估/打分 | 第 0–2 步，不改文件 |
| 优化/进化 | 第 0–5 步 |
| 复测（换模型/很久没动） | 用已存测试集重跑第 2 步，和 results.tsv 比 |

**命令**（`python3 <darwin-skill目录>/scripts/darwin.py`）

| 子命令 | 作用 |
|---|---|
| `check <skill目录>` | 零 token 体检（frontmatter/路由/体积/引用可达/安全） |
| `new <skill目录>` | 建工作目录 W、给原始版拍快照 s0、核对测试集、报预计子 agent 数 |
| `run <W> <版本> [--split holdout]` | 拍快照、分发输入、写好每个执行者的 prompt 文件 |
| `judge <W> <旧版> <新版> [--split holdout]` | 随机 A/B、抹掉来历、写评委 prompt |
| `review <W>` | 写 9 维读评 prompt（只用于找毛病，不改分） |
| `tally <W> <旧版> <新版> [--split holdout] --log "…"` | 计票裁决 keep/revert，并追加 results.tsv |
| `restore <W> <版本>` | 回滚到某版快照 |

**测试集** `test-prompts.json`（放在目标 skill 目录）：

```json
[{"id":"dev-1","split":"dev","source":"real","prompt":"用户原话","checks":["可客观核对的结果"]}]
```

- 默认 2 条 `dev` + 2 条 `holdout`，缺 `split` 字段 `new` 会报错。
- `source` 优先级 real > user > doc；全是 doc 要在报告里说明「用文档出题考文档，测不出文档没写的缺口」。
- `checks` 写结果不写过程（「遵循了工作流」没法核对）；写作/设计类主观任务可留空全靠盲评。
- 选裸模型可能做不好的任务——裸模型一次就对的测不出 skill 价值。

**流程**：check → 写测试集（🔴 优化前只停这一次，把测试集/不许动的内容/预计子 agent 数一起问完）→ `new` → `run x s0` 派执行者 → `judge x s0` + `review` → `tally`（基线）→ 按证据打包改一包（删→改→移→加）→ `run s1` → `judge s0 s1` → `tally` → 留出集 `run/judge/tally --split holdout` → 报告 + 成果卡片。

**裁决表**（tally 输出）

| 盲评结果 | 裁决 |
|---|---|
| 任一测试检查项倒退，或负多于胜 | revert |
| 胜多于负 | keep |
| 胜负数相等且检查项通过更多 | keep |
| 胜负数相等、检查项一样、正文更短 | keep |
| 胜负数相等、检查项一样、正文没变短 | revert（没有证据的改动不保留） |

「略好」票不算胜负——同版重跑就可能反过来；只有所有测试所有票都投同一边时，「略好」才算数。

**Hermes 派单要点**（delegate_task）
- goal 只写一句话：`完整阅读 <prompt 文件路径> ，照里面写的做。` context 尽量短；多说「这是新版/这是测试」会毁掉盲评。
- 同一批执行者在**同一条消息里一次派出**（delegate_task 的 tasks 数组），结果以异步消息回来；不要轮询。
- 评委是独立 agent：`judge` 的 A/B 是**每个评委各自随机**的，不要从字母 a/b 推断哪版是新的；以 tally 的内部映射为准。
- tally 会列出评委提出的「可核实的事实性指控」——**先验证再采纳**（读文件、看目录），成立就以事实为准，不看票数。

**不要做**（v3 明写）
- 不要为了显得完整加检查点、失败表、黑名单——越长越全的 skill 实测往往更没用。
- 加内容只能是 agent 自己推断不出来的知识，并且对应一条执行证据。
- 不要把测试里的数字/文件名/答案写进 skill。
- 不要改完再打一次读评分来证明进步（换个评委就能差 ±8 分）。

**维护 note**：darwin-skill 自身是 git 克隆（`git pull --ff-only` 更新）。改它的 SKILL.md 会阻塞 pull；要补本地经验，优先加**未被 git 跟踪的** `references/` 文件，或把经验记在 cafe-skill 的这份 playbook 里。

---

## v2 历史口径（已废止，仅作参考）

## 优化流程速查

```
Phase 0: 初始化（git/cp备份/results.tsv）
Phase 0.5: 设计test-prompts.json（2-3个典型prompt）
Phase 1: 基线评估（9维打分+红灯扫描）
Phase 2: 优化循环（每轮修1个维度簇→重评→keep/revert）
Phase 3: 汇总报告
```

## 9 维评分速查

| # | 维度 | 权重 | 评分要点 |
|---|---|---|---|
| 1 | Frontmatter | 7 | name kebab-case ≤64字符 / description ≤1024字符有触发词 / 有version/author/metadata |
| 2 | 工作流清晰度 | 12 | 有序号+执行顺序声明+每步输入输出 |
| 3 | 失败模式编码 | 12 | 每个核心Phase有三段式fallback表(触发/一线/兜底) |
| 4 | 检查点设计 | 6 | 🔴显性标记≥3个+明确暂停条件 |
| 5 | 可执行具体性 | 17 | 软化措辞(修饰AI自身行为)≥3处扣分；指向外部源的兜底动作不计 |
| 6 | 资源整合度 | 4 | references/scripts/assets路径可达（评分前用skill_view实际加载验证，不要dry_run猜） |
| 7 | 整体架构 | 12 | 无冗余/无AI腔废话/有速查路由 |
| 8 | 实测表现 | 23 | 至少1个full_test(spawn子agent走完整流程)，dry_run比例>30%评估失效 |
| 9 | 反例与黑名单 | 6 | 有"不要做什么"集中索引+替代方案 |

总分 = Σ(维度分 × 权重) / 10，满分100。

## 高杠杆操作（HL）

| HL | 维度 | 操作 | 实测效果 |
|---|---|---|---|
| HL-1 | dim4 | 加🔴CHECKPOINT/🛑STOP显性视觉标记 | 4行改动撬动dim4 +3分 |
| HL-2 | dim3 | if-then三段式fallback表(触发/一线/兜底) | dim3 +3分 |
| HL-3 | dim2/3/4 | 维度相关簇同步修(不要单独修) | 一轮+6分 |
| HL-4 | 退出 | 连续2轮Δ<2.0→break | 避免over-engineering |

## 文件大小控制

| 规则 | 阈值 | 处理 |
|---|---|---|
| 主文件行数 | ≤400行 | 超过则拆到references |
| 主文件字符 | ≤15k | 超过则精简 |
| 优化后 vs 原始 | ≤150% | 超过则删冗余再提交 |
| 总文件 | ≤100k字符 | Hermes强制上限 |

## 触顶信号

- 连续2轮 Δ < 2.0 → 停止优化
- +0.15 是停手信号不是继续信号
- 硬凑 MAX_ROUNDS 引入 over-engineering

## 飞书通知（每轮结果发用户）

用户要求每轮优化结果发飞书。发送命令：
```bash
lark-cli im +messages-send --as bot --user-id "ou_07315190ff4cfc692f00e523197e4c9d" --text "Round N | dimX | 改动 | XX.X→YY.Y (Δ+Z.Z) | 信号"
```
注意：`--as user` 需要 `im:message.send_as_user` scope（可能未授权），`--as bot` 可直接发 P2P 消息给用户，无需额外授权。优先用 `--as bot`。

用户离开 TUI 时，所有疑问也发飞书问用户，不要在 TUI 里等。

## 常见反模式

| 反模式 | 替代做法 |
|---|---|
| 同context自评自改 | spawn独立子agent评分 |
| git reset --hard当回滚 | git revert HEAD |
| 为凑分增冗余 | 触顶→break |
| 跳过test-prompts直接评分 | Phase 0.5强制设计 |
| 轮内改多个维度 | 每轮1个维度簇 |
| dry_run比例>30% | 强制至少1个full_test |
| dry_run不验证ref可达性就扣dim6分 | 评分前用skill_view(file_path=...)实际加载每个引用文件，路径可达即满分 |
| dim5"建议"一刀切计数 | 区分：软化措辞(修饰AI自身行为)≥3处才扣分；指向外部源的兜底动作("建议查std.gov.cn")不计 |

## full_test 模式（delegate_task 子agent 实测）

dry_run 只能模拟推演，dim8 权重23分必须有至少1个 full_test 才可信。

**模式**：用 delegate_task spawn 一个独立子agent，让它真正加载 skill 并按框架走完整流程，返回执行反馈。

```python
delegate_task(
    goal="加载 {skill-name} skill，按其框架执行一个真实任务，返回：1.产物 2.自检结果 3.对框架本身的执行反馈（哪个Step卡住/哪个fallback触发/要素有无遗漏/自检有无该加项/打分0-10）",
    context="任务背景+领域知识供子agent当用户",
    toolsets=["skills", "file"]
)
```

**关键**：子agent无父session上下文，必须把领域知识、任务描述、期望产出全部塞进 context。子agent返回的**框架执行反馈**比产物本身更有价值——它会暴露 dry_run 看不到的"Step说明不清""fallback没触发""要素遗漏"等问题。

**cafe-skill R5 full_test 实例**：子agent生成了336行规范查询skill，反馈3个缺陷（第5项"建议"一刀切/缺数据源要素/缺3项自检），全部修复后 dim8 8→9。

## 实战案例

### cafe-design: 68.9→84.5 (+15.6, 9轮)

| 轮次 | 维度 | 改动 | Δ |
|---|---|---|---|
| R1 | dim3+4 | 4个fallback表+4个CHECKPOINT | +6.0 |
| R2 | dim5 | 消除3处软化措辞 | +1.7 |
| R3 | dim7 | TL;DR速查路由表 | +0.4 |
| R4 | dim8 | 补3个输出模板 | +2.1 |
| R5 | dim1 | 精简description | +2.4 |
| R6 | dim2 | 补执行顺序声明 | +1.2 |
| R7 | dim9 | 红灯集中索引 | +0.6 |
| R9 | dim3 | Phase间跳转fallback | +1.2 |

### cafe-skill: 72.2→91.4 (+19.2, 7轮)

| 轮次 | 维度 | 改动 | Δ |
|---|---|---|---|
| R1 | dim3+4 | 3个fallback表+2个CHECKPOINT | +4.8 |
| R2 | dim8 | 补生成示例 | +4.6 |
| R3 | dim1 | 补related_skills | +0.7 |
| R4 | dim7 | 加速查路由表 | +1.2 |
| R5 | dim3+6+8 | 补Step5 fallback/验证ref可达/full_test子agent反馈→修第5项规则+加11要素+16项自检，同时精简删飞书段/生态路由合并/示例缩简 | +3.8 |
| R6 | dim2+3 | 全Step补执行顺序声明+检查点判定规则+Step6 fallback+第12项判定标准+输出模板判定规则+示例移templates/ | +2.4 |

**R5 教训**：
1. dim6 dry_run误判ref不存在→实际文件一直在，dry_run没验证就扣分。评分前必须skill_view加载验证。
2. full_test用delegate_task spawn子agent走完整流程，子agent反馈3个缺陷（"建议"一刀切/缺数据源要素/缺3项自检），全部修复后dim8 8→9。
3. 精简和增质可以同一轮做：删冗余(飞书段/生态路由重复/示例过长)腾出空间，同时加新内容(11要素/16项自检)，净效果+3.8。

**R6 教训**：
1. 全局替换时注意变体：`10要素`搜索漏了`10 要素`(带空格)和`10个要素`，导致3处遗漏。用search_files做pattern搜索时至少试3种变体。
2. 框架得以身作则：cafe-skill要求生成skill主文件≤400行，但自己的SKILL.md一度到459行/20.3k超限。审计精简时先查"多余功能"再加内容，比直接加更有效——删了23行示例(移到templates/)后才有空间加6项新内容。
3. 9→10比8→9难：8→9修"缺什么"（补fallback/补检查点），9→10修"定义不清"（检查点判定规则/输出模板判定规则/分层vs drift判定标准）。后者需要子agent full_test反馈才能发现。

### cafe-ctx2skill: 69.3→89.1 (+19.8, 6轮)

| 轮次 | 维度 | 改动 | Δ |
|---|---|---|---|
| R1 | dim5+7 | Phase2内嵌150+行prompt模板拆到references/agent-roles.md，补delegate_task具体调用参数格式 | +5.8 |
| R2 | dim4+7 | 新增轮间🔴CHECKPOINT，删3个重复章节(子Agent调度策略/跨时回放机制/产出文件结构) | +3.6 |
| R3 | dim2+6 | 修复TL;DR断链(challenger-prompt.md→agent-roles.md §1)，精简Phase3伪代码(已在references中) | +1.6 |
| R4 | dim3+5 | Step4/7补三段式fallback表(全通过/全失败/status长度不匹配)+精确公式(pass_rate=count(yes)/len(status)) | +2.9 |
| R5 | dim1+8+9 | description去重(删重复"五角色对抗循环")，跑真实子Agent测试(with_skill vs baseline)，反模式表补第10条 | +3.6 |
| R6 | dim8 | 第二个测试prompt full_test(Phase3回放选最优)，Phase4补飞书通知 | +2.3 |

**关键教训**：
1. **内嵌prompt模板是主文件膨胀的主因**：Phase2的Step2-6各内嵌了30-50行prompt模板→主文件501行。拆到references后→443行，每Step只留delegate_task调用参数格式(goal/context/toolsets)+失败模式表。
2. **每个Step都要有失败模式表，不只核心Phase**：基线dim3=8分因为Step4/7缺fallback。补齐后7个Step全覆盖→dim3=9。
3. **dim8可以用两个测试prompt分两轮提升**：R5跑第一个prompt(快速模式)→7→8，R6跑第二个prompt(选最优)→8→9。两个full_test各覆盖不同Phase。
4. **所有维度达9分时≈89分触顶**：9×100/10=90是理论天花板。89.1时所有维度=9，继续优化需突破到10分(极难)。
5. **用户会纠正方法论**：如果skill涉及多Agent协作/循环编排，用户会要求用Hermes原生能力(delegate_task+agent loop)而非写Python脚本调API。已在cafe-skill反模式表中编码此条。
6. **对抗共进化验证有效**：Round1(无Skill,简单题)→2/3通过；Round2(有Skill,带陷阱题)→1/3通过。Challenger Skill升级(adversarial-question-designer)使失败率从33%升到67%，Reasoner Skill(multi-part-concept-completeness)使答题出现"定义先行"模式。证明论文核心论点在Hermes原生编排下成立。
7. **子Agent耗时分布**：Reasoner 30-56s/个，Judge 12-84s/个，Proposer 266-304s/个(最慢)，Generator 111-261s/个。Proposer+Generator是瓶颈，占总时间60%+。batch并行可有效压缩Reasoner/Judge阶段。3轮×3题≈45个子Agent，总耗时约10-15分钟。
8. **上下文压缩是必须的**：5740-token的PDF原文直接传给子Agent时部分Reasoner超时。skill应在Step2(Challenger)和Step3(Reasoner)前加上下文压缩步骤：提取核心事实和关键术语，删引文原文，压缩到≤2000 tokens。
