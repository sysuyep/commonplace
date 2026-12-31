"""多平台通用增量同步引擎：将任意 NormalizedBookPayload 幂等写入 SQLite。"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from ..config import get_ignored_books, is_book_ignored, paths_for_home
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

    ext_id = payload.external_book_id or stable_hash(
        payload.source_platform,
        title_clean,
        payload.author,
        isbn13 or isbn10,
    )
    existing = repo.find_book_by_identity(
        source_platform=payload.source_platform,
        external_book_id=ext_id,
        isbn13=isbn13,
        isbn10=isbn10,
        title_clean=title_clean,
        author=payload.author,
    )

    conflict_reason = ""
    conflicting_book_ids: list[str] = []
    conflict_message = ""
    if existing is None:
        conflict_reason, conflict_rows = repo.detect_book_identity_conflicts(
            title_clean=title_clean,
            author=payload.author,
            isbn13=isbn13,
            isbn10=isbn10,
        )
        conflicting_book_ids = [str(row["id"]) for row in conflict_rows]
        if conflict_reason == "isbn_conflict":
            conflict_message = "检测到同名书目但 ISBN 不同，已独立建档，未合并入已有书目。"
        elif conflict_reason == "author_conflict":
            conflict_message = "检测到同名异书（作者不同），已独立建档，未合并入已有书目。"
        elif conflict_reason == "ambiguous_title":
            conflict_message = "书库中存在多本不同作者的同名书，且本次缺少作者信息，已独立建档。"
        if repo.has_external_book_id(payload.source_platform, ext_id):
            ext_id = f"{ext_id}:{stable_hash(isbn13, isbn10, payload.author, title, length=8)}"

    if ignored_books is None:
        ignored_books = get_ignored_books(paths_for_home(repo.db.db_path.parent))
    if is_book_ignored(
        ignored_books,
        external_id=ext_id,
        title=title,
        title_clean=title_clean,
    ) or (existing and is_book_ignored(
        ignored_books, book_id=existing["id"], external_id=existing["external_book_id"],
        title=existing["title"], title_clean=existing["title_clean"],
    )):
        return SyncDiffSummary.ignored(title)
    if payload.source_platform == "weread_api":
        # 分页中断时连同位置的想法也可能只读到一部分，暂不覆盖任何已有记录。
        if (payload.metadata.get("is_complete") is False or payload.metadata.get("truncated_reason")
                or payload.metadata.get("next_cursor") is not None or payload.review_checkpoint is not None):
            return SyncDiffSummary(
                book_id=existing["id"] if existing else "", title=title, created_book=False,
                current_evidence=len(repo.get_evidence_by_book(existing["id"])) if existing else 0,
                added=0, modified=0, deleted=0, crowd_added=0, changed_chapters=[],
                message="微信读书记录尚未读取完整，书库未更改。请继续同步。",
            )
        mark_missing_deleted = mark_missing_deleted and payload.metadata.get("is_complete") is True

    existing_meta = {}
    if existing:
        existing_full = repo.get_book(existing["id"])
        existing_meta = dict((existing_full or {}).get("metadata") or {})
    merged_platforms = list(existing_meta.get("source_platforms") or [])
    if existing and existing.get("source_platform") and existing["source_platform"] not in merged_platforms:
        merged_platforms.append(str(existing["source_platform"]))
    if payload.source_platform and payload.source_platform not in merged_platforms:
        merged_platforms.append(payload.source_platform)
    merged_metadata = {**(payload.metadata or {}), "source_platforms": merged_platforms}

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
        "metadata": merged_metadata,
    }
    book_id, created_book = repo.upsert_book(book_data)

    chapter_map: dict[str, str] = {}
    if payload.chapters:
        chapter_map = repo.merge_chapters(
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
        # 从证据中的章节名称自动补建并合并目录，不删除原书已有章节
        seen_chapters: list[str] = []
        for ev in payload.evidence:
            ch_title = (ev.chapter_title or "").strip()
            if ch_title and ch_title not in seen_chapters:
                seen_chapters.append(ch_title)
        chapter_map = repo.merge_chapters(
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
        ev_extra = dict(ev.extra or {})
        ev_extra.setdefault("source_platform", payload.source_platform)
        personal_records.append(
            {
                "chapter_id": ch_id,
                "chapter_title": ev.chapter_title.strip(),
                "kind": ev.kind,
                "source_uid": ev.source_uid
                or f"{payload.source_platform}:{stable_hash(ev.kind, ev.chapter_title, ev.location, ev.quote_text, ev.thought_text)}",
                "quote_text": ev.quote_text.strip(),
                "thought_text": ev.thought_text.strip(),
                "location": ev.location.strip(),
                "created_at": ev.created_at,
                "fingerprint": fp,
                "ambiguity_score": score_ambiguity(ev.quote_text, ev.thought_text),
                "extra": ev_extra,
            }
        )

    personal_diff = repo.upsert_evidence_batch(
        book_id,
        personal_records,
        mark_missing_deleted=mark_missing_deleted,
        kind_filter="personal",
        source_platform=payload.source_platform,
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
            crowd_extra = dict(ev.extra or {})
            crowd_extra.setdefault("source_platform", payload.source_platform)
            crowd_records.append(
                {
                    "chapter_id": ch_id,
                    "chapter_title": ev.chapter_title.strip(),
                    "kind": "crowd_highlight",
                    "source_uid": ev.source_uid or f"crowd:{stable_hash(ev.chapter_title, ev.quote_text)}",
                    "quote_text": ev.quote_text.strip(),
                    "thought_text": ev.thought_text.strip(),
                    "location": ev.location.strip(),
                    "created_at": ev.created_at,
                    "fingerprint": fp,
                    "ambiguity_score": 0.0,
                    "extra": crowd_extra,
                }
            )
        crowd_diff = repo.upsert_evidence_batch(
            book_id,
            crowd_records,
            mark_missing_deleted=False,
            kind_filter="crowd",
            source_platform=payload.source_platform,
        )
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
        identity_conflict=bool(conflict_reason),
        conflict_reason=conflict_reason,
        conflicting_book_ids=conflicting_book_ids,
        message=conflict_message,
    )


def sync_book_payloads(repo: LibraryRepository, payloads: list[NormalizedBookPayload]) -> dict[str, Any]:
    """同一批导入共用隐藏清单，并区分实际导入与跳过的数量。"""
    ignored = get_ignored_books(paths_for_home(repo.db.db_path.parent))
    results = [asdict(sync_book_payload(repo, payload, ignored_books=ignored)) for payload in payloads]
    skipped = sum(item["skipped_ignored"] for item in results)
    return {"ok": True, "imported_count": len(results) - skipped, "skipped_count": skipped, "results": results}
