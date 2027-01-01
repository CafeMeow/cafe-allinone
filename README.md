# cafe-allinone

一个可整体安装、可整体分发的 Cafe 技能合集包。目录按**大类**分组，每类下并列若干技能。

## 结构

```text
members/cafe-<大类>/cafe-<技能>/SKILL.md
```

- 大类目录与技能目录**一律 `cafe-` 开头**，全部小写 kebab。
- 技能目录名 **等于** 该技能 `SKILL.md` 的 frontmatter `name`。
- **固定两级**，不做三层。成员内部只允许 `modules/` `capability/` `agents/` `scripts/` `references/` `assets/` `schemas/` `prompts/` `tests/` `fonts/` 这类承载目录。

## 当前清点（2027-01-01）

| 大类 | 数量 | 成员 |
|---|---|---|
| `cafe-meta` | 2 | cafe-skill-barista、cafe-update |
| `cafe-research` | 14 | cafe-deep-research、cafe-deepresearch-cli、cafe-prepare-citations、cafe-research-report、cafe-report-format-discovery、cafe-search-academic、cafe-search-code、cafe-search-finance、cafe-search-image、cafe-search-market-cn、cafe-search-social-cn、cafe-search-social-en、cafe-search-social-media、cafe-search-year-report |
| `cafe-data` | 6 | **按模态一人一岗**：cafe-word、cafe-excel、cafe-ppt、cafe-image-ocr、cafe-large-file、cafe-pdf |
| `cafe-slides` | 4 | cafe-ppt-barista、cafe-infographic、cafe-md-to-html-report、cafe-motion-html |
| `cafe-image` | 6 | cafe-image-studio、cafe-image-base、cafe-image-doctor、cafe-image-imitate、cafe-image-resume、cafe-image-to-layers |
| `cafe-video` | 1 | cafe-code-video |

合计 **33 个技能、约 245.6 MB**（`__pycache__` 与 `.pyc` 不计，见 `.gitignore`）。精确的字节数、文件数、目录树 sha256、上游指针与漂移状态以 [registry.yaml](file:///d:/AI/sn-all/cafe-allinone/registry.yaml) 的 `package` 段为准；成员有改动后跑 `python scripts/pin.py` 重算，`--check` 只校验。

`cafe-data` 六个模态的分工：

| 成员 | 接什么 | 做什么 |
|---|---|---|
| `cafe-word` | .docx/.dotx/.doc | 正文/表格/高亮提取、修订与批注、按模板出正式文档、渲染目检 |
| `cafe-excel` | .xlsx/.xlsm/.csv | 读取分析、清洗统计透视、写入与公式重算、金融建模配色。**44 个能力叶归成 8 个动作组**（read / clean / filter / statistics / analyze / visualize / format / export），公共样板收进 `scripts/{probe,viz,export}.py` |
| `cafe-ppt` | .pptx/.potx/.ppt | 文本/表格/图表抽取、按母版填充、合并拆页、pptxgenjs 生成 |
| `cafe-image-ocr` | png/jpg/webp… | **脚本通道，不是图片首选入口**：单张交互走宿主模型直接读图；批量、文件内嵌图、需结构化 JSON、非交互、需可复现时才调 `scripts/caption.py` |
| `cafe-large-file` | ≥10 万行表格 | 流式读取、Parquet 中转、分块、拆表 |
| `cafe-pdf` | .pdf | 解析取数、reportlab 生成、合并拆分水印加密、表单、渲染目检 |

## 包外

`vendor/` 目录当前不存在。原先收录的 `openai-docs`（只查 OpenAI 官方文档，不处理文件、不参与创作链；依赖的 MCP 未在宿主注册）已于 2027-01-01 移除，registry 记录为 `vendor: {}`。需要时从原插件包取回即可，不占成员名额。

`cafe-platform` 整组已于 2027-01-01 删除（`cafe-team-harness`、`cafe-proactive-agent`）。两者与其余六类无依赖边（registry 中无入无出），删除不影响任何创作链路；它们的运行本体从来不在本包内（分别在上游仓库与 `pipx` 安装包），需要时从上游 `cafe-all/` 取回 SKILL 即可。

## 开工前先自检依赖

每个成员的运行依赖写在 `registry.yaml` 的 `requires`（`python` / `bin` / `env_optional`），用一条命令核对：

```bash
python scripts/preflight.py                 # 全部成员，缺什么列什么
python scripts/preflight.py --member cafe-excel
python scripts/preflight.py --json --only-missing
```

退出码：`0` 全满足 / `1` 有缺失 / `2` registry 读不到。**缺 `python` 或 `bin` 判定为硬缺失**，`env_optional` 默认只告警（缺失即该项能力降级），`--strict` 时也计为失败。

## 其它目录

| 路径 | 用途 |
|---|---|
| `registry.yaml` | 唯一真源：分组、成员、能力代号、按 `kind` 分类的依赖边、别名（`aliases`）、pin 指纹 |
| `scripts/` | 校验器：`pin.py`（pin / 分组 / 汇总重算与 `--check`）、`check_refs.py`（悬空引用）、`check_duplicates.py`（副本漂移）、`preflight.py`（依赖自检） |
| `shared/duplicate-baseline.json` | 副本漂移基线，由 `check_duplicates.py --update` 生成 |
| `shared/schemas/`、`tests/smoke/` | 占位，待填充 |

## 新增一个技能

1. 整目录拷进对应大类：`members/cafe-<大类>/cafe-<名字>/`（保留 `.cafe-version`、`agents/`、`.env.example` 等隐藏与配置文件）。
2. 确认 `SKILL.md` 的 frontmatter `name` 与目录名完全一致，且以 `cafe-` 开头。
3. 在 `registry.yaml` 的 `members` 段补一条：`group` / `role` / `provides` / `uses` / `upstream` / `pin`。
4. 没有合适的大类时，先问再新建，别在 `members/` 顶层随手放。

## 改动归属

成员正文与脚本**只在源包改**（`SkillSync/skills/cafe-all/<id>`），包内副本由 `sync` 覆盖。包内允许直接改的：`README.md`、`PLAN.md`、`registry.yaml`、后续的 `references/` `scripts/` `adapters/` `tests/`。

规划与精简候选见 [PLAN.md](file:///d:/AI/sn-all/cafe-allinone/PLAN.md)。
