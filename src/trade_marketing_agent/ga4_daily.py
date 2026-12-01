"""Bounded, repeatable daily GA4 snapshot and report runner."""
import json
from datetime import date
from pathlib import Path

from .ga4_analysis import detect_anomalies
from .ga4_cli import LABELS
from .ga4_client import GA4ReadError
from .wordpress import atomic_json, now

REPORTS = ("daily", "traffic_sources", "geography", "pages", "product_pages",
           "landing_pages", "event_inventory", "lead_events", "meta_utm")

def _key(report, start, end):
    return f"{report}:{start}:{end}"

def load_manifest(path="data/ga4/daily-manifest.json"):
    p = Path(path)
    if not p.exists():
        return {"updated_at": None, "runs": [], "keys": []}
    try:
        value = json.loads(p.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {"updated_at": None, "runs": [], "keys": []}
    except (OSError, ValueError):
        return {"updated_at": None, "runs": [], "keys": []}

def run_daily(client, target_date, *, data_dir="data/ga4", manifest_path="data/ga4/daily-manifest.json"):
    if isinstance(target_date, str):
        target_date = date.fromisoformat(target_date)
    day = target_date.isoformat()
    manifest = load_manifest(manifest_path)
    keyset = set(manifest.get("keys", []))
    snapshots, errors, skipped = [], {}, []
    for report in REPORTS:
        key = _key(report, day, day)
        if key in keyset:
            skipped.append(report)
            continue
        try:
            snapshot = client.read(report, day, day, page_size=20, max_pages=5)
            atomic_json(Path(data_dir) / f"{report}-{day}-{day}.json", snapshot)
            snapshots.append(snapshot)
            keyset.add(key)
        except GA4ReadError as exc:
            errors[report] = getattr(exc, "reason", "ga4_read_failed")
    manifest["updated_at"] = now()
    manifest["keys"] = sorted(keyset)
    manifest.setdefault("runs", []).append({"run_at": manifest["updated_at"], "date": day,
                                             "reports_read": len(snapshots), "skipped": skipped,
                                             "errors": errors})
    atomic_json(manifest_path, manifest)
    return {"date": day, "snapshots": snapshots, "errors": errors, "skipped": skipped,
            "manifest": manifest}

def write_daily_report(result, target="reports/ga4-daily-report.md"):
    snapshots, errors = result["snapshots"], result["errors"]
    lines = ["# GA4 每日数据分析", "", f"报告生成时间（UTC）：{now()}",
             f"数据日期：{result['date']}", "仅使用 GA4 Data API 真实返回；缺失数据保持为暂无数据。", ""]
    for snap in snapshots:
        title = LABELS.get(snap["report"], snap["report"])
        lines += [f"## {title}", "", f"状态：{snap['status']}；读取 {snap['rows_read']}/{snap['row_count']} 行；分页完整：{snap['pagination_complete']}。", ""]
        cols = snap["dimensions"] + snap["metrics"]
        if not snap["rows"]:
            lines += ["暂无数据；不据此判断未配置。", ""]
            continue
        lines += ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
        for row in snap["rows"]:
            vals = [v.get("value", "missing") for v in row["dimensionValues"] + row["metricValues"]]
            lines.append("| " + " | ".join(str(v).replace("|", "/") for v in vals) + " |")
        lines.append("")
    lines += ["## 转化与归因结论", "", "- `form_start` 仅表示表单开始，不计为询盘。",
              "- generate_lead、form_submit、WhatsApp 点击、OEM 询价及联系表单成功事件仅在 API 返回时确认。",
              "- Facebook/Instagram 付费归因仅在 GA4 返回对应 UTM/source/medium 时确认；暂无数据不等于未配置。", ""]
    for name, reason in errors.items():
        lines += [f"- {LABELS.get(name, name)}：读取失败（{reason}），应在下一次运行重试。"]
    lines += ["", "## 异常提醒", ""]
    anomalies = detect_anomalies(snapshots)
    lines += [f"- {x['level']} / {x['report']}：{x['message']}" for x in anomalies] or ["- 本次未发现可由当前数据确认的异常。"]
    lines += ["", "## 下一步运营建议", "", "- 继续积累至少 7 天基线后再做趋势判断。",
              "- 在确认询盘事件已配置前，不把表单开始或页面浏览当作转化。",
              "- Facebook 付费流量应统一使用 UTM，并在 GA4 返回后单独评估。", ""]
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_text("\n".join(lines), encoding="utf-8")
