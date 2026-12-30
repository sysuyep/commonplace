"""输入总线公共工具：稳定指纹、高歧义划线评分与时间规范化。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

PRONOUN_OPENERS = (
    "它", "这", "那", "其", "前者", "后者", "上述", "这种", "那种", "如此", "这一点",
    "他们", "她们", "它们", "这一", "那一", "由此", "于是", "因此", "但是", "然而",
    "this ", "that ", "these ", "those ", "it ", "they ", "such ", "however",
)


def stable_hash(*parts: Any, length: int = 16) -> str:
    payload = json.dumps([str(p or "").strip() for p in parts], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:length]


def _normalize_uid_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


class StableUidTracker:
    """
    基于内容、章节、位置与同内容出现次序生成稳定记录编号（不依赖全局列表顺序号）：
    - 存在平台原始记录编号时优先原样保留；
    - 缺失原始编号时按 (书目, 章节, 位置, 内容) 计数，前插新记录或调换章节顺序均不引起旧编号漂移；
    - 同章出现重复句子时按出现次序生成区分编号，重复导入同一文本保持幂等。
    """

    def __init__(self, prefix: str, *, book_key: str = "") -> None:
        self.prefix = prefix
        self.book_key = _normalize_uid_text(book_key)
        self._counts: dict[str, int] = {}

    def next_uid(
        self,
        *,
        raw_id: Any = "",
        kind: str = "",
        chapter_title: str = "",
        location: str = "",
        quote_text: str = "",
        thought_text: str = "",
    ) -> str:
        explicit = str(raw_id or "").strip()
        if explicit:
            return explicit
        ch = _normalize_uid_text(chapter_title)
        loc = _normalize_uid_text(location)
        quote = _normalize_uid_text(quote_text)
        thought = _normalize_uid_text(thought_text)
        if quote:
            content_parts = ("quote", quote)
        else:
            content_parts = (kind or "thought", thought)
        base_parts = (self.book_key, ch, loc, *content_parts)
        base_key = stable_hash(*base_parts, length=24)
        occ = self._counts.get(base_key, 0) + 1
        self._counts[base_key] = occ
        if occ == 1:
            return f"{self.prefix}:{stable_hash(*base_parts)}"
        return f"{self.prefix}:{stable_hash(*base_parts, f'occ:{occ}')}"


def evidence_fingerprint(
    *,
    kind: str,
    chapter_title: str,
    quote_text: str,
    thought_text: str,
    location: str,
) -> str:
    payload = json.dumps(
        {
            "kind": kind,
            "chapter_title": chapter_title.strip(),
            "quote_text": quote_text.strip(),
            "thought_text": thought_text.strip(),
            "location": location.strip(),
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def score_ambiguity(quote_text: str, thought_text: str = "") -> float:
    """
    评估单条划线脱离上下文后的歧义风险（0.0–1.0）。
    用于 L2 按需补段模式自动挑出最值得补齐前后文的 2–4 条关键划线。
    """
    quote = (quote_text or "").strip()
    if not quote:
        return 0.0
    score = 0.0
    lowered = quote.lower()

    # 1. 句子很短时往往缺少主语或前提
    if len(quote) < 18:
        score += 0.42
    elif len(quote) < 35:
        score += 0.22

    # 2. 以指示代词或强转折词开头，强烈依赖前文
    if any(lowered.startswith(prefix) for prefix in PRONOUN_OPENERS):
        score += 0.35

    # 3. 含省略号、半截引语或缺少句末标点
    if quote.startswith(("……", "...", "——", "，", "、")):
        score += 0.25
    if len(quote) > 12 and quote[-1] not in "。！？.!?\"”’」』）)":
        score += 0.12

    # 4. 含高密度代词
    pronoun_hits = len(re.findall(r"(?:后者|前者|前者|上述|前者|它|它们|这一|那种|这种)", quote))
    if pronoun_hits >= 2:
        score += 0.18

    # 5. 用户写了个人批注时，往往说明此句值得重点核对原语境，稍微提升权重
    if (thought_text or "").strip():
        score += 0.08

    return round(min(1.0, score), 3)


def unix_to_iso(ts: int | float | str | None) -> str | None:
    if ts is None or ts == "":
        return None
    try:
        numeric = float(ts)
        if numeric <= 0:
            return None
        if numeric > 10**12:  # 毫秒时间戳
            numeric /= 1000.0
        return datetime.fromtimestamp(numeric, tz=timezone.utc).isoformat()
    except (ValueError, OSError, OverflowError):
        return None


def parse_flexible_date(text: str | None) -> str | None:
    raw = (text or "").strip()
    if not raw:
        return None
    # 常见中文日期：2026年7月10日 星期五 下午8:12:30 / 2026/07/10 20:12
    cn_match = re.search(r"(\d{4})[年/\-.](\d{1,2})[月/\-.](\d{1,2})", raw)
    if cn_match:
        year, month, day = map(int, cn_match.groups())
        time_match = re.search(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", raw)
        hour, minute, second = (0, 0, 0)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            second = int(time_match.group(3) or 0)
            if "下午" in raw and 1 <= hour < 12:
                hour += 12
        try:
            return datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc).isoformat()
        except ValueError:
            return None
    # 英文 Kindle 日期：Thursday, July 10, 2026 8:12:30 PM
    for fmt in (
        "%A, %B %d, %Y %I:%M:%S %p",
        "%B %d, %Y %I:%M:%S %p",
        "%A, %d %B %Y %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.isoformat()
        except ValueError:
            continue
    return None
