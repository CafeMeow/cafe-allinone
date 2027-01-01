# X/Twitter 内容提取：直连失败时的镜像兜底

## 触发场景

需要读取某条 X（Twitter）帖子/文章/长推文的**全文**，而直接访问失败时。

## 已知访问失败路径（2026 现状）

| 途径 | 状态 | 说明 |
|---|---|---|
| x.com / twitter.com 直连 | ❌ 403「拒绝访问」 | 无登录态下被拒；browser 打开报 403 |
| nitter.net / nitter.poast.org 等 Nitter 实例 | ❌ 多数已关停 | X Corp 2026-08 起发 C&D 函，项目停摆 |
| xcancel.com | ❌ 已暂停 | 法律程序原因暂停服务 |
| twittpr.com 等其它镜像 | ❌ 多数重定向回 x.com | 同样 403 |

## 可行路径：xtracticle.com 镜像

把原帖链接中的 `x.com`（或 `twitter.com`）替换成 `xtracticle.com`，直接在浏览器打开即可读取全文：

- `https://x.com/<user>/status/<id>` → `https://xtracticle.com/<user>/status/<id>`
- 免费、无需登录、无广告；渲染成文章页，支持 PDF/Markdown/EPUB/文本下载
- 覆盖 X Article（长文）、推文串、单帖；页面含作者、日期、原文链接、字数

用 browser（非 web_extract）抓取全文：

```python
# browser_exec
new_tab("https://xtracticle.com/<user>/status/<id>")
wait_for_load()
import time; time.sleep(3)
text = js("document.body.innerText")  # 从标题行开始切片取正文
```

## 辅助：用 status ID 反查原文与转述

在 `web_search` 里搜带引号的 status ID（含用户名），常能同时命中：

- 原文页（x.com 搜索结果标题即含正文开头）
- 中文/其它语言转述（搜 ID 常能翻出翻译版，如 @laoxiongAI 的中文转述）

```
web_search('"<user>" "<status_id>"')
```

## 注意

- `web_extract` 依赖 extract_backend；若配置为搜索专用后端（如 ddgs），无法抓取 URL 内容，**必须改用 browser** 打开镜像。
- xtracticle 页面是「文章页」，正文在 `document.body.innerText`，切片起点用文章标题行即可，避免把页脚的站点导航也带进摘要。
- 抓到的全文含站点页脚（「Built by … Not affiliated with X Corp.」等），整理时剔除。
