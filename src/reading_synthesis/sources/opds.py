"""本地自有电子书库扫描与开放出版物分发协议（OPDS）检索（Calibre-Web / Kavita / Komga）。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin
from xml.etree import ElementTree as ET

import httpx

from .title_normalizer import clean_book_title

SUPPORTED_EXTS = {".epub", ".pdf", ".azw3"}
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def _normalize_match_text(text: str) -> str:
    return re.sub(r"[\s_\-:：·,，。()（）\[\]【】《》]+", "", (text or "").lower())


def scan_local_library(
    directories: list[str],
    *,
    title: str = "",
    author: str = "",
    isbn13: str = "",
    isbn10: str = "",
    limit: int = 6,
) -> list[dict[str, Any]]:
    """在用户指定的本机电子书目录中按 ISBN 或书名自动匹配自有文件（只读扫描）。"""
    clean_title = _normalize_match_text(clean_book_title(title, author=author) or title)
    clean_author = _normalize_match_text(author)
    if not (clean_title or isbn13 or isbn10):
        return []

    matches: list[dict[str, Any]] = []
    for raw_dir in directories:
        base = Path(raw_dir).expanduser()
        if not base.is_dir():
            continue
        for file_path in base.rglob("*"):
            if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTS:
                continue
            rel_norm = _normalize_match_text(str(file_path.relative_to(base)))
            score = 0.0
            reason = ""
            if isbn13 and isbn13 in rel_norm:
                score = 1.0
                reason = "文件名包含精确 ISBN-13"
            elif isbn10 and isbn10.lower() in rel_norm:
                score = 0.96
                reason = "文件名包含精确 ISBN-10"
            elif clean_title and len(clean_title) >= 2 and clean_title in rel_norm:
                score = 0.88 if (clean_author and clean_author in rel_norm) else 0.78
                reason = "匹配主书名与作者" if score >= 0.85 else "匹配主书名"
            if score > 0:
                matches.append(
                    {
                        "source": "local_library",
                        "source_label": "本机电子书库",
                        "title": file_path.stem,
                        "path": str(file_path.resolve()),
                        "format": file_path.suffix.lower().lstrip("."),
                        "size_bytes": file_path.stat().st_size,
                        "score": score,
                        "reason": reason,
                    }
                )
    matches.sort(key=lambda item: (-item["score"], item["format"] != "epub", item["title"]))
    return matches[:limit]


def query_opds_catalogs(
    catalogs: list[dict[str, Any]],
    *,
    title: str = "",
    isbn13: str = "",
    limit_per_catalog: int = 5,
    timeout: float = 10.0,
) -> list[dict[str, Any]]:
    """查询用户配置的私有 OPDS 电子书目录（如自建 Calibre-Web / Kavita / Komga）。"""
    query = isbn13.strip() or clean_book_title(title) or title.strip()
    if not query:
        return []

    results: list[dict[str, Any]] = []
    for catalog in catalogs:
        if not isinstance(catalog, dict) or not catalog.get("enabled", True):
            continue
        base_url = str(catalog.get("url") or "").strip()
        name = str(catalog.get("name") or "私有 OPDS 书库").strip()
        if not base_url.startswith(("http://", "https://")):
            continue

        if "{query}" in base_url:
            search_url = base_url.replace("{query}", quote(query))
        else:
            sep = "&" if "?" in base_url else "?"
            search_url = f"{base_url}{sep}query={quote(query)}"

        auth = None
        if catalog.get("username"):
            auth = (str(catalog["username"]), str(catalog.get("password") or ""))

        try:
            with httpx.Client(timeout=timeout, auth=auth, follow_redirects=True) as client:
                resp = client.get(search_url)
                resp.raise_for_status()
                root = ET.fromstring(resp.text)
        except Exception:
            continue

        for entry in root.findall("atom:entry", ATOM_NS)[:limit_per_catalog]:
            entry_title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
            entry_author = (entry.findtext("atom:author/atom:name", default="", namespaces=ATOM_NS) or "").strip()
            download_url = ""
            page_url = ""
            fmt = ""
            for link in entry.findall("atom:link", ATOM_NS):
                href = urljoin(search_url, link.attrib.get("href", ""))
                ltype = (link.attrib.get("type") or "").lower()
                rel = (link.attrib.get("rel") or "").lower()
                if "acquisition" in rel or "epub" in ltype or "pdf" in ltype:
                    if not download_url or "epub" in ltype:
                        download_url = href
                        fmt = "epub" if "epub" in ltype else ("pdf" if "pdf" in ltype else "ebook")
                elif not page_url and "html" in ltype:
                    page_url = href
            if entry_title:
                results.append(
                    {
                        "source": "opds",
                        "source_label": name,
                        "title": entry_title,
                        "author": entry_author,
                        "page_url": page_url or search_url,
                        "download_url": download_url,
                        "format": fmt or "ebook",
                    }
                )
    return results
