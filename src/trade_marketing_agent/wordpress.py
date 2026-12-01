"""Bounded, anonymous, GET-only WordPress access. No credential file loading."""
import hashlib
import json
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = os.environ.get("WORDPRESS_BASE_URL", "https://example.com").rstrip("/")
BASE_HOST = urlsplit(BASE).netloc
ALLOWED = {"/wp-json/", "/wp-json/wc/store/v1/products",
           "/wp-json/wc/store/v1/products/categories", "/wp-json/wp/v2/pages",
           "/wp-json/wp/v2/posts", "/wp-json/wp/v2/product_cat"}

def now():
    return datetime.now(UTC).isoformat()

def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)

class WordPressReadError(RuntimeError):
    def __init__(self, reason, status=None):
        self.reason, self.status = reason, status
        super().__init__(f"WordPress read failed: {reason}; HTTP {status}")

def retry_delay(value, attempt, status):
    if value.isdigit():
        delay = float(value)
    elif value:
        try:
            delay = max(0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            delay = 2 ** attempt
    else:
        delay = 2 ** attempt
    if delay > 30:
        raise WordPressReadError("retry_after_requires_later_resume", status)
    return max(delay, 2 ** attempt)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

@dataclass
class Response:
    status: int
    headers: dict
    body: bytes

def transport(url, timeout):
    request = Request(url, method="GET", headers={
        "Accept": "application/json", "User-Agent": "Trade-Marketing-Agent/0.1"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise WordPressReadError("response_too_large", response.status)
            return Response(response.status, dict(response.headers), body)
    except HTTPError as error:
        # Never propagate server bodies, URLs, or credentials into error messages.
        return Response(error.code, dict(error.headers), error.read(4_000_000))
    except (URLError, TimeoutError, OSError):
        raise WordPressReadError("network_or_timeout") from None

class PublicWordPressClient:
    def __init__(self, *, enabled=False, base_url=BASE, cache_dir=Path("data/wp-cache"),
                 request_fn=transport, sleep=time.sleep, interval=1.0, retries=2, cache_ttl=86400):
        if base_url.rstrip("/") != BASE or urlsplit(BASE).scheme != "https" or not BASE_HOST:
            raise ValueError("Only the configured HTTPS WordPress origin is allowed")
        if interval < 0 or not 0 <= retries <= 3:
            raise ValueError("Invalid rate or retry policy")
        self.enabled, self.cache_dir = enabled, Path(cache_dir)
        self.request_fn, self.sleep = request_fn, sleep
        self.interval, self.retries, self.cache_ttl = interval, retries, cache_ttl
        self.events = []
        self._last_request = None

    def get(self, path, params=None):
        if not self.enabled:
            raise WordPressReadError("explicit_read_authorization_required")
        if path not in ALLOWED:
            raise WordPressReadError("endpoint_not_allowlisted")
        params = dict(params or {})
        allowed_keys = {"page", "per_page", "search", "_fields", "orderby", "order"}
        if set(params) - allowed_keys:
            raise WordPressReadError("query_not_allowlisted")
        if path != "/wp-json/":
            size, page = params.get("per_page", 20), params.get("page", 1)
            if type(size) is not int or not 1 <= size <= 20 or type(page) is not int or page < 1:
                raise ValueError("Collection page size is 1..20; page is a positive integer")
            params.update(per_page=size, page=page)
        query = urlencode(sorted(params.items()))
        url = BASE + path + ("?" + query if query else "")
        key = hashlib.sha256(url.encode()).hexdigest()
        cache = self.cache_dir / (key + ".json")
        if cache.exists():
            stored = json.loads(cache.read_text(encoding="utf-8"))
            age = (datetime.now(UTC) - datetime.fromisoformat(stored["fetched_at"])).total_seconds()
            if 0 <= age <= self.cache_ttl:
                self.events.append({"path": path, "status": stored["status"], "cached": True})
                return stored
        for attempt in range(self.retries + 1):
            if self._last_request is not None:
                self.sleep(max(0, self.interval - (time.monotonic() - self._last_request)))
            self._last_request = time.monotonic()
            try:
                response = self.request_fn(url, 30)
            except WordPressReadError as error:
                self.events.append({"path": path, "status": error.status, "reason": error.reason, "attempt": attempt + 1})
                if error.reason != "network_or_timeout" or attempt == self.retries:
                    raise
                self.sleep(min(2 ** attempt, 8))
                continue
            headers = {k.lower(): v for k, v in response.headers.items()}
            self.events.append({"path": path, "status": response.status, "attempt": attempt + 1, "cached": False})
            if b"fatal error" in response.body.lower() or b"allowed memory size" in response.body.lower():
                raise WordPressReadError("server_fatal_error", response.status)
            if response.status in (401, 403, 404):
                raise WordPressReadError("permission_or_route_unavailable", response.status)
            if response.status == 429 or 500 <= response.status <= 599:
                if attempt < self.retries:
                    self.sleep(retry_delay(headers.get("retry-after", ""), attempt, response.status))
                    continue
                raise WordPressReadError("retry_exhausted", response.status)
            if response.status != 200:
                raise WordPressReadError("unexpected_status_redirects_not_followed", response.status)
            if "json" not in headers.get("content-type", "").lower():
                raise WordPressReadError("non_json_content_type", response.status)
            try:
                data = json.loads(response.body)
            except (ValueError, UnicodeError):
                raise WordPressReadError("invalid_json", response.status) from None
            if isinstance(data, dict) and "code" in data and "message" in data:
                raise WordPressReadError("api_error_payload", response.status)
            if path == "/wp-json/":
                if not isinstance(data, dict) or not isinstance(data.get("routes"), dict):
                    raise WordPressReadError("invalid_discovery_schema", response.status)
                routes = data.get("routes", {})
                data = {"namespaces": data.get("namespaces", []),
                        "authentication_schemes": list(data.get("authentication", {})),
                        "read_routes": [p for p in routes if "/wp-json" + p in ALLOWED]}
            elif not isinstance(data, list):
                raise WordPressReadError("collection_not_list", response.status)
            if isinstance(data, list) and len(data) > params.get("per_page", 20):
                raise WordPressReadError("server_exceeded_page_limit", response.status)
            if path == "/wp-json/wc/store/v1/products":
                ids = []
                for product in data:
                    if not isinstance(product, dict) or type(product.get("id")) is not int:
                        raise WordPressReadError("invalid_product_schema", response.status)
                    ids.append(product["id"])
                    for field in ("images", "categories", "attributes"):
                        if field in product and (not isinstance(product[field], list) or any(not isinstance(x, dict) for x in product[field])):
                            raise WordPressReadError("invalid_product_schema", response.status)
                    if "images" in product:
                        product["images"] = [{k: image.get(k) for k in ("id", "src", "name", "alt")} for image in product["images"]]
                if len(ids) != len(set(ids)):
                    raise WordPressReadError("duplicate_product_ids_in_page", response.status)
            result = {"source": url, "fetched_at": now(), "status": 200,
                      "pagination": {"page": params.get("page"), "per_page": params.get("per_page"),
                                     "total": headers.get("x-wp-total"), "total_pages": headers.get("x-wp-totalpages")},
                      "data": data}
            atomic_json(cache, result)
            return result
        raise WordPressReadError("retry_exhausted")

    def product_batch(self, snapshot_dir=Path("data/wordpress"), *, per_page=20, resume=False):
        """One bounded page per call. Resume requires the same scope and skips saved pages.

        No all-products iterator is provided. Caller must obtain authorization before another batch.
        """
        if type(per_page) is not int or not 1 <= per_page <= 20:
            raise ValueError("per_page must be 1..20")
        folder = Path(snapshot_dir)
        checkpoint = folder / "checkpoint.json"
        page = 1
        if checkpoint.exists():
            state = json.loads(checkpoint.read_text(encoding="utf-8"))
            if state["per_page"] != per_page or state["source"] != BASE:
                raise ValueError("Checkpoint scope differs")
            if not resume:
                return json.loads((folder / state["last_snapshot"]).read_text(encoding="utf-8"))
            if state["complete"]:
                raise WordPressReadError("no_more_pages")
            page = state["next_page"]
        snapshot = self.get("/wp-json/wc/store/v1/products", {
            "page": page, "per_page": per_page, "orderby": "id", "order": "asc",
            "_fields": "id,name,slug,permalink,type,description,short_description,prices,categories,attributes,images,is_purchasable,is_in_stock,add_to_cart"})
        filename = f"products-page-{page}.json"
        # Save snapshot BEFORE checkpoint: interruption replays cache and never skips a page.
        atomic_json(folder / filename, snapshot)
        total_pages = snapshot["pagination"]["total_pages"]
        complete = len(snapshot["data"]) < per_page or (total_pages is not None and page >= int(total_pages))
        atomic_json(checkpoint, {"source": BASE, "per_page": per_page, "next_page": page + 1,
                    "last_snapshot": filename, "complete": complete, "updated_at": now(),
                    "continuation_requires_user_approval": True})
        return snapshot


class PageSummary(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.text = []
        self.headings = []
        self.title = []
        self.current = None
        self.forms = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        if tag in ("h1", "h2", "title"):
            self.current = (tag, [])
        if tag == "form":
            self.forms += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip:
            self.skip -= 1
        if self.current and self.current[0] == tag:
            text = " ".join(" ".join(self.current[1]).split())
            (self.title if tag == "title" else self.headings).append(text)
            self.current = None

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
            if self.current:
                self.current[1].append(data)


def read_public_page(client, url):
    """Only OEM and product/category page HTML; store compact evidence, never media bytes."""
    if not client.enabled:
        raise WordPressReadError("explicit_read_authorization_required")
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != BASE_HOST or parts.query or parts.fragment:
        raise WordPressReadError("page_origin_or_query_rejected")
    if parts.path.rstrip("/") != "/oem" and not parts.path.startswith(("/product/", "/product-category/")):
        raise WordPressReadError("page_path_not_allowlisted")
    key = hashlib.sha256(url.encode()).hexdigest()
    cache = client.cache_dir / ("page-" + key + ".json")
    if cache.exists():
        stored = json.loads(cache.read_text(encoding="utf-8"))
        age = (datetime.now(UTC) - datetime.fromisoformat(stored["fetched_at"])).total_seconds()
        if 0 <= age <= client.cache_ttl:
            return stored
    # Public HTML uses the same rate limit and retry budget as REST.
    for attempt in range(client.retries + 1):
        if client._last_request is not None:
            client.sleep(max(0, client.interval - (time.monotonic() - client._last_request)))
        client._last_request = time.monotonic()
        try:
            response = client.request_fn(url, 30)
        except WordPressReadError as error:
            if error.reason != "network_or_timeout" or attempt == client.retries:
                raise
            client.sleep(2 ** attempt)
            continue
        client.events.append({"path": parts.path, "status": response.status, "attempt": attempt + 1})
        headers = {k.lower(): v for k, v in response.headers.items()}
        if b"fatal error" in response.body.lower() or b"allowed memory size" in response.body.lower():
            raise WordPressReadError("server_fatal_error", response.status)
        if (response.status == 429 or 500 <= response.status <= 599) and attempt < client.retries:
            client.sleep(retry_delay(headers.get("retry-after", ""), attempt, response.status))
            continue
        if response.status != 200:
            raise WordPressReadError("public_page_unavailable", response.status)
        if b"fatal error" in response.body.lower():
            raise WordPressReadError("server_fatal_error", response.status)
        if "html" not in headers.get("content-type", "").lower():
            raise WordPressReadError("non_html_content_type", response.status)
        parser = PageSummary()
        parser.feed(response.body.decode("utf-8", errors="replace"))
        text = " ".join(" ".join(parser.text).split())
        result = {"source": url, "fetched_at": now(), "status": 200,
                  "title": parser.title, "headings": parser.headings,
                  "text_characters": len(text), "forms_count": parser.forms,
                  "signals": {word: word in text.lower() for word in
                              ("oem", "custom", "quotation", "contact", "add to cart")},
                  "rendering": "static_html_only; no browser or form submission"}
        atomic_json(cache, result)
        return result
    raise WordPressReadError("retry_exhausted")
