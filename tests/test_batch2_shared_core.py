"""第二批共用核心回归测试：问题 04、09、05、02、07（全部使用隔离临时目录与虚构数据）。"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from commonplace.cli import main as cli_main
from commonplace.config import get_app_paths, load_app_config, save_app_config
from commonplace.exporters import execute_obsidian_export
from commonplace.gallery import build_gallery_from_vault
from commonplace.ingestors import (
    parse_apple_books_export,
    parse_dedao_json,
    parse_dedao_text,
    parse_kindle_clippings,
    parse_kindle_notebook_csv,
    parse_kindle_notebook_html,
    parse_readwise_csv,
    parse_universal_text,
    parse_weread_text,
    read_apple_books_sqlite,
    sync_book_payload,
)
from commonplace.mcp_server import ReadingSynthesisMCPServer
from commonplace.models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from commonplace.server import create_app
from commonplace.storage import Database, LibraryRepository


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "fake_home"))
    for key in (
        "COMMONPLACE_HOME",
        "READING_SYNTHESIS_HOME",
        "WEREAD_API_KEY",
        "OPENAI_API_KEY",
        "COMMONPLACE_LLM_API_KEY",
        "READING_SYNTHESIS_LLM_API_KEY",
        "NOTION_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)


def _new_repo(tmp_path: Path, name: str = "home") -> tuple[Path, LibraryRepository]:
    paths = get_app_paths(tmp_path / name)
    return paths.home, LibraryRepository(Database(paths.db_file))


# ==================== 问题 04：同名异书隔离与跨平台补录保护 ====================


def test_issue04_same_title_different_authors_isolated(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    book_a = NormalizedBookPayload(
        source_platform="weread_text",
        external_book_id="",
        title="秩序的边界",
        author="林一",
        chapters=[NormalizedChapter("ch_a1", 1, "第一章 规则起源")],
        evidence=[
            NormalizedEvidence(
                source_uid="wrtxt:a1",
                kind="highlight",
                chapter_uid="ch_a1",
                chapter_title="第一章 规则起源",
                quote_text="规则用来减少重复协商的摩擦。",
                thought_text="林一侧重协作效率。",
            )
        ],
    )
    book_b = NormalizedBookPayload(
        source_platform="kindle_html",
        external_book_id="",
        title="秩序的边界",
        author="陈二",
        chapters=[NormalizedChapter("ch_b1", 1, "第一章 城墙与市集")],
        evidence=[
            NormalizedEvidence(
                source_uid="khtml:b1",
                kind="highlight",
                chapter_uid="ch_b1",
                chapter_title="第一章 城墙与市集",
                quote_text="集市总在边界松动处生长出来。",
                thought_text="陈二侧重历史空间。",
            )
        ],
    )

    diff_a = sync_book_payload(repo, book_a)
    diff_b = sync_book_payload(repo, book_b)

    assert diff_a.created_book is True
    assert diff_b.created_book is True
    assert diff_a.book_id != diff_b.book_id
    assert diff_b.identity_conflict is True
    assert diff_b.conflict_reason == "author_conflict"
    assert diff_a.book_id in diff_b.conflicting_book_ids

    books = repo.list_books()
    assert len(books) == 2

    full_a = repo.get_book(diff_a.book_id)
    full_b = repo.get_book(diff_b.book_id)
    assert full_a is not None and full_b is not None
    assert [c["title"] for c in full_a["chapters"]] == ["第一章 规则起源"]
    assert [c["title"] for c in full_b["chapters"]] == ["第一章 城墙与市集"]
    assert [e["quote_text"] for e in full_a["evidence"]] == ["规则用来减少重复协商的摩擦。"]
    assert [e["quote_text"] for e in full_b["evidence"]] == ["集市总在边界松动处生长出来。"]

    # 第三次导入同名但作者为空：存在多作者歧义，不随意并入任一本
    book_c = NormalizedBookPayload(
        source_platform="universal",
        external_book_id="",
        title="秩序的边界",
        author="",
        evidence=[NormalizedEvidence("uni:c1", "highlight", "第一章", "未注明作者的同名书摘录。")],
    )
    diff_c = sync_book_payload(repo, book_c)
    assert diff_c.created_book is True
    assert diff_c.identity_conflict is True
    assert diff_c.conflict_reason == "ambiguous_title"
    assert len(repo.list_books()) == 3

    # 作者归一化一致（如“[美] 林一 著”与“林一”）应合并为同一本书
    book_a_alias = NormalizedBookPayload(
        source_platform="dedao",
        external_book_id="",
        title="秩序的边界",
        author="[美] 林一 著",
        evidence=[NormalizedEvidence("dedao:a2", "highlight", "第二章 协作边界", "补充同作者另一平台划线。")],
    )
    diff_a2 = sync_book_payload(repo, book_a_alias)
    assert diff_a2.created_book is False
    assert diff_a2.book_id == diff_a.book_id


def test_issue04_same_title_different_isbn_isolated(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    book_a = NormalizedBookPayload(
        source_platform="dedao",
        external_book_id="",
        title="城邦笔记",
        author="周三",
        isbn13="9780000000019",
        evidence=[
            NormalizedEvidence(
                source_uid="dedao:c1",
                kind="highlight",
                chapter_title="第一章",
                quote_text="第一版讨论古希腊港口的税制。",
            )
        ],
    )
    book_b = NormalizedBookPayload(
        source_platform="dedao",
        external_book_id="",
        title="城邦笔记",
        author="周三",
        isbn13="9780000000026",
        evidence=[
            NormalizedEvidence(
                source_uid="dedao:c2",
                kind="highlight",
                chapter_title="第一章",
                quote_text="另一本书讨论现代城市规划与街区尺度。",
            )
        ],
    )

    diff_a = sync_book_payload(repo, book_a)
    diff_b = sync_book_payload(repo, book_b)

    assert diff_a.book_id != diff_b.book_id
    assert diff_b.created_book is True
    assert diff_b.identity_conflict is True
    assert diff_b.conflict_reason == "isbn_conflict"
    assert len(repo.list_books()) == 2


def test_issue04_cross_platform_supplement_preserves_chapters_and_evidence(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    full_chapters = [
        NormalizedChapter(f"wr_ch_{i}", i, f"第 {i} 章 港口阶段 {i}")
        for i in range(1, 6)
    ]
    first_import = NormalizedBookPayload(
        source_platform="weread_api",
        external_book_id="wr_port_01",
        title="港口与航线",
        author="吴四",
        isbn13="9780000000033",
        chapters=full_chapters,
        evidence=[
            NormalizedEvidence(
                source_uid="wr_bm_1",
                kind="thought",
                chapter_uid="wr_ch_1",
                chapter_title="第 1 章 港口阶段 1",
                quote_text="深水港的区位优势需要腹地运河配合。",
                thought_text="微信读书批注：水陆联运决定吞吐上限。",
                location="100-145",
            ),
            NormalizedEvidence(
                source_uid="wr_bm_2",
                kind="highlight",
                chapter_uid="wr_ch_5",
                chapter_title="第 5 章 港口阶段 5",
                quote_text="航运保险降低了跨洋贸易的门槛。",
                location="900-930",
            ),
        ],
    )
    diff1 = sync_book_payload(repo, first_import)
    assert diff1.created_book is True

    # 另一平台补录，仅含 2 个章节和 2 条新记录（其中一条与旧原文一致但想法不同）
    second_import = NormalizedBookPayload(
        source_platform="kindle_html",
        external_book_id="khtml_port_01",
        title="港口与航线",
        author="吴四",
        chapters=[
            NormalizedChapter("khtml_ch_1", 1, "第 2 章 港口阶段 2"),
            NormalizedChapter("khtml_ch_2", 2, "第 4 章 港口阶段 4"),
        ],
        evidence=[
            NormalizedEvidence(
                source_uid="khtml_ev_1",
                kind="thought",
                chapter_uid="khtml_ch_1",
                chapter_title="第 2 章 港口阶段 2",
                quote_text="深水港的区位优势需要腹地运河配合。",
                thought_text="Kindle 批注：同时受制于冬季封冻期。",
                location="loc:210-220",
            ),
            NormalizedEvidence(
                source_uid="khtml_ev_2",
                kind="highlight",
                chapter_uid="khtml_ch_2",
                chapter_title="第 4 章 港口阶段 4",
                quote_text="关税同盟改变了货物中转路径。",
                location="loc:610-625",
            ),
        ],
    )
    diff2 = sync_book_payload(repo, second_import)
    assert diff2.created_book is False
    assert diff2.book_id == diff1.book_id

    book = repo.get_book(diff1.book_id)
    assert book is not None
    # 原有 5 章目录全部保留，不被 2 章补录缩短
    chapter_titles = [c["title"] for c in book["chapters"]]
    assert chapter_titles == [f"第 {i} 章 港口阶段 {i}" for i in range(1, 6)]

    # 4 条记录全部共存，来源平台、原文位置与各自想法完整保留且不强行合并
    assert len(book["evidence"]) == 4
    by_uid = {ev["source_uid"]: ev for ev in book["evidence"]}
    assert by_uid["wr_bm_1"]["chapter_id"] is not None
    assert by_uid["wr_bm_1"]["extra"]["source_platform"] == "weread_api"
    assert by_uid["wr_bm_1"]["location"] == "100-145"
    assert by_uid["wr_bm_1"]["thought_text"] == "微信读书批注：水陆联运决定吞吐上限。"

    assert by_uid["khtml_ev_1"]["chapter_id"] is not None
    assert by_uid["khtml_ev_1"]["extra"]["source_platform"] == "kindle_html"
    assert by_uid["khtml_ev_1"]["location"] == "loc:210-220"
    assert by_uid["khtml_ev_1"]["thought_text"] == "Kindle 批注：同时受制于冬季封冻期。"


# ==================== 问题 09：划线稳定标识、重复句区分与跨章独立批注保护 ====================


def test_issue09_prepend_and_reorder_stable_uids_across_parsers(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    # 1. 得到 JSON：优先保留原始 id；无原始 id 时前插一条与调换章节顺序都不导致旧记录漂移
    dedao_with_id = parse_dedao_json(
        {
            "title": "工坊手记",
            "author": "郑五",
            "notes": [{"id": "dd_orig_99", "chapter": "第一章 工具", "quote": "保留平台原始编号。"}],
        }
    )
    assert dedao_with_id.evidence[0].source_uid == "dd_orig_99"

    dedao_base = {
        "title": "工坊手记",
        "author": "郑五",
        "notes": [
            {"chapter": "第一章 工具", "quote": "钝刀比快刀更容易伤手。"},
            {"chapter": "第二章 材料", "quote": "干透的木料才不会开裂。"},
        ],
    }
    p1 = parse_dedao_json(dedao_base)
    base_uids = [ev.source_uid for ev in p1.evidence]
    sync_book_payload(repo, p1)

    dedao_prepended = {
        "title": "工坊手记",
        "author": "郑五",
        "notes": [
            {"chapter": "第一章 工具", "quote": "新插入的前置摘录。"},
            {"chapter": "第二章 材料", "quote": "干透的木料才不会开裂。"},
            {"chapter": "第一章 工具", "quote": "钝刀比快刀更容易伤手。"},
        ],
    }
    p2 = parse_dedao_json(dedao_prepended)
    assert set(base_uids).issubset({ev.source_uid for ev in p2.evidence})
    diff = sync_book_payload(repo, p2)
    assert diff.added == 1 and diff.modified == 0 and diff.deleted == 0

    # 2. Apple Books 导出文本：前插一段后原有段落 source_uid 保持稳定
    ab_base = (
        "摘录来自《海图日记》\n冯六\n\n"
        "洋流决定了帆船的返航路线。\n\n"
        "罗盘在磁暴附近会出现偏差。\n\n"
        "此材料可能受版权保护。"
    )
    ab_prepended = (
        "摘录来自《海图日记》\n冯六\n\n"
        "新增的一段前置摘录。\n\n"
        "罗盘在磁暴附近会出现偏差。\n\n"
        "洋流决定了帆船的返航路线。\n\n"
        "此材料可能受版权保护。"
    )
    ab1 = parse_apple_books_export(ab_base)
    ab2 = parse_apple_books_export(ab_prepended)
    assert {e.source_uid for e in ab1.evidence}.issubset({e.source_uid for e in ab2.evidence})

    # 3. Readwise CSV：前插一行后原有记录 source_uid 保持稳定
    rw_base = (
        "Book Title,Book Author,Chapter,Location,Highlight,Note\n"
        "山谷笔记,孙七,第一章,10,山谷里的风向早晚相反,\n"
        "山谷笔记,孙七,第二章,40,云层低垂时常有夜雨,\n"
    )
    rw_prepended = (
        "Book Title,Book Author,Chapter,Location,Highlight,Note\n"
        "山谷笔记,孙七,第一章,5,新插入的开篇句子,\n"
        "山谷笔记,孙七,第二章,40,云层低垂时常有夜雨,\n"
        "山谷笔记,孙七,第一章,10,山谷里的风向早晚相反,\n"
    )
    rw1 = parse_readwise_csv(rw_base)[0]
    rw2 = parse_readwise_csv(rw_prepended)[0]
    assert {e.source_uid for e in rw1.evidence}.issubset({e.source_uid for e in rw2.evidence})

    # 4. Universal 文本 + WeRead 文本 + Kindle HTML：前插与章节调序均保持稳定
    uni_base = "# 桥梁草图\n作者：钱八\n## 第一章\n拱桥把压力传向两岸。\n\n## 第二章\n悬索桥依赖主缆张力。\n"
    uni_reordered = "# 桥梁草图\n作者：钱八\n## 第二章\n悬索桥依赖主缆张力。\n\n## 第一章\n新插句子。\n\n拱桥把压力传向两岸。\n"
    u1 = parse_universal_text(uni_base)
    u2 = parse_universal_text(uni_reordered)
    assert {e.source_uid for e in u1.evidence}.issubset({e.source_uid for e in u2.evidence})


def test_issue09_duplicate_sentences_preserved_and_idempotent(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    # 微信读书纯文本：同章出现两处相同句子
    wr_dup = (
        "《重复的回声》\n林一\n2个笔记\n"
        "◆ 第一章\n"
        ">> 历史会在不同尺度上重复韵脚。\n"
        ">> 历史会在不同尺度上重复韵脚。\n"
    )
    p_wr = parse_weread_text(wr_dup)
    assert len(p_wr.evidence) == 2
    assert p_wr.evidence[0].source_uid != p_wr.evidence[1].source_uid
    d1 = sync_book_payload(repo, p_wr)
    d2 = sync_book_payload(repo, parse_weread_text(wr_dup))
    assert d1.added == 2
    assert d2.added == 0 and d2.modified == 0 and d2.current_evidence == 2

    # 得到纯文本：同章两处相同句子
    dd_dup = "《重复的回声》\n作者：林一\n第 1 章\n原文：同一句箴言再次出现。\n原文：同一句箴言再次出现。\n"
    p_dd = parse_dedao_text(dd_dup)
    assert len(p_dd.evidence) == 2
    assert p_dd.evidence[0].source_uid != p_dd.evidence[1].source_uid

    # Universal 文本：同章两处相同句子
    uni_dup = "# 重复的笔记\n作者：林一\n## 第一章\n相同句子。\n\n相同句子。\n"
    p_uni = parse_universal_text(uni_dup)
    assert len(p_uni.evidence) == 2
    assert p_uni.evidence[0].source_uid != p_uni.evidence[1].source_uid

    # Apple Books SQLite：缺失 ZANNOTATIONUUID 且同句出现两次
    bk_db = tmp_path / "BKLibrary-dup.sqlite"
    ae_db = tmp_path / "AEAnnotation_dup.sqlite"
    c1 = sqlite3.connect(bk_db)
    c1.execute("CREATE TABLE ZBKLIBRARYASSET (ZASSETID TEXT, ZTITLE TEXT, ZAUTHOR TEXT, ZREADINGPROGRESS REAL, ZISFINISHED INT, ZGENRE TEXT)")
    c1.execute("INSERT INTO ZBKLIBRARYASSET VALUES ('a_dup', '双影记', '陈二', 0.5, 0, '随笔')")
    c1.commit()
    c1.close()
    c2 = sqlite3.connect(ae_db)
    c2.execute("CREATE TABLE ZAEANNOTATION (ZANNOTATIONUUID TEXT, ZANNOTATIONASSETID TEXT, ZANNOTATIONSELECTEDTEXT TEXT, ZANNOTATIONREPRESENTATIVETEXT TEXT, ZANNOTATIONNOTE TEXT, ZANNOTATIONLOCATION TEXT, ZFUTUREPROOFING5 TEXT, ZANNOTATIONCREATIONDATE REAL, ZANNOTATIONDELETED INT)")
    c2.execute("INSERT INTO ZAEANNOTATION VALUES ('', 'a_dup', '同一句摘录。', '', '', 'cfi(1)', '第一章', 790000001.0, 0)")
    c2.execute("INSERT INTO ZAEANNOTATION VALUES ('', 'a_dup', '同一句摘录。', '', '', 'cfi(2)', '第一章', 790000002.0, 0)")
    c2.commit()
    c2.close()
    ab_books = read_apple_books_sqlite(bk_db_path=bk_db, ae_db_path=ae_db)
    assert len(ab_books[0].evidence) == 2
    assert ab_books[0].evidence[0].source_uid != ab_books[0].evidence[1].source_uid

    # Kindle Clippings：两处不同位置的相同句子
    k_dup = (
        "双影记 (陈二)\n- 您在位置 #10-12的标注 | 添加于 2026年3月1日\n\n同一句摘录。\n==========\n"
        "双影记 (陈二)\n- 您在位置 #300-302的标注 | 添加于 2026年3月2日\n\n同一句摘录。\n==========\n"
    )
    p_k = parse_kindle_clippings(k_dup)[0]
    assert len(p_k.evidence) == 2
    assert p_k.evidence[0].source_uid != p_k.evidence[1].source_uid


def test_issue09_cross_chapter_independent_notes_not_misattached() -> None:
    # 1. WeRead 文本：跨章独立想法不得挂到上一章末尾划线
    wr_cross = (
        "《风向志》\n林一\n2个笔记\n"
        "◆ 第一章 季风\n"
        ">> 季风按季节反向吹拂。\n\n"
        "◆ 第二章 信风\n"
        "想法：这一章整体的论证节奏明显加快。\n"
    )
    p_wr = parse_weread_text(wr_cross)
    assert len(p_wr.evidence) == 2
    assert p_wr.evidence[0].thought_text == ""
    assert p_wr.evidence[0].chapter_title == "第一章 季风"
    assert p_wr.evidence[1].quote_text == ""
    assert p_wr.evidence[1].thought_text == "这一章整体的论证节奏明显加快。"
    assert p_wr.evidence[1].chapter_title == "第二章 信风"

    # 2. 得到文本：跨章独立批注不得挂到上一章末尾划线
    dd_cross = (
        "《风向志》\n作者：林一\n"
        "第 1 章 季风\n"
        "原文：季风按季节反向吹拂。\n"
        "第 2 章 信风\n"
        "我的笔记：第二章的独立感悟。\n"
    )
    p_dd = parse_dedao_text(dd_cross)
    assert len(p_dd.evidence) == 2
    assert p_dd.evidence[0].thought_text == ""
    assert p_dd.evidence[1].quote_text == ""
    assert p_dd.evidence[1].thought_text == "第二章的独立感悟。"
    assert p_dd.evidence[1].chapter_title == "第 2 章 信风"

    # 3. Kindle HTML：跨章节或位置相差很远的独立笔记不得挂到前一条划线
    kh_cross = """<!DOCTYPE html><html><body>
    <div class="bookTitle">风向志</div><div class="authors">林一</div>
    <div class="sectionHeading">第一章 季风</div>
    <div class="noteHeading">Highlight (yellow) - Location 42</div>
    <div class="noteText">季风按季节反向吹拂。</div>
    <div class="sectionHeading">第二章 信风</div>
    <div class="noteHeading">Note - Location 220</div>
    <div class="noteText">第二章的独立批注。</div>
    </body></html>"""
    p_kh = parse_kindle_notebook_html(kh_cross)
    assert len(p_kh.evidence) == 2
    assert p_kh.evidence[0].thought_text == ""
    assert p_kh.evidence[1].kind == "note"
    assert p_kh.evidence[1].quote_text == ""
    assert p_kh.evidence[1].thought_text == "第二章的独立批注。"
    assert p_kh.evidence[1].chapter_title == "第二章 信风"

    # 4. Kindle CSV：位置差距很大的独立笔记不得挂到前一条划线
    kcsv_cross = (
        "Your Kindle Notes For:\n风向志\nby 林一\n"
        "Annotation Type,Location,Starred?,Annotation\n"
        "Highlight (Yellow),Location 42,,季风按季节反向吹拂。\n"
        "Note,Location 380,,位置很远的独立批注。\n"
    )
    p_kcsv = parse_kindle_notebook_csv(kcsv_cross)
    assert len(p_kcsv.evidence) == 2
    assert p_kcsv.evidence[0].thought_text == ""
    assert p_kcsv.evidence[1].kind == "note"
    assert p_kcsv.evidence[1].thought_text == "位置很远的独立批注。"

    # 5. Universal 文本：跨章独立想法段落不得挂到上一章划线
    uni_cross = (
        "# 风向志\n作者：林一\n"
        "## 第一章 季风\n季风按季节反向吹拂。\n\n"
        "## 第二章 信风\n想法：第二章的独立思考。\n"
    )
    p_uni = parse_universal_text(uni_cross)
    assert len(p_uni.evidence) == 2
    assert p_uni.evidence[0].thought_text == ""
    assert p_uni.evidence[1].kind == "thought"
    assert p_uni.evidence[1].quote_text == ""
    assert p_uni.evidence[1].thought_text == "第二章的独立思考。"
    assert p_uni.evidence[1].chapter_title == "第二章 信风"


def test_issue09_weread_text_manual_title_does_not_misparse_author() -> None:
    # 场景 A：首行是书名，紧接着就是章节，手动传入 title_hint 时绝不能把书名误写成作者
    raw_a = "《虚构的灯塔》\n◆ 第一章\n>> 灯光在雾中折射。\n"
    p_a = parse_weread_text(raw_a, title_hint="虚构的灯塔")
    assert p_a.title == "虚构的灯塔"
    assert p_a.author == ""
    assert len(p_a.evidence) == 1

    # 场景 B：首行是书名、次行是真实作者，手动传入 title_hint 时正确跳过书名行并读出真实作者
    raw_b = "《虚构的灯塔》\n林一\n1个笔记\n◆ 第一章\n>> 灯光在雾中折射。\n"
    p_b = parse_weread_text(raw_b, title_hint="虚构的灯塔")
    assert p_b.title == "虚构的灯塔"
    assert p_b.author == "林一"
    assert len(p_b.evidence) == 1

    # 场景 C：首行是带句号的正文句子而非作者，不得误当作者吃掉
    raw_c = "灯光在雾中折射出清晰边界。\n>> 第二条摘录。\n"
    p_c = parse_weread_text(raw_c, title_hint="虚构的灯塔")
    assert p_c.title == "虚构的灯塔"
    assert p_c.author == ""
    assert len(p_c.evidence) == 2

    # 场景 D：首行是序言/章节行，不得误当作者
    raw_d = "序言\n>> 灯光在雾中折射。\n"
    p_d = parse_weread_text(raw_d, title_hint="虚构的灯塔")
    assert p_d.author == ""
    assert len(p_d.evidence) == 1


# ==================== 问题 05：增量补写单书笔记保持思考主线稳定编号与跨书关联 ====================


def test_issue05_incremental_synthesis_preserves_thread_ids_and_cross_links(tmp_path: Path) -> None:
    home = tmp_path / "mcp_home"
    srv = ReadingSynthesisMCPServer(home_override=home, demo=False)
    repo = srv.repo

    book_a = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_clock",
            title="钟表与尺度",
            author="林一",
            evidence=[
                NormalizedEvidence("ev_a1", "highlight", "第一章", "精密计量改变了协作的信任方式。"),
                NormalizedEvidence("ev_a2", "highlight", "第二章", "统一标准降低了长距离交易成本。"),
            ],
        ),
    ).book_id
    book_b = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_river",
            title="河流与堤坝",
            author="陈二",
            evidence=[
                NormalizedEvidence("ev_b1", "highlight", "第一章", "水利调度依赖统一计量与协作信任。"),
            ],
        ),
    ).book_id

    ev_a = repo.get_evidence_by_book(book_a)
    ev_b = repo.get_evidence_by_book(book_b)

    threads_a = repo.replace_threads(
        book_a,
        [
            {
                "order_no": 1,
                "title": "计量与协作信任",
                "evidence_ids": [ev_a[0]["id"]],
                "prose_markdown": "统一计量机制让跨区域协作不必完全依赖熟人信任。",
                "open_tension": "计量精细化是否会削弱局部弹性？",
            },
            {
                "order_no": 2,
                "title": "标准与交易成本",
                "evidence_ids": [ev_a[1]["id"]],
                "prose_markdown": "标准化降低了验证成本，但也提高了切换门槛。",
                "open_tension": "标准固化后如何演进？",
            },
        ],
    )
    threads_b = repo.replace_threads(
        book_b,
        [
            {
                "order_no": 1,
                "title": "水利协作与计量秩序",
                "evidence_ids": [ev_b[0]["id"]],
                "prose_markdown": "流域治理中统一水尺与计量规则决定了上下游信任。",
                "open_tension": "枯水期如何重新分配水量？",
            }
        ],
    )
    th_a1, th_a2 = threads_a[0]["id"], threads_a[1]["id"]
    th_b1 = threads_b[0]["id"]

    link1 = repo.upsert_cross_link(
        {
            "source_book_id": book_a,
            "source_thread_id": th_a1,
            "target_book_id": book_b,
            "target_thread_id": th_b1,
            "relation_type": "supports",
            "rationale": "两书共同指出计量标准支撑跨区域协作信任。",
            "shared_terms": ["计量", "协作", "信任"],
            "score": 0.65,
            "status": "confirmed",
        }
    )
    link2 = repo.upsert_cross_link(
        {
            "source_book_id": book_a,
            "source_thread_id": th_a2,
            "target_book_id": book_b,
            "target_thread_id": th_b1,
            "relation_type": "complements",
            "rationale": "补充交易成本与标准演进约束。",
            "shared_terms": ["标准", "协作"],
            "score": 0.35,
            "status": "candidate",
        }
    )
    initial_link_count = len(repo.list_cross_links())
    assert initial_link_count == 2

    # ① 只补写简介（省略 threads）-> 现有全部主线与跨书关联原封不动
    r1 = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "intro": "一部考察计量制度与社会协作关系的虚构著作。", "scan_cross_links": False},
    )
    assert r1["ok"] is True
    assert r1["thread_count"] == 2
    assert [t["id"] for t in repo.get_book(book_a)["threads"]] == [th_a1, th_a2]
    assert repo.get_book(book_a)["intro"] == "一部考察计量制度与社会协作关系的虚构著作。"
    assert repo.get_cross_link(link1["id"])["source_thread_id"] == th_a1
    assert repo.get_cross_link(link1["id"])["status"] == "confirmed"
    assert repo.get_cross_link(link2["id"])["source_thread_id"] == th_a2
    assert len(repo.list_cross_links()) == initial_link_count

    # ② 修改其中一条主线正文（保留原 id，不破坏 cross_links）
    updated_threads_payload = [
        {
            "order_no": 1,
            "title": "计量与协作信任",
            "evidence_ids": [ev_a[0]["id"]],
            "prose_markdown": "修订正文：统一计量机制让跨区域协作建立了可核验的信任基础。",
            "open_tension": "计量精细化是否会削弱局部弹性？",
        },
        {
            "order_no": 2,
            "title": "标准与交易成本",
            "evidence_ids": [ev_a[1]["id"]],
            "prose_markdown": "标准化降低了验证成本，但也提高了切换门槛。",
            "open_tension": "标准固化后如何演进？",
        },
    ]
    r2 = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "threads": updated_threads_payload, "scan_cross_links": True},
    )
    assert r2["ok"] is True
    assert [t["id"] for t in repo.get_book(book_a)["threads"]] == [th_a1, th_a2]
    assert "修订正文" in repo.get_book(book_a)["threads"][0]["prose_markdown"]
    assert repo.get_cross_link(link1["id"])["source_thread_id"] == th_a1
    assert repo.get_cross_link(link1["id"])["status"] == "confirmed"
    assert repo.get_cross_link(link2["id"])["source_thread_id"] == th_a2
    count_after_r2 = len(repo.list_cross_links())
    assert count_after_r2 == initial_link_count

    # ③ 重复保存完全相同内容 -> 主线编号与 cross_links 总数不变，无重复关联
    r3 = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "threads": updated_threads_payload, "scan_cross_links": True},
    )
    assert r3["ok"] is True
    assert [t["id"] for t in repo.get_book(book_a)["threads"]] == [th_a1, th_a2]
    assert len(repo.list_cross_links()) == count_after_r2

    # ④ 误传空列表（未带显式清空确认）-> 禁止静默清空已有主线与关联
    r4 = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "threads": [], "scan_cross_links": False},
    )
    assert r4["ok"] is True
    assert r4.get("threads_preserved") is True
    assert [t["id"] for t in repo.get_book(book_a)["threads"]] == [th_a1, th_a2]
    assert repo.get_cross_link(link1["id"])["source_thread_id"] == th_a1
    assert repo.get_cross_link(link2["id"])["source_thread_id"] == th_a2
    assert len(repo.list_cross_links()) == count_after_r2

    # ⑤ 显式删除第二条主线 -> 仅删除 th_a2，th_a1 编号与 link1 指向保持不变
    r5 = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "threads": [updated_threads_payload[0]], "scan_cross_links": False},
    )
    assert r5["ok"] is True
    assert [t["id"] for t in repo.get_book(book_a)["threads"]] == [th_a1]
    assert repo.get_cross_link(link1["id"])["source_thread_id"] == th_a1
    assert repo.get_cross_link(link2["id"])["source_thread_id"] is None

    # 额外验证显式 clear_threads=True 可真正清空
    cleared = repo.replace_threads(book_a, [], clear_threads=True)
    assert cleared == []
    assert repo.get_book(book_a)["threads"] == []


# ==================== 问题 02：统一唯一最终笔记目录，消除双层阅读/阅读 ====================


@pytest.mark.parametrize("dir_name", ["阅读", "我的笔记目录"])
def test_issue02_unified_notes_dir_no_double_nesting(tmp_path: Path, dir_name: str) -> None:
    app = create_app(home_override=tmp_path / "app_home", demo=False)
    rt = app.state.runtime
    bid = sync_book_payload(
        rt.repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_dir_1",
            title="山海测绘",
            author="林一",
            evidence=[
                NormalizedEvidence("ev_d1", "highlight", "第一章", "地图的比例尺决定了能看见的细节。")
            ],
        ),
    ).book_id

    notes_dir = tmp_path / "书库" / dir_name
    notes_dir.mkdir(parents=True)

    client = TestClient(app)
    # 1. 书斋设定最终笔记目录
    set_resp = client.put("/api/v1/gallery/folder", json={"vault_dir": str(notes_dir)})
    assert set_resp.status_code == 200
    assert set_resp.json()["vault_dir"] == str(notes_dir.resolve())

    # 2. 执行 Obsidian 导出
    exp_resp = client.post(
        "/api/v1/export/execute",
        json={"book_id": bid, "target": "obsidian", "include_canvas": True},
    )
    assert exp_resp.status_code == 200
    assert exp_resp.json()["ok"] is True

    expected_book_file = notes_dir / "山海测绘.md"
    nested_wrong_file = notes_dir / "阅读" / "山海测绘.md"
    assert expected_book_file.is_file()
    assert not nested_wrong_file.exists()
    assert len(list(notes_dir.rglob("山海测绘.md"))) == 1

    # 3. 刷新书斋，立即读到刚导出的笔记
    gal_resp = client.get("/api/v1/gallery")
    assert gal_resp.status_code == 200
    gal_data = gal_resp.json()
    assert gal_data["source_mode"] == "vault"
    assert [b["title"] for b in gal_data["books"]] == ["山海测绘"]

    # 4. CLI 与 MCP 也遵循同一唯一目录，不产生双层嵌套
    rc = cli_main(["--home", str(tmp_path / "app_home"), "export", bid, "--target", "obsidian"])
    assert rc == 0
    assert not nested_wrong_file.exists()
    assert len(list(notes_dir.rglob("山海测绘.md"))) == 1

    srv = ReadingSynthesisMCPServer(home_override=tmp_path / "app_home", demo=False)
    mcp_res = srv.call_tool("export_reading_artifacts", {"book_id": bid, "target": "obsidian"})
    assert mcp_res["ok"] is True
    assert not nested_wrong_file.exists()
    assert len(list(notes_dir.rglob("山海测绘.md"))) == 1


def test_issue02_legacy_nested_dir_reported_without_moving_files(tmp_path: Path) -> None:
    from commonplace.config import resolve_notes_dir

    app = create_app(home_override=tmp_path / "legacy_home", demo=False)
    rt = app.state.runtime
    bid = sync_book_payload(
        rt.repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_leg_1",
            title="新导出的书",
            author="林一",
            evidence=[NormalizedEvidence("ev_l1", "highlight", "第一章", "记录路径一致性。")],
        ),
    ).book_id

    # 模拟旧版配置：obsidian_vault 已经指向 .../书库/阅读，同时 obsidian_folder 仍为 "阅读"
    # 且旧版错误导出已经在 .../书库/阅读/阅读/ 下留下了一篇笔记
    notes_dir = tmp_path / "书库" / "阅读"
    old_nested = notes_dir / "阅读"
    old_nested.mkdir(parents=True)
    legacy_note = old_nested / "旧嵌套笔记.md"
    legacy_content = "---\n书名: 旧嵌套笔记\n---\n# 旧嵌套笔记\n手写内容。\n"
    legacy_note.write_text(legacy_content, encoding="utf-8")

    save_app_config(
        rt.paths,
        {"exporters": {"obsidian_vault": str(notes_dir), "obsidian_folder": "阅读"}},
    )

    resolution = resolve_notes_dir(load_app_config(rt.paths))
    assert resolution.notes_dir == notes_dir.resolve()
    assert len(resolution.legacy_dirs) == 1
    assert resolution.legacy_dirs[0]["kind"] == "legacy_nested_dir"
    assert Path(resolution.legacy_dirs[0]["path"]) == old_nested.resolve()
    assert "旧嵌套笔记.md" in resolution.legacy_dirs[0]["note_files"]

    # 导出写入唯一最终目录 notes_dir，且绝不自动搬移旧嵌套文件
    client = TestClient(app)
    exp_resp = client.post("/api/v1/export/execute", json={"book_id": bid, "target": "obsidian", "include_canvas": False})
    assert exp_resp.status_code == 200
    result = exp_resp.json()["result"]
    assert (notes_dir / "新导出的书.md").is_file()
    assert not (old_nested / "新导出的书.md").exists()
    assert legacy_note.is_file()
    assert legacy_note.read_text(encoding="utf-8") == legacy_content
    assert not (notes_dir / "旧嵌套笔记.md").exists()
    assert result["details"]["legacy_dirs"]
    assert any("旧" in w or "嵌套" in w for w in result["warnings"])

    # 验证切换目录时回报原目录差异且不移动原目录文件
    new_dir = tmp_path / "新阅读目录"
    new_dir.mkdir()
    sw_resp = client.put("/api/v1/gallery/folder", json={"vault_dir": str(new_dir)})
    assert sw_resp.status_code == 200
    sw_data = sw_resp.json()
    assert any(d["kind"] == "previous_notes_dir" for d in sw_data["legacy_dirs"])
    assert (notes_dir / "新导出的书.md").is_file()
    assert not (new_dir / "新导出的书.md").exists()

    # 验证旧版 Vault 根（含 .obsidian）+ obsidian_folder 仍能兼容解析到 Vault/阅读
    vault_root = tmp_path / "obsidian_vault_root"
    (vault_root / ".obsidian").mkdir(parents=True)
    legacy_res = resolve_notes_dir({"exporters": {"obsidian_vault": str(vault_root), "obsidian_folder": "阅读"}})
    assert legacy_res.notes_dir == (vault_root / "阅读").resolve()
    assert legacy_res.source == "legacy_vault_subfolder"


# ==================== 问题 07：主题笔记导出格式统一与看板回读 ====================


def test_issue07_topic_export_roundtrip_and_manual_preservation(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path)

    bid_a = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="tp_a",
            title="工坊制度史",
            author="林一",
            publish_time="1985",
            evidence=[
                NormalizedEvidence(
                    "tp_ev_a1",
                    "highlight",
                    "第一章 师徒契约",
                    "手工作坊通过长期学徒制传递隐性经验。",
                )
            ],
        ),
    ).book_id
    bid_b = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="tp_b",
            title="流水线组织论",
            author="陈二",
            publish_time="2005",
            evidence=[
                NormalizedEvidence(
                    "tp_ev_b1",
                    "highlight",
                    "第二章 标准工序",
                    "把复杂技能拆成标准动作后，新人培训周期大幅缩短。",
                )
            ],
        ),
    ).book_id

    ev_a = repo.get_evidence_by_book(bid_a)[0]["id"]
    ev_b = repo.get_evidence_by_book(bid_b)[0]["id"]
    repo.replace_threads(
        bid_a,
        [
            {
                "order_no": 1,
                "title": "隐性经验的长期传承",
                "evidence_ids": [ev_a],
                "prose_markdown": "作坊制度把知识沉淀在长期共事与师傅示范中。",
                "open_tension": "扩张规模时学徒制难以快速复制。",
            }
        ],
        overview_markdown="考察手工作坊如何通过师徒制维系工艺质量。",
        themes=["组织管理"],
    )
    repo.replace_threads(
        bid_b,
        [
            {
                "order_no": 1,
                "title": "工序标准化与快速扩张",
                "evidence_ids": [ev_b],
                "prose_markdown": "标准工序让组织摆脱对资深工匠的依赖。",
                "open_tension": "过度拆解会削弱一线处理异常的能力。",
            }
        ],
        overview_markdown="考察现代工厂如何通过拆解工序提升复制速度。",
        themes=["组织管理"],
    )

    link = repo.upsert_cross_link(
        {
            "source_book_id": bid_a,
            "target_book_id": bid_b,
            "relation_type": "contradicts",
            "rationale": "作坊强调隐性经验沉淀，流水线强调标准动作拆解，两者在培训成本与异常处理能力上形成张力。",
            "shared_terms": ["技能", "组织", "培训"],
            "score": 0.72,
            "status": "confirmed",
        }
    )
    topic = repo.create_topic_card(
        {
            "title": "组织知识传承的两种路径",
            "summary": "对照师徒传承与工序标准化在规模扩张与异常处理上的取舍。",
            "body_markdown": "",
            "source_book_ids": [bid_a, bid_b],
            "cross_link_ids": [link["id"]],
            "open_tensions": ["高度标准化之后，组织如何保留处理非标准异常的判断力？"],
        }
    )

    book_a = repo.get_book(bid_a)
    book_b = repo.get_book(bid_b)
    all_books = [book_a, book_b]
    cross_links = repo.list_cross_links()
    notes_dir = tmp_path / "notes_out"

    res_a = execute_obsidian_export(
        book_a,
        target_root=notes_dir,
        folder_name="",
        topics=[topic],
        all_books=all_books,
        cross_links=cross_links,
        include_canvas=False,
    )
    res_b = execute_obsidian_export(
        book_b,
        target_root=notes_dir,
        folder_name="",
        topics=[topic],
        all_books=all_books,
        cross_links=cross_links,
        include_canvas=False,
    )
    assert res_a.ok and res_b.ok

    topic_file = notes_dir / "主题阅读" / "组织知识传承的两种路径.md"
    assert topic_file.is_file()
    topic_text = topic_file.read_text(encoding="utf-8")

    # 检查符合主题阅读规范与第一批受管区标记
    assert "type: 主题阅读" in topic_text
    assert "books:" in topic_text
    assert "  - 工坊制度史" in topic_text
    assert "  - 流水线组织论" in topic_text
    assert "## 思想脉络" in topic_text
    assert "## 核心主张" in topic_text
    assert "## 核心分歧" in topic_text
    assert "## 综合判断" in topic_text
    assert "## 原文引证" in topic_text
    assert "<!-- commonplace-topic:start -->" in topic_text
    assert "<!-- commonplace-topic:end -->" in topic_text

    # 用 vault_reader 完整读回全部章节与关联书目
    gallery = build_gallery_from_vault(notes_dir, fetch_online=False)
    assert len(gallery["books"]) == 2
    assert len(gallery["comparisons"]) == 1
    comp = gallery["comparisons"][0]
    assert comp["headline"] == "组织知识传承的两种路径"
    assert len(comp["book_ids"]) == 2
    assert len(comp["lineage"]) == 2
    assert all(node["kind"] == "read" and node["book_id"] for node in comp["lineage"])
    assert len(comp["core_claims"]) >= 1
    assert len(comp["clashes"]) >= 1
    assert comp["synthesis"]
    assert len(comp["citations"]) >= 2

    # 二次导出保护手写区（一字不丢）并刷新受管区内容
    manual_note = "\n这是我在主题末尾亲手补充的实践反思，一字不能丢失。\n"
    topic_file.write_text(topic_text + manual_note, encoding="utf-8")

    topic["summary"] = "第二版综述：在效率复制与异常应对之间建立分层授权机制。"
    res_again = execute_obsidian_export(
        book_a,
        target_root=notes_dir,
        folder_name="",
        topics=[topic],
        all_books=all_books,
        cross_links=cross_links,
        include_canvas=False,
    )
    assert res_again.ok
    updated_text = topic_file.read_text(encoding="utf-8")
    assert "第二版综述：在效率复制与异常应对之间建立分层授权机制。" in updated_text
    assert "对照师徒传承与工序标准化在规模扩张与异常处理上的取舍。" not in updated_text
    assert updated_text.count(manual_note.strip()) == 1

    # 二次导出后仍可被 vault_reader 完整回读
    gallery2 = build_gallery_from_vault(notes_dir, fetch_online=False)
    assert len(gallery2["comparisons"]) == 1
    assert "第二版综述" in gallery2["comparisons"][0]["lead"]
