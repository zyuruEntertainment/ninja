import time
import requests


USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 ninja-cli/1.0"
)


def normalize_url(url):
    url = (url or "").strip()
    if not url:
        raise ValueError("empty url")
    if "://" not in url:
        url = "https://" + url
    return url


def fetch(url, timeout=15, user_agent=USER_AGENT):
    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
    })
    start = time.time()
    resp = session.get(url, timeout=timeout, allow_redirects=True)
    elapsed = time.time() - start
    resp.encoding = resp.encoding or resp.apparent_encoding or "utf-8"
    return resp, session, elapsed
