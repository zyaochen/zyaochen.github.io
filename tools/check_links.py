#!/usr/bin/env python3
"""Check the links in static pages and Markdown files.

Usage: python3 tools/check_links.py FILE...

- relative and root paths (style.css, /favicon.svg) must exist next to the repo root
- "#id" must match an id in the same file; "https://zyaochen.github.io/#id" in the fetched page
- https://zyaochen.github.io/... and https://github.com/... must answer 200
- GitHub blob links and Colab links to GitHub notebooks are checked on raw.githubusercontent.com
- other hosts (badges, npm, ...) are listed as skipped, not fetched

The same file is kept in zyaochen/zyaochen.github.io and zyaochen/zyaochen.
"""

import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = "zyaochen.github.io"
LINK = re.compile(r"""(?:href|src)="([^"]+)"|\]\((https?://[^)\s]+)\)""")
ID = re.compile(r'\bid="([^"]+)"')
BLOB = re.compile(r"^/(?:github/)?([^/]+)/([^/]+)/blob/([^/]+)/(.+)$")
RETRY = {429, 500, 502, 503, 504}


def links(path):
    text = path.read_text(encoding="utf-8")
    return [unescape(a or b) for a, b in LINK.findall(text)], set(ID.findall(text))


def target(url):
    """Return the URL to fetch for an external link, or None to skip it."""
    u = urlsplit(url)
    if u.netloc == "colab.research.google.com" or (u.netloc == "github.com" and "/blob/" in u.path):
        m = BLOB.match(u.path)
        if m:
            owner, repo, ref, rest = m.groups()
            return f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{rest}"
        return None
    if u.netloc in (SITE, "github.com"):
        return u._replace(fragment="").geturl()
    return None


def fetch(url):
    """Return (status, body); body is kept only for pages on our own site."""
    req = urllib.request.Request(url, headers={"User-Agent": "check-links"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", "replace") if SITE in url else ""
                return r.status, body
        except urllib.error.HTTPError as e:
            if e.code not in RETRY or attempt == 3:
                return e.code, ""
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 3:
                return str(e), ""
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def main():
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        sys.exit(__doc__)
    bad, remote, skipped = [], {}, {}
    for f in files:
        found, ids = links(f)
        for url in found:
            u = urlsplit(url)
            if url.startswith("#"):
                if url[1:] and url[1:] not in ids:
                    bad.append(f"{f}: {url} (no such id)")
            elif u.scheme in ("http", "https"):
                t = target(url)
                if t:
                    remote.setdefault(t, []).append((f, url))
                else:
                    skipped[u.netloc] = skipped.get(u.netloc, 0) + 1
            elif u.scheme in ("", "file") and not u.netloc:
                local = ROOT / u.path.lstrip("/") if u.path.startswith("/") else f.parent / u.path
                if u.path and not local.exists():
                    bad.append(f"{f}: {url} (missing file)")
                elif (
                    u.fragment
                    and local.is_file()
                    and f'id="{u.fragment}"' not in local.read_text(encoding="utf-8")
                ):
                    bad.append(f"{f}: {url} (no such id in {local.name})")
    with ThreadPoolExecutor(8) as pool:
        results = dict(zip(remote, pool.map(fetch, remote)))
    for t, (status, body) in results.items():
        for f, url in remote[t]:
            frag = urlsplit(url).fragment
            if status != 200:
                bad.append(f"{f}: {url} ({status})")
            elif frag and SITE in t and f'id="{frag}"' not in body:
                bad.append(f"{f}: {url} (no such id on the page)")
    skip = ", ".join(f"{h} {n}" for h, n in sorted(skipped.items()))
    print(f"checked {len(remote)} URLs; skipped {skip or 'none'}")
    if bad:
        print("\n".join(bad))
        sys.exit(f"{len(bad)} broken links")


if __name__ == "__main__":
    main()
