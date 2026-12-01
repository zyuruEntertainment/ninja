import json
import socket
import concurrent.futures
from urllib.parse import urlparse

import requests


def _normalize_domain(domain):
    domain = domain.strip().lower()
    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def crtsh_subdomains(domain):
    domain = _normalize_domain(domain)
    url = f"https://crt.sh/?q=%25.{domain}&output=json"
    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "ninja-cli"})
        if resp.status_code != 200:
            return []
        data = resp.json()
    except Exception:
        return []
    names = set()
    for entry in data:
        name = entry.get("name_value", "")
        for line in str(name).splitlines():
            line = line.strip().lower()
            if line and "*" not in line and line.endswith(domain):
                names.add(line)
    return sorted(names)


def resolve_host(host):
    try:
        socket.gethostbyname(host)
        return True
    except Exception:
        return False


def discover_subdomains(domain, active=False, wordlist=None, concurrency=10):
    domain = _normalize_domain(domain)
    found = set(crtsh_subdomains(domain))
    # include root
    found.add(domain)
    if active and wordlist:
        try:
            with open(wordlist, "r", encoding="utf-8") as f:
                words = [w.strip() for w in f if w.strip()]
        except Exception:
            words = []
        candidates = [f"{w}.{domain}" for w in words]
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
            futures = {ex.submit(resolve_host, c): c for c in candidates}
            for fut in concurrent.futures.as_completed(futures):
                host = futures[fut]
                try:
                    if fut.result():
                        found.add(host)
                except Exception:
                    pass
    # validate live
    live = []
    hidden = []
    for host in sorted(found):
        url = f"https://{host}"
        try:
            r = requests.get(url, timeout=8, allow_redirects=True, headers={"User-Agent": "ninja-cli"})
            if r.status_code < 400:
                live.append({"host": host, "status": r.status_code, "url": r.url})
            else:
                hidden.append({"host": host, "status": r.status_code})
        except Exception:
            hidden.append({"host": host, "status": None})
    return {
        "domain": domain,
        "found": sorted(found),
        "live": live,
        "hidden": hidden,
        "count": len(found),
    }