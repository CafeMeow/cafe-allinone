# cafe-allinone 集合 Skill 包规划

版本：v0.1（规划稿）｜日期：2027-01-01｜状态：待拍板，尚未落地代码

---

## 1. 结论摘要

1. **形态**：`cafe-allinone` 是一个可整体安装、可整体分发的 Skill 合集包（monorepo of skills）。顶层只有一个注册入口 `cafe-allinone/SKILL.md`，包内 `members/` 下并列 6 个成员技能，各自保留完整目录（`SKILL.md`、`scripts/`、`references/`、`assets/`），**成员之间可以相互引用**。
2. **成员**：元技能 `cafe-skill-barista`（Skill 定义与分布式写法），业务成员 `cafe-deep-research`（搜索采集）、`cafe-data`（多模态读取）、`cafe-ppt-barista`（PPT）、`cafe-image-studio`（生图与改图）、`cafe-code-video`（代码视频）。
3. **引用机制**：用 `@成员` / `@成员:能力` 两种代号书写引用，解析顺序为「包内 `members/<name>/SKILL.md` → 宿主已装同名 Skill → 按该成员声明的降级梯子」。跨成员只允许三种接口：子代理派单、脚本 CLI、文件交接单（handoff）。禁止跨成员 import Python 模块。
4. **最大新建项**：`cafe-data` 目前不存在。它由 4 个 `cafe-da-*`（excel-workflow、large-file-analysis、non-spreadsheet-analysis、image-caption）收编为一个聚合成员，含 table / doc / image 三个已实现分支与 media 占位分支。
5. **体量**：整包约 253 MB，其中 `cafe-ppt-barista` 占 218 MB（中文字体 133 MB + `export_pptx/node_modules` 79 MB），`cafe-image-studio` 25 MB。v1 接受该体积，开发期用目录联接（junction）挂载，发布期整包复制。
6. **已知断链需修**：`cafe-deep-research` 硬编码 `{plugin_skills_dir}/cafe-ppt-standard/...` 与 `cafe-prepare-citations/...`，其中 `cafe-ppt-standard` 已并入 `cafe-ppt-barista/modules/standard`，独立目录不存在；`cafe-ppt-barista` 的 deep 档仍按「宿主是否安装 cafe-deep-research」查找。这两处由 allinone 引用协议统一接管。

---

## 2. 定位与边界

**做**：把六个 Cafe 技能装进一个包，统一入口、统一运行目录、统一跨成员引用与交接契约；支持单域直调与跨域流水线。

**不做**：
- 不把六个成员合并成一个巨型 `SKILL.md`。成员仍是一等文件，只是挂在同一个包根下。
- 不改变各成员内部的模块铁律。`cafe-skill-barista` 的 5 个内部模块（generate/ctx2skill/persona/exam/evolve）、`cafe-ppt-barista` 的 9 个内部模块（entry/story/standard/dazzle/creative/native-template/tools/doctor/workbench）仍包内自闭环，由成员自己的 `SKILL.md` 路由。
- 不把 `cafe-allinone` 与已安装的 `~/.workbuddy/skills/cafe-all` 混同。后者是 39 个独立技能的容器目录；`cafe-allinone` 是带根路由的一个包。

**与既有包的关系**：工作区 `D:/AI/sn-all/cafe-*` 是各成员的上游源包；`members/` 内是受 pin 约束的镜像副本。成员文件不在 allinone 包内手改，改动回源包完成，再用 `allinone.py sync` 写入。

---

## 3. 包结构

```text
cafe-allinone/
├─ SKILL.md                     # 根路由：唯一顶层注册入口，name: cafe-allinone
├─ README.md
├─ registry.yaml                # 成员、别名、能力、依赖边、pin 的唯一真源
├─ scripts/
│  └─ allinone.py               # init / status / resolve / check / graph / sync / link / admit
├─ references/
│  ├─ architecture.md           # 分层与所有权
│  ├─ reference-protocol.md     # @引用语法、解析顺序、禁止项
│  ├─ handoff-contract.md       # 跨成员交接单 schema
│  └─ routing-matrix.md         # 意图 → 成员 / 管线
├─ adapters/
│  ├─ cafe-skill-barista.md     # 外置包内适配头（派单时随 module_skill_path 一并下发）
│  ├─ cafe-deep-research.md
│  ├─ cafe-data.md
│  ├─ cafe-ppt-barista.md
│  ├─ cafe-image-studio.md
│  └─ cafe-code-video.md
├─ members/
│  ├─ cafe-skill-barista/       # 原包镜像（5 modules + barista.py）
│  ├─ cafe-deep-research/       # 原包镜像（agents/schemas/scripts/workbench-runtime）
│  ├─ cafe-data/                # 新建聚合成员（见 §4.3）
│  ├─ cafe-ppt-barista/         # 原包镜像（9 modules + fonts）
│  ├─ cafe-image-studio/        # 原包镜像（studio.py + assets/web）
│  └─ cafe-code-video/          # 原包镜像（capture.mjs 等）
├─ shared/
│  └─ schemas/                  # 跨成员只读 schema（handoff.schema.json 等）
└─ tests/
   ├─ route-prompts.json        # 根路由评测集（期望 member/pipeline 标注）
   └─ smoke/                    # 端到端冒烟脚本
```

**分层约定**：根 → 成员 → 成员内部模块，最多三层。根只读 `registry.yaml`、`adapters/` 与成员 `SKILL.md`，不预读成员的所有 `references/` 与子模块；进入某成员才展开其下一层。

---

## 4. 成员规格

### 4.1 总表

| 代号（id） | 别名 | 层 | 目录 | 入口 | 主产物 | 体量 | 来源 |
|---|---|---|---|---|---|---|---|
| `cafe-skill-barista` | `barista` | 元 | `members/cafe-skill-barista` | `SKILL.md` + `scripts/barista.py` | 新技能目录、check 裁决、exam 报告、evolve 结果 | ~0.5 MB | 原包 |
| `cafe-deep-research` | `research` | 核心 | `members/cafe-deep-research` | `SKILL.md`（quick/normal/heavy） | `report.md`、evidence/outline JSON、可选演示文稿 | 4 MB | 原包 |
| `cafe-data` | `data` | 核心 | `members/cafe-data` | `SKILL.md`（三分支） | 结构化表、抽取文本、图片取数 JSON、profile | ~4 MB | 新建聚合 |
| `cafe-ppt-barista` | `slides` | 核心 | `members/cafe-ppt-barista` | `SKILL.md`（9 模块） | `.pptx` / HTML deck / 大纲 | 218 MB | 原包 |
| `cafe-image-studio` | `image` | 核心 | `members/cafe-image-studio` | `SKILL.md` + `scripts/studio.py` | 图片 PNG/WebP、prompt 记录、案例条目 | 25 MB | 原包 |
| `cafe-code-video` | `video` | 核心 | `members/cafe-code-video` | `SKILL.md` + `scripts/capture.mjs` | MP4、SPEC.md、VERIFY.md | 1 MB | 原包 |

代号与目录名统一小写 kebab（`cafe-deep-research`、`cafe-image-studio`），展示名保留 `Cafe-Deep-Research`、`Cafe-Image-Studio`。原因：Windows 文件系统大小写不敏感，同时存在两种写法会产生重复技能与引用歧义。

### 4.2 元技能 `cafe-skill-barista`

职责两条线：
- **Skill 定义**：Cafe 工程风格（L1 轻档 50–150 行 / L2 中档 / L3 重档）、frontmatter 契约、输入契约、8 项静态机检（`cafe-check.py`）。
- **分布式写法**：主控—模块结构、`run_dir` + `task_pack.json`、子代理派单 payload（传路径不传正文、写域互斥）、降级梯子（native → bundled → none）、磁盘产物验收。

在本包里它多一项职责：**成员准入**。新技能进 `members/` 需经 `allinone.py admit`，校验 frontmatter `name` 与目录名一致、通过 barista check、登记 registry 并分配代号。

### 4.3 新建成员 `cafe-data`

对外一个入口，对内三个已实现分支和一个占位分支：

| 分支 | 能力代号 | 收编来源 | 处理对象 | 产物 |
|---|---|---|---|---|
| table | `@cafe-data:table` | `cafe-da-excel-workflow`（常规）、`cafe-da-large-file-analysis`（≥1 万行走 Parquet 流式） | xlsx / xls / csv | DataFrame、清洗与统计结果、带格式导出 |
| doc | `@cafe-data:doc` | `cafe-da-non-spreadsheet-analysis` | docx / doc / pdf / pptx / ppt | 抽取文本与表格、结构统计、格式检查 |
| image | `@cafe-data:image` | `cafe-da-image-caption` | png / jpg / webp 等 | 图片描述 JSON、图表/表格取数 CSV |
| media | `@cafe-data:media` | 无，v1 占位 | 音频 / 视频 | 契约先定义，能力状态 `none`，调用即明确回报不支持 |

分界规则：**读**归 `cafe-data`（取数、抽取、理解），**写**归 `cafe-image-studio`（生成、编辑、风格）。图片的 OCR 与图表取数走 `@cafe-data:image`，图片的生成与改图走 `@cafe-image-studio`。

旧名兼容：`cafe-da-excel-workflow` → `@cafe-data:table`，`cafe-da-large-file-analysis` → `@cafe-data:table`（大文件子路径），`cafe-da-non-spreadsheet-analysis` → `@cafe-data:doc`，`cafe-da-image-caption` → `@cafe-data:image`，写进 registry 的别名表，旧触发词不失效。

生成方式：用 `cafe-skill-barista` 的 generate 产 L3 主控（含分支路由表、输入契约、降级梯子），三个分支以原包整目录放入 `members/cafe-data/branches/{table,doc,image}/` 并加分支适配头。原包脚本一行不改。

### 4.4 业务成员的边界声明（写进各自 adapter）

| 成员 | 接收 | 转交 |
|---|---|---|
| research | 跨源取证、竞品/行业/政策研究、事实核查 | 一句话摘要、单一来源整理 → 直答；成稿排版 → `@cafe-ppt-barista` |
| data | 文件取数、清洗、统计、跨文档汇总 | 纯问答、生图 → 对应成员 |
| slides | 做/改/体检 PPT、套母版、HTML deck、讲稿 | 深度研究 → `@cafe-deep-research`；整页配图 → `@cafe-image-studio`；表格素材 → `@cafe-data` |
| image | 生图、改图、风格案例迭代、批量出图 | 图表取数 → `@cafe-data:image`；视频 → `@cafe-code-video` |
| video | 代码渲染的讲解片、动效、宣传片、配乐同步片 | 实拍/大模型视频片段 → 明确拒绝；网页叙事 → `cafe-motion-html`（包外） |
| barista | 造/萃/融合/考/进化 Skill | 业务任务本身 → 对应业务成员 |

---

## 5. 相互引用协议（核心）

### 5.1 引用语法

| 写法 | 含义 | 示例 |
|---|---|---|
| `@cafe-deep-research` 或 `@research` | 委托成员（子任务级） | "取证走 `@research`，档位 normal" |
| `@cafe-ppt-barista:story` | 调成员内某条已声明能力；成员自行路由到内部模块 | `@cafe-ppt-barista:story` → `modules/story/SKILL.md` |
| `@cafe-data:table` | 同上，能力在分支上 | 表格分析 |
| `artifact://<run_id>/<member>/<file>` | 引用上游产物，按 handoff 单据读取 | `artifact://.../cafe-deep-research/report.md` |
| `shared://schemas/handoff.schema.json` | 只读共享规范 | 交接单 schema |

能力代号集合由 registry 的 `capabilities` 段声明，未声明的能力不可引用。

### 5.2 解析顺序（三种环境同一份文档）

```text
resolve(ref) →
  1) 包内：<PKG_ROOT>/members/<name>/SKILL.md 存在  → 读该文件 + adapters/<name>.md，按包内模式执行
  2) 宿主：宿主技能根存在同名已安装 Skill        → 用宿主 Skill 机制触发（独立安装回退）
  3) 缺失：读 registry.members[name].degrade      → 执行降级（如 research 走宿主多轮联网检索；data:media 直接回报不支持）
```

由此解决现有的两类引用写法：
- `cafe-ppt-barista` 内部「查找宿主已安装的 cafe-deep-research，未装则多轮检索」→ 第 1 级命中包内成员，第 3 级保留原降级。
- `cafe-deep-research` 的 `{plugin_skills_dir}/cafe-ppt-standard/...` 与 `cafe-prepare-citations/...` → 改为 `@cafe-ppt-barista:workbench` 与 `@cafe-deep-research:prepare-citations`，指向包内真实路径。`cafe-ppt-standard` 已并入 `cafe-ppt-barista/modules/standard`，该断链必须修。

### 5.3 三种允许的接口

1. **子代理派单**：payload 沿用 barista 的 3.1 契约，增加两个字段：`member`（成员代号）与 `adapter_path`（`<PKG_ROOT>/adapters/<name>.md`）。子代理返回只回产物路径、3 行摘要、是否 partial。
2. **脚本 CLI**：成员对外暴露的脚本（如 `cafe-image-studio/scripts/images.py`、`cafe-ppt-barista/modules/tools/...`）通过绝对路径调用，参数以各成员文档为准。
3. **文件交接单（handoff）**：跨成员产物一律落盘到 `run_dir/artifacts/<member>/`，并用 `handoff.json` 描述，下游只按单据读路径。

**禁止**：跨成员 `import` 对方 Python 包或模块；跨成员读写对方缓存目录；成员 A 修改成员 B 的文件；成员反向调用根路由。需要复用实现时，走对方 CLI 或把能力提升为带契约的 `capabilities` 条目。

### 5.4 依赖图（运行态，必须无环）

```text
cafe-deep-research   cafe-data (:table :doc :image)   cafe-image-studio
        │                    │                              │
        └──────────┬─────────┴──────────────┬───────────────┘
                   ▼                        ▼
            cafe-ppt-barista          cafe-code-video
```

- 边全部是软依赖（`uses`）：`cafe-ppt-barista` → research / data / image；`cafe-code-video` → research / data / image。缺任一成员或能力不可用时按 `degrade` 降级，不阻断主流程。
- research、data、image 不依赖 slides / video，保证无环。
- 治理关系单独成图：`cafe-skill-barista` → 每个成员（generate / check / exam / evolve / admit），只在开发态与校验态触发，运行态业务链路不调用元技能。

**与 barista 铁律的关系**：barista 的「只用包内模块、禁调外部同名 Skill」约束的是**成员内部**的 modules；allinone 允许的是**成员之间**的显式引用。两层规则不冲突。barista 产出的独立新技能不自动获得跨成员引用权，入册 `members/` 后才拥有。

### 5.5 外置适配头

不改成员 `SKILL.md` 正文，每个成员一份 `adapters/<name>.md`（≤40 行），内容五项：包内路径与代号、可被引用的 capabilities、可调用的外部成员（`uses`）、降级表、宿主工具映射（`python3`→`python`、子代理工具、文件工具）。派单时与成员 `SKILL.md` 路径一并下发。成员文件因此与源包保持字节一致，`sync` 可整包覆盖。

### 5.6 registry.yaml（唯一真源，草案）

```yaml
schema: cafe-allinone/registry.v1
package:
  name: cafe-allinone
  display: Cafe-AllInOne
  version: 0.1.0
  root_skill: SKILL.md

members:
  - id: cafe-deep-research
    aliases: [research]
    role: core                # meta | core
    path: members/cafe-deep-research
    entry: members/cafe-deep-research/SKILL.md
    adapter: adapters/cafe-deep-research.md
    provides: [research:report, research:evidence, research:quick]
    requires: []
    uses: []
    optional: [prepare-citations]
    degrade: host-websearch
    upstream: D:/AI/sn-all/cafe-deep-research
    pin: {version: "x.y.z", tree_sha256: "<sync 时计算>"}

  - id: cafe-ppt-barista
    aliases: [slides]
    role: core
    path: members/cafe-ppt-barista
    entry: members/cafe-ppt-barista/SKILL.md
    adapter: adapters/cafe-ppt-barista.md
    provides: [slides:deck, slides:outline, slides:edit, slides:lint, slides:workbench, slides:doctor]
    requires: []
    uses: [cafe-deep-research, cafe-data, cafe-image-studio]
    degrade: host-tools
    upstream: D:/AI/sn-all/cafe-ppt-barista
    pin: {version: "1.1.0", tree_sha256: "..."}

capabilities:
  research:report: {member: cafe-deep-research, artifact: report.md, contract: handoff-contract#research-report}
  data:table:      {member: cafe-data, branch: table}
  data:doc:        {member: cafe-data, branch: doc}
  data:image:      {member: cafe-data, branch: image}
  data:media:      {member: cafe-data, branch: media, status: planned}
  slides:deck:     {member: cafe-ppt-barista, artifact: deck.pptx}
  image:generate:  {member: cafe-image-studio, artifact: "*.png"}
  video:render:    {member: cafe-code-video, artifact: final.mp4}

aliases:
  cafe-da-excel-workflow: "@cafe-data:table"
  cafe-da-large-file-analysis: "@cafe-data:table"
  cafe-da-non-spreadsheet-analysis: "@cafe-data:doc"
  cafe-da-image-caption: "@cafe-data:image"
  cafe-ppt-standard: "@cafe-ppt-barista:standard"
  cafe-ppt-story: "@cafe-ppt-barista:story"
  cafe-ppt-dazzle: "@cafe-ppt-barista:dazzle"
  cafe-ppt-creative: "@cafe-ppt-barista:creative"
  cafe-ppt-tools: "@cafe-ppt-barista:tools"
  cafe-ppt-doctor: "@cafe-ppt-barista:doctor"
  cafe-ppt-workbench: "@cafe-ppt-barista:workbench"
  cafe-ppt-native: "@cafe-ppt-barista:native-template"

pipelines:
  T1: [cafe-deep-research, cafe-ppt-barista]
  T2: [cafe-data, cafe-ppt-barista]
  T3: [cafe-deep-research, cafe-code-video]
  T4: [cafe-data, cafe-code-video]
  T5: [cafe-image-studio, cafe-ppt-barista]
  T6: [cafe-deep-research, cafe-image-studio]
  T7: [cafe-deep-research, cafe-data, cafe-image-studio, cafe-ppt-barista, cafe-code-video]
```

`pipelines` 只声明有序成员序列，实际编排步骤由根路由按 handoff 契约逐段推进。

---

## 6. 运行态契约

### 6.1 统一 run_dir

```text
<project>/cafe-runs/<YYYYMMDD-HHMMSS>-<slug>/
├─ task_pack.json            # 状态（字段见下）
├─ registry.lock.json        # 本次运行锁定的成员 pin 快照
├─ handoff/
│  ├─ H001-research-to-slides.json
│  └─ H002-slides-to-user.json
├─ artifacts/
│  ├─ cafe-deep-research/report.md
│  ├─ cafe-data/table.parquet
│  ├─ cafe-image-studio/img-01.png
│  ├─ cafe-ppt-barista/deck.pptx
│  └─ cafe-code-video/final.mp4
└─ logs/
```

`allinone.py init --base <project> --pipeline T1 --slug <短名>` 创建，stdout 第一行 `RUN_DIR: <realpath>`。run_dir 不建在名为 `skills` 的目录内。

### 6.2 task_pack.json

继承 barista 的 12 个字段语义（`schema_version`、`run_id`、`run_dir`、`route`、`target_skill`、`stage`、`modules_invoked`、`artifacts`、`verdict`、`evidence_level`、`status`、`updated_at`），追加 3 个：`pipeline`（如 `T1`）、`members_used`、`handoffs`。状态字段与磁盘冲突时以磁盘为准。

### 6.3 handoff.json

```json
{
  "schema": "cafe-allinone/handoff.v1",
  "id": "H001",
  "run_id": "20270101-190000-demo",
  "from": "cafe-deep-research",
  "to": "cafe-ppt-barista",
  "capability": "research:report",
  "artifacts": [
    {"path": "artifacts/cafe-deep-research/report.md", "media_type": "text/markdown",
     "bytes": 24813, "sha256": "…", "role": "primary"}
  ],
  "contract": "handoff-contract#research-report",
  "partial": false,
  "skipped": [],
  "created_at": "2027-01-01T19:12:00+08:00"
}
```

规则：`from` 与 `to` 只能是 registry 中已声明 `uses` 的成员对；下游读前校验文件存在与非空，能校验 sha256 时校验；单据只记路径与元数据，不塞正文。

---

## 7. 根路由与管线目录

### 7.1 根 SKILL.md 的职责

判成员 → 建 run_dir → 按 §5.2 解析引用 → 派单或直读成员入口 → 磁盘验收 → 汇报。根不写业务内容，不重述成员方法论。触发词三组：包名（`cafe-allinone`、`allinone`、全家桶、一条龙）、跨域组合请求（研究+做PPT、数据+视频）、显式的多成员编排需求。

### 7.2 路由表

| 场景 | 路由 | 说明 |
|---|---|---|
| 单域请求（做PPT / 查研究 / 读表格 / 生图 / 做视频 / 造skill） | 直接委托单一成员 | 不建 pipeline，不增加编排开销 |
| 研究 → 演示 | T1 `research → slides` | research 出 report.md，handoff 给 slides 的 entry 作材料 |
| 数据 → 演示 | T2 `data → slides` | data 出清洗表与图表数据，handoff 给 slides 的 story/standard |
| 研究 → 视频 | T3 `research → video` | research 出事实与引证，video 出分镜与渲染 |
| 数据 → 视频 | T4 `data → video` | data 出数列，video 做数据动效 |
| 图 → 演示 | T5 `image → slides` | 整页图或配图进 deck（Pour-over / Creative 出口） |
| 研究 → 图 | T6 `research → image` | 参考图采集与风格归纳，再由 image studio 生成 |
| 全链路 | T7 | 五成员接力，逐段 handoff，任一段 partial 不影响已产出的段 |
| 造 / 考 / 进化技能 | `barista` | 元层，不经过业务管线 |

非阻塞默认：根给一句推荐（管线代号 + 预计成员数）后直接执行，不为选管线加一轮问答。覆盖正式成员目录、批量退役系统技能这两类不可逆动作保留确认点。

---

## 8. 命名、版本与治理

1. **同步**：`allinone.py sync --member <id>` 从 `upstream` 整包复制并写 pin（版本 + 目录树 sha256）；`verify` 检测漂移，漂移即报告不自动覆盖。
2. **准入**：`allinone.py admit --src <目录>` 检查 frontmatter name 与目录名一致、通过 barista check、能力声明与 registry 兼容，通过后写入 `members/` 与 registry。
3. **改动归属**：成员正文与脚本只在源包改；allinone 包内允许改动的文件：根 `SKILL.md`、`registry.yaml`、`adapters/`、`references/`、`scripts/`、`tests/`、`shared/`。`cafe-data` 为包内自研成员，`upstream: self`，在包内直接维护。
4. **对外名称**：包名 `cafe-allinone`，展示名 `Cafe-AllInOne`；成员保持原 frontmatter `name` 不变。
5. **旧名退役**：`aliases` 表覆盖 4 个 `cafe-da-*` 与 8 个 `cafe-ppt-*`，旧触发词与旧引用写法继续可解析。

---

## 9. 体积与部署

| 项 | 体量 | 处理 |
|---|---|---|
| `cafe-ppt-barista` | 218 MB（fonts 133，export_pptx/node_modules 79） | v1 原样随包；v2 可做字体子集化与 node_modules 裁剪 |
| `cafe-image-studio` | 25 MB（assets/web 24） | 原样随包 |
| 其余四成员 | ~10 MB | 原样随包 |
| 合计 | ~253 MB | 开发期 junction 挂载不占双份；发布期整包复制 |

部署三档：
- **开发档**：`members/<id>` 为指向工作区源包的目录联接，改源包即时生效；`allinone.py link` 建立，`unlink` 解除。
- **发布档**：`members/<id>` 为真实副本，pin 校验通过；部署到宿主技能根（`~/.workbuddy/skills/cafe-allinone/`），根 `SKILL.md` 为唯一注册入口。
- **过渡档**：成员同时独立注册时，单域请求允许成员直触（同一份文件），跨域请求必须走根；过渡结束以 allinone 为分发单位。

---

## 10. 分期实施与验收

| 阶段 | 内容 | 验收（磁盘证据） |
|---|---|---|
| P0 冻结 | 确认 §11 待拍板项；生成 `registry.yaml` 骨架与 pin 计算脚本 | registry 字段完整；`allinone.py graph --check` 无环 |
| P1 根包与协议 | 根 `SKILL.md`、`references/` 四份、`scripts/allinone.py`（init/status/resolve/check/graph/link/sync）、6 份 `adapters/` | 根 `SKILL.md` 过 cafe-check 8 项；`resolve` 对 13 条别名与 6 成员全部命中；`check` 0 FAIL |
| P2 新建 `cafe-data` | 用 barista generate 产 L3 主控；三分支收编 4 个 `cafe-da-*`；media 占位 | `members/cafe-data/SKILL.md` 存在且过 check；三分支脚本 `--help` 返回 0；`@cafe-data:media` 明确回报不支持 |
| P3 成员适配与断链修复 | 6 份 adapter；修 deep-research 对 `cafe-ppt-standard`/`cafe-prepare-citations` 的路径引用；ppt-barista deep 档查找改为三级解析 | 全包 `grep` 旧路径 0 处悬空；被引用的脚本路径真实存在 |
| P4 验证 | 静态 check；路由评测 `tests/route-prompts.json`（≥20 条，覆盖单域 6 类、管线 7 条、拒答 3 类）；2 条端到端冒烟（T1 小主题研究→3 页 deck；T2 xlsx→3 页 deck） | 路由命中率 ≥90%；冒烟产物非空且通过各成员自检；证据等级标 E2 |
| P5 部署与收口 | 发布档部署；决定旧成员去留；写变更记录 | 新会话触发根路由正常；成员独立触发不冲突 |

---

## 11. 风险与待拍板

| 项 | 选项 | 建议 |
|---|---|---|
| 成员正文是否注入适配头 | 注入（与 ppt-barista 旧做法一致） / 外置 adapter | **外置**：成员与源包字节一致，sync 可整包覆盖；代价是派单必须带 `adapter_path` |
| `cafe-data` 边界 | 三支已实现 + media 占位 / 只登记现有 4 包不新建 | **新建聚合**：六成员数量与用户指定一致，旧名用别名保活 |
| 卫星包去留（`cafe-search-*` 8 个、`cafe-image-base`/`doctor`/`imitate`/`resume`/`to-layers`、`cafe-deepresearch-cli`、`cafe-research-report` 等） | 全部并包 / 只并流水线硬依赖者 / 全部留包外 | **只并硬依赖**：`prepare-citations` 归 research；其余留包外，registry 的 `optional` 登记，缺失按降级处理 |
| 成员名大小写 | `cafe-deep-research` / `cafe-Deep-Research` | **小写 kebab**：Windows 不区分大小写，混写会重复注册 |
| 过渡期双入口 | 只保留 allinone / 成员与根并存 | **并存到 P4 通过**，之后以 allinone 为唯一分发单位 |
| 体积治理 | v1 原样 / 立即裁剪字体与 node_modules | **v1 原样**：裁剪会影响 ppt-barista 渲染一致性，放到 v2 单独验证 |

---

## 附：本次只读清点得到的事实依据

- 工作区现有 38 个 `cafe-*` 目录，六成员中五个已有对应包，`cafe-data` 不存在，也无任何文件引用该名。
- `cafe-ppt-barista` 已是 9 合 1 自包含工作台（modules：entry/story/standard/dazzle/creative/native-template/tools/doctor/workbench），其内部仍按「查找宿主已安装 cafe-deep-research，未装则多轮检索」处理外部研究。
- `cafe-deep-research` 的 `SKILL.md`（第 145/157/178 行）与 `references/stage-library.md`（第 266 行）以 `{plugin_skills_dir}` 拼 `cafe-ppt-standard`、`cafe-prepare-citations` 路径；`cafe-ppt-standard` 独立目录已不存在。
- `cafe-da-excel-workflow`、`cafe-da-non-spreadsheet-analysis` 均在文档中按名转交 `cafe-da-image-caption`。
- `cafe-skill-barista` 现有 5 模块 + `scripts/barista.py`（init/set-stage/status/snapshot/check/export-tests/blind-prep/blind-score），主控的模块铁律只约束包内 modules，未约束包外成员，给 allinone 的成员互引留出了空间。
- 体积实测：ppt-barista 218 MB、image-studio 25 MB、deep-research 4 MB、其余各 1 MB 左右。
