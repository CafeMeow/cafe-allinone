---

name: cafe-report-format-discovery
description: 推荐研究最终成品形式 format（report / paper / table / memo / timeline / faq 等）。仅在被显式单独调用时使用：当用户希望推荐研究交付形式，或研究需求未指明最终形式、需要确定输出载体时，解析并返回一行 format 字符串。cafe-deep-research 主控已内置请求级格式锚定，正常研究流程不会调用本技能。不用于撰写报告正文或创建格式 schema 文件。

---

# 最终形式推荐

> **速览（Quick Reference）**
> 
> - **输入**：原始研究 query、请求级 language、用户指定的形式偏好（如有）
> - **输出**：单行纯文本 `format: <简短字符串>`（仅存在上下文中，不写文件）
> - **不适用**：撰写报告章节结构（用 cafe-research-report）、生成正文
> - **定位**：独立实用件。cafe-deep-research 在 §1 自己做请求级格式锚定，正常流程不经过本技能；仅当用户直接要求"帮我定交付形式"时单独使用。
> - **模型 API 依赖**：纯上下文推理，不调用外部 API

根据用户需求确定一个请求级 `format` 字符串。该字符串和 `language` 一样只在本次运行上下文中传递，不写入文件。

## 输入

- 原始研究需求 `query`
- 请求级 `language`
- 用户明确提出的最终形式（如有）

## 规则

1. 用户明确指定最终形式时，优先使用用户的名称。
2. 用户未指定时，根据主要阅读任务选择一个简短名称；无法判断时使用 `report`。
3. 常见值包括 `report`、`paper`、`table`、`memo`、`timeline`、`faq`，但这不是封闭枚举。
4. `format` 只表示最终交付形式，不承载章节、摘要、目录、结构偏好或写作规则；这些要求继续保留在原始 query 中。
5. 不搜索外部格式规范，不生成候选对象，不创建 `format_proposal.json`、`format.json` 或任何格式 schema。
6. 不替用户修改研究问题、范围、语言或流程模式。

## 输出

只返回一行：

```text
format: <一个简短的非空字符串>
```