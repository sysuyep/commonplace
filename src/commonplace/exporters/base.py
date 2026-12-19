"""导出层公共工具：安全文件名、标准化单书 Markdown 组装与自动化区块合并。"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

SYNTHESIS_START = "<!-- commonplace:start -->"
SYNTHESIS_END = "<!-- commonplace:end -->"
LEGACY_SYNTHESIS_START = "<!-- reading-synthesis:start -->"
LEGACY_SYNTHESIS_END = "<!-- reading-synthesis:end -->"
EVIDENCE_START = "<!-- evidence-index:start -->"
EVIDENCE_END = "<!-- evidence-index:end -->"
LEGACY_EVIDENCE_START = "<!-- weread-evidence:start -->"
LEGACY_EVIDENCE_END = "<!-- weread-evidence:end -->"

CONTEXT_LEVEL_LABELS = {
    "L1": "L1 公开信息与目录语境",
    "L2": "L2 关键句局部补段语境",
    "L3": "L3 自有/公版全文对齐语境",
    "L4": "L4 纸质书拍照与语音语境",
}


def safe_filename(name: str, fallback: str = "未命名笔记") -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', " ", (name or "").strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return cleaned[:96] or fallback


def quote_markdown_block(text: str, prefix: str = "> ") -> list[str]:
    lines = str(text or "").splitlines() or [""]
    return [f"{prefix}{line}" if line else prefix.rstrip() for line in lines]


def render_evidence_index_markdown(
    book: dict[str, Any],
    *,
    use_obsidian_callouts: bool = True,
) -> str:
    """按章节完整输出全部个人划线与想法（隐藏机器 ID、位置、颜色等噪声字段，永不静默截断）。"""
    evidence = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chapter_order: list[str] = []

    for ch in book.get("chapters") or []:
        title = str(ch.get("title") or "").strip()
        if title and title not in chapter_order:
            chapter_order.append(title)
    for item in evidence:
        ch = str(item.get("chapter_title") or "未分章节").strip()
        if ch not in chapter_order:
            chapter_order.append(ch)
        grouped[ch].append(item)

    if use_obsidian_callouts:
        lines = [
            "## 原文索引",
            "",
            "> [!info] 说明",
            "> 按章节保存逐字原文与个人想法，机器同步编号与原始样式字段保存在本地数据库中，不在阅读视图中展示。",
            "",
        ]
        for ch in chapter_order:
            items = grouped.get(ch, [])
            if not items:
                continue
            lines.extend([f"> [!note]- {ch}（{len(items)} 条）", ">"])
            for idx, item in enumerate(items):
                if item.get("quote_text"):
                    lines.extend(quote_markdown_block(item["quote_text"], "> > "))
                if item.get("thought_text"):
                    lines.extend([">", "> **我的想法：**"])
                    lines.extend(quote_markdown_block(item["thought_text"], "> "))
                if idx < len(items) - 1:
                    lines.extend([">", "> ---", ">"])
            lines.append("")
        return "\n".join(lines).rstrip()

    lines = [
        "## 原文索引",
        "",
        "按章节保存逐字原文与个人想法，机器同步编号与原始样式字段保存在本地数据库中。",
        "",
    ]
    for ch in chapter_order:
        items = grouped.get(ch, [])
        if not items:
            continue
        lines.extend([f"### {ch}（{len(items)} 条）", ""])
        for idx, item in enumerate(items):
            if item.get("quote_text"):
                lines.extend(quote_markdown_block(item["quote_text"], "> "))
                lines.append("")
            if item.get("thought_text"):
                lines.append(f"**我的想法：** {str(item['thought_text']).strip()}")
                lines.append("")
            if idx < len(items) - 1:
                lines.extend(["---", ""])
    return "\n".join(lines).rstrip()


def render_synthesis_body_markdown(
    book: dict[str, Any],
    *,
    related_topics: list[dict[str, Any]] | None = None,
    use_obsidian_callouts: bool = True,
) -> str:
    """渲染单书主文档的受控综合区域（严格保持原文与论述分离，兼容通用 Markdown 与 Obsidian）。"""
    lines: list[str] = []
    evidence_by_id = {e["id"]: e for e in (book.get("evidence") or [])}
    ctx_level = str(book.get("context_level") or "L1")

    lines.extend(["## 全书回顾", ""])
    if book.get("overview_markdown"):
        lines.append(str(book["overview_markdown"]).strip())
    else:
        lines.append(
            f"当前已收录《{book['title']}》的 {book.get('evidence_count', len(book.get('evidence') or []))} 条个人阅读记录，"
            f"语境级别为 {CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level)}。"
            "完成议程深谈后，此处将自动更新为连续的全书整体回顾。"
        )
    lines.append("")

    threads = book.get("threads") or []
    if threads:
        lines.extend(["## 划线地图", "", "| 编号 | 思考主线 | 仍需保持的边界 |", "|---|---|---|"])
        for t in threads:
            tension = str(t.get("open_tension") or "持续观察").replace("|", "｜").replace("\n", " ")
            title = str(t.get("title") or "").replace("|", "｜")
            lines.append(f"| {t.get('order_no', 1):02d} | {title} | {tension} |")
        lines.extend(["", "## 重点内容与思考", ""])

        for t in threads:
            order_no = int(t.get("order_no") or 1)
            lines.extend([f"### {order_no:02d}. {t['title']}", ""])
            for ev_id in t.get("evidence_ids") or []:
                ev = evidence_by_id.get(ev_id)
                if not ev or not ev.get("quote_text"):
                    continue
                ch_label = ev.get("chapter_title") or "原书摘录"
                if use_obsidian_callouts:
                    lines.append(f"> [!quote] 原文｜{ch_label}")
                    lines.extend(quote_markdown_block(ev["quote_text"], "> "))
                else:
                    lines.append(f"> **原文｜{ch_label}**")
                    lines.extend(quote_markdown_block(ev["quote_text"], "> "))
                lines.append("")
            if t.get("prose_markdown"):
                lines.append(str(t["prose_markdown"]).strip())
                lines.append("")
            if t.get("open_tension"):
                if use_obsidian_callouts:
                    lines.extend(["> [!question] 仍需解决", f"> {t['open_tension']}", ""])
                else:
                    lines.extend([f"**仍需解决**：{t['open_tension']}", ""])

    research_md = str(
        book.get("research_markdown")
        or (book.get("metadata") or {}).get("research_markdown")
        or ""
    ).strip()
    if research_md:
        lines.extend(["## 延展研究", "", research_md, ""])

    if book.get("conclusion_markdown"):
        lines.extend(["## 当前综合", "", str(book["conclusion_markdown"]).strip(), ""])

    if related_topics:
        lines.extend(["## 已形成的主题阅读", ""])
        for topic in related_topics:
            fname = safe_filename(topic["title"])
            summary = topic.get("summary") or ""
            if use_obsidian_callouts:
                lines.append(f"- [[主题阅读/{fname}|{topic['title']}]]：{summary}")
            else:
                lines.append(f"- [{topic['title']}](./主题阅读/{fname}.md)：{summary}")
        lines.append("")

    return "\n".join(lines).rstrip()


def merge_managed_markdown(
    existing_content: str | None,
    *,
    header_markdown: str,
    synthesis_markdown: str,
    evidence_markdown: str,
) -> str:
    """
    安全合并自动化区域，永不覆盖标记区外用户手写内容（尤其是 `## 我的补充`）。
    兼容 1.0 的 `<!-- weread-evidence:start/end -->` 标记。
    """
    syn_block = f"{SYNTHESIS_START}\n\n{synthesis_markdown.strip()}\n\n{SYNTHESIS_END}"
    ev_block = f"{EVIDENCE_START}\n\n{evidence_markdown.strip()}\n\n{EVIDENCE_END}"

    if not existing_content:
        return (
            f"{header_markdown.rstrip()}\n\n"
            f"{syn_block}\n\n"
            f"{ev_block}\n\n"
            "## 我的补充\n\n"
            "<!-- 此区域归你自由手写，任何自动同步都不会覆盖 -->\n"
        )

    updated = existing_content
    syn_pattern = re.compile(
        f"(?:{re.escape(SYNTHESIS_START)}|{re.escape(LEGACY_SYNTHESIS_START)})"
        r".*?"
        f"(?:{re.escape(SYNTHESIS_END)}|{re.escape(LEGACY_SYNTHESIS_END)})",
        re.DOTALL,
    )
    if syn_pattern.search(updated):
        updated = syn_pattern.sub(lambda _: syn_block, updated, count=1)
    else:
        updated = f"{syn_block}\n\n{updated}"

    ev_pattern = re.compile(
        f"(?:{re.escape(EVIDENCE_START)}|{re.escape(LEGACY_EVIDENCE_START)})"
        r".*?"
        f"(?:{re.escape(EVIDENCE_END)}|{re.escape(LEGACY_EVIDENCE_END)})",
        re.DOTALL,
    )
    if ev_pattern.search(updated):
        updated = ev_pattern.sub(lambda _: ev_block, updated, count=1)
    else:
        manual_idx = updated.find("## 我的补充")
        if manual_idx != -1:
            updated = updated[:manual_idx].rstrip() + f"\n\n{ev_block}\n\n" + updated[manual_idx:]
        else:
            updated = updated.rstrip() + f"\n\n{ev_block}\n\n## 我的补充\n\n"

    return updated.rstrip() + "\n"
