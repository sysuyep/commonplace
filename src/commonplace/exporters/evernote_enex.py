"""印象笔记（Evernote）官方标准 .enex 归档包导出器。"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

from ..models import ExportPreview, ExportResult
from .base import CONTEXT_LEVEL_LABELS, extract_research_markdown, safe_filename


def _enex_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _build_enml_body(book: dict[str, Any]) -> str:
    evidence_by_id = {e["id"]: e for e in (book.get("evidence") or [])}
    ctx_level = str(book.get("context_level") or "L1")
    author = str(book.get("author") or "").strip()
    meta_text = (
        f"作者：{escape(author)} ｜ 语境：{escape(CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level))}"
        if author
        else f"语境：{escape(CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level))}"
    )
    parts: list[str] = [
        f"<h1>{escape(book['title'])}</h1>",
        f'<p style="color:#6b635b;font-size:13px;">{meta_text}</p>',
    ]

    if book.get("overview_markdown"):
        parts.append("<h2>全书回顾</h2>")
        for para in [p.strip() for p in str(book["overview_markdown"]).split("\n\n") if p.strip()]:
            parts.append(f"<p>{escape(para)}</p>")

    threads = book.get("threads") or []
    if threads:
        parts.append("<h2>重点内容与思考</h2>")
        for thread in threads:
            parts.append(f"<h3>{int(thread.get('order_no') or 1):02d}. {escape(str(thread['title']))}</h3>")
            for ev_id in thread.get("evidence_ids") or []:
                ev = evidence_by_id.get(ev_id)
                if ev and ev.get("quote_text"):
                    ch = escape(str(ev.get("chapter_title") or "原文"))
                    quote = escape(str(ev["quote_text"]))
                    parts.append(
                        "<div style=\"background:#f7f4ee;border:1px solid #e2dbd0;padding:10px 14px;margin:8px 0;\">"
                        f"<div style=\"font-size:12px;color:#787067;margin-bottom:4px;\">原文｜{ch}</div>"
                        f"<div>{quote}</div>"
                        "</div>"
                    )
            if thread.get("prose_markdown"):
                for para in [p.strip() for p in str(thread["prose_markdown"]).split("\n\n") if p.strip()]:
                    parts.append(f"<p>{escape(para)}</p>")

    research_md = extract_research_markdown(book)
    if research_md:
        parts.append("<h2>延展研究</h2>")
        for para in [p.strip() for p in research_md.split("\n\n") if p.strip()]:
            parts.append(f"<p>{escape(para)}</p>")

    if book.get("conclusion_markdown"):
        parts.append("<h2>当前综合</h2>")
        for para in [p.strip() for p in str(book["conclusion_markdown"]).split("\n\n") if p.strip()]:
            parts.append(f"<p>{escape(para)}</p>")

    personal_ev = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
    if personal_ev:
        parts.append(f"<h2>原文索引（共 {len(personal_ev)} 条）</h2>")
        parts.append("<ul>")
        for ev in personal_ev:
            ch = escape(str(ev.get("chapter_title") or "未分章节"))
            q = escape(str(ev.get("quote_text") or ""))
            t = escape(str(ev.get("thought_text") or ""))
            item_html = f"<strong>[{ch}]</strong> {q}"
            if t:
                item_html += f"<br/><em>我的想法：{t}</em>"
            parts.append(f"<li>{item_html}</li>")
        parts.append("</ul>")

    inner = "\n".join(parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">\n'
        f"<en-note>\n{inner}\n</en-note>"
    )


def build_enex_xml(book: dict[str, Any]) -> str:
    now = _enex_timestamp()
    enml = _build_enml_body(book).replace("]]>", "]]]]><![CDATA[>")
    tags = ["阅读笔记", book.get("source_platform") or "reading"]
    tag_xml = "\n".join(f"    <tag>{escape(str(tag))}</tag>" for tag in tags)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export3.dtd">\n'
        f'<en-export export-date="{now}" application="ReadingSynthesis" version="2.0">\n'
        "  <note>\n"
        f"    <title>{escape(book['title'])} - 深度阅读笔记</title>\n"
        f"    <content><![CDATA[{enml}]]></content>\n"
        f"    <created>{now}</created>\n"
        f"    <updated>{now}</updated>\n"
        f"{tag_xml}\n"
        "    <note-attributes>\n"
        f"      <author>{escape(book.get('author') or 'Commonplace')}</author>\n"
        "      <source>commonplace</source>\n"
        "    </note-attributes>\n"
        "  </note>\n"
        "</en-export>\n"
    )


def preview_enex_export(book: dict[str, Any]) -> ExportPreview:
    xml_text = build_enex_xml(book)
    return ExportPreview(
        target="evernote_enex",
        title=f"印象笔记 .enex 归档预览：《{book['title']}》",
        summary="生成符合印象笔记官方 ENML 标准的导入包，双击即可导入",
        files=[{"path": f"{safe_filename(book['title'])}.enex", "kind": "xml", "content": xml_text}],
    )


def execute_enex_export(book: dict[str, Any], *, output_dir: Path) -> ExportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"{safe_filename(book['title'])}.enex"
    out_file.write_text(build_enex_xml(book), encoding="utf-8")
    return ExportResult(
        ok=True,
        target="evernote_enex",
        message="已生成印象笔记 .enex 归档文件，双击即可导入印象笔记。",
        written_paths=[str(out_file)],
    )
