"""Run the product audit against the bundled synthetic fixture."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trade_marketing_agent.analysis import audit_products

fixture = json.loads((ROOT / "examples" / "products.json").read_text(encoding="utf-8"))
result = audit_products(fixture)
output = ROOT / "reports" / "example-product-audit.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Audited {result['sample_count']} synthetic products")
print(f"Wrote {output}")
