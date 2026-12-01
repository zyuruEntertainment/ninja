import json
import os
import struct
import subprocess
from pathlib import Path


def find_core():
    env = os.environ.get("NINJA_CORE")
    if env and os.path.exists(env):
        return env
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "cpp" / "bin" / "ninja_core",
        here.parent / "bin" / "ninja_core",
        Path.home() / ".local" / "bin" / "ninja_core",
        Path("/usr/local/bin/ninja_core"),
        Path("/usr/bin/ninja_core"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError(
        "ninja_core binary not found. Build it with `make` or set NINJA_CORE env var."
    )


def core_version():
    try:
        core = find_core()
        proc = subprocess.run([core, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out = (proc.stdout or "").strip()
        if not out:
            out = (proc.stderr or "").strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def run_core(context):
    core = find_core()
    magic = b"NINJA1\0"
    payload = magic
    order = ["url", "final_url", "headers", "cookies", "title", "html"]
    for key in order:
        value = context.get(key, "")
        if not isinstance(value, str):
            if key in ("headers", "cookies"):
                # convert dict to text
                if key == "headers":
                    value = "\n".join(f"{k}: {v}" for k, v in value.items())
                else:
                    value = "\n".join(f"{k}={v}" for k, v in value.items())
            else:
                value = str(value)
        b = value.encode("utf-8", "replace")
        payload += struct.pack("<I", len(b)) + b

    proc = subprocess.run(
        [core],
        input=payload,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "ninja_core failed: " + proc.stderr.decode("utf-8", "replace")
        )
    try:
        return json.loads(proc.stdout.decode("utf-8"))
    except json.JSONDecodeError as e:
        raise RuntimeError(f"invalid JSON from core: {e}\n{proc.stdout[:500]}")
