# 多源 Skill 融合方法论

> 从 cafe-design（融合 huashu-design + taste-skill + emilkowalski）的实战中提炼。

## 什么时候融合 vs 手工设计

| 场景 | 用什么 | 理由 |
|---|---|---|
| 三个skill覆盖设计全流程的不同阶段 | ✅ 融合 | 天然流水线（选风格→实现→审查） |
| 三个skill控制哲学冲突（禁止vs推荐vs评分） | ✅ 融合但Phase路由分离 | 各阶段内嵌对应规则，不互相干扰 |
| 需要跨skill分析+架构设计 | ❌ 手工设计+darwin | 融合需人工判断，不是自动蒸馏 |
| 单个skill功能简单独立 | ❌ 不融合 | 直接用即可 |

## 融合的核心矛盾与解法

### 矛盾1：控制哲学冲突

- taste-skill："别让AI暴露默认审美"→ 大量禁止
- emilkowalski："我知道怎么做对"→ 决策树+数值
- huashu-design："给你3个方向你选"→ 推荐闭环

**解法**：Phase路由分离。推荐（Phase2）/禁止（Phase3）/审查（Phase4）各管一段。

### 矛盾2：体量爆炸

三个skill加起来~10000行。一个SKILL.md这么长，context被吃满。

**解法**：主文件+引用分层。
- 主文件只放核心规则和路由入口（≤400行）
- 大段内容拆到references/按需加载
- AI按Phase路由加载，不一次性吃满

### 矛盾3：主角冲突

- emil有固定开场白
- taste无人格
- huashu署名"花叔出品"

**解法**：去掉个人开场白/署名，统一为中性身份。

## 融合后的架构模式

```
[融合skill名]/
├── SKILL.md              # 主控文件（Phase路由+核心规则+关键数值）
├── references/
│   ├── [源skill A精简版].md   # 阶段1引用
│   ├── [源skill B精简版].md   # 阶段2引用
│   ├── [源skill C精简版].md   # 阶段3引用
│   └── [审查清单].md          # 阶段4引用
└── test-prompts.json
```

**关键设计**：主文件自带最常用数值（如动画的cubic-bezier值），写代码时不用每次加载references。

## 融合 vs nvwa 蒸馏

| 维度 | 融合（cafe-skill骨架） | nvwa蒸馏 |
|---|---|---|
| 输入 | 多个已有skill | 人名/主题 + 调研语料 |
| 核心机制 | Phase路由分离+引用分层 | 6Agent并行调研+三重验证 |
| 产出 | 融合型工具skill | 人物perspective skill |
| 适用 | 已有多个skill要整合 | 需要编码某人的思维框架 |

## 单体skill拆分：路由器+子skill架构

> 从 cafe-aiworkshop（760行/18.6k字符单体）拆分为 1个路由器+4个子skill 的实战中提炼。

### 什么时候拆分

| 信号 | 说明 |
|---|---|
| 主文件超400行/15k字符 | cafe-skill自检第8项不通过 |
| 同一规则散落多处（≥10次重复） | cafe-skill自检第12项不通过 |
| 模块间有清晰边界且可独立使用 | 拆分后每个子skill有独立价值 |
| 用户需要"只用某一部分" | 拆分后可单独触发 |

### 拆分方法

1. **识别可独立模块**：找有清晰输入/输出边界的Phase组（如四模块各有独立产出物）
2. **设计依赖链**：模块间有依赖时，子skill声明"前置依赖"，主路由器负责补齐
3. **每个子skill按cafe-skill完整模式自检**：10要素全有（Frontmatter/TL;DR/检查点/失败模式/反模式/Out of Scope等）
4. **主skill变路由器**：只保留模式切换+路由表+反模式+防护机制+共享资源索引，≤400行
5. **templates/references归属**：每个子skill复制自己需要的templates到自身目录；共享references留在主skill目录，子skill通过相对路径引用
6. **related_skills互引**：每个子skill的frontmatter填related_skills指向兄弟和主skill

### 拆分后的架构

```
[主skill-路由器]/
├── SKILL.md              # 路由器（模式切换+路由表+反模式+共享资源索引）
├── references/           # 共享：案例、调研、原始语料
└── sources/              # 原始材料

[子skill-A]/
├── SKILL.md              # 独立模块（10要素完整）
└── templates/            # 该模块专属模板

[子skill-B]/
├── SKILL.md
└── templates/
```

### nvwa生成skill的系统性缺陷

nvwa蒸馏的skill（如cafe-aiworkshop）结构完整但系统性不满足cafe-skill容器规范：

| cafe-skill自检项 | nvwa产出典型问题 | 修复方法 |
|---|---|---|
| 第8项 分层 | 主文件760行/18.6k，大段方法论塞在主文件 | 拆分到references或拆为子skill |
| 第7项 反模式 | 无"反模式黑名单"集中索引 | 从pitfall中提取，集中到独立章节 |
| 第4项 检查点 | 有推进条件但无🔴视觉标记 | 给已有检查点加🔴符号 |
| 第12项 无重复 | "聚焦模式"出现10次，"已有资产"12次 | 每个规则只在一个地方定义，其他地方引用 |
| 第1项 Frontmatter | 缺version/author/license/metadata | 补全peer字段 |
| 第5项 具体性 | "建议"出现≥3次 | 改命令式："必须""禁止""立即" |

**结论**：nvwa造的skill → 用cafe-skill自检 → 不通过项手工修复 → 可选darwin优化。流水线：nvwa生成→cafe-skill自检→修复→darwin优化。

## 多章节源文档批量建skill模式

> 从《设计总负责人培训教材》22章→23个skill（1统领+22子skill）的实战中提炼。

### 什么时候用

| 信号 | 说明 |
|---|---|
| 源文档有≥10个章节，每章独立成体系 | 如培训教材/操作手册/白皮书 |
| 每章内容100-2000行不等 | 值得独立浓缩 |
| 用户明确要求"每章一个skill" | 不要合并为1个skill带多个references |

### 创建流程

1. **统领skill先建**：读前言/目录，提取全局框架→创建路由skill（TL;DR路由表+Phase流程+Quick Reference+Pitfalls），不带references
2. **子skill批量创建**：用delegate_task派3个并行子Agent，每个负责7-8个章节。每个子Agent：read_file读源文件→浓缩为SKILL.md（100-200行）→skill_manage(action='create')
3. **原文备份**：每个子skill目录下复制原文到`references/original-text.md`，SKILL.md末尾加`## References`指向它
4. **统领skill更新**：路由表从指向references改为指向22个子skill名

### 关键设计

- **浓缩版SKILL.md**：只保留设总/AI执行需要的规则和判断标准，砍掉冗长原文复述。数值保留原值（如"石材≤1.5m²"不能改）
- **原文备查**：`references/original-text.md`存放完整原文，AI先读浓缩版快速定位，需查规范条文/参数上下文时加载原文
- **两步加载**：SKILL.md（快速定位）→original-text.md（深度查询）

### 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 把22章合并为1个skill+4个references | 浓缩过度+原文不可查+用户不满意 | 每章独立skill+原文备份 |
| 子skill不带原文 | 想查规范条文时无法回溯原文 | 每个skill目录下复制original-text.md |
| 统领skill自带references | 与子skill内容重复 | 统领skill只做路由，不含references |

## 双Agent考试法验证skill质量

> 从对23个设总skill进行两轮30题考试中提炼的方法论。

### 方法

1. **出题**：设计10-20道考题，覆盖不同skill和不同难度（低/中/高）
2. **并行双Agent**：
   - Agent A（考生）：只读SKILL.md浓缩版答题——测试浓缩版信息完整度
   - Agent B（裁判）：读references/original-text.md原文出标准答案——评分基准
3. **对比评分**：三个维度
   - 覆盖率（40%）：浓缩版是否覆盖原文答案要点
   - 准确性（30%）：数值/条件/流程是否准确无错
   - 遗漏（30%）：原文有但浓缩版没有的关键信息
4. **修复+复测**：得分<90的题→patch修复对应skill→出复测题验证修复效果

### 评分标准

| 得分 | 含义 | 动作 |
|---|---|---|
| 90-100 | 浓缩版充分覆盖 | 无需修复 |
| 70-89 | 有遗漏但不影响核心使用 | 按需修复 |
| <70 | 关键信息丢失 | 必须修复 |

### 常见问题类型

| 问题 | 根因 | 修复方法 |
|---|---|---|
| 浓缩过度丢条目 | 把原文的N条列表压缩为M类（M<N） | 补回完整N条 |
| 表述偏差 | 浓缩版归纳与原文术语不一致 | 按原文原表述修正 |
| 阶段混在一起 | 三阶段信息合并未区分 | 按阶段分开列述 |
| 遗漏具体情形 | 只写处理方式未列具体情形 | 补充原文的具体情形清单 |
