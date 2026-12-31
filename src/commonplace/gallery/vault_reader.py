"""从用户 Obsidian 阅读文件夹或本地 SQLite 书库提取统一阅读馆数据结构。"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from ..config import is_book_ignored, normalize_ignored_books, normalize_ignored_title
from ..sources.title_normalizer import strip_redundant_author_from_title
from ..storage.repository import LibraryRepository, normalize_themes
from .covers import apply_adjacent_palette_spacing, resolve_book_visual

SKIP_DIR_NAMES = {"_系统", ".obsidian", ".trash", "assets", "covers", "images", "attachments"}
SKIP_BOOK_STEMS = {"阅读图谱", "思辨书单", "延伸书单", "README", "index", "目录"}
BOILERPLATE_TAGS = {
    "阅读笔记",
    "读书笔记",
    "书摘",
    "笔记",
    "阅读",
    "reading",
    "book",
    "books",
    "weread",
    "weread_api",
    "weread_text",
    "微信读书",
    "kindle",
    "kindle_clippings",
    "kindle_html",
    "kindle_csv",
    "dedao",
    "得到",
    "apple_books",
    "readwise",
    "readwise_csv",
    "universal",
    "note",
    "notes",
}


def _clean_title(raw: str, author: str = "") -> str:
    t = re.sub(r"[《》]", "", str(raw or "").strip())
    t = re.sub(r"-(深度阅读样稿|划线思想图谱|读厚读薄).*$", "", t).strip()
    primary = re.split(r"[：:（(]", t, maxsplit=1)[0].strip() or t
    return strip_redundant_author_from_title(primary, author)


def _extract_subtitle(raw: str) -> str:
    t = re.sub(r"[《》]", "", str(raw or "").strip())
    parts = re.split(r"[：:]", t, maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


_SENTENCE_SPLIT_RE = re.compile(
    r"[^。！？!?]+[。！？!?]+[”’」』）》\"')]*|[^。！？!?]+$"
)
_INTRO_NOISE_RE = re.compile(
    r"(?:版权大战|轰动全球|畅销书|力荐|倾情推荐|重磅推荐|联袂推荐|必读之作|豆瓣.{0,8}高分|"
    r"最受欢迎的课程|更适合.{0,14}的《|口碑神作|编辑推荐|出版说明|奇迹缔造者|必读这本书|"
    r"奥斯卡奖|金球奖|票房榜首|票房总榜|市值超\d+|付费订阅用户超|业务版图遍布|"
    r"在编辑出版过程中|第一次公开出版|所收作品除原|"
    r"^(?:《[^》]+》|本书|全书|本套书|该套书)?\s*(?:共分?为?|全套共?|分为|共)\s*[一二三四五六七八九十百\d]+\s*[卷册部辑本]|"
    r"^第[一二三四五六七八九十\d]+(?:[、，,和与至\-][一二三四五六七八九十\d]+)*[卷册部辑本](?:为|是|收录)|"
    r"^首先[，,]\s*你需要问自己)"
)


def _split_clean_sentences(paras: list[str]) -> list[str]:
    sents: list[str] = []
    for p in paras:
        clean = _strip_md_inline(re.sub(r"\s+", " ", p)).strip()
        if not clean:
            continue
        for m in _SENTENCE_SPLIT_RE.finditer(clean):
            s = m.group(0).strip()
            if s:
                sents.append(s)
    return sents


_PROCESS_OVERVIEW_RE = re.compile(
    r"(?:^(?:目前的划线|目前读到的内容|目前读到|当前划线|当前读到|现有划线|已同步\s*\d+|"
    r"收录自\s*.+\.md|已从本地笔记收录|本次整理|这次整理|截至目前)|"
    r"目前的划线可以连成|目前读到的内容并不是|已同步\s*\d+\s*条个人阅读记录)"
)


def _is_process_note_sentence(sent: str) -> bool:
    return bool(_PROCESS_OVERVIEW_RE.search((sent or "").strip()))


def _is_low_value_intro_sentence(sent: str) -> bool:
    s = sent.strip()
    if len(s) < 10 or s.endswith(("：", ":")):
        return True
    if _PROCESS_OVERVIEW_RE.search(s):
        return True
    if _INTRO_NOISE_RE.search(s):
        return True
    # 过滤短感叹广告语与空洞设问开场
    if s.endswith(("！", "!")) and len(s) <= 36:
        return True
    if s.endswith(("？", "?")) and len(s) <= 44:
        return True
    return False


def _trim_one_liner(text: str, max_len: int = 108) -> str:
    s = re.sub(r"\s+", " ", text or "").strip()
    if len(s) <= max_len:
        return s
    cut = s[: max_len - 2]
    # 尽量在标点边界截断，避免把词句拦腰截断
    for sep in ("。", "；", "，", "、", " "):
        idx = cut.rfind(sep)
        if idx >= max_len // 2:
            cut = cut[:idx]
            break
    cut = cut.rstrip("，、；：—- ")
    # 避免残余孤立未闭合左引号
    if cut.count("“") > cut.count("”"):
        last_open = cut.rfind("“")
        if last_open >= max_len // 2:
            cut = cut[:last_open].rstrip("，、；： ")
    return cut + "…"


def _extract_meaningful_one_liner(
    paras: list[str],
    *,
    is_publisher_intro: bool = False,
    allow_fallback: bool = True,
    skip_process_notes: bool = True,
) -> str:
    """从书目简介或客观全书回顾中提取约两行完整简介，跳过分卷目录、腰封广告与“目前的划线”类过程表述。"""
    sents = _split_clean_sentences(paras)
    if not sents:
        return ""
    candidates: list[str] = []
    for s in sents:
        if len(s) < 10 or s.endswith(("：", ":")):
            continue
        if skip_process_notes and _is_process_note_sentence(s):
            continue
        if is_publisher_intro and _is_low_value_intro_sentence(s):
            continue
        candidates.append(s)
    if not candidates:
        if not allow_fallback:
            return ""
        fallback_pool = [
            s for s in sents
            if len(s) >= 10
            and not s.endswith(("：", ":"))
            and (not skip_process_notes or not _is_process_note_sentence(s))
        ]
        if not fallback_pool:
            return ""
        candidates = fallback_pool

    picked = candidates[0]
    # 首句较短时（如铺垫句或背景引句），自动拼接后续实质句以呈现两行完整简介
    idx = 1
    while idx < len(candidates) and len(picked) < 52:
        nxt = candidates[idx]
        if len(picked) + len(nxt) <= 156 or len(picked) < 30:
            picked = f"{picked}{nxt}"
            idx += 1
        else:
            break
    return _trim_one_liner(picked)


def _strip_html_comments(text: str) -> str:
    """移除受管区块 HTML 注释标记（如 commonplace-topic:start/end 与 generated:<sha256>）。"""
    return re.sub(r"<!--[\s\S]*?-->", "", str(text or ""))


def _unquote_yaml_scalar(raw: str) -> str:
    s = str(raw or "").strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded.strip()
        except ValueError:
            pass
    return s.strip('"').strip("'").strip()


def _strip_md_inline(text: str) -> str:
    s = _strip_html_comments(text)
    s = re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[E-\d+\]", "", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def _parse_frontmatter(md_text: str) -> tuple[dict[str, Any], str]:
    text = md_text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, flags=re.DOTALL)
    if not m:
        return {}, text
    fm_raw, body = m.group(1), m.group(2)
    meta: dict[str, Any] = {}
    cur_list_key: str | None = None
    for line in fm_raw.splitlines():
        if re.match(r"^\s*-\s+", line) and cur_list_key:
            val = _unquote_yaml_scalar(re.sub(r"^\s*-\s+", "", line))
            if val:
                meta.setdefault(cur_list_key, []).append(val)
            continue
        kv = re.match(r"^([A-Za-z0-9_\u4e00-\u9fff-]+)\s*:\s*(.*)$", line.strip())
        if not kv:
            continue
        k, v = kv.group(1).strip(), kv.group(2).strip()
        if not v:
            cur_list_key = k
            meta[k] = []
        else:
            cur_list_key = None
            if v.startswith("[") and v.endswith("]"):
                inner = v[1:-1].strip()
                if not inner:
                    meta[k] = []
                else:
                    meta[k] = [
                        _unquote_yaml_scalar(part)
                        for part in re.split(r"[,，]", inner)
                        if _unquote_yaml_scalar(part)
                    ]
                continue
            v_clean = _unquote_yaml_scalar(v)
            if v_clean.isdigit():
                meta[k] = int(v_clean)
            else:
                meta[k] = v_clean
    return meta, body


def _extract_read_sort_key(raw_date: str) -> str:
    """将任意常见日期/时间戳标准化为可稳定降序排列的 ISO 排序键；无法解析时返回空串。"""
    text = str(raw_date or "").strip()
    if not text:
        return ""
    m_full = re.match(
        r"^(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})(?:[T\s]+(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?",
        text,
    )
    if m_full:
        y, mo, d = int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3))
        hh = int(m_full.group(4) or 0)
        mm = int(m_full.group(5) or 0)
        ss = int(m_full.group(6) or 0)
        if 1900 <= y <= 2100 and 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}T{hh:02d}:{mm:02d}:{ss:02d}"
    m_ym = re.match(r"^(\d{4})\s*[-/.年]\s*(\d{1,2})(?:\D|$)", text)
    if m_ym:
        y, mo = int(m_ym.group(1)), int(m_ym.group(2))
        if 1900 <= y <= 2100 and 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}-00T00:00:00"
    m_y = re.match(r"^(\d{4})(?:\s*年|$)", text)
    if m_y:
        y = int(m_y.group(1))
        if 1900 <= y <= 2100:
            return f"{y:04d}-00-00T00:00:00"
    return ""


def _parse_date_fields(raw_date: str, *, fallback_label: str) -> tuple[str, str, str]:
    """提取标准化的 (year, year_month, display_read_date)；无法解析时 year/year_month 返回空串。"""
    text = str(raw_date or "").strip()
    if not text:
        return "", "", fallback_label
    m_ym = re.match(r"^(\d{4})\s*[-/.年]\s*(\d{1,2})(?:\D|$)", text)
    if m_ym:
        y = int(m_ym.group(1))
        mo = int(m_ym.group(2))
        if 1900 <= y <= 2100 and 1 <= mo <= 12:
            return f"{y:04d}", f"{y:04d}-{mo:02d}", f"{y} 年 {mo} 月"
    m_y = re.match(r"^(\d{4})(?:\s*年|$)", text)
    if m_y:
        y = int(m_y.group(1))
        if 1900 <= y <= 2100:
            return f"{y:04d}", "", f"{y} 年"
    return "", "", text


def _extract_vault_themes(meta: dict[str, Any], title_clean: str) -> list[str]:
    """从 Markdown frontmatter 显式提取并规范化主题标签（优先 主题/themes，其次过滤模板标签后的 tags/标签）。"""
    for explicit_key in ("主题", "themes", "theme"):
        if explicit_key in meta and meta[explicit_key]:
            return normalize_themes(meta[explicit_key])

    title_norm = normalize_ignored_title(title_clean).casefold()
    raw_tags: list[Any] = []
    for tag_key in ("tags", "标签"):
        val = meta.get(tag_key)
        if isinstance(val, list):
            raw_tags.extend(val)
        elif isinstance(val, str) and val.strip():
            raw_tags.append(val)
    if not raw_tags:
        return []

    filtered: list[str] = []
    for tag in normalize_themes(raw_tags):
        low = tag.casefold()
        if low in BOILERPLATE_TAGS:
            continue
        if tag.startswith("阅读/"):
            continue
        if title_norm and normalize_ignored_title(tag).casefold() == title_norm:
            continue
        filtered.append(tag)
    return filtered


def _aggregate_themes(
    books: list[dict[str, Any]],
    comparisons: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """汇总书架上已显式标注的主题标签，生成顶层 themes 数组用于“主题阅读”分组。"""
    groups: dict[str, dict[str, Any]] = {}
    for bk in books:
        bid = str(bk.get("id") or "")
        for theme in normalize_themes(bk.get("themes")):
            key = theme.casefold()
            if key not in groups:
                groups[key] = {"name": theme, "book_ids": []}
            if bid and bid not in groups[key]["book_ids"]:
                groups[key]["book_ids"].append(bid)

    result: list[dict[str, Any]] = []
    for entry in groups.values():
        b_ids = entry["book_ids"]
        b_set = set(b_ids)
        matched_comp_id: str | None = None
        for comp in comparisons:
            comp_books = set(comp.get("book_ids") or [])
            if not comp_books:
                comp_books = {x for x in (comp.get("book_a_id"), comp.get("book_b_id")) if x}
            if len(comp_books & b_set) >= 2:
                matched_comp_id = comp["id"]
                break
        if matched_comp_id is None:
            for comp in comparisons:
                comp_themes = {t.casefold() for t in normalize_themes(comp.get("themes"))}
                if entry["name"].casefold() in comp_themes:
                    matched_comp_id = comp["id"]
                    break
        if matched_comp_id is None:
            for comp in comparisons:
                comp_books = set(comp.get("book_ids") or [])
                if not comp_books:
                    comp_books = {x for x in (comp.get("book_a_id"), comp.get("book_b_id")) if x}
                label_text = f"{comp.get('tab_title') or ''} {comp.get('headline') or ''}"
                if entry["name"] in label_text and (comp_books & b_set):
                    matched_comp_id = comp["id"]
                    break
        result.append(
            {
                "name": entry["name"],
                "book_ids": b_ids,
                "count": len(b_ids),
                "comparison_id": matched_comp_id,
            }
        )
    result.sort(key=lambda item: (-item["count"], item["name"]))
    return result


def _split_h2_sections(body: str) -> list[tuple[str, str]]:
    """按二级标题拆分正文，保留顺序。"""
    sections: list[tuple[str, str]] = []
    cur_heading = ""
    cur_lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            if cur_heading or any(x.strip() for x in cur_lines):
                sections.append((cur_heading, "\n".join(cur_lines).strip()))
            cur_heading = line[3:].strip()
            cur_lines = []
        else:
            cur_lines.append(line)
    if cur_heading or any(x.strip() for x in cur_lines):
        sections.append((cur_heading, "\n".join(cur_lines).strip()))
    return sections


def _extract_paragraphs(block: str, *, min_len: int = 8) -> list[str]:
    paras: list[str] = []
    buf: list[str] = []
    cleaned_block = _strip_html_comments(block)
    for line in cleaned_block.splitlines():
        s = line.strip()
        if (
            not s
            or s.startswith("<!--")
            or s.startswith(">")
            or s.startswith("#")
            or s.startswith("|")
            or s.startswith("---")
            or s.startswith("![[")
            or s.startswith("^wr-")
        ):
            if buf:
                joined = _strip_md_inline(" ".join(buf))
                if len(joined) >= min_len:
                    paras.append(joined)
                buf = []
            continue
        if s.startswith("- ") and re.match(r"^- (id|位置|划线时间|颜色):", s):
            continue
        buf.append(re.sub(r"^-\s+", "", s))
    if buf:
        joined = _strip_md_inline(" ".join(buf))
        if len(joined) >= min_len:
            paras.append(joined)
    return paras


def _split_h3_sections(block: str) -> list[tuple[str, str]]:
    """按三级标题（### ）拆分小节，严格跳过首个 ### 之前的前导说明与多书矩阵表。"""
    sections: list[tuple[str, str]] = []
    cur_heading: str | None = None
    cur_lines: list[str] = []
    for line in block.splitlines():
        if line.startswith("### "):
            if cur_heading is not None:
                sections.append((cur_heading, "\n".join(cur_lines).strip()))
            cur_heading = line[4:].strip()
            cur_lines = []
        elif cur_heading is not None:
            cur_lines.append(line)
    if cur_heading is not None:
        sections.append((cur_heading, "\n".join(cur_lines).strip()))
    return sections


def _parse_quote_callout(block: str) -> tuple[str, str]:
    """从 Obsidian > [!quote] 或通用 Markdown（> 原文｜章节名 / > **原文｜章节名**）引用块提取第一条摘录与出处。"""
    quote_lines: list[str] = []
    quote_src = ""
    in_quote = False
    for line in block.splitlines():
        s = line.strip()
        if s.startswith(">"):
            inner = s[1:].strip()
            if inner.startswith("[!quote]"):
                in_quote = True
                quote_src = inner.replace("[!quote]", "").strip()
                quote_src = re.sub(r"^原文[｜|]\s*", "", quote_src).strip()
                continue
            if inner.startswith("[!"):
                in_quote = False
                continue
            if not quote_lines:
                m_src = re.match(r"^(?:\*\*)?原文[｜|]\s*(.+?)(?:\*\*)?$", inner)
                if m_src:
                    in_quote = True
                    quote_src = _strip_md_inline(m_src.group(1))
                    continue
                in_quote = True
            if in_quote and inner:
                quote_lines.append(inner)
        elif in_quote and quote_lines:
            break
    return _strip_md_inline(" ".join(quote_lines)), quote_src


def _extract_highlights_from_callout_index(section_text: str) -> list[dict[str, str]]:
    """解析 2.0 折叠块格式的原文索引（> [!note]- 章节名（N 条）内嵌套 > > 原文与 > **我的想法：**）。"""
    highlights: list[dict[str, str]] = []
    cur_chapter = "原文摘录"
    in_note_callout = False
    cur_quote: list[str] = []
    cur_thought: list[str] = []
    mode = ""  # "quote" | "thought" | ""

    def flush() -> None:
        nonlocal cur_quote, cur_thought, mode
        q = _strip_md_inline(" ".join(cur_quote)).strip()
        th = _strip_md_inline("\n".join(cur_thought)).strip()
        if q or th:
            highlights.append({"chapter": cur_chapter, "quote": q, "thought": th})
        cur_quote = []
        cur_thought = []
        mode = ""

    for raw_line in section_text.splitlines():
        s = raw_line.strip()
        if not s:
            if in_note_callout:
                flush()
                in_note_callout = False
            continue
        if s.startswith("> [!note]"):
            flush()
            in_note_callout = True
            header = re.sub(r"^>\s*\[!note\][-+]?\s*", "", s).strip()
            header = re.sub(r"[（(]\s*\d+\s*条\s*[）)]$", "", header).strip()
            cur_chapter = header or "原文摘录"
            continue
        if s.startswith("> [!"):
            flush()
            in_note_callout = False
            continue
        if not in_note_callout:
            continue
        if not s.startswith(">"):
            flush()
            in_note_callout = False
            continue
        inner = s[1:].strip()
        if inner == "---":
            flush()
            continue
        if inner.startswith(">"):
            if mode == "thought" and (cur_quote or cur_thought):
                flush()
            q_line = inner[1:].strip()
            if q_line:
                cur_quote.append(q_line)
                mode = "quote"
            continue
        if re.match(r"^(?:\*\*)?(?:我的想法|个人想法|想法|批注|点评)[：:]?(?:\*\*)?$", inner):
            mode = "thought"
            continue
        m_inline = re.match(r"^(?:\*\*)?(?:我的想法|个人想法|想法|批注|点评)[：:](?:\*\*)?\s*(.+)$", inner)
        if m_inline:
            mode = "thought"
            cur_thought.append(m_inline.group(1).strip())
            continue
        if mode == "thought" and inner:
            cur_thought.append(inner)

    flush()
    return highlights


def _extract_highlights_from_md(body: str) -> list[dict[str, str]]:
    """提取文档中全部原始划线与批注（兼容 1.0 章节引用格式与 2.0 折叠块原文索引，不截断）。"""
    # 优先限定在显式原文索引 / 原始划线区块中提取，避免混入页头说明、正文引用与手写区
    target_text = body
    for h2, content in _split_h2_sections(body):
        if any(k in h2 for k in ("原文索引", "原始划线", "微信读书原始划线", "划线摘录")):
            target_text = content
            break

    if "> [!note]" in target_text:
        callout_items = _extract_highlights_from_callout_index(target_text)
        if callout_items:
            return callout_items

    highlights: list[dict[str, str]] = []
    cur_chapter = "原文摘录"
    lines = target_text.splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("### "):
            cur_chapter = s[4:].strip()
            i += 1
            continue
        if s.startswith("> [!"):
            # 跳过非原文索引的提示/引用 callout 整块
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith(">"):
                j += 1
            i = j
            continue
        if s.startswith("> "):
            q_parts = [s[2:].strip()]
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("> "):
                q_parts.append(lines[j].strip()[2:].strip())
                j += 1
            quote = _strip_md_inline(" ".join(q_parts))
            thought = ""
            # 向后看几行是否有个人想法/批注（兼容普通 Markdown 的 **我的想法：**）
            k = j
            while k < min(len(lines), j + 6):
                lk = lines[k].strip()
                if lk.startswith("> ") or lk.startswith("### ") or lk.startswith("## ") or lk == "---":
                    break
                m_th = re.match(
                    r"^(?:-\s*)?(?:\*\*)?(?:我的想法|个人想法|想法|批注|点评)[：:]?(?:\*\*)?\s*(.*)$",
                    lk,
                )
                if m_th:
                    inline_th = _strip_md_inline(m_th.group(1))
                    if inline_th:
                        thought = inline_th
                    elif k + 1 < len(lines) and lines[k + 1].strip():
                        thought = _strip_md_inline(lines[k + 1].strip())
                    break
                k += 1
            if len(quote) >= 4 and not quote.startswith("问题："):
                highlights.append(
                    {
                        "chapter": cur_chapter,
                        "quote": quote,
                        "thought": thought,
                    }
                )
            i = j
            continue
        i += 1

    # 去重保序
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for h in highlights:
        key = f"{h['quote'][:80]}||{h['thought'][:40]}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(h)
    return unique


def _load_linked_core_questions(vault_dir: Path, book_title_clean: str, body: str) -> list[dict[str, Any]]:
    """兼容 Obsidian 1.0 目录结构：自动读取与本书关联的 核心问题/*.md 作为整理成稿章节。"""
    q_dir = vault_dir / "核心问题"
    if not q_dir.is_dir():
        return []

    linked_files: list[Path] = []
    for m in re.finditer(r"\[\[([^|\]]+)(?:\|[^\]]+)?\]\]", body):
        target = m.group(1).strip()
        name = Path(target).name
        cand = q_dir / (name if name.endswith(".md") else f"{name}.md")
        if cand.is_file() and cand not in linked_files:
            linked_files.append(cand)

    if not linked_files:
        for fp in sorted(q_dir.glob("*.md")):
            raw = fp.read_text(encoding="utf-8", errors="ignore")
            if book_title_clean in raw[:500]:
                linked_files.append(fp)

    sections: list[dict[str, Any]] = []
    for fp in linked_files[:10]:
        raw = fp.read_text(encoding="utf-8", errors="ignore")
        _, q_body = _parse_frontmatter(raw)
        h1_match = re.search(r"^#\s+(.+)$", q_body, flags=re.MULTILINE)
        sec_title = h1_match.group(1).strip() if h1_match else re.sub(r"^\d+\s*", "", fp.stem)
        quote, quote_src = _parse_quote_callout(q_body)
        if not quote_src:
            quote_src = "核心问题"
        paras: list[str] = []
        for h2, content in _split_h2_sections(q_body):
            if any(skip in h2 for skip in ("来源划线", "我的补充", "概念节点")):
                continue
            paras.extend(_extract_paragraphs(content))
        if paras or quote:
            sections.append(
                {
                    "title": sec_title,
                    "quote": quote,
                    "quote_source": quote_src,
                    "paragraphs": paras[:4],
                }
            )
    return sections


def _parse_single_book_md(
    md_path: Path,
    vault_dir: Path,
    *,
    cache_dir: Path | None = None,
    fetch_online: bool = False,
) -> dict[str, Any] | None:
    raw = md_path.read_text(encoding="utf-8", errors="ignore")
    meta, body = _parse_frontmatter(raw)
    doc_type = str(meta.get("type") or "")
    if any(k in doc_type for k in ("主题阅读", "对读", "对比", "专题", "思辨书单", "延伸书单", "反向书单", "图谱")):
        return None

    h1_match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
    raw_title = str(
        meta.get("title")
        or meta.get("书名")
        or (h1_match.group(1).strip() if h1_match else md_path.stem)
    )
    author = str(meta.get("author") or meta.get("作者") or "").strip()
    title_clean = _clean_title(raw_title, author=author)
    subtitle = _extract_subtitle(raw_title)
    translator = str(meta.get("translator") or meta.get("译者") or "").strip()
    publisher = str(meta.get("publisher") or meta.get("出版社") or "").strip()
    external_book_id = str(
        meta.get("external_book_id")
        or meta.get("bookId")
        or meta.get("book_id")
        or meta.get("weread_book_id")
        or ""
    ).strip()
    raw_read_date = str(
        meta.get("finishedAt")
        or meta.get("readAt")
        or meta.get("read_date")
        or meta.get("完成日期")
        or meta.get("阅读日期")
        or meta.get("完成时间")
        or meta.get("阅读时间")
        or meta.get("generatedAt")
        or meta.get("date")
        or ""
    ).strip()
    year, year_month, read_date = _parse_date_fields(raw_read_date, fallback_label="本地笔记")
    sort_date = _extract_read_sort_key(raw_read_date)
    themes = _extract_vault_themes(meta, title_clean)

    summary_paras: list[str] = []
    sections: list[dict[str, Any]] = []
    research_parts: list[str] = []
    highlights = _extract_highlights_from_md(body)

    for h2, content in _split_h2_sections(body):
        if any(k in h2 for k in ("全书", "回顾", "概要", "导言", "总览")):
            summary_paras.extend(_extract_paragraphs(content))
        elif any(k in h2 for k in ("延展研究", "延伸研究", "外部研究", "背景考证", "背景研究")):
            if content.strip():
                research_parts.append(content.strip())
        elif any(k in h2 for k in ("重点", "主线", "思考", "核心", "札记")):
            # 按 ### 子节拆解（跳过首个 ### 之前的前导说明或表格）
            for raw_sub_title, sub_body in _split_h3_sections(content):
                if not sub_body:
                    continue
                sub_title = re.sub(r"^\d+[\.、\s]+", "", raw_sub_title.strip())
                q, q_src = _parse_quote_callout(sub_body)
                ps = _extract_paragraphs(sub_body)
                if sub_title and (ps or q):
                    sections.append(
                        {
                            "title": sub_title,
                            "quote": q,
                            "quote_source": q_src,
                            "paragraphs": ps,
                        }
                    )

    if not sections:
        sections = _load_linked_core_questions(vault_dir, title_clean, body)

    if not summary_paras:
        # 从正文首段提取概要
        top_paras = _extract_paragraphs(body.split("## ")[0] if "## " in body else body)
        if top_paras:
            summary_paras = top_paras[:2]
        elif sections and sections[0].get("paragraphs"):
            summary_paras = sections[0]["paragraphs"][:2]
        elif highlights:
            summary_paras = [f"已从本地笔记收录《{title_clean}》的 {len(highlights)} 条阅读摘录。"]

    explicit_cover: Path | None = None
    if meta.get("cover"):
        cand = Path(str(meta["cover"])).expanduser()
        if not cand.is_absolute():
            cand = (md_path.parent / cand).resolve()
        if cand.is_file():
            explicit_cover = cand
    if not explicit_cover:
        for cov_dir in (
            vault_dir / "covers",
            vault_dir / "assets",
            vault_dir / "images",
            vault_dir / "attachments",
            md_path.parent,
        ):
            for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
                cand = cov_dir / f"{title_clean}{ext}"
                if cand.is_file():
                    explicit_cover = cand
                    break
            if explicit_cover:
                break

    visual = resolve_book_visual(
        title_clean,
        author,
        explicit_cover_path=explicit_cover,
        explicit_douban_url=str(meta.get("douban") or meta.get("douban_url") or ""),
        cache_dir=cache_dir,
        fetch_online=fetch_online,
        include_hue_meta=True,
    )

    explicit_intro = str(
        meta.get("简介")
        or meta.get("书目简介")
        or meta.get("book_intro")
        or meta.get("intro")
        or meta.get("summary")
        or ""
    ).strip()
    cached_intro = str(visual.pop("_cached_book_intro", "") or "").strip()

    one_liner = ""
    if explicit_intro:
        one_liner = _trim_one_liner(_strip_md_inline(explicit_intro))
    if not one_liner and cached_intro:
        one_liner = _extract_meaningful_one_liner(
            [p.strip() for p in cached_intro.splitlines() if p.strip()],
            is_publisher_intro=True,
            allow_fallback=False,
        )
    if not one_liner and summary_paras:
        one_liner = _extract_meaningful_one_liner(
            summary_paras,
            is_publisher_intro=False,
            allow_fallback=False,
            skip_process_notes=True,
        )

    book_id = "vault_" + hashlib.sha1(str(md_path.resolve()).encode("utf-8")).hexdigest()[:10]
    hl_count = int(meta.get("highlightCount") or len(highlights))
    return {
        "id": book_id,
        "external_book_id": external_book_id,
        "title": title_clean,
        "subtitle": subtitle,
        "author": author,
        "translator": f"{translator} 译" if translator and not translator.endswith("译") else translator,
        "publisher": publisher,
        "source_file": f"{vault_dir.name} / {md_path.name}",
        "highlight_count": hl_count,
        "note_count": len(sections),
        "read_date": read_date,
        "year": year,
        "year_month": year_month,
        "_sort_date": sort_date,
        "_file_mtime": md_path.stat().st_mtime,
        "themes": themes,
        "research_markdown": (
            "\n\n".join(research_parts).strip()
            or str(meta.get("research_markdown") or meta.get("延展研究") or "").strip()
        ),
        "one_liner": one_liner[:110],
        "related_comparison_id": None,
        "summary_paras": summary_paras,
        "sections": sections,
        "highlights": highlights,
        **visual,
    }


def find_vault_book_ref(
    vault_dir: Path,
    *,
    book_id: str = "",
    title: str = "",
    external_id: str = "",
) -> dict[str, str] | None:
    """在本地 Markdown 阅读文件夹中按 book_id / external_id / 书名快速定位书目元信息（不修改或删除任何文件）。"""
    root = Path(vault_dir).expanduser().resolve()
    if not root.is_dir():
        return None
    target_bid = str(book_id or "").strip()
    target_eid = str(external_id or "").strip()
    target_title_key = normalize_ignored_title(title).casefold()
    if not (target_bid or target_eid or target_title_key):
        return None

    for md_path in sorted(root.glob("*.md")):
        if md_path.stem in SKIP_BOOK_STEMS or md_path.name.startswith("."):
            continue
        raw = md_path.read_text(encoding="utf-8", errors="ignore")
        meta, body = _parse_frontmatter(raw)
        doc_type = str(meta.get("type") or "")
        if any(k in doc_type for k in ("主题阅读", "对读", "对比", "专题", "思辨书单", "延伸书单", "反向书单", "图谱")):
            continue
        bid = "vault_" + hashlib.sha1(str(md_path.resolve()).encode("utf-8")).hexdigest()[:10]
        h1_match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
        raw_title = str(
            meta.get("title")
            or meta.get("书名")
            or (h1_match.group(1).strip() if h1_match else md_path.stem)
        )
        t_clean = _clean_title(raw_title)
        eid = str(
            meta.get("external_book_id")
            or meta.get("bookId")
            or meta.get("book_id")
            or meta.get("weread_book_id")
            or ""
        ).strip()
        author = str(meta.get("author") or meta.get("作者") or "").strip()
        if (
            (target_bid and bid == target_bid)
            or (target_eid and eid == target_eid)
            or (target_title_key and normalize_ignored_title(t_clean).casefold() == target_title_key)
        ):
            return {
                "book_id": bid,
                "external_id": eid,
                "title": t_clean,
                "author": author,
                "path": str(md_path.resolve()),
            }
    return None


def _normalize_lineage_relation(raw: str) -> str:
    """将旧版或生僻关系标签统一为通俗中文关系词。"""
    val = _strip_md_inline(raw or "").strip()
    mapping = {
        "外部反制": "反方观点",
        "分支竞争": "并行路线",
    }
    return mapping.get(val, val)


def _parse_lineage_block(
    lineage_block: str,
    books_by_title: dict[str, dict[str, Any]],
    extended_titles: set[str] | None = None,
) -> list[dict[str, Any]]:
    """从主题对读文档的 `## 理论脉络` 章节解析按时间/阶段演进的理论节点。"""
    if not lineage_block.strip():
        return []
    ext_set = extended_titles or set()
    nodes: list[dict[str, Any]] = []
    for raw_heading, rest in _split_h3_sections(lineage_block):
        heading = re.sub(r"^\d+[\.、\s]+", "", raw_heading.strip()).strip()
        if not heading:
            continue
        parts = [p.strip() for p in re.split(r"[｜|]", heading) if p.strip()]
        era = ""
        stage = ""
        title_raw = heading
        if len(parts) >= 3:
            era, stage, title_raw = parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            if re.search(r"\d{4}|世纪|年代|起点|源头|转向|演进|基准|反制|反方|阶段", parts[0]):
                era, title_raw = parts[0], parts[1]
            else:
                stage, title_raw = parts[0], parts[1]
        stage = _normalize_lineage_relation(stage)

        author = ""
        relation = ""
        parent = ""
        branch = ""

        # 支持在 ### 标题第 4 段及之后用 `｜上游：…` / `｜关系：…` / `｜分支：…` 行内写法
        for extra in parts[3:]:
            if m := re.match(r"^(?:作者|代表人物|学者)[：:]\s*(.+)$", extra):
                author = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:关系|演进关系|脉络关系|relation)[：:]\s*(.+)$", extra, flags=re.IGNORECASE):
                relation = _normalize_lineage_relation(m.group(1))
            elif m := re.match(r"^(?:前驱|承接|父节点|上游|源头|parent)[：:]\s*(.+)$", extra, flags=re.IGNORECASE):
                p_val = _strip_md_inline(m.group(1)).strip()
                parent = "" if p_val.lower() in {"无", "none", "null", "-", "—"} else p_val
            elif m := re.match(r"^(?:分支|支线|流派|阵营|branch)[：:]\s*(.+)$", extra, flags=re.IGNORECASE):
                branch = _strip_md_inline(m.group(1))

        summary_lines: list[str] = []
        for line in rest.splitlines():
            s = line.strip().lstrip("-").strip()
            if not s:
                continue
            if m := re.match(r"^(?:作者|代表人物|学者)[：:]\s*(.+)$", s):
                author = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:阶段|定位)[：:]\s*(.+)$", s):
                if not stage:
                    stage = _normalize_lineage_relation(m.group(1))
            elif m := re.match(r"^(?:年代|时期)[：:]\s*(.+)$", s):
                if not era:
                    era = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:关系|演进关系|脉络关系|relation)[：:]\s*(.+)$", s, flags=re.IGNORECASE):
                relation = _normalize_lineage_relation(m.group(1))
            elif m := re.match(r"^(?:前驱|承接|父节点|上游|源头|parent)[：:]\s*(.+)$", s, flags=re.IGNORECASE):
                p_val = _strip_md_inline(m.group(1)).strip()
                parent = "" if p_val.lower() in {"无", "none", "null", "-", "—"} else p_val
            elif m := re.match(r"^(?:分支|支线|流派|阵营|branch)[：:]\s*(.+)$", s, flags=re.IGNORECASE):
                branch = _strip_md_inline(m.group(1))
            else:
                summary_lines.append(_strip_md_inline(s))

        if "·" in title_raw and not author:
            t_part, a_part = title_raw.split("·", 1)
            title_raw = t_part.strip()
            author = a_part.strip()

        clean_k = _clean_title(title_raw)
        matched_book = books_by_title.get(clean_k)
        if not matched_book:
            for bk_title, bk_obj in books_by_title.items():
                if bk_title and bk_title in title_raw:
                    matched_book = bk_obj
                    break

        kind = "classic"
        book_id = None
        extended_title = None
        if matched_book:
            kind = "read"
            book_id = matched_book["id"]
            if not author:
                author = str(matched_book.get("author") or "")
        else:
            for et in ext_set:
                if et and (et == clean_k or et in title_raw):
                    kind = "extended"
                    extended_title = et
                    break

        summary = " ".join(summary_lines).strip()
        if not summary and matched_book:
            summary = str(matched_book.get("one_liner") or "")
        if title_raw:
            nodes.append(
                {
                    "era": era or f"阶段 {len(nodes) + 1}",
                    "stage": stage or ("已读" if kind == "read" else "思辨书单" if kind == "extended" else "源流"),
                    "title": title_raw,
                    "author": author,
                    "kind": kind,
                    "book_id": book_id,
                    "extended_title": extended_title,
                    "relation": relation,
                    "parent": parent,
                    "branch": branch,
                    "summary": summary,
                }
            )
    return nodes


def _infer_topic_category(explicit_cat: str, themes: list[str], headline: str, tab_title: str) -> str:
    """为主题阅读分配简洁的目录大类名称（优先显式分类，再按主题与关键词归类）。"""
    raw = str(explicit_cat or "").strip()
    if raw:
        return raw
    joined = " ".join([*(themes or []), headline or "", tab_title or ""])
    rules = (
        ("组织与管理", ("组织", "管理", "放权", "自治", "人才", "领导", "团队", "文化", "创意", "审批", "科层")),
        ("工作与社会", ("工作", "闲暇", "劳动", "消费", "职业", "社会", "伦理", "意义", "阶层")),
        ("投资与决策", ("投资", "护城河", "复利", "赔率", "概率", "风险", "周期", "资本", "市场", "估值", "决策", "商业")),
        ("方法与认知", ("方法", "思维", "认知", "写作", "笔记", "卡片", "系统", "心智", "学习", "逻辑")),
        ("历史与制度", ("历史", "制度", "财政", "文明", "国家", "帝国", "演化", "经济史")),
    )
    for cat_name, keywords in rules:
        if any(kw in joined for kw in keywords):
            return cat_name
    if themes:
        return themes[0]
    return "专题阅读"


def _compose_contrast_prose(explicit_prose: str, challenges: str, reason: str, title: str) -> str:
    """将思辨书单说明整合为单段自然对比 prose（兼容旧版分拆字段）。"""
    direct = _strip_md_inline(explicit_prose or "").strip()
    if direct:
        return direct
    c = _strip_md_inline(challenges or "").strip()
    r = _strip_md_inline(reason or "").strip()
    if c and r:
        c_norm = c.rstrip("。；; ") + "。"
        if r.startswith(c[:16]):
            return r
        return f"{c_norm}{r}"
    return r or c or f"建议将《{title}》与书架现有书目并置阅读，检验彼此的核心前提与适用边界。"


def _build_claims_and_citations(
    raw_claims_block: str,
    positions: list[dict[str, str]],
    raw_citations: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """统一构建多书综合核心主张（core_claims）与带编号原文引证（citations）。"""
    citations: list[dict[str, Any]] = []
    seen_texts: dict[str, int] = {}

    def register_cite(book: str, chapter: str, text: str) -> int:
        clean_t = _strip_md_inline(text or "").strip().strip("“”\"'")
        if not clean_t:
            return 0
        key = clean_t[:80]
        if key in seen_texts:
            return seen_texts[key]
        cid = len(citations) + 1
        citations.append(
            {
                "id": cid,
                "book": _strip_md_inline(book or "").strip(),
                "chapter": _strip_md_inline(chapter or "").strip(),
                "text": clean_t,
            }
        )
        seen_texts[key] = cid
        return cid

    for ci in raw_citations:
        register_cite(str(ci.get("book") or ""), str(ci.get("chapter") or ""), str(ci.get("text") or ""))

    claims: list[dict[str, Any]] = []
    if raw_claims_block.strip():
        h3_items = _split_h3_sections(raw_claims_block)
        if h3_items:
            for raw_t, rest in h3_items:
                ps = _extract_paragraphs(rest)
                q, q_src = _parse_quote_callout(rest)
                cite_ids: list[int] = []
                if q:
                    cid = register_cite("", q_src, q)
                    if cid:
                        cite_ids.append(cid)
                body = "\n\n".join(ps).strip()
                # 解析行内 [1] / [2] 或 {{1}} 编号引证
                for m in re.finditer(r"\{\{(\d+)\}\}|\[(\d+)\]", body):
                    num = int(m.group(1) or m.group(2))
                    if 1 <= num <= len(citations) and num not in cite_ids:
                        cite_ids.append(num)
                title = re.sub(r"^\d+[\.、\s]+", "", raw_t.strip()).strip()
                if title or body:
                    claims.append({"title": title, "body": body, "cite_ids": cite_ids})
        else:
            for para in _extract_paragraphs(raw_claims_block):
                cite_ids = [
                    int(m.group(1))
                    for m in re.finditer(r"\[(\d+)\]", para)
                    if 1 <= int(m.group(1)) <= len(citations)
                ]
                claims.append({"title": "", "body": para, "cite_ids": cite_ids})

    if not claims and positions:
        for pos in positions:
            label = str(pos.get("label") or "").strip()
            stance = str(pos.get("stance") or "").strip()
            prose = str(pos.get("prose") or "").strip()
            quote = str(pos.get("quote") or "").strip()
            q_src = str(pos.get("quote_source") or "").strip()
            book_match = re.search(r"《[^》]+》", label)
            book_name = book_match.group(0) if book_match else label.split("·")[0].strip()
            cite_ids = []
            if quote:
                cid = register_cite(book_name, q_src, quote)
                if cid:
                    cite_ids.append(cid)
            # 优先使用立场命题作小标题；若与正文重复则精炼展示
            claim_title = stance if stance and stance != prose else ""
            if not claim_title and label:
                claim_title = book_name
            body_text = prose or stance
            if book_name and book_name not in body_text and not claim_title.startswith(book_name):
                body_text = f"{book_name}指出，{body_text}"
            claims.append({"title": claim_title, "body": body_text, "cite_ids": cite_ids})

    return claims, citations


_TOPIC_END_MARKER_RE = re.compile(r"<!--\s*commonplace-topic:end\s*-->")
_SUPPLEMENT_HEADINGS = ("我的补充", "个人补充", "补充笔记", "补充思考", "我的思考")


def _extract_topic_book_names(meta: dict[str, Any], sources_block: str = "") -> list[str]:
    """收集主题笔记关联书目名称，兼容新版 books 与旧版 sources / 书目 / ## 来源书目。"""
    names: list[str] = []
    for key in ("books", "sources", "书目", "关联书目"):
        val = meta.get(key)
        if isinstance(val, list):
            for item in val:
                cleaned = _strip_md_inline(str(item or "")).strip()
                if cleaned and cleaned not in names:
                    names.append(cleaned)
        elif isinstance(val, str) and val.strip():
            for part in re.split(r"[,，、]", val):
                cleaned = _strip_md_inline(part).strip()
                if cleaned and cleaned not in names:
                    names.append(cleaned)
    if not names and sources_block.strip():
        for line in _strip_html_comments(sources_block).splitlines():
            s = line.strip().lstrip("-*").strip()
            if not s:
                continue
            m_md_link = re.match(r"^\[([^\]]+)\]\([^)]+\)$", s)
            if m_md_link:
                s = m_md_link.group(1)
            cleaned = _strip_md_inline(s).strip()
            if cleaned and cleaned not in names:
                names.append(cleaned)
    return names


def _match_book_by_name(
    raw_name: str,
    books_by_title: dict[str, dict[str, Any]],
    books_by_norm: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    clean = _clean_title(_strip_md_inline(raw_name))
    if clean in books_by_title:
        return books_by_title[clean]
    norm_key = normalize_ignored_title(clean).casefold()
    if norm_key and norm_key in books_by_norm:
        return books_by_norm[norm_key]
    return None


def _extract_topic_supplements(post_managed: str, h2_map: dict[str, str]) -> list[str]:
    """提取主题笔记的手写补充内容（兼容 <!-- commonplace-topic:end --> 之后的 ## 我的补充 与无标题续写）。"""
    supplements: list[str] = []

    def append_block(block_text: str) -> None:
        cleaned = _strip_html_comments(block_text).strip()
        if not cleaned:
            return
        for heading, content in _split_h2_sections(cleaned):
            if heading and heading not in _SUPPLEMENT_HEADINGS:
                # 保留用户在手写区自建二级标题下的补充段落
                h_text = _strip_md_inline(heading)
                sub_paras = _extract_paragraphs(content, min_len=2)
                if sub_paras:
                    if h_text:
                        supplements.append(f"{h_text}：{sub_paras[0]}")
                        supplements.extend(sub_paras[1:])
                    else:
                        supplements.extend(sub_paras)
                continue
            for p in _extract_paragraphs(content, min_len=2):
                if p not in supplements:
                    supplements.append(p)

    if post_managed.strip():
        append_block(post_managed)

    for key in _SUPPLEMENT_HEADINGS:
        if h2_map.get(key):
            for p in _extract_paragraphs(h2_map[key], min_len=2):
                if p not in supplements:
                    supplements.append(p)
    return supplements


def _parse_comparison_md(
    md_path: Path,
    books_by_title: dict[str, dict[str, Any]],
    extended_titles: set[str] | None = None,
) -> dict[str, Any] | None:
    raw = md_path.read_text(encoding="utf-8", errors="ignore")
    meta, raw_body = _parse_frontmatter(raw)

    # 先按受管结束标记分离受管主体与尾部手写补充区，避免无标题手写内容并入最后一个受管章节
    post_managed = ""
    end_match = _TOPIC_END_MARKER_RE.search(raw_body)
    if end_match:
        managed_part = raw_body[: end_match.start()]
        post_managed = raw_body[end_match.end() :]
    else:
        managed_part = raw_body

    body = _strip_html_comments(managed_part).strip()
    h1_match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
    headline = str(meta.get("title") or (h1_match.group(1).strip() if h1_match else md_path.stem))
    tab_title = str(meta.get("tab_title") or headline[:16])

    h2_map = dict(_split_h2_sections(body))

    # 识别参与对比的书籍（同时支持新版 books、旧版 sources 与 ## 来源书目）
    books_by_norm = {
        normalize_ignored_title(k).casefold(): bk
        for k, bk in books_by_title.items()
        if normalize_ignored_title(k)
    }
    book_names = _extract_topic_book_names(meta, h2_map.get("来源书目") or "")
    matched: list[dict[str, Any]] = []
    seen_book_ids: set[str] = set()
    for bn in book_names:
        bk = _match_book_by_name(bn, books_by_title, books_by_norm)
        if bk and bk["id"] not in seen_book_ids:
            matched.append(bk)
            seen_book_ids.add(bk["id"])
    if len(matched) < 2:
        for title_k, bk in books_by_title.items():
            if title_k in raw and bk["id"] not in seen_book_ids:
                matched.append(bk)
                seen_book_ids.add(bk["id"])
            if len(matched) >= 2:
                break
    if len(matched) < 2:
        return None

    preamble = re.split(r"^##\s+", body, maxsplit=1, flags=re.MULTILINE)[0]
    lead_paras = _extract_paragraphs(preamble, min_len=2)
    lead = str(meta.get("lead") or (lead_paras[0] if lead_paras else "")).strip()

    claims_block = h2_map.get("核心主张") or ""
    positions: list[dict[str, str]] = []
    pos_block = (
        h2_map.get("各书立场")
        or h2_map.get("两书立场")
        or h2_map.get("各自立场")
        or h2_map.get("多书立场")
        or ""
    )
    if pos_block:
        for label, rest in _split_h3_sections(pos_block):
            if not rest:
                continue
            q, q_src = _parse_quote_callout(rest)
            ps = _extract_paragraphs(rest)
            positions.append(
                {
                    "label": label.strip(),
                    "stance": ps[0] if ps else label.strip(),
                    "prose": " ".join(ps[1:]) if len(ps) > 1 else (ps[0] if ps else ""),
                    "quote": q,
                    "quote_source": q_src,
                }
            )
    if len(positions) < 2 and not claims_block:
        positions = [
            {
                "label": f"《{bk['title']}》· {bk['author']}",
                "stance": bk["one_liner"],
                "prose": bk["summary_paras"][0] if bk["summary_paras"] else bk["one_liner"],
                "quote": bk["highlights"][0]["quote"] if bk["highlights"] else "",
                "quote_source": bk["highlights"][0]["chapter"] if bk["highlights"] else "",
            }
            for bk in matched
        ]

    clashes: list[dict[str, str]] = []
    clash_block = (
        h2_map.get("分歧所在")
        or h2_map.get("核心分歧")
        or h2_map.get("仍需保持的张力")
        or ""
    )
    clash_h3 = _split_h3_sections(clash_block)
    if clash_h3:
        for ct, rest in clash_h3:
            if not rest:
                continue
            ps = _extract_paragraphs(rest, min_len=2)
            if ps:
                clashes.append(
                    {
                        "num": f"{len(clashes) + 1:02d}",
                        "title": re.sub(r"^\d+[\.、\s]+", "", ct.strip()),
                        "body": "\n\n".join(ps),
                    }
                )
    elif clash_block.strip():
        for para in _extract_paragraphs(clash_block, min_len=2):
            clashes.append(
                {
                    "num": f"{len(clashes) + 1:02d}",
                    "title": f"核心分歧 {len(clashes) + 1}",
                    "body": para,
                }
            )

    synth_block = h2_map.get("合起来看") or h2_map.get("综合判断") or ""
    synth_paras = _extract_paragraphs(synth_block, min_len=2)
    synthesis = "\n\n".join(synth_paras) if synth_paras else (lead or "将相关书目并置阅读，可更清晰地看清各自适用条件。")

    raw_citations: list[dict[str, str]] = []
    cite_block = _strip_html_comments(h2_map.get("原文引证") or h2_map.get("原文依据") or "")
    for line in cite_block.splitlines():
        s = line.strip().lstrip("-*").strip()
        if not s or s.startswith("<!--") or s == "---":
            continue
        s = re.sub(r"^\[\d+\]\s*", "", s)
        if len(s) >= 4:
            m_src = re.match(r"^(《[^》]+》)(?:\s*[·|]\s*(.+?))?[：:]\s*([“\"「].+)$", s)
            if not m_src:
                m_src = re.match(r"^(《[^》]+》)(?:\s*[·|]\s*([^：:“\"']+))?[：:]\s*(.+)$", s)
            if m_src:
                raw_citations.append(
                    {
                        "book": m_src.group(1).strip(),
                        "chapter": (m_src.group(2) or "").strip(),
                        "text": _strip_md_inline(m_src.group(3)),
                    }
                )
            elif len(s) > 10:
                raw_citations.append({"book": "", "chapter": "", "text": _strip_md_inline(s)})

    core_claims, citations = _build_claims_and_citations(claims_block, positions, raw_citations)

    lineage_block = (
        h2_map.get("理论脉络")
        or h2_map.get("思想脉络")
        or h2_map.get("演进脉络")
        or h2_map.get("发展脉络")
        or ""
    )
    lineage = _parse_lineage_block(lineage_block, books_by_title, extended_titles)
    supplements = _extract_topic_supplements(post_managed, h2_map)

    comp_themes = normalize_themes(meta.get("主题") or meta.get("themes"))
    category = _infer_topic_category(
        str(meta.get("category") or meta.get("分类") or ""),
        comp_themes,
        headline,
        tab_title,
    )
    comp_id = "cmp_" + hashlib.sha1(str(md_path.resolve()).encode("utf-8")).hexdigest()[:8]
    return {
        "id": comp_id,
        "tab_title": tab_title,
        "category": category,
        "book_a_id": matched[0]["id"],
        "book_b_id": matched[1]["id"],
        "book_ids": [bk["id"] for bk in matched],
        "themes": comp_themes,
        "headline": headline,
        "lead": lead,
        "lineage": lineage,
        "core_claims": core_claims,
        "positions": positions,
        "clashes": clashes,
        "synthesis": synthesis,
        "supplements": supplements,
        "user_notes": "\n\n".join(supplements),
        "citations": citations,
    }


def _parse_extended_books_md(
    md_path: Path,
    *,
    cache_dir: Path | None = None,
    fetch_online: bool = False,
) -> list[dict[str, Any]]:
    raw = md_path.read_text(encoding="utf-8", errors="ignore")
    _, body = _parse_frontmatter(raw)
    items: list[dict[str, Any]] = []
    for h2, content in _split_h2_sections(body):
        if not h2:
            continue
        title = _clean_title(h2)
        author = ""
        publisher = ""
        subtitle = _extract_subtitle(h2)
        against: list[str] = []
        challenges = ""
        reason = ""
        contrast_prose = ""
        douban = ""
        for line in content.splitlines():
            s = line.strip().lstrip("-").strip()
            if m := re.match(r"^(?:英文名|原名|副标题|外文名)[：:]\s*(.+)$", s):
                subtitle = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:作者)[：:]\s*(.+)$", s):
                author = m.group(1).strip()
            elif m := re.match(r"^(?:出版社)[：:]\s*(.+)$", s):
                publisher = m.group(1).strip()
            elif m := re.match(r"^(?:关联已读|对照|对照书目)[：:]\s*(.+)$", s):
                against = [x.strip() for x in re.split(r"[/、,，]", m.group(1)) if x.strip()]
            elif m := re.match(r"^(?:对比说明|思辨说明|核心对比)[：:]\s*(.+)$", s):
                contrast_prose = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:挑战的前提|它挑战的前提|检视的前提|它检视的前提)[：:]\s*(.+)$", s):
                challenges = _strip_md_inline(m.group(1))
            elif m := re.match(r"^(?:推荐理由|为什么值得一读|延伸阅读理由|思辨阅读理由|入选理由)[：:]\s*(.+)$", s):
                reason = _strip_md_inline(m.group(1))
            elif m := re.search(r"(https?://book\.douban\.com/subject/\d+/?)", s):
                douban = m.group(1)
        if not contrast_prose and not reason:
            ps = _extract_paragraphs(content)
            reason = ps[-1] if ps else ""
        final_contrast = _compose_contrast_prose(contrast_prose, challenges, reason, title)
        visual = resolve_book_visual(
            title,
            author,
            explicit_douban_url=douban,
            cache_dir=cache_dir,
            fetch_online=fetch_online,
        )
        items.append(
            {
                "title": title,
                "subtitle": subtitle,
                "author": author,
                "publisher": publisher,
                "against_books": against,
                "challenges": challenges or final_contrast,
                "reason": reason or final_contrast,
                "contrast_prose": final_contrast,
                **visual,
            }
        )
    return items


def build_gallery_from_vault(
    vault_dir: Path,
    *,
    cache_dir: Path | None = None,
    fetch_online: bool = False,
    ignored_books: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """直接扫描用户 Obsidian 阅读文件夹并组装阅读馆数据（按 ignored_books 隐藏书目，绝不修改原文件）。"""
    root = Path(vault_dir).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"未找到阅读笔记文件夹：{root}")

    norm_ignored = normalize_ignored_books(ignored_books)
    books: list[dict[str, Any]] = []
    md_files = sorted(
        [p for p in root.glob("*.md") if p.stem not in SKIP_BOOK_STEMS and not p.name.startswith(".")],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for md_path in md_files:
        parsed = _parse_single_book_md(md_path, root, cache_dir=cache_dir, fetch_online=fetch_online)
        if not parsed:
            continue
        if is_book_ignored(
            norm_ignored,
            external_id=parsed.get("external_book_id", ""),
            title=parsed.get("title", ""),
            title_clean=parsed.get("title", ""),
        ):
            continue
        books.append(parsed)

    # 按阅读时间从最新到最早倒序排列（无阅读日期的书排在末尾，按文件修改时间倒序）
    books.sort(
        key=lambda b: (
            1 if b.get("_sort_date") else 0,
            str(b.get("_sort_date") or ""),
            float(b.get("_file_mtime") or 0.0),
        ),
        reverse=True,
    )
    apply_adjacent_palette_spacing(books)
    books_by_title = {b["title"]: b for b in books}

    extended_books: list[dict[str, Any]] = []
    for ext_name in ("思辨书单.md", "延伸书单.md", "反向书单.md"):
        ext_file = root / ext_name
        if ext_file.is_file():
            extended_books = _parse_extended_books_md(ext_file, cache_dir=cache_dir, fetch_online=fetch_online)
            break

    extended_titles = {str(item.get("title") or "") for item in extended_books if item.get("title")}

    comparisons: list[dict[str, Any]] = []
    for sub_name in ("主题阅读", "主题对读", "对比视角", "跨书专题", "核心专题", "专题"):
        comp_dir = root / sub_name
        if comp_dir.is_dir():
            for fp in sorted(comp_dir.glob("*.md")):
                comp = _parse_comparison_md(fp, books_by_title, extended_titles)
                if comp:
                    comparisons.append(comp)

    # 将主题对读反链至对应书目
    for comp in comparisons:
        comp_book_ids = set(comp.get("book_ids") or [comp["book_a_id"], comp["book_b_id"]])
        for bk in books:
            if bk["id"] in comp_book_ids and not bk["related_comparison_id"]:
                bk["related_comparison_id"] = comp["id"]

    themes_summary = _aggregate_themes(books, comparisons)

    return {
        "source_mode": "vault",
        "source_label": f"{root.parent.name} / {root.name}" if root.parent.name else root.name,
        "vault_dir": str(root),
        "books": books,
        "themes": themes_summary,
        "comparisons": comparisons,
        "extended_books": extended_books,
        "ignored_books": norm_ignored,
    }


def _build_repo_topic_lineage(
    question: str,
    books_by_title: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """为经典主题对读补充按时间与问题演进的理论脉络节点。"""
    if any(k in question for k in ("护城河", "赔率", "复利")):
        munger = books_by_title.get("穷查理宝典")
        marks = books_by_title.get("投资最重要的事")
        return [
            {
                "era": "1934–1949",
                "stage": "经典起点",
                "title": "《证券分析》",
                "author": "本杰明·格雷厄姆",
                "kind": "classic",
                "book_id": None,
                "extended_title": None,
                "relation": "起点",
                "parent": "",
                "branch": "价值投资",
                "summary": "确立安全边际与清算折价（烟蒂股）原则，将证券投资从情绪博弈拉回资产底价测算。",
            },
            {
                "era": "1970s–2000s",
                "stage": "复利转向",
                "title": "《穷查理宝典》",
                "author": "查理·芒格",
                "kind": "read" if munger else "classic",
                "book_id": munger["id"] if munger else None,
                "extended_title": None,
                "relation": "修正",
                "parent": "《证券分析》",
                "branch": "护城河复利",
                "summary": "突破单纯捡便宜货，主张以合理价格买进高资本回报率的护城河企业，靠长期复利与思维清单减少误判。",
            },
            {
                "era": "1990s–2010s",
                "stage": "周期校准",
                "title": "《投资最重要的事》",
                "author": "霍华德·马克斯",
                "kind": "read" if marks else "classic",
                "book_id": marks["id"] if marks else None,
                "extended_title": None,
                "relation": "并行路线",
                "parent": "《证券分析》",
                "branch": "周期预期差",
                "summary": "引入第二层思维与市场周期钟摆，指出优质公司若在一致乐观时高价买入同样会透支回报。",
            },
            {
                "era": "1973 / 2012",
                "stage": "反方观点",
                "title": "《漫步华尔街》与《反脆弱》",
                "author": "马尔基尔 / 塔勒布",
                "kind": "extended",
                "book_id": None,
                "extended_title": "反脆弱",
                "relation": "反方观点",
                "parent": "《穷查理宝典》",
                "branch": "有效市场与尾部风险",
                "summary": "分别从有效市场假说与尾部黑天鹅视角质疑主动选股前提，提醒警惕历史模型失效与过度集中。",
            },
        ]

    if any(k in question for k in ("筛选", "自治", "自由")):
        semco = books_by_title.get("塞氏企业")
        netflix = books_by_title.get("不拘一格")
        return [
            {
                "era": "1911–1960s",
                "stage": "经典起点",
                "title": "科学管理与科层制",
                "author": "泰勒 / 韦伯",
                "kind": "classic",
                "book_id": None,
                "extended_title": None,
                "relation": "起点",
                "parent": "",
                "branch": "传统管理",
                "summary": "通过标准化流程、层级汇报与严密分工追求规模效率，将关键判断权集中在管理层。",
            },
            {
                "era": "1983",
                "stage": "管理基准",
                "title": "《格鲁夫给经理人的第一课》",
                "author": "安迪·格鲁夫",
                "kind": "extended",
                "book_id": None,
                "extended_title": "格鲁夫给经理人的第一课",
                "relation": "继承",
                "parent": "科学管理与科层制",
                "branch": "现代管理杠杆",
                "summary": "以产出衡量、目标对齐与中层教练职责建立现代硅谷管理基准，为授权划出可度量的管理杠杆。",
            },
            {
                "era": "1980s–1990s",
                "stage": "制度放权",
                "title": "《塞氏企业》",
                "author": "里卡多·塞姆勒",
                "kind": "read" if semco else "classic",
                "book_id": semco["id"] if semco else None,
                "extended_title": None,
                "relation": "修正",
                "parent": "《格鲁夫给经理人的第一课》",
                "branch": "透明培养自治",
                "summary": "在传统制造业打破层级审批，靠全面财务公开与一线财报培训，把普通员工培养为自治经营者。",
            },
            {
                "era": "2000s–2020s",
                "stage": "人才筛选",
                "title": "《不拘一格》",
                "author": "里德·哈斯廷斯",
                "kind": "read" if netflix else "classic",
                "book_id": netflix["id"] if netflix else None,
                "extended_title": None,
                "relation": "并行路线",
                "parent": "《格鲁夫给经理人的第一课》",
                "branch": "高人才密度筛选",
                "summary": "同样取消休假与报销审批，将制度前提转向极高人才密度与留任测试，靠顶薪严选降低流程成本。",
            },
        ]
    return []


def build_gallery_from_repo(
    repo: LibraryRepository,
    *,
    cache_dir: Path | None = None,
    fetch_online: bool = False,
    source_label: str = "本地书库",
    vault_dir: str = "",
    ignored_books: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """将本地 SQLite 书库（含开箱演示数据）转换为统一极简阅读馆数据结构。"""
    norm_ignored = normalize_ignored_books(ignored_books)
    raw_books = repo.list_books()
    books: list[dict[str, Any]] = []
    books_by_id: dict[str, dict[str, Any]] = {}

    for summary in raw_books:
        detail = repo.get_book(summary["id"])
        if not detail:
            continue
        raw_author = str(detail.get("author") or "").strip()
        stored_clean = str(detail.get("title_clean") or "").strip()
        raw_book_title = str(detail.get("title") or "").strip()
        title_clean = (
            strip_redundant_author_from_title(stored_clean, raw_author)
            if stored_clean
            else _clean_title(raw_book_title, author=raw_author)
        )
        ext_book_id = str(detail.get("external_book_id") or "")
        if is_book_ignored(
            norm_ignored,
            external_id=ext_book_id,
            title=raw_book_title,
            title_clean=title_clean,
        ):
            continue
        subtitle = _extract_subtitle(raw_book_title)
        author = raw_author
        translator = str(detail.get("translator") or "")
        if translator and not translator.endswith("译"):
            translator = f"{translator} 译"
        publisher = str(detail.get("publisher") or "").strip()
        pub_time = str(detail.get("publish_time") or "").strip()
        pub_str = f"{publisher} · {pub_time}" if publisher and pub_time else (publisher or pub_time)

        evidence = [e for e in (detail.get("evidence") or []) if e.get("kind") != "crowd_highlight"]
        ev_by_id = {e["id"]: e for e in evidence}
        threads = detail.get("threads") or []

        # 按书籍目录顺序（章节序号 -> 段内偏移 -> 创建时间）排列个人划线，全书点评放在末尾
        chapter_rank: dict[str, int] = {}
        for idx_ch, ch in enumerate(detail.get("chapters") or []):
            rank = int(ch.get("chapter_idx") or idx_ch)
            if ch.get("id"):
                chapter_rank[str(ch["id"])] = rank
            if ch.get("title"):
                chapter_rank[str(ch["title"]).strip()] = rank

        def _ev_sort_key(e: dict[str, Any]) -> tuple[int, int, str]:
            ch_title = str(e.get("chapter_title") or "").strip()
            has_quote = bool(str(e.get("quote_text") or "").strip())
            if not has_quote or ch_title in ("全书点评", "全书或未定位内容"):
                return (999999, 0, str(e.get("created_at") or ""))
            rank = chapter_rank.get(str(e.get("chapter_id") or ""), chapter_rank.get(ch_title, 900000))
            loc = str(e.get("location") or "")
            m_pos = re.match(r"^(\d+)", loc)
            pos = int(m_pos.group(1)) if m_pos else 0
            return (rank, pos, str(e.get("created_at") or ""))

        evidence_sorted = sorted(evidence, key=_ev_sort_key)

        # 提取最近划线时间作阅读排序依据，并输出标准化的 year / year_month 字段
        dates = sorted([str(e.get("created_at") or "") for e in evidence if e.get("created_at")])
        raw_date_str = dates[-1] if dates else str((detail.get("metadata") or {}).get("read_date") or "")
        year, year_month, read_date = _parse_date_fields(raw_date_str, fallback_label="近期阅读")
        sort_date = _extract_read_sort_key(raw_date_str)
        book_themes = normalize_themes(
            detail.get("themes")
            if detail.get("themes") is not None
            else (detail.get("metadata") or {}).get("themes")
        )
        research_md = str(
            detail.get("research_markdown")
            or (detail.get("metadata") or {}).get("research_markdown")
            or ""
        ).strip()

        custom_overview_paras = [
            p.strip() for p in str(detail.get("overview_markdown") or "").split("\n\n") if p.strip()
        ]
        intro_paras = [p.strip() for p in str(detail.get("intro") or "").splitlines() if p.strip()]
        overview_paras = custom_overview_paras if custom_overview_paras else intro_paras

        sections: list[dict[str, Any]] = []
        for th in threads:
            quote = ""
            quote_src = ""
            for eid in th.get("evidence_ids") or []:
                ev = ev_by_id.get(eid)
                if ev and ev.get("quote_text"):
                    quote = str(ev["quote_text"]).strip()
                    ch_t = str(ev.get("chapter_title") or "").strip()
                    loc_t = str(ev.get("location") or "").strip()
                    quote_src = ch_t or (loc_t if not re.fullmatch(r"\d+(?:-\d+)?", loc_t) else "")
                    break
            paras = [
                _strip_md_inline(p)
                for p in str(th.get("prose_markdown") or "").split("\n\n")
                if p.strip()
            ]
            sections.append(
                {
                    "title": str(th.get("title") or ""),
                    "quote": quote,
                    "quote_source": quote_src,
                    "paragraphs": paras,
                }
            )

        highlights = [
            {
                "chapter": str(e.get("chapter_title") or ("全书点评" if not e.get("quote_text") else "原文摘录")),
                "quote": str(e.get("quote_text") or "").strip(),
                "thought": str(e.get("thought_text") or "").strip(),
            }
            for e in evidence_sorted
            if (e.get("quote_text") or "").strip() or (e.get("thought_text") or "").strip()
        ]

        visual = resolve_book_visual(
            title_clean,
            author,
            explicit_cover_url=str(detail.get("cover_url") or ""),
            fallback_titles=[t for t in (stored_clean, raw_book_title) if t and t != title_clean],
            cache_dir=cache_dir,
            fetch_online=fetch_online,
            include_hue_meta=True,
        )
        cached_book_intro = str(visual.pop("_cached_book_intro", "") or "").strip()

        # 书架卡片说明固定为两行客观书目简介：显式卡片简介 -> 清洗后出版简介 -> 在线缓存简介 -> 客观全书回顾（绝不用个人划线摘录或“目前的划线”等过程说明）
        meta_obj = detail.get("metadata") or {}
        explicit_card_summary = str(
            meta_obj.get("card_summary") or meta_obj.get("book_intro") or ""
        ).strip()
        one_liner = ""
        if explicit_card_summary:
            one_liner = _trim_one_liner(_strip_md_inline(explicit_card_summary))
        if not one_liner and intro_paras:
            one_liner = _extract_meaningful_one_liner(
                intro_paras,
                is_publisher_intro=True,
                allow_fallback=False,
                skip_process_notes=True,
            )
        if not one_liner and cached_book_intro:
            one_liner = _extract_meaningful_one_liner(
                [p.strip() for p in cached_book_intro.splitlines() if p.strip()],
                is_publisher_intro=True,
                allow_fallback=False,
                skip_process_notes=True,
            )
        if not one_liner and custom_overview_paras:
            one_liner = _extract_meaningful_one_liner(
                custom_overview_paras,
                is_publisher_intro=False,
                allow_fallback=False,
                skip_process_notes=True,
            )
        if not one_liner and detail.get("conclusion_markdown"):
            concl_paras = [p.strip() for p in str(detail["conclusion_markdown"]).split("\n\n") if p.strip()]
            one_liner = _extract_meaningful_one_liner(
                concl_paras,
                is_publisher_intro=False,
                allow_fallback=False,
                skip_process_notes=True,
            )

        src_platform = str(detail.get("source_platform") or "")
        src_display = (
            f"微信读书 · {title_clean}"
            if src_platform == "weread_api" and source_label != "示例书房"
            else f"{source_label} / {title_clean}.md"
        )

        item = {
            "id": detail["id"],
            "external_book_id": ext_book_id,
            "title": title_clean,
            "subtitle": subtitle,
            "author": author,
            "translator": translator,
            "publisher": pub_str,
            "source_file": src_display,
            "highlight_count": len(highlights),
            "note_count": len(sections),
            "read_date": read_date,
            "year": year,
            "year_month": year_month,
            "_sort_date": sort_date,
            "themes": book_themes,
            "research_markdown": research_md,
            "one_liner": one_liner,
            "related_comparison_id": None,
            "summary_paras": [_strip_md_inline(p) for p in overview_paras],
            "sections": sections,
            "highlights": highlights,
            **visual,
        }
        books.append(item)
        books_by_id[item["id"]] = item

    # 按阅读时间从最新到最早倒序排列（无阅读日期的书排在末尾，同时间按划线与成稿数稳定次序），再执行相邻同色系层次微调
    books.sort(
        key=lambda b: (
            1 if b.get("_sort_date") else 0,
            str(b.get("_sort_date") or ""),
            int(b.get("highlight_count") or 0),
            int(b.get("note_count") or 0),
        ),
        reverse=True,
    )
    apply_adjacent_palette_spacing(books)

    # 先从最近一次思想体检提取思辨书单，以便在脉络节点中自动关联思辨书单条目
    extended_books: list[dict[str, Any]] = []
    checkups = repo.list_annual_checkups()
    if checkups:
        anti_list = (checkups[0].get("report") or {}).get("anti_echo_reading_list") or []
        for item in anti_list:
            raw_title = str(item.get("title") or "")
            # 统一使用中文通行版书名（原名作为副标题保留）
            raw_sub = str(item.get("subtitle") or "").strip()
            if raw_sub.startswith("原名 "):
                raw_sub = re.sub(r"^原名\s+", "", raw_sub).split("·")[0].strip()
            if raw_title in {"高产出管理", "格鲁夫给经理人的第一课"}:
                display_title = "格鲁夫给经理人的第一课"
                subtitle = raw_sub or "High Output Management"
                against = ["《塞氏企业》", "《不拘一格》"]
            elif raw_title == "反脆弱":
                display_title = "反脆弱"
                subtitle = raw_sub if (raw_sub and raw_sub != "从不确定性中获益") else "Antifragile: Things That Gain from Disorder"
                against = ["《穷查理宝典》", "《投资最重要的事》"]
            elif raw_title == "漫步华尔街":
                display_title = "漫步华尔街"
                subtitle = raw_sub if (raw_sub and raw_sub != "指数投资与有效市场经典") else "A Random Walk Down Wall Street"
                against = ["《穷查理宝典》", "《投资最重要的事》"]
            else:
                display_title = _clean_title(raw_title)
                subtitle = raw_sub or _extract_subtitle(raw_title)
                against = []

            author = str(item.get("author") or "")
            visual = resolve_book_visual(
                display_title,
                author,
                cache_dir=cache_dir,
                fetch_online=fetch_online,
            )
            chal_text = str(item.get("challenges_assumption") or "")
            why_text = str(item.get("why_recommended") or "")
            contrast_text = _compose_contrast_prose(
                str(item.get("contrast_prose") or ""),
                chal_text,
                why_text,
                display_title,
            )
            extended_books.append(
                {
                    "title": display_title,
                    "subtitle": subtitle,
                    "author": author,
                    "publisher": str(item.get("publisher") or "").strip(),
                    "against_books": item.get("against_books") or against,
                    "challenges": chal_text,
                    "reason": why_text,
                    "contrast_prose": contrast_text,
                    **visual,
                }
            )

    extended_titles = {ext["title"] for ext in extended_books if ext.get("title")}

    # 将已整理的跨书圆桌记录转换为主题阅读长文（含思想脉络）
    books_by_title = {b["title"]: b for b in books}
    comparisons: list[dict[str, Any]] = []
    for rt in repo.list_roundtables():
        p_ids = [bid for bid in (rt.get("participant_book_ids") or []) if bid in books_by_id]
        if len(p_ids) < 2:
            continue
        book_a_id, book_b_id = p_ids[0], p_ids[1]
        question = str(rt.get("question") or "")
        ev_pack = rt.get("evidence_pack") or {}
        if ev_pack.get("tab_title"):
            tab_title = str(ev_pack["tab_title"]).strip()
        elif "护城河" in question or "赔率" in question or "复利" in question:
            tab_title = "护城河复利 × 周期预期差"
        elif "筛选" in question or "自治" in question or "自由" in question:
            tab_title = "透明培养 × 高人才筛选"
        else:
            tab_title = f"{books_by_id[book_a_id]['title']} × {books_by_id[book_b_id]['title']}"

        ev_index = ev_pack.get("evidence_index") or {}
        rounds = rt.get("rounds") or []
        r1 = rounds[0].get("speeches", []) if len(rounds) > 0 else []
        r2 = rounds[1].get("speeches", []) if len(rounds) > 1 else []
        r3 = rounds[2].get("speeches", []) if len(rounds) > 2 else []

        positions = []
        for sp in r1:
            quote = ""
            quote_src = ""
            for h in sp.get("cited_handles") or []:
                ev = ev_index.get(h)
                if ev and ev.get("quote_text"):
                    quote = str(ev["quote_text"])
                    quote_src = str(ev.get("chapter_title") or "")
                    break
            positions.append(
                {
                    "label": str(sp.get("speaker") or ""),
                    "stance": str(sp.get("stance") or ""),
                    "prose": _strip_md_inline(str(sp.get("content") or "")),
                    "quote": quote,
                    "quote_source": quote_src,
                }
            )

        clashes = [
            {
                "num": f"{idx:02d}",
                "title": str(sp.get("stance") or sp.get("speaker") or ""),
                "body": _strip_md_inline(str(sp.get("content") or "")),
            }
            for idx, sp in enumerate(r2, start=1)
        ]

        synthesis = ""
        if r3:
            synthesis = _strip_md_inline(str(r3[0].get("content") or ""))
        elif rt.get("synthesis_markdown"):
            synthesis = _strip_md_inline(str(rt["synthesis_markdown"]))

        handle_to_num: dict[str, int] = {}
        explicit_cites = ev_pack.get("citations")
        raw_citations: list[dict[str, Any]] = []
        if isinstance(explicit_cites, list) and explicit_cites:
            for ci in explicit_cites:
                if isinstance(ci, dict) and ci.get("text"):
                    raw_citations.append(
                        {
                            "id": ci.get("id"),
                            "book": str(ci.get("book") or ""),
                            "chapter": str(ci.get("chapter") or ""),
                            "text": str(ci.get("text") or ""),
                        }
                    )
        else:
            for h_key, ev in ev_index.items():
                if ev.get("quote_text"):
                    handle_to_num[str(h_key)] = len(raw_citations) + 1
                    raw_citations.append(
                        {
                            "book": f"《{_clean_title(str(ev.get('book_title') or ''))}》",
                            "chapter": str(ev.get("chapter_title") or ""),
                            "text": str(ev.get("quote_text") or ""),
                        }
                    )

        def _replace_handles(text: str) -> str:
            if not text or not handle_to_num:
                return text
            return re.sub(
                r"\s*\[(E-\d+)\]",
                lambda m: f"[{handle_to_num[m.group(1)]}]" if m.group(1) in handle_to_num else m.group(0),
                text,
            )

        explicit_claims = ev_pack.get("core_claims")
        if isinstance(explicit_claims, list) and explicit_claims:
            _, citations = _build_claims_and_citations("", [], raw_citations)
            core_claims = []
            for item in explicit_claims:
                if not isinstance(item, dict):
                    continue
                c_title = str(item.get("title") or item.get("heading") or "").strip()
                if isinstance(item.get("paragraphs"), list):
                    c_body = "\n\n".join(
                        _replace_handles(_strip_md_inline(str(p)))
                        for p in item["paragraphs"]
                        if str(p).strip()
                    )
                else:
                    c_body = _replace_handles(str(item.get("body") or "").strip())
                c_ids = [int(x) for x in (item.get("cite_ids") or []) if isinstance(x, int) and x > 0]
                for m in re.finditer(r"\{\{(\d+)\}\}|\[(\d+)\]", c_body):
                    num = int(m.group(1) or m.group(2))
                    if 1 <= num <= len(citations) and num not in c_ids:
                        c_ids.append(num)
                if c_title or c_body:
                    core_claims.append({"title": c_title, "body": c_body, "cite_ids": c_ids})
        else:
            for pos in positions:
                pos["prose"] = _replace_handles(pos.get("prose", ""))
            core_claims, citations = _build_claims_and_citations("", positions, raw_citations)

        explicit_clashes = ev_pack.get("clashes")
        if isinstance(explicit_clashes, list) and explicit_clashes:
            clashes = []
            for idx, item in enumerate(explicit_clashes, start=1):
                if not isinstance(item, dict):
                    continue
                cl_title = str(item.get("title") or item.get("heading") or "").strip()
                if isinstance(item.get("paragraphs"), list):
                    cl_body = "\n\n".join(
                        _replace_handles(_strip_md_inline(str(p)))
                        for p in item["paragraphs"]
                        if str(p).strip()
                    )
                else:
                    cl_body = _replace_handles(str(item.get("body") or "").strip())
                if cl_title or cl_body:
                    clashes.append({"num": f"{idx:02d}", "title": cl_title, "body": cl_body})
        else:
            for cl in clashes:
                cl["body"] = _replace_handles(cl.get("body", ""))

        explicit_synth = ev_pack.get("synthesis")
        if isinstance(explicit_synth, list) and explicit_synth:
            synthesis = "\n\n".join(
                _replace_handles(_strip_md_inline(str(p))) for p in explicit_synth if str(p).strip()
            )
        elif isinstance(explicit_synth, str) and explicit_synth.strip():
            synthesis = _replace_handles(explicit_synth.strip())
        else:
            synthesis = _replace_handles(synthesis)

        raw_custom_lineage = ev_pack.get("lineage")
        if isinstance(raw_custom_lineage, list) and raw_custom_lineage:
            lineage: list[dict[str, Any]] = []
            for raw_node in raw_custom_lineage:
                if not isinstance(raw_node, dict):
                    continue
                t_raw = str(raw_node.get("title") or "").strip()
                t_clean = _clean_title(t_raw)
                matched_bk = books_by_title.get(t_clean)
                if not matched_bk:
                    for bk_t, bk_o in books_by_title.items():
                        if bk_t and bk_t in t_raw:
                            matched_bk = bk_o
                            break
                n_kind = str(raw_node.get("kind") or "classic")
                n_book_id = raw_node.get("book_id")
                n_ext = raw_node.get("extended_title")
                if matched_bk:
                    n_kind = "read"
                    n_book_id = matched_bk["id"]
                elif t_clean in extended_titles or any(et in t_raw for et in extended_titles):
                    n_kind = "extended"
                    n_ext = n_ext or next((et for et in extended_titles if et == t_clean or et in t_raw), t_clean)
                lineage.append(
                    {
                        "era": str(raw_node.get("era") or ""),
                        "stage": _normalize_lineage_relation(str(raw_node.get("stage") or raw_node.get("relation") or "")),
                        "title": t_raw,
                        "author": str(raw_node.get("author") or (matched_bk.get("author") if matched_bk else "")),
                        "kind": n_kind,
                        "book_id": n_book_id,
                        "extended_title": n_ext,
                        "relation": _normalize_lineage_relation(str(raw_node.get("relation") or "")),
                        "parent": str(raw_node.get("parent") or ""),
                        "branch": str(raw_node.get("branch") or ""),
                        "summary": str(raw_node.get("summary") or ""),
                    }
                )
        else:
            lineage = _build_repo_topic_lineage(question, books_by_title)

        default_lead = (
            f"将《{books_by_id[book_a_id]['title']}》与《{books_by_id[book_b_id]['title']}》放在同一脉络与书桌上对读，"
            "先厘清思想演进的来龙去脉，再看清各自的前提差异与适用边界。"
        )
        comp_themes = normalize_themes(ev_pack.get("themes"))
        category = _infer_topic_category(
            str(ev_pack.get("category") or ""),
            comp_themes,
            question,
            tab_title,
        )
        comp = {
            "id": rt["id"],
            "tab_title": tab_title,
            "category": category,
            "book_a_id": book_a_id,
            "book_b_id": book_b_id,
            "book_ids": p_ids,
            "themes": comp_themes,
            "headline": question,
            "lead": str(ev_pack.get("lead") or default_lead),
            "lineage": lineage,
            "core_claims": core_claims,
            "positions": positions,
            "clashes": clashes,
            "synthesis": synthesis,
            "citations": citations,
        }
        comparisons.append(comp)
        for bid in p_ids:
            if not books_by_id[bid]["related_comparison_id"]:
                books_by_id[bid]["related_comparison_id"] = comp["id"]

    themes_summary = _aggregate_themes(books, comparisons)

    return {
        "source_mode": "library",
        "source_label": source_label,
        "vault_dir": vault_dir,
        "books": books,
        "themes": themes_summary,
        "comparisons": comparisons,
        "extended_books": extended_books,
        "ignored_books": norm_ignored,
    }
