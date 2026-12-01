from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box


def render(data, verbose=False, no_color=False):
    console = Console(no_color=no_color)
    console.print(Panel.fit(
        f"[bold]ninja web analyzer[/bold]\n{data['final_url']}",
        border_style="cyan",
    ))

    t = Table(box=box.SIMPLE, show_header=False)
    t.add_column("Key", style="bold cyan", width=24)
    t.add_column("Value")
    rows = [
        ("Input URL", data["input_url"]),
        ("Final URL", data["final_url"]),
        ("Status", str(data["status_code"])),
        ("Redirected", str(data["redirected"])),
        ("Response time", f"{data['response_time_sec']}s"),
        ("IP", data.get("ip") or "-"),
        ("HTTPS", str(data["https"])),
        ("Content-Type", data.get("content_type") or "-"),
        ("Page size", f"{data['page_size_bytes']} bytes"),
        ("Server", data.get("server") or "-"),
        ("X-Powered-By", data.get("powered_by") or "-"),
        ("Generator", data.get("generator") or "-"),
        ("Title", data.get("title") or "-"),
        ("Meta description", (data.get("meta_description") or "-")[:200]),
        ("HTML lang", data.get("html_lang") or "-"),
        ("Content language", data.get("content_language", "unknown")),
    ]
    for k, v in rows:
        t.add_row(k, str(v))
    console.print(t)

    console.print("\n[bold green]Technologies detected[/bold green]")
    techs = data.get("technologies", [])
    if techs:
        tt = Table(box=box.SIMPLE)
        tt.add_column("Technology", style="green")
        tt.add_column("Category")
        for tech in techs:
            tt.add_row(tech["name"], tech["category"])
        console.print(tt)
    else:
        console.print("  (none detected)")

    console.print("\n[bold yellow]Programming / backend languages[/bold yellow]")
    langs = data.get("programming_languages", [])
    if langs:
        for l in langs:
            console.print(f"  • {l}")
    else:
        console.print("  (none detected)")

    console.print("\n[bold magenta]Database (guessed)[/bold magenta]")
    dbs = data.get("databases", [])
    if dbs:
        for db in dbs:
            console.print(f"  • {db['name']} — {db['note']}")
    else:
        console.print("  (none detected)")

    cookies = data.get("cookies", {})
    if cookies:
        console.print("\n[bold]Cookies[/bold]")
        for k, v in cookies.items():
            console.print(f"  • {k}={str(v)[:60]}")

    social = data.get("social_links", {})
    if social:
        console.print("\n[bold]Social links[/bold]")
        for k, v in social.items():
            console.print(f"  • {k}: {v}")

    emails = data.get("emails", [])
    phones = data.get("phones", [])
    if emails or phones:
        console.print("\n[bold]Contacts found[/bold]")
        for e in emails:
            console.print(f"  • email: {e}")
        for p in phones:
            console.print(f"  • phone: {p}")

    c = data.get("counts", {})
    console.print(
        f"\n[bold]Page stats:[/bold] links={c.get('links',0)} "
        f"images={c.get('images',0)} scripts={c.get('scripts',0)} forms={c.get('forms',0)}"
    )

    if verbose:
        console.print("\n[bold]Forms[/bold]")
        for f in data.get("forms", []):
            console.print(f"  {f}")
        console.print("\n[bold]Headers[/bold]")
        for k, v in data.get("headers", {}).items():
            console.print(f"  {k}: {v}")
