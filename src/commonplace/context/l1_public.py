"""L1 公开信息与众智语境构建器：目录骨架 + 微信读书官方热门划线 + 公开书目与学术文献。"""

from __future__ import annotations

from typing import Any

from .._http import http_get
from ..sources.title_normalizer import clean_book_title
from ..storage.repository import LibraryRepository

USER_AGENT = "ReadingSynthesis/2.0 (Open Source Personal Reading Workbench)"


def fetch_openlibrary_summary(isbn13: str = "", title: str = "", author: str = "", *, timeout: float = 8.0) -> dict[str, Any] | None:
    """调用 Open Library 公开接口获取书目简介、主题标签与出版年份。"""
    try:
        if isbn13:
            resp = http_get(
                "https://openlibrary.org/search.json",
                params={"isbn": isbn13, "limit": 1},
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
            )
        else:
            q = clean_book_title(title, author=author) or title
            if not q:
                return None
            params: dict[str, Any] = {"title": q, "limit": 1}
            if author:
                params["author"] = author
            resp = http_get(
                "https://openlibrary.org/search.json",
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
            )
        resp.raise_for_status()
        docs = resp.json().get("docs") or []
        if not docs:
            return None
        doc = docs[0]
        subjects = [str(s) for s in (doc.get("subject") or [])[:10]]
        first_sentence = doc.get("first_sentence")
        if isinstance(first_sentence, list):
            first_sentence = " ".join(str(x) for x in first_sentence)
        key = str(doc.get("key") or "")
        return {
            "title": str(doc.get("title") or ""),
            "first_publish_year": doc.get("first_publish_year"),
            "subjects": subjects,
            "first_sentence": str(first_sentence or ""),
            "url": f"https://openlibrary.org{key}" if key else "https://openlibrary.org/",
        }
    except Exception:
        return None


def fetch_semantic_scholar_papers(query: str, *, limit: int = 4, timeout: float = 10.0) -> list[dict[str, Any]]:
    """通过 Semantic Scholar 公开学术检索接口获取延伸研究论文（用于“读厚”阶段）。"""
    clean_q = (query or "").strip()
    if not clean_q:
        return []
    try:
        resp = http_get(
            "https://api.semanticscholar.org/graph/v1/paper/search",
            params={
                "query": clean_q,
                "limit": limit,
                "fields": "title,year,authors,abstract,url,citationCount",
            },
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
    except Exception:
        return []

    papers: list[dict[str, Any]] = []
    for item in data.get("data") or []:
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        authors = ", ".join(str(a.get("name") or "") for a in (item.get("authors") or [])[:4])
        papers.append(
            {
                "title": title,
                "year": item.get("year"),
                "authors": authors,
                "citations": item.get("citationCount", 0),
                "abstract": str(item.get("abstract") or "")[:360],
                "url": str(item.get("url") or ""),
            }
        )
    return papers


def build_l1_context_pack(
    repo: LibraryRepository,
    book_id: str,
    *,
    enable_network: bool = False,
) -> dict[str, Any]:
    """
    构建 L1 零门槛合规语境包：
    1) 书目信息与目录骨架；
    2) 个人划线按章节分布 + 微信读书官方热门划线（众智语境）；
    3) 可选拉取 Open Library 公开书目主题并持久化为 L1_public 语境块。
    """
    book = repo.get_book(book_id)
    if not book:
        raise ValueError(f"未找到书籍：{book_id}")

    author_str = str(book.get("author") or "").strip()
    ctx_level = str(book.get("context_level") or "L1")
    coverage = book.get("context_coverage") or {}
    coverage_text = str(coverage.get("summary_text") or "").strip()
    if not coverage_text:
        coverage_text = "仅依据书目目录、个人划线与公开信息（缺少原文前后文，依据有限）。"

    lines: list[str] = [
        f"# 《{book['title']}》公开语境与阅读脉络",
        "",
    ]
    if author_str:
        lines.append(f"- **作者**：{author_str}")
    lines.extend([
        f"- **当前语境边界**：{ctx_level}（{coverage_text}）",
        "",
    ])

    if book.get("intro"):
        lines.extend(["## 官方书目简介", "", book["intro"].strip(), ""])

    if book.get("chapters"):
        lines.extend(["## 章节目录骨架", ""])
        for ch in book["chapters"]:
            indent = "  " * max(0, int(ch.get("level", 1)) - 1)
            lines.append(f"{indent}- {ch['title']}")
        lines.append("")

    crowd = book.get("crowd_evidence") or []
    if crowd:
        lines.extend([f"## 平台热门划线参考（共 {len(crowd)} 条，官方接口获取）", ""])
        for item in crowd[:18]:
            chapter = item.get("chapter_title") or "未分章节"
            count = item.get("extra", {}).get("reader_count")
            suffix = f"（{count} 人划线）" if count else ""
            lines.append(f"- [{chapter}]{suffix}：{item['quote_text']}")
        lines.append("")

    ol_info = None
    if enable_network:
        ol_info = fetch_openlibrary_summary(
            isbn13=book.get("isbn13", ""),
            title=book.get("title", ""),
            author=book.get("author", ""),
        )
        if ol_info and (ol_info.get("subjects") or ol_info.get("first_sentence")):
            summary_lines = []
            if ol_info.get("first_publish_year"):
                summary_lines.append(f"首次出版年份：{ol_info['first_publish_year']}")
            if ol_info.get("subjects"):
                summary_lines.append(f"Open Library 主题标签：{', '.join(ol_info['subjects'])}")
            if ol_info.get("first_sentence"):
                summary_lines.append(f"开篇句：{ol_info['first_sentence']}")
            content_text = "\n".join(summary_lines)
            repo.add_context_block(
                book_id=book_id,
                context_level="L1_public",
                source_label="Open Library 公开书目",
                source_url=ol_info.get("url", ""),
                content_text=content_text,
            )
            lines.extend(["## Open Library 公开书目主题", "", content_text, ""])

    refreshed = repo.get_book(book_id) or book
    return {
        "book_id": book_id,
        "context_level": refreshed.get("context_level") or ctx_level,
        "context_coverage": refreshed.get("context_coverage") or coverage,
        "markdown": "\n".join(lines).strip() + "\n",
        "openlibrary": ol_info,
        "crowd_highlight_count": len(crowd),
    }
