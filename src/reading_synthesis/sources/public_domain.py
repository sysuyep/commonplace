"""公版书官方开放接口定位器：维基文库（中文典籍）、古登堡计划（Gutendex）、Standard Ebooks（OPDS）。"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote
from xml.etree import ElementTree as ET

import httpx

from .title_normalizer import clean_book_title

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
USER_AGENT = "ReadingSynthesis/2.0 (Open Source Personal Reading Workbench)"


def search_wikisource_zh(title: str, *, limit: int = 4, timeout: float = 10.0) -> list[dict[str, Any]]:
    """通过维基文库中文版官方 MediaWiki API 检索公版中文典籍。"""
    query = clean_book_title(title) or title.strip()
    if not query:
        return []
    url = "https://zh.wikisource.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "format": "json",
        "utf8": 1,
    }
    try:
        with httpx.Client(timeout=timeout, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return []

    results: list[dict[str, Any]] = []
    for item in data.get("query", {}).get("search", []) or []:
        page_title = str(item.get("title") or "").strip()
        if not page_title:
            continue
        snippet = re.sub(r"<[^>]+>", "", str(item.get("snippet") or "")).strip()
        results.append(
            {
                "source": "wikisource_zh",
                "source_label": "维基文库（中文公版）",
                "title": page_title,
                "author": "",
                "page_url": f"https://zh.wikisource.org/wiki/{quote(page_title)}",
                "download_url": f"https://zh.wikisource.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={quote(page_title)}&format=json",
                "format": "text_api",
                "snippet": snippet,
                "license": "Public Domain / CC BY-SA",
            }
        )
    return results


def search_gutendex(title: str, author: str = "", *, limit: int = 4, timeout: float = 12.0) -> list[dict[str, Any]]:
    """通过古登堡计划官方开放接口（Gutendex）检索公版图书与无加密 EPUB 地址。"""
    query = " ".join(part for part in (clean_book_title(title, author=author), author.strip()) if part).strip()
    if not query:
        return []
    try:
        with httpx.Client(timeout=timeout, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get("https://gutendex.com/books", params={"search": query})
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return []

    results: list[dict[str, Any]] = []
    for item in (data.get("results") or [])[:limit]:
        formats = item.get("formats") or {}
        epub_url = (
            formats.get("application/epub+zip")
            or formats.get("application/epub+zip; charset=utf-8")
            or formats.get("text/plain; charset=utf-8")
            or ""
        )
        authors = ", ".join(str(a.get("name") or "") for a in (item.get("authors") or []) if a.get("name"))
        book_num = item.get("id")
        results.append(
            {
                "source": "gutenberg",
                "source_label": "古登堡计划（公版书）",
                "title": str(item.get("title") or ""),
                "author": authors,
                "page_url": f"https://www.gutenberg.org/ebooks/{book_num}" if book_num else "",
                "download_url": epub_url,
                "format": "epub" if "epub" in epub_url else "txt",
                "snippet": f"语言：{', '.join(item.get('languages') or [])} · 下载次数：{item.get('download_count', 0)}",
                "license": "Public Domain",
            }
        )
    return results


def search_standard_ebooks_opds(title: str, *, limit: int = 3, timeout: float = 10.0) -> list[dict[str, Any]]:
    """查询 Standard Ebooks 开放出版物分发协议（OPDS）精排公版目录。"""
    query = clean_book_title(title) or title.strip()
    if not query:
        return []
    # Standard Ebooks 为英文精排公版库，含纯中文标题时跳过无效请求
    if re.search(r"[\u4e00-\u9fff]", query):
        return []
    url = f"https://standardebooks.org/opds/all?query={quote(query)}"
    try:
        with httpx.Client(timeout=timeout, headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return []
            root = ET.fromstring(resp.text)
    except Exception:
        return []

    results: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ATOM_NS)[:limit]:
        entry_title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
        entry_author = (entry.findtext("atom:author/atom:name", default="", namespaces=ATOM_NS) or "").strip()
        page_url = ""
        epub_url = ""
        for link in entry.findall("atom:link", ATOM_NS):
            href = link.attrib.get("href", "")
            ltype = link.attrib.get("type", "")
            if href.startswith("/"):
                href = f"https://standardebooks.org{href}"
            if "epub" in ltype and not epub_url:
                epub_url = href
            elif "html" in ltype and not page_url:
                page_url = href
        if entry_title:
            results.append(
                {
                    "source": "standard_ebooks",
                    "source_label": "Standard Ebooks（精排公版）",
                    "title": entry_title,
                    "author": entry_author,
                    "page_url": page_url,
                    "download_url": epub_url,
                    "format": "epub",
                    "snippet": "美国公版领域精排无加密 EPUB",
                    "license": "Public Domain (CC0)",
                }
            )
    return results


def search_public_domain_books(title: str, author: str = "", *, enable_network: bool = True) -> list[dict[str, Any]]:
    """聚合维基文库、古登堡计划与 Standard Ebooks 的公版书开放检索结果。"""
    if not enable_network or not (title or "").strip():
        return []
    items: list[dict[str, Any]] = []
    if re.search(r"[\u4e00-\u9fff]", title):
        items.extend(search_wikisource_zh(title))
    items.extend(search_gutendex(title, author))
    items.extend(search_standard_ebooks_opds(title))
    return items
