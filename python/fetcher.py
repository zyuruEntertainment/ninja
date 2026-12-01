import socket
import time
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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


def network_check(url, timeout=5):
    parsed = urlparse(url if "://" in url else "https://" + url)
    host = parsed.hostname
    if not host:
        raise ValueError("invalid host")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except Exception as e:
        raise RuntimeError(f"network check failed for {host}:{port}: {e}")


def _session(retries=2, retry_delay=1, user_agent=USER_AGENT):
    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
    })
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        backoff_factor=retry_delay,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET", "HEAD"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=4, pool_maxsize=8)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def fetch(url, timeout=15, user_agent=USER_AGENT, connect_timeout=5, retries=2, retry_delay=1):
    session = _session(retries=retries, retry_delay=retry_delay, user_agent=user_agent)
    start = time.time()
    resp = session.get(url, timeout=(connect_timeout, timeout), allow_redirects=True)
    elapsed = time.time() - start
    resp.encoding = resp.encoding or resp.apparent_encoding or "utf-8"
    return resp, session, elapsed