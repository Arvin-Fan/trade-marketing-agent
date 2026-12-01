"""Generate a local, read-only dashboard from persisted snapshots."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from html import escape
from pathlib import Path


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None

def build_dashboard(data_dir="data/ga4", output="reports/dashboard.html"):
    root, target = Path(data_dir), Path(output)
    manifest = _load(root / "daily-manifest.json") or {}
    daily = sorted(root.glob("daily-*.json"), key=lambda p: p.name)
    latest = _load(daily[-1]) if daily else None
    meta = "configured" if False else "not_connected"
    rows = (latest or {}).get("rows", [])
    cards = [
        ("GA4", "observed" if latest else "not_connected"),
        ("Meta", meta),
        ("GA4 snapshots", str(len(daily))),
        ("Manifest entries", str(len(manifest.get("completed", manifest) if isinstance(manifest, dict) else manifest))),
    ]
    card_html = "".join(f'<section><h2>{escape(k)}</h2><p>{escape(v)}</p></section>' for k, v in cards)
    body = "<p>No persisted GA4 daily snapshot is available.</p>" if not rows else "<pre>" + escape(json.dumps(rows[:20], ensure_ascii=False, indent=2)) + "</pre>"
    html = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Trade Marketing Dashboard</title>
<style>body{{font:16px system-ui;margin:2rem;background:#f6f7f9;color:#17202a}}main{{max-width:1100px;margin:auto}}.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem}}section{{background:white;padding:1rem;border-radius:10px;box-shadow:0 1px 5px #ccd}}pre{{background:#111;color:#d7f9d7;padding:1rem;overflow:auto}}small{{color:#667}}</style>
<main><h1>Trade Marketing Dashboard</h1><small>本地只读快照 Dashboard · 生成时间 {datetime.now(UTC).isoformat()}</small><div class="cards">{card_html}</div><h2>最新 GA4 日快照</h2>{body}<h2>数据边界</h2><p>缺失凭据、未查询或分页不完整的数据保持未知；本页面不连接账户、不创建资产、不执行广告操作。</p></main></html>'''
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    return target

if __name__ == "__main__":
    print(build_dashboard())
