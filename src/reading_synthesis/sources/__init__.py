"""书源检索与合规定位统一聚合入口。"""

from __future__ import annotations

from typing import Any

from .link_templates import build_lookup_links, validate_providers_config
from .opds import query_opds_catalogs, scan_local_library
from .public_domain import search_public_domain_books
from .title_normalizer import clean_book_title, parse_isbn_pair


def resolve_all_book_sources(
    book: dict[str, Any],
    providers_doc: dict[str, Any],
    *,
    enable_network: bool = True,
) -> dict[str, Any]:
    """一站式返回：直链模板入口 + 本地电子书库匹配 + OPDS 书库匹配 + 公版书开放检索结果。"""
    providers, warnings = validate_providers_config(providers_doc)
    title = str(book.get("title") or "")
    author = str(book.get("author") or "")
    publisher = str(book.get("publisher") or "")
    isbn13 = str(book.get("isbn13") or "")
    isbn10 = str(book.get("isbn10") or "")

    link_result = build_lookup_links(
        providers,
        title=title,
        author=author,
        publisher=publisher,
        isbn13=isbn13,
        isbn10=isbn10,
    )
    local_matches = scan_local_library(
        list(providers_doc.get("local_library_dirs") or []),
        title=title,
        author=author,
        isbn13=isbn13,
        isbn10=isbn10,
    )
    opds_matches = (
        query_opds_catalogs(
            list(providers_doc.get("opds_catalogs") or []),
            title=title,
            isbn13=isbn13,
        )
        if enable_network
        else []
    )
    public_domain = search_public_domain_books(title, author, enable_network=enable_network)

    return {
        "book": link_result["book"],
        "lookup_links": link_result["links"],
        "skipped_links": link_result["skipped"],
        "local_library_matches": local_matches,
        "opds_matches": opds_matches,
        "public_domain_matches": public_domain,
        "warnings": warnings,
    }


__all__ = [
    "build_lookup_links",
    "clean_book_title",
    "parse_isbn_pair",
    "query_opds_catalogs",
    "resolve_all_book_sources",
    "scan_local_library",
    "search_public_domain_books",
    "validate_providers_config",
]
