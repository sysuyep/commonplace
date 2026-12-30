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


def _evaluate_metadata_alignment(
    align_mod: Any,
    ebook_meta: dict[str, Any],
    book: dict[str, Any],
) -> dict[str, Any]:
    eb_title = str(ebook_meta.get("title") or "").strip()
    eb_author = str(ebook_meta.get("author") or "").strip()
    eb_translator = str(ebook_meta.get("translator") or "").strip()
    bk_title = str(book.get("title_clean") or book.get("title") or "").strip()
    bk_author = str(book.get("author") or "").strip()
    bk_translator = str(book.get("translator") or "").strip()

    title_score = align_mod.similarity(eb_title, bk_title) if (eb_title and bk_title) else None
    author_score = align_mod.similarity(eb_author, bk_author) if (eb_author and bk_author) else None
    available = [s for s in (title_score, author_score) if s is not None]
    combined = round(sum(available) / len(available), 4) if available else None

    translator_mismatch = False
    if eb_translator and bk_translator:
        translator_mismatch = align_mod.similarity(eb_translator, bk_translator) < 0.7

    return {
        "score": combined,
        "title_score": round(title_score, 4) if title_score is not None else None,
        "author_score": round(author_score, 4) if author_score is not None else None,
        "translator_mismatch": translator_mismatch,
        "provided": {"title": eb_title, "author": eb_author, "translator": eb_translator},
        "expected": {"title": bk_title, "author": bk_author, "translator": bk_translator},
    }


def align_book_evidence_with_ebook(
    repo: LibraryRepository,
    *,
    book_id: str,
    ebook_path: Path,
    cache_root: Path,
    before: int = 2,
    after: int = 3,
    max_attach: int | None = None,
    confirmed: bool = False,
) -> dict[str, Any]:
    """
    泛化版全平台对齐流程：支持将任意平台（微信读书/Kindle/得到/苹果图书）的划线
    与用户自有本地电子书段落对齐，并把上下文窗口幂等写入 context_blocks（升级为 L3）。

    版本校验规则：
    - 匹配率 < 55%：直接拒绝采用，不写入任何语境；
    - 匹配率在 55%–85% 之间，或书目元数据/译者存在冲突：需显式传入 confirmed=True 才写入，否则仅返回匹配预览；
    - 默认覆盖全部命中划线（max_attach=None 不截断），重复执行原地更新或跳过相同语境块。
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
    alignment_by_ev: dict[str, dict[str, Any]] = {}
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
                    "quote_preview": quote[:80],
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
                    "quote_preview": quote[:80],
                }

        if matched_entry:
            status_counts[matched_entry["status"]] += 1
            alignments.append(matched_entry)
            alignment_by_ev[ev["id"]] = matched_entry
        else:
            status_counts["unmatched"] += 1

    total = len(evidence_list)
    matched_count = status_counts["exact"] + status_counts["near"]
    match_rate = round(matched_count / total, 4) if total else 0.0
    metadata_alignment = _evaluate_metadata_alignment(align_mod, ingest_result.get("metadata") or {}, book)
    meta_score = metadata_alignment["score"]
    edition_uncertain = bool(
        metadata_alignment["translator_mismatch"]
        or (meta_score is not None and meta_score < 0.55)
    )

    if total == 0:
        compatibility = "incompatible"
        edition_status = "no_fulltext"
        requires_confirmation = False
        applied = False
        ok = False
        message = "当前书籍尚无个人划线，无法执行全文对齐。"
    elif match_rate < 0.55:
        compatibility = "incompatible"
        edition_status = "rejected_low_match"
        requires_confirmation = False
        applied = False
        ok = False
        message = (
            f"版本匹配率为 {match_rate:.1%}（仅命中 {matched_count}/{total} 条，低于 55% 最低要求），"
            "已拒绝采用该电子书且未写入任何语境。"
        )
    elif match_rate < 0.85 or edition_uncertain:
        compatibility = "partial" if match_rate < 0.85 else "compatible"
        if not confirmed:
            edition_status = "needs_confirmation"
            requires_confirmation = True
            applied = False
            ok = True
            message = (
                f"当前电子书匹配率为 {match_rate:.1%}（命中 {matched_count}/{total} 条），"
                "存在部分未匹配或版本差异，本次仅返回匹配预览、未写入语境。核对版本后请传入 confirmed=True 确认写入。"
            )
        else:
            edition_status = "confirmed"
            requires_confirmation = False
            applied = True
            ok = True
            message = (
                f"已按用户确认采用该版本（匹配率 {match_rate:.1%}，命中 {matched_count}/{total} 条），"
                "未命中条目保持依据有限标记。"
            )
    else:
        compatibility = "compatible"
        edition_status = "confirmed"
        requires_confirmation = False
        applied = True
        ok = True
        message = f"全文对齐完成，匹配率 {match_rate:.1%}（命中 {matched_count}/{total} 条）。"

    created_count = 0
    updated_count = 0
    unchanged_count = 0
    written_ev_ids: set[str] = set()
    limit_applied = max_attach is not None and max_attach > 0

    if applied:
        level_rank = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}
        cur_level = str(book.get("context_level") or "L1")
        target_level = cur_level if level_rank.get(cur_level, 1) >= level_rank["L3"] else "L3"
        repo.update_book_fields(book_id, ebook_sha256=ingest_result["sha256"], context_level=target_level)

        selected_alignments = alignments[:max_attach] if limit_applied else alignments
        for item in selected_alignments:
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
            if not window_text:
                continue
            block = repo.add_context_block(
                book_id=book_id,
                evidence_id=item["evidence_id"],
                context_level="L3_fulltext",
                source_label=f"本地电子书｜{ch or '正文'}",
                content_text=window_text,
                match_score=float(item["score"]),
            )
            written_ev_ids.add(str(item["evidence_id"]))
            action = block.get("action")
            if action == "created":
                created_count += 1
            elif action == "updated":
                updated_count += 1
            else:
                unchanged_count += 1

        repo.update_book_metadata(
            book_id,
            {
                "edition_status": edition_status,
                "fulltext_alignment": {
                    "ebook_sha256": ingest_result["sha256"],
                    "total_evidence": total,
                    "matched_count": matched_count,
                    "context_written_count": len(written_ev_ids),
                    "match_rate": match_rate,
                    "compatibility": compatibility,
                },
            },
        )

    refreshed_book = repo.get_book(book_id) or book
    context_coverage = refreshed_book.get("context_coverage") or {}
    context_written_count = len(written_ev_ids)
    uncovered_count = int(context_coverage.get("uncovered_count", max(0, total - context_written_count)))

    evidence_coverage: list[dict[str, Any]] = []
    for ev in refreshed_book.get("evidence") or []:
        ev_id = str(ev["id"])
        hit = alignment_by_ev.get(ev_id)
        evidence_coverage.append(
            {
                "evidence_id": ev_id,
                "chapter_title": str(ev.get("chapter_title") or ""),
                "matched": hit is not None,
                "match_status": hit["status"] if hit else "unmatched",
                "match_score": hit["score"] if hit else 0.0,
                "has_context": bool(ev.get("has_context")),
                "context_status": str(ev.get("context_status") or "limited_evidence"),
                "limited_evidence": bool(ev.get("limited_evidence", True)),
                "basis_note": str(ev.get("basis_note") or ""),
            }
        )

    preview_matches = {
        "matched_samples": [
            {
                "evidence_id": item["evidence_id"],
                "status": item["status"],
                "score": item["score"],
                "chapter": item["chapter"],
                "quote_preview": item["quote_preview"],
            }
            for item in alignments[:10]
        ],
        "unmatched_samples": [
            {
                "evidence_id": ev["id"],
                "chapter_title": str(ev.get("chapter_title") or ""),
                "quote_preview": str(ev.get("quote_text") or "")[:80],
            }
            for ev in evidence_list
            if ev["id"] not in alignment_by_ev
        ][:10],
    }

    return {
        "ok": ok,
        "applied": applied,
        "book_id": book_id,
        "ebook_sha256": ingest_result["sha256"],
        "file_type": ingest_result["file_type"],
        "quality": ingest_result["quality"],
        "compatibility": compatibility,
        "edition_status": edition_status,
        "requires_confirmation": requires_confirmation,
        "total_evidence": total,
        "total_highlights": total,
        "matched_count": matched_count,
        "matched_exact": status_counts["exact"],
        "matched_near": status_counts["near"],
        "unmatched": status_counts["unmatched"],
        "match_rate": match_rate,
        "context_written_count": context_written_count,
        "attached_context_blocks": context_written_count,
        "created_context_blocks": created_count,
        "updated_context_blocks": updated_count,
        "unchanged_context_blocks": unchanged_count,
        "uncovered_count": uncovered_count,
        "attach_limit_applied": limit_applied,
        "metadata_alignment": metadata_alignment,
        "preview_matches": preview_matches,
        "evidence_coverage": evidence_coverage,
        "context_coverage": context_coverage,
        "message": message,
    }
