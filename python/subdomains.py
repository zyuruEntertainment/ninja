import json
import socket
import concurrent.futures
import time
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


def resolve_host(host, timeout=3):
    try:
        socket.setdefaulttimeout(timeout)
        socket.gethostbyname(host)
        return True, "OK"
    except socket.gaierror:
        return False, "DNS_FAIL"
    except socket.timeout:
        return False, "DNS_TIMEOUT"
    except Exception as e:
        return False, f"DNS_ERROR:{type(e).__name__}"


def http_status(host, timeout=8):
    for scheme in ("https", "http"):
        url = f"{scheme}://{host}"
        try:
            r = requests.get(url, timeout=timeout, allow_redirects=True, headers={"User-Agent": "ninja-cli"})
            return r.status_code, r.url, "OK"
        except requests.exceptions.Timeout:
            continue
        except requests.exceptions.ConnectionError:
            continue
        except Exception as e:
            return None, None, f"HTTP_ERROR:{type(e).__name__}"
    return None, None, "UNREACHABLE"


def discover_subdomains(domain, active=False, wordlist=None, concurrency=10, resolve_timeout=3, http_timeout=8):
    domain = _normalize_domain(domain)
    found = set(crtsh_subdomains(domain))
    found.add(domain)

    if active and wordlist:
        try:
            with open(wordlist, "r", encoding="utf-8") as f:
                words = [w.strip() for w in f if w.strip()]
        except Exception:
            words = []
        candidates = [f"{w}.{domain}" for w in words]
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
            futures = {ex.submit(resolve_host, c, resolve_timeout): c for c in candidates}
            for fut in concurrent.futures.as_completed(futures):
                host = futures[fut]
                try:
                    ok, _ = fut.result()
                    if ok:
                        found.add(host)
                except Exception:
                    pass

    live = []
    hidden = []
    for host in sorted(found):
        ok, rreason = resolve_host(host, resolve_timeout)
        if not ok:
            hidden.append({"host": host, "status": None, "reason": rreason})
            continue
        status, final, hreason = http_status(host, http_timeout)
        if status is not None and status < 400:
            live.append({"host": host, "status": status, "url": final, "reason": "OK"})
        else:
            hidden.append({"host": host, "status": status, "reason": hreason if status is None else f"HTTP_{status}"})

    return {
        "domain": domain,
        "found": sorted(found),
        "live": live,
        "hidden": hidden,
        "count": len(found),
    }