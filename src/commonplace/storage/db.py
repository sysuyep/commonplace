"""SQLite 12 表 + FTS5 检索初始化与连接管理（WAL 模式）。"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS weread_review_checkpoints (
    external_book_id TEXT PRIMARY KEY,
    checkpoint_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS export_checkpoints (
    scope_key TEXT PRIMARY KEY,
    target TEXT NOT NULL,
    book_id TEXT NOT NULL DEFAULT '',
    checkpoint_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS books (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    title_clean TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    translator TEXT NOT NULL DEFAULT '',
    publisher TEXT NOT NULL DEFAULT '',
    publish_time TEXT NOT NULL DEFAULT '',
    isbn13 TEXT NOT NULL DEFAULT '',
    isbn10 TEXT NOT NULL DEFAULT '',
    cover_url TEXT NOT NULL DEFAULT '',
    intro TEXT NOT NULL DEFAULT '',
    source_platform TEXT NOT NULL DEFAULT 'universal',
    external_book_id TEXT NOT NULL DEFAULT '',
    progress_pct INTEGER,
    status TEXT NOT NULL DEFAULT 'reading',
    context_level TEXT NOT NULL DEFAULT 'L1',
    ebook_sha256 TEXT NOT NULL DEFAULT '',
    overview_markdown TEXT NOT NULL DEFAULT '',
    conclusion_markdown TEXT NOT NULL DEFAULT '',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_books_platform_ext
    ON books (source_platform, external_book_id);
CREATE INDEX IF NOT EXISTS idx_books_isbn13
    ON books (isbn13);
CREATE INDEX IF NOT EXISTS idx_books_title_clean
    ON books (title_clean);

CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_uid TEXT NOT NULL DEFAULT '',
    chapter_idx INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    word_count INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_chapters_book
    ON chapters (book_id, chapter_idx);

CREATE TABLE IF NOT EXISTS evidence_items (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_id TEXT REFERENCES chapters(id) ON DELETE SET NULL,
    chapter_title TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'highlight',
    source_uid TEXT NOT NULL,
    quote_text TEXT NOT NULL DEFAULT '',
    thought_text TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    ambiguity_score REAL NOT NULL DEFAULT 0.0,
    extra_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(book_id, source_uid)
);

CREATE INDEX IF NOT EXISTS idx_evidence_book_kind
    ON evidence_items (book_id, kind, is_deleted);
CREATE INDEX IF NOT EXISTS idx_evidence_created
    ON evidence_items (created_at);

CREATE TABLE IF NOT EXISTS context_blocks (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    evidence_id TEXT REFERENCES evidence_items(id) ON DELETE CASCADE,
    context_level TEXT NOT NULL,
    source_label TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    content_text TEXT NOT NULL,
    match_score REAL NOT NULL DEFAULT 1.0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_context_book
    ON context_blocks (book_id, context_level);
CREATE INDEX IF NOT EXISTS idx_context_evidence
    ON context_blocks (evidence_id);

CREATE TABLE IF NOT EXISTS synthesis_threads (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    order_no INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    prose_markdown TEXT NOT NULL DEFAULT '',
    external_refs_json TEXT NOT NULL DEFAULT '[]',
    open_tension TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_threads_book
    ON synthesis_threads (book_id, order_no);

CREATE TABLE IF NOT EXISTS dialogue_sessions (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'overview',
    agenda_json TEXT NOT NULL DEFAULT '[]',
    active_topic_idx INTEGER NOT NULL DEFAULT 0,
    current_stage TEXT NOT NULL DEFAULT 'clarify',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_dialogue_book
    ON dialogue_sessions (book_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS dialogue_turns (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES dialogue_sessions(id) ON DELETE CASCADE,
    topic_idx INTEGER NOT NULL DEFAULT 0,
    role TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'clarify',
    content TEXT NOT NULL,
    cited_evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_turns_session
    ON dialogue_turns (session_id, created_at);

CREATE TABLE IF NOT EXISTS idea_sparks (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    session_id TEXT REFERENCES dialogue_sessions(id) ON DELETE SET NULL,
    content TEXT NOT NULL,
    related_evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'parked',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sparks_book
    ON idea_sparks (book_id, status);

CREATE TABLE IF NOT EXISTS cross_links (
    id TEXT PRIMARY KEY,
    source_book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    source_thread_id TEXT REFERENCES synthesis_threads(id) ON DELETE SET NULL,
    target_book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    target_thread_id TEXT REFERENCES synthesis_threads(id) ON DELETE SET NULL,
    relation_type TEXT NOT NULL DEFAULT 'complements',
    rationale TEXT NOT NULL DEFAULT '',
    shared_terms_json TEXT NOT NULL DEFAULT '[]',
    score REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'candidate',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cross_links_books
    ON cross_links (source_book_id, target_book_id);
CREATE INDEX IF NOT EXISTS idx_cross_links_status
    ON cross_links (status);

CREATE TABLE IF NOT EXISTS topic_cards (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    body_markdown TEXT NOT NULL DEFAULT '',
    source_book_ids_json TEXT NOT NULL DEFAULT '[]',
    cross_link_ids_json TEXT NOT NULL DEFAULT '[]',
    open_tensions_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS roundtable_sessions (
    id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    participant_book_ids_json TEXT NOT NULL DEFAULT '[]',
    evidence_pack_json TEXT NOT NULL DEFAULT '{}',
    rounds_json TEXT NOT NULL DEFAULT '[]',
    synthesis_markdown TEXT NOT NULL DEFAULT '',
    promoted_topic_id TEXT REFERENCES topic_cards(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS annual_checkups (
    id TEXT PRIMARY KEY,
    period_label TEXT NOT NULL,
    date_from TEXT NOT NULL DEFAULT '',
    date_to TEXT NOT NULL DEFAULT '',
    book_count INTEGER NOT NULL DEFAULT 0,
    evidence_count INTEGER NOT NULL DEFAULT 0,
    report_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS evidence_fts USING fts5(
    evidence_id UNINDEXED,
    book_id UNINDEXED,
    tokens,
    tokenize='unicode61'
);

CREATE VIRTUAL TABLE IF NOT EXISTS threads_fts USING fts5(
    thread_id UNINDEXED,
    book_id UNINDEXED,
    tokens,
    tokenize='unicode61'
);
"""


class Database:
    """封装本地 SQLite 连接与初始化。"""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize(self) -> None:
        with self.transaction() as conn:
            conn.executescript(SCHEMA_SQL)
            self._ensure_cross_links_uniqueness(conn)

    @staticmethod
    def _ensure_cross_links_uniqueness(conn: sqlite3.Connection) -> None:
        """去重规范化后的重复跨书关联，并建立无向唯一索引避免重复插入。"""
        rows = conn.execute(
            """
            SELECT id, source_book_id, source_thread_id, target_book_id, target_thread_id,
                   status, score, updated_at
            FROM cross_links
            ORDER BY
                CASE status
                    WHEN 'promoted' THEN 4
                    WHEN 'confirmed' THEN 3
                    WHEN 'candidate' THEN 2
                    ELSE 1
                END DESC,
                score DESC,
                updated_at DESC,
                id ASC
            """
        ).fetchall()
        seen: set[tuple[str, str, str, str]] = set()
        duplicate_ids: list[str] = []
        for row in rows:
            left = (str(row["source_book_id"]), str(row["source_thread_id"] or ""))
            right = (str(row["target_book_id"]), str(row["target_thread_id"] or ""))
            pair = (left[0], left[1], right[0], right[1]) if left <= right else (right[0], right[1], left[0], left[1])
            if pair in seen:
                duplicate_ids.append(str(row["id"]))
            else:
                seen.add(pair)
        if duplicate_ids:
            placeholders = ",".join("?" for _ in duplicate_ids)
            conn.execute(f"DELETE FROM cross_links WHERE id IN ({placeholders})", duplicate_ids)
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_cross_links_unique_pair
            ON cross_links (
                CASE WHEN source_book_id < target_book_id
                     OR (source_book_id = target_book_id AND COALESCE(source_thread_id, '') <= COALESCE(target_thread_id, ''))
                THEN source_book_id ELSE target_book_id END,
                CASE WHEN source_book_id < target_book_id
                     OR (source_book_id = target_book_id AND COALESCE(source_thread_id, '') <= COALESCE(target_thread_id, ''))
                THEN COALESCE(source_thread_id, '') ELSE COALESCE(target_thread_id, '') END,
                CASE WHEN source_book_id < target_book_id
                     OR (source_book_id = target_book_id AND COALESCE(source_thread_id, '') <= COALESCE(target_thread_id, ''))
                THEN target_book_id ELSE source_book_id END,
                CASE WHEN source_book_id < target_book_id
                     OR (source_book_id = target_book_id AND COALESCE(source_thread_id, '') <= COALESCE(target_thread_id, ''))
                THEN COALESCE(target_thread_id, '') ELSE COALESCE(source_thread_id, '') END
            )
            """
        )

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
