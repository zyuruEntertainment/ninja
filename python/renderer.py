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
        tt.add_column("Confidence")
        for tech in techs:
            conf = tech.get("confidence", 1.0)
            label = "high" if conf >= 0.9 else ("medium" if conf >= 0.7 else "low")
            tt.add_row(tech["name"], tech["category"], f"{conf:.2f} ({label})")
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

    providers = data.get("hosting_providers")
    if providers:
        console.print("\n[bold blue]Hosting/DNS providers[/bold blue]")
        for p in providers:
            console.print(f"  • {p}")

    sqlerrs = data.get("sql_errors", [])
    sqli = data.get("sql_injection", [])
    if sqlerrs or sqli:
        console.print("\n[bold red]SQL error / injection hints[/bold red]")
        for e in sqlerrs:
            console.print(f"  • {e.get('name')} — {e.get('evidence')} (conf: {e.get('confidence',1.0):.2f})")
        for e in sqli:
            console.print(f"  • {e.get('name')} — {e.get('evidence')} (conf: {e.get('confidence',1.0):.2f})")

    console.print("\n[bold magenta]Database (guessed)[/bold magenta]")
    dbs = data.get("databases", [])
    if dbs:
        for db in dbs:
            conf = db.get("confidence", 1.0)
            label = "high" if conf >= 0.9 else ("medium" if conf >= 0.7 else "low")
            console.print(f"  • {db['name']} — {db['note']} (conf: {conf:.2f} {label})")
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


def render_markdown(data):
    lines = []
    lines.append(f"# ninja web analyzer")
    lines.append("")
    lines.append(f"**URL:** {data['final_url']}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Status: {data['status_code']}")
    lines.append(f"- Redirected: {data['redirected']}")
    lines.append(f"- Response time: {data['response_time_sec']}s")
    lines.append(f"- IP: {data.get('ip') or '-'}")
    lines.append(f"- HTTPS: {data['https']}")
    lines.append(f"- Content-Type: {data.get('content_type') or '-'}")
    lines.append(f"- Page size: {data['page_size_bytes']} bytes")
    lines.append(f"- Server: {data.get('server') or '-'}")
    lines.append(f"- X-Powered-By: {data.get('powered_by') or '-'}")
    lines.append(f"- Generator: {data.get('generator') or '-'}")
    lines.append(f"- Title: {data.get('title') or '-'}")
    lines.append(f"- Meta description: {(data.get('meta_description') or '-')[:200]}")
    lines.append(f"- HTML lang: {data.get('html_lang') or '-'}")
    lines.append(f"- Content language: {data.get('content_language', 'unknown')}")
    lines.append("")
    lines.append("## Technologies")
    lines.append("")
    techs = data.get("technologies", [])
    if techs:
        lines.append("| Technology | Category | Confidence |")
        lines.append("|---|---|---|")
        for t in techs:
            lines.append(f"| {t['name']} | {t['category']} | {t.get('confidence',1.0):.2f} |")
    else:
        lines.append("_none detected_")
    lines.append("")
    lines.append("## Programming / Backend Languages")
    lines.append("")
    langs = data.get("programming_languages", [])
    if langs:
        for l in langs:
            lines.append(f"- {l}")
    else:
        lines.append("_none detected_")
    lines.append("")
    sqlerrs = data.get("sql_errors", [])
    sqli = data.get("sql_injection", [])
    if sqlerrs or sqli:
        lines.append("")
        lines.append("## SQL Error / Injection Hints")
        lines.append("")
        for e in sqlerrs + sqli:
            lines.append(f"- {e.get('name')} — {e.get('evidence')} (conf: {e.get('confidence',1.0):.2f})")

    lines.append("## Database (guessed)")
    lines.append("")
    dbs = data.get("databases", [])
    if dbs:
        for db in dbs:
            lines.append(f"- {db['name']} — {db['note']} (conf: {db.get('confidence',1.0):.2f})")
    else:
        lines.append("_none detected_")
    lines.append("")
    lines.append("## Social Links")
    lines.append("")
    social = data.get("social_links", {})
    if social:
        for k, v in social.items():
            lines.append(f"- {k}: {v}")
    else:
        lines.append("_none_")
    lines.append("")
    lines.append("## Contacts")
    lines.append("")
    emails = data.get("emails", [])
    phones = data.get("phones", [])
    if emails or phones:
        for e in emails:
            lines.append(f"- email: {e}")
        for p in phones:
            lines.append(f"- phone: {p}")
    else:
        lines.append("_none_")
    lines.append("")
    c = data.get("counts", {})
    lines.append("## Page Stats")
    lines.append("")
    lines.append(f"links={c.get('links',0)} images={c.get('images',0)} scripts={c.get('scripts',0)} forms={c.get('forms',0)}")
    lines.append("")
    return "\n".join(lines)
