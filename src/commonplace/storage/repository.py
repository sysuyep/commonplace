"""统一数据仓库访问层：封装全部 12 张业务表与 FTS5 同步。"""

from __future__ import annotations

import json
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from ..config import add_ignored_book, get_ignored_books, is_book_ignored, paths_for_home
from .db import Database
from .search import cjk_tokenize

_AUTHOR_NATIONALITY_RE = re.compile(r"[\[【\(（][^\]】\)）]{1,10}[\]】\)）]\s*")
_AUTHOR_ROLE_SUFFIX_RE = re.compile(r"(?:等)?\s*(?:著|编著|编|译|主编|整理|合著|口述)$")
_GENERIC_CHAPTER_UID_RE = re.compile(
    r"^(?:auto|ch|wrtxt_ch|dedao_ch|khtml_ch|ab_ch|uni_ch)_\d+$",
    re.IGNORECASE,
)
_LEGACY_BARE_HASH_RE = re.compile(r"^[0-9a-f]{16}$")
_LEGACY_UID_PREFIXES: tuple[tuple[str, str], ...] = (
    ("kclip_note:", "kclip_note"),
    ("kclip:", "kclip"),
    ("khtml:", "khtml"),
    ("kcsv:", "kcsv"),
    ("wrtxt:", "wrtxt"),
    ("dedao:", "dedao"),
    ("abtxt:", "abtxt"),
    ("ab:", "ab"),
    ("rw:", "rw"),
    ("uni:", "uni"),
)
_DEFAULT_PLACEHOLDER_CHAPTERS = {
    "",
    "未分章节",
    "kindle 剪贴集",
    "kindle 笔记",
    "apple books 摘录",
    "readwise 摘录",
    "摘录正文",
    "全书点评",
}
_PLATFORM_UID_FAMILIES: dict[str, set[str]] = {
    "kindle_clippings": {"kclip", "kclip_note"},
    "kindle_html": {"khtml"},
    "kindle_csv": {"kcsv"},
    "weread_text": {"wrtxt"},
    "weread_api": {"weread_api"},
    "dedao": {"dedao"},
    "apple_books": {"ab", "abtxt"},
    "readwise_csv": {"rw"},
    "universal": {"uni"},
}
_BARE_HASH_COMPATIBLE_FAMILIES = {"wrtxt", "dedao", "uni"}


def _canonical_evidence_platform(raw: Any) -> str:
    plat = str(raw or "").strip().lower()
    if plat in {"readwise", "readwise_csv"}:
        return "readwise_csv"
    if plat in {"weread", "weread_text"}:
        return "weread_text"
    return plat


def _normalize_evidence_text(raw: Any) -> str:
    text = unicodedata.normalize("NFKC", str(raw or "")).strip()
    return re.sub(r"\s+", " ", text)


def _evidence_uid_family(source_uid: str, platform: str = "") -> tuple[str, bool]:
    """返回 (来源前缀家族, 是否为旧版自动哈希编号)。"""
    uid = str(source_uid or "").strip()
    for prefix, family in _LEGACY_UID_PREFIXES:
        if uid.startswith(prefix):
            return family, True
    if uid.startswith(("highlight:", "thought:")):
        return "weread_api", False
    if uid.startswith("crowd:"):
        return "crowd", False
    if _LEGACY_BARE_HASH_RE.fullmatch(uid):
        return "legacy_bare_hash", True
    canon_plat = _canonical_evidence_platform(platform)
    if canon_plat == "readwise_csv":
        return "rw", False
    if canon_plat == "dedao":
        return "dedao", False
    if canon_plat == "apple_books":
        return "ab", False
    return "", False


def _evidence_sources_compatible(
    item: dict[str, Any],
    prev: dict[str, Any],
    *,
    batch_platform: str | None = None,
) -> bool:
    """校验新旧记录是否属于同一来源家族，避免跨平台误认领。"""
    in_kind = str(item.get("kind") or "highlight")
    prev_kind = str(prev.get("kind") or "highlight")
    if (in_kind == "crowd_highlight") != (prev_kind == "crowd_highlight"):
        return False

    in_extra = item.get("extra") if isinstance(item.get("extra"), dict) else {}
    prev_extra = _json_loads(prev.get("extra_json"), {})
    in_plat = _canonical_evidence_platform(in_extra.get("source_platform") or batch_platform)
    prev_plat = _canonical_evidence_platform(prev_extra.get("source_platform"))
    if in_plat and prev_plat and in_plat != prev_plat:
        return False

    in_uid = str(item.get("source_uid") or "").strip()
    prev_uid = str(prev.get("source_uid") or "").strip()
    in_fam, _ = _evidence_uid_family(in_uid, in_plat)
    prev_fam, prev_is_hash = _evidence_uid_family(prev_uid, prev_plat)
    if not in_fam or in_fam in {"weread_api", "crowd"}:
        return False
    if not prev_is_hash:
        return False
    if prev_fam == in_fam:
        return True
    if prev_fam == "legacy_bare_hash" and in_fam in _BARE_HASH_COMPATIBLE_FAMILIES:
        return True
    return False


def normalize_author(raw: Any) -> str:
    """将作者名归一化用于同名异书判别（去国籍括号、常见角色后缀与多余空白）。"""
    text = unicodedata.normalize("NFKC", str(raw or "")).strip()
    if not text or text in {"佚名", "未知", "Unknown", "unknown"}:
        return ""
    text = re.sub(r"^(?:作者|著)[:：\s]+", "", text).strip()
    text = _AUTHOR_NATIONALITY_RE.sub("", text).strip()
    text = _AUTHOR_ROLE_SUFFIX_RE.sub("", text).strip()
    text = re.sub(r"[·•・]+", "·", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text.casefold()


def _normalize_key_text(raw: Any) -> str:
    text = unicodedata.normalize("NFKC", str(raw or "")).strip()
    return re.sub(r"\s+", " ", text).casefold()


def _isbn_conflicts(
    existing: dict[str, Any],
    *,
    isbn13: str = "",
    isbn10: str = "",
) -> bool:
    ex13 = str(existing.get("isbn13") or "").strip()
    ex10 = str(existing.get("isbn10") or "").strip()
    in13 = str(isbn13 or "").strip()
    in10 = str(isbn10 or "").strip()
    if in13 and ex13 and in13 != ex13:
        return True
    if in10 and ex10 and in10 != ex10:
        return True
    return False


def _author_conflicts(existing: dict[str, Any], author: str) -> bool:
    ex_norm = normalize_author(existing.get("author"))
    in_norm = normalize_author(author)
    return bool(ex_norm and in_norm and ex_norm != in_norm)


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


def summarize_book_context_coverage(
    evidence: list[dict[str, Any]],
    context_blocks: list[dict[str, Any]],
    *,
    metadata: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """按条目计算语境覆盖状态并汇总书级覆盖统计，避免将单条补录或部分对齐夸大为全书已对齐。"""
    blocks_by_ev: dict[str, list[dict[str, Any]]] = {}
    book_level_count = 0
    for block in context_blocks:
        eid = str(block.get("evidence_id") or "").strip()
        if eid:
            blocks_by_ev.setdefault(eid, []).append(block)
        else:
            book_level_count += 1

    enriched: list[dict[str, Any]] = []
    covered_count = 0
    fulltext_count = 0
    snippet_count = 0
    paper_count = 0

    for item in evidence:
        ev = dict(item)
        linked = blocks_by_ev.get(str(ev.get("id") or ""), [])
        levels = sorted({str(b.get("context_level") or "") for b in linked if b.get("context_level")})
        sources = list(
            dict.fromkeys(
                str(b.get("source_label") or "").strip()
                for b in linked
                if str(b.get("source_label") or "").strip()
            )
        )
        has_context = bool(linked)
        if "L3_fulltext" in levels:
            ctx_status = "fulltext_aligned"
            basis_note = "已对齐本地电子书原文前后文"
            fulltext_count += 1
        elif "L4_photo_voice" in levels:
            ctx_status = "paper_captured"
            basis_note = "已补充纸质书拍照或手工摘录前后文"
            paper_count += 1
        elif "L2_snippet" in levels:
            ctx_status = "snippet_patched"
            basis_note = "已补充局部前后文片段"
            snippet_count += 1
        elif "L1_public" in levels:
            ctx_status = "public_context"
            basis_note = "仅有公开书目辅助信息，缺少原文前后文"
        else:
            ctx_status = "limited_evidence"
            basis_note = "缺少原文前后文，当前仅依据划线本身（依据有限）"

        if has_context:
            covered_count += 1

        ev["has_context"] = has_context
        ev["context_levels"] = levels
        ev["context_sources"] = sources
        ev["context_status"] = ctx_status
        ev["limited_evidence"] = not has_context
        ev["basis_note"] = basis_note
        enriched.append(ev)

    total = len(enriched)
    uncovered = total - covered_count
    coverage_rate = round(covered_count / total, 4) if total else 0.0
    fulltext_rate = round(fulltext_count / total, 4) if total else 0.0
    meta = metadata or {}
    edition_status = str(
        meta.get("edition_status") or ("confirmed" if fulltext_count > 0 else "no_fulltext")
    )

    if total == 0:
        coverage_status = "empty"
        summary_text = "当前尚无个人划线记录。"
    elif fulltext_count == total:
        coverage_status = "full"
        summary_text = f"全部 {total} 条个人划线均已完成全文语境对齐。"
    elif covered_count == total:
        coverage_status = "full"
        summary_text = (
            f"全部 {total} 条个人划线均有语境支撑（其中全文对齐 {fulltext_count} 条，"
            f"局部或纸书补录 {snippet_count + paper_count} 条）。"
        )
    elif fulltext_count > 0:
        coverage_status = "partial"
        summary_text = (
            f"已完成部分全文语境对齐（{covered_count}/{total} 条有语境支撑，其中全文对齐 {fulltext_count} 条；"
            f"其余 {uncovered} 条缺少原文前后文，依据有限）。"
        )
    elif covered_count > 0:
        coverage_status = "partial"
        summary_text = (
            f"已有 {covered_count}/{total} 条个人划线补充了局部或纸书语境，尚未完成全书全文对齐；"
            f"其余 {uncovered} 条缺少原文前后文，依据有限。"
        )
    elif book_level_count > 0:
        coverage_status = "partial"
        summary_text = (
            f"已有 {book_level_count} 条书级补充语境，尚无逐条划线全文对齐（{total} 条划线缺少对应前后文，依据有限）。"
        )
    else:
        coverage_status = "none"
        summary_text = f"仅依据书目目录、个人划线与公开信息（{total} 条划线均缺少原文前后文，依据有限）。"

    summary = {
        "total_evidence": total,
        "covered_count": covered_count,
        "fulltext_covered_count": fulltext_count,
        "snippet_covered_count": snippet_count,
        "paper_covered_count": paper_count,
        "book_level_context_count": book_level_count,
        "uncovered_count": uncovered,
        "coverage_rate": coverage_rate,
        "fulltext_coverage_rate": fulltext_rate,
        "coverage_status": coverage_status,
        "has_fulltext": fulltext_count > 0,
        "edition_status": edition_status,
        "summary_text": summary_text,
    }
    return enriched, summary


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

    def get_export_checkpoint(self, scope_key: str) -> dict[str, Any] | None:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT checkpoint_json FROM export_checkpoints WHERE scope_key = ?",
                (scope_key,),
            ).fetchone()
        return _json_loads(row[0], None) if row else None

    def save_export_checkpoint(
        self,
        scope_key: str,
        *,
        target: str,
        book_id: str,
        checkpoint: dict[str, Any] | None,
    ) -> None:
        with self.db.transaction() as conn:
            if checkpoint is None:
                conn.execute("DELETE FROM export_checkpoints WHERE scope_key = ?", (scope_key,))
            else:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO export_checkpoints (scope_key, target, book_id, checkpoint_json, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (scope_key, target, book_id, json.dumps(checkpoint, ensure_ascii=False), utc_now_iso()),
                )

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
        enriched_evidence, context_coverage = summarize_book_context_coverage(
            evidence,
            contexts,
            metadata=meta,
        )
        book["chapters"] = chapters
        book["evidence"] = enriched_evidence
        book["crowd_evidence"] = crowd_evidence
        book["context_blocks"] = contexts
        book["context_coverage"] = context_coverage
        book["threads"] = threads
        book["sparks"] = sparks
        book["evidence_count"] = len(enriched_evidence)
        book["crowd_count"] = len(crowd_evidence)
        book["thread_count"] = len(threads)
        return book

    def find_book_by_identity(
        self,
        *,
        source_platform: str,
        external_book_id: str,
        isbn13: str = "",
        isbn10: str = "",
        title_clean: str = "",
        author: str = "",
    ) -> dict[str, Any] | None:
        """
        按严格身份优先级匹配已有书目：
        1) 同平台外部编号（ISBN 不冲突）；
        2) 相同 ISBN-13 / ISBN-10；
        3) 清理后书名一致且作者兼容（同作者，或一方作者为空且无歧义），同时 ISBN 不冲突。
        当 ISBN 冲突或双方均有非空作者且归一化后不同时，绝不回退到仅按书名合并。
        """
        in_isbn13 = str(isbn13 or "").strip()
        in_isbn10 = str(isbn10 or "").strip()
        in_author_norm = normalize_author(author)
        with self.db.transaction() as conn:
            if external_book_id:
                row = conn.execute(
                    "SELECT * FROM books WHERE source_platform = ? AND external_book_id = ? LIMIT 1",
                    (source_platform, external_book_id),
                ).fetchone()
                if row:
                    cand = dict(row)
                    if not _isbn_conflicts(cand, isbn13=in_isbn13, isbn10=in_isbn10) and not _author_conflicts(cand, author):
                        return cand
            if in_isbn13:
                row = conn.execute("SELECT * FROM books WHERE isbn13 = ? LIMIT 1", (in_isbn13,)).fetchone()
                if row:
                    return dict(row)
            if in_isbn10:
                row = conn.execute("SELECT * FROM books WHERE isbn10 = ? LIMIT 1", (in_isbn10,)).fetchone()
                if row:
                    return dict(row)
            if title_clean:
                rows = conn.execute(
                    "SELECT * FROM books WHERE title_clean = ? ORDER BY updated_at DESC",
                    (title_clean,),
                ).fetchall()
                candidates = [dict(r) for r in rows]
                if not candidates:
                    return None
                if in_author_norm:
                    # 优先精确匹配归一化作者一致的书目
                    for cand in candidates:
                        if _isbn_conflicts(cand, isbn13=in_isbn13, isbn10=in_isbn10):
                            continue
                        ex_norm = normalize_author(cand.get("author"))
                        if ex_norm and ex_norm == in_author_norm:
                            return cand
                    # 其次允许匹配作者为空的既有记录（同书补全作者），仍要求 ISBN 不冲突
                    for cand in candidates:
                        if _isbn_conflicts(cand, isbn13=in_isbn13, isbn10=in_isbn10):
                            continue
                        if not normalize_author(cand.get("author")):
                            return cand
                    return None
                # 来稿作者为空：过滤掉 ISBN 冲突项后，仅在无多作者歧义时合并
                non_conflicting = [
                    cand for cand in candidates if not _isbn_conflicts(cand, isbn13=in_isbn13, isbn10=in_isbn10)
                ]
                if not non_conflicting:
                    return None
                distinct_authors = {normalize_author(c.get("author")) for c in non_conflicting if normalize_author(c.get("author"))}
                if len(distinct_authors) > 1:
                    return None
                return non_conflicting[0]
        return None

    def detect_book_identity_conflicts(
        self,
        *,
        title_clean: str,
        author: str = "",
        isbn13: str = "",
        isbn10: str = "",
    ) -> tuple[str, list[dict[str, Any]]]:
        """当未匹配到既有书目时，检测是否存在同名异书（ISBN 冲突、作者不同或同名多作者歧义）。"""
        if not title_clean:
            return "", []
        with self.db.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM books WHERE title_clean = ? ORDER BY updated_at DESC",
                (title_clean,),
            ).fetchall()
        candidates = [dict(r) for r in rows]
        if not candidates:
            return "", []
        isbn_hits = [c for c in candidates if _isbn_conflicts(c, isbn13=isbn13, isbn10=isbn10)]
        if isbn_hits:
            return "isbn_conflict", isbn_hits
        author_hits = [c for c in candidates if _author_conflicts(c, author)]
        if author_hits:
            return "author_conflict", author_hits
        if not normalize_author(author) and len(candidates) >= 2:
            distinct_authors = {normalize_author(c.get("author")) for c in candidates if normalize_author(c.get("author"))}
            if len(distinct_authors) > 1:
                return "ambiguous_title", candidates
        return "", []

    def has_external_book_id(self, source_platform: str, external_book_id: str) -> bool:
        if not external_book_id:
            return False
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT 1 FROM books WHERE source_platform = ? AND external_book_id = ? LIMIT 1",
                (source_platform, external_book_id),
            ).fetchone()
        return row is not None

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

    def merge_chapters(self, book_id: str, chapters: list[dict[str, Any]]) -> dict[str, str]:
        """非破坏性合并章节目录：保留原书未在本次出现的章节，原地更新匹配章节，追加新章节。"""
        mapping: dict[str, str] = {}
        with self.db.transaction() as conn:
            existing_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM chapters WHERE book_id = ? ORDER BY chapter_idx ASC, id ASC",
                    (book_id,),
                ).fetchall()
            ]
            by_title: dict[str, dict[str, Any]] = {}
            by_uid: dict[str, dict[str, Any]] = {}
            max_idx = 0
            for row in existing_rows:
                ch_id = str(row["id"])
                uid = str(row.get("chapter_uid") or "").strip()
                title = str(row.get("title") or "").strip()
                max_idx = max(max_idx, int(row.get("chapter_idx") or 0))
                if uid:
                    mapping[uid] = ch_id
                    by_uid[uid] = row
                if title:
                    mapping[title] = ch_id
                    by_title[_normalize_key_text(title)] = row

            had_existing = bool(existing_rows)
            for idx, item in enumerate(chapters, start=1):
                in_uid = str(item.get("chapter_uid") or f"ch_{idx}").strip()
                in_title = str(item.get("title") or "").strip()
                in_title_key = _normalize_key_text(in_title)
                in_level = int(item.get("level", 1))
                in_words = int(item.get("word_count", 0))
                in_idx = int(item.get("chapter_idx", idx))

                matched: dict[str, Any] | None = None
                if in_title_key and in_title_key in by_title:
                    matched = by_title[in_title_key]
                elif in_uid and in_uid in by_uid:
                    cand = by_uid[in_uid]
                    cand_title_key = _normalize_key_text(cand.get("title"))
                    is_generic = bool(_GENERIC_CHAPTER_UID_RE.match(in_uid))
                    if not is_generic or not cand_title_key or not in_title_key or cand_title_key == in_title_key:
                        matched = cand

                if matched is not None:
                    ch_id = str(matched["id"])
                    merged_title = str(matched.get("title") or "").strip() or in_title
                    merged_words = max(int(matched.get("word_count") or 0), in_words)
                    merged_level = int(matched.get("level") or in_level or 1)
                    conn.execute(
                        """
                        UPDATE chapters SET
                            title = ?, level = ?, word_count = ?
                        WHERE id = ? AND book_id = ?
                        """,
                        (merged_title, merged_level, merged_words, ch_id, book_id),
                    )
                    matched["title"] = merged_title
                    matched["word_count"] = merged_words
                    matched["level"] = merged_level
                else:
                    ch_id = new_id("ch")
                    assigned_idx = (max_idx + 1) if had_existing else in_idx
                    max_idx = max(max_idx, assigned_idx)
                    conn.execute(
                        """
                        INSERT INTO chapters (id, book_id, chapter_uid, chapter_idx, title, level, word_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (ch_id, book_id, in_uid, assigned_idx, in_title, in_level, in_words),
                    )
                    created = {
                        "id": ch_id,
                        "book_id": book_id,
                        "chapter_uid": in_uid,
                        "chapter_idx": assigned_idx,
                        "title": in_title,
                        "level": in_level,
                        "word_count": in_words,
                    }
                    if in_uid:
                        by_uid[in_uid] = created
                    if in_title_key:
                        by_title[in_title_key] = created

                if in_uid:
                    mapping[in_uid] = ch_id
                if in_title:
                    mapping[in_title] = ch_id
        return mapping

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
        source_platform: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        added_ids: list[str] = []
        modified_ids: list[str] = []
        deleted_ids: list[str] = []
        changed_chapters: set[str] = set()

        with self.db.transaction() as conn:
            existing_rows = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT id, source_uid, fingerprint, chapter_title, kind,
                           quote_text, thought_text, location, is_deleted, extra_json
                    FROM evidence_items
                    WHERE book_id = ?
                    ORDER BY rowid ASC
                    """,
                    (book_id,),
                ).fetchall()
            ]
            existing_by_uid: dict[str, dict[str, Any]] = {row["source_uid"]: row for row in existing_rows}
            incoming_uids = {str(item["source_uid"]) for item in items}

            matched_prev: list[dict[str, Any] | None] = [None] * len(items)
            migrated_flags: list[bool] = [False] * len(items)
            claimed_ids: set[str] = set()

            # 第一轮：按新 source_uid 精确匹配活跃记录
            for idx, item in enumerate(items):
                uid = str(item["source_uid"])
                cand = existing_by_uid.get(uid)
                if cand is not None and not cand["is_deleted"] and cand["id"] not in claimed_ids:
                    matched_prev[idx] = cand
                    claimed_ids.add(cand["id"])

            # 第二轮：按同源两级 FIFO 队列一对一认领旧版未命中活跃记录并原地迁移 source_uid
            legacy_pool = [
                row
                for row in existing_rows
                if not row["is_deleted"]
                and row["id"] not in claimed_ids
                and row["source_uid"] not in incoming_uids
                and not (kind_filter == "personal" and row["kind"] == "crowd_highlight")
                and not (kind_filter == "crowd" and row["kind"] != "crowd_highlight")
            ]

            legacy_meta: dict[str, tuple[str, str, str, str, bool]] = {}
            for row in legacy_pool:
                ch_key = _normalize_key_text(row.get("chapter_title"))
                legacy_meta[row["id"]] = (
                    ch_key,
                    _normalize_evidence_text(row.get("location")),
                    _normalize_evidence_text(row.get("quote_text")),
                    _normalize_evidence_text(row.get("thought_text")),
                    ch_key in _DEFAULT_PLACEHOLDER_CHAPTERS,
                )

            def _claim_from_pool(item: dict[str, Any], predicate: Any) -> dict[str, Any] | None:
                for row in legacy_pool:
                    if row["id"] in claimed_ids:
                        continue
                    if not _evidence_sources_compatible(item, row, batch_platform=source_platform):
                        continue
                    if predicate(row):
                        claimed_ids.add(row["id"])
                        return row
                return None

            # 一级匹配（精确指纹一致）
            for idx, item in enumerate(items):
                if matched_prev[idx] is not None:
                    continue
                in_fp = item["fingerprint"]
                hit = _claim_from_pool(item, lambda r, fp=in_fp: r["fingerprint"] == fp)
                if hit is not None:
                    matched_prev[idx] = hit
                    migrated_flags[idx] = True

            # 一级补充（归一化完整四元组一致）
            for idx, item in enumerate(items):
                if matched_prev[idx] is not None:
                    continue
                in_tuple = (
                    _normalize_key_text(item.get("chapter_title")),
                    _normalize_evidence_text(item.get("location")),
                    _normalize_evidence_text(item.get("quote_text")),
                    _normalize_evidence_text(item.get("thought_text")),
                )
                hit = _claim_from_pool(item, lambda r, t=in_tuple: legacy_meta[r["id"]][:4] == t)
                if hit is not None:
                    matched_prev[idx] = hit
                    migrated_flags[idx] = True

            # 二级优先（同真实章节 + 归一化位置与正文/批注）
            for idx, item in enumerate(items):
                if matched_prev[idx] is not None:
                    continue
                in_ch = _normalize_key_text(item.get("chapter_title"))
                if in_ch in _DEFAULT_PLACEHOLDER_CHAPTERS:
                    continue
                in_loc = _normalize_evidence_text(item.get("location"))
                in_quote = _normalize_evidence_text(item.get("quote_text"))
                in_thought = _normalize_evidence_text(item.get("thought_text"))
                if in_quote:
                    hit = _claim_from_pool(
                        item,
                        lambda r, c=in_ch, loc=in_loc, q=in_quote: (
                            legacy_meta[r["id"]][0] == c
                            and legacy_meta[r["id"]][1] == loc
                            and legacy_meta[r["id"]][2] == q
                        ),
                    )
                else:
                    hit = _claim_from_pool(
                        item,
                        lambda r, c=in_ch, loc=in_loc, th=in_thought: (
                            legacy_meta[r["id"]][0] == c
                            and legacy_meta[r["id"]][1] == loc
                            and legacy_meta[r["id"]][2] == ""
                            and legacy_meta[r["id"]][3] == th
                        ),
                    )
                if hit is not None:
                    matched_prev[idx] = hit
                    migrated_flags[idx] = True

            # 二级退化（兼容默认占位章节名与批注修订；新旧均为不同真实章节时拒绝错配）
            for idx, item in enumerate(items):
                if matched_prev[idx] is not None:
                    continue
                in_ch = _normalize_key_text(item.get("chapter_title"))
                in_placeholder = in_ch in _DEFAULT_PLACEHOLDER_CHAPTERS
                in_loc = _normalize_evidence_text(item.get("location"))
                in_quote = _normalize_evidence_text(item.get("quote_text"))
                in_thought = _normalize_evidence_text(item.get("thought_text"))

                def _ch_ok(row_ch: str, row_placeholder: bool, c: str = in_ch, p: bool = in_placeholder) -> bool:
                    return c == row_ch or p or row_placeholder

                if in_quote:
                    hit = _claim_from_pool(
                        item,
                        lambda r, loc=in_loc, q=in_quote: (
                            legacy_meta[r["id"]][1] == loc
                            and legacy_meta[r["id"]][2] == q
                            and _ch_ok(legacy_meta[r["id"]][0], legacy_meta[r["id"]][4])
                        ),
                    )
                else:
                    hit = _claim_from_pool(
                        item,
                        lambda r, loc=in_loc, th=in_thought: (
                            legacy_meta[r["id"]][1] == loc
                            and legacy_meta[r["id"]][2] == ""
                            and legacy_meta[r["id"]][3] == th
                            and _ch_ok(legacy_meta[r["id"]][0], legacy_meta[r["id"]][4])
                        ),
                    )
                if hit is not None:
                    matched_prev[idx] = hit
                    migrated_flags[idx] = True

            # 第三轮：仍未命中的项若精确命中已软删行，则恢复该历史行
            for idx, item in enumerate(items):
                if matched_prev[idx] is not None:
                    continue
                uid = str(item["source_uid"])
                cand = existing_by_uid.get(uid)
                if cand is not None and cand["is_deleted"] and cand["id"] not in claimed_ids:
                    matched_prev[idx] = cand
                    claimed_ids.add(cand["id"])

            seen_uids: set[str] = set()
            for idx, item in enumerate(items):
                source_uid = str(item["source_uid"])
                seen_uids.add(source_uid)
                prev = matched_prev[idx]
                is_migrated = migrated_flags[idx]
                tokens = cjk_tokenize(
                    f"{item.get('chapter_title', '')} {item.get('quote_text', '')} {item.get('thought_text', '')}"
                )
                extra_json = json.dumps(item.get("extra") or {}, ensure_ascii=False)
                if prev is None and source_uid in existing_by_uid:
                    prev = existing_by_uid[source_uid]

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
                    existing_by_uid[source_uid] = {
                        "id": ev_id,
                        "source_uid": source_uid,
                        "fingerprint": item["fingerprint"],
                        "chapter_title": item.get("chapter_title", ""),
                        "kind": item.get("kind", "highlight"),
                        "quote_text": item.get("quote_text", ""),
                        "thought_text": item.get("thought_text", ""),
                        "location": item.get("location", ""),
                        "is_deleted": 0,
                        "extra_json": extra_json,
                    }
                    claimed_ids.add(ev_id)
                    if item.get("chapter_title"):
                        changed_chapters.add(str(item["chapter_title"]))
                elif is_migrated:
                    ev_id = prev["id"]
                    old_uid = str(prev["source_uid"])
                    content_changed = prev["fingerprint"] != item["fingerprint"] or bool(prev["is_deleted"])
                    occupant = existing_by_uid.get(source_uid)
                    can_upgrade_uid = True
                    if occupant is not None and occupant["id"] != ev_id:
                        if occupant["is_deleted"]:
                            retired_uid = f"{source_uid}__deleted_{occupant['id']}"
                            suffix = 1
                            while retired_uid in existing_by_uid:
                                suffix += 1
                                retired_uid = f"{source_uid}__deleted_{occupant['id']}_{suffix}"
                            conn.execute(
                                "UPDATE evidence_items SET source_uid = ? WHERE id = ?",
                                (retired_uid, occupant["id"]),
                            )
                            existing_by_uid.pop(source_uid, None)
                            occupant["source_uid"] = retired_uid
                            existing_by_uid[retired_uid] = occupant
                        else:
                            can_upgrade_uid = False

                    target_uid = source_uid if can_upgrade_uid else old_uid
                    if content_changed:
                        conn.execute(
                            """
                            UPDATE evidence_items SET
                                source_uid = ?, chapter_id = ?, chapter_title = ?, kind = ?,
                                quote_text = ?, thought_text = ?, location = ?,
                                fingerprint = ?, is_deleted = 0, ambiguity_score = ?, extra_json = ?
                            WHERE id = ?
                            """,
                            (
                                target_uid,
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
                    else:
                        conn.execute(
                            """
                            UPDATE evidence_items SET
                                source_uid = ?, chapter_id = ?, extra_json = ?
                            WHERE id = ?
                            """,
                            (
                                target_uid,
                                item.get("chapter_id"),
                                extra_json,
                                ev_id,
                            ),
                        )
                    if target_uid != old_uid:
                        existing_by_uid.pop(old_uid, None)
                    prev["source_uid"] = target_uid
                    prev["fingerprint"] = item["fingerprint"]
                    prev["is_deleted"] = 0
                    prev["extra_json"] = extra_json
                    existing_by_uid[target_uid] = prev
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
                    prev["fingerprint"] = item["fingerprint"]
                    prev["is_deleted"] = 0
                    prev["extra_json"] = extra_json
                    modified_ids.append(ev_id)
                    if item.get("chapter_title"):
                        changed_chapters.add(str(item["chapter_title"]))

            if mark_missing_deleted:
                in_plat = _canonical_evidence_platform(source_platform)
                allowed_fams = _PLATFORM_UID_FAMILIES.get(in_plat)
                for prev in existing_rows:
                    if prev["id"] in claimed_ids or prev["source_uid"] in seen_uids or prev["is_deleted"]:
                        continue
                    if kind_filter == "personal" and prev["kind"] == "crowd_highlight":
                        continue
                    if kind_filter == "crowd" and prev["kind"] != "crowd_highlight":
                        continue
                    if in_plat:
                        prev_extra = _json_loads(prev.get("extra_json"), {})
                        prev_plat = _canonical_evidence_platform(prev_extra.get("source_platform"))
                        if prev_plat and prev_plat != in_plat:
                            continue
                        if not prev_plat and allowed_fams:
                            prev_fam, _ = _evidence_uid_family(str(prev.get("source_uid") or ""), "")
                            if prev_fam and prev_fam != "legacy_bare_hash" and prev_fam not in allowed_fams:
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
        now = utc_now_iso()
        clean_ev_id = str(evidence_id).strip() if evidence_id else None
        clean_content = str(content_text or "")
        clean_label = str(source_label or "")
        clean_url = str(source_url or "")
        score_val = float(match_score)
        action = "created"

        with self.db.transaction() as conn:
            existing_row = None
            if clean_ev_id and context_level == "L3_fulltext":
                rows = conn.execute(
                    """
                    SELECT * FROM context_blocks
                    WHERE book_id = ? AND evidence_id = ? AND context_level = 'L3_fulltext'
                    ORDER BY created_at DESC, id ASC
                    """,
                    (book_id, clean_ev_id),
                ).fetchall()
                if rows:
                    existing_row = dict(rows[0])
                    if len(rows) > 1:
                        dup_ids = [r["id"] for r in rows[1:]]
                        placeholders = ",".join("?" for _ in dup_ids)
                        conn.execute(f"DELETE FROM context_blocks WHERE id IN ({placeholders})", dup_ids)
            else:
                row = conn.execute(
                    """
                    SELECT * FROM context_blocks
                    WHERE book_id = ? AND COALESCE(evidence_id, '') = COALESCE(?, '')
                      AND context_level = ? AND content_text = ?
                    ORDER BY created_at DESC LIMIT 1
                    """,
                    (book_id, clean_ev_id, context_level, clean_content),
                ).fetchone()
                if row:
                    existing_row = dict(row)

            if existing_row is not None:
                ctx_id = str(existing_row["id"])
                same_payload = (
                    str(existing_row.get("content_text") or "") == clean_content
                    and str(existing_row.get("source_label") or "") == clean_label
                    and str(existing_row.get("source_url") or "") == clean_url
                    and abs(float(existing_row.get("match_score") or 0.0) - score_val) < 1e-6
                )
                if same_payload:
                    action = "unchanged"
                    created_at = str(existing_row.get("created_at") or now)
                else:
                    action = "updated"
                    created_at = now
                    conn.execute(
                        """
                        UPDATE context_blocks
                        SET source_label = ?, source_url = ?, content_text = ?, match_score = ?, created_at = ?
                        WHERE id = ?
                        """,
                        (clean_label, clean_url, clean_content, score_val, now, ctx_id),
                    )
            else:
                ctx_id = new_id("ctx")
                created_at = now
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
                        clean_ev_id,
                        context_level,
                        clean_label,
                        clean_url,
                        clean_content,
                        score_val,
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
            "evidence_id": clean_ev_id,
            "context_level": context_level,
            "source_label": clean_label,
            "source_url": clean_url,
            "content_text": clean_content,
            "match_score": score_val,
            "created_at": created_at,
            "action": action,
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

    @staticmethod
    def _detach_thread_from_cross_links(conn: Any, thread_id: str) -> None:
        """在删除指定思考主线前安全解除关联引用，若去引用后与既有书级/单侧关联重复则保留高优先级记录。"""
        status_rank = {"promoted": 4, "confirmed": 3, "candidate": 2, "dismissed": 1}
        rows = conn.execute(
            """
            SELECT id, source_book_id, source_thread_id, target_book_id, target_thread_id, status, score
            FROM cross_links
            WHERE source_thread_id = ? OR target_thread_id = ?
            """,
            (thread_id, thread_id),
        ).fetchall()
        for row in rows:
            s_book = str(row["source_book_id"])
            t_book = str(row["target_book_id"])
            new_s = None if row["source_thread_id"] == thread_id else row["source_thread_id"]
            new_t = None if row["target_thread_id"] == thread_id else row["target_thread_id"]
            conflict = conn.execute(
                """
                SELECT id, status, score FROM cross_links
                WHERE id != ? AND (
                    (source_book_id = ? AND target_book_id = ?
                     AND COALESCE(source_thread_id, '') = COALESCE(?, '')
                     AND COALESCE(target_thread_id, '') = COALESCE(?, ''))
                    OR
                    (source_book_id = ? AND target_book_id = ?
                     AND COALESCE(source_thread_id, '') = COALESCE(?, '')
                     AND COALESCE(target_thread_id, '') = COALESCE(?, ''))
                )
                LIMIT 1
                """,
                (row["id"], s_book, t_book, new_s, new_t, t_book, s_book, new_t, new_s),
            ).fetchone()
            if conflict:
                cur_rank = (status_rank.get(str(row["status"]), 0), float(row["score"] or 0.0))
                conf_rank = (status_rank.get(str(conflict["status"]), 0), float(conflict["score"] or 0.0))
                if cur_rank > conf_rank:
                    conn.execute("DELETE FROM cross_links WHERE id = ?", (conflict["id"],))
                    conn.execute(
                        "UPDATE cross_links SET source_thread_id = ?, target_thread_id = ? WHERE id = ?",
                        (new_s, new_t, row["id"]),
                    )
                else:
                    conn.execute("DELETE FROM cross_links WHERE id = ?", (row["id"],))
            else:
                conn.execute(
                    "UPDATE cross_links SET source_thread_id = ?, target_thread_id = ? WHERE id = ?",
                    (new_s, new_t, row["id"]),
                )

    def delete_threads_by_ids(self, book_id: str, thread_ids: list[str]) -> list[str]:
        """按主线编号精确删除指定思考主线，其余主线及关联保持原样。"""
        clean_ids = [str(tid).strip() for tid in thread_ids if str(tid).strip()]
        if not clean_ids:
            return []
        deleted: list[str] = []
        with self.db.transaction() as conn:
            for tid in clean_ids:
                row = conn.execute(
                    "SELECT id FROM synthesis_threads WHERE id = ? AND book_id = ?",
                    (tid, book_id),
                ).fetchone()
                if not row:
                    continue
                self._detach_thread_from_cross_links(conn, tid)
                conn.execute("DELETE FROM threads_fts WHERE thread_id = ?", (tid,))
                conn.execute("DELETE FROM synthesis_threads WHERE id = ? AND book_id = ?", (tid, book_id))
                deleted.append(tid)
        return deleted

    def replace_threads(
        self,
        book_id: str,
        threads: list[dict[str, Any]] | None = None,
        *,
        overview_markdown: str | None = None,
        conclusion_markdown: str | None = None,
        research_markdown: str | None = None,
        themes: list[str] | None = None,
        clear_threads: bool = False,
    ) -> list[dict[str, Any]]:
        """
        原地同步单书思考主线（UPDATE 已有主线、INSERT 新增主线、仅 DELETE 明确移除的主线）：
        - threads is None 且 clear_threads=False：保留现有全部主线与跨书关联，仅更新传入的书籍摘要、研究与主题字段。
        - threads == [] 且 clear_threads=False：禁止静默清空，保留现有全部主线与关联。
        - clear_threads=True 且 threads 为 None 或 []：显式清空现有全部主线并安全解除跨书关联。
        - threads 非空：按显式 id -> 归一化标题 -> 证据集合重叠度匹配原主线并原地更新，同时移除不在新列表中的旧主线。
        """
        now = utc_now_iso()
        saved: list[dict[str, Any]] = []
        with self.db.transaction() as conn:
            existing_rows = [
                self._hydrate_thread(dict(r))
                for r in conn.execute(
                    "SELECT * FROM synthesis_threads WHERE book_id = ? ORDER BY order_no ASC, id ASC",
                    (book_id,),
                ).fetchall()
            ]
            skip_thread_mutation = (not clear_threads) and (threads is None or len(threads) == 0)

            if skip_thread_mutation:
                saved = existing_rows
            else:
                incoming = list(threads or [])
                existing_by_id = {row["id"]: row for row in existing_rows}
                claimed_ids: set[str] = set()
                matched_ids: list[str | None] = [None] * len(incoming)

                # 第一轮：按显式 id 精确匹配
                for idx, item in enumerate(incoming):
                    req_id = str(item.get("id") or "").strip()
                    if req_id and req_id in existing_by_id and req_id not in claimed_ids:
                        matched_ids[idx] = req_id
                        claimed_ids.add(req_id)

                # 第二轮：按归一化标题匹配（同名多条时优先 order_no 接近者）
                for idx, item in enumerate(incoming):
                    if matched_ids[idx] is not None:
                        continue
                    in_title_key = _normalize_key_text(item.get("title"))
                    if not in_title_key:
                        continue
                    in_order = int(item.get("order_no", idx + 1))
                    cands = [
                        row for row in existing_rows
                        if row["id"] not in claimed_ids and _normalize_key_text(row.get("title")) == in_title_key
                    ]
                    if cands:
                        cands.sort(key=lambda r: abs(int(r.get("order_no") or 0) - in_order))
                        matched_ids[idx] = cands[0]["id"]
                        claimed_ids.add(cands[0]["id"])

                # 第三轮：按引用证据集合重叠度（Jaccard >= 0.5）匹配改名但依据相同的原主线
                for idx, item in enumerate(incoming):
                    if matched_ids[idx] is not None:
                        continue
                    in_ev = {str(eid) for eid in (item.get("evidence_ids") or []) if eid}
                    if not in_ev:
                        continue
                    best_id: str | None = None
                    best_score = 0.0
                    for row in existing_rows:
                        if row["id"] in claimed_ids:
                            continue
                        ex_ev = {str(eid) for eid in (row.get("evidence_ids") or []) if eid}
                        if not ex_ev:
                            continue
                        union_size = len(in_ev | ex_ev)
                        jaccard = len(in_ev & ex_ev) / union_size if union_size else 0.0
                        if jaccard >= 0.5 and jaccard > best_score:
                            best_score = jaccard
                            best_id = row["id"]
                    if best_id is not None:
                        matched_ids[idx] = best_id
                        claimed_ids.add(best_id)

                # 原地 UPDATE 保留主线，INSERT 新增主线
                for idx, item in enumerate(incoming, start=1):
                    existing_tid = matched_ids[idx - 1]
                    order_no = int(item.get("order_no", idx))
                    ev_ids = list(item.get("evidence_ids") or [])
                    ext_refs = list(item.get("external_refs") or [])
                    title = str(item.get("title", f"思考主线 {idx}"))
                    prose = str(item.get("prose_markdown", ""))
                    tension = str(item.get("open_tension", ""))
                    tokens = cjk_tokenize(f"{title} {prose} {tension}")

                    if existing_tid is not None:
                        tid = existing_tid
                        conn.execute(
                            """
                            UPDATE synthesis_threads SET
                                order_no = ?, title = ?, evidence_ids_json = ?,
                                prose_markdown = ?, external_refs_json = ?,
                                open_tension = ?, updated_at = ?
                            WHERE id = ? AND book_id = ?
                            """,
                            (
                                order_no,
                                title,
                                json.dumps(ev_ids, ensure_ascii=False),
                                prose,
                                json.dumps(ext_refs, ensure_ascii=False),
                                tension,
                                now,
                                tid,
                                book_id,
                            ),
                        )
                        conn.execute("DELETE FROM threads_fts WHERE thread_id = ?", (tid,))
                        conn.execute(
                            "INSERT INTO threads_fts (thread_id, book_id, tokens) VALUES (?, ?, ?)",
                            (tid, book_id, tokens),
                        )
                    else:
                        req_id = str(item.get("id") or "").strip()
                        tid = req_id if req_id and req_id not in existing_by_id else new_id("th")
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
                                order_no,
                                title,
                                json.dumps(ev_ids, ensure_ascii=False),
                                prose,
                                json.dumps(ext_refs, ensure_ascii=False),
                                tension,
                                now,
                            ),
                        )
                        conn.execute(
                            "INSERT INTO threads_fts (thread_id, book_id, tokens) VALUES (?, ?, ?)",
                            (tid, book_id, tokens),
                        )

                    saved.append(
                        {
                            "id": tid,
                            "book_id": book_id,
                            "order_no": order_no,
                            "title": title,
                            "evidence_ids": ev_ids,
                            "prose_markdown": prose,
                            "external_refs": ext_refs,
                            "open_tension": tension,
                            "updated_at": now,
                        }
                    )

                # 仅删除明确不在新列表中的原主线
                for row in existing_rows:
                    if row["id"] not in claimed_ids:
                        self._detach_thread_from_cross_links(conn, row["id"])
                        conn.execute("DELETE FROM threads_fts WHERE thread_id = ?", (row["id"],))
                        conn.execute(
                            "DELETE FROM synthesis_threads WHERE id = ? AND book_id = ?",
                            (row["id"], book_id),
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
