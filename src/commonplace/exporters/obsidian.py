"""Obsidian 导出器：单书主文档增量安全写入 + 成熟跨书专题 + 原生 JSON Canvas 白板。"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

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


def render_topic_card_markdown(
    card: dict[str, Any],
    books_by_id: dict[str, dict[str, Any]],
    *,
    use_obsidian_callouts: bool = True,
) -> str:
    source_titles = [
        books_by_id[bid]["title"]
        for bid in (card.get("source_book_ids") or [])
        if bid in books_by_id
    ]
    lines = [
        "---",
        "type: 跨书专题卡片",
        "sources:",
        *[f"  - {_yaml_text(t)}" for t in source_titles],
        "---",
        "",
    ]
    header = "\n".join(lines)
    lines = [
        f"# {card['title']}",
        "",
    ]
    if card.get("summary"):
        lines.extend([card["summary"].strip(), ""])
    if card.get("body_markdown"):
        lines.extend([card["body_markdown"].strip(), ""])
    if card.get("open_tensions"):
        lines.extend(["## 仍需保持的张力", ""])
        for tension in card["open_tensions"]:
            lines.append(f"- {tension}")
        lines.append("")
    if source_titles:
        lines.extend(["## 来源书目", ""])
        for title in source_titles:
            fname = safe_filename(title)
            if use_obsidian_callouts:
                lines.append(f"- [[../{fname}|《{title}》]]")
            else:
                lines.append(f"- [《{title}》](../{fname}.md)")
        lines.append("")
    block = topic_block("\n".join(lines).rstrip())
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

    col_gap = 360
    book_node_ids: dict[str, str] = {}

    for idx, book in enumerate(books):
        nid = f"book_{book['id']}"
        book_node_ids[book["id"]] = nid
        nodes.append(
            {
                "id": nid,
                "type": "file",
                "file": f"{folder_name}/{safe_filename(book['title'])}.md",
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
                    "file": f"{folder_name}/主题阅读/{safe_filename(topic['title'])}.md",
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

    rel_book_path = f"{folder_name}/{safe_filename(book['title'])}.md"
    files: list[dict[str, Any]] = [
        {"path": rel_book_path, "kind": "markdown", "content": full_md},
    ]

    books_by_id = {b["id"]: b for b in (all_books or [book])}
    for topic in related_topics:
        files.append(
            {
                "path": f"{folder_name}/主题阅读/{safe_filename(topic['title'])}.md",
                "kind": "markdown",
                "content": render_topic_card_markdown(
                    topic,
                    books_by_id,
                    use_obsidian_callouts=use_obsidian_callouts,
                ),
            }
        )

    if include_canvas:
        canvas_obj = build_obsidian_canvas_json(
            all_books or [book],
            topics or [],
            cross_links or [],
            folder_name=folder_name,
        )
        files.append(
            {
                "path": f"{folder_name}/阅读思想星图.canvas",
                "kind": "canvas",
                "content": json.dumps(canvas_obj, ensure_ascii=False, indent=2) + "\n",
            }
        )

    warnings: list[str] = []
    if not (vault_path or "").strip():
        warnings.append("尚未配置 Obsidian Vault 路径，导出将默认写入本地 exports/obsidian 目录。")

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
    target_root: Path,
    folder_name: str = "阅读",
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

    root = target_root.expanduser().resolve()
    book_file = root / folder_name / f"{safe_filename(book['title'])}.md"
    warnings: list[str] = []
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
        topic_file = root / folder_name / "主题阅读" / f"{safe_filename(topic['title'])}.md"
        write_note(topic_file, render_topic_card_markdown(
            topic, books_by_id, use_obsidian_callouts=use_obsidian_callouts,
        ))

    if include_canvas:
        canvas_file = root / folder_name / "阅读思想星图.canvas"
        canvas_obj = build_obsidian_canvas_json(
            all_books or [book],
            topics or [],
            cross_links or [],
            folder_name=folder_name,
        )
        canvas_file.write_text(json.dumps(canvas_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(str(canvas_file))

    return ExportResult(
        ok=not protected,
        target="obsidian",
        message=f"已更新 {len(written)} 个文件。" + (f"另有 {len(protected)} 个文件保留原件，未更新。" if protected else ""),
        written_paths=written,
        warnings=warnings,
        details={"protected_paths": protected},
    )
