# Trade Marketing Agent

Offline-first B2B trade marketing analysis for product content, website tracking, SEO review and read-only campaign preparation.

Trade Marketing Agent helps teams audit public product data and local analytics exports before they change a website or launch a campaign. It preserves unknown values, keeps source evidence with findings, and defaults to local execution. It does not publish content, create ads or promise search rankings.

## What works today

- Product-page content audit for descriptions, attributes, specification tables, categories, prices and image metadata.
- Deterministic HTML SEO/GEO review for title, meta description, H1, image ALT, canonical, internal links, JSON-LD and question-style headings.
- Offline GA4 analysis helpers and bounded read-only report contracts.
- Meta read-only client validation and local, non-publishable campaign drafts.
- WordPress public GET connector with allowlisted paths, bounded pages, caching, retries and checkpoint safety.
- JSON output, local HTML dashboard and synthetic fixtures that run without API keys.
- Batch CSV/JSON product audits with configurable rule thresholds and protected technical-parameter evidence.

## Architecture

```mermaid
flowchart LR
    A[Local fixture or approved connector] --> B[Normalization]
    B --> C[Deterministic audits]
    C --> D[Evidence-backed findings]
    D --> E[JSON / Markdown / HTML reports]
    D --> F[Optional human-reviewed draft]
```

Connectors read data and normalize it. Audit modules produce findings. Reporting code formats results. The default CLI does not call a network API.

## Quick start

Requires Python 3.11 or newer.

```bash
git clone <repository-url>
cd trade-marketing-agent
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
trade-marketing-agent --help
```

Run the local product demo:

```bash
trade-marketing-agent demo
```

Audit your own product snapshot using the same schema as `examples/products.json`:

```bash
trade-marketing-agent audit --input path/to/products.json --output reports/products.json
```

Run a batch CSV audit with rule overrides:

```bash
trade-marketing-agent audit --input examples/products.csv --rules examples/rules.json --output reports/batch-audit.json
```

Audit a local HTML page without network access:

```bash
trade-marketing-agent seo --input examples/page.html --url https://example.com/product
```

Check connector status. This command does not load credentials or access the network:

```bash
trade-marketing-agent status
```

## Example output

The product demo reports a sample count and writes a JSON audit containing each product, detected issues, evidence fields and review status. The SEO command writes findings with a `rule_id`, severity, evidence and a factual recommendation. The bundled inputs are synthetic and do not represent a real company.

## Configuration and permissions

Copy `.env.example` only when you need an optional connector. Keep tokens and OAuth files outside the repository. The WordPress connector requires an HTTPS origin supplied by the user. GA4 and Meta reads require explicit opt-in and approved read-only credentials. Missing credentials return an explicit unavailable state.

No connector has a content-write or ad-publishing method. A local Meta draft has `publishable: false` and still requires review of audience, creative, budget, landing page and tracking.

## Supported platforms and models

The current release supports WordPress public REST/Store API reads, local HTML/JSON input, GA4 Data API read-only report contracts and Meta Marketing API read-only validation. No language-model provider is required. An AI summarization layer is planned and is not included in the current release.

## Repository layout

```text
src/trade_marketing_agent/   reusable analysis and connector modules
examples/                    synthetic fixtures and runnable demos
tests/                       offline unit and CLI tests
docs/                        data contracts and design notes
.github/                     CI and issue templates
```

## Development

```bash
python -m pip install -e '.[dev]'
python -m unittest discover -s tests -v
ruff check src tests examples
```

The CI workflow runs package installation, linting, tests and the synthetic demo. Use synthetic or authorized public data in issues and pull requests. Never commit credentials, customer exports, logs or production snapshots.

## Scope and limitations

These are review heuristics, not search-engine rules. They do not guarantee indexing, rankings, conversions or AI citations. Product facts are never invented by the audit engine. Image checks inspect metadata only and do not prove that pixels match the product. Full-site crawling, CRM attribution, automatic content publication and automatic ad execution are outside the current release. Batch audits preserve technical input fields as evidence; they do not rewrite source data.

See [ROADMAP.md](ROADMAP.md) for planned work, [SECURITY.md](SECURITY.md) for security reporting and [CONTRIBUTING.md](CONTRIBUTING.md) for development guidance.

## License

MIT License. See [LICENSE](LICENSE). Dependency notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
