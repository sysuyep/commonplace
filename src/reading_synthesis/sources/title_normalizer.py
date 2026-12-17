"""书名主副标题清洗与国际标准书号（ISBN-10 / ISBN-13）校验转换。"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

EDITION_PARENS_RE = re.compile(
    r"[\(\（\[【][^)\）\]】]{1,28}(?:版|修订|增订|珍藏|全译|典藏|精装|平装|译本|插图|畅销|套装|Kindle|ebook|edition|revised|updated|anniversary)[^)\）\]】]*[\)\）\]】]",
    re.IGNORECASE,
)
BOOK_BRACKETS_RE = re.compile(r"^[《〈「『\"]+|[》〉」』\"]+$")
SUBTITLE_SPLIT_RE = re.compile(r"\s*[:：—\-–]{1,2}\s*")


AUTHOR_NATIONALITY_RE = re.compile(r"[\[【\(（][^\]】\)）]{1,8}[\]】\)）]\s*")
AUTHOR_ROLE_SUFFIX_RE = re.compile(r"(?:等)?\s*(?:著|编著|编|译|主编|整理|合著|口述)$")


def _extract_author_candidates(author: str) -> list[str]:
    """从作者字段提取用于书名尾部去重的干净作者候选列表（长匹配优先）。"""
    raw = unicodedata.normalize("NFKC", str(author or "")).strip()
    if not raw or raw in {"佚名", "未知", "Unknown"}:
        return []
    cleaned = AUTHOR_NATIONALITY_RE.sub("", raw).strip()
    candidates: list[str] = []

    def _add(token: str) -> None:
        t = AUTHOR_ROLE_SUFFIX_RE.sub("", token.strip()).strip()
        if len(t) >= 2 and t not in candidates:
            candidates.append(t)

    _add(cleaned)
    for part in re.split(r"[\s/、,，;；]+", cleaned):
        _add(part)
    # 按长度降序，优先匹配完整作者串
    candidates.sort(key=len, reverse=True)
    return candidates


def strip_redundant_author_from_title(title: str, author: str = "") -> str:
    """去除书名尾部经明确分隔符（空格 / 斜杠 / 间隔号 / 括号）附带的重复作者名，保留书名本身包含的作者词。"""
    text = str(title or "").strip()
    if not text or not author:
        return text
    candidates = _extract_author_candidates(author)
    if not candidates:
        return text

    for cand in candidates:
        escaped = re.escape(cand)
        # 情况 1：书名尾部以空白、/、·、—、| 等明确分隔符接作者名（可选“著/编/译”后缀），如“领导力沉思录 刘澜”
        m_sep = re.match(
            rf"^(.+?)(?:\s+|[\s]*[/·|—–-][\s]*){escaped}(?:\s*(?:著|编著|编|译|等))?$",
            text,
            flags=re.IGNORECASE,
        )
        if m_sep:
            trimmed = m_sep.group(1).strip()
            if len(trimmed) >= 2:
                return trimmed
        # 情况 2：书名尾部以括号附带作者名，如“领导力沉思录（刘澜 著）”
        m_paren = re.match(
            rf"^(.+?)\s*[\(（]\s*{escaped}(?:\s*(?:著|编著|编|译|等))?\s*[\)）]$",
            text,
            flags=re.IGNORECASE,
        )
        if m_paren:
            trimmed = m_paren.group(1).strip()
            if len(trimmed) >= 2:
                return trimmed
    return text


def clean_book_title(raw_title: str, author: str = "") -> str:
    """去除书名号、版本括号说明、长副标题与尾部重复作者名，得到适合跨站检索和展示的主书名。"""
    text = unicodedata.normalize("NFKC", raw_title or "").strip()
    text = BOOK_BRACKETS_RE.sub("", text).strip()
    text = EDITION_PARENS_RE.sub("", text).strip()
    if not text:
        return ""
    parts = SUBTITLE_SPLIT_RE.split(text, maxsplit=1)
    primary = parts[0].strip()
    # 防止过短前缀误切（如 "AI: 未来"）
    result = primary if len(primary) >= 2 else text
    return strip_redundant_author_from_title(result, author)


def normalize_isbn(value: Any) -> str:
    candidate = re.sub(r"[^0-9Xx]", "", str(value or "").strip()).upper()
    return candidate if len(candidate) in {10, 13} else ""


def valid_isbn10(value: str) -> bool:
    if not re.fullmatch(r"[0-9]{9}[0-9X]", value):
        return False
    total = sum((10 - idx) * (10 if ch == "X" else int(ch)) for idx, ch in enumerate(value))
    return total % 11 == 0


def valid_isbn13(value: str) -> bool:
    if not re.fullmatch(r"[0-9]{13}", value):
        return False
    total = sum(int(ch) * (1 if idx % 2 == 0 else 3) for idx, ch in enumerate(value[:12]))
    return (10 - total % 10) % 10 == int(value[-1])


def isbn10_to_13(value: str) -> str:
    core = "978" + value[:9]
    total = sum(int(ch) * (1 if idx % 2 == 0 else 3) for idx, ch in enumerate(core))
    return core + str((10 - total % 10) % 10)


def isbn13_to_10(value: str) -> str:
    if not value.startswith("978"):
        return ""
    core = value[3:12]
    total = sum((10 - idx) * int(ch) for idx, ch in enumerate(core))
    check = (11 - total % 11) % 11
    return core + ("X" if check == 10 else str(check))


def parse_isbn_pair(raw: Any) -> tuple[str, str]:
    """校验并返回 (isbn13, isbn10)；无效时返回空字符串对。"""
    candidate = normalize_isbn(raw)
    if len(candidate) == 13 and valid_isbn13(candidate):
        return candidate, isbn13_to_10(candidate)
    if len(candidate) == 10 and valid_isbn10(candidate):
        return isbn10_to_13(candidate), candidate
    return "", ""


def find_first_isbn(value: Any) -> str:
    if isinstance(value, str):
        for match in re.findall(r"(?:97[89][\s-]?)?\d[\d\s-]{7,15}[\dXx]", value):
            candidate = normalize_isbn(match)
            if (len(candidate) == 10 and valid_isbn10(candidate)) or (
                len(candidate) == 13 and valid_isbn13(candidate)
            ):
                return candidate
        return ""
    if isinstance(value, dict):
        for key in ("isbn13", "isbn", "ISBN", "identifier", "bookIsbn"):
            found = find_first_isbn(value.get(key))
            if found:
                return found
        for nested in value.values():
            found = find_first_isbn(nested)
            if found:
                return found
    if isinstance(value, list):
        for nested in value:
            found = find_first_isbn(nested)
            if found:
                return found
    return ""
