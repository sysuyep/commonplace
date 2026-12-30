"""统一数据仓库访问层：封装全部 12 张业务表与 FTS5 同步。"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from ..config import add_ignored_book, get_ignored_books, is_book_ignored, paths_for_home
from .db import Database
from .search import cjk_tokenize


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def slugify_title(title: str) -> str:
    clean = re.sub(r"[^\w\u4e00-\u9fff\-]+", "-", (title or "").strip()).strip("-")
    return clean[:64] or uuid.uuid4().hex[:8]


def _json_loads(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except ValueError:
        return fallback


def normalize_themes(raw: Any) -> list[str]:
    """规范化主题标签列表，去重并保留原始顺序，不虚构未显式存储的标签。"""
    items: list[str] = []
    if isinstance(raw, str):
        items = [part.strip() for part in re.split(r"[,，、;；/|]+", raw) if part.strip()]
    elif isinstance(raw, (list, tuple, set)):
        for entry in raw:
            if isinstance(entry, str):
                items.extend(part.strip() for part in re.split(r"[,，、;；]+", entry) if part.strip())
            elif entry is not None:
                text = str(entry).strip()
                if text:
                    items.append(text)
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items:
        tag = item.lstrip("#").strip()
        if not tag:
            continue
        key = tag.casefold()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(tag)
    return cleaned


class LibraryRepository:
    """面向业务模块的持久化仓库。"""

    def __init__(self, db: Database) -> None:
        self.db = db

    # ---------- Books ----------

    def list_books(self) -> list[dict[str, Any]]:
        with self.db.transaction() as conn:
            rows = conn.execute(
                """
                SELECT
                    b.*,
                    (SELECT COUNT(*) FROM evidence_items e
                     WHERE e.book_id = b.id AND e.is_deleted = 0 AND e.kind != 'crowd_highlight') AS evidence_count,
                    (SELECT COUNT(*) FROM evidence_items e
                     WHERE e.book_id = b.id AND e.is_deleted = 0 AND e.kind = 'crowd_highlight') AS crowd_count,
                    (SELECT COUNT(*) FROM synthesis_threads t WHERE t.book_id = b.id) AS thread_count,
                    (SELECT COUNT(*) FROM context_blocks c WHERE c.book_id = b.id) AS context_count
                FROM books b
                ORDER BY b.updated_at DESC
                """
            ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            meta = _json_loads(item.pop("metadata_json", "{}"), {})
            item["metadata"] = meta
            item["themes"] = normalize_themes(meta.get("themes"))
            item["research_markdown"] = str(meta.get("research_markdown") or "")
            results.append(item)
        return results

    def review_checkpoint(self, external_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT checkpoint_json FROM weread_review_checkpoints WHERE external_book_id = ?",
                (external_id,),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def save_review_checkpoint(self, external_id: str, checkpoint: dict[str, Any] | None) -> None:
        with self.db.transaction() as conn:
            if checkpoint is None:
                conn.execute("DELETE FROM weread_review_checkpoints WHERE external_book_id = ?", (external_id,))
            else:
                conn.execute("INSERT OR REPLACE INTO weread_review_checkpoints VALUES (?, ?)",
                             (external_id, json.dumps(checkpoint, ensure_ascii=False)))

    def list_visible_books(self) -> list[dict[str, Any]]:
        ignored = get_ignored_books(paths_for_home(self.db.db_path.parent))
        return [book for book in self.list_books() if not is_book_ignored(
            ignored, book_id=book["id"], external_id=book["external_book_id"],
            title=book["title"], title_clean=book["title_clean"],
        )]

    def get_book(self, book_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not row:
                return None
            book = dict(row)
            meta = _json_loads(book.pop("metadata_json", "{}"), {})
            book["metadata"] = meta
            book["themes"] = normalize_themes(meta.get("themes"))
            book["research_markdown"] = str(meta.get("research_markdown") or "")
            chapters = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM chapters WHERE book_id = ? ORDER BY chapter_idx, title",
                    (book_id,),
                ).fetchall()
            ]
            evidence = [
                self._hydrate_evidence(dict(r))
                for r in conn.execute(
                    """
                    SELECT * FROM evidence_items
                    WHERE book_id = ? AND is_deleted = 0 AND kind != 'crowd_highlight'
                    ORDER BY created_at ASC, id ASC
                    """,
                    (book_id,),
                ).fetchall()
            ]
            crowd_evidence = [
                self._hydrate_evidence(dict(r))
                for r in conn.execute(
                    """
                    SELECT * FROM evidence_items
                    WHERE book_id = ? AND is_deleted = 0 AND kind = 'crowd_highlight'
                    ORDER BY created_at ASC, id ASC
                    """,
                    (book_id,),
                ).fetchall()
            ]
            contexts = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM context_blocks WHERE book_id = ? ORDER BY created_at DESC",
                    (book_id,),
                ).fetchall()
            ]
            threads = [
                self._hydrate_thread(dict(r))
                for r in conn.execute(
                    "SELECT * FROM synthesis_threads WHERE book_id = ? ORDER BY order_no ASC",
                    (book_id,),
                ).fetchall()
            ]
            sparks = [
                self._hydrate_spark(dict(r))
                for r in conn.execute(
                    "SELECT * FROM idea_sparks WHERE book_id = ? ORDER BY created_at DESC",
                    (book_id,),
                ).fetchall()
            ]
        book["chapters"] = chapters
        book["evidence"] = evidence
        book["crowd_evidence"] = crowd_evidence
        book["context_blocks"] = contexts
        book["threads"] = threads
        book["sparks"] = sparks
        book["evidence_count"] = len(evidence)
        book["crowd_count"] = len(crowd_evidence)
        book["thread_count"] = len(threads)
        return book

    def find_book_by_identity(
        self,
        *,
        source_platform: str,
        external_book_id: str,
        isbn13: str = "",
        title_clean: str = "",
        author: str = "",
    ) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            if external_book_id:
                row = conn.execute(
                    "SELECT * FROM books WHERE source_platform = ? AND external_book_id = ? LIMIT 1",
                    (source_platform, external_book_id),
                ).fetchone()
                if row:
                    return dict(row)
            if isbn13:
                row = conn.execute("SELECT * FROM books WHERE isbn13 = ? LIMIT 1", (isbn13,)).fetchone()
                if row:
                    return dict(row)
            if title_clean:
                if author:
                    row = conn.execute(
                        "SELECT * FROM books WHERE title_clean = ? AND (author = ? OR author = '') LIMIT 1",
                        (title_clean, author),
                    ).fetchone()
                    if row:
                        return dict(row)
                row = conn.execute(
                    "SELECT * FROM books WHERE title_clean = ? LIMIT 1",
                    (title_clean,),
                ).fetchone()
                if row:
                    return dict(row)
        return None

    def upsert_book(self, data: dict[str, Any]) -> tuple[str, bool]:
        now = utc_now_iso()
        existing_id = data.get("id")
        incoming_meta = dict(data.get("metadata") or {})
        if "themes" in data and data["themes"] is not None:
            incoming_meta["themes"] = normalize_themes(data["themes"])
        elif "themes" in incoming_meta:
            incoming_meta["themes"] = normalize_themes(incoming_meta["themes"])
        if "research_markdown" in data and data["research_markdown"] is not None:
            incoming_meta["research_markdown"] = str(data["research_markdown"]).strip()

        with self.db.transaction() as conn:
            if existing_id:
                row = conn.execute("SELECT id, metadata_json FROM books WHERE id = ?", (existing_id,)).fetchone()
                if row:
                    prev_meta = _json_loads(row["metadata_json"], {})
                    new_meta = {**prev_meta, **incoming_meta}
                    conn.execute(
                        """
                        UPDATE books SET
                            title = COALESCE(NULLIF(?, ''), title),
                            title_clean = COALESCE(NULLIF(?, ''), title_clean),
                            author = COALESCE(NULLIF(?, ''), author),
                            translator = COALESCE(NULLIF(?, ''), translator),
                            publisher = COALESCE(NULLIF(?, ''), publisher),
                            publish_time = COALESCE(NULLIF(?, ''), publish_time),
                            isbn13 = COALESCE(NULLIF(?, ''), isbn13),
                            isbn10 = COALESCE(NULLIF(?, ''), isbn10),
                            cover_url = COALESCE(NULLIF(?, ''), cover_url),
                            intro = COALESCE(NULLIF(?, ''), intro),
                            progress_pct = COALESCE(?, progress_pct),
                            status = COALESCE(NULLIF(?, ''), status),
                            context_level = COALESCE(NULLIF(?, ''), context_level),
                            ebook_sha256 = COALESCE(NULLIF(?, ''), ebook_sha256),
                            overview_markdown = COALESCE(NULLIF(?, ''), overview_markdown),
                            conclusion_markdown = COALESCE(NULLIF(?, ''), conclusion_markdown),
                            metadata_json = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            data.get("title", ""),
                            data.get("title_clean", ""),
                            data.get("author", ""),
                            data.get("translator", ""),
                            data.get("publisher", ""),
                            data.get("publish_time", ""),
                            data.get("isbn13", ""),
                            data.get("isbn10", ""),
                            data.get("cover_url", ""),
                            data.get("intro", ""),
                            data.get("progress_pct"),
                            data.get("status", ""),
                            data.get("context_level", ""),
                            data.get("ebook_sha256", ""),
                            data.get("overview_markdown", ""),
                            data.get("conclusion_markdown", ""),
                            json.dumps(new_meta, ensure_ascii=False),
                            now,
                            existing_id,
                        ),
                    )
                    return existing_id, False

            book_id = existing_id or new_id("book")
            conn.execute(
                """
                INSERT INTO books (
                    id, title, title_clean, author, translator, publisher, publish_time,
                    isbn13, isbn10, cover_url, intro, source_platform, external_book_id,
                    progress_pct, status, context_level, ebook_sha256,
                    overview_markdown, conclusion_markdown, metadata_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    book_id,
                    data.get("title", "未命名书籍"),
                    data.get("title_clean") or data.get("title", "未命名书籍"),
                    data.get("author", ""),
                    data.get("translator", ""),
                    data.get("publisher", ""),
                    data.get("publish_time", ""),
                    data.get("isbn13", ""),
                    data.get("isbn10", ""),
                    data.get("cover_url", ""),
                    data.get("intro", ""),
                    data.get("source_platform", "universal"),
                    data.get("external_book_id", ""),
                    data.get("progress_pct"),
                    data.get("status", "reading"),
                    data.get("context_level", "L1"),
                    data.get("ebook_sha256", ""),
                    data.get("overview_markdown", ""),
                    data.get("conclusion_markdown", ""),
                    json.dumps(incoming_meta, ensure_ascii=False),
                    data.get("created_at") or now,
                    now,
                ),
            )
            return book_id, True

    def delete_book(self, book_id: str) -> bool:
        """兼容旧版插件的移出操作。已隐藏的书无需再次写入配置。"""
        book = self.get_book(book_id)
        if not book:
            return False
        paths = paths_for_home(self.db.db_path.parent)
        if not is_book_ignored(get_ignored_books(paths), book_id=book_id):
            add_ignored_book(paths, book_id=book_id, external_id=book["external_book_id"],
                             title=book["title_clean"] or book["title"], author=book["author"],
                             source_mode="library")
        return True

    def permanently_delete_book(self, book_id: str, *, confirm: bool = False) -> dict[str, int]:
        """在同一写事务中统计并删除该书和关联记录，保留独立的跨书成果。"""
        if confirm is not True:
            raise ValueError("彻底删除前请再次确认。")
        with self.db.transaction() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if not conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
                return {}
            counts = {"books": 1}
            for table in ("chapters", "evidence_items", "context_blocks", "synthesis_threads",
                          "dialogue_sessions", "idea_sparks", "evidence_fts", "threads_fts"):
                counts[table] = conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE book_id = ?", (book_id,)
                ).fetchone()[0]
            counts["dialogue_turns"] = conn.execute(
                "SELECT COUNT(*) FROM dialogue_turns WHERE session_id IN "
                "(SELECT id FROM dialogue_sessions WHERE book_id = ?)", (book_id,)
            ).fetchone()[0]
            counts["cross_links"] = conn.execute(
                "SELECT COUNT(*) FROM cross_links WHERE source_book_id = ? OR target_book_id = ?",
                (book_id, book_id),
            ).fetchone()[0]
            conn.execute("DELETE FROM evidence_fts WHERE book_id = ?", (book_id,))
            conn.execute("DELETE FROM threads_fts WHERE book_id = ?", (book_id,))
            counts["weread_review_checkpoints"] = conn.execute(
                "DELETE FROM weread_review_checkpoints WHERE external_book_id IN "
                "(SELECT external_book_id FROM books WHERE id = ? AND source_platform = 'weread_api')",
                (book_id,),
            ).rowcount
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            return counts

    def update_book_fields(self, book_id: str, **fields: Any) -> None:
        if not fields:
            return
        allowed = {
            "title", "title_clean", "author", "translator", "publisher", "publish_time",
            "isbn13", "isbn10", "cover_url", "intro", "progress_pct", "status",
            "context_level", "ebook_sha256", "overview_markdown", "conclusion_markdown",
            "metadata_json",
        }
        filtered = {k: v for k, v in fields.items() if k in allowed}
        if not filtered:
            return
        filtered["updated_at"] = utc_now_iso()
        assignments = ", ".join(f"{col} = ?" for col in filtered)
        values = list(filtered.values()) + [book_id]
        with self.db.transaction() as conn:
            conn.execute(f"UPDATE books SET {assignments} WHERE id = ?", values)

    # ---------- Chapters & Evidence ----------

    def replace_chapters(self, book_id: str, chapters: list[dict[str, Any]]) -> dict[str, str]:
        mapping: dict[str, str] = {}
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM chapters WHERE book_id = ?", (book_id,))
            for idx, item in enumerate(chapters):
                ch_id = new_id("ch")
                ch_uid = str(item.get("chapter_uid") or f"ch_{idx + 1}")
                conn.execute(
                    """
                    INSERT INTO chapters (id, book_id, chapter_uid, chapter_idx, title, level, word_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ch_id,
                        book_id,
                        ch_uid,
                        int(item.get("chapter_idx", idx + 1)),
                        str(item.get("title", "")),
                        int(item.get("level", 1)),
                        int(item.get("word_count", 0)),
                    ),
                )
                mapping[ch_uid] = ch_id
                if item.get("title"):
                    mapping[str(item["title"])] = ch_id
        return mapping

    def get_evidence_by_book(self, book_id: str, *, include_deleted: bool = False) -> list[dict[str, Any]]:
        clause = "" if include_deleted else "AND is_deleted = 0"
        with self.db.transaction() as conn:
            rows = conn.execute(
                f"SELECT * FROM evidence_items WHERE book_id = ? {clause} ORDER BY created_at ASC, id ASC",
                (book_id,),
            ).fetchall()
        return [self._hydrate_evidence(dict(r)) for r in rows]

    def get_evidence_by_ids(self, evidence_ids: list[str]) -> list[dict[str, Any]]:
        if not evidence_ids:
            return []
        placeholders = ",".join("?" for _ in evidence_ids)
        with self.db.transaction() as conn:
            rows = conn.execute(
                f"""
                SELECT e.*, b.title AS book_title, b.author AS book_author
                FROM evidence_items e
                JOIN books b ON b.id = e.book_id
                WHERE e.id IN ({placeholders})
                """,
                evidence_ids,
            ).fetchall()
        return [self._hydrate_evidence(dict(r)) for r in rows]

    def upsert_evidence_batch(
        self,
        book_id: str,
        items: list[dict[str, Any]],
        *,
        mark_missing_deleted: bool = False,
        kind_filter: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        added_ids: list[str] = []
        modified_ids: list[str] = []
        deleted_ids: list[str] = []
        changed_chapters: set[str] = set()

        with self.db.transaction() as conn:
            existing_rows = conn.execute(
                "SELECT id, source_uid, fingerprint, chapter_title, kind, is_deleted FROM evidence_items WHERE book_id = ?",
                (book_id,),
            ).fetchall()
            existing_by_uid = {row["source_uid"]: dict(row) for row in existing_rows}
            seen_uids: set[str] = set()

            for item in items:
                source_uid = str(item["source_uid"])
                seen_uids.add(source_uid)
                prev = existing_by_uid.get(source_uid)
                tokens = cjk_tokenize(
                    f"{item.get('chapter_title', '')} {item.get('quote_text', '')} {item.get('thought_text', '')}"
                )
                extra_json = json.dumps(item.get("extra") or {}, ensure_ascii=False)
                if prev is None:
                    ev_id = item.get("id") or new_id("ev")
                    conn.execute(
                        """
                        INSERT INTO evidence_items (
                            id, book_id, chapter_id, chapter_title, kind, source_uid,
                            quote_text, thought_text, location, created_at,
                            fingerprint, is_deleted, ambiguity_score, extra_json
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            ev_id,
                            book_id,
                            item.get("chapter_id"),
                            item.get("chapter_title", ""),
                            item.get("kind", "highlight"),
                            source_uid,
                            item.get("quote_text", ""),
                            item.get("thought_text", ""),
                            item.get("location", ""),
                            item.get("created_at") or now,
                            item["fingerprint"],
                            float(item.get("ambiguity_score", 0.0)),
                            extra_json,
                        ),
                    )
                    conn.execute(
                        "INSERT INTO evidence_fts (evidence_id, book_id, tokens) VALUES (?, ?, ?)",
                        (ev_id, book_id, tokens),
                    )
                    added_ids.append(ev_id)
                    if item.get("chapter_title"):
                        changed_chapters.add(str(item["chapter_title"]))
                elif prev["fingerprint"] != item["fingerprint"] or prev["is_deleted"]:
                    ev_id = prev["id"]
                    conn.execute(
                        """
                        UPDATE evidence_items SET
                            chapter_id = ?, chapter_title = ?, kind = ?,
                            quote_text = ?, thought_text = ?, location = ?,
                            fingerprint = ?, is_deleted = 0, ambiguity_score = ?, extra_json = ?
                        WHERE id = ?
                        """,
                        (
                            item.get("chapter_id"),
                            item.get("chapter_title", ""),
                            item.get("kind", "highlight"),
                            item.get("quote_text", ""),
                            item.get("thought_text", ""),
                            item.get("location", ""),
                            item["fingerprint"],
                            float(item.get("ambiguity_score", 0.0)),
                            extra_json,
                            ev_id,
                        ),
                    )
                    conn.execute("DELETE FROM evidence_fts WHERE evidence_id = ?", (ev_id,))
                    conn.execute(
                        "INSERT INTO evidence_fts (evidence_id, book_id, tokens) VALUES (?, ?, ?)",
                        (ev_id, book_id, tokens),
                    )
                    modified_ids.append(ev_id)
                    if item.get("chapter_title"):
                        changed_chapters.add(str(item["chapter_title"]))

            if mark_missing_deleted:
                for uid, prev in existing_by_uid.items():
                    if uid in seen_uids or prev["is_deleted"]:
                        continue
                    if kind_filter == "personal" and prev["kind"] == "crowd_highlight":
                        continue
                    if kind_filter == "crowd" and prev["kind"] != "crowd_highlight":
                        continue
                    conn.execute("UPDATE evidence_items SET is_deleted = 1 WHERE id = ?", (prev["id"],))
                    conn.execute("DELETE FROM evidence_fts WHERE evidence_id = ?", (prev["id"],))
                    deleted_ids.append(prev["id"])
                    if prev.get("chapter_title"):
                        changed_chapters.add(str(prev["chapter_title"]))

        return {
            "added_ids": added_ids,
            "modified_ids": modified_ids,
            "deleted_ids": deleted_ids,
            "changed_chapters": sorted(changed_chapters),
        }

    # ---------- Context Blocks ----------

    def add_context_block(
        self,
        *,
        book_id: str,
        context_level: str,
        content_text: str,
        evidence_id: str | None = None,
        source_label: str = "",
        source_url: str = "",
        match_score: float = 1.0,
    ) -> dict[str, Any]:
        ctx_id = new_id("ctx")
        now = utc_now_iso()
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO context_blocks (
                    id, book_id, evidence_id, context_level, source_label,
                    source_url, content_text, match_score, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ctx_id,
                    book_id,
                    evidence_id,
                    context_level,
                    source_label,
                    source_url,
                    content_text,
                    float(match_score),
                    now,
                ),
            )
            # 升级书籍的语境等级标记（L4 > L3 > L2 > L1）
            level_rank = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}
            short_level = context_level.split("_", 1)[0]
            if short_level in level_rank:
                row = conn.execute("SELECT context_level FROM books WHERE id = ?", (book_id,)).fetchone()
                current = row["context_level"] if row else "L1"
                if level_rank[short_level] > level_rank.get(current, 1):
                    conn.execute(
                        "UPDATE books SET context_level = ?, updated_at = ? WHERE id = ?",
                        (short_level, now, book_id),
                    )
        return {
            "id": ctx_id,
            "book_id": book_id,
            "evidence_id": evidence_id,
            "context_level": context_level,
            "source_label": source_label,
            "source_url": source_url,
            "content_text": content_text,
            "match_score": match_score,
            "created_at": now,
        }

    def list_context_blocks(self, book_id: str) -> list[dict[str, Any]]:
        with self.db.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM context_blocks WHERE book_id = ? ORDER BY created_at DESC",
                (book_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------- Synthesis Threads ----------

    def update_book_metadata(self, book_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        """增量更新 books.metadata_json 中的字段（如 themes / research_markdown）。"""
        if not patch:
            return self.get_book(book_id)
        now = utc_now_iso()
        with self.db.transaction() as conn:
            row = conn.execute("SELECT metadata_json FROM books WHERE id = ?", (book_id,)).fetchone()
            if not row:
                return None
            meta = _json_loads(row["metadata_json"], {})
            for key, value in patch.items():
                if key == "themes":
                    meta["themes"] = normalize_themes(value)
                elif key == "research_markdown":
                    meta["research_markdown"] = str(value or "").strip()
                else:
                    meta[key] = value
            conn.execute(
                "UPDATE books SET metadata_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(meta, ensure_ascii=False), now, book_id),
            )
        return self.get_book(book_id)

    def replace_threads(
        self,
        book_id: str,
        threads: list[dict[str, Any]],
        *,
        overview_markdown: str | None = None,
        conclusion_markdown: str | None = None,
        research_markdown: str | None = None,
        themes: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        now = utc_now_iso()
        saved: list[dict[str, Any]] = []
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM threads_fts WHERE book_id = ?", (book_id,))
            conn.execute("DELETE FROM synthesis_threads WHERE book_id = ?", (book_id,))
            for idx, item in enumerate(threads, start=1):
                tid = item.get("id") or new_id("th")
                ev_ids = list(item.get("evidence_ids") or [])
                ext_refs = list(item.get("external_refs") or [])
                title = str(item.get("title", f"思考主线 {idx}"))
                prose = str(item.get("prose_markdown", ""))
                tension = str(item.get("open_tension", ""))
                conn.execute(
                    """
                    INSERT INTO synthesis_threads (
                        id, book_id, order_no, title, evidence_ids_json,
                        prose_markdown, external_refs_json, open_tension, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tid,
                        book_id,
                        int(item.get("order_no", idx)),
                        title,
                        json.dumps(ev_ids, ensure_ascii=False),
                        prose,
                        json.dumps(ext_refs, ensure_ascii=False),
                        tension,
                        now,
                    ),
                )
                tokens = cjk_tokenize(f"{title} {prose} {tension}")
                conn.execute(
                    "INSERT INTO threads_fts (thread_id, book_id, tokens) VALUES (?, ?, ?)",
                    (tid, book_id, tokens),
                )
                saved.append(
                    {
                        "id": tid,
                        "book_id": book_id,
                        "order_no": int(item.get("order_no", idx)),
                        "title": title,
                        "evidence_ids": ev_ids,
                        "prose_markdown": prose,
                        "external_refs": ext_refs,
                        "open_tension": tension,
                        "updated_at": now,
                    }
                )
            updated_meta_json: str | None = None
            if research_markdown is not None or themes is not None:
                row = conn.execute("SELECT metadata_json FROM books WHERE id = ?", (book_id,)).fetchone()
                meta = _json_loads(row["metadata_json"], {}) if row else {}
                if research_markdown is not None:
                    meta["research_markdown"] = str(research_markdown).strip()
                if themes is not None:
                    meta["themes"] = normalize_themes(themes)
                updated_meta_json = json.dumps(meta, ensure_ascii=False)
            if (
                overview_markdown is not None
                or conclusion_markdown is not None
                or updated_meta_json is not None
            ):
                conn.execute(
                    """
                    UPDATE books SET
                        overview_markdown = COALESCE(?, overview_markdown),
                        conclusion_markdown = COALESCE(?, conclusion_markdown),
                        metadata_json = COALESCE(?, metadata_json),
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (overview_markdown, conclusion_markdown, updated_meta_json, now, book_id),
                )
        return saved

    # ---------- Dialogue & Idea Sparks ----------

    def create_dialogue_session(self, book_id: str, agenda: list[dict[str, Any]]) -> dict[str, Any]:
        sid = new_id("dlg")
        now = utc_now_iso()
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO dialogue_sessions (
                    id, book_id, status, agenda_json, active_topic_idx, current_stage, created_at, updated_at
                ) VALUES (?, ?, 'agenda', ?, 0, 'clarify', ?, ?)
                """,
                (sid, book_id, json.dumps(agenda, ensure_ascii=False), now, now),
            )
        return {
            "id": sid,
            "book_id": book_id,
            "status": "agenda",
            "agenda": agenda,
            "active_topic_idx": 0,
            "current_stage": "clarify",
            "turns": [],
            "created_at": now,
            "updated_at": now,
        }

    def get_dialogue_session(self, session_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM dialogue_sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                return None
            turns = [
                self._hydrate_turn(dict(r))
                for r in conn.execute(
                    "SELECT * FROM dialogue_turns WHERE session_id = ? ORDER BY created_at ASC, id ASC",
                    (session_id,),
                ).fetchall()
            ]
        session = dict(row)
        session["agenda"] = _json_loads(session.pop("agenda_json", "[]"), [])
        session["turns"] = turns
        return session

    def get_latest_dialogue_for_book(self, book_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT id FROM dialogue_sessions WHERE book_id = ? ORDER BY updated_at DESC LIMIT 1",
                (book_id,),
            ).fetchone()
        if not row:
            return None
        return self.get_dialogue_session(row["id"])

    def update_dialogue_session(
        self,
        session_id: str,
        *,
        status: str | None = None,
        agenda: list[dict[str, Any]] | None = None,
        active_topic_idx: int | None = None,
        current_stage: str | None = None,
    ) -> dict[str, Any] | None:
        now = utc_now_iso()
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM dialogue_sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                """
                UPDATE dialogue_sessions SET
                    status = COALESCE(?, status),
                    agenda_json = COALESCE(?, agenda_json),
                    active_topic_idx = COALESCE(?, active_topic_idx),
                    current_stage = COALESCE(?, current_stage),
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    json.dumps(agenda, ensure_ascii=False) if agenda is not None else None,
                    active_topic_idx,
                    current_stage,
                    now,
                    session_id,
                ),
            )
        return self.get_dialogue_session(session_id)

    def add_dialogue_turn(
        self,
        *,
        session_id: str,
        topic_idx: int,
        role: str,
        stage: str,
        content: str,
        cited_evidence_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        tid = new_id("turn")
        now = utc_now_iso()
        cited = list(cited_evidence_ids or [])
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO dialogue_turns (
                    id, session_id, topic_idx, role, stage, content, cited_evidence_ids_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (tid, session_id, topic_idx, role, stage, content, json.dumps(cited, ensure_ascii=False), now),
            )
            conn.execute("UPDATE dialogue_sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        return {
            "id": tid,
            "session_id": session_id,
            "topic_idx": topic_idx,
            "role": role,
            "stage": stage,
            "content": content,
            "cited_evidence_ids": cited,
            "created_at": now,
        }

    def add_idea_spark(
        self,
        *,
        book_id: str,
        content: str,
        session_id: str | None = None,
        related_evidence_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        sp_id = new_id("spk")
        now = utc_now_iso()
        rel = list(related_evidence_ids or [])
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO idea_sparks (
                    id, book_id, session_id, content, related_evidence_ids_json, status, created_at
                ) VALUES (?, ?, ?, ?, ?, 'parked', ?)
                """,
                (sp_id, book_id, session_id, content.strip(), json.dumps(rel, ensure_ascii=False), now),
            )
        return {
            "id": sp_id,
            "book_id": book_id,
            "session_id": session_id,
            "content": content.strip(),
            "related_evidence_ids": rel,
            "status": "parked",
            "created_at": now,
        }

    def update_idea_spark_status(self, spark_id: str, status: str) -> bool:
        with self.db.transaction() as conn:
            cur = conn.execute("UPDATE idea_sparks SET status = ? WHERE id = ?", (status, spark_id))
            return cur.rowcount > 0

    # ---------- Cross-Book Graph & Topic Cards ----------

    def upsert_cross_link(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        s_book = data["source_book_id"]
        t_book = data["target_book_id"]
        s_thread = data.get("source_thread_id")
        t_thread = data.get("target_thread_id")
        with self.db.transaction() as conn:
            existing = conn.execute(
                """
                SELECT id, status FROM cross_links
                WHERE (
                    source_book_id = ? AND target_book_id = ?
                    AND COALESCE(source_thread_id, '') = COALESCE(?, '')
                    AND COALESCE(target_thread_id, '') = COALESCE(?, '')
                ) OR (
                    source_book_id = ? AND target_book_id = ?
                    AND COALESCE(source_thread_id, '') = COALESCE(?, '')
                    AND COALESCE(target_thread_id, '') = COALESCE(?, '')
                )
                LIMIT 1
                """,
                (s_book, t_book, s_thread, t_thread, t_book, s_book, t_thread, s_thread),
            ).fetchone()
            shared_json = json.dumps(list(data.get("shared_terms") or []), ensure_ascii=False)
            if existing:
                link_id = existing["id"]
                status = data.get("status") or existing["status"]
                conn.execute(
                    """
                    UPDATE cross_links SET
                        relation_type = ?, rationale = ?, shared_terms_json = ?,
                        score = ?, status = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        data.get("relation_type", "complements"),
                        data.get("rationale", ""),
                        shared_json,
                        float(data.get("score", 0.0)),
                        status,
                        now,
                        link_id,
                    ),
                )
            else:
                link_id = data.get("id") or new_id("lnk")
                status = data.get("status", "candidate")
                conn.execute(
                    """
                    INSERT INTO cross_links (
                        id, source_book_id, source_thread_id, target_book_id, target_thread_id,
                        relation_type, rationale, shared_terms_json, score, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        link_id,
                        s_book,
                        s_thread,
                        t_book,
                        t_thread,
                        data.get("relation_type", "complements"),
                        data.get("rationale", ""),
                        shared_json,
                        float(data.get("score", 0.0)),
                        status,
                        now,
                        now,
                    ),
                )
        return self.get_cross_link(link_id) or {"id": link_id}

    def get_cross_link(self, link_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute(
                """
                SELECT
                    l.*,
                    sb.title AS source_book_title,
                    tb.title AS target_book_title,
                    st.title AS source_thread_title,
                    tt.title AS target_thread_title
                FROM cross_links l
                JOIN books sb ON sb.id = l.source_book_id
                JOIN books tb ON tb.id = l.target_book_id
                LEFT JOIN synthesis_threads st ON st.id = l.source_thread_id
                LEFT JOIN synthesis_threads tt ON tt.id = l.target_thread_id
                WHERE l.id = ?
                """,
                (link_id,),
            ).fetchone()
        return self._hydrate_cross_link(dict(row)) if row else None

    def list_cross_links(self, *, status: str | None = None) -> list[dict[str, Any]]:
        clause = "WHERE l.status = ?" if status else "WHERE l.status != 'dismissed'"
        params = (status,) if status else ()
        with self.db.transaction() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    l.*,
                    sb.title AS source_book_title,
                    tb.title AS target_book_title,
                    st.title AS source_thread_title,
                    tt.title AS target_thread_title
                FROM cross_links l
                JOIN books sb ON sb.id = l.source_book_id
                JOIN books tb ON tb.id = l.target_book_id
                LEFT JOIN synthesis_threads st ON st.id = l.source_thread_id
                LEFT JOIN synthesis_threads tt ON tt.id = l.target_thread_id
                {clause}
                ORDER BY l.score DESC, l.updated_at DESC
                """,
                params,
            ).fetchall()
        return [self._hydrate_cross_link(dict(r)) for r in rows]

    def update_cross_link_status(self, link_id: str, status: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE cross_links SET status = ?, updated_at = ? WHERE id = ?",
                (status, utc_now_iso(), link_id),
            )
        return self.get_cross_link(link_id)

    def create_topic_card(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        card_id = data.get("id") or new_id("top")
        base_slug = slugify_title(data.get("slug") or data.get("title", "专题"))
        with self.db.transaction() as conn:
            slug = base_slug
            suffix = 2
            while conn.execute("SELECT 1 FROM topic_cards WHERE slug = ? AND id != ?", (slug, card_id)).fetchone():
                slug = f"{base_slug}-{suffix}"
                suffix += 1
            conn.execute(
                """
                INSERT OR REPLACE INTO topic_cards (
                    id, slug, title, summary, body_markdown,
                    source_book_ids_json, cross_link_ids_json, open_tensions_json,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    card_id,
                    slug,
                    data["title"],
                    data.get("summary", ""),
                    data.get("body_markdown", ""),
                    json.dumps(list(data.get("source_book_ids") or []), ensure_ascii=False),
                    json.dumps(list(data.get("cross_link_ids") or []), ensure_ascii=False),
                    json.dumps(list(data.get("open_tensions") or []), ensure_ascii=False),
                    data.get("created_at") or now,
                    now,
                ),
            )
            for link_id in data.get("cross_link_ids") or []:
                conn.execute(
                    "UPDATE cross_links SET status = 'promoted', updated_at = ? WHERE id = ?",
                    (now, link_id),
                )
        return self.get_topic_card(card_id) or {"id": card_id}

    def list_topic_cards(self) -> list[dict[str, Any]]:
        with self.db.transaction() as conn:
            rows = conn.execute("SELECT * FROM topic_cards ORDER BY updated_at DESC").fetchall()
        return [self._hydrate_topic_card(dict(r)) for r in rows]

    def get_topic_card(self, card_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM topic_cards WHERE id = ?", (card_id,)).fetchone()
        return self._hydrate_topic_card(dict(row)) if row else None

    # ---------- Roundtables & Annual Checkups ----------

    def save_roundtable(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        rt_id = data.get("id") or new_id("rt")
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO roundtable_sessions (
                    id, question, participant_book_ids_json, evidence_pack_json,
                    rounds_json, synthesis_markdown, promoted_topic_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rt_id,
                    data["question"],
                    json.dumps(list(data.get("participant_book_ids") or []), ensure_ascii=False),
                    json.dumps(data.get("evidence_pack") or {}, ensure_ascii=False),
                    json.dumps(list(data.get("rounds") or []), ensure_ascii=False),
                    data.get("synthesis_markdown", ""),
                    data.get("promoted_topic_id"),
                    data.get("created_at") or now,
                    now,
                ),
            )
        return self.get_roundtable(rt_id) or {"id": rt_id}

    def list_roundtables(self) -> list[dict[str, Any]]:
        with self.db.transaction() as conn:
            rows = conn.execute("SELECT * FROM roundtable_sessions ORDER BY updated_at DESC").fetchall()
        return [self._hydrate_roundtable(dict(r)) for r in rows]

    def get_roundtable(self, rt_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM roundtable_sessions WHERE id = ?", (rt_id,)).fetchone()
        return self._hydrate_roundtable(dict(row)) if row else None

    def save_annual_checkup(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        ck_id = data.get("id") or new_id("chk")
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO annual_checkups (
                    id, period_label, date_from, date_to,
                    book_count, evidence_count, report_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ck_id,
                    data["period_label"],
                    data.get("date_from", ""),
                    data.get("date_to", ""),
                    int(data.get("book_count", 0)),
                    int(data.get("evidence_count", 0)),
                    json.dumps(data.get("report") or {}, ensure_ascii=False),
                    data.get("created_at") or now,
                ),
            )
        return self.get_annual_checkup(ck_id) or {"id": ck_id}

    def list_annual_checkups(self) -> list[dict[str, Any]]:
        with self.db.transaction() as conn:
            rows = conn.execute("SELECT * FROM annual_checkups ORDER BY created_at DESC").fetchall()
        return [self._hydrate_checkup(dict(r)) for r in rows]

    def get_annual_checkup(self, ck_id: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM annual_checkups WHERE id = ?", (ck_id,)).fetchone()
        return self._hydrate_checkup(dict(row)) if row else None

    # ---------- Hydration helpers ----------

    @staticmethod
    def _hydrate_evidence(item: dict[str, Any]) -> dict[str, Any]:
        item["extra"] = _json_loads(item.pop("extra_json", "{}"), {})
        item["is_deleted"] = bool(item.get("is_deleted"))
        return item

    @staticmethod
    def _hydrate_thread(item: dict[str, Any]) -> dict[str, Any]:
        item["evidence_ids"] = _json_loads(item.pop("evidence_ids_json", "[]"), [])
        item["external_refs"] = _json_loads(item.pop("external_refs_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_turn(item: dict[str, Any]) -> dict[str, Any]:
        item["cited_evidence_ids"] = _json_loads(item.pop("cited_evidence_ids_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_spark(item: dict[str, Any]) -> dict[str, Any]:
        item["related_evidence_ids"] = _json_loads(item.pop("related_evidence_ids_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_cross_link(item: dict[str, Any]) -> dict[str, Any]:
        item["shared_terms"] = _json_loads(item.pop("shared_terms_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_topic_card(item: dict[str, Any]) -> dict[str, Any]:
        item["source_book_ids"] = _json_loads(item.pop("source_book_ids_json", "[]"), [])
        item["cross_link_ids"] = _json_loads(item.pop("cross_link_ids_json", "[]"), [])
        item["open_tensions"] = _json_loads(item.pop("open_tensions_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_roundtable(item: dict[str, Any]) -> dict[str, Any]:
        item["participant_book_ids"] = _json_loads(item.pop("participant_book_ids_json", "[]"), [])
        item["evidence_pack"] = _json_loads(item.pop("evidence_pack_json", "{}"), {})
        item["rounds"] = _json_loads(item.pop("rounds_json", "[]"), [])
        return item

    @staticmethod
    def _hydrate_checkup(item: dict[str, Any]) -> dict[str, Any]:
        item["report"] = _json_loads(item.pop("report_json", "{}"), {})
        return item
