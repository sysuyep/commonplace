"""得到图书笔记解析器：支持 App 导出文本及开源浏览器辅助脚本 JSON。"""

from __future__ import annotations

import json
import re
from typing import Any

from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from ..sources.title_normalizer import parse_isbn_pair
from .base import StableUidTracker, parse_flexible_date, stable_hash

CHAPTER_RE = re.compile(
    r"^(?:#{1,3}\s+|【|第\s*[一二三四五六七八九十百千\d]+\s*[章节篇讲回]|序言?|前言|导论|尾声|后记)"
)


def parse_dedao_json(raw_data: str | dict[str, Any]) -> NormalizedBookPayload:
    """解析标准得到导出 JSON（可由 scripts/dedao-browser-helper.user.js 本地生成）。"""
    data = json.loads(raw_data) if isinstance(raw_data, str) else raw_data
    if not isinstance(data, dict):
        raise ValueError("得到 JSON 格式无效，顶层应为对象。")
    title = str(data.get("title") or data.get("book_title") or "得到电子书").strip()
    author = str(data.get("author") or "").strip()
    isbn13, isbn10 = parse_isbn_pair(data.get("isbn") or data.get("isbn13"))
    notes = data.get("notes") or data.get("highlights") or data.get("items") or []

    chapters_seen: list[str] = []
    evidence: list[NormalizedEvidence] = []
    uid_tracker = StableUidTracker("dedao", book_key=title)
    for item in notes:
        if not isinstance(item, dict):
            continue
        chapter = str(item.get("chapter") or item.get("chapter_title") or "未分章节").strip()
        if chapter not in chapters_seen:
            chapters_seen.append(chapter)
        quote = str(item.get("quote") or item.get("quote_text") or item.get("content") or "").strip()
        thought = str(item.get("note") or item.get("thought") or item.get("thought_text") or "").strip()
        location = str(item.get("location") or item.get("position") or "").strip()
        if not (quote or thought):
            continue
        raw_id = item.get("id") or item.get("note_id") or item.get("noteId") or ""
        kind = "thought" if thought else "highlight"
        uid = uid_tracker.next_uid(
            raw_id=raw_id,
            kind=kind,
            chapter_title=chapter,
            location=location,
            quote_text=quote,
            thought_text=thought,
        )
        evidence.append(
            NormalizedEvidence(
                source_uid=uid,
                kind=kind,
                chapter_title=chapter,
                quote_text=quote,
                thought_text=thought,
                location=location,
                created_at=parse_flexible_date(str(item.get("created_at") or "")),
            )
        )

    chapters = [
        NormalizedChapter(chapter_uid=f"dedao_ch_{idx}", chapter_idx=idx, title=ch)
        for idx, ch in enumerate(chapters_seen, start=1)
    ]
    return NormalizedBookPayload(
        source_platform="dedao",
        external_book_id=str(data.get("book_id") or f"dedao:{stable_hash(title, author, isbn13 or isbn10)}"),
        title=title,
        author=author,
        publisher=str(data.get("publisher") or ""),
        isbn13=isbn13,
        isbn10=isbn10,
        chapters=chapters,
        evidence=evidence,
    )


def parse_dedao_text(raw_text: str, *, title_hint: str = "", author_hint: str = "") -> NormalizedBookPayload:
    """解析得到 App 复制或分享导出的单书笔记纯文本。"""
    text = (raw_text or "").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("得到笔记文本为空。")
    if text.startswith("{"):
        return parse_dedao_json(text)

    lines = [line.strip() for line in text.splitlines()]
    title = title_hint.strip()
    author = author_hint.strip()
    start_idx = 0

    for idx, line in enumerate(lines):
        if not line:
            continue
        if not title:
            book_match = re.search(r"《([^》]+)》", line)
            title = book_match.group(1).strip() if book_match else re.sub(r"^[#\s]+", "", line).strip()
            start_idx = idx + 1
            continue
        if not author and (
            line.startswith(("作者", "著："))
            or (
                len(line) <= 30
                and "划线" not in line
                and not CHAPTER_RE.match(line)
                and not line.startswith(("原文：", "原文:", "想法：", "想法:", "笔记：", "笔记:", "我的笔记：", "批注："))
                and not line.endswith(("。", "！", "？", ".", "!", "?"))
            )
        ):
            author = re.sub(r"^(?:作者|著)[:：\s]*", "", line).strip()
            start_idx = idx + 1
        break

    current_chapter = "未分章节"
    chapters_seen: list[str] = []
    evidence: list[NormalizedEvidence] = []
    uid_tracker = StableUidTracker("dedao", book_key=title or "得到电子书")
    can_attach_note = False

    for line in lines[start_idx:]:
        if not line:
            can_attach_note = False
            continue
        if line in ("---", "———", "来自得到", "-- 来自得到"):
            can_attach_note = False
            continue
        if re.match(r"^\d{4}[-/年]\d{1,2}[-/月]\d{1,2}", line) and len(line) <= 30:
            if evidence and not evidence[-1].created_at:
                evidence[-1].created_at = parse_flexible_date(line)
            continue
        if CHAPTER_RE.match(line) and len(line) <= 48 and not line.endswith(("。", "！", "？")):
            current_chapter = re.sub(r"^[#\s【]+|[】\s]+$", "", line).strip()
            if current_chapter not in chapters_seen:
                chapters_seen.append(current_chapter)
            can_attach_note = False
            continue
        if line.startswith(("想法：", "想法:", "笔记：", "笔记:", "我的笔记：", "批注：")):
            note = re.sub(r"^(?:我的笔记|想法|笔记|批注)[:：]\s*", "", line).strip()
            if (
                can_attach_note
                and evidence
                and evidence[-1].chapter_title == current_chapter
                and evidence[-1].quote_text
                and not evidence[-1].thought_text
            ):
                evidence[-1].thought_text = note
                evidence[-1].kind = "thought"
                can_attach_note = False
            else:
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid_tracker.next_uid(
                            kind="thought",
                            chapter_title=current_chapter,
                            thought_text=note,
                        ),
                        kind="thought",
                        chapter_title=current_chapter,
                        quote_text="",
                        thought_text=note,
                    )
                )
                can_attach_note = False
            continue

        quote = re.sub(r"^(?:原文[:：]|>+|•|\-)\s*", "", line).strip()
        if quote:
            evidence.append(
                NormalizedEvidence(
                    source_uid=uid_tracker.next_uid(
                        kind="highlight",
                        chapter_title=current_chapter,
                        quote_text=quote,
                    ),
                    kind="highlight",
                    chapter_title=current_chapter,
                    quote_text=quote,
                )
            )
            can_attach_note = True

    chapters = [
        NormalizedChapter(chapter_uid=f"dedao_ch_{idx}", chapter_idx=idx, title=ch)
        for idx, ch in enumerate(chapters_seen, start=1)
    ]
    return NormalizedBookPayload(
        source_platform="dedao",
        external_book_id=f"dedao:{stable_hash(title, author)}",
        title=title or "得到电子书",
        author=author,
        chapters=chapters,
        evidence=evidence,
    )
