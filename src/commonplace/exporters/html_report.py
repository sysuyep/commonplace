"""杂志级离线单页 HTML 报告导出器（单书笔记 / 多书圆桌 / 年度阅读思想体检）。

设计遵循人文纸墨质感与编辑部排版：
- 衬线宋体主字体 + 克制无衬线辅助标签 + 等宽数字（tabular-nums）
- 严守红线：零单边加粗彩条、零多层卡片嵌套、零表情符号、零大面积深黑底
- 桌面 1440px / 窄屏 900px / 手机 390px 零横向溢出 + 打印分页样式
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from ..models import ExportPreview, ExportResult
from .base import CONTEXT_LEVEL_LABELS, extract_research_markdown, safe_filename

EDITORIAL_CSS = """
:root {
  --paper: #f1f3f6;
  --paper-alt: #f5f7fa;
  --surface: #ffffff;
  --ink: #171c26;
  --ink-secondary: #495264;
  --ink-muted: #6f7a8c;
  --hairline: #dde3ec;
  --accent: #1d4e89;
  --accent-soft: #eaf1fa;
  --sage: #1c6254;
  --sage-soft: #e9f4f0;
  --serif: "Noto Serif SC", "Source Han Serif SC", "Songti SC", "STSong", Georgia, serif;
  --sans: "Noto Sans SC", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--sans);
  line-height: 1.75;
  -webkit-font-smoothing: antialiased;
  overflow-x: hidden;
}
.page {
  max-width: 880px;
  margin: 28px auto 48px;
  padding: 40px 44px 64px;
  background: var(--surface);
  border: 1px solid var(--hairline);
  border-radius: 18px;
  box-shadow: 0 2px 10px rgba(23, 28, 38, 0.04);
}
.masthead {
  border-bottom: 1px solid var(--hairline);
  padding-bottom: 24px;
  margin-bottom: 28px;
}
.kicker {
  display: inline-block;
  font-size: 12px;
  letter-spacing: 0.08em;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 3px 10px;
  border-radius: 999px;
  margin-bottom: 12px;
}
h1 {
  margin: 0 0 12px;
  font-family: var(--serif);
  font-size: clamp(28px, 4vw, 38px);
  font-weight: 700;
  line-height: 1.28;
  color: var(--ink);
}
.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
  font-size: 13px;
  color: var(--ink-secondary);
  font-variant-numeric: tabular-nums;
}
.toc {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
  padding: 14px 18px;
  background: var(--paper-alt);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  margin-bottom: 32px;
  font-size: 13px;
}
.toc a {
  color: var(--ink-secondary);
  text-decoration: none;
}
.toc a:hover { color: var(--accent); text-decoration: underline; }
section {
  margin-bottom: 40px;
}
h2 {
  font-family: var(--serif);
  font-size: 22px;
  font-weight: 700;
  margin: 0 0 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--hairline);
}
h3 {
  font-family: var(--serif);
  font-size: 18px;
  font-weight: 700;
  margin: 26px 0 12px;
  color: var(--ink);
}
p {
  margin: 0 0 14px;
  font-family: var(--serif);
  font-size: 16px;
  color: var(--ink);
}
.quote-box {
  background: var(--paper-alt);
  border: 1px solid var(--hairline);
  border-radius: 8px;
  padding: 14px 18px;
  margin: 12px 0 16px;
}
.quote-label {
  font-family: var(--sans);
  font-size: 12px;
  color: var(--ink-muted);
  margin-bottom: 6px;
}
.quote-text {
  font-family: var(--serif);
  font-size: 15px;
  color: var(--ink);
  margin: 0;
}
.tension-note {
  background: var(--paper-alt);
  border: 1px solid var(--hairline);
  border-radius: 8px;
  padding: 12px 16px;
  margin: 12px 0 18px;
  font-size: 14px;
  color: var(--ink-secondary);
}
.metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 28px;
}
.metric {
  background: var(--surface);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 14px 16px;
}
.metric-val {
  font-family: var(--serif);
  font-size: 26px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}
.metric-label {
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 4px;
}
.panel {
  background: var(--surface);
  border: 1px solid var(--hairline);
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 16px;
}
.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  padding-bottom: 10px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--hairline);
}
.badge {
  display: inline-block;
  font-size: 12px;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--sage-soft);
  color: var(--sage);
  font-family: var(--sans);
}
.badge-warm {
  background: var(--accent-soft);
  color: var(--accent);
}
.table-wrap {
  width: 100%;
  overflow-x: auto;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}
th, td {
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--hairline);
  vertical-align: top;
}
th {
  color: var(--ink-muted);
  font-weight: 600;
  background: var(--paper-alt);
}
details {
  border: 1px solid var(--hairline);
  border-radius: 8px;
  background: var(--surface);
  padding: 10px 14px;
  margin-bottom: 10px;
}
summary {
  cursor: pointer;
  font-weight: 600;
  font-size: 14px;
  color: var(--ink);
}
.ev-list {
  margin: 12px 0 0;
  padding-left: 18px;
}
.ev-list li {
  margin-bottom: 10px;
  font-family: var(--serif);
  font-size: 14.5px;
}
.thought-inline {
  margin-top: 4px;
  font-family: var(--sans);
  font-size: 13px;
  color: var(--ink-secondary);
}
.footer {
  margin-top: 48px;
  padding-top: 16px;
  border-top: 1px solid var(--hairline);
  font-size: 12px;
  color: var(--ink-muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}
@media (max-width: 720px) {
  .page { margin: 0; border: 0; border-radius: 0; box-shadow: none; padding: 24px 16px 48px; }
  .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media print {
  body { background: #ffffff; }
  .page { max-width: 100%; margin: 0; border: 0; border-radius: 0; box-shadow: none; padding: 0; }
  .toc { display: none; }
  .panel, .quote-box { break-inside: avoid; }
}
"""


def _paragraphs_html(text: str) -> str:
    paras = [p.strip() for p in str(text or "").split("\n\n") if p.strip()]
    return "\n".join(f"<p>{escape(p)}</p>" for p in paras)


def render_book_html_report(book: dict[str, Any], *, topics: list[dict[str, Any]] | None = None) -> str:
    ctx_level = str(book.get("context_level") or "L1")
    evidence_by_id = {e["id"]: e for e in (book.get("evidence") or [])}
    threads = book.get("threads") or []
    personal_ev = [e for e in (book.get("evidence") or []) if e.get("kind") != "crowd_highlight"]

    threads_html: list[str] = []
    for t in threads:
        quotes_html = []
        for ev_id in t.get("evidence_ids") or []:
            ev = evidence_by_id.get(ev_id)
            if ev and ev.get("quote_text"):
                quotes_html.append(
                    "<div class=\"quote-box\">"
                    f"<div class=\"quote-label\">原文｜{escape(str(ev.get('chapter_title') or '摘录'))}</div>"
                    f"<p class=\"quote-text\">{escape(str(ev['quote_text']))}</p>"
                    "</div>"
                )
        tension_html = (
            f"<div class=\"tension-note\"><strong>仍需保持的边界：</strong>{escape(str(t['open_tension']))}</div>"
            if t.get("open_tension")
            else ""
        )
        threads_html.append(
            f"<h3>{int(t.get('order_no') or 1):02d}. {escape(str(t['title']))}</h3>"
            f"{''.join(quotes_html)}"
            f"{_paragraphs_html(t.get('prose_markdown') or '')}"
            f"{tension_html}"
        )

    # 章节折叠原文索引
    by_chapter: dict[str, list[dict[str, Any]]] = {}
    for ev in personal_ev:
        ch = str(ev.get("chapter_title") or "未分章节")
        by_chapter.setdefault(ch, []).append(ev)

    details_html = []
    for ch, items in by_chapter.items():
        li_items = []
        for item in items:
            thought_block = (
                f"<div class=\"thought-inline\">个人想法：{escape(str(item['thought_text']))}</div>"
                if item.get("thought_text")
                else ""
            )
            li_items.append(f"<li>{escape(str(item.get('quote_text') or ''))}{thought_block}</li>")
        details_html.append(
            f"<details><summary>{escape(ch)}（{len(items)} 条）</summary>"
            f"<ul class=\"ev-list\">{''.join(li_items)}</ul></details>"
        )

    research_md = extract_research_markdown(book)
    research_toc = '<a href="#research">延展研究</a>' if research_md else ""
    research_section = (
        f'<section id="research"><h2>延展研究</h2>{_paragraphs_html(research_md)}</section>'
        if research_md
        else ""
    )

    topics_section = ""
    related_topics = [t for t in (topics or []) if book["id"] in (t.get("source_book_ids") or [])]
    if related_topics:
        items_html = "".join(
            f"<div class=\"panel\"><div class=\"panel-head\"><strong>{escape(t['title'])}</strong><span class=\"badge\">跨书专题</span></div>"
            f"<p>{escape(t.get('summary') or '')}</p></div>"
            for t in related_topics
        )
        topics_section = f"<section id=\"topics\"><h2>关联跨书专题</h2>{items_html}</section>"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escape(book['title'])} · 深度阅读报告</title>
  <style>{EDITORIAL_CSS}</style>
</head>
<body>
  <main class="page">
    <header class="masthead">
      <span class="kicker">Commonplace 深度阅读档案</span>
      <h1>{escape(book['title'])}</h1>
      <div class="meta-row">
        {f'<span>作者：{escape(str(book.get("author") or "").strip())}</span>' if str(book.get("author") or "").strip() else ''}
        <span>来源：{escape(book.get('source_platform') or 'universal')}</span>
        <span>语境：{escape(CONTEXT_LEVEL_LABELS.get(ctx_level, ctx_level))}</span>
        <span>个人记录：{len(personal_ev)} 条</span>
      </div>
    </header>

    <nav class="toc" aria-label="目录导航">
      <a href="#overview">全书回顾</a>
      <a href="#threads">重点内容与思考</a>
      {research_toc}
      <a href="#conclusion">当前综合</a>
      <a href="#index">原文索引</a>
    </nav>

    <section id="overview">
      <h2>全书回顾</h2>
      {_paragraphs_html(book.get('overview_markdown') or f"本报告整理自《{book['title']}》的 {len(personal_ev)} 条个人阅读记录。")}
    </section>

    <section id="threads">
      <h2>重点内容与思考</h2>
      {''.join(threads_html) or '<p>完成细读讨论后，将在此生成跨章节思考主线。</p>'}
    </section>

    {research_section}

    <section id="conclusion">
      <h2>当前综合</h2>
      {_paragraphs_html(book.get('conclusion_markdown') or '阶段性综合将在完成重点议题讨论后自动凝练。')}
    </section>

    {topics_section}

    <section id="index">
      <h2>原文索引</h2>
      {''.join(details_html) or '<p>暂无个人划线记录。</p>'}
    </section>

    <footer class="footer">
      <span>由 Commonplace 本地生成，可离线阅读与打印</span>
      <span>证据级别：{escape(ctx_level)}</span>
    </footer>
  </main>
</body>
</html>
"""


def render_annual_checkup_html(checkup: dict[str, Any]) -> str:
    """将年度阅读思想体检与新年反向书单渲染为杂志级离线单页 HTML 报告。"""
    report = checkup.get("report") or {}
    themes = report.get("core_themes") or []
    shifts = report.get("cognitive_shifts") or []
    conflicts = report.get("internal_conflicts") or []
    blind_spots = report.get("blind_spots") or []
    anti_echo = report.get("anti_echo_reading_list") or []

    themes_html = "".join(
        "<div class=\"panel\">"
        f"<div class=\"panel-head\"><strong>{idx:02d}. {escape(str(t.get('title') or ''))}</strong>"
        f"<span class=\"badge\">涉及 {len(t.get('books') or [])} 本书</span></div>"
        f"<p>{escape(str(t.get('description') or ''))}</p>"
        f"<div class=\"meta-row\"><span>关联书目：{escape('、'.join(t.get('books') or []))}</span></div>"
        "</div>"
        for idx, t in enumerate(themes, start=1)
    )

    shifts_html = "".join(
        "<tr>"
        f"<td><strong>{escape(str(s.get('topic') or ''))}</strong></td>"
        f"<td>{escape(str(s.get('early_view') or ''))}</td>"
        f"<td>{escape(str(s.get('late_view') or ''))}</td>"
        "</tr>"
        for s in shifts
    )

    conflicts_html = "".join(
        "<div class=\"panel\">"
        f"<div class=\"panel-head\"><strong>{escape(str(c.get('title') or ''))}</strong>"
        "<span class=\"badge badge-warm\">书库内部张力</span></div>"
        f"<p>{escape(str(c.get('description') or ''))}</p>"
        f"<div class=\"meta-row\"><span>交锋书目：{escape(' ↔ '.join(c.get('books') or []))}</span></div>"
        "</div>"
        for c in conflicts
    )

    blind_html = "".join(
        f"<li><strong>{escape(str(b.get('assumption') or ''))}</strong>：{escape(str(b.get('diagnosis') or ''))}</li>"
        for b in blind_spots
    )

    is_generic_fallback = bool(report.get("is_generic_fallback"))
    basis_note = str(report.get("basis_note") or "").strip()
    fallback_banner = (
        f'<div class="tension-note"><strong>分析依据说明：</strong>{escape(basis_note)}</div>'
        if (is_generic_fallback and basis_note)
        else ""
    )

    anti_html = "".join(
        "<div class=\"panel\">"
        f"<div class=\"panel-head\"><strong>《{escape(str(item.get('title') or ''))}》 · {escape(str(item.get('author') or ''))}</strong>"
        f"<span class=\"badge\">{'通用候选建议' if item.get('is_generic_fallback') else f'反向书单 {idx:02d}'}</span></div>"
        f"<p>{escape(str(item.get('why_recommended') or ''))}</p>"
        f"<div class=\"tension-note\"><strong>挑战的既有假设：</strong>{escape(str(item.get('challenges_assumption') or ''))}"
        + (
            f"<br/><span>依据说明：{escape(str(item.get('basis_note')))}</span>"
            if item.get("basis_note")
            else ""
        )
        + "</div>"
        "</div>"
        for idx, item in enumerate(anti_echo, start=1)
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escape(str(checkup.get('period_label') or '年度'))} · 阅读思想体检报告</title>
  <style>{EDITORIAL_CSS}</style>
</head>
<body>
  <main class="page">
    <header class="masthead">
      <span class="kicker">年度阅读思想体检与新年反向书单</span>
      <h1>{escape(str(checkup.get('period_label') or '年度'))}思想体检报告</h1>
      <div class="meta-row">
        <span>统计区间：{escape(str(checkup.get('date_from') or '全周期'))} 至 {escape(str(checkup.get('date_to') or '至今'))}</span>
        <span>覆盖书目：{int(checkup.get('book_count') or 0)} 本</span>
        <span>分析证据：{int(checkup.get('evidence_count') or 0)} 条</span>
      </div>
    </header>

    <div class="metrics">
      <div class="metric"><div class="metric-val">{int(checkup.get('book_count') or 0)}</div><div class="metric-label">纳入体检书目</div></div>
      <div class="metric"><div class="metric-val">{int(checkup.get('evidence_count') or 0)}</div><div class="metric-label">划线与想法总数</div></div>
      <div class="metric"><div class="metric-val">{len(themes)}</div><div class="metric-label">跨书核心母题</div></div>
      <div class="metric"><div class="metric-val">{len(anti_echo)}</div><div class="metric-label">新年反向书单</div></div>
    </div>

    <section>
      <h2>总体画像</h2>
      {fallback_banner}
      {_paragraphs_html(report.get('executive_summary') or '')}
    </section>

    <section>
      <h2>一、年度核心母题</h2>
      {themes_html or '<p>暂无足够跨书母题数据。</p>'}
    </section>

    <section>
      <h2>二、认知演变轨迹</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>核心议题</th><th>早期关注与判断</th><th>后期深化与修正</th></tr></thead>
          <tbody>{shifts_html or '<tr><td colspan="3">需要跨时间段记录以追踪观点演变。</td></tr>'}</tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>三、书库内部隐藏冲突</h2>
      {conflicts_html or '<p>暂未检测到明显对立观点。</p>'}
    </section>

    <section>
      <h2>四、思维偏好与盲区诊断</h2>
      <ul class="ev-list">{blind_html or '<li>当前样本均衡，建议继续跨学科阅读。</li>'}</ul>
    </section>

    <section>
      <h2>五、新年反向书单</h2>
      {anti_html or '<p>暂未生成推荐书单。</p>'}
    </section>

    <footer class="footer">
      <span>由 Commonplace 本地思想体检引擎生成</span>
      <span>支持浏览器离线珍藏或直接打印为 PDF</span>
    </footer>
  </main>
</body>
</html>
"""


def preview_html_export(book: dict[str, Any], *, topics: list[dict[str, Any]] | None = None) -> ExportPreview:
    html_text = render_book_html_report(book, topics=topics)
    return ExportPreview(
        target="html_report",
        title=f"独立杂志级 HTML 报告预览：《{book['title']}》",
        summary="零外部依赖单页网页，支持桌面/手机自适应阅读与打印分页",
        files=[{"path": f"{safe_filename(book['title'])}-阅读报告.html", "kind": "html", "content": html_text}],
    )


def execute_html_export(
    book: dict[str, Any],
    *,
    output_dir: Path,
    topics: list[dict[str, Any]] | None = None,
) -> ExportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"{safe_filename(book['title'])}-阅读报告.html"
    out_file.write_text(render_book_html_report(book, topics=topics), encoding="utf-8")
    return ExportResult(
        ok=True,
        target="html_report",
        message="已生成杂志级离线单页 HTML 报告，可在浏览器直接打开或打印为 PDF。",
        written_paths=[str(out_file)],
    )
