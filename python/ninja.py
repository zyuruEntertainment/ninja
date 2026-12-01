#!/usr/bin/env python3
"""ninja - CLI web analyzer (Python + C++ core)."""

import argparse
import json
import os
import socket
import sys
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetcher import fetch, normalize_url, USER_AGENT
from bridge import run_core
from renderer import render


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.lang = ""
        self.meta = {}
        self.links = []
        self.scripts = []
        self.inline_scripts = 0
        self.images = []
        self.forms = []
        self._current_form = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        t = tag.lower()
        if t == "html" and "lang" in a:
            self.lang = a["lang"]
        elif t == "title":
            self._in_title = True
        elif t == "meta":
            key = a.get("name") or a.get("property") or a.get("http-equiv")
            val = a.get("content")
            if key and val:
                self.meta[key.lower()] = val
            if (a.get("http-equiv") or "").lower() == "content-language" and val:
                self.meta["content-language"] = val
        elif t == "link":
            href = a.get("href")
            if href:
                self.links.append(href)
        elif t == "script":
            src = a.get("src")
            if src:
                self.scripts.append(src)
            else:
                self.inline_scripts += 1
        elif t == "img":
            src = a.get("src")
            if src:
                self.images.append(src)
        elif t == "form":
            self._current_form = {"action": a.get("action", ""), "method": (a.get("method") or "get").lower()}
            self.forms.append(self._current_form)
        elif t == "input" and self._current_form is not None:
            self._current_form.setdefault("inputs", []).append(a.get("name") or a.get("type"))

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self._in_title = False
        if tag.lower() == "form":
            self._current_form = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def analyze(url, timeout=15, user_agent=USER_AGENT, verbose=False):
    url = normalize_url(url)
    resp, session, elapsed = fetch(url, timeout, user_agent)
    final_url = resp.url
    headers = dict(resp.headers)
    html_text = resp.text

    # Truncate very large pages to keep analysis responsive
    if len(html_text) > 300000:
        html_text = html_text[:300000]
    parsed = PageParser()
    try:
        parsed.feed(html_text)
    except Exception:
        pass

    cookies = session.cookies.get_dict()

    # basic ip
    try:
        ip = socket.gethostbyname(urlsplit(final_url).hostname)
    except Exception:
        ip = None

    context = {
        "url": url,
        "final_url": final_url,
        "headers": headers,
        "cookies": cookies,
        "title": parsed.title.strip(),
        "html": html_text,
    }
    core = run_core(context)

    data = {
        "input_url": url,
        "final_url": final_url,
        "status_code": resp.status_code,
        "redirected": final_url != url,
        "response_time_sec": round(elapsed, 3),
        "content_type": headers.get("Content-Type"),
        "content_length": headers.get("Content-Length"),
        "page_size_bytes": len(resp.content),
        "ip": ip,
        "title": parsed.title.strip(),
        "meta_description": parsed.meta.get("description"),
        "meta_keywords": parsed.meta.get("keywords"),
        "html_lang": parsed.lang or None,
        "content_language": core.get("content_language", "unknown"),
        "server": headers.get("Server"),
        "powered_by": headers.get("X-Powered-By"),
        "generator": parsed.meta.get("generator"),
        "https": final_url.lower().startswith("https://"),
        "cookies": cookies,
        "programming_languages": core.get("programming_languages", []),
        "technologies": core.get("technologies", []),
        "databases": core.get("databases", []),
        "social_links": core.get("social_links", {}),
        "emails": core.get("emails", []),
        "phones": core.get("phones", []),
        "counts": {
            "links": len(parsed.links),
            "images": len(parsed.images),
            "scripts": len(parsed.scripts) + parsed.inline_scripts,
            "forms": len(parsed.forms),
        },
        "forms": parsed.forms,
        "headers": headers if verbose else {},
    }
    if not verbose:
        data.pop("headers", None)
    return data


def main():
    parser = argparse.ArgumentParser(prog="ninja", description="Analyze a web URL (Python + C++ core).")
    parser.add_argument("url", help="URL to analyze")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--timeout", type=int, default=15, help="Request timeout (seconds)")
    parser.add_argument("--user-agent", default=USER_AGENT, help="Custom User-Agent")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    parser.add_argument("--core-path", default=None, help="Path to ninja_core binary")
    args = parser.parse_args()

    if args.core_path:
        os.environ["NINJA_CORE"] = args.core_path

    if args.no_color:
        os.environ["NO_COLOR"] = "1"

    try:
        data = analyze(args.url, timeout=args.timeout, user_agent=args.user_agent, verbose=args.verbose)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    else:
        render(data, verbose=args.verbose, no_color=args.no_color)


if __name__ == "__main__":
    main()