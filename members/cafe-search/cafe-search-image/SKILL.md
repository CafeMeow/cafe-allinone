---
name: cafe-search-image
description: Google-backed image search via Serper.dev — 图片搜索、找参考图、搜索图片素材. Use when the user needs candidate image URLs, source page URLs, titles, and source domains from Google Images. Requires SERPER_API_KEY.
metadata:
  openclaw:
    requires:
      bins:
      - python3
      env:
      - SERPER_API_KEY
    primaryEnv: SERPER_API_KEY
---
# Serper Image Search

> **速览（Quick Reference）**
> - **输入**：图片检索关键词 + 数量等参数
> - **输出**：图片 URL、来源网页 URL、标题与域名列表（JSON）
> - **不适用**：纯文本网页搜索、无 SERPER_API_KEY 的离线环境
> - **模型 API 依赖**：依赖 SERPER_API_KEY（Serper.dev 第三方搜索服务，不是 SenseNova API）


Use this skill to search for candidate images via Serper.dev.

## Commands

Standard image search:

```bash
python3 {baseDir}/scripts/serper_image_search.py "QUERY" --num 10
```

Image URLs only:

```bash
python3 {baseDir}/scripts/serper_image_search.py "QUERY" --num 10 --image-urls-only --limit 5
```

Page URLs only:

```bash
python3 {baseDir}/scripts/serper_image_search.py "QUERY" --num 10 --page-urls-only --limit 5
```

Raw JSON:

```bash
python3 {baseDir}/scripts/serper_image_search.py "QUERY" --num 10 --json
```

Save raw JSON to a file for later inspection:

```bash
python3 {baseDir}/scripts/serper_image_search.py "QUERY" --num 10 --save-json /tmp/serper-images.json
```

## Important

- This skill only performs image search and returns candidate result metadata.
- Run the command directly as shown above.
- Do not wrap it with `cd`, shell pipes, `python -c`, here-docs, or output redirection tricks.
- Use `--gl` and `--hl` when you need country or language bias.