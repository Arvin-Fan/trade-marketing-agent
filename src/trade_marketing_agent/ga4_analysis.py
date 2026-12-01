"""Evidence-led GA4 quality checks; no invented baseline or conversion estimates."""
from decimal import Decimal, InvalidOperation


def detect_anomalies(snapshots):
    findings = []
    for report in snapshots:
        name = report["report"]
        if not report.get("pagination_complete"):
            findings.append({"report": name, "level": "warning", "code": "partial_rows", "message": "分页未完成，排名或事件清单不完整"})
        if report.get("status") == "partial":
            findings.append({"report": name, "level": "warning", "code": "partial_metadata", "message": "存在分页、阈值、抽样或other行限制，请查看元数据"})
        if report.get("status") == "no_data":
            findings.append({"report": name, "level": "info", "code": "no_rows", "message": "本次成功查询无数据行；不代表事件未配置"})
        if not report.get("property_timezone"):
            findings.append({"report": name, "level": "warning", "code": "timezone_unverified", "message": "响应未返回资源时区，业务日口径未确认"})
        metrics = report.get("metrics", [])
        for row in report.get("rows", []):
            for key, item in zip(metrics, row.get("metricValues", [])):
                try:
                    number = Decimal(item["value"])
                    valid = number.is_finite() and number >= 0 and (key != "engagementRate" or number <= 1)
                except (InvalidOperation, KeyError, TypeError):
                    valid = False
                if not valid:
                    findings.append({"report": name, "level": "warning", "code": "metric_invalid", "message": f"指标{key}格式或范围异常，不能直接用于决策"})
        if name == "event_inventory" and report.get("pagination_complete"):
            index = report["dimensions"].index("eventName")
            observed = {row["dimensionValues"][index]["value"] for row in report.get("rows", [])}
            for event in ("page_view", "session_start", "generate_lead"):
                if event not in observed:
                    findings.append({"report": name, "level": "info", "code": "event_not_observed", "event": event,
                                     "message": f"窗口内未观察到{event}，需结合采集时长和触发情况核实，不能认定未配置"})
    findings.append({"report": "baseline", "level": "info", "code": "baseline_not_verified", "message": "未提供经验证的历史基线，不进行涨跌归因、异常阈值判断或投流效果预测"})
    return findings
