# reddit-fetcher

Fetch a public Reddit post (title, author, body, top comments) as JSON —
no Reddit login, no API key, no browser.

## Why

Reddit returns 403 anti-bot pages to non-browser clients and closed
self-serve API-app creation in November 2025, so the usual
`curl post.json` / OAuth routes no longer work for casual use.

## How it works

The fetch is routed through [Parallel](https://parallel.ai)'s hosted
Search MCP server (`https://search.parallel.ai/mcp`), which serves a
keyless anonymous free tier. Its `web_fetch` tool retrieves the Reddit
page server-side and follows share-link (`/s/...`) redirects.
`fetch_post.py` parses the returned excerpts into a compact JSON summary.
The bundled `parallel_client.py` is a minimal MCP client for that
endpoint (only `web_search` / `web_fetch` are allowed).

## Requirements

- Python 3.9+
- [`requests`](https://pypi.org/project/requests/) (`pip install requests`)

## Usage

```bash
# Share link
python3 fetch_post.py "https://www.reddit.com/r/AIIncomeLab/s/icBsrR7E2V"

# Canonical comments URL
python3 fetch_post.py "https://www.reddit.com/r/AIIncomeLab/comments/1ygkyo2/"

# Short link or bare post id
python3 fetch_post.py "https://redd.it/1ygkyo2"
python3 fetch_post.py 1ygkyo2

# Full raw Parallel response instead of the summary
python3 fetch_post.py 1ygkyo2 --raw
```

## Output

```json
{
  "url": "https://www.reddit.com/r/AIIncomeLab/comments/1ygkyo2/",
  "fetched_url": "https://www.reddit.com/r/AIIncomeLab/s/icBsrR7E2V",
  "post_id": "1ygkyo2",
  "subreddit": "AIIncomeLab",
  "author": "Ok-Method-npo",
  "title": "How I Built a Faceless YouTube Channel to $41k/Month Using Claude AI",
  "text": "<post body + top comments, markdown>",
  "excerpts": ["<raw excerpt chunks from Parallel>"]
}
```

## Limitations

- **Public posts only.** Fetched URLs transit Parallel's US servers;
  never send private or sensitive URLs through this tool.
- Excerpts are relevance-trimmed by Parallel: very long posts/threads
  may be truncated, comments have no scores or threading, and page
  chrome (menus etc.) can appear in the text. If a fetch comes back
  short (< 3000 chars) the tool retries once and keeps the longer result.
- Each fetch takes roughly 10–30 seconds.
- The anonymous Parallel tier is rate-limited; heavy use may be
  throttled. Parallel labels this standalone Search MCP "legacy", so
  the free endpoint may change or disappear.

## 中文说明

抓取公开 Reddit 帖子（标题、作者、正文、热门评论）并输出 JSON，
无需 Reddit 登录、API key 或浏览器。Reddit 对非浏览器抓取返回 403
且已关闭自助 API 申请，本工具改走 Parallel 的免费匿名 MCP
`web_fetch` 通道（其抓取器会跟随 `/s/` 分享链接跳转）。
用法见上方 Usage；注意 URL 会经 Parallel 美国服务器中转，
只用于公开帖子；摘录可能截断，单次约 10–30 秒，匿名档有限流。

## License

MIT
