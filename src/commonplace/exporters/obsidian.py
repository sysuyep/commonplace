"""Obsidian 导出器：单书主文档增量安全写入 + 成熟跨书专题 + 原生 JSON Canvas 白板。"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

from ..config import resolve_notes_dir
from ..models import ExportPreview, ExportResult
from ..storage.repository import normalize_themes
from .base import (
    CONTEXT_LEVEL_LABELS,
    topic_block,
    merge_managed_markdown,
    merge_note,
    render_evidence_index_markdown,
    render_synthesis_body_markdown,
    safe_filename,
)

RELATION_LABELS = {
    "supports": "互相印证",
    "complements": "边界补充",
    "contradicts": "观点冲突",
    "extends": "延伸应用",
}

LINEAGE_RELATION_LABELS = {
    "supports": "延续发展",
    "extends": "延续发展",
    "complements": "并行路线",
    "contradicts": "反方观点",
}

_TOPIC_CATEGORY_RULES = (
    ("组织与管理", ("组织", "管理", "放权", "自治", "人才", "领导", "团队", "文化", "工序", "作坊", "流水线", "科层")),
    ("工作与社会", ("工作", "闲暇", "劳动", "消费", "职业", "社会", "伦理", "意义", "阶层")),
    ("投资与决策", ("投资", "护城河", "复利", "赔率", "概率", "风险", "周期", "资本", "市场", "估值", "决策", "商业")),
    ("方法与认知", ("方法", "思维", "认知", "写作", "笔记", "卡片", "系统", "心智", "学习", "逻辑")),
    ("历史与制度", ("历史", "制度", "财政", "文明", "国家", "帝国", "演化", "经济史")),
)


def _extract_finished_date(book: dict[str, Any]) -> str:
    """提取标准化的完成日期（YYYY-MM-DD 或 YYYY-MM），未记录时返回空串。"""
    meta = book.get("metadata") or {}
    candidates = [
        book.get("finished_at"),
        meta.get("finished_at"),
        meta.get("finishedAt"),
        meta.get("read_date"),
        meta.get("完成日期"),
    ]
    for raw in candidates:
        text = str(raw or "").strip()
        if m := re.match(r"^(\d{4}-\d{2}(?:-\d{2})?)", text):
            return m.group(1)
    personal_ev = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
    dates = sorted(str(e.get("created_at") or "") for e in personal_ev if e.get("created_at"))
    if dates:
        if m := re.match(r"^(\d{4}-\d{2}-\d{2}|\d{4}-\d{2})", dates[-1]):
            return m.group(1)
    return ""


def _yaml_text(value: str) -> str:
    if re.fullmatch(r"[a-zA-Z_\u4e00-\u9fff][\w .·、，。；：（）《》-]*", value) and value.lower() not in {
        "true", "false", "yes", "no", "on", "off", "null",
    }:
        return value
    return json.dumps(value, ensure_ascii=False)


def _build_obsidian_header(book: dict[str, Any], *, use_obsidian_callouts: bool = True) -> str:
    ctx_level = str(book.get("context_level") or "L1")
    status_label = "已读完" if book.get("status") == "finished" else "在读"
    ev_count = book.get("evidence_count", len(book.get("evidence") or []))
    tags = ["阅读笔记", book.get("source_platform") or "reading"]
    themes = normalize_themes(
        book.get("themes")
        if book.get("themes") is not None
        else (book.get("metadata") or {}).get("themes")
    )
    author = str(book.get("author") or "").strip()
    finished_date = _extract_finished_date(book)
    frontmatter = [
        "---",
        f"书名: {_yaml_text(book['title'])}",
    ]
    if author:
        frontmatter.append(f"作者: {_yaml_text(author)}")
    frontmatter.append(f"状态: {status_label}")
    if finished_date:
        frontmatter.append(f"完成日期: {finished_date}")
    frontmatter.append(f"语境级别: {_yaml_text(ctx_level)}")
    if themes:
        frontmatter.append("主题:")
        frontmatter.extend(f"  - {_yaml_text(theme)}" for theme in themes)
    frontmatter.extend(
        [
            "标签:",
            *[f"  - {_yaml_text(tag)}" for tag in tags],
            "---",
            "",
            f"# {book['title']}",
            "",
        ]
    )
    if use_obsidian_callouts:
        info_lines = ["> [!info] 阅读档案"]
        if author:
            info_lines.append(f"> **作者**　{author}  ")
        info_lines.extend(
            [
                f"> **材料**　{book.get('source_platform') or 'universal'} · {ev_count} 条个人记录  ",
                f"> **语境**　{CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level)}",
            ]
        )
        frontmatter.extend(info_lines)
    else:
        info_lines = []
        if author:
            info_lines.append(f"> **作者**：{author}  ")
        info_lines.extend(
            [
                f"> **材料**：{book.get('source_platform') or 'universal'} · {ev_count} 条个人记录  ",
                f"> **语境**：{CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level)}",
            ]
        )
        frontmatter.extend(info_lines)
    return "\n".join(frontmatter)


def _infer_topic_category(explicit: str, themes: list[str], title: str) -> str:
    raw = str(explicit or "").strip()
    if raw:
        return raw
    joined = " ".join([*themes, title or ""])
    for cat_name, keywords in _TOPIC_CATEGORY_RULES:
        if any(kw in joined for kw in keywords):
            return cat_name
    if themes:
        return themes[0]
    return "专题阅读"


def _split_markdown_h2(body: str) -> tuple[str, list[tuple[str, str]]]:
    text = (body or "").replace("\r\n", "\n").strip()
    if not text:
        return "", []
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE))
    if not matches:
        return text, []
    preamble = text[: matches[0].start()].strip()
    sections: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        heading = m.group(1).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        sections.append((heading, text[start:end].strip()))
    return preamble, sections


def _first_sentence(text: str, *, max_len: int = 120) -> str:
    cleaned = re.sub(r"\s+", " ", str(text or "").strip())
    if not cleaned:
        return ""
    m = re.match(r"^(.+?[。！？.!?])", cleaned)
    sentence = m.group(1).strip() if m else cleaned
    return sentence[:max_len].strip()


def _extract_year_key(book: dict[str, Any], fallback_idx: int) -> tuple[int, int]:
    pub = str(book.get("publish_time") or "").strip()
    if m := re.search(r"(\d{4})", pub):
        return (int(m.group(1)), fallback_idx)
    return (9999, fallback_idx)


def _collect_topic_citations(source_books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    seen_quotes: set[str] = set()
    for book in source_books:
        evidence = [
            ev for ev in (book.get("evidence") or [])
            if ev.get("kind") != "crowd_highlight" and str(ev.get("quote_text") or "").strip()
        ]
        if not evidence:
            continue
        ev_by_id = {ev["id"]: ev for ev in evidence if ev.get("id")}
        ordered: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for th in book.get("threads") or []:
            for eid in th.get("evidence_ids") or []:
                if eid in ev_by_id and eid not in seen_ids:
                    ordered.append(ev_by_id[eid])
                    seen_ids.add(eid)
        for ev in evidence:
            eid = str(ev.get("id") or "")
            if eid and eid in seen_ids:
                continue
            ordered.append(ev)
        picked = 0
        for ev in ordered:
            quote = re.sub(r"\s+", " ", str(ev.get("quote_text") or "").strip())
            if not quote or quote[:80] in seen_quotes:
                continue
            seen_quotes.add(quote[:80])
            citations.append(
                {
                    "cid": len(citations) + 1,
                    "book_id": book.get("id", ""),
                    "book_title": book["title"],
                    "chapter": str(ev.get("chapter_title") or "正文摘录").strip(),
                    "quote": quote,
                }
            )
            picked += 1
            if picked >= 2:
                break
    return citations


def render_topic_card_markdown(
    card: dict[str, Any],
    books_by_id: dict[str, dict[str, Any]],
    *,
    cross_links: list[dict[str, Any]] | None = None,
    use_obsidian_callouts: bool = True,
) -> str:
    """
    渲染符合《主题阅读》规范且可被书斋看板完整回读的跨书主题笔记：
    - 标准 YAML frontmatter（type: 主题阅读 / category / title / tab_title / 主题 / books）
    - 标准章节结构（## 思想脉络 / ## 核心主张 / ## 核心分歧 / ## 综合判断 / ## 原文引证 / ## 来源书目）
    - 完整保留受管区标记与尾部 ## 我的补充 手写保护区
    """
    source_books = [
        books_by_id[bid]
        for bid in (card.get("source_book_ids") or [])
        if bid in books_by_id
    ]
    source_titles = [b["title"] for b in source_books]
    source_id_set = {b["id"] for b in source_books if b.get("id")}

    # 聚合主题标签（优先卡片显式标签，再汇集关联书目主题）
    raw_themes: list[str] = list(card.get("themes") or [])
    for bk in source_books:
        raw_themes.extend(
            normalize_themes(
                bk.get("themes")
                if bk.get("themes") is not None
                else (bk.get("metadata") or {}).get("themes")
            )
        )
    themes = normalize_themes(raw_themes)

    title = str(card.get("title") or "未命名主题").strip()
    tab_title = str(card.get("tab_title") or title[:16]).strip()
    category = _infer_topic_category(str(card.get("category") or ""), themes, title)

    fm_lines = [
        "---",
        "type: 主题阅读",
        f"category: {_yaml_text(category)}",
        f"title: {_yaml_text(title)}",
        f"tab_title: {_yaml_text(tab_title)}",
    ]
    if themes:
        fm_lines.append("主题:")
        fm_lines.extend(f"  - {_yaml_text(t)}" for t in themes)
    fm_lines.append("books:")
    fm_lines.extend(f"  - {_yaml_text(t)}" for t in source_titles)
    fm_lines.extend(["---", ""])
    header = "\n".join(fm_lines)

    # 筛选与当前专题相关的跨书关联
    link_ids = set(card.get("cross_link_ids") or [])
    related_links: list[dict[str, Any]] = []
    for lnk in cross_links or []:
        if (lnk.get("id") in link_ids) or (
            lnk.get("source_book_id") in source_id_set and lnk.get("target_book_id") in source_id_set
        ):
            related_links.append(lnk)

    preamble, existing_h2_list = _split_markdown_h2(str(card.get("body_markdown") or ""))
    existing_h2 = dict(existing_h2_list)

    body_lines: list[str] = [f"# {title}", ""]
    summary = str(card.get("summary") or "").strip()
    if summary:
        body_lines.extend([summary, ""])

    citations = _collect_topic_citations(source_books)
    cite_by_book: dict[str, list[int]] = {}
    for ci in citations:
        cite_by_book.setdefault(str(ci["book_id"]), []).append(int(ci["cid"]))

    # 1. ## 思想脉络
    existing_lineage = (
        existing_h2.get("思想脉络")
        or existing_h2.get("理论脉络")
        or existing_h2.get("演进脉络")
        or existing_h2.get("发展脉络")
    )
    if existing_lineage:
        body_lines.extend(["## 思想脉络", "", existing_lineage, ""])
    elif source_books:
        body_lines.extend(["## 思想脉络", ""])
        ordered_books = [
            bk
            for _, bk in sorted(
                enumerate(source_books),
                key=lambda pair: _extract_year_key(pair[1], pair[0]),
            )
        ]
        rel_by_book: dict[str, str] = {}
        for lnk in related_links:
            rel_label = LINEAGE_RELATION_LABELS.get(str(lnk.get("relation_type") or ""), "并行路线")
            rel_by_book.setdefault(str(lnk.get("target_book_id") or ""), rel_label)
        prev_title = ""
        for idx, bk in enumerate(ordered_books, start=1):
            pub = str(bk.get("publish_time") or "").strip()
            era = pub if pub else f"阶段 {idx}"
            if idx == 1:
                relation = "理论源头"
                stage = "基础视角"
            else:
                relation = rel_by_book.get(str(bk.get("id") or ""), "并行路线")
                stage = relation
            body_lines.append(f"### {idx}. {era}｜{stage}｜《{bk['title']}》")
            author = str(bk.get("author") or "").strip()
            if author:
                body_lines.append(f"- 作者：{author}")
            body_lines.append(f"- 关系：{relation}")
            if prev_title:
                body_lines.append(f"- 上游：《{prev_title}》")
            node_desc = (
                _first_sentence(str(bk.get("overview_markdown") or ""))
                or _first_sentence(str(bk.get("intro") or ""))
                or (
                    f"围绕「{bk['threads'][0]['title']}」展开核心分析。"
                    if (bk.get("threads") or [])
                    else f"从《{bk['title']}》的经验材料切入该议题。"
                )
            )
            body_lines.extend([node_desc, ""])
            prev_title = bk["title"]

    # 2. ## 核心主张
    existing_claims = existing_h2.get("核心主张")
    if existing_claims:
        body_lines.extend(["## 核心主张", "", existing_claims, ""])
    else:
        claim_blocks: list[tuple[str, str]] = []
        if preamble:
            claim_blocks.append(("主题综合要点", preamble))
        for heading, content in existing_h2_list:
            if heading in {
                "思想脉络", "理论脉络", "演进脉络", "发展脉络",
                "核心主张", "核心分歧", "分歧所在", "综合判断", "合起来看", "原文引证", "原文依据", "来源书目",
            }:
                continue
            if content:
                claim_blocks.append((heading, content))
        for bk in source_books:
            cids = cite_by_book.get(str(bk.get("id") or ""), [])
            cite_suffix = "".join(f"[{cid}]" for cid in cids)
            threads = bk.get("threads") or []
            if threads:
                th = threads[0]
                sub_title = f"《{bk['title']}》：{th['title']}"
                prose = str(th.get("prose_markdown") or "").strip() or _first_sentence(str(bk.get("overview_markdown") or ""))
                if prose:
                    claim_blocks.append((sub_title, f"{prose}{cite_suffix}"))
            else:
                overview = _first_sentence(str(bk.get("overview_markdown") or "") or str(bk.get("intro") or ""))
                if overview:
                    claim_blocks.append((f"《{bk['title']}》的核心视角", f"{overview}{cite_suffix}"))
                elif cite_suffix:
                    claim_blocks.append((f"《{bk['title']}》的关键记录", f"《{bk['title']}》围绕本主题提供了直接原文依据{cite_suffix}。"))
        if claim_blocks:
            body_lines.extend(["## 核心主张", ""])
            for sub_t, sub_body in claim_blocks:
                body_lines.extend([f"### {sub_t}", "", sub_body, ""])

    # 3. ## 核心分歧
    existing_clashes = existing_h2.get("核心分歧") or existing_h2.get("分歧所在")
    if existing_clashes:
        body_lines.extend(["## 核心分歧", "", existing_clashes, ""])
    else:
        clash_entries: list[tuple[str, str]] = []
        for idx, tension in enumerate(card.get("open_tensions") or [], start=1):
            t_text = str(tension or "").strip()
            if not t_text:
                continue
            clash_title = f"待检验分歧 {idx}" if len(card.get("open_tensions") or []) > 1 else "核心张力与适用边界"
            clash_entries.append((clash_title, t_text))
        for lnk in related_links:
            rationale = str(lnk.get("rationale") or "").strip()
            if not rationale:
                continue
            rel_label = RELATION_LABELS.get(str(lnk.get("relation_type") or ""), "跨书对照")
            s_t = lnk.get("source_book_title") or books_by_id.get(lnk.get("source_book_id", ""), {}).get("title", "")
            t_t = lnk.get("target_book_title") or books_by_id.get(lnk.get("target_book_id", ""), {}).get("title", "")
            c_title = f"《{s_t}》与《{t_t}》的{rel_label}" if (s_t and t_t) else rel_label
            if all(rationale != existing_body for _, existing_body in clash_entries):
                clash_entries.append((c_title, rationale))
        if clash_entries:
            body_lines.extend(["## 核心分歧", ""])
            for c_title, c_body in clash_entries:
                body_lines.extend([f"### {c_title}", "", c_body, ""])

    # 4. ## 综合判断（不重复粘贴 summary 原文，避免单一摘要在文档中出现多次）
    existing_synth = existing_h2.get("综合判断") or existing_h2.get("合起来看")
    if existing_synth:
        body_lines.extend(["## 综合判断", "", existing_synth, ""])
    else:
        synth_parts: list[str] = []
        for lnk in related_links[:2]:
            rat = str(lnk.get("rationale") or "").strip()
            if rat and rat not in synth_parts:
                synth_parts.append(rat)
        if not synth_parts and source_titles:
            joined_books = "、".join(f"《{t}》" for t in source_titles)
            synth_parts.append(f"将{joined_books}并置比较，有助于明确各自结论的适用前提与实践取舍边界。")
        if synth_parts:
            body_lines.extend(["## 综合判断", "", "\n\n".join(synth_parts), ""])

    # 5. ## 原文引证
    existing_cites = existing_h2.get("原文引证") or existing_h2.get("原文依据")
    if existing_cites:
        body_lines.extend(["## 原文引证", "", existing_cites, ""])
    elif citations:
        body_lines.extend(["## 原文引证", ""])
        for ci in citations:
            body_lines.append(f"- [{ci['cid']}] 《{ci['book_title']}》· {ci['chapter']}：“{ci['quote']}”")
        body_lines.append("")

    # 6. ## 来源书目
    if source_titles:
        body_lines.extend(["## 来源书目", ""])
        for s_title in source_titles:
            fname = safe_filename(s_title)
            if use_obsidian_callouts:
                body_lines.append(f"- [[../{fname}|《{s_title}》]]")
            else:
                body_lines.append(f"- [《{s_title}》](../{fname}.md)")
        body_lines.append("")

    block = topic_block("\n".join(body_lines).rstrip())
    return f"{header}\n{block}\n\n## 我的补充\n"


def build_obsidian_canvas_json(
    books: list[dict[str, Any]],
    topics: list[dict[str, Any]],
    cross_links: list[dict[str, Any]],
    *,
    folder_name: str = "阅读",
) -> dict[str, Any]:
    """
    严格按照 JSON Canvas 1.0 规范生成规整分层布局白板：
    - 顶行：全部书目主文档（文件节点，支持在 Obsidian 直接双击打开）
    - 底行：已人工晋升的常青专题（文件节点）；若尚未晋升专题，则呈现高置信跨书关系摘要
    """
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    clean_folder = str(folder_name or "").strip().strip("/\\")
    prefix = f"{clean_folder}/" if clean_folder else ""

    col_gap = 360
    book_node_ids: dict[str, str] = {}

    for idx, book in enumerate(books):
        nid = f"book_{book['id']}"
        book_node_ids[book["id"]] = nid
        nodes.append(
            {
                "id": nid,
                "type": "file",
                "file": f"{prefix}{safe_filename(book['title'])}.md",
                "x": idx * col_gap,
                "y": 0,
                "width": 300,
                "height": 180,
                "color": "4",
            }
        )

    if topics:
        offset_x = max(0, (len(books) - len(topics)) * col_gap // 2)
        for idx, topic in enumerate(topics):
            tid = f"topic_{topic['id']}"
            nodes.append(
                {
                    "id": tid,
                    "type": "file",
                    "file": f"{prefix}主题阅读/{safe_filename(topic['title'])}.md",
                    "x": offset_x + idx * col_gap,
                    "y": 320,
                    "width": 310,
                    "height": 190,
                    "color": "2",
                }
            )
            for bid in topic.get("source_book_ids") or []:
                if bid in book_node_ids:
                    edges.append(
                        {
                            "id": f"edge_{bid}_{topic['id']}",
                            "fromNode": book_node_ids[bid],
                            "fromSide": "bottom",
                            "toNode": tid,
                            "toSide": "top",
                            "label": "支撑专题",
                        }
                    )
    else:
        for idx, link in enumerate(cross_links[:12]):
            s_node = book_node_ids.get(link["source_book_id"])
            t_node = book_node_ids.get(link["target_book_id"])
            if s_node and t_node:
                edges.append(
                    {
                        "id": f"xlink_{idx}_{link['id']}",
                        "fromNode": s_node,
                        "fromSide": "bottom",
                        "toNode": t_node,
                        "toSide": "bottom",
                        "label": RELATION_LABELS.get(link.get("relation_type", ""), "跨书共振"),
                    }
                )

    return {"nodes": nodes, "edges": edges}


def preview_obsidian_export(
    book: dict[str, Any],
    *,
    vault_path: str,
    folder_name: str = "阅读",
    topics: list[dict[str, Any]] | None = None,
    all_books: list[dict[str, Any]] | None = None,
    cross_links: list[dict[str, Any]] | None = None,
    include_canvas: bool = True,
    use_obsidian_callouts: bool = True,
    notes_dir: Path | None = None,
) -> ExportPreview:
    related_topics = [
        t for t in (topics or []) if book["id"] in (t.get("source_book_ids") or [])
    ]
    header = _build_obsidian_header(book, use_obsidian_callouts=use_obsidian_callouts)
    synthesis = render_synthesis_body_markdown(
        book,
        related_topics=related_topics,
        use_obsidian_callouts=use_obsidian_callouts,
    )
    evidence = render_evidence_index_markdown(book, use_obsidian_callouts=use_obsidian_callouts)
    full_md = merge_managed_markdown(None, header_markdown=header, synthesis_markdown=synthesis, evidence_markdown=evidence)

    warnings: list[str] = []
    if notes_dir is not None:
        resolved = resolve_notes_dir(vault_override=notes_dir, folder_override="")
        rel_folder = resolved.relative_folder
        warnings.extend(resolved.warnings)
    elif (vault_path or "").strip():
        resolved = resolve_notes_dir(vault_override=vault_path, folder_override=folder_name)
        rel_folder = resolved.relative_folder
        warnings.extend(resolved.warnings)
    else:
        rel_folder = str(folder_name or "").strip().strip("/\\")
        warnings.append("尚未配置阅读笔记目录，导出将默认写入本地 exports/obsidian 目录。")

    rel_prefix = f"{rel_folder}/" if rel_folder else ""
    rel_book_path = f"{rel_prefix}{safe_filename(book['title'])}.md"
    files: list[dict[str, Any]] = [
        {"path": rel_book_path, "kind": "markdown", "content": full_md},
    ]

    books_by_id = {b["id"]: b for b in (all_books or [book])}
    for topic in related_topics:
        files.append(
            {
                "path": f"{rel_prefix}主题阅读/{safe_filename(topic['title'])}.md",
                "kind": "markdown",
                "content": render_topic_card_markdown(
                    topic,
                    books_by_id,
                    cross_links=cross_links,
                    use_obsidian_callouts=use_obsidian_callouts,
                ),
            }
        )

    if include_canvas:
        canvas_obj = build_obsidian_canvas_json(
            all_books or [book],
            topics or [],
            cross_links or [],
            folder_name=rel_folder,
        )
        files.append(
            {
                "path": f"{rel_prefix}阅读思想星图.canvas",
                "kind": "canvas",
                "content": json.dumps(canvas_obj, ensure_ascii=False, indent=2) + "\n",
            }
        )

    return ExportPreview(
        target="obsidian",
        title=f"Obsidian 导出预览：《{book['title']}》",
        summary=f"单书主文档 1 份，关联成熟专题 {len(related_topics)} 份" + ("，附原生 .canvas 关系白板 1 份" if include_canvas else ""),
        files=files,
        warnings=warnings,
    )


def execute_obsidian_export(
    book: dict[str, Any],
    *,
    target_root: Path | None = None,
    folder_name: str = "阅读",
    notes_dir: Path | None = None,
    canvas_folder: str | None = None,
    topics: list[dict[str, Any]] | None = None,
    all_books: list[dict[str, Any]] | None = None,
    cross_links: list[dict[str, Any]] | None = None,
    include_canvas: bool = True,
    use_obsidian_callouts: bool = True,
) -> ExportResult:
    related_topics = [
        t for t in (topics or []) if book["id"] in (t.get("source_book_ids") or [])
    ]
    header = _build_obsidian_header(book, use_obsidian_callouts=use_obsidian_callouts)
    synthesis = render_synthesis_body_markdown(
        book,
        related_topics=related_topics,
        use_obsidian_callouts=use_obsidian_callouts,
    )
    evidence = render_evidence_index_markdown(book, use_obsidian_callouts=use_obsidian_callouts)

    if notes_dir is not None:
        resolution = resolve_notes_dir(vault_override=notes_dir, folder_override="")
    elif target_root is not None:
        resolution = resolve_notes_dir(vault_override=target_root, folder_override=folder_name)
    else:
        raise ValueError("必须提供 notes_dir 或 target_root。")

    final_dir = resolution.notes_dir
    assert final_dir is not None
    eff_canvas_folder = resolution.relative_folder if canvas_folder is None else canvas_folder

    book_file = final_dir / f"{safe_filename(book['title'])}.md"
    warnings: list[str] = list(resolution.warnings)
    written: list[str] = []
    protected: list[str] = []

    def write_note(path: Path, generated: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        staging = None
        try:
            original = path.read_bytes() if path.exists() else b""
            merged, backup = merge_note(original.decode("utf-8"), generated) if original else (generated, False)
            if backup:
                copy = path.with_suffix(".md.bak")
                suffix = 1
                while copy.exists():
                    copy = path.with_suffix(f".md.{suffix}.bak")
                    suffix += 1
                with copy.open("xb") as stream:
                    stream.write(original)
                warnings.append(f"《{path.stem}》缺少自动更新标记，原件已备份至 {copy.name}，手写正文已保留。")
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                staging = Path(stream.name)
                stream.write(merged.encode("utf-8"))
            if (path.read_bytes() if path.exists() else b"") != original:
                raise ValueError("笔记在导出期间发生更改")
            staging.replace(path)
        except (ValueError, OSError):
            protected.append(str(path))
            warnings.append(f"无法安全更新《{path.stem}》，已保留原件。请检查文件权限、笔记属性和自动更新标记。")
        else:
            written.append(str(path))
        finally:
            if staging is not None:
                staging.unlink(missing_ok=True)

    write_note(book_file, merge_managed_markdown(
        None, header_markdown=header, synthesis_markdown=synthesis, evidence_markdown=evidence,
    ))
    books_by_id = {b["id"]: b for b in (all_books or [book])}
    for topic in related_topics:
        topic_file = final_dir / "主题阅读" / f"{safe_filename(topic['title'])}.md"
        write_note(topic_file, render_topic_card_markdown(
            topic,
            books_by_id,
            cross_links=cross_links,
            use_obsidian_callouts=use_obsidian_callouts,
        ))

    if include_canvas:
        canvas_file = final_dir / "阅读思想星图.canvas"
        canvas_file.parent.mkdir(parents=True, exist_ok=True)
        canvas_obj = build_obsidian_canvas_json(
            all_books or [book],
            topics or [],
            cross_links or [],
            folder_name=eff_canvas_folder,
        )
        canvas_file.write_text(json.dumps(canvas_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(str(canvas_file))

    return ExportResult(
        ok=not protected,
        target="obsidian",
        message=f"已更新 {len(written)} 个文件。" + (f"另有 {len(protected)} 个文件保留原件，未更新。" if protected else ""),
        written_paths=written,
        warnings=warnings,
        details={
            "protected_paths": protected,
            "notes_dir": str(final_dir),
            "resolution_source": resolution.source,
            "legacy_dirs": resolution.legacy_dirs,
        },
    )
