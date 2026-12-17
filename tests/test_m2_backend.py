"""M2 后端服务、演示数据、议程深谈、跨书星图、多书圆桌校验与年度思想体检全链路测试。"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from reading_synthesis.server import create_app
from reading_synthesis.synthesis.roundtable import validate_roundtable_citations


def test_roundtable_citation_validator_strips_hallucinated_handles() -> None:
    ev_index = {
        "E-1": {"handle": "E-1", "book_id": "b1", "quote_text": "真实原文 1"},
        "E-2": {"handle": "E-2", "book_id": "b2", "quote_text": "真实原文 2"},
    }
    rounds = [
        {
            "round_no": 1,
            "stage_title": "第一轮",
            "speeches": [
                {
                    "book_id": "b1",
                    "speaker": "《测试书》",
                    "stance": "立论",
                    "content": "依据 [E-1] 成立，但不能编造 [E-999] 来支持论点。",
                    "cited_handles": ["E-1", "E-999"],
                }
            ],
        }
    ]
    cleaned, report = validate_roundtable_citations(rounds, ev_index)
    assert report["total_citations_checked"] == 2
    assert report["invalid_citations_removed"] == 1
    assert report["all_verified"] is False
    speech = cleaned[0]["speeches"][0]
    assert "[E-999]" not in speech["content"]
    assert speech["cited_handles"] == ["E-1"]


def test_fastapi_full_demo_and_stateful_workflow(tmp_path: Path) -> None:
    app = create_app(home_override=tmp_path, demo=True)
    client = TestClient(app)

    # 1. 健康检查与开箱五部跨书对照示例书
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    h_data = health.json()
    assert h_data["ok"] is True
    assert h_data["demo_mode"] is True
    assert h_data["book_count"] == 5
    assert h_data["roundtable_count"] == 2
    assert h_data["checkup_count"] == 1

    # 2. 书库列表与单书详情 + 书源定位（关闭网络）
    books_resp = client.get("/api/v1/books")
    assert books_resp.status_code == 200
    books = books_resp.json()["books"]
    assert len(books) == 5
    assert books[0]["id"] == "demo_munger"

    detail_resp = client.get("/api/v1/books/demo_munger")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["book"]["title_clean"] == "穷查理宝典"

    src_resp = client.get("/api/v1/books/demo_munger/resolve-sources?enable_network=false")
    assert src_resp.status_code == 200
    assert len(src_resp.json()["lookup_links"]) >= 5

    # 3. 粘贴导入新书 + L2 局部补段
    imp_resp = client.post(
        "/api/v1/books/import",
        json={
            "raw_text": "《君主论》\n尼可罗·马基雅维利\n1个笔记\n◆ 第十五章\n>> 一个人在一切事情上都想做善人，在众多并非善人的人当中，就必然会遭到毁灭。",
            "platform": "weread_text",
        },
    )
    assert imp_resp.status_code == 200
    new_book_id = imp_resp.json()["results"][0]["book_id"]

    patch_resp = client.post(
        f"/api/v1/books/{new_book_id}/patch-context",
        json={"snippet_text": "马基雅维利在此处将理想道德与现实政治生存条件区分开来。"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["book"]["context_level"] == "L2"

    # 4. 议程化深谈 + SSE 流式回复 + 灵感池 + 单书成稿
    start_dlg = client.post(f"/api/v1/books/{new_book_id}/dialogue/start", json={"force_new": True})
    assert start_dlg.status_code == 200
    session = start_dlg.json()["session"]
    sid = session["id"]
    assert len(session["agenda"]) >= 1

    confirm_resp = client.post(f"/api/v1/dialogue/{sid}/agenda", json={"agenda": session["agenda"]})
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["session"]["status"] == "discussing"

    with client.stream(
        "POST",
        f"/api/v1/dialogue/{sid}/turn",
        json={"message": "现实制度设计必须同时防范理想主义与纯权谋滑坡。"},
    ) as stream_resp:
        assert stream_resp.status_code == 200
        body = "".join(stream_resp.iter_text())
        assert "event: meta" in body
        assert "event: delta" in body
        assert "event: done" in body

    spark_resp = client.post(
        f"/api/v1/books/{new_book_id}/sparks",
        json={"content": "对比《君主论》与《沉思录》对统治者道德边界的不同要求。", "session_id": sid},
    )
    assert spark_resp.status_code == 200
    spark_id = spark_resp.json()["spark"]["id"]
    assert client.patch(f"/api/v1/sparks/{spark_id}", json={"status": "merged"}).status_code == 200

    compose_resp = client.post(f"/api/v1/books/{new_book_id}/compose")
    assert compose_resp.status_code == 200
    assert len(compose_resp.json()["threads"]) >= 1

    # 5. 跨书思想脉络扫描与存为专题
    scan_resp = client.post("/api/v1/graph/scan")
    assert scan_resp.status_code == 200
    graph_data = scan_resp.json()["graph"]
    assert len(graph_data["books"]) == 6

    promote_resp = client.post(
        "/api/v1/graph/promote",
        json={
            "title": "制度约束与组织自由的双重坐标",
            "source_book_ids": ["demo_semco", "demo_netflix"],
            "open_tensions": ["透明培养与高人才筛选如何随组织阶段切换？"],
        },
    )
    assert promote_resp.status_code == 200
    assert promote_resp.json()["topic_card"]["title"] == "制度约束与组织自由的双重坐标"

    # 6. 多书圆桌对话（同步 + 晋升）
    rt_resp = client.post(
        "/api/v1/roundtable",
        json={
            "question": "护城河复利与周期预期差如何放进同一套投资纪律？",
            "book_ids": ["demo_munger", "demo_marks", "demo_work"],
        },
    )
    assert rt_resp.status_code == 200
    rt_obj = rt_resp.json()["roundtable"]
    assert len(rt_obj["rounds"]) == 3
    assert rt_obj["evidence_pack"]["validation"]["all_verified"] is True

    rt_promote = client.post(f"/api/v1/roundtable/{rt_obj['id']}/promote", json={"title": "效率时代的独立思考边界"})
    assert rt_promote.status_code == 200

    # 7. 年度阅读思想体检 + 离线单页 HTML 报告
    chk_resp = client.post("/api/v1/checkup/generate", json={"period_label": "2026 年度复盘"})
    assert chk_resp.status_code == 200
    chk_id = chk_resp.json()["checkup"]["id"]
    report_html = client.get(f"/api/v1/checkup/{chk_id}/report.html")
    assert report_html.status_code == 200
    assert "新年反向书单" in report_html.text

    # 8. 六大导出预览与执行
    for target in ("obsidian", "notion", "flomo", "evernote_enex", "docx", "html_report"):
        prev = client.post("/api/v1/export/preview", json={"book_id": "demo_munger", "target": target})
        assert prev.status_code == 200
        assert prev.json()["preview"]["target"] == target

    for target in ("obsidian", "flomo", "evernote_enex", "docx", "html_report"):
        exe = client.post("/api/v1/export/execute", json={"book_id": "demo_munger", "target": target})
        assert exe.status_code == 200
        assert exe.json()["ok"] is True

    # 9. 设置脱敏保存与自定义书源校验
    put_set = client.put(
        "/api/v1/settings",
        json={"llm": {"api_key": "sk-test-secret-1234567890", "model": "deepseek-chat"}},
    )
    assert put_set.status_code == 200
    masked = put_set.json()["settings"]["llm"]["api_key"]
    assert "****" in masked and "1234567890" not in masked

    # 传回脱敏占位符不应覆盖原有密钥
    client.put("/api/v1/settings", json={"llm": {"api_key": masked, "temperature": 0.3}})
    assert app.state.runtime.config()["llm"]["api_key"] == "sk-test-secret-1234567890"

    bad_prov = client.put(
        "/api/v1/providers",
        json={"providers": [{"id": "bad", "name": "非法源", "enabled": True, "url_template": "ftp://invalid/{isbn}"}]},
    )
    assert bad_prov.status_code == 400
