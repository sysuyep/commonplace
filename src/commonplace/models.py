"""核心数据模型：覆盖多源导入、四级语境、议程深谈、跨书星图、多书圆桌与年度思想体检。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ContextLevel = Literal["L1", "L2", "L3", "L4"]
ContextBlockLevel = Literal["L1_public", "L2_snippet", "L3_fulltext", "L4_photo_voice"]
EvidenceKind = Literal["highlight", "thought", "note", "crowd_highlight"]
RelationType = Literal["supports", "complements", "contradicts", "extends"]
LinkStatus = Literal["candidate", "confirmed", "promoted", "dismissed"]
DialogueStage = Literal["clarify", "challenge", "expand", "synthesize"]
DialogueStatus = Literal["overview", "agenda", "discussing", "completed"]


@dataclass
class NormalizedChapter:
    chapter_uid: str
    chapter_idx: int
    title: str
    level: int = 1
    word_count: int = 0


@dataclass
class NormalizedEvidence:
    source_uid: str
    kind: EvidenceKind
    chapter_title: str
    quote_text: str
    thought_text: str = ""
    location: str = ""
    chapter_uid: str = ""
    created_at: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class NormalizedBookPayload:
    source_platform: str
    external_book_id: str
    title: str
    author: str = ""
    translator: str = ""
    publisher: str = ""
    publish_time: str = ""
    isbn13: str = ""
    isbn10: str = ""
    cover_url: str = ""
    intro: str = ""
    progress_pct: int | None = None
    status: str = "reading"
    chapters: list[NormalizedChapter] = field(default_factory=list)
    evidence: list[NormalizedEvidence] = field(default_factory=list)
    crowd_evidence: list[NormalizedEvidence] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    review_checkpoint: dict[str, Any] | None = None


@dataclass
class SyncDiffSummary:
    book_id: str
    title: str
    created_book: bool
    current_evidence: int
    added: int
    modified: int
    deleted: int
    crowd_added: int
    changed_chapters: list[str]
    added_ids: list[str] = field(default_factory=list)
    modified_ids: list[str] = field(default_factory=list)
    deleted_ids: list[str] = field(default_factory=list)
    skipped_ignored: bool = False
    identity_conflict: bool = False
    conflict_reason: str = ""
    conflicting_book_ids: list[str] = field(default_factory=list)
    message: str = ""

    @classmethod
    def ignored(cls, title: str) -> SyncDiffSummary:
        return cls(
            book_id="", title=title, created_book=False, current_evidence=0,
            added=0, modified=0, deleted=0, crowd_added=0, changed_chapters=[],
            skipped_ignored=True, message="该书已隐藏，本次已跳过。恢复书目后可重新导入。",
        )


@dataclass
class LinkProvider:
    id: str
    name: str
    category: str = "自定义检索源"
    enabled: bool = True
    url_template: str = ""
    fallback_url_template: str = ""


@dataclass
class OpdsCatalogConfig:
    id: str
    name: str
    url: str
    enabled: bool = True
    username: str = ""
    password: str = ""


@dataclass
class ExportPreview:
    target: str
    title: str
    summary: str
    files: list[dict[str, Any]]
    warnings: list[str] = field(default_factory=list)


@dataclass
class ExportResult:
    ok: bool
    target: str
    message: str
    written_paths: list[str] = field(default_factory=list)
    external_urls: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
