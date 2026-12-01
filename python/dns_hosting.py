import json
import socket
import subprocess
from urllib.parse import urlparse

import requests


def _run(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return out.stdout or ""
    except Exception:
        return ""


def collect_dns(domain):
    domain = domain.strip().lower()
    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    records = {"A": [], "AAAA": [], "CNAME": [], "MX": [], "NS": [], "TXT": []}
    # A/AAAA via dig
    for rtype in ("A", "AAAA", "CNAME", "MX", "NS", "TXT"):
        out = _run(["dig", "+short", domain, rtype])
        for line in out.splitlines():
            line = line.strip()
            if line:
                records[rtype].append(line)
    # fallback socket A
    if not records["A"] and not records["AAAA"]:
        try:
            for info in socket.getaddrinfo(domain, None):
                ip = info[4][0]
                if ":" in ip:
                    if ip not in records["AAAA"]:
                        records["AAAA"].append(ip)
                else:
                    if ip not in records["A"]:
                        records["A"].append(ip)
        except Exception:
            pass
    return records


def ip_info(ip):
    info = {"ip": ip, "reverse": None, "asn": None, "org": None, "isp": None}
    try:
        info["reverse"] = socket.gethostbyaddr(ip)[0]
    except Exception:
        info["reverse"] = None
    try:
        r = requests.get(f"http://ip-api.com/json/{ip}?fields=as,org,isp,reverse", timeout=8)
        if r.status_code == 200:
            d = r.json()
            info["asn"] = d.get("as")
            info["org"] = d.get("org")
            info["isp"] = d.get("isp")
            if not info["reverse"]:
                info["reverse"] = d.get("reverse")
    except Exception:
        pass
    return info


def detect_hosting(records, ip_infos):
    hints = []
    text = " ".join(str(v) for v in records.values()).lower()
    for ip in records.get("A", []) + records.get("AAAA", []):
        # ip_info already collected
        pass
    for info in ip_infos:
        for field in ("asn", "org", "isp", "reverse"):
            val = (info.get(field) or "").lower()
            text += " " + val

    providers = []
    mapping = {
        "cloudflare": ["cloudflare"],
        "aws": ["amazon", "aws", "ec2"],
        "gcp": ["google", "gcp"],
        "azure": ["microsoft", "azure"],
        "digitalocean": ["digitalocean"],
        "supabase": ["supabase"],
        "neon": ["neon"],
        "planetscale": ["planetscale"],
        "firebase": ["firebase", "google firebase"],
        "upstash": ["upstash"],
        "cpanel": ["cpanel"],
        "hostinger": ["hostinger"],
        "godaddy": ["godaddy"],
        "bluehost": ["bluehost"],
        "siteground": ["siteground"],
    }
    for name, keys in mapping.items():
        if any(k in text for k in keys):
            providers.append(name)
    # dedup
    providers = sorted(set(providers))
    return providers, text


def dns_hosting_summary(domain):
    records = collect_dns(domain)
    ips = records.get("A", []) + records.get("AAAA", [])
    infos = [ip_info(ip) for ip in ips[:5]]
    providers, text = detect_hosting(records, infos)
    return {
        "domain": domain,
        "records": records,
        "ip_info": infos,
        "providers": providers,
    }