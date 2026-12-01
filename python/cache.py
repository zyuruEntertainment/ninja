import hashlib
import json
import os
import time
from pathlib import Path


def cache_dir():
    base = os.environ.get("NINJA_CACHE_DIR")
    if base:
        return Path(base).expanduser()
    return Path.home() / ".cache" / "ninja"


def cache_path(url):
    h = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return cache_dir() / f"{h}.json"


def cache_read(url, ttl):
    if ttl is None or ttl <= 0:
        return None
    p = cache_path(url)
    if not p.exists():
        return None
    try:
        obj = json.loads(p.read_text())
    except Exception:
        return None
    cached_at = obj.get("_cached_at", 0)
    if time.time() - cached_at > ttl:
        return None
    return obj.get("data")


def cache_write(url, data):
    p = cache_path(url)
    p.parent.mkdir(parents=True, exist_ok=True)
    obj = {"_cached_at": time.time(), "data": data}
    p.write_text(json.dumps(obj, ensure_ascii=False))


def cache_clear(url=None):
    if url:
        p = cache_path(url)
        if p.exists():
            p.unlink()
        return
    d = cache_dir()
    if d.exists():
        for p in d.glob("*.json"):
            p.unlink()