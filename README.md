# cafe-allinone · 成员落位说明

把现有的包直接放进 `members/`，一个成员一个目录，**目录名 = 成员名，目录内顶层就是该包的 `SKILL.md`**（保持一层，不要多套一层同名目录）。

## 六个成员槽位

| 槽位（目录名） | 来源包 | 状态 |
|---|---|---|
| `members/cafe-skill-barista/` | 工作区 `cafe-skill-barista`（5 modules + scripts/barista.py） | 待放入 |
| `members/cafe-deep-research/` | 工作区 `cafe-deep-research` | 待放入 |
| `members/cafe-data/` | **暂无**，由 P2 用 `cafe-skill-barista` 生成（收编 4 个 `cafe-da-*`） | 留空，无需手工准备 |
| `members/cafe-ppt-barista/` | 工作区 `cafe-ppt-barista`（9 modules + fonts） | 待放入 |
| `members/cafe-image-studio/` | 工作区 `cafe-image-studio` | 待放入 |
| `members/cafe-code-video/` | 工作区 `cafe-code-video` | 待放入 |

放好后的样子：

```text
cafe-allinone/
├─ PLAN.md
├─ README.md
├─ members/
│  ├─ cafe-skill-barista/SKILL.md
│  ├─ cafe-deep-research/SKILL.md
│  ├─ cafe-ppt-barista/SKILL.md
│  ├─ cafe-image-studio/SKILL.md
│  └─ cafe-code-video/SKILL.md
├─ adapters/        （待写：六份外置适配头）
├─ references/      （待写：引用协议、交接契约、路由矩阵）
├─ scripts/         （待写：allinone.py）
├─ shared/schemas/
└─ tests/smoke/
```

## 不要放进 `members/` 的包

| 包 | 原因 |
|---|---|
| `cafe-da-excel-workflow`、`cafe-da-large-file-analysis`、`cafe-da-non-spreadsheet-analysis`、`cafe-da-image-caption` | 归入 `cafe-data` 的三个分支，由 P2 处理（放 `members/cafe-data/branches/` 之外的位置或先留在原处均可） |
| `cafe-ppt-entry/story/standard/dazzle/creative/native-template/tools/doctor/workbench` 等 8 个 | 已并入 `cafe-ppt-barista/modules/`，不再单独入包 |
| `cafe-search-*`（8 个）、`cafe-image-base`、`cafe-image-doctor`、`cafe-image-imitate`、`cafe-image-resume`、`cafe-image-to-layers`、`cafe-deepresearch-cli`、`cafe-research-report` 等 | 规划定为卫星包，留在包外，registry 的 `optional` 登记；缺失按降级处理 |

## 建议

- **移动还是复制**：放进 `members/` 后，该目录即成为 allinone 的成员镜像，后续改动回源目录再 `sync`。若直接移动，原工作区路径消失，registry 的 `upstream` 指针要随之更新；复制则两处并存，需要留意哪份为准。两种都可行，放完告诉我你用的是哪种。
- 用复制时，建议保留各包内的 `.cafe-version`、`agents/`、`.env.example` 等隐藏与配置文件，整目录拷。
- 这套目录本身在 `D:/AI/sn-all/cafe-allinone/` 下，宿主技能库（`~/.workbuddy/skills`）暂未安装，不影响现有已装技能。

## 放完之后的动作（P0 清点）

1. 读取每个成员 `SKILL.md` 的 frontmatter，核对 `name` 与目录名一致；
2. 计算各成员字节数与目录树 sha256，写入 `registry.yaml` 的 pin；
3. 核对成员目录内是否缺 `SKILL.md` 或存在多套一层目录；
4. 输出清点结果，开始 P1（根路由 `SKILL.md`、`registry.yaml`、`scripts/allinone.py`、六份 `adapters/`）。
