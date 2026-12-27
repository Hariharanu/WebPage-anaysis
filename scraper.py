"""URL validation, bounded HTML fetching, and readable text extraction."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


REQUEST_TIMEOUT_SECONDS = 20
MAX_HTML_BYTES = 2_000_000
MAX_CONTEXT_CHARS = 18_000
USER_AGENT = "LocalWebAnalyzer/1.0 (website text analysis)"

NOISE_PATTERN = re.compile(
    r"cookie|consent|popup|modal|advert|social-share|share-buttons|breadcrumb|"
    r"newsletter|subscribe-form|promotion|promo-banner",
    re.IGNORECASE,
)


def validate_url(raw_url: str) -> str:
    """Return a normalized HTTP(S) URL or raise ValueError."""
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Enter a URL beginning with http:// or https://.")
    if not parsed.hostname:
        raise ValueError("That URL does not include a valid hostname.")
    if parsed.username or parsed.password:
        raise ValueError("URLs with embedded usernames or passwords are not supported.")
    return url


def fetch_html(url: str) -> tuple[str, str]:
    """Fetch a bounded HTML response and return (final_url, decoded_html)."""
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
    chunks: list[bytes] = []
    total = 0

    with requests.get(
        url,
        headers=headers,
        timeout=REQUEST_TIMEOUT_SECONDS,
        stream=True,
        allow_redirects=True,
    ) as response:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").lower()
        if content_type and "html" not in content_type:
            raise ValueError(f"The URL returned {content_type}, not an HTML page.")

        for chunk in response.iter_content(chunk_size=16_384):
            if not chunk:
                continue
            total += len(chunk)
            if total > MAX_HTML_BYTES:
                raise ValueError("The page is larger than the 2 MB download limit.")
            chunks.append(chunk)

        encoding = response.encoding or "utf-8"
        html = b"".join(chunks).decode(encoding, errors="replace")
        return response.url, html


def _node_label(node: Any) -> str:
    """Combine an element's id and class names for noise matching."""
    classes = node.get("class", [])
    if isinstance(classes, str):
        classes = [classes]
    return " ".join([node.get("id", ""), *classes])


def extract_page_text(html: str, max_chars: int = MAX_CONTEXT_CHARS) -> tuple[str, str]:
    """Extract a readable title and de-noised page text from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"

    description = ""
    description_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    if description_tag:
        description = str(description_tag.get("content", "")).strip()

    for node in soup(["script", "style", "noscript", "template", "svg", "canvas", "iframe"]):
        node.decompose()

    for node in soup.find_all(["nav", "footer", "aside", "form"]):
        node.decompose()

    for node in soup.find_all(True):
        if NOISE_PATTERN.search(_node_label(node)):
            node.decompose()

    content_root = soup.find("main") or soup.find("article") or soup.body or soup
    blocks: list[str] = []
    for node in content_root.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote"]):
        text = " ".join(node.stripped_strings)
        if text and (not blocks or text.casefold() != blocks[-1].casefold()):
            blocks.append(text)

    if not blocks:
        fallback = content_root.get_text("\n", strip=True)
        blocks = [line.strip() for line in fallback.splitlines() if line.strip()]

    seen: set[str] = set()
    unique_blocks = []
    for block in blocks:
        normalized = re.sub(r"\s+", " ", block).strip()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            unique_blocks.append(normalized)

    intro = [f"Page title: {title}"]
    if description:
        intro.append(f"Meta description: {description}")
    body = "\n".join([*intro, "", *unique_blocks]).strip()
    if len(body) > max_chars:
        marker = "\n[Page text trimmed to fit the analysis context.]"
        keep_chars = max(0, max_chars - len(marker))
        body = body[:keep_chars].rsplit(" ", 1)[0].rstrip() + marker
    if len(body) <= len("\n".join(intro)):
        raise ValueError("No readable page text was found. The site may require JavaScript to render.")
    return title, body
