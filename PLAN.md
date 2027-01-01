# cafe-allinone 规划

版本：v0.3｜日期：2027-01-01｜状态：目录归类完成，cafe-data 已按六模态重组

> v0.1 是"六个成员"的设想稿；v0.2 按实际收进来的技能重写并完成七大类归类；**v0.3 把 cafe-data 拆成六模态一人一岗**（Word / Excel / PPT / 图像 / 大文件 / PDF），并把四份外部技能笔记升级进各成员的写入章节。

---

## 1. 现状（实测，不是声明）

| 项 | 实测值 |
|---|---|
| 技能总数 | **33** |
| 大类数 | **6** |
| 总字节 | 约 **245.6 MB**（精确值见 registry `package.bytes`；`__pycache__`/`.pyc` 不计） |
| 文件数 | 约 3.6 千（精确值见 registry `package.files`） |
| `name` 与目录名一致 | 33/33 |
| 与上游字节一致 | 22/33（另有 4 个漂移、3 个改名改内容、3 个自研、1 个合并，见 registry） |
| 体积占比 | `cafe-slides` 占 **86.6%**，其中 `cafe-ppt-barista` 一家 212.4 MB |
| 包外 | `openai-docs` 已移除（vendor 不存在），不占成员名额 |

来源：`members/` 全目录遍历 + 逐文件 sha256 指纹，明细在 [registry.yaml](file:///d:/AI/sn-all/cafe-allinone/registry.yaml)。

---

## 2. 目录形态

固定两级，**大类目录与技能目录都以 `cafe-` 开头**：

```text
cafe-allinone/
├─ PLAN.md
├─ README.md
├─ registry.yaml                 # 唯一真源：分组、成员、能力、依赖边、pin、别名
├─ members/
│  ├─ cafe-meta/                 #  2 个技能  元技能
│  ├─ cafe-research/             # 14 个技能 研究与取证
│  ├─ cafe-data/                 #  6 个技能 六模态：word / excel / ppt / image-ocr / large-file / pdf
│  ├─ cafe-slides/               #  4 个技能 演示与视觉叙事
│  ├─ cafe-image/                #  6 个技能 图像生成与处理
│  └─ cafe-video/                #  1 个技能 视频
├─ scripts/                      # 校验器：pin / check_refs / check_duplicates / preflight
├─ shared/                       # duplicate-baseline.json、schemas/
├─ tests/smoke/                  # 占位
├─ references/                   # 包级协议（待填充）
├─ adapters/                     # 占位
└─ docs/                         # 方案文档
```

规则：

1. **不扁平展开**。业务技能摊在一层会看不出同类，改不动也删不掉；大类型就是目录层级。
2. **不做三层**。`members/cafe-<大类>/cafe-<技能>/` 到此为止，成员内部只允许 `modules/` `capability/` `agents/` `scripts/` `references/` `assets/` `schemas/` `prompts/` `tests/` `fonts/` 这类承载目录（`cafe-ppt-barista/modules/*`、`cafe-excel/capability/*` 即此层）。

3. **目录名 == frontmatter name**，全部 `cafe-` 前缀；外部收录包同样改名（`pdf` → `cafe-pdf`，`openai-docs` → `cafe-openai-docs`）。

---

## 3. 六大类职责与边界

| 大类 | 技能 | 职责 | 不做 |
|---|---|---|---|
| `cafe-meta` | skill-barista、cafe-update | 造 / 萃取 / 融合 / 考 / 进化 Skill；源包 → 技能库扁平部署更新 | 不接业务任务 |
| `cafe-research` | deep-research（主控）、deepresearch-cli、prepare-citations、research-report、report-format-discovery、search-{academic,code,finance,image,market-cn,social-cn,social-en,social-media,year-report} | 跨源取证、检索、竞品与行业研究、引注后处理、成品形态选择 | 不排版成稿、不生图 |
| `cafe-data` | **word、excel、ppt、image-ocr、large-file、pdf**（一模态一成员） | 读：Word 抽取改写、Excel 清洗统计与公式重算、PPT 取数填充、图片取数、超大表流式、PDF 解析生成表单 | 不生成/改图（归 `cafe-image`）、不做演示设计（归 `cafe-slides`） |
| `cafe-slides` | ppt-barista（主控，9 模块）、infographic、md-to-html-report、motion-html | 出稿：PPTX / HTML deck / 信息图 / 单页专题 / 一镜到底叙事 | 不做深度研究、不批量生图 |
| `cafe-image` | image-studio（主控）、image-base、image-doctor、image-imitate、image-resume、image-to-layers | 写：生图、改图、风格模仿、场景图、拆图层、案例库 | 不抽取数据（归 `cafe-data`） |
| `cafe-video` | code-video | 代码渲染的 MP4、动效、配乐同步片 | 不接实拍与模型视频 |

分界铁律：**读归 `cafe-data`，写图归 `cafe-image`**；`cafe-research` 只出证据不出排版；`cafe-slides` 只管演示的叙事与设计，文件级 PPT 读写归 `cafe-data/cafe-ppt`；`openai-docs` 已移除，不参与任何链路。

---

## 4. 同类型精简（A 已执行，余项待拍板）

| 候选 | 现状 | 结论 |
|---|---|---|
| **A. `cafe-data` 六模态重组** | ✅ **已执行**：原 5 个成员拆成 word / excel / ppt / image-ocr / large-file / pdf；三份 capability 升为独立成员，`pdf-analysis` 并入 `cafe-pdf`；四份外部技能笔记升级进各成员 `references/` 的写入章节；5 处写死的 caption 路径改为 `CAFE_DATA` 拼接 | 旧名全部留别名（`cafe-da-*` → 新名） |
| **B. `cafe-research` 九路检索合一层** | 9 个 `cafe-search-*`，入口脚本各自一套 | 保留 9 个源适配，建议新增 1 个检索总控统一入口 |
| **C. `cafe-research` 三件小辅助** | research-report（11.8 KB）、report-format-discovery（2.2 KB）、prepare-citations（25 KB） | 三者都是 deep-research 的上下游零件，建议收进 `capability/` |
| **D. `cafe-image` 六包分层** | studio / base / doctor 三个是基础设施，imitate / resume / to-layers 是三个具体场景 | 合成 1 个 image 主控 + 场景分支；doctor 降为 base 的 `capability/doctor` |
| **E. `cafe-slides` 保持四包** | ppt-barista 已 9 合 1；infographic / md-to-html-report / motion-html 各管一种成品 | 四者产物形态不同（PPTX / 信息图 / 专题页 / 叙事网页），方法论差异大 | **暂不合并**，只统一交接单 |
| **F. `cafe-platform` 定性** | ✅ **已执行（2027-01-01）**：整组删除，`cafe-team-harness` 与 `cafe-proactive-agent` 移出包，两大类数 7 → 6；两者无入无出，不影响其余 32 个成员 | 与前六类无创作关系 | 已删除；如需重装，Skill 仍可从上游 `cafe-all/` 与 `OpenCafe` Release 取回 |

优先级：**A 已执行 > B > D > C**。

### 4.1 A 的执行结果（2027-01-01）

重组前实测：**跨成员整块重复 0 处**，重复的是"样板动作"——同一套六个动作被手抄多遍（行数探针 5 处、门控表 2 张、中文字体块 11 处、视觉兜底调用 5 处且路径写死、`ExcelWriter` 导出 10 份、跨成员路径硬编码 5 处）。正是这次拆分的依据。

实际落地形态：

```text
members/cafe-data/
├─ cafe-word/          SKILL.md + references/docx-write.zh.md + agents/
├─ cafe-excel/         SKILL.md（含写入纪律）+ capability/ 44 叶 + references/xlsx-write.zh.md
├─ cafe-ppt/           SKILL.md + references/pptx-write.zh.md
├─ cafe-image-ocr/     SKILL.md + scripts/caption.py（全类视觉兜底）
├─ cafe-large-file/    SKILL.md（流式 + Parquet，与大文件门槛分工写清）
└─ cafe-pdf/           SKILL.md（读/写/改/表单/目检五路线）+ references/{pdf-reading.md,pdf-ops.zh.md}
```

| 变更 | 明细 |
|---|---|
| 派生新成员 | `word-analysis`、`ppt-analysis` 从 capability 升为 `cafe-word`、`cafe-ppt`，各自补 frontmatter、通用铁律、写入章节与边界 |
| 合并 | `pdf-analysis` 并入 `cafe-pdf`（解析能力成为 `references/pdf-reading.md`，SKILL.md 加"先判类型"铁律与五路线路由） |
| 改名 | `cafe-da-excel-workflow` → `cafe-excel`；`cafe-da-large-file-analysis` → `cafe-large-file`；`cafe-da-image-caption` → `cafe-image-ocr` |
| 移出并删除 | `openai-docs` 先移到 `vendor/`，随后从磁盘移除（不占名额、不参与路由） |
| 笔记升级 | 四份外部技能摘录从组级 `_references/` 分到各成员 `references/`，并抽要点写进 SKILL.md 主体 |
| 修硬编码 | 5 处 `/path/to/skills/cafe-image-ocr/scripts/caption.py` → `CAFE_DATA` 环境变量拼接 |
| 旧名保活 | `cafe-da-*` 四个旧名全部登记进 registry `aliases` |

门槛分工（全类唯一口径）：<1 万直读、1–10 万 Parquet、10–100 万流式、>1M 拆表，写在 `cafe-excel`；`cafe-large-file` 只管 ≥10 万行与多文件拼接，不重定义统计口径。

### 4.2 A 的第二阶段（已执行）：能力叶重排 + 共享脚本

**能力叶从 10 个杂类归成 8 个动作组**（44 叶不增不减，按流水线顺序）：

| 组 | 叶数 | 来源 |
|---|---|---|
| `read` 读取与探针 | 7 | 原 `excel-reading` |
| `clean` 清洗与规整 | 6 | 原 `excel-data-cleaning` |
| `filter` 筛选与提取 | 4 | 原 `excel-data-filtering` |
| `statistics` 统计计算 | 4 | 原 `excel-data-statistics` |
| `analyze` 分析与建模 | 6 | 原 `excel-data-analysis` |
| `visualize` 可视化 | 6 | 原 `excel-data-visualization` |
| `format` 格式与着色 | 7 | 原 `excel-cell-coloring`(5) + `excel-conditional-formatting`(1) + `excel-table-styling`(1) |
| `export` 导出与报表 | 4 | 原 `excel-result-export` |

**公共样板抽成 3 个脚本**（`cafe-excel/scripts/`，全部带 argparse + JSON 输出 + 退出码）：

| 脚本 | 替掉的重复 | 退出码 |
|---|---|---|
| `probe.py` | 5 处手写行数/页数探针、2 张措辞不一致的门槛表 | 0 / 2 格式不支持 / 3 打不开 / 4 空文件 |
| `viz.py` | 11 处中文字体块（原路径全是 Linux，Windows 上根本找不到） | 0 / 5 无中文字体 / 6 matplotlib 不可用 |
| `export.py` | 10 份 `pd.ExcelWriter` + 样式样板 | 0 / 2 输入格式 / 3 读取失败 / 4 空数据 / 5 写出失败 |

实测：10 项调用全部通过（含错误分支），`viz.py --selftest` 在本机正确识别 **Microsoft YaHei**。

仍待做：其余成员（word / ppt / pdf）目前只共用 `cafe-image-ocr/scripts/caption.py`，若后续出现共享样板再上提到大类层。

---

## 5. 依赖与引用

### 5.1 实测依赖图（来自 grep，非规划声明）

```text
cafe-skill-barista ──治理──▶ 全部成员（开发态触发，运行态不调用）

cafe-deep-research ──▶ cafe-search-{academic,code,finance,market-cn,social-cn,social-en,social-media,year-report}
        │              └▶ cafe-prepare-citations
        └──▶ cafe-ppt-barista（27 处引用）

cafe-excel ◀──▶ cafe-large-file（门控分工，互引）
cafe-excel ──▶ cafe-image-ocr（内嵌图取数）
cafe-word / cafe-ppt / cafe-pdf ──▶ cafe-image-ocr（空块视觉兜底）

cafe-image-base ◀── cafe-image-doctor / imitate / resume / cafe-infographic / cafe-research-report
cafe-infographic ──▶ cafe-image-base
cafe-code-video ──▶ cafe-motion-html（转交提示）
```

孤立但自洽（无入无出，正常）：`cafe-image-studio`、`cafe-image-to-layers`、`cafe-md-to-html-report`、`cafe-search-image`。

### 5.2 引用写法

| 写法 | 含义 |
|---|---|
| `@cafe-<id>` | 委托整成员 |
| `@cafe-<id>:<capability>` | 委托成员内某条已声明能力（能力代号见 registry `provides`） |
| `cafe-ppt-<模块>` | 兼容别名，解析到 `cafe-ppt-barista:<模块>` |
| `artifact://<run_id>/<id>/<file>` | 读上游产物，按 handoff 单据 |

解析顺序：包内 `members/cafe-<大类>/<id>/SKILL.md` → 宿主已装同名技能 → registry 里的降级。

### 5.3 三种允许的接口

1. **子代理派单**：传路径不传正文，回产物路径 + 3 行摘要 + 是否 partial。
2. **脚本 CLI**：按成员文档的绝对路径调用。
3. **handoff 单据**：跨成员产物落 `run_dir/artifacts/<id>/`，用 `handoff.json` 描述。

**禁止**：跨成员 import 对方 Python 模块、改对方文件、反向调根路由。

---

## 6. 分期

| 阶段 | 内容 | 验收 |
|---|---|---|
| P0 清点归类 ✅ | 拆桶、按大类归位、统一 `cafe-` 前缀、算 pin、写 registry | 33/33 `name` 一致；两级结构无例外 |
| P1 校验脚本 | `scripts/pin.py`（pin + 分组/汇总校验）、`check_refs.py`、`check_duplicates.py`、`preflight.py`；`scripts/allinone.py`（`check` / `resolve` / `graph` / `sync`）待补 | 现有校验器 0 FAIL；`resolve` 对 33 成员 + 14 别名全命中 |
| P2 精简合并 | 按 §4 优先级逐项拍板执行，每项保留旧名别名 | 合并后入口数下降，旧触发词不失效 |
| P3 断链修复 | `debt.D1/D2/D3` 三处悬空引用改指包内真实路径 | 全包 grep 旧名 0 处悬空 |
| P4 根路由 | 根 `SKILL.md` + `references/` 协议四份 + `adapters/` | 根 `SKILL.md` 过 barista check |
| P5 部署 | 决定体积治理（字体子集化 / node_modules 裁剪）、是否并入 `SkillSync/skills` | 新会话触发正常，双入口不冲突 |

---

## 7. 待拍板

| 项 | 选项 | 结论 / 建议 |
|---|---|---|
| 精简范围 | 只做 A / A+B+D / 全做 | **A 已做完**；下一项建议做 B（检索总控），D 次之 |
| `cafe-ppt-barista` 体积 | 原样随包 212 MB / 字体子集化 + 裁 node_modules | 先原样，独立验证后再裁 |
| 外部收录包 | 留 `members/` / 移到 `vendor/` | **已定**：`cafe-pdf` 因 excel/word/ppt 会用到而留在 `cafe-data`；`openai-docs` 已移出到 `vendor/` |
| 宿主是否已装同名技能 | 过渡期双入口并存 / 以 allinone 为唯一分发 | 并存到 P4 通过 |
| 漂移的 6 个成员 | 以本地为准 / 反向同步回上游 | 先以本地为准，`sync` 只报不覆盖 |
| 44 个能力叶重排 | 保持现状 / 按动作归成 8 组 | **已按动作归成 8 组**，公共样板已抽成 `probe/viz/export.py` |
