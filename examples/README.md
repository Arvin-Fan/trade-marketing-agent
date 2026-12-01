# Examples

这些文件使用合成数据，不代表任何真实企业、网站或广告账户。

运行产品内容审查示例：

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python examples/run_product_audit.py
```

输出文件会写入 `reports/example-product-audit.json`。`reports/` 已被 `.gitignore` 忽略。

运行 HTML SEO/GEO 审查：

```powershell
trade-marketing-agent seo --input examples/page.html --url https://example.com/example
```

批量 CSV 审查和规则覆盖：

```bash
trade-marketing-agent audit --input examples/products.csv --rules examples/rules.json --output reports/batch-audit.json
```

CSV 支持 `categories_json`、`attributes_json`、`images_json` 和 `prices_json` 等 JSON 列。技术参数会作为受保护的输入证据写入报告，审查过程不会改写原始数据。
