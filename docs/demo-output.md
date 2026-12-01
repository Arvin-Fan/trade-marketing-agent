# Demo output

The following output was produced by the bundled synthetic fixture on a local Windows run.

```text
trade-marketing-agent demo
{"sample_count": 2, "output": "reports\\example-product-audit.json"}

trade-marketing-agent seo --input examples/page.html --url https://example.com/product
{"findings": 6, "output": "reports\\seo-audit.json"}
```

The generated report is ignored by Git because it is a runtime artifact. The input files are synthetic and safe to use in a fresh checkout.
