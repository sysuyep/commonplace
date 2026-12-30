#!/usr/bin/env python3
"""Build a compact Markdown context pack around aligned WeRead highlights."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def quote_markdown(text: str) -> str:
    return "\n".join(f"> {line}" if line else ">" for line in str(text).splitlines())


def same_chapter(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("chapter_seq") is not None and right.get("chapter_seq") is not None:
        return int(left["chapter_seq"]) == int(right["chapter_seq"])
    return str(left.get("chapter", "")) == str(right.get("chapter", ""))


def chapter_key_of(paragraph: dict[str, Any]) -> tuple[int | None, str]:
    seq = paragraph.get("chapter_seq")
    return (int(seq) if seq is not None else None, str(paragraph.get("chapter", "")))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paragraphs", type=Path, required=True)
    parser.add_argument("--alignment", type=Path, required=True)
    parser.add_argument("--before", type=int, default=2)
    parser.add_argument("--after", type=int, default=3)
    parser.add_argument("--max-chars", type=int, default=7000, help="Maximum context characters per merged block")
    parser.add_argument("--ids", help="Comma-separated bookmark IDs; default is all matched highlights")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    paragraphs = sorted(read_jsonl(args.paragraphs), key=lambda item: int(item["seq"]))
    report = json.loads(args.alignment.read_text(encoding="utf-8"))
    summary = report.get("summary") or {}
    edition_status = summary.get("edition_status")
    applied = summary.get("applied")
    if edition_status in {"rejected_low_match", "no_fulltext"} or (
        edition_status == "needs_confirmation" and not applied
    ):
        print(
            json.dumps(
                {
                    "ok": False,
                    "applied": False,
                    "edition_status": edition_status,
                    "requires_confirmation": bool(summary.get("requires_confirmation", False)),
                    "message": summary.get("message") or "当前版本尚未确认或匹配率不足，未生成电子书上下文包。",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        raise SystemExit(1)

    selected_ids = {item.strip() for item in args.ids.split(",")} if args.ids else None
    positions = {int(item["seq"]): index for index, item in enumerate(paragraphs)}
    candidates = []
    unmatched = []
    for item in report.get("alignments", []):
        bookmark_id = str(item.get("bookmark_id", ""))
        if selected_ids is not None and bookmark_id not in selected_ids:
            continue
        if item.get("status") == "unmatched" or item.get("seq_start") is None:
            unmatched.append(item)
            continue
        start_index = positions.get(int(item["seq_start"]))
        end_index = positions.get(int(item["seq_end"]))
        if start_index is None or end_index is None:
            unmatched.append(item)
            continue
        anchor = paragraphs[start_index]
        chapter = str(anchor.get("chapter", ""))
        chapter_seq = anchor.get("chapter_seq")
        chapter_key = chapter_key_of(anchor)
        left = start_index
        steps = max(0, args.before)
        while left > 0 and steps and same_chapter(paragraphs[left - 1], anchor):
            left -= 1
            steps -= 1
        right = end_index
        steps = max(0, args.after)
        while right + 1 < len(paragraphs) and steps and same_chapter(paragraphs[right + 1], anchor):
            right += 1
            steps -= 1
        candidates.append(
            {
                "chapter": chapter,
                "chapter_seq": int(chapter_seq) if chapter_seq is not None else None,
                "chapter_key": chapter_key,
                "left": left,
                "right": right,
                "highlights": [item],
            }
        )

    merged: list[dict[str, Any]] = []
    for item in sorted(
        candidates,
        key=lambda value: (
            value["chapter_seq"] if value["chapter_seq"] is not None else value["left"],
            value["left"],
            value["right"],
        ),
    ):
        if merged and merged[-1]["chapter_key"] == item["chapter_key"] and item["left"] <= merged[-1]["right"] + 1:
            merged[-1]["right"] = max(merged[-1]["right"], item["right"])
            merged[-1]["highlights"].extend(item["highlights"])
        else:
            merged.append(item)

    lines = [
        "# 电子书上下文包",
        "",
        "> 仅包含与微信读书划线命中的局部段落。引用为微信读书逐字原文，电子书上下文来自已对齐版本。",
        "",
    ]
    chapter_groups: dict[tuple[int | None, str], list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[tuple[int | None, str]] = []
    chapter_titles: dict[tuple[int | None, str], str] = {}
    for item in merged:
        key = item["chapter_key"]
        if key not in chapter_groups:
            chapter_order.append(key)
            chapter_titles[key] = item["chapter"]
        chapter_groups[key].append(item)
    for key in chapter_order:
        chapter = chapter_titles[key]
        lines.extend([f"## {chapter or '未命名章节'}", ""])
        for block_number, block in enumerate(chapter_groups[key], 1):
            lines.extend([f"### 上下文 {block_number}", "", "**对应划线**", ""])
            seen: set[str] = set()
            for highlight in block["highlights"]:
                bookmark_id = str(highlight.get("bookmark_id", ""))
                if bookmark_id in seen:
                    continue
                seen.add(bookmark_id)
                lines.append(f"`{bookmark_id}` · {highlight.get('status')} · {highlight.get('score')}")
                lines.append(quote_markdown(str(highlight.get("text", ""))))
                lines.append("")
            lines.extend(["**电子书上下文**", ""])
            used = 0
            for paragraph in paragraphs[block["left"] : block["right"] + 1]:
                text = str(paragraph.get("text", ""))
                if used + len(text) > max(200, args.max_chars):
                    lines.append("_[上下文达到字符上限，后续段落已省略]_\n")
                    break
                location = f"段落 {paragraph['seq']}"
                if paragraph.get("page"):
                    location += f" · PDF 第 {paragraph['page']} 页"
                lines.extend([f"**{location}**", text, ""])
                used += len(text)
    if unmatched:
        lines.extend(["## 未匹配划线（依据有限）", "", "> 以下划线未在当前电子书中定位到可靠原文段落，当前仅含平台划线，依据有限。", ""])
        for item in unmatched:
            lines.extend([f"`{item.get('bookmark_id')}`", quote_markdown(str(item.get("text", ""))), ""])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "out": str(args.out.resolve()),
                "matched_highlights": sum(len(item["highlights"]) for item in merged),
                "merged_context_blocks": len(merged),
                "unmatched_highlights": len(unmatched),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

