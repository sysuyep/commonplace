"""L3 自有电子书提取与全平台通用划线对齐引擎（复用并泛化 v1 book_ingest 与 align_weread）。"""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ..config import PACKAGE_DIR, REPO_ROOT
from ..storage.repository import LibraryRepository


def _load_legacy_script(name: str) -> Any:
    candidates = [
        REPO_ROOT / "scripts" / f"{name}.py",
        PACKAGE_DIR / "_bundled" / "scripts" / f"{name}.py",
    ]
    script_path = next((p for p in candidates if p.is_file()), candidates[0])
    spec = importlib.util.spec_from_file_location(f"rs_legacy_{name}", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载脚本模块：{script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ingest_local_ebook(
    source_file: Path,
    *,
    cache_root: Path,
    library_root: Path | None = None,
    copy_original: bool = False,
    refresh: bool = False,
) -> dict[str, Any]:
    """
    复用 v1 book_ingest.py 的检查、提取与 SQLite 段落索引能力（支持 EPUB、PDF、DRM-free AZW3）。
    绝不修改原文件、绝不绕过 DRM。
    """
    ingest_mod = _load_legacy_script("book_ingest")
    source = source_file.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"电子书文件不存在：{source}")
    ext = source.suffix.lower()
    if ext not in ingest_mod.SUPPORTED:
        raise ValueError(f"不支持的文件格式 {ext}，目前支持 EPUB、PDF、AZW3。")

    digest = ingest_mod.sha256_file(source)
    cache_dir = cache_root.expanduser().resolve() / digest[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cache_dir / "manifest.json"

    if not refresh and manifest_path.is_file():
        try:
            cached = json.loads(manifest_path.read_text(encoding="utf-8"))
            artifacts = cached.get("artifacts", {})
            if (
                cached.get("sha256") == digest
                and Path(str(artifacts.get("paragraphs", ""))).is_file()
                and Path(str(artifacts.get("index", ""))).is_file()
            ):
                return {
                    "ok": True,
                    "cached": True,
                    "sha256": digest,
                    "manifest": str(manifest_path),
                    "paragraphs": artifacts["paragraphs"],
                    "index": artifacts["index"],
                    "file_type": cached.get("file_type", ext.lstrip(".")),
                    "metadata": cached.get("metadata", {}),
                    "quality": cached.get("quality", {}),
                }
        except (OSError, ValueError, TypeError):
            pass

    if ext == ".epub":
        metadata, paragraphs, quality = ingest_mod.extract_epub(source)
        file_type = "epub"
    elif ext == ".pdf":
        metadata, paragraphs, quality = ingest_mod.extract_pdf(source)
        file_type = "pdf"
    else:
        metadata, paragraphs, quality = ingest_mod.extract_azw3(source)
        file_type = "azw3"

    quality["label"] = ingest_mod.quality_label(int(quality.get("score", 0)))
    paragraphs_path = cache_dir / "paragraphs.jsonl"
    index_path = cache_dir / "index.sqlite"
    ingest_mod.write_paragraphs(paragraphs_path, paragraphs)
    tokenizer = ingest_mod.build_sqlite(index_path, paragraphs)

    copied_to = None
    if copy_original and library_root:
        copied_to = ingest_mod.copy_to_library(source, library_root.expanduser().resolve(), metadata, digest)

    manifest = {
        "schema_version": 1,
        "source_path": str(source),
        "library_path": str(copied_to) if copied_to else None,
        "sha256": digest,
        "size_bytes": source.stat().st_size,
        "file_type": file_type,
        "metadata": metadata,
        "quality": quality,
        "artifacts": {
            "paragraphs": str(paragraphs_path),
            "index": str(index_path),
            "fts_tokenizer": tokenizer,
        },
    }
    ingest_mod.write_json(manifest_path, manifest)
    return {
        "ok": True,
        "cached": False,
        "sha256": digest,
        "manifest": str(manifest_path),
        "paragraphs": str(paragraphs_path),
        "index": str(index_path),
        "file_type": file_type,
        "metadata": metadata,
        "quality": quality,
    }


def align_book_evidence_with_ebook(
    repo: LibraryRepository,
    *,
    book_id: str,
    ebook_path: Path,
    cache_root: Path,
    before: int = 2,
    after: int = 3,
    max_attach: int = 40,
) -> dict[str, Any]:
    """
    泛化版全平台对齐流程：支持将任意平台（微信读书/Kindle/得到/苹果图书）的划线
    与用户自有本地电子书段落对齐，并把上下文窗口写入 context_blocks（升级为 L3）。
    """
    book = repo.get_book(book_id)
    if not book:
        raise ValueError(f"未找到书籍：{book_id}")

    ingest_result = ingest_local_ebook(ebook_path, cache_root=cache_root)
    align_mod = _load_legacy_script("align_weread")

    paragraphs = align_mod.read_jsonl(Path(ingest_result["paragraphs"]))
    windows_by_size = {size: align_mod.make_windows(paragraphs, size) for size in (1, 2, 3)}
    positions = {int(item["seq"]): idx for idx, item in enumerate(paragraphs)}

    evidence_list = [e for e in (book.get("evidence") or []) if (e.get("quote_text") or "").strip()]
    alignments: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()

    for ev in evidence_list:
        quote = str(ev.get("quote_text") or "")
        target = align_mod.normalize(quote)
        ch_title = str(ev.get("chapter_title") or "")
        if not target:
            status_counts["unmatched"] += 1
            continue

        matched_entry: dict[str, Any] | None = None
        for size in (1, 2, 3):
            exact_hits = [w for w in windows_by_size[size] if target in w["normalized"]]
            if exact_hits:
                best_win = max(
                    exact_hits,
                    key=lambda w: (align_mod.similarity(ch_title, w["chapter"]), -len(w["normalized"])),
                )
                refined = align_mod.refine_span(target, ch_title, best_win, exact=True)
                matched_entry = {
                    "evidence_id": ev["id"],
                    "status": "exact",
                    "score": 1.0,
                    "chapter": best_win["chapter"],
                    "seq_start": refined["seq_start"],
                    "seq_end": refined["seq_end"],
                }
                break

        if matched_entry is None:
            target_grams = align_mod.grams(target)
            scored = []
            for win in windows_by_size[2]:
                overlap = len(target_grams & win["grams"])
                if overlap:
                    scored.append((overlap / (len(target_grams | win["grams"]) or 1), win))
            scored.sort(key=lambda pair: pair[0], reverse=True)
            best_score = 0.0
            best_refined: dict[str, Any] | None = None
            best_chapter = ""
            for _, win in scored[:15]:
                refined = align_mod.refine_span(target, ch_title, win, exact=False)
                if refined["score"] > best_score:
                    best_score = refined["score"]
                    best_refined = refined
                    best_chapter = win["chapter"]
            if best_refined and best_score >= 0.72:
                matched_entry = {
                    "evidence_id": ev["id"],
                    "status": "near",
                    "score": round(best_score, 4),
                    "chapter": best_chapter,
                    "seq_start": best_refined["seq_start"],
                    "seq_end": best_refined["seq_end"],
                }

        if matched_entry:
            status_counts[matched_entry["status"]] += 1
            alignments.append(matched_entry)
        else:
            status_counts["unmatched"] += 1

    total = len(evidence_list)
    matched_count = status_counts["exact"] + status_counts["near"]
    match_rate = round(matched_count / total, 4) if total else 0.0
    if match_rate >= 0.85:
        compatibility = "compatible"
    elif match_rate >= 0.55:
        compatibility = "partial"
    else:
        compatibility = "incompatible"

    attached = 0
    if compatibility in {"compatible", "partial"}:
        repo.update_book_fields(book_id, ebook_sha256=ingest_result["sha256"], context_level="L3")
        for item in alignments[:max_attach]:
            s_idx = positions.get(int(item["seq_start"]))
            e_idx = positions.get(int(item["seq_end"]))
            if s_idx is None or e_idx is None:
                continue
            ch = paragraphs[s_idx].get("chapter", "")
            left = max(0, s_idx - before)
            while left < s_idx and paragraphs[left].get("chapter", "") != ch:
                left += 1
            right = min(len(paragraphs) - 1, e_idx + after)
            while right > e_idx and paragraphs[right].get("chapter", "") != ch:
                right -= 1
            window_text = "\n\n".join(str(p.get("text", "")) for p in paragraphs[left : right + 1]).strip()
            if window_text:
                repo.add_context_block(
                    book_id=book_id,
                    evidence_id=item["evidence_id"],
                    context_level="L3_fulltext",
                    source_label=f"本地电子书｜{ch or '正文'}",
                    content_text=window_text,
                    match_score=float(item["score"]),
                )
                attached += 1

    return {
        "ok": True,
        "book_id": book_id,
        "ebook_sha256": ingest_result["sha256"],
        "file_type": ingest_result["file_type"],
        "quality": ingest_result["quality"],
        "compatibility": compatibility,
        "total_highlights": total,
        "matched_exact": status_counts["exact"],
        "matched_near": status_counts["near"],
        "unmatched": status_counts["unmatched"],
        "match_rate": match_rate,
        "attached_context_blocks": attached,
    }
