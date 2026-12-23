# LLM wiki: index

Scubadive documentation in plain Markdown, written for coding agents.
Start with `overview.md`. `python3 tools/build_wiki.py` writes the
reference pages from the source.

Pages:

- [`overview.md`](overview.md): What the project is, how it is laid out, and how to run it.
- [`agent-guide.md`](agent-guide.md): How an LLM/agent should read this wiki and use the package.
- [`architecture.md`](architecture.md): Module map, data flow, and the session loop.
- [`command-language.md`](command-language.md): The line-based desktop command language and its semantics.
- [`models.md`](models.md): User-supplied model providers and how to configure or add one.
- [`platforms.md`](platforms.md): What each platform needs, and what has been tested on it.
- [`recipes.md`](recipes.md): Copy-paste usage recipes for CLI, Python, HTTP, and models.
- [`glossary.md`](glossary.md): Terms used across the codebase and findings.
- [`reference-cli.md`](reference-cli.md): Auto-generated CLI command and option reference (from scubadive.cli).
- [`reference-config.md`](reference-config.md): Auto-generated Config / ModelSpec fields and defaults.
- [`reference-events.md`](reference-events.md): Auto-generated Scubadive v1 event vocabulary and limits.
- [`reference-errors.md`](reference-errors.md): Auto-generated user-facing error strings with source locations.
- [`reference-symbols.md`](reference-symbols.md): Auto-generated module, class, and function index with docstrings.
- [`reference-schema.md`](reference-schema.md): Auto-generated SQLite schema and TaskRecord fields.
- [`reference-tests.md`](reference-tests.md): Auto-generated test inventory grouped by test module.

Machine-readable metadata: [`manifest.json`](manifest.json)

Repository root docs: [`../README.md`](../README.md),
[`../docs/PROTOCOL.md`](../docs/PROTOCOL.md),
[`../FINDINGS.md`](../FINDINGS.md).

## How to keep this wiki current

```sh
python3 tools/build_wiki.py          # regenerate
python3 tools/build_wiki.py --check  # CI check
```
