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
