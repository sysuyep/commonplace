"""单书主文档综合组装器：将深谈结论、全部原文证据与外部研究凝练回 synthesis_threads。"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ..llm import COMPOSE_BOOK_SYSTEM_PROMPT, LLMClient
from ..storage.repository import LibraryRepository, normalize_themes


def _build_composer_material(
    book: dict[str, Any],
    *,
    session: dict[str, Any] | None = None,
    research_markdown: str | None = None,
    themes: list[str] | None = None,
) -> str:
    """按章节完整组织全书证据、深谈记录与外部研究，绝不静默截断划线。"""
    evidence = list(book.get("evidence") or [])
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[str] = []
    for ch in book.get("chapters") or []:
        title = str(ch.get("title") or "").strip()
        if title and title not in chapter_order:
            chapter_order.append(title)
    for ev in evidence:
        ch = str(ev.get("chapter_title") or "原文").strip() or "原文"
        if ch not in chapter_order:
            chapter_order.append(ch)
        grouped[ch].append(ev)

    material_lines = [
        f"书名：《{book['title']}》，作者：{book.get('author') or '未知'}，语境等级：{book.get('context_level') or 'L1'}",
    ]
    effective_themes = normalize_themes(themes if themes is not None else book.get("themes"))
    if effective_themes:
        material_lines.append("主题标签：" + "、".join(effective_themes))

    material_lines.append(f"\n原书证据（共 {len(evidence)} 条，按章节完整收录）：")
    for ch in chapter_order:
        items = grouped.get(ch) or []
        if not items:
            continue
        material_lines.append(f"\n### {ch}（{len(items)} 条）")
        for ev in items:
            material_lines.append(
                f"- [{ev['id']}] {ev.get('quote_text') or ''}"
                + (f"（想法：{ev['thought_text']}）" if ev.get("thought_text") else "")
            )

    effective_research = str(
        research_markdown if research_markdown is not None else (book.get("research_markdown") or "")
    ).strip()
    if effective_research:
        material_lines.append(f"\n外部延展研究与背景考证：\n{effective_research}")

    if session and session.get("turns"):
        material_lines.append("\n多轮深谈记录：")
        for turn in session["turns"]:
            role_label = "读者" if turn["role"] == "user" else "助手"
            material_lines.append(f"- [{role_label}｜状态 {turn['stage']}] {turn['content']}")

    return "\n".join(material_lines)


def compose_book_synthesis(
    repo: LibraryRepository,
    book_id: str,
    *,
    session_id: str | None = None,
    llm_config: dict[str, Any] | None = None,
    research_markdown: str | None = None,
    themes: list[str] | None = None,
) -> dict[str, Any]:
    """根据当前书目的全部划线、语境、延展研究与对话轮次，生成或更新单书主文档结构化内容。"""
    book = repo.get_book(book_id)
    if not book:
        raise ValueError(f"未找到书籍：{book_id}")
    session = (
        repo.get_dialogue_session(session_id)
        if session_id
        else repo.get_latest_dialogue_for_book(book_id)
    )

    normalized_themes = normalize_themes(themes) if themes is not None else None
    cleaned_research = str(research_markdown).strip() if research_markdown is not None else None

    client = LLMClient(llm_config)
    valid_ev_ids = {e["id"] for e in (book.get("evidence") or [])}

    if client.is_configured and (book.get("evidence") or []):
        material_text = _build_composer_material(
            book,
            session=session,
            research_markdown=cleaned_research,
            themes=normalized_themes,
        )
        try:
            parsed = client.complete_json(
                [
                    {"role": "system", "content": COMPOSE_BOOK_SYSTEM_PROMPT},
                    {"role": "user", "content": material_text},
                ],
                max_tokens=4000,
            )
            raw_threads = parsed.get("threads") or []
            cleaned_threads: list[dict[str, Any]] = []
            for idx, item in enumerate(raw_threads, start=1):
                if not isinstance(item, dict) or not item.get("title"):
                    continue
                ev_ids = [eid for eid in (item.get("evidence_ids") or []) if eid in valid_ev_ids]
                cleaned_threads.append(
                    {
                        "order_no": idx,
                        "title": str(item["title"]).strip(),
                        "evidence_ids": ev_ids,
                        "prose_markdown": str(item.get("prose_markdown") or "").strip(),
                        "open_tension": str(item.get("open_tension") or "").strip(),
                    }
                )
            if cleaned_threads:
                saved = repo.replace_threads(
                    book_id,
                    cleaned_threads,
                    overview_markdown=str(parsed.get("overview_markdown") or book.get("overview_markdown") or "").strip(),
                    conclusion_markdown=str(parsed.get("conclusion_markdown") or "").strip(),
                    research_markdown=cleaned_research,
                    themes=normalized_themes,
                )
                return {"ok": True, "mode": "llm", "threads": saved, "book": repo.get_book(book_id)}
        except Exception:
            pass

    # 本地结构化组装回退：优先保留用户深谈过的议题，把读者输入融入连续书面论述
    agenda = [a for a in (session.get("agenda") or []) if a.get("selected")] if session else []
    turns_by_topic: dict[int, list[dict[str, Any]]] = defaultdict(list)
    if session:
        for t in session.get("turns") or []:
            turns_by_topic[int(t["topic_idx"])].append(t)

    ev_map = {e["id"]: e for e in (book.get("evidence") or [])}
    threads: list[dict[str, Any]] = []

    if agenda:
        for order_no, item in enumerate(agenda, start=1):
            t_turns = turns_by_topic.get(item["index"], [])
            user_points = [t["content"].strip() for t in t_turns if t["role"] == "user"]
            ev_ids = [eid for eid in (item.get("evidence_ids") or []) if eid in ev_map]
            first_quote = ev_map[ev_ids[0]]["quote_text"] if ev_ids else ""
            prose_parts: list[str] = []
            if first_quote:
                prose_parts.append(
                    f"围绕「{item['title']}」，原书在相关章节提出了核心论断，强调这一机制背后的前提与约束条件。"
                )
            if user_points:
                prose_parts.append(
                    f"结合读者在讨论中的推进判断，{user_points[-1]} 这一视角把原书论述延伸到了现实制度与个人决策的检验层面。"
                )
            else:
                prose_parts.append(
                    f"从当前收录的 {len(ev_ids) or 1} 条关键摘录来看，该主线构成了理解本书论证逻辑的重要支点，适合后续结合其他书目做交叉印证。"
                )
            threads.append(
                {
                    "order_no": order_no,
                    "title": item["title"],
                    "evidence_ids": ev_ids,
                    "prose_markdown": "\n\n".join(prose_parts),
                    "open_tension": item.get("question") or "适用边界仍需结合跨书材料检验。",
                }
            )
    elif book.get("threads"):
        if cleaned_research is not None or normalized_themes is not None:
            patch: dict[str, Any] = {}
            if cleaned_research is not None:
                patch["research_markdown"] = cleaned_research
            if normalized_themes is not None:
                patch["themes"] = normalized_themes
            book = repo.update_book_metadata(book_id, patch) or book
        return {"ok": True, "mode": "existing", "threads": book["threads"], "book": book}
    else:
        # 从全部章节划线构建初始主线（不静默丢弃章节或证据）
        evidence = book.get("evidence") or []
        by_ch: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for ev in evidence:
            by_ch[ev.get("chapter_title") or "核心摘录"].append(ev)
        for order_no, (ch, items) in enumerate(by_ch.items(), start=1):
            thoughts = [x["thought_text"] for x in items if x.get("thought_text")]
            prose = (
                f"本主线汇总了「{ch}」中的 {len(items)} 条原文依据。"
                + (f"读者在批注中进一步提出：{thoughts[0]}" if thoughts else "建议在细读页面展开进一步追问与边界核对。")
            )
            threads.append(
                {
                    "order_no": order_no,
                    "title": f"{ch}核心论点",
                    "evidence_ids": [x["id"] for x in items],
                    "prose_markdown": prose,
                    "open_tension": "需进一步检验原书论证在当代语境下的适用条件。",
                }
            )

    overview = book.get("overview_markdown") or (
        f"《{book['title']}》已沉淀 {len(threads)} 条跨章节思考主线，基于 {len(book.get('evidence') or [])} 条个人阅读记录与 "
        f"{book.get('context_level') or 'L1'} 级语境整理而成。"
    )
    conclusion = book.get("conclusion_markdown") or (
        f"现阶段阅读《{book['title']}》形成的核心共识集中在「{'」「'.join(t['title'] for t in threads[:3])}」等方向。"
        "后续可在跨书思想星图与多书圆桌中，将这些判断与其他书目进行边界碰撞。"
    )
    saved = repo.replace_threads(
        book_id,
        threads,
        overview_markdown=overview,
        conclusion_markdown=conclusion,
        research_markdown=cleaned_research,
        themes=normalized_themes,
    )
    return {"ok": True, "mode": "local_grounded", "threads": saved, "book": repo.get_book(book_id)}
