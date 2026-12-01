"""Read-only Meta Marketing API client. No write endpoints are implemented."""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import requests


class MetaConfigurationError(RuntimeError): pass
class MetaAPIError(RuntimeError): pass

@dataclass
class MetaReader:
    access_token: str | None = None
    account_id: str | None = None
    api_version: str | None = None
    timeout: float = 20
    max_retries: int = 3
    session: requests.Session | None = None

    def __post_init__(self):
        self.access_token = self.access_token or os.getenv("META_ACCESS_TOKEN")
        self.account_id = self.account_id or os.getenv("META_AD_ACCOUNT_ID")
        self.api_version = self.api_version or os.getenv("META_API_VERSION") or "v20.0"
        self.session = self.session or requests.Session()
        self.events: list[dict[str, Any]] = []

    def validate(self):
        if not self.access_token: raise MetaConfigurationError("META_ACCESS_TOKEN is not configured")
        if not self.account_id or not re.fullmatch(r"act_\d+", self.account_id):
            raise MetaConfigurationError("META_AD_ACCOUNT_ID must look like act_<digits>")

    def _get(self, path: str, params: dict[str, Any] | None = None):
        self.validate()
        if not path.startswith("/") or any(x in path.lower() for x in ("/insights/", "/adsets/")):
            raise MetaAPIError("endpoint is outside the read-only allowlist")
        url = f"https://graph.facebook.com/{self.api_version}{path}"
        q = dict(params or {})
        # Keep the token out of URLs, proxy logs, browser history, and request
        # event representations. Meta accepts the OAuth token in this header.
        headers = {"Authorization": f"Bearer {self.access_token}"}
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.get(url, params=q, headers=headers, timeout=self.timeout)
                self.events.append({"at": datetime.now(UTC).isoformat(), "method":"GET", "path":path, "status":resp.status_code, "attempt":attempt+1})
                if resp.status_code == 200: return resp.json()
                if resp.status_code in (401,403,404): raise MetaAPIError(f"Meta API {resp.status_code}; check token and ad-account permission")
                if (resp.status_code == 429 or resp.status_code >= 500) and attempt < self.max_retries:
                    time.sleep(2 ** attempt); continue
                raise MetaAPIError(f"Meta API request failed with HTTP {resp.status_code}")
            except requests.RequestException as exc:
                if attempt < self.max_retries: time.sleep(2 ** attempt); continue
                raise MetaAPIError(f"Meta API network failure: {type(exc).__name__}") from exc
        raise MetaAPIError("Meta API request failed")

    def _paged(self, path, params):
        rows=[]; cursor=None; pages=0
        while pages < 20:
            p=dict(params); p["limit"] = min(int(p.get("limit",20)), 20)
            if cursor: p["after"] = cursor
            data=self._get(path,p); rows.extend(data.get("data",[])); pages += 1
            cursor=((data.get("paging") or {}).get("cursors") or {}).get("after")
            if not cursor or not data.get("paging",{}).get("next"): break
        return {"data":rows,"pages":pages,"complete":not bool(cursor)}

    def account(self): return self._get(f"/{self.account_id}", {"fields":"id,name,account_status,currency,timezone_name"})
    def campaigns(self): return self._paged(f"/{self.account_id}/campaigns", {"fields":"id,name,status,objective,daily_budget,lifetime_budget,start_time,stop_time","limit":20})
    def ads(self): return self._paged(f"/{self.account_id}/ads", {"fields":"id,name,status,creative{id,name}","limit":20})
    def insights(self, start: str, end: str):
        return self._paged(f"/{self.account_id}/insights", {"fields":"campaign_name,campaign_id,adset_name,adset_id,ad_name,ad_id,impressions,reach,clicks,spend,ctr,cpc,cpm,actions,date_start,date_stop","time_range":f'{{"since":"{start}","until":"{end}"}}',"time_increment":1,"limit":20})
