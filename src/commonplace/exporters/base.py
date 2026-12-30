"""导出层公共工具：安全文件名、标准化单书 Markdown 组装与自动化区块合并。"""

from __future__ import annotations

import hashlib
import json
import re
import socket
from collections import defaultdict
from pathlib import Path
from typing import Any
from urllib.error import URLError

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


def extract_research_markdown(book: dict[str, Any]) -> str:
    """统一读取书籍的延展研究正文，无内容时返回空串。"""
    return str(
        book.get("research_markdown")
        or (book.get("metadata") or {}).get("research_markdown")
        or ""
    ).strip()


def is_timeout_or_ambiguous_error(exc: BaseException) -> bool:
    """判断异常是否属于超时或送达结果未知的传输异常，避免静默重发造成重复写入。"""
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    if isinstance(exc, URLError) and isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout)):
        return True
    cls_name = type(exc).__name__.lower()
    if "timeout" in cls_name or "readerror" in cls_name or "remoteprotocolerror" in cls_name:
        return True
    msg = str(exc).lower()
    return any(tok in msg for tok in ("timed out", "timeout", "超时", "connection reset", "eof occurred"))


def _checkpoint_file_path(checkpoint_dir: Path, scope_key: str) -> Path:
    digest = hashlib.sha256(scope_key.encode("utf-8")).hexdigest()[:24]
    return checkpoint_dir / f"ckpt-{digest}.json"


def load_export_checkpoint(
    scope_key: str,
    *,
    repo: Any = None,
    checkpoint_dir: Path | None = None,
) -> dict[str, Any] | None:
    if repo is not None and hasattr(repo, "get_export_checkpoint"):
        return repo.get_export_checkpoint(scope_key)
    if checkpoint_dir is not None:
        fp = _checkpoint_file_path(checkpoint_dir, scope_key)
        if fp.is_file():
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else None
            except (OSError, ValueError):
                return None
    return None


def save_export_checkpoint(
    scope_key: str,
    *,
    target: str,
    book_id: str,
    checkpoint: dict[str, Any] | None,
    repo: Any = None,
    checkpoint_dir: Path | None = None,
) -> None:
    if repo is not None and hasattr(repo, "save_export_checkpoint"):
        repo.save_export_checkpoint(scope_key, target=target, book_id=book_id, checkpoint=checkpoint)
        return
    if checkpoint_dir is not None:
        fp = _checkpoint_file_path(checkpoint_dir, scope_key)
        if checkpoint is None:
            fp.unlink(missing_ok=True)
            return
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        tmp = fp.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(fp)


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


TOPIC_START = "<!-- commonplace-topic:start -->"
TOPIC_END = "<!-- commonplace-topic:end -->"
_MARKERS = {
    SYNTHESIS_START: SYNTHESIS_END, LEGACY_SYNTHESIS_START: LEGACY_SYNTHESIS_END,
    EVIDENCE_START: EVIDENCE_END, LEGACY_EVIDENCE_START: LEGACY_EVIDENCE_END,
    TOPIC_START: TOPIC_END,
}
_CURRENT = {LEGACY_SYNTHESIS_START: SYNTHESIS_START, LEGACY_EVIDENCE_START: EVIDENCE_START}


def topic_block(content: str) -> str:
    """记录自动生成内容的校验值，以便识别区内手写修改。"""
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return f"{TOPIC_START}\n<!-- generated:{digest} -->\n\n{content}\n\n{TOPIC_END}"


def _frontmatter(text: str) -> tuple[str, str]:
    opening = re.match(r"\A---[ \t]*\r?\n", text)
    if not opening:
        return "", text
    closing = re.compile(r"^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)", re.M).search(text, opening.end())
    if not closing:
        raise ValueError("笔记开头的属性区没有结束标记")
    return text[opening.end():closing.start()], text[closing.end():]


def _merge_properties(old: str, new: str) -> str:
    """仅替换顶层受管字段，原样保留自定义字段、嵌套值和注释。"""
    if not old:
        return new
    # 环境提供 YAML 解析器时复核完整语法，不将属性重新序列化，以免丢失注释。
    try:
        import yaml
    except ImportError:
        for line in old.splitlines():
            value = line.partition(":")[2].strip()
            for opening, closing in (("[", "]"), ("{", "}"), ('"', '"'), ("'", "'")):
                if value.startswith(opening) and not value.endswith(closing):
                    raise ValueError("笔记属性值不完整")
    else:
        try:
            yaml.compose(old, Loader=yaml.SafeLoader)
        except yaml.YAMLError as exc:
            raise ValueError("笔记属性格式有误") from exc
    key_pattern = re.compile(r"""^(?:"([^"]+)"|'([^']+)'|([^\s:#][^:]*?))[ \t]*:(?=\s|$)""")

    def fields(raw: str) -> dict[str, tuple[int, int]]:
        result = {}
        lines = raw.splitlines(keepends=True)
        i = 0
        while i < len(lines):
            line = lines[i]
            if not line.strip() or line.lstrip().startswith("#"):
                i += 1
                continue
            match = key_pattern.match(line)
            if not match:
                raise ValueError("笔记属性结构无法确认")
            key = next(v for v in match.groups() if v is not None)
            if key in result:
                raise ValueError("笔记属性中有重复字段")
            start = i
            i += 1
            while i < len(lines) and lines[i].startswith((" ", "- ")):
                i += 1
            result[key] = (start, i)
        return result

    old_fields, new_fields = fields(old), fields(new)
    lines, fresh = old.splitlines(keepends=True), new.splitlines(keepends=True)
    for key, (start, end) in new_fields.items():
        value = "".join(fresh[start:end])
        if key not in old_fields:
            lines.append(value)
            continue
        if key in ("标签", "主题"):
            continue  # 这些列表常由读者自行补充
        a, b = old_fields[key]
        if b > a + 1 and not (key in ("books", "sources") and all(
            line.lstrip().startswith("- ") for line in lines[a + 1:b]
        )):
            raise ValueError("受管字段包含多行手写内容")
        comment = re.fullmatch(
            r"""[^:]+:[ \t]*(?:"(?:\\.|[^"])*"|'(?:''|[^'])*'|[^'"#]*?)([ \t]+#.*)""",
            lines[a].rstrip("\r\n"),
        )
        if comment and end == start + 1:
            value = value.rstrip("\r\n") + comment.group(1) + "\n"
        lines[a] = value
        for i in range(a + 1, b):
            lines[i] = ""
    return "".join(lines)


def _sections(body: str) -> dict[str, tuple[int, int]]:
    """只接受独占一行、顺序正确且不重叠的标记对。"""
    spans = {}
    pending = None
    offset = 0
    fence = ""
    for line in body.splitlines(keepends=True):
        token = line.strip()
        if token.startswith(("~~~", "```")):
            if not fence:
                fence = token[:3]
            elif token.startswith(fence):
                fence = ""
        if token in _MARKERS or token in _MARKERS.values():
            if fence:
                raise ValueError("代码示例中含有自动更新标记")
            if token in _MARKERS:
                key = _CURRENT.get(token, token)
                if pending or key in spans:
                    raise ValueError("自动更新标记重复或重叠")
                pending = (token, offset)
            elif not pending or token != _MARKERS[pending[0]]:
                raise ValueError("自动更新标记不匹配")
            else:
                start, pos = pending
                spans[_CURRENT.get(start, start)] = (pos, offset + len(line.rstrip("\r\n")))
                pending = None
        offset += len(line)
    if pending:
        raise ValueError("自动更新区没有结束标记")
    return spans


def merge_note(existing: str, generated: str) -> tuple[str, bool]:
    """合并已有笔记，返回合并内容和是否需要备份旧版原件。"""
    bom = "\ufeff" if existing.startswith("\ufeff") else ""
    old, body = _frontmatter(existing.removeprefix(bom))
    fresh, generated_body = _frontmatter(generated)
    properties = _merge_properties(old, fresh)
    spans = _sections(body)
    updates = _sections(generated_body)
    if not updates or spans.keys() - updates.keys():
        raise ValueError("无法确认笔记类型")
    blocks = {k: generated_body[a:b] for k, (a, b) in updates.items()}
    for key, (start, end) in sorted(spans.items(), key=lambda pair: pair[1], reverse=True):
        if key == TOPIC_START:
            block = body[start:end].replace("\r\n", "\n")
            content = block.partition("\n\n")[2].rpartition("\n\n")[0]
            if block != topic_block(content):
                raise ValueError("主题自动更新区内有手写修改")
        body = body[:start] + blocks[key] + body[end:]
    missing = [blocks[k] for k in blocks if k not in spans]
    if missing:
        manual = re.search(r"^## 我的补充[ \t]*\r?$", body, re.M)
        pos = manual.start() if manual else len(body)
        body = body[:pos] + "\n\n" + "\n\n".join(missing) + "\n\n" + body[pos:]
    header = f"---\n{properties}---\n" if properties else ""
    return bom + header + body, bool(missing)


def merge_managed_markdown(
    existing_content: str | None,
    *,
    header_markdown: str,
    synthesis_markdown: str,
    evidence_markdown: str,
) -> str:
    generated = (
        f"{header_markdown.rstrip()}\n\n"
        f"{SYNTHESIS_START}\n\n{synthesis_markdown.strip()}\n\n{SYNTHESIS_END}\n\n"
        f"{EVIDENCE_START}\n\n{evidence_markdown.strip()}\n\n{EVIDENCE_END}\n\n"
        "## 我的补充\n\n"
        "<!-- 此区域归你自由手写，任何自动同步都不会覆盖 -->\n"
    )
    return merge_note(existing_content, generated)[0] if existing_content else generated
