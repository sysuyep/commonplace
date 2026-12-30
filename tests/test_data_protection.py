"""仅使用临时书库和虚构阅读记录验证数据保护。"""

import json

import pytest
from fastapi.testclient import TestClient

from commonplace.cli import main
from commonplace.config import save_app_config
from commonplace.demo import seed_demo_library
from commonplace.ingestors import WeReadClient, parse_weread_text, sync_book_payload
from commonplace.mcp_server import ReadingSynthesisMCPServer
from commonplace.server import create_app

TEXT = "《虚构的河流》\n林一\n1个笔记\n◆ 第一章\n>> 河水绕过石头。"
TABLES = ("books", "chapters", "evidence_items", "context_blocks", "synthesis_threads",
          "dialogue_sessions", "dialogue_turns", "idea_sparks", "cross_links",
          "topic_cards", "roundtable_sessions", "annual_checkups", "evidence_fts", "threads_fts")


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    for key in ("WEREAD_API_KEY", "OPENAI_API_KEY", "COMMONPLACE_LLM_API_KEY", "READING_SYNTHESIS_LLM_API_KEY"):
        monkeypatch.delenv(key, raising=False)


def snapshot(rt):
    with rt.db.transaction() as conn:
        return {table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]
                for table in TABLES}


def populate(rt):
    repo = rt.repo
    bid = sync_book_payload(repo, parse_weread_text(TEXT)).book_id
    other = sync_book_payload(repo, parse_weread_text(TEXT.replace("河流", "山谷"))).book_id
    eid = repo.get_evidence_by_book(bid)[0]["id"]
    repo.add_context_block(book_id=bid, evidence_id=eid, context_level="L2_snippet", content_text="前后文")
    repo.replace_threads(bid, [{"order_no": 1, "title": "水流", "evidence_ids": [eid]}])
    session = repo.create_dialogue_session(bid, [])["id"]
    repo.add_dialogue_turn(session_id=session, topic_idx=0, role="user", stage="clarify", content="何处转弯？")
    repo.add_idea_spark(book_id=bid, content="记录流向")
    repo.upsert_cross_link({"source_book_id": bid, "target_book_id": other, "relation_type": "supports"})
    repo.create_topic_card({"title": "山水", "source_book_ids": [bid, other]})
    repo.save_roundtable({"question": "水从哪里来？", "participant_book_ids": [bid, other]})
    repo.save_annual_checkup({"period_label": "虚构年份", "report": {"books": [bid]}})
    assert all(snapshot(rt).values())
    return bid


def test_reset_isolation(tmp_path):
    home = tmp_path / "demo"  # 不能依据个人目录的名字判定运行模式
    app = create_app(home_override=home)
    rt = app.state.runtime
    populate(rt)
    before = snapshot(rt)
    denied = TestClient(app).post("/api/v1/demo/reset")
    assert denied.status_code == 403 and "演示" in denied.json()["detail"]
    assert snapshot(rt) == before
    with pytest.raises(PermissionError):
        seed_demo_library(rt.repo, force_reset=True)
    demo = create_app(home_override=home, demo=True)
    drt = demo.state.runtime
    assert not rt.paths.db_file.samefile(drt.paths.db_file)
    bid = populate(drt)
    client = TestClient(demo)
    client.delete("/api/v1/gallery/books/demo_munger")
    assert client.post("/api/v1/demo/reset").json()["seeded"]
    assert not drt.repo.get_book(bid)
    assert len(client.get("/api/v1/gallery").json()["books"]) == 5
    assert snapshot(rt) == before


@pytest.mark.parametrize("mode", ["library", "vault", "demo"])
def test_hide_restore_all_rows(tmp_path, mode):
    app = create_app(home_override=tmp_path, demo=mode == "demo")
    rt = app.state.runtime
    bid = populate(rt)
    before = snapshot(rt)
    client = TestClient(app)
    if mode == "vault":
        vault = tmp_path / "vault"
        vault.mkdir()
        note = vault / "虚构的河流.md"
        note.write_text("---\ntitle: 虚构的河流\nauthor: 林一\n---\n# 虚构的河流\n\n## 全书快速回顾\n手写。\n")
        original = note.read_bytes()
        rt.vault_dir = vault
    gallery = client.get("/api/v1/gallery").json()
    target = next(b for b in gallery["books"] if b["title"] == "虚构的河流")
    removed = client.delete("/api/v1/gallery/books/" + target["id"]).json()
    assert not removed["removed"]["deleted_from_db"]
    assert all(b["id"] != target["id"] for b in removed["books"])
    assert snapshot(rt) == before
    assert sync_book_payload(rt.repo, parse_weread_text(TEXT)).skipped_ignored
    restored = client.post("/api/v1/gallery/books/restore", json={"book_id": target["id"]}).json()
    assert any(b["id"] == target["id"] for b in restored["books"])
    assert snapshot(rt) == before
    if mode == "vault":
        assert note.read_bytes() == original


def test_legacy_remove_and_confirmed_delete(tmp_path):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    bid = populate(rt)
    before = snapshot(rt)
    assert rt.repo.delete_book(bid)
    assert snapshot(rt) == before
    client = TestClient(app)
    assert all(b["id"] != bid for b in client.get("/api/v1/books").json()["books"])
    url = "/api/v1/books/" + bid
    for params in ({}, {"confirm": "false"}, {"confirm": "1"}):
        assert client.delete(url, params=params).status_code == 400
        assert snapshot(rt) == before
    result = client.delete(url, params={"confirm": "true"}).json()
    after = snapshot(rt)
    assert result["deleted_book_id"] == bid
    assert not rt.repo.get_book(bid)
    for table in TABLES:
        if table in ("topic_cards", "annual_checkups", "roundtable_sessions"):
            assert after[table] == before[table]
        else:
            assert result["deleted_counts"][table] == len(before[table]) - len(after[table]) > 0


@pytest.mark.parametrize("entry", ["sync", "cli", "mcp", "text", "file", "apple", "weread"])
def test_hidden_imports(tmp_path, entry, monkeypatch, capsys):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    bid = populate(rt)
    client = TestClient(app)
    before = snapshot(rt)
    client.delete("/api/v1/gallery/books/" + bid)
    changed = TEXT.replace("石头", "沙洲")
    payload = parse_weread_text(changed)
    server = ReadingSynthesisMCPServer(home_override=tmp_path)
    args = {"platform": "weread_text", "raw_text": changed}
    path = tmp_path / "notes.txt"
    path.write_text(changed)
    if entry == "sync":
        result = vars(sync_book_payload(rt.repo, payload, mark_missing_deleted=True))
    elif entry == "cli":
        assert main(["--home", str(tmp_path), "import", str(path), "--platform", "weread_text"]) == 0
        result = json.loads(capsys.readouterr().out)["imported"][0]
    elif entry == "weread":
        save_app_config(rt.paths, {"weread": {"api_key": "fictional"}})
        monkeypatch.setattr(WeReadClient, "fetch_book_payload", lambda *a, **kw: payload)
        result = client.post("/api/v1/books/import-weread-api", json={"book_id": "fake"}).json()["result"]
    else:
        if entry == "mcp":
            response = server.call_tool("import_reading_notes", args)
        elif entry == "file":
            response = client.post("/api/v1/books/import-file", files={"file": ("a.txt", changed)},
                                   data={"platform": "weread_text"}).json()
        elif entry == "apple":
            monkeypatch.setattr("commonplace.server.api_books.read_apple_books_sqlite", lambda: [payload])
            response = client.post("/api/v1/books/import-apple-books").json()
        else:
            response = client.post("/api/v1/books/import", json=args).json()
        assert response["imported_count"] == 0 and response["skipped_count"] == 1
        result = response["results"][0]
    assert result["skipped_ignored"] and "跳过" in result["message"]
    assert snapshot(rt) == before
    if entry == "cli":
        assert main(["--home", str(tmp_path), "restore", "--book-id", bid]) == 0
        assert json.loads(capsys.readouterr().out)["ok"]
    elif entry == "mcp":
        assert server.call_tool("restore_book", {"book_id": bid})["ok"]
    else:
        assert client.post("/api/v1/gallery/books/restore", json={"book_id": bid}).is_success
    assert snapshot(rt) == before
    assert bid in {b["id"] for b in server.call_tool("list_books", {})["books"]}
    assert sync_book_payload(rt.repo, payload).book_id == bid


def page(idx, more, cursor):
    return {"reviews": [{"review": {"reviewId": str(idx), "content": f"想法{idx}",
                                     "chapterUid": 1, "range": "0-1"}}],
            "synckey": cursor, "hasMore": more}


@pytest.mark.parametrize("reason", ["max_pages", "cursor_stalled", "cursor_repeated", "interrupted"])
def test_review_pagination_resume(reason, tmp_path, monkeypatch):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    save_app_config(rt.paths, {"weread": {"api_key": "fictional"}})
    payload = parse_weread_text(TEXT)
    payload.source_platform = "weread_api"
    payload.external_book_id = "river"
    bid = sync_book_payload(rt.repo, payload).book_id
    before = snapshot(rt)
    calls = []
    resumed = False

    def fake_call(self, name, **kw):
        if name == "/book/info":
            return {"bookId": "river", "title": payload.title}
        if name == "/book/bookmarklist":
            return {"updated": [{"bookmarkId": "a", "chapterUid": 1, "range": "0-1", "markText": "原文"}]}
        if name != "/review/list/mine":
            return {}
        idx = kw["synckey"]
        calls.append(idx)
        if idx == 2 and not resumed:
            if reason == "interrupted":
                raise TimeoutError("模拟中断")
            if reason in ("cursor_stalled", "cursor_repeated"):
                return page(idx, 1, idx if reason == "cursor_stalled" else 1)
        return {**page(idx, int(idx < 40), idx + 1), "totalCount": 41}

    monkeypatch.setattr(WeReadClient, "call", fake_call)
    url = "/api/v1/books/import-weread-api"
    response = TestClient(app).post(url, json={"book_id": "river"}).json()
    assert response["result"]["deleted"] == 0
    assert snapshot(rt) == before
    assert not response["is_complete"] and response["truncated_reason"] == reason
    cursor = response["next_cursor"]
    assert cursor == (40 if reason == "max_pages" else 2)
    resumed = True
    calls.clear()
    assert not response["applied"]
    assert rt.repo.review_checkpoint("river")["next_cursor"] == cursor
    restarted = create_app(home_override=tmp_path)
    response = TestClient(restarted).post(url, json={"book_id": "river", "next_cursor": cursor}).json()
    assert response["applied"] and rt.repo.review_checkpoint("river") is None
    assert calls[0] == cursor and response["is_complete"] and response["next_cursor"] is None
    assert response["result"]["deleted"] == 1
    rows = rt.repo.get_evidence_by_book(bid)
    assert rows[0]["extra"]["review_ids"] == [str(i) for i in range(41)]
    assert [line for row in rows for line in row["thought_text"].splitlines()] == [f"想法{i}" for i in range(41)]


def test_existing_personal_library_in_demo_subdirectory(tmp_path):
    app = create_app(home_override=tmp_path / "demo")
    rt = app.state.runtime
    populate(rt)
    before = snapshot(rt)
    demo = create_app(home_override=tmp_path, demo=True)
    assert not demo.state.runtime.paths.db_file.samefile(rt.paths.db_file)
    assert TestClient(demo).post("/api/v1/demo/reset").is_success
    assert snapshot(rt) == before
    with pytest.raises(PermissionError):
        create_app(home_override=demo.state.runtime.paths.home, demo=False)


def test_demo_rejects_link_to_personal_library(tmp_path):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    populate(rt)
    before = snapshot(rt)
    (tmp_path / "demo").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(PermissionError):
        create_app(home_override=tmp_path, demo=True)
    assert snapshot(rt) == before


def test_ignored_external_id_skips_before_network(tmp_path, monkeypatch):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    bid = populate(rt)
    eid = rt.repo.get_book(bid)["external_book_id"]
    client = TestClient(app)
    client.delete("/api/v1/gallery/books/" + bid)
    monkeypatch.setattr(WeReadClient, "call", lambda *a, **kw: pytest.fail("不应请求网络"))
    result = client.post("/api/v1/books/import-weread-api", json={"book_id": eid}).json()
    assert result["skipped_ignored"] and "跳过" in result["result"]["message"]


@pytest.mark.parametrize("data", [
    {"reviews": [], "hasMore": 1, "synckey": 2},
    {"reviews": [], "hasMore": 0, "totalCount": 1},
    {"reviews": []}, {"hasMore": 0}, {"reviews": [{}], "hasMore": 0},
])
def test_review_inconsistent_page_incomplete(data, monkeypatch):
    client = WeReadClient("fictional")
    monkeypatch.setattr(client, "call", lambda *a, **kw: data)
    result = client.fetch_all_reviews("river")
    assert not result["is_complete"] and result["hasMore"] and result["next_cursor"] == 0
    assert result["truncated_reason"]


def test_unauthorized_resume_and_empty_complete_sync(tmp_path, monkeypatch):
    app = create_app(home_override=tmp_path)
    rt = app.state.runtime
    save_app_config(rt.paths, {"weread": {"api_key": "fictional"}})
    url = "/api/v1/books/import-weread-api"
    client = TestClient(app)
    monkeypatch.setattr(WeReadClient, "call", lambda *a, **kw: pytest.fail("无本地续传记录时不应请求网络"))
    assert client.post(url, json={"book_id": "river", "next_cursor": 20}).status_code == 409
    fake = WeReadClient("fictional")
    monkeypatch.setattr(fake, "call", lambda *a, **kw: {"reviews": [], "hasMore": 0, "totalCount": 0})
    result = fake.fetch_all_reviews("river")
    assert result["is_complete"] and result["next_cursor"] is None and not result["hasMore"]


def test_demo_restore_does_not_rebuild_small_library(tmp_path):
    app = create_app(home_override=tmp_path, demo=True)
    rt = app.state.runtime
    rt.repo.permanently_delete_book("demo_semco", confirm=True)
    client = TestClient(app)
    before = snapshot(rt)
    client.delete("/api/v1/gallery/books/demo_munger")
    assert client.post("/api/v1/gallery/books/restore", json={"all": True}).is_success
    assert snapshot(rt) == before


def test_missing_or_contradictory_completion_never_marks_deleted(tmp_path):
    from commonplace.ingestors import build_weread_payload

    rt = create_app(home_override=tmp_path).state.runtime
    old = parse_weread_text(TEXT)
    old.source_platform = "weread_api"
    old.external_book_id = "river"
    bid = sync_book_payload(rt.repo, old).book_id
    before = snapshot(rt)
    for reviews in (
        {"reviews": [], "hasMore": 0},
        {"reviews": [], "hasMore": 0, "totalCount": 2, "is_complete": True},
        {"reviews": [], "hasMore": 0, "is_complete": True, "truncated_reason": "interrupted"},
        {"reviews": [], "hasMore": 0, "is_complete": True, "next_cursor": 12},
    ):
        payload = build_weread_payload(book_info={"bookId": "river", "title": old.title},
                                       bookmarks_payload={"updated": []}, reviews_payload=reviews)
        diff = sync_book_payload(rt.repo, payload, mark_missing_deleted=True)
        assert diff.deleted == 0 and snapshot(rt) == before
    assert rt.repo.get_evidence_by_book(bid)


def test_repeated_review_id_and_same_location(monkeypatch):
    client = WeReadClient("fictional")
    pages = iter([page(1, 1, 1), {"reviews": page(1, 0, 2)["reviews"] + page(2, 0, 2)["reviews"],
                                   "hasMore": 0, "totalCount": 2}])
    monkeypatch.setattr(client, "call", lambda *a, **kw: next(pages))
    result = client.fetch_all_reviews("river")
    assert result["is_complete"] and len(result["reviews"]) == 2
