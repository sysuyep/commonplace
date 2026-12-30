"""Word (.docx) 规范文档导出器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..models import ExportPreview, ExportResult
from .base import CONTEXT_LEVEL_LABELS, extract_research_markdown, safe_filename


def _style_document(doc: Any, *, pt_cls: Any, rgb_cls: Any) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Songti SC"
    normal.font.size = pt_cls(10.5)
    normal.font.color.rgb = rgb_cls(0x1E, 0x1C, 0x1A)


def export_book_to_docx(book: dict[str, Any], *, output_dir: Path) -> ExportResult:
    try:
        from docx import Document  # type: ignore
        from docx.shared import Pt, RGBColor  # type: ignore
    except ModuleNotFoundError:
        return ExportResult(
            ok=False,
            target="docx",
            message="导出 Word 文档需要安装 python-docx（请运行 pip install .）。",
        )

    doc = Document()
    _style_document(doc, pt_cls=Pt, rgb_cls=RGBColor)
    evidence_by_id = {e["id"]: e for e in (book.get("evidence") or [])}
    ctx_level = str(book.get("context_level") or "L1")

    doc.add_heading(book["title"], level=0)
    meta = doc.add_paragraph()
    author = str(book.get("author") or "").strip()
    meta_parts = []
    if author:
        meta_parts.append(f"作者：{author}")
    meta_parts.append(f"语境级别：{CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level)}")
    meta_parts.append(f"收录记录：{book.get('evidence_count', len(book.get('evidence') or []))} 条")
    run = meta.add_run("　｜　".join(meta_parts))
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(0x6B, 0x63, 0x5B)

    if book.get("overview_markdown"):
        doc.add_heading("全书回顾", level=1)
        for para in [p.strip() for p in str(book["overview_markdown"]).split("\n\n") if p.strip()]:
            doc.add_paragraph(para)

    threads = book.get("threads") or []
    if threads:
        doc.add_heading("重点内容与思考", level=1)
        for thread in threads:
            doc.add_heading(f"{int(thread.get('order_no') or 1):02d}. {thread['title']}", level=2)
            for ev_id in thread.get("evidence_ids") or []:
                ev = evidence_by_id.get(ev_id)
                if ev and ev.get("quote_text"):
                    q_para = doc.add_paragraph()
                    q_para.paragraph_format.left_indent = Pt(14)
                    label_run = q_para.add_run(f"原文｜{ev.get('chapter_title') or '摘录'}\n")
                    label_run.bold = True
                    label_run.font.size = Pt(9.0)
                    label_run.font.color.rgb = RGBColor(0x7A, 0x6F, 0x64)
                    body_run = q_para.add_run(ev["quote_text"])
                    body_run.italic = True
            if thread.get("prose_markdown"):
                for para in [p.strip() for p in str(thread["prose_markdown"]).split("\n\n") if p.strip()]:
                    doc.add_paragraph(para)
            if thread.get("open_tension"):
                t_para = doc.add_paragraph()
                t_run = t_para.add_run(f"仍需保持的边界：{thread['open_tension']}")
                t_run.font.color.rgb = RGBColor(0x8C, 0x4A, 0x32)

    research_md = extract_research_markdown(book)
    if research_md:
        doc.add_heading("延展研究", level=1)
        for para in [p.strip() for p in research_md.split("\n\n") if p.strip()]:
            doc.add_paragraph(para)

    if book.get("conclusion_markdown"):
        doc.add_heading("当前综合", level=1)
        for para in [p.strip() for p in str(book["conclusion_markdown"]).split("\n\n") if p.strip()]:
            doc.add_paragraph(para)

    personal_ev = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
    if personal_ev:
        doc.add_heading("原文索引", level=1)
        for ev in personal_ev:
            p = doc.add_paragraph(style="List Bullet")
            ch_run = p.add_run(f"【{ev.get('chapter_title') or '未分章节'}】")
            ch_run.bold = True
            p.add_run(ev.get("quote_text") or "")
            if ev.get("thought_text"):
                p.add_run(f"\n我的想法：{ev['thought_text']}")

    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"{safe_filename(book['title'])}-深度阅读笔记.docx"
    doc.save(str(out_file))
    return ExportResult(
        ok=True,
        target="docx",
        message="已生成规范排版的 Word (.docx) 读书笔记文档。",
        written_paths=[str(out_file)],
    )


def preview_docx_export(book: dict[str, Any]) -> ExportPreview:
    has_research = bool(extract_research_markdown(book))
    research_label = "、延展研究" if has_research else ""
    return ExportPreview(
        target="docx",
        title=f"Word 文档导出预览：《{book['title']}》",
        summary=f"包含全书回顾、{len(book.get('threads') or [])} 条思考主线{research_label}与原文索引，采用宋体衬线正文排版",
        files=[
            {
                "path": f"{safe_filename(book['title'])}-深度阅读笔记.docx",
                "kind": "docx",
                "content": "二进制 Word (.docx) 文件将在执行导出时生成并写入本地目录。",
            }
        ],
    )
