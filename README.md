# ninja

CLI web analyzer and security testing toolkit. Hybrid implementation: **Python** (CLI, HTTP fetch, rendering, discovery) + **C++** (analysis core).

Ninja inspects a URL and reports technologies, languages, databases, hosting/DNS, contacts, social links, and potential SQL injection indicators. It also bundles the **sqlmap** engine for active SQL injection testing, plus discovery/probing helpers.

## Features

- Technology, framework, CMS, library, and web server detection
- Programming/backend language detection
- Database guessing (passive + hosting/DNS inference)
- Content language, social links, emails, phones
- Subdomain discovery (passive CRT.sh + optional brute-force)
- Public/hidden page discovery and endpoint probing
- DNS/hosting provider inference
- Passive SQL error / SQL injection hint detection
- Active SQL injection testing via bundled sqlmap engine
- Multiple output formats: table, JSON, Markdown
- Config profiles, cache, retries, debug/trace modes
- Interactive shell

## Project Structure

```text
ninja/
├── Makefile
├── README.md
├── cpp/
│   ├── include/ninja/
│   └── src/
├── python/
│   ├── ninja.py
│   ├── fetcher.py
│   ├── renderer.py
│   ├── shell.py
│   ├── subdomains.py
│   ├── page_discovery.py
│   ├── probe.py
│   ├── dns_hosting.py
│   ├── db_scoring.py
│   ├── cache.py
│   ├── config.py
│   └── sqlmap_runner.py
├── data/
├── vendor/
│   └── sqlmap/
└── docs/
```

## Build

```sh
make
make install
```

This builds `cpp/bin/ninja_core` and installs it to `~/.local/bin`. Link the CLI:

```sh
ln -sf /path/to/ninja/python/ninja.py ~/.local/bin/ninja
chmod +x ~/.local/bin/ninja
```

## Usage

```sh
ninja <url>
ninja https://example.com --json
ninja https://example.com --timeout 20 --verbose
```

Common options:

- `--json` output JSON
- `--format {table,json,markdown}` output format
- `--output`, `-o` write output to file
- `--timeout` request timeout (seconds)
- `--user-agent` custom User-Agent
- `--verbose`, `-v` verbose output
- `--no-color` disable colors
- `--core-path` path to `ninja_core`
- `--config` config file path
- `--profile` config profile
- `--no-cache`, `--refresh`, `--cache-ttl`
- `--debug`, `--trace`
- `--fast` fast mode

## Discovery and Probing

```sh
ninja https://example.com --subdomains
ninja https://example.com --active-subdomains
ninja https://example.com --all-pages
ninja https://example.com --hidden-pages
ninja https://example.com --brute-paths
ninja https://example.com --probe
ninja https://example.com --deep
```

## DNS and Hosting

```sh
ninja https://example.com --dns-first --show-dns
```

## SQL Injection Testing (sqlmap engine)

Ninja bundles sqlmap under `vendor/sqlmap` and exposes it as a subcommand:

```sh
ninja sqlmap -u "http://example.com/page.php?id=1"
ninja sqli "http://example.com/page.php?id=1" --batch --level=2 --risk=2
ninja inject "http://example.com/page.php?id=1" --dbs
```

All standard sqlmap options are passed through. Examples:

```sh
ninja sqlmap "http://testphp.vulnweb.com/artists.php?artist=1" --batch --level=1 --risk=1
ninja sqlmap "https://example.com" --batch --crawl=2 --forms --threads=4 --answers="sitemap=N"
```

Interactive shell:

```sh
ninja shell example.com
```

```text
ninja(example.com)> analyze https://example.com
ninja(example.com)> pages
ninja(example.com)> subdomains
ninja(example.com)> sqlmap https://example.com/page.php?id=1 --batch
```

## Development

- Add a detector in C++: implement `ninja::Detector`, register in `main.cpp`.
- Signatures for technologies live in `cpp/src/detectors/tech_detector.cpp`.
- SQL error signatures live in `cpp/src/detectors/sql_error_detector.cpp`.
- Python side handles fetching, rendering, discovery, and orchestration.

Build after changes:

```sh
make clean && make
```

## Limitations

- Database detection is passive/heuristic.
- Requires network access for fetching and some discovery features.
- Active security testing must only be used on systems you own or have written permission to test.

## Legal Notice

The bundled sqlmap engine is intended for authorized security testing only. Users are responsible for complying with all applicable laws and for obtaining proper authorization before testing any system.
