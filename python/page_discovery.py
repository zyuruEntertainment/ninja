import concurrent.futures
from urllib.parse import urljoin, urlparse

import requests


COMMON_PATHS = [
    "/admin", "/login", "/wp-admin", "/wp-login.php", "/api", "/graphql",
    "/.env", "/.git", "/backup", "/config", "/dashboard", "/panel",
    "/robots.txt", "/sitemap.xml", "/favicon.ico", "/manifest.json",
]


def _same_host(url, base_host):
    try:
        return urlparse(url).hostname == base_host
    except Exception:
        return False


def discover_public_pages(start_url, max_pages=20, delay=0):
    import time
    base = start_url if "://" in start_url else "https://" + start_url
    parsed = urlparse(base)
    base_host = parsed.hostname
    seen = set()
    queue = [base]
    pages = []
    while queue and len(pages) < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            r = requests.get(url, timeout=10, allow_redirects=True, headers={"User-Agent": "ninja-cli"})
            pages.append({"url": url, "status": r.status_code, "final": r.url})
            # extract links
            from html.parser import HTMLParser

            class L(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.links = []

                def handle_starttag(self, tag, attrs):
                    if tag.lower() == "a":
                        for k, v in attrs:
                            if k == "href" and v:
                                self.links.append(v)

            lp = L()
            try:
                lp.feed(r.text)
            except Exception:
                pass
            for href in lp.links:
                full = urljoin(r.url, href)
                if _same_host(full, base_host) and full not in seen and len(pages) + len(queue) < max_pages * 3:
                    queue.append(full)
        except Exception:
            pages.append({"url": url, "status": None, "final": None})
        if delay:
            time.sleep(delay)
    return pages


def discover_hidden_pages(base_url, paths=None, concurrency=8):
    if paths is None:
        paths = COMMON_PATHS
    base = base_url if "://" in base_url else "https://" + base_url
    base = base.rstrip("/")
    results = []

    def check(path):
        url = base + path
        try:
            r = requests.get(url, timeout=8, allow_redirects=True, headers={"User-Agent": "ninja-cli"})
            return {"path": path, "url": url, "status": r.status_code, "final": r.url}
        except Exception:
            return {"path": path, "url": url, "status": None, "final": None}

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = [ex.submit(check, p) for p in paths]
        for fut in concurrent.futures.as_completed(futures):
            results.append(fut.result())
    hidden = [r for r in results if r["status"] not in (200, 301, 302, 303, 307, 308, None)]
    # "hidden" = non-standard / forbidden / not found? We'll classify 401/403/404 as hidden-ish
    hidden = [r for r in results if r["status"] in (401, 403, 404)]
    public = [r for r in results if r["status"] in (200, 301, 302, 303, 307, 308)]
    return {"base": base, "public": public, "hidden": hidden, "all": results}