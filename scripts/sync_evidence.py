#!/usr/bin/env python3
"""Diff complete WeRead notes, update machine state, and render a folded evidence index."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def die(message: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False), file=sys.stderr)
    raise SystemExit(code)


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        die(f"Cannot read JSON file {path}: {exc}")
    if not isinstance(value, dict):
        die(f"Expected a JSON object in {path}")
    return value


def stable_fingerprint(value: dict[str, Any]) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# Mirror WeReadClient.fetch_all_reviews without importing the optional application.
# Offline batches map each requested synckey to the corresponding response.
def fetch_all_reviews(
    pages: dict[str, Any], book_id: str, max_pages: int = 40, *, resume: dict[str, Any] | None = None,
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
            data = pages[str(cursor)]
        except KeyError:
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


def prepare_sync(
    bookmarks: dict[str, Any], payload: dict[str, Any], previous: dict[str, Any], checkpoint: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    updated = bookmarks.get("updated")
    highlights = [item for item in (updated if isinstance(updated, list) else [])
                  if isinstance(item, dict) and item.get("bookmarkId")]
    book = bookmarks.get("book") or {}
    ids = {str(value) for value in [book.get("bookId"), payload.get("book_id"),
                                   *(item.get("bookId") for item in highlights)] if value}
    if len(ids) != 1:
        die("Missing or conflicting book_id")
    book_id = ids.pop()
    prior_id = previous.get("book_id") or (previous.get("book") or {}).get("bookId")
    if prior_id and str(prior_id) != book_id:
        die("State belongs to a different book")
    saved = None
    if checkpoint.exists():
        saved = load_json(checkpoint)
        digest = saved.pop("checkpoint_sha256", None)
        if digest != stable_fingerprint(saved) or saved.get("book_id") != book_id:
            die("Damaged or unrelated checkpoint. Use a separate state path.")
    if "pages" in payload:
        if not isinstance(payload["pages"], dict) or not payload.get("book_id"):
            die("Expected book_id and pages keyed by request cursor")
        resume = None
        cursor = payload.get("next_cursor")
        if cursor is not None:
            resume = saved or {}
            if (type(cursor) is not int or cursor < 0 or resume.get("next_cursor") != cursor
                    or resume.get("book_id") != book_id or resume.get("is_complete") is not False
                    or not isinstance(resume.get("reviews"), list)):
                die("Invalid checkpoint. Restart from the first page.")
        payload = fetch_all_reviews(payload["pages"], book_id, resume=resume)

    raw = payload.get("reviews")
    by_id = {}
    for entry in raw if isinstance(raw, list) else []:
        review = entry.get("review", entry) if isinstance(entry, dict) else None
        if isinstance(review, dict) and review.get("reviewId"):
            by_id.setdefault(str(review["reviewId"]), review)
    reviews = list(by_id.values())
    total = payload.get("totalCount", len(reviews))
    verified = (
        payload.get("is_complete") is True and payload.get("hasMore") in (0, "0")
        and not payload.get("truncated_reason") and payload.get("next_cursor") is None
        and isinstance(raw, list) and len(raw) == len(reviews)
        and str(total).isdecimal() and int(total) == len(reviews)
        and all(str(h.get("markText") or "").strip() for h in highlights)
        and all(str(r.get("content") or "").strip() or str(r.get("abstract") or "").strip()
                for r in reviews)
    )
    reason = payload.get("truncated_reason") or ("" if verified else "unverified_reviews")
    if (not isinstance(updated, list) or len(updated) != len(highlights)
            or bookmarks.get("hasMore", 0) not in (0, "0")):
        reason = "incomplete_bookmarks"
    cursor = payload.get("next_cursor")
    if (payload.get("is_complete") is False and type(cursor) is int and cursor >= 0
            and isinstance(raw, list) and len(raw) == len(reviews)
            and str(total).isdecimal() and isinstance(payload.get("visited_cursors"), list)
            and payload.get("book_id") == book_id):
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        pending = {**payload, "totalCount": int(total)}
        pending["checkpoint_sha256"] = stable_fingerprint(pending)
        with NamedTemporaryFile("w", dir=checkpoint.parent, encoding="utf-8", delete=False) as out:
            json.dump(pending, out, ensure_ascii=False)
        Path(out.name).replace(checkpoint)
    else:
        checkpoint.unlink(missing_ok=True)
    status = {"book_id": book_id, "is_complete": not reason, "applied": not reason,
              "truncated_reason": reason, "next_cursor": cursor}
    return status, highlights, reviews


def quote_lines(value: str, prefix: str) -> list[str]:
    lines = str(value).splitlines() or [""]
    return [f"{prefix}{line}" if line else prefix.rstrip() for line in lines]


def range_start(value: Any) -> int:
    try:
        return int(str(value or "").split("-", 1)[0])
    except ValueError:
        return 10**18


def render_markdown(
    chapters: list[dict[str, Any]],
    highlights: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
    highlight_keys: dict[tuple[str, str], str],
) -> str:
    ordered_chapters = sorted(
        chapters,
        key=lambda item: (range_start(item.get("chapterIdx")), str(item.get("title", ""))),
    )
    chapter_titles = {str(item.get("chapterUid")): str(item.get("title", "")) for item in ordered_chapters}
    chapter_order = [str(item.get("chapterUid")) for item in ordered_chapters]
    grouped_highlights: dict[str, list[dict[str, Any]]] = defaultdict(list)
    grouped_reviews: dict[str, list[dict[str, Any]]] = defaultdict(list)
    linked_reviews: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in highlights:
        grouped_highlights[str(item.get("chapterUid", ""))].append(item)
    for review in reviews:
        chapter_uid = str(review.get("chapterUid", ""))
        linked = highlight_keys.get((chapter_uid, str(review.get("range", ""))))
        if linked:
            linked_reviews[linked].append(review)
        else:
            grouped_reviews[chapter_uid].append(review)
    for items in grouped_highlights.values():
        items.sort(key=lambda item: (range_start(item.get("range")), int(item.get("createTime", 0) or 0)))
    for items in grouped_reviews.values():
        items.sort(key=lambda item: (range_start(item.get("range")), int(item.get("createTime", 0) or 0)))
    for chapter_uid in list(grouped_highlights) + list(grouped_reviews):
        if chapter_uid not in chapter_order:
            chapter_order.append(chapter_uid)

    lines = ["## 原文索引", "", "> [!info] 说明", "> 按章节保存微信读书逐字原文与个人想法；颜色、位置、时间和同步 ID 不在阅读视图中展示。", ""]
    for chapter_uid in chapter_order:
        chapter_highlights = grouped_highlights.get(chapter_uid, [])
        chapter_reviews = grouped_reviews.get(chapter_uid, [])
        if not chapter_highlights and not chapter_reviews:
            continue
        title = chapter_titles.get(chapter_uid) or next(
            (str(item.get("chapterName", "")) for item in chapter_reviews if item.get("chapterName")),
            "全书或未定位内容",
        )
        item_count = (
            len(chapter_highlights)
            + len(chapter_reviews)
            + sum(len(linked_reviews.get(str(item.get("bookmarkId", "")), [])) for item in chapter_highlights)
        )
        lines.extend([f"> [!note]- {title}（{item_count} 条）", ">"])
        for index, highlight in enumerate(chapter_highlights):
            lines.extend(quote_lines(str(highlight.get("markText", "")), "> > "))
            bookmark_id = str(highlight.get("bookmarkId", ""))
            for review in linked_reviews.get(bookmark_id, []):
                lines.extend([">", "> **我的想法：**"])
                lines.extend(quote_lines(str(review.get("content", "")), "> "))
            if index < len(chapter_highlights) - 1 or chapter_reviews:
                lines.extend([">", "> ---", ">"])
        for index, review in enumerate(chapter_reviews):
            abstract = str(review.get("abstract", "")).strip()
            if abstract:
                lines.extend(quote_lines(abstract, "> > "))
                lines.append(">")
            lines.append("> **我的想法：**")
            lines.extend(quote_lines(str(review.get("content", "")), "> "))
            if index < len(chapter_reviews) - 1:
                lines.extend([">", "> ---", ">"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bookmarks", type=Path, required=True, help="Complete /book/bookmarklist response")
    parser.add_argument("--reviews", type=Path, required=True, help="Verified aggregate or pages keyed by requested synckey")
    parser.add_argument("--state", type=Path, required=True, help="Persistent machine-state JSON")
    parser.add_argument("--changes", type=Path, required=True, help="Diff report for the current sync")
    parser.add_argument("--markdown-out", type=Path, required=True, help="Folded exact-source index")
    args = parser.parse_args()

    bookmarks = load_json(args.bookmarks)
    review_payload = load_json(args.reviews)
    previous = load_json(args.state) if args.state.is_file() else {}
    checkpoint = args.state.with_name(args.state.name + ".resume.json")
    paths = (args.state, args.changes, args.markdown_out, args.bookmarks, args.reviews, checkpoint)
    if len({path.resolve() for path in paths}) != len(paths):
        die("Use separate paths for inputs, outputs and checkpoint")
    status, highlights, reviews = prepare_sync(bookmarks, review_payload, previous, checkpoint)
    if not status["is_complete"]:
        report = {"ok": True, **status, "added": [], "modified": [], "deleted": []}
        args.changes.parent.mkdir(parents=True, exist_ok=True)
        args.changes.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return
    chapters = [item for item in bookmarks.get("chapters", []) if isinstance(item, dict)]
    chapter_titles = {str(item.get("chapterUid")): str(item.get("title", "")) for item in chapters}
    highlight_keys = {
        (str(item.get("chapterUid", "")), str(item.get("range", ""))): str(item.get("bookmarkId"))
        for item in highlights if item.get("chapterUid") and item.get("range")
    }

    evidence: dict[str, dict[str, Any]] = {}
    for item in highlights:
        bookmark_id = str(item["bookmarkId"])
        value = {
            "kind": "highlight",
            "source_id": bookmark_id,
            "chapter_uid": item.get("chapterUid"),
            "chapter": chapter_titles.get(str(item.get("chapterUid", "")), ""),
            "text": str(item.get("markText", "")),
            "range": item.get("range"),
            "create_time": item.get("createTime"),
        }
        value["fingerprint"] = stable_fingerprint(value)
        evidence[f"highlight:{bookmark_id}"] = value
    for item in reviews:
        review_id = str(item["reviewId"])
        chapter_uid = str(item.get("chapterUid", ""))
        value = {
            "kind": "thought",
            "source_id": review_id,
            "chapter_uid": item.get("chapterUid"),
            "chapter": chapter_titles.get(chapter_uid) or str(item.get("chapterName", "")),
            "abstract": str(item.get("abstract", "")),
            "content": str(item.get("content", "")),
            "range": item.get("range"),
            "linked_bookmark_id": highlight_keys.get((chapter_uid, str(item.get("range", "")))),
            "create_time": item.get("createTime"),
        }
        value["fingerprint"] = stable_fingerprint(value)
        evidence[f"thought:{review_id}"] = value

    previous_evidence = previous.get("evidence", {}) if isinstance(previous.get("evidence", {}), dict) else {}
    added = sorted(set(evidence) - set(previous_evidence))
    deleted = sorted(set(previous_evidence) - set(evidence))
    modified = sorted(
        key
        for key in set(evidence) & set(previous_evidence)
        if evidence[key].get("fingerprint") != previous_evidence[key].get("fingerprint")
    )
    changed_chapters = sorted(
        {
            str(record.get("chapter", ""))
            for key in added + modified + deleted
            for record in [evidence.get(key) or previous_evidence.get(key) or {}]
            if record.get("chapter")
        }
    )
    timestamp = datetime.now(timezone.utc).isoformat()
    book = bookmarks.get("book", {}) if isinstance(bookmarks.get("book", {}), dict) else {}
    state = {
        "schema_version": 1,
        "updated_at": timestamp,
        "book": book,
        "book_id": status["book_id"],
        "evidence": evidence,
    }
    changes = {
        "schema_version": 1,
        "synced_at": timestamp,
        **status,
        "summary": {
            "current_evidence": len(evidence),
            "added": len(added),
            "modified": len(modified),
            "deleted": len(deleted),
            "changed_chapters": changed_chapters,
        },
        "added": added,
        "modified": modified,
        "deleted": deleted,
    }

    for path in (args.state, args.changes, args.markdown_out):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.state.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.changes.write_text(json.dumps(changes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.markdown_out.write_text(
        render_markdown(chapters, highlights, reviews, highlight_keys),
        encoding="utf-8",
    )
    print(json.dumps({"ok": True, **status, **changes["summary"], "state": str(args.state.resolve())}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
