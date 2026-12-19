"""跨书思想星图引擎：零依赖语义共振发现、关系分类与人工晋升常青专题。"""

from __future__ import annotations

from typing import Any

from ..llm import CROSS_LINK_SYSTEM_PROMPT, LLMClient
from ..storage.repository import LibraryRepository
from ..storage.search import search_cross_book_candidates

CONFLICT_HINTS = {"冲突", "矛盾", "张力", "限制", "代价", "异化", "约束", "压制", "失灵", "风险", "警惕"}
SUPPORT_HINTS = {"印证", "一致", "共同", "基础", "必然", "增进", "提升"}


def _infer_relation_heuristic(cand: dict[str, Any], left_text: str, right_text: str) -> tuple[str, str]:
    terms = cand.get("shared_terms") or []
    joined = f"{left_text} {right_text}"
    if any(word in joined for word in CONFLICT_HINTS):
        rel = "contradicts"
        rationale = (
            f"《{cand['source_book_title']}》的「{cand['source_title']}」与《{cand['target_book_title']}》的「{cand['target_title']}」"
            f"围绕「{'、'.join(terms[:4])}」呈现明显的前提张力，适合拉入多书圆桌检验各自边界。"
        )
    elif any(word in joined for word in SUPPORT_HINTS):
        rel = "supports"
        rationale = (
            f"两本书在「{'、'.join(terms[:4])}」上形成跨文本印证，从不同领域共同支撑同一底层机制。"
        )
    else:
        rel = "complements"
        rationale = (
            f"《{cand['target_book_title']}》围绕「{'、'.join(terms[:4])}」补足了《{cand['source_book_title']}》尚未充分展开的边界维度。"
        )
    return rel, rationale


def scan_cross_book_resonance(
    repo: LibraryRepository,
    *,
    llm_config: dict[str, Any] | None = None,
    min_score: float = 0.06,
    max_pairs: int = 16,
) -> dict[str, Any]:
    """扫描本地书库，发现跨书语义共振并写入 cross_links（默认 candidate，不污染外部笔记）。"""
    candidates = search_cross_book_candidates(repo.db, min_score=min_score, max_pairs=max_pairs)
    client = LLMClient(llm_config)
    saved_links: list[dict[str, Any]] = []

    books_cache: dict[str, dict[str, Any]] = {}
    for cand in candidates:
        s_bid = cand["source_book_id"]
        t_bid = cand["target_book_id"]
        if s_bid not in books_cache:
            books_cache[s_bid] = repo.get_book(s_bid) or {}
        if t_bid not in books_cache:
            books_cache[t_bid] = repo.get_book(t_bid) or {}

        s_thread = next(
            (t for t in books_cache[s_bid].get("threads", []) if t["id"] == cand["source_thread_id"]),
            None,
        )
        t_thread = next(
            (t for t in books_cache[t_bid].get("threads", []) if t["id"] == cand["target_thread_id"]),
            None,
        )
        left_text = (s_thread["prose_markdown"] if s_thread else cand["source_title"])[:400]
        right_text = (t_thread["prose_markdown"] if t_thread else cand["target_title"])[:400]

        rel_type, rationale = _infer_relation_heuristic(cand, left_text, right_text)
        if client.is_configured:
            try:
                parsed = client.complete_json(
                    [
                        {"role": "system", "content": CROSS_LINK_SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": (
                                f"书目 A：《{cand['source_book_title']}》｜主线：{cand['source_title']}\n摘要：{left_text}\n\n"
                                f"书目 B：《{cand['target_book_title']}》｜主线：{cand['target_title']}\n摘要：{right_text}\n\n"
                                f"共同核心词：{', '.join(cand['shared_terms'])}"
                            ),
                        },
                    ],
                    max_tokens=300,
                )
                candidate_rel = str(parsed.get("relation_type") or "").strip()
                if candidate_rel in {"supports", "complements", "contradicts", "extends"}:
                    rel_type = candidate_rel
                if parsed.get("rationale"):
                    rationale = str(parsed["rationale"]).strip()
            except Exception:
                pass

        link = repo.upsert_cross_link(
            {
                "source_book_id": s_bid,
                "source_thread_id": cand["source_thread_id"],
                "target_book_id": t_bid,
                "target_thread_id": cand["target_thread_id"],
                "relation_type": rel_type,
                "rationale": rationale,
                "shared_terms": cand["shared_terms"],
                "score": cand["score"],
            }
        )
        saved_links.append(link)

    return {
        "scanned_candidates": len(candidates),
        "saved_links": saved_links,
        "graph": get_graph_payload(repo),
    }


def get_graph_payload(repo: LibraryRepository) -> dict[str, Any]:
    """构建供前端人文星图画布渲染的规整分层结构数据。"""
    books = repo.list_books()
    detailed_books: list[dict[str, Any]] = []
    for b in books:
        full = repo.get_book(b["id"])
        if full:
            detailed_books.append(
                {
                    "id": full["id"],
                    "title": full["title"],
                    "title_clean": full["title_clean"],
                    "author": full["author"],
                    "source_platform": full["source_platform"],
                    "context_level": full["context_level"],
                    "evidence_count": full["evidence_count"],
                    "threads": [
                        {
                            "id": t["id"],
                            "order_no": t["order_no"],
                            "title": t["title"],
                            "open_tension": t["open_tension"],
                        }
                        for t in full.get("threads", [])
                    ],
                }
            )
    links = repo.list_cross_links()
    topics = repo.list_topic_cards()
    return {
        "books": detailed_books,
        "cross_links": links,
        "topic_cards": topics,
    }


def promote_links_to_topic_card(
    repo: LibraryRepository,
    *,
    title: str,
    summary: str = "",
    body_markdown: str = "",
    cross_link_ids: list[str] | None = None,
    source_book_ids: list[str] | None = None,
    open_tensions: list[str] | None = None,
) -> dict[str, Any]:
    """人工拍板晋升：将已成熟的跨书关系或圆桌共识沉淀为常青跨书专题卡片。"""
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("专题标题不能为空。")

    links = [repo.get_cross_link(lid) for lid in (cross_link_ids or [])]
    valid_links = [l for l in links if l is not None]
    book_ids = list(source_book_ids or [])
    for link in valid_links:
        for bid in (link["source_book_id"], link["target_book_id"]):
            if bid not in book_ids:
                book_ids.append(bid)

    if not summary.strip() and valid_links:
        summary = "；".join(l["rationale"] for l in valid_links[:2] if l.get("rationale"))

    if not body_markdown.strip():
        parts = ["## 跨书关系综述", ""]
        for link in valid_links:
            parts.append(
                f"- **《{link['source_book_title']}》↔《{link['target_book_title']}》**：{link['rationale']}"
            )
        body_markdown = "\n".join(parts)

    return repo.create_topic_card(
        {
            "title": clean_title,
            "summary": summary.strip(),
            "body_markdown": body_markdown.strip(),
            "source_book_ids": book_ids,
            "cross_link_ids": [l["id"] for l in valid_links],
            "open_tensions": list(open_tensions or []),
        }
    )
