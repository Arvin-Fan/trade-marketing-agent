"""GA4 Data API REST reader, restricted to one property and report methods."""
import logging
import time
from copy import deepcopy

from .ga4_plan import PROPERTY_ID, build_report_plan
from .wordpress import now, retry_delay


class GA4ReadError(RuntimeError):
    def __init__(self, reason, status=None):
        self.reason, self.status = reason, status
        super().__init__(f"GA4 read failed: {reason}; HTTP {status}")

class CredentialTransport:
    def __init__(self, credentials):
        import requests
        self.credentials = credentials
        self.session = requests.Session()

    def __call__(self, method, url, body):
        import requests
        from google.auth.transport.requests import Request
        headers = {"Accept": "application/json"}
        try:
            self.credentials.before_request(Request(), method, url, headers)
        except Exception:  # noqa: BLE001 - do not expose credential refresh details
            raise GA4ReadError("authorization_refresh_failed") from None
        try:
            response = self.session.request(method, url, json=body, headers=headers,
                                           timeout=30, allow_redirects=False)
            # Never emit error bodies or credential-bearing request headers.
            data = response.json() if response.status_code == 200 else {}
            return response.status_code, dict(response.headers), data
        except requests.RequestException:
            raise GA4ReadError("network_or_timeout") from None
        except ValueError:
            raise GA4ReadError("invalid_json_response") from None

class GA4Reader:
    def __init__(self, *, live_enabled=False, transport=None, sleep=time.sleep, interval=1, retries=2):
        if interval < 0 or type(retries) is not int or not 0 <= retries <= 3:
            raise ValueError("Invalid rate or retry policy")
        self.live_enabled, self.transport = live_enabled, transport
        self.sleep, self.interval, self.retries = sleep, interval, retries
        self.last_request = None
        self.events = []
        self.metadata = None

    def _request(self, operation, body=None):
        if not self.live_enabled:
            raise GA4ReadError("explicit_live_opt_in_required")
        allowed = {"getMetadata": ("GET", f"/{PROPERTY_ID}/metadata"),
                   "checkCompatibility": ("POST", f"/{PROPERTY_ID}:checkCompatibility"),
                   "runReport": ("POST", f"/{PROPERTY_ID}:runReport")}
        if operation not in allowed:
            raise GA4ReadError("operation_not_allowlisted")
        if self.transport is None:
            from .ga4_auth import load_credentials
            self.transport = CredentialTransport(load_credentials())
        method, suffix = allowed[operation]
        url = "https://analyticsdata.googleapis.com/v1beta/properties" + suffix
        for attempt in range(self.retries + 1):
            if self.last_request is not None:
                self.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            try:
                status, headers, data = self.transport(method, url, body)
            except GA4ReadError as error:
                self.events.append({"operation": operation, "status": error.status, "reason": error.reason})
                if error.reason != "network_or_timeout" or attempt == self.retries:
                    raise
                self.sleep(2 ** attempt)
                continue
            self.events.append({"operation": operation, "status": status, "attempt": attempt + 1})
            logging.getLogger("trade_marketing_agent.ga4").info("operation=%s status=%s attempt=%s", operation, status, attempt + 1)
            if status in (401, 403, 404):
                raise GA4ReadError("permission_or_api_unavailable", status)
            if status == 429 or 500 <= status <= 599:
                if attempt == self.retries:
                    raise GA4ReadError("retry_exhausted", status)
                try:
                    self.sleep(retry_delay({k.lower(): v for k,v in headers.items()}.get("retry-after", ""), attempt, status))
                except RuntimeError:
                    raise GA4ReadError("retry_after_requires_later_resume", status) from None
                continue
            if status != 200:
                raise GA4ReadError("unexpected_status_no_redirects_followed", status)
            if not isinstance(data, dict) or "error" in data:
                raise GA4ReadError("api_error_or_invalid_payload", status)
            return data
        raise GA4ReadError("retry_exhausted")

    def _validate(self, body):
        if self.metadata is None:
            self.metadata = self._request("getMetadata")
        names = {kind: {x.get("apiName") for x in self.metadata.get(kind, [])} for kind in ("dimensions", "metrics")}
        dimensions = {x["name"] for x in body["dimensions"]}
        metrics = {x["name"] for x in body["metrics"]}
        if not dimensions <= names["dimensions"] or not metrics <= names["metrics"] or "hostName" not in names["dimensions"]:
            raise GA4ReadError("metadata_fields_missing")
        request = {key: body[key] for key in ("dimensions", "metrics", "dimensionFilter")}
        compatible = self._request("checkCompatibility", request)
        for field, group, expected in (("dimensionMetadata", "dimensionCompatibilities", dimensions),
                                       ("metricMetadata", "metricCompatibilities", metrics)):
            found = {row.get(field, {}).get("apiName"): row.get("compatibility") for row in compatible.get(group, [])}
            if any(found.get(name) != "COMPATIBLE" for name in expected):
                raise GA4ReadError("fields_incompatible_or_unverified")

    def read(self, name, start, end, *, page_size=10, max_pages=1):
        if type(max_pages) is not int or not 1 <= max_pages <= 5:
            raise ValueError("Bound max_pages to 1..5")
        plan = build_report_plan(name, start, end, limit=page_size)
        body = deepcopy(plan["body"])
        self._validate(body)
        pages, rows, expected_total, signature = [], [], None, None
        for page in range(max_pages):
            body["offset"] = str(len(rows))
            value = self._request("runReport", body)
            total, batch = value.get("rowCount", 0), value.get("rows", [])
            if type(total) is not int or total < 0 or not isinstance(batch, list) or len(batch) > page_size:
                raise GA4ReadError("invalid_pagination_response")
            expected_dims = [x["name"] for x in body["dimensions"]]
            expected_metrics = [x["name"] for x in body["metrics"]]
            if [x.get("name") for x in value.get("dimensionHeaders", [])] != expected_dims or [x.get("name") for x in value.get("metricHeaders", [])] != expected_metrics:
                raise GA4ReadError("response_header_mismatch")
            for row in batch:
                if len(row.get("dimensionValues", [])) != len(expected_dims) or len(row.get("metricValues", [])) != len(expected_metrics):
                    raise GA4ReadError("row_shape_mismatch")
            if len(rows) + len(batch) > total:
                raise GA4ReadError("row_count_inconsistent")
            current_signature = value.get("metadata", {}).get("timeZone")
            if expected_total is not None and (expected_total != total or signature != current_signature):
                raise GA4ReadError("report_changed_during_pagination")
            expected_total, signature = total, current_signature
            pages.append({"offset": int(body["offset"]), "row_count": total,
                          "metadata": value.get("metadata", {}), "propertyQuota": value.get("propertyQuota", {})})
            rows.extend(batch)
            if len(rows) >= total or not batch:
                break
        partial = len(rows) < expected_total or any(p["metadata"].get("subjectToThresholding") or p["metadata"].get("dataLossFromOtherRow") or p["metadata"].get("samplingMetadatas") for p in pages)
        return {"source": "ga4_data_api", "property_id": PROPERTY_ID, "fetched_at": now(),
                "report": name, "start": start, "end": end,
                "status": "partial" if partial else ("observed" if rows else "no_data"),
                "row_count": expected_total, "rows_read": len(rows), "pagination_complete": len(rows) == expected_total,
                "dimensions": expected_dims, "metrics": expected_metrics,
                "property_timezone": signature, "pages": pages, "rows": rows,
                "next_offset": len(rows) if len(rows) < expected_total else None}
