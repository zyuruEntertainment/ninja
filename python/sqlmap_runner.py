"""Wrapper to invoke the vendored sqlmap engine from ninja."""

import os
import subprocess
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SQLMAP_DIR = os.path.join(PROJECT_ROOT, "vendor", "sqlmap")
SQLMAP_SCRIPT = os.path.join(SQLMAP_DIR, "sqlmap.py")


def find_sqlmap():
    if os.path.isfile(SQLMAP_SCRIPT):
        return SQLMAP_SCRIPT
    # fallback: allow SQLMAP_DIR override
    env = os.environ.get("SQLMAP_DIR")
    if env and os.path.isfile(os.path.join(env, "sqlmap.py")):
        return os.path.join(env, "sqlmap.py")
    return None


def run_sqlmap(args=None, url=None, extra=None):
    script = find_sqlmap()
    if script is None:
        print("sqlmap engine not found. Expected vendor/sqlmap/sqlmap.py", file=sys.stderr)
        return 2

    cmd = [sys.executable, script]
    args = list(args or [])
    if url and "-u" not in args and "--url" not in args:
        # convenience: treat a bare url as target
        cmd += ["-u", url]
    cmd += args
    if extra:
        cmd += list(extra)

    # sqlmap writes to its own output dir; run with cwd = sqlmap dir so imports resolve
    env = dict(os.environ)
    env.setdefault("PYTHONPATH", SQLMAP_DIR)
    try:
        proc = subprocess.run(cmd, cwd=SQLMAP_DIR, env=env)
        return proc.returncode
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        print(f"Failed to run sqlmap: {e}", file=sys.stderr)
        return 1


def sqlmap_version():
    script = find_sqlmap()
    if script is None:
        return "unknown"
    try:
        proc = subprocess.run([sys.executable, script, "--version"], cwd=os.path.dirname(script),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        out = (proc.stdout or proc.stderr or "").strip()
        return out.splitlines()[0] if out else "unknown"
    except Exception:
        return "unknown"
