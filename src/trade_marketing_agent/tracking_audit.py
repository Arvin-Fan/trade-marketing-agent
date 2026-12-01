"""Offline inspection of saved public HTML; never executes JavaScript or sends events."""
import re
from collections import Counter
from html import unescape
from html.parser import HTMLParser

PATTERNS = {
    "ga4": r"(?<![A-Za-z0-9_-])G-[A-Z0-9]{4,20}(?![A-Za-z0-9_-])",
    "gtm": r"(?<![A-Za-z0-9_-])GTM-[A-Z0-9]{4,20}(?![A-Za-z0-9_-])",
    "google_tag": r"(?<![A-Za-z0-9_-])GT-[A-Z0-9]{4,20}(?![A-Za-z0-9_-])",
    "google_ads": r"(?<![A-Za-z0-9_-])AW-[0-9]+(?![A-Za-z0-9_-])",
    "universal_analytics": r"(?<![A-Za-z0-9_-])UA-[0-9]+-[0-9]+(?![A-Za-z0-9_-])",
    "floodlight": r"(?<![A-Za-z0-9_-])DC-[0-9]+(?![A-Za-z0-9_-])",
}

class TagParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts, self.hints, self.frames = [], [], []
        self.current = None
        self.comments = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "script":
            self.current = {"line": self.getpos()[0], "attrs": data, "parts": []}
        elif tag == "link" and any(x in (data.get("rel") or "").lower().split() for x in ("dns-prefetch", "preconnect")):
            self.hints.append({"line": self.getpos()[0], "rel": data.get("rel"), "href": data.get("href")})
        elif tag == "iframe":
            self.frames.append({"line": self.getpos()[0], "src": data.get("src")})

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.scripts.append(self.current)
            self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.current["parts"].append(data)

    def handle_comment(self, data):
        self.comments.append(data)


def ids(text):
    return {kind: sorted(set(re.findall(pattern, text))) for kind, pattern in PATTERNS.items()}


def inspect_html(html):
    parser = TagParser()
    parser.feed(html)
    scripts = []
    loaders = []
    config_ids = []
    for script in parser.scripts:
        attrs = script["attrs"]
        sources = [unescape(attrs[k]) for k in ("src", "data-src", "data-rocket-src") if attrs.get(k)]
        inline = "".join(script["parts"])
        combined = " ".join(sources) + " " + inline
        script_ids = ids(combined)
        evidence = {
            "line": script["line"], "id": attrs.get("id"), "type": attrs.get("type", "text/javascript"),
            "sources": sources, "tag_ids": script_ids,
            "delayed_or_inert": (attrs.get("type") in ("text/plain", "text/rocketscript")
                                  or any(k in attrs for k in ("data-src", "data-rocket-src", "data-cookiecategory"))),
            "signals": {word: bool(re.search(re.escape(word), combined, re.IGNORECASE)) for word in (
                "gtag", "dataLayer", "google-analytics.com", "googletagmanager.com",
                "analytics_storage", "ad_storage", "ad_user_data", "ad_personalization",
                "gbtCookieConsent", "WP_Statistics_Tracker_Object")},
        }
        scripts.append(evidence)
        # A domain-only DNS hint is never counted as a script loader.
        if re.search(r"googletagmanager\.com/(?:gtag/js|gtm\.js)|google-analytics\.com/(?:analytics\.js|ga\.js)", combined, re.IGNORECASE):
            loaders.append({"line": script["line"], "id": attrs.get("id"), "sources": sources,
                            "delayed_or_inert": evidence["delayed_or_inert"]})
        config_ids.extend(re.findall(r"gtag\s*\(\s*['\"]config['\"]\s*,\s*['\"]([^'\"]+)['\"]", inline))
    lower = html.lower()
    return {
        "literal_ids_anywhere": ids(html),
        "script_ids": {kind: sorted({value for s in scripts for value in s["tag_ids"][kind]}) for kind in PATTERNS},
        "comment_ids": ids(" ".join(parser.comments)),
        "google_loader_elements": loaders,
        "gtag_config_counts": dict(Counter(config_ids)),
        "google_resource_hints": [x for x in parser.hints if "google" in (x["href"] or "").lower()],
        "gtm_iframes": [x for x in parser.frames if "googletagmanager.com/ns.html" in (x["src"] or "")],
        "scripts": scripts,
        "other_analytics_markers": {
            "wp_statistics": "wp-statistics" in lower,
            "cloudflare_beacon": "static.cloudflareinsights.com/beacon.min.js" in lower,
            "woocommerce_order_attribution": "order-attribution" in lower,
            "sitekit_marker": "googlesitekit" in lower or "google-site-kit" in lower,
        },
        "cookie_consent_markers": {
            "theme_cookie_consent": "mz-cookie-consent-js" in lower,
            "gbt_cookie_consent": "gbtcookieconsent" in lower,
            "consent_mode_fields": sorted({name for name in ("analytics_storage", "ad_storage", "ad_user_data", "ad_personalization") if name in lower}),
        },
        "runtime_checked": False,
    }
