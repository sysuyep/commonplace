"""Apple Books（苹果图书）解析器：支持 macOS 本地只读 SQLite 读取与邮件/文本导出解析。"""

from __future__ import annotations

import glob
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from .base import StableUidTracker, stable_hash

# Apple Core Data 纪元：2001-01-01T00:00:00Z
APPLE_EPOCH_OFFSET = 978307200


def _apple_ts_to_iso(value: float | int | None) -> str | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value) + APPLE_EPOCH_OFFSET, tz=timezone.utc).isoformat()
    except (ValueError, OSError, OverflowError):
        return None


def find_macos_apple_books_dbs() -> tuple[Path | None, Path | None]:
    if sys.platform != "darwin":
        return None, None
    base = Path.home() / "Library" / "Containers" / "com.apple.iBooksX" / "Data" / "Documents"
    bk_matches = sorted(glob.glob(str(base / "BKLibrary" / "BKLibrary-*.sqlite")))
    ae_matches = sorted(glob.glob(str(base / "AEAnnotation" / "AEAnnotation_*.sqlite")))
    return (Path(bk_matches[0]) if bk_matches else None), (Path(ae_matches[0]) if ae_matches else None)


def read_apple_books_sqlite(
    *,
    bk_db_path: Path | None = None,
    ae_db_path: Path | None = None,
) -> list[NormalizedBookPayload]:
    """
    以严格只读 URI 模式（mode=ro）读取 Apple Books 的 BKLibrary 与 AEAnnotation 数据库。
    不修改、不锁定系统原文件。
    """
    if bk_db_path is None or ae_db_path is None:
        detected_bk, detected_ae = find_macos_apple_books_dbs()
        bk_db_path = bk_db_path or detected_bk
        ae_db_path = ae_db_path or detected_ae

    if not bk_db_path or not ae_db_path or not bk_db_path.is_file() or not ae_db_path.is_file():
        return []

    bk_conn = sqlite3.connect(f"file:{bk_db_path}?mode=ro", uri=True)
    ae_conn = sqlite3.connect(f"file:{ae_db_path}?mode=ro", uri=True)
    bk_conn.row_factory = sqlite3.Row
    ae_conn.row_factory = sqlite3.Row

    try:
        books_map: dict[str, dict[str, Any]] = {}
        for row in bk_conn.execute(
            """
            SELECT ZASSETID, ZTITLE, ZAUTHOR, ZREADINGPROGRESS, ZISFINISHED, ZGENRE
            FROM ZBKLIBRARYASSET
            WHERE ZASSETID IS NOT NULL AND ZTITLE IS NOT NULL
            """
        ):
            books_map[str(row["ZASSETID"])] = dict(row)

        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in ae_conn.execute(
            """
            SELECT
                ZANNOTATIONUUID,
                ZANNOTATIONASSETID,
                ZANNOTATIONSELECTEDTEXT,
                ZANNOTATIONREPRESENTATIVETEXT,
                ZANNOTATIONNOTE,
                ZANNOTATIONLOCATION,
                ZFUTUREPROOFING5,
                ZANNOTATIONCREATIONDATE,
                ZANNOTATIONDELETED
            FROM ZAEANNOTATION
            WHERE COALESCE(ZANNOTATIONDELETED, 0) = 0
            ORDER BY ZANNOTATIONCREATIONDATE ASC
            """
        ):
            selected = str(row["ZANNOTATIONSELECTEDTEXT"] or "").strip()
            note = str(row["ZANNOTATIONNOTE"] or "").strip()
            if not (selected or note):
                continue
            grouped[str(row["ZANNOTATIONASSETID"] or "")].append(dict(row))
    finally:
        bk_conn.close()
        ae_conn.close()

    payloads: list[NormalizedBookPayload] = []
    for asset_id, rows in grouped.items():
        meta = books_map.get(asset_id)
        if not meta:
            continue
        title = str(meta.get("ZTITLE") or "").strip()
        if not title:
            continue
        author = str(meta.get("ZAUTHOR") or "").strip()
        raw_progress = meta.get("ZREADINGPROGRESS")
        progress_pct = int(round(float(raw_progress) * 100)) if isinstance(raw_progress, (int, float)) else None
        if meta.get("ZISFINISHED"):
            progress_pct = 100

        chapters_seen: list[str] = []
        evidence: list[NormalizedEvidence] = []
        uid_tracker = StableUidTracker("ab", book_key=asset_id)
        for item in rows:
            chapter = str(item.get("ZFUTUREPROOFING5") or "未分章节").strip()
            if chapter not in chapters_seen:
                chapters_seen.append(chapter)
            quote = str(item.get("ZANNOTATIONSELECTEDTEXT") or "").strip()
            thought = str(item.get("ZANNOTATIONNOTE") or "").strip()
            rep = str(item.get("ZANNOTATIONREPRESENTATIVETEXT") or "").strip()
            location = str(item.get("ZANNOTATIONLOCATION") or "").strip()
            kind = "thought" if thought else "highlight"
            uid = uid_tracker.next_uid(
                raw_id=item.get("ZANNOTATIONUUID"),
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
                    created_at=_apple_ts_to_iso(item.get("ZANNOTATIONCREATIONDATE")),
                    extra={"representative_text": rep} if rep and rep != quote else {},
                )
            )

        chapters = [
            NormalizedChapter(chapter_uid=f"ab_ch_{idx}", chapter_idx=idx, title=ch)
            for idx, ch in enumerate(chapters_seen, start=1)
        ]
        payloads.append(
            NormalizedBookPayload(
                source_platform="apple_books",
                external_book_id=asset_id,
                title=title,
                author=author,
                progress_pct=progress_pct,
                status="finished" if progress_pct == 100 else "reading",
                chapters=chapters,
                evidence=evidence,
                metadata={"genre": meta.get("ZGENRE") or ""},
            )
        )
    return payloads


def parse_apple_books_export(raw_text: str, *, title_hint: str = "", author_hint: str = "") -> NormalizedBookPayload:
    """解析 Apple Books 共享/邮件导出的纯文本笔记。"""
    text = (raw_text or "").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("Apple Books 导出文本为空。")

    title = title_hint.strip()
    author = author_hint.strip()
    header_match = re.search(r"摘录来自\s*[《\"]?([^》\"\n]+)[》\"]?\s*\n([^\n]+)", text)
    if header_match:
        title = title or header_match.group(1).strip()
        author = author or header_match.group(2).strip()
    else:
        en_match = re.search(r"Excerpt From\s*\n([^\n]+)\n([^\n]+)", text, re.I)
        if en_match:
            title = title or en_match.group(1).strip()
            author = author or en_match.group(2).strip()

    blocks = [b.strip() for b in re.split(r"\n{2,}", text) if b.strip()]
    evidence: list[NormalizedEvidence] = []
    uid_tracker = StableUidTracker("abtxt", book_key=title or "Apple Books 书籍")
    current_chapter = "Apple Books 摘录"
    for block in blocks:
        if block.startswith(("摘录来自", "此材料可能受版权保护", "Excerpt From", "This material may be protected")):
            continue
        cleaned = re.sub(r"^[“\"「]+|[”\"」]+$", "", block).strip()
        if not cleaned or cleaned in {title, author}:
            continue
        standalone_note = re.match(r"^(?:想法|笔记|批注|Note)[:：]\s*(.+)$", cleaned, re.S | re.I)
        if standalone_note:
            note_text = standalone_note.group(1).strip()
            if note_text:
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid_tracker.next_uid(
                            kind="thought",
                            chapter_title=current_chapter,
                            thought_text=note_text,
                        ),
                        kind="thought",
                        chapter_title=current_chapter,
                        quote_text="",
                        thought_text=note_text,
                    )
                )
            continue
        evidence.append(
            NormalizedEvidence(
                source_uid=uid_tracker.next_uid(
                    kind="highlight",
                    chapter_title=current_chapter,
                    quote_text=cleaned,
                ),
                kind="highlight",
                chapter_title=current_chapter,
                quote_text=cleaned,
            )
        )

    return NormalizedBookPayload(
        source_platform="apple_books",
        external_book_id=f"abtxt:{stable_hash(title, author)}",
        title=title or "Apple Books 书籍",
        author=author,
        evidence=evidence,
    )
