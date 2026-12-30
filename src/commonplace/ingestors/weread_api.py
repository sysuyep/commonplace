"""微信读书 Agent API 同步与 JSON 回包解析器（含官方热门划线与高赞想法语境）。"""

from __future__ import annotations

from typing import Any

from .._http import http_request_json
from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from ..sources.title_normalizer import parse_isbn_pair
from .base import unix_to_iso

WEREAD_GATEWAY_URL = "https://i.weread.qq.com/api/agent/gateway"


class WeReadClient:
    """遵循 weread-skills 接口规范的官方网关客户端（顶层平铺参数、完整游标分页）。"""

    def __init__(self, api_key: str, *, skill_version: str = "1.0.4", timeout: float = 30.0) -> None:
        if not (api_key or "").strip():
            raise ValueError("缺少微信读书 WEREAD_API_KEY，请在设置页或环境变量中配置。")
        self.api_key = api_key.strip()
        self.skill_version = skill_version
        self.timeout = timeout

    def call(self, api_name: str, **params: Any) -> dict[str, Any]:
        body: dict[str, Any] = {"api_name": api_name, "skill_version": self.skill_version, **params}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        resp = http_request_json("POST", WEREAD_GATEWAY_URL, headers=headers, payload=body, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and data.get("errcode"):
            raise RuntimeError(f"微信读书接口 {api_name} 返回错误 {data.get('errcode')}: {data.get('errmsg', '')}")
        return data if isinstance(data, dict) else {}

    def search_books(self, keyword: str, count: int = 10) -> list[dict[str, Any]]:
        data = self.call("/store/search", keyword=keyword, count=count)
        return list(data.get("books") or data.get("results") or [])

    def list_notebooks(self, max_pages: int = 20) -> list[dict[str, Any]]:
        all_books: list[dict[str, Any]] = []
        last_sort: int | None = None
        for _ in range(max_pages):
            params: dict[str, Any] = {"count": 50}
            if last_sort is not None:
                params["lastSort"] = last_sort
            data = self.call("/user/notebooks", **params)
            batch = list(data.get("books") or [])
            all_books.extend(batch)
            if not data.get("hasMore") or not batch:
                break
            last_sort = batch[-1].get("sort")
            if last_sort is None:
                break
        return all_books

    def fetch_all_reviews(
        self, book_id: str, max_pages: int = 40, *, resume: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """仅接续同一本书从首页开始的累计结果，单独的末页不能证明全书完整。"""
        prior = resume or {}
        if resume is not None and (prior.get("book_id") != str(book_id)
                                   or prior.get("is_complete") is not False
                                   or not isinstance(prior.get("next_cursor"), int)):
            raise ValueError("续传记录与当前书目不符，请从首页重新同步。")
        cursor = prior.get("next_cursor", 0)
        seen = set(prior.get("visited_cursors", []))
        total = prior.get("totalCount", 0)
        collected: dict[str, dict[str, Any]] = {}

        def result(reason: str = "") -> dict[str, Any]:
            return {
                "book_id": str(book_id), "reviews": list(collected.values()),
                "totalCount": max(total, len(collected)), "hasMore": int(bool(reason)),
                "is_complete": not reason, "truncated_reason": reason,
                "next_cursor": cursor if reason else None, "visited_cursors": sorted(seen),
            }

        for entry in prior.get("reviews", []):
            collected[str(entry.get("review", entry)["reviewId"])] = entry
        for _ in range(max_pages):
            try:
                data = self.call("/review/list/mine", bookid=str(book_id), synckey=cursor, count=20)
            except Exception:
                return result("interrupted")
            if not isinstance(data, dict) or not isinstance(data.get("reviews"), list):
                return result("invalid_page")
            more = data.get("hasMore")
            if more not in (0, 1, "0", "1"):
                return result("invalid_page")
            if "totalCount" in data:
                if not str(data["totalCount"]).isdecimal():
                    return result("invalid_page")
                total = max(total, int(data["totalCount"]))
            for entry in data["reviews"]:
                review = entry.get("review", entry) if isinstance(entry, dict) else None
                if not isinstance(review, dict) or not review.get("reviewId"):
                    return result("invalid_review")
                collected[str(review["reviewId"])] = entry
            if more in (0, "0"):
                if len(collected) < total:
                    return result("count_mismatch")
                return result()
            if not data["reviews"]:
                return result("empty_page")
            if not str(data.get("synckey")).isdecimal():
                return result("invalid_cursor")
            next_key = int(data["synckey"])
            if next_key == cursor:
                return result("cursor_stalled")
            if next_key in seen:
                return result("cursor_repeated")
            seen.add(cursor)
            cursor = next_key
        return result("max_pages")

    def fetch_book_payload(
        self,
        book_id: str,
        *,
        include_crowd_highlights: bool = True,
        max_pages: int = 40,
        resume: dict[str, Any] | None = None,
    ) -> NormalizedBookPayload:
        info = self.call("/book/info", bookId=str(book_id))
        chapter_info = self.call("/book/chapterinfo", bookId=str(book_id))
        progress = self.call("/book/getprogress", bookId=str(book_id))
        bookmarks = self.call("/book/bookmarklist", bookId=str(book_id))
        if not info.get("bookId") and not (bookmarks.get("book") or {}).get("bookId"):
            info = {**info, "bookId": str(book_id)}
        if any(str(item.get("bookId")) != str(book_id) for item in (info, bookmarks.get("book") or {})
               if item.get("bookId")):
            raise ValueError("微信读书返回的书目与请求不符。")
        reviews = self.fetch_all_reviews(str(book_id), max_pages, resume=resume)
        best_bookmarks: dict[str, Any] = {}
        if include_crowd_highlights and reviews["is_complete"]:
            try:
                best_bookmarks = self.call("/book/bestbookmarks", bookId=str(book_id), chapterUid=0)
            except Exception:
                best_bookmarks = {}

        return build_weread_payload(
            book_info=info,
            chapter_info=chapter_info,
            progress_info=progress,
            bookmarks_payload=bookmarks,
            reviews_payload=reviews,
            best_bookmarks_payload=best_bookmarks,
        )


def build_weread_payload(
    *,
    bookmarks_payload: dict[str, Any],
    reviews_payload: dict[str, Any] | None = None,
    book_info: dict[str, Any] | None = None,
    chapter_info: dict[str, Any] | None = None,
    progress_info: dict[str, Any] | None = None,
    best_bookmarks_payload: dict[str, Any] | None = None,
) -> NormalizedBookPayload:
    """将微信读书官方 API（或离线保存的 JSON 文件）转换为统一 NormalizedBookPayload。"""
    book_meta = dict(bookmarks_payload.get("book") or {})
    if isinstance(book_info, dict):
        book_meta.update({k: v for k, v in book_info.items() if v not in (None, "")})

    book_id = str(book_meta.get("bookId") or "")
    isbn13, isbn10 = parse_isbn_pair(book_meta.get("isbn") or book_meta.get("isbn13"))

    raw_chapters = (
        list((chapter_info or {}).get("chapters") or [])
        or list(bookmarks_payload.get("chapters") or [])
    )
    chapters: list[NormalizedChapter] = []
    chapter_titles: dict[str, str] = {}
    for idx, ch in enumerate(raw_chapters, start=1):
        if not isinstance(ch, dict):
            continue
        uid = str(ch.get("chapterUid") or idx)
        title = str(ch.get("title") or f"第 {idx} 章")
        chapter_titles[uid] = title
        chapters.append(
            NormalizedChapter(
                chapter_uid=uid,
                chapter_idx=int(ch.get("chapterIdx") or idx),
                title=title,
                level=int(ch.get("level") or 1),
                word_count=int(ch.get("wordCount") or 0),
            )
        )

    highlights = [
        item
        for item in (bookmarks_payload.get("updated") or [])
        if isinstance(item, dict) and item.get("bookmarkId")
    ]
    highlight_by_key: dict[tuple[str, str], NormalizedEvidence] = {}
    evidence: list[NormalizedEvidence] = []

    for item in highlights:
        bid = str(item["bookmarkId"])
        ch_uid = str(item.get("chapterUid") or "")
        rng = str(item.get("range") or "")
        ev = NormalizedEvidence(
            source_uid=f"highlight:{bid}",
            kind="highlight",
            chapter_uid=ch_uid,
            chapter_title=chapter_titles.get(ch_uid, ""),
            quote_text=str(item.get("markText") or ""),
            location=rng,
            created_at=unix_to_iso(item.get("createTime")),
        )
        evidence.append(ev)
        if ch_uid and rng:
            highlight_by_key[(ch_uid, rng)] = ev

    raw_reviews = list((reviews_payload or {}).get("reviews") or [])
    seen_review_ids: set[str] = set()
    for entry in raw_reviews:
        if not isinstance(entry, dict):
            continue
        review = entry.get("review", entry)
        if not isinstance(review, dict) or not review.get("reviewId"):
            continue
        rid = str(review["reviewId"])
        if rid in seen_review_ids:
            continue
        seen_review_ids.add(rid)
        ch_uid = str(review.get("chapterUid") or "")
        rng = str(review.get("range") or "")
        content = str(review.get("content") or "").strip()
        abstract = str(review.get("abstract") or "").strip()
        linked = highlight_by_key.get((ch_uid, rng))
        if linked is not None and content:
            linked.thought_text = (f"{linked.thought_text}\n{content}").strip()
            linked.kind = "thought"
            linked.extra.setdefault("review_ids", []).append(rid)
            continue
        evidence.append(
            NormalizedEvidence(
                source_uid=f"thought:{rid}",
                kind="thought",
                chapter_uid=ch_uid,
                chapter_title=chapter_titles.get(ch_uid) or str(review.get("chapterName") or "全书点评"),
                quote_text=abstract,
                thought_text=content,
                location=rng,
                created_at=unix_to_iso(review.get("createTime")),
            )
        )

    crowd_evidence: list[NormalizedEvidence] = []
    if isinstance(best_bookmarks_payload, dict):
        crowd_chapters = {
            str(ch.get("chapterUid")): str(ch.get("title") or "")
            for ch in (best_bookmarks_payload.get("chapters") or [])
            if isinstance(ch, dict)
        }
        for item in best_bookmarks_payload.get("items") or []:
            if not isinstance(item, dict) or not item.get("markText"):
                continue
            ch_uid = str(item.get("chapterUid") or "")
            crowd_evidence.append(
                NormalizedEvidence(
                    source_uid=f"crowd:{item.get('bookmarkId') or item.get('range')}",
                    kind="crowd_highlight",
                    chapter_uid=ch_uid,
                    chapter_title=chapter_titles.get(ch_uid) or crowd_chapters.get(ch_uid, ""),
                    quote_text=str(item.get("markText") or ""),
                    location=str(item.get("range") or ""),
                    extra={"reader_count": int(item.get("totalCount") or 0)},
                )
            )

    progress_pct: int | None = None
    if isinstance(progress_info, dict):
        p_book = progress_info.get("book") if isinstance(progress_info.get("book"), dict) else progress_info
        if isinstance(p_book.get("progress"), (int, float)):
            progress_pct = int(p_book["progress"])

    reviews = reviews_payload or {}
    total = reviews.get("totalCount", len(raw_reviews))
    complete = (
        reviews.get("is_complete") is True and reviews.get("hasMore") in (0, "0")
        and not reviews.get("truncated_reason") and reviews.get("next_cursor") is None
        and isinstance(reviews.get("reviews"), list)
        and len(seen_review_ids) == len(raw_reviews)
        and str(total).isdecimal() and int(total) == len(seen_review_ids)
        and all(item.quote_text.strip() or item.thought_text.strip() for item in evidence)
    )
    reason = reviews.get("truncated_reason") or ("" if complete else "unverified_reviews")
    if (not isinstance(bookmarks_payload.get("updated"), list)
            or bookmarks_payload.get("hasMore", 0) not in (0, "0")
            or len(highlights) != len(bookmarks_payload["updated"])):
        complete, reason = False, "incomplete_bookmarks"

    return NormalizedBookPayload(
        source_platform="weread_api",
        external_book_id=book_id,
        title=str(book_meta.get("title") or "未命名书籍"),
        author=str(book_meta.get("author") or ""),
        translator=str(book_meta.get("translator") or ""),
        publisher=str(book_meta.get("publisher") or ""),
        publish_time=str(book_meta.get("publishTime") or ""),
        isbn13=isbn13,
        isbn10=isbn10,
        cover_url=str(book_meta.get("cover") or ""),
        intro=str(book_meta.get("intro") or ""),
        progress_pct=progress_pct,
        status="finished" if progress_pct == 100 else "reading",
        chapters=chapters,
        evidence=evidence,
        crowd_evidence=crowd_evidence,
        review_checkpoint=reviews if reviews.get("is_complete") is False else None,
        metadata={
            "is_complete": complete, "truncated_reason": reason, "next_cursor": reviews.get("next_cursor"),
            "deepLink": book_meta.get("deepLink", ""),
            "newRating": book_meta.get("newRating"),
            "wordCount": book_meta.get("wordCount"),
            "category": book_meta.get("category", ""),
        },
    )
