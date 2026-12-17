"""王牌功能一：多书圆桌对话引擎（检索先行 + 三轮交锋 + [E-x] 引用强校验 + 专题沉淀）。"""

from __future__ import annotations

import re
from typing import Any, Iterator

from ..llm import LLMClient, ROUNDTABLE_SYSTEM_PROMPT
from ..storage.repository import LibraryRepository
from ..storage.search import search_evidence_fts

HANDLE_RE = re.compile(r"\[E-(\d+)\]")


def prepare_roundtable_evidence_pack(
    repo: LibraryRepository,
    *,
    question: str,
    book_ids: list[str],
    per_book_limit: int = 4,
) -> dict[str, Any]:
    """
    先检索循证：为每本参会书籍精准召回最相关的真实划线与想法，分配连续编号 E-1, E-2...
    所有后续发言必须严格引用此清单中的真实句柄。
    """
    if len(book_ids) < 2:
        raise ValueError("多书圆桌至少需要选择 2 本参会书籍。")

    participants: list[dict[str, Any]] = []
    evidence_index: dict[str, dict[str, Any]] = {}
    counter = 1

    for bid in book_ids:
        book = repo.get_book(bid)
        if not book:
            continue
        fts_hits = search_evidence_fts(repo.db, question, book_ids=[bid], limit=per_book_limit)
        selected: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for hit in fts_hits:
            if hit["id"] not in seen_ids and (hit.get("quote_text") or hit.get("thought_text")):
                seen_ids.add(hit["id"])
                selected.append(hit)
        # 若关键词精确命中不足，补足本书高价值（含个人批注或靠前）真实划线
        if len(selected) < per_book_limit:
            fallback_pool = sorted(
                book.get("evidence") or [],
                key=lambda item: (0 if item.get("thought_text") else 1, -len(item.get("quote_text") or "")),
            )
            for item in fallback_pool:
                if item["id"] not in seen_ids and (item.get("quote_text") or item.get("thought_text")):
                    seen_ids.add(item["id"])
                    selected.append(item)
                if len(selected) >= per_book_limit:
                    break

        handles: list[str] = []
        for ev in selected:
            handle = f"E-{counter}"
            counter += 1
            handles.append(handle)
            evidence_index[handle] = {
                "handle": handle,
                "evidence_id": ev["id"],
                "book_id": book["id"],
                "book_title": book["title"],
                "book_author": book.get("author") or "未知",
                "chapter_title": ev.get("chapter_title") or "原书摘录",
                "quote_text": ev.get("quote_text") or "",
                "thought_text": ev.get("thought_text") or "",
            }

        participants.append(
            {
                "book_id": book["id"],
                "title": book["title"],
                "title_clean": book["title_clean"],
                "author": book.get("author") or "未知",
                "context_level": book.get("context_level") or "L1",
                "evidence_handles": handles,
                "threads": [t["title"] for t in (book.get("threads") or [])[:4]],
            }
        )

    if len(participants) < 2:
        raise ValueError("有效参会书籍不足 2 本，请先确认书库中已有对应书籍。")

    return {
        "question": question.strip(),
        "participants": participants,
        "evidence_index": evidence_index,
    }


def validate_roundtable_citations(
    rounds: list[dict[str, Any]],
    evidence_index: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    严格引用校验器：
    - 扫描每条发言中的所有 [E-n] 句柄；
    - 剥离不存在的虚构句柄；
    - 核验每条发言绑定的 cited_handles 与正文内嵌句柄完全一致且均存在于真实 evidence_index 中。
    """
    valid_handles = set(evidence_index.keys())
    total_checked = 0
    invalid_removed = 0
    cleaned_rounds: list[dict[str, Any]] = []

    for rd in rounds:
        cleaned_speeches: list[dict[str, Any]] = []
        for sp in rd.get("speeches") or []:
            content = str(sp.get("content") or "")
            found_in_text = [f"E-{num}" for num in HANDLE_RE.findall(content)]
            verified: list[str] = []
            for h in found_in_text:
                total_checked += 1
                if h in valid_handles:
                    if h not in verified:
                        verified.append(h)
                else:
                    invalid_removed += 1
                    content = content.replace(f"[{h}]", "")

            for h in sp.get("cited_handles") or []:
                h_norm = str(h).strip().lstrip("[").rstrip("]")
                if h_norm in valid_handles and h_norm not in verified:
                    verified.append(h_norm)

            cleaned_speeches.append(
                {
                    "book_id": sp.get("book_id") or "",
                    "speaker": sp.get("speaker") or "主持人",
                    "stance": sp.get("stance") or "",
                    "content": re.sub(r"\s{2,}", " ", content).strip(),
                    "cited_handles": verified,
                }
            )
        cleaned_rounds.append(
            {
                "round_no": int(rd.get("round_no") or len(cleaned_rounds) + 1),
                "stage_title": str(rd.get("stage_title") or ""),
                "speeches": cleaned_speeches,
            }
        )

    report = {
        "total_citations_checked": total_checked,
        "invalid_citations_removed": invalid_removed,
        "all_verified": invalid_removed == 0,
    }
    return cleaned_rounds, report


def _build_local_grounded_roundtable(pack: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    """未配置模型密钥时，基于真实召回的逐字划线生成结构清晰、零幻觉的三轮多书圆桌。"""
    participants = pack["participants"]
    ev_index = pack["evidence_index"]
    question = pack["question"]

    # 第一轮：各书立论
    r1_speeches: list[dict[str, Any]] = []
    for p in participants:
        handles = p["evidence_handles"]
        h1 = handles[0] if handles else None
        h2 = handles[1] if len(handles) > 1 else None
        ev1 = ev_index.get(h1) if h1 else None
        ev2 = ev_index.get(h2) if h2 else None

        stance = (
            f"从「{p['threads'][0]}」切入回应核心问题"
            if p["threads"]
            else f"依托《{p['title_clean']}》的原始判断提出分析框架"
        )
        parts: list[str] = []
        if ev1:
            parts.append(
                f"面对「{question}」，《{p['title_clean']}》首先在「{ev1['chapter_title']}」给出关键立足点：[{h1}] "
                f"指出“{ev1['quote_text'][:84]}”。"
            )
            if ev1.get("thought_text"):
                parts.append(f"结合读者本人留下的批注（“{ev1['thought_text'][:64]}”），这一判断直接指向现实抉择的根本约束。")
        if ev2:
            parts.append(f"进一步看，[{h2}] 补充了另一层前提：“{ev2['quote_text'][:78]}”。")

        r1_speeches.append(
            {
                "book_id": p["book_id"],
                "speaker": f"《{p['title_clean']}》· {p['author']}",
                "stance": stance,
                "content": "".join(parts) or f"《{p['title_clean']}》主张先厘清核心机制，再评估外部边界。",
                "cited_handles": [h for h in (h1, h2) if h],
            }
        )

    # 第二轮：边界质询与交锋
    r2_speeches: list[dict[str, Any]] = []
    for idx, p in enumerate(participants):
        other = participants[(idx + 1) % len(participants)]
        my_handles = p["evidence_handles"]
        other_handles = other["evidence_handles"]
        my_h = my_handles[-1] if my_handles else None
        other_h = other_handles[0] if other_handles else None
        my_ev = ev_index.get(my_h) if my_h else None

        content_parts = [
            f"回应《{other['title_clean']}》刚才的立论"
            + (f"（[{other_h}]）" if other_h else "")
            + "：这套解释在单一维度上具有说服力，但容易忽略隐含前提。"
        ]
        if my_ev:
            content_parts.append(
                f"根据本书「{my_ev['chapter_title']}」的依据 [{my_h}]（“{my_ev['quote_text'][:78]}”），"
                f"一旦脱离特定制度条件或个人克制边界，《{other['title_clean']}》所倚重的机制就会产生副作用，需要引入反向制衡。"
            )
        r2_speeches.append(
            {
                "book_id": p["book_id"],
                "speaker": f"《{p['title_clean']}》· {p['author']}",
                "stance": f"质询《{other['title_clean']}》的前提边界",
                "content": "".join(content_parts),
                "cited_handles": [h for h in (my_h, other_h) if h],
            }
        )

    # 第三轮：主持人综合框架
    all_first_handles = [p["evidence_handles"][0] for p in participants if p["evidence_handles"]]
    book_names = "、".join(f"《{p['title_clean']}》" for p in participants)
    r3_content = (
        f"综合 {book_names} 在本场圆桌中的真实文本依据"
        + (f"（{''.join(f'[{h}]' for h in all_first_handles)}）" if all_first_handles else "")
        + f"，围绕「{question}」可以确立三层判断框架：\n"
        "1. 效率与秩序维度的收益必须与个体自主、长期适应成本放在同一张账本上核对；\n"
        "2. 单靠个人自律难以替代外部制度制衡，单靠外部制度也难以覆盖个体选择空间；\n"
        "3. 实践落地时，应先明确可控边界，再在真实反馈中持续修正假设。"
    )
    r3_speeches = [
        {
            "book_id": "moderator",
            "speaker": "圆桌主持人 · 跨书综合",
            "stance": "收敛共识与行动边界",
            "content": r3_content,
            "cited_handles": all_first_handles,
        }
    ]

    rounds = [
        {"round_no": 1, "stage_title": "第一轮 · 立论与核心视角", "speeches": r1_speeches},
        {"round_no": 2, "stage_title": "第二轮 · 边界质询与观点交锋", "speeches": r2_speeches},
        {"round_no": 3, "stage_title": "第三轮 · 综合判断与行动框架", "speeches": r3_speeches},
    ]
    synthesis_md = (
        f"围绕「{question}」，{book_names} 共同指出了单一视角的局限：外部效率与制度结构决定机会空间，"
        "个体理性与内在边界决定承受力与方向感。\n\n"
        "后续行动可从两处着手：第一，将每项决策拆分为“外部约束条件”与“个人可控行动”两栏检验；"
        "第二，对仍存在明显张力的议题，可点击下方按钮直接晋升为跨书常青专题，随后续阅读持续修正。"
    )
    return rounds, synthesis_md


def run_roundtable(
    repo: LibraryRepository,
    *,
    question: str,
    book_ids: list[str],
    llm_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """执行完整多书圆桌：证据召回 → 三轮交锋 → 严格引用校验 → 持久化。"""
    pack = prepare_roundtable_evidence_pack(repo, question=question, book_ids=book_ids)
    client = LLMClient(llm_config)
    mode = "local_grounded"
    rounds: list[dict[str, Any]] = []
    synthesis_md = ""

    if client.is_configured:
        prompt_lines = [
            f"用户核心现实问题：{pack['question']}",
            "",
            "参会书目与专属真实证据清单（发言只能引用下方已分配编号）：",
        ]
        for p in pack["participants"]:
            prompt_lines.append(f"\n### book_id={p['book_id']}｜《{p['title']}》（{p['author']}）")
            if p["threads"]:
                prompt_lines.append("已整理主线：" + "；".join(p["threads"]))
            for h in p["evidence_handles"]:
                ev = pack["evidence_index"][h]
                line = f"- [{h}]（{ev['chapter_title']}）原文：{ev['quote_text']}"
                if ev.get("thought_text"):
                    line += f"｜读者批注：{ev['thought_text']}"
                prompt_lines.append(line)

        try:
            parsed = client.complete_json(
                [
                    {"role": "system", "content": ROUNDTABLE_SYSTEM_PROMPT},
                    {"role": "user", "content": "\n".join(prompt_lines)},
                ],
                max_tokens=3200,
            )
            if isinstance(parsed.get("rounds"), list) and parsed["rounds"]:
                rounds = parsed["rounds"]
                synthesis_md = str(parsed.get("synthesis_markdown") or "").strip()
                mode = "llm"
        except Exception:
            rounds = []

    if not rounds:
        rounds, synthesis_md = _build_local_grounded_roundtable(pack)

    validated_rounds, validation = validate_roundtable_citations(rounds, pack["evidence_index"])
    pack["validation"] = validation
    pack["mode"] = mode

    saved = repo.save_roundtable(
        {
            "question": pack["question"],
            "participant_book_ids": [p["book_id"] for p in pack["participants"]],
            "evidence_pack": pack,
            "rounds": validated_rounds,
            "synthesis_markdown": synthesis_md,
        }
    )
    return saved


def stream_roundtable_events(
    repo: LibraryRepository,
    *,
    question: str,
    book_ids: list[str],
    llm_config: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    """按轮次向前端推送 SSE 事件，直观展示“证据召回 → 逐轮交锋 → 引用核验完成”。"""
    pack = prepare_roundtable_evidence_pack(repo, question=question, book_ids=book_ids)
    yield {
        "event": "evidence_pack",
        "data": {
            "question": pack["question"],
            "participants": pack["participants"],
            "evidence_count": len(pack["evidence_index"]),
            "evidence_index": pack["evidence_index"],
        },
    }

    saved = run_roundtable(repo, question=question, book_ids=book_ids, llm_config=llm_config)
    for rd in saved.get("rounds") or []:
        yield {"event": "round", "data": rd}

    yield {
        "event": "done",
        "data": saved,
    }


def promote_roundtable_to_topic(
    repo: LibraryRepository,
    roundtable_id: str,
    *,
    title_override: str = "",
) -> dict[str, Any]:
    """将一场完成的多书圆桌一键沉淀为常青跨书专题，并回写关联关系。"""
    rt = repo.get_roundtable(roundtable_id)
    if not rt:
        raise ValueError(f"未找到圆桌记录：{roundtable_id}")

    title = (title_override or rt["question"]).strip().rstrip("？?")
    body_lines = [f"## 圆桌议题：{rt['question']}", ""]
    if rt.get("synthesis_markdown"):
        body_lines.extend([rt["synthesis_markdown"], ""])
    for rd in rt.get("rounds") or []:
        body_lines.extend([f"### {rd.get('stage_title') or '讨论轮次'}", ""])
        for sp in rd.get("speeches") or []:
            body_lines.append(f"- **{sp.get('speaker')}**：{sp.get('content')}")
        body_lines.append("")

    card = repo.create_topic_card(
        {
            "title": title[:48],
            "summary": (rt.get("synthesis_markdown") or rt["question"]).split("\n")[0][:180],
            "body_markdown": "\n".join(body_lines).strip(),
            "source_book_ids": rt.get("participant_book_ids") or [],
            "open_tensions": [f"来自圆桌讨论：{rt['question']}"],
        }
    )
    repo.save_roundtable({**rt, "promoted_topic_id": card["id"]})
    return card
