"""Explicit GA4 live pilot or offline readiness check. Never launches consent."""
import argparse
import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path

from .ga4_analysis import detect_anomalies
from .ga4_auth import CredentialUnavailable, load_credentials
from .ga4_client import GA4Reader, GA4ReadError
from .ga4_plan import REPORTS
from .wordpress import atomic_json, now

LABELS = {"daily": "每日用户、会话、浏览与互动", "traffic_sources": "会话来源", "geography": "访客国家和地区",
          "pages": "热门页面", "event_inventory": "已有事件名称"}
PILOT_REPORTS = tuple(LABELS)
LABELS.update({"product_pages": "产品页面", "category_pages": "分类页面", "landing_pages": "入口与关键事件", "lead_events": "询盘事件", "meta_utm": "Facebook/Instagram UTM流量"})

def readiness():
    return {"checked_at": now(), "property_id": os.environ.get("GA4_PROPERTY_ID", "") or None,
            "credential_path_configured": any(bool(os.environ.get(k)) for k in ("GOOGLE_OAUTH_TOKEN_FILE", "GOOGLE_APPLICATION_CREDENTIALS")),
            "project_id_configured": bool(os.environ.get("GOOGLE_CLOUD_PROJECT")),
            "api_permission_verified": False, "note": "环境配置存在性不等于授权或API启用成功"}

def write_chinese_report(snapshots, errors, target):
    lines = ["# GA4只读数据测试报告", "", f"生成时间（UTC）：{now()}",
             "仅展示真实API响应；未读取或失败的指标保持未知，不写成0。", ""]
    for snapshot in snapshots:
        lines += [f"## {LABELS.get(snapshot['report'], snapshot['report'])}", "",
                  f"资源：{snapshot['property_id']}；日期：{snapshot['start']}至{snapshot['end']}；资源时区：{snapshot['property_timezone'] or '未返回'}。",
                  f"状态：{snapshot['status']}；读取{snapshot['rows_read']}/{snapshot['row_count']}行；分页完整：{snapshot['pagination_complete']}。",
                  "未完成分页、阈值、抽样和other行风险请同时查看JSON的pages元数据。", ""]
        if not snapshot["rows"]:
            lines += ["本请求暂无数据行；不据此判断未配置或从未发生事件。", ""]
            continue
        columns = snapshot["dimensions"] + snapshot["metrics"]
        lines += ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
        for row in snapshot["rows"]:
            values = [x.get("value", "missing") for x in row["dimensionValues"] + row["metricValues"]]
            lines.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in values) + " |")
        lines.append("")
    for name, reason in errors.items():
        lines += [f"## {LABELS.get(name, name)}：未获取", "", f"原因代码：{reason}；数值：未知。", ""]
    lines += ["## 数据质量与异常检查", ""]
    lines += [f"- {item['level']} / {item['report']}：{item['message']}" for item in detect_anomalies(snapshots)]
    lines += ["", "## 分析边界", "", "本报告不把keyEvents全部视作有效询盘，不推断产品到询盘漏斗。",
              "每日用户不能直接相加为整段去重用户；engagementRate为比例；userEngagementDuration单位为秒。",
              "当天数据可能尚在处理，只有授权后读取的真实返回值才属于已获取数据。未接入Meta广告成本或发布任何广告。", ""]
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_text("\n".join(lines), encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description="GA4只读小规模测试；默认仅检查本地配置")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--report", choices=list(REPORTS), default="daily")
    parser.add_argument("--pilot", action="store_true", help="5个小报表覆盖本轮测试目标")
    parser.add_argument("--prelaunch", action="store_true", help="覆盖10类小报表；不执行Meta API请求")
    parser.add_argument("--daily", action="store_true", help="读取指定日期（默认昨日）并生成去重日报")
    parser.add_argument("--date", help="--daily 的数据日期 YYYY-MM-DD")
    args = parser.parse_args()
    if not args.live:
        print(json.dumps(readiness(), ensure_ascii=False, indent=2))
        return 0
    if args.daily and not args.start:
        args.start = args.date or (datetime.now().date() - timedelta(days=1)).isoformat()
        args.end = args.start
    if not args.start or not args.end:
        parser.error("--live requires --start and --end")
    # Fail before any API request when credentials are unavailable.
    try:
        credentials = load_credentials()
    except CredentialUnavailable as error:
        print(json.dumps({"status": "not_configured", "reason": str(error), "real_data_read": False}, ensure_ascii=False))
        return 2
    from .ga4_client import CredentialTransport
    client = GA4Reader(live_enabled=True, transport=CredentialTransport(credentials))
    if args.daily:
        from .ga4_daily import run_daily, write_daily_report
        result = run_daily(client, args.start)
        atomic_json("data/ga4/request-events.json", client.events)
        write_daily_report(result)
        print(json.dumps({"date": result["date"], "reports_read": len(result["snapshots"]),
                          "skipped": result["skipped"], "errors": result["errors"],
                          "output": "reports/ga4-daily-report.md"}, ensure_ascii=False))
        return 1 if result["errors"] else 0
    log_dir = Path("logs"); log_dir.mkdir(exist_ok=True)
    logger = logging.getLogger("trade_marketing_agent.ga4")
    logger.setLevel(logging.INFO); logger.propagate = False
    handler = logging.FileHandler(log_dir / "ga4.log", encoding="utf-8")
    logger.addHandler(handler)
    requested = tuple(REPORTS) if args.prelaunch else (PILOT_REPORTS if args.pilot else (args.report,))
    snapshots, errors = [], {name: "not_attempted" for name in requested}
    try:
        for name in requested:
            try:
                snapshot = client.read(name, args.start, args.end, page_size=10, max_pages=1)
                atomic_json(Path("data/ga4") / f"{name}-{args.start}-{args.end}.json", snapshot)
                snapshots.append(snapshot)
                errors.pop(name, None)
            except (GA4ReadError, CredentialUnavailable) as error:
                errors[name] = getattr(error, "reason", "credential_unavailable")
                if getattr(error, "status", None) in (401, 403, 404) or isinstance(error, CredentialUnavailable):
                    break
        atomic_json("data/ga4/request-events.json", client.events)
        write_chinese_report(snapshots, errors, "reports/ga4-live-test-report.md")
        print(json.dumps({"successful_reports": len(snapshots), "errors": errors, "output": "reports/ga4-live-test-report.md"}, ensure_ascii=False))
        return 1 if errors else 0
    finally:
        logger.removeHandler(handler); handler.close()

if __name__ == "__main__":
    raise SystemExit(main())
