"""多平台通用增量同步引擎：将任意 NormalizedBookPayload 幂等写入 SQLite。"""

from __future__ import annotations

from typing import Any

from ..config import is_book_ignored
from ..models import NormalizedBookPayload, SyncDiffSummary
from ..sources.title_normalizer import clean_book_title, parse_isbn_pair
from ..storage.repository import LibraryRepository
from .base import evidence_fingerprint, score_ambiguity, stable_hash


def sync_book_payload(
    repo: LibraryRepository,
    payload: NormalizedBookPayload,
    *,
    mark_missing_deleted: bool = False,
    ignored_books: dict[str, Any] | None = None,
) -> SyncDiffSummary:
    """将标准化后的单书阅读数据增量同步至本地书库，返回精确变更报告。"""
    title = (payload.title or "未命名书籍").strip()
    title_clean = clean_book_title(title, author=payload.author) or title
    isbn13, isbn10 = parse_isbn_pair(payload.isbn13 or payload.isbn10)
    if payload.isbn13 and not isbn13:
        isbn13 = payload.isbn13.strip()
    if payload.isbn10 and not isbn10:
        isbn10 = payload.isbn10.strip()

    ext_id = payload.external_book_id or stable_hash(payload.source_platform, title_clean, payload.author)
    if ignored_books and is_book_ignored(
        ignored_books,
        external_id=ext_id,
        title=title,
        title_clean=title_clean,
    ):
        return SyncDiffSummary(
            book_id="",
            title=title,
            created_book=False,
            current_evidence=0,
            added=0,
            modified=0,
            deleted=0,
            crowd_added=0,
            changed_chapters=[],
            skipped_ignored=True,
        )
    existing = repo.find_book_by_identity(
        source_platform=payload.source_platform,
        external_book_id=ext_id,
        isbn13=isbn13,
        title_clean=title_clean,
        author=payload.author,
    )

    book_data: dict[str, Any] = {
        "id": existing["id"] if existing else None,
        "title": title,
        "title_clean": title_clean,
        "author": (payload.author or "").strip(),
        "translator": (payload.translator or "").strip(),
        "publisher": (payload.publisher or "").strip(),
        "publish_time": (payload.publish_time or "").strip(),
        "isbn13": isbn13,
        "isbn10": isbn10,
        "cover_url": (payload.cover_url or "").strip(),
        "intro": (payload.intro or "").strip(),
        "source_platform": payload.source_platform,
        "external_book_id": ext_id,
        "progress_pct": payload.progress_pct,
        "status": "finished" if payload.progress_pct == 100 else (payload.status or "reading"),
        "metadata": payload.metadata or {},
    }
    book_id, created_book = repo.upsert_book(book_data)

    chapter_map: dict[str, str] = {}
    if payload.chapters:
        chapter_map = repo.replace_chapters(
            book_id,
            [
                {
                    "chapter_uid": ch.chapter_uid,
                    "chapter_idx": ch.chapter_idx,
                    "title": ch.title,
                    "level": ch.level,
                    "word_count": ch.word_count,
                }
                for ch in payload.chapters
            ],
        )
    else:
        # 从证据中的章节名称自动补建有序目录
        seen_chapters: list[str] = []
        for ev in payload.evidence:
            ch_title = (ev.chapter_title or "").strip()
            if ch_title and ch_title not in seen_chapters:
                seen_chapters.append(ch_title)
        if seen_chapters:
            chapter_map = repo.replace_chapters(
                book_id,
                [
                    {"chapter_uid": f"auto_{idx}", "chapter_idx": idx, "title": ch_title, "level": 1}
                    for idx, ch_title in enumerate(seen_chapters, start=1)
                ],
            )

    personal_records: list[dict[str, Any]] = []
    for ev in payload.evidence:
        if not (ev.quote_text.strip() or ev.thought_text.strip()):
            continue
        ch_id = chapter_map.get(ev.chapter_uid) or chapter_map.get(ev.chapter_title)
        fp = evidence_fingerprint(
            kind=ev.kind,
            chapter_title=ev.chapter_title,
            quote_text=ev.quote_text,
            thought_text=ev.thought_text,
            location=ev.location,
        )
        personal_records.append(
            {
                "chapter_id": ch_id,
                "chapter_title": ev.chapter_title.strip(),
                "kind": ev.kind,
                "source_uid": ev.source_uid or stable_hash(ev.kind, ev.chapter_title, ev.quote_text[:64], ev.thought_text[:48]),
                "quote_text": ev.quote_text.strip(),
                "thought_text": ev.thought_text.strip(),
                "location": ev.location.strip(),
                "created_at": ev.created_at,
                "fingerprint": fp,
                "ambiguity_score": score_ambiguity(ev.quote_text, ev.thought_text),
                "extra": ev.extra,
            }
        )

    personal_diff = repo.upsert_evidence_batch(
        book_id,
        personal_records,
        mark_missing_deleted=mark_missing_deleted,
        kind_filter="personal",
    )

    crowd_added = 0
    if payload.crowd_evidence:
        crowd_records: list[dict[str, Any]] = []
        for ev in payload.crowd_evidence:
            if not ev.quote_text.strip():
                continue
            ch_id = chapter_map.get(ev.chapter_uid) or chapter_map.get(ev.chapter_title)
            fp = evidence_fingerprint(
                kind="crowd_highlight",
                chapter_title=ev.chapter_title,
                quote_text=ev.quote_text,
                thought_text=ev.thought_text,
                location=ev.location,
            )
            crowd_records.append(
                {
                    "chapter_id": ch_id,
                    "chapter_title": ev.chapter_title.strip(),
                    "kind": "crowd_highlight",
                    "source_uid": ev.source_uid or f"crowd:{stable_hash(ev.chapter_title, ev.quote_text[:64])}",
                    "quote_text": ev.quote_text.strip(),
                    "thought_text": ev.thought_text.strip(),
                    "location": ev.location.strip(),
                    "created_at": ev.created_at,
                    "fingerprint": fp,
                    "ambiguity_score": 0.0,
                    "extra": ev.extra,
                }
            )
        crowd_diff = repo.upsert_evidence_batch(book_id, crowd_records, mark_missing_deleted=False, kind_filter="crowd")
        crowd_added = len(crowd_diff["added_ids"])

    current_personal = [
        item for item in repo.get_evidence_by_book(book_id) if item["kind"] != "crowd_highlight"
    ]
    return SyncDiffSummary(
        book_id=book_id,
        title=title,
        created_book=created_book,
        current_evidence=len(current_personal),
        added=len(personal_diff["added_ids"]),
        modified=len(personal_diff["modified_ids"]),
        deleted=len(personal_diff["deleted_ids"]),
        crowd_added=crowd_added,
        changed_chapters=personal_diff["changed_chapters"],
        added_ids=personal_diff["added_ids"],
        modified_ids=personal_diff["modified_ids"],
        deleted_ids=personal_diff["deleted_ids"],
    )
