---
name: cafe-update
description: >-
  把 cafe-allinone 源包里的成员技能扁平部署 / 更新到本机技能库（Trae 与 Hermes 共用的 OneDrive SkillSync/skills）。当用户说「更新技能」「更新 cafe 技能」「刷新技能库」「同步技能到 OneDrive」「update cafe skills」「cafe-update」，或点名某个 cafe-* 技能要更新 / 重装时使用。默认范围是源包全部成员，点名则只更新指定成员。不用于：生成或改写技能内容（用 cafe-skill-barista）、安装外部第三方技能（用 find-skills）、更新非 cafe 包。
metadata:
  author: cafemeow
  version: "1.0.0"
  style: cafe-engineering
triggers:
  - "cafe-update"
  - "更新技能"
  - "更新 cafe 技能"
  - "刷新技能库"
  - "同步技能到 OneDrive"
  - "update cafe skills"
  - "更新 cafe-update"
---

# cafe-update · 源包 → 技能库的扁平部署器

把源包 `cafe-allinone`（`members/cafe-<大类>/cafe-<技能>/` 两级结构）里的成员，**扁平**安装到本机技能库 `skills/<技能id>/`，让 Trae / Hermes 能直接发现。

- `<PKG_ROOT>`：本 `SKILL.md` 所在目录的绝对路径；脚本在其上一级 `scripts/cafe_update.py`。
- **源包根**：含 `registry.yaml` 与 `members/` 的目录。解析顺序：`--source` > 环境变量 `CAFE_ALLINONE_ROOT` > 本机默认 `d:\AI\sn-all\cafe-allinone` > 缓存 `~/.cache/cafe-update/repo`（缺失时从 `https://github.com/CafeMeow/cafe-allinone.git` 克隆）。
- **目标技能库**：解析顺序：`--target` > 环境变量 `CAFE_SKILLS_DIR` > `~/.trae-cn/skills`（junction 到 `OneDrive\SkillSync\skills`）。脚本会解析到真实路径。
- **备份桶**：`<技能库父目录>/skills-backup/cafe-update/<UTC时间戳>/<成员id>/`。

## 铁律

1. **部署必须扁平**：只写 `skills/<技能id>/SKILL.md` 这一层；绝不能把 `members/<大类>/` 结构直接搬进技能库——Trae 不递归读取，非扁平即失效。
2. **源包只读**：除 `--pull` 做 `git pull --ff-only` 外，脚本不改源包任何文件。
3. **先备份再覆盖**：已存在的目标目录整目录移动到备份桶后再复制新副本，绝不直接删。
4. **真实递归复制**：禁止符号链接 / junction；复制后逐成员校验树指纹与源包一致，不一致立即回滚并报错。
5. **备份保留 3 桶**：只清理 `skills-backup/cafe-update/` 下自己的旧桶，绝不碰 `skills-backup/` 里的其它目录。
6. **不越界**：只处理源包 `members/` 里的 cafe 成员；技能库里其它技能（如 `cafe-design`）原样不动。
7. **不在部署副本写版本文件**：部署副本必须与源包成员逐字节同构，否则树指纹对不上。

## 用法

```bash
# 1) 只体检不写盘：看哪些成员落后 / 缺失
python scripts/cafe_update.py --check

# 2) 更新全部成员（默认）
python scripts/cafe_update.py

# 3) 只更新指定成员
python scripts/cafe_update.py --member cafe-word --member cafe-ppt

# 4) 先从 GitHub 拉最新源包，再更新
python scripts/cafe_update.py --pull

# 5) 强制重装（即使指纹一致）
python scripts/cafe_update.py --force --member cafe-excel

# 6) 机器可读输出
python scripts/cafe_update.py --json
```

参数：`--source` / `--target` / `--member`（可重复或逗号分隔）/ `--check` / `--force` / `--pull` / `--json` / `--keep N`（默认 3）/ `--backup-root`（默认 `<技能库父目录>/skills-backup/cafe-update`）。

## 流程

1. 解析源包与技能库；扫描 `members/*/*/SKILL.md`，校验 frontmatter `name` 与目录名一致。
2. 逐成员算源包树指纹与已安装树指纹（跳过 `__pycache__`/`.pytest_cache`/`.mypy_cache` 与 `*.pyc`/`*.pyo`）：
   - 缺失 → `install`；一致 → `up-to-date`；不一致 → `update`；`--force` 时一律重装。
3. `--check` 到此为止，只打印计划。
4. 否则逐个安装：旧目录移入本次时间戳备份桶 → 递归复制源成员 → 校验指纹 → 失败回滚。
5. 清理 `skills-backup/cafe-update/` 下超出 `--keep` 的最旧桶（本次空桶也删除）。
6. 按状态分组报告；`Backup:` 仅在真的产生备份时打印；错误单独成行。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功，或 `--check` 完成，或全部已是最新 |
| 1 | 至少一个成员安装 / 回滚失败（其余成员已尽力完成） |
| 2 | 参数错误、源包 / 技能库无法解析、`--member` 指向不存在的成员 |

## 边界与回滚

- 删除技能不是本技能职责；要回滚，把 `skills-backup/cafe-update/<时间戳>/<成员id>/` 移回 `skills/<成员id>/` 即可。
- 更新 `cafe-update` 自身也走同一流程，新副本在下次调用时生效。
- 用户只说了「更新技能」但没点名时，按全量处理；点名了就不扩大范围。
