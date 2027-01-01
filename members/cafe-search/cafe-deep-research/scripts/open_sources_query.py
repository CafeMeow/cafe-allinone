#!/usr/bin/env python3
"""cafe-deep-research 内置免凭据开放源直连检索入口（完全替代 sn-deep-research / 不依赖 CLI harness）。

直接以子进程方式运行本技能内嵌的 provider 脚本，不调用 `deepresearch` CLI、不启动 MCP、
不依赖 Hermes / Codex / Claude Code ACP，也不需要任何 API Key（可选 token 仅用于提速率）。

用法示例：
  python3 open_sources_query.py --list-sources
  python3 open_sources_query.py "graph neural network" --sources academic,academic_crossref --limit 5 --output out.json
  python3 open_sources_query.py "graph neural network" "diffusion policy" --preset academic --output out.json
  python3 open_sources_query.py "比亚迪" --sources annual_report_cn,market_cn --limit 5
  python3 open_sources_query.py "TSLA" --sources annual_report_sec --limit 5
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_DIR = SKILL_ROOT / "scripts" / "open_sources"
PROVIDERS_DIR = BUNDLED_DIR / "providers"

# 仅保留本机实测网络可达且免凭据的 14 条路由（academic 聚合内部也已剔除 semantic 子源）。
# 已剔除：douyin / twitter / youtube / zhihu（缺凭据）；
#         general_duckduckgo / general_wikipedia / reddit / academic_google_scholar /
#         finance / academic_semantic_scholar（网络受限或限流）。
SOURCES: dict[str, dict[str, Any]] = {
    "academic": {
        "script": "academic/search.py",
        "args": ["{query}", "--source", "arxiv,openalex,pubmed", "--limit", "{limit}"],
        "category": "academic",
        "timeout": 55,
        "capability": "arXiv + OpenAlex + PubMed 聚合检索（不含 Semantic Scholar）",
        "query_style": "英文主题词、方法名、作者或标题短语",
    },
    "academic_arxiv": {
        "script": "academic/arxiv_api_search.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "academic",
        "timeout": 40,
        "capability": "arXiv 预印本（摘要、作者、分类、日期）",
        "query_style": "简短英文技术词或论文标题",
    },
    "academic_crossref": {
        "script": "academic/crossref_search.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "academic",
        "timeout": 40,
        "capability": "Crossref DOI 与出版商元数据",
        "query_style": "论文标题、作者或精简学术关键词",
    },
    "academic_openalex": {
        "script": "academic/openalex_search.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "academic",
        "timeout": 40,
        "capability": "OpenAlex 文献元数据、被引数、DOI",
        "query_style": "学术概念、方法、指标短语",
    },
    "academic_pubmed": {
        "script": "academic/pubmed_search.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "academic",
        "timeout": 40,
        "capability": "PubMed 生物医学文献（PMID、摘要、DOI）",
        "query_style": "生物医学实体、干预、结局关键词",
    },
    "annual_report_cn": {
        "script": "annual_report_cn.py",
        "args": ["cninfo", "{query}", "--page-size", "{limit}"],
        "category": "annual_report",
        "timeout": 50,
        "capability": "巨潮资讯 CNINFO 年报与定期报告 PDF 线索",
        "query_style": "中文公司简称、股票代码或年报关键词（如「比亚迪」）",
    },
    "annual_report_sec": {
        "script": "annual_report_sec.py",
        "args": ["sec-filings", "--ticker", "{query}", "--limit", "{limit}"],
        "category": "annual_report",
        "timeout": 50,
        "capability": "美国 SEC 10-K/10-Q 等申报文件索引",
        "query_style": "必须为美股 ticker 代码（如 TSLA、NVDA），先解析公司名",
    },
    "bilibili": {
        "script": "bilibili.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "social_media",
        "timeout": 40,
        "capability": "B 站视频/文章检索与互动元数据",
        "query_style": "简短中文主题、产品、UP 主词",
    },
    "github_issues": {
        "script": "github_issues.py",
        "args": ["{query}", "--type", "issues", "--limit", "{limit}"],
        "category": "developer",
        "timeout": 40,
        "capability": "GitHub Issues / PR 实战故障与限制线索",
        "query_style": "项目名 + 具体故障或限制短语",
    },
    "github_repositories": {
        "script": "github_repositories.py",
        "args": ["{query}", "--type", "repositories", "--limit", "{limit}"],
        "category": "developer",
        "timeout": 40,
        "capability": "GitHub 开源仓库生态与元数据",
        "query_style": "项目名或 2-6 个实现关键词（勿用完整长句）",
    },
    "hackernews": {
        "script": "hackernews.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "community",
        "timeout": 40,
        "capability": "Hacker News 技术社区讨论",
        "query_style": "标题式短语、工具名或简短观点",
    },
    "huggingface_models": {
        "script": "huggingface_models.py",
        "args": ["{query}", "--type", "models", "--limit", "{limit}"],
        "category": "developer",
        "timeout": 40,
        "capability": "Hugging Face 模型生态元数据",
        "query_style": "模型家族、具体模型名或任务名",
    },
    "market_cn": {
        "script": "market_cn.py",
        "args": ["cninfo-announcements", "--keyword", "{query}", "--page-size", "{limit}", "--timeout", "30"],
        "category": "market_cn",
        "timeout": 50,
        "capability": "巨潮资讯 A 股公告检索（官方披露元数据与链接）",
        "query_style": "中文公告标题词或正文关键词",
    },
    "stackoverflow": {
        "script": "stackoverflow.py",
        "args": ["{query}", "--limit", "{limit}"],
        "category": "developer",
        "timeout": 40,
        "capability": "Stack Overflow 工程问答与得分元数据",
        "query_style": "简短工程问题短语、技术术语",
    },
}

PRESETS: dict[str, list[str]] = {
    "academic": ["academic", "academic_crossref"],
    "engineering": ["github_repositories", "github_issues", "stackoverflow", "hackernews"],
    "ai": ["huggingface_models", "github_repositories", "academic_arxiv"],
    "cn_finance": ["annual_report_cn", "market_cn"],
    "us_filings": ["annual_report_sec"],
    "community": ["bilibili", "hackernews"],
    "all": list(SOURCES.keys()),
}


def _prepare_env() -> dict[str, str]:
    env = dict(os.environ)
    ca_candidates = [
        env.get("SSL_CERT_FILE") or "",
        str(BUNDLED_DIR / "ca-bundle.pem"),
        str(Path.home() / ".deepresearch-cli" / "ca-bundle.pem"),
    ]
    for candidate in ca_candidates:
        if candidate and Path(candidate).is_file():
            env["SSL_CERT_FILE"] = candidate
            env["REQUESTS_CA_BUNDLE"] = candidate
            env["CURL_CA_BUNDLE"] = candidate
            break
    # 从常见 .env 位置补充可选 token（只注入环境，不打印值）
    for env_file in (Path.cwd() / ".env", SKILL_ROOT / ".env"):
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key in {"GITHUB_TOKEN", "HF_TOKEN", "SO_API_KEY", "CROSSREF_MAILTO", "OPENALEX_MAILTO", "SEC_USER_AGENT", "BILIBILI_COOKIE"} and value:
                    env.setdefault(key, value)
            break
    return env


def _clean_text(text: str) -> str:
    return text.replace("<em>", "").replace("</em>", "").strip()


def _extract_items(payload: dict[str, Any], provider_name: str, snippet_chars: int) -> list[dict[str, Any]]:
    raw_items: list[Any] = []
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    if isinstance(payload.get("items"), list):
        raw_items.extend(payload["items"])
    elif isinstance(payload.get("results"), list):
        raw_items.extend(payload["results"])
    for key in ("items", "announcements", "filings"):
        if isinstance(data.get(key), list):
            raw_items.extend(data[key])
    for sub in payload.get("source_results") or []:
        if isinstance(sub, dict) and isinstance(sub.get("items"), list):
            raw_items.extend(sub["items"])

    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        title = str(
            raw.get("title") or raw.get("name") or raw.get("announcementTitle")
            or raw.get("shortTitle") or (f"{raw['form']} ({raw.get('filing_date', '')})" if raw.get("form") else "")
        ).strip()
        url = str(
            raw.get("url") or raw.get("pdf_url") or raw.get("pdfUrl") or raw.get("document_url")
            or raw.get("link") or raw.get("html_url") or ""
        ).strip()
        adjunct = str(raw.get("adjunctUrl") or "").strip()
        if not url and adjunct:
            url = adjunct if adjunct.startswith("http") else f"https://static.cninfo.com.cn/{adjunct.lstrip('/')}"
        snippet = _clean_text(str(
            raw.get("snippet") or raw.get("summary") or raw.get("abstract")
            or raw.get("description") or raw.get("body") or raw.get("announcementContent") or ""
        ))
        if not snippet and raw.get("form"):
            snippet = f"{raw.get('form')} 申报日期 {raw.get('filing_date', '')}，报告期 {raw.get('report_date', '')}"
        if snippet_chars > 0 and len(snippet) > snippet_chars:
            snippet = snippet[:snippet_chars] + "…"
        dedupe_key = url or f"{title}::{snippet[:80]}"
        if not title or dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        date_val = (
            raw.get("published") or raw.get("date") or raw.get("announcement_date")
            or raw.get("filing_date") or raw.get("created_at") or raw.get("year") or ""
        )
        if not date_val and raw.get("announcementTime"):
            try:
                import datetime as _dt
                ts = float(raw["announcementTime"]) / 1000.0
                date_val = _dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
            except Exception:
                date_val = ""
        items.append({
            "provider": provider_name,
            "title": _clean_text(title),
            "url": url,
            "snippet": snippet,
            "date": str(date_val) if date_val else "",
        })
    return items


def _run_one(source: str, query: str, limit: int, timeout_override: int | None, env: dict[str, str]) -> dict[str, Any]:
    spec = SOURCES[source]
    timeout = timeout_override or int(spec["timeout"])
    cmd = [sys.executable, str(PROVIDERS_DIR / spec["script"])]
    for arg in spec["args"]:
        cmd.append(arg.replace("{query}", query).replace("{limit}", str(limit)))
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=timeout,
            env=env,
            cwd=str(PROVIDERS_DIR),
        )
        duration_ms = int((time.monotonic() - t0) * 1000)
        try:
            payload = json.loads(proc.stdout.strip() or "{}")
        except json.JSONDecodeError:
            return {
                "provider": source,
                "query": query,
                "ok": False,
                "duration_ms": duration_ms,
                "items": [],
                "error": f"invalid JSON (exit={proc.returncode}): {(proc.stderr or proc.stdout)[:400]}",
            }
        if not isinstance(payload, dict):
            return {
                "provider": source, "query": query, "ok": False,
                "duration_ms": duration_ms, "items": [],
                "error": f"unexpected payload type: {type(payload).__name__}",
            }
        snippet_chars = int(os.environ.get("OPEN_SOURCES_SNIPPET_CHARS", "800"))
        items = _extract_items(payload, source, snippet_chars)
        has_success_flag = "success" in payload
        success = bool(payload.get("success")) if has_success_flag else True
        error = payload.get("error")
        if not items and not error:
            error = "no items returned" if success else "provider returned success=false"
        return {
            "provider": source,
            "query": query,
            "ok": bool(success and items),
            "duration_ms": duration_ms,
            "item_count": len(items),
            "items": items,
            "error": None if (success and items) else (error or "no items returned"),
        }
    except subprocess.TimeoutExpired:
        return {
            "provider": source, "query": query, "ok": False,
            "duration_ms": int((time.monotonic() - t0) * 1000), "items": [],
            "error": f"timeout after {timeout}s",
        }
    except Exception as exc:
        return {
            "provider": source, "query": query, "ok": False,
            "duration_ms": int((time.monotonic() - t0) * 1000), "items": [],
            "error": f"{type(exc).__name__}: {exc}",
        }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="cafe-deep-research keyless open sources search")
    parser.add_argument("queries", nargs="*", help="一个或多个查询词（需适配各源 query_style）")
    parser.add_argument("--sources", help="逗号分隔的来源名，或重复传入")
    parser.add_argument("--preset", choices=list(PRESETS.keys()), help="预设来源组合")
    parser.add_argument("--limit", type=int, default=5, help="每源返回条数（默认 5）")
    parser.add_argument("--timeout", type=int, default=None, help="覆盖单源超时秒数")
    parser.add_argument("--workers", type=int, default=5, help="最大并发子进程数（默认 5）")
    parser.add_argument("--output", help="结果 JSON 落盘绝对路径（推荐，避免大段 stdout 进入上下文）")
    parser.add_argument("--list-sources", action="store_true", help="列出内置 14 个可用来源并退出")
    parser.add_argument("--snippet-chars", type=int, default=800, help="单条摘要截断字符数（0 为不截断）")
    args = parser.parse_args(argv)

    if args.list_sources:
        for name, spec in SOURCES.items():
            print(f"{name}\t{spec['category']}\t{spec['capability']}\t提示: {spec['query_style']}")
        print("presets:", json.dumps(PRESETS, ensure_ascii=False))
        return

    if not args.queries:
        parser.error("queries 不能为空（或使用 --list-sources）")

    selected: list[str] = []
    if args.sources:
        for chunk in args.sources.split(","):
            name = chunk.strip()
            if name and name not in selected:
                selected.append(name)
    if args.preset:
        for name in PRESETS[args.preset]:
            if name not in selected:
                selected.append(name)
    if not selected:
        selected = ["academic", "academic_crossref"]
    unknown = [s for s in selected if s not in SOURCES]
    if unknown:
        parser.error(f"未知来源: {unknown}；可用来源见 --list-sources")

    os.environ["OPEN_SOURCES_SNIPPET_CHARS"] = str(args.snippet_chars)
    env = _prepare_env()
    started = time.monotonic()
    tasks = [(q, s) for q in args.queries for s in selected]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(_run_one, s, q, max(1, args.limit), args.timeout, env): (q, s) for q, s in tasks}
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    by_key = {(r["query"], r["provider"]): r for r in results}
    ordered = [by_key[(q, s)] for q, s in tasks if (q, s) in by_key]
    ok_count = sum(1 for r in ordered if r["ok"])
    total_items = sum(r.get("item_count", len(r["items"])) for r in ordered)
    report = {
        "ok": ok_count > 0,
        "queries": args.queries,
        "sources_requested": selected,
        "summary": {
            "total_calls": len(ordered),
            "ok_calls": ok_count,
            "failed_calls": len(ordered) - ok_count,
            "total_items": total_items,
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        },
        "failed_sources": [
            {"provider": r["provider"], "query": r["query"], "error": r["error"]}
            for r in ordered if not r["ok"]
        ],
        "results": ordered,
    }
    compact = {k: v for k, v in report.items() if k != "results"}

    if args.output:
        out = Path(args.output).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        compact["output"] = str(out)
    else:
        # 未指定 output 时，stdout 输出完整 JSON 供管道处理
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    print(json.dumps(compact, ensure_ascii=False, indent=2))
    sys.exit(0 if report["ok"] else 2)


if __name__ == "__main__":
    main()
