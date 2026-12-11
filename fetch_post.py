#!/usr/bin/env python3
"""Read a public Reddit post through the Parallel MCP web_fetch tool.

Usage:
  fetch_post.py <reddit-url | redd.it/id | post-id> [--raw]

Reddit blocks non-browser clients and closed self-serve API access, so
this helper routes the fetch through the Parallel Search MCP server
(keyless anonymous tier, via the bundled parallel_client.py), whose
fetcher follows Reddit share-link redirects. Public posts only: the URL
transits Parallel's US servers. No Reddit login or API key is used.

Prints a compact JSON summary by default, or the full Parallel response
with --raw.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

PARALLEL_CLIENT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "parallel_client.py"
)
OBJECTIVE = (
    "Return the full post title, author username, subreddit, complete "
    "post body text, and the top comments with their authors."
)


def parse_target(arg):
    """Return a fetchable Reddit URL for any accepted input form."""
    arg = arg.strip()
    # Canonical comments URL (with or without subreddit/slug/query).
    m = re.search(r"reddit\.com/(?:r/[^/]+/)?comments/([a-z0-9]+)", arg, re.I)
    if m:
        sub = re.search(r"reddit\.com/r/([^/]+)/comments/", arg, re.I)
        if sub:
            return f"https://www.reddit.com/r/{sub.group(1)}/comments/{m.group(1)}/"
        return f"https://www.reddit.com/comments/{m.group(1)}/"
    # Share link: Parallel's fetcher follows the /s/ redirect itself
    # (verified 2026-12-12), so pass it through unchanged.
    m = re.search(r"reddit\.com/r/[^/]+/s/[A-Za-z0-9]+", arg)
    if m:
        return "https://www." + m.group(0)
    # redd.it short link or bare post id.
    m = re.search(r"redd\.it/([a-z0-9]+)", arg, re.I)
    if m:
        return f"https://www.reddit.com/comments/{m.group(1)}/"
    if re.fullmatch(r"[a-z0-9]{5,10}", arg):
        return f"https://www.reddit.com/comments/{arg}/"
    raise SystemExit(f"cannot parse a Reddit post reference from: {arg}")


def fetch_via_parallel(url):
    args = {"urls": [url], "objective": OBJECTIVE}
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False
    ) as fh:
        json.dump(args, fh)
        args_path = fh.name
    try:
        proc = subprocess.run(
            [
                sys.executable,
                PARALLEL_CLIENT,
                "call-tool",
                "--name",
                "web_fetch",
                "--arguments-file",
                args_path,
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
    finally:
        os.unlink(args_path)
    if proc.returncode != 0:
        raise SystemExit(
            f"parallel web_fetch failed (exit {proc.returncode}): "
            f"{proc.stderr.strip()[:500]}"
        )
    return json.loads(proc.stdout)


def summarize(url, data):
    inner = json.loads(data["content"][0]["text"])
    results = inner.get("results") or []
    if not results:
        raise SystemExit("parallel web_fetch returned no results")
    result = results[0]
    excerpts = result.get("excerpts") or []
    text = "\n\n".join(excerpts)

    title = result.get("title") or ""
    subreddit = None
    m = re.search(r" : r/([A-Za-z0-9_]+)\s*$", title)
    if m:
        subreddit = m.group(1)
        title = title[: m.start()].strip()
    if not subreddit:
        m = re.search(r"reddit\.com/r/([A-Za-z0-9_]+)/", url)
        subreddit = m.group(1) if m else None
    # Parallel sometimes returns Reddit's generic page title; the post
    # title is then the markdown H1 in the excerpt text.
    if not title or title.startswith("Reddit - "):
        m = re.search(r"^# (.+)$", text, re.M)
        if m:
            title = m.group(1).strip()

    post_id = None
    m = re.search(r"reddit\.com/(?:r/[^/]+/)?comments/([a-z0-9]+)", text)
    if m:
        post_id = m.group(1)
    if not post_id:
        m = re.search(r"/comments/([a-z0-9]+)", url)
        post_id = m.group(1) if m else None

    # First u/<name> link in the page text is the post author.
    author = None
    m = re.search(r"\[u/([A-Za-z0-9_-]+)\]\(https://www\.reddit\.com/user/", text)
    if m:
        author = m.group(1)

    canonical = None
    if post_id and subreddit:
        canonical = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}/"
    elif post_id:
        canonical = f"https://www.reddit.com/comments/{post_id}/"

    return {
        "url": canonical or url,
        "fetched_url": url,
        "post_id": post_id,
        "subreddit": subreddit,
        "author": author,
        "title": title or None,
        "text": text,
        "excerpts": excerpts,
    }


def main():
    args = [a for a in sys.argv[1:] if a != "--raw"]
    raw = "--raw" in sys.argv
    if len(args) != 1:
        raise SystemExit(__doc__)
    url = parse_target(args[0])
    data = fetch_via_parallel(url)
    if raw:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    summary = summarize(url, data)
    # Excerpt quality varies between fetches (share links especially can
    # come back truncated with a generic title). One retry, keep the
    # longer text.
    if len(summary["text"]) < 3000:
        retry = summarize(url, fetch_via_parallel(url))
        if len(retry["text"]) > len(summary["text"]):
            summary = retry
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
