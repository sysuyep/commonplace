"""M1 核心底座测试：SQLite 12 表、5 大平台解析、增量同步、合规书源定位与 6 大导出器。"""

from __future__ import annotations

import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from commonplace.config import get_app_paths, load_default_providers_doc
from commonplace.context import (
    attach_context_snippet,
    build_l1_context_pack,
    identify_ambiguous_highlights,
)
from commonplace.exporters import (
    build_enex_xml,
    build_flomo_memos,
    build_notion_page_payload,
    build_obsidian_canvas_json,
    execute_enex_export,
    execute_flomo_export,
    execute_html_export,
    execute_obsidian_export,
    export_book_to_docx,
    render_annual_checkup_html,
)
from commonplace.ingestors import (
    auto_parse_input,
    parse_dedao_text,
    parse_kindle_clippings,
    parse_kindle_notebook_html,
    parse_weread_text,
    read_apple_books_sqlite,
    sync_book_payload,
)
from commonplace.sources import (
    build_lookup_links,
    clean_book_title,
    resolve_all_book_sources,
    scan_local_library,
    validate_providers_config,
)
from commonplace.storage import Database, LibraryRepository, search_cross_book_candidates
from commonplace.storage.search import search_evidence_fts

SAMPLE_WEREAD_TEXT = """《工作的意义》
詹姆斯·苏兹曼
3个笔记

◆ 第五章 富足的原始社会
>> 狩猎采集者之所以比其他人有更多的空闲时间，主要是因为他们只注重满足迫切的物质需求。

◆ 2026/07/10发表想法
当养老与医疗风险主要由个人承担时，防御性储蓄就会不断延长劳动时间。
原文：在“延迟回报型”经济形态中，劳动往往是为了获取未来的回报。

◆ 第十五章 智能技术的挑战
>> 它将提高资本而非劳动力带来的回报。
"""

SAMPLE_KINDLE_CLIPPINGS = """穷查理宝典：查理·芒格智慧箴言录 (彼得·考夫曼)
- 您在位置 #120-124的标注 | 添加于 2026年3月14日星期六 下午8:10:00

在产品同质的行业，新技术带来的效率提升最终往往流向消费者，而非留给企业。
==========
穷查理宝典：查理·芒格智慧箴言录 (彼得·考夫曼)
- 您在位置 #120-125的标注 | 添加于 2026年3月14日星期六 下午8:11:00

在产品同质的行业，新技术带来的效率提升最终往往流向消费者，而非留给企业，除非企业拥有护城河。
==========
穷查理宝典：查理·芒格智慧箴言录 (彼得·考夫曼)
- 您在位置 #124 的笔记 | 添加于 2026年3月14日星期六 下午8:12:00

技术红利归属问题与《工作的意义》里的自动化分配高度呼应。
==========
塞氏企业 (里卡多·塞姆勒)
- Your Highlight on Location 88-92 | Added on Sunday, May 10, 2026 9:15:00 AM

取消层级和考勤并不意味着放弃控制，控制只是从职位权威转向了透明经营信息与同伴约束。
==========
"""

SAMPLE_KINDLE_HTML = """<!DOCTYPE html>
<html><body>
<div class="bookTitle">国富论</div>
<div class="authors">亚当·斯密</div>
<div class="sectionHeading">第一篇 论劳动生产力增进的原因</div>
<div class="noteHeading">Highlight (yellow) - Location 42</div>
<div class="noteText">劳动生产力上最大的增进，似乎都是分工的结果。</div>
<div class="noteHeading">Note - Location 42</div>
<div class="noteText">分工扩大了产出，也带来了局部异化的代价。</div>
</body></html>
"""

SAMPLE_DEDAO_TEXT = """《像高手一样解决问题》
作者：夏尔·科恩
第 1 章 定义问题
原文：急于从已有方案出发，会把真正需要解决的问题掩盖掉。
我的笔记：必须先用可证伪的假设框定问题边界。
"""


def test_multi_platform_parsers_and_incremental_sync(tmp_path: Path) -> None:
    paths = get_app_paths(tmp_path)
    db = Database(paths.db_file)
    repo = LibraryRepository(db)

    # 1. 微信读书纯文本解析 + 增量幂等
    wr_payload = parse_weread_text(SAMPLE_WEREAD_TEXT)
    assert wr_payload.title == "工作的意义"
    assert wr_payload.author == "詹姆斯·苏兹曼"
    assert len(wr_payload.evidence) == 3

    diff1 = sync_book_payload(repo, wr_payload, mark_missing_deleted=True)
    assert diff1.created_book is True
    assert diff1.added == 3
    diff2 = sync_book_payload(repo, wr_payload, mark_missing_deleted=True)
    assert diff2.created_book is False
    assert diff2.added == 0 and diff2.modified == 0 and diff2.deleted == 0

    # 2. Kindle Clippings 去重、拆多书、关联笔记
    k_payloads = parse_kindle_clippings(SAMPLE_KINDLE_CLIPPINGS)
    assert len(k_payloads) == 2
    munger = next(p for p in k_payloads if "穷查理宝典" in p.title)
    assert len(munger.evidence) == 1  # 同区间微调的重复高亮已去重合并
    assert "护城河" in munger.evidence[0].quote_text
    assert "自动化分配" in munger.evidence[0].thought_text

    for payload in k_payloads:
        sync_book_payload(repo, payload)

    # 3. Kindle HTML + 得到文本 + 自动路由
    kh_payload = parse_kindle_notebook_html(SAMPLE_KINDLE_HTML)
    assert kh_payload.title == "国富论"
    assert kh_payload.evidence[0].thought_text.startswith("分工扩大")
    dd_payload = parse_dedao_text(SAMPLE_DEDAO_TEXT)
    assert dd_payload.title == "像高手一样解决问题"
    assert len(auto_parse_input(SAMPLE_KINDLE_CLIPPINGS)) == 2
    assert auto_parse_input(SAMPLE_WEREAD_TEXT)[0].source_platform == "weread_text"

    # 4. 中文 FTS5 检索与跨书关联候选
    hits = search_evidence_fts(db, "技术 效率 资本 回报")
    assert len(hits) >= 2
    candidates = search_cross_book_candidates(db, min_score=0.01)
    assert len(candidates) >= 1


def test_apple_books_readonly_sqlite(tmp_path: Path) -> None:
    bk_db = tmp_path / "BKLibrary-1.sqlite"
    ae_db = tmp_path / "AEAnnotation_1.sqlite"

    c1 = sqlite3.connect(bk_db)
    c1.execute(
        "CREATE TABLE ZBKLIBRARYASSET (ZASSETID TEXT, ZTITLE TEXT, ZAUTHOR TEXT, ZREADINGPROGRESS REAL, ZISFINISHED INT, ZGENRE TEXT)"
    )
    c1.execute(
        "INSERT INTO ZBKLIBRARYASSET VALUES ('asset-1', '沉思录', '马可·奥勒留', 0.75, 0, '哲学')"
    )
    c1.commit()
    c1.close()

    c2 = sqlite3.connect(ae_db)
    c2.execute(
        "CREATE TABLE ZAEANNOTATION (ZANNOTATIONUUID TEXT, ZANNOTATIONASSETID TEXT, ZANNOTATIONSELECTEDTEXT TEXT, ZANNOTATIONREPRESENTATIVETEXT TEXT, ZANNOTATIONNOTE TEXT, ZANNOTATIONLOCATION TEXT, ZFUTUREPROOFING5 TEXT, ZANNOTATIONCREATIONDATE REAL, ZANNOTATIONDELETED INT)"
    )
    c2.execute(
        "INSERT INTO ZAEANNOTATION VALUES ('u1', 'asset-1', '你对自己的心灵拥有支配权，而不是对外界事件。', '', '区分可控与不可控', 'epubcfi(/6/4)', '卷六', 790000000.0, 0)"
    )
    c2.execute(
        "INSERT INTO ZAEANNOTATION VALUES ('u2', 'asset-1', '已删除记录', '', '', '', '卷一', 790000001.0, 1)"
    )
    c2.commit()
    c2.close()

    books = read_apple_books_sqlite(bk_db_path=bk_db, ae_db_path=ae_db)
    assert len(books) == 1
    assert books[0].title == "沉思录"
    assert books[0].progress_pct == 75
    assert len(books[0].evidence) == 1
    assert books[0].evidence[0].chapter_title == "卷六"


def test_sources_link_templates_and_local_scan(tmp_path: Path) -> None:
    assert clean_book_title("穷查理宝典：查理·芒格智慧箴言录（全新增订本）") == "穷查理宝典"

    default_doc = load_default_providers_doc()
    providers, _ = validate_providers_config(default_doc)
    # 存在 ISBN 时优先走 ISBN 主模板
    res_with_isbn = build_lookup_links(
        providers,
        title="穷查理宝典：查理·芒格智慧箴言录（全新增订本）",
        author="彼得·考夫曼",
        isbn13="9787508694474",
    )
    assert res_with_isbn["book"]["isbn10"] == "7508694473"
    douban = next(item for item in res_with_isbn["links"] if item["id"] == "douban")
    assert "9787508694474" in douban["url"]
    assert douban["used_fallback"] is False

    # 缺失 ISBN 时自动切换回退模板，按清洗主书名生成链接
    res_no_isbn = build_lookup_links(
        providers,
        title="穷查理宝典：查理·芒格智慧箴言录（全新增订本）",
        author="彼得·考夫曼",
    )
    douban_fb = next(item for item in res_no_isbn["links"] if item["id"] == "douban")
    assert douban_fb["used_fallback"] is True
    assert "%E7%A9%B7%E6%9F%A5%E7%90%86%E5%AE%9D%E5%85%B8" in douban_fb["url"]

    # 本地书库只读扫描匹配
    lib_dir = tmp_path / "my-ebooks"
    lib_dir.mkdir()
    sample_epub = lib_dir / "穷查理宝典-9787508694474.epub"
    sample_epub.write_bytes(b"placeholder")
    matches = scan_local_library([str(lib_dir)], title="穷查理宝典", isbn13="9787508694474")
    assert len(matches) == 1 and matches[0]["score"] == 1.0

    # 聚合入口（离线关闭网络）
    agg = resolve_all_book_sources(
        {"title": "穷查理宝典", "author": "彼得·考夫曼", "isbn13": "9787508694474"},
        {**default_doc, "local_library_dirs": [str(lib_dir)]},
        enable_network=False,
    )
    assert len(agg["lookup_links"]) >= 5
    assert len(agg["local_library_matches"]) == 1


def test_l1_l2_context_and_all_six_exporters(tmp_path: Path) -> None:
    paths = get_app_paths(tmp_path)
    db = Database(paths.db_file)
    repo = LibraryRepository(db)

    diff = sync_book_payload(repo, parse_weread_text(SAMPLE_WEREAD_TEXT))
    book = repo.get_book(diff.book_id)
    assert book is not None

    # L1 语境包 + L2 歧义划线自动识别与补段升级
    l1 = build_l1_context_pack(repo, diff.book_id, enable_network=False)
    assert "L1" in l1["markdown"]
    ambiguous = identify_ambiguous_highlights(repo, diff.book_id)
    assert len(ambiguous) >= 1
    attach_context_snippet(
        repo,
        book_id=diff.book_id,
        evidence_id=ambiguous[0]["evidence_id"],
        snippet_text="前文讨论工业自动化替代中低技能岗位后，资本所有者份额上升。",
    )
    book = repo.get_book(diff.book_id)
    assert book is not None and book["context_level"] == "L2"

    # 写入思考主线与跨书专题
    repo.replace_threads(
        diff.book_id,
        [
            {
                "order_no": 1,
                "title": "技术提升效率，却不自动转化为劳动者的闲暇",
                "evidence_ids": [book["evidence"][0]["id"], book["evidence"][2]["id"]],
                "prose_markdown": "技术红利最终成为闲暇还是资本集中，取决于分配制度与社会保障。",
                "open_tension": "自动化资本收益如何设计长期公共分享机制？",
            }
        ],
        overview_markdown="本书从人类能量史出发，重新审视工作为何成为现代生活的中心。",
        conclusion_markdown="劳动时间的缩短不仅取决于生产率，也取决于风险共担与分配秩序。",
    )
    topic = repo.create_topic_card(
        {
            "title": "技术效率由谁捕获",
            "summary": "跨书比较生产率红利在消费者、企业与劳动者之间的分配机制。",
            "body_markdown": "综合《工作的意义》与《穷查理宝典》，效率提升与价值捕获必须分开分析。",
            "source_book_ids": [diff.book_id],
            "open_tensions": ["AI 普及后红利流向算力资本还是普通劳动者？"],
        }
    )

    book = repo.get_book(diff.book_id)
    assert book is not None

    # 1. Obsidian（含手写区永不覆盖验证 + JSON Canvas 合法性验证）
    vault = tmp_path / "vault"
    res_obs1 = execute_obsidian_export(
        book,
        target_root=vault,
        topics=[topic],
        all_books=[book],
        cross_links=[],
        include_canvas=True,
    )
    assert res_obs1.ok and len(res_obs1.written_paths) == 3
    main_md = Path(res_obs1.written_paths[0])
    main_md.write_text(main_md.read_text(encoding="utf-8") + "\n这是我亲手写的珍贵感悟，绝不能被覆盖！\n", encoding="utf-8")
    execute_obsidian_export(book, target_root=vault, topics=[topic], all_books=[book], include_canvas=True)
    assert "这是我亲手写的珍贵感悟，绝不能被覆盖！" in main_md.read_text(encoding="utf-8")
    canvas_data = json.loads((vault / "阅读" / "阅读思想星图.canvas").read_text(encoding="utf-8"))
    assert len(canvas_data["nodes"]) == 2 and len(canvas_data["edges"]) == 1

    # 2. Notion 结构化块
    notion_payload = build_notion_page_payload(book, database_id="db-123")
    assert any(b["type"] == "toggle" for b in notion_payload["children"])

    # 3. flomo 短卡片
    memos = build_flomo_memos(book)
    assert len(memos) >= 2 and "#阅读/工作的意义" in memos[0]
    res_flomo = execute_flomo_export(book, webhook_url="", fallback_dir=tmp_path / "exports")
    assert res_flomo.ok and Path(res_flomo.written_paths[0]).is_file()

    # 4. 印象笔记 .enex XML 严格可解析
    enex_xml = build_enex_xml(book)
    ET.fromstring(enex_xml)
    res_enex = execute_enex_export(book, output_dir=tmp_path / "exports")
    assert res_enex.ok and Path(res_enex.written_paths[0]).suffix == ".enex"

    # 5. Word (.docx)
    res_docx = export_book_to_docx(book, output_dir=tmp_path / "exports")
    assert res_docx.ok and Path(res_docx.written_paths[0]).stat().st_size > 2000

    # 6. 杂志级单页 HTML（单书 + 年度体检，且确保零单边加粗彩条）
    res_html = execute_html_export(book, output_dir=tmp_path / "exports", topics=[topic])
    html_text = Path(res_html.written_paths[0]).read_text(encoding="utf-8")
    assert "Noto Serif SC" in html_text
    assert "border-left:" not in html_text
    checkup_html = render_annual_checkup_html(
        {
            "period_label": "2026 年度",
            "date_from": "2026-01-01",
            "date_to": "2026-12-31",
            "book_count": 3,
            "evidence_count": 120,
            "report": {
                "executive_summary": "这一年阅读聚焦技术、组织与分配。",
                "core_themes": [{"title": "技术与分配", "books": ["工作的意义", "穷查理宝典"], "description": "追问红利归属"}],
                "anti_echo_reading_list": [
                    {
                        "title": "繁荣的本质",
                        "author": "埃德蒙·费尔普斯",
                        "why_recommended": "补充草根创新对工作意义的正面视角。",
                        "challenges_assumption": "工作只是被迫的谋生交换。",
                    }
                ],
            },
        }
    )
    assert "新年反向书单" in checkup_html


def test_l3_epub_fulltext_alignment(tmp_path: Path) -> None:
    import zipfile

    from commonplace.context import align_book_evidence_with_ebook

    epub_path = tmp_path / "sample.epub"
    with zipfile.ZipFile(epub_path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip")
        zf.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
        )
        zf.writestr(
            "OEBPS/content.opf",
            '<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>国富论</dc:title><dc:creator>亚当·斯密</dc:creator></metadata>'
            '<manifest><item id="c1" href="ch1.xhtml" media-type="application/xhtml+xml"/></manifest>'
            '<spine><itemref idref="c1"/></spine></package>',
        )
        zf.writestr(
            "OEBPS/ch1.xhtml",
            '<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><body>'
            '<h1>第一篇 论劳动生产力增进的原因</h1>'
            '<p>一国国民每年的劳动，本来就是供给他们每年消费的一切生活必需品和便利品的源泉。</p>'
            '<p>劳动生产力上最大的增进，似乎都是分工的结果。以制针业为例，分工使产量倍增。</p>'
            '<p>然而分工的程度也受到市场范围的限制，市场狭小时没有人能够专攻一业。</p>'
            '</body></html>',
        )

    paths = get_app_paths(tmp_path / "home")
    db = Database(paths.db_file)
    repo = LibraryRepository(db)
    diff = sync_book_payload(repo, parse_kindle_notebook_html(SAMPLE_KINDLE_HTML))

    result = align_book_evidence_with_ebook(
        repo,
        book_id=diff.book_id,
        ebook_path=epub_path,
        cache_root=paths.book_cache_dir,
    )
    assert result["ok"] is True
    assert result["compatibility"] == "compatible"
    assert result["matched_exact"] == 1
    assert result["attached_context_blocks"] == 1
    book = repo.get_book(diff.book_id)
    assert book is not None and book["context_level"] == "L3"



@pytest.mark.parametrize("marked", [False, True])
def test_repeated_export_preserves_notes_and_frontmatter(tmp_path, marked):
    try:
        import yaml
    except ImportError:
        yaml = None

    book = {"id": "river", "title": "虚构的河流", "status": "reading"}
    topic = {"title": "河岸", "source_book_ids": ["river"], "summary": "第一版"}
    options = dict(target_root=tmp_path, topics=[topic], include_canvas=False)
    folder = tmp_path / "阅读"
    paths = [folder / "虚构的河流.md", folder / "主题阅读" / "河岸.md"]
    if marked:
        execute_obsidian_export(book, **options)
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = path.read_text() if marked else "---\n状态: 在读\n---\n\n# 旧文\n"
        path.write_text(text.replace("---\n", "---\n自定义:\n  状态: 仅供本人\n  记录: [甲, 乙]\n", 1)
                        + "\n## 我的补充\n\n  保留两个空格。  \n手写的第二行。\n")
    book["status"] = "finished"
    topic["summary"] = "第二版"
    for i in range(2):
        result = execute_obsidian_export(book, **options)
        assert result.ok
        if not marked and i == 0:
            assert result.warnings
        for path in paths:
            text = path.read_text()
            assert text.startswith("---\n")
            header = text.split("---\n", 2)[1]
            assert "自定义:\n  状态: 仅供本人\n  记录: [甲, 乙]\n" in header
            if yaml:
                metadata = yaml.safe_load(header)
                assert metadata["自定义"] == {"状态": "仅供本人", "记录": ["甲", "乙"]}
            assert text.count("  保留两个空格。  \n手写的第二行。\n") == 1
            if path == paths[0]:
                assert "状态: 已读完" in header
                if yaml:
                    assert metadata["状态"] == "已读完"
                assert text.count("<!-- commonplace:start -->") == 1
            else:
                assert text.count("第二版") == 1
                assert "第一版" not in text


@pytest.mark.parametrize("broken", ["---\n状态: 在读\n", "<!-- commonplace:start -->\n"])
def test_export_refuses_uncertain_structure(tmp_path, broken):
    path = tmp_path / "阅读" / "虚构的河流.md"
    path.parent.mkdir()
    path.write_text(broken + "手写正文\n")
    before = path.read_bytes()
    result = execute_obsidian_export({"id": "river", "title": "虚构的河流"}, target_root=tmp_path, include_canvas=False)
    assert result.warnings and not result.ok
    assert path.read_bytes() == before and str(path) not in result.written_paths


def test_export_preserves_invalid_yaml_and_edited_topic(tmp_path):
    book = {"id": "river", "title": "河流"}
    topic = {"title": "河岸", "source_book_ids": ["river"], "summary": "初稿"}
    options = dict(target_root=tmp_path, topics=[topic], include_canvas=False)
    first = execute_obsidian_export(book, **options)
    main, card = map(Path, first.written_paths)
    main.write_text("---\n自定义: [未结束\n---\n手写内容\n")
    card.write_text(card.read_text().replace("初稿", "初稿\n\n在主题段落内手写。"))
    before = [p.read_bytes() for p in (main, card)]
    topic["summary"] = "修订稿"
    result = execute_obsidian_export(book, **options)
    assert not result.ok and len(result.warnings) == 2
    assert [p.read_bytes() for p in (main, card)] == before
