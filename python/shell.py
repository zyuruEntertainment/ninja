import shlex
import sys

sys.path.insert(0, __file__ and __import__("os").path.dirname(__file__) or ".")
import ninja as ninja_mod


class ShellSession:
    def __init__(self, domain):
        self.domain = domain
        self.last_data = None

    def prompt(self):
        return f"ninja({self.domain})> "


def _print_help():
    print("""
Commands:
  help                 Show this help
  analyze [url]        Analyze URL (uses domain if no url)
  subdomains [flags]   Discover subdomains
  pages                Discover public + hidden pages
  sqlmap [url] [opts]   Run SQL injection testing (sqlmap engine)
  crawl [opts]         Crawl site
  tech                 Show technologies from last analyze
  export <fmt> <file>  Export last result
  set domain <d>       Change domain
  exit / quit          Exit shell
""")


def run_shell(domain):
    session = ShellSession(domain)
    print(f"ninja interactive mode. Type 'help' for commands, 'exit' to quit.")
    while True:
        try:
            line = input(session.prompt()).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        try:
            parts = shlex.split(line)
        except ValueError:
            print("Parse error")
            continue
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd in ("exit", "quit"):
            break
        if cmd == "help":
            _print_help()
            continue
        if cmd == "set" and len(args) >= 2 and args[0] == "domain":
            session.domain = args[1]
            print(f"Domain set to {session.domain}")
            continue

        if cmd == "analyze":
            url = args[0] if args else session.domain
            try:
                data = ninja_mod.analyze(url, timeout=15, debug=False)
                session.last_data = data
                ninja_mod.render(data, verbose=False, no_color=False)
            except Exception as e:
                print(f"Error: {e}")
            continue

        if cmd == "subdomains":
            from subdomains import discover_subdomains
            active = "--active" in args
            res = discover_subdomains(session.domain, active=active)
            print(f"Found {res['count']} subdomains ({len(res['live'])} live, {len(res['hidden'])} hidden)")
            for s in res["live"]:
                print(f"  LIVE   {s['host']} ({s['status']})")
            for s in res["hidden"]:
                print(f"  HIDDEN {s['host']} ({s['status']})")
            continue

        if cmd == "pages":
            from page_discovery import discover_public_pages, discover_hidden_pages
            pub = discover_public_pages("https://" + session.domain, max_pages=15)
            hid = discover_hidden_pages("https://" + session.domain)
            print(f"Public pages: {len(pub)}")
            for p in pub[:10]:
                print(f"  {p['status']} {p['url']}")
            print(f"Hidden-ish pages: {len(hid['hidden'])}")
            for h in hid["hidden"]:
                print(f"  {h['status']} {h['url']}")
            continue

        if cmd == "tech":
            if session.last_data:
                ninja_mod.render(session.last_data, verbose=False, no_color=False)
            else:
                print("No analysis yet. Run 'analyze' first.")
            continue

        if cmd == "export":
            if len(args) < 2:
                print("Usage: export <json|markdown> <file>")
                continue
            fmt, path = args[0], args[1]
            if not session.last_data:
                print("No analysis yet.")
                continue
            if fmt == "json":
                import json
                with open(path, "w") as f:
                    json.dump(session.last_data, f, indent=2)
            elif fmt == "markdown":
                from renderer import render_markdown
                with open(path, "w") as f:
                    f.write(render_markdown(session.last_data))
            else:
                print("Unsupported format")
                continue
            print(f"Saved to {path}")
            continue

        if cmd in ("sqlmap", "sqli", "inject"):
            from sqlmap_runner import run_sqlmap
            if args and not args[0].startswith("-"):
                url = args[0]
                rest = args[1:]
            else:
                url = session.domain
                rest = args
            try:
                run_sqlmap(args=rest, url=url)
            except Exception as e:
                print(f"sqlmap error: {e}")
            continue

        print(f"Unknown command: {cmd}. Type 'help'.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: ninja shell <domain>")
        sys.exit(1)
    run_shell(sys.argv[1])