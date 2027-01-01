# 批量从源文档创建skill系列 + 质量验证

> 从"设计师总负责白皮书22个子文件夹→23个skill"实战中提炼。

## 1. N+1 架构模式

当用户说"根据N个文件夹/章节生成skill并统领成一个skill"时：

**用户期望**：N+1个skill = N个独立子skill + 1个统领路由skill

**错误做法**：只造1个skill，把N份内容塞进references/。用户会问"为什么只有两个"。

**正确流程**：
1. 先造统领skill（skill_manage create），SKILL.md含TL;DR路由表指向N个子skill
2. 统领skill不自带references——子skill各自持有内容
3. 并行派子Agent（delegate_task，3个一批，每批7-8个）创建N个子skill
4. 每个子skill目录结构：`SKILL.md`（浓缩版100-200行）+ `references/original-text.md`（原文全文）
5. 子Agent回来后，用write_file给每个子skill的SKILL.md末尾追加References段落指向原文

## 2. 两层加载架构

每个子skill内部是两层：

```
[子skill名]/
├── SKILL.md                      # 浓缩版（100-200行）
│   → 设总视角提炼，表格+bullet list，改变原文叙述结构
│   → 只保留AI执行需要的规则和判断标准，砍冗长原文复述
│   → 末尾有 ## References 段落指向原文
└── references/
    └── original-text.md          # 原始培训教材全文（22KB-186KB）
        → 需查规范条文原文/参数上下文/完整流程时加载
        → 用 skill_view(name='<skill>', file_path='references/original-text.md') 加载
```

**加载策略**：先读SKILL.md浓缩版快速定位→需要细节时加载原文。

## 3. 浓缩规则

**可以浓缩的**（叙述性段落→表格/bullet list）：
- 原文用大段文字描述的流程 → 改为编号步骤
- 原文用段落描述各专业配合 → 改为"专业→要点"表格
- 原文重复阐述的理念 → 提炼为3-5条核心理念

**不能浓缩的**（列举项保留完整数量）：
- 原文有"12个时间节点" → 浓缩版必须列全12个，不能压缩为6类
- 原文有"13项输入资料" → 浓缩版必须列全13项
- 原文有"7项审查内容" → 浓缩版必须列全7项
- 原文有具体数值（如"≤1.5m²""≥3.2m""≤250m"）→ 原样保留，改了就失准

**判断标准**：列举项是设总的工作工具/检查清单，少一条就漏一项工作。叙述段是理解性内容，可以精简。

## 4. 双Agent考试验证法

skill造完后验证质量的非平凡方法：

**原理**：两个独立Agent——一个只读浓缩版答题（考生），一个读原文出标准答案（裁判）。对比评分暴露浓缩版的遗漏。

**流程**：
1. 设计10道考题，覆盖不同子skill和不同难度（低/中/高）
2. 并行派两个子Agent：
   - Agent A（考生）：每道题先skill_view加载对应skill的SKILL.md，基于浓缩版回答。规则：不能加载references/original-text.md
   - Agent B（裁判）：每道题先read_file读取对应skill的references/original-text.md，从原文提取标准答案。标注原文出处
3. 两份答卷回来后逐题对比，三维评分：
   - 覆盖率（40%）：浓缩版是否覆盖原文答案要点
   - 准确性（30%）：数值/条件/流程是否准确
   - 遗漏（30%）：原文有但浓缩版没有的关键信息
4. <90分的skill逐个修复（patch补回遗漏内容）

**实战数据**（arch-designer系列23个skill）：
- 考生Agent：2次API调用，100s完成
- 裁判Agent：2次API调用，197s完成
- 首次评分：91.5/100（9/10完整覆盖，Q1部分覆盖）
- 发现3个问题：Q1时间节点从12压缩为6丢半/ Q7三管控内容表述偏差/ Q9三阶段提资混在一起
- 修复后预期：97+/100

## 5. 并行子Agent批量创建的实操参数

```
delegate_task(tasks=[...])  # 最多3个并发
```

- 每个子Agent负责6-8个skill
- 每个skill约100-200行，子Agent读原文→提取设总视角知识→skill_manage create
- 子Agent toolsets: ["file", "skills"]
- 3个子Agent并行约5-7分钟完成20个skill
- 原文复制到references/用Python脚本（shutil.copy2）批量执行，不靠子Agent
- SKILL.md追加References段落可以再派1个子Agent批量处理22个文件

## 6. 统领skill（路由器）设计

统领skill不持有任何知识内容，纯路由：

- **TL;DR路由表**：N行，每行"用户说什么→加载哪个子skill"
- **Procedure各Phase**：指向对应子skill而非references
- **Quick Reference**：设总常用速查表（签字项/输入资料/审查内容等）
- **Pitfalls**：全局性陷阱（不与子skill重复）
- **References段落**：说明"每个子skill目录下有original-text.md，需查原文时加载"
- **description**：≤60字符，说明"路由至N个子skill"

## 7. 原文复制后删除自带references

如果统领skill先造时自带了references文件（因为当时子skill还没建），子skill建完后必须：
1. 删除统领skill的所有references文件（skill_manage remove_file）
2. 更新统领skill的SKILL.md，路由表从指向references改为指向子skill
3. 编辑方法：skill_manage edit（提供完整SKILL.md内容）或多次patch

## 8. Skill修复时的patch截断陷阱

用patch工具修改已有子skill的SKILL.md时（如从考试反馈修复遗漏内容），fuzzy matcher可能只匹配行首部分（如`**验收阶段**`不含冒号后描述），导致行尾内容被静默丢弃。实测中一次插入操作导致5次follow-up patch修复被截断的描述文字。

**预防规则**：
- old_string必须包含完整行（从行首到换行符前的最后一个字符）
- 在两行之间插入内容时，用上下两行完整文本作为锚点，不用部分行匹配
- 每次patch后立即read_file修改区域，验证无内容丢失
- 如发现截断，用patch补回完整行（old_string=截断的行首部分，new_string=完整行）
