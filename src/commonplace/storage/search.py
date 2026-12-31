"""零依赖中文双字/三字分词、FTS5 检索与跨书候选关联计算。"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any

from ..config import get_ignored_books, is_book_ignored, paths_for_home
from .db import Database

CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
LATIN_WORD_RE = re.compile(r"[a-z0-9][a-z0-9_\-]{1,}")

STOPWORDS_ZH = {
    "我们", "你们", "他们", "她们", "它们", "自己", "这个", "那个", "这些", "那些",
    "一个", "一种", "一些", "一样", "没有", "不是", "可以", "可能", "应该", "需要",
    "如果", "因为", "所以", "但是", "然而", "而且", "并且", "或者", "以及", "已经",
    "正在", "通过", "关于", "对于", "进行", "成为", "具有", "存在", "问题", "内容",
    "方面", "方式", "过程", "结果", "情况", "时候", "什么", "怎么", "为什么", "如何",
    "这样", "那样", "这里", "那里", "其中", "之间", "之后", "之前", "同时", "仍然",
    "只是", "就是", "还是", "也是", "都是", "则是", "而是", "不仅", "只有", "必须",
    "其实", "实际上", "因此", "从而", "于是", "此外", "例如", "比如", "包括", "属于",
    "一种", "这种", "那种", "所有", "很多", "许多", "更多", "更加", "非常", "完全",
    "能够", "无法", "不会", "不能", "不要", "认为", "觉得", "说明", "表示", "提出",
    "指出", "强调", "讨论", "分析", "理解", "阅读", "划线", "原文", "章节", "本书",
    "作者", "书中", "人们", "人类", "现代", "社会", "生活", "工作", "时间",
}

# 保留高区分度词汇（即使在日常高频中也很有思想意义）
KEEP_CONCEPTS_ZH = {
    "工作", "时间", "社会", "稀缺", "富足", "闲暇", "劳动", "资本", "分配",
    "竞争", "控制", "自治", "效率", "制度", "激励", "风险", "储蓄", "消费",
    "技术", "自动化", "规模", "成本", "价值", "利润", "权力", "层级", "自由",
    "契约", "民主", "理性", "道德", "秩序", "教育", "技能", "市场", "货币",
    "分工", "协作", "信任", "边界", "假设", "证伪", "判断", "博弈", "护城河",
    "机会成本", "生产率", "安全边际", "多元思维", "社会保障", "延迟回报",
}

STOPWORDS_EN = {
    "the", "and", "for", "that", "with", "this", "from", "have", "were", "they",
    "their", "which", "about", "there", "would", "could", "should", "into", "more",
    "than", "also", "been", "being", "what", "when", "where", "while", "only",
    "other", "some", "such", "most", "much", "many", "very", "just", "over",
}


def extract_terms(text: str, *, include_trigrams: bool = True) -> list[str]:
    """提取适合中英文混合检索的词元列表。"""
    normalized = unicodedata.normalize("NFKC", text or "").lower()
    terms: list[str] = []

    for match in LATIN_WORD_RE.findall(normalized):
        if match not in STOPWORDS_EN and not match.isdigit():
            terms.append(match)

    for run in CJK_RUN_RE.findall(normalized):
        length = len(run)
        for i in range(length - 1):
            bg = run[i : i + 2]
            if bg in KEEP_CONCEPTS_ZH or bg not in STOPWORDS_ZH:
                terms.append(bg)
        if include_trigrams and length >= 3:
            for i in range(length - 2):
                tg = run[i : i + 3]
                if tg not in STOPWORDS_ZH:
                    terms.append(tg)
    return terms


def cjk_tokenize(text: str) -> str:
    """将文本转换为空格分隔的 FTS5 索引词元串。"""
    return " ".join(extract_terms(text, include_trigrams=True))


def build_fts_query(query_text: str, max_terms: int = 16) -> str:
    """安全构造 SQLite FTS5 MATCH 查询（OR 语义，避免特殊字符语法错误）。"""
    terms = extract_terms(query_text, include_trigrams=False)
    if not terms:
        cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", " ", query_text or "").strip()
        if not cleaned:
            return ""
        terms = [part for part in cleaned.split() if part]
    deduped: list[str] = []
    seen: set[str] = set()
    for term in terms:
        if term not in seen:
            seen.add(term)
            deduped.append(f'"{term}"')
        if len(deduped) >= max_terms:
            break
    return " OR ".join(deduped)


def search_evidence_fts(
    db: Database,
    query_text: str,
    *,
    book_ids: list[str] | None = None,
    limit: int = 20,
    include_crowd: bool = False,
) -> list[dict[str, Any]]:
    """通过 FTS5 在全库或指定书目中检索最相关证据。"""
    fts_query = build_fts_query(query_text)
    with db.transaction() as conn:
        if fts_query:
            params: list[Any] = [fts_query]
            where = ["e.is_deleted = 0"]
            if not include_crowd:
                where.append("e.kind != 'crowd_highlight'")
            if book_ids:
                placeholders = ",".join("?" for _ in book_ids)
                where.append(f"e.book_id IN ({placeholders})")
                params.extend(book_ids)
            params.append(max(1, limit))
            rows = conn.execute(
                f"""
                SELECT
                    e.*,
                    b.title AS book_title,
                    b.author AS book_author,
                    bm25(evidence_fts) AS rank_score
                FROM evidence_fts
                JOIN evidence_items e ON e.id = evidence_fts.evidence_id
                JOIN books b ON b.id = e.book_id
                WHERE evidence_fts MATCH ? AND {' AND '.join(where)}
                ORDER BY rank_score ASC, e.created_at DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
            if rows:
                return [dict(row) for row in rows]

        # 回退到精确子串查询（防止单字或特殊符号未进入 FTS）
        pattern = f"%{(query_text or '').strip()}%"
        params = [pattern, pattern]
        where = ["e.is_deleted = 0", "(e.quote_text LIKE ? OR e.thought_text LIKE ?)"]
        if not include_crowd:
            where.append("e.kind != 'crowd_highlight'")
        if book_ids:
            placeholders = ",".join("?" for _ in book_ids)
            where.append(f"e.book_id IN ({placeholders})")
            params.extend(book_ids)
        params.append(max(1, limit))
        rows = conn.execute(
            f"""
            SELECT e.*, b.title AS book_title, b.author AS book_author, 0.0 AS rank_score
            FROM evidence_items e
            JOIN books b ON b.id = e.book_id
            WHERE {' AND '.join(where)}
            ORDER BY e.created_at DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]


def _tfidf_vectors(docs: dict[str, str]) -> dict[str, dict[str, float]]:
    term_counts: dict[str, Counter[str]] = {}
    doc_freq: Counter[str] = Counter()
    for doc_id, text in docs.items():
        counts = Counter(extract_terms(text, include_trigrams=False))
        term_counts[doc_id] = counts
        for term in counts:
            doc_freq[term] += 1
    total_docs = max(1, len(docs))
    vectors: dict[str, dict[str, float]] = {}
    for doc_id, counts in term_counts.items():
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, tf in counts.items():
            idf = math.log((1 + total_docs) / (1 + doc_freq[term])) + 1.0
            weight = (1.0 + math.log(tf)) * idf
            if term in KEEP_CONCEPTS_ZH:
                weight *= 1.35
            vec[term] = weight
            norm_sq += weight * weight
        norm = math.sqrt(norm_sq) or 1.0
        vectors[doc_id] = {term: val / norm for term, val in vec.items()}
    return vectors


def _cosine_and_shared(left: dict[str, float], right: dict[str, float]) -> tuple[float, list[str]]:
    if not left or not right:
        return 0.0, []
    shared_keys = set(left) & set(right)
    if not shared_keys:
        return 0.0, []
    score = sum(left[k] * right[k] for k in shared_keys)
    ranked_terms = sorted(shared_keys, key=lambda k: left[k] * right[k], reverse=True)
    return score, ranked_terms[:8]


def search_cross_book_candidates(
    db: Database,
    *,
    min_score: float = 0.08,
    max_pairs: int = 24,
) -> list[dict[str, Any]]:
    """
    基于零依赖 TF-IDF 余弦相似度发现跨书候选关联。
    优先比较已提炼的 synthesis_threads；若某本书尚未整理主线，则以该书全部划线摘要参与比对。
    """
    ignored = get_ignored_books(paths_for_home(db.db_path.parent))
    with db.transaction() as conn:
        books = {
            row["id"]: dict(row) for row in conn.execute("SELECT * FROM books")
            if not is_book_ignored(ignored, book_id=row["id"], external_id=row["external_book_id"],
                                   title=row["title"], title_clean=row["title_clean"])
        }
        if len(books) < 2:
            return []
        threads = [dict(row) for row in conn.execute("SELECT * FROM synthesis_threads ORDER BY book_id, order_no").fetchall()]
        evidence_rows = [
            dict(row)
            for row in conn.execute(
                "SELECT id, book_id, chapter_title, quote_text, thought_text FROM evidence_items WHERE is_deleted = 0 AND kind != 'crowd_highlight'"
            ).fetchall()
        ]

    units: list[dict[str, Any]] = []
    books_with_threads: set[str] = set()
    for thread in threads:
        books_with_threads.add(thread["book_id"])
        book = books.get(thread["book_id"])
        if not book:
            continue
        text = f"{thread['title']}\n{thread['prose_markdown']}\n{thread['open_tension']}"
        units.append(
            {
                "unit_id": f"thread:{thread['id']}",
                "book_id": thread["book_id"],
                "book_title": book["title"],
                "thread_id": thread["id"],
                "title": thread["title"],
                "text": text,
            }
        )

    by_book_evidence: dict[str, list[dict[str, Any]]] = {}
    for item in evidence_rows:
        by_book_evidence.setdefault(item["book_id"], []).append(item)

    for book_id, book in books.items():
        if book_id in books_with_threads:
            continue
        items = by_book_evidence.get(book_id, [])
        if not items:
            continue
        combined = "\n".join(
            f"{item['chapter_title']} {item['quote_text']} {item['thought_text']}"
            for item in items
        )
        units.append(
            {
                "unit_id": f"book:{book_id}",
                "book_id": book_id,
                "book_title": book["title"],
                "thread_id": None,
                "title": f"《{book['title_clean']}》全书划线集",
                "text": f"{book['title']} {book['intro']} {combined}",
            }
        )

    if len(units) < 2:
        return []

    vectors = _tfidf_vectors({u["unit_id"]: u["text"] for u in units})
    candidates: list[dict[str, Any]] = []
    for i in range(len(units)):
        for j in range(i + 1, len(units)):
            left_unit = units[i]
            right_unit = units[j]
            if left_unit["book_id"] == right_unit["book_id"]:
                continue
            score, shared = _cosine_and_shared(
                vectors[left_unit["unit_id"]],
                vectors[right_unit["unit_id"]],
            )
            if score >= min_score and len(shared) >= 2:
                candidates.append(
                    {
                        "source_book_id": left_unit["book_id"],
                        "source_book_title": left_unit["book_title"],
                        "source_thread_id": left_unit["thread_id"],
                        "source_title": left_unit["title"],
                        "target_book_id": right_unit["book_id"],
                        "target_book_title": right_unit["book_title"],
                        "target_thread_id": right_unit["thread_id"],
                        "target_title": right_unit["title"],
                        "score": round(score, 4),
                        "shared_terms": shared,
                    }
                )

    candidates.sort(key=lambda item: item["score"], reverse=True)
    return candidates[:max_pairs]
