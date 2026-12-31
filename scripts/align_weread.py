#!/usr/bin/env python3
"""Align WeRead highlights to extracted ebook paragraphs and report edition compatibility."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


PUNCTUATION_RE = re.compile(r"[\s\u3000，。！？；：、,.!?;:'\"“”‘’（）()【】\[\]《》〈〉—…·\-]+")
REJECT_THRESHOLD = 0.55
CONFIRM_THRESHOLD = 0.85


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "").lower()
    value = re.sub(r"[\[【](?:插图|图片|图)[\]】]", "", value)
    value = re.sub(r"[\[【]\d{1,4}[\]】]", "", value)
    return PUNCTUATION_RE.sub("", value)


def similarity(left: str, right: str) -> float:
    left_n, right_n = normalize(left), normalize(right)
    if not left_n or not right_n:
        return 0.0
    if left_n in right_n or right_n in left_n:
        return min(len(left_n), len(right_n)) / max(len(left_n), len(right_n))
    return SequenceMatcher(None, left_n, right_n, autojunk=False).ratio()


def grams(value: str, width: int = 3) -> set[str]:
    if len(value) <= width:
        return {value} if value else set()
    return {value[index : index + width] for index in range(len(value) - width + 1)}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return sorted(records, key=lambda item: int(item["seq"]))


def same_chapter(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("chapter_seq") is not None and right.get("chapter_seq") is not None:
        return int(left["chapter_seq"]) == int(right["chapter_seq"])
    return str(left.get("chapter", "")) == str(right.get("chapter", ""))


def make_windows(paragraphs: list[dict[str, Any]], size: int) -> list[dict[str, Any]]:
    by_chapter: dict[tuple[int | None, str], list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[tuple[int | None, str]] = []
    for item in paragraphs:
        chapter = str(item.get("chapter", ""))
        chapter_seq = item.get("chapter_seq")
        key = (int(chapter_seq) if chapter_seq is not None else None, chapter)
        if key not in by_chapter:
            chapter_order.append(key)
        by_chapter[key].append(item)
    windows: list[dict[str, Any]] = []
    for key in chapter_order:
        chapter_seq, chapter = key
        items = by_chapter[key]
        for start in range(len(items)):
            selected = items[start : start + size]
            text = "".join(item.get("text", "") for item in selected)
            normalized = normalize(text)
            if not normalized:
                continue
            windows.append(
                {
                    "chapter": chapter,
                    "chapter_seq": chapter_seq,
                    "seq_start": selected[0]["seq"],
                    "seq_end": selected[-1]["seq"],
                    "items": selected,
                    "normalized": normalized,
                    "grams": grams(normalized),
                }
            )
    return windows


def refine_span(
    target: str,
    weread_chapter: str,
    window: dict[str, Any],
    *,
    exact: bool,
) -> dict[str, Any]:
    """Find the smallest exact span or strongest fuzzy span inside a search window."""
    items = window["items"]
    target_grams = grams(target)
    candidates: list[dict[str, Any]] = []
    for width in range(1, len(items) + 1):
        for start in range(0, len(items) - width + 1):
            selected = items[start : start + width]
            normalized = normalize("".join(str(item.get("text", "")) for item in selected))
            if not normalized:
                continue
            if exact:
                if target not in normalized:
                    continue
                candidates.append(
                    {
                        "seq_start": selected[0]["seq"],
                        "seq_end": selected[-1]["seq"],
                        "span_size": width,
                        "extra_chars": max(0, len(normalized) - len(target)),
                        "sequence": 1.0,
                        "jaccard": 1.0,
                        "chapter_score": similarity(weread_chapter, window["chapter"]),
                        "score": 1.0,
                    }
                )
                continue
            selected_grams = grams(normalized)
            overlap = len(target_grams & selected_grams)
            union = len(target_grams | selected_grams) or 1
            jaccard = overlap / union
            sequence = SequenceMatcher(None, target, normalized, autojunk=False).ratio()
            chapter_score = similarity(weread_chapter, window["chapter"])
            score = sequence * 0.72 + jaccard * 0.20 + chapter_score * 0.08
            candidates.append(
                {
                    "seq_start": selected[0]["seq"],
                    "seq_end": selected[-1]["seq"],
                    "span_size": width,
                    "extra_chars": abs(len(normalized) - len(target)),
                    "sequence": sequence,
                    "jaccard": jaccard,
                    "chapter_score": chapter_score,
                    "score": score,
                }
            )
        if exact and candidates:
            break
    if not candidates:
        return {
            "seq_start": window["seq_start"],
            "seq_end": window["seq_end"],
            "span_size": len(items),
            "extra_chars": abs(len(window["normalized"]) - len(target)),
            "sequence": 0.0,
            "jaccard": 0.0,
            "chapter_score": similarity(weread_chapter, window["chapter"]),
            "score": 0.0,
        }
    if exact:
        return min(
            candidates,
            key=lambda item: (
                item["span_size"],
                item["extra_chars"],
                -item["chapter_score"],
                item["seq_start"],
            ),
        )
    return max(
        candidates,
        key=lambda item: (
            item["score"],
            -item["span_size"],
            -item["extra_chars"],
            -item["seq_start"],
        ),
    )


def best_metadata_score(manifest: dict[str, Any], bookmarks: dict[str, Any]) -> dict[str, Any]:
    provided = manifest.get("metadata", {}) or {}
    expected = bookmarks.get("book", {}) or {}
    provided_title = str(provided.get("title", "")).strip()
    expected_title = str(expected.get("title", "")).strip()
    provided_author = str(provided.get("author", "")).strip()
    expected_author = str(expected.get("author", "")).strip()
    provided_translator = str(provided.get("translator", "")).strip()
    expected_translator = str(expected.get("translator", "")).strip()

    title_score = similarity(provided_title, expected_title)
    author_score = similarity(provided_author, expected_author)
    translator_score = similarity(provided_translator, expected_translator)

    available_fields: list[str] = []
    available_scores: list[float] = []
    if provided_title and expected_title:
        available_fields.append("title")
        available_scores.append(title_score)
    if provided_author and expected_author:
        available_fields.append("author")
        available_scores.append(author_score)
    translator_mismatch = False
    if provided_translator and expected_translator:
        available_fields.append("translator")
        translator_mismatch = translator_score < 0.7

    combined = sum(available_scores) / len(available_scores) if available_scores else None
    metadata_conflict = bool(
        (provided_title and expected_title and title_score < 0.55)
        or (provided_author and expected_author and author_score < 0.55)
        or (combined is not None and combined < 0.55)
    )
    has_edition_difference = bool(translator_mismatch or metadata_conflict)
    return {
        "score": round(combined, 4) if combined is not None else None,
        "title_score": round(title_score, 4),
        "author_score": round(author_score, 4),
        "translator_score": round(translator_score, 4) if (provided_translator and expected_translator) else None,
        "translator_mismatch": translator_mismatch,
        "metadata_conflict": metadata_conflict,
        "has_edition_difference": has_edition_difference,
        "available_fields": available_fields,
        "provided": {
            "title": provided_title,
            "author": provided_author,
            "translator": provided_translator,
        },
        "expected": {
            "title": expected_title,
            "author": expected_author,
            "translator": expected_translator,
        },
    }


def align_one(
    highlight: dict[str, Any],
    weread_chapter: str,
    windows: list[dict[str, Any]],
    inverted: dict[str, list[int]],
) -> dict[str, Any]:
    text = str(highlight.get("markText", ""))
    target = normalize(text)
    base = {
        "bookmark_id": highlight.get("bookmarkId"),
        "chapter_uid": highlight.get("chapterUid"),
        "weread_chapter": weread_chapter,
        "text": text,
    }
    if not target:
        return {**base, "status": "unmatched", "score": 0.0}

    exact_indexes = [index for index, window in enumerate(windows) if target in window["normalized"]]
    if exact_indexes:
        refined: dict[tuple[int, int], tuple[dict[str, Any], dict[str, Any]]] = {}
        for index in exact_indexes:
            window = windows[index]
            span = refine_span(target, weread_chapter, window, exact=True)
            key = (int(span["seq_start"]), int(span["seq_end"]))
            refined[key] = (window, span)
        window, span = min(
            refined.values(),
            key=lambda item: (
                item[1]["span_size"],
                item[1]["extra_chars"],
                -item[1]["chapter_score"],
                item[1]["seq_start"],
            ),
        )
        return {
            **base,
            "status": "exact",
            "score": 1.0,
            "matched_chapter": window["chapter"],
            "chapter_seq": window.get("chapter_seq"),
            "seq_start": span["seq_start"],
            "seq_end": span["seq_end"],
            "span_size": span["span_size"],
            "chapter_score": round(span["chapter_score"], 4),
        }

    target_grams = grams(target)
    counts: Counter[int] = Counter()
    for gram in target_grams:
        counts.update(inverted.get(gram, []))
    candidates = [index for index, _ in counts.most_common(80)]
    if not candidates:
        candidates = list(range(min(len(windows), 200)))
    ranked_windows: list[tuple[float, int]] = []
    for index in candidates:
        window = windows[index]
        overlap = len(target_grams & window["grams"])
        union = len(target_grams | window["grams"]) or 1
        jaccard = overlap / union
        sequence = SequenceMatcher(None, target, window["normalized"], autojunk=False).ratio()
        chapter_score = similarity(weread_chapter, window["chapter"])
        score = sequence * 0.72 + jaccard * 0.20 + chapter_score * 0.08
        ranked_windows.append((score, index))
    threshold = 0.82 if len(target) < 12 else 0.66
    refined_candidates = [
        (windows[index], refine_span(target, weread_chapter, windows[index], exact=False))
        for _, index in sorted(ranked_windows, reverse=True)[:12]
    ]
    if not refined_candidates:
        return {**base, "status": "unmatched", "score": 0.0}
    window, span = max(
        refined_candidates,
        key=lambda item: (
            item[1]["score"],
            -item[1]["span_size"],
            -item[1]["extra_chars"],
        ),
    )
    if span["score"] < threshold:
        return {**base, "status": "unmatched", "score": round(span["score"], 4)}
    return {
        **base,
        "status": "near",
        "score": round(span["score"], 4),
        "matched_chapter": window["chapter"],
        "chapter_seq": window.get("chapter_seq"),
        "seq_start": span["seq_start"],
        "seq_end": span["seq_end"],
        "span_size": span["span_size"],
        "sequence_score": round(span["sequence"], 4),
        "trigram_score": round(span["jaccard"], 4),
        "chapter_score": round(span["chapter_score"], 4),
    }


def _evidence_key(item: dict[str, Any]) -> str:
    bookmark_id = str(item.get("bookmark_id") or "").strip()
    if bookmark_id:
        return bookmark_id
    raw = f"{item.get('chapter_uid') or ''}|{item.get('text') or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _extract_context_window(
    paragraphs: list[dict[str, Any]],
    positions: dict[int, int],
    item: dict[str, Any],
    *,
    before: int,
    after: int,
) -> dict[str, Any] | None:
    if item.get("status") == "unmatched" or item.get("seq_start") is None or item.get("seq_end") is None:
        return None
    start_index = positions.get(int(item["seq_start"]))
    end_index = positions.get(int(item["seq_end"]))
    if start_index is None or end_index is None:
        return None
    anchor = paragraphs[start_index]
    left = start_index
    steps = max(0, before)
    while left > 0 and steps and same_chapter(paragraphs[left - 1], anchor):
        left -= 1
        steps -= 1
    right = end_index
    steps = max(0, after)
    while right + 1 < len(paragraphs) and steps and same_chapter(paragraphs[right + 1], anchor):
        right += 1
        steps -= 1
    selected = paragraphs[left : right + 1]
    context_text = "\n\n".join(str(p.get("text", "")) for p in selected if str(p.get("text", "")).strip()).strip()
    if not context_text:
        return None
    return {
        "evidence_key": _evidence_key(item),
        "bookmark_id": item.get("bookmark_id"),
        "status": item.get("status"),
        "score": item.get("score"),
        "chapter": str(anchor.get("chapter", "")),
        "chapter_seq": anchor.get("chapter_seq"),
        "seq_start": int(item["seq_start"]),
        "seq_end": int(item["seq_end"]),
        "context_seq_start": int(selected[0]["seq"]),
        "context_seq_end": int(selected[-1]["seq"]),
        "context_text": context_text,
        "content_digest": hashlib.sha256(context_text.encode("utf-8")).hexdigest(),
    }


def _load_existing_contexts(out_path: Path, context_out: Path | None) -> dict[str, dict[str, Any]]:
    existing: dict[str, dict[str, Any]] = {}
    candidates: list[Path] = []
    if context_out is not None and context_out.is_file():
        candidates.append(context_out)
    if out_path.is_file():
        candidates.append(out_path)
    for path in candidates:
        suffix = path.suffix.lower()
        try:
            if suffix == ".jsonl":
                for line in path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    key = str(record.get("evidence_key") or record.get("bookmark_id") or "").strip()
                    if key and key not in existing:
                        existing[key] = record
            elif suffix == ".json":
                payload = json.loads(path.read_text(encoding="utf-8"))
                items = payload.get("items") if isinstance(payload, dict) and "items" in payload else payload.get("contexts", [])
                if isinstance(items, list):
                    for record in items:
                        if not isinstance(record, dict):
                            continue
                        key = str(record.get("evidence_key") or record.get("bookmark_id") or "").strip()
                        if key and key not in existing:
                            existing[key] = record
        except (OSError, ValueError, TypeError):
            continue
        if existing:
            break
    return existing


def _write_context_output(
    context_out: Path,
    *,
    edition_status: str,
    metadata: dict[str, Any],
    contexts: list[dict[str, Any]],
    unmatched: list[dict[str, Any]],
) -> None:
    context_out.parent.mkdir(parents=True, exist_ok=True)
    suffix = context_out.suffix.lower()
    if suffix == ".jsonl":
        with context_out.open("w", encoding="utf-8") as handle:
            for item in contexts:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    elif suffix == ".md":
        lines = ["# 电子书对齐上下文", ""]
        for item in contexts:
            lines.extend(
                [
                    f"## {item.get('chapter') or '未命名章节'} · `{item.get('bookmark_id')}`",
                    "",
                    item.get("context_text", ""),
                    "",
                ]
            )
        if unmatched:
            lines.extend(["## 未命中划线（依据有限）", ""])
            for item in unmatched:
                lines.append(f"- `{item.get('bookmark_id')}`：{item.get('text', '')}（依据有限）")
            lines.append("")
        context_out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    else:
        payload = {
            "schema_version": 1,
            "edition_status": edition_status,
            "metadata_alignment": metadata,
            "count": len(contexts),
            "items": contexts,
        }
        context_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--paragraphs", type=Path, required=True)
    parser.add_argument("--bookmarks", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--context-out", type=Path, help="Optional deduplicated context output (.json/.jsonl/.md)")
    parser.add_argument("--window-size", type=int, default=12)
    parser.add_argument("--before", type=int, default=2, help="Paragraphs before matched span")
    parser.add_argument("--after", type=int, default=3, help="Paragraphs after matched span")
    parser.add_argument(
        "--max-attach",
        type=int,
        default=None,
        help="Optional cap on written contexts; defaults to all matched highlights",
    )
    parser.add_argument(
        "--confirmed",
        action="store_true",
        help="Confirm writing contexts for 55%%-85%% partial matches or edition differences",
    )
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    bookmarks = json.loads(args.bookmarks.read_text(encoding="utf-8"))
    paragraphs = read_jsonl(args.paragraphs)
    chapter_map = {
        str(item.get("chapterUid")): str(item.get("title", ""))
        for item in bookmarks.get("chapters", [])
    }
    raw_highlights = bookmarks.get("updated", [])
    metadata = best_metadata_score(manifest, bookmarks)
    metadata_score = metadata["score"]
    metadata_missing = metadata_score is None
    has_edition_difference = bool(metadata.get("has_edition_difference"))

    if not paragraphs:
        alignments = [
            {
                "bookmark_id": item.get("bookmarkId"),
                "chapter_uid": item.get("chapterUid"),
                "weread_chapter": chapter_map.get(
                    str(item.get("chapterUid")), f"chapterUid {item.get('chapterUid') or ''}"
                ),
                "text": str(item.get("markText", "")),
                "status": "unmatched",
                "score": 0.0,
                "context_written": False,
                "limited_evidence": True,
                "basis_note": "电子书无可提取正文，当前依据有限，仅含平台划线。",
                "context_text": "",
            }
            for item in raw_highlights
        ]
        total = len(alignments)
        summary = {
            "total_evidence": total,
            "highlight_count": total,
            "matched_count": 0,
            "exact": 0,
            "near": 0,
            "unmatched": total,
            "context_written_count": 0,
            "uncovered_count": total,
            "exact_rate": 0.0,
            "match_rate": 0.0,
            "compatibility": "incompatible",
            "edition_status": "no_fulltext",
            "requires_confirmation": False,
            "applied": False,
            "confirmed": bool(args.confirmed),
            "created_context_blocks": 0,
            "updated_context_blocks": 0,
            "unchanged_context_blocks": 0,
            "low_sample_warning": total < 8,
            "metadata_missing": metadata_missing,
            "has_edition_difference": has_edition_difference,
            "message": "电子书无可提取正文段落，无法执行全文对齐，未写入任何语境。",
        }
        report = {
            "schema_version": 2,
            "manifest": str(args.manifest.resolve()),
            "paragraphs": str(args.paragraphs.resolve()),
            "bookmarks": str(args.bookmarks.resolve()),
            "metadata_alignment": metadata,
            "summary": summary,
            "alignments": alignments,
            "contexts": [],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            json.dumps(
                {
                    "ok": False,
                    "out": str(args.out.resolve()),
                    "context_out": str(args.context_out.resolve()) if args.context_out else None,
                    **summary,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        raise SystemExit(1)

    windows = make_windows(paragraphs, max(1, args.window_size))
    inverted: dict[str, list[int]] = defaultdict(list)
    for index, window in enumerate(windows):
        for gram in window["grams"]:
            inverted[gram].append(index)

    alignments = [
        align_one(
            item,
            chapter_map.get(str(item.get("chapterUid")), f"chapterUid {item.get('chapterUid') or ''}"),
            windows,
            inverted,
        )
        for item in raw_highlights
    ]
    counts = Counter(item["status"] for item in alignments)
    total = len(alignments)
    matched = counts["exact"] + counts["near"]
    match_rate = matched / total if total else 0.0
    exact_rate = counts["exact"] / total if total else 0.0

    if total == 0:
        compatibility = "incompatible"
        edition_status = "no_fulltext"
        ok = False
        applied = False
        requires_confirmation = False
        message = "未提供可对齐的平台划线，未写入语境。"
    elif match_rate < REJECT_THRESHOLD:
        compatibility = "incompatible"
        edition_status = "rejected_low_match"
        ok = False
        applied = False
        requires_confirmation = False
        message = (
            f"划线匹配率为 {match_rate * 100:.1f}%，低于 55% 最低要求，"
            "系统已拒绝采用该版本且未写入任何原文语境。"
        )
    elif match_rate < CONFIRM_THRESHOLD or has_edition_difference:
        compatibility = "partial"
        if args.confirmed:
            edition_status = "confirmed"
            ok = True
            applied = True
            requires_confirmation = False
            message = (
                f"已按用户确认采用当前版本（匹配率 {match_rate * 100:.1f}%），"
                "已为全部命中划线写入原文语境，未命中条目已标注依据有限。"
            )
        else:
            edition_status = "needs_confirmation"
            ok = True
            applied = False
            requires_confirmation = True
            reason = "存在译者或书目版本差异" if has_edition_difference else "处于 55%–85% 部分匹配区间"
            message = (
                f"划线匹配率为 {match_rate * 100:.1f}%，且{reason}。"
                "当前仅返回匹配报告，尚未写入任何原文语境；确认采用后请附加 --confirmed 重新执行。"
            )
    else:
        compatibility = "compatible"
        edition_status = "confirmed"
        ok = True
        applied = True
        requires_confirmation = False
        message = f"版本匹配可靠（匹配率 {match_rate * 100:.1f}%），已自动确认并为命中划线写入原文语境。"

    positions = {int(item["seq"]): index for index, item in enumerate(paragraphs)}
    existing_contexts = _load_existing_contexts(args.out, args.context_out) if applied else {}
    written_by_key: dict[str, dict[str, Any]] = {}
    written_order: list[str] = []
    created_blocks = 0
    updated_blocks = 0
    unchanged_blocks = 0
    attach_limit = args.max_attach if (args.max_attach is not None and args.max_attach >= 0) else None

    if applied:
        for item in alignments:
            if item["status"] == "unmatched":
                item["context_written"] = False
                item["limited_evidence"] = True
                item["basis_note"] = "未命中电子书原文，当前依据有限，仅含平台划线。"
                item["context_text"] = ""
                continue
            key = _evidence_key(item)
            if key in written_by_key:
                existing_record = written_by_key[key]
                item["context_written"] = True
                item["limited_evidence"] = False
                item["basis_note"] = "已与电子书原文对齐并附上下文。"
                item["context_text"] = existing_record["context_text"]
                item["context_seq_start"] = existing_record["context_seq_start"]
                item["context_seq_end"] = existing_record["context_seq_end"]
                continue
            if attach_limit is not None and len(written_order) >= attach_limit:
                item["context_written"] = False
                item["limited_evidence"] = True
                item["basis_note"] = "超过本次写入上限，暂未写入原文语境，当前依据有限。"
                item["context_text"] = ""
                continue
            record = _extract_context_window(
                paragraphs,
                positions,
                item,
                before=args.before,
                after=args.after,
            )
            if record is None:
                item["context_written"] = False
                item["limited_evidence"] = True
                item["basis_note"] = "未能提取有效原文段落，当前依据有限。"
                item["context_text"] = ""
                continue
            prior = existing_contexts.get(key)
            if prior is None:
                created_blocks += 1
            elif (
                prior.get("context_text") == record["context_text"]
                and prior.get("context_seq_start") == record["context_seq_start"]
                and prior.get("context_seq_end") == record["context_seq_end"]
            ):
                unchanged_blocks += 1
            else:
                updated_blocks += 1
            written_by_key[key] = record
            written_order.append(key)
            item["context_written"] = True
            item["limited_evidence"] = False
            item["basis_note"] = (
                "经用户确认采用部分匹配电子书原文语境。"
                if compatibility == "partial"
                else "已与电子书原文对齐并附上下文。"
            )
            item["context_text"] = record["context_text"]
            item["context_seq_start"] = record["context_seq_start"]
            item["context_seq_end"] = record["context_seq_end"]
    else:
        basis_text = (
            "匹配率低于 55%，版本已拒绝，未写入全文语境，当前依据有限。"
            if edition_status == "rejected_low_match"
            else "当前版本待用户确认，尚未写入全文语境，当前依据有限。"
        )
        for item in alignments:
            item["context_written"] = False
            item["limited_evidence"] = True
            item["basis_note"] = (
                "未命中电子书原文，当前依据有限，仅含平台划线。"
                if item["status"] == "unmatched"
                else basis_text
            )
            item["context_text"] = ""

    contexts = [written_by_key[key] for key in written_order]
    context_written_count = sum(1 for item in alignments if item.get("context_written"))
    uncovered_count = total - context_written_count

    if applied and args.context_out is not None:
        _write_context_output(
            args.context_out,
            edition_status=edition_status,
            metadata=metadata,
            contexts=contexts,
            unmatched=[item for item in alignments if not item.get("context_written")],
        )

    summary = {
        "total_evidence": total,
        "highlight_count": total,
        "matched_count": matched,
        "exact": counts["exact"],
        "near": counts["near"],
        "unmatched": counts["unmatched"],
        "context_written_count": context_written_count,
        "uncovered_count": uncovered_count,
        "exact_rate": round(exact_rate, 4),
        "match_rate": round(match_rate, 4),
        "compatibility": compatibility,
        "edition_status": edition_status,
        "requires_confirmation": requires_confirmation,
        "applied": applied,
        "confirmed": bool(args.confirmed),
        "created_context_blocks": created_blocks,
        "updated_context_blocks": updated_blocks,
        "unchanged_context_blocks": unchanged_blocks,
        "low_sample_warning": total < 8,
        "metadata_missing": metadata_missing,
        "has_edition_difference": has_edition_difference,
        "message": message,
    }
    report = {
        "schema_version": 2,
        "manifest": str(args.manifest.resolve()),
        "paragraphs": str(args.paragraphs.resolve()),
        "bookmarks": str(args.bookmarks.resolve()),
        "metadata_alignment": metadata,
        "summary": summary,
        "alignments": alignments,
        "contexts": contexts,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": ok,
                "out": str(args.out.resolve()),
                "context_out": str(args.context_out.resolve()) if args.context_out else None,
                **summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
