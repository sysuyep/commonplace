"""Kindle 输入解析器：支持 My Clippings.txt（自动去重按书拆分）及 Notebook HTML / CSV。"""

from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from html.parser import HTMLParser
from typing import Any

from ..models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from .base import parse_flexible_date, stable_hash

CLIPPING_SEP = "=========="
TITLE_AUTHOR_RE = re.compile(r"^(?P<title>.+?)\s*[\(\（](?P<author>[^)\）]+)[\)\）]\s*$")
LOC_RE = re.compile(r"(?:位置|Location)\s*#?\s*(\d+)(?:\s*-\s*(\d+))?", re.IGNORECASE)
PAGE_RE = re.compile(r"(?:第\s*(\d+)(?:\s*-\s*(\d+))?\s*页|page\s*(\d+)(?:\s*-\s*(\d+))?)", re.IGNORECASE)


def _split_title_author(header: str) -> tuple[str, str]:
    cleaned = header.lstrip("\ufeff").strip()
    match = TITLE_AUTHOR_RE.match(cleaned)
    if match:
        return match.group("title").strip(), match.group("author").strip()
    return cleaned, ""


def _parse_loc_range(meta_line: str) -> tuple[int, int, str]:
    loc = LOC_RE.search(meta_line)
    if loc:
        start = int(loc.group(1))
        end = int(loc.group(2) or start)
        return start, end, f"loc:{start}-{end}"
    page = PAGE_RE.search(meta_line)
    if page:
        start = int(page.group(1) or page.group(3))
        end = int(page.group(2) or page.group(4) or start)
        return start, end, f"page:{start}-{end}"
    return 0, 0, ""


def parse_kindle_clippings(raw_text: str) -> list[NormalizedBookPayload]:
    """
    解析 Kindle 的 My Clippings.txt：
    - 按书名拆分为多本 NormalizedBookPayload
    - 过滤书签和空白项
    - 合并同一位置区间内反复微调导致的重复高亮（保留更完整或最新一条）
    - 将同位置笔记挂接到对应高亮上
    """
    blocks = (raw_text or "").replace("\r\n", "\n").split(CLIPPING_SEP)
    by_book: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for block in blocks:
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if len(lines) < 3:
            continue
        title, author = _split_title_author(lines[0])
        meta_line = lines[1]
        body = "\n".join(lines[2:]).strip()
        if not body:
            continue

        lower_meta = meta_line.lower()
        if "书签" in meta_line or "bookmark" in lower_meta:
            continue
        is_note = ("笔记" in meta_line) or ("your note" in lower_meta) or (" note " in f" {lower_meta} ")
        start, end, loc_str = _parse_loc_range(meta_line)
        date_part = meta_line.split("|")[-1].strip() if "|" in meta_line else ""
        created_at = parse_flexible_date(date_part)
        by_book[(title, author)].append(
            {
                "is_note": is_note,
                "start": start,
                "end": end,
                "location": loc_str,
                "created_at": created_at,
                "body": body,
            }
        )

    payloads: list[NormalizedBookPayload] = []
    for (title, author), entries in by_book.items():
        highlights: list[dict[str, Any]] = []
        notes: list[dict[str, Any]] = []
        for entry in entries:
            if entry["is_note"]:
                notes.append(entry)
                continue
            # 去重：如果新条目与已有条目位置重叠且去除标点后互为包含，保留更完整或较新版本
            replaced = False
            entry_norm = re.sub(r"[\s，。！？；：、,.!?;:'\"“”‘’（）()]+", "", entry["body"])
            for idx, prev in enumerate(highlights):
                prev_norm = re.sub(r"[\s，。！？；：、,.!?;:'\"“”‘’（）()]+", "", prev["body"])
                same_region = (
                    entry["start"] > 0
                    and prev["start"] > 0
                    and abs(entry["start"] - prev["start"]) <= 5
                    and bool(entry_norm)
                    and bool(prev_norm)
                    and (entry_norm in prev_norm or prev_norm in entry_norm)
                )
                if same_region:
                    if len(entry_norm) >= len(prev_norm):
                        highlights[idx] = entry
                    replaced = True
                    break
            if not replaced:
                highlights.append(entry)

        # 将同位置笔记附加到高亮
        attached_notes: set[int] = set()
        for hl in highlights:
            hl["thought"] = ""
            for n_idx, note in enumerate(notes):
                if n_idx in attached_notes:
                    continue
                if hl["start"] > 0 and note["start"] > 0 and hl["start"] - 2 <= note["start"] <= hl["end"] + 5:
                    hl["thought"] = (f"{hl['thought']}\n{note['body']}").strip()
                    attached_notes.add(n_idx)

        evidence: list[NormalizedEvidence] = []
        for hl in highlights:
            uid = f"kclip:{stable_hash(title, hl['location'], hl['body'][:64])}"
            evidence.append(
                NormalizedEvidence(
                    source_uid=uid,
                    kind="thought" if hl["thought"] else "highlight",
                    chapter_title="Kindle 剪贴集",
                    quote_text=hl["body"],
                    thought_text=hl["thought"],
                    location=hl["location"],
                    created_at=hl["created_at"],
                )
            )
        for n_idx, note in enumerate(notes):
            if n_idx in attached_notes:
                continue
            uid = f"kclip_note:{stable_hash(title, note['location'], note['body'][:64])}"
            evidence.append(
                NormalizedEvidence(
                    source_uid=uid,
                    kind="note",
                    chapter_title="Kindle 剪贴集",
                    quote_text="",
                    thought_text=note["body"],
                    location=note["location"],
                    created_at=note["created_at"],
                )
            )

        if evidence:
            payloads.append(
                NormalizedBookPayload(
                    source_platform="kindle_clippings",
                    external_book_id=f"kindle:{stable_hash(title, author)}",
                    title=title,
                    author=author,
                    evidence=evidence,
                )
            )
    return payloads


class _KindleNotebookHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.class_stack: list[str] = []
        self.buffer: list[str] = []
        self.title = ""
        self.author = ""
        self.items: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        cls = (attr_map.get("class") or "").strip()
        self.class_stack.append(cls)
        if cls in {"bookTitle", "authors", "sectionHeading", "noteHeading", "noteText"}:
            self.buffer = []

    def handle_data(self, data: str) -> None:
        if any(c in {"bookTitle", "authors", "sectionHeading", "noteHeading", "noteText"} for c in self.class_stack):
            self.buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self.class_stack:
            return
        cls = self.class_stack.pop()
        if cls in {"bookTitle", "authors", "sectionHeading", "noteHeading", "noteText"}:
            text = re.sub(r"\s+", " ", "".join(self.buffer)).strip()
            self.buffer = []
            if cls == "bookTitle" and text:
                self.title = text
            elif cls == "authors" and text:
                self.author = text
            elif text:
                self.items.append((cls, text))


def parse_kindle_notebook_html(raw_html: str) -> NormalizedBookPayload:
    """解析 Kindle App / 设备导出的 Notebook HTML 文件（带完整章节标题）。"""
    parser = _KindleNotebookHTMLParser()
    parser.feed(raw_html or "")
    title = parser.title or "Kindle 导出的书籍"
    author = parser.author

    current_chapter = "未分章节"
    chapters_seen: list[str] = []
    evidence: list[NormalizedEvidence] = []
    pending_heading = ""

    for cls, text in parser.items:
        if cls == "sectionHeading":
            current_chapter = text
            if current_chapter not in chapters_seen:
                chapters_seen.append(current_chapter)
            pending_heading = ""
        elif cls == "noteHeading":
            pending_heading = text
        elif cls == "noteText":
            is_note = "note" in pending_heading.lower() or "笔记" in pending_heading
            _, _, loc_str = _parse_loc_range(pending_heading)
            if is_note and evidence and not evidence[-1].thought_text:
                evidence[-1].thought_text = text
                evidence[-1].kind = "thought"
            else:
                uid = f"khtml:{stable_hash(title, current_chapter, loc_str, text[:64])}"
                evidence.append(
                    NormalizedEvidence(
                        source_uid=uid,
                        kind="note" if is_note else "highlight",
                        chapter_title=current_chapter,
                        quote_text="" if is_note else text,
                        thought_text=text if is_note else "",
                        location=loc_str,
                    )
                )
            pending_heading = ""

    chapters = [
        NormalizedChapter(chapter_uid=f"khtml_ch_{idx}", chapter_idx=idx, title=ch)
        for idx, ch in enumerate(chapters_seen, start=1)
    ]
    return NormalizedBookPayload(
        source_platform="kindle_html",
        external_book_id=f"khtml:{stable_hash(title, author)}",
        title=title,
        author=author,
        chapters=chapters,
        evidence=evidence,
    )


def parse_kindle_notebook_csv(raw_csv: str, *, title_hint: str = "", author_hint: str = "") -> NormalizedBookPayload:
    """解析 Kindle App 导出的 CSV 笔记本。"""
    reader = csv.reader(io.StringIO(raw_csv or ""))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    title = title_hint.strip() or "Kindle CSV 书籍"
    author = author_hint.strip()

    header_idx = 0
    for idx, row in enumerate(rows[:10]):
        joined = " ".join(row).lower()
        if "annotation" in joined or "标注" in joined:
            header_idx = idx
            break
        if idx == 1 and row and not title_hint:
            title = row[0].strip()
        if idx == 2 and row and not author_hint:
            author = re.sub(r"^by\s+", "", row[0].strip(), flags=re.I)

    evidence: list[NormalizedEvidence] = []
    for row in rows[header_idx + 1 :]:
        if len(row) < 4:
            continue
        ann_type = row[0].strip().lower()
        location = row[1].strip()
        text = row[3].strip()
        if not text:
            continue
        is_note = "note" in ann_type or "笔记" in ann_type
        if is_note and evidence and not evidence[-1].thought_text:
            evidence[-1].thought_text = text
            evidence[-1].kind = "thought"
            continue
        uid = f"kcsv:{stable_hash(title, location, text[:64])}"
        evidence.append(
            NormalizedEvidence(
                source_uid=uid,
                kind="note" if is_note else "highlight",
                chapter_title="Kindle 笔记",
                quote_text="" if is_note else text,
                thought_text=text if is_note else "",
                location=location,
            )
        )

    return NormalizedBookPayload(
        source_platform="kindle_csv",
        external_book_id=f"kcsv:{stable_hash(title, author)}",
        title=title,
        author=author,
        evidence=evidence,
    )
