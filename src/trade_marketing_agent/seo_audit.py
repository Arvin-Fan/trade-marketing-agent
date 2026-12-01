"""Deterministic on-page SEO and citation-readiness checks for local HTML."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    evidence: str
    recommendation: str


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title: list[str] = []
        self.meta_description: str | None = None
        self.headings: list[tuple[str, str]] = []
        self.images: list[dict[str, str]] = []
        self.links: list[str] = []
        self.canonical: str | None = None
        self.json_ld: list[dict[str, Any]] = []
        self._current: tuple[str, list[str]] | None = None
        self._script_type: str | None = None
        self._script_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "title" or tag in {"h1", "h2", "h3"}:
            self._current = (tag, [])
        elif tag == "meta" and values.get("name", "").lower() == "description":
            self.meta_description = values.get("content", "").strip() or None
        elif tag == "img":
            self.images.append({"src": values.get("src", ""), "alt": values.get("alt", "")})
        elif tag == "a" and values.get("href"):
            self.links.append(values["href"])
        elif tag == "link" and values.get("rel", "").lower() == "canonical":
            self.canonical = values.get("href", "").strip() or None
        elif tag == "script" and values.get("type", "").lower() == "application/ld+json":
            self._script_type = "application/ld+json"
            self._script_parts = []

    def handle_endtag(self, tag: str) -> None:
        if self._current and self._current[0] == tag:
            value = " ".join("".join(self._current[1]).split())
            if tag == "title":
                self.title.append(value)
            else:
                self.headings.append((tag, value))
            self._current = None
        if tag == "script" and self._script_type:
            try:
                payload = json.loads("".join(self._script_parts))
                if isinstance(payload, dict):
                    self.json_ld.append(payload)
                elif isinstance(payload, list):
                    self.json_ld.extend(item for item in payload if isinstance(item, dict))
            except (json.JSONDecodeError, TypeError):
                pass
            self._script_type = None
            self._script_parts = []

    def handle_data(self, data: str) -> None:
        if self._current:
            self._current[1].append(data)
        if self._script_type:
            self._script_parts.append(data)


def _finding(rule_id: str, severity: str, message: str, evidence: str, recommendation: str) -> Finding:
    return Finding(rule_id, severity, message, evidence, recommendation)


def audit_html(html: str, *, page_url: str | None = None) -> dict[str, Any]:
    """Audit HTML without network access or claims about rankings."""
    parser = _PageParser()
    parser.feed(html or "")
    findings: list[Finding] = []
    title = parser.title[0] if parser.title else ""
    if not title:
        findings.append(_finding("seo.title.missing", "high", "The page has no title element.", "title_count=0", "Add a unique, accurate title describing the page."))
    elif not 20 <= len(title) <= 65:
        findings.append(_finding("seo.title.length", "medium", "The title length is outside the review range.", f"length={len(title)}", "Rewrite the title to be concise and specific. The range is a review heuristic, not a ranking guarantee."))
    if not parser.meta_description:
        findings.append(_finding("seo.meta_description.missing", "medium", "The page has no meta description.", "meta_description=missing", "Add a truthful summary of the page and its intended audience."))
    elif not 70 <= len(parser.meta_description) <= 170:
        findings.append(_finding("seo.meta_description.length", "low", "The meta description length is outside the review range.", f"length={len(parser.meta_description)}", "Edit the summary for clarity and avoid promises unsupported by the page."))
    h1_count = sum(1 for tag, _ in parser.headings if tag == "h1")
    if h1_count != 1:
        findings.append(_finding("seo.h1.count", "medium", "The page should have one clear H1 for review.", f"h1_count={h1_count}", "Use one descriptive H1 that matches the page purpose."))
    missing_alt = sum(1 for image in parser.images if not image["alt"].strip())
    if missing_alt:
        findings.append(_finding("seo.images.alt_missing", "medium", "Some images have no ALT text.", f"missing_alt={missing_alt}; images={len(parser.images)}", "Add concise, factual ALT text. Mark decorative images appropriately."))
    if page_url and not parser.canonical:
        findings.append(_finding("seo.canonical.missing", "low", "No canonical link was found.", "canonical=missing", "Add a canonical URL when the page can have duplicate or parameterized URLs."))
    if page_url:
        host = urlsplit(page_url).netloc
        internal_links = sum(1 for link in parser.links if urlsplit(link).netloc in ("", host))
        if internal_links == 0:
            findings.append(_finding("seo.internal_links.none", "low", "No internal links were found.", "internal_links=0", "Add relevant internal links that help users reach related products or guidance."))
    schema_types = sorted({str(item.get("@type")) for item in parser.json_ld if item.get("@type")})
    if not schema_types:
        findings.append(_finding("seo.schema.missing", "low", "No readable JSON-LD schema was found.", "json_ld_types=[]", "Add schema only when it accurately describes visible page content."))
    text = " ".join(value for _, value in parser.headings)
    question_headings = sum(1 for _, value in parser.headings if "?" in value or value.lower().startswith(("what ", "how ", "why ")))
    if len(text) < 120:
        findings.append(_finding("geo.citability.thin", "medium", "The heading content is too thin to assess as a citable answer.", f"heading_characters={len(text)}", "Add concise factual sections with clear headings and evidence-backed answers."))
    if question_headings == 0:
        findings.append(_finding("geo.faq.questions_missing", "low", "No question-style heading was found.", "question_headings=0", "Add FAQ content only for genuine user questions supported by the page."))
    return {
        "page_url": page_url,
        "title": title,
        "meta_description": parser.meta_description,
        "headings": [{"tag": tag, "text": value} for tag, value in parser.headings],
        "image_count": len(parser.images),
        "missing_alt_count": missing_alt,
        "internal_link_count": sum(1 for link in parser.links if not page_url or urlsplit(link).netloc in ("", urlsplit(page_url).netloc)),
        "schema_types": schema_types,
        "question_heading_count": question_headings,
        "findings": [asdict(item) for item in findings],
        "disclaimer": "These are deterministic review heuristics. They do not guarantee indexing, rankings or AI citations.",
    }
