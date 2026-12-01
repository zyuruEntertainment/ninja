#!/usr/bin/env python3
"""ninja - CLI web analyzer (Python + C++ core)."""

import argparse
import json
import os
import socket
import sys
import time
from html.parser import HTMLParser
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetcher import fetch, normalize_url, USER_AGENT, network_check
from bridge import run_core, core_version
from renderer import render, render_markdown
from config import load_config, apply_profile, merge_cli, DEFAULT_CONFIG
from cache import cache_read, cache_write
from dns_hosting import dns_hosting_summary
from db_scoring import enrich_databases

VERSION = "1.1.0"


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


def analyze(url, timeout=15, user_agent=None, verbose=False, debug=False, html_limit=300000,
           retries=2, retry_delay=1, connect_timeout=5, dns_first=False, show_dns=False):
    if user_agent is None:
        user_agent = USER_AGENT
    url = normalize_url(url)

    if debug:
        print(f"[debug] normalized url: {url}", file=sys.stderr)

    if debug:
        t0 = time.time()
    resp, session, elapsed = fetch(url, timeout=timeout, user_agent=user_agent,
                                 connect_timeout=connect_timeout, retries=retries,
                                 retry_delay=retry_delay)
    if debug:
        print(f"[debug] fetch done in {time.time()-t0:.3f}s status={resp.status_code}", file=sys.stderr)

    final_url = resp.url
    headers = dict(resp.headers)
    html_text = resp.text
    if len(html_text) > html_limit:
        html_text = html_text[:html_limit]

    parsed = PageParser()
    try:
        parsed.feed(html_text)
    except Exception:
        pass

    cookies = session.cookies.get_dict()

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
    if debug:
        t0 = time.time()
    core = run_core(context)
    if debug:
        print(f"[debug] core done in {time.time()-t0:.3f}s", file=sys.stderr)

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
        "sql_errors": core.get("sql_errors", []),
        "sql_injection": core.get("sql_injection", []),
        "counts": {
            "links": len(parsed.links),
            "images": len(parsed.images),
            "scripts": len(parsed.scripts) + parsed.inline_scripts,
            "forms": len(parsed.forms),
        },
        "forms": parsed.forms,
    }
    if verbose:
        data["headers"] = headers
    if dns_first:
        try:
            host_summary = dns_hosting_summary(url)
            data = enrich_databases(data, host_summary)
            if show_dns or debug:
                print(f"[dns] providers={host_summary.get('providers')}", file=sys.stderr)
                if show_dns:
                    print(f"[dns] records={host_summary.get('records')}", file=sys.stderr)
        except Exception as e:
            if debug:
                print(f"[debug] dns hosting failed: {e}", file=sys.stderr)
    if debug:
        print(f"[debug] techs={len(data['technologies'])} langs={len(data['programming_languages'])} dbs={len(data['databases'])}", file=sys.stderr)
    return data


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "shell":
        if len(sys.argv) < 3:
            print("Usage: ninja shell <domain>", file=sys.stderr)
            sys.exit(1)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import shell
        shell.run_shell(sys.argv[2])
        sys.exit(0)

    if len(sys.argv) > 1 and sys.argv[1] in ("sqlmap", "sqli", "inject"):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from sqlmap_runner import run_sqlmap
        rest = sys.argv[2:]
        url = None
        if rest and not rest[0].startswith("-"):
            url = rest[0]
            rest = rest[1:]
        rc = run_sqlmap(args=rest, url=url)
        sys.exit(rc)

    parser = argparse.ArgumentParser(
        prog="ninja",
        description="Analyze a web URL (Python + C++ core).",
    )
    parser.add_argument("url", nargs="?", help="URL to analyze")
    parser.add_argument("--version", action="version", version=f"ninja {VERSION} (core: {core_version()})")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--format", choices=["table", "json", "markdown"], default=None, help="Output format")
    parser.add_argument("--output", "-o", default=None, help="Write output to file")
    parser.add_argument("--timeout", type=int, default=None, help="Request timeout (seconds)")
    parser.add_argument("--user-agent", default=None, help="Custom User-Agent")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress stdout output")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    parser.add_argument("--core-path", default=None, help="Path to ninja_core binary")
    parser.add_argument("--config", default=None, help="Path to config file")
    parser.add_argument("--profile", default=None, help="Config profile name")
    parser.add_argument("--no-cache", action="store_true", help="Disable cache")
    parser.add_argument("--refresh", action="store_true", help="Force refresh (ignore cache)")
    parser.add_argument("--cache-ttl", type=int, default=None, help="Cache TTL in seconds")
    parser.add_argument("--no-network-check", action="store_true", help="Skip network preflight check")
    parser.add_argument("--fast", action="store_true", help="Fast mode (smaller HTML, shorter timeout)")
    parser.add_argument("--retry", type=int, default=None, help="Number of retries")
    parser.add_argument("--retry-delay", type=int, default=None, help="Retry delay (seconds)")
    parser.add_argument("--connect-timeout", type=int, default=None, help="Connect timeout (seconds)")
    parser.add_argument("--html-limit", type=int, default=None, help="HTML size limit (bytes)")
    parser.add_argument("--debug", action="store_true", help="Debug output to stderr")
    parser.add_argument("--trace", action="store_true", help="Trace output to stderr")
    parser.add_argument("--subdomains", action="store_true", help="Discover subdomains")
    parser.add_argument("--active-subdomains", action="store_true", help="Active subdomain brute-force")
    parser.add_argument("--only-live", action="store_true", help="Show only live subdomains")
    parser.add_argument("--only-hidden", action="store_true", help="Show only hidden subdomains")
    parser.add_argument("--export-subdomains", default=None, help="Export subdomains to file")
    parser.add_argument("--subdomain-cache-ttl", type=int, default=3600, help="Subdomain cache TTL")
    parser.add_argument("--all-pages", action="store_true", help="Discover all pages")
    parser.add_argument("--hidden-pages", action="store_true", help="Discover hidden pages")
    parser.add_argument("--brute-paths", action="store_true", help="Brute-force common paths")
    parser.add_argument("--deep", action="store_true", help="Deep mode (crawl + probe)")
    parser.add_argument("--probe", action="store_true", help="Probe common endpoints")
    parser.add_argument("--dns-first", action="store_true", help="Collect DNS/hosting before DB inference")
    parser.add_argument("--show-dns", action="store_true", help="Show DNS/hosting summary")
    args = parser.parse_args()

    if args.core_path:
        os.environ["NINJA_CORE"] = args.core_path

    if args.no_color:
        os.environ["NO_COLOR"] = "1"

    if not args.url:
        parser.error("url is required")

    cfg, cfg_path = load_config(args.config)
    if args.profile:
        try:
            cfg = apply_profile(cfg, args.profile)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        # profile from config
        if cfg.get("profile"):
            try:
                cfg = apply_profile(cfg, cfg.get("profile"))
            except ValueError as e:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)

    if args.fast:
        try:
            cfg = apply_profile(cfg, "fast")
        except ValueError:
            pass
        cfg["html_limit"] = min(int(cfg.get("html_limit", 300000)), 50000)
        cfg["timeout"] = min(int(cfg.get("timeout", 15)), 8)

    # sentinel for user-agent default
    ua_arg = args.user_agent
    if ua_arg is None:
        ua_arg = "DEFAULT" if cfg.get("user_agent") is None else cfg.get("user_agent")
    # merge cli into cfg
    ns = argparse.Namespace(**vars(args))
    ns.user_agent = ua_arg
    cfg = merge_cli(cfg, ns)

    if args.trace:
        cfg["debug"] = True
    debug = bool(cfg.get("debug", False) or args.debug or args.trace)

    # format default
    fmt = args.format or cfg.get("format", "table")
    if args.json:
        fmt = "json"

    timeout = int(cfg.get("timeout", 15))
    user_agent = cfg.get("user_agent")
    if user_agent == "DEFAULT":
        user_agent = None
    cache_enabled = bool(cfg.get("cache", True)) and not args.no_cache
    cache_ttl = args.cache_ttl if args.cache_ttl is not None else int(cfg.get("cache_ttl", 600))
    network_check_enabled = bool(cfg.get("network_check", True)) and not args.no_network_check

    url = normalize_url(args.url)

    # network check
    if network_check_enabled:
        try:
            if debug:
                print("[debug] running network check", file=sys.stderr)
            network_check(url, timeout=min(5, timeout))
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    # cache lookup
    data = None
    if cache_enabled and not args.refresh:
        data = cache_read(url, cache_ttl)
        if data is not None and debug:
            print("[debug] cache hit", file=sys.stderr)

    if data is None:
        try:
            data = analyze(
                url,
                timeout=timeout,
                user_agent=user_agent,
                verbose=bool(cfg.get("verbose", False) or args.verbose),
                debug=debug,
                html_limit=int(cfg.get("html_limit", 300000)),
                retries=int(cfg.get("retries", 2)),
                retry_delay=int(cfg.get("retry_delay", 1)),
                connect_timeout=int(cfg.get("connect_timeout", 5)),
                dns_first=bool(args.dns_first or args.deep),
                show_dns=bool(args.show_dns or args.debug),
            )
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        if cache_enabled:
            try:
                cache_write(url, data)
            except Exception as e:
                if debug:
                    print(f"[debug] cache write failed: {e}", file=sys.stderr)

    quiet = bool(cfg.get("quiet", False) or args.quiet)

    # discovery / deep mode extensions
    if args.subdomains or args.active_subdomains or args.all_pages or args.hidden_pages or args.brute_paths or args.deep or args.probe:
        if not quiet:
            print("\n[discovery]")
        if args.subdomains or args.active_subdomains or args.deep:
            from subdomains import discover_subdomains
            cache_key = "subdomain:" + url
            cached = None
            if not args.active_subdomains:
                cached = cache_read(cache_key, args.subdomain_cache_ttl)
            if cached is not None:
                res = cached
                if not quiet:
                    print("[cache] subdomain cache hit")
            else:
                res = discover_subdomains(url, active=args.active_subdomains)
                try:
                    cache_write(cache_key, res)
                except Exception:
                    pass
            if not quiet:
                print(f"Subdomains found: {res['count']} (live={len(res['live'])}, hidden={len(res['hidden'])})")
            live_list = res["live"]
            hidden_list = res["hidden"]
            if args.only_live:
                hidden_list = []
            if args.only_hidden:
                live_list = []
            if not quiet:
                for s in live_list[:50]:
                    print(f"  LIVE   {s['host']} ({s['status']}) {s.get('reason','')}")
                for s in hidden_list[:50]:
                    print(f"  HIDDEN {s['host']} ({s.get('status')}) {s.get('reason','')}")
            if args.export_subdomains:
                try:
                    with open(args.export_subdomains, "w", encoding="utf-8") as f:
                        for s in res["live"]:
                            f.write(s["host"] + "\n")
                        if not args.only_live:
                            for s in res["hidden"]:
                                f.write(s["host"] + "\n")
                    if not quiet:
                        print(f"Exported subdomains to {args.export_subdomains}")
                except Exception as e:
                    print(f"Export failed: {e}", file=sys.stderr)
        if args.all_pages or args.hidden_pages or args.brute_paths or args.deep:
            from page_discovery import discover_public_pages, discover_hidden_pages
            maxp = 50 if args.deep else 20
            pub = discover_public_pages(url, max_pages=maxp)
            hid = discover_hidden_pages(url)
            if not quiet:
                print(f"Public pages: {len(pub)}")
                for p in pub[:15]:
                    print(f"  {p['status']} {p['url']}")
                print(f"Hidden pages: {len(hid['hidden'])}")
                for h in hid["hidden"][:15]:
                    print(f"  {h['status']} {h['url']}")

        if args.deep or args.probe:
            from probe import probe_endpoints
            pres = probe_endpoints(url)
            if not quiet:
                print("Probe endpoints:")
                for p in pres:
                    print(f"  {p['status']} {p['path']} ({p['content_type']})")

    # render
    color = bool(cfg.get("color", True)) and not args.no_color

    if fmt == "json":
        out_text = json.dumps(data, indent=2, ensure_ascii=False, default=str)
    elif fmt == "markdown":
        out_text = render_markdown(data)
    else:
        # table: use rich render to string
        from io import StringIO
        from rich.console import Console
        buf = StringIO()
        console = Console(file=buf, force_terminal=color, no_color=not color)
        # temporarily render into buffer by calling render with console? render creates own console.
        # Fallback: call render (prints to stdout) unless output/quiet handling.
        out_text = None

    if args.output:
        if out_text is None:
            # render table to file via rich console file
            from rich.console import Console
            f = open(args.output, "w", encoding="utf-8")
            console = Console(file=f, force_terminal=color, no_color=not color)
            # monkey: call render but it creates its own Console; instead replicate? 
            # Simpler: use render to stdout then also? We'll handle below.
            f.close()
        # We'll handle table output separately
        pass

    # Handle table format output
    if fmt == "table" and out_text is None:
        if args.output:
            # render to file
            from rich.console import Console
            f = open(args.output, "w", encoding="utf-8")
            console = Console(file=f, no_color=not color)
            # render uses its own console; to capture, temporarily redirect stdout
            import contextlib
            with contextlib.redirect_stdout(f):
                render(data, verbose=bool(cfg.get("verbose", False) or args.verbose), no_color=not color)
            f.close()
            if not quiet:
                print(f"Saved output to {args.output}")
            return
        if not quiet:
            render(data, verbose=bool(cfg.get("verbose", False) or args.verbose), no_color=not color)
        return

    # For json/markdown
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out_text + "\n")
        if not quiet:
            print(f"Saved output to {args.output}")
    else:
        if not quiet:
            print(out_text)


if __name__ == "__main__":
    main()