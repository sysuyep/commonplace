"""PR #1 评审意见修复回归测试：旧书库重导迁移、Notion 第 0 批核对与 clear_threads 清空。"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from commonplace._http import SimpleResponse
from commonplace.config import get_app_paths
from commonplace.exporters.notion import build_notion_page_payload, execute_notion_export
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
from commonplace.ingestors.base import evidence_fingerprint, stable_hash
from commonplace.mcp_server import ReadingSynthesisMCPServer
from commonplace.models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from commonplace.storage import Database, LibraryRepository

ENV_KEYS_TO_CLEAR = (
    "COMMONPLACE_HOME",
    "READING_SYNTHESIS_HOME",
    "COMMONPLACE_LLM_API_KEY",
    "READING_SYNTHESIS_LLM_API_KEY",
    "OPENAI_API_KEY",
    "COMMONPLACE_WEREAD_API_KEY",
    "WEREAD_API_KEY",
    "COMMONPLACE_NOTION_TOKEN",
    "COMMONPLACE_NOTION_API_KEY",
    "NOTION_API_KEY",
    "COMMONPLACE_NOTION_BOOKS_DB_ID",
    "NOTION_BOOKS_DB_ID",
)


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "fake_home"))
    for key in ENV_KEYS_TO_CLEAR:
        monkeypatch.delenv(key, raising=False)


def _new_repo(tmp_path: Path, name: str = "home") -> tuple[Path, LibraryRepository]:
    paths = get_app_paths(tmp_path / name)
    return paths.home, LibraryRepository(Database(paths.db_file))


def _seed_legacy_book(
    repo: LibraryRepository,
    *,
    source_platform: str,
    external_book_id: str,
    title: str,
    author: str,
    chapters: list[dict[str, Any]],
    legacy_evidence: list[dict[str, Any]],
) -> tuple[str, list[str], list[str], str]:
    """按旧版 f16715c 格式直接入库书籍、划线（无 source_platform extra）、语境块与思考主线。"""
    book_id, _ = repo.upsert_book(
        {
            "title": title,
            "title_clean": title,
            "author": author,
            "source_platform": source_platform,
            "external_book_id": external_book_id,
            "status": "reading",
            "context_level": "L3",
        }
    )
    ch_map = repo.replace_chapters(book_id, chapters) if chapters else {}
    records: list[dict[str, Any]] = []
    for item in legacy_evidence:
        ch_title = str(item.get("chapter_title") or "")
        quote = str(item.get("quote_text") or "")
        thought = str(item.get("thought_text") or "")
        loc = str(item.get("location") or "")
        kind = str(item.get("kind") or ("thought" if thought else "highlight"))
        records.append(
            {
                "chapter_id": ch_map.get(ch_title),
                "chapter_title": ch_title,
                "kind": kind,
                "source_uid": str(item["source_uid"]),
                "quote_text": quote,
                "thought_text": thought,
                "location": loc,
                "created_at": item.get("created_at"),
                "fingerprint": evidence_fingerprint(
                    kind=kind,
                    chapter_title=ch_title,
                    quote_text=quote,
                    thought_text=thought,
                    location=loc,
                ),
                "extra": dict(item.get("extra") or {}),
            }
        )
    diff = repo.upsert_evidence_batch(book_id, records, mark_missing_deleted=False, kind_filter="personal")
    ev_ids = list(diff["added_ids"])
    ctx_ids: list[str] = []
    for idx, ev_id in enumerate(ev_ids, start=1):
        blk = repo.add_context_block(
            book_id=book_id,
            evidence_id=ev_id,
            context_level="L3_fulltext",
            source_label="本地电子书对齐",
            content_text=f"第 {idx} 条划线的完整前后文语境段落。",
        )
        ctx_ids.append(blk["id"])
    saved_threads = repo.replace_threads(
        book_id,
        [
            {
                "order_no": 1,
                "title": f"{title}核心主线",
                "evidence_ids": ev_ids,
                "prose_markdown": "结合全部旧版划线形成的思考主线。",
                "open_tension": "边界条件如何界定？",
            }
        ],
    )
    return book_id, ev_ids, ctx_ids, saved_threads[0]["id"]


def _assert_upgrade_preserved(
    repo: LibraryRepository,
    *,
    book_id: str,
    orig_ev_ids: list[str],
    orig_ctx_ids: list[str],
    orig_thread_id: str,
    expected_new_uids: list[str],
    diff: Any,
) -> None:
    assert diff.book_id == book_id
    assert diff.added == 0
    assert diff.deleted == 0
    assert diff.current_evidence == len(orig_ev_ids)

    book = repo.get_book(book_id)
    assert book is not None
    cur_ev = book["evidence"]
    assert len(cur_ev) == len(orig_ev_ids)
    assert {e["id"] for e in cur_ev} == set(orig_ev_ids)
    assert {e["source_uid"] for e in cur_ev} == set(expected_new_uids)
    assert all(e["has_context"] is True for e in cur_ev)

    cur_ctx_by_id = {c["id"]: c for c in book["context_blocks"]}
    assert set(cur_ctx_by_id.keys()) == set(orig_ctx_ids)
    assert {c["evidence_id"] for c in book["context_blocks"]} == set(orig_ev_ids)

    assert len(book["threads"]) == 1
    assert book["threads"][0]["id"] == orig_thread_id
    assert book["threads"][0]["evidence_ids"] == orig_ev_ids


# ==================== 修复 1：旧书库升级重导 source_uid 原地迁移 ====================


@pytest.mark.parametrize("mark_missing_deleted", [False, True])
def test_fix1_legacy_upgrade_all_five_parsers(tmp_path: Path, mark_missing_deleted: bool) -> None:
    _, repo = _new_repo(tmp_path, f"fix1_all_{mark_missing_deleted}")

    # 1. Kindle Clippings（包含高亮+笔记与独立笔记）
    kclip_raw = (
        "海港账簿 (林一)\n"
        "- 您在位置 #100-118的标注 | 添加于 2026年1月5日\n\n"
        "港口关税的透明度直接影响远洋船队的停靠意愿。\n"
        "==========\n"
        "海港账簿 (林一)\n"
        "- 您在位置 #118的笔记 | 添加于 2026年1月5日\n\n"
        "第一版批注\n"
        "==========\n"
        "海港账簿 (林一)\n"
        "- 您在位置 #320的笔记 | 添加于 2026年1月6日\n\n"
        "独立记录的港口维修观察。\n"
        "==========\n"
    )
    kclip_new = parse_kindle_clippings(kclip_raw)[0]
    kclip_legacy = [
        {
            "source_uid": f"kclip:{stable_hash('海港账簿', 'loc:100-118', '港口关税的透明度直接影响远洋船队的停靠意愿。'[:64])}",
            "kind": "thought",
            "chapter_title": "Kindle 剪贴集",
            "quote_text": "港口关税的透明度直接影响远洋船队的停靠意愿。",
            "thought_text": "第一版批注",
            "location": "loc:100-118",
        },
        {
            "source_uid": f"kclip_note:{stable_hash('海港账簿', 'loc:320-320', '独立记录的港口维修观察。'[:64])}",
            "kind": "note",
            "chapter_title": "Kindle 剪贴集",
            "quote_text": "",
            "thought_text": "独立记录的港口维修观察。",
            "location": "loc:320-320",
        },
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="kindle_clippings",
        external_book_id=kclip_new.external_book_id,
        title="海港账簿",
        author="林一",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "Kindle 剪贴集"}],
        legacy_evidence=kclip_legacy,
    )
    assert {e.source_uid for e in kclip_new.evidence} != {e["source_uid"] for e in kclip_legacy}
    diff = sync_book_payload(repo, kclip_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in kclip_new.evidence],
        diff=diff,
    )
    # 修改第一条批注后再次重导：更新落在同一个 evidence_id 上
    kclip_edited = parse_kindle_clippings(kclip_raw.replace("第一版批注", "第二版修订批注"))[0]
    diff_edit = sync_book_payload(repo, kclip_edited, mark_missing_deleted=mark_missing_deleted)
    assert diff_edit.added == 0 and diff_edit.modified == 1 and diff_edit.deleted == 0
    assert diff_edit.modified_ids == [ev_ids[0]]
    book_after_edit = repo.get_book(bid)
    assert book_after_edit is not None
    by_id_after_edit = {e["id"]: e for e in book_after_edit["evidence"]}
    assert ev_ids[0] in by_id_after_edit
    assert by_id_after_edit[ev_ids[0]]["thought_text"] == "第二版修订批注"
    assert by_id_after_edit[ev_ids[0]]["has_context"] is True

    # 2. Kindle HTML
    khtml_raw = """<!DOCTYPE html><html><body>
    <div class="bookTitle">风帆法则</div><div class="authors">陈二</div>
    <div class="sectionHeading">第一章 帆面角度</div>
    <div class="noteHeading">Highlight (yellow) - Location 42</div>
    <div class="noteText">逆风航行需要连续折返借力。</div>
    <div class="noteHeading">Note - Location 43</div>
    <div class="noteText">原HTML批注</div>
    </body></html>"""
    khtml_new = parse_kindle_notebook_html(khtml_raw)
    khtml_legacy = [
        {
            "source_uid": f"khtml:{stable_hash('风帆法则', '第一章 帆面角度', 'loc:42-42', '逆风航行需要连续折返借力。'[:64])}",
            "kind": "thought",
            "chapter_title": "第一章 帆面角度",
            "quote_text": "逆风航行需要连续折返借力。",
            "thought_text": "原HTML批注",
            "location": "loc:42-42",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="kindle_html",
        external_book_id=khtml_new.external_book_id,
        title="风帆法则",
        author="陈二",
        chapters=[{"chapter_uid": "khtml_ch_1", "chapter_idx": 1, "title": "第一章 帆面角度"}],
        legacy_evidence=khtml_legacy,
    )
    diff = sync_book_payload(repo, khtml_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in khtml_new.evidence],
        diff=diff,
    )

    # 3. Kindle CSV
    kcsv_raw = (
        "Your Kindle Notes For:\n灯塔日志\nby 周三\n"
        "Annotation Type,Location,Starred?,Annotation\n"
        "Highlight (Yellow),Location 88,,雾天灯塔需要同步鸣笛。\n"
        "Note,Location 89,,声光互补\n"
    )
    kcsv_new = parse_kindle_notebook_csv(kcsv_raw)
    kcsv_legacy = [
        {
            "source_uid": f"kcsv:{stable_hash('灯塔日志', 'Location 88', '雾天灯塔需要同步鸣笛。'[:64])}",
            "kind": "thought",
            "chapter_title": "Kindle 笔记",
            "quote_text": "雾天灯塔需要同步鸣笛。",
            "thought_text": "声光互补",
            "location": "Location 88",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="kindle_csv",
        external_book_id=kcsv_new.external_book_id,
        title="灯塔日志",
        author="周三",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "Kindle 笔记"}],
        legacy_evidence=kcsv_legacy,
    )
    diff = sync_book_payload(repo, kcsv_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in kcsv_new.evidence],
        diff=diff,
    )

    # 4. 微信读书文本（同时包含旧版无前缀裸哈希与旧版 wrtxt: 哈希及全书点评）
    wr_raw = (
        "《潮汐手记》\n吴四\n3个笔记\n"
        "◆ 第一章 潮差\n"
        ">> 河口潮差决定了内河吃水上限。\n"
        "想法：老版本批注\n"
        ">> 引航员依靠经验判断暗流边界。\n"
        "点评\n"
        "全书视角扎实。\n"
    )
    wr_new = parse_weread_text(wr_raw)
    wr_legacy = [
        {
            # 模拟旧版无 wrtxt: 前缀的裸 16 位十六进制哈希
            "source_uid": stable_hash("thought", "第一章 潮差", "河口潮差决定了内河吃水上限。"[:64], "老版本批注"[:48]),
            "kind": "thought",
            "chapter_title": "第一章 潮差",
            "quote_text": "河口潮差决定了内河吃水上限。",
            "thought_text": "老版本批注",
        },
        {
            "source_uid": f"wrtxt:{stable_hash('潮汐手记', '第一章 潮差', '引航员依靠经验判断暗流边界。'[:80])}",
            "kind": "highlight",
            "chapter_title": "第一章 潮差",
            "quote_text": "引航员依靠经验判断暗流边界。",
            "thought_text": "",
        },
        {
            "source_uid": f"wrtxt:{stable_hash('潮汐手记', 'review', '全书视角扎实。'[:80])}",
            "kind": "thought",
            "chapter_title": "全书点评",
            "quote_text": "",
            "thought_text": "全书视角扎实。",
        },
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="weread_text",
        external_book_id=wr_new.external_book_id,
        title="潮汐手记",
        author="吴四",
        chapters=[
            {"chapter_uid": "wrtxt_ch_1", "chapter_idx": 1, "title": "第一章 潮差"},
            {"chapter_uid": "wrtxt_ch_2", "chapter_idx": 2, "title": "全书点评"},
        ],
        legacy_evidence=wr_legacy,
    )
    diff = sync_book_payload(repo, wr_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in wr_new.evidence],
        diff=diff,
    )

    # 5. 得到无 id JSON 与得到文本
    dd_json_data = {
        "title": "工坊制度史",
        "author": "郑五",
        "notes": [
            {"chapter": "第一章 行会", "quote": "学徒年限保障了工艺传承的稳定性。", "note": "旧得到笔记"},
            {"chapter": "第二章 检验", "quote": "公开印记使买方易于追溯质量责任。"},
        ],
    }
    dd_json_new = parse_dedao_json(dd_json_data)
    dd_json_legacy = [
        {
            "source_uid": f"dedao:{stable_hash('工坊制度史', '第一章 行会', '学徒年限保障了工艺传承的稳定性。'[:64], '旧得到笔记'[:48], 1)}",
            "kind": "thought",
            "chapter_title": "第一章 行会",
            "quote_text": "学徒年限保障了工艺传承的稳定性。",
            "thought_text": "旧得到笔记",
        },
        {
            "source_uid": f"dedao:{stable_hash('工坊制度史', '第二章 检验', '公开印记使买方易于追溯质量责任。'[:64], ''[:48], 2)}",
            "kind": "highlight",
            "chapter_title": "第二章 检验",
            "quote_text": "公开印记使买方易于追溯质量责任。",
            "thought_text": "",
        },
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="dedao",
        external_book_id=dd_json_new.external_book_id,
        title="工坊制度史",
        author="郑五",
        chapters=[
            {"chapter_uid": "dedao_ch_1", "chapter_idx": 1, "title": "第一章 行会"},
            {"chapter_uid": "dedao_ch_2", "chapter_idx": 2, "title": "第二章 检验"},
        ],
        legacy_evidence=dd_json_legacy,
    )
    diff = sync_book_payload(repo, dd_json_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in dd_json_new.evidence],
        diff=diff,
    )

    dd_txt_raw = "《盐运笔记》\n作者：冯六\n第 1 章 官引\n原文：盐引流转加速了区域票号兴起。\n我的笔记：货币信用雏形\n"
    dd_txt_new = parse_dedao_text(dd_txt_raw)
    dd_txt_legacy = [
        {
            "source_uid": f"dedao:{stable_hash('盐运笔记', '第 1 章 官引', '盐引流转加速了区域票号兴起。'[:72])}",
            "kind": "thought",
            "chapter_title": "第 1 章 官引",
            "quote_text": "盐引流转加速了区域票号兴起。",
            "thought_text": "货币信用雏形",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="dedao",
        external_book_id=dd_txt_new.external_book_id,
        title="盐运笔记",
        author="冯六",
        chapters=[{"chapter_uid": "dedao_ch_1", "chapter_idx": 1, "title": "第 1 章 官引"}],
        legacy_evidence=dd_txt_legacy,
    )
    diff = sync_book_payload(repo, dd_txt_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in dd_txt_new.evidence],
        diff=diff,
    )

    # 6. Apple Books 无 UUID SQLite 与导出文本
    bk_db = tmp_path / f"BKLibrary_{mark_missing_deleted}.sqlite"
    ae_db = tmp_path / f"AEAnnotation_{mark_missing_deleted}.sqlite"
    c1 = sqlite3.connect(bk_db)
    c1.execute(
        "CREATE TABLE ZBKLIBRARYASSET (ZASSETID TEXT, ZTITLE TEXT, ZAUTHOR TEXT, ZREADINGPROGRESS REAL, ZISFINISHED INT, ZGENRE TEXT)"
    )
    c1.execute("INSERT INTO ZBKLIBRARYASSET VALUES ('ab_asset_1', '木桥构造', '孙七', 0.6, 0, '建筑')")
    c1.commit()
    c1.close()
    c2 = sqlite3.connect(ae_db)
    c2.execute(
        "CREATE TABLE ZAEANNOTATION (ZANNOTATIONUUID TEXT, ZANNOTATIONASSETID TEXT, ZANNOTATIONSELECTEDTEXT TEXT, "
        "ZANNOTATIONREPRESENTATIVETEXT TEXT, ZANNOTATIONNOTE TEXT, ZANNOTATIONLOCATION TEXT, "
        "ZFUTUREPROOFING5 TEXT, ZANNOTATIONCREATIONDATE REAL, ZANNOTATIONDELETED INT)"
    )
    c2.execute(
        "INSERT INTO ZAEANNOTATION VALUES ('', 'ab_asset_1', '叠梁结构能够显著增大无柱跨度。', '', '旧苹果笔记', 'cfi(12)', '第一章 桁架', 790000001.0, 0)"
    )
    c2.commit()
    c2.close()
    ab_sql_new = read_apple_books_sqlite(bk_db_path=bk_db, ae_db_path=ae_db)[0]
    ab_sql_legacy = [
        {
            "source_uid": f"ab:{stable_hash('ab_asset_1', '叠梁结构能够显著增大无柱跨度。'[:64], '旧苹果笔记'[:48])}",
            "kind": "thought",
            "chapter_title": "第一章 桁架",
            "quote_text": "叠梁结构能够显著增大无柱跨度。",
            "thought_text": "旧苹果笔记",
            "location": "cfi(12)",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="apple_books",
        external_book_id="ab_asset_1",
        title="木桥构造",
        author="孙七",
        chapters=[{"chapter_uid": "ab_ch_1", "chapter_idx": 1, "title": "第一章 桁架"}],
        legacy_evidence=ab_sql_legacy,
    )
    diff = sync_book_payload(repo, ab_sql_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in ab_sql_new.evidence],
        diff=diff,
    )

    ab_txt_raw = (
        "摘录来自《星盘手稿》\n钱八\n\n"
        "赤道坐标系便于跨纬度观测记录。\n\n"
        "铜盘刻度在恒温室内最为稳定。\n\n"
        "此材料可能受版权保护。"
    )
    ab_txt_new = parse_apple_books_export(ab_txt_raw)
    ab_txt_legacy = [
        {
            "source_uid": f"abtxt:{stable_hash('星盘手稿', 2, '赤道坐标系便于跨纬度观测记录。'[:64])}",
            "kind": "highlight",
            "chapter_title": "Apple Books 摘录",
            "quote_text": "赤道坐标系便于跨纬度观测记录。",
        },
        {
            "source_uid": f"abtxt:{stable_hash('星盘手稿', 3, '铜盘刻度在恒温室内最为稳定。'[:64])}",
            "kind": "highlight",
            "chapter_title": "Apple Books 摘录",
            "quote_text": "铜盘刻度在恒温室内最为稳定。",
        },
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="apple_books",
        external_book_id=ab_txt_new.external_book_id,
        title="星盘手稿",
        author="钱八",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "Apple Books 摘录"}],
        legacy_evidence=ab_txt_legacy,
    )
    diff = sync_book_payload(repo, ab_txt_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in ab_txt_new.evidence],
        diff=diff,
    )

    # 7. Readwise CSV（含 Highlight ID 与不含 Highlight ID）
    rw_no_id_csv = (
        "Book Title,Book Author,Chapter,Location,Highlight,Note\n"
        "山谷气候志,赵九,第一章,15,冷空气夜间沿山坡下沉形成逆温层,山地微气候\n"
    )
    rw_no_id_new = parse_readwise_csv(rw_no_id_csv)[0]
    rw_no_id_legacy = [
        {
            "source_uid": f"rw:{stable_hash('山谷气候志', '15', '冷空气夜间沿山坡下沉形成逆温层'[:64], 1)}",
            "kind": "thought",
            "chapter_title": "第一章",
            "quote_text": "冷空气夜间沿山坡下沉形成逆温层",
            "thought_text": "山地微气候",
            "location": "15",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="readwise_csv",
        external_book_id=rw_no_id_new.external_book_id,
        title="山谷气候志",
        author="赵九",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "第一章"}],
        legacy_evidence=rw_no_id_legacy,
    )
    diff = sync_book_payload(repo, rw_no_id_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in rw_no_id_new.evidence],
        diff=diff,
    )

    rw_with_id_csv = (
        "Highlight ID,Book Title,Book Author,Chapter,Location,Highlight,Note\n"
        "99887766,河道测绘,李十,第二章,48,弯道凹岸流速高于凸岸容易发生冲刷,水文笔记\n"
    )
    rw_with_id_new = parse_readwise_csv(rw_with_id_csv)[0]
    assert rw_with_id_new.evidence[0].source_uid == "99887766"
    rw_with_id_legacy = [
        {
            "source_uid": f"rw:{stable_hash('河道测绘', '48', '弯道凹岸流速高于凸岸容易发生冲刷'[:64], 1)}",
            "kind": "thought",
            "chapter_title": "第二章",
            "quote_text": "弯道凹岸流速高于凸岸容易发生冲刷",
            "thought_text": "水文笔记",
            "location": "48",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="readwise_csv",
        external_book_id=rw_with_id_new.external_book_id,
        title="河道测绘",
        author="李十",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "第二章"}],
        legacy_evidence=rw_with_id_legacy,
    )
    diff = sync_book_payload(repo, rw_with_id_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=["99887766"],
        diff=diff,
    )

    # 8. 通用文本
    uni_raw = "# 驿道考\n作者：王十一\n## 第一章 里程\n驿站间距受日行马程与水源分布共同制约。\n想法：补给约束\n"
    uni_new = parse_universal_text(uni_raw)
    uni_legacy = [
        {
            "source_uid": f"uni:{stable_hash('驿道考', '第一章 里程', '驿站间距受日行马程与水源分布共同制约。'[:64], '补给约束'[:48])}",
            "kind": "thought",
            "chapter_title": "第一章 里程",
            "quote_text": "驿站间距受日行马程与水源分布共同制约。",
            "thought_text": "补给约束",
        }
    ]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="universal",
        external_book_id=uni_new.external_book_id,
        title="驿道考",
        author="王十一",
        chapters=[{"chapter_uid": "uni_ch_1", "chapter_idx": 1, "title": "第一章 里程"}],
        legacy_evidence=uni_legacy,
    )
    diff = sync_book_payload(repo, uni_new, mark_missing_deleted=mark_missing_deleted)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in uni_new.evidence],
        diff=diff,
    )


def test_fix1_duplicate_sentences_one_to_one_migration_and_prepend(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "fix1_dup_prepend")

    # 场景 A：旧书中同一句子出现 2 次（旧版带列表序号 idx），升级重导必须一对一迁移，不坍缩也不翻倍
    dup_quote = "制度惯性往往比技术更新延续更久。"
    dd_legacy = [
        {
            "source_uid": f"dedao:{stable_hash('制度余波', '第一章', dup_quote[:64], '', 1)}",
            "kind": "highlight",
            "chapter_title": "第一章",
            "quote_text": dup_quote,
        },
        {
            "source_uid": f"dedao:{stable_hash('制度余波', '第一章', dup_quote[:64], '', 2)}",
            "kind": "highlight",
            "chapter_title": "第一章",
            "quote_text": dup_quote,
        },
    ]
    dd_new = parse_dedao_json(
        {
            "title": "制度余波",
            "author": "林一",
            "notes": [
                {"chapter": "第一章", "quote": dup_quote},
                {"chapter": "第一章", "quote": dup_quote},
            ],
        }
    )
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="dedao",
        external_book_id=dd_new.external_book_id,
        title="制度余波",
        author="林一",
        chapters=[{"chapter_uid": "dedao_ch_1", "chapter_idx": 1, "title": "第一章"}],
        legacy_evidence=dd_legacy,
    )
    diff = sync_book_payload(repo, dd_new, mark_missing_deleted=True)
    _assert_upgrade_preserved(
        repo,
        book_id=bid,
        orig_ev_ids=ev_ids,
        orig_ctx_ids=ctx_ids,
        orig_thread_id=th_id,
        expected_new_uids=[e.source_uid for e in dd_new.evidence],
        diff=diff,
    )
    book = repo.get_book(bid)
    assert book is not None
    by_id = {e["id"]: e for e in book["evidence"]}
    # 验证 FIFO 一对一迁移顺序
    assert by_id[ev_ids[0]]["source_uid"] == dd_new.evidence[0].source_uid
    assert by_id[ev_ids[1]]["source_uid"] == dd_new.evidence[1].source_uid

    # 场景 B：升级重导同时在前部新增 1 条划线 -> 旧记录保留原 evidence_id 并迁移，新增仅入库 1 条
    ab_raw_old_quotes = ["第一条旧摘录讨论港口仓储。", "第二条旧摘录讨论商船保险。"]
    ab_legacy = [
        {
            "source_uid": f"abtxt:{stable_hash('商船手记', idx, q[:64])}",
            "kind": "highlight",
            "chapter_title": "Apple Books 摘录",
            "quote_text": q,
        }
        for idx, q in enumerate(ab_raw_old_quotes, start=2)
    ]
    ab_prepended_text = (
        "摘录来自《商船手记》\n陈二\n\n"
        "前部新增的开篇摘录。\n\n"
        "第一条旧摘录讨论港口仓储。\n\n"
        "第二条旧摘录讨论商船保险。\n\n"
        "此材料可能受版权保护。"
    )
    ab_new = parse_apple_books_export(ab_prepended_text)
    bid2, ev_ids2, ctx_ids2, th_id2 = _seed_legacy_book(
        repo,
        source_platform="apple_books",
        external_book_id=ab_new.external_book_id,
        title="商船手记",
        author="陈二",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "Apple Books 摘录"}],
        legacy_evidence=ab_legacy,
    )
    diff2 = sync_book_payload(repo, ab_new, mark_missing_deleted=True)
    assert diff2.added == 1
    assert diff2.modified == 0
    assert diff2.deleted == 0
    assert diff2.current_evidence == 3
    book2 = repo.get_book(bid2)
    assert book2 is not None
    assert set(ev_ids2).issubset({e["id"] for e in book2["evidence"]})
    assert {c["id"] for c in book2["context_blocks"]} == set(ctx_ids2)
    assert book2["threads"][0]["id"] == th_id2
    assert book2["threads"][0]["evidence_ids"] == ev_ids2


def test_fix1_cross_platform_isolation_and_soft_deleted_uid_collision(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "fix1_iso_collision")
    shared_quote = "同一本书中跨平台划出的完全相同正文句子。"

    # 场景 A：同书既有 Kindle 划线又有微信读书相同正文划线，绝不跨平台错认
    k_raw = (
        "双平台共读 (林一)\n"
        "- 您在位置 #50-60的标注 | 添加于 2026年2月1日\n\n"
        f"{shared_quote}\n"
        "==========\n"
    )
    k_payload = parse_kindle_clippings(k_raw)[0]
    bid, k_ev_ids, _, _ = _seed_legacy_book(
        repo,
        source_platform="kindle_clippings",
        external_book_id=k_payload.external_book_id,
        title="双平台共读",
        author="林一",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "Kindle 剪贴集"}],
        legacy_evidence=[
            {
                "source_uid": f"kclip:{stable_hash('双平台共读', 'loc:50-60', shared_quote[:64])}",
                "kind": "highlight",
                "chapter_title": "Kindle 剪贴集",
                "quote_text": shared_quote,
                "location": "loc:50-60",
            }
        ],
    )
    wr_raw = f"《双平台共读》\n林一\n1个笔记\n◆ 第一章\n>> {shared_quote}\n"
    wr_payload = parse_weread_text(wr_raw)
    diff_wr = sync_book_payload(repo, wr_payload, mark_missing_deleted=True)
    assert diff_wr.book_id == bid
    assert diff_wr.added == 1
    assert diff_wr.deleted == 0
    book = repo.get_book(bid)
    assert book is not None
    assert len(book["evidence"]) == 2
    by_id = {e["id"]: e for e in book["evidence"]}
    # Kindle 旧行保持未被微信读书认领或误删
    assert k_ev_ids[0] in by_id
    assert by_id[k_ev_ids[0]]["source_uid"].startswith("kclip:")

    # 场景 B：目标新 source_uid 被同书一条已软删历史行占用时，迁移不抛出 IntegrityError 且保留活跃原行
    uni_raw = "# 冲突防护测试\n作者：周三\n## 第一章\n测试软删行冲突避让机制。\n"
    uni_new = parse_universal_text(uni_raw)
    new_uid = uni_new.evidence[0].source_uid
    old_uid = f"uni:{stable_hash('冲突防护测试', '第一章', '测试软删行冲突避让机制。'[:64], '')}"
    bid_col, active_ev_ids, ctx_ids_col, th_id_col = _seed_legacy_book(
        repo,
        source_platform="universal",
        external_book_id=uni_new.external_book_id,
        title="冲突防护测试",
        author="周三",
        chapters=[{"chapter_uid": "uni_ch_1", "chapter_idx": 1, "title": "第一章"}],
        legacy_evidence=[
            {
                "source_uid": old_uid,
                "kind": "highlight",
                "chapter_title": "第一章",
                "quote_text": "测试软删行冲突避让机制。",
            }
        ],
    )
    # 人工插入一条已软删但占用 new_uid 的历史行
    with repo.db.transaction() as conn:
        conn.execute(
            """
            INSERT INTO evidence_items (
                id, book_id, chapter_id, chapter_title, kind, source_uid,
                quote_text, thought_text, location, created_at,
                fingerprint, is_deleted, ambiguity_score, extra_json
            ) VALUES (?, ?, NULL, '第一章', 'highlight', ?, '旧软删记录', '', '', '2026-01-01T00:00:00+00:00', 'fp_old', 1, 0.0, '{}')
            """,
            ("ev_deleted_clash", bid_col, new_uid),
        )
    diff_col = sync_book_payload(repo, uni_new, mark_missing_deleted=False)
    _assert_upgrade_preserved(
        repo,
        book_id=bid_col,
        orig_ev_ids=active_ev_ids,
        orig_ctx_ids=ctx_ids_col,
        orig_thread_id=th_id_col,
        expected_new_uids=[new_uid],
        diff=diff_col,
    )


def test_fix1_legacy_upgrade_with_simultaneous_note_edit_and_chapter_guard(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "fix1_tier2_guard")

    # 场景 A：升级重导同时修改了批注且旧行章节为默认占位名，二级匹配仍原地迁移并更新批注
    kclip_raw = (
        "运河水闸志 (林一)\n"
        "- 您在位置 #210-225的标注 | 添加于 2026年2月10日\n\n"
        "双级船闸通过分阶蓄水降低船闸结构承压。\n"
        "==========\n"
        "运河水闸志 (林一)\n"
        "- 您在位置 #225的笔记 | 添加于 2026年2月10日\n\n"
        "升级同期修订的新批注\n"
        "==========\n"
    )
    kclip_new = parse_kindle_clippings(kclip_raw)[0]
    bid, ev_ids, ctx_ids, th_id = _seed_legacy_book(
        repo,
        source_platform="kindle_clippings",
        external_book_id=kclip_new.external_book_id,
        title="运河水闸志",
        author="林一",
        chapters=[{"chapter_uid": "auto_1", "chapter_idx": 1, "title": "未分章节"}],
        legacy_evidence=[
            {
                "source_uid": f"kclip:{stable_hash('运河水闸志', 'loc:210-225', '双级船闸通过分阶蓄水降低船闸结构承压。'[:64])}",
                "kind": "thought",
                "chapter_title": "未分章节",
                "quote_text": "双级船闸通过分阶蓄水降低船闸结构承压。",
                "thought_text": "旧版初始批注",
                "location": "loc:210-225",
            }
        ],
    )
    diff = sync_book_payload(repo, kclip_new, mark_missing_deleted=True)
    assert diff.added == 0 and diff.modified == 1 and diff.deleted == 0
    assert diff.modified_ids == ev_ids
    book = repo.get_book(bid)
    assert book is not None
    assert len(book["evidence"]) == 1
    assert book["evidence"][0]["id"] == ev_ids[0]
    assert book["evidence"][0]["source_uid"] == kclip_new.evidence[0].source_uid
    assert book["evidence"][0]["thought_text"] == "升级同期修订的新批注"
    assert book["evidence"][0]["has_context"] is True
    assert {c["id"] for c in book["context_blocks"]} == set(ctx_ids)
    assert book["threads"][0]["id"] == th_id

    # 场景 B：不同真实章节中的相同正文句子不跨章错认
    same_quote = "制度执行成本决定规则的有效边界。"
    uni_legacy_bid, ch1_ev_ids, _, _ = _seed_legacy_book(
        repo,
        source_platform="universal",
        external_book_id=f"universal:{stable_hash('章界防护', '陈二')}",
        title="章界防护",
        author="陈二",
        chapters=[{"chapter_uid": "uni_ch_1", "chapter_idx": 1, "title": "第一章 总论"}],
        legacy_evidence=[
            {
                "source_uid": f"uni:{stable_hash('章界防护', '第一章 总论', same_quote[:64], '')}",
                "kind": "highlight",
                "chapter_title": "第一章 总论",
                "quote_text": same_quote,
            }
        ],
    )
    uni_ch2_payload = parse_universal_text(f"# 章界防护\n作者：陈二\n## 第二章 分论\n{same_quote}\n")
    diff_ch2 = sync_book_payload(repo, uni_ch2_payload, mark_missing_deleted=False)
    assert diff_ch2.book_id == uni_legacy_bid
    assert diff_ch2.added == 1
    book_ch = repo.get_book(uni_legacy_bid)
    assert book_ch is not None
    assert len(book_ch["evidence"]) == 2
    assert any(e["id"] == ch1_ev_ids[0] and e["chapter_title"] == "第一章 总论" for e in book_ch["evidence"])
    assert any(e["chapter_title"] == "第二章 分论" for e in book_ch["evidence"])


# ==================== 修复 2：Notion 第 0 批超时恢复内容核对 ====================


def _make_notion_test_book(book_id: str = "bk_n_fix2") -> dict[str, Any]:
    return {
        "id": book_id,
        "title": "同名城市笔记",
        "title_clean": "同名城市笔记",
        "author": "林一",
        "source_platform": "universal",
        "context_level": "L2",
        "overview_markdown": "全书讨论虚构城市的街区尺度和公共交通网络。",
        "conclusion_markdown": "步行可达性与慢行空间共同塑造社区活力。",
        "chapters": [{"title": "第一章 街道"}, {"title": "第二章 广场"}],
        "evidence": [
            {"id": "ev_n1", "kind": "highlight", "chapter_title": "第一章 街道", "quote_text": "连续沿街立面提升步行意愿。", "thought_text": "尺度宜人"},
            {"id": "ev_n2", "kind": "highlight", "chapter_title": "第二章 广场", "quote_text": "公共广场需要多时段复合功能。", "thought_text": "避免空置"},
        ],
        "threads": [
            {
                "id": "th_n1",
                "order_no": 1,
                "title": "街道尺度与步行活力",
                "evidence_ids": ["ev_n1"],
                "prose_markdown": "首层界面开放度决定了行人停留时长。",
                "open_tension": "商业密度与居住安静如何协调？",
            },
            {
                "id": "th_n2",
                "order_no": 2,
                "title": "广场复合利用",
                "evidence_ids": ["ev_n2"],
                "prose_markdown": "日间集市与晚间休憩叠加使用空间。",
                "open_tension": "临时设施维护成本由谁承担？",
            },
        ],
    }


def _make_unrelated_blocks() -> list[dict[str, Any]]:
    return [
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "plain_text": "完全无关的旧笔记", "text": {"content": "完全无关的旧笔记"}}]},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "plain_text": "这是数据库中早就存在的另一篇同名笔记内容。", "text": {"content": "这是数据库中早就存在的另一篇同名笔记内容。"}}]},
        },
    ]


@pytest.mark.parametrize("chunk_size", [90, 3])
def test_fix2_notion_batch0_timeout_does_not_claim_unrelated_same_title_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, chunk_size: int
) -> None:
    book = _make_notion_test_book(f"bk_unrel_{chunk_size}")
    ckpt_dir = tmp_path / f"ckpt_unrel_{chunk_size}"
    unrelated_initial = _make_unrelated_blocks()
    state: dict[str, Any] = {
        "pages": {
            "page_unrelated": {
                "id": "page_unrelated",
                "url": "https://notion.stub/page_unrelated",
                "created_time": "2026-01-01T00:00:00.000Z",
                "archived": False,
                "children": list(unrelated_initial),
            }
        },
        "post_pages_calls": 0,
        "patch_calls_by_page": {},
        "timeout_first_post": True,
    }

    def fake_get(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_unrel" in url:
            return SimpleResponse(200, json.dumps({"properties": {"书名": {"type": "title"}}}, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            blocks = state["pages"].get(pid, {}).get("children", [])
            return SimpleResponse(200, json.dumps({"results": blocks, "has_more": False}, ensure_ascii=False).encode("utf-8"), {})
        return SimpleResponse(404, b"{}", {})

    def fake_req(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            state["post_pages_calls"] += 1
            if state["timeout_first_post"]:
                state["timeout_first_post"] = False
                # 模拟建页请求在落盘前就超时失败（服务端未生成新页）
                raise TimeoutError("connect or write timed out before page creation")
            pid = f"page_new_{state['post_pages_calls']}"
            state["pages"][pid] = {
                "id": pid,
                "url": f"https://notion.stub/{pid}",
                "created_time": "2026-05-01T00:00:00.000Z",
                "archived": False,
                "children": list(payload.get("children") or []),
            }
            return SimpleResponse(200, json.dumps({"id": pid, "url": f"https://notion.stub/{pid}"}).encode("utf-8"), {})
        if method.upper() == "POST" and "/databases/db_unrel/query" in url:
            res_pages = [
                {"id": p["id"], "url": p["url"], "created_time": p["created_time"], "archived": p["archived"]}
                for p in state["pages"].values()
            ]
            return SimpleResponse(200, json.dumps({"results": res_pages}).encode("utf-8"), {})
        if method.upper() == "PATCH" and "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            state["patch_calls_by_page"][pid] = state["patch_calls_by_page"].get(pid, 0) + 1
            state["pages"][pid]["children"].extend(payload.get("children") or [])
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_get)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_req)

    # 1. 首次导出：第 0 批超时未建页
    r1 = execute_notion_export(book, token="tok", database_id="db_unrel", chunk_size=chunk_size, checkpoint_dir=ckpt_dir)
    assert r1.ok is False
    assert r1.details.get("uncertain_batches") == [0]
    assert state["post_pages_calls"] == 1

    # 2. 默认重试（force_resend_uncertain=False）：发现同名无关页内容不匹配 -> 必须暂停且零修改无关页
    r2 = execute_notion_export(book, token="tok", database_id="db_unrel", chunk_size=chunk_size, checkpoint_dir=ckpt_dir)
    assert r2.ok is False
    assert r2.details.get("needs_manual_check") is True
    assert state["post_pages_calls"] == 1
    assert state["patch_calls_by_page"].get("page_unrelated", 0) == 0
    assert state["pages"]["page_unrelated"]["children"] == unrelated_initial

    # 3. 人工确认后传入 force_resend_uncertain=True：新建独立页面并写入全部批次，无关页仍零改动
    r3 = execute_notion_export(
        book,
        token="tok",
        database_id="db_unrel",
        chunk_size=chunk_size,
        checkpoint_dir=ckpt_dir,
        force_resend_uncertain=True,
    )
    assert r3.ok is True
    assert state["post_pages_calls"] == 2
    assert r3.details["page_id"] == "page_new_2"
    assert state["patch_calls_by_page"].get("page_unrelated", 0) == 0
    assert state["pages"]["page_unrelated"]["children"] == unrelated_initial

    expected_blocks = build_notion_page_payload(book, database_id="db_unrel", title_property="书名")["children"]
    assert len(state["pages"]["page_new_2"]["children"]) == len(expected_blocks)


def test_fix2_notion_mixed_candidates_claims_real_page_and_skips_unrelated_and_archived(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book = _make_notion_test_book("bk_mixed_cand")
    ckpt_dir = tmp_path / "ckpt_mixed"
    unrelated_initial = _make_unrelated_blocks()
    state: dict[str, Any] = {
        "pages": {
            "page_archived": {
                "id": "page_archived",
                "url": "https://notion.stub/page_archived",
                "created_time": "2026-06-01T00:00:00.000Z",
                "archived": True,
                "children": list(unrelated_initial),
            },
            "page_unrelated_old": {
                "id": "page_unrelated_old",
                "url": "https://notion.stub/page_unrelated_old",
                "created_time": "2026-01-01T00:00:00.000Z",
                "archived": False,
                "children": list(unrelated_initial),
            },
        },
        "post_pages_calls": 0,
        "patch_calls_by_page": {},
        "timeout_first_post": True,
    }

    def fake_get(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_mix" in url:
            return SimpleResponse(200, json.dumps({"properties": {"书名": {"type": "title"}}}, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            blocks = state["pages"].get(pid, {}).get("children", [])
            return SimpleResponse(200, json.dumps({"results": blocks, "has_more": False}, ensure_ascii=False).encode("utf-8"), {})
        return SimpleResponse(404, b"{}", {})

    def fake_req(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            state["post_pages_calls"] += 1
            # 模拟第 0 批实际已在服务端落盘，随后客户端读超时
            state["pages"]["page_real_new"] = {
                "id": "page_real_new",
                "url": "https://notion.stub/page_real_new",
                "created_time": "2026-05-10T00:00:00.000Z",
                "archived": False,
                "children": list(payload.get("children") or []),
            }
            if state["timeout_first_post"]:
                state["timeout_first_post"] = False
                raise TimeoutError("read timed out after page landed")
            return SimpleResponse(200, json.dumps({"id": "page_real_new", "url": "https://notion.stub/page_real_new"}).encode("utf-8"), {})
        if method.upper() == "POST" and "/databases/db_mix/query" in url:
            # 故意将无关旧页排在前面，检验排序与内容校验都能准确跳过它并认领真正落盘的新页
            ordered = [
                state["pages"]["page_unrelated_old"],
                state["pages"]["page_archived"],
                state["pages"]["page_real_new"],
            ]
            res_pages = [
                {"id": p["id"], "url": p["url"], "created_time": p["created_time"], "archived": p["archived"]}
                for p in ordered
            ]
            return SimpleResponse(200, json.dumps({"results": res_pages}).encode("utf-8"), {})
        if method.upper() == "PATCH" and "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            state["patch_calls_by_page"][pid] = state["patch_calls_by_page"].get(pid, 0) + 1
            state["pages"][pid]["children"].extend(payload.get("children") or [])
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_get)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_req)

    r1 = execute_notion_export(book, token="tok", database_id="db_mix", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert r1.ok is False
    assert state["post_pages_calls"] == 1

    r2 = execute_notion_export(book, token="tok", database_id="db_mix", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert r2.ok is True
    assert state["post_pages_calls"] == 1
    assert r2.details["page_id"] == "page_real_new"
    assert state["patch_calls_by_page"].get("page_unrelated_old", 0) == 0
    assert state["pages"]["page_unrelated_old"]["children"] == unrelated_initial
    expected_blocks = build_notion_page_payload(book, database_id="db_mix", title_property="书名")["children"]
    assert len(state["pages"]["page_real_new"]["children"]) == len(expected_blocks)


def test_fix2_notion_candidate_fetch_error_pauses_conservatively(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book = _make_notion_test_book("bk_fetch_err")
    ckpt_dir = tmp_path / "ckpt_fetch_err"
    state = {"post_calls": 0, "patch_calls": 0, "timeout_once": True}

    def fake_get(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_err" in url:
            return SimpleResponse(200, json.dumps({"properties": {"书名": {"type": "title"}}}, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/" in url and "/children" in url:
            return SimpleResponse(503, b'{"message":"service unavailable"}', {})
        return SimpleResponse(404, b"{}", {})

    def fake_req(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            state["post_calls"] += 1
            if state["timeout_once"]:
                state["timeout_once"] = False
                raise TimeoutError("page create timeout")
            return SimpleResponse(200, json.dumps({"id": "page_x", "url": "https://notion.stub/page_x"}).encode("utf-8"), {})
        if method.upper() == "POST" and "/databases/db_err/query" in url:
            return SimpleResponse(200, json.dumps({"results": [{"id": "page_cand_1", "url": "https://notion.stub/page_cand_1"}]}).encode("utf-8"), {})
        if method.upper() == "PATCH":
            state["patch_calls"] += 1
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_get)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_req)

    r1 = execute_notion_export(book, token="tok", database_id="db_err", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert r1.ok is False

    r2 = execute_notion_export(book, token="tok", database_id="db_err", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert r2.ok is False
    assert r2.details.get("needs_manual_check") is True
    assert state["post_calls"] == 1
    assert state["patch_calls"] == 0


# ==================== 修复 3：clear_threads=True 且省略 threads 时正确清空 ====================


def test_fix3_clear_threads_true_with_omitted_threads_repo_and_mcp(tmp_path: Path) -> None:
    home = tmp_path / "fix3_home"
    srv = ReadingSynthesisMCPServer(home_override=home, demo=False)
    repo = srv.repo

    book_a = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_clear_a",
            title="主线清空甲",
            author="林一",
            evidence=[NormalizedEvidence("ev_ca1", "highlight", "第一章", "规则稳定性降低预期成本。")],
        ),
    ).book_id
    book_b = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="universal",
            external_book_id="bk_clear_b",
            title="主线清空乙",
            author="陈二",
            evidence=[NormalizedEvidence("ev_cb1", "highlight", "第一章", "契约透明度减少履约纠纷。")],
        ),
    ).book_id

    ev_a = repo.get_evidence_by_book(book_a)
    ev_b = repo.get_evidence_by_book(book_b)
    th_a = repo.replace_threads(
        book_a,
        [
            {"order_no": 1, "title": "规则与预期", "evidence_ids": [ev_a[0]["id"]], "prose_markdown": "稳定规则形成稳定预期。"},
            {"order_no": 2, "title": "制度边界", "evidence_ids": [ev_a[0]["id"]], "prose_markdown": "边界清晰才能减少博弈损耗。"},
        ],
    )
    th_b = repo.replace_threads(
        book_b,
        [{"order_no": 1, "title": "契约透明度", "evidence_ids": [ev_b[0]["id"]], "prose_markdown": "透明信息降低纠纷率。"}],
    )
    lnk_a = repo.upsert_cross_link(
        {
            "source_book_id": book_a,
            "source_thread_id": th_a[0]["id"],
            "target_book_id": book_b,
            "target_thread_id": th_b[0]["id"],
            "relation_type": "supports",
            "rationale": "两书共同讨论规则清晰度。",
            "shared_terms": ["规则", "预期"],
            "score": 0.6,
            "status": "confirmed",
        }
    )

    # 1. clear_threads=False 且省略 threads 或传 []：完好保留既有主线与跨书关联
    keep_none = repo.replace_threads(book_a, clear_threads=False)
    assert [t["id"] for t in keep_none] == [th_a[0]["id"], th_a[1]["id"]]
    keep_empty = srv.call_tool("save_book_synthesis", {"book_id": book_a, "threads": [], "scan_cross_links": False})
    assert keep_empty["ok"] is True
    assert keep_empty.get("threads_preserved") is True
    assert keep_empty["thread_count"] == 2

    # 2. repo.replace_threads(book_id, clear_threads=True)（省略 threads）：清空主线、解绑跨书关联并清理 FTS
    cleared_repo = repo.replace_threads(book_a, clear_threads=True)
    assert cleared_repo == []
    assert repo.get_book(book_a)["threads"] == []
    assert repo.get_cross_link(lnk_a["id"])["source_thread_id"] is None
    with repo.db.transaction() as conn:
        fts_cnt = conn.execute("SELECT COUNT(*) FROM threads_fts WHERE book_id = ?", (book_a,)).fetchone()[0]
    assert fts_cnt == 0

    # 3. MCP save_book_synthesis 传 clear_threads=True 且省略 threads：清空主线且无 threads_preserved 警告
    th_a_re = repo.replace_threads(
        book_a,
        [{"order_no": 1, "title": "重建主线", "evidence_ids": [ev_a[0]["id"]], "prose_markdown": "再次写入待清空主线。"}],
    )
    lnk_a2 = repo.upsert_cross_link(
        {
            "source_book_id": book_a,
            "source_thread_id": th_a_re[0]["id"],
            "target_book_id": book_b,
            "target_thread_id": th_b[0]["id"],
            "relation_type": "supports",
            "rationale": "验证 MCP 路径解绑。",
            "shared_terms": ["主线"],
            "score": 0.55,
            "status": "confirmed",
        }
    )
    mcp_clear = srv.call_tool(
        "save_book_synthesis",
        {"book_id": book_a, "clear_threads": True, "scan_cross_links": False},
    )
    assert mcp_clear["ok"] is True
    assert mcp_clear["thread_count"] == 0
    assert mcp_clear["thread_ids"] == []
    assert "threads_preserved" not in mcp_clear
    assert "warning" not in mcp_clear
    assert repo.get_book(book_a)["threads"] == []
    # 跨书关联已安全解绑（或因与既有书级关联去重而无残余悬空 thread_id）
    for lnk in repo.list_cross_links():
        if lnk["source_book_id"] == book_a:
            assert lnk["source_thread_id"] is None
        if lnk["target_book_id"] == book_a:
            assert lnk["target_thread_id"] is None
    with repo.db.transaction() as conn:
        fts_cnt2 = conn.execute("SELECT COUNT(*) FROM threads_fts WHERE book_id = ?", (book_a,)).fetchone()[0]
    assert fts_cnt2 == 0
    assert lnk_a2["id"]
