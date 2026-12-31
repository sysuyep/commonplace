"""第三批共用核心回归测试：问题 11、12、13、14、15（全隔离临时目录与虚构数据，零联网）。"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from commonplace._http import SimpleResponse
from commonplace.cli import main as cli_main
from commonplace.config import get_app_paths, load_app_config, save_app_config
from commonplace.context import (
    align_book_evidence_with_ebook,
    attach_context_snippet,
    build_l1_context_pack,
    record_paper_book_capture,
)
from commonplace.exporters import (
    build_enex_xml,
    build_flomo_memos,
    build_notion_page_payload,
    execute_enex_export,
    execute_flomo_export,
    execute_html_export,
    execute_notion_export,
    execute_obsidian_export,
    export_book_to_docx,
    preview_notion_export,
    render_annual_checkup_html,
    render_book_html_report,
)
from commonplace.ingestors import sync_book_payload
from commonplace.mcp_server import ReadingSynthesisMCPServer
from commonplace.models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
from commonplace.server import create_app
from commonplace.storage import Database, LibraryRepository
from commonplace.synthesis import (
    confirm_dialogue_agenda,
    generate_annual_checkup,
    start_book_dialogue,
    stream_dialogue_turn,
)

ENV_KEYS_TO_CLEAR = (
    "COMMONPLACE_HOME",
    "READING_SYNTHESIS_HOME",
    "COMMONPLACE_LLM_API_KEY",
    "READING_SYNTHESIS_LLM_API_KEY",
    "OPENAI_API_KEY",
    "COMMONPLACE_LLM_BASE_URL",
    "READING_SYNTHESIS_LLM_BASE_URL",
    "OPENAI_BASE_URL",
    "COMMONPLACE_LLM_MODEL",
    "READING_SYNTHESIS_LLM_MODEL",
    "OPENAI_MODEL",
    "COMMONPLACE_WEREAD_API_KEY",
    "WEREAD_API_KEY",
    "COMMONPLACE_NOTION_TOKEN",
    "COMMONPLACE_NOTION_API_KEY",
    "NOTION_API_KEY",
    "COMMONPLACE_NOTION_BOOKS_DB_ID",
    "NOTION_BOOKS_DB_ID",
    "COMMONPLACE_FLOMO_WEBHOOK_URL",
    "FLOMO_WEBHOOK_URL",
)


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "fake_home"))
    for key in ENV_KEYS_TO_CLEAR:
        monkeypatch.delenv(key, raising=False)


def _new_repo(tmp_path: Path, name: str = "home") -> tuple[Any, LibraryRepository]:
    paths = get_app_paths(tmp_path / name)
    return paths, LibraryRepository(Database(paths.db_file))


def _make_epub(
    epub_path: Path,
    *,
    title: str,
    author: str,
    chapter_title: str,
    paragraphs: list[str],
) -> Path:
    body_html = "".join(f"<p>{p}</p>" for p in paragraphs)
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
            f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title><dc:creator>{author}</dc:creator></metadata>'
            '<manifest><item id="c1" href="ch1.xhtml" media-type="application/xhtml+xml"/></manifest>'
            '<spine><itemref idref="c1"/></spine></package>',
        )
        zf.writestr(
            "OEBPS/ch1.xhtml",
            '<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><body>'
            f"<h1>{chapter_title}</h1>{body_html}"
            "</body></html>",
        )
    return epub_path


def _seed_book_with_highlights(
    repo: LibraryRepository,
    *,
    title: str,
    author: str,
    chapter_title: str,
    quotes: list[str],
    ext_id: str = "ext_bk_1",
) -> str:
    payload = NormalizedBookPayload(
        source_platform="universal",
        external_book_id=ext_id,
        title=title,
        author=author,
        chapters=[NormalizedChapter("ch_1", 1, chapter_title)],
        evidence=[
            NormalizedEvidence(
                source_uid=f"{ext_id}:ev:{idx}",
                kind="highlight",
                chapter_uid="ch_1",
                chapter_title=chapter_title,
                quote_text=q,
            )
            for idx, q in enumerate(quotes, start=1)
        ],
    )
    return sync_book_payload(repo, payload).book_id


# ==================== 问题 11：全文对齐覆盖率、版本确认门槛与幂等去重 ====================


def test_issue11_align_80_highlights_twice_full_coverage_and_idempotent(tmp_path: Path) -> None:
    paths, repo = _new_repo(tmp_path, "h11_80")
    quotes = [
        f"第{idx:03d}条虚构港口观测记录指出潮汐与泊位调度存在直接联动。"
        for idx in range(1, 81)
    ]
    paragraphs = []
    for idx, q in enumerate(quotes, start=1):
        paragraphs.append(f"前文背景第{idx:03d}段说明季度航运调度数据。")
        paragraphs.append(q)
        paragraphs.append(f"后文讨论第{idx:03d}段补充了泊位周转效率。")

    book_id = _seed_book_with_highlights(
        repo,
        title="虚构潮汐日志",
        author="林一",
        chapter_title="第一章 泊位观测",
        quotes=quotes,
        ext_id="tide_80",
    )
    epub_path = _make_epub(
        tmp_path / "tide_80.epub",
        title="虚构潮汐日志",
        author="林一",
        chapter_title="第一章 泊位观测",
        paragraphs=paragraphs,
    )

    res1 = align_book_evidence_with_ebook(
        repo,
        book_id=book_id,
        ebook_path=epub_path,
        cache_root=paths.book_cache_dir,
    )
    assert res1["ok"] is True
    assert res1["applied"] is True
    assert res1["edition_status"] == "confirmed"
    assert res1["total_evidence"] == 80
    assert res1["matched_count"] == 80
    assert res1["context_written_count"] == 80
    assert res1["attached_context_blocks"] == 80
    assert res1["uncovered_count"] == 0
    assert res1["match_rate"] == 1.0

    book_after_1 = repo.get_book(book_id)
    assert book_after_1 is not None
    assert len(book_after_1["context_blocks"]) == 80
    assert all(ev["has_context"] is True and ev["limited_evidence"] is False for ev in book_after_1["evidence"])

    # 连续运行第二次：必须幂等去重，严禁重复追加相同语境块
    res2 = align_book_evidence_with_ebook(
        repo,
        book_id=book_id,
        ebook_path=epub_path,
        cache_root=paths.book_cache_dir,
    )
    assert res2["ok"] is True
    assert res2["applied"] is True
    assert res2["context_written_count"] == 80
    assert res2["created_context_blocks"] == 0

    book_after_2 = repo.get_book(book_id)
    assert book_after_2 is not None
    assert len(book_after_2["context_blocks"]) == 80


def test_issue11_partial_65pct_requires_confirmation_and_low_match_rejected(tmp_path: Path) -> None:
    paths, repo = _new_repo(tmp_path, "h11_gate")
    topics = [
        "赤道仪校准需要排除夜间温差带来的金属形变",
        "北半球冬季星历表按经度每十五度换算一次时角",
        "航海六分仪在涌浪剧烈时须取三次读数的中位数",
        "港口灯塔的折射透镜每隔半季检查一次油烟沉积",
        "潮位标尺的零点应参照近十年最低天文大潮面",
        "远洋货轮通过浅滩前必须核对最新水深测绘通告",
        "木质罗盘箱内壁包覆黄铜以减小铁锚磁场干扰",
        "气象站以气压骤降速率而非绝对气压预警风暴",
        "季风航线往返船期取决于赤道无风带南北偏移",
        "运河船闸蓄水池容积决定了单日最大通航艘次",
        "商港仓库的防潮地基须高出历史洪峰线两尺",
        "船队联保契约按航程海域险峻程度分档计费",
        "老练领航员通过水色浑浊边界判断暗沙走向",
        "青铜铸造的浑天仪在潮湿海风中容易产生绿锈",
        "丝绸与瓷器装舱时必须用干稻草隔开重压木箱",
        "信风平稳季节帆船日均航速可比逆风期高出一倍",
        "岛屿淡水补给站的石砌蓄水窖在旱季限量配给",
        "海关司秤官每年春季重新校对铜砝码与木衡杆",
        "跨海邮船的班期表会因冬季冰封港口提前调整",
        "地图铜版雕刻师用不同密度的斜线区分丘陵坡度",
    ]
    quotes = [f"{text}。" for text in topics]
    book_id = _seed_book_with_highlights(
        repo,
        title="虚构星图测绘",
        author="陈二",
        chapter_title="第一章 坐标校准",
        quotes=quotes,
        ext_id="star_20",
    )

    # 65% 匹配（20 条命中 13 条）的另一译本
    partial_paras = list(quotes[:13]) + [
        "山谷牧场在初秋修剪羊毛并按纤维长短分捆存放。",
        "窑炉工匠通过观察火焰颜色判断瓷釉烧结火候。",
        "山地驿道的石阶在雨季容易积苔须定期铺撒细沙。",
        "地方书院收藏的木刻雕版每年梅雨后晾晒一次。",
        "茶山采摘工在清晨露水未干前完成头春嫩芽采收。",
        "造纸作坊将树皮浸泡于石灰池中软化粗纤维。",
        "古镇石桥的拱券结构能够均匀分散车马荷载。",
    ]
    partial_epub = _make_epub(
        tmp_path / "partial_65.epub",
        title="虚构星图测绘",
        author="陈二",
        chapter_title="第一章 坐标校准",
        paragraphs=partial_paras,
    )

    # 未显式确认前：返回确认请求，零写入，不升级书籍语境等级
    res_unconfirmed = align_book_evidence_with_ebook(
        repo,
        book_id=book_id,
        ebook_path=partial_epub,
        cache_root=paths.book_cache_dir,
    )
    assert res_unconfirmed["edition_status"] == "needs_confirmation"
    assert res_unconfirmed["requires_confirmation"] is True
    assert res_unconfirmed["applied"] is False
    assert res_unconfirmed["context_written_count"] == 0
    assert res_unconfirmed["matched_count"] == 13
    assert abs(res_unconfirmed["match_rate"] - 0.65) < 0.01
    book_before_confirm = repo.get_book(book_id)
    assert book_before_confirm is not None
    assert len(book_before_confirm["context_blocks"]) == 0
    assert book_before_confirm["context_level"] == "L1"

    # 低于 55% 匹配（仅 8/20 = 40%）：直接拒绝，即使传 confirmed=True 也不写入
    low_paras = list(quotes[:8]) + [
        "矿山坑道的通风井利用气压差排出地下浊气。",
        "铁轨枕木浸泡防腐桐油后能延长野外使用寿命。",
        "冶铁高炉的鼓风装置决定炉膛最高燃烧温度。",
        "纺织机梭子改用硬木打磨后大幅减少断线频率。",
        "砖瓦窑按干坯含水率控制前期小火烘干时长。",
        "盐场晒池通过逐级蒸发提高卤水结晶纯度。",
        "伐木队在春季融雪期借助河道水流漂运原木。",
        "石磨作坊利用水轮齿轮组驱动多盘磨石运转。",
        "药材铺将根茎类原料切片阴干以保留有效成分。",
        "皮匠用橡树皮单宁液鞣制马鞍与靴筒厚革。",
        "染坊依靠草木灰碱水调节靛蓝染缸的酸碱度。",
        "铁匠铺根据淬火水温控制农具刃口的硬度韧性。",
    ]
    low_epub = _make_epub(
        tmp_path / "low_40.epub",
        title="虚构星图测绘",
        author="陈二",
        chapter_title="第一章 坐标校准",
        paragraphs=low_paras,
    )
    res_low = align_book_evidence_with_ebook(
        repo,
        book_id=book_id,
        ebook_path=low_epub,
        cache_root=paths.book_cache_dir,
        confirmed=True,
    )
    assert res_low["ok"] is False
    assert res_low["applied"] is False
    assert res_low["edition_status"] == "rejected_low_match"
    assert res_low["context_written_count"] == 0
    assert len(repo.get_book(book_id)["context_blocks"]) == 0

    # 传 confirmed=True 确认 65% 版本后：仅写入命中的 13 条，其余 7 条明确标为依据有限
    res_confirmed = align_book_evidence_with_ebook(
        repo,
        book_id=book_id,
        ebook_path=partial_epub,
        cache_root=paths.book_cache_dir,
        confirmed=True,
    )
    assert res_confirmed["ok"] is True
    assert res_confirmed["applied"] is True
    assert res_confirmed["edition_status"] == "confirmed"
    assert res_confirmed["context_written_count"] == 13
    assert res_confirmed["uncovered_count"] == 7

    book_after_confirm = repo.get_book(book_id)
    assert book_after_confirm is not None
    assert len(book_after_confirm["context_blocks"]) == 13
    limited_items = [ev for ev in book_after_confirm["evidence"] if ev["limited_evidence"]]
    covered_items = [ev for ev in book_after_confirm["evidence"] if ev["has_context"]]
    assert len(covered_items) == 13
    assert len(limited_items) == 7
    assert all(ev["context_status"] == "limited_evidence" for ev in limited_items)


def test_issue11_mixed_source_single_patch_preserves_other_limited_items_and_l1_summary(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "h11_mixed")
    quotes = [
        "第一条虚构纸书摘录讨论港口税率。",
        "第二条虚构纸书摘录讨论运河修筑成本。",
        "第三条虚构纸书摘录讨论船队保险制度。",
    ]
    book_id = _seed_book_with_highlights(
        repo,
        title="虚构水运史",
        author="周三",
        chapter_title="第一章 运河",
        quotes=quotes,
        ext_id="canal_3",
    )
    book = repo.get_book(book_id)
    assert book is not None
    first_ev_id = book["evidence"][0]["id"]

    # 单条手动补录上下文
    attach_context_snippet(
        repo,
        book_id=book_id,
        evidence_id=first_ev_id,
        snippet_text="前文提到港口税率随季节水位调整，并非固定比例。",
        source_label="手工补录纸书段落",
    )
    # 再补录一条独立纸书拍照摘录
    paper_res = record_paper_book_capture(
        repo,
        book_id=book_id,
        quote_text="第四条纸书拍照原文记录冬季封航期限。",
        page_location="P.42",
        surrounding_context="冬季冰封期自十一月下旬持续至次年二月。",
    )
    assert paper_res["evidence_id"]

    updated = repo.get_book(book_id)
    assert updated is not None
    by_id = {ev["id"]: ev for ev in updated["evidence"]}
    # 被补录的两条各有准确来源与覆盖状态
    assert by_id[first_ev_id]["has_context"] is True
    assert by_id[first_ev_id]["limited_evidence"] is False
    assert by_id[first_ev_id]["context_status"] == "snippet_patched"
    assert by_id[paper_res["evidence_id"]]["has_context"] is True
    assert by_id[paper_res["evidence_id"]]["context_status"] == "paper_captured"
    # 其余 2 条未补录划线必须仍为依据有限
    unpatched = [ev for eid, ev in by_id.items() if eid not in {first_ev_id, paper_res["evidence_id"]}]
    assert len(unpatched) == 2
    assert all(ev["has_context"] is False and ev["limited_evidence"] is True for ev in unpatched)

    # 书级语境摘要与 l1_public 必须准确反映部分覆盖，既不宣称“未包含任何原文/完全无语境”，也不宣称“全书已对齐”
    cov = updated["context_coverage"]
    assert cov["total_evidence"] == 4
    assert cov["covered_count"] == 2
    assert cov["uncovered_count"] == 2
    assert cov["coverage_status"] == "partial"

    l1 = build_l1_context_pack(repo, book_id, enable_network=False)
    assert "context_coverage" in l1
    assert l1["context_coverage"]["covered_count"] == 2
    assert l1["context_coverage"]["uncovered_count"] == 2
    assert "未包含完整原文" not in l1["markdown"] or "部分" in l1["markdown"] or "2/4" in l1["markdown"]
    assert "全书已对齐" not in l1["markdown"]


# ==================== 问题 12：Notion 与 flomo 断点续传、自定义标题列防重复 ====================


def _make_sample_export_book(book_id: str = "bk_exp_1", *, research_markdown: str = "") -> dict[str, Any]:
    return {
        "id": book_id,
        "title": "虚构运河贸易录",
        "title_clean": "虚构运河贸易录",
        "author": "林一",
        "source_platform": "universal",
        "context_level": "L2",
        "overview_markdown": "本书考察虚构运河体系下的跨城贸易秩序。",
        "conclusion_markdown": "稳定计量与透明费率共同决定跨区域协作效率。",
        "research_markdown": research_markdown,
        "metadata": {"research_markdown": research_markdown} if research_markdown else {},
        "chapters": [{"title": "第一章 税制"}, {"title": "第二章 码头"}],
        "evidence": [
            {"id": "ev_1", "kind": "highlight", "chapter_title": "第一章 税制", "quote_text": "统一度量降低了过闸检验耗时。", "thought_text": "降低摩擦成本"},
            {"id": "ev_2", "kind": "highlight", "chapter_title": "第二章 码头", "quote_text": "透明泊位排期减少了排队套利。", "thought_text": "信息公开优先"},
        ],
        "threads": [
            {
                "id": "th_1",
                "order_no": 1,
                "title": "统一度量降低交易成本",
                "evidence_ids": ["ev_1"],
                "prose_markdown": "标准计量是跨城交易的基础前提。",
                "open_tension": "统一标准与地方弹性如何平衡？",
            },
            {
                "id": "th_2",
                "order_no": 2,
                "title": "透明排期压缩寻租空间",
                "evidence_ids": ["ev_2"],
                "prose_markdown": "公开排期让中小船队也能稳定预期。",
                "open_tension": "极端天气下的插队例外如何监管？",
            },
            {
                "id": "th_3",
                "order_no": 3,
                "title": "联运网络的长期复利",
                "evidence_ids": ["ev_1", "ev_2"],
                "prose_markdown": "干线与支线衔接后吞吐能力呈非线性提升。",
                "open_tension": "维护资金如何跨行政区共担？",
            },
        ],
    }


def _block_plain_text(block: dict[str, Any]) -> str:
    btype = block.get("type", "")
    inner = block.get(btype) or {}
    return "".join(rt.get("text", {}).get("content", "") for rt in (inner.get("rich_text") or []))


def test_issue12_notion_custom_title_preview_parity_and_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book = _make_sample_export_book("bk_notion_1")
    ckpt_dir = tmp_path / "notion_ckpts"

    # 模拟 Notion 服务端状态（自定义标题属性名 "书名"）
    server_state: dict[str, Any] = {
        "pages": {},
        "post_pages_calls": 0,
        "patch_calls": 0,
        "fail_second_patch_once": True,
    }

    def fake_http_get(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_custom_1" in url:
            body = {"id": "db_custom_1", "properties": {"书名": {"type": "title"}, "作者": {"type": "rich_text"}}}
            return SimpleResponse(200, json.dumps(body, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            blocks = server_state["pages"].get(pid, {}).get("children", [])
            body = {"results": blocks, "has_more": False, "next_cursor": None}
            return SimpleResponse(200, json.dumps(body, ensure_ascii=False).encode("utf-8"), {})
        return SimpleResponse(404, b"{}", {})

    def fake_http_request_json(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            server_state["post_pages_calls"] += 1
            assert "书名" in payload["properties"]
            assert "Name" not in payload["properties"]
            pid = f"page_{server_state['post_pages_calls']}"
            server_state["pages"][pid] = {
                "properties": payload["properties"],
                "children": list(payload.get("children") or []),
            }
            return SimpleResponse(200, json.dumps({"id": pid, "url": f"https://notion.stub/{pid}"}).encode("utf-8"), {})
        if method.upper() == "PATCH" and "/blocks/" in url and "/children" in url:
            server_state["patch_calls"] += 1
            pid = url.split("/blocks/")[1].split("/children")[0]
            if server_state["fail_second_patch_once"] and server_state["patch_calls"] == 1:
                server_state["fail_second_patch_once"] = False
                return SimpleResponse(500, b'{"message":"temporary failure"}', {})
            server_state["pages"][pid]["children"].extend(payload.get("children") or [])
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_http_get)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_http_request_json)

    # 先验证 preview 与 execute 的分批切片数量一致
    prev = preview_notion_export(book, database_id="db_custom_1", token="tok_fake", chunk_size=3)

    # 第 1 次执行：第 1 批建页成功，第 2 批（首个 PATCH）失败
    res_fail = execute_notion_export(
        book,
        token="tok_fake",
        database_id="db_custom_1",
        chunk_size=3,
        checkpoint_dir=ckpt_dir,
    )
    assert res_fail.ok is False
    assert server_state["post_pages_calls"] == 1

    # 第 2 次重试：绝不新建第二页，仅补发失败与后续批次，最终总块数与原始块数完全一致且零重复
    res_ok = execute_notion_export(
        book,
        token="tok_fake",
        database_id="db_custom_1",
        chunk_size=3,
        checkpoint_dir=ckpt_dir,
    )
    assert res_ok.ok is True
    assert server_state["post_pages_calls"] == 1
    assert res_ok.details["title_property"] == "书名"
    expected_blocks = build_notion_page_payload(book, database_id="db_custom_1", title_property="书名")["children"]
    actual_blocks = server_state["pages"]["page_1"]["children"]
    assert len(actual_blocks) == len(expected_blocks)
    assert [_block_plain_text(b) for b in actual_blocks] == [_block_plain_text(b) for b in expected_blocks]
    assert f"分 {res_ok.details['total_batches']} 批" in prev.summary


def test_issue12_notion_timeout_unknown_verifies_remote_before_resending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book = _make_sample_export_book("bk_notion_timeout")
    ckpt_dir = tmp_path / "notion_timeout_ckpts"
    server_state: dict[str, Any] = {
        "pages": {},
        "post_pages_calls": 0,
        "patch_calls": 0,
        "timeout_first_patch_after_apply": True,
    }

    def fake_http_get(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_to" in url:
            body = {"id": "db_to", "properties": {"标题": {"type": "title"}}}
            return SimpleResponse(200, json.dumps(body, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/" in url and "/children" in url:
            pid = url.split("/blocks/")[1].split("/children")[0]
            blocks = server_state["pages"].get(pid, {}).get("children", [])
            return SimpleResponse(200, json.dumps({"results": blocks, "has_more": False}).encode("utf-8"), {})
        return SimpleResponse(404, b"{}", {})

    def fake_http_request_json(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            server_state["post_pages_calls"] += 1
            pid = "page_to_1"
            server_state["pages"][pid] = {"children": list(payload.get("children") or [])}
            return SimpleResponse(200, json.dumps({"id": pid, "url": "https://notion.stub/page_to_1"}).encode("utf-8"), {})
        if method.upper() == "PATCH" and "/blocks/page_to_1/children" in url:
            server_state["patch_calls"] += 1
            # 模拟服务端实际已接收并写入，但客户端读取响应超时
            server_state["pages"]["page_to_1"]["children"].extend(payload.get("children") or [])
            if server_state["timeout_first_patch_after_apply"] and server_state["patch_calls"] == 1:
                server_state["timeout_first_patch_after_apply"] = False
                raise TimeoutError("read timed out after server write")
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_http_get)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_http_request_json)

    res1 = execute_notion_export(book, token="tok", database_id="db_to", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert res1.ok is False
    assert res1.details.get("uncertain_batches") == [1]

    # 重试先核对远端页面块，发现第 1 批已在远端，跳过重复发送，仅补发后续批次
    res2 = execute_notion_export(book, token="tok", database_id="db_to", chunk_size=3, checkpoint_dir=ckpt_dir)
    assert res2.ok is True
    assert server_state["post_pages_calls"] == 1
    expected_blocks = build_notion_page_payload(book, database_id="db_to", title_property="标题")["children"]
    actual_blocks = server_state["pages"]["page_to_1"]["children"]
    assert len(actual_blocks) == len(expected_blocks)
    assert [_block_plain_text(b) for b in actual_blocks] == [_block_plain_text(b) for b in expected_blocks]

    # 额外验证第 0 批建页超时（服务端已建页，客户端超时）：重试通过数据库查询找到已建页，不重复建页
    ckpt_dir_p0 = tmp_path / "notion_p0_ckpts"
    p0_state: dict[str, Any] = {"pages": {}, "post_pages_calls": 0, "timeout_p0_once": True}

    def fake_get_p0(url: str, *, params=None, headers=None, auth=None, timeout=10.0) -> SimpleResponse:
        if "/databases/db_p0" in url:
            return SimpleResponse(200, json.dumps({"properties": {"书名": {"type": "title"}}}, ensure_ascii=False).encode("utf-8"), {})
        if "/blocks/page_p0_1/children" in url:
            return SimpleResponse(200, json.dumps({"results": p0_state["pages"]["page_p0_1"]["children"], "has_more": False}).encode("utf-8"), {})
        return SimpleResponse(404, b"{}", {})

    def fake_req_p0(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=30.0) -> SimpleResponse:
        if method.upper() == "POST" and url.endswith("/pages"):
            p0_state["post_pages_calls"] += 1
            p0_state["pages"]["page_p0_1"] = {"children": list(payload.get("children") or [])}
            if p0_state["timeout_p0_once"]:
                p0_state["timeout_p0_once"] = False
                raise TimeoutError("page create timed out after write")
            return SimpleResponse(200, json.dumps({"id": "page_p0_1", "url": "https://notion.stub/page_p0_1"}).encode("utf-8"), {})
        if method.upper() == "POST" and "/databases/db_p0/query" in url:
            return SimpleResponse(200, json.dumps({"results": [{"id": "page_p0_1", "url": "https://notion.stub/page_p0_1"}]}).encode("utf-8"), {})
        if method.upper() == "PATCH" and "/blocks/page_p0_1/children" in url:
            p0_state["pages"]["page_p0_1"]["children"].extend(payload.get("children") or [])
            return SimpleResponse(200, b'{"results":[]}', {})
        return SimpleResponse(404, b"{}", {})

    monkeypatch.setattr("commonplace.exporters.notion.http_get", fake_get_p0)
    monkeypatch.setattr("commonplace.exporters.notion.http_request_json", fake_req_p0)

    r_p0_fail = execute_notion_export(book, token="tok", database_id="db_p0", chunk_size=3, checkpoint_dir=ckpt_dir_p0)
    assert r_p0_fail.ok is False
    assert r_p0_fail.details.get("uncertain_batches") == [0]
    r_p0_ok = execute_notion_export(book, token="tok", database_id="db_p0", chunk_size=3, checkpoint_dir=ckpt_dir_p0)
    assert r_p0_ok.ok is True
    assert p0_state["post_pages_calls"] == 1
    assert len(p0_state["pages"]["page_p0_1"]["children"]) == len(expected_blocks)


def test_issue12_flomo_partial_failure_and_timeout_protection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book = _make_sample_export_book("bk_flomo_1")
    memos = build_flomo_memos(book)
    assert len(memos) >= 3

    # 场景 A：第 2 条失败，重试仅补发第 2 条及之后，第 1 条不重复发
    received_a: list[str] = []
    fail_second = {"triggered": False}

    def stub_fail_second(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=20.0) -> SimpleResponse:
        if len(received_a) == 1 and not fail_second["triggered"]:
            fail_second["triggered"] = True
            return SimpleResponse(500, b'{"error":"server busy"}', {})
        received_a.append(payload["content"])
        return SimpleResponse(200, b'{"code":0}', {})

    monkeypatch.setattr("commonplace.exporters.flomo.http_request_json", stub_fail_second)
    ckpt_a = tmp_path / "flomo_a"
    r_fail = execute_flomo_export(book, webhook_url="https://flomo.stub/hook_a", fallback_dir=ckpt_a)
    assert r_fail.ok is False
    assert len(received_a) == 1

    r_retry = execute_flomo_export(book, webhook_url="https://flomo.stub/hook_a", fallback_dir=ckpt_a)
    assert r_retry.ok is True
    assert received_a == memos
    assert r_retry.details.get("skipped_confirmed_count") == 1

    # 场景 B：第 2 条服务端已接收但客户端超时，重试不得静默重发，必须提示人工核对
    received_b: list[str] = []
    timeout_second = {"triggered": False}

    def stub_timeout_second(method: str, url: str, *, payload: dict[str, Any], headers=None, timeout=20.0) -> SimpleResponse:
        received_b.append(payload["content"])
        if len(received_b) == 2 and not timeout_second["triggered"]:
            timeout_second["triggered"] = True
            raise TimeoutError("flomo webhook read timed out")
        return SimpleResponse(200, b'{"code":0}', {})

    monkeypatch.setattr("commonplace.exporters.flomo.http_request_json", stub_timeout_second)
    ckpt_b = tmp_path / "flomo_b"
    r_to1 = execute_flomo_export(book, webhook_url="https://flomo.stub/hook_b", fallback_dir=ckpt_b)
    assert r_to1.ok is False
    assert r_to1.details.get("needs_manual_check") is True
    assert len(received_b) == 2

    # 直接重试：不静默重发不确定条目
    r_to2 = execute_flomo_export(book, webhook_url="https://flomo.stub/hook_b", fallback_dir=ckpt_b)
    assert r_to2.ok is False
    assert r_to2.details.get("needs_manual_check") is True
    assert len(received_b) == 2

    # 人工确认已到达后以 skip_uncertain=True 续传剩余卡片
    r_to3 = execute_flomo_export(
        book,
        webhook_url="https://flomo.stub/hook_b",
        fallback_dir=ckpt_b,
        skip_uncertain=True,
    )
    assert r_to3.ok is True
    assert received_b == memos


# ==================== 问题 13：六大格式导出与书斋 API 补齐延展研究 ====================


def test_issue13_research_markdown_across_all_exporters_and_apis(tmp_path: Path) -> None:
    from docx import Document  # type: ignore

    token_short = "星港史料考证标志_XJ9021"
    research_short = f"延展档案核验：{token_short}，结合虚构地方志核对了十七世纪运河闸口费率演变。"
    book_short = _make_sample_export_book("bk_res_short", research_markdown=research_short)
    book_empty = _make_sample_export_book("bk_res_empty", research_markdown="")

    # 1. Obsidian
    res_obs = execute_obsidian_export(book_short, target_root=tmp_path / "obs", include_canvas=False)
    assert res_obs.ok
    obs_text = Path(res_obs.written_paths[0]).read_text(encoding="utf-8")
    assert "## 延展研究" in obs_text and token_short in obs_text

    # 2. Notion
    notion_payload = build_notion_page_payload(book_short, database_id="db_1")
    notion_texts = [_block_plain_text(b) for b in notion_payload["children"]]
    assert "延展研究" in notion_texts and any(token_short in t for t in notion_texts)

    # 3. Word (.docx)
    res_docx = export_book_to_docx(book_short, output_dir=tmp_path / "docx")
    assert res_docx.ok
    doc = Document(res_docx.written_paths[0])
    docx_full = "\n".join(p.text for p in doc.paragraphs)
    assert "延展研究" in docx_full and token_short in docx_full

    res_docx_empty = export_book_to_docx(book_empty, output_dir=tmp_path / "docx_empty")
    doc_empty = Document(res_docx_empty.written_paths[0])
    assert "延展研究" not in "\n".join(p.text for p in doc_empty.paragraphs)

    # 4. 印象笔记 (.enex)
    enex_xml = build_enex_xml(book_short)
    ET.fromstring(enex_xml)
    assert "<h2>延展研究</h2>" in enex_xml and token_short in enex_xml
    assert "<h2>延展研究</h2>" not in build_enex_xml(book_empty)
    res_enex = execute_enex_export(book_short, output_dir=tmp_path / "enex")
    assert res_enex.ok

    # 5. 单书网页 (.html)
    html_text = render_book_html_report(book_short)
    assert "延展研究" in html_text and token_short in html_text
    assert 'id="research"' in html_text
    assert 'id="research"' not in render_book_html_report(book_empty)
    res_html = execute_html_export(book_short, output_dir=tmp_path / "html")
    assert res_html.ok

    # 6. flomo（短延展研究完整附带；长延展研究给摘要与完整版查看提示，即使主线较多也不静默丢弃）
    flomo_short = build_flomo_memos(book_short, max_cards=4)
    assert any("延展研究" in m and token_short in m for m in flomo_short)

    long_token = "长篇考证标志_LP8842"
    long_research = (f"{long_token}：" + "关于运河闸口制度与跨城契约的史料对照说明。" * 25).strip()
    book_long = _make_sample_export_book("bk_res_long", research_markdown=long_research)
    flomo_long = build_flomo_memos(book_long, max_cards=4)
    assert any("延展研究" in m and long_token in m and ("Obsidian" in m or "书斋" in m) for m in flomo_long)

    # 7. 书斋 API (/api/v1/gallery) 与单书详情 API (/api/v1/books/{id}) 透传 research_markdown
    app = create_app(home_override=tmp_path / "api_home", demo=False)
    rt = app.state.runtime
    bid = _seed_book_with_highlights(
        rt.repo,
        title="虚构港务考",
        author="赵六",
        chapter_title="第一章",
        quotes=["港务规则依托公开记录维系。"],
        ext_id="port_api_1",
    )
    rt.repo.update_book_metadata(bid, {"research_markdown": research_short})
    client = TestClient(app)

    gal_resp = client.get("/api/v1/gallery")
    assert gal_resp.status_code == 200
    gal_books = gal_resp.json()["books"]
    assert len(gal_books) == 1
    assert token_short in gal_books[0]["research_markdown"]

    detail_resp = client.get(f"/api/v1/books/{bid}")
    assert detail_resp.status_code == 200
    assert token_short in detail_resp.json()["book"]["research_markdown"]


# ==================== 问题 14：CLI/MCP 对齐、对话阶段自然选择、年度回顾依据标注 ====================


def test_issue14_cli_and_mcp_remove_restore_align_patch_context(tmp_path: Path, capsys) -> None:
    home = tmp_path / "h14_tools"
    paths = get_app_paths(home)
    repo = LibraryRepository(Database(paths.db_file))
    quotes = [
        "高位蓄水塔依靠重力势能维持夜间管网水压平衡。",
        "老城区铸铁供水干管每五年执行一次超声波测厚。",
        "分区分时加压策略显著降低了高峰期的爆管风险。",
        "雨季初期径流含沙量高须先经沉砂池静置过滤。",
        "居民水表远程抄录能及时发现隐蔽暗管渗漏点。",
        "跨流域调水工程的调度预案需要兼顾生态基流。",
        "工业循环冷却水回用率提升缓解了旱季供水压力。",
        "山谷林地植被覆盖率直接影响上游水库蓄水稳定性。",
        "老旧石渠改建暗涵后沿途蒸发与渗漏损失减半。",
        "冬季寒潮来临前须对外露阀门井加装保温填充层。",
    ]
    bid = _seed_book_with_highlights(
        repo,
        title="虚构水网志",
        author="钱七",
        chapter_title="第一章 蓄水池",
        quotes=quotes,
        ext_id="water_10",
    )
    # 70% 匹配电子书（7/10 命中）
    epub = _make_epub(
        tmp_path / "water_70.epub",
        title="虚构水网志",
        author="钱七",
        chapter_title="第一章 蓄水池",
        paragraphs=quotes[:7]
        + [
            "剧场木质穹顶的声学反射板按弧面角度精心布置。",
            "图书装帧师选用无酸棉纸修复破损古籍书脊。",
            "天文台圆顶启闭轨道在深秋涂抹耐低温润滑脂。",
        ],
    )

    # --- CLI: remove -> restore -> align (unconfirmed then confirmed) -> patch-context ---
    assert cli_main(["--home", str(home), "remove", "--book-id", bid]) == 0
    rm_out = json.loads(capsys.readouterr().out)
    assert rm_out["ok"] is True
    assert repo.list_visible_books() == []
    assert repo.get_book(bid) is not None  # 仅隐藏不删库

    assert cli_main(["--home", str(home), "restore", "--book-id", bid]) == 0
    rst_out = json.loads(capsys.readouterr().out)
    assert rst_out["ok"] is True
    assert len(repo.list_visible_books()) == 1

    assert cli_main(["--home", str(home), "align", bid, "--ebook", str(epub)]) == 0
    al_unconf = json.loads(capsys.readouterr().out)
    assert al_unconf["edition_status"] == "needs_confirmation"
    assert al_unconf["context_written_count"] == 0

    assert cli_main(["--home", str(home), "align", bid, "--ebook", str(epub), "--confirmed"]) == 0
    al_conf = json.loads(capsys.readouterr().out)
    assert al_conf["edition_status"] == "confirmed"
    assert al_conf["context_written_count"] == 7
    assert al_conf["uncovered_count"] == 3

    unmatched_ev_id = next(ev["id"] for ev in repo.get_book(bid)["evidence"] if ev["limited_evidence"])
    assert (
        cli_main(
            [
                "--home",
                str(home),
                "patch-context",
                bid,
                "--evidence-id",
                unmatched_ev_id,
                "--text",
                "手工补录：蓄水池在旱季优先保障居民饮水。",
            ]
        )
        == 0
    )
    patch_out = json.loads(capsys.readouterr().out)
    assert patch_out["ok"] is True
    assert patch_out["context_coverage"]["covered_count"] == 8
    assert patch_out["context_coverage"]["uncovered_count"] == 2

    # --- MCP: 工具声明与调用对齐 ---
    srv = ReadingSynthesisMCPServer(home_override=home, demo=False)
    tools_resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {"remove_book", "restore_book", "align_book_fulltext", "patch_book_context"}.issubset(tool_names)

    m_rm = srv.call_tool("remove_book", {"book_id": bid})
    assert m_rm["ok"] is True
    assert srv.call_tool("list_books", {})["books"] == []

    m_rst = srv.call_tool("restore_book", {"book_id": bid})
    assert m_rst["ok"] is True
    assert len(srv.call_tool("list_books", {})["books"]) == 1

    m_align = srv.call_tool("align_book_fulltext", {"book_id": bid, "ebook_path": str(epub), "confirmed": True})
    assert m_align["ok"] is True
    assert m_align["edition_status"] == "confirmed"
    assert m_align["context_written_count"] == 7

    remaining_unmatched = next(ev["id"] for ev in repo.get_book(bid)["evidence"] if ev["limited_evidence"])
    m_patch = srv.call_tool(
        "patch_book_context",
        {
            "book_id": bid,
            "evidence_id": remaining_unmatched,
            "snippet_text": "MCP 补录：供水干管定期检修。",
        },
    )
    assert m_patch["ok"] is True
    assert m_patch["context_coverage"]["covered_count"] == 9
    assert m_patch["context_coverage"]["uncovered_count"] == 1


def test_issue14_dialogue_natural_stage_selection_without_stuck_or_forced_turns(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "h14_dlg")
    bid = _seed_book_with_highlights(
        repo,
        title="虚构制度论",
        author="孙八",
        chapter_title="第一章 激励",
        quotes=["透明规则能降低长期协作中的道德风险。"],
        ext_id="dlg_1",
    )
    started = start_book_dialogue(repo, bid, force_new=True)
    sid = started["session"]["id"]
    confirm_dialogue_agenda(repo, sid, started["session"]["agenda"])

    def run_turn(msg: str, stage_override: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        events = list(stream_dialogue_turn(repo, session_id=sid, user_message=msg, stage_override=stage_override))
        meta = next(e["data"] for e in events if e["event"] == "meta")
        done = next(e["data"] for e in events if e["event"] == "done")
        return meta, done

    # 1. 中性发言连续两轮：不按固定轮数强行推进，保持在 clarify，同时给出 4 项可选下一步
    m1, d1 = run_turn("我先顺着作者的逻辑往下看这一段描述。")
    assert m1["stage"] == "clarify"
    option_stages = {opt["stage"] for opt in m1["available_next_stages"]}
    assert option_stages == {"clarify", "challenge", "expand", "synthesize"}
    assert d1["available_next_stages"] == m1["available_next_stages"]

    m2, _ = run_turn("这部分因果关系讲得比较细致，我再消化一下。")
    assert m2["stage"] == "clarify"

    # 2. 自然提出反例（不传 stage_override）：不再卡死在 clarify，自然切入 challenge
    m3, _ = run_turn("这个判断有没有反例？在什么边界条件下会失效？")
    assert m3["stage"] == "challenge"

    # 3. 自然要求跨书比较（不传 stage_override）：自然切入 expand
    m4, _ = run_turn("把这一观点和我书库里其他书横向比较一下。")
    assert m4["stage"] == "expand"

    # 4. 自然要求继续澄清原意（不传 stage_override）：可自然回到 clarify
    m5, _ = run_turn("再回到原文继续澄清一下作者这里的前置定义。")
    assert m5["stage"] == "clarify"

    # 5. 自然结束对话（不传 stage_override）：自然切入 synthesize
    m6, d6 = run_turn("差不多了，结束对话并帮我总结一下当前判断。")
    assert m6["stage"] == "synthesize"
    assert d6["session"]["current_stage"] == "synthesize"


def test_issue14_annual_checkup_marks_generic_fallback_when_no_llm(tmp_path: Path) -> None:
    _, repo = _new_repo(tmp_path, "h14_chk")
    _seed_book_with_highlights(
        repo,
        title="虚构农具演变史",
        author="周九",
        chapter_title="第一章 铁犁",
        quotes=["曲辕犁的改良提升了南方水田的翻耕效率。"],
        ext_id="chk_1",
    )
    _seed_book_with_highlights(
        repo,
        title="虚构水利年鉴",
        author="吴十",
        chapter_title="第二章 堰渠",
        quotes=["分洪渠的日常清淤依赖流域协作。"],
        ext_id="chk_2",
    )

    saved = generate_annual_checkup(repo, period_label="2026 虚构回顾", llm_config=None)
    report = saved["report"]
    assert report["mode"] == "local_grounded"
    assert report["is_generic_fallback"] is True
    assert report["analysis_basis"] == "local_rule_fallback"
    assert "通用候选" in report["basis_note"] or "未配置" in report["basis_note"]

    anti_list = report["anti_echo_reading_list"]
    assert len(anti_list) >= 1
    for item in anti_list:
        assert item["is_generic_fallback"] is True
        assert item.get("basis_note")
        assert "通用候选" in item["basis_note"]

    for spot in report["blind_spots"]:
        assert spot["is_generic_fallback"] is True
        assert spot.get("basis_note")

    html = render_annual_checkup_html(saved)
    assert "通用候选" in html


# ==================== 问题 15：环境变量优先级高于本地存储且不回写污染 ====================


def test_issue15_env_overrides_nonempty_stored_config_without_writeback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = get_app_paths(tmp_path / "h15_cfg")
    save_app_config(
        paths,
        {
            "llm": {
                "api_key": "sk-stored-persistent-11111111",
                "base_url": "https://stored.example.invalid/v1",
                "model": "stored-model-v1",
            },
            "weread": {"api_key": "wr-stored-22222222"},
            "exporters": {
                "notion_token": "ntn-stored-33333333",
                "notion_books_db_id": "db-stored-4444",
                "flomo_webhook_url": "https://stored.flomo.invalid/hook",
            },
        },
    )

    # 设置临时环境变量覆盖全部已有非空持久值
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-lower-priority")
    monkeypatch.setenv("COMMONPLACE_LLM_API_KEY", "sk-env-override-99999999")
    monkeypatch.setenv("COMMONPLACE_LLM_BASE_URL", "https://env.example.invalid/v1")
    monkeypatch.setenv("COMMONPLACE_LLM_MODEL", "env-model-v9")
    monkeypatch.setenv("WEREAD_API_KEY", "wr-env-override-88888888")
    monkeypatch.setenv("NOTION_API_KEY", "ntn-env-override-77777777")
    monkeypatch.setenv("COMMONPLACE_NOTION_BOOKS_DB_ID", "db-env-6666")
    monkeypatch.setenv("COMMONPLACE_FLOMO_WEBHOOK_URL", "https://env.flomo.invalid/hook")

    runtime_cfg = load_app_config(paths)
    assert runtime_cfg["llm"]["api_key"] == "sk-env-override-99999999"
    assert runtime_cfg["llm"]["base_url"] == "https://env.example.invalid/v1"
    assert runtime_cfg["llm"]["model"] == "env-model-v9"
    assert runtime_cfg["weread"]["api_key"] == "wr-env-override-88888888"
    assert runtime_cfg["exporters"]["notion_token"] == "ntn-env-override-77777777"
    assert runtime_cfg["exporters"]["notion_books_db_id"] == "db-env-6666"
    assert runtime_cfg["exporters"]["flomo_webhook_url"] == "https://env.flomo.invalid/hook"

    # 保存无关配置项（直接调用 save_app_config 及通过 Web 设置接口回传表单）不得将环境变量写回 config.json
    save_app_config(paths, {"preferences": {"max_context_chars": 8500}})

    app = create_app(home_override=paths.home, demo=False)
    client = TestClient(app)
    got_settings = client.get("/api/v1/settings").json()["settings"]
    assert got_settings["llm"]["model"] == "env-model-v9"
    assert got_settings["llm"]["base_url"] == "https://env.example.invalid/v1"

    # 模拟前端将当前 settings 表单改了一项无关偏好并回传 PUT /api/v1/settings
    put_resp = client.put(
        "/api/v1/settings",
        json={
            "llm": {
                "api_key": got_settings["llm"]["api_key"],
                "base_url": got_settings["llm"]["base_url"],
                "model": got_settings["llm"]["model"],
                "temperature": 0.25,
            },
            "preferences": {"default_language": "zh-CN"},
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["settings"]["llm"]["model"] == "env-model-v9"

    # 核查落盘 config.json：原持久值完好无损，绝未被临时环境变量覆盖
    raw_disk = json.loads(paths.config_file.read_text(encoding="utf-8"))
    assert raw_disk["llm"]["api_key"] == "sk-stored-persistent-11111111"
    assert raw_disk["llm"]["base_url"] == "https://stored.example.invalid/v1"
    assert raw_disk["llm"]["model"] == "stored-model-v1"
    assert raw_disk["llm"]["temperature"] == 0.25
    assert raw_disk["weread"]["api_key"] == "wr-stored-22222222"
    assert raw_disk["exporters"]["notion_token"] == "ntn-stored-33333333"
    assert raw_disk["exporters"]["notion_books_db_id"] == "db-stored-4444"
    assert raw_disk["exporters"]["flomo_webhook_url"] == "https://stored.flomo.invalid/hook"
    assert raw_disk["preferences"]["max_context_chars"] == 8500
