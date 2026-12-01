# ninja

CLI web analyzer: inspect a URL and report technologies, languages, databases, and more.

Hybrid implementation: **Python** (CLI, HTTP fetch, rendering) + **C++** (analysis core).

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

Options:
- `--json` output JSON
- `--timeout` request timeout (seconds)
- `--user-agent` custom User-Agent
- `--verbose`, `-v` verbose output
- `--no-color` disable colors
- `--core-path` path to `ninja_core`

## Development

- Add a detector in C++: implement `ninja::Detector`, register in `main.cpp`.
- Signatures live in `cpp/src/detectors/tech_detector.cpp`.
- Python side handles fetching and rendering.

## Limitations

- Database detection is passive/heuristic.
- Requires network access for fetching.
