"""万能输入与其余阅读平台解析器（Kobo / 多看 / Readwise CSV / 通用 Markdown 与纯文本）。"""

from __future__ import annotations

import csv
import io
import json
import re
from collections import defaultdict
from typing import Any

from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from .apple_books import parse_apple_books_export
from .base import StableUidTracker, parse_flexible_date, stable_hash
from .dedao import parse_dedao_json, parse_dedao_text
from .kindle import (
    CLIPPING_SEP,
    parse_kindle_clippings,
    parse_kindle_notebook_csv,
    parse_kindle_notebook_html,
)
from .weread_text import parse_weread_text


def parse_readwise_csv(raw_csv: str) -> list[NormalizedBookPayload]:
    """解析 Readwise 标准 CSV 导出（按 Book Title 自动拆分多书）。"""
    reader = csv.DictReader(io.StringIO(raw_csv or ""))
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in reader:
        title = (row.get("Book Title") or row.get("Title") or "").strip()
        author = (row.get("Book Author") or row.get("Author") or "").strip()
        highlight = (row.get("Highlight") or "").strip()
        if not title or not highlight:
            continue
        grouped[(title, author)].append(row)

    payloads: list[NormalizedBookPayload] = []
    for (title, author), rows in grouped.items():
        evidence: list[NormalizedEvidence] = []
        uid_tracker = StableUidTracker("rw", book_key=title)
        for row in rows:
            quote = (row.get("Highlight") or "").strip()
            thought = (row.get("Note") or "").strip()
            location = (row.get("Location") or "").strip()
            chapter = (row.get("Chapter") or "Readwise 摘录").strip()
            created = parse_flexible_date(row.get("Highlighted at") or row.get("Date"))
            raw_id = (row.get("Highlight ID") or row.get("ID") or row.get("id") or "").strip()
            kind = "thought" if thought else "highlight"
            evidence.append(
                NormalizedEvidence(
                    source_uid=uid_tracker.next_uid(
                        raw_id=raw_id,
                        kind=kind,
                        chapter_title=chapter,
                        location=location,
                        quote_text=quote,
                        thought_text=thought,
                    ),
                    kind=kind,
                    chapter_title=chapter,
                    quote_text=quote,
                    thought_text=thought,
                    location=location,
                    created_at=created,
                )
            )
        payloads.append(
            NormalizedBookPayload(
                source_platform="readwise_csv",
                external_book_id=f"rw:{stable_hash(title, author)}",
                title=title,
                author=author,
                evidence=evidence,
            )
        )
    return payloads


def parse_universal_text(
    raw_text: str,
    *,
    title_hint: str = "",
    author_hint: str = "",
    platform: str = "universal",
) -> NormalizedBookPayload:
    """解析任意纯文本、多看/Kobo TXT、Markdown 读书笔记或长文摘录。"""
    text = (raw_text or "").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("输入文本为空。")

    lines = text.splitlines()
    title = title_hint.strip()
    if not title:
        for raw_line in lines:
            st = raw_line.strip()
            if st.startswith("# "):
                title = st.lstrip("# ").strip()
                break
    author = author_hint.strip()
    current_chapter = "摘录正文"
    chapters_seen: list[str] = []
    evidence: list[NormalizedEvidence] = []
    uid_tracker = StableUidTracker("uni", book_key=title or "未命名阅读摘录")

    buf: list[str] = []
    title_line_consumed = False

    def flush_paragraph() -> None:
        nonlocal buf
        joined = "\n".join(buf).strip()
        buf = []
        if not joined:
            return
        # 独立批注段落直接作为独立想法保存，不强行挂到前一条划线
        standalone_thought = re.match(r"^(?:想法|批注|笔记|Note)[:：]\s*(.+)$", joined, re.S | re.I)
        if standalone_thought:
            thought_only = standalone_thought.group(1).strip()
            if thought_only:
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid_tracker.next_uid(
                            kind="thought",
                            chapter_title=current_chapter,
                            thought_text=thought_only,
                        ),
                        kind="thought",
                        chapter_title=current_chapter,
                        quote_text="",
                        thought_text=thought_only,
                    )
                )
            return
        # 识别“原文 + 想法”同段混合块
        thought = ""
        quote = joined
        thought_split = re.split(r"\n(?:想法|批注|笔记|Note)[:：]\s*", joined, maxsplit=1)
        if len(thought_split) == 2:
            quote = thought_split[0].strip()
            thought = thought_split[1].strip()
        quote = re.sub(r"^(?:>+\s*|[-*•]\s*)", "", quote, flags=re.M).strip()
        if not (quote or thought):
            return
        kind = "thought" if thought else "highlight"
        evidence.append(
            NormalizedEvidence(
                source_uid=uid_tracker.next_uid(
                    kind=kind,
                    chapter_title=current_chapter,
                    quote_text=quote,
                    thought_text=thought,
                ),
                kind=kind,
                chapter_title=current_chapter,
                quote_text=quote,
                thought_text=thought,
            )
        )

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            continue
        if stripped.startswith("# ") and not title_line_consumed:
            header_title = stripped.lstrip("# ").strip()
            if not title_hint.strip() or header_title == title:
                title_line_consumed = True
                continue
        if stripped.startswith(("## ", "### ")):
            flush_paragraph()
            current_chapter = stripped.lstrip("# ").strip()
            if current_chapter not in chapters_seen:
                chapters_seen.append(current_chapter)
            continue
        if not author and re.match(r"^(?:作者|Author)[:：]\s*", stripped, re.I):
            author = re.sub(r"^(?:作者|Author)[:：]\s*", "", stripped, flags=re.I).strip()
            continue
        buf.append(stripped)

    flush_paragraph()

    if not title:
        title = "未命名阅读摘录"
    chapters = [
        NormalizedChapter(chapter_uid=f"uni_ch_{idx}", chapter_idx=idx, title=ch)
        for idx, ch in enumerate(chapters_seen, start=1)
    ]
    return NormalizedBookPayload(
        source_platform=platform,
        external_book_id=f"{platform}:{stable_hash(title, author)}",
        title=title,
        author=author,
        chapters=chapters,
        evidence=evidence,
    )


def auto_parse_input(
    raw_text: str,
    *,
    platform: str = "auto",
    filename: str = "",
    title_hint: str = "",
    author_hint: str = "",
) -> list[NormalizedBookPayload]:
    """统一输入分流入口：按用户指定平台或文件特征自动匹配解析器。"""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("导入内容为空。")
    lower_name = (filename or "").lower()
    mode = (platform or "auto").strip().lower()

    if mode == "kindle_clippings" or (mode == "auto" and CLIPPING_SEP in text):
        result = parse_kindle_clippings(text)
        if result:
            return result

    if mode == "kindle_html" or (
        mode == "auto" and (lower_name.endswith(".html") or ("noteHeading" in text and "noteText" in text))
    ):
        return [parse_kindle_notebook_html(text)]

    if mode == "readwise_csv" or (
        mode == "auto" and lower_name.endswith(".csv") and "Highlight" in text.splitlines()[0]
    ):
        result = parse_readwise_csv(text)
        if result:
            return result

    if mode == "kindle_csv" or (mode == "auto" and lower_name.endswith(".csv")):
        return [parse_kindle_notebook_csv(text, title_hint=title_hint, author_hint=author_hint)]

    if mode == "dedao":
        return [parse_dedao_text(text, title_hint=title_hint, author_hint=author_hint)]

    if mode == "apple_books":
        return [parse_apple_books_export(text, title_hint=title_hint, author_hint=author_hint)]

    if mode == "weread_text" or (
        mode == "auto" and ("◆" in text or "来自微信读书" in text or "发表想法" in text)
    ):
        return [parse_weread_text(text, title_hint=title_hint, author_hint=author_hint)]

    if mode == "auto" and text.startswith("{"):
        try:
            obj: dict[str, Any] = json.loads(text)
            if "notes" in obj or obj.get("source") == "dedao_web_dom":
                return [parse_dedao_json(obj)]
        except ValueError:
            pass

    if mode == "auto" and ("摘录来自" in text or "Excerpt From" in text):
        return [parse_apple_books_export(text, title_hint=title_hint, author_hint=author_hint)]

    return [
        parse_universal_text(
            text,
            title_hint=title_hint,
            author_hint=author_hint,
            platform=mode if mode != "auto" else "universal",
        )
    ]
