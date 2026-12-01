# Demo script and capture checklist

The following commands are the real v0.1.0 demo path:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
trade-marketing-agent status
trade-marketing-agent demo
trade-marketing-agent seo --input examples/page.html --url https://example.com/product
```

The demo uses only the synthetic files in `examples/`. The expected product demo output is written to `reports/example-product-audit.json`; the SEO command prints a deterministic JSON report. Capture these commands in a terminal or screen recorder if a GIF is needed. Do not include real credentials, customer exports, private URLs or production screenshots in a public recording.
