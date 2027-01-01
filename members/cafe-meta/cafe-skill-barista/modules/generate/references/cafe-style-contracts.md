# L3 / 跨技能流水线契约细则（仅重档按需读）

本文件沉淀 Cafe 多技能工程的交接规范。只在生成的目标是 L3（跨 3+ 技能、多角色并行、长任务可恢复）时把这些块写进目标技能；L1 不要读也不要套。

## 1. `task_pack.json` 最小状态契约

一个任务目录只放一份 `task_pack.json`（运行状态）和材料文件（事实）。不要把两者混在一个 JSON 里。

```json
{
  "schema_version": "task_v1",
  "task_id": "topic_20270101_170000",
  "task_dir": "/absolute/workspace/tasks/topic_20270101_170000",
  "workspace_root": "/absolute/workspace",
  "choices": {
    "execution_depth": "standard",
    "output": "report"
  },
  "state": {
    "status": "preparing",
    "current_stage": "entry",
    "completed_stages": [],
    "artifacts": {},
    "last_error": null,
    "updated_at": "2027-01-01T17:00:00+08:00"
  },
  "created_at": "2027-01-01T17:00:00+08:00"
}
```

**字段纪律（写进生成技能正文）**：
- `schema_version` 必填；改名或删字段时递增主版本，并保留旧兼容字段映射（如旧 `mode` 字段），避免下游静默断链。
- 阶段开始只更新 `current_stage/status/updated_at`；完成时把阶段名追加进 `completed_stages`，把真实产物绝对路径写入 `artifacts`；失败写 `last_error`。
- 部分完成（如 HTML 成了、导出 PPTX 失败）：`status = "partial"`，保留已有产物，不删除、不伪造缺失产物路径。

**目录唯一性铁律（防止模型自行拼接路径导致双工作区）**：
1. 用 `pwd -P`（或宿主返回的真实绝对路径工具）解析 `workspace_root`，把命令**实际返回的完整路径**逐字记下；不得自行删掉末尾的 `output`、`workspace` 等目录名。
2. 唯一任务目录 = `<workspace_root>/tasks/<topic>_<YYYYMMDD_HHMMSS>`（或指定工作根目录）。
3. 创建后立即解析并回显绝对 `task_dir`，写入 `task_pack.task_dir`；后续所有读写与派单逐字复用该值。
4. 技能安装目录只读；不把产物写进 Skill 目录、`/tmp` 或 home 根目录。

## 2. 断点恢复规则（可直接复制块）

```markdown
## 恢复规则
当用户给出任务目录，或当前目录存在 `task_pack.json` 时：
1. 读取 `task_pack.json` 与磁盘实际文件列表。
2. **磁盘真实产物优先于状态字段**：状态字段滞后但产物已存在且通过校验时，不重做该阶段。
3. 从「最早一个必要产物确实缺失或校验未通过」的阶段继续执行。
4. 用户修改上游契约（如大纲）后，只失效其下游受影响产物；材料解析等独立上游不重跑。
5. 不创建 `task_pack_v2.json`、`*_final2.md` 或第二个任务目录。
```

## 3. 角色卡与派单模板

目录结构：

```
skill-name/
├── SKILL.md
├── agents/
│   ├── researcher.md
│   ├── writer.md
│   └── reviewer.md
└── scripts/
    └── validate_outputs.py
```

角色卡（`agents/<role>.md`）固定四节：`输入（只读哪些绝对路径）/ 职责与边界 / 输出契约（写到哪个绝对路径、字段结构）/ 自检与失败处理`。

派单 payload 模板（主控派给每个子代理的消息原文）：

```text
先读取 <SKILL_DIR>/agents/<role>.md 并严格遵守。
原始需求：{query}
language: {language}
format: {format}
任务目录（绝对路径）：{task_dir}
输入文件（绝对路径）：{input_paths}
你的输出路径（绝对路径）：{output_path}
write_scope（只允许写入的路径）：{write_scope}
要求：只把结果写入上述输出路径；返回时只给「产物绝对路径列表 + 未解决限制（≤5 条）」，不要在回复里粘贴全文。
```

## 4. 宿主工具映射表模板

当技能会在多种 agent 宿主（WorkBuddy / Claude Code / Hermes / Codex 等）运行，在 L3 主控正文放一张映射表：

```markdown
| 工具概念（正文统一用词） | 宿主 A 工具名 | 宿主 B 工具名 | 翻译要点 |
|---|---|---|---|
| 执行命令 | bash | terminal / execute_command | 统一 `python3`/`python` 兜底 |
| 读取文本 | Read | read_file | 路径必须为绝对路径 |
| 视觉看图 | inspect_images | vision_analyze | 每张图一次调用，输出语言沿用 language |
| 委派子代理 | Task / sub_agent | delegate_task | task 自包含，显式携带 write_scope |
```

声明一句：**「本表只翻译工具名称与参数形态；各角色的质量、边界与交付判据不因宿主变化而放宽。」**

## 5. 多技能入口与内部模块的 frontmatter 治理

入口技能与内部不可直调技能用 `metadata` 区分（宿主支持则读，不支持也无副作用）：

```yaml
metadata:
  tier: 1
  category: scene
  user_visible: true    # 入口技能写 true；只供上游调用的内部阶段技能写 false
triggers:
  - "用户真实会说的话"
```

内部阶段技能的 description 只写**前置与交接**（如「仅在 `<entry-skill>` 已写入 `<产物>` 后由上游调用」），避免用户一句话绕过流水线直接触发内部环节。
