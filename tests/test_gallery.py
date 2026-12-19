"""极简阅读馆模块测试：Obsidian 目录扫描、演示书库转换、API 接口、CLI 与 MCP 工具。"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from commonplace.cli import main as cli_main
from commonplace.demo import seed_demo_library
from commonplace.gallery import (
    build_gallery_from_repo,
    build_gallery_from_vault,
    render_gallery_html,
)
from commonplace.mcp_server import ReadingSynthesisMCPServer
from commonplace.server import create_app
from commonplace.storage import Database, LibraryRepository


def _create_sample_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "穷查理宝典.md").write_text(
        """---
title: 穷查理宝典：查理·芒格智慧箴言录
author: 彼得·考夫曼 编
translator: 李继宏
publisher: 中信出版社
finishedAt: 2026-03-18
highlightCount: 2
---

# 穷查理宝典

## 全书快速回顾

投资与重大人生决策需要建立在理性概率与跨学科思维模型之上。

## 重点内容与思考

### 1. 赔率错配与护城河复利

> [!quote] 原文｜第三讲 投资实务与企业护城河
> 用合理价格买进优质企业，胜过用极低价格买进平庸公司。

时间是优质企业的助力，却是平庸企业的消耗项。

## 原始划线

### 第二讲 论基本的、普世的智慧

> 我们寻找的是那种获胜几率是两分之一、赔率是一赔三的马，你要寻找的是标错赔率的赌局。

批注：赔率错配决定何时出手。

### 第三讲 投资实务与企业护城河

> 用合理价格买进优质企业，胜过用极低价格买进平庸公司。
""",
        encoding="utf-8",
    )

    (root / "塞氏企业.md").write_text(
        """---
title: 塞氏企业
author: 里卡多·塞姆勒
finishedAt: 2026-04-02
highlightCount: 1
---

# 塞氏企业

## 全书快速回顾

通过彻底公开财务账本与放权自治，把普通员工培养成具备经营判断力的合作者。

## 重点内容与思考

### 1. 透明账本与工人自治

> [!quote] 原文｜第二部 财务透明
> 我们为所有员工开设财务课程，让每个小组自己估算收入与利润。

没有财务常识支撑的放权只会演变为混乱。

## 原始划线

### 第二部 财务透明

> 我们为所有员工开设财务课程，让每个小组自己估算收入与利润。
""",
        encoding="utf-8",
    )

    comp_dir = root / "主题对读"
    comp_dir.mkdir(parents=True, exist_ok=True)
    (comp_dir / "理性模型与组织透明.md").write_text(
        """---
title: 理性决策清单与一线透明自治如何互补？
tab_title: 决策模型 × 组织透明
books:
  - 穷查理宝典
  - 塞氏企业
lead: 将个人投资理性与企业基层透明自治放在同一框架下审视。
---

# 理性决策清单与一线透明自治如何互补？

## 理论脉络

### 1934–1949｜经典起点｜《证券分析》· 本杰明·格雷厄姆
确立安全边际原则，把投资判断拉回资产底价计算。

### 1970s–2000s｜复利转向｜《穷查理宝典》
主张以合理价格买进护城河企业并运用跨学科思维模型。

### 1980s–1990s｜制度放权｜《塞氏企业》
通过公开账本与培训一线员工，让基层具备经营判断力。

### 2012｜反方观点｜《反脆弱》· 纳西姆·塔勒布
提醒在极端黑天鹅环境下审视历史模型的局限。

## 两书立场

### 《穷查理宝典》· 彼得·考夫曼 编

靠跨学科思维模型守住能力圈，减少系统性误判。

个人决策应以概率与清单对抗心理偏差。

> [!quote] 第三讲
> 用合理价格买进优质企业，胜过用极低价格买进平庸公司。

### 《塞氏企业》· 里卡多·塞姆勒

靠财务透明与基层赋权激发一线判断力。

组织把信息交给一线，从而缩短决策链条。

> [!quote] 第二部
> 我们为所有员工开设财务课程，让每个小组自己估算收入与利润。

## 分歧所在

### 1. 判断权归属层级不同

前者强调少数核心决策者反复校准模型，后者强调把账本和经营权分散到一线小组。

## 合起来看

战略资本配置宜采用集中审慎的清单机制，而日常生产与协作则适合靠透明信息释放基层判断力。

## 原文依据

- 用合理价格买进优质企业，胜过用极低价格买进平庸公司。
- 我们为所有员工开设财务课程，让每个小组自己估算收入与利润。
""",
        encoding="utf-8",
    )

    (root / "思辨书单.md").write_text(
        """# 思辨书单

## 反脆弱：从不确定性中获益

- 作者：纳西姆·尼古拉斯·塔勒布
- 出版社：中信出版社
- 对照：《穷查理宝典》 / 《投资最重要的事》
- 它检视的前提：检视在极端黑天鹅环境下，历史经验模型是否依然可靠。
- 入选理由：从凸性收益与尾部风险角度补足价值投资的另一面视角。
- 豆瓣：https://book.douban.com/subject/25782902/
""",
        encoding="utf-8",
    )
    return root


def test_build_gallery_from_demo_repo(tmp_path: Path) -> None:
    repo = LibraryRepository(Database(tmp_path / "demo.db"))
    seed_demo_library(repo, force_reset=True)
    payload = build_gallery_from_repo(repo, source_label="示例书房")

    assert payload["source_mode"] == "library"
    assert len(payload["books"]) == 5
    assert len(payload["comparisons"]) == 2
    assert len(payload["extended_books"]) == 3

    for book in payload["books"]:
        assert book["cover"].startswith("data:image/jpeg;base64,")
        assert book["douban_url"].startswith("https://book.douban.com/subject/")
        assert book["title"]
        assert book["one_liner"]

    for ext in payload["extended_books"]:
        assert ext["cover"].startswith("data:image/jpeg;base64,")
        assert ext["douban_url"].startswith("https://book.douban.com/subject/")

    for comp in payload["comparisons"]:
        assert len(comp["lineage"]) == 4
        assert any(node["kind"] == "read" and node["book_id"] for node in comp["lineage"])
        assert any(node["kind"] == "extended" for node in comp["lineage"])
        assert any(node["kind"] == "classic" for node in comp["lineage"])

    html = render_gallery_html(payload)
    assert "书斋 · Commonplace" in html
    assert "穷查理宝典" in html
    assert "主题阅读" in html
    assert "思想脉络" in html
    assert "思辨书单" in html
    assert "computeLineageTreeLayout" in html
    assert "initStackEngine" in html


def test_build_gallery_from_vault_synthetic_and_real(tmp_path: Path) -> None:
    vault = _create_sample_vault(tmp_path / "obsidian_notes")
    payload = build_gallery_from_vault(vault, fetch_online=False)

    assert payload["source_mode"] == "vault"
    assert len(payload["books"]) == 2
    assert len(payload["comparisons"]) == 1
    assert len(payload["extended_books"]) == 1

    titles = {b["title"] for b in payload["books"]}
    assert titles == {"穷查理宝典", "塞氏企业"}
    assert all(b["cover"].startswith("data:image/jpeg;base64,") for b in payload["books"])
    assert all(b["related_comparison_id"] == payload["comparisons"][0]["id"] for b in payload["books"])
    lineage = payload["comparisons"][0]["lineage"]
    assert len(lineage) == 4
    assert [n["kind"] for n in lineage] == ["classic", "read", "read", "extended"]
    assert lineage[1]["book_id"] is not None
    assert lineage[3]["extended_title"] == "反脆弱"

    ext = payload["extended_books"][0]
    assert ext["title"] == "反脆弱"
    assert ext["against_books"] == ["《穷查理宝典》", "《投资最重要的事》"]
    assert "黑天鹅" in ext["challenges"]
    assert "凸性收益" in ext["reason"]

    # 如果显式通过环境变量提供了真实 Obsidian 导出目录，一并验证实际解析无异常
    import os

    real_vault_env = os.environ.get("COMMONPLACE_TEST_VAULT", "").strip()
    real_vault = Path(real_vault_env).expanduser() if real_vault_env else None
    if real_vault and real_vault.is_dir():
        real_payload = build_gallery_from_vault(real_vault, fetch_online=False)
        assert real_payload["source_mode"] == "vault"
        assert len(real_payload["books"]) >= 1
        munger = next((b for b in real_payload["books"] if b["title"] == "穷查理宝典"), None)
        assert munger is not None
        assert len(munger["sections"]) >= 1
        assert len(munger["highlights"]) >= 1


def test_gallery_api_cli_and_mcp(tmp_path: Path, capsys) -> None:
    vault = _create_sample_vault(tmp_path / "vault")

    # 1. FastAPI endpoints
    app = create_app(home_override=tmp_path / "home", demo=True)
    client = TestClient(app)

    resp = client.get("/api/v1/gallery")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["demo_mode"] is True
    assert len(body["books"]) == 5

    bad = client.put("/api/v1/gallery/folder", json={"vault_dir": str(tmp_path / "missing_dir")})
    assert bad.status_code == 400

    switched = client.put("/api/v1/gallery/folder", json={"vault_dir": str(vault)})
    assert switched.status_code == 200
    sw_body = switched.json()
    assert sw_body["source_mode"] == "vault"
    assert len(sw_body["books"]) == 2
    assert len(sw_body["comparisons"]) == 1
    assert len(sw_body["extended_books"]) == 1

    standalone = client.get("/api/v1/gallery/standalone.html")
    assert standalone.status_code == 200
    assert "text/html" in standalone.headers["content-type"]
    assert "理性决策清单与一线透明自治如何互补" in standalone.text

    reset = client.put("/api/v1/gallery/folder", json={"vault_dir": ""})
    assert reset.status_code == 200
    assert reset.json()["source_mode"] == "library"
    assert len(reset.json()["books"]) == 5

    # 2. CLI gallery subcommand (demo + vault)
    out_demo = tmp_path / "demo-gallery.html"
    rc_demo = cli_main(["--home", str(tmp_path / "cli_home"), "--demo", "gallery", "--out", str(out_demo)])
    assert rc_demo == 0
    cli_demo_res = json.loads(capsys.readouterr().out)
    assert cli_demo_res["ok"] is True
    assert cli_demo_res["book_count"] == 5
    assert out_demo.is_file() and "穷查理宝典" in out_demo.read_text(encoding="utf-8")

    out_vault = tmp_path / "vault-gallery.html"
    rc_vault = cli_main(["--home", str(tmp_path / "cli_home"), "gallery", "--vault", str(vault), "--out", str(out_vault)])
    assert rc_vault == 0
    cli_vault_res = json.loads(capsys.readouterr().out)
    assert cli_vault_res["ok"] is True
    assert cli_vault_res["source_mode"] == "vault"
    assert cli_vault_res["book_count"] == 2
    assert out_vault.is_file()

    # 3. MCP build_reading_gallery tool
    srv = ReadingSynthesisMCPServer(home_override=tmp_path / "mcp_home", demo=True)
    mcp_out = tmp_path / "mcp-gallery.html"
    resp_mcp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 99,
            "method": "tools/call",
            "params": {
                "name": "build_reading_gallery",
                "arguments": {"vault_dir": str(vault), "output_path": str(mcp_out)},
            },
        }
    )
    assert resp_mcp is not None and resp_mcp["result"]["isError"] is False
    mcp_data = json.loads(resp_mcp["result"]["content"][0]["text"])
    assert mcp_data["ok"] is True
    assert mcp_data["book_count"] == 2
    assert mcp_out.is_file()


def test_large_book_over_80_highlights_preserved_everywhere(tmp_path: Path) -> None:
    """超过 80 条划线在深谈消化、成稿组装、MCP 语境包、通用 Markdown 与阅读馆中均完整保留、零截断。"""
    from commonplace.config import get_app_paths
    from commonplace.exporters.obsidian import execute_obsidian_export
    from commonplace.ingestors import sync_book_payload
    from commonplace.models import NormalizedBookPayload, NormalizedChapter, NormalizedEvidence
    from commonplace.synthesis.book_composer import _build_composer_material, compose_book_synthesis
    from commonplace.synthesis.dialogue import _format_evidence_digest

    paths = get_app_paths(tmp_path / "large_home")
    repo = LibraryRepository(Database(paths.db_file))

    chapters = [
        NormalizedChapter(chapter_uid=f"ch_{c}", chapter_idx=c, title=f"第 {c} 章 专题分析")
        for c in range(1, 6)
    ]
    evidence = [
        NormalizedEvidence(
            source_uid=f"hl_{i:03d}",
            kind="highlight",
            chapter_uid=f"ch_{(i - 1) // 19 + 1}",
            chapter_title=f"第 {(i - 1) // 19 + 1} 章 专题分析",
            quote_text=f"第 {i:03d} 条核心原文摘录：系统演化取决于激励结构与反馈延迟。",
            thought_text=f"第 {i:03d} 条个人批注" if i % 5 == 0 else "",
            location=f"{i * 10}-{i * 10 + 20}",
            created_at=f"2026-06-{(i % 28) + 1:02d}T10:00:00+00:00",
        )
        for i in range(1, 96)  # 95 条划线（远超旧版 36 / 40 上限）
    ]
    diff = sync_book_payload(
        repo,
        NormalizedBookPayload(
            source_platform="weread_api",
            external_book_id="wr_large_001",
            title="系统演化与组织边界",
            author="测试作者",
            chapters=chapters,
            evidence=evidence,
        ),
    )
    book = repo.get_book(diff.book_id)
    assert book is not None and len(book["evidence"]) == 95

    # 1. dialogue._format_evidence_digest 保留全部 95 条划线（按章节分组）
    digest = _format_evidence_digest(book)
    assert "第 001 条核心原文摘录" in digest
    assert "第 050 条核心原文摘录" in digest
    assert "第 095 条核心原文摘录" in digest

    # 2. book_composer 保留全部 95 条划线并支持 research_markdown + themes
    material = _build_composer_material(
        book,
        research_markdown="外部考证：相关制度研究源自 1970 年代交易成本经济学。",
        themes=["组织管理", "制度分析"],
    )
    assert "第 095 条核心原文摘录" in material
    assert "交易成本经济学" in material
    assert "组织管理" in material

    composed = compose_book_synthesis(
        repo,
        diff.book_id,
        research_markdown="外部考证：相关制度研究源自 1970 年代交易成本经济学。",
        themes=["组织管理", "制度分析"],
    )
    assert composed["ok"] is True
    assert composed["book"]["themes"] == ["组织管理", "制度分析"]
    assert "交易成本经济学" in composed["book"]["research_markdown"]

    # 3. MCP prepare_book_context 返回全部 95 条划线，且 ambiguous_highlights 可选不阻塞
    srv = ReadingSynthesisMCPServer(home_override=tmp_path / "large_home", demo=False)
    ctx_resp = srv.call_tool(
        "prepare_book_context",
        {"book_id": diff.book_id, "enable_network": False, "include_ambiguous": False},
    )
    assert ctx_resp["evidence_count"] == 95
    assert len(ctx_resp["evidence"]) == 95
    assert ctx_resp["ambiguous_highlights"] == []
    assert ctx_resp["themes"] == ["组织管理", "制度分析"]
    assert "交易成本经济学" in ctx_resp["research_markdown"]

    save_resp = srv.call_tool(
        "save_book_synthesis",
        {
            "book_id": diff.book_id,
            "overview_markdown": "全书讨论系统反馈与组织边界。",
            "conclusion_markdown": "激励与透明机制必须匹配组织阶段。",
            "research_markdown": "补充考证：奥斯特罗姆公共池塘资源治理案例。",
            "themes": ["组织管理", "制度设计"],
            "threads": [
                {
                    "order_no": 1,
                    "title": "反馈延迟与组织失真",
                    "evidence_ids": [book["evidence"][0]["id"], book["evidence"][-1]["id"]],
                    "prose_markdown": "层级越长，一线信号越容易失真。",
                    "open_tension": "规模扩张后如何保持短反馈链？",
                }
            ],
            "scan_cross_links": False,
        },
    )
    assert save_resp["ok"] is True
    assert save_resp["themes"] == ["组织管理", "制度设计"]
    assert save_resp["has_research_markdown"] is True

    # 4. 阅读馆保留全部 95 条划线 + 标准 Markdown 导出不含 Obsidian 专有语法且可完整回读
    gallery = build_gallery_from_repo(repo)
    assert gallery["books"][0]["highlight_count"] == 95
    assert len(gallery["books"][0]["highlights"]) == 95

    updated_book = repo.get_book(diff.book_id)
    assert updated_book is not None
    topic = repo.create_topic_card(
        {
            "title": "组织反馈机制",
            "summary": "比较层级与自治组织的反馈链条。",
            "source_book_ids": [diff.book_id],
        }
    )
    std_vault = tmp_path / "universal_md_out"
    res_std = execute_obsidian_export(
        updated_book,
        target_root=std_vault,
        topics=[topic],
        all_books=[updated_book],
        include_canvas=False,
        use_obsidian_callouts=False,
    )
    assert res_std.ok is True
    md_text = Path(res_std.written_paths[0]).read_text(encoding="utf-8")
    assert "主题:" in md_text and "  - 组织管理" in md_text
    assert "完成日期: 2026-06-" in md_text
    assert "## 延展研究" in md_text and "奥斯特罗姆" in md_text
    assert "[!info]" not in md_text
    assert "[!quote]" not in md_text
    assert "[!note]" not in md_text
    assert "[!question]" not in md_text
    assert "[[" not in md_text
    assert "第 095 条核心原文摘录" in md_text
    assert any("/主题阅读/" in p for p in res_std.written_paths)

    # 通用 Markdown 导出目录回读后仍保留全部 95 条划线与主题标签
    reloaded = build_gallery_from_vault(std_vault / "阅读", fetch_online=False)
    assert len(reloaded["books"]) == 1
    assert len(reloaded["books"][0]["highlights"]) == 95
    assert reloaded["books"][0]["themes"] == ["组织管理", "制度设计"]


def test_dialogue_prompts_and_signal_based_stage_progression(tmp_path: Path) -> None:
    """验证提示词已去除机械字数/追问上限，且深谈阶段仅按显式切换或收束信号推进。"""
    from commonplace.config import get_app_paths
    from commonplace.ingestors import parse_weread_text, sync_book_payload
    from commonplace.llm.prompts import (
        AGENDA_SYSTEM_PROMPT,
        COMPOSE_BOOK_SYSTEM_PROMPT,
        DIALOGUE_TURN_SYSTEM_PROMPT,
    )
    from commonplace.synthesis.dialogue import (
        confirm_dialogue_agenda,
        start_book_dialogue,
        stream_dialogue_turn,
    )

    assert "220–420" not in DIALOGUE_TURN_SYSTEM_PROMPT
    assert "末尾只提出 1 个" not in DIALOGUE_TURN_SYSTEM_PROMPT
    assert "2–3 段" not in AGENDA_SYSTEM_PROMPT
    assert "2–3 段" not in COMPOSE_BOOK_SYSTEM_PROMPT
    for keyword in ("强反方立论", "具体语境与文本处境检验", "已有书库对撞", "待核验"):
        assert keyword in DIALOGUE_TURN_SYSTEM_PROMPT

    paths = get_app_paths(tmp_path / "dlg_home")
    repo = LibraryRepository(Database(paths.db_file))
    diff = sync_book_payload(
        repo,
        parse_weread_text(
            "《测试之书》\n作者甲\n1个笔记\n◆ 第一章\n>> 制度激励决定长期行为轨迹。\n"
        ),
    )
    started = start_book_dialogue(repo, diff.book_id)
    sid = started["session"]["id"]
    confirm_dialogue_agenda(repo, sid, started["session"]["agenda"])

    # 连续三轮普通推进发言，不应按轮次机械跳阶段
    for msg in ("先确认作者的前提假设。", "我觉得这个前提在组织扩张时会变化。", "如果放到历史案例里再看呢？"):
        events = list(stream_dialogue_turn(repo, session_id=sid, user_message=msg))
        meta_evt = next(e for e in events if e["event"] == "meta")
        assert meta_evt["data"]["stage"] == "clarify"

    # 显式 stage_override 可精准切换
    events_ch = list(
        stream_dialogue_turn(
            repo,
            session_id=sid,
            user_message="请给我一个强反方视角。",
            stage_override="challenge",
        )
    )
    assert next(e for e in events_ch if e["event"] == "meta")["data"]["stage"] == "challenge"

    # 读者发出自然收束信号时自动过渡到 synthesize
    events_syn = list(
        stream_dialogue_turn(
            repo,
            session_id=sid,
            user_message="思路清楚了，这个议题我们先总结收束一下。",
        )
    )
    assert next(e for e in events_syn if e["event"] == "meta")["data"]["stage"] == "synthesize"


def test_remove_and_restore_book_library_and_vault_modes(tmp_path: Path) -> None:
    """验证移出书架/恢复在 library 模式（删库+写忽略+阻止重同步复活）与 vault 模式（仅隐藏、绝不删原文件）下的行为。"""
    from commonplace.ingestors import sync_book_payload
    from commonplace.models import NormalizedBookPayload, NormalizedEvidence

    # 1. Library 模式：删除 SQLite（含级联表）并写入 ignored_books，阻止重新同步复活
    lib_home = tmp_path / "lib_home"
    app = create_app(home_override=lib_home, demo=False)
    rt = app.state.runtime

    payload_keep = NormalizedBookPayload(
        source_platform="weread_api",
        external_book_id="ext_keep_01",
        title="保留之书",
        author="作者一",
        evidence=[
            NormalizedEvidence(
                source_uid="k1",
                kind="highlight",
                chapter_title="第一章",
                quote_text="长期复利依赖可重复的判断框架。",
                created_at="2025-08-10T00:00:00+00:00",
            )
        ],
    )
    payload_drop = NormalizedBookPayload(
        source_platform="weread_api",
        external_book_id="ext_drop_02",
        title="临时试读本：草稿版",
        author="作者二",
        evidence=[
            NormalizedEvidence(
                source_uid="d1",
                kind="highlight",
                chapter_title="第一章",
                quote_text="这是一条需要随书移除的测试摘录。",
                created_at="2025-09-01T00:00:00+00:00",
            )
        ],
    )
    d_keep = sync_book_payload(rt.repo, payload_keep)
    d_drop = sync_book_payload(rt.repo, payload_drop)
    rt.repo.replace_threads(
        d_drop.book_id,
        [{"order_no": 1, "title": "临时主线", "prose_markdown": "待删除主线内容。"}],
    )
    rt.repo.add_idea_spark(book_id=d_drop.book_id, content="待级联清理的灵感")
    rt.repo.upsert_cross_link(
        {
            "source_book_id": d_keep.book_id,
            "target_book_id": d_drop.book_id,
            "relation_type": "complements",
            "rationale": "测试跨书关联",
        }
    )

    client = TestClient(app)
    before = client.get("/api/v1/gallery").json()
    assert len(before["books"]) == 2

    rem = client.delete(f"/api/v1/gallery/books/{d_drop.book_id}")
    assert rem.status_code == 200
    rem_body = rem.json()
    assert rem_body["ok"] is True
    assert rem_body["removed"]["deleted_from_db"] is True
    assert len(rem_body["books"]) == 1
    assert rem_body["books"][0]["id"] == d_keep.book_id
    assert "ext_drop_02" in rem_body["ignored_books"]["external_ids"]
    assert "临时试读本" in rem_body["ignored_books"]["titles"]

    # 确认数据库与级联表均已彻底清理
    assert rt.repo.get_book(d_drop.book_id) is None
    with rt.db.transaction() as conn:
        for table in ("chapters", "evidence_items", "synthesis_threads", "idea_sparks", "evidence_fts", "threads_fts"):
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE book_id = ?", (d_drop.book_id,)).fetchone()[0]
            assert cnt == 0, f"{table} should be cascaded empty"
        lnk_cnt = conn.execute(
            "SELECT COUNT(*) FROM cross_links WHERE source_book_id = ? OR target_book_id = ?",
            (d_drop.book_id, d_drop.book_id),
        ).fetchone()[0]
        assert lnk_cnt == 0

    # 再次同步该书时必须被 ignored_books 拦截，不会复活
    resync_blocked = sync_book_payload(rt.repo, payload_drop, ignored_books=rt.config().get("ignored_books"))
    assert resync_blocked.skipped_ignored is True
    assert len(rt.repo.list_books()) == 1

    # 恢复忽略记录后，再次同步即可重新入库
    restored = client.post("/api/v1/gallery/books/restore", json={"external_id": "ext_drop_02"})
    assert restored.status_code == 200
    assert restored.json()["ignored_books"]["external_ids"] == []
    assert restored.json()["ignored_books"]["titles"] == []
    resync_ok = sync_book_payload(rt.repo, payload_drop, ignored_books=rt.config().get("ignored_books"))
    assert resync_ok.skipped_ignored is False
    assert len(rt.repo.list_books()) == 2

    # 2. Vault 模式：仅写入 ignored_books，绝不删除原始 Markdown 文件，且可一键恢复
    vault = _create_sample_vault(tmp_path / "safe_vault")
    munger_md = vault / "穷查理宝典.md"
    original_md_content = munger_md.read_text(encoding="utf-8")

    sw = client.put("/api/v1/gallery/folder", json={"vault_dir": str(vault)})
    assert sw.status_code == 200
    vault_books = sw.json()["books"]
    assert len(vault_books) == 2
    munger_book = next(b for b in vault_books if b["title"] == "穷查理宝典")

    v_rem = client.delete(f"/api/v1/gallery/books/{munger_book['id']}")
    assert v_rem.status_code == 200
    v_rem_body = v_rem.json()
    assert v_rem_body["removed"]["source_mode"] == "vault"
    assert v_rem_body["removed"]["deleted_from_db"] is False
    assert [b["title"] for b in v_rem_body["books"]] == ["塞氏企业"]
    assert "穷查理宝典" in v_rem_body["ignored_books"]["titles"]
    # 原始 Obsidian 文件完好无损
    assert munger_md.is_file()
    assert munger_md.read_text(encoding="utf-8") == original_md_content

    v_res = client.post("/api/v1/gallery/books/restore", json={"title": "穷查理宝典"})
    assert v_res.status_code == 200
    assert {b["title"] for b in v_res.json()["books"]} == {"穷查理宝典", "塞氏企业"}
    assert v_res.json()["ignored_books"]["titles"] == []


def test_gallery_year_month_themes_aggregation_and_rich_multi_node_lineage(tmp_path: Path) -> None:
    """验证 year/year_month 标准化、themes 聚合（不虚构标签）以及 >4 节点含关系/前驱/分支的理论脉络解析。"""
    vault = tmp_path / "themed_vault"
    vault.mkdir(parents=True, exist_ok=True)
    (vault / "穷查理宝典.md").write_text(
        """---
title: 穷查理宝典
author: 彼得·考夫曼
finishedAt: 2026-03-18
主题:
  - 投资思维
  - 理性决策
---

# 穷查理宝典

## 全书回顾

以护城河复利与跨学科思维模型减少误判。
""",
        encoding="utf-8",
    )
    (vault / "投资最重要的事.md").write_text(
        """---
title: 投资最重要的事
author: 霍华德·马克斯
finishedAt: 2024-11-05
themes: [投资思维, 周期框架]
---

# 投资最重要的事

## 全书回顾

用第二层思维识别市场周期与预期差。
""",
        encoding="utf-8",
    )
    (vault / "无日期测试书.md").write_text(
        """---
title: 无日期测试书
author: 某学者
tags: [阅读笔记, weread_api, 组织管理]
---

# 无日期测试书

## 全书回顾

考察扁平组织中的协作机制。
""",
        encoding="utf-8",
    )

    comp_dir = vault / "主题对读"
    comp_dir.mkdir(parents=True, exist_ok=True)
    (comp_dir / "投资思想六节点谱系.md").write_text(
        """---
title: 价值投资从安全边际到反脆弱的六阶段演进
tab_title: 投资思维谱系
books:
  - 穷查理宝典
  - 投资最重要的事
---

# 价值投资从安全边际到反脆弱的六阶段演进

## 理论脉络

### 1934｜古典起点｜《证券分析》· 本杰明·格雷厄姆
- 关系：起点
- 分支：价值投资主干
奠定安全边际与资产清算底价基础。

### 1958｜成长补充｜《怎样选择成长股》· 菲利普·费雪
- 关系：修正
- 前驱：《证券分析》
- 分支：成长质量
引入管理层质地与行业长期空间评估。

### 1970s｜复利转向｜《穷查理宝典》
- 关系：继承
- 前驱：《怎样选择成长股》
- 分支：护城河复利
主张以合理价格持有高资本回报企业。

### 1973｜有效市场质疑｜《漫步华尔街》· 伯顿·马尔基尔
- 关系：外部反制
- 前驱：《证券分析》
- 分支：指数化反制
以随机漫步和低费率指数挑战主动选股。

### 1990s｜周期校准｜《投资最重要的事》
- 关系：分支竞争
- 前驱：《穷查理宝典》
- 分支：周期预期差
强调周期钟摆与第二层思维。

### 2012｜尾部冲击｜《反脆弱》· 纳西姆·塔勒布
- 关系：外部反制
- 前驱：《投资最重要的事》
- 分支：极端风险
提出杠铃结构与反脆弱对冲尾部黑天鹅。

## 合起来看

将六代思想并置，可清晰辨识不同市场环境下的工具边界。
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, fetch_online=False)
    by_title = {b["title"]: b for b in payload["books"]}

    assert by_title["穷查理宝典"]["year"] == "2026"
    assert by_title["穷查理宝典"]["year_month"] == "2026-03"
    assert by_title["穷查理宝典"]["themes"] == ["投资思维", "理性决策"]

    assert by_title["投资最重要的事"]["year"] == "2024"
    assert by_title["投资最重要的事"]["year_month"] == "2024-11"
    assert by_title["投资最重要的事"]["themes"] == ["投资思维", "周期框架"]

    # 无日期书籍 year/year_month 为空串，且系统样板标签（阅读笔记 / weread_api）已过滤
    assert by_title["无日期测试书"]["year"] == ""
    assert by_title["无日期测试书"]["year_month"] == ""
    assert by_title["无日期测试书"]["themes"] == ["组织管理"]

    # 顶层 themes 聚合按数量降序排列并自动关联对应的主题对读
    themes_by_name = {t["name"]: t for t in payload["themes"]}
    assert themes_by_name["投资思维"]["count"] == 2
    assert set(themes_by_name["投资思维"]["book_ids"]) == {
        by_title["穷查理宝典"]["id"],
        by_title["投资最重要的事"]["id"],
    }
    assert themes_by_name["投资思维"]["comparison_id"] == payload["comparisons"][0]["id"]

    # 理论脉络支持超过 4 个节点，准确解析 relation / parent / branch，并把旧标签自动转为通俗中文
    lineage = payload["comparisons"][0]["lineage"]
    assert len(lineage) == 6
    assert lineage[1]["relation"] == "修正"
    assert lineage[1]["parent"] == "《证券分析》"
    assert lineage[1]["branch"] == "成长质量"
    assert lineage[3]["relation"] == "反方观点"
    assert lineage[4]["relation"] == "并行路线"
    assert lineage[4]["book_id"] == by_title["投资最重要的事"]["id"]
    assert lineage[5]["relation"] == "反方观点"

    # SQLite 书库模式：仅返回显式保存的 metadata.themes，绝不虚构标签
    repo = LibraryRepository(Database(tmp_path / "theme_repo.db"))
    b1_id, _ = repo.upsert_book(
        {"title": "有主题书", "title_clean": "有主题书", "author": "甲", "themes": ["组织管理", "领导力"]}
    )
    b2_id, _ = repo.upsert_book({"title": "无主题书", "title_clean": "无主题书", "author": "乙"})
    repo.upsert_evidence_batch(
        b1_id,
        [
            {
                "source_uid": "e1",
                "chapter_title": "第一章",
                "quote_text": "组织边界由沟通成本决定。",
                "created_at": "2025-05-12T08:00:00+00:00",
                "fingerprint": "fp1",
            }
        ],
    )
    repo_payload = build_gallery_from_repo(repo)
    repo_by_id = {b["id"]: b for b in repo_payload["books"]}
    assert repo_by_id[b1_id]["year"] == "2025"
    assert repo_by_id[b1_id]["year_month"] == "2025-05"
    assert repo_by_id[b1_id]["themes"] == ["组织管理", "领导力"]
    assert repo_by_id[b2_id]["year"] == ""
    assert repo_by_id[b2_id]["year_month"] == ""
    assert repo_by_id[b2_id]["themes"] == []


def test_notion_chunked_export_over_40_highlights_and_over_90_blocks(monkeypatch) -> None:
    """验证 Notion 导出在 >40 条划线且顶层块超过 90 个时，完整按章节分组折叠并通过 PATCH 分批追加。"""
    from commonplace.exporters import notion as notion_mod

    chapters = [{"title": f"第 {c} 章"} for c in range(1, 3)]
    evidence = [
        {
            "id": f"ev_{i:03d}",
            "kind": "highlight",
            "chapter_title": "第 1 章" if i <= 90 else "第 2 章",
            "quote_text": f"划线内容编号 {i:03d}",
            "thought_text": f"想法 {i:03d}" if i % 10 == 0 else "",
        }
        for i in range(1, 106)  # 105 条划线（第 1 章 90 条应拆为 80 + 10 两个 toggle，第 2 章 15 条为 1 个 toggle）
    ]
    # 制造超过 90 个顶层块（95 段 overview 段落 + 章节 toggle）
    book = {
        "id": "book_notion_big",
        "title": "超长划线测试书",
        "author": "测试作者",
        "overview_markdown": "\n\n".join(f"第 {i} 段全书回顾论述。" for i in range(1, 96)),
        "research_markdown": "延伸研究说明段落。",
        "conclusion_markdown": "阶段性综合判断。",
        "chapters": chapters,
        "evidence": evidence,
        "threads": [],
    }

    payload = notion_mod.build_notion_page_payload(book, database_id="db_big")
    toggles = [b for b in payload["children"] if b["type"] == "toggle"]
    assert len(toggles) == 3  # 第 1 章(80) + 第 1 章(10) + 第 2 章(15)
    assert all(len(t["toggle"]["children"]) <= notion_mod.NOTION_MAX_TOGGLE_CHILDREN for t in toggles)
    exported_bullets = sum(len(t["toggle"]["children"]) for t in toggles)
    assert exported_bullets == 105
    assert len(payload["children"]) > 95  # 绝不被旧版 [:95] 静默截断

    recorded_calls: list[tuple[str, str, int]] = []

    class _FakeResp:
        def __init__(self, body: dict):
            self._body = body

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._body

    def _fake_request_json(method: str, url: str, *, payload: dict, headers=None, timeout: float = 30.0):
        blocks = list((payload or {}).get("children") or [])
        assert len(blocks) <= 90
        recorded_calls.append((method.upper(), url, len(blocks)))
        if method.upper() == "POST":
            return _FakeResp({"id": "page_test_123", "url": "https://www.notion.so/page_test_123"})
        return _FakeResp({"results": []})

    monkeypatch.setattr(notion_mod, "http_request_json", _fake_request_json)
    res = notion_mod.execute_notion_export(book, token="secret_test_token", database_id="db_big")
    assert res.ok is True
    assert res.details["page_id"] == "page_test_123"
    assert res.details["evidence_exported"] == 105
    assert res.details["chunks_sent"] >= 2
    assert recorded_calls[0][0] == "POST"
    assert any(method == "PATCH" and "/blocks/page_test_123/children" in url for method, url, _ in recorded_calls)
    assert sum(cnt for _, _, cnt in recorded_calls) == len(payload["children"])


def test_thematic_reading_three_book_matrix_and_generic_quotes(tmp_path: Path) -> None:
    """验证严格按照 references/thematic-reading.md 编写的三书《主题阅读》文档解析零脏条目且准确拆出 quote_source。"""
    vault = tmp_path / "thematic_vault"
    vault.mkdir(parents=True, exist_ok=True)
    for title, author, date_str, quote_hdr, quote_body in (
        ("塞氏企业", "里卡多·塞姆勒", "2025-05", "> 原文｜第二部 财务透明", "我们为所有员工开设财务课程。"),
        ("不拘一格", "里德·哈斯廷斯", "2025-08", "> **原文｜第一章 人才密度**", "高人才密度是取消流程审批的前提。"),
        ("格鲁夫给经理人的第一课", "安迪·格鲁夫", "2026-01", "> 原文｜第三章 管理杠杆率", "经理人的产出等于其所管辖组织的产出。"),
    ):
        (vault / f"{title}.md").write_text(
            f"""---
书名: {title}
作者: {author}
完成日期: {date_str}
主题:
  - 组织与激励
---

# {title}

## 全书快速回顾

围绕组织管理与一线决策权展开分析。

## 重点内容与思考

本节前导说明不应被误判为小节标题。

### 1. 核心机制

{quote_hdr}
{quote_body}

这是关于《{title}》核心机制的连续书面论述。
""",
            encoding="utf-8",
        )

    tr_dir = vault / "主题阅读"
    tr_dir.mkdir(parents=True, exist_ok=True)
    (tr_dir / "组织自治与控制权演进.md").write_text(
        """---
type: 主题阅读
title: 组织自治的制度前提：透明培养、人才筛选还是管理杠杆？
tab_title: 组织自治三路线
主题:
  - 组织与激励
books:
  - 塞氏企业
  - 不拘一格
  - 格鲁夫给经理人的第一课
lead: 将三部管理著作并置，检验去层级与授权各自依赖的前提边界。
---

# 组织自治的制度前提：透明培养、人才筛选还是管理杠杆？

## 思想脉络

以下节点按管理思想演进次序排列，保留并行路线关系。

### 1. 1983｜管理基准｜《格鲁夫给经理人的第一课》
- 作者：安迪·格鲁夫
- 关系：理论源头
- 分支：管理杠杆
以产出度量与目标对齐建立现代授权基准。

### 2. 1980s–1990s｜制度放权｜《塞氏企业》
- 作者：里卡多·塞姆勒
- 关系：修正转向
- 上游：《格鲁夫给经理人的第一课》
- 分支：透明培养
依靠全面财务公开与一线培训释放普通员工判断力。

### 3. 2000s–2020s｜人才筛选｜《不拘一格》
- 作者：里德·哈斯廷斯
- 关系：并行路线
- 上游：《格鲁夫给经理人的第一课》
- 分支：高人才密度
通过顶薪严选与留任测试减少流程审批。

## 各自立场

当参与书籍达到 3 本及以上时，先附多书立场矩阵表，再按书展开逐字引文与论述。

| 书目 | 核心主张 | 隐含前提 | 适用边界 |
|---|---|---|---|
| 《塞氏企业》 | 透明账本与民主自治 | 长期雇佣与财报培训 | 传统制造与成熟业务 |
| 《不拘一格》 | 高人才密度换取自由 | 极高薪酬预算与淘汰机制 | 高毛利创意与科技行业 |
| 《格鲁夫给经理人的第一课》 | 可度量的管理杠杆 | 明确产出指标与中层教练 | 快速扩张的工程组织 |

### 《塞氏企业》· 里卡多·塞姆勒

> 原文｜第二部 财务透明
> 我们为所有员工开设财务课程，让每个小组自己估算收入与利润。

财务透明配系统培训是基层自治得以成立的基础。

### 《不拘一格》· 里德·哈斯廷斯

> **原文｜第一章 人才密度**
> 高人才密度是取消流程审批的先决条件。

将筛选前置到招聘与留任测试，从而降低事后审批成本。

### 《格鲁夫给经理人的第一课》· 安迪·格鲁夫

> 原文｜第三章 管理杠杆率
> 经理人的产出等于其所管辖组织及其影响范围内组织的产出。

强调中层教练与清晰指标为授权划定边界。

## 核心分歧

下面归纳三本书在制度前提上的实质冲突。

### 01. 能力来源：内部培养还是外部严选

塞氏企业相信普通员工经由透明信息与培训可以胜任经营判断，奈飞则主张通过高薪严选直接获取顶尖人才。

## 综合判断

不同商业模式与人力成本结构决定了组织应选择管理杠杆、透明培养还是高密度筛选。

## 原文依据

- 《塞氏企业》· 第二部 财务透明：“我们为所有员工开设财务课程，让每个小组自己估算收入与利润。”
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, fetch_online=False)
    assert len(payload["books"]) == 3
    by_title = {b["title"]: b for b in payload["books"]}
    assert by_title["塞氏企业"]["year_month"] == "2025-05"
    assert by_title["塞氏企业"]["sections"][0]["quote_source"] == "第二部 财务透明"
    assert not by_title["塞氏企业"]["sections"][0]["quote"].startswith("原文")
    assert by_title["不拘一格"]["sections"][0]["quote_source"] == "第一章 人才密度"
    assert not by_title["不拘一格"]["sections"][0]["quote"].startswith("原文")

    assert len(payload["comparisons"]) == 1
    comp = payload["comparisons"][0]
    assert len(comp["book_ids"]) == 3
    assert len(comp["lineage"]) == 3
    assert len(comp["positions"]) == 3  # 前导句与矩阵表不会生成伪 position[0]
    assert comp["positions"][0]["label"] == "《塞氏企业》· 里卡多·塞姆勒"
    assert comp["positions"][0]["quote_source"] == "第二部 财务透明"
    assert "原文｜" not in comp["positions"][0]["quote"]
    assert comp["positions"][1]["label"] == "《不拘一格》· 里德·哈斯廷斯"
    assert comp["positions"][1]["quote_source"] == "第一章 人才密度"
    assert "原文｜" not in comp["positions"][1]["quote"]
    assert comp["positions"][2]["label"] == "《格鲁夫给经理人的第一课》· 安迪·格鲁夫"
    assert comp["positions"][2]["quote_source"] == "第三章 管理杠杆率"
    assert len(comp["clashes"]) == 1
    assert comp["clashes"][0]["title"] == "能力来源：内部培养还是外部严选"

    themes_by_name = {t["name"]: t for t in payload["themes"]}
    assert themes_by_name["组织与激励"]["count"] == 3
    assert themes_by_name["组织与激励"]["comparison_id"] == comp["id"]

    # 同时验证向后兼容旧版 `专题/` 目录扫描
    legacy_vault = tmp_path / "legacy_topic_vault"
    legacy_vault.mkdir(parents=True, exist_ok=True)
    for fn in ("塞氏企业.md", "不拘一格.md"):
        (legacy_vault / fn).write_text((vault / fn).read_text(encoding="utf-8"), encoding="utf-8")
    legacy_dir = legacy_vault / "专题"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    (legacy_dir / "旧专题.md").write_text(
        (tr_dir / "组织自治与控制权演进.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    legacy_payload = build_gallery_from_vault(legacy_vault, fetch_online=False)
    assert len(legacy_payload["comparisons"]) == 1


def test_inline_lineage_parent_and_multi_book_positions_heading(tmp_path: Path) -> None:
    """回归验证：### 标题第 4 段行内 `｜上游：…` / `｜分支：…` 与 `## 各书立场` 标题均被准确解析。"""
    vault = tmp_path / "inline_lineage_vault"
    vault.mkdir(parents=True, exist_ok=True)
    for title, author in (("塞氏企业", "里卡多·塞姆勒"), ("不拘一格", "里德·哈斯廷斯"), ("创新公司", "艾德·卡特姆")):
        (vault / f"{title}.md").write_text(
            f"---\ntitle: {title}\nauthor: {author}\nfinishedAt: 2026-05-01\n---\n\n# {title}\n\n## 全书回顾\n\n核心回顾。\n",
            encoding="utf-8",
        )

    tr_dir = vault / "主题阅读"
    tr_dir.mkdir(parents=True, exist_ok=True)
    (tr_dir / "放权分支.md").write_text(
        """---
title: 去官僚化组织的三条路径
tab_title: 组织放权分支
books:
  - 塞氏企业
  - 不拘一格
  - 创新公司
---

# 去官僚化组织的三条路径

## 思想脉络

### 1911｜理论源头｜《科学管理原理》· 泰勒｜上游：无
奠定科层制标准化范式。

### 1960｜修正转向｜《企业的人性面》· 麦格雷戈｜上游：《科学管理原理》
打开参与式管理通道。

### 1993｜延续发展｜《塞氏企业》· 塞姆勒｜上游：《企业的人性面》｜分支：透明自治
公开账本与一线放权。

### 2020｜分支竞争｜《不拘一格》· 哈斯廷斯｜上游：《企业的人性面》｜分支：高密度筛选
以高人才密度替代流程审批。

## 各书立场

### 《塞氏企业》· 里卡多·塞姆勒

透明账本是放权前提。

### 《不拘一格》· 里德·哈斯廷斯

高密度人才是取消流程的前提。

### 《创新公司》· 艾德·卡特姆

无实权智囊团保护早期创意。

## 合起来看

三种实践对应不同人力结构与创新密度。
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, fetch_online=False)
    comp = payload["comparisons"][0]
    assert len(comp["positions"]) == 3
    assert [p["stance"] for p in comp["positions"]] == [
        "透明账本是放权前提。",
        "高密度人才是取消流程的前提。",
        "无实权智囊团保护早期创意。",
    ]
    lineage = comp["lineage"]
    assert len(lineage) == 4
    assert lineage[0]["parent"] == ""
    assert lineage[1]["parent"] == "《科学管理原理》"
    assert lineage[2]["parent"] == "《企业的人性面》"
    assert lineage[2]["branch"] == "透明自治"
    assert lineage[3]["parent"] == "《企业的人性面》"
    assert lineage[3]["stage"] == "并行路线"  # 旧词“分支竞争”在 stage 中也自动转为“并行路线”


def test_redesign_core_claims_citations_counter_prose_and_liquid_glass(tmp_path: Path) -> None:
    """验证新版多书核心主张、行内编号引证、单段思辨说明、英文原名、液态玻璃配色与官方图标嵌入。"""
    from commonplace.gallery.covers import load_platform_icons_data_uris

    icons = load_platform_icons_data_uris()
    assert icons["douban"].startswith("data:image/png;base64,")
    assert icons["weread"].startswith("data:image/png;base64,")

    vault = tmp_path / "redesign_vault"
    vault.mkdir(parents=True, exist_ok=True)
    for title, author in (("塞氏企业", "里卡多·塞姆勒"), ("不拘一格", "里德·哈斯廷斯")):
        (vault / f"{title}.md").write_text(
            f"---\ntitle: {title}\nauthor: {author}\nfinishedAt: 2026-06-01\n主题:\n  - 组织管理\n---\n\n# {title}\n\n## 全书快速回顾\n\n组织自治实践。\n",
            encoding="utf-8",
        )

    tr_dir = vault / "主题阅读"
    tr_dir.mkdir(parents=True, exist_ok=True)
    (tr_dir / "放权路径.md").write_text(
        """---
type: 主题阅读
category: 组织与管理
title: 组织放权依赖制度培养还是人才筛选？
tab_title: 自治培养 × 人才筛选
books:
  - 塞氏企业
  - 不拘一格
---

# 组织放权依赖制度培养还是人才筛选？

## 思想脉络

### 1. 1993｜理论源头｜《塞氏企业》· 里卡多·塞姆勒
在制造工厂通过公开账本培养一线自治。

### 2. 2020｜并行路线｜《不拘一格》· 里德·哈斯廷斯｜上游：《塞氏企业》
以高人才密度与留任测试取代传统流程审批。

## 核心主张

### 自治起点的两种路径

《塞氏企业》面向一线普通工人，用公开账本和财务训练逐步建立判断力[1]。

《不拘一格》采取相反顺序，先以高薪筛选出高密度团队，再撤除繁琐审批[2]。

## 核心分歧

### 判断能力来自事前严选还是在岗培养？

网飞起步快但依赖高现金池与严苛淘汰。

塞氏培养周期较长但普适性更强。

## 综合判断

两套做法分别对应不同的失误成本与团队结构。

## 原文引证

- [1] 《塞氏企业》· 第 34 章：“真正的民主下，所有员工都对公司决策有发言权。”
- [2] 《不拘一格》· 第 9 章：“情景管理需要以高人才密度作为前提。”
""",
        encoding="utf-8",
    )

    (vault / "思辨书单.md").write_text(
        """---
type: 思辨书单
---

# 思辨书单

## 格鲁夫给经理人的第一课
- 英文名：High Output Management
- 作者：安迪·格鲁夫
- 出版社：中信出版社
- 关联已读：塞氏企业 / 不拘一格
- 对比说明：格鲁夫强调中层管理杠杆与可度量产出指标，与《塞氏企业》和《不拘一格》的去层级放权形成直接对照。
- 豆瓣链接：https://book.douban.com/subject/27178870/
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, fetch_online=False)
    for book in payload["books"]:
        assert book.get("ribbon_tint")

    comp = payload["comparisons"][0]
    assert comp["category"] == "组织与管理"
    assert len(comp["core_claims"]) == 1
    assert comp["core_claims"][0]["title"] == "自治起点的两种路径"
    assert "\n\n" in comp["core_claims"][0]["body"]
    assert comp["core_claims"][0]["cite_ids"] == [1, 2]
    assert len(comp["citations"]) == 2
    assert comp["citations"][0]["id"] == 1
    assert comp["citations"][1]["id"] == 2
    assert "\n\n" in comp["clashes"][0]["body"]

    ext = payload["extended_books"][0]
    assert ext["title"] == "格鲁夫给经理人的第一课"
    assert ext["subtitle"] == "High Output Management"
    assert ext["against_books"] == ["塞氏企业", "不拘一格"]
    assert "中层管理杠杆" in ext["contrast_prose"]
    assert ext.get("ribbon_tint")

    html = render_gallery_html(payload)
    assert "topic-sidebar" in html
    assert "lbBackdrop" in html
    assert "citePopover" in html
    assert "data:image/png;base64," in html
    assert "ribbon-glare" in html
    assert "--ribbon-tint" in html
    assert "filter: blur(52px)" not in html
    assert "mix-blend-mode: soft-light" not in html
    assert "book.source_file" not in html
    assert "is-weread is-compact" in html
    assert "is-douban is-compact" in html

    # 验证书名尾部重复作者去重（保留书名固有作者词，并验证旧书名封面缓存平滑迁移）
    from commonplace.gallery.covers import resolve_book_visual
    from commonplace.sources.title_normalizer import clean_book_title

    assert clean_book_title("领导力沉思录 刘澜", author="刘澜") == "领导力沉思录"
    assert clean_book_title("组织原则 / 张三 著", author="[中]张三") == "组织原则"
    assert clean_book_title("深度思考（李四 编）", author="李四") == "深度思考"
    assert clean_book_title("李录谈价值投资", author="李录") == "李录谈价值投资"
    assert clean_book_title("俞军产品方法论", author="俞军等") == "俞军产品方法论"
    assert clean_book_title("王小波全集（第一卷）", author="王小波") == "王小波全集(第一卷)"

    import hashlib

    cache_tmp = tmp_path / "cover_cache_migrate"
    cache_tmp.mkdir(parents=True, exist_ok=True)
    old_slug = hashlib.sha1("领导力沉思录 刘澜".encode("utf-8")).hexdigest()[:12]
    fake_jpg = b"\xff\xd8\xff\xe0" + b"\x00" * 2400
    (cache_tmp / f"{old_slug}.jpg").write_bytes(fake_jpg)
    vis = resolve_book_visual(
        "领导力沉思录",
        "刘澜",
        fallback_titles=["领导力沉思录 刘澜"],
        cache_dir=cache_tmp,
        fetch_online=False,
    )
    assert vis["cover"].startswith("data:image/jpeg;base64,")

    # 同时验证示例书库的多书 core_claims、去 [E-n] 句柄与英文副标题
    demo_repo = LibraryRepository(Database(tmp_path / "demo_new.db"))
    seed_demo_library(demo_repo, force_reset=True)
    demo_payload = build_gallery_from_repo(demo_repo, source_label="示例书房")
    for demo_comp in demo_payload["comparisons"]:
        assert demo_comp["category"] in {"投资与决策", "组织与管理"}
        assert len(demo_comp["core_claims"]) >= 2
        for cl in demo_comp["core_claims"]:
            assert "[E-" not in cl["body"]
        for clash in demo_comp["clashes"]:
            assert "[E-" not in clash["body"]
        assert "[E-" not in demo_comp["synthesis"]
    demo_subs = {e["title"]: e["subtitle"] for e in demo_payload["extended_books"]}
    assert demo_subs["格鲁夫给经理人的第一课"] == "High Output Management"
    assert demo_subs["反脆弱"] == "Antifragile: Things That Gain from Disorder"
    assert demo_subs["漫步华尔街"] == "A Random Walk Down Wall Street"


def _write_solid_rgba_png(path: Path, rgba: tuple[int, int, int, int], width: int = 40, height: int = 56) -> None:
    """不依赖 Pillow，构造标准 32-bit RGBA PNG 文件用于测试封面真色提取与水印生成。"""
    import struct
    import zlib

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    raw_rows = b"".join(b"\x00" + bytes(rgba) * width for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw_rows))
        + _chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def test_cover_true_color_watermark_meaningful_summary_and_empty_author(tmp_path: Path) -> None:
    """验证封面真色提取（含 32-bit RGBA PNG 与纯灰封面）、同色系防撞色、柔和水印、高价值摘要过滤与空作者不补佚名。"""
    import colorsys

    from commonplace.gallery.covers import (
        _hue_distance,
        _rgb_str_to_hue,
        apply_adjacent_palette_spacing,
        extract_palette_from_image,
        resolve_book_visual,
    )

    cache_dir = tmp_path / "cov_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    # 1. RGBA PNG 伪装 .jpg 扩展名（模拟微信读书返回 PNG 但按 .jpg 缓存的封面，验证 sips 32-bit BI_BITFIELDS 解码）
    blue_png_as_jpg = tmp_path / "rgba_blue.jpg"
    _write_solid_rgba_png(blue_png_as_jpg, (34, 120, 178, 255))
    blue_pal = extract_palette_from_image(blue_png_as_jpg, cache_dir=cache_dir)
    assert blue_pal is not None
    blue_hue = _rgb_str_to_hue(blue_pal["ribbon_mid"])
    assert 185.0 <= blue_hue <= 225.0, f"blue RGBA PNG should stay in blue hue family, got {blue_hue}"

    # 2. 纯灰封面忠实呈现低饱和中性灰，不回退随机色
    gray_png = tmp_path / "mono_gray.png"
    _write_solid_rgba_png(gray_png, (132, 128, 124, 255))
    gray_pal = extract_palette_from_image(gray_png, cache_dir=cache_dir)
    assert gray_pal is not None
    assert gray_pal.get("_is_neutral") is True
    mr, mg, mb = [int(x.strip()) for x in gray_pal["ribbon_mid"].split(",")]
    _, _, sat = colorsys.rgb_to_hls(mr / 255.0, mg / 255.0, mb / 255.0)
    assert sat <= 0.15, f"monochrome cover should produce low-saturation neutral palette, got S={sat}"

    # 3. 相邻同色系封面只做同色系微调，绝不跨色系乱换为紫/绿，且清除私有 _ 字段
    red_a = tmp_path / "red_a.png"
    red_b = tmp_path / "red_b.png"
    _write_solid_rgba_png(red_a, (206, 42, 46, 255))
    _write_solid_rgba_png(red_b, (198, 48, 38, 255))
    vis_a = resolve_book_visual("红封甲", explicit_cover_path=red_a, cache_dir=cache_dir, include_hue_meta=True)
    vis_b = resolve_book_visual("红封乙", explicit_cover_path=red_b, cache_dir=cache_dir, include_hue_meta=True)
    assert vis_a["cover_watermark"].startswith("data:image/jpeg;base64,")
    assert len(vis_a["cover_watermark"]) < 9000
    before_hue_b = _rgb_str_to_hue(vis_b["ribbon_mid"])
    pair = [dict(vis_a), dict(vis_b)]
    apply_adjacent_palette_spacing(pair)
    after_hue_b = _rgb_str_to_hue(pair[1]["ribbon_mid"])
    assert _hue_distance(after_hue_b, before_hue_b) <= 22.0, (
        f"adjacent same-hue book must stay within red family, shifted from {before_hue_b} to {after_hue_b}"
    )
    assert not any(k.startswith("_") for bk in pair for k in bk.keys())

    # 4. 过滤全集分卷目录与颁奖广告语；空作者不填“佚名”；离线 HTML 含柔和水印且无高开销 blur
    repo = LibraryRepository(Database(tmp_path / "summary_author.db"))
    b_wxb, _ = repo.upsert_book(
        {
            "title": "王小波全集(第一卷)",
            "title_clean": "王小波全集(第一卷)",
            "author": "王小波",
            "intro": (
                "《王小波全集》共分为十卷本。第一、二卷为杂文把王小波留下的杂文全部收录。"
                "第三、四、五卷为长篇小说和剧本。这本书在编辑出版过程中得到了多方支持。"
            ),
        }
    )
    repo.upsert_evidence_batch(
        b_wxb,
        [
            {
                "source_uid": "wxb_1",
                "chapter_title": "沉默的大多数",
                "quote_text": "因为有征话语捐的事，不管我们讲过什么，都可以不必自责；但假如一切话语都是征来的捐税，事情就不很妙。",
                "created_at": "2024-05-01T00:00:00+00:00",
                "fingerprint": "fp_wxb_1",
            }
        ],
    )
    b_lilu, _ = repo.upsert_book(
        {
            "title": "李录谈价值投资",
            "title_clean": "李录谈价值投资",
            "author": "",
            "intro": "",
        }
    )
    repo.upsert_evidence_batch(
        b_lilu,
        [
            {
                "source_uid": "lilu_1",
                "chapter_title": "价值投资演讲",
                "quote_text": "股票代表的是企业的一部分所有权，买股票本质上就等于买公司。",
                "created_at": "2026-10-01T00:00:00+00:00",
                "fingerprint": "fp_lilu_1",
            }
        ],
    )
    b_pixar, _ = repo.upsert_book(
        {
            "title": "创意管理测试",
            "title_clean": "创意管理测试",
            "author": "测试作者",
            "intro": (
                "多部脍炙人口的动画长片，近30次奥斯卡奖，7次金球奖，全部进入影史票房总榜前50。"
                "皮克斯始终保持创新活力的关键在于建立坦诚反馈的智囊团机制。"
            ),
        }
    )
    repo.upsert_evidence_batch(
        b_pixar,
        [
            {
                "source_uid": "pixar_1",
                "chapter_title": "第一章",
                "quote_text": "坦诚反馈让创作团队尽早发现叙事缺陷。",
                "created_at": "2025-06-01T00:00:00+00:00",
                "fingerprint": "fp_pixar_1",
            }
        ],
    )

    payload = build_gallery_from_repo(repo, cache_dir=cache_dir, fetch_online=False)
    # 校验按阅读时间从最新到最早倒序排列（2026-10 李录 -> 2025-06 创意管理 -> 2024-05 王小波）
    ordered_ids = [b["id"] for b in payload["books"]]
    assert ordered_ids == [b_lilu, b_pixar, b_wxb], f"Expected newest-first chronological order, got {ordered_ids}"

    by_id = {b["id"]: b for b in payload["books"]}
    # 整段出版简介仅含分卷目录/出版说明且无客观书目简介时，绝不回退为“摘录：...”或过程性文案，保持空串清爽展示
    assert "十卷本" not in by_id[b_wxb]["one_liner"]
    assert "长篇小说" not in by_id[b_wxb]["one_liner"]
    assert not by_id[b_wxb]["one_liner"].startswith("摘录：")
    assert by_id[b_wxb]["one_liner"] == ""

    assert by_id[b_lilu]["author"] == ""
    assert "佚名" not in by_id[b_lilu]["author"]
    assert by_id[b_lilu]["one_liner"] == ""

    assert "奥斯卡奖" not in by_id[b_pixar]["one_liner"]
    assert "智囊团机制" in by_id[b_pixar]["one_liner"]

    # 校验含“目前的划线”等过程性综述不会泄露到首页书架卡片简介
    b_proc, _ = repo.upsert_book(
        {
            "title": "过程综述隔离测试",
            "title_clean": "过程综述隔离测试",
            "author": "测试作者",
            "intro": "",
            "overview_markdown": "目前的划线可以连成一条完整的问题处理链：先把麻烦分离出来。",
        }
    )
    payload_proc = build_gallery_from_repo(repo, cache_dir=cache_dir, fetch_online=False)
    proc_item = next(b for b in payload_proc["books"] if b["id"] == b_proc)
    assert "目前的划线" not in proc_item["one_liner"]
    assert proc_item["one_liner"] == ""

    html = render_gallery_html(payload)
    assert "ribbon-wm" in html
    assert "perspective: 1400px" in html
    assert "rotateX(" in html
    assert "佚名" not in html
    wm_css_start = html.index(".ribbon-wm {")
    wm_css_end = html.index(".ribbon-glare {", wm_css_start)
    wm_css_block = html[wm_css_start:wm_css_end]
    assert "filter:" not in wm_css_block
    assert "mix-blend-mode" not in wm_css_block


def test_resolve_home_dir_resists_partial_cache_and_empty_stub(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """当 ~/.reading-synthesis 存有真实书库时，~/.commonplace 仅含缓存目录或空库存根绝不抢占目录。"""
    from commonplace.config import get_app_paths, resolve_home_dir, save_app_config
    from commonplace.storage import Database, LibraryRepository

    fake_home = tmp_path / "user_home"
    fake_home.mkdir()
    monkeypatch.delenv("COMMONPLACE_HOME", raising=False)
    monkeypatch.delenv("READING_SYNTHESIS_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))

    legacy = fake_home / ".reading-synthesis"
    legacy_paths = get_app_paths(legacy, demo=False)
    legacy_repo = LibraryRepository(Database(legacy_paths.db_file))
    legacy_repo.upsert_book({"id": "b_real_1", "title": "真实书籍一", "title_clean": "真实书籍一", "author": "作者甲"})
    save_app_config(
        legacy_paths,
        {
            "ignored_books": {
                "external_ids": ["999"],
                "titles": ["已忽略书"],
                "entries": [{"book_id": "old_1", "external_id": "999", "title": "已忽略书", "source_mode": "library"}],
            }
        },
    )

    # 1. 仅在 ~/.commonplace 下产生 cache/ 子目录时，仍必须解析到 ~/.reading-synthesis
    primary = fake_home / ".commonplace"
    (primary / "cache" / "41598972").mkdir(parents=True)
    (primary / "cache" / "41598972" / "context.md").write_text("# 新缓存\n", encoding="utf-8")
    assert resolve_home_dir() == legacy.resolve()

    # 2. 即便 ~/.commonplace 已被旧版误建出 0 书空库与默认空配置，仍必须回退到真实 ~/.reading-synthesis
    primary_paths = get_app_paths(primary, demo=False)
    LibraryRepository(Database(primary_paths.db_file))
    save_app_config(primary_paths, {})
    assert resolve_home_dir() == legacy.resolve()


def test_migrate_legacy_home_lossless_and_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """无损迁移 ~/.reading-synthesis 至 ~/.commonplace：保留已有新缓存、补齐旧封面、校验数据库完整性、不回跳备份目录。"""
    import sqlite3

    from commonplace.config import (
        clear_ignored_books,
        get_app_paths,
        load_app_config,
        migrate_legacy_home,
        resolve_home_dir,
        save_app_config,
    )
    from commonplace.storage import Database, LibraryRepository

    fake_home = tmp_path / "migrate_home"
    fake_home.mkdir()
    monkeypatch.delenv("COMMONPLACE_HOME", raising=False)
    monkeypatch.delenv("READING_SYNTHESIS_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))

    legacy = fake_home / ".reading-synthesis"
    legacy_paths = get_app_paths(legacy, demo=False)
    legacy_repo = LibraryRepository(Database(legacy_paths.db_file))
    legacy_repo.upsert_book({"id": "b1", "title": "书目一", "title_clean": "书目一", "author": "作者一"})
    legacy_repo.upsert_book({"id": "b2", "title": "书目二", "title_clean": "书目二", "author": "作者二"})
    save_app_config(
        legacy_paths,
        {
            "ignored_books": {
                "external_ids": ["1001"],
                "titles": ["旧忽略书"],
                "entries": [{"book_id": "old_b", "external_id": "1001", "title": "旧忽略书", "source_mode": "library"}],
            }
        },
    )
    (legacy / "cache" / "covers").mkdir(parents=True, exist_ok=True)
    (legacy / "cache" / "covers" / "book1.jpg").write_bytes(b"real-cover-bytes")
    (legacy / "exports" / "demo.md").write_text("# 导出笔记\n", encoding="utf-8")

    # 模拟冲突现场：~/.commonplace 已有新书缓存 + 误建的 0 书空库与默认空配置
    primary = fake_home / ".commonplace"
    primary_paths = get_app_paths(primary, demo=False)
    LibraryRepository(Database(primary_paths.db_file))
    save_app_config(primary_paths, {})
    new_cache_file = primary / "cache" / "41598972" / "context.md"
    new_cache_file.parent.mkdir(parents=True, exist_ok=True)
    new_cache_file.write_text("# 新缓存不可覆盖\n", encoding="utf-8")
    (primary / "cache" / "covers").mkdir(parents=True, exist_ok=True)
    (primary / "cache" / "covers" / "book1.jpg").write_bytes(b"keep-existing")

    res = migrate_legacy_home(primary, legacy)
    assert res["migrated"] is True
    assert res["migrated_db"] is True
    assert res["book_count"] == 2
    assert res["copied_files"] >= 1
    assert res["preserved_existing_files"] >= 1

    # 校验新库数据与完整性
    conn = sqlite3.connect(str(primary / "library.db"))
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 2
    finally:
        conn.close()

    # 校验配置、已有新缓存与旧导出文件均完好
    migrated_cfg = load_app_config(get_app_paths(primary, demo=False))
    assert migrated_cfg.get("migrated_from_legacy") is True
    assert "旧忽略书" in migrated_cfg["ignored_books"]["titles"]
    assert new_cache_file.read_text(encoding="utf-8") == "# 新缓存不可覆盖\n"
    assert (primary / "cache" / "covers" / "book1.jpg").read_bytes() == b"keep-existing"
    assert (primary / "exports" / "demo.md").read_text(encoding="utf-8") == "# 导出笔记\n"
    # 旧目录完整保留作备份
    assert (legacy / "library.db").is_file()

    # 幂等：再次迁移不重复覆盖
    res_again = migrate_legacy_home(primary, legacy)
    assert res_again["migrated"] is False
    assert res_again["reason"] == "primary_already_initialized"

    # 解析目录指向新目录；即使后续清空新目录书目与忽略名单，也不会回跳到旧备份目录
    assert resolve_home_dir() == primary.resolve()
    primary_repo = LibraryRepository(Database(primary / "library.db"))
    for b in primary_repo.list_books():
        primary_repo.delete_book(b["id"])
    clear_ignored_books(get_app_paths(primary, demo=False))
    assert resolve_home_dir() == primary.resolve()


def test_api_gallery_remove_missing_book_returns_404_and_demo_restore(tmp_path: Path) -> None:
    """移出不存在的 book_id（即使携带 title/external_id）必须返回 404 且不污染 ignored_books；示例书房移出后可恢复全部 5 册。"""
    # 1. Vault 模式：不存在的 book_id 即使传入 title/external_id 也返回 404
    vault = _create_sample_vault(tmp_path / "vault_404")
    app_vault = create_app(home_override=tmp_path / "home_vault", demo=False, vault_dir=vault)
    client_vault = TestClient(app_vault)
    missing_v = client_vault.delete(
        "/api/v1/gallery/books/nonexistent_book_id",
        params={"title": "幽灵书目", "external_id": "ext_ghost"},
    )
    assert missing_v.status_code == 404
    assert app_vault.state.runtime.config()["ignored_books"]["entries"] == []

    # 2. 示例书房模式：移出 1 册后仅隐藏，恢复后立即重现全部 5 册
    app_demo = create_app(home_override=tmp_path / "home_demo", demo=True)
    client_demo = TestClient(app_demo)
    initial = client_demo.get("/api/v1/gallery").json()
    assert initial["demo_mode"] is True
    assert len(initial["books"]) == 5
    target = initial["books"][0]

    rem = client_demo.delete(
        f"/api/v1/gallery/books/{target['id']}",
        params={"title": target["title"]},
    )
    assert rem.status_code == 200
    assert rem.json()["removed"]["deleted_from_db"] is False
    assert len(rem.json()["books"]) == 4

    restored = client_demo.post("/api/v1/gallery/books/restore", json={"book_id": target["id"], "title": target["title"]})
    assert restored.status_code == 200
    assert len(restored.json()["books"]) == 5




