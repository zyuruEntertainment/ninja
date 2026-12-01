import os
import tomllib
from pathlib import Path

DEFAULT_CONFIG = {
    "timeout": 15,
    "user_agent": None,
    "format": "table",
    "color": True,
    "cache": True,
    "cache_ttl": 600,
    "network_check": True,
    "verbose": False,
    "debug": False,
    "profile": None,
    "html_limit": 300000,
    "retries": 2,
    "retry_delay": 1,
    "connect_timeout": 5,
    "profiles": {
        "fast": {
            "timeout": 8,
            "html_limit": 50000,
            "cache_ttl": 120,
            "retries": 1,
        }
    },
}


def config_path(cli_path=None):
    if cli_path:
        return Path(cli_path).expanduser()
    env = os.environ.get("NINJA_CONFIG")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".config" / "ninja" / "config.toml"


def load_config(cli_path=None):
    path = config_path(cli_path)
    cfg = dict(DEFAULT_CONFIG)
    cfg["profiles"] = {}
    if not path.exists():
        return cfg, path
    try:
        if path.suffix.lower() in (".yaml", ".yml"):
            import yaml
            data = yaml.safe_load(path.read_text()) or {}
        else:
            data = tomllib.loads(path.read_text())
    except Exception:
        return cfg, path

    # flatten: top-level keys override defaults; profiles nested
    for k, v in data.items():
        if k == "profiles" and isinstance(v, dict):
            cfg["profiles"] = v
        elif k in cfg:
            cfg[k] = v
    return cfg, path


def apply_profile(cfg, name):
    if not name:
        return cfg
    profiles = cfg.get("profiles", {}) or {}
    prof = profiles.get(name)
    if not isinstance(prof, dict):
        raise ValueError(f"profile not found: {name}")
    out = dict(cfg)
    for k, v in prof.items():
        if k != "profiles":
            out[k] = v
    out["_profile"] = name
    return out


def merge_cli(cfg, args):
    # CLI overrides
    if getattr(args, "timeout", None) is not None:
        cfg["timeout"] = args.timeout
    if getattr(args, "format", None):
        cfg["format"] = args.format
    if getattr(args, "no_color", False):
        cfg["color"] = False
    if getattr(args, "verbose", False):
        cfg["verbose"] = True
    if getattr(args, "debug", False):
        cfg["debug"] = True
    if getattr(args, "quiet", False):
        cfg["quiet"] = True
    if getattr(args, "no_cache", False):
        cfg["cache"] = False
    if getattr(args, "cache_ttl", None) is not None:
        cfg["cache_ttl"] = args.cache_ttl
    if getattr(args, "no_network_check", False):
        cfg["network_check"] = False
    if getattr(args, "user_agent", None) and args.user_agent != "DEFAULT":
        cfg["user_agent"] = args.user_agent
    if getattr(args, "retry", None) is not None:
        cfg["retries"] = args.retry
    if getattr(args, "retry_delay", None) is not None:
        cfg["retry_delay"] = args.retry_delay
    if getattr(args, "connect_timeout", None) is not None:
        cfg["connect_timeout"] = args.connect_timeout
    if getattr(args, "html_limit", None) is not None:
        cfg["html_limit"] = args.html_limit
    return cfg