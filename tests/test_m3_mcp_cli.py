"""M3 验收测试：MCP JSON-RPC 2.0 协议、CLI 子命令及 1.0 脚本向后兼容测试。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from reading_synthesis.cli import main as cli_main
from reading_synthesis.mcp_server import ReadingSynthesisMCPServer


def test_mcp_server_full_tool_lifecycle(tmp_path: Path) -> None:
    srv = ReadingSynthesisMCPServer(home_override=tmp_path, demo=True)

    # 1. initialize & tools/list
    init_resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None
    assert init_resp["result"]["serverInfo"]["name"] == "reading-synthesis"

    list_resp = srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert list_resp is not None
    tool_names = {t["name"] for t in list_resp["result"]["tools"]}
    assert {
        "list_books",
        "import_reading_notes",
        "resolve_book_sources",
        "prepare_book_context",
        "save_book_synthesis",
        "query_cross_book_links",
        "prepare_roundtable_evidence",
        "generate_annual_checkup",
        "export_reading_artifacts",
    }.issubset(tool_names)

    # 2. list_books
    books_resp = srv.handle_request(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_books", "arguments": {}}}
    )
    assert books_resp is not None and books_resp["result"]["isError"] is False
    books_data = json.loads(books_resp["result"]["content"][0]["text"])
    assert len(books_data["books"]) == 5
    assert books_data["books"][0]["id"] == "demo_munger"

    # 3. import_reading_notes -> prepare_book_context -> save_book_synthesis
    imp_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "import_reading_notes",
                "arguments": {
                    "raw_text": "# 乌合之众\n作者：古斯塔夫·勒庞\n## 第一卷\n群体容易受到情绪传染，削弱独立判断力。\n想法：呼应密尔关于多数人舆论压力的警示。",
                    "platform": "universal",
                },
            },
        }
    )
    imp_data = json.loads(imp_resp["result"]["content"][0]["text"])
    assert imp_data["ok"] is True
    new_bid = imp_data["results"][0]["book_id"]

    ctx_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "prepare_book_context", "arguments": {"book_id": new_bid, "enable_network": False}},
        }
    )
    ctx_data = json.loads(ctx_resp["result"]["content"][0]["text"])
    assert ctx_data["ok"] is True and len(ctx_data["evidence"]) == 1

    save_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "save_book_synthesis",
                "arguments": {
                    "book_id": new_bid,
                    "overview_markdown": "探讨群体情绪如何压制个体独立判断。",
                    "conclusion_markdown": "制度容错与独立思辨是对冲群体盲从的关键。",
                    "threads": [
                        {
                            "order_no": 1,
                            "title": "群体情绪传染与个体理性退化",
                            "evidence_ids": [ctx_data["evidence"][0]["id"]],
                            "prose_markdown": "群体场景下个体判断力易受从众心理稀释。",
                            "open_tension": "理性公共讨论如何避免演变为情绪动员？",
                        }
                    ],
                },
            },
        }
    )
    assert json.loads(save_resp["result"]["content"][0]["text"])["ok"] is True

    # 4. resolve_book_sources (offline) & prepare_roundtable_evidence (execute=True)
    res_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "resolve_book_sources", "arguments": {"book_id": "demo_munger", "enable_network": False}},
        }
    )
    assert len(json.loads(res_resp["result"]["content"][0]["text"])["lookup_links"]) >= 5

    rt_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {
                "name": "prepare_roundtable_evidence",
                "arguments": {
                    "question": "如何防止群体共识压制独立判断？",
                    "book_ids": [new_bid, "demo_marks"],
                    "execute": True,
                },
            },
        }
    )
    rt_data = json.loads(rt_resp["result"]["content"][0]["text"])
    assert rt_data["roundtable"]["evidence_pack"]["validation"]["all_verified"] is True

    # 5. generate_annual_checkup & export_reading_artifacts
    chk_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 9,
            "method": "tools/call",
            "params": {"name": "generate_annual_checkup", "arguments": {"period_label": "2026 MCP 测试"}},
        }
    )
    assert json.loads(chk_resp["result"]["content"][0]["text"])["ok"] is True

    exp_resp = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "export_reading_artifacts",
                "arguments": {
                    "book_id": "demo_munger",
                    "target": "obsidian",
                    "output_dir": str(tmp_path / "obs_out"),
                },
            },
        }
    )
    exp_data = json.loads(exp_resp["result"]["content"][0]["text"])
    assert exp_data["ok"] is True
    assert len(exp_data["result"]["written_paths"]) >= 2


def test_cli_subcommands_and_legacy_build_book_links(tmp_path: Path, capsys) -> None:
    # CLI resolve + roundtable + checkup + export
    rc1 = cli_main(["--home", str(tmp_path), "--demo", "roundtable", "--question", "护城河与逆向估值如何权衡？", "--books", "demo_munger,demo_marks"])
    assert rc1 == 0
    rt_out = json.loads(capsys.readouterr().out)
    assert rt_out["ok"] is True

    rc2 = cli_main(["--home", str(tmp_path), "--demo", "checkup", "--period", "2026 CLI"])
    assert rc2 == 0
    chk_out = json.loads(capsys.readouterr().out)
    assert chk_out["ok"] is True

    rc3 = cli_main(["--home", str(tmp_path), "--demo", "resolve", "demo_munger", "--offline"])
    assert rc3 == 0
    res_out = json.loads(capsys.readouterr().out)
    assert len(res_out["lookup_links"]) >= 5

    rc4 = cli_main(["--home", str(tmp_path), "--demo", "export", "demo_munger", "--target", "html_report", "--out", str(tmp_path / "html_out")])
    assert rc4 == 0
    exp_out = json.loads(capsys.readouterr().out)
    assert exp_out["ok"] is True and Path(exp_out["written_paths"][0]).is_file()

    # Legacy scripts/build_book_links.py backward compatibility on v1 & v2 configs
    repo_root = Path(__file__).resolve().parent.parent
    script = repo_root / "scripts" / "build_book_links.py"

    v1_check = subprocess.run(
        [sys.executable, str(script), "--check-config"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(v1_check.stdout)["ok"] is True

    v2_run = subprocess.run(
        [
            sys.executable,
            str(script),
            "--config",
            str(repo_root / "src" / "reading_synthesis" / "assets" / "default-providers.json"),
            "--title",
            "穷查理宝典：查理·芒格智慧箴言录（全新增订本）",
            "--author",
            "彼得·考夫曼",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    v2_data = json.loads(v2_run.stdout)
    assert v2_data["ok"] is True
    assert v2_data["book"]["title_clean"] == "穷查理宝典"
    assert len(v2_data["links"]) >= 5
