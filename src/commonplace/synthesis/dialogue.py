"""议程化单书深谈状态机（overview → agenda → discussing[clarify/challenge/expand/synthesize] → completed）。"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any, Iterator

from ..llm import AGENDA_SYSTEM_PROMPT, DIALOGUE_TURN_SYSTEM_PROMPT, LLMClient
from ..storage.repository import LibraryRepository

STAGES: list[tuple[str, str]] = [
    ("clarify", "澄清原意"),
    ("challenge", "边界与反问"),
    ("expand", "跨书比较"),
    ("synthesize", "阶段综合"),
]
STAGE_ORDER = [s[0] for s in STAGES]

STAGE_ALIASES: dict[str, str] = {
    "clarify": "clarify",
    "继续澄清": "clarify",
    "澄清原意": "clarify",
    "challenge": "challenge",
    "counterexample": "challenge",
    "提出反例": "challenge",
    "边界与反问": "challenge",
    "expand": "expand",
    "compare": "expand",
    "跨书比较": "expand",
    "外部延伸": "expand",
    "synthesize": "synthesize",
    "conclude": "synthesize",
    "end": "synthesize",
    "结束对话": "synthesize",
    "阶段综合": "synthesize",
}

CONVERGENCE_SIGNALS: tuple[str, ...] = (
    "总结",
    "小结",
    "收束",
    "收尾",
    "定稿",
    "告一段落",
    "到此为止",
    "差不多了",
    "整理成稿",
    "整理笔记",
    "内容梳理",
    "记入笔记",
    "下一题",
    "下一个议题",
    "切到下一",
    "换个议题",
    "结束对话",
    "结束讨论",
    "先到这里",
    "聊到这里",
)

EXPAND_SIGNALS: tuple[str, ...] = (
    "跨书",
    "其他书",
    "别的书",
    "另一本书",
    "书库里",
    "横向比较",
    "横向对比",
    "对比一下",
    "比较一下",
    "对照一下",
    "其他作者",
    "不同流派",
    "外部延伸",
    "思想史",
)

CHALLENGE_SIGNALS: tuple[str, ...] = (
    "反例",
    "反方",
    "反驳",
    "质疑",
    "挑战",
    "例外",
    "失效",
    "漏洞",
    "局限",
    "边界条件",
    "前提漏洞",
    "证伪",
    "相反的观点",
    "挑刺",
)

CLARIFY_SIGNALS: tuple[str, ...] = (
    "继续澄清",
    "澄清一下",
    "澄清原意",
    "回到原文",
    "回到文本",
    "再解释",
    "前置定义",
    "作者原意",
)


def get_dialogue_stage_options(current_stage: str) -> list[dict[str, Any]]:
    """返回由用户主导节奏的四项自然下一步选择，不按固定轮数强行推进。"""
    active = current_stage if current_stage in STAGE_ORDER else "clarify"
    return [
        {
            "stage": "clarify",
            "label": "继续澄清",
            "description": "回到原文语境，继续核对作者原意与前提条件",
            "is_current": active == "clarify",
        },
        {
            "stage": "challenge",
            "label": "提出反例",
            "description": "从反方立场、例外情形与失效边界检验当前判断",
            "is_current": active == "challenge",
        },
        {
            "stage": "expand",
            "label": "跨书比较",
            "description": "引入书库内其他书目或外部参照系横向对照",
            "is_current": active == "expand",
        },
        {
            "stage": "synthesize",
            "label": "结束对话并整理",
            "description": "汇总本议题已形成的判断与待观察边界，准备收束",
            "is_current": active == "synthesize",
        },
    ]


def _format_evidence_digest(book: dict[str, Any], *, max_items: int | None = None) -> str:
    """按章节完整汇总本书全部个人划线、想法与已恢复语境，默认不静默截断任何划线。"""
    lines: list[str] = [
        f"书名：《{book['title']}》",
        f"作者：{book.get('author') or '未知'}",
        f"语境级别：{book.get('context_level') or 'L1'}",
    ]
    if book.get("intro"):
        lines.append(f"书目简介：{str(book['intro']).strip()}")
    chapters = [ch["title"] for ch in (book.get("chapters") or []) if ch.get("title")]
    if chapters:
        lines.append("章节目录：" + " / ".join(chapters))

    evidence = list(book.get("evidence") or [])
    if max_items is not None and max_items > 0:
        evidence = evidence[:max_items]

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[str] = []
    for ch_title in chapters:
        if ch_title not in chapter_order:
            chapter_order.append(ch_title)
    for ev in evidence:
        ch = str(ev.get("chapter_title") or "未分章节").strip() or "未分章节"
        if ch not in chapter_order:
            chapter_order.append(ch)
        grouped[ch].append(ev)

    lines.append(f"\n个人划线与想法证据清单（共 {len(evidence)} 条，按章节完整收录）：")
    for ch in chapter_order:
        items = grouped.get(ch) or []
        if not items:
            continue
        lines.append(f"\n### {ch}（{len(items)} 条）")
        for ev in items:
            q = (ev.get("quote_text") or "").replace("\n", " ").strip()
            t = (ev.get("thought_text") or "").replace("\n", " ").strip()
            entry = f"- [{ev['id']}] 原文：{q}" if q else f"- [{ev['id']}]"
            if t:
                entry += f"｜读者想法：{t}"
            lines.append(entry)

    contexts = book.get("context_blocks") or []
    if contexts:
        lines.append(f"\n已恢复上下文片段（共 {len(contexts)} 条）：")
        for ctx in contexts:
            lines.append(f"- ({ctx['context_level']}｜{ctx['source_label']}) {ctx['content_text']}")
    return "\n".join(lines)


def _fallback_generate_agenda(book: dict[str, Any]) -> dict[str, Any]:
    """未配置模型密钥时，基于真实划线章节分布与个人批注生成结构化候选议程。"""
    evidence = book.get("evidence") or []
    by_chapter: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ev in evidence:
        by_chapter[ev.get("chapter_title") or "核心摘录"].append(ev)

    chapters_sorted = sorted(by_chapter.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    agenda: list[dict[str, Any]] = []

    # 若已有整理主线，直接复用为高质量候选议题
    existing_threads = book.get("threads") or []
    if existing_threads:
        for idx, t in enumerate(existing_threads[:5]):
            agenda.append(
                {
                    "index": idx,
                    "title": t["title"],
                    "question": t.get("open_tension") or f"围绕「{t['title']}」，原书论证的前提边界是什么？",
                    "evidence_ids": list(t.get("evidence_ids") or [])[:3],
                    "rationale": "系统依据已有跨章节思考主线归纳，供你筛选或调整讨论顺序。",
                    "selected": True,
                    "status": "pending",
                }
            )
    else:
        for idx, (ch_title, items) in enumerate(chapters_sorted[:4]):
            sample = items[0]
            with_thought = next((x for x in items if x.get("thought_text")), sample)
            snippet = (with_thought.get("quote_text") or with_thought.get("thought_text") or "")[:36]
            title = f"{ch_title}中的核心判断" if len(ch_title) <= 18 else f"{ch_title[:16]}核心追问"
            question = (
                f"你在「{ch_title}」中特别标注了“{snippet}…”，"
                + (
                    f"并写下“{with_thought['thought_text'][:36]}”。这一判断是否适用于当前现实处境？"
                    if with_thought.get("thought_text")
                    else "这条划线背后的成立条件和例外边界是什么？"
                )
            )
            agenda.append(
                {
                    "index": idx,
                    "title": title,
                    "question": question,
                    "evidence_ids": [x["id"] for x in items[:3]],
                    "rationale": f"该方向聚合了「{ch_title}」的 {len(items)} 条个人记录（系统归纳候选，待你确认）。",
                    "selected": True,
                    "status": "pending",
                }
            )

    overview = book.get("overview_markdown") or (
        f"《{book['title']}》当前已收录 {len(evidence)} 条个人阅读记录，覆盖 {len(by_chapter)} 个章节单元，"
        f"语境级别为 {book.get('context_level') or 'L1'}。"
        f"从划线分布来看，你的阅读注意力主要集中在{'、'.join(ch for ch, _ in chapters_sorted[:3]) or '核心篇章'}。"
        "下方候选议程由系统依据划线密度与个人批注提出，你可以勾选、修改或重排后再进入逐题深谈。"
    )
    return {"overview_markdown": overview, "agenda": agenda}


def start_book_dialogue(
    repo: LibraryRepository,
    book_id: str,
    *,
    llm_config: dict[str, Any] | None = None,
    force_new: bool = False,
) -> dict[str, Any]:
    """初始化或恢复单书议程深谈会话，返回会话状态与全书概览。"""
    book = repo.get_book(book_id)
    if not book:
        raise ValueError(f"未找到书籍：{book_id}")

    if not force_new:
        existing = repo.get_latest_dialogue_for_book(book_id)
        if existing:
            return {"session": existing, "book": book, "mode": "resumed"}

    client = LLMClient(llm_config)
    mode = "local_grounded"
    if client.is_configured and (book.get("evidence") or []):
        try:
            digest = _format_evidence_digest(book)
            parsed = client.complete_json(
                [
                    {"role": "system", "content": AGENDA_SYSTEM_PROMPT},
                    {"role": "user", "content": digest},
                ]
            )
            overview = str(parsed.get("overview_markdown") or "").strip()
            raw_agenda = parsed.get("agenda") or []
            valid_ev_ids = {e["id"] for e in (book.get("evidence") or [])}
            agenda: list[dict[str, Any]] = []
            for idx, item in enumerate(raw_agenda[:6]):
                if not isinstance(item, dict) or not item.get("title"):
                    continue
                ev_ids = [eid for eid in (item.get("evidence_ids") or []) if eid in valid_ev_ids]
                agenda.append(
                    {
                        "index": idx,
                        "title": str(item["title"]).strip(),
                        "question": str(item.get("question") or "").strip(),
                        "evidence_ids": ev_ids,
                        "rationale": str(item.get("rationale") or "").strip(),
                        "selected": True,
                        "status": "pending",
                    }
                )
            if agenda:
                if overview and not book.get("overview_markdown"):
                    repo.update_book_fields(book_id, overview_markdown=overview)
                session = repo.create_dialogue_session(book_id, agenda)
                mode = "llm"
                return {"session": session, "book": repo.get_book(book_id), "mode": mode}
        except Exception:
            pass

    fallback = _fallback_generate_agenda(book)
    if fallback["overview_markdown"] and not book.get("overview_markdown"):
        repo.update_book_fields(book_id, overview_markdown=fallback["overview_markdown"])
    session = repo.create_dialogue_session(book_id, fallback["agenda"])
    return {"session": session, "book": repo.get_book(book_id), "mode": mode}


def confirm_dialogue_agenda(
    repo: LibraryRepository,
    session_id: str,
    agenda_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """由读者确认、修改并勾选本轮要深谈的议题，自动开启第一个议题的开场引导。"""
    session = repo.get_dialogue_session(session_id)
    if not session:
        raise ValueError(f"未找到对话会话：{session_id}")
    book = repo.get_book(session["book_id"])
    if not book:
        raise ValueError("关联书籍不存在。")

    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(agenda_items):
        normalized.append(
            {
                "index": idx,
                "title": str(item.get("title") or f"议题 {idx + 1}").strip(),
                "question": str(item.get("question") or "").strip(),
                "evidence_ids": list(item.get("evidence_ids") or []),
                "rationale": str(item.get("rationale") or "").strip(),
                "selected": bool(item.get("selected", True)),
                "status": "pending",
            }
        )
    selected_indices = [item["index"] for item in normalized if item["selected"]]
    if not selected_indices and normalized:
        normalized[0]["selected"] = True
        selected_indices = [0]

    first_idx = selected_indices[0] if selected_indices else 0
    if normalized:
        normalized[first_idx]["status"] = "active"

    updated = repo.update_dialogue_session(
        session_id,
        status="discussing",
        agenda=normalized,
        active_topic_idx=first_idx,
        current_stage="clarify",
    )
    assert updated is not None

    # 如果尚无对话轮次，插入一条锚定第一个议题的开场提示
    if not updated["turns"] and normalized:
        topic = normalized[first_idx]
        ev_map = {e["id"]: e for e in (book.get("evidence") or [])}
        quotes = [
            f"「{ev_map[eid]['quote_text']}」（{ev_map[eid].get('chapter_title') or '原文'}）"
            for eid in topic["evidence_ids"][:2]
            if eid in ev_map and ev_map[eid].get("quote_text")
        ]
        opening = (
            f"关于 **{topic['title']}**：\n\n"
            + (f"原文：{'；'.join(quotes)}\n\n" if quotes else "")
            + f"{topic['question'] or '结合这段原文与你的阅读感受，你最想追问哪一点？'}"
        )
        repo.add_dialogue_turn(
            session_id=session_id,
            topic_idx=first_idx,
            role="assistant",
            stage="clarify",
            content=opening,
            cited_evidence_ids=topic["evidence_ids"][:2],
        )
        updated = repo.get_dialogue_session(session_id) or updated

    return updated


def _has_any_signal(user_message: str, signals: tuple[str, ...]) -> bool:
    text = (user_message or "").strip()
    if not text:
        return False
    return any(signal in text for signal in signals)


def _has_convergence_signal(user_message: str) -> bool:
    return _has_any_signal(user_message, CONVERGENCE_SIGNALS)


def _next_stage(
    current_stage: str,
    topic_user_turns: int = 0,
    *,
    user_message: str = "",
    stage_override: str | None = None,
) -> str:
    """按显式 stage_override 或读者发言中的自然意图切换阶段，不按固定轮数强行推进，也不会卡死在澄清阶段。"""
    if stage_override:
        mapped = STAGE_ALIASES.get(stage_override.strip()) or STAGE_ALIASES.get(stage_override.strip().lower())
        if mapped:
            return mapped
    stage = current_stage if current_stage in STAGE_ORDER else "clarify"
    if _has_any_signal(user_message, CONVERGENCE_SIGNALS):
        return "synthesize"
    if _has_any_signal(user_message, EXPAND_SIGNALS):
        return "expand"
    if _has_any_signal(user_message, CHALLENGE_SIGNALS):
        return "challenge"
    if _has_any_signal(user_message, CLARIFY_SIGNALS):
        return "clarify"
    return stage


def _build_grounded_fallback_reply(
    book: dict[str, Any],
    topic: dict[str, Any],
    user_message: str,
    next_stage: str,
    cited_quotes: list[dict[str, Any]],
) -> str:
    ev_text = (
        f"对照原文（{cited_quotes[0].get('chapter_title') or '正文'}）“{cited_quotes[0]['quote_text']}”，"
        if cited_quotes
        else ""
    )
    next_hint = "下一步你可以任选继续澄清原意、提出反例检验边界、与书库其他书跨书比较，或直接结束本轮对话并整理总结。"
    if next_stage == "clarify":
        return (
            f"你的切入点抓住了这段论述的核心：{user_message}。\n\n"
            f"{ev_text}作者在这里依赖的具体前提值得再核对一层：如果把这一命题放回具体的历史条件、制度约束或文本处境中检验，哪些隐含假设一旦变动，原书结论就会随之松动？\n\n"
            f"{next_hint}"
        )
    if next_stage == "challenge":
        return (
            f"这个观察很敏锐：{user_message}。\n\n"
            f"{ev_text}如果从强反方立论来检验这一判断：支持相反解释的人会如何拆解作者的前提？在今天的现实或文本处境中，这一机制最容易在哪类约束条件下失效？\n\n"
            f"{next_hint}"
        )
    if next_stage == "expand":
        return (
            f"这里已经出现了一个值得展开对照的张力。{ev_text}你的回应点出了单靠书内视角难以穷尽的边界。\n\n"
            "把这一问题放进跨书参照系中看，通常会面临竞争性解释：一类强调个体理性与判断力，另一类强调制度激励、结构约束与外部偶然性。"
            f"针对「{topic['title']}」，如果结合你书库里的其他相关书目来对撞，你更看重哪一项决定性变量？\n\n"
            f"{next_hint}"
        )
    return (
        f"围绕「{topic['title']}」，当前阶段判断可以整理为三点：\n\n"
        f"1. **原书立足点**：{cited_quotes[0]['quote_text'] if cited_quotes else topic['title']}。\n"
        f"2. **你的推进**：{user_message}。\n"
        "3. **待续边界**：制度约束、个体选择与具体语境之间的张力，可继续结合书库内其他书目对照核验。\n\n"
        "本议题可就此结束并写入笔记；如需继续澄清、提出反例或切换下一议题，也可随时继续。"
    )


def stream_dialogue_turn(
    repo: LibraryRepository,
    *,
    session_id: str,
    user_message: str,
    llm_config: dict[str, Any] | None = None,
    stage_override: str | None = None,
    topic_idx_override: int | None = None,
) -> Iterator[dict[str, Any]]:
    """
    处理一轮读者发言，通过生成器产生 SSE 事件：
    - event: meta（阶段与关联证据）
    - event: delta（逐块输出文本）
    - event: done（持久化后的完整轮次与会话状态）
    """
    session = repo.get_dialogue_session(session_id)
    if not session:
        raise ValueError(f"未找到对话会话：{session_id}")
    book = repo.get_book(session["book_id"])
    if not book:
        raise ValueError("关联书籍不存在。")

    agenda = list(session.get("agenda") or [])
    topic_idx = session["active_topic_idx"] if topic_idx_override is None else topic_idx_override
    topic = next((item for item in agenda if item["index"] == topic_idx), None)
    if topic is None and agenda:
        topic = agenda[0]
        topic_idx = topic["index"]
    if topic is None:
        topic = {"index": 0, "title": f"《{book['title']}》核心讨论", "question": "", "evidence_ids": []}

    user_text = (user_message or "").strip()
    if not user_text:
        raise ValueError("发言内容不能为空。")

    topic_user_turns = sum(
        1 for t in session["turns"] if t["topic_idx"] == topic_idx and t["role"] == "user"
    )
    current_stage = _next_stage(
        session["current_stage"],
        topic_user_turns,
        user_message=user_text,
        stage_override=stage_override,
    )

    repo.add_dialogue_turn(
        session_id=session_id,
        topic_idx=topic_idx,
        role="user",
        stage=current_stage,
        content=user_text,
    )

    ev_map = {e["id"]: e for e in (book.get("evidence") or [])}
    cited_ev_ids = [eid for eid in (topic.get("evidence_ids") or []) if eid in ev_map]
    cited_quotes = [ev_map[eid] for eid in cited_ev_ids]
    stage_label = dict(STAGES).get(current_stage, current_stage)
    stage_options = get_dialogue_stage_options(current_stage)

    yield {
        "event": "meta",
        "data": {
            "topic_idx": topic_idx,
            "topic_title": topic["title"],
            "stage": current_stage,
            "stage_label": stage_label,
            "available_next_stages": stage_options,
            "cited_evidence": [
                {
                    "id": e["id"],
                    "chapter_title": e.get("chapter_title") or "",
                    "quote_text": e.get("quote_text") or "",
                }
                for e in cited_quotes
            ],
        },
    }

    client = LLMClient(llm_config)
    accumulated: list[str] = []
    mode = "local_grounded"

    if client.is_configured:
        topic_evidence_block = "\n".join(
            f"- [{e['id']}｜{e.get('chapter_title') or '原文'}] {e.get('quote_text')}"
            + (f"（读者想法：{e['thought_text']}）" if e.get("thought_text") else "")
            for e in cited_quotes
        )
        full_digest = _format_evidence_digest(book)
        history_msgs = [
            {
                "role": "system",
                "content": (
                    f"{DIALOGUE_TURN_SYSTEM_PROMPT}\n\n"
                    f"书籍：《{book['title']}》（{book.get('author') or '未知'}），语境级别：{book.get('context_level') or 'L1'}\n"
                    f"当前议题：{topic['title']}\n"
                    f"当前参考状态：{current_stage}（{stage_label}）\n"
                    + (f"当前议题重点关联原文：\n{topic_evidence_block}\n\n" if topic_evidence_block else "")
                    + f"全书完整划线与语境索引：\n{full_digest}"
                ),
            }
        ]
        for turn in session["turns"]:
            if turn["topic_idx"] == topic_idx:
                history_msgs.append({"role": turn["role"], "content": turn["content"]})
        history_msgs.append({"role": "user", "content": user_text})
        try:
            for chunk in client.stream_complete(history_msgs, max_tokens=2000):
                accumulated.append(chunk)
                yield {"event": "delta", "data": {"text": chunk}}
            mode = "llm"
        except Exception:
            accumulated = []

    if not accumulated:
        reply = _build_grounded_fallback_reply(book, topic, user_text, current_stage, cited_quotes)
        for step in range(0, len(reply), 24):
            piece = reply[step : step + 24]
            accumulated.append(piece)
            yield {"event": "delta", "data": {"text": piece}}

    full_reply = "".join(accumulated).strip()
    saved_turn = repo.add_dialogue_turn(
        session_id=session_id,
        topic_idx=topic_idx,
        role="assistant",
        stage=current_stage,
        content=full_reply,
        cited_evidence_ids=cited_ev_ids,
    )
    updated_session = repo.update_dialogue_session(
        session_id,
        active_topic_idx=topic_idx,
        current_stage=current_stage,
    )
    yield {
        "event": "done",
        "data": {
            "mode": mode,
            "turn": saved_turn,
            "session": updated_session,
            "available_next_stages": stage_options,
            "can_conclude": current_stage == "synthesize",
        },
    }


def advance_dialogue_topic(repo: LibraryRepository, session_id: str, next_topic_idx: int | None = None) -> dict[str, Any]:
    """将当前议题标记完成并切换至下一个已勾选议题。"""
    session = repo.get_dialogue_session(session_id)
    if not session:
        raise ValueError(f"未找到对话会话：{session_id}")
    agenda = list(session.get("agenda") or [])
    cur_idx = session["active_topic_idx"]
    for item in agenda:
        if item["index"] == cur_idx:
            item["status"] = "done"

    selected = [item for item in agenda if item.get("selected")]
    target = None
    if next_topic_idx is not None:
        target = next((item for item in agenda if item["index"] == next_topic_idx), None)
    else:
        target = next((item for item in selected if item["status"] != "done"), None)

    if target is None:
        updated = repo.update_dialogue_session(
            session_id,
            status="completed",
            agenda=agenda,
            current_stage="synthesize",
        )
        assert updated is not None
        return updated

    target["status"] = "active"
    updated = repo.update_dialogue_session(
        session_id,
        status="discussing",
        agenda=agenda,
        active_topic_idx=target["index"],
        current_stage="clarify",
    )
    assert updated is not None
    # 插入该新议题的开场引导
    has_turns_for_target = any(t["topic_idx"] == target["index"] for t in updated["turns"])
    if not has_turns_for_target:
        prompt_msg = (
            f"关于 **{target['title']}**：\n\n"
            f"{target.get('question') or '围绕这一线索，你想从哪段原文谈起？'}"
        )
        repo.add_dialogue_turn(
            session_id=session_id,
            topic_idx=target["index"],
            role="assistant",
            stage="clarify",
            content=prompt_msg,
            cited_evidence_ids=list(target.get("evidence_ids") or [])[:2],
        )
        updated = repo.get_dialogue_session(session_id) or updated
    return updated
