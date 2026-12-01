import requests


COMMON_PROBES = [
    "/robots.txt", "/sitemap.xml", "/favicon.ico", "/manifest.json",
    "/wp-login.php", "/wp-admin", "/admin", "/login", "/api", "/graphql",
    "/.env", "/.git",
]


def probe_endpoints(base_url, paths=None, concurrency=6):
    if paths is None:
        paths = COMMON_PROBES
    base = base_url.rstrip("/")
    results = []
    for p in paths:
        url = base + p
        try:
            r = requests.get(url, timeout=8, allow_redirects=True, headers={"User-Agent": "ninja-cli"})
            results.append({"path": p, "status": r.status_code, "content_type": r.headers.get("Content-Type"), "final": r.url})
        except Exception:
            results.append({"path": p, "status": None, "content_type": None, "final": None})
    return results