"""开箱演示数据加载器：将五部跨学科对照示例书幂等载入本地 SQLite 数据库。"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .config import DEMO_SEED_FILE, load_default_providers_doc
from .ingestors.base import evidence_fingerprint, score_ambiguity
from .sources.link_templates import build_lookup_links, validate_providers_config
from .storage.repository import LibraryRepository


def seed_demo_library(
    repo: LibraryRepository,
    *,
    seed_file: Path | None = None,
    force_reset: bool = False,
) -> dict[str, Any]:
    """加载五部对照演示书、跨书脉络、多场圆桌对谈与年度思想体检。"""
    source_path = seed_file or DEMO_SEED_FILE
    if not source_path.is_file():
        raise FileNotFoundError(f"找不到演示数据文件：{source_path}")

    existing_books = repo.list_books()
    legacy_demo_ids = {"demo_wealth", "demo_meditations", "demo_on_liberty"}
    is_legacy_demo_only = bool(existing_books) and {b["id"] for b in existing_books} == legacy_demo_ids
    if existing_books and not force_reset and not is_legacy_demo_only:
        return {"seeded": False, "book_count": len(existing_books)}

    if force_reset or is_legacy_demo_only:
        for b in existing_books:
            repo.delete_book(b["id"])
        with repo.db.transaction() as conn:
            conn.execute("DELETE FROM topic_cards")
            conn.execute("DELETE FROM roundtable_sessions")
            conn.execute("DELETE FROM annual_checkups")

    bundle = json.loads(source_path.read_text(encoding="utf-8"))

    books_list = list(bundle.get("books") or [])
    # 倒序写入配合微小时序差，使书架按预设策展顺序呈现（《穷查理宝典》居首）
    for book_data in reversed(books_list):
        book_id, _ = repo.upsert_book(
            {
                "id": book_data["id"],
                "title": book_data["title"],
                "title_clean": book_data["title_clean"],
                "author": book_data["author"],
                "translator": book_data.get("translator", ""),
                "publisher": book_data.get("publisher", ""),
                "publish_time": book_data.get("publish_time", ""),
                "isbn13": book_data.get("isbn13", ""),
                "isbn10": book_data.get("isbn10", ""),
                "source_platform": book_data.get("source_platform", "universal"),
                "external_book_id": book_data.get("external_book_id", ""),
                "progress_pct": book_data.get("progress_pct", 100),
                "status": book_data.get("status", "finished"),
                "context_level": book_data.get("context_level", "L1"),
                "intro": book_data.get("intro", ""),
                "overview_markdown": book_data.get("overview_markdown", ""),
                "conclusion_markdown": book_data.get("conclusion_markdown", ""),
            }
        )
        ch_map = repo.replace_chapters(book_id, book_data.get("chapters") or [])
        ev_records = []
        for ev in book_data.get("evidence") or []:
            fp = evidence_fingerprint(
                kind=ev.get("kind", "highlight"),
                chapter_title=ev.get("chapter_title", ""),
                quote_text=ev.get("quote_text", ""),
                thought_text=ev.get("thought_text", ""),
                location=ev.get("location", ""),
            )
            ev_records.append(
                {
                    "id": ev["id"],
                    "chapter_id": ch_map.get(ev.get("chapter_title", "")),
                    "chapter_title": ev.get("chapter_title", ""),
                    "kind": ev.get("kind", "highlight"),
                    "source_uid": ev["source_uid"],
                    "quote_text": ev.get("quote_text", ""),
                    "thought_text": ev.get("thought_text", ""),
                    "location": ev.get("location", ""),
                    "created_at": ev.get("created_at"),
                    "fingerprint": fp,
                    "ambiguity_score": score_ambiguity(ev.get("quote_text", ""), ev.get("thought_text", "")),
                }
            )
        repo.upsert_evidence_batch(book_id, ev_records)
        for ctx in book_data.get("context_blocks") or []:
            repo.add_context_block(
                book_id=book_id,
                evidence_id=ctx.get("evidence_id"),
                context_level=ctx["context_level"],
                source_label=ctx.get("source_label", ""),
                content_text=ctx["content_text"],
            )
        repo.replace_threads(
            book_id,
            book_data.get("threads") or [],
            overview_markdown=book_data.get("overview_markdown", ""),
            conclusion_markdown=book_data.get("conclusion_markdown", ""),
        )
        time.sleep(0.004)

    for link in bundle.get("cross_links") or []:
        repo.upsert_cross_link(link)

    for card in bundle.get("topic_cards") or []:
        repo.create_topic_card(card)

    dlg_demo = bundle.get("dialogue_demo")
    if dlg_demo:
        session = repo.create_dialogue_session(dlg_demo["book_id"], dlg_demo["agenda"])
        repo.update_dialogue_session(
            session["id"],
            status="discussing",
            active_topic_idx=dlg_demo.get("active_topic_idx", 0),
            current_stage=dlg_demo.get("current_stage", "clarify"),
        )
        for turn in dlg_demo.get("turns") or []:
            repo.add_dialogue_turn(
                session_id=session["id"],
                topic_idx=turn["topic_idx"],
                role=turn["role"],
                stage=turn["stage"],
                content=turn["content"],
                cited_evidence_ids=turn.get("cited_evidence_ids") or [],
            )
        for spark in dlg_demo.get("sparks") or []:
            repo.add_idea_spark(
                book_id=dlg_demo["book_id"],
                session_id=session["id"],
                content=spark["content"],
                related_evidence_ids=spark.get("related_evidence_ids") or [],
            )
        # 确保带预置深谈会话的主示范书排在书库首位
        repo.update_book_fields(dlg_demo["book_id"], status="finished")

    rt_list = bundle.get("roundtables_demo")
    if isinstance(rt_list, list) and rt_list:
        for rt_item in reversed(rt_list):
            repo.save_roundtable(rt_item)
            time.sleep(0.005)
    else:
        rt_demo = bundle.get("roundtable_demo")
        if rt_demo:
            repo.save_roundtable(rt_demo)

    chk_demo = bundle.get("annual_checkup_demo")
    if chk_demo:
        # 自动为演示反向书单附加正规公共书目直链
        default_doc = load_default_providers_doc()
        providers, _ = validate_providers_config(default_doc)
        report = dict(chk_demo["report"])
        enriched = []
        for item in report.get("anti_echo_reading_list") or []:
            links = build_lookup_links(
                providers,
                title=item["title"],
                author=item["author"],
            ).get("links", [])
            enriched.append({**item, "lookup_links": links[:3]})
        report["anti_echo_reading_list"] = enriched
        repo.save_annual_checkup({**chk_demo, "report": report})

    return {"seeded": True, "book_count": len(bundle.get("books") or [])}
